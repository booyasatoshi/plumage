# Plumage asset library

Browse **96 card artwork PNGs**, **21 SVG illustrations**, **7 controller visual packs**, the wiring illustration, Plumage identity and bundled fonts here. Click any thumbnail to open its original file. Runtime files remain in the Home Assistant component; this gallery does not duplicate them.

[Complete file inventory and SHA-256 hashes](catalog.json) · [Artwork provenance and retained prompts](../custom_components/plumage/frontend/artwork/catalog.json) · [Theme definitions](../custom_components/plumage/frontend/themes/catalog.json)

## Plumage identity

<a href="icon/plumage-nest.png"><img src="icon/plumage-nest.png" width="180" alt="Current Plumage feather and Nest composite"></a><br><code>Current Plumage feather and Nest composite</code>

The current README logo is the approved transparent 1254 × 1254 feather-and-Nest composite, preserved byte for byte. The original three-feather master and existing Home Assistant component exports remain available below; this repository artwork refresh does not replace the installed interface logo.

<a href="icon/plumage.png"><img src="icon/plumage.png" width="160" alt="Plumage three-feather master"></a><br><code>Plumage three-feather master</code>

[Identity notes](icon/PLUMAGE.md) · [256 px icon](../custom_components/plumage/brand/icon.png) · [512 px icon](../custom_components/plumage/brand/icon@2x.png) · [256 px logo](../custom_components/plumage/brand/logo.png) · [512 px logo](../custom_components/plumage/brand/logo@2x.png) · [Panel image](../custom_components/plumage/frontend/plumage-logo.png)

## Wiring backplate

<a href="../custom_components/plumage/frontend/images/nest-wiring-base.png"><img src="../custom_components/plumage/frontend/images/nest-wiring-base.png" width="240" alt="Unwired thermostat backplate"></a><br><code>Unwired thermostat backplate</code>

The Device page overlays the selected Nest’s reported connections and clear terminal labels on this unwired base. [Artwork and generation record](WIRING_BACKPLATE.md). Wire colors illustrate terminal conventions; physical insulation colors can differ.

## Themes

The six reference palettes are listed below; native fallback choices depend on the installed firmware. Installable controller visual packs own their palettes, ordinary card/control layouts, typography and glyph data in Plumage; Thaw supplies renderer API 1. Device acknowledgements distinguish desired selections from active packs.

| Theme | Stable preview ID | Appearance |
| --- | --- | --- |
| Cobalt | `cobalt` | Blue ceramic surfaces with an azure-to-indigo diagonal gradient and amber accents. |
| Juniper | `juniper` | Cream and celadon surfaces with eucalyptus and forest accents. |
| Ember | `ember` | Smoked plum surfaces with raspberry-to-copper light and warm accents. |
| Aurora | `aurora` | Dark navy surfaces with cyan, violet and warm climate accents. |
| Porcelain | `plumage` | Warm ivory porcelain surfaces with teal and muted violet accents. |
| Nest | `nest` | Classic black surfaces, white dial markings and orange heating accents. |

### Installable controller visual packs

[Authoring and renderer API](../docs/VISUAL_PACKS.md). These exact JSON files are consumed by the browser and compatible Nest runtime. Embedded font/glyph data retains the adjacent font and symbol notices.

| Pack | ID | Version | Definition |
| --- | --- | --- | --- |
| Aurora | `aurora` | 1.2.2 | [JSON](../custom_components/plumage/frontend/visual-packs/aurora.json) |
| Cobalt | `cobalt` | 1.2.2 | [JSON](../custom_components/plumage/frontend/visual-packs/cobalt.json) |
| Ember | `ember` | 1.2.2 | [JSON](../custom_components/plumage/frontend/visual-packs/ember.json) |
| Juniper | `juniper` | 1.2.2 | [JSON](../custom_components/plumage/frontend/visual-packs/juniper.json) |
| Nest | `nest` | 1.2.2 | [JSON](../custom_components/plumage/frontend/visual-packs/nest.json) |
| Porcelain | `porcelain` | 1.2.2 | [JSON](../custom_components/plumage/frontend/visual-packs/porcelain.json) |
| Studio Orbit | `studio-orbit` | 1.2.2 | [JSON](../custom_components/plumage/frontend/visual-packs/studio-orbit.json) |

Porcelain’s stable ID is `plumage`; its visible label and MQTT option remain `Porcelain`. [Machine-readable palettes and gradients](../custom_components/plumage/frontend/themes/catalog.json) are extracted from the panel source.

