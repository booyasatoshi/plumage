"""Regression for the real decorated beacon WS command without Glance data.

The panel source and Home Assistant's websocket decorators/schema are real.
Unrelated preview modules and runtime I/O are substituted; no broker is used.
This file can run directly without the repository's broader pytest harness.
"""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.config_entries import ConfigEntryState


def _load_panel():
    name = "_plumage_beacon_websocket_contract"
    root = Path(__file__).parents[1] / "custom_components" / "plumage"
    package = ModuleType(name)
    package.__path__ = [str(root)]
    sys.modules[name] = package
    modules = {}
    for child in ("artwork", "cards", "configuration_chime", "faces", "focus", "glance"):
        modules[f"{name}.{child}"] = Mock()
    modules[f"{name}.cards"].ALARM_MODES = [("disarmed", "Disarmed")]
    modules[f"{name}.config_flow"] = SimpleNamespace(options_from=Mock(), thermostats=Mock())
    modules[f"{name}.beacons"] = SimpleNamespace(
        is_receiver=lambda entry: entry.data.get("receiver_type") == "google_wifi", receiver_device=Mock(),
    )
    modules[f"{name}.beacon_actions"] = SimpleNamespace(async_ring=AsyncMock())
    modules[f"{name}.feeds"] = SimpleNamespace(**{
        attr: Mock() for attr in (
            "acts_as_thermostat", "option_switch", "regulates_from_a_sensor", "role_switch", "wwn_switch"
        )
    })
    # These are sidebar-rendering imports, not part of the websocket command.
    for child in ("frontend", "panel_custom"):
        key = f"homeassistant.components.{child}"
        if key not in sys.modules:
            modules[key] = ModuleType(key)
    spec = importlib.util.spec_from_file_location(f"{name}.panel", root / "panel.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module


panel = _load_panel()


class BeaconWebsocketDispatchTest(unittest.IsolatedAsyncioTestCase):
    async def test_old_role_choice_does_not_hide_own_thermostat_preview(self):
        for saved, draft in (("controller", None), ("thermostat", "controller"), ("thermostat", "unassigned")):
            with self.subTest(saved=saved, draft=draft):
                entry = SimpleNamespace(data={}, options={"device_use": saved}, state=ConfigEntryState.NOT_LOADED)
                hass = SimpleNamespace(config_entries=SimpleNamespace(async_get_entry=Mock(return_value=entry)),
                                       states=SimpleNamespace(get=Mock(return_value=SimpleNamespace(domain="climate"))),
                                       config=SimpleNamespace(units=SimpleNamespace(temperature_unit="°C")))
                connection = SimpleNamespace(user=SimpleNamespace(is_admin=True), send_result=Mock(), send_error=Mock())
                request = {"id": 89, "type": "plumage/preview", "entry_id": "nest", "entities": [],
                           "climate": "climate.native", **({"device_use": draft} if draft else {})}
                with patch.object(panel.cards, "climate", return_value={"kind": "climate", "id": "climate.native"}):
                    panel.ws_preview(hass, connection, panel.ws_preview._ws_schema(request))
                connection.send_error.assert_not_called()
                result = connection.send_result.call_args.args[1]
                self.assertEqual(result["thermostat"]["id"], "climate.native")
                self.assertEqual(result["thermostat"]["artwork"], "thermostat")
                connection.send_result.reset_mock()
                request["show_thermostat"] = False
                panel.ws_preview(hass, connection, panel.ws_preview._ws_schema(request))
                self.assertIsNone(connection.send_result.call_args.args[1]["thermostat"])

    async def test_person_assignment_saves_globally_without_radio_or_tracker_actions(self):
        manager = SimpleNamespace(async_set_beacon_person=AsyncMock())
        receiver = SimpleNamespace(manager=manager, async_command=AsyncMock(), view=Mock(return_value={}))
        fields = {"action": "assign_person", "key": "approved-phone"}
        missing = await self._dispatch(receiver, fields)
        missing.send_error.assert_called_once()
        manager.async_set_beacon_person.assert_not_awaited()
        assigned = await self._dispatch(receiver, {**fields, "person_entity_id": "person.virgil",
                                                  "greeting_enabled": True, "proximity_m": 1, "greeting_name": "Virgil"})
        assigned.send_error.assert_not_called()
        manager.async_set_beacon_person.assert_awaited_once_with(
            "approved-phone", "person.virgil", greeting_enabled=True, proximity_m=1.0, greeting_name="Virgil")
        self.assertFalse(assigned.send_result.call_args.args[1]["command_sent"])
        cleared = await self._dispatch(receiver, {**fields, "person_entity_id": None})
        cleared.send_error.assert_not_called()
        self.assertEqual(manager.async_set_beacon_person.await_args.args, ("approved-phone", None))
        receiver.async_command.assert_not_awaited()

    async def test_broadcast_monitor_requires_explicit_identity_acknowledgement(self):
        for acknowledged in (False, True):
            with self.subTest(acknowledged=acknowledged):
                manager = SimpleNamespace(async_monitor=AsyncMock(), async_enroll=AsyncMock())
                receiver = SimpleNamespace(
                    source="plumage:receiver-fixture", require_command=Mock(),
                    async_command=AsyncMock(), manager=manager,
                    view=Mock(return_value={"supported": True, "ha_receiver_enabled": True}),
                )
                entry = SimpleNamespace(
                    data={}, domain="plumage", state=ConfigEntryState.LOADED,
                    runtime_data=SimpleNamespace(beacons=receiver),
                )
                entry.runtime_data.entry = entry
                tasks = []

                def background(coroutine, name, **kwargs):
                    task = asyncio.create_task(coroutine, name=name)
                    tasks.append(task)
                    return task

                hass = SimpleNamespace(
                    config_entries=SimpleNamespace(async_get_entry=Mock(return_value=entry)),
                    async_create_background_task=background,
                )
                connection = SimpleNamespace(
                    user=SimpleNamespace(is_admin=True), send_result=Mock(),
                    send_error=Mock(), async_handle_exception=Mock(),
                )
                request = panel.ws_beacons._ws_schema({
                    "id": 75, "type": "plumage/beacons", "entry_id": "receiver-fixture",
                    "action": "monitor", "key": "observed:C0:00:00:00:00:01",
                    "acknowledge_identity_changes": acknowledged,
                })
                panel.ws_beacons(hass, connection, request)
                await asyncio.gather(*tasks)
                manager.async_enroll.assert_not_awaited()
                connection.async_handle_exception.assert_not_called()
                if acknowledged:
                    manager.async_monitor.assert_awaited_once_with(
                        "observed:C0:00:00:00:00:01", acknowledge_identity_changes=True
                    )
                    receiver.async_command.assert_awaited_once_with(enabled=True)
                    connection.send_result.assert_called_once()
                    connection.send_error.assert_not_called()
                else:
                    manager.async_monitor.assert_not_awaited()
                    receiver.async_command.assert_not_awaited()
                    connection.send_result.assert_not_called()
                    connection.send_error.assert_called_once()
                    self.assertIn("Confirm", connection.send_error.call_args.args[2])

    async def _dispatch(self, receiver, request, *, manager_entry=False):
        tasks = []
        def background(coroutine, name, **kwargs):
            task = asyncio.create_task(coroutine, name=name)
            tasks.append(task)
            return task
        entry = SimpleNamespace(data={"entry_role": "beacons"} if manager_entry else {}, domain="plumage", state=ConfigEntryState.LOADED,
                                runtime_data=SimpleNamespace(beacons=receiver))
        entry.runtime_data.entry = entry
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_get_entry=Mock(return_value=entry)),
                               async_create_background_task=background)
        connection = SimpleNamespace(user=SimpleNamespace(is_admin=True), send_result=Mock(),
                                     send_error=Mock(), async_handle_exception=Mock())
        panel.ws_beacons(hass, connection, panel.ws_beacons._ws_schema({
            "id": 80, "type": "plumage/beacons", "entry_id": "selected-entry", **request,
        }))
        await asyncio.gather(*tasks)
        connection.async_handle_exception.assert_not_called()
        return connection

    async def test_shared_manager_radio_command_requires_one_explicit_physical_source(self):
        first = SimpleNamespace(source_id="nestlocal:first", async_command=AsyncMock())
        second = SimpleNamespace(source_id="nestlocal:second", async_command=AsyncMock())
        manager = SimpleNamespace(receivers={"first": first, "second": second})
        facade = SimpleNamespace(manager=manager, async_command=AsyncMock(), view=Mock(return_value={"manager_only": True}))
        missing = await self._dispatch(facade, {"action": "enable"}, manager_entry=True)
        missing.send_error.assert_called_once()
        first.async_command.assert_not_awaited()
        second.async_command.assert_not_awaited()
        chosen = await self._dispatch(facade, {"action": "enable", "source_id": "nestlocal:second"}, manager_entry=True)
        second.async_command.assert_awaited_once_with(enabled=True)
        first.async_command.assert_not_awaited()
        facade.async_command.assert_not_awaited()
        chosen.send_result.assert_called_once()

    async def test_same_add_action_uses_receiver_that_heard_tag_and_returns_actual_device(self):
        import time
        for kind in ("ibeacon", "airtag_candidate"):
            with self.subTest(kind=kind):
                heard = SimpleNamespace(operating=True, can_command=True, source="real-source", _generation="session",
                                        state={"boot_id":"boot", "enabled":True},
                                        view=Mock(return_value={"ha_receiver_enabled":True}), async_command=AsyncMock())
                candidate = {"kind":kind, "identity":{} if kind != "ibeacon" else {"uuid":"known"},
                             "sources":{"real":{"serial":"real", "generation":"session", "observed_boot_id":"boot",
                                                   "last_seen_mono":time.monotonic()}}}
                device = {"id":"actual-registry-device", "name":"User tag"}
                manager = SimpleNamespace(approved={}, candidates={"tag":candidate}, receivers={"real":heard},
                                          async_enroll=AsyncMock(), async_monitor=AsyncMock(),
                                          approved_devices=Mock(return_value=[device]))
                selected = SimpleNamespace(manager=manager, async_command=AsyncMock(),
                                           view=Mock(return_value={"supported":False}))
                connection = await self._dispatch(selected, {"action":"add", "key":"tag", "acknowledge_identity_changes":True})
                connection.send_error.assert_not_called()
                result = connection.send_result.call_args.args[1]
                self.assertEqual(result["ha_devices"], [device])
                self.assertEqual(result["added_key"], "tag")
                self.assertFalse(result["command_sent"])
                selected.async_command.assert_not_awaited()
                heard.async_command.assert_not_awaited()
                if kind == "ibeacon":
                    manager.async_enroll.assert_awaited_once_with("tag")
                    manager.async_monitor.assert_not_awaited()
                else:
                    manager.async_monitor.assert_awaited_once_with("tag", acknowledge_identity_changes=True)
                    manager.async_enroll.assert_not_awaited()

    async def test_calibration_start_requires_distance_and_does_not_add_or_enable_tag(self):
        manager = SimpleNamespace(async_start_calibration=AsyncMock(), async_enroll=AsyncMock(), async_monitor=AsyncMock())
        receiver = SimpleNamespace(manager=manager, async_command=AsyncMock(), view=Mock(return_value={}))
        fields = {"action":"calibration_start", "key":"approved-tag", "source_id":"actual-source",
                  "address":"C0:00:00:00:00:01", "address_type":"random"}
        rejected = await self._dispatch(receiver, fields)
        rejected.send_error.assert_called_once()
        manager.async_start_calibration.assert_not_awaited()
        accepted = await self._dispatch(receiver, {**fields, "reference_m":1})
        accepted.send_error.assert_not_called()
        manager.async_start_calibration.assert_awaited_once_with(
            "approved-tag", "actual-source", "C0:00:00:00:00:01", "random", 1.0)
        manager.async_enroll.assert_not_awaited()
        manager.async_monitor.assert_not_awaited()
        receiver.async_command.assert_not_awaited()

    async def test_discover_dispatch_without_glance(self):
        receiver = SimpleNamespace(
            async_command=AsyncMock(), view=Mock(return_value={"supported": True})
        )
        entry = SimpleNamespace(
            data={}, domain="plumage", state=ConfigEntryState.LOADED,
            runtime_data=SimpleNamespace(beacons=receiver),
        )
        entry.runtime_data.entry = entry
        tasks = []

        def background(coroutine, name, **kwargs):
            task = asyncio.create_task(coroutine, name=name)
            tasks.append(task)
            return task

        hass = SimpleNamespace(
            config_entries=SimpleNamespace(async_get_entry=Mock(return_value=entry)),
            async_create_background_task=background,
        )
        connection = SimpleNamespace(
            user=SimpleNamespace(is_admin=True),
            send_result=Mock(), send_error=Mock(), async_handle_exception=Mock(),
        )
        request = panel.ws_beacons._ws_schema({
            "id": 73, "type": "plumage/beacons",
            "entry_id": "dining-fixture", "action": "discover",
        })
        self.assertNotIn("glance", request)
        panel.ws_beacons(hass, connection, request)
        await asyncio.gather(*tasks)

        receiver.async_command.assert_awaited_once_with(discovery_seconds=60)
        connection.send_result.assert_called_once_with(
            73, {"beacons": {"supported": True}, "command_sent": True}
        )
        connection.send_error.assert_not_called()
        connection.async_handle_exception.assert_not_called()
        panel.glance.SCHEMA.assert_not_called()


    async def test_receiver_preview_is_rejected_before_thermostat_methods(self):
        runtime = SimpleNamespace()
        entry = SimpleNamespace(
            data={"receiver_type": "google_wifi"}, domain="plumage", state=ConfigEntryState.LOADED,
            runtime_data=runtime,
        )
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_get_entry=Mock(return_value=entry)),
                               states=SimpleNamespace(get=Mock()))
        connection = SimpleNamespace(user=SimpleNamespace(is_admin=True),
                                     send_result=Mock(), send_error=Mock(), async_handle_exception=Mock())
        request = {"id": 74, "type": "plumage/preview", "entry_id": "puck-fixture", "names": {}, "entities": []}
        panel.ws_preview(hass, connection, request)
        connection.send_error.assert_called_once()
        self.assertIn("no thermostat display", connection.send_error.call_args.args[2])
        connection.send_result.assert_not_called()


if __name__ == "__main__":
    unittest.main()
