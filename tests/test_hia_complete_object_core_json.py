"""Finite source and publication controls; synthetic bytes are never executable.

The separate original process qualification must construct and invoke the real
owners. These tests only check field binding, rejection and publication custody.
"""
from __future__ import annotations
from copy import deepcopy
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import signal
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_object_core_json_producer as policy
from hepta import hia_module_core_json_intake as intake
from experiments.hia_compiler_object_closure import build_json_core_installation as builder
from tests import test_hia_module_compiler_v9_generation_json as old_json_tests


class HeaderAndRequestTests(unittest.TestCase):
    def header(self):
        return {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": policy.module.TARGET,
            "qualification": "development", "scope": policy.scope(), "checkout": {},
            "source_map_sha256": "1" * 64, "object_manifest": "/outside/object-compiler-manifest.json",
            "object_manifest_sha256": "2" * 64, "controller": {},
            "files": {name: {"bytes": 1, "sha256": "3" * 64} for name in policy.FILES}}

    def test_old_profiles_unknown_targets_and_partial_rosters_refuse(self):
        policy.check_header(self.header())
        for key, value in (("profile", policy.object_install.PROFILE),
                ("target", "linux-x86_64-lp64"), ("qualification", "release"),
                ("schema", policy.object_install.SCHEMA)):
            changed = self.header();changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                policy.check_header(changed)
        for name in policy.FILES:
            changed = self.header();del changed["files"][name]
            with self.subTest(missing=name), self.assertRaises(ValueError):
                policy.check_header(changed)

    def test_exact_budgets_counts_and_authority_cannot_change(self):
        for key, value in (("core_native_compile_calls", True), ("json_native_compile_calls", 3),
                ("native_wall_seconds_per_stage", 21), ("controller_wall_seconds", 181),
                ("cleanup_seconds", True), ("execution_authority", True),
                ("public_resource_exports_enabled", True), ("json_environment_selectors", True)):
            changed = self.header();changed["scope"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                policy.check_header(changed)

    def test_role_roster_and_interruption_type_are_closed(self):
        selected = SimpleNamespace(checkout={"head": "1" * 40}, sha256="2" * 64)
        paths = {"object-compiler.image.bin": {}, "core-admission.input.bin": {}}
        base = policy.request_value("core", selected, Path("/outside/object.json"), b"source", paths, interrupted=False)
        self.assertEqual(base["compiler_image_sha256"], policy.object_install.OBJECT_IMAGE_SHA)
        for stage, changed, interrupted in (("unknown", paths, False),
                ("core", {"object-compiler.image.bin": {}}, False), ("core", paths, 0),
                ("json", paths, False)):
            with self.subTest(stage=stage, interrupted=interrupted), self.assertRaises(ValueError):
                policy.request_value(stage, selected, Path("/outside/object.json"),
                                     b"source", changed, interrupted=interrupted)


class ObjectIntakeWireTests(old_json_tests.PrivateIntakeWireTests):
    def setUp(self):
        super().setUp()
        self.value["owner_profile"] = intake.OBJECT_PROFILE

    def check(self, value=None, raw=None, artifact=None):
        return intake.validate_intake(self.value if value is None else value,
            self.raw if raw is None else raw, self.canonical,
            self.artifact if artifact is None else artifact, self.owners, profile=intake.OBJECT_PROFILE)

    def test_two_explicit_profiles_cannot_replay_each_others_seal(self):
        self.check()
        with self.assertRaises(ValueError):
            intake.validate_intake(self.value, self.raw, self.canonical, self.artifact, self.owners)
        changed = deepcopy(self.value);changed["owner_profile"] = intake.PROFILE
        with self.assertRaises(ValueError):
            self.check(changed)
        for unknown in ("unknown", True, None, 1):
            with self.subTest(profile=unknown), self.assertRaises(ValueError):
                intake.validate_intake(self.value, self.raw, self.canonical, self.artifact,
                                       self.owners, profile=unknown)

    def test_new_private_owner_requires_exact_outer_profile_before_mapping(self):
        producer = SimpleNamespace(json_composition=SimpleNamespace(value={"profile": intake.PROFILE}))
        with patch.object(intake._PrivateJsonImage, "__init__", side_effect=AssertionError("must not map")), \
                self.assertRaisesRegex(ValueError, "exact admitted outer"):
            intake.ModuleCoreJsonOwner(producer, profile=intake.OBJECT_PROFILE)

    def test_relabelled_unissued_producer_is_refused_before_mapping(self):
        producer = SimpleNamespace(json_composition=SimpleNamespace(value={"profile": intake.OBJECT_PROFILE}))
        with patch.object(intake._PrivateJsonImage, "__init__", side_effect=AssertionError("must not map")), \
                self.assertRaisesRegex(ValueError, "exact installed producer"):
            intake.ModuleCoreJsonOwner(producer, profile=intake.OBJECT_PROFILE)


class WireCaptures:
    selection = object()
    def __init__(self, files):
        self.files = files
    def take(self, path, pin=None, maximum=8 << 20):
        raw = self.files[Path(path).name]
        if len(raw) > maximum:
            raise ValueError("wire fixture overflow")
        return raw


class NativeWireTests(unittest.TestCase):
    def fixture(self, stage="json"):
        folder = Path("/wire-only/not-a-native-qualification")
        rows, sources, products, stored = [], {}, {}, {}
        request = policy.wire({"interrupted": False})
        for index, role in enumerate(policy.STAGES[stage]):
            name = policy.CALLS[role]
            source, image = ("source-" + role).encode(), ("nonexecutable-image-" + role).encode()
            sources[role], products[role] = source, image
            out, work = image + b"\xa5" * (policy.LIMIT - len(image)), bytes(policy.LIMIT)
            row = {"name": name, "core_u32": len(image), "C_status": 0, "ABI": "classic-six-C-arguments",
                "source_sha256": policy.digest(source), "image_sha256": policy.object_install.OBJECT_IMAGE_SHA,
                "output_sha256": policy.digest(out), "workspace_sha256": policy.digest(work),
                "source_unchanged": True, "slots_unchanged": True, "guards_unchanged": True,
                "actual_backings_disjoint": True, "Core_result_zero_extended_u32": True,
                "native_started_ns": 101 + index * 20, "native_finished_ns": 110 + index * 20}
            for role_name, raw in (("output", out), ("workspace", work)):
                name_storage = "owned-cfg-" + name + "-" + role_name + ".bin"
                row[role_name + "_storage"] = name_storage
                row[role_name + "_identity"] = {"dev": 1, "ino": 2 + index, "mode": stat.S_IFREG | 0o600,
                    "uid": 1, "gid": 1, "nlink": 1, "size": policy.LIMIT + 32}
                stored[name_storage] = b"\xa7" * 16 + raw + b"\x7a" * 16
            stored["case-" + name + ".source.bin"] = source
            stored["invoke-" + name + ".request.json"] = policy.wire({
                "name": name, "image_sha256": policy.object_install.OBJECT_IMAGE_SHA,
                "source_sha256": policy.digest(source), "source_bytes": len(source),
                "output_bytes": policy.LIMIT, "workspace_bytes": policy.LIMIT,
                "output_initial_sha256": policy.digest(b"\xa5" * policy.LIMIT),
                "workspace_initial_sha256": policy.digest(bytes(policy.LIMIT)), "slot_abi": False})
            stored["invoke-" + name + ".observation.json"] = policy.wire(row)
            rows.append(row)
        native = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE, "stage": stage,
            "request_sha256": policy.digest(request), "compiler_image_sha256": policy.object_install.OBJECT_IMAGE_SHA,
            "native_calls": len(rows), "observations": rows, "interrupted": False,
            "product_admitted": False, "source_unchanged": True}
        return stage, request, native, {"started_ns": 100, "deadline_ns": 200}, products, sources, WireCaptures(stored), folder

    def check(self, values):
        from experiments.hia_compiler_modules_v9_worker import build
        # Only original inode reconciliation is mocked for these in-memory wire
        # negatives. No synthetic image is mapped and this yields no qualification.
        with patch.object(build, "reconcile_calls", return_value=None) as reconcile:
            policy.check_native(*values)
            return reconcile.call_count

    def test_closed_wire_retains_both_complete_calls_without_mapping(self):
        self.assertEqual(self.check(self.fixture()), 1)
        self.assertEqual(self.check(self.fixture("core")), 1)

    def test_missing_duplicate_reordered_unknown_or_boolean_calls_refuse(self):
        for mutate in (lambda n: n["observations"].pop(),
                lambda n: n["observations"].reverse(),
                lambda n: n.update(native_calls=True),
                lambda n: n.update(compiler_image_sha256="0" * 64),
                lambda n: n.update(stage="unknown"),
                lambda n: n.update(product_admitted=True)):
            values = list(self.fixture());mutate(values[2])
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.check(values)

    def test_changed_storage_extent_tail_guards_source_and_preentry_refuse(self):
        values = self.fixture()
        keys = ["owned-cfg-" + policy.CALLS["json_decode"] + "-output.bin",
                "owned-cfg-" + policy.CALLS["json_decode"] + "-workspace.bin",
                "case-" + policy.CALLS["json_decode"] + ".source.bin",
                "invoke-" + policy.CALLS["json_decode"] + ".request.json"]
        for key in keys:
            current = list(self.fixture());captures = current[6]
            raw = captures.files[key]
            captures.files[key] = raw[:-1] + bytes([raw[-1] ^ 1])
            with self.subTest(file=key), self.assertRaises((ValueError, json.JSONDecodeError)):
                self.check(current)
        current = list(self.fixture());current[2]["observations"][0]["output_identity"]["size"] = True
        with self.assertRaises(ValueError):
            self.check(current)

    def test_foreign_or_boolean_native_interval_refuses(self):
        for field, wrong in (("native_started_ns", True), ("native_started_ns", 99),
                ("native_finished_ns", 200)):
            current = list(self.fixture());current[2]["observations"][0][field] = wrong
            with self.subTest(field=field, value=wrong), self.assertRaises(ValueError):
                self.check(current)


