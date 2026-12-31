"""Real VM boundary controls, keeping the original evaluator installed."""
from copy import deepcopy
import json
import sys
import unittest
from hepta import hia_program_runtime as runtime
from tools.hia_counted_call_cfg import capture
from tools.hia_capability_trace import canonical
from tools.hia_counted_resource_observation import observe
from tools.hia_counted_resource_witness import validate
from tools.qualify_hia_counted_call_cfg import CASES

class OriginalPhysicalObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes(); cls.source = capture(cls.raw)
        cls.observed = observe(cls.raw, cls.source, [1, 19], max_steps=34)

    def test_same_run_alias_forwarding_and_nonzero_bytes(self):
        result = validate(self.source, self.observed)
        self.assertEqual((result["original_steps"], result["physical_objects"], result["forwarded_returns"]), (34, 5, 1))
        call = self.observed["calls"][0]
        self.assertEqual(call["arguments"][0], call["arguments"][1])
        forwarded = next(r for r in self.observed["effects"] if r["kind"] == "forwarded_return")
        snap = self.observed["snapshots"][forwarded["after"]]
        self.assertEqual(snap["counters"]["loans_started"], sum(o["kind"] == "view" for o in snap["objects"]) - 1)
        self.assertEqual([r["action"]["value"] for r in result["effects"] if r["action"]["kind"] == "read"], [19] * 5)

    def test_mutable_swapped_origins_and_actual_write_bytes(self):
        raw = CASES[1].read_bytes(); source = capture(raw)
        observed = observe(raw, source, [1], max_steps=40); result = validate(source, observed)
        self.assertEqual(result["original_steps"], 40)
        self.assertTrue({43, 71} <= {r["action"]["value"] for r in result["effects"] if r["action"]["kind"] == "write"})
        call = observed["calls"][0]; objects = observed["snapshots"][call["after"]]["objects"]
        self.assertEqual(objects[call["results"][0]["resource"]]["parent"], call["arguments"][1]["resource"])
        self.assertEqual(objects[call["results"][1]["resource"]]["parent"], call["arguments"][0]["resource"])

    def test_omitted_forwarded_constructor_is_refused(self):
        bad = deepcopy(self.observed)
        bad["effects"] = [r for r in bad["effects"] if r["kind"] != "forwarded_return"]
        with self.assertRaisesRegex(ValueError, "unbound snapshots|unaccounted"):
            validate(self.source, bad)

    def test_unattributed_byte_change_is_refused(self):
        bad = deepcopy(self.observed)
        row = next(r for r in bad["effects"] if r["kind"] == "operation" and r["instruction"]["op"] == "buffer.load")
        bad["snapshots"][row["before"]]["objects"][0]["data"][0] = 20
        with self.assertRaisesRegex(ValueError, "unaccounted"):
            validate(self.source, bad)

    def test_counter_is_not_filled_at_constructor_boundary(self):
        bad = deepcopy(self.observed)
        row = next(r for r in bad["effects"] if r["kind"] == "forwarded_return")
        bad["snapshots"][row["after"]]["counters"]["loans_started"] += 1
        with self.assertRaisesRegex(ValueError, "constructor timing"):
            validate(self.source, bad)

    def test_missing_owner_registry_entry_is_refused(self):
        bad = deepcopy(self.observed)
        next(s for s in bad["snapshots"] if s["owner_registry"])["owner_registry"] = []
        with self.assertRaisesRegex(ValueError, "owner registry"):
            validate(self.source, bad)

    def test_distinct_live_owners_cannot_share_unobserved_storage(self):
        raw = CASES[1].read_bytes(); source = capture(raw)
        bad = observe(raw, source, [0], max_steps=25)
        owners = next([o for o in s["objects"] if o["kind"] == "owner" and o["active"]]
                      for s in bad["snapshots"] if sum(o["kind"] == "owner" and o["active"] for o in s["objects"]) == 2)
        owners[1]["storage"] = owners[0]["storage"]
        with self.assertRaisesRegex(ValueError, "alias one physical bytearray"):
            validate(source, bad)

    def test_call_cannot_substitute_a_different_physical_argument(self):
        bad = deepcopy(self.observed); bad["calls"][0]["arguments"][0] = {"resource": 0}
        with self.assertRaisesRegex(ValueError, "simultaneous resource/scalar bindings"):
            validate(self.source, bad)

    def test_branch_boolean_cannot_be_retyped_as_integer(self):
        bad = deepcopy(self.observed)
        changed = False
        for snapshot in bad["snapshots"]:
            values = snapshot["frames"][-1]["scalars"]
            found = next((n for n, v in values.items() if v is True), None)
            if found is not None:
                values[found] = 1; changed = True; break
        self.assertTrue(changed)
        with self.assertRaisesRegex(ValueError, "scalar type"):
            validate(self.source, bad)

    def test_secondary_references_cannot_use_equal_json_booleans(self):
        forwarded = next(i for i, r in enumerate(self.observed["effects"]) if r["kind"] == "forwarded_return")
        owner_snapshot = next(i for i, s in enumerate(self.observed["snapshots"]) if s["owner_registry"])
        resource_snapshot = next(i for i, s in enumerate(self.observed["snapshots"])
                                 if s["frames"][0]["environment"])
        resource_name = next(iter(self.observed["snapshots"][resource_snapshot]["frames"][0]["environment"]))
        paths = [
            ("effects", 0, "frame"), ("effects", 0, "event"),
            ("effects", 0, "operation"), ("effects", 0, "effect_start"),
            ("effects", forwarded, "return_slot"), ("returns", 0, "frame"),
            ("snapshots", 0, "frames", 0, "frame"),
            ("snapshots", owner_snapshot, "owner_registry", 0, "ident"),
            ("snapshots", owner_snapshot, "owner_registry", 0, "resource"),
            ("snapshots", resource_snapshot, "frames", 0, "environment", resource_name),
        ]
        for path in paths:
            with self.subTest(path=path):
                bad = deepcopy(self.observed); container = bad
                for key in path[:-1]:
                    container = container[key]
                original = container[path[-1]]
                self.assertIs(type(original), int)
                self.assertIn(original, (0, 1))
                container[path[-1]] = bool(original)
                self.assertEqual(original, container[path[-1]])
                with self.assertRaisesRegex(ValueError, "exact physical reference"):
                    validate(self.source, bad)

    def test_primitive_effect_index_is_original_creation_order(self):
        bad = deepcopy(self.observed); bad["effects"][0]["effect_start"] = 1
        with self.assertRaisesRegex(ValueError, "actual creation order"):
            validate(self.source, bad)

    def test_operation_result_boolean_cannot_alias_an_observed_integer(self):
        bad = deepcopy(self.observed)
        row = next(r for r in bad["effects"] if r.get("kind") == "operation"
                   and r["instruction"]["op"] == "const" and r["results"] == [{"scalar": 1}])
        self.assertIs(type(row["results"][0]["scalar"]), int)
        row["results"][0]["scalar"] = True
        with self.assertRaisesRegex(ValueError, "scalar type"):
            validate(self.source, bad)

    def _same_failure(self, raw, source, steps, expected):
        failures = []
        for run in (lambda: runtime.execute_program(raw, source["resource_trace"]["function"], [1, 19], max_steps=steps),
                    lambda: observe(raw, source, [1, 19], max_steps=steps)):
            with self.assertRaises(expected) as raised:
                run()
            failures.append(raised.exception)
        self.assertEqual(failures[0].code, failures[1].code)
        self.assertEqual(canonical(failures[0].report), canonical(failures[1].report))
        self.assertIsNone(sys.getprofile())

    def test_original_short_budget_failure_survives_observation(self):
        self._same_failure(self.raw, self.source, 33, runtime.HIAProgramBudgetExceeded)

    def test_original_bounds_trap_survives_observation(self):
        document = json.loads(self.raw)
        root = next(f for f in document["functions"] if f["name"] == self.source["resource_trace"]["function"])
        index = next(op for op in root["blocks"][0]["ops"] if op["out"] and op["out"][0]["name"] == "e_index")
        index["attrs"]["value"] = 2
        raw = canonical(document).encode(); source = capture(raw)
        self._same_failure(raw, source, 34, runtime.HIAProgramTrap)

    def test_changed_constructor_refused_before_execution(self):
        original = runtime._View.__init__
        def changed(self, parent, mutable, active=True):
            self.parent, self.mutable, self.active = parent, False, active
        try:
            runtime._View.__init__ = changed
            with self.assertRaisesRegex(ValueError, "resource constructor changed"):
                observe(self.raw, self.source, [1, 19], max_steps=34)
        finally:
            runtime._View.__init__ = original
        self.assertIsNone(sys.getprofile())


