# Plumage change history

This document records changes made by Plumage and identifies their scope.
The README carries named upstream credits and the detailed comparison with
original functionality. Existing notifications, schedule editing, glance faces,
Focus timers, ring limits, camera snapshots and many core card controls were
inherited and are not new inventions of this project.

## Configurable thermostat temperature emphasis 1.27.0

The own thermostat card gives current temperature priority by default while
keeping the setpoint large and labeled. A per-Nest preference can instead
emphasize the setpoint. Time to temperature starts enabled and uses the Nest's
future estimate only while heating or cooling, yielding space to room labels,
schedule and hot-water information. Photo backgrounds have a shared contrast
fade. The matching physical renderer ships in Thaw 1.13.5 (protocol 24);
older firmware receives the saved choices and retains its existing screen.
Ring adjustments, thermostat control and sensor selection retain their roles.

## Shared device thumbnails 1.26.0

Screens order, selected-card headings and the Add a card picker reuse the
catalogue artwork selected for the Nest. Weather entity and Weather Glance
thumbnails follow their provider's reported condition. Missing artwork and
unknown conditions retain a symbol fallback. Existing artwork selection,
configuration and physical controls remain intact; this integration change
requires no new Thaw firmware.

## Dimensional wiring illustration 1.25.1

Reported wiring now overlays a clean unwired backplate illustration with
shaded colored wires and deterministic connector labels. Colors follow the
terminal convention shown in the reference diagram; they are not measured
insulation colors. The existing reported-terminal parser, selected-Nest
behavior, unknown states and controller/detached visibility rules are retained.

## Detected wiring diagram 1.25.0

The Device page names the wiring section **HVAC wiring detected** and draws a
Nest-style diagram from explicit terminal names reported by the selected Nest.
The caption identifies these as last reported connections; raw masks, physical
wire colors and terminal power are not inferred. Unsupported layouts use text.
Detached, confirmed unwired and explicitly controller-only devices omit the
section. The technical hardware footer is removed. Native screen capture,
firmware and HVAC behavior are unchanged.

## Dedicated Privacy tab 1.24.0

Privacy now sits between Notifications and Device. The existing privacy and
connection report has a dedicated reading layout, with vendor-name blocking,
configuration details, time sources, URL scans and listening sockets expanded
by default. Tables use the page's vertical scroll and stay horizontally
scrollable on narrow screens. Live updates preserve the current Nest's open
or closed disclosures without carrying those choices to another Nest.
Reported evidence, unknown states and device behavior are unchanged.

## Device and Glance layout 1.23.1

The Light controls description wraps while its toggle stays inside the card.
Reported hardware values and source/reason evidence wrap within their card.
The installed firmware version has one aligned update-action row below it.
The selected Nest heading opens its MQTT device details, and the Plumage label
opens integration status. The editable name field remains available.

Thermostat removal is a red action at the right of the main tab row, retaining
its administrator review and explicit confirmation. Empty paired temperature
sensor sections and the per-Nest beacon shortcut are omitted; shared Bluetooth
management remains in its own entry. Glance places the editor before the
preview, side by side on desktop and stacked on narrow screens.

## Thermostat removal and room assignment 1.23.0

The Device page reviews and removes only the selected Nest's Plumage entry,
associated devices and entities, MQTT discovery and pending USB enrollment.
A saved serial filter prevents rediscovery from recreating the removed Nest;
explicit USB setup enables it again. Shared MQTT configuration, other Nests,
Bluetooth devices and user automations are retained.

The existing Wi-Fi step now includes the Home Assistant Areas dropdown. The
chosen area supplies the new “Area name Nest” display name and assigns its
MQTT and Plumage cards devices to the room. Assignment survives a verified
setup checkpoint and is applied once, including delayed MQTT discovery.

## Automatic enrollment and initial appearance 1.22.2

The shared wizard identifies and binds the connected Nest without another
confirmation screen. MQTT enrollment callbacks stay on Home Assistant's event
loop so fresh verified reports can finish enrollment. Newly created entries
select Porcelain and use the existing acknowledged appearance-pack delivery;
existing entries keep their choices.

