"""Preserve user settings and identifiers while renaming the integration."""

import copy
import json

from migrate_config import apply, migrate_registries, plan


def documents():
    return {
        "core.config_entries": {
            "data": {
                "entries": [
                    {
                        "entry_id": "entry-one",
                        "domain": "source_companion",
                        "data": {"serial": "TEST"},
                        "options": {
                            "entities": ["light.kitchen", "source_companion_face.weather"],
                            "names": {"light.kitchen": "Kitchen"},
                            "wake": "chooser",
                        },
                    },
                    {"entry_id": "mqtt-entry", "domain": "mqtt", "data": {"broker": "local"}},
                ]
            },
        },
        "core.entity_registry": {
            "data": {
                "entities": [
                    {
                        "entity_id": "switch.nest_keep_screen_on",
                        "unique_id": "TEST_keep_screen_on",
                        "platform": "source_companion",
                        "config_entry_id": "entry-one",
                        "options": {"restore": True},
                    }
                ]
            }
        },
        "core.device_registry": {
            "data": {
                "devices": [
                    {
                        "id": "device-one",
                        "identifiers": [["source_companion", "TEST"]],
                        "manufacturer": "Source_Companion",
                        "name_by_user": "Bedroom controls",
                    }
                ]
            }
        },
    }


def test_registry_migration_keeps_ids_options_and_user_names():
    original = documents()
    saved = copy.deepcopy(original)
    migrated, entries = migrate_registries(original, "source_companion")
    assert original == saved, "planning never edits its input"
    assert entries == ["entry-one"]
    before = original["core.config_entries"]["data"]["entries"][0]
    after = migrated["core.config_entries"]["data"]["entries"][0]
    assert after == {**before, "domain": "plumage"}
    entity = migrated["core.entity_registry"]["data"]["entities"][0]
    assert entity == {**original["core.entity_registry"]["data"]["entities"][0], "platform": "plumage"}
    device = migrated["core.device_registry"]["data"]["devices"][0]
    assert device["id"] == "device-one" and device["name_by_user"] == "Bedroom controls"
    assert device["identifiers"] == [["plumage", "TEST"]]
    again, entries = migrate_registries(migrated, "source_companion")
    assert not entries and again == migrated


def test_offline_migration_preserves_helpers_and_updates_service_references(tmp_path):
    storage = tmp_path / ".storage"
    storage.mkdir()
    for name, data in documents().items():
        (storage / name).write_text(json.dumps(data))
    (storage / "source_companion.versions").write_text(json.dumps({"key": "source_companion.versions", "data": {"TEST": "0.23.0"}}))
    restore = storage / "core.restore_state"
    helper = '[{"state":{"entity_id":"switch.nest_keep_screen_on","state":"on"}}]'
    restore.write_text(helper)
    automation = tmp_path / "automations.yaml"
    automation.write_text("action:\n  - action: source_companion.notify\n    data:\n      message: Hello\n")
    writes, removals, entries = plan(tmp_path, "source_companion")
    assert entries == ["entry-one"] and restore not in writes
    assert "source_companion.notify" in automation.read_text(), "planning is read-only"
    backup = apply(tmp_path, writes, removals)
    assert backup.is_dir()
    assert "plumage.notify" in automation.read_text()
    assert restore.read_text() == helper
    assert not (storage / "source_companion.versions").exists()
    assert json.loads((storage / "plumage.versions").read_text())["data"] == {"TEST": "0.23.0"}
    assert json.loads((backup / ".storage/core.config_entries").read_text())["data"]["entries"][0]["domain"] == "source_companion"
    assert plan(tmp_path, "source_companion") == ({}, [], []), "a second run makes no changes"
