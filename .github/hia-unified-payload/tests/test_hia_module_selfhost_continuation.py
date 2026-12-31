"""Source controls for explicit module-to-pinned-selfhost continuation.

These controls isolate call and receipt boundaries. Mocked graph/compiler
observations are not native qualification, parser completeness or permission to
execute a generated object. Same-head cold/native controls remain separate.
"""
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from hepta import hia_core_api as api
from hepta import hia_module_interface as module
from hepta import hia_module_package as package
from hepta import hia_program_selfhost as selfhost


PIN = "1" * 64
IMAGE_PIN = "2" * 64
OBJECT_PIN = "3" * 64
MANIFEST = "/operator/compiler-manifest.json"


def routing_core(*, parameter_type="u64"):
    # This detached object observes plumbing only. These tests do not replace
    # actual graph/whole-Core admission with this object in any qualification.
    value = {
        "schema": "hepta.hia.program.v8", "module": "linked", "exports": ["public"],
        "functions": [
            {"name": "private", "params": [{"name": "value", "type": "u64"}],
             "returns": ["u64"], "effects": [], "return_loans": [None], "blocks": []},
            {"name": "public", "params": [{"name": "value", "type": parameter_type}],
             "returns": ["u64"], "effects": [], "return_loans": [None], "blocks": []},
        ],
    }
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    digest = sha256(raw).hexdigest()
    return SimpleNamespace(
        canonical_bytes=raw, sha256=digest, input_sha256=digest,
        structured_bytes=None, scalar_entrypoints={"public"},
        as_dict=lambda: deepcopy(value)), value


def interface_receipt():
    return {
        "interface_sha256": "4" * 64,
        "workspace_input_sha256": "5" * 64,
        "graph": {"native_image_sha256": "6" * 64, "function_names": ["private", "public"]},
        "interfaces": [{"imports": [], "exports": ["public"], "effects": [],
                        "return_loans": [None]}],
    }


def compiler_receipt(checked):
    return {
        "core_sha256": checked.sha256, "object_sha256": OBJECT_PIN,
        "artifact_sha256": OBJECT_PIN, "compiler_manifest_sha256": PIN,
        "compiler_executable_sha256": IMAGE_PIN,
    }


def destination_stub():
    parent = MagicMock()
    parent.is_dir.return_value = True
    parent.resolve.return_value = parent
    destination = MagicMock()
    destination.exists.return_value = False
    destination.is_symlink.return_value = False
    destination.parent = parent
    return destination


