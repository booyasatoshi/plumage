#!/usr/bin/env python3
"""Check controller pack structure, bounds and SHA-256 without Home Assistant.

Use --renderer /path/to/nestlocal for authoritative decoding through Thaw's
actual parser. This command reads local files and never accesses a device,
Home Assistant, MQTT or the network.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

REPOSITORY = Path(__file__).resolve().parents[1]
COMPONENT = REPOSITORY / "custom_components" / "plumage"


def _format_module():
    # Import the shared pure preflight without executing the HA integration.
    spec = importlib.util.spec_from_file_location("visual_pack_format", COMPONENT / "visual_pack_format.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate(path: Path, format_module, renderer: Path | None) -> dict:
    if not path.is_file() or path.stat().st_size > format_module.MAX_BYTES:
        raise ValueError("missing pack or file exceeds 1 MiB")
    data = path.read_bytes()
    document = format_module.validate_definition(data)
    report = {
        "file": str(path), "renderer_api": format_module.API,
        "id": document["id"], "name": document["name"], "version": document["version"],
        "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "scenes": len(document.get("scenes", {})),
        "nodes": sum(len(scene["nodes"]) for scene in document.get("scenes", {}).values()),
        **{resource: len(document.get(resource, {})) for resource in ("glyphs", "images", "fonts")},
        "validation": "preflight",
    }
    if renderer is not None:
        result = subprocess.run(
            [str(renderer.resolve()), "--validate-visual-pack", str(path.resolve())],
            capture_output=True, text=True, timeout=30, check=False,
        )
        if result.returncode:
            raise ValueError(result.stderr.strip() or "renderer rejected pack")
        parsed = json.loads(result.stdout)
        if not isinstance(parsed, dict) or any(parsed.get(key) != report[key] for key in ("id", "sha256", "bytes", "renderer_api")):
            raise ValueError("renderer identity or checksum differs from source preflight")
        report["validation"] = "renderer"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="Pack JSON files or directories")
    parser.add_argument("--renderer", type=Path, help="Built Thaw nestlocal executable; validates actual decoding")
    parser.add_argument("--json", action="store_true", help="Print machine-readable inventory")
    args = parser.parse_args()
    format_module = _format_module()
    files = []
    for path in args.paths or [COMPONENT / "frontend" / "visual-packs"]:
        files.extend(sorted(path.glob("*.json")) if path.is_dir() else [path])
    reports, errors, ids = [], [], set()
    total = 0
    if not files:
        errors.append("No pack JSON files found")
    if len(files) > format_module.MAX_PACKS:
        errors.append(f"Catalog exceeds {format_module.MAX_PACKS} packs")
    for path in files[:format_module.MAX_PACKS]:
        try:
            report = validate(path, format_module, args.renderer)
            if report["id"] in ids:
                raise ValueError("duplicate pack id")
            ids.add(report["id"])
            total += report["bytes"]
            reports.append(report)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            errors.append(f"{path}: {error}")
    if total > format_module.MAX_CATALOG_BYTES:
        errors.append("Catalog exceeds 16 MiB")
    if args.json:
        print(json.dumps({"packs": reports, "errors": errors}, indent=2))
    else:
        for report in reports:
            print(f"{report['id']}: {report['validation']} passed, {report['bytes']} bytes, sha256 {report['sha256']}")
        for error in errors:
            print(error, file=sys.stderr)
        if args.renderer is None:
            print("Preflight checks structure and bounds; use --renderer for actual SVG, font and PNG decoding.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
