"""Measured, opt-in proximity greetings; no live broker, HA or BLE actions."""

import asyncio
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.exceptions import HomeAssistantError

ROOT = Path(__file__).parents[1] / "custom_components/plumage"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


mqtt = ModuleType("homeassistant.components.mqtt")
mqtt.async_publish = AsyncMock()
with patch.dict(sys.modules, {mqtt.__name__: mqtt}):
    greetings = load("_beacon_greetings_contract", "beacon_greetings.py")
calibration = load("_greeting_calibration_contract", "beacon_calibration.py")

KEY = "private_ble:00000000-0000-0000-0000-000000000001"
OTHER = "private_ble:00000000-0000-0000-0000-000000000002"
ADDRESS = "40:01:02:0A:C4:A6"
PERSON = "person.owner"


class GreetingsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.now, self.wall = 1000.0, 1_800_000_000.0
        self.tasks = []
        self.people = {PERSON: SimpleNamespace(entity_id=PERSON, name="Owner")}

        def task(coroutine):
            value = asyncio.create_task(coroutine)
            self.tasks.append(value)
            return value

        self.hass = SimpleNamespace(states=SimpleNamespace(get=self.people.get, async_all=lambda _domain: list(self.people.values())),
                                    async_create_task=task)
        self.manager = SimpleNamespace(hass=self.hass, approved={KEY: {"kind": "private_ble", "identity": None}},
            receivers={}, observations=SimpleNamespace(records={}), calibrations=calibration.Calibrations(),
            owner_entry=Mock(), _store=SimpleNamespace(async_save=AsyncMock(), async_delay_save=Mock()),
            service_entry=SimpleNamespace(disabled_by=None))
        self.model = greetings.BeaconGreetings(self.manager)
        self.manager._data_to_save = lambda: {"greetings": self.model.serialize()}
        self.nest = self.receiver("nest:one", generic=False)
        self.puck = self.receiver("wifi:one", generic=True)
        self.manager.receivers = {"nest": self.nest, "wifi": self.puck}
        for patcher in (patch.object(greetings, "time", SimpleNamespace(monotonic=lambda: self.now, time=lambda: self.wall)),
                        patch.object(greetings.dt_util, "now", return_value=SimpleNamespace(hour=9))):
            patcher.start()
            self.addCleanup(patcher.stop)
        mqtt.async_publish.reset_mock()

    async def asyncTearDown(self):
        if self.tasks:
            await asyncio.gather(*self.tasks)

    @staticmethod
    def receiver(source, generic=False):
        return SimpleNamespace(source_id=source, generic=generic, entry=SimpleNamespace(title=source),
            rssi_source="native_hci_dbm" if generic else "da14580_sdk5_estimate", _generation="first",
            operating=True, can_command=True, greeting_supported=not generic, base=f"nestlocal/{source}")

    def reference(self, key=KEY, receiver=None):
        receiver = receiver or self.nest
        record = {"key": key, "source_id": receiver.source_id, "address": ADDRESS, "address_type": "random",
            "rssi_source": receiver.rssi_source, "reference_m": 1, "reference_rssi": -60, "mean_rssi": -60,
            "mad_db": 0, "sample_count": 6, "sample_span_s": 5, "created_at": self.wall,
            "path_loss_exponent": 2.0}
        self.manager.calibrations.records[(key, receiver.source_id, ADDRESS, "random", receiver.rssi_source)] = record

    async def assign(self, key=KEY, **fields):
        return await self.model.async_assign(key, PERSON, greeting_enabled=True, **fields)

    def observe(self, offset, *, key=KEY, rssi=-60, receiver=None, factory=None, restored=False):
        receiver = receiver or self.nest
        self.now, self.wall = 1000 + offset, 1_800_000_000 + offset
        sample = {"key": key, "source_id": receiver.source_id, "address": ADDRESS, "address_type": "random",
                  "rssi_source": receiver.rssi_source, "observed_mono": None if restored else self.now,
                  "generation": receiver._generation, "smoothed_rssi": rssi}
        self.manager.observations.records[(key, ADDRESS, receiver.source_id)] = sample
        self.model.observe(key, receiver, {"address": ADDRESS}, self.now, factory)

    async def drain(self):
        if self.tasks:
            await asyncio.gather(*self.tasks)

    async def test_own_nest_calibration_fresh_dwell_and_silent_nonretained_command(self):
        await self.assign()
        self.reference()
        self.observe(0)
        self.observe(0)  # Duplicate time is not another dwell sample.
        self.observe(1)
        mqtt.async_publish.assert_not_awaited()
        self.observe(3)
        await self.drain()
        mqtt.async_publish.assert_awaited_once()
        args = mqtt.async_publish.await_args
        self.assertEqual(args.args[1], f"{self.nest.base}/set/greeting")
        self.assertEqual(args.kwargs, {"qos": 1, "retain": False})
        payload = json.loads(args.args[2])
        self.assertEqual(payload["text"], "Good morning, Owner.")
        self.assertEqual(payload["expires_at_ms"] - payload["issued_at_ms"], 8000)
        self.assertEqual(payload["schema"], 1)
        self.assertNotIn("person_entity_id", payload)
        for offset in (4, 5, 310, 311, 314):
            self.observe(offset)
        await self.drain()
        mqtt.async_publish.assert_awaited_once()  # Cooldown expiry alone cannot rearm.

    async def test_google_wifi_reference_or_unknown_rssi_never_greets_a_nest(self):
        await self.assign()
        self.reference(receiver=self.puck)
        for offset in (0, 1, 3, 4):
            self.observe(offset, receiver=self.puck)
            self.observe(offset)
        await self.drain()
        mqtt.async_publish.assert_not_awaited()
        row = self.model.assignment_view(KEY)["receivers"][0]
        self.assertEqual(row["status"], "needs_calibration")
        self.assertIsNone(row["distance_m"])

    async def test_real_departure_hysteresis_and_cooldown_are_both_required(self):
        await self.assign()
        self.reference()
        for offset in (0, 1, 3):
            self.observe(offset)
        await self.drain()
        for offset in (10, 12, 15):
            self.observe(offset, rssi=-70)  # 3.16m, actual calibrated far evidence.
        for offset in (16, 17, 20):
            self.observe(offset)
        await self.drain()
        mqtt.async_publish.assert_awaited_once()
        for offset in (304, 305, 307):
            self.observe(offset)
        await self.drain()
        self.assertEqual(mqtt.async_publish.await_count, 2)

    async def test_reload_history_and_stale_gap_do_not_create_greetings(self):
        await self.assign()
        self.reference()
        for offset in (0, 1, 3):
            self.observe(offset)
        await self.drain()
        saved = deepcopy(self.model.serialize())
        self.model = greetings.BeaconGreetings(self.manager)
        self.model.load(saved, self.manager.approved, self.wall)
        self.assertEqual(self.model.serialize(), saved)
        mqtt.async_publish.reset_mock()
        self.observe(304, restored=True)
        for offset in (305, 306, 308):
            self.observe(offset)
        await self.drain()
        mqtt.async_publish.assert_not_awaited()  # Persisted inside latch, no departure.
        self.model.proximity.visits.clear()
        self.observe(400)
        self.observe(407)  # A quiet gap resets, rather than completing, approach dwell.
        await self.drain()
        mqtt.async_publish.assert_not_awaited()

    async def test_same_person_beacons_coalesce_and_far_sibling_cannot_rearm(self):
        self.manager.approved[OTHER] = {"kind": "private_ble", "identity": None}
        await self.assign()
        await self.assign(OTHER)
        self.reference()
        self.reference(OTHER)
        for offset in (0, 1, 3, 4):
            self.observe(offset, key=KEY)
            self.observe(offset, key=OTHER)
        await self.drain()
        mqtt.async_publish.assert_awaited_once()
        for offset in (10, 12, 15):
            self.observe(offset, key=KEY)
            self.observe(offset, key=OTHER, rssi=-70)
        visit = self.model.proximity.visits[(PERSON, self.nest.source_id)]
        self.assertTrue(visit["latched"])
        # Full active capacity declines another person; an in-flight/inside
        # visit keeps its exact object and cannot lose its repeat protection.
        with patch.object(greetings, "MAX_VISITS", 1):
            sent, changed = self.model.proximity.advance("person.other", self.nest.source_id,
                near=True, far=False, observed=self.now, now=self.now, wall=self.wall, generation=self.nest._generation)
        self.assertEqual((sent, changed, len(self.model.proximity.visits)), (False, False, 1))
        self.assertIs(self.model.proximity.visits[(PERSON, self.nest.source_id)], visit)

    async def test_factory_ibeacon_estimate_supported_but_capability_and_current_session_required(self):
        self.manager.approved[KEY] = {"kind": "ibeacon", "identity": {"uuid": "public"}}
        await self.assign()
        factory = {"distance_m": 1, "distance_method": "ibeacon_ble_advertised_1m_calibration", "distance_quality": "rough_estimate"}
        self.nest.greeting_supported = False
        for offset in (0, 1, 3):
            self.observe(offset, factory=factory)
        mqtt.async_publish.assert_not_awaited()
        self.nest.greeting_supported = True
        for offset in (4, 5, 7):
            self.observe(offset, factory=factory)
        self.nest._generation = "restarted-before-publish"
        await self.drain()
        mqtt.async_publish.assert_not_awaited()
        self.assertEqual(self.model.proximity.visits[(PERSON, self.nest.source_id)]["delivery"], "expired")

    async def test_person_validation_saved_blank_name_and_local_dayparts(self):
        saved = await self.assign()
        self.assertEqual(saved["greeting_name"], "")
        self.assertEqual(saved["person_name"], "Owner")
        self.people[PERSON].name = "Renamed person"
        self.assertEqual(self.model.assignment_view(KEY)["person_name"], "Renamed person")
        with self.assertRaises(HomeAssistantError):
            await self.model.async_assign(KEY, "person.does_not_exist", greeting_enabled=True)
        with self.assertRaises(HomeAssistantError):
            await self.assign(greeting_name="x" * 41)
        self.assertEqual(self.model.metadata()["persons"], [{"entity_id": PERSON, "name": "Renamed person"}])
        for hour, word in ((6, "morning"), (14, "afternoon"), (20, "evening"), (23, "evening")):
            self.assertEqual(greetings.greeting_text("Name", hour), f"Good {word}, Name.")
        await self.model.async_assign(KEY, None)
        self.assertEqual(self.model.assignment_view(KEY)["status"], "unassigned")

    async def test_disabled_assignment_during_persistence_cannot_send_queued_greeting(self):
        await self.assign()
        self.reference()
        entered, finish = asyncio.Event(), asyncio.Event()

        async def save(_value):
            entered.set()
            await finish.wait()

        self.manager._store.async_save.side_effect = save
        for offset in (0, 1, 3):
            self.observe(offset)
        await entered.wait()
        self.model.assignments[KEY] = {**self.model.assignments[KEY], "greeting_enabled": False}
        finish.set()
        await self.drain()
        mqtt.async_publish.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
