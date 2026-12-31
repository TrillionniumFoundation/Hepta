"""Typed contracts checked against actual native module resolution and Core."""
from copy import deepcopy
import ctypes
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_api import (
    adapt_workspace_interfaces, build_module_workspace, build_optimized_core_direct,
    describe_module_interface, link_module_workspace, validate_module_interface,
)
from hepta.hia_core_module_graph_native import (
    CoreModuleRejected, NativeCoreModuleGraph, SOURCE, link_workspace as legacy_link,
)
from hepta.hia_module_interface import (
    INTERFACE_SCHEMA, TARGET, TARGETS, WORKSPACE_SCHEMA, ModuleInterfaceRejected,
    module_interface_profile,
)
from hepta.hia_program_runtime import execute_program
from hepta.hia_program import HIAProgramRejected
from hepta.hia_diagnostics import program_diagnostic
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_program import b, f, m, ret
from tests.test_hia_returned_loan_interfaces import choose_loan


def returned_loan_workspace(version=8):
    document = choose_loan()
    app, provider = deepcopy(document["functions"])
    for operation in app["blocks"][0]["ops"]:
        if operation["op"] == "call":
            operation["attrs"]["function"] = "choose"
    schema = "hepta.hia.program.v" + str(version)
    return {"schema": "hepta.hia.core-workspace.v1", "entry": "app", "modules": [
        {"core": {"schema": schema, "module": "app", "functions": [app]},
         "imports": [{"alias": "choose", "module": "lib", "symbol": "pick"}],
         "exports": ["entrypoint"]},
        {"core": {"schema": schema, "module": "lib", "functions": [provider]},
         "imports": [], "exports": ["pick"]},
    ]}


class ClosedModuleInterfaceTests(unittest.TestCase):
    def module(self):
        fn = f("pick", [("left", "readbuf"), ("right", "readbuf")], ["readbuf"], [], [
            b("entry", [("left", "readbuf"), ("right", "readbuf")], [], ret("left"))])
        fn["return_loans"] = ["left"]
        document = m(fn)
        document.update(schema="hepta.hia.program.v8", module="loans")
        return document

    def test_interface_uses_parameter_positions_and_real_core_admission(self):
        document = self.module()
        interface = describe_module_interface(document, exports=["pick"], targets=[TARGET])
        self.assertEqual(interface["schema"], INTERFACE_SCHEMA)
        self.assertEqual(interface["namespace"], "loans")
        self.assertEqual(interface["exports"][0]["return_loans"], [0])
        result = validate_module_interface(document, interface)
        self.assertEqual(result["status"], "VERIFIED_INTERFACE")
        self.assertTrue(result["whole_core_admission_checked"])
        self.assertFalse(result["backend_refinement_proved"])
        self.assertFalse(result["execution_authority_granted"])
        renamed = deepcopy(document)
        fn = renamed["functions"][0]
        fn["params"][0]["name"] = fn["blocks"][0]["params"][0]["name"] = "first"
        fn["return_loans"] = ["first"]
        fn["blocks"][0]["term"] = ret("first")
        self.assertEqual(describe_module_interface(renamed, exports=["pick"], targets=[TARGET]), interface)
        self.assertEqual(validate_module_interface(renamed, interface)["status"], "VERIFIED_INTERFACE")

    def test_closed_contract_differences_and_invalid_loan_positions_are_refused(self):
        document = self.module()
        interface = describe_module_interface(document, exports=["pick"], targets=[TARGET])
        for field, value in (("params", ["readbuf", "mutbuf"]), ("effects", ["read"]),
                             ("return_loans", [1])):
            changed = deepcopy(interface)
            changed["exports"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ModuleInterfaceRejected, "E_HIA_MODULE_CONTRACT"):
                validate_module_interface(document, changed)
        for origin in (-1, 2, True, "left", None):
            changed = deepcopy(interface)
            changed["exports"][0]["return_loans"] = [origin]
            with self.subTest(origin=origin), self.assertRaises(ModuleInterfaceRejected):
                validate_module_interface(document, changed)

    def test_descriptor_is_detached_and_keeps_mcp_scalar_scope_separate_from_machine_proof(self):
        profile = module_interface_profile()
        self.assertEqual(profile["workspace_schema"], WORKSPACE_SCHEMA)
        self.assertEqual(profile["legacy_workspace_schema"], "hepta.hia.core-workspace.v1")
        self.assertTrue(profile["MCP_available"])
        self.assertEqual(profile["MCP_producer"]["core_schemas"], ["hepta.hia.program.v8"])
        self.assertFalse(profile["MCP_producer"]["resource_modules_supported"])
        self.assertFalse(profile["existing_typed_producer_format_changed"])
        self.assertFalse(profile["backend_refinement_proved"])
        profile["targets"].clear()
        self.assertEqual(module_interface_profile()["targets"], sorted(TARGETS))


    def test_descriptor_names_explicit_compile_only_mcp_without_machine_proof(self):
        profile = module_interface_profile()
        self.assertEqual(profile["workspace_schema"], WORKSPACE_SCHEMA)
        self.assertEqual(profile["legacy_workspace_schema"], "hepta.hia.core-workspace.v1")
        self.assertTrue(profile["MCP_available"])
        self.assertEqual(profile["MCP_import"]["format"], "module-workspace-json.v1")
        self.assertTrue(profile["MCP_import"]["operator_selection_required"])
        self.assertTrue(profile["MCP_import"]["compile_only"])
        self.assertFalse(profile["MCP_import"]["whole_native_delivery_qualified"])
        self.assertFalse(profile["existing_typed_producer_format_changed"])
        self.assertFalse(profile["backend_refinement_proved"])
        profile["targets"].clear()
        self.assertEqual(module_interface_profile()["targets"], sorted(TARGETS))


