# Repository Guidelines

## Product and source layout

Plumage is the Home Assistant companion for Nest thermostats running Thaw. The
installable product is `custom_components/plumage`, including the Python
integration, `frontend/plumage-panel.js`, `frontend/plumage-schedule-card.js`,
shared artwork, fonts and brand assets. These ship as one release.

- `README.md` explains the product, purpose, installation, versions and credits.
- `docs/PLUMAGE.md` documents configuration, MQTT and compatibility.
- `docs/ARCHITECTURE.md` explains the integration/firmware boundary.
- `docs/CHANGE_HISTORY.md` records material project changes.
- `assets/README.md` indexes all shipped visuals and metadata.
- `CHANGELOG.md` records Plumage releases and material behavior changes.
- `migrate_config.py` accepts an explicit source domain and preserves IDs/options.
- `tests/` contains integration and frontend checks.
- `custom_components/plumage/manifest.json` is the single Plumage version source.
- `.github/workflows/checks.yml` checks Python, JSON and JavaScript syntax.
- `.github/workflows/release.yml` packages only the Plumage integration release.

This is an integration-only repository. Firmware, USB loaders, recovery apps,
native renderers and firmware build tooling belong in
[Thaw](https://github.com/booyasatoshi/thaw). Do not reintroduce them or publish
thermostat firmware from a Plumage release. The root `assets` folder indexes
assets that remain installed with the component. Generated outputs belong in
ignored `dist/` or `.work/` directories.

## Implementation and verification

Follow existing Python and JavaScript style and avoid unrelated formatting.
Keep physical firmware capabilities separate from Home Assistant previews.
Product lineage and named upstream credits belong in README.md; retain required
copyright/license notices beside third-party assets. Use Plumage identifiers for
runtime code and normalize eligible legacy data structurally during migration.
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
it and uploads `plumage.zip`, `plumage-artwork.zip`,
`component-files.sha256` and `SHA256SUMS`. HACS installs `plumage.zip`. Deploy
the published immutable component archive and verify its per-file hashes; do
not deploy later uncommitted browser files as if they were the same release.

Keep firmware dumps, signing keys, credentials, pairing data, private device
configuration and logs out of Git. Do not change live thermostat firmware or
configuration unless the user explicitly authorizes that action. Never disclose
an undisclosed vulnerability in a public issue, PR or commit.
