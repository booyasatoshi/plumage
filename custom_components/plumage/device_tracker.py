"""Phone presence using HA's existing private-BLE coordinator and expiry."""

from homeassistant.components import bluetooth
from homeassistant.components.device_tracker import BaseScannerEntity, SourceType
from homeassistant.components.private_ble_device.coordinator import async_get_coordinator, async_last_service_info
from homeassistant.core import callback

from .beacon_service import is_beacon_manager
from .beacons import _manager


async def async_setup_entry(hass, entry, async_add_entities):
    if not is_beacon_manager(entry):
        return
    manager = _manager(hass)
    claims = set()

    @callback
    def sync():
        pending = []
        for key, device, _address in manager.telemetry_devices():
            approval = manager.approved[key]
            if approval.get("kind") != "private_ble" or manager.phones.key_for(approval["phone_id"]) is None:
                continue
            claim = "device_tracker", f"private_ble_tracker:{approval['phone_id']}"
            if claim in manager.entity_claims:
                continue
            manager.entity_claims[claim] = entry.entry_id
            claims.add(claim)
            pending.append(PrivatePhoneTracker(manager, key, device, approval["phone_id"]))
        if pending:
            async_add_entities(pending)

    @callback
    def unload():
        for claim in claims:
            if manager.entity_claims.get(claim) == entry.entry_id:
                manager.entity_claims.pop(claim)

    entry.async_on_unload(manager.listen(sync))
    entry.async_on_unload(unload)
    sync()


class PrivatePhoneTracker(BaseScannerEntity):
    """No custom away timer; native HA unavailable callbacks own that decision."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_name = "Bluetooth presence"
    _attr_source_type = SourceType.BLUETOOTH_LE

    def __init__(self, manager, key, device, identifier):
        self.manager, self.key, self.identifier = manager, key, identifier
        self.device_entry = device
        self._attr_unique_id = f"private_ble_tracker:{identifier}"
        self._last_info = None
        self._evidence = False
        self._coverage_sessions = {}
        self._last_state = None
        self._native_cleanup = None

    def _sessions(self):
        return {receiver.source_id: receiver._generation for receiver in self.manager.receivers.values() if receiver.operating}

    @property
    def available(self):
        return self.key in self.manager.approved and self._evidence and bool(self._sessions())

    @property
    def is_connected(self):
        return self._last_info is not None

    @property
    def extra_state_attributes(self):
        return {"identity_scope": "irk", "presence_policy": "home_assistant_private_ble",
                "receiver_coverage": bool(self._sessions()),
                "current_address": self._last_info.address if self._last_info else None,
                "source": self._last_info.source if self._last_info else None,
                "note": "A phone can stop advertising while asleep; BLE absence alone does not prove a person has left."}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        irk = self.manager.phones.key_for(self.identifier)
        if irk is None:
            return
        coordinator = async_get_coordinator(self.hass)
        cleanups = [coordinator.async_track_service_info(self._received, irk),
                    coordinator.async_track_unavailable(self._unavailable, irk)]

        @callback
        def cleanup():
            while cleanups:
                cleanups.pop()()

        self._native_cleanup = cleanup
        self.async_on_remove(cleanup)
        self.async_on_remove(self.manager.listen(self._coverage_changed))
        # Only accept a real current-session packet proved by this manager. A
        # restored last-seen record or unrelated HA cache never creates "home".
        info = async_last_service_info(self.hass, irk)
        if info is not None:
            self._received(info, bluetooth.BluetoothChange.ADVERTISEMENT)

    @callback
    def _received(self, info, _change):
        if not self.manager.phones.accepts_info(self.identifier, info):
            return
        self._last_info = info
        self._evidence = True
        self._coverage_sessions = self._sessions()
        self._write_changed()

    @callback
    def _unavailable(self, _info):
        self._last_info = None
        self._coverage_changed()

    @callback
    def _coverage_changed(self):
        sessions = self._sessions()
        if self.key not in self.manager.approved and self._native_cleanup:
            self._native_cleanup()
        if self.key not in self.manager.approved or not any(sessions.get(source) == generation for source, generation in self._coverage_sessions.items()):
            self._evidence = False
            self._last_info = None
        self._write_changed()

    def _write_changed(self):
        state = self.available, self.is_connected, tuple(sorted(self.extra_state_attributes.items()))
        if state != self._last_state:
            self._last_state = state
            self.async_write_ha_state()
