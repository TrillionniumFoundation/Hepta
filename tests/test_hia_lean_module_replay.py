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



import pathlib, signal, subprocess
from unittest import mock
module = replay

class BatchControls(unittest.TestCase):
 def setUp(self):
  self.directory=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.directory.name)
  self.env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}
 def tearDown(self):self.directory.cleanup()
 def command(self,body):return [sys.executable,"-I","-S","-B","-c",body]
 def execute(self,bodies,seconds=3.0,limit=1048576):
  return module.run_batch([self.command(body) for body in bodies],self.root,self.env,time.monotonic()+seconds,limit)
 def assert_reaped(self,rows):
  for row in rows:
   if row["launched"]:
    self.assertTrue(row["child_reaped"])
    with self.assertRaises(ChildProcessError):os.waitpid(row["child_pid"],os.WNOHANG)
 def test_success_preserves_command_order_and_streams(self):
  rows=self.execute(["import sys,time;time.sleep(.08);print('first');print('err1',file=sys.stderr)","import sys;print('second');print('err2',file=sys.stderr)"])
  self.assertEqual([r["stdout"] for r in rows],["first\n","second\n"])
  self.assertEqual([r["stderr"] for r in rows],["err1\n","err2\n"])
  self.assertEqual([r["returncode"] for r in rows],[0,0]);self.assert_reaped(rows)
 def test_both_children_start_before_either_completes(self):
  paths=[str(self.root/"a"),str(self.root/"b")];bodies=[]
  for own,peer in ((paths[0],paths[1]),(paths[1],paths[0])):
   bodies.append("import pathlib,time;pathlib.Path("+repr(own)+").write_text('ready');end=time.monotonic()+1\nwhile not pathlib.Path("+repr(peer)+").exists():\n assert time.monotonic()<end\n time.sleep(.005)\nprint('ready')")
  rows=self.execute(bodies);self.assertEqual([r["returncode"] for r in rows],[0,0]);self.assert_reaped(rows)
 def test_exact_shared_output_limit(self):
  rows=self.execute(["import os;os.write(1,b'a'*10)","import os;os.write(2,b'b'*10)"],limit=20)
  self.assertEqual(sum(r["captured_output_bytes"] for r in rows),20);self.assertEqual([r["returncode"] for r in rows],[0,0]);self.assert_reaped(rows)
 def test_combined_output_excess_retires_both(self):
  rows=self.execute(["import os,time;os.write(1,b'a'*12);time.sleep(2)","import os,time;os.write(2,b'b'*12);time.sleep(2)"],limit=20)
  self.assertEqual(sum(r["captured_output_bytes"] for r in rows),20)
  self.assertTrue(any(r["output_limit_exceeded"] for r in rows));self.assertTrue(all(r["returncode"]!=0 for r in rows));self.assert_reaped(rows)
 def test_nonzero_retires_sibling_and_retains_error(self):
  start=time.monotonic();rows=self.execute(["import sys,time;time.sleep(.1);print('specific',file=sys.stderr);sys.exit(7)","import time;time.sleep(10)"])
  self.assertLess(time.monotonic()-start,1.5);self.assertEqual(rows[0]["raw_returncode"],7);self.assertEqual(rows[0]["stderr"],"specific\n")
  self.assertEqual(rows[1]["raw_returncode"],-signal.SIGKILL);self.assertTrue(rows[1]["sibling_failure_retirement"]);self.assert_reaped(rows)
 def test_shared_deadline_retires_all(self):
  rows=self.execute(["import time;time.sleep(10)","import time;time.sleep(10)"],seconds=.5)
  self.assertTrue(all(r["timed_out"] and r["raw_returncode"]==-signal.SIGKILL for r in rows));self.assert_reaped(rows)
 def test_insufficient_reserve_does_not_spawn(self):
  with mock.patch.object(module.subprocess,"Popen",side_effect=AssertionError("must not spawn")):
   rows=self.execute(["pass","pass"],seconds=.1)
  self.assertTrue(all(not r["launched"] and r["timed_out"] for r in rows))
 def test_invalid_utf8_refused(self):
  rows=self.execute(["import os;os.write(1,b'\\xff')","print('valid')"])
  self.assertTrue(rows[0]["output_decode_error"]);self.assertIsNone(rows[0]["returncode"]);self.assert_reaped(rows)
 def test_second_spawn_failure_retires_first(self):
  actual=module.subprocess.Popen;children=[];failure=OSError("second spawn")
  def spawn(*args,**kwargs):
   if children:raise failure
   child=actual(*args,**kwargs);children.append(child);return child
  with mock.patch.object(module.subprocess,"Popen",side_effect=spawn):
   with self.assertRaises(OSError) as got:self.execute(["import time;time.sleep(10)","pass"])
  self.assertIs(got.exception,failure);self.assertEqual(children[0].returncode,-signal.SIGKILL)
  with self.assertRaises(ChildProcessError):os.waitpid(children[0].pid,os.WNOHANG)
 def test_silent_zero_allowance(self):
  rows=self.execute(["pass","pass"],limit=0);self.assertEqual([r["returncode"] for r in rows],[0,0]);self.assert_reaped(rows)
 def test_one_child_original_budget(self):
  rows=self.execute(["print('only')"]);self.assertEqual(rows[0]["stdout"],"only\n");self.assertEqual(rows[0]["returncode"],0);self.assert_reaped(rows)
 def test_third_child_rejected(self):
  with mock.patch.object(module.subprocess,"Popen",side_effect=AssertionError("must not spawn")):
   with self.assertRaises(ValueError):self.execute(["pass","pass","pass"])
 def test_negative_allowance_rejected(self):
  with mock.patch.object(module.subprocess,"Popen",side_effect=AssertionError("must not spawn")):
   with self.assertRaises(ValueError):self.execute(["pass"],limit=-1)
 def test_partial_reads_no_loss_or_duplication(self):
  read=module.os.read
  with mock.patch.object(module.os,"read",side_effect=lambda fd,n:read(fd,min(n,3))):
   rows=self.execute(["print('abcdefghijk')","print('lmnopqrstuv')"])
  self.assertEqual([r["stdout"] for r in rows],["abcdefghijk\n","lmnopqrstuv\n"]);self.assert_reaped(rows)
 def test_cleanup_all_and_primary(self):
  order=[];primary=RuntimeError("original")
  class Bad:
   def __init__(self,label):self.label=label
   def close(self):order.append(self.label);raise OSError(self.label)
  module._close_all([Bad("a"),Bad("b")],primary)
  self.assertEqual(order,["a","b"]);self.assertEqual(len(primary.__notes__),2)
 def test_cleanup_first_error_preserved(self):
  first=OSError("first");second=OSError("second");order=[]
  class Bad:
   def __init__(self,error):self.error=error
   def close(self):order.append(str(self.error));raise self.error
  with self.assertRaises(OSError) as got:module._close_all([Bad(first),Bad(second)])
  self.assertIs(got.exception,first);self.assertEqual(order,["first","second"]);self.assertEqual(len(first.__notes__),1)
