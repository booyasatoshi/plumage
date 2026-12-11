# Shared BLE receivers

Plumage accepts explicit Google Wifi receiver entries in addition to Thaw Nest
receivers. Both contribute to one in-memory discovery catalogue and the existing
`plumage.beacons` approval store. Only approved iBeacon advertisements and key-matched enrolled-phone packets are
forwarded through Home Assistant's passive remote Bluetooth scanner API. Home
Assistant's installed iBeacon Tracker owns devices, entities and presence.

## Add a Google Wifi receiver

1. Prepare the puck's passive collector and broker connection separately. Its
   Bluetooth controller address must be the real receiver address.
2. In Home Assistant, add the Plumage integration. In **Nest or receiver** choose
   **Add a Google Wifi Bluetooth receiver**, then enter a name and controller
   address, for example `02:00:00:00:02:01`.
3. Assign the resulting **Google Wifi (Gale)** device to its physical area.
4. Select that receiver in Plumage's sidebar. Start the temporary discovery
   window, then inspect recognized iBeacons and their receiver observations.
5. Explicitly select **Add to Home Assistant** for an owned supported beacon.
   This stores one shared approval and requests ongoing reception on the chosen
   receiver. Other receivers forwarding that approved identity need ongoing
   reception enabled individually. Existing iBeacon Tracker options are
   preserved while the selected UUID is added through its supported options flow.

Unknown broadcasts create no persistent devices. Ignore is temporary. Stop
forwarding removes the shared approval; native Home Assistant device removal
and availability remain the iBeacon Tracker's responsibility.

## Identity and signal

The catalogue shares iBeacon UUID, major and minor across receiver types, while
preserving every receiver's scanner source, stable `source_id`, physical area,
RSSI profile and last-seen time. The native Home Assistant iBeacon parser owns
its durable identity rules: the current tracker initially includes MAC addresses
in some identities and applies its own rules for rotating-address beacons.
Plumage does not rewrite transmitter addresses or resolve rotating AirTag or
Find My broadcasts. Explicitly paired private phones use the standard IRK resolver;
see [iPhone enrollment](PLUMAGE.md#iphones-with-private-bluetooth-identity).

A Google Wifi receiver reports `native_hci_dbm`. Both `rssi_raw` and `rssi_dbm`
contain the same signed HCI reading, from -127 through 20 dBm. An unavailable
HCI RSSI value (127) is not a measurement. Thaw receivers retain the separate
`da14580_sdk5_estimate` profile and untouched unsigned radio byte. The adapter
rejects a receiver health profile that differs from its configured hardware,
and rejects HCI records with mismatched raw/converted values. Neither profile
establishes distance or room position. Receiver area is configuration, not an
inferred tag location.

## MQTT contract

A Google Wifi receiver with controller address `02:00:00:00:02:01` has stable
ID `google_wifi_020000000201`, source ID
`ble_receiver:google_wifi_020000000201` and topic root
`ble_receivers/google_wifi_020000000201`. Thaw's existing `nestlocal/<serial>`
root remains unchanged. The receiver entry owns a Google device; it never
claims a Nest serial or thermostat MQTT discovery identifier.

Both roots use [Thaw's schema 1](https://github.com/booyasatoshi/thaw/blob/main/docs/beacon-receiver.md)
for `beacons/state`, `beacons/advertisements`, `set/beacons`, and the existing
`availability` online/offline topic. State includes the hardware-specific
`rssi_source`; for Google Wifi the only RSSI representation change is the native
signed raw value described above. Advertising data remains the original legacy
payload, at most 31 bytes. Batches are unretained, limited to 128 observations,
and carry daemon boot/session, monotonic sequence, publication time, sample
age and sample count.

Health must be fresh (at most 30 seconds), live rather than retained, and paired
with online availability before a remote scanner is registered. Commands need
the fresh connection token. Retained advertisements, old or implausibly future
timestamps, old sessions, replayed/reordered sequences and samples older than
five seconds never become fresh sightings. Receiver disconnection, unhealthy
state or expired health unregisters its scanner and marks its source coverage
unavailable. Source observations expose `receiver_coverage` separately from
`observation_current`; boot/session changes or interrupted coverage keep old
observations historical until another advertisement arrives. Last-seen
observations are historical evidence; a receiver outage
is not proof that a tag is absent.

No room estimation, triangulation, pairing, private-key work or automatic
identity merging is performed. Future receivers can reuse this shared manager
and the native Bluetooth ingress with an explicit hardware/profile adapter.

## Native expiry compatibility

Plumage 1.8.2 includes a temporary compatibility adapter for the native iBeacon
callback shape validated with Home Assistant 2026.12.1. That fixed-address
consumer accepts advertisements from every scanner but omits the Bluetooth
unavailable API's `connectable` argument, whose default is true. An
advertisement-only receiver therefore needs that consumer to register its
unchanged native callback with `connectable=False`.

Plumage inspects the native registration method and public API signature off the
event loop. For the recognized affected implementation it replaces only the
`bluetooth` module reference inside the iBeacon coordinator with a delegating
proxy. The global Bluetooth module and public functions remain unchanged. The
proxy changes only the omitted unavailable-registration default; explicit
arguments and every other attribute retain their native behavior. A corrected
native implementation is left alone. An unrecognized implementation pauses
native forwarding with a visible error while thermostat operation and temporary
discovery continue.

After Home Assistant is running, the first ready receiver schedules one targeted
reload of the existing iBeacon entry through Home Assistant's supported API.
This rebuilds previously registered callbacks while preserving entry IDs,
options, approvals and native entity identities. Forwarding waits for that reload
to finish. Other Plumage receiver entries share the same compatibility owner and
do not each trigger a reload. The beacon status includes `native_expiry_compat`
with applied, ready, pending and completed-reload information. Removing the last
Plumage receiver restores the original scoped reference and refreshes the native
entry; shutdown restores the reference without starting another reload.

No additional tag-expiry timer or fallback interval is installed. Native
fixed-address iBeacon disappearance follows Home Assistant Bluetooth's learned
advertising interval, or its 900-second fallback when no interval is known,
checked on a 300-second sweep. A remote scanner's own stale advertisement cache
normally clears after 195 seconds plus its next 30-second check; clearing that
cache and expiring native presence are separate steps. The iBeacon integration's
180-second timeout applies to rotating-address groups, not every fixed-address
beacon. Receiver-specific `observation_current` still expires after five seconds
and becomes false immediately after known coverage loss, independently of the
native device tracker's presence policy.

## Rollback

Stop or disable the collector first, then remove only its receiver integration
entry. This unregisters its scanner without publishing thermostat commands.
The shared approval store and existing iBeacon Tracker, Nest entries and native
entities remain intact. Restore the previous published Plumage archive if
reverting the integration version. Retain the pre-deployment component and
approval-store backups; never edit Home Assistant storage while Core is running.
