"""Explicit Person assignments and receiver-local, measured approach greetings."""

from __future__ import annotations

import json
import math
import re
import time
from uuid import uuid4

from homeassistant.components import mqtt
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

DWELL_SECONDS = 3
DEPARTURE_SECONDS = 5
COOLDOWN_SECONDS = 300
FRESH_SECONDS = 5
EXIT_MULTIPLIER = 1.5
MAX_ASSIGNMENTS = 128
MAX_VISITS = 128
_PERSON = re.compile(r"person\.[a-z0-9_]{1,120}\Z")


def _name(value, maximum=40):
    return "".join(char for char in str(value or "") if char.isprintable()).strip()[:maximum]


def greeting_text(name, hour):
    daypart = "morning" if 5 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening"
    return f"Good {daypart}, {_name(name)}."


class Proximity:
    """Dwell only on distinct actual samples; silence cannot rearm a visit."""

    def __init__(self):
        self.visits = {}

    def advance(self, person, source, *, near, far, observed, now, wall, generation):
        index = person, source
        if not 0 <= now - observed <= FRESH_SECONDS:
            return False, False
        if index not in self.visits and len(self.visits) >= MAX_VISITS:
            removable = [key for key, visit in self.visits.items() if not visit["latched"]
                         and visit.get("delivery") != "pending"
                         and (visit["last_requested"] is None or wall - visit["last_requested"] >= COOLDOWN_SECONDS)
                         and now - visit.get("last", float("-inf")) > FRESH_SECONDS]
            if not removable:
                return False, False
            self.visits.pop(min(removable, key=lambda key: self.visits[key].get("last", float("-inf"))))
        visit = self.visits.setdefault(index, {"latched": False, "last_requested": None})
        if observed <= visit.get("last", -1):
            return False, False
        if visit.get("generation") != generation or observed - visit.get("last", observed) > FRESH_SECONDS:
            visit.update(near_since=None, near_count=0, far_since=None, far_count=0)
        visit.update(last=observed, generation=generation)
        changed = False
        if near:
            visit.update(far_since=None, far_count=0)
            if visit["latched"]:
                visit["status"] = "inside"
                return False, changed
            if visit["last_requested"] is not None and wall - visit["last_requested"] < COOLDOWN_SECONDS:
                visit.update(status="cooldown", near_since=None, near_count=0)
                return False, changed
            if visit.get("near_since") is None:
                visit.update(near_since=observed, near_count=0)
            visit["near_count"] += 1
            visit["status"] = "near"
            if visit["near_count"] >= 3 and observed - visit["near_since"] >= DWELL_SECONDS:
                visit.update(latched=True, last_requested=wall, status="inside", delivery="pending")
                return True, True
        else:
            visit.update(near_since=None, near_count=0)
            if far:
                if visit.get("far_since") is None:
                    visit.update(far_since=observed, far_count=0)
                visit["far_count"] += 1
                visit["status"] = "away"
                if visit["far_count"] >= 3 and observed - visit["far_since"] >= DEPARTURE_SECONDS and visit["latched"]:
                    visit["latched"] = False
                    changed = True
            else:
                visit.update(far_since=None, far_count=0, status="awaiting_distance")
        return False, changed

    def reset_dwell(self):
        for visit in self.visits.values():
            for name in ("near_since", "near_count", "far_since", "far_count", "last", "generation", "status"):
                visit.pop(name, None)


