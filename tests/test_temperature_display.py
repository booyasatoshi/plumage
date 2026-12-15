"""Per-Nest display preferences through normalization, save schema and UI payload.

Uses actual source functions and Home Assistant websocket validation while
isolating unrelated registries, renderers and runtime I/O. No broker is used.
"""

from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

ROOT = Path(__file__).parents[1] / "custom_components/plumage"
spec = importlib.util.spec_from_file_location("_temperature_display_const", ROOT / "const.py")
const = importlib.util.module_from_spec(spec)
spec.loader.exec_module(const)


def source_function(filename, name, namespace, parent=None, decorated=False):
    tree = ast.parse((ROOT / filename).read_text())
    body = next(node.body for node in tree.body if isinstance(node, ast.ClassDef) and node.name == parent) if parent else tree.body
    node = next(node for node in body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name)
    if not decorated:
        node.decorator_list = []
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), node], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(ROOT / filename), "exec"), namespace)
    return namespace[name]


def namespace():
    values = {key: value for key, value in vars(const).items() if not key.startswith("_")}
    values.update(vol=vol, json=json, cv=cv, callback=callback, websocket_api=websocket_api,
                  ConfigEntryState=ConfigEntryState, ALARM_SETTINGS=vol.Schema({}))
    panel_tree = ast.parse((ROOT / "panel.py").read_text())
    name_length = next(node for node in panel_tree.body if isinstance(node, ast.Assign)
                       and any(isinstance(target, ast.Name) and target.id == "NAME_LENGTH" for target in node.targets))
    values["NAME_LENGTH"] = ast.literal_eval(name_length.value)
    values["cards"] = SimpleNamespace(
        limit_settings=lambda *_args: None, camera_settings=lambda *_args: None,
        settings_lock=lambda *_args: None, room_settings=lambda *_args: None,
        cards=lambda *_args: {"cards": [], "wake": 0},
    )
    return values


class TemperatureDisplayTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.ns = namespace()
        self.options_from = source_function("config_flow.py", "options_from", self.ns)

    def test_defaults_are_computed_without_adding_saved_options(self):
        supplied = {"entities": [], "wake": "chooser", "visual_pack": "aurora"}
        before = deepcopy(supplied)
        result = self.options_from(supplied)
        self.assertNotIn("temperature_display", result)
        self.assertNotIn("show_time_to_temperature", result)
        self.assertEqual(result["visual_pack"], "aurora")
        self.assertEqual(supplied, before)
        self.assertEqual(const.PROTOCOL_TEMPERATURE_DISPLAY, 24)

    def test_explicit_options_normalize_and_reject_invalid_values(self):
        for display in ("current", "target"):
            for show_time in (True, False):
                with self.subTest(display=display, show_time=show_time):
                    result = self.options_from({"temperature_display": display, "show_time_to_temperature": show_time})
                    self.assertEqual(result.get("temperature_display", "current"), display)
                    self.assertIs(result.get("show_time_to_temperature", True), show_time)
        for key, invalid in (("temperature_display", ("", "room", None, [], 1)),
                             ("show_time_to_temperature", ("true", "false", 1, 0, None, []))):
            for value in invalid:
                with self.subTest(key=key, value=value), self.assertRaises(vol.Invalid):
                    self.options_from({key: value})

    def save_fixture(self, options):
        entry = SimpleNamespace(entry_id="selected-nest", domain=const.DOMAIN, data={"serial": "SERIAL"},
                                options=deepcopy(options), state=ConfigEntryState.NOT_LOADED)
        self.ns.update(
            is_receiver=lambda _entry: False, is_beacon_manager=lambda _entry: False,
            _thermostat=lambda *_args: {"own": []},
            _lifecycle=lambda _entry: {"loaded": False, "reloading": False},
            configuration_chime=SimpleNamespace(remember_save=Mock()),
        )
        save = source_function("panel.py", "ws_save", self.ns, decorated=True)
        def update(selected, **kwargs):
            self.assertIs(selected, entry)
            entry.options = kwargs["options"]
        hass = SimpleNamespace(config_entries=SimpleNamespace(
            async_get_entry=Mock(return_value=entry), async_update_entry=Mock(side_effect=update)))
        connection = SimpleNamespace(user=SimpleNamespace(is_admin=True), send_result=Mock(), send_error=Mock())
        request = {"id": 1, "type": "plumage/save", "entry_id": entry.entry_id,
                   "entities": ["light.keep"], "wake": "chooser", "names": {"light.keep": "Kept light"}}
        return entry, hass, connection, request, save

    def test_real_save_schema_is_strict_and_omission_stays_omitted(self):
        _entry, _hass, _connection, request, save = self.save_fixture({})
        validated = save._ws_schema(request)
        self.assertNotIn("temperature_display", validated)
        self.assertNotIn("show_time_to_temperature", validated)
        for key, value in (("temperature_display", "room"), ("temperature_display", None),
                           ("show_time_to_temperature", "false"), ("show_time_to_temperature", 0)):
            with self.subTest(key=key, value=value), self.assertRaises(vol.Invalid):
                save._ws_schema({**request, key: value})

    def test_older_client_save_preserves_selected_preferences_and_pack(self):
        original = {"entities": ["light.keep"], "wake": "chooser", "visual_pack": "aurora",
                    "names": {"light.keep": "Kept light"}, "room_sensor": "sensor.remote",
                    "temperature_display": "target", "show_time_to_temperature": False}
        entry, hass, connection, request, save = self.save_fixture(original)
        save(hass, connection, save._ws_schema(request))
        connection.send_error.assert_not_called()
        for key in ("entities", "visual_pack", "names", "room_sensor", "temperature_display", "show_time_to_temperature"):
            self.assertEqual(entry.options[key], original[key])
        self.assertEqual(connection.send_result.call_args.args[1]["options"], entry.options)

    def test_explicit_default_save_resets_only_display_preferences(self):
        entry, hass, connection, request, save = self.save_fixture({
            "visual_pack": "porcelain", "temperature_display": "target", "show_time_to_temperature": False})
        save(hass, connection, save._ws_schema({**request, "temperature_display": "current", "show_time_to_temperature": True}))
        connection.send_error.assert_not_called()
        self.assertNotIn("temperature_display", entry.options)
        self.assertNotIn("show_time_to_temperature", entry.options)
        self.assertEqual(entry.options["visual_pack"], "porcelain")

    async def test_runtime_publishes_both_fields_per_nest_without_mutating_options(self):
        mqtt = SimpleNamespace(async_publish=AsyncMock())
        self.ns.update(mqtt=mqtt, THERMOSTAT_PICTURE="@thermostat")
        publish = source_function("__init__.py", "_publish_locked", self.ns, parent="Thermostat")
        for supplied, expected in (({}, ("current", True)),
                                   ({"temperature_display": "target", "show_time_to_temperature": False}, ("target", False)),
                                   ({"temperature_display": "current", "show_time_to_temperature": True}, ("current", True))):
            options = {"visual_pack": "aurora", **supplied}
            before = deepcopy(options)
            runtime = SimpleNamespace(
                entry=SimpleNamespace(options=options),
                hass=SimpleNamespace(states=SimpleNamespace(get=lambda _entity: None),
                                     config=SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))),
                entities=[], card_state=lambda _entity: None, faces={}, focus=None, protocol=24,
                _sync_area_art=AsyncMock(), _sync_catalog=AsyncMock(), _area_photos={},
                thermostat_name=lambda: None, night=False, night_listeners=[], last=None, art={}, cards_topic="nestlocal/SERIAL/set/ui",
            )
            await publish(runtime)
            payload = json.loads(mqtt.async_publish.await_args.args[2])
            self.assertEqual((payload["temperature_display"], payload["show_time_to_temperature"]), expected)
            self.assertTrue(mqtt.async_publish.await_args.kwargs["retain"])
            self.assertEqual(runtime.entry.options, before)


if __name__ == "__main__":
    unittest.main()