## USB Wi-Fi readiness and waiting progress 1.22.1

Fix the native identity reader's lock directory in the read-only USB setup
environment, verified on the connected spare without changing saved network
settings. Retry temporary readiness failures before asking for credentials and
show their safe reason. Reuse existing browser grants, attempt new choosers while
activation permits, and animate background preparation and reconnect waits.

## Wi-Fi provisioning in USB setup 1.22.0

The shared wizard accepts a Wi-Fi network name and password before installation
and saves a native profile over temporary USB. It can explicitly retain saved
settings instead. Credentials do not cross the Home Assistant message bridge or
enter saved receipts. Enrollment still requires matching installed-file readback
and fresh device reports. Verified waiting checkpoints survive HA restarts
without repeating USB installation.

## Fewer USB permission steps 1.21.3

The shared wizard web1.4.3 opens the initial browser permission chooser directly
from Start setup and reuses grants automatically. A later required permission
uses one inline action, without the extra Plumage connection dialog. Browser
consent and all target identity checks remain in place. The rendered picture
caption now matches USB-connected download instructions; normal restart steps
appear only when an existing stopped-attempt guard requires them.

## USB download guidance 1.21.2

The shared wizard web1.4.2 distinguishes initial USB download entry from a normal
restart: connect USB, start setup, then hold and release when prompted without
pressing again. The initial preparation screen no longer asks for an unplugged
restart and second press. Actual USB detection remains required. Reinstallation,
signed firmware verification, Wi-Fi guidance and automatic enrollment are unchanged.

## Guided USB Wi-Fi connection 1.21.1

The shared wizard web1.4.1 guides Wi-Fi connection after verified installation
instead of requiring configuration before starting. Existing working connections
proceed automatically; connection progress uses fresh Home Assistant reports,
and enrollment retains its installed-file, boot and version checks. No Wi-Fi
credentials are collected by the browser and no manual completion button is added.

## Install-only USB setup 1.21.0

USB setup uses shared Thaw wizard web1.4.0 to install or reflash the latest
stable signed firmware and automatically enroll after installed-file verification
and fresh matching network reports. Factory-reset controls, storage access,
reset assets and reset session operations are removed. Existing Nest settings
and serial-based Plumage entries remain in place.

## Latest signed USB firmware 1.20.0

New USB setup sessions check GitHub for the latest stable firmware and verify
its supported Gen3 bundle, Ed25519 signature and complete file inventory. The
selected version, content-addressed bundle and daemon digest remain fixed for
that session through reconnects and retries. A later session checks again.
Lookup, compatibility and authentication failures stop setup without reverting
to the firmware embedded in the wizard package. Reset consent, native Wi-Fi
setup and fresh-report automatic enrollment retain their existing behavior.

## Observed USB reset continuation 1.19.0

The preparation screen restores the initial restart before connecting USB. After
an explicit Reset and install Thaw confirmation, the shared wizard shows restart
progress and observes the same Nest disconnecting and returning before
continuing installation automatically. It records the observed serial and USB
identity source without inventing safe-eject, initial-setup or Wi-Fi
confirmations. Previous fully confirmed reset evidence remains accepted.
Native Wi-Fi setup can follow firmware installation; fresh matching boot,
version and state reports still gate automatic enrollment. Restart observation
does not independently verify data erasure.

## Wizard asset freshness 1.18.2

The signed wizard page and its relative modules use content-addressed URLs tied
to the verified installer package. Updating the installer changes those URLs,
preventing cached files from a previous release from hiding the current
preparation screen or mixing installer versions.

## USB preparation guidance 1.18.1

The shared Thaw wizard opens on an active Prepare step with numbered USB
connection instructions and visible hold-and-release pictures. Start setup
advances preparation, and the wizard presents the pictures prominently when the
display must be held. Optional reset remains before USB setup, with a clear
explanation when the current browser does not support it. Installation and
fresh-report automatic enrollment use the existing process.

