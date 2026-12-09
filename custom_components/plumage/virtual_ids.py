"""Move saved virtual card references to Plumage's current identifiers.

Identify virtual objects by their saved settings rather than an old product
name. Real Home Assistant entity IDs always keep their existing identity.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .const import (
    CONF_ENTITIES, CONF_FACES, CONF_LIMITS, CONF_NAMES, CONF_ROOMS,
    CONF_WAKE_DEVICE, FACE_DOMAIN, FOCUS_DOMAIN, OWN_LIMITS,
)


def migrate(
    options: Mapping[str, Any],
    is_real_entity: Callable[[str], bool],
    entity_domains: set[str],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Return migrated options and exact old-to-new virtual references.

    Faces have explicit settings keyed by their virtual ID. Focus is a
    pseudoentity in a domain not used by HA. Default-only cards may not have
    their own settings mapping yet. The
    thermostat's limit/room key is only interpreted in those two mappings.
    """
    replacements: dict[str, str] = {}
    for old in (options.get(CONF_FACES) or {}):
        if not isinstance(old, str) or "." not in old or is_real_entity(old):
            continue
        domain, _, key = old.partition(".")
        if domain in entity_domains or not key:
            continue
        new = f"{FACE_DOMAIN}.{key}"
        if old != new:
            replacements[old] = new

    references = list(options.get(CONF_ENTITIES) or [])
    if options.get(CONF_WAKE_DEVICE):
        references.append(options[CONF_WAKE_DEVICE])
    for section in (CONF_NAMES, CONF_FACES, CONF_LIMITS, CONF_ROOMS):
        references.extend(options.get(section) or {})
    for old in references:
        if not isinstance(old, str):
            continue
        domain, dot, key = old.partition(".")
        if not dot or not key or domain in entity_domains or is_real_entity(old):
            continue
        if domain.endswith("_focus") and key == "focus":
            new = f"{FOCUS_DOMAIN}.focus"
        elif domain.endswith("_face"):
            new = f"{FACE_DOMAIN}.{key}"
        else:
            continue
        if old != new and old not in replacements:
            replacements[old] = new

    for section in (CONF_LIMITS, CONF_ROOMS):
        for old in (options.get(section) or {}):
            if (
                isinstance(old, str)
                and old.startswith("climate.")
                and old.partition(".")[2].endswith("_own_card")
                and not is_real_entity(old)
                and old != OWN_LIMITS
            ):
                replacements[old] = OWN_LIMITS

    def rewrite(value: Any) -> Any:
        if isinstance(value, str):
            return replacements.get(value, value)
        if isinstance(value, Mapping):
            changed = {}
            for key, child in value.items():
                destination = replacements.get(key, key) if isinstance(key, str) else key
                if destination in changed:
                    raise ValueError("Saved virtual card IDs would collide during migration")
                changed[destination] = rewrite(child)
            return changed
        if isinstance(value, list):
            return [rewrite(child) for child in value]
        if isinstance(value, tuple):
            return tuple(rewrite(child) for child in value)
        return value

    return rewrite(dict(options)), replacements