class BeaconGreetings:
    def __init__(self, manager):
        self.manager, self.hass = manager, manager.hass
        self.assignments = {}
        self.proximity = Proximity()
        self._measurements = {}
        self._tasks = set()

    def load(self, saved, approved, wall):
        if not isinstance(saved, dict):
            return
        assignments = saved.get("assignments", {})
        if isinstance(assignments, dict):
            for key, value in list(assignments.items())[:MAX_ASSIGNMENTS]:
                if key in approved and self._valid(value):
                    self.assignments[key] = {name: value[name] for name in ("person_entity_id", "greeting_enabled", "proximity_m", "greeting_name")}
        visits = saved.get("visits", [])
        people = {value["person_entity_id"] for value in self.assignments.values()}
        if isinstance(visits, list):
            for row in visits[:MAX_VISITS]:
                if (isinstance(row, dict) and row.get("person_entity_id") in people
                        and isinstance(row.get("source_id"), str) and 0 < len(row["source_id"]) <= 160
                        and type(row.get("latched")) is bool
                        and type(row.get("last_requested")) in (int, float)
                        and math.isfinite(row["last_requested"]) and 1_577_836_800 <= row["last_requested"] <= wall + 2):
                    self.proximity.visits[(row["person_entity_id"], row["source_id"])] = {
                        "latched": row["latched"], "last_requested": row["last_requested"]}

    @staticmethod
    def _valid(value):
        return (isinstance(value, dict) and isinstance(value.get("person_entity_id"), str)
                and _PERSON.fullmatch(value["person_entity_id"]) and type(value.get("greeting_enabled")) is bool
                and type(value.get("proximity_m")) in (int, float) and math.isfinite(value["proximity_m"])
                and 0.25 <= value["proximity_m"] <= 3 and isinstance(value.get("greeting_name"), str)
                and len(value["greeting_name"]) <= 40 and _name(value["greeting_name"]) == value["greeting_name"])

    def _person(self, entity_id):
        states = getattr(self.hass, "states", None)
        return states.get(entity_id) if states and entity_id else None

    async def async_assign(self, key, person_entity_id, *, greeting_enabled=False, proximity_m=1.0, greeting_name=""):
        self.manager.owner_entry()
        if key not in self.manager.approved:
            raise HomeAssistantError("Add this beacon to Home Assistant before assigning a person.")
        previous = self.assignments.get(key)
        if person_entity_id is None:
            self.assignments.pop(key, None)
        else:
            if not isinstance(greeting_name, str) or len(greeting_name.strip()) > 40:
                raise HomeAssistantError("Use a greeting name of forty characters or fewer.")
            value = {"person_entity_id": person_entity_id, "greeting_enabled": greeting_enabled,
                     "proximity_m": proximity_m, "greeting_name": _name(greeting_name)}
            if not self._valid(value) or self._person(person_entity_id) is None:
                raise HomeAssistantError("Choose an existing Home Assistant person and a greeting distance between 0.25 and 3 metres.")
            if key not in self.assignments and len(self.assignments) >= MAX_ASSIGNMENTS:
                raise HomeAssistantError("Remove an existing person assignment before adding another.")
            self.assignments[key] = value
        self._measurements.pop(key, None)
        self.proximity.reset_dwell()
        try:
            await self.manager._store.async_save(self.manager._data_to_save())
        except Exception:
            if previous is None:
                self.assignments.pop(key, None)
            else:
                self.assignments[key] = previous
            raise HomeAssistantError("The person assignment could not be saved. Try again after checking the integration status.") from None
        return self.assignment_view(key)

    def forget(self, key):
        self.assignments.pop(key, None)
        self._measurements.pop(key, None)

    def serialize(self):
        people = {value["person_entity_id"] for value in self.assignments.values()}
        return {"assignments": {key: dict(value) for key, value in self.assignments.items()},
                "visits": [{"person_entity_id": person, "source_id": source, "latched": visit["latched"],
                            "last_requested": visit["last_requested"]}
                           for (person, source), visit in self.proximity.visits.items()
                           if person in people and visit["last_requested"] is not None][:MAX_VISITS]}

    def metadata(self):
        states = getattr(self.hass, "states", None)
        persons = sorted(({"entity_id": state.entity_id, "name": _name(state.name, 72)}
                          for state in states.async_all("person")), key=lambda value: value["name"]) if states else []
        return {"persons": persons, "threshold_min_m": 0.25, "threshold_max_m": 3,
                "dwell_s": DWELL_SECONDS, "rearm_distance_multiplier": EXIT_MULTIPLIER,
                "rearm_dwell_s": DEPARTURE_SECONDS, "cooldown_s": COOLDOWN_SECONDS}

    def _distance(self, key, receiver, sample, factory, now):
        references = [record for record in self.manager.calibrations.records.values()
                      if record["key"] == key and record["source_id"] == receiver.source_id
                      and record["rssi_source"] == receiver.rssi_source]
        for record in sorted(references, key=lambda value: value["created_at"], reverse=True):
            result = self.manager.calibrations.estimate(record, sample, receiver, now,
                        self.manager.calibrations.identity_addresses.get(key))
            if result:
                return result
        if (factory and type(factory.get("distance_m")) in (int, float) and math.isfinite(factory["distance_m"])
                and factory["distance_m"] >= 0 and factory.get("distance_method") == "ibeacon_ble_advertised_1m_calibration"):
            return {"distance_m": factory["distance_m"], "method": factory["distance_method"], "quality": factory["distance_quality"]}
        return None

    def observe(self, key, receiver, item, observed, factory):
        assignment = self.assignments.get(key)
        entry = self.manager.service_entry
        now, wall = time.monotonic(), time.time()
        if (not assignment or not assignment["greeting_enabled"] or self._person(assignment["person_entity_id"]) is None
                or receiver.generic or not receiver.operating or not receiver.can_command
                or not getattr(receiver, "greeting_supported", False) or entry is None or entry.disabled_by is not None
                or not 0 <= now - observed <= FRESH_SECONDS):
            return
        sample = self.manager.observations.records.get((key, item["address"], receiver.source_id))
        if (sample is None or sample.get("observed_mono") != observed
                or sample.get("generation") != receiver._generation):
            return
        distance = self._distance(key, receiver, sample, factory, now)
        self._measurements.setdefault(key, {})[receiver.source_id] = {
            "observed": observed, "generation": receiver._generation, "distance": distance}
        person = assignment["person_entity_id"]
        rows = []
        for selected, settings in self.assignments.items():
            if settings["person_entity_id"] != person or not settings["greeting_enabled"]:
                continue
            measurement = self._measurements.get(selected, {}).get(receiver.source_id)
            fresh = bool(measurement and measurement["generation"] == receiver._generation
                         and 0 <= now - measurement["observed"] <= FRESH_SECONDS)
            metres = measurement["distance"]["distance_m"] if fresh and measurement["distance"] else None
            rows.append((settings, metres))
        close = next((settings for settings, metres in rows if metres is not None and metres <= settings["proximity_m"]), None)
        far = bool(rows and all(metres is not None and metres >= settings["proximity_m"] * EXIT_MULTIPLIER for settings, metres in rows))
        send, changed = self.proximity.advance(person, receiver.source_id, near=close is not None, far=far,
                        observed=observed, now=now, wall=wall, generation=receiver._generation)
        if changed:
            if send:
                task = self.hass.async_create_task(self._send(person, receiver, close, observed, receiver._generation))
                self._tasks.add(task)
                task.add_done_callback(self._tasks.discard)
            else:
                self.manager._store.async_delay_save(self.manager._data_to_save, 1)

    async def _send(self, person, receiver, settings, observed, generation):
        visit = self.proximity.visits[(person, receiver.source_id)]
        try:
            await self.manager._store.async_save(self.manager._data_to_save())
            entry = self.manager.service_entry
            state = self._person(person)
            if (entry is None or entry.disabled_by is not None or receiver.generic or not receiver.operating
                    or not receiver.can_command or not receiver.greeting_supported or receiver._generation != generation
                    or state is None or not any(value is settings and value["greeting_enabled"] for value in self.assignments.values())
                    or not 0 <= time.monotonic() - observed <= FRESH_SECONDS):
                visit["delivery"] = "expired"
                return
            issued = int(time.time() * 1000)
            text = greeting_text(settings["greeting_name"] or state.name, dt_util.now().hour)
            await mqtt.async_publish(self.hass, f"{receiver.base}/set/greeting", json.dumps({
                "schema": 1, "id": uuid4().hex, "text": text, "issued_at_ms": issued, "expires_at_ms": issued + 8000,
            }, ensure_ascii=False), qos=1, retain=False)
            visit["delivery"] = "requested"
        except Exception:
            visit["delivery"] = "failed"

    def assignment_view(self, key):
        settings = self.assignments.get(key, {"person_entity_id": None, "greeting_enabled": False,
                                             "proximity_m": 1.0, "greeting_name": ""})
        person = self._person(settings["person_entity_id"])
        now = time.monotonic()
        receivers = []
        for receiver in self.manager.receivers.values():
            if receiver.generic:
                continue
            measurement = self._measurements.get(key, {}).get(receiver.source_id)
            fresh = bool(receiver.operating and measurement and measurement["generation"] == receiver._generation
                         and 0 <= now - measurement["observed"] <= FRESH_SECONDS)
            distance = measurement["distance"] if fresh else None
            visit = self.proximity.visits.get((settings["person_entity_id"], receiver.source_id), {})
            reference = any(record["key"] == key and record["source_id"] == receiver.source_id
                            and record["rssi_source"] == receiver.rssi_source for record in self.manager.calibrations.records.values())
            factory_possible = self.manager.approved.get(key, {}).get("kind") != "private_ble" and self.manager.approved.get(key, {}).get("identity") is not None
            status = ("unsupported" if not getattr(receiver, "greeting_supported", False) else "offline" if not receiver.operating else
                      "needs_calibration" if not reference and not factory_possible else
                      visit.get("status", "ready") if distance else "awaiting_distance")
            receivers.append({"source_id": receiver.source_id, "title": receiver.entry.title,
                              "supported": getattr(receiver, "greeting_supported", False), "status": status,
                              "distance_m": distance["distance_m"] if distance else None,
                              "method": distance.get("method") if distance else None,
                              "quality": distance.get("quality") if distance else None,
                              "last_requested": visit.get("last_requested"), "delivery": visit.get("delivery")})
        status = ("unassigned" if settings["person_entity_id"] is None else "missing_person" if person is None else
                  "disabled" if not settings["greeting_enabled"] else
                  "ready" if any(row["distance_m"] is not None for row in receivers) else "awaiting_distance")
        return {**settings, "person_name": _name(person.name, 72) if person else None, "status": status, "receivers": receivers}

    def stop(self):
        self._measurements.clear()
        self.proximity.reset_dwell()
        for task in tuple(self._tasks):
            task.cancel()
