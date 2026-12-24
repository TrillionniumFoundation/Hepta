"""Versioned Core/ARM owner selection and observation metadata controls.

These tests do not build or enter a native image. Synthetic observations are
used only to test provenance validation and refusal; actual HIA entry tests
live in test_hia_core_arm64_composition_native.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_worker as worker
from hepta import hia_native_helpers as helpers
from hepta import hia_core_admission_native as core_owner
from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_core_native as composed
from hepta import hia_arm64_scalar_native_lowering as v1
from hepta import hia_arm64_scalar as hosted
from hepta import hia_android_arm64_scalar as android
from hepta.hia_agent_contract import catalog, installation_manifest
from hepta.hia_hosted_scalar_producer import (
    NATIVE_OWNER_PROFILE, CORE_NATIVE_OWNER_PROFILE, MACOS_PROFILE,
    HostedScalarObjectProducer,
)
from hepta.hia_program import verify_program
from tests.test_hia_arm64_scalar import scalar_document

PROFILE = CORE_NATIVE_OWNER_PROFILE
FIELDS = (
    "hosted-scalar-object-owner-profile",
    "hosted-scalar-object-lowering-manifest",
    "hosted-scalar-object-lowering-manifest-sha256",
    "hosted-scalar-object-container-manifest",
    "hosted-scalar-object-container-manifest-sha256",
    "hosted-scalar-object-core-admission-manifest",
    "hosted-scalar-object-core-admission-manifest-sha256",
)
VALUES = (PROFILE, "/not-opened/lower.json", "a" * 64,
          "/not-opened/container.json", "b" * 64,
          "/not-opened/core.json", "c" * 64)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def argv(values=VALUES):
    result = ["--installation-manifest", "--hosted-scalar-object-profile", MACOS_PROFILE]
    for name, value in zip(FIELDS, values):
        if value is not None:
            result += ["--" + name, value]
    return result


def observation(raw=b"{}", *, sequence=4, owners=None):
    """Synthetic historical data; it is never accepted as a native entry."""
    return {"schema": composed.OBSERVATION_SCHEMA,
            "observation_scope": "1" * 32, "invocation": sequence,
            "canonical_core_sha256": sha256(raw).hexdigest(),
            "canonical_bytes": len(raw), "native_entry_completed": True,
            "return_status": 0, "owner_binding": {} if owners is None else owners}


class CoreArm64CompositionSourceTests(unittest.TestCase):
    def reject_worker(self, arguments, message):
        stream = io.StringIO()
        with (redirect_stderr(stream),
              patch.object(helpers, "native_helpers_scope",
                           side_effect=AssertionError("invalid operator selection entered custody")) as scope,
              patch.object(worker, "_run",
                           side_effect=AssertionError("invalid operator selection entered worker")) as run):
            self.assertEqual(worker.main(arguments), 2)
        scope.assert_not_called()
        run.assert_not_called()
        self.assertIn(message, stream.getvalue())

    def test_unselected_lookup_preserves_default_core_and_identity(self):
        before = installation_manifest()
        checked = verify_program(scalar_document("u8"))
        with patch.object(helpers, "_check_scope_owner",
                          side_effect=AssertionError("inactive v2 imposed new owner policy")):
            self.assertFalse(helpers.core_arm64_composition_selected())
            self.assertIsNone(helpers.selected_core_arm64_admission(checked.canonical_bytes))
        with helpers.native_helpers_scope():
            self.assertEqual(helpers.native_helpers_identity(), {})
            self.assertFalse(helpers.core_arm64_composition_selected())
            self.assertEqual(installation_manifest(), before)
            self.assertEqual(verify_program(checked).canonical_bytes, checked.canonical_bytes)
            with self.assertRaisesRegex(ValueError, "not selected"):
                helpers.begin_core_arm64_admission()
        self.assertIsNone(helpers._CORE_ARM64_BINDING)
        self.assertIsNone(helpers._CORE_ARM64_BUILD)
        self.assertIsNone(helpers._SCOPE_OWNER)

    def test_v2_requires_all_seven_fields_and_v1_refuses_core_fields(self):
        for index in range(7):
            values = list(VALUES)
            values[index] = None
            with self.subTest(missing=FIELDS[index]):
                self.reject_worker(argv(values),
                    "Core admission manifest fields require" if index == 0 else
                    "requires both Core admission manifest fields" if index >= 5 else
                    "requires all five operator fields")
        for index in (5, 6):
            values = list(VALUES)
            values[0] = NATIVE_OWNER_PROFILE
            values[11 - index] = None
            with self.subTest(v1_extra=FIELDS[index]):
                self.reject_worker(argv(values), "require the explicit native Core ARM64 v2 profile")
        for values in (
                (PROFILE, *VALUES[1:5], "", VALUES[6]),
                (PROFILE, *VALUES[1:6], "")):
            self.reject_worker(argv(values), "requires both Core admission manifest fields")

    def test_operator_composition_remains_exclusive_with_old_modes(self):
        for flag, value in (
            ("native-helpers-manifest", "/not-opened/helpers.json"),
            ("expected-native-helpers-sha256", "d" * 64),
            ("selfhost-compiler-manifest", "/not-opened/compiler.json"),
            ("selfhost-compiler-sha256", "e" * 64),
            ("selfhost-delivery-profile", "not-selected"),
            ("selfhost-execution-profile", "not-selected"),
        ):
            with self.subTest(flag=flag):
                self.reject_worker(argv() + ["--" + flag, value],
                                   "exclusive with native helpers and selfhost selections")
        without_target = argv()
        del without_target[1:3]
        self.reject_worker(without_target, "requires an explicit ARM object producer")
        for kwargs in (
            {"core_admission_manifest": VALUES[5]},
            {"core_admission_manifest_sha256": VALUES[6]},
            {"owner_profile": NATIVE_OWNER_PROFILE,
             "core_admission_manifest": VALUES[5], "core_admission_manifest_sha256": VALUES[6]},
        ):
            with self.subTest(producer=kwargs):
                with self.assertRaisesRegex(ValueError, "explicit native Core ARM64 v2 profile"):
                    HostedScalarObjectProducer(MACOS_PROFILE, **kwargs)

    def test_malformed_scope_and_ambient_selectors_refuse_before_loading(self):
        invalid = [list(VALUES), VALUES[:-1], (*VALUES[:-1], True),
                   (NATIVE_OWNER_PROFILE, *VALUES[1:]), (*VALUES[:-1], "not-a-sha")]
        with patch.object(helpers, "_read",
                          side_effect=AssertionError("malformed scope read a manifest")):
            for selected in invalid:
                with self.subTest(selection=selected):
                    with self.assertRaisesRegex(ValueError, "seven-field"):
                        with helpers.native_helpers_scope(core_arm64_object_owner=selected):
                            self.fail("malformed composition was admitted")
        for value in ("", "/not-opened/ambient.json"):
            with patch.dict(os.environ, {core_owner.SELECTOR: value}):
                before = dict(helpers._manifest_environment())
                with self.assertRaises(ValueError):
                    with helpers.native_helpers_scope(core_arm64_object_owner=VALUES):
                        self.fail("ambient selector was accepted")
                self.assertEqual(helpers._manifest_environment(), before)
        with self.assertRaisesRegex(ValueError, "cannot mix"):
            with helpers.native_helpers_scope(
                    arm64_object_owner=(NATIVE_OWNER_PROFILE, *VALUES[1:5]),
                    core_arm64_object_owner=VALUES):
                self.fail("v1 and v2 scopes were mixed")

    def test_compiler_pairing_and_duplicate_paths_fail_before_mapping(self):
        with tempfile.TemporaryDirectory(prefix="hia-core-arm-source-") as temporary:
            folder = Path(temporary)
            paths, pins = [], []
            for index, module in enumerate((lowering, container, core_owner)):
                record = {"schema": module.SCHEMA, "source_sha256": "1" * 64,
                          "image_path": "/not-opened/image.bin", "image_sha256": "2" * 64,
                          "compiler_sha256": ("3" if index < 2 else "4") * 64}
                raw = canonical(record)
                path = folder / (str(index) + ".json")
                path.write_bytes(raw)
                path.chmod(0o600)
                paths.append(str(path))
                pins.append(sha256(raw).hexdigest())
            selected = (PROFILE, paths[0], pins[0], paths[1], pins[1], paths[2], pins[2])
            with (patch.object(core_owner, "CoreAdmissionSelection",
                               side_effect=AssertionError("Core image mapped before pairing")) as core,
                  patch.object(lowering, "Arm64ScalarLoweringSelection",
                               side_effect=AssertionError("lowerer mapped before pairing")) as lower,
                  patch.object(container, "Arm64ObjectContainerSelection",
                               side_effect=AssertionError("container mapped before pairing")) as obj):
                with self.assertRaisesRegex(ValueError, "same compiler SHA256"):
                    with helpers.native_helpers_scope(core_arm64_object_owner=selected):
                        self.fail("cross-compiler composition was admitted")
                core.assert_not_called()
                lower.assert_not_called()
                obj.assert_not_called()
                duplicate = (PROFILE, paths[0], pins[0], paths[1], pins[1], paths[0], pins[0])
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    with helpers.native_helpers_scope(core_arm64_object_owner=duplicate):
                        self.fail("duplicate role path was admitted")

    def test_profile_describes_ownership_without_mapping_or_entry(self):
        with (patch.object(core_owner, "CoreAdmissionSelection",
                           side_effect=AssertionError("profile mapped native Core")),
              patch.object(lowering, "Arm64ScalarLoweringSelection",
                           side_effect=AssertionError("profile mapped lowerer"))):
            for target in (hosted.TARGET, android.TARGET):
                profile = composed.arm64_scalar_core_native_profile(target)
                self.assertEqual(profile["profile"], PROFILE)
                self.assertEqual(profile["native_owner_count"], 3)
                self.assertEqual(profile["core_admission_owner"], "HIA")
                self.assertEqual(profile["core_json_decoding_owner"], "hosted-python")
                self.assertIs(profile["selection_implies_admission_execution"], False)
                self.assertIs(profile["core_admission_is_machine_refinement"], False)
                self.assertIs(profile["backend_refinement_proved"], False)
                self.assertIs(profile["target_execution_established"], False)

    def test_v1_public_guard_refuses_v2_before_core_or_publication(self):
        with (patch.object(helpers, "core_arm64_composition_selected", return_value=True),
              patch.object(v1, "verify_program", side_effect=AssertionError("v1 verified Core")) as verify,
              patch.object(v1, "Arm64ScalarLoweringSelection",
                           side_effect=AssertionError("v1 mapped lowerer")) as mapped,
              patch.object(Path, "mkdir", side_effect=AssertionError("v1 created output directory")) as mkdir):
            with self.assertRaisesRegex(ValueError, "does not accept the native Core ARM64 composition"):
                v1.build_arm64_scalar_object_with_native_lowering(
                    None, "/not-created/v1.o", target=hosted.TARGET,
                    lowering_manifest=VALUES[1], lowering_manifest_sha256=VALUES[2],
                    container_manifest=VALUES[3], container_manifest_sha256=VALUES[4])
            verify.assert_not_called()
            mapped.assert_not_called()
            mkdir.assert_not_called()

    def test_observation_rejects_stale_other_input_and_intervening_entry(self):
        binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
        binding._observation_scope = "1" * 32
        binding._admission_sequence = 4
        binding._last_admission = canonical(observation())
        with (patch.object(binding, "check", return_value=None),
              patch.object(binding, "identity", return_value={})):
            for checkpoint, raw in (
                (helpers._CoreAdmissionCheckpoint(binding, 4), b"{}"),
                (helpers._CoreAdmissionCheckpoint(object(), 3), b"{}"),
                (helpers._CoreAdmissionCheckpoint(binding, 2), b"{}"),
                (helpers._CoreAdmissionCheckpoint(binding, 3), b'{"other":1}'),
            ):
                with self.subTest(checkpoint=checkpoint.sequence, raw=raw):
                    with self.assertRaises(ValueError):
                        binding.observation(raw, checkpoint)
            binding._last_admission = None
            with self.assertRaisesRegex(ValueError, "successful current"):
                binding.observation(b"{}", helpers._CoreAdmissionCheckpoint(binding, 3))

    def test_foreign_thread_admission_cannot_mutate_arm_owner_state(self):
        binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
        binding.owner = (os.getpid(), threading.get_ident())
        binding._last_admission, binding._admission_sequence = b"original", 7
        with (patch.object(helpers, "_SCOPE_OWNER", binding.owner),
              patch.object(helpers, "_CORE_ARM64_BINDING", binding),
              ThreadPoolExecutor(max_workers=1) as pool):
            with self.assertRaisesRegex(ValueError, "original process and thread"):
                pool.submit(binding.admit_core, b"foreign").result()
        self.assertEqual((binding._last_admission, binding._admission_sequence), (b"original", 7))

    def test_expired_scope_admission_cannot_mutate_arm_owner_state(self):
        binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
        binding.owner = (os.getpid(), threading.get_ident())
        binding._last_admission, binding._admission_sequence = b"original", 7
        with (patch.object(helpers, "_SCOPE_OWNER", None),
              patch.object(helpers, "_CORE_ARM64_BINDING", None)):
            with self.assertRaisesRegex(ValueError, "original process and thread"):
                binding.admit_core(b"foreign")
        self.assertEqual((binding._last_admission, binding._admission_sequence), (b"original", 7))

    def test_other_active_arm_binding_cannot_mutate_original_owner_state(self):
        binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
        binding.owner = (os.getpid(), threading.get_ident())
        binding._last_admission, binding._admission_sequence = b"original", 7
        with (patch.object(helpers, "_SCOPE_OWNER", binding.owner),
              patch.object(helpers, "_CORE_ARM64_BINDING", object()),
              patch.object(binding, "check", return_value=None)):
            # Inert mapped-selection check: the stale entry must stop before even
            # reaching its input-type check, let alone a native admission call.
            with self.assertRaisesRegex(ValueError, "active owner binding"):
                binding.admit_core(None)
        self.assertEqual((binding._last_admission, binding._admission_sequence), (b"original", 7))

    def test_authorized_arm_selection_failure_invalidates_prior_success(self):
        binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
        binding.owner = (os.getpid(), threading.get_ident())
        binding._last_admission, binding._admission_sequence = b"original", 7
        with (patch.object(helpers, "_SCOPE_OWNER", binding.owner),
              patch.object(helpers, "_CORE_ARM64_BINDING", binding),
              patch.object(binding, "check", side_effect=ValueError("changed selected source"))):
            with self.assertRaisesRegex(ValueError, "changed selected source"):
                binding.admit_core(b"{}")
        self.assertEqual((binding._last_admission, binding._admission_sequence), (None, 8))

    def test_failed_entry_erases_previous_success_before_returning(self):
        binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
        binding.owner = (os.getpid(), threading.get_ident())
        binding._admission_sequence = 4
        binding._last_admission = canonical(observation())
        rejected = SimpleNamespace(admit=lambda raw: (_ for _ in ()).throw(
            ValueError("synthetic refusal; no native entry")))
        binding.selections = [("core_admission_identity", SimpleNamespace(admission=rejected))]
        with (patch.object(helpers, "_SCOPE_OWNER", binding.owner),
              patch.object(helpers, "_CORE_ARM64_BINDING", binding),
              patch.object(binding, "check", return_value=None)):
            with self.assertRaisesRegex(ValueError, "synthetic refusal"):
                binding.admit_core(b"{}")
        self.assertIsNone(binding._last_admission)
        self.assertEqual(binding._admission_sequence, 5)

    def test_retained_observation_binds_typed_input_and_all_three_owners(self):
        owners = {"core_admission_identity": {"image_sha256": "a" * 64},
                  "lowering_identity": {"image_sha256": "b" * 64},
                  "container_identity": {"image_sha256": "c" * 64},
                  "compiler_sha256": "d" * 64}
        original = observation(owners=owners)
        self.assertEqual(composed.validate_retained_core_admission(original, b"{}", owners), original)
        for field, value in (
            ("schema", "old"), ("observation_scope", "x" * 32), ("invocation", True),
            ("invocation", 0), ("invocation", 1 << 64), ("canonical_bytes", True),
            ("canonical_core_sha256", "e" * 64), ("native_entry_completed", False),
            ("return_status", False), ("return_status", 1), ("owner_binding", {}),
        ):
            altered = deepcopy(original)
            altered[field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    composed.validate_retained_core_admission(altered, b"{}", owners)
        with self.assertRaises(ValueError):
            composed.validate_retained_core_admission(original, b'{"different":1}', owners)
        for role in ("core_admission_identity", "lowering_identity", "container_identity"):
            changed = deepcopy(owners)
            changed[role]["image_sha256"] = "f" * 64
            with self.subTest(role=role):
                with self.assertRaises(ValueError):
                    composed.validate_retained_core_admission(original, b"{}", changed)
        extra = dict(original, current_scope=True)
        with self.assertRaises(ValueError):
            composed.validate_retained_core_admission(extra, b"{}", owners)

    def test_core_selection_refuses_bad_manifest_pin_without_general_loader(self):
        with tempfile.TemporaryDirectory(prefix="hia-core-selection-source-") as temporary:
            path = Path(temporary) / "core.json"
            raw = canonical({"schema": core_owner.SCHEMA, "source_sha256": "a" * 64,
                             "image_path": "/not-opened/image", "image_sha256": "b" * 64,
                             "compiler_sha256": "c" * 64})
            path.write_bytes(raw)
            path.chmod(0o600)
            with patch.object(core_owner, "installed_core_admission",
                              side_effect=AssertionError("mismatched pin reached loader")) as installed:
                with self.assertRaisesRegex(ValueError, "manifest identity mismatch"):
                    core_owner.CoreAdmissionSelection(str(path), "d" * 64)
                installed.assert_not_called()

    def test_catalog_keeps_all_eleven_caller_inputs_and_versioned_owner_marker(self):
        document, _catalog_sha256 = catalog()
        inputs = {tool["name"]: tool["inputSchema"] for tool in document["tools"]}
        self.assertEqual(len(inputs), 12)
        self.assertIn("hia_slot_status", inputs)
        original_inputs = deepcopy({name: schema for name, schema in inputs.items()
                                    if name != "hia_slot_status"})
        self.assertEqual(len(original_inputs), 11)
        # The keyed discovery extension adds only this optional input.
        # Check it completely before applying the original historical hash.
        describe = original_inputs["hia_describe"]
        self.assertNotIn("observation_key", describe.get("required", ()))
        self.assertEqual(describe["properties"].pop("observation_key"), {
            "type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$",
            "description": "One explicit read-only observation. ASCII identifier, "
                           "1-192 characters; no whitespace. Reuse only for an identical retry.",
        })
        # Project only the explicitly checked assembly-v2 and module-workspace
        # spellings before checking the complete historical schemas;
        # owner paths, authority and every other caller input stay unchanged.
        formats = original_inputs["hia_candidate"]["properties"]["change"]["oneOf"][0]["properties"]["format"]["enum"]
        self.assertEqual(formats, ["hia-asm.v1", "hia-asm.v2", "core-json", "core-workspace-json.v1", "module-workspace-json.v1"])
        formats.remove("hia-asm.v2")
        formats.remove("module-workspace-json.v1")
        self.assertEqual(sha256(canonical(original_inputs)).hexdigest(),
                         "b0ac42f38b9ec81cb55e95fc1f7ae3c4c61482494ee9ac815b3a710b1f9e815b")
        caller_bytes = canonical(inputs).decode()
        for field in FIELDS:
            self.assertNotIn(field.replace("-", "_"), caller_bytes)
        for name in ("hia_emit", "hia_verify"):
            output = next(tool["outputSchema"] for tool in document["tools"] if tool["name"] == name)
            encoded = canonical(output).decode()
            self.assertIn(PROFILE, encoded)
            self.assertIn(NATIVE_OWNER_PROFILE, encoded)
            self.assertNotIn("core_admission_manifest", encoded)


if __name__ == "__main__":
    unittest.main()
