# Device privacy and connections

Research reviewed December 10, 2026. Local control, saved credentials and
network isolation are separate properties. Plumage's Privacy tab makes missing
privacy evidence visible rather than interpreting missing reports as safety.

## What the Privacy tab reports

Thaw 1.7.0 supplies the optional schema-1 privacy capability. Thaw 1.8.0 adds
optional kernel-readiness, local socket endpoint and TCP listener evidence
without changing the schema number. Missing additions on older firmware remain
unknown or Not reported; they do not become zero, disabled or unsupported.
Plumage reads its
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
| Netfilter kernel support | Checked running-kernel configuration, independently of firewall rules |
| Local socket endpoints and TCP listeners | Separate bounded observations when reported by Thaw 1.8.0 or later |

A saved credential presence report contains no credential values, hashes, user
account identifiers or account-session tokens. Presence does not establish that
Google accepts the credentials or that the thermostat is linked to an account.
The feed sends no Google authentication or account-lookup request.

A socket peer does not establish who initiated a connection, whether a flow
completed, how many bytes passed, who owns the destination or what data was
sent. The report also cannot establish firewall allow/deny outcomes or that a
quiet moment represents zero network activity. Process attribution uses fixed
labels and is best effort; unknown ownership stays unknown.

## Reading the configuration details

All report sections start expanded in the **Privacy** tab, between Notifications
and Device. You can collapse a section while reading; live report updates keep
that choice for the selected Nest. Another Nest opens with all sections expanded.
Tables use the page’s vertical scroll and allow horizontal scrolling on narrow
screens.

**Vendor-name blocking** is an expandable summary. Its table lists only the
sanitized names present in the received report, with separate evidence for the
IPv4 `0.0.0.0` and IPv6 `::` sink entries. Found means that mapping was read
from `/etc/hosts`; Not found means the checked file lacked it; Unknown means
the evidence was not available. A conflicting mapping means the same name also
had a non-sink address. The report does not include that address or identify
which family conflicted. Complete coverage requires sink entries for all seven
names with no conflicts. None of these results is an effective connection-deny
verdict, and the sink addresses are not destination IP block lists.

The audited seven-name scope is `frontdoor.nest.com`, `home.nest.com`,
`www.nest.com`, `time.nest.com`, `tvd.nest.com`, `clients3.google.com` and
`embeddedassistant.googleapis.com`. The UI does not fill in missing rows from
this documented list. **Vendor-name blocking requested** instead reads the
saved setup option. It can differ from current host-file evidence; neither
field measures device or router firewall enforcement.

**Native registration** is the configured service-discovery destination used
by the native thermostat. **Thaw service origin** is the advertised service
address. **Thaw configured listener** is a configured server endpoint, not a
measurement that the socket is listening. A literal loopback address refers to
the Nest itself. A hostname alone does not establish its resolved route.
The sanitized destination contains only scheme, host and port; URL paths,
userinfo and query strings are omitted.

An HTTPS endpoint ending in `:443` does not identify Google or establish
traffic direction. The optional peer table shows the local endpoint on the
Nest separately from the peer. The optional listener table shows TCP listening
sockets separately. For example, Thaw can listen on `127.0.0.1:443`, while the
native thermostat has a client socket with another local port and
`127.0.0.1:443` as its peer. Process labels remain best-effort name matches.
Neither a listener nor a wildcard address establishes LAN or internet
reachability. The report does not enumerate UDP listeners.

**Google account association** remains `not_checked`. Device ID and secret
presence do not identify a Google user account, and the report contains no
Google account ID. The privacy feature performs no account lookup or
authentication check.

**Netfilter kernel support** is read from the running kernel's bounded
`/proc/config.gz` and cached once per monitoring session. A checked disabled
`CONFIG_NETFILTER` reports that Netfilter device rules are unsupported by that
kernel. Enabled or module support does not establish that rules exist or work;
the rules are not inspected. An unreadable or missing kernel configuration
leaves support unknown. IPv6 kernel support is reported independently. Effective
firewall enforcement remains Not measured and router policy remains Not
checked because it is not visible from this device. This disclosure does not
offer an internet-blocking control.

Three time configurations are distinct:

- **Thaw SNTP server** is Thaw's own configured time endpoint.
- **System time client (ntpd)** reads `server` and `pool` entries from
  `/etc/ntp.conf`.
- **Network manager (connmand) fallback time** reads `FallbackTimeservers`
  from the `[General]` section of `/etc/connman/main.conf`.

Each stock time source has its own read status. Missing means the file was not
found, unreadable means the read failed without a reported detailed cause,
malformed means the supported parser could not interpret it, and too large
means the report bound was exceeded. None means time synchronization is
disabled. A checked file with no matching entries differs from an unreadable
file. DHCP-supplied servers, current runtime server selection, whether a client
is running and successful time requests are outside this report.

**Connectivity-check URL scans** inspect recognized NUL-terminated Google and
Cloudflare URL strings in the native thermostat and network-manager binaries.
Each scan has its own source, status and timestamp, and is cached once per
monitoring session. The recognized URLs are
`http://clients3.google.com/generate_204` and
`http://cp.cloudflare.com/generate_204`. Finding a string does not establish
that a request was executed, data was sent or a response arrived. Not finding
one does not rule out other code paths or checks.

**Thaw release metadata server** is separate from an installation's package
server. The standard metadata URL is
`https://api.github.com/repos/booyasatoshi/thaw/releases/latest`; the report
retains its origin, not the path. Package selection and redirects can use
different endpoints, and a signed package may be delivered by local Home
Assistant. The privacy report does not contain package URLs or download
history. Home Assistant's own internet requests also remain separate from
requests originating on the Nest.

The host table, nested disclosures, focus and table scroll positions are kept
when the Privacy report refreshes. A privacy refresh waits for a pointer gesture
to finish before replacing its target.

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
Plumage displays at most 32 validated peers and, when supplied, 32 validated TCP
listeners. It reports device scan limits, listener omissions and additional
entries omitted by the consumer. Shared process-attribution counts cover both
peer and listener rows. Missing optional counters remain unknown. Missing
coverage cannot be interpreted as an empty result.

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
