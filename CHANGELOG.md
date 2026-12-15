# Changelog

## 1.27.0

- Make current temperature the default primary reading on the thermostat card,
  with a large labeled setpoint and a configurable temperature emphasis.
- Enable time to temperature by default when the Nest supplies a valid estimate
  during heating or cooling and the footer has space.
- Save both display choices per Nest and preview them before saving; physical
  rendering requires Thaw 1.13.5 or later.

## 1.26.0

- Use the Nest's shared device artwork in Screens order, selected-card headings
  and the Add a card picker.
- Match weather entity and Weather Glance thumbnails to reported conditions,
  with a symbol fallback when artwork or a known condition is unavailable.

## 1.25.1

- Show reported wiring over a dimensional backplate illustration with clear
  connector labels and conventional terminal colors.
- Keep the selected Nest’s reported connections, accessible label list and
  detached/controller visibility behavior unchanged.

## 1.25.0

- Show a Nest-style wiring diagram using the selected Nest’s last reported
  terminal names under **HVAC wiring detected**.
- Hide the wiring section on detached, confirmed unwired or explicitly
  controller-only devices; retain unknown states when reports are missing.
- Remove the technical explanation below the reported hardware facts.

## 1.24.0

- Add a Privacy tab between Notifications and Device, with all existing privacy
  information expanded by default in a dedicated reading layout.
- Keep live report updates and user disclosure choices while reading, with
  separate expansion state when selecting another Nest.

## 1.23.1

- Keep the Light controls toggle inside its column and wrap its description.
- Wrap reported hardware values and evidence within their Device card.
- Place firmware actions below the installed Thaw version; link the Nest heading
  and Plumage label to their existing Home Assistant details.
- Hide empty Bluetooth temperature-sensor sections and remove the beacon
  shortcut from thermostat Device pages; shared Bluetooth management remains.
- Move reviewed thermostat removal to a red action beside the main tabs.
- Place the Glance editor on the left and its preview on the right, with the
  editor first on narrow screens.

## 1.23.0

- Remove a thermostat from its Device page with a review of the affected
  Plumage and MQTT devices and entities before confirmation.
- Clean up the selected Nest's discovery records and saved setup sessions,
  keeping it removed until explicitly added through USB setup again.
- Choose a Home Assistant room in the existing USB Wi-Fi step. New enrollment
  uses “Room name Nest” and assigns both devices to that area automatically.

## 1.22.2

- Identify the selected Nest automatically without a separate “Use this Nest”
  confirmation screen.
- Keep enrollment callbacks on Home Assistant's event loop so verified
  installations finish adding the Nest to Plumage.
- Select and deliver Porcelain automatically for newly enrolled Nests while
  retaining existing devices' appearance choices.

## 1.22.1

- Fix USB Wi-Fi detection on the read-only setup root by giving the native
  hardware identity reader its temporary lock directory in RAM.
- Retry temporary readiness failures and show the failed check before asking
  for network credentials.
- Open new browser permission choosers automatically when permitted, reuse
  existing grants, and show animated progress during background waits.

## 1.22.0

- Configure Wi-Fi in the shared USB wizard before returning the Nest to normal
  operation. Network credentials travel directly over temporary USB and are
  excluded from Home Assistant messages, receipts and logs.
- Offer an explicit choice to retain saved Wi-Fi settings without treating
  them as proof of a working connection.
- Retain verified enrollment checkpoints across Home Assistant restarts so
  waiting for network reports does not replay firmware installation.

## 1.21.3

- Open the first browser permission chooser directly from Start setup. Remove
  the extra Plumage connection dialog and reuse granted connections automatically.
- Show one inline permission action only when new browser access is required.
- Correct the live picture caption to match USB-connected hold-and-release
  instructions, with normal restart guidance limited to stopped attempts.

## 1.21.2

- Clarify USB download entry: keep USB connected, hold until dark and release
  without another press. Use the same sequence for installing and reflashing.
- Remove the preliminary normal restart from initial setup instructions.
- Confirm readiness from the USB connection; a dark screen alone is insufficient.

## 1.21.1

- Guide Wi-Fi connection inside USB setup after Thaw installation, with
  on-thermostat instructions and automatic connection/enrollment progress.
- Reuse an existing working connection without a manual confirmation step.
- Remove Wi-Fi configuration as an advance preparation requirement.