## Dimensional PNG artwork

Every distributed artwork PNG appears below. The 75 expanded entries retain their original subjects and prompts. The 21 base images are recorded as retained artwork with no invented prompt or original-master provenance. PNGs and SVGs with matching names are separate visual variants; the catalogue does not claim one was rendered from the other.

### Access (9)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/blinds.png"><img src="../custom_components/plumage/frontend/artwork/blinds.png" width="96" alt="blinds"></a><br><code>blinds</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/curtains-closed.png"><img src="../custom_components/plumage/frontend/artwork/curtains-closed.png" width="96" alt="curtains-closed"></a><br><code>curtains-closed</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/curtains-open.png"><img src="../custom_components/plumage/frontend/artwork/curtains-open.png" width="96" alt="curtains-open"></a><br><code>curtains-open</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/door-closed.png"><img src="../custom_components/plumage/frontend/artwork/door-closed.png" width="96" alt="door-closed"></a><br><code>door-closed</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/door-open.png"><img src="../custom_components/plumage/frontend/artwork/door-open.png" width="96" alt="door-open"></a><br><code>door-open</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/garage-closed.png"><img src="../custom_components/plumage/frontend/artwork/garage-closed.png" width="96" alt="garage-closed"></a><br><code>garage-closed</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/garage-open.png"><img src="../custom_components/plumage/frontend/artwork/garage-open.png" width="96" alt="garage-open"></a><br><code>garage-open</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/gate-closed.png"><img src="../custom_components/plumage/frontend/artwork/gate-closed.png" width="96" alt="gate-closed"></a><br><code>gate-closed</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/gate-open.png"><img src="../custom_components/plumage/frontend/artwork/gate-open.png" width="96" alt="gate-open"></a><br><code>gate-open</code></td></tr>
</table>

### Air (2)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/ceiling-fan.png"><img src="../custom_components/plumage/frontend/artwork/ceiling-fan.png" width="96" alt="ceiling-fan"></a><br><code>ceiling-fan</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/fan.png"><img src="../custom_components/plumage/frontend/artwork/fan.png" width="96" alt="fan"></a><br><code>fan</code></td></tr>
</table>

### Appliances (11)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/cat-feeder.png"><img src="../custom_components/plumage/frontend/artwork/cat-feeder.png" width="96" alt="cat-feeder"></a><br><code>cat-feeder</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/coffee-maker.png"><img src="../custom_components/plumage/frontend/artwork/coffee-maker.png" width="96" alt="coffee-maker"></a><br><code>coffee-maker</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/diffuser.png"><img src="../custom_components/plumage/frontend/artwork/diffuser.png" width="96" alt="diffuser"></a><br><code>diffuser</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/dryer.png"><img src="../custom_components/plumage/frontend/artwork/dryer.png" width="96" alt="dryer"></a><br><code>dryer</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/fridge.png"><img src="../custom_components/plumage/frontend/artwork/fridge.png" width="96" alt="fridge"></a><br><code>fridge</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/laser-printer.png"><img src="../custom_components/plumage/frontend/artwork/laser-printer.png" width="96" alt="laser-printer"></a><br><code>laser-printer</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/space-heater.png"><img src="../custom_components/plumage/frontend/artwork/space-heater.png" width="96" alt="space-heater"></a><br><code>space-heater</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/vacuum-roborock.png"><img src="../custom_components/plumage/frontend/artwork/vacuum-roborock.png" width="96" alt="vacuum-roborock"></a><br><code>vacuum-roborock</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/vacuum-roomba.png"><img src="../custom_components/plumage/frontend/artwork/vacuum-roomba.png" width="96" alt="vacuum-roomba"></a><br><code>vacuum-roomba</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/washer.png"><img src="../custom_components/plumage/frontend/artwork/washer.png" width="96" alt="washer"></a><br><code>washer</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/water-heater.png"><img src="../custom_components/plumage/frontend/artwork/water-heater.png" width="96" alt="water-heater"></a><br><code>water-heater</code></td></tr>
</table>

### Apps (3)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/bitcoin.png"><img src="../custom_components/plumage/frontend/artwork/bitcoin.png" width="96" alt="bitcoin"></a><br><code>bitcoin</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/plex.png"><img src="../custom_components/plumage/frontend/artwork/plex.png" width="96" alt="plex"></a><br><code>plex</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/pushover.png"><img src="../custom_components/plumage/frontend/artwork/pushover.png" width="96" alt="pushover"></a><br><code>pushover</code></td></tr>
</table>

