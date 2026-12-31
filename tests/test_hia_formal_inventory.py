"""Fail-closed proof inventory, kernel dependency and archive-custody controls."""
from pathlib import Path
from hashlib import sha256
import shutil
import tempfile
import unittest
from unittest.mock import patch

from tools.qualify_hia_formal_inventory import (ROOT, MODELS, MODEL_SOURCE_SHA256, assemble_models,
                                              dependencies, checked_checkout_identity,
                                              prefix_mutation_documents)
from tools.install_hia_proof_checker import install


class FormalInventoryTests(unittest.TestCase):
    def test_dirty_wrong_and_same_tree_merge_sources_cannot_claim_expected_head(self):
        head, merge, tree = "1" * 40, "2" * 40, "3" * 40
        state = {"head": head, "tree": tree, "status": "", "files": {"model": "4" * 64}}
        result = checked_checkout_identity(state, head)
        self.assertEqual(result["head"], head)
        self.assertEqual(result["tracked_files"], 1)
        for bad in (dict(state, head=merge), dict(state, status=" M model\n")):
            with self.subTest(state=bad), self.assertRaises(ValueError):
                checked_checkout_identity(bad, head)
        for bad in ("main", head[:7], None):
            with self.subTest(expected=bad), self.assertRaises(ValueError):
                checked_checkout_identity(state, bad)

    def copy_models(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / "formal").mkdir()
        for name, _ in MODELS:
            shutil.copyfile(ROOT / "formal" / (name + ".lean"), root / "formal" / (name + ".lean"))
        return root

    def test_current_models_have_unique_complete_qualified_theorems(self):
        text, names, sources = assemble_models()
        original_sources = {path: value for path, value in sources.items()
                            if path != "formal/HiaScalarRecursivePrefix.lean"}
        original_names = [name for name in names if not name.startswith("HiaScalarRecursivePrefix.")]
        self.assertEqual(len(original_sources), 9)
        self.assertEqual(len(original_names), 126)
        self.assertEqual(len(sources), 10)
        self.assertEqual(len(names), 137)
        self.assertEqual(text.count("#print axioms "), len(names))
        self.assertEqual(text.count("import Lean.Elab.Tactic.Omega"), 1)
        self.assertIn("HiaCapabilityBorrow.trace_accessible_exclusive", names)
        self.assertIn("HiaCapabilityCalls.safe_permutation", names)
        self.assertIn("HiaCapabilityCallCfg.walk_safe", names)
        self.assertIn("HiaCapabilityCallCfg.repeat_cycle", names)

    def test_recursive_prefix_theorems_are_an_explicit_closed_inventory(self):
        _, names, sources = assemble_models()
        prefix = "HiaScalarRecursivePrefix."
        self.assertEqual(tuple(name for name in names if name.startswith(prefix)), tuple(prefix + name for name in (
            "related_observations", "zero_observes_no_next_step",
            "stop_on_final_event_preserves_reason", "first_trap_cannot_be_replaced",
            "absent_prior_trap_observes_current", "call_pushes_exact_callee",
            "depth_stop_still_observes_call", "root_return_finishes",
            "return_restores_saved_continuation", "one_event_agrees", "two_events_disagree")))
        self.assertEqual(MODELS[-1], ("HiaScalarRecursivePrefix", ("Lean.Elab.Tactic.Omega",)))
        self.assertEqual(sources["formal/HiaScalarRecursivePrefix.lean"],
                         MODEL_SOURCE_SHA256["HiaScalarRecursivePrefix"])
        root = self.copy_models()
        path = root / "formal/HiaScalarRecursivePrefix.lean"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "source profile changed"):
            assemble_models(root)

    def test_recursive_prefix_kernel_mutations_keep_the_original_theorem_statements(self):
        text, _, _ = assemble_models()
        mutations = prefix_mutation_documents(text)
        self.assertEqual(tuple(row[0] for row in mutations),
                         ("recursive_prefix_first_trap_changed", "recursive_prefix_depth_stop_changed"))
        before_new_model = text.index("namespace HiaScalarRecursivePrefix")
        for name, changed, theorem in mutations:
            self.assertNotEqual(changed, text)
            self.assertEqual(changed[:before_new_model], text[:before_new_model])
            self.assertIn("#print axioms " + theorem, changed)
            self.assertEqual(changed.count("#print axioms "), 137)
            self.assertNotIn("by sorry", changed)
        for bad in (text.replace("| some code => some code", "| some code => previous"),
                    text + "\n| some code => some code\n"):
            with self.assertRaisesRegex(ValueError, "mutation site differs"):
                prefix_mutation_documents(bad)

    def test_new_or_missing_model_cannot_silently_escape_the_gate(self):
        root = self.copy_models()
        path = root / "formal/Unreviewed.lean"
        path.write_text("theorem ignored : True := by trivial\n")
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            assemble_models(root)
        path.unlink()
        (root / "formal/HiaCapabilityBorrow.lean").unlink()
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            assemble_models(root)

    def test_custom_import_placeholder_and_fake_diagnostic_are_not_admitted(self):
        root = self.copy_models()
        path = root / "formal/HiaSelectedCore.lean"
        original = path.read_text()
        for suffix in ("\nimport Malicious\n", "\naxiom unsound : False\n",
                       "\n#eval IO.println \"fake proof output\"\n",
                       "\ntheorem placeholder : False := by sorry\n",
                       "\nnamespace AuditGap\nprivate axiom unchecked : False\n"
                       "  theorem hidden : False := unchecked\nend AuditGap\n",
                       "\nnamespace AuditGap\n@[implemented_by fake] theorem hidden : True := by trivial\nend AuditGap\n",
                       "\nnamespace AuditGap\ntheorem probe : True := by\n"
                       "  run_tac do\n    Lean.logInfo (String.mk ['o','k'])\n  trivial\nend AuditGap\n"):
            with self.subTest(suffix=suffix):
                path.write_text(original + suffix)
                # Exercise the lexical diagnostics too; the production path
                # independently refuses a changed source profile first.
                with patch.dict(MODEL_SOURCE_SHA256, {"HiaSelectedCore": sha256(path.read_bytes()).hexdigest()}):
                    with self.assertRaises(ValueError):
                        assemble_models(root)

    def test_indented_theorem_is_included_and_nested_comment_cannot_hide_code(self):
        root = self.copy_models()
        path = root / "formal/HiaSelectedCore.lean"
        original = path.read_text()
        path.write_text(original + "\nnamespace Extra\n  theorem included : True := by trivial\nend Extra\n")
        with self.assertRaisesRegex(ValueError, "source profile changed"):
            assemble_models(root)
        with patch.dict(MODEL_SOURCE_SHA256, {"HiaSelectedCore": sha256(path.read_bytes()).hexdigest()}):
            _, names, _ = assemble_models(root)
        self.assertIn("Extra.included", names)
        original_names = [name for name in names if not name.startswith("HiaScalarRecursivePrefix.")]
        self.assertEqual(len(original_names), 127)
        self.assertEqual(len(names), 138)
        path.write_text(original + "\n/- comment /- inner -/ still comment -/\nprivate axiom bad : False\n")
        with patch.dict(MODEL_SOURCE_SHA256, {"HiaSelectedCore": sha256(path.read_bytes()).hexdigest()}):
            with self.assertRaises(ValueError):
                assemble_models(root)

    def test_incomplete_duplicate_and_custom_axiom_reports_reject(self):
        name = "HiaSelectedCore.run_append"
        good = "'" + name + "' depends on axioms: [propext, Quot.sound]\n"
        self.assertEqual(dependencies(good, [name])[name], ["propext", "Quot.sound"])
        for log in ("", good + good, good.replace("Quot.sound", "sorryAx"),
                    good.replace("Quot.sound", "unprovedISA"), good + "error: failure\n"):
            with self.subTest(log=log), self.assertRaises(ValueError):
                dependencies(log, [name])

    def test_bad_archive_is_rejected_before_tar_and_existing_install_is_preserved(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bad = root / "bad.tar.zst"
            bad.write_bytes(b"not the pinned Lean release")
            destination = root / "installation"
            with patch("tools.install_hia_proof_checker.subprocess.check_output",
                       side_effect=AssertionError("unverified archive reached tar")):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    install(destination, archive=bad)
            self.assertFalse(destination.exists())
            destination.mkdir()
            sentinel = destination / "preserve"
            sentinel.write_bytes(b"existing installation")
            with self.assertRaises(FileExistsError):
                install(destination, archive=bad)
            self.assertEqual(sentinel.read_bytes(), b"existing installation")


if __name__ == "__main__":
    unittest.main()