## 1.21.0

- Remove factory reset, storage selection and eject steps from USB setup.
- Focus the shared wizard on installing or reflashing the latest signed Thaw
  release, verifying it, and automatically joining the Nest to Plumage.
- Preserve saved Nest settings and existing Plumage entry IDs and options.

## 1.20.0

- Check GitHub for the latest stable Thaw firmware when a new USB setup session
  starts, then verify its Gen3 bundle signature and complete file inventory.
- Keep the selected version, bundle and daemon digest fixed for that session,
  including reconnects and retries. New sessions check again for newer releases.
- Serve verified firmware at its own content-addressed URL. Stop setup visibly
  if the latest release is missing, incompatible or cannot be authenticated.

## 1.19.0

- Restore the preparation guide's initial restart and USB connection order.
- After an optional Google USB reset, show restart progress and continue the
  authorized installation automatically when the same Nest disconnects and
  returns. Remove the manual Nest has restarted confirmation from this path.
- Allow native Wi-Fi setup after firmware installation when needed. Enrollment
  still waits for fresh matching boot, version and state reports.
- Record observed restart evidence separately from user confirmations without
  claiming verified data erasure. Preserve the previous confirmation contract.

## 1.18.2

- Serve the signed wizard and its modules at content-addressed URLs so an update
  cannot reuse cached files from the previous installer release.

## 1.18.1

- Show a preparation screen with numbered USB connection instructions and
  illustrated hold-and-release guidance before setup starts.
- Keep Prepare active until the user selects Start setup, then show the
  instructions and pictures again when the Nest needs to enter USB setup.
- Explain when the current browser cannot perform the optional USB reset and
  how to use a supported browser, while keeping installation available.

## 1.18.0

- Reset a Gen3 Nest using Google's supported USB reset file from the shared Thaw
  wizard. Verify the selected drive's model/serial and file readback before the
  required computer safe-eject and native Wi-Fi setup steps.
- Bind reset intent to the confirmed serial and installation attempt, and stop
  uncertain requests from being replayed. File transfer and user confirmations
  are recorded separately from independent erasure verification.
- Continue through the existing signed installation and fresh-report automatic
  enrollment, preserving existing Plumage entry IDs and settings.

## 1.17.0

- Set up a third-generation Nest over USB from Plumage using the shared,
  authenticated Thaw browser wizard. The cable connects to the browser computer.
- Offer an optional native factory-reset and Wi-Fi setup step before installation.
  Existing setup remains unless the user explicitly chooses and confirms reset.
- Provision the current MQTT connection and add the Nest to Plumage only after
  verified installation and a fresh matching boot/version report. Existing entries
  and settings are reused without duplication.
- Explain HTTPS requirements and show contextual connection prompts while reusing
  browser device permissions whenever available.

## 1.16.0

- Remove exclusive Device use choices and restore thermostat cards, heating setup,
  wake choices, room photographs and room-temperature feeds alongside HA cards.
  Previous saved choices cannot gate capabilities; explicit preferences remain.
- Show independently reported attachment, wire, equipment and power evidence with
  sources and unknown reasons, without inferring connected HVAC from the base.
- Restore MAC lookup through matching router device-registry connections.
- Move Unsaved changes, Revert and Save above every scrolling editor page while
  retaining the existing draft, picker and first-click save lifecycle.

## 1.15.0

- Add explicit Thermostat or Home Assistant controller use, with new devices
  unassigned and existing installations preserved until a deliberate choice.
- Hide implicit thermostat/heating UI and stop HA room-temperature feeds for
  controllers while retaining saved settings and native HVAC operation.
- Send a durable display-use request to compatible Thaw firmware and distinguish
  fresh matching acknowledgements from pending or historical reports.

## 1.14.0

- Assign approved beacons to Home Assistant people, with an optional greeting name
  and explicit proximity-greeting controls in the shared beacon view.
- Request brief local-time greetings on compatible Nests using their own fresh
  distance observations, with dwell, departure hysteresis and per-person cooldown.
- Show each Nest’s calibration/firmware readiness and keep receiver-specific
  calibration separate from the shared person assignment. Existing approvals,
  private identities, names, entity IDs and calibration records are preserved.

## 1.13.0

