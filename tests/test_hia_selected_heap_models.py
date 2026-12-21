"""Coverage and refusal controls for the selected heap model cold replay."""
from pathlib import Path
import shutil
import json
import subprocess
import tempfile
import unittest

from tools.qualify_hia_selected_heap_models import (
    ROOT, MODELS, CLAIMS, assemble_models, dependencies, mutations, reviewed_code, qualify, run_kernel,
)


class SelectedHeapModelTests(unittest.TestCase):
    def copy_models(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for _, name, _, _ in MODELS:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        return root

    def test_all_twelve_models_and_201_theorems_have_one_external_import(self):
        source, names, files = assemble_models()
        self.assertEqual(len(files), 12)
        self.assertEqual(len(names), 201)
        self.assertTrue({
            "HiaObservedMemoryEvents.fits_chunk_before_offset",
            "HiaObservedMemoryEvents.fits_chunk_after_end",
            "HiaObservedMemoryEvents.fits_append_left",
            "HiaObservedMemoryEvents.fits_from_chunk",
            "HiaObservedMemoryEvents.all_fits_append_left",
            "HiaObservedMemoryEvents.all_fits_from_chunk",
        } <= set(names))
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual(source.count("#print axioms "), len(names))
        self.assertEqual([line for line in source.splitlines() if line.startswith("import ")],
                         ["import Lean.Elab.Tactic.Omega"])
        self.assertIn("HiaObservedMemoryWalk.every_memory_event_anchored", names)
        self.assertIn("HiaObservedHeapDeterminism.anchored_after_is_only_endpoint", names)
        self.assertIn("HiaObservedResourceHeap.walk_safe", names)
        self.assertIn("HiaObservedMemoryEndpoints.every_memory_event_endpoint_uniqueness", names)
        self.assertIn("HiaCapabilityCallCfg.repeat_cycle", names)

    def test_missing_or_modified_selected_model_cannot_reuse_old_qualification(self):
        root = self.copy_models()
        path = root / "formal/selected/HiaObservedHeapDeterminism.lean"
        original = path.read_bytes()
        path.write_bytes(original + b"\n-- changed input\n")
        with self.assertRaisesRegex(ValueError, "source changed"):
            assemble_models(root)
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            assemble_models(root)

    def test_dependency_identity_also_requires_exact_original_source(self):
        root = self.copy_models()
        path = root / "formal/HiaCapabilityBorrow.lean"
        path.write_bytes(path.read_bytes().replace(b"import HiaCapabilityLifecycle", b"import ExternalCache"))
        with self.assertRaisesRegex(ValueError, "source changed"):
            assemble_models(root)

    def test_incomplete_duplicate_or_unproved_axiom_inventory_is_rejected(self):
        name = "HiaObservedHeapDeterminism.walk_deterministic"
        good = "'" + name + "' depends on axioms: [propext, Quot.sound]\n"
        self.assertEqual(dependencies(good, [name])[name], ["propext", "Quot.sound"])
        for bad in ("", good + good, good.replace("Quot.sound", "sorryAx"),
                    good.replace("Quot.sound", "Unreviewed"), good + "error: rejected\n"):
            with self.subTest(log=bad), self.assertRaises(ValueError):
                dependencies(bad, [name])

    def test_semantic_controls_change_only_the_selected_guard_and_prefix(self):
        source, _, _ = assemble_models()
        controls = mutations(source)
        self.assertEqual(len(controls), 3)
        first, second, third = controls
        self.assertEqual(first[1], source.replace(
            "caps.all (fun child => decide (child.parent ≠ some c.name))", "true"))
        self.assertEqual(second[1], source.replace(
            "before_prefix : HiaObservedResourceHeap.Walk initial (actions.take occurrence.effect)",
            "before_prefix : HiaObservedResourceHeap.Walk initial (actions.take (occurrence.effect + 1))"))
        self.assertEqual(first[2], "HiaObservedResourceHeap.access_of_check")
        self.assertEqual(second[2], "HiaObservedMemoryWalk.anchored_of_coupled")
        self.assertEqual(third[1], source.replace(
            "Walk initial (actions.take occurrence.effect) observed → observed = occurrence.before.physical",
            "Walk initial (actions.take (occurrence.effect + 1)) observed → observed = occurrence.before.physical"))
        self.assertEqual(third[2], "HiaObservedMemoryEndpoints.endpoint_uniqueness_of_anchored")
        for _, changed, _ in controls:
            self.assertEqual(changed.count("#print axioms "), 201)
        with self.assertRaisesRegex(ValueError, "mutation site"):
            mutations(source.replace("before_prefix :", "different_prefix :"))

    def test_comment_inventory_is_not_changed_by_nested_or_line_comments(self):
        sample = "namespace A\n/- theorem hidden /- nested -/ more -/\n-- theorem hidden\ntheorem kept : True := by trivial\nend A\n"
        code = reviewed_code(sample)
        self.assertEqual(code.count("theorem"), 1)
        self.assertEqual(code.count("\n"), sample.count("\n"))
        with self.assertRaises(ValueError):
            reviewed_code("/- unfinished")

    def test_scope_does_not_grant_finite_or_machine_qualification(self):
        for field in ("original_finite_observation_gate_qualified", "all_repository_formal_models_qualified",
                      "python_checker_general_refinement_proved", "machine_or_hardware_refinement_proved",
                      "report_authorizes_execution"):
            self.assertIs(CLAIMS[field], False)

    def test_preflight_refusal_retains_a_rejected_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "output"
            report = qualify(root / "absent-lean", output, expected_head="1" * 40)
            self.assertIs(report["ok"], False)
            self.assertEqual(report["status"], "rejected")
            self.assertEqual(report["phase"], "preflight")
            self.assertEqual(report["error"]["type"], "FileNotFoundError")
            self.assertEqual(json.loads((output / "report.json").read_text()), report)
            with self.assertRaises(FileExistsError):
                qualify(root / "absent-lean", output, expected_head="1" * 40)
            self.assertEqual(json.loads((output / "report.json").read_text()), report)

    def test_timeout_keeps_partial_evidence_with_no_success_or_budget_extension(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "positive.lean"
            path.write_text("-- already reviewed model\n")
            def timed_out(executable, source):
                raise subprocess.TimeoutExpired([str(executable), str(source)], 60,
                                                output=b"partial kernel output", stderr=b"unfinished")
            with self.assertRaises(subprocess.TimeoutExpired):
                run_kernel(Path("lean"), path, timed_out)
            report = json.loads(path.with_suffix(".timeout.json").read_text())
            self.assertIsNone(report["returncode"])
            self.assertIs(report["timed_out"], True)
            self.assertEqual(report["timeout_seconds"], 60)
            self.assertEqual(path.with_suffix(".timeout.stdout").read_bytes(), b"partial kernel output")
            self.assertEqual(path.with_suffix(".timeout.stderr").read_bytes(), b"unfinished")

    def test_timeout_partial_retention_stays_inside_one_combined_mebibyte(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "positive.lean"
            def timed_out(executable, source):
                raise subprocess.TimeoutExpired([str(executable), str(source)], 60,
                                                output=b"x" * (1048576 + 1), stderr=b"later")
            with self.assertRaises(subprocess.TimeoutExpired):
                run_kernel(Path("lean"), path, timed_out)
            report = json.loads(path.with_suffix(".timeout.json").read_text())
            self.assertEqual(sum(row["retained_bytes"] for row in report["streams"].values()), 1048576)
            self.assertTrue(all(row["truncated"] for row in report["streams"].values()))


if __name__ == "__main__":
    unittest.main()
