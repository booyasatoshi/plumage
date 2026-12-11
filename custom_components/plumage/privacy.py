"""Bounded, read-only device privacy reports with explicit receipt freshness.

Only known fields and value types reach the panel. Native device credentials
are represented solely by presence enums; reports cannot expose their values.
A socket snapshot does not establish flow direction or firewall enforcement.
"""

from __future__ import annotations

import ipaddress
import json
import math
import re
import time
from typing import Any

from homeassistant.components import mqtt
from homeassistant.core import callback

from .const import TOPIC_PREFIX

MAX_MESSAGE = 64 * 1024
MAX_CONNECTIONS = 32
MAX_LISTENERS = 32
STALE_AFTER = 180
_STATUSES = frozenset({
    "checked", "missing", "unreadable", "malformed", "too_large", "unknown",
    "not_configured", "not_reported", "not_measured", "unsupported", "sampled",
    "partial", "unavailable", "no_permission", "not_found", "disabled", "observed_snapshot", "not_needed",
})
_SOURCES = frozenset({
    "native_settings", "native_client_config", "daemon_config", "runtime_config",
    "setup_record", "hosts_file", "binary_strings", "process_environment",
    "proc_net", "proc_net_tcp_udp", "proc_net_and_processes", "procfs",
    "socket_snapshot", "ntp_config", "connman_config", "linux_proc_net",
    "proc_fd_inode_and_comm_allowlist", "daemon_configuration", "/usr/bin/nlclient", "/nestlabs/sbin/nlclient",
    "/usr/sbin/connmand", "/etc/ntp.conf", "/etc/connman/main.conf", "linux_kernel_config", "unknown",
})
_VENDOR_HOSTS = frozenset({
    "frontdoor.nest.com", "home.nest.com", "www.nest.com", "time.nest.com",
    "tvd.nest.com", "clients3.google.com", "embeddedassistant.googleapis.com",
})
_SCHEMES = frozenset({"http", "https", "mqtt", "mqtts", "ssl", "tls", "ntp", "udp", "tcp", "dns"})
_SCOPES = frozenset({"loopback", "link_local", "private", "public", "multicast", "broadcast", "other", "unspecified", "unknown"})
_STATES = frozenset({
    "established", "syn_sent", "syn_recv", "fin_wait1", "fin_wait2", "time_wait",
    "close", "closed", "close_wait", "last_ack", "listen", "listening", "closing",
    "new_syn_recv", "unconnected", "unknown", "connected", "syn_received",
    "fin_wait_1", "fin_wait_2", "new_syn_received",
})
_PROCESS_LABELS = frozenset({"native", "thaw", "connmand", "ntpd", "other"})
_HOST = re.compile(r"(?=.{1,253}\Z)[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?\Z")
_BOOT = re.compile(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}\Z")


