#!/usr/bin/env python3
"""Passive legacy BLE receiver for a prepared OpenWrt HCI controller.

Identity, approval and presence belong to the receiving Home Assistant backend.
This process never connects to advertising devices or resets the controller.
"""
from __future__ import annotations

import argparse
import collections
import fcntl
import json
import logging
import math
import os
import re
import secrets
import select
import signal
import socket
import struct
import sys
import tempfile
import time
from pathlib import Path

from radio_lease import PassiveLease, enrollment_requested, recover_abandoned_power

LOG = logging.getLogger("google-wifi-beacons")
MAX_RECORDS = 128
MAX_AGE = 5.0
REPORT_INTERVAL = 1.0
HEALTH_INTERVAL = 10.0
WRITE_DEADLINE = 2.0
RADIO_STABLE_AFTER = 5.0
PROFILE = "native_hci_dbm"
ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")
IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")


def elapsed():
    """Include suspend in ages on Linux, as required by the receiver contract."""
    return time.clock_gettime(getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC))


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def load_config(path):
    with open(path, encoding="utf-8") as stream:
        config = json.load(stream)
    if not isinstance(config, dict):
        raise ValueError("configuration must be an object")
    allowed = {"broker_host", "broker_port", "username", "password", "receiver_id", "source",
               "topic", "interface", "enabled_state", "lock_path"}
    if set(config) - allowed:
        raise ValueError("unknown configuration field")
    receiver_id = config.get("receiver_id")
    if not isinstance(receiver_id, str) or not IDENTIFIER.fullmatch(receiver_id):
        raise ValueError("invalid receiver_id")
    if not isinstance(config.get("source"), str) or not ADDRESS.fullmatch(config["source"]):
        raise ValueError("source must be the uppercase HCI controller address")
    host = config.get("broker_host")
    if not isinstance(host, str) or not host or len(host) > 253 or any(c.isspace() for c in host):
        raise ValueError("invalid broker_host")
    config.setdefault("broker_port", 1883)
    if not integer(config["broker_port"], 1, 65535):
        raise ValueError("invalid broker_port")
    if not all(isinstance(config.get(key, ""), str) for key in ("username", "password")):
        raise ValueError("invalid broker credentials")
    config.setdefault("topic", f"ble_receivers/{receiver_id}")
    if config["topic"] != f"ble_receivers/{receiver_id}":
        raise ValueError("topic must be ble_receivers/<receiver_id>")
    config.setdefault("interface", 0)
    if not integer(config["interface"], 0, 255):
        raise ValueError("invalid interface index")
    config.setdefault("enabled_state", "/etc/google-wifi-beacons.enabled.json")
    config.setdefault("lock_path", "/var/lock/google-wifi-beacons.lock")
    for key in ("enabled_state", "lock_path"):
        if not isinstance(config[key], str) or not config[key].startswith("/"):
            raise ValueError(f"{key} must be an absolute path")
    return config


def save_enabled(path, value):
    """Atomic 0600 state; discovery, observations and credentials are never saved here."""
    parent = str(Path(path).parent)
    fd, temporary = tempfile.mkstemp(prefix=".beacons-", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"enabled": value}, stream, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def read_enabled(path):
    try:
        with open(path, encoding="utf-8") as stream:
            value = json.load(stream)
        return isinstance(value, dict) and value.get("enabled") is True
    except FileNotFoundError:
        return False


