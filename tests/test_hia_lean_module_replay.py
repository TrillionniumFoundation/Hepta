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


class DagFinalRefusal(unittest.TestCase):
    def fixture(self, root):
        body = b"""namespace HiaMiniTrace
open HiaMiniBase
theorem left : step 0 = 1 := step_zero
theorem right : step 0 = 1 := step_zero
theorem changed : False := by decide +kernel
end HiaMiniTrace
#print axioms HiaMiniBase.step_zero
#print axioms HiaMiniTrace.left
#print axioms HiaMiniTrace.right
"""
        raw = b"import Lean.Elab.Tactic.Omega\n" + replay.inline_model(MODEL) + body
        source = root / "refusal.lean"
        source.write_bytes(raw)
        engine = SharedOrganizationDeadline().engine(root)
        engine.overall_deadline = time.monotonic() + replay.GATE_SECONDS
        cuts = [0, raw.index(b"theorem right"), raw.index(b"theorem changed"), len(raw)]
        return engine, source, raw, cuts, [[], [0], [1]]

    def run_case(self, root, fault="semantic"):
        engine, source, raw, cuts, dependencies = self.fixture(root)
        def batch(commands, cwd, environment, deadline, budget, *, refill, completed):
            self.assertLessEqual(len(commands), 2)
            self.assertLessEqual(deadline, time.monotonic() + replay.CASE_SECONDS)
            self.assertEqual(budget, replay.MAX_OUTPUT)
            commands, processes = list(commands), []
            index = 0
            while index < len(commands):
                command = commands[index]
                lines = Path(command[-1]).read_text().splitlines()
                final = any(line.startswith("theorem changed") for line in lines)
                failed = final or fault == "earlier_error" and index == 0
                out = "".join("'" + line.removeprefix("#print axioms ")
                              + "' does not depend on any axioms\n"
                              for line in lines if line.startswith("#print axioms "))
                if final and fault == "missing_audit":
                    out = ""
                if final and fault == "forbidden_axiom":
                    out = out.replace("does not depend on any axioms", "depends on axioms: [sorryAx]", 1)
                if failed and fault != "no_error":
                    if fault == "header_error":
                        line = 1
                    elif fault == "appended_audit_error":
                        line = next(i + 1 for i, text in enumerate(lines) if text.startswith("#print axioms"))
                    else:
                        marker = "theorem changed" if final else "theorem "
                        line = next(i + 1 for i, text in enumerate(lines) if text.startswith(marker))
                    out = str(command[-1]) + ":" + str(line) + ":1: error: type mismatch\n" + out
                code = 1 if failed else 0
                if final and fault == "signal":
                    code = -9
                if final and fault == "deadline":
                    code = None
                if not failed:
                    Path(command[2]).write_bytes(b"fresh checked predecessor")
                process = {"returncode": code, "raw_returncode": code,
                    "output_capture_complete": True,
                    "batch_stop_reason": "kernel_exit" if failed else None,
                    "sibling_failure_retirement": False,
                    "timed_out": final and fault == "deadline",
                    "output_limit_exceeded": final and fault == "output_limit",
                    "output_decode_error": final and fault == "decode_error",
                    "child_reaped": not (final and fault == "unreaped"),
                    "stdout": out, "stderr": "", "captured_output_bytes": len(out.encode()),
                    "elapsed_seconds": 0.001, "command": command}
                processes.append(process)
                completed(index, process)
                if not failed:
                    next_command = refill()
                    if next_command is not None:
                        commands.append(next_command)
                index += 1
            return processes
        with patch.object(replay, "run_batch", side_effect=batch):
            process = engine.check_dag_case(source, boundaries=cuts, dependencies=dependencies,
                                            expected_source=raw, final_refusal=True)
        return process, raw

    def test_completed_final_refusal_retains_full_source_and_axiom_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            process, raw = self.run_case(Path(directory))
        self.assertEqual(process["status"], "FAILED")
        self.assertEqual(process["failure_kind"], "kernel_exit")
        self.assertEqual(process["returncode"], 1)
        self.assertEqual(process["failed_unit"], "HiaReplayUnit2")
        self.assertEqual(process["source_sha256"], replay.digest(raw))
        self.assertEqual(process["source_bytes"], len(raw))
        self.assertEqual(process["original_case_seconds"], 60.0)
        self.assertEqual(process["max_live_children"], 2)
        self.assertTrue(process["all_original_bytes_accounted_for"])
        self.assertEqual([(unit["start"], unit["stop"]) for unit in process["units"]],
                         [(0, raw.index(b"theorem right")),
                          (raw.index(b"theorem right"), raw.index(b"theorem changed")),
                          (raw.index(b"theorem changed"), len(raw))])
        self.assertTrue(all("olean_sha256" in unit for unit in process["units"][:-1]))
        self.assertNotIn("olean_sha256", process["units"][-1])
        errors, locations = replay.original_module_refusal_lines(process, raw)
        self.assertEqual(errors, [raw[:raw.index(b"theorem changed")].count(b"\n") + 1])
        self.assertEqual(locations[0]["restored_header_lines"], 4)
        self.assertEqual(len(process["axiom_inventory"]), 3)

    def test_incomplete_process_or_prior_failure_cannot_supply_a_refusal(self):
        for fault in ("deadline", "output_limit", "decode_error", "unreaped", "signal", "earlier_error"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                process, raw = self.run_case(Path(directory), fault)
                self.assertEqual(process["status"], "FAILED")
                self.assertIsNone(process["returncode"])
                self.assertNotEqual(process["failure_kind"], "kernel_exit")
                with self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                    replay.original_module_refusal_lines(process, raw)

    def test_exit_alone_cannot_replace_original_errors_and_complete_axiom_audit(self):
        for fault in ("missing_audit", "forbidden_axiom", "no_error", "header_error", "appended_audit_error"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                process, raw = self.run_case(Path(directory), fault)
                self.assertEqual(process["status"], "FAILED")
                with self.assertRaises(ValueError):
                    replay.original_module_refusal_lines(process, raw)

    def test_changed_dependency_inventory_cannot_move_the_error_into_original_source(self):
        with tempfile.TemporaryDirectory() as directory:
            process, raw = self.run_case(Path(directory))
        process["units"][-1]["dependencies"] = [0]
        with self.assertRaisesRegex(ValueError, "declaration dependencies changed"):
            replay.original_module_refusal_lines(process, raw)


class RefinedDeclarationOrganization(unittest.TestCase):
    def plan(self, raw, unit_bytes=1):
        boundaries, graph = replay.refine_declaration_dag(
            raw, {"HiaMiniBase": MODEL}, [0, len(raw)], [[]], unit_bytes=unit_bytes)
        plan = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=boundaries)
        ancestors = []
        for row in graph:
            complete = set(row)
            for owner in row:
                complete.update(ancestors[owner])
            ancestors.append(complete)
        return boundaries, graph, plan, ancestors

    def source(self, declarations):
        return MODEL + b"namespace HiaRefined\n" + declarations + (
            b"end HiaRefined\n#print axioms HiaMiniBase.step_zero\n")

    def unit(self, plan, marker):
        found = [index for index, unit in enumerate(plan["units"]) if marker in unit["body"]]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_every_original_interval_model_and_final_query_is_retained(self):
        raw = self.source(b"def left : Nat := 1\ndef right : Nat := 2\n"
                          b"theorem together : left + right = 3 := rfl\n")
        cuts, graph, plan, ancestors = self.plan(raw)
        original = replay.plan_case(raw, {"HiaMiniBase": MODEL})
        self.assertEqual(b"".join(raw[a:b] for a, b in zip(cuts, cuts[1:])), raw)
        self.assertEqual(plan["models"], original["models"])
        self.assertEqual(plan["queries"], original["queries"])
        self.assertEqual(plan["source_sha256"], original["source_sha256"])
        self.assertEqual(ancestors[-1], set(range(len(graph) - 1)))

    def test_independent_definitions_and_their_actual_join_are_preserved(self):
        raw = self.source(b"def left : Nat := 1\ndef right : Nat := 2\n"
                          b"theorem together : left + right = 3 := rfl\n")
        _, _, plan, ancestors = self.plan(raw)
        left, right, join = (self.unit(plan, token) for token in
                            (b"def left ", b"def right ", b"theorem together "))
        self.assertNotIn(left, ancestors[right])
        self.assertTrue({left, right} <= ancestors[join])

    def test_qualified_references_and_ambiguous_short_names_keep_all_owners(self):
        raw = MODEL + b"""namespace HiaLeft
def duplicate : Nat := 1
end HiaLeft
namespace HiaRight
def duplicate : Nat := 1
end HiaRight
namespace HiaRefined
def chosen : Nat := HiaRight.duplicate
end HiaRefined
#print axioms HiaMiniBase.step_zero
"""
        _, _, plan, ancestors = self.plan(raw)
        owners = {index for index, unit in enumerate(plan["units"])
                  if b"def duplicate " in unit["body"]}
        self.assertEqual(len(owners), 2)
        self.assertTrue(owners <= ancestors[self.unit(plan, b"def chosen ")])

    def test_comments_and_string_contents_do_not_create_dependencies(self):
        raw = self.source(b"def left : Nat := 1\n"
                          b'def text : String := "left" -- left\n'
                          b"def right : Nat := 2 /- left /- left -/ -/\n")
        _, _, plan, ancestors = self.plan(raw)
        left = self.unit(plan, b"def left ")
        self.assertNotIn(left, ancestors[self.unit(plan, b"def text ")])
        self.assertNotIn(left, ancestors[self.unit(plan, b"def right ")])


    def test_restored_local_irreducibility_keeps_its_declaration(self):
        raw = self.source(b"def left : Nat := 1\nattribute [local irreducible] left\n"
                          b"def independent : Nat := 2\n")
        _, _, plan, ancestors = self.plan(raw)
        self.assertIn(self.unit(plan, b"def left "),
                      ancestors[self.unit(plan, b"def independent ")])

    def test_single_large_declaration_is_never_split_to_meet_target(self):
        declaration = b"def large : Nat := (\n" + b"  1 +\n" * 40 + b"  1)\n"
        raw = self.source(declaration)
        cuts, _, plan, _ = self.plan(raw, unit_bytes=80)
        begin = raw.index(declaration)
        end = begin + len(declaration)
        self.assertFalse(any(begin < cut < end for cut in cuts))
        self.assertEqual(sum(declaration in unit["body"] for unit in plan["units"]), 1)

    def test_refinement_does_not_repair_an_incomplete_original_audit_graph(self):
        raw = self.source(b"def left : Nat := 1\n")
        with self.assertRaisesRegex(ValueError, "original final axiom audit"):
            replay.refine_declaration_dag(
                raw, {"HiaMiniBase": MODEL}, [0, len(MODEL), len(raw)], [[], []],
                unit_bytes=1)

    def test_implicit_generated_names_cannot_be_assumed_independent(self):
        for declaration in (b"structure Record where\n  field : Nat\n",
                            b"inductive Choice where\n  | one\n",
                            b"example : 1 = 1 := rfl\n"):
            with self.subTest(declaration=declaration), self.assertRaisesRegex(
                    ValueError, "explicit named scalar declarations"):
                self.plan(self.source(declaration))

    def test_unchanged_small_plan_retains_original_dependencies(self):
        raw = ResourceDagOrganization().source()
        cuts, graph = replay.resource_declaration_dag(raw, {"HiaMiniBase": MODEL}, "HiaMiniControl")
        refined, actual = replay.refine_declaration_dag(raw, {"HiaMiniBase": MODEL}, cuts, graph)
        self.assertEqual(refined, cuts)
        self.assertEqual(actual, graph)


class SampleDeclarationOrganization(unittest.TestCase):
    def source(self):
        return MODEL + b"""namespace HiaSampleOrganization
def shared : Nat := 0
def sample_0_first : Nat := shared
theorem sample_0_last : sample_0_first = 0 := rfl
def sample_1_first : Nat := shared
theorem sample_1_last : sample_1_first = 0 := rfl
theorem joined : sample_0_first = sample_1_first := rfl
end HiaSampleOrganization
#print axioms HiaMiniBase.step_zero
"""

    def test_contiguous_sample_bodies_are_never_cut_in_the_middle(self):
        raw = self.source()
        cuts = replay._sample_declaration_boundaries(raw, {"HiaMiniBase": MODEL})
        for number in (0, 1):
            begin = raw.index(("def sample_" + str(number) + "_first ").encode())
            last = raw.index(("theorem sample_" + str(number) + "_last ").encode())
            self.assertIn(begin, cuts)
            self.assertFalse(any(begin < cut <= last for cut in cuts))
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])), raw)

    def test_large_default_preserves_complete_models_queries_and_audit(self):
        raw = b"/-" + b"padding " * 68000 + b"-/\n" + self.source()
        original = replay.plan_case(raw, {"HiaMiniBase": MODEL})
        cuts, graph = replay.refine_declaration_dag(
            raw, {"HiaMiniBase": MODEL}, [0,len(raw)], [[]])
        planned = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        self.assertLess(len(cuts), 10)
        self.assertEqual(planned["models"], original["models"])
        self.assertEqual(planned["queries"], original["queries"])
        self.assertEqual(planned["source_sha256"], original["source_sha256"])
        ancestors = []
        for row in graph:
            complete = set(row)
            for parent in row:
                complete.update(ancestors[parent])
            ancestors.append(complete)
        self.assertEqual(ancestors[-1], set(range(len(graph)-1)))

    def test_unlabelled_complete_case_keeps_original_dependency_organization(self):
        raw = b"/-" + b"padding " * 68000 + b"-/\n" + ResourceDagOrganization().source()
        cuts, graph = replay.resource_declaration_dag(
            raw, {"HiaMiniBase": MODEL}, "HiaMiniControl")
        self.assertIsNone(replay._sample_declaration_boundaries(raw, {"HiaMiniBase": MODEL}))
        self.assertEqual(replay.refine_declaration_dag(
            raw, {"HiaMiniBase": MODEL}, cuts, graph), (cuts, graph))

    def test_same_sample_label_in_distinct_namespaces_does_not_merge(self):
        raw = MODEL + b"""namespace HiaLeft
def sample_0_value : Nat := 1
end HiaLeft
namespace HiaRight
def sample_0_value : Nat := 2
end HiaRight
#print axioms HiaMiniBase.step_zero
"""
        cuts = replay._sample_declaration_boundaries(raw, {"HiaMiniBase": MODEL})
        self.assertIn(raw.index(b"def sample_0_value : Nat := 2"), cuts)
        planned = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        self.assertEqual(b"".join(raw[x["start"]:x["stop"]] for x in planned["units"]),raw)

    def test_schedule_prioritizes_complete_dependent_path_without_new_edges(self):
        plan = {"units":[{"body":b"x"},{"body":b"short"},
                         {"body":b"x"*100},{"body":b"join"}]}
        dependencies = [[],[],[0],[1,2]]
        before = [list(row) for row in dependencies]
        costs = replay._declaration_schedule_costs(plan, dependencies)
        self.assertGreater(costs[0], costs[1])
        self.assertEqual(dependencies,before)
        self.assertEqual(sorted([0,1],key=lambda index:(-costs[index],index)),[0,1])

    def test_schedule_rejects_missing_or_forward_dependencies(self):
        plan = {"units":[{"body":b"x"},{"body":b"y"}]}
        for dependencies in ([[]], [[1],[]], [[],[True]]):
            with self.subTest(dependencies=dependencies), self.assertRaises(ValueError):
                replay._declaration_schedule_costs(plan,dependencies)