class PublicationTests(unittest.TestCase):
    def args(self, folder):
        return SimpleNamespace(output=folder, object_manifest=folder.parent / "object.json",
            object_manifest_sha256="2" * 64, expected_head="3" * 40, interrupt_stage=None)

    def test_unfinished_or_cancelled_outer_owner_cannot_reach_selection_or_publication(self):
        for owner in ({}, {"status": "OWNED_PROCESS_COMPLETED", "returncode": True},
                {"status": "QUALIFICATION_FAILED", "returncode": -signal.SIGTERM}):
            with tempfile.TemporaryDirectory() as folder, \
                    patch.object(policy.object_install, "CompleteObjectSelection",
                                 side_effect=AssertionError("selected before owner complete")), \
                    self.assertRaises(ValueError):
                builder.finish_publication(self.args(Path(folder)), owner)

    def publish_fixture(self, folder, check):
        args = self.args(folder)
        files = {name: b"nonexecutable source control" for name in policy.FILES}
        selected = SimpleNamespace(sha256="2" * 64, checkout={"head": "3" * 40})
        with patch.object(policy, "check_controller", return_value={}), \
                patch.object(policy, "CompleteObjectCoreJsonSelection",
                    return_value=SimpleNamespace(identity=lambda: {"fixture": True})):
            return builder.publish(args, files, selected, {}, check)

    def test_late_check_failure_withdraws_only_our_publication_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "output";folder.mkdir(mode=0o700)
            calls = []
            def check():
                calls.append(1)
                if len(calls) == 2:
                    raise ValueError("late source check")
            with self.assertRaisesRegex(ValueError, "late source"):
                self.publish_fixture(folder, check)
            self.assertFalse((folder / "installation-files" / policy.MANIFEST_NAME).exists())
            self.assertTrue((folder / "installation-files" / "core-helpers.json").exists())

    def test_parent_directory_rebinding_before_and_after_marker_refuses(self):
        for rebind_at in (1, 2):
            with self.subTest(rebind_at=rebind_at), tempfile.TemporaryDirectory() as temporary:
                folder = Path(temporary) / "output";folder.mkdir(mode=0o700)
                retired = Path(temporary) / "retired"
                calls = []
                def check():
                    calls.append(1)
                    if len(calls) == rebind_at:
                        folder.rename(retired);folder.mkdir(mode=0o700)
                        (folder / "foreign").write_bytes(b"preserve")
                with self.assertRaises(ValueError):
                    self.publish_fixture(folder, check)
                self.assertEqual((folder / "foreign").read_bytes(), b"preserve")
                self.assertFalse((folder / "installation-files" / policy.MANIFEST_NAME).exists())
                self.assertFalse((retired / "installation-files" / policy.MANIFEST_NAME).exists())

    def test_directory_fsync_failure_never_leaves_a_selectable_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "output";folder.mkdir(mode=0o700)
            original = os.fsync
            marker = folder / "installation-files" / policy.MANIFEST_NAME
            def fsync(fd):
                if marker.exists():
                    raise OSError("controlled directory sync failure")
                return original(fd)
            with patch.object(builder.os, "fsync", side_effect=fsync), self.assertRaises(OSError):
                self.publish_fixture(folder, lambda: None)
            self.assertFalse(marker.exists())


