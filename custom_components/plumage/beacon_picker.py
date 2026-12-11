"""Small metadata helpers for the already-heard nearby beacon picker."""

from __future__ import annotations

from uuid import uuid4

WINDOW_SECONDS = 120
MAX_SIGNAL_SAMPLES = 120
PRIORITY = {"broadcast": 0, "findmy_candidate": 1, "airtag_candidate": 2, "ibeacon": 3, "private_ble": 4}
LABELS = {"broadcast": "Bluetooth broadcast", "findmy_candidate": "Apple Find My device",
          "airtag_candidate": "Possible Find My tag", "ibeacon": "iBeacon", "private_ble": "Private Bluetooth phone"}
FORMATS = {"broadcast": "Bluetooth advertisement", "findmy_candidate": "Find My",
           "airtag_candidate": "Find My tag-class", "ibeacon": "iBeacon", "private_ble": "IRK-resolved Bluetooth"}


def observed_key(address, address_type, approved):
    legacy = f"observed:{address}"
    if legacy in approved and approved[legacy].get("address_type") == address_type:
        return legacy
    return f"observed:{address_type}:{address}"


def findmy_kind(apple):
    """Require the complete declared Find My field, not a truncated prefix."""
    if len(apple) < 2 or apple[0] != 0x12 or apple[1] not in (2, 25) or len(apple) < apple[1] + 2:
        return "broadcast"
    return "airtag_candidate" if apple[2] & 0x18 == 0x10 else "findmy_candidate"


def distance(beacon):
    if beacon is None:
        return {"distance_m": None, "distance_unknown_reason": "no_advertised_1m_calibration",
                "distance_method": None, "distance_quality": None, "distance_below_one_m": False}
    if not -100 <= beacon.power <= -1 or beacon.rssi == 0 or beacon.distance is None:
        return {"distance_m": None, "distance_unknown_reason": "invalid_advertised_calibration",
                "distance_method": None, "distance_quality": None, "distance_below_one_m": False}
    return {"distance_m": beacon.distance, "distance_unknown_reason": None,
            "distance_method": "ibeacon_ble_advertised_1m_calibration", "distance_quality": "rough_estimate",
            "distance_below_one_m": beacon.distance == 0}


def signal_window(previous, rssi, seen, generation):
    previous = previous or {}
    samples = list(previous.get("_signal_samples", []))
    reset = (not samples or previous.get("generation") != generation
             or seen - samples[0][0] > WINDOW_SECONDS or len(samples) >= MAX_SIGNAL_SAMPLES
             or seen - samples[-1][0] > 30)
    if reset:
        samples = []
    if not samples or seen > samples[-1][0]:
        samples.append((seen, rssi))
    return {"_signal_samples": samples, "window_id": uuid4().hex if reset else previous["window_id"],
            "first_seen": samples[0][0], "sample_count": len(samples),
            "first_rssi": samples[0][1], "last_rssi": samples[-1][1],
            "rssi_min": min(value for _seen, value in samples), "rssi_max": max(value for _seen, value in samples),
            "delta_db": samples[-1][1] - samples[0][1], "window_s": max(0, samples[-1][0] - samples[0][0])}
