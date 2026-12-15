# Configure Plumage

Plumage includes the Home Assistant integration, sidebar editor, schedule
dashboard card, previews, fonts and runtime artwork in one package. The
[architecture guide](ARCHITECTURE.md) explains how it communicates with Thaw;
the [asset index](../assets/README.md) shows the delivered visual resources.

## Installation

Use Home Assistant 2026.3 or later, its MQTT integration and a compatible Thaw
installation with panel support. Home Assistant and the thermostat must use
the same MQTT broker. The released controller guide targets second- and
third-generation Nest Learning Thermostats; support for another model in the
thermostat foundation alone does not establish support for its card extension.

1. Add `booyasatoshi/plumage` as an Integration custom repository in HACS and
   install Plumage, or copy `custom_components/plumage` into your Home Assistant
   configuration directory.
2. For manual archive installation, extract `plumage.zip` into
   `custom_components/plumage`; its entries are component files, not another
   nested `custom_components` tree.
3. Restart Home Assistant and accept the MQTT-discovered thermostat or choose
   **Settings → Devices & services → Add integration → Plumage**.
4. Open Plumage in the sidebar to configure it.

The sidebar and schedule-card module are registered by the integration. They
are not separate repositories or separately versioned frontend installations.
The optional USB setup below launches Thaw's existing browser installer.
For migration from an older companion, follow the explicit source-domain
instructions in [the README](../README.md) while Home Assistant is stopped.

## USB setup

For a third-generation Nest Learning Thermostat, choose **Set up a Nest** in the
Plumage header, or select **Set up a Nest over USB** under Add integration. Use
a desktop browser that supports WebHID, WebUSB and Web Serial. Home Assistant
must be opened over HTTPS with a certificate trusted by that browser. A private
CA is suitable when its root is installed and trusted. Plain HTTP on a LAN IP
does not have localhost's browser exception.

Connect the Nest to the computer running the browser. Home Assistant serves the
verified Thaw wizard; it does not need the USB cable attached to its server.
Plumage checks the signed web package and its file inventory before serving it.
The page and its modules use content-addressed URLs tied to that package, so a
browser cannot mix an updated wizard with cached files from a previous release.
The browser runs the same Thaw transport and installation code used by the
standalone wizard. Start setup opens the first browser-owned device chooser directly if needed.
The wizard detects mode changes and reuses existing grants automatically; a new
permission uses one inline Allow action without an additional Plumage dialog.
The browser's own device selection still needs user interaction.

For every new setup session, Plumage queries the public Thaw releases on GitHub,
selects the highest stable firmware version, and requires its Gen3 setup bundle.
Drafts, prereleases and browser-installer releases are excluded. It verifies the
bundle's Ed25519 signature with the configured Thaw release key and checks the
complete file inventory before making it available to the wizard. The release
must use the supported Gen3 bundle format; missing or incompatible assets and
lookup or authentication failures stop setup without an older-version fallback.

The selected version, bundle URL and daemon digest are fixed for the session.
Reopening that session or retrying its USB connection keeps the same firmware;
starting a new session checks for newer releases. Firmware has a separate
content-addressed cache, so another session cannot replace its bytes. The shared
signed wizard and setup template remain separate from the selected firmware.

The wizard opens on **Prepare**, with numbered instructions and pictures:

1. Connect the Nest display with a USB data cable to the computer running this
   browser, rather than the Home Assistant server. Keep the cable connected.
2. Hold the display centre inward for about 10 seconds until it goes dark, then
   release. Do not press again; keep USB connected.
3. Select **Start setup**. If access is needed, this click opens the browser
   device chooser directly. Choose the USB download device and allow access.

The hold-and-release pictures remain visible beside these steps.
The screen can stay dark in download mode. The wizard requires the actual USB
connection before advancing; darkness alone does not establish readiness. The
sequence applies to both first installation and reinstalling Thaw. Browser
connection permissions remain under the user's control. A normal restart guide
is reserved for recovering a stopped attempt that requires application mode.
The connected Nest's serial is identified and bound automatically, then checked
again before installation; there is no separate “Use this Nest” question.

The wizard reuses granted connections and opens a new browser chooser whenever
transient user activation remains available. A new permission may require one
page click; the browser consumes activation when displaying its chooser.
Initialization, background operations and reconnect waits show animated progress.

Before installation, the **Wi-Fi** step accepts a network name and password and
saves a native network profile over the still-open temporary USB connection.
Choose the Nest's **Room** from your Home Assistant Areas in that same step.
“Dining Room” names it “Dining Room Nest” and assigns its MQTT and Plumage
devices to that area. Entities inherit their device's room. The current room
is preselected when reinstalling a Nest; later user edits are retained after
the initial assignment. If no areas exist, create one under Home Assistant's
Settings → Areas, labels & zones before continuing.
Readiness checks finish before the credential fields appear. The native Wi-Fi
identity reader gets its lock directory in RAM while the native root remains
read-only. Temporary readiness failures retry with a specific safe reason;
they do not indicate that the network name or password was rejected. Spaces
in network names and passwords are preserved.
Choose a network reachable by the Nest that can reach Home Assistant's MQTT
broker. WPA/WPA2 Personal and open networks are supported; enterprise login is
outside this flow. **Keep saved Wi-Fi settings** performs no network change and
does not claim those settings provide a working connection. The native Network
menu remains available afterward.

Network credentials stay inside the browser and temporary USB transport. They
are not included in Home Assistant setup messages, persistent checkpoints,
installation receipts or logs. No local-folder picker is required.

Connection progress stays visible while Home Assistant waits for fresh reports.
A working existing connection proceeds automatically; no manual confirmation
button is required. Receiving device reports changes the status to finishing
enrollment. Missing reports do not establish that Wi-Fi itself is disconnected.

The administrator's setup session supplies the existing MQTT integration's
connection settings over the authenticated Home Assistant connection. These
settings are sent to the selected Nest in its RAM setup environment and are not
put in download links, public installer packages or the installation log.

Completion requires installed-file readback, the expected Nest's return, and a
new nonretained device report matching the installation's kernel boot identity
and Thaw version. Plumage then creates the corresponding entry automatically,
or reuses its existing serial-based entry. If the report is missing, setup waits
for the Nest's network connection rather than repeating the USB installation.
Verified enrollment checkpoints can resume after a Home Assistant restart;
restoration authenticates the cached signed release and requires new reports.
Newly enrolled Nests select Porcelain automatically. Plumage delivers and
activates that appearance through its existing verified pack transfer after
enrollment. Reinstalling an existing Nest keeps its current appearance choice.
Choose **Open Nest** after enrollment to configure its cards and appearance.

