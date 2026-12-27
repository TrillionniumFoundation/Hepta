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
        interfaces = registry["module_interfaces"]
        self.assertEqual(interfaces, module_interface_profile())
        self.assertTrue(layers["frontend"]["module_interfaces"]["MCP_available"])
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

    def test_selected_typed_projection_requires_both_workspace_formats(self):
        from hepta.hia_language_registry import selected_capabilities
        from hepta.hia_typed_workspace_producer import INPUT_FORMATS, PROFILE, TARGET
        registry = language_registry()
        backend = {"profile": PROFILE, "core_schemas": ["hepta.hia.program.v8"],
                   "candidate_import_format": INPUT_FORMATS[0], "candidate_import_formats": list(INPUT_FORMATS),
                   "output_kinds": ["executable"], "universal_backend_refinement_proved": False}
        bodies = {"backend": backend, "target": {"triple": TARGET},
                  "compiler": {"backend": "hia-native-typed-modules"}, "plan": {"supported_schemas": []},
                  "validation": {"core_admission": "fixture", "supported_claims": ["core_admission"]}}
        references = {name: {"id": name, "sha256": "a" * 64} for name in bodies}

        def project():
            return selected_capabilities(registry=registry, bodies=bodies, profiles=references,
                profile_artifacts=references, target_execution_permitted=False)

        selected = project()
        self.assertEqual(selected["frontend"]["source_formats"], list(INPUT_FORMATS))
        self.assertTrue(selected["frontend"]["module_interface_wrapper_available"])
        self.assertEqual(selected["frontend"]["assembly_core_schemas"], [])
        self.assertFalse(selected["execution"]["selected_profile_permits_target_execution"])
        self.assertFalse(selected["execution"]["execution_authority_granted"])
        self.assertEqual(selected["proof"]["validation"]["declaration"]["supported_claims"],
                         ["core_admission"])
        for formats in ([], [INPUT_FORMATS[0]], [*INPUT_FORMATS, "core-json"], [*INPUT_FORMATS, INPUT_FORMATS[0]]):
            with self.subTest(formats=formats), patch.dict(backend, candidate_import_formats=formats), \
                    self.assertRaisesRegex(RuntimeError, "Typed workspace"):
                project()
        with patch.dict(backend, candidate_import_format="core-json"), \
                self.assertRaisesRegex(RuntimeError, "Typed workspace"):
            project()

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
                        self.assertNotIn("module-workspace-json.v1", selected_caps["frontend"]["source_formats"])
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
                self.assertEqual(json.loads(raw),language_registry())
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()
