"""Current backend execution and a separately named historical source layer."""
import ast
from pathlib import Path
import tempfile
import types
import unittest

from tests import hia_native_default_host_binding_history as layer
from tests import hia_native_default_source_history as history

ROOT = Path(__file__).resolve().parents[1]


class NativeDefaultHostBindingHistoryTests(unittest.TestCase):
    def test_complete_current_to_default_to_original_chain(self):
        actual = (ROOT / layer.BACKEND).read_bytes()
        self.assertEqual(layer.pin(actual), layer.CURRENT)
        default = layer.default_source(ROOT, actual)
        self.assertEqual(layer.pin(default), layer.PRIOR)
        prior = history.predecessor(ROOT, layer.BACKEND, actual)
        self.assertEqual(layer.pin(prior), {
            "bytes": 4661, "sha256": "085e5fd1e8d8a9830326443b5b3ddc2e36e003fcaf94313ea4a68c3a09c74c72"})
        self.assertEqual((ROOT / layer.BACKEND).read_bytes(), actual)

    def test_actual_backend_executes_its_complete_current_module(self):
        actual = (ROOT / layer.BACKEND).read_bytes()
        self.assertEqual(layer.pin(actual), layer.CURRENT)
        module = types.ModuleType("_actual_pinned_host_binding_backend")
        module.__file__ = str(ROOT / layer.BACKEND)
        exec(compile(actual, module.__file__, "exec", dont_inherit=True), module.__dict__)
        expected = {node.name for node in ast.parse(actual).body if isinstance(node, ast.FunctionDef)}
        self.assertEqual({name for name, value in vars(module).items()
                          if isinstance(value, types.FunctionType) and value.__module__ == module.__name__}, expected)
        self.assertTrue(module._host_binding_distribution({"hia.host-binding": "true"}))
        self.assertFalse(module._host_binding_distribution(None))
        self.assertFalse(module._host_binding_distribution({"hia.host-binding": "false"}))
        for settings in (None, {}, {"hia.reference-wheel": "false"}, {"hia.host-binding": "false"}):
            self.assertEqual(module.get_requires_for_build_wheel(settings), [])
            self.assertEqual(module.get_requires_for_build_sdist(settings), [])
            self.assertEqual(module.get_requires_for_build_editable(settings), [])
        with self.assertRaises(ValueError):
            module._host_binding_distribution({"hia.host-binding": "true", "hia.reference-wheel": "true"})
        with self.assertRaises(ValueError):
            module.get_requires_for_build_editable({"hia.host-binding": "true"})
        self.assertEqual((ROOT / layer.BACKEND).read_bytes(), actual)

    def test_foreign_truncated_and_previous_source_cannot_replace_physical_current(self):
        actual = (ROOT / layer.BACKEND).read_bytes()
        prior = layer.default_source(ROOT, actual)
        for raw in (actual + b"\n", actual[:-1], b"!" + actual[1:], prior):
            with self.subTest(pin=layer.pin(raw)), self.assertRaises(ValueError):
                layer.default_source(ROOT, raw)

    def test_every_layer_authority_is_rechecked(self):
        actual = (ROOT / layer.BACKEND).read_bytes()
        for changed in (layer.BACKEND, layer.SOURCE, layer.FIXTURE, layer.HELPER, layer.DEFAULT_FIXTURE):
            with self.subTest(changed=changed):
                calls = {}
                def take(path):
                    name = path.relative_to(ROOT).as_posix()
                    raw = path.read_bytes()
                    calls[name] = calls.get(name, 0) + 1
                    return raw + b"\n" if name == changed and calls[name] > 1 else raw
                with self.assertRaises(ValueError):
                    history.predecessor(ROOT, layer.BACKEND, actual, take=take)
                self.assertGreater(calls.get(changed, 0), 1)

    def test_actual_physical_backend_change_during_read_is_refused(self):
        names = (layer.BACKEND, layer.SOURCE, layer.FIXTURE, layer.HELPER, layer.DEFAULT_FIXTURE)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
            actual = (root / layer.BACKEND).read_bytes()
            changed = []
            def take(path):
                raw = path.read_bytes()
                if path == root / layer.BACKEND and not changed:
                    path.write_bytes(raw + b"\n")
                    changed.append(True)
                return raw
            with self.assertRaisesRegex(ValueError, "changed during capture"):
                layer.default_source(root, actual, take=take)
            self.assertEqual(changed, [True])
            self.assertEqual((ROOT / layer.BACKEND).read_bytes(), actual)


if __name__ == "__main__":
    unittest.main()
