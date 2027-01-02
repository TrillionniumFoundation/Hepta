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
    def test_versioned_opcode_projection_matches_every_existing_checker_catalog(self):
        from hepta.hia_language_registry import opcode_schema_projection, opcode_document_projections
        from hepta.hia_opcodes import OpcodeRejected, opcode_catalog
        from hepta.hia_schema import schema_registry
        with patch("subprocess.Popen", side_effect=AssertionError("catalog discovery launched a process")):
            registry = language_registry()
            index = registry["opcode_catalogs"]
            schemas = {row["schema"] for row in schema_registry()["primitive"]}
            self.assertEqual(set(index["versions"]), schemas)
            for schema in sorted(schemas):
                with self.subTest(schema=schema):
                    expected = json.loads(json.dumps(opcode_catalog(schema)))
                    actual = opcode_schema_projection(schema)
                    self.assertEqual(actual, expected)
                    row = index["versions"][schema]
                    self.assertEqual(row["catalog_schema"], actual["schema"])
                    self.assertEqual(row["profile"], actual["profile"])
                    self.assertEqual(row["catalog_sha256"], actual["catalog_sha256"])
                    self.assertEqual(row["instruction_count"], len(actual["instructions"]))
                    self.assertEqual(row["terminator_count"], len(actual["terminators"]))
                    actual["instructions"].clear()
                    self.assertEqual(opcode_schema_projection(schema), expected)
            for name, text in opcode_document_projections().items():
                self.assertEqual((ROOT / name).read_text(), text)
            with self.assertRaises(OpcodeRejected):
                opcode_schema_projection("hepta.hia.program.v999")
        self.assertFalse(index["registry_grants_admission"])
        self.assertFalse(index["registry_grants_execution"])

    def test_machine_plan_matrix_retains_existing_target_bound_declarations(self):
        from hepta.hia_machine_plan_aarch64 import SCHEMA, REGISTER_SCHEMA, TARGET, ALIGNMENTS
        with patch("subprocess.Popen", side_effect=AssertionError("plan discovery launched a process")):
            registry = language_registry()
            plans = registry["machine_plans"]
            profiles = build_profiles()
            expected = {name: {"target": row["target"], "declaration": row["machine_plan"]}
                        for name, row in profiles.items() if "machine_plan" in row}
            self.assertEqual(plans["backend_profiles"], expected)
            arm = plans["backend_profiles"]["aarch64-direct"]
            self.assertEqual(arm["target"], TARGET)
            self.assertEqual(arm["declaration"]["schemas"], [SCHEMA, REGISTER_SCHEMA])
            self.assertEqual(arm["declaration"]["function_alignment"], sorted(ALIGNMENTS))
            self.assertTrue(arm["declaration"]["register_assignment"])
            self.assertFalse(arm["declaration"]["native_cli_supported"])
            self.assertFalse(arm["declaration"]["native_cli_fallback"])
            self.assertEqual(plans["target"], "x86_64-unknown-linux-gnu")
            self.assertTrue(plans["arm_register_plans_supported"])
            self.assertFalse(arm["declaration"]["register_allocation"]["backend_refinement_proved"])
            arm["declaration"]["schemas"].clear()
            self.assertEqual(language_registry()["machine_plans"]["backend_profiles"], expected)
            reference = render_language_reference()
            self.assertIn("| aarch64-direct | " + TARGET + " |", reference)
            self.assertIn(SCHEMA, reference)

    def test_direct_build_selections_share_the_closed_machine_scope(self):
        from hepta import hia_optimization as optimization
        from hepta.hia_safe_core_discovery import (
            borrowed_word64_call_validation_description, scalar_call_validation_description,
            checked_shift_validation_description)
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
            self.assertEqual(tuple(rows), (
                "none", "safe-core", "safe-core-scalar-calls", "safe-core-word64-calls",
                "safe-core-checked-shifts"))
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
            word_calls = rows["safe-core-word64-calls"]
            self.assertEqual(word_calls["kinds"], ["shared"])
            self.assertTrue(word_calls["independent_final_image_check_required"])
            self.assertTrue(word_calls["unsupported_required_model_prevents_publication"])
            self.assertEqual(word_calls["required_keyword_argument"], "foreign_buffer_exports")
            self.assertEqual(word_calls["foreign_buffer_exports"],
                             "exact immutable ((entry_name, maximum_bytes),) tuple; no inferred range or entry")
            self.assertEqual(word_calls["model"], borrowed_word64_call_validation_description())
            self.assertEqual(word_calls["model"]["scope"]["core_schemas"], ["hepta.hia.program.v9"])
            self.assertEqual(word_calls["model"]["scope"]["minimum_functions"], 2)
            self.assertEqual(word_calls["model"]["limits"]["functions"], 4)
            for key in ("straight_line_functions_required", "acyclic_call_graph_required",
                        "every_function_reachable_required", "unchanged_borrowed_range_required"):
                self.assertIs(word_calls["model"]["scope"][key], True, key)
            self.assertEqual(word_calls["model"]["scope"]["terminators"], ["ret", "trap"])
            for excluded in ("owned memory", "recursive calls", "branching function calls",
                             "loops", "returned borrowed values"):
                self.assertIn(excluded, word_calls["model"]["excluded"])
            for key in ("available_via_hia_verify",
                        "proof_receipt_consumable_via_hia_evaluate_or_hia_adopt",
                        "execution_authority_granted", "whole_language_soundness_proved"):
                self.assertIs(word_calls["model"][key], False, key)
            shifts = rows["safe-core-checked-shifts"]
            self.assertEqual(shifts["kinds"], ["shared"])
            self.assertTrue(shifts["independent_final_image_check_required"])
            self.assertTrue(shifts["unsupported_required_model_prevents_publication"])
            self.assertEqual(shifts["model"], checked_shift_validation_description())
            self.assertEqual(shifts["model"]["scope"]["core_schemas"],
                             ["hepta.hia.program.v8", "hepta.hia.program.v9"])
            self.assertEqual(shifts["model"]["scope"]["functions"], 1)
            self.assertEqual(shifts["model"]["limits"]["operations"], 64)
            self.assertEqual(shifts["model"]["limits"]["borrowed_ranges"], 0)
            self.assertTrue(shifts["model"]["scope"]["checked_shift_required"])
            self.assertTrue(shifts["model"]["scope"]["acyclic_cfg_required"])
            for key in ("available_via_hia_verify",
                        "proof_receipt_consumable_via_hia_evaluate_or_hia_adopt",
                        "execution_authority_granted", "whole_language_soundness_proved",
                        "prefix_verified_accepted"):
                self.assertIs(shifts["model"][key], False, key)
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
            shifts["model"]["scope"]["functions"] = 999
            shifts["model"]["limits"]["operations"] = 999
            word_calls["model"]["scope"]["minimum_functions"] = 1
            word_calls["model"]["excluded"].clear()
            calls["model"]["scope"]["minimum_functions"] = 1
            rows["none"]["kinds"].append("static")
            fresh = describe()["selections"]
            self.assertEqual(fresh[0]["kinds"], ["object", "shared"])
            self.assertEqual(fresh[2]["model"]["scope"]["minimum_functions"], 2)
            self.assertEqual(fresh[3]["model"]["scope"]["minimum_functions"], 2)
            self.assertIn("returned borrowed values", fresh[3]["model"]["excluded"])
            self.assertEqual(fresh[4]["model"], checked_shift_validation_description())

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
        self.assertTrue(layers["frontend"]["module_interfaces"]["MCP_available"])
        modules = registry["module_interfaces"]
        producer = modules["MCP_producer"]
        self.assertEqual(producer["profile"], "hepta.hia.agent.typed-scalar-workspace-elf.v1")
        self.assertEqual(producer["input_format"], "module-workspace-json.v1")
        self.assertEqual(producer["core_schemas"], ["hepta.hia.program.v8"])
        self.assertEqual(producer["targets"], ["x86_64-unknown-linux-gnu"])
        self.assertEqual(producer["kinds"], ["executable"])
        self.assertTrue(producer["operator_selection_required"])
        self.assertFalse(producer["resource_modules_supported"])
        self.assertFalse(producer["generated_program_executed"])
        self.assertTrue(modules["MCP_import"]["compile_only"])
        self.assertFalse(modules["object_source_map"]["MCP_available"])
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
        self.assertTrue(layers["machine_plans"]["arm_register_plans_supported"])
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
                declaration = json.loads(raw)["machine_plans"]["backend_profiles"]["aarch64-direct"]["declaration"]
                self.assertEqual(declaration["register_allocation"]["value_registers"],
                                 ["x19", "x20", "x21", "x22", "x23"])
                self.assertFalse(declaration["register_allocation"]["mcp_emit_supported"])
                self.assertFalse(declaration["register_allocation"]["backend_refinement_proved"])
            finally:
                service.close()