def parse_reports(packet):
    """Decode a complete HCI LE legacy advertising event; reject malformed events.

    The HCI packet-type byte is included. RSSI 127 means unavailable, not +127dBm.
    Scan responses are excluded: this collector requests passive advertising only.
    """
    if len(packet) < 5 or packet[0] != 4 or packet[1] != 0x3E:
        return []
    if packet[2] != len(packet) - 3 or packet[3] != 2:
        return []
    count, offset, reports = packet[4], 5, []
    if count == 0:
        return []
    for _ in range(count):
        if offset + 9 > len(packet):
            return []
        event_type, address_type = packet[offset:offset + 2]
        address = ":".join(f"{byte:02X}" for byte in reversed(packet[offset + 2:offset + 8]))
        size = packet[offset + 8]
        offset += 9
        if size > 31 or offset + size + 1 > len(packet):
            return []
        data = packet[offset:offset + size]
        strength = struct.unpack("b", packet[offset + size:offset + size + 1])[0]
        offset += size + 1
        if event_type not in (0, 1, 2, 3) or address_type not in (0, 1) or not -127 <= strength <= 20:
            continue
        reports.append({"address": address, "address_type": "random" if address_type else "public",
                        "data_hex": data.hex(), "rssi_raw": strength, "rssi_dbm": strength})
    return reports if offset == len(packet) else []


class Records:
    def __init__(self):
        self.values = collections.OrderedDict()
        self.dropped = 0

    def clear(self):
        self.values.clear()

    def add(self, report, now):
        key = report["address"], report["address_type"], report["data_hex"]
        previous = self.values.pop(key, None)
        if len(self.values) >= MAX_RECORDS:
            self.values.popitem(last=False)
            self.dropped += 1
        self.values[key] = dict(report, _seen=now, samples=min(65535, (previous or {}).get("samples", 0) + 1))

    def drain(self, now):
        result = []
        for record in self.values.values():
            age = max(0.0, now - record["_seen"])
            if age > MAX_AGE:
                self.dropped += 1
                continue
            result.append({key: value for key, value in record.items() if key != "_seen"}
                          | {"age_ms": min(5000, int(age * 1000))})
        self.clear()
        return result


class RadioError(RuntimeError):
    pass


def radio_error_summary(error):
    """Log radio diagnostics without arbitrary exception values or credentials."""
    if isinstance(error, RadioError):
        detail = str(error)
        known = {
            "another Bluetooth scanner or manager is running",
            "controller identity or readiness changed",
            "controller reported a hardware error",
            "controller socket closed",
            "a competing Bluetooth manager appeared",
            "radio input exceeded bounded read budget",
        }
        if detail in known or re.fullmatch(
            r"controller command 0x[0-9a-f]{4} (?:failed with status 0x[0-9a-f]{2}|acknowledgement timed out)", detail
        ):
            return f"RadioError: {detail}"
        return "RadioError: unspecified radio failure"
    number = getattr(error, "errno", None)
    return f"{type(error).__name__} errno={number}" if integer(number, 1, 4095) else type(error).__name__