class ModuleSelfhostContinuationSourceTests(unittest.TestCase):
    def module_call(self, **options):
        return module.build_module_workspace(
            b"routing-workspace", "/unused/program.o", native=object(),
            target=module.TARGET, **options)

    def test_default_module_route_keeps_direct_owner_and_legacy_linker(self):
        checked, _ = routing_core()
        interfaces, observed = interface_receipt(), {"original": True}
        with patch.object(module, "link_module_workspace", return_value=(checked, interfaces)) as graph, \
                patch.object(module, "_module_build_deadline", return_value=1234.0) as clock, \
                patch.object(module, "_build_linked_module", return_value=observed) as direct, \
                patch.object(module, "_build_linked_module_selfhost") as selected:
            self.assertIs(self.module_call(), observed)
        graph.assert_called_once()
        clock.assert_called_once_with(module.TARGET, "object", 60, linker="ld")
        self.assertIs(direct.call_args.args[0], checked)
        self.assertEqual(direct.call_args.kwargs["linker"], "ld")
        selected.assert_not_called()

    def test_default_package_route_keeps_original_receipt_shape(self):
        checked, _ = routing_core()
        interfaces = interface_receipt()
        original_package = {
            "interfaces": interfaces, "lock_sha256": "7" * 64,
            "package": {"sha256": "8" * 64},
        }
        original_build = {"binding": {"linked_core_sha256": checked.sha256},
                          "claims": {"exact_linked_core_built": True}}
        with patch.object(package, "link_locked_module_package",
                          return_value=(checked, original_package)) as graph, \
                patch.object(package, "_module_continuation_deadline", return_value=(1234.0, "ld")), \
                patch.object(package, "_build_linked_module", return_value=original_build) as direct, \
                patch.object(package, "_build_linked_module_selfhost") as selected:
            result = package.build_locked_module_package(
                "/unused", b"lock", "/unused/program.o", native=object(), target=module.TARGET)
        self.assertEqual(result, {
            "schema": "hepta.hia.module-package-build.v1", "status": "VERIFIED_PACKAGE_DIRECT_BUILD",
            "target": module.TARGET, "kind": "object", "package": original_package,
            "build": original_build,
            "binding": {**original_build["binding"], "lock_sha256": "7" * 64,
                        "package_input_sha256": "8" * 64},
            "claims": {**original_build["claims"], "exact_source_bytes_locked": True,
                       "local_explicit_dependencies_only": True, "network_resolution_used": False},
        })
        graph.assert_called_once()
        self.assertIs(direct.call_args.args[0], checked)
        self.assertEqual(direct.call_args.kwargs["linker"], "ld")
        selected.assert_not_called()

    def test_native_backend_rejects_compiler_authority_before_graph(self):
        with patch.object(module, "link_module_workspace") as graph:
            for options in ({"manifest": MANIFEST}, {"manifest_sha256": PIN},
                            {"manifest": MANIFEST, "manifest_sha256": PIN}):
                with self.subTest(options=options), self.assertRaises(module.ModuleInterfaceRejected):
                    self.module_call(**options)
        graph.assert_not_called()

    def test_unknown_backend_refuses_before_graph(self):
        with patch.object(module, "link_module_workspace") as graph:
            for backend in ("automatic", "aarch64-direct", None, True):
                with self.subTest(backend=backend), self.assertRaises(module.ModuleInterfaceRejected):
                    self.module_call(backend=backend)
        graph.assert_not_called()

    def test_missing_malformed_and_relative_compiler_pins_refuse_before_graph(self):
        with patch.object(module, "link_module_workspace") as graph, \
                patch.object(selfhost, "_require_host") as host:
            pairs = ((None, None), (MANIFEST, None), (None, PIN), (MANIFEST, "A" * 64),
                     (MANIFEST, "1" * 63), ("compiler.json", PIN), (123, PIN))
            for manifest, pin in pairs:
                with self.subTest(manifest=manifest, pin=pin), self.assertRaises(module.ModuleInterfaceRejected):
                    self.module_call(backend="selfhost", manifest=manifest, manifest_sha256=pin)
        graph.assert_not_called()
        host.assert_not_called()

    def test_parent_traversal_pin_refuses_before_graph(self):
        with patch.object(module, "link_module_workspace") as graph, \
                self.assertRaises(selfhost.SelfhostBuildRejected):
            self.module_call(backend="selfhost", manifest="/operator/../compiler.json",
                             manifest_sha256=PIN)
        graph.assert_not_called()

    def test_selfhost_target_kind_and_explicit_linker_are_closed(self):
        with patch.object(module, "link_module_workspace") as graph:
            for target, kind, linker in (
                    (module.AARCH64_TARGET, "object", module._DEFAULT_MODULE_LINKER),
                    ("arm64-apple-macos13", "object", module._DEFAULT_MODULE_LINKER),
                    ("aarch64-linux-android", "object", module._DEFAULT_MODULE_LINKER),
                    (module.TARGET, "shared", module._DEFAULT_MODULE_LINKER),
                    (module.TARGET, "object", "ld"), (module.TARGET, "object", "cc")):
                with self.subTest(target=target, kind=kind, linker=linker), \
                        self.assertRaises(module.ModuleInterfaceRejected):
                    module.build_module_workspace(
                        b"workspace", "/unused/program.o", native=object(), target=target,
                        kind=kind, linker=linker, backend="selfhost",
                        manifest=MANIFEST, manifest_sha256=PIN)
        graph.assert_not_called()

    def test_unsupported_host_refuses_before_native_graph(self):
        refused = selfhost.SelfhostBuildRejected("E_HIA_SELFHOST_TARGET", "fixture target refusal")
        with patch.object(module, "link_module_workspace") as graph, \
                patch.object(selfhost, "_require_host", side_effect=refused), \
                self.assertRaises(selfhost.SelfhostBuildRejected):
            self.module_call(backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)
        graph.assert_not_called()

    def test_one_graph_passes_entire_checked_object_and_absolute_deadline(self):
        checked, original = routing_core()
        interfaces = interface_receipt()
        before = deepcopy(original)
        with patch.object(module, "_module_continuation_deadline", return_value=(1234.0, None)), \
                patch.object(module, "link_module_workspace", return_value=(checked, interfaces)) as graph, \
                patch.object(module.time, "monotonic", return_value=1200.0), \
                patch.object(selfhost, "_build_program_selfhost_until",
                             return_value=compiler_receipt(checked)) as compiler, \
                patch.object(module, "_build_linked_module") as direct:
            result = self.module_call(backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)
        graph.assert_called_once()
        compiler.assert_called_once_with(
            checked, "/unused/program.o", manifest=MANIFEST, manifest_sha256=PIN,
            deadline=1234.0, target=module.TARGET, kind="object", expected_core_sha256=checked.sha256)
        self.assertIs(compiler.call_args.args[0], checked)
        self.assertEqual(checked.as_dict(), before)
        self.assertEqual([item["name"] for item in checked.as_dict()["functions"]], ["private", "public"])
        self.assertIs(result["interfaces"], interfaces)
        direct.assert_not_called()

    def test_compiler_refusal_has_no_direct_fallback(self):
        checked, _ = routing_core()
        refused = selfhost.SelfhostBuildRejected("E_HIA_SELFHOST_COMPILE", "native refusal")
        with patch.object(module, "_module_continuation_deadline", return_value=(1234.0, None)), \
                patch.object(module, "link_module_workspace",
                             return_value=(checked, interface_receipt())) as graph, \
                patch.object(module.time, "monotonic", return_value=1200.0), \
                patch.object(selfhost, "_build_program_selfhost_until", side_effect=refused), \
                patch.object(module, "_build_linked_module") as direct, \
                self.assertRaises(selfhost.SelfhostBuildRejected):
            self.module_call(backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)
        graph.assert_called_once()
        direct.assert_not_called()

    def test_selection_time_is_charged_to_original_module_deadline(self):
        with patch.object(module.time, "monotonic", side_effect=[100.0, 161.0]), \
                patch.object(module, "_module_continuation_selection", return_value=None), \
                patch.object(module, "link_module_workspace") as graph, \
                self.assertRaises(module.ModuleInterfaceRejected):
            self.module_call(backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)
        graph.assert_not_called()

    def test_selfhost_continuation_does_not_change_module_budget_domain(self):
        with patch.object(module, "link_module_workspace") as graph:
            for seconds in (0, -1, 301, float("inf"), float("nan"), True, "60"):
                with self.subTest(seconds=seconds), self.assertRaises(module.ModuleInterfaceRejected):
                    self.module_call(backend="selfhost", manifest=MANIFEST,
                                     manifest_sha256=PIN, timeout_seconds=seconds)
        graph.assert_not_called()

    def test_source_identity_is_not_a_machine_map_or_execution_receipt(self):
        checked, _ = routing_core()
        with patch.object(module.time, "monotonic", return_value=1200.0), \
                patch.object(selfhost, "_build_program_selfhost_until",
                             return_value=compiler_receipt(checked)):
            result = module._build_linked_module_selfhost(
                checked, interface_receipt(), "/unused/program.o", target=module.TARGET,
                manifest=MANIFEST, manifest_sha256=PIN, deadline=1234.0)
        self.assertEqual(result["binding"]["linked_core_sha256"], checked.sha256)
        self.assertTrue(result["claims"]["native_graph_receipt_retained"])
        for claim in ("source_map_emitted", "machine_map_emitted", "generated_program_executed",
                      "backend_refinement_proved", "MCP_available", "whole_language_self_hosted"):
            self.assertIs(result["claims"][claim], False)

    def test_locked_package_keeps_one_fresh_link_and_all_original_bindings(self):
        checked, _ = routing_core()
        interfaces = interface_receipt()
        original_package = {"interfaces": interfaces, "lock_sha256": "7" * 64,
                            "package": {"sha256": "8" * 64}}
        built = {"binding": {"linked_core_sha256": checked.sha256},
                 "claims": {"source_map_emitted": False, "machine_map_emitted": False}}
        with patch.object(package, "_module_continuation_deadline", return_value=(1234.0, None)), \
                patch.object(package, "link_locked_module_package",
                             return_value=(checked, original_package)) as link, \
                patch.object(package, "_build_linked_module_selfhost", return_value=built) as compiler, \
                patch.object(package, "_build_linked_module") as direct:
            result = package.build_locked_module_package(
                "/unused", b"original-lock", "/unused/program.o", native="selected-graph",
                target=module.TARGET, backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)
        link.assert_called_once_with("/unused", b"original-lock", native="selected-graph", target=module.TARGET)
        compiler.assert_called_once_with(
            checked, interfaces, "/unused/program.o", target=module.TARGET,
            manifest=MANIFEST, manifest_sha256=PIN, deadline=1234.0)
        self.assertIs(result["package"], original_package)
        self.assertEqual(result["binding"], {
            "linked_core_sha256": checked.sha256,
            "lock_sha256": "7" * 64, "package_input_sha256": "8" * 64})
        direct.assert_not_called()

    def test_locked_input_refusal_never_calls_either_compiler(self):
        with patch.object(package, "_module_continuation_deadline", return_value=(1234.0, None)), \
                patch.object(package, "link_locked_module_package",
                             side_effect=package.ModulePackageRejected("E_HIA_MODULE_PACKAGE_LOCK", "changed")), \
                patch.object(package, "_build_linked_module_selfhost") as compiler, \
                patch.object(package, "_build_linked_module") as direct, \
                self.assertRaises(package.ModulePackageRejected):
            package.build_locked_module_package(
                "/unused", b"lock", "/unused/program.o", native=object(), target=module.TARGET,
                backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)
        compiler.assert_not_called()
        direct.assert_not_called()

    def test_original_adapter_rejects_another_whole_core_before_compiler_selection(self):
        checked, _ = routing_core()
        with patch.object(selfhost, "_require_host"), \
                patch.object(selfhost, "_path", return_value=destination_stub()), \
                patch("hepta.hia_program.verify_program", return_value=checked) as verify, \
                patch.object(selfhost, "_Selection") as select, \
                self.assertRaises(selfhost.SelfhostBuildRejected) as failure:
            selfhost._build_program_selfhost_until(
                checked, "/unused/program.o", manifest=MANIFEST, manifest_sha256=PIN,
                deadline=selfhost.time.monotonic() + 60, expected_core_sha256="9" * 64)
        self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_CORE_BINDING")
        verify.assert_called_once_with(checked)
        select.assert_not_called()

    def test_original_selfhost_export_abi_refusal_is_retained(self):
        checked, _ = routing_core(parameter_type="buf")
        with patch.object(selfhost, "_require_host"), \
                patch.object(selfhost, "_path", return_value=destination_stub()), \
                patch("hepta.hia_program.verify_program", return_value=checked), \
                patch.object(selfhost, "_Selection") as select, \
                self.assertRaises(selfhost.SelfhostBuildRejected) as failure:
            selfhost._build_program_selfhost_until(
                checked, "/unused/program.o", manifest=MANIFEST, manifest_sha256=PIN,
                deadline=selfhost.time.monotonic() + 60, expected_core_sha256=checked.sha256)
        self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_PROFILE")
        select.assert_not_called()

    def test_ordinary_selfhost_entry_keeps_original_public_deadline_selection(self):
        document, observed = object(), object()
        with patch.object(selfhost.time, "monotonic", return_value=100.0), \
                patch.object(selfhost, "_build_program_selfhost_until", return_value=observed) as selected:
            self.assertIs(selfhost.build_program_selfhost(
                document, "/unused/program.o", manifest=MANIFEST, manifest_sha256=PIN), observed)
        selected.assert_called_once_with(
            document, "/unused/program.o", manifest=MANIFEST, manifest_sha256=PIN,
            deadline=130.0, target=selfhost.TARGET, kind="object",
            machine_plan=None, foreign_buffer_exports=())

    def test_core_api_preserves_explicit_manifest_parameters(self):
        options = {"backend": "selfhost", "manifest": MANIFEST, "manifest_sha256": PIN}
        with patch.object(module, "build_module_workspace", return_value={"module": True}) as build:
            self.assertEqual(api.build_module_workspace(
                b"workspace", "/unused/program.o", native="graph", target=module.TARGET, **options),
                {"module": True})
        build.assert_called_once_with(
            b"workspace", "/unused/program.o", native="graph", target=module.TARGET, **options)
        with patch.object(package, "build_locked_module_package", return_value={"package": True}) as build:
            self.assertEqual(api.build_locked_module_package(
                "/unused", b"lock", "/unused/program.o", native="graph", target=module.TARGET, **options),
                {"package": True})
        build.assert_called_once_with(
            "/unused", b"lock", "/unused/program.o", native="graph", target=module.TARGET, **options)

    def test_package_cli_forwards_distinct_graph_and_compiler_authorities(self):
        native = SimpleNamespace(admitted_manifest_sha256="a" * 64)
        selected_directory = MagicMock()
        selected_directory.__enter__.return_value.read.return_value = b"original-lock"
        args = ["build", "--directory", "/unused", "--target", module.TARGET,
                "--graph-manifest", "/operator/graph.json", "--graph-manifest-sha256", "a" * 64,
                "--output", "/unused/program.o", "--backend", "selfhost",
                "--selfhost-manifest", MANIFEST, "--selfhost-manifest-sha256", PIN]
        with patch.object(package, "_module_continuation_selection", return_value=None), \
                patch("hepta.hia_core_module_graph_native.installed_module_graph", return_value=native), \
                patch.object(package, "_PackageDirectory", return_value=selected_directory), \
                patch.object(package, "build_locked_module_package", return_value={"ok": True}) as build, \
                patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(package.main(args), 0)
        build.assert_called_once_with(
            Path("/unused"), b"original-lock", "/unused/program.o", native=native,
            target=module.TARGET, kind="object", linker=module._DEFAULT_MODULE_LINKER,
            timeout_seconds=60, backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)

    def test_nonbuild_package_cli_refuses_compiler_selection(self):
        with patch("sys.stderr", new_callable=io.StringIO), \
                patch("hepta.hia_core_module_graph_native.installed_module_graph") as graph, \
                self.assertRaises(SystemExit) as failure:
            package.main(["check", "--directory", "/unused",
                          "--graph-manifest", "/operator/graph.json",
                          "--graph-manifest-sha256", "a" * 64,
                          "--backend", "selfhost", "--selfhost-manifest", MANIFEST,
                          "--selfhost-manifest-sha256", PIN])
        self.assertEqual(failure.exception.code, 2)
        graph.assert_not_called()


    def test_interface_effect_and_returned_loan_refusal_cannot_reach_compilation(self):
        for reason in ("signature", "effects", "return_loans", "unused_import"):
            with self.subTest(reason=reason), \
                    patch.object(module, "_module_continuation_deadline", return_value=(1234.0, None)), \
                    patch.object(module, "link_module_workspace",
                                 side_effect=module.ModuleInterfaceRejected("E_HIA_MODULE_CONTRACT", reason)), \
                    patch.object(module, "_build_linked_module_selfhost") as compiler, \
                    patch.object(module, "_build_linked_module") as direct, \
                    self.assertRaises(module.ModuleInterfaceRejected):
                self.module_call(backend="selfhost", manifest=MANIFEST, manifest_sha256=PIN)
            compiler.assert_not_called()
            direct.assert_not_called()

    def test_original_scalar_export_limits_remain_before_compiler_selection(self):
        for case in ("empty", "too_many", "too_many_parameters", "two_results", "nominal"):
            with self.subTest(case=case):
                checked, value = routing_core()
                if case == "empty":
                    value["exports"] = []
                elif case == "too_many":
                    value["exports"] = ["public"] * 129
                elif case == "too_many_parameters":
                    value["functions"][1]["params"] *= 17
                elif case == "two_results":
                    value["functions"][1]["returns"] = ["u64", "u64"]
                else:
                    checked.structured_bytes = b"nominal-source"
                checked.canonical_bytes = json.dumps(
                    value, sort_keys=True, separators=(",", ":")).encode()
                checked.sha256 = sha256(checked.canonical_bytes).hexdigest()
                with patch.object(selfhost, "_require_host"), \
                        patch.object(selfhost, "_path", return_value=destination_stub()), \
                        patch("hepta.hia_program.verify_program", return_value=checked), \
                        patch.object(selfhost, "_Selection") as select, \
                        self.assertRaises(selfhost.SelfhostBuildRejected) as failure:
                    selfhost._build_program_selfhost_until(
                        checked, "/unused/program.o", manifest=MANIFEST, manifest_sha256=PIN,
                        deadline=selfhost.time.monotonic() + 60,
                        expected_core_sha256=checked.sha256)
                self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_PROFILE")
                select.assert_not_called()

    def test_private_deadline_does_not_offer_a_larger_compiler_window(self):
        now = selfhost.time.monotonic()
        for deadline in (True, float("nan"), float("inf"), now + 4000):
            with self.subTest(deadline=deadline), \
                    patch.object(selfhost, "_require_host") as host, \
                    self.assertRaises(selfhost.SelfhostBuildRejected) as failure:
                selfhost._build_program_selfhost_until(
                    object(), "/unused/program.o", manifest=MANIFEST,
                    manifest_sha256=PIN, deadline=deadline)
            self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_BUDGET")
            host.assert_not_called()



if __name__ == "__main__":
    unittest.main()
