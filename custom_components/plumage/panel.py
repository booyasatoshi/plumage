"""Plumage in Home Assistant's sidebar: each thermostat's cards laid out in
the ring's order, previewed as the Nest shows them, and saved to the
entry's options (the same ones the options flow edits).

One JS module (frontend/plumage-panel.js, no build step) and a few
websocket commands; admins only, as the options are.
"""

from __future__ import annotations

from pathlib import Path
import time
from typing import Any

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from . import artwork, cards, configuration_chime, faces, focus, glance
from .config_flow import options_from, thermostats
from .beacons import is_receiver, receiver_device
from .beacon_service import is_beacon_manager
from .beacon_actions import async_ring as async_ring_beacon
from .display_policy import show_own_card
from .const import (
    CONF_ALARMS,
    CONF_ALERT_SOUND,
    CONF_CAMERAS,
    CONF_CARD_IDLE,
    CONF_DIM_OFF,
    CONF_DEVICE_USE,
    CONF_ENTITIES,
    CONF_FACES,
    CONF_FAR,
    CONF_FOCUS,
    CONF_GLANCE,
    CONF_GLANCE_SETTINGS,
    CONF_LIMITS,
    CONF_NAMES,
    CONF_NEAR,
    CONF_OUTDOOR,
    CONF_ROOM_SENSOR,
    CONF_ROOMS,
    CONF_SERIAL,
    CONF_SETTINGS_PIN,
    CONF_SHOW_SETTINGS,
    CONF_SHOW_THERMOSTAT,
    CONF_SHOW_TIME_TO_TEMPERATURE,
    CONF_TEMPERATURE_DISPLAY,
    CONF_THERMOSTAT,
    CONF_VISUAL_PACK,
    CONF_WAKE,
    CONF_WAKE_DEVICE,
    CONF_WEATHER,
    CONF_WEATHER_SENSORS,
    WEATHER_SENSOR_FIELDS,
    DOMAIN,
    DOMAINS,
    DEVICE_USES,
    DEFAULT_TEMPERATURE_DISPLAY,
    FAR_DARK,
    FAR_GLANCE,
    FAR_WAKE,
    NEAR_GLANCE,
    NEAR_NONE,
    NEAR_WAKE,
    OWN_LIMITS,
    SOUNDS,
    TEMPERATURE_DISPLAYS,
    WAKE_AUTO,
    WAKE_CHOOSER,
    WAKE_THERMOSTAT,
    needs,
    presence,
    wants_lock,
    wants_rooms,
)
from .feeds import acts_as_thermostat, option_switch, regulates_from_a_sensor, role_switch, wwn_switch

FRONTEND = Path(__file__).parent / "frontend"
STATIC_URL = "/plumage_static"
PANEL = "plumage"
# The static path can't be taken back: registered once a run.
_STATIC = f"{DOMAIN}_static"
# The schedule cards' module, and the url it's loaded from while loaded.
CARDS_JS = "plumage-schedule-card.js"
_CARDS = f"{DOMAIN}_cards"
# Longest name a card takes on the Nest.
NAME_LENGTH = 40
# An alarm's settings as the panel sends them.
ALARM_SETTINGS = vol.Schema(
    {
        vol.Optional("names", default={}): {vol.In([m for m, _ in cards.ALARM_MODES]): str},
        vol.Optional("hidden", default=[]): [vol.In([m for m, _ in cards.ALARM_MODES])],
        vol.Optional("code_length"): vol.Any(None, vol.All(int, vol.Range(min=4, max=12))),
        vol.Optional("takeover", default=True): bool,
    }
)


def alarm_settings(alarms: dict[str, Any]) -> dict[str, Any]:
    """Alarms' settings as kept: names trimmed, only what isn't the default."""
    kept = {}
    for entity, settings in alarms.items():
        names = {m: n.strip()[: cards.MODE_NAME] for m, n in settings.get("names", {}).items() if n.strip()}
        one = {
            "names": names,
            "hidden": sorted(set(settings.get("hidden", []))),
            "code_length": settings.get("code_length"),
        }
        one = {k: v for k, v in one.items() if v}
        if settings.get("takeover", True) is False:
            one["takeover"] = False
        if one:
            kept[entity] = one
    return kept


@callback
def async_setup(hass: HomeAssistant) -> None:
    """The panel's websocket commands."""
    websocket_api.async_register_command(hass, ws_thermostats)
    websocket_api.async_register_command(hass, ws_status)
    websocket_api.async_register_command(hass, ws_visual_pack)
    websocket_api.async_register_command(hass, ws_preview)
    websocket_api.async_register_command(hass, ws_artwork)
    websocket_api.async_register_command(hass, ws_save)
    websocket_api.async_register_command(hass, ws_glance_preview)
    websocket_api.async_register_command(hass, ws_glance_try)
    websocket_api.async_register_command(hass, ws_beacons)
    websocket_api.async_register_command(hass, ws_phones)


async def async_show(hass: HomeAssistant, version: str) -> None:
    """The sidebar entry and the schedule cards, while any thermostat is
    set up. The cards' module loads on every page, as a card's resource
    would, without touching the dashboards' own resources."""
    if hass.http is None:
        return
    if not hass.data.get(_STATIC):
        hass.data[_STATIC] = True
        await hass.http.async_register_static_paths([StaticPathConfig(STATIC_URL, str(FRONTEND), cache_headers=False)])
    if not hass.data.get(_CARDS) and frontend.DATA_EXTRA_MODULE_URL in hass.data:
        hass.data[_CARDS] = f"{STATIC_URL}/{CARDS_JS}?v={version}"
        frontend.add_extra_js_url(hass, hass.data[_CARDS])
    if PANEL in hass.data.get(frontend.DATA_PANELS, {}):
        return
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL,
        webcomponent_name="plumage-panel",
        sidebar_title="Plumage",
        sidebar_icon="mdi:thermostat-box",
        module_url=f"{STATIC_URL}/plumage-panel.js?v={version}",
        require_admin=True,
        config={},
    )


