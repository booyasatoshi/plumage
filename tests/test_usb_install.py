"""USB enrollment identity/freshness and authenticated public-asset checks."""
import asyncio
import base64
import hashlib
import io
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
import zipfile

from homeassistant.exceptions import HomeAssistantError
from nacl.signing import SigningKey

def load_installer():
    root = Path(__file__).parents[1] / "custom_components/plumage"
    package = ModuleType("_plumage_usb_contract")
    package.__path__ = [str(root)]
    sys.modules[package.__name__] = package
    spec = importlib.util.spec_from_file_location(f"{package.__name__}.usb_install", root / "usb_install.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


usb_install = load_installer()

SERIAL = "09AB01AC441805VU"
BOOT = "00000000-1111-2222-3333-444444444444"
DAEMON = "5390dac78ef73c59f0679eefbd9fae75f7c5a6e6639bec006c86b23ca5640e9e"
STATE = {"mode": "off", "action": "off", "heating": False, "cooling": False,
         "fan_running": False, "current_temperature": None}


def catalog_fixture():
    payloads = {"web/index.html": b"test wizard", **{f"assets/{name}": name.encode() for name in ("official", "recovery", "initramfs", "bundle")}}
    files = {name: {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data), "mode": 420} for name, data in payloads.items()}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, data in payloads.items():
            archive.writestr(name, data)
    data = stream.getvalue()
    catalog = {"format": 1, "kind": "thaw-browser-installer", "device": "diamond3", "web_version": "1.0.0",
               "firmware_version": "v1.13.0", "archive": {"name": "thaw-usb-web-v1.0.0.zip", "size": len(data), "sha256": hashlib.sha256(data).hexdigest()},
               "files": files, "preparedManifest": {"version": "v1.13.0", "device": "diamond3",
               "files": {name: {"path": f"assets/{name}", **files[f"assets/{name}"]} for name in ("official", "recovery", "initramfs", "bundle")}}}
    raw = json.dumps(catalog).encode()
    key = SigningKey.generate()
    descriptor = {"catalogSha256": hashlib.sha256(raw).hexdigest(), "publicKey": base64.b64encode(bytes(key.verify_key)).decode()}
    signature = base64.b64encode(key.sign(raw).signature)
    return data, catalog, raw, signature, descriptor


def firmware_fixture(version="v1.14.0", digest="b" * 64, daemon="c" * 64):
    return {"version": version, "device": "diamond3", "sha256": digest, "size": 123,
            "publicKey": base64.b64encode(bytes(range(32))).decode(), "daemonSha256": daemon,
            "url": f"/plumage_usb_firmware/{digest}/bundle.tgz"}


