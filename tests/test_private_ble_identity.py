"""Real resolver vectors; synthetic private phone state, no BLE or account I/O."""

from copy import deepcopy
import asyncio
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch


ROOT = Path(__file__).parents[1] / "custom_components/plumage"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


identity = load("_private_phone_model", "private_ble_identity.py")
calibration = load("_private_phone_calibration", "beacon_calibration.py")
observations = load("_private_phone_observations", "beacon_observations.py")

# Published HA2026.12.1 private_ble_device fixtures; never transmitted.
IRK = "00000000000000000000000000000000"
FIRST = "40:01:02:0A:C4:A6"
SECOND = "40:02:03:D2:74:CE"
WRONG = "40:00:00:D2:74:CE"


class PrivatePhoneTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.now, self.wall = 1000.0, 1_800_000_000.0
        self.store = SimpleNamespace(async_load=AsyncMock(return_value=None), async_save=AsyncMock(), async_delay_save=Mock())
        self.patchers = [patch.object(identity, "Store", return_value=self.store),
                         patch.object(identity, "time", SimpleNamespace(monotonic=lambda: self.now, time=lambda: self.wall))]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.model = identity.PrivatePhones(SimpleNamespace())
        self.receiver = SimpleNamespace(source_id="nest:test", source="plumage:test", entry=SimpleNamespace(title="Nest"),
                                        operating=True, _generation="first", state={"boot_id": "boot-one"},
                                        rssi_source="estimate", observation_status="receiving")

    def observe(self, address, kind="random", receiver=None):
        return self.model.observe({"address": address, "address_type": kind}, receiver or self.receiver, self.now, self.wall)

    async def enroll(self):
        pending = self.model.prepare("Test phone", IRK, "owner")
        self.observe(FIRST)
        return await self.model.async_commit(pending["token"], "owner")

    async def test_two_real_rpas_resolve_one_identity_across_receivers_and_reload(self):
        pending = self.model.prepare("Test phone", IRK, "owner")
        self.assertEqual(pending["status"], "waiting_for_match")
        self.observe(WRONG)
        with self.assertRaises(identity.HomeAssistantError):
            await self.model.async_commit(pending["token"], "owner")
        self.observe(FIRST)
        self.assertEqual(self.model.pending_view(pending["token"], "owner")["status"], "matched")
        phone_id, name = await self.model.async_commit(pending["token"], "owner")
        self.assertEqual(name, "Test phone")
        other = SimpleNamespace(**vars(self.receiver))
        other.source_id, other.source = "wifi:test", "wifi:source"
        self.now += 1
        self.assertEqual(self.observe(SECOND, receiver=other), phone_id)
        self.assertIsNone(self.observe(WRONG))
        self.assertIsNone(self.observe(SECOND, kind="public"))
        self.assertEqual(self.model.addresses(phone_id), {(FIRST, "random"), (SECOND, "random")})
        safe = json.dumps(self.model.view(phone_id))
        self.assertNotIn(IRK, safe)
        self.assertNotIn("irk:", safe)
        saved = deepcopy(self.model._data_to_save())
        self.store.async_load.return_value = saved
        restored = identity.PrivatePhones(SimpleNamespace())
        await restored.async_load({f"private_ble:{phone_id}": {"kind": "private_ble"}})
        self.assertEqual(restored.view(phone_id)["status"], "waiting_for_observation")
        self.assertFalse(restored.accepts_info(phone_id, SimpleNamespace(address=SECOND, source=other.source)))
        self.assertEqual(restored.observe({"address": SECOND, "address_type": "random"}, other, self.now, self.wall), phone_id)
        self.assertTrue(restored.accepts_info(phone_id, SimpleNamespace(address=SECOND, source=other.source)))

    async def test_enrollment_is_user_bound_and_requires_current_receiver_session(self):
        pending = self.model.prepare("Phone", IRK, "owner")
        token = pending["token"]
        with self.assertRaises(identity.HomeAssistantError):
            self.model.pending_view(token, "another-user")
        self.observe(FIRST)
        self.receiver._generation = "restarted"
        with self.assertRaises(identity.HomeAssistantError):
            await self.model.async_commit(token, "owner")
        self.now += 1
        self.observe(FIRST)
        self.now += 6
        with self.assertRaises(identity.HomeAssistantError):
            await self.model.async_commit(token, "owner")
        self.now += 600
        with self.assertRaises(identity.HomeAssistantError):
            self.model.pending_view(token, "owner")
        self.assertEqual(self.model._phones, {})

    async def test_private_store_and_ambiguous_supplied_keys_fail_closed(self):
        identity.Store.assert_called_with(unittest.mock.ANY, 1, "plumage.private_ble", private=True)
        first = self.model.prepare("First", IRK, "one")
        self.model.prepare("Second", "1" * 32, "two")
        with patch.object(identity, "resolve_private_address", return_value=True):
            self.assertIsNone(self.observe(FIRST))
        self.assertEqual(self.model.pending_view(first["token"], "one")["status"], "waiting_for_match")
        self.assertEqual(self.model._phones, {})

    async def test_cancel_during_private_save_does_not_commit_an_orphan_key(self):
        pending = self.model.prepare("Phone", IRK, "owner")
        self.observe(FIRST)
        entered, finish = asyncio.Event(), asyncio.Event()

        async def save(_data):
            entered.set()
            await finish.wait()

        self.store.async_save.side_effect = save
        commit = asyncio.create_task(self.model.async_commit(pending["token"], "owner"))
        await entered.wait()
        self.model.cancel(pending["token"], "owner")
        finish.set()
        with self.assertRaises(identity.HomeAssistantError):
            await commit
        self.assertEqual(self.model._phones, {})
        self.assertEqual(self.store.async_save.await_args.args[0], {"phones": {}})

    async def test_calibration_continues_only_for_resolved_rotations_and_profile(self):
        phone_id, _name = await self.enroll()
        key = f"private_ble:{phone_id}"
        model = calibration.Calibrations()
        model.identity_addresses[key] = self.model.addresses(phone_id)
        index = model.start(key, self.receiver, FIRST, "random", 2, self.now, self.wall)
        for offset in range(1, 7):
            self.now = 1000 + offset
            address = FIRST if offset < 3 else SECOND
            self.observe(address)
            model.identity_addresses[key] = self.model.addresses(phone_id)
            model.observe(key, self.receiver, {"address": address, "address_type": "random", "rssi_dbm": -60}, self.now)
        self.assertTrue(model.finish(index, self.receiver, self.wall + 12))
        record = model.records[index]
        self.assertEqual(record["address"], FIRST)
        sample = {"key": key, "source_id": self.receiver.source_id, "address": SECOND, "address_type": "random",
                  "rssi_source": "estimate", "smoothed_rssi": -80, "observed_mono": self.now, "generation": self.receiver._generation}
        result = model.view(key, {(key, SECOND, self.receiver.source_id): sample}, {self.receiver.source_id: self.receiver}, self.now)
        self.assertEqual(result["estimate"]["distance_m"], 20)
        self.assertEqual(result["estimate"]["reference_address"], FIRST)
        self.assertEqual(result["estimate"]["address"], SECOND)
        self.assertIsNone(model.estimate(record, {**sample, "address": WRONG}, self.receiver, self.now, model.identity_addresses[key]))
        self.assertIsNone(model.estimate(record, {**sample, "rssi_source": "another-profile"}, self.receiver, self.now, model.identity_addresses[key]))
        self.assertIsNone(model.estimate(record, {**sample, "observed_mono": None}, self.receiver, self.now, model.identity_addresses[key]))
        before = deepcopy(model.serialize({key: {}}))
        restored = calibration.Calibrations()
        restored.load(before, {key: {}}, self.wall + 20)
        self.assertEqual(restored.serialize({key: {}}), before)

    async def test_historical_measurement_and_quiet_sleep_never_create_fresh_telemetry(self):
        phone_id, _name = await self.enroll()
        key = f"private_ble:{phone_id}"
        model = observations.Observations()
        model.observe(key, self.receiver, {"address": FIRST, "address_type": "random", "rssi_dbm": -60}, self.now, self.now, self.wall)
        self.now += 30
        value = model.view(key, {self.receiver.source_id: self.receiver}, self.now, self.wall + 30)
        self.assertFalse(value["measurement_live"])
        self.assertTrue(value["historical"])
        self.assertIsNone(value["signal_change"]["active"])
        restored = observations.Observations()
        restored.load(model.serialize({key: {}}), {key: {}}, self.wall + 31)
        self.assertFalse(restored.view(key, {self.receiver.source_id: self.receiver}, self.now, self.wall + 31)["measurement_live"])


if __name__ == "__main__":
    unittest.main()
