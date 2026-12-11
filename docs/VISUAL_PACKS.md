# Controller visual packages

Plumage 1.3.0 owns the controller's appearance packages in
[`frontend/visual-packs`](../custom_components/plumage/frontend/visual-packs/).
Thaw 1.4.0 supplies renderer API 1: drawing operations, read-only screen data,
physical input, local timers and thermostat control. A package changes pixels;
it cannot issue commands, change a setpoint, redefine button actions, open a
network connection or execute code.

The panel lists packages from the directory, independently of any legacy native
appearance choices reported by older firmware. Selecting a package saves its ID in the existing Plumage entry
and transfers it through the local MQTT broker when the Nest advertises renderer
API 1. The displayed **active** package comes from a fresh device acknowledgement,
not from the selected option or a successful publish. Available, installed,
requested and active packages are separate states. A retained MQTT report is
historical until a fresh status exchange confirms it.

The six familiar packages retain their palettes and provide declarative device
cards and adjustment screens. Their thermostat/photo/HVAC views, configurable
glance layouts, lists and security input use the stable native rendering
primitive to preserve existing behavior. **Studio Orbit** demonstrates custom
card compositions, a bundled PNG illustration, a package-defined vector glyph
and shared font data. Its thermostat card, temperature adjustment, mode and
Glance views use generic native composition, keeping the common photo
treatment and the selected
Clock, Weather, Up next and other Glance layouts
authoritative. Missing scenes use generic native rendering.
**Standard appearance** returns to that generic composition; older firmware may expose additional
legacy native choices.

## Pack-owned backgrounds

All seven supplied packages include a 480-by-480 RGB PNG in
`images["native-background"]`. It is a reserved resource name inside the
existing API 1 image map. Thaw 1.7.0 advertises
`native_background_image: true` and uses the supplied pixels behind a scene's
`native` composition. The browser reads the identical resource. Older API 1
renderers can parse the image but retain their own native background behavior.
The capability, rather than a selected appearance name, establishes support.

Declarative cards and adjustment screens also draw that same resource first:
`{"op":"image","source":"native-background","x":240,"y":240,"size":480}`.
They then draw their existing labels, artwork, controls and rails above it.
The material is shared between overview and adjustment screens instead of
being re-created from a separate set of colored circles. Palette changes and
new material artwork therefore have one background source within each pack.

The ordinary light, fan and cover card footers describe the current
press-to-select and turn-to-adjust flow. Media cards retain their volume
readout. Adjustment views describe turning to adjust, pressing Done and
holding for More. These labels are pack content;
keep them aligned with the supported native input behavior when authoring a
replacement scene. Security and action confirmations retain native behavior.
The dimmer shows its numeric brightness and unit only while `on` is true;
its off state displays **Off**, preserving the remembered brightness for the
next adjustment. This uses existing boolean conditions and bindings.

The seven source PNGs live in
[`visual-packs/backgrounds`](../custom_components/plumage/frontend/visual-packs/backgrounds/).
[`generate_visual_backgrounds.py`](../tools/generate_visual_backgrounds.py)
reproduces them from the pack-owned material definitions. Backgrounds remain
Plumage content and consume the normal image-byte and decoded-pixel budgets;
no firmware image catalogue or named-theme enum is required.

Native room-photo composition uses the supplied material once, then the
prepared photograph with its broad 300–480-row alpha fade and shared header contrast
overlay. A fully declarative replacement owns its own node order and photo
placement; match that order when authoring a replacement. Native fixed-position
animation continues to require a scene that preserves native composition.

## Weather imagery in native composition

The screen payload's large Weather layout uses `glance.artwork` to reference
an external catalogue PNG. Thaw 1.6.1 supports that path and its eligible
weather motion over supplied pixels. Thaw 1.7.0 also advertises
`glance_line_artwork: true`: an optional `glance.lines[].artwork` slug selects a
44-pixel PNG within a text line's existing 56-pixel icon slot. Plumage supplies
Weather-now condition references and sends only the needed catalogue images
before the UI. Missing images retain vector icon fallback.

