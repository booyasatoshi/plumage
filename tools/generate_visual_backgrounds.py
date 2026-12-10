#!/usr/bin/env python3
"""Export deterministic pack-owned material backgrounds, with no device code.

The palette and gradient geometry come from Plumage's established preview
materials. PNGs use straight sRGB interpolation and bounded radial highlights.
Run from any directory; generated pixels and PNG compression are reproducible.
"""
from __future__ import annotations

import math
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'custom_components/plumage/frontend/visual-packs/backgrounds'
SIZE = 480

# Position, sRGB colour; highlights are (colour, centre-x, centre-y, radius, alpha).
MATERIALS = {
    'nest': {'stops': [(0, (0, 0, 0)), (1, (0, 0, 0))]},
    'porcelain': {'to': (.7, 1), 'stops': [(0, (246, 244, 238)), (.6, (246, 244, 238)), (1, (232, 240, 241))]},
    'cobalt': {'to': (1, 1), 'stops': [(0, (24, 94, 196)), (.26, (22, 70, 169)), (.56, (19, 48, 133)), (.8, (29, 30, 107)), (1, (16, 24, 77))], 'highlights': [((79, 184, 255), 50, 80, 300, .2), ((49, 159, 255), 430, 380, 300, .45)]},
    'juniper': {'to': (1, 1), 'stops': [(0, (255, 247, 214)), (.24, (239, 242, 215)), (.5, (219, 234, 208)), (.78, (180, 208, 174)), (1, (132, 181, 148))], 'highlights': [((255, 213, 129), 70, 80, 300, .21), ((58, 135, 104), 450, 390, 240, .2)]},
    'ember': {'to': (1, 1), 'stops': [(0, (88, 26, 87)), (.28, (72, 22, 65)), (.52, (51, 23, 48)), (.74, (97, 39, 49)), (1, (120, 54, 35))], 'highlights': [((203, 63, 132), 80, 90, 330, .3), ((255, 150, 65), 440, 400, 280, .3)]},
    'aurora': {'stops': [(0, (22, 85, 94)), (.5, (21, 54, 75)), (1, (68, 40, 110))], 'highlights': [((44, 231, 205), 75, 115, 410, .20), ((173, 139, 255), 390, 395, 390, .20)]},
    'studio-orbit': {'stops': [(0, (19, 39, 53)), (1, (19, 39, 53))], 'highlights': [((48, 95, 106), 380, 90, 330, .25), ((216, 235, 155), 60, 430, 310, .06)]},
}


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def colour(style, x, y):
    dx, dy = style.get('to', (0, 1))
    distance = max(0, min(1, (x / SIZE * dx + y / SIZE * dy) / (dx * dx + dy * dy)))
    stops = style['stops']
    rgb = stops[-1][1]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if distance <= b:
            rgb = mix(ca, cb, max(0, (distance - a) / (b - a)))
            break
    for tint, cx, cy, radius, opacity in style.get('highlights', []):
        distance = math.hypot(x - cx, y - cy) / radius
        if distance < 1:
            rgb = mix(rgb, tint, opacity * (1 - distance) ** 2)
    return rgb


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)


def export(name, style):
    rows = bytearray()
    for y in range(SIZE):
        rows.append(0)
        for x in range(SIZE):
            rows.extend(colour(style, x + .5, y + .5))
    header = struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(bytes(rows), 9)) + chunk(b'IEND', b'')
    (OUTPUT / f'{name}.png').write_bytes(png)
    print(f'{name}: {len(png)} bytes')


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, style in MATERIALS.items():
        export(name, style)


if __name__ == '__main__':
    main()