class OpenedNamespaceDependencies(unittest.TestCase):
    plan = RefinedDeclarationOrganization.plan
    unit = RefinedDeclarationOrganization.unit

    def test_restored_open_requires_earlier_namespace_declaration(self):
        raw = MODEL + b"""namespace HiaEarlier
def first : Nat := 1
end HiaEarlier
namespace HiaLater
open HiaEarlier
def unrelated : Nat := 2
def last : Nat := unrelated
end HiaLater
#print axioms HiaMiniBase.step_zero
"""
        _, _, plan, ancestors = self.plan(raw)
        self.assertIn(self.unit(plan, b"def first "),
                      ancestors[self.unit(plan, b"def unrelated ")])

    def test_open_only_needs_first_namespace_owner_not_every_later_constant(self):
        raw = MODEL + b"""namespace HiaEarlier
def first : Nat := 1
def independent : Nat := 2
end HiaEarlier
namespace HiaLater
open HiaEarlier
def unrelated : Nat := 3
def last : Nat := unrelated
end HiaLater
#print axioms HiaMiniBase.step_zero
"""
        _, _, plan, ancestors = self.plan(raw)
        needed = ancestors[self.unit(plan, b"def unrelated ")]
        self.assertIn(self.unit(plan, b"def first "), needed)
        self.assertNotIn(self.unit(plan, b"def independent "), needed)

    def test_qualified_open_keeps_nested_namespace_owner(self):
        raw = MODEL + b"""namespace HiaOuter
namespace HiaEarlier
def first : Nat := 1
end HiaEarlier
end HiaOuter
namespace HiaLater
open HiaOuter.HiaEarlier
def unrelated : Nat := 2
def last : Nat := unrelated
end HiaLater
#print axioms HiaMiniBase.step_zero
"""
        _, _, plan, ancestors = self.plan(raw)
        self.assertIn(self.unit(plan, b"def first "),
                      ancestors[self.unit(plan, b"def unrelated ")])


