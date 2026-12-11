"""Only documented, exact-device HA ring actions; never real sound or BLE I/O."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

p = Path(__file__).parents[1] / 'custom_components/plumage/beacon_actions.py'
spec = importlib.util.spec_from_file_location('_beacon_actions_test', p)
actions = importlib.util.module_from_spec(spec)
import homeassistant.components as components

# The action uses the Bluetooth cache only; avoid loading USB or radio drivers.
bluetooth = ModuleType('homeassistant.components.bluetooth')
bluetooth.async_ble_device_from_address = Mock()
with patch.dict(sys.modules, {'homeassistant.components.bluetooth': bluetooth}), \
        patch.object(components, 'bluetooth', bluetooth, create=True):
    spec.loader.exec_module(actions)
ADDRESS = 'C0:00:00:00:00:01'
KEY = f'observed:{ADDRESS}'


class RingActionsTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.entity = SimpleNamespace(domain='button', platform='tile_ble', translation_key='ring',
                                      disabled_by=None, unique_id=f'{ADDRESS}_ring', entity_id='button.tag_ring')
        self.device = SimpleNamespace(id='tag', identifiers=set(),
                                      connections={(actions.dr.CONNECTION_BLUETOOTH, ADDRESS)})
        self.registry = SimpleNamespace(devices={'tag': self.device})
        self.hass = SimpleNamespace(states=SimpleNamespace(get=Mock(return_value=SimpleNamespace(state='unknown'))),
                                    services=SimpleNamespace(async_call=AsyncMock()))
        self.manager = SimpleNamespace(hass=self.hass, candidates={},
                                       approved={KEY: {'address': ADDRESS, 'identity': None}})
        self.patches = [patch.object(actions.dr, 'async_get', return_value=self.registry),
                        patch.object(actions.er, 'async_get', return_value=object()),
                        patch.object(actions.er, 'async_entries_for_device', return_value=[self.entity]),
                        patch.object(actions.bluetooth, 'async_ble_device_from_address', return_value=object())]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    async def test_description_is_read_only_and_explicit_action_calls_existing_integration_once(self):
        self.assertTrue(actions.describe(self.manager, KEY)['available'])
        self.hass.services.async_call.assert_not_awaited()
        await actions.async_ring(self.manager, KEY)
        self.hass.services.async_call.assert_awaited_once_with(
            'button', 'press', {'entity_id': 'button.tag_ring'}, blocking=True)

    async def test_labels_and_unrelated_devices_do_not_establish_ring_capability(self):
        for field, value in [('platform', 'mqtt'), ('translation_key', 'restart'),
                             ('unique_id', 'C0:00:00:00:00:02_ring'), ('disabled_by', 'user')]:
            with self.subTest(field=field):
                old = getattr(self.entity, field)
                setattr(self.entity, field, value)
                self.assertFalse(actions.describe(self.manager, KEY)['supported'])
                setattr(self.entity, field, old)
        self.device.connections = {(actions.dr.CONNECTION_BLUETOOTH, 'C0:00:00:00:00:02')}
        self.assertFalse(actions.describe(self.manager, KEY)['supported'])
        self.hass.services.async_call.assert_not_awaited()

    async def test_advertisement_only_coverage_does_not_promise_a_connection_or_sound(self):
        with patch.object(actions.bluetooth, 'async_ble_device_from_address', return_value=None):
            value = actions.describe(self.manager, KEY)
            self.assertTrue(value['supported'])
            self.assertFalse(value['available'])
            self.assertEqual(value['reason'], 'no_connectable_receiver')
            with self.assertRaises(actions.HomeAssistantError):
                await actions.async_ring(self.manager, KEY)
        self.hass.services.async_call.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
