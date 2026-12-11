#!/usr/bin/env python3
"""One user-started BlueZ GATT enrollment window; no BLE security implementation.

BlueZ implements pairing, encryption and bond storage. This worker only exports
standard D-Bus services, then reads the newly created bond selected by this
window. Its only key-bearing output is a libsodium SealedBox for Home Assistant.
The caller owns exclusive radio handover and the temporary BlueZ daemon.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import configparser
import json
import logging
import os
from pathlib import Path
import re
import signal
import sys
import time

from dbus_next import BusType, DBusError, PropertyAccess, Variant
from dbus_next.aio import MessageBus
from dbus_next.service import ServiceInterface, dbus_property, method
from nacl.public import PublicKey, SealedBox

BLUEZ = "org.bluez"
ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")
TOKEN = re.compile(r"[0-9a-f]{32}\Z")
KEY = re.compile(r"[0-9a-fA-F]{32}\Z")
BASE = "/org/plumage/phone_enrollment"
SERVICE = BASE + "/service0"
INFO_SERVICE = BASE + "/service1"
LOCAL_NAME = "Plumage iPhone"


class EnrollmentError(Exception):
    """An allowlisted failure safe to publish."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def validate_request(value):
    if not isinstance(value, dict) or set(value) != {
        "schema", "receiver_id", "controller_address", "boot_id", "session_id",
        "reply_public_key", "duration_s",
    }:
        raise EnrollmentError("invalid_request")
    if (value["schema"] != 1 or type(value["duration_s"]) is not int
            or not 1 <= value["duration_s"] <= 120
            or not isinstance(value["controller_address"], str)
            or not ADDRESS.fullmatch(value["controller_address"])
            or not isinstance(value["session_id"], str)
            or not TOKEN.fullmatch(value["session_id"])
            or not isinstance(value["receiver_id"], str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value["receiver_id"])
            or not isinstance(value["boot_id"], str)
            or not TOKEN.fullmatch(value["boot_id"])):
        raise EnrollmentError("invalid_request")
    try:
        encoded = value["reply_public_key"]
        if not isinstance(encoded, str) or len(encoded) > 64:
            raise ValueError
        PublicKey(base64.b64decode(encoded, validate=True))
    except (ValueError, TypeError):
        raise EnrollmentError("invalid_request") from None
    return value


def read_new_bond(storage, adapter_address, peer_address, baseline, started_ns):
    """Read only the exact new bond for this window; never enumerate key values."""
    if (not ADDRESS.fullmatch(peer_address) or peer_address in baseline
            or not ADDRESS.fullmatch(adapter_address)):
        raise EnrollmentError("existing_bond")
    adapter = Path(storage) / adapter_address
    peer = adapter / peer_address
    info = peer / "info"
    if adapter.is_symlink() or peer.is_symlink() or info.is_symlink():
        raise EnrollmentError("bond_store_unavailable")
    try:
        stat = info.stat()
    except FileNotFoundError:
        return None
    if stat.st_mtime_ns < started_ns or stat.st_size > 65536:
        raise EnrollmentError("existing_bond")
    values = configparser.ConfigParser(interpolation=None)
    try:
        with info.open(encoding="utf-8") as stream:
            values.read_file(stream)
        key = values.get("IdentityResolvingKey", "Key", fallback=None)
    except (OSError, UnicodeError, configparser.Error):
        raise EnrollmentError("bond_store_unavailable") from None
    if key is None:
        return None
    if not KEY.fullmatch(key) or bytes.fromhex(key) == bytes(16):
        raise EnrollmentError("invalid_identity_key")
    # BlueZ store_irk writes kernel mgmt key bytes in wire/little-endian order.
    # bluetooth-data-tools consumes the conventional AES key byte order. The
    # Linux SMP ah self-test / Core sample matches only after this reversal.
    return bytes.fromhex(key)[::-1].hex()


