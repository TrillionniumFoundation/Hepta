"""Small finite-domain and mock orchestration checks: ZERO Z3/native calls.

Six-bit raw ABI words with three-bit value normalization illustrate high-bit
counterexamples. They do NOT prove the real 64-bit model or compile a program.
Core/ELF/x86 constructors are explicit fixtures; orchestration is real code.
"""
from contextlib import ExitStack
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from hepta import hia_safe_core as subject
from hepta import hia_safe_core_partitions as partitions

DOMAIN = tuple(range(64))
CONTROL_COUNTS = {"finite_satisfiability_checks": 0, "assignment_rows_checked": 0,
                  "scalar_formula_comparisons": 0, "real_z3_calls": 0,
                  "compiler_calls": 0, "native_calls": 0, "model_calls": 0}

class Expr:
    def __init__(self, values):
        self.values = tuple(values)
        assert len(self.values) == len(DOMAIN)
    @staticmethod
    def lift(value):
        return value if isinstance(value, Expr) else Expr([value] * len(DOMAIN))
    def binary(self, other, op):
        return Expr(op(a, b) for a, b in zip(self.values, self.lift(other).values))
    def __eq__(self, other): return self.binary(other, lambda a, b: a == b)
    def __ne__(self, other): return self.binary(other, lambda a, b: a != b)
    def __and__(self, other): return self.binary(other, lambda a, b: a & b)
    def __add__(self, other): return self.binary(other, lambda a, b: a + b)
    def __sub__(self, other): return self.binary(other, lambda a, b: a - b)
    def __bool__(self): raise TypeError("finite symbolic expression used as Python bool")

class FiniteZ:
    @staticmethod
    def BoolVal(value, **kwargs):
        assert type(value) is bool
        return Expr.lift(value)
    @staticmethod
    def And(*values):
        v = [Expr.lift(x).values for x in values]
        return Expr(all(x[i] for x in v) for i in range(len(DOMAIN)))
    @staticmethod
    def Or(*values):
        v = [Expr.lift(x).values for x in values]
        return Expr(any(x[i] for x in v) for i in range(len(DOMAIN)))
    @staticmethod
    def Not(value): return Expr(not v for v in Expr.lift(value).values)
    @staticmethod
    def UGE(a, b): return Expr.lift(a).binary(b, lambda x, y: x >= y)
    @staticmethod
    def ULE(a, b): return Expr.lift(a).binary(b, lambda x, y: x <= y)

def outcome(kind="return", *, predicate=lambda x: True, value=lambda x: x & 7,
            memory=lambda x: 0):
    return {"kind": kind, "path": Expr(predicate(x) for x in DOMAIN),
            "value": Expr(value(x) for x in DOMAIN), "memory": Expr(memory(x) for x in DOMAIN)}

def oracle_merged(rows, index):
    """Independent scalar priority-merge oracle, no partition-builder calls."""
    covered, abort, value, memory = False, False, 0, 0
    for row in rows:
        if row["path"].values[index]:
            covered = True
            abort |= row["kind"] == "abort"
            value, memory = row["value"].values[index], row["memory"].values[index]
    return covered, abort, value, memory

