"""Independent singleton ownership for approved Bluetooth beacon entities."""

from __future__ import annotations

import asyncio

from homeassistant.config_entries import SOURCE_IMPORT
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import DOMAIN

ROLE = "beacons"
UNIQUE_ID = "bluetooth_beacons"
TITLE = "Bluetooth beacons"
PLATFORMS = ["sensor", "binary_sensor", "device_tracker"]


def is_beacon_manager(entry):
    return entry.data.get("entry_role") == ROLE


def shared_entry(hass):
    return next((entry for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
                 if is_beacon_manager(entry)), None)


async def async_ensure_shared_entry(hass):
    """Create through the normal flow once; never enable a user-disabled entry."""
    lock = hass.data.setdefault(f"{DOMAIN}_beacon_entry_lock", asyncio.Lock())
    async with lock:
        if entry := shared_entry(hass):
            return entry
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_IMPORT}, data={"entry_role": ROLE},
        )
        entry = shared_entry(hass)
        if entry is None and result.get("type") == "create_entry":
            entry = result.get("result")
        if entry is None:
            raise HomeAssistantError("Bluetooth beacons could not be set up. Review its Plumage integration entry.")
        return entry


@callback
def migrate_registry(hass, entry, manager):
    """Move entity ownership before device ownership; never recreate IDs."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    moved_entities = 0
    for entity in list(entities.entities.values()):
        if (entity.platform != DOMAIN or not (entity.unique_id or "").startswith("beacon_observation:")
                or entity.config_entry_id == entry.entry_id):
            continue
        # Explicit user/integration disables are retained by the registry. Derived
        # old-owner disables are recomputed against the independent owner.
        entities.async_update_entity(entity.entity_id, config_entry_id=entry.entry_id, config_subentry_id=None)
        moved_entities += 1

    moved_devices = 0
    for approval in manager.approved.values():
        if approval.get("kind") not in ("broadcast", "private_ble"):
            continue  # Native iBeacon Tracker keeps its own physical device.
        identifier = (DOMAIN, manager.monitor_identifier(approval))
        device = devices.async_get_device(identifiers={identifier})
        if device is None:
            # This is an already user-approved monitor whose former receiver
            # owner was deleted; restore the same scoped registry identity.
            devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={identifier},
                                        name=approval.get("name") or approval.get("type_label") or "Bluetooth beacon",
                                        model="Private Bluetooth phone" if approval.get("kind") == "private_ble" else "Observed advertiser address")
            continue
        if getattr(device, "config_entry_id", None) != entry.entry_id:
            devices.async_update_device(device.id, new_config_entry_id=entry.entry_id, new_config_subentry_id=None)
            moved_devices += 1
    return {"moved_entities": moved_entities, "moved_devices": moved_devices}


class SharedBeacons:
    """Tag management is shared; radio commands still require a physical source."""

    source = None
    can_command = False
    state = {}

    def __init__(self, manager, entry):
        self.manager, self.entry = manager, entry

    def view(self):
        return self.manager.view()

    def require_command(self, **_kwargs):
        raise HomeAssistantError("Choose a physical receiver for that radio command.")

    async def async_command(self, **_kwargs):
        self.require_command()


class BeaconService:
    def __init__(self, hass, entry):
        from .beacons import _manager

        self.hass, self.entry = hass, entry
        self.manager = _manager(hass)
        self.beacons = SharedBeacons(self.manager, entry)
        self.version = ""
        self.migration = {}

    async def async_start(self):
        await self.manager.async_load()
        self.manager.service_entry = self.entry
        self.migration = migrate_registry(self.hass, self.entry, self.manager)
        self.version = str((await async_get_integration(self.hass, DOMAIN)).version or "")

    @callback
    def async_stop(self):
        if self.manager.service_entry is self.entry:
            self.manager.phone_enrollment.stop()
            self.manager.greetings.stop()
            self.manager.service_entry = None
