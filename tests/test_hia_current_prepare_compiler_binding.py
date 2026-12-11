"""Current prepare history keeps actual custody and original strict checks."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import hia_current_prepare_compiler_binding as binding
from tools import hia_native_final_proof_consumer_prepare as outer

ROOT = Path(__file__).resolve().parents[1]


class CurrentPrepareCompilerBindingTests(unittest.TestCase):
    def test_four_complete_edges_preserve_actual_descriptors_and_two_prior_edges(self):
        selected = binding.CurrentPrepareInputs(ROOT)
        self.assertEqual(set(selected.current), set(binding.NATIVE_PATHS))
        self.assertEqual(set(binding.NATIVE_PATHS) & set(outer.NDU_CURRENT_PATHS),
                         set(binding.OVERLAPPING_PATHS))
        for name in binding.NATIVE_PATHS:
            self.assertEqual(selected.physical.rows[name][0], (ROOT / name).read_bytes())
            self.assertEqual(selected.historical_read(name), selected.previous[name])
            self.assertEqual(binding.admission.TRANSFORMS[name](selected.previous[name]),
                             selected.current[name])
            self.assertNotEqual(selected.current[name], selected.previous[name])
        for name in binding.OVERLAPPING_PATHS:
            old = outer.previous.prepare_admission.predecessor(name, selected.previous[name])
            self.assertEqual(outer.pin(old), tuple(outer.previous.RELATION_PINS[name]["before"]))
        selected.verify()

    def test_component_source_product_receipts_keep_their_exact_qualification_scope(self):
        selected = binding.CurrentPrepareInputs(ROOT)
        record = selected.record()
        self.assertEqual(record["recorded_current_images"], binding.IMAGE_PINS)
        self.assertEqual(record["recorded_native_compiles"], 4)
        self.assertEqual(record["complete_source_edges"], 4)
        self.assertTrue(record["source_and_recorded_product_binding_verified"])
        for name in ("composed_generation_library_binding_verified", "physical_capture_rewritten",
                     "historical_source_published", "historical_qualification_transferred",
                     "native_execution_claimed", "complete_generation_semantics_qualified",
                     "whole_cold_qualified", "whole_native_delivery_qualified"):
            self.assertIs(record[name], False)
        self.assertEqual(len(selected.report["native_compiles"]), 4)
        altered = deepcopy(selected.report)
        altered["native_compiles"][0]["receipt"]["source_sha256"] = "0" * 64
        selected.report = altered
        with self.assertRaisesRegex(ValueError, "receipt chain differs"):
            selected._check_component()
        with self.assertRaisesRegex(ValueError, "evidence data changed"):
            selected.verify()

    def test_historical_or_incomplete_bytes_cannot_become_current_captures(self):
        selected = binding.CurrentPrepareInputs(ROOT)
        for name in binding.NATIVE_PATHS:
            for raw in (selected.previous[name], selected.current[name][:-1],
                        selected.current[name] + b"\n"):
                with self.subTest(path=name, size=len(raw)), self.assertRaisesRegex(
                        ValueError, "callback differs from actual complete bytes"):
                    binding.CurrentPrepareInputs(ROOT, lambda item:
                        raw if item == name else (ROOT / item).read_bytes())
        selected.verify()

    def test_terminal_callback_and_historical_maps_are_immutable(self):
        changes = {}
        selected = binding.CurrentPrepareInputs(ROOT, lambda name:
            changes.get(name, (ROOT / name).read_bytes()))
        name = binding.admission.PACKER
        changes[name] = selected.previous[name]
        with self.assertRaisesRegex(ValueError, "terminal callback differs"):
            selected.verify()
        changes.clear()
        raw = selected.previous[name]
        selected.previous[name] = raw + b"\n"
        with self.assertRaisesRegex(ValueError, "historical source selection changed"):
            selected.verify()
        selected.previous[name] = raw
        selected.verify()

    def test_modified_loaded_author_functions_are_refused(self):
        for name in ("predecessor", "adapter_transform", "check_program"):
            with self.subTest(function=name), patch.object(binding.admission, name, lambda *a: b""):
                with self.assertRaisesRegex(ValueError, "complete NDU function differs"):
                    binding.CurrentPrepareInputs(ROOT)
        with patch.object(binding.admission, "wrappers", lambda *a: b""):
            with self.assertRaisesRegex(ValueError, "author module or function identity differs"):
                binding.CurrentPrepareInputs(ROOT)

    def test_complete_policy_ast_keeps_every_original_assertion(self):
        raw = outer.checked_previous()
        selected = binding._selected_policy_program(raw)
        original = ast.parse(raw)
        calls = lambda node, name: [item for item in ast.walk(node)
            if isinstance(item, ast.Call) and isinstance(item.func, ast.Name) and item.func.id == name]
        self.assertEqual(len(calls(selected, "_prepare_retained_source")), 3)
        self.assertEqual(len(calls(selected, "_prepare_actual_source")), 1)
        self.assertEqual(len(calls(selected, "require")), len(calls(original, "require")))
        bad = raw.replace(b"raw=self.policy_captures[name]", b"raw=self.take(name)", 1)
        with self.assertRaisesRegex(ValueError, "comparison/assignment domain differs"):
            binding._selected_policy_program(bad)

    def test_composed_reader_keeps_all_original_code_and_actual_current_maps(self):
        modules = (outer, outer.previous, outer.previous.previous, binding.admission)
        before = [(module, outer.HISTORY._namespace(module)) for module in modules]
        Reader = binding.make_reader(outer)
        selected = Reader(ROOT)
        self.assertEqual(len(selected.current_files), 28)
        self.assertEqual(set(selected.current_files), set(outer.NDU_CURRENT_PATHS) | set(binding.NATIVE_PATHS))
        self.assertTrue(binding.checked_preimages(selected.current_files, selected.previous_files))
        for name in selected.current_files:
            self.assertEqual(selected.current_files[name], (ROOT / name).read_bytes())
            self.assertEqual(selected.physical.rows[name][0], selected.current_files[name])
            self.assertEqual(selected.read(name), selected.previous_files[name])
        record = selected.prepare_compiler_record()
        self.assertEqual(record["complete_relation_edges"], 30)
        self.assertEqual(record["complete_unique_paths"], 28)
        self.assertEqual(record["retained_unique_paths"], 26)
        for module, snapshot in before:
            outer.HISTORY._verify_namespace(module, snapshot)
        bad = dict(selected.previous_files)
        bad[binding.admission.ADAPTER] += b"\n"
        with self.assertRaises(ValueError):
            binding.checked_preimages(selected.current_files, bad)
        selected.previous_files[binding.admission.PACKER] += b"\n"
        with self.assertRaisesRegex(ValueError, "composed current/historical maps changed"):
            selected.verify()

    def test_original_policy_pins_and_raw_current_rejection_remain_strict(self):
        selected = binding.CurrentPrepareInputs(ROOT)
        for name in binding.OVERLAPPING_PATHS:
            self.assertEqual(outer.pin(selected.previous[name]),
                             tuple(outer.previous.RELATION_PINS[name]["after"]))
            with self.assertRaisesRegex(ValueError, "unregistered current prepare source"):
                outer.previous.prepare_admission.predecessor(name, selected.current[name])
        self.assertEqual(outer.pin(Path(outer.previous.__file__).read_bytes()), outer.PREVIOUS_PIN)


if __name__ == "__main__":
    unittest.main()