class Fixture:
    def __init__(self, *, reference=None, observed=None, fault=False, abi_fault=False,
                 overrides=None, seconds_per_check=0.0, expire_after=None, expire_in_plan=False):
        self.reference = [outcome()] if reference is None else reference
        self.observed = ([outcome(predicate=lambda x: x % 2 == 0), outcome(predicate=lambda x: x % 2 == 1)]
                         if observed is None else observed)
        self.clock = SimpleNamespace(seconds=0.0)
        self.overrides, self.seconds_per_check = overrides or {}, seconds_per_check
        self.expire_after, self.expire_in_plan = expire_after, expire_in_plan
        self.solvers, self.z = [], FiniteZ()
        owner = self
        class Solver:
            def __init__(self, **kwargs):
                self.index, self.reason_calls, self.model_calls = len(owner.solvers), 0, 0
                self.assertions, self.witness = (), None
                owner.solvers.append(self)
            def set(self, **settings): self.settings = settings
            def add(self, *assertions): self.assertions = assertions
            def sexpr(self): return "; finite fixture, not SMT model input\n(assert true)"
            def check(self):
                CONTROL_COUNTS["finite_satisfiability_checks"] += 1
                CONTROL_COUNTS["assignment_rows_checked"] += len(DOMAIN)
                owner.clock.seconds += owner.seconds_per_check
                if self.index == owner.expire_after: owner.clock.seconds = 2.0
                truth = owner.z.And(*self.assertions).values
                self.witness = next((i for i, v in enumerate(truth) if v), None)
                return owner.overrides.get(self.index, "sat" if self.witness is not None else "unsat")
            def reason_unknown(self):
                self.reason_calls += 1
                return "finite-fixture-unknown"
            def model(self):
                self.model_calls += 1
                assert self.witness is not None
                return SimpleNamespace(eval=lambda value, **kwargs: SimpleNamespace(
                    as_long=lambda: Expr.lift(value).values[self.witness]))
        self.z.Solver = Solver
        class Theory:
            def __init__(self, z, timeout_ms, **kwargs):
                self.z, self.ctx, self.started = z, None, owner.clock.seconds
                self.deadline = self.started + timeout_ms / 1000
                self.words, self.loan = [Expr(DOMAIN)], None
            def check_time(self):
                if owner.expire_in_plan and len(owner.solvers) == 4: owner.clock.seconds = self.deadline
                subject.require(owner.clock.seconds < self.deadline, "total validation deadline exhausted")
            def arguments(self, fn): pass
            def reference(self, *args): return owner.reference
            def merge(self, rows, **kwargs):
                table = [oracle_merged(rows, i) for i in range(len(DOMAIN))]
                return tuple(Expr(row[j] for row in table) for j in range(4))
            def bv(self, value): return Expr.lift(value)
        class Machine:
            def __init__(self, *args, **kwargs):
                self.sp, self.code = Expr.lift(32776), {0: "fixture-not-native"}
                self.steps, self.minimum_stack_offset = 1, 0
                self.faults = [Expr.lift(True)] if fault else []
                self.abi_faults = [Expr.lift(True)] if abi_fault else []
            def run(self): return owner.observed
        self.theory, self.machine = Theory, Machine
    def __enter__(self):
        self.stack = ExitStack()
        checked = SimpleNamespace(sha256="a" * 64, input_sha256="b" * 64,
                                  as_dict=lambda: {"schema": "hepta.hia.program.v8"})
        replacements = {"verify_program": lambda d: checked,
            "_profile": lambda *a, **k: ({"name": "finite-fixture"}, {}),
            "_checker_source_identity": lambda: {"fixture": "c" * 64},
            "_solver_identity": lambda z: {"name": "finite-enumerator-not-Z3"},
            "bind_final_artifact": lambda *a: {"binding": {}},
            "_Theory": self.theory, "Executor": self.machine,
            "time": SimpleNamespace(monotonic=lambda: self.clock.seconds)}
        for name, value in replacements.items(): self.stack.enter_context(patch.object(subject, name, value))
        original = subject.importlib.import_module
        self.stack.enter_context(patch.object(subject.importlib, "import_module",
            side_effect=lambda name: self.z if name == "z3" else original(name)))
        return self
    def __exit__(self, *args): return self.stack.__exit__(*args)
    def validate(self, directory=None, *, strategy=partitions.STRATEGY):
        return subject.validate_safe_core_artifact({}, b"fixture-object", b"fixture-final",
            timeout_ms=2000, query_directory=directory, final_refinement_strategy=strategy)