class DependencyControls(unittest.TestCase):
 def test_reviewed_dag(self):self.assertEqual(module.validate_dependencies([[],[],[0,1],[0,1],[2,3]],5),[[],[],[0,1],[0,1],[2,3]])
 def test_forward_rejected(self):
  with self.assertRaises(ValueError):module.validate_dependencies([[1],[]],2)
 def test_cycle_rejected(self):
  with self.assertRaises(ValueError):module.validate_dependencies([[],[1]],2)
 def test_duplicate_rejected(self):
  with self.assertRaises(ValueError):module.validate_dependencies([[],[0,0]],2)
 def test_reordering_rejected(self):
  with self.assertRaises(ValueError):module.validate_dependencies([[],[],[1,0]],3)
 def test_bool_rejected(self):
  with self.assertRaises(ValueError):module.validate_dependencies([[],[False]],2)
 def test_missing_unit_rejected(self):
  with self.assertRaises(ValueError):module.validate_dependencies([[]],2)
 def test_negative_rejected(self):
  with self.assertRaises(ValueError):module.validate_dependencies([[],[-1]],2)

class ResourceDagOrganization(unittest.TestCase):
    def source(self, suffix=""):
        return MODEL + b"""namespace HiaMiniControl
def marker : Nat := 1
end HiaMiniControl
namespace HiaActualObservedHeap
def heap_marker : Nat := 1
theorem observed_same_run_complete_and_heap : HiaMiniControl.marker = heap_marker := rfl
end HiaActualObservedHeap
namespace HiaActualMemoryEvents
def memory_marker : Nat := HiaMiniControl.marker
end HiaActualMemoryEvents
#print axioms HiaMiniBase.step_zero
#print axioms HiaActualObservedHeap.observed_same_run_complete_and_heap
""" + suffix.encode()

    def test_complete_bytes_models_and_queries_remain(self):
        source = self.source()
        boundaries, dependencies = replay.resource_declaration_dag(source, {"HiaMiniBase":MODEL}, "HiaMiniControl")
        old = replay.plan_case(source, {"HiaMiniBase":MODEL})
        planned = replay.plan_case(source, {"HiaMiniBase":MODEL}, boundaries=boundaries)
        self.assertEqual(b"".join(source[a:b] for a,b in zip(boundaries,boundaries[1:])), source)
        self.assertEqual(planned["models"], old["models"])
        self.assertEqual(planned["queries"], old["queries"])
        self.assertEqual(dependencies, [[], [], [0,1], [2]])

    def test_missing_region_is_refused(self):
        source = self.source().replace(b"namespace HiaActualMemoryEvents", b"namespace DifferentMemory")
        source = source.replace(b"end HiaActualMemoryEvents", b"end DifferentMemory")
        with self.assertRaises(ValueError):
            replay.resource_declaration_dag(source, {"HiaMiniBase":MODEL}, "HiaMiniControl")

    def test_duplicate_region_is_refused(self):
        source = self.source("namespace HiaActualMemoryEvents\nend HiaActualMemoryEvents\n")
        with self.assertRaises(ValueError):
            replay.resource_declaration_dag(source, {"HiaMiniBase":MODEL}, "HiaMiniControl")

    def test_dependent_heap_is_refused(self):
        source = self.source().replace(b"def heap_marker : Nat := 1", b"def heap_marker : Nat := HiaMiniControl.marker")
        with self.assertRaises(ValueError):
            replay.resource_declaration_dag(source, {"HiaMiniBase":MODEL}, "HiaMiniControl")

    def test_unknown_control_namespace_is_refused(self):
        for namespace in ("OtherControl", True, "", "HiaMiniControl\nimport Foreign"):
            with self.subTest(namespace=namespace), self.assertRaises(ValueError):
                replay.resource_declaration_dag(self.source(), {"HiaMiniBase":MODEL}, namespace)

    def test_original_incomplete_declaration_is_not_split(self):
        source = self.source().replace(b"def memory_marker : Nat := HiaMiniControl.marker",
                                       b"def memory_marker : Nat := (HiaMiniControl.marker")
        with self.assertRaises(ValueError):
            replay.resource_declaration_dag(source, {"HiaMiniBase":MODEL}, "HiaMiniControl")

