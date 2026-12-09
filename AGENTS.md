# Repository Guidelines

## Product and source layout

Plumage is the Home Assistant companion for Nest thermostats running Thaw. The
installable product is `custom_components/plumage`, including the Python
integration, `frontend/plumage-panel.js`, `frontend/plumage-schedule-card.js`,
shared artwork, fonts and brand assets. These ship as one release.

- `README.md` explains the product, fork, installation, versions and credits.
- `docs/PLUMAGE.md` documents configuration, migration, MQTT and compatibility.
- `CHANGELOG.md` records Plumage releases and material behavior changes.
- `migrate_config.py` migrates Fledge configuration while preserving IDs/options.
- `tests/` contains integration and frontend checks.
- `custom_components/plumage/manifest.json` is the single Plumage version source.
- `.github/workflows/checks.yml` checks Python, JSON and JavaScript syntax.
- `.github/workflows/apps.yml` packages only the Plumage integration release.

Historical Fledge Rust crates, firmware, loaders, tooling and notices remain for
provenance. Current firmware work belongs in
[Thaw](https://github.com/booyasatoshi/thaw), not this integration repository.
Do not build or publish thermostat firmware as part of a Plumage release.
Generated outputs belong in ignored `build/`, `target/`, `dist/` or `.work/`.

## Implementation and verification

Follow existing Python and JavaScript style and avoid unrelated formatting.
Keep physical firmware capabilities separate from Home Assistant previews.
Only report device addresses, firmware versions and paired sensors supported by
actual registry or telemetry evidence. Missing reports are not proof of absence.
Preserve existing configuration entries, selected entities, names and settings.

Update the README, detailed documentation and changelog when behavior changes.
The integration, sidebar and schedule card share the manifest version; firmware
and protocol versions remain separate, clearly labeled components.

Run the checks appropriate to the change, subject to the user's explicit
instructions. The JavaScript modules require no build step:

```sh
python3 -m compileall -q custom_components/plumage migrate_config.py
node --check custom_components/plumage/frontend/plumage-panel.js
node --check custom_components/plumage/frontend/plumage-schedule-card.js
```

For integration tests, use a supported Python environment with
`requirements_test.txt`. Firmware and physical-device verification must be
reported separately from integration validation; never imply either occurred
without evidence.

## Branches, commits and pull requests

Use `feature/<short-name>` or `bugfix/<short-name>` branches. Preserve other
chats' changes and use an isolated checkout when they are editing this repository.
Update a branch with `git rebase origin/main`, rather than merging main into it.
Stage explicit paths so unrelated local files are not included.

Commit subjects and PR titles use `subsys: lowercase imperative summary`, fit
in 72 columns and have no trailing period. Use `homeassistant:` for integration
changes, `docs:` for documentation and `ci:` for release/workflow changes. Use
neutral product language with no assistant, model or tool attribution.

Keep one logical change per commit. PR descriptions explain the resulting
behavior and relevant validation in one or two sentences. Squash-merge PRs
once required checks are green. Preserve upstream copyright and license notices.

## Releases and security

Bump only the integration manifest for the Plumage package version and add a
changelog entry. Publish a matching `vX.Y.Z` tag; the release workflow validates
it and uploads `plumage.zip` and `SHA256SUMS`. HACS installs that same archive.

Keep firmware dumps, signing keys, credentials, pairing data, private device
configuration and logs out of Git. Do not change live thermostat firmware or
configuration unless the user explicitly authorizes that action. Never disclose
an undisclosed vulnerability in a public issue, PR or commit.