class BatchTimingObservation(unittest.TestCase):
    setUp = BatchControls.setUp
    tearDown = BatchControls.tearDown
    command = BatchControls.command
    execute = BatchControls.execute
    assert_reaped = BatchControls.assert_reaped

    def test_early_exit_and_closed_streams_are_recorded_before_batch_finishes(self):
        rows = self.execute(["print('fast')", "import time;time.sleep(.6);print('slow')"])
        self.assertEqual([row["returncode"] for row in rows], [0, 0])
        fast = max(rows[0]["exit_observed_monotonic"], rows[0]["streams_eof_observed_monotonic"])
        slow = max(rows[1]["exit_observed_monotonic"], rows[1]["streams_eof_observed_monotonic"])
        self.assertLess(fast + .25, slow)
        for row in rows:
            self.assertLess(row["started_monotonic"], row["exit_observed_monotonic"])
            self.assertLess(row["exit_observed_monotonic"], row["deadline_monotonic"])
        self.assert_reaped(rows)


class ContinuousDeclarationQueue(unittest.TestCase):
    setUp = BatchControls.setUp
    tearDown = BatchControls.tearDown
    command = BatchControls.command
    assert_reaped = BatchControls.assert_reaped

    def queued(self, bodies, seconds=3.0, limit=1048576, callback=None):
        pending = [self.command(body) for body in bodies]
        initial, pending = pending[:2], pending[2:]
        completed = []
        def refill():
            return pending.pop(0) if pending else None
        def complete(index, row):
            self.assertTrue(row["child_reaped"])
            self.assertEqual(row["returncode"], 0)
            self.assertIsNotNone(row["exit_observed_monotonic"])
            self.assertIsNotNone(row["streams_eof_observed_monotonic"])
            with self.assertRaises(ChildProcessError):
                os.waitpid(row["child_pid"], os.WNOHANG)
            completed.append(index)
            if callback is not None:callback(index, row)
        rows = replay.run_batch(initial, self.root, self.env, time.monotonic()+seconds,
                                limit, refill=refill, completed=complete)
        return rows, completed

    def test_reaped_short_job_refills_while_long_sibling_is_live_and_bound_is_two(self):
        done = str(self.root/"slow-finished")
        bodies = ["print('fast')",
                  "import pathlib,time;time.sleep(.6);pathlib.Path("+repr(done)+").write_text('done');print('slow')",
                  "import pathlib;assert not pathlib.Path("+repr(done)+").exists();print('refilled')"]
        actual = replay.subprocess.Popen; children = []; held = []
        def spawn(*args, **kwargs):
            child = actual(*args, **kwargs);children.append(child)
            held.append(sum(process.returncode is None for process in children))
            return child
        with patch.object(replay.subprocess, "Popen", side_effect=spawn):
            rows, completed = self.queued(bodies)
        self.assertEqual([row["stdout"] for row in rows], ["fast\n","slow\n","refilled\n"])
        self.assertEqual([row["returncode"] for row in rows], [0,0,0])
        self.assertEqual(max(held), 2)
        self.assertLess(rows[2]["started_monotonic"], rows[1]["exit_observed_monotonic"])
        self.assertEqual(sorted(completed), [0,1,2]);self.assert_reaped(rows)

    def test_all_refills_share_one_total_output_allowance(self):
        rows, _ = self.queued(["import os;os.write(1,b'a'*6)",
                              "import os,time;time.sleep(.2);os.write(2,b'b'*6)",
                              "import os;os.write(1,b'c'*6)"], limit=15)
        self.assertEqual(len(rows),3)
        self.assertEqual(sum(row["captured_output_bytes"] for row in rows),15)
        self.assertTrue(any(row["output_limit_exceeded"] for row in rows))
        self.assert_reaped(rows)

    def test_refilled_process_keeps_original_absolute_deadline(self):
        rows, _ = self.queued(["print('fast')","import time;time.sleep(10)",
                              "import time;time.sleep(10)"],seconds=.6)
        self.assertEqual(len(rows),3)
        self.assertEqual(len({row["deadline_monotonic"] for row in rows}),1)
        self.assertEqual(rows[0]["returncode"],0)
        self.assertTrue(all(row["timed_out"]and row["raw_returncode"]==-signal.SIGKILL
                            for row in rows[1:]))
        self.assert_reaped(rows)

    def test_kernel_failure_cannot_release_a_dependency_or_launch_another_job(self):
        forbidden=str(self.root/"must-not-launch")
        rows, completed=self.queued(["import sys;sys.exit(7)","import time;time.sleep(10)",
                                     "import pathlib;pathlib.Path("+repr(forbidden)+").write_text('bad')"])
        self.assertEqual(len(rows),2);self.assertFalse(completed)
        self.assertEqual(rows[0]["raw_returncode"],7)
        self.assertEqual(rows[1]["raw_returncode"],-signal.SIGKILL)
        self.assertFalse(Path(forbidden).exists());self.assert_reaped(rows)

    def test_refill_spawn_failure_retires_the_other_live_original_group(self):
        actual=replay.subprocess.Popen;children=[];failure=OSError("refill spawn")
        def spawn(*args,**kwargs):
            if len(children)==2:raise failure
            child=actual(*args,**kwargs);children.append(child);return child
        with patch.object(replay.subprocess,"Popen",side_effect=spawn):
            with self.assertRaises(OSError)as observed:
                self.queued(["pass","import time;time.sleep(10)","pass"])
        self.assertIs(observed.exception,failure)
        self.assertEqual([child.returncode for child in children],[0,-signal.SIGKILL])
        for child in children:
            with self.assertRaises(ChildProcessError):os.waitpid(child.pid,os.WNOHANG)

    def test_completed_artifact_rejection_retires_sibling_and_keeps_primary_error(self):
        actual=replay.subprocess.Popen;children=[];failure=RuntimeError("artifact changed")
        def spawn(*args,**kwargs):
            child=actual(*args,**kwargs);children.append(child);return child
        def reject(index,row):raise failure
        with patch.object(replay.subprocess,"Popen",side_effect=spawn):
            with self.assertRaises(RuntimeError)as observed:
                self.queued(["pass","import time;time.sleep(10)","pass"],callback=reject)
        self.assertIs(observed.exception,failure)
        self.assertEqual([child.returncode for child in children],[0,-signal.SIGKILL])
        for child in children:
            with self.assertRaises(ChildProcessError):os.waitpid(child.pid,os.WNOHANG)

    def test_exited_leader_does_not_release_slot_until_descendant_streams_close(self):
        marker=str(self.root/"descendant-streams-finished")
        first=("import os,pathlib,time\n"
               "pid=os.fork()\n"
               "if pid:os._exit(0)\n"
               "time.sleep(.3)\npathlib.Path("+repr(marker)+").write_text('done')\n"
               "print('descendant')\n")
        third="import pathlib;assert pathlib.Path("+repr(marker)+").exists();print('after-eof')"
        # Keep the sibling live until the first group's streams close. A fixed
        # sleep can finish first on a loaded host and legitimately free its slot.
        release_read,release_write=os.pipe()
        actual=replay.subprocess.Popen
        sibling="import os;assert os.read("+str(release_read)+",1)==b'r'"
        def spawn(*args,**kwargs):
            self.assertNotIn("pass_fds",kwargs)
            return actual(*args,pass_fds=(release_read,),**kwargs)
        def complete(index,row):
            if index==0:
                self.assertEqual(row["stdout"],"descendant\n")
                self.assertEqual(os.write(release_write,b"r"),1)
        try:
            with patch.object(replay.subprocess,"Popen",side_effect=spawn):
                rows,_=self.queued([first,sibling,third],callback=complete)
        finally:
            os.close(release_read)
            os.close(release_write)
        self.assertEqual([row["returncode"]for row in rows],[0,0,0])
        self.assertGreater(rows[0]["streams_eof_observed_monotonic"]-
                           rows[0]["exit_observed_monotonic"],.1)
        self.assertGreaterEqual(rows[2]["started_monotonic"],rows[0]["streams_eof_observed_monotonic"])
        self.assert_reaped(rows)

    def test_incomplete_callback_pair_is_refused_before_spawn(self):
        with patch.object(replay.subprocess,"Popen",side_effect=AssertionError("must not spawn")):
            with self.assertRaises(ValueError):
                replay.run_batch([self.command("pass")],self.root,self.env,time.monotonic()+3,
                                 1048576,refill=lambda:None)


