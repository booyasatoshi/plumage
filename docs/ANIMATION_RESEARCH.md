# Weather and control animation

Evidence reviewed December 10, 2026. No thermostat firmware was changed for
this research. This document separates the published runtime's behavior from
capabilities of the declarative appearance format.

## Documented facts

Animation is feasible on these Nests. NXP documents the i.MX 6SoloX's graphics
engine with 2D/3D acceleration, OpenGL ES 2.0 and OpenVG 1.1. This establishes
hardware drawing support; it is not a thermostat frame-rate or power benchmark.
[NXP data sheet, sections 1 and 3](https://www.nxp.com/docs/en/data-sheet/IMX6SXCEC.pdf).

Thaw 1.5.1 already implements a small native illustration compositor:

- Weather: drifting clouds, falling rain or snow, wind/fog lines, sun/night
  sparkles and occasional thunderstorm flashes.
- Lighting: a subtle colored glow whose strength depends on the current dimmer
  value; switching the light off stops the effect.
- Other controls: playing-media bars, fan airflow and heating/cooling particles.
  The separate HVAC fan indicator uses measured fan-running state.

The compositor targets one frame every 125 milliseconds (8 frames per second),
restores the affected artwork rectangle before drawing, and uses local state.
It runs only when its focused scene is eligible and the display is lit; it does
not keep the screen awake or send device commands. These are implementation
facts, not a new physical-device verification.
[Native effects](https://github.com/booyasatoshi/thaw/blob/v1.5.1/crates/nestlocal/src/ui/artmotion.rs),
[display scheduling](https://github.com/booyasatoshi/thaw/blob/v1.5.1/crates/nestlocal/src/ui/mod.rs).

Those native effects require a scene that preserves native composition. A
fully declarative replacement disables fixed-position effects so they cannot
overpaint the replacement layout. Weather motion additionally requires the
Weather glance layout, no replacement photograph/artwork, and an undimmed
presentation. The six familiar packs preserve the native glance; Studio Orbit
has its own declarative glance. Their replacement lighting layouts currently
use static imagery, so the existence of native lighting effects does not mean
every installed pack displays them.
[Runtime boundary](https://github.com/booyasatoshi/thaw/blob/v1.5.1/docs/controller-visual-packs.md),
[effect eligibility](https://github.com/booyasatoshi/thaw/blob/v1.5.1/crates/nestlocal/src/ui/artmotion.rs).

Renderer API 1 supports vector paths, icons, circles, rectangles, lines, text,
PNG resources, conditions and read-only values. Positions, size, color and
opacity are literal values. Text, icon names and image names accept bindings;
there is no general animation timeline or numeric binding for opacity or
position. An animated SVG, GIF or video file is therefore not a drop-in
animated controller icon. Meteocons supplies MIT-licensed animated weather SVGs
that are useful design references, but their browser animation cannot simply
be sent through this PNG/vector-path API.
[API 1 parser](https://github.com/booyasatoshi/thaw/blob/v1.5.1/crates/nestlocal/src/ui/visual_pack.rs),
[Meteocons](https://github.com/basmilius/meteocons).

## Changes supplied by Plumage

The generic light image is replaced by an illuminated opal-and-brass pendant.
Locks receive their own door-with-smart-deadbolt image rather than the security
system image. Neutral artwork identifies the device; the card's live text
continues to report locked, unlocked, unavailable and other states. Package
vector fallbacks use matching pendant and door/deadbolt silhouettes. Option
cards resolve their actual entity icon rather than always drawing a list icon.

These are supported content changes. The existing selected pack IDs and user
options are retained; each updated pack has a new content version/hash.

## Calculation

A complete 480-by-480 RGBA frame occupies 921,600 bytes (about 0.88 MiB).
Copying one complete frame eight times per second moves 7,372,800 bytes per
second before rendering and display overhead. Updating only the icon region
reduces that work. This calculation explains the value of the existing bounded
compositor; it predicts neither achievable frame rate nor battery endurance.

## Remaining evidence gaps and implementation direction

A coordinated Thaw update is removing firmware-owned named theme presets while
retaining the external pack contract and generic native animation primitives.
This Plumage change keeps the existing pack scene compositions and does not
claim that new custom weather or brightness animation has been deployed.
Enabling existing effects in a native-only light scene is possible, but also
changes that pack's lighting composition; a pack-specific effect attachment
would preserve the current layout.

The natural next runtime extension is bounded, data-driven effects attached to
the actual pack icon rectangle: cloud translation, rain/snow particles, and
brightness-to-glow mapping. Keep effect types and resource work bounded, use a
local monotonic clock, pause during sleep/dimming and higher-priority screens,
and retain a static reduced-motion rendering. A dimmer can preview its current
local edit value; Home Assistant state remains the source for confirmed remote
status. The browser preview should consume the same effect definition.

No published measurement establishes CPU load, display-transfer cost, thermal
impact or battery endurance for that extension on these particular units. No
user hardware test is needed to establish software feasibility, and none was
requested as part of this research. Performance validation belongs to a future
runtime implementation after its rendering path is complete.