class HciScanner:
    """A raw-HCI scan owner; hciattach continues owning the UART and initialization."""
    def __init__(self, index, source):
        self.index, self.source = index, source
        self.sock = None
        self.scanning = False
        self.pending = []
        self.last_check = 0.0
        self.last_probe = 0.0
        self.dropped = 0
        self.lease = PassiveLease()

    @staticmethod
    def competing_process():
        # Monitors (btmon) and hciattach are safe. Discovery/manager processes are not.
        for item in Path("/proc").iterdir():
            if not item.name.isdigit():
                continue
            try:
                name = (item / "comm").read_text().strip()
            except (FileNotFoundError, PermissionError, ProcessLookupError):
                continue
            if name in {"bluetoothd", "btmgmt", "hcitool", "btproxy"}:
                return True
        return False

    def _device_info(self):
        info = bytearray(92)  # Linux struct hci_dev_info
        struct.pack_into("H", info, 0, self.index)
        fcntl.ioctl(self.sock.fileno(), 0x800448D3, info, True)  # HCIGETDEVINFO
        address = ":".join(f"{byte:02X}" for byte in reversed(info[10:16]))
        flags = struct.unpack_from("I", info, 16)[0]
        if address != self.source or not flags & 1 or not flags & 4:
            raise RadioError("controller identity or readiness changed")

    def open(self):
        try:
            self.lease.acquire()
            if enrollment_requested() or self.competing_process():
                raise RadioError("another Bluetooth scanner or manager is running")
            recover_abandoned_power(self.index, self.source)
            self.sock = socket.socket(getattr(socket, "AF_BLUETOOTH", 31), socket.SOCK_RAW, 1)
            self.sock.bind((self.index,))
            # Only HCI events: command-complete/status, hardware error, LE meta.
            event_mask = (1 << 0x0E) | (1 << 0x0F) | (1 << 0x10) | (1 << 0x3E)
            # Linux struct hci_filter has two tail-padding bytes (sizeof == 16).
            self.sock.setsockopt(0, 2, struct.pack("<IIIH2x", 1 << 4, event_mask & 0xFFFFFFFF,
                                                event_mask >> 32, 0))
            self._device_info()
            # No initial disable/reset: parameters fail if another owner is scanning.
            self._command(0x200B, struct.pack("<BHHBB", 0, 0x0060, 0x0030, 0, 0))
            self.scanning = True  # own scan parameters; cleanup also covers an uncertain enable ACK
            self._command(0x200C, b"\x01\x00")  # scan enabled; duplicate filter disabled
            self.last_check = self.last_probe = elapsed()
        except Exception:
            self.close()
            raise

    def _packet(self, packet):
        if len(packet) >= 3 and packet[0] == 4 and packet[1] == 0x10:
            raise RadioError("controller reported a hardware error")
        received = elapsed()
        self.pending.extend(dict(report, _received_at=received) for report in parse_reports(packet))
        # Bounded even while waiting for a command acknowledgement.
        if len(self.pending) > 512:
            self.dropped += len(self.pending) - 512
            del self.pending[:-512]

    def _command(self, opcode, payload):
        self.sock.sendall(struct.pack("<BHB", 1, opcode, len(payload)) + payload)
        deadline = elapsed() + 2
        while elapsed() < deadline:
            if not select.select([self.sock], [], [], max(0, deadline - elapsed()))[0]:
                break
            packet = self.sock.recv(260)
            if not packet:
                raise RadioError("controller socket closed")
            if len(packet) >= 7 and packet[:2] == b"\x04\x0e" and struct.unpack_from("<H", packet, 4)[0] == opcode:
                if packet[6]:
                    raise RadioError(f"controller command 0x{opcode:04x} failed with status 0x{packet[6]:02x}")
                return
            if len(packet) >= 7 and packet[:2] == b"\x04\x0f" and struct.unpack_from("<H", packet, 5)[0] == opcode:
                if packet[3]:
                    raise RadioError(f"controller command 0x{opcode:04x} failed with status 0x{packet[3]:02x}")
            self._packet(packet)
        raise RadioError(f"controller command 0x{opcode:04x} acknowledgement timed out")

    def read(self, now):
        if now - self.last_check >= 5:
            self._device_info()
            if self.competing_process():
                raise RadioError("a competing Bluetooth manager appeared")
            self.last_check = now
        if now - self.last_probe >= 15:
            self._command(0x1001, b"")  # read local version: bounded liveness probe, no reset
            self.last_probe = elapsed()
        for _ in range(64):  # bound radio work per event-loop iteration
            if not select.select([self.sock], [], [], 0)[0]:
                break
            packet = self.sock.recv(260)
            if not packet:
                raise RadioError("controller socket closed")
            self._packet(packet)
        else:
            # Check overflow only after actually consuming the complete budget.
            # A packet arriving after an early empty-queue break belongs to the
            # next read; it is not evidence that this read exhausted its budget.
            if select.select([self.sock], [], [], 0)[0]:
                raise RadioError("radio input exceeded bounded read budget")
        result, self.pending = self.pending, []
        return result

    def close(self):
        if self.sock is None:
            self.lease.close()
            return
        if self.scanning:
            try:
                self._command(0x200C, b"\x00\x00")
            except (OSError, RadioError):
                pass
        self.scanning = False
        self.sock.close()
        self.sock = None
        self.pending.clear()
        self.lease.close()