def seal_result(request, irk, peer_address, address_type, paired_at_ms):
    """Encrypt the bounded result with PyNaCl's standard sealed-box API."""
    inner = {
        "schema": 1, "receiver_id": request["receiver_id"],
        "controller_address": request["controller_address"],
        "boot_id": request["boot_id"], "session_id": request["session_id"],
        "irk": irk, "irk_byte_order": "bluetooth-data-tools",
        "paired_address": peer_address, "address_type": address_type,
        "paired_at_ms": paired_at_ms,
    }
    public_key = PublicKey(base64.b64decode(request["reply_public_key"], validate=True))
    ciphertext = SealedBox(public_key).encrypt(json.dumps(inner, separators=(",", ":")).encode())
    return {
        "schema": 1, "receiver_id": request["receiver_id"],
        "boot_id": request["boot_id"], "session_id": request["session_id"],
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
    }


def unwrap(values):
    return {key: value.value for key, value in values.items()}


class Application(ServiceInterface):
    def __init__(self, objects):
        super().__init__("org.freedesktop.DBus.ObjectManager")
        self.objects = objects

    @method()
    def GetManagedObjects(self) -> "a{oa{sa{sv}}}":
        return {path: {item.name: item.properties()} for path, item in self.objects.items()}


class Service(ServiceInterface):
    def __init__(self, uuid):
        super().__init__("org.bluez.GattService1")
        self.uuid = uuid

    def properties(self):
        return {"UUID": Variant("s", self.uuid), "Primary": Variant("b", True),
                "Includes": Variant("ao", [])}

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return self.uuid

    @dbus_property(access=PropertyAccess.READ)
    def Primary(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def Includes(self) -> "ao":
        return []


class Characteristic(ServiceInterface):
    def __init__(self, controller, service, uuid, value, notify=False):
        super().__init__("org.bluez.GattCharacteristic1")
        self.controller, self.service, self.uuid = controller, service, uuid
        self.value = value
        self.flags = ["read", "encrypt-read"] + (["notify"] if notify else [])

    def properties(self):
        return {"UUID": Variant("s", self.uuid), "Service": Variant("o", self.service),
                "Flags": Variant("as", self.flags)}

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return self.uuid

    @dbus_property(access=PropertyAccess.READ)
    def Service(self) -> "o":
        return self.service

    @dbus_property(access=PropertyAccess.READ)
    def Flags(self) -> "as":
        return self.flags

    @method()
    async def ReadValue(self, options: "a{sv}") -> "ay":
        device = options.get("device")
        if device is None or not await self.controller.async_claim(device.value):
            raise DBusError("org.bluez.Error.NotAuthorized", "Enrollment is unavailable")
        offset = options.get("offset")
        offset = offset.value if offset else 0
        if offset > len(self.value):
            raise DBusError("org.bluez.Error.InvalidOffset", "Invalid offset")
        return self.value[offset:]

    @method()
    def StartNotify(self):
        pass

    @method()
    def StopNotify(self):
        pass


class Advertisement(ServiceInterface):
    def __init__(self, duration):
        super().__init__("org.bluez.LEAdvertisement1")
        self.duration = duration

    @dbus_property(access=PropertyAccess.READ)
    def Type(self) -> "s":
        return "peripheral"

    @dbus_property(access=PropertyAccess.READ)
    def ServiceUUIDs(self) -> "as":
        return ["180d"]

    @dbus_property(access=PropertyAccess.READ)
    def LocalName(self) -> "s":
        return LOCAL_NAME

    @dbus_property(access=PropertyAccess.READ)
    def Timeout(self) -> "q":
        return self.duration

    @dbus_property(access=PropertyAccess.READ)
    def Discoverable(self) -> "b":
        return True

    @method()
    def Release(self):
        pass


class Agent(ServiceInterface):
    def __init__(self, controller):
        super().__init__("org.bluez.Agent1")
        self.controller = controller

    @method()
    def Release(self):
        pass

    @method()
    async def RequestAuthorization(self, device: "o"):
        if not await self.controller.async_claim(device):
            raise DBusError("org.bluez.Error.Rejected", "Enrollment is unavailable")

    @method()
    async def RequestConfirmation(self, device: "o", passkey: "u"):
        # NoInputNoOutput uses Bluetooth's normal Just Works method. The phone
        # still presents its own pairing consent; do not implement passkey entry.
        if not await self.controller.async_claim(device):
            raise DBusError("org.bluez.Error.Rejected", "Enrollment is unavailable")

    @method()
    async def AuthorizeService(self, device: "o", uuid: "s"):
        if uuid.lower() not in {"0000180d-0000-1000-8000-00805f9b34fb", "180d"}:
            raise DBusError("org.bluez.Error.Rejected", "Service is unavailable")
        if not await self.controller.async_claim(device):
            raise DBusError("org.bluez.Error.Rejected", "Enrollment is unavailable")

    @method()
    def Cancel(self):
        pass


class Enroller:
    def __init__(self, request, adapter, storage, emit, *, owned_daemon=False):
        self.request, self.adapter, self.storage, self.emit = request, adapter, Path(storage), emit
        self.owned_daemon = owned_daemon
        self.bus = self.manager = self.adapter_interface = self.agent_manager = None
        self.gatt_manager = self.advertising_manager = None
        self.objects, self.devices = {}, {}
        self.existing_paths, self.existing_addresses = set(), set()
        self.claimed = None
        self.claimed_address = None
        self.claimed_paired = False
        self.registered = set()
        self.stopping = False
        self.started_ns = time.time_ns()
        self.deadline = time.monotonic() + request["duration_s"]
        self.cancelled = asyncio.Event()
        self.original_pairable = None

    def claim(self, path):
        device = self.devices.get(path, {})
        address = device.get("Address", "").upper()
        if (self.stopping or time.monotonic() >= self.deadline
                or not path.startswith(self.adapter + "/dev_")
                or path in self.existing_paths or address in self.existing_addresses
                or not ADDRESS.fullmatch(address)):
            return False
        if self.claimed is not None and path != self.claimed:
            return False
        if self.claimed is None:
            self.claimed = path
            self.emit({"status": "pairing"})
        self.claimed_address = address
        return True

    async def async_claim(self, path):
        # An Agent call can precede the next polling tick for a new Device1.
        # Refresh using BlueZ's normal API before deciding; never infer a peer.
        await self.refresh()
        return self.claim(path)

    def update(self, path, properties):
        self.devices[path] = unwrap(properties)
        value = self.devices[path]
        if path == self.claimed:
            address = value.get("Address", "").upper()
            if ADDRESS.fullmatch(address):
                self.claimed_address = address
            self.claimed_paired = bool(value.get("Paired") or value.get("Bonded"))

    async def refresh(self):
        objects = await self.manager.call_get_managed_objects()
        for path, interfaces in objects.items():
            if "org.bluez.Device1" in interfaces:
                self.update(path, interfaces["org.bluez.Device1"])
        return objects

    async def run(self):
        try:
            self.bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
            root = self.bus.get_proxy_object(BLUEZ, "/", await self.bus.introspect(BLUEZ, "/"))
            self.manager = root.get_interface("org.freedesktop.DBus.ObjectManager")
            objects = await self.refresh()
            interfaces = objects.get(self.adapter, {})
            properties = unwrap(interfaces.get("org.bluez.Adapter1", {}))
            if properties.get("Address", "").upper() != self.request["controller_address"]:
                raise EnrollmentError("controller_mismatch")
            if not properties.get("Powered"):
                raise EnrollmentError("controller_unavailable")
            if ("org.bluez.GattManager1" not in interfaces
                    or "org.bluez.LEAdvertisingManager1" not in interfaces
                    or int(unwrap(interfaces["org.bluez.LEAdvertisingManager1"]).get("SupportedInstances", 0)) < 1):
                raise EnrollmentError("unsupported_hardware")
            adapter_proxy = self.bus.get_proxy_object(BLUEZ, self.adapter, await self.bus.introspect(BLUEZ, self.adapter))
            self.adapter_interface = adapter_proxy.get_interface("org.bluez.Adapter1")
            adapter_properties = adapter_proxy.get_interface("org.freedesktop.DBus.Properties")
            self.original_pairable = properties.get("Pairable", False)
            await adapter_properties.call_set("org.bluez.Adapter1", "Pairable", Variant("b", True))
            self.gatt_manager = adapter_proxy.get_interface("org.bluez.GattManager1")
            self.advertising_manager = adapter_proxy.get_interface("org.bluez.LEAdvertisingManager1")
            for path, value in self.devices.items():
                if value.get("Paired") or value.get("Bonded"):
                    self.existing_paths.add(path)
                    self.existing_addresses.add(value.get("Address", "").upper())
            store = self.storage / self.request["controller_address"]
            if store.is_symlink():
                raise EnrollmentError("bond_store_unavailable")
            if store.is_dir():
                self.existing_addresses.update(p.name.upper() for p in store.iterdir()
                                               if p.is_dir() and ADDRESS.fullmatch(p.name.upper()))
            agent_proxy = self.bus.get_proxy_object(BLUEZ, "/org/bluez", await self.bus.introspect(BLUEZ, "/org/bluez"))
            self.agent_manager = agent_proxy.get_interface("org.bluez.AgentManager1")
            self.objects = {
                SERVICE: Service("180d"),
                SERVICE + "/char0": Characteristic(self, SERVICE, "2a37", b"\x00\x00", notify=True),
                INFO_SERVICE: Service("180a"),
                INFO_SERVICE + "/char0": Characteristic(self, INFO_SERVICE, "2a29", b"Plumage"),
                INFO_SERVICE + "/char1": Characteristic(self, INFO_SERVICE, "2a01", b"\x42\x41"),
                INFO_SERVICE + "/char2": Characteristic(self, INFO_SERVICE, "2a24", LOCAL_NAME.encode()),
            }
            self.bus.export(BASE, Application(self.objects))
            for path, interface in self.objects.items():
                self.bus.export(path, interface)
            self.bus.export(BASE + "/agent", Agent(self))
            await self.agent_manager.call_register_agent(BASE + "/agent", "NoInputNoOutput")
            self.registered.add("agent")
            if self.owned_daemon:
                # Safe only with the caller's new temporary BlueZ daemon, whose
                # agent registry is empty. Do not replace a desktop's agent.
                await self.agent_manager.call_request_default_agent(BASE + "/agent")
            await self.gatt_manager.call_register_application(BASE, {})
            self.registered.add("gatt")
            self.bus.export(BASE + "/advertisement", Advertisement(self.request["duration_s"]))
            await self.advertising_manager.call_register_advertisement(BASE + "/advertisement", {})
            self.registered.add("advertisement")
            self.emit({"status": "advertising", "local_name": LOCAL_NAME})
            paired_at_ms = None
            while time.monotonic() < self.deadline and not self.cancelled.is_set():
                await self.refresh()
                if self.claimed_paired and self.claimed_address:
                    paired_at_ms = paired_at_ms or int(time.time() * 1000)
                    key = read_new_bond(self.storage, self.request["controller_address"],
                                        self.claimed_address, self.existing_addresses, self.started_ns)
                    if key:
                        value = self.devices.get(self.claimed, {})
                        result = seal_result(self.request, key, self.claimed_address,
                                             value.get("AddressType", "unknown"), paired_at_ms)
                        key = None
                        self.emit({"status": "captured", "result": result})
                        return
                await asyncio.sleep(0.25)
            if self.cancelled.is_set():
                raise EnrollmentError("cancelled")
            raise EnrollmentError("paired_without_identity_key" if paired_at_ms else "timeout")
        finally:
            self.stopping = True
            await self.close()

    async def close(self):
        for name, interface, method_name, path in [
            ("advertisement", self.advertising_manager, "call_unregister_advertisement", BASE + "/advertisement"),
            ("gatt", self.gatt_manager, "call_unregister_application", BASE),
            ("agent", self.agent_manager, "call_unregister_agent", BASE + "/agent"),
        ]:
            if name in self.registered:
                try:
                    await asyncio.wait_for(getattr(interface, method_name)(path), 2)
                except Exception:
                    pass
        self.registered.clear()
        # Remove only this newly claimed peer. Never remove a pre-existing bond,
        # write a bond file, or enumerate unrelated key material.
        if (self.adapter_interface and self.claimed and self.claimed not in self.existing_paths
                and self.claimed_address not in self.existing_addresses):
            try:
                await asyncio.wait_for(self.adapter_interface.call_remove_device(self.claimed), 2)
            except Exception:
                pass
        if self.bus:
            if self.adapter_interface and self.original_pairable is not None:
                try:
                    proxy = self.bus.get_proxy_object(BLUEZ, self.adapter, await self.bus.introspect(BLUEZ, self.adapter))
                    await proxy.get_interface("org.freedesktop.DBus.Properties").call_set(
                        "org.bluez.Adapter1", "Pairable", Variant("b", self.original_pairable))
                except Exception:
                    pass
            self.bus.disconnect()


async def async_main(args):
    if os.geteuid() != 0:
        raise EnrollmentError("permission_denied")
    if args.probe:
        bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
        try:
            root = bus.get_proxy_object(BLUEZ, "/", await bus.introspect(BLUEZ, "/"))
            objects = await root.get_interface("org.freedesktop.DBus.ObjectManager").call_get_managed_objects()
            interfaces = objects.get("/org/bluez/" + args.adapter, {})
            adapter = unwrap(interfaces.get("org.bluez.Adapter1", {}))
            advertising = unwrap(interfaces.get("org.bluez.LEAdvertisingManager1", {}))
            if adapter.get("Address", "").upper() != args.expected_address:
                raise EnrollmentError("controller_mismatch")
            supported = ("org.bluez.GattManager1" in interfaces and int(advertising.get("SupportedInstances", 0)) > 0)
            if not supported:
                raise EnrollmentError("unsupported_hardware")
            print(json.dumps({"status": "idle", "supported": True,
                              "controller_address": adapter["Address"].upper(),
                              "powered": bool(adapter.get("Powered")),
                              "supported_instances": int(advertising["SupportedInstances"])}), flush=True)
            return
        finally:
            bus.disconnect()
    raw = sys.stdin.buffer.readline(4097)
    if len(raw) > 4096:
        raise EnrollmentError("invalid_request")
    try:
        request = validate_request(json.loads(raw))
    except (ValueError, UnicodeError):
        raise EnrollmentError("invalid_request") from None
    if not re.fullmatch(r"hci[0-9]{1,3}", args.adapter):
        raise EnrollmentError("invalid_request")

    def emit(value):
        print(json.dumps(value, separators=(",", ":")), flush=True)

    worker = Enroller(request, "/org/bluez/" + args.adapter, args.storage, emit,
                      owned_daemon=args.owned_daemon)
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, worker.cancelled.set)
    await asyncio.wait_for(worker.run(), request["duration_s"] + 15)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", default="hci0")
    parser.add_argument("--storage", default="/var/lib/bluetooth")
    parser.add_argument("--owned-daemon", action="store_true")
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--expected-address")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        asyncio.run(async_main(args))
        return 0
    except EnrollmentError as error:
        print(json.dumps({"status": "error", "error": error.code}), flush=True)
    except (KeyboardInterrupt, asyncio.CancelledError):
        print(json.dumps({"status": "error", "error": "cancelled"}), flush=True)
    except Exception:
        # D-Bus/protocol errors may contain peer data; publish only a fixed code.
        print(json.dumps({"status": "error", "error": "enrollment_failed"}), flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
