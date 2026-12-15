"""New-entry appearance selection and the real acknowledged pack delivery path."""

import ast
import base64
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).parents[1] / "custom_components/plumage"
NAME = "_plumage_default_appearance_contract"
package = ModuleType(NAME)
package.__path__ = [str(ROOT)]
sys.modules[NAME] = package


def load(child):
    spec = importlib.util.spec_from_file_location(f"{NAME}.{child}", ROOT / f"{child}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


const = load("const")
visual_packs = load("visual_packs")


def flow_function(name, namespace, parent=None):
    """Run the source function without unrelated HA flow registration/setup."""
    tree = ast.parse((ROOT / "config_flow.py").read_text())
    body = next(node.body for node in tree.body if isinstance(node, ast.ClassDef) and node.name == parent) if parent else tree.body
    node = next(node for node in body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name)
    node.decorator_list = []
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), node], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(ROOT / "config_flow.py"), "exec"), namespace)
    return namespace[name]


class DefaultAppearanceTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.namespace = {name: value for name, value in vars(const).items() if not name.startswith("_")}
        self.namespace["cards"] = SimpleNamespace(
            limit_settings=lambda *_args: None, camera_settings=lambda *_args: None,
            settings_lock=lambda *_args: None, room_settings=lambda *_args: None,
        )
        self.options_from = flow_function("options_from", self.namespace)
        self.namespace["_title"] = lambda *_args: "Nest"

    async def test_verified_usb_new_entry_starts_with_porcelain(self):
        installer = SimpleNamespace(verified_session=Mock(return_value=SimpleNamespace(serial="SERIAL")))
        data = "test_usb_manager"
        usb = ModuleType(f"{NAME}.usb_install")
        usb.DATA = data
        self.namespace["__package__"] = NAME
        step = flow_function("async_step_usb", self.namespace, "PlumageConfigFlow")
        flow = SimpleNamespace(
            hass=SimpleNamespace(data={data: installer}),
            async_set_unique_id=AsyncMock(), _abort_if_unique_id_configured=Mock(),
            async_create_entry=Mock(return_value="created"),
        )
        with patch.dict(sys.modules, {usb.__name__: usb}):
            self.assertEqual(await step(flow, {"session_id": "verified-session"}), "created")
        options = flow.async_create_entry.call_args.kwargs["options"]
        self.assertEqual(options[const.CONF_VISUAL_PACK], "porcelain")
        self.assertEqual(options[const.CONF_ENTITIES], [])
        installer.verified_session.assert_called_once_with("verified-session")

    async def test_new_manual_entry_default_and_explicit_choices(self):
        step = flow_function("async_step_cards", self.namespace, "PlumageConfigFlow")
        flow = SimpleNamespace(_serial="SERIAL", hass=SimpleNamespace(), async_create_entry=Mock(return_value="created"))
        for supplied, expected in (({}, "porcelain"), ({"visual_pack": "aurora"}, "aurora"), ({"visual_pack": ""}, "")):
            with self.subTest(supplied=supplied):
                await step(flow, {"entities": ["light.room"], **supplied})
                options = flow.async_create_entry.call_args.kwargs["options"]
                self.assertEqual(options[const.CONF_VISUAL_PACK], expected)
                self.assertEqual(options[const.CONF_ENTITIES], ["light.room"])

    def test_existing_saves_do_not_acquire_or_replace_an_appearance(self):
        for before in ({}, {"visual_pack": ""}, {"visual_pack": "aurora"}):
            with self.subTest(before=before):
                saved = self.options_from({"entities": ["light.keep"], **before})
                self.assertEqual({key: value for key, value in saved.items() if key == "visual_pack"}, before)

    async def test_initial_porcelain_is_transferred_and_activated_by_existing_pack_protocol(self):
        catalog, errors = visual_packs.load_catalog()
        self.assertEqual(errors, [])
        pack = catalog[const.DEFAULT_VISUAL_PACK]
        entry = SimpleNamespace(data={"serial": "SERIAL"}, options={const.CONF_VISUAL_PACK: pack.id})
        manager = visual_packs.VisualPacks(SimpleNamespace(), entry)
        manager.catalog = catalog
        manager.capabilities = {"visual_packs": True, "renderer_api": 1}
        commands, transferred = [], bytearray()

        async def exchange(_job, command, _accepts):
            commands.append(command)
            if command["op"] == "status":
                manager.reported = {"state": "idle", "active": None, "installed": []}
            elif command["op"] == "begin":
                return {"state": "receiving", "offset": 0}
            elif command["op"] == "chunk":
                self.assertEqual(command["offset"], len(transferred))
                transferred.extend(base64.b64decode(command["data"]))
            elif command["op"] == "commit":
                manager.reported = {"state": "active", "active": {"sha256": pack.sha256}}
            return manager.reported

        manager._exchange = exchange
        with patch.object(visual_packs, "send_configuration_chime", new=AsyncMock()):
            await manager._reconcile()
        self.assertTrue(manager.supported)
        self.assertEqual(bytes(transferred), pack.data)
        self.assertEqual(commands[-1], {"op": "commit", "activate": True})
        self.assertEqual(manager.state, "active")
        self.assertIsNone(manager.error)

    async def test_untouched_existing_entry_keeps_device_appearance(self):
        entry = SimpleNamespace(data={"serial": "SERIAL"}, options={})
        manager = visual_packs.VisualPacks(SimpleNamespace(), entry)
        manager.reported = {"state": "active", "active": {"sha256": "a" * 64}}
        manager._exchange = AsyncMock(return_value=manager.reported)
        await manager._reconcile()
        self.assertEqual(manager._exchange.await_count, 1)
        self.assertEqual(manager._exchange.await_args.args[1], {"op": "status"})
        self.assertEqual(entry.options, {})


if __name__ == "__main__":
    unittest.main()
