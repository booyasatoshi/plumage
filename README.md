<p align="center">
  <img src="assets/icon/plumage.png" width="128" height="128" alt="Plumage">
</p>

# Plumage

Plumage turns a Nest thermostat running [Thaw](https://github.com/booyasatoshi/thaw)
into a local Home Assistant controller. Choose the devices, arrange their cards,
and decide what appears when someone approaches the Nest. Turn its ring to
browse and adjust supported controls; use the Plumage sidebar to configure and
preview the result.

The Home Assistant integration, sidebar editor, previews, artwork and schedule
card ship together. They communicate with the thermostat over your MQTT broker.
A Google account is not required for this local connection.

## Why Plumage exists

Plumage is a fork of
[sysmoon14's Fledge Home Assistant integration](https://github.com/sysmoon14/fledge-homeassistant),
built on the thermostat work in [Fledge](https://github.com/sysmoon14/fledge)
and [unfr0zen](https://github.com/unfr0zen/unfr0zen). The fork gives the Home
Assistant companion its own identity and release cycle while supporting Thaw's
expanded themes, shared dimensional artwork, room photographs and broader
controller use.

Plumage's work focuses on clear device names, useful configuration, consistent
previews and honest reporting of what each thermostat supports. The inherited
MQTT card protocol and saved identifiers remain compatible. The fork does not
change the ownership or credit for its upstream foundations.

## What it does

- Arrange cards for lights, climate devices, media players, locks, scenes,
  cameras, alarms and supported status entities.
- Preview Porcelain, Aurora, Cobalt, Juniper, Ember and the classic Nest look.
  Change the physical display theme when the firmware exposes that capability.
- Share dimensional device and weather artwork across themes, with state-aware
  images for doors, gates, garages and curtains.
- Use a Home Assistant area's photograph for the thermostat card, with a
  transparent edge that blends into its theme.
- Configure the glance, wake and presence behavior, notifications, timers and
  schedule cards supported by the installed thermostat firmware.
- Combine a forecast weather entity with live station measurements, including
  Ambient Weather sensors, instead of depending only on a forecast provider.
- Show friendly thermostat names, reported network addresses and paired Nest
  temperature sensor details in the device editor.

A status card does not imply control support. Features requiring a newer
thermostat protocol are enabled only when the installed firmware supports them.
See [configuration and compatibility](docs/PLUMAGE.md).

## Install

Use Home Assistant **2026.3 or later**, its MQTT integration, and a compatible
Thaw installation with panel support connected to the same broker.

1. In HACS, add `https://github.com/booyasatoshi/plumage` as an
   **Integration** custom repository and install **Plumage**.
2. Restart Home Assistant.
3. Open **Settings → Devices & services**, accept the discovered Plumage
   thermostat or choose **Add integration → Plumage**.
4. Open **Plumage** in the sidebar to choose cards and display settings.

For a manual installation, copy `custom_components/plumage` into the same path
under your Home Assistant configuration directory. Alternatively, extract the
release's `plumage.zip` into `custom_components/plumage` under your configuration
directory. Restart Home Assistant afterward.

### Migrating from Fledge

Stop Home Assistant, back up its configuration and run:

```sh
python3 migrate_config.py --config /path/to/home-assistant
python3 migrate_config.py --config /path/to/home-assistant --apply
```

The first command previews the migration. The second backs up the affected
files and preserves existing entry, entity and device IDs, selected cards and
options under the Plumage domain. Replace the old component with
`custom_components/plumage` before restarting. Remove the old Fledge HACS
record to prevent it reinstalling the previous component. See the
[migration details](docs/PLUMAGE.md#replace-an-existing-fledge-installation).

## Versions and updates

Plumage starts its own release series at **1.0.0**; the earlier **0.24.0**
identifier was inherited from Fledge. The integration manifest is the single
source for the Plumage version. The bundled sidebar and schedule card use the
same release and are delivered together. Patch releases fix behavior, minor
releases add compatible features, and major releases identify breaking changes.

**Thaw firmware has a separate version.** It runs on the thermostat and includes
the device service and native display code. Nest's original system software
and the MQTT card protocol have their own identifiers as well. The editor
labels these explicitly; they are not additional Plumage card versions.
Updating Plumage does not install or automatically check for thermostat firmware.
Choose firmware updates separately through the thermostat's update entity.

See [the changelog](CHANGELOG.md) for improvements and compatibility notes.

## Remaining work

- Improve discovery and presentation of optional device diagnostics across
  firmware families. An address or paired-sensor list can only be shown when
  Home Assistant or the firmware reports it.
- Expand artwork coverage and refine the browser preview as more entity types
  and supported thermostat capabilities are added.
- Keep the local weather configuration useful for station integrations with
  incomplete device classes and unavailable readings.
- Coordinate future display features with Thaw through explicit protocol
  capabilities. Continuous camera video and reliable detached sensor operation
  remain firmware work; the existing camera view uses periodically refreshed
  JPEG images. This Plumage release does not resolve those firmware gaps.

## Source layout and development

`custom_components/plumage` is the installable integration; its `frontend`
directory contains the bundled browser modules and assets. `migrate_config.py`
handles the Fledge-to-Plumage configuration migration. Installation, MQTT and
development details are in [docs/PLUMAGE.md](docs/PLUMAGE.md).

The repository retains historical Fledge firmware source and notices for
provenance. Current thermostat firmware development and firmware releases live
in [Thaw](https://github.com/booyasatoshi/thaw). Plumage's release workflow
packages only the Home Assistant component as `plumage.zip`.

## Credits and license

Plumage is maintained by [booyasatoshi](https://github.com/booyasatoshi) and
retains the [GNU General Public License v3.0](LICENSE). Upstream authors retain
their copyrights and all bundled third-party licenses remain in effect.

- **[sysmoon14](https://github.com/sysmoon14)** created
  [Fledge](https://github.com/sysmoon14/fledge) and
  [Fledge Home Assistant](https://github.com/sysmoon14/fledge-homeassistant):
  the local card protocol, Home Assistant editor and controls on which Plumage
  builds. The integration was imported from commit
  `2fc3bbda351d78e743b9a9156d4b2adb55b9ef7d`.
- **Will, [will-tm](https://github.com/will-tm)**, wrote nearly all of
  [unfr0zen](https://github.com/unfr0zen/unfr0zen), including the USB access,
  recovery and NAND backup foundation, native-client patching, hardware reverse
  engineering and `nestlocal` local MQTT, Matter and Zigbee support.
  **[calin2k](https://github.com/calin2k)** also contributed to unfr0zen.
- **[Home Assistant](https://www.home-assistant.io/)** and its contributors
  provide the integration framework, registries, selectors, MQTT transport
  and frontend components used here.
- **[Bas Milius](https://github.com/basmilius/meteocons)** provides Meteocons
  weather illustrations under the MIT license; the retained notice is beside
  the [weather assets](custom_components/plumage/frontend/illustrations/METEOCONS-LICENSE.txt).
- **The DM Sans and Outfit project authors** provide the bundled fonts under
  the SIL Open Font License. Their notices remain in
  [frontend/fonts](custom_components/plumage/frontend/fonts).
  **[Pictogrammers](https://pictogrammers.com/library/mdi/)** and
  **[Google](https://github.com/google/material-design-icons)** provide the
  Material icon families used by the interface and inherited assets.

The retained firmware sources also credit NXP's U-Boot, BusyBox, Project CHIP's
rs-matter, OpenThread, Silicon Labs' Gecko SDK/EmberZNet, ozkl's doomgeneric,
id Software's DOOM, Quarkslab's security research, evan-hoddinott's diamond3
loader and ajb142's cuckoo loader. Those components keep their own licenses,
including GPL-2.0-family terms and the DOOM shareware terms where applicable.

Plumage's replacement logo and project artwork have their own sources and
provenance in this repository; the Fledge logo belongs to the upstream project.
Plumage and Thaw are independent projects and are not affiliated with Google
or Nest. Nest and Nest Learning Thermostat are trademarks of Google LLC.