- Add explicit iPhone pairing in the shared Bluetooth beacons view, with a bounded
  capable-receiver window and fresh identity-match proof before creating a device.
- Recognize enrolled phones across resolvable address changes using Home Assistant
  libraries, with native presence timing, receiver/RSSI observations and calibration
  continuity on one stable Plumage device. No extra HA integration is needed.
- Keep identity keys private with sealed one-shot transport and private HA storage;
  restore receiver scanning automatically when enrollment ends. Existing beacon
  approvals, device/entity IDs, names and calibration settings are preserved.

## 1.12.0

- Put approved beacon devices and Plumage observation entities under one shared
  Bluetooth beacons entry, independent of any Nest or scanner entry.
- Migrate existing registry ownership in place, retaining device and entity IDs,
  user names, disabled settings, approvals and saved calibration references.
- Give the shared entry a dedicated beacon view with receiver health and controls,
  while native iBeacon Tracker continues to own its existing presence entities.

## 1.11.0

- Use the same Add to Home Assistant action for every nearby tag format, creating
  its HA device without a separate setup wizard or receiver-selection step.
- Add optional known-distance calibration using fresh receiver-specific RSSI
  samples and a standard log-distance estimate.
- Expose calibrated distance and calibration status on existing approved HA
  devices, preserve factory iBeacon estimates, and reject stale or mismatched
  address/profile data. Calibration is never recorded automatically.

## 1.10.1

- Keep approval buttons visible beside nearby tags without opening their details.
- Remove the redundant Add a beacon header button and guide; optional details,
  identification help and existing approval confirmations remain available.

## 1.10.0

- Populate the nearby-tag picker automatically from receivers already listening,
  with recognized tag formats shown first and unrelated traffic hidden.
- Combine matching observations across packets and receivers, retain advertised
  names and format evidence, and show compact current signal and last-seen rows.
- Help identify a nearby tag using deliberate signal comparisons, without
  inferring ownership or merging rotating addresses from signal similarity.
- Show rough iBeacon distance only when advertised calibration supports the
  existing model, and expose a tag ring action only from a supported HA control.

## 1.9.0

- Make beacon discovery and approval visible with Add a beacon, Nearby
  discoveries and a shared Approved beacons list, plus a direct settings link.
- Add last-seen, last-signal, receiver and recent-observation entities to existing
  approved beacon devices while preserving native Home Assistant tracking.
- Offer explicit address-specific monitoring for other discovered broadcasts,
  including Find My formats, with no claim of permanent AirTag identity.
- Expose qualified same-receiver signal-change activity separately from physical
  motion or precise distance, and label restored measurements as historical.

## 1.8.2

- Refresh native iBeacon unavailable callbacks for advertisement-only receivers
  using a feature-guarded, scoped compatibility adapter. Identity, presence
  signals and expiry timing remain owned by Home Assistant.

## 1.8.1

- Keep cached beacon observations historical during enrollment after receiver
  coverage, boot or integration-session changes. Recreated receivers cannot
  reuse a previous observation generation; fresh radio reports are required.

## 1.8.0

- Add explicit Google Wifi BLE receiver entries alongside Thaw Nests, sharing
  the same beacon discovery, approval catalogue and native Home Assistant
  Bluetooth/iBeacon path without thermostat controls or identities.
- Preserve signed native HCI RSSI separately from the Nest radio estimate;
  expose receiver source, area, last-seen and coverage metadata. Require live
  fresh health and online availability before forwarding advertisements.

## 1.7.2

- Register beacon receivers with stable opaque Plumage identifiers, independently
  of optional network MAC metadata, while preserving real beacon addresses.
- Report missing native-device ownership explicitly when registration cannot
  proceed.

## 1.7.1

- Restore Bluetooth beacon commands by checking the loaded thermostat runtime
  independently of Glance-only settings validation.

## 1.7.0

- Discover nearby Bluetooth broadcasts on supported, explicitly prepared Thaw
  receivers and approve supported iBeacons for Home Assistant's iBeacon Tracker.
- Reuse Home Assistant's remote-scanner API, advertisement decoder and core-pinned
  `ibeacon-ble` parser. Existing HA integrations own identities and presence/RSSI
  entities; Plumage does not implement another tracker or room estimator.
- Keep ambient discovery ephemeral, reject retained/reordered/stale batches,
  and require fresh connection-scoped command sessions. AirTag and unresolved
  rotating broadcasts remain untrackable candidates in this release.

