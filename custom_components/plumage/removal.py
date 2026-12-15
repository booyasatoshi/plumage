"""Remove one enrolled Nest and suppress only its MQTT discovery until re-added."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import hashlib
import json
import re
import time
from typing import Any
import uuid

import voluptuous as vol

from homeassistant.components import mqtt, websocket_api
from homeassistant.components.mqtt.client import DATA_MQTT
from homeassistant.components.mqtt.const import ATTR_DISCOVERY_TOPIC
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.storage import Store

from .const import CONF_SERIAL, DOMAIN

DATA = f"{DOMAIN}_removal"
STORE = f"{DOMAIN}.removed_nests"
SERIAL = re.compile(r"[A-Z0-9]{8,32}\Z")
CONFIRM_SECONDS = 300
MAX_REMOVED = 256


def _owners(device: Any) -> set[str]:
    owner = getattr(device, "config_entry_id", None)
    return {owner} if owner else set(getattr(device, "config_entries", ()))


def _mqtt_serial(device: Any) -> str | None:
    for identifier in device.identifiers:
        if len(identifier) == 2 and identifier[0] == "mqtt" and str(identifier[1]).startswith("nestlocal_"):
            serial = str(identifier[1]).removeprefix("nestlocal_").upper()
            reported = getattr(device, "serial_number", None)
            if SERIAL.fullmatch(serial) and (not reported or isinstance(reported, str) and reported.upper() == serial):
                return serial
    return None


def _prefix(topic: str, serial: str) -> str | None:
    """Accept only this native Nest's component or device discovery namespace."""
    if not isinstance(topic, str) or any(c in topic for c in ("+", "#", "\0")):
        return None
    parts = topic.split("/")
    node = f"nestlocal_{serial.lower()}"
    if len(parts) >= 5 and parts[-3] == node and parts[-1] == "config":
        prefix = "/".join(parts[:-4])
    elif len(parts) >= 4 and parts[-3] == "device" and parts[-2] == node and parts[-1] == "config":
        prefix = "/".join(parts[:-3])
    else:
        return None
    return prefix if prefix and not prefix.startswith("/") else None


def _fingerprint(plan: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps({key: plan[key] for key in ("entry_id", "serial", "devices", "entities")}, sort_keys=True).encode()).hexdigest()


@dataclass
class Confirmation:
    owner: str
    entry_id: str
    serial: str
    fingerprint: str
    expires: float