class ModuleProfileRegistryTests(unittest.TestCase):
    def test_module_discovery_is_pure_and_detached(self):
        from hepta.hia_current_module_sources import module_build_profile_registry
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")), \
                patch("importlib.import_module", side_effect=AssertionError("module discovery imported a producer")):
            declared = module_build_profile_registry()
        self.assertEqual(declared["schema"], "hepta.hia.module-build-profiles.v1")
        self.assertEqual([row["key"] for row in declared["profiles"]], [
            "classic-v9", "classic-v9-native-core", "classic-v9-generational",
            "classic-v9-generational-native-core", "classic-v9-generational-native-json-core"])
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            self.assertEqual(language_registry()["module_build_profiles"], declared)
            self.assertEqual(agent_capabilities()["language_registry"]["module_build_profiles"], declared)
            reference = render_language_reference()
        for row in declared["profiles"]:
            self.assertTrue(row["available_in_current_source"])
            self.assertTrue(row["requires_operator_manifest"])
            self.assertEqual(row["core_schemas"], ["hepta.hia.program.v8", "hepta.hia.program.v9"])
            self.assertEqual(row["target"], "x86_64-unknown-linux-gnu")
            self.assertEqual(row["kinds"], ["object"])
            self.assertIn("| " + row["profile"] + " |", reference)
            for key in ("installed_identity_verified", "target_probe_performed", "release_qualified",
                        "execution_authority", "whole_worker_self_hosted", "general_refinement_proved",
                        "default_selected"):
                self.assertIs(row[key], False, key)
        declared["profiles"][0]["core_schemas"].append("future")
        declared["profiles"][0]["profile"] = "changed"
        declared["profiles"].pop()
        fresh = module_build_profile_registry()["profiles"]
        self.assertEqual(len(fresh), 5)
        self.assertEqual(fresh[0]["profile"], "module-built-classic-v9-object-development-v1")
        self.assertEqual(fresh[0]["core_schemas"], ["hepta.hia.program.v8", "hepta.hia.program.v9"])

    def test_declarations_match_actual_implementation_owners(self):
        from importlib import import_module
        from hepta.hia_current_module_sources import current_module_profiles, module_profile_for_producer
        from hepta.hia_producer_scope_state import COMPILER_PRODUCER
        for row in current_module_profiles():
            with self.subTest(profile=row["profile"]):
                implementation = import_module("hepta." + row["producer_module"])
                producer = getattr(implementation, row["producer_class"])
                self.assertEqual(implementation.WORKER_PROFILE, row["profile"])
                self.assertEqual(module_profile_for_producer(row["producer_module"]), row)
                self.assertEqual(list(producer.core_schemas), row["core_schemas"])
                self.assertTrue(producer.object_only_runtime)
                self.assertEqual(bool(getattr(producer, "native_core_admission", False)),
                                 row["native_core_admission"])
                self.assertTrue(callable(getattr(implementation, row["scope_function"])))
                self.assertIs(implementation.COMPILER_PRODUCER, COMPILER_PRODUCER)
                target = implementation.TARGET if hasattr(implementation, "TARGET") else implementation.module.TARGET
                self.assertEqual(target, row["target"])

    def test_worker_keeps_each_original_scope_order_and_envelope(self):
        from contextlib import contextmanager, ExitStack
        from importlib import import_module
        from types import SimpleNamespace
        from hepta import hia_agent_worker as worker
        from hepta.hia_current_module_sources import current_module_profiles
        paired = {
            "module-built-classic-v9-native-core-object-development-v1",
            "module-built-classic-v9-generational-native-core-object-development-v1",
            "module-built-classic-v9-generational-native-json-core-object-development-v1",
        }
        for row in current_module_profiles():
            with self.subTest(profile=row["profile"]):
                events, imports = [], []

                @contextmanager
                def observed_scope(label):
                    events.append("enter:" + label)
                    try:
                        yield
                    finally:
                        events.append("leave:" + label)

                def selected_scope(manifest, digest):
                    self.assertEqual((manifest, digest), ("/private/selected.json", "a" * 64))
                    return observed_scope("producer")

                def selected_import(name, package=None):
                    if name.startswith(".hia_module_compiler"):
                        imports.append((name, package))
                        self.assertEqual((name, package), ("." + row["producer_module"], "hepta"))
                        return SimpleNamespace(**{row["scope_function"]: selected_scope})
                    return import_module(name, package)

                def execute(label):
                    def run(_parser, _args):
                        events.append(label)
                        return 71
                    return run

                with ExitStack() as stack:
                    for path, label in (
                        ("hepta.hia_native_helpers.native_helpers_scope", "helpers"),
                        ("hepta.hia_hosted_scalar_producer.hosted_scalar_producer_scope", "hosted"),
                        ("hepta.hia_typed_workspace_producer.typed_workspace_producer_scope", "typed")):
                        stack.enter_context(patch(path, side_effect=lambda *a, _label=label, **k: observed_scope(_label)))
                    stack.enter_context(patch("hepta.hia_compiler_producer.compiler_producer_scope",
                                              side_effect=AssertionError("module route entered ordinary compiler")))
                    stack.enter_context(patch("importlib.import_module", side_effect=selected_import))
                    stack.enter_context(patch.object(worker, "_run", side_effect=execute("ordinary")))
                    stack.enter_context(patch.object(worker, "_reference_run", side_effect=execute("reference")))
                    result = worker.main(["--selfhost-module-profile", row["profile"],
                        "--selfhost-compiler-manifest", "/private/selected.json",
                        "--selfhost-compiler-sha256", "a" * 64])
                self.assertEqual(result, 71)
                self.assertEqual(imports, [("." + row["producer_module"], "hepta")])
                expected = (["enter:producer", "reference", "leave:producer"]
                    if row["profile"] in paired else ["enter:helpers", "enter:producer", "enter:hosted",
                        "enter:typed", "ordinary", "leave:typed", "leave:hosted", "leave:producer", "leave:helpers"])
                self.assertEqual(events, expected)

    def test_worker_refuses_missing_pins_and_mixed_helpers_before_module_import(self):
        from contextlib import redirect_stderr
        from importlib import import_module
        import io
        from hepta import hia_agent_worker as worker
        from hepta.hia_current_module_sources import current_module_profiles
        imported = []

        def reject_module_import(name, package=None):
            if name.startswith(".hia_module_compiler"):
                imported.append(name)
                raise AssertionError("refused configuration imported a producer")
            return import_module(name, package)

        pins = ["--selfhost-compiler-manifest", "/private/selected.json", "--selfhost-compiler-sha256", "a" * 64]
        cases = ([], pins[:2], pins + ["--native-helpers-manifest", "/private/other.json"],
                 pins + ["--selfhost-execution-profile", "unreviewed-execution"])
        with patch("importlib.import_module", side_effect=reject_module_import), \
                patch.object(worker, "_run", side_effect=AssertionError("refusal reached worker")), \
                patch.object(worker, "_reference_run", side_effect=AssertionError("refusal reached reference worker")), \
                redirect_stderr(io.StringIO()):
            for row in current_module_profiles():
                for extra in cases:
                    with self.subTest(profile=row["profile"], extra=extra):
                        self.assertEqual(worker.main(["--selfhost-module-profile", row["profile"], *extra]), 2)
        self.assertEqual(imported, [])

    def test_default_and_legacy_worker_keep_original_routes(self):
        from contextlib import ExitStack, nullcontext, redirect_stderr
        import io
        from hepta import hia_agent_worker as worker
        from hepta.hia_current_module_sources import LEGACY_MODULE_WORKER_PROFILE, module_worker_profiles
        self.assertEqual(module_worker_profiles()[0], "module-built-classic-object-development-v1")
        self.assertEqual(len(module_worker_profiles()), 6)
        for legacy in (False, True):
            with self.subTest(legacy=legacy), ExitStack() as stack:
                for path in ("hepta.hia_native_helpers.native_helpers_scope",
                             "hepta.hia_hosted_scalar_producer.hosted_scalar_producer_scope",
                             "hepta.hia_typed_workspace_producer.typed_workspace_producer_scope"):
                    stack.enter_context(patch(path, side_effect=lambda *a, **k: nullcontext()))
                compiler = stack.enter_context(patch("hepta.hia_compiler_producer.compiler_producer_scope",
                                                     side_effect=lambda *a, **k: nullcontext()))
                selected = stack.enter_context(patch("hepta.hia_module_compiler_producer.module_compiler_scope",
                                                     side_effect=lambda *a, **k: nullcontext()))
                stack.enter_context(patch.object(worker, "current_module_profile",
                                                side_effect=AssertionError("legacy/default entered current registry")))
                stack.enter_context(patch.object(worker, "_run", return_value=73))
                stack.enter_context(patch.object(worker, "_reference_run",
                                                side_effect=AssertionError("legacy/default bypassed ordinary envelope")))
                argv = (["--selfhost-module-profile", LEGACY_MODULE_WORKER_PROFILE,
                    "--selfhost-compiler-manifest", "/private/legacy.json",
                    "--selfhost-compiler-sha256", "b" * 64] if legacy else [])
                self.assertEqual(worker.main(argv), 73)
                self.assertEqual(selected.call_count, int(legacy))
                self.assertEqual(compiler.call_count, int(not legacy))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as refused:
            worker.main(["--selfhost-module-profile", "unregistered-module-profile"])
        self.assertEqual(refused.exception.code, 2)

    def test_declaration_drift_cannot_invent_a_dispatch(self):
        from hepta import hia_current_module_sources as declarations
        for unknown in (None, {}, "", "unregistered", declarations.LEGACY_MODULE_WORKER_PROFILE):
            with self.subTest(profile=unknown), self.assertRaisesRegex(ValueError, "unknown current module profile"):
                declarations.current_module_profile(unknown)
        with self.assertRaisesRegex(ValueError, "undeclared current module producer"):
            declarations.module_profile_for_producer("unregistered_producer")
        rows = declarations._MODULE_PROFILE_ROWS
        with patch.object(declarations, "_MODULE_PROFILE_ROWS", (*rows, rows[0])), \
                self.assertRaisesRegex(ValueError, "duplicate"):
            declarations.module_worker_profiles()
        changed = list(rows[0])
        changed[5] = "unreviewed-native-owner"
        with patch.object(declarations, "_MODULE_PROFILE_ROWS", (tuple(changed), *rows[1:])), \
                self.assertRaisesRegex(ValueError, "undeclared current module worker dispatch"):
            declarations.module_worker_profiles()






