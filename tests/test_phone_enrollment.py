"""Sealed enrollment messages and actual RPA proof; all fixtures synthetic."""

import asyncio
import base64
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from nacl.public import SealedBox
from homeassistant.exceptions import HomeAssistantError
from homeassistant.config_entries import ConfigEntryState


ROOT = Path(__file__).parents[1] / "custom_components/plumage"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


mqtt = ModuleType("homeassistant.components.mqtt")
mqtt.async_publish = AsyncMock()
mqtt.async_subscribe = AsyncMock(side_effect=lambda *_args, **_kwargs: Mock())
with patch.dict(sys.modules, {mqtt.__name__: mqtt}):
    enrollment = load("_phone_enrollment_contract", "phone_enrollment.py")
identity = load("_phone_enrollment_identity", "private_ble_identity.py")


class PhoneEnrollmentTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.now, self.wall = 1000.0, 1_800_000_000.0
        self.tasks = []
        self.store = SimpleNamespace(async_save=AsyncMock(), async_load=AsyncMock(return_value=None))
        clock = SimpleNamespace(monotonic=lambda: self.now, time=lambda: self.wall)
        for patcher in (patch.object(identity, "Store", return_value=self.store),
                        patch.object(identity, "time", clock), patch.object(enrollment, "time", clock),
                        patch.object(enrollment, "async_call_later", return_value=Mock())):
            patcher.start()
            self.addCleanup(patcher.stop)

        def create_task(coroutine):
            task = asyncio.create_task(coroutine)
            self.tasks.append(task)
            return task

        self.hass = SimpleNamespace(async_create_task=create_task)
        self.phones = identity.PrivatePhones(self.hass)
        self.receiver = SimpleNamespace(generic=True, serial="test-gale", source_id="ble_receiver:test-gale", source="02:00:00:00:00:01",
                                        base="ble_receivers/test-gale", entry=SimpleNamespace(title="Pairing receiver"),
                                        _connected=True, _online=True, operating=True, _generation="one", state={"boot_id": "scanner-one"})
        self.manager = SimpleNamespace(hass=self.hass, owner_entry=Mock(), receivers={self.receiver.serial: self.receiver})

        async def prepare(name, irk, user):
            return self.phones.prepare(name, irk, user)

        async def commit(token, user):
            identifier, _name = await self.phones.async_commit(token, user)
            return {"key": f"private_ble:{identifier}", "ha_devices": [{"id": "synthetic-ha-device", "name": "Phone", "entities": []}]}

        self.manager.async_prepare_phone = AsyncMock(side_effect=prepare)
        self.manager.phone_status = self.phones.pending_view
        self.manager.cancel_phone = self.phones.cancel
        self.manager.async_enroll_phone = AsyncMock(side_effect=commit)
        self.controller = enrollment.PhoneEnrollment(self.manager)
        mqtt.async_publish.reset_mock()
        mqtt.async_subscribe.reset_mock()
        await self.controller.async_attach(self.receiver)
        self.row = self.controller._receivers[self.receiver.source_id]

    async def asyncTearDown(self):
        self.controller.stop()
        if self.tasks:
            await asyncio.gather(*self.tasks)

    def message(self, value, retained=False):
        return SimpleNamespace(payload=json.dumps(value), retain=retained)

    def capability(self, **changes):
        return {"schema": 1, "receiver_id": self.receiver.serial, "controller_address": self.receiver.source,
                "supported": True, "boot_id": "enroller-one", "command_token": "1" * 32,
                "status": "idle", "published_at_ms": int(self.wall * 1000), **changes}

    async def start(self):
        await self.controller._state(self.row, self.message(self.capability()))
        return await self.controller.async_start("Phone", "owner", self.receiver.source_id)

    def sealed(self, **changes):
        session = self.controller._session
        body = {"schema": 1, "controller_address": self.receiver.source,
                "session_id": session["token"], "receiver_id": self.receiver.serial,
                "boot_id": session["boot_id"], "irk_byte_order": "bluetooth-data-tools", "irk": "0" * 32,
                "paired_address": "02:00:00:00:00:02", "address_type": "public",
                "paired_at_ms": int(self.wall * 1000), **changes}
        ciphertext = SealedBox(session["private_key"].public_key).encrypt(json.dumps(body).encode())
        return {"schema": 1, "session_id": session["token"], "receiver_id": self.receiver.serial,
                "boot_id": session["boot_id"], "ciphertext": base64.b64encode(ciphertext).decode()}

    async def test_sealed_delivery_does_not_add_until_actual_fresh_phone_packet(self):
        started = await self.start()
        token = started["session"]["token"]
        self.assertEqual(self.controller.view("owner")["session"]["token"], token)
        self.assertIsNone(self.controller.view("another-user")["session"])
        self.assertFalse(self.controller.view("another-user")["available"])
        args = mqtt.async_publish.await_args
        self.assertFalse(args.kwargs["retain"])
        command = json.loads(args.args[2])
        self.assertIn("reply_public_key", command)
        self.assertNotIn("irk", command)
        await self.controller._result(self.row, self.message(self.sealed()))
        self.assertEqual(self.controller.view("owner", token)["session"]["status"], "waiting_for_match")
        self.assertIsNone(self.controller._session["private_key"])
        with self.assertRaises(enrollment.HomeAssistantError):
            await self.controller.async_enroll(token, "owner")
        self.phones.observe({"address": "40:01:02:0A:C4:A6", "address_type": "random"}, self.receiver, self.now, self.wall)
        result = await self.controller.async_enroll(token, "owner")
        self.assertEqual(result["session"]["status"], "added")
        self.assertEqual(result["session"]["ha_devices"][0]["id"], "synthetic-ha-device")
        self.assertNotIn("0" * 32, json.dumps(result))
        for call in mqtt.async_publish.await_args_list:
            self.assertNotIn("0" * 32, call.args[2])
        self.assertEqual(len(self.phones._phones), 1)

    async def test_retained_replayed_or_wrong_window_messages_cannot_deliver_a_key(self):
        await self.controller._state(self.row, self.message(self.capability(), retained=True))
        with self.assertRaises(enrollment.HomeAssistantError):
            await self.controller.async_start("Phone", "owner")
        started = await self.start()
        token = started["session"]["token"]
        valid = self.sealed()
        invalid = [self.message(valid, retained=True), self.message({**valid, "session_id": "2" * 32}),
                   self.message({**valid, "boot_id": "previous-boot"}), self.message(self.sealed(irk_byte_order="wrong")),
                   self.message(self.sealed(paired_at_ms=int((self.wall - 10) * 1000)))]
        for message in invalid:
            await self.controller._result(self.row, message)
        self.manager.async_prepare_phone.assert_not_awaited()
        with self.assertRaises(enrollment.HomeAssistantError):
            self.controller.view("another-user", token)
        self.now += 31
        await self.controller._result(self.row, self.message(valid))
        self.manager.async_prepare_phone.assert_not_awaited()

    async def test_token_replacement_disconnect_and_detach_cancel_private_pending(self):
        started = await self.start()
        token = started["session"]["token"]
        await self.controller._state(self.row, self.message(self.capability(command_token="2" * 32)))
        self.assertEqual(self.controller.view("owner", token)["session"]["status"], "error")
        started = await self.controller.async_start("Phone", "owner", self.receiver.source_id)
        token = started["session"]["token"]
        await self.controller._result(self.row, self.message(self.sealed()))
        self.assertEqual(len(self.phones._pending), 1)
        self.controller.disconnected(self.receiver)
        self.assertEqual(self.phones._pending, {})
        self.assertEqual(self.controller.view("owner", token)["session"]["status"], "error")
        self.assertFalse(self.controller.view("owner")["available"])
        unsubscribers = tuple(self.row["unsub"])
        self.controller.detach(self.receiver)
        for unsubscribe in unsubscribers:
            unsubscribe.assert_called_once()

    async def test_real_phone_websocket_dispatch_has_no_irk_or_glance_payload(self):
        from test_beacons_websocket import panel

        await self.controller._state(self.row, self.message(self.capability()))
        entry = SimpleNamespace(domain="plumage", data={"entry_role": "beacons"}, state=ConfigEntryState.LOADED)
        entry.runtime_data = SimpleNamespace(entry=entry, beacons=SimpleNamespace(
            manager=SimpleNamespace(phone_enrollment=self.controller), view=Mock(return_value={"manager_only": True})))
        tasks = []

        def background(coroutine, *_args, **_kwargs):
            task = asyncio.create_task(coroutine)
            tasks.append(task)
            return task

        hass = SimpleNamespace(config_entries=SimpleNamespace(async_get_entry=lambda _key: entry),
                               async_create_background_task=background)
        connection = SimpleNamespace(user=SimpleNamespace(id="owner", is_admin=True), send_result=Mock(),
                                     send_error=Mock(), async_handle_exception=Mock())
        command = {"id": 35, "type": "plumage/phones", "entry_id": "shared", "action": "start", "name": "Phone",
                   "source_id": self.receiver.source_id}
        request = panel.ws_phones._ws_schema(command)
        panel.ws_phones(hass, connection, request)
        await asyncio.gather(*tasks)
        connection.async_handle_exception.assert_not_called()
        connection.send_error.assert_not_called()
        result = connection.send_result.call_args.args[1]
        self.assertEqual(result["phone_setup"]["session"]["status"], "starting")
        self.assertNotIn("0" * 32, json.dumps(result))
        import voluptuous as vol
        with self.assertRaises(vol.Invalid):
            panel.ws_phones._ws_schema({**command, "irk": "0" * 32})


if __name__ == "__main__":
    unittest.main()