class NestRemoval:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store = Store(hass, 1, STORE, private=True, atomic_writes=True)
        self.removed: dict[str, list[str]] = {}
        self.confirmations: dict[str, Confirmation] = {}
        self._subscriptions: dict[str, list[Any]] = {}
        self._clearing: set[str] = set()
        self._cleanup: set[str] = set()
        self._lock = asyncio.Lock()
        self._loaded = False

    async def async_load(self) -> None:
        async with self._lock:
            if self._loaded:
                return
            saved = await self.store.async_load()
            if saved is not None:
                records = saved.get("removed") if isinstance(saved, dict) else None
                if not isinstance(records, dict) or len(records) > MAX_REMOVED:
                    raise HomeAssistantError("The removed Nest list could not be loaded")
                for serial, prefixes in records.items():
                    if (not isinstance(serial, str) or not SERIAL.fullmatch(serial)
                            or not isinstance(prefixes, list) or not 1 <= len(prefixes) <= 8
                            or any(not isinstance(value, str) or not value or len(value) > 128 or any(c in value for c in ("+", "#", "\0")) for value in prefixes)):
                        raise HomeAssistantError("The removed Nest list could not be loaded")
                    self.removed[serial] = prefixes
            for serial in self.removed:
                await self._subscribe(serial)
            self.hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, self._device_changed)
            self._loaded = True
            for serial in self.removed:
                await self._cleanup_native(serial)

    async def _save(self) -> None:
        await self.store.async_save({"removed": self.removed})

    async def async_allow(self, serial: str) -> None:
        """An explicit new setup may enroll a previously removed unit again."""
        await self.async_load()
        async with self._lock:
            if serial not in self.removed:
                return
            del self.removed[serial]
            await self._save()
            for remove in self._subscriptions.pop(serial, []):
                remove()

    def plan(self, entry_id: str) -> dict[str, Any]:
        entry = self.hass.config_entries.async_get_entry(entry_id)
        serial = entry.data.get(CONF_SERIAL) if entry and entry.domain == DOMAIN else None
        if (not isinstance(serial, str) or not SERIAL.fullmatch(serial)
                or entry.data.get("receiver_type") or entry.data.get("entry_role")):
            raise HomeAssistantError("Select an enrolled Nest thermostat to remove")
        devices = dr.async_get(self.hass)
        entities = er.async_get(self.hass)
        mqtt_entries = {item.entry_id for item in self.hass.config_entries.async_entries("mqtt")}
        matched = []
        candidates = {device.id: device for owner in (entry_id, *mqtt_entries)
                      for device in dr.async_entries_for_config_entry(devices, owner)}
        for device in candidates.values():
            companion = (DOMAIN, serial) in device.identifiers and _owners(device) == {entry_id}
            native = _mqtt_serial(device) == serial and bool(_owners(device) & mqtt_entries)
            if companion or native:
                allowed = {entry_id} if companion else mqtt_entries
                if not _owners(device) <= allowed:
                    raise HomeAssistantError("This Nest shares a device with another integration; review it in Home Assistant first")
                matched.append(device)
        for parent in list(matched):
            for child in dr.async_entries_for_parent_device(devices, parent.id):
                if not _owners(child) <= _owners(parent):
                    raise HomeAssistantError("This Nest shares a child device with another integration; review it in Home Assistant first")
                matched.append(child)
        ids = {device.id for device in matched}
        selected = []
        for entity in entities.entities.values():
            native = (entity.platform == "mqtt" and entity.config_entry_id in mqtt_entries
                      and isinstance(entity.unique_id, str) and entity.unique_id.startswith(f"nestlocal_{serial.lower()}_"))
            if entity.config_entry_id == entry_id or (entity.device_id in ids and entity.config_entry_id in mqtt_entries) or native:
                selected.append(entity)
        return {"entry_id": entry_id, "serial": serial, "name": entry.title,
                "devices": sorted(({"id": device.id, "name": device.name_by_user or device.name or serial} for device in matched), key=lambda item: item["id"]),
                "entities": sorted(({"entity_id": entity.entity_id, "name": entity.name or entity.original_name or entity.entity_id} for entity in selected), key=lambda item: item["entity_id"]),
                "counts": {"devices": len(matched), "entities": len(selected)}}

    def preview(self, owner: str, entry_id: str) -> dict[str, Any]:
        plan = self.plan(entry_id)
        now = time.monotonic()
        self.confirmations = {key: value for key, value in self.confirmations.items() if value.expires > now}
        if len(self.confirmations) >= 32:
            raise HomeAssistantError("Close another removal review before continuing")
        token = uuid.uuid4().hex
        self.confirmations[token] = Confirmation(owner, entry_id, plan["serial"], _fingerprint(plan), now + CONFIRM_SECONDS)
        return {**plan, "confirmationToken": token}

    def _discovery(self, plan: dict[str, Any]) -> tuple[list[str], set[str]]:
        serial = plan["serial"]
        prefixes, topics = set(), set()
        data = self.hass.data.get(DATA_MQTT)
        debug = getattr(data, "debug_info_entities", {})
        for entity in plan["entities"]:
            topic = debug.get(entity["entity_id"], {}).get("discovery_data", {}).get(ATTR_DISCOVERY_TOPIC)
            if topic and (prefix := _prefix(topic, serial)):
                topics.add(topic)
                prefixes.add(prefix)
        for entry in self.hass.config_entries.async_entries("mqtt"):
            prefix = entry.options.get("discovery_prefix", entry.data.get("discovery_prefix", "homeassistant"))
            if isinstance(prefix, str) and prefix and len(prefix) <= 128 and not any(c in prefix for c in ("+", "#", "\0")):
                prefixes.add(prefix)
        return sorted(prefixes or {"homeassistant"}), topics

    async def _subscribe(self, serial: str) -> None:
        if serial in self._subscriptions:
            return
        self._subscriptions[serial] = []

        @callback
        def received(message: Any) -> None:
            if serial in self.removed and message.payload and _prefix(message.topic, serial) in self.removed[serial] and message.topic not in self._clearing:
                self._clearing.add(message.topic)
                self.hass.async_create_task(self._clear(message.topic, serial), "plumage removed Nest discovery cleanup")

        for prefix in self.removed[serial]:
            node = f"nestlocal_{serial.lower()}"
            for topic in (f"{prefix}/+/{node}/+/config", f"{prefix}/device/{node}/config"):
                self._subscriptions[serial].append(await mqtt.async_subscribe(self.hass, topic, received, qos=1))

    async def _clear(self, topic: str, serial: str) -> None:
        try:
            if serial in self.removed:
                await mqtt.async_publish(self.hass, topic, "", qos=1, retain=True)
        finally:
            self._clearing.discard(topic)

    @callback
    def _device_changed(self, event: Any) -> None:
        if event.data.get("action") not in ("create", "update"):
            return
        device = dr.async_get(self.hass).async_get(event.data.get("device_id"))
        if device and (serial := _mqtt_serial(device)) in self.removed and serial not in self._cleanup:
            self._cleanup.add(serial)
            self.hass.async_create_task(self._cleanup_native(serial), "plumage removed Nest registry cleanup")

    async def _cleanup_native(self, serial: str) -> None:
        try:
            # Empty discovery is the MQTT-supported removal mechanism; the
            # registry guard also catches devices registered during replay.
            await asyncio.sleep(0)
            if serial not in self.removed:
                return
            devices = dr.async_get(self.hass)
            mqtt_entries = {entry.entry_id: entry for entry in self.hass.config_entries.async_entries("mqtt")}
            candidates = {device.id: device for entry_id in mqtt_entries
                          for device in dr.async_entries_for_config_entry(devices, entry_id)}
            for device in candidates.values():
                owners = _owners(device)
                if serial in self.removed and _mqtt_serial(device) == serial and owners and owners <= mqtt_entries.keys():
                    entry = mqtt_entries[next(iter(owners))]
                    await mqtt.async_remove_config_entry_device(self.hass, entry, device)
                    if devices.async_get(device.id):
                        devices.async_remove_device(device.id)
        finally:
            self._cleanup.discard(serial)

    async def remove(self, owner: str, entry_id: str, serial: str, token: str) -> dict[str, Any]:
        await self.async_load()
        async with self._lock:
            plan = self.plan(entry_id)
            approval = self.confirmations.get(token)
            if (approval is None or approval.owner != owner or approval.entry_id != entry_id
                    or approval.serial != serial or serial != plan["serial"] or approval.expires <= time.monotonic()
                    or approval.fingerprint != _fingerprint(plan)):
                raise HomeAssistantError("Review this Nest's removal again before confirming")
            if serial not in self.removed and len(self.removed) >= MAX_REMOVED:
                raise HomeAssistantError("The removed Nest list is full")
            prefixes, topics = self._discovery(plan)
            self.removed[serial] = prefixes
            await self._save()
            await self._subscribe(serial)
            # Cancel only this unit's pending completion checkpoint, so a
            # completed setup cannot add it again after explicit removal.
            installer = self.hass.data.get(f"{DOMAIN}_usb_install")
            if installer is not None:
                await installer.forget_serial(serial)
            for topic in topics:
                await mqtt.async_publish(self.hass, topic, "", qos=1, retain=True)
            devices, entities = dr.async_get(self.hass), er.async_get(self.hass)
            mqtt_entries = {item.entry_id: item for item in self.hass.config_entries.async_entries("mqtt")}
            for item in plan["devices"]:
                device = devices.async_get(item["id"])
                if device is None:
                    continue
                if _mqtt_serial(device) == serial:
                    owners = _owners(device)
                    if owners and owners <= mqtt_entries.keys():
                        await mqtt.async_remove_config_entry_device(self.hass, mqtt_entries[next(iter(owners))], device)
                    else:
                        raise HomeAssistantError("The Nest device changed; review removal again")
                if devices.async_get(device.id):
                    devices.async_remove_device(device.id)
            for item in plan["entities"]:
                if entities.async_get(item["entity_id"]):
                    entities.async_remove(item["entity_id"])
            removed = await self.hass.config_entries.async_remove(entry_id)
            if not removed:
                raise HomeAssistantError("Plumage could not unload this Nest; retry removal")
            self.confirmations.pop(token, None)
            return {"removed": True, "serial": serial, "entry_id": entry_id, "counts": plan["counts"]}


