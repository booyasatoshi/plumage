"""Known-distance calibration safeguards, entirely synthetic and in memory."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location("calibration_contract", Path(__file__).parents[1] / "custom_components/plumage/beacon_calibration.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

KEY = "observed:random:C0:00:00:00:00:01"
ADDRESS = "C0:00:00:00:00:01"


class CalibrationTest(unittest.TestCase):
    def setUp(self):
        self.model = module.Calibrations()
        self.receiver = SimpleNamespace(source_id="nestlocal:test", rssi_source="da14580_sdk5_estimate",
                                        _generation="session-one", state={"boot_id": "boot-one"}, operating=True,
                                        entry=SimpleNamespace(title="Dining"))
        self.wall = 1_800_000_000.0

    def start(self, reference=1):
        return self.model.start(KEY, self.receiver, ADDRESS, "random", reference, 100, self.wall)

    def observe(self, when, rssi=-60, address=ADDRESS, kind="random"):
        self.model.observe(KEY, self.receiver, {"address": address, "address_type": kind, "rssi_dbm": rssi}, when)

    def complete(self, reference=1):
        index = self.start(reference)
        for when in range(101, 107):
            self.observe(when)
        self.assertTrue(self.model.finish(index, self.receiver, self.wall + 12))
        return self.model.records[index]

    def sample(self, rssi=-60, **changes):
        return {"address": ADDRESS, "address_type": "random", "source_id": self.receiver.source_id,
                "rssi_source": self.receiver.rssi_source, "smoothed_rssi": rssi,
                "observed_mono": 113, "generation": self.receiver._generation, **changes}

    def test_known_reference_and_away_distance_use_explicit_n_two(self):
        record = self.complete(reference=2)
        self.assertEqual(record["sample_count"], 6)
        self.assertEqual(record["mad_db"], 0)
        self.assertEqual(self.model.estimate(record, self.sample(), self.receiver, 113)["distance_m"], 2)
        result = self.model.estimate(record, self.sample(-80), self.receiver, 113)
        self.assertEqual(result["distance_m"], 20)
        self.assertEqual(result["path_loss_exponent"], 2)
        self.assertEqual(result["quality"], "rough_estimate")

    def test_capture_rejects_history_duplicates_and_unstable_signal(self):
        index = self.start()
        self.observe(99)
        self.observe(100)
        self.observe(101)
        self.observe(101)
        self.assertEqual(len(self.model.captures[index]["_samples"]), 1)
        self.assertFalse(self.model.finish(index, self.receiver, self.wall + 12))
        self.assertEqual(self.model.captures[index]["error"], "insufficient_fresh_samples")
        index = self.start()
        for when, rssi in enumerate((-95, -85, -75, -65, -55, -45), 101):
            self.observe(when, rssi)
        self.assertFalse(self.model.finish(index, self.receiver, self.wall + 12))
        self.assertEqual(self.model.captures[index]["error"], "signal_too_variable")

    def test_capture_session_profile_and_rotation_are_never_mixed(self):
        index = self.start()
        self.observe(101, address="C0:00:00:00:00:02")
        self.observe(102, kind="public")
        self.assertEqual(self.model.captures[index]["_samples"], [])
        self.receiver._generation = "session-two"
        self.observe(103)
        self.assertEqual(self.model.captures[index]["error"], "receiver_session_changed")
        index = self.start()
        self.receiver.rssi_source = "native_hci_dbm"
        self.observe(104)
        self.assertEqual(self.model.captures[index]["error"], "rssi_profile_changed")
        self.assertEqual(self.model.records, {})

    def test_saved_reference_requires_new_exact_profile_observation_after_restart(self):
        record = self.complete()
        rows = self.model.serialize({KEY: {}})
        self.assertNotIn("_samples", rows[0])
        restored = module.Calibrations()
        restored.load(rows, {KEY: {}}, self.wall + 20)
        historical = self.sample(observed_mono=None)
        receivers = {self.receiver.source_id: self.receiver}
        value = restored.view(KEY, {(KEY, ADDRESS, self.receiver.source_id): historical}, receivers, 120)
        self.assertIsNone(value["estimate"])
        self.assertTrue(value["records"][0]["restored"])
        self.assertEqual(value["status"], "waiting_for_observation")
        self.assertIsNone(self.model.estimate(record, self.sample(generation="old"), self.receiver, 113))
        self.assertIsNone(self.model.estimate(record, self.sample(rssi_source="different"), self.receiver, 113))
        self.assertIsNone(self.model.estimate(record, self.sample(address="C0:00:00:00:00:02"), self.receiver, 113))
        self.assertIsNone(self.model.estimate(record, self.sample(address_type="public"), self.receiver, 113))
        self.assertIsNone(self.model.estimate(record, self.sample(), self.receiver, 129))
        self.assertEqual(restored.estimate(next(iter(restored.records.values())), self.sample(), self.receiver, 113)["distance_m"], 1)

    def test_cancel_clear_and_model_bounds_are_explicit(self):
        with self.assertRaises(ValueError):
            self.start(0)
        index = self.start()
        self.model.cancel(KEY, self.receiver.source_id, ADDRESS, "random")
        self.assertFalse(self.model.finish(index, self.receiver, self.wall + 12))
        record = self.complete()
        self.assertIsNone(self.model.estimate(record, self.sample(-120), self.receiver, 113))
        self.model.clear(KEY)
        self.assertEqual(self.model.records, {})


if __name__ == "__main__":
    unittest.main()