@callback
def async_hide(hass: HomeAssistant, leaving: ConfigEntry) -> None:
    """No sidebar entry once the last thermostat is unloaded."""
    if not [e for e in hass.config_entries.async_loaded_entries(DOMAIN) if e.entry_id != leaving.entry_id]:
        frontend.async_remove_panel(hass, PANEL, warn_if_unknown=False)
        if url := hass.data.pop(_CARDS, None):
            frontend.remove_extra_js_url(hass, url)


def _hardware_details(running: Any) -> dict[str, Any]:
    """Keep distinct hardware facts and their reported sources together."""
    state = getattr(running, "device_state", {}) if running else {}
    return {key: state[key] for key in (
        "backplate_attached", "hvac_wiring_detected", "equipment_type", "usb_power",
        "backplate_input_voltage", "hardware_evidence",
    ) if key in state}


def _mac_address(value: Any) -> str | None:
    """Accept a reported six-byte MAC, never a missing-state placeholder."""
    if not isinstance(value, str):
        return None
    compact = value.replace(":", "").replace("-", "").lower()
    if compact in ("000000000000", "ffffffffffff") or len(compact) != 12 or not all(character in "0123456789abcdef" for character in compact):
        return None
    return ":".join(compact[index:index + 2] for index in range(0, 12, 2))


def _device_details(hass: HomeAssistant, device: Any, own: list[Any], running: Any) -> dict[str, Any]:
    """Use reported device metadata without inferring physical sensor pairings."""
    reported = getattr(running, "device_state", {}) if running else {}
    received = bool(running and getattr(running, "device_state_received", False))
    address = reported.get("local_ip") or reported.get("ip_address")
    mac = _mac_address(reported.get("mac_address")) or _mac_address(reported.get("mac"))
    if device and not mac:
        mac = next((_mac_address(value) for kind, value in device.connections if kind == dr.CONNECTION_NETWORK_MAC and _mac_address(value)), None)
    for entity in own:
        state = hass.states.get(entity.entity_id)
        if state is None:
            continue
        if not address and (entity.unique_id or "").endswith(("_local_ip", "_ip_address")):
            if state.state not in ("unknown", "unavailable", ""):
                address = state.state
        mac = mac or _mac_address(state.attributes.get("mac_address")) or _mac_address(state.attributes.get("mac"))
    # Router integrations may know network identity before thermostat discovery does.
    serial = device.serial_number if device else None
    for tracker in hass.states.async_all("device_tracker"):
        attributes = tracker.attributes
        host = attributes.get("host_name") or attributes.get("hostname")
        tracker_ip = attributes.get("ip") or attributes.get("ip_address")
        if (address and tracker_ip == address) or (serial and host and str(host).upper() == str(serial).upper()):
            address = address or tracker_ip
            mac = mac or _mac_address(attributes.get("mac")) or _mac_address(attributes.get("mac_address"))
            # Network trackers often keep their MAC only in the device registry.
            tracker_entry = er.async_get(hass).async_get(tracker.entity_id)
            tracker_device = dr.async_get(hass).async_get(tracker_entry.device_id) if tracker_entry and tracker_entry.device_id else None
            if tracker_device:
                mac = mac or next((_mac_address(value) for kind, value in tracker_device.connections if kind == dr.CONNECTION_NETWORK_MAC and _mac_address(value)), None)
            if address and mac:
                break
    choices = reported.get("paired_sensors")
    sensors = [
        {"id": str(choice["id"]), "name": str(choice.get("label") or choice["id"]),
         "active": choice["id"] == reported.get("paired_sensor")}
        for choice in choices if isinstance(choice, dict) and choice.get("id")
        and choice["id"] != "backplate" and choice.get("label") != "External thermometer"
    ] if isinstance(choices, list) else []
    capable = bool(running and (running.capabilities or {}).get("paired_sensors"))
    return {
        "ip_address": address,
        "mac_address": mac,
        "hardware": _hardware_details(running),
        "paired_sensors": sensors,
        "paired_sensors_reported": received and (capable or isinstance(choices, list)),
        "temperature_source": reported.get("temperature_source"),
    }


def _lifecycle(entry: ConfigEntry) -> dict[str, Any]:
    """Separate a normal entry reload from a disabled or failed integration."""
    state = entry.state.value
    disabled = entry.disabled_by is not None
    loaded = entry.state is ConfigEntryState.LOADED and getattr(entry, "runtime_data", None) is not None
    return {
        "loaded": loaded,
        "entry_state": state,
        "entry_disabled": disabled,
        "reloading": not disabled and state in ("not_loaded", "setup_in_progress", "unload_in_progress"),
        "setup_error": state in ("setup_error", "setup_retry", "migration_error", "failed_unload"),
    }


def _role_details(hass: HomeAssistant, serial: str, own: list[Any], running: Any) -> dict[str, Any]:
    """Report an observed thermostat role; card visibility never determines it."""
    switch = role_switch(hass, serial)
    state = hass.states.get(switch) if switch else None
    role = "unreported"
    if state is not None and state.state in ("on", "off"):
        role = "thermostat" if state.state == "on" else "controller_only"
    elif any(
        (reading := hass.states.get(entity.entity_id)) is not None
        and reading.state in ("off", "heat", "cool", "heat_cool", "auto", "dry", "fan_only")
        for entity in own if entity.domain == "climate"
    ) or (running and running.thermostat_status().get("mode")):
        role = "thermostat"
    return {"thermostat_role": role, "role_reported": role != "unreported"}


