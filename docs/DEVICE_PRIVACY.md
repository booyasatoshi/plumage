# Device privacy and connections

Research reviewed December 10, 2026. Local control, saved credentials and
network isolation are separate properties. Plumage's Device tab makes missing
privacy evidence visible rather than interpreting missing reports as safety.

## What the Device card reports

Thaw 1.7.0 supplies the optional schema-1 privacy capability. Plumage reads its
report over local MQTT and keeps configuration evidence separate from passive
socket observations. Older firmware shows Not reported instead of invented
results. Capability support and an actual received report are separate states.

| Item | Evidence and disclosure |
| --- | --- |
| Control connection | The configured local Home Assistant/MQTT control path |
| Saved vendor-device credentials | Present, absent or unknown, based on a checked native-settings presence report |
| Native service routing | The sanitized configured registration destination and local/non-local route |
| Requested vendor blocking | The recorded setup choice, separate from current host-file checks |
| Host-file blocking | IPv4/IPv6 sink coverage and conflicts for seven exact vendor names |
| Other configured services | Sanitized broker, time and release-check destinations |
| Socket observations | A bounded passive snapshot, its source, sample time and coverage |
| Google account association | Not checked |
| Firewall enforcement | Not measured |

A saved credential presence report contains no credential values, hashes, user
account identifiers or account-session tokens. Presence does not establish that
Google accepts the credentials or that the thermostat is linked to an account.
The feed sends no Google authentication or account-lookup request.

A socket peer does not establish who initiated a connection, whether a flow
completed, how many bytes passed, who owns the destination or what data was
sent. The report also cannot establish firewall allow/deny outcomes or that a
quiet moment represents zero network activity. Process attribution uses fixed
labels and is best effort; unknown ownership stays unknown.

## Report age and observation coverage

The producer samples approximately once per minute while running; it does not
keep the display or device awake to maintain that cadence. Plumage uses the
advertised 180-second stale threshold. It shows live receipt age separately
from device publication and sample time. Retained, stale, offline, invalid and
clock-unknown evidence stays labeled; a future or unset device clock cannot
make a report fresh. Boot identity and monotonic uptime order samples; duplicate
or out-of-order packets do not restore current status. After broker loss the
last record remains historical until a new advancing sample is received.
A changed boot identity is confirmed by two advancing samples before it is
shown as current. Unknown ordering stays explicit.

The passive source reads the current Linux network namespace's TCP/UDP tables
for both address families. The tables and process attribution are sampled
sequentially, rather than as one atomic packet capture. Coverage exposes
missing tables, denied reads, malformed rows, scan bounds and truncation.
Plumage displays at most 32 validated peers and explicitly reports additional
omitted entries. Missing coverage cannot be interpreted as an empty result.

Configuration and observations have different lifetimes. Native settings and
host-file checks are sampled again; recognized connectivity URLs in native
binaries are scanned once per monitor lifetime and retain their own checked
timestamp and sampling qualifier. The Device card is evidence to inspect,
not a claim of complete internet isolation.

An integration update does not erase credentials, change account associations,
install firewall rules or update Thaw.

## Published implementation facts

The audited Thaw source redirects the native thermostat's registration endpoint
from Nest's service to `https://127.0.0.1/entry`. Its service discovery returns
local transport, weather and upload destinations; uploaded native diagnostics
are accepted and discarded locally. The local sensor-key endpoint only serves
already-known keys and has no upstream Google lookup fallback.
[Setup redirection](https://github.com/booyasatoshi/thaw/blob/f17b263aab401764bb67a775f1949f9a49577bf3/crates/unfr0zen-core/src/nestlocal.rs#L305),
[local service routes](https://github.com/booyasatoshi/thaw/blob/f17b263aab401764bb67a775f1949f9a49577bf3/crates/nestlocal/src/cloud/mod.rs#L249).

Setup preserves native settings, including pre-existing device authentication
material. This is distinct from a Google user login, OAuth token or account
password. Retained credentials establish potential authentication material;
their presence alone does not establish a current account association,
successful authentication or outbound delivery.
[Google user authorization flow](https://developers.google.com/nest/device-access/authorize).

The optional `block_cloud` setup feature writes seven exact names into
`/etc/hosts` for IPv4 and IPv6. It changes the recognized Google connectivity
check to Cloudflare. It is a finite resolver block, not a whole-device
internet-deny policy. Additional names, literal or cached addresses, alternate
resolution paths and other native processes need independent coverage. This
feature defaults off for a new default setup; an existing installation may
retain an earlier explicit choice. Neither default proves a device's current
effective configuration.
[Block implementation](https://github.com/booyasatoshi/thaw/blob/f17b263aab401764bb67a775f1949f9a49577bf3/crates/unfr0zen-core/src/setup.rs#L434),
[upstream option documentation](https://unfr0zen.com/integrations/#other-options).

Other outbound services are separate. The released daemon defaults to
`pool.ntp.org` for time and periodically checks GitHub for Thaw releases.
An explicit installation downloads its chosen package URL, which can be a
local server. Home Assistant's own weather-provider traffic is separate from
traffic originating at the Nest.
[Clock implementation](https://github.com/booyasatoshi/thaw/blob/f17b263aab401764bb67a775f1949f9a49577bf3/crates/nestlocal/src/system/clock.rs#L21),
[release checking](https://github.com/booyasatoshi/thaw/blob/f17b263aab401764bb67a775f1949f9a49577bf3/crates/nestlocal/src/update/mod.rs#L349).

Google documents that a stock thermostat can retain Wi-Fi and send data to
Google after account deletion. This describes stock behavior; it is not a
measurement of a Thaw-modified Nest. Account removal alone is therefore
insufficient evidence of network isolation.
[Google Home and Nest Privacy Hub](https://support.google.com/googlehome/answer/9415830?hl=en).

## Report boundaries

The producer advertises `privacy_report` with schema 1, topic suffix `privacy`,
a 60-second interval and a 180-second stale threshold. Plumage subscribes
read-only to the retained report and device availability. Its parser accepts
at most 64 KiB, copies known fields and value types only, and validates endpoint
hostnames, IP addresses, ports, enums and bounded counters. Arbitrary errors,
unknown keys, process command lines and credential-bearing fields are discarded.

Configured resolver blocking, recorded intent and effective whole-device
network enforcement remain separate. The current report does not measure
firewall rules or router enforcement. Packet-level measurements or reviewed
router policy would be additional evidence with their own observation scope.

## Enforcing local operation

For strict local operation, use an effective whole-device outbound policy
covering IPv4 and IPv6, allowing only necessary local infrastructure and
explicit application endpoints. Provide local time and signed package delivery,
and disable or replace unnecessary internet checks. A verified router policy
can enforce this without replacing thermostat firmware; device-side rules
need confirmed kernel support, correct startup ordering and visible failures.
A hostname list remains useful supplementary protection.

Credential removal is a separate operation from blocking traffic. First
inventory the relevant device credentials and their dependencies. Preserve
Wi-Fi, MQTT, physical sensor encryption keys, factory hardware identity and
local HTTPS material. A generic factory reset or indiscriminate settings-file
deletion is not a reviewed privacy migration.

No credential deletion, account action, network-policy change or authenticated
Google request is performed by this disclosure feature.
