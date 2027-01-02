"""Modern NDU proof routing with real Core/Z3 and explicit advice fixtures.

No test here claims actual native NDU execution, a performance advantage or a
multiversion publication. The original native bridge suite remains separate.
"""
from copy import deepcopy
from contextlib import redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_ndu_optimizer as ranker
from hepta import hia_optimization as optimization
from hepta.hia_ndu_proof import MODERN_PROFILES, MODERN_RANK_SCHEMA, PROOF_PROFILES
from hepta.hia_program import verify_program
from hepta.hia_translation_validation import PROFILE as LEGACY_PROFILE
from tests.hia_ndu_scalar_fixture import fixture_response
from tests.test_hia_ndu_optimizer import observation
from tests.test_hia_finite_actions import workload
from tests.test_hia_optimization_scalar_cfg import affine, modern, observe
from tests.test_hia_optimization_v89 import coupled_word_loan
from tests.test_hia_program import b, c, f, i, m, ret

SCALAR = optimization.SCALAR_CFG_PROFILE
RESOURCE = optimization.RESOURCE_V89_PROFILE


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


_RETAINED_SERIAL = 0


def retain(label, report, advice, *, source=None, candidate=None):
    """Optional complete observation of real proofs and explicit advice fixtures."""
    folder = os.environ.get("HEPTA_HIA_NDU_MODERN_OBSERVATIONS")
    if folder is None:
        return
    global _RETAINED_SERIAL
    root = Path(folder)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    _RETAINED_SERIAL += 1
    def value(item):
        return item.as_dict() if hasattr(item, "as_dict") else item
    record = {"label": label, "report": report, "authored_advice_fixture": advice,
              "source_document": value(source), "candidate_document": value(candidate),
              "native_bridge_executed": False}
    raw = wire(record)
    with (root / f"{_RETAINED_SERIAL:04d}.json").open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def reseal(proof):
    proof["verification_sha256"] = sha256(wire({
        key: value for key, value in proof.items() if key != "verification_sha256"})).hexdigest()


def objective():
    return {"expected_calls": 1_000_000, "resource_cap_ns": 5_000_000_000,
            "target": "x86_64-unknown-linux-gnu",
            "measurement_profile": "modern-proof-real-solver-authored-advice-fixture"}


def folded(version=9):
    source = affine(version)
    return source, optimization.fold_constants(source)[0]


def word_pair():
    source = coupled_word_loan()
    candidate = deepcopy(source)
    entry = next(item for item in candidate["functions"] if item["name"] == "entrypoint")
    operations = entry["blocks"][0]["ops"]
    assert operations[0] == c("size", "usize", 17)
    operations[:1] = [c("literal_part", "usize", 17), c("literal_zero", "usize", 0),
                     i("int.add.wrap", ["literal_part", "literal_zero"], [("size", "usize")])]
    return source, candidate


def rank_pair(source, candidate, *, profile=SCALAR, function="calculate", costs=None):
    advice = []
    observations = {"abstain": observation(source, 100_000),
                    "candidate": observation(candidate, 1_000)}
    terms = objective() if costs is None else costs
    def native_fixture(bridge, request, *, timeout_s):
        advice.append(deepcopy(request))
        return fixture_response(request), {"authored_test_fixture": True}
    with patch.object(ranker, "_native_rank", side_effect=native_fixture):
        report = ranker.rank_candidates(source,
            [{"id": "candidate", "action": "explicit-structural-rewrite", "program": candidate}],
            observations, function=function, bridge={}, objective=terms,
            proof_profile=profile)
    retain("rank_pair", report, advice, source=source, candidate=candidate)
    return report, advice


