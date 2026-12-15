"""Targeted removal, stale confirmation and rediscovery using real HA registries."""

import asyncio
import copy
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.core import HomeAssistant, is_callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er

ROOT = Path(__file__).parents[1] / "custom_components/plumage"
package = ModuleType("_plumage_removal_contract")
package.__path__ = [str(ROOT)]
sys.modules[package.__name__] = package
spec = importlib.util.spec_from_file_location(f"{package.__name__}.removal", ROOT / "removal.py")
removal = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = removal
spec.loader.exec_module(removal)

SERIAL = "09AB01AC441805VU"
OTHER = "09AC01AC20180NFW"


class MemoryStore:
    def __init__(self):
        self.value = None

    async def async_load(self):
        return copy.deepcopy(self.value)

    async def async_save(self, value):
        self.value = copy.deepcopy(value)


class RemovalTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.hass = HomeAssistant(self.directory.name)
        self.entries = {}
        self.config_entries = SimpleNamespace(
            async_get_entry=lambda entry_id: self.entries.get(entry_id),
            async_entries=lambda domain=None: [entry for entry in self.entries.values() if domain is None or entry.domain == domain],
            async_wait_initialized=AsyncMock(),
            async_shutdown=AsyncMock(),
        )

        async def remove_entry(entry_id):
            self.entries.pop(entry_id)
            return True

        self.config_entries.async_remove = AsyncMock(side_effect=remove_entry)
        self.hass.config_entries = self.config_entries
        dr.async_setup(self.hass)
        await dr.async_load(self.hass, load_empty=True)
        await er.async_load(self.hass, load_empty=True)
        self.devices = dr.async_get(self.hass)
        self.entities = er.async_get(self.hass)
        self.plumage = self.entry("plumage_nest", "plumage", {"serial": SERIAL})
        self.mqtt = self.entry("mqtt_broker", "mqtt", {})
        self.other_entry = self.entry("other_plumage", "plumage", {"serial": OTHER})
        self.native = self.device(self.mqtt, {("mqtt", f"nestlocal_{SERIAL.lower()}")}, SERIAL, "Spare Nest")
        self.companion = self.device(self.plumage, {("plumage", SERIAL)}, SERIAL, "Spare Nest cards")
        self.other_native = self.device(self.mqtt, {("mqtt", f"nestlocal_{OTHER.lower()}")}, OTHER, "Dining Nest")
        self.shared = self.device(self.mqtt, {("mqtt", "independent_beacon")}, None, "Shared beacon")
        self.devices.async_update_device(self.shared.id, via_device_id=self.native.id)
        self.native_entity = self.entity(self.mqtt, "mqtt", f"nestlocal_{SERIAL.lower()}_temperature", self.native.id)
        self.card_entity = self.entity(self.plumage, "plumage", "spare_controller", self.companion.id)
        self.other_entity = self.entity(self.mqtt, "mqtt", f"nestlocal_{OTHER.lower()}_temperature", self.other_native.id)
        self.shared_entity = self.entity(self.mqtt, "mqtt", "independent_beacon_rssi", self.shared.id)
        self.manager = removal.NestRemoval(self.hass)
        self.manager.store = MemoryStore()
        self.publish = AsyncMock()
        self.unsubscribe = Mock()
        self.subscriptions = []

        async def subscribe(_hass, topic, handler, **_kwargs):
            self.subscriptions.append((topic, handler))
            return self.unsubscribe

        self.subscribe = AsyncMock(side_effect=subscribe)
        self.patches = [patch.object(removal.mqtt, "async_publish", self.publish),
                        patch.object(removal.mqtt, "async_subscribe", self.subscribe),
                        patch.object(removal.mqtt, "async_remove_config_entry_device", AsyncMock(return_value=True))]
        for item in self.patches:
            item.start()
        await self.manager.async_load()

    async def asyncTearDown(self):
        await self.hass.async_block_till_done()
        await self.hass.async_stop(force=True)
        for item in reversed(self.patches):
            item.stop()
        self.directory.cleanup()

    def entry(self, entry_id, domain, data):
        entry = SimpleNamespace(entry_id=entry_id, domain=domain, data=data, options={}, title="Spare Nest",
                                unique_id=data.get("serial"), disabled_by=None, pref_disable_new_entities=False,
                                pref_disable_new_devices=False, subentries={})
        self.entries[entry_id] = entry
        return entry

    def device(self, entry, identifiers, serial, name):
        return self.devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers=identifiers,
                                                serial_number=serial, name=name)

    def entity(self, entry, platform, unique_id, device_id):
        return self.entities.async_get_or_create("sensor", platform, unique_id,
                                                config_entry=entry, device_id=device_id)

    def preview(self):
        return self.manager.preview("admin", self.plumage.entry_id)

    async def confirm(self, preview):
        return await self.manager.remove("admin", preview["entry_id"], preview["serial"], preview["confirmationToken"])

    async def test_preview_lists_only_target_and_does_not_delete(self):
        plan = self.preview()
        self.assertEqual({item["id"] for item in plan["devices"]}, {self.native.id, self.companion.id})
        self.assertEqual({item["entity_id"] for item in plan["entities"]}, {self.native_entity.entity_id, self.card_entity.entity_id})
        self.assertEqual(plan["counts"], {"devices": 2, "entities": 2})
        self.assertTrue(plan["confirmationToken"])
        self.config_entries.async_remove.assert_not_awaited()
        self.publish.assert_not_awaited()

    async def test_confirm_removes_target_only_and_forgets_its_pending_setup(self):
        installer = SimpleNamespace(forget_serial=AsyncMock())
        self.hass.data["plumage_usb_install"] = installer
        result = await self.confirm(self.preview())
        await self.hass.async_block_till_done()
        self.assertTrue(result["removed"])
        self.assertIsNone(self.devices.async_get(self.native.id))
        self.assertIsNone(self.devices.async_get(self.companion.id))
        self.assertIsNone(self.entities.async_get(self.native_entity.entity_id))
        self.assertIsNone(self.entities.async_get(self.card_entity.entity_id))
        self.assertIsNotNone(self.devices.async_get(self.other_native.id))
        self.assertIsNotNone(self.devices.async_get(self.shared.id))
        self.assertIsNotNone(self.entities.async_get(self.other_entity.entity_id))
        self.assertIsNotNone(self.entities.async_get(self.shared_entity.entity_id))
        self.assertIn(self.mqtt.entry_id, self.entries)
        self.assertIn(self.other_entry.entry_id, self.entries)
        installer.forget_serial.assert_awaited_once_with(SERIAL)
        self.config_entries.async_remove.assert_awaited_once_with(self.plumage.entry_id)
        self.assertIn(SERIAL, self.manager.store.value["removed"])

    async def test_confirmation_rejects_wrong_owner_serial_expiry_and_changed_inventory(self):
        plan = self.preview()
        token = plan["confirmationToken"]
        for owner, serial in (("other_admin", SERIAL), ("admin", OTHER)):
            with self.assertRaisesRegex(HomeAssistantError, "Review"):
                await self.manager.remove(owner, plan["entry_id"], serial, token)
        self.manager.confirmations[token].expires = 0
        with self.assertRaisesRegex(HomeAssistantError, "Review"):
            await self.confirm(plan)
        plan = self.preview()
        self.entity(self.mqtt, "mqtt", f"nestlocal_{SERIAL.lower()}_new", self.native.id)
        with self.assertRaisesRegex(HomeAssistantError, "Review"):
            await self.confirm(plan)
        self.config_entries.async_remove.assert_not_awaited()

    async def test_receiver_and_broker_entries_cannot_be_removed(self):
        receiver = self.entry("receiver", "plumage", {"serial": SERIAL, "receiver_type": "google_wifi"})
        for entry_id in (self.mqtt.entry_id, receiver.entry_id):
            with self.assertRaisesRegex(HomeAssistantError, "enrolled Nest"):
                self.manager.preview("admin", entry_id)

    async def test_republished_discovery_clears_only_removed_node_and_stops_after_readd(self):
        await self.confirm(self.preview())
        self.assertEqual(len(self.subscriptions), 2)
        topic, handler = self.subscriptions[0]
        self.assertTrue(is_callback(handler))
        self.assertEqual(topic, f"homeassistant/+/nestlocal_{SERIAL.lower()}/+/config")
        exact = f"homeassistant/sensor/nestlocal_{SERIAL.lower()}/temperature/config"
        handler(SimpleNamespace(topic=exact, payload="{}"))
        handler(SimpleNamespace(topic=f"homeassistant/sensor/nestlocal_{OTHER.lower()}/temperature/config", payload="{}"))
        handler(SimpleNamespace(topic=exact, payload=""))
        await self.hass.async_block_till_done()
        self.publish.assert_awaited_once_with(self.hass, exact, "", qos=1, retain=True)
        await self.manager.async_allow(SERIAL)
        self.assertNotIn(SERIAL, self.manager.removed)
        self.assertEqual(self.unsubscribe.call_count, 2)
        handler(SimpleNamespace(topic=exact, payload="{}"))
        await self.hass.async_block_till_done()
        self.assertEqual(self.publish.await_count, 1)

    async def test_restore_sweeps_rediscovered_target_but_preserves_other_device(self):
        store = MemoryStore()
        store.value = {"removed": {SERIAL: ["homeassistant"]}}
        restored = removal.NestRemoval(self.hass)
        restored.store = store
        await restored.async_load()
        self.assertIsNone(self.devices.async_get(self.native.id))
        self.assertIsNotNone(self.devices.async_get(self.other_native.id))
        self.assertIsNotNone(self.devices.async_get(self.shared.id))
        self.assertIn(self.mqtt.entry_id, self.entries)

    async def test_registry_guard_removes_only_the_blocked_device_if_discovery_races(self):
        await self.confirm(self.preview())
        await self.hass.async_block_till_done()
        recreated = self.device(self.mqtt, {("mqtt", f"nestlocal_{SERIAL.lower()}")}, SERIAL, "Spare Nest")
        await self.hass.async_block_till_done()
        self.assertIsNone(self.devices.async_get(recreated.id))
        self.assertIsNotNone(self.devices.async_get(self.other_native.id))
        self.assertIsNotNone(self.devices.async_get(self.shared.id))

    def test_topic_scope_rejects_prefix_wildcards_similar_serials_and_unrelated_paths(self):
        self.assertEqual(removal._prefix(f"custom/discovery/sensor/nestlocal_{SERIAL.lower()}/temperature/config", SERIAL), "custom/discovery")
        self.assertEqual(removal._prefix(f"homeassistant/device/nestlocal_{SERIAL.lower()}/config", SERIAL), "homeassistant")
        for topic in ("homeassistant/status", f"homeassistant/+/nestlocal_{SERIAL.lower()}/x/config",
                      f"homeassistant/sensor/nestlocal_{SERIAL.lower()}extra/x/config", f"nestlocal/{SERIAL}/state"):
            self.assertIsNone(removal._prefix(topic, SERIAL))


if __name__ == "__main__":
    unittest.main()
