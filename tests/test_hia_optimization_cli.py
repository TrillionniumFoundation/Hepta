"""Agent-facing CLI contracts over actual translation proof and native NDU."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.hia_core_reference import main
from hepta.hia_program import verify_program
from tests.test_hia_multiversion import cyclic_program, scalar_program


_Z3 = importlib.util.find_spec("z3") is not None
_BRIDGE = os.environ.get("HEPTA_NDU_BRIDGE")
_BUILD = os.environ.get("HEPTA_NDU_BUILD")


class CLIInputs(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-optimization-cli-")
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.before = self.write("before.core.hepta", scalar_program())

    def write(self, name, value):
        path = self.directory / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def call(self, arguments):
        with redirect_stdout(io.StringIO()) as output:
            code = main(arguments)
        return code, json.loads(output.getvalue())


class OptionalProofCLITests(CLIInputs):
    def test_existing_core_verification_does_not_require_z3(self):
        with patch.dict(sys.modules, {"z3": None}):
            code, report = self.call([ "verify", str(self.before)])
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "standalone_core_checked")

    def test_missing_z3_returns_nonzero_unknown_translation(self):
        after = self.write("after.core.hepta", scalar_program(None))
        with patch.dict(sys.modules, {"z3": None}):
            code, report = self.call([ "verify-translation", str(self.before), str(after),
                                     "--function", "calculate", "--json"])
        self.assertNotEqual(code, 0)
        self.assertEqual(report["status"], "unknown")
        self.assertFalse(report["claims"]["all_input_behavior_equivalence_proved"])

    def test_translation_input_uses_existing_nofollow_bounded_reader(self):
        after = self.write("after.core.hepta", scalar_program(None))
        alias = self.directory / "alias.json"
        alias.symlink_to(after)
        code, report = self.call([ "verify-translation", str(self.before), str(alias),
                                 "--function", "calculate"])
        self.assertNotEqual(code, 0)
        self.assertEqual(report["status"], "error")


@unittest.skipUnless(_Z3, "actual Z3 is required")
class TranslationCLITests(CLIInputs):
    def test_proved_equivalence_has_zero_exit_and_exact_input_identities(self):
        after = self.write("after.core.hepta", scalar_program(None))
        code, report = self.call([ "verify-translation", str(self.before), str(after),
                                 "--function", "calculate", "--timeout-ms", "2000", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "proved")
        self.assertEqual(report["before_sha256"], verify_program(self.before.read_bytes()).sha256)
        self.assertEqual(report["after_sha256"], verify_program(after.read_bytes()).sha256)
        self.assertFalse(report["claims"]["backend_refinement_proved"])

    def test_counterexample_and_unknown_are_both_nonzero(self):
        after = self.write("different.core.hepta", scalar_program(value=1))
        code, report = self.call([ "verify-translation", str(self.before), str(after),
                                 "--function", "calculate"])
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "disproved")
        self.assertIsNotNone(report["counterexample"])
        loop = self.write("loop.core.hepta", cyclic_program())
        code, report = self.call([ "verify-translation", str(loop), str(loop),
                                 "--function", "calculate"])
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "unknown")


@unittest.skipUnless(_Z3 and _BRIDGE and _BUILD and Path(_BRIDGE).is_file(),
                     "actual Z3 and pinned native NDU build are required")
class OptimizationCLITests(CLIInputs):
    def inputs(self, *, slower=False):
        from hepta.hia_finite_actions import propose_candidates
        base = verify_program(self.before.read_bytes())
        proposals = propose_candidates(base, function="calculate", max_candidates=8)
        self.assertTrue(proposals)
        observations = {"abstain": {"runtime_ns": 10_000_000, "uncertainty_ns": 0,
                                    "search_ns": 13, "program_sha256": base.sha256}}
        for index, proposed in enumerate(proposals):
            observations[proposed["id"]] = {
                "runtime_ns": 20_000_000 if slower else (index + 1) * 1_000_000,
                "uncertainty_ns": 0, "search_ns": 17,
                "program_sha256": verify_program(proposed["program"]).sha256}
        objective = {"expected_calls": 1000, "resource_cap_ns": 5_000_000_000,
                     "target": "x86_64-unknown-linux-gnu", "measurement_profile": "cli-contract-test-synthetic-costs"}
        observed_file = self.write("observations.json", observations)
        objective_file = self.write("objective.json", objective)
        arguments = [ "optimize", str(self.before), "--function", "calculate",
                     "--bridge", _BRIDGE, "--bridge-build-receipt", str(Path(_BUILD) / "build-receipt.json"),
                     "--observations", str(observed_file), "--objective", str(objective_file),
                     "--max-candidates", "8", "--timeout-ms", "2000", "--json"]
        return arguments, observations, observed_file, proposals

    def test_actual_native_decision_requires_proof_and_charges_real_cli_preparation_once(self):
        arguments, observations, observed_file, proposals = self.inputs()
        original_bytes = observed_file.read_bytes()
        code, report = self.call(arguments)
        self.assertEqual(code, 0)
        self.assertTrue(report["admitted"])
        self.assertEqual(report["selected_id"], proposals[0]["id"])
        self.assertEqual(report["selected_fresh_proof"]["status"], "proved")
        self.assertEqual(report["native_response"]["authority"], "ADVISORY_ONLY")
        measured = report["cli_preparation_cost"]["measured_ns"]
        self.assertGreater(measured, 0)
        self.assertEqual(report["costs"]["supplied_search_ns"],
                         sum(v["search_ns"] for v in observations.values()) + measured)
        self.assertEqual(observed_file.read_bytes(), original_bytes)
        self.assertFalse(report["claims"]["measurements_independently_attested"])

    def test_baseline_retention_is_a_successful_decision(self):
        arguments, _, _, _ = self.inputs(slower=True)
        code, report = self.call(arguments)
        self.assertEqual(code, 0)
        self.assertEqual(report["selected_id"], "abstain")
        self.assertFalse(report["admitted"])
        self.assertEqual(verify_program(report["selected_program"]).sha256,
                         verify_program(self.before.read_bytes()).sha256)

    def test_stale_or_incomplete_observations_return_structured_nonzero_errors(self):
        for failure in ("stale", "missing"):
            arguments, observations, observed_file, proposals = self.inputs()
            if failure == "stale":
                observations[proposals[0]["id"]]["program_sha256"] = "0" * 64
            else:
                observations.pop(proposals[0]["id"])
            observed_file.write_text(json.dumps(observations))
            code, report = self.call(arguments)
            with self.subTest(failure=failure):
                self.assertNotEqual(code, 0)
                self.assertEqual(report["status"], "error")

    def test_duplicate_observation_keys_and_excessive_input_are_not_decoded(self):
        arguments, _, observed_file, _ = self.inputs()
        observed_file.write_text('{"abstain":{},"abstain":{}}')
        code, report = self.call(arguments)
        self.assertNotEqual(code, 0)
        self.assertEqual(report["status"], "error")
        observed_file.write_bytes(b" " * (1024 * 1024 + 1))
        code, report = self.call(arguments)
        self.assertNotEqual(code, 0)
        self.assertEqual(report["status"], "error")



class HostedModernOptimizationTests(CLIInputs):
    """Public Agent entry points keep the checker's exact structural scope."""

    def sdk(self):
        from hepta import hia_core_api
        entry = getattr(hia_core_api, "verify_core_optimization", None)
        self.assertTrue(callable(entry), "the public SDK must expose explicit structural verification")
        return entry

    def invoke(self, document, candidate, profile, *, policy=None, input_path=None):
        from hepta.cli import hia_main
        before = input_path or self.write("modern-before.json", document)
        after = self.write("modern-after.json", candidate)
        arguments = ["verify-optimization", str(before), "--candidate", str(after),
                     "--profile", profile]
        if policy is not None:
            arguments += ["--policy", str(self.write("modern-policy.json", policy))]
        with redirect_stdout(io.StringIO()) as output:
            code = hia_main(arguments)
        return code, json.loads(output.getvalue())

    def test_sdk_requires_a_declared_explicit_profile(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, OptimizationRejected
        from tests.test_hia_optimization_scalar_cfg import affine
        verify = self.sdk()
        document = affine(9)
        with self.assertRaises(TypeError):
            verify(document, document)
        class ClaimedProfile(str):
            pass
        for profile in (None, True, "", "hia.optimization.future.v10", ClaimedProfile(SCALAR_CFG_PROFILE)):
            with self.subTest(profile=repr(profile)), self.assertRaises(OptimizationRejected):
                verify(document, document, profile=profile)

    def test_installed_cli_proves_actual_v8_and_v9_candidate_bytes(self):
        from hashlib import sha256
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
        from tests.test_hia_optimization_scalar_cfg import affine
        for version in (8, 9):
            original = affine(version)
            changed, _ = fold_constants(original)
            code, report = self.invoke(original, changed.as_dict(), SCALAR_CFG_PROFILE)
            self.assertEqual(code, 0, report)
            self.assertEqual(report["status"], "verified")
            self.assertEqual(report["required_profile"], SCALAR_CFG_PROFILE)
            self.assertEqual(report["profile"], SCALAR_CFG_PROFILE)
            self.assertNotEqual(report["base_sha256"], report["candidate_sha256"])
            # VerifiedProgram.input_sha256 binds structured/canonical Core, not
            # incidental whitespace in the supplied JSON file.
            for side, name in (("base", "modern-before.json"), ("candidate", "modern-after.json")):
                supplied = (self.directory / name).read_bytes()
                admitted = verify_program(supplied)
                self.assertEqual(report[side + "_input_sha256"], admitted.input_sha256)
                self.assertEqual(report[side + "_sha256"], admitted.sha256)
                self.assertNotEqual(admitted.input_sha256, sha256(supplied).hexdigest())
            self.assertTrue(report["obligations"])
            self.assertTrue(all(row["result"] == "unsat" for row in report["obligations"]))
            self.assertFalse(report["claims"]["backend_refinement_proved"])
            self.assertFalse(report["claims"]["native_execution_qualified"])

    def test_profile_mismatch_does_not_fallback_or_load_a_solver(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, RESOURCE_V89_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        verify = self.sdk()
        with patch.dict(sys.modules, {"z3": None}):
            result = verify(affine(9), affine(9), profile=RESOURCE_V89_PROFILE)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["profile"], SCALAR_CFG_PROFILE)
        self.assertEqual(result["required_profile"], RESOURCE_V89_PROFILE)
        self.assertIn("explicit required profile", result["reason"])
        self.assertNotIn("solver", result)
        self.assertEqual(result["obligations"], [])

    def test_all_callees_are_checked_and_a_changed_callee_is_refuted(self):
        from copy import deepcopy
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
        from tests.test_hia_optimization_scalar_cfg import foldable_scalar_calls
        document = foldable_scalar_calls(9)
        candidate, _ = fold_constants(document)
        verify = self.sdk()
        result = verify(document, candidate, profile=SCALAR_CFG_PROFILE)
        self.assertEqual(result["status"], "verified", result)
        self.assertEqual({row["function"] for row in result["obligations"]}, {"entry", "helper"})
        changed = deepcopy(candidate.as_dict())
        constant = next(op for op in changed["functions"][1]["blocks"][0]["ops"]
                        if op["op"] == "const" and op["attrs"]["value"] == 42)
        constant["attrs"]["value"] = 43
        bad = verify(document, changed, profile=SCALAR_CFG_PROFILE)
        self.assertEqual(bad["status"], "rejected", bad)
        self.assertTrue(any(row["result"] == "sat" for row in bad["obligations"]))

    def test_loop_equivalence_keeps_termination_and_budget_open(self):
        from copy import deepcopy
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import swapping_loop
        document = swapping_loop(8)
        changed = deepcopy(document)
        changed["functions"][0]["blocks"][2]["ops"][3]["op"] = "int.sub.wrap"
        code, proof = self.invoke(document, changed, SCALAR_CFG_PROFILE)
        self.assertEqual(code, 0, proof)
        self.assertEqual(len(proof["obligations"]), 4)
        self.assertFalse(proof["claims"]["termination_proved"])
        self.assertFalse(proof["resource_delta"]["vm_tick_count_preserved"])

    def test_returned_loans_and_word_models_use_the_separate_real_relation(self):
        from hepta.hia_optimization import RESOURCE_V89_PROFILE
        from hepta.hia_optimization_models import word_model_obligation_names
        from tests.test_hia_optimization_v89 import equivalent_literal
        from tests.test_hia_returned_loans import loan_program
        from tools.hia_word_memory_cases import owned_program
        verify = self.sdk()
        for document in (loan_program("mut", "recursive"), owned_program()):
            result = verify(document, equivalent_literal(document), profile=RESOURCE_V89_PROFILE)
            self.assertEqual(result["status"], "verified", result)
            self.assertTrue(result["claims"]["returned_loan_contracts_preserved"])
            self.assertFalse(result["claims"]["resource_operation_rewrites_proved"])
            self.assertFalse(result["claims"]["termination_proved"])
            operations = result["resource_model"]["word_operations"]
            self.assertEqual([row["model"] for row in result["model_obligations"]],
                             word_model_obligation_names(operations))
            self.assertTrue(all(row["result"] == "unsat" for row in result["model_obligations"]))
            self.assertFalse(result["claims"]["backend_refinement_proved"])

    def test_word_barrier_rewrites_remain_unknown(self):
        from copy import deepcopy
        from hepta.hia_optimization import RESOURCE_V89_PROFILE
        from tools.hia_word_memory_cases import owned_program
        original = owned_program()
        changed = deepcopy(original)
        operation = next(op for fn in changed["functions"] for block in fn["blocks"]
                         for op in block["ops"] if op["op"] == "buffer.load.u64.le")
        operation["op"] = "buffer.load.u64.be"
        result = self.sdk()(original, changed, profile=RESOURCE_V89_PROFILE)
        self.assertEqual(result["status"], "unknown", result)
        self.assertEqual(result["model_obligations"], [])
        self.assertFalse(result["claims"]["backend_refinement_proved"])

    def test_cross_schema_and_recursive_scalar_inputs_remain_unknown(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine, modern
        from tests.test_hia_program import b, f, i, m, ret
        verify = self.sdk()
        self.assertEqual(verify(affine(8), affine(9), profile=SCALAR_CFG_PROFILE)["status"], "unknown")
        recursive = modern(m(f("entry", [("x", "u32")], ["u32"], [], [
            b("entry", [("x", "u32")], [
                i("call", ["x"], [("v", "u32")], function="entry")], ret("v"))])), 9)
        result = verify(recursive, recursive, profile=SCALAR_CFG_PROFILE)
        self.assertEqual(result["status"], "unknown", result)
        self.assertIn("acyclic scalar call graph", result["reason"])

    def test_timeout_operation_and_obligation_caps_are_not_promoted(self):
        from hepta.hia_optimization import DEFAULT_POLICY, SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        for delta, status in (({"timeout_ms": 0}, "timeout"),
                              ({"max_scalar_operations": 0}, "unknown"),
                              ({"max_obligations": 0}, "unknown")):
            code, proof = self.invoke(affine(9), affine(9), SCALAR_CFG_PROFILE,
                                      policy={**DEFAULT_POLICY, **delta})
            self.assertEqual(code, 1)
            self.assertEqual(proof["status"], status)
            self.assertNotIn("core_scalar_effect_equivalence_checked", proof["claims"])

    def test_missing_or_wrong_solver_keeps_nonproof_exit(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        with patch.dict(sys.modules, {"z3": None}):
            code, proof = self.invoke(affine(9), affine(9), SCALAR_CFG_PROFILE)
        self.assertEqual(code, 1)
        self.assertEqual(proof["status"], "unknown")
        with patch("z3.get_version_string", return_value="unqualified"):
            result = self.sdk()(affine(9), affine(9), profile=SCALAR_CFG_PROFILE)
        self.assertEqual(result["status"], "unknown")
        self.assertNotIn("solver", result)

    def test_legacy_translation_profile_remains_v1_v7(self):
        from hepta.hia_translation_validation import validate_translation
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
        from tests.test_hia_optimization_scalar_cfg import affine
        original = affine(9)
        changed, _ = fold_constants(original)
        legacy = validate_translation(original, changed, function="calculate")
        self.assertEqual(legacy["status"], "unknown")
        self.assertEqual(legacy["reason"], "core_schema_outside_qualified_v1_v7_profile")
        self.assertEqual(self.sdk()(original, changed, profile=SCALAR_CFG_PROFILE)["status"], "verified")

    def test_cli_reader_rejects_symlinks_and_receipts_are_not_inputs(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        actual = self.write("real-core.json", affine(9))
        alias = self.directory / "alias-core.json"
        alias.symlink_to(actual)
        code, error = self.invoke(affine(9), affine(9), SCALAR_CFG_PROFILE, input_path=alias)
        self.assertEqual(code, 2)
        self.assertIn("diagnostics", error)
        receipt = self.sdk()(affine(9), affine(9), profile=SCALAR_CFG_PROFILE)
        rejected = self.sdk()(affine(9), receipt, profile=SCALAR_CFG_PROFILE)
        self.assertEqual(rejected["status"], "rejected")
        self.assertFalse(rejected["claims"]["backend_refinement_proved"])

    def test_hosted_cli_rejects_existing_and_late_native_selection(self):
        from hepta.cli import hia_main
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        with patch("hepta.hia_native_helpers.native_helpers_scope_active", return_value=True), \
             patch("hepta.hia_program_tools.read_bounded", side_effect=AssertionError("input read")):
            code, report = self.invoke(affine(9), affine(9), SCALAR_CFG_PROFILE)
        self.assertEqual(code, 2)
        self.assertIn("E_HIA_OPT_HOSTED", json.dumps(report))
        from hepta.hia_program_tools import read_bounded
        def changing(path, **options):
            raw = read_bounded(path, **options)
            os.environ["HEPTA_HIA_CORE_ADMISSION_MANIFEST"] = ""
            return raw
        with patch.dict(os.environ, {}, clear=False), \
             patch("hepta.hia_program_tools.read_bounded", side_effect=changing), \
             patch("hepta.hia_core_api.verify_core_optimization", side_effect=AssertionError("late selection proved")):
            code, report = self.invoke(affine(9), affine(9), SCALAR_CFG_PROFILE)
        self.assertEqual(code, 2)
        self.assertIn("E_HIA_OPT_HOSTED", json.dumps(report))
        with patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "selected"}, clear=False), \
             patch("hepta.hia_cli_native.installed_cli", side_effect=ValueError("selected native owner")), \
             patch("hepta.cli._optimization_main", side_effect=AssertionError("fallback")):
            with self.assertRaisesRegex(ValueError, "selected native owner"):
                hia_main(["verify-optimization"])

    def test_late_selection_prevents_verified_cli_publication(self):
        from hepta.hia_optimization import SCALAR_CFG_PROFILE
        from tests.test_hia_optimization_scalar_cfg import affine
        actual = self.sdk()
        def checking(*args, **options):
            result = actual(*args, **options)
            self.assertEqual(result["status"], "verified")
            os.environ["HEPTA_HIA_CORE_ADMISSION_MANIFEST"] = ""
            return result
        with patch.dict(os.environ, {}, clear=False), \
             patch("hepta.hia_core_api.verify_core_optimization", side_effect=checking):
            code, report = self.invoke(affine(9), affine(9), SCALAR_CFG_PROFILE)
        self.assertEqual(code, 2)
        self.assertNotIn("verified", json.dumps(report))

    def test_discovery_projects_the_same_closed_declaration(self):
        from hepta.cli import HIA_AGENT_ACTIONS, agent_capabilities
        from hepta.hia_language_registry import language_registry
        from hepta.hia_routes import route_inventory
        from hepta.hia_optimization import optimization_entrypoints, optimization_profiles
        declared = optimization_entrypoints()
        self.assertEqual(declared["profiles"], [row["profile"] for row in optimization_profiles()])
        self.assertEqual(language_registry()["optimization_entrypoints"], declared)
        from hepta.hia_language_registry import render_language_reference
        rendered = render_language_reference()
        self.assertIn("hia verify-optimization BEFORE", rendered)
        self.assertIn(declared["sdk"]["entry"], rendered)
        self.assertEqual(route_inventory()["optimization_entrypoints"], declared)
        caps = agent_capabilities()
        self.assertEqual(caps["optimization_entrypoints"], declared)
        self.assertIn(declared["cli"]["action"], caps["hosted_additional_actions"])
        self.assertNotIn(declared["cli"]["action"], HIA_AGENT_ACTIONS)
        self.assertFalse(declared["cli"]["native_cli_supported"])
        self.assertFalse(declared["core_equivalence_implies_backend_refinement"])
        declared["profiles"].clear()
        self.assertEqual(len(optimization_entrypoints()["profiles"]), 3)

    def test_sdk_direct_backend_binds_the_requested_profile_and_final_elf(self):
        from hashlib import sha256
        from hepta.hia_core_api import build_optimized_core_direct
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, fold_constants
        from tests.test_hia_optimization_scalar_cfg import foldable_scalar_calls
        original = foldable_scalar_calls(9)
        changed, _ = fold_constants(original)
        output = self.directory / "modern-call.so"
        report = build_optimized_core_direct(original, changed, output, kind="shared",
            required_profile=SCALAR_CFG_PROFILE, machine_validation="safe-core-scalar-calls",
            timeout_seconds=60)
        self.assertEqual(report["verification"]["required_profile"], SCALAR_CFG_PROFILE)
        self.assertEqual(report["binding"]["profile"], SCALAR_CFG_PROFILE)
        actual_hash = sha256(output.read_bytes()).hexdigest()
        self.assertEqual(report["binding"]["artifact_sha256"], actual_hash)
        self.assertEqual(report["machine_validation"]["subject"]["final_image_sha256"], actual_hash)
        self.assertTrue(report["machine_validation"]["complete"])
        self.assertTrue(report["claims"]["independent_final_image_refinement_checked"])
        self.assertFalse(report["claims"]["backend_refinement_proved"])
        self.assertFalse(report["claims"]["native_execution_qualified"])

    def test_sdk_backend_mismatch_and_machine_domain_refuse_without_publication(self):
        from hepta.hia_core_api import build_optimized_core_direct
        from hepta.hia_optimization import SCALAR_CFG_PROFILE, RESOURCE_V89_PROFILE, OptimizationRejected, fold_constants
        from tests.test_hia_optimization_scalar_cfg import affine, foldable_scalar_calls
        output = self.directory / "refused.o"
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("emission")):
            with self.assertRaises(OptimizationRejected):
                build_optimized_core_direct(affine(9), affine(9), output,
                                             required_profile=RESOURCE_V89_PROFILE)
        self.assertFalse(output.exists())
        original = foldable_scalar_calls(9, "i32")
        candidate, _ = fold_constants(original)
        self.assertEqual(self.sdk()(original, candidate, profile=SCALAR_CFG_PROFILE)["status"], "verified")
        output = self.directory / "signed-refused.so"
        with self.assertRaises(OptimizationRejected):
            build_optimized_core_direct(original, candidate, output, kind="shared",
                required_profile=SCALAR_CFG_PROFILE, machine_validation="safe-core-scalar-calls",
                timeout_seconds=60)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
