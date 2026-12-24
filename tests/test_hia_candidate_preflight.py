"""Self-contained rejection tests for the unified candidate's new boundaries.

The pinned runtime's real catalog/snapshot helpers are exercised separately by
hia_candidate_preflight_integration.py. These tests do not require a runtime
checkout, native binary, network endpoint or SSH account.
"""
from __future__ import annotations

import ast
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from tools import hia_candidate_preflight as preflight


PINS = {"worker_sha256": "1" * 64, "backend_sha256": "2" * 64, "catalog_sha256": "3" * 64}


class UncachedWorkerBoundary(unittest.TestCase):
    def test_manifest_admission_refuses_cache_and_native_shadow_before_execution(self):
        for name in ("__pycache__", "worker.pyc", "worker.pyo", "worker.cpython-312-x86_64-linux-gnu.so", "worker.pyd"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "hepta").mkdir()
                shadow = root / "hepta" / name
                if name == "__pycache__":
                    shadow.mkdir()
                else:
                    shadow.write_bytes(b"untracked executable bytes")
                with mock.patch.object(preflight.subprocess, "run") as run:
                    with self.assertRaisesRegex(ValueError, "cache or binary shadow"):
                        preflight.installed_pins(root, Path("/usr/bin/python3"))
                run.assert_not_called()


def config():
    return {
        "hosts": {"worker": {
            "ssh_target": "existing-worker", "platform": "linux", "allow_execute": True,
            "allow_write": True, "remote_state_dir": "/srv/runtime-state",
            "allowed_read_path_prefixes": ["/usr/bin", "/srv"],
            "allowed_write_path_prefixes": ["/srv/state"],
            "allowed_cwd_prefixes": ["/srv/source"],
            "protected_path_prefixes": ["/srv/private"],
        }},
        "hia_worker": {
            **PINS, "host": "worker", "python_executable": "/usr/bin/python3",
            "working_directory": "/srv/source", "state_root": "/srv/state/hia",
            "artifact_roots": ["/srv/inputs"],
        },
        "unrelated_policy": {"must_survive": True},
    }


class ProfileBoundary(unittest.TestCase):
    def test_defaults_are_explicit_without_mutating_existing_policy(self):
        original = config()
        before = copy.deepcopy(original)
        result = preflight.validate_config(original, PINS)
        self.assertEqual(original, before)
        self.assertEqual(result["timeout_seconds"], 120)
        self.assertEqual(result["memory_max_bytes"], 1024**3)
        self.assertEqual(result["host"], "worker")

    def test_all_three_pins_must_match(self):
        for key in PINS:
            with self.subTest(key=key):
                value = config()
                value["hia_worker"][key] = "f" * 64
                with self.assertRaisesRegex(ValueError, "configured source pin"):
                    preflight.validate_config(value, PINS)

    def test_unknown_profile_field_cannot_add_command_authority(self):
        value = config()
        value["hia_worker"]["command"] = ["arbitrary-shell"]
        with self.assertRaisesRegex(ValueError, "unknown fields"):
            preflight.validate_config(value, PINS)

    def test_missing_worker_configuration_is_not_created_implicitly(self):
        with self.assertRaisesRegex(ValueError, "existing runtime configuration"):
            preflight.validate_config({"hosts": {}}, PINS)

    def test_unknown_host_is_not_provisioned(self):
        value = config()
        value["hia_worker"]["host"] = "another-host"
        with self.assertRaisesRegex(ValueError, "already configured"):
            preflight.validate_config(value, PINS)

    def test_non_linux_host_is_rejected(self):
        value = config()
        value["hosts"]["worker"]["platform"] = "macos"
        with self.assertRaisesRegex(ValueError, "Linux"):
            preflight.validate_config(value, PINS)

    def test_execute_and_write_authority_are_required(self):
        for flag in ("allow_execute", "allow_write"):
            with self.subTest(flag=flag):
                value = config()
                value["hosts"]["worker"][flag] = False
                with self.assertRaisesRegex(ValueError, "already configured"):
                    preflight.validate_config(value, PINS)

    def test_all_capture_roots_require_existing_read_authority(self):
        value = config()
        value["hia_worker"]["artifact_roots"].append("/ungranted")
        with self.assertRaisesRegex(ValueError, "read policy"):
            preflight.validate_config(value, PINS)

    def test_path_prefix_is_component_aware(self):
        value = config()
        value["hia_worker"]["working_directory"] = "/srv/source-escape"
        with self.assertRaisesRegex(ValueError, "execution roots"):
            preflight.validate_config(value, PINS)

    def test_protected_root_denies_capture(self):
        value = config()
        value["hia_worker"]["artifact_roots"] = ["/srv/private/data"]
        with self.assertRaisesRegex(ValueError, "read policy"):
            preflight.validate_config(value, PINS)

    def test_state_cannot_overlap_source_in_either_direction(self):
        for state in ("/srv/source", "/srv/source/state", "/srv"):
            with self.subTest(state=state):
                value = config()
                value["hosts"]["worker"]["allowed_write_path_prefixes"] = ["/srv"]
                value["hia_worker"]["state_root"] = state
                with self.assertRaisesRegex(ValueError, "disjoint"):
                    preflight.validate_config(value, PINS)

    def test_write_policy_is_not_expanded(self):
        value = config()
        value["hia_worker"]["state_root"] = "/srv/ungranted-state"
        with self.assertRaisesRegex(ValueError, "writable private root"):
            preflight.validate_config(value, PINS)

    def test_path_traversal_relative_paths_and_controls_are_rejected(self):
        for path in ("../inputs", "/srv/../private", "/srv/./inputs", "/srv/in\nputs", "/srv/\0x"):
            with self.subTest(path=path):
                value = config()
                value["hia_worker"]["artifact_roots"] = [path]
                with self.assertRaises(ValueError):
                    preflight.validate_config(value, PINS)

    def test_resource_booleans_and_out_of_range_values_are_rejected(self):
        for key, value in (("timeout_seconds", True), ("timeout_seconds", 0),
                           ("timeout_seconds", 3601), ("memory_max_bytes", True),
                           ("memory_max_bytes", 1024), ("memory_max_bytes", 17 * 1024**3)):
            with self.subTest(key=key, value=value):
                candidate = config()
                candidate["hia_worker"][key] = value
                with self.assertRaisesRegex(ValueError, "resource limits"):
                    preflight.validate_config(candidate, PINS)

    def test_bad_pin_shapes_are_rejected(self):
        for invalid in ({}, {**PINS, "extra": "0" * 64}, {**PINS, "worker_sha256": "A" * 64},
                        {**PINS, "worker_sha256": 0}, {**PINS, "worker_sha256": "0" * 63}):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "SHA256"):
                    preflight.validate_pins(invalid)