def _thermostat(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """One thermostat as the panel shows it: its options, its own entities
    (the Nest's, over MQTT) and Plumage's, and what its build understands."""
    serial = entry.data[CONF_SERIAL]
    device = thermostats(hass).get(serial)
    registry = er.async_get(hass)
    own = er.async_entries_for_device(registry, device.id) if device else []
    mine = er.async_entries_for_config_entry(registry, entry.entry_id)
    running = getattr(entry, "runtime_data", None) if entry.state is ConfigEntryState.LOADED else None

    def first(domain: str) -> str | None:
        return next((e.entity_id for e in own if e.domain == domain), None)

    return {
        **_device_details(hass, device, own, running),
        "entry_id": entry.entry_id,
        "title": entry.title,
        "serial": serial,
        **_lifecycle(entry),
        **_role_details(hass, serial, own, running),
        "options": dict(entry.options),
        "device_id": device.id if device else None,
        "name": (device.name_by_user or device.name) if device else None,
        "name_by_user": device.name_by_user if device else None,
        "default_name": device.name if device else None,
        "sw_version": device.sw_version if device else None,
        "climate": first("climate"),
        "thermostat_picture": "@thermostat" if running and show_own_card(entry.options) and running.photo_preview() else None,
        "thermostat_photo": running.photo_preview() if running and show_own_card(entry.options) else None,
        "thermostat_status": running.thermostat_status() if running else {},
        "update": next(
            (e.entity_id for e in own if e.domain == "update" and (e.unique_id or "").endswith("_unfr0zen")),
            first("update"),
        ),
        # A native MQTT select confirms the real, persisted screen theme.
        # Match its unique ID so the user's entity renaming stays supported.
        "theme_select": next(
            (e.entity_id for e in own if e.domain == "select" and (e.unique_id or "").endswith("_ui_theme")), None
        ),
        "own": [e.entity_id for e in own],
        "entities": {(e.unique_id or "").removeprefix(f"{serial}_"): e.entity_id for e in mine},
        "protocol": running.protocol if running else None,
        "capabilities": running.capabilities if running else None,
        "visual_packs": running.visual_packs.view() if running else None,
        "firmware_update": running.firmware_update.view() if running else None,
        "privacy": running.privacy.view() if running else None,
        "beacons": running.beacons.view() if running else None,
        # Whether it regulates from a room thermometer it's sent (nestlocal's
        # -external-temperature): only then does the room sensor do anything.
        "room_sensor": regulates_from_a_sensor(hass, serial),
        # The switch that turns that option on (and reboots the Nest), on a
        # build that has it.
        "room_sensor_switch": option_switch(hass, serial),
        "needs": needs(
            entry.options.get(CONF_ENTITIES),
            show_own_card(entry.options),
            FAR_GLANCE in presence(entry.options)[:2] and glance.customised(entry.options.get(CONF_GLANCE_SETTINGS)),
            cards.limits_level(entry.options.get(CONF_LIMITS)),
            wants_lock(entry.options),
            wants_rooms(entry.options),
        ),
        # The glance's settings, defaults filled in, and whether it's night now.
        "glance": glance.settings(entry.options.get(CONF_GLANCE_SETTINGS)),
        # The glance faces among the cards, by id, defaults filled in.
        "faces": faces.kept(entry.options.get(CONF_FACES), list(entry.options.get(CONF_ENTITIES, []))),
        # The Focus card's settings, defaults filled in (whether or not it's
        # among the cards), and its timer as the Nest last said.
        "focus": focus.settings(entry.options.get(CONF_FOCUS)),
        "focus_state": running.focus_feed.state if running else None,
        "night": running.night if running else False,
        # The Nest's Act as a thermostat switch (protocol 10), and whether it is.
        "role_switch": role_switch(hass, serial) if running is None or running.supports("acting") else None,
        "acting": acts_as_thermostat(hass, serial),
        # Its Works With Nest boiler switch, on a Heat Link model.
        "wwn_switch": wwn_switch(hass, serial),
        "version": running.version if running else None,
    }


def _receiver(hass, entry):
    """Receiver-only editor metadata; thermostat controls never apply here."""
    device = receiver_device(hass, entry)
    running = getattr(entry, "runtime_data", None) if entry.state is ConfigEntryState.LOADED else None
    return {
        "entry_id": entry.entry_id, "title": entry.title, "receiver_only": True,
        "receiver_id": entry.data["receiver_id"], "options": {}, "own": [], "entities": {},
        "name": (device.name_by_user or device.name) if device else entry.title,
        "model": device.model if device else "Google Wifi (Gale)",
        "device_id": device.id if device else None, "mac_address": entry.data["source"],
        "version": running.version if running else None, **_lifecycle(entry),
        "beacons": running.beacons.view() if running else None,
    }


def _beacon_manager(hass, entry):
    running = getattr(entry, "runtime_data", None) if entry.state is ConfigEntryState.LOADED else None
    return {"entry_id": entry.entry_id, "title": entry.title, "name": entry.title,
            "entry_role": "beacons", "beacon_manager": True, "receiver_only": False,
            "options": {}, "own": [], "entities": {}, "version": running.version if running else None,
            **_lifecycle(entry), "beacons": running.beacons.view() if running else None}


@websocket_api.websocket_command({vol.Required("type"): "plumage/thermostats"})
@websocket_api.require_admin
@callback
def ws_thermostats(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The thermostats set up, and what can be a card.

    A dismissed discovery is an entry with no serial. Including it makes
    the first one fail this list, and the panel says there is no thermostat.
    """
    connection.send_result(
        msg["id"],
        {
            "thermostats": [
                _thermostat(hass, entry) for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
                if not is_receiver(entry) and not is_beacon_manager(entry)
            ],
            "receivers": [_receiver(hass, entry) for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
                          if is_receiver(entry)],
            "beacon_managers": [_beacon_manager(hass, entry) for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
                                if is_beacon_manager(entry)],
            "domains": DOMAINS,
        },
    )


@websocket_api.websocket_command({
    vol.Required("type"): "plumage/phones",
    vol.Required("entry_id"): str,
    vol.Required("action"): vol.In(["status", "start", "cancel", "enroll"]),
    vol.Optional("name"): vol.All(str, vol.Length(min=1, max=72)),
    vol.Optional("source_id"): vol.All(str, vol.Length(min=1, max=128)),
    vol.Optional("token"): vol.Match(r"^[0-9a-f]{32}$"),
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_phones(hass, connection, msg):
    """Phone setup exposes progress and user actions, never Bluetooth keys."""
    runtime = _loaded_runtime(hass, connection, msg)
    if runtime is None:
        return
    if not is_beacon_manager(runtime.entry):
        connection.send_error(msg["id"], "phone_setup_failed", "Open Bluetooth beacons to add an iPhone.")
        return
    controller = runtime.beacons.manager.phone_enrollment
    user_id = connection.user.id
    try:
        action = msg["action"]
        if action == "start":
            setup = await controller.async_start(msg.get("name", ""), user_id, msg.get("source_id"))
        elif action == "status":
            setup = controller.view(user_id, msg.get("token"))
        elif "token" not in msg:
            raise HomeAssistantError("Start an iPhone setup before continuing.")
        elif action == "cancel":
            setup = await controller.async_cancel(msg["token"], user_id)
        else:
            setup = await controller.async_enroll(msg["token"], user_id)
    except HomeAssistantError as error:
        connection.send_error(msg["id"], "phone_setup_failed", str(error))
        return
    connection.send_result(msg["id"], {"phone_setup": setup, "beacons": runtime.beacons.view()})


@websocket_api.websocket_command(
    {vol.Required("type"): "plumage/status", vol.Required("entry_id"): str}
)
@websocket_api.require_admin
@callback
def ws_status(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Live thermostat and update status without resending room photographs."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No such Nest")
        return
    lifecycle = _lifecycle(entry)
    if not lifecycle["loaded"]:
        connection.send_result(msg["id"], lifecycle)
        return
    if is_receiver(entry) or is_beacon_manager(entry):
        connection.send_result(msg["id"], {**lifecycle, "beacons": entry.runtime_data.beacons.view()})
        return
    connection.send_result(msg["id"], {
        **lifecycle,
        **entry.runtime_data.thermostat_status(),
        "hardware": _hardware_details(entry.runtime_data),
        "visual_packs": entry.runtime_data.visual_packs.view(),
        "firmware_update": entry.runtime_data.firmware_update.view(),
        "privacy": entry.runtime_data.privacy.view(),
        "beacons": entry.runtime_data.beacons.view(),
    })


def _beacon_add_receiver(receiver, candidate):
    """Use an eligible receiver that actually heard the selected tag."""
    now = time.monotonic()
    for source in sorted(candidate.get("sources", {}).values(), key=lambda item: item.get("last_seen_mono", 0), reverse=True):
        heard_by = receiver.manager.receivers.get(source.get("serial"))
        if (heard_by and heard_by.operating and heard_by.can_command and heard_by.source
                and source.get("observed_boot_id") == heard_by.state.get("boot_id")
                and source.get("generation") == heard_by._generation
                and now - source.get("last_seen_mono", 0) <= (5 if not candidate.get("identity") else 120)
                and heard_by.view().get("ha_receiver_enabled") is not False):
            return heard_by
    raise HomeAssistantError("Wait for an enabled receiver to hear this tag, then choose Add to Home Assistant again.")


def _beacon_radio_receiver(runtime, msg):
    receiver = runtime.beacons
    source_id = msg.get("source_id")
    if source_id:
        target = next((item for item in receiver.manager.receivers.values() if item.source_id == source_id), None)
        if target is None:
            raise HomeAssistantError("That physical receiver is not loaded.")
        return target
    if is_beacon_manager(runtime.entry):
        raise HomeAssistantError("Choose a physical receiver for this radio command.")
    return receiver


@websocket_api.websocket_command({
    vol.Required("type"): "plumage/beacons",
    vol.Required("entry_id"): str,
    vol.Required("action"): vol.In(["enable", "disable", "discover", "stop", "add", "enroll", "monitor", "ignore", "forget", "ring",
                                     "calibration_start", "calibration_cancel", "calibration_clear", "assign_person"]),
    vol.Optional("key"): vol.All(str, vol.Length(min=1, max=128)),
    vol.Optional("acknowledge_identity_changes", default=False): bool,
    vol.Optional("source_id"): vol.All(str, vol.Length(min=1, max=128)),
    vol.Optional("address"): vol.Match(r"^(?:[0-9A-F]{2}:){5}[0-9A-F]{2}$"),
    vol.Optional("address_type"): vol.In(["public", "random"]),
    vol.Optional("reference_m"): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=30)),
    vol.Optional("person_entity_id"): vol.Any(None, vol.Match(r"^person\.[a-z0-9_]+$")),
    vol.Optional("greeting_enabled"): bool,
    vol.Optional("proximity_m"): vol.All(vol.Coerce(float), vol.Range(min=0.25, max=3)),
    vol.Optional("greeting_name"): vol.All(str, vol.Length(max=40)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_beacons(hass, connection, msg):
    """Explicit receiver commands and shared, user-confirmed approvals."""
    thermostat = _loaded_runtime(hass, connection, msg)
    if thermostat is None:
        return
    receiver = thermostat.beacons
    action = msg["action"]
    approval_applied = False
    receiver_command_sent = False
    try:
        if action in ("enable", "disable"):
            await _beacon_radio_receiver(thermostat, msg).async_command(enabled=action == "enable")
        elif action in ("discover", "stop"):
            await _beacon_radio_receiver(thermostat, msg).async_command(discovery_seconds=60 if action == "discover" else 0)
        else:
            key = msg.get("key")
            if key is None:
                raise HomeAssistantError("Choose a beacon first.")
            if action == "assign_person":
                if "person_entity_id" not in msg:
                    raise HomeAssistantError("Choose a Home Assistant person, or select Unassigned to clear the assignment.")
                await receiver.manager.async_set_beacon_person(
                    key, msg["person_entity_id"], greeting_enabled=msg.get("greeting_enabled", False),
                    proximity_m=msg.get("proximity_m", 1.0), greeting_name=msg.get("greeting_name", ""),
                )
            elif action == "add":
                if key not in receiver.manager.approved:
                    candidate = receiver.manager.candidates.get(key)
                    if candidate is None:
                        raise HomeAssistantError("This tag is no longer in the nearby list. Wait for a fresh detection before adding it.")
                    heard_by = _beacon_add_receiver(receiver, candidate)
                    if candidate.get("identity") and candidate.get("kind") == "ibeacon":
                        await receiver.manager.async_enroll(key)
                    else:
                        if msg.get("acknowledge_identity_changes") is not True:
                            raise HomeAssistantError("Choose Add to Home Assistant to explicitly add this observed tag address.")
                        await receiver.manager.async_monitor(key, acknowledge_identity_changes=True)
                    approval_applied = True
                    if not heard_by.state.get("enabled"):
                        await heard_by.async_command(enabled=True)
                        receiver_command_sent = True
            elif action.startswith("calibration_"):
                fields = (msg.get("source_id"), msg.get("address"), msg.get("address_type"))
                if any(value is None for value in fields):
                    raise HomeAssistantError("Choose the tag address and receiver for this calibration.")
                if action == "calibration_start":
                    if "reference_m" not in msg:
                        raise HomeAssistantError("Enter the known distance from this receiver.")
                    await receiver.manager.async_start_calibration(key, *fields, msg["reference_m"])
                elif action == "calibration_cancel":
                    receiver.manager.cancel_calibration(key, *fields)
                else:
                    await receiver.manager.async_clear_calibration(key, *fields)
            elif action == "ring":
                await async_ring_beacon(receiver.manager, key)
            elif action in ("enroll", "monitor"):
                physical = _beacon_radio_receiver(thermostat, msg)
                physical.require_command(prepared=True)
                if physical.source is None:
                    raise HomeAssistantError("Waiting for this receiver's Bluetooth identity.")
                if physical.view()["ha_receiver_enabled"] is False:
                    raise HomeAssistantError("Enable this receiver in Home Assistant's Bluetooth integration first.")
                if action == "monitor":
                    if not msg.get("acknowledge_identity_changes"):
                        raise HomeAssistantError("Confirm that this monitors only the selected broadcast address. A changing address is not a stable tag identity.")
                    await receiver.manager.async_monitor(key, acknowledge_identity_changes=True)
                else:
                    await receiver.manager.async_enroll(key)
                approval_applied = True
                # The Add action explicitly enables this receiver for later updates.
                await physical.async_command(enabled=True)
            elif action == "ignore":
                receiver.manager.ignore(key)
            else:
                await receiver.manager.async_forget(key)
    except HomeAssistantError as error:
        message = str(error)
        if approval_applied:
            message = f"Beacon approval was saved, but ongoing reception was not confirmed: {message}"
        connection.send_error(msg["id"], "beacon_action_failed", message)
        return
    result = {"beacons": receiver.view(), "command_sent": receiver_command_sent or action in ("enable", "disable", "discover", "stop", "enroll", "monitor")}
    if action == "add":
        result.update(added_key=key, ha_devices=receiver.manager.approved_devices(key))
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "plumage/visual_pack",
        vol.Required("entry_id"): str,
        vol.Required("pack"): vol.Any(None, str),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_visual_pack(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save an explicit visual choice without treating it as acknowledged."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN or is_receiver(entry) or is_beacon_manager(entry) or entry.state is not ConfigEntryState.LOADED:
        connection.send_error(msg["id"], "not_loaded", "Plumage is not loaded")
        return
    try:
        await entry.runtime_data.visual_packs.async_select(msg["pack"])
    except ValueError as error:
        connection.send_error(msg["id"], "invalid_visual_pack", str(error))
        return
    connection.send_result(msg["id"], entry.runtime_data.visual_packs.view())


@websocket_api.websocket_command(
    {
        vol.Required("type"): "plumage/artwork",
        vol.Required("entry_id"): str,
        vol.Required("entities"): vol.All([cv.entity_id], vol.Length(max=200)),
    }
)
@websocket_api.require_admin
@callback
def ws_artwork(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Resolve candidate identities using the selected Nest's artwork resolver."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN or is_receiver(entry) or is_beacon_manager(entry):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No such Nest")
        return
    if entry.state is not ConfigEntryState.LOADED or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_loaded", "Plumage is not loaded")
        return
    shown = {}
    for entity in dict.fromkeys(msg["entities"]):
        state = hass.states.get(entity)
        if state is None or state.domain == "weather" and artwork.weather_slug(state.state) is None:
            continue
        slug = entry.runtime_data._artwork_slug(entity)
        if slug in artwork.CATALOG:
            shown[entity] = slug
    connection.send_result(msg["id"], {"entry_id": entry.entry_id, "artwork": shown})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "plumage/preview",
        vol.Required("entities"): [cv.entity_id],
        vol.Optional("names", default={}): {cv.entity_id: str},
        vol.Optional("climate"): vol.Any(None, cv.entity_id),
        vol.Optional(CONF_DEVICE_USE): vol.In(DEVICE_USES),
        vol.Optional(CONF_SHOW_THERMOSTAT): bool,
        vol.Optional(CONF_ALARMS, default={}): {cv.entity_id: dict},
        vol.Optional(CONF_CAMERAS, default={}): {cv.entity_id: dict},
        # Rooms on the dials (#26), unsaved, by climate.
        vol.Optional(CONF_ROOMS, default={}): {cv.entity_id: [dict]},
        # The glance faces among them (unsaved), drawn by this thermostat with
        # the glance's shared settings.
        vol.Optional("entry_id"): str,
        vol.Optional(CONF_FACES, default={}): {cv.entity_id: dict},
        vol.Optional("glance"): dict,
        vol.Optional("weather"): vol.Any(None, cv.entity_id),
        vol.Optional(CONF_WEATHER_SENSORS): {vol.In(WEATHER_SENSOR_FIELDS): cv.entity_id},
        vol.Optional(CONF_LIMITS, default={}): {cv.entity_id: dict},
        vol.Optional(CONF_FOCUS): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_preview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The cards as the thermostat would get them now, by entity: what the
    panel draws. Entities Home Assistant doesn't know have none."""
    get = hass.states.get
    names = {k: v.strip()[:NAME_LENGTH] for k, v in msg["names"].items() if v.strip()}
    entry = hass.config_entries.async_get_entry(msg["entry_id"]) if msg.get("entry_id") else None
    if entry is not None and (is_receiver(entry) or is_beacon_manager(entry)):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "This receiver has no thermostat display.")
        return
    running = getattr(entry, "runtime_data", None) if entry and entry.state is ConfigEntryState.LOADED else None
    preview_options = dict(entry.options) if entry else {}
    preview_options[CONF_SHOW_THERMOSTAT] = msg.get(CONF_SHOW_THERMOSTAT, bool(msg.get("climate")))
    own_visible = show_own_card(preview_options)
    shown = {}
    devices = [e for e in msg["entities"] if not faces.is_ours(e)]
    for entity_id in msg["entities"]:
        if focus.is_focus(entity_id):
            shown[entity_id] = focus.card(focus.settings(msg.get(CONF_FOCUS)), names.get(entity_id))
            continue
        if faces.is_face(entity_id):
            if running is not None:
                shown[entity_id] = _face_preview(hass, running, entity_id, msg, names.get(entity_id), devices)
            continue
        state = get(entity_id)
        if state is not None:
            shown[entity_id] = cards.with_rooms(
                cards.named(
                    cards.card(state, get, msg[CONF_ALARMS], cards.limit_settings(msg[CONF_LIMITS]), msg[CONF_CAMERAS]),
                    names.get(entity_id),
                ),
                cards.room_settings(msg[CONF_ROOMS]).get(entity_id),
                get,
                hass.config.units.temperature_unit,
            )
            shown[entity_id] = (
                running.decorate_card(shown[entity_id], entity_id)
                if running
                else artwork.decorate(
                    shown[entity_id],
                    entity_id,
                    lambda entity: (
                        artwork.resolve(entity, get(entity).state, get(entity).attributes) if get(entity) else "scene"
                    ),
                )
            )
            if running and (photo := running.photo_preview(entity_id)):
                shown[entity_id]["area_photo"] = photo
    climate = get(msg["climate"]) if msg.get("climate") else None
    own_card = (
        cards.climate(climate, cards.limit_settings(msg[CONF_LIMITS]).get(OWN_LIMITS))
        if own_visible and climate is not None and climate.domain == "climate"
        else None
    )
    if own_card is not None:
        own_card["artwork"] = "thermostat"
        if running:
            own_card.update(running.thermostat_status())
        if running and (photo := running.photo_preview()):
            own_card["picture"] = "@thermostat"
            own_card["area_photo"] = photo
    connection.send_result(
        msg["id"],
        {
            "cards": shown,
            # The Nest's own card, its ring between its limits.
            "thermostat": own_card,
            "thermostat_picture": "@thermostat" if own_visible and running and running.photo_preview() else None,
            "thermostat_photo": running.photo_preview() if own_visible and running else None,
            # The Nest's own card's rooms, as the Nest gets them (thermostat_rooms).
            "thermostat_rooms": cards.rooms(
                cards.room_settings(msg[CONF_ROOMS]).get(OWN_LIMITS), get, hass.config.units.temperature_unit
            ) if own_visible else [],
        },
    )


def _face_preview(
    hass: HomeAssistant, running: Any, face_id: str, msg: dict[str, Any], given: str | None, devices: list[str]
) -> dict[str, Any]:
    """A glance face's card as the Nest would get it from the panel's
    settings, and its lines in words (`said`) for the panel to draw."""
    face = faces.settings(msg[CONF_FACES].get(face_id))
    shared = msg.get("glance") if msg.get("glance") is not None else running.entry.options.get(CONF_GLANCE_SETTINGS)
    weather = msg["weather"] if "weather" in msg else running.entry.options.get(CONF_WEATHER)
    card = running.face_card(face_id, face, shared, given, weather, devices, weather_sensors=msg.get(CONF_WEATHER_SENSORS))
    chosen = glance.settings(faces.glance_raw(face, shared))
    sources = running.glance_sources(chosen, weather, devices, weather_sensors=msg.get(CONF_WEATHER_SENSORS))
    climate = _thermostat(hass, running.entry)["climate"]
    said = [
        sources.preview(spec, hass.states.get(climate) if climate else None)
        for spec in glance.lines_for(chosen["lines"], chosen["layout"])
    ]
    return {**card, "said": said}


@websocket_api.websocket_command(
    {
        vol.Required("type"): "plumage/save",
        vol.Required("entry_id"): str,
        vol.Required(CONF_ENTITIES): [cv.entity_id],
        vol.Required(CONF_WAKE): vol.In([WAKE_CHOOSER, WAKE_AUTO, WAKE_THERMOSTAT]),
        vol.Optional(CONF_WAKE_DEVICE): vol.Any(None, cv.entity_id),
        vol.Optional(CONF_GLANCE, default=False): bool,
        vol.Optional(CONF_FAR): vol.In([FAR_GLANCE, FAR_WAKE, FAR_DARK]),
        vol.Optional(CONF_NEAR): vol.In([NEAR_WAKE, NEAR_GLANCE, NEAR_NONE]),
        vol.Optional(CONF_CARD_IDLE): vol.All(int, vol.Range(min=5, max=600)),
        vol.Optional(CONF_DIM_OFF): bool,
        vol.Optional(CONF_SHOW_THERMOSTAT): bool,
        vol.Optional(CONF_TEMPERATURE_DISPLAY): vol.In(TEMPERATURE_DISPLAYS),
        vol.Optional(CONF_SHOW_TIME_TO_TEMPERATURE): bool,
        vol.Optional(CONF_DEVICE_USE): vol.In(DEVICE_USES),
        vol.Optional(CONF_WEATHER): vol.Any(None, cv.entity_id),
        vol.Optional(CONF_WEATHER_SENSORS): {vol.In(WEATHER_SENSOR_FIELDS): cv.entity_id},
        vol.Optional(CONF_OUTDOOR): vol.Any(None, cv.entity_id),
        vol.Optional(CONF_ROOM_SENSOR): vol.Any(None, cv.entity_id),
        vol.Optional(CONF_NAMES, default={}): {cv.entity_id: str},
        vol.Optional(CONF_THERMOSTAT, default=0): vol.All(int, vol.Range(min=0)),
        # An older panel doesn't send it: kept.
        vol.Optional(CONF_ALARMS): {cv.entity_id: ALARM_SETTINGS},
        # Each [lowest, highest] of what its ring sets; an older panel doesn't
        # send them: kept.
        vol.Optional(CONF_LIMITS): {cv.entity_id: {str: [vol.Any(None, bool, vol.Coerce(float))]}},
        vol.Optional(CONF_GLANCE_SETTINGS): dict,
        # The glance faces among the cards, by id. An older panel doesn't send
        # them: kept.
        vol.Optional(CONF_FACES): {cv.entity_id: dict},
        # The Focus card's settings; an older panel doesn't send them: kept.
        vol.Optional(CONF_FOCUS): dict,
        # Protocol 17's; an older panel doesn't send them: kept. A camera's name
        # left off; the notifications' sound; a new Settings PIN (None removes
        # it; never kept as it is) and whether Settings shows.
        vol.Optional(CONF_CAMERAS): {cv.entity_id: {vol.Optional("show_name"): bool}},
        vol.Optional(CONF_ALERT_SOUND): vol.In(SOUNDS),
        vol.Optional(CONF_SETTINGS_PIN): vol.Any(None, str),
        vol.Optional(CONF_SHOW_SETTINGS): bool,
        # Rooms on the dials (#26), by climate; an older panel doesn't send them: kept.
        vol.Optional(CONF_ROOMS): {
            cv.entity_id: [
                {
                    vol.Required("entity"): cv.entity_id,
                    vol.Optional("name", default=""): str,
                    vol.Optional("colour"): vol.All(int, vol.Range(min=0, max=2)),
                }
            ]
        },
    }
)
@websocket_api.require_admin
@callback
def ws_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A thermostat's cards and wake, as the options flow would save them,
    the cards' names, and where the thermostat's own card goes."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN or is_receiver(entry) or is_beacon_manager(entry):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No such thermostat")
        return
    own = {
        entity
        for entity in _thermostat(hass, entry)["own"]
        if entity.partition(".")[0] not in ("sensor", "binary_sensor", "weather")
    }
    entities = list(dict.fromkeys(msg[CONF_ENTITIES]))
    wrong = [
        e
        for e in entities
        if (e.partition(".")[0] not in DOMAINS and not faces.is_face(e) and not focus.is_focus(e)) or e in own
    ]
    if wrong:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Can't be a card: {', '.join(wrong)}")
        return
    if CONF_FACES in msg:
        try:
            face_settings = {
                k: faces.SCHEMA(v) for k, v in msg[CONF_FACES].items() if k in entities and faces.is_face(k)
            }
        except vol.Invalid as err:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"A glance face's settings: {err}")
            return
    else:
        face_settings = entry.options.get(CONF_FACES)
    if CONF_FOCUS in msg:
        try:
            focus_settings = focus.SCHEMA(msg[CONF_FOCUS])
        except vol.Invalid as err:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"The Focus card's settings: {err}")
            return
    else:
        focus_settings = entry.options.get(CONF_FOCUS)
    if msg.get(CONF_WEATHER) and not msg[CONF_WEATHER].startswith("weather."):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Not a weather entity")
        return
    for sensor in msg.get(CONF_WEATHER_SENSORS, {}).values():
        if not sensor.startswith("sensor."):
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Not a weather sensor")
            return
    for key in (CONF_OUTDOOR, CONF_ROOM_SENSOR):
        if msg.get(key) and not msg[key].startswith("sensor."):
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Not a sensor")
            return
    if CONF_GLANCE_SETTINGS in msg:
        try:
            glance_settings = glance.SCHEMA(msg[CONF_GLANCE_SETTINGS])
        except vol.Invalid as err:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"The glance's settings: {err}")
            return
    else:
        glance_settings = entry.options.get(CONF_GLANCE_SETTINGS)
    if CONF_SETTINGS_PIN not in msg:
        pin = entry.options.get(CONF_SETTINGS_PIN)
    elif msg[CONF_SETTINGS_PIN] is None:
        pin = None
    else:
        try:
            pin = cards.pin_record(msg[CONF_SETTINGS_PIN])
        except ValueError as err:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
            return
    device = msg.get(CONF_WAKE_DEVICE)
    options = options_from(
        {
            CONF_ENTITIES: entities,
            CONF_VISUAL_PACK: entry.options.get(CONF_VISUAL_PACK),
            CONF_WAKE: msg[CONF_WAKE],
            CONF_WAKE_DEVICE: device if device in entities else None,
            CONF_GLANCE: msg[CONF_GLANCE],
            # An older panel says only whether to glance: the rest kept.
            CONF_FAR: msg.get(CONF_FAR)
            or (FAR_GLANCE if msg[CONF_GLANCE] else FAR_DARK if presence(entry.options)[0] == FAR_DARK else FAR_WAKE),
            CONF_NEAR: msg.get(CONF_NEAR) or presence(entry.options)[1],
            CONF_CARD_IDLE: msg.get(CONF_CARD_IDLE) or entry.options.get(CONF_CARD_IDLE),
            # An older panel doesn't send it: kept.
            CONF_DIM_OFF: msg[CONF_DIM_OFF] if CONF_DIM_OFF in msg else entry.options.get(CONF_DIM_OFF, True),
            CONF_SHOW_THERMOSTAT: (
                msg[CONF_SHOW_THERMOSTAT]
                if CONF_SHOW_THERMOSTAT in msg
                else entry.options.get(CONF_SHOW_THERMOSTAT, True)
            ),
            # Older clients omit these display preferences: preserve the saved values.
            CONF_TEMPERATURE_DISPLAY: msg.get(
                CONF_TEMPERATURE_DISPLAY, entry.options.get(CONF_TEMPERATURE_DISPLAY, DEFAULT_TEMPERATURE_DISPLAY)
            ),
            CONF_SHOW_TIME_TO_TEMPERATURE: msg.get(
                CONF_SHOW_TIME_TO_TEMPERATURE, entry.options.get(CONF_SHOW_TIME_TO_TEMPERATURE, True)
            ),
            CONF_WEATHER: msg.get(CONF_WEATHER),
            CONF_WEATHER_SENSORS: msg.get(CONF_WEATHER_SENSORS, entry.options.get(CONF_WEATHER_SENSORS, {})),
            # An older panel doesn't send these: kept.
            CONF_OUTDOOR: msg[CONF_OUTDOOR] if CONF_OUTDOOR in msg else entry.options.get(CONF_OUTDOOR),
            CONF_ROOM_SENSOR: msg[CONF_ROOM_SENSOR] if CONF_ROOM_SENSOR in msg else entry.options.get(CONF_ROOM_SENSOR),
            CONF_THERMOSTAT: msg[CONF_THERMOSTAT],
            CONF_GLANCE_SETTINGS: glance_settings,
            CONF_FACES: face_settings,
            CONF_FOCUS: focus_settings,
            CONF_CAMERAS: msg[CONF_CAMERAS] if CONF_CAMERAS in msg else entry.options.get(CONF_CAMERAS),
            CONF_ALERT_SOUND: msg[CONF_ALERT_SOUND] if CONF_ALERT_SOUND in msg else entry.options.get(CONF_ALERT_SOUND),
            CONF_SETTINGS_PIN: pin,
            CONF_SHOW_SETTINGS: (
                msg[CONF_SHOW_SETTINGS] if CONF_SHOW_SETTINGS in msg else entry.options.get(CONF_SHOW_SETTINGS, True)
            ),
            CONF_ROOMS: msg[CONF_ROOMS] if CONF_ROOMS in msg else entry.options.get(CONF_ROOMS),
        },
        {k: v.strip()[:NAME_LENGTH] for k, v in msg[CONF_NAMES].items() if k in entities and v.strip()},
        alarm_settings(msg[CONF_ALARMS]) if CONF_ALARMS in msg else entry.options.get(CONF_ALARMS),
        msg[CONF_LIMITS] if CONF_LIMITS in msg else entry.options.get(CONF_LIMITS),
    )
    running = getattr(entry, "runtime_data", None) if entry.state is ConfigEntryState.LOADED else None
    reload_needed = bool(running and (
        entities != running.entities
        or options.get(CONF_WEATHER) != running.weather
        or options.get(CONF_WEATHER_SENSORS, {}) != running.feeds.weather_sensors
        or options.get(CONF_OUTDOOR) != running.feeds.thermometer
        or options.get(CONF_ROOM_SENSOR) != running.feeds.room
    ))
    configuration_chime.remember_save(hass, entry, options)
    hass.config_entries.async_update_entry(entry, options=options)
    lifecycle = _lifecycle(entry)
    lifecycle["reloading"] = lifecycle["reloading"] or reload_needed
    connection.send_result(msg["id"], {"options": options, **lifecycle})


