# Device privacy and connections

Research reviewed December 10, 2026. Local control, saved credentials and
network isolation are separate properties. Plumage's Device tab makes missing
privacy evidence visible rather than interpreting missing reports as safety.

## What the Device card can establish today

Plumage controls the Nest through the configured MQTT connection. Current
firmware does not publish a privacy inventory or outbound connection history.
The card therefore shows:

| Item | Current disclosure |
| --- | --- |
| Control connection | Home Assistant over local MQTT |
| Google/Nest device credentials | Not reported by firmware |
| Google account connection | Not checked |
| Outbound traffic | Not measured |
| Internet blocking | Not reported by firmware |

An online device, working local controls, an empty physical-sensor roster or
successful firmware update cannot establish any of the missing privacy facts.
An integration update does not inspect or erase credentials, contact Google,
change account associations, install firewall rules or update Thaw.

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

## Verified reporting needs a Thaw capability

A future sanitized report should include the effective native service
destination, credential presence by category, requested and effective network
policy, configured time/update/check destinations, report age and boot identity.
Credentials, account identifiers, sensor keys and secret-bearing URLs must
never be sent in that report.

Traffic observations should identify destination, protocol, process or other
attribution, allowed or blocked attempts, actual timestamps and the observation
window. Unknown destinations and stale or unavailable monitoring remain
visible. A short quiet capture supports only a bounded statement such as
“No vendor connections observed during this interval.” Missing telemetry must
never become a zero count. Encrypted packet metadata does not reveal payload
contents, and blocked attempts do not establish successful data delivery.

The presentation can ship in Plumage independently. Ongoing on-device
inventory, privacy telemetry and device-side enforcement require a subsequent
Thaw update; they are separate from unrelated firmware deployments.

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
