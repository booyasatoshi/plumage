"""Nearby tag metadata and approved Home Assistant Bluetooth observations.

Home Assistant's existing iBeacon Tracker owns devices, identity and presence.
Unknown nearby records are ephemeral; approved last measurements are bounded.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import time
from datetime import timedelta
from uuid import UUID, uuid4

from homeassistant.components import bluetooth, mqtt
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.requirements import async_get_integration_with_requirements
from homeassistant.loader import async_get_integration

from .const import DOMAIN, TOPIC_PREFIX
from .ibeacon_compat import IBeaconCompatibility
from .beacon_observations import Observations
from .beacon_picker import FORMATS, LABELS, PRIORITY, distance, findmy_kind, observed_key, signal_window
from .beacon_actions import describe as describe_ring
from .beacon_calibration import Calibrations, WINDOW_SECONDS
from .beacon_service import shared_entry
from .private_ble_identity import PrivatePhones, valid_phone_id
from .phone_enrollment import PhoneEnrollment
from .beacon_greetings import BeaconGreetings

_LOGGER = logging.getLogger(__name__)
_KEY = f"{DOMAIN}_beacons"
_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")
_BOOT = re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
_TOKEN = re.compile(r"[0-9a-f]{32}\Z")
_HEX = re.compile(r"(?:[0-9a-fA-F]{2}){0,31}\Z")
_STATUSES = {"disabled", "starting", "scanning", "paused", "unavailable"}
_REASONS = {None, "physical_sensors", "matter_commissioning", "boot_opt_in_required", "unsupported_hardware",
            "ownership_failed", "unsupported_firmware", "radio_error", "enrollment"}
MAX_BATCH_BYTES = 64 * 1024
MAX_OBSERVATIONS = 128
MAX_CANDIDATES = 80
DISCOVERY_TTL = 120
MAX_SAMPLE_AGE_MS = 5000
HEALTH_STALE_AFTER = 30
NEST_RSSI_SOURCE = "da14580_sdk5_estimate"
HCI_RSSI_SOURCE = "native_hci_dbm"
RECEIVER_TYPE = "google_wifi"
RECEIVER_TOPIC = "ble_receivers"


def is_receiver(entry):
    """A receiver entry never acquires thermostat behavior."""
    return entry.data.get("receiver_type") == RECEIVER_TYPE


def receiver_device(hass, entry):
    """Use the explicitly configured physical receiver, without a Nest alias."""
    return dr.async_get(hass).async_get_device(identifiers={(DOMAIN, f"ble_receiver:{entry.data['receiver_id']}")})


class BeaconReceiver:
    """Receiver-only runtime: no thermostat cards, commands or platforms."""

    def __init__(self, hass, entry):
        self.hass, self.entry = hass, entry
        self.beacons = Beacons(hass, entry)
        self.version = ""

    async def async_start(self):
        dr.async_get(self.hass).async_get_or_create(
            config_entry_id=self.entry.entry_id,
            identifiers={(DOMAIN, f"ble_receiver:{self.entry.data['receiver_id']}")},
            connections={(dr.CONNECTION_BLUETOOTH, self.entry.data["source"])},
            name=self.entry.title, manufacturer="Google", model="Google Wifi (Gale)",
        )
        self.beacons._unsubscribe.append(mqtt.async_subscribe_connection_status(self.hass, self.beacons.connected))
        try:
            await self.beacons.async_start()
            self.version = str((await async_get_integration(self.hass, DOMAIN)).version or "")
        except (Exception, asyncio.CancelledError):
            self.beacons.stop()
            raise

    @callback
    def async_stop(self):
        self.beacons.stop()


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _name(value) -> str:
    return "".join(c for c in str(value or "") if c.isprintable()).strip()[:72]


def _transport_age_ms(value, maximum):
    """An implausible device clock is not fresh presence evidence."""
    if not _integer(value, 1_577_836_800_000, 2**53 - 1):
        return None
    age = time.time() * 1000 - value
    return max(0, age) if -2000 <= age <= maximum else None


def _object(payload, maximum=MAX_BATCH_BYTES):
    if not isinstance(payload, (str, bytes)) or len(payload) > maximum:
        return None
    try:
        value = json.loads(payload)
    except (ValueError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def _approval(key, value):
    if not isinstance(key, str) or not isinstance(value, dict):
        return False
    if value.get("kind") == "private_ble":
        return (valid_phone_id(value.get("phone_id")) and key == f"private_ble:{value['phone_id']}"
                and value.get("identity_scope") == "irk" and value.get("identity") is None)
    if value.get("kind") == "broadcast":
        address = value.get("address")
        return (isinstance(address, str) and _ADDRESS.fullmatch(address) is not None
                and key in (f"observed:{address}", f"observed:{value.get('address_type')}:{address}")
                and value.get("address_type") in ("public", "random")
                and value.get("candidate_kind") in ("broadcast", "findmy_candidate", "airtag_candidate")
                and value.get("identity") is None and value.get("identity_scope") == "advertiser_address")
    identity = value.get("identity")
    if not isinstance(identity, dict):
        return False
    uuid = identity.get("uuid")
    if not isinstance(uuid, str):
        return False
    try:
        if str(UUID(uuid)) != uuid:
            return False
    except ValueError:
        return False
    major, minor = identity.get("major"), identity.get("minor")
    return (_integer(major, 0, 65535) and _integer(minor, 0, 65535)
            and key == f"ibeacon:{uuid}:{major}:{minor}")


def _manager(hass):
    if _KEY not in hass.data:
        hass.data[_KEY] = BeaconManager(hass)
    return hass.data[_KEY]


class BeaconManager:
    """A fleet-wide approval catalogue, without another presence engine."""

    def __init__(self, hass):
        self.hass = hass
        self.receivers = {}
        self.approved = {}
        self.candidates = {}
        self.ignored = set()
        self._store = Store(hass, 1, f"{DOMAIN}.beacons")
        self._lock = asyncio.Lock()
        self._enrollment_lock = asyncio.Lock()
        self._loaded = False
        self._parser = None
        self._parse_advertisement = None
        self.backend_error = None
        self.compat = IBeaconCompatibility(hass)
        self.observations = Observations()
        self._observation_save = None
        self._listeners = set()
        self._observation_tick = None
        self.entity_claims = {}
        self._advertised_names = {}
        self.calibrations = Calibrations()
        self._calibration_timers = {}
        self.service_entry = None
        self.phones = PrivatePhones(hass)
        self.phone_enrollment = PhoneEnrollment(self)
        self.greetings = BeaconGreetings(self)

    def owner_entry(self):
        entry = self.service_entry or shared_entry(self.hass)
        if entry is None or entry.disabled_by is not None:
            raise HomeAssistantError("Enable the Bluetooth beacons integration entry before adding a beacon.")
        return entry

    def picker_view(self):
        catalogue = self.catalogue(include_advanced=True)
        advanced = [row for row in catalogue if not row["picker_visible"]]
        rings = {row["key"]: row["ring"] for row in catalogue}
        return {"candidates": [row for row in catalogue if row["picker_visible"]],
                "private_identity": self.phones.view(),
                "greetings": self.greetings.metadata(),
                "advanced_candidates": advanced, "hidden_candidate_count": len(advanced),
                "approved": [{"key": key, **value, "ha_devices": self.approved_devices(key),
                              "telemetry": self.telemetry(key), "calibration": self.calibration(key),
                              "private_identity": self.phones.view(value["phone_id"]) if value.get("kind") == "private_ble" else None,
                              "person_assignment": self.greetings.assignment_view(key),
                              "ring": rings[key] if key in rings else describe_ring(self, key)}
                             for key, value in self.approved.items()]}

    def view(self):
        receivers = []
        for receiver in self.receivers.values():
            device = receiver._device()
            receivers.append({**receiver.health_view(), "entry_id": receiver.entry.entry_id,
                              "title": receiver.entry.title, "name": receiver.entry.title,
                              "generic": receiver.generic, "device_id": device.id if device else None,
                              "model": device.model if device else None})
        coverage = any(item["coverage"] for item in receivers)
        return {**self.picker_view(), "manager_only": True, "supported": True,
                "status": "receiving" if coverage else "idle", "coverage": coverage,
                "can_command": False, "receivers": receivers}

    async def async_load(self):
        async with self._lock:
            if self._loaded:
                return
            saved = await self._store.async_load() or {}
            approved = saved.get("approved") if isinstance(saved, dict) else None
            if isinstance(approved, dict):
                self.approved = {key: value for key, value in approved.items()
                                 if _approval(key, value)}
            if isinstance(saved, dict):
                self.observations.load(saved.get("observations"), self.approved, time.time())
                self.calibrations.load(saved.get("calibrations"), self.approved, time.time())
                self.greetings.load(saved.get("greetings"), self.approved, time.time())
            await self.phones.async_load(self.approved)
            self._sync_phone_calibrations()
            try:
                await async_get_integration_with_requirements(self.hass, "ibeacon")
                from bluetooth_data_tools import parse_advertisement_data_bytes
                from ibeacon_ble import iBeaconParser

                self._parse_advertisement = parse_advertisement_data_bytes
                self._parser = iBeaconParser()
                await self._parser.async_setup()
                await self.compat.async_install()
                if self.compat.error:
                    self.backend_error = self.compat.error
            except Exception as error:
                self.backend_error = "Home Assistant's Bluetooth beacon support could not be loaded."
                _LOGGER.warning("Beacon support unavailable (%s)", type(error).__name__)
            self._loaded = True

    def _data_to_save(self):
        return {"approved": self.approved, "observations": self.observations.serialize(self.approved),
                "calibrations": self.calibrations.serialize(self.approved), "greetings": self.greetings.serialize()}

    async def async_set_beacon_person(self, key, person_entity_id, *, greeting_enabled=False, proximity_m=1.0, greeting_name=""):
        async with self._enrollment_lock:
            return await self.greetings.async_assign(key, person_entity_id, greeting_enabled=greeting_enabled,
                                                      proximity_m=proximity_m, greeting_name=greeting_name)

    @callback
    def _save_observations(self, _now):
        self._observation_save = None
        self._store.async_delay_save(self._data_to_save, 0)
        self.phones.save_later()

    @callback
    def listen(self, listener):
        self._listeners.add(listener)
        if self._observation_tick is None:
            self._observation_tick = async_track_time_interval(self.hass, self._notify, timedelta(seconds=5))

        @callback
        def remove():
            self._listeners.discard(listener)
            if not self._listeners and self._observation_tick:
                self._observation_tick()
                self._observation_tick = None

        return remove

    @callback
    def _notify(self, _now):
        for listener in tuple(self._listeners):
            listener()

    def telemetry(self, key, address=None):
        if self.approved.get(key, {}).get("kind") == "private_ble":
            address = None
        result = self.observations.view(key, {receiver.source_id: receiver for receiver in self.receivers.values()},
                                        time.monotonic(), time.time(), address)
        result["calibration"] = self.calibration(key, address)
        return result

    def calibration(self, key, address=None):
        if self.approved.get(key, {}).get("kind") == "private_ble":
            address = None
        self._sync_phone_calibrations()
        receivers = {receiver.source_id: receiver for receiver in self.receivers.values()}
        now = time.monotonic()
        result = self.calibrations.view(key, self.observations.records, receivers, now, address)
        candidate = self.candidates.get(key)
        sources = []
        for item in (candidate or {}).get("sources", {}).values():
            if address is not None and item["address"] != address:
                continue
            receiver = receivers.get(item["source_id"])
            fresh = bool(receiver and receiver.operating and item.get("generation") == receiver._generation
                         and item.get("observed_boot_id") == receiver.state.get("boot_id")
                         and 0 <= now - item["last_seen_mono"] <= MAX_SAMPLE_AGE_MS / 1000)
            sources.append({name: item[name] for name in ("source_id", "title", "address", "address_type", "rssi_source")}
                           | {"current": fresh, "can_start": fresh and key in self.approved})
        present = {(item["source_id"], item["address"], item["address_type"], item["rssi_source"]) for item in sources}
        for item in result["records"] + result["captures"]:
            identity = item["source_id"], item["address"], item["address_type"], item["rssi_source"]
            if identity not in present:
                receiver = receivers.get(item["source_id"])
                sources.append({name: item[name] for name in ("source_id", "address", "address_type", "rssi_source")}
                               | {"title": receiver.entry.title if receiver else "Stored receiver", "current": False, "can_start": False})
                present.add(identity)
        result["sources"] = sorted(sources, key=lambda source: (not source["can_start"], source["title"]))
        return result

    def _sync_phone_calibrations(self):
        for row in self.calibrations.records.values():
            approval = self.approved.get(row["key"], {})
            if approval.get("kind") == "private_ble" and row["address_type"] == "random":
                self.phones.remember_reference(approval["phone_id"], row["address"], row["created_at"])
        self.phones.pinned_addresses = {(self.approved[row["key"]]["phone_id"], row["address"])
                                       for row in self.calibrations.records.values()
                                       if self.approved.get(row["key"], {}).get("kind") == "private_ble"}
        self.calibrations.identity_addresses = {key: self.phones.addresses(value["phone_id"])
                                                for key, value in self.approved.items() if value.get("kind") == "private_ble"}

    async def async_prepare_phone(self, name, irk, user_id):
        self.owner_entry()
        return self.phones.prepare(name, irk, user_id)

    def phone_status(self, token, user_id):
        return self.phones.pending_view(token, user_id)

    def cancel_phone(self, token, user_id):
        self.phones.cancel(token, user_id)

    async def async_enroll_phone(self, token, user_id):
        async with self._enrollment_lock:
            owner = self.owner_entry()
            identifier, name = await self.phones.async_commit(token, user_id)
            key = f"private_ble:{identifier}"
            approval = {"kind": "private_ble", "phone_id": identifier, "name": name,
                        "type_label": "Private Bluetooth phone", "identity_scope": "irk",
                        "identity": None, "approved_at": time.time()}
            registry = dr.async_get(self.hass)
            device = None
            try:
                device = registry.async_get_or_create(
                    config_entry_id=owner.entry_id, identifiers={(DOMAIN, self.monitor_identifier(approval))},
                    name=name, model="Private Bluetooth phone",
                )
                self.approved[key] = approval
                await self._store.async_save(self._data_to_save())
            except Exception:
                self.approved.pop(key, None)
                await self.phones.async_forget(identifier)
                if device is not None:
                    registry.async_remove_device(device.id)
                raise HomeAssistantError("The phone could not be added. Review Home Assistant's integration status before trying again.") from None
            self._notify(None)
            return {"key": key, "name": name, "ha_devices": self.approved_devices(key),
                    "private_identity": self.phones.view(identifier)}

    def _calibration_scope(self, key, source_id, address, address_type):
        if key not in self.approved:
            raise HomeAssistantError("Add this beacon to Home Assistant before calibrating it.")
        if not isinstance(address, str) or not _ADDRESS.fullmatch(address) or address_type not in ("public", "random"):
            raise HomeAssistantError("Choose an exact currently observed advertiser address and type.")
        if not isinstance(source_id, str):
            raise HomeAssistantError("Choose a receiver before calibrating.")

    async def async_start_calibration(self, key, source_id, address, address_type, reference_m):
        self._calibration_scope(key, source_id, address, address_type)
        source = next((item for item in self.calibration(key)["sources"] if item["source_id"] == source_id
                       and item["address"] == address and item["address_type"] == address_type and item["can_start"]), None)
        receiver = next((receiver for receiver in self.receivers.values() if receiver.source_id == source_id), None)
        if source is None or receiver is None:
            raise HomeAssistantError("Wait for a fresh observation from that exact receiver and address before recording calibration.")
        try:
            index = self.calibrations.start(key, receiver, address, address_type, reference_m, time.monotonic(), time.time())
        except ValueError as error:
            raise HomeAssistantError(str(error)) from error
        if index in self._calibration_timers:
            self._calibration_timers.pop(index)()

        async def finish(_now):
            self._calibration_timers.pop(index, None)
            current = next((item for item in self.receivers.values() if item.source_id == source_id), None)
            if self.calibrations.finish(index, current, time.time()):
                await self._store.async_save(self._data_to_save())

        self._calibration_timers[index] = async_call_later(self.hass, WINDOW_SECONDS, finish)

    def cancel_calibration(self, key, source_id, address, address_type):
        self._calibration_scope(key, source_id, address, address_type)
        self.calibrations.cancel(key, source_id, address, address_type)
        for index in list(self._calibration_timers):
            if index[:4] == (key, source_id, address, address_type):
                self._calibration_timers.pop(index)()

    async def async_clear_calibration(self, key, source_id, address, address_type):
        self.cancel_calibration(key, source_id, address, address_type)
        self.calibrations.clear(key, source_id, address, address_type)
        await self._store.async_save(self._data_to_save())

    def telemetry_devices(self):
        """Existing core devices only; fixed identities keep their actual address."""
        registry = dr.async_get(self.hass)
        result = []
        for key, approval in self.approved.items():
            identity = approval["identity"]
            if identity is None:
                device = registry.async_get_device(identifiers={(DOMAIN, self.monitor_identifier(approval))})
                if device:
                    result.append((key, device, None if approval.get("kind") == "private_ble" else approval["address"]))
                continue
            stem = f"{identity['uuid']}_{identity['major']}_{identity['minor']}"
            for device in registry.devices.values():
                matches = [value for domain, value in device.identifiers if domain == "ibeacon"
                           and (value == stem or value.startswith(stem + "_"))]
                if len(matches) != 1:
                    continue
                address = matches[0][len(stem) + 1:] if matches[0] != stem else None
                if address is not None and not _ADDRESS.fullmatch(address):
                    continue
                result.append((key, device, address))
        return result

    @staticmethod
    def monitor_identifier(approval):
        if approval.get("kind") == "private_ble":
            return f"private_ble:{approval['phone_id']}"
        return f"observed_beacon:{approval['address_type']}:{approval['address']}"

    def approved_devices(self, key):
        approval = self.approved[key]
        if approval["identity"] is not None:
            return self.ha_devices(approval["identity"])
        registry = er.async_get(self.hass)
        return [{"id": device.id, "name": device.name_by_user or device.name,
                 "entities": [entity.entity_id for entity in er.async_entries_for_device(registry, device.id)]}
                for item, device, _address in self.telemetry_devices() if item == key]

    def _trim(self):
        now = time.monotonic()
        self.candidates = {key: value for key, value in self.candidates.items()
                           if key in self.approved or now - value["last_seen_mono"] < DISCOVERY_TTL}
        while len(self.candidates) > MAX_CANDIDATES:
            removable = [key for key in self.candidates if key not in self.approved]
            if not removable:
                break
            del self.candidates[min(removable, key=lambda key: (PRIORITY[self.candidates[key]["kind"]], self.candidates[key]["last_seen_mono"]))]
        self._advertised_names = {key: value for key, value in self._advertised_names.items()
                                  if now - value[1] < DISCOVERY_TTL}
        while len(self._advertised_names) > MAX_CANDIDATES:
            self._advertised_names.pop(min(self._advertised_names, key=lambda key: self._advertised_names[key][1]))

    @callback
    def observe(self, receiver, observation, observed_mono):
        if self._parser is None or self._parse_advertisement is None or not receiver.operating:
            return
        raw = bytes.fromhex(observation["data_hex"])
        local_name, uuids, service_data, manufacturer_data, tx_power = self._parse_advertisement(raw)
        info = bluetooth.BluetoothServiceInfo(
            name=local_name or observation["address"], address=observation["address"],
            rssi=observation["rssi_dbm"], manufacturer_data=manufacturer_data,
            service_data=service_data, service_uuids=uuids, source=receiver.source or receiver.serial,
        )
        # The official parser's callback normally has this minimum-length guard.
        apple = manufacturer_data.get(0x004C, b"")
        beacon = self._parser.parse(info) if len(apple) >= 2 else None
        seen = time.time() - max(0, time.monotonic() - observed_mono)
        phone_id = self.phones.observe(observation, receiver, observed_mono, seen)
        if phone_id is not None and f"private_ble:{phone_id}" not in self.approved:
            phone_id = None
        advertiser = observation["address"], observation["address_type"]
        if local_name:
            self._advertised_names[advertiser] = (_name(local_name), observed_mono)
            for existing in self.candidates.values():
                if any((source["address"], source.get("address_type")) == advertiser for source in existing["sources"].values()):
                    existing["name"] = _name(local_name)
        advertised_name = _name(local_name) or self._advertised_names.get(advertiser, ("", 0))[0]
        identity = None
        if phone_id is not None:
            key = f"private_ble:{phone_id}"
            kind, label = "private_ble", "Private Bluetooth phone"
            advertised_name = self.approved[key]["name"]
        elif beacon is not None:
            identity = {"uuid": str(beacon.uuid).lower(), "major": beacon.major, "minor": beacon.minor}
            key = f"ibeacon:{identity['uuid']}:{identity['major']}:{identity['minor']}"
            kind, label = "ibeacon", "iBeacon"
        else:
            key = observed_key(observation["address"], observation["address_type"], self.approved)
            kind = findmy_kind(apple)
            label = LABELS[kind]
        selected = self.approved.get(key)
        if selected and selected.get("kind") == "broadcast" and selected["address_type"] != observation["address_type"]:
            return
        if key in self.approved and self.approved[key].get("kind") != "broadcast":
            self._sync_phone_calibrations()
            self.calibrations.observe(key, receiver, observation, observed_mono)
            if phone_id:
                receiver.forward_private(observation, observed_mono)
            else:
                receiver.forward(observation, observed_mono)
            if self.observations.observe(key, receiver, observation, observed_mono, time.monotonic(), time.time()):
                if self._observation_save is None:
                    self._store.async_delay_save(self._data_to_save, 30)
                    self._observation_save = async_call_later(self.hass, 30, self._save_observations)
        for monitor_key in (f"observed:{observation['address']}", f"observed:{observation['address_type']}:{observation['address']}"):
            monitor = self.approved.get(monitor_key)
            if monitor and monitor.get("kind") == "broadcast" and monitor["address_type"] == observation["address_type"]:
                self.calibrations.observe(monitor_key, receiver, observation, observed_mono)
                if self.observations.observe(monitor_key, receiver, observation, observed_mono, time.monotonic(), time.time()):
                    if self._observation_save is None:
                        self._store.async_delay_save(self._data_to_save, 30)
                        self._observation_save = async_call_later(self.hass, 30, self._save_observations)
        if key in self.ignored:
            return
        self._trim()

        if key in self.approved:
            self.greetings.observe(key, receiver, observation, observed_mono, distance(beacon))
        candidate = self.candidates.setdefault(key, {
            "key": key, "kind": kind, "type_label": label, "identity": identity,
            "name": advertised_name, "sources": {}, "first_seen": seen, "_format_seen": {},
        })
        candidate["_format_seen"][kind] = seen
        candidate["_format_seen"] = {name: stamp for name, stamp in candidate["_format_seen"].items() if seen - stamp < DISCOVERY_TTL}
        selected_kind = max(candidate["_format_seen"], key=lambda value: PRIORITY[value])
        candidate["kind"], candidate["type_label"] = selected_kind, LABELS[selected_kind]
        candidate["formats"] = [FORMATS[value] for value in sorted(candidate["_format_seen"], key=lambda value: -PRIORITY[value])]
        candidate["last_seen_mono"] = max(candidate.get("last_seen_mono", observed_mono), observed_mono)
        candidate["last_seen"] = max(candidate.get("last_seen", seen), seen)
        candidate["name"] = advertised_name or candidate["name"]
        if seen >= candidate["last_seen"]:
            candidate["address"], candidate["address_type"] = observation["address"], observation["address_type"]
        candidate["company_ids"] = sorted(manufacturer_data)
        from bleak.backends._manufacturers import MANUFACTURERS

        candidate["companies"] = [{"id": company, "name": MANUFACTURERS.get(company, "Unknown company identifier")}
                                  for company in sorted(manufacturer_data)]
        previous = candidate["sources"].get(receiver.serial)
        if (previous and previous.get("generation") == receiver._generation
                and previous.get("observed_boot_id") == receiver.state.get("boot_id")
                and observed_mono <= previous["last_seen_mono"]):
            return
        candidate["sources"][receiver.serial] = {
            "serial": receiver.serial, "title": receiver.entry.title, "address": observation["address"],
            "source_id": receiver.source_id, "source": receiver.source,
            "rssi": observation["rssi_dbm"], "rssi_raw": observation["rssi_raw"],
            "rssi_source": receiver.rssi_source, "last_seen": seen, "address_type": observation["address_type"],
            "observed_boot_id": receiver.state.get("boot_id"),
            "generation": receiver._generation,
            "last_seen_mono": observed_mono,
            "observation": observation if beacon is not None else {name: observation[name] for name in ("address", "address_type", "rssi_dbm", "rssi_raw", "age_ms", "samples")},
            **signal_window(previous, observation["rssi_dbm"], seen, receiver._generation), **distance(beacon),
        }
        self._trim()

    async def async_enroll(self, key):
        async with self._enrollment_lock:
            await self._async_enroll(key)

    async def async_monitor(self, key, *, acknowledge_identity_changes=False):
        """Explicit approval of one observed address, without stable-tag claims."""
        if acknowledge_identity_changes is not True:
            raise HomeAssistantError("Confirm that an advertiser address can change and does not establish a stable tag identity.")
        async with self._enrollment_lock:
            owner = self.owner_entry()
            if key in self.approved:
                raise HomeAssistantError("This advertiser address is already approved. Stop its existing monitor before changing its scope.")
            candidate = self.candidates.get(key)
            if (candidate is None or candidate["kind"] not in ("broadcast", "findmy_candidate", "airtag_candidate")
                    or key not in (f"observed:{candidate.get('address')}", f"observed:{candidate.get('address_type')}:{candidate.get('address')}")):
                raise HomeAssistantError("Choose an observed broadcast before approving an address monitor.")
            now = time.monotonic()
            current = []
            for source in candidate["sources"].values():
                receiver = self.receivers.get(source["serial"])
                if (receiver and receiver.operating and source.get("observed_boot_id") == receiver.state.get("boot_id")
                        and source.get("generation") == receiver._generation
                        and source["observation"]["address"] == candidate["address"]
                        and source["observation"]["address_type"] == candidate["address_type"]
                        and now - source["last_seen_mono"] <= MAX_SAMPLE_AGE_MS / 1000):
                    current.append((receiver, source))
            if not current:
                raise HomeAssistantError("Wait for a fresh broadcast from this address before approving it.")
            approval = {"kind": "broadcast", "candidate_kind": candidate["kind"],
                        "address": candidate["address"], "address_type": candidate["address_type"],
                        "type_label": candidate["type_label"], "name": candidate["name"],
                        "approved_at": time.time(), "identity_scope": "advertiser_address", "identity": None}
            if not _approval(key, approval):
                raise HomeAssistantError("The observed advertiser address could not be validated.")
            registry = dr.async_get(self.hass)
            identifier = (DOMAIN, self.monitor_identifier(approval))
            if registry.async_get_device(identifiers={identifier}) is None:
                registry.async_get_or_create(config_entry_id=owner.entry_id, identifiers={identifier},
                                             name=candidate["name"] or candidate["type_label"] or "Bluetooth beacon",
                                             model="Observed advertiser address")
            self.approved[key] = approval
            for receiver, source in current:
                self.observations.observe(key, receiver, source["observation"], source["last_seen_mono"], now, time.time())
            await self._store.async_save(self._data_to_save())

    async def _async_enroll(self, key):
        self.owner_entry()
        candidate = self.candidates.get(key)
        if candidate is None or candidate["kind"] != "ibeacon" or not candidate["identity"]:
            raise HomeAssistantError("Choose an iBeacon here. Use Add iPhone for compatible phones, or add other broadcasts by their observed address.")
        if self.backend_error or self.compat.error:
            raise HomeAssistantError(self.backend_error or self.compat.error)
        if not self.compat.ready:
            raise HomeAssistantError("Waiting for Home Assistant to refresh its native iBeacon callbacks.")
        await self._ensure_ibeacon(candidate["identity"]["uuid"])
        self.approved[key] = {"identity": candidate["identity"], "name": candidate["name"], "approved_at": time.time()}
        now = time.monotonic()
        for source in candidate["sources"].values():
            receiver = self.receivers.get(source["serial"])
            if (receiver and receiver.operating
                    and source.get("observed_boot_id") == receiver.state.get("boot_id")
                    and source.get("generation") == receiver._generation
                    and now - source["last_seen_mono"] <= MAX_SAMPLE_AGE_MS / 1000):
                receiver.forward(source["observation"], source["last_seen_mono"])
                self.observations.observe(key, receiver, source["observation"], source["last_seen_mono"], now, time.time())
        await self._store.async_save(self._data_to_save())

    async def _ensure_ibeacon(self, uuid):
        """Use the existing iBeacon Tracker flow and its supported UUID option."""
        hubs = [entry for entry in self.hass.config_entries.async_entries("ibeacon")
                if entry.source != "ignore"]
        if not hubs:
            result = await self.hass.config_entries.flow.async_init(
                "ibeacon", context={"source": SOURCE_USER}, data={},
            )
            if result["type"] != "create_entry":
                if result.get("flow_id") and result["type"] in ("form", "menu"):
                    self.hass.config_entries.flow.async_abort(result["flow_id"])
                raise HomeAssistantError("Set up Home Assistant's iBeacon Tracker integration before approving this beacon.")
            hubs = [result["result"]]
        hub = hubs[0]
        if hub.disabled_by is not None:
            raise HomeAssistantError("Home Assistant's iBeacon Tracker is disabled. Enable it in Devices & services first.")
        allowed = hub.options.get("allow_nameless_uuids", [])
        if uuid not in allowed:
            result = await self.hass.config_entries.options.async_init(
                hub.entry_id, data={"allow_nameless_uuids": list(allowed), "new_uuid": uuid},
            )
            if result["type"] != "create_entry":
                if result.get("flow_id") and result["type"] in ("form", "menu"):
                    self.hass.config_entries.options.async_abort(result["flow_id"])
                raise HomeAssistantError("Home Assistant did not accept this iBeacon UUID. Open iBeacon Tracker's options to review it.")

    def ha_devices(self, identity):
        """Only return registry devices actually created by the existing tracker."""
        stem = f"{identity['uuid']}_{identity['major']}_{identity['minor']}"
        devices = [device for device in dr.async_get(self.hass).devices.values()
                   if any(domain == "ibeacon" and (value == stem or value.startswith(stem + "_"))
                          for domain, value in device.identifiers)]
        registry = er.async_get(self.hass)
        return [{"id": device.id, "name": device.name_by_user or device.name,
                 "entities": [entity.entity_id for entity in er.async_entries_for_device(registry, device.id)]}
                for device in devices]

    async def async_forget(self, key):
        self.greetings.forget(key)
        if self.approved.get(key, {}).get("kind") == "private_ble":
            await self.phones.async_forget(self.approved[key]["phone_id"])
        self.approved.pop(key, None)
        self.observations.forget(key)
        self.calibrations.clear(key)
        for index in list(self._calibration_timers):
            if index[0] == key:
                self._calibration_timers.pop(index)()
        await self._store.async_save(self._data_to_save())
        self.candidates.pop(key, None)
        self._notify(None)

    def ignore(self, key):
        if key in self.approved:
            raise HomeAssistantError("Stop forwarding this approved beacon before ignoring it.")
        self.candidates.pop(key, None)
        self.ignored.add(key)
        if len(self.ignored) > MAX_CANDIDATES:
            self.ignored.clear()

    def catalogue(self, *, include_advanced=False):
        self._trim()
        now = time.monotonic()
        result = []
        for key, candidate in self.candidates.items():
            sources = [
                {name: value for name, value in source.items() if name not in ("observation", "last_seen_mono", "generation", "_signal_samples")}
                | {"age": max(0, now - source["last_seen_mono"]),
                   "receiver_coverage": bool((receiver := self.receivers.get(source["serial"])) and receiver.operating),
                   "coverage": bool(receiver and receiver.operating
                                    and source.get("observed_boot_id") == receiver.state.get("boot_id")
                                    and source.get("generation") == receiver._generation),
                   "observation_current": bool(receiver and receiver.operating
                                               and source.get("observed_boot_id") == receiver.state.get("boot_id")
                                               and source.get("generation") == receiver._generation
                                               and now - source["last_seen_mono"] <= MAX_SAMPLE_AGE_MS / 1000),
                   "area_id": receiver.area_id if receiver else None}
                for source in candidate["sources"].values()
                if now - source["last_seen_mono"] < DISCOVERY_TTL
            ]
            sources.sort(key=lambda source: (not source["observation_current"], -source["rssi"], -source["last_seen"]))
            strongest = next((source for source in sources if source["observation_current"]), None)
            latest = max(sources, key=lambda source: source["last_seen"]) if sources else None
            calibration = self.calibration(key)
            estimate = calibration["estimate"]
            calibrated_current = bool(estimate and any(source["observation_current"]
                                      and source["source_id"] == estimate["source_id"]
                                      and source["address"] == estimate["address"]
                                      and source["address_type"] == estimate["address_type"]
                                      and source["rssi_source"] == estimate["rssi_source"] for source in sources))
            advertised = next((self._advertised_names[(source["address"], source["address_type"])][0]
                               for source in sorted(sources, key=lambda source: source["last_seen"], reverse=True)
                               if (source["address"], source["address_type"]) in self._advertised_names), candidate["name"])
            formats = list(candidate.get("formats", []))
            if advertised and "Bluetooth advertisement" not in formats:
                formats.append("Bluetooth advertisement")
            ring = describe_ring(self, key)
            visible = key in self.approved or candidate["kind"] in ("ibeacon", "airtag_candidate") or ring["supported"]
            if ring["supported"] and candidate["kind"] == "broadcast":
                formats.append("Tile (Home Assistant)")
            result.append({
                **{name: value for name, value in candidate.items() if name not in ("sources", "last_seen_mono", "_format_seen")},
                "name": advertised or ring.get("device_name") or "", "formats": formats, "sources": sources,
                "type_label": "Tile (Home Assistant)" if ring["supported"] and candidate["kind"] == "broadcast" else candidate["type_label"],
                "picker_visible": visible,
                "last_rssi": latest["rssi"] if latest else None,
                "sample_count": sum(source["sample_count"] for source in sources),
                "rssi_min": min((source["rssi_min"] for source in sources), default=None),
                "rssi_max": max((source["rssi_max"] for source in sources), default=None),
                "strongest_current": strongest is not None,
                "strongest_rssi": strongest["rssi"] if strongest else None,
                "strongest_receiver": {name: strongest[name] for name in ("source_id", "title")} if strongest else None,
                **({name: strongest[name] for name in ("distance_m", "distance_unknown_reason", "distance_method", "distance_quality", "distance_below_one_m")}
                   if strongest else {"distance_m": None, "distance_unknown_reason": "no_current_measurement",
                                      "distance_method": None, "distance_quality": None, "distance_below_one_m": False}),
                **({"distance_m": estimate["distance_m"], "distance_unknown_reason": None,
                    "distance_method": estimate["method"], "distance_quality": estimate["quality"], "distance_below_one_m": False,
                    "distance_receiver": {"source_id": estimate["source_id"], "title": estimate["title"]}}
                   if calibrated_current else {"distance_receiver": {name: strongest[name] for name in ("source_id", "title")} if strongest else None}),
                "calibration": calibration,
                "identify": {name: latest[name] for name in ("source_id", "window_id", "first_seen", "last_seen", "sample_count", "first_rssi", "last_rssi", "rssi_min", "rssi_max", "delta_db", "window_s")} if latest else None,
                "age": max(0, now - candidate["last_seen_mono"]), "approved": key in self.approved,
                "ha_devices": self.approved_devices(key) if key in self.approved else self.ha_devices(candidate["identity"]) if candidate["identity"] else [],
                "telemetry": self.telemetry(key) if key in self.approved else None,
                "private_identity": self.phones.view(candidate["key"].split(":", 1)[1]) if candidate["kind"] == "private_ble" else None,
                "person_assignment": self.greetings.assignment_view(key) if key in self.approved else None,
                "ring": ring,
            })
        # Name/scan-response packets from an already represented iBeacon address
        # enrich that row rather than adding a second generic picker item.
        known_addresses = {(source["address"], source["address_type"]) for row in result if row["kind"] in ("ibeacon", "private_ble")
                           for source in row["sources"]}
        result = [row for row in result if row["approved"] or row["kind"] == "ibeacon"
                  or (row["address"], row["address_type"]) not in known_addresses]
        return sorted((row for row in result if include_advanced or row["picker_visible"]),
                      key=lambda value: (not value["approved"], value["strongest_rssi"] is None,
                                         -(value["strongest_rssi"] or -128), value["age"]))


class Beacons:
    """One real receiver and its bounded MQTT advertisement stream."""

    def __init__(self, hass, entry):
        self.hass, self.entry = hass, entry
        self.generic = is_receiver(entry)
        self.serial = entry.data["receiver_id"] if self.generic else entry.data["serial"]
        self.source_id = f"ble_receiver:{self.serial}" if self.generic else f"nestlocal:{self.serial}"
        self.base = f"{RECEIVER_TOPIC if self.generic else TOPIC_PREFIX}/{self.serial}"
        self.rssi_source = HCI_RSSI_SOURCE if self.generic else NEST_RSSI_SOURCE
        self.manager = _manager(hass)
        # HA scanner sources are opaque; pucks retain their real HCI identity.
        self.source = entry.data["source"] if self.generic else f"{DOMAIN}:{self.serial}"
        self.supported = True if self.generic else None
        self.state = {}
        self._state_mono = None
        self._state_retained = True
        self._state_transport_age = 0
        self._command_token = None
        self._report_error = None
        self._last_batch_mono = None
        self._sequence = None
        self._retired_boots = set()
        self._online = None
        self._connected = True
        self._invalid = False
        self._scanner = None
        self._scanner_error = None
        self._scanner_cleanup = []
        self._unsubscribe = []
        self._state_timeout = None
        self._generation = uuid4().hex
        self.greeting_supported = False

    async def async_start(self):
        await self.manager.async_load()
        try:
            self.manager.receivers[self.serial] = self
            self.manager.compat.receiver_started(self)
            for suffix, handler in (("beacons/state", self._receive_state),
                                    ("beacons/advertisements", self._receive_batch),
                                    ("availability", self._availability)):
                self._unsubscribe.append(await mqtt.async_subscribe(self.hass, f"{self.base}/{suffix}", handler))
            await self.manager.phone_enrollment.async_attach(self)
            self._ensure_scanner()
        except (Exception, asyncio.CancelledError):
            self.stop()
            raise

    @callback
    def stop(self):
        self.manager.phone_enrollment.detach(self)
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe.clear()
        if self._state_timeout:
            self._state_timeout()
            self._state_timeout = None
        self._stop_scanner()
        if self.manager.receivers.get(self.serial) is self:
            self.manager.receivers.pop(self.serial)
        self.manager.compat.receiver_stopped(self)

    @callback
    def configure(self, capabilities):
        greeting = (capabilities or {}).get("greeting")
        self.greeting_supported = bool(not self.generic and isinstance(greeting, dict)
            and type(greeting.get("schema")) is int and greeting["schema"] == 1 and greeting.get("command") == "greeting"
            and type(greeting.get("max_text_chars")) is int and greeting["max_text_chars"] >= 80
            and type(greeting.get("max_ttl_ms")) is int and greeting["max_ttl_ms"] >= 8000)
        capability = (capabilities or {}).get("ble_beacons")
        self.supported = bool(isinstance(capability, dict) and type(capability.get("schema")) is int
                              and capability["schema"] == 1 and capability.get("advertisement_only") is True
                              and capability.get("stable_identity") == "home_assistant") if capabilities is not None else None
        self._ensure_scanner()

    @callback
    def connected(self, connected):
        self._connected = connected
        if not connected:
            self.manager.phone_enrollment.disconnected(self)
            self._command_token = None
            self._invalid = True
        self._ensure_scanner()

    @property
    def discovering(self):
        return bool(self._state_mono is not None and self.state.get("discovery_remaining_s", 0)
                    - self._state_transport_age - (time.monotonic() - self._state_mono) > 0)

    @property
    def operating(self):
        return bool(self.supported and self._connected and self._online is True
                    and not self._invalid and self._state_mono is not None and not self._state_retained
                    and self._state_transport_age + time.monotonic() - self._state_mono <= HEALTH_STALE_AFTER
                    and self.state.get("status") == "scanning" and self.state.get("prepared")
                    and self.state.get("supported")
                    and (self.state.get("enabled") or self.discovering))

    @callback
    def _ensure_scanner(self):
        """Register a real receiver with HA; never fabricate a beacon address."""
        if not self.operating:
            self._stop_scanner()
            return
        if self.source and not bluetooth.async_remote_scanner_enabled(self.hass, self.source, self.entry.entry_id):
            self._stop_scanner()
            return
        if self._scanner is not None or self.manager.backend_error or self.supported is not True:
            return
        device = self._device()
        if device is None:
            self._scanner_error = "Waiting for this receiver's Home Assistant device before registering its Bluetooth receiver."
            return
        source = self.source
        if not bluetooth.async_remote_scanner_enabled(self.hass, source, self.entry.entry_id):
            return
        unsubscribe = None
        try:
            mode = bluetooth.BluetoothScanningMode.PASSIVE
            scanner = bluetooth.BaseHaRemoteScanner(source, f"Plumage {self.entry.title}", connectable=False,
                                                   requested_mode=mode, current_mode=mode)
            unsubscribe = bluetooth.async_register_scanner(
                self.hass, scanner, source_domain=DOMAIN, source_model=device.model or ("Google Wifi (Gale)" if self.generic else "Nest Thermostat"),
                source_config_entry_id=self.entry.entry_id, source_device_id=device.id,
            )
            cleanup = scanner.async_setup()
            self._scanner = scanner
            self._scanner_cleanup = [cleanup, unsubscribe]
            self._scanner_error = None
            scanner.scanning = self.operating
            self.manager.compat.scanner_ready(self)
        except Exception as error:
            if unsubscribe:
                unsubscribe()
            self._scanner = None
            self._scanner_error = "The Home Assistant Bluetooth receiver could not be registered."
            _LOGGER.warning("Beacon receiver registration unavailable (%s)", type(error).__name__)

    def _device(self):
        if self.generic:
            return receiver_device(self.hass, self.entry)
        from .config_flow import thermostats

        return thermostats(self.hass).get(self.serial)

    @property
    def area_id(self):
        device = self._device()
        return getattr(device, "area_id", None) if device else None

    @property
    def observation_status(self):
        if not self._connected or self._online is False:
            return "offline"
        if self._invalid:
            return "invalid"
        if self._state_mono is None:
            return "unknown"
        if self._state_transport_age + time.monotonic() - self._state_mono > HEALTH_STALE_AFTER:
            return "expired"
        if self.operating:
            return "receiving"
        return self.state.get("status", "unknown")

    @callback
    def _stop_scanner(self):
        self._generation = uuid4().hex
        if self._scanner:
            self._scanner.scanning = False
        for cleanup in self._scanner_cleanup:
            cleanup()
        self._scanner_cleanup.clear()
        self._scanner = None

    @callback
    def forward(self, observation, observed_mono):
        self._forward(observation, observed_mono, require_ibeacon=True)

    @callback
    def forward_private(self, observation, observed_mono):
        """Only the IRK-matched approved phone path calls this native feed."""
        self._forward(observation, observed_mono, require_ibeacon=False)

    def _forward(self, observation, observed_mono, *, require_ibeacon):
        self._ensure_scanner()
        if self._scanner is None or not self.operating or require_ibeacon and not self.manager.compat.ready:
            return
        from bluetooth_data_tools import monotonic_time_coarse

        age = max(0, time.monotonic() - observed_mono)
        self._scanner._async_on_raw_advertisement(
            observation["address"], observation["rssi_dbm"], bytes.fromhex(observation["data_hex"]),
            {"source": self.source, "address_type": observation["address_type"],
             "rssi_source": self.rssi_source, "source_id": self.source_id,
             "area_id": self.area_id}, monotonic_time_coarse() - age,
        )

    @callback
    def _availability(self, message):
        if message.payload in ("online", "offline", b"online", b"offline"):
            self._online = message.payload in ("online", b"online")
            if not self._online:
                self.manager.phone_enrollment.disconnected(self)
            self._ensure_scanner()

    @callback
    def _receive_state(self, message):
        state = _object(message.payload, 8192)
        transport_age = _transport_age_ms(state.get("published_at_ms"), HEALTH_STALE_AFTER * 1000) if state else None
        if (state is None or type(state.get("schema")) is not int or state["schema"] != 1
                or not isinstance(state.get("boot_id"), str) or not _BOOT.fullmatch(state["boot_id"])
                or any(type(state.get(key)) is not bool for key in ("enabled", "prepared", "supported"))
                or not isinstance(state.get("status"), str) or state["status"] not in _STATUSES
                or not (state.get("reason") is None or isinstance(state.get("reason"), str) and state["reason"] in _REASONS)
                or state.get("rssi_source") != self.rssi_source
                or not isinstance(state.get("command_token"), str) or not _TOKEN.fullmatch(state["command_token"])
                or transport_age is None
                or not _integer(state.get("discovery_remaining_s"), 0, 120)):
            self._invalid = True
            self._command_token = None
            self._report_error = "Waiting for a fresh receiver report with valid device time and command session."
            self._ensure_scanner()
            return
        boot = state["boot_id"]
        if boot in self._retired_boots:
            return
        if self.state and boot != self.state.get("boot_id"):
            self._stop_scanner()
            self._retired_boots.add(self.state["boot_id"])
            self._sequence = None
            self._last_batch_mono = None
            if len(self._retired_boots) > 16:
                self._retired_boots.clear()
        if self._command_token is not None and state["command_token"] != self._command_token:
            self._stop_scanner()
            self._last_batch_mono = None
        self.state = {key: state[key] for key in ("boot_id", "enabled", "prepared", "supported", "status",
                                                 "reason", "discovery_remaining_s")}
        self._state_mono, self._state_retained = time.monotonic(), message.retain
        self._state_transport_age = transport_age / 1000
        self._command_token = state["command_token"]
        self._invalid = False
        self._report_error = None
        if self._state_timeout:
            self._state_timeout()
        self._state_timeout = async_call_later(self.hass, HEALTH_STALE_AFTER - self._state_transport_age + 1, self._expired)
        self._ensure_scanner()
        if self._scanner:
            self._scanner.scanning = self.operating

    @callback
    def _expired(self, _now):
        self._state_timeout = None
        self._ensure_scanner()

    @callback
    def device_reported(self, _state):
        self._ensure_scanner()

    @callback
    def _receive_batch(self, message):
        if message.retain or not self.operating:
            return
        batch = _object(message.payload)
        transport_age = _transport_age_ms(batch.get("published_at_ms"), MAX_SAMPLE_AGE_MS) if batch else None
        if (batch is None or type(batch.get("schema")) is not int or batch["schema"] != 1
                or transport_age is None
                or batch.get("boot_id") != self.state.get("boot_id")
                or not _integer(batch.get("sequence"), 0, 2**64 - 1)
                or self._sequence is not None and batch["sequence"] <= self._sequence
                or not isinstance(batch.get("observations"), list) or len(batch["observations"]) > MAX_OBSERVATIONS):
            return
        observations = []
        for item in batch["observations"]:
            if (not isinstance(item, dict) or not isinstance(item.get("address"), str)
                    or not _ADDRESS.fullmatch(item["address"])
                    or item.get("address_type") not in ("public", "random")
                    or not isinstance(item.get("data_hex"), str) or not _HEX.fullmatch(item["data_hex"])
                    or not self._valid_rssi(item)
                    or not _integer(item.get("rssi_dbm"), -128, 20)
                    or not _integer(item.get("age_ms"), 0, MAX_SAMPLE_AGE_MS)
                    or item["age_ms"] + transport_age > MAX_SAMPLE_AGE_MS
                    or not _integer(item.get("samples"), 1, 65535)):
                continue
            observations.append(item)
        self._sequence = batch["sequence"]
        self._last_batch_mono = time.monotonic()
        for item in observations:
            try:
                self.manager.observe(self, item, self._last_batch_mono - (transport_age + item["age_ms"]) / 1000)
            except (ValueError, IndexError, KeyError, TypeError):
                continue

    def _valid_rssi(self, item):
        raw = item.get("rssi_raw")
        if self.rssi_source == HCI_RSSI_SOURCE:
            return _integer(raw, -127, 20) and raw == item.get("rssi_dbm")
        return _integer(raw, 0, 255)

    def require_command(self, *, prepared=False):
        if self.supported is not True:
            raise HomeAssistantError("This receiver does not report Bluetooth beacon support.")
        if not self.can_command:
            raise HomeAssistantError("Waiting for a fresh live receiver report before sending a command.")
        if prepared and not (self.state.get("prepared") and self.state.get("supported")):
            raise HomeAssistantError("This receiver is not prepared for Bluetooth beacon reception.")

    async def async_command(self, *, enabled=None, discovery_seconds=None):
        self.require_command()
        payload = {"command_token": self._command_token}
        if enabled is not None:
            payload["enabled"] = enabled
        if discovery_seconds is not None:
            payload["discovery_seconds"] = discovery_seconds
            if discovery_seconds:
                self.manager.ignored.clear()
        try:
            await mqtt.async_publish(self.hass, f"{self.base}/set/beacons", json.dumps(payload), retain=False)
        except Exception as error:
            raise HomeAssistantError("The beacon request could not be sent. Wait for a fresh receiver report and retry.") from error

    @property
    def can_command(self):
        return bool(self.supported and self._command_token is not None and self._state_mono is not None
                    and not self._state_retained and self._connected and self._online is True
                    and not self._invalid and self._state_transport_age + time.monotonic() - self._state_mono <= HEALTH_STALE_AFTER)

    def health_view(self):
        now = time.monotonic()
        return {
            **self.state, "supported": self.supported,
            "source": self.source, "source_id": self.source_id, "rssi_source": self.rssi_source,
            "greeting_supported": self.greeting_supported,
            "area_id": self.area_id, "coverage": self.operating, "scanner_registered": self._scanner is not None,
            "can_command": self.can_command,
            "backend_error": self.manager.backend_error or self.manager.compat.error or self._scanner_error
                             or ("Waiting for Home Assistant to refresh its native iBeacon callbacks."
                                 if not self.manager.compat.ready else None),
            "native_expiry_compat": self.manager.compat.view(),
            "ha_receiver_enabled": bluetooth.async_remote_scanner_enabled(self.hass, self.source, self.entry.entry_id) if self.source else None,
            "broker_connected": self._connected, "online": self._online,
            "invalid_report": self._invalid, "state_retained": self._state_retained,
            "report_error": self._report_error,
            "state_age": max(0, self._state_transport_age + now - self._state_mono) if self._state_mono is not None else None,
            "state_stale": self._state_mono is not None and self._state_transport_age + now - self._state_mono > HEALTH_STALE_AFTER,
            "last_batch_age": max(0, now - self._last_batch_mono) if self._last_batch_mono is not None else None,
            "discovery_remaining_s": max(0, math.ceil(self.state.get("discovery_remaining_s", 0)
                                                       - self._state_transport_age - (now - self._state_mono))) if self._state_mono else 0,
        }

    def view(self):
        return {**self.health_view(), **self.manager.picker_view()}
