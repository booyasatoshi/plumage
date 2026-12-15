# Wiring backplate illustration

The Device page uses a clean, unwired dimensional backplate image and overlays
connector labels and the selected Nest's reported wires in SVG. The bitmap
contains no wiring and no connector text, so one asset supports every reported
connection set. No reference wiring is baked into the image.

- Asset: [nest-wiring-base.png](../custom_components/plumage/frontend/images/nest-wiring-base.png)
- Dimensions: 1254 × 1254, transparent RGBA PNG.
- SHA-256: `e159961564de57b7bd25bf21ff993471a5c7ff99eff54ad27411bf51a007232f`.
- Creation: built-in image generation, using a supplied product illustration
  only as a reference for geometry and materials. The output is original artwork.
- Dynamic overlays: deterministic labels, conventional terminal colors and
  selected-Nest reported connection data. Colors are illustrative; the report
  does not measure conductor insulation.
- Distribution: GPL-3.0, with the Plumage component.

## Generation prompt

Use case: product-mockup / scientific-educational UI asset. Create an ORIGINAL professional front-facing 3D product illustration of a third-generation circular learning-thermostat connector backplate, using the supplied reference ONLY for physical arrangement, material quality and overall style. This is a CLEAN, COMPLETELY UNWIRED base asset for a live software wiring diagram: NO WIRES anywhere, no cables or colored strands, not even tiny stubs. Square composition, orthographic straight-on view without tilt, entire round backplate visible with generous transparent margin. White/off-white premium molded plastic body with subtle realistic bevels, fine seams and soft studio shadows; two curved dark charcoal-gray connector banks with exactly FIVE separate terminal pads on the left and exactly FIVE separate terminal pads on the right. Clear small black wire insertion apertures on the inward edge of each pad, all facing the central opening. Symmetric layout: left terminals roughly at normalized 1000x1000 coordinates (220,300),(170,400),(155,500),(170,600),(220,700); right terminals mirror at (780,300),(830,400),(845,500),(830,600),(780,700). Central circular wire-entry hole is deep matte black, centered (500,500), radius125, empty. Top and bottom mounting screws and small top turquoise bubble level, matching plausible backplate construction; small lower display connector. IMPORTANT: every terminal pad must be completely BLANK with NO letters, NO numbers, NO symbols, NO labels. NO logo, NO brand text, NO additional text anywhere. Deterministic crisp terminal labels and color-coded wires will be added by software later, so the image itself must contain none. Use studio-grade product visualization with sharp accurate geometry, realistic silver metal screws and carefully controlled highlights, clear contrast at small UI size; no cartoon style, no drawn wire lines. Transparent background with clean alpha and only a subtle contact shadow immediately around the product. Output a single centered blank unwired backplate asset, not a collage.

Transparency was requested explicitly. The generated pixels are included
unchanged; code overlays align to the visible insertion apertures.
