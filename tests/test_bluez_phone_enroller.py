"""Bounded helper checks with synthetic keys/files, no Bluetooth operations."""

import base64
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bluetooth_data_tools import get_cipher_for_irk, resolve_private_address
from nacl.public import PrivateKey, SealedBox

TOOLS = Path(__file__).parents[1] / "tools/ble_receiver"
sys.path.insert(0, str(TOOLS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


worker = load("bluez_phone_enroller")
supervisor = load("enrollment_supervisor")
lease = load("radio_lease")
ADAPTER = "00:11:22:33:44:55"
PHONE = "66:77:88:99:AA:BB"


class EnrollmentTest(unittest.TestCase):
    def test_completed_cleanup_restores_idle_capability(self):
        model = supervisor.Supervisor.__new__(supervisor.Supervisor)
        published = []
        model.transport = SimpleNamespace(connected=True, loop=lambda: None,
                                          send=lambda suffix, value, **kw: published.append((suffix, value)) or True)
        model.child, model.result = None, None
        model.terminal_until = supervisor.clock() - 1
        model.status, model.error, model.session_id = "error", "cancelled", "a" * 32
        model.command_token, model.boot_id, model.supported = "b" * 32, "c" * 32, True
        model.config = {"receiver_id": "google_wifi_test", "source": ADAPTER}
        model.last_health = 0
        model.step()
        self.assertEqual(model.status, "idle")
        self.assertIsNone(model.error)
        self.assertIsNone(model.session_id)
        self.assertEqual(published[-1][1]["status"], "idle")

    def test_new_bond_only_and_real_resolver_byte_order_and_sealed_result(self):
        private = PrivateKey.generate()
        request = {"schema": 1, "receiver_id": "google_wifi_test", "controller_address": ADAPTER,
                   "boot_id": "1" * 32, "session_id": "2" * 32, "duration_s": 120,
                   "reply_public_key": base64.b64encode(bytes(private.public_key)).decode()}
        worker.validate_request(request)
        with tempfile.TemporaryDirectory() as directory:
            peer = Path(directory) / ADAPTER / PHONE
            peer.mkdir(parents=True)
            started = time.time_ns() - 1_000_000_000
            # Published Linux SMP ah self-test wire-order key, never a device key.
            (peer / "info").write_text("[IdentityResolvingKey]\nKey=9b7d390aa610103405adc857a33402ec\n")
            normalized = worker.read_new_bond(directory, ADAPTER, PHONE, set(), started)
            self.assertTrue(resolve_private_address(get_cipher_for_irk(bytes.fromhex(normalized)), "70:81:94:0D:FB:AA"))
            with self.assertRaises(worker.EnrollmentError):
                worker.read_new_bond(directory, ADAPTER, PHONE, {PHONE}, started)
            result = worker.seal_result(request, normalized, PHONE, "public", 1_800_000_000_000)
            self.assertNotIn(normalized, json.dumps(result))
            clear = json.loads(SealedBox(private).decrypt(base64.b64decode(result["ciphertext"])))
            self.assertEqual(clear["irk"], normalized)
            self.assertEqual(clear["irk_byte_order"], "bluetooth-data-tools")
            self.assertEqual(clear["session_id"], request["session_id"])
            (peer / "info").unlink()
            (peer / "info").symlink_to(Path(directory) / "unrelated")
            with self.assertRaises(worker.EnrollmentError):
                worker.read_new_bond(directory, ADAPTER, PHONE, set(), started)

    def test_commands_reject_retained_queued_wrong_token_and_invalid_key(self):
        key = PrivateKey.generate()
        command = {"schema": 1, "command_token": "a" * 32, "session_id": "b" * 32,
                   "action": "start", "duration_s": 120, "published_at_ms": 1_800_000_000_000,
                   "name": "Phone", "reply_public_key": base64.b64encode(bytes(key.public_key)).decode()}
        payload = json.dumps(command).encode()
        self.assertEqual(supervisor.validate_command(payload, False, "a" * 32, command["published_at_ms"]), command)
        self.assertIsNone(supervisor.validate_command(payload, True, "a" * 32, command["published_at_ms"]))
        self.assertIsNone(supervisor.validate_command(payload, False, "c" * 32, command["published_at_ms"]))
        self.assertIsNone(supervisor.validate_command(payload, False, "a" * 32, command["published_at_ms"] + 15001))
        self.assertIsNone(supervisor.validate_command(payload, False, "a" * 32, command["published_at_ms"] - 2001))
        command["reply_public_key"] = "invalid"
        self.assertIsNone(supervisor.validate_command(json.dumps(command).encode(), False, "a" * 32, command["published_at_ms"]))

    def test_exclusive_lease_blocks_raw_owner_then_releases_without_saved_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            request, radio = str(Path(directory) / "request"), str(Path(directory) / "radio")
            active = lease.ActiveLease("a" * 32, request=request, radio_lock=radio)
            passive = lease.PassiveLease(radio)
            active.acquire(seconds=5)
            self.assertTrue(lease.enrollment_requested(request))
            with self.assertRaises(BlockingIOError):
                passive.acquire()
            active.close()
            self.assertFalse(lease.enrollment_requested(request))
            passive.acquire()
            passive.close()
            self.assertFalse(Path(request).exists())
            original = {"interface": 0, "address": ADAPTER, "powered": True}
            active = lease.ActiveLease("b" * 32, request=request, radio_lock=radio, original=original)
            active.acquire(seconds=5)
            active.close(retain_request=True)
            with patch.object(lease, "process_start", return_value=None), patch.object(lease, "restore_controller") as restore:
                lease.recover_abandoned_power(0, ADAPTER, request)
            restore.assert_called_once_with(original)
            self.assertFalse(Path(request).exists())


if __name__ == "__main__":
    unittest.main()
