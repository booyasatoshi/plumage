"""Bounded process-owned handover between the raw collector and BlueZ."""

import fcntl
import json
import os
from pathlib import Path
import socket
import struct
import tempfile
import time

RADIO_LOCK = "/var/lock/google-wifi-beacons-radio.lock"
REQUEST = "/var/run/google-wifi-enrollment.json"


def controller_info(index):
    with socket.socket(getattr(socket, "AF_BLUETOOTH", 31), socket.SOCK_RAW, 1) as descriptor:
        info = bytearray(92)
        struct.pack_into("H", info, 0, index)
        fcntl.ioctl(descriptor, 0x800448D3, info, True)  # HCIGETDEVINFO, no command
        return {"interface": index, "address": ":".join(f"{b:02X}" for b in reversed(info[10:16])),
                "powered": bool(struct.unpack_from("I", info, 16)[0] & 1)}


def restore_controller(original):
    current = controller_info(original["interface"])
    if current["address"] != original["address"]:
        raise OSError("controller mismatch")
    if original["powered"] and not current["powered"]:
        with socket.socket(getattr(socket, "AF_BLUETOOTH", 31), socket.SOCK_RAW, 1) as descriptor:
            fcntl.ioctl(descriptor, 0x400448C9, original["interface"])  # HCIDEVUP
        if not controller_info(original["interface"])["powered"]:
            raise OSError("power restoration failed")


def recover_abandoned_power(index, address, request=REQUEST):
    """Recover only the exact original power state recorded by a dead owner."""
    if enrollment_requested(request):
        return
    try:
        path = Path(request)
        raw = path.read_bytes()
        if len(raw) > 1024:
            return
        value = json.loads(raw)
        original = value.get("original")
        if (value.get("boot_id") != Path("/proc/sys/kernel/random/boot_id").read_text().strip()
                or not isinstance(original, dict) or original.get("interface") != index
                or original.get("address") != address or original.get("powered") is not True
                or value.get("start") == process_start(value.get("pid"))):
            return
        restore_controller(original)
        if path.read_bytes() == raw:
            path.unlink()
    except FileNotFoundError:
        pass


def clock():
    return time.clock_gettime(getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC))


def process_start(pid):
    try:
        # A comm may contain spaces or parentheses. Field22 follows the final ')'.
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def enrollment_requested(request=REQUEST):
    try:
        raw = Path(request).read_bytes()
        if len(raw) > 1024:
            return False
        value = json.loads(raw)
        pid, deadline = value["pid"], value["deadline"]
        return (type(pid) is int and pid > 1 and type(deadline) in (int, float)
                and clock() < deadline <= clock() + 160
                and value["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
                and value["start"] == process_start(pid))
    except (OSError, ValueError, KeyError, TypeError):
        return False


class PassiveLease:
    def __init__(self, path=RADIO_LOCK):
        self.path, self.file = path, None

    def acquire(self):
        self.file = open(self.path, "a", encoding="utf-8")
        try:
            fcntl.flock(self.file, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except Exception:
            self.close()
            raise

    def close(self):
        if self.file:
            self.file.close()
            self.file = None


class ActiveLease:
    def __init__(self, session_id, *, request=REQUEST, radio_lock=RADIO_LOCK, original=None):
        self.request, self.radio_lock, self.session_id = Path(request), radio_lock, session_id
        self.file = self.control = None
        self.value = None
        self.original = original

    def acquire(self, seconds=145, wait=8):
        self.control = open(str(self.request) + ".lock", "a", encoding="utf-8")
        fcntl.flock(self.control, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.value = {
            "pid": os.getpid(), "start": process_start(os.getpid()),
            "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "deadline": clock() + min(150, seconds), "session_id": self.session_id,
        }
        if self.original is not None:
            self.value["original"] = self.original
        fd, name = tempfile.mkstemp(prefix=".enrollment-", dir=self.request.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(self.value, stream)
            os.replace(name, self.request)
            self.file = open(self.radio_lock, "a", encoding="utf-8")
            deadline = clock() + wait
            while True:
                try:
                    fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return
                except BlockingIOError:
                    if clock() >= deadline:
                        raise TimeoutError("radio lease")
                    time.sleep(0.05)
        except Exception:
            self.close()
            raise
        finally:
            Path(name).unlink(missing_ok=True)

    def close(self, retain_request=False):
        # The caller must stop its BlueZ child before releasing this lease.
        if self.value and not retain_request:
            try:
                current = json.loads(self.request.read_bytes())
                if current == self.value:
                    self.request.unlink()
            except (OSError, ValueError):
                pass
        self.value = None
        if self.file:
            self.file.close()
            self.file = None
        if self.control:
            self.control.close()
            self.control = None
