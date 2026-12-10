# Shared dimensional artwork

This directory contains all 96 distributed transparent PNG illustrations: 21 retained base images and 75 expanded images. Every file is listed in [catalog.json](catalog.json), with its actual SHA-256, pixel dimensions, category, description and available provenance. [Browse every image](../../../../assets/README.md#dimensional-png-artwork).

Original subjects and prompts remain attached to the 75 expanded records. The retained base images have no generation prompt or original master recorded in this repository; the catalogue states that gap explicitly. A matching SVG filename does not establish raster derivation. Existing metadata and historical hashes are preserved when the catalogue is regenerated.

All Plumage themes share this library. Home Assistant selects slugs from entity domain, device class, name, icon and device metadata. Doors, gates, garage doors and curtains use open/closed artwork that follows live state. The browser and thermostat receive the same choice. Only referenced images travel through retained MQTT topics `nestlocal/<serial>/set/art/@artwork/<slug>`; firmware can use its embedded fallback when an image is unavailable.

Room photographs come from explicitly assigned Home Assistant areas and travel separately as local RGBA data. Camera pictures and album art are also runtime content. None is included in this public library.

Project artwork is covered by the repository licence. Regenerate metadata and the root gallery with `python3 tools/generate_asset_catalog.py`; the script does not alter images.