## Google USB reset 1.18.0

The shared Thaw wizard transfers Google's supported Gen3 reset file to a confirmed
Nest USB volume and verifies readback before the computer safe-eject and native
setup steps. Reset write intent is bound to the serial and attempt, independently
of user setup confirmations and without claiming verified erasure. Existing
fresh-report automatic enrollment continues after installation.

## Browser USB onboarding 1.17.0

Plumage hosts the existing authenticated Thaw browser wizard and supplies an
administrator-owned provisioning session. Optional factory reset uses the Nest's
own confirmation and Wi-Fi setup. Fresh matching boot/version reports complete
automatic enrollment, retaining an existing serial-based entry when present.
Firmware, recovery code and signed installer assets remain maintained in Thaw.

## Controller and diagnostic corrections 1.16.0

The exclusive Device use selector and its card/feed gates are removed. Existing
choices become inert without changing explicit show/hide, ordering, wake,
source, limits or other preferences. Hardware facts are displayed independently
with qualified source details. Device MAC lookup includes a matched router
tracker's device-registry connection. Save and Revert are prominent above every
scrolling editor page. Native HVAC configuration, beacons, person assignments,
greetings and external appearance packs retain their existing behavior.

## Explicit device use 1.15.0

Plumage separates a deliberately selected Thermostat/HA controller use from the
native equipment's reported HVAC role. Controller mode hides implicit heating
controls and room input while preserving settings and actual native heating.
Thaw 1.11.0 applies a durable controller display policy for detached/USB use;
current correlated acknowledgements keep pending and applied state distinct.
Existing beacons, private identities, person assignments and appearance packs are
unaffected.

## Person greetings 1.14.0

Approved beacon rows can link to an HA Person and opt into brief proximity
messages on Thaw 1.10.0. Each Nest uses its own fresh distance evidence, with
approach/departure dwell and a persisted per-person cooldown. The new controls
show missing receiver calibration and firmware capability instead of treating
another receiver's sightings as local proximity. Existing HA devices, approvals,
identity keys and calibrations remain intact.

## Private phone enrollment 1.13.0

The shared beacon entry adds standard BlueZ iPhone pairing through a prepared
receiver, private IRK storage and stable cross-receiver recognition using HA's
existing resolver/coordinator. Setup requires a fresh real resolved packet before
approval and does not enroll arbitrary Apple broadcasts. Existing beacon devices,
entity IDs, names and calibrations remain unchanged. Sleeping-phone broadcast gaps
remain explicit; no room/location accuracy is claimed.

## Shared beacon ownership 1.12.0

Approved beacon observations are owned by one **Bluetooth beacons** config entry.
The shared view lists all receivers without attaching the tags to a particular
Nest. Existing registry records move in place with device IDs, entity IDs, names,
disabled settings, approvals and calibration references preserved. Receiver
reloads and removal no longer own the beacon entity lifecycle. Native iBeacon
Tracker retains its own devices and presence entities; Plumage telemetry joins
those existing devices from the shared entry.

## Unified Add and known-distance calibration 1.11.0

Every nearby-row add action is labeled **Add to Home Assistant**. Standard
iBeacons use HA's existing tracker; other selected broadcasts create normal HA
devices with address-scoped observation sensors. Both require deliberate user
approval, and a rotating Find My address is not treated as permanent tag identity.

Users can explicitly record a known-distance RSSI reference for a beacon and
receiver, then see a rough log-distance estimate from fresh observations.
Calibration is tied to the same advertiser address/type and receiver RSSI
profile, survives integration restarts and does not transfer across rotating
addresses. It does not change native presence timing, ring capability or firmware.

## Direct nearby-row approval 1.10.1

Nearby rows first exposed format-specific approval actions directly; their
labels were unified in 1.11.0. Expanding details is optional, and the separate Add a
beacon guide is removed. Explicit broadcast-monitor confirmation, discovery
filters, address scope and supported tag-ring limits are preserved.