class CountedResourceDagOrganization(unittest.TestCase):
    MODEL = b"""import Lean.Elab.Tactic.Omega
namespace HiaMiniBase
def marker : Nat := 1
end HiaMiniBase
"""

    def source(self):
        return self.MODEL + b"""namespace HiaActualCallCfgBorrowTrace
def common : Nat := HiaMiniBase.marker
end HiaActualCallCfgBorrowTrace
namespace HiaActualCountedLoopControl
def marker : Nat := HiaActualCallCfgBorrowTrace.common
end HiaActualCountedLoopControl
namespace HiaObservedVmCountedControl
def marker : Nat := HiaActualCountedLoopControl.marker
end HiaObservedVmCountedControl
namespace HiaObservedVmComplete
def marker : Nat := HiaObservedVmCountedControl.marker
end HiaObservedVmComplete
namespace HiaActualObservedHeap
def marker : Nat := HiaActualCallCfgBorrowTrace.common
theorem observed_same_run_complete_and_heap : HiaObservedVmComplete.marker = marker := rfl
end HiaActualObservedHeap
namespace HiaActualMemoryEvents
def marker : Nat := HiaActualObservedHeap.marker
end HiaActualMemoryEvents
#print axioms HiaActualObservedHeap.observed_same_run_complete_and_heap
"""

    def setUp(self):
        from tools import qualify_hia_observed_heap
        self.subject = qualify_hia_observed_heap
        self.models = {"HiaMiniBase": self.MODEL}

    def plan(self, raw):
        return self.subject._counted_resource_dag(raw, self.models)

    def test_complete_bytes_models_queries_and_both_shared_dependencies(self):
        raw = self.source()
        boundaries, dependencies = self.plan(raw)
        original = self.subject.modules.plan_case(raw, self.models)
        planned = self.subject.modules.plan_case(raw, self.models, boundaries=boundaries)
        self.assertEqual(b"".join(raw[a:b] for a, b in zip(boundaries, boundaries[1:])), raw)
        self.assertEqual(planned["models"], original["models"])
        self.assertEqual(planned["queries"], original["queries"])
        self.assertEqual(boundaries[1], raw.index(b"namespace HiaActualCountedLoopControl\n"))
        self.assertEqual(dependencies, [[], [0], [0], [1, 2], [3]])
        self.assertEqual(len(planned["units"][0]["after"]), 1)

    def test_shared_trace_heap_reference_is_retained(self):
        raw = self.source()
        boundaries, dependencies = self.plan(raw)
        heap = boundaries.index(raw.index(b"namespace HiaActualObservedHeap\n"))
        planned = self.subject.modules.plan_case(raw, self.models, boundaries=boundaries)
        self.assertIn(b"HiaActualCallCfgBorrowTrace.common", planned["units"][heap]["body"])
        self.assertEqual(dependencies[heap], [0])

    def test_absent_shared_namespace_is_refused(self):
        raw = self.source().replace(b"HiaActualCallCfgBorrowTrace", b"HiaAnotherBorrowTrace")
        with self.assertRaisesRegex(ValueError, "counted declaration marker"):
            self.plan(raw)

    def test_duplicate_shared_namespace_is_refused(self):
        raw = self.source() + b"namespace HiaActualCallCfgBorrowTrace\nend HiaActualCallCfgBorrowTrace\n"
        with self.assertRaisesRegex(ValueError, "counted declaration marker"):
            self.plan(raw)

    def test_shared_prefix_with_another_case_namespace_is_refused(self):
        raw = self.source().replace(b"namespace HiaActualCountedLoopControl\n",
            b"namespace HiaOtherCase\ndef extra : Nat := 1\nend HiaOtherCase\n"
            b"namespace HiaActualCountedLoopControl\n")
        with self.assertRaisesRegex(ValueError, "another case namespace"):
            self.plan(raw)

    def test_all_three_control_references_in_heap_are_refused(self):
        for name in ("HiaActualCountedLoopControl", "HiaObservedVmCountedControl", "HiaObservedVmComplete"):
            with self.subTest(namespace=name):
                raw = self.source().replace(b"namespace HiaActualObservedHeap\n",
                    b"namespace HiaActualObservedHeap\n" + ("def illegal := " + name + ".marker\n").encode())
                with self.assertRaisesRegex(ValueError, "independent"):
                    self.plan(raw)

    def test_shared_prefix_cannot_reference_later_control(self):
        for name in ("HiaActualCountedLoopControl", "HiaObservedVmCountedControl", "HiaObservedVmComplete"):
            with self.subTest(namespace=name):
                raw = self.source().replace(b"end HiaActualCallCfgBorrowTrace\n",
                    ("def illegal := " + name + ".marker\n").encode() + b"end HiaActualCallCfgBorrowTrace\n")
                with self.assertRaisesRegex(ValueError, "independent"):
                    self.plan(raw)

    def test_comment_mentions_do_not_hide_or_add_dependencies(self):
        raw = self.source()
        comment = b"-- HiaActualCountedLoopControl HiaObservedVmCountedControl HiaObservedVmComplete\n"
        raw = raw.replace(b"end HiaActualCallCfgBorrowTrace\n", comment + b"end HiaActualCallCfgBorrowTrace\n")
        raw = raw.replace(b"namespace HiaActualObservedHeap\n", b"namespace HiaActualObservedHeap\n" + comment)
        self.assertEqual(self.plan(raw)[1], [[], [0], [0], [1, 2], [3]])

    def test_shared_namespace_must_end_before_the_control_cut(self):
        raw = self.source().replace(b"end HiaActualCallCfgBorrowTrace\n", b"")
        raw = raw.replace(b"end HiaActualCountedLoopControl\n",
                          b"end HiaActualCountedLoopControl\nend HiaActualCallCfgBorrowTrace\n")
        with self.assertRaisesRegex(ValueError, "order differs"):
            self.plan(raw)

    def test_case_clock_starts_before_the_first_read_and_is_forwarded(self):
        from unittest.mock import patch
        observed = []
        raw, sentinel = self.source(), object()
        class Source:
            def read_bytes(inner):
                self.assertEqual(observed, ["clock"])
                observed.append("read")
                return raw
        class Engine:
            model_sources = self.models
            def check_dag_case(inner, source, **kwargs):
                self.assertEqual(observed, ["clock", "read"])
                observed.append("check")
                self.assertIs(source, path)
                self.assertEqual(kwargs["case_started"], 123.0)
                self.assertIs(kwargs["expected_source"], raw)
                self.assertEqual(kwargs["dependencies"], [[], [0], [0], [1, 2], [3]])
                return sentinel
        path = Source()
        def clock():
            observed.append("clock")
            return 123.0
        with patch.object(self.subject.time, "monotonic", side_effect=clock):
            self.assertIs(self.subject._check_counted_resource_case(Engine(), path), sentinel)
        self.assertEqual(observed, ["clock", "read", "check"])

    def test_first_read_failure_is_preserved_without_kernel_call(self):
        failure = OSError("original source read")
        class Source:
            def read_bytes(inner):
                raise failure
        class Engine:
            model_sources = self.models
            def check_dag_case(inner, *args, **kwargs):
                raise AssertionError("must not enter replay")
        with self.assertRaises(OSError) as raised:
            self.subject._check_counted_resource_case(Engine(), Source())
        self.assertIs(raised.exception, failure)

    def test_changed_source_after_planning_is_refused_before_spawn(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        replay = self.subject.modules
        with TemporaryDirectory() as directory:
            path = Path(directory) / "case.lean"
            raw = self.source()
            path.write_bytes(raw)
            engine = replay.DagColdModules.__new__(replay.DagColdModules)
            engine.overall_deadline = self.subject.time.monotonic() + 900
            engine.report = {"status": "PASS"}
            engine.model_sources = self.models
            engine._unchanged = lambda: None
            original = self.subject._counted_resource_dag
            def changed(source, models):
                plan = original(source, models)
                path.write_bytes(source + b"\n")
                return plan
            with patch.object(self.subject, "_counted_resource_dag", side_effect=changed), \
                 patch.object(replay.subprocess, "Popen") as spawn:
                with self.assertRaisesRegex(ValueError, "after dependency planning"):
                    self.subject._check_counted_resource_case(engine, path)
            spawn.assert_not_called()



class CountedMemoryWitnessDag(unittest.TestCase):
    def setUp(self):
        from tools import qualify_hia_observed_heap
        self.subject = qualify_hia_observed_heap

    def graph(self, bodies, before=None):
        if before is None:
            before = [[] for _ in bodies]
        plan = {"units": [{"body": body, "before": context}
                          for body, context in zip(bodies, before)]}
        return self.subject._counted_declaration_dependencies(plan, [])

    def witness(self):
        fixture = CountedResourceDagOrganization()
        raw = fixture.source()
        returned_model = b"namespace HiaObservedReturnedLoans\ndef model : Nat := 1\nend HiaObservedReturnedLoans\n"
        old = b"namespace HiaActualMemoryEvents\ndef marker : Nat := HiaActualObservedHeap.marker\nend HiaActualMemoryEvents\n"
        memory = b"""namespace HiaActualMemoryEvents
def witness_common : Nat := HiaActualObservedHeap.marker
def sample_0_events_prefix_0 : Nat := witness_common
theorem sample_0_action_length_0 : 0 = 0 := rfl
theorem sample_1_action_length_0 : 0 = 0 := rfl
theorem sample_1_events_at_0 : sample_0_events_prefix_0 = witness_common := rfl
def lookup_helper : Nat := witness_common
def occurrence_0 : Nat := lookup_helper
theorem sample_1_events_at_1 : occurrence_0 = lookup_helper := rfl
def occurrence_1 : Nat := lookup_helper
theorem sample_1_events_at_2 : lookup_helper = witness_common := rfl
def occurrence_2 : Nat := lookup_helper
def sample_1_memory_prefix_0 : Nat := occurrence_1 + occurrence_2
end HiaActualMemoryEvents
"""
        returned = b"""namespace HiaActualReturnedLoans
def returned : Nat := HiaObservedReturnedLoans.model
theorem observed_complete_walk_memory_returns : HiaActualMemoryEvents.sample_1_memory_prefix_0 = HiaActualMemoryEvents.sample_1_memory_prefix_0 := rfl
end HiaActualReturnedLoans
#print axioms HiaActualReturnedLoans.observed_complete_walk_memory_returns
"""
        return raw.replace(old, memory + returned_model + returned), {
            "HiaMiniBase": fixture.MODEL, "HiaObservedReturnedLoans": returned_model}

    def test_full_original_inventory_and_independent_witness_branches(self):
        raw, models = self.witness()
        boundaries, dependencies = self.subject._counted_resource_dag(raw, models)
        old = self.subject.modules.plan_case(raw, models)
        plan = self.subject.modules.plan_case(raw, models, boundaries=boundaries)
        self.assertEqual(b"".join(raw[a:b] for a, b in zip(boundaries, boundaries[1:])), raw)
        self.assertEqual(plan["models"], old["models"])
        self.assertEqual(plan["queries"], old["queries"])
        first = boundaries.index(raw.index(b"theorem sample_1_events_at_1 :"))
        second = boundaries.index(raw.index(b"theorem sample_1_events_at_2 :"))
        self.assertNotIn(first, dependencies[second])
        ancestors, pending = set(dependencies[-1]), list(dependencies[-1])
        while pending:
            for value in dependencies[pending.pop()]:
                if value not in ancestors:
                    ancestors.add(value)
                    pending.append(value)
        self.assertEqual(ancestors, set(range(len(dependencies) - 1)))

    def test_qualified_and_unqualified_references_retain_their_owners(self):
        bodies = [b"def left : Nat := 1\n", b"def right : Nat := 2\n",
                  b"def use_left : Nat := Original.left\n",
                  b"def use_right : Nat := right\n", b"def final : Nat := 0\n"]
        graph = self.graph(bodies)
        self.assertEqual(graph[2], [0])
        self.assertEqual(graph[3], [1])
        self.assertEqual(graph[-1], [2, 3])

    def test_comments_and_string_literals_do_not_create_reference_edges(self):
        graph = self.graph([b"def prior : Nat := 1\n",
            b'def text : String := "prior"\n-- prior\n/- prior -/\n',
            b"def final : Nat := 0\n"])
        self.assertEqual(graph[1], [])
        self.assertEqual(graph[-1], [0, 1])

    def test_ambiguous_short_names_conservatively_retain_both_scopes(self):
        graph = self.graph([b"namespace A\ndef same : Nat := 1\nend A\n",
            b"namespace B\ndef same : Nat := 2\nend B\n",
            b"def use : Nat := A.same\n", b"def final : Nat := 0\n"])
        ancestors = set(graph[2])
        for value in tuple(ancestors):
            ancestors.update(graph[value])
        self.assertEqual(ancestors, {0, 1})

    def test_restored_local_attribute_retains_the_referenced_declaration(self):
        graph = self.graph([b"def prior : Nat := 1\n", b"def other : Nat := 2\n",
                            b"def final : Nat := 0\n"],
            [[], [(None, ["attribute [local irreducible] prior\n"])], []])
        self.assertEqual(graph[1], [0])

    def test_duplicate_explicit_witness_marker_is_refused(self):
        raw, models = self.witness()
        raw = raw.replace(b"def sample_0_events_prefix_0 : Nat := witness_common\n",
                          b"def sample_0_events_prefix_0 : Nat := witness_common\n" * 2)
        with self.assertRaisesRegex(ValueError, "witness marker"):
            self.subject._counted_resource_dag(raw, models)

    def test_incomplete_original_occurrence_family_is_refused(self):
        raw, models = self.witness()
        raw = raw.replace(b"theorem sample_1_events_at_2 :", b"theorem different_event :")
        with self.assertRaisesRegex(ValueError, "occurrence families"):
            self.subject._counted_resource_dag(raw, models)

    def test_implicit_structure_generated_names_are_not_assumed_independent(self):
        with self.assertRaisesRegex(ValueError, "explicit named scalar declarations"):
            self.graph([b"structure Hidden where\n  value : Nat\n",
                        b"def final : Nat := 0\n"])

if __name__ == "__main__":
    unittest.main()
