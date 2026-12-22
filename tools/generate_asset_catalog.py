#!/usr/bin/env python3
"""Rebuild the complete asset inventory and galleries from distributed files.

Uses PNG headers and existing provenance records; never rewrites image data.
Node.js reads the panel's JavaScript object literals for the theme catalogue.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
import struct
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components/plumage"
FRONTEND = COMPONENT / "frontend"
ARTWORK = FRONTEND / "artwork"
ILLUSTRATIONS = FRONTEND / "illustrations"
THEMES = FRONTEND / "themes"
BASE_COMMIT = "0407508"
BASE_CATEGORIES = {
    "blinds": "access", "camera": "security", "fan": "air", "lamp": "lighting",
    "outdoor-light": "lighting", "scene": "status", "security": "security",
    "speaker": "audio", "thermostat": "climate", "tv": "media",
}
DESCRIPTIONS = {
    "blinds": "Window blinds", "camera": "Camera", "fan": "Desk fan", "lamp": "Desk lamp",
    "outdoor-light": "Outdoor light", "scene": "Scene control", "security": "Security system",
    "speaker": "Speaker", "thermostat": "Thermostat", "tv": "Television",
    "weather-clear-night": "Clear night", "weather-cloudy": "Cloudy weather",
    "weather-fog": "Fog", "weather-hail": "Hail", "weather-partly-cloudy": "Partly cloudy weather",
    "weather-rain": "Rain", "weather-sleet": "Sleet", "weather-snow": "Snow",
    "weather-sunny": "Sunny weather", "weather-thunder": "Thunderstorm", "weather-wind": "Wind",
}


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def metadata(path: Path) -> dict:
    content = path.read_bytes()
    result = {"sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)}
    if path.suffix == ".png":
        if content[:8] != b"\x89PNG\r\n\x1a\n" or content[12:16] != b"IHDR":
            raise ValueError(f"Not a PNG with an IHDR header: {path.relative_to(ROOT)}")
        width, height, depth, color, _, _, _ = struct.unpack(">IIBBBBB", content[16:29])
        result.update(size=[width, height], format="PNG", bit_depth=depth,
                      color_type=color, alpha_channel=color in (4, 6))
    elif path.suffix == ".svg":
        attributes = ET.fromstring(content).attrib
        result.update(format="SVG", view_box=attributes.get("viewBox"))
        if attributes.get("width") and attributes.get("height"):
            result["intrinsic_size"] = [attributes["width"], attributes["height"]]
    return result


def art_provenance(item: dict) -> dict:
    if "provenance" in item:
        return item["provenance"]
    if item.get("prompt"):
        return {
            "kind": "project-artwork-expansion",
            "record": "Original subject and generation prompt retained in this entry.",
            "prompt_recorded": True,
            "license": "GPL-3.0",
        }
    return {
        "kind": "retained-base-artwork",
        "first_integration_commit": BASE_COMMIT,
        "record": "Retained original PNG; its generation prompt and original master are not recorded in this repository.",
        "prompt_recorded": False,
        "license": "GPL-3.0",
    }


def artwork_catalog() -> dict:
    path = ARTWORK / "catalog.json"
    catalog = json.loads(path.read_text())
    previous = {item["file"]: item for item in catalog["assets"]}
    present = {path.name for path in ARTWORK.glob("*.png")}
    absent = sorted(set(previous) - present)
    if absent:
        raise ValueError(f"Recorded artwork files are missing: {', '.join(absent)}")
    assets = []
    for path in sorted(ARTWORK.glob("*.png")):
        item = dict(previous.get(path.name, {}))
        measured = metadata(path)
        if item.get("sha256") and item["sha256"] != measured["sha256"]:
            history = list(item.get("historical_sha256", []))
            if item["sha256"] not in history:
                history.append(item["sha256"])
            item["historical_sha256"] = history
        if item.get("size") and item["size"] != measured["size"]:
            history = list(item.get("historical_sizes", []))
            if item["size"] not in history:
                history.append(item["size"])
            item["historical_sizes"] = history
        item.setdefault("slug", path.stem)
        item.setdefault("file", path.name)
        item.setdefault("category", "weather" if path.stem.startswith("weather-") else BASE_CATEGORIES.get(path.stem, "other"))
        item.setdefault("subject", DESCRIPTIONS.get(path.stem, path.stem.replace("-", " ").capitalize()) + " artwork.")
        item.setdefault("description", item["subject"])
        item["provenance"] = art_provenance(item)
        item.update(measured)
        assets.append(item)
    catalog.update(schema_version=2, asset_count=len(assets), assets=assets)
    catalog["generator_scope"] = "The retained generator field describes entries with recorded prompts; retained base artwork has separate provenance."
    write_json(ARTWORK / "catalog.json", catalog)
    return catalog


def theme_catalog() -> dict:
    panel = FRONTEND / "plumage-panel.js"
    # Evaluate only isolated, trusted object literals, never the panel module.
    extractor = r'''
const fs = require("fs");
const source = fs.readFileSync(process.argv[1], "utf8");
const result = {};
for (const name of ["DEVICE_THEMES", "N", "P", "A", "PLUMAGE_THEMES", "PLUMAGE_GRADIENTS"]) {
  const start = source.indexOf(`const ${name} =`);
  if (start < 0) throw new Error(`Missing theme source: ${name}`);
  const begin = source.indexOf("{", start);
  let depth = 0, end = begin, quote = null, escaped = false;
  for (; end < source.length; end++) {
    const c = source[end];
    if (quote) {
      if (escaped) escaped = false;
      else if (c === "\\") escaped = true;
      else if (c === quote) quote = null;
    } else if (c === "'" || c === '"' || c === "`") quote = c;
    else if (c === "{") depth++;
    else if (c === "}" && --depth === 0) break;
  }
  result[name] = Function(`"use strict"; return (${source.slice(begin, end + 1)});`)();
}
process.stdout.write(JSON.stringify(result));
'''
    result = subprocess.run(["node", "-e", extractor, str(panel)], check=True, capture_output=True, text=True)
    constants = json.loads(result.stdout)
    descriptions = {
        "cobalt": "Blue ceramic surfaces with an azure-to-indigo diagonal gradient and amber accents.",
        "juniper": "Cream and celadon surfaces with eucalyptus and forest accents.",
        "ember": "Smoked plum surfaces with raspberry-to-copper light and warm accents.",
        "aurora": "Dark navy surfaces with cyan, violet and warm climate accents.",
        "plumage": "Warm ivory porcelain surfaces with teal and muted violet accents.",
        "nest": "Classic black surfaces, white dial markings and orange heating accents.",
    }
    themes = []
    for key, label in constants["DEVICE_THEMES"].items():
        preset = constants["PLUMAGE_THEMES"].get(key)
        palette = preset["palette"] if preset else constants[{"nest": "N", "plumage": "P", "aurora": "A"}[key]]
        theme = {
            "id": key, "name": label, "mqtt_option": label,
            "description": descriptions[key],
            "kind": "built-in-renderer-preset",
            "dark": preset["dark"] if preset else key != "plumage",
            "palette_rgb": palette,
            "source": "../plumage-panel.js",
            "artwork_catalog": "../artwork/catalog.json",
            "requires_device_support": True,
        }
        if preset:
            theme["finish"] = preset["finish"]
        if key in constants["PLUMAGE_GRADIENTS"]:
            theme["gradient"] = constants["PLUMAGE_GRADIENTS"][key]
        if key == "plumage":
            theme["identity_note"] = "The stable preview id remains plumage; the visible name and MQTT option are Porcelain."
        themes.append(theme)
    catalog = {
        "schema_version": 1,
        "theme_count": len(themes),
        "source": "../plumage-panel.js",
        "packaging": "This catalogue describes retained native preview presets. Separately, frontend/visual-packs contains installable controller scene/font/glyph definitions consumed by Thaw renderer API 1 and the browser; see docs/VISUAL_PACKS.md.",
        "themes": themes,
    }
    write_json(THEMES / "catalog.json", catalog)
    return catalog


def full_catalog(art: dict, themes: dict) -> dict:
    files = []
    for path in sorted(COMPONENT.rglob("*")):
        catalogue_paths = {ARTWORK / "catalog.json", THEMES / "catalog.json", FRONTEND / "symbols/catalog.json"}
        if not path.is_file() or (path.suffix not in (".png", ".svg", ".ttf") and path not in catalogue_paths and not (path.parent.name == "visual-packs" and path.suffix == ".json")):
            continue
        relative = path.relative_to(ROOT).as_posix()
        if path in catalogue_paths:
            group = "symbol-catalogue" if path.parent.name == "symbols" else "theme-catalogue" if path.parent == THEMES else "artwork-catalogue"
            license_name = "Apache-2.0" if group == "symbol-catalogue" else "GPL-3.0"
            provenance = {"kind": group, "record": relative}
        elif path.parent.name == "backgrounds" and path.parent.parent.name == "visual-packs":
            group, license_name = "controller-background", "GPL-3.0"
            provenance = {"kind": "deterministic-gradient", "record": "tools/generate_visual_backgrounds.py"}
        elif path.parent.name == "visual-packs":
            group, license_name = "controller-visual-pack", "GPL-3.0; OFL-1.1; Apache-2.0"
            provenance = {"kind": group, "record": "docs/VISUAL_PACKS.md", "notices": ["custom_components/plumage/frontend/fonts/DMSans-OFL.txt", "custom_components/plumage/frontend/fonts/Outfit-OFL.txt", "custom_components/plumage/frontend/symbols/Apache-2.0.txt"]}
        elif path.parent == ARTWORK:
            group, license_name = "dimensional-artwork", "GPL-3.0"
            provenance = next(item["provenance"] for item in art["assets"] if item["file"] == path.name)
        elif path.parent == ILLUSTRATIONS:
            weather = path.stem.startswith("weather-")
            group, license_name = "weather-svg" if weather else "device-svg", "MIT" if weather else "GPL-3.0"
            provenance = {
                "kind": "derived-meteocons" if weather else "original-device-svg",
                "record": "custom_components/plumage/frontend/illustrations/README.md",
            }
            if weather:
                provenance.update(upstream="https://github.com/basmilius/meteocons", upstream_package="@meteocons/svg-static 0.1.0", author="Bas Milius", notice="custom_components/plumage/frontend/illustrations/METEOCONS-LICENSE.txt")
        elif path.suffix == ".ttf":
            group, license_name = "font", "OFL-1.1"
            family = "DM Sans" if path.name.startswith("DMSans") else "Outfit"
            notice = "DMSans-OFL.txt" if family == "DM Sans" else "Outfit-OFL.txt"
            provenance = {"kind": "bundled-font", "family": family, "notice": (path.parent / notice).relative_to(ROOT).as_posix()}
        elif path == FRONTEND / "images/nest-wiring-base.png":
            group, license_name = "panel-hardware", "GPL-3.0"
            provenance = {"kind": "original-product-illustration", "record": "assets/WIRING_BACKPLATE.md"}
        else:
            group, license_name = "plumage-brand", "GPL-3.0"
            provenance = {"kind": "plumage-brand-export", "master": "assets/icon/plumage.png", "record": "assets/icon/PLUMAGE.md"}
        files.append({"path": relative, "group": group, "category": "hardware" if group == "panel-hardware" else group,
                      "description": "Unwired dimensional thermostat backplate for the dynamic reported-wiring diagram" if group == "panel-hardware" else path.stem.replace("-", " ").replace("_", " ") + " asset",
                      "license": license_name, "provenance": provenance, **metadata(path)})
    for path in sorted(FRONTEND.rglob("*.txt")):
        if "LICENSE" not in path.name.upper() and "OFL" not in path.name.upper() and path.parent.name != "symbols":
            continue
        files.append({"path": path.relative_to(ROOT).as_posix(), "group": "license-notice", "category": "license-notice", "description": path.name, **metadata(path)})
    master = ROOT / "assets/icon/plumage.png"
    files.append({"path": "assets/icon/plumage.png", "group": "plumage-brand-master", "category": "branding", "description": "Original transparent Plumage three-feather brand master", "license": "GPL-3.0", "provenance": {"kind": "original-plumage-brand", "record": "assets/icon/PLUMAGE.md"}, **metadata(master)})
    current_master = ROOT / "assets/icon/plumage-nest.png"
    files.append({"path": current_master.relative_to(ROOT).as_posix(), "group": "plumage-brand-master", "category": "branding", "description": "Current transparent Plumage feather and Nest composite master for the repository README", "license": "GPL-3.0", "provenance": {"kind": "approved-plumage-nest-brand", "record": "assets/icon/PLUMAGE.md"}, **metadata(current_master)})
    files.sort(key=lambda item: item["path"])
    catalog = {
        "schema_version": 1,
        "file_count": len(files),
        "counts": {"artwork_png": len(art["assets"]), "illustration_svg": len(list(ILLUSTRATIONS.glob("*.svg"))), "font_ttf": len(list((FRONTEND / "fonts").glob("*.ttf"))), "brand_exports_png": len(list((COMPONENT / "brand").glob("*.png"))) + 1, "brand_master_png": 2, "themes": themes["theme_count"], "controller_visual_packs": len(list((FRONTEND / "visual-packs").glob("*.json"))), "panel_hardware_png": sum(item["group"] == "panel-hardware" for item in files)},
        "artwork_catalog": "custom_components/plumage/frontend/artwork/catalog.json",
        "theme_catalog": "custom_components/plumage/frontend/themes/catalog.json",
        "scope": "Every PNG, SVG and TTF distributed in the Home Assistant component, its installable controller packs, artwork/theme/symbol catalogues and bundled licence notices, and the current and original Plumage brand masters. Per-installation room photos and remote album art are private runtime content and are excluded.",
        "files": files,
    }
    symbols_path = FRONTEND / "symbols/catalog.json"
    if symbols_path.exists():
        symbols = json.loads(symbols_path.read_text())
        catalog["symbol_catalog"] = symbols_path.relative_to(ROOT).as_posix()
        catalog["counts"]["symbol_glyphs"] = symbols.get("glyph_count", len(symbols.get("glyphs", [])))
    write_json(ROOT / "assets/catalog.json", catalog)
    return catalog


def linked_image(path: str, label: str, width: int = 96) -> str:
    safe_path = html.escape(path, quote=True)
    safe_label = html.escape(label, quote=True)
    return f'<a href="{safe_path}"><img src="{safe_path}" width="{width}" alt="{safe_label}"></a><br><code>{safe_label}</code>'


def gallery(items: list[tuple[str, str]], columns: int = 5) -> str:
    output = ['<table>']
    for offset in range(0, len(items), columns):
        row = items[offset:offset + columns]
        output.append('<tr>' + ''.join(f'<td align="center">{linked_image(path, label)}</td>' for path, label in row) + '</tr>')
    output.append('</table>')
    return '\n'.join(output)


def write_readmes(art: dict, themes: dict, all_assets: dict, *, root_only: bool = False) -> None:
    expanded = sum(bool(item.get('prompt')) for item in art['assets'])
    base = len(art['assets']) - expanded
    svg_count = all_assets['counts']['illustration_svg']
    device_svg_count = sum(not path.stem.startswith('weather-') for path in ILLUSTRATIONS.glob('*.svg'))
    weather_svg_count = svg_count - device_svg_count
    lines = [
        '# Plumage asset library', '',
        f'Browse **{len(art["assets"])} card artwork PNGs**, **{all_assets["counts"]["illustration_svg"]} SVG illustrations**, **{all_assets["counts"]["controller_visual_packs"]} controller visual packs**, the wiring illustration, Plumage identity and bundled fonts here. Click any thumbnail to open its original file. Runtime files remain in the Home Assistant component; this gallery does not duplicate them.', '',
        '[Complete file inventory and SHA-256 hashes](catalog.json) · [Artwork provenance and retained prompts](../custom_components/plumage/frontend/artwork/catalog.json) · [Theme definitions](../custom_components/plumage/frontend/themes/catalog.json)', '',
        '## Plumage identity', '',
        linked_image('icon/plumage-nest.png', 'Current Plumage feather and Nest composite', 180), '',
        'The current README logo is the approved transparent 1254 × 1254 feather-and-Nest composite, preserved byte for byte. The original three-feather master and existing Home Assistant component exports remain available below; this repository artwork refresh does not replace the installed interface logo.', '',
        linked_image('icon/plumage.png', 'Plumage three-feather master', 160), '',
        '[Identity notes](icon/PLUMAGE.md) · [256 px icon](../custom_components/plumage/brand/icon.png) · [512 px icon](../custom_components/plumage/brand/icon@2x.png) · [256 px logo](../custom_components/plumage/brand/logo.png) · [512 px logo](../custom_components/plumage/brand/logo@2x.png) · [Panel image](../custom_components/plumage/frontend/plumage-logo.png)', '',
        '## Wiring backplate', '',
        linked_image('../custom_components/plumage/frontend/images/nest-wiring-base.png', 'Unwired thermostat backplate', 240), '',
        'The Device page overlays the selected Nest’s reported connections and clear terminal labels on this unwired base. [Artwork and generation record](WIRING_BACKPLATE.md). Wire colors illustrate terminal conventions; physical insulation colors can differ.', '',
        '## Themes', '',
        'The six reference palettes are listed below; native fallback choices depend on the installed firmware. Installable controller visual packs own their palettes, ordinary card/control layouts, typography and glyph data in Plumage; Thaw supplies renderer API 1. Device acknowledgements distinguish desired selections from active packs.', '',
        '| Theme | Stable preview ID | Appearance |', '| --- | --- | --- |',
    ]
    for theme in themes['themes']:
        lines.append(f'| {theme["name"]} | `{theme["id"]}` | {theme["description"]} |')
    packs = [(path, json.loads(path.read_text())) for path in sorted((FRONTEND / 'visual-packs').glob('*.json'))]
    lines += ['', '### Installable controller visual packs', '', '[Authoring and renderer API](../docs/VISUAL_PACKS.md). These exact JSON files are consumed by the browser and compatible Nest runtime. Embedded font/glyph data retains the adjacent font and symbol notices.', '', '| Pack | ID | Version | Definition |', '| --- | --- | --- | --- |']
    for path, pack in packs:
        lines.append(f'| {pack["name"]} | `{pack["id"]}` | {pack["version"]} | [JSON](../{path.relative_to(ROOT).as_posix()}) |')
    lines += ['', 'Porcelain’s stable ID is `plumage`; its visible label and MQTT option remain `Porcelain`. [Machine-readable palettes and gradients](../custom_components/plumage/frontend/themes/catalog.json) are extracted from the panel source.', '', '## Dimensional PNG artwork', '',
              f'Every distributed artwork PNG appears below. The {expanded} expanded entries retain their original subjects and prompts. The {base} base images are recorded as retained artwork with no invented prompt or original-master provenance. PNGs and SVGs with matching names are separate visual variants; the catalogue does not claim one was rendered from the other.', '']
    for category in sorted({item['category'] for item in art['assets']}):
        items = [item for item in art['assets'] if item['category'] == category]
        lines += [f'### {category.replace("-", " ").title()} ({len(items)})', '', gallery([(f'../custom_components/plumage/frontend/artwork/{item["file"]}', item['slug']) for item in items]), '']
    lines += ['## SVG illustration pack', '',
              f'The {device_svg_count} device SVGs are retained original illustrations from the Aurora/Porcelain customization. The {weather_svg_count} weather SVGs derive from Bas Milius’s Meteocons fill set, with cropped view boxes. [SVG source and licence notes](../custom_components/plumage/frontend/illustrations/README.md) and the [Meteocons MIT notice](../custom_components/plumage/frontend/illustrations/METEOCONS-LICENSE.txt) accompany the files.', '',
              gallery([(f'../custom_components/plumage/frontend/illustrations/{path.name}', path.stem) for path in sorted(ILLUSTRATIONS.glob('*.svg'))]), '',
              '## Fonts and runtime glyphs', '',
              '| File | Use | Licence notice |', '| --- | --- | --- |',
              '| [DM Sans Regular](../custom_components/plumage/frontend/fonts/DMSans-Regular.ttf) | Labels and body text | [DM Sans OFL](../custom_components/plumage/frontend/fonts/DMSans-OFL.txt) |',
              '| [DM Sans Medium](../custom_components/plumage/frontend/fonts/DMSans-Medium.ttf) | Labels and emphasized text | [DM Sans OFL](../custom_components/plumage/frontend/fonts/DMSans-OFL.txt) |',
              '| [Outfit Light](../custom_components/plumage/frontend/fonts/Outfit-Light.ttf) | Large display numerals | [Outfit OFL](../custom_components/plumage/frontend/fonts/Outfit-OFL.txt) |', '',
              'Home Assistant resolves `mdi:` names through its own icon components. The [full symbol catalogue supplied with the supported firmware](symbols/README.md) includes the exact exported Material Design Icons and Material Symbols glyph subset, with names and SVG path data. The [machine-readable symbol pack](../custom_components/plumage/frontend/symbols/catalog.json) and adjacent Apache 2.0 notice are distributed with the integration. Active controller packs can install selected vector paths and override named glyph lookup; the full reference export is not automatically transferred. Embedded glyphs remain fallbacks. The supplied subset does not claim to contain every glyph in the external upstream libraries.', '',
              '## Provenance and regeneration', '',
              'The [artwork catalogue](../custom_components/plumage/frontend/artwork/catalog.json) records each PNG’s actual SHA-256, dimensions, category, description and available provenance. Existing prompts and subjects are preserved; an older checksum is retained in `historical_sha256` if the distributed file changes. Font and Meteocons notices keep their own terms; project artwork follows the [repository licence](../LICENSE). Room photos, camera pictures and album art are private runtime inputs and are not included.', '',
              'Run `python3 tools/generate_asset_catalog.py --root-only` for repository branding and gallery changes while preserving the installed component files. Omit `--root-only` when changing distributed artwork or theme definitions. The script reads PNG headers and existing catalogues; full regeneration also extracts theme object literals from the JavaScript source using Node.js. It never rewrites image files.', '']
    (ROOT / 'assets/README.md').write_text('\n'.join(lines))
    if root_only:
        return
    (ARTWORK / 'README.md').write_text(f'''# Shared dimensional artwork

This directory contains all {len(art['assets'])} distributed transparent PNG illustrations: {base} retained base images and {expanded} expanded images. Every file is listed in [catalog.json](catalog.json), with its actual SHA-256, pixel dimensions, category, description and available provenance. [Browse every image](../../../../assets/README.md#dimensional-png-artwork).

Original subjects and prompts remain attached to the {expanded} expanded records. The retained base images have no generation prompt or original master recorded in this repository; the catalogue states that gap explicitly. A matching SVG filename does not establish raster derivation. Existing metadata and historical hashes are preserved when the catalogue is regenerated.

All Plumage themes share this library. Home Assistant selects slugs from entity domain, device class, name, icon and device metadata. Doors, gates, garage doors and curtains use open/closed artwork that follows live state. The browser and thermostat receive the same choice. Only referenced images travel through retained MQTT topics `nestlocal/<serial>/set/art/@artwork/<slug>`; firmware can use its embedded fallback when an image is unavailable.

Room photographs come from explicitly assigned Home Assistant areas and travel separately as local RGBA data. Camera pictures and album art are also runtime content. None is included in this public library.

Project artwork is covered by the repository licence. Regenerate metadata and the root gallery with `python3 tools/generate_asset_catalog.py`; the script does not alter images.
''')
    (ILLUSTRATIONS / 'README.md').write_text(f'''# SVG illustration pack

All {svg_count} SVGs in this directory are distributed with Plumage. [Browse the full pack](../../../../assets/README.md#svg-illustration-pack); [file hashes and view boxes](../../../../assets/catalog.json) are included in the complete asset inventory.

The {device_svg_count} device illustrations (`blinds`, `camera`, `fan`, `lamp`, `outdoor-light`, `scene`, `security`, `speaker`, `thermostat`, `tv`) are retained original SVG artwork from the Aurora/Porcelain customization, under the repository’s GPL-3.0 licence.

The {weather_svg_count} `weather-*.svg` illustrations derive from Bas Milius’s [Meteocons](https://github.com/basmilius/meteocons) fill static icons, package `@meteocons/svg-static 0.1.0`, under MIT. Their view boxes were cropped to consistent visual bounds. The copyright and licence are retained in [METEOCONS-LICENSE.txt](METEOCONS-LICENSE.txt).

These SVGs are retained vector alternatives. The dimensional PNG library lives in [../artwork](../artwork/README.md) and is a separate set of artwork; matching names do not imply the PNGs were rendered from these SVGs. No unavailable generation script or undocumented provenance is required to use either pack.
''')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-only", action="store_true", help="Refresh the repository inventory/gallery without rewriting component files")
    args = parser.parse_args()
    art = json.loads((ARTWORK / "catalog.json").read_text()) if args.root_only else artwork_catalog()
    themes = json.loads((THEMES / "catalog.json").read_text()) if args.root_only else theme_catalog()
    inventory = full_catalog(art, themes)
    write_readmes(art, themes, inventory, root_only=args.root_only)
    print(json.dumps({"artwork_png": len(art["assets"]), "svg": inventory["counts"]["illustration_svg"],
                      "themes": themes["theme_count"], "inventoried_files": inventory["file_count"]}))


if __name__ == '__main__':
    main()
