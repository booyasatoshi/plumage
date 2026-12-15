"""Authenticated hosting and enrollment for Thaw's shared browser USB wizard.

USB protocols and thermostat writes remain in Thaw. This module authenticates
the public web package, supplies this HA instance's MQTT configuration on demand,
and enrolls only the device whose new kernel boot and installed release report.
"""

from __future__ import annotations

import asyncio
import base64
import copy
from collections.abc import Mapping
from dataclasses import dataclass, field
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import time
from types import MappingProxyType
from typing import Any
from urllib.parse import quote, urljoin, urlsplit
import uuid
import zipfile

from aiohttp import ClientError, ClientTimeout
import voluptuous as vol
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

from homeassistant.components import mqtt, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .const import CONF_SERIAL, DOMAIN, TOPIC_PREFIX
from .usb_firmware import select_latest_stable, verify_firmware_bundle

DATA = f"{DOMAIN}_usb_install"
STATIC_URL = "/plumage_usb"
FIRMWARE_URL = "/plumage_usb_firmware"
RELEASES_URL = "https://api.github.com/repos/booyasatoshi/thaw/releases?per_page=100"
DESCRIPTOR = Path(__file__).with_name("usb_installer_release.json")
SESSION_SECONDS = 3600
MAX_SESSIONS = 8
MAX_CATALOG = 256 * 1024
MAX_RELEASES = 2 * 1024 * 1024
MAX_ARCHIVE = 64 * 1024 * 1024
MAX_UNPACKED = 128 * 1024 * 1024
MAX_RECEIPT = 192 * 1024
SERIAL = re.compile(r"[A-Z0-9]{8,32}\Z")
BOOT_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
INSTALLED = "installed; release readback verified; same unit returned in application mode"


def _json(data: bytes, maximum: int) -> dict[str, Any]:
    if len(data) > maximum:
        raise ValueError("Installer metadata exceeds its size limit")
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ValueError("Installer metadata must be an object")
    return value


def _relative(name: Any) -> str:
    if not isinstance(name, str) or not name or "\\" in name:
        raise ValueError("Invalid installer file path")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in (".", "..") for part in name.split("/")) or str(path) != name:
        raise ValueError("Invalid installer file path")
    return name


def verify_catalog(raw: bytes, signature: bytes, descriptor: dict[str, Any]) -> dict[str, Any]:
    """Authenticate exact catalog bytes before accepting archive locations."""
    if hashlib.sha256(raw).hexdigest() != descriptor["catalogSha256"]:
        raise ValueError("Thaw installer catalog digest did not match")
    try:
        key = VerifyKey(base64.b64decode(descriptor["publicKey"], validate=True))
        key.verify(raw, base64.b64decode(signature.strip(), validate=True))
    except (BadSignatureError, ValueError, TypeError) as error:
        raise ValueError("Thaw installer signature did not verify") from error
    catalog = _json(raw, MAX_CATALOG)
    if catalog.get("format") != 1 or catalog.get("kind") != "thaw-browser-installer" or catalog.get("device") != "diamond3":
        raise ValueError("Unsupported Thaw browser installer")
    prepared = catalog.get("preparedManifest")
    files = catalog.get("files")
    archive = catalog.get("archive")
    if not isinstance(prepared, dict) or not isinstance(files, dict) or not 1 <= len(files) <= 64 or not isinstance(archive, dict):
        raise ValueError("Thaw installer inventory is incomplete")
    if prepared.get("version") != catalog.get("firmware_version") or prepared.get("device") != "diamond3":
        raise ValueError("Thaw installer firmware metadata disagrees")
    archive_name = _relative(archive.get("name"))
    if "/" in archive_name or not DIGEST.fullmatch(str(archive.get("sha256", ""))) or type(archive.get("size")) is not int or not 0 < archive["size"] <= MAX_ARCHIVE:
        raise ValueError("Thaw installer archive metadata is invalid")
    total = 0
    for name, item in files.items():
        _relative(name)
        if not isinstance(item, dict) or not DIGEST.fullmatch(str(item.get("sha256", ""))) or type(item.get("size")) is not int or not 0 <= item["size"] <= MAX_ARCHIVE:
            raise ValueError("Thaw installer file metadata is invalid")
        total += item["size"]
    if total > MAX_UNPACKED or "web/index.html" not in files:
        raise ValueError("Thaw installer inventory is unsupported")
    for name in ("official", "recovery", "initramfs", "bundle"):
        item = prepared.get("files", {}).get(name, {})
        source = files.get(item.get("path"))
        if not source or source["sha256"] != item.get("sha256") or source["size"] != item.get("size"):
            raise ValueError("Thaw installer asset inventory disagrees")
    return catalog


