"""Observation entities on existing approved-beacon devices, without a tracker."""

from __future__ import annotations

import json

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT, UnitOfLength
from homeassistant.core import callback
from homeassistant.helpers.entity import Entity
from homeassistant.util import dt as dt_util

from .beacons import _manager
from .beacon_service import is_beacon_manager

SENSORS = {
    "last_seen": ("Last seen", "mdi:clock-outline"),
    "last_rssi": ("Last signal", "mdi:signal"),
    "last_smoothed_rssi": ("Smoothed signal", "mdi:signal-variant"),
    "last_receiver": ("Last receiver", "mdi:access-point"),
    "receiver_count": ("Receiver count", "mdi:access-point-network"),
    "calibrated_distance": ("Calibrated distance", "mdi:ruler"),
    "calibration_status": ("Calibration status", "mdi:map-marker-distance"),
}
BINARIES = {"signal_change": ("Signal change", "mdi:signal-distance-variant"),
            "recent_observation": ("Recent observation", "mdi:bluetooth")}


async def async_setup_beacon_entities(hass, entry, add, domain):
    """One fleet-wide entity set per actual device; no registry device creation."""
    if not is_beacon_manager(entry):
        return
    manager = _manager(hass)
    owned = set()
    descriptions = SENSORS if domain == "sensor" else BINARIES

    @callback
    def sync():
        pending = []
        for key, device, address in manager.telemetry_devices():
            for metric, (name, icon) in descriptions.items():
                unique = f"beacon_observation:{device.id}:{metric}"
                claim = (domain, unique)
                if claim in manager.entity_claims:
                    continue
                manager.entity_claims[claim] = entry.entry_id
                owned.add(claim)
                cls = BeaconObservationSensor if domain == "sensor" else BeaconObservationBinary
                pending.append(cls(manager, key, device, address, metric, name, icon))
        if pending:
            add(pending)

    @callback
    def unload():
        for claim in owned:
            if manager.entity_claims.get(claim) == entry.entry_id:
                manager.entity_claims.pop(claim)

    entry.async_on_unload(manager.listen(sync))
    entry.async_on_unload(unload)
    sync()


class BeaconObservationEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager, key, device, address, metric, name, icon):
        self.manager, self.key, self.address, self.metric = manager, key, address, metric
        # EntityPlatform accepts this actual device directly when device_info is None.
        self.device_entry = device
        self._attr_unique_id = f"beacon_observation:{device.id}:{metric}"
        self._attr_name, self._attr_icon = name, icon
        self._last_written = None

    @property
    def observation(self):
        return self.manager.telemetry(self.key, self.address)

    @property
    def available(self):
        return self.key in self.manager.approved

    @property
    def extra_state_attributes(self):
        value = self.observation
        last = value["last_receiver"] or {}
        source = next((source for source in value["sources"] if source["source_id"] == last.get("source_id")), {})
        attrs = {"measurement_current": value["measurement_live"], "historical": value["historical"],
                "receiver_coverage": value["coverage"], "receiver_source": last.get("source_id"),
                "receiver_status": source.get("receiver_status", "unknown"),
                "rssi_source": last.get("rssi_source"), "last_observed_at": value["last_seen"]}
        if self.metric in ("calibrated_distance", "calibration_status"):
            calibration = value["calibration"]
            estimate = calibration["estimate"] or {}
            attrs.update(calibration_status=calibration["status"], receiver_source=estimate.get("source_id"),
                         rssi_source=estimate.get("rssi_source"), distance_method=estimate.get("method"),
                         reference_m=estimate.get("reference_m"), reference_rssi=estimate.get("reference_rssi"),
                         path_loss_exponent=estimate.get("path_loss_exponent"), quality="rough_estimate")
        return attrs

    async def async_added_to_hass(self):
        self.async_on_remove(self.manager.listen(self._changed))

    @callback
    def _changed(self):
        value = self.native_value if isinstance(self, SensorEntity) else self.is_on
        fingerprint = (str(value), self.available, json.dumps(self.extra_state_attributes, sort_keys=True))
        if fingerprint != self._last_written:
            self._last_written = fingerprint
            self.async_write_ha_state()


class BeaconObservationSensor(BeaconObservationEntity, SensorEntity):
    def __init__(self, *args):
        super().__init__(*args)
        if self.metric == "last_seen":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        elif self.metric in ("last_rssi", "last_smoothed_rssi"):
            self._attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
            self._attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
            self._attr_suggested_display_precision = 0 if self.metric == "last_rssi" else 1
        elif self.metric == "calibrated_distance":
            self._attr_device_class = SensorDeviceClass.DISTANCE
            self._attr_native_unit_of_measurement = UnitOfLength.METERS
            self._attr_suggested_display_precision = 1
        elif self.metric == "calibration_status":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ["not_calibrated", "collecting", "calibrated", "waiting_for_observation", "failed"]
        self._attr_entity_registry_enabled_default = self.metric != "last_smoothed_rssi"

    @property
    def native_value(self):
        if self.metric == "calibrated_distance":
            estimate = self.observation["calibration"]["estimate"]
            return estimate["distance_m"] if estimate else None
        if self.metric == "calibration_status":
            return self.observation["calibration"]["status"]
        value = self.observation[self.metric]
        if self.metric == "last_seen":
            return dt_util.utc_from_timestamp(value) if value is not None else None
        if self.metric == "last_receiver":
            return value["title"] if value else None
        return value

    @property
    def available(self):
        return (super().available and (self.metric != "receiver_count" or self.observation["coverage"])
                and (self.metric != "calibrated_distance" or self.observation["calibration"]["estimate"] is not None))


class BeaconObservationBinary(BeaconObservationEntity, BinarySensorEntity):
    @property
    def available(self):
        value = self.observation
        return super().available and (value["coverage"] if self.metric == "recent_observation"
                                      else value["signal_change"]["state"] != "unknown")

    @property
    def is_on(self):
        value = self.observation
        return value["measurement_live"] if self.metric == "recent_observation" else value["signal_change"]["active"]

    @property
    def extra_state_attributes(self):
        attrs = super().extra_state_attributes
        if self.metric == "signal_change":
            value = self.observation["signal_change"]
            attrs.update(signal_source=value["source_id"], delta_db=value["delta_db"],
                         interpretation="RF signal change only; interference, obstruction and rotation can cause it.")
        return attrs
