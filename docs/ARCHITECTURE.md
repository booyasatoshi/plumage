# Plumage architecture

Plumage is one Home Assistant integration package. Thaw is the companion
firmware. Their responsibilities meet at a local MQTT protocol; their source
repositories and release versions are separate.

## Components and boundaries

```mermaid
flowchart LR
    E[Home Assistant entities] --> P[Plumage integration]
    B[Sidebar and schedule card] <--> P
    P <--> M[Local MQTT broker]
    M <--> T[Thaw on the Nest]
    T <--> R[Physical display and ring]
    A[Referenced artwork and area photos] --> P
```

| Component | Source | Responsibility |
| --- | --- | --- |
| Integration runtime | `custom_components/plumage/__init__.py` | Entry lifecycle, MQTT subscriptions, card feeds, capabilities, selected artwork and supported actions |
| Card model | `cards.py` | Entity states, card payloads, supported controls, value formatting and validated service requests |
| Feed model | `feeds.py` | Current weather, forecasts, outdoor and room temperatures, local time zone |
| Glance and faces | `glance.py`, `faces.py` | Layouts, content, optional actions, conditions and preview data |
| Timers | `focus.py` | Timer state and command integration |
| Schedule interface | `schedule.py` | Existing native schedule model, supported writes and dashboard data |
| Editor API | `panel.py` | Admin websocket endpoints, previews, settings persistence and served browser modules |
| Artwork resolution | `artwork.py`, `art.py` | Semantic asset choice, explicit-area photographs and image processing |
| Sidebar | `frontend/plumage-panel.js` | Editor and browser approximation of the native screens |
| Dashboard card | `frontend/plumage-schedule-card.js` | Home Assistant schedule editor bundled with the integration |
| Native renderer | Thaw firmware | Drawing, ring/button input, menus, native controller state and installed themes |

The browser modules are distributed with the Python integration. There is no
separate cards package. Thaw's physical card renderer is not JavaScript from
this repository: it runs on the Nest and uses the payloads sent by Plumage.

## Data and command path

1. A user chooses entities and display options in the sidebar or configuration
   flow. Home Assistant stores them on the integration entry.
2. Plumage reads those entities, prepares a bounded card/state payload and
   publishes it under `nestlocal/<serial>/set/ui`.
3. Thaw receives it and draws the configured cards using its native renderer.
4. The Nest sends requested actions under `nestlocal/<serial>/ui/command`.
5. Plumage accepts actions for configured entities and supported controls,
   validates values/options, and calls the appropriate Home Assistant service.
6. Resulting state changes feed the next payload and update the preview.

Read-only entity cards use the information layout without inheriting control
commands from another device type. A displayed entity's domain alone does not
promise that all possible Home Assistant actions are supported.

## Themes

The six physical controller appearances are built into Thaw. Their painters,
fonts, layouts and screen transitions ship in firmware. The integration serves
browser equivalents for previews and sends a supported theme selection over
MQTT. It waits for the device's confirmation before describing a choice as
active. A preview-only choice is identified as such.

The companion's `frontend/themes/catalog.json` documents the preset identifiers
and their sources. It is a catalogue, not an installable firmware theme archive.
The native home-screen dial theme mechanism is separate from these controller
appearances.

Thaw's native renderer and the sidebar deliberately implement the same visual
language in different environments. A browser preview establishes how that
browser draws the supplied state. It does not establish native frame rate,
physical ring response, battery endurance or hardware sensor behavior.

## Images and icons

| Asset | Served or delivered by | Device behavior |
| --- | --- | --- |
| Dimensional catalogue PNG | Plumage static files and referenced-asset MQTT publications | Thaw uses the referenced image, with embedded artwork as a fallback |
| Device/weather SVG | Integration asset sources/browser illustrations | Source and preview artwork; not a replacement native renderer |
| Material icon name | Card JSON | Each environment resolves the icon through its own icon implementation |
| Album cover | Media artwork path | Kept separate from generic entity artwork |
| Camera image | Snapshot request/response | Refreshed JPEG images, not a continuous video transport |
| Room photo | Explicit Home Assistant area lookup | Cropped and feathered image for the relevant thermostat/climate card |
| Fonts | Bundled browser fonts; separately embedded by firmware | Theme changes do not download fonts |
| Logo | Integration brand assets/browser header | Product identity, independent of boot graphics |

Plumage's semantic resolver considers entity domain, device class, icon, name,
manufacturer and model. State-aware images cover common opening/closing devices.
Only catalogue images referenced by a card payload are published, individually,
to `nestlocal/<serial>/set/art/@artwork/<slug>`. The current publisher bounds
individual images to 1 MiB and retains them through MQTT. It resets its sent
cache after reconnect so referenced content can be republished.

