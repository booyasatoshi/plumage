"""Bounded BlueZ phone pairing; private keys cross MQTT only in sealed boxes."""

from __future__ import annotations

import asyncio
import base64
import json
import re
import time
from uuid import uuid4

from homeassistant.components import mqtt
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later
from nacl.exceptions import CryptoError
from nacl.public import PrivateKey, SealedBox

_TOKEN = re.compile(r"[0-9a-f]{32}\Z")
_BOOT = re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
_KEY = re.compile(r"[0-9a-fA-F]{32}\Z")
_ADDRESS = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")
_STATUSES = {"idle", "starting", "advertising", "pairing", "captured", "error"}
_ERRORS = {
    "pairing_timeout": "The pairing window ended. Start again when your iPhone is ready.",
    "paired_without_identity_key": "The iPhone paired without sharing its Bluetooth identity key. It has not been added.",
    "pairing_failed": "Bluetooth pairing did not complete. Try again beside the pairing receiver.",
    "radio_busy": "This receiver is using its Bluetooth radio. Wait for it to finish.",
    "unsupported_hardware": "This receiver cannot enroll a phone.",
    "setup_failed": "The pairing service could not start. Reception will be restored automatically.",
    "cleanup_failed": "The receiver could not confirm restoration of Bluetooth reception. Check its status before retrying.",
    "cancelled": "Phone setup was cancelled.",
    "timeout": "The pairing window ended. Start again when your iPhone is ready.",
    "invalid_request": "The receiver rejected the pairing request. Start a new phone setup.",
    "controller_mismatch": "The pairing receiver's Bluetooth controller does not match its configured identity.",
    "controller_unavailable": "The pairing receiver's Bluetooth controller is unavailable.",
    "ownership_failed": "The pairing receiver could not take temporary ownership of its Bluetooth radio.",
    "bond_store_unavailable": "The pairing receiver could not read the new Bluetooth bond.",
    "existing_bond": "This phone is already paired to the receiver. Forget its Plumage pairing on the iPhone before retrying.",
    "invalid_identity_key": "The receiver did not obtain a usable Bluetooth identity key. The phone has not been added.",
    "enrollment_failed": "Phone pairing did not complete. Reception will be restored automatically.",
    "transport_unavailable": "The pairing service lost its Home Assistant connection. Start again after it reconnects.",
}


