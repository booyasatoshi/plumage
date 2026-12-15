"""Read-only candidate artwork through real websocket validation and resolution.

Run directly with a Home Assistant Python environment. The real runtime resolver
is extracted without constructing subscriptions or unrelated integration services.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import State
import voluptuous as vol


ROOT = Path(__file__).parents[1] / "custom_components" / "plumage"
NAME = "_plumage_artwork_websocket_contract"
package = ModuleType(NAME)
package.__path__ = [str(ROOT)]
sys.modules[NAME] = package


def load(child):
    spec = importlib.util.spec_from_file_location(f"{NAME}.{child}", ROOT / f"{child}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


artwork = load("artwork")
modules = {
    f"{NAME}.{child}": Mock() for child in ("cards", "configuration_chime", "faces", "focus", "glance")
}
modules[f"{NAME}.cards"].ALARM_MODES = [("disarmed", "Disarmed")]
modules[f"{NAME}.config_flow"] = SimpleNamespace(options_from=Mock(), thermostats=Mock())
modules[f"{NAME}.beacons"] = SimpleNamespace(
    is_receiver=lambda entry: entry.data.get("receiver_type") == "google_wifi", receiver_device=Mock(),
)
modules[f"{NAME}.beacon_actions"] = SimpleNamespace(async_ring=AsyncMock())
modules[f"{NAME}.feeds"] = SimpleNamespace(**{
    attr: Mock() for attr in ("acts_as_thermostat", "option_switch", "regulates_from_a_sensor", "role_switch", "wwn_switch")
})
for child in ("frontend", "panel_custom"):
    key = f"homeassistant.components.{child}"
    if key not in sys.modules:
        modules[key] = ModuleType(key)
with patch.dict(sys.modules, modules):
    panel = load("panel")


def runtime(hass, devices=None, registered=None):
    """Use the shipped resolver and decorator with isolated registry readers."""
    tree = ast.parse((ROOT / "__init__.py").read_text())
    thermostat = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Thermostat")
    methods = [node for node in thermostat.body if isinstance(node, ast.FunctionDef)
               and node.name in ("_artwork_slug", "decorate_card")]
    namespace = {
        "artwork": artwork,
        "er": SimpleNamespace(async_get=lambda _: SimpleNamespace(async_get=lambda entity: (registered or {}).get(entity))),
        "dr": SimpleNamespace(async_get=lambda _: SimpleNamespace(async_get=lambda device: (devices or {}).get(device))),
    }
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0),
                             ast.ClassDef(name="Runtime", bases=[], keywords=[], body=methods, decorator_list=[])],
                        type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(ROOT / "__init__.py"), "exec"), namespace)
    running = namespace["Runtime"]()
    running.hass, running._area_photos = hass, {}
    return running


class ArtworkWebsocketTest(unittest.TestCase):
    def setUp(self):
        self.states = {}
        self.entries = {}
        self.hass = SimpleNamespace(
            states=SimpleNamespace(get=self.states.get),
            config_entries=SimpleNamespace(async_get_entry=self.entries.get),
        )
        self.running = runtime(self.hass)
        self.entry = SimpleNamespace(entry_id="nest-a", domain="plumage", data={"serial": "nest-a"},
                                     state=ConfigEntryState.LOADED, runtime_data=self.running)
        self.entries["nest-a"] = self.entry

    def dispatch(self, entities, entry="nest-a", admin=True):
        connection = SimpleNamespace(user=SimpleNamespace(is_admin=admin), send_result=Mock(), send_error=Mock())
        request = panel.ws_artwork._ws_schema({"id": 17, "type": "plumage/artwork", "entry_id": entry,
                                               "entities": entities})
        panel.ws_artwork(self.hass, connection, request)
        return connection

    def test_candidate_art_matches_runtime_registry_resolution_without_pictures(self):
        self.states.update({
            "media_player.den": State("media_player.den", "playing", {"entity_picture": "https://private.invalid/album"}),
            "light.dining_chandelier": State("light.dining_chandelier", "unavailable"),
            "cover.drapes": State("cover.drapes", "open", {"device_class": "curtain"}),
        })
        self.entry.runtime_data = runtime(
            self.hass, devices={"speaker": SimpleNamespace(manufacturer="Sonos", model="Era 100")},
            registered={"media_player.den": SimpleNamespace(device_id="speaker")},
        )
        expected = {entity: self.entry.runtime_data.decorate_card({}, entity)["artwork"] for entity in self.states}
        self.assertEqual(expected, {"media_player.den": "sonos", "light.dining_chandelier": "chandelier",
                                    "cover.drapes": "curtains-open"})
        result = self.dispatch([*self.states, "light.missing"])
        result.send_error.assert_not_called()
        self.assertEqual(result.send_result.call_args.args, (17, {"entry_id": "nest-a", "artwork": expected}))

    def test_weather_tracks_current_condition_and_omits_missing_conditions(self):
        for condition, expected in (("sunny", "weather-sunny"), ("rainy", "weather-rain"),
                                    ("unknown", None), ("unavailable", None), ("unexpected", None)):
            with self.subTest(condition=condition):
                self.states["weather.home"] = State("weather.home", condition)
                result = self.dispatch(["weather.home"])
                self.assertEqual(result.send_result.call_args.args[1]["artwork"],
                                 {"weather.home": expected} if expected else {})

    def test_selected_entry_supplies_resolver_and_invalid_entries_are_rejected(self):
        self.states["light.room"] = State("light.room", "on")
        other = SimpleNamespace(entry_id="nest-b", domain="plumage", data={"serial": "nest-b"},
                                state=ConfigEntryState.LOADED,
                                runtime_data=SimpleNamespace(_artwork_slug=Mock(return_value="lamp")))
        self.entries["nest-b"] = other
        self.assertEqual(self.dispatch(["light.room"], entry="nest-b").send_result.call_args.args[1],
                         {"entry_id": "nest-b", "artwork": {"light.room": "lamp"}})
        other.runtime_data._artwork_slug.assert_called_once_with("light.room")
        for invalid in (None, SimpleNamespace(domain="other"),
                        SimpleNamespace(domain="plumage", data={"receiver_type": "google_wifi"}),
                        SimpleNamespace(domain="plumage", data={"entry_role": "beacons"}),
                        SimpleNamespace(domain="plumage", data={}, state=ConfigEntryState.NOT_LOADED),
                        SimpleNamespace(domain="plumage", data={}, state=ConfigEntryState.LOADED)):
            with self.subTest(entry=invalid):
                self.entries["invalid"] = invalid
                connection = self.dispatch(["light.room"], entry="invalid")
                connection.send_error.assert_called_once()
                connection.send_result.assert_not_called()

    def test_schema_bounds_requests_and_deduplicates_resolution(self):
        self.states["light.room"] = State("light.room", "on")
        self.entry.runtime_data = SimpleNamespace(_artwork_slug=Mock(return_value="lamp"))
        connection = self.dispatch(["light.room"] * 200)
        self.assertEqual(connection.send_result.call_args.args[1]["artwork"], {"light.room": "lamp"})
        self.entry.runtime_data._artwork_slug.assert_called_once_with("light.room")
        for invalid in (["light.room"] * 201, ["invalid entity"], "light.room"):
            with self.subTest(entities=invalid), self.assertRaises(vol.Invalid):
                self.dispatch(invalid)

    def test_admin_guard_and_missing_identity_never_call_runtime(self):
        self.entry.runtime_data = SimpleNamespace(_artwork_slug=Mock())
        connection = self.dispatch(["light.missing"])
        self.assertEqual(connection.send_result.call_args.args[1]["artwork"], {})
        self.entry.runtime_data._artwork_slug.assert_not_called()
        from homeassistant.exceptions import Unauthorized
        with self.assertRaises(Unauthorized):
            self.dispatch(["light.missing"], admin=False)

    def test_panel_registers_artwork_command(self):
        with patch.object(panel.websocket_api, "async_register_command") as register:
            panel.async_setup(self.hass)
        self.assertTrue(any(call.args == (self.hass, panel.ws_artwork) for call in register.call_args_list))


if __name__ == "__main__":
    unittest.main()