def _object(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _enum(value: Any, allowed, default: str = "unknown") -> str:
    return value if isinstance(value, str) and value in allowed else default


def _bool(value: Any) -> bool | None:
    return value if type(value) is bool else None


def _integer(value: Any, maximum: int = 2**53 - 1) -> int | None:
    return value if type(value) is int and 0 <= value <= maximum else None


def _timestamp(value: Any) -> int | float | None:
    return value if type(value) in (int, float) and math.isfinite(value) and 0 < value < 10**12 else None


def _ip(value: Any) -> str | None:
    if not isinstance(value, str) or len(value) > 45 or "%" in value:
        return None
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def _host(value: Any) -> str | None:
    if not isinstance(value, str) or len(value) > 253:
        return None
    if value.startswith("[") or value.endswith("]"):
        if not value.startswith("[") or not value.endswith("]") or ":" not in value:
            return None
        return _ip(value[1:-1])
    address = _ip(value)
    if address:
        return address
    if not _HOST.fullmatch(value) or any(
        not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", part)
        for part in value.split(".")
    ):
        return None
    return value.lower()


def _destination(value: Any) -> dict[str, Any] | None:
    value = _object(value)
    host = _host(value.get("host"))
    scheme = _enum(value.get("scheme"), _SCHEMES)
    if host is None or scheme == "unknown":
        return None
    port = _integer(value.get("port"), 65535)
    if port == 0:
        return None
    return {"scheme": scheme, "host": host, "port": port}


def _status(value: Any) -> dict[str, Any]:
    value = _object(value)
    return {
        "status": _enum(value.get("status"), _STATUSES),
        "source": _enum(value.get("source"), _SOURCES),
    }


def _route(value: Any) -> dict[str, Any]:
    value = _object(value)
    status = _status(value)
    destination = _destination(value.get("destination")) if status["status"] == "checked" else None
    address = _ip(destination["host"]) if destination else None
    route = "unknown"
    if address:
        route = "loopback" if ipaddress.ip_address(address).is_loopback else "non_loopback"
    return {
        **status, "destination": destination, "route": route,
        "scope": _enum(value.get("scope"), {"configured_listener"}),
    }


def _service(value: Any) -> dict[str, Any]:
    value = _object(value)
    status = _status(value)
    out = {**status, "destination": _destination(value.get("destination")) if status["status"] == "checked" else None}
    if "tls" in value:
        out["tls"] = _bool(value.get("tls")) if status["status"] == "checked" else None
    return out


def _ntp(value: Any) -> dict[str, Any]:
    value = _object(value)
    destinations = value.get("destinations")
    return {
        **_status(value),
        "destinations": [
            destination for item in destinations[:16] if (destination := _destination(item)) is not None
        ] if value.get("status") == "checked" and isinstance(destinations, list) else [],
    }


def _firewall(value: Any) -> dict[str, Any]:
    value = _object(value)
    kernel = _object(value.get("kernel"))
    checked = kernel.get("status") == "checked"
    flags = {"enabled", "module", "disabled", "unknown"}
    netfilter = _enum(kernel.get("netfilter"), flags) if checked else "unknown"
    disabled = netfilter == "disabled"
    # Kernel support is evidence about Netfilter readiness, never a rule verdict.
    reason = _enum(value.get("device_rules_reason"), {
        "kernel_netfilter_disabled", "rules_not_inspected", "kernel_support_unknown",
    })
    expected_reason = "kernel_netfilter_disabled" if disabled else (
        "rules_not_inspected" if netfilter in {"enabled", "module"} else "kernel_support_unknown"
    )
    if reason != expected_reason:
        reason = "unknown"
    return {
        "status": "not_measured",
        "device_rules": "unsupported" if disabled and value.get("device_rules") == "unsupported" else "not_checked",
        "device_rules_reason": reason,
        "router_policy": "not_checked",
        "router_policy_reason": _enum(value.get("router_policy_reason"), {"not_visible_from_device"}),
        "kernel": {
            **_status(kernel), "netfilter": netfilter,
            "ipv6": _enum(kernel.get("ipv6"), flags) if checked else "unknown",
            "sampling": _enum(kernel.get("sampling"), {"once_per_monitor"}),
        },
    }


def _configuration(value: Any) -> dict[str, Any]:
    value = _object(value)
    credentials = _object(value.get("credentials"))
    auth = _object(credentials.get("native_device_auth"))
    routing = _object(value.get("native_routing"))
    blocking = _object(value.get("blocking"))
    requested = _object(blocking.get("requested"))
    hosts = _object(blocking.get("hosts"))
    entries = hosts.get("entries")
    checks = _object(blocking.get("connectivity_checks"))
    destinations = _object(value.get("destinations"))
    stock_ntp = _object(destinations.get("stock_ntp", value.get("stock_ntp")))
    return {
        "credentials": {
            "native_device_auth": {
                **_status(auth),
                "assigned_cred_id": _enum(auth.get("assigned_cred_id"), {"present", "absent", "unknown"}) if auth.get("status") == "checked" else "unknown",
                "assigned_cred_secret": _enum(auth.get("assigned_cred_secret"), {"present", "absent", "unknown"}) if auth.get("status") == "checked" else "unknown",
            },
            "account_association": "not_checked",
            "account_association_reason": _enum(credentials.get("account_association_reason"), {"device_credentials_do_not_identify_account"}),
        },
        "native_routing": {
            "registration": _route(routing.get("registration")),
            "daemon_origin": _route(routing.get("daemon_origin")),
            "daemon_listen": _route(routing.get("daemon_listen")),
        },
        "blocking": {
            "requested": {**_status(requested), "block_cloud": _bool(requested.get("block_cloud")) if requested.get("status") == "checked" else None},
            "hosts": {
                **_status(hosts), "scope": "seven_exact_vendor_names",
                "ipv4_complete": _bool(hosts.get("ipv4_complete")) if hosts.get("status") == "checked" else None,
                "ipv6_complete": _bool(hosts.get("ipv6_complete")) if hosts.get("status") == "checked" else None,
                "entries": [
                    {"host": item["host"], "ipv4_sink": _bool(item.get("ipv4_sink")),
                     "ipv6_sink": _bool(item.get("ipv6_sink")), "conflict": _bool(item.get("conflict"))}
                    for item in entries[:7] if isinstance(item, dict) and isinstance(item.get("host"), str)
                    and item["host"] in _VENDOR_HOSTS
                ] if isinstance(entries, list) else [],
            },
            "connectivity_checks": {
                name: {
                    **_status(check), "google_url_present": _bool(check.get("google_url_present")) if check.get("status") == "checked" else None,
                    "cloudflare_url_present": _bool(check.get("cloudflare_url_present")) if check.get("status") == "checked" else None,
                    "checked_at": _timestamp(check.get("checked_at")),
                    "sampling": _enum(check.get("sampling"), {"once_per_monitor"}),
                    "method": _enum(check.get("method"), {"recognized_nul_terminated_url_scan"}),
                }
                for name in ("nlclient", "connmand")
                for check in (_object(checks.get(name)),)
            },
            "firewall": _firewall(blocking.get("firewall")),
        },
        "destinations": {
            **{name: _service(destinations.get(name)) for name in ("mqtt", "ntp", "releases")},
            "stock_ntp": {name: _ntp(stock_ntp.get(name)) for name in ("ntpd", "connman")},
        },
    }


def _coverage(value: Any, omitted: int, omitted_listeners: int | None) -> dict[str, Any]:
    value = _object(value)
    tables = _object(value.get("tables"))
    attribution = _object(value.get("process_attribution"))
    table_counters = (
        "rows_scanned", "rows_retained", "malformed_rows", "excluded_non_peer_rows", "omitted_remote_rows",
        "listener_rows_scanned", "listener_rows_retained", "omitted_listener_rows",
    )
    attribution_counters = (
        "process_limit", "directory_entry_limit", "fd_entry_limit", "per_process_fd_limit", "processes_scanned",
        "directory_entries_scanned", "fd_entries_scanned", "rows_attributed", "unreadable_entries",
    )
    return {
        "network_namespace": _enum(value.get("network_namespace"), {"current"}),
        "tables": {
            name: {
                "status": _enum(table.get("status"), _STATUSES),
                **{key: _integer(table.get(key), 2**32 - 1) for key in table_counters},
                "truncated": _bool(table.get("truncated")), "permission_denied": _bool(table.get("permission_denied")),
                "listeners_truncated": _bool(table.get("listeners_truncated")),
                "unavailable_reason": _enum(table.get("unavailable_reason"), {"permission_denied", "not_present", "read_error"}),
            }
            for name in ("tcp", "tcp6", "udp", "udp6") for table in (_object(tables.get(name)),)
        },
        **{key: _integer(value.get(key), 2**32 - 1) for key in ("connection_limit", "listener_limit", "table_byte_limit", "table_row_scan_limit")},
        "truncated": True if omitted or omitted_listeners else _bool(value.get("truncated")),
        "consumer_connection_limit": MAX_CONNECTIONS, "consumer_omitted_connections": omitted,
        "consumer_listener_limit": MAX_LISTENERS, "consumer_omitted_listeners": omitted_listeners,
        "process_attribution": {
            **_status(attribution),
            **{key: _integer(attribution.get(key), 2**32 - 1) for key in attribution_counters},
            "truncated": _bool(attribution.get("truncated")),
            "permission_denied": _bool(attribution.get("permission_denied")),
        },
    }


def _observation(value: Any) -> dict[str, Any]:
    value = _object(value)
    connections = value.get("connections")
    listeners = value.get("listeners")
    out = []
    if isinstance(connections, list):
        for item in connections[:MAX_CONNECTIONS]:
            if not isinstance(item, dict):
                continue
            address, port = _ip(item.get("destination_ip")), _integer(item.get("destination_port"), 65535)
            protocol = _enum(item.get("protocol"), {"tcp", "udp"})
            family = _enum(item.get("family"), {"ipv4", "ipv6"})
            if address is None or port is None or protocol == "unknown" or family == "unknown":
                continue
            if (ipaddress.ip_address(address).version == 4) != (family == "ipv4"):
                continue
            labels = item.get("process_labels")
            state_code = item.get("state_code")
            local_address = _ip(item.get("local_address"))
            local_port = _integer(item.get("local_port"), 65535)
            if local_address and (ipaddress.ip_address(local_address).version == 4) != (family == "ipv4"):
                local_address = None
            out.append({
                "protocol": protocol, "family": family, "destination_ip": address, "destination_port": port,
                "local_address": local_address, "local_port": local_port,
                "state": _enum(item.get("state"), _STATES),
                "state_code": state_code if isinstance(state_code, str) and re.fullmatch(r"[0-9A-F]{2}", state_code) else None,
                "destination_scope": _enum(item.get("destination_scope"), _SCOPES),
                "process_labels": [label for label in labels[:8] if isinstance(label, str) and label in _PROCESS_LABELS]
                if isinstance(labels, list) else [],
            })
    listener_rows = []
    if isinstance(listeners, list):
        for item in listeners[:MAX_LISTENERS]:
            if not isinstance(item, dict) or item.get("protocol") != "tcp" or item.get("state") != "listen" or item.get("state_code") != "0A":
                continue
            address, port = _ip(item.get("local_address")), _integer(item.get("local_port"), 65535)
            family = _enum(item.get("family"), {"ipv4", "ipv6"})
            if address is None or port is None or port == 0 or family == "unknown":
                continue
            if (ipaddress.ip_address(address).version == 4) != (family == "ipv4"):
                continue
            labels = item.get("process_labels")
            listener_rows.append({
                "protocol": "tcp", "family": family, "local_address": address, "local_port": port,
                "state": "listen", "state_code": "0A",
                "process_labels": [label for label in labels[:8] if isinstance(label, str) and label in _PROCESS_LABELS]
                if isinstance(labels, list) else [],
            })
    return {
        **_status(value),
        "coverage": _coverage(value.get("coverage"), max(0, len(connections) - MAX_CONNECTIONS) if isinstance(connections, list) else 0,
                              max(0, len(listeners) - MAX_LISTENERS) if isinstance(listeners, list) else None),
        "sampled_at": _timestamp(value.get("sampled_at")),
        "sample_started_at": _timestamp(value.get("sample_started_at")),
        "sample_uptime_seconds": _integer(value.get("sample_uptime_seconds")), "connections": out,
        "listeners": listener_rows if isinstance(listeners, list) else None,
        # Fixed local statements prevent arbitrary producer error text leaking secrets.
        "limitations": [
            "remote_peer_not_proof_of_outbound_initiation", "socket_snapshot_not_packet_or_traffic_measurement",
            "no_traffic_bytes_or_packet_counts", "no_firewall_allowed_or_denied_verdicts",
            "no_historical_or_absence_guarantee", "does_not_establish_destination_ownership_or_google_contact",
            "unconnected_udp_not_included", "listener_not_proof_of_external_reachability", "process_attribution_best_effort_non_atomic",
            "tables_sampled_sequentially_non_atomic", "current_network_namespace_only",
            "process_labels_are_unverified_comm_allowlist_matches",
        ],
    }


def sanitize(report: Any) -> dict[str, Any] | None:
    """Copy only the schema-1 public fields; discard errors and unknown keys."""
    report = _object(report)
    if type(report.get("schema")) is not int or report["schema"] != 1:
        return None
    boot = report.get("boot_id")
    return {
        "schema": 1, "reported_at": _timestamp(report.get("reported_at")),
        "uptime_seconds": _integer(report.get("uptime_seconds")),
        "boot_id": boot.lower() if isinstance(boot, str) and _BOOT.fullmatch(boot) else None,
        "clock_status": _enum(report.get("clock_status"), {"plausible", "unset"}),
        "configuration": _configuration(report.get("configuration")),
        "observation": _observation(report.get("observation")),
    }


class Privacy:
    """Receive only; no report request, network probe or configuration command."""

    def __init__(self, hass, serial: str) -> None:
        self.hass, self.base = hass, f"{TOPIC_PREFIX}/{serial}"
        self.report: dict[str, Any] | None = None
        self._supported: bool | None = None
        self._unsubscribe: list[Any] = []
        self._retained = False
        self._received_at: float | None = None
        self._received_mono: float | None = None
        self._online: bool | None = None
        self._availability_retained = True
        self._broker_connected = True
        self._invalid = False
        self._last_boot: str | None = None
        self._last_uptime: int | None = None
        self._retired_boots: list[str] = []
        self._pending_boot: str | None = None
        self._pending_uptime: int | None = None
        self._order_verified = False
        self._wait_new_sample = False

    async def async_start(self) -> None:
        for suffix, handler in (("privacy", self._receive), ("availability", self._availability)):
            self._unsubscribe.append(await mqtt.async_subscribe(self.hass, f"{self.base}/{suffix}", handler, qos=1))

    @callback
    def stop(self) -> None:
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe.clear()

    @callback
    def configure(self, capabilities: dict[str, Any] | None) -> None:
        capability = _object((capabilities or {}).get("privacy_report"))
        self._supported = bool(
            type(capability.get("schema")) is int and capability.get("schema") == 1
            and capability.get("topic_suffix") == "privacy"
            and capability.get("interval_seconds") == 60
            and capability.get("stale_after_seconds") == STALE_AFTER
        ) if capabilities is not None else None

    @callback
    def connected(self, connected: bool) -> None:
        self._broker_connected = connected
        if not connected:
            self._wait_new_sample = bool(self.report)

    @callback
    def contact(self, message: mqtt.ReceiveMessage) -> None:
        if not message.retain:
            self._online, self._availability_retained = True, False

    @callback
    def _availability(self, message: mqtt.ReceiveMessage) -> None:
        payload = message.payload
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8", errors="replace")
        if payload in ("online", "offline"):
            self._online, self._availability_retained = payload == "online", message.retain
            if payload == "offline":
                self._wait_new_sample = bool(self.report)

    @callback
    def _receive(self, message: mqtt.ReceiveMessage) -> None:
        payload = message.payload
        if payload in ("", b""):
            # The monitor clears retained evidence before this boot's first sample.
            self.report, self._invalid = None, False
            self._received_at = self._received_mono = None
            self._retained, self._order_verified, self._wait_new_sample = message.retain, False, True
            return
        if not isinstance(payload, (str, bytes)) or len(payload) > MAX_MESSAGE:
            self._invalid = True
            return
        try:
            if isinstance(payload, str) and len(payload.encode("utf-8")) > MAX_MESSAGE:
                self._invalid = True
                return
            report = sanitize(json.loads(payload))
        except (ValueError, TypeError, RecursionError, OverflowError, UnicodeError):
            report = None
        if report is None:
            self._invalid = True
            return
        boot, uptime = report.get("boot_id"), report.get("uptime_seconds")
        ordered = boot is not None and uptime is not None
        if boot in self._retired_boots:
            return
        if ordered and boot == self._last_boot and self._last_uptime is not None and uptime <= self._last_uptime:
            # Replays cannot refresh receipt age or revive evidence after reconnect.
            return
        if message.retain and self.report is not None and not self._retained and not ordered:
            return
        if ordered and self._last_boot is not None and boot != self._last_boot:
            if boot != self._pending_boot:
                # UUIDs have no temporal order. Confirm a changed boot with a
                # second advancing sample before retiring the previous boot.
                self._pending_boot, self._pending_uptime = boot, uptime
                ordered = False
            elif self._pending_uptime is not None and uptime <= self._pending_uptime:
                return
            else:
                self._retired_boots = [*self._retired_boots[-15:], self._last_boot]
        if ordered:
            self._last_boot, self._last_uptime = boot, uptime
            self._pending_boot = self._pending_uptime = None
        self._order_verified = ordered
        self._wait_new_sample = message.retain or not ordered
        self.report, self._invalid = report, False
        self._retained = message.retain
        self._received_at, self._received_mono = time.time(), time.monotonic()
        self.contact(message)

    def view(self) -> dict[str, Any]:
        now, monotonic = time.time(), time.monotonic()
        report = self.report or {}
        published = report.get("reported_at")
        clock_known = (
            report.get("clock_status") == "plausible"
            and published is not None and 1_577_836_800 <= published <= now + 5
        )
        publication_age = max(0.0, now - published) if clock_known else None
        receipt_age = max(0.0, monotonic - self._received_mono) if self._received_mono is not None else None
        stale = (receipt_age is not None and receipt_age > STALE_AFTER) or (
            publication_age is not None and publication_age > STALE_AFTER
        )
        offline = not self._broker_connected or self._online is False
        status = (
            "invalid_report" if self._invalid else "not_reported" if not report else "offline" if offline
            else "retained" if self._retained else "stale" if stale else "clock_unknown" if not clock_known
            else "order_unknown" if not self._order_verified else "awaiting_sample" if self._wait_new_sample else "fresh"
        )
        sampled = _object(report.get("observation")).get("sampled_at")
        observation_age = max(0.0, now - sampled) if sampled is not None and 1_577_836_800 <= sampled <= now + 5 else None
        return {
            **report, "supported": self._supported, "reported": bool(report),
            "freshness": {
                "status": status, "received_at": self._received_at, "receipt_age": receipt_age,
                "publication_age": publication_age, "observation_age": observation_age,
                "stale_after_seconds": STALE_AFTER, "stale": stale, "clock_known": clock_known,
                "retained": self._retained, "current": status == "fresh",
                "historical": bool(report) and status != "fresh",
                "order_verified": self._order_verified, "waiting_for_new_sample": self._wait_new_sample,
                "online": self._online, "availability_retained": self._availability_retained,
                "broker_connected": self._broker_connected,
            },
            "firewall_enforcement": "not_measured",
        }