class RouteGrammarDiscoveryTests(unittest.TestCase):
    def test_route_declares_all_admitted_assembly_formats_without_execution(self):
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")), \
                patch("hepta.hia_routes.verify_program",
                      side_effect=AssertionError("discovery admitted Core")):
            declared = language_registry()["grammar"]
            routes = route_inventory()
            row = next(row for row in routes["inputs"] if row["route"] == "agent-assembly")
            self.assertEqual(row["source_formats"], ["hia-asm.v1", "hia-asm.v2"])
            self.assertEqual(row["source_formats"], declared["accepted_headers"])
            self.assertEqual(row["core_schemas"], declared["core_schemas"])
            for name in row["source_formats"]:
                self.assertIn(name, row["input"])
            self.assertFalse(row["implicit_schema_guessing"])
            self.assertFalse(routes["implicit_fallback_allowed"])
            row["source_formats"].append("unadmitted")
            row["core_schemas"].clear()
            fresh = next(row for row in route_inventory()["inputs"]
                         if row["route"] == "agent-assembly")
            self.assertEqual(fresh["source_formats"], declared["accepted_headers"])
            self.assertEqual(fresh["core_schemas"], declared["core_schemas"])

    def test_both_discovered_routes_admit_the_same_explicit_core(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_routes import RouteRejected, admit_route
        source = """hia-asm.v2 hepta.hia.program.v9 explicit_add
exports(transform)
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
"""
        expected = assemble_program(source)
        canonical = render_assembly(expected)
        self.assertTrue(canonical.startswith("hia-asm.v1 "))
        row = next(row for row in route_inventory()["inputs"]
                   if row["route"] == "agent-assembly")
        for text in (source, canonical):
            with self.subTest(format=text.split()[0]):
                self.assertIn(text.split()[0], row["source_formats"])
                self.assertEqual(admit_route("agent-assembly", text).canonical_bytes,
                                 expected.canonical_bytes)
                with self.assertRaisesRegex(RouteRejected, "E_HIA_ROUTE_CONTEXT"):
                    admit_route("agent-assembly", text, inferred_effects=[])


class SelectedFrontendFormatTests(unittest.TestCase):
    """Source projection controls; these fixtures do not select native owners."""

    def _arguments(self):
        registry = language_registry()
        bodies = {
            'backend': {'core_schemas': ['hepta.hia.program.v8'],
                        'universal_backend_refinement_proved': False},
            'compiler': {'backend': 'synthetic-discovery-only'},
            'target': {'triple': 'x86_64-unknown-linux-gnu'},
            'plan': {'supported_schemas': []},
            'validation': {'core_admission': 'source projection fixture only'},
        }
        names = ('compiler', 'backend', 'validation')
        return {'registry': registry, 'bodies': bodies,
                'profiles': {name: {'id': name, 'sha256': '1' * 64} for name in names},
                'profile_artifacts': {name: {'id': name + '-manifest', 'sha256': '2' * 64,
                    'uri': 'hia://artifacts/' + name + '-manifest'} for name in names},
                'target_execution_permitted': False}

    def _project(self, arguments, *, refuse_selection=False):
        from hepta.hia_language_registry import selected_capabilities
        rejection = AssertionError('invalid format declaration reached owner selection') if refuse_selection else None
        with patch('subprocess.Popen', side_effect=AssertionError('discovery launched a process')), \
                patch('hepta.hia_agent_assembly._native_assembly_selection',
                      return_value=None, side_effect=rejection), \
                patch('hepta.hia_agent_assembly._native_assembly_renderer_selection',
                      return_value=None, side_effect=rejection):
            return selected_capabilities(**arguments)

    def test_plural_projection_preserves_selected_order_and_detached_bytes(self):
        from hepta.hia_typed_workspace_producer import INPUT_FORMATS
        self.assertEqual(INPUT_FORMATS, ('core-workspace-json.v1', 'module-workspace-json.v1'))
        for formats in (list(INPUT_FORMATS), list(reversed(INPUT_FORMATS))):
            with self.subTest(formats=formats):
                arguments = self._arguments()
                backend = arguments['bodies']['backend']
                backend.update(candidate_import_formats=formats,
                               candidate_import_format='core-workspace-json.v1')
                before = deepcopy(arguments)
                projected = self._project(arguments)
                self.assertEqual(projected['frontend']['source_formats'], formats)
                self.assertEqual(projected['frontend']['assembly_core_schemas'], [])
                self.assertFalse(projected['frontend']['native_assembly_core_selected'])
                self.assertFalse(projected['execution']['selected_profile_permits_target_execution'])
                self.assertFalse(projected['execution']['execution_authority_granted'])
                self.assertFalse(projected['backend']['universal_refinement_proved'])
                self.assertEqual(arguments, before)
                projected['frontend']['source_formats'].clear()
                self.assertEqual(arguments, before)
                self.assertEqual(self._project(arguments)['frontend']['source_formats'], formats)

    def test_plural_only_singular_only_and_ordinary_fallback_remain_distinct(self):
        cases = (
            ({'candidate_import_formats': ['module-workspace-json.v1']}, ['module-workspace-json.v1']),
            ({'candidate_import_format': 'core-workspace-json.v1'}, ['core-workspace-json.v1']),
            ({'candidate_import_format': 'core-json'}, ['core-json']),
            ({}, None),
        )
        for selected, expected in cases:
            with self.subTest(selected=selected):
                arguments = self._arguments()
                arguments['bodies']['backend'].update(selected)
                expected = expected if expected is not None else [
                    'core-json', *arguments['registry']['grammar']['accepted_headers']]
                actual = self._project(arguments)
                self.assertEqual(actual['frontend']['source_formats'], expected)
                self.assertFalse(actual['execution']['discovery_executed_target'])
                self.assertFalse(actual['execution']['execution_authority_granted'])

    def test_malformed_plural_never_falls_back_to_the_compatible_singular(self):
        valid = 'core-workspace-json.v1'
        malformed = (None, False, valid, (), {}, [], [''], [valid, valid],
                     [valid, None], [valid, False], [valid, 1], [valid, {}])
        for formats in malformed:
            with self.subTest(formats=formats):
                arguments = self._arguments()
                arguments['bodies']['backend'].update(
                    candidate_import_format=valid, candidate_import_formats=formats)
                with self.assertRaisesRegex(RuntimeError, 'selected frontend formats must be'):
                    self._project(arguments, refuse_selection=True)

    def test_foreign_plural_and_inconsistent_singular_refuse_before_selection(self):
        cases = (
            {'candidate_import_formats': ['core-workspace-json.v1', 'unregistered-input-format'],
             'candidate_import_format': 'core-workspace-json.v1'},
            {'candidate_import_formats': ['module-workspace-json.v1'],
             'candidate_import_format': 'core-workspace-json.v1'},
            {'candidate_import_formats': ['core-workspace-json.v1'], 'candidate_import_format': None},
            {'candidate_import_formats': ['core-workspace-json.v1'], 'candidate_import_format': False},
            {'candidate_import_formats': ['core-workspace-json.v1'], 'candidate_import_format': []},
            {'candidate_import_formats': ['core-workspace-json.v1'], 'candidate_import_format': ''},
        )
        for fields in cases:
            with self.subTest(fields=fields):
                arguments = self._arguments()
                arguments['bodies']['backend'].update(fields)
                with self.assertRaisesRegex(RuntimeError, 'selected frontend formats differ'):
                    self._project(arguments, refuse_selection=True)


if __name__ == "__main__":
    unittest.main()
