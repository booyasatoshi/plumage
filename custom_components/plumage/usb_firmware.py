"""Select and authenticate public Gen3 firmware without device access."""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
from pathlib import PurePosixPath
import re
import tarfile
import zlib
from typing import Any

from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

MAX_BUNDLE = 64 * 1024 * 1024
MAX_UNPACKED = 128 * 1024 * 1024
MAX_MANIFEST = 256 * 1024
MAX_FILES = 64
VERSION = re.compile(r"v(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
RELEASE_ROOT = "https://github.com/booyasatoshi/thaw/releases/download/"


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def select_latest_stable(releases: list[dict[str, Any]]) -> dict[str, Any]:
    """Select the highest stable firmware tag, never an older fallback."""
    _require(isinstance(releases, list) and len(releases) <= 1000,
             "The Thaw release list is invalid")
    stable = []
    for release in releases:
        if not isinstance(release, dict):
            raise ValueError("The Thaw release list contains an invalid entry")
        tag = release.get("tag_name")
        match = VERSION.fullmatch(tag) if isinstance(tag, str) else None
        if match is None:
            continue
        _require(type(release.get("draft")) is bool and type(release.get("prerelease")) is bool,
                 "The Thaw release status is invalid")
        if not release["draft"] and not release["prerelease"]:
            stable.append((tuple(int(part) for part in match.groups()), release))
    _require(bool(stable), "No stable Thaw firmware release was found")
    newest = max(version for version, _release in stable)
    selected = [release for version, release in stable if version == newest]
    _require(len(selected) == 1, "The latest Thaw firmware release is ambiguous")
    release = selected[0]
    version = release["tag_name"]
    assets = release.get("assets")
    _require(isinstance(assets, list) and len(assets) <= 128,
             "The latest Thaw release asset list is invalid")
    name = f"unfr0zen-ota-diamond3-{version}.tgz"
    matches = [asset for asset in assets if isinstance(asset, dict) and asset.get("name") == name]
    _require(len(matches) == 1, "The latest Thaw release has no unique Gen3 setup bundle")
    asset = matches[0]
    url = f"{RELEASE_ROOT}{version}/{name}"
    _require(asset.get("browser_download_url") == url,
             "The latest Thaw firmware URL is not the official release asset")
    _require(type(asset.get("size")) is int and 0 < asset["size"] <= MAX_BUNDLE,
             "The latest Thaw firmware bundle size is invalid")
    _require(asset.get("state", "uploaded") == "uploaded",
             "The latest Thaw firmware bundle is not fully published")
    return {"version": version, "url": url, "size": asset["size"]}


def _path(name: Any) -> str:
    _require(isinstance(name, str) and bool(name) and "\\" not in name and "\0" not in name,
             "The firmware bundle contains an invalid path")
    path = PurePosixPath(name)
    _require(not path.is_absolute() and str(path) == name
             and not any(part in (".", "..") for part in name.split("/")),
             "The firmware bundle path is not canonical")
    return name


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for name, value in pairs:
        _require(name not in result, "The signed firmware manifest contains duplicate keys")
        result[name] = value
    return result


def verify_firmware_bundle(data: bytes, version: str, public_key: str) -> dict[str, Any]:
    """Verify the signed manifest and exact regular-file inventory in memory."""
    _require(isinstance(data, bytes) and 0 < len(data) <= MAX_BUNDLE,
             "The firmware bundle exceeds its compressed size limit")
    _require(isinstance(version, str) and VERSION.fullmatch(version) is not None,
             "The selected firmware version is invalid")
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as compressed:
            unpacked = compressed.read(MAX_UNPACKED + 1)
        _require(len(unpacked) <= MAX_UNPACKED, "The firmware bundle exceeds its unpacked size limit")
        _require(len(unpacked) % 512 == 0, "The firmware tar length is invalid")
        entries = {}
        manifest_bytes = signature = None
        with tarfile.open(fileobj=io.BytesIO(unpacked), mode="r:") as archive:
            for member in archive:
                _require(len(entries) < MAX_FILES + 2, "The firmware bundle has too many members")
                name = _path(member.name)
                _require(name not in entries and member.isfile()
                         and member.offset_data == member.offset + 512 and not member.pax_headers,
                         "The firmware bundle contains duplicate or unsupported members")
                _require(type(member.size) is int and 0 <= member.size <= MAX_UNPACKED,
                         "The firmware member size is invalid")
                _require(0 <= member.mode <= 0o777, "The firmware member mode is unsupported")
                source = archive.extractfile(member)
                _require(source is not None, "The firmware member could not be read")
                maximum = MAX_MANIFEST if name == "manifest.json" else 1024 if name == "manifest.sig" else MAX_UNPACKED
                _require(member.size <= maximum, "The firmware metadata exceeds its size limit")
                digest = hashlib.sha256()
                retained = bytearray() if name in ("manifest.json", "manifest.sig") else None
                remaining = member.size
                while remaining:
                    chunk = source.read(min(64 * 1024, remaining))
                    _require(bool(chunk), "The firmware bundle is truncated")
                    remaining -= len(chunk)
                    digest.update(chunk)
                    if retained is not None:
                        retained.extend(chunk)
                entries[name] = {"mode": member.mode, "sha256": digest.hexdigest()}
                if name == "manifest.json":
                    manifest_bytes = bytes(retained)
                elif name == "manifest.sig":
                    signature = bytes(retained)
            trailer = unpacked[archive.offset:]
            _require(len(trailer) >= 1024 and not any(trailer), "The firmware tar trailer is invalid")
        _require(manifest_bytes is not None and signature is not None,
                 "The firmware bundle lacks its signed manifest")
        key = VerifyKey(base64.b64decode(public_key, validate=True))
        key.verify(manifest_bytes, base64.b64decode(signature.strip(), validate=True))
        manifest = json.loads(manifest_bytes, object_pairs_hook=_object)
        _require(isinstance(manifest, dict) and type(manifest.get("format")) is int
                 and manifest["format"] == 1 and manifest.get("device") == "diamond3"
                 and manifest.get("version") == version,
                 "The signed firmware metadata does not match the selected Gen3 release")
        files = manifest.get("files")
        _require(isinstance(files, dict) and 1 <= len(files) <= MAX_FILES,
                 "The signed firmware inventory is invalid")
        _require(set(entries) == set(files) | {"manifest.json", "manifest.sig"},
                 "The firmware file inventory does not match its signed manifest")
        for name, expected in files.items():
            _path(name)
            _require(isinstance(expected, dict) and type(expected.get("mode")) is int
                     and 0 <= expected["mode"] <= 0o777 and isinstance(expected.get("sha256"), str)
                     and DIGEST.fullmatch(expected["sha256"]) is not None,
                     "The signed firmware file metadata is invalid")
            _require(entries[name] == {"mode": expected["mode"], "sha256": expected["sha256"]},
                     f"The firmware member did not verify: {name}")
        directories = manifest.get("directories", {})
        _require(isinstance(directories, dict) and len(directories) <= MAX_FILES,
                 "The signed firmware directory inventory is invalid")
        for name, mode in directories.items():
            _path(name)
            _require(type(mode) is int and 0 <= mode <= 0o777,
                     "The signed firmware directory mode is invalid")
        _require("assets/nestlocal" in files, "The signed firmware inventory lacks its device service")
    except (BadSignatureError, TypeError, UnicodeError, tarfile.TarError,
            EOFError, OSError, zlib.error) as error:
        raise ValueError("The Thaw firmware bundle did not authenticate") from error
    return {"version": version, "device": "diamond3", "sha256": hashlib.sha256(data).hexdigest(),
            "size": len(data), "publicKey": public_key, "daemonSha256": files["assets/nestlocal"]["sha256"]}