class SignedAssetsTest(unittest.TestCase):
    def test_exact_signed_catalog_and_members_are_required(self):
        data, catalog, raw, signature, descriptor = catalog_fixture()
        self.assertEqual(usb_install.verify_catalog(raw, signature, descriptor), catalog)
        with tempfile.TemporaryDirectory() as directory:
            usb_install.unpack_verified(data, catalog, Path(directory))
            self.assertEqual((Path(directory) / "web/index.html").read_bytes(), b"test wizard")
        with self.assertRaisesRegex(ValueError, "digest"):
            usb_install.verify_catalog(raw + b" ", signature, descriptor)
        with self.assertRaisesRegex(ValueError, "signature"):
            usb_install.verify_catalog(raw, base64.b64encode(b"0" * 64), descriptor)
        with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, "signed catalog"):
            usb_install.unpack_verified(data[:-1] + b"x", catalog, Path(directory))

    def test_paths_cannot_escape_the_verified_cache(self):
        for name in ("../secret", "/secret", "web/../secret", "web//index.html", "web\\index.html"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                usb_install._relative(name)


class FirmwareResolutionTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

        async def executor(function, *args):
            return function(*args)

        self.hass = SimpleNamespace(config=SimpleNamespace(path=lambda *parts: str(Path(self.directory.name, *parts))),
                                    http=SimpleNamespace(async_register_static_paths=AsyncMock()),
                                    async_add_executor_job=executor)
        self.manager = usb_install.UsbInstall(self.hass)
        self.manager.public_key = firmware_fixture()["publicKey"]

    async def test_release_lookup_requests_fresh_public_github_metadata(self):
        async def chunks(_size):
            yield b"[]"

        response = SimpleNamespace(raise_for_status=Mock(), content=SimpleNamespace(iter_chunked=chunks))
        request = AsyncMock()
        request.__aenter__.return_value = response
        client = SimpleNamespace(get=Mock(return_value=request))
        with patch.object(usb_install, "async_get_clientsession", return_value=client):
            self.assertEqual(await self.manager._download(usb_install.RELEASES_URL, usb_install.MAX_RELEASES), b"[]")
        headers = client.get.call_args.kwargs["headers"]
        self.assertEqual(headers, {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                                  "Cache-Control": "no-cache"})

    async def test_verified_firmware_is_cached_at_its_own_immutable_url(self):
        data = b"authenticated test firmware"
        digest = hashlib.sha256(data).hexdigest()
        selected = {"version": "v1.14.0", "url": "https://github.com/booyasatoshi/thaw/releases/download/v1.14.0/unfr0zen-ota-diamond3-v1.14.0.tgz", "size": len(data)}
        verified = {**firmware_fixture(digest=digest), "size": len(data)}
        verified.pop("url")
        self.manager._download = AsyncMock(side_effect=[b"[]", data])
        with patch.object(usb_install, "select_latest_stable", return_value=selected) as select, \
                patch.object(usb_install, "verify_firmware_bundle", return_value=verified) as verify:
            target = await self.manager.async_firmware()
        select.assert_called_once_with([])
        verify.assert_called_once_with(data, "v1.14.0", self.manager.public_key)
        self.assertEqual(self.manager._download.await_args_list[0].args, (usb_install.RELEASES_URL, usb_install.MAX_RELEASES))
        self.assertEqual(target["url"], f"/plumage_usb_firmware/{digest}/bundle.tgz")
        self.assertEqual(Path(self.directory.name, ".storage", "plumage_usb_firmware", digest, "bundle.tgz").read_bytes(), data)
        self.hass.http.async_register_static_paths.assert_awaited_once()
        with self.assertRaises(TypeError):
            target["version"] = "v0.0.0"

    async def test_missing_invalid_or_unauthenticated_latest_release_has_no_fallback(self):
        data = b"candidate"
        selected = {"version": "v1.14.0", "url": "https://github.com/booyasatoshi/thaw/releases/download/v1.14.0/unfr0zen-ota-diamond3-v1.14.0.tgz", "size": len(data)}
        for metadata in (b"not json", b"[]"):
            with self.subTest(metadata=metadata):
                self.manager._download = AsyncMock(return_value=metadata)
                with self.assertRaisesRegex(HomeAssistantError, "latest stable"):
                    await self.manager.async_firmware()
        self.manager._download = AsyncMock(side_effect=[b"[]", data])
        with patch.object(usb_install, "select_latest_stable", return_value=selected), \
                patch.object(usb_install, "verify_firmware_bundle", side_effect=ValueError("bad signature")), \
                self.assertRaisesRegex(HomeAssistantError, "did not verify"):
            await self.manager.async_firmware()
        self.hass.http.async_register_static_paths.assert_not_awaited()
        self.assertFalse(Path(self.directory.name, ".storage").exists())


class EnrollmentTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.entries = []
        self.flow = AsyncMock(return_value={"type": "create_entry", "result": SimpleNamespace(entry_id="new-plumage-entry")})
        self.tasks = []

        def create_task(coro, _name):
            task = asyncio.create_task(coro)
            self.tasks.append(task)
            return task

        self.hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda _domain: self.entries,
                                                                  flow=SimpleNamespace(async_init=self.flow)),
                                    async_create_task=create_task)
        self.manager = usb_install.UsbInstall(self.hass)
        self.manager.catalog = {"firmware_version": "v1.13.0", "preparedManifest": {"daemonSha256": DAEMON}}
        self.session = usb_install.Session("owner", serial=SERIAL)
        self.manager.sessions[self.session.id] = self.session
        self.session.receipt = {"flashReadback": {"version": "v1.13.0", "daemonSha256": DAEMON}}

    async def asyncTearDown(self):
        if self.tasks:
            await asyncio.gather(*self.tasks)

    def report(self, suffix, value, retained=False):
        self.manager.observe(self.session, suffix, SimpleNamespace(payload=json.dumps(value), retain=retained))

    def submitted(self):
        self.manager.installed(self.session, {"serial": SERIAL, "version": "v1.13.0", "daemonSha256": DAEMON, "bootId": BOOT})

    async def test_retained_wrong_boot_and_preinstall_reports_cannot_enroll(self):
        self.report("privacy", {"boot_id": BOOT})
        self.report("update", {"installed_version": "v1.13.0"})
        self.assertFalse(self.session.boot_received)
        self.submitted()
        self.report("privacy", {"boot_id": BOOT}, retained=True)
        self.report("privacy", {"boot_id": "aaaaaaaa-1111-2222-3333-444444444444"})
        self.report("update", {"installed_version": "v1.12.0"})
        self.report("state", STATE)
        self.assertFalse(self.session.boot_received)
        self.assertFalse(self.session.version_received)
        self.flow.assert_not_awaited()

    async def test_fresh_matching_reports_enroll_once(self):
        self.submitted()
        self.report("update", {"installed_version": "v1.13.0"})
        self.report("privacy", {"boot_id": BOOT})
        self.flow.assert_not_awaited()
        self.report("state", {**STATE, "local_ip": "192.0.2.10"})
        self.report("privacy", {"boot_id": BOOT})
        await asyncio.gather(*self.tasks)
        self.flow.assert_awaited_once_with("plumage", context={"source": "usb"}, data={"session_id": self.session.id})
        self.assertEqual(self.manager.view(self.session)["entry_id"], "new-plumage-entry")

    async def test_existing_entry_is_reused_without_changing_settings(self):
        self.entries.append(SimpleNamespace(unique_id=SERIAL, entry_id="existing", options={"entities": ["light.keep"]}))
        self.submitted()
        for suffix, payload in (("privacy", {"boot_id": BOOT}), ("update", {"installed_version": "v1.13.0"}), ("state", STATE)):
            self.report(suffix, payload)
        await asyncio.gather(*self.tasks)
        self.flow.assert_not_awaited()
        self.assertEqual(self.session.entry_id, "existing")
        self.assertEqual(self.entries[0].options, {"entities": ["light.keep"]})

    async def test_empty_or_incomplete_state_is_not_a_live_thermostat_report(self):
        self.submitted()
        self.report("privacy", {"boot_id": BOOT})
        self.report("update", {"installed_version": "v1.13.0"})
        for value in ({}, {"mode": "off"}, {**STATE, "heating": "false"}):
            self.report("state", value)
            self.assertFalse(self.session.state_received)
        self.flow.assert_not_awaited()
        self.report("state", STATE)
        await asyncio.gather(*self.tasks)
        self.flow.assert_awaited_once()

    async def test_missing_installed_readback_or_changed_identity_is_rejected(self):
        for changed in ({"serial": "OTHER-SPARE"}, {"daemonSha256": "0" * 64}, {"bootId": "not-a-boot-id"}):
            with self.subTest(changed=changed), self.assertRaises(HomeAssistantError):
                self.manager.installed(self.session, {"serial": SERIAL, "version": "v1.13.0", "daemonSha256": DAEMON, "bootId": BOOT, **changed})
        self.session.receipt = None
        with self.assertRaises(HomeAssistantError):
            self.submitted()

    async def test_sessions_are_owner_bound_and_expire(self):
        with self.assertRaises(HomeAssistantError):
            self.manager.session(self.session.id, "another-admin")
        self.session.created = time.monotonic() - usb_install.SESSION_SECONDS - 1
        with self.assertRaises(HomeAssistantError):
            self.manager.session(self.session.id, "owner")

    async def test_factory_reset_requires_explicit_confirmation(self):
        self.manager.catalog["capabilities"] = {"factoryReset": True, "factoryResetMethod": "native-guided"}
        with self.assertRaisesRegex(HomeAssistantError, "Confirm"):
            await self.manager.configuration(self.session, {"factoryReset": True})

    def google_reset(self):
        self.manager.catalog["capabilities"] = {"factoryReset": True, "factoryResetMethod": "google-usb-file"}
        return {"serial": SERIAL, "attemptId": self.session.attempt_id, "method": "google-usb-file"}

    def reset_evidence(self):
        return {"method": "google-usb-file", "serial": SERIAL, "requestFileVerified": True,
                "safeEjectUserConfirmed": True, "initialSetupUserConfirmed": True,
                "networkUserConfirmed": True, "resetDataErasureVerified": False}

    def observed_reset_evidence(self, source="usb-descriptor"):
        return {"method": "google-usb-file", "serial": SERIAL, "requestFileVerified": True,
                "restartObserved": True, "sameSerialConfirmed": True, "restartIdentitySource": source,
                "networkSetupDeferred": True, "resetDataErasureVerified": False}

    async def test_bootstrap_preserves_reset_and_wifi_methods(self):
        self.manager.catalog = catalog_fixture()[1]
        self.manager.catalog["capabilities"] = {"factoryReset": True, "factoryResetMethod": "google-usb-file",
                                                  "wifiProvisioning": "native-guided"}
        self.manager.async_prepare = AsyncMock()
        self.manager.async_firmware = AsyncMock(return_value=firmware_fixture())
        result = await self.manager.bootstrap("owner")
        self.assertEqual(result["capabilities"]["factoryResetMethod"], "google-usb-file")
        self.assertEqual(result["capabilities"]["wifiProvisioningMethod"], "native-guided")
        self.assertTrue(result["capabilities"]["factoryReset"])
        self.manager.catalog["capabilities"]["factoryResetMethod"] = "unknown-reset"
        with self.assertRaisesRegex(HomeAssistantError, "unsupported"):
            await self.manager.bootstrap("owner")

    async def test_wizard_and_payload_urls_change_with_verified_archive(self):
        self.manager.catalog = catalog_fixture()[1]
        self.manager.async_prepare = AsyncMock()
        self.manager.async_firmware = AsyncMock(return_value=firmware_fixture())
        first = await self.manager.bootstrap("owner")
        digest = self.manager.catalog["archive"]["sha256"]
        self.assertEqual(first["installer_url"], f"/plumage_usb/{digest}/web/index.html")
        for name, item in first["manifest"]["files"].items():
            if name == "bundle":
                self.assertEqual(item["url"], firmware_fixture()["url"])
                continue
            self.assertTrue(item["url"].startswith(f"/plumage_usb/{digest}/assets/"))
        self.manager.catalog["archive"]["sha256"] = "f" * 64
        second = await self.manager.bootstrap("owner")
        self.assertNotEqual(first["installer_url"], second["installer_url"])
        for name, item in first["manifest"]["files"].items():
            if name == "bundle":
                self.assertEqual(item["url"], second["manifest"]["files"][name]["url"])
            else:
                self.assertNotEqual(item["url"], second["manifest"]["files"][name]["url"])

    async def test_new_sessions_resolve_latest_while_existing_attempt_keeps_selected_release(self):
        self.manager.catalog = catalog_fixture()[1]
        self.manager.async_prepare = AsyncMock()
        first_target = firmware_fixture()
        newer_target = firmware_fixture("v1.15.0", "d" * 64, "e" * 64)
        self.manager.async_firmware = AsyncMock(side_effect=[first_target, newer_target])
        first = await self.manager.bootstrap("owner")
        first_session = self.manager.sessions[first["session_id"]]
        self.assertEqual(first["manifest"]["version"], "v1.14.0")
        self.assertEqual(first["manifest"]["daemonSha256"], "c" * 64)
        self.assertEqual(first["manifest"]["firmwareRelease"], first_target)
        self.assertEqual(first["manifest"]["initramfsEmbeddedBundleSha256"],
                         self.manager.catalog["preparedManifest"]["files"]["bundle"]["sha256"])
        self.assertEqual(first["manifest"]["files"]["initramfs"]["url"],
                         f"{self.manager.static_url}/assets/initramfs")
        with self.assertRaises(TypeError):
            first_session.firmware["version"] = "v0.0.0"
        first_target["version"] = "v0.0.0"
        first["manifest"]["firmwareRelease"]["version"] = "v0.0.1"
        second = await self.manager.bootstrap("owner")
        self.assertEqual(second["manifest"]["version"], "v1.15.0")
        resumed = await self.manager.bootstrap("owner", first_session.id)
        self.assertEqual(resumed["manifest"]["version"], "v1.14.0")
        self.assertEqual(self.manager.async_firmware.await_count, 2)
        with patch.object(usb_install.mqtt, "async_subscribe", AsyncMock(return_value=Mock())):
            bound = await self.manager.bind(first_session, SERIAL)
        self.assertEqual(bound["manifest"]["version"], "v1.14.0")
        first_session.receipt = {"deviceWritesStarted": False, "error": "connection interrupted"}
        retry = self.manager.new_attempt(first_session, first_session.attempt_id)
        self.assertEqual(retry["manifest"]["version"], "v1.14.0")
        self.manager.mqtt_configuration = AsyncMock(return_value={"url": "tcp://mqtt.example.test:1883"})
        configured = await self.manager.configuration(first_session, {})
        self.assertEqual(configured["options"]["version"], "v1.14.0")
        first_session.receipt = {"flashReadback": {"version": "v1.14.0", "daemonSha256": "c" * 64}}
        with self.assertRaises(HomeAssistantError):
            self.manager.installed(first_session, {"serial": SERIAL, "version": "v1.15.0", "daemonSha256": "e" * 64, "bootId": BOOT})
        self.manager.installed(first_session, {"serial": SERIAL, "version": "v1.14.0", "daemonSha256": "c" * 64, "bootId": BOOT})
        self.manager.observe(first_session, "update", SimpleNamespace(payload=json.dumps({"installed_version": "v1.15.0"}), retain=False))
        self.assertFalse(first_session.version_received)
        self.manager.observe(first_session, "update", SimpleNamespace(payload=json.dumps({"installed_version": "v1.14.0"}), retain=False))
        self.assertTrue(first_session.version_received)

    async def test_latest_lookup_or_verification_failure_does_not_create_a_session(self):
        self.manager.catalog = catalog_fixture()[1]
        self.manager.async_prepare = AsyncMock()
        before = set(self.manager.sessions)
        for reason in ("lookup failed", "signature did not verify", "no compatible Gen3 asset"):
            with self.subTest(reason=reason):
                self.manager.async_firmware = AsyncMock(side_effect=HomeAssistantError(reason))
                with self.assertRaisesRegex(HomeAssistantError, reason):
                    await self.manager.bootstrap("owner")
                self.assertEqual(set(self.manager.sessions), before)

    async def test_reset_started_is_bound_to_serial_attempt_and_supported_method(self):
        args = self.google_reset()
        for changed in ({"serial": "OTHER-SPARE"}, {"attemptId": "another-attempt"}, {"method": "native-guided"}):
            with self.subTest(changed=changed), self.assertRaises(HomeAssistantError):
                self.manager.reset_started(self.session, {**args, **changed})
            self.assertFalse(self.session.reset_started)
        self.session.serial = None
        with self.assertRaises(HomeAssistantError):
            self.manager.reset_started(self.session, args)
        self.session.serial = SERIAL
        self.manager.catalog["capabilities"]["factoryResetMethod"] = "native-guided"
        with self.assertRaises(HomeAssistantError):
            self.manager.reset_started(self.session, args)

    async def test_reset_marker_survives_receipts_and_blocks_uncertain_retry(self):
        args = self.google_reset()
        result = self.manager.reset_started(self.session, args)
        self.assertTrue(result["resetStarted"])
        self.assertFalse(result["resetDataErasureVerified"])
        self.manager.receipt(self.session, {"expectedSerial": SERIAL, "attemptId": self.session.attempt_id,
                                          "deviceWritesStarted": False, "error": "copy interrupted"})
        self.assertTrue(self.session.receipt["deviceWritesStarted"])
        self.assertEqual(self.session.receipt["resetStarted"]["attemptId"], self.session.attempt_id)
        with self.assertRaisesRegex(HomeAssistantError, "already started"):
            self.manager.reset_started(self.session, args)
        with self.assertRaises(HomeAssistantError):
            self.manager.new_attempt(self.session, self.session.attempt_id)
        with self.assertRaisesRegex(HomeAssistantError, "reset and native setup"):
            self.submitted()

    async def test_google_reset_confirmation_requires_started_marker_and_truthful_evidence(self):
        args = self.google_reset()
        self.manager.mqtt_configuration = AsyncMock(return_value={"url": "tcp://mqtt.example.test:1883"})
        data = {"factoryReset": True, "factoryResetConfirmed": True, "resetEvidence": self.reset_evidence()}
        with self.assertRaisesRegex(HomeAssistantError, "Google USB"):
            await self.manager.configuration(self.session, data)
        self.manager.reset_started(self.session, args)
        for changed in ({"resetEvidence": None}, {"resetEvidence": {**self.reset_evidence(), "serial": "OTHER-SPARE"}},
                        {"resetEvidence": {**self.reset_evidence(), "requestFileVerified": False}},
                        {"resetEvidence": {**self.reset_evidence(), "safeEjectUserConfirmed": False}},
                        {"resetEvidence": {**self.reset_evidence(), "initialSetupUserConfirmed": False}},
                        {"resetEvidence": {**self.reset_evidence(), "networkUserConfirmed": False}},
                        {"resetEvidence": {**self.reset_evidence(), "resetDataErasureVerified": True}}):
            with self.subTest(changed=changed), self.assertRaisesRegex(HomeAssistantError, "Google USB"):
                await self.manager.configuration(self.session, {**data, **changed})
        with self.assertRaisesRegex(HomeAssistantError, "reset already started"):
            await self.manager.configuration(self.session, {"factoryReset": False})
        self.manager.mqtt_configuration.assert_not_awaited()
        result = await self.manager.configuration(self.session, data)
        self.assertTrue(result["factoryReset"])
        self.assertEqual(self.session.receipt["resetEvidence"], self.reset_evidence())
        self.assertFalse(self.session.receipt["resetEvidence"]["resetDataErasureVerified"])
        self.manager.receipt(self.session, {"expectedSerial": SERIAL, "attemptId": self.session.attempt_id,
                                          "deviceWritesStarted": True,
                                          "flashReadback": {"version": "v1.13.0", "daemonSha256": DAEMON}})
        self.assertEqual(self.session.receipt["resetEvidence"], self.reset_evidence())
        self.submitted()
        for suffix, value in (("privacy", {"boot_id": BOOT}), ("update", {"installed_version": "v1.13.0"}), ("state", STATE)):
            self.report(suffix, value)
        await asyncio.gather(*self.tasks)
        self.flow.assert_awaited_once()

    async def test_legacy_native_guided_catalog_remains_compatible(self):
        self.manager.catalog["capabilities"] = {"factoryReset": True, "factoryResetMethod": "native-guided"}
        self.manager.mqtt_configuration = AsyncMock(return_value={"url": "tcp://mqtt.example.test:1883"})
        result = await self.manager.configuration(self.session, {"factoryReset": True, "factoryResetConfirmed": True})
        self.assertTrue(result["factoryReset"])
        self.assertFalse(self.session.reset_started)
        self.assertIsNone(self.session.reset_evidence)

    async def test_google_reset_observed_return_preserves_evidence_without_user_confirmations(self):
        args = self.google_reset()
        self.manager.reset_started(self.session, args)
        self.manager.mqtt_configuration = AsyncMock(return_value={"url": "tcp://mqtt.example.test:1883"})
        for source in ("usb-descriptor", "usb-storage"):
            with self.subTest(source=source):
                evidence = self.observed_reset_evidence(source)
                result = await self.manager.configuration(self.session, {"factoryReset": True, "resetEvidence": evidence})
                self.assertTrue(result["factoryReset"])
                self.assertEqual(self.session.reset_evidence, evidence)
                self.assertEqual(self.session.receipt["resetEvidence"], evidence)
                for key in ("safeEjectUserConfirmed", "initialSetupUserConfirmed", "networkUserConfirmed"):
                    self.assertNotIn(key, self.session.reset_evidence)
                self.flow.assert_not_awaited()

        self.manager.receipt(self.session, {"expectedSerial": SERIAL, "attemptId": self.session.attempt_id,
                                          "deviceWritesStarted": True,
                                          "flashReadback": {"version": "v1.13.0", "daemonSha256": DAEMON}})
        self.assertEqual(self.session.receipt["resetEvidence"], self.observed_reset_evidence("usb-storage"))
        self.submitted()
        for suffix, value in (("privacy", {"boot_id": BOOT}), ("update", {"installed_version": "v1.13.0"}), ("state", STATE)):
            self.report(suffix, value, retained=True)
        self.flow.assert_not_awaited()
        for suffix, value in (("privacy", {"boot_id": BOOT}), ("update", {"installed_version": "v1.13.0"}), ("state", STATE)):
            self.report(suffix, value)
        await asyncio.gather(*self.tasks)
        self.flow.assert_awaited_once()

    async def test_google_reset_observed_return_rejects_missing_or_mismatched_evidence(self):
        args = self.google_reset()
        self.manager.mqtt_configuration = AsyncMock(return_value={"url": "tcp://mqtt.example.test:1883"})
        evidence = self.observed_reset_evidence()
        data = {"factoryReset": True, "resetEvidence": evidence}
        with self.assertRaisesRegex(HomeAssistantError, "Google USB"):
            await self.manager.configuration(self.session, data)
        self.manager.reset_started(self.session, args)
        without_restart = {key: value for key, value in evidence.items() if key != "restartObserved"}
        invalid = [without_restart, *({**evidence, **changed} for changed in (
            {"method": "native-guided"}, {"serial": "OTHER-SPARE"}, {"requestFileVerified": False},
            {"restartObserved": False}, {"sameSerialConfirmed": False}, {"networkSetupDeferred": False},
            {"restartIdentitySource": "unknown"}, {"restartIdentitySource": ["usb-descriptor"]},
            {"resetDataErasureVerified": True},
        ))]
        for invalid_evidence in invalid:
            with self.subTest(evidence=invalid_evidence), self.assertRaisesRegex(HomeAssistantError, "Google USB"):
                await self.manager.configuration(self.session, {**data, "resetEvidence": invalid_evidence})
            self.assertIsNone(self.session.reset_evidence)
        self.manager.mqtt_configuration.assert_not_awaited()

    async def test_prebind_receipt_can_record_ram_progress_but_not_firmware_writes(self):
        self.session.serial = None
        receipt = {"expectedSerial": None, "attemptId": self.session.attempt_id,
                   "deviceWritesStarted": False, "recoveryTransferStarted": True}
        self.manager.receipt(self.session, receipt)
        self.assertTrue(self.session.receipt["recoveryTransferStarted"])
        with self.assertRaises(HomeAssistantError):
            self.manager.receipt(self.session, {**receipt, "deviceWritesStarted": True})
        with self.assertRaises(HomeAssistantError):
            self.submitted()

    async def test_mqtt_tls_uses_the_native_tcp_url_and_separate_tls_setting(self):
        self.entries.append(SimpleNamespace(data={"broker": "mqtt.example.test", "port": 8883,
                                                   "certificate": "auto", "username": "fixture-user",
                                                   "password": "fixture-password"}, options={}))
        settings = await self.manager.mqtt_configuration()
        self.assertEqual(settings["url"], "tcp://mqtt.example.test:8883")
        self.assertTrue(settings["tls"])
        self.assertEqual(settings["password"], "fixture-password")
        self.entries[0].data["broker"] = "core-mosquitto"
        with patch.object(usb_install, "get_url", return_value="http://192.0.2.10:8123"):
            self.assertEqual((await self.manager.mqtt_configuration())["url"], "tcp://192.0.2.10:8883")


if __name__ == "__main__":
    unittest.main()
