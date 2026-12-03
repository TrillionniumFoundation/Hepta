"""Finite cell wiring/refusal controls only; no model or native MCP is run.

The explicit fake backend/provider below test orchestration and preservation
of original budget/identity state. Their receipts cannot qualify a real cell.
Actual MCP transports, installed parent and native NDU remain separate gates.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_cell as cell
from tools import hia_maintenance_strategy as strategy
from tools.hia_maintenance_evidence import CellJournal, Evidence, encoded


def digest(value):
    return sha256(encoded(value)).hexdigest()


def task():
    variants = []
    for n, ident in enumerate(cell.VARIANTS):
        params = [{"name": "a", "type": "u32"}, {"name": "z", "type": "u32"}]
        ast = {"schema": "hepta.hia.program.v1", "module": "cell_fixture_" + str(n), "functions": [
            {"name": "calculate", "params": params, "returns": ["u32"], "effects": ["trap"],
             "entry": "entry", "blocks": [{"id": "entry", "params": deepcopy(params), "ops": [
                 {"op": "int.add.wrap", "args": ["a", "z"], "out": [{"name": "v", "type": "u32"}],
                  "attrs": {}}], "term": {"op": "ret", "values": ["v"]}}]}]}
        variants.append({"id": ident, "ast": ast, "ast_sha256": digest(ast)})
    return {"id": "cell_fixture.0", "instruction": "fixture only", "specification": "unsigned wrap sum",
        "baseline_assembly": "retain", "export_abi": {"function": "calculate", "params": ["u32", "u32"], "returns": ["u32"]},
        "public_workload": {"schema": "hepta.hia.agent.workload.v1", "cases": [
            {"function": "calculate", "arguments": [1, 2], "expected": {"status": "returned", "values": [3]}}],
            "warmup_iterations": 0, "repetitions": 1},
        "admissible_edit_domain": {"schema": "hepta.hia.maintenance-finite-core-domain.v3", "variants": variants},
        "objective": {"future_workload_batches": 1, "transition_forecast_ns": 1,
                      "uncertainty_forecast_ns": 0, "recovery_forecast_ns": 1, "load_check_forecast_ns": 1},
        "provenance": "test fixture; not an authored or historical maintenance task"}


def built(ident):
    raw = ("FIXTURE_NOT_MACHINE_CODE:" + ident).encode()
    image = {"sha256": sha256(raw).hexdigest(), "bytes": str(len(raw)), "kind": "fixture"}
    return {"variant_id": ident, "candidate": {"sha256": digest(ident)},
        "emitted": {"native_artifact": image}, "final_sha256": image["sha256"], "final_bytes": len(raw),
        "evaluation": {"candidate_ns": 100 if ident == "retain" else 20,
                       "measurements": {"fixture": True, "variant_id": ident},
                       "result": {"evaluation_receipt": {"fixture": True}}}}


class FixtureProvider:
    def __init__(self, answers):
        self.answers = list(answers); self.calls = []

    def invoke(self, request, evidence, output, **allowance):
        self.calls.append({"request": deepcopy(request), "allowance": deepcopy(allowance)})
        value = self.answers[len(self.calls) - 1]
        if isinstance(value, BaseException): raise value
        base = {"status": "completed", "provider_process_and_usage_settled": True,
                "within_original_remaining_allowance": True, "charged_model_tokens": 10,
                "usage": {"input_tokens": 6, "cached_input_tokens": 2, "cache_write_input_tokens": 1,
                          "output_tokens": 2, "reasoning_output_tokens": 1},
                "recoverable_content_rejection": False, "answer": {"assembly": value, "reason": "fixture"},
                "fixture_only_not_a_real_provider": True}
        if type(value) is dict: base.update(value)
        return base


class FixtureBackend:
    created = []
    initialize_error = None
    cleanup_error = None
    clock = None
    proposal_errors = {}

    def __init__(self, admission, journal, *, root, cell_id, public):
        self.journal, self.evidence, self.public = journal, journal.evidence, public
        self.native_work_ns = 0
        self.native_outcomes_complete = True
        self.mcp = SimpleNamespace(transport=object(), pending=None, wire_calls=0)
        self.baseline = built("retain")
        self.initial_adoption = {"fixture": True, "response": {"result": {
            "previous": {"generation": "0", "epoch": "0"}, "current": {"generation": "1", "epoch": "1"}}}}
        self.accepted, self.attempted, self.adopted, self.loaded_ids = [], [], [], []
        self.closed = False
        self.__class__.created.append(self)

    def initialize(self):
        if self.initialize_error is not None:
            self.mcp.pending = {"tool": "hia_adopt", "arguments": {"request_key": "original-key", "body": "exact"}}
            if self.clock is not None: self.clock[0] = self.journal.deadline_ns + 1
            raise self.initialize_error
        return deepcopy(self.baseline)

    def phase(self, name, label, operation): return self.journal.run(name, label, operation)
    def disconnect(self): self.mcp.transport = None; return {"fixture_disconnect": True}
    def connect(self): self.mcp.transport = object(); return {"fixture_connect": True}
    def row(self, ident, candidate): return cell.MCPBackend.row(self, ident, candidate)

    def choose(self, arm, pool, ndu_bridge):
        return self.phase("controller", "explicit fixture mathematical selector", lambda:
            strategy.select(arm, pool,
                objective_sha256=digest(self.public["objective"]), generation=1,
                remaining_wall_ns=self.journal.costs()["remaining_wall_ns"],
                bridge=ndu_bridge, registered_ids=cell.VARIANTS))

    def propose(self, assembly, *, existing_variants=()):
        self.attempted.append(assembly)
        if assembly in self.proposal_errors:
            raise self.proposal_errors[assembly]
        if assembly not in cell.VARIANTS or assembly in existing_variants:
            raise cell.KnownRejection("finite-public-edit-domain", {"status": "rejected", "fixture": True})
        self.accepted.append(assembly)
        return built(assembly)

    def adopt(self, candidate):
        self.adopted.append(candidate["variant_id"])
        return {"fixture_adoption": candidate["variant_id"]}

    def loaded(self, candidate, adoption, *, label):
        self.loaded_ids.append(candidate["variant_id"])
        return {"fixture_only_not_a_native_result": True}

    def recover(self, candidate, adoption): return {"fixture_only_not_a_real_recovery": True}

    def close(self):
        self.closed = True
        if self.cleanup_error is not None: raise self.cleanup_error


REAL_BACKEND = cell.MCPBackend


class CellControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.public = task()
        self.clock = [time.monotonic_ns()]
        self.owner = {"origin_ns": self.clock[0], "deadline_ns": self.clock[0] + 180_000_000_000,
                      "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}
        FixtureBackend.created = []; FixtureBackend.initialize_error = None
        FixtureBackend.cleanup_error = None; FixtureBackend.clock = None
        FixtureBackend.proposal_errors = {}
        self.converter = patch.object(strategy, "ns_to_ms_q32", side_effect=lambda n: round(Fraction(n * (1 << 32), 1_000_000)))
        self.converter.start(); self.addCleanup(self.converter.stop)

    def run_fixture(self, answers, *, arm="ordinary", fake_clock=False):
        provider = FixtureProvider(answers)
        def journal(*args, **kwargs):
            if fake_clock: kwargs["clock"] = lambda: self.clock[0]
            return CellJournal(*args, **kwargs)
        # The real row implementation is exercised despite the explicit backend fixture.
        with patch.object(cell, "MCPBackend", FixtureBackend), patch.object(cell, "CellJournal", journal), \
                patch.object(FixtureBackend, "row", lambda own, ident, candidate: REAL_BACKEND.row(own, ident, candidate)):
            result = cell.run_cell(public=self.public, cell_id="fixture-cell", arm=arm,
                owner_interval=self.owner, admission=SimpleNamespace(), provider=provider,
                output=self.root / "cell", grammar="fixture normative grammar")
        return result, provider, FixtureBackend.created[-1]

    def test_closed_public_shape_and_original_numeric_budgets(self):
        good = cell.public_task(self.public)
        self.assertEqual(good, self.public); self.assertIsNot(good, self.public)
        for field, value in (("future_workload_batches", True), ("transition_forecast_ns", -1)):
            bad = deepcopy(self.public); bad["objective"][field] = value
            with self.assertRaises(ValueError): cell.public_task(bad)
        bad = deepcopy(self.public); bad["hidden_label"] = "retain"
        with self.assertRaises(ValueError): cell.public_task(bad)

    def test_partial_core_and_wrong_domain_hash_refused_before_provider(self):
        for mutate in (lambda row: row.update(ast={"partial": 1}, ast_sha256=digest({"partial": 1})),
                       lambda row: row.update(ast_sha256="1" * 64)):
            bad = deepcopy(self.public); mutate(bad["admissible_edit_domain"]["variants"][1])
            with self.assertRaises(ValueError): cell.public_task(bad)

    def test_public_abi_case_value_type_and_variant_abi_must_match(self):
        mutations = (
            lambda p: p["public_workload"]["cases"][0]["arguments"].__setitem__(0, True),
            lambda p: p["export_abi"]["returns"].__setitem__(0, "pointer"),
            lambda p: p["public_workload"]["cases"][0]["expected"].update(status="unknown"),
        )
        for mutate in mutations:
            bad = deepcopy(self.public); mutate(bad)
            with self.assertRaises(ValueError): cell.public_task(bad)
        bad = deepcopy(self.public); row = bad["admissible_edit_domain"]["variants"][2]
        row["ast"]["functions"][0]["returns"] = ["u8"]; row["ast_sha256"] = digest(row["ast"])
        with self.assertRaises(ValueError): cell.public_task(bad)

    def test_decimal_exact_integer_and_original_workload_bounds(self):
        self.assertEqual(cell.decimal("100", "fixture"), 100)
        for value in (True, 1, "01", "-1", "1.0", str(1 << 63)):
            with self.assertRaises(ValueError): cell.decimal(value, "fixture")
        bad = deepcopy(self.public); bad["public_workload"]["warmup_iterations"] = True
        with self.assertRaises(ValueError): cell.public_task(bad)
        bad = deepcopy(self.public); bad["public_workload"]["repetitions"] = 10000
        bad["objective"]["future_workload_batches"] = 2
        with self.assertRaises(ValueError): cell.public_task(bad)

    def test_backend_budget_uses_same_remaining_original_deadline(self):
        backend = REAL_BACKEND.__new__(REAL_BACKEND)
        backend.journal = SimpleNamespace(costs=lambda: {"remaining_wall_ns": 123_456_789})
        self.assertEqual(backend._budget(3), {"max_candidates": 3, "max_model_tokens": 32768,
            "max_total_wall_ms": 123, "max_native_wall_ms": 10000, "max_memory_bytes": "536870912"})
        backend.journal = SimpleNamespace(costs=lambda: {"remaining_wall_ns": 999_999})
        with self.assertRaises(ValueError): backend._budget(3)

    def test_core_match_requires_complete_canonical_bytes(self):
        backend = REAL_BACKEND.__new__(REAL_BACKEND); backend.public = self.public
        row = self.public["admissible_edit_domain"]["variants"][3]
        backend._read = lambda unused: encoded(row["ast"])
        self.assertEqual(backend._core({"sha256": row["ast_sha256"]})[0], "candidate.3")
        backend._read = lambda unused: encoded(row["ast"]) + b"\n"
        with self.assertRaises(ValueError): backend._core({"sha256": row["ast_sha256"]})
        backend._read = lambda unused: encoded(row["ast"])
        with self.assertRaises(cell.KnownRejection): backend._core({"sha256": "1" * 64})

    def test_duplicate_and_retain_proposals_reject_before_build_or_measurement(self):
        backend = REAL_BACKEND.__new__(REAL_BACKEND)
        backend.phase = lambda name, label, operation: operation()
        backend.session = SimpleNamespace(import_program=lambda *args, **kwargs: {"fixture": True})
        backend.build = lambda *a: self.fail("duplicate was compiled")
        backend.evaluate = lambda *a: self.fail("duplicate was measured")
        for ident in ("retain", "candidate.3"):
            backend._core = lambda unused, ident=ident: (ident, b"fixture")
            with self.assertRaises(cell.KnownRejection):
                backend.propose("fixture", existing_variants=("retain", "candidate.3"))

    def test_reverse_arrival_preserves_registered_ids_and_fixed_order(self):
        result, provider, backend = self.run_fixture(["candidate.3", "candidate.1", None], arm="fixed")
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual([x["id"] for x in result["decision"]["pool"]], ["retain", "candidate.1", "candidate.3"])
        self.assertEqual(result["selected_variant_id"], "candidate.1")
        self.assertEqual(backend.accepted, ["candidate.3", "candidate.1"])
        self.assertEqual(len(provider.calls), 3)
        self.assertEqual(result["costs"]["known_model_tokens"], 30)
        self.assertFalse(result["whole_study_qualified"])

    def test_only_candidate_three_is_not_relabelled_candidate_one(self):
        result, provider, backend = self.run_fixture(["candidate.3", None])
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(result["decision"]["selected_id"], "candidate.3")
        self.assertEqual(result["selected_variant_id"], "candidate.3")
        self.assertEqual(result["selected_artifact"]["sha256"], built("candidate.3")["final_sha256"])

    def test_duplicate_turn_cost_is_retained_without_duplicate_domain_row(self):
        result, provider, backend = self.run_fixture(["candidate.3", "candidate.3", None])
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(len(provider.calls), 3)
        self.assertEqual(result["costs"]["known_model_tokens"], 30)
        self.assertEqual([x["id"] for x in result["decision"]["pool"]], ["retain", "candidate.3"])
        self.assertEqual([p["status"] for p in result["proposals"] if "status" in p], ["rejected"])

    def test_reproposing_original_does_not_create_an_adoption_candidate(self):
        result, provider, backend = self.run_fixture(["retain", None])
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual([x["id"] for x in result["decision"]["pool"]], ["retain"])
        self.assertEqual(result["selected_variant_id"], "retain")
        self.assertEqual(backend.adopted, [])
        self.assertEqual(result["costs"]["known_model_tokens"], 20)

    def test_explicit_stop_ends_proposals_but_preserves_registered_selection(self):
        result, provider, backend = self.run_fixture(["candidate.2", None])
        self.assertEqual(result["status"], "completed", result)
        self.assertTrue(result["model_explicit_stop"])
        self.assertEqual(len(provider.calls), 2)
        self.assertEqual(result["selected_variant_id"], "candidate.2")

    def test_three_model_turn_limit_and_all_observed_tokens_retained(self):
        result, provider, backend = self.run_fixture(["candidate.1", "candidate.2", "candidate.3"])
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(len(provider.calls), 3)
        self.assertEqual(result["costs"]["known_model_tokens"], 30)
        self.assertTrue(all(c["allowance"]["remaining_tokens"] <= 32768 for c in provider.calls))
        self.assertTrue(all(c["allowance"]["remaining_wall_ns"] <= 180_000_000_000 for c in provider.calls))
        self.assertEqual(sum(e["wall_ns"] for e in result["costs"]["entries"]), result["costs"]["measured_wall_ns"])

    def test_recoverable_content_rejection_consumes_turn_and_tokens(self):
        rejected = {"status": "failed", "recoverable_content_rejection": True,
                    "answer": None, "content_error": "fixture invalid proposal"}
        result, provider, backend = self.run_fixture([rejected, None])
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(len(provider.calls), 2)
        self.assertEqual(result["costs"]["known_model_tokens"], 20)
        self.assertEqual(backend.attempted, [])

    def test_unknown_provider_with_partial_known_usage_is_not_terminal_failure(self):
        unknown = {"status": "failed", "provider_process_and_usage_settled": False,
                   "within_original_remaining_allowance": False, "answer": None}
        result, provider, backend = self.run_fixture([unknown])
        self.assertEqual(result["status"], "unknown", result)
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(result["costs"]["known_model_tokens"], 10)
        self.assertIsNone(result["decision"])

    def test_unknown_usage_is_not_zero_or_a_new_provider_attempt(self):
        unknown = {"status": "failed", "provider_process_and_usage_settled": False,
                   "within_original_remaining_allowance": False, "answer": None,
                   "usage": None, "charged_model_tokens": None}
        result, provider, backend = self.run_fixture([unknown])
        self.assertEqual(result["status"], "unknown", result)
        self.assertFalse(result["costs"]["model_usage_complete"])
        self.assertEqual(len(provider.calls), 1)

    def test_complete_public_refusal_preserves_cost_and_continues_original_turns(self):
        original = {"checks": [{"status": "unknown"}], "fixture_complete_public_result": True}
        FixtureBackend.proposal_errors = {"candidate.1": cell.KnownRejection(
            "public-proof-eligibility", {"status": "rejected", "original_completed_result": original})}
        result, provider, backend = self.run_fixture(["candidate.1", "candidate.2", None])
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(len(provider.calls), 3)
        self.assertEqual(backend.accepted, ["candidate.2"])
        self.assertEqual(result["proposals"][0]["response"]["original_completed_result"], original)
        self.assertEqual(result["costs"]["known_model_tokens"], 30)
        self.assertEqual(result["selected_variant_id"], "candidate.2")

    def test_unknown_public_operation_stops_without_a_second_model_turn(self):
        FixtureBackend.proposal_errors = {"candidate.1": cell.PendingOutcome("fixture original operation unknown")}
        result, provider, backend = self.run_fixture(["candidate.1", "candidate.2", None])
        self.assertEqual(result["status"], "unknown", result)
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(backend.accepted, [])
        self.assertEqual(result["costs"]["known_model_tokens"], 10)
        self.assertIsNone(result["decision"])

    def test_pending_mcp_remains_unknown_after_original_deadline_expires(self):
        FixtureBackend.initialize_error = cell.PendingOutcome("fixture original request unknown")
        FixtureBackend.clock = self.clock
        result, provider, backend = self.run_fixture([], fake_clock=True)
        self.assertEqual(result["status"], "unknown", result)
        self.assertEqual(result["original_pending_mcp_request"]["arguments"]["request_key"], "original-key")
        self.assertFalse(result["costs"]["child_measurement_within_original_budget"])
        self.assertEqual(provider.calls, [])
        self.assertTrue(backend.closed)

    def test_cleanup_failure_cannot_be_overwritten_by_budget_classification(self):
        FixtureBackend.cleanup_error = OSError("fixture cleanup unknown")
        result, provider, backend = self.run_fixture([None])
        self.assertEqual(result["status"], "unknown", result)
        self.assertIn("cleanup_error", result)
        self.assertTrue(backend.closed)

    def test_empty_remaining_owner_or_changed_boot_refuses_before_provider(self):
        self.owner["deadline_ns"] = self.owner["origin_ns"]
        provider = FixtureProvider([])
        with self.assertRaises(ValueError):
            cell.run_cell(public=self.public, cell_id="fixture-cell", arm="ordinary", owner_interval=self.owner,
                admission=SimpleNamespace(), provider=provider, output=self.root / "bad-owner", grammar="fixture")
        self.assertEqual(provider.calls, [])

    def test_same_registered_subset_produces_identical_ordinary_ndu_scalar_request(self):
        pool = []
        evidence = Evidence(self.root / "rows")
        backend = SimpleNamespace(public=self.public, evidence=evidence)
        for ident in ("retain", "candidate.3"):
            pool.append(REAL_BACKEND.row(backend, ident, built(ident)))
        kwargs = {"remaining_wall_ns": 1000, "objective_sha256": digest(self.public["objective"]),
                  "generation": 1, "registered_ids": cell.VARIANTS}
        ordinary = strategy.select("ordinary", pool, **kwargs)
        scalar = ordinary["identical_scalar_request"]
        response = {"request_sha256": digest(scalar), "objective_sha256": scalar["objective_sha256"],
                    "generation": 1, "advisory_recommendation": "candidate.3", "pareto_frontier": ["candidate.3"],
                    "rejected": [], "disposition": "UniqueParetoRecommendation"}
        # Exact call-shape fixture, explicitly not native NDU execution.
        with patch.object(strategy, "_native_rank", return_value=(response, {"fixture": True})) as observed:
            ndu = strategy.select("ndu", pool, bridge="fixture-not-executed", **kwargs)
        self.assertEqual(observed.call_args.args[1], scalar)
        self.assertEqual(ndu["selected_id"], ordinary["selected_id"])
        self.assertEqual(ndu["pool"], ordinary["pool"])


class PublicEligibilityControls(unittest.TestCase):
    """Exercise build/evaluate branches on explicit complete receipt fixtures."""
    def setUp(self):
        self.backend = REAL_BACKEND.__new__(REAL_BACKEND)
        self.backend.phase = lambda unused_name, unused_label, operation: operation()
        self.backend.native_work_ns = 0
        self.backend.native_outcomes_complete = True
        self.backend.baseline = None
        self.reads = []
        self.documents = {}
        def receipt(value):
            ref = {"sha256": digest(value), "bytes": str(len(encoded(value))), "kind": "fixture-json"}
            self.documents[ref["sha256"]] = value
            return ref
        self.receipt = receipt
        def read(ref):
            self.reads.append(deepcopy(ref))
            return deepcopy(self.documents[ref["sha256"]])
        self.backend._json = read
        self.candidate = {"sha256": "1" * 64, "kind": "fixture-core"}

    def test_complete_unknown_or_refuted_proof_is_eligibility_refusal_after_full_receipt(self):
        for status in ("refuted", "unknown"):
            result = {"checks": [{"status": status}], "verification_receipt": self.receipt({"fixture": status})}
            emit = unittest.mock.Mock(side_effect=AssertionError("must not emit refused proof"))
            self.backend.session = SimpleNamespace(verify=lambda *a, **k: result, emit=emit)
            with self.assertRaises(cell.KnownRejection) as rejected:
                self.backend.build(self.candidate, self.candidate, "candidate.1")
            self.assertEqual(rejected.exception.tool, "public-proof-eligibility")
            self.assertEqual(rejected.exception.response["original_completed_result"], result)
            self.assertIn(result["verification_receipt"], self.reads)
            emit.assert_not_called()

    def test_complete_encoding_refusal_retains_both_original_receipts(self):
        proof = {"checks": [{"status": "proved"}], "verification_receipt": self.receipt({"fixture": "proof"})}
        encoding = {"checks": [{"status": "refuted"}], "verification_receipt": self.receipt({"fixture": "encoding"})}
        emitted = {"codegen_backend": "hia-direct", "llvm_codegen_used": False,
                   "external_assembler_used": False, "candidate": self.candidate}
        self.backend.session = SimpleNamespace(verify=lambda *a, **k: proof,
            emit=lambda *a, **k: emitted, encoding=lambda *a, **k: encoding)
        with self.assertRaises(cell.KnownRejection) as rejected:
            self.backend.build(self.candidate, self.candidate, "candidate.1")
        self.assertEqual(rejected.exception.tool, "public-encoding-eligibility")
        self.assertEqual(self.reads, [proof["verification_receipt"], encoding["verification_receipt"]])

    def evaluation(self, **changes):
        candidate = built("candidate.1"); candidate["verification_receipts"] = []
        measures = {"metric": "latency_ns", "candidate_artifact": candidate["emitted"]["native_artifact"],
                    "baseline_artifact": candidate["emitted"]["native_artifact"],
                    "candidate_value": "20", "baseline_value": "100"}
        result = {"termination_confirmed": True, "report_complete": True,
                  "planned_workload_complete": True, "outcome": "improved",
                  "measurements": self.receipt(measures),
                  "full_cost_ledger": self.receipt({"native_child_wall_ns": "37"}),
                  "evaluation_receipt": self.receipt({"fixture": "complete evaluation receipt"})}
        result.update(changes)
        self.backend.session = SimpleNamespace(evaluate=lambda *a, **k: result)
        return candidate, result

    def test_terminal_incorrect_or_inconclusive_evaluation_is_charged_public_feedback(self):
        for outcome in ("incorrect", "inconclusive"):
            candidate, result = self.evaluation(outcome=outcome)
            before = self.backend.native_work_ns
            with self.assertRaises(cell.KnownRejection) as rejected:
                self.backend.evaluate(candidate)
            self.assertEqual(rejected.exception.tool, "public-workload-eligibility")
            self.assertEqual(self.backend.native_work_ns, before + 37)
            self.assertIn(result["evaluation_receipt"], self.reads)
            self.assertIs(self.backend.native_outcomes_complete, True)

    def test_unconfirmed_native_evaluation_is_unknown_and_never_refusal(self):
        for flag in ("termination_confirmed", "report_complete"):
            candidate, result = self.evaluation(**{flag: False})
            self.backend.native_outcomes_complete = True
            with self.assertRaises(cell.PendingOutcome): self.backend.evaluate(candidate)
            self.assertIs(self.backend.native_outcomes_complete, False)
            self.assertIn(result["evaluation_receipt"], self.reads)

    def test_cumulative_native_exhaustion_is_not_a_new_proposal_allowance(self):
        candidate, unused = self.evaluation(outcome="incorrect")
        self.backend.native_work_ns = cell.NATIVE_NS - 36
        with self.assertRaisesRegex(ValueError, "cumulative native allowance"):
            self.backend.evaluate(candidate)
        self.assertEqual(self.backend.native_work_ns, cell.NATIVE_NS + 1)


class NativeOwnerControls(unittest.TestCase):
    """Actual no-turn child and explicit unknown-owner fault controls.

    The one executed child is Python's empty program, not an HIA workload,
    model turn, NDU comparison or full maintenance cell.
    """
    def setUp(self):
        output = os.environ.get("HIA_MAINTENANCE_CELL_CONTROL_OUTPUT")
        if output:
            self.root = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=output))
        else:
            self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
            self.root = Path(self.temp.name)
        self.backend = REAL_BACKEND.__new__(REAL_BACKEND)
        self.backend.native_work_ns = 17
        self.backend.native_outcomes_complete = True
        self.backend.evidence = Evidence(self.root / "evidence")
        self.directory = self.root / "owner"; self.directory.mkdir()

    def test_actual_empty_child_has_observed_terminal_cleanup_and_charged_wall(self):
        owner, elapsed = self.backend.own_native(
            [sys.executable, "-I", "-B", "-c", "pass"], self.directory, 2_000_000_000)
        self.assertEqual(owner["status"], "OWNED_PROCESS_COMPLETED")
        self.assertEqual(owner["returncode"], 0)
        self.assertIs(owner["cleanup"]["complete"], True)
        self.assertIs(owner["cleanup"]["observed_echild"], True)
        self.assertGreater(elapsed, 0)
        self.assertEqual(self.backend.native_work_ns, 17 + elapsed)
        self.assertIs(self.backend.native_outcomes_complete, True)
        self.assertEqual((self.directory / "stdout").read_bytes(), b"")
        self.assertEqual((self.directory / "stderr").read_bytes(), b"")

    def test_unknown_supervisor_charges_time_and_cannot_become_known_failure(self):
        with patch.object(cell, "run_owned", side_effect=TimeoutError("explicit unknown-owner fixture")):
            with self.assertRaises(cell.PendingOutcome):
                self.backend.own_native(["not-executed"], self.directory, 1_000_000_000)
        self.assertGreater(self.backend.native_work_ns, 17)
        self.assertIs(self.backend.native_outcomes_complete, False)

    def test_incomplete_or_unknown_returncode_refuses_even_when_status_says_completed(self):
        base = {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
                "cleanup": {"complete": True, "observed_echild": True}, "explicit_fixture": True}
        for field in ("returncode", "complete", "observed_echild"):
            owner = deepcopy(base)
            if field == "returncode": owner[field] = None
            else: owner["cleanup"][field] = False
            self.backend.native_outcomes_complete = True
            with patch.object(cell, "run_owned", return_value=owner):
                with self.assertRaises(cell.PendingOutcome):
                    self.backend.own_native(["not-executed"], self.directory, 1_000_000_000)
            self.assertIs(self.backend.native_outcomes_complete, False)

    def test_native_remainder_exhaustion_refuses_before_spawning_or_resetting_budget(self):
        self.backend.root = self.root
        self.backend.public = task()
        self.backend.phase = lambda unused_name, unused_label, operation: operation()
        self.backend.journal = SimpleNamespace(deadline_ns=time.monotonic_ns() + 180_000_000_000)
        self.backend.native_work_ns = cell.NATIVE_NS - 99_000_000
        with patch.object(self.backend, "own_native") as owner:
            with self.assertRaisesRegex(ValueError, "original native policy allowance"):
                self.backend.choose("ordinary", [], None)
        owner.assert_not_called()
        self.assertEqual(self.backend.native_work_ns, cell.NATIVE_NS - 99_000_000)


class RecoveryControls(unittest.TestCase):
    def backend(self, *, retain=True, corrupt_replay=False, corrupt_rollback=False):
        backend = REAL_BACKEND.__new__(REAL_BACKEND)
        backend.phase = lambda phase, label, operation: operation()
        backend.slot = "fixture-slot"
        baseline, selected = built("retain"), built("retain" if retain else "candidate.1")
        baseline_bytes = b"FIXTURE_NOT_MACHINE_CODE:retain"
        selected_bytes = ("FIXTURE_NOT_MACHINE_CODE:" + selected["variant_id"]).encode()
        backend.baseline = baseline
        initial = {"arguments": {"request_key": "initial-exact-key", "fixture_body": "retain"},
                   "response": {"status": "completed", "result": {"previous": {"generation": "0", "epoch": "0"},
                     "current": {"generation": "1", "epoch": "1"}, "active_artifact": baseline["emitted"]["native_artifact"]}}}
        adopted = initial if retain else {"arguments": {"request_key": "selected-exact-key", "fixture_body": "candidate.1"},
            "response": {"status": "completed", "result": {"previous": {"generation": "1", "epoch": "1"},
              "current": {"generation": "2", "epoch": "2"}, "active_artifact": selected["emitted"]["native_artifact"]}}}
        backend.initial_adoption = initial; backend.current = deepcopy(adopted["response"]["result"]["current"])
        events = []
        backend.disconnect = lambda: events.append(("disconnect", None))
        backend.connect = lambda: events.append(("connect", None))
        backend._read = lambda reference: selected_bytes
        backend.loaded = lambda candidate, adoption, **kw: {"fixture_use": candidate["variant_id"]}
        backend.session = SimpleNamespace(arguments=lambda **kwargs: {"request_key": "rollback-new-key", **kwargs})
        rollback_document = {"fixture_only": True, "retained_generation": "1"}
        rollback_reference = {"sha256": digest(rollback_document),
                              "bytes": str(len(encoded(rollback_document))), "kind": "fixture-json"}
        backend._json = lambda ref: deepcopy(rollback_document) if ref == rollback_reference else None
        def call(tool, args):
            events.append((tool, deepcopy(args)))
            if tool == "hia_adopt":
                value = deepcopy(adopted["response"])
                if corrupt_replay: value["extra"] = True
                return value
            return {"status": "completed", "result": {
                "active_artifact": selected["emitted"]["native_artifact"] if corrupt_rollback else baseline["emitted"]["native_artifact"],
                "previous": deepcopy(backend.current), "current": {"generation": "1", "epoch": "3"},
                "past_effects_reversed": False, "rollback_receipt": deepcopy(rollback_reference)}}
        backend.client = SimpleNamespace(call=call)
        return backend, selected, adopted, events

    def test_retention_rollback_selects_real_initial_generation_one(self):
        # Registered current1 choice; b0 also retains a valid baseline in
        # generation0. No empty-generation0 product bug is claimed.
        backend, selected, adopted, events = self.backend(retain=True)
        result = backend.recover(selected, adopted)
        rollback = [args for tool, args in events if tool == "hia_rollback"][0]
        self.assertEqual(rollback["retained_generation"], "1")
        self.assertEqual(rollback["expected_current"]["generation"], "1")
        replay = [args for tool, args in events if tool == "hia_adopt"][0]
        self.assertEqual(replay, adopted["arguments"])
        self.assertEqual(result["terminal_active_artifact"], backend.baseline["emitted"]["native_artifact"])

    def test_adoption_replay_uses_original_key_and_rollback_restores_original(self):
        backend, selected, adopted, events = self.backend(retain=False)
        result = backend.recover(selected, adopted)
        self.assertEqual(events[:2], [("disconnect", None), ("connect", None)])
        replay = [args for tool, args in events if tool == "hia_adopt"][0]
        self.assertEqual(replay, adopted["arguments"])
        rollback = [args for tool, args in events if tool == "hia_rollback"][0]
        self.assertEqual(rollback["retained_generation"], "1")
        self.assertEqual(rollback["expected_current"]["generation"], "2")
        self.assertEqual(result["original_use_after_rollback"]["fixture_use"], "retain")

    def test_changed_replay_or_wrong_rollback_artifact_refuses(self):
        for options in ({"corrupt_replay": True}, {"corrupt_rollback": True}):
            backend, selected, adopted, events = self.backend(retain=False, **options)
            with self.assertRaises(ValueError): backend.recover(selected, adopted)


if __name__ == "__main__":
    unittest.main()
