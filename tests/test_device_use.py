"""Explicit display use preserves native HVAC and saved settings; no live I/O."""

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
model = load("device_use")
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


class DeviceUseTest(unittest.IsolatedAsyncioTestCase):
    def test_only_fresh_current_intent_ack_confirms_controller_and_warning_state(self):
        entry = SimpleNamespace(options={"device_use": "controller"})
        controller = model.DeviceUse(entry)
        controller.configure({"device_use": {"schema": 1, "field": "device_use", "persistent": True,
            "controller_display": True, "request_field": "device_use_request_id", "state_topic": "ui/device_use",
            "values": ["unassigned", "controller", "thermostat"]}})
        self.assertEqual(controller.view()["status"], "waiting_for_report")
        shown = {}
        controller.decorate(shown, entry.options)
        request = shown["device_use_request_id"]
        now = 1_800_000_000.0
        ack = {"schema": 1, "device_use": "controller", "request_id": request, "revision": 1,
               "boot_id": "boot-one", "published_at_ms": int(now * 1000),
               "backplate_attached": False, "off_base_warning": "suppressed"}
        with patch.object(model, "time", SimpleNamespace(time=lambda: now, monotonic=lambda: 100)):
            controller._receive(SimpleNamespace(payload=json.dumps(ack), retain=True))
            self.assertEqual(controller.view()["reported_use"], "controller")
            self.assertNotEqual(controller.view()["status"], "applied")
            controller._receive(SimpleNamespace(payload=json.dumps({**ack, "request_id": "previous-intent"}), retain=False))
            self.assertFalse(controller.view()["ack_current"])
            controller._receive(SimpleNamespace(payload=json.dumps(ack), retain=False))
            self.assertEqual(controller.view()["status"], "applied")
            self.assertTrue(controller.view()["off_base_warning_suppressed"])
            controller._receive(SimpleNamespace(payload=json.dumps({**ack, "revision": 0, "device_use": "thermostat"}), retain=False))
            self.assertEqual(controller.view()["status"], "applied")
            controller._receive(SimpleNamespace(payload=json.dumps({**ack, "revision": 2, "request_id": None}), retain=False))
            self.assertFalse(controller.view()["ack_current"])
            controller._receive(SimpleNamespace(payload=json.dumps({**ack, "revision": 3}), retain=False))
            entry.options = {"device_use": "thermostat"}
            self.assertFalse(controller.view()["ack_current"])
            entry.options = {"device_use": "controller"}
            next_payload = {}
            controller.decorate(next_payload, entry.options)
            self.assertNotEqual(next_payload["device_use_request_id"], request)
            controller.connected(False)
            self.assertFalse(controller.view()["ack_current"])
            controller.connected(True)
            controller.decorate(next_payload, entry.options)
            ack.update(request_id=next_payload["device_use_request_id"], revision=4)
            controller._receive(SimpleNamespace(payload=json.dumps(ack), retain=False))
            self.assertTrue(controller.view()["ack_current"])
        with patch.object(model, "time", SimpleNamespace(time=lambda: now + 66, monotonic=lambda: 166)):
            self.assertFalse(controller.view()["ack_current"])
        legacy = model.DeviceUse(SimpleNamespace(options={}))
        shown = {}
        legacy.decorate(shown, {})
        self.assertNotIn("device_use_request_id", shown)

    def test_legacy_absence_is_unassigned_without_changing_previous_behavior(self):
        options = {"entities": ["light.room"], "wake": "thermostat", "room_sensor": "sensor.room",
                   "thermostat": 1, "show_thermostat": True}
        before = deepcopy(options)
        entry = SimpleNamespace(options=options)
        status = model.DeviceUse(entry).view()
        self.assertEqual(status["selected"], "unassigned")
        self.assertEqual(status["effective"], "legacy")
        self.assertTrue(status["legacy_behavior"])
        self.assertTrue(status["native_controls"])
        shown = {"wake": "thermostat", "thermostat_picture": "@thermostat"}
        model.apply_display_use(shown, options)
        self.assertNotIn("device_use", shown)
        self.assertEqual(shown["wake"], "thermostat")
        self.assertEqual(options, before)

    def test_controller_hides_only_effective_own_payload_and_preserves_preferences(self):
        options = {"device_use": "controller", "show_thermostat": True, "wake": "thermostat",
                   "room_sensor": "sensor.room", "thermostat": 2, "rooms": {const.OWN_LIMITS: [{"entity": "sensor.other"}]}}
        before = deepcopy(options)
        shown = {"wake": "thermostat", "cards": [{"id": "climate.another_room"}], "thermostat_picture": "@thermostat",
                 "thermostat_name": "Nest", "thermostat_limits": {}, "thermostat_rooms": []}
        model.apply_display_use(shown, options)
        self.assertEqual(shown["device_use"], "controller")
        self.assertFalse(shown["show_thermostat"])
        self.assertEqual(shown["wake"], "chooser")
        self.assertEqual(shown["cards"], [{"id": "climate.another_room"}])
        self.assertNotIn("thermostat_picture", shown)
        self.assertEqual(options, before)
        self.assertFalse(model.native_controls(options))
        self.assertFalse(model.show_own_card({"device_use": "unassigned"}))
        self.assertTrue(model.show_own_card({"device_use": "thermostat"}))
        self.assertFalse(model.show_own_card({"device_use": "thermostat", "show_thermostat": False}))

    def test_options_and_new_flow_defaults_preserve_legacy_absence(self):
        namespace = {name: value for name, value in vars(const).items() if not name.startswith("_")}
        namespace["cards"] = SimpleNamespace(limit_settings=lambda *_args: None, camera_settings=lambda *_args: None,
                                               settings_lock=lambda *_args: None, room_settings=lambda *_args: None)
        options_from = function("config_flow.py", "options_from", namespace)
        self.assertNotIn("device_use", options_from({"entities": []}))
        self.assertEqual(options_from({"entities": [], "device_use": "controller"})["device_use"], "controller")
        self.assertNotIn("device_use", options_from({"device_use": "invalid"}))

    async def test_new_entry_starts_unassigned_and_use_change_forces_feed_reload(self):
        namespace = {name: value for name, value in vars(const).items() if not name.startswith("_")}
        namespace.update(options_from=lambda value: value, _title=lambda *_args: "Nest")
        step = function("config_flow.py", "async_step_cards", namespace, "PlumageConfigFlow")
        flow = SimpleNamespace(_serial="SERIAL", hass=SimpleNamespace(), async_create_entry=Mock(return_value="created"))
        self.assertEqual(await step(flow, {"entities": []}), "created")
        self.assertEqual(flow.async_create_entry.call_args.kwargs["options"]["device_use"], "unassigned")
        runtime = SimpleNamespace(entities=[], weather=None,
            feeds=SimpleNamespace(weather_sensors={}, thermometer=None, room=None, device_use="legacy"), async_wake_changed=AsyncMock())
        entry = SimpleNamespace(options={"entities": [], "device_use": "controller"}, runtime_data=runtime, entry_id="entry")
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_reload=AsyncMock()))
        reload_runtime = function("__init__.py", "_reload", {**namespace, "effective_use": model.effective_use})
        await reload_runtime(hass, entry)
        hass.config_entries.async_reload.assert_awaited_once_with("entry")
        runtime.async_wake_changed.assert_not_awaited()

    async def test_controller_and_explicit_unassigned_never_send_room_temperature(self):
        hass = SimpleNamespace(states=SimpleNamespace(get=lambda _entity: SimpleNamespace(state="21", attributes={"unit_of_measurement": "°C"})))
        mqtt.async_publish.reset_mock()
        for use in ("controller", "unassigned"):
            feed = feeds.Feeds(hass, "SERIAL", {"device_use": use, "room_sensor": "sensor.room"})
            with patch.object(feeds, "acts_as_thermostat", side_effect=AssertionError("native role must not be queried")), patch.object(feeds.ir, "async_delete_issue"):
                await feed.async_send_room()
        mqtt.async_publish.assert_not_awaited()
        entry = SimpleNamespace(options={"room_sensor": "sensor.room"})
        feed = feeds.Feeds(hass, "SERIAL", dict(entry.options), entry=entry)
        entry.options = {**entry.options, "device_use": "controller"}
        with patch.object(feeds, "acts_as_thermostat", side_effect=AssertionError("old queued feed must stop immediately")), patch.object(feeds.ir, "async_delete_issue"):
            await feed.async_send_room()
        mqtt.async_publish.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