class BoundedSampleDeclarationOrganization(unittest.TestCase):
    def source(self, declarations, padding=0):
        return (b"/-" + b"x" * padding + b"-/\n" + MODEL
                + b"namespace HiaBoundedSamples\ndef shared : Nat := 1\n"
                + declarations
                + b"end HiaBoundedSamples\n#print axioms HiaMiniBase.step_zero\n")

    def test_large_single_declaration_is_kept_whole_before_next_sample_chunk(self):
        declaration = (b"def sample_0_first : Nat := (1\n"
                       + b"  + 0\n" * 23000 + b")\n")
        raw = self.source(declaration + b"def sample_0_second : Nat := shared\n")
        cuts = replay._sample_declaration_boundaries(raw, {"HiaMiniBase": MODEL})
        begin = raw.index(declaration); stop = begin + len(declaration)
        self.assertIn(stop, cuts)
        self.assertFalse(any(begin < cut < stop for cut in cuts))
        planned = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        self.assertEqual(sum(declaration in unit["body"] for unit in planned["units"]), 1)
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])), raw)

    def test_independent_large_chunks_keep_all_bytes_without_invented_order_edges(self):
        declarations = b"".join(
            ("def sample_0_value_" + str(i) + " : Nat := shared\n").encode()
            + b"/-" + b"x" * (128 * 1024) + b"-/\n"
            for i in range(4))
        raw = self.source(declarations + b"theorem joined : shared = 1 := rfl\n")
        cuts, graph = replay.refine_declaration_dag(
            raw, {"HiaMiniBase": MODEL}, [0,len(raw)], [[]])
        plan = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        original = replay.plan_case(raw, {"HiaMiniBase": MODEL})
        indices = [next(index for index,unit in enumerate(plan["units"])
                        if ("def sample_0_value_" + str(i) + " ").encode() in unit["body"])
                   for i in range(4)]
        self.assertEqual(len(set(indices)),4)
        for index in indices:
            self.assertFalse((set(indices)-{index}) & set(graph[index]))
        ancestors = []
        for row in graph:
            complete = set(row)
            for owner in row:complete.update(ancestors[owner])
            ancestors.append(complete)
        self.assertEqual(ancestors[-1],set(range(len(graph)-1)))
        self.assertEqual(plan["models"],original["models"])
        self.assertEqual(plan["queries"],original["queries"])
        self.assertEqual(plan["source_sha256"],original["source_sha256"])
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])),raw)

    def test_cross_sample_theorem_and_restored_attribute_still_require_exact_owner(self):
        declarations = (b"def sample_2_prior : Nat := 1\n"
                        b"attribute [local irreducible] sample_2_prior\n"
                        b"def sample_3_first : Nat := shared\n"
                        + b"/-" + b"x" * (128 * 1024) + b"-/\n"
                        + b"theorem sample_3_second : sample_2_prior = 1 := by\n"
                        b"  unfold sample_2_prior\n  rfl\n")
        raw = self.source(declarations,padding=400000)
        cuts,graph = replay.refine_declaration_dag(
            raw,{"HiaMiniBase":MODEL},[0,len(raw)],[[]])
        plan = replay.plan_case(raw,{"HiaMiniBase":MODEL},boundaries=cuts)
        def owner(marker):
            return next(index for index,unit in enumerate(plan["units"])
                        if marker in unit["body"])
        prior, first, second = map(owner,(b"def sample_2_prior ",b"def sample_3_first ",
                                          b"theorem sample_3_second "))
        ancestors = []
        for row in graph:
            complete=set(row)
            for parent in row:complete.update(ancestors[parent])
            ancestors.append(complete)
        self.assertNotEqual(first,second)
        self.assertIn(prior,ancestors[first])
        self.assertIn(prior,ancestors[second])
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])),raw)

class ProofSampleChunkOrganization(unittest.TestCase):
    def source(self, declaration_kind, padding):
        first = (declaration_kind + " sample_0_first : "
                 + ("1 = 1 := rfl\n" if declaration_kind == "theorem" else "Nat := 1\n")).encode()
        second = (declaration_kind + " sample_0_second : "
                  + ("1 = 1 := rfl\n" if declaration_kind == "theorem" else "Nat := 1\n")).encode()
        return (MODEL + b"namespace HiaProofChunks\n" + first
                + b"/-" + b"x" * padding + b"-/\n" + second
                + b"end HiaProofChunks\n#print axioms HiaMiniBase.step_zero\n"), second

    def test_theorem_led_sample_splits_at_complete_boundary_with_all_original_context(self):
        raw, second = self.source("theorem", 64 * 1024)
        cuts = replay._sample_declaration_boundaries(raw, {"HiaMiniBase": MODEL})
        self.assertIn(raw.index(second), cuts)
        planned = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        original = replay.plan_case(raw, {"HiaMiniBase": MODEL})
        self.assertEqual(planned["models"], original["models"])
        self.assertEqual(planned["queries"], original["queries"])
        self.assertEqual(planned["source_sha256"], original["source_sha256"])
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])),raw)

    def test_definition_led_sample_retains_its_previous_target_and_single_declaration_bound(self):
        raw, second = self.source("def", 64 * 1024)
        cuts = replay._sample_declaration_boundaries(raw, {"HiaMiniBase": MODEL})
        self.assertNotIn(raw.index(second), cuts)
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])),raw)
        large = (MODEL + b"namespace HiaProofChunks\n"
                 + b"theorem sample_0_large : (1\n" + b"  + 0\n" * 13000
                 + b") = 1 := rfl\n"
                 + b"theorem sample_0_next : 1 = 1 := rfl\n"
                 + b"end HiaProofChunks\n#print axioms HiaMiniBase.step_zero\n")
        cuts = replay._sample_declaration_boundaries(large, {"HiaMiniBase":MODEL})
        begin=large.index(b"theorem sample_0_large")
        end=large.index(b"theorem sample_0_next")
        self.assertFalse(any(begin<cut<end for cut in cuts))
        self.assertIn(end,cuts)