## 1.6.0

- Put the selected screen editor between the order list and Nest preview.
- Group native Settings with device identity and the heating temperature source
  with heating and cooling controls.
- Expand vendor-name blocking into individual IPv4/IPv6 sink and conflict
  evidence, and explain privacy unknowns and configured service destinations.
- Accept optional local-endpoint, TCP-listener and kernel-filtering-readiness
  evidence from Thaw 1.8.0 without treating it as traffic or enforcement proof.
- Use one supplied appearance background across card and adjustment scenes;
  keep Studio Orbit temperature adjustment on the shared photo composition.
- Show Off on inactive light adjustment screens instead of a remembered dim value,
  and update stale control instructions stored inside appearance packs.

## 1.5.2

- Align fan, volume, switch and temperature hints with the same direct primary
  control flow: press to select, turn to adjust, press to finish, and long press
  for optional actions on Thaw 1.7.1.

## 1.5.1

- Keep room photos across the full screen and use a broad, lower fade into the
  appearance, replacing the large solid panel below the photo.
- Use white photo text with restrained dark outlines; keep Studio Orbit's
  thermostat composition aligned with the shared photo treatment.
- Clarify direct light and shade adjustment and where selected weather sources
  appear on the Nest.

## 1.5.0

- Keep the original control through mouse release and click completion, preventing
  a queued refresh from intercepting the first Save or navigation click.

- Deliver all seven appearance backgrounds as Plumage PNG content, restoring
  matching gradients on compatible physical screens without embedded artwork.
- Fade room photographs before the status and temperature controls and preserve
  a readable room heading with the shared contrast overlay.
- Supply condition artwork for Weather Glance, custom weather faces and temporary
  previews before publishing their screen references; bound each image to 240 KiB.
  Add matching condition PNGs beside Weather-now lines on capable firmware.
- Honor the selected Glance layout in Studio Orbit, including Weather and Up next.
- Show sanitized device privacy configuration and passive socket reports with
  explicit report age, retained/offline states and observation coverage.
- Sound one brief confirmation after an intentional configuration publication
  or acknowledged appearance activation on supported firmware; routine state
  refreshes remain quiet.
- Background composition, weather-line images, privacy reports and confirmation
  sounds require the matching capabilities supplied by Thaw 1.7.0. Weather-image
  delivery also works with Thaw 1.6.1. Plumage does not install thermostat firmware.

## 1.4.2

- Keep open dropdowns, entity pickers and the Add a card dialog stable during
  background updates, preserving scroll, focus and the first click.
- Preserve Weather and Glance drafts through refreshes, ignore transient empty
  selector events, and acknowledge saves only after successful submission.

## 1.4.1

- Rebuild Display as one aligned workspace with Wake behavior, Glance, Weather
  and Screen power panes. Group station readings and retain a stable Glance
  preview beside its editor, with a stacked layout on narrow screens.
- Rename Ring order to Screens order and simplify appearance controls to
  Screen appearance and Standard appearance.
- Separate completed firmware-update history from an update in progress;
  completed downloads no longer remain as a current 100% progress bar.
- Add a Device privacy disclosure with explicit Not reported and Not measured
  states, plus research and a plan for verified privacy reporting.

## 1.4.0

- Make the Plumage sidebar the main editor, with Cards, Display, Notifications
  and Device tabs; integration Configure links to the same device editor.
- Combine wake behavior, presence, Glance design and weather sources in Display,
  with a separate screen-power section. Put dimmer behavior with Cards.
- Distinguish a normal integration reload after saving from a failed setup,
  and report heating role separately from thermostat-card visibility.
- Replace generic light and lock artwork with clearer device illustrations and
  matching vector fallbacks.
- Document animated weather and dimmer feasibility and the renderer changes
  required beyond the current visual-pack API.

## 1.3.2 — 2026-12-09

- Show Thaw's actual download byte counts and download percentage when the
  package size is known, with separate verification, installation and restart
  stages. This telemetry is supplied by Thaw 1.4.1 or a compatible newer build.
- Distinguish the last actual progress from a live status heartbeat, and show
  cached reports, connection loss, reported failures and interrupted updates
  without treating a slow stage as proof of device failure.