### Remove a thermostat

Select the Nest and choose the red **Remove thermostat** action at the right
of the main tab row. Review its
name, serial and the devices and entities to be removed, then confirm. Only
that thermostat's Plumage entry and associated MQTT and Plumage registry
records are removed. Its retained discovery and pending USB setup are cleared;
rediscovery is suppressed until you explicitly add it again through USB setup.
Other Nests, shared Bluetooth devices, the MQTT broker integration and user
automations are retained. Historical recorder data is not purged.

Removal does not uninstall Thaw or reset the Nest's saved Wi-Fi settings.
Re-adding it through USB setup creates a new Plumage configuration.

## Cards

Select entities on the Cards tab and place them in ring order. A card can have
a shorter display name without renaming the Home Assistant entity. The
thermostat's own card has a configurable place among the selected cards.

Screens order, selected-card headings and the Add a card picker use the same
catalogue artwork selected for the Nest. Weather entity and Weather Glance
thumbnails follow the provider's reported condition. Entities without matching
artwork and weather with no known condition keep a symbol fallback. These
thumbnails require only the Plumage integration update.

Supported control categories include lights, switches, fans, climate, media,
covers, locks, scenes/scripts/buttons, selectors and alarms. Available controls
follow the entity's capabilities. Read-only cards cover measurements, binary
states, weather and the additional status domains listed in the README.
They cannot send control actions simply because they are displayed.

The sidebar previews the chosen cards and their current state. The browser
preview and physical renderer use corresponding models in different code;
a visual preview is not a hardware behavior check.

### Thermostat temperature display

Select the Nest's own card under **Cards** to find **Temperature emphasis**.
**Current temperature** is the default; **Set temperature** gives the target
priority instead. Both numbers remain large and explicitly labeled. Turning the
ring still adjusts the target, and its adjustment view keeps that target primary.
Off and Eco show the current reading with the operating mode rather than an
ordinary target. Missing readings remain unknown, never zero.

**Time to temperature** is enabled by default. It appears only while heating or
cooling, when the Nest reports a future estimate and the footer has space after
room labels, schedule and hot-water information. Plumage does not invent an
estimate from temperature differences. Both choices are saved per Nest with the
normal Save/Revert controls. Existing options keep their values when an older
editor saves without these fields; absent choices use the new defaults.

The physical screen needs **Thaw 1.13.5 or later (card protocol 24)**. Older
firmware keeps its existing display; the preview shows the selected layout and
explains that the physical screen needs the firmware update. Home Assistant
climate cards and the separate Home Assistant heating-status screen retain
their existing behavior. Appearance packs, sensor selection and HVAC control
are independent of these display choices.

### Home Assistant cards, hardware and native heating

Home Assistant cards and temperature control work together. A Nest on a coffee
table can keep its own thermostat card and control other climate entities at the
same time. Screens order, explicit show/hide, wake behavior, room photographs,
limits and the optional heating temperature source retain their saved meanings.
There is no mutually exclusive Device use selector. Saved 1.15.0 choices are
inert compatibility data and disappear on a subsequent settings save; they cannot
hide cards, suppress heating setup or stop room-temperature publications.

Device shows hardware facts automatically when supplied by Thaw: physical base
attachment, fresh wire-detection evidence, reported equipment type, measured base
input voltage and the USB VBUS input signal. Their source and unknown reasons
remain visible. Configured equipment type does not prove actual wiring, attachment
does not prove electrical power, and USB VBUS is not a literal cable-plug report.
Unknown values remain unknown rather than becoming false or zero.

Thaw handles ordinary standalone attachment warnings automatically, including
startup and offline use, while retaining genuine native safety, security and
explicit settings. No hardware fact hides capabilities or user cards. Plumage
does not modify native heating, equipment or heat-control configuration as part
of this correction. Existing native feature capabilities continue to determine
which explicit native settings are supported.

The unsaved-changes notice, Revert and Save stay above the scrolling editor on
every page. Updating the notice does not replace a focused field or picker.
Device MAC lookup uses thermostat telemetry, the thermostat's device registry,
or a matching router tracker's linked device registry; no address is hardcoded.

The schedule dashboard card ships in the same integration. It edits schedules
reported by the thermostat's supported entities; it does not provide another
independent firmware or schedule engine.

## Themes, icons and room photographs

Screen appearance offers Classic Nest, Porcelain, Aurora, Cobalt, Juniper,
Ember and Studio Orbit as external controller packs. Each includes its own
palette, scene data, fonts, vector fallbacks and material-background PNG.
Selection waits for the Nest to acknowledge the active content hash. Older
firmware can expose separate native choices; only reported choices are offered.

Thaw 1.7.0 advertises `native_background_image` so its generic composition can
use the pack's reserved `images["native-background"]` resource. This restores
the same material behind thermostat and Glance screens without adding named
appearances or compiled PNGs to firmware. A compatible pack update preserves
the selected ID and reconciles its new content hash.

All themes share the same dimensional artwork files. The semantic resolver uses
entity/device metadata and live state to choose an image. The integration sends
only referenced catalogue PNGs over retained MQTT; it does not upload an entire
theme or image pack when a theme is selected. Home Assistant and Thaw render
Material icon names through their respective icon systems.

Thermostat and climate cards can use the photograph of their explicitly assigned
Home Assistant area. A climate card's entity area takes priority over its device
area. The Nest's own card checks its thermostat device's area, then its climate
entity's area. If neither supplies an area, it uses the explicitly assigned
area of its linked Plumage cards device. An assigned area without a usable
photo keeps normal artwork; it does not select a different room's photo.
The photograph fills the 480 by 480 screen. It stays opaque through row 300,
then blends gradually into the selected appearance through the bottom edge at
row 480, without a solid lower panel. White text with thin dark outlines keeps
status and temperatures legible over the photo on compatible firmware. A
smooth top contrast overlay protects the room heading. The browser and Thaw composite this
image over their selected theme and clip it to the circular screen. The RGBA
PNG is bounded to 240 KiB for older MQTT clients; if necessary, only RGB
precision is reduced, preserving the full alpha channel and pixel dimensions.
An image that cannot fit this budget falls back to normal artwork. Changing
these area assignments or removing/replacing a photo updates the card.
No area is guessed or reassigned; user photographs remain outside the
repository catalogue.

The climate status row distinguishes the selected HVAC mode from its current
action, including emergency heat when reported. Fan status uses an actual
running report: its icon rotates when running, stays still when off, and shows
an unknown status when no report is available. An automatic fan setting does
not establish that the fan is running. Cards without a usable photo retain
their theme's usual artwork and layout with the same status row. Plumage 1.2.0
introduced the preview and photograph/status fields with Thaw 1.3.0. The
updated shared background and header treatment require the capabilities
supplied by Thaw 1.7.0; the prepared photo remains a bounded external image.

