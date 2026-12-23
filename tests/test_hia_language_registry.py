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


if __name__ == "__main__":
    unittest.main()
