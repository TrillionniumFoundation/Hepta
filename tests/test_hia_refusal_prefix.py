"""Integrity, source-line and timeout controls for same-run Lean prefixes."""
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import qualify_hia_refusal_prefix as prefix
from tools.qualify_hia_counted_call_cfg import kernel_process_timings, retain_bytes, retain_json


ORIGINAL = b"""namespace HiaPrefix
def value : Nat := 1
theorem value_eq : value = 1 := rfl
end HiaPrefix
#print axioms HiaPrefix.value_eq
"""
QUERIES = "'HiaPrefix.value_eq' does not depend on any axioms\n"
TAIL = b"namespace HiaChanged\nexample : HiaPrefix.value = 2 := HiaPrefix.value_eq\nend HiaChanged\n"


def result(*, returncode=0, stdout="", timed_out=False):
    return {"returncode": returncode, "raw_returncode": returncode, "stdout": stdout, "stderr": "",
            "timed_out": timed_out, "timeout_reason": "whole_gate_deadline" if timed_out else None,
            "elapsed_seconds": 0.01}


class CheckedPrefixTests(unittest.TestCase):
    def compile(self, directory, *, log=QUERIES):
        def kernel(executable, source, **kwargs):
            self.assertEqual(source.read_bytes(), ORIGINAL)
            kwargs["module_output"].write_bytes(b"checked compiled prefix")
            return result(stdout=log)
        with patch.object(prefix, "run_lean", side_effect=kernel):
            return prefix.CheckedPrefix(Path("/fixed/bin/lean"), Path(directory) / "prefix", ORIGINAL, {},
                overall_deadline=time.monotonic() + 900,
                retain_bytes=retain_bytes, retain_json=retain_json, retained={})

    def test_exact_prefix_is_shared_and_all_suffix_bytes_and_lines_remain(self):
        with tempfile.TemporaryDirectory() as directory:
            context = self.compile(directory)
            calls = []
            def kernel(executable, source, **kwargs):
                replay = source.read_bytes()
                self.assertEqual(replay.splitlines(keepends=True)[len(ORIGINAL.splitlines()):],
                                 TAIL.splitlines(keepends=True))
                self.assertEqual(replay.count(b"\n"), (ORIGINAL + TAIL).count(b"\n"))
                self.assertEqual(kwargs["import_paths"], (context.directory,))
                self.assertEqual(kwargs["deadline"], context.deadline)
                self.assertNotIn("module_output", kwargs)
                calls.append(source)
                line = len(ORIGINAL.splitlines()) + 2
                return result(returncode=1, stdout=str(source) + f":{line}:1: error: type mismatch\n")
            for index in range(2):
                source = Path(directory) / f"negative_{index}.lean"
                source.write_bytes(ORIGINAL + TAIL)
                with patch.object(prefix, "run_lean", side_effect=kernel):
                    observed = context.check(source)
                self.assertEqual(source.read_bytes(), ORIGINAL + TAIL)
                self.assertEqual(observed["returncode"], 1)
                self.assertFalse(observed["timed_out"])
                self.assertEqual(observed["stdout"].count(QUERIES), 1)
                self.assertNotIn(QUERIES, observed["kernel_stdout"])
                self.assertTrue(observed["shared_prefix"]["all_original_bytes_accounted_for"])
                self.assertTrue(observed["shared_prefix"]["original_error_line_numbers_preserved"])
            self.assertEqual(len(set(calls)), 2)

    def test_changed_prefix_bytes_are_rejected_before_kernel_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            context = self.compile(directory)
            source = Path(directory) / "negative.lean"
            source.write_bytes(ORIGINAL.replace(b"value : Nat := 1", b"value : Nat := 2") + TAIL)
            with patch.object(prefix, "run_lean") as kernel, self.assertRaisesRegex(ValueError, "exact checked prefix"):
                context.check(source)
            kernel.assert_not_called()

    def test_compiled_prefix_and_source_tampering_are_rejected(self):
        for target in ("source", "target"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as directory:
                context = self.compile(directory)
                source = Path(directory) / "negative.lean"; source.write_bytes(ORIGINAL + TAIL)
                getattr(context, target).write_bytes(b"changed")
                with patch.object(prefix, "run_lean") as kernel, self.assertRaisesRegex(ValueError, "prefix.*changed"):
                    context.check(source)
                kernel.assert_not_called()

    def test_tampering_during_tail_check_cannot_supply_a_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            context = self.compile(directory)
            source = Path(directory) / "negative.lean"; source.write_bytes(ORIGINAL + TAIL)
            def changed(*args, **kwargs):
                context.target.write_bytes(b"different module")
                return result(returncode=1, stdout="changed.lean:7:1: error: type mismatch\n")
            with patch.object(prefix, "run_lean", side_effect=changed), self.assertRaisesRegex(ValueError, "compiled prefix changed"):
                context.check(source)

    def test_prefix_axiom_audit_is_complete_and_has_no_placeholder(self):
        for log in ("", QUERIES * 2, QUERIES.replace("does not depend on any axioms", "depends on axioms: [sorryAx]"),
                    QUERIES.replace("does not depend on any axioms", "depends on axioms: [Unreviewed.assumption]")):
            with self.subTest(log=log), tempfile.TemporaryDirectory() as directory:
                with self.assertRaisesRegex(ValueError, "axiom"):
                    self.compile(directory, log=log)

    def test_timeout_is_never_a_negative_control_success(self):
        with tempfile.TemporaryDirectory() as directory:
            context = self.compile(directory)
            source = Path(directory) / "negative.lean"; source.write_bytes(ORIGINAL + TAIL)
            unfinished = result(returncode=None, timed_out=True)
            with patch.object(prefix, "run_lean", return_value=unfinished):
                observed = context.check(source)
            self.assertTrue(observed["timed_out"])
            self.assertIsNone(observed["returncode"])
            self.assertEqual(observed["timeout_reason"], "whole_gate_deadline")

    def test_preexisting_directory_is_not_a_trusted_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            self.compile(directory)
            with self.assertRaises(FileExistsError):
                self.compile(directory)

    def test_root_local_directives_cannot_disappear_through_an_import(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(prefix, "run_lean") as kernel:
            with self.assertRaisesRegex(ValueError, "no open namespace or local directives"):
                prefix.CheckedPrefix(Path("/fixed/bin/lean"), Path(directory) / "prefix",
                    b"open Nat\n" + ORIGINAL, {}, overall_deadline=time.monotonic() + 900,
                    retain_bytes=retain_bytes, retain_json=retain_json, retained={})
            kernel.assert_not_called()

    def test_failed_report_keeps_late_raw_exit_and_deduplicates_process_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory); retained = {}
            late = result(returncode=None, timed_out=True)
            late.update(raw_returncode=1, phase="changed-entry", command=["lean", "changed.lean"],
                        timeout_reason="whole_gate_deadline_after_exit")
            retain_json(output / "first-process.json", late, retained)
            retain_json(output / "copied-process.json", late, retained)
            retain_json(output / "source-facts.json", {"source": "unchanged"}, retained)
            rows = kernel_process_timings(output, retained)
            self.assertEqual(len(rows), 1)
            self.assertIsNone(rows[0]["returncode"])
            self.assertEqual(rows[0]["raw_returncode"], 1)
            self.assertTrue(rows[0]["raw_returncode_recorded"])
            self.assertTrue(rows[0]["timed_out"])
            self.assertEqual(rows[0]["timeout_reason"], "whole_gate_deadline_after_exit")

    def test_model_region_cannot_hide_a_root_local_directive(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(prefix, "run_lean") as kernel:
            raw = b"open Nat\n" + ORIGINAL
            model = raw[:raw.index(b"#print axioms")]
            with self.assertRaisesRegex(ValueError, "no open namespace or local directives"):
                prefix.CheckedPrefix(Path("/fixed/bin/lean"), Path(directory) / "prefix", raw,
                    {"HiaPrefix": model}, overall_deadline=time.monotonic() + 900,
                    retain_bytes=retain_bytes, retain_json=retain_json, retained={})
            kernel.assert_not_called()


if __name__ == "__main__":
    unittest.main()