## One editor for each Nest

Open **Plumage** in the Home Assistant sidebar and select a Nest. The
integration's **Configure** dialog links to the same editor instead of offering
a second set of screen settings.

| Tab | Purpose |
| --- | --- |
| Cards | Choose and arrange controls; configure card interaction and dimmer behavior |
| Display | Choose wake and presence views, design the Glance, select weather sources and set screen power |
| Notifications | Compose and preview an alert |
| Privacy | Read privacy configuration, evidence and connection reports |
| Device | Inspect heating status, identity and firmware; access native settings and advanced Home Assistant entities |

The physical MQTT device contains Home Assistant entities used by automations,
heating controls and diagnostics. Its settings describe the underlying device;
they are not a second card editor. Select the Nest heading at the top of Device details when those
advanced controls are needed; it links to that Nest's MQTT device when available.
The Plumage label beside its version opens integration status. Existing entity IDs, areas and automation
references remain unchanged.

Background updates preserve open selectors and Add a card list position.
Weather and Glance changes remain drafts until Save succeeds; failed saves
keep the draft available to retry.

With Thaw 1.7.1, ordinary light, shade, fan, volume and temperature controls
use one press to select, ring turns to adjust, and another press to finish.
Long press opens optional actions. Approaching the screen does not itself
change a control; security confirmations and PIN protection remain in place.

The desktop Cards workspace follows screen order → selected screen settings →
Nest preview. On narrower displays the editor stacks while keeping the selected
settings beside the preview where space permits. Device groups Settings on the
Nest inside identity and heating temperature source inside Heating and cooling.

## Wake, presence and glance

These settings share the **Display** tab with weather sources. Its section
selector opens one aligned pane at a time: Wake behavior, Glance, Weather or
Screen power. The Glance pane places its editor on the left and preview on the
right; narrow screens stack the editor before the preview. The Weather
pane groups station readings by measurement. The wake
view is the interactive starting screen. Presence settings decide what appears
at a distance and close up. The Glance is a readable information layout whose
content is chosen below those wake settings; it is shown only when selected
for a presence or wake view. Screen-power controls have their own section.

Wake settings choose the card chooser, automatic selection, the thermostat or
a particular configured card. Far and near presence choices control which
supported view appears without a touch. Screen idle time and keep-on behavior
are separate choices. Their physical effectiveness still depends on the
thermostat's sensors, native settings and firmware.

The glance supports the inherited clock, temperature, weather, analog, number,
up-next and battery layouts, configurable lines, night behavior and face cards.
All seven appearances, including Studio Orbit, honor that selected layout.
Its entity lines can show live station values or other selected measurements.
A preview or temporary on-device trial does not change the firmware's sensor
initialization or make unavailable measurements usable.

Thaw's local 12/24-hour preference is firmware-persistent and can override
incoming controller clock preferences. The firmware's power/charging feedback
and native brightness setting are also separate from this editor.

## Live weather stations

Display → Weather chooses data sources. It does not add a weather dashboard,
screens or measurement rows to the Nest.

The **Conditions and forecast provider** is a Home Assistant weather entity.
It supplies the current condition (sunny, cloudy, rain or snow) and future
forecasts. The optional sensor mappings below replace matching current readings;
they do not replace the provider's hourly/daily forecasts.

### Where the information appears

- Add the selected weather provider as a screen in **Cards**, choose the
  **Weather** layout in **Display → Glance**, or add a **Weather now** Glance
  line to show current conditions and outside temperature.
- Glance **forecast** and **rain-arrival** lines use the provider's forecasts.
  Selecting a rain-rate or rainfall-total sensor does not change those forecasts.
- To display humidity, wind, feels-like temperature, dew point, pressure, UV,
  solar irradiance, rainfall or cloud cover, add the individual sensor as a
  screen in **Cards**, or choose that sensor for a Glance entity line. Its
  live value and unit appear there independently of the source mapping.

The current Weather layout in Aurora, Porcelain and the other custom
appearances shows the condition illustration and outside temperature. It does
not expand to show every configured station reading. The weather-entity card
also supplies humidity and wind text lines, which the Classic Nest layout can
show; custom Weather layouts currently omit those extra text slots.

### What each source changes

| Selected source | Current use |
| --- | --- |
| Outside temperature | Replaces the current temperature on the selected provider's weather screen, Weather Glance and Weather now line; also feeds native outdoor temperature |
| Outside humidity | Feeds native outdoor humidity and the weather card's optional humidity line; use a sensor screen or Glance entity line for a visible humidity reading in custom appearances |
| Wind speed | Supplies the weather card's optional wind line; use a sensor screen or Glance entity line in custom appearances |
| Feels like, dew point, pressure, wind gust, wind direction, UV, solar irradiance, rain rate, rainfall total and cloud cover | Saved as current observation data; current weather layouts do not render these fields automatically. Add the sensor itself to display its reading |

Plumage carries all selected observation fields in its weather payload, but the
current Thaw native-weather parser consumes conditions, forecasts and the
separate outdoor temperature/humidity feeds. It does not consume the additional
observation object. Populating these mappings therefore does not establish that
all their measurements are displayed or used by native thermostat screens.

| Reading | Saved mapping key |
| --- | --- |
| Outside temperature | `temperature` |
| Outside humidity | `humidity` |
| Feels like | `apparent_temperature` |
| Dew point | `dew_point` |
| Pressure | `pressure` |
| Wind speed | `wind_speed` |
| Wind gust speed | `wind_gust_speed` |
| Wind direction | `wind_bearing` |
| UV index | `uv_index` |
| Solar irradiance | `solar_irradiance` |
| Rain rate | `rain_rate` |
| Rainfall total | `rain_total` |
| Cloud cover | `cloud_coverage` |

These optional entity IDs are stored under `weather_sensors`. Sensor selection
is deliberately permissive: Ambient Weather, template and other station entities
remain available even if their integration omits a device class. Pick the
measurement appropriate to each field. A sensor must report a usable finite
number to override the provider's value. Unknown/unavailable values preserve
an available provider reading.

Temperature, feels-like and dew-point readings are converted from their reported
units into the provider/Home Assistant display temperature unit, then into
Celsius for the thermostat's native weather payload. Other current observations
retain their reported units. Choosing a rainfall sensor determines whether the
total represents a year, day or another interval; Plumage does not change that
sensor's accumulation period.

A station reading alone does not establish sunny/cloudy conditions. Without a
provider, those conditions remain unknown. Current temperature/humidity can
still feed their supported native inputs; show other station values through
the individual sensor screens or Glance entity lines described above.

