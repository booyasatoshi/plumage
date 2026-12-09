# Changelog

## 1.0.1 — 2026-12-09

- Accept thermostat capability reports containing theme metadata alongside
  feature flags, restoring accurate feature visibility and paired Bluetooth
  sensor reporting. This changes the integration only.

## 1.0.0 — 2026-12-09

The first independent Plumage release replaces the inherited Fledge version
number. The Home Assistant integration and its bundled frontend are one package.

### Added

- An original Plumage logo matching the project's dimensional artwork.
- Live weather station source selectors for temperature, humidity, feels-like
  temperature, dew point, pressure, wind speed, gusts, direction, UV, solar
  irradiance, rain rate, rainfall total and cloud cover.
- Network and paired Nest temperature sensor details in the thermostat editor,
  using information reported to Home Assistant.
- A Plumage-only release archive and release workflow.

### Changed

- Integration entries use thermostat names rather than serial-number headings.
- Temperature selection also accepts sensors identified by temperature units,
  including weather station sensors without a temperature device class.
- The integration manifest supplies the version for the integration, sidebar
  and schedule card. Thermostat firmware is separately labeled as Thaw.
- A Plumage update no longer triggers an automatic thermostat update check.
- The README explains the fork, upstream credits, improvements and remaining
  work, replacing the inherited firmware product introduction.

### Included from the initial Plumage fork

- Porcelain and Aurora previews, Cobalt, Juniper and Ember themes, shared
  dimensional artwork, state-aware images and assigned-area room photographs.
- Expanded status cards, media power, lock and light color controls, notifications,
  camera snapshots and feature-aware MQTT integration with Thaw.
- Fledge-to-Plumage migration preserving configuration and registry identifiers.

### Compatibility

- Requires Home Assistant 2026.3 or later and a compatible MQTT thermostat.
- Firmware capabilities still determine the physical display features available.
- Missing network or paired-sensor telemetry is shown as unreported; it is not
  evidence that a device has no address or no paired sensors.
- This release updates Home Assistant only. It includes no firmware deployment.
