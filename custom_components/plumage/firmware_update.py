"""Observed Thaw update progress and its MQTT receipt history.

The firmware owns installation and the existing MQTT update entity. This feed
only reads its status for Plumage; it never starts or estimates an update.
"""

from __future__ import annotations

import json
import math
import time
from typing import Any

from homeassistant.components import mqtt
from homeassistant.core import callback

from .const import TOPIC_PREFIX

PHASES = {
    "idle", "downloading", "verifying", "installing", "restarting",
    "complete", "error", "interrupted",
}
MAX_MESSAGE = 16 * 1024


def _json(message: mqtt.ReceiveMessage) -> dict[str, Any] | None:
    if not message.payload or len(message.payload) > MAX_MESSAGE:
        return None
    try:
        value = json.loads(message.payload)
    except (TypeError, ValueError, RecursionError):
        return None
    return value if isinstance(value, dict) else None


def _bytes(value: Any) -> int | None:
    return value if type(value) is int and 0 <= value <= 2**64 - 1 else None


def _timestamp(value: Any) -> float | int | None:
    if type(value) not in (int, float):
        return None
    return value if 0 < value < 10**12 and math.isfinite(value) else None


def _text(value: Any, maximum: int) -> str | None:
    return value[:maximum] if isinstance(value, str) and value else None


class FirmwareUpdate:
    """Read-only status; retained reports remain distinct from live receipts."""

    def __init__(self, hass, serial: str) -> None:
        self.hass = hass
        self.base = f"{TOPIC_PREFIX}/{serial}"
        self.standard: dict[str, Any] = {}
        self.progress: dict[str, Any] = {}
        self._unsubscribe: list[Any] = []
        self._online: bool | None = None
        self._availability_retained = False
        self._broker_connected = True
        self._retained = False
        self._received_at: float | None = None
        self._received_mono: float | None = None
        self._last_contact_at: float | None = None
        self._last_contact_mono: float | None = None
        self._standard_retained = True
        self._standard_received_at: float | None = None
        self._standard_received_mono: float | None = None

    async def async_start(self) -> None:
        for suffix, handler in (
            ("update", self._standard),
            ("update/progress", self._progress),
            ("availability", self._availability),
        ):
            self._unsubscribe.append(await mqtt.async_subscribe(self.hass, f"{self.base}/{suffix}", handler, qos=1))

    @callback
    def stop(self) -> None:
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe.clear()

    @callback
    def connected(self, connected: bool) -> None:
        self._broker_connected = connected
        if not connected:
            self._retained = True
            self._standard_retained = True

    @callback
    def contact(self, message: mqtt.ReceiveMessage) -> None:
        """A live state/progress packet is a receipt, not a future guarantee."""
        if not message.retain:
            self._last_contact_at, self._last_contact_mono = time.time(), time.monotonic()
            self._online = True
            self._availability_retained = False

    @callback
    def _standard(self, message: mqtt.ReceiveMessage) -> None:
        report = _json(message)
        if report is None:
            return
        self.standard = {
            key: _text(report.get(key), maximum)
            for key, maximum in (("installed_version", 128), ("latest_version", 128), ("release_url", 2048))
        }
        self.standard["in_progress"] = report.get("in_progress") if type(report.get("in_progress")) is bool else None
        self._standard_retained = message.retain
        self._standard_received_at, self._standard_received_mono = time.time(), time.monotonic()
        if not self.progress:
            self._received_at, self._received_mono = time.time(), time.monotonic()
            self._retained = message.retain
        self.contact(message)

    @callback
    def _progress(self, message: mqtt.ReceiveMessage) -> None:
        report = _json(message)
        if report is None or not isinstance(report.get("phase"), str) or report["phase"] not in PHASES:
            return
        received, total = _bytes(report.get("bytes_received")), _bytes(report.get("total_bytes"))
        if received is None:
            return
        percentage = 100 * received / total if total and received <= total else None
        self.progress = {
            "phase": report["phase"], "bytes_received": received, "total_bytes": total,
            "download_percent": percentage,
            "updated_at": _timestamp(report.get("updated_at")),
            "reported_at": _timestamp(report.get("reported_at")),
            "started_at": _timestamp(report.get("started_at")),
            "target_version": _text(report.get("target_version"), 128),
            "detail": _text(report.get("detail"), 1024),
        }
        self._received_at, self._received_mono = time.time(), time.monotonic()
        self._retained = message.retain
        self.contact(message)

    @callback
    def _availability(self, message: mqtt.ReceiveMessage) -> None:
        payload = message.payload.decode("utf-8", errors="replace") if isinstance(message.payload, bytes) else message.payload
        if payload not in ("online", "offline"):
            return
        self._online = payload == "online"
        self._availability_retained = message.retain
        if self._online:
            self.contact(message)

    def view(self) -> dict[str, Any]:
        now, monotonic = time.time(), time.monotonic()
        updated = self.progress.get("updated_at")
        published = self.progress.get("reported_at")
        # A future device clock cannot prove that an old report is current.
        progress_age = max(0.0, now - updated) if updated is not None and updated <= now + 5 else None
        return {
            **self.standard, **self.progress,
            "reported": bool(self.standard or self.progress),
            "progress_supported": bool(self.progress),
            "received_at": self._received_at, "last_contact_at": self._last_contact_at,
            "standard_received_at": self._standard_received_at,
            "standard_retained": self._standard_retained,
            "standard_age": max(0.0, monotonic - self._standard_received_mono) if self._standard_received_mono is not None else None,
            "report_age": max(0.0, monotonic - self._received_mono) if self._received_mono is not None else None,
            "progress_age": progress_age,
            "publication_age": max(0.0, now - published) if published is not None and published <= now + 5 else None,
            "contact_age": max(0.0, monotonic - self._last_contact_mono) if self._last_contact_mono is not None else None,
            "online": self._online, "availability_retained": self._availability_retained,
            "broker_connected": self._broker_connected,
            "progress_retained": self._retained,
            "historical": bool(self.standard or self.progress) and (self._retained or not self._broker_connected or self._online is False),
        }