async def async_initialize(hass: HomeAssistant) -> None:
    if DATA not in hass.data:
        hass.data[DATA] = NestRemoval(hass)
        websocket_api.async_register_command(hass, ws_remove_thermostat)
    await hass.data[DATA].async_load()


def is_removed(hass: HomeAssistant, serial: str) -> bool:
    manager = hass.data.get(DATA)
    return manager is not None and serial in manager.removed


async def async_allow(hass: HomeAssistant, serial: str) -> None:
    await async_initialize(hass)
    await hass.data[DATA].async_allow(serial)


@websocket_api.websocket_command({
    vol.Required("type"): "plumage/remove_thermostat",
    vol.Required("action"): vol.In(["preview", "remove"]),
    vol.Required("entry_id"): str,
    vol.Optional("serial"): str,
    vol.Optional("confirmationToken"): str,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_remove_thermostat(hass, connection, msg):
    try:
        await async_initialize(hass)
        manager = hass.data[DATA]
        if msg["action"] == "preview":
            result = manager.preview(connection.user.id, msg["entry_id"])
        else:
            result = await manager.remove(connection.user.id, msg["entry_id"], msg.get("serial", ""), msg.get("confirmationToken", ""))
        connection.send_result(msg["id"], result)
    except (HomeAssistantError, ValueError, KeyError, TypeError) as error:
        connection.send_error(msg["id"], "remove_thermostat_failed", str(error))