These are generic runtime image references, separate from the pack's named
vector glyphs. A fully declarative Glance still owns its scene nodes and text
bindings; native image-slot placement does not rearrange that composition.
The vendor-native Nest weather screen remains a separate resource path.

## Add or update a package

1. Copy a JSON package or create a smaller definition using the example below.
   Use a unique lowercase ID containing letters, digits and hyphens, at most
   80 bytes. The filename may differ from the ID. Increase `version` when
   changing content; the transfer and preview use the exact bytes' SHA-256.
2. Define scenes, palette tokens and any glyphs, images or fonts the design
   needs. There is no firmware list of package IDs or glyph names. Keep license
   notices for redistributed assets with the component; the included fonts'
   notices are in [`frontend/fonts`](../custom_components/plumage/frontend/fonts/)
   and the inherited vector symbols' notice is in
   [`frontend/symbols`](../custom_components/plumage/frontend/symbols/).
3. Run `python3 tools/validate_visual_packs.py` for the same schema/resource
   preflight used by Plumage. Add `--renderer /absolute/path/to/nestlocal` for
   authoritative Thaw parsing, or validate one file with the host command
   `nestlocal --validate-visual-pack /absolute/path/to/package.json`. These
   checks parse content without starting device services. The optional host
   validator can be an existing binary; authoring a supported package does not
   require rebuilding Thaw.
4. Bump Plumage's manifest package version and changelog for the content update.
   Regenerate the catalogue with `python3 tools/generate_asset_catalog.py`, then
   package with `python3 tools/package_release.py --output dist`. Publish and
   install the matching immutable integration archive through the normal
   release process, then reload Plumage to refresh its catalogue. The browser
   checks the definition's byte count and SHA-256 before previewing the
   acknowledged active package.
5. Select a new package in Plumage. An already selected ID reconciles its new
   content hash after the updated integration loads. Delivery waits for
   compatible capabilities;
   an older device continues using its existing native theme and artwork paths.
   An interrupted transfer retries and reconciles the desired hash after a
   reconnect. A changed catalogue file cannot masquerade as the older active
   definition; its preview remains unavailable until the matching file returns
   or the new content is acknowledged.

A supported layout, palette, illustration, PNG, font or vector glyph needs only
a Plumage/content update. A new drawing primitive, new data binding or changed
hardware/input behavior can require a Thaw runtime update. This API does not
promise unrestricted future UI behavior without runtime changes.

## Document shape

```json
{
  "api": 1,
  "id": "quiet-clock",
  "name": "Quiet Clock",
  "version": "1.0.0",
  "native_style": "paper",
  "palette": {
    "background": "#f6f4ee",
    "text": "#1e2c41",
    "muted": "#697787",
    "accent": "#14898e"
  },
  "glyphs": {
    "local:diamond": {
      "box_size": 24,
      "path": "M12 1L23 12L12 23L1 12Z"
    }
  },
  "scenes": {
    "glance": {
      "nodes": [
        {"op":"icon","name":"local:diamond","x":240,"y":92,"size":44,"color":"$accent"},
        {"op":"text","text":"{time}","x":240,"y":255,"size":112,"font":"clock","color":"$text"},
        {"op":"text","text":"{line0}","x":240,"y":330,"size":26,"color":"$muted"}
      ]
    }
  }
}
```

`api`, `id`, `name` and `version` identify the document. `palette`, `glyphs`,
`images`, `fonts` and `scenes` are maps. Unknown document/node fields are rejected.
`native_style` is a reusable drawing style, not a theme ID: `stock` uses the
native tick-based composition, `paper` uses the light shared composition and
`dark` its dark counterpart. Packages supply their own semantic colors for native scenes and declarative
nodes. Native scenes retain the runtime's established font roles; package TTF
resources apply to explicit declarative text nodes. Selecting a package does
not require selecting a matching legacy theme enum.

