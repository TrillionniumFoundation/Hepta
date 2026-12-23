"""Private M3 JSON boundaries. Wire fixtures are not native observations.

Real construction/intake/Worker qualification uses the independent frozen
builders. These controls never create executable bytes or claim qualification.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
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


if __name__ == "__main__":
    unittest.main()
