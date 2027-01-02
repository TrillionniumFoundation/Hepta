"""Private M3 JSON boundaries. Wire fixtures are not native observations.

Real construction/intake/Worker qualification uses the independent frozen
builders. These controls never create executable bytes or claim qualification.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_module_compiler_v9_generation_json_producer as policy
from hepta import hia_module_core_json_intake as intake
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE
from experiments.hia_compiler_modules_v9_generations import build_json_core_profile as builder


def observation_fixture():
    # This deliberately simple JSON is only a wire-binding fixture, not Core.
    raw, canonical = b' {"z": -0, "a": "\\u00e9"}\r\n', b'{"a":"\xc3\xa9","z":0}'
    owners = {role: {"manifest_sha256": str(i) * 64, "compiler_sha256": "9" * 64}
              for i, role in enumerate(intake.COUNTS, 1)}
    owners["compiler_sha256"] = "9" * 64
    artifact = {"id": "artifact-original", "sha256": policy.digest(raw), "uri": "hia:artifact:original"}
    admission = {"schema": intake.ADMISSION_SCHEMA, "observation_scope": "a" * 32, "invocation": 3,
        "canonical_core_sha256": policy.digest(canonical), "canonical_bytes": len(canonical),
        "native_entry_completed": True, "return_status": 0, "owner_binding": owners}
    roles = ("json_decode_identity", "json_decode_identity", "json_canonical_identity",
             "json_decode_identity", "core_admission_identity")
    stages = []
    for i, (stage, role) in enumerate(zip(intake.STAGES, roles, strict=True)):
        source = raw if i < 3 else canonical
        stages.append({"stage": stage, "owner_role": role, "input_sha256": policy.digest(source),
            "input_bytes": len(source), "max_nodes": intake.MAX_NODES if i < 4 else None,
            "max_depth": (128 if i == 0 else 64) if i < 4 else None,
            "api_completed": True, "output_sha256": policy.digest(canonical) if i == 2 else None,
            "output_bytes": len(canonical) if i == 2 else None})
    result = {"schema": intake.OBSERVATION_SCHEMA, "owner_profile": intake.PROFILE,
        "observation_scope": "a" * 32, "invocation": 3, "caller_kind": "agent_candidate_import",
        "original_artifact_reference": artifact, "raw_input_sha256": policy.digest(raw), "raw_input_bytes": len(raw),
        "canonical_core_sha256": policy.digest(canonical), "canonical_bytes": len(canonical),
        "stages": stages, "completed_owner_calls_by_role": dict(intake.COUNTS),
        "core_admission_observation": admission, "owner_binding": owners}
    return result, raw, canonical, artifact, owners


class PrivateIntakeWireTests(unittest.TestCase):
    def setUp(self):
        self.value, self.raw, self.canonical, self.artifact, self.owners = observation_fixture()

    def check(self, value=None, raw=None, artifact=None):
        return intake.validate_intake(self.value if value is None else value, self.raw if raw is None else raw,
            self.canonical, self.artifact if artifact is None else artifact, self.owners)

    def test_retained_consumer_does_not_execute_or_map_any_owner(self):
        with patch.object(intake._PrivateJsonImage, "__init__", side_effect=AssertionError("wire mapped native code")):
            self.assertIs(self.check(), self.value)

    def test_same_canonical_bytes_do_not_authorize_a_different_original_wire(self):
        raw = b' {"a":"\xc3\xa9","z":0} '
        self.assertEqual(json.loads(raw), json.loads(self.raw))
        artifact = {**self.artifact, "sha256": policy.digest(raw)}
        with self.assertRaisesRegex(ValueError, "original bytes"):
            self.check(raw=raw, artifact=artifact)

    def test_original_reference_and_each_stage_input_are_bound(self):
        for name, value in (("id", "another"), ("uri", "hia:other"), ("sha256", "0" * 64)):
            with self.subTest(reference=name), self.assertRaises(ValueError):
                self.check(artifact={**self.artifact, name: value})
        for index in range(5):
            changed = deepcopy(self.value)
            changed["stages"][index]["input_sha256"] = "0" * 64
            with self.subTest(stage=index), self.assertRaises(ValueError):
                self.check(changed)

    def test_missing_reordered_duplicate_or_unknown_phases_refuse(self):
        for change in (lambda s: s.pop(), lambda s: s.reverse(), lambda s: s.append(s[0]),
                       lambda s: s[0].update(stage="later_decode")):
            value = deepcopy(self.value)
            change(value["stages"])
            with self.assertRaises(ValueError):
                self.check(value)

    def test_counts_and_api_completion_do_not_coerce_booleans(self):
        for role in intake.COUNTS:
            for wrong in (True, False, 0, 9):
                value = deepcopy(self.value)
                value["completed_owner_calls_by_role"][role] = wrong
                with self.subTest(role=role, wrong=wrong), self.assertRaises(ValueError):
                    self.check(value)
        for index in range(5):
            value = deepcopy(self.value)
            value["stages"][index]["api_completed"] = 1
            with self.assertRaises(ValueError):
                self.check(value)

    def test_old_arm_profile_extra_owner_and_foreign_core_observation_refuse(self):
        for key, replacement in (("owner_profile", "hepta.hia.program.arm64-scalar-hia-lowering-object.v3"),
                ("schema", "hepta.hia.core-json-intake-observation.v1"), ("caller_kind", "agent_envelope")):
            value = deepcopy(self.value);value[key] = replacement
            with self.assertRaises(ValueError):self.check(value)
        value = deepcopy(self.value)
        value["core_admission_observation"]["observation_scope"] = "b" * 32
        with self.assertRaises(ValueError):self.check(value)
        value = deepcopy(self.value)
        value["completed_owner_calls_by_role"]["packet_identity"] = 0
        with self.assertRaises(ValueError):self.check(value)

    def test_modified_canonical_output_and_limits_refuse(self):
        for index, key, wrong in ((2, "output_sha256", "0" * 64), (2, "output_bytes", 1),
                (0, "max_depth", 64), (1, "max_depth", 128), (3, "max_nodes", 1048576),
                (4, "max_nodes", 262144)):
            value = deepcopy(self.value);value["stages"][index][key] = wrong
            with self.subTest(index=index, key=key), self.assertRaises(ValueError):self.check(value)


class PrivateScopeTests(unittest.TestCase):
    def test_unknown_context_objects_fail_closed_and_tokens_restore(self):
        from hepta.hia_native_helpers import current_core_json_intake
        self.assertIsNone(current_core_json_intake())
        token = MODULE_CORE_JSON_INTAKE.set(object())
        try:
            with self.assertRaisesRegex(ValueError, "unknown private"):
                current_core_json_intake()
        finally:MODULE_CORE_JSON_INTAKE.reset(token)
        self.assertIsNone(current_core_json_intake())
        token = MODULE_CORE_JSON_OWNER.set(object())
        try:
            with self.assertRaisesRegex(ValueError, "unknown private"):
                intake.selected_owner()
        finally:MODULE_CORE_JSON_OWNER.reset(token)
        self.assertIsNone(intake.selected_owner())

    def test_process_thread_refusal_precedes_any_image_access(self):
        owner = object.__new__(intake.ModuleCoreJsonOwner)
        owner.owner = (os.getpid(), threading.get_ident())
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.assertRaisesRegex(ValueError, "original process and thread"):
                pool.submit(owner.check_state).result()
        owner.owner = (os.getpid() + 1, threading.get_ident())
        with self.assertRaisesRegex(ValueError, "original process and thread"):
            owner.check_state()

    def test_ambient_json_selector_refuses_before_any_image_access(self):
        owner = object.__new__(intake.ModuleCoreJsonOwner)
        owner.owner = (os.getpid(), threading.get_ident())
        for selector in intake.JSON_SELECTORS:
            with patch.dict(os.environ, {selector: ""}), self.assertRaisesRegex(ValueError, "ambient JSON"):
                owner.check_state()

    def test_default_payload_path_and_original_arm_profile_are_unselected(self):
        from hepta.hia_json_decode import decode_hia_json
        from hepta.hia_native_helpers import current_core_json_intake
        with patch.dict(os.environ, {}, clear=True), patch.object(intake._PrivateJsonImage, "__init__", side_effect=AssertionError("mapped")):
            self.assertIsNone(current_core_json_intake())
            self.assertEqual(decode_hia_json('{"a":1}', max_nodes=3, max_depth=2), {"a": 1})


class ConstructionWireTests(unittest.TestCase):
    def setUp(self):
        from tests.test_hia_module_compiler_v9_generation_core import NativeRecordWireTests
        prior = NativeRecordWireTests("test_wire_validation_does_not_map_or_claim_native_qualification")
        prior.setUp()
        self.source_map, source_pins, self.files, rows = {}, {}, {}, []
        self.process = {"started_ns": 100, "deadline_ns": 200}
        for index, (role, (prefix, source_path, _schema)) in enumerate(policy.ROLES.items()):
            source = policy.capture_original(policy.ROOT / source_path, policy.module.SOURCE_FILE_LIMIT)
            source_pins[role] = policy.original_pin(source)
            self.source_map[source_path] = {"sha256": policy.digest(source.raw)}
            image = b"wire fixture only: " + role.encode()
            output, workspace = image + b"\xa5" * (policy.LIMIT - len(image)), bytes(policy.LIMIT)
            row = deepcopy(prior.native["observations"][0])
            row.update(name=policy.CALLS[role], core_u32=len(image), source_sha256=policy.digest(source.raw),
                output_sha256=policy.digest(output), workspace_sha256=policy.digest(workspace),
                output_storage="owned-cfg-" + policy.CALLS[role] + "-output.bin",
                workspace_storage="owned-cfg-" + policy.CALLS[role] + "-workspace.bin",
                native_started_ns=101 + index * 50, native_finished_ns=140 + index * 50)
            rows.append(row)
            self.files[prefix + ".input.bin"], self.files[prefix + ".image.bin"] = source.raw, image
            for name, raw in ((row["output_storage"], output), (row["workspace_storage"], workspace)):
                self.files[name] = b"\xa7" * 16 + raw + b"\x7a" * 16
        self.request = {"core_manifest_pin": {"wire_fixture": True}, "generation": {"generation": 3},
            "m3_candidate_pins": {"wire_fixture": True}, "json_source_pins": source_pins}
        self.request_raw = policy.wire(self.request)
        self.native = {"schema": policy.NATIVE_SCHEMA, "stage": "m3-json-owners-compile",
            "request_sha256": policy.digest(self.request_raw), **deepcopy(self.request), "entry": prior.native["entry"],
            "compiler_image_sha256": policy.module.IMAGE_SHA, "compiler_payload_sha256": policy.module.PAYLOAD_SHA,
            "observations": rows, "completed_native_calls": 2, "source_unchanged": True}

    def check(self, native=None, files=None):
        policy.check_native(self.native if native is None else native, self.request, self.request_raw,
            self.process, self.files if files is None else files, self.source_map)

    def test_two_fixed_wire_rows_are_checked_without_executing_images(self):
        with patch.object(intake._PrivateJsonImage, "__init__", side_effect=AssertionError("mapped native")):
            self.check()

    def test_each_actual_call_interval_and_sequence_is_inside_original_owner(self):
        for index in range(2):
            for field, wrong in (("native_started_ns", 99), ("native_finished_ns", 200), ("native_started_ns", True)):
                native = deepcopy(self.native);native["observations"][index][field] = wrong
                with self.subTest(index=index, field=field), self.assertRaises(ValueError):self.check(native)
        native = deepcopy(self.native);native["observations"][1]["native_started_ns"] = 120
        with self.assertRaisesRegex(ValueError, "sequential"):self.check(native)

    def test_missing_second_call_wrong_role_or_cold_compiler_refuse(self):
        for action in (lambda n:n.update(completed_native_calls=1), lambda n:n["observations"].pop(),
                lambda n:n["observations"].reverse(), lambda n:n.update(compiler_image_sha256=policy.module.COLD_IMAGE_SHA),
                lambda n:n.update(stage="m2-json-owners-compile"), lambda n:n.update(unknown=True)):
            native = deepcopy(self.native);action(native)
            with self.assertRaises(ValueError):self.check(native)

    def test_full_buffers_guards_and_rehashed_tail_are_not_prefix_checks(self):
        for index, name in enumerate(policy.STORAGE_FILES):
            files = dict(self.files);raw = bytearray(files[name]);raw[-17] ^= 1;files[name] = bytes(raw)
            native = deepcopy(self.native)
            native["observations"][index // 2][("output" if index % 2 == 0 else "workspace") + "_sha256"] = policy.digest(raw[16:-16])
            if index % 2 == 0:
                with self.assertRaisesRegex(ValueError, "untouched output tail"):self.check(native, files)
            files = dict(self.files);files[name] = files[name][:-1]
            with self.assertRaises(ValueError):self.check(files=files)

    def test_source_and_predecessor_pin_cannot_be_swapped(self):
        for role in policy.ROLES:
            native = deepcopy(self.native);native["json_source_pins"][role]["identity"][0] += 1
            with self.assertRaises(ValueError):self.check(native)
        native = deepcopy(self.native);native["generation"] = {"generation": 2}
        with self.assertRaises(ValueError):self.check(native)


class SelectionAndPathTests(unittest.TestCase):
    def test_fifth_worker_flag_is_explicit_and_fails_before_output_creation(self):
        from experiments.hia_compiler_modules_v9_worker.run_worker_qualification import run
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "must-not-be-created"
            for core, generations, private in ((False, False, True), (True, False, True),
                    (False, True, True), (True, True, 1), ("yes", True, True)):
                with self.subTest(core=core, generations=generations, private=private), self.assertRaises(ValueError):
                    run(Path(directory) / "missing.json", "0" * 64, output,
                        native_core=core, generational=generations, native_json=private)
                self.assertFalse(output.exists())

    def test_unclosed_manifest_refuses_before_core_selection_or_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "installation-files";folder.mkdir()
            path = folder / policy.MANIFEST_NAME;raw = policy.wire({"schema": policy.SCHEMA})
            path.write_bytes(raw);path.chmod(0o600)
            with patch.object(policy.core_install, "ModuleV9GenerationCoreSelection", side_effect=AssertionError("early Core selection")):
                with self.assertRaisesRegex(ValueError, "closed explicit"):
                    policy.ModuleV9GenerationJsonSelection(path, policy.digest(raw))
                with self.assertRaisesRegex(ValueError, "operator pin"):
                    policy.ModuleV9GenerationJsonSelection(path, "0" * 64)

    def test_output_cannot_overlap_original_installation_or_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve();manifest = root / "core.json";manifest.write_bytes(b"unselected")
            args = SimpleNamespace(expected_head="1" * 40, core_manifest_sha256="2" * 64,
                                   core_manifest=manifest, output=root / "fresh")
            # A child beneath the original installation is not an independent output.
            with self.assertRaisesRegex(ValueError, "separate"):
                builder.validate_arguments(args)
            args.output = policy.ROOT / "ignored-new-output"
            with self.assertRaises(ValueError):builder.validate_arguments(args)
            self.assertFalse(args.output.exists())

    def test_relative_source_identity_and_invalid_head_fail_before_output_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(expected_head="not-a-head", core_manifest_sha256="2" * 64,
                core_manifest=Path("relative.json"), output=Path(directory) / "fresh")
            with self.assertRaisesRegex(ValueError, "frozen HEAD"):
                builder.validate_arguments(args)
            args.expected_head="1" * 40
            with self.assertRaises(ValueError):builder.validate_arguments(args)
            self.assertFalse(args.output.exists())

    def test_actual_shared_roster_contains_both_json_sources_and_new_controls(self):
        raw, captures = policy.capture_sources();files = policy.decode(raw)["files"]
        for path in [spec[1] for spec in policy.ROLES.values()] + [policy.BUILDER,
                "hepta/hia_module_core_json_intake.py", "hepta/hia_module_compiler_v9_generation_json_producer.py",
                "tests/test_hia_module_compiler_v9_generation_json.py", "docs/HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md"]:
            self.assertEqual(files[path]["sha256"], policy.digest((policy.ROOT / path).read_bytes()))
        self.assertTrue(captures)


class PrivateDescriptionIdentityTests(unittest.TestCase):
    """Metadata and physical-file controls, without native owner qualification."""

    @contextmanager
    def metadata_fixture(self):
        with tempfile.TemporaryDirectory(prefix="hia-private-description-") as directory:
            root = Path(directory).resolve()
            paths = {}
            for name in ("module-source", "generation-source", "core-package",
                         "json-package", "json-source", "json-role"):
                paths[name] = root / name
                paths[name].write_bytes((name + " original bytes\n").encode())
                paths[name].chmod(0o600)

            def snapshot(name):
                return (policy.module._read(paths[name], policy.module.SOURCE_FILE_LIMIT),
                        policy.module.SOURCE_FILE_LIMIT)

            baseline = object.__new__(policy.module.ModuleV9Selection)
            baseline.value, baseline.proof = {"source_map_sha256": "1" * 64}, {"wire_fixture": True}
            baseline.sha256, baseline.source_names = "2" * 64, ()
            baseline.snapshots, baseline.base = [snapshot("module-source")], SimpleNamespace(check=lambda: None)
            baseline._metadata_preimage = policy.wire({"manifest": baseline.value, "proof": baseline.proof})
            child = object.__new__(policy.generation.ModuleV9GenerationSelection)
            child.baseline, child.base = baseline, SimpleNamespace(check=lambda: None)
            child.value, child.sha256 = {"source_map_sha256": "3" * 64}, "4" * 64
            child.proof, child.generation, child.checkout = {}, {"generation": 3}, {"wire_fixture": True}
            child.snapshots = [snapshot("generation-source")]
            child._metadata_preimage = policy.wire({"manifest": child.value, "proof": child.proof,
                "generation": child.generation, "checkout": child.checkout})
            core = object.__new__(policy.core_install.ModuleV9GenerationCoreSelection)
            core.module_selection, core.snapshots, core.originals = child, [snapshot("core-package")], []
            core.value = {"source_map_sha256": "5" * 64,
                "files": {"core-admission.manifest.json": {"sha256": "6" * 64}}}
            core.sha256, core.helper_sha256 = "7" * 64, "8" * 64
            core.core_manifest = {"source_sha256": policy.core_install.CORE_SOURCE_SHA,
                "image_path": "unselected-core.image.bin", "image_sha256": "9" * 64,
                "compiler_sha256": policy.module.IMAGE_SHA}
            core.core_manifest_path = root / "unselected-core-manifest.json"
            core.root = root
            core._preimage = policy.wire({"manifest": core.value, "core": core.core_manifest})
            selected = object.__new__(policy.ModuleV9GenerationJsonSelection)
            selected.core_selection, selected.module_selection, selected.root = core, child, root
            selected.compiler_sha256, selected.sha256 = policy.module.IMAGE_SHA, "a" * 64
            selected.value = {"source_map_sha256": "b" * 64,
                "files": {"private-json-owners.json": {"sha256": "c" * 64}}}
            selected.json_manifests = {}
            for role, (prefix, _source, schema) in policy.ROLES.items():
                selected.value["files"][prefix + ".manifest.json"] = {"sha256": "d" * 64}
                selected.json_manifests[role] = {"schema": schema, "source_sha256": "e" * 64,
                    "image_path": prefix + ".image.bin", "image_sha256": "f" * 64,
                    "compiler_sha256": policy.module.IMAGE_SHA}
            selected.snapshots = [snapshot("json-package")]
            selected.originals = [policy.capture_original(paths["json-source"])]
            selected._preimage = policy.wire({"manifest": selected.value,
                "json": selected.json_manifests, "compiler_sha256": selected.compiler_sha256})
            producer = object.__new__(policy.ModuleV9GenerationJsonProducer)
            producer.json_composition, producer.composition, producer.module_selection = selected, core, child
            producer.owner = (os.getpid(), threading.get_ident())
            producer.binding = SimpleNamespace(check=lambda: None)
            image_identity = {"manifest_sha256": "6" * 64,
                "source_sha256": policy.core_install.CORE_SOURCE_SHA, "image_sha256": "9" * 64}
            producer.core_image = SimpleNamespace(_observation_identity=lambda: dict(image_identity))
            owner = object.__new__(intake.ModuleCoreJsonOwner)
            owner.producer, owner.owner = producer, producer.owner
            owner._owners = selected.owner_identities()
            owner._owner_bytes = intake._wire(owner._owners)
            role_capture = policy.capture_original(paths["json-role"])
            owner._roles = {role: SimpleNamespace(check=role_capture.recheck) for role in policy.ROLES}
            owner._fixed_roles, owner._core_image = tuple(owner._roles.items()), producer.core_image
            producer.json_owner = owner
            base = {"schema": "test-only-base-description", "retained": {"values": [1, 2]}}

            class ExternalNativeBoundary(Exception):
                pass

            original_check = policy.core_install.core_policy.ModuleV9CoreProducer.check_selection

            def check_metadata_boundary(value):
                # Keep the real process/thread, child, source and package checks.
                # Stop before selecting/mapping Core; its physical execution is
                # exercised only by the unchanged full native Worker gate.
                with patch.object(value.binding, "check", side_effect=ExternalNativeBoundary):
                    try:
                        original_check(value)
                    except ExternalNativeBoundary:
                        pass

            def check_fixture_checkout(value):
                self.assertEqual(value, {"wire_fixture": True})

            with (patch.object(policy.module, "source_paths", return_value=()),
                  patch.object(policy.module, "check_repository_imports"),
                  patch.object(policy.generation, "require_checkout", side_effect=check_fixture_checkout),
                  patch.object(policy.core_install.core_policy.ModuleV9CoreProducer,
                               "check_selection", check_metadata_boundary),
                  patch.object(policy.core_install.core, "installed_core_admission",
                               side_effect=AssertionError("metadata fixture cannot map native code")),
                  patch.object(policy.module.SelfhostProducer, "description", autospec=True,
                               side_effect=lambda _producer: deepcopy(base))):
                yield producer, child, selected, paths, base

    def test_description_preserves_all_original_identities_without_mutable_aliases(self):
        with self.metadata_fixture() as (producer, child, selected, _paths, base):
            # Preserve the original public JSON identity formula as the oracle;
            # do not derive both expected and actual from the new pure helper.
            original_json_identity = deepcopy({"schema": policy.SCHEMA, "profile": policy.PROFILE,
                "manifest_sha256": selected.sha256,
                "source_map_sha256": selected.value["source_map_sha256"],
                "qualification": "development", "scope": policy.scope(),
                "native_core_installation": selected.core_selection.identity(),
                "private_json_owner_descriptor_sha256": selected.value["files"]["private-json-owners.json"]["sha256"],
                "owner_binding": selected.owner_identities()})
            expected = {**deepcopy(base), "module_installation": child.identity(),
                "native_core_installation": producer.composition.identity(),
                "native_json_installation": original_json_identity}
            actual = producer.description()
            self.assertEqual(actual, expected)
            actual["module_installation"]["scope"]["execution_authority"] = "consumer change"
            actual["native_core_installation"]["module_installation"]["scope"].clear()
            actual["native_json_installation"]["native_core_installation"]["scope"].clear()
            actual["native_json_installation"]["owner_binding"].clear()
            actual["retained"]["values"].append(3)
            self.assertEqual(producer.description(), expected)
            self.assertEqual(selected.identity(), expected["native_json_installation"])

    def test_description_bounds_source_revalidation_to_entry_and_exit(self):
        with self.metadata_fixture() as (producer, child, _selected, paths, _base):
            # The Core composition combines each child's requirements before
            # checking their complete physical observations. The child.check
            # convenience method is not an entry on this composition path.
            expected = child._check_requirements()
            expected_paths = {item.path for item, _limit, _code, _message in expected}
            self.assertEqual(expected_paths, {paths["module-source"], paths["generation-source"]})
            observed = []
            original_read = policy.module._read

            def observe_read(path, limit):
                result = original_read(path, limit)
                if path in expected_paths:
                    observed.append((result, limit))
                return result

            with (patch.object(child, "_check_requirements",
                               wraps=child._check_requirements) as requirements,
                  patch.object(policy.module, "_check_observations",
                               wraps=policy.module._check_observations) as checked,
                  patch.object(policy.module, "_read", side_effect=observe_read)):
                producer.description()
            self.assertEqual(requirements.call_count, 2)
            consumed = [[row for row in call.args[0] if row[0].path in expected_paths]
                        for call in checked.call_args_list]
            self.assertEqual([rows for rows in consumed if rows], [expected, expected])
            expected_reads = [(item, limit) for item, limit, _code, _message in expected]
            self.assertEqual(observed, expected_reads + expected_reads)

            # Preserve the complete composition check as well as the child's
            # original requirements and complete physical read observations.
            complete = (child.baseline.snapshots + child.snapshots
                        + producer.composition.snapshots)
            self.assertEqual([item.path for item, _limit in complete],
                             [paths[name] for name in
                              ("module-source", "generation-source", "core-package")])
            self.assertEqual(checked.call_count, 2)
            for invocation in checked.call_args_list:
                self.assertEqual(invocation.kwargs, {})
                self.assertEqual(len(invocation.args), 1)
                requirements = invocation.args[0]
                self.assertEqual(len(requirements), len(complete))
                for requirement, (original, limit) in zip(requirements, complete):
                    self.assertEqual(len(requirement), 4)
                    self.assertIs(requirement[0], original)
                    self.assertEqual(requirement[1], limit)

    def test_description_rechecks_every_composed_source_at_both_boundaries(self):
        for name in ("module-source", "generation-source", "core-package"):
            for boundary in ("entry", "exit"):
                for mutation in ("bytes", "same-bytes-replacement"):
                    with self.subTest(source=name, boundary=boundary, mutation=mutation):
                        with self.metadata_fixture() as (producer, _child, selected, paths, base):
                            def change_source():
                                source = paths[name]
                                if mutation == "bytes":
                                    source.write_bytes(b"changed captured source\n")
                                else:
                                    replacement = source.with_name("replacement")
                                    replacement.write_bytes(source.read_bytes())
                                    replacement.chmod(0o600)
                                    replacement.replace(source)

                            if boundary == "entry":
                                change_source()
                                with patch.object(policy.module.SelfhostProducer,
                                                  "description") as fields:
                                    with self.assertRaises(ValueError):
                                        producer.description()
                                    fields.assert_not_called()
                            else:
                                original = selected.owner_identities

                                def change_after_fields():
                                    value = original()
                                    change_source()
                                    return value

                                with patch.object(selected, "owner_identities",
                                                  side_effect=change_after_fields):
                                    with self.assertRaises(ValueError):
                                        producer.description()

    def test_preexisting_invalid_metadata_is_refused_before_field_assembly(self):
        with self.metadata_fixture() as (producer, _child, selected, _paths, _base):
            selected.value["source_map_sha256"] = "0" * 64
            with patch.object(policy.module.SelfhostProducer, "description") as fields:
                with self.assertRaisesRegex(ValueError, "metadata changed"):
                    producer.description()
                fields.assert_not_called()

    def test_final_field_assembly_cannot_hide_changed_sources_packages_or_owner_routing(self):
        for mutation in ("source-replacement", "package-bytes", "json-metadata", "core-metadata",
                         "module-metadata", "json-role", "core-image", "child-selection"):
            with self.subTest(mutation=mutation), self.metadata_fixture() as (
                    producer, child, selected, paths, _base):
                original = selected.owner_identities

                def mutate_after_fields():
                    value = original()
                    if mutation == "source-replacement":
                        replacement = paths["json-source"].with_name("replacement")
                        replacement.write_bytes(paths["json-source"].read_bytes())
                        replacement.chmod(0o600)
                        replacement.replace(paths["json-source"])
                    elif mutation == "package-bytes":
                        paths["json-package"].write_bytes(b"changed package\n")
                    elif mutation == "json-metadata":
                        selected.value["source_map_sha256"] = "0" * 64
                    elif mutation == "core-metadata":
                        producer.composition.value["source_map_sha256"] = "0" * 64
                    elif mutation == "module-metadata":
                        child.value["source_map_sha256"] = "0" * 64
                    elif mutation == "json-role":
                        producer.json_owner._roles["json_decode"] = SimpleNamespace(check=lambda: None)
                    elif mutation == "core-image":
                        producer.core_image = SimpleNamespace(_observation_identity=lambda: {})
                    else:
                        from copy import copy
                        producer.module_selection = copy(child)
                    return value

                with patch.object(selected, "owner_identities", side_effect=mutate_after_fields):
                    with self.assertRaises(ValueError):
                        producer.description()

    def test_equivalent_replacement_outer_children_are_not_the_original_composition(self):
        from copy import copy
        for field in ("core_selection", "module_selection"):
            with self.subTest(field=field), self.metadata_fixture() as (
                    producer, _child, selected, _paths, _base):
                original = getattr(selected, field)
                replacement = copy(original)
                self.assertEqual(replacement.identity(), original.identity())
                setattr(selected, field, replacement)
                with self.assertRaisesRegex(ValueError, "child selection changed"):
                    producer.description()


class RequestProgramReaderTests(unittest.TestCase):
    """Wire and physical-custody controls; these fixtures execute no native owner.

    The real intake validator, artifact store, owner-scope checks and captured
    source rechecks remain in this path. The mapped entries are inert fixtures;
    real three-owner/full-compiler qualification stays in the original caller.
    """

    def setUp(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import AgentStore, wire
        from hepta.hia_program import verify_program
        from hepta.hia_producer_scope_state import COMPILER_PRODUCER
        from tools.hia_agent_native_qualification import add_program

        temporary = tempfile.TemporaryDirectory(prefix="hia-request-intake-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.source = root / "original-source.py"
        self.source.write_bytes(b"original captured source\n")
        captured = policy.capture_original(self.source, policy.module.SOURCE_FILE_LIMIT)
        self.store = AgentStore(root / "state")
        self.addCleanup(self.store.close)
        document = add_program()
        document["schema"] = "hepta.hia.program.v8"
        self.program = verify_program(document)
        self.raw = wire(document)
        self.artifact = self.store.put(self.raw, "request-reader-wire-fixture")
        self.observation, _, _, _, self.owners = observation_fixture()
        self.owners["core_admission_identity"].update(source_sha256="c" * 64, image_sha256="d" * 64)
        canonical = self.program.canonical_bytes
        self.observation.update(original_artifact_reference=self.artifact,
            raw_input_sha256=policy.digest(self.raw), raw_input_bytes=len(self.raw),
            canonical_core_sha256=policy.digest(canonical), canonical_bytes=len(canonical))
        self.observation["core_admission_observation"].update(
            canonical_core_sha256=policy.digest(canonical), canonical_bytes=len(canonical))
        for index, stage in enumerate(self.observation["stages"]):
            source = self.raw if index < 3 else canonical
            stage.update(input_sha256=policy.digest(source), input_bytes=len(source))
            if index == 2:
                stage.update(output_sha256=policy.digest(canonical), output_bytes=len(canonical))

        selection = object.__new__(policy.ModuleV9GenerationJsonSelection)
        selection.value, selection.json_manifests = {"wire_fixture": True}, {}
        selection.compiler_sha256 = "9" * 64
        selection._preimage = policy.wire({"manifest": selection.value,
            "json": selection.json_manifests, "compiler_sha256": selection.compiler_sha256})
        selection.snapshots, selection.originals = [], [captured]
        selection.owner_identities = lambda: deepcopy(self.owners)
        producer = object.__new__(policy.ModuleV9GenerationJsonProducer)
        producer.json_composition = selection
        producer.check_selection = selection.check_json_files
        producer.binding = SimpleNamespace(check=selection.check_json_files)
        core_identity = self.owners["core_admission_identity"]
        image_identity = {key: core_identity[key]
                          for key in ("manifest_sha256", "source_sha256", "image_sha256")}
        producer.core_image = SimpleNamespace(_observation_identity=lambda: dict(image_identity))
        owner = object.__new__(intake.ModuleCoreJsonOwner)
        owner.producer, owner.owner = producer, (os.getpid(), threading.get_ident())
        owner._owners, owner._owner_bytes = self.owners, intake._wire(self.owners)
        owner._roles = {role: SimpleNamespace(check=captured.recheck)
                        for role in ("json_decode", "json_canonical")}
        owner._fixed_roles = tuple(owner._roles.items())
        owner._core_image = producer.core_image
        producer.json_owner = owner
        self.producer, self.owner = producer, owner
        self.service = object.__new__(HIAAgentService)
        self.service.module_selfhost = None
        self.service.producer, self.service.store = producer, self.store
        self.service.profiles = {}  # This wire fixture issues no word64 proof profile.
        self.service.hosted_scalar = self.service.typed_workspace = self.service.complete_pipeline_source = None
        for variable, value in ((COMPILER_PRODUCER, producer), (MODULE_CORE_JSON_OWNER, owner)):
            token = variable.set(value)
            self.addCleanup(variable.reset, token)
        self.identity = (producer, owner, wire(self.artifact), self.raw,
                         canonical, self.program.structured_bytes, wire(self.observation))

    def reader(self):
        return self.service._admitted_program_reader(self.artifact, self.program, self.raw,
                                                     self.observation, self.identity)

    def test_nested_core_views_are_detached_and_reader_expires(self):
        from hepta.hia_agent_store import AgentRejected
        with self.reader() as read:
            admitted = read(self.artifact)
            self.assertIs(admitted, self.program)
            canonical = admitted.canonical_bytes
            view = admitted.as_dict()
            view["functions"].clear()
            self.assertEqual(admitted.canonical_bytes, canonical)
            self.assertTrue(read(self.artifact).as_dict()["functions"])
        with self.assertRaisesRegex(AgentRejected, "original owner scope"):
            read(self.artifact)

    def test_same_digest_with_different_reference_uses_original_admission(self):
        from hepta.hia_agent_store import AgentRejected
        for field, value in (("id", "unissued"), ("uri", "hia:unissued")):
            with self.subTest(field=field), self.reader() as read:
                with self.assertRaises(AgentRejected) as caught:
                    read({**self.artifact, field: value})
                self.assertEqual(caught.exception.code, "E_HIA_ARTIFACT_IDENTITY")

    def test_artifact_corruption_is_rechecked_at_scope_exit(self):
        from hepta.hia_agent_store import AgentRejected
        with self.assertRaises(AgentRejected) as caught:
            with self.reader() as read:
                read(self.artifact)
                original = self.store.artifacts / self.artifact["sha256"]
                original.chmod(0o600)
                original.write_bytes(b"changed original wire")
                original.chmod(0o400)
        self.assertEqual(caught.exception.code, "E_HIA_ARTIFACT_CORRUPT")

    def test_both_program_byte_fields_are_bound_even_against_object_setattr(self):
        from hepta.hia_agent_store import AgentRejected
        for field, value in (("canonical_bytes", self.program.canonical_bytes + b" "),
                             ("structured_bytes", self.program.canonical_bytes)):
            original = getattr(self.program, field)
            try:
                with self.subTest(field=field), self.assertRaisesRegex(AgentRejected, "changed after admission"):
                    with self.reader() as read:
                        read(self.artifact)
                        object.__setattr__(self.program, field, value)
            finally:
                object.__setattr__(self.program, field, original)

    def test_between_scopes_intake_changes_cannot_be_resealed(self):
        from hepta.hia_agent_store import AgentRejected
        with self.reader() as read:
            read(self.artifact)
        self.observation["invocation"] += 1
        self.observation["core_admission_observation"]["invocation"] += 1
        with self.assertRaisesRegex(AgentRejected, "changed after admission"):
            with self.reader() as read:
                read(self.artifact)

    def test_identical_replacement_owner_and_mapping_are_refused(self):
        from copy import copy
        from hepta.hia_agent_store import AgentRejected
        with self.reader() as read:
            replacement = copy(self.owner)
            token = MODULE_CORE_JSON_OWNER.set(replacement)
            try:
                with self.assertRaisesRegex(AgentRejected, "original owner scope"):
                    read(self.artifact)
            finally:
                MODULE_CORE_JSON_OWNER.reset(token)
            original = self.producer.core_image
            self.producer.core_image = SimpleNamespace(_observation_identity=original._observation_identity)
            try:
                with self.assertRaisesRegex(ValueError, "routing changed"):
                    read(self.artifact)
            finally:
                self.producer.core_image = original

    def test_producer_replacement_and_copied_thread_context_cannot_reuse(self):
        from contextvars import copy_context
        from copy import copy
        from hepta.hia_agent_store import AgentRejected
        from hepta.hia_producer_scope_state import COMPILER_PRODUCER
        with self.reader() as read:
            replacement = copy(self.producer)
            token = COMPILER_PRODUCER.set(replacement)
            try:
                with self.assertRaisesRegex(AgentRejected, "original owner scope"):
                    read(self.artifact)
            finally:
                COMPILER_PRODUCER.reset(token)
            context = copy_context()
            with ThreadPoolExecutor(max_workers=1) as pool:
                with self.assertRaisesRegex(AgentRejected, "original owner scope"):
                    pool.submit(context.run, read, self.artifact).result()

    def test_source_replacement_with_identical_bytes_is_rejected(self):
        with self.assertRaises(ValueError):
            with self.reader() as read:
                read(self.artifact)
                replacement = self.source.with_name("replacement.py")
                replacement.write_bytes(self.source.read_bytes())
                replacement.replace(self.source)

    def test_source_bytes_and_selection_metadata_changes_are_rejected(self):
        with self.assertRaises(ValueError):
            with self.reader() as read:
                read(self.artifact)
                self.producer.json_composition.value["wire_fixture"] = False
        self.producer.json_composition.value["wire_fixture"] = True
        with self.assertRaises(ValueError):
            with self.reader() as read:
                read(self.artifact)
                self.source.write_bytes(b"different captured source\n")

    @contextmanager
    def emission_receipt_fixture(self, *, changed_core=False, changed_proof=False, changed_context=False):
        """Consume real stored proof records, stopping before machine production.

        The initial intake and mapped Core entry remain wire fixtures. The
        existing reader, captured-file checks, artifact store, complete retained
        proof validator and emission dispatch are the actual implementations.
        """
        from hepta.hia_agent_contract import catalog
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_proof_contract import proof_subject, proof_result, assumptions_document

        context_ref = {"id": "ctx-wire-fixture", "sha256": "8" * 64}
        profile = {"id": "validation-wire-fixture", "sha256": "7" * 64}
        context = {"target_profile": {"id": "target-wire-fixture", "sha256": "6" * 64}}
        self.service.identities = {"worker_sha256": "1" * 64, "backend_sha256": "2" * 64,
            "catalog_sha256": "3" * 64, "native_helpers_sha256": "4" * 64}
        self.service.scalar_call_execution = None
        self.producer.delivery_profile = self.producer.execution_profile = None
        self.service.tools = {tool["name"]: tool for tool in catalog()[0]["tools"]}
        record = {"context": context_ref, "installation": self.service.identities,
            "candidate": self.artifact, "candidate_core_sha256": self.program.sha256,
            "base_program": None, "base_core_sha256": None, "subject": {"kind": "core"},
            "validation_profile": profile}
        evidence = {"checker": "hepta.hia_program.verify_program", "core_sha256": self.program.sha256,
            "input_sha256": self.program.input_sha256, "canonical_bytes": str(len(self.program.canonical_bytes)),
            "raw_core_intake_observation": self.observation}
        checked = proof_result(claim="core_admission", status="proved", domain="Wire fixture Core admission",
            subject=proof_subject(record, context["target_profile"]), profile=profile,
            installation=self.service.identities, evidence=evidence)
        evidence["proof_binding"] = checked
        record["checks"] = [{**checked,
            "evidence_artifact": self.store.json(evidence, "verification-evidence"),
            "assumptions_artifact": self.store.json(assumptions_document(checked), "verification-assumptions")}]
        if changed_core:
            record["candidate_core_sha256"] = "0" * 64
        if changed_proof:
            record["checks"][0]["property"]["statement"] = "unproved replacement statement"
        if changed_context:
            record["context"] = {**context_ref, "id": "another-context"}
        receipts = [self.store.json(record, "verification-receipt") for _ in range(2)]
        arguments = {"backend_profile": {"id": "backend", "sha256": "5" * 64},
            "context": context_ref, "candidate": self.artifact, "output_kind": "object",
            "verification_receipts": receipts,
            "codegen": {"kind": "canonical", "lowering_profile": profile}}
        readers = []

        def consume(ref, context, candidate=None, *, program_reader=None):
            if program_reader is not None:
                readers.append(program_reader)
            return HIAAgentService._verification(self.service, ref, context, candidate,
                                                 program_reader=program_reader)

        # Native admission itself has a separate real-image gate. This fixture
        # never creates a native-completion observation or a build artifact.
        with (patch.object(self.service, "_profile", return_value=None),
              patch.object(self.service, "_context", return_value=context),
              patch.object(self.service, "_validation_profile", return_value=False),
              patch.object(self.service, "_budget", return_value=None),
              patch.object(self.service, "_remaining_ms", return_value=600000),
              patch.object(self.producer, "check_core_admission_evidence", return_value=None),
              patch.object(self.service, "_program", side_effect=[
                  (self.program, self.observation, self.raw)]) as admission,
              patch.object(self.service, "_verification", side_effect=consume)):
            yield arguments, admission, readers

    def test_emission_reuses_one_private_intake_for_retained_receipts_and_expires_reader(self):
        from hepta.hia_agent_store import AgentRejected

        class BeforeNativeCompilation(Exception):
            pass

        with self.emission_receipt_fixture() as (arguments, admission, readers):
            def before_compilation(*args, **kwargs):
                self.assertEqual(len(readers), 2)
                for read in readers:
                    with self.assertRaisesRegex(AgentRejected, "original owner scope"):
                        read(self.artifact)
                raise BeforeNativeCompilation()
            with patch.object(self.service, "_compile", side_effect=before_compilation):
                with self.assertRaises(BeforeNativeCompilation):
                    self.service._hia_emit(arguments)
            self.assertEqual(admission.call_count, 1)

    def test_emission_reader_does_not_bypass_retained_core_or_proof_binding(self):
        from hepta.hia_agent_store import AgentRejected
        for changes, code in (({"changed_core": True}, "E_HIA_RECEIPT_BINDING"),
                              ({"changed_proof": True}, "E_HIA_PROOF_SCOPE"),
                              ({"changed_context": True}, "E_HIA_RECEIPT_BINDING")):
            with self.subTest(changes=changes), self.emission_receipt_fixture(**changes) as (arguments, admission, _readers):
                with patch.object(self.service, "_compile", side_effect=AssertionError("rejected receipt compiled")):
                    with self.assertRaises(AgentRejected) as error:
                        self.service._hia_emit(arguments)
                self.assertEqual(error.exception.code, code)
                self.assertEqual(admission.call_count, 1)


if __name__ == "__main__":
    unittest.main()