class MqttTransport:
    """Single-loop MQTT with one pending publication and a bounded write deadline.

    Every reconnect creates a new client, so Paho cannot retain offline packets.
    No advertising record is ever published while disconnected or connecting.
    """
    def __init__(self, config, command_callback, session_callback, client_factory=None, clock=elapsed):
        self.config, self.command_callback, self.session_callback = config, command_callback, session_callback
        self.factory, self.clock = client_factory, clock
        self.client = None
        self.connected = False
        self.pending = None
        self.next_connect = 0.0
        self.backoff = 1.0
        self.connect_deadline = None
        self.online_pending = False

    def _new_client(self):
        if self.factory:
            return self.factory()
        import paho.mqtt.client as mqtt
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                           client_id=f"ble-{self.config['receiver_id']}", reconnect_on_failure=False)

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if getattr(reason_code, "is_failure", reason_code != 0):
            self.fail()
            return
        self.connected = True
        self.connect_deadline = None
        self.backoff = 1.0
        self.pending = None
        self.online_pending = True
        client.subscribe(f"{self.config['topic']}/set/beacons", qos=0)
        self.session_callback()

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties=None):
        self.connected = False
        self.client = None
        self.pending = None
        self.connect_deadline = None
        self.online_pending = False
        self.next_connect = self.clock() + self.backoff
        self.backoff = min(30.0, self.backoff * 2)

    def _on_message(self, client, userdata, message):
        if message.topic == f"{self.config['topic']}/set/beacons":
            self.command_callback(message.payload, message.retain)

    def fail(self):
        self.connected = False
        if self.client:
            # Closing the public socket also bounds a stalled TCP write. LWT covers loss.
            connection = self.client.socket()
            if connection:
                try:
                    connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                connection.close()
            try:
                self.client.disconnect()
            except OSError:
                pass
        self.client = None
        self.pending = None
        self.connect_deadline = None
        self.next_connect = self.clock() + self.backoff
        self.backoff = min(30.0, self.backoff * 2)

    def writable(self):
        if not self.connected:
            return False
        if self.pending:
            info, sent = self.pending
            try:
                complete = info.is_published()
            except (ValueError, RuntimeError):
                complete = False
            if complete:
                self.pending = None
            elif self.clock() - sent >= WRITE_DEADLINE:
                self.fail()
                return False
            else:
                return False
        return True

    def send(self, suffix, value, retain=False):
        if not self.writable():
            return False
        payload = value if isinstance(value, str) else json.dumps(value, separators=(",", ":"))
        try:
            info = self.client.publish(f"{self.config['topic']}/{suffix}", payload, qos=0, retain=retain)
            if info.rc != 0:
                self.fail()
                return False
            self.pending = info, self.clock()
            return True
        except (OSError, RuntimeError):
            self.fail()
            return False

    def loop(self):
        now = self.clock()
        if self.client is None and now >= self.next_connect:
            try:
                self.client = self._new_client()
                self.client.on_connect, self.client.on_disconnect, self.client.on_message = (
                    self._on_connect, self._on_disconnect, self._on_message)
                self.client.will_set(f"{self.config['topic']}/availability", "offline", qos=0, retain=True)
                if self.config.get("username"):
                    self.client.username_pw_set(self.config["username"], self.config.get("password", ""))
                self.client.connect_timeout = 3.0
                self.client.connect(self.config["broker_host"], self.config["broker_port"], keepalive=20)
                self.connect_deadline = self.clock() + 5
            except (OSError, ValueError):
                LOG.warning("MQTT connection failed; retrying with bounded backoff")
                self.fail()
        if self.client:
            try:
                result = self.client.loop(timeout=0.05)
                if result != 0:
                    self.fail()
            except OSError:
                self.fail()
        if self.connect_deadline is not None and self.clock() >= self.connect_deadline:
            self.fail()
        if self.online_pending and self.send("availability", "online", retain=True):
            self.online_pending = False
        self.writable()  # enforce deadline even when no new publications are requested

    def close(self):
        deadline = self.clock() + 1
        while self.connected and not self.writable() and self.clock() < deadline:
            self.loop()
        if self.send("availability", "offline", retain=True):
            while self.connected and not self.writable() and self.clock() < deadline:
                self.loop()
        client = self.client
        if client:
            client.disconnect()
            try:
                client.loop(timeout=0.05)
            except OSError:
                pass
        self.fail()


