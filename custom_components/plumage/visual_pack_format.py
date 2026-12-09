"""HA-independent authoring preflight for controller renderer API 1.

The firmware's Pack::parse remains authoritative for SVG, font and PNG decoding.
This module checks the declarative structure and allocation bounds before any
local transfer and is also used by tools/validate_visual_packs.py.
"""

from __future__ import annotations

import base64
import json
import math
import re
from typing import Any

API = 1
MAX_BYTES = 1024 * 1024
CHUNK_BYTES = 16 * 1024
MAX_PACKS = 64
MAX_CATALOG_BYTES = 16 * MAX_BYTES

_ID = re.compile(r"[a-z0-9-]{1,80}\Z")
_KEY = re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
_COLOR = re.compile(r"#[0-9A-Fa-f]{6}\Z")
_DOCUMENT = {"api", "id", "name", "version", "native_style", "palette", "scenes", "glyphs", "images", "fonts"}
_NODES = {
    "op", "x", "y", "x2", "y2", "width", "height", "radius", "size", "box_size",
    "color", "opacity", "text", "path", "name", "source", "font", "align", "max_width", "spacing", "when",
}
_OPS = {"native", "rect", "circle", "line", "text", "path", "icon", "image"}
_FONTS = {"regular", "medium", "digits", "clock"}


def _object(value: Any, allowed: set[str], label: str) -> dict:
    if not isinstance(value, dict) or value.keys() - allowed:
        raise ValueError(f"{label}: invalid object or unknown fields")
    return value


def _string(value: Any, maximum: int, label: str, *, nonempty: bool = False) -> str:
    if not isinstance(value, str) or len(value.encode("utf-8")) > maximum or nonempty and not value:
        raise ValueError(f"{label}: invalid string")
    return value


def _number(value: Any, minimum: float, maximum: float, label: str) -> float:
    try:
        valid = type(value) in (int, float) and math.isfinite(value) and minimum <= value <= maximum
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f"{label}: number out of bounds")
    return value


def _resources(document: dict, name: str, maximum: int) -> dict:
    values = document.get(name, {})
    if not isinstance(values, dict) or len(values) > maximum or any(not _KEY.fullmatch(key) for key in values):
        raise ValueError(f"{name}: invalid resource keys or count")
    return values


def _vector(value: Any, box_size: Any, label: str) -> None:
    _string(value, 16 * 1024, label, nonempty=True)
    _number(box_size, 1, 4096, f"{label} box_size")


def _base64(value: Any, label: str) -> bytes:
    if not isinstance(value, str):
        raise ValueError(f"{label}: base64 string required")
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, UnicodeError) as error:
        raise ValueError(f"{label}: invalid base64") from error


def _constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON constant {value}")


def validate_definition(data: bytes) -> dict:
    """Return a preflighted document; decoding semantics belong to Thaw."""
    if not data or len(data) > MAX_BYTES:
        raise ValueError("visual pack must contain at most 1 MiB")
    try:
        document = _object(json.loads(data, parse_constant=_constant), _DOCUMENT, "pack")
    except (RecursionError, UnicodeError) as error:
        raise ValueError("invalid UTF-8 JSON document") from error
    if type(document.get("api")) is not int or document["api"] != API:
        raise ValueError("unsupported renderer API")
    pack_id = _string(document.get("id"), 80, "id", nonempty=True)
    if not _ID.fullmatch(pack_id):
        raise ValueError("invalid pack id")
    _string(document.get("name"), 128, "name", nonempty=True)
    _string(document.get("version"), 64, "version", nonempty=True)
    if document.get("native_style", "paper") not in ("stock", "paper", "dark"):
        raise ValueError("invalid native_style")
    palette = _resources(document, "palette", 64)
    scenes = _resources(document, "scenes", 64)
    glyphs = _resources(document, "glyphs", 512)
    images = _resources(document, "images", 32)
    fonts = _resources(document, "fonts", 8)
    for name, color in palette.items():
        if not isinstance(color, str) or not _COLOR.fullmatch(color):
            raise ValueError(f"palette {name}: expected #RRGGBB")
    node_count = 0
    for name, scene in scenes.items():
        _object(scene, {"nodes"}, f"scene {name}")
        nodes = scene.get("nodes")
        if not isinstance(nodes, list) or not 1 <= len(nodes) <= 128:
            raise ValueError(f"scene {name}: expected 1..128 nodes")
        node_count += len(nodes)
        if node_count > 512:
            raise ValueError("pack exceeds 512 nodes")
        native_count = 0
        for node in nodes:
            _object(node, _NODES, f"scene {name} node")
            op = node.get("op")
            if not isinstance(op, str) or op not in _OPS:
                raise ValueError(f"scene {name}: invalid operation")
            for field in ("x", "y", "x2", "y2"):
                _number(node.get(field, 0), -960, 960, field)
            for field in ("width", "height"):
                _number(node.get(field, 1), 0, 960, field)
            _number(node.get("radius", 0), 0, 480, "radius")
            _number(node.get("size", 24), 1, 160 if op == "text" else 480, "size")
            _number(node.get("box_size", 24), -3.4028234663852886e38, 3.4028234663852886e38, "box_size")
            _number(node.get("opacity", 1), 0, 1, "opacity")
            _number(node.get("max_width", 400), 1, 960, "max_width")
            _number(node.get("spacing", 0), -32, 32, "spacing")
            for field, maximum in (("text", 1024), ("name", 256), ("source", 256), ("font", 96)):
                _string(node.get(field, ""), maximum, field)
            _string(node.get("path", ""), MAX_BYTES, "path")
            if node.get("when") is not None:
                _string(node["when"], 96, "when")
            if node.get("align", "center") not in ("left", "center", "right"):
                raise ValueError("invalid text alignment")
            color = _string(node.get("color", "$text"), MAX_BYTES, "color")
            if op not in ("native", "image"):
                if color.startswith("$"):
                    if color[1:] not in palette:
                        raise ValueError(f"missing palette token {color}")
                elif not _COLOR.fullmatch(color):
                    raise ValueError("invalid node color")
            if op == "native":
                native_count += 1
                if native_count > 1:
                    raise ValueError("only one native layer is allowed per scene")
            elif op == "path":
                _vector(node.get("path"), node.get("box_size", 24), "path")
            elif op == "text" and node.get("font", "regular") not in _FONTS | fonts.keys():
                raise ValueError("node references a missing font")
            elif op == "image":
                source = node.get("source", "")
                if not source.startswith("$") and "{" not in source and source not in images:
                    raise ValueError("node references a missing image")
    for name, glyph in glyphs.items():
        _object(glyph, {"path", "box_size"}, f"glyph {name}")
        _vector(glyph.get("path"), glyph.get("box_size", 24), f"glyph {name}")
    pixels = 0
    for name, encoded in images.items():
        image = _base64(encoded, f"image {name}")
        if len(image) < 24 or image[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"image {name}: expected PNG")
        width, height = int.from_bytes(image[16:20]), int.from_bytes(image[20:24])
        if not 0 < width <= 480 or not 0 < height <= 480:
            raise ValueError(f"image {name}: dimensions exceed 480 pixels")
        pixels += width * height
    if pixels > 1024 * 1024:
        raise ValueError("pack exceeds 1 MiPixels of decoded images")
    if sum(len(_base64(value, f"font {name}")) for name, value in fonts.items()) > 512 * 1024:
        raise ValueError("pack exceeds 512 KiB of decoded fonts")
    return document
