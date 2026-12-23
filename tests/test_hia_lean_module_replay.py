"""Regression controls for bounded, complete-source Lean replay."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from unittest.mock import Mock

from tools import hia_lean_module_replay as replay
from tools import qualify_hia_capability_trace as original_kernel

MODEL = b"""import Lean.Elab.Tactic.Omega
namespace HiaMiniBase
def step (n : Nat) : Nat := n + 1
theorem step_zero : step 0 = 1 := rfl
end HiaMiniBase
"""
BODY = b"""namespace HiaMiniTrace
open HiaMiniBase
def expected : Nat := step 0
theorem value : expected = 1 := by
  rfl
attribute [local irreducible] expected
namespace Inner
theorem base_use : HiaMiniBase.step 0 = 1 := HiaMiniBase.step_zero
end Inner
theorem final : expected = 1 := value
end HiaMiniTrace
#print axioms HiaMiniTrace.value
#print axioms HiaMiniTrace.Inner.base_use
#print axioms HiaMiniTrace.final
"""
SOURCE = b"import Lean.Elab.Tactic.Omega\n" + replay.inline_model(MODEL) + BODY


class Planning(unittest.TestCase):
    def test_every_byte_and_original_query_is_accounted_for(self):
        plan = replay.plan_case(SOURCE, {"HiaMiniBase": MODEL}, unit_bytes=200)
        self.assertEqual(sum(u["stop"] - u["start"] for u in plan["units"]), len(SOURCE))
        self.assertEqual(plan["source_sha256"], sha256(SOURCE).hexdigest())
        self.assertEqual([q["name"] for q in plan["queries"]],
            ["HiaMiniTrace.value", "HiaMiniTrace.Inner.base_use", "HiaMiniTrace.final"])
        for unit in plan["units"]:
            self.assertEqual(len(unit["body"]), unit["stop"] - unit["start"])
            self.assertEqual(unit["original_sha256"], replay.digest(SOURCE[unit["start"]:unit["stop"]]))

    def test_missing_reordered_and_midproof_boundaries_refused(self):
        cuts = [0, SOURCE.index(b"theorem value"), SOURCE.index(b"theorem final"), len(SOURCE)]
        invalid = [cuts[1:], cuts[:-1], [0, cuts[2], cuts[1], len(SOURCE)],
                   [0, cuts[1], cuts[1], len(SOURCE)], [0, SOURCE.index(b"  rfl"), len(SOURCE)]]
        for boundaries in invalid:
            with self.subTest(boundaries=boundaries), self.assertRaises(ValueError):
                replay.plan_case(SOURCE, {"HiaMiniBase": MODEL}, boundaries=boundaries)

    def test_model_mutation_is_not_silently_removed(self):
        changed = SOURCE.replace(b"n + 1", b"n + 2")
        plan = replay.plan_case(changed, {"HiaMiniBase": MODEL}, unit_bytes=2 << 20)
        self.assertEqual(plan["models"], [])
        self.assertIn(b"n + 2", plan["units"][0]["body"])

    def test_first_model_keeps_exact_original_import_and_multiline_record(self):
        source = MODEL + BODY.replace(b"def expected : Nat := step 0", b"def record : Prod Nat Nat := (\n  1,\n  2\n)\ndef expected : Nat := step 0")
        plan = replay.plan_case(source, {"HiaMiniBase": MODEL})
        self.assertEqual(plan["models"][0]["start"], 0)
        self.assertEqual(plan["models"][0]["stop"], len(MODEL))
        with self.assertRaises(ValueError):
            replay.plan_case(source, {"HiaMiniBase": MODEL}, boundaries=[0, source.index(b")\ndef expected"), len(source)])

    def test_duplicate_query_foreign_import_and_unclosed_namespace_refused(self):
        candidates = [SOURCE + b"#print axioms HiaMiniTrace.value\n",
                      b"import Foreign\n" + SOURCE,
                      SOURCE.replace(b"end HiaMiniTrace\n", b""),
                      SOURCE.replace(b"theorem final", b"set_option maxRecDepth 100000\ntheorem final")]
        for source in candidates:
            with self.subTest(source=source[-100:]), self.assertRaises(ValueError):
                replay.plan_case(source, {"HiaMiniBase": MODEL})

    def test_nested_comments_do_not_create_queries_or_split_points(self):
        source = b"/- outer /- #print axioms HiaFake.x -/\ntheorem fake : False := by\n-/\n" + SOURCE
        plan = replay.plan_case(source, {"HiaMiniBase": MODEL})
        self.assertEqual(len(plan["queries"]), 3)
        with self.assertRaises(ValueError):
            replay.plan_case(source, {"HiaMiniBase": MODEL}, boundaries=[0, source.index(b"theorem fake"), len(source)])

    def test_lexical_mask_keeps_byte_offsets_newlines_and_visible_unicode(self):
        parts = [
            ("namespace Hiaθ\n".encode(), False),
            (b'/- outer " /- nested\n-- ignored -/ end -/', True),
            (b"\ndef expected := ", False),
            (b'"escaped \\" quote -- /- text\\\ncontinued"', True),
            ("\n⟨⦃value⦄⟩ ".encode(), False),
            (b'-- line /- " never opened\n', True),
            (b"theorem final : True := by trivial\n", False),
            (b"-- terminal comment", True),
        ]
        original = b"".join(raw for raw, _ in parts)
        expected = b"".join(bytes(10 if byte == 10 else 32 for byte in raw)
                            if hidden else raw for raw, hidden in parts)
        self.assertEqual(replay._visible(original), expected)
        self.assertEqual(len(expected), len(original))
        self.assertEqual([i for i, byte in enumerate(expected) if byte == 10],
                         [i for i, byte in enumerate(original) if byte == 10])

    def test_unclosed_nested_comments_and_escaped_strings_are_refused(self):
        for raw in (b"/-", b"/- outer /- nested -/", b'"', b'"escaped\\',
                    b'"escaped\\"', b'/- " -/ "unterminated', b'-- ignored\n/-'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "unterminated comment or string"):
                replay._visible(raw)

    def test_multiline_delimiter_stack_preserves_all_unicode_pairs(self):
        stack = []
        replay._delimiters("unchanged (words {⟨⦃ [", stack)
        self.assertEqual(stack, [")", "}", "⟩", "⦄", "]"])
        replay._delimiters("] unrelated ⦄⟩ })", stack)
        self.assertEqual(stack, [])
        for text in (")", "(]", "⟨⦄", "{)"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "unbalanced finite declaration"):
                replay._delimiters(text, [])


class BoundedProcess(unittest.TestCase):
    def call(self, code, *, budget=64, seconds=5):
        return replay._run([sys.executable, "-c", code], Path.cwd(), dict(os.environ),
                           time.monotonic() + seconds, budget)

    def test_stdout_and_stderr_share_one_total(self):
        result = self.call("import os; os.write(1,b'a'*40); os.write(2,b'b'*40)")
        self.assertTrue(result["output_limit_exceeded"])
        self.assertEqual(result["captured_output_bytes"], 64)
        self.assertTrue(result["child_reaped"])

    def test_exact_limit_and_empty_output_are_allowed(self):
        result = self.call("import os; os.write(1,b'a'*40); os.write(2,b'b'*24)")
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(result["raw_returncode"], 0)
        self.assertTrue(result["launched"])
        self.assertIsNone(result["timeout_reason"])
        self.assertEqual(result["captured_output_bytes"], 64)
        self.assertFalse(result["output_limit_exceeded"])
        empty = self.call("pass", budget=0)
        self.assertEqual(empty["returncode"], 0)

    def test_non_utf8_cannot_return_a_success(self):
        result = self.call("import os; os.write(2,b'\\xff')")
        self.assertTrue(result["output_decode_error"])
        self.assertIsNone(result["returncode"])
        self.assertEqual(result["raw_returncode"], 0)

    def test_owned_timeout_is_reaped_within_original_deadline(self):
        result = self.call("import time; time.sleep(10)", seconds=1)
        self.assertTrue(result["timed_out"])
        self.assertTrue(result["child_reaped"])
        self.assertLess(result["elapsed_seconds"], 1.5)
        self.assertIsNone(result["returncode"])
        self.assertEqual(result["raw_returncode"], -replay.signal.SIGKILL)
        self.assertEqual(result["timeout_reason"], "io_deadline")

    def test_reserved_retirement_budget_prevents_launch_and_keeps_raw_exit_absent(self):
        with patch.object(replay.subprocess, "Popen") as child:
            result = self.call("raise AssertionError('must not run')", seconds=0.2)
        child.assert_not_called()
        self.assertFalse(result["launched"])
        self.assertIsNone(result["raw_returncode"])
        self.assertIsNone(result["returncode"])
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["timeout_reason"], "insufficient_budget_before_launch")
        self.assertLessEqual(result["deadline_seconds_remaining_at_start"], 0.2)
        self.assertEqual(result["cleanup_reserve_seconds"], 0.25)

    def test_real_nonzero_exit_keeps_original_status_and_raw_exit(self):
        result = self.call("raise SystemExit(7)")
        self.assertEqual(result["returncode"], 7)
        self.assertEqual(result["raw_returncode"], 7)
        self.assertTrue(result["child_reaped"])
        self.assertFalse(result["timed_out"])
        self.assertIsNone(result["timeout_reason"])

    def test_late_retirement_cannot_turn_timeout_into_success(self):
        child = Mock(pid=12345, returncode=None)
        child.stdout, child.stderr = Mock(), Mock()
        def final_wait(*args, **kwargs):
            final_wait.count += 1
            if final_wait.count < 3:
                raise __import__("subprocess").TimeoutExpired("lean", 1)
            child.returncode = 0
            return 0
        final_wait.count = 0
        child.wait.side_effect = final_wait
        selected = Mock()
        selected.get_map.return_value = {}
        manager = Mock()
        manager.__enter__ = Mock(return_value=selected)
        manager.__exit__ = Mock(return_value=False)
        with patch.object(replay.subprocess, "Popen", return_value=child), \
             patch.object(replay.selectors, "DefaultSelector", return_value=manager), \
             patch.object(replay.os, "set_blocking"), patch.object(replay.os, "killpg") as kill:
            result = replay._run(["lean"], Path.cwd(), {}, time.monotonic() + 1, 64)
        self.assertTrue(result["timed_out"])
        self.assertIsNone(result["returncode"])
        self.assertTrue(result["child_reaped"])
        self.assertEqual(result["child_pid"], child.pid)
        self.assertEqual(result["raw_returncode"], 0)
        self.assertEqual(result["timeout_reason"], "child_wait_deadline")
        kill.assert_called_once_with(child.pid, replay.signal.SIGKILL)


class PinnedSupport(unittest.TestCase):
    def test_every_scan_rechecks_exact_bytes_even_when_file_metadata_is_restored(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            kernel, support, compiled = (root / name for name in ("lean", "support.olean", "model.olean"))
            original = b"pinned content\n" * (1 << 15)
            for path in (kernel, support, compiled):
                path.write_bytes(original)
            context = object.__new__(replay.ColdModules)
            context.executable = kernel
            context.sysroot = context.directory = root
            context.kernel_sha256 = replay.digest(original)
            context.support = {support.name: replay.digest(original)}
            context.compiled = {compiled.name: replay.digest(original)}
            context.models = ()
            context._unchanged()
            for path, message in ((kernel, "Lean binary changed"),
                                  (support, "pinned Lean support changed"),
                                  (compiled, "cold compiled module changed")):
                with self.subTest(path=path.name):
                    before = path.stat()
                    with path.open("r+b") as stream:
                        stream.write(b"X")
                    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
                    self.assertEqual(path.stat().st_size, before.st_size)
                    self.assertEqual(path.stat().st_mtime_ns, before.st_mtime_ns)
                    with self.assertRaisesRegex(ValueError, message):
                        context._unchanged()
                    path.write_bytes(original)
                    context._unchanged()


class SharedCaseBudget(unittest.TestCase):
    def make_context(self, directory):
        context = object.__new__(replay.ColdModules)
        context.directory = Path(directory)
        context.model_directory = Path(directory) / "models"
        context.model_directory.mkdir()
        context.model_sources = {"HiaMiniBase": MODEL}
        context.models = [replay.Model("HiaMiniBase", Path(directory) / "model.lean", replay.digest(MODEL))]
        context.executable = Path("/fixed/lean")
        context.sysroot = Path("/fixed")
        context.report = {"status": "PASS"}
        context.compiled, context.case_index = {}, 0
        context.overall_deadline = time.monotonic() + 900
        context._unchanged = lambda: None
        source = Path(directory) / "case.lean"
        source.write_bytes(SOURCE)
        return context, source

    def test_all_units_and_final_audit_share_deadline_and_output(self):
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            context.overall_deadline = time.monotonic() + 10
            calls = []
            def process(command, cwd, environment, deadline, budget):
                calls.append((deadline, budget))
                self.assertEqual(command[3], "-DElab.async=false")
                self.assertEqual(command[4], "-j1")
                raw = Path(command[-1]).read_text()
                out = "".join("'" + name + "' does not depend on any axioms\n"
                    for name in __import__("re").findall(r"^#print axioms (\S+)$", raw, __import__("re").M))
                Path(command[2]).write_bytes(b"checked")
                return {"returncode": 0, "timed_out": False, "output_limit_exceeded": False,
                    "output_decode_error": False, "child_reaped": True, "stdout": out, "stderr": "",
                    "captured_output_bytes": 11, "command": command}
            with patch.object(replay, "_run", side_effect=process):
                result = context.check_case(source, unit_bytes=200)
            self.assertEqual(result["status"], "PASS")
            self.assertGreater(len(calls), 2)
            self.assertEqual({deadline for deadline, _ in calls}, {context.overall_deadline})
            self.assertEqual([budget for _, budget in calls],
                             [replay.MAX_OUTPUT - 11 * i for i in range(len(calls))])
            self.assertTrue(result["units"][-1]["audit"])
            self.assertEqual(result["deadline_constraint"], "whole_gate")
            remaining = [row["case_seconds_remaining_at_start"] for row in result["units"]]
            self.assertTrue(all(0 < later <= earlier <= 10 for earlier, later in zip(remaining, remaining[1:])))


    def test_appended_audit_preserves_original_queries_and_shared_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            context.overall_deadline = time.monotonic() + 10
            plan = replay.plan_case(SOURCE, context.model_sources, unit_bytes=200)
            calls = []
            def process(command, cwd, environment, deadline, budget):
                raw = Path(command[-1]).read_text()
                calls.append((deadline, budget, raw))
                self.assertEqual(command[3], "-DElab.async=false")
                self.assertEqual(command[4], "-j1")
                out = "".join("'" + name + "' does not depend on any axioms\n"
                    for name in __import__("re").findall(r"^#print axioms (\S+)$", raw, __import__("re").M))
                Path(command[2]).write_bytes(b"checked")
                return {"returncode": 0, "timed_out": False, "output_limit_exceeded": False,
                    "output_decode_error": False, "child_reaped": True, "stdout": out, "stderr": "",
                    "captured_output_bytes": 11, "command": command}
            with patch.object(replay, "_run", side_effect=process):
                result = context.check_case(source, unit_bytes=200, append_audit=True)
            self.assertEqual(result["status"], "PASS")
            self.assertTrue(result["axiom_audit_complete"])
            self.assertEqual(result["audit_mode"], "last_declaration_unit")
            self.assertEqual(result["source_sha256"], replay.digest(SOURCE))
            self.assertEqual(result["source_bytes"], len(SOURCE))
            self.assertTrue(result["all_original_bytes_accounted_for"])
            self.assertEqual(len(calls), len(plan["units"]))
            self.assertEqual({deadline for deadline, _, _ in calls}, {context.overall_deadline})
            self.assertEqual([budget for _, budget, _ in calls],
                             [replay.MAX_OUTPUT - 11 * i for i in range(len(calls))])
            original_queries = "".join(q["text"] for q in plan["queries"])
            self.assertTrue(calls[-1][2].endswith(original_queries))
            self.assertEqual([row["includes_axiom_audit"] for row in result["units"]],
                             [False] * (len(calls) - 1) + [True])
            self.assertTrue(all(not row["audit"] for row in result["units"]))
            self.assertTrue(all("#print axioms" not in raw for _, _, raw in calls[:-1]))
            for query in plan["queries"]:
                self.assertEqual(calls[-1][2].count(query["text"]), 1)
            last = result["units"][-1]
            self.assertEqual(calls[-1][2].splitlines()[last["axiom_audit_start_line"] - 1],
                             plan["queries"][0]["text"].rstrip("\n"))
            self.assertEqual([(row["start"], row["stop"], row["original_sha256"]) for row in result["units"]],
                             [(row["start"], row["stop"], row["original_sha256"]) for row in plan["units"]])

    def test_both_audit_modes_reject_incomplete_or_invalid_dependency_records(self):
        corruptions = {
            "missing": lambda text: "".join(text.splitlines(keepends=True)[1:]),
            "duplicate": lambda text: text + text.splitlines(keepends=True)[0],
            "renamed": lambda text: text.replace("HiaMiniTrace.value", "HiaMiniTrace.renamed", 1),
            "forbidden": lambda text: text.replace("does not depend on any axioms",
                                                   "depends on axioms: [HiaUnreviewed.assumption]", 1),
            "sorry": lambda text: text.replace("does not depend on any axioms",
                                               "depends on axioms: [sorryAx]", 1),
        }
        for appended in (False, True):
            for label, corrupt in corruptions.items():
                with self.subTest(append_audit=appended, corruption=label), tempfile.TemporaryDirectory() as directory:
                    context, source = self.make_context(directory)
                    def process(command, *args):
                        raw = Path(command[-1]).read_text()
                        out = "".join("'" + name + "' does not depend on any axioms\n"
                            for name in __import__("re").findall(r"^#print axioms (\S+)$", raw, __import__("re").M))
                        if out:
                            out = corrupt(out)
                        Path(command[2]).write_bytes(b"checked")
                        return {"returncode": 0, "timed_out": False, "output_limit_exceeded": False,
                            "output_decode_error": False, "child_reaped": True, "stdout": out, "stderr": "",
                            "captured_output_bytes": len(out.encode()), "command": command}
                    with patch.object(replay, "_run", side_effect=process), self.assertRaises(ValueError):
                        context.check_case(source, unit_bytes=200, append_audit=appended)
                    recorded = json.loads((Path(directory) / "case_0/process.json").read_text())
                    self.assertEqual(recorded["status"], "FAILED")
                    self.assertIsNone(recorded["returncode"])
                    self.assertFalse(recorded.get("axiom_audit_complete", False))

    def test_appended_query_error_cannot_count_as_original_declaration_refusal(self):
        from tools.qualify_hia_call_entries import original_module_error_lines
        for kind, marker in (("declaration", "theorem final : expected = 1 := value"),
                             ("appended_audit", "#print axioms HiaMiniTrace.value")):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                context, source = self.make_context(directory)
                def process(command, *args):
                    lines = Path(command[-1]).read_text().splitlines()
                    line = lines.index(marker) + 1
                    return {"returncode": 1, "timed_out": False, "output_limit_exceeded": False,
                        "output_decode_error": False, "child_reaped": True,
                        "stdout": str(command[-1]) + ":" + str(line) + ":1: error: type mismatch\n",
                        "stderr": "", "captured_output_bytes": 80, "command": command}
                with patch.object(replay, "_run", side_effect=process):
                    result = context.check_case(source, unit_bytes=replay.MAX_SOURCE, append_audit=True)
                self.assertEqual(result["status"], "FAILED")
                self.assertFalse(result.get("axiom_audit_complete", False))
                if kind == "appended_audit":
                    with self.assertRaisesRegex(ValueError, "appended axiom audit"):
                        original_module_error_lines(result, SOURCE)
                else:
                    errors, locations = original_module_error_lines(result, SOURCE)
                    self.assertEqual(errors, [SOURCE.decode().splitlines().index(marker) + 1])
                    self.assertEqual(len(locations), 1)

    def test_unit_timeout_and_kernel_rejection_remain_distinct_failed_results(self):
        for returncode, timed_out, kind in ((None, True, "case_deadline"),
                                             (1, False, "kernel_exit")):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                context, source = self.make_context(directory)
                def process(command, *args):
                    return {"returncode": returncode, "timed_out": timed_out,
                        "output_limit_exceeded": False, "output_decode_error": False,
                        "child_reaped": True, "stdout": "", "stderr": "",
                        "captured_output_bytes": 0, "elapsed_seconds": 0.01, "command": command}
                with patch.object(replay, "_run", side_effect=process) as kernel:
                    result = context.check_case(source, unit_bytes=200)
                kernel.assert_called_once()
                self.assertEqual(result["status"], "FAILED")
                self.assertEqual(result["failure_kind"], kind)
                self.assertEqual(result["failed_unit"], "HiaReplayUnit0")
                self.assertFalse(result.get("axiom_audit_complete", False))
                self.assertEqual(result["kernel_seconds"], 0.01)
                recorded = json.loads((Path(directory) / "case_0/process.json").read_text())
                self.assertEqual(recorded["failure_kind"], kind)

    def test_missing_final_axiom_audit_persists_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            def process(command, *args):
                Path(command[2]).write_bytes(b"checked")
                return {"returncode": 0, "timed_out": False, "output_limit_exceeded": False,
                    "output_decode_error": False, "child_reaped": True, "stdout": "", "stderr": "",
                    "captured_output_bytes": 0, "command": command}
            with patch.object(replay, "_run", side_effect=process), self.assertRaisesRegex(ValueError, "axiom inventory"):
                context.check_case(source)
            recorded = json.loads((Path(directory) / "case_0/process.json").read_text())
            self.assertEqual(recorded["status"], "FAILED")
            self.assertIsNone(recorded["returncode"])
            self.assertFalse(recorded.get("axiom_audit_complete", False))

    def test_model_absent_from_complete_source_cannot_be_imported(self):
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            source.write_bytes(SOURCE.replace(replay.inline_model(MODEL), b""))
            with patch.object(replay, "_run") as kernel, self.assertRaisesRegex(ValueError, "model inventory"):
                context.check_case(source)
            kernel.assert_not_called()


    def _add_extra_model(self, context):
        other = (b"import HiaMiniBase\nnamespace HiaMiniOther\n"
                 b"def value : Nat := 2\nend HiaMiniOther\n")
        path = context.directory / "other.lean"
        path.write_bytes(other)
        context.model_sources["HiaMiniOther"] = other
        context.models.append(replay.Model("HiaMiniOther", path, replay.digest(other)))
        return other

    def test_explicit_subset_keeps_original_bytes_queries_and_shared_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            self._add_extra_model(context)
            context.overall_deadline = time.monotonic() + 10
            calls = []
            def process(command, cwd, environment, deadline, budget):
                raw = Path(command[-1]).read_text()
                calls.append((deadline, budget, raw))
                self.assertIn("import HiaMiniBase\n", raw)
                self.assertNotIn("import HiaMiniOther\n", raw)
                out = "".join("'" + name + "' does not depend on any axioms\n"
                    for name in __import__("re").findall(r"^#print axioms (\S+)$", raw, __import__("re").M))
                Path(command[2]).write_bytes(b"checked")
                return {"returncode": 0, "timed_out": False, "output_limit_exceeded": False,
                    "output_decode_error": False, "child_reaped": True, "stdout": out, "stderr": "",
                    "captured_output_bytes": len(out.encode()), "command": command}
            with patch.object(replay, "_run") as kernel, self.assertRaisesRegex(ValueError, "model inventory"):
                context.check_case(source)
            kernel.assert_not_called()
            with patch.object(replay, "_run", side_effect=process):
                result = context.check_case(source, required_models=("HiaMiniBase",),
                                            unit_bytes=200, append_audit=True)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["required_models"], ["HiaMiniBase"])
            self.assertEqual(result["source_sha256"], replay.digest(SOURCE))
            self.assertEqual(result["source_bytes"], len(SOURCE))
            self.assertTrue(result["all_original_bytes_accounted_for"])
            self.assertTrue(result["axiom_audit_complete"])
            self.assertEqual({deadline for deadline, _, _ in calls}, {context.overall_deadline})
            self.assertTrue(all(0 < budget <= replay.MAX_OUTPUT for _, budget, _ in calls))
            plan = replay.plan_case(SOURCE, context.model_sources, unit_bytes=200)
            self.assertEqual(result["axiom_inventory"], [q["name"] for q in plan["queries"]])
            self.assertTrue(calls[-1][2].endswith("".join(q["text"] for q in plan["queries"])))

    def test_explicit_subset_refuses_unknown_reordered_duplicate_or_unclosed_inventory(self):
        inventories = [(), "HiaMiniBase", ("HiaUnknown",),
                       ("HiaMiniBase", "HiaMiniBase"), ("HiaMiniOther", "HiaMiniBase"),
                       ("HiaMiniOther",)]
        for required in inventories:
            with self.subTest(required=required), tempfile.TemporaryDirectory() as directory:
                context, source = self.make_context(directory)
                other = self._add_extra_model(context)
                source.write_bytes(SOURCE + other)
                with patch.object(replay, "_run") as kernel, self.assertRaisesRegex(ValueError, "model inventory"):
                    context.check_case(source, required_models=required)
                kernel.assert_not_called()

    def test_explicit_subset_cannot_restore_missing_or_changed_model_from_compiled_copy(self):
        body = replay.inline_model(MODEL)
        for changed in (b"", body.replace(b"namespace ", b"namespace HiaChanged", 1)):
            with self.subTest(missing=not changed), tempfile.TemporaryDirectory() as directory:
                context, source = self.make_context(directory)
                self._add_extra_model(context)
                source.write_bytes(SOURCE.replace(body, changed))
                with patch.object(replay, "_run") as kernel, self.assertRaises(ValueError):
                    context.check_case(source, required_models=("HiaMiniBase",))
                kernel.assert_not_called()

    def test_subset_anonymous_refusal_maps_only_its_original_declaration(self):
        obligation = "example : (0 : Nat) = 1 := by decide"
        raw = SOURCE + ("\nnamespace HiaMiniRefusal\n" + obligation + "\nend HiaMiniRefusal\n").encode()
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            self._add_extra_model(context)
            source.write_bytes(raw)
            def process(command, cwd, environment, deadline, budget):
                payload = Path(command[-1]).read_text()
                self.assertNotIn("import HiaMiniOther\n", payload)
                line = payload.splitlines().index(obligation) + 1
                log = str(command[-1]) + ":" + str(line) + ":1: error: tactic 'decide' found proposition is false\n"
                return {"returncode": 1, "timed_out": False, "output_limit_exceeded": False,
                    "output_decode_error": False, "child_reaped": True, "stdout": log, "stderr": "",
                    "captured_output_bytes": len(log.encode()), "command": command}
            with patch.object(replay, "_run", side_effect=process):
                result = context.check_case(source, required_models=("HiaMiniBase",),
                                            unit_bytes=replay.MAX_SOURCE, append_audit=True)
            self.assertEqual(result["status"], "FAILED")
            self.assertEqual(result["returncode"], 1)
            self.assertFalse(result["timed_out"])
            self.assertFalse(result.get("axiom_audit_complete", False))
            errors, locations = replay.original_module_error_lines(result, raw)
            self.assertEqual(errors, [raw.decode().splitlines().index(obligation) + 1])
            self.assertEqual(locations[0]["original_line"], errors[0])
            self.assertEqual(len(result["model_regions"]), 1)



    def _recorded_module_refusal(self, directory):
        context, source = self.make_context(directory)
        self._add_extra_model(context)
        obligation = "example : (0 : Nat) = 1 := by decide"
        raw = SOURCE + ("\nnamespace HiaMiniRefusal\n" + obligation + "\nend HiaMiniRefusal\n").encode()
        source.write_bytes(raw)
        def process(command, *args):
            payload = Path(command[-1]).read_text()
            line = payload.splitlines().index(obligation) + 1
            out = str(command[-1]) + ":" + str(line) + ":1: error: tactic 'decide' found proposition is false\n"
            out += "".join("'" + name + "' does not depend on any axioms\n"
                for name in __import__("re").findall(r"^#print axioms (\S+)$", payload, __import__("re").M))
            return {"returncode": 1, "timed_out": False, "output_limit_exceeded": False,
                "output_decode_error": False, "child_reaped": True, "stdout": out, "stderr": "",
                "captured_output_bytes": len(out.encode()), "command": command}
        with patch.object(replay, "_run", side_effect=process):
            result = context.check_case(source, required_models=("HiaMiniBase",),
                                        unit_bytes=replay.MAX_SOURCE, append_audit=True)
        return raw, result

    def test_refusal_requires_real_exit_without_output_decode_timeout_or_retirement_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, valid = self._recorded_module_refusal(directory)
            errors, locations = replay.original_module_refusal_lines(valid, raw)
            self.assertEqual(len(errors), 1)
            self.assertEqual(len(locations), 1)
            for field, changed in (("status", "PASS"), ("returncode", None), ("returncode", 0),
                                   ("timed_out", True), ("output_limit_exceeded", True),
                                   ("output_decode_error", True), ("failure_kind", "child_not_reaped")):
                with self.subTest(field=field, changed=changed), self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                    replay.original_module_refusal_lines(valid | {field: changed}, raw)
            changed = json.loads(json.dumps(valid))
            changed["units"][0]["process"]["child_reaped"] = False
            with self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                replay.original_module_refusal_lines(changed, raw)

    def test_refusal_cannot_skip_duplicate_rename_or_weaken_original_axiom_queries(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, valid = self._recorded_module_refusal(directory)
            error, queries = valid["stdout"].split("\n", 1)
            corruptions = {
                "missing": lambda text: "".join(text.splitlines(keepends=True)[1:]),
                "duplicate": lambda text: text + text.splitlines(keepends=True)[0],
                "renamed": lambda text: text.replace("HiaMiniTrace.value", "HiaMiniTrace.renamed", 1),
                "forbidden": lambda text: text.replace("does not depend on any axioms",
                                                       "depends on axioms: [HiaUnreviewed.assumption]", 1),
                "sorry": lambda text: text.replace("does not depend on any axioms",
                                                   "depends on axioms: [sorryAx]", 1),
            }
            for label, corrupt in corruptions.items():
                with self.subTest(label=label):
                    changed = json.loads(json.dumps(valid))
                    changed["stdout"] = error + "\n" + corrupt(queries)
                    changed["units"][0]["process"]["stdout"] = changed["stdout"]
                    with self.assertRaisesRegex(ValueError, "axiom inventory|unexpected axiom"):
                        replay.original_module_refusal_lines(changed, raw)

    def test_refusal_cannot_use_relocated_audit_error_as_an_original_obligation(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, valid = self._recorded_module_refusal(directory)
            unit = valid["units"][0]
            changed = json.loads(json.dumps(valid))
            error, queries = valid["stdout"].split("\n", 1)
            prefix = error.rsplit(":", 4)[0]
            changed["stdout"] = prefix + ":" + str(unit["axiom_audit_start_line"]) + ":1: error: type mismatch\n" + queries
            changed["units"][0]["process"]["stdout"] = changed["stdout"]
            with self.assertRaisesRegex(ValueError, "appended axiom audit"):
                replay.original_module_refusal_lines(changed, raw)



class OriginalKernelDeadline(unittest.TestCase):
    def test_expired_whole_gate_starts_no_kernel(self):
        with patch.object(original_kernel.time, "monotonic", return_value=21), \
             patch.object(original_kernel.subprocess, "run") as child:
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=20)
        child.assert_not_called()
        self.assertTrue(result["timed_out"])
        self.assertIsNone(result["returncode"])
        self.assertIsNone(result["raw_returncode"])
        self.assertFalse(result["launched"])
        self.assertEqual(result["timeout_reason"], "whole_gate_deadline_before_launch")

    def test_remaining_whole_budget_limits_original_invocation(self):
        completed = Mock(returncode=0, stdout="", stderr="")
        with patch.object(original_kernel.time, "monotonic", side_effect=[100, 101]), \
             patch.object(original_kernel.subprocess, "run", return_value=completed) as child:
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=105)
        self.assertEqual(child.call_args.kwargs["timeout"], 5)
        self.assertEqual(result["command"], ["/fixed/bin/lean", "-DElab.async=false", "-j1", "/case.lean"])
        self.assertEqual(result["kernel_threads"], 1)
        self.assertEqual(result["returncode"], 0)
        self.assertFalse(result["timed_out"])
        self.assertEqual(result["raw_returncode"], 0)
        self.assertEqual(result["whole_gate_seconds_remaining_at_start"], 5)
        self.assertEqual(result["elapsed_seconds"], 1)
        self.assertIsNone(result["timeout_reason"])

    def test_late_zero_exit_never_closes_expired_whole_gate(self):
        completed = Mock(returncode=0, stdout="", stderr="")
        with patch.object(original_kernel.time, "monotonic", side_effect=[100, 106]), \
             patch.object(original_kernel.subprocess, "run", return_value=completed):
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=105)
        self.assertTrue(result["timed_out"])
        self.assertIsNone(result["returncode"])
        self.assertEqual(result["raw_returncode"], 0)
        self.assertEqual(result["timeout_reason"], "whole_gate_deadline_after_exit")

    def test_late_nonzero_exit_is_not_a_completed_negative_control(self):
        completed = Mock(returncode=1, stdout="case.lean:10:1: error: type mismatch", stderr="")
        with patch.object(original_kernel.time, "monotonic", side_effect=[100, 106]), \
             patch.object(original_kernel.subprocess, "run", return_value=completed):
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=105)
        self.assertTrue(result["timed_out"])
        self.assertIsNone(result["returncode"])
        self.assertEqual(result["raw_returncode"], 1)
        self.assertEqual(result["timeout_reason"], "whole_gate_deadline_after_exit")
        self.assertIn("budget exhausted", original_kernel.lean_failure_message(result, "negative control"))

    def test_case_and_whole_gate_process_timeouts_are_distinct(self):
        for deadline, stopped, expected in ((200, 160, "case_timeout"), (105, 105.01, "whole_gate_deadline")):
            with self.subTest(reason=expected), \
                 patch.object(original_kernel.time, "monotonic", side_effect=[100, stopped]), \
                 patch.object(original_kernel.subprocess, "run", side_effect=original_kernel.subprocess.TimeoutExpired(
                     ["lean"], 5, output=b"unfinished", stderr=b"")):
                result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=deadline)
            self.assertTrue(result["timed_out"])
            self.assertIsNone(result["returncode"])
            self.assertIsNone(result["raw_returncode"])
            self.assertEqual(result["timeout_reason"], expected)
            self.assertEqual(result["stdout"], "unfinished")

    def test_completed_rejection_keeps_its_original_diagnostic(self):
        completed = Mock(returncode=1, stdout="case.lean:10:1: error: type mismatch", stderr="")
        with patch.object(original_kernel.time, "monotonic", side_effect=[100, 101]), \
             patch.object(original_kernel.subprocess, "run", return_value=completed):
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=105)
        self.assertEqual(result["returncode"], 1)
        self.assertEqual(result["raw_returncode"], 1)
        self.assertFalse(result["timed_out"])
        self.assertEqual(original_kernel.lean_failure_message(result, "semantic boundary differs"),
                         "semantic boundary differs")


class CompleteHeapBoundedUnits(unittest.TestCase):
    """Inert scheduling controls; no Lean process or proof is executed here."""

    def positive_options(self):
        import ast
        source = Path(__file__).resolve().parents[1] / "tools/qualify_hia_observed_heap.py"
        tree = ast.parse(source.read_bytes())
        function = next(node for node in tree.body
                        if isinstance(node, ast.FunctionDef) and node.name == "qualify")
        calls = sorted((node for node in ast.walk(function)
                        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "kernel_modules"
                        and node.func.attr == "check_case"), key=lambda node: node.lineno)
        self.assertEqual(len(calls), 3)
        for call in calls[1:]:
            self.assertEqual([keyword.arg for keyword in call.keywords],
                             ["required_models", "append_audit"])
            self.assertEqual(ast.dump(call.keywords[0].value),
                             ast.dump(ast.Name(id="PHYSICAL_REFUSAL_MODELS", ctx=ast.Load())))
            self.assertIs(ast.literal_eval(call.keywords[1].value), True)
        options = {}
        for keyword in calls[0].keywords:
            if keyword.arg == "unit_bytes":
                self.assertEqual(ast.dump(keyword.value),
                                 ast.dump(ast.parse("640 * 1024", mode="eval").body))
                options[keyword.arg] = 640 * 1024
            else:
                options[keyword.arg] = ast.literal_eval(keyword.value)
        return options

    def make_context(self, directory):
        return SharedCaseBudget.make_context(self, directory)

    def fixture_process(self, calls, *, corrupt=lambda text: text):
        def process(command, cwd, environment, deadline, budget):
            import re
            payload = Path(command[-1]).read_bytes()
            queries = re.findall(rb"^#print axioms (\S+)$", payload, re.M)
            output = "".join("'" + name.decode() + "' does not depend on any axioms\n"
                             for name in queries)
            output = corrupt(output)
            calls.append({"command": command, "deadline": deadline, "budget": budget,
                          "payload": payload})
            Path(command[2]).write_bytes(b"inert fixture compiled-module placeholder")
            return {"returncode": 0, "timed_out": False, "output_limit_exceeded": False,
                    "output_decode_error": False, "child_reaped": True,
                    "stdout": output, "stderr": "", "captured_output_bytes": len(output.encode()),
                    "elapsed_seconds": 0.0, "command": command}
        return process

    def test_only_complete_heap_positive_call_selects_bounded_unit_target(self):
        import inspect
        self.assertEqual(self.positive_options(),
                         {"unit_bytes": 640 * 1024, "append_audit": True})
        self.assertEqual(replay.MAX_SOURCE, 2 << 20)
        self.assertEqual(replay.MAX_OUTPUT, 1 << 20)
        self.assertEqual(replay.CASE_SECONDS, 60.0)
        self.assertEqual(replay.GATE_SECONDS, 900.0)
        for function in (replay.plan_case, replay.ColdModules.check_case):
            self.assertEqual(inspect.signature(function).parameters["unit_bytes"].default,
                             512 * 1024)

    def test_selected_complete_case_keeps_all_source_queries_and_shared_limits(self):
        padding = b"".join(b"/-" + b"p" * 220 + b"-/\n"
                           + ("def padding" + str(index) + " : Nat := 0\n").encode()
                           for index in range(6850))
        raw = SOURCE.replace(b"theorem final", padding + b"theorem final")
        raw += b"".join(("#print axioms HiaMiniTrace.padding" + str(index) + "\n").encode()
                        for index in range(202))
        self.assertLessEqual(len(raw), replay.MAX_SOURCE)
        split = replay.plan_case(raw, {"HiaMiniBase": MODEL})
        self.assertEqual(len(split["units"]), 4)
        selected = replay.plan_case(raw, {"HiaMiniBase": MODEL},
                                    unit_bytes=self.positive_options()["unit_bytes"])
        self.assertEqual(len(selected["units"]), 3)
        self.assertEqual(selected["models"], split["models"])
        self.assertEqual(selected["queries"], split["queries"])
        self.assertEqual(len(selected["queries"]), 205)
        self.assertEqual(b"".join(raw[u["start"]:u["stop"]] for u in selected["units"]), raw)
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            source.write_bytes(raw)
            calls = []
            with patch.object(replay, "_run", side_effect=self.fixture_process(calls)):
                result = context.check_case(source, **self.positive_options())
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(len(calls), 3)
            self.assertEqual(result["planned_declaration_units"], 3)
            self.assertEqual(result["source_sha256"], replay.digest(raw))
            self.assertEqual(result["source_bytes"], len(raw))
            self.assertEqual(source.read_bytes(), raw)
            self.assertEqual(result["required_models"], ["HiaMiniBase"])
            self.assertEqual(result["model_regions"], split["models"])
            self.assertEqual(result["axiom_inventory"], [q["name"] for q in split["queries"]])
            self.assertTrue(result["all_original_bytes_accounted_for"])
            self.assertTrue(result["axiom_audit_complete"])
            original_queries = "".join(q["text"] for q in split["queries"]).encode()
            payloads = []
            for index, (call, unit) in enumerate(zip(calls, selected["units"])):
                header = "import HiaMiniBase\n"
                if index:
                    header += "import HiaReplayUnit" + str(index - 1) + "\n"
                expected = (header + replay._preamble(unit["before"])).encode()
                expected += unit["body"] + replay._closings(unit["after"]).encode()
                if index == len(calls) - 1:
                    expected += original_queries
                payload = call["payload"]
                payloads.append(payload)
                self.assertEqual(payload, expected)
                self.assertLessEqual(len(payload), replay.MAX_SOURCE)
                self.assertEqual(call["command"][1], "-o")
                self.assertEqual(Path(call["command"][2]), Path(call["command"][-1]).with_suffix(".olean"))
                self.assertEqual(call["command"][3:5], ["-DElab.async=false", "-j1"])
                self.assertEqual(call["budget"], replay.MAX_OUTPUT)
                self.assertEqual(call["deadline"], result["shared_deadline_monotonic"])
                self.assertIs(result["units"][index]["includes_axiom_audit"], index == len(calls) - 1)
                self.assertEqual(result["units"][index]["source_sha256"], replay.digest(payload))
                self.assertEqual(result["units"][index]["olean_sha256"],
                                 replay.digest(b"inert fixture compiled-module placeholder"))
            self.assertEqual(len(context.compiled), len(calls))
            self.assertEqual(result["audit_mode"], "last_declaration_unit")
            for query in split["queries"]:
                self.assertEqual(sum(payload.count(query["text"].encode()) for payload in payloads), 1)
                self.assertIn(query["text"].encode(), payloads[-1])
            self.assertNotIn(b"import HiaReplayUnit", payloads[0])
            self.assertEqual(result["original_case_seconds"], 60.0)
            self.assertEqual(result["deadline_constraint"], "case")


    def test_bounded_selection_keeps_all_original_axiom_refusals(self):
        corruptions = {
            "missing": lambda text: "".join(text.splitlines(keepends=True)[1:]),
            "duplicate": lambda text: text + text.splitlines(keepends=True)[0],
            "renamed": lambda text: text.replace("HiaMiniTrace.value", "HiaMiniTrace.changed", 1),
            "forbidden": lambda text: text.replace("does not depend on any axioms",
                                                   "depends on axioms: [Unreviewed.assumption]", 1),
            "sorry": lambda text: text.replace("does not depend on any axioms",
                                               "depends on axioms: [sorryAx]", 1),
        }
        for label, corrupt in corruptions.items():
            with self.subTest(corruption=label), tempfile.TemporaryDirectory() as directory:
                context, source = self.make_context(directory)
                calls = []
                with patch.object(replay, "_run", side_effect=self.fixture_process(calls, corrupt=corrupt)), \
                     self.assertRaisesRegex(ValueError, "axiom inventory|unexpected axiom"):
                    context.check_case(source, **self.positive_options())
                self.assertEqual(len(calls), 1)
                recorded = json.loads((Path(directory) / "case_0/process.json").read_bytes())
                self.assertEqual(recorded["status"], "FAILED")
                self.assertFalse(recorded.get("axiom_audit_complete", False))

    def test_bounded_selection_cannot_treat_timeout_as_kernel_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            failure = {"returncode": None, "raw_returncode": -9, "timed_out": True,
                       "output_limit_exceeded": False, "output_decode_error": False,
                       "child_reaped": True, "stdout": "", "stderr": "",
                       "captured_output_bytes": 0, "elapsed_seconds": 0.01}
            with patch.object(replay, "_run", side_effect=lambda command, *args:
                              failure | {"command": command}) as process:
                result = context.check_case(source, **self.positive_options())
            process.assert_called_once()
            self.assertEqual(result["status"], "FAILED")
            self.assertEqual(result["failure_kind"], "case_deadline")
            self.assertTrue(result["timed_out"])
            self.assertIsNone(result["returncode"])
            with self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                replay.original_module_refusal_lines(result, SOURCE)

    def test_rendered_bound_still_rejects_before_process_launch(self):
        raw = SOURCE + b"--" + b"p" * (replay.MAX_SOURCE - len(SOURCE) - 3) + b"\n"
        self.assertEqual(len(raw), replay.MAX_SOURCE)
        with tempfile.TemporaryDirectory() as directory:
            context, source = self.make_context(directory)
            source.write_bytes(raw)
            with patch.object(replay, "_run") as process, \
                 self.assertRaisesRegex(ValueError, "rendered declaration unit exceeds"):
                # A grouping target cannot relax the independent rendered bound.
                context.check_case(source, boundaries=[0, len(raw)], **self.positive_options())
            process.assert_not_called()
            self.assertEqual(source.read_bytes(), raw)
            recorded = json.loads((Path(directory) / "case_0/process.json").read_bytes())
            self.assertEqual(recorded["status"], "FAILED")
            self.assertEqual(recorded["units"], [])

    def test_bounded_selection_cannot_restore_changed_or_absent_model_from_import(self):
        body = replay.inline_model(MODEL)
        for changed in (b"", body.replace(b"n + 1", b"n + 2")):
            with self.subTest(missing=not changed), tempfile.TemporaryDirectory() as directory:
                context, source = self.make_context(directory)
                source.write_bytes(SOURCE.replace(body, changed))
                with patch.object(replay, "_run") as process, \
                     self.assertRaisesRegex(ValueError, "model inventory"):
                    context.check_case(source, **self.positive_options())
                process.assert_not_called()

    def test_scalar_return_keeps_the_same_unconditional_positive_call_and_bound(self):
        import ast
        source = Path(__file__).resolve().parents[1] / "tools/qualify_hia_observed_heap.py"
        tree = ast.parse(source.read_bytes())
        function = next(node for node in tree.body
                        if isinstance(node, ast.FunctionDef) and node.name == "qualify")
        original_cases = next(node for node in function.body
                              if isinstance(node, ast.Assign)
                              and any(isinstance(target, ast.Name) and target.id == "all_sources"
                                      for target in node.targets))
        self.assertEqual(ast.dump(original_cases.value), ast.dump(ast.parse(
            "list(sources) + [capture(SCALAR_RETURN_CASE.read_bytes())]", mode="eval").body))
        loop = next(node for node in function.body if isinstance(node, ast.For)
                    and ast.dump(node.iter) == ast.dump(ast.parse("enumerate(all_sources)", mode="eval").body))
        label = next(node for node in loop.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == "label" for target in node.targets))
        self.assertEqual(ast.dump(label.value), ast.dump(ast.parse(
            '"case_" + str(index) if index < 2 else "scalar_return"', mode="eval").body))
        calls = [node for node in loop.body if isinstance(node, ast.Assign)
                 and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
                 and node.value.func.attr == "check_case"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.positive_options(),
                         {"unit_bytes": 640 * 1024, "append_audit": True})
        guards = [node for node in loop.body if isinstance(node, ast.Expr)
                  and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                  and node.value.func.id == "require"]
        self.assertTrue(any(ast.dump(node.value.args[0]) == ast.dump(ast.parse(
            "len(proof.encode()) <= 2 << 20", mode="eval").body) for node in guards))


if __name__ == "__main__":
    unittest.main()
