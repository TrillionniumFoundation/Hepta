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
        self.assertEqual(result["captured_output_bytes"], 64)
        self.assertFalse(result["output_limit_exceeded"])
        empty = self.call("pass", budget=0)
        self.assertEqual(empty["returncode"], 0)

    def test_non_utf8_cannot_return_a_success(self):
        result = self.call("import os; os.write(2,b'\\xff')")
        self.assertTrue(result["output_decode_error"])
        self.assertIsNone(result["returncode"])

    def test_owned_timeout_is_reaped_within_original_deadline(self):
        result = self.call("import time; time.sleep(10)", seconds=1)
        self.assertTrue(result["timed_out"])
        self.assertTrue(result["child_reaped"])
        self.assertLess(result["elapsed_seconds"], 1.5)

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


class OriginalKernelDeadline(unittest.TestCase):
    def test_expired_whole_gate_starts_no_kernel(self):
        with patch.object(original_kernel.time, "monotonic", return_value=21), \
             patch.object(original_kernel.subprocess, "run") as child:
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=20)
        child.assert_not_called()
        self.assertTrue(result["timed_out"])
        self.assertIsNone(result["returncode"])

    def test_remaining_whole_budget_limits_original_invocation(self):
        completed = Mock(returncode=0, stdout="", stderr="")
        with patch.object(original_kernel.time, "monotonic", side_effect=[100, 101]), \
             patch.object(original_kernel.subprocess, "run", return_value=completed) as child:
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=105)
        self.assertEqual(child.call_args.kwargs["timeout"], 5)
        self.assertEqual(result["command"], ["/fixed/bin/lean", "-DElab.async=false", "/case.lean"])
        self.assertEqual(result["returncode"], 0)
        self.assertFalse(result["timed_out"])

    def test_late_zero_exit_never_closes_expired_whole_gate(self):
        completed = Mock(returncode=0, stdout="", stderr="")
        with patch.object(original_kernel.time, "monotonic", side_effect=[100, 106]), \
             patch.object(original_kernel.subprocess, "run", return_value=completed):
            result = original_kernel.run_lean(Path("/fixed/bin/lean"), Path("/case.lean"), deadline=105)
        self.assertTrue(result["timed_out"])
        self.assertIsNone(result["returncode"])


if __name__ == "__main__":
    unittest.main()
