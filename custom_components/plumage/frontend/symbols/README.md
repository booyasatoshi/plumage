# Thermostat symbol reference

`catalog.json` contains the exact symbol names, SVG paths and view boxes from
Thaw v1.2.1's embedded icon subset. Its source revision and binary hash are
recorded in the catalogue. Regenerate from an identified Thaw source checkout:

```sh
python3 tools/export_symbols.py --source-repo /path/to/thaw --revision v1.2.1
python3 tools/generate_asset_catalog.py
```

The set contains 1,382 Material Design Icons by Pictogrammers and 486 Material
Symbols by Google in each of six styles: outlined, rounded and sharp, with
filled and unfilled versions. Both icon projects license this material under
Apache License 2.0; the complete license is retained in `Apache-2.0.txt`.

- [Material Design Icons](https://github.com/Templarian/MaterialDesign)
- [Material Symbols](https://github.com/google/material-design-icons)

This is the complete subset supplied by that firmware release, not every icon
published by those projects. Thaw carries the glyph renderer and embedded
data; Plumage sends glyph names in MQTT card payloads. Ordinary browser glyphs
are drawn by Home Assistant's own icon components. The exported data provides
an inspectable reference alongside the shared PNG artwork and SVG illustrations.