def compiler_selection(delivery=None, execution=None):
    value = {"selfhost_compiler_manifest": "/srv/compiler/manifest.json",
             "selfhost_compiler_sha256": "4" * 64}
    if delivery is not None:
        value["selfhost_delivery_profile"] = delivery
    if execution is not None:
        value["selfhost_execution_profile"] = execution
    return value


class SelectedProfileBoundary(unittest.TestCase):
    def test_explicit_object_shared_and_leaf_profiles_keep_exact_source_pins(self):
        selections = [compiler_selection()]
        for delivery, execution in preflight.DELIVERY_EXECUTION.items():
            selections.extend([compiler_selection(delivery), compiler_selection(delivery, execution)])
        for selection in selections:
            with self.subTest(selection=selection):
                value = config()
                value["hia_worker"].update(selection)
                before = copy.deepcopy(value)
                profile = preflight.validate_config(value, PINS)
                self.assertEqual(preflight.profile_selection(profile), selection)
                self.assertEqual(value, before)

    def test_helper_pin_is_required_only_for_the_explicit_paired_selection(self):
        selection = {"native_helpers_manifest": "/srv/helpers/bundle.json", "native_helpers_sha256": "5" * 64}
        pins = {**PINS, "native_helpers_sha256": selection["native_helpers_sha256"]}
        value = config()
        value["hia_worker"].update(selection)
        self.assertEqual(preflight.validate_pins(pins, selection=selection), pins)
        self.assertEqual(preflight.validate_config(value, pins)["native_helpers_sha256"], "5" * 64)
        for observed, selected in ((pins, {}), (PINS, selection),
                ({**pins, "native_helpers_sha256": "6" * 64}, selection),
                ({**pins, "producer": "leaf"}, selection)):
            with self.subTest(observed=observed, selected=selected), self.assertRaises(ValueError):
                preflight.validate_pins(observed, selection=selected)

    def test_partial_null_unknown_and_cross_version_selections_are_rejected(self):
        invalid = [{key: None} for key in preflight.SELECTION_FIELDS]
        invalid.extend([{key: value} for key, value in compiler_selection().items()])
        invalid.extend([
            {"native_helpers_manifest": "/srv/helpers/bundle.json"},
            {"native_helpers_sha256": "5" * 64},
            compiler_selection("selfhost-scalar-leaf-v2"),
            compiler_selection("selfhost-scalar-leaf-v1", "selfhost-scalar-shared-execution-v1"),
            compiler_selection("selfhost-scalar-shared-v1", "selfhost-scalar-leaf-execution-v1"),
            compiler_selection(execution="selfhost-scalar-leaf-execution-v1"),
            {**compiler_selection(), "selfhost_compiler_sha256": "A" * 64},
            {**compiler_selection(), "selfhost_compiler_manifest": "/srv/../compiler.json"},
            {**compiler_selection(), "arbitrary_command": "anything"},
        ])
        for selection in invalid:
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                preflight.validate_selection(selection)

    def test_selected_manifests_cannot_escape_read_policy_or_overlap_state(self):
        for prefix in ("native_helpers", "selfhost_compiler"):
            for path in ("/ungranted/manifest.json", "/srv/private/manifest.json", "/srv/state/hia/manifest.json"):
                with self.subTest(prefix=prefix, path=path):
                    value = config()
                    value["hia_worker"].update({prefix + "_manifest": path, prefix + "_sha256": "4" * 64})
                    pins = {**PINS, **({"native_helpers_sha256": "4" * 64} if prefix == "native_helpers" else {})}
                    with self.assertRaisesRegex(ValueError, "outside protected roots and mutable state"):
                        preflight.validate_config(value, pins)

    def test_versioned_candidate_cannot_downgrade_or_implicitly_add_selection(self):
        record = {"schema": preflight.SELECTION_SCHEMA, "options": compiler_selection()}
        candidate = {"schema": preflight.SELECTED_SCHEMA, "worker_selection": record}
        self.assertEqual(preflight.candidate_selection(candidate), compiler_selection())
        self.assertEqual(preflight.candidate_selection({"schema": preflight.SCHEMA}), {})
        for value in ({"schema": preflight.SCHEMA, "worker_selection": record},
                {"schema": preflight.SELECTED_SCHEMA},
                {"schema": preflight.SELECTED_SCHEMA, "worker_selection": {**record, "extra": True}},
                {"schema": preflight.SELECTED_SCHEMA, "worker_selection": {**record, "schema": "future"}},
                {"schema": preflight.SELECTED_SCHEMA, "worker_selection": {**record, "options": {}}}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                preflight.candidate_selection(value)

    def test_manifest_command_uses_exact_fixed_selection_without_request_execution(self):
        selection = compiler_selection("selfhost-scalar-leaf-v1", "selfhost-scalar-leaf-execution-v1")
        leaf = {"schema": "hepta.hia.native-scalar-leaf-producer.v1",
                "profile": "hepta.hia.native-pure-u8-leaf-producer.x86_64.v1",
                "target": "x86_64-unknown-linux-gnu", "output_profile": "elf-relocatable"}
        completed = subprocess.CompletedProcess([], 0, preflight.json_bytes(PINS), b"")
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(preflight, "read_json", return_value=(leaf, {})) as read, \
                mock.patch.object(preflight.subprocess, "run", return_value=completed) as run:
            root = Path(directory)
            result = preflight.installed_pins(root, Path("/usr/bin/python3"), selection=selection)
        self.assertEqual(result, PINS)
        self.assertEqual(run.call_args.args[0], ["/usr/bin/python3", "-B", "-E", "-s", "-m",
            "hepta.hia_agent_worker", "--installation-manifest", "--selfhost-compiler-manifest",
            selection["selfhost_compiler_manifest"], "--selfhost-compiler-sha256", "4" * 64,
            "--selfhost-delivery-profile", "selfhost-scalar-leaf-v1",
            "--selfhost-execution-profile", "selfhost-scalar-leaf-execution-v1"])
        self.assertEqual(run.call_args.kwargs, {"cwd": root, "capture_output": True, "timeout": 60})
        self.assertEqual(read.call_count, 2)
        self.assertEqual(read.call_args.args[-1], "4" * 64)

    def test_wrong_manifest_version_or_producer_is_refused_before_subprocess(self):
        leaf = {"schema": "hepta.hia.native-scalar-leaf-producer.v1",
                "profile": "hepta.hia.native-pure-u8-leaf-producer.x86_64.v1",
                "target": "x86_64-unknown-linux-gnu", "output_profile": "elf-relocatable"}
        for key in leaf:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as directory, \
                    mock.patch.object(preflight, "read_json", return_value=({**leaf, key: "unsupported"}, {})), \
                    mock.patch.object(preflight.subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "version/profile"):
                    preflight.installed_pins(Path(directory), Path("/usr/bin/python3"),
                        selection=compiler_selection("selfhost-scalar-leaf-v1"))
                run.assert_not_called()

    def test_v4_helper_keeps_fixed_manifest_argv_and_complete_pin_checks(self):
        selection = {"native_helpers_manifest": "/srv/helpers/artifacts-v4.json",
                     "native_helpers_sha256": "5" * 64}
        pins = {**PINS, "native_helpers_sha256": "5" * 64}
        outcomes = (
            (0, pins, None),
            (2, pins, "installation-manifest command failed"),
            (0, PINS, "complete worker/backend/catalog"),
            (0, {**pins, "native_helpers_sha256": "6" * 64}, "differs from its explicit selection"),
        )
        for code, observed, error in outcomes:
            with self.subTest(code=code, observed=observed), tempfile.TemporaryDirectory() as directory, \
                    mock.patch.object(preflight, "read_json", return_value=(
                        {"schema": "hepta.hia.native-helpers.v4"}, {})) as read, \
                    mock.patch.object(preflight.subprocess, "run", return_value=
                        subprocess.CompletedProcess([], code, preflight.json_bytes(observed), b"")) as run:
                root = Path(directory)
                if error is None:
                    self.assertEqual(preflight.installed_pins(root, Path("/usr/bin/python3"),
                        selection=selection), pins)
                else:
                    with self.assertRaisesRegex(ValueError, error):
                        preflight.installed_pins(root, Path("/usr/bin/python3"), selection=selection)
                self.assertEqual(run.call_args.args[0], ["/usr/bin/python3", "-B", "-E", "-s", "-m",
                    "hepta.hia_agent_worker", "--installation-manifest", "--native-helpers-manifest",
                    selection["native_helpers_manifest"], "--expected-native-helpers-sha256", "5" * 64])
                self.assertEqual(run.call_args.kwargs, {"cwd": root, "capture_output": True, "timeout": 60})
                self.assertEqual(read.call_count, 1 if code else 2)
                self.assertTrue(all(call.args[-1] == "5" * 64 for call in read.call_args_list))


def pipeline_selection(root="/srv/source"):
    return {
        "complete_pipeline_source_profile": "hepta.hia.agent.complete-pipeline-source-object.v1",
        "complete_pipeline_source_root": root,
        "complete_pipeline_source_manifest": "/srv/pipeline/build.json",
        "complete_pipeline_source_manifest_sha256": "4" * 64,
        "complete_pipeline_source_cold_report": "/srv/pipeline/cold.json",
        "complete_pipeline_source_cold_report_sha256": "5" * 64,
    }


def pipeline_records():
    # Shallow transport records, not source/cold/native qualification evidence.
    cold = {"schema": "hepta.hia.selfhost-cold-replay.v1", "status": "COLD_SELFHOST_REPLAY_PASS",
            "profile": "inert-protocol-fixture", "returncode": 0}
    manifest = {"schema": "hepta.hia.core-workspace-pipeline-build.v2", "status": "NATIVE_WORKSPACE_PIPELINE_BUILT",
                "profile": cold["profile"], "executable_path": "hia-workspace-compile", "cold_report_sha256": "5" * 64}
    return manifest, cold


class CompletePipelineBoundary(unittest.TestCase):
    def test_all_six_fields_are_required_and_exclusive(self):
        selection = pipeline_selection()
        self.assertEqual(tuple(selection), preflight.PIPELINE_FIELDS)
        self.assertEqual(preflight.validate_selection(selection), selection)
        for mask in range(1, 63):
            partial = {key: selection[key] for n, key in enumerate(selection) if mask & (1 << n)}
            with self.subTest(mask=mask), self.assertRaisesRegex(ValueError, "all six fields"):
                preflight.validate_selection(partial)
        for field in preflight.SELECTION_FIELDS - set(preflight.PIPELINE_FIELDS):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "exclusively"):
                preflight.validate_selection({**selection, field: "unexpected-selection"})
        for field in selection:
            for value in (None, ""):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    preflight.validate_selection({**selection, field: value})

    def test_profile_paths_hashes_and_distinct_originals_are_checked(self):
        selection = pipeline_selection()
        changes = {"complete_pipeline_source_profile": "complete-pipeline-default",
                   "complete_pipeline_source_root": "relative",
                   "complete_pipeline_source_manifest": "/srv/../build.json",
                   "complete_pipeline_source_manifest_sha256": "A" * 64,
                   "complete_pipeline_source_cold_report": selection["complete_pipeline_source_manifest"],
                   "complete_pipeline_source_cold_report_sha256": "f" * 63}
        for field, value in changes.items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                preflight.validate_selection({**selection, field: value})

    def test_v3_is_required_without_widening_v1_or_v2(self):
        options = pipeline_selection()
        record = {"schema": preflight.PIPELINE_SELECTION_SCHEMA, "options": options}
        candidate = {"schema": preflight.PIPELINE_SCHEMA, "worker_selection": record}
        self.assertEqual(preflight.candidate_selection(candidate), options)
        for schema, selection_schema, selected in (
                (preflight.SCHEMA, preflight.PIPELINE_SELECTION_SCHEMA, options),
                (preflight.SELECTED_SCHEMA, preflight.SELECTION_SCHEMA, options),
                (preflight.SELECTED_SCHEMA, preflight.PIPELINE_SELECTION_SCHEMA, options),
                (preflight.PIPELINE_SCHEMA, preflight.SELECTION_SCHEMA, options),
                (preflight.PIPELINE_SCHEMA, preflight.PIPELINE_SELECTION_SCHEMA, compiler_selection()),
                (preflight.PIPELINE_SCHEMA, preflight.PIPELINE_SELECTION_SCHEMA, {})):
            with self.subTest(schema=schema, selection_schema=selection_schema, selected=selected), self.assertRaises(ValueError):
                preflight.candidate_selection({"schema": schema,
                    "worker_selection": {"schema": selection_schema, "options": selected}})

    def test_policy_covers_originals_and_both_fixed_executables(self):
        value = config()
        value["hia_worker"].update(pipeline_selection())
        self.assertEqual(preflight.profile_selection(preflight.validate_config(value, PINS)), pipeline_selection())
        for path in ("/srv/source", "/srv/source/" + preflight.PIPELINE_LAUNCHER,
                     "/srv/pipeline/build.json", "/srv/pipeline/cold.json", "/srv/pipeline/hia-workspace-compile"):
            changed = copy.deepcopy(value)
            changed["hosts"]["worker"]["protected_path_prefixes"] = [path]
            with self.subTest(protected=path), self.assertRaisesRegex(ValueError, "policy|permitted installation"):
                preflight.validate_config(changed, PINS)
        changed = copy.deepcopy(value)
        changed["hosts"]["worker"]["allowed_read_path_prefixes"] = [
            "/usr/bin", "/srv/source", "/srv/state", "/srv/inputs",
            "/srv/pipeline/build.json", "/srv/pipeline/cold.json"]
        with self.assertRaisesRegex(ValueError, "permitted installation"):
            preflight.validate_config(changed, PINS)
        for field, path in (("complete_pipeline_source_root", "/srv/source/other"),
                            ("complete_pipeline_source_manifest", "/srv/state/hia/build.json"),
                            ("complete_pipeline_source_cold_report", "/srv/state/hia/cold.json")):
            changed = copy.deepcopy(value)
            changed["hia_worker"][field] = path
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "worker root|permitted installation"):
                preflight.validate_config(changed, PINS)

    def test_manifest_command_matches_the_isolated_source_entry_and_rechecks_both_records(self):
        records = pipeline_records()
        for code, observed, error in ((0, PINS, None), (2, PINS, "installation-manifest command failed"),
                (0, {**PINS, "native_helpers_sha256": "6" * 64}, "complete worker/backend/catalog")):
            with self.subTest(code=code, observed=observed), tempfile.TemporaryDirectory() as directory, \
                    mock.patch.object(preflight, "read_json", side_effect=[(record, {}) for record in records * 2]) as read, \
                    mock.patch.object(preflight.subprocess, "run", return_value=
                        subprocess.CompletedProcess([], code, preflight.json_bytes(observed), b"")) as run:
                root = Path(directory)
                selected = pipeline_selection(str(root))
                if error is None:
                    self.assertEqual(preflight.installed_pins(root, Path("/usr/bin/python3"), selection=selected), PINS)
                else:
                    with self.assertRaisesRegex(ValueError, error):
                        preflight.installed_pins(root, Path("/usr/bin/python3"), selection=selected)
                self.assertEqual(run.call_args.args[0], ["/usr/bin/python3", "-I", "-B", str(root / preflight.PIPELINE_LAUNCHER),
                    *[part for field in preflight.PIPELINE_FIELDS for part in ("--" + field.replace("_", "-"), selected[field])],
                    "--installation-manifest"])
                self.assertEqual(run.call_args.kwargs, {"cwd": root, "capture_output": True, "timeout": 60})
                self.assertEqual([call.args[-1] for call in read.call_args_list], ["4" * 64, "5" * 64] * (1 if code else 2))

    def test_manifest_version_or_cold_binding_failure_precedes_subprocess(self):
        manifest, cold = pipeline_records()
        variants = [(0, "schema", "future"), (0, "executable_path", "arbitrary-program"),
                    (0, "cold_report_sha256", "6" * 64), (0, "profile", "different"),
                    (1, "schema", "future"), (1, "status", "STARTED"), (1, "returncode", False)]
        for index, field, value in variants:
            records = [copy.deepcopy(manifest), copy.deepcopy(cold)]
            records[index][field] = value
            with self.subTest(index=index, field=field), tempfile.TemporaryDirectory() as directory, \
                    mock.patch.object(preflight, "read_json", side_effect=[(record, {}) for record in records]), \
                    mock.patch.object(preflight.subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "versions or binding"):
                    preflight.installed_pins(Path(directory), Path("/usr/bin/python3"),
                        selection=pipeline_selection(directory))
                run.assert_not_called()

    def test_wrong_source_root_and_tools_cache_cannot_start_the_launcher(self):
        for cache in (None, "__pycache__", "builder.pyc", "builder.so"):
            with self.subTest(cache=cache), tempfile.TemporaryDirectory() as directory, \
                    mock.patch.object(preflight.subprocess, "run") as run:
                root = Path(directory)
                if cache is not None:
                    (root / "tools").mkdir()
                    path = root / "tools" / cache
                    path.mkdir() if cache == "__pycache__" else path.write_bytes(b"unselected-cache")
                selection = pipeline_selection(str(root) if cache else "/srv/different-source")
                with self.assertRaisesRegex(ValueError, "measured worker source|cache or binary shadow"):
                    preflight.installed_pins(root, Path("/usr/bin/python3"), selection=selection)
                run.assert_not_called()


