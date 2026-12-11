"""Receiver enrollment flow against HA's ConfigFlow, without registry I/O.

Run directly. No receiver, broker or tag is enrolled by these fixtures.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import re
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

import homeassistant  # Install HA's validation compatibility before loading the flow.


def _load_flow():
    name = "_plumage_receiver_flow_contract"
    root = Path(__file__).parents[1] / "custom_components" / "plumage"
    package = ModuleType(name)
    package.__path__ = [str(root)]
    sys.modules[name] = package
    modules = {
        f"{name}.cards": Mock(), f"{name}.faces": Mock(),
        f"{name}.beacons": SimpleNamespace(HCI_RSSI_SOURCE="native_hci_dbm", RECEIVER_TYPE="google_wifi",
                                         _ADDRESS=re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\Z")),
    }
    spec = importlib.util.spec_from_file_location(f"{name}.config_flow", root / "config_flow.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module


config_flow = _load_flow()


class ReceiverFlowContractTest(unittest.IsolatedAsyncioTestCase):
    def flow(self, entries=()):
        flow = config_flow.PlumageConfigFlow()
        flow.hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=Mock(return_value=[])))
        flow._async_current_entries = Mock(return_value=list(entries))
        flow.async_set_unique_id = AsyncMock()
        flow._abort_if_unique_id_configured = Mock()
        return flow

    async def test_no_nest_is_required_and_receiver_identity_is_explicit(self):
        flow = self.flow()
        with patch.object(config_flow, "thermostats", return_value={}):
            offered = await flow.async_step_user()
            self.assertEqual(offered["step_id"], "user")
            receiver = await flow.async_step_user({"serial": "@ble_receiver"})
        self.assertEqual(receiver["step_id"], "receiver")
        created = await flow.async_step_receiver({"name": "Office Google Wifi", "source": "02:00:00:00:02:01"})
        self.assertEqual(created["type"], "create_entry")
        self.assertEqual(created["data"], {
            "receiver_type": "google_wifi", "receiver_id": "google_wifi_020000000201",
            "source": "02:00:00:00:02:01", "rssi_source": "native_hci_dbm",
        })
        self.assertNotIn("serial", created["data"])
        flow.async_set_unique_id.assert_awaited_once_with("ble_receiver:google_wifi_020000000201")

    async def test_bad_source_is_rejected_without_creating_entry(self):
        flow = self.flow()
        for source in ("nest-serial", "00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF", "02:00:00:00:02"):
            result = await flow.async_step_receiver({"name": "Receiver", "source": source})
            self.assertEqual(result["errors"], {"source": "invalid_bluetooth_address"})
        flow.async_set_unique_id.assert_not_awaited()

    async def test_existing_physical_source_is_not_added_twice(self):
        flow = self.flow([SimpleNamespace(data={"source": "02:00:00:00:02:01"})])
        result = await flow.async_step_receiver({"name": "Duplicate", "source": "02:00:00:00:02:01"})
        self.assertEqual((result["type"], result["reason"]), ("abort", "already_configured"))
        flow.async_set_unique_id.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