class SelectionMutationTests(unittest.TestCase):
    def fixture(self):
        selected = object.__new__(policy.CompleteObjectCoreJsonSelection)
        selected.value, selected.core_manifest, selected.json_manifests = {}, {}, {}
        selected.compiler_sha256 = policy.object_install.OBJECT_IMAGE_SHA
        selected.root = Path("/original/installation-files")
        selected.object_manifest = Path("/original/object-compiler-manifest.json")
        selected.core_manifest_path = selected.root / "core-admission.manifest.json"
        selected.helper_path = selected.root / "core-helpers.json"
        selected.helper_sha256 = "1" * 64
        selected.module_selection = selected._fixed_module_selection = object()
        selected.snapshots = []
        selected.captures = SimpleNamespace(recheck=lambda: None)
        selected._preimage = policy.wire(selected._metadata())
        return selected

    def test_all_identity_paths_and_compiler_binding_remain_immutable(self):
        for name, wrong in (("compiler_sha256", "0" * 64), ("root", Path("/replacement")),
                ("object_manifest", Path("/another/object.json")),
                ("core_manifest_path", Path("/another/core.json")),
                ("helper_path", Path("/another/helpers.json")), ("helper_sha256", "2" * 64)):
            selected = self.fixture();selected.check_json_files();setattr(selected, name, wrong)
            with self.subTest(field=name), self.assertRaises(ValueError):
                selected.check_json_files()

    def test_equivalent_replacement_child_selection_is_not_original_custody(self):
        selected = self.fixture();selected.module_selection = object()
        with self.assertRaises(ValueError):
            selected.check_json_files()


