"""Current NDU consumers retain the sealed loader and every original graph."""
import ast
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from tools import hia_native_final_proof_consumer_prepare as current
from tools import hia_background_error_status as status
ROOT = Path(__file__).resolve().parents[1]

class CurrentNduReleaseBindingTests(unittest.TestCase):
    def test_original_loader_stays_strict_and_current_selection_runs_every_assertion(self):
        raw = (ROOT / current.NDU_BINDING_SOURCE).read_bytes()
        self.assertEqual(current.pin(raw), current.NDU_BINDING_PIN)
        with self.assertRaisesRegex(ValueError, "complete current strict NDU contract differs"):
            current.NDU_BINDING.load_profile(ROOT)
        selected = current.CurrentNduInputs(ROOT)
        actual = selected.load_profile(ROOT)
        self.assertEqual(actual, json.loads((ROOT / current.NDU_BINDING.PROFILE_PATH).read_bytes()))
        self.assertEqual(selected.loader_checks, 1)
        self.assertEqual((ROOT / current.NDU_BINDING_SOURCE).read_bytes(), raw)
        selected.verify()

    def test_all_seven_predecessors_roundtrip_with_current_capture_rows(self):
        selected = current.CurrentNduInputs(ROOT)
        self.assertEqual(set(selected.previous), set(current.NDU_PATHS))
        self.assertEqual(len(selected.previous), 7)
        for name, old in selected.previous.items():
            relation = selected.constructor_profile["source_relations"][name]
            self.assertEqual(current.NDU_CONSTRUCTOR.predecessor(selected.current[name], relation), old)
            self.assertEqual(current.NDU_CONSTRUCTOR.project(old, relation, reverse=False), selected.current[name])
            self.assertEqual(selected.physical.rows[name][0], (ROOT / name).read_bytes())
            self.assertNotEqual(old, selected.physical.rows[name][0])
        self.assertEqual(current.NDU_STRICT.pin(selected.pre_strict_rank), current.NDU_STRICT.PREVIOUS_RANK)
        record = selected.record()
        self.assertEqual(record["actual_rank"], current.NDU_CONSTRUCTOR.CURRENT_RANK)
        self.assertEqual(record["strict_predecessor"], current.NDU_STRICT.CURRENT_RANK)
        for name in ("physical_capture_rewritten", "historical_source_published",
                     "historical_qualification_transferred", "native_execution_claimed",
                     "whole_cold_qualified", "whole_native_delivery_qualified"):
            self.assertIs(record[name], False)

    def test_old_or_corrupt_callback_inputs_cannot_become_current_descriptors(self):
        selected = current.CurrentNduInputs(ROOT)
        for name in current.NDU_PATHS:
            for raw in (selected.previous[name], selected.current[name][:-1],
                        selected.current[name] + b"\0"):
                with self.subTest(path=name, size=len(raw)), self.assertRaises(ValueError):
                    current.CurrentNduInputs(ROOT, lambda item:
                        raw if item == name else (ROOT / item).read_bytes())
        selected.verify()

    def test_terminal_callback_and_historical_map_drift_are_rejected(self):
        changes = {}
        selected = current.CurrentNduInputs(ROOT, lambda name:
            changes.get(name, (ROOT / name).read_bytes()))
        name = current.NDU_CONSTRUCTOR.RANK
        changes[name] = selected.previous[name]
        with self.assertRaisesRegex(ValueError, "terminal NDU callback differs"):
            selected.verify()
        changes.clear()
        before = selected.previous[name]
        selected.previous[name] = before + b"\n"
        with self.assertRaisesRegex(ValueError, "historical selection changed"):
            selected.verify()
        selected.previous[name] = before
        selected.verify()

    def test_replaced_loaded_original_functions_are_rejected(self):
        for module, name in ((current.NDU_BINDING, "load_profile"),
                             (current.NDU_STRICT, "retained_contract"),
                             (current.NDU_CONSTRUCTOR, "predecessor")):
            with self.subTest(module=module.__name__, function=name):
                with patch.object(module, name, lambda *args, **kwargs: {}):
                    with self.assertRaisesRegex(ValueError, "complete NDU function differs"):
                        current.CurrentNduInputs(ROOT)


    def test_complete_prepare_ast_keeps_both_profile_reads_and_original_body(self):
        binding = current.previous.previous.BINDING
        source = (ROOT / status.SELF).read_bytes()
        original = binding.selected_function(source, "prepare")
        chosen = current._profile_call_program(original, "retained.load_profile(root)",
                                               "_current_ndu_profile(root)", 2)
        target = ast.dump(ast.parse("_current_ndu_profile(root)", mode="eval").body,
                          include_attributes=False)
        self.assertEqual(sum(ast.dump(node, include_attributes=False) == target
                             for node in ast.walk(chosen)), 2)
        for wrong in (1, 3):
            with self.assertRaises(ValueError):
                current._profile_call_program(original, "retained.load_profile(root)",
                                              "_current_ndu_profile(root)", wrong)
        with self.assertRaises(ValueError):
            current._profile_call_program(chosen, "retained.load_profile(root)",
                                          "_current_ndu_profile(root)", 2)

    def test_complete_proof_author_reproduces_current_outputs_without_global_changes(self):
        modules = (current.PROOF, current.NDU_BINDING, current.NDU_STRICT, current.NDU_CONSTRUCTOR)
        before = [(module, current.HISTORY._namespace(module)) for module in modules]
        output, record = current.proof_generated(include_selection=True)
        self.assertEqual(set(output), {current.PROOF.RECIPE, current.PROOF.SOURCE_TABLE})
        for name, raw in output.items():
            self.assertEqual(raw, (ROOT / name).read_bytes())
        self.assertEqual(record["retained_loader_checks"], 1)
        table = record["proof_table_selection"]
        self.assertEqual(table["actual_current"], table["returned_current"])
        self.assertNotEqual(table["actual_current"], table["historical_proof"])
        self.assertTrue(table["complete_inverse_and_forward_verified"])
        for module, snapshot in before:
            current.HISTORY._verify_namespace(module, snapshot)

    def test_proof_author_refuses_historical_table_as_actual_current_input(self):
        from tools import hia_native_final_source_profile as author
        tables = author.stage_tables()
        for raw in (tables["proof_37"], tables["retained_37"],
                    tables["combined_36_proof_register"] + b"\n"):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                current.proof_generated(lambda name:
                    raw if name == current.PROOF.SOURCE_TABLE else (ROOT / name).read_bytes())

    def test_current_reader_preserves_nineteen_rows_and_adds_exact_seven(self):
        selected = current.CurrentNduReader(ROOT)
        self.assertEqual(len(current.DEPOT_CURRENT_PATHS), 19)
        self.assertEqual(len(current.NDU_CURRENT_PATHS), 26)
        self.assertEqual(set(selected.current_files), set(current.NDU_CURRENT_PATHS))
        self.assertEqual(set(selected.previous_files), set(current.NDU_CURRENT_PATHS))
        self.assertTrue(current.checked_ndu_preimages(selected.current_files,
                                                     selected.previous_files))
        for name in current.NDU_CURRENT_PATHS:
            self.assertEqual(selected.read(name), selected.previous_files[name])
            self.assertEqual(selected.physical.rows[name][0], (ROOT / name).read_bytes())
        bad = dict(selected.previous_files)
        bad[current.NDU_CONSTRUCTOR.RANK] += b"\n"
        with self.assertRaises(ValueError):
            current.checked_ndu_preimages(selected.current_files, bad)
        selected.verify()

    def test_current_prepare_runs_all_fourteen_bindings_and_both_original_loader_checks(self):
        captured = current.Capture(ROOT)
        for stage in current.NDU_BINDING.STAGES:
            captured.read(current.NDU_BINDING.BOOT + "release_stage_" + stage + ".hiastd")
        result = current.prepare(ROOT, write=False)
        self.assertEqual(result["retained_preparation"]["retained_graphs_replayed"], 14)
        self.assertEqual(result["native_final_ndu_binding_selection"]["retained_loader_checks"], 2)
        self.assertEqual(len(result["native_final_ndu_source_selection"]["historical_predecessors"]), 7)
        self.assertIs(result["physical_capture_rewritten"], False)
        captured.verify()

def load_tests(loader, tests, pattern):
    from tests.hia_current_ndu_release_scope import select
    return select(loader, tests, pattern, CurrentNduReleaseBindingTests)


if __name__ == "__main__":
    unittest.main()