## Beacon picker and supported tag actions 1.10.0

Beacon selection groups repeated packets into compact candidates and separates
recognized tracker formats from background broadcasts. Already-listening
receivers populate the temporary list automatically. **Help identify my tag** compares
recent receiver signal and recency before an explicit approval; names, company
identifiers and similar RSSI do not join different advertiser addresses. An
AirTag's owner-assigned name and durable identity are not inferred from its
broadcast. Distance is unavailable without a supported calibrated model.

**Make tag ring** reuses an available, supported HA device Ring button on explicit
request. HA's Tile BLE action still needs its own configured device and an active
connectable adapter or proxy. A passive Nest receiver, standard iBeacon or Find
My monitor does not itself provide tag ringing. No firmware, cloud credential
workflow or new BLE control protocol is installed.

## Beacon observations and guided enrollment 1.9.0

Bluetooth beacons gains a visible **Add a beacon** entry point that guides the
user through receiver selection, bounded discovery, identity review and explicit
standard-iBeacon approval. The address-scoped add action separately creates a
user-approved, address-specific observation device for a received non-iBeacon
broadcast, including Find My formats. It has measurements and a current
observation indicator, without a home/away tracker or automatic association
across address rotations. Permanent AirTag identity remains unresolved; company
identifiers do not establish a product's identity.

Approved iBeacons gain last-seen, latest signal, optional smoothed signal, latest
receiver, receiver-count and qualified signal-change telemetry on their existing
HA devices; explicit address monitors use separate observation devices.
The newest receiver is distinguished from the strongest receiver.
Signal variation is not asserted to be motion, distance or a room location.
Bounded restored measurements remain historical until new observations arrive.
Device and entity renames are preserved; renaming a historical device does not
change its transmitted beacon identity. Native iBeacon Tracker presence, normal
60-second signal refresh and away timing remain HA's responsibility. This is an
integration update and installs no firmware.

## Approved Bluetooth beacons 1.7.0

Device gains bounded receiver discovery and explicit iBeacon approval. The
integration reuses Home Assistant's remote-scanner API, raw advertisement decoder,
core-pinned `ibeacon-ble` parser and existing iBeacon Tracker configuration flows.
HA owns device identity, RSSI entities and presence; approvals do not replace
its rotating-address behavior. Unknown and Find My broadcasts remain ephemeral,
and AirTag identity and room/location estimates are outside this slice.

## Device workspace and privacy detail 1.6.0

Cards places the selected screen editor between order and preview. Device
consolidates native Settings and heating temperature-source choices into their
related cards. Privacy expands the exact reported vendor-name sink evidence
and explains configuration versus observations and missing measurements.

All appearance packs share their material image across card and adjustment
scenes. Studio Orbit's temperature adjustment uses native photo composition;
light adjustment preserves remembered dim values while showing Off when inactive.

## Softer room photos and direct controls 1.5.1

Room photos now fill the circle and blend gradually from row 300 to the bottom
edge, with no large solid lower panel. White outlined photo labels preserve
contrast. Studio Orbit uses the same native thermostat composition. Weather
source explanations identify what is rendered and what requires a sensor screen
or Glance line; primary-control help describes the direct adjustment flow.

## External appearance parity and device evidence 1.5.0

All seven controller packs now carry their own 480-pixel material-background
PNG. Compatible generic drawing primitives use those exact pixels for native
composition, including the thermostat and Glance. Palettes, artwork and named
appearances remain Plumage content; no compiled device image library is added.
Room photographs retain their full-width scene with alpha fading from rows
230 to 280, leaving the status and temperature controls on the appearance.
A shared top contrast overlay keeps the room heading readable.

Weather Glance and custom Weather faces now carry explicit external condition
references. Their required PNGs are delivered before the screen payload,
including temporary Glance trials. This repairs missing large weather artwork
on Thaw 1.6.1 after compiled controller illustrations were removed. Thaw 1.7.0
also supplies a generic line-artwork capability: Weather-now lines receive
matching 44-pixel PNGs in their established icon slots. Studio Orbit now uses
the same generic Glance composition as the other packs, honoring the selected
Clock, Weather, Up next and other layouts. Its custom climate composition
remains. The vendor-native weather screen retains its separate resource path.