def unpack_verified(archive: bytes, catalog: dict[str, Any], target: Path) -> None:
    """Publish only signed, byte-for-byte checked regular members."""
    metadata = catalog["archive"]
    if len(archive) != metadata["size"] or hashlib.sha256(archive).hexdigest() != metadata["sha256"]:
        raise ValueError("Thaw browser package did not match its signed catalog")
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        entries = bundle.infolist()
        if len(entries) != len(catalog["files"]) or len({entry.filename for entry in entries}) != len(entries):
            raise ValueError("Thaw browser package inventory did not match")
        target.mkdir(mode=0o700, parents=True, exist_ok=True)
        for entry in entries:
            name = _relative(entry.filename)
            expected = catalog["files"].get(name)
            mode = entry.external_attr >> 16
            if entry.is_dir() or not expected or entry.file_size != expected["size"] or (mode & 0o170000) not in (0, 0o100000):
                raise ValueError("Unexpected Thaw browser package member")
            data = bundle.read(entry)
            if hashlib.sha256(data).hexdigest() != expected["sha256"]:
                raise ValueError("Thaw browser package member did not verify")
            destination = target / name
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            destination.write_bytes(data)
            destination.chmod(0o600)


@dataclass
class Session:
    owner: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created: float = field(default_factory=time.monotonic)
    attempt_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    serial: str | None = None
    firmware: Mapping[str, Any] | None = None
    factory_reset: bool = False
    reset_started: bool = False
    reset_evidence: dict[str, Any] | None = None
    receipt: dict[str, Any] | None = None
    install_submitted: float | None = None
    boot_id: str | None = None
    version_received: bool = False
    boot_received: bool = False
    state_received: bool = False
    entry_id: str | None = None
    enrollment_task: asyncio.Task | None = None
    error: str | None = None
    unsubscribe: list[Any] = field(default_factory=list)

    def stop(self) -> None:
        for remove in self.unsubscribe:
            remove()
        self.unsubscribe.clear()
        if self.enrollment_task is not None and not self.enrollment_task.done():
            self.enrollment_task.cancel()


