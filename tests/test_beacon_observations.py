"""In-memory observation/attachment safeguards; no BLE or Home Assistant I/O."""

import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest


ROOT = Path(__file__).parents[1] / "custom_components/plumage"


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


model = load("_beacon_observations_test", "beacon_observations.py")
KEY = "ibeacon:e2c56db5-dffb-48d2-b060-d0f5a71096e0:7:42"
FIRST = "C0:00:00:00:00:01"
SECOND = "C0:00:00:00:00:02"


class ObservationTest(unittest.TestCase):
    def setUp(self):
        self.model = model.Observations()
        self.now = 1000.0
        self.wall = 1_800_000_000.0
        self.receiver = SimpleNamespace(source_id="nestlocal:test", entry=SimpleNamespace(title="Dining"),
                                        rssi_source="estimate", _generation="first", operating=True,
                                        observation_status="receiving")
        self.receivers = {self.receiver.source_id: self.receiver}

    def observe(self, offset, rssi=-60, address=FIRST, receiver=None):
        receiver = receiver or self.receiver
        return self.model.observe(KEY, receiver, {"address": address, "rssi_dbm": rssi},
                                  self.now + offset, self.now + offset, self.wall + offset)

    def view(self, offset=0, address=None):
        return self.model.view(KEY, self.receivers, self.now + offset, self.wall + offset, address)

    def test_unseen_approved_and_restored_measurement_never_fake_live(self):
        self.assertIsNone(self.view()["last_seen"])
        self.assertEqual(self.view()["signal_change"]["state"], "unknown")
        self.observe(0)
        rows = self.model.serialize({KEY: {}})
        restored = model.Observations()
        restored.load(rows, {KEY: {}}, self.wall + 1)
        value = restored.view(KEY, self.receivers, self.now + 1, self.wall + 1)
        self.assertEqual(value["last_seen"], self.wall)
        self.assertEqual(value["last_rssi"], -60)
        self.assertTrue(value["historical"])
        self.assertFalse(value["measurement_live"])
        self.assertEqual(value["signal_change"]["state"], "unknown")

    def test_latest_not_strongest_and_fixed_mac_siblings_are_isolated(self):
        self.observe(0, -40)
        self.observe(1, -85, SECOND)
        self.assertEqual(self.view(1)["last_rssi"], -85)
        self.assertEqual(self.view(1, FIRST)["last_rssi"], -40)
        self.assertEqual(self.view(1, SECOND)["last_rssi"], -85)
        self.assertFalse(self.observe(0.5, -20, SECOND))
        self.assertEqual(self.view(1, SECOND)["last_rssi"], -85)

    def test_signal_change_needs_same_source_evidence_and_resets_after_gap(self):
        for offset in range(5):
            self.observe(offset, -75)
        self.assertEqual(self.view(4)["signal_change"]["state"], "steady")
        other = SimpleNamespace(**vars(self.receiver))
        other.source_id = "wifi:other"
        other.entry = SimpleNamespace(title="Wifi")
        self.receivers[other.source_id] = other
        self.observe(5, -30, receiver=other)
        self.assertFalse(self.view(5)["signal_change"]["active"])
        for offset in range(5, 10):
            self.observe(offset, -40)
        value = self.view(9)
        self.assertTrue(value["signal_change"]["active"])
        self.assertEqual(value["signal_change"]["source_id"], self.receiver.source_id)
        self.observe(40, -40)
        self.assertEqual(self.view(40)["signal_change"]["state"], "unknown")

    def test_stale_or_offline_coverage_does_not_hide_history_or_assert_signal(self):
        self.observe(0)
        value = self.view(16)
        self.assertFalse(value["measurement_live"])
        self.assertEqual(value["receiver_count"], 0)
        self.assertEqual(value["last_rssi"], -60)
        self.receiver.operating = False
        self.receiver.observation_status = "offline"
        value = self.view(17)
        self.assertFalse(value["coverage"])
        self.assertEqual(value["sources"][0]["receiver_status"], "offline")
        self.assertEqual(value["signal_change"]["state"], "unknown")

    def test_real_ha_attachment_uses_existing_device_without_device_info(self):
        package = ModuleType("_beacon_entity_test")
        package.__path__ = [str(ROOT)]
        sys.modules[package.__name__] = package
        stub = ModuleType(package.__name__ + ".beacons")
        stub._manager = lambda hass: None
        sys.modules[stub.__name__] = stub
        entities = load(package.__name__ + ".beacon_entities", "beacon_entities.py")
        from homeassistant.helpers.entity_platform import EntityPlatform

        device = SimpleNamespace(id="existing-core-device", name_by_user="User's renamed beacon")
        entity = entities.BeaconObservationSensor(None, KEY, device, FIRST, "last_seen", "Last seen", "mdi:clock")
        self.assertIsNone(entity.device_info)
        result = EntityPlatform._async_get_entity_device(SimpleNamespace(), entity, "plumage-entry", None)
        self.assertIs(result, device)
        self.assertEqual(device.name_by_user, "User's renamed beacon")


if __name__ == "__main__":
    unittest.main()