- Preserve the existing firmware update entity and older-firmware fallback.
  Installing Plumage alone never starts a thermostat firmware update.

## 1.3.1 — 2026-12-09

- Start acknowledged package delivery immediately after saving a new selection,
  and replace an in-progress selection when a different package is chosen.
- Preserve existing options and native themes while waiting for the device to
  confirm the installed active package.

## 1.3.0 — 2026-12-09

- Own controller visual packs with shared browser/device scene definitions,
  palettes, layouts, typography, graphics and dynamic vector glyphs.
- Discover content without a firmware preset list and deliver explicitly selected
  packs over capability-gated, acknowledged local MQTT transactions.
- Show available, desired, installed and actual active pack/API status separately;
  preserve existing options, native themes and all existing image paths.
- Retain native input, security, thermostat safety and built-in fallback scenes.
  Controller renderer API 1 is supplied by the separate Thaw 1.4.0 firmware.
- Include six familiar visual packages and Studio Orbit with declarative
  climate/glance compositions, packaged fonts, an illustration and vector paths.
- Preserve the 1.2.1 room-photo transport budget and the matching Thaw 1.3.2
  telemetry/update-engine baseline used by the paired 1.4.0 firmware.
- Keep package selection explicit; an integration update alone does not select
  a pack or start a thermostat firmware update.

## 1.2.1 — 2026-12-09

- Bound prepared room-photo PNGs to 240 KiB so older thermostat MQTT clients
  can receive them without losing their connection.
- Preserve the 480-pixel photo layout and exact alpha fade; reduce RGB precision
  only when lossless encoding exceeds the transport budget.

## 1.2.0 — 2026-12-09

- Fill the upper thermostat screen with its assigned room photograph, fading
  smoothly into the selected theme behind the temperature controls.
- Show HVAC mode and current action separately, including emergency heat,
  alongside a fan indicator that rotates only when the fan reports running.
  Keep unreported fan status distinct from off.
- Supply the same room photo and status fields to Thaw 1.3.0 for the physical
  thermostat layout; the bundled editor includes the matching preview.

## 1.1.1 — 2026-12-09

- Use the linked Plumage cards device's explicitly assigned area for the Nest's
  own room photo when its thermostat device and climate entity have no area.
  Preserve existing thermostat and climate area precedence.
- Refresh room photos when the linked cards device's area assignment changes.

## 1.1.0 — 2026-12-09

- Restructure the active tree as a Home Assistant integration repository; remove
  firmware crates, platform code, recovery tools and the inherited website.
- Add a browsable asset library, complete catalogue metadata and six-theme
  documentation while retaining runtime assets inside the component.
- Export the exact 4,298-glyph thermostat symbol subset, including SVG paths
  and view boxes, and package an optional standalone artwork archive.
- Publish per-file component hashes alongside download checksums so installed
  files can be matched to the release archive.
- Document the browser editor, dashboard card, physical renderer and MQTT image
  delivery boundaries, with a detailed feature comparison in the README.
- Use Plumage runtime identifiers and structural saved-data migration; require
  an explicit source domain for migration from an earlier companion.
- Update references to the separate firmware project and retain original
  credits in the README and required asset notices.
- This release changes the integration repository and package only; it includes
  no thermostat firmware deployment.

## 1.0.1 — 2026-12-09

- Accept thermostat capability reports containing theme metadata alongside
  feature flags, restoring accurate feature visibility and paired Bluetooth
  sensor reporting. This changes the integration only.

## 1.0.0 — 2026-12-09

The first independent Plumage release replaces the inherited integration version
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

### Included from the initial Plumage import

- Porcelain and Aurora previews, Cobalt, Juniper and Ember themes, shared
  dimensional artwork, state-aware images and assigned-area room photographs.
- Added status-card coverage, explicit supported media power and lock actions,
  and feature-aware MQTT integration with Thaw.
- Preserved established light color controls, notifications, camera snapshots,
  glance faces, timers and schedules from the original companion.
- Configuration migration preserving configuration and registry identifiers.

### Compatibility

- Requires Home Assistant 2026.3 or later and a compatible MQTT thermostat.
- Firmware capabilities still determine the physical display features available.
- Missing network or paired-sensor telemetry is shown as unreported; it is not
  evidence that a device has no address or no paired sensors.
- This release updates Home Assistant only. It includes no firmware deployment.