class UsbInstall:
    """One shared downloaded wizard and bounded, admin-owned setup sessions."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.sessions: dict[str, Session] = {}
        self.catalog: dict[str, Any] | None = None
        self.cache: Path | None = None
        self.public_key: str | None = None
        self._assets_lock = asyncio.Lock()
        self._firmware_lock = asyncio.Lock()
        self._firmware_registered: set[str] = set()
        self._static_registered = False

    async def _download(self, url: str, maximum: int) -> bytes:
        if url != RELEASES_URL and not url.startswith("https://github.com/booyasatoshi/thaw/releases/download/"):
            raise HomeAssistantError("The Thaw installer URL is not an official release")
        data = bytearray()
        headers = ({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                    "Cache-Control": "no-cache"} if url == RELEASES_URL else {})
        async with async_get_clientsession(self.hass).get(url, timeout=ClientTimeout(total=60), headers=headers) as response:
            response.raise_for_status()
            async for chunk in response.content.iter_chunked(64 * 1024):
                data.extend(chunk)
                if len(data) > maximum:
                    raise HomeAssistantError("The Thaw installer download exceeded its size limit")
        return bytes(data)

    async def async_prepare(self) -> None:
        async with self._assets_lock:
            if self.catalog is not None:
                return
            try:
                descriptor = await self.hass.async_add_executor_job(lambda: _json(DESCRIPTOR.read_bytes(), MAX_CATALOG))
                raw, signature = await asyncio.gather(
                    self._download(descriptor["catalogUrl"], MAX_CATALOG),
                    self._download(descriptor["signatureUrl"], 1024),
                )
                catalog = verify_catalog(raw, signature, descriptor)
                cache = Path(self.hass.config.path(".storage", "plumage_usb_installer", descriptor["catalogSha256"]))
                archive_url = urljoin(descriptor["catalogUrl"], catalog["archive"]["name"])
                archive = await self._download(archive_url, MAX_ARCHIVE)

                def publish() -> None:
                    cache.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
                    temporary = Path(tempfile.mkdtemp(prefix=".verified-", dir=cache.parent))
                    try:
                        unpack_verified(archive, catalog, temporary)
                        if cache.exists():
                            shutil.rmtree(cache)
                        temporary.replace(cache)
                    finally:
                        if temporary.exists():
                            shutil.rmtree(temporary)

                await self.hass.async_add_executor_job(publish)
                if not self._static_registered:
                    await self.hass.http.async_register_static_paths([StaticPathConfig(
                        f"{STATIC_URL}/{catalog['archive']['sha256']}", str(cache), cache_headers=False)])
                    self._static_registered = True
                self.catalog, self.cache = catalog, cache
                self.public_key = descriptor["publicKey"]
            except (OSError, ValueError, KeyError, zipfile.BadZipFile, ClientError, asyncio.TimeoutError) as error:
                raise HomeAssistantError("The signed Thaw browser installer is unavailable or did not verify") from error

    async def async_firmware(self) -> Mapping[str, Any]:
        """Resolve and authenticate a target for one new session, without fallback."""
        try:
            raw = await self._download(RELEASES_URL, MAX_RELEASES)
            releases = json.loads(raw)
            selected = select_latest_stable(releases)
            if not 0 < selected["size"] <= MAX_ARCHIVE or self.public_key is None:
                raise ValueError("Unsupported firmware archive or missing release verification key")
            data = await self._download(selected["url"], selected["size"])
            if len(data) != selected["size"]:
                raise ValueError("The selected firmware asset size did not match")
            firmware = await self.hass.async_add_executor_job(
                verify_firmware_bundle, data, selected["version"], self.public_key)
            digest = firmware["sha256"]
            cache = Path(self.hass.config.path(".storage", "plumage_usb_firmware", digest))
            async with self._firmware_lock:
                def publish() -> None:
                    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
                    target = cache / "bundle.tgz"
                    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
                        return
                    temporary = cache / f".verified-{uuid.uuid4().hex}"
                    try:
                        temporary.write_bytes(data)
                        temporary.chmod(0o600)
                        temporary.replace(target)
                    finally:
                        temporary.unlink(missing_ok=True)

                await self.hass.async_add_executor_job(publish)
                url = f"{FIRMWARE_URL}/{digest}/bundle.tgz"
                if digest not in self._firmware_registered:
                    await self.hass.http.async_register_static_paths([
                        StaticPathConfig(url, str(cache / "bundle.tgz"), cache_headers=False)])
                    self._firmware_registered.add(digest)
            return MappingProxyType({**firmware, "url": url})
        except (OSError, ValueError, KeyError, TypeError, ClientError, asyncio.TimeoutError, HomeAssistantError) as error:
            raise HomeAssistantError("The latest stable Thaw Gen3 firmware is unavailable or did not verify; installation was not started") from error

    def firmware_version(self, session: Session) -> str:
        return session.firmware["version"] if session.firmware is not None else self.catalog["firmware_version"]

    def _prune(self) -> None:
        for token, session in list(self.sessions.items()):
            if time.monotonic() - session.created > SESSION_SECONDS:
                session.stop()
                del self.sessions[token]

    def session(self, token: str, owner: str) -> Session:
        self._prune()
        session = self.sessions.get(token)
        if session is None or session.owner != owner:
            raise HomeAssistantError("This installation session has expired or belongs to another user")
        return session

    def manifest(self, session: Session) -> dict[str, Any]:
        assert self.catalog is not None
        manifest = copy.deepcopy(self.catalog["preparedManifest"])
        manifest.update(expectedSerial=session.serial, attemptId=session.attempt_id, hosted=True,
                        requiresApplicationStart=True, preserveRootHashBeforeApply=True)
        for item in manifest["files"].values():
            item["url"] = f"{self.static_url}/{quote(item['path'], safe='/')}"
        if session.firmware is not None:
            firmware = session.firmware
            manifest["initramfsEmbeddedBundleSha256"] = manifest["files"]["bundle"]["sha256"]
            manifest.pop("sourceRevision", None)
            manifest["version"] = firmware["version"]
            manifest["daemonSha256"] = firmware["daemonSha256"]
            manifest["firmwareRelease"] = dict(firmware)
            manifest["files"]["bundle"].update(
                sha256=firmware["sha256"], size=firmware["size"], url=firmware["url"])
        manifest["trialConfiguration"] = {"mqtt": "Home Assistant MQTT broker", "panel": True,
                                           "ssh": False, "usbShell": False,
                                           "rootPassword": "preserve the selected unit's credentials in RAM"}
        return manifest

    @property
    def static_url(self) -> str:
        """Give HTML, relative modules and payloads one release-specific address."""
        assert self.catalog is not None
        return f"{STATIC_URL}/{self.catalog['archive']['sha256']}"

    def reset_method(self) -> str | None:
        """Keep a guided reset distinct from the Google USB request-file flow."""
        capabilities = self.catalog.get("capabilities", {})
        if not capabilities.get("factoryReset"):
            return None
        method = capabilities.get("factoryResetMethod")
        if method not in ("native-guided", "google-usb-file"):
            raise HomeAssistantError("This signed Thaw installer uses an unsupported factory-reset method")
        return method

    def view(self, session: Session) -> dict[str, Any]:
        if session.entry_id:
            status = "complete"
        elif session.error:
            status = "error"
        elif session.install_submitted is not None:
            status = "waiting"
        else:
            status = "ready"
        return {"status": status, "entryId": session.entry_id,
                "panelUrl": f"/plumage?entry={session.entry_id}&tab=cards" if session.entry_id else None,
                "entry_id": session.entry_id,
                "panel_url": f"/plumage?entry={session.entry_id}&tab=cards" if session.entry_id else None,
                "serial": session.serial, "error": session.error,
                "verification": {"installedFiles": session.install_submitted is not None,
                                 "freshBoot": session.boot_received,
                                 "freshVersion": session.version_received,
                                 "freshState": session.state_received}}

    async def bootstrap(self, owner: str, token: str | None = None) -> dict[str, Any]:
        await self.async_prepare()
        self._prune()
        if token:
            session = self.session(token, owner)
        else:
            if len(self.sessions) >= MAX_SESSIONS:
                raise HomeAssistantError("Finish or cancel another Nest installation first")
            firmware = MappingProxyType(dict(await self.async_firmware()))
            self._prune()
            if len(self.sessions) >= MAX_SESSIONS:
                raise HomeAssistantError("Finish or cancel another Nest installation first")
            session = Session(owner, firmware=firmware)
            self.sessions[session.id] = session
        assert self.catalog is not None
        reset_method = self.reset_method()
        capabilities = self.catalog.get("capabilities", {})
        wifi_method = capabilities.get("wifiProvisioningMethod")
        if wifi_method is None and capabilities.get("wifiProvisioning") == "native-guided":
            wifi_method = "native-guided"
        if wifi_method not in (None, "native-guided"):
            raise HomeAssistantError("This signed Thaw installer uses an unsupported Wi-Fi setup method")
        return {"session_id": session.id, "manifest": self.manifest(session), "receipt": session.receipt,
                "installer_url": f"{self.static_url}/web/index.html",
                "capabilities": {"factoryReset": reset_method is not None,
                                 "factoryResetMethod": reset_method,
                                 "wifiProvisioning": bool(capabilities.get("wifiProvisioning")),
                                 "wifiProvisioningMethod": wifi_method,
                                 "secureContextRequired": True}, "enrollment": self.view(session)}

    async def bind(self, session: Session, serial: str) -> dict[str, Any]:
        if not isinstance(serial, str):
            raise HomeAssistantError("The selected Nest did not report a valid serial")
        serial = serial.strip().upper()
        if not SERIAL.fullmatch(serial) or (session.serial is not None and session.serial != serial):
            raise HomeAssistantError("The selected Nest identity does not match this installation")
        if session.serial is None:
            session.serial = serial
            for suffix in ("privacy", "update", "state"):
                remove = await mqtt.async_subscribe(
                    self.hass, f"{TOPIC_PREFIX}/{serial}/{suffix}",
                    lambda message, suffix=suffix: self.observe(session, suffix, message), qos=1,
                )
                session.unsubscribe.append(remove)
        return {"manifest": self.manifest(session)}

    def reset_started(self, session: Session, data: dict[str, Any]) -> dict[str, Any]:
        """Record persistent-write intent before the browser copies Google's file."""
        if (session.serial is None or data.get("serial") != session.serial
                or data.get("attemptId") != session.attempt_id):
            raise HomeAssistantError("Identify this Nest and installation attempt before starting its reset")
        if self.reset_method() != "google-usb-file" or data.get("method") != "google-usb-file":
            raise HomeAssistantError("This signed Thaw installer does not support the Google USB reset file")
        if session.reset_started or session.install_submitted is not None or (session.receipt or {}).get("deviceWritesStarted"):
            raise HomeAssistantError("A reset or installation write was already started; do not repeat an uncertain operation")
        session.reset_started = True
        self.receipt(session, {**(session.receipt or {}), "expectedSerial": session.serial,
                               "attemptId": session.attempt_id, "deviceWritesStarted": True})
        return {"resetStarted": True, "serial": session.serial, "attemptId": session.attempt_id,
                "method": "google-usb-file", "resetDataErasureVerified": False}

    async def configuration(self, session: Session, data: dict[str, Any]) -> dict[str, Any]:
        if session.serial is None:
            raise HomeAssistantError("Connect and identify the Nest before preparing its setup")
        factory_reset = data.get("factoryReset", False)
        if type(factory_reset) is not bool:
            raise HomeAssistantError("Confirm the optional factory reset before continuing")
        if session.reset_started and not factory_reset:
            raise HomeAssistantError("Complete the reset already started for this Nest before continuing")
        if factory_reset:
            method = self.reset_method()
            if method is None:
                raise HomeAssistantError("This signed Thaw installer does not support a factory reset")
            if method == "native-guided":
                if data.get("factoryResetConfirmed") is not True:
                    raise HomeAssistantError("Confirm the optional factory reset before continuing")
            else:
                evidence = data.get("resetEvidence")
                confirmed = ("safeEjectUserConfirmed", "initialSetupUserConfirmed", "networkUserConfirmed")
                observed = ("restartObserved", "sameSerialConfirmed", "networkSetupDeferred")
                if (not session.reset_started or not isinstance(evidence, dict)
                        or evidence.get("method") != method or evidence.get("serial") != session.serial
                        or evidence.get("requestFileVerified") is not True
                        or evidence.get("resetDataErasureVerified") is not False):
                    raise HomeAssistantError("Complete the Google USB reset-file verification and restart before continuing")
                restart_observed = (all(evidence.get(key) is True for key in observed)
                                    and evidence.get("restartIdentitySource") in ("usb-descriptor", "usb-storage"))
                if restart_observed:
                    details = {**{key: True for key in observed},
                               "restartIdentitySource": evidence["restartIdentitySource"]}
                elif all(evidence.get(key) is True for key in confirmed):
                    details = {key: True for key in confirmed}
                else:
                    raise HomeAssistantError("Complete the Google USB reset restart observation or native setup confirmations before continuing")
                session.reset_evidence = {"method": method, "serial": session.serial,
                                          "requestFileVerified": True, **details, "resetDataErasureVerified": False}
                self.receipt(session, session.receipt)
        session.factory_reset = factory_reset
        mqtt_settings = await self.mqtt_configuration(data.get("mqttHost"))
        options = {"version": self.firmware_version(session), "ntp_server": None, "backplate_sim": False,
                   "block_cloud": False, "mqtt": mqtt_settings, "panel": True, "ble_beacons": False,
                   "matter": None, "thread": False, "zigbee": False, "wwn_boiler": False, "doom": False,
                   "external_temperature": False, "dark_theme": False, "ssh": False, "ssh_public_key": None,
                   "ssh_key_only": False, "usb_shell": False, "unsigned_updates": False, "device_name": None, "pki": None}
        return {"options": options, "factoryReset": factory_reset}

    async def mqtt_configuration(self, requested_host: Any = None) -> dict[str, Any]:
        entries = self.hass.config_entries.async_entries("mqtt")
        if len(entries) != 1:
            raise HomeAssistantError("Configure the existing MQTT integration before installing a Nest")
        config = dict(entries[0].data) | dict(entries[0].options)
        if config.get("transport", "tcp") != "tcp":
            raise HomeAssistantError("The Nest needs a TCP MQTT broker; this instance uses WebSockets")
        if config.get("client_cert") or config.get("client_cert_file"):
            raise HomeAssistantError("The MQTT broker requires a separate thermostat client certificate")
        host = requested_host or config.get("broker")
        if not isinstance(host, str) or not host or any(value in host for value in ("/", "@", "\r", "\n", "\0")):
            raise HomeAssistantError("Enter a MQTT broker host reachable from the thermostat")
        if host in ("localhost", "127.0.0.1", "::1", "core-mosquitto"):
            try:
                host = urlsplit(get_url(self.hass, allow_external=False, allow_cloud=False, allow_ip=True)).hostname
            except NoURLAvailableError as error:
                raise HomeAssistantError("Enter the Home Assistant MQTT broker's LAN host") from error
        port = config.get("port", 1883)
        if type(port) is not int or not 1 <= port <= 65535 or not host or not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", host):
            raise HomeAssistantError("The MQTT broker address is invalid")
        certificate = config.get("certificate_file")
        configured_certificate = config.get("certificate")
        if not certificate and configured_certificate not in (None, "auto"):
            from homeassistant.components.mqtt.util import get_file_path
            certificate = get_file_path("certificate", configured_certificate)
        ca = None
        if certificate and certificate != "auto":
            raw = await self.hass.async_add_executor_job(Path(certificate).read_bytes)
            if len(raw) > MAX_CATALOG or b"-----BEGIN CERTIFICATE-----" not in raw:
                raise HomeAssistantError("The MQTT broker certificate could not be prepared")
            ca = base64.b64encode(raw).decode()
        tls = bool(certificate or configured_certificate)
        return {"url": f"tcp://{host}:{port}", "user": config.get("username"),
                "password": config.get("password"), "tls": tls, "ca": ca, "entity_root": None}

    def receipt(self, session: Session, receipt: Any) -> None:
        if not isinstance(receipt, dict) or len(json.dumps(receipt)) > MAX_RECEIPT:
            raise HomeAssistantError("The installation receipt is invalid")
        if receipt.get("expectedSerial") != session.serial or receipt.get("attemptId") != session.attempt_id:
            raise HomeAssistantError("The installation receipt belongs to another device or attempt")
        if session.serial is None and receipt.get("deviceWritesStarted") is not False:
            raise HomeAssistantError("Identify the Nest before recording firmware writes")
        # A runtime options object, credentials or shell transcript never belongs
        # in progress records. Only the wizard's explicit evidence fields survive.
        allowed = {"format", "startedAt", "expectedSerial", "installationStatus", "stages", "deviceWritesStarted",
                   "version", "sourceRevision", "attemptId", "signedRelease", "trialConfiguration", "recoveryTransferStarted",
                   "recoveryLoad", "recoveryConnectionStarted", "stockSlot", "environmentSerial", "ramBootStarted", "ramBoot",
                   "rootCredentialsPreserved", "applyResult", "flashReadback", "applicationReturn", "runtimeLimitation", "preparedInitramfs",
                   "error", "newRunReset", "bootId", "factoryReset"}
        saved = {key: copy.deepcopy(value) for key, value in receipt.items() if key in allowed}
        if session.reset_started:
            saved["deviceWritesStarted"] = True
            saved["resetStarted"] = {"method": "google-usb-file", "serial": session.serial,
                                     "attemptId": session.attempt_id}
            if session.reset_evidence is not None:
                saved["resetEvidence"] = copy.deepcopy(session.reset_evidence)
        if len(json.dumps(saved)) > MAX_RECEIPT:
            raise HomeAssistantError("The installation receipt is invalid")
        session.receipt = saved

    def new_attempt(self, session: Session, previous_id: str) -> dict[str, Any]:
        if session.reset_started or previous_id != session.attempt_id or not session.receipt or session.receipt.get("deviceWritesStarted") is not False or not session.receipt.get("error"):
            raise HomeAssistantError("Start over is available only for a stopped attempt before firmware writes")
        session.attempt_id = uuid.uuid4().hex
        session.receipt = None
        session.install_submitted = None
        session.boot_id = None
        session.version_received = session.boot_received = session.state_received = False
        session.error = None
        return {"manifest": self.manifest(session)}

    def installed(self, session: Session, data: dict[str, Any]) -> dict[str, Any]:
        if session.serial is None:
            raise HomeAssistantError("Identify the Nest before verifying its installed release")
        if session.reset_started and session.reset_evidence is None:
            raise HomeAssistantError("Complete the reset and native setup confirmations before verifying installation")
        expected = session.firmware if session.firmware is not None else self.catalog["preparedManifest"]
        daemon = expected.get("daemonSha256") or expected.get("installedDaemonSha256")
        if not isinstance(daemon, str) or not DIGEST.fullmatch(daemon):
            raise HomeAssistantError("The signed installer does not identify the installed daemon digest")
        boot_id = data.get("bootId")
        if (data.get("serial") != session.serial or data.get("version") != self.firmware_version(session)
                or data.get("daemonSha256") != daemon or not isinstance(boot_id, str) or not BOOT_ID.fullmatch(boot_id)):
            raise HomeAssistantError("The installed release or device identity did not verify")
        readback = (session.receipt or {}).get("flashReadback", {})
        if readback.get("version") != data["version"] or readback.get("daemonSha256") != daemon:
            raise HomeAssistantError("Save the verified installed-file readback before enrollment")
        if session.install_submitted is None:
            session.install_submitted = time.monotonic()
            session.boot_id = boot_id
            session.version_received = session.boot_received = session.state_received = False
        elif session.boot_id != boot_id:
            raise HomeAssistantError("The enrollment boot identity changed")
        return self.view(session)

    @callback
    def observe(self, session: Session, suffix: str, message: Any) -> None:
        if session.install_submitted is None or session.entry_id or message.retain or session.id not in self.sessions:
            return
        try:
            value = _json(message.payload.encode() if isinstance(message.payload, str) else message.payload, MAX_CATALOG)
        except (ValueError, TypeError, UnicodeError):
            return
        if suffix == "privacy" and value.get("boot_id") == session.boot_id:
            session.boot_received = True
        elif suffix == "update" and value.get("installed_version") == self.firmware_version(session):
            session.version_received = True
        elif (suffix == "state" and value.get("mode") in ("off", "heat", "cool", "heat_cool")
              and value.get("action") in ("off", "idle", "heating", "cooling", "fan")
              and all(type(value.get(key)) is bool for key in ("heating", "cooling", "fan_running"))
              and "current_temperature" in value):
            session.state_received = True
        if session.boot_received and session.version_received and session.state_received and session.enrollment_task is None:
            session.enrollment_task = self.hass.async_create_task(self._enroll(session), "plumage usb enrollment")

    async def _enroll(self, session: Session) -> None:
        try:
            for entry in self.hass.config_entries.async_entries(DOMAIN):
                if entry.unique_id == session.serial:
                    session.entry_id = entry.entry_id
                    return
            result = await self.hass.config_entries.flow.async_init(
                DOMAIN, context={"source": "usb"}, data={"session_id": session.id},
            )
            if result.get("type") == "create_entry":
                session.entry_id = result["result"].entry_id
            elif result.get("reason") == "already_configured":
                existing = next((entry for entry in self.hass.config_entries.async_entries(DOMAIN) if entry.unique_id == session.serial), None)
                session.entry_id = existing.entry_id if existing else None
            if not session.entry_id:
                session.error = "The Nest reported successfully, but Plumage enrollment did not finish"
        except HomeAssistantError:
            session.error = "The Nest reported successfully, but Plumage enrollment did not finish"

    def verified_session(self, token: str) -> Session | None:
        session = self.sessions.get(token)
        if session and time.monotonic() - session.created <= SESSION_SECONDS and session.boot_received and session.version_received and session.state_received:
            return session
        return None

    def pending_serial(self, serial: str) -> bool:
        """The wizard owns discovery only for the unit explicitly selected."""
        self._prune()
        return any(session.serial == serial and not session.entry_id for session in self.sessions.values())


