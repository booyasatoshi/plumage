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
| Privacy report feed | `privacy.py` | Allowlisted configuration and passive socket evidence, receipt age and historical states |
| Approved beacon receiver | `beacons.py` | Bounded transient discovery, explicit tuple approvals, address-monitor choices and existing HA Bluetooth/iBeacon integration APIs; no independent presence engine |
| Beacon telemetry | `beacon_observations.py`, `beacon_entities.py`, `sensor.py`, `binary_sensor.py` | Qualified last measurements on core iBeacon devices or explicit address-monitor devices, bounded persistence and signal-change evidence; no location or motion claim |
| Nearby picker metadata | `beacon_picker.py`, `beacons.py` | Bounded while-listening cache, exact-address grouping, format classification, signal comparison windows and existing calibrated distance model |
| Known-distance calibration | `beacon_calibration.py` | Explicit bounded sample capture, exact-scope saved RSSI references and rough log-distance estimates |
| Supported tag actions | `beacon_actions.py`, `panel.py` | Match actual HA tag capabilities and dispatch an explicitly requested existing Ring button; no new BLE control stack |
| Configuration confirmation | `configuration_chime.py` | One transient, capability-gated sound at intentional completion boundaries |
| Glance and faces | `glance.py`, `faces.py` | Layouts, content, optional actions, conditions and preview data |
| Timers | `focus.py` | Timer state and command integration |
| Schedule interface | `schedule.py` | Existing native schedule model, supported writes and dashboard data |
| Editor API | `panel.py` | Admin websocket endpoints, previews, settings persistence and served browser modules |
| USB setup host | `usb_install.py`, `frontend/plumage-usb-install.js` | Authenticated sessions, signed Thaw web-package hosting, MQTT provisioning and fresh-report enrollment; USB transport remains in Thaw |
| Artwork resolution | `artwork.py`, `art.py` | Semantic asset choice, explicit-area photographs and image processing |
| Sidebar | `frontend/plumage-panel.js` | Editor and browser approximation of the native screens |
| Dashboard card | `frontend/plumage-schedule-card.js` | Home Assistant schedule editor bundled with the integration |
| Native renderer | Thaw firmware | Stable scene API, bounded pack validation/cache, native controller state, input/actions, safety and offline fallbacks |

The browser modules are distributed with the Python integration. There is no
separate cards package. Thaw's physical card renderer is not JavaScript from
this repository: it runs on the Nest and uses the payloads sent by Plumage.

USB onboarding loads one separately authenticated Thaw web package into a
same-origin frame. A source- and origin-checked message bridge calls admin-only
HA websocket actions bound to that user's short-lived session. The public
package contains no credentials; setup options are supplied only when the
verified wizard needs them. Recovery environment serial confirmation and a
per-run RAM boot marker link the USB stages without
claiming that a browser exposes a Linux physical-port path. Enrollment requires
fresh nonretained MQTT evidence for the expected serial, version and kernel boot
identity after installed-file readback, and retains existing entry IDs/options.
The shared Thaw wizard accepts Wi-Fi credentials while temporary USB setup is
still open, before firmware apply and handover. Credentials travel directly to
the selected Nest's native network profile, never through the HA message bridge
or persisted receipts. Factory reset and local-folder selection are absent.
After installed-file verification, bounded owner-bound enrollment checkpoints
survive HA restarts. Restoration authenticates the cached signed firmware and
starts fresh-report observation again; it does not replay USB installation.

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

A singleton **Bluetooth beacons** configuration entry owns beacon observation
platforms independently of thermostat and receiver entries. Raw approved devices
are attached to this shared entry, and existing observation entities are migrated
in place rather than recreated. Receiver entries own only their transport and
health; unloading one does not unload the shared observation entities. Native
iBeacon Tracker keeps its own registry identity and presence lifecycle, while
Plumage observation entities on those devices belong to the shared entry.
Approvals and known-distance references remain in the existing shared Store.

