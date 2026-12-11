"""Independent beacon ownership using real HA registries, without live I/O."""

import asyncio
from copy import deepcopy
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.config_entries import ConfigEntry, ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er, frame


def load_service():
    name = "_shared_beacon_registry_contract"
    root = Path(__file__).parents[1] / "custom_components/plumage"
    package = ModuleType(name)
    package.__path__ = [str(root)]
    sys.modules[name] = package
    spec = importlib.util.spec_from_file_location(f"{name}.beacon_service", root / "beacon_service.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


service = load_service()


def config_entry(identifier, domain="plumage", role=None, disabled_by=None):
    return ConfigEntry(domain=domain, entry_id=identifier, title=identifier, data={"entry_role": role} if role else {},
                       options={}, source="user", unique_id=identifier, version=1, minor_version=1,
                       discovery_keys={}, subentries_data=[], disabled_by=disabled_by)


class SharedRegistryTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.hass = HomeAssistant(self.folder.name)
        frame.async_setup(self.hass)
        # Deprecation reporting otherwise loads integration metadata; registry
        # operations themselves remain the real installed HA implementation.
        issue_metadata = patch.object(frame, "async_suggest_report_issue", return_value="local regression")
        issue_metadata.start()
        self.addCleanup(issue_metadata.stop)
        self.old = config_entry("receiver-entry")
        self.shared = config_entry("shared-entry", role="beacons")
        self.native = config_entry("native-ibeacon", "ibeacon")
        self.entries = {entry.entry_id: entry for entry in (self.old, self.shared, self.native)}
        self.hass.config_entries = SimpleNamespace(
            async_wait_initialized=AsyncMock(),
            async_get_entry=lambda identifier: self.entries.get(identifier),
            async_entries=lambda domain=None, **_kwargs: [entry for entry in self.entries.values() if domain is None or entry.domain == domain],
        )
        self.devices = dr.DeviceRegistry(self.hass)
        self.entities = er.EntityRegistry(self.hass)
        self.hass.data[dr.DATA_REGISTRY] = self.devices
        self.hass.data[er.DATA_REGISTRY] = self.entities
        with patch.object(self.devices._store, "async_load", new=AsyncMock(return_value=None)), patch.object(self.entities._store, "async_load", new=AsyncMock(return_value=None)):
            await self.devices.async_load()
            await self.entities.async_load()
        self.devices.async_schedule_save = Mock()
        self.entities.async_schedule_save = Mock()

    async def asyncTearDown(self):
        await self.hass.async_block_till_done()
        self.folder.cleanup()

    async def test_move_preserves_ids_names_disables_and_survives_receiver_deletion(self):
        receiver = self.devices.async_get_or_create(config_entry_id=self.old.entry_id,
                                                     identifiers={("plumage", "receiver:fixture")}, name="Receiver")
        receiver_sensor = self.entities.async_get_or_create("sensor", "plumage", "receiver_status",
                                                            config_entry=self.old, device_id=receiver.id)
        approval = {"kind": "broadcast", "address": "C0:00:00:00:00:01", "address_type": "random", "name": "Advertised name"}
        identifier = ("plumage", "observed_beacon:random:C0:00:00:00:00:01")
        raw = self.devices.async_get_or_create(config_entry_id=self.old.entry_id, identifiers={identifier}, name="Original")
        raw = self.devices.async_update_device(raw.id, name_by_user="My renamed tag", disabled_by=dr.DeviceEntryDisabler.USER)
        raw_sensor = self.entities.async_get_or_create("sensor", "plumage", f"beacon_observation:{raw.id}:last_seen",
                                                       config_entry=self.old, device_id=raw.id, original_name="Last seen")
        raw_sensor = self.entities.async_update_entity(raw_sensor.entity_id, name="My custom name", disabled_by=er.RegistryEntryDisabler.USER)
        native = self.devices.async_get_or_create(config_entry_id=self.native.entry_id, identifiers={("ibeacon", "native-identity")}, name="Core tag")
        native_sensor = self.entities.async_get_or_create("sensor", "plumage", f"beacon_observation:{native.id}:last_rssi",
                                                          config_entry=self.old, device_id=native.id)
        native_sensor = self.entities.async_update_entity(native_sensor.entity_id, disabled_by=er.RegistryEntryDisabler.INTEGRATION)
        core_sensor = self.entities.async_get_or_create("sensor", "ibeacon", "native_rssi", config_entry=self.native, device_id=native.id)
        manager = SimpleNamespace(approved={"observed:test": approval},
                                  calibrations={"fixture": {"reference_m": 1.0, "median_rssi": -60}},
                                  monitor_identifier=lambda item: identifier[1])
        saved_approvals, saved_calibrations = deepcopy(manager.approved), deepcopy(manager.calibrations)
        result = service.migrate_registry(self.hass, self.shared, manager)
        await self.hass.async_block_till_done()
        self.assertEqual(result, {"moved_entities": 2, "moved_devices": 1})
        moved = self.devices.async_get(raw.id)
        self.assertEqual((moved.id, moved.name_by_user, moved.disabled_by, moved.config_entry_id),
                         (raw.id, "My renamed tag", dr.DeviceEntryDisabler.USER, self.shared.entry_id))
        after = self.entities.async_get(raw_sensor.entity_id)
        self.assertEqual((after.id, after.unique_id, after.name, after.disabled_by, after.config_entry_id),
                         (raw_sensor.id, raw_sensor.unique_id, "My custom name", er.RegistryEntryDisabler.USER, self.shared.entry_id))
        self.assertEqual(self.entities.async_get(native_sensor.entity_id).config_entry_id, self.shared.entry_id)
        self.assertEqual(self.entities.async_get(native_sensor.entity_id).disabled_by, er.RegistryEntryDisabler.INTEGRATION)
        self.assertEqual(self.entities.async_get(core_sensor.entity_id).config_entry_id, self.native.entry_id)
        self.assertEqual(self.devices.async_get(native.id).config_entry_id, self.native.entry_id)
        self.assertEqual(service.migrate_registry(self.hass, self.shared, manager),
                         {"moved_entities": 0, "moved_devices": 0})
        self.devices.async_clear_config_entry(self.old.entry_id, "plumage")
        self.entities.async_clear_config_entry(self.old.entry_id)
        await self.hass.async_block_till_done()
        self.assertIsNotNone(self.devices.async_get(raw.id))
        self.assertIsNotNone(self.entities.async_get(raw_sensor.entity_id))
        self.assertIsNotNone(self.devices.async_get(native.id))
        self.assertIsNotNone(self.entities.async_get(native_sensor.entity_id))
        self.assertIsNotNone(self.entities.async_get(core_sensor.entity_id))
        self.assertIsNone(self.devices.async_get(receiver.id))
        self.assertIsNone(self.entities.async_get(receiver_sensor.entity_id))
        self.assertEqual(manager.approved, saved_approvals)
        self.assertEqual(manager.calibrations, saved_calibrations)

    async def test_singleton_creation_is_serialized_and_disabled_entry_is_respected(self):
        created = []
        self.entries.pop(self.shared.entry_id)

        async def flow(*_args, **_kwargs):
            await asyncio.sleep(0)
            created.append(self.shared)
            self.entries[self.shared.entry_id] = self.shared
            return {"type": "create_entry", "result": self.shared}

        self.hass.config_entries.flow = SimpleNamespace(async_init=AsyncMock(side_effect=flow))
        first, second = await asyncio.gather(service.async_ensure_shared_entry(self.hass), service.async_ensure_shared_entry(self.hass))
        self.assertIs(first, second)
        self.assertEqual(len(created), 1)
        self.assertEqual(first.data, {"entry_role": "beacons"})
        self.hass.config_entries.flow.async_init.reset_mock()
        disabled = config_entry(self.shared.entry_id, role="beacons", disabled_by=ConfigEntryDisabler.USER)
        self.entries[self.shared.entry_id] = disabled
        self.assertIs(await service.async_ensure_shared_entry(self.hass), disabled)
        self.assertEqual(disabled.disabled_by, ConfigEntryDisabler.USER)
        self.hass.config_entries.flow.async_init.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