class CaseScopedPlanningFacts(unittest.TestCase):
    def test_one_case_reuses_the_full_scan_for_distinct_valid_partitions(self):
        models = {"HiaMiniBase": MODEL}
        expected_small = replay.plan_case(SOURCE, models, unit_bytes=200)
        expected_whole = replay.plan_case(SOURCE, models, boundaries=[0, len(SOURCE)])
        with patch.object(replay, "_scan_case_facts", wraps=replay._scan_case_facts) as scan:
            with replay._case_planning():
                self.assertEqual(replay.plan_case(SOURCE, models, unit_bytes=200), expected_small)
                self.assertEqual(replay.plan_case(SOURCE, models, boundaries=[0, len(SOURCE)]), expected_whole)
                self.assertEqual(scan.call_count, 1)
            self.assertEqual(replay.plan_case(SOURCE, models, unit_bytes=200), expected_small)
            self.assertEqual(scan.call_count, 2)

    def test_exact_source_and_all_model_bytes_are_cache_identity(self):
        models = {"HiaMiniBase": MODEL}
        changed = SOURCE.replace(b"def expected : Nat := step 0", b"def expected : Nat := step 1")
        self.assertEqual(len(changed), len(SOURCE))
        with replay._case_planning():
            first = replay.plan_case(SOURCE, models)
            other = replay.plan_case(changed, models)
            self.assertNotEqual(first["source_sha256"], other["source_sha256"])
            altered_model = MODEL.replace(b"n + 1", b"n + 2")
            absent = replay.plan_case(SOURCE, {"HiaMiniBase": altered_model})
            self.assertEqual(absent["models"], [])
            self.assertEqual(replay.plan_case(SOURCE, models), first)
            mutable = bytearray(MODEL)
            self.assertEqual(replay.plan_case(SOURCE, {"HiaMiniBase": mutable}), first)
            mutable[mutable.index(b"n + 1") + 4] = ord("2")
            self.assertEqual(replay.plan_case(SOURCE, {"HiaMiniBase": mutable})["models"], [])
            with self.assertRaises(ValueError):
                replay.plan_case(bytearray(SOURCE), models)

    def test_returned_mutable_inventories_do_not_poison_reused_facts(self):
        models = {"HiaMiniBase": MODEL}
        expected = replay.plan_case(SOURCE, models, unit_bytes=200)
        with replay._case_planning():
            value = replay.plan_case(SOURCE, models, unit_bytes=200)
            value["models"][0]["name"] = "Forged"
            value["queries"][0]["name"] = "HiaForged.value"
            value["queries"].clear()
            value["units"][0]["body"] = b"omitted"
            value["units"].clear()
            self.assertEqual(replay.plan_case(SOURCE, models, unit_bytes=200), expected)

    def test_scope_is_discarded_after_success_and_exception(self):
        models = {"HiaMiniBase": MODEL}
        with patch.object(replay, "_scan_case_facts", wraps=replay._scan_case_facts) as scan:
            for fail in (False, True):
                try:
                    with replay._case_planning():
                        replay.plan_case(SOURCE, models)
                        replay.plan_case(SOURCE, models)
                        if fail:
                            raise RuntimeError("original case failure")
                except RuntimeError as error:
                    self.assertEqual(str(error), "original case failure")
                self.assertIsNone(replay._CASE_PLANNING.get())
            self.assertEqual(scan.call_count, 2)
            replay.plan_case(SOURCE, models)
            replay.plan_case(SOURCE, models)
            self.assertEqual(scan.call_count, 4)

    def test_nested_case_has_its_own_scan_and_restores_only_the_outer_scope(self):
        models = {"HiaMiniBase": MODEL}
        with patch.object(replay, "_scan_case_facts", wraps=replay._scan_case_facts) as scan:
            with replay._case_planning():
                replay.plan_case(SOURCE, models)
                with replay._case_planning():
                    replay.plan_case(SOURCE, models)
                    self.assertEqual(scan.call_count, 2)
                replay.plan_case(SOURCE, models)
                self.assertEqual(scan.call_count, 2)
            replay.plan_case(SOURCE, models)
            self.assertEqual(scan.call_count, 3)

    def test_warmed_facts_cannot_skip_original_boundary_or_source_refusals(self):
        models = {"HiaMiniBase": MODEL}
        with replay._case_planning():
            replay.plan_case(SOURCE, models)
            invalid = ([0, SOURCE.index(b"  rfl"), len(SOURCE)],
                       [0, len(SOURCE) - 1], [0, len(SOURCE), len(SOURCE)])
            for cuts in invalid:
                with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                    replay.plan_case(SOURCE, models, boundaries=cuts)
            for raw in (SOURCE + b"\r\n", SOURCE + b"#print axioms HiaMiniTrace.value\n",
                        SOURCE.replace(b"end HiaMiniTrace\n", b"")):
                with self.subTest(raw=raw[-60:]), self.assertRaises(ValueError):
                    replay.plan_case(raw, models)

    def test_case_origin_precedes_fact_creation_and_cannot_be_reset(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "case.lean"
            source.write_bytes(ResourceDagOrganization().source())
            engine = SharedOrganizationDeadline().engine(root)
            clock = iter([1.0] + [100.0] * 1000)
            with patch.object(replay.time, "monotonic", side_effect=lambda: next(clock)), \
                    patch.object(replay.subprocess, "Popen") as spawn:
                result = engine.check_resource_case(source, control_namespace="HiaMiniControl")
            spawn.assert_not_called()
            self.assertEqual(result["shared_deadline_monotonic"], 61.0)
            self.assertEqual(result["status"], "FAILED")
            self.assertTrue(result["timed_out"])
            self.assertIsNone(replay._CASE_PLANNING.get())


class ClosedStreamExitObservation(unittest.TestCase):
    def observe(self, exit_code, dynamic):
        clock = [100.0]
        exit_at = 100.008
        original_selector = replay.selectors.DefaultSelector
        polls, completed, waits = [], [], []

        class SelectorClock:
            def __init__(self):
                self.selector = original_selector()

            def register(self, *args):
                return self.selector.register(*args)

            def unregister(self, *args):
                return self.selector.unregister(*args)

            def get_map(self):
                return self.selector.get_map()

            def close(self):
                return self.selector.close()

            def select(self, timeout):
                polls.append(timeout)
                events = self.selector.select(0)
                clock[0] += 0.001 if events else timeout
                return events

        class HeldChild:
            pid = 987654321
            returncode = None

            def __init__(self):
                for name in ("stdout", "stderr"):
                    reader, writer = os.pipe()
                    os.close(writer)
                    setattr(self, name, os.fdopen(reader, "rb", buffering=0))

            def wait(self, timeout):
                if clock[0] < exit_at:
                    raise AssertionError("leader was reaped before its real exit observation")
                waits.append(clock[0])
                self.returncode = exit_code
                return exit_code

        child = HeldChild()
        options = ({"refill": lambda: None, "completed": lambda index, row: completed.append((index, clock[0], row))}
                   if dynamic else {})
        try:
            with patch.object(replay.time, "monotonic", side_effect=lambda: clock[0]), \
                    patch.object(replay.selectors, "DefaultSelector", SelectorClock), \
                    patch.object(replay.subprocess, "Popen", return_value=child), \
                    patch.object(replay, "_exited_without_reap",
                                 side_effect=lambda process: exit_code if clock[0] >= exit_at else None), \
                    patch.object(replay.os, "killpg") as kill:
                rows = replay.run_batch([["original-checked-child"]], Path("."), {}, 100.30, 0, **options)
            if exit_code == 0:
                kill.assert_not_called()
            self.assertTrue(child.stdout.closed and child.stderr.closed)
            self.assertEqual(len(rows), 1)
            self.assertTrue(waits)
            self.assertTrue(all(moment >= exit_at for moment in waits))
            self.assertEqual(rows[0]["captured_output_bytes"], 0)
            self.assertFalse(rows[0]["timed_out"])
            self.assertTrue(rows[0]["child_reaped"])
            self.assertLess(rows[0]["streams_eof_observed_monotonic"], exit_at)
            self.assertGreaterEqual(rows[0]["exit_observed_monotonic"], exit_at)
            self.assertTrue(all(0 <= timeout <= 0.05 for timeout in polls))
            return rows[0], completed
        finally:
            child.stdout.close()
            child.stderr.close()

    def test_closed_streams_keep_original_leader_until_zero_exit_then_release(self):
        for dynamic in (False, True):
            with self.subTest(dynamic=dynamic):
                row, completed = self.observe(0, dynamic)
                self.assertEqual(row["returncode"], 0)
                self.assertEqual(len(completed), int(dynamic))
                if dynamic:
                    self.assertGreaterEqual(completed[0][1], 100.008)

    def test_closed_streams_do_not_hide_nonzero_exit_or_release_dependency(self):
        for dynamic in (False, True):
            with self.subTest(dynamic=dynamic):
                row, completed = self.observe(17, dynamic)
                self.assertEqual(row["raw_returncode"], 17)
                self.assertEqual(row["returncode"], 17)
                self.assertEqual(row["batch_stop_reason"], "kernel_exit")
                self.assertEqual(completed, [])



class JoinedSupportInventory(unittest.TestCase):
    def context(self, root):
        context = object.__new__(replay.ColdModules)
        context.executable = root / "lean"
        context.executable.write_bytes(b"exact kernel\n")
        context.kernel_sha256 = replay.digest(context.executable.read_bytes())
        context.sysroot = context.directory = root
        context.support = {}
        for index in range(6):
            raw = bytes([index + 1]) * (96 * 1024)
            name = "support_" + str(index) + ".olean"
            (root / name).write_bytes(raw)
            context.support[name] = replay.digest(raw)
        model = root / "model.lean"
        model.write_bytes(MODEL)
        context.models = (replay.Model("HiaMiniBase", model, replay.digest(MODEL)),)
        context.model_sources = {"HiaMiniBase": MODEL}
        compiled = root / "model.olean"
        compiled.write_bytes(b"complete checked module\n")
        context.compiled = {compiled.name: replay.digest(compiled.read_bytes())}
        return context

    def test_every_support_byte_is_rehashed_with_at_most_two_active_reads(self):
        import threading
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = self.context(root)
            original = replay._file_digest
            lock, barrier = threading.Lock(), threading.Barrier(2)
            calls, active, peak = [], [0], [0]
            support = set(context.support)

            def observed(path):
                name = Path(path).name
                if name not in support:
                    return original(path)
                with lock:
                    calls.append(name)
                    active[0] += 1
                    peak[0] = max(peak[0], active[0])
                try:
                    if name in ("support_0.olean", "support_1.olean"):
                        barrier.wait(timeout=5)
                    return original(path)
                finally:
                    with lock:
                        active[0] -= 1

            with patch.object(replay, "_file_digest", side_effect=observed):
                context._unchanged()
                context._unchanged()
                target = root / "support_3.olean"
                before = target.stat()
                with target.open("r+b") as stream:
                    stream.write(b"changed")
                os.utime(target, ns=(before.st_atime_ns, before.st_mtime_ns))
                self.assertEqual(target.stat().st_size, before.st_size)
                self.assertEqual(target.stat().st_mtime_ns, before.st_mtime_ns)
                with self.assertRaisesRegex(ValueError, "pinned Lean support changed: support_3.olean"):
                    context._unchanged()
            self.assertEqual(active[0], 0)
            self.assertEqual(peak[0], 2)
            for name in support:
                self.assertEqual(calls.count(name), 3)

    def test_failure_waits_for_all_reads_and_preserves_first_manifest_error(self):
        import threading
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = self.context(root)
            context.support["support_0.olean"] = "0" * 64
            original = replay._file_digest
            held, release, first_done, done = (threading.Event() for _ in range(4))
            lock = threading.Lock()
            visited, errors = [], []

            def observed(path):
                name = Path(path).name
                if name not in context.support:
                    return original(path)
                with lock:
                    visited.append(name)
                if name == "support_0.olean":
                    value = original(path)
                    first_done.set()
                    return value
                if name == "support_1.olean":
                    held.set()
                    if not release.wait(5):
                        raise RuntimeError("test release did not arrive")
                    raise OSError("later support read failed")
                return original(path)

            def run():
                try:
                    context._unchanged()
                except BaseException as error:
                    errors.append(error)
                finally:
                    done.set()

            with patch.object(replay, "_file_digest", side_effect=observed):
                thread = threading.Thread(target=run)
                thread.start()
                try:
                    self.assertTrue(held.wait(5))
                    self.assertTrue(first_done.wait(5))
                    self.assertFalse(done.wait(0.05))
                finally:
                    release.set()
                    thread.join(5)
                self.assertFalse(thread.is_alive())
            self.assertEqual(set(visited), set(context.support))
            self.assertEqual(len(visited), len(context.support))
            self.assertEqual(len(errors), 1)
            self.assertIsInstance(errors[0], ValueError)
            self.assertEqual(str(errors[0]), "pinned Lean support changed: support_0.olean")

    def test_first_read_error_is_not_hidden_by_later_digest_mismatch(self):
        import threading
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = self.context(root)
            (root / "support_0.olean").unlink()
            context.support["support_1.olean"] = "0" * 64
            original, visited, lock = replay._file_digest, [], threading.Lock()

            def observed(path):
                name = Path(path).name
                if name in context.support:
                    with lock:
                        visited.append(name)
                return original(path)

            with patch.object(replay, "_file_digest", side_effect=observed):
                with self.assertRaises(FileNotFoundError):
                    context._unchanged()
            self.assertEqual(set(visited), set(context.support))
            self.assertEqual(len(visited), len(context.support))

    def test_unsafe_support_name_is_rejected_before_any_outside_file_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = self.context(root)
            for name in ("../outside.olean", str(root / "absolute.olean")):
                with self.subTest(name=name):
                    context.support = {name: "0" * 64}
                    with patch.object(replay, "_file_digest", wraps=replay._file_digest) as read:
                        with self.assertRaisesRegex(ValueError, "unsafe support manifest path"):
                            context._unchanged()
                    self.assertEqual(read.call_args_list, [unittest.mock.call(context.executable)])



class JoinedSupportManifestErrors(unittest.TestCase):
    def test_manifest_path_error_cannot_overtake_earlier_file_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = JoinedSupportInventory().context(root)
            entries = (("support_0.olean", "0" * 64), ("../outside.olean", "0" * 64))
            for ordered, message in ((entries, "pinned Lean support changed: support_0.olean"),
                                     (entries[::-1], "unsafe support manifest path")):
                with self.subTest(first=ordered[0][0]):
                    context.support = dict(ordered)
                    with patch.object(replay, "_file_digest", wraps=replay._file_digest) as read:
                        with self.assertRaisesRegex(ValueError, message):
                            context._unchanged()
                    self.assertEqual({call.args[0] for call in read.call_args_list},
                                     {context.executable, root / "support_0.olean"})



class BoundedDeclarationCoalescing(unittest.TestCase):
    def test_many_small_alternating_helpers_keep_all_declarations_under_original_cap(self):
        declarations = b"".join(
            ("def helper_" + str(index) + " : Nat := " + str(index) + "\n"
             + "def sample_0_item_" + str(index) + " : Nat := helper_" + str(index) + "\n").encode()
            + b"/-" + b"x" * 6144 + b"-/\n" for index in range(100))
        raw = (MODEL + b"namespace HiaManyHelpers\n" + declarations
               + b"theorem joined : sample_0_item_99 = 99 := rfl\nend HiaManyHelpers\n"
               b"#print axioms HiaMiniBase.step_zero\n#print axioms HiaManyHelpers.joined\n")
        cuts, graph = replay.refine_declaration_dag(
            raw, {"HiaMiniBase": MODEL}, [0, len(raw)], [[]])
        self.assertGreater(len(cuts), 2)
        self.assertLessEqual(len(cuts) - 1, 64)
        planned = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        original = replay.plan_case(raw, {"HiaMiniBase": MODEL})
        self.assertEqual(planned["models"], original["models"])
        self.assertEqual(planned["queries"], original["queries"])
        self.assertEqual(planned["source_sha256"], original["source_sha256"])
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])), raw)
        for index in range(100):
            for prefix in ("def helper_", "def sample_0_item_"):
                marker = (prefix + str(index) + " ").encode()
                self.assertEqual(sum(marker in unit["body"] for unit in planned["units"]), 1)
        ancestors = []
        for row in graph:
            complete = set(row)
            for parent in row:
                complete.update(ancestors[parent])
            ancestors.append(complete)
        self.assertEqual(ancestors[-1], set(range(len(graph) - 1)))

    def test_many_distinct_namespace_scopes_keep_original_limit_and_fallback(self):
        raw = (MODEL + b"".join(
            ("namespace HiaScope" + str(index) + "\n"
             + "def sample_0_value : Nat := " + str(index) + "\n"
             + "end HiaScope" + str(index) + "\n").encode() for index in range(70))
            + b"#print axioms HiaMiniBase.step_zero\n")
        self.assertIsNone(replay._sample_declaration_boundaries(raw, {"HiaMiniBase": MODEL}))



