"""Private phone enrollment and RPA resolution using HA's resolver library."""

from __future__ import annotations

import base64
import binascii
import hmac
import re
import time
from uuid import UUID, uuid4

from bluetooth_data_tools import get_cipher_for_irk, resolve_private_address
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

MAX_PHONES = 16
MAX_PENDING = 4
MAX_ADDRESSES = 128
PENDING_SECONDS = 600
MATCH_SECONDS = 5
_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")


def valid_phone_id(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value
    except ValueError:
        return False


def parse_irk(value):
    """Accept the same hex or reversed-base64 representations as HA's flow."""
    if not isinstance(value, str) or len(value) > 80:
        raise HomeAssistantError("Enter a Bluetooth identity resolving key in hexadecimal or base64 format.")
    text = value.strip().removeprefix("irk:")
    try:
        key = bytes(reversed(base64.b64decode(text, validate=True))) if text.endswith("=") else bytes.fromhex(text)
    except (ValueError, binascii.Error):
        key = b""
    if len(key) != 16:
        raise HomeAssistantError("A Bluetooth identity resolving key must contain exactly sixteen bytes.")
    return key


class PrivatePhones:
    """Keys stay private; no device exists until a fresh packet proves a key."""

    def __init__(self, hass):
        self.hass = hass
        self._store = Store(hass, 1, "plumage.private_ble", private=True)
        self._phones = {}
        self._pending = {}
        self._cache = {}
        self.pinned_addresses = set()

    async def async_load(self, approved):
        data = await self._store.async_load() or {}
        rows = data.get("phones", {}) if isinstance(data, dict) else {}
        if not isinstance(rows, dict):
            return
        for identifier, row in list(rows.items())[:MAX_PHONES]:
            if (not valid_phone_id(identifier) or f"private_ble:{identifier}" not in approved
                    or not isinstance(row, dict)):
                continue
            try:
                irk = parse_irk(row.get("irk"))
            except HomeAssistantError:
                continue
            history = row.get("addresses", {})
            addresses = {address: stamp for address, stamp in list(history.items())[:MAX_ADDRESSES]
                         if isinstance(address, str) and _ADDRESS.fullmatch(address)
                         and type(stamp) in (int, float) and 1_577_836_800 <= stamp <= time.time() + 2} if isinstance(history, dict) else {}
            self._phones[identifier] = {"irk": irk, "cipher": get_cipher_for_irk(irk), "addresses": addresses}

    def prepare(self, name, irk, user_id):
        self._expire()
        if not isinstance(user_id, str) or not 0 < len(user_id) <= 128:
            raise HomeAssistantError("Sign in to Home Assistant before starting phone setup.")
        name = "".join(char for char in str(name or "") if char.isprintable()).strip()[:72]
        if not name:
            raise HomeAssistantError("Give this phone a name before checking its Bluetooth key.")
        key = parse_irk(irk)
        if any(hmac.compare_digest(key, row["irk"]) for row in self._phones.values()):
            raise HomeAssistantError("This phone identity is already added to Home Assistant.")
        if any(hmac.compare_digest(key, row["irk"]) for row in self._pending.values()):
            raise HomeAssistantError("This phone key is already being checked. Finish or cancel that setup first.")
        if len(self._phones) >= MAX_PHONES or len(self._pending) >= MAX_PENDING:
            raise HomeAssistantError("Finish or cancel an active phone setup before adding another.")
        token = uuid4().hex
        self._pending[token] = {"name": name, "irk": key, "cipher": get_cipher_for_irk(key),
                                "user_id": user_id, "expires": time.monotonic() + PENDING_SECONDS,
                                "expires_at": time.time() + PENDING_SECONDS, "match": None}
        self._cache.clear()
        return self.pending_view(token, user_id)

    def _expire(self):
        for token in list(self._pending):
            if self._pending[token]["expires"] <= time.monotonic():
                self._pending.pop(token)
                self._cache.clear()

    def _pending_for(self, token, user_id):
        self._expire()
        row = self._pending.get(token) if isinstance(token, str) else None
        if row is None or row["user_id"] != user_id:
            raise HomeAssistantError("This phone setup has expired. Start a new key check.")
        return row

    @staticmethod
    def _fresh(match):
        return bool(match and match["receiver"].operating
                    and match["generation"] == match["receiver"]._generation
                    and match["boot_id"] == match["receiver"].state.get("boot_id")
                    and 0 <= time.monotonic() - match["observed_mono"] <= MATCH_SECONDS)

    def pending_view(self, token, user_id):
        row = self._pending_for(token, user_id)
        match = row["match"]
        fresh = self._fresh(match)
        return {"token": token, "name": row["name"], "status": "matched" if fresh else "waiting_for_match",
                "expires_at": row["expires_at"], "last_seen": match["last_seen"] if match else None,
                "receiver": {"source_id": match["receiver"].source_id, "title": match["receiver"].entry.title} if match else None}

    def cancel(self, token, user_id):
        self._pending_for(token, user_id)
        self._pending.pop(token)
        self._cache.clear()

    def observe(self, item, receiver, observed_mono, wall):
        self._expire()
        address = item["address"]
        if item.get("address_type") != "random" or not _ADDRESS.fullmatch(address):
            return None
        if address not in self._cache:
            matches = []
            for identifier, row in self._phones.items():
                if resolve_private_address(row["cipher"], address):
                    matches.append(("phone", identifier))
            for token, row in self._pending.items():
                if resolve_private_address(row["cipher"], address):
                    matches.append(("pending", token))
            self._cache[address] = matches
            if len(self._cache) > 512:
                self._cache.pop(next(iter(self._cache)))
        matches = self._cache[address]
        # A 24-bit RPA hash is not an authentication token. Conflicting supplied
        # keys fail closed instead of silently assigning an advertisement.
        if len(matches) != 1:
            return None
        kind, identifier = matches[0]
        match = {"address": address, "last_seen": wall, "observed_mono": observed_mono,
                 "receiver": receiver, "generation": receiver._generation, "boot_id": receiver.state.get("boot_id")}
        if kind == "pending":
            row = self._pending[identifier]
            if row["match"] is None or observed_mono > row["match"]["observed_mono"]:
                row["match"] = match
            return None
        phone = self._phones[identifier]
        phone["addresses"][address] = max(wall, phone["addresses"].get(address, 0))
        if "latest" not in phone or observed_mono >= phone["latest"]["observed_mono"]:
            phone["latest"] = match
        self._trim_addresses(identifier)
        return identifier

    async def async_commit(self, token, user_id):
        row = self._pending_for(token, user_id)
        if len(self._phones) >= MAX_PHONES:
            raise HomeAssistantError("Remove an existing private phone before adding another.")
        if not self._fresh(row["match"]):
            raise HomeAssistantError("Wait for a fresh Bluetooth advertisement that matches this phone's key before adding it.")
        if any(hmac.compare_digest(row["irk"], phone["irk"]) for phone in self._phones.values()):
            raise HomeAssistantError("This phone identity is already added to Home Assistant.")
        identifier = str(uuid4())
        match = row["match"]
        self._phones[identifier] = {"irk": row["irk"], "cipher": row["cipher"],
                                    "addresses": {match["address"]: match["last_seen"]}, "latest": match}
        try:
            await self.async_save()
        except Exception:
            self._phones.pop(identifier, None)
            raise HomeAssistantError("The private phone identity could not be saved.") from None
        if self._pending.get(token) is not row or not self._fresh(row["match"]):
            self._phones.pop(identifier, None)
            await self.async_save()
            raise HomeAssistantError("The phone setup was cancelled or the receiving session changed before it could be added.")
        self._pending.pop(token)
        self._cache.clear()
        return identifier, row["name"]

    def addresses(self, identifier):
        return {(address, "random") for address in self._phones.get(identifier, {}).get("addresses", {})}

    def remember_reference(self, identifier, address, wall):
        """Verify calibration provenance after restart without refreshing presence."""
        row = self._phones.get(identifier)
        matches = {owner for owner, phone in self._phones.items() if isinstance(address, str)
                   and _ADDRESS.fullmatch(address) and resolve_private_address(phone["cipher"], address)}
        if row and matches == {identifier}:
            row["addresses"].setdefault(address, wall)
            return True
        return False

    def key_for(self, identifier):
        """In-process key handoff to HA's existing private-device coordinator."""
        row = self._phones.get(identifier)
        return row["irk"] if row else None

    def accepts_info(self, identifier, info):
        row = self._phones.get(identifier)
        match = row.get("latest") if row else None
        return bool(self._fresh(match) and info.address.upper() == match["address"]
                    and info.source == match["receiver"].source)

    def _trim_addresses(self, identifier):
        addresses = self._phones[identifier]["addresses"]
        while len(addresses) > MAX_ADDRESSES:
            removable = [address for address in addresses if (identifier, address) not in self.pinned_addresses]
            if not removable:
                break
            addresses.pop(min(removable, key=lambda address: addresses[address]))

    def _data_to_save(self):
        return {"phones": {identifier: {"irk": row["irk"].hex(), "addresses": row["addresses"]}
                           for identifier, row in self._phones.items()}}

    async def async_save(self):
        await self._store.async_save(self._data_to_save())

    def save_later(self):
        if self._phones:
            self._store.async_delay_save(self._data_to_save, 30)

    async def async_forget(self, identifier):
        self._phones.pop(identifier, None)
        self._cache.clear()
        await self.async_save()

    def view(self, identifier=None):
        self._expire()
        if identifier is None:
            return {"available": True, "pending_count": len(self._pending)}
        row = self._phones.get(identifier)
        latest = row.get("latest") if row else None
        return {"stable": row is not None, "status": "key_unavailable" if row is None else "matched" if self._fresh(latest) else "waiting_for_observation",
                "rotation_count": max(0, len(row["addresses"]) - 1) if row else 0,
                "last_seen": latest["last_seen"] if latest else max(row["addresses"].values(), default=None) if row else None,
                "identity_scope": "irk", "calibration_scope": "private_identity_and_receiver"}
