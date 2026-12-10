"""Versioned controller artwork delivered through the local MQTT connection.

The device validates the complete pack before durably installing it. A desired
selection is configuration; only the device's acknowledgement is active state.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
from collections import deque
from pathlib import Path
import re
from typing import Any
import uuid
from dataclasses import dataclass

from homeassistant.components import mqtt
from homeassistant.core import callback

from .const import CONF_VISUAL_PACK, TOPIC_PREFIX
from .configuration_chime import send as send_configuration_chime
from .visual_pack_format import API, CHUNK_BYTES, MAX_BYTES, MAX_CATALOG_BYTES, MAX_PACKS, validate_definition

ACK_SECONDS = 5
ATTEMPTS = 3
DIRECTORY = Path(__file__).parent / "frontend" / "visual-packs"
_FILENAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,79}\Z")


@dataclass(frozen=True)
class Pack:
    """One immutable on-disk definition, hashed over its exact UTF-8 bytes."""

    id: str
    name: str
    version: str
    sha256: str
    filename: str
    data: bytes

    def descriptor(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "version": self.version,
            "sha256": self.sha256, "api": API, "bytes": len(self.data),
            "url": f"/plumage_static/visual-packs/{self.filename}?sha256={self.sha256}",
        }


def load_catalog(directory: Path = DIRECTORY) -> tuple[dict[str, Pack], list[str]]:
    """Discover content without a firmware preset list or executable imports."""
    packs: dict[str, Pack] = {}
    errors: list[str] = []
    total = 0
    root = directory.resolve()
    try:
        files = sorted(directory.glob("*.json"))
    except OSError as error:
        return {}, [f"Cannot read visual pack catalog: {error.strerror}"]
    for path in files[:MAX_PACKS]:
        try:
            if not _FILENAME.fullmatch(path.stem) or not path.resolve().is_relative_to(root):
                raise ValueError("invalid pack filename")
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("pack exceeds 1 MiB")
            data = path.read_bytes()
            if len(data) > MAX_BYTES or total + len(data) > MAX_CATALOG_BYTES:
                raise ValueError("catalog exceeds its storage bound")
            definition = validate_definition(data)
            pack_id, name, version = definition["id"], definition["name"], definition["version"]
            if pack_id in packs:
                raise ValueError("duplicate pack id")
            packs[pack_id] = Pack(pack_id, name, version, hashlib.sha256(data).hexdigest(), path.name, data)
            total += len(data)
        except (OSError, ValueError, TypeError, UnicodeError) as error:
            errors.append(f"{path.name}: {error}")
    if len(files) > MAX_PACKS:
        errors.append(f"Only the first {MAX_PACKS} pack files are loaded")
    return packs, errors


class VisualPacks:
    """One bounded, acknowledged installation at a time for one thermostat."""

    def __init__(self, hass, entry) -> None:
        self.hass = hass
        self.entry = entry
        self.base = f"{TOPIC_PREFIX}/{entry.data['serial']}"
        self.catalog: dict[str, Pack] = {}
        self.catalog_errors: list[str] = []
        self.capabilities: dict[str, Any] = {}
        self.reported: dict[str, Any] = {}
        self.error: str | None = None
        self.state = "unreported"
        self._task: asyncio.Task | None = None
        self._unsubscribe = None
        self._acks: asyncio.Queue = asyncio.Queue(maxsize=32)
        self._stopped = False
        self._connected = True
        self._confirmed = False
        self._pending_job: str | None = None
        self._pending_accepts = None
        self._retired_jobs: deque[str] = deque(maxlen=16)

    async def async_start(self) -> None:
        self.catalog, self.catalog_errors = await self.hass.async_add_executor_job(load_catalog)
        self._unsubscribe = await mqtt.async_subscribe(
            self.hass, f"{self.base}/ui/visual_pack", self._receive, qos=1,
        )

    @property
    def supported(self) -> bool:
        return (
            self.capabilities.get("visual_packs") is True
            and type(self.capabilities.get("renderer_api")) is int
            and self.capabilities["renderer_api"] == API
        )

    @callback
    def configure(self, capabilities: dict[str, Any] | None) -> None:
        self.capabilities = capabilities or {}
        # Capabilities are reannounced after a device restart, even when their
        # content is unchanged. Resume with a fresh status request/session.
        self._confirmed = False
        if self._pending_job is not None:
            self._retired_jobs.append(self._pending_job)
        self._pending_job, self._pending_accepts = None, None
        if self._task is not None:
            self._task.cancel()
            self._task = None
        if self.supported:
            self.state = "checking"
            self.schedule()
        else:
            self.state = "unsupported"
            self.error = None

    @callback
    def connected(self, connected: bool) -> None:
        self._connected = connected
        self._confirmed = False
        if self._pending_job is not None:
            self._retired_jobs.append(self._pending_job)
        self._pending_job, self._pending_accepts = None, None
        if self._task is not None:
            self._task.cancel()
            self._task = None
        if connected:
            self.schedule()
        else:
            self.state = "disconnected"

    @callback
    def schedule(self) -> None:
        if self._stopped or not self._connected or not self.supported:
            return
        if self._task is None or self._task.done():
            self._task = self.hass.async_create_task(self._reconcile())

    @callback
    def stop(self) -> None:
        self._stopped = True
        if self._task is not None:
            self._task.cancel()
        if self._unsubscribe is not None:
            self._unsubscribe()

    @callback
    def _receive(self, message: mqtt.ReceiveMessage) -> None:
        if len(message.payload) > 32 * 1024:
            return
        try:
            report = json.loads(message.payload)
        except (TypeError, ValueError):
            return
        if not isinstance(report, dict) or report.get("api") != API:
            return
        if message.retain:
            # Broker cache has no freshness guarantee. Keep it as history until
            # a response carries the fresh random job of our current request.
            if not self._confirmed:
                self.reported = report
            return
        if report.get("reason") == "native_theme" and report.get("state") == "idle" and report.get("active") is None:
            self.reported = report
            self._confirmed = True
            self.state, self.error = "idle", None
            if self._pending_job is not None:
                self._retired_jobs.append(self._pending_job)
            self._pending_job, self._pending_accepts = None, None
            if self._task is not None:
                self._task.cancel()
                self._task = None
            if self.entry.options.get(CONF_VISUAL_PACK):
                # The native runtime identifies actual user theme actions.
                # Startup fallback or a damaged pack must not clear selection.
                self.hass.config_entries.async_update_entry(
                    self.entry, options={**self.entry.options, CONF_VISUAL_PACK: ""},
                )
            return
        if report.get("job") in self._retired_jobs:
            return
        correlated = self._pending_job is not None and report.get("job") == self._pending_job
        accepted = correlated and (report.get("state") == "error" or self._pending_accepts(report))
        if accepted or self._pending_job is None:
            self.reported = report
        if accepted:
            self._confirmed = True
        if self._acks.full():
            self._acks.get_nowait()
        self._acks.put_nowait(report)

    def view(self) -> dict[str, Any]:
        active = self.reported.get("active")
        installed = self.reported.get("installed")
        busy = self._task is not None and not self._task.done()
        current = self._connected and self._confirmed and self.supported
        fallback = self.reported.get("fallback_error") if current else None
        return {
            "available": [pack.descriptor() for pack in self.catalog.values()],
            "catalog_errors": self.catalog_errors,
            "desired": self.entry.options.get(CONF_VISUAL_PACK) or None,
            "managed": CONF_VISUAL_PACK in self.entry.options,
            "supported": self.supported,
            "renderer_api": self.capabilities.get("renderer_api"),
            "active": active if current and isinstance(active, dict) else None,
            "installed": installed if current and isinstance(installed, list) else [],
            "historical": bool(self.reported) and not current,
            "last_active": active if not current and isinstance(active, dict) else None,
            "state": self.state if self.error or busy or not current else "error" if fallback else self.reported.get("state", self.state),
            "error": self.error or self.reported.get("error") or fallback,
        }

    async def async_select(self, pack_id: str | None) -> None:
        if not self.supported:
            raise ValueError("This thermostat does not advertise controller renderer API 1")
        if pack_id is not None and pack_id not in self.catalog:
            raise ValueError("Visual pack is unavailable")
        # An explicit built-in choice is distinguishable from an untouched
        # installation, which must preserve the thermostat's current theme.
        if CONF_VISUAL_PACK in self.entry.options and self.entry.options[CONF_VISUAL_PACK] == (pack_id or ""):
            self.schedule()
            return
        self.hass.config_entries.async_update_entry(
            self.entry, options={**self.entry.options, CONF_VISUAL_PACK: pack_id or ""},
        )
        # Appearance-only option changes use the integration's live update
        # path, so selection itself must replace any older transfer worker.
        if self._pending_job is not None:
            self._retired_jobs.append(self._pending_job)
        self._pending_job, self._pending_accepts = None, None
        if self._task is not None:
            self._task.cancel()
            self._task = None
        self.state, self.error = "checking", None
        self.schedule()

    async def _exchange(self, job: str, command: dict[str, Any], accepts) -> dict[str, Any]:
        request = {"job": job, **command}
        self._pending_job, self._pending_accepts = job, accepts
        try:
            for _attempt in range(ATTEMPTS):
                await mqtt.async_publish(
                    self.hass, f"{self.base}/set/visual_pack", json.dumps(request, separators=(",", ":")),
                    qos=1, retain=False,
                )
                try:
                    async with asyncio.timeout(ACK_SECONDS):
                        while True:
                            report = await self._acks.get()
                            if report.get("job") != job:
                                continue
                            if report.get("state") == "error":
                                raise ValueError(str(report.get("error") or "Device rejected visual pack"))
                            if accepts(report):
                                return report
                except TimeoutError:
                    continue
            raise ValueError("Thermostat did not acknowledge the visual pack transfer")
        finally:
            if self._pending_job == job:
                self._pending_job, self._pending_accepts = None, None
            if command["op"] in ("status", "activate", "reset", "commit"):
                self._retired_jobs.append(job)

    async def _reconcile(self) -> None:
        self.error = None
        self.state = "checking"
        job = uuid.uuid4().hex
        try:
            await self._exchange(uuid.uuid4().hex, {"op": "status"}, lambda report: True)
            if CONF_VISUAL_PACK not in self.entry.options:
                self.state = self.reported.get("state", "idle")
                return
            desired = self.entry.options.get(CONF_VISUAL_PACK)
            if not desired:
                if self.reported.get("active") is not None or self.reported.get("state") != "idle":
                    await self._exchange(job, {"op": "reset"}, lambda report: report.get("active") is None)
                    await send_configuration_chime(self.hass, self.entry.data["serial"], self.capabilities, job)
                self.state = "idle"
                return
            pack = self.catalog.get(desired)
            if pack is None:
                raise ValueError("The selected visual pack is no longer available; the installed pack is preserved")
            limits = self.capabilities.get("visual_pack_limits") or {}
            maximum = limits.get("max_bytes", MAX_BYTES) if isinstance(limits, dict) else MAX_BYTES
            if type(maximum) is not int or maximum < len(pack.data):
                raise ValueError("The selected visual pack exceeds the thermostat's advertised limit")
            def same(report):
                return isinstance(report.get("active"), dict) and report["active"].get("sha256") == pack.sha256
            if same(self.reported):
                self.state = "active"
                return
            installed = self.reported.get("installed") or []
            if any(isinstance(row, dict) and row.get("sha256") == pack.sha256 for row in installed):
                await self._exchange(job, {"op": "activate", "sha256": pack.sha256}, same)
                self.state = "active"
                await send_configuration_chime(self.hass, self.entry.data["serial"], self.capabilities, job)
                return
            offered_chunk = limits.get("chunk_bytes", CHUNK_BYTES) if isinstance(limits, dict) else CHUNK_BYTES
            if type(offered_chunk) is not int or offered_chunk < 1:
                raise ValueError("The thermostat advertised an invalid transfer chunk limit")
            chunk_size = min(offered_chunk, CHUNK_BYTES)
            self.state = "transferring"
            report = await self._exchange(
                job, {"op": "begin", "sha256": pack.sha256, "bytes": len(pack.data)},
                lambda report: report.get("state") == "receiving" and type(report.get("offset")) is int,
            )
            offset = report["offset"]
            if not 0 <= offset <= len(pack.data):
                raise ValueError("The thermostat acknowledged an invalid transfer offset")
            while offset < len(pack.data):
                chunk = pack.data[offset:offset + chunk_size]
                end = offset + len(chunk)
                await self._exchange(
                    job, {"op": "chunk", "offset": offset, "data": base64.b64encode(chunk).decode("ascii")},
                    lambda report, end=end: report.get("state") == "receiving" and report.get("offset") == end,
                )
                offset = end
            self.state = "installing"
            await self._exchange(job, {"op": "commit", "activate": True}, same)
            self.state = "active"
            await send_configuration_chime(self.hass, self.entry.data["serial"], self.capabilities, job)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.error = str(error)
            self.state = "error"
        finally:
            self._retired_jobs.append(job)
