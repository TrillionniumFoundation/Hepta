"""Observed v8 call aliases, frame preservation and returned-loan correspondence."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program
from hepta.hia_optimization import CHECKER_SOURCE_FILES
from tools.hia_capability_call_trace import capture, render
from tools.qualify_hia_capability_call_trace import (
    CASES, SOURCE_FILES, THEOREMS, qualify, theorem_dependencies,
)
from tools.qualify_hia_capability_trace import SOURCE_FILES as STRAIGHT_SOURCES


def case_path(name):
    return next(path for path in CASES if path.name == name + ".hepta")


def observed(name):
    return capture(case_path(name).read_bytes())


class ActualCallBorrowTraceTests(unittest.TestCase):
    def test_every_actual_caller_callee_and_expanded_operation_is_retained(self):
        for path in CASES:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                checked = verify_program(raw)
                trace = capture(raw)
                functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
                entry_ops = functions[trace["function"]]["blocks"][0]["ops"]
                expanded = verify_program(trace["expanded_core_text"].encode()).as_dict()
                expanded_fn = next(fn for fn in expanded["functions"] if fn["name"] == trace["function"])
                self.assertEqual(trace["canonical_core_text"].encode(), checked.canonical_bytes)
                self.assertEqual(len(trace["caller_checkpoints"]), len(entry_ops) + 1)
                self.assertEqual([row["instruction"] for row in trace["observations"]],
                                 expanded_fn["blocks"][0]["ops"])
                self.assertEqual(len(trace["states"]), len(trace["observations"]) + 1)
                self.assertEqual([c["caller_operation"] for c in trace["contexts"]],
                                 [n for n, ins in enumerate(entry_ops) if ins["op"] == "call"])
                for context in trace["contexts"]:
                    callee = functions[context["callee"]]
                    block = callee["blocks"][0]
                    self.assertEqual(context["instruction"], entry_ops[context["caller_operation"]])
                    self.assertEqual(context["callee_body"], block["ops"])
                    self.assertEqual([row["instruction"] for row in context["callee_observations"]], block["ops"])
                    self.assertEqual(context["callee_term"], block["term"])
                    self.assertEqual(context["return_loans"], callee["return_loans"])
                    self.assertEqual(len(context["actual_callee_states"]), len(block["ops"]) + 1)
                    self.assertEqual(context["actual_callee_states"][-1], context["actual_callee_finish_before"])
                self.assertEqual(trace["expansion_verification"]["status"], "verified")
                self.assertFalse(trace["kernel_checked"])
                self.assertFalse(trace["python_checker_or_expander_general_refinement_proved"])
                self.assertFalse(trace["runtime_call_heap_or_machine_execution_proved"])
                self.assertFalse(trace["receipt_authorizes_execution"])

    def test_two_read_formals_keep_read_permissions_while_sharing_one_mutable_actual(self):
        context = observed("aliased_shared_mixed")["contexts"][0]
        left, right = context["bindings"]
        self.assertNotEqual(left["formal"], right["formal"])
        self.assertEqual((left["kind"], right["kind"]), (2, 2))
        self.assertEqual(left["actual"], right["actual"])
        self.assertEqual(left["actual"]["kind"], 3)
        names, roots = dict(context["name_map"]), dict(context["root_map"])
        self.assertEqual(names[left["formal"]], names[right["formal"]])
        self.assertEqual(roots[left["formal"]], roots[right["formal"]])
        initial = context["actual_callee_states"][0]
        self.assertEqual([cap["kind"] for cap in initial], [2, 2])
        self.assertTrue(all(cap["external"] and cap["origin"] == cap["name"] for cap in initial))
        self.assertEqual(len({cap["root"] for cap in initial}), 2)
        local_ranges = [pair[1] for pair in context["fresh_local_map"]]
        self.assertEqual(len(local_ranges), len(set(local_ranges)))
        self.assertFalse(set(local_ranges) & {cap["name"] for cap in context["frame"]})

    def test_returned_shared_loans_compose_into_the_next_actual_call(self):
        trace = observed("composed_shared")
        first, second = trace["contexts"]
        first_results = {row["result"] for row in first["returns"]}
        second_actuals = [binding["actual"] for binding in second["bindings"]]
        self.assertEqual({cap["name"] for cap in second_actuals}, first_results)
        self.assertEqual(len(second_actuals), 2)
        self.assertEqual(len({cap["root"] for cap in second_actuals}), 1)
        self.assertTrue(all(cap["kind"] == 2 for cap in second_actuals))
        self.assertTrue(all(cap in second["frame"] for cap in first["frame"]))
        parents = {row["actual_caller_result"]["parent"] for row in second["returns"]}
        self.assertEqual(parents, first_results)
        self.assertEqual(trace["states"][-1], [])

    def test_swapped_mutable_returns_bind_exact_original_actual_parents(self):
        context = observed("mutable_swapped")["contexts"][0]
        bindings = context["bindings"]
        self.assertEqual([b["kind"] for b in bindings], [3, 3])
        self.assertEqual(len({b["actual"]["root"] for b in bindings}), 2)
        self.assertEqual([r["formal"] for r in context["returns"]],
                         [bindings[1]["formal"], bindings[0]["formal"]])
        self.assertEqual([r["forwarded"] for r in context["returns"]], [True, False])
        by_formal = {b["formal"]: b for b in bindings}
        for returned in context["returns"]:
            actual = by_formal[returned["formal"]]["actual"]
            result = returned["actual_caller_result"]
            self.assertEqual(result["parent"], actual["name"])
            self.assertEqual(result["root"], actual["root"])
            self.assertEqual(result["kind"], 3)
            self.assertEqual(result, returned["expanded_result"])

    def test_all_local_fields_project_over_the_complete_unchanged_caller_frame(self):
        reordered = 0
        for path in CASES:
            trace = capture(path.read_bytes())
            for context in trace["contexts"]:
                names, roots, origins = map(dict, (context["name_map"], context["root_map"], context["origin_map"]))
                for state, position in zip(context["actual_callee_states"], context["expanded_state_indices"]):
                    self.assertEqual([cap for cap in state if cap["external"]], context["actual_callee_states"][0])
                    projected = [{
                        "name": names[cap["name"]], "root": roots[cap["root"]],
                        "parent": None if cap["parent"] is None else names[cap["parent"]],
                        "kind": cap["kind"], "external": cap["external"],
                        "origin": None if cap["origin"] is None else origins[cap["origin"]],
                    } for cap in state if not cap["external"]]
                    self.assertEqual(projected + context["frame"], trace["states"][position])
                values = {row["actual_callee_value"]["name"] for row in context["returns"]}
                self.assertEqual(context["actual_callee_finish_after"],
                                 [cap for cap in context["actual_callee_finish_before"] if cap["name"] not in values])
                self.assertTrue(all(cap["external"] for cap in context["actual_callee_finish_after"]))
            for checkpoint in trace["caller_checkpoints"]:
                actual, expanded = checkpoint["actual"], trace["states"][checkpoint["expanded_operation_count"]]
                self.assertCountEqual(actual, expanded)
                reordered += actual != expanded
            self.assertEqual(len(set(trace["caller_names"].values())), len(trace["caller_names"]))
        self.assertGreater(reordered, 0)

    def test_temporary_callee_loans_are_observed_and_end_before_return(self):
        for path in CASES:
            trace = capture(path.read_bytes())
            for context in trace["contexts"]:
                ended = [row["source"] for row in context["callee_observations"] if row["transition"] == "end_loan"]
                self.assertTrue(ended)
                self.assertTrue(all(name not in {cap["name"] for cap in context["actual_callee_finish_before"]}
                                    for name in ended))
                self.assertTrue(all(any(cap["name"] == name for state in context["actual_callee_states"] for cap in state)
                                    for name in ended))

    def test_normal_source_and_expanded_vm_runs_match_with_balanced_resources(self):
        for path in CASES:
            raw = path.read_bytes()
            trace = capture(raw)
            invocations = ([[], 28, 5],) if path.stem == "mutable_swapped" else (
                [[0], 0, 7 if path.stem == "composed_shared" else 4],
                [[7], 14, 7 if path.stem == "composed_shared" else 4],
                [[253], 250, 7 if path.stem == "composed_shared" else 4],
            )
            for args, expected, loans in invocations:
                with self.subTest(path=path.name, args=args):
                    results = [execute_program(source, trace["function"], args)
                               for source in (raw, trace["expanded_core_text"].encode())]
                    for result in results:
                        self.assertEqual(result["status"], "returned")
                        self.assertEqual(result["result"], expected)
                        resources = result["resources"]
                        self.assertEqual(resources["loans_started"], loans)
                        self.assertEqual(resources["loans_started"], resources["loans_ended"])
                        self.assertEqual(resources["allocations"], resources["frees"])
                        self.assertEqual([resources[key] for key in
                                          ("live_owners", "live_local_loans", "live_bytes")], [0, 0, 0])

    def test_valid_unmodeled_scalar_operation_is_explicitly_refused(self):
        source = json.loads(case_path("aliased_shared_mixed").read_bytes())
        leaf = source["functions"][0]
        leaf["blocks"][0]["ops"].insert(0, {
            "op": "int.mul.wrap", "args": ["index", "index"],
            "out": [{"name": "unused_product", "type": "usize"}], "attrs": {},
        })
        raw = json.dumps(source).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "callee operation is outside"):
            capture(raw)

    def test_valid_nested_call_is_outside_the_explicit_leaf_profile(self):
        source = json.loads(case_path("aliased_shared_mixed").read_bytes())
        leaf, entry = source["functions"]
        relay = copy.deepcopy(leaf)
        relay["name"] = "relay"
        relay["blocks"][0]["ops"] = [{
            "op": "call", "args": [p["name"] for p in leaf["params"]],
            "out": [{"name": "relayed_left", "type": "readbuf"}, {"name": "relayed_right", "type": "readbuf"}],
            "attrs": {"function": leaf["name"]},
        }]
        relay["blocks"][0]["term"] = {"op": "ret", "values": ["relayed_left", "relayed_right"]}
        for ins in entry["blocks"][0]["ops"]:
            if ins["op"] == "call":
                ins["attrs"]["function"] = relay["name"]
        source["functions"].append(relay)
        raw = json.dumps(source).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "actually called leaves"):
            capture(raw)

    def test_valid_owned_resource_interface_is_outside_the_call_profile(self):
        parameter = {"name": "buffer", "type": "buffer"}
        leaf = {"name": "forward_owner", "params": [parameter], "returns": ["buffer"], "effects": [],
                "entry": "entry", "blocks": [{"id": "entry", "params": [parameter], "ops": [],
                                              "term": {"op": "ret", "values": ["buffer"]}}]}
        entry = {"name": "entry", "params": [], "returns": ["usize"], "effects": ["alloc", "trap"],
                 "entry": "entry", "blocks": [{"id": "entry", "params": [], "ops": [
                     {"op": "const", "args": [], "out": [{"name": "size", "type": "usize"}], "attrs": {"value": 1}},
                     {"op": "buffer.new", "args": ["size"], "out": [{"name": "owner", "type": "buffer"}], "attrs": {}},
                     {"op": "call", "args": ["owner"], "out": [{"name": "returned", "type": "buffer"}],
                      "attrs": {"function": "forward_owner"}},
                     {"op": "owner.drop", "args": ["returned"], "out": [], "attrs": {}},
                 ], "term": {"op": "ret", "values": ["size"]}}]}
        raw = json.dumps({"schema": "hepta.hia.program.v8", "module": "owned_interface",
                          "functions": [leaf, entry], "exports": ["entry"]}).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "borrowed view interfaces only"):
            capture(raw)

    def test_render_reobserves_complete_actual_context_before_generating_proof(self):
        trace = observed("composed_shared")
        changed = copy.deepcopy(trace)
        changed["contexts"][1]["root_map"][0][1] += 100
        with self.assertRaisesRegex(ValueError, "actual source/checker observations"):
            render(changed)
        proof = render(trace)
        self.assertEqual(proof, render(trace))
        self.assertEqual(proof.count("#print axioms HiaActualCallBorrowTrace."), len(THEOREMS))


class ActualCallBorrowQualificationTests(unittest.TestCase):
    def test_complete_multiline_kernel_dependency_inventory_is_required(self):
        log = "\n".join("'HiaActualCallBorrowTrace." + name +
                        "' depends on axioms: [propext,\n Classical.choice,\n Quot.sound]"
                        for name in sorted(THEOREMS))
        self.assertEqual(set(theorem_dependencies(log)), THEOREMS)
        for wrong in (log[:log.index("\n'HiaActualCallBorrowTrace.")],
                      log + "\n" + log, log.replace("propext", "sorryAx", 1), log + "\nerror: proof failed"):
            with self.assertRaises(ValueError):
                theorem_dependencies(wrong)

    def test_call_checker_initialization_expansion_and_model_sources_are_bound(self):
        self.assertTrue(set(STRAIGHT_SOURCES) <= set(SOURCE_FILES))
        self.assertTrue({"hepta/" + name for name in CHECKER_SOURCE_FILES} <= set(SOURCE_FILES))
        self.assertTrue({
            "hepta/hia_program.py", "hepta/hia_call_expansion.py", "formal/HiaCapabilityCalls.lean",
            "tools/hia_capability_cfg_trace.py", "tools/hia_capability_call_trace.py",
            "tools/qualify_hia_capability_call_trace.py",
        } <= set(SOURCE_FILES))

    def test_unavailable_kernel_retains_only_a_failed_receipt(self):
        with tempfile.TemporaryDirectory(prefix="hia-call-proof-test-") as directory:
            output = Path(directory) / "evidence"
            with self.assertRaises(FileNotFoundError):
                qualify(Path(directory) / "missing-lean", output, core_paths=CASES[:1])
            report = json.loads((output / "report.json").read_bytes())
            self.assertFalse(report["ok"])
            self.assertEqual(report["status"], "failed")
            self.assertTrue(all(value is False for value in report["claims"].values()))


if __name__ == "__main__":
    unittest.main()