### Weather artwork

Large Weather Glance views, Weather faces among the cards and temporary Glance
trials use the current provider condition to reference the same catalogue PNG
as the browser. The integration sends referenced pixels before publishing the
screen and resends them after broker reconnection. Every catalogue image fits
within 240 KiB; no full weather library or synthetic condition is sent.
Thaw 1.6.1 already accepts these external references and preserves its eligible
native cloud-drift and rain/snow effects over supplied artwork.

Thaw 1.7.0 advertises `glance_line_artwork` and accepts an optional `artwork`
slug on each Glance line. Weather-now lines then use the same external PNG in
a 44-pixel image within the existing 56-pixel icon slot. Older firmware keeps
its vector icon fallback. The separate Nest-native weather screen still uses
its own resource selection; this feature does not replace that path or add
unsupported station measurements to it.

### Outside versus room thermometer

The outside thermometer affects displayed weather. The room thermometer is an
optional regulation input and requires a supported, enabled virtual external
temperature capability. Existing outside-thermometer options remain compatible
with the current-weather mapping.

Temperature selectors include sensors with an appropriate temperature unit as
well as those carrying the temperature device class. Choosing a sensor does not
turn on a disabled native external-temperature option. The editor explains the
reported state and fallback behavior.

Physical Nest sensors paired directly to the thermostat are different from the
virtual Home Assistant thermometer. On builds advertising paired-sensor support,
the companion uses the appropriate external-input entity rather than inferring
virtual-input support from a physical temperature-source selector.

## Thermostat details

Integration headings follow the thermostat's friendly name and update when
that registered device name changes. Serial numbers remain in the details.

The Device tab shows:

- **Serial**, followed by the reported **IP address** and **MAC address**.
- **Thaw firmware** installed on the thermostat and original **Nest software**.
- The reported **Card protocol**, with the **Plumage** integration/package version.
- The reported physical **Bluetooth temperature sensors**, their identifiers and
  whether each is selected or paired.

Network details use available thermostat metadata, registry connections/entities
and matching network-tracker evidence. Pairings use the actual reported roster;
the built-in sensor and virtual external thermometer are excluded from the
physical Bluetooth list. The section is hidden when the selected Nest has no
reported paired sensors. It does not guess sensor membership from room names or
nearby Bluetooth devices. Reported hardware labels, values and source/reason
evidence wrap inside their card. Firmware actions appear directly below the
installed Thaw version and retain their existing progress and details views.

### HVAC wiring detected