def _loaded_runtime(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Return a loaded thermostat runtime, or send its lifecycle error."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    running = getattr(entry, "runtime_data", None) if entry and entry.state is ConfigEntryState.LOADED else None
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No such Nest")
        return None
    if running is None:
        detail = (
            "Plumage is applying saved settings. Wait for it to reconnect, then try again."
            if _lifecycle(entry)["reloading"]
            else "Plumage is not loaded for this Nest. Check its integration status."
        )
        connection.send_error(msg["id"], "not_loaded", detail)
        return None
    return running


def _running(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Validate Glance settings after the shared loaded-runtime check."""
    running = _loaded_runtime(hass, connection, msg)
    if running is None:
        return None
    if is_receiver(running.entry) or is_beacon_manager(running.entry):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "This receiver has no thermostat display.")
        return None
    try:
        glance.SCHEMA(msg["glance"])
    except vol.Invalid as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, f"The glance's settings: {err}")
        return None
    return running


@websocket_api.websocket_command(
    {
        vol.Required("type"): "plumage/glance_preview",
        vol.Required("entry_id"): str,
        vol.Required("glance"): dict,
        vol.Optional("night", default=False): bool,
        vol.Optional("weather"): vol.Any(None, cv.entity_id),
        vol.Optional(CONF_WEATHER_SENSORS): {vol.In(WEATHER_SENSOR_FIELDS): cv.entity_id},
        vol.Optional("entities"): [cv.entity_id],
    }
)
@websocket_api.require_admin
@callback
def ws_glance_preview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The glance as the Nest would get it now from the panel's settings
    (unsaved), each line in words for the preview, and whether it's night
    by those settings."""
    running = _running(hass, connection, msg)
    if running is None:
        return
    chosen = glance.settings(msg["glance"])
    weather = msg["weather"] if "weather" in msg else running.entry.options.get(CONF_WEATHER)
    entities = msg.get("entities") or running.entities
    night = msg["night"]
    nights = chosen["night"]
    layout = nights["layout"] if night else chosen["layout"]
    specs = glance.lines_for(nights["lines"] if night else chosen["lines"], layout, night)
    climate = _thermostat(hass, running.entry)["climate"]
    sources = running.glance_sources(chosen, weather, entities, weather_sensors=msg.get(CONF_WEATHER_SENSORS))
    shown, _ = running.glance_for(msg["glance"], night, weather, entities, weather_sensors=msg.get(CONF_WEATHER_SENSORS))
    connection.send_result(
        msg["id"],
        {
            "glance": shown,
            "lines": [sources.preview(spec, hass.states.get(climate) if climate else None) for spec in specs],
            "twelve": sources.twelve,
            "night_now": nights["mode"] != "off" and glance.is_night(hass, nights),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "plumage/glance_try",
        vol.Required("entry_id"): str,
        vol.Required("glance"): dict,
        vol.Optional("night", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_glance_try(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Shows the panel's glance (unsaved) on the Nest for 20 seconds."""
    running = _running(hass, connection, msg)
    if running is None:
        return
    await running.async_try_glance(msg["glance"], msg["night"])
    connection.send_result(msg["id"], {"protocol": running.protocol})
