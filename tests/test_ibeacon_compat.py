"""Exercise passive-source expiry through HA's real iBeacon and Bluetooth code.

Run directly in the supported HA test environment. Advertisements stay in memory;
these fixtures are not transmitted and cannot establish real radio reception.
The API, fixed-MAC iBeacon parser and habluetooth expiry sweep are genuine. Only
physical integration loading, event-bus lifecycle and config-entry I/O are isolated.
"""
from __future__ import annotations

import asyncio
import importlib
import importlib.util
import inspect
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from bluetooth_data_tools import monotonic_time_coarse
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CoreState
import homeassistant.components as ha_components

import test_ble_beacons_adapter as contract


def _load_compatibility():
    package = contract.beacons.__package__
    name = f"{package}.ibeacon_compat"
    path = Path(__file__).parents[1] / "custom_components" / "plumage" / "ibeacon_compat.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


compatibility = _load_compatibility()
core = contract.core_ibeacon


class FakeHass:
    """Hashable for the real HA Bluetooth API's singleton cache."""
    def __init__(self, hub):
        self.data = {}
        self.is_running = True
        self.is_stopping = False
        self.state = CoreState.running
        self.bus = SimpleNamespace(async_listen_once=Mock(return_value=Mock()))
        self.config_entries = SimpleNamespace(
            async_entries=Mock(return_value=[hub]),
            async_reload=AsyncMock(return_value=True),
        )
        self.async_add_executor_job = AsyncMock(side_effect=self._execute)
        self.tasks = []
        self.background_calls = []

    async def _execute(self, function, *args):
        return function(*args)

    def async_create_background_task(self, coroutine, *args, **kwargs):
        self.background_calls.append((args, kwargs))
        task = asyncio.create_task(coroutine)
        self.tasks.append(task)
        return task

    def async_create_task(self, coroutine, *args, **kwargs):
        return self.async_create_background_task(coroutine, *args, **kwargs)


class IBeaconCompatibilityTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.old_manager = contract.CentralBluetoothManager.manager
        self.manager = contract.RecordingBluetoothManager()
        self.manager._loop = asyncio.get_running_loop()
        contract.set_manager(self.manager)
        self.native_bluetooth = core.bluetooth
        self.coordinators = []
        self.scanners = []
        self.cleanups = []
        self.compatibilities = []
        self.hub = SimpleNamespace(
            entry_id="existing-native-ibeacon", domain="ibeacon", source="user",
            state=ConfigEntryState.LOADED, disabled_by=None,
            data={}, options={"allow_nameless_uuids": [contract.BEACON_UUID]},
            async_on_unload=Mock(), add_update_listener=Mock(return_value=Mock()),
        )
        self.hass = FakeHass(self.hub)
        # Import the genuine public HA API without its unrelated USB integration.
        manager_module = ModuleType("homeassistant.components.bluetooth.manager")
        manager_module.HomeAssistantBluetoothManager = contract.RecordingBluetoothManager
        ibeacon_package = ModuleType("homeassistant.components.ibeacon")
        ibeacon_package.coordinator = core
        ibeacon_package.__path__ = [str(Path(core.__file__).parent)]
        self.enterContext(patch.dict(sys.modules, {
            "homeassistant.components.bluetooth": self.native_bluetooth,
            manager_module.__name__: manager_module,
            "homeassistant.components.ibeacon": ibeacon_package,
            "homeassistant.components.ibeacon.coordinator": core,
        }))
        self.enterContext(patch.object(ha_components, "bluetooth", self.native_bluetooth, create=True))
        self.enterContext(patch.object(ha_components, "ibeacon", ibeacon_package, create=True))
        self.api = importlib.import_module("homeassistant.components.bluetooth.api")
        self.enterContext(patch.object(self.native_bluetooth, "async_track_unavailable", self.api.async_track_unavailable))
        self.public_function = self.api.async_track_unavailable
        # Lifecycle callbacks are explicit in these tests, with no physical HA bus.
        self.started_callbacks = []

        def at_started(hass, callback):
            self.started_callbacks.append(callback)
            return Mock()

        if hasattr(compatibility, "async_at_started"):
            self.enterContext(patch.object(compatibility, "async_at_started", side_effect=at_started))
        self.dispatch = self.enterContext(patch.object(core, "async_dispatcher_send"))

    async def asyncTearDown(self):
        for support in self.compatibilities:
            support.close(stopping=True)
        for coordinator in self.coordinators:
            coordinator._async_stop()
        for cleanup in reversed(self.cleanups):
            cleanup()
        for task in self.hass.tasks:
            if not task.done():
                task.cancel()
        if self.hass.tasks:
            await asyncio.gather(*self.hass.tasks, return_exceptions=True)
        self.manager.async_stop()
        contract.CentralBluetoothManager.manager = self.old_manager
        # Also repair the module reference if a deliberately unsupported fixture
        # prevented normal shutdown in a failing assertion.
        core.bluetooth = self.native_bluetooth

    async def support(self):
        result = compatibility.IBeaconCompatibility(self.hass)
        self.compatibilities.append(result)
        await result.async_install()
        return result

    def receiver(self, number=1):
        receiver = type("FixtureReceiver", (), {})()
        receiver.entry = SimpleNamespace(
            entry_id=f"plumage-receiver-{number}", state=ConfigEntryState.LOADED,
            async_on_state_change=Mock(return_value=Mock()),
        )
        receiver._scanner = None
        return receiver

    async def coordinator(self):
        result = core.IBeaconCoordinator(self.hass, self.hub, Mock())
        await result._ibeacon_parser.async_setup()
        self.coordinators.append(result)
        return result

    def feed(self, *, connectable=False, source="02:00:00:00:01:01", age=1000):
        scanner = contract.habluetooth.BaseHaRemoteScanner(source, "Fixture receiver", connectable=connectable)
        self.cleanups.append(scanner.async_setup())
        self.cleanups.append(self.manager.async_register_scanner(scanner))
        self.scanners.append(scanner)
        scanner._async_on_raw_advertisement(
            contract.BEACON_ADDRESS, -59, contract.BEACON_RAW,
            {"source": source}, monotonic_time_coarse() - age,
        )
        return scanner, self.manager.received[-1]

    def process(self, coordinator, info):
        coordinator._async_update_ibeacon(info, self.native_bluetooth.BluetoothChange.ADVERTISEMENT)
        identity = f"{contract.BEACON_UUID}_7_42_{contract.BEACON_ADDRESS}"
        self.assertIn(identity, coordinator._last_ibeacon_advertisement_by_unique_id)
        return identity

    def expire(self, scanner):
        scanner._async_expire_devices()
        self.assertNotIn(contract.BEACON_ADDRESS, scanner.discovered_device_timestamps)
        self.manager._async_check_unavailable()
        self.assertIsNone(self.manager.async_last_service_info(contract.BEACON_ADDRESS, False))

    def unavailable_calls(self, identity):
        return [call for call in self.dispatch.call_args_list
                if call.args[1] == core.signal_unavailable(identity)]

    async def test_genuine_default_connectable_callback_misses_passive_expiry(self):
        self.assertTrue(inspect.signature(self.public_function).parameters["connectable"].default)
        self.assertEqual(compatibility._registration_mode(core), "required")
        coordinator = await self.coordinator()
        scanner, info = self.feed()
        identity = self.process(coordinator, info)
        self.assertIn(contract.BEACON_ADDRESS, coordinator._unavailable_trackers)
        self.expire(scanner)
        self.assertEqual(self.unavailable_calls(identity), [])
        self.assertIn(contract.BEACON_ADDRESS, coordinator._unavailable_trackers)

    async def test_scoped_proxy_dispatches_native_unavailable_for_passive_expiry(self):
        support = await self.support()
        receiver = self.receiver()
        support.receiver_started(receiver)
        self.assertIsNot(core.bluetooth, self.native_bluetooth)
        self.assertIs(sys.modules["homeassistant.components.bluetooth"], self.native_bluetooth)
        self.assertIs(self.native_bluetooth.async_track_unavailable, self.public_function)
        self.assertIs(self.api.async_track_unavailable, self.public_function)
        coordinator = await self.coordinator()
        scanner, info = self.feed()
        identity = self.process(coordinator, info)
        self.expire(scanner)
        self.assertEqual(len(self.unavailable_calls(identity)), 1)
        self.assertNotIn(contract.BEACON_ADDRESS, coordinator._unavailable_trackers)
        self.assertTrue(self.public_function.__module__.startswith("homeassistant.components.bluetooth"))

    async def test_connectable_beacons_still_expire_via_native_coordinator(self):
        support = await self.support()
        support.receiver_started(self.receiver())
        coordinator = await self.coordinator()
        scanner, info = self.feed(connectable=True)
        identity = self.process(coordinator, info)
        self.expire(scanner)
        self.assertEqual(len(self.unavailable_calls(identity)), 1)
        self.assertNotIn(contract.BEACON_ADDRESS, coordinator._unavailable_trackers)

    async def test_passive_sighting_keeps_identity_available_after_connectable_source_expires(self):
        support = await self.support()
        support.receiver_started(self.receiver())
        coordinator = await self.coordinator()
        connectable, info = self.feed(connectable=True, source="02:00:00:00:01:01")
        identity = self.process(coordinator, info)
        passive, info = self.feed(connectable=False, source="02:00:00:00:02:01")
        self.process(coordinator, info)
        connectable._async_expire_devices()
        self.manager._async_check_unavailable()
        self.assertEqual(self.unavailable_calls(identity), [])
        self.assertIn(contract.BEACON_ADDRESS, coordinator._unavailable_trackers)
        self.assertIsNotNone(self.manager.async_last_service_info(contract.BEACON_ADDRESS, False))
        self.expire(passive)
        self.assertEqual(len(self.unavailable_calls(identity)), 1)

    async def test_native_entry_rebuild_waits_for_scanner_and_start_then_runs_once(self):
        support = await self.support()
        receiver = self.receiver()
        support.receiver_started(receiver)
        self.assertFalse(support.ready)
        self.hass.config_entries.async_reload.assert_not_awaited()
        receiver._scanner = Mock()
        support.scanner_ready(receiver)
        self.hass.config_entries.async_reload.assert_not_awaited()
        self.assertEqual(len(self.started_callbacks), 1)
        self.started_callbacks[0](self.hass)
        await support._task
        self.assertTrue(support.ready)
        self.assertEqual(support.view()["reload_count"], 1)
        self.hass.config_entries.async_reload.assert_awaited_once_with(self.hub.entry_id)
        support.scanner_ready(receiver)
        self.assertIsNone(support._task)
        support.receiver_stopped(receiver)
        self.assertIs(core.bluetooth, self.native_bluetooth)
        await support._task
        self.assertEqual(self.hass.config_entries.async_reload.await_count, 2)
        self.assertFalse(support.ready)

    async def test_native_entry_rebuild_waits_for_receiver_entry_loaded(self):
        support = await self.support()
        receiver = self.receiver()
        receiver.entry.state = ConfigEntryState.SETUP_IN_PROGRESS
        support.receiver_started(receiver)
        self.started_callbacks[0](self.hass)
        receiver._scanner = Mock()
        support.scanner_ready(receiver)
        self.hass.config_entries.async_reload.assert_not_awaited()
        self.assertIsNone(support._task)
        receiver.entry.async_on_state_change.assert_called_once()
        cancel_listener = receiver.entry.async_on_state_change.return_value
        cancel_listener.assert_not_called()
        receiver.entry.state = ConfigEntryState.LOADED
        receiver.entry.async_on_state_change.call_args.args[0]()
        # HA is still iterating its listener list until this callback returns.
        cancel_listener.assert_not_called()
        self.assertFalse(self.hass.background_calls[-1][1]["eager_start"])
        await support._task
        cancel_listener.assert_called_once()
        self.assertTrue(support.ready)
        self.hass.config_entries.async_reload.assert_awaited_once_with(self.hub.entry_id)

    async def test_zero_native_entries_finishes_task_and_allows_later_revision(self):
        self.hass.config_entries.async_entries.return_value = []
        support = await self.support()
        receiver = self.receiver()
        receiver._scanner = Mock()
        support.receiver_started(receiver)
        support.scanner_ready(receiver)
        self.started_callbacks[0](self.hass)
        await support._task
        self.assertIsNone(support._task)
        self.assertTrue(support.ready)
        self.hass.config_entries.async_reload.assert_not_awaited()
        support.receiver_stopped(receiver)
        self.assertIsNotNone(support._task)
        await support._task
        self.assertIsNone(support._task)
        self.assertEqual(len(self.hass.tasks), 2)
        self.assertFalse(support.ready)
        self.assertIs(core.bluetooth, self.native_bluetooth)

    async def test_shutdown_after_inspection_does_not_install_proxy(self):
        support = await self.support()
        self.hass.is_stopping = True
        support.receiver_started(self.receiver())
        self.assertIs(core.bluetooth, self.native_bluetooth)
        self.assertFalse(support.applied)
        self.assertFalse(support.ready)
        self.assertIsNone(support._task)
        self.assertEqual(self.started_callbacks, [])
        self.hass.bus.async_listen_once.assert_not_called()
        self.assertIs(self.api.async_track_unavailable, self.public_function)

    async def test_consumed_stop_listener_is_not_removed_twice(self):
        support = await self.support()
        support.receiver_started(self.receiver())
        removed_by_one_time_bus = self.hass.bus.async_listen_once.return_value
        support._on_stop(Mock())
        removed_by_one_time_bus.assert_not_called()
        self.assertIs(core.bluetooth, self.native_bluetooth)
        self.assertFalse(support.ready)

    async def test_unload_and_readd_during_reload_rebuilds_final_proxy_revision(self):
        support = await self.support()
        first, second = self.receiver(1), self.receiver(2)
        first._scanner = second._scanner = Mock()
        first_entered, release_first = asyncio.Event(), asyncio.Event()
        second_entered, release_second = asyncio.Event(), asyncio.Event()
        reload_calls = []

        async def reload(entry_id):
            reload_calls.append(entry_id)
            if len(reload_calls) == 1:
                first_entered.set()
                await release_first.wait()
            else:
                second_entered.set()
                await release_second.wait()
            return True

        self.hass.config_entries.async_reload.side_effect = reload
        support.receiver_started(first)
        support.scanner_ready(first)
        self.started_callbacks[0](self.hass)
        worker = support._task
        await asyncio.wait_for(first_entered.wait(), 1)
        support.receiver_stopped(first)
        self.assertIs(core.bluetooth, self.native_bluetooth)
        self.assertFalse(support.ready)
        support.receiver_started(second)
        support.scanner_ready(second)
        self.assertIs(core.bluetooth, support._proxy)
        self.assertIs(support._task, worker)
        self.assertFalse(support.ready)
        release_first.set()
        await asyncio.wait_for(second_entered.wait(), 1)
        self.assertFalse(support.ready)
        self.assertNotEqual(support._revision, support._rebuilt_revision)
        release_second.set()
        await worker
        self.assertTrue(support.ready)
        self.assertEqual(support._revision, support._rebuilt_revision)
        self.assertEqual(support.reload_count, 2)
        self.assertIsNone(support._task)
        self.assertEqual(reload_calls, [self.hub.entry_id, self.hub.entry_id])

    async def test_proxy_lifetime_is_idempotent_and_last_receiver_restores_module(self):
        support = await self.support()
        first, second = self.receiver(1), self.receiver(2)
        support.receiver_started(first)
        proxy = core.bluetooth
        support.receiver_started(first)
        support.receiver_started(second)
        self.assertIs(core.bluetooth, proxy)
        support.receiver_stopped(first)
        self.assertIs(core.bluetooth, proxy)
        support.receiver_stopped(first)
        self.assertIs(core.bluetooth, proxy)
        support.receiver_stopped(second)
        self.assertIs(core.bluetooth, self.native_bluetooth)
        support.close(stopping=True)
        support.close(stopping=True)
        self.assertIs(core.bluetooth, self.native_bluetooth)
        self.assertIs(self.api.async_track_unavailable, self.public_function)

    async def test_explicit_native_fix_skips_wrapper(self):
        native_source = '''def _async_update_ibeacon_with_unique_address(self, group_id, service_info, ibeacon_advertisement):
    address = service_info.address
    self._unavailable_trackers[address] = bluetooth.async_track_unavailable(
        self.hass, self._async_handle_unavailable, address, connectable=False
    )
'''
        with patch.object(compatibility.inspect, "getsource", return_value=native_source):
            self.assertEqual(compatibility._registration_mode(core), "native")
            support = await self.support()
            support.receiver_started(self.receiver())
        self.assertIs(core.bluetooth, self.native_bluetooth)
        self.assertEqual(support.view()["mode"], "native")

    async def test_native_api_default_false_skips_wrapper(self):
        original = self.public_function

        def fixed_api(hass, callback, address, connectable=False):
            return original(hass, callback, address, connectable=connectable)

        with patch.object(self.native_bluetooth, "async_track_unavailable", fixed_api):
            self.assertEqual(compatibility._registration_mode(core), "native")
            support = await self.support()
            support.receiver_started(self.receiver())
            coordinator = await self.coordinator()
            scanner, info = self.feed()
            identity = self.process(coordinator, info)
            self.expire(scanner)
            self.assertEqual(len(self.unavailable_calls(identity)), 1)
        self.assertIs(core.bluetooth, self.native_bluetooth)
        self.assertEqual(support.view()["mode"], "native")

    async def test_failed_native_entry_reload_keeps_forwarding_unready(self):
        support = await self.support()
        receiver = self.receiver()
        receiver._scanner = Mock()
        self.hass.config_entries.async_reload.return_value = False
        support.receiver_started(receiver)
        support.scanner_ready(receiver)
        self.started_callbacks[0](self.hass)
        await support._task
        self.assertFalse(support.ready)
        self.assertTrue(support.error)
        self.assertEqual(support.view()["reload_count"], 0)
        self.assertTrue(support.view()["reload_pending"])

    async def test_explicit_connectable_argument_is_preserved_by_scoped_proxy(self):
        support = await self.support()
        support.receiver_started(self.receiver())
        scanner, _ = self.feed()
        called = Mock()
        cancel = core.bluetooth.async_track_unavailable(
            self.hass, called, contract.BEACON_ADDRESS, connectable=True,
        )
        self.addCleanup(cancel)
        self.expire(scanner)
        called.assert_not_called()
        self.assertIs(self.api.async_track_unavailable, self.public_function)

    async def test_unknown_core_registration_fails_closed_without_global_change(self):
        with patch.object(compatibility.inspect, "getsource", side_effect=OSError("fixture unavailable source")):
            self.assertEqual(compatibility._registration_mode(core), "unsupported")
            support = await self.support()
            support.receiver_started(self.receiver())
        self.assertIs(core.bluetooth, self.native_bluetooth)
        self.assertFalse(support.ready)
        self.assertTrue(support.error)
        self.assertIs(self.api.async_track_unavailable, self.public_function)


if __name__ == "__main__":
    unittest.main()
