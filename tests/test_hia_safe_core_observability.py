"""Solver-result observability controls; no Z3, compiler or native execution.

The artifact/model builders are mocked. These tests exercise the real validator
control flow and retained result files, not a machine-refinement proof.
"""
from contextlib import ExitStack
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_safe_core as subject


class Fixture:
    def __init__(self, *, last="unsat", expire_after_check=False,
                 expire_before_query=False, reason="timeout (fixture)", seconds_per_check=0.0):
        self.clock = SimpleNamespace(seconds=0.0)
        self.last = last
        self.expire_after_check = expire_after_check
        self.expire_before_query = expire_before_query
        self.reason = reason
        self.seconds_per_check = seconds_per_check
        self.solvers = []
        owner = self

        class Solver:
            def __init__(self, **kwargs):
                self.index = len(owner.solvers)
                self.settings = None
                self.reason_calls = 0
                self.model_calls = 0
                owner.solvers.append(self)

            def set(self, **kwargs):
                self.settings = kwargs

            def add(self, *args):
                self.assertions = args

            def sexpr(self):
                return "; synthetic control-flow fixture\n(assert true)"

            def check(self):
                owner.clock.seconds += owner.seconds_per_check
                if self.index == 4 and owner.expire_after_check:
                    owner.clock.seconds = 1.0
                return "sat" if self.index == 0 else owner.last if self.index == 4 else "unsat"

            def reason_unknown(self):
                self.reason_calls += 1
                return owner.reason

            def model(self):
                self.model_calls += 1
                return SimpleNamespace(eval=lambda value, **kwargs:
                                       SimpleNamespace(as_long=lambda: value))

        self.z = SimpleNamespace(Solver=Solver, BoolVal=lambda value, **kwargs: value,
                                 UGE=lambda a, b: a >= b, ULE=lambda a, b: a <= b,
                                 And=lambda *args: all(args), Or=lambda *args: any(args),
                                 Not=lambda value: not value)

        class Theory:
            def __init__(self, z, timeout_ms, **kwargs):
                self.ctx = None
                self.started = owner.clock.seconds
                self.deadline = self.started + timeout_ms / 1000
                self.words = [17]
                self.loan = None

            def check_time(self):
                subject.require(owner.clock.seconds < self.deadline,
                                "total validation deadline exhausted")

            def arguments(self, fn):
                pass

            def reference(self, *args):
                if owner.expire_before_query:
                    owner.clock.seconds = self.deadline
                return ["reference-terminal"]

            def merge(self, rows, **kwargs):
                return True, False, 0, 0

            def bv(self, value):
                return value

        class Machine:
            def __init__(self, *args, **kwargs):
                self.sp = 32776
                self.code = {0: "ret"}
                self.steps = 1
                self.minimum_stack_offset = 0
                self.faults = []
                self.abi_faults = []

            def run(self):
                return ["machine-terminal"]

        self.theory = Theory
        self.machine = Machine

    def __enter__(self):
        self.stack = ExitStack()
        checked = SimpleNamespace(sha256="a" * 64, input_sha256="b" * 64,
                                  as_dict=lambda: {"schema": "hepta.hia.program.v8"})
        replacements = {
            "verify_program": lambda document: checked,
            "_profile": lambda *args, **kwargs: ({"name": "fixture"}, {}),
            "_checker_source_identity": lambda: {"fixture": "c" * 64},
            "_solver_identity": lambda z: {"name": "fixture-not-Z3"},
            "bind_final_artifact": lambda *args: {"binding": {}},
            "_Theory": self.theory,
            "Executor": self.machine,
            "time": SimpleNamespace(monotonic=lambda: self.clock.seconds),
        }
        for name, value in replacements.items():
            self.stack.enter_context(patch.object(subject, name, value))
        original = subject.importlib.import_module
        self.stack.enter_context(patch.object(subject.importlib, "import_module",
                                  side_effect=lambda name: self.z if name == "z3" else original(name)))
        return self

    def __exit__(self, *exc):
        return self.stack.__exit__(*exc)

    def validate(self, query_directory=None):
        return subject.validate_safe_core_artifact({}, b"fixture-object", b"fixture-final",
                                                   timeout_ms=1000, query_directory=query_directory)