Bluetooth discovery is a separate, capability-gated stream. Firmware sends
bounded nonretained raw-advertisement batches; Plumage checks session, sequence,
publication/sample age and receiver health. Its temporary catalogue does not
publish every nearby device into HA. Explicit iBeacon approval gates the raw
packet path into HA's `BaseHaRemoteScanner`; Home Assistant's existing iBeacon
Tracker then owns registry identity, devices, presence expiry and RSSI entities.
Inactive receivers are unregistered, and no heartbeat renews an advertisement.
The receiver source is the stable opaque `plumage:<serial>` key linked to the
native Nest device; it does not claim to be a radio MAC or require network MAC
metadata. Advertiser addresses and raw payloads remain unchanged.
No room estimator, AirTag key resolver or custom device tracker is included.

Explicitly selected non-iBeacon broadcasts have a separate observation-only
path. A monitor uses `observed:<realMAC>` plus the recorded advertiser-address
type, under Plumage's own registry identifier. It does not add a Bluetooth/MAC
connection that might merge it with an unrelated HA device. Only an explicit
confirmation creates that observation device; it supplies standard sensors and
a recent-observation binary sensor, without a home/away tracker or fabricated
iBeacon packet. Different addresses are never automatically linked. A Find My
format classification is not verified AirTag ownership or durable identity.
No account lookup, owner key or cloud service is involved.

