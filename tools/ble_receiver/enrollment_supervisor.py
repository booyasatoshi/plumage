#!/usr/bin/env python3
"""MQTT enrollment control and bounded exclusive BlueZ sessions for Gale.

The existing collector owns passive reception. A short lease pauses it without
changing its saved enabled state. BlueZ and D-Bus exist only in that lease, with
a private bus and a private mount namespace for all temporary bond material.
"""

from __future__ import annotations

import argparse
import base64
import collections
import ctypes
import fcntl
import functools
import importlib.util
import json
import logging
import os
from pathlib import Path
import re
import secrets
import select
import signal
import shutil
import subprocess
import sys
import tempfile
import time

from google_wifi_beacons import MqttTransport, load_config
from radio_lease import ActiveLease, clock, controller_info, restore_controller

HERE = Path(__file__).resolve().parent
PREPARED = Path("/etc/google-wifi-enrollment.prepared.json")
TOKEN = re.compile(r"[0-9a-f]{32}\Z")
ERRORS = {
    "invalid_request", "unsupported_hardware", "controller_mismatch", "controller_unavailable",
    "ownership_failed", "bond_store_unavailable", "existing_bond", "invalid_identity_key",
    "paired_without_identity_key", "timeout", "cancelled", "enrollment_failed",
    "transport_unavailable", "namespace_unavailable",
}
STATUSES = {"idle", "advertising", "pairing", "captured", "error"}


def die_with_parent(expected_parent):
    # This function runs in the forked child before exec, without worker threads.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:
        os._exit(125)
    if os.getppid() != expected_parent:
        os._exit(125)


def spawn(argv, **kwargs):
    return subprocess.Popen(argv, preexec_fn=functools.partial(die_with_parent, os.getpid()), **kwargs)


def stop(child):
    if child is None or child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=8)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=3)


def isolate_storage(directory, mounted):
    """All BlueZ keys live in a per-process private mount namespace and tmpfs."""
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                           ctypes.c_ulong, ctypes.c_void_p]
    if libc.unshare(0x00020000) != 0:  # CLONE_NEWNS
        raise RuntimeError("namespace_unavailable")
    if libc.mount(None, b"/", None, 16384 | (1 << 18), None) != 0:  # REC|PRIVATE
        raise RuntimeError("namespace_unavailable")
    private = directory / "bonds"
    private.mkdir(mode=0o700)
    if libc.mount(b"tmpfs", os.fsencode(private), b"tmpfs", 2 | 4 | 8,
                  ctypes.c_char_p(b"mode=0700,size=1m")) != 0:
        raise RuntimeError("namespace_unavailable")
    mounted.append(str(private))
    # OpenWrt and upstream builds may use different configured storage roots.
    # Both aliases refer to this same session-only tree; no original keys read.
    for name in ("/var/lib/bluetooth", "/etc/bluetooth/keys"):
        target = Path(name)
        if target.is_symlink():
            raise RuntimeError("namespace_unavailable")
        target.mkdir(mode=0o700, parents=True, exist_ok=True)
        if libc.mount(os.fsencode(private), os.fsencode(target), None, 4096, None) != 0:
            raise RuntimeError("namespace_unavailable")
        mounted.append(name)


