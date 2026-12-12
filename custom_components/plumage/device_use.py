"""An explicit screen/use preference, separate from native heating controls."""

import json
import re
import time
from uuid import uuid4

from .const import (
    CONF_DEVICE_USE,
    CONF_SHOW_THERMOSTAT,
    DEVICE_USES,
    DEVICE_USE_CONTROLLER,
    DEVICE_USE_THERMOSTAT,
    DEVICE_USE_UNASSIGNED,
)

ACK_MAX_AGE_MS = 65_000
_ID = re.compile(r"[A-Za-z0-9_.:-]{1,64}\Z")
_BOOT = re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")


def selected_use(options):
    value = options.get(CONF_DEVICE_USE)
    return value if value in DEVICE_USES else DEVICE_USE_UNASSIGNED


def effective_use(options):
    """Old entries stay unchanged until a deliberate device-use selection."""
    return selected_use(options) if CONF_DEVICE_USE in options else "legacy"


def native_controls(options):
    """Whether Plumage offers native HVAC UI/room input, not whether it heats."""
    return effective_use(options) in ("legacy", DEVICE_USE_THERMOSTAT)


def show_own_card(options):
    return native_controls(options) and options.get(CONF_SHOW_THERMOSTAT, True) is not False


def apply_display_use(shown, options):
    """Preserve saved card/wake preferences; only the effective payload changes."""
    if CONF_DEVICE_USE in options:
        shown[CONF_DEVICE_USE] = selected_use(options)
    if not show_own_card(options):
        shown["show_thermostat"] = False
    if not native_controls(options) and shown.get("wake") == "thermostat":
        shown["wake"] = "chooser"
    if not native_controls(options):
        for key in ("thermostat_picture", "thermostat_name", "thermostat_limits", "thermostat_rooms"):
            shown.pop(key, None)


class DeviceUse:
    """Keep requested use and firmware-reported display policy distinct."""

    def __init__(self, entry):
        self.entry = entry
        self.controller_supported = False
        self.reported_use = None
        self._request_role = None
        self._request_id = None
        self._report = None
        self._received = None
        self._transport_age = 0
        self._retained = True
        self._connected = True
        self._retired_boots = set()
        self._unsubscribe = None

    async def async_start(self, hass, serial):
        from homeassistant.components import mqtt
        from .const import TOPIC_PREFIX

        self._unsubscribe = await mqtt.async_subscribe(hass, f"{TOPIC_PREFIX}/{serial}/ui/device_use", self._receive)

    def stop(self):
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None
        self._connected = False

    def connected(self, connected):
        self._connected = connected
        if connected:
            self._request_id = None
        self._retained = True

    def _intent(self, options=None):
        options = self.entry.options if options is None else options
        role = selected_use(options) if CONF_DEVICE_USE in options else None
        if role != self._request_role or role is not None and self._request_id is None:
            self._request_role = role
            self._request_id = uuid4().hex if role is not None else None

    def decorate(self, shown, options):
        self._intent(options)
        if self._request_id is not None:
            shown["device_use_request_id"] = self._request_id

    def configure(self, capabilities):
        capability = (capabilities or {}).get("device_use")
        self.controller_supported = bool(isinstance(capability, dict)
            and type(capability.get("schema")) is int and capability["schema"] == 1
            and capability.get("field") == CONF_DEVICE_USE and capability.get("persistent") is True
            and capability.get("controller_display") is True
            and capability.get("request_field") == "device_use_request_id" and capability.get("state_topic") == "ui/device_use"
            and isinstance(capability.get("values"), list) and all(value in capability["values"] for value in DEVICE_USES))

    def _receive(self, message):
        if not isinstance(message.payload, (str, bytes)) or len(message.payload) > 2048:
            return
        try:
            state = json.loads(message.payload)
        except (ValueError, TypeError):
            return
        if (not isinstance(state, dict) or type(state.get("schema")) is not int or state["schema"] != 1
                or not all(key in state for key in ("device_use", "boot_id", "revision", "request_id", "published_at_ms", "backplate_attached", "off_base_warning"))
                or state.get(CONF_DEVICE_USE) not in DEVICE_USES
                or not isinstance(state.get("boot_id"), str) or not _BOOT.fullmatch(state["boot_id"])
                or type(state.get("revision")) is not int or not 0 <= state["revision"] < 2**64
                or state.get("request_id") is not None and (not isinstance(state.get("request_id"), str) or not _ID.fullmatch(state["request_id"]))
                or type(state.get("published_at_ms")) is not int or not 1_577_836_800_000 <= state["published_at_ms"] <= 2**53 - 1
                or state["published_at_ms"] > time.time() * 1000 + 2000
                or state.get("backplate_attached") is not None and type(state.get("backplate_attached")) is not bool
                or state.get("off_base_warning") not in ("none", "native", "suppressed")
                or state["boot_id"] in self._retired_boots):
            return
        previous = self._report
        if previous and previous["boot_id"] == state["boot_id"] and (state["revision"] < previous["revision"]
                or state["revision"] == previous["revision"] and state["published_at_ms"] < previous["published_at_ms"]):
            return
        if previous and previous["boot_id"] != state["boot_id"]:
            self._retired_boots.add(previous["boot_id"])
            if len(self._retired_boots) > 4:
                self._retired_boots.pop()
        self._report = {key: state[key] for key in (CONF_DEVICE_USE, "boot_id", "revision", "request_id", "published_at_ms", "backplate_attached", "off_base_warning")}
        self.reported_use = state[CONF_DEVICE_USE]
        self._received = time.monotonic()
        self._transport_age = time.time() * 1000 - state["published_at_ms"]
        self._retained = message.retain

    def view(self):
        options = self.entry.options
        self._intent(options)
        selected, effective = selected_use(options), effective_use(options)
        age = max(0, self._transport_age) + (time.monotonic() - self._received) * 1000 if self._received is not None else None
        fresh = bool(self._report and self._connected and not self._retained and -2000 <= self._transport_age
                     and age is not None and age <= ACK_MAX_AGE_MS)
        matched = bool(fresh and self.controller_supported and self._request_id is not None
                       and self._report["request_id"] == self._request_id and self.reported_use == selected)
        status = ("legacy_unassigned" if effective == "legacy" else
                  "unassigned" if selected == DEVICE_USE_UNASSIGNED else
                  "unsupported" if selected == DEVICE_USE_CONTROLLER and not self.controller_supported else
                  "applied" if matched else "waiting_for_report")
        return {"selected": selected, "effective": effective, "legacy_behavior": effective == "legacy",
                "controller_supported": self.controller_supported, "reported_use": self.reported_use,
                "ack_current": matched, "ack_age_s": age / 1000 if age is not None else None,
                "backplate_attached": self._report["backplate_attached"] if self._report else None,
                "off_base_warning": self._report["off_base_warning"] if self._report else None,
                "off_base_warning_suppressed": bool(matched and self._report["backplate_attached"] is False
                    and self._report["off_base_warning"] == "suppressed") if matched else None,
                "status": status, "native_controls": native_controls(options), "own_card": show_own_card(options),
                "room_feed": native_controls(options), "native_hvac_changed": False,
                "scope": "display_and_home_assistant"}