@callback
def async_setup(hass: HomeAssistant) -> None:
    if DATA in hass.data:
        return
    hass.data[DATA] = UsbInstall(hass)
    websocket_api.async_register_command(hass, ws_usb_install)


@websocket_api.websocket_command({
    vol.Required("type"): "plumage/usb_install",
    vol.Required("action"): vol.In(["bootstrap", "create", "bind", "reset_started", "configuration", "receipt", "new_attempt", "installed", "status", "cancel"]),
    vol.Optional("session_id"): vol.Match(r"^[0-9a-f]{32}$"),
    vol.Optional("payload", default={}): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_usb_install(hass, connection, msg):
    manager = hass.data[DATA]
    try:
        action, data = msg["action"], msg["payload"]
        if action in ("bootstrap", "create"):
            result = await manager.bootstrap(connection.user.id, msg.get("session_id"))
        else:
            session = manager.session(msg.get("session_id", ""), connection.user.id)
            if action == "bind":
                result = await manager.bind(session, data.get("serial", ""))
            elif action == "reset_started":
                result = manager.reset_started(session, data)
            elif action == "configuration":
                result = await manager.configuration(session, data)
            elif action == "receipt":
                manager.receipt(session, data.get("receipt"))
                result = {"saved": True}
            elif action == "new_attempt":
                result = manager.new_attempt(session, data.get("previousAttemptId", ""))
            elif action == "installed":
                result = manager.installed(session, data)
            elif action == "cancel":
                session.stop()
                del manager.sessions[session.id]
                result = {"status": "cancelled"}
            else:
                result = manager.view(session)
        connection.send_result(msg["id"], result)
    except (HomeAssistantError, ValueError, KeyError, TypeError) as error:
        connection.send_error(msg["id"], "usb_install_failed", str(error))
