# Plumage architecture

The sidebar is the canonical editor for screen configuration. Integration
options link into that editor; physical MQTT entities continue to expose
automation, native heating and diagnostic controls. Display composition,
weather and wake behavior share one Display tab. Device status distinguishes
integration setup, MQTT contact and the reported heating role; a screen-card
visibility option does not determine whether HVAC control is active.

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
| Firmware progress feed | `firmware_update.py` | Read-only updater telemetry, byte counts, stage and contact/report ages |
| Glance and faces | `glance.py`, `faces.py` | Layouts, content, optional actions, conditions and preview data |
| Timers | `focus.py` | Timer state and command integration |
| Schedule interface | `schedule.py` | Existing native schedule model, supported writes and dashboard data |
| Editor API | `panel.py` | Admin websocket endpoints, previews, settings persistence and served browser modules |
| Artwork resolution | `artwork.py`, `art.py` | Semantic asset choice, explicit-area photographs and image processing |
| Sidebar | `frontend/plumage-panel.js` | Editor and browser approximation of the native screens |
| Dashboard card | `frontend/plumage-schedule-card.js` | Home Assistant schedule editor bundled with the integration |
| Native renderer | Thaw firmware | Stable scene API, bounded pack validation/cache, native controller state, input/actions, safety and offline fallbacks |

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

## Controller content and stable runtime

Plumage 1.3.0 owns the canonical versioned packs in
`frontend/visual-packs/*.json`; Thaw 1.4.0 supplies renderer API 1 and card
protocol 23.
The browser and Thaw consume those exact definitions: palettes, scene nodes,
text bindings, font roles/custom TTF data, PNG data and named vector paths.
There is no per-pack Rust enum or firmware allowlist. Browser SVG and native
rasterization can differ in text antialiasing; native fallback scenes remain
separate implementations. See [the authoring guide](VISUAL_PACKS.md) for scene
coverage and the full API boundary.

Thaw retains physical input, navigation, state/actions, thermostat regulation,
sensor/wake/power handling, security prompts, offline behavior and reusable
renderer primitives. A missing scene falls through to the built-in renderer.
The familiar six firmware themes remain a recovery/older-firmware path. Native
climate scenes retain room-photo compositing, HVAC status and fan animation;
complex interactive lists and security scenes retain their existing behavior.

The existing Lua engine runs downloadable **native home-dial** programs in
`nlclient`'s drawing context. Its home scene is not the controller card model.
It stays on the Nest for local/offline rendering, independently of the controller
pack API. Reusing the local MQTT transport, chunk acknowledgements and durable
replacement helper gives controller packs the existing transaction conventions
without extending arbitrary program execution into every control screen.

The integration keeps desired selection separate from device status. Transfers
require an explicit boolean `visual_packs` capability and renderer API 1, not an
assumed firmware version. Nonretained QoS 1 commands under `set/visual_pack` use
`begin`, ordered/retryable `chunk`, `commit`, `activate`, `reset` and `status`.
The retained `ui/visual_pack` report carries the operation job, acknowledged
byte offset, error, installed descriptors and actual active descriptor/hash.
MQTT PUBACK alone never marks a pack active.

API 1 bounds each JSON pack to 1 MiB, each binary chunk to 16 KiB, installation
to four content-addressed packs and one in-memory transfer, and abandons an
unresumed transfer after five minutes. Thaw checks SHA-256 and validates nodes,
paths, image/font decode budgets and identifiers before writing immutable pack
bytes and atomically replacing the active pointer. A restart discards partial
transfers and validates the durable pointer/blob again. Invalid content preserves
the prior active pack; unavailable/corrupt startup content uses a built-in
fallback and reports an error. The sender reconciles from status after reconnect
or Home Assistant restart. These are authenticated-local-broker content updates;
a digest verifies integrity, not publisher identity. Broker credentials and ACLs
continue to control who can issue device commands.

| Content | Delivery | Rendering |
| --- | --- | --- |
| Controller scenes, palette, typography | Versioned visual pack | Same scene definition in browser and native API 1 |
| New vector glyphs/custom fonts/PNG graphics | Bounded data in visual pack | Pack definitions override named glyphs; embedded resources remain fallback |
| Catalogue illustration | Existing referenced PNG path | Preserved `set/art/@artwork/<slug>` dynamic catalogue |
| Album cover, room photo, camera snapshot | Existing separate image paths | Live `$art`/`$photo` scene bindings or native compositing |
| Native home dial | Existing Lua theme installer | Existing native Lua runtime, separate from controller packs |
| New renderer primitive or hardware action | Thaw code | Requires an appropriate runtime/firmware update |

