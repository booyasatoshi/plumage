"""Bounded confirmations for intentional configuration application.

Pending saves survive an entry reload, but never a Home Assistant restart or a
long offline interval. Background sensor updates create no pending action.
"""
from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass, field
import hashlib
import json
import logging
import re
import time
from typing import Any, Callable
import uuid

from homeassistant.components import mqtt

from .const import TOPIC_PREFIX

_KEY = "plumage_configuration_chimes"
_SEND_KEY = "plumage_configuration_chime_sends"
_TTL = 120
_MIN_INTERVAL = 2.05
_ACTION_ID = re.compile(r"[A-Za-z0-9_.:-]{1,64}\Z", re.ASCII)
_LOGGER = logging.getLogger(__name__)


@dataclass
class _Pending:
    created: float
    fingerprint: str
    action_id: str
    published: bool = False
    sending: bool = False


@dataclass
class _Sends:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    ids: deque[str] = field(default_factory=lambda: deque(maxlen=64))
    last: float | None = None


def _fingerprint(options) -> str:
    return hashlib.sha256(json.dumps(dict(options), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _supported(capabilities) -> bool:
    capability = capabilities.get("configuration_chime") if isinstance(capabilities, dict) else None
    return (
        isinstance(capability, dict)
        and type(capability.get("schema")) is int
        and capability["schema"] == 1
        and capability.get("command") == "configuration_applied"
    )


def remember_save(hass, entry, options) -> None:
    """Remember only an intentional, changed save; retain hashes, not options."""
    if dict(options) == dict(entry.options):
        return
    pending = hass.data.setdefault(_KEY, {})
    now = time.monotonic()
    for key, value in list(pending.items()):
        if now - value.created > _TTL:
            pending.pop(key, None)
    if entry.entry_id not in pending and len(pending) >= 32:
        pending.pop(next(iter(pending)))
    pending[entry.entry_id] = _Pending(now, _fingerprint(options), uuid.uuid4().hex)


async def send(
    hass, serial: str, capabilities, action_id: str, *,
    expires_at: float | None = None, eligible: Callable[[], bool] | None = None,
) -> bool:
    """Publish one deduplicated, nonretained sound request when supported.

    The same ID is reused after an uncertain publication failure, allowing the
    device to deduplicate QoS retries. Separate actions do not collide with the
    device's short sound cooldown.
    """
    if not _supported(capabilities) or not isinstance(action_id, str) or not _ACTION_ID.fullmatch(action_id):
        return False
    sends = hass.data.setdefault(_SEND_KEY, {})
    if serial not in sends:
        if len(sends) >= 32:
            idle = next((key for key, value in sends.items() if not value.lock.locked()), None)
            if idle is None:
                return False
            sends.pop(idle)
        sends[serial] = _Sends()
    state = sends[serial]
    async with state.lock:
        if action_id in state.ids:
            return True
        if state.last is not None:
            delay = _MIN_INTERVAL - (time.monotonic() - state.last)
            if delay > 0:
                await asyncio.sleep(delay)
        if (expires_at is not None and time.monotonic() > expires_at) or (eligible is not None and not eligible()):
            return False
        try:
            await mqtt.async_publish(
                hass, f"{TOPIC_PREFIX}/{serial}/set/configuration_applied",
                json.dumps({"id": action_id}, separators=(",", ":")), qos=1, retain=False,
            )
        except Exception:  # A sound must not turn an applied configuration into a failure.
            _LOGGER.warning("Configuration confirmation could not be published")
            return False
        state.ids.append(action_id)
        state.last = time.monotonic()
        return True


async def _flush(hass, entry, serial: str, capabilities) -> None:
    pending = hass.data.get(_KEY, {})
    action = pending.get(entry.entry_id)
    if action is None:
        return
    if time.monotonic() - action.created > _TTL:
        pending.pop(entry.entry_id, None)
        return
    if not action.published or action.sending or action.fingerprint != _fingerprint(entry.options):
        return
    # Missing capabilities are common during entry setup. Keep the publication
    # receipt until the retained roster arrives instead of consuming the save.
    if not _supported(capabilities):
        return
    action.sending = True
    try:
        confirmed = await send(
            hass, serial, capabilities, action.action_id,
            expires_at=action.created + _TTL,
            eligible=lambda: pending.get(entry.entry_id) is action and action.fingerprint == _fingerprint(entry.options),
        )
        if confirmed and pending.get(entry.entry_id) is action:
            pending.pop(entry.entry_id, None)
    finally:
        action.sending = False


async def published(hass, entry, serial: str, capabilities, options: dict[str, Any]) -> None:
    """Record the exact options whose card/catalog publication completed."""
    action = hass.data.get(_KEY, {}).get(entry.entry_id)
    if action is not None and action.fingerprint == _fingerprint(options) == _fingerprint(entry.options):
        action.published = True
    await _flush(hass, entry, serial, capabilities)


async def capabilities_received(hass, entry, serial: str, capabilities) -> None:
    """Complete a previously published save when its capability roster arrives."""
    await _flush(hass, entry, serial, capabilities)
