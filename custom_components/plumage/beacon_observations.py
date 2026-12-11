"""Bounded approved-beacon measurements, separate from HA presence tracking."""

from __future__ import annotations

import math

CURRENT_SECONDS = 15
MAX_MEASUREMENTS = 128


class SignalChange:
    """Qualify sustained same-receiver RF changes, without asserting motion."""

    def __init__(self, rssi, observed):
        self.started = self.last = observed
        self.count = 1
        self.smoothed = self.baseline = float(rssi)
        self.known = False
        self.pending = self.calm = 0
        self.direction = 0
        self.pending_since = self.active_since = self.active_until = None
        self.event_at = None

    def update(self, rssi, observed, wall):
        self.last = observed
        self.count += 1
        self.smoothed += 0.35 * (rssi - self.smoothed)
        if not self.known:
            self.baseline = self.smoothed
            self.known = self.count >= 5 and observed - self.started >= 4
            return
        if self.active_until is not None and observed >= self.active_until:
            self.baseline = self.smoothed
            self.active_since = self.active_until = None
            self.pending = self.calm = 0
        delta = self.smoothed - self.baseline
        if self.active_until is not None:
            self.calm = self.calm + 1 if abs(delta) <= 6 else 0
            if self.calm >= 3 and observed - self.active_since >= 10:
                self.active_since = self.active_until = None
                self.baseline = self.smoothed
            return
        if abs(delta) >= 12:
            direction = 1 if delta > 0 else -1
            if direction != self.direction or not self.pending:
                self.pending = 0
                self.pending_since = observed
            self.direction = direction
            self.pending += 1
            if self.pending >= 3 and observed - self.pending_since >= 2:
                self.active_since, self.active_until = observed, observed + 30
                self.event_at = wall
                self.calm = 0
        else:
            self.pending = 0
            if abs(delta) <= 6:
                self.baseline += 0.05 * delta

    def view(self, now, wall):
        active = self.active_until is not None and now < self.active_until
        return {"state": "detected" if active else "steady", "active": active,
                "delta_db": round(self.smoothed - self.baseline, 1), "observed_at": self.event_at,
                "expires_at": wall + min(CURRENT_SECONDS - (now - self.last), self.active_until - now)
                if active else wall + CURRENT_SECONDS - (now - self.last)}


