"""Source-only controls for the explicit resource workspace worker seam.

These controls exercise original Python entry points and scope transitions.
Patched owner objects represent no admitted image or native qualification.
No graph, frontend, object, linker or produced target entry runs here.
"""
from __future__ import annotations

from contextvars import Context
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_agent_contract as contract
from hepta import hia_agent_worker as worker
from hepta import hia_native_helpers as helpers
from hepta import hia_resource_modules as pipeline
from hepta import hia_resource_workspace_producer as producer
from hepta import hia_typed_workspace_producer as typed
from hepta.hia_producer_scope_state import COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER


class ResourceWorkspaceScopeSourceTests(unittest.TestCase):
    def test_default_none_scope_is_independent_and_restores_original_tokens(self):
        self.assertIsNot(producer._ACTIVE, typed._ACTIVE)
        self.assertIsNot(producer._ACTIVE, COMPILER_PRODUCER)
        self.assertIsNot(producer._ACTIVE, HOSTED_SCALAR_PRODUCER)
        self.assertEqual(producer._ACTIVE.name, "hia_operator_resource_workspace_producer")
        class StopScope(Exception):
            pass
        def observe():
            self.assertIsNone(producer.selected_resource_workspace_producer())
            with producer.resource_workspace_producer_scope() as outer:
                self.assertIsNone(outer)
                with self.assertRaises(StopScope):
                    with producer.resource_workspace_producer_scope() as inner:
                        self.assertIsNone(inner)
                        producer._ACTIVE.set(object())
                        raise StopScope()
                self.assertIsNone(producer.selected_resource_workspace_producer())
            self.assertIsNone(producer.selected_resource_workspace_producer())
            marker = object()
            token = producer._ACTIVE.set(marker)
            try:
                self.assertIs(producer.selected_resource_workspace_producer(), marker)
                with self.assertRaises(ValueError):
                    with producer.resource_workspace_producer_scope():
                        self.fail("an existing producer was replaced")
            finally:
                producer._ACTIVE.reset(token)
            self.assertIsNone(typed.selected_typed_workspace_producer())
            self.assertIsNone(COMPILER_PRODUCER.get())
            self.assertIsNone(HOSTED_SCALAR_PRODUCER.get())
        Context().run(observe)

    def test_presence_observation_reads_no_manifest_and_includes_both_resource_states(self):
        self.assertFalse(helpers.native_helpers_scope_active())
        for field in ("_RESOURCE_WORKSPACE_BINDING", "_RESOURCE_WORKSPACE_BUILD"):
            with self.subTest(field=field), patch.object(helpers, field, object()), \
                    patch.object(helpers, "_read", side_effect=AssertionError("unexpected file read")):
                self.assertTrue(helpers.native_helpers_scope_active())
        self.assertFalse(helpers.native_helpers_scope_active())

    def test_worker_requires_all_nine_fields_and_exclusive_operator_selection(self):
        names = (
            "--resource-workspace-profile",
            "--resource-workspace-graph-manifest",
            "--resource-workspace-graph-manifest-sha256",
            "--resource-workspace-object-manifest",
            "--resource-workspace-object-manifest-sha256",
            "--resource-workspace-linker-manifest",
            "--resource-workspace-linker-manifest-sha256",
            "--resource-workspace-frontend-manifest",
            "--resource-workspace-frontend-manifest-sha256",
        )
        with tempfile.TemporaryDirectory(prefix="hia-resource-scope-source-") as folder:
            values = (
                producer.PROFILE, str(Path(folder) / "graph.json"), "1" * 64,
                str(Path(folder) / "object.json"), "2" * 64,
                str(Path(folder) / "linker.json"), "3" * 64,
                str(Path(folder) / "frontend.json"), "4" * 64,
            )
            complete = [part for pair in zip(names, values, strict=True) for part in pair]
            cases = [complete[:2 * index] + complete[2 * index + 2:] for index in range(9)]
            cases.append(complete + ["--typed-scalar-workspace-profile", typed.PROFILE])
            cases.append(complete + ["--selfhost-compiler-manifest", str(Path(folder) / "old.json")])
            cases.append(complete + ["--native-helpers-manifest", str(Path(folder) / "bundle.json")])
            for arguments in cases:
                with self.subTest(arguments=arguments), \
                        patch.object(helpers, "native_helpers_scope",
                                     side_effect=AssertionError("mapping before selection admission")), \
                        patch.object(worker.sys, "stderr", StringIO()):
                    self.assertEqual(worker.main(["--installation-manifest", *arguments]), 2)
        self.assertFalse(helpers.native_helpers_scope_active())

    def test_selected_producer_binds_same_composition_without_recursive_installation_hashing(self):
        values = (producer.PROFILE, "/source-only/graph.json", "1" * 64,
                  "/source-only/object.json", "2" * 64,
                  "/source-only/linker.json", "3" * 64,
                  "/source-only/frontend.json", "4" * 64)
        identities = [{"role": role} for role in (
            "graph", "resource-object", "resource-linker", "resource-module-frontend")]
        binding = SimpleNamespace(profile=producer.PROFILE, check=lambda: None,
            identity=lambda: {"native_images": identities, "compiler_sha256": "5" * 64})
        with patch.object(producer, "require_resource_workspace_composition", return_value=binding), \
                patch.object(producer, "_package_source_snapshot", return_value="6" * 64), \
                patch.object(producer, "native_helpers_identity", return_value={}), \
                patch.object(contract, "installation_manifest",
                             side_effect=AssertionError("recursive installation identity")):
            with producer.resource_workspace_producer_scope(values[0],
                    graph_manifest=values[1], graph_manifest_sha256=values[2],
                    object_manifest=values[3], object_manifest_sha256=values[4],
                    linker_manifest=values[5], linker_manifest_sha256=values[6],
                    frontend_manifest=values[7], frontend_manifest_sha256=values[8]) as selected:
                self.assertIs(selected.composition, binding)
                self.assertIs(producer.selected_resource_workspace_producer(), selected)
                description = selected.description()
                self.assertEqual(description["native_images"], identities)
                self.assertEqual(description["memory_authority_required"],
                                 "owned-disjoint-resource-slots.v1")
                for name in ("evaluate_supported", "adopt_supported", "rollback_supported",
                             "slot_invocation_supported", "resource_execution_supported",
                             "resource_pointer_ownership_established",
                             "memory_authority_established_by_build",
                             "live_resource_inputs_accepted", "generated_program_executed"):
                    self.assertIs(description[name], False, name)
                first = selected.backend_identity("7" * 64)
                self.assertEqual(first, selected.backend_identity("7" * 64))
                self.assertNotEqual(first, selected.backend_identity("8" * 64))
                with patch.object(producer, "require_resource_workspace_composition",
                                  return_value=SimpleNamespace(profile=producer.PROFILE)):
                    with self.assertRaises(ValueError):
                        selected.check_selection()
        self.assertIsNone(producer.selected_resource_workspace_producer())

    def test_actual_installed_digest_capture_and_each_later_check_use_the_same_binding(self):
        identities = [{"role": role} for role in (
            "graph", "resource-object", "resource-linker", "resource-module-frontend")]
        selections = tuple(SimpleNamespace(identity=tuple(row.items()), check=lambda: None)
                           for row in identities)
        composition = SimpleNamespace(selections=selections, compiler_sha256="1" * 64)
        selected = SimpleNamespace(backend_identity=lambda worker: "2" * 64)
        installation = {"worker_sha256": "3" * 64, "backend_sha256": "2" * 64,
                        "catalog_sha256": "4" * 64}
        with patch.object(pipeline, "_current_installed_resource_scope",
                          return_value=(composition, selected)), \
                patch.object(contract, "installation_manifest", return_value=installation):
            captured = pipeline._capture_installed_resource_scope()
            self.assertIs(captured[0], composition)
            self.assertIs(captured[1], selected)
            self.assertEqual(captured[2]["installation"], installation)
            self.assertEqual(captured[2]["native_images"], identities)
            self.assertEqual(set(captured[2]), {
                "schema", "source_scope", "producer_profile", "module_object_profile",
                "build_profile", "kernel_policy", "target_triple", "object_format",
                "memory_authority_required", "installation", "native_images", "compiler_sha256"})
            pipeline._check_installed_resource_source(captured)
            with patch.object(contract, "installation_manifest",
                              return_value={**installation, "catalog_sha256": "5" * 64}):
                with self.assertRaises(ValueError):
                    pipeline._check_installed_resource_source(captured)
            with patch.object(contract, "installation_manifest",
                              return_value={**installation, "backend_sha256": "6" * 64}):
                with self.assertRaises(ValueError):
                    pipeline._capture_installed_resource_scope()

    def test_changed_fresh_core_is_refused_before_any_resource_byte_owner(self):
        graph = object()
        composition = SimpleNamespace(selections=(SimpleNamespace(native=graph), object(),
                                                   object(), object()))
        scope = (composition, object(), {})
        checked = SimpleNamespace(canonical_bytes=b"fresh actual Core")
        with patch.object(pipeline, "_check_resource_module_images") as check, \
                patch.object(pipeline, "_link_borrowed_internal_core",
                             return_value=(checked, {})) as admission, \
                patch.object(pipeline, "_resource_profile_source",
                             side_effect=AssertionError("projection before exact Core comparison")), \
                patch.object(pipeline, "_pack_resource_frames",
                             side_effect=AssertionError("resource byte owner entered")):
            with self.assertRaisesRegex(ValueError, "fresh canonical Core differs"):
                pipeline._prepare_installed_resource_workspace(
                    b"retained workspace", "entry", scope, expected_canonical_core=b"retained Core")
            admission.assert_called_once_with(b"retained workspace", native=graph)
            self.assertEqual(check.call_count, 2)


if __name__ == "__main__":
    unittest.main()
