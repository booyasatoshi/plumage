"""Narrow adapter regressions using HA's real GAP/iBeacon/scanner libraries.

Run this file directly with Python to avoid the repository's broad HA pytest
harness. Synthetic advertisements are in-memory fixtures, never transmitted.
Only storage, dependency installation, registry lookup and HA registration I/O
are substituted. Packet decoding and core iBeacon identity handling are real.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path
import struct
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID

import habluetooth
from habluetooth import BluetoothManager, set_manager
from habluetooth.central_manager import CentralBluetoothManager
import homeassistant
import homeassistant.components as ha_components
from home_assistant_bluetooth import BluetoothServiceInfo, BluetoothServiceInfoBleak

_HA_MODULES_BEFORE = set(sys.modules)
_MISSING = object()
_HA_COMPONENTS_BEFORE = {
    name: getattr(ha_components, name, _MISSING) for name in ("bluetooth", "mqtt", "ibeacon")
}


def _isolate_ha_io():
    """Keep integration loaders from enumerating USB or opening MQTT in this test."""
    name = "homeassistant.components.bluetooth"
    if name not in sys.modules:
        module = ModuleType(name)
        module.__path__ = [str(Path(homeassistant.__file__).parent / "components" / "bluetooth")]
        for attr in ("BaseHaRemoteScanner", "BluetoothScanningMode",
                     "FALLBACK_MAXIMUM_STALE_ADVERTISEMENT_SECONDS"):
            setattr(module, attr, getattr(habluetooth, attr))
        module.BluetoothServiceInfo = BluetoothServiceInfo
        module.BluetoothServiceInfoBleak = BluetoothServiceInfoBleak
        for attr in ("async_remote_scanner_enabled", "async_register_scanner",
                     "async_track_unavailable"):
            setattr(module, attr, Mock())
        sys.modules[name] = module
        from homeassistant.components.bluetooth.models import BluetoothChange
        module.BluetoothChange = BluetoothChange
    name = "homeassistant.components.mqtt"
    if name not in sys.modules:
        module = ModuleType(name)
        module.async_subscribe = AsyncMock()
        module.async_publish = AsyncMock()
        sys.modules[name] = module


_isolate_ha_io()
from homeassistant.components.ibeacon import coordinator as core_ibeacon  # noqa: E402


def _load_adapter():
    """Load the actual adapter without starting Plumage's unrelated platforms."""
    name = "_plumage_beacon_adapter_contract"
    root = Path(__file__).parents[1] / "custom_components" / "plumage"
    package = ModuleType(name)
    package.__path__ = [str(root)]
    sys.modules[name] = package
    spec = importlib.util.spec_from_file_location(f"{name}.beacons", root / "beacons.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


beacons = _load_adapter()
# Keep the loader substitutes confined to the captured adapter/core modules.
# Other repository tests must still be able to import the real HA integrations.
for _module_name in tuple(sys.modules):
    if _module_name not in _HA_MODULES_BEFORE and any(
        _module_name == f"homeassistant.components.{name}"
        or _module_name.startswith(f"homeassistant.components.{name}.")
        for name in _HA_COMPONENTS_BEFORE
    ):
        sys.modules.pop(_module_name)
for _name, _before in _HA_COMPONENTS_BEFORE.items():
    if _before is _MISSING:
        vars(ha_components).pop(_name, None)
    else:
        setattr(ha_components, _name, _before)

BEACON_UUID = "e2c56db5-dffb-48d2-b060-d0f5a71096e0"
BEACON_ADDRESS = "C0:00:00:00:00:01"
BEACON_KEY = f"ibeacon:{BEACON_UUID}:7:42"
BEACON_RAW = (
    bytes.fromhex("0201061aff4c000215")
    + UUID(BEACON_UUID).bytes
    + struct.pack(">HHb", 7, 42, -59)
)
CAPABILITY = {
    "ble_beacons": {
        "schema": 1,
        "advertisement_only": True,
        "stable_identity": "home_assistant",
        "rssi_source": "da14580_sdk5_estimate",
    }
}


class RecordingBluetoothManager(BluetoothManager):
    """Use the real in-memory Bluetooth pipeline without opening adapters."""

    def __init__(self):
        self.received = []
        super().__init__()

    def _discover_service_info(self, info):
        self.received.append(info)


class BeaconAdapterContractTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.now = 1000.0
        self.epoch = 1_800_000_000.0
        self.receivers = []
        self.devices = {}
        self.unregisters = []
        self.old_manager = CentralBluetoothManager.manager
        self.bluetooth_manager = RecordingBluetoothManager()
        set_manager(self.bluetooth_manager)
        self.hub = SimpleNamespace(
            entry_id="existing-core-ibeacon",
            source="user",
            disabled_by=None,
            options={"allow_nameless_uuids": ["aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"]},
            data={},
        )
        self.hass = SimpleNamespace(
            data={},
            config_entries=SimpleNamespace(
                async_entries=Mock(return_value=[self.hub]),
                options=SimpleNamespace(
                    async_init=AsyncMock(return_value={"type": "create_entry"})
                ),
            ),
        )
        self.store = SimpleNamespace(
            async_load=AsyncMock(return_value=None), async_save=AsyncMock(), async_delay_save=Mock()
        )
        self.patchers = [
            patch.object(beacons, "IBeaconCompatibility", return_value=SimpleNamespace(
                ready=True, error=None, async_install=AsyncMock(),
                receiver_started=Mock(), scanner_ready=Mock(), receiver_stopped=Mock(),
                view=Mock(return_value={}),
            )),
            patch.object(beacons, "Store", return_value=self.store),
            patch.object(sys.modules[f"{beacons.__package__}.private_ble_identity"], "Store", return_value=SimpleNamespace(
                async_load=AsyncMock(return_value=None), async_save=AsyncMock(), async_delay_save=Mock())),
            patch.object(sys.modules[f"{beacons.__package__}.private_ble_identity"], "time",
                         SimpleNamespace(monotonic=lambda: self.now, time=lambda: self.epoch + self.now)),
            patch.object(beacons, "async_get_integration_with_requirements", new=AsyncMock()),
            patch.object(beacons, "async_call_later", return_value=Mock()),
            patch.object(beacons.BeaconManager, "ha_devices", return_value=[]),
            patch.object(beacons, "describe_ring", return_value={"supported": False, "available": False, "reason": "no_ha_ring_action"}),
            patch.object(beacons, "shared_entry", return_value=SimpleNamespace(entry_id="shared-beacons", disabled_by=None)),
            patch.object(
                beacons, "time",
                SimpleNamespace(monotonic=lambda: self.now, time=lambda: self.epoch + self.now),
            ),
            patch.object(beacons.mqtt, "async_subscribe", new=AsyncMock(return_value=Mock())),
            patch.object(beacons.bluetooth, "async_remote_scanner_enabled", return_value=True),
            patch.object(beacons.bluetooth, "async_register_scanner", side_effect=self.register),
        ]
        registry_lookup = ModuleType(f"{beacons.__package__}.config_flow")
        registry_lookup.thermostats = lambda hass: self.devices
        self.patchers.append(patch.dict(sys.modules, {registry_lookup.__name__: registry_lookup}))
        for patcher in self.patchers:
            patcher.start()

    async def asyncTearDown(self):
        for receiver in self.receivers:
            receiver.stop()
        self.bluetooth_manager.async_stop()
        CentralBluetoothManager.manager = self.old_manager
        for patcher in reversed(self.patchers):
            patcher.stop()

    def register(self, hass, scanner, **metadata):
        unregister = Mock(wraps=self.bluetooth_manager.async_register_scanner(scanner))
        self.unregisters.append(unregister)
        return unregister

    def message(self, value, *, retain=False):
        return SimpleNamespace(payload=json.dumps(value), retain=retain)

    def health(self, *, boot="boot-1", **changes):
        return {
            "schema": 1,
            "boot_id": boot,
            "enabled": True,
            "prepared": True,
            "supported": True,
            "status": "scanning",
            "reason": None,
            "discovery_remaining_s": 120,
            "rssi_source": "da14580_sdk5_estimate",
            "published_at_ms": round((self.epoch + self.now) * 1000),
            "command_token": "0123456789abcdef0123456789abcdef",
            **changes,
        }

    def batch(self, *, sequence=1, boot="boot-1", **changes):
        return {
            "schema": 1,
            "boot_id": boot,
            "sequence": sequence,
            "published_at_ms": round((self.epoch + self.now) * 1000),
            "observations": [{
                "address": BEACON_ADDRESS,
                "address_type": "random",
                "data_hex": BEACON_RAW.hex(),
                "rssi_raw": 180,
                "rssi_dbm": -60,
                "age_ms": 0,
                "samples": 1,
            }],
            **changes,
        }

    async def receiver(self, number=1, *, with_mac=True):
        entry = SimpleNamespace(
            data={"serial": f"TEST-NEST-{number}"},
            entry_id=f"plumage-entry-{number}", title=f"Receiver {number}",
        )
        self.devices[entry.data["serial"]] = SimpleNamespace(
            id=f"nest-device-{number}", model="Nest Gen3",
            connections={("mac", f"02:00:00:00:01:{number:02X}")} if with_mac else set(),
        )
        receiver = beacons.Beacons(self.hass, entry)
        self.receivers.append(receiver)
        await receiver.async_start()
        receiver.configure(CAPABILITY)
        receiver._availability(SimpleNamespace(payload="online"))
        receiver._receive_state(self.message(self.health()))
        self.assertIsNotNone(receiver._scanner, receiver._scanner_error)
        return receiver

    async def google_wifi(self):
        entry = SimpleNamespace(
            data={"receiver_type": "google_wifi", "receiver_id": "google_wifi_020000000201",
                  "source": "02:00:00:00:02:01", "rssi_source": "native_hci_dbm"},
            entry_id="google-wifi-entry", title="Google Wifi BLE",
        )
        device = SimpleNamespace(id="google-wifi-device", model="Google Wifi (Gale)", area_id="office")
        self.patchers.append(patch.object(beacons, "receiver_device", return_value=device))
        self.patchers[-1].start()
        receiver = beacons.Beacons(self.hass, entry)
        self.receivers.append(receiver)
        await receiver.async_start()
        return receiver

    def hci_batch(self, **changes):
        batch = self.batch(**changes)
        batch["observations"][0].update(rssi_raw=-83, rssi_dbm=-83)
        return batch

    async def test_heterogeneous_receivers_share_approval_preserve_native_signal(self):
        nest, puck = await self.receiver(), await self.google_wifi()
        puck._availability(SimpleNamespace(payload="online"))
        puck._receive_state(self.message(self.health(rssi_source="native_hci_dbm")))
        nest._receive_batch(self.message(self.batch()))
        puck._receive_batch(self.message(self.hci_batch()))
        self.assertEqual(list(puck.manager.candidates), [BEACON_KEY])
        await puck.manager.async_enroll(BEACON_KEY)
        self.assertEqual(list(puck.manager.approved), [BEACON_KEY])
        self.assertEqual(len(self.bluetooth_manager.async_scanner_devices_by_address(BEACON_ADDRESS, False)), 2)
        native = puck._scanner.get_discovered_device_advertisement_data(BEACON_ADDRESS)[1]
        self.assertEqual(native.rssi, -83)
        sources = puck.view()["candidates"][0]["sources"]
        hci = next(source for source in sources if source["source"] == puck.source)
        self.assertEqual(hci["source_id"], "ble_receiver:google_wifi_020000000201")
        self.assertEqual((hci["rssi_raw"], hci["rssi_source"], hci["area_id"]), (-83, "native_hci_dbm", "office"))
        self.assertTrue(hci["coverage"])
        puck._availability(SimpleNamespace(payload="offline"))
        hci = next(source for source in puck.view()["candidates"][0]["sources"] if source["source"] == puck.source)
        self.assertFalse(hci["coverage"])
        self.assertIsNone(puck._scanner)
        self.assertTrue(nest.operating)
        self.assertIn("last_seen", hci)

    async def test_native_profile_rejects_unsigned_or_converted_rssi(self):
        puck = await self.google_wifi()
        puck._availability(SimpleNamespace(payload="online"))
        puck._receive_state(self.message(self.health(rssi_source="native_hci_dbm")))
        puck._receive_batch(self.message(self.batch()))
        self.assertEqual(puck.manager.candidates, {})
        wrong = self.hci_batch(sequence=2)
        wrong["observations"][0]["rssi_dbm"] = -60
        puck._receive_batch(self.message(wrong))
        self.assertEqual(puck.manager.candidates, {})
        puck._receive_batch(self.message(self.hci_batch(sequence=3)))
        self.assertIn(BEACON_KEY, puck.manager.candidates)
        puck._receive_state(self.message(self.health(rssi_source="da14580_sdk5_estimate")))
        self.assertFalse(puck.operating)
        self.assertTrue(puck.view()["invalid_report"])

    async def test_fresh_retained_health_and_unknown_availability_cannot_start_scanner(self):
        puck = await self.google_wifi()
        health = self.health(rssi_source="native_hci_dbm")
        puck._receive_state(self.message(health))
        self.assertIsNone(puck._scanner)
        self.assertFalse(puck.can_command)
        puck._availability(SimpleNamespace(payload="online"))
        self.assertIsNotNone(puck._scanner)
        puck._receive_state(self.message(health, retain=True))
        self.assertIsNone(puck._scanner)
        puck._receive_batch(self.message(self.hci_batch()))
        self.assertEqual(puck.manager.candidates, {})
        puck._receive_state(self.message(health))
        self.assertIsNotNone(puck._scanner)

    async def test_receiver_runtime_registers_google_device_without_thermostat_alias(self):
        puck = await self.google_wifi()
        entry = puck.entry
        created = Mock()
        registry = SimpleNamespace(async_get_or_create=created)
        with (
            patch.object(beacons.dr, "async_get", return_value=registry),
            patch.object(beacons.mqtt, "async_subscribe_connection_status", return_value=Mock(), create=True),
            patch.object(beacons, "async_get_integration", new=AsyncMock(return_value=SimpleNamespace(version="1.8.0"))),
        ):
            runtime = beacons.BeaconReceiver(self.hass, entry)
            await runtime.async_start()
            runtime.async_stop()
        metadata = created.call_args.kwargs
        self.assertEqual(metadata["manufacturer"], "Google")
        self.assertEqual(metadata["model"], "Google Wifi (Gale)")
        self.assertEqual(metadata["identifiers"], {("plumage", "ble_receiver:google_wifi_020000000201")})
        self.assertNotIn("serial_number", metadata)
        self.assertEqual(runtime.version, "1.8.0")

    async def test_cancelled_receiver_start_releases_partial_subscriptions_and_ownership(self):
        entry = SimpleNamespace(
            data={"serial": "CANCELLED-NEST"}, entry_id="cancelled-receiver", title="Cancelled receiver",
        )
        receiver = beacons.Beacons(self.hass, entry)
        self.receivers.append(receiver)
        partial_unsubscribe = Mock()
        second_subscription = asyncio.Event()
        subscription_calls = []

        async def subscribe(hass, topic, handler):
            subscription_calls.append(topic)
            if len(subscription_calls) == 1:
                return partial_unsubscribe
            second_subscription.set()
            await asyncio.Event().wait()

        with patch.object(beacons.mqtt, "async_subscribe", new=AsyncMock(side_effect=subscribe)):
            task = asyncio.create_task(receiver.async_start())
            await asyncio.wait_for(second_subscription.wait(), 1)
            self.assertIs(receiver.manager.receivers[receiver.serial], receiver)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        partial_unsubscribe.assert_called_once()
        self.assertEqual(receiver._unsubscribe, [])
        self.assertNotIn(receiver.serial, receiver.manager.receivers)
        receiver.manager.compat.receiver_started.assert_called_once_with(receiver)
        receiver.manager.compat.receiver_stopped.assert_called_once_with(receiver)

    async def test_cancelled_generic_receiver_load_releases_connection_subscription(self):
        entry = SimpleNamespace(
            data={"receiver_type": "google_wifi", "receiver_id": "google_wifi_020000000201",
                  "source": "02:00:00:00:02:01", "rssi_source": "native_hci_dbm"},
            entry_id="cancelled-google-wifi", title="Google Wifi BLE",
        )
        runtime = beacons.BeaconReceiver(self.hass, entry)
        self.receivers.append(runtime.beacons)
        status_unsubscribe = Mock()
        load_started = asyncio.Event()

        async def load():
            load_started.set()
            await asyncio.Event().wait()

        with (
            patch.object(beacons.dr, "async_get", return_value=SimpleNamespace(async_get_or_create=Mock())),
            patch.object(beacons.mqtt, "async_subscribe_connection_status", return_value=status_unsubscribe, create=True),
            patch.object(runtime.beacons.manager, "async_load", new=AsyncMock(side_effect=load)),
        ):
            task = asyncio.create_task(runtime.async_start())
            await asyncio.wait_for(load_started.wait(), 1)
            self.assertEqual(runtime.beacons._unsubscribe, [status_unsubscribe])
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        status_unsubscribe.assert_called_once()
        self.assertEqual(runtime.beacons._unsubscribe, [])
        self.assertEqual(runtime.beacons.manager.receivers, {})
        runtime.beacons.manager.compat.receiver_started.assert_not_called()
        runtime.beacons.manager.compat.receiver_stopped.assert_called_once_with(runtime.beacons)

    async def approved_receiver(self):
        receiver = await self.receiver()
        receiver._receive_batch(self.message(self.batch()))
        await receiver.manager.async_enroll(BEACON_KEY)
        self.bluetooth_manager.received.clear()
        return receiver

    async def test_phone_enrollment_requires_real_match_and_only_approved_rotations_forward(self):
        receiver, second = await self.receiver(), await self.receiver(2)
        manager = receiver.manager
        pending = await manager.async_prepare_phone("Synthetic phone", "0" * 32, "owner")
        first, rotated, wrong = "40:01:02:0A:C4:A6", "40:02:03:D2:74:CE", "40:00:00:D2:74:CE"
        item = {**self.batch()["observations"][0], "address": first, "data_hex": "020106"}
        with self.assertRaises(beacons.HomeAssistantError):
            await manager.async_enroll_phone(pending["token"], "owner")
        receiver._receive_batch(self.message(self.batch(observations=[item])))
        self.assertEqual(self.bluetooth_manager.received, [])
        device = SimpleNamespace(id="phone-device", name="Synthetic phone", name_by_user=None)
        registry = SimpleNamespace(async_get_or_create=Mock(return_value=device), async_get_device=Mock(return_value=device))
        with patch.object(beacons.dr, "async_get", return_value=registry), patch.object(beacons.er, "async_entries_for_device", return_value=[]), patch.object(beacons.er, "async_get", return_value=SimpleNamespace()):
            result = await manager.async_enroll_phone(pending["token"], "owner")
        key = result["key"]
        self.assertTrue(key.startswith("private_ble:"))
        self.assertTrue(beacons._approval(key, manager.approved[key]))
        self.assertNotIn("connections", registry.async_get_or_create.call_args.kwargs)
        self.assertNotIn("0" * 32, json.dumps(self.store.async_save.await_args.args[0]))
        self.now += 1
        receiver._receive_batch(self.message(self.batch(sequence=2, observations=[item])))
        second._receive_batch(self.message(self.batch(observations=[{**item, "address": rotated}])))
        receiver._receive_batch(self.message(self.batch(sequence=3, observations=[{**item, "address": wrong}])))
        self.assertEqual(set(manager.approved), {key})
        self.assertEqual({row.address for row in self.bluetooth_manager.received}, {first, rotated})
        self.assertEqual({row["address"] for row in manager.observations.records.values()}, {first, rotated})
        with patch.object(manager, "approved_devices", return_value=[]):
            phone_rows = [row for row in manager.catalogue() if row["kind"] == "private_ble"]
        self.assertEqual(len(phone_rows), 1)
        self.assertEqual(phone_rows[0]["key"], key)
        self.assertEqual(len(phone_rows[0]["sources"]), 2)

    async def test_person_greeting_hook_uses_fresh_nest_factory_distance_and_opt_in(self):
        receiver = await self.approved_receiver()
        manager = receiver.manager
        person = SimpleNamespace(entity_id="person.owner", name="Owner", state="unknown")
        self.hass.states = SimpleNamespace(get=lambda key: person if key == person.entity_id else None,
                                          async_all=lambda _domain: [person])
        manager.service_entry = SimpleNamespace(disabled_by=None)
        receiver.configure({**CAPABILITY, "greeting": {"schema": 1, "command": "greeting", "max_text_chars": 80,
                                                       "max_ttl_ms": 10000, "duration_ms": 4000}})
        await manager.async_set_beacon_person(BEACON_KEY, person.entity_id, greeting_enabled=True)
        module = sys.modules[f"{beacons.__package__}.beacon_greetings"]
        tasks = []
        def task(coroutine):
            value = asyncio.create_task(coroutine)
            tasks.append(value)
            return value
        self.hass.async_create_task = task
        beacons.mqtt.async_publish.reset_mock()
        start = self.now
        with patch.object(module, "time", SimpleNamespace(monotonic=lambda: self.now, time=lambda: self.epoch + self.now)), patch.object(module.dt_util, "now", return_value=SimpleNamespace(hour=9)):
            for sequence, offset in enumerate((1, 2, 4), 2):
                self.now = start + offset
                receiver._receive_batch(self.message(self.batch(sequence=sequence)))
            await asyncio.gather(*tasks)
        beacons.mqtt.async_publish.assert_awaited_once()
        call = beacons.mqtt.async_publish.await_args
        self.assertEqual(call.args[1], f"{receiver.base}/set/greeting")
        self.assertEqual(json.loads(call.args[2])["text"], "Good morning, Owner.")
        self.assertEqual(call.kwargs, {"qos": 1, "retain": False})

    async def test_deliberate_calibration_uses_future_samples_and_keeps_saved_scope_visible(self):
        receiver = await self.approved_receiver()
        manager = receiver.manager
        await manager.async_start_calibration(BEACON_KEY, receiver.source_id, BEACON_ADDRESS, "random", 1)
        finish = beacons.async_call_later.call_args.args[2]
        capture = manager.calibration(BEACON_KEY)["captures"][0]
        self.assertEqual(capture["sample_count"], 0)
        self.assertEqual(capture["status"], "collecting")
        start = self.now
        for offset in range(1, 7):
            self.now = start + offset
            receiver._receive_batch(self.message(self.batch(sequence=offset + 1)))
        self.now = start + 12
        await finish(None)
        value = manager.calibration(BEACON_KEY)
        self.assertEqual(value["status"], "calibrated")
        self.assertEqual(value["records"][0]["sample_count"], 6)
        self.assertEqual(value["estimate"]["distance_m"], 1)
        self.assertIn("calibrations", self.store.async_save.await_args.args[0])
        manager.candidates.clear()
        value = manager.calibration(BEACON_KEY)
        self.assertEqual(value["sources"][0]["source_id"], receiver.source_id)
        self.assertFalse(value["sources"][0]["can_start"])
        await manager.async_clear_calibration(BEACON_KEY, receiver.source_id, BEACON_ADDRESS, "random")
        self.assertEqual(manager.calibration(BEACON_KEY)["records"], [])

    async def test_automatic_picker_merges_name_and_tracker_formats_hides_noise(self):
        receiver = await self.receiver()
        receiver._receive_state(self.message(self.health(discovery_remaining_s=0)))
        self.assertFalse(receiver.discovering)
        generic = self.batch()
        generic["observations"][0]["data_hex"] = "070956697267696c05ff4c001005"
        receiver._receive_batch(self.message(generic))
        typed_key = f"observed:random:{BEACON_ADDRESS}"
        self.assertIn(typed_key, receiver.manager.candidates)
        snapshot = receiver.view()
        self.assertEqual(snapshot["candidates"], [])
        self.assertEqual(snapshot["hidden_candidate_count"], 1)
        self.assertEqual(snapshot["advanced_candidates"][0]["name"], "Virgil")
        with patch.object(beacons, "describe_ring", return_value={"supported": True, "available": False,
                                                               "reason": "no_connectable_receiver", "device_name": "User's Tile"}):
            known = receiver.view()["candidates"][0]
            self.assertEqual(known["type_label"], "Tile (Home Assistant)")
            self.assertEqual(known["name"], "Virgil")

        self.now += 1
        tracker = self.batch(sequence=2)
        tracker["observations"][0]["data_hex"] = "02010607ff4c0012021000"
        receiver._receive_batch(self.message(tracker))
        snapshot = receiver.view()
        self.assertEqual(len(snapshot["candidates"]), 1)
        self.assertEqual(snapshot["hidden_candidate_count"], 0)
        row = snapshot["candidates"][0]
        self.assertEqual(row["key"], typed_key)
        self.assertEqual(row["name"], "Virgil")
        self.assertEqual(row["sample_count"], 2)
        self.assertEqual(row["last_seen"], self.epoch + self.now)
        self.assertIsNone(row["distance_m"])
        self.assertEqual(row["distance_unknown_reason"], "no_advertised_1m_calibration")
        self.assertNotIn("_format_seen", row)
        self.assertNotIn("_signal_samples", row["sources"][0])
        self.assertEqual(self.bluetooth_manager.received, [])
        self.store.async_save.assert_not_awaited()

    async def test_truncated_findmy_and_other_address_type_are_not_tag_group(self):
        receiver = await self.receiver()
        truncated = self.batch()
        truncated["observations"][0]["data_hex"] = "07ff4c0012191000"
        receiver._receive_batch(self.message(truncated))
        self.assertEqual(receiver.view()["candidates"], [])
        self.assertEqual(receiver.view()["hidden_candidate_count"], 1)
        self.now += 1
        tracker = self.batch(sequence=2)
        tracker["observations"][0].update(data_hex="02010607ff4c0012021000", address_type="public")
        receiver._receive_batch(self.message(tracker))
        self.assertEqual(len(receiver.manager.candidates), 2)
        self.assertEqual(receiver.view()["candidates"][0]["key"], f"observed:public:{BEACON_ADDRESS}")
        self.assertEqual(receiver.view()["hidden_candidate_count"], 1)

    async def test_ibeacon_picker_name_deduplicates_and_distance_needs_calibration(self):
        receiver = await self.receiver()
        named = self.batch()
        named["observations"][0]["data_hex"] = "070956697267696c"
        receiver._receive_batch(self.message(named))
        self.now += 1
        receiver._receive_batch(self.message(self.batch(sequence=2)))
        snapshot = receiver.view()
        self.assertEqual(len(snapshot["candidates"]), 1)
        self.assertEqual(snapshot["hidden_candidate_count"], 0)
        row = snapshot["candidates"][0]
        self.assertEqual(row["name"], "Virgil")
        self.assertTrue(row["strongest_current"])
        self.assertEqual(row["distance_quality"], "rough_estimate")
        self.assertIsNotNone(row["distance_m"])
        self.assertEqual(row["distance_method"], "ibeacon_ble_advertised_1m_calibration")
        first_window = row["sources"][0]["window_id"]
        self.now += 1
        invalid = self.batch(sequence=3)
        invalid["observations"][0]["data_hex"] = (BEACON_RAW[:-1] + bytes([0])).hex()
        receiver._receive_batch(self.message(invalid))
        row = receiver.view()["candidates"][0]
        self.assertIsNone(row["distance_m"])
        self.assertEqual(row["distance_unknown_reason"], "invalid_advertised_calibration")
        self.assertEqual(row["sources"][0]["window_id"], first_window)
        self.now += 6
        row = receiver.view()["candidates"][0]
        self.assertFalse(row["strongest_current"])
        self.assertIsNone(row["strongest_rssi"])
        self.assertEqual(row["distance_unknown_reason"], "no_current_measurement")

    async def test_explicit_monitor_requires_exact_fresh_scope_and_never_forwards(self):
        receiver = await self.receiver()
        batch = self.batch()
        batch["observations"][0]["data_hex"] = "02010607ff4c0012021000"
        receiver._receive_batch(self.message(batch))
        key = f"observed:random:{BEACON_ADDRESS}"
        manager = receiver.manager
        registry = SimpleNamespace(async_get_device=Mock(return_value=None), async_get_or_create=Mock())
        receiver.forward = Mock()
        with patch.object(beacons.dr, "async_get", return_value=registry):
            with self.assertRaises(beacons.HomeAssistantError):
                await manager.async_monitor(key)
            manager.candidates[key]["address_type"] = "public"
            with self.assertRaises(beacons.HomeAssistantError):
                await manager.async_monitor(key, acknowledge_identity_changes=True)
            registry.async_get_or_create.assert_not_called()
            manager.candidates[key]["address_type"] = "random"
            await manager.async_monitor(key, acknowledge_identity_changes=True)
            approval = dict(manager.approved[key])
            self.assertEqual(approval["identity_scope"], "advertiser_address")
            self.assertIsNone(approval["identity"])
            self.assertNotIn("connections", registry.async_get_or_create.call_args.kwargs)
            with self.assertRaises(beacons.HomeAssistantError):
                await manager.async_monitor(key, acknowledge_identity_changes=True)
            self.assertEqual(manager.approved[key], approval)
            registry.async_get_or_create.assert_called_once()
            self.hass.config_entries.options.async_init.assert_not_awaited()
            receiver._receive_batch(self.message(self.batch(sequence=2, observations=batch["observations"])))
            receiver.forward.assert_not_called()
            batch["observations"][0]["address_type"] = "public"
            receiver._receive_batch(self.message(self.batch(sequence=3, observations=batch["observations"])))
            self.assertEqual(manager.candidates[key]["address_type"], "random")
            self.assertEqual(manager.approved[key], approval)

    async def test_core_fixed_mac_siblings_keep_separate_observation_targets(self):
        receiver = await self.approved_receiver()
        stem = f"{BEACON_UUID}_7_42"
        other = "C0:00:00:00:00:02"
        first = SimpleNamespace(id="first", identifiers={("ibeacon", f"{stem}_{BEACON_ADDRESS}")})
        second = SimpleNamespace(id="second", identifiers={("ibeacon", f"{stem}_{other}")})
        registry = SimpleNamespace(devices={"first": first, "second": second})
        with patch.object(beacons.dr, "async_get", return_value=registry):
            targets = receiver.manager.telemetry_devices()
        self.assertEqual([(device.id, address) for _key, device, address in targets],
                         [("first", BEACON_ADDRESS), ("second", other)])

    async def test_missing_network_mac_uses_stable_opaque_receiver_source(self):
        receiver = await self.receiver(with_mac=False)
        expected_source = "plumage:TEST-NEST-1"
        self.assertEqual(receiver.source, expected_source)
        self.assertIs(
            self.bluetooth_manager.async_scanner_by_source(expected_source),
            receiver._scanner,
        )
        receiver._receive_batch(self.message(self.batch()))
        await receiver.manager.async_enroll(BEACON_KEY)
        info = self.bluetooth_manager.received[-1]
        self.assertEqual(info.source, expected_source)
        self.assertEqual(info.address, BEACON_ADDRESS)
        self.assertEqual(info.raw, BEACON_RAW)

        receiver.stop()
        restored = await self.receiver(with_mac=False)
        self.assertEqual(restored.source, expected_source)
        self.assertIs(
            self.bluetooth_manager.async_scanner_by_source(expected_source),
            restored._scanner,
        )

    async def test_two_receivers_share_one_approval_and_core_identity(self):
        first, second = await self.receiver(1), await self.receiver(2)
        first._receive_batch(self.message(self.batch()))
        second._receive_batch(self.message(self.batch()))
        manager = first.manager
        self.assertIs(manager, second.manager)
        self.assertEqual(list(manager.candidates), [BEACON_KEY])
        self.assertEqual(len(manager.candidates[BEACON_KEY]["sources"]), 2)
        self.assertEqual(self.bluetooth_manager.received, [])

        await manager.async_enroll(BEACON_KEY)
        self.assertEqual(list(manager.approved), [BEACON_KEY])
        self.store.async_save.assert_awaited_once()
        sightings = self.bluetooth_manager.async_scanner_devices_by_address(
            BEACON_ADDRESS, False
        )
        self.assertEqual(len(sightings), 2)
        self.assertEqual(
            {sighting.scanner.source for sighting in sightings},
            {first.source, second.source},
        )
        self.hass.config_entries.options.async_init.assert_awaited_once_with(
            self.hub.entry_id,
            data={
                "allow_nameless_uuids": self.hub.options["allow_nameless_uuids"],
                "new_uuid": BEACON_UUID,
            },
        )

        entry = Mock(data={}, options={"allow_nameless_uuids": [BEACON_UUID]})
        coordinator = core_ibeacon.IBeaconCoordinator(self.hass, entry, Mock())
        await coordinator._ibeacon_parser.async_setup()
        with (
            patch.object(core_ibeacon, "async_dispatcher_send") as dispatch,
            patch.object(core_ibeacon.bluetooth, "async_track_unavailable", return_value=Mock()),
        ):
            for sighting in sightings:
                info = BluetoothServiceInfoBleak.from_device_and_advertisement_data(
                    sighting.ble_device, sighting.advertisement,
                    sighting.scanner.source,
                    sighting.scanner.discovered_device_timestamps[BEACON_ADDRESS],
                    False,
                )
                coordinator._async_update_ibeacon(
                    info, beacons.bluetooth.BluetoothChange.ADVERTISEMENT
                )
        created = [call for call in dispatch.call_args_list
                   if call.args[1] == core_ibeacon.SIGNAL_IBEACON_DEVICE_NEW]
        self.assertEqual(len(created), 1)
        self.assertEqual(created[0].args[2], f"{BEACON_UUID}_7_42_{BEACON_ADDRESS}")
        self.assertEqual(created[0].args[4].uuid, UUID(BEACON_UUID))

    async def test_retained_reordered_and_old_boot_batches_do_not_refresh(self):
        receiver = await self.approved_receiver()
        receiver._receive_batch(self.message(self.batch(sequence=10)))
        original_time = receiver._scanner.discovered_device_timestamps[BEACON_ADDRESS]
        self.now += 1
        receiver._receive_batch(self.message(self.batch(sequence=11), retain=True))
        receiver._receive_batch(self.message(self.batch(sequence=9)))
        receiver._receive_batch(self.message(self.batch(sequence=10)))
        receiver._receive_batch(self.message(self.batch(sequence=12, boot="old-boot")))
        self.assertEqual(
            receiver._scanner.discovered_device_timestamps[BEACON_ADDRESS], original_time
        )

    async def test_broker_queue_delay_and_total_age_do_not_resurrect_presence(self):
        receiver = await self.approved_receiver()
        original_time = receiver._scanner.discovered_device_timestamps[BEACON_ADDRESS]
        stale = self.batch(sequence=10)
        self.now += 6
        receiver._receive_batch(self.message(stale))
        future = self.batch(sequence=11)
        future["published_at_ms"] += 2001
        receiver._receive_batch(self.message(future))
        combined = self.batch(sequence=12)
        combined["published_at_ms"] -= 3000
        combined["observations"][0]["age_ms"] = 2001
        receiver._receive_batch(self.message(combined))
        self.assertEqual(
            receiver._scanner.discovered_device_timestamps[BEACON_ADDRESS], original_time
        )
        fresh = self.batch(sequence=13)
        fresh["observations"][0]["rssi_dbm"] = -61
        receiver._receive_batch(self.message(fresh))
        self.assertEqual(
            receiver._scanner.get_discovered_device_advertisement_data(BEACON_ADDRESS)[1].rssi,
            -61,
        )

    async def test_disabled_or_stale_receiver_unregisters(self):
        receiver = await self.approved_receiver()
        unregister = self.unregisters[-1]
        receiver._receive_state(self.message(self.health(
            enabled=False, status="disabled", discovery_remaining_s=0,
        )))
        self.assertIsNone(receiver._scanner)
        unregister.assert_called_once()
        receiver._receive_batch(self.message(self.batch(sequence=10)))
        self.assertEqual(self.bluetooth_manager.received, [])

        receiver._receive_state(self.message(self.health()))
        unregister = self.unregisters[-1]
        self.now += beacons.HEALTH_STALE_AFTER + 1
        receiver._expired(None)
        self.assertIsNone(receiver._scanner)
        unregister.assert_called_once()

    async def test_stale_retained_health_does_not_claim_current_coverage(self):
        receiver = await self.receiver()
        stale = self.health()
        stale["published_at_ms"] -= 30_001
        receiver._receive_state(self.message(stale, retain=True))
        self.assertFalse(receiver.operating)
        self.assertIsNone(receiver._scanner)
        receiver._receive_batch(self.message(self.batch(sequence=10)))
        self.assertEqual(self.bluetooth_manager.received, [])

    async def test_boot_transition_replaces_provider_and_rejects_old_session(self):
        receiver = await self.approved_receiver()
        receiver._receive_batch(self.message(self.batch(sequence=20)))
        old_scanner = receiver._scanner
        old_unregister = self.unregisters[-1]
        self.assertIn(BEACON_ADDRESS, old_scanner.discovered_device_timestamps)

        receiver._receive_state(self.message(self.health(boot="boot-2")))
        old_unregister.assert_called_once()
        self.assertIsNot(receiver._scanner, old_scanner)
        self.assertNotIn(BEACON_ADDRESS, receiver._scanner.discovered_device_timestamps)
        self.assertIsNone(receiver._sequence)
        self.assertIsNone(receiver._last_batch_mono)

        receiver._receive_state(self.message(self.health(boot="boot-1")))
        receiver._receive_batch(self.message(self.batch(sequence=21, boot="boot-1")))
        self.assertEqual(receiver.state["boot_id"], "boot-2")
        self.assertNotIn(BEACON_ADDRESS, receiver._scanner.discovered_device_timestamps)
        receiver._receive_batch(self.message(self.batch(sequence=1, boot="boot-2")))
        self.assertIn(BEACON_ADDRESS, receiver._scanner.discovered_device_timestamps)

    async def test_boot_health_alone_does_not_refresh_catalogue_observation(self):
        receiver = await self.approved_receiver()
        before = receiver.view()["candidates"][0]["sources"][0]
        self.assertTrue(before["observation_current"])
        self.assertEqual(before["observed_boot_id"], "boot-1")
        receiver._receive_state(self.message(self.health(boot="boot-2")))
        historical = receiver.view()["candidates"][0]["sources"][0]
        self.assertTrue(historical["receiver_coverage"])
        self.assertFalse(historical["observation_current"])
        self.assertFalse(historical["coverage"])
        self.assertEqual(historical["last_seen"], before["last_seen"])
        receiver._receive_batch(self.message(self.batch(boot="boot-2")))
        fresh = receiver.view()["candidates"][0]["sources"][0]
        self.assertTrue(fresh["observation_current"])
        self.assertEqual(fresh["observed_boot_id"], "boot-2")

    async def test_same_boot_outage_needs_new_advertisement_for_current_source(self):
        receiver = await self.approved_receiver()
        before = receiver.view()["candidates"][0]["sources"][0]
        receiver._availability(SimpleNamespace(payload="offline"))
        receiver._availability(SimpleNamespace(payload="online"))
        receiver._receive_state(self.message(self.health()))
        source = receiver.view()["candidates"][0]["sources"][0]
        self.assertTrue(source["receiver_coverage"])
        self.assertFalse(source["observation_current"])
        self.assertFalse(source["coverage"])
        self.assertEqual(source["last_seen"], before["last_seen"])
        receiver._receive_batch(self.message(self.batch(sequence=2)))
        self.assertTrue(receiver.view()["candidates"][0]["sources"][0]["observation_current"])
        receiver._receive_state(self.message(self.health(command_token="fedcba9876543210fedcba9876543210")))
        self.assertFalse(receiver.view()["candidates"][0]["sources"][0]["observation_current"])

    async def test_enrollment_after_boot_change_waits_for_new_advertisement(self):
        receiver = await self.receiver()
        receiver._receive_batch(self.message(self.batch()))
        self.assertIn(BEACON_KEY, receiver.manager.candidates)
        receiver._receive_state(self.message(self.health(boot="boot-2")))
        self.assertTrue(receiver.operating)
        self.assertFalse(receiver.view()["candidates"][0]["sources"][0]["observation_current"])

        await receiver.manager.async_enroll(BEACON_KEY)
        self.assertEqual(self.bluetooth_manager.received, [])
        self.assertNotIn(BEACON_ADDRESS, receiver._scanner.discovered_device_timestamps)
        receiver._receive_batch(self.message(self.batch(boot="boot-2")))
        self.assertIn(BEACON_ADDRESS, receiver._scanner.discovered_device_timestamps)
        self.assertEqual(len(self.bluetooth_manager.received), 1)

    async def test_enrollment_after_same_boot_entry_reload_waits_for_new_advertisement(self):
        previous = await self.receiver()
        previous._receive_batch(self.message(self.batch()))
        generation = previous._generation
        previous.stop()
        receiver = await self.receiver()
        self.assertNotEqual(receiver._generation, generation)
        self.assertEqual(receiver.state["boot_id"], previous.state["boot_id"])
        self.assertTrue(receiver.operating)
        source = receiver.view()["candidates"][0]["sources"][0]
        self.assertFalse(source["observation_current"])
        self.assertFalse(source["coverage"])

        await receiver.manager.async_enroll(BEACON_KEY)
        self.assertEqual(self.bluetooth_manager.received, [])
        self.assertNotIn(BEACON_ADDRESS, receiver._scanner.discovered_device_timestamps)
        receiver._receive_batch(self.message(self.batch()))
        self.assertIn(BEACON_ADDRESS, receiver._scanner.discovered_device_timestamps)
        self.assertTrue(receiver.view()["candidates"][0]["sources"][0]["observation_current"])
        self.assertEqual(len(self.bluetooth_manager.received), 1)

    async def test_commands_require_fresh_nonretained_session_token(self):
        receiver = await self.receiver()
        with patch.object(beacons.mqtt, "async_publish", new=AsyncMock()) as publish:
            await receiver.async_command(enabled=True)
            first_payload = json.loads(publish.await_args.args[2])
            self.assertEqual(first_payload["command_token"], self.health()["command_token"])
            self.assertTrue(first_payload["enabled"])

            receiver._receive_state(self.message(self.health(), retain=True))
            with self.assertRaises(beacons.HomeAssistantError):
                await receiver.async_command(enabled=True)
            self.assertEqual(publish.await_count, 1)

            self.now += beacons.HEALTH_STALE_AFTER + 1
            with self.assertRaises(beacons.HomeAssistantError):
                await receiver.async_command(discovery_seconds=10)
            self.assertEqual(publish.await_count, 1)

            fresh_token = "fedcba9876543210fedcba9876543210"
            receiver._receive_state(self.message(self.health(command_token=fresh_token)))
            await receiver.async_command(discovery_seconds=10)
            self.assertEqual(json.loads(publish.await_args.args[2]), {
                "command_token": fresh_token, "discovery_seconds": 10,
            })


if __name__ == "__main__":
    unittest.main()
