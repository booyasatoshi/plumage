"""Deliberate one-point RSSI references; never a tag identity resolver."""

from __future__ import annotations

import math
import re
from statistics import mean, median

WINDOW_SECONDS = 12
MIN_SAMPLES = 5
MIN_SPAN_SECONDS = 4
MAX_MAD_DB = 6
PATH_LOSS_EXPONENT = 2.0
MAX_REFERENCES = 64
MAX_CAPTURES = 8
_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")


def scope(key, source_id, address, address_type, profile):
    return key, source_id, address, address_type, profile


class Calibrations:
    def __init__(self):
        self.records = {}
        self.captures = {}
        self.identity_addresses = {}

    def load(self, rows, approved, now):
        if not isinstance(rows, list):
            return
        for row in rows[:MAX_REFERENCES]:
            if (not isinstance(row, dict) or row.get("key") not in approved
                    or not isinstance(row.get("address"), str) or not _ADDRESS.fullmatch(row["address"])
                    or row.get("address_type") not in ("public", "random")
                    or not all(isinstance(row.get(name), str) and 0 < len(row[name]) <= 160 for name in ("source_id", "rssi_source"))
                    or not all(type(row.get(name)) in (int, float) and math.isfinite(row[name]) for name in
                               ("reference_m", "reference_rssi", "mean_rssi", "mad_db", "sample_span_s", "created_at", "path_loss_exponent"))
                    or not 0.1 <= row["reference_m"] <= 30 or not -128 <= row["reference_rssi"] <= 20
                    or not -128 <= row["mean_rssi"] <= 20 or not 0 <= row["mad_db"] <= MAX_MAD_DB
                    or type(row.get("sample_count")) is not int or not MIN_SAMPLES <= row["sample_count"] <= 128
                    or not MIN_SPAN_SECONDS <= row["sample_span_s"] <= WINDOW_SECONDS
                    or row["path_loss_exponent"] != PATH_LOSS_EXPONENT or not 1_577_836_800 <= row["created_at"] <= now + 2):
                continue
            record = {name: row[name] for name in ("key", "source_id", "address", "address_type", "rssi_source",
                      "reference_m", "reference_rssi", "mean_rssi", "mad_db", "sample_count", "sample_span_s", "created_at", "path_loss_exponent")}
            record["restored"] = True
            self.records[scope(record["key"], record["source_id"], record["address"], record["address_type"], record["rssi_source"])] = record

    def start(self, key, receiver, address, address_type, reference_m, now, wall):
        if type(reference_m) not in (int, float) or not math.isfinite(reference_m) or not 0.1 <= reference_m <= 30:
            raise ValueError("Place the tag at a known distance between 0.1 and 30 metres.")
        index = scope(key, receiver.source_id, address, address_type, receiver.rssi_source)
        for other, capture in self.captures.items():
            same_private = key in self.identity_addresses and other[:2] == index[:2]
            if (other[:4] == index[:4] or same_private) and capture["status"] == "collecting":
                raise ValueError("This receiver is already collecting that calibration.")
        if sum(item["status"] == "collecting" for item in self.captures.values()) >= MAX_CAPTURES:
            raise ValueError("Finish an active calibration before starting another.")
        self.captures[index] = {"key": key, "source_id": receiver.source_id, "address": address,
                                "address_type": address_type, "rssi_source": receiver.rssi_source,
                                "reference_m": float(reference_m), "status": "collecting", "error": None,
                                "started_at": wall, "ends_at": wall + WINDOW_SECONDS,
                                "_started": now, "_ends": now + WINDOW_SECONDS,
                                "_generation": receiver._generation, "_boot": receiver.state.get("boot_id"), "_samples": []}
        while len(self.captures) > MAX_REFERENCES:
            finished = [item for item in self.captures if self.captures[item]["status"] != "collecting"]
            if not finished:
                break
            self.captures.pop(min(finished, key=lambda item: self.captures[item]["started_at"]))
        return index

    @staticmethod
    def _session_error(capture, receiver):
        if receiver is None or not receiver.operating:
            return "receiver_not_receiving"
        if receiver.rssi_source != capture["rssi_source"]:
            return "rssi_profile_changed"
        if receiver._generation != capture["_generation"] or receiver.state.get("boot_id") != capture["_boot"]:
            return "receiver_session_changed"
        return None

    def observe(self, key, receiver, item, observed):
        for index, capture in self.captures.items():
            addresses = self.identity_addresses.get(key)
            same_private = bool(addresses and index[:2] == (key, receiver.source_id)
                                and (capture["address"], capture["address_type"]) in addresses
                                and (item["address"], item["address_type"]) in addresses)
            if (not same_private and index[:4] != (key, receiver.source_id, item["address"], item["address_type"])) or capture["status"] != "collecting":
                continue
            if error := self._session_error(capture, receiver):
                capture.update(status="failed", error=error)
                continue
            samples = capture["_samples"]
            if (capture["_started"] < observed <= capture["_ends"]
                    and (not samples or observed > samples[-1][0]) and len(samples) < 128):
                samples.append((observed, item["rssi_dbm"]))

    def finish(self, index, receiver, wall):
        capture = self.captures.get(index)
        if capture is None or capture["status"] != "collecting":
            return False
        error = self._session_error(capture, receiver)
        samples = capture["_samples"]
        span = samples[-1][0] - samples[0][0] if len(samples) > 1 else 0
        if not error and (len(samples) < MIN_SAMPLES or span < MIN_SPAN_SECONDS):
            error = "insufficient_fresh_samples"
        values = [value for _observed, value in samples]
        reference = median(values) if values else None
        mad = median(abs(value - reference) for value in values) if values else None
        if not error and mad > MAX_MAD_DB:
            error = "signal_too_variable"
        if error:
            capture.update(status="failed", error=error)
            return False
        record = {name: capture[name] for name in ("key", "source_id", "address", "address_type", "rssi_source", "reference_m")}
        record.update(reference_rssi=reference, mean_rssi=round(mean(values), 2), mad_db=mad,
                      sample_count=len(samples), sample_span_s=round(span, 3), created_at=wall,
                      path_loss_exponent=PATH_LOSS_EXPONENT, restored=False)
        self.records[index] = record
        while len(self.records) > MAX_REFERENCES:
            self.records.pop(min(self.records, key=lambda item: self.records[item]["created_at"]))
        capture.update(status="complete", error=None)
        return True

    def cancel(self, key, source_id, address, address_type):
        for index, capture in self.captures.items():
            if index[:4] == (key, source_id, address, address_type) and capture["status"] == "collecting":
                capture.update(status="cancelled", error=None)

    def clear(self, key, source_id=None, address=None, address_type=None):
        for collection in (self.records, self.captures):
            for index in list(collection):
                if index[0] == key and (source_id is None or index[1:4] == (source_id, address, address_type)):
                    collection.pop(index)

    def serialize(self, approved):
        return [{name: value for name, value in item.items() if name != "restored"}
                for item in sorted(self.records.values(), key=lambda item: item["created_at"], reverse=True)
                if item["key"] in approved][:MAX_REFERENCES]

    @staticmethod
    def estimate(record, sample, receiver, now, identity_addresses=None):
        if (receiver is None or not receiver.operating or sample.get("observed_mono") is None
                or receiver.source_id != record["source_id"] or sample.get("source_id") != record["source_id"]
                or (sample.get("address") != record["address"]
                    and (identity_addresses is None or (record["address"], record["address_type"]) not in identity_addresses
                         or (sample.get("address"), sample.get("address_type")) not in identity_addresses))
                or not 0 <= now - sample["observed_mono"] <= 15
                or sample.get("generation") != receiver._generation
                or sample.get("address_type") != record["address_type"]
                or sample.get("rssi_source") != record["rssi_source"] or receiver.rssi_source != record["rssi_source"]):
            return None
        rssi = sample.get("smoothed_rssi")
        if type(rssi) not in (int, float) or not math.isfinite(rssi):
            return None
        metres = record["reference_m"] * 10 ** ((record["reference_rssi"] - rssi) / (10 * record["path_loss_exponent"]))
        if not 0.05 <= metres <= 100:
            return None
        return {"distance_m": round(metres, 2), "source_id": record["source_id"], "title": receiver.entry.title,
                "address": sample["address"], "address_type": sample["address_type"], "rssi_source": record["rssi_source"],
                "reference_address": record["address"], "reference_address_type": record["address_type"],
                "method": "known_distance_log_model", "quality": "rough_estimate",
                "reference_m": record["reference_m"], "reference_rssi": record["reference_rssi"],
                "path_loss_exponent": record["path_loss_exponent"]}

    def view(self, key, observations, receivers, now, address=None):
        records, estimates = [], []
        addresses = self.identity_addresses.get(key)
        for index, record in self.records.items():
            if index[0] != key or address is not None and index[2] != address:
                continue
            samples = [sample for sample_index, sample in observations.items() if sample_index[0] == key
                       and sample["source_id"] == record["source_id"]
                       and ((sample["address"], sample.get("address_type")) in addresses if addresses is not None
                            else sample["address"] == record["address"])]
            sample = max(samples, key=lambda item: item.get("observed_mono") or -1) if samples else None
            receiver = receivers.get(record["source_id"])
            estimate = self.estimate(record, sample, receiver, now, addresses) if sample else None
            records.append({**{name: value for name, value in record.items() if name != "key"}, "applicable": estimate is not None})
            if estimate:
                estimates.append((sample["observed_mono"], estimate))
        captures = []
        for index, capture in self.captures.items():
            if index[0] != key or address is not None and index[2] != address:
                continue
            samples = capture["_samples"]
            captures.append({**{name: value for name, value in capture.items() if not name.startswith("_") and name != "key"},
                             "sample_count": len(samples), "sample_span_s": round(samples[-1][0] - samples[0][0], 3) if len(samples) > 1 else 0})
        estimate = max(estimates, key=lambda item: item[0])[1] if estimates else None
        status = ("collecting" if any(item["status"] == "collecting" for item in captures) else
                  "failed" if captures and max(captures, key=lambda item: item["started_at"])["status"] == "failed" else
                  "calibrated" if estimate else "waiting_for_observation" if records else "not_calibrated")
        return {"status": status, "records": records, "captures": captures, "estimate": estimate,
                "window_s": WINDOW_SECONDS, "min_samples": MIN_SAMPLES, "min_span_s": MIN_SPAN_SECONDS,
                "reference_min_m": 0.1, "reference_max_m": 30,
                "identity_scope": "private_identity_and_receiver" if addresses is not None else "advertiser_address_and_receiver"}