def session_worker(request, probe=False):
    """Runs in its own process; all daemon children die if this process dies."""
    original = controller_info(0)
    if original["address"] != request["controller_address"] or not original["powered"]:
        print(json.dumps({"status": "error", "error": "controller_unavailable"}), flush=True)
        return 1
    lease = ActiveLease(request["session_id"], original=original)
    children = []
    cancelled = False
    directory = None
    mounted = []

    def cancel(_signal, _frame):
        nonlocal cancelled
        cancelled = True

    signal.signal(signal.SIGINT, cancel)
    signal.signal(signal.SIGTERM, cancel)
    try:
        lease.acquire(seconds=145)
        directory = Path(tempfile.mkdtemp(prefix="plumage-enroll-", dir="/var/run"))
        isolate_storage(directory, mounted)
        bus_socket = directory / "bus"
        bus_config = directory / "dbus.conf"
        bus_config.write_text(
            '<busconfig><type>system</type><user>root</user><auth>EXTERNAL</auth>'
            f'<listen>unix:path={bus_socket}</listen>'
            '<policy context="default"><allow own="*"/><allow send_destination="*"/>'
            '<allow receive_sender="*"/></policy></busconfig>'
        )
        environment = dict(os.environ, DBUS_SYSTEM_BUS_ADDRESS=f"unix:path={bus_socket}")
        bus = spawn(["/usr/bin/dbus-daemon", "--nofork", "--nopidfile",
                     "--config-file=" + str(bus_config)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        children.append(bus)
        deadline = clock() + 5
        while not bus_socket.exists() and clock() < deadline and bus.poll() is None and not cancelled:
            time.sleep(0.05)
        if not bus_socket.exists() or cancelled:
            raise RuntimeError("ownership_failed")
        bluez_config = directory / "main.conf"
        bluez_config.write_text("[General]\nName=Plumage iPhone\nControllerMode=le\n"
                                "PairableTimeout=120\nDiscoverableTimeout=120\n"
                                "[Policy]\nAutoEnable=true\n")
        bluez = spawn(["/usr/bin/bluetoothd", "--nodetach", "--configfile=" + str(bluez_config)],
                      env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        children.append(bluez)
        time.sleep(1)
        argv = [sys.executable, str(HERE / "bluez_phone_enroller.py"), "--owned-daemon"]
        if probe:
            argv += ["--probe", "--expected-address", request["controller_address"]]
        worker = spawn(argv, env=environment, stdin=subprocess.PIPE,
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        children.append(worker)
        worker.stdin.write(json.dumps(request).encode() + b"\n")
        worker.stdin.close()
        deadline = clock() + (15 if probe else request["duration_s"] + 15)
        buffer = b""
        while worker.poll() is None and clock() < deadline and not cancelled:
            if select.select([worker.stdout], [], [], 0.1)[0]:
                part = os.read(worker.stdout.fileno(), 4096)
                buffer += part
                if len(buffer) > 16384:
                    raise RuntimeError("enrollment_failed")
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    value = json.loads(line)
                    print(json.dumps(value, separators=(",", ":")), flush=True)
        if worker.poll() is None:
            stop(worker)
            raise RuntimeError("cancelled" if cancelled else "timeout")
        # Drain the bounded pipe after normal exit, including a quick probe.
        tail = worker.stdout.read(16385)
        if len(buffer) + len(tail) > 16384:
            raise RuntimeError("enrollment_failed")
        for line in (buffer + tail).splitlines():
            print(json.dumps(json.loads(line), separators=(",", ":")), flush=True)
        if worker.returncode:
            return 1
    except Exception as error:
        code = str(error) if isinstance(error, RuntimeError) and str(error) in ERRORS else "ownership_failed"
        print(json.dumps({"status": "error", "error": code}), flush=True)
        return 1
    finally:
        for child in reversed(children):
            stop(child)
        if directory:
            libc = ctypes.CDLL(None, use_errno=True)
            # Namespace-local detach after children have closed all key files.
            for target in reversed(mounted):
                libc.umount2(os.fsencode(target), 2)
            shutil.rmtree(directory, ignore_errors=True)
        # BlueZ's graceful shutdown powers down the controller. Restore the
        # exact previously verified state before releasing the raw-radio lease.
        restored = True
        try:
            restore_controller(original)
        except OSError:
            restored = False
            print(json.dumps({"status": "error", "error": "ownership_failed"}), flush=True)
        lease.close(retain_request=not restored)
        if not restored:
            raise RuntimeError("ownership_failed")
    return 0


def validate_command(payload, retained, token, now_ms):
    if retained or not isinstance(payload, bytes) or len(payload) > 2048:
        return None
    try:
        value = json.loads(payload)
        if (not isinstance(value, dict) or set(value) - {
                "schema", "command_token", "session_id", "action", "duration_s",
                "reply_public_key", "name", "published_at_ms"}
                or type(value.get("schema")) is not int or value["schema"] != 1
                or token is None or value.get("command_token") != token
                or not isinstance(value.get("session_id"), str) or not TOKEN.fullmatch(value["session_id"])
                or type(value.get("published_at_ms")) is not int
                or not -2000 <= now_ms - value["published_at_ms"] <= 15000
                or value.get("action") not in {"start", "cancel"}):
            return None
        if value["action"] == "start":
            if (type(value.get("duration_s")) is not int or value["duration_s"] != 120
                    or not isinstance(value.get("reply_public_key"), str)
                    or len(base64.b64decode(value["reply_public_key"], validate=True)) != 32
                    or not isinstance(value.get("name"), str) or not 1 <= len(value["name"]) <= 120):
                return None
        return value
    except (ValueError, TypeError):
        return None


class Transport(MqttTransport):
    def _new_client(self):
        import paho.mqtt.client as mqtt
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                           client_id="ble-enrollment-" + self.config["receiver_id"], reconnect_on_failure=False)

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if getattr(reason_code, "is_failure", reason_code != 0):
            self.fail()
            return
        self.connected, self.connect_deadline, self.backoff = True, None, 1.0
        self.pending, self.online_pending = None, False
        client.subscribe(self.config["command_topic"], qos=0)
        self.session_callback()

    def _on_message(self, client, userdata, message):
        if message.topic == self.config["command_topic"]:
            self.command_callback(message.payload, message.retain)


class Supervisor:
    def __init__(self, config):
        self.config, self.boot_id = config, secrets.token_hex(16)
        self.command_token = None
        self.child, self.buffer, self.session_id = None, b"", None
        self.deadline = self.last_health = 0
        self.status, self.error = "idle", None
        self.seen = collections.deque(maxlen=64)
        self.result = None
        self.terminal_until = 0
        transport = dict(config, command_topic=config["topic"] + "/set/enrollment",
                         topic=config["topic"] + "/enrollment")
        self.transport = Transport(transport, self.command, self.session)
        try:
            receipt = json.loads(PREPARED.read_text())
            self.supported = (receipt.get("schema") == 1 and receipt.get("supported") is True
                              and receipt.get("controller_address") == config["source"])
        except (OSError, ValueError):
            self.supported = False

    def session(self):
        self.cancel("transport_unavailable")
        self.result = None
        self.command_token = secrets.token_hex(16)
        self.last_health = 0

    def cancel(self, reason="cancelled"):
        if self.child:
            stop(self.child)
            self.child = None
            self.status, self.error = "error", reason
            self.terminal_until = clock() + 3
            self.last_health = 0

    def command(self, payload, retained=False):
        command = validate_command(payload, retained, self.command_token, int(time.time() * 1000))
        if not command or not self.supported or not self.transport.connected:
            return False
        if command["action"] == "cancel":
            if command["session_id"] == self.session_id:
                self.cancel()
            return True
        if self.child or command["session_id"] in self.seen:
            return False
        self.session_id = command["session_id"]
        self.seen.append(self.session_id)
        request = {"schema": 1, "receiver_id": self.config["receiver_id"],
                   "controller_address": self.config["source"], "boot_id": self.boot_id,
                   "session_id": self.session_id, "reply_public_key": command["reply_public_key"], "duration_s": 120}
        self.child = spawn([sys.executable, str(Path(__file__).resolve()), "--session-worker"],
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.child.stdin.write(json.dumps(request).encode() + b"\n")
        self.child.stdin.close()
        self.buffer, self.result = b"", None
        self.deadline = clock() + 145
        self.status, self.error, self.last_health = "idle", None, 0
        return True

    def step(self):
        self.transport.loop()
        if not self.transport.connected:
            self.command_token = None
            self.cancel("transport_unavailable")
            self.result = None
            return
        if self.child:
            if select.select([self.child.stdout], [], [], 0)[0]:
                self.buffer += os.read(self.child.stdout.fileno(), 4096)
                if len(self.buffer) > 16384:
                    self.cancel("enrollment_failed")
                while b"\n" in self.buffer:
                    line, self.buffer = self.buffer.split(b"\n", 1)
                    try:
                        event = json.loads(line)
                        if event.get("status") not in STATUSES:
                            raise ValueError
                        self.status = event["status"]
                        self.error = event.get("error") if event.get("error") in ERRORS else None
                        if self.status == "captured":
                            result = event.get("result", {})
                            if (set(result) != {"schema", "receiver_id", "boot_id", "session_id", "ciphertext"}
                                    or result["session_id"] != self.session_id
                                    or not isinstance(result["ciphertext"], str) or len(result["ciphertext"]) > 4096):
                                raise ValueError
                            self.result = result
                        self.last_health = 0
                    except (ValueError, TypeError):
                        self.cancel("enrollment_failed")
                        break
            if self.child and self.child.poll() is not None:
                if self.status not in {"captured", "error"}:
                    self.status, self.error = "error", "enrollment_failed"
                self.child = None
                self.last_health = 0
                self.terminal_until = clock() + 3
            if self.child and clock() >= self.deadline:
                self.cancel("timeout")
        if not self.child and self.terminal_until and clock() >= self.terminal_until:
            self.status, self.error, self.session_id = "idle", None, None
            self.terminal_until, self.last_health = 0, 0
        if self.result and self.transport.send("result", self.result, retain=False):
            self.result = None
        if clock() - self.last_health >= 15:
            value = {"schema": 1, "receiver_id": self.config["receiver_id"],
                     "controller_address": self.config["source"], "boot_id": self.boot_id,
                     "published_at_ms": int(time.time() * 1000), "supported": self.supported,
                     "command_token": self.command_token, "status": self.status, "error": self.error}
            if self.session_id:
                value["session_id"] = self.session_id
            if self.transport.send("state", value, retain=False):
                self.last_health = clock()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="/etc/google-wifi-beacons.json")
    parser.add_argument("--session-worker", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    if args.session_worker:
        raw = sys.stdin.buffer.readline(4097)
        if len(raw) > 4096:
            return 1
        return session_worker(json.loads(raw))
    config = load_config(args.config)
    if args.preflight:
        request = {"schema": 1, "receiver_id": config["receiver_id"],
                   "controller_address": config["source"], "boot_id": secrets.token_hex(16),
                   "session_id": secrets.token_hex(16), "duration_s": 1, "reply_public_key": ""}
        return session_worker(request, probe=True)
    lock = open("/var/lock/google-wifi-enrollment-supervisor.lock", "a", encoding="utf-8")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    supervisor = Supervisor(config)
    stopping = False

    def stop_signal(_signal, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop_signal)
    signal.signal(signal.SIGINT, stop_signal)
    try:
        while not stopping:
            supervisor.step()
            time.sleep(0.05)
    finally:
        supervisor.cancel()
        supervisor.transport.close()
        lock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
