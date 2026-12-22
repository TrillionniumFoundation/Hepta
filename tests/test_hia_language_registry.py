"""CLI and Agent discovery agree with the implementation declarations."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from hepta.cli import agent_capabilities
from hepta.hia_agent_contract import catalog
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_core_api import build_profiles
from hepta.hia_language_registry import language_registry, mcp_schema_projection, render_language_reference
from hepta.hia_module_interface import module_interface_profile
from hepta.hia_optimization import optimization_profiles
from hepta.hia_routes import route_inventory


class LanguageRegistryTests(unittest.TestCase):
    def test_direct_build_selections_share_the_closed_machine_scope(self):
        from hepta import hia_optimization as optimization
        from hepta.hia_safe_core_discovery import scalar_call_validation_description
        describe = getattr(optimization, "optimized_direct_build_profile", None)
        self.assertTrue(callable(describe), "the actual direct builder needs discoverable selections")
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")), \
                patch("hepta.hia_safe_core.validate_safe_core_artifact",
                      side_effect=AssertionError("discovery invoked a proof")), \
                patch.object(optimization, "require_verified", side_effect=AssertionError("discovery admitted Core")):
            profile = describe()
            self.assertEqual(language_registry()["optimized_direct_build"], profile)
            self.assertEqual(route_inventory()["optimized_direct_build"], profile)
            self.assertEqual(agent_capabilities()["language_registry"]["optimized_direct_build"], profile)
            rows = {row["machine_validation"]: row for row in profile["selections"]}
            self.assertEqual(tuple(rows), ("none", "safe-core", "safe-core-scalar-calls"))
            self.assertEqual(profile["default"], "none")
            self.assertEqual(rows["none"]["kinds"], ["object", "shared"])
            self.assertFalse(rows["none"]["independent_final_image_check_required"])
            self.assertIsNone(rows["none"]["model"])
            single = rows["safe-core"]
            self.assertEqual(single["kinds"], ["shared"])
            self.assertEqual(single["model"]["selection_by_core_schema"], {
                **{"hepta.hia.program.v" + str(version): {"profile_version": 2}
                   for version in range(1, 9)}, "hepta.hia.program.v9": {"profile_version": 3}})
            self.assertEqual(single["model"]["foreign_buffer_exports"], [])
            self.assertEqual(single["model"]["borrowed_ranges_exposed_by_builder"], 0)
            self.assertFalse(single["model"]["loops_supported"])
            self.assertNotIn("call", single["model"]["scalar_operations"])
            calls = rows["safe-core-scalar-calls"]
            self.assertEqual(calls["kinds"], ["shared"])
            self.assertTrue(calls["independent_final_image_check_required"])
            self.assertTrue(calls["unsupported_required_model_prevents_publication"])
            self.assertEqual(calls["model"], scalar_call_validation_description())
            self.assertEqual(calls["model"]["scope"]["core_schemas"],
                             ["hepta.hia.program.v8", "hepta.hia.program.v9"])
            self.assertEqual(calls["model"]["scope"]["minimum_functions"], 2)
            self.assertEqual(calls["model"]["limits"]["functions"], 4)
            self.assertEqual(calls["model"]["scope"]["blocks_per_function"], 1)
            self.assertFalse(calls["model"]["available_via_hia_verify"])
            self.assertFalse(calls["model"]["proof_receipt_consumable_via_hia_evaluate_or_hia_adopt"])
            for key in ("structural_profile_implies_machine_support", "selection_by_program_shape",
                        "receipt_grants_admission", "receipt_grants_execution", "backend_refinement_proved",
                        "whole_language_soundness_proved", "native_execution_qualified", "loaded_bytes_bound",
                        "performance_proved", "fallback_used"):
                self.assertIs(profile[key], False, key)
            for structural in optimization_profiles():
                linked = structural["direct_build_machine_validation"]
                self.assertEqual(linked["option"], profile["selector"])
                self.assertEqual(linked["choices"], list(rows))
                self.assertFalse(linked["structural_profile_implies_machine_support"])
            reference = render_language_reference()
            for selector in rows:
                self.assertIn("| " + selector + " |", reference)
            calls["model"]["scope"]["minimum_functions"] = 1
            rows["none"]["kinds"].append("static")
            fresh = describe()["selections"]
            self.assertEqual(fresh[0]["kinds"], ["object", "shared"])
            self.assertEqual(fresh[2]["model"]["scope"]["minimum_functions"], 2)

    def test_a_new_selector_declaration_cannot_silently_choose_a_model(self):
        from hepta import hia_optimization as optimization
        choices = optimization._DIRECT_MACHINE_VALIDATION_CHOICES
        with patch.object(optimization, "_DIRECT_MACHINE_VALIDATION_CHOICES",
                          (*choices, ("unreviewed", ("shared",), "not-a-model"))), \
                patch.object(optimization, "verify_program", side_effect=AssertionError("unreviewed selection reached Core admission")):
            with self.assertRaisesRegex(optimization.OptimizationRejected, "undeclared machine model"):
                optimization.optimized_direct_build_profile()
            with tempfile.TemporaryDirectory() as directory:
                destination = Path(directory) / "not-published.so"
                with self.assertRaisesRegex(optimization.OptimizationRejected, "undeclared machine model"):
                    optimization.build_optimized_direct({}, {}, destination, kind="shared",
                                                        machine_validation="unreviewed")
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_live_profiles_without_native_execution(self):
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            value = language_registry()
            self.assertEqual(value["build_profiles"], build_profiles())
            self.assertEqual(value["module_interfaces"], module_interface_profile())
            self.assertEqual(value["optimization_profiles"], optimization_profiles())
            self.assertEqual(agent_capabilities()["language_registry"], value)
            self.assertEqual(route_inventory()["optimization_profiles"][1:], optimization_profiles())
        expected = value.pop("registry_sha256")
        self.assertEqual(expected, sha256(json.dumps(value,sort_keys=True,
            separators=(",",":"),allow_nan=False).encode()).hexdigest())

    def test_mcp_projection_preserves_all_application_contracts(self):
        current, digest = catalog()
        projected = mcp_schema_projection()
        self.assertEqual(projected["tools"], current["tools"])
        self.assertEqual(projected["catalog_sha256"], digest)
        self.assertEqual(len(projected["tools"]), 12)
        projected["tools"].clear()
        self.assertEqual(len(mcp_schema_projection()["tools"]), 12)

    def test_actual_agent_describe_contains_exact_registry_bytes(self):
        with tempfile.TemporaryDirectory(prefix="hia-language-registry-") as folder:
            service = HIAAgentService(Path(folder) / "state")
            try:
                response = service.call("hia_describe", {"section":"language"})
                self.assertEqual(response["status"],"completed",response)
                reference = service.resources["language_registry"]
                self.assertIn(reference,response["result"]["resources"])
                raw,_ = service.store.get(reference)
                self.assertEqual(sha256(raw).hexdigest(),reference["sha256"])
                self.assertEqual(json.loads(raw),language_registry())
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()
