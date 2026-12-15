"""Setting Plumage up: which thermostat, and which devices it shows."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector
from homeassistant.helpers.service_info.mqtt import MqttServiceInfo

from . import cards, faces
from .beacons import HCI_RSSI_SOURCE, RECEIVER_TYPE, _ADDRESS
from .beacon_service import ROLE as BEACON_ROLE, TITLE as BEACON_TITLE, UNIQUE_ID as BEACON_UNIQUE_ID, is_beacon_manager
from .const import (
    CONF_ALARMS,
    CONF_ALERT_SOUND,
    CONF_CAMERAS,
    CONF_CARD_IDLE,
    CONF_DIM_OFF,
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
    DEFAULT_VISUAL_PACK,
    DEFAULT_TEMPERATURE_DISPLAY,
    DOCS,
    DOMAIN,
    DOMAINS,
    FAR_GLANCE,
    FOCUS_DOMAIN,
    SOUNDS,
    TEMPERATURE_DISPLAYS,
    TOPIC_PREFIX,
    WAKE_CHOOSER,
    presence,
)


def thermostats(hass: HomeAssistant) -> dict[str, dr.DeviceEntry]:
    """Nests running Thaw that Home Assistant knows, by serial: the devices
    nestlocal announces over MQTT discovery."""
    found = {}
    devices = dr.async_get(hass)
    for mqtt_entry in hass.config_entries.async_entries("mqtt"):
        for device in dr.async_entries_for_config_entry(devices, mqtt_entry.entry_id):
            # An identifier is (domain, id), or longer for some integrations.
            for identifier in device.identifiers:
                if len(identifier) >= 2 and identifier[0] == "mqtt" and str(identifier[1]).startswith("nestlocal_"):
                    serial = device.serial_number or str(identifier[1]).removeprefix("nestlocal_").upper()
                    found[serial] = device
    return found


def _own_entities(hass: HomeAssistant, serial: str) -> list[str]:
    """The thermostat's own entities: not offered as other thermostats."""
    device = thermostats(hass).get(serial)
    if device is None:
        return []
    return [
        e.entity_id
        for e in er.async_entries_for_device(er.async_get(hass), device.id)
        if e.domain not in ("sensor", "binary_sensor")
    ]


def _cards_schema(hass: HomeAssistant, serial: str, current: dict[str, Any]) -> vol.Schema:
    """Pick initial cards; all later configuration lives in the Plumage panel."""
    devices = selector.EntitySelector(
        selector.EntitySelectorConfig(
            domain=DOMAINS, multiple=True, reorder=True, exclude_entities=_own_entities(hass, serial)
        )
    )
    picked = [e for e in current.get(CONF_ENTITIES, []) if not faces.is_ours(e)]
    return vol.Schema({vol.Optional(CONF_ENTITIES, description={"suggested_value": picked}): devices})


