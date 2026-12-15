"""Room selection and one-time placement using real Home Assistant registries."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import time
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er, frame

ROOT = Path(__file__).parents[1] / "custom_components/plumage"
PACKAGE = "_plumage_usb_placement_contract"
package = ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package


def load(name):
    spec = importlib.util.spec_from_file_location(f"{PACKAGE}.{name}", ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


placement = load("placement")
usb_install = load("usb_install")
SERIAL = "09AB01AC441805VU"
BOOT = "00000000-1111-2222-3333-444444444444"


class PlacementTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.hass = HomeAssistant(self.directory.name)
        frame.async_setup(self.hass)
        # Keep the actual registries; integration-loader deprecation reporting
        # is unrelated to these isolated registry ownership and placement checks.
        self.addCleanup(patch.stopall)
        patch.object(dr, "report_usage").start()
        self.entries = {}
        for entry_id, domain in (("mqtt-entry", "mqtt"), ("nest-entry", "plumage")):
            self.entries[entry_id] = SimpleNamespace(
                entry_id=entry_id, domain=domain, data={"serial": SERIAL} if domain == "plumage" else {},
                options={}, title="Nest", unique_id=SERIAL, disabled_by=None,
                pref_disable_new_entities=False, pref_disable_new_devices=False, subentries={},
            )

        def update(entry, **changes):
            entry.__dict__.update(changes)

        self.hass.config_entries = SimpleNamespace(
            async_get_entry=self.entries.get,
            async_entries=lambda domain=None, **_: [entry for entry in self.entries.values() if domain is None or entry.domain == domain],
            async_update_entry=update, async_wait_initialized=AsyncMock(),
        )
        await ar.async_load(self.hass, load_empty=True)
        dr.async_setup(self.hass)
        await dr.async_load(self.hass, load_empty=True)
        await er.async_load(self.hass, load_empty=True)
        self.areas = ar.async_get(self.hass)
        self.devices = dr.async_get(self.hass)
        self.entities = er.async_get(self.hass)
        self.entry = self.entries["nest-entry"]
        self.kitchen = self.areas.async_create("Kitchen & Pantry")
        self.study = self.areas.async_create("Study")

    async def asyncTearDown(self):
        await self.hass.async_stop(force=True)
        self.directory.cleanup()

    def device(self, kind, *, serial=SERIAL):
        return self.devices.async_get_or_create(
            config_entry_id="mqtt-entry" if kind == "mqtt" else "nest-entry",
            identifiers={("mqtt", f"nestlocal_{serial.lower()}") if kind == "mqtt" else ("plumage", serial)},
            name="Original name", serial_number=serial,
        )

    async def test_real_room_list_is_sorted_and_preserves_special_names(self):
        special = self.areas.async_create('Attic <East> / "Guest"')
        self.areas.async_create("basement")
        choices = placement.areas(self.hass)
        self.assertEqual([row["name"] for row in choices], sorted((area.name for area in self.areas.areas.values()), key=str.casefold))
        self.assertIn({"area_id": special.id, "name": special.name}, choices)
        self.assertEqual(placement.selected(self.hass, special.id), {"area_id": special.id, "name": f"{special.name} Nest"})
        for invalid in (None, "missing-room", 4):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(HomeAssistantError, "existing Home Assistant room"):
                placement.selected(self.hass, invalid)

    async def test_both_owned_devices_are_named_and_assigned_without_recreating_entities(self):
        mqtt_device, cards_device = self.device("mqtt"), self.device("cards")
        unrelated = self.device("mqtt", serial="OTHERUNIT")
        self.devices.async_update_device(unrelated.id, name_by_user="Keep this name", area_id=self.study.id)
        climate = self.entities.async_get_or_create("climate", "mqtt", SERIAL,
            config_entry=self.entries["mqtt-entry"], device_id=mqtt_device.id)
        wake = self.entities.async_get_or_create("button", "plumage", f"{SERIAL}_wake",
            config_entry=self.entry, device_id=cards_device.id)
        self.entry.data[placement.INITIAL_PLACEMENT] = placement.selected(self.hass, self.kitchen.id)
        placement.apply(self.hass, self.entry)
        self.assertEqual(self.devices.async_get(mqtt_device.id).name_by_user, "Kitchen & Pantry Nest")
        self.assertEqual(self.devices.async_get(cards_device.id).name_by_user, "Kitchen & Pantry Nest cards")
        for device in (mqtt_device, cards_device):
            self.assertEqual(self.devices.async_get(device.id).area_id, self.kitchen.id)
        self.assertNotIn(placement.INITIAL_PLACEMENT, self.entry.data)
        self.assertEqual(self.entities.async_get(climate.entity_id).device_id, mqtt_device.id)
        self.assertEqual(self.entities.async_get(wake.entity_id).device_id, cards_device.id)
        self.assertEqual(self.devices.async_get(unrelated.id).name_by_user, "Keep this name")
        self.assertEqual(self.devices.async_get(unrelated.id).area_id, self.study.id)

    async def test_delayed_mqtt_discovery_finishes_once_and_keeps_later_user_edits(self):
        cards = self.device("cards")
        self.entry.data[placement.INITIAL_PLACEMENT] = placement.selected(self.hass, self.kitchen.id)
        placement.apply(self.hass, self.entry)
        self.assertTrue(self.entry.data[placement.INITIAL_PLACEMENT]["cards_applied"])
        self.assertFalse(self.entry.data[placement.INITIAL_PLACEMENT].get("mqtt_applied", False))
        self.devices.async_update_device(cards.id, name_by_user="My renamed display", area_id=self.study.id)
        mqtt_device = self.device("mqtt")
        placement.apply(self.hass, self.entry)
        self.assertEqual(self.devices.async_get(mqtt_device.id).name_by_user, "Kitchen & Pantry Nest")
        self.assertEqual(self.devices.async_get(mqtt_device.id).area_id, self.kitchen.id)
        self.assertEqual(self.devices.async_get(cards.id).name_by_user, "My renamed display")
        self.assertEqual(self.devices.async_get(cards.id).area_id, self.study.id)
        self.assertNotIn(placement.INITIAL_PLACEMENT, self.entry.data)
        self.devices.async_update_device(mqtt_device.id, name_by_user="My MQTT name", area_id=self.study.id)
        placement.apply(self.hass, self.entry)
        self.assertEqual(self.devices.async_get(mqtt_device.id).name_by_user, "My MQTT name")
        self.assertEqual(self.devices.async_get(mqtt_device.id).area_id, self.study.id)

    async def test_reinstallation_detects_existing_room_and_deleted_room_does_not_reassign(self):
        mqtt_device = self.device("mqtt")
        self.devices.async_update_device(mqtt_device.id, area_id=self.study.id)
        self.assertEqual(placement.current_area(self.hass, SERIAL), self.study.id)
        self.entry.data[placement.INITIAL_PLACEMENT] = {"area_id": "deleted-room", "name": "Old Nest"}
        placement.apply(self.hass, self.entry)
        self.assertEqual(self.devices.async_get(mqtt_device.id).area_id, self.study.id)
        self.assertEqual(self.devices.async_get(mqtt_device.id).name, "Original name")

    async def test_usb_configuration_requires_an_existing_room_before_preparing_credentials(self):
        manager = usb_install.UsbInstall(self.hass)
        manager.mqtt_configuration = AsyncMock(return_value={"url": "tcp://broker:1883"})
        session = usb_install.Session("owner", serial=SERIAL, firmware={"version": "v1.13.3"})
        with self.assertRaises(HomeAssistantError):
            await manager.configuration(session, {"areaId": "not-an-area"})
        manager.mqtt_configuration.assert_not_awaited()
        prepared = await manager.configuration(session, {"areaId": self.kitchen.id})
        self.assertEqual(session.area_id, self.kitchen.id)
        self.assertEqual(prepared["options"]["version"], "v1.13.3")
        self.assertEqual(prepared["options"]["mqtt"], {"url": "tcp://broker:1883"})

    async def test_pending_verified_install_restores_room_and_rejects_malformed_room_metadata(self):
        spec = importlib.util.spec_from_file_location("_placement_signed_firmware_fixture", Path(__file__).with_name("test_usb_firmware.py"))
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        data = fixture.bundle()
        firmware = usb_install.verify_firmware_bundle(data, fixture.VERSION, fixture.PUBLIC_KEY)
        firmware["url"] = f"{usb_install.FIRMWARE_URL}/{firmware['sha256']}/bundle.tgz"
        path = Path(self.hass.config.path(".storage", "plumage_usb_firmware", firmware["sha256"], "bundle.tgz"))
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
        self.hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
        manager = usb_install.UsbInstall(self.hass)
        session = usb_install.Session("owner", serial=SERIAL, firmware=firmware,
            area_id=self.kitchen.id, install_submitted=time.monotonic(),
            boot_id=BOOT, expires_at=time.time() + 3600)
        saved = manager.checkpoint(session)
        self.assertEqual(saved["areaId"], self.kitchen.id)
        restored = await manager._restore_checkpoint(saved, fixture.PUBLIC_KEY)
        self.assertEqual(restored.area_id, self.kitchen.id)
        self.assertEqual(restored.serial, SERIAL)
        self.assertEqual(restored.boot_id, BOOT)
        self.assertFalse(restored.boot_received or restored.version_received or restored.state_received)
        with self.assertRaisesRegex(ValueError, "saved enrollment identity"):
            await manager._restore_checkpoint({**saved, "areaId": {"invalid": "room"}}, fixture.PUBLIC_KEY)
        # Earlier verified checkpoints stay resumable without inventing a room.
        legacy = {key: value for key, value in saved.items() if key != "areaId"}
        self.assertIsNone((await manager._restore_checkpoint(legacy, fixture.PUBLIC_KEY)).area_id)


if __name__ == "__main__":
    unittest.main()
