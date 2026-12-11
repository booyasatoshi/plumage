"""Scoped compatibility for native iBeacon unavailable callbacks.

HA's fixed-address iBeacon consumer historically used the Bluetooth API's
connectable-only default while accepting advertisements from every scanner.
Keep its native callback and timing policy, changing only that consumer's
omitted connectability argument when the inspected implementation needs it.
"""

from __future__ import annotations

import ast
import asyncio
import importlib
import inspect
import logging
import textwrap

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.helpers.start import async_at_started

_LOGGER = logging.getLogger(__name__)


def _registration_mode(coordinator):
    """Recognize the native consumer/API pair; leave corrected cores alone."""
    try:
        function = coordinator.IBeaconCoordinator._async_update_ibeacon_with_unique_address
        tree = ast.parse(textwrap.dedent(inspect.getsource(function)))
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == "async_track_unavailable"
                 and isinstance(node.func.value, ast.Name) and node.func.value.id == "bluetooth"]
        if len(calls) != 1:
            return "unsupported"
        call = calls[0]
        if len(call.args) == 4 and not call.keywords:
            return "native" if isinstance(call.args[3], ast.Constant) and call.args[3].value is False else "unsupported"
        if len(call.args) != 3:
            return "unsupported"
        if call.keywords:
            return "native" if (len(call.keywords) == 1 and call.keywords[0].arg == "connectable"
                                and isinstance(call.keywords[0].value, ast.Constant)
                                and call.keywords[0].value.value is False) else "unsupported"
        parameters = list(inspect.signature(coordinator.bluetooth.async_track_unavailable).parameters.values())
        if ([parameter.name for parameter in parameters] != ["hass", "callback", "address", "connectable"]
                or any(parameter.kind is not inspect.Parameter.POSITIONAL_OR_KEYWORD for parameter in parameters)):
            return "unsupported"
        default = parameters[3].default
        return "native" if default is False else "required" if default is True else "unsupported"
    except (AttributeError, OSError, TypeError, ValueError, SyntaxError):
        return "unsupported"


def _inspect_native():
    coordinator = importlib.import_module("homeassistant.components.ibeacon.coordinator")
    return coordinator, _registration_mode(coordinator)


class _PassiveBluetoothProxy:
    """Delegate the native module, changing one omitted consumer argument."""

    def __init__(self, native):
        self._native = native

    def __getattr__(self, name):
        return getattr(self._native, name)

    def async_track_unavailable(self, hass, callback, address, connectable=False):
        return self._native.async_track_unavailable(hass, callback, address, connectable=connectable)