class SafeCoreObservabilityTests(unittest.TestCase):
    def test_recorded_timeout_tracks_the_original_shared_remaining_budget(self):
        with Fixture(seconds_per_check=0.125) as fixture:
            report = fixture.validate()
        expected = [1000, 875, 750, 625, 500]
        self.assertEqual([s.settings["timeout"] for s in fixture.solvers], expected)
        self.assertEqual([row["solver_timeout_ms"] for row in report["obligations"]], expected)
        self.assertEqual(report["elapsed_seconds"], 0.625)
        self.assertTrue(report["ok"])

    def test_unknown_at_total_deadline_keeps_reason_in_exception_and_retained_file(self):
        with tempfile.TemporaryDirectory(prefix="hia-observability-") as directory:
            queries = Path(directory) / "queries"
            with Fixture(last="unknown", expire_after_check=True) as fixture:
                with self.assertRaisesRegex(subject.SafeCoreRejected, "validation deadline expired") as caught:
                    fixture.validate(queries)
            report = caught.exception.validation
            self.assertEqual((report["status"], report["complete"], report["ok"]), ("unknown", False, False))
            self.assertEqual(report["claims"], {})
            self.assertEqual([row["result"] for row in report["obligations"]],
                             ["sat", "unsat", "unsat", "unsat", "unknown"])
            last = report["obligations"][-1]
            self.assertEqual(last["reason_unknown"], "timeout (fixture)")
            self.assertEqual(last["solver_timeout_ms"], 1000)
            self.assertEqual(last["elapsed_seconds"], 1.0)
            self.assertEqual(fixture.solvers[-1].reason_calls, 1)
            saved = json.loads((queries / (last["query_file"] + ".result.json")).read_text())
            self.assertEqual(saved, last)
            self.assertEqual(len(list(queries.glob("*.smt2"))), 5)

    def test_unknown_before_deadline_remains_unknown_and_uses_recorded_reason_once(self):
        with Fixture(last="unknown", reason="incomplete (fixture)") as fixture:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "incomplete \\(fixture\\)") as caught:
                fixture.validate()
        self.assertEqual(caught.exception.validation["status"], "unknown")
        self.assertFalse(caught.exception.validation["complete"])
        self.assertIsNone(caught.exception.counterexample)
        self.assertEqual(fixture.solvers[-1].reason_calls, 1)

    def test_unsat_arriving_at_total_deadline_cannot_become_success(self):
        with Fixture(last="unsat", expire_after_check=True) as fixture:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "validation deadline expired") as caught:
                fixture.validate()
        self.assertEqual(caught.exception.validation["status"], "unknown")
        self.assertFalse(caught.exception.validation["ok"])
        self.assertEqual(caught.exception.validation["obligations"][-1]["result"], "unsat")
        self.assertIsNone(caught.exception.validation["obligations"][-1]["reason_unknown"])
        self.assertTrue(all(s.reason_calls == 0 for s in fixture.solvers))

    def test_original_expected_results_before_deadline_still_pass(self):
        with Fixture() as fixture:
            report = fixture.validate()
        self.assertEqual((report["status"], report["ok"], report["complete"]),
                         ("smt_validated", True, True))
        self.assertEqual(report["claims"], subject.CLAIMS)
        self.assertEqual(len(report["obligations"]), 5)
        self.assertTrue(all(row["reason_unknown"] is None for row in report["obligations"]))
        self.assertTrue(all(row["solver_timeout_ms"] == 1000 for row in report["obligations"]))
        self.assertTrue(all(s.settings == {"timeout": 1000} for s in fixture.solvers))

    def test_sat_violation_still_retains_exact_fixture_counterexample(self):
        with Fixture(last="sat") as fixture:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "caller_bytes: sat") as caught:
                fixture.validate()
        self.assertEqual(caught.exception.validation["status"], "refuted")
        self.assertFalse(caught.exception.validation["complete"])
        self.assertEqual(caught.exception.counterexample,
                         {"abi_words": [17], "initial_rsp": 32776,
                          "obligation": "core_to_final_image_return_abort_and_caller_bytes"})
        self.assertEqual(fixture.solvers[-1].model_calls, 1)
        self.assertEqual(fixture.solvers[-1].reason_calls, 0)

    def test_preexisting_deadline_failure_never_starts_a_query(self):
        with Fixture(expire_before_query=True) as fixture:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "validation deadline expired") as caught:
                fixture.validate()
        self.assertEqual(fixture.solvers, [])
        self.assertEqual(caught.exception.validation["obligations"], [])
        self.assertEqual(caught.exception.validation["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