### Audio (3)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/sonos.png"><img src="../custom_components/plumage/frontend/artwork/sonos.png" width="96" alt="sonos"></a><br><code>sonos</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/speaker.png"><img src="../custom_components/plumage/frontend/artwork/speaker.png" width="96" alt="speaker"></a><br><code>speaker</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/voice-speaker.png"><img src="../custom_components/plumage/frontend/artwork/voice-speaker.png" width="96" alt="voice-speaker"></a><br><code>voice-speaker</code></td></tr>
</table>

### Climate (1)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/thermostat.png"><img src="../custom_components/plumage/frontend/artwork/thermostat.png" width="96" alt="thermostat"></a><br><code>thermostat</code></td></tr>
</table>

### Energy (8)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/ev-charger.png"><img src="../custom_components/plumage/frontend/artwork/ev-charger.png" width="96" alt="ev-charger"></a><br><code>ev-charger</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/power-plug.png"><img src="../custom_components/plumage/frontend/artwork/power-plug.png" width="96" alt="power-plug"></a><br><code>power-plug</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/solar-battery.png"><img src="../custom_components/plumage/frontend/artwork/solar-battery.png" width="96" alt="solar-battery"></a><br><code>solar-battery</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/solar-export.png"><img src="../custom_components/plumage/frontend/artwork/solar-export.png" width="96" alt="solar-export"></a><br><code>solar-export</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/solar-grid.png"><img src="../custom_components/plumage/frontend/artwork/solar-grid.png" width="96" alt="solar-grid"></a><br><code>solar-grid</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/solar-import.png"><img src="../custom_components/plumage/frontend/artwork/solar-import.png" width="96" alt="solar-import"></a><br><code>solar-import</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/solar-inverter.png"><img src="../custom_components/plumage/frontend/artwork/solar-inverter.png" width="96" alt="solar-inverter"></a><br><code>solar-inverter</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/solar-panel.png"><img src="../custom_components/plumage/frontend/artwork/solar-panel.png" width="96" alt="solar-panel"></a><br><code>solar-panel</code></td></tr>
</table>

### Lighting (6)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/chandelier.png"><img src="../custom_components/plumage/frontend/artwork/chandelier.png" width="96" alt="chandelier"></a><br><code>chandelier</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/flood-lights.png"><img src="../custom_components/plumage/frontend/artwork/flood-lights.png" width="96" alt="flood-lights"></a><br><code>flood-lights</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/hue-bulb.png"><img src="../custom_components/plumage/frontend/artwork/hue-bulb.png" width="96" alt="hue-bulb"></a><br><code>hue-bulb</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/lamp.png"><img src="../custom_components/plumage/frontend/artwork/lamp.png" width="96" alt="lamp"></a><br><code>lamp</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/light-bulb.png"><img src="../custom_components/plumage/frontend/artwork/light-bulb.png" width="96" alt="light-bulb"></a><br><code>light-bulb</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/outdoor-light.png"><img src="../custom_components/plumage/frontend/artwork/outdoor-light.png" width="96" alt="outdoor-light"></a><br><code>outdoor-light</code></td></tr>
</table>

### Media (3)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/apple-tv.png"><img src="../custom_components/plumage/frontend/artwork/apple-tv.png" width="96" alt="apple-tv"></a><br><code>apple-tv</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/tv-remote.png"><img src="../custom_components/plumage/frontend/artwork/tv-remote.png" width="96" alt="tv-remote"></a><br><code>tv-remote</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/tv.png"><img src="../custom_components/plumage/frontend/artwork/tv.png" width="96" alt="tv"></a><br><code>tv</code></td></tr>
</table>

### Network (6)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/bluetooth.png"><img src="../custom_components/plumage/frontend/artwork/bluetooth.png" width="96" alt="bluetooth"></a><br><code>bluetooth</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/starlink.png"><img src="../custom_components/plumage/frontend/artwork/starlink.png" width="96" alt="starlink"></a><br><code>starlink</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/synology-nas.png"><img src="../custom_components/plumage/frontend/artwork/synology-nas.png" width="96" alt="synology-nas"></a><br><code>synology-nas</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/unifi-access-point.png"><img src="../custom_components/plumage/frontend/artwork/unifi-access-point.png" width="96" alt="unifi-access-point"></a><br><code>unifi-access-point</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/unifi-router.png"><img src="../custom_components/plumage/frontend/artwork/unifi-router.png" width="96" alt="unifi-router"></a><br><code>unifi-router</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/unifi-switch.png"><img src="../custom_components/plumage/frontend/artwork/unifi-switch.png" width="96" alt="unifi-switch"></a><br><code>unifi-switch</code></td></tr>
</table>