All positions use a 480-by-480 canvas and scale to smaller supported displays.
Text `y` is its baseline. Image, glyph and path `x,y` are their center. Rectangles
use their top-left corner. Colors are `#RRGGBB` or a `$palette_token`; opacity is
0 through 1. Nodes draw in order. A `native` node must be first and unique; it starts with
that screen's complete native rendering, and following nodes can add decoration.
PIN pads, alarm-open confirmations and thermostat mode confirmations require an
unconditional native-only scene. Home Assistant demand-control explanations
also retain native rendering so an appearance package cannot hide the active
control source.

| Operation | Fields |
| --- | --- |
| `rect` | `x`, `y`, `width`, `height`, `radius`, `color`, `opacity` |
| `circle` | `x`, `y`, `radius`, `color`, `opacity` |
| `line` | `x`, `y`, `x2`, `y2`, `width`, `color`, `opacity` |
| `text` | `x`, `y`, `text`, `size`, `font`, `align`, `max_width`, `spacing`, `color`, `opacity` |
| `path` | `x`, `y`, `path`, `box_size`, `size`, `color`, `opacity` |
| `icon` | `x`, `y`, `name`, `size`, `color`, `opacity` |
| `image` | `x`, `y`, `source`, `size`, `opacity` |
| `native` | Draw the stable native screen |

`font` names a package font or the roles `regular`, `medium`, `digits`, `clock`.
Package `fonts` values are base64-encoded TTF bytes; declarative roles not
supplied use Thaw's existing fonts. The `native` operation keeps the runtime's
fonts even when the package supplies same-named TTF roles. `align` is `left`, `center` or `right`; the default is
`center`. Long text fits to `max_width` with an ellipsis. `images` values are
base64 PNG bytes. `source` names an image, `$art` for the scene's resolved
artwork/album/camera image, or `$photo` for its prepared room photo. The existing
retained artwork catalogue, album, room-photo and camera paths continue working.

Glyphs contain SVG path data and a square `box_size`. A `box_size` of 960 uses
the Material Symbols coordinate origin at `0,-960`; other sizes use `0,0`.
A package glyph takes precedence over a same-named built-in vector icon. Unknown
icons continue through the established entity-domain fallback. This makes a
new vector glyph or override content data rather than a compiled symbol list.

Every node may specify `when`: a binding name or `!binding`. Empty, `false`,
`0` and `off` values are false; `art` and `photo` test decoded image presence.
This supports optional pictures, status indicators and conditional labels
without running arbitrary expressions. `text`, `name` and `source` accept
`{binding}` substitutions; unknown bindings become empty strings.

Native semantic palette tokens are `background`, `text`, `muted`,
`surface_card`, `surface_mist`, `border`, `accent`, `media`, `climate`, `cool`,
`security`, `cover`, `fan`, `scene`, and `error`. A package can define additional
palette tokens for its own nodes. Declared colors are literal RGB, rather than
being translated through a particular compiled theme.

## Scenes and read-only data

| Scene | Useful bindings |
| --- | --- |
| `climate.card`, `climate.set`, `climate.mode` | `id`, `name`, `icon`, `value`, `target`, `current`, `unit`, `mode`, `action`, `state`, `fan`, `fan_state`, `art`, `photo` |
| `lights.card`, `lights.list`, `lights.members` | `name`, `icon`, `on`, `state`, `value` (number of lights on), `selected` for lists |
| `light.dim`, `light.warmth`, `light.hue` | `id`, `name`, `icon`, `on`, `state`, `value`, `unit` |
| `media.card`, `media.volume` | `id`, `name`, `icon`, `state`, `title`, `artist`, `value` (volume), `unit`, `progress` where reported |
| `cover.card`, `cover.set`, `fan.card`, `fan.set` | `id`, `name`, `icon`, `state`, `value`, `unit`; fan also `on` |
| `action.card` | `id`, `name`, `icon`, `state`, `done`, `opened` |
| `camera.card`, `camera.view` | `id`, `name`, `icon`, `art` |
| `options.card`, `options.list` | `id`, `name`, `icon`, `value`; list also `selected` |
| `glance` | `time`, `current`, `target`, `unit`, `state`, `weather`, `weather_temperature`, `weather_unit`, optional `value`, `label`, `line0`–`line7` and their `_icon` bindings |
| `focus` | `id`, `name`, `state`, `value` (timer), `opened`, `far` |
| `alert` | `id`, `name`, `title`, `message`, `icon` |
| `alarm.card`, `alarm.view`, `alarm.pad`, `alarm.modes`, `alarm.open` | `id`, `name`, `icon`, `state` |
| `settings.card`, `settings.list`, `settings.pad`, `settings.value`, `settings.theme`, `settings.time`, `settings.brightness`, `settings.brightness_value` | The applicable `name`, `value`, `unit`, `selected` or `automatic` |

