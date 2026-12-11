"""Actual Core equivalence results retain the original publication deadline.

Only the clock and named I/O completion boundaries are controlled. Canonical
identity, finite-domain proof/refutation, artifacts, SQL and selected HIA journal
execution are real. The inherited compiler fixture is development-only unless
the original matching-source cold report is explicitly selected.
"""
from __future__ import annotations

from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from hepta import hia_agent_service as service_module
from hepta.hia_agent_journal_native import JournalSession
from hepta.hia_agent_store import AgentRejected
from hepta.hia_proof_contract import INDEPENDENT_MACHINE_METHODS
from tests import test_hia_agent_proof_publication as publication
from tests import test_hia_agent_selfhost_shared as shared
from tools.hia_agent_native_qualification import add_program, exhaustive_u8_workload


class EquivalencePublicationGuardTests(unittest.TestCase):
    def setUp(self):
        self.owner = object.__new__(service_module.HIAAgentService)

    def test_unknown_unsupported_and_admission_do_not_require_a_new_budget(self):
        checks = [
            {"claim": "behavior_equivalence", "status": status,
             "checker": {"method": "context_budget_exhausted"}}
            for status in ("unknown", "unsupported")]
        checks.append({"claim": "core_admission", "status": "proved",
                       "checker": {"method": "core_admission"}})
        with patch.object(self.owner, "_remaining_ms", side_effect=AssertionError("unexpected clock read")):
            self.owner._check_machine_proof_deadline(None, checks)

    def test_both_equivalence_conclusions_are_covered_at_the_deadline(self):
        for status in ("proved", "refuted"):
            checks = [{"claim": "behavior_equivalence", "status": status,
                       "checker": {"method": "finite_domain"}}]
            with self.subTest(status=status), patch.object(self.owner, "_remaining_ms", return_value=0):
                with self.assertRaises(AgentRejected) as caught:
                    self.owner._check_machine_proof_deadline(None, checks)
                self.assertEqual(caught.exception.code, "E_HIA_BUDGET")
            with patch.object(self.owner, "_remaining_ms", return_value=1):
                self.owner._check_machine_proof_deadline(None, checks)

    def test_original_machine_proof_error_is_preserved(self):
        for method in sorted(INDEPENDENT_MACHINE_METHODS):
            checks = [{"claim": "lowering_refinement", "status": "proved",
                       "checker": {"method": method}}]
            with self.subTest(method=method), patch.object(self.owner, "_remaining_ms", return_value=0):
                with self.assertRaises(AgentRejected) as caught:
                    self.owner._check_machine_proof_deadline(None, checks)
                self.assertEqual(caught.exception.code, "E_HIA_BUDGET")
                self.assertIn("retaining or publishing machine proof", str(caught.exception))


class EquivalencePublicationNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        publication.ProofPublicationNativeTests.setUpClass.__func__(cls)

    # Reuse only fixture utilities; do not inherit or recount its 13 test IDs.
    setUp = publication.ProofPublicationNativeTests.setUp
    selected = publication.ProofPublicationNativeTests.selected
    request_row = publication.ProofPublicationNativeTests.request_row
    costs = publication.ProofPublicationNativeTests.costs
    publication_rows = publication.ProofPublicationNativeTests.publication_rows
    prepare = publication.ProofPublicationNativeTests.prepare
    proof_arguments = publication.ProofPublicationNativeTests.proof_arguments
    inputs = publication.ProofPublicationNativeTests.inputs

    def arguments(self, case):
        self.session.freeze(exhaustive_u8_workload())
        document = shared.scalar_program()
        baseline = self.session.import_program(document)
        candidate = baseline
        if case == "refuted":
            document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] += 1
            candidate = self.session.import_program(document)
        elif case == "finite_proved":
            document = add_program(optimized=True)
            document["schema"] = "hepta.hia.program.v8"
            candidate = self.session.import_program(document)
        else:
            self.assertEqual(case, "proved")
        return self.session.arguments(candidate=candidate, base_program=baseline,
            validation_profile=self.session.profiles["validation"],
            subject={"kind": "core"}, claims=["behavior_equivalence"])

    def clock(self, arguments):
        context = self.service._context(arguments["context"])
        row = self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?",
                                           (arguments["context"]["id"],)).fetchone()
        created = int(row["created_ns"])
        return [created + 1_000_000], created + context["budget"]["max_total_wall_ms"] * 1_000_000

    def assert_late(self, phase):
        for native in (False, True):
            for status in ("proved", "refuted"):
                with self.subTest(native=native, status=status, phase=phase):
                    arguments = self.arguments(status)
                    now, deadline = self.clock(arguments)
                    artifacts, conclusions, finishes, completed_phases = {}, [], [], []
                    put = self.service.store.json
                    validate = service_module.validate
                    prepare = self.service._prepare_proof_publication
                    equivalence = self.service._behavior_equivalence
                    finish = JournalSession.finish

                    def complete(name):
                        completed_phases.append(name)
                        if name == phase:
                            now[0] = deadline + 1_000_000

                    def retained(value, kind, *rest, **kwargs):
                        ref = put(value, kind, *rest, **kwargs)
                        if kind in {"verification-assumptions", "verification-evidence", "verification-receipt"}:
                            artifacts[kind] = (deepcopy(value), deepcopy(ref))
                            complete(kind)
                        return ref

                    def validated(value, schema, label="arguments"):
                        result = validate(value, schema, label)
                        if label == "result":
                            complete("output-schema")
                        return result

                    def prepared(*args):
                        result = prepare(*args)
                        self.assertIsNone(result)
                        complete("publication-preparation")
                        return result

                    def checked(*args):
                        result = equivalence(*args)
                        conclusions.append(deepcopy(result))
                        return result

                    def finished(session, response):
                        finishes.append(None if response is None else response["status"])
                        return finish(session, response)

                    with (self.selected(native),
                          patch.object(service_module.time, "time_ns", side_effect=lambda: now[0]),
                          patch.object(self.service.store, "json", side_effect=retained),
                          patch.object(service_module, "validate", side_effect=validated),
                          patch.object(self.service, "_prepare_proof_publication", side_effect=prepared),
                          patch.object(self.service, "_behavior_equivalence", side_effect=checked),
                          patch.object(self.service, "_retain_proof_publication",
                                       side_effect=AssertionError("Core equivalence created a machine association")),
                          patch.object(JournalSession, "finish", finished)):
                        response = self.client.call("hia_verify", arguments, expected_status="rejected")
                        self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
                        self.assertEqual(finishes, ["rejected"] if native else [])
                        self.assertIn(phase, completed_phases)
                        self.assertEqual([value[0] for value in conclusions], [status])
                        self.assertEqual(set(artifacts), {"verification-assumptions",
                            "verification-evidence", "verification-receipt"})
                        for kind, (value, ref) in artifacts.items():
                            self.assertEqual(self.service.store.get_json(ref, kind=kind)[0], value)
                        record = artifacts["verification-receipt"][0]
                        self.assertEqual(record["context"], arguments["context"])
                        self.assertEqual(record["candidate"], arguments["candidate"])
                        self.assertEqual(record["base_program"], arguments["base_program"])
                        self.assertEqual(record["checks"][0]["status"], status)
                        self.assertEqual(self.publication_rows(), [])
                        self.assertEqual(self.request_row(arguments)["state"], "completed")
                        self.assertEqual(json.loads(self.request_row(arguments)["response"]), response)
                        self.assertEqual(len(self.costs(arguments)), 1)
                        with patch.object(self.service, "_hia_verify",
                                          side_effect=AssertionError("rejection replay recomputed verification")):
                            self.assertEqual(self.client.call("hia_verify", arguments,
                                expected_status="rejected"), response)
                        self.assertEqual(len(self.costs(arguments)), 1)
                        self.assertEqual([state for state in finishes if state is not None],
                                         ["rejected"] if native else [])

    def test_assumption_retention_cannot_publish_a_late_equivalence(self):
        self.assert_late("verification-assumptions")

    def test_evidence_retention_cannot_publish_a_late_equivalence(self):
        self.assert_late("verification-evidence")

    def test_receipt_retention_cannot_publish_a_late_equivalence(self):
        self.assert_late("verification-receipt")

    def test_output_validation_cannot_publish_a_late_equivalence(self):
        self.assert_late("output-schema")

    def test_publication_preparation_cannot_publish_a_late_equivalence(self):
        self.assert_late("publication-preparation")

    def test_actual_timely_identity_finite_proof_and_refutation_complete(self):
        for native in (False, True):
            for case in ("proved", "finite_proved", "refuted"):
                with self.subTest(native=native, case=case):
                    arguments = self.arguments(case)
                    now, _ = self.clock(arguments)
                    with self.selected(native), patch.object(service_module.time, "time_ns", side_effect=lambda: now[0]):
                        response = self.client.call("hia_verify", arguments)
                    check = response["result"]["checks"][0]
                    self.assertEqual(check["status"], "refuted" if case == "refuted" else "proved")
                    self.assertEqual(check["checker"]["method"],
                                     "canonical_core_identity" if case == "proved" else "finite_domain")
                    self.assertEqual(json.loads(self.request_row(arguments)["response"]), response)
                    self.assertEqual(len(self.costs(arguments)), 1)
                    self.assertEqual(self.publication_rows(), [])

    def test_actual_budget_unknown_stays_unknown_after_retention(self):
        for native in (False, True):
            with self.subTest(native=native):
                arguments = self.arguments("proved")
                now, deadline = self.clock(arguments)
                program = self.service._program
                reads = []

                def decoded(ref):
                    result = program(ref)
                    reads.append(ref)
                    if len(reads) == 2:
                        now[0] = deadline + 1_000_000
                    return result

                with (self.selected(native),
                      patch.object(service_module.time, "time_ns", side_effect=lambda: now[0]),
                      patch.object(self.service, "_program", side_effect=decoded)):
                    response = self.client.call("hia_verify", arguments)
                self.assertEqual(len(reads), 2)
                check = response["result"]["checks"][0]
                self.assertEqual(check["status"], "unknown")
                self.assertEqual(check["checker"]["method"], "context_budget_exhausted")
                evidence = self.service.store.get_json(check["evidence_artifact"], kind="verification-evidence")[0]
                self.assertFalse(evidence["deadline_met"])
                self.assertEqual(json.loads(self.request_row(arguments)["response"]), response)
                self.assertEqual(len(self.costs(arguments)), 1)
                self.assertEqual(self.publication_rows(), [])

    def test_late_actual_machine_preparation_keeps_the_original_budget_rejection(self):
        candidate, emitted = self.inputs()
        for native in (False, True):
            with self.subTest(native=native):
                arguments = self.proof_arguments(candidate, emitted)
                now, deadline = self.clock(arguments)
                prepare = self.service._prepare_proof_publication
                finish = JournalSession.finish
                preparations, finishes = [], []

                def delayed(*args):
                    result = prepare(*args)
                    self.assertIsInstance(result, bytes)
                    preparations.append(result)
                    now[0] = deadline + 1_000_000
                    return result

                def finished(session, response):
                    finishes.append(None if response is None else response["status"])
                    return finish(session, response)

                with (self.selected(native),
                      patch.object(service_module.time, "time_ns", side_effect=lambda: now[0]),
                      patch.object(self.service, "_prepare_proof_publication", side_effect=delayed),
                      patch.object(self.service, "_retain_proof_publication",
                                   side_effect=AssertionError("late preparation entered success transaction")),
                      patch.object(JournalSession, "finish", finished)):
                    response = self.client.call("hia_verify", arguments, expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
                self.assertEqual(len(preparations), 1)
                self.assertEqual(finishes, ["rejected"] if native else [])
                self.assertEqual(self.publication_rows(), [])
                self.assertEqual(json.loads(self.request_row(arguments)["response"]), response)
                self.assertEqual(len(self.costs(arguments)), 1)

    def test_interrupted_budget_rejection_cannot_finalize_the_old_success(self):
        for native in (False, True):
            for status in ("proved", "refuted"):
                with self.subTest(native=native, status=status):
                    arguments = self.arguments(status)
                    now, deadline = self.clock(arguments)
                    prepare = self.service._prepare_proof_publication
                    errors, decided, finishes = [], [], []
                    finish = JournalSession.finish

                    def delayed(request, response):
                        result = prepare(request, response)
                        self.assertIsNone(result)
                        decided.append(response["result"]["checks"][0]["status"])
                        now[0] = deadline + 1_000_000
                        return result

                    def interrupted(request_id, error):
                        self.assertIsInstance(error, AgentRejected)
                        errors.append(error.code)
                        raise KeyboardInterrupt("controlled interruption while constructing budget rejection")

                    def finished(session, response):
                        finishes.append(None if response is None else response["status"])
                        return finish(session, response)

                    with (self.selected(native),
                          patch.object(service_module.time, "time_ns", side_effect=lambda: now[0])):
                        with (patch.object(self.service, "_prepare_proof_publication", side_effect=delayed),
                              patch.object(self.service, "_error", side_effect=interrupted),
                              patch.object(JournalSession, "finish", finished),
                              self.assertRaises(KeyboardInterrupt)):
                            self.client.call("hia_verify", arguments)
                        self.assertEqual(errors, ["E_HIA_BUDGET"])
                        self.assertEqual(decided, [status])
                        self.assertEqual(finishes, [])
                        self.assertFalse(self.service.store.db.in_transaction)
                        self.assertEqual(self.publication_rows(), [])
                        self.assertEqual(self.costs(arguments), [])
                        original = tuple(self.request_row(arguments))
                        self.assertEqual(self.request_row(arguments)["state"], "running")
                        self.assertIsNone(self.request_row(arguments)["response"])
                        with patch.object(self.service, "_hia_verify",
                                          side_effect=AssertionError("unknown original request reexecuted")):
                            observed = self.client.call("hia_verify", arguments, expected_status="rejected")
                        self.assertEqual(observed["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
                        self.assertEqual(tuple(self.request_row(arguments)), original)
                        self.assertTrue(all(row["status"] != "completed" for row in self.costs(arguments)))


if __name__ == "__main__":
    unittest.main()