### Security (7)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/camera.png"><img src="../custom_components/plumage/frontend/artwork/camera.png" width="96" alt="camera"></a><br><code>camera</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/door-lock.png"><img src="../custom_components/plumage/frontend/artwork/door-lock.png" width="96" alt="door-lock"></a><br><code>door-lock</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/doorbell-camera.png"><img src="../custom_components/plumage/frontend/artwork/doorbell-camera.png" width="96" alt="doorbell-camera"></a><br><code>doorbell-camera</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/pin-pad.png"><img src="../custom_components/plumage/frontend/artwork/pin-pad.png" width="96" alt="pin-pad"></a><br><code>pin-pad</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/security-camera.png"><img src="../custom_components/plumage/frontend/artwork/security-camera.png" width="96" alt="security-camera"></a><br><code>security-camera</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/security.png"><img src="../custom_components/plumage/frontend/artwork/security.png" width="96" alt="security"></a><br><code>security</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/siren.png"><img src="../custom_components/plumage/frontend/artwork/siren.png" width="96" alt="siren"></a><br><code>siren</code></td></tr>
</table>

### Sensors (8)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/air-quality.png"><img src="../custom_components/plumage/frontend/artwork/air-quality.png" width="96" alt="air-quality"></a><br><code>air-quality</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/battery.png"><img src="../custom_components/plumage/frontend/artwork/battery.png" width="96" alt="battery"></a><br><code>battery</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/co2.png"><img src="../custom_components/plumage/frontend/artwork/co2.png" width="96" alt="co2"></a><br><code>co2</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/humidity.png"><img src="../custom_components/plumage/frontend/artwork/humidity.png" width="96" alt="humidity"></a><br><code>humidity</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/motion.png"><img src="../custom_components/plumage/frontend/artwork/motion.png" width="96" alt="motion"></a><br><code>motion</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/smoke.png"><img src="../custom_components/plumage/frontend/artwork/smoke.png" width="96" alt="smoke"></a><br><code>smoke</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/temperature-sensor.png"><img src="../custom_components/plumage/frontend/artwork/temperature-sensor.png" width="96" alt="temperature-sensor"></a><br><code>temperature-sensor</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/water-leak.png"><img src="../custom_components/plumage/frontend/artwork/water-leak.png" width="96" alt="water-leak"></a><br><code>water-leak</code></td></tr>
</table>

### Status (7)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/calendar.png"><img src="../custom_components/plumage/frontend/artwork/calendar.png" width="96" alt="calendar"></a><br><code>calendar</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/delivery.png"><img src="../custom_components/plumage/frontend/artwork/delivery.png" width="96" alt="delivery"></a><br><code>delivery</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/email.png"><img src="../custom_components/plumage/frontend/artwork/email.png" width="96" alt="email"></a><br><code>email</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/location-pin.png"><img src="../custom_components/plumage/frontend/artwork/location-pin.png" width="96" alt="location-pin"></a><br><code>location-pin</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/scene.png"><img src="../custom_components/plumage/frontend/artwork/scene.png" width="96" alt="scene"></a><br><code>scene</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/shopping-list.png"><img src="../custom_components/plumage/frontend/artwork/shopping-list.png" width="96" alt="shopping-list"></a><br><code>shopping-list</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/vestaboard.png"><img src="../custom_components/plumage/frontend/artwork/vestaboard.png" width="96" alt="vestaboard"></a><br><code>vestaboard</code></td></tr>
</table>

### Vehicles (3)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/formula-one.png"><img src="../custom_components/plumage/frontend/artwork/formula-one.png" width="96" alt="formula-one"></a><br><code>formula-one</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/tesla.png"><img src="../custom_components/plumage/frontend/artwork/tesla.png" width="96" alt="tesla"></a><br><code>tesla</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/vw-golf-electric.png"><img src="../custom_components/plumage/frontend/artwork/vw-golf-electric.png" width="96" alt="vw-golf-electric"></a><br><code>vw-golf-electric</code></td></tr>
</table>