A read-only privacy feed accepts sanitized configuration evidence and bounded
passive socket snapshots. Device separates saved device-credential presence,
local routing, requested hostname blocking and actual snapshot coverage. It
keeps Google account association unchecked and firewall enforcement unmeasured.
Retained, stale, clock-unknown and offline reports remain qualified.

Supported Nests can play one confirmation sound after an intentional completed
configuration publication or acknowledged appearance activation. Routine
sensor updates, status polling and reconnect reconciliation create no action.
Thaw 1.7.0 supplies the generic background, line-artwork, privacy and sound capabilities;
Plumage retains compatible older-device behavior without installing firmware.

## Stable editor interactions 1.4.2

Background status and preview updates preserve open menus, Add a card scroll
position and the first click. Weather and Glance retain unsaved changes, ignore
transient selector hydration events and acknowledge only a successful save.
Changes made while a save is in progress remain available as a new draft.

## Display workspace and privacy disclosure 1.4.1

Display now opens one aligned section at a time: Wake behavior, Glance,
Weather or Screen power. The Glance preview stays beside its editor; station
sources are grouped by measurement. Cards uses Screens order and Screen
appearance, with technical appearance details behind a disclosure.

Device separates previous update records from a current download or install.
Its privacy card marks credentials, account association, network policy and
traffic as unreported or unmeasured until firmware supplies evidence. The
privacy research distinguishes local cloud replacement, retained device
credentials, finite hostname blocking and effective internet isolation.
This integration update makes no credential or network-policy changes.

## Unified editor 1.4.0

The sidebar now groups configuration by purpose: Cards, Display, Notifications
and Device. Wake/presence choices, the Glance composer and weather sources share
Display, with screen power separately labeled. Dimmer behavior lives with card
controls. Integration Configure links to the selected Nest's sidebar editor.
The physical MQTT device remains the underlying Home Assistant device for
automation and native heating/diagnostic entities.

Saving weather sources can restart a feed through an integration reload. Setup
status now distinguishes that transition from disabled or failed entries, so a
successful save does not leave an incorrect setup-failed banner. Heating role
uses reported device evidence independently of whether its card is visible.
New light and door-lock illustrations improve recognition; animation research
records the current renderer boundary and the work needed for moving weather
and continuously varying light glow.

## Initial customization and import

The initial integration import retained the upstream MQTT card model and saved
configuration structure. Plumage added its integration identity, richer previews
and the visual/controller extensions used with Thaw.

| Change | Integration work | Matching firmware responsibility |
| --- | --- | --- |
| Six display appearances | Preview palettes and supported theme controls | Built-in native painters, screen layouts and persisted selection |
| Shared artwork | Semantic resolver, catalogue files, referenced-asset publisher | Image references and embedded image fallback |
| State-specific images | Choose images for doors, gates, garages and curtains | Render the supplied artwork with its original transparency/colors |
| Area photographs | Explicit-area lookup, image conversion and feathering | Display supplied room photo in the appropriate card |
| More entity information | Generic read-only cards, state labels and measurement formatting | Render the information-card payload |
| Additional controls | Supported media power and lock actions | Protocol support for the actions exposed by the native interface |
| Capability-aware UI | Read supported features and suppress unavailable controls | Publish an explicit roster independently of the numeric protocol |
| Configuration migration | Backed-up registry and settings conversion | Keep the established MQTT/device identity |

Light color and white temperature, established media controls, covers, alarm
codes, notifications, custom glance layouts, timers and schedules were retained
from the original companion. The changes above extend that foundation.

## Independent release 1.0.0

Plumage began its own semantic version series. The integration manifest became
the one version source for the integration and bundled frontend. A new original
feather logo replaced the imported product mark.

