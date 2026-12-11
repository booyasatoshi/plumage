"""Native HA private-BLE callback policy, with scanner I/O substituted."""

import importlib
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.components.device_tracker import BaseScannerEntity


ROOT = Path(__file__).parents[1] / "custom_components/plumage"
NAME = "_plumage_phone_tracker_contract"
package = ModuleType(NAME)
package.__path__ = [str(ROOT)]
sys.modules[NAME] = package
bluetooth = ModuleType("homeassistant.components.bluetooth")
bluetooth.__path__ = []
bluetooth.BluetoothScanningMode = SimpleNamespace(ACTIVE="active")
bluetooth.BluetoothChange = SimpleNamespace(ADVERTISEMENT="advertisement")
bluetooth.BluetoothServiceInfoBleak = object
bluetooth.BluetoothCallback = object
bluetooth.async_register_callback = Mock(return_value=Mock())
bluetooth.async_discovered_service_info = Mock(return_value=[])
bluetooth.async_track_unavailable = Mock(return_value=Mock())
bluetooth.async_get_learned_advertising_interval = Mock(return_value=None)
bluetooth.async_get_fallback_availability_interval = Mock(return_value=None)
match = ModuleType("homeassistant.components.bluetooth.match")
match.BluetoothCallbackMatcher = lambda **kwargs: kwargs
with patch.dict(sys.modules, {bluetooth.__name__: bluetooth, match.__name__: match}):
    native = importlib.import_module("homeassistant.components.private_ble_device.coordinator")

stub = ModuleType(f"{NAME}.beacons")
stub._manager = lambda hass: None
sys.modules[stub.__name__] = stub
service = ModuleType(f"{NAME}.beacon_service")
service.is_beacon_manager = lambda entry: True
sys.modules[service.__name__] = service

with patch.dict(sys.modules, {bluetooth.__name__: bluetooth, match.__name__: match, native.__name__: native}):
    spec = importlib.util.spec_from_file_location(f"{NAME}.device_tracker", ROOT / "device_tracker.py")
    tracker = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = tracker
    spec.loader.exec_module(tracker)
spec = importlib.util.spec_from_file_location(f"{NAME}.private_ble_identity", ROOT / "private_ble_identity.py")
identity = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = identity
spec.loader.exec_module(identity)


class NativePhoneTrackerTest(unittest.IsolatedAsyncioTestCase):
    async def test_native_resolution_and_unavailable_callbacks_without_extra_integration(self):
        store = SimpleNamespace(async_save=AsyncMock(), async_load=AsyncMock(return_value=None))
        clock = SimpleNamespace(monotonic=lambda: 1000, time=lambda: 1_800_000_000)
        with patch.object(identity, "Store", return_value=store), patch.object(identity, "time", clock):
            phones = identity.PrivatePhones(SimpleNamespace())
            receiver = SimpleNamespace(source_id="nest:test", source="plumage:test", operating=True,
                                       _generation="first", state={"boot_id": "first"}, entry=SimpleNamespace(title="Nest"))
            pending = phones.prepare("Phone", "0" * 32, "owner")
            item = {"address": "40:01:02:0A:C4:A6", "address_type": "random"}
            phones.observe(item, receiver, 1000, 1_800_000_000)
            identifier, _name = await phones.async_commit(pending["token"], "owner")
            key = f"private_ble:{identifier}"
            manager = SimpleNamespace(phones=phones, receivers={"nest": receiver}, approved={key: {}}, listen=Mock(return_value=Mock()))
            entity = tracker.PrivatePhoneTracker(manager, key, SimpleNamespace(id="real-device"), identifier)
            entity.hass = SimpleNamespace(data={})
            entity.async_write_ha_state = Mock()
            callbacks = []
            entity.async_on_remove = callbacks.append
            coordinator = native.PrivateDevicesCoordinator(entity.hass)
            with patch.object(tracker, "async_get_coordinator", return_value=coordinator), patch.object(tracker, "async_last_service_info", return_value=None):
                await entity.async_added_to_hass()
            self.assertIsInstance(entity, BaseScannerEntity)
            self.assertFalse(entity.available)
            self.assertFalse(entity.is_connected)
            wrong = SimpleNamespace(address="40:00:00:D2:74:CE", source=receiver.source)
            coordinator._async_track_service_info(wrong, "advertisement")
            self.assertFalse(entity.is_connected)
            info = SimpleNamespace(address=item["address"], source=receiver.source)
            self.assertTrue(phones.accepts_info(identifier, info))
            self.assertEqual(len(coordinator._irks), 1)
            self.assertEqual(sum(len(items) for items in coordinator._service_info_callbacks.values()), 1)
            coordinator._async_track_service_info(info, "advertisement")
            self.assertIn(info.address, coordinator._mac_to_irk)
            self.assertTrue(entity.is_connected)
            self.assertTrue(entity.available)
            self.assertNotIn("0" * 32, entity.unique_id)
            self.assertNotIn("0" * 32, str(entity.extra_state_attributes))
            # Native coordinator (not a Plumage timer) delivers learned-expiry.
            coordinator._async_track_unavailable(info)
            self.assertFalse(entity.is_connected)
            self.assertTrue(entity.available)
            phones.observe({**item, "address": "40:02:03:D2:74:CE"}, receiver, 1000, 1_800_000_000)
            rotated = SimpleNamespace(address="40:02:03:D2:74:CE", source=receiver.source)
            coordinator._async_track_service_info(rotated, "advertisement")
            self.assertTrue(entity.is_connected)
            receiver.operating = False
            entity._coverage_changed()
            self.assertFalse(entity.available)
            receiver.operating, receiver._generation = True, "new-session"
            entity._coverage_changed()
            self.assertFalse(entity.available)
            self.assertFalse(entity.is_connected)
            # Stale callback/cache from the old receiver session cannot restore home.
            coordinator._async_track_service_info(rotated, "advertisement")
            self.assertFalse(entity.is_connected)
            phones.observe({**item, "address": "40:02:03:D2:74:CE"}, receiver, 1001, 1_800_000_001)
            with patch.object(identity, "time", SimpleNamespace(monotonic=lambda: 1001, time=lambda: 1_800_000_001)):
                coordinator._async_track_service_info(rotated, "advertisement")
            self.assertTrue(entity.available)
            self.assertTrue(entity.is_connected)
            manager.approved.clear()
            entity._coverage_changed()
            self.assertFalse(entity.available)
            self.assertEqual(coordinator._irks, {})
            for cleanup in reversed(callbacks):
                cleanup()


if __name__ == "__main__":
    unittest.main()
