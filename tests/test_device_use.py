"""Old role choices cannot gate cards or room feeds; no live I/O."""

import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).parents[1] / "custom_components/plumage"
NAME = "_plumage_device_use_contract"
package = ModuleType(NAME)
package.__path__ = [str(ROOT)]
sys.modules[NAME] = package


def load(child):
    spec = importlib.util.spec_from_file_location(f"{NAME}.{child}", ROOT / f"{child}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


const = load("const")
model = load("display_policy")
mqtt = ModuleType("homeassistant.components.mqtt")
mqtt.async_publish = AsyncMock()
config_flow = ModuleType(f"{NAME}.config_flow")
config_flow.thermostats = Mock()
with patch.dict(sys.modules, {mqtt.__name__: mqtt, config_flow.__name__: config_flow}):
    feeds = load("feeds")


def function(filename, name, namespace, parent=None):
    """Use actual functions while isolating unrelated platform import/setup I/O."""
    tree = ast.parse((ROOT / filename).read_text())
    body = next(node.body for node in tree.body if isinstance(node, ast.ClassDef) and node.name == parent) if parent else tree.body
    node = next(node for node in body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name)
    node.decorator_list = []
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), node], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(ROOT / filename), "exec"), namespace)
    return namespace[name]


class DisplayPolicyTest(unittest.IsolatedAsyncioTestCase):
    def test_old_choices_cannot_hide_cards_or_erase_preferences(self):
        for use in (None, "controller", "unassigned", "thermostat"):
            options = {"entities": ["climate.other", "light.room"], "wake": "thermostat",
                       "room_sensor": "sensor.room", "thermostat": 1, "show_thermostat": True}
            if use is not None:
                options["device_use"] = use
            before = deepcopy(options)
            self.assertTrue(model.show_own_card(options))
            self.assertFalse(model.show_own_card({**options, "show_thermostat": False}))
            self.assertEqual(options, before)

    def test_saves_drop_only_obsolete_role_choice(self):
        namespace = {name: value for name, value in vars(const).items() if not name.startswith("_")}
        namespace["cards"] = SimpleNamespace(limit_settings=lambda *_args: None, camera_settings=lambda *_args: None,
                                               settings_lock=lambda *_args: None, room_settings=lambda *_args: None)
        options_from = function("config_flow.py", "options_from", namespace)
        values = {"entities": ["climate.other"], "device_use": "controller", "wake": "thermostat",
                  "room_sensor": "sensor.other", "thermostat": 1, "show_thermostat": False}
        corrected = options_from(values)
        self.assertNotIn("device_use", corrected)
        self.assertEqual(corrected["entities"], ["climate.other"])
        self.assertEqual(corrected["room_sensor"], "sensor.other")
        self.assertEqual(corrected["wake"], "thermostat")
        self.assertEqual(corrected["thermostat"], 1)
        self.assertFalse(corrected["show_thermostat"])

    async def test_new_entry_has_no_role_question_or_default(self):
        namespace = {name: value for name, value in vars(const).items() if not name.startswith("_")}
        namespace.update(options_from=lambda value: value, _title=lambda *_args: "Nest")
        step = function("config_flow.py", "async_step_cards", namespace, "PlumageConfigFlow")
        flow = SimpleNamespace(_serial="SERIAL", hass=SimpleNamespace(), async_create_entry=Mock(return_value="created"))
        self.assertEqual(await step(flow, {"entities": []}), "created")
        self.assertNotIn("device_use", flow.async_create_entry.call_args.kwargs["options"])

    async def test_saved_controller_choice_keeps_supported_room_feed(self):
        hass = SimpleNamespace(states=SimpleNamespace(get=lambda _entity: SimpleNamespace(state="21", attributes={"unit_of_measurement": "°C"})))
        for use in ("controller", "unassigned", "thermostat"):
            mqtt.async_publish.reset_mock()
            feed = feeds.Feeds(hass, "SERIAL", {"device_use": use, "room_sensor": "sensor.room"})
            with patch.object(feeds, "acts_as_thermostat", return_value=True), patch.object(feeds, "regulates_from_a_sensor", return_value=True), patch.object(feeds.ir, "async_delete_issue"):
                await feed.async_send_room()
            mqtt.async_publish.assert_awaited_once()
            self.assertEqual(mqtt.async_publish.await_args.args[1:3], ("nestlocal/SERIAL/set/external_temperature", "21.0"))

    def test_network_tracker_registry_mac_and_unknown_hardware(self):
        tracker = SimpleNamespace(entity_id="device_tracker.nest", attributes={"ip": "192.0.2.7"})
        tracker_entry = SimpleNamespace(device_id="router-device")
        tracker_device = SimpleNamespace(connections={("mac", "AA-BB-CC-DD-EE-FF")})
        namespace = {"_hardware_details": lambda running: running.device_state,
                     "dr": SimpleNamespace(CONNECTION_NETWORK_MAC="mac", async_get=lambda _hass: SimpleNamespace(async_get=lambda _id: tracker_device)),
                     "er": SimpleNamespace(async_get=lambda _hass: SimpleNamespace(async_get=lambda _id: tracker_entry))}
        namespace["_mac_address"] = function("panel.py", "_mac_address", {})
        details = function("panel.py", "_device_details", namespace)
        hass = SimpleNamespace(states=SimpleNamespace(async_all=lambda _domain: [tracker], get=lambda _id: None))
        running = SimpleNamespace(device_state={"local_ip": "192.0.2.7", "mac_address": "unknown", "backplate_attached": None}, capabilities={})
        device = SimpleNamespace(serial_number="SERIAL", connections=set())
        result = details(hass, device, [], running)
        self.assertEqual(result["mac_address"], "aa:bb:cc:dd:ee:ff")
        self.assertIsNone(result["hardware"]["backplate_attached"])
        tracker.attributes["ip"] = "192.0.2.99"
        self.assertIsNone(details(hass, device, [], running)["mac_address"])


if __name__ == "__main__":
    unittest.main()