class PartitionFiniteDomainTests(unittest.TestCase):
    def assert_formula_equivalence(self, reference, observed):
        plan = partitions.build_plan(SimpleNamespace(z=FiniteZ(), ctx=None), reference, observed, check_time=lambda: None)
        self.assertEqual(plan.cell_count, len(reference) * len(observed))
        self.assertEqual(plan.metadata()["cells_pruned"], 0)
        for i in range(len(DOMAIN)):
            CONTROL_COUNTS["scalar_formula_comparisons"] += 1
            r, m = oracle_merged(reference, i), oracle_merged(observed, i)
            violation = r[1] != m[1] or (not r[1] and r[2] != m[2]) or r[3] != m[3]
            self.assertEqual(sum(q.guard.values[i] for q in plan.queries[3:]), 1)
            self.assertTrue(all(not q.violation.values[i] for q in plan.queries[:3]))
            partition_violation = any(q.guard.values[i] and q.violation.values[i] for q in plan.queries[3:])
            self.assertEqual(partition_violation, violation)
    def test_raw_domain_and_independent_machine_partitions(self):
        self.assert_formula_equivalence([outcome()], [outcome(predicate=lambda x: (x & 7) <= 2),
            outcome(predicate=lambda x: 2 < (x & 7) <= 5), outcome(predicate=lambda x: (x & 7) > 5)])
    def test_return_abort_and_all_caller_memory_observations(self):
        r = [outcome(predicate=lambda x: (x & 7) < 6, memory=lambda x: x % 3),
             outcome("abort", predicate=lambda x: (x & 7) >= 6, memory=lambda x: x % 3)]
        for change in ("same", "return", "abort", "memory", "abort_memory"):
            m = [outcome(predicate=lambda x: (x & 7) < 6,
                         value=(lambda x: (x & 7) + 1) if change == "return" else lambda x: x & 7,
                         memory=(lambda x: 4) if change == "memory" else lambda x: x % 3),
                 outcome("return" if change == "abort" else "abort", predicate=lambda x: (x & 7) >= 6,
                         memory=(lambda x: 4) if change == "abort_memory" else lambda x: x % 3)]
            with self.subTest(change=change): self.assert_formula_equivalence(r, m)
    def test_each_model_and_product_preconstruction_bounds(self):
        for r, m in ((33, 1), (1, 33), (17, 16), (0, 1), (1, 0)):
            with self.subTest(r=r, m=m), self.assertRaises(partitions.PartitionUnsupported):
                partitions.build_plan(SimpleNamespace(z=FiniteZ(), ctx=None), [outcome()] * r,
                                      [outcome()] * m, check_time=lambda: None)