def options_from(
    user_input: dict[str, Any],
    names: dict[str, str] | None = None,
    alarms: dict[str, Any] | None = None,
    limits: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The entry's options from the form's (or the panel's) answers, and
    the cards' names on the Nest, alarms' settings and rings' limits: only
    for cards still shown. The thermostat's place is kept within the cards."""
    options = {
        CONF_ENTITIES: list(user_input.get(CONF_ENTITIES) or []),
        CONF_WAKE: user_input.get(CONF_WAKE, WAKE_CHOOSER),
    }
    if isinstance(user_input.get(CONF_VISUAL_PACK), str):
        options[CONF_VISUAL_PACK] = user_input[CONF_VISUAL_PACK]
    if user_input.get(CONF_WAKE_DEVICE):
        options[CONF_WAKE_DEVICE] = user_input[CONF_WAKE_DEVICE]
    far, near, idle = presence(user_input)
    options[CONF_FAR], options[CONF_NEAR] = far, near
    if far == FAR_GLANCE:
        options[CONF_GLANCE] = True
    if user_input.get(CONF_CARD_IDLE):
        options[CONF_CARD_IDLE] = max(5, min(600, int(idle)))
    if user_input.get(CONF_DIM_OFF) is False:
        options[CONF_DIM_OFF] = False
    if user_input.get(CONF_SHOW_THERMOSTAT) is False:
        options[CONF_SHOW_THERMOSTAT] = False
    if CONF_TEMPERATURE_DISPLAY in user_input:
        temperature_display = vol.In(TEMPERATURE_DISPLAYS)(user_input[CONF_TEMPERATURE_DISPLAY])
        if temperature_display != DEFAULT_TEMPERATURE_DISPLAY:
            options[CONF_TEMPERATURE_DISPLAY] = temperature_display
    if CONF_SHOW_TIME_TO_TEMPERATURE in user_input:
        show_time = vol.Schema(bool)(user_input[CONF_SHOW_TIME_TO_TEMPERATURE])
        if not show_time:
            options[CONF_SHOW_TIME_TO_TEMPERATURE] = False
    for key in (CONF_WEATHER, CONF_OUTDOOR, CONF_ROOM_SENSOR, CONF_GLANCE_SETTINGS):
        if user_input.get(key):
            options[key] = user_input[key]
    observations = user_input.get(CONF_WEATHER_SENSORS) or {}
    chosen_weather = {
        key: value for key in WEATHER_SENSOR_FIELDS
        if isinstance(value := user_input.get(f"weather_sensor_{key}", observations.get(key)), str)
        and value.startswith("sensor.")
    }
    if chosen_weather:
        options[CONF_WEATHER_SENSORS] = chosen_weather
    place = user_input.get(CONF_THERMOSTAT)
    if isinstance(place, int) and place > 0:
        options[CONF_THERMOSTAT] = min(place, len(options[CONF_ENTITIES]))
    names = {k: v for k, v in (names or {}).items() if k in options[CONF_ENTITIES] and v}
    if names:
        options[CONF_NAMES] = names
    alarms = {k: v for k, v in (alarms or {}).items() if k in options[CONF_ENTITIES] and v}
    if alarms:
        options[CONF_ALARMS] = alarms
    kept = {k: v for k, v in (user_input.get(CONF_FACES) or {}).items() if k in options[CONF_ENTITIES]}
    if kept:
        options[CONF_FACES] = kept
    # The Focus card's settings, while it's among the cards.
    if user_input.get(CONF_FOCUS) and any(str(e).startswith(f"{FOCUS_DOMAIN}.") for e in options[CONF_ENTITIES]):
        options[CONF_FOCUS] = user_input[CONF_FOCUS]
    limits = cards.limit_settings(limits, options[CONF_ENTITIES])
    if limits:
        options[CONF_LIMITS] = limits
    # Protocol 17's: cameras' names left off, the notifications' sound, the
    # Settings PIN (only ever as its salted hash) and Settings hidden.
    cameras = cards.camera_settings(user_input.get(CONF_CAMERAS), options[CONF_ENTITIES])
    if cameras:
        options[CONF_CAMERAS] = cameras
    if user_input.get(CONF_ALERT_SOUND) in SOUNDS and user_input[CONF_ALERT_SOUND] != "chime":
        options[CONF_ALERT_SOUND] = user_input[CONF_ALERT_SOUND]
    if pin := cards.settings_lock(user_input.get(CONF_SETTINGS_PIN)):
        options[CONF_SETTINGS_PIN] = pin
    if user_input.get(CONF_SHOW_SETTINGS) is False:
        options[CONF_SHOW_SETTINGS] = False
    # Rooms on the dials (#26), for climates still among the cards and the
    # Nest's own card.
    if rooms := cards.room_settings(user_input.get(CONF_ROOMS), options[CONF_ENTITIES]):
        options[CONF_ROOMS] = rooms
    return options


def with_faces(picked: list[str], before: list[str]) -> list[str]:
    """The devices picked in the options flow, with the glance faces (and
    the Focus card) that were among the cards back where they were."""
    out = [e for e in picked if not faces.is_ours(e)]
    for place, entity in enumerate(before):
        if faces.is_ours(entity):
            out.insert(min(place, len(out)), entity)
    return out


def _title(hass: HomeAssistant, serial: str) -> str:
    device = thermostats(hass).get(serial)
    name = device and (device.name_by_user or device.name)
    return name or "Nest Thermostat"


class PlumageConfigFlow(ConfigFlow, domain=DOMAIN):
    """A Nest found over MQTT or chosen from the list, then its devices."""

    VERSION = 1

    def __init__(self) -> None:
        self._serial: str | None = None

    async def async_step_mqtt(self, discovery_info: MqttServiceInfo) -> ConfigFlowResult:
        """A Nest running Thaw came online: nestlocal/<serial>/availability."""
        parts = discovery_info.topic.split("/")
        if len(parts) != 3 or parts[0] != TOPIC_PREFIX or not parts[1]:
            return self.async_abort(reason="not_plumage")
        self._serial = parts[1]
        from . import removal
        await removal.async_initialize(self.hass)
        if removal.is_removed(self.hass, self._serial):
            return self.async_abort(reason="thermostat_removed")
        from .usb_install import DATA
        installer = self.hass.data.get(DATA)
        if installer and installer.pending_serial(self._serial):
            return self.async_abort(reason="usb_install_in_progress")
        await self.async_set_unique_id(self._serial)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": _title(self.hass, self._serial)}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return await self.async_step_cards()
        return self.async_show_form(step_id="confirm", description_placeholders={"serial": self._serial or ""})

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        configured = {entry.unique_id for entry in self._async_current_entries()}
        choices = {serial: _title(self.hass, serial) for serial in thermostats(self.hass) if serial not in configured}
        choices["@usb_install"] = "Set up a Nest over USB"
        choices["@ble_receiver"] = "Add a Google Wifi Bluetooth receiver"
        if not any(is_beacon_manager(entry) for entry in self._async_current_entries()):
            choices["@beacons"] = BEACON_TITLE
        if user_input is not None:
            if user_input[CONF_SERIAL] == "@usb_install":
                return await self.async_step_usb_install()
            if user_input[CONF_SERIAL] == "@beacons":
                return await self.async_step_beacons()
            if user_input[CONF_SERIAL] == "@ble_receiver":
                return await self.async_step_receiver()
            self._serial = user_input[CONF_SERIAL]
            # Chosen by hand while its discovery waits: this one goes ahead.
            await self.async_set_unique_id(self._serial, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return await self.async_step_cards()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SERIAL): vol.In(choices),
                }
            ),
            description_placeholders={"docs": DOCS},
        )

    async def async_step_usb_install(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Open the shared browser wizard before a thermostat exists."""
        if user_input is not None:
            return self.async_abort(reason="usb_install_opened")
        from . import panel
        from homeassistant.loader import async_get_integration
        from homeassistant.setup import async_setup_component
        if DOMAIN not in self.hass.config.components:
            await async_setup_component(self.hass, DOMAIN, {})
        integration = await async_get_integration(self.hass, DOMAIN)
        await panel.async_show(self.hass, str(integration.version or ""))
        return self.async_show_form(
            step_id="usb_install", data_schema=vol.Schema({}),
            description_placeholders={"installer": "/plumage?install=usb"},
        )

    async def async_step_usb(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Enroll only the freshly reporting unit from a verified USB session."""
        from .usb_install import DATA
        manager = self.hass.data.get(DATA)
        session = manager.verified_session(user_input.get("session_id", "")) if manager and isinstance(user_input, dict) else None
        if session is None or session.serial is None:
            return self.async_abort(reason="usb_install_not_verified")
        self._serial = session.serial
        await self.async_set_unique_id(self._serial, raise_on_progress=False)
        self._abort_if_unique_id_configured()
        from . import placement
        location = placement.selected(self.hass, session.area_id) if getattr(session, "area_id", None) else None
        return self.async_create_entry(
            title=location["name"] if location else _title(self.hass, self._serial),
            data={CONF_SERIAL: self._serial, **({placement.INITIAL_PLACEMENT: location} if location else {})},
            options=options_from({CONF_VISUAL_PACK: DEFAULT_VISUAL_PACK}),
        )

    async def async_step_import(self, user_input: dict[str, Any]) -> ConfigFlowResult:
        if user_input.get("entry_role") != BEACON_ROLE:
            return self.async_abort(reason="not_plumage")
        return await self.async_step_beacons()

    async def async_step_beacons(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(BEACON_UNIQUE_ID)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=BEACON_TITLE, data={"entry_role": BEACON_ROLE})

    async def async_step_receiver(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Explicitly enroll a physical Google Wifi receiver, not nearby tags."""
        errors = {}
        if user_input is not None:
            source = user_input["source"].strip().upper()
            title = user_input["name"].strip()[:72]
            if not _ADDRESS.fullmatch(source) or source in ("00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF"):
                errors["source"] = "invalid_bluetooth_address"
            elif not title:
                errors["name"] = "name_required"
            elif any(entry.data.get("source") == source for entry in self._async_current_entries()):
                return self.async_abort(reason="already_configured")
            else:
                receiver_id = f"google_wifi_{source.replace(':', '').lower()}"
                await self.async_set_unique_id(f"ble_receiver:{receiver_id}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=title, data={
                    "receiver_type": RECEIVER_TYPE, "receiver_id": receiver_id,
                    "source": source, "rssi_source": HCI_RSSI_SOURCE,
                })
        return self.async_show_form(
            step_id="receiver", data_schema=vol.Schema({
                vol.Required("name", default=(user_input or {}).get("name", "Google Wifi BLE")): str,
                vol.Required("source", default=(user_input or {}).get("source", "")): str,
            }), errors=errors,
        )

    async def async_step_cards(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        assert self._serial is not None
        if user_input is not None:
            return self.async_create_entry(
                title=_title(self.hass, self._serial),
                data={CONF_SERIAL: self._serial},
                options=options_from({CONF_VISUAL_PACK: DEFAULT_VISUAL_PACK, **user_input}),
            )
        return self.async_show_form(
            step_id="cards",
            data_schema=_cards_schema(self.hass, self._serial, {}),
            description_placeholders={"docs": DOCS},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PlumageOptionsFlow()


class PlumageOptionsFlow(OptionsFlow):
    """Point every configuration entry back to the same device editor."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=dict(self.config_entry.options))
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({}),
            description_placeholders={
                "name": self.config_entry.title,
                "panel": f"/plumage?entry={self.config_entry.entry_id}",
                "beacons": f"/plumage?entry={self.config_entry.entry_id}&tab=device&section=beacons",
            },
        )