class CompleteMemoryWitnessBoundaries(unittest.TestCase):
    def source(self):
        opening = (b"namespace HiaActualMemoryEvents\n"
                   b"theorem sample_0_action_length_0 : 0 = 0 := rfl\n"
                   b"theorem sample_1_action_length_0 : 0 = 0 := rfl\n")
        occurrences = b"".join(
            ("theorem sample_1_events_at_" + str(index) + " : 0 = 0 := rfl\n"
             + "def sample_1_memory_" + str(index) + " : Nat := " + str(index) + "\n").encode()
            + b"/-" + b"x" * 40000 + b"-/\n"
            + ("theorem sample_1_memory_" + str(index) + "_anchored : sample_1_memory_"
               + str(index) + " = " + str(index) + " := rfl\n").encode()
            for index in range(4))
        return (MODEL + opening + occurrences
                + b"def sample_1_memory_prefix_0 : Nat := 0\nend HiaActualMemoryEvents\n"
                b"#print axioms HiaMiniBase.step_zero\n"
                b"#print axioms HiaActualMemoryEvents.sample_1_memory_3_anchored\n")

    def test_witness_regions_keep_all_bytes_queries_and_original_explicit_markers(self):
        raw = self.source()
        middle = raw.index(b"theorem sample_1_memory_2_anchored :")
        original = [0, middle, len(raw)]
        retained = raw.index(b"theorem sample_1_events_at_3 :")
        cuts = replay._memory_witness_boundaries(
            raw, {"HiaMiniBase": MODEL}, original, [0, retained, len(raw)])
        self.assertNotIn(middle, cuts)
        for marker in (b"theorem sample_1_action_length_0 :",
                       b"theorem sample_1_events_at_0 :", b"theorem sample_1_events_at_1 :",
                       b"theorem sample_1_events_at_3 :", b"def sample_1_memory_prefix_0 :"):
            self.assertIn(raw.index(marker), cuts)
        before = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=original)
        after = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        for key in ("models", "queries", "source_sha256"):
            self.assertEqual(after[key], before[key])
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(cuts,cuts[1:])), raw)
        for index in range(4):
            tokens = [("theorem sample_1_events_at_" + str(index) + " :").encode(),
                      ("theorem sample_1_memory_" + str(index) + "_anchored :").encode()]
            self.assertEqual(sum(all(token in unit["body"] for token in tokens)
                                 for unit in after["units"]), 1)

    def test_unrecognized_or_reopened_family_keeps_the_original_complete_partition(self):
        raw = self.source()
        changed = raw.replace(b"sample_1_", b"sample_3_")
        reopened = raw.replace(b"end HiaActualMemoryEvents\n",
            b"end HiaActualMemoryEvents\nnamespace HiaActualMemoryEvents\nend HiaActualMemoryEvents\n")
        for source in (changed, reopened):
            with self.subTest(source_bytes=len(source)):
                cuts = [0, len(source)]
                self.assertEqual(replay._memory_witness_boundaries(
                    source, {"HiaMiniBase": MODEL}, cuts, cuts), cuts)

    def test_original_sixty_four_unit_limit_still_forces_complete_fallback(self):
        original = self.source()
        prefix = b"".join(("def outside_" + str(index) + " : Nat := 0\n").encode()
                          for index in range(63))
        raw = MODEL + prefix + original[len(MODEL):]
        cuts = [0] + [raw.index(("def outside_" + str(index) + " :").encode())
                      for index in range(63)] + [len(raw)]
        self.assertEqual(len(cuts), 65)
        self.assertEqual(replay._memory_witness_boundaries(
            raw, {"HiaMiniBase": MODEL}, cuts, cuts), cuts)

    def test_family_organization_cannot_skip_original_query_and_boundary_refusals(self):
        raw = self.source()
        duplicate = raw + b"#print axioms HiaMiniBase.step_zero\n"
        with self.assertRaises(ValueError):
            replay._memory_witness_boundaries(
                duplicate, {"HiaMiniBase": MODEL}, [0, len(duplicate)], [0, len(duplicate)])
        with self.assertRaises(ValueError):
            replay._memory_witness_boundaries(
                raw, {"HiaMiniBase": MODEL}, [0, len(MODEL) + 1, len(raw)], [0, len(raw)])



