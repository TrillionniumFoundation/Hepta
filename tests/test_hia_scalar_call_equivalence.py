"""Actual SMT plus pure-Core controls; no native image is emitted or loaded."""
from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_program import verify_program
from hepta.hia_scalar_call_execution_scope import PROFILE as EXECUTION_PROFILE
from hepta import hia_scalar_call_equivalence as eq
from tests.test_hia_scalar_call_semantic_acceptance import programs, Fixture

class EquivalenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, cls.different = programs()
        document = cls.different.as_dict()
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 255
        cls.equivalent = verify_program(document)
        cls.proved = eq.validate_equivalence(cls.before, cls.equivalent)
        cls.refuted = eq.validate_equivalence(cls.before, cls.different)
        destination = os.environ.get("HIA_SCALAR_CORE_EQ_EVIDENCE")
        if destination:
            root = Path(destination)
            root.mkdir(parents=True, exist_ok=True)
            for name, value in (("proved", cls.proved), ("refuted", cls.refuted)):
                (root / (name + ".json")).write_text(json.dumps(value, indent=2) + "\n")
            for name, program in (("baseline", cls.before), ("equivalent", cls.equivalent),
                                  ("different", cls.different)):
                (root / (name + ".core.json")).write_bytes(program.canonical_bytes)

    def subject(self, candidate):
        return {"kind": "core", "base_program": {"id": "baseline", "sha256": self.before.sha256},
            "base_core_sha256": self.before.sha256, "candidate_core_sha256": candidate.sha256}

    def test_real_changed_core_proof_retains_all_original_queries(self):
        self.assertNotEqual(self.before.sha256, self.equivalent.sha256)
        self.assertEqual(self.proved["outcome"], "proved", self.proved)
        self.assertEqual([q["result"] for q in self.proved["queries"]], ["sat", "unsat", "unsat"])
        self.assertTrue(self.proved["deadline_met"])
        self.assertFalse(self.proved["native_code_executed"])
        eq.rebind_programs(self.proved, self.before, self.equivalent)
        self.assertEqual(eq.consume("proved", self.subject(self.equivalent), self.proved), eq.METHOD)

    def test_retained_queries_independently_resolve_to_original_outcomes(self):
        import z3
        for row in self.proved["queries"]:
            solver = z3.Solver(ctx=z3.Context())
            solver.set(timeout=1000)
            solver.from_string(row["smt2"])
            self.assertEqual(str(solver.check()), row["expected"])

    def test_sample_matching_wrong_rewrite_has_actual_vm_counterexample(self):
        self.assertEqual(self.refuted["outcome"], "refuted", self.refuted)
        witness = self.refuted["counterexample"]
        self.assertNotEqual(witness["before"], witness["after"])
        self.assertEqual(witness["arguments"], [128])
        eq.rebind_programs(self.refuted, self.before, self.different)
        eq.consume("refuted", self.subject(self.different), self.refuted)

    def test_real_proof_satisfies_changed_core_gate_for_its_exact_base_only(self):
        fixture = Fixture(self.before, self.equivalent, behavior={
            "checks": [{"claim": "behavior_equivalence", "status": "proved"}],
            "subject": {"kind": "core"}, "base_core_sha256": self.before.sha256})
        original = fixture._verification
        def receipt(ref, context, candidate):
            if ref["id"] == "behavior":
                eq.rebind_programs(self.proved, self.before, self.equivalent)
                eq.consume("proved", self.subject(self.equivalent), self.proved)
            return original(ref, context, candidate)
        fixture._verification = receipt
        self.assertIs(fixture._required_claims(fixture.context, fixture.candidate,
            fixture.refs, self.before.sha256), fixture.objective)
        with self.assertRaises(AgentRejected):
            fixture._required_claims(fixture.context, fixture.candidate, fixture.refs, self.different.sha256)

    def test_service_existing_behavior_claim_runs_new_checker(self):
        status, domain, evidence = HIAAgentService._behavior_equivalence(
            SimpleNamespace(scalar_call_execution=EXECUTION_PROFILE), self.before, self.equivalent, 10000)
        self.assertEqual(status, "proved", evidence)
        self.assertEqual(domain, eq.DOMAIN)
        self.assertEqual(evidence["method"], eq.METHOD)

    def test_shared_inputs_constructed_once_by_abi_position(self):
        calls = []
        original = eq._BoundedCalls.input
        def observed(encoder, index, typ):
            calls.append((index, typ))
            return original(encoder, index, typ)
        with patch.object(eq._BoundedCalls, "input", observed):
            result = eq.validate_equivalence(self.before, self.equivalent)
        self.assertEqual(result["outcome"], "proved", result)
        self.assertEqual(calls, [(0, "u8")])

    def test_distinct_abi_positions_survive_local_renaming_and_detect_swaps(self):
        params = [{"name": name, "type": "u8"} for name in ("a", "b")]
        def function(name, operation):
            return {"name": name, "params": deepcopy(params), "returns": ["u8"],
                "effects": [], "entry": "entry", "blocks": [{"id": "entry",
                "params": deepcopy(params), "ops": [operation],
                "term": {"op": "ret", "values": ["result"]}}]}
        output = [{"name": "result", "type": "u8"}]
        before = verify_program({"schema": "hepta.hia.program.v8", "module": "two_inputs",
            "exports": ["entry"], "functions": [
            function("difference", {"op": "int.sub.wrap", "args": ["a", "b"],
                "out": deepcopy(output), "attrs": {}}),
            function("entry", {"op": "call", "args": ["a", "b"],
                "out": deepcopy(output), "attrs": {"function": "difference"}})]})
        renamed = before.as_dict()
        for fn in renamed["functions"]:
            names = {"a": fn["name"] + "_left", "b": fn["name"] + "_right"}
            block = fn["blocks"][0]
            for p in [*fn["params"], *block["params"]]:
                p["name"] = names[p["name"]]
            for op in block["ops"]:
                op["args"] = [names.get(arg, arg) for arg in op["args"]]
        after = verify_program(renamed)
        observed = []
        original = eq._BoundedCalls.input
        def input_once(encoder, index, typ):
            observed.append((index, typ))
            return original(encoder, index, typ)
        with patch.object(eq._BoundedCalls, "input", input_once):
            report = eq.validate_equivalence(before, after)
        self.assertEqual(report["outcome"], "proved", report)
        self.assertEqual(observed, [(0, "u8"), (1, "u8")])
        renamed["functions"][1]["blocks"][0]["ops"][0]["args"].reverse()
        swapped = eq.validate_equivalence(before, verify_program(renamed))
        self.assertEqual(swapped["outcome"], "refuted", swapped)
        self.assertNotEqual(swapped["counterexample"]["before"], swapped["counterexample"]["after"])

    def test_raw_query_order_source_and_subject_are_bound(self):
        mutations = (
            lambda r: r["queries"][1].update(smt2=r["queries"][1]["smt2"] + "\n; changed\n"),
            lambda r: r["queries"].reverse(),
            lambda r: r["queries"].pop(),
            lambda r: r.update(base_sha256=self.different.sha256),
            lambda r: r["source_identity"].update(adapter_sha256="0" * 64),
            lambda r: r["input_binding"].update(shared_by_abi_position=False),
            lambda r: r.update(deadline_met=False),
            lambda r: r["claims"].update(machine_refinement_proved=True),
        )
        for index, mutate in enumerate(mutations):
            evidence = deepcopy(self.proved)
            mutate(evidence)
            with self.subTest(index=index), self.assertRaises(AgentRejected):
                eq.consume("proved", self.subject(self.equivalent), evidence)

    def test_trap_effects_outside_selected_claim(self):
        source = self.before.as_dict()
        for fn in source["functions"]:
            fn["effects"] = ["trap"]
        result = eq.validate_equivalence(source, source)
        self.assertEqual(result["outcome"], "unsupported", result)
        self.assertEqual(result["queries"], [])
        self.assertFalse(result["claims"]["all_input_core_equivalence"])

    def test_solver_unknown_cannot_prove_equivalence(self):
        import z3
        factory = z3.Solver
        class Unknown:
            def __init__(self, **kwargs): self.inner = factory(**kwargs)
            def add(self, *args): self.inner.add(*args)
            def to_smt2(self): return self.inner.to_smt2()
            def set(self, **kwargs): self.inner.set(**kwargs)
            def check(self): return z3.unknown
            def reason_unknown(self): return "injected unavailable decision"
        with patch.object(z3, "Solver", Unknown):
            result = eq.validate_equivalence(self.before, self.equivalent)
        self.assertEqual(result["outcome"], "unknown")
        self.assertFalse(result["complete"])
        self.assertFalse(result["claims"]["all_input_core_equivalence"])

    def test_elapsed_deadline_and_invalid_limits_fail_closed(self):
        budget = eq.Budget(1)
        time.sleep(0.003)
        with self.assertRaises(eq.Deadline):
            budget.remaining_ms()
        for timeout in (True, 0, -1, 10001):
            result = eq.validate_equivalence(self.before, self.equivalent, timeout_ms=timeout)
            self.assertEqual(result["outcome"], "unsupported")
            self.assertEqual(result["queries"], [])


    def test_wide_return_disagreement_is_not_truncated_to_workload_or_low_byte(self):
        def wide(program, mask=None):
            document = program.as_dict()
            for fn in document["functions"]:
                fn["returns"] = ["u64"]
                for p in [*fn["params"], *fn["blocks"][0]["params"]]:
                    p["type"] = "u64"
                for op in fn["blocks"][0]["ops"]:
                    for value in op["out"]:
                        value["type"] = "u64"
                    if mask is not None and op["op"] == "const":
                        op["attrs"]["value"] = mask
            return verify_program(document)
        before = wide(self.before)
        after = wide(self.different, (1 << 63) - 1)
        report = eq.validate_equivalence(before, after)
        self.assertEqual(report["outcome"], "refuted", report)
        self.assertGreaterEqual(report["counterexample"]["arguments"][0], 1 << 63)
        self.assertIn("(_ BitVec 64)", report["queries"][-1]["smt2"])

    def test_missing_terminal_coverage_cannot_become_vacuous_equivalence(self):
        import z3
        original = eq._BoundedCalls.function
        def incomplete(encoder, *args):
            _tag, values = original(encoder, *args)
            return z3.IntVal(-1, ctx=encoder.context), values
        with patch.object(eq._BoundedCalls, "function", incomplete):
            result = eq.validate_equivalence(self.before, self.equivalent)
        self.assertEqual(result["outcome"], "unknown", result)
        self.assertEqual(result["queries"][-1]["name"], "both_call_closures_return_for_all_inputs")
        self.assertEqual(result["queries"][-1]["result"], "sat")
        self.assertFalse(result["claims"]["all_input_core_equivalence"])

    def test_existing_proof_scope_keeps_machine_and_specification_unproved(self):
        from hepta.hia_proof_contract import proof_result
        result = proof_result(claim="behavior_equivalence", status="proved",
            domain=eq.DOMAIN, subject=self.subject(self.equivalent),
            profile={"id": "source-control-profile", "sha256": "0" * 64},
            installation={"worker_sha256": "1" * 64}, evidence=self.proved)
        self.assertEqual(result["checker"]["method"], eq.METHOD)
        self.assertEqual(result["checker"]["auxiliary_checker_sha256"], self.proved["checker_sha256"])
        self.assertFalse(result["global_safety_proved"])
        self.assertFalse(result["execution_authority_granted"])
        ids = {row["id"] for row in result["unproved_obligations"]}
        self.assertTrue({"core_to_machine_refinement", "baseline_specification_authority"} <= ids)

    def test_actual_smt_result_fits_the_issued_verify_output_schema(self):
        from jsonschema import Draft202012Validator
        from hepta.hia_proof_contract import proof_result
        from hashlib import sha256
        artifact = lambda name, digest: {"id": "fixture:" + name, "sha256": digest,
            "uri": "hia://artifacts/fixture-" + name}
        candidate = artifact("candidate", self.equivalent.sha256)
        baseline = artifact("baseline", self.before.sha256)
        profile = {"id": "fixture:validation", "sha256": "2" * 64}
        subject = {**self.subject(self.equivalent), "base_program": baseline,
            "candidate": candidate, "context": {"id": "fixture:context", "sha256": "3" * 64},
            "target_profile": profile}
        result = proof_result(claim="behavior_equivalence", status="proved", domain=eq.DOMAIN,
            subject=subject, profile=profile, installation={"worker_sha256": "4" * 64,
                "backend_sha256": "5" * 64, "catalog_sha256": "6" * 64}, evidence=self.proved)
        result.update(assumptions_artifact=artifact("assumptions", "7" * 64),
            evidence_artifact=artifact("evidence", sha256(json.dumps(self.proved).encode()).hexdigest()))
        response = {"contract_version": "hepta.hia.agent-native.v1",
            "request_id": "fixture:source-schema", "status": "completed", "result": {
                "candidate": candidate, "subject": {"kind": "core"},
                "verification_receipt": artifact("receipt", "8" * 64),
                "checks": [result], "adopted": False}}
        catalog = json.loads((Path(__file__).resolve().parents[1] /
            "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_text())
        schema = next(t["outputSchema"] for t in catalog["tools"] if t["name"] == "hia_verify")
        Draft202012Validator(schema).validate(response)


class EquivalenceDeclarationTests(unittest.TestCase):
    def test_checker_and_agent_share_the_existing_immutable_declarations(self):
        from hepta import hia_scalar_proof_contract as scope
        from hepta import hia_proof_contract as contract
        for name in ("METHOD", "PROFILE", "CHECKER", "DOMAIN", "PROPERTY"):
            with self.subTest(name=name):
                value = getattr(scope, "SCALAR_CORE_" + name)
                self.assertIs(type(value), str)
                self.assertIs(getattr(eq, name), value)
                self.assertIs(getattr(contract, "SCALAR_CORE_" + name), value)
        self.assertEqual(contract._CHECKERS[eq.METHOD], eq.CHECKER)
        self.assertEqual(contract._PROPERTIES[eq.METHOD], eq.PROPERTY)

    def test_fresh_ordinary_and_selected_discovery_do_not_import_the_smt_encoder(self):
        import subprocess
        import sys
        script = r"""
import importlib.abc, json, pathlib, sys, tempfile
sys.path.insert(0, sys.argv[1])
blocked = {'hepta.hia_scalar_call_equivalence', 'hepta.hia_scalar_call_validation',
           'hepta.hia_translation_validation', 'hepta.hia_agent_macro_policy',
           'hepta.hia_ndu_optimizer'}
class NoEncoder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in blocked:
            raise AssertionError('discovery imported an executable SMT encoder: ' + fullname)
sys.meta_path.insert(0, NoEncoder())
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_scalar_call_execution_scope import PROFILE, scalar_call_execution_scope
from hepta.hia_scalar_proof_contract import SCALAR_CORE_METHOD, SCALAR_CORE_DOMAIN
rows = []
with tempfile.TemporaryDirectory(prefix='eq-declarations-') as temporary:
    for selected in (False, True):
        from contextlib import nullcontext
        with scalar_call_execution_scope(PROFILE) if selected else nullcontext():
            service = HIAAgentService(pathlib.Path(temporary) / str(selected))
            try:
                body = json.loads(service.store.get(service.profile_artifacts['validation'])[0])
                if selected:
                    description = body['scalar_call_core_equivalence']
                    assert description['method'] == SCALAR_CORE_METHOD
                    assert description['domain'] == SCALAR_CORE_DOMAIN
                    assert description['machine_refinement_is_separate'] is True
                else:
                    assert 'scalar_call_core_equivalence' not in body
                rows.append({'selected': selected, 'loaded': sorted(blocked.intersection(sys.modules))})
            finally:
                service.close()
assert all(row['loaded'] == [] for row in rows)
print(json.dumps(rows, sort_keys=True))
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
            str(Path(__file__).resolve().parents[1])], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stderr, b"")
        self.assertEqual(json.loads(result.stdout), [
            {"selected": False, "loaded": []}, {"selected": True, "loaded": []}])

    def test_macro_guidance_and_controller_share_all_existing_scope_declarations(self):
        from hepta import hia_agent_macro_discovery as discovery
        from hepta import hia_agent_macro_policy as controller
        installation = {name + "_sha256": str(index) * 64
                        for index, name in enumerate(("worker", "backend", "catalog"), 1)}
        guidance = discovery.macro_policy_guidance(installation)
        for name in ("STATE_SCHEMA", "COMPARISON_SCHEMA", "PHASES", "ACTIONS"):
            self.assertIs(getattr(discovery, name), getattr(controller, name))
        self.assertEqual(guidance["state_schema"], controller.STATE_SCHEMA)
        self.assertEqual(guidance["comparison_schema"], controller.COMPARISON_SCHEMA)
        self.assertEqual(guidance["macro_actions"], sorted(controller.ACTIONS))
        self.assertEqual(guidance["cost_phases"], sorted(controller.PHASES))
        self.assertEqual(guidance["installation"], installation)
        self.assertIsNot(guidance["installation"], installation)
        self.assertFalse(guidance["execution_authorized"])
        self.assertFalse(guidance["implicit_compiler_optimization"])

    def test_relocated_declaration_bytes_still_rebind_every_consumed_proof(self):
        from hashlib import sha256
        from hepta import hia_scalar_proof_contract as scope
        baseline, _ = programs()
        proof = eq.validate_equivalence(baseline, baseline)
        self.assertEqual(proof["outcome"], "proved", proof)
        subject = {"kind": "core", "base_program": {"id": "base", "sha256": baseline.sha256},
                   "base_core_sha256": baseline.sha256, "candidate_core_sha256": baseline.sha256}
        path = Path(scope.__file__)
        raw = path.read_bytes()
        self.assertEqual(proof["source_identity"]["call_encoder"][path.name], sha256(raw).hexdigest())
        self.assertEqual(eq.consume("proved", subject, proof), eq.METHOD)
        original = Path.read_bytes
        reads = []
        def changed(file):
            data = original(file)
            if file == path:
                reads.append(str(file))
                return data + b"\n# changed declaration source\n"
            return data
        with patch.object(Path, "read_bytes", changed):
            with self.assertRaisesRegex(AgentRejected, "checker source differs"):
                eq.consume("proved", subject, proof)
        self.assertTrue(reads)

    def test_declaration_only_discovery_does_not_relax_explicit_selection_rejection(self):
        from hepta.hia_scalar_call_execution_scope import scalar_call_execution_scope
        for key in ("HEPTA_HIA_JSON_WIRE_MANIFEST", "HEPTA_HIA_AGENT_BINARY64_MANIFEST",
                    "HEPTA_HIA_CORE_LOWERING_MANIFEST"):
            with self.subTest(key=key), patch.dict(os.environ, {key: "/not-an-installed-selection"}):
                with self.assertRaisesRegex(ValueError,
                        "scalar-call execution requires the unselected reference checker and direct producer"):
                    with scalar_call_execution_scope(EXECUTION_PROFILE):
                        self.fail("invalid explicit selection entered the service scope")

if __name__ == "__main__":
    unittest.main()