def _object(payload, maximum=8192):
    if not isinstance(payload, (str, bytes)) or len(payload) > maximum:
        return None
    try:
        value = json.loads(payload)
    except (ValueError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def _age(stamp, maximum):
    return (type(stamp) is int and 1_577_836_800_000 <= stamp <= 2**53 - 1
            and -2000 <= time.time() * 1000 - stamp <= maximum)


class PhoneEnrollment:
    """One user-owned setup at a time, tied to a configured physical receiver."""

    def __init__(self, manager):
        self.manager, self.hass = manager, manager.hass
        self._receivers = {}
        self._session = None
        self._lock = asyncio.Lock()

    async def async_attach(self, receiver):
        if not receiver.generic:
            return
        self.detach(receiver)
        row = {"receiver": receiver, "capability": None, "received": None, "unsub": []}
        self._receivers[receiver.source_id] = row
        try:
            for suffix, method in (("state", self._state), ("result", self._result)):
                async def handler(message, method=method):
                    await method(row, message)
                row["unsub"].append(await mqtt.async_subscribe(
                    self.hass, f"{receiver.base}/enrollment/{suffix}", handler))
        except (Exception, asyncio.CancelledError):
            self.detach(receiver)
            raise

    def detach(self, receiver):
        row = self._receivers.pop(receiver.source_id, None)
        if row:
            for unsubscribe in row["unsub"]:
                unsubscribe()
            if self._session and self._session["receiver"] is receiver:
                self._end("error", "The pairing receiver disconnected. Start a new phone setup.")

    def disconnected(self, receiver):
        row = self._receivers.get(receiver.source_id)
        if row:
            row["capability"], row["received"] = None, None
        if self._session and self._session["receiver"] is receiver:
            self._end("error", "The pairing receiver disconnected. Start a new phone setup.")

    def stop(self):
        self._end("cancelled")

    def _fresh(self, row):
        cap, receiver = row["capability"], row["receiver"]
        return bool(cap and cap["supported"] and row["received"] is not None
                    and time.monotonic() - row["received"] <= 30
                    and _age(cap["published_at_ms"], 32_000)
                    and receiver._connected and receiver._online is True
                    and self.manager.receivers.get(receiver.serial) is receiver)

    async def _state(self, row, message):
        value = _object(message.payload)
        receiver = row["receiver"]
        if (not value or message.retain or type(value.get("schema")) is not int or value["schema"] != 1
                or value.get("receiver_id") != receiver.serial
                or value.get("controller_address") != receiver.source
                or type(value.get("supported")) is not bool
                or not isinstance(value.get("boot_id"), str) or not _BOOT.fullmatch(value["boot_id"])
                or not isinstance(value.get("command_token"), str) or not _TOKEN.fullmatch(value["command_token"])
                or not isinstance(value.get("status"), str) or value["status"] not in _STATUSES
                or not _age(value.get("published_at_ms"), 30_000)):
            return
        row["capability"] = {key: value.get(key) for key in (
            "supported", "boot_id", "command_token", "status", "published_at_ms", "session_id", "error")}
        row["received"] = time.monotonic()
        session = self._session
        if not session or session["receiver"] is not receiver or session["status"] in ("added", "error", "expired", "cancelled"):
            return
        if value["boot_id"] != session["boot_id"] or value["command_token"] != session["command_token"]:
            self._end("error", "The pairing service restarted. Start a new phone setup.")
        elif value.get("session_id") == session["token"] and not session.get("pending"):
            if value["status"] in ("starting", "advertising", "pairing"):
                session["status"] = value["status"]
            elif value["status"] == "error":
                error = value.get("error")
                self._end("error", _ERRORS.get(error if isinstance(error, str) else None,
                                              "Phone setup did not complete. Start again beside the receiver."))
        # A capability report is not proof of phone detection or key delivery.

    async def _result(self, row, message):
        session = self._session
        value = _object(message.payload)
        if (not session or session["receiver"] is not row["receiver"] or session.get("pending")
                or session["status"] not in ("starting", "advertising", "pairing")
                or time.monotonic() >= session["deadline"] or message.retain or not value
                or not self._fresh(row)
                or row["capability"]["command_token"] != session["command_token"]
                or row["capability"]["boot_id"] != session["boot_id"]
                or type(value.get("schema")) is not int or value["schema"] != 1
                or value.get("session_id") != session["token"]
                or value.get("receiver_id") != session["receiver"].serial
                or value.get("boot_id") != session["boot_id"]):
            return
        try:
            ciphertext = value.get("ciphertext")
            if not isinstance(ciphertext, str) or not 64 <= len(ciphertext) <= 4096:
                return
            body = _object(SealedBox(session["private_key"]).decrypt(base64.b64decode(ciphertext, validate=True)))
        except (CryptoError, ValueError, TypeError):
            return
        if (not body or type(body.get("schema")) is not int or body["schema"] != 1
                or body.get("session_id") != session["token"]
                or body.get("receiver_id") != session["receiver"].serial
                or body.get("controller_address") != session["receiver"].source
                or body.get("boot_id") != session["boot_id"]
                or body.get("irk_byte_order") != "bluetooth-data-tools"
                or not isinstance(body.get("irk"), str) or not _KEY.fullmatch(body["irk"])
                or not isinstance(body.get("paired_address"), str) or not _ADDRESS.fullmatch(body["paired_address"])
                or body.get("address_type") not in ("public", "random")
                or not _age(body.get("paired_at_ms"), 125_000)
                or body["paired_at_ms"] < session["started_at_ms"] - 2000):
            return
        try:
            pending = await self.manager.async_prepare_phone(session["name"], body["irk"], session["user_id"])
        except HomeAssistantError as error:
            self._end("error", str(error))
            return
        session["private_key"] = None
        session["pending"] = pending["token"]
        session["expires_at"] = pending["expires_at"]
        session["deadline"] = time.monotonic() + max(0, pending["expires_at"] - time.time())
        session["status"] = "waiting_for_match"
        self._arm_expiry(session)

    def _arm_expiry(self, session):
        if session.get("expiry"):
            session["expiry"]()
        def expire(_now):
            if self._session is session:
                self._end("expired", "Phone setup expired. Start a new pairing window.")
        session["expiry"] = async_call_later(self.hass, max(0, session["deadline"] - time.monotonic()), expire)

    async def _publish(self, session, action):
        await mqtt.async_publish(self.hass, f"{session['receiver'].base}/set/enrollment", json.dumps({
            "schema": 1, "command_token": session["command_token"], "session_id": session["token"],
            "action": action, "duration_s": 120, "published_at_ms": int(time.time() * 1000),
            **({"reply_public_key": base64.b64encode(bytes(session["private_key"].public_key)).decode(),
                "name": session["name"]} if action == "start" else {}),
        }), qos=1, retain=False)

    def _end(self, status, error=None):
        session = self._session
        if not session or session["status"] in ("added", "error", "expired", "cancelled"):
            return
        if session.get("expiry"):
            session["expiry"]()
            session["expiry"] = None
        if session.get("pending"):
            try:
                self.manager.cancel_phone(session["pending"], session["user_id"])
            except HomeAssistantError:
                pass
        session["private_key"], session["pending"] = None, None
        session["status"], session["error"] = status, error
        self.hass.async_create_task(self._publish(session, "cancel"))

    def _own(self, token, user_id):
        session = self._session
        if not session or session["user_id"] != user_id or session["token"] != token:
            raise HomeAssistantError("This phone setup has expired or belongs to another signed-in user.")
        return session

    def view(self, user_id, token=None):
        enrollers = [{"source_id": row["receiver"].source_id, "title": row["receiver"].entry.title,
                      "available": self._fresh(row) and row["capability"]["status"] == "idle",
                      "status": row["capability"]["status"] if self._fresh(row) else "unavailable"}
                     for row in self._receivers.values()]
        active = self._session and self._session["status"] not in ("added", "error", "expired", "cancelled")
        result = {"available": not active and any(row["available"] for row in enrollers), "enrollers": enrollers, "session": None}
        if token is None:
            if active and self._session["user_id"] == user_id:
                token = self._session["token"]
            else:
                return result
        session = self._own(token, user_id)
        safe = {key: session.get(key) for key in ("token", "name", "status", "expires_at", "error", "ha_devices")}
        safe["receiver"] = {"source_id": session["receiver"].source_id, "title": session["receiver"].entry.title}
        if session.get("pending"):
            try:
                pending = self.manager.phone_status(session["pending"], user_id)
                safe.update(status=pending["status"], last_seen=pending["last_seen"])
            except HomeAssistantError:
                self._end("expired", "Phone setup expired. Start a new pairing window.")
                safe.update(status="expired", error=session["error"])
        result["session"] = safe
        return result

    async def async_start(self, name, user_id, source_id=None):
        async with self._lock:
            self.manager.owner_entry()
            if self._session and self._session["status"] not in ("added", "error", "expired", "cancelled"):
                raise HomeAssistantError("Finish or cancel the active phone setup before starting another.")
            choices = [row for row in self._receivers.values() if self._fresh(row)
                       and row["capability"]["status"] == "idle"
                       and (source_id is None or row["receiver"].source_id == source_id)]
            if len(choices) != 1:
                raise HomeAssistantError("Choose one available pairing receiver near your iPhone.")
            name = "".join(char for char in str(name) if char.isprintable()).strip()[:72]
            if not name:
                raise HomeAssistantError("Give your iPhone a name before starting pairing.")
            row = choices[0]
            self._session = session = {"token": uuid4().hex, "name": name, "user_id": user_id,
                "receiver": row["receiver"], "boot_id": row["capability"]["boot_id"],
                "command_token": row["capability"]["command_token"], "private_key": PrivateKey.generate(),
                "status": "starting", "pending": None, "error": None,
                "started_at_ms": int(time.time() * 1000),
                "expires_at": time.time() + 120, "deadline": time.monotonic() + 120}
            self._arm_expiry(session)
            try:
                await self._publish(session, "start")
            except Exception:
                self._end("error", "The pairing command could not be sent. Check the receiver connection.")
                raise HomeAssistantError("The pairing command could not be sent.") from None
            return self.view(user_id, session["token"])

    async def async_cancel(self, token, user_id):
        async with self._lock:
            self._own(token, user_id)
            self._end("cancelled")
            return self.view(user_id, token)

    async def async_enroll(self, token, user_id):
        async with self._lock:
            session = self._own(token, user_id)
            if not session.get("pending"):
                raise HomeAssistantError("Wait for pairing and a fresh matching phone advertisement before adding it.")
            result = await self.manager.async_enroll_phone(session["pending"], user_id)
            session.update(status="added", pending=None, private_key=None, ha_devices=result["ha_devices"])
            if session.get("expiry"):
                session["expiry"]()
                session["expiry"] = None
            return self.view(user_id, token)
