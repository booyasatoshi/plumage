"""Use a tag integration's real ring action; never infer a BLE write."""

from __future__ import annotations

import re

from homeassistant.components import bluetooth
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")


def _addresses(manager, key):
    """Resolve observed addresses, without using labels or signal similarity."""
    selected = manager.approved.get(key) or manager.candidates.get(key)
    if selected is None:
        return set()
    result = set()
    address = selected.get("address")
    if isinstance(address, str) and _ADDRESS.fullmatch(address.upper()):
        result.add(address.upper())
    for source in selected.get("sources", {}).values():
        address = source.get("address") or source.get("observation", {}).get("address")
        if isinstance(address, str) and _ADDRESS.fullmatch(address.upper()):
            result.add(address.upper())
    identity = selected.get("identity")
    if identity:
        stem = f"{identity['uuid']}_{identity['major']}_{identity['minor']}_"
        for device in dr.async_get(manager.hass).devices.values():
            for domain, value in device.identifiers:
                if domain == "ibeacon" and value.startswith(stem):
                    address = value[len(stem):].upper()
                    if _ADDRESS.fullmatch(address):
                        result.add(address)
    return result


def describe(manager, key):
    """Only expose a documented, existing HA tag sound action."""
    addresses = _addresses(manager, key)
    if not addresses:
        return {"supported": False, "available": False, "reason": "no_known_address"}
    registry = er.async_get(manager.hass)
    devices = dr.async_get(manager.hass)
    matches = []
    for device in devices.devices.values():
        own = {value.upper() for kind, value in device.connections
               if kind == dr.CONNECTION_BLUETOOTH}
        matching = own & addresses
        if not matching:
            continue
        for entity in er.async_entries_for_device(registry, device.id):
            # Tile BLE implements its authenticated ring operation and handles
            # connection failures. A button merely named 'ring' is not evidence.
            if (entity.domain != "button" or entity.platform != "tile_ble"
                    or entity.translation_key != "ring" or entity.disabled_by is not None):
                continue
            for address in matching:
                if entity.unique_id.upper() == f"{address}_RING":
                    matches.append((entity, address, device))
    if len(matches) != 1 or len(addresses) != 1:
        return {"supported": False, "available": False,
                "reason": "ambiguous_address" if matches else "no_ha_ring_action"}
    entity, address, device = matches[0]
    known = {"device_id": device.id,
             "device_name": getattr(device, "name_by_user", None) or getattr(device, "name", None)}
    state = manager.hass.states.get(entity.entity_id)
    if state is None or state.state == STATE_UNAVAILABLE:
        return {**known, "supported": True, "available": False, "reason": "ring_entity_unavailable"}
    connected = bluetooth.async_ble_device_from_address(manager.hass, address, connectable=True)
    return {**known, "supported": True, "available": connected is not None,
            "reason": None if connected is not None else "no_connectable_receiver",
            "entity_id": entity.entity_id}


async def async_ring(manager, key):
    """Revalidate before one intentional standard service call; no retries."""
    capability = describe(manager, key)
    if not capability["supported"] or not capability["available"]:
        raise HomeAssistantError("This tag has no available Home Assistant ring action. Advertisement-only receivers cannot make it sound.")
    try:
        await manager.hass.services.async_call(
            "button", "press", {"entity_id": capability["entity_id"]}, blocking=True,
        )
    except HomeAssistantError as error:
        raise HomeAssistantError("The tag's integration could not make it ring. Check its Bluetooth connection in Home Assistant.") from error
