"""Initial room and display name for an explicitly selected USB thermostat."""

from homeassistant.core import callback
from homeassistant.helpers import area_registry as ar, device_registry as dr
from homeassistant.exceptions import HomeAssistantError

from .const import CONF_SERIAL, DOMAIN

INITIAL_PLACEMENT = "initial_placement"


@callback
def areas(hass):
    return [{"area_id": area.id, "name": area.name}
            for area in sorted(ar.async_get(hass).areas.values(), key=lambda area: area.name.casefold())]


@callback
def current_area(hass, serial):
    registry = dr.async_get(hass)
    for identifier in (("mqtt", f"nestlocal_{serial.lower()}"), (DOMAIN, serial)):
        device = registry.async_get_device(identifiers={identifier})
        if device and device.area_id and ar.async_get(hass).async_get_area(device.area_id):
            return device.area_id
    return None


@callback
def selected(hass, area_id):
    area = ar.async_get(hass).async_get_area(area_id) if isinstance(area_id, str) else None
    if area is None:
        raise HomeAssistantError("Choose an existing Home Assistant room before installing Thaw")
    return {"area_id": area.id, "name": f"{area.name} Nest"}


@callback
def apply(hass, entry):
    """Apply once to each owned device, including delayed MQTT discovery."""
    initial = entry.data.get(INITIAL_PLACEMENT)
    if not isinstance(initial, dict):
        return
    area = ar.async_get(hass).async_get_area(initial.get("area_id"))
    if area is None:
        return
    registry = dr.async_get(hass)
    serial = entry.data[CONF_SERIAL]
    remaining = dict(initial)
    name = initial["name"]
    for kind, identifier, display_name in (
        ("mqtt", ("mqtt", f"nestlocal_{serial.lower()}"), name),
        ("cards", (DOMAIN, serial), f"{name} cards"),
    ):
        if remaining.get(f"{kind}_applied"):
            continue
        device = registry.async_get_device(identifiers={identifier})
        if device is not None:
            registry.async_update_device(device.id, name_by_user=display_name, area_id=area.id)
            remaining[f"{kind}_applied"] = True
    data = dict(entry.data)
    if remaining.get("mqtt_applied") and remaining.get("cards_applied"):
        data.pop(INITIAL_PLACEMENT, None)
    else:
        data[INITIAL_PLACEMENT] = remaining
    if data != dict(entry.data):
        hass.config_entries.async_update_entry(entry, data=data)
