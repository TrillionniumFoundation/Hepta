"""Physical custody controls for the two explicit reference-source histories."""
import ast
import json
from pathlib import Path
import tempfile
import types
import unittest

from tests import hia_reference_profile_current_bindings as binding
from tests import hia_reference_profile_history as history
from tests import hia_reference_profile_migration as migration

ROOT = Path(__file__).resolve().parents[1]


class CurrentReferenceBindingTests(unittest.TestCase):
    def capture_domain(self, name):
        captured = {}
        def take(path):
            raw = path.read_bytes()
            captured[path.relative_to(ROOT).as_posix()] = raw
            return raw
        actual = (ROOT / name).read_bytes()
        value = binding.reference_source(name, actual, take=take)
        return actual, value, captured

    def test_complete_two_source_relations_preserve_current_and_original_files(self):
        declarations = json.loads((ROOT / binding.FIXTURE).read_bytes())
        original = history.records()
        relation = json.loads((ROOT / migration.FIXTURE).read_bytes())
        for name in binding.PATHS:
            with self.subTest(name=name):
                actual, value, captured = self.capture_domain(name)
                self.assertEqual(binding.pin(actual), declarations["files"][name]["physical"])
                self.assertEqual(binding.pin(value), relation["files"][name]["original"])
                self.assertEqual(binding.pin(value), original[name]["current"])
                prior = history.restore(value, original[name])
                self.assertEqual(binding.pin(prior), original[name]["original"])
                for path, raw in captured.items():
                    self.assertEqual((ROOT / path).read_bytes(), raw)
                self.assertEqual((ROOT / name).read_bytes(), actual)

    def test_actual_current_test_modules_execute_their_complete_source(self):
        # Module initialization only: native build/call tests remain the
        # original selected product gates, and are not claimed by this control.
        for name in binding.PATHS:
            with self.subTest(name=name):
                actual = (ROOT / name).read_bytes()
                module = types.ModuleType("_actual_current_reference_input")
                module.__file__ = str(ROOT / name)
                module.__package__ = "tests"
                exec(compile(actual, module.__file__, "exec", dont_inherit=True), module.__dict__)
                expected = {node.name for node in ast.parse(actual).body
                            if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
                observed = {key for key, value in vars(module).items()
                            if isinstance(value, (types.FunctionType, type))
                            and value.__module__ == module.__name__}
                self.assertEqual(observed, expected)
                self.assertEqual((ROOT / name).read_bytes(), actual)

    def test_every_actual_authority_is_checked_at_capture_and_terminal_readback(self):
        for name in binding.PATHS:
            actual, _, captured = self.capture_domain(name)
            for changed in captured:
                for late in (False, True):
                    with self.subTest(name=name, changed=changed, late=late):
                        counts = {}
                        def take(path):
                            relative = path.relative_to(ROOT).as_posix()
                            raw = path.read_bytes()
                            counts[relative] = counts.get(relative, 0) + 1
                            if relative == changed and (not late or counts[relative] > 1):
                                return raw + b"\n"
                            return raw
                        with self.assertRaises(ValueError):
                            binding.reference_source(name, actual, take=take)
                        self.assertGreaterEqual(counts.get(changed, 0), 2 if late else 1)

    def test_other_source_values_cannot_replace_the_physical_current_domain(self):
        for name in binding.PATHS:
            actual, old, _ = self.capture_domain(name)
            for wrong in (actual + b"\n", actual[:-1], b"!" + actual[1:], old):
                with self.subTest(name=name, pin=binding.pin(wrong)), self.assertRaises(ValueError):
                    binding.reference_source(name, wrong)

    def test_physical_file_replacement_during_capture_is_refused(self):
        for name in (*binding.PATHS, binding.INTEGRATION_TEST):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                path = root / name
                path.parent.mkdir(parents=True)
                actual = (ROOT / name).read_bytes()
                path.write_bytes(actual)
                changed = []
                def take(selected):
                    raw = selected.read_bytes()
                    if selected == path and not changed:
                        replacement = selected.with_suffix(".replacement")
                        replacement.write_bytes(raw)
                        replacement.replace(selected)
                        changed.append(True)
                    return raw
                with self.assertRaisesRegex(ValueError, "changed during capture"):
                    if name == binding.INTEGRATION_TEST:
                        binding.original_test_source(root, actual, take=take)
                    else:
                        binding.reference_source(name, actual, root=root, take=take)
                self.assertEqual(changed, [True])
                self.assertEqual((ROOT / name).read_bytes(), actual)

    def test_original_test_wiring_has_a_complete_inverse_and_all_authorities_are_reread(self):
        from tests import hia_native_default_source_history as default
        name = binding.INTEGRATION_TEST
        actual = (ROOT / name).read_bytes()
        declaration = json.loads((ROOT / binding.FIXTURE).read_bytes())["integration_test"]
        prior = default.default_layer(ROOT, name, actual)
        self.assertEqual(binding.pin(prior), declaration["record"]["original"])
        captured = {}
        def capture(path):
            raw = path.read_bytes()
            captured[path.relative_to(ROOT).as_posix()] = raw
            return raw
        value = default.predecessor(ROOT, name, actual, take=capture)
        old = json.loads((ROOT / default.FIXTURE).read_bytes())["files"][name]
        self.assertEqual(binding.pin(value), old["original"])
        for changed in captured:
            for late in (False, True):
                with self.subTest(changed=changed, late=late):
                    counts = {}
                    def take(path):
                        relative = path.relative_to(ROOT).as_posix()
                        raw = path.read_bytes()
                        counts[relative] = counts.get(relative, 0) + 1
                        if relative == changed and (not late or counts[relative] > 1):
                            return raw + b"\n"
                        return raw
                    with self.assertRaises(ValueError):
                        default.predecessor(ROOT, name, actual, take=take)
                    self.assertGreaterEqual(counts.get(changed, 0), 2 if late else 1)
        self.assertEqual((ROOT / name).read_bytes(), actual)


if __name__ == "__main__":
    unittest.main()