### Water (3)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/irrigation-valve.png"><img src="../custom_components/plumage/frontend/artwork/irrigation-valve.png" width="96" alt="irrigation-valve"></a><br><code>irrigation-valve</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/pool-pump.png"><img src="../custom_components/plumage/frontend/artwork/pool-pump.png" width="96" alt="pool-pump"></a><br><code>pool-pump</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/water-valve.png"><img src="../custom_components/plumage/frontend/artwork/water-valve.png" width="96" alt="water-valve"></a><br><code>water-valve</code></td></tr>
</table>

### Weather (16)

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-clear-night.png"><img src="../custom_components/plumage/frontend/artwork/weather-clear-night.png" width="96" alt="weather-clear-night"></a><br><code>weather-clear-night</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-cloudy.png"><img src="../custom_components/plumage/frontend/artwork/weather-cloudy.png" width="96" alt="weather-cloudy"></a><br><code>weather-cloudy</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-flood.png"><img src="../custom_components/plumage/frontend/artwork/weather-flood.png" width="96" alt="weather-flood"></a><br><code>weather-flood</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-fog.png"><img src="../custom_components/plumage/frontend/artwork/weather-fog.png" width="96" alt="weather-fog"></a><br><code>weather-fog</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-hail.png"><img src="../custom_components/plumage/frontend/artwork/weather-hail.png" width="96" alt="weather-hail"></a><br><code>weather-hail</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-heat-alert.png"><img src="../custom_components/plumage/frontend/artwork/weather-heat-alert.png" width="96" alt="weather-heat-alert"></a><br><code>weather-heat-alert</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-lightning.png"><img src="../custom_components/plumage/frontend/artwork/weather-lightning.png" width="96" alt="weather-lightning"></a><br><code>weather-lightning</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-overcast.png"><img src="../custom_components/plumage/frontend/artwork/weather-overcast.png" width="96" alt="weather-overcast"></a><br><code>weather-overcast</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-partly-cloudy.png"><img src="../custom_components/plumage/frontend/artwork/weather-partly-cloudy.png" width="96" alt="weather-partly-cloudy"></a><br><code>weather-partly-cloudy</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-rain.png"><img src="../custom_components/plumage/frontend/artwork/weather-rain.png" width="96" alt="weather-rain"></a><br><code>weather-rain</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-sleet.png"><img src="../custom_components/plumage/frontend/artwork/weather-sleet.png" width="96" alt="weather-sleet"></a><br><code>weather-sleet</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-snow.png"><img src="../custom_components/plumage/frontend/artwork/weather-snow.png" width="96" alt="weather-snow"></a><br><code>weather-snow</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-sunny.png"><img src="../custom_components/plumage/frontend/artwork/weather-sunny.png" width="96" alt="weather-sunny"></a><br><code>weather-sunny</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-thunder.png"><img src="../custom_components/plumage/frontend/artwork/weather-thunder.png" width="96" alt="weather-thunder"></a><br><code>weather-thunder</code></td><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-tornado.png"><img src="../custom_components/plumage/frontend/artwork/weather-tornado.png" width="96" alt="weather-tornado"></a><br><code>weather-tornado</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/artwork/weather-wind.png"><img src="../custom_components/plumage/frontend/artwork/weather-wind.png" width="96" alt="weather-wind"></a><br><code>weather-wind</code></td></tr>
</table>

## SVG illustration pack

The 10 device SVGs are retained original illustrations from the Aurora/Porcelain customization. The 11 weather SVGs derive from Bas Milius’s Meteocons fill set, with cropped view boxes. [SVG source and licence notes](../custom_components/plumage/frontend/illustrations/README.md) and the [Meteocons MIT notice](../custom_components/plumage/frontend/illustrations/METEOCONS-LICENSE.txt) accompany the files.

