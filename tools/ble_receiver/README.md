# Google Wifi iPhone enrollment helper

These receiver-side tools use BlueZ's normal D-Bus GATT, advertising and Agent
APIs. BlueZ performs Bluetooth pairing and encryption; these tools implement no
SMP, custom cryptography, Apple account login or radio firmware. A passive Nest
receiver cannot perform this enrollment. Once Plumage holds the user-approved
IRK, all supported receivers can resolve the phone's subsequent private
advertisements using Home Assistant's existing Bluetooth resolution library.

The profile follows the established ESPresense enrollment pattern: Heart Rate
service 180D / measurement 2A37 and Device Information 180A, with encrypted reads.
It advertises **Plumage iPhone** for at most 120 seconds after an explicit start.
The phone's Bluetooth settings provide the OS pairing consent. Some iPhones
pair without providing an IRK; `paired_without_identity_key` reports that
outcome rather than claiming success. Pairing and passive presence are separate:
Plumage also requires a fresh resolvable advertisement before approval. A phone
that stops advertising cannot be declared present from a saved key or history.

## Validated platform and dependencies

The prepared Gale platform is OpenWrt 25.12.6, ipq40xx/chromium,
arm_cortex-a7_neon-vfpv4, Linux 6.12.112, Python 3.13.18, with its existing HCI UART
service and passive collector. Verify the actual controller address against the
receiver configured in Plumage before any operation. Do not copy another user's
addresses, SSH credentials, broker configuration or bond store.

The matching signed OpenWrt feeds provide:

- `bluez-daemon` 5.83-r1 and its normal dependencies;
- `dbus`/`dbus-utils` 1.16.2-r4;
- `python3-pynacl` 1.6.1-r1 and `libsodium` 1.0.20-r1.

On the validated image the additive package set requires approximately 4.7 MiB.
Check the target's available space and signed feed metadata first. Install with
`apk --no-cache --no-scripts add bluez-daemon dbus dbus-utils python3-pynacl`.
Skipping package scripts intentionally prevents enabling/starting a general
Bluetooth or D-Bus system service. The enrollment supervisor launches private
daemons only for its exclusive lease; do not enable the system Bluetooth daemon
beside the raw collector.

The receiver also needs the pure-Python MIT library `dbus-next==0.2.3`. Download
its `dbus_next-0.2.3-py3-none-any.whl` from PyPI and verify SHA256
`58948f9aff9db08316734c0be2a120f6dc502124d9642f55e90ac82ffb16a18b` before
extracting `dbus_next/` into the receiver's existing runtime directory. Preserve
the accompanying [MIT notice](licenses/dbus-next-0.2.3.LICENSE). Its wheel is
57,885 bytes. No new HA integration is required.

## Installation and non-advertising preflight

Use authenticated SSH with a verified host identity. Preserve the current
collector, service files and complete configuration before installing. The
existing `/etc/google-wifi-beacons.json` broker configuration remains private and
unchanged. The new collector accepts the same schema and enabled-state file.

1. Place `google_wifi_beacons.py`, `radio_lease.py`,
   `bluez_phone_enroller.py` and `enrollment_supervisor.py` together in
   `/opt/google-wifi-beacons/`. Preserve the existing runtime/Paho installation.
2. Install the supplied init script as `/etc/init.d/google-wifi-enrollment`.
   Keep it stopped until the preflight succeeds. The existing collector init
   script continues using its original config, environment and enabled state.
3. Restart only the passive collector once to load its lease-aware code. Do not
   stop the UART/hciattach or voice services, change network/routing/Wi-Fi
   configuration, or reset/flash the controller.
4. Run, as root:

   ```sh
   PYTHONPATH=/opt/google-wifi-beacons/runtime PYTHONDONTWRITEBYTECODE=1 \
     python3 /opt/google-wifi-beacons/enrollment_supervisor.py --preflight
   ```

   This requests an exclusive lease, starts a private D-Bus/BlueZ instance,
   checks the exact controller address, GATT manager and advertising capacity,
   then exits and restores raw reception. It registers no advertisement, GATT
   application or Agent, and performs no scan, connection, pairing or key read.
5. Only after a successful `supported:true`/`status:idle` response and successful
   restoration, save a root-owned 0600 file
   `/etc/google-wifi-enrollment.prepared.json` containing
   `{"schema":1,"supported":true,"controller_address":"<verified address>"}`.
   Then enable/start the enrollment supervisor. This starts MQTT control only;
   no radio session begins until Plumage sends an explicit start command.
6. Verify the existing collector again reports current reception and that voice
   service PID/configuration and complete receiver config/enable state are
   preserved. Subscribe to health for verification; do not manufacture a tag
   sighting or start another scan as a check.