class IBeaconCompatibility:
    """One scoped reference and supported native-entry rebuild per fleet."""

    def __init__(self, hass):
        self.hass = hass
        self.mode = "unprepared"
        self.error = None
        self.applied = False
        self.ready = False
        self.reload_count = 0
        self._coordinator = None
        self._native = None
        self._proxy = None
        self._receivers = set()
        self._scanners = set()
        self._revision = 0
        self._rebuilt_revision = 0
        self._task = None
        self._started = False
        self._stopping = False
        self._start_cancel = None
        self._stop_cancel = None
        self._state_cancels = {}

    async def async_install(self):
        """Inspect source off-loop; installation starts with the first owner."""
        if self.mode != "unprepared":
            return
        self._coordinator, self.mode = await self.hass.async_add_executor_job(_inspect_native)
        self._native = self._coordinator.bluetooth
        self._proxy = _PassiveBluetoothProxy(self._native)
        self.ready = self.mode == "native"
        if self.mode == "unsupported":
            self.error = "This Home Assistant iBeacon callback implementation could not be validated for passive receivers. Native beacon forwarding is paused."
            _LOGGER.warning(self.error)

    @callback
    def receiver_started(self, receiver):
        self._receivers.add(receiver)
        if self.hass.is_stopping:
            self._stopping = True
            self.ready = False
            return
        if self.mode != "required":
            return
        self._stopping = False
        if not self.applied:
            if self._coordinator.bluetooth is not self._native:
                self.error = "Home Assistant's iBeacon Bluetooth reference changed unexpectedly. Native beacon forwarding is paused."
                self.ready = False
                return
            self._coordinator.bluetooth = self._proxy
            self.applied = True
            self.ready = False
            self._revision += 1
        if self._stop_cancel is None:
            self._stop_cancel = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._on_stop)
        if self._start_cancel is None:
            self._start_cancel = async_at_started(self.hass, self._after_started)

    @callback
    def scanner_ready(self, receiver):
        self._scanners.add(receiver)
        self._maybe_rebuild()

    @callback
    def _after_started(self, _hass):
        self._started = True
        self._maybe_rebuild()

    @callback
    def _entry_changed(self):
        self._maybe_rebuild()

    @callback
    def _maybe_rebuild(self):
        if (self.mode != "required" or self._stopping or not self._started
                or self.error or self._task is not None or self._revision == self._rebuilt_revision):
            return
        if self.applied:
            scanners = [receiver for receiver in self._scanners
                        if receiver in self._receivers and receiver._scanner is not None]
            if not scanners:
                return
            if not any(receiver.entry.state is ConfigEntryState.LOADED for receiver in scanners):
                for receiver in scanners:
                    entry = receiver.entry
                    if entry.entry_id not in self._state_cancels:
                        self._state_cancels[entry.entry_id] = entry.async_on_state_change(self._entry_changed)
                return
        self._task = self.hass.async_create_background_task(
            self._async_rebuild(), "plumage ibeacon callback compatibility", eager_start=False
        )

    async def _async_rebuild(self):
        # State-change callbacks iterate HA's listener list in place. Defer
        # removing our listeners until this non-eager task starts.
        self._clear_state_listeners()
        try:
            while not self._stopping and self._revision != self._rebuilt_revision:
                revision = self._revision
                entries = [entry for entry in self.hass.config_entries.async_entries("ibeacon")
                           if entry.source != "ignore" and entry.disabled_by is None
                           and entry.state is ConfigEntryState.LOADED]
                for entry in entries:
                    if not await self.hass.config_entries.async_reload(entry.entry_id):
                        raise RuntimeError("Native iBeacon entry reload did not complete")
                    self.reload_count += 1
                self._rebuilt_revision = revision
                self.ready = self.applied and revision == self._revision
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.error = "Home Assistant's native iBeacon callbacks could not be refreshed. Native beacon forwarding is paused. Review the iBeacon Tracker setup error and restart Home Assistant to retry."
            self.ready = False
            _LOGGER.warning("Native iBeacon callback refresh failed (%s)", type(error).__name__)
        finally:
            self._task = None

    @callback
    def receiver_stopped(self, receiver):
        self._receivers.discard(receiver)
        self._scanners.discard(receiver)
        if not self._receivers:
            self.close()

    @callback
    def _on_stop(self, _event):
        self._stop_cancel = None  # The one-time event listener already removed itself.
        self.close(stopping=True)

    @callback
    def _clear_state_listeners(self):
        for cancel in self._state_cancels.values():
            try:
                cancel()
            except ValueError:
                pass  # An unloaded entry may already have removed its listener.
        self._state_cancels.clear()

    @callback
    def close(self, stopping=False):
        """Restore only our owned reference, then rebuild through the public API."""
        self._stopping = stopping or self.hass.is_stopping
        self._clear_state_listeners()
        if self._start_cancel:
            self._start_cancel()
            self._start_cancel = None
        if self._stop_cancel:
            self._stop_cancel()
            self._stop_cancel = None
        if self.applied:
            if self._coordinator.bluetooth is self._proxy:
                self._coordinator.bluetooth = self._native
            self.applied = False
            self.ready = False
            self._revision += 1
        if self._stopping:
            if self._task:
                self._task.cancel()
        else:
            self._maybe_rebuild()

    def view(self):
        return {"mode": self.mode, "applied": self.applied, "ready": self.ready,
                "reload_pending": self.mode == "required" and self._revision != self._rebuilt_revision,
                "reload_count": self.reload_count, "error": self.error}