The exported 4,298-symbol reference catalogue is still reference data. Authors
can include selected paths as real pack glyphs; the export is not automatically
transferred wholesale. Artwork provenance and required font/icon notices remain
in [the asset index](../assets/README.md).

## Areas and photos

Photos come from explicitly assigned Home Assistant areas. A climate card's
entity area takes precedence over its device area. The Nest's own card checks
its physical device, its climate entity and then its linked Plumage cards
device, stopping at the first assigned area. No assignment is inferred from a
room name and no area is changed as a side effect.

The selected scene is fitted into the upper 330 rows of a 480 by 480 RGBA
image, with a smooth alpha fade between rows 250 and 330. The browser and
Thaw's native climate renderer composite that image once over their active theme and clip the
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

## Firmware update progress

Thaw owns the existing firmware update entity and the authenticated installation
engine. Plumage 1.3.2 observes progress from Thaw 1.4.1; it does not add a second
updater or replace the entity's identity. An explicit installation request still
uses the existing update action. Installing or restarting the integration alone
does not request a firmware update.

The standard retained `nestlocal/<serial>/update` state keeps Home Assistant's
supported update fields, including boolean `in_progress` and nullable
`update_percentage`. The latter is the download percentage only, and is null
outside that phase. Rich telemetry uses the separate retained
`nestlocal/<serial>/update/progress` topic, also exposed as attributes of the
existing update entity. Keeping the payloads separate preserves Home Assistant's
strict MQTT update-state schema.

The progress record carries `phase`, `bytes_received`, `total_bytes`,
`download_percent`, `started_at`, `updated_at`, `reported_at`, `target_version`
and `detail`. The byte counts describe the HTTP package body received by the
local updater, including its container; they are not unpacked or written flash
bytes. A positive known response length permits a download percentage. Unknown
lengths remain indeterminate. Signature verification, installation and restart
never receive an estimated overall percentage.

`updated_at` records actual accepted bytes or an installation milestone.
`reported_at` advances for a live publication or heartbeat without implying that
the work has advanced. During an active update Thaw emits periodic heartbeats,
including while a connection or a stage is waiting. Phase changes report
immediately. The installer supplies actual milestones, such as reading device
files, preparing the native runtime, writing files and verifying flash readback.
The updater preserves milestones across restart; a verified restart into the
requested version can report completion, while an unconfirmed run reports
interruption. A downloaded package alone never establishes installation success.

Plumage's `firmware_update` snapshot appears in the thermostat listing and the
small `plumage/status` response. Receipt and contact ages use Home Assistant's
monotonic clock; progress and publication ages use the device's reported UTC
timestamps. Future device timestamps do not establish fresh progress. Retained
MQTT data remains historical until a live rich report arrives. Broker loss and
explicit offline reports retain the last observations rather than manufacturing
a new update result. Unchanged progress or lost telemetry alone cannot establish
that a thermostat is unusable. Older firmware without this record retains its
existing update controls and busy-state display.

## Versions and release boundaries

The package version is read from
`custom_components/plumage/manifest.json`. The integration, sidebar and schedule
card are released together, and the browser module URLs include that version.
A matching release tag packages `plumage.zip`; HACS and manual users receive
the same integration files and assets. The optional `plumage-artwork.zip` exposes
artwork, glyph data, fonts, theme metadata and brand assets separately for
inspection/reuse. `component-files.sha256` identifies each published component
file, and `SHA256SUMS` records the download content hashes.

Plumage 1.3.0 and Thaw 1.4.0 form the API 1 pair. Thaw 1.4.0 retains both the
1.3.2 daemon telemetry changes and its update engine/native ambient-light hook,
as well as the earlier detached-sensor, power, clock and photo/MQTT fixes.
Older compatible firmware continues through the existing card/theme path.
Plumage 1.3.2 adds progress presentation when the installed Thaw build supplies
the 1.4.1 updater telemetry; it does not change the controller renderer API.

Thaw's firmware version, the original Nest software version and the numeric
MQTT protocol identify different components. They are labeled separately.
Updating Plumage neither flashes a thermostat nor automatically asks it to
check for a firmware update.

## Firmware source reference

Controller renderer API 1 is implemented by Thaw 1.4.0 on the Thaw 1.3.2
hardware/telemetry baseline. The exported reference glyph catalogue remains
an exact snapshot of the
[v1.2.1 source tag](https://github.com/booyasatoshi/thaw/tree/v1.2.1); its age
does not restrict the named glyphs a new visual package can supply. The local
source and versioned package definitions are authoritative for the described
behavior. Known physical limits are recorded in the
[README](../README.md#what-thaw-contributes).
