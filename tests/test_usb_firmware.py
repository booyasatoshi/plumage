"""Latest firmware selection and bounded signed-bundle authentication."""

import base64
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import unittest
from unittest.mock import patch

from nacl.signing import SigningKey

spec = importlib.util.spec_from_file_location(
    "plumage_usb_firmware", Path(__file__).parents[1] / "custom_components/plumage/usb_firmware.py")
firmware = importlib.util.module_from_spec(spec)
spec.loader.exec_module(firmware)

KEY = SigningKey(bytes([1]) * 32)
PUBLIC_KEY = base64.b64encode(bytes(KEY.verify_key)).decode()
VERSION = "v1.13.1"
PAYLOADS = {"assets/nestlocal": b"device service", "bin/unfr0zen-apply": b"setup engine"}


def release(version, *, draft=False, prerelease=False):
    name = f"unfr0zen-ota-diamond3-{version}.tgz"
    return {"tag_name": version, "draft": draft, "prerelease": prerelease,
            "assets": [{"name": name, "browser_download_url": f"{firmware.RELEASE_ROOT}{version}/{name}",
                        "size": 1024, "state": "uploaded"}]}


def bundle(*, manifest_update=None, payloads=None, extra=(), mode=0o755, raw_manifest=None):
    payloads = PAYLOADS if payloads is None else payloads
    manifest = {"format": 1, "device": "diamond3", "version": VERSION,
                "files": {name: {"sha256": hashlib.sha256(body).hexdigest(), "mode": 0o755}
                          for name, body in payloads.items()}, "directories": {}}
    if manifest_update:
        manifest.update(manifest_update)
    raw = json.dumps(manifest).encode() if raw_manifest is None else raw_manifest
    signature = base64.b64encode(KEY.sign(raw).signature) + b"\n"
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, body, entry_mode in [
            ("manifest.json", raw, 0o644), ("manifest.sig", signature, 0o644),
            *((name, body, mode) for name, body in payloads.items()), *extra,
        ]:
            info = tarfile.TarInfo(name)
            info.size = len(body)
            info.mode = entry_mode
            archive.addfile(info, io.BytesIO(body))
    return gzip.compress(stream.getvalue(), mtime=0)