_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


@unittest.skipUnless(_NATIVE, "actual native graph requires Linux x86-64 and ld")
class NativeModuleInterfaceTests(unittest.TestCase):
    def test_adapted_source_map_entry_keeps_pair_and_one_native_graph(self):
        from hepta.hia_module_interface import _adapt_typed, _link_adapted_workspace
        wrapper = self.typed()
        legacy, interfaces, raw = _adapt_typed(wrapper, TARGET)
        with patch.object(self.native, "_entry", wraps=self.native._entry) as entry:
            result = _link_adapted_workspace(
                legacy, interfaces, raw, native=self.native, target=TARGET,
                include_provenance=True)
            self.assertEqual(entry.call_count, 1)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)
        checked, receipt = result
        self.assertEqual(receipt["linked_core_sha256"], checked.sha256)
        self.assertEqual(receipt["structural_origin"]["source_schema"], WORKSPACE_SCHEMA)
        self.assertEqual(receipt["structural_origin"]["workspace_input_sha256"], sha256(raw).hexdigest())
        self.assertTrue(receipt["claims"]["returned_loan_parameter_positions_checked"])
        self.assertFalse(receipt["claims"]["fallback_used"])

    def test_installed_projection_retains_one_graph_and_rejects_detached_bindings(self):
        from hepta.hia_module_interface import _link_module_workspace_with_projection
        from hepta.hia_installed_module_workspace import check_module_workspace_receipt
        from hepta.hia_typed_workspace_agent import discovery_examples
        example = discovery_examples()
        raw = json.dumps(example['module_workspace'], indent=2).encode() + b'\n'
        with patch.object(self.native, '_entry', wraps=self.native._entry) as entry:
            checked, receipt, projection = _link_module_workspace_with_projection(
                raw, native=self.native, target=TARGET)
            self.assertEqual(entry.call_count, 1)
            expected = json.dumps(example['workspace'], sort_keys=True,
                                  separators=(',', ':')).encode()
            self.assertEqual(projection, expected)
            self.assertEqual(receipt['workspace_input_sha256'], sha256(raw).hexdigest())
            self.assertEqual(receipt['legacy_workspace_sha256'], sha256(expected).hexdigest())
            self.assertEqual(check_module_workspace_receipt(
                receipt, raw, checked.canonical_bytes, self.native.image_sha256),
                (projection, receipt['graph']))
            for field in ('workspace_input_sha256', 'interface_sha256', 'legacy_workspace_sha256',
                          'linked_core_sha256', 'target', 'workspace_schema'):
                changed = deepcopy(receipt)
                changed[field] = 'different'
                with self.subTest(field=field), self.assertRaises(ValueError):
                    check_module_workspace_receipt(changed, raw, checked.canonical_bytes,
                                                   self.native.image_sha256)
            with self.assertRaises(ValueError):
                check_module_workspace_receipt(receipt, raw + b' ', checked.canonical_bytes,
                                               self.native.image_sha256)
            with self.assertRaises(ValueError):
                check_module_workspace_receipt(receipt, raw, checked.canonical_bytes, '0' * 64)
            self.assertEqual(entry.call_count, 1, 'receipt replay must not reissue the graph')

    @classmethod
    def setUpClass(cls):
        # Compile the unchanged HIA graph with an actual HIA compiler seed.
        # This is a functional graph test, not a cold-self-hosting claim.
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-module-interfaces-")
        folder = Path(cls.temporary.name)
        seed, _ = build_seed(folder)
        image, cls.compiler_receipt = compile_stage(
            folder, "interface-graph", seed, SOURCE.read_bytes(), image_format="seed-shared")
        data = image.read_bytes()
        cls.native = NativeCoreModuleGraph(data, sha256(data).hexdigest())

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def typed(self, document=None):
        return adapt_workspace_interfaces(project() if document is None else document,
                                           native=self.native, target=TARGET)[0]

    def test_core_refusal_retains_original_workspace_provider_and_instruction(self):
        ordinary = project()
        reordered = deepcopy(ordinary)
        reordered["modules"].reverse()
        collision = deepcopy(ordinary)
        collision["modules"][0]["core"]["functions"][0]["name"] = "f1"
        collision["modules"][0]["exports"] = ["f1"]
        nonzero = deepcopy(ordinary)
        extra = deepcopy(nonzero["modules"][1]["core"]["functions"][0])
        extra["name"] = "unused"
        nonzero["modules"][1]["core"]["functions"].insert(0, extra)
        for label, document, module_index, function_index, linked_name in (
                ("ordinary", ordinary, 1, 0, "f1"), ("reordered", reordered, 0, 0, "f0"),
                ("public-name-collision", collision, 1, 0, "f2"),
                ("nonzero-local-function", nonzero, 1, 1, "f2")):
            typed = self.typed(document)
            for value in (document, typed):
                value["modules"][module_index]["core"]["functions"][function_index]["blocks"][0]["ops"][1]["out"][0]["type"] = "u64"
            for route, value in (("legacy", document), ("typed", typed)):
                raw = json.dumps(value, indent=2, ensure_ascii=False).replace("\n", "\r\n").encode()
                for provenance in (False, True):
                    options = {"include_provenance": True} if provenance else {}
                    with self.subTest(case=label, route=route, provenance=provenance), self.assertRaises(HIAProgramRejected) as caught:
                        if route == "legacy":
                            legacy_link(raw, native=self.native, **options)
                        else:
                            link_module_workspace(raw, native=self.native, target=TARGET, **options)
                    error = caught.exception
                    self.assertEqual(error.code, "E_HIA_TYPE")
                    context = deepcopy(error.location)
                    origin = context.pop("workspace_origin")
                    self.assertEqual(context, {"function": linked_name, "block": "entry",
                                               "operation": 1, "kind": "instruction"})
                    self.assertEqual((origin["module_index"], origin["module"], origin["function_index"], origin["function"]),
                                     (module_index, "lib", function_index, "work"))
                    self.assertEqual(origin["path"],
                                     f"/modules/{module_index}/core/functions/{function_index}/blocks/0/ops/1")
                    self.assertEqual(origin["kind"], "instruction")
                    self.assertFalse(origin["mapping_grants_admission"])
                    self.assertEqual(origin["inputs"][0], {"schema": value["schema"],
                                                          "sha256": sha256(raw).hexdigest(), "bytes": len(raw)})
                    diagnostic = program_diagnostic(error)
                    self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
                    self.assertEqual(diagnostic["source_bytes"], len(raw))
                    self.assertIsNone(diagnostic["span"])
                    diagnostic["core_location"]["workspace_origin"]["inputs"].clear()
                    self.assertTrue(error.location["workspace_origin"]["inputs"])

    def test_refusal_preserves_original_utf8_and_each_actual_adapter_input(self):
        legacy = project()
        typed = self.typed(legacy)
        for value in (legacy, typed):
            value["modules"][1]["core"]["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = "汉"
        utf8 = json.dumps(legacy, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")).encode()
        ascii_wire = json.dumps(legacy, ensure_ascii=True, sort_keys=True,
                                separators=(",", ":")).encode()
        self.assertNotEqual(utf8, ascii_wire)
        def identity(raw, schema):
            return {"schema": schema, "sha256": sha256(raw).hexdigest(), "bytes": len(raw)}
        for route, source in (("legacy", legacy), ("adapter", legacy), ("typed", typed)):
            raw = json.dumps(source, indent=2, ensure_ascii=False).replace("\n", "\r\n").encode()
            for provenance in ((False,) if route == "adapter" else (False, True)):
                options = {"include_provenance": True} if provenance else {}
                with self.subTest(route=route, provenance=provenance), self.assertRaises(HIAProgramRejected) as caught:
                    if route == "legacy":
                        legacy_link(raw, native=self.native, **options)
                    elif route == "adapter":
                        adapt_workspace_interfaces(raw, native=self.native, target=TARGET)
                    else:
                        link_module_workspace(raw, native=self.native, target=TARGET, **options)
                expected = [identity(raw, source["schema"])]
                if route == "typed":
                    expected.append(identity(utf8, legacy["schema"]))
                if route != "legacy":
                    expected.append(identity(ascii_wire, legacy["schema"]))
                origin = caught.exception.location["workspace_origin"]
                self.assertEqual(origin["inputs"], expected)
                self.assertEqual(origin["path"], "/modules/1/core/functions/0/blocks/0/ops/0")
                self.assertEqual(program_diagnostic(caught.exception)["source_sha256"], sha256(raw).hexdigest())

    def test_refusal_origin_uses_the_detached_input_before_native_callback_mutation(self):
        original_run = self.native.run
        for provenance in (False, True):
            document = project()
            document["modules"][1]["core"]["functions"][0]["blocks"][0]["ops"][1]["out"][0]["type"] = "u64"
            captured = json.dumps(document, ensure_ascii=True, sort_keys=True,
                                  separators=(",", ":")).encode()
            def mutate_caller(packet):
                result = original_run(packet)
                document["modules"][1]["core"]["module"] = "changed_after_capture"
                document["modules"][1]["core"]["functions"][0]["name"] = "changed_after_capture"
                return result
            options = {"include_provenance": True} if provenance else {}
            with self.subTest(provenance=provenance), patch.object(self.native, "run", side_effect=mutate_caller) as observed:
                with self.assertRaises(HIAProgramRejected) as caught:
                    legacy_link(document, native=self.native, **options)
            self.assertEqual(observed.call_count, 1)
            origin = caught.exception.location["workspace_origin"]
            self.assertEqual((origin["module"], origin["function"]), ("lib", "work"))
            self.assertEqual(origin["inputs"][0]["sha256"], sha256(captured).hexdigest())
            self.assertEqual(caught.exception.source_sha256, sha256(captured).hexdigest())

    def test_refusal_origin_keeps_earlier_shape_failure_before_later_instruction(self):
        document = project()
        document["modules"].reverse()
        document["modules"][0]["core"]["functions"][0]["blocks"][0]["ops"][1]["out"][0]["type"] = "u64"
        document["modules"][1]["core"]["functions"][0]["params"][0]["type"] = "invalid_type"
        for provenance in (False, True):
            options = {"include_provenance": True} if provenance else {}
            with self.subTest(provenance=provenance), self.assertRaises(HIAProgramRejected) as caught:
                legacy_link(document, native=self.native, **options)
            self.assertEqual(caught.exception.code, "E_HIA_TYPE")
            origin = caught.exception.location["workspace_origin"]
            self.assertEqual((origin["module"], origin["function"]), ("app", "work"))
            self.assertEqual(origin["path"], "/modules/1/core/functions/0")
            self.assertEqual(origin["kind"], "function")

    def test_refusal_origin_does_not_guess_from_text_or_invalid_checker_index(self):
        for context in (None, {"function": "missing"},
                        {"function": "work", "function_index": 1},
                        {"function": "work", "function_index": True}):
            for provenance in (False, True):
                error = HIAProgramRejected("lib.work f1 mentioned only in refusal text", "E_HIA_TYPE",
                                           location=context)
                options = {"include_provenance": True} if provenance else {}
                with self.subTest(context=context, provenance=provenance), patch(
                        "hepta.hia_core_module_graph_native.verify_program", side_effect=error):
                    with self.assertRaises(HIAProgramRejected) as caught:
                        legacy_link(project(), native=self.native, **options)
                self.assertIs(caught.exception, error)
                self.assertEqual(error.location, context)
                self.assertNotIn("source_sha256", program_diagnostic(error))


    def test_adapter_is_deterministic_preserves_old_wire_and_actual_linked_core(self):
        original = project(increment=7)
        saved = deepcopy(original)
        wrapper, adapter = adapt_workspace_interfaces(original, native=self.native, target=TARGET)
        again, second = adapt_workspace_interfaces(json.dumps(original), native=self.native, target=TARGET)
        self.assertEqual(original, saved)
        self.assertEqual(wrapper, again)
        self.assertEqual(adapter["typed_workspace_sha256"], second["typed_workspace_sha256"])
        self.assertTrue(adapter["contracts_inferred_from_actual_providers"])
        old, old_report = legacy_link(original, native=self.native)
        checked, report = link_module_workspace(wrapper, native=self.native, target=TARGET)
        self.assertEqual(checked.canonical_bytes, old.canonical_bytes)
        self.assertEqual(report["legacy_workspace_sha256"], old_report["workspace_sha256"])
        self.assertEqual(report["graph"]["module_order"], [1, 0])
        self.assertEqual(checked.as_dict()["exports"], ["work"])
        self.assertEqual(execute_program(checked, "work", [41])["result"], 48)
        self.assertEqual(report["imports"][0]["native_function_index"], 1)
        self.assertEqual(report["imports"][0]["linked_name"], "f1")
        self.assertFalse(report["claims"]["backend_refinement_proved"])
        self.assertEqual(self.compiler_receipt["forbidden_compiler_modules_loaded"], [])

    def test_contracts_use_one_actual_native_graph_invocation(self):
        wrapper = self.typed()
        with patch.object(self.native, "run", wraps=self.native.run) as observed:
            checked, report = link_module_workspace(wrapper, native=self.native, target=TARGET)
        self.assertEqual(observed.call_count, 1)
        self.assertEqual(report["linked_core_sha256"], checked.sha256)
        self.assertEqual(report["graph"]["native_graph_input_sha256"],
                         sha256(observed.call_args.args[0]).hexdigest())
        self.assertTrue(report["claims"]["declared_module_contracts_checked"])

    def test_original_module_receipt_readback_checks_contracts_without_graph_entry(self):
        from hepta.hia_module_interface import check_module_workspace_receipt, module_workspace_projection
        wrapper = self.typed()
        checked, report = link_module_workspace(wrapper, native=self.native, target=TARGET)
        graph = {k: v for k, v in report["graph"].items()
                 if k not in {"native_graph_input_sha256", "native_graph_result_sha256"}}
        projected, _interfaces, _raw = module_workspace_projection(wrapper, target=TARGET)
        with patch.object(self.native, "run", side_effect=AssertionError("readback called graph")):
            self.assertEqual(check_module_workspace_receipt(wrapper, checked.canonical_bytes,
                                                           graph, report, target=TARGET), projected)
            for field, value in (("workspace_input_sha256", "0" * 64),
                                 ("linked_core_sha256", "0" * 64), ("target", "aarch64-linux-android")):
                changed = deepcopy(report)
                changed[field] = value
                with self.subTest(field=field), self.assertRaises(ModuleInterfaceRejected):
                    check_module_workspace_receipt(wrapper, checked.canonical_bytes, graph, changed, target=TARGET)
            changed = deepcopy(wrapper)
            changed["modules"][0]["interface"]["imports"][0]["effects"] = ["trap"]
            with self.assertRaises(ModuleInterfaceRejected):
                check_module_workspace_receipt(changed, checked.canonical_bytes, graph, report, target=TARGET)
            changed = deepcopy(report)
            changed["imports"][0]["native_function_index"] = True
            with self.assertRaises(ModuleInterfaceRejected):
                check_module_workspace_receipt(wrapper, checked.canonical_bytes, graph, changed, target=TARGET)

    def test_retained_receipt_claims_keep_exact_json_types(self):
        from hepta.hia_module_interface import (
            _wire, check_module_workspace_receipt, module_workspace_projection,
        )
        wrapper = self.typed()
        saved_wrapper = deepcopy(wrapper)
        checked, report = link_module_workspace(wrapper, native=self.native, target=TARGET)
        saved_report, canonical = deepcopy(report), checked.canonical_bytes
        graph = {key: value for key, value in report["graph"].items()
                 if key not in {"native_graph_input_sha256", "native_graph_result_sha256"}}
        projected, _interfaces, _raw = module_workspace_projection(wrapper, target=TARGET)
        with patch.object(self.native, "run", side_effect=AssertionError("receipt reissued the graph")):
            self.assertEqual(check_module_workspace_receipt(
                wrapper, canonical, graph, report, target=TARGET), projected)
            # JSON object insertion order is not part of canonical wire identity.
            reordered = dict(reversed(tuple(report.items())))
            reordered["claims"] = dict(reversed(tuple(report["claims"].items())))
            self.assertEqual(_wire(reordered), _wire(report))
            self.assertEqual(check_module_workspace_receipt(
                wrapper, canonical, graph, reordered, target=TARGET), projected)
            for field, original in report["claims"].items():
                self.assertIs(type(original), bool)
                for replacement in (int(original), float(original)):
                    changed = deepcopy(report)
                    changed["claims"][field] = replacement
                    self.assertEqual(changed, report, "this control exercises Python type-coalescing equality")
                    self.assertNotEqual(_wire(changed), _wire(report))
                    with self.subTest(field=field, replacement_type=type(replacement).__name__):
                        with self.assertRaisesRegex(ModuleInterfaceRejected,
                                "retained module link receipt does not bind its exact inputs"):
                            check_module_workspace_receipt(
                                wrapper, canonical, graph, changed, target=TARGET)
        self.assertEqual(wrapper, saved_wrapper)
        self.assertEqual(report, saved_report)
        self.assertEqual(checked.canonical_bytes, canonical)

    def test_retained_receipt_loan_positions_keep_integer_identity(self):
        from hepta.hia_module_interface import (
            _wire, check_module_workspace_receipt, module_workspace_projection,
        )
        for version in (8, 9):
            with self.subTest(version=version):
                wrapper = self.typed(returned_loan_workspace(version))
                checked, report = link_module_workspace(wrapper, native=self.native, target=TARGET)
                canonical = checked.canonical_bytes
                graph = {key: value for key, value in report["graph"].items()
                         if key not in {"native_graph_input_sha256", "native_graph_result_sha256"}}
                projected, _interfaces, _raw = module_workspace_projection(wrapper, target=TARGET)
                positions = [
                    (mi, section, ri, li)
                    for mi, interface in enumerate(report["interfaces"])
                    for section in ("imports", "exports")
                    for ri, row in enumerate(interface[section])
                    for li, origin in enumerate(row["return_loans"])
                    if origin is not None
                ]
                self.assertEqual(len(positions), 2, "actual imported and exported returned-loan contracts")
                with patch.object(self.native, "run", side_effect=AssertionError("receipt reissued the graph")):
                    self.assertEqual(check_module_workspace_receipt(
                        wrapper, canonical, graph, report, target=TARGET), projected)
                    for mi, section, ri, li in positions:
                        original = report["interfaces"][mi][section][ri]["return_loans"][li]
                        self.assertIs(type(original), int)
                        self.assertEqual(original, 0)
                        for replacement in (False, 0.0):
                            changed = deepcopy(report)
                            changed["interfaces"][mi][section][ri]["return_loans"][li] = replacement
                            self.assertEqual(changed, report)
                            self.assertNotEqual(_wire(changed), _wire(report))
                            with self.subTest(module=mi, section=section,
                                              replacement_type=type(replacement).__name__):
                                with self.assertRaisesRegex(ModuleInterfaceRejected,
                                        "retained module link receipt does not bind its exact inputs"):
                                    check_module_workspace_receipt(
                                        wrapper, canonical, graph, changed, target=TARGET)
                self.assertEqual(checked.canonical_bytes, canonical)

    def test_retained_graph_identity_does_not_coalesce_json_types(self):
        from hepta.hia_module_interface import (
            _wire, check_module_workspace_receipt, module_workspace_projection,
        )
        wrapper = self.typed()
        checked, report = link_module_workspace(wrapper, native=self.native, target=TARGET)
        canonical = checked.canonical_bytes
        graph = {key: value for key, value in report["graph"].items()
                 if key not in {"native_graph_input_sha256", "native_graph_result_sha256"}}
        saved_graph, saved_report = deepcopy(graph), deepcopy(report)
        projected, _interfaces, _raw = module_workspace_projection(wrapper, target=TARGET)
        cases = []
        indexes = [(("entry_module_index",), graph["entry_module_index"])]
        indexes += [(("module_order", index), value)
                    for index, value in enumerate(graph["module_order"])]
        indexes += [(("function_names", index, "module_index"), row["module_index"])
                    for index, row in enumerate(graph["function_names"])]
        for path, original in indexes:
            self.assertIs(type(original), int)
            self.assertIn(original, (0, 1), "the actual two-module fixture")
            cases.extend((path, value) for value in (bool(original), float(original)))
        for field in ("original_external_export_names_preserved",
                      "host_JSON_Core_materialization_verification_and_build_bridge",
                      "high_level_Hepta_resolver_used", "reference_module_policy_fallback",
                      "whole_native_workspace_qualified", "production_activated"):
            self.assertIs(type(graph[field]), bool)
            cases.extend(((field,), value) for value in (int(graph[field]), float(graph[field])))
        with patch.object(self.native, "run", side_effect=AssertionError("receipt reissued the graph")):
            self.assertEqual(check_module_workspace_receipt(
                wrapper, canonical, graph, report, target=TARGET), projected)
            # The original retained checker accepts additional retained graph
            # metadata. Preserve that domain instead of adding a whole-report
            # JSON byte cap. These extra observations do not authenticate a graph.
            from hepta.hia_core_module_graph_native import MAX_BYTES
            padding = "retained" * (MAX_BYTES // len("retained") + 1)
            self.assertGreater(len(padding), MAX_BYTES)
            large_graph = {**graph, "retained_metadata": padding}
            large_report = deepcopy(report)
            large_report["graph"]["retained_metadata"] = padding
            self.assertEqual(check_module_workspace_receipt(
                wrapper, canonical, large_graph, large_report, target=TARGET), projected)
            wrong_large_report = deepcopy(large_report)
            wrong_large_report["claims"]["whole_core_admission_checked"] = 1
            with self.assertRaisesRegex(ModuleInterfaceRejected,
                    "retained module link receipt does not bind its exact inputs"):
                check_module_workspace_receipt(
                    wrapper, canonical, large_graph, wrong_large_report, target=TARGET)
            # This check adds value-type identity, not canonical JSON bytes.
            # Same-type signed-zero equality deliberately keeps the old domain.
            zero_graph = {**graph, "retained_float": 0.0}
            zero_report = deepcopy(report)
            zero_report["graph"]["retained_float"] = -0.0
            self.assertEqual(check_module_workspace_receipt(
                wrapper, canonical, zero_graph, zero_report, target=TARGET), projected)
            for path, replacement in cases:
                changed_graph = deepcopy(graph)
                cursor = changed_graph
                for part in path[:-1]:
                    cursor = cursor[part]
                cursor[path[-1]] = replacement
                self.assertEqual(changed_graph, graph)
                self.assertNotEqual(_wire(changed_graph), _wire(graph))
                for changed_input in ("retained_graph", "report_graph"):
                    submitted_graph, submitted_report = graph, deepcopy(report)
                    if changed_input == "retained_graph":
                        submitted_graph = changed_graph
                    else:
                        submitted_report["graph"] = {
                            **changed_graph,
                            **{key: report["graph"][key] for key in
                               ("native_graph_input_sha256", "native_graph_result_sha256")},
                        }
                    with self.subTest(path=path, changed_input=changed_input,
                                      replacement_type=type(replacement).__name__):
                        with self.assertRaisesRegex(ModuleInterfaceRejected,
                                "module receipt differs from the retained original graph"):
                            check_module_workspace_receipt(wrapper, canonical, submitted_graph,
                                                           submitted_report, target=TARGET)
        self.assertEqual(graph, saved_graph)
        self.assertEqual(report, saved_report)
        self.assertEqual(checked.canonical_bytes, canonical)

    def test_actual_cross_module_parameter_result_and_effect_contracts_are_checked(self):
        for field, value in (("params", ["u64"]), ("results", ["u64"]), ("effects", ["trap"])):
            wrapper = self.typed()
            wrapper["modules"][0]["interface"]["imports"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ModuleInterfaceRejected, "imports.*" + field):
                link_module_workspace(wrapper, native=self.native, target=TARGET)
        wrapper = self.typed()
        wrapper["modules"][1]["interface"]["exports"][0]["results"] = ["u64"]
        with self.assertRaisesRegex(ModuleInterfaceRejected, "exports.*results"):
            link_module_workspace(wrapper, native=self.native, target=TARGET)

    def test_matching_interface_records_do_not_bypass_actual_call_type_or_effect_checks(self):
        wrapper = self.typed()
        caller = wrapper["modules"][0]["core"]["functions"][0]
        caller["params"][0]["type"] = caller["blocks"][0]["params"][0]["type"] = "u64"
        wrapper["modules"][0]["interface"]["exports"][0]["params"] = ["u64"]
        with self.assertRaises(HIAProgramRejected):
            link_module_workspace(wrapper, native=self.native, target=TARGET)
        wrapper = self.typed()
        wrapper["modules"][1]["core"]["functions"][0]["effects"] = ["trap"]
        wrapper["modules"][1]["interface"]["exports"][0]["effects"] = ["trap"]
        wrapper["modules"][0]["interface"]["imports"][0]["effects"] = ["trap"]
        with self.assertRaises(HIAProgramRejected):
            link_module_workspace(wrapper, native=self.native, target=TARGET)
        wrapper["modules"][0]["core"]["functions"][0]["effects"] = ["trap"]
        wrapper["modules"][0]["interface"]["exports"][0]["effects"] = ["trap"]
        admitted, _ = link_module_workspace(wrapper, native=self.native, target=TARGET)
        self.assertEqual(execute_program(admitted, "work", [41])["result"], 42)

    def test_returned_loan_positions_bind_real_provider_bodies_in_v8_and_v9(self):
        for version in (8, 9):
            with self.subTest(version=version):
                wrapper = self.typed(returned_loan_workspace(version))
                imported = wrapper["modules"][0]["interface"]["imports"][0]
                exported = wrapper["modules"][1]["interface"]["exports"][0]
                self.assertEqual(imported["return_loans"], [0])
                self.assertEqual(exported["return_loans"], [0])
                checked, _ = link_module_workspace(wrapper, native=self.native, target=TARGET)
                result = execute_program(checked, "entrypoint", [])
                self.assertEqual(result["result"], 17)
                self.assertEqual(result["resources"]["live_owners"], 0)
                provider = wrapper["modules"][1]["core"]["functions"][0]
                provider["return_loans"] = ["right"]
                provider["blocks"][0]["term"] = ret("right")
                exported["return_loans"] = [1]
                # The changed provider is a valid Core function and agrees with
                # its export declaration, but the consumer still requires left.
                with self.assertRaisesRegex(ModuleInterfaceRejected, "imports.*return_loans"):
                    link_module_workspace(wrapper, native=self.native, target=TARGET)
                imported["return_loans"] = [1]
                changed, _ = link_module_workspace(wrapper, native=self.native, target=TARGET)
                result = execute_program(changed, "entrypoint", [])
                self.assertEqual(result["result"], 29)
                self.assertEqual(result["resources"]["live_owners"], 0)

    def test_native_visibility_and_dependency_policy_remain_authoritative(self):
        private = self.typed()
        private["modules"][1]["interface"]["exports"] = []
        with self.assertRaisesRegex(CoreModuleRejected, "private"):
            link_module_workspace(private, native=self.native, target=TARGET)
        cycle = self.typed()
        declaration = deepcopy(cycle["modules"][0]["interface"]["imports"][0])
        declaration.update(alias="back", namespace="app")
        cycle["modules"][1]["interface"]["imports"].append(declaration)
        with self.assertRaisesRegex(CoreModuleRejected, "cycle"):
            link_module_workspace(cycle, native=self.native, target=TARGET)

    def test_targets_are_explicit_and_checked_before_graph_or_build_side_effects(self):
        wrapper = self.typed()
        variants = []
        wrong_wire = deepcopy(wrapper)
        wrong_wire["target"] = "aarch64-linux-android"
        variants.append((wrong_wire, TARGET))
        absent = deepcopy(wrapper)
        absent["modules"][1]["interface"]["targets"] = []
        variants.append((absent, TARGET))
        variants.append((wrapper, "aarch64-linux-android"))
        with tempfile.TemporaryDirectory() as directory:
            for document, target in variants:
                with patch.object(self.native, "run", wraps=self.native.run) as observed:
                    with self.assertRaisesRegex(ModuleInterfaceRejected, "E_HIA_MODULE_TARGET"):
                        build_module_workspace(document, Path(directory) / "never.o",
                                               native=self.native, target=target)
                self.assertEqual(observed.call_count, 0)
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_real_direct_object_and_shared_execution_use_exact_interface_checked_core(self):
        wrapper = self.typed(project(increment=7))
        with tempfile.TemporaryDirectory() as directory:
            for kind, suffix in (("object", ".o"), ("shared", ".so")):
                output = Path(directory) / ("modules" + suffix)
                with patch("hepta.hia_program_llvm.build_program_native", side_effect=AssertionError("LLVM route")):
                    report = build_module_workspace(wrapper, output, native=self.native,
                                                    target=TARGET, kind=kind)
                self.assertEqual(report["interfaces"]["linked_core_sha256"], report["native"]["core_sha256"])
                self.assertEqual(report["binding"]["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
                self.assertFalse(report["claims"]["backend_refinement_proved"])
                self.assertFalse(report["claims"]["generated_program_executed"])
                self.assertFalse(report["claims"]["MCP_available"])
                if kind == "shared":
                    function = ctypes.CDLL(str(output)).work
                    function.argtypes, function.restype = [ctypes.c_uint32], ctypes.c_uint32
                    for argument in (0, 41, (1 << 32) - 1):
                        self.assertEqual(function(argument), (argument + 7) % (1 << 32))
                else:
                    self.assertIsNone(report["native"]["toolchain"])

    def test_contract_failure_never_publishes_a_native_artifact(self):
        wrapper = self.typed()
        wrapper["modules"][0]["interface"]["imports"][0]["params"] = ["u64"]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "never.o"
            with self.assertRaisesRegex(ModuleInterfaceRejected, "E_HIA_MODULE_CONTRACT"):
                build_module_workspace(wrapper, output, native=self.native, target=TARGET)
            self.assertEqual(list(Path(directory).iterdir()), [])

    @unittest.skipUnless(importlib.util.find_spec("z3"), "pinned Z3 is required")
    def test_public_optimized_direct_alias_uses_the_actual_direct_builder(self):
        from hepta.hia_optimization import fold_constants
        from tests.test_hia_optimization_scalar_cfg import affine
        original = affine(9)
        candidate, _ = fold_constants(original)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "optimized.o"
            report = build_optimized_core_direct(original, candidate, output)
            self.assertEqual(report["backend"], "native")
            self.assertEqual(report["verification"]["candidate_sha256"], candidate.sha256)
            self.assertEqual(report["binding"]["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
            self.assertFalse(report["claims"]["llvm_codegen_used"])


if __name__ == "__main__":
    unittest.main()
