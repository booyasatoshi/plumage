# Plumage change history

This document records changes made by Plumage and identifies their scope.
The README carries named upstream credits and the detailed comparison with
original functionality. Existing notifications, schedule editing, glance faces,
Focus timers, ring limits, camera snapshots and many core card controls were
inherited and are not new inventions of this project.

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