class ReleaseSelectionTest(unittest.TestCase):
    def test_selects_highest_stable_firmware_not_web_or_prerelease(self):
        selected = firmware.select_latest_stable([
            release("v1.9.0"), release("v1.13.1"), release("v2.0.0", prerelease=True),
            release("v3.0.0", draft=True), release("web-v9.0.0"), release("v2.0.0-beta.1"),
        ])
        self.assertEqual(selected, {"version": VERSION, "size": 1024,
                                    "url": f"{firmware.RELEASE_ROOT}{VERSION}/unfr0zen-ota-diamond3-{VERSION}.tgz"})

    def test_latest_release_missing_gen3_asset_never_falls_back(self):
        newest = release("v1.14.0")
        newest["assets"] = []
        with self.assertRaisesRegex(ValueError, "Gen3"):
            firmware.select_latest_stable([release(VERSION), newest])

    def test_rejects_ambiguous_or_untrusted_asset_metadata(self):
        for change in ("duplicate", "url", "size", "state"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                item = release(VERSION)
                if change == "duplicate":
                    item["assets"].append(dict(item["assets"][0]))
                elif change == "url":
                    item["assets"][0]["browser_download_url"] = "https://example.test/untrusted.tgz"
                elif change == "size":
                    item["assets"][0]["size"] = firmware.MAX_BUNDLE + 1
                else:
                    item["assets"][0]["state"] = "new"
                firmware.select_latest_stable([item])

    def test_no_stable_or_ambiguous_newest_release_is_an_error(self):
        for entries in ([], [release("web-v1.2.0")], [release(VERSION), release(VERSION)]):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                firmware.select_latest_stable(entries)


class FirmwareBundleTest(unittest.TestCase):
    def test_authenticates_exact_inventory_and_derives_service_digest(self):
        data = bundle()
        result = firmware.verify_firmware_bundle(data, VERSION, PUBLIC_KEY)
        self.assertEqual(result, {"version": VERSION, "device": "diamond3", "publicKey": PUBLIC_KEY,
                                  "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                                  "daemonSha256": hashlib.sha256(PAYLOADS["assets/nestlocal"]).hexdigest()})

    def test_rejects_wrong_version_device_format_or_key(self):
        for update in ({"version": "v1.13.0"}, {"device": "j49"}, {"format": 2}, {"format": True}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                firmware.verify_firmware_bundle(bundle(manifest_update=update), VERSION, PUBLIC_KEY)
        other = base64.b64encode(bytes(SigningKey(bytes([2]) * 32).verify_key)).decode()
        with self.assertRaisesRegex(ValueError, "authenticate"):
            firmware.verify_firmware_bundle(bundle(), VERSION, other)

    def test_rejects_wrong_member_digest_mode_and_missing_service(self):
        changed = {name: {"sha256": "0" * 64, "mode": 0o755} for name in PAYLOADS}
        for data in (bundle(manifest_update={"files": changed}), bundle(mode=0o644),
                     bundle(payloads={"bin/unfr0zen-apply": b"setup engine"})):
            with self.subTest(data=data[:20]), self.assertRaises(ValueError):
                firmware.verify_firmware_bundle(data, VERSION, PUBLIC_KEY)

    def test_rejects_unknown_duplicate_and_traversal_members(self):
        for extra in (("unknown", b"extra", 0o644), ("assets/nestlocal", b"duplicate", 0o755),
                      ("../outside", b"outside", 0o644), ("/outside", b"outside", 0o644)):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                firmware.verify_firmware_bundle(bundle(extra=[extra]), VERSION, PUBLIC_KEY)
        with self.assertRaises(ValueError):
            firmware.verify_firmware_bundle(bundle(manifest_update={"directories": {"../outside": 0o755}}),
                                            VERSION, PUBLIC_KEY)

    def test_rejects_nonregular_members(self):
        source = gzip.decompress(bundle())
        destination = io.BytesIO()
        with tarfile.open(fileobj=io.BytesIO(source), mode="r:") as existing:
            with tarfile.open(fileobj=destination, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                for info in existing:
                    archive.addfile(info, existing.extractfile(info))
                link = tarfile.TarInfo("link")
                link.type = tarfile.SYMTYPE
                link.linkname = "assets/nestlocal"
                archive.addfile(link)
        with self.assertRaises(ValueError):
            firmware.verify_firmware_bundle(gzip.compress(destination.getvalue()), VERSION, PUBLIC_KEY)

    def test_rejects_bad_gzip_truncation_and_trailing_tar_content(self):
        for data in (b"not gzip", bundle()[:-5], gzip.compress(gzip.decompress(bundle()) + b"unexpected")):
            with self.subTest(data=data[:20]), self.assertRaises(ValueError):
                firmware.verify_firmware_bundle(data, VERSION, PUBLIC_KEY)

    def test_decompression_limit_is_enforced_before_tar_parsing(self):
        with patch.object(firmware, "MAX_UNPACKED", 1024), self.assertRaisesRegex(ValueError, "unpacked"):
            firmware.verify_firmware_bundle(gzip.compress(b"\0" * 4096), VERSION, PUBLIC_KEY)

    def test_duplicate_manifest_keys_are_rejected_even_when_signed(self):
        raw = b'{"format":1,"format":1,"device":"diamond3","version":"v1.13.1","files":{}}'
        with self.assertRaisesRegex(ValueError, "duplicate keys"):
            firmware.verify_firmware_bundle(bundle(raw_manifest=raw), VERSION, PUBLIC_KEY)


if __name__ == "__main__":
    unittest.main()