class HeldLeaderGroupControl(unittest.TestCase):
    setUp = BatchControls.setUp
    tearDown = BatchControls.tearDown
    command = BatchControls.command
    execute = BatchControls.execute
    assert_reaped = BatchControls.assert_reaped
    def test_exited_leader_with_live_pipe_descendant_keeps_owned_group(self):
        body = ("import os,sys,time\n"
                "pid=os.fork()\n"
                "if pid:os._exit(0)\n"
                "os.write(1,b'descendant-ready\\n')\n"
                "time.sleep(30)\n")
        rows = self.execute([body], seconds=0.65)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["timed_out"])
        self.assertIsNone(row["returncode"])
        self.assertEqual(row["raw_returncode"], 0)
        self.assertEqual(row["stdout"], "descendant-ready\n")
        self.assertTrue(row["output_capture_complete"])
        self.assert_reaped(rows)

class SharedOrganizationDeadline(unittest.TestCase):
    def engine(self, root):
        engine = replay.DagColdModules.__new__(replay.DagColdModules)
        engine.overall_deadline = 500.0
        engine.report = {"status":"PASS"}
        engine.model_sources = {"HiaMiniBase":MODEL}
        engine.models = (replay.Model("HiaMiniBase", root/"model.lean", replay.digest(MODEL)),)
        engine.directory = root/"evidence"; engine.directory.mkdir()
        engine.model_directory = root/"models"; engine.model_directory.mkdir()
        engine.sysroot = root
        engine.executable = Path(sys.executable)
        engine.compiled = {}; engine.case_index = 0
        engine._unchanged = lambda: None
        return engine

    def test_planning_time_cannot_reset_original_case_deadline(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root/"case.lean"
            raw = ResourceDagOrganization().source(); source.write_bytes(raw)
            boundaries, dependencies = replay.resource_declaration_dag(raw, {"HiaMiniBase":MODEL}, "HiaMiniControl")
            engine = self.engine(root)
            with patch.object(replay.time, "monotonic", return_value=100.0), patch.object(replay.subprocess, "Popen") as spawn:
                result = engine.check_dag_case(source, boundaries=boundaries, dependencies=dependencies,
                                               case_started=1.0, expected_source=raw)
            spawn.assert_not_called()
            self.assertEqual(result["shared_deadline_monotonic"], 61.0)
            self.assertTrue(result["timed_out"])
            self.assertEqual(result["status"], "FAILED")

    def test_source_changed_after_planning_is_refused_before_spawn(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root/"case.lean"
            raw = ResourceDagOrganization().source(); source.write_bytes(raw)
            boundaries, dependencies = replay.resource_declaration_dag(raw, {"HiaMiniBase":MODEL}, "HiaMiniControl")
            engine = self.engine(root)
            with patch.object(replay.subprocess, "Popen") as spawn, self.assertRaisesRegex(ValueError, "after dependency planning"):
                engine.check_dag_case(source, boundaries=boundaries, dependencies=dependencies,
                                      expected_source=raw+b" ")
            spawn.assert_not_called()

if __name__ == "__main__":
    unittest.main()