<table>
<tr><td align="center"><a href="../custom_components/plumage/frontend/illustrations/blinds.svg"><img src="../custom_components/plumage/frontend/illustrations/blinds.svg" width="96" alt="blinds"></a><br><code>blinds</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/camera.svg"><img src="../custom_components/plumage/frontend/illustrations/camera.svg" width="96" alt="camera"></a><br><code>camera</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/fan.svg"><img src="../custom_components/plumage/frontend/illustrations/fan.svg" width="96" alt="fan"></a><br><code>fan</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/lamp.svg"><img src="../custom_components/plumage/frontend/illustrations/lamp.svg" width="96" alt="lamp"></a><br><code>lamp</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/outdoor-light.svg"><img src="../custom_components/plumage/frontend/illustrations/outdoor-light.svg" width="96" alt="outdoor-light"></a><br><code>outdoor-light</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/illustrations/scene.svg"><img src="../custom_components/plumage/frontend/illustrations/scene.svg" width="96" alt="scene"></a><br><code>scene</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/security.svg"><img src="../custom_components/plumage/frontend/illustrations/security.svg" width="96" alt="security"></a><br><code>security</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/speaker.svg"><img src="../custom_components/plumage/frontend/illustrations/speaker.svg" width="96" alt="speaker"></a><br><code>speaker</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/thermostat.svg"><img src="../custom_components/plumage/frontend/illustrations/thermostat.svg" width="96" alt="thermostat"></a><br><code>thermostat</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/tv.svg"><img src="../custom_components/plumage/frontend/illustrations/tv.svg" width="96" alt="tv"></a><br><code>tv</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-clear-night.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-clear-night.svg" width="96" alt="weather-clear-night"></a><br><code>weather-clear-night</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-cloudy.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-cloudy.svg" width="96" alt="weather-cloudy"></a><br><code>weather-cloudy</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-fog.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-fog.svg" width="96" alt="weather-fog"></a><br><code>weather-fog</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-hail.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-hail.svg" width="96" alt="weather-hail"></a><br><code>weather-hail</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-partly-cloudy.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-partly-cloudy.svg" width="96" alt="weather-partly-cloudy"></a><br><code>weather-partly-cloudy</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-rain.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-rain.svg" width="96" alt="weather-rain"></a><br><code>weather-rain</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-sleet.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-sleet.svg" width="96" alt="weather-sleet"></a><br><code>weather-sleet</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-snow.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-snow.svg" width="96" alt="weather-snow"></a><br><code>weather-snow</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-sunny.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-sunny.svg" width="96" alt="weather-sunny"></a><br><code>weather-sunny</code></td><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-thunder.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-thunder.svg" width="96" alt="weather-thunder"></a><br><code>weather-thunder</code></td></tr>
<tr><td align="center"><a href="../custom_components/plumage/frontend/illustrations/weather-wind.svg"><img src="../custom_components/plumage/frontend/illustrations/weather-wind.svg" width="96" alt="weather-wind"></a><br><code>weather-wind</code></td></tr>
</table>

## Fonts and runtime glyphs

| File | Use | Licence notice |
| --- | --- | --- |
| [DM Sans Regular](../custom_components/plumage/frontend/fonts/DMSans-Regular.ttf) | Labels and body text | [DM Sans OFL](../custom_components/plumage/frontend/fonts/DMSans-OFL.txt) |
| [DM Sans Medium](../custom_components/plumage/frontend/fonts/DMSans-Medium.ttf) | Labels and emphasized text | [DM Sans OFL](../custom_components/plumage/frontend/fonts/DMSans-OFL.txt) |
| [Outfit Light](../custom_components/plumage/frontend/fonts/Outfit-Light.ttf) | Large display numerals | [Outfit OFL](../custom_components/plumage/frontend/fonts/Outfit-OFL.txt) |

Home Assistant resolves `mdi:` names through its own icon components. The [full symbol catalogue supplied with the supported firmware](symbols/README.md) includes the exact exported Material Design Icons and Material Symbols glyph subset, with names and SVG path data. The [machine-readable symbol pack](../custom_components/plumage/frontend/symbols/catalog.json) and adjacent Apache 2.0 notice are distributed with the integration. Active controller packs can install selected vector paths and override named glyph lookup; the full reference export is not automatically transferred. Embedded glyphs remain fallbacks. The supplied subset does not claim to contain every glyph in the external upstream libraries.

## Provenance and regeneration

The [artwork catalogue](../custom_components/plumage/frontend/artwork/catalog.json) records each PNG’s actual SHA-256, dimensions, category, description and available provenance. Existing prompts and subjects are preserved; an older checksum is retained in `historical_sha256` if the distributed file changes. Font and Meteocons notices keep their own terms; project artwork follows the [repository licence](../LICENSE). Room photos, camera pictures and album art are private runtime inputs and are not included.

Run `python3 tools/generate_asset_catalog.py --root-only` for repository branding and gallery changes while preserving the installed component files. Omit `--root-only` when changing distributed artwork or theme definitions. The script reads PNG headers and existing catalogues; full regeneration also extracts theme object literals from the JavaScript source using Node.js. It never rewrites image files.
