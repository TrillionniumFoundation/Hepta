"""Actual returned-loan calls, complete CFG edges and cyclic resource evidence."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import execute_program
from tools.hia_capability_call_cfg_trace import capture, render
from tools.qualify_hia_capability_call_cfg_trace import (
    CASES, SOURCE_FILES, THEOREMS, qualify, theorem_dependencies,
)
from tools.qualify_hia_capability_call_trace import SOURCE_FILES as CALL_SOURCES

def case_path(name):
    return next(path for path in CASES if path.name == name + ".hepta")

def observed(name):
    return capture(case_path(name).read_bytes())

def record_block(trace, name):
    return next(block for block in trace["blocks"] if block["id"] == name)

def source_function(document):
    return next(fn for fn in document["functions"] if fn["name"] == document["exports"][0])

def source_block(document, name):
    return next(block for block in source_function(document)["blocks"] if block["id"] == name)


class ActualCallCfgBorrowTraceTests(unittest.TestCase):
    def test_every_actual_source_expanded_callee_operation_and_terminator_is_retained(self):
        for path in CASES:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                checked = verify_program(raw)
                trace = capture(raw)
                functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
                original = {b["id"]: b for b in functions[trace["function"]]["blocks"]}
                expanded_document = verify_program(trace["expanded_core_text"].encode()).as_dict()
                expanded = {b["id"]: b for b in source_function(expanded_document)["blocks"]}
                self.assertEqual(trace["canonical_core_text"].encode(), checked.canonical_bytes)
                self.assertEqual({b["id"] for b in trace["blocks"]}, set(original))
                for block in trace["blocks"]:
                    source, world = original[block["id"]], expanded[block["id"]]
                    self.assertEqual([r["instruction"] for r in block["source_observations"]], source["ops"])
                    self.assertEqual([r["instruction"] for r in block["observations"]], world["ops"])
                    self.assertEqual(block["term"], source["term"])
                    self.assertEqual(block["expanded_term"], world["term"])
                    self.assertEqual(len(block["caller_checkpoints"]), len(source["ops"]) + 1)
                    self.assertEqual(len(block["states"]), len(world["ops"]) + 1)
                    self.assertEqual([c["caller_operation"] for c in block["contexts"]],
                                     [i for i, ins in enumerate(source["ops"]) if ins["op"] == "call"])
                    for context in block["contexts"]:
                        leaf = functions[context["callee"]]
                        body = leaf["blocks"][0]
                        self.assertEqual(context["instruction"], source["ops"][context["caller_operation"]])
                        self.assertEqual(context["callee_body"], body["ops"])
                        self.assertEqual([r["instruction"] for r in context["callee_observations"]], body["ops"])
                        self.assertEqual(context["callee_term"], body["term"])
                        self.assertEqual(context["return_loans"], leaf["return_loans"])
                        self.assertEqual(context["actual_callee_states"][-1], context["actual_callee_finish_before"])
                self.assertEqual(trace["expansion_verification"]["status"], "verified")
                for key in ("kernel_checked", "python_checker_or_exporter_general_refinement_proved",
                            "scalar_loop_execution_or_termination_proved",
                            "runtime_call_heap_or_machine_execution_proved", "receipt_authorizes_execution"):
                    self.assertFalse(trace[key])

    def test_graph_has_exactly_each_source_operation_and_every_cfg_edge(self):
        for path in CASES:
            trace = capture(path.read_bytes())
            operations = [t for t in trace["transitions"] if t["kind"] != "edge"]
            edges = [t for t in trace["transitions"] if t["kind"] == "edge"]
            expected = [(b["id"], r["operation_index"], r["kind"])
                        for b in trace["blocks"] for r in b["source_observations"]]
            self.assertEqual([(t["source"][0], t["source_operation"], t["kind"]) for t in operations], expected)
            self.assertEqual([t["edge_index"] for t in edges], list(range(len(trace["edges"]))))
            for transition in operations:
                self.assertEqual(transition["target"], [transition["source"][0], transition["source"][1] + 1])
            for transition in edges:
                edge = trace["edges"][transition["edge_index"]]
                self.assertEqual(transition["target"], [edge["target_block"], 0])
                source = record_block(trace, edge["source_block"])
                self.assertEqual(transition["source"], [edge["source_block"], len(source["source_observations"])])

    def test_each_actual_edge_renames_all_fields_and_matches_both_target_states(self):
        for path in CASES:
            trace = capture(path.read_bytes())
            self.assertEqual(len(trace["edges"]), 4)
            backedges = [e for e in trace["edges"] if e["revisits_processed_block"]]
            self.assertEqual([(e["source_block"], e["target_block"]) for e in backedges], [("body", "header")])
            for edge in trace["edges"]:
                rename = dict(edge["name_map"])
                target = record_block(trace, edge["target_block"])
                self.assertEqual(set(rename), {c["name"] for c in edge["before"]})
                self.assertEqual(set(rename), {c["name"] for c in edge["expanded_before"]})
                self.assertEqual(len(set(rename.values())), len(rename))
                for before, after in ((edge["before"], edge["after"]),
                                      (edge["expanded_before"], edge["expanded_after"])):
                    self.assertEqual(after, [
                        {**c, "name": rename[c["name"]], "root": rename[c["root"]],
                         "parent": None if c["parent"] is None else rename[c["parent"]]}
                        for c in before])
                self.assertEqual(edge["after"], target["caller_checkpoints"][0]["actual"])
                self.assertEqual(edge["expanded_after"], target["states"][0])
                self.assertEqual(edge["after"], edge["expanded_after"])

    def test_recorded_closed_cycle_contains_call_and_cfg_backedge_with_real_entry_path(self):
        for path in CASES:
            trace = capture(path.read_bytes())
            start = [trace["entry"], 0]
            for index in trace["entry_path_transition_indices"]:
                transition = trace["transitions"][index]
                self.assertEqual(transition["source"], start)
                start = transition["target"]
            self.assertEqual(start, trace["cycle_start"])
            cycle = trace["cycle_transition_indices"]
            self.assertGreater(len(cycle), 0)
            self.assertEqual(trace["transitions"][cycle[0]]["kind"], "call")
            kinds, cyclic_edges = set(), []
            for index in cycle:
                transition = trace["transitions"][index]
                self.assertEqual(transition["source"], start)
                kinds.add(transition["kind"])
                if transition["kind"] == "edge":
                    cyclic_edges.append(trace["edges"][transition["edge_index"]])
                start = transition["target"]
            self.assertEqual(start, trace["cycle_start"])
            self.assertEqual(kinds, {"operation", "call", "edge"})
            self.assertTrue(any(edge["revisits_processed_block"] for edge in cyclic_edges))

    def test_two_read_formals_alias_one_actual_without_acquiring_mutable_permission(self):
        body = record_block(observed("loop_shared_returns"), "body")
        context = body["contexts"][0]
        left, right = context["bindings"]
        self.assertNotEqual(left["formal"], right["formal"])
        self.assertEqual((left["kind"], right["kind"]), (2, 2))
        self.assertEqual(left["actual"], right["actual"])
        self.assertEqual(left["actual"]["kind"], 3)
        self.assertEqual([c["kind"] for c in context["actual_callee_states"][0]], [2, 2])
        self.assertEqual(len({c["root"] for c in context["actual_callee_states"][0]}), 2)
        names, roots = dict(context["name_map"]), dict(context["root_map"])
        self.assertEqual(names[left["formal"]], names[right["formal"]])
        self.assertEqual(roots[left["formal"]], roots[right["formal"]])
        self.assertEqual(body["caller_checkpoints"][0]["actual"], body["caller_checkpoints"][-1]["actual"])

    def test_mutable_swapped_returns_keep_exact_distinct_parents_before_cycle(self):
        body = record_block(observed("loop_mutable_returns"), "body")
        context = body["contexts"][0]
        left, right = context["bindings"]
        self.assertEqual((left["kind"], right["kind"]), (3, 3))
        self.assertNotEqual(left["actual"]["root"], right["actual"]["root"])
        self.assertEqual([r["formal"] for r in context["returns"]], [right["formal"], left["formal"]])
        self.assertEqual([r["forwarded"] for r in context["returns"]], [True, False])
        bindings = {b["formal"]: b for b in context["bindings"]}
        for returned in context["returns"]:
            actual = bindings[returned["formal"]]["actual"]
            result = returned["actual_caller_result"]
            self.assertEqual(result["parent"], actual["name"])
            self.assertEqual(result["root"], actual["root"])
            self.assertEqual(result, returned["expanded_result"])
        self.assertEqual(body["caller_checkpoints"][0]["actual"], body["caller_checkpoints"][-1]["actual"])

    def test_complete_frame_survives_and_temporary_returned_loans_end_before_backedge(self):
        for path in CASES:
            trace = capture(path.read_bytes())
            for block in trace["blocks"]:
                for context in block["contexts"]:
                    names, roots, origins = map(dict, (context["name_map"], context["root_map"], context["origin_map"]))
                    for local, position in zip(context["actual_callee_states"], context["expanded_state_indices"]):
                        projected = [{
                            "name": names[c["name"]], "root": roots[c["root"]],
                            "parent": None if c["parent"] is None else names[c["parent"]],
                            "kind": c["kind"], "external": c["external"],
                            "origin": None if c["origin"] is None else origins[c["origin"]],
                        } for c in local if not c["external"]]
                        self.assertEqual(projected + context["frame"], block["states"][position])
                    temporary = [r["source"] for r in context["callee_observations"] if r["transition"] == "end_loan"]
                    self.assertTrue(temporary)
                    self.assertTrue(all(any(c["name"] == name for local in context["actual_callee_states"] for c in local)
                                        for name in temporary))
                    self.assertFalse({c["name"] for c in context["actual_callee_finish_before"]} & set(temporary))
                    returned = {r["result"] for r in context["returns"]}
                    self.assertFalse(returned & {c["name"] for c in block["caller_checkpoints"][-1]["actual"]})
                if block["term"]["op"] == "ret":
                    self.assertEqual(block["caller_checkpoints"][-1]["actual"], [])
                    self.assertEqual(block["states"][-1], [])

    def test_finite_normal_vm_runs_match_source_and_expansion_with_balanced_resources(self):
        for path in CASES:
            raw = path.read_bytes()
            trace = capture(raw)
            shared = path.stem == "loop_shared_returns"
            for count in (0, 1, 3, 17):
                args = [count, 7] if shared else [count]
                expected = (14 * count) & 255 if shared else (28 if count else 0)
                loans = (1 if shared else 2) + 3 * count
                with self.subTest(path=path.name, count=count):
                    results = [execute_program(source, trace["function"], args)
                               for source in (raw, trace["expanded_core_text"].encode())]
                    for result in results:
                        self.assertEqual(result["status"], "returned")
                        self.assertEqual(result["result"], expected)
                        resources = result["resources"]
                        self.assertEqual(resources["loans_started"], loans)
                        self.assertEqual(resources["loans_ended"], loans)
                        self.assertEqual(resources["allocations"], resources["frees"])
                        self.assertEqual([resources[key] for key in
                                          ("live_owners", "live_local_loans", "live_bytes")], [0, 0, 0])

    def test_accepted_acyclic_call_program_is_outside_the_explicit_cycle_profile(self):
        document = json.loads(case_path("loop_shared_returns").read_bytes())
        source_block(document, "body")["term"] = {
            "op": "jump", "target": "finish", "args": ["b_owner", "b_parent", "b_acc_next"],
        }
        raw = json.dumps(document).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "cycle must contain"):
            capture(raw)

    def test_accepted_unmodeled_operation_is_refused_without_silently_dropping_it(self):
        document = json.loads(case_path("loop_shared_returns").read_bytes())
        source_block(document, "body")["ops"].append({
            "op": "int.mul.wrap", "args": ["b_remaining", "b_remaining"],
            "out": [{"name": "b_unused_product", "type": "usize"}], "attrs": {},
        })
        raw = json.dumps(document).encode()
        verify_program(raw)
        with self.assertRaisesRegex(ValueError, "caller operation is outside"):
            capture(raw)

    def test_production_checker_rejects_wrong_call_target_return_contract_and_backedge(self):
        original = json.loads(case_path("loop_mutable_returns").read_bytes())
        mutants = []
        changed = copy.deepcopy(original)
        source_block(changed, "body")["ops"][0]["attrs"]["function"] = "missing_leaf"
        mutants.append(changed)
        changed = copy.deepcopy(original)
        changed["functions"][0]["return_loans"] = ["left", "right"]
        mutants.append(changed)
        changed = copy.deepcopy(original)
        source_block(changed, "body")["term"]["target"] = "missing_header"
        mutants.append(changed)
        changed = copy.deepcopy(original)
        args = source_block(changed, "body")["term"]["args"]
        args[1], args[3] = args[3], args[1]
        mutants.append(changed)
        for index, document in enumerate(mutants):
            raw = json.dumps(document).encode()
            with self.subTest(mutation=index):
                with self.assertRaises(HIAProgramRejected):
                    verify_program(raw)
                with self.assertRaises(HIAProgramRejected):
                    capture(raw)

    def test_renderer_reobserves_context_edge_renaming_and_complete_graph(self):
        trace = observed("loop_mutable_returns")
        changed = copy.deepcopy(trace)
        record_block(changed, "body")["contexts"][0]["instruction"]["attrs"]["function"] = "different_leaf"
        mutations = [changed]
        changed = copy.deepcopy(trace)
        record_block(changed, "body")["contexts"][0]["returns"][0]["formal"] += 1
        mutations.append(changed)
        changed = copy.deepcopy(trace)
        changed["edges"][-1]["target_block"] = "entry"
        mutations.append(changed)
        changed = copy.deepcopy(trace)
        changed["edges"][-1]["name_map"][0][1] += 1000
        mutations.append(changed)
        changed = copy.deepcopy(trace)
        index = next(i for i, transition in enumerate(changed["transitions"]) if transition["kind"] == "edge")
        changed["transitions"].pop(index)
        mutations.append(changed)
        changed = copy.deepcopy(trace)
        changed["cycle_transition_indices"].pop()
        mutations.append(changed)
        for index, changed in enumerate(mutations):
            with self.subTest(mutation=index), self.assertRaisesRegex(ValueError, "actual source/checker observations"):
                render(changed)
        proof = render(trace)
        self.assertEqual(proof, render(trace))
        self.assertEqual(proof.count("#print axioms HiaActualCallCfgBorrowTrace."), len(THEOREMS))


class ActualCallCfgBorrowQualificationTests(unittest.TestCase):
    def test_complete_multiline_kernel_dependency_inventory_is_required(self):
        log = "\n".join("'HiaActualCallCfgBorrowTrace." + name +
                        "' depends on axioms: [propext,\n Classical.choice,\n Quot.sound]"
                        for name in sorted(THEOREMS))
        self.assertEqual(set(theorem_dependencies(log)), THEOREMS)
        for wrong in (log[:log.index("\n'HiaActualCallCfgBorrowTrace.")],
                      log + "\n" + log, log.replace("propext", "sorryAx", 1),
                      log.replace("Quot.sound", "unprovedFlow", 1), log + "\nerror: proof failed"):
            with self.assertRaises(ValueError):
                theorem_dependencies(wrong)

    def test_complete_existing_call_and_new_composition_sources_are_bound(self):
        self.assertTrue(set(CALL_SOURCES) <= set(SOURCE_FILES))
        self.assertTrue({
            "hepta/hia_program.py", "hepta/hia_capability_flow.py", "hepta/hia_call_expansion.py",
            "formal/HiaCapabilityCalls.lean", "formal/HiaCapabilityCallCfg.lean",
            "tools/hia_capability_cfg_trace.py", "tools/hia_capability_call_trace.py",
            "tools/hia_capability_call_cfg_trace.py", "tools/qualify_hia_capability_call_cfg_trace.py",
        } <= set(SOURCE_FILES))

    def test_unavailable_kernel_retains_only_failed_receipt_and_no_proof_claim(self):
        with tempfile.TemporaryDirectory(prefix="hia-call-cfg-proof-test-") as directory:
            output = Path(directory) / "evidence"
            with self.assertRaises(FileNotFoundError):
                qualify(Path(directory) / "missing-lean", output, core_paths=CASES[:1])
            report = json.loads((output / "report.json").read_bytes())
            self.assertFalse(report["ok"])
            self.assertEqual(report["status"], "failed")
            self.assertTrue(all(value is False for value in report["claims"].values()))


if __name__ == "__main__":
    unittest.main()