class InitialDefinitionTableBoundaries(unittest.TestCase):
    def source(self):
        tables = b"".join(
            ("def table_" + str(index) + " : Nat := " + str(index) + "\n").encode()
            for index in range(180))
        proofs = b"".join(
            ("theorem proof_" + str(index) + " : table_" + str(index % 180)
             + " = " + str(index % 180) + " := rfl\n").encode()
            for index in range(800))
        raw = (MODEL + b"namespace HiaTables\n" + tables + proofs + b"end HiaTables\n"
               b"namespace HiaConsumer\n"
               b"def sample_0_value : Nat := HiaTables.table_0\n"
               b"theorem observed : sample_0_value = 0 := rfl\nend HiaConsumer\n"
               b"namespace HiaFinal\n"
               b"theorem finished : HiaConsumer.sample_0_value = 0 := HiaConsumer.observed\n"
               b"end HiaFinal\n"
               b"#print axioms HiaMiniBase.step_zero\n"
               b"#print axioms HiaTables.proof_799\n"
               b"#print axioms HiaConsumer.observed\n"
               b"#print axioms HiaFinal.finished\n")
        cuts = [0, raw.index(b"namespace HiaConsumer\n"),
                raw.index(b"namespace HiaFinal\n"), len(raw)]
        return raw, cuts, [[], [0], [0, 1]]

    def test_initial_tables_and_proofs_both_remain_in_exact_complete_source(self):
        raw, cuts, _ = self.source()
        observed = replay._initial_definition_boundaries(raw, {"HiaMiniBase": MODEL}, cuts)
        self.assertEqual(observed, sorted(cuts + [raw.index(b"theorem proof_0 :")]))
        before = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=cuts)
        after = replay.plan_case(raw, {"HiaMiniBase": MODEL}, boundaries=observed)
        for key in ("models", "queries", "source_sha256"):
            self.assertEqual(after[key], before[key])
        self.assertEqual(b"".join(raw[a:b] for a,b in zip(observed, observed[1:])), raw)
        for marker in (b"def table_179 :", b"theorem proof_799 :"):
            self.assertEqual(sum(marker in unit["body"] for unit in after["units"]), 1)

    def test_table_consumer_can_run_without_unrelated_proof_but_final_imports_both(self):
        raw, cuts, graph = self.source()
        observed, dependencies = replay.refine_declaration_dag(
            raw, {"HiaMiniBase": MODEL}, cuts, graph)
        self.assertEqual(observed, sorted(cuts + [raw.index(b"theorem proof_0 :")]))
        self.assertEqual(dependencies[1], [0])
        self.assertEqual(dependencies[2], [0])
        self.assertNotIn(1, dependencies[2])
        ancestors = []
        for row in dependencies:
            complete = set(row)
            for parent in row:
                complete.update(ancestors[parent])
            ancestors.append(complete)
        self.assertEqual(ancestors[-1], set(range(len(dependencies) - 1)))

    def test_namespace_and_directive_changes_cannot_join_a_definition_run(self):
        raw, _, _ = self.source()
        for inserted in (b"open HiaMiniBase\n",
                         b"end HiaTables\nnamespace HiaTables\n"):
            with self.subTest(inserted=inserted):
                changed = raw.replace(b"theorem proof_0 :", inserted + b"theorem proof_0 :", 1)
                cuts = [0, changed.index(b"namespace HiaConsumer\n"),
                        changed.index(b"namespace HiaFinal\n"), len(changed)]
                self.assertEqual(replay._initial_definition_boundaries(
                    changed, {"HiaMiniBase": MODEL}, cuts), cuts)

    def test_small_prelude_and_original_sixty_four_units_keep_original_partition(self):
        raw, _, _ = self.source()
        short = raw.replace(b"table_", b"value_")
        short = short[:short.index(b"theorem proof_0 :")] + (
            b"theorem proof_799 : value_0 = 0 := rfl\n" +
            short[short.index(b"end HiaTables\n"):])
        short_cuts = [0, short.index(b"namespace HiaConsumer\n"),
                      short.index(b"namespace HiaFinal\n"), len(short)]
        self.assertEqual(replay._initial_definition_boundaries(
            short, {"HiaMiniBase": MODEL}, short_cuts), short_cuts)
        bounded = [0] + [raw.index(("theorem proof_" + str(index) + " :").encode())
                           for index in range(600, 663)] + [len(raw)]
        self.assertEqual(len(bounded), 65)
        self.assertEqual(replay._initial_definition_boundaries(
            raw, {"HiaMiniBase": MODEL}, bounded), bounded)

    def test_initial_table_split_retains_original_duplicate_query_and_mid_declaration_rejections(self):
        raw, cuts, _ = self.source()
        duplicate = raw + b"#print axioms HiaMiniBase.step_zero\n"
        with self.assertRaises(ValueError):
            replay._initial_definition_boundaries(
                duplicate, {"HiaMiniBase": MODEL}, [0, len(duplicate)])
        with self.assertRaises(ValueError):
            replay._initial_definition_boundaries(
                raw, {"HiaMiniBase": MODEL}, [0, raw.index(b"theorem proof_0 :") + 1, len(raw)])



