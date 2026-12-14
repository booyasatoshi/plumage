#!/usr/bin/env python3
"""Inspect Plumage package integrity and compare byte hashes without HA access.

This reads source/assets; it never contacts Home Assistant, MQTT, or a Nest.
Use --write-inventory outside the component to save its complete file hashes,
--compare-inventory to compare a live installation's hashes, and --release-zip
to compare the distributed component with this checkout.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import zipfile


REPOSITORY = Path(__file__).resolve().parents[1]
COMPONENT = REPOSITORY / "custom_components" / "plumage"
REQUIRED = (
    "__init__.py", "config_flow.py", "const.py", "manifest.json", "panel.py", "visual_packs.py",
    "strings.json", "translations/en.json", "frontend/plumage-panel.js", "usb_install.py",
    "frontend/plumage-usb-install.js", "usb_installer_release.json",
    "frontend/plumage-schedule-card.js", "frontend/artwork/catalog.json",
    "frontend/fonts/DMSans-Regular.ttf", "frontend/fonts/DMSans-Medium.ttf",
    "frontend/fonts/Outfit-Light.ttf", "frontend/fonts/DMSans-OFL.txt",
    "frontend/fonts/Outfit-OFL.txt", "frontend/illustrations/METEOCONS-LICENSE.txt",
    "brand/icon.png", "brand/icon@2x.png", "brand/logo.png", "brand/logo@2x.png",
)


def included(path: PurePosixPath) -> bool:
    return "__pycache__" not in path.parts and path.suffix != ".pyc"


def digest(data: bytes) -> dict[str, str | int]:
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def inventory(component: Path, errors: list[str]) -> dict:
    files = {}
    for path in sorted(component.rglob("*")):
        relative = path.relative_to(component).as_posix()
        if not included(PurePosixPath(relative)):
            continue
        if path.is_symlink():
            errors.append(f"Component contains a symlink: {relative}")
        elif path.is_file():
            files[relative] = digest(path.read_bytes())
    for name in REQUIRED:
        if name not in files:
            errors.append(f"Missing required component file: {name}")
    manifest = json.loads((component / "manifest.json").read_text())
    version = manifest.get("version", "")
    if manifest.get("domain") != "plumage":
        errors.append("Integration manifest domain must be plumage")
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", version):
        errors.append("Integration manifest version must use semantic versioning")
    return {"domain": "plumage", "version": version, "file_count": len(files), "files": files}


def semantic_slugs(component: Path) -> set[str]:
    """Read the literal CATALOG without importing the HA integration."""
    tree = ast.parse((component / "artwork.py").read_text())
    for node in tree.body:
        if not isinstance(node, ast.Assign) or not any(
            isinstance(target, ast.Name) and target.id == "CATALOG" for target in node.targets
        ):
            continue
        call = node.value
        if isinstance(call, ast.Call) and call.args:
            expression = call.args[0]
            if isinstance(expression, ast.Call) and isinstance(expression.func, ast.Attribute):
                value = expression.func.value
                if expression.func.attr == "split" and isinstance(value, ast.Constant) and isinstance(value.value, str):
                    return set(value.value.split())
    raise ValueError("Cannot read literal semantic artwork CATALOG")


def check_catalogue(component: Path, files: dict, errors: list[str]) -> dict:
    catalogue = json.loads((component / "frontend/artwork/catalog.json").read_text())
    records = catalogue.get("assets", [])
    names, slugs = set(), set()
    for asset in records:
        name, slug = asset.get("file", ""), asset.get("slug", "")
        relative = PurePosixPath(name)
        if not name or relative.is_absolute() or ".." in relative.parts or len(relative.parts) != 1:
            errors.append(f"Invalid artwork catalogue path: {name!r}")
            continue
        if name in names or slug in slugs:
            errors.append(f"Duplicate artwork catalogue record: {slug!r}/{name!r}")
        names.add(name)
        slugs.add(slug)
        if not slug or name != f"{slug}.png":
            errors.append(f"Artwork slug and filename differ: {slug!r}/{name!r}")
        key = f"frontend/artwork/{name}"
        if key not in files:
            errors.append(f"Missing catalogue artwork: {key}")
            continue
        actual = files[key]
        if asset.get("sha256") != actual["sha256"]:
            errors.append(f"Catalogue SHA256 differs: {key}")
        if "bytes" in asset and asset["bytes"] != actual["bytes"]:
            errors.append(f"Catalogue byte count differs: {key}")
        data = (component / key).read_bytes()
        if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
            errors.append(f"Invalid PNG header: {key}")
            continue
        width, height = struct.unpack(">II", data[16:24])
        if asset.get("size") != [width, height]:
            errors.append(f"Catalogue dimensions differ: {key}")
        if width != height or not 0 < width <= 512 or data[24:26] != bytes([8, 6]):
            errors.append(f"Artwork requires square 8-bit RGBA PNG at most 512px: {key}")
        if actual["bytes"] > 1_048_576:
            errors.append(f"Artwork exceeds the MQTT publisher's 1 MiB bound: {key}")
    actual_names = {
        PurePosixPath(name).name for name in files
        if name.startswith("frontend/artwork/") and name.endswith(".png")
    }
    for name in sorted(actual_names - names):
        errors.append(f"PNG absent from artwork catalogue: {name}")
    semantic = semantic_slugs(component)
    for slug in sorted(semantic - slugs):
        errors.append(f"Semantic CATALOG slug has no artwork catalogue record: {slug}")
    return {"records": len(records), "png_files": len(actual_names), "semantic_slugs": len(semantic)}


def check_static_refs(component: Path, files: dict, errors: list[str]) -> None:
    """Check literal frontend URLs; dynamic artwork is covered by the catalogue."""
    for name in ("frontend/plumage-panel.js", "frontend/plumage-schedule-card.js"):
        text = (component / name).read_text()
        for relative in re.findall(r"/plumage_static/([A-Za-z0-9_./@-]+\.(?:ttf|png|svg|js|json))", text):
            key = f"frontend/{relative}"
            if ".." in PurePosixPath(relative).parts or key not in files:
                errors.append(f"Missing or unsafe static frontend reference in {name}: {relative}")


def check_repository_assets(component: Path, errors: list[str]) -> dict | None:
    """Inspect the broader source inventory when the component is in its repo."""
    repository = component.parent.parent
    path = repository / "assets/catalog.json"
    if not path.is_file():
        return None
    catalogue = json.loads(path.read_text())
    records = catalogue.get("files", [])
    seen = set()
    for record in records:
        name = record["path"]
        relative = PurePosixPath(name)
        target = repository / name
        if relative.is_absolute() or ".." in relative.parts or target.is_symlink():
            errors.append(f"Unsafe repository asset path: {name}")
            continue
        if name in seen:
            errors.append(f"Duplicate repository asset record: {name}")
        seen.add(name)
        if not target.is_file():
            errors.append(f"Missing repository asset: {name}")
            continue
        actual = digest(target.read_bytes())
        if actual["sha256"] != record.get("sha256") or actual["bytes"] != record.get("bytes"):
            errors.append(f"Repository asset inventory differs: {name}")
    if catalogue.get("file_count") != len(records):
        errors.append("Repository asset inventory file_count differs from its records")
    distributed = {
        file.relative_to(repository).as_posix() for file in component.rglob("*")
        if file.is_file() and (file.suffix in (".png", ".svg", ".ttf")
                              or file.parent.name == "visual-packs" and file.suffix == ".json")
    }
    for name in sorted(distributed - seen):
        errors.append(f"Distributed visual asset absent from repository inventory: {name}")
    themes_path = component / "frontend/themes/catalog.json"
    if themes_path.is_file():
        themes = json.loads(themes_path.read_text())
        ids = [theme["id"] for theme in themes.get("themes", [])]
        if len(ids) != len(set(ids)) or themes.get("theme_count") != len(ids):
            errors.append("Theme catalogue IDs or theme_count are inconsistent")
        if set(ids) != {"cobalt", "juniper", "ember", "aurora", "plumage", "nest"}:
            errors.append("Theme catalogue must describe all six supported presets")
        source = (themes_path.parent / themes.get("source", "")).resolve()
        if not source.is_relative_to(component) or not source.is_file():
            errors.append("Theme catalogue source is missing or outside the component")
    else:
        errors.append("Repository inventory requires a distributed theme catalogue")
    return {"records": len(records), "distributed_visual_files": len(distributed)}


def compare(expected: dict, actual: dict, label: str, errors: list[str]) -> dict:
    def sha(value):
        return value.get("sha256") if isinstance(value, dict) else value

    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    changed = sorted(name for name in set(expected) & set(actual) if sha(expected[name]) != sha(actual[name]))
    for kind, paths in (("missing", missing), ("extra", extra), ("different", changed)):
        for name in paths:
            errors.append(f"{label} {kind}: {name}")
    return {"matches": not (missing or extra or changed), "files": len(actual),
            "missing": missing, "extra": extra, "different": changed}


def release_files(path: Path, errors: list[str]) -> tuple[dict, str | None]:
    files, version = {}, None
    with zipfile.ZipFile(path) as package:
        for member in package.infolist():
            relative = PurePosixPath(member.filename)
            if relative.is_absolute() or ".." in relative.parts or "\\" in member.filename:
                errors.append(f"Unsafe release archive path: {member.filename}")
                continue
            if member.is_dir() or not included(relative):
                continue
            if member.filename in files:
                errors.append(f"Duplicate release archive path: {member.filename}")
            data = package.read(member)
            files[member.filename] = digest(data)
            if member.filename == "manifest.json":
                version = json.loads(data).get("version")
        if "LICENSE" not in package.namelist():
            errors.append("Release archive is missing LICENSE")
    return files, version


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component", type=Path, default=COMPONENT)
    parser.add_argument("--release-zip", type=Path)
    parser.add_argument("--compare-inventory", type=Path, help="JSON files map or an inventory with a files map")
    parser.add_argument("--write-inventory", type=Path, help="Save all SHA256 values outside the component")
    parser.add_argument("--json", action="store_true", help="Print the complete report including file hashes")
    args = parser.parse_args()
    errors = []
    try:
        component = args.component.resolve()
        report = inventory(component, errors)
        report["artwork"] = check_catalogue(component, report["files"], errors)
        check_static_refs(component, report["files"], errors)
        assets = check_repository_assets(component, errors)
        if assets is not None:
            report["repository_assets"] = assets
        if args.release_zip:
            packaged, version = release_files(args.release_zip, errors)
            report["release"] = compare(report["files"], packaged, "Release archive", errors)
            if version != report["version"]:
                errors.append("Release archive version differs from source manifest")
        if args.compare_inventory:
            observed = json.loads(args.compare_inventory.read_text())
            actual = observed.get("files", observed)
            if not isinstance(actual, dict):
                raise ValueError("Comparison inventory must contain a files mapping")
            actual = {name: value for name, value in actual.items() if included(PurePosixPath(name))}
            report["comparison"] = compare(report["files"], actual, "Observed installation", errors)
            if observed.get("version") is not None and observed["version"] != report["version"]:
                errors.append("Observed installation version differs from source manifest")
        report.update(ok=not errors, errors=errors)
        if args.write_inventory:
            destination = args.write_inventory.resolve()
            if destination.is_relative_to(component):
                raise ValueError("Write the inventory outside the component to avoid hashing the report into itself")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            status = "OK" if report["ok"] else "FAILED"
            print(f"{status}: Plumage {report['version']}; {report['file_count']} component files; "
                  f"{report['artwork']['png_files']} artwork PNGs")
            for label in ("release", "comparison"):
                if label in report:
                    print(f"{label}: {'all SHA256 values match' if report[label]['matches'] else 'files differ'}")
            for error in errors:
                print(f"- {error}")
        return 0 if report["ok"] else 1
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        print(f"Package inspection failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