class ModernRoutingSourceTests(unittest.TestCase):
    def test_closed_declaration_preserves_the_legacy_default(self):
        self.assertEqual(PROOF_PROFILES, (LEGACY_PROFILE, SCALAR, RESOURCE))
        self.assertEqual(MODERN_PROFILES, (SCALAR, RESOURCE))
        self.assertEqual(ranker.SCHEMA, "hepta.hia.ndu-optimization.v1")
        source, candidate = folded()
        report, _ = rank_pair(source, candidate, profile=LEGACY_PROFILE)
        self.assertEqual(report["schema"], ranker.SCHEMA)
        self.assertNotIn("proof_profile", report)
        self.assertFalse(report["admitted"])
        self.assertEqual(report["candidate_reports"][0]["proof"]["reason"],
                         "core_schema_outside_qualified_v1_v7_profile")

    def test_discovery_uses_current_profiles_and_cannot_grant_publication(self):
        from hepta.hia_ndu_proof import ranking_profile
        from hepta.hia_routes import route_inventory
        from tools.hia_core_reference import main
        expected = {row["profile"]: row for row in optimization.optimization_profiles()}
        descriptor = ranking_profile()
        self.assertEqual(descriptor["modern_profiles"],
                         [expected[name] for name in MODERN_PROFILES])
        self.assertEqual(descriptor["default_profile"], LEGACY_PROFILE)
        self.assertEqual(descriptor["legacy_report_schema"], ranker.SCHEMA)
        self.assertEqual(descriptor["modern_report_schema"], MODERN_RANK_SCHEMA)
        for key in ("native_return_abort_projection_used", "native_execution_qualified",
                    "backend_refinement_proved", "performance_proved",
                    "recipe_profile_expanded", "modern_background_optimizer_supported",
                    "modern_multiversion_publication_supported",
                    "modern_installed_cli_supported", "modern_agent_mcp_supported",
                    "receipt_grants_admission", "receipt_grants_execution",
                    "receipt_grants_native_publication"):
            self.assertIs(descriptor[key], False, key)
        self.assertEqual(route_inventory()["ndu_ranking"], descriptor)
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.assertEqual(main(["routes"]), 0)
        self.assertEqual(json.loads(stream.getvalue())["ndu_ranking"], descriptor)
        descriptor["modern_profiles"][0]["core_schemas"].clear()
        self.assertTrue(ranking_profile()["modern_profiles"][0]["core_schemas"])

    def test_profile_requires_an_exact_declared_string(self):
        class EqualString(str):
            pass
        source, candidate = folded()
        for value in (None, True, {}, [], "safe-core", "hia.optimization.unspecified",
                      EqualString(SCALAR)):
            with self.subTest(value=value), self.assertRaises(ranker.OptimizationRejected):
                rank_pair(source, candidate, profile=value)

    def test_zero_budget_does_not_start_either_prover_or_native_advice(self):
        source, candidate = folded()
        terms = {**objective(), "resource_cap_ns": 0}
        with patch.object(ranker, "_fresh_proof", side_effect=AssertionError("legacy proof")), \
             patch.object(ranker, "fresh_modern_equivalence", side_effect=AssertionError("modern proof")):
            result, advice = rank_pair(source, candidate, costs=terms)
        self.assertEqual(result["schema"], MODERN_RANK_SCHEMA)
        self.assertEqual(advice, [])
        self.assertIsNone(result["candidate_reports"][0]["proof"])
        self.assertIsNone(result["selected_fresh_proof"])
        self.assertFalse(result["admitted"])

    def test_objective_binds_profile_and_distinct_modern_schema(self):
        source, candidate = folded()
        terms = {**objective(), "resource_cap_ns": 0}
        selected = []
        for profile in MODERN_PROFILES:
            report, _ = rank_pair(source, candidate, profile=profile, costs=terms)
            checked = verify_program(source)
            binding = {"schema": MODERN_RANK_SCHEMA, "objective": terms,
                       "function": "calculate", "before_sha256": checked.sha256,
                       "before_input_sha256": checked.input_sha256, "proof_profile": profile}
            self.assertEqual(report["objective_sha256"], sha256(wire(binding)).hexdigest())
            self.assertEqual(report["native_request"]["objective_sha256"], report["objective_sha256"])
            selected.append(report["objective_sha256"])
        self.assertNotEqual(*selected)

    def test_modern_target_is_closed_without_changing_legacy_cost_labels(self):
        source, candidate = folded()
        terms = {**objective(), "target": "unqualified-target", "resource_cap_ns": 0}
        with self.assertRaises(ranker.OptimizationRejected):
            rank_pair(source, candidate, costs=terms)
        legacy, _ = rank_pair(source, candidate, costs=terms, profile=LEGACY_PROFILE)
        self.assertEqual(legacy["objective"]["target"], terms["target"])
        self.assertFalse(legacy["admitted"])

    def test_old_background_and_native_lifecycle_reject_modern_scope(self):
        from hepta.hia_background_optimizer import BackgroundOptimizer, BackgroundOptimizationRejected
        from hepta.hia_multiversion import _admissible, MultiversionRejected
        source, candidate = folded()
        terms = {**objective(), "resource_cap_ns": 0}
        report, _ = rank_pair(source, candidate, costs=terms)
        coordinator = object.__new__(BackgroundOptimizer)
        coordinator._function = "calculate"
        job = SimpleNamespace(baseline=verify_program(source), epoch=0)
        inputs = {"observations": {
            "abstain": observation(source, 100_000), "candidate": observation(candidate, 1_000)},
            "objective": terms}
        with self.assertRaisesRegex(BackgroundOptimizationRejected, "ranking does not bind"):
            coordinator._decision(job, inputs, report, 0)
        with self.assertRaisesRegex(MultiversionRejected, "qualified primitive v1-v7"):
            _admissible(source)

    def test_unchanged_recipe_profile_still_rejects_trapping_programs(self):
        from hepta.hia_finite_actions import propose_candidates
        from hepta.hia_program import HIAProgramRejected
        with self.assertRaisesRegex(HIAProgramRejected, "total effect-free"):
            propose_candidates(affine(9), function="calculate")


