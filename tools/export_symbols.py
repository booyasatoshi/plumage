#!/usr/bin/env python3
"""Export the exact symbol subset from an identified Thaw source revision.

Reads Git objects only. It never builds, installs or contacts thermostat firmware.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import zlib

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = "crates/nestlocal/src/ui/icons.deflate"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    commit = subprocess.check_output(
        ["git", "rev-parse", f"{args.revision}^{{commit}}"], cwd=args.source_repo, text=True
    ).strip()
    packed = subprocess.check_output(["git", "show", f"{commit}:{SOURCE_PATH}"], cwd=args.source_repo)
    rows = zlib.decompress(packed, -15).decode().splitlines()
    symbols = []
    for row in rows:
        name, side, path = row.split("\t", 2)
        size = int(side)
        symbols.append({"name": name, "view_box": f"0 {-size if size == 960 else 0} {size} {size}", "path": path})
    families = dict(sorted(Counter(item["name"].split(":", 1)[0] for item in symbols).items()))
    catalogue = {
        "description": "Exact glyph subset embedded in the identified Thaw release, not the entire upstream icon libraries.",
        "glyph_count": len(symbols),
        "families": families,
        "source": {"repository": "https://github.com/booyasatoshi/thaw", "revision": args.revision,
                   "commit": commit, "path": SOURCE_PATH, "sha256": hashlib.sha256(packed).hexdigest()},
        "license": "Apache-2.0",
        "symbols": symbols,
    }
    output = ROOT / "custom_components/plumage/frontend/symbols"
    output.mkdir(parents=True, exist_ok=True)
    (output / "catalog.json").write_text(json.dumps(catalogue, indent=2) + "\n")
    gallery = ROOT / "assets/symbols"
    gallery.mkdir(parents=True, exist_ok=True)
    lines = ["# Complete thermostat symbol set", "",
             f"This index lists every one of the **{len(symbols):,} glyphs** embedded in Thaw {args.revision}.",
             "The exact SVG paths and view boxes are available in the",
             "[machine-readable catalogue](../../custom_components/plumage/frontend/symbols/catalog.json).",
             "This is the thermostat's supported subset of Material Design Icons and Material Symbols.",
             "Home Assistant may offer other icons that the thermostat replaces with a fallback.", "",
             "Glyph names travel in card data. The glyph renderer and this symbol subset are already",
             "embedded in Thaw; Plumage does not upload this pack to replace device firmware.", "",
             "The reference catalogue is included in Plumage's component and artwork download for inspection.",
             "The browser uses Home Assistant's own icon components for ordinary glyph previews.", "",
             "[License and attribution](../../custom_components/plumage/frontend/symbols/README.md)", "",
             "| Family | Glyphs |", "| --- | ---: |"]
    lines.extend(f"| `{family}` | {count:,} |" for family, count in families.items())
    for family in families:
        lines.extend(["", f"## {family}", ""])
        lines.extend(f"- `{item['name']}`" for item in symbols if item["name"].startswith(family + ":"))
    (gallery / "README.md").write_text("\n".join(lines) + "\n")
    print(f"Exported {len(symbols):,} symbols from Thaw {args.revision} ({commit[:12]})")


if __name__ == "__main__":
    main()