class Observations:
    """Only the latest measurement per approved advertiser and receiver."""

    def __init__(self):
        self.records = {}
        self.signals = {}

    def load(self, rows, approved, now):
        if not isinstance(rows, list):
            return
        for row in rows[:MAX_MEASUREMENTS]:
            if (not isinstance(row, dict) or row.get("key") not in approved
                    or not all(isinstance(row.get(key), str) for key in ("address", "source_id", "title", "rssi_source"))
                    or type(row.get("rssi")) is not int or not -128 <= row["rssi"] <= 20
                    or not isinstance(row.get("last_seen"), (int, float))
                    or not math.isfinite(row["last_seen"]) or not 1_577_836_800 <= row["last_seen"] <= now + 2):
                continue
            record = {key: row[key] for key in ("key", "address", "source_id", "title", "rssi", "rssi_source", "last_seen")}
            smoothed = row.get("smoothed_rssi")
            record["smoothed_rssi"] = smoothed if type(smoothed) in (int, float) and math.isfinite(smoothed) and -128 <= smoothed <= 20 else None
            record.update(observed_mono=None, generation=None)
            record["address_type"] = row.get("address_type") if row.get("address_type") in ("public", "random") else None
            self.records[(record["key"], record["address"], record["source_id"])] = record

    def observe(self, key, receiver, item, observed, now, wall):
        index = key, item["address"], receiver.source_id
        old = self.records.get(index)
        seen = wall - max(0, now - observed)
        if old and (old.get("observed_mono") is not None and observed <= old["observed_mono"]
                    or old.get("observed_mono") is None and seen <= old["last_seen"]):
            return False
        signal = self.signals.get(index)
        if (signal is None or old is None or old.get("generation") != receiver._generation
                or observed - signal.last > CURRENT_SECONDS):
            signal = self.signals[index] = SignalChange(item["rssi_dbm"], observed)
        else:
            signal.update(item["rssi_dbm"], observed, seen)
        self.records[index] = {"key": key, "address": item["address"], "source_id": receiver.source_id,
                               "title": receiver.entry.title, "rssi": item["rssi_dbm"],
                               "rssi_source": receiver.rssi_source, "last_seen": seen,
                               "smoothed_rssi": round(signal.smoothed, 1),
                               "address_type": item.get("address_type"),
                               "observed_mono": observed, "generation": receiver._generation}
        while len(self.records) > MAX_MEASUREMENTS:
            oldest = min(self.records, key=lambda index: self.records[index]["last_seen"])
            self.records.pop(oldest)
            self.signals.pop(oldest, None)
        return True

    def forget(self, key):
        for index in [index for index in self.records if index[0] == key]:
            self.records.pop(index)
            self.signals.pop(index, None)

    def serialize(self, approved):
        return [{key: value for key, value in record.items() if key not in ("observed_mono", "generation")}
                for record in sorted(self.records.values(), key=lambda row: row["last_seen"], reverse=True)
                if record["key"] in approved][:MAX_MEASUREMENTS]

    def view(self, key, receivers, now, wall, address=None):
        rows = [record for record in self.records.values()
                if record["key"] == key and (address is None or record["address"] == address)]
        by_source = {}
        for record in rows:
            if record["source_id"] not in by_source or record["last_seen"] > by_source[record["source_id"]]["last_seen"]:
                by_source[record["source_id"]] = record
        sources = []
        signals = []
        for record in by_source.values():
            receiver = receivers.get(record["source_id"])
            covered = bool(receiver and receiver.operating)
            age = max(0, wall - record["last_seen"])
            current = bool(covered and record["observed_mono"] is not None
                           and record["generation"] == receiver._generation
                           and now - record["observed_mono"] <= CURRENT_SECONDS)
            status = receiver.observation_status if receiver else "unavailable"
            source = {name: record[name] for name in ("source_id", "last_seen", "rssi", "smoothed_rssi", "rssi_source")}
            source.update(title=receiver.entry.title if receiver else record["title"], age=age,
                          current=current, receiver_status=status)
            sources.append(source)
            signal = self.signals.get((key, record["address"], record["source_id"]))
            if current and signal and signal.known:
                signals.append({**signal.view(now, wall), "source_id": record["source_id"]})
        latest = max(rows, key=lambda record: record["last_seen"]) if rows else None
        last_source = next((source for source in sources if latest and source["source_id"] == latest["source_id"]), None)
        signal = next((value for value in sorted(signals, key=lambda value: value.get("observed_at") or 0, reverse=True) if value["active"]), None)
        signal = signal or (signals[0] if signals else {"state": "unknown", "active": None, "source_id": None,
                                                       "delta_db": None, "observed_at": None, "expires_at": None})
        live = bool(last_source and last_source["current"])
        return {"last_seen": latest["last_seen"] if latest else None,
                "last_rssi": latest["rssi"] if latest else None,
                "last_smoothed_rssi": latest["smoothed_rssi"] if latest else None,
                "last_receiver": {name: last_source[name] for name in ("source_id", "title", "rssi_source")} if last_source else None,
                "age": max(0, wall - latest["last_seen"]) if latest else None,
                "historical": bool(latest and not live), "measurement_live": live,
                "measurement_expires_at": latest["last_seen"] + CURRENT_SECONDS if live else None,
                "max_sample_age_s": CURRENT_SECONDS,
                "receiver_count": sum(source["current"] for source in sources),
                "coverage": any(receiver.operating for receiver in receivers.values()),
                "signal_change": signal, "sources": sorted(sources, key=lambda source: source["last_seen"], reverse=True)}