class CompletedFinalDagRefusal(unittest.TestCase):
    """Mock orchestration controls; real kernel qualification remains separate."""

    def scenario(self, directory, *, failed=2, change=None, final_refusal=True,
                 dependencies=None, planner_hook=None, fake_batch=True):
        import re
        root = Path(directory)
        base, source = SharedCaseBudget().make_context(directory)
        engine = replay.DagColdModules.__new__(replay.DagColdModules)
        engine.__dict__.update(base.__dict__)
        obligation = "example : (0 : Nat) = 1 := by decide"
        raw = SOURCE + ("\nnamespace HiaMiniRefusal\n" + obligation +
                        "\nend HiaMiniRefusal\n").encode()
        source.write_bytes(raw)
        boundaries = [0, SOURCE.index(b"theorem final"), len(SOURCE) + 1, len(raw)]
        graph = [[], [0], [1]] if dependencies is None else dependencies
        trace, returned, issued, completed = [], [], [], []

        def plan(observed, models):
            trace.append("plan")
            self.assertEqual(observed, raw)
            self.assertEqual(models, {"HiaMiniBase": MODEL})
            if planner_hook is not None:
                planner_hook(engine, source)
            return boundaries, graph

        def unchanged():
            trace.append("unchanged")

        engine._unchanged = unchanged

        def batch(commands, cwd, environment, deadline, allowance, *, refill, completed):
            self.assertEqual(allowance, replay.MAX_OUTPUT)
            queue = list(commands)
            output = []
            while queue:
                command = queue.pop(0)
                index = int(Path(command[-1]).stem.removeprefix("HiaReplayUnit"))
                issued.append(index)
                payload = Path(command[-1]).read_text()
                code = 1 if index == failed else 0
                text = ""
                if code:
                    line = (payload.splitlines().index(obligation) + 1
                            if obligation in payload else
                            next(i for i, row in enumerate(payload.splitlines(), 1)
                                 if row.startswith("theorem ")))
                    text = str(command[-1]) + ":" + str(line) + ":1: error: type mismatch\n"
                text += "".join("'" + name + "' does not depend on any axioms\n"
                    for name in re.findall(r"^#print axioms (\S+)$", payload, re.M))
                row = {"command": command, "returncode": code, "raw_returncode": code,
                    "timed_out": False, "output_limit_exceeded": False,
                    "output_decode_error": False, "child_reaped": True,
                    "stdout": text, "stderr": "", "captured_output_bytes": len(text.encode()),
                    "elapsed_seconds": 0.01, "output_capture_complete": True,
                    "batch_stop_reason": "kernel_exit" if code else None,
                    "sibling_failure_retirement": False}
                if index == failed and change is not None:
                    change(row)
                output.append(row)
                returned.append(row)
                if row["returncode"] != 0:
                    break
                Path(command[2]).write_bytes(("compiled-" + str(index)).encode())
                completed(len(output) - 1, row)
                next_command = refill()
                if next_command is not None:
                    queue.append(next_command)
            return output

        def invoke():
            if fake_batch:
                with patch.object(replay, "run_batch", side_effect=batch):
                    return engine.check_dag_case(source, declaration_plan=plan,
                                                 final_refusal=final_refusal)
            return engine.check_dag_case(source, declaration_plan=plan,
                                         final_refusal=final_refusal)

        return {"invoke": invoke, "engine": engine, "source": source, "raw": raw,
                "trace": trace, "issued": issued, "returned": returned,
                "boundaries": boundaries, "graph": graph}

    def test_completed_final_refusal_preserves_full_audit_and_original_error_line(self):
        with tempfile.TemporaryDirectory() as directory:
            state = self.scenario(directory)
            result = state["invoke"]()
            self.assertEqual(state["issued"], [0, 1, 2])
            self.assertEqual(state["trace"], ["unchanged", "plan", "unchanged"])
            self.assertEqual(result["status"], "FAILED")
            self.assertEqual(result["failure_kind"], "kernel_exit")
            self.assertEqual(result["returncode"], 1)
            self.assertFalse(result["timed_out"])
            errors, locations = replay.original_module_refusal_lines(result, state["raw"])
            expected = state["raw"].decode().splitlines().index("example : (0 : Nat) = 1 := by decide") + 1
            self.assertEqual(errors, [expected])
            self.assertEqual(locations[0]["unit"], "HiaReplayUnit2")
            self.assertEqual(locations[0]["restored_header_lines"], 2)
            self.assertEqual(result["dependency_inventory"], [[], [0], [1]])
            self.assertTrue(result["all_original_bytes_accounted_for"])
            self.assertEqual(b"".join(state["raw"][u["start"]:u["stop"]]
                                      for u in result["units"]), state["raw"])
            saved = json.loads((Path(directory) / "case_0/process.json").read_text())
            self.assertEqual(saved["failure_kind"], "kernel_exit")
            self.assertEqual(saved["returncode"], 1)

    def test_failed_positive_prefix_never_releases_or_accepts_final_refusal(self):
        for failed in (0, 1):
            with self.subTest(failed=failed), tempfile.TemporaryDirectory() as directory:
                state = self.scenario(directory, failed=failed)
                result = state["invoke"]()
                self.assertEqual(state["issued"], list(range(failed + 1)))
                self.assertEqual(result["failure_kind"], "declaration_batch_failed")
                with self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                    replay.original_module_refusal_lines(result, state["raw"])

    def test_final_timeout_output_retirement_and_exit_faults_remain_failures(self):
        faults = [
            {"timed_out": True}, {"output_limit_exceeded": True},
            {"output_decode_error": True}, {"child_reaped": False},
            {"output_capture_complete": False}, {"sibling_failure_retirement": True},
            {"raw_returncode": 2}, {"batch_stop_reason": "owner_exception"},
            {"returncode": None}, {"returncode": -9, "raw_returncode": -9},
            {"returncode": True, "raw_returncode": True},
        ]
        for fault in faults:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                state = self.scenario(directory, change=lambda row: row.update(fault))
                result = state["invoke"]()
                self.assertEqual(result["failure_kind"], "declaration_batch_failed")
                with self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                    replay.original_module_refusal_lines(result, state["raw"])

    def test_default_dag_and_successful_kernel_cannot_authorize_a_refusal(self):
        for options in ({"final_refusal": False}, {"failed": None}):
            with self.subTest(options=options), tempfile.TemporaryDirectory() as directory:
                state = self.scenario(directory, **options)
                result = state["invoke"]()
                with self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                    replay.original_module_refusal_lines(result, state["raw"])

    def test_refusal_requires_single_complete_prefix_import_and_strict_selection(self):
        for options in ({"dependencies": [[], [0], [0, 1]]}, {"final_refusal": 1}):
            with self.subTest(options=options), tempfile.TemporaryDirectory() as directory:
                state = self.scenario(directory, **options)
                with self.assertRaisesRegex(ValueError, "final refusal"):
                    state["invoke"]()
                self.assertEqual(state["issued"], [])

    def test_missing_original_model_is_refused_before_new_planning(self):
        with tempfile.TemporaryDirectory() as directory:
            state = self.scenario(directory)
            state["source"].write_bytes(state["raw"].replace(replay.inline_model(MODEL), b""))
            planner = Mock(side_effect=AssertionError("planner ran before original model admission"))
            with self.assertRaisesRegex(ValueError, "complete original model inventory differs"):
                state["engine"].check_dag_case(state["source"], declaration_plan=planner,
                                               final_refusal=True)
            planner.assert_not_called()
            self.assertEqual(state["issued"], [])

    def test_original_cold_and_identity_rejections_precede_planning(self):
        for failure in ("cold", "identity"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                state = self.scenario(directory)
                if failure == "cold":
                    state["engine"].report["status"] = "FAILED"
                    message = "fresh cold build"
                else:
                    def reject():
                        raise ValueError("original identity rejected")
                    state["engine"]._unchanged = reject
                    message = "original identity rejected"
                with self.assertRaisesRegex(ValueError, message):
                    state["invoke"]()
                self.assertNotIn("plan", state["trace"])
                self.assertEqual(state["issued"], [])

    def test_planning_uses_original_absolute_deadline_and_cannot_spawn_after_expiry(self):
        clock = [10.0]
        with tempfile.TemporaryDirectory() as directory:
            state = self.scenario(directory, fake_batch=False,
                planner_hook=lambda *_: clock.__setitem__(0, 70.01))
            state["engine"].overall_deadline = 900.0
            with patch.object(replay.time, "monotonic", side_effect=lambda: clock[0]), \
                 patch.object(replay.subprocess, "Popen") as spawn:
                result = state["invoke"]()
            spawn.assert_not_called()
            self.assertTrue(result["timed_out"])
            self.assertEqual(result["failure_kind"], "case_deadline")
            self.assertEqual(result["shared_deadline_monotonic"], 70.0)
            with self.assertRaisesRegex(ValueError, "bounded kernel refusal"):
                replay.original_module_refusal_lines(result, state["raw"])

    def test_final_source_mapping_and_every_original_query_still_required(self):
        import re
        for kind in ("header", "query", "source"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                def mutate(row):
                    if kind == "header":
                        row["stdout"] = re.sub(r"\.lean:\d+:1:", ".lean:1:1:", row["stdout"], count=1)
                    elif kind == "query":
                        row["stdout"] = row["stdout"].rsplit("\n", 2)[0] + "\n"
                    row["captured_output_bytes"] = len(row["stdout"].encode())
                state = self.scenario(directory, change=mutate)
                result = state["invoke"]()
                raw = state["raw"] + b"\n" if kind == "source" else state["raw"]
                with self.assertRaises(ValueError):
                    replay.original_module_refusal_lines(result, raw)

if __name__ == "__main__":
    unittest.main()