Usability changes included friendly thermostat headings synchronized with the
device name; IP and MAC display; physical Bluetooth sensor roster/status display;
separate labels for firmware and package versions; and thirteen optional live
station selectors. Temperature selection became tolerant of station sensors
without a device class. Selected current readings feed the weather model while
the configured provider remains the condition/forecast source.

The release workflow packages the integration and bundled assets, and integration
updates no longer trigger automatic thermostat update checks. Thermostat firmware
remains a separately installed product.

## Patch release 1.0.1

Capability reports containing descriptive metadata alongside boolean flags are
accepted. This restores accurate feature visibility and physical paired-sensor
reporting for valid reports that include theme metadata.

## Integration-only release 1.1.0

The repository now has a clear Home Assistant scope. Firmware crates, USB loaders,
recovery applications, native platform sources, firmware build tooling and the
historical website were removed from the active tree. They remain in the source
history and companion firmware repository where applicable.

The root asset index and galleries expose the shipped image library, brand
assets, fonts and theme metadata. Runtime assets stay inside the installable
component. Detailed documentation explains the distinction between a browser
preview, a dashboard card and the physical firmware renderer.

The source uses Plumage identifiers for its own saved pseudo cards and runtime
references. Structural migration normalizes eligible older identifiers while
preserving real Home Assistant entity IDs, existing selected cards and options.
The migration utility takes an explicit source integration domain.

No new thermostat firmware is included or deployed by this repository cleanup.
Detached sensor behavior and continuous video remain companion firmware concerns.

## Firmware line through Thaw v1.2.2

For context, the companion firmware line combines the current local thermostat,
sensor and signed-update foundation with the native controller and six themes.
It also carries local brightness settings, Wi-Fi address display, shared artwork
and area-photo rendering, portable-power indicators/charging confirmation,
persistent clock format and default real-sensor/approach initialization.
Version 1.2.2 also corrects detached Gen 3 sensor reception and reporter keepalive,
and applies native presence/wake settings before detached sleep while preserving
the attached thermostat control path.

These are firmware capabilities, not changes that can be delivered by installing
an integration archive. Attached approach behavior has been observed. The
detached correction is released, but physical walk-up wake from detached sleep
has not yet been confirmed. The current camera card is a JPEG
snapshot view rather than a continuous video player.

## Controller visual-pack architecture — Plumage 1.3.0

Plumage owns versioned controller scene, palette, typography, PNG and vector
glyph definitions. API 1 Thaw builds validate and durably activate these bounded
content packs while keeping navigation/actions, thermostat safety and recovery
scenes native. The browser consumes the same scene data. Explicit selections
use acknowledged local MQTT delivery, and the editor distinguishes requested
content from the device's installed/active hashes. Older firmware receives no
new transfers and keeps its established native themes. Existing card identities,
photos, weather, notifications, timers and schedules are preserved.

The matching runtime is Thaw 1.4.0, retaining the complete 1.3.2 daemon and
update-engine/native ambient-light hook alongside the detached-sensing,
portable-power and clock fixes. Plumage retains its 1.2.1 photo-size limit and
exact 480-pixel fade geometry. Package activation remains an explicit choice;
installing the integration does not change that choice or install firmware.
See [authoring](VISUAL_PACKS.md) and [architecture](ARCHITECTURE.md) for the exact
API boundary, native Lua dial role and content-only update workflow.

## Firmware update progress — Plumage 1.3.2

The Thermostat tab displays actual byte-based download progress and named
verification, installation and restart stages supplied by Thaw 1.4.1. A known
HTTP body length permits a download percentage; an unknown size stays
indeterminate. Installation never receives an invented overall percentage.
The existing firmware update entity and its explicit installation action are
preserved.

A read-only feed separates actual progress timestamps from heartbeat,
publication and receipt times. Cached reports and connection gaps are labeled,
and the display carries reported errors and interrupted outcomes. Silence or
an unchanged stage alone does not diagnose a failed thermostat. Older firmware
continues with its existing controls and generic busy state. Installing the
integration alone does not initiate a thermostat firmware update.