The runtime catalogue remains in `custom_components/plumage/frontend/artwork`.
The root `assets` directory provides a browsable index, galleries and metadata
without moving the files the installed component needs. The symbols catalogue
exports the exact 4,298-glyph Thaw v1.2.1 subset: 1,382 Material Design Icons
and 486 Material Symbols in each of six styles, with their SVG paths/view boxes.
It is a reference export; the browser continues to use Home Assistant icon
components and the device continues to use its embedded glyph archive. Current
contents and provenance are documented in [the asset index](../assets/README.md).

Thaw v1.2.1 embeds a baseline of 21 device/weather PNGs and its own icon glyph
archive. Those firmware fallbacks are not replaced wholesale when Plumage
installs or when the user changes a theme.

## Areas and photos

Photos come from explicitly assigned Home Assistant areas. A climate card's
entity area takes precedence over its device area. The Nest's own card checks
its physical device, its climate entity and then its linked Plumage cards
device, stopping at the first assigned area. No assignment is inferred from a
room name and no area is changed as a side effect.

The selected scene is fitted into the upper 330 rows of a 480 by 480 RGBA
image, with a smooth alpha fade between rows 250 and 330. The browser and
Thaw 1.3.0 composite that image once over their active theme and clip the
result to the circular screen. Prepared RGBA PNGs are limited to 240 KiB,
leaving room for the topic and packet headers within older clients' 256 KiB
MQTT packet limit. Encoding starts losslessly and reduces RGB precision only
if required. The original alpha channel, 480-pixel dimensions and layout stay
unchanged; indexed PNGs are not introduced. An image that cannot satisfy the
budget is cleared rather than publishing an oversized packet.

HVAC mode, current action and reported fan
running status remain separate fields; a fan scheduling mode does not imply
that the fan is running. Without a usable photo, the card keeps its
semantic/default artwork and theme layout with the status indicators.
Private photos are not copied into the source repository or asset catalogue.

While the panel is visible and connected, its selected thermostat's small
status snapshot is refreshed every two seconds independently of Home Assistant
entity changes. Polls do not overlap or resend photographs. Snapshot revisions
keep an older preview response from replacing a newer mode or fan report.

## Weather and sensors

A weather entity supplies condition and forecast data. Optional station sensor
mappings replace usable current observations without replacing that forecast
source. Native outdoor temperature and humidity feeds and the preview/glance
model use the selected readings; additional observations are carried in the
weather payload. Thaw renders only the fields its installed screen supports.
A user can always choose a measurement itself as a sensor card or glance line.

An outdoor weather measurement is separate from an external room temperature
used for regulation. A real Nest temperature sensor paired to the thermostat is
also separate from the Home Assistant sensor chosen as a virtual thermometer.
Capability reports and actual available entities determine which controls and
messages the editor shows.

## Device reports and compatibility

Plumage reads the numeric card protocol and optional retained capability report.
Capability payloads may contain both booleans and descriptive metadata, including
theme details. Valid metadata must not invalidate the supported feature flags.
Controls absent from a Thaw build remain hidden or unavailable, even when an
older upstream controller offered them.

Network details come from thermostat reports, its registered entities and device
connections, or a matching network tracker with supporting identity. Pairing
details come from the thermostat's reported physical-sensor roster. An absent
report remains unknown; an explicitly empty supported roster can establish
that no physical sensors are listed.

Stored pseudo-card identifiers from an older companion can be normalized during
migration. Real Home Assistant entity IDs and thermostat identities are retained.
The migration utility accepts an explicit source integration domain rather than
embedding a previous product name in runtime code.

## Versions and release boundaries

The package version is read from
`custom_components/plumage/manifest.json`. The integration, sidebar and schedule
card are released together, and the browser module URLs include that version.
A matching release tag packages `plumage.zip`; HACS and manual users receive
the same integration files and assets. The optional `plumage-artwork.zip` exposes
artwork, glyph data, fonts, theme metadata and brand assets separately for
inspection/reuse. `component-files.sha256` identifies each published component
file, and `SHA256SUMS` records the download content hashes.

Thaw's firmware version, the original Nest software version and the numeric
MQTT protocol identify different components. They are labeled separately.
Updating Plumage neither flashes a thermostat nor automatically asks it to
check for a firmware update.

## Firmware source reference

The Thaw behavior described here was inspected at the released
[v1.2.1 source tag](https://github.com/booyasatoshi/thaw/tree/v1.2.1), including
its native UI model/renderers, embedded illustrations/icons, device theme
selection and controller guide. The local integration source remains the
authority for Plumage behavior. Known physical limits are recorded in the
[README](../README.md#what-thaw-contributes).
