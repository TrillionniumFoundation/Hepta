"""CLI and Agent discovery agree with the implementation declarations."""
from copy import deepcopy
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
from hepta.hia_module_package import module_package_profile
from hepta.hia_optimization import optimization_profiles
from hepta.hia_routes import route_inventory

ROOT = Path(__file__).resolve().parents[1]


class LanguageRegistryTests(unittest.TestCase):
    def test_live_profiles_without_native_execution(self):
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            value = language_registry()
            self.assertEqual(value["build_profiles"], build_profiles())
            self.assertEqual(value["module_interfaces"], module_interface_profile())
            self.assertEqual(value["module_packages"], module_package_profile())
            self.assertEqual(value["capability_layers"]["frontend"]["module_packages"], module_package_profile())
            self.assertEqual(value["optimization_profiles"], optimization_profiles())
            self.assertEqual(agent_capabilities()["language_registry"], value)
            self.assertEqual(route_inventory()["optimization_profiles"][1:], optimization_profiles())
        expected = value.pop("registry_sha256")
        self.assertEqual(expected, sha256(json.dumps(value,sort_keys=True,
            separators=(",",":"),allow_nan=False).encode()).hexdigest())

    def test_target_bound_plan_discovery_keeps_legacy_x86_and_actual_arm_scope(self):
        from hepta.hia_machine_plan import LAYOUT_V1, MACHINE_V2, MACHINE_V3, MACHINE_V4, MACHINE_V5
        from hepta import hia_aarch64_machine_plan as arm
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            registry = language_registry()
            declaration = registry["machine_plans"]
            self.assertEqual({key: declaration[key] for key in (
                "separate_from_portable_core", "core_changes_implied", "target",
                "schemas", "selector", "arm_register_plans_supported")}, {
                "separate_from_portable_core": True, "core_changes_implied": False,
                "target": "x86_64-unknown-linux-gnu",
                "schemas": [LAYOUT_V1, MACHINE_V2, MACHINE_V3, MACHINE_V4, MACHINE_V5],
                "selector": "explicit machine_plan build option",
                "arm_register_plans_supported": False})
            targets = declaration["target_profiles"]
            self.assertEqual(set(targets), {"x86_64-unknown-linux-gnu", arm.TARGET})
            self.assertEqual(targets["x86_64-unknown-linux-gnu"]["schemas"], declaration["schemas"])
            selected = targets[arm.TARGET]
            self.assertEqual(selected["target"], arm.TARGET)
            self.assertEqual(selected["schemas"], [arm.SCHEMA])
            self.assertEqual(selected["build_profile"], "aarch64-direct")
            actual = build_profiles()[selected["build_profile"]]
            self.assertEqual(selected["backend_profile"], actual["profile"])
            self.assertEqual(selected["plan"], actual["machine_plan"])
            self.assertEqual(selected["plan"]["abi_profiles"], [arm.SCALAR_ABI, arm.BORROWED_ABI])
            self.assertEqual(selected["plan"]["function_alignments"], sorted(arm.ALIGNMENTS))
            self.assertFalse(selected["plan"]["instruction_selection"])
            self.assertFalse(selected["plan"]["value_registers"])
            self.assertEqual(registry["capability_layers"]["machine_plans"], declaration)
            self.assertEqual(agent_capabilities()["language_registry"]["machine_plans"], declaration)
            self.assertFalse(registry["authority"]["registry_grants_admission"])
            self.assertFalse(registry["authority"]["registry_grants_execution"])

    def test_mcp_projection_preserves_all_application_contracts(self):
        current, digest = catalog()
        projected = mcp_schema_projection()
        self.assertEqual(projected["tools"], current["tools"])
        self.assertEqual(projected["catalog_sha256"], digest)
        self.assertEqual(len(projected["tools"]), 12)
        projected["tools"].clear()
        self.assertEqual(len(mcp_schema_projection()["tools"]), 12)

    def test_assembly_catalog_drift_refuses_discovery(self):
        original = mcp_schema_projection()
        for added in (False, True):
            projection = deepcopy(original)
            tool = next(row for row in projection["tools"] if row["name"] == "hia_candidate")
            formats = tool["inputSchema"]["properties"]["change"]["oneOf"][0]["properties"]["format"]["enum"]
            if added:
                formats.append("hia-asm.v999")
            else:
                formats.remove("hia-asm.v2")
            with self.subTest(added=added), patch(
                    "hepta.hia_language_registry.mcp_schema_projection", return_value=projection):
                with self.assertRaisesRegex(RuntimeError, "public assembly formats differ"):
                    language_registry()

    def test_module_prose_describes_the_actual_compile_only_mcp_route(self):
        imported = language_registry()["module_interfaces"]["MCP_import"]
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            text = render_language_reference().split("## Module interfaces", 1)[1].split("## Composite", 1)[0]
        for field in ("format", "producer_profile", "target"):
            self.assertIn(imported[field], text)
        self.assertIn(str(imported["max_modules"]) + " modules", text)
        self.assertIn("compile-only", text)
        self.assertNotIn("not yet an MCP producer", text)

    def test_module_catalog_and_producer_declaration_drift_refuse_discovery(self):
        for omitted in ("module-workspace-json.v1", "core-workspace-json.v1"):
            projected = mcp_schema_projection()
            candidate = next(row for row in projected["tools"] if row["name"] == "hia_candidate")
            imported = next(row for row in candidate["inputSchema"]["properties"]["change"]["oneOf"]
                            if row["properties"]["kind"].get("const") == "import")
            imported["properties"]["format"]["enum"].remove(omitted)
            with self.subTest(omitted=omitted), patch(
                    "hepta.hia_language_registry.mcp_schema_projection", return_value=projected), \
                    self.assertRaisesRegex(RuntimeError, "Typed MCP producer"):
                language_registry()
        mutations = {"format": "core-json", "producer_profile": "another-producer",
                     "target": "aarch64-linux-android", "max_modules": True,
                     "operator_selection_required": False, "compile_only": False,
                     "whole_native_delivery_qualified": True}
        for field, replacement in mutations.items():
            modules = module_interface_profile()
            modules["MCP_import"][field] = replacement
            with self.subTest(field=field), patch(
                    "hepta.hia_module_interface.module_interface_profile", return_value=modules), \
                    self.assertRaisesRegex(RuntimeError, "Typed MCP producer"):
                language_registry()
        with patch("hepta.hia_typed_workspace_producer.INPUT_FORMATS", ("core-workspace-json.v1",)), \
                self.assertRaisesRegex(RuntimeError, "Typed MCP producer"):
            language_registry()

    def test_layers_preserve_frontend_compiler_and_target_boundaries(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_assembly_native_profile import native_assembly_frontend_profile
        from hepta.hia_typed_workspace_producer import (
            INPUT_FORMATS, PROFILE as TYPED_PROFILE, TARGET as TYPED_TARGET)
        source = ("hia-asm.v2 hepta.hia.program.v9 source_version\n"
                  "fn identity(value:u8) -> (u8) effects() entry(start)\n"
                  "block start(*)\nret(value)\nend\n")
        canonical = render_assembly(assemble_program(source))
        self.assertTrue(canonical.startswith("hia-asm.v1 hepta.hia.program.v9 "))
        registry = language_registry()
        layers = registry["capability_layers"]
        self.assertIn("hia-asm.v2", layers["frontend"]["assembly"]["source_formats"])
        self.assertEqual(layers["frontend"]["assembly"]["canonical_output_format"], "hia-asm.v1")
        self.assertEqual(layers["frontend"]["native_stdio"], native_assembly_frontend_profile())
        self.assertFalse(layers["frontend"]["native_stdio"]["default_mcp_selected"])
        self.assertFalse(layers["frontend"]["native_stdio"]["installed_worker_handler"])
        self.assertEqual(layers["compiler"]["selfhost"]["core_schemas"],
                         registry["build_profiles"]["selfhost"]["core_schemas"])
        self.assertTrue(layers["compiler"]["selfhost"]["hosted_admission_and_publication"])
        modules = layers["frontend"]["module_interfaces"]
        self.assertTrue(modules["MCP_available"])
        self.assertTrue(modules["MCP_import"]["operator_selection_required"])
        self.assertTrue(modules["MCP_import"]["compile_only"])
        self.assertFalse(modules["MCP_import"]["whole_native_delivery_qualified"])
        interfaces = registry["module_interfaces"]
        self.assertEqual(interfaces, module_interface_profile())
        self.assertTrue(interfaces["MCP_available"])
        selected_import = interfaces["MCP_import"]
        candidate = next(tool for tool in catalog()[0]["tools"] if tool["name"] == "hia_candidate")
        import_formats = candidate["inputSchema"]["properties"]["change"]["oneOf"][0]["properties"]["format"]["enum"]
        self.assertIn(selected_import["format"], import_formats)
        self.assertIn(selected_import["format"], INPUT_FORMATS)
        self.assertIn("core-workspace-json.v1", import_formats)
        self.assertEqual(selected_import["producer_profile"], TYPED_PROFILE)
        self.assertEqual(selected_import["target"], TYPED_TARGET)
        self.assertTrue(selected_import["operator_selection_required"])
        self.assertTrue(selected_import["compile_only"])
        self.assertFalse(selected_import["whole_native_delivery_qualified"])
        self.assertFalse(interfaces["interface_record_grants_execution_authority"])
        self.assertFalse(interfaces["backend_refinement_proved"])
        self.assertFalse(layers["machine_plans"]["arm_register_plans_supported"])
        for name, row in layers["backend"].items():
            self.assertFalse(row["native_execution_qualified"], name)
            self.assertFalse(row["backend_refinement_proved"], name)
            if row["isa"] == "AArch64":
                self.assertEqual(row["kinds"], ["object"])
        proof = layers["proof"]["machine_profiles"][0]
        self.assertEqual(proof["core_schemas"], registry["machine_proof_profiles"][0]["scope"]["core_schemas"])
        self.assertFalse(layers["proof"]["schema_implies_proof"])

    def test_selected_manifest_matches_real_default_and_arm_tool_boundaries(self):
        from hepta.hia_hosted_scalar_producer import (
            ANDROID_PROFILE, MACOS_PROFILE, hosted_scalar_producer_scope)
        from hepta.hia_agent_store import AgentRejected
        from tests.test_hia_agent_tool_discovery import DiscoveredClient
        with tempfile.TemporaryDirectory(prefix="hia-selected-capabilities-") as folder:
            for index, selected in enumerate((None, MACOS_PROFILE, ANDROID_PROFILE)):
                with self.subTest(selected=selected), hosted_scalar_producer_scope(selected), \
                     patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
                    service = HIAAgentService(Path(folder) / str(index))
                    try:
                        client = DiscoveredClient(service.call, page_bytes=8192)
                        manifest = client.manifest
                        self.assertEqual(manifest["schema"], "hepta.hia.agent.manifest.v1")
                        package_guide = manifest["resources"]["module_packages_guide"]
                        language = client.call("hia_describe", {"section": "language"})["result"]
                        self.assertIn(package_guide, language["resources"])
                        self.assertEqual(client.read(package_guide),
                                         (ROOT / "docs/HIA_MODULE_PACKAGES.md").read_bytes())
                        selected_caps = manifest["selected_capabilities"]
                        self.assertFalse(selected_caps["frontend"]["native_stdio_frontend_selected"])
                        self.assertFalse(selected_caps["frontend"]["module_interface_wrapper_available"])
                        for name in ("compiler", "backend"):
                            self.assertEqual(selected_caps[name]["profile"], manifest["profiles"][name])
                            self.assertEqual(selected_caps[name]["manifest"], manifest["profile_manifests"][name])
                        backend = json.loads(client.read(manifest["profile_manifests"]["backend"]))
                        self.assertEqual(selected_caps["backend"]["core_schemas"], backend["core_schemas"])
                        for name, proof in selected_caps["proof"].items():
                            actual = json.loads(client.read(proof["manifest"]))
                            actual.pop("implementation", None)
                            actual.pop("catalog_sha256", None)
                            self.assertEqual(proof["declaration"], actual)
                        self.assertEqual(selected_caps["execution"]["selected_profile_permits_target_execution"],
                                         selected is None)
                        self.assertFalse(selected_caps["execution"]["execution_authority_granted"])
                        if selected is not None:
                            self.assertEqual(selected_caps["backend"]["output_kinds"], ["object"])
                            self.assertEqual(selected_caps["backend"]["machine_plan_schemas"], [])
                            self.assertIsNone(selected_caps["backend"]["machine_plan_target"])
                            self.assertEqual(selected_caps["proof"]["validation"]["declaration"]["supported_claims"],
                                             ["core_admission"])
                            observed = client.call("hia_slot_status", client.arguments(target_slot="uncreated"))["result"]
                            self.assertFalse(observed["present"])
                            self.assertFalse(observed["native_observation"]["execution_authority_granted"])
                            with self.assertRaises(AgentRejected) as rejected:
                                service.acquire_slot("uncreated")
                            self.assertEqual(rejected.exception.code, "E_HIA_HOSTED_SCALAR_PROFILE")
                    finally:
                        service.close()

    def test_local_package_discovery_preserves_graph_and_tool_boundaries(self):
        from hepta.hia_module_package_resolution import module_package_profile as package_graph_profile
        with patch("subprocess.Popen", side_effect=AssertionError("package discovery launched a process")):
            value = language_registry()
        module = value["capability_layers"]["frontend"]["module_interfaces"]
        package = module["local_package_resolution"]
        self.assertTrue(module["package_filesystem_resolution"])
        self.assertEqual(package, package_graph_profile())
        mixed = value["module_packages"]
        self.assertEqual(mixed, module_package_profile())
        for field in ("profile", "package_schema", "lock_schema"):
            self.assertNotEqual(package[field], mixed[field])
        self.assertEqual(package["resolve_api"],
                         "hepta.hia_module_package_resolution.resolve_module_package")
        self.assertEqual(mixed["create_lock_api"],
                         "hepta.hia_module_package.create_module_package_lock")
        self.assertIsNone(mixed["MCP_import_format"])
        self.assertIn(package["MCP_input_format"], value["mcp"]["candidate_import_formats"])
        self.assertEqual(package["MCP_input_format"], module["MCP_import"]["format"])
        self.assertTrue(package["native_graph_resolution_required"])
        self.assertFalse(package["MCP_package_filesystem_access"])
        self.assertFalse(package["execution_authority_granted"])
        self.assertFalse(package["nominal_type_linking"])

    def test_selected_import_projection_keeps_all_declared_formats_and_refuses_drift(self):
        from hepta.hia_language_registry import selected_capabilities
        from hepta.hia_typed_workspace_producer import INPUT_FORMATS
        from tests.test_hia_agent_tool_discovery import DiscoveredClient
        with tempfile.TemporaryDirectory(prefix="hia-selected-import-projection-") as folder:
            service = HIAAgentService(Path(folder) / "state")
            try:
                client = DiscoveredClient(service.call, page_bytes=8192)
                manifest = client.manifest
                bodies = {name: json.loads(client.read(reference))
                          for name, reference in manifest["profile_manifests"].items()}
                bodies["backend"]["candidate_import_format"] = INPUT_FORMATS[0]
                bodies["backend"]["candidate_import_formats"] = list(INPUT_FORMATS)
                options = {"registry": language_registry(), "bodies": bodies,
                    "profiles": manifest["profiles"], "profile_artifacts": manifest["profile_manifests"],
                    "target_execution_permitted": False}
                projected = selected_capabilities(**options)
                self.assertEqual(projected["frontend"]["source_formats"], list(INPUT_FORMATS))
                self.assertTrue(projected["frontend"]["module_interface_wrapper_available"])
                self.assertEqual(projected["frontend"]["assembly_core_schemas"], [])
                self.assertFalse(projected["execution"]["execution_authority_granted"])
                for formats in ([], [INPUT_FORMATS[0], INPUT_FORMATS[0]],
                                [INPUT_FORMATS[1]], "core-workspace-json.v1", [True],
                                [INPUT_FORMATS[0], "module-workspace-json.v999"]):
                    with self.subTest(formats=formats):
                        bodies["backend"]["candidate_import_formats"] = formats
                        with self.assertRaisesRegex(RuntimeError, "frontend"):
                            selected_capabilities(**options)
            finally:
                service.close()

    def test_generated_projection_and_current_capacity_are_fresh(self):
        from tools.generate_hia_language_registry import outputs
        for name, expected in outputs().items():
            with self.subTest(path=name):
                self.assertEqual((ROOT / name).read_text(encoding="utf-8"), expected,
                                 "regenerate language/capacity projections after source changes")

    def test_capacity_counts_current_source_and_preserves_surrounding_status(self):
        from hepta.hia_program_selfhost import SOURCE_FILES, KEYWORD_COMPONENT_SOURCES
        from tools.generate_hia_language_registry import (
            CAPACITY_START, CAPACITY_END, update_compiler_capacity)
        source = ("hia-asm.v1 hepta.hia.program.v8 sample\n"
                  "fn identity(value:u8) -> (u8) effects() entry(start)\n"
                  "block start(value:u8)\nret(value)\nend\n")
        with tempfile.TemporaryDirectory(prefix="hia-capacity-source-") as folder:
            root = Path(folder)
            paths = (SOURCE_FILES[0], dict(KEYWORD_COMPONENT_SOURCES)["semantic"])
            for name in paths:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")
            current = "before\n" + CAPACITY_START + "stale statistics" + CAPACITY_END + "\nafter\n"
            first = update_compiler_capacity(current, root)
            self.assertTrue(first.startswith("before\n"))
            self.assertTrue(first.endswith("\nafter\n"))
            self.assertIn("| 1 / 128 | 1 / 1,536 | 0 / 8,192 |", first)
            (root / paths[0]).write_text(source.replace("ret(value)",
                'unused:u8 = const() {"value":1}\nret(value)'), encoding="utf-8")
            changed = update_compiler_capacity(first, root)
            self.assertNotEqual(changed, first)
            self.assertIn("| 1 / 128 | 1 / 1,536 | 1 / 8,192 |", changed)
            with self.assertRaisesRegex(ValueError, "one compiler-capacity"):
                update_compiler_capacity(current + CAPACITY_END, root)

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
                discovered = json.loads(raw)
                self.assertEqual(discovered, language_registry())
                from hepta.hia_aarch64_machine_plan import SCHEMA, TARGET
                plans = discovered["machine_plans"]["target_profiles"]
                self.assertEqual(plans[TARGET]["schemas"], [SCHEMA])
                self.assertEqual(plans[TARGET]["build_profile"], "aarch64-direct")
                self.assertEqual(discovered["capability_layers"]["machine_plans"], discovered["machine_plans"])
                # Availability in the registry cannot enlarge this default worker's plan contract.
                from tests.test_hia_agent_tool_discovery import DiscoveredClient
                client = DiscoveredClient(service.call, page_bytes=8192)
                selected = client.manifest["selected_capabilities"]["backend"]
                self.assertEqual(selected["machine_plan_target"], "x86_64-unknown-linux-gnu")
                self.assertNotIn(SCHEMA, selected["machine_plan_schemas"])
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()
