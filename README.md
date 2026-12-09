<p align="center">
  <img src="assets/icon/plumage.png" width="128" height="128" alt="Plumage">
</p>

# Plumage

**Your Home Assistant controls, on the Nest you already own.**

Plumage is the Home Assistant integration for
[Thaw](https://github.com/booyasatoshi/thaw). Choose the devices and information
that belong on your Nest thermostat, arrange their cards, preview their
appearance, and configure what the screen shows when someone approaches. The
Nest's ring becomes a physical control for your local Home Assistant devices.

This repository contains the integration, its sidebar editor, the bundled
schedule dashboard card, previews, icons and artwork. Install it once in Home
Assistant. The companion firmware and the renderer that actually draws on the
thermostat live in Thaw. **There is no separate Plumage cards repository or
independently versioned card download.**

[Install](#install) · [Browse every asset](assets/README.md) ·
[Architecture](docs/ARCHITECTURE.md) · [Configuration](docs/PLUMAGE.md) ·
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
| Thaw service and renderer | The Nest thermostat | Physical display, ring/button input, native settings, six built-in display themes, timers and device behavior |
| MQTT broker | Your local network | Card/state messages, supported commands, device reports and referenced artwork |

Home Assistant supplies the selected state; Plumage prepares a card payload;
Thaw draws it on the Nest. Turning the ring sends an action back through MQTT;
Plumage validates it against the configured cards and available controls before
calling the relevant Home Assistant service. The sidebar preview mirrors the
native interface in browser code; it is not the firmware renderer running in a
web page.

## Cards, controls and information

Use the Cards tab to select entities, reorder them, rename cards for the Nest,
and preview an open card. The thermostat's own card can occupy its own position;
settings and features follow the capabilities advertised by the installed build.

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

Thaw does not port Fledge's alternative heating-demand engine or its **Act as a
thermostat** override. Capability reporting suppresses those controls. Hiding the
thermostat card only changes the display; it does not switch HVAC off or infer
a hardware role. Native thermostat operating modes and safety functions remain
under the thermostat foundation.

## Six display themes, one shared artwork library

| Theme | Appearance | Browser preset ID |
| --- | --- | --- |
| Classic Nest | The familiar thermostat appearance | `nest` |
| Porcelain | A light, restrained card interface | `plumage` |
| Aurora | A colorful, illuminated interface | `aurora` |
| Cobalt | Blue glaze, porcelain and amber | `cobalt` |
| Juniper | Celadon, forest and clay | `juniper` |
| Ember | Smoked plum, copper and dusk | `ember` |

The **physical themes are built into Thaw**, including their painters, fonts
and native layouts. Plumage contains their browser preview equivalents and the
selector that requests an installed theme. Selecting a theme sends its name;
it does not upload a theme pack, replace firmware or transfer a renderer.
The Nest confirms its saved selection before the editor reports it active.
Without a supported device selector, a choice affects the preview only.

These display-interface themes are also separate from the thermostat's native
home-screen dial theme mechanism. A native settings entity showing a stock dial
choice does not describe the Plumage sidebar's package version.

Plumage's artwork is shared across these themes. It currently includes
**95 transparent PNGs**, **21 SVG illustrations**, **4,298 thermostat symbol
glyphs**, the bundled UI fonts, six documented theme presets and the original
feather logo. The [asset browser](assets/README.md) shows the full
collection and links to its files, metadata and notices. Device and weather
images cover lighting, media, appliances, climate, networking, security,
transport, solar measurements, notifications and other common entities.

The integration chooses an image from an entity's domain, device class, name,
icon, manufacturer and model. Doors, gates, garages and curtains can change
images as their state changes. Unknown devices keep a generic image or their
Home Assistant icon. Branded object images describe the represented device;
they do not imply affiliation with its manufacturer.

Only artwork referenced by the configured card payload is sent over MQTT.
The Nest retains its embedded fallback images. Theme selection does not copy
the entire catalogue. Album artwork, camera snapshots and room photographs use
their own image paths. Material icons are passed as names; Home Assistant and
Thaw render them using their respective icon implementations. The complete
[thermostat symbol index](assets/symbols/README.md) contains the exact Thaw
v1.2.1 subset: 1,382 Material Design Icons plus 486 Material Symbols in each
of six styles. Its catalogue includes SVG paths and view boxes for inspection;
it does not claim every icon offered by Home Assistant exists on the thermostat.

### Room photographs

A thermostat or climate card can use the photograph of its explicitly assigned
Home Assistant area. The photograph fills the upper part of the circular
screen and fades smoothly into the selected theme behind the temperature
controls. The room name sits above the scene; the HVAC mode, current action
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

Room photos are local user data, not repository assets. Plumage does not guess
an area from a device's name or assign a thermostat to a room for you.
Plumage 1.2.0 includes this browser preview and supplies its prepared photograph
and status fields; Thaw 1.3.0 renders the matching layout on the thermostat.
Without a usable photo, each theme keeps its regular artwork and layout with
the same HVAC and fan status indicators.
Prepared photos stay within a 240 KiB transport budget. Plumage preserves the
480-pixel layout and transparent fade, reducing RGB precision only if needed
to fit the photograph within that budget.

## Local weather and thermostat information

A forecast provider can supply conditions and forecasts while a real weather
station supplies current measurements. The Thermostat tab exposes optional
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
The Thermostat tab shows the serial, reported IP and MAC addresses, installed
Thaw firmware, original Nest software, protocol and Plumage package version.
Its Bluetooth sensor section lists reported physical Nest sensor pairings and
which is selected, keeping a virtual Home Assistant thermometer separate.
A missing pairing report is shown as unreported; an explicitly empty roster
can be shown as no paired sensors. Addresses and pairings are never invented.

## What changed from the upstream projects

The following table separates retained upstream behavior from Plumage's material
changes. It describes delivered behavior, not a claim to have originated every
feature in the interface.

| Area | Upstream foundation | Plumage and matching Thaw changes |
| --- | --- | --- |
| Local thermostat access | unfr0zen's USB recovery, native-client patching, sensors, MQTT/Matter/Zigbee and signed updater | Thaw preserves that foundation; Plumage consumes the local MQTT interface |
| Ring-controlled cards | Fledge's chooser, controls, state machine, card protocol and native display hooks | Thaw ports the controller onto the current thermostat foundation; Plumage keeps the compatible payload model |
| Sidebar and schedules | Fledge's arrangement editor, previews and dashboard schedule card | Plumage branding, bundled package/version, additional previews and clearer configuration; no separate cards repository |
| Display appearance | Fledge's existing appearance and the Nest look | Porcelain and Aurora customization, plus Cobalt, Juniper and Ember palettes and matching native renderers in Thaw |
| Artwork | Upstream icons, album art, camera stills and existing image handling | Shared dimensional catalogue, semantic entity/device matching, state-specific images, referenced-asset delivery and assigned-area photographs |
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

Thaw is the companion firmware project. The released line through
[v1.2.2](https://github.com/booyasatoshi/thaw/releases/tag/v1.2.2) includes:

- The current local thermostat and sensor foundation, including existing paired
  Nest sensor handling and the authenticated signed bundle/update engine.
- The optional card controller, native display hooks, six built-in appearances,
  semantic artwork/photo references and MQTT card protocol 22.
- Saved automatic/manual display brightness and the Wi-Fi IPv4 address in native
  settings, plus the selected boot artwork.
- Portable-power feedback: a battery badge with an estimated percentage,
  debounced USB contact confirmation, a chime and temporary charging display,
  and USB wake enabled by default where the hardware exposes it.
- A persistent local 12/24-hour clock choice that applies to the controller
  screens and native custom clocks and survives incoming card updates.
- Clearing legacy sensor simulation during setup/startup and restored default
  real motion/approach wake behavior while honoring explicit display choices.
- The v1.2.2 correction for detached Gen 3 sensor reception, bounded reporter
  keepalive while awake, and native presence/wake configuration before sleep.
  It preserves physical base detection and the attached thermostat control path.

The signed updater is inherited infrastructure that Thaw retains and configures
for its own releases; Plumage does not provide a second firmware updater.
Brightness, charging feedback, boot graphics, sensor initialization and native
rendering are firmware responsibilities. They are described here so users know
how the two projects fit together; installing Plumage does not install them.

**Known firmware limits:** attached sensor/approach operation has been observed.
The detached correction is published in v1.2.2, but physical walk-up wake from
detached sleep has not yet been confirmed. The battery
percentage is a voltage estimate, not a calibrated capacity measurement. Camera
cards request JPEG snapshots about every three seconds while open; continuous
H.264, RTSP and WebRTC playback is not implemented. Do not infer hardware testing
or a fixed portable runtime from a browser preview or a successful installation.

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

The current integration-only release is **Plumage 1.1.0**. The independent
Plumage series began at 1.0.0, replacing the inherited 0.24.0 identifier.
`custom_components/plumage/manifest.json` is the single package version source.
The integration, sidebar editor, schedule dashboard card and packaged assets
ship together. Their browser URLs use that version to load matching modules.

**Thaw firmware, original Nest software and the card protocol remain separate
identifiers because they are different installed components.** A Nest running
Thaw v1.2.1 can correctly use Plumage 1.1.0. Plumage updates do not install or
automatically request a firmware update check. Firmware updates are a separate
explicit device action.

Patch versions contain fixes, minor versions add compatible features and major
versions identify breaking changes. A published `vX.Y.Z` tag must match the
manifest. The release supplies these files:

| Download | Contents and use |
| --- | --- |
| [plumage.zip](https://github.com/booyasatoshi/plumage/releases/download/v1.1.0/plumage.zip) | The full installable integration, bundled editor/card and runtime assets; HACS installs this archive |
| [plumage-artwork.zip](https://github.com/booyasatoshi/plumage/releases/download/v1.1.0/plumage-artwork.zip) | Standalone artwork, symbols, fonts, theme metadata, brand assets and notices for browsing or reuse; not a firmware installer |
| [component-files.sha256](https://github.com/booyasatoshi/plumage/releases/download/v1.1.0/component-files.sha256) | Per-file hashes for matching a deployed integration to the published component |
| [SHA256SUMS](https://github.com/booyasatoshi/plumage/releases/download/v1.1.0/SHA256SUMS) | Release download checksums |

The artwork download is optional; the integration already includes its required
runtime files. Theme metadata documents built-in presets and does not install
new physical renderers. [CHANGELOG.md](CHANGELOG.md) records changes by release.

## Repository layout and remaining work

| Location | Contents |
| --- | --- |
| `custom_components/plumage/` | Installable integration and bundled frontend |
| `assets/` | Browsable asset index, galleries, metadata and original brand master; runtime files remain with the component |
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

The feather logo is Plumage's own identity. Upstream logos are not reused as
Plumage branding. Project artwork provenance and licenses are linked from the
[asset index](assets/README.md). Plumage and Thaw are independent projects, not
affiliated with or endorsed by Google or Nest. Nest and Nest Learning Thermostat
are trademarks of Google LLC.
