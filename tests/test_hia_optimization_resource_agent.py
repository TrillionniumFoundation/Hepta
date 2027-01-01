"""Modern resource proofs through actual Agent storage and receipt consumers.

Corrupt private records model producer/storage mistakes, not write authority
available to an ordinary artifact client.
"""
from copy import deepcopy
import importlib.util
import unittest
from unittest.mock import patch

from hepta.hia_agent_store import AgentRejected
from hepta.hia_optimization import RESOURCE_V89_PROFILE, SCALAR_CFG_PROFILE, fold_constants
from tests.test_hia_optimization_scalar_cfg import affine
from hepta.hia_optimization_models import word_model_obligation_names
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_optimization_v89 import equivalent_literal
from tests.test_hia_returned_loan_interfaces import choose_loan
from tests.test_hia_returned_loans import loan_program
from tools.hia_word_memory_cases import owned_program


@unittest.skipUnless(importlib.util.find_spec("z3"), "pinned Z3 is required")
class ModernResourceAgentTests(AgentToolCase):
    def prove(self, document, *, function, arguments):
        workload = {"schema": "hepta.hia.agent.workload.v1",
                    "cases": [{"function": function, "arguments": arguments}],
                    "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(workload)
        base = self.session.import_program(document)
        candidate = self.session.import_program(equivalent_literal(document))
        result = self.session.verify(candidate, base=base, claims=["behavior_equivalence"])
        check = result["checks"][0]
        self.assertEqual(check["status"], "proved", check)
        self.assertEqual(check["checker"]["method"], "compositional_scalar_effect")
        self.assertEqual(check["checker"]["solver"]["version"], "4.15.4")
        self.assertIn("v8/v9", check["domain"])
        structural = next(row["statement"] for row in check["assumptions"]
                          if row["id"] == "structural_correspondence")
        self.assertIn("formal returned-loan origins", structural)
        self.assertIn("closed ordered resource/call", structural)
        self.assertTrue({"resource_model_implementation", "resource_cfg_termination",
                         "vm_tick_preservation", "core_to_machine_refinement",
                         "whole_language_soundness"} <=
                        {row["id"] for row in check["unproved_obligations"]})
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(evidence["profile"], RESOURCE_V89_PROFILE)
        self.assertEqual(evidence["candidate_sha256"], candidate["sha256"])
        self.assertEqual(evidence["base_sha256"], base["sha256"])
        self.assertNotEqual(candidate["sha256"], base["sha256"])
        self.assertTrue(evidence["claims"]["returned_loan_contracts_preserved"])
        self.assertFalse(evidence["claims"]["backend_refinement_proved"])
        self.assertFalse(check["execution_authority_granted"])
        self.assertFalse(check["global_safety_proved"])
        self.service._verification(result["verification_receipt"], self.session.context, candidate)
        return result, candidate, evidence

    def reject_evidence(self, result, candidate, evidence):
        record = self.session.read_json(result["verification_receipt"])
        record["checks"][0]["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
        receipt = self.service.store.json(record, "verification-receipt")
        with self.assertRaises(AgentRejected) as caught:
            self.service._verification(receipt, self.session.context, candidate)
        self.assertEqual(caught.exception.code, "E_HIA_PROOF_SCOPE")

    def test_returned_read_and_mutable_recursive_loans_are_consumed(self):
        for mode in ("read", "mut"):
            document = loan_program(mode, "recursive")
            _result, _candidate, evidence = self.prove(
                document, function=document["exports"][0], arguments=[3, 253])
            contracts = evidence["resource_model"]["returned_loan_contracts"]
            self.assertTrue(any(any(origin is not None for origin in row["return_loans"])
                                for row in contracts))
            self.assertEqual(evidence["model_obligations"], [])

    def test_word_evidence_and_its_discovery_keep_the_separate_scope(self):
        _result, _candidate, evidence = self.prove(
            owned_program(), function="load_le", arguments=[17, 1, 42, 8])
        self.assertEqual([row["model"] for row in evidence["model_obligations"]],
                         word_model_obligation_names(evidence["resource_model"]["word_operations"]))
        self.assertEqual(len(evidence["model_obligations"]), 7)
        guide = self.session.read(self.session.manifest["resources"]["resource_cfg_optimization_guide"]).decode()
        self.assertIn(RESOURCE_V89_PROFILE, guide)
        self.assertIn("backend_refinement_proved", guide)
        registry = self.session.read_json(self.session.manifest["resources"]["language_registry"])
        self.assertIn(RESOURCE_V89_PROFILE, str(registry))
        described = self.service.call("hia_describe", {"section": "language"})
        self.assertIn(self.service.resources["resource_cfg_optimization_guide"],
                      described["result"]["resources"])

    def test_missing_renamed_unknown_queries_and_escalated_claims_are_rejected(self):
        result, candidate, evidence = self.prove(
            owned_program(), function="store_be", arguments=[17, 1, 42, 8])
        changes = []
        missing = deepcopy(evidence)
        missing["model_obligations"].pop()
        changes.append(missing)
        renamed = deepcopy(evidence)
        renamed["model_obligations"][0]["model"] = "unrelated-model"
        changes.append(renamed)
        unknown = deepcopy(evidence)
        unknown["model_obligations"][0]["result"] = "unknown"
        changes.append(unknown)
        unbounded = deepcopy(evidence)
        unbounded["domain"] = "all Core and native executions without premises"
        changes.append(unbounded)
        for claim in ("backend_refinement_proved", "native_execution_qualified",
                      "whole_language_soundness_proved", "resource_operation_rewrites_proved",
                      "termination_proved"):
            escalated = deepcopy(evidence)
            escalated["claims"][claim] = True
            changes.append(escalated)
        for changed in changes:
            with self.subTest(change=changes.index(changed)):
                self.reject_evidence(result, candidate, changed)

    def test_self_consistent_forged_origin_is_rebound_to_actual_core(self):
        result, candidate, evidence = self.prove(choose_loan(), function="entrypoint", arguments=[])
        changed = deepcopy(evidence)
        for model in (changed["resource_model"],
                      changed["core_profile_selection"]["base"]["resource_model"],
                      changed["core_profile_selection"]["candidate"]["resource_model"]):
            model["returned_loan_contracts"][1]["return_loans"] = ["right"]
        self.reject_evidence(result, candidate, changed)

    def test_self_consistent_erased_word_model_is_rebound_to_actual_core(self):
        result, candidate, evidence = self.prove(
            owned_program(), function="load_be", arguments=[17, 1, 42, 8])
        changed = deepcopy(evidence)
        for model in (changed["resource_model"],
                      changed["core_profile_selection"]["base"]["resource_model"],
                      changed["core_profile_selection"]["candidate"]["resource_model"]):
            for operation in model["word_operations"]:
                del model["barriers"][operation]
            model["word_operations"] = []
        changed["model_obligations"] = []
        changed["claims"]["word_memory_model_relations_checked"] = False
        self.reject_evidence(result, candidate, changed)


    def _deadline_cases(self):
        document = affine(8)
        yield ("canonical-v8", document, deepcopy(document), "calculate", [0],
               "proved", "canonical_core_identity", None)
        for label, version, typ, outcome in (
                ("finite-v9-proved", 9, "u8", "proved"),
                ("finite-v9-refuted", 9, "u8", "refuted"),
                ("scalar-v8-proved", 8, "u32", "proved"),
                ("scalar-v9-refuted", 9, "u32", "refuted")):
            document = affine(version, typ)
            changed = fold_constants(document)[0].as_dict()
            if outcome == "refuted":
                product = next(op for op in changed["functions"][0]["blocks"][0]["ops"]
                               if op["out"][0]["name"] == "product")
                self.assertEqual(product["op"], "const")
                product["attrs"]["value"] += 1
            method = "finite_domain" if typ == "u8" else "compositional_scalar_effect"
            yield (label, document, changed, "calculate", [0], outcome, method,
                   SCALAR_CFG_PROFILE if method == "compositional_scalar_effect" else None)
        document = loan_program("read", "recursive")
        yield ("returned-loan-v8", document, equivalent_literal(document),
               document["exports"][0], [3, 253], "proved",
               "compositional_scalar_effect", RESOURCE_V89_PROFILE)
        document = owned_program()
        yield ("word-resource-v9", document, equivalent_literal(document),
               "load_le", [17, 1, 42, 8], "proved",
               "compositional_scalar_effect", RESOURCE_V89_PROFILE)

    def _prepare_deadline_case(self, case):
        _label, document, changed, function, arguments, _outcome, _method, _profile = case
        self.session.freeze({"schema": "hepta.hia.agent.workload.v1",
            "cases": [{"function": function, "arguments": arguments}],
            "warmup_iterations": 0, "repetitions": 1})
        return self.session.import_program(document), self.session.import_program(changed)

    def _deadline_arguments(self, base, candidate):
        return self.session.arguments(candidate=candidate, base_program=base,
            validation_profile=self.session.profiles["validation"],
            claims=["behavior_equivalence"], subject={"kind": "core"})

    def _assert_actual_deadline_evidence(self, evidence, case, base, candidate):
        _label, _document, _changed, _function, _arguments, outcome, method, profile = case
        binding = evidence["proof_binding"]
        self.assertEqual(binding["status"], outcome)
        self.assertEqual(binding["checker"]["method"], method)
        self.assertFalse(binding["execution_authority_granted"])
        self.assertFalse(binding["global_safety_proved"])
        self.assertEqual(binding["subject"]["base_core_sha256"], base["sha256"])
        self.assertEqual(binding["subject"]["candidate_core_sha256"], candidate["sha256"])
        if method != "finite_domain" or outcome == "proved":
            self.assertEqual(evidence["base_sha256"], base["sha256"])
            self.assertEqual(evidence["candidate_sha256"], candidate["sha256"])
        if method == "canonical_core_identity":
            self.assertEqual(base["sha256"], candidate["sha256"])
            self.assertIs(evidence["all_inputs"], True)
        elif method == "finite_domain":
            self.assertEqual(evidence["complete"], outcome == "proved")
            if outcome == "proved":
                self.assertEqual(evidence["checked"], evidence["required"])
            else:
                self.assertIsInstance(evidence["counterexample"], dict)
        else:
            self.assertEqual(evidence["profile"], profile)
            self.assertEqual(evidence["status"], "verified" if outcome == "proved" else "rejected")
            self.assertEqual(evidence["solver"]["version"], "4.15.4")
            self.assertTrue(evidence["obligations"])
            if outcome == "proved":
                self.assertTrue(all(row["result"] == "unsat"
                    for row in evidence["obligations"] + evidence["model_obligations"]))
            else:
                self.assertTrue(any(row["result"] == "sat" and "counterexample" in row
                                    for row in evidence["obligations"]))

    def test_behavior_publication_deadline_follows_complete_artifact_storage(self):
        stages = ("verification-assumptions", "verification-evidence", "verification-receipt")
        for case in self._deadline_cases():
            base, candidate = self._prepare_deadline_case(case)
            for stage in stages:
                for remaining in (1, 0, -1):
                    with self.subTest(case=case[0], stage=stage, remaining=remaining):
                        clock, retained = {"remaining": 60000}, []
                        original_json = self.service.store.json

                        def publish(value, kind, metadata=None):
                            reference = original_json(value, kind, metadata)
                            if kind in stages:
                                retained.append((kind, reference, deepcopy(value)))
                            if kind == stage:
                                clock["remaining"] = remaining
                            return reference

                        arguments = self._deadline_arguments(base, candidate)
                        with patch.object(self.service, "_remaining_ms",
                                          side_effect=lambda _context: clock["remaining"]), \
                             patch.object(self.service.store, "json", side_effect=publish), \
                             patch("hepta.hia_agent_runner.run_native_batch",
                                   side_effect=AssertionError("behavior proof executed native code")):
                            if remaining > 0:
                                response = self.client.call("hia_verify", arguments)
                                self.assertEqual(response["status"], "completed", response)
                                self.assertEqual(response["result"]["checks"][0]["status"], case[5])
                            else:
                                response = self.reject("hia_verify", arguments)
                                self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
                                self.assertIn("behavior-equivalence receipt serialization",
                                              response["error"]["message"])
                        self.assertEqual([kind for kind, _reference, _value in retained], list(stages))
                        self._assert_actual_deadline_evidence(retained[1][2], case, base, candidate)
                        reference, record = retained[-1][1:]
                        self.assertEqual(self.service.store.get_json(
                            reference, kind="verification-receipt")[0], record)
                        self.assertEqual(record["checks"][0]["status"], case[5])
                        self.assertEqual(clock["remaining"], remaining)
                        if remaining <= 0:
                            self.assertEqual(response["error"]["details_artifact"], reference)
                            with patch.object(self.service, "_remaining_ms", return_value=remaining):
                                with self.assertRaises(AgentRejected) as caught:
                                    self.service._verification(reference, self.session.context, candidate)
                            self.assertEqual(caught.exception.code, "E_HIA_BUDGET")

    def test_retained_behavior_scope_sealing_obeys_the_original_context_deadline(self):
        import hepta.hia_agent_service as service_module
        original_result = service_module.proof_result
        for case in self._deadline_cases():
            base, candidate = self._prepare_deadline_case(case)
            result = self.client.result("hia_verify", self._deadline_arguments(base, candidate))
            self.assertEqual(result["checks"][0]["status"], case[5])
            for remaining in (1, 0, -1):
                with self.subTest(case=case[0], remaining=remaining):
                    clock, scopes = {"remaining": 60000}, []

                    def seal(**arguments):
                        scoped = original_result(**arguments)
                        if scoped["claim"] == "behavior_equivalence":
                            scopes.append(deepcopy(scoped))
                            clock["remaining"] = remaining
                        return scoped

                    with patch.object(self.service, "_remaining_ms",
                                      side_effect=lambda _context: clock["remaining"]), \
                         patch.object(service_module, "proof_result", side_effect=seal), \
                         patch("hepta.hia_agent_runner.run_native_batch",
                               side_effect=AssertionError("behavior receipt consumption executed native code")):
                        if remaining > 0:
                            record = self.service._verification(
                                result["verification_receipt"], self.session.context, candidate)
                            self.assertEqual(record["checks"][0]["status"], case[5])
                        else:
                            with self.assertRaises(AgentRejected) as caught:
                                self.service._verification(
                                    result["verification_receipt"], self.session.context, candidate)
                            self.assertEqual(caught.exception.code, "E_HIA_BUDGET")
                            self.assertIn("retained behavior-equivalence", str(caught.exception))
                            self.assertEqual(caught.exception.details_artifact, result["verification_receipt"])
                    self.assertEqual(len(scopes), 1)
                    self.assertEqual(scopes[0]["checker"]["method"], case[6])
                    self.assertEqual(clock["remaining"], remaining)

    def test_cached_behavior_result_rechecks_after_complete_replay_binding(self):
        for case in self._deadline_cases():
            base, candidate = self._prepare_deadline_case(case)
            arguments = self._deadline_arguments(base, candidate)
            original_response = self.client.call("hia_verify", arguments)
            self.assertEqual(original_response["result"]["checks"][0]["status"], case[5])
            original_verification = self.service._verification
            original_fields = self.service._selected_proof_fields
            for remaining in (1, 0, -1):
                with self.subTest(case=case[0], remaining=remaining):
                    clock, consumed, fields = {"remaining": 60000}, [], []

                    def consume(*args, **kwargs):
                        record = original_verification(*args, **kwargs)
                        consumed.append(record)
                        return record

                    def select_fields():
                        selected = original_fields()
                        if consumed:
                            fields.append(deepcopy(selected))
                            clock["remaining"] = remaining
                        return selected

                    with patch.object(self.service, "_remaining_ms",
                                      side_effect=lambda _context: clock["remaining"]), \
                         patch.object(self.service, "_verification", side_effect=consume), \
                         patch.object(self.service, "_selected_proof_fields", side_effect=select_fields), \
                         patch("hepta.hia_agent_runner.run_native_batch",
                               side_effect=AssertionError("cached behavior proof executed native code")):
                        if remaining > 0:
                            self.assertEqual(self.client.call("hia_verify", arguments), original_response)
                        else:
                            response = self.reject("hia_verify", arguments)
                            self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
                            self.assertIn("behavior-equivalence proof replay", response["error"]["message"])
                            self.assertEqual(response["error"]["details_artifact"],
                                              original_response["result"]["verification_receipt"])
                    self.assertEqual(len(consumed), 1)
                    self.assertEqual(len(fields), 1)
                    self.assertEqual(clock["remaining"], remaining)

    def test_late_unknown_behavior_evidence_remains_diagnostic(self):
        document = affine(9)
        changed = deepcopy(document)
        changed["module"] += "_different"
        case = ("unknown-skeleton", document, changed, "calculate", [0],
                "unknown", None, None)
        base, candidate = self._prepare_deadline_case(case)
        original_json = self.service.store.json
        clock, receipts = {"remaining": 60000}, []

        def publish(value, kind, metadata=None):
            reference = original_json(value, kind, metadata)
            if kind == "verification-receipt":
                receipts.append((reference, deepcopy(value)))
                clock["remaining"] = 0
            return reference

        with patch.object(self.service, "_remaining_ms", side_effect=lambda _context: clock["remaining"]), \
             patch.object(self.service.store, "json", side_effect=publish):
            response = self.client.call("hia_verify", self._deadline_arguments(base, candidate))
            self.assertEqual(response["status"], "completed", response)
            check = response["result"]["checks"][0]
            self.assertEqual(check["status"], "unknown")
            self.assertFalse(check["execution_authority_granted"])
            self.assertFalse(check["global_safety_proved"])
            retained = self.service._verification(
                response["result"]["verification_receipt"], self.session.context, candidate)
            self.assertEqual(retained["checks"][0]["status"], "unknown")
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0][1]["checks"][0]["status"], "unknown")
        self.assertEqual(clock["remaining"], 0)



if __name__ == "__main__":
    unittest.main()