Discovery classification reuses the existing raw AD decoder and iBeacon parser.
Receivers populate the bounded temporary cache whenever they are already
operating; it retains at most 80 unapproved candidates for 120 seconds. No page view starts
a scan, enables reception or approves a device.
The Nearby rows expose **Add to Home Assistant** directly for both supported
identity paths. Both paths create normal HA devices; the address-scoped path
uses observation entities rather than a new home/away tracker. Optional row expansion
shows identity and telemetry details; no separate Add a beacon guide gates the
approval path. Broadcast monitoring retains its explicit identity-limit
confirmation before any approval is saved.
The picker groups non-iBeacon traffic by actual advertiser address and address
type rather than by packet payload, and keeps general background traffic
separate from tracker candidates. Apple company data alone is not tracker
identity. Find My classification checks its message structure and tracker-class
status evidence; it does not turn Apple Continuity traffic into an owned AirTag.
Classification and optional broadcast local name remain metadata, not proof of
product, ownership or continuity across rotations. The narrow classification
reference is [AirGuard's passive AirTag filter](https://github.com/seemoo-lab/AirGuard/blob/d515c534be7aac370de33e7bae0136a7b995e0cf/app/src/main/java/de/seemoo/at_tracking_detection/database/models/device/types/AirTag.kt).

The compact picker ranks current receiver RSSI; persisted telemetry still uses
the latest observation's signal and source. Signal comparison stays within one
actual receiver and session. Its bounded temporary window is separate from the
persisted last measurements and the qualified RF-change detector. A window
resets after 120 seconds, 120 RSSI samples, a receiver-generation change or a
30-second gap. Websocket output contains window aggregates rather than the
internal sample buffers. A comparison requires fresh readings from the same
window; it never associates a newly rotated address with the previous one.

Approximate iBeacon distance comes from the existing
[`ibeacon-ble` model](https://github.com/Bluetooth-Devices/ibeacon-ble/blob/v1.2.0/src/ibeacon_ble/__init__.py)
and the beacon's transmitted reference power when no applicable user reference
is selected. A user-recorded known-distance RSSI anchor also supports rough
estimates for Find My and other address-scoped broadcasts. No usable reference
means unavailable distance.

Known-distance recording requires an explicit user action and fresh, sufficiently
stable samples from one receiver session. A 12-second capture needs at least five
distinct future observation timestamps spanning four seconds, and median absolute
deviation no greater than 6 dB. Capture locks the receiver boot/generation,
coverage and RSSI profile; a change fails that capture. The user-provided
reference distance must be 0.1–30 metres. With median reference RSSI `R0`, current
smoothed RSSI `R`, reference distance `d0` and assumed exponent `n = 2`, the model
is `d = d0 * 10 ** ((R0 - R) / (10 * n))`. One point anchors scale rather than
fitting attenuation. Only results within 0.05–100 metres are exposed.

Saved calibration is keyed to exact advertiser address/type, receiver source ID
and RSSI profile, independently of its friendly name. At most 64 records persist,
containing scope, reference, median/mean/dispersion, sample count/span and creation
time; raw capture history and active captures do not persist. There is no automatic
expiry; explicit clear or approval removal deletes the matching records. Restored
metadata is historical until new current-runtime samples match that scope.
Restoring a reference does not restore live samples or link a rotated address.
Picker estimates keep the five-second wire freshness guard, and the calibrated
HA sensor uses the existing 15-second live telemetry guard. A matching calibrated
estimate takes precedence; the factory iBeacon model remains the fallback.
`Calibrated distance` has its own metric/unique ID and does not replace native
iBeacon entities or alter their identity, name or timing. It selects the most
recent valid fresh calibrated observation, with that receiver's source ID/title,
rather than the strongest receiver. Fixed-address core devices filter the actual
advertiser address before selecting that observation.
The model follows the established
[Bermuda log-distance calculation](https://github.com/agittins/bermuda/blob/cc780eaf0c48e099809eb4e02aba0764f243439f/custom_components/bermuda/util.py)
and its [receiver/device calibration guidance](https://github.com/agittins/bermuda/wiki/Calibration).
No additional parser, Bluetooth stack or numerical dependency is installed.

Tag sound uses capability reuse rather than a new GATT implementation. The
action path resolves a genuine supported HA button from the selected address's
device, then dispatches `button.press` only on an intentional request. HA's
[Tile BLE Ring button](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/tile_ble/button.py)
owns its key and active-connection requirements. Advertisement-only Plumage
receivers do not become connectable proxies, and a native Nest sound is not a
tag-ring acknowledgment. No matching supported action means unavailable.

### Beacon telemetry and native presence

Telemetry consumes accepted observations of approved iBeacons and explicit
address monitors. Standard iBeacon telemetry uses the
existing core device's identity, including its advertiser-address suffix for a
fixed-address device; a grouped core identity can aggregate matching addresses.
Entities reference the existing HA registry device directly rather than creating
another device or setting its name. User device and entity renames are preserved.
Address monitors use their own explicitly created observation devices.
A restored device name is not evidence that a different on-air identity belongs
to that device: a rename changes neither the transmitted UUID/major/minor nor MAC.

Last seen, last signal and last receiver follow the newest sample, rather than
selecting the strongest RSSI. Receiver count uses recent observations with
current coverage. Entity writes are coalesced over five seconds; the measurement
timestamp remains the observed UTC time. The wire freshness limit remains five
seconds including transport delay. Live telemetry additionally requires healthy
matching receiver/session coverage and a sample within its 15-second guard.
Only bounded last measurements of approved identities and monitors persist.
Restored values remain historical until fresh observations arrive; no raw packet stream or
warm-up history is restored as live evidence.

The optional smoothed RSSI uses an EWMA with alpha 0.35. Signal change is a
separate binary diagnostic, without a motion device class. Its per-advertiser,
per-receiver detector warms up with at least five samples spanning four seconds.
A shift of at least 12 dB from the learned baseline needs three same-direction
qualifying samples spanning two seconds. A return within 6 dB for three samples
can clear the event after a minimum ten seconds active; an event lasts at most
30 seconds. Restart, session or coverage change, or a gap over 15 seconds resets
the baseline. Missing warmed current data gives an unknown inference, not a
stationary verdict. RF obstruction, orientation, interference and movement can
all affect RSSI; this is not a motion detector, distance estimate or room model.

Home Assistant's native iBeacon tracker and sensors are independent of that
telemetry; address monitors do not use the native tracker. In the audited
HA 2026.12.1 / `habluetooth` 7.2.1 implementation:

| Native behavior | Timing and boundary |
| --- | --- |
| iBeacon signal/source refresh | Normal 60-second coordinator update; changed advertisement data can trigger earlier processing |
| Remote scanner cache | Default expiry 195 seconds, checked every 30 seconds |
| Fixed-address passive unavailability | Requires absence from all scanner caches and age since the last packet beyond the learned interval plus five seconds, or 900 seconds without a learned interval; global unavailable sweep is 300 seconds |
| Interval learning | Sixteen samples; changing the selected receiver source resets the learned interval |
| Random-address grouped iBeacon expiry | Separate 180-second group timeout; this is not the fixed-address timeout |

These checks can make a fixed-address away decision lag by minutes; the
unlearned fallback can approach 15–20 minutes depending on sweep phase. A stopped
provider does not constitute a new observation or override that native policy.
The narrowly scoped compatibility adapter corrects the native iBeacon consumer's
passive-unavailable subscription when required and reloads the consumer through
HA's normal lifecycle. It does not change timeout constants, globally patch the
Bluetooth manager or create another tracker. Unsupported consumer signatures
pause forwarding explicitly.

Reference implementations:
[HA iBeacon coordinator](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/ibeacon/coordinator.py),
[Bluetooth timing constants](https://github.com/Bluetooth-Devices/habluetooth/blob/v7.2.1/src/habluetooth/const.py),
[passive unavailable checks](https://github.com/Bluetooth-Devices/habluetooth/blob/v7.2.1/src/habluetooth/manager.py)
and [advertisement interval learning](https://github.com/Bluetooth-Devices/habluetooth/blob/v7.2.1/src/habluetooth/advertisement_tracker.py).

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
Thaw 1.6.1 removes firmware-owned named themes and compiled controller artwork;
older builds may still expose those legacy choices. Generic climate scenes
retain room-photo compositing, HVAC status and fan animation, while complex
interactive lists and security scenes retain their established behavior.

Older firmware can also provide a Lua native-home-dial engine. That legacy
mechanism is separate from the external controller pack contract and is not
required by current Plumage appearances. Current content keeps drawing data in
Plumage while Thaw retains bounded, reusable primitives and native controls.

All seven supplied packs include a 480-by-480 PNG as
`images["native-background"]`. Thaw 1.7.0 advertises
`native_background_image: true`; generic native composition then uses those
exact pixels as its material layer. The image obeys existing API 1 resource
bounds. No named theme enum, firmware PNG catalogue or new script engine is
introduced. Browser composition reads the same resource. A photo is composited
once above it, followed by the shared header contrast overlay and live content.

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
| Generic native material | Pack-owned `native-background` PNG | Capability-gated background behind stable native composition |
| Legacy native home dial | Older firmware's Lua mechanism | Separate legacy capability, not required by current controller packs |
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

The selected scene fills a 480 by 480 RGBA image. Photo alpha stays opaque
through row 300, then fades smoothly to zero at row 480. There is no solid
lower appearance panel. Photo foreground uses white labels with thin dark
outlines on compatible firmware. Compatible generic
composition adds a smooth top contrast overlay, strongest above row 96 and
fading out by row 170, to keep the room heading legible. The browser and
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

Main Weather Glance and custom Weather faces carry explicit condition
`artwork` slugs. Catalogue discovery occurs after the complete screen graph,
including standalone Glance, is built. Referenced PNGs are published before
retained UI or temporary Glance trials. Only needed current conditions are
sent, each within 240 KiB, and broker reconnect clears the send cache. Thaw
1.6.1 resolves those dynamic references and its native weather compositor can
animate supplied pixels without a compiled illustration fallback.

Thaw 1.7.0 adds the `glance_line_artwork` capability and an optional generic
`glance.lines[].artwork` reference. Weather-now lines receive a condition slug;
recursive catalogue discovery supplies the referenced PNG before the UI. Native
composition draws its 44-pixel image in the existing 56-pixel icon slot and
retains icon-string fallback for unavailable images or older runtimes. The
vendor `nlclient` weather view consumes the local forecast service and its own
stock resource names; it remains outside the controller artwork cache.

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

## Privacy evidence and confirmation feedback

The optional schema-1 `privacy_report` capability declares the fixed `privacy`
topic, a 60-second sampling interval and a 180-second stale threshold. Plumage
subscribes read-only. Its 64 KiB input limit and field/value allowlists exclude
raw errors, unknown keys, credential values, account identifiers and URLs with
secrets. Credential fields contain only present/absent/unknown enums. The panel
exposes at most 32 validated socket peers and 32 TCP listeners, with separate
local endpoint and peer fields where supplied. Missing optional listener data
remains unreported, and producer or consumer truncation remains explicit.

Configuration reports describe local files and configured endpoints. Passive
Linux socket tables describe a bounded, non-atomic snapshot with coverage and
best-effort fixed process labels. They do not prove outbound initiation,
completed flows, packet/byte counts, remote ownership or firewall enforcement.
Account association remains unchecked because device authentication material
does not identify an account. Optional kernel-readiness evidence reports
NETFILTER/IPv6 build support without inspecting effective rules or router
policy; unsupported local filtering is separate from unmeasured enforcement.
Binary connectivity-string scans carry
their own timestamp and once-per-monitor sampling qualifier.

The report view separates monotonic HA receipt age from device publication and
sample timestamps. Retained, stale, offline, invalid and clock-unknown states
remain explicit; a plausible device clock and current live receipt are needed
to call a report fresh. Boot identity and uptime order samples; duplicate,
out-of-order or retained packets cannot restore current status after reconnect,
and unknown ordering remains visible. This inventory performs no Google request, credential
mutation or network-policy change. See [Device privacy](DEVICE_PRIVACY.md).

`configuration_chime` is a separate schema-1 capability. Intentional changed
saves receive a short-lived unique action ID. Once the complete matching
configuration/artwork publication finishes, Plumage sends a nonretained
`set/configuration_applied` command. Explicit appearance selections wait for an
acknowledged matching active hash. Background refreshes, polling and reconnect
reconciliation create no pending action. Failure of confirmation delivery does
not turn a completed save into an error. Thaw 1.7.0 supplies both capabilities.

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

## Private phone identity and enrollment

`private_ble_identity.py` uses HA's released `bluetooth-data-tools` RPA resolver.
Keys remain in memory during setup and enter a private HA Store only after a
fresh, real receiver packet matches. Approval IDs are random opaque UUIDs,
independent of the IRK and advertiser MAC. `device_tracker.py` attaches HA's
native private-device coordinator to the Plumage-owned device; no separate
private-BLE configuration entry or custom away timer is created. Existing native
iBeacon devices, approvals and calibrations are preserved.

`phone_enrollment.py` runs an HA-user-bound, expiring enrollment session against
one configured capable enroller. Nonretained commands and SealedBox results bind
to receiver identity, fresh capability token, process boot and session IDs.
Capability reports, retained packets and bond completion cannot create presence.
Only a fresh resolved broadcast enables final approval. The optional receiver
helper uses standard BlueZ and a bounded exclusive lease, restoring the passive
collector after success, cancellation, timeout or supervisor restart.
PyNaCl/libsodium supplies key transport encryption; it is not a new BLE stack.

## Beacon-to-person greetings

`beacon_greetings.py` owns explicit Person assignments and the per-person,
per-Nest approach policy. It consumes only fresh observations from that physical
receiver and its own valid distance model. Known-distance references stay scoped
to receiver/profile; private phone identities keep their existing IRK-based
continuity. Assignments and arrival/cooldown bookkeeping share HA's beacon store,
without modifying approvals, registry IDs or private key storage.

The capability-gated `set/greeting` command is nonretained QoS1 JSON containing
schema, a unique ID, HA-formatted text and issue/expiry timestamps. The eight-second
transport TTL is separate from the four-second display limit. Firmware validates
freshness and deduplicates requests, then admits the message only through its
silent, low-priority transient display path. User input and native safety/edit
states win; busy messages are discarded. No BLE identity, Person catalogue or
RSSI-to-distance model is copied into firmware.

## Independent display and hardware facts

`display_policy.py` applies only the explicit own-card show/hide preference.
Legacy `device_use` options are ignored, never sent to firmware, and removed on
the next ordinary save. Cards, native HVAC UI, wake choices, photographs and
external-room feeds retain their existing preferences and native capabilities.
There is no role-intent acknowledgement or startup setup question.

The native state consumer preserves independent `backplate_attached`,
`hvac_wiring_detected`, `equipment_type`, `backplate_input_voltage`, `usb_power`
and `hardware_evidence` reports. Device displays values with their source and
reason without turning attachment or equipment configuration into power proof.
The status websocket refreshes these observations without changing options.
Physical sensors remain firmware-owned MQTT entities with stable identities.

The top save-bar slot is outside the scroll container. Draft-only updates insert
or update its existing buttons without replacing a picker, pressed target or
editor content. Full renders retain content scroll and focus using the existing
interaction guards.