class PartitionValidatorControlTests(unittest.TestCase):
    def test_default_retains_original_five_queries(self):
        with Fixture() as f: result = f.validate(strategy=None)
        self.assertEqual(len(f.solvers), 5)
        self.assertEqual(tuple((r["name"], r["expected"]) for r in result["obligations"]), subject.ARTIFACT_OBLIGATIONS)
        self.assertNotIn("final_refinement_strategy", result["subject"])
    def test_partition_pass_original_inventory_and_shared_timeout(self):
        with Fixture(seconds_per_check=0.125) as f: result = f.validate()
        self.assertTrue(result["ok"])
        self.assertEqual(tuple((r["name"], r["expected"]) for r in result["obligations"]), subject.ARTIFACT_OBLIGATIONS)
        self.assertEqual(len(f.solvers), 9)
        self.assertEqual([s.settings["timeout"] for s in f.solvers], [2000 - 125 * i for i in range(9)])
        final = result["obligations"][-1]
        self.assertEqual((final["partition"]["cross_product_cells"], final["complete"]), (2, True))
        self.assertEqual([r["name"] for r in final["subobligations"][:3]],
            ["partition_domain_coverage", "partition_core_paths_disjoint", "partition_machine_paths_disjoint"])
    def test_memory_and_abi_faults_fail_before_partition(self):
        for kwargs, index in (({"fault": True}, 1), ({"abi_fault": True}, 2)):
            with self.subTest(kwargs=kwargs), Fixture(**kwargs) as f:
                with self.assertRaises(subject.SafeCoreRejected) as caught: f.validate()
            self.assertEqual(len(f.solvers), index + 1)
            self.assertEqual(caught.exception.validation["obligations"][-1]["name"], subject.ARTIFACT_OBLIGATIONS[index][0])
            self.assertFalse(caught.exception.validation["ok"])
    def test_missing_core_or_machine_fails_original_coverage(self):
        for kwargs in ({"reference": [outcome(predicate=lambda x: x < 32)]},
                       {"observed": [outcome(predicate=lambda x: x < 32)]}):
            with self.subTest(kwargs=kwargs), Fixture(**kwargs) as f:
                with self.assertRaises(subject.SafeCoreRejected) as caught: f.validate()
            self.assertEqual(len(f.solvers), 4)
            self.assertEqual(caught.exception.counterexample["obligation"], "all_inputs_reach_a_terminal_model_outcome")
    def test_overlaps_in_either_model_are_not_priority_selected(self):
        for kwargs, failed in (({"reference": [outcome(), outcome()]}, "partition_core_paths_disjoint"),
                               ({"observed": [outcome(), outcome()]}, "partition_machine_paths_disjoint")):
            with self.subTest(failed=failed), Fixture(**kwargs) as f:
                with self.assertRaises(subject.SafeCoreRejected) as caught: f.validate()
            self.assertEqual(caught.exception.counterexample["obligation"], failed)
            self.assertFalse(caught.exception.validation["complete"])
    def test_raw_high_bits_not_assumed_zero(self):
        with Fixture(observed=[outcome(value=lambda x: x)]) as f:
            with self.assertRaises(subject.SafeCoreRejected) as caught: f.validate()
        self.assertEqual(caught.exception.counterexample["abi_words"], [8])
        self.assertEqual(caught.exception.counterexample["obligation"], "terminal_pair_00_00")
    def test_machine_abort_and_memory_mismatch_refute_cell(self):
        for machine in [outcome("abort"), outcome(memory=lambda x: 1)]:
            with self.subTest(kind=machine["kind"]), Fixture(observed=[machine]) as f:
                with self.assertRaises(subject.SafeCoreRejected) as caught: f.validate()
            self.assertEqual(caught.exception.counterexample["obligation"], "terminal_pair_00_00")
    def test_unknown_recorded_before_deadline_failure(self):
        with tempfile.TemporaryDirectory(prefix="partition-controls-") as tmp:
            directory = Path(tmp) / "queries"
            with Fixture(overrides={4: "unknown"}, expire_after=4) as f:
                with self.assertRaisesRegex(subject.SafeCoreRejected, "deadline expired") as caught: f.validate(directory)
            result = caught.exception.validation
            last = result["obligations"][-1]["subobligations"][-1]
            self.assertEqual(last["reason_unknown"], "finite-fixture-unknown")
            self.assertEqual(json.loads((directory / (last["query_file"] + ".result.json")).read_text()), last)
            self.assertFalse(result["ok"])
            self.assertEqual(len(f.solvers), 5)
    def test_unknown_coverage_never_runs_cells(self):
        with Fixture(overrides={4: "unknown"}) as f:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "finite-fixture-unknown") as caught: f.validate()
        self.assertEqual(len(f.solvers), 5)
        self.assertEqual(caught.exception.validation["claims"], {})
    def test_late_unsat_cannot_pass(self):
        with Fixture(expire_after=8) as f:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "deadline expired") as caught: f.validate()
        self.assertEqual(caught.exception.validation["obligations"][-1]["subobligations"][-1]["result"], "unsat")
        self.assertFalse(caught.exception.validation["complete"])
    def test_plan_construction_uses_shared_deadline(self):
        with Fixture(expire_in_plan=True) as f:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "deadline expired"): f.validate()
        self.assertEqual(len(f.solvers), 4)
    def test_oversize_cross_product_not_truncated(self):
        disjoint = [outcome(predicate=lambda x, i=i: x == i) for i in range(64)]
        with Fixture(reference=disjoint) as f:
            with self.assertRaisesRegex(subject.SafeCoreRejected, "partition unsupported") as caught: f.validate()
        self.assertEqual(len(f.solvers), 4)
        self.assertIn("entire Core/machine", caught.exception.validation["obligations"][-1]["unsupported_reason"])
    def test_aggregate_cap_rejects_before_extra_query(self):
        with Fixture() as f, patch.dict(subject.TERMINAL_PARTITION_LIMITS, {"aggregate_query_bytes": 128}):
            with self.assertRaisesRegex(subject.SafeCoreRejected, "aggregate SMT query byte budget") as caught: f.validate()
        self.assertFalse(caught.exception.validation["ok"])
        self.assertLess(len(f.solvers), 9)

if __name__ == "__main__": unittest.main()