`scene` identifies the current scene. `limit` and `past_limit` are supplied
where native ring-limit state exists. Native input behavior and selected row
indices remain stable. Packages can arrange the supplied values, but cannot
invent data the runtime does not expose. Native lists preserve rich row content
when a package chooses the `native` operation. Glance bindings reuse the native
clock format, configured weather and resolved text lines; configured night
warming/dimming is applied after external drawing.

The browser consumes the exact acknowledged JSON, including its font bytes,
palette, paths, node order and conditional bindings. It shows card and glance
compositions with Home Assistant's preview data. On supporting firmware the
reserved background image and photo layering are shared; native nodes retain
the browser approximation of their drawing geometry; proprietary device fonts,
rasterization, physical transitions and runtime-only screen states can still
differ. The panel does not simulate changing physical input behavior.

## Installation bounds and fallback

API 1 limits each JSON package to 1 MiB, 64 scenes, 512 total nodes, 128 nodes
per scene, 512 glyphs, 32 images, eight fonts, 512 KiB of decoded font data and
1,048,576 decoded image pixels in total. PNG sides are bounded to 480 pixels.
Paths are at most 16 KiB and 2,048 segments. Text size is at most 160 canvas
pixels. Geometry, colors and resource references are validated before activation.
The Plumage catalogue loads at most 64 files and 16 MiB of original JSON bytes.

Transfers use non-retained QoS 1 messages on `set/visual_pack` with a correlated
job: `begin` declares byte count and SHA-256, ordered `chunk` messages carry at
most 16 KiB of raw bytes in base64, and `commit` validates the entire package.
The `ui/visual_pack` acknowledgement supplies accepted offsets, installed hashes
and the durably selected active package. A separate `fallback_error` preserves
a missing/corrupt startup-pack diagnosis across status requests until activation
or an explicit built-in reset succeeds. The previous package stays active
through incomplete/invalid transfers. Content and the active marker are written
atomically; a process restart reloads and revalidates the selected content.
Missing or invalid persisted content uses the built-in renderer. Device storage
and in-progress transfer memory are bounded, and returning to the built-in
renderer is an explicit reset.

Essential thermostat operation remains local and independent of the broker,
Home Assistant and these assets. A visual-package transfer is separate from a
firmware install and does not start an update, reboot or flash.

## Lua dial themes and the runtime boundary

Thaw already has downloadable Lua themes for the thermostat's native home dial.
A Lua theme is a drawing program called by the on-device engine with the dial's
thermostat, clock, native and weather scene data. It executes in the native
client's drawing context. That engine must live on the Nest: it schedules
frames, draws against device graphics, reads current local state and continues
working when Home Assistant is unavailable.

That existing Lua API does not expose the controller's complete card graph,
light/media/chooser views and interaction states. Merely installing a dial Lua
package cannot skin those controller screens. Controller API 1 therefore uses a
bounded declarative scene format over the native screen/input runtime. It
reuses the local MQTT transport, image paths, drawing operations and durable
file replacement, while keeping controller appearance data and browser previews
in one inspectable JSON definition. Lua dial packages remain a separate,
compatible customization mechanism; extending the Lua dial engine is not
required to add an API 1 controller theme.