class Collector:
    def __init__(self, config, scanner_factory=HciScanner, transport_factory=MqttTransport,
                 clock=elapsed, wall_clock=time.time, persist=save_enabled):
        self.config, self.clock, self.wall_clock, self.persist = config, clock, wall_clock, persist
        self.scanner_factory = scanner_factory
        self.records = Records()
        self.scanner = None
        self.enabled = read_enabled(config["enabled_state"])
        self.discovery_deadline = 0.0
        self.command_token = None
        self.boot_id = secrets.token_hex(16)
        self.sequence = 0
        self.status, self.reason = "disabled", None
        self.state_dirty = True
        self.last_health = float("-inf")
        self.last_batch = self.clock()
        self.last_step = self.last_batch
        self.radio_dropped = 0
        self.next_radio = 0.0
        self.radio_backoff = 1.0
        self.radio_opened_at = None
        self.transport = transport_factory(config, self.command, self.session)

    def session(self):
        self.command_token = secrets.token_hex(16)
        self.discovery_deadline = 0.0
        self.records.clear()
        self.state_dirty = True
        self.last_batch = self.clock()

    def command(self, payload, retained=False):
        if retained or not self.transport.connected or not isinstance(payload, bytes) or len(payload) > 256:
            return False
        try:
            command = json.loads(payload)
        except (ValueError, UnicodeError):
            return False
        if (not isinstance(command, dict) or set(command) - {"command_token", "enabled", "discovery_seconds"}
                or command.get("command_token") != self.command_token or self.command_token is None
                or ("enabled" not in command and "discovery_seconds" not in command)
                or "enabled" in command and type(command["enabled"]) is not bool
                or "discovery_seconds" in command and not integer(command["discovery_seconds"], 0, 120)):
            return False
        if "enabled" in command and self.enabled != command["enabled"]:
            try:
                self.persist(self.config["enabled_state"], command["enabled"])
            except OSError:
                LOG.error("Could not persist receiver enabled setting")
                return False
            self.enabled = command["enabled"]
        if "discovery_seconds" in command:
            seconds = command["discovery_seconds"]
            self.discovery_deadline = self.clock() + seconds if seconds else 0.0
        self.state_dirty = True
        return True

    def _status(self, status, reason=None):
        if (status, reason) != (self.status, self.reason):
            self.status, self.reason = status, reason
            self.state_dirty = True

    def _stop_radio(self):
        if self.scanner:
            self.scanner.close()
            self.scanner = None
        self.records.clear()
        self.radio_opened_at = None

    def _radio_failed(self, stage, error):
        self._status("unavailable", "radio_error")
        delay = self.radio_backoff
        self.next_radio = self.clock() + delay
        self.radio_backoff = min(30.0, delay * 2)
        LOG.warning("BLE radio %s failed (%s); retry in %.0fs", stage, radio_error_summary(error), delay)

    def state(self, now):
        return {"schema": 1, "boot_id": self.boot_id, "published_at_ms": int(self.wall_clock() * 1000),
                "command_token": self.command_token, "supported": True,
                "prepared": self.status != "unavailable", "enabled": self.enabled,
                "status": self.status, "reason": self.reason,
                "discovery_remaining_s": min(120, max(0, math.ceil(self.discovery_deadline - now))),
                "rssi_source": PROFILE, "report_interval_ms": 1000,
                "dropped_observations": self.records.dropped}

    def step(self):
        self.transport.loop()
        now = self.clock()
        if self.scanner and now - self.last_step > MAX_AGE:
            # Raw HCI packets carry no receipt timestamp. Destroy the socket after a
            # suspend/stall rather than making its old receive queue fresh on resume.
            self.records.dropped += len(self.records.values)
            self._stop_radio()
            self._status("starting")
            LOG.warning("Discarded radio backlog after an event-loop stall")
        self.last_step = now
        if not self.transport.connected:
            self.command_token = None
            self.discovery_deadline = 0.0
            self._stop_radio()
            self._status("unavailable")
            return
        desired = self.enabled or now < self.discovery_deadline
        if enrollment_requested():
            self._stop_radio()
            self._status("paused", "enrollment")
        elif not desired:
            self._stop_radio()
            self._status("disabled")
        elif self.scanner is None and now >= self.next_radio:
            self._status("starting")
            try:
                scanner = self.scanner_factory(self.config["interface"], self.config["source"])
                scanner.open()
                self.scanner = scanner
                self.radio_dropped = 0
                self.radio_opened_at = self.clock()
                self._status("scanning")
            except (OSError, RadioError) as error:
                self._radio_failed("open", error)
        elif self.scanner is None:
            # An explicit stop/start or discovery request cannot make a pending
            # radio-error retry look prepared before the next attempt succeeds.
            self._status("unavailable", "radio_error")
        if self.scanner:
            try:
                for report in self.scanner.read(now):
                    received = report.pop("_received_at", self.clock())
                    self.records.add(report, received)
                dropped = getattr(self.scanner, "dropped", 0)
                self.records.dropped += max(0, dropped - self.radio_dropped)
                self.radio_dropped = dropped
                if self.clock() - self.radio_opened_at >= RADIO_STABLE_AFTER:
                    self.radio_backoff = 1.0
            except (OSError, RadioError) as error:
                self._stop_radio()
                self._radio_failed("read", error)
        now = self.clock()
        if self.state_dirty or now - self.last_health >= HEALTH_INTERVAL:
            if self.transport.send("beacons/state", self.state(now), retain=True):
                self.last_health, self.state_dirty = now, False
        if now - self.last_batch >= REPORT_INTERVAL:
            observations = self.records.drain(now)
            self.last_batch = now
            if self.scanner and observations and not self.state_dirty:
                batch = {"schema": 1, "boot_id": self.boot_id, "sequence": self.sequence,
                         "published_at_ms": int(self.wall_clock() * 1000), "observations": observations}
                # Drained even if the transport is busy: never queue old observations.
                if self.transport.send("beacons/advertisements", batch):
                    self.sequence += 1
                else:
                    self.records.dropped += len(observations)

    def close(self):
        self.discovery_deadline = 0.0
        self._stop_radio()
        self._status("unavailable")
        if self.transport.connected:
            self.transport.send("beacons/state", self.state(self.clock()), retain=True)
        self.transport.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="/etc/google-wifi-beacons.json")
    parser.add_argument("--check-config", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(levelname)s %(message)s")
    try:
        config = load_config(args.config)
        if args.check_config:
            print("Configuration valid; credentials omitted.")
            return 0
        if os.geteuid() != 0:
            raise ValueError("raw HCI reception requires root")
        lock = open(config["lock_path"], "a", encoding="utf-8")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        import paho.mqtt.client  # fail cleanly before starting if the pinned runtime is missing
        collector = Collector(config)
    except (OSError, ValueError, ImportError) as error:
        # Do not print config values, MQTT payloads or credential-bearing exceptions.
        LOG.error("Startup failed (%s)", type(error).__name__)
        return 1
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        while not stopping:
            collector.step()
            time.sleep(0.02)
    finally:
        collector.close()
        lock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