class InputBoundary(unittest.TestCase):
    def test_current_worker_resource_loop_is_covered_by_literal_inventory(self):
        source = (preflight.ROOT / "hepta/hia_agent_contract.py").read_bytes()
        module = ast.parse(source)
        manifest = next(node for node in module.body
                        if isinstance(node, ast.FunctionDef) and node.name == "installation_manifest")
        loops = [node for node in ast.walk(manifest)
                 if isinstance(node, ast.For) and isinstance(node.target, ast.Name)
                 and node.target.id == "native_source"]
        self.assertEqual(len(loops), 1)
        self.assertIsInstance(loops[0].iter, ast.Tuple)
        names = []
        for item in loops[0].iter.elts:
            self.assertIsInstance(item, ast.Starred)
            self.assertIsInstance(item.value, ast.Name)
            names.append(item.value.id)
        self.assertEqual(tuple(names), preflight.RESOURCE_GROUPS)
        declarations = {target.id: ast.literal_eval(node.value)
                        for node in module.body if isinstance(node, ast.Assign)
                        for target in node.targets
                        if isinstance(target, ast.Name) and target.id in names}
        expected = tuple(path for name in names for path in declarations[name])
        self.assertEqual(preflight.resource_documents(source), expected)
        self.assertIn("tools/check_hia_arm64_scalar_object.py", expected)

    def test_current_arm64_worker_selectors_remain_explicitly_unsupported(self):
        worker = ast.parse((preflight.ROOT / "hepta/hia_agent_worker.py").read_bytes())
        flags = [node.args[0].value for node in ast.walk(worker)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                 and node.func.attr == "add_argument" and node.args
                 and isinstance(node.args[0], ast.Constant)
                 and isinstance(node.args[0].value, str)
                 and node.args[0].value.startswith("--hosted-scalar-object-")]
        self.assertTrue(flags)
        for flag in flags:
            field = flag[2:].replace("-", "_")
            with self.subTest(field=field):
                self.assertNotIn(field, preflight.SELECTION_FIELDS)
                with self.assertRaisesRegex(ValueError, "unknown fields"):
                    preflight.validate_selection({field: "unqualified-selection"})
                value = config()
                value["hia_worker"][field] = "unqualified-selection"
                with self.assertRaisesRegex(ValueError, "unknown fields"):
                    preflight.validate_config(value, PINS)

    def test_resource_inventory_reads_all_known_literal_groups_without_imports(self):
        source = b"NATIVE_SOURCE_FILES = ('examples/hia_bootstrap/native.hepta',)\nPUBLICATION_BUILD_FILES = ('tools/generate_native.py', 'tools/native.S')\nBACKEND_BUILD_FILES = ('docs/NATIVE_ABI.json',)\n"
        self.assertEqual(set(preflight.resource_documents(source)), {
            "examples/hia_bootstrap/native.hepta", "tools/generate_native.py", "tools/native.S", "docs/NATIVE_ABI.json"})
        self.assertEqual(preflight.resource_documents(b"DISCOVERY_FILES = ()"), ())

    def test_resource_inventory_refuses_expressions_duplicate_paths_and_unsafe_paths(self):
        for source in (b"NATIVE_SOURCE_FILES = compute_resources()",
                b"NATIVE_SOURCE_FILES = ('../outside.hepta',)",
                b"NATIVE_SOURCE_FILES = ('/tmp/outside.hepta',)",
                b"NATIVE_SOURCE_FILES = ('hepta/unlisted.py',)",
                b"NATIVE_SOURCE_FILES = ('examples/hia_bootstrap/a.hepta',)\nSOURCE_BUILD_FILES = ('examples/hia_bootstrap/a.hepta',)",
                b"NATIVE_SOURCE_FILES = ()\nNATIVE_SOURCE_FILES = ()"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                preflight.resource_documents(source)

    def test_discovery_inventory_includes_new_pinned_guidance(self):
        names = (*sorted(preflight.REQUIRED_WORKER_DOCS), "HIA_AGENT_MACRO_POLICY.md")
        source = ("DISCOVERY_FILES = " + repr(names)).encode()
        self.assertEqual(preflight.discovery_documents(source), names)

    def test_discovery_inventory_does_not_execute_expressions(self):
        with self.assertRaises(ValueError):
            preflight.discovery_documents(b"DISCOVERY_FILES = compute_inventory()")

    def test_discovery_inventory_refuses_duplicates_traversal_and_missing_contracts(self):
        base = sorted(preflight.REQUIRED_WORKER_DOCS)
        for names in (base + [base[0]], base + ["../other.md"], base[:-1]):
            with self.subTest(names=names):
                with self.assertRaises(ValueError):
                    preflight.discovery_documents(("DISCOVERY_FILES = " + repr(names)).encode())

    def test_discovery_inventory_refuses_redefinitions(self):
        source = ("DISCOVERY_FILES = " + repr(tuple(preflight.REQUIRED_WORKER_DOCS)) + "\n") * 2
        with self.assertRaises(ValueError):
            preflight.discovery_documents(source.encode())

    def test_strict_json_preserves_unicode_and_integer_identity(self):
        value = {"测试": "上下文", "generation": "18446744073709551615", "counter": 17}
        self.assertEqual(preflight.decode(preflight.json_bytes(value)), value)

    def test_duplicate_members_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            preflight.decode(b'{"nested":{"pin":"a","pin":"b"}}')

    def test_nonfinite_numbers_cannot_enter_pin_documents(self):
        for value in (b'NaN', b'Infinity', b'-Infinity', b'1e400'):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    preflight.decode(value)

    def test_oversized_capture_is_rejected(self):
        with mock.patch.object(preflight, "MAX_JSON_BYTES", 32):
            with self.assertRaisesRegex(ValueError, "bound"):
                preflight.decode(b'"' + b"x" * 40 + b'"')

    def test_failed_and_partial_tools_list_are_rejected_before_contract_loading(self):
        cases = [[], {"error": {"message": "failed"}},
                 {"jsonrpc": "2.0", "result": {"tools": [], "nextCursor": "later"}},
                 {"result": {"tools": []}}, {"tools": [], "nextCursor": ""}]
        for value in cases:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    preflight.complete_tools(value)

    def test_pending_probe_retains_an_immutable_original_operation(self):
        args = {"section": "manifest"}
        response = {"status": "accepted", "operation": {"host": "worker", "job_id": "original"}}
        error = preflight.IncompleteProbe("hia_describe", args, response)
        args["section"] = "changed"
        response["operation"]["job_id"] = "replacement"
        self.assertEqual(error.recovery["arguments"], {"section": "manifest"})
        self.assertEqual(error.recovery["response"]["operation"]["job_id"], "original")
        self.assertEqual(error.recovery["retry_action"], "observe_original")


class SourceBoundary(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-candidate-source-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.git("init", "--quiet")
        (self.root / "source.py").write_text("VERSION = 1\n")
        self.git("add", "source.py")
        self.git("-c", "user.name=Test fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "-m", "test source")
        self.revision = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True)

    def test_clean_source_binds_full_commit(self):
        identity = preflight.source_identity(self.root, self.revision)
        self.assertTrue(identity["clean"])
        self.assertEqual(identity["commit"], self.revision)

    def test_revision_mismatch_does_not_choose_another_branch(self):
        with self.assertRaisesRegex(ValueError, "HEAD differs"):
            preflight.source_identity(self.root, "0" * 40)

    def test_moving_branch_names_are_not_source_pins(self):
        with self.assertRaisesRegex(ValueError, "40-character"):
            preflight.source_identity(self.root, "HEAD")

    def test_dirty_source_requires_explicit_development_mode(self):
        (self.root / "source.py").write_text("VERSION = 2\n")
        with self.assertRaisesRegex(ValueError, "dirty"):
            preflight.source_identity(self.root, self.revision)
        identity = preflight.source_identity(self.root, self.revision, allow_dirty=True)
        self.assertFalse(identity["clean"])
        self.assertTrue(identity["changes"])

    def test_untracked_source_cannot_receive_clean_identity(self):
        (self.root / "extra.py").write_text("CHANGED = True\n")
        with self.assertRaisesRegex(ValueError, "dirty"):
            preflight.source_identity(self.root, self.revision)

    def test_bootstrap_read_refuses_symbolic_links_and_fifos(self):
        link = self.root / "source-link.py"
        link.symlink_to(self.root / "source.py")
        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        for path in (link, fifo):
            with self.subTest(path=path):
                with self.assertRaises((ValueError, OSError)):
                    preflight.bootstrap_read(path)

    def test_bootstrap_read_refuses_other_user_writes(self):
        path = self.root / "source.py"
        path.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "trusted"):
            preflight.bootstrap_read(path)

    def test_git_blob_identity_matches_actual_git_hash(self):
        raw = (self.root / "source.py").read_bytes()
        expected = self.git("rev-parse", self.revision + ":source.py").strip()
        self.assertEqual(preflight.blob_sha(raw), expected)


class CompilerResourceBoundary(unittest.TestCase):
    RESOURCES = (
        "experiments/hia_compiler_owners_modular/frontend_bool_ops.hepta",
        "experiments/hia_word64_consumers/word64_sources/object_recursive_bool_word64.hepta",
        "experiments/hia_compiler_modules_v5/sources/compiler_module_v5_linker.hepta",
    )

    @staticmethod
    def source(group, values):
        return (group + " = " + repr(values) + "\n").encode()

    def test_current_compiler_source_data_remains_a_finite_literal_inventory(self):
        for values in (self.RESOURCES, list(self.RESOURCES)):
            with self.subTest(container=type(values).__name__):
                self.assertEqual(preflight.resource_documents(
                    self.source("COMPILER_BUILD_FILES", values)), self.RESOURCES)
        for path in self.RESOURCES:
            with self.subTest(path=path):
                self.assertEqual(preflight.resource_documents(
                    self.source("COMPILER_BUILD_FILES", (path,))), (path,))

    def test_compiler_experiment_paths_cannot_move_to_other_resource_groups(self):
        for group in preflight.RESOURCE_GROUPS:
            if group == "COMPILER_BUILD_FILES":
                continue
            for path in self.RESOURCES:
                with self.subTest(group=group, path=path):
                    with self.assertRaisesRegex(ValueError, "bounded literal contract paths"):
                        preflight.resource_documents(self.source(group, (path,)))

    def test_compiler_experiment_path_neighbors_remain_outside_the_closed_domain(self):
        for path in self.RESOURCES:
            neighbors = (
                path + ".py", path + ".other", path.rsplit("/", 1)[0] + "/other.hepta",
                path.replace("experiments/", "experiments//", 1),
                path.replace("experiments/", "experiments/../", 1),
                path.replace("/", "\\", 1), "./" + path, "/" + path,
                path.upper(), path + "\n", path + "\0",
            )
            for neighbor in neighbors:
                with self.subTest(path=neighbor):
                    with self.assertRaisesRegex(ValueError, "bounded literal contract paths"):
                        preflight.resource_documents(
                            self.source("COMPILER_BUILD_FILES", (neighbor,)))

    def test_compiler_resource_exceptions_do_not_evaluate_expressions_or_accept_other_types(self):
        for expression in (
                "compute_resources()", "OTHER_RESOURCES",
                repr(self.RESOURCES) + " + ()",
                "[path for path in " + repr(self.RESOURCES) + "]",
                "(*" + repr(self.RESOURCES) + ",)"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                preflight.resource_documents(("COMPILER_BUILD_FILES = " + expression + "\n").encode())
        for value in (None, True, 1, self.RESOURCES[0].encode(), [self.RESOURCES[0]],
                      {"path": self.RESOURCES[0]}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "bounded literal contract paths"):
                preflight.resource_documents(self.source("COMPILER_BUILD_FILES", (value,)))

    def test_compiler_resource_exceptions_keep_redefinition_duplicate_and_group_limits(self):
        declaration = self.source("COMPILER_BUILD_FILES", self.RESOURCES)
        with self.assertRaisesRegex(ValueError, "redefined"):
            preflight.resource_documents(declaration + declaration)
        with self.assertRaisesRegex(ValueError, "oversized or repeats"):
            preflight.resource_documents(
                self.source("COMPILER_BUILD_FILES", self.RESOURCES + self.RESOURCES[:1]))
        values = self.RESOURCES + tuple(
            f"examples/hia_bootstrap/compiler_{index}.hepta" for index in range(2045))
        self.assertEqual(len(values), 2048)
        self.assertEqual(preflight.resource_documents(
            self.source("COMPILER_BUILD_FILES", values)), values)
        with self.assertRaisesRegex(ValueError, "bounded literal contract paths"):
            preflight.resource_documents(self.source(
                "COMPILER_BUILD_FILES", values + ("examples/hia_bootstrap/compiler_extra.hepta",)))

    def test_compiler_resource_exceptions_keep_the_complete_aggregate_limit(self):
        native = tuple(f"examples/hia_bootstrap/native_{index}.hepta" for index in range(2048))
        compiler = self.RESOURCES + tuple(
            f"examples/hia_bootstrap/compiler_{index}.hepta" for index in range(2045))
        source = (self.source("NATIVE_SOURCE_FILES", native)
                  + self.source("COMPILER_BUILD_FILES", compiler))
        expected = native + compiler
        self.assertEqual(len(expected), 4096)
        self.assertEqual(preflight.resource_documents(source), expected)
        with self.assertRaisesRegex(ValueError, "oversized or repeats"):
            preflight.resource_documents(source + self.source(
                "SOURCE_BUILD_FILES", ("examples/hia_bootstrap/aggregate_extra.hepta",)))



if __name__ == "__main__":
    unittest.main()