The one-shot `bluez_phone_enroller.py` worker can also use an existing standard
BlueZ adapter, such as a dedicated Sena. The caller must provide exclusive
ownership and the documented JSON on stdin. `--owned-daemon` may be used only
with a newly created private BlueZ daemon; it must not replace an unrelated
desktop's default agent. A computer-attached test adapter is not a permanent
dependency of the Gale installation.

## Ownership, storage and cleanup

The collector retains a shared lock on
`/var/lock/google-wifi-beacons-radio.lock` while scanning. An enrollment worker
publishes a short process/start-time/boot-bound lease at
`/var/run/google-wifi-enrollment.json`, waits for the collector to close its
scanner and acquire the exclusive lock, then starts BlueZ. Existing saved
enabled settings are unchanged; health is `paused` with reason `enrollment`.

Each session gets a private mount namespace, a private root-only D-Bus socket,
and a namespace-local tmpfs bond store bound over both supported BlueZ storage
locations. Original bond files are hidden from that session and never read.
Only one newly claimed peer is accepted; pre-existing bonds are excluded by
metadata, not opened. On completion/cancel/timeout the worker unregisters its
own application/advertisement/Agent and removes its newly claimed peer. Daemon
children have Linux parent-death signals, and the supervisor enforces a 145 second
hard outer deadline. Children stop and the original verified controller power state is restored before
releasing the radio lease. A dead owner's exact-address lease also lets the raw
collector recover the narrow crash window after BlueZ powers down. Even a
forced process termination destroys the isolated key store with its namespace;
the underlying temporary directory contains no phone key. Raw reception then
resumes. Other Nest receivers and voice services continue independently.

## Enrollment protocol

For the receiver's existing topic root `ble_receivers/<receiver_id>`:

- Non-retained `enrollment/state`, every 15 seconds and on transitions:
  `schema:1`, `receiver_id`, verified `controller_address`, `boot_id`,
  `published_at_ms`, `supported`, fresh `command_token`, `status`, optional
  `session_id`, and fixed `error`. Status is `idle`, `advertising`, `pairing`,
  `captured` or `error`. Terminal status returns to idle after actual cleanup.
- Non-retained `set/enrollment` start:
  `schema:1`, current `command_token`, random 32 hex character `session_id`, `action:start`,
  `duration_s:120`, base64 `reply_public_key`, friendly `name`, and
  `published_at_ms`. Commands older than 15 seconds, more than 2 seconds future,
  retained commands and reused session IDs are rejected. Cancel carries the
  same session ID/token, `action:cancel` and a fresh timestamp.
- Non-retained `enrollment/result`:
  `schema:1`, `receiver_id`, `boot_id`, `session_id`, base64 `ciphertext`.
  This is PyNaCl/libsodium `SealedBox` for HA's ephemeral public key. Its inner
  JSON contains those same identifiers, `controller_address`, `irk` (32 hexadecimal characters),
  `irk_byte_order:bluetooth-data-tools`, `paired_address`, `address_type`, and
  `paired_at_ms`. HA's ephemeral private key stays in RAM. Neither an IRK nor an
  account/password is placed in the browser, public status, plaintext broker
  messages or logs.

BlueZ's bond key byte order is reversed once for the library representation.
The [Linux SMP `ah` public test vector](https://github.com/torvalds/linux/blob/v6.12/net/bluetooth/smp.c) and the real `bluetooth-data-tools`
resolver verify this boundary; no local address-resolution algorithm is used.

Fixed errors include `invalid_request`, `unsupported_hardware`,
`controller_mismatch`, `controller_unavailable`, `ownership_failed`,
`bond_store_unavailable`, `existing_bond`, `invalid_identity_key`,
`paired_without_identity_key`, `timeout`, `cancelled`, `enrollment_failed`,
`transport_unavailable` and `namespace_unavailable`. Error/exception strings,
raw D-Bus payloads and bond contents are not logged.

## Rollback

Stop/disable only `google-wifi-enrollment`, wait for its owned lease/children to
end, then restore the previous collector source and restart only that collector.
Retain all receiver/voice/broker configuration and saved enabled state. Extra
support packages may remain inactive; package removal is a separate reviewed
operation. No controller firmware, Nest firmware or network change is involved.

Focused offline checks use the existing HA test environment plus the pinned
receiver `dbus_next` runtime on `PYTHONPATH`:

```sh
PYTHONPATH=<verified-dbus-next-runtime>:tools/ble_receiver \
  python3 -m unittest discover -s tests -p test_bluez_phone_enroller.py -v
```