class ModernRoutingBudgetTests(unittest.TestCase):
    def run_budget(self, proof_costs, rank_cost):
        source, candidate = folded()
        now, received, native_timeouts = [0], [], []
        pending = list(proof_costs)
        def fresh(before, after, function, timeout_ms, *, profile, target):
            received.append((timeout_ms, profile, target))
            now[0] += pending.pop(0)
            return True, {"status": "verified", "authored_budget_fixture": True}
        def advice(bridge, request, *, timeout_s):
            native_timeouts.append(timeout_s)
            now[0] += rank_cost
            return fixture_response(request), {"authored_budget_fixture": True}
        observations = {"abstain": observation(source, 100_000, search_ns=1_000_000),
                        "candidate": observation(candidate, 1_000)}
        with patch.object(ranker.time, "perf_counter_ns", side_effect=lambda: now[0]), \
             patch.object(ranker, "fresh_modern_equivalence", side_effect=fresh), \
             patch.object(ranker, "_fresh_proof", side_effect=AssertionError("legacy route")), \
             patch.object(ranker, "_native_rank", side_effect=advice):
            report = ranker.rank_candidates(source,
                [{"id": "candidate", "action": "budget-state-control", "program": candidate}],
                observations, function="calculate", bridge={},
                objective={**objective(), "resource_cap_ns": 5_500_000}, proof_profile=SCALAR)
        return report, received, native_timeouts

    def test_candidate_and_final_modern_proof_share_original_remaining_cap(self):
        report, calls, native = self.run_budget([1_500_000, 1_000_000], 500_000)
        self.assertTrue(report["admitted"])
        self.assertEqual(calls, [(4, SCALAR, objective()["target"]), (2, SCALAR, objective()["target"])])
        self.assertEqual(native, [0.003])
        self.assertEqual(report["costs"]["total_search_ns"], 4_000_000)

    def test_modern_overrun_cannot_renew_native_or_final_proof_budget(self):
        report, calls, native = self.run_budget([5_500_000], 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(native, [])
        self.assertFalse(report["admitted"])
        self.assertIsNone(report["selected_fresh_proof"])


@unittest.skipUnless(importlib.util.find_spec("z3"), "actual pinned Z3 is required")
class ModernRoutingSmtTests(unittest.TestCase):
    def test_v8_and_v9_use_fresh_complete_core_relations_twice(self):
        for version in (8, 9):
            source, candidate = folded(version)
            actual = optimization.verify_optimization
            with self.subTest(version=version), patch.object(
                    optimization, "verify_optimization", wraps=actual) as solver:
                report, advice = rank_pair(source, candidate)
            self.assertTrue(report["admitted"], report)
            self.assertEqual(solver.call_count, 2)
            self.assertEqual(report["schema"], MODERN_RANK_SCHEMA)
            self.assertEqual(report["proof_profile"], SCALAR)
            self.assertEqual(report["selected_fresh_proof"]["status"], "verified")
            self.assertFalse(report["modern_ranking_grants_native_publication"])
            self.assertFalse(report["claims"]["native_backend_refinement_proved"])
            self.assertEqual(len(advice), 1)
            for value in (0, 1, (1 << 32) - 1):
                self.assertEqual(observe(source, "calculate", [value]),
                                 observe(candidate, "calculate", [value]))
            for proof in (report["candidate_reports"][0]["proof"], report["selected_fresh_proof"]):
                self.assertTrue(all(row["result"] == "unsat" for row in proof["obligations"]))
                self.assertEqual(proof["required_profile"], SCALAR)
                self.assertEqual(proof["base_sha256"], verify_program(source).sha256)
                self.assertEqual(proof["candidate_sha256"], verify_program(candidate).sha256)

    def test_returned_loan_and_word_model_are_explicitly_bound(self):
        from hepta.hia_optimization_models import word_model_obligation_names
        source, candidate = word_pair()
        report, _ = rank_pair(source, candidate, profile=RESOURCE, function="entrypoint")
        self.assertTrue(report["admitted"], report)
        proof = report["selected_fresh_proof"]
        model = proof["resource_model"]
        self.assertEqual([row["model"] for row in proof["model_obligations"]],
                         word_model_obligation_names(model["word_operations"]))
        self.assertTrue(proof["claims"]["returned_loan_contracts_preserved"])
        self.assertTrue(proof["claims"]["word_memory_model_relations_checked"])
        self.assertFalse(proof["claims"]["resource_operation_rewrites_proved"])
        self.assertFalse(proof["claims"]["backend_refinement_proved"])

    def test_wrong_result_is_not_recommended_even_with_lower_observed_cost(self):
        source, candidate = folded()
        candidate = candidate.as_dict()
        product = next(item for item in candidate["functions"][0]["blocks"][0]["ops"]
                       if item["out"][0]["name"] == "product")
        product["attrs"]["value"] = 43
        report, advice = rank_pair(source, candidate)
        self.assertFalse(report["admitted"])
        self.assertEqual(report["candidate_reports"][0]["proof"]["status"], "rejected")
        self.assertTrue(advice[0]["candidates"][1]["hard_violation"])

    def test_distinct_first_traps_are_not_collapsed_to_abort(self):
        source = modern(m(f("calculate", [("a", "u8"), ("divisor", "u8")], ["u8"], ["trap"], [
            b("entry", [("a", "u8"), ("divisor", "u8")], [
                c("one", "u8", 1),
                i("int.add.checked", ["a", "one"], [("sum", "u8")]),
                i("int.div.checked", ["a", "divisor"], [("r", "u8")]),
            ], ret("r"))])), 9)
        candidate = deepcopy(source)
        ops = candidate["functions"][0]["blocks"][0]["ops"]
        ops[1], ops[2] = ops[2], ops[1]
        self.assertEqual(observe(source, "calculate", [255, 0])[1], "overflow")
        self.assertEqual(observe(candidate, "calculate", [255, 0])[1], "division_by_zero")
        report, _ = rank_pair(source, candidate)
        self.assertFalse(report["admitted"])
        self.assertEqual(report["candidate_reports"][0]["proof"]["status"], "rejected")

    def test_profile_mismatch_and_recursive_scalar_identity_stay_unknown(self):
        source, candidate = folded()
        mismatch, _ = rank_pair(source, candidate, profile=RESOURCE)
        self.assertFalse(mismatch["admitted"])
        self.assertEqual(mismatch["candidate_reports"][0]["proof"]["status"], "unknown")
        recursive = modern(m(f("calculate", [], ["u32"], [], [
            b("entry", [], [i("call", [], [("r", "u32")], function="calculate")], ret("r"))])), 9)
        report, _ = rank_pair(recursive, recursive)
        self.assertFalse(report["admitted"])
        self.assertEqual(report["candidate_reports"][0]["proof"]["status"], "unknown")
        self.assertIn("acyclic scalar call graph", report["candidate_reports"][0]["proof"]["reason"])

    def test_changed_unselected_function_never_reaches_modern_prover(self):
        source, candidate = folded()
        source = deepcopy(source)
        helper = deepcopy(source["functions"][0])
        helper["name"] = "untouched"
        source["functions"].append(helper)
        candidate = candidate.as_dict()
        candidate["functions"].append(deepcopy(helper))
        candidate["functions"][1]["blocks"][0]["ops"][0]["attrs"]["value"] = 8
        with patch.object(optimization, "verify_optimization", side_effect=AssertionError("unselected change")):
            report, _ = rank_pair(source, candidate)
        self.assertEqual(report["candidate_reports"][0]["reason"], "unselected_function_or_module_changed")
        self.assertFalse(report["admitted"])

    def test_finite_recipe_with_different_structural_names_remains_unknown(self):
        from hepta.hia_finite_actions import propose_candidates
        source = modern(workload(), 9)
        proposed = propose_candidates(source, function="calculate")
        candidate = next(row["program"] for row in proposed if row["action"] == "remove_scalar_identities")
        report, _ = rank_pair(source, candidate)
        self.assertFalse(report["admitted"])
        self.assertEqual(report["candidate_reports"][0]["proof"]["status"], "unknown")
        self.assertIn("CFG, interface", report["candidate_reports"][0]["proof"]["reason"])

    def test_complete_fresh_report_requires_exact_bindings_and_typed_claims(self):
        source, candidate = folded()
        actual = optimization.verify_optimization
        mutations = {
            "canonical-input": lambda p: p.update(candidate_sha256="0" * 64),
            "raw-input": lambda p: p.update(base_input_sha256="0" * 64),
            "checker": lambda p: p.update(checker_sha256="0" * 64),
            "solver": lambda p: p["solver"].update(library_sha256="0" * 64),
            "required-profile": lambda p: p.update(required_profile=RESOURCE),
            "profile": lambda p: p.update(profile=RESOURCE),
            "target": lambda p: p.update(target="aarch64-unknown-linux-gnu"),
            "target-model": lambda p: p["target_constraints"].update(pointer_width=True),
            "structural-premise": lambda p: p["structural_preconditions"].pop(),
            "extra-authority-field": lambda p: p.update(native_publication_authorized=True),
            "elapsed-type": lambda p: p.update(elapsed_ns=True),
            "typed-claim": lambda p: p["claims"].update(all_scalar_inputs_in_declared_widths=1),
            "typed-model": lambda p: p["core_profile_selection"]["base"].update(resource_values=False),
            "obligation-inventory": lambda p: p["obligations"].clear(),
            "query-bytes": lambda p: p["obligations"][0].update(smt2="(assert false)\n"),
        }
        for label, mutation in mutations.items():
            def modified(*args, **kwargs):
                proof = actual(*args, **kwargs)
                self.assertEqual(proof["status"], "verified", proof)
                mutation(proof)
                reseal(proof)
                return proof
            with self.subTest(label=label), patch.object(
                    optimization, "verify_optimization", side_effect=modified):
                report, advice = rank_pair(source, candidate)
            self.assertFalse(report["admitted"])
            self.assertFalse(report["candidate_reports"][0]["equivalence_proved"])
            self.assertTrue(advice[0]["candidates"][1]["hard_violation"])

    def test_missing_word_obligation_is_rejected_despite_verified_status_and_resealed_digest(self):
        source, candidate = word_pair()
        actual = optimization.verify_optimization
        def missing(*args, **kwargs):
            proof = actual(*args, **kwargs)
            self.assertEqual(proof["status"], "verified", proof)
            self.assertTrue(proof["model_obligations"])
            proof["model_obligations"].pop()
            reseal(proof)
            return proof
        with patch.object(optimization, "verify_optimization", side_effect=missing):
            report, _ = rank_pair(source, candidate, profile=RESOURCE, function="entrypoint")
        self.assertFalse(report["admitted"])
        self.assertFalse(report["candidate_reports"][0]["equivalence_proved"])

    def test_final_fresh_model_cannot_be_replaced_by_prior_candidate_success(self):
        source, candidate = folded()
        actual = optimization.verify_optimization
        calls = []
        def changed(*args, **kwargs):
            proof = actual(*args, **kwargs)
            calls.append(proof)
            if len(calls) == 2:
                proof["claims"]["backend_refinement_proved"] = True
                reseal(proof)
            return proof
        with patch.object(optimization, "verify_optimization", side_effect=changed):
            report, _ = rank_pair(source, candidate)
        self.assertEqual(len(calls), 2)
        self.assertTrue(report["candidate_reports"][0]["equivalence_proved"])
        self.assertFalse(report["admitted"])
        self.assertEqual(report["reason"], "selected_candidate_fresh_proof_failed")

    def test_public_cli_forwards_explicit_profile_without_authorizing_publication(self):
        from hepta.hia_finite_actions import propose_candidates
        from tools.hia_core_reference import main
        source = modern(workload(), 9)
        proposals = propose_candidates(source, function="calculate")
        observations = {"abstain": observation(source, 100_000)}
        observations.update({row["id"]: observation(row["program"], 1_000 + index)
                             for index, row in enumerate(proposals)})
        with tempfile.TemporaryDirectory(prefix="hia-ndu-modern-cli-") as folder:
            folder = Path(folder)
            for name, value in (("source.json", source), ("observations.json", observations),
                                ("objective.json", objective())):
                (folder / name).write_bytes(wire(value))
            argv = ["optimize", str(folder / "source.json"), "--function", "calculate",
                    "--bridge", str(folder / "not-executed-fixture"),
                    "--bridge-build-receipt", str(folder / "not-consumed-fixture"),
                    "--observations", str(folder / "observations.json"),
                    "--objective", str(folder / "objective.json")]
            def advice(bridge, request, *, timeout_s):
                return fixture_response(request), {"authored_test_fixture": True}
            stream = io.StringIO()
            with patch.object(ranker, "_native_rank", side_effect=advice), redirect_stdout(stream):
                code = main(argv + ["--proof-profile", SCALAR])
            self.assertEqual(code, 0)
            report = json.loads(stream.getvalue())
            retain("public_cli_modern", report, [], source=source)
            self.assertEqual(report["schema"], MODERN_RANK_SCHEMA)
            self.assertEqual(report["proof_profile"], SCALAR)
            self.assertTrue(report["admitted"], report)
            self.assertFalse(report["modern_ranking_grants_native_publication"])
            self.assertFalse(report["costs"]["publication_preparation_included"])
            stream = io.StringIO()
            with patch.object(ranker, "_native_rank", side_effect=advice), redirect_stdout(stream):
                code = main(argv)
            self.assertEqual(code, 0)
            legacy = json.loads(stream.getvalue())
            retain("public_cli_legacy", legacy, [], source=source)
            self.assertEqual(legacy["schema"], ranker.SCHEMA)
            self.assertNotIn("proof_profile", legacy)
            self.assertFalse(legacy["admitted"])


if __name__ == "__main__":
    unittest.main()