class WorkerAndMCPProfileTests(unittest.TestCase):
    def fixture(self):
        from experiments.hia_compiler_modules_v9_worker import run_mcp_qualification as mcp
        module = {"schema": policy.object_install.SCHEMA, "profile": policy.object_install.PROFILE,
            "manifest_sha256": "f" * 64, "source_map_sha256": "a" * 64,
            "qualification": "development", "scope": policy.object_install.scope(),
            "complete_object_lineage": {"construction_native_calls": 34,
                "selected_image_sha256": policy.object_install.OBJECT_IMAGE_SHA}}
        owners = {"compiler_sha256": policy.object_install.OBJECT_IMAGE_SHA}
        for role, (prefix, _source, schema) in policy.ROLES.items():
            owners[role + "_identity"] = {"schema": schema, "host": "linux-x86_64-lp64",
                "manifest_path": "/private/" + prefix + ".manifest.json",
                "image_path": "/private/" + prefix + ".image.bin",
                "manifest_sha256": "1" * 64, "source_sha256": "2" * 64,
                "image_sha256": "3" * 64, "compiler_sha256": policy.object_install.OBJECT_IMAGE_SHA}
        composition = {"schema": policy.SCHEMA, "profile": policy.PROFILE,
            "manifest_sha256": "b" * 64, "source_map_sha256": "a" * 64, "qualification": "development",
            "scope": policy.scope(), "module_installation": module, "native_helpers_sha256": "c" * 64,
            "private_json_owner_descriptor_sha256": "d" * 64,
            "core_admission": deepcopy(owners["core_admission_identity"]), "owner_binding": owners}
        producer = {"module_installation": module, "compiler_cold_report_sha256": None,
            "compiler_provenance": {"compiler_sha256": policy.object_install.OBJECT_IMAGE_SHA},
            "native_core_installation": composition, "native_json_installation": composition}
        compiler = {"backend": "hia-selfhost", "producer": producer}
        backend = {"producer": producer, "output_kinds": ["object"],
            "core_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
            **{name: False for name in ("evaluate_supported", "adopt_supported", "rollback_supported",
                "slot_status_supported", "slot_invocation_supported")},
            "native_core_admission": True, "primitive_core_declaration_and_body_policy_owner": "HIA",
            "hosted_primitive_core_declaration_and_body_policy": False,
            "hosted_boundaries": policy.scope()["hosted_boundaries"], "native_raw_core_json_intake": True,
            "json_environment_selectors": False, "private_json_owner_descriptor_sha256": "d" * 64}
        session = SimpleNamespace(manifest={"profile_manifests": {"compiler": "compiler", "backend": "backend"}},
            read_json=lambda ref: {"compiler": compiler, "backend": backend}[ref])
        return mcp, session, module, composition, producer, backend

    def selected(self, values, **extra):
        mcp, session, module, composition, _producer, _backend = values
        return mcp.selected_profile(session, policy.module, module["manifest_sha256"],
            composition, None, json_composition=composition, object_composition=module,
            object_core_json=True, **extra)

    def test_mcp_binds_actual_object_and_all_three_owners_without_mapping(self):
        values = self.fixture()
        self.assertEqual(self.selected(values)["producer"], values[4])

    def test_mcp_refuses_mixed_m3_or_boolean_authority(self):
        for extra in ({"generation_core": True},):
            with self.assertRaises(RuntimeError):
                self.selected(self.fixture(), **extra)
        for flag in ("evaluate_supported", "adopt_supported", "slot_invocation_supported"):
            values = self.fixture();values[5][flag] = True
            with self.subTest(flag=flag), self.assertRaises(RuntimeError):
                self.selected(values)
        values = self.fixture();values[3]["scope"]["core_native_compile_calls"] = True
        with self.assertRaises(ValueError):
            self.selected(values)

    def test_foreign_owner_compiler_or_host_abi_cannot_use_new_profile(self):
        for role in policy.ROLES:
            values = self.fixture();values[3]["owner_binding"][role + "_identity"]["compiler_sha256"] = "0" * 64
            with self.subTest(role=role), self.assertRaises(ValueError):
                self.selected(values)
        values = self.fixture()
        values[3]["owner_binding"]["json_decode_identity"]["host"] = policy.module.TARGET
        with self.assertRaises(ValueError):
            self.selected(values)

    def test_old_object_selector_does_not_acquire_three_owner_authority(self):
        mcp, session, module, composition, _producer, _backend = self.fixture()
        with self.assertRaises(RuntimeError):
            mcp.selected_profile(session, policy.module, module["manifest_sha256"],
                object_composition=module)
        with self.assertRaises(RuntimeError):
            mcp.selected_profile(session, policy.module, module["manifest_sha256"], composition,
                json_composition=composition, object_composition=module)

    def test_explicit_worker_selector_enters_only_its_paired_scope(self):
        from hepta import hia_agent_worker
        calls = []
        @contextmanager
        def selected(path, pin):
            calls.append((path, pin))
            yield object()
        with patch.object(policy, "complete_object_core_json_scope", selected), \
                patch.object(hia_agent_worker, "_reference_run", return_value=23):
            result = hia_agent_worker.main(["--installation-manifest",
                "--selfhost-module-profile", policy.WORKER_PROFILE,
                "--selfhost-compiler-manifest", "/private/object-json-core-manifest.json",
                "--selfhost-compiler-sha256", "a" * 64])
        self.assertEqual(result, 23)
        self.assertEqual(calls, [("/private/object-json-core-manifest.json", "a" * 64)])

    def test_explicit_worker_refuses_extra_helper_or_execution_before_selection(self):
        from hepta import hia_agent_worker
        for flags in (["--native-helpers-manifest", "/private/foreign.json"],
                ["--selfhost-delivery-profile", "selfhost-scalar-shared-v1"]):
            with self.subTest(flags=flags), patch.object(policy, "complete_object_core_json_scope") as selected:
                with patch("sys.stderr", io.StringIO()):
                    result = hia_agent_worker.main(["--installation-manifest",
                        "--selfhost-module-profile", policy.WORKER_PROFILE,
                        "--selfhost-compiler-manifest", "/private/object-json-core-manifest.json",
                        "--selfhost-compiler-sha256", "a" * 64, *flags])
                self.assertEqual(result, 2)
                selected.assert_not_called()


if __name__ == "__main__":
    unittest.main()
