<p align="center">
  <img src="assets/icon/plumage-nest.png" width="220" height="220" alt="Plumage feather and Nest thermostat">
</p>

# Plumage

**Your Home Assistant controls, on the Nest you already own.**

Plumage is the Home Assistant companion for
[Thaw](https://github.com/booyasatoshi/thaw). Choose the devices and information
that belong on your Nest thermostat, arrange their screens, and preview how
they look. Turn the Nest’s ring to control your local Home Assistant devices.

- **Recognizable artwork.** Screens order, card headings and the Add a card
  picker share the dimensional illustrations shown on the Nest. Weather
  thumbnails follow the reported conditions.
- **Seven screen appearances.** Choose Porcelain, Aurora, Cobalt, Juniper,
  Ember, Classic Nest or Studio Orbit, with optional room photographs.
- **Clear temperatures.** The thermostat card emphasizes the current reading
  by default, alongside a large labeled setpoint. Choose either reading as
  primary and show a time-to-temperature estimate when the Nest reports one;
  physical display support requires Thaw 1.13.5 or later.
- **Display and device settings together.** Configure wake behavior, Glance,
  weather sources and notifications, then inspect privacy reports, hardware,
  reported wiring and firmware updates in the same sidebar editor.
- **Guided USB setup.** Install the latest signed Thaw on a third-generation
  Nest, choose its Home Assistant room, and add it automatically. New entries
  start with Porcelain; existing entries keep their selected appearance.

This repository bundles the integration, sidebar editor, schedule dashboard
card, previews, fonts and artwork in one installation. Thaw supplies the
firmware and the renderer on the thermostat. The sidebar and dashboard card
ship with Plumage and share its package version.

[Install](#install) · [Latest release](https://github.com/booyasatoshi/plumage/releases/latest) ·
[Browse every asset](assets/README.md) · [Configuration](docs/PLUMAGE.md) ·
[Architecture](docs/ARCHITECTURE.md) ·
[Changes from the upstream projects](#what-changed-from-the-upstream-projects) ·
[Changelog](CHANGELOG.md)

## Why this project exists

Plumage builds on [Fledge Home Assistant](https://github.com/sysmoon14/fledge-homeassistant)
and its [Fledge thermostat controller](https://github.com/sysmoon14/fledge),
created by [sysmoon14](https://github.com/sysmoon14). Their ring-controlled cards,
editor, glance, notifications and schedule controls are the starting point,
not inventions of this project. Both sit on
[unfr0zen](https://github.com/unfr0zen/unfr0zen)'s local thermostat foundation.

Thaw carries the controller experience onto that current thermostat foundation,
while Plumage develops the Home Assistant side: a shared visual language,
broader entity coverage, practical room and station configuration, and clearer
device information. Separate repositories let integration changes ship without
rebuilding or reinstalling thermostat firmware.

On GitHub, Plumage is an **independent repository**, not a repository registered
in GitHub's fork network. Its code nevertheless contains GPL derivative work
imported from Fledge. GitHub's repository metadata does not erase that lineage
or the authors' credit. The original integration baseline is commit
[`2fc3bbda351d78e743b9a9156d4b2adb55b9ef7d`](https://github.com/sysmoon14/fledge-homeassistant/tree/2fc3bbda351d78e743b9a9156d4b2adb55b9ef7d).

## What runs where

| Part | Runs in | Responsibility |
| --- | --- | --- |
| Plumage integration | Home Assistant | Entity selection, options, state feeds, command validation, weather, artwork delivery and device information |
| Plumage sidebar | Your browser, served by the integration | Card arrangement, previews, theme selection, glance, wake and thermostat configuration |
| Plumage schedule card | Home Assistant dashboards | The bundled schedule editor; registered by the integration |
| Thaw service and renderer | The Nest thermostat | Stable drawing primitives, pack validation/cache, ring/button input, native settings, timers, offline thermostat control and built-in fallbacks |
| MQTT broker | Your local network | Card/state messages, supported commands, device reports and referenced artwork |
| Thaw USB wizard | Your browser, launched by Plumage | The existing signed Thaw installer, using USB on the browser computer; Plumage supplies setup and verifies enrollment |

Home Assistant supplies the selected state; Plumage prepares a card payload;
Thaw draws it on the Nest. Turning the ring sends an action back through MQTT;
Plumage validates it against the configured cards and available controls before
calling the relevant Home Assistant service. Controller pack previews and the Nest consume the same JSON scene definitions.
Browser SVG and the native rasterizer implement the same renderer API; native
fallback scenes still use their existing browser approximation.

### Set up a Nest over USB

Choose **Set up a Nest** in Plumage, or **Set up a Nest over USB** when adding
the integration. The third-generation installer is the same wizard maintained
by Thaw, fetched as an authenticated release package. Wizard files use URLs tied
to the verified package so updates load the current installer. No desktop
executable is needed. Use a desktop browser with WebHID, WebUSB and Web Serial
support and open Home Assistant over HTTPS; a certificate issued by a CA trusted
by that browser works. Connect the USB data cable to that browser's computer.

Each new setup session checks GitHub for the latest stable Thaw release and
verifies its supported Gen3 bundle, signature and file inventory. The selected
firmware stays fixed for that session, including reconnects and retries. A new
session checks again. If the latest release is unavailable, incompatible or
fails verification, setup stops instead of installing an older bundled version.

The **Prepare** screen shows USB connection instructions and hold-and-release
pictures. Connect the display to this computer, keep USB connected, hold until
the screen goes dark, and release without pressing again. Then select **Start
setup**, which opens the browser's permission chooser directly when needed.
Existing grants are reused automatically. A dark screen is expected while the
wizard waits for actual USB download detection; the same sequence applies when
reinstalling Thaw.

Background preparation and reconnects show animated waiting progress. Later
permission choosers open automatically while the browser permits; new USB or
serial permissions can require one page click under the browser's rules.

The wizard accepts the Wi-Fi network name and password over its temporary USB
connection before installing or reflashing the latest signed Thaw release.
The wizard checks Wi-Fi readiness before requesting credentials and retries
temporary failures. Network names and passwords can contain spaces.
Choose **Keep saved Wi-Fi settings** to leave network configuration unchanged.
The password is sent directly to the Nest, without passing through Home
Assistant's setup messages or saved records. Other saved Nest settings remain.
Plumage provides the current MQTT configuration and waits for verified installed
files and a fresh matching device report before adding the Nest automatically.
Existing Plumage entries retain their identity and settings.
Verified enrollment checkpoints survive a Home Assistant restart without
repeating firmware installation; fresh device reports remain required.
See [USB setup](docs/PLUMAGE.md#usb-setup) for details.

## Cards, controls and information

Use the Cards tab to select entities, reorder them, rename cards for the Nest,
and preview an open card. The desktop editor places screen order on the left,
the selected screen settings in the middle and the Nest preview on the right.
With Thaw 1.7.1, press once to select a primary
control, turn to adjust and press again to finish; long press opens optional
actions. The thermostat's own card can occupy its own position;
settings and features follow the capabilities advertised by the installed build.

The sidebar is the main editor for each Nest. **Cards** chooses controls and
their behavior. **Display** brings together the screen shown at wake, far/near
presence, the Glance layout, weather sources and screen power. **Notifications**
previews alerts. **Privacy** shows the selected Nest’s privacy and connection
reports. **Device** shows heating status, native settings, identity and
updates. Native Settings are grouped with device identity, and the heating
temperature source is grouped with heating and cooling. The integration's Configure action links to this same editor; the
physical MQTT device remains available for Home Assistant automations and
advanced heating or diagnostic entities.

Display opens one section at a time: Wake behavior, Glance, Weather or Screen
power. Glance places its editor on the left and preview on the right, with the
editor first on narrow screens. Background status updates preserve open menus, list scroll and unsaved
Weather or Glance changes. The **Privacy** tab presents the [privacy report](docs/DEVICE_PRIVACY.md)
with all sections expanded initially.
On supported firmware it shows credential-presence and local-configuration
reports separately from passive connection snapshots, with report age and
coverage. Older devices retain explicit unknown states. Google account
association stays unchecked, and a socket snapshot does not establish traffic
volume, destination ownership or firewall enforcement.

Open the shared **Bluetooth beacons** entry in Plumage to see **Nearby tags**
while receivers listen.
Approved beacons and their Plumage observation entities belong to that shared
entry rather than to the Nest that first heard them. Existing device IDs, entity
IDs, user names and calibration references survive the ownership migration. Each nearby row has its own approval button; opening the row's details
is optional. Every add action is labeled **Add to Home Assistant**. The picker
groups repeated broadcasts into candidate rows, shows receiver signal and recency, and separates likely tracker
formats from general background broadcasts. Listening receivers populate the
temporary list automatically. **Help identify my tag** compares current
observations before you select and approve a candidate. Adding a supported standard iBeacon
explicitly approves it; nearby broadcasts are not enrolled automatically.
Approved packets enter Home Assistant's existing
[iBeacon Tracker](https://www.home-assistant.io/integrations/ibeacon/), which owns
the devices, presence state and native RSSI entities. Plumage attaches recent
signal, last-seen and receiver measurements to those existing devices, with a
qualified **Signal change** indicator. Its latest receiver is the one that most
recently heard the tag, not necessarily the strongest or nearest receiver.
Signal changes can have many causes and do not establish movement or location.
Native HA sensor refresh and away timing remain unchanged. Restored measurements
are marked historical until new accepted packets arrive.

Plumage reuses Home Assistant's Bluetooth receiver API and `ibeacon-ble` parser.
Unselected broadcasts remain temporary. For a Find My or other non-iBeacon
broadcast, **Add to Home Assistant** creates a normal HA device with
address-specific observations, last measurements and a current
observation indicator. This is separate from HA's iBeacon presence tracker.
A company identifier describes a format owner, not a verified product. An
AirTag's durable identity remains unresolved: when its address rotates, the new
address is not automatically associated with the saved HA device. No room or
location estimator is included.

For an iPhone, choose **Add iPhone** in the shared beacon view. A prepared
pairing receiver opens a two-minute Bluetooth pairing window. Pair from the
phone's Bluetooth settings, then wait for a real identity-matched advertisement
before choosing **Add to Home Assistant**. Plumage uses Home Assistant's existing
private-BLE resolver and presence coordinator without adding another integration.
Its private key joins rotating addresses to one HA device across receivers;
unknown phones are not enrolled. Some iOS versions do not share an identity key,
and a sleeping phone may advertise irregularly. Setup reports those limits rather
than treating pairing or an old observation as current presence.
See [iPhone enrollment](docs/PLUMAGE.md#iphones-with-private-bluetooth-identity).

Approved beacons can be assigned to a Home Assistant **Person** in their row's
**Person and greetings** settings. Enable proximity greetings to show a brief
“Good morning Alex”, “Good afternoon Alex” or “Good evening Alex” on a
compatible Nest when that Nest observes the assigned beacon nearby. The default
is an estimated one metre, with a short dwell and a cooldown to avoid repeated
greetings. Assignment is shared; distance calibration remains specific to each
receiver. See [proximity greetings](docs/PLUMAGE.md#person-assignment-and-proximity-greetings).

You can explicitly record a known-distance RSSI calibration for rough distance
estimates, including a Find My broadcast, on a particular receiver. The saved
reference applies to that same address, address type and receiver RSSI profile;
it does not follow a rotating physical AirTag. Without a usable reference,
iBeacons can use their advertised calibration and other distances remain
unavailable. **Make tag ring** uses an existing supported HA
device Ring button when available. It does not make a Nest beep in place of the
tag or add a new AirTag control protocol.
See [Bluetooth beacons](docs/PLUMAGE.md#bluetooth-beacons) for the Add steps,
freshness rules, native HA timing and identity limits.

| Entity or card | What the Nest can show or do |
| --- | --- |
| Lights and light groups | On/off, supported brightness, white temperature and color controls; a group can contain its member lights |
| Switches and input booleans | On/off |
| Fans | On/off and supported speed controls |
| Climate | Target temperature, supported modes and presets; optional room-temperature ticks on the dial |
| Media players | Playback, volume, track navigation and supported source selection; explicit power controls when the entity advertises them |
| Covers | Supported open/close/stop, position and tilt controls |
| Locks | Explicit lock/unlock actions with current-state checks |
| Scenes, scripts and buttons | Run or press the configured action |
| Select helpers | Choose an offered option |
| Alarm panels | Supported arm modes and disarm, including the configured code flow |
| Cameras | Periodically refreshed JPEG snapshots while the camera card is open |
| Glance faces | A configurable information layout among the cards, with selected actions |
| Focus | The inherited timer card and its Home Assistant entities/events |
| Sensors, binary sensors and weather | Values, units, meaningful binary states and weather conditions |
| Other status entities | Read-only cards for vacuums, water heaters, people/trackers, remotes, calendars, lists, valves, humidifiers, sirens, updates, events, numbers and counters |

A status card provides a readable value; it does not add controls to an entity.
Features still depend on that entity's supported features and the installed
thermostat firmware. Notifications, the glance, timers, ring limits, schedule
editing and other established upstream functions are retained.

A Nest can operate Home Assistant cards and temperature controls together,
including climate cards for another room. Its own thermostat card follows the
existing show/hide and Screens order preferences. Heating temperature sources,
wake choices and room photographs remain available independently of attachment.

Device reports physical backplate attachment, wire evidence, reported equipment
type, input voltage and USB VBUS separately when Thaw supplies them, with sources
and reasons for unknown values. Attachment alone proves neither HVAC wiring nor
equipment power. Thaw handles ordinary standalone attachment warnings
automatically while retaining native safety interlocks and explicit settings.
Prior Device use choices are ignored; no new setup choice is required. Native
heating, equipment configuration and safety remain under the thermostat foundation.

Unsaved changes, Revert and Save appear at the top of every editor page. Device
network identity uses thermostat reports or matching Home Assistant registry data.

## Controller themes and shared artwork

| Appearance | Style | Pack ID |
| --- | --- | --- |
| Classic Nest | The familiar thermostat appearance | `nest` |
| Porcelain | A light, restrained card interface | `porcelain` |
| Aurora | A colorful, illuminated interface | `aurora` |
| Cobalt | Blue glaze, porcelain and amber | `cobalt` |
| Juniper | Celadon, forest and clay | `juniper` |
| Ember | Smoked plum, copper and dusk | `ember` |
| Studio Orbit | A dark interface with bright orbital accents | `studio-orbit` |

Porcelain’s historical browser preview ID is `plumage`; its installable pack ID
is `porcelain`.

Plumage owns installable **controller visual packs**: versioned JSON scenes,
palettes, typography, PNG graphics and vector glyph definitions in
[`frontend/visual-packs`](custom_components/plumage/frontend/visual-packs).
The editor discovers these files and previews the same definitions that Thaw
renders. A new pack using renderer API 1 needs a Plumage/content update and an
explicit selection; it does not need a new Thaw build. A new drawing primitive
or hardware behavior can still require a firmware change. See the
[authoring guide](docs/VISUAL_PACKS.md).

Thaw 1.4.0 introduced renderer API 1 and card protocol 23. A compatible Nest
advertises `visual_packs` and `renderer_api: 1`; Plumage checks those reported
capabilities before transferring content. Plumage sends bounded chunks through the local MQTT broker, waits for SHA-256 validation and
atomic durable activation, and displays the acknowledged active hash separately
from the requested selection. Installed packs persist without Home Assistant.
Missing or invalid content preserves the previous working pack or the built-in
renderer. Native fallback choices depend on the installed firmware; the editor
offers only choices the Nest reports. Older firmware retains its existing
controls and receives no unsupported pack transfer.
New USB or manually created thermostat entries default to Porcelain. Changing
an existing Nest’s appearance is an explicit selection; ordinary Plumage
updates preserve its saved choice. Firmware installation is a separate action.

Current Thaw uses external Plumage appearance content and generic rendering
primitives. Thaw 1.6.1 removed the legacy Lua home-dial engine and
firmware-owned named themes and illustrations. Controller visual packs use
bounded declarative scenes while actions, security prompts and thermostat
safety stay in the native runtime.

Plumage's artwork is shared across these themes. It currently includes
**96 dimensional transparent PNGs**, **seven material-background PNGs**,
**21 SVG illustrations**, **4,298 thermostat symbol glyphs**, the bundled UI
fonts, six reference palettes, seven installable controller packs and the
Plumage brand artwork. The [asset browser](assets/README.md) shows the full
collection and links to its files, metadata and notices. Device and weather
images cover lighting, media, appliances, climate, networking, security,
transport, solar measurements, notifications and other common entities.

The integration chooses an image from an entity's domain, device class, name,
icon, manufacturer and model. Doors, gates, garages and curtains can change
images as their state changes. Unknown devices keep a generic image or their
Home Assistant icon. Branded object images describe the represented device;
they do not imply affiliation with its manufacturer.

Only catalogue artwork referenced by the complete screen payload is sent over
MQTT. Weather Glance and custom Weather faces receive their current-condition
PNG before their screen reference, including temporary previews. A selected
appearance carries its own bounded background image; selection does not copy
the entire illustration catalogue. Current Thaw keeps generic drawing
fallbacks while Plumage supplies the appearance pixels. Album artwork, camera snapshots and room photographs use
their own image paths. Material icons remain named in card data. An active controller pack can supply
additional or replacement vector paths for those names without firmware changes. The complete
[thermostat symbol index](assets/symbols/README.md) contains the exact Thaw
v1.2.1 subset: 1,382 Material Design Icons plus 486 Material Symbols in each
of six styles. Its catalogue includes SVG paths and view boxes for inspection;
it does not claim every icon offered by Home Assistant exists on the thermostat.

### Matching the physical screen

Each of the seven appearances includes its exact 480-pixel material background.
Thaw 1.7.0 can use that supplied image behind its generic thermostat and Glance
composition, keeping the physical screen aligned with the preview. Existing
pack selections reconcile the new content by version and hash; they retain
their IDs. These backgrounds are Plumage assets, not embedded firmware art.

| Feature | Required device support |
| --- | --- |
| External current-condition artwork on large Weather views | Thaw 1.6.1 or another compatible image-capable build |
| Weather artwork beside Glance text lines | `glance_line_artwork` capability, supplied by Thaw 1.7.0 |
| Supplied backgrounds behind generic screen composition | `native_background_image` capability, supplied by Thaw 1.7.0 |
| Device privacy reports | Schema-1 `privacy_report` capability, supplied by Thaw 1.7.0 |
| Configuration confirmation sound | Schema-1 `configuration_chime` capability, supplied by Thaw 1.7.0 |

A supported Nest can sound one brief confirmation after an intentional save's
screen and artwork publication completes, or after it acknowledges a selected
appearance. Background state refreshes remain quiet. Installing Plumage alone
never installs Thaw. Supporting firmware also uses the supplied weather PNG
beside Glance text lines. The separate Nest-native weather screen retains its
existing resource path.

### Room photographs

A thermostat or climate card can use the photograph of its explicitly assigned
Home Assistant area. The photograph fills the circular screen, with a broad
fade from row 300 to the bottom edge at row 480. The appearance blends through
the lower photo without a solid lower panel. White text with thin dark outlines
and a shared top contrast overlay keep labels readable on compatible firmware. The room name sits above the scene; the HVAC mode, current action
and fan status sit above the target and current room temperatures. The fan
indicator rotates only when the fan reports running. An unreported fan status
is shown as unknown, independently of its automatic scheduling setting.
Entity area assignments take priority over device assignments for climate
cards. For the Nest's own card, Plumage checks the thermostat device's area,
then its climate entity's area, then the linked Plumage cards device's area.
The cards device supplies an area only when the thermostat and its climate
entity have no assigned area. An unassigned device, an area without a photo,
or an unusable image keeps the normal device artwork. Changing these area
assignments or removing or replacing the area photograph updates the card.

Room photos are local user data, not repository assets. Plumage uses explicit
Home Assistant area assignments. During USB setup, the room you select supplies
the new Nest’s initial name and area; later changes use Home Assistant’s normal
device and entity settings.
The photo layout and status display were introduced in Plumage 1.2.0 and
Thaw 1.3.0. Plumage 1.2.1 added the 240 KiB photo budget; Thaw 1.3.1 corrected
the MQTT receive bound. Plumage 1.3.1 and Thaw 1.4.0 retain both fixes.
Without a usable photo, each theme keeps its regular artwork and layout with
the same HVAC and fan status indicators.
Prepared photos stay within a 240 KiB transport budget. Plumage preserves the
480-pixel layout and transparent fade, reducing RGB precision only if needed
to fit the photograph within that budget.

## Local weather and thermostat information

A forecast provider can supply conditions and forecasts while a real weather
station supplies current measurements. The Display tab exposes optional
sources for **outside temperature, humidity, feels-like temperature, dew point,
pressure, wind speed, wind gusts, wind direction, UV index, solar irradiance,
rain rate, rainfall total and cloud cover**. Ambient Weather and template sensors
remain selectable when their integration omits a device class.

Usable selected readings override the corresponding provider readings. The
provider remains responsible for its conditions and forecast. The native weather
screen uses the fields its firmware understands; additional station values can
also appear on their own sensor cards or glance lines. See the
[weather configuration](docs/PLUMAGE.md#live-weather-stations) for the source
mapping and fallback rules. Display weather and an external room thermometer
used for HVAC regulation are separate choices.

The integration's service headings follow the thermostat's friendly name.
The Device tab shows the serial, reported IP and MAC addresses, installed
Thaw firmware, original Nest software, protocol and Plumage package version. **HVAC
wiring detected** includes a diagram drawn from that Nest’s last reported
terminal names over a dimensional backplate illustration. Colored overlays use
conventional terminal colors; physical wire colors can differ. Detached,
confirmed unwired and explicitly controller-only Nests
omit the wiring section. Missing reports remain unknown; wire colors and
terminal power are not inferred. The diagram does not capture or change the
physical Nest screen.
Its Bluetooth sensor section lists reported physical Nest sensor pairings and
which is selected, keeping a virtual Home Assistant thermometer separate.
The section appears only when this Nest reports paired sensors. Addresses and
pairings are never invented. Firmware actions sit directly below the installed
Thaw version. The Nest heading links to its MQTT device details when available;
the Plumage label links to integration status. A red **Remove thermostat** action
at the right of the main tab row opens the existing removal review and explicit
confirmation.

### Firmware update progress

Plumage displays the progress reported by Thaw’s local updater; this telemetry
was introduced in Thaw 1.4.1.
When the package server reports its size, the download bar follows actual
received bytes. An unknown size shows byte counts without a percentage.
Verification, installation and restart have separate stage labels and an
indeterminate bar; downloading 100% does not mean installation has finished.

The display distinguishes the last actual progress from the last live report.
A heartbeat can show that the updater is still reporting while its current
stage remains unchanged. Cached reports and lost contact are labeled, and
reported errors remain visible. A quiet or slow stage alone does not establish
that a Nest has failed. Older firmware keeps its existing update controls and
busy indicator without an invented percentage. The installed firmware must
support this telemetry; Plumage cannot add it to an older updater or observe
an arbitrary recovery or administrative upload. See
[firmware update progress](docs/PLUMAGE.md#firmware-update-progress) for details.

## What changed from the upstream projects

The following table separates retained upstream behavior from Plumage's material
changes. It describes delivered behavior, not a claim to have originated every
feature in the interface.

| Area | Upstream foundation | Plumage and matching Thaw changes |
| --- | --- | --- |
| Local thermostat access | unfr0zen's USB recovery, native-client patching, sensors, MQTT/Matter/Zigbee and signed updater | Thaw preserves that foundation; Plumage consumes the local MQTT interface |
| Ring-controlled cards | Fledge's chooser, controls, state machine, card protocol and native display hooks | Thaw ports the controller onto the current thermostat foundation; Plumage keeps the compatible payload model |
| Sidebar and schedules | Fledge's arrangement editor, previews and dashboard schedule card | Plumage branding, bundled package/version, additional previews and clearer configuration; no separate cards repository |
| Display appearance | Fledge's existing appearance and the Nest look | Seven external appearance packs with shared scene definitions, typography and artwork, rendered through Thaw’s generic API |
| Artwork | Upstream icons, album art, camera stills and existing image handling | Shared dimensional catalogue across configuration and Nest screens, semantic entity/device matching, current-condition weather, referenced-asset delivery and assigned-area photographs |
| Basic controls | Upstream light warmth/color, climate modes, media playback/volume, covers, fans and alarm code flows | Explicit supported media power and door-lock controls, with protocol/capability checks |
| Information cards | Upstream configurable glance, face cards and their existing sensor/calendar/battery content | Ordinary read-only entity cards across the added status domains, meaningful state labels, measurement formatting and semantic icons |
| Wake and glance | Upstream far/near choices, custom layouts, night behavior and actions | Capability-aware Thaw integration and clearer supported/unsupported controls; hardware default-wake changes belong to Thaw |
| Weather | Upstream weather provider, forecast feed, outside thermometer and room sensor feeds | Thirteen live station selectors, permissive sensor selection, numeric validation and merged current observations |
| Device identity | Upstream MQTT discovery and thermostat rename control | Friendly integration headings kept in sync with the thermostat, reported IP/MAC and physical Bluetooth pairing details |
| Temperature sensors | unfr0zen's paired sensor manager and virtual external thermometer | Capability-aware distinction between physical pairings and the virtual input; accurate source guidance |
| Compatibility | Upstream numeric card protocols | Additional retained capability metadata, theme confirmation and handling of reports containing both flags and metadata |
| Releases | Original integration and firmware release identifiers | Independent Plumage semantic versions from one manifest; integration, sidebar, schedule card and assets delivered together; no automatic firmware update check |
| Migration | Existing settings and registry identifiers | A backed-up migration path retaining configured cards and IDs under the Plumage integration |
| Repository | Imported firmware repository history and integration sources | Integration-only tree, browsable asset catalogue and integration-only release packaging; firmware development belongs in Thaw |

Notifications and responses, the Focus timer, schedule editing, glance faces,
night layouts, ring limits, light color controls, camera snapshots and many
other mature functions were present upstream. Their continued availability is
not listed as a new Plumage invention. The
[release history](docs/CHANGE_HISTORY.md) records the Plumage changes without
mixing them with thermostat firmware releases.

## What Thaw contributes

Thaw is the companion firmware project. Its
[releases](https://github.com/booyasatoshi/thaw/releases/latest) provide the
thermostat runtime, signed setup bundles and firmware updates. Current features
include:

- Generic scene drawing, bounded content validation and durable activation of
  Plumage appearance packs. Renderer API 1 was introduced in Thaw 1.4.0;
  current appearance content is supplied by Plumage.
- Local thermostat operation, physical Nest temperature-sensor support,
  MQTT discovery and the signed bundle/update engine inherited from unfr0zen.
- Ring and button controls, native display hooks and capability reports.
  Thaw 1.13.5 adds card protocol 24, configurable temperature emphasis and
  display of the Nest’s time-to-temperature estimate when available.
- Display brightness, presence and wake behavior, portable-power feedback,
  charging indications, clock preferences and startup branding.
- Reported attachment, HVAC wiring, power, sensor and privacy diagnostics,
  with explicit unknown states when a measurement is unavailable.
- Referenced device illustrations, current-condition weather graphics,
  room photographs and bounded image reception.
- Updater download-byte counts, installation stages, heartbeat reports and
  restart outcomes. Update-progress telemetry was introduced in Thaw 1.4.1.

Native heating, equipment configuration and safety remain on the thermostat.
A feature appears in Plumage only when the installed firmware and device
provide the required support.

The signed updater is inherited infrastructure that Thaw retains and configures
for its own releases; Plumage does not provide a second firmware updater.
Brightness, charging feedback, boot graphics, sensor initialization and native
rendering are firmware responsibilities. They are described here so users know
how the two projects fit together; installing Plumage does not install them.

**Known firmware limits:** the ambient reading is a unitless native scalar;
separate infrared light remains unmeasured. Battery percentage uses available
hardware capacity or a settled voltage estimate, rather than establishing a
calibrated portable endurance benchmark. Camera cards request JPEG snapshots
about every three seconds while open; continuous H.264, RTSP and WebRTC playback
is not implemented. A browser preview or successful installation does not
establish physical timing or portable runtime.

## Install

Use **Home Assistant 2026.3 or later**, its MQTT integration, and a compatible
Thaw installation with panel support connected to the same MQTT broker.
Thaw's released controller guide targets second- and third-generation Nest
Learning Thermostats. Broader support in its thermostat foundation does not
establish the same controller support on every Nest model.

1. Add `https://github.com/booyasatoshi/plumage` as an **Integration** custom
   repository in HACS and install **Plumage**.
2. Restart Home Assistant.
3. Under **Settings → Devices & services**, accept the discovered thermostat or
   choose **Add integration → Plumage**.
4. Open **Plumage** in the sidebar and choose its cards and display settings.

For manual installation, copy `custom_components/plumage` into the same path in
your Home Assistant configuration directory. A release's `plumage.zip` contains
the component files at its root; extract it into `custom_components/plumage`,
then restart Home Assistant. The sidebar and schedule-card module are served
and registered by the integration.

### Migrate an existing Fledge installation

Stop Home Assistant and back up its configuration before migration. Use the
migration utility to preview the eligible integration's registry/configuration
changes, then apply them:

```sh
python3 migrate_config.py --config /path/to/home-assistant --source-domain fledge
python3 migrate_config.py --config /path/to/home-assistant --source-domain fledge --apply
```

The migration retains configuration-entry, entity and device IDs, selected
cards and options while moving the companion to Plumage. It saves a backup of
affected files. Install the new component before restarting and remove the old
component/HACS record to prevent a later update reinstating it. Do not add a
second entry for the same thermostat as a migration shortcut.

## Versions and releases

The [latest stable release](https://github.com/booyasatoshi/plumage/releases/latest)
contains the installable Plumage package and its download checksums.
[`custom_components/plumage/manifest.json`](custom_components/plumage/manifest.json)
is the package version source. The integration, sidebar editor, schedule card
and runtime assets ship together; the sidebar displays the installed version
and uses versioned URLs for its modules.

Plumage and Thaw have independent versions. Appearance packs require renderer
API 1; update progress requires the corresponding Thaw telemetry; physical
temperature emphasis requires Thaw 1.13.5 or later. The editor uses advertised
capabilities to determine which controls are available.

Plumage updates preserve saved settings and appearance choices. They do not
install thermostat firmware or automatically request a firmware update check.
Firmware updates remain explicit actions in the Device tab.

Patch versions contain fixes, minor versions add compatible features and major
versions identify breaking changes. A published `vX.Y.Z` tag must match the
manifest. The release supplies these files:

| Download | Contents and use |
| --- | --- |
| [plumage.zip](https://github.com/booyasatoshi/plumage/releases/latest/download/plumage.zip) | The full installable integration, bundled editor/card and runtime assets; HACS installs this archive |
| [plumage-artwork.zip](https://github.com/booyasatoshi/plumage/releases/latest/download/plumage-artwork.zip) | Standalone artwork, symbols, fonts, native-preset metadata, installable visual-pack JSON, brand assets and notices for browsing or reuse; not a firmware installer |
| [component-files.sha256](https://github.com/booyasatoshi/plumage/releases/latest/download/component-files.sha256) | Per-file hashes for matching a deployed integration to the published component |
| [SHA256SUMS](https://github.com/booyasatoshi/plumage/releases/latest/download/SHA256SUMS) | Release download checksums |

The artwork download is optional; the integration already includes its required
runtime files. The archive includes both native-preset reference metadata and
installable controller visual-pack definitions. A compatible Thaw renderer
consumes those packs; the archive does not contain firmware.
[CHANGELOG.md](CHANGELOG.md) records changes by release.

## Repository layout and remaining work

| Location | Contents |
| --- | --- |
| `custom_components/plumage/` | Installable integration and bundled frontend |
| `assets/` | Browsable asset index, galleries, metadata and current and original brand masters; runtime files remain with the component |
| `docs/` | Configuration, architecture and detailed change history |
| `tests/` | Integration/frontend regression sources |
| `migrate_config.py` | Backed-up structural configuration migration |
| `.github/workflows/` | Syntax checks and integration release packaging |

No thermostat firmware, USB loaders, recovery applications, firmware build
images or historical product website are shipped in this integration tree.
The source history and links below preserve provenance without requiring those
unrelated files in every integration checkout.

Further work includes more reliable optional diagnostics across firmware
families, additional semantic artwork coverage, closer preview/native matching,
and useful presentation of station measurements on firmware screens that do not
yet consume them. Confirmation of the detached wake correction and future
continuous camera video remain Thaw work, separate from this integration release.

## Credits and license

Plumage is maintained by [booyasatoshi](https://github.com/booyasatoshi). It is
GPL derivative software and retains the
[GNU General Public License v3.0](LICENSE). Original copyrights and bundled
third-party notices remain in effect.

- **[sysmoon14](https://github.com/sysmoon14)** created
  [Fledge](https://github.com/sysmoon14/fledge) and
  [Fledge Home Assistant](https://github.com/sysmoon14/fledge-homeassistant).
  Their controller, protocol, sidebar, schedule editor, glance, notifications,
  timers and interaction design are substantial foundations of Plumage and Thaw.
- **Will, [will-tm](https://github.com/will-tm)**, wrote nearly all of
  [unfr0zen](https://github.com/unfr0zen/unfr0zen): USB entry and recovery,
  NAND backup, native-client patching, hardware reverse engineering,
  `nestlocal`, sensors and local MQTT, Matter and Zigbee support. Thanks also to
  **[calin2k](https://github.com/calin2k)** and all upstream contributors.
- **[Home Assistant](https://www.home-assistant.io/)** and its contributors
  provide the framework, registry, frontend, selectors, MQTT and service APIs.
- **[Bas Milius](https://github.com/basmilius/meteocons)** created the Meteocons
  weather illustrations. Their MIT notice remains beside the
  [derived SVGs](custom_components/plumage/frontend/illustrations/METEOCONS-LICENSE.txt).
- **The DM Sans and Outfit project authors** supply the bundled fonts under the
  SIL Open Font License; their
  [notices](custom_components/plumage/frontend/fonts) are retained.
  **[Pictogrammers](https://pictogrammers.com/library/mdi/)** and
  **[Google](https://github.com/google/material-design-icons)** provide the
  Material icon families used across the interface and thermostat.

The firmware lineage also credits NXP's U-Boot, BusyBox, Project CHIP's rs-matter,
OpenThread, Silicon Labs' Gecko SDK/EmberZNet, ozkl's doomgeneric, id Software's
DOOM, Quarkslab's security research, evan-hoddinott's diamond3 loader, and the
cuckoo loader work by ajb142 and guyman70718. Those firmware components and their
licenses belong with the firmware source; they are not bundled in `plumage.zip`.

The feather is Plumage’s identity; the README uses its transparent
feather-and-Nest composite. The [identity notes](assets/icon/PLUMAGE.md) record
both masters and distinguish the README artwork from the installed logo
exports. Upstream project logos are not reused as Plumage branding. Project
artwork provenance and licenses are linked from the [asset index](assets/README.md). Plumage and Thaw are independent projects, not
affiliated with or endorsed by Google or Nest. Nest and Nest Learning Thermostat
are trademarks of Google LLC.


### Google Wifi BLE receivers

Prepared OpenWrt Google Wifi pucks can join the same beacon catalogue as Thaw
receivers. Add the Plumage integration, choose **Add a Google Wifi Bluetooth
receiver**, then enter its Bluetooth controller address and receiver name.
The independent receiver has its own Home Assistant device and area; it does
not acquire Nest screens, thermostat controls or firmware settings. A guarded
compatibility adapter preserves native iBeacon expiry for passive sources on
affected Home Assistant versions. See
[the receiver contract and enrollment procedure](docs/BLE_RECEIVERS.md).