A dimensional backplate illustration shows colored wires for the selected
Nest’s last reported connector names. One diagram template updates with the selection; separate image files
are not required. `OB` displays as **O/B** and `Aux` as **W2/Aux**, using
[Google’s connector labels](https://support.google.com/googlehome/answer/9259117?hl=en).
Wire overlays use conventional terminal colors: yellow for Y1, dark yellow for
Y2, green for G, orange for O/B, red for Rc/Rh, white for W1, brown for W2/Aux,
blue for C and purple for the accessory terminal. The caption identifies these
as conventional colors. Terminal labels determine the connections; physical
insulation colors can differ, as [Google’s wire identification guide](https://support.google.com/googlehome/answer/9452748)
explains. The report does not measure insulation colors, terminal voltage or
whether equipment is operating.

Only explicit native terminal names populate the diagram. Raw diagnostic masks
are not decoded into guessed connections. The terminal-name report has no
independent sample age; the diagram therefore says **Last reported connections**.
Unrecognized connector layouts retain their reported names as text, and missing
names show a short unavailable message without inventing an empty diagram.

The wiring section is hidden when the Nest is detached, reports no wires, or
explicitly has thermostat controls disabled. Hiding the thermostat card does not
hide detected wiring. Unknown attachment or wiring reports retain a **Not
reported** row. This does not change thermostat operation or stored settings.

Google calls the native setup view
[Equipment detected](https://support.google.com/googlehome/answer/9266423?hl=en).
The current Thaw integration does not export that native screen as an image.
Plumage renders the reported terminal names without waking or navigating the
physical display.

## Bluetooth beacons

Approved tags are managed from one shared **Bluetooth beacons** integration entry.
Open its settings link or choose **Bluetooth beacons** in the Plumage selector.
Receivers supply sightings;
no receiver owns the approved tags or their Plumage observation entities.
Existing approvals migrate automatically without re-adding tags. Device IDs,
entity IDs, user names, disabled flags and saved calibrations remain unchanged.
Core iBeacon Tracker keeps its native device and presence ownership.


This feature requires the schema-1 `ble_beacons` capability and a Thaw receiver
explicitly prepared at firmware startup. It defaults to disabled. Native paired
temperature sensors and Matter commissioning can make the receiver unavailable
or paused; the shared receiver view reports that condition separately from an absent tag.
The Bluetooth adapter and tracker APIs are verified against Home Assistant
2026.12.1. The existing thermostat and card options are preserved.

1. Open **Bluetooth beacons**. **Nearby tags** fills automatically while
   prepared receivers listen. If reception is disabled, use **Scan for 60 seconds** for a temporary
   discovery window; no approval occurs merely by opening the picker.
2. Bring your owned tag nearby. Review its received identity and receiver
   measurements in its row. Open the row's details if you need more information;
   details are optional. A company identifier or familiar vendor name alone does
   not identify your product.
3. Select **Add to Home Assistant** directly on that nearby row. Both received
   formats create a normal HA device:
   - A recognized standard iBeacon approves its UUID/major/minor tuple, enables
     ongoing reception on the selected receiver, and uses the existing iBeacon
     Tracker setup and nameless-UUID options flow. HA creates its own
     device/entities from accepted broadcasts; the editor links to the device
     after it exists in the registry.
   - A Find My or other non-iBeacon broadcast asks you to confirm its
     address-rotation limitation, then creates a device with observation sensors
     for the selected real address. Its identity remains address-scoped and it
     has no home/away tracker.
4. Rename the created device in HA if desired. Enable ongoing reception on other
   supported receivers to collect matching observations. **Stop forwarding**
   removes a standard iBeacon approval; HA retains its own history and expiry
   policy. **Stop monitoring** removes an address monitor's approval separately.

The **Approved beacons** list remains visible even when no recent packet has
arrived. Nearby candidates are temporary observations, not devices already added
to HA. There is no separate Add a beacon guide to complete before approving a row.

### Choosing the right broadcast

The picker presents candidates instead of individual packets. For address-scoped
broadcasts, repeated packets from the same advertiser address and reported
address type, heard by one or several receivers, belong to one candidate.
Changing payloads update that candidate's recognized formats. Different addresses are not
merged merely because their company identifier, name or signal looks similar.

The default view separates recognized iBeacons and Find My tracker-class
candidates from general background broadcasts, available under
**Advanced: other Bluetooth broadcasts**. An Apple company identifier
alone also occurs in ordinary phone, computer and accessory traffic. Even a
recognized Find My format is not proof of an owned AirTag. The candidate's
format label and identity remain distinct from the friendly name you choose.
Find My broadcasts generally do not contain the name assigned in the owner's
Find My app. You can give the created device a useful local name in HA.

Open **Help identify my tag**, select **Record baseline**, move your tag closer
to or farther from a receiver, then select **Compare recent signals**. Comparisons
need new samples on the same receiver and observation window. That can help choose a candidate;
it does not authenticate the tag or connect a new rotating address to an old
one. A baseline can also be recorded before the tag is broadcasting. New
addresses first heard afterward appear separately as **New signals since
baseline**, without being associated with a previous address or your tag.
Technical identifiers and other broadcasts remain available for review
without dominating the normal selection list.

Compact rows show the strongest current receiver and its RSSI for selection.
Expanded telemetry's **Last receiver** and **Latest signal** follow the newest
sample instead. Those can differ: neither value is a measured room location.

Distance can use a known-distance reference you explicitly record for that
broadcast and receiver, including Find My broadcasts. An iBeacon can also use
the measured reference-power value it advertises through the existing parser's
model. Both are rough signal-based estimates under favorable radio conditions;
neither is measured ranging. Without a usable reference, the UI shows
**Distance unavailable**. Receiver comparisons do not calculate a tag's room or
location.

### Record a known-distance calibration

1. Add the desired nearby broadcast with **Add to Home Assistant**, then expand
   its row in **Approved beacons**.
2. Choose the receiver to calibrate, if more than one is available. Place the
   tag at a measured distance from that receiver and enter **Known distance** in
   metres, from 0.1 to 30 metres. The default is one metre. Keep the tag still
   while collecting readings.
3. Select **Record calibration**. This deliberate action collects fresh RSSI
   samples for 12 seconds for that exact address and receiver. Wait for the
   sample-quality result before moving the tag; simply opening the row records nothing.
4. After a reference is saved, fresh matching readings can show a rough distance
   estimate for that receiver. Record another reference if the radio conditions,
   tag orientation or transmitted power have changed substantially.

Recording needs at least five new observation timestamps spanning four seconds.
It saves the median RSSI only if the median absolute deviation is at most 6 dB.
A receiver-session, coverage or RSSI-profile change cancels the capture. A noisy,
sparse or interrupted collection does not silently become a saved calibration.
The model assumes a path-loss exponent of 2; one distance anchors its scale and
does not measure the environmental exponent. Walls, bodies, antenna orientation
and reflections can make the apparent distance change while the tag stays still.
Results outside the model's 0.05–100 metre range are unavailable.

Saved references survive integration restarts but apply only to the same
advertiser address, reported address type, receiver and RSSI profile. Native HCI
RSSI and the Nest's DA14580 estimate are separate profiles. A stored reference
does not make a historical sighting live, identify a physical AirTag or follow
it after its address rotates. New fresh matching observations are still needed.
You can remove a saved reference explicitly. Removing the beacon's approval
also removes its calibration; references have no automatic expiry. Plumage saves
at most 64 references, with summary statistics and scope rather than raw samples.
Its **Calibrated distance** sensor is separate from HA's native iBeacon distance
sensor; existing entity names, IDs and presence timing are preserved.
When several calibrated receivers have fresh readings, that sensor uses the
most recent valid calibrated observation and identifies its receiver. It does
not select the strongest receiver or claim the nearest physical location.

### Making a supported tag ring

**Make tag ring** is available only when Plumage can match the selected broadcast
to a real, enabled and available HA device Ring button supported by its existing
integration. Pressing it deliberately calls that HA button. A receiving Nest's
confirmation sound is not substituted for the tag's sound.

The supported example is HA's [Tile BLE integration](https://www.home-assistant.io/integrations/tile_ble/).
Tile BLE owns its setup, device key and ring operation; ringing needs an active
Bluetooth adapter or proxy within range. Plumage neither signs in to a Tile
account nor reads its credentials. Nest and Gale advertisement-only receivers
cannot make that active connection themselves. An iBeacon approval or a manual
Find My address monitor does not by itself create ring capability. Without a
supported matching HA action, ringing stays unavailable; no custom AirTag GATT
command or owner-key workaround is attempted.
An AirTag's supported sound control remains in
[Apple's Find My app](https://support.apple.com/en-us/104978); recognizing a
Find My advertisement does not expose that control to Plumage.

Plumage registers advertisement-only Home Assistant remote scanners using a
stable opaque `plumage:<serial>` receiver identifier, linked to the actual native
Nest device in HA. This identifier is not a Wi-Fi or Bluetooth radio MAC and does
not depend on optional network metadata. The beacon's real address and raw bytes
are preserved.
Only approved iBeacons and advertisements cryptographically matched to an
explicitly enrolled private phone enter that shared Bluetooth stream. It reuses
`BaseHaRemoteScanner`, `bluetooth-data-tools` and HA's pinned `ibeacon-ble`
parser. Manufacturer-name lookup uses packaged data and makes no vendor request.
Private phone identity and presence reuse HA's
[Private BLE Device](https://www.home-assistant.io/integrations/private_ble_device/)
resolver and coordinator inside Plumage, without creating another integration
entry. Unknown private-address phone advertisements remain unapproved.
An AirTag appearing among received
broadcasts is not a standard iBeacon. Its current broadcast can be explicitly
monitored by address, but its permanent identity remains unresolved. There is no
automatic approval or association between different Find My addresses. A company
identifier identifies a packet format owner, not necessarily the hardware
manufacturer, device model or owner.

### Devices for address-scoped broadcasts

**Add to Home Assistant** creates a normal HA device and saves the selected
advertiser address and its reported address type as its scope. The device has standard
measurement sensors and a current-observation binary sensor; it has no home/away
tracker. The address monitor does not enter the shared iBeacon packet stream or
pretend to advertise an iBeacon identity. No Apple/Google account, cloud lookup
or owner key is used.

This is useful for seeing whether receivers currently hear that exact broadcast.
It does not authenticate the physical tag. In particular, Find My accessories
can rotate their address: the old monitor then stops receiving current
observations, and a new address remains a separate, unapproved discovery. The
user must review and approve it separately. Plumage does not infer continuity
from an Apple company identifier, similar signal strength or a chosen name.

Last measurements can remain visible as historical after reception stops.
The current-observation indicator requires recent accepted packets and live
receiver coverage; it is unknown when that coverage cannot establish a current
observation. It never turns an old saved packet into a fresh sighting.

Home Assistant's own iBeacon identity rules apply: initial devices include the
real advertiser MAC alongside UUID/major/minor; the existing core integration
groups a rotating tuple after observing ten distinct addresses. Plumage does not
fabricate a MAC, force that grouping or promise immediate stable identity for
every rotating transmitter. Renaming an existing or restored test device in HA
changes its display name; it does not change any UUID, major, minor or address
transmitted by the beacon. An old named device can therefore remain in the
registry while a different broadcast identity is currently being heard. Compare
the identity and current observations before deciding that a name denotes the
tag in your hand.

### Measurements on existing HA devices

For standard iBeacons, Plumage adds measurements to the actual existing iBeacon
Tracker device, keeping its name, entity names and native tracker intact.
Manually approved address monitors have their own observation device instead.
Fixed-address iBeacon device metrics
match that device's real advertiser address; metrics on an HA-grouped rotating
identity can include its matching addresses. Plumage does not attach readings
to an arbitrary device merely because it has the same display name.

| Measurement | Meaning |
| --- | --- |
| Last seen | Time of the latest accepted observation, rather than a periodic heartbeat |
| Last signal | RSSI from that newest sample; Nest values are DA14580 estimates, while HCI receivers report their own dBm readings |
| Smoothed signal | Optional, disabled-by-default smoothing of received RSSI; it is not distance |
| Calibrated distance | Rough distance for the newest fresh exact-scope calibrated observation, with its receiver identified |
| Calibration status | State of the applicable saved reference or recording, separate from current presence |
| Last receiver | Receiver of the newest sample, which can differ from the strongest receiver |
| Receiver count | Distinct receivers with an accepted sample within 15 seconds and current matching reception coverage |
| Recent observation | Whether a matching observation was accepted within 15 seconds; unavailable without receiver coverage |
| Signal change | A sustained substantial RSSI shift on one transmitter/receiver path after warm-up; not a motion or occupancy sensor |

The editor's receiver observations update from accepted packets. HA telemetry
writes are coalesced to at most one update per five seconds; this does not change
how often the beacon broadcasts. Telemetry needs recent samples and healthy
coverage from the same receiver session. A signal-change inference becomes
unknown without warmed, current samples. A person passing between a stationary
tag and receiver, a door, orientation or radio interference can change RSSI.
This feature does not infer that the tag moved, its room or its location.
Healthy receiver coverage can coexist with zero recent receivers for a tag;
coverage alone never creates a sighting.

Only bounded last measurements for approved identities and monitors are saved;
there is no saved raw-packet history. After an integration restart, restored measurements
are historical. They do not establish a new sighting, current receiver coverage
or signal-change event. New accepted observations are needed for live telemetry.
Last seen, last signal and last receiver retain their labeled historical values
after reception stops; without a saved observation, their values are unknown.

### Refresh and away timing

For standard iBeacons, the native iBeacon Tracker remains responsible for
presence. Address-specific broadcast monitors do not use that presence policy.
The native tracker's normal RSSI
sensor cadence is 60 seconds in the audited HA 2026.12.1 version, so a live
Plumage measurement can change before the native sensor does. Several native
diagnostic sensors, including RSSI, are disabled by default and can be enabled
on the HA device. Advertised beacon power is a calibration value, not a measured
receiver signal.

Away is not an immediate consequence of the last packet or of Plumage's
telemetry becoming stale. HA combines its scanner caches, learned advertisement
interval and unavailable checks; an unlearned fixed-address beacon uses a
15-minute fallback before the next unavailable check. A device can remain home
for several minutes after reception stops, especially after startup or receiver
changes. Plumage's compatibility adapter preserves those native timings and
does not replace the tracker with a faster presence engine. See
[HA's iBeacon documentation](https://www.home-assistant.io/integrations/ibeacon/)
and the [timing details](ARCHITECTURE.md#beacon-telemetry-and-native-presence).

Listening receivers populate a bounded temporary catalogue even outside a
manually requested discovery window. Reception must already be enabled; opening
the editor does not enable the radio. The cache holds at most 80 unapproved candidates.
Discovery records expire from memory after
two minutes; unknown broadcasts are
never saved as devices or retained as ambient logs without explicit approval.
Approvals, address-monitor choices and their bounded last measurements persist.
Retained batches, old sequence numbers, samples older than five seconds including
transport delay, and implausibly future timestamps are rejected. Receiver health
expires after 30 seconds. A stopped, stale or disconnected receiver is removed
from HA's active scanner pool; it does not refresh sightings or invent absence.
Commands require a fresh live health report's connection-scoped token. Clock or
session uncertainty leaves the action unavailable until a fresh report arrives.

## Device privacy and connections

The **Privacy** tab sits between Notifications and Device. It presents all
sections expanded initially in a dedicated reading layout. You can collapse
sections while reading; live updates retain those choices for the current Nest.
Selecting another Nest opens its report with all sections expanded.

Thaw 1.7.0 supplies an optional schema-1 privacy report. Privacy shows saved
vendor-device credential presence, configured local service destinations,
requested hostname blocking and passive socket observations as separate facts.
It labels retained reports, age, offline state and unknown device clocks;
missing or unsupported reports remain unknown. Connection details include
endpoint and coverage information.

The feed carries presence enums rather than credential values, user account
identifiers or secret-bearing URLs. It performs no Google authentication or
account lookup. Socket peers identify a bounded instant, not who initiated a
flow, traffic volume, Google ownership or an allow/deny firewall decision.
Google account association remains Not checked and firewall enforcement stays
Not measured. See [Device privacy](DEVICE_PRIVACY.md) for evidence and scope.

## Configuration confirmation

When firmware advertises `configuration_chime`, an intentional successful save
can produce one short confirmation after Plumage completes its screen/artwork
publication. A selected appearance is confirmed after the device acknowledges
its matching active hash. The command is transient and uses a unique action
ID, so routine sensor refreshes, status polls and reconnect delivery remain
quiet. An unchanged save creates no sound. This is completion feedback, not a
firmware installation or a measurement of every rendered pixel.

## Firmware update progress

The Device tab retains the existing **Check for updates**, **Install** and
**Details** actions below the installed Thaw version.
Completed updates appear as history, separate from current installation
progress. A completed download bar is not kept on screen as an active update.
Plumage 1.3.2 can display the progress emitted by Thaw 1.4.1's local updater:

- **Downloading:** actual package bytes received. When the server supplies a
  positive total size, the bar and percentage follow those counts. Otherwise
  the total and percentage remain unknown.
- **Verifying:** the download is present and the updater is checking the signed
  package and compatibility. A full download is not an installed update.
- **Installing:** named milestones describe work actually reached by the
  installer. The bar is indeterminate because there is no measured overall
  percentage for preparing, writing and verifying files.
- **Restarting:** installation was verified and a restart was requested.
  Completion waits for the requested version to report after restart.
- **Complete**, **Error** or **Interrupted:** the outcome reported by the
  updater, with its detail when available.

**Last progress** measures time since actual bytes or a milestone advanced.
**Device update report** follows publication or heartbeat time; **HA receipt**
shows when Home Assistant received that record. **Device contact** follows
live packets from the thermostat. A heartbeat can refresh contact while the
current stage stays unchanged. Cached MQTT reports,
connection loss and old reports are identified; a slow stage or missing report
alone does not prove that the Nest has failed. A restart normally causes a
temporary connection gap. Follow the reported version and outcome rather than
treating a 100% download bar as completion.

The firmware already installed on the Nest must support this telemetry.
Older builds keep their existing update controls and a generic busy indicator;
Plumage does not synthesize a percentage or stage. Separate recovery and
administrative upload tools do not automatically supply this updater record.
Installing or upgrading Plumage alone never starts a firmware update. Existing
device identities, settings and firmware update entities remain in place.

## Notifications and actions

The inherited notification service can show text, an icon or an available image,
with sound and timeout options. Notification response events can drive Home
Assistant automations. Camera cards and camera notifications require a JPEG
snapshot source; a streaming-only source does not automatically provide one.

Services are under the `plumage` domain. Exact fields and descriptions remain in
`custom_components/plumage/services.yaml`. Supported actions include notification
show/dismiss, Focus commands and schedule writes. Any firmware-specific heating
control must be supported by the installed build; an advertised service name is
not evidence that every thermostat supports it.

## MQTT interface

All topics below are relative to `nestlocal/<serial>`.

| Topic | Direction | Purpose |
| --- | --- | --- |
| `set/ui` | HA → Nest | Retained card configuration and state |
| `ui/command` | Nest → HA | Requested action for a configured card |
| `ui/protocol` | Nest → HA | Numeric card protocol |
| `ui/capabilities` | Nest → HA | Feature flags and optional descriptive metadata |
| `set/art/<reference>` | HA → Nest | Referenced artwork/image bytes |
| `ui/theme` | Nest → HA | Confirmed saved display theme |
| `set/ui_theme` | HA → Nest | Supported theme selection |
| `set/focus` | HA → Nest | Focus timer command |
| `focus`, `focus/event` | Nest → HA | Timer state and events |
| `set/alert` | HA → Nest | Notification payload |
| `set/alarm_result` | HA → Nest | Alarm action result |
| `set/glance_try` | HA → Nest | Temporary glance preview |
| `update` | Nest → HA | Existing firmware update state; download percentage when measured |
| `update/progress` | Nest → HA | Actual byte counts, phase, milestone/detail and timestamps |
| `set/update` | HA → Nest | Explicit request to the thermostat's local updater |
| `privacy` | Nest → HA | Retained schema-1 configuration evidence and passive socket snapshot |
| `beacons/state` | Nest → HA | Retained receiver health/configuration with schema, boot session, publication time and command session |
| `beacons/advertisements` | Nest → HA | Nonretained schema-1 batches, at most 128 legacy advertisements; address/type, raw AD bytes, sample age and raw/estimated RSSI |
| `set/beacons` | HA → Nest | Nonretained explicit enable/discovery request with a fresh connection-scoped token |
| `set/configuration_applied` | HA → Nest | Capability-gated, nonretained confirmation action with a unique ID |

Thaw 1.4.0 supplies card protocol 23 and controller renderer API 1. Earlier
compatible builds continue using their existing protocol 22 features. Extra
fields do not imply older firmware can render them. Capabilities are evaluated independently
of protocol numbers, including mixed reports containing booleans and theme
metadata. Controller support is over MQTT; other firmware transport support
does not replace this card interface.

## Versions and releases

The authoritative package version is in
`custom_components/plumage/manifest.json`. Home Assistant, the sidebar and the
bundled schedule-card module use that version. Browser URLs include it to load
the matching frontend after updates. There is no separate card release number.

Thaw firmware, original Nest software and card protocol versions identify
separate installed components. Plumage 1.3.0 uses Thaw 1.4.0 for controller
visual packs, while older compatible firmware retains its established card and
native-theme features. Updating the integration does not flash a thermostat or
request an automatic firmware update check.
Plumage 1.5.0 uses the optional Thaw 1.7.0 capabilities for generic image
backgrounds, weather-line images, privacy reports and confirmation sounds. Large
Weather artwork delivery also works with Thaw 1.6.1. All capability checks are independent of
the displayed version number.

Plumage 1.3.2 displays actual firmware update progress when Thaw 1.4.1 or a
compatible newer build reports it. Without those reports, older update controls
remain available and no percentage is invented.

For a release, update the manifest and changelog, then publish the matching
`vX.Y.Z` tag. The workflow refuses mismatched versions and packages
`plumage.zip`, the optional standalone `plumage-artwork.zip`,
`component-files.sha256` and `SHA256SUMS`. The integration archive includes the
Python component, browser modules, runtime artwork/fonts and license notices.
HACS installs that same archive. The optional artwork archive includes the
image library, complete thermostat glyph subset, fonts, native-preset metadata,
installable visual-pack JSON and brand assets with their notices. It is optional
for integration use; visual packages require the compatible renderer on the
Nest. No firmware or recovery application is built.

## Development and limits

The browser modules have no build step. The component and migration utility
can be checked with Python parsing/compilation and the modules with
`node --check`. Integration regression sources live in `tests`; use a supported
Python environment with `requirements_test.txt` when running them. Follow the
user's explicit verification constraints for a task.

Hardware verification is separate from browser or integration checks. The
paired Thaw 1.4.0 source retains the 1.3.2 restoration of qualified motion/near
telemetry and the accepted ambient-light sample, together with the update
engine's native hook. Infrared remains unmeasured. Current camera display
refreshes JPEGs about every three seconds while open; continuous video remains
firmware work. No portable runtime benchmark follows from software checks.

See the [release change history](CHANGE_HISTORY.md) and the [README](../README.md)
for product lineage, authors, licensing and the material changes from the original
companion.

## Controller visual packs (renderer API 1)

The controller pack selector discovers installable definitions from the bundled
`frontend/visual-packs` directory. It is available only when the Nest advertises
the visual-pack capability and API 1. Selection saves a desired pack; the editor
shows pending/error until the device confirms a matching active SHA-256. Its
installed inventory and renderer API are shown independently. Older firmware
may report separate built-in choices; current Thaw uses a generic Standard
appearance when no external pack is selected. Returning to Standard appearance
removes the managed choice without changing cards or identities.

Authoring a new layout, palette, graphic, glyph or typography configuration using
existing primitives requires only a Plumage/content update. Native interaction,
security prompts and thermostat safety remain on the Nest. See
[Visual packs](VISUAL_PACKS.md) for authoring, update, bounds and fallback details.
Plumage 1.3.0 delivers these packages and their editor; Thaw 1.4.0 supplies
the matching on-device renderer. Firmware installation remains a separate
explicit operation. Future content using API 1 needs only a Plumage/content
update and explicit selection, without compiling or installing new Thaw firmware.


## Independent Bluetooth receivers

Google Wifi BLE receivers can be configured without a Nest using the same
Plumage discovery and approval view. Their real receiver devices, signed HCI
RSSI profile and shared native iBeacon enrollment are documented in
[Shared BLE receivers](BLE_RECEIVERS.md).

## iPhones with private Bluetooth identity

1. Open **Bluetooth beacons** in Plumage and choose **Add iPhone**.
2. Name the phone. Choose an available pairing receiver if there is more than one,
   then start pairing. The window lasts 120 seconds; no phone is added yet.
3. Beside that receiver, open the iPhone's **Settings → Bluetooth**, tap
   **Plumage iPhone**, and accept the system pairing request.
4. Plumage receives the new bond's Identity Resolving Key (IRK) privately. When a
   listening receiver observes a fresh advertisement that resolves with that key,
   choose **Add to Home Assistant**. If the phone did not supply a key, setup
   explains that failure and creates no phone device.

Enrollment currently requires a Google Wifi receiver prepared with the optional
standard BlueZ enrollment service. Nest receivers continue to scan passively;
no phone pairing is required on each Nest. The enroller pauses only its own
collector while BlueZ owns its radio, then restores reception on completion,
cancellation or timeout. Other listening receivers continue observing.
An unavailable or unprepared enroller cannot start pairing.

The shared Bluetooth beacons entry owns the phone device and its **Bluetooth
presence** tracker, last-detected timestamp, latest signal, receiver and existing
observation/calibration entities. The IRK-based opaque identifier stays the same
when the phone's resolvable private address rotates or another receiver hears it.
No Apple account, Mac key extraction or additional HA integration is involved.
Unresolvable addresses and unrelated Apple broadcasts are not linked by guesswork.
An IRK resolves a Bluetooth address; it is not proof of ownership or authenticated
radio traffic. Only enroll phones you control through the explicit pairing flow.

Keys are never sent to the browser, put in entity identifiers, emitted as plaintext
MQTT messages or included in diagnostics. The enroller seals the one-shot result
with libsodium to a temporary HA public key; HA stores an accepted IRK in its
private storage. Keep HA backups private because they can contain those keys.
Existing broker authentication and topic authorization still protect the receiver
identity; encryption does not independently authenticate a sender.
Removing the phone approval removes its saved IRK and calibration references.

A phone may stop or slow advertising while asleep. Stable identity does not force
radio transmissions, make RSSI a precise location, or guarantee immediate departure
detection. HA's existing private-device coordinator supplies learned availability
and home/away timing; Plumage separately marks receiver outages unavailable and
requires new packets after session changes. Last measurements remain historical
until refreshed. Known-distance calibration follows the enrolled phone across
address changes, while retaining the particular receiver and RSSI profile scope.

The enrollment exchange follows the pairing approach used by
[ESPresense](https://espresense.com/guides/enrolling-devices/), using BlueZ's SMP,
bond store and encrypted-read heart-rate GATT service. It does not implement a
new pairing protocol. Ordinary iOS iBeacon transmitter apps are not a substitute:
[Apple documents foreground operation for iBeacon advertising](https://developer.apple.com/documentation/corelocation/turning-an-ios-device-into-an-ibeacon-device).
AirTag stable-identity work remains separate and is not enabled by this feature.

## Person assignment and proximity greetings

1. Open **Bluetooth beacons**, then expand an approved beacon's row.
2. In **Person and greetings**, select the Home Assistant **Person** who carries
   it. The default greeting uses that person's current display name; an optional
   greeting name lets you use a shorter name such as Virgil.
3. Enable proximity greetings, choose the estimated distance (one metre by
   default), and select **Save assignment**. This saves independently of card
   settings. Unassigned beacons and disabled greetings send no greeting commands.
4. Review each Nest's readiness. A phone needs a usable distance calibration for
   that particular Nest and its signal profile. Use the existing distance
   calibration controls at a measured distance. A Google Wifi calibration does
   not apply to a Nest. You do not pair, approve or assign the tag again on each
   receiver.

Use an HA Person to represent a user; the association does not require GPS or
home/away tracking, and it does not require that person's HA state to be Home.
If necessary, create the person in HA's **Settings → People**. Plumage does not
list authentication accounts or request account credentials. Removing a person
stops their greetings until you select another valid person. Removing an
assignment or beacon stops its greetings without recreating its HA device.

Thaw 1.10.0 advertises a generic greeting capability. Only the Nest that has
fresh qualifying observations can receive the greeting. Google Wifi sightings,
restored history, an old distance estimate and an uncalibrated phone RSSI cannot
trigger another receiver. Standard iBeacons can use their valid transmitted
reference for a rough estimate; a matching user calibration takes precedence.
RSSI-derived metres are approximate and can vary with walls, orientation and
obstructions. The threshold is a convenience trigger, not precise positioning.

A qualifying approach needs three seconds of fresh nearby observations. A
person is greeted at most once every five minutes at the same Nest, even if
several assigned beacons are heard. To rearm, actual observations must remain
beyond 1.5 times the selected distance for five seconds. Silence or receiver
outage alone does not count as departure; sleeping phones may advertise less
often. Current-session evidence is required after reload, while cooldown and
arrival bookkeeping survive restarts.

The greeting lasts at most four seconds and is silent. HA's configured local
time selects morning (05:00–11:59), afternoon (12:00–16:59) or evening. Touching
or turning the Nest dismisses it. Active controls, settings, security prompts and
important alerts take priority; busy requests are dropped rather than queued.
The UI reports a greeting request, not a guarantee that the screen displayed it.
Expired, duplicated and retained greeting commands cannot replay later.

Assignments and identity keys stay in HA. A greeting sends only short-lived text
to the selected Nest through your existing MQTT broker; it adds no firmware
artwork, theme package, cloud lookup or additional HA integration.
