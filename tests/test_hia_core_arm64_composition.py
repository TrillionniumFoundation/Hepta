"""Versioned Core/ARM owner selection and observation metadata controls.

These tests do not build or enter a native image. Synthetic observations are
used only to test provenance validation and refusal; actual HIA entry tests
live in test_hia_core_arm64_composition_native.
"""
from __future__ import annotations

from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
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


MODULE_SELFHOST_DESCRIPTIONS = {
    "hia_candidate": (
        " An exclusive operator-pinned module-selfhost-object profile accepts only declared"
        " module-workspace-json.v1. It runs the original native graph and complete"
        " interface/Core checks, retaining the original wrapper and full canonical Core."
        " Tool arguments cannot select either executable."),
    "hia_verify": (
        " Module selfhost supports only fresh graph/interface/Core admission, with"
        " subject.kind=core and no base. No machine-code, equivalence or execution"
        " proof is offered."),
    "hia_emit": (
        " Module selfhost repeats graph/interface/Core admission and compares all issued"
        " canonical bytes before the original pinned selfhost compiler emits an object."
        " No inline, direct-emitter or linker fallback occurs. Replay checks original"
        " bytes without codegen. Source maps are separate from the unimplemented machine"
        " map; execution, adoption and slots remain unavailable."),
}

def _module_selfhost_extension(original):
    """Rebuild only the reviewed layer from its complete historical preimage."""
    actual = deepcopy(original)
    name = actual["name"]
    suffix = MODULE_SELFHOST_DESCRIPTIONS.get(name)
    if suffix is None:
        return actual
    actual["description"] += suffix
    if name == "hia_candidate":
        return actual
    original_result = original["outputSchema"]["properties"]["result"]
    if "module_selfhost_profile" in original_result["properties"]:
        raise AssertionError("the historical result must not already carry module selfhost")
    result = actual["outputSchema"]["properties"]["result"]
    result["properties"]["module_selfhost_profile"] = {
        "const": "hepta.hia.agent.module-selfhost-object.v1"}
    properties = {
        "target_triple": {"const": "x86_64-unknown-linux-gnu"},
        "object_format": {"const": "elf"},
    }
    if name == "hia_emit":
        result["properties"]["codegen_backend"]["enum"].append("hia-selfhost-module")
        properties.update(codegen_backend={"const": "hia-selfhost-module"},
                          linker_used={"const": False})
    else:
        if name != "hia_verify":
            raise AssertionError("only the reviewed verification/emission result layer is allowed")
        properties.update(
            subject={"type": "object", "properties": {"kind": {"const": "core"}},
                     "required": ["kind"], "additionalProperties": False},
            checks={"maxItems": 1, "items": {"properties": {
                "claim": {"const": "core_admission"},
                "subject": {"properties": {"kind": {"const": "core"},
                            "base_program": {"const": None},
                            "base_core_sha256": {"const": None}}},
                "checker": {"properties": {"method": {"const": "core_admission"}}},
            }}})
    result["allOf"] = [{
        "if": {"required": ["module_selfhost_profile"]},
        "then": {
            "required": ["module_selfhost_profile", "target_triple", "object_format"],
            "properties": properties,
            "not": {"anyOf": [{"required": [field]} for field in (
                "hosted_scalar_object_profile", "hosted_scalar_object_owner_profile",
                "hosted_scalar_object_proof_profile", "selfhost_delivery_profile",
                "typed_scalar_workspace_profile", "complete_pipeline_source_profile")]},
        },
        "else": deepcopy(original_result),
    }]
    return actual

def _catalog_wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _catalog_before_module_selfhost(value):
    """Check the complete new layer before exposing the unchanged historical rules."""
    projected = deepcopy(value)
    for name, suffix in MODULE_SELFHOST_DESCRIPTIONS.items():
        tools = [tool for tool in projected["tools"] if tool["name"] == name]
        if len(tools) != 1:
            raise AssertionError("one complete reviewed module-selfhost tool is required")
        tool = tools[0]
        original = deepcopy(tool)
        description = tool["description"]
        if (type(description) is not str or description.count(suffix) != 1
                or not description.endswith(suffix)):
            raise AssertionError("the exact module-selfhost description suffix is required")
        original["description"] = description[:-len(suffix)]
        if name in ("hia_verify", "hia_emit"):
            result = tool["outputSchema"]["properties"]["result"]
            branches = result.get("allOf")
            if (type(branches) is not list or len(branches) != 1
                    or type(branches[0]) is not dict or type(branches[0].get("else")) is not dict):
                raise AssertionError("one complete module-selfhost result branch is required")
            original["outputSchema"]["properties"]["result"] = deepcopy(branches[0]["else"])
        if _catalog_wire(tool) != _catalog_wire(_module_selfhost_extension(original)):
            raise AssertionError("the complete module-selfhost result or typed declaration changed")
        tool.clear()
        tool.update(original)
    return projected



def _resource_migration_variant():
    """The one reviewed schema extension, independent of the live declaration."""
    return {
        "type": "object",
        "properties": {
            "kind": {"const": "migrate"},
            "adapter": {"const": "upgrade_core_v8_to_v9"},
            "source": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$"},
                    "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "uri": {"type": "string", "pattern": "^hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}$"},
                },
                "required": ["id", "sha256", "uri"],
                "additionalProperties": False,
            },
            "target_core_schema": {"const": "hepta.hia.program.v9"},
            "legacy_profile": {"type": "null"},
            "source_map": {"type": "boolean"},
        },
        "required": ["kind", "adapter", "source", "target_core_schema"],
        "additionalProperties": False,
    }


def restore_pre_resource_migration_candidate(case, actual):
    """Remove one exact resource adapter before applying older catalog inverses."""
    actual = deepcopy(actual)
    if actual["name"] != "hia_candidate":
        return actual
    branches = actual["inputSchema"]["properties"]["change"]["oneOf"]
    case.assertEqual(len(branches), 6)
    case.assertEqual(canonical(branches[-1]), canonical(_resource_migration_variant()))
    branches.pop()
    # Full hia_candidate from the independently retained 9738 catalog. This
    # includes its original description, input grammar and output contract.
    case.assertEqual(sha256(canonical(actual)).hexdigest(),
                     "5c55cbb611f03676660b30079f9b13bc45a7def4feec48171ad0f779ad5055f1")
    return actual


def restore_pre_word64_validation(case, actual):
    """Invert only the three declarations added by the word64 proof profile."""
    actual = deepcopy(actual)
    if actual["name"] != "hia_verify":
        return actual
    outer = actual["outputSchema"]["properties"]["result"]
    legacy = outer["allOf"][0]["else"]
    default = legacy["allOf"][0]["else"]
    method = "independent_borrowed_word64_supplied_elf_validation"
    for result in (outer, legacy, default):
        methods = result["properties"]["checks"]["items"]["properties"]["checker"]["properties"]["method"]["enum"]
        case.assertEqual(methods.count(method), 1)
        index = methods.index(method)
        case.assertEqual(methods[index - 1:index + 2], [
            "independent_scalar_call_supplied_elf_validation",
            method,
            "independent_scalar_call_core_equivalence",
        ])
        methods.pop(index)
    return actual


def restore_pre_migration_candidate(case, actual):
    # First remove the separately checked resource adapter. Then preserve
    # the original three-adapter inverse and its complete historical digest.
    actual = restore_pre_resource_migration_candidate(case, actual)
    if actual["name"] != "hia_candidate":
        return actual
    case.assertEqual(actual["description"], "Create an isolated candidate by importing source, explicitly migrating through a declared hosted adapter, or applying an exact-base structured Core patch from a retained artifact. Existing HIA patch schemas define permitted edits and interface policy. Recheck the whole resulting Core. Success means admission only; it does not prove equivalence, execute native code, or adopt the candidate. Reuse a request key only with identical arguments. Migration binds the exact original source artifact, adapter, legacy profile and target canonical Core version. It retains the original adapter relation separately from admission and proves no behavioral equivalence. Selected native or producer modes reject migration without fallback. An explicitly selected Typed workspace producer accepts core-workspace-json.v1 or explicit module-workspace-json.v1 imports. The declared-module form checks exact interfaces through the same native graph and retains its original wrapper and deterministic legacy projection separately. It retains the original workspace separately from canonical Core, binds the compile-only context entry and actual installed three-owner identity, and invokes no module-object or linker entry during admission. Other producers reject those formats; patches do not carry authority to replace this binding. A separate operator-pinned complete-pipeline source profile imports primitive-v8 core-json only and retains one closed workspace with the exact source, cold report, pipeline manifest and executable originals. No tool argument selects these paths or grants execution authority.")
    artifact = {
        "type": "object",
        "properties": {
            "id": {
                "type": "string",
                "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$"
            },
            "sha256": {
                "type": "string",
                "pattern": "^[0-9a-f]{64}$"
            },
            "uri": {
                "type": "string",
                "pattern": "^hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}$"
            }
        },
        "required": [
            "id",
            "sha256",
            "uri"
        ],
        "additionalProperties": False
    }
    expected = []
    for adapter, target, profiles in (
            ("upgrade_core_to_v6", "hepta.hia.program.v6",
             ["closed-ssa-integer-byte-resources-bulk-64-v2"]),
            ("upgrade_core_to_v7", "hepta.hia.program.v7",
             ["closed-ssa-integer-byte-resources-bulk-64-v2"]),
            ("import_legacy_composite_v2", "hepta.hia.program.v6", [])):
        legacy = ({"anyOf": [{"type": "string", "enum": profiles}, {"type": "null"}]}
                  if profiles else {"type": "null"})
        expected.append({
            "type": "object",
            "properties": {
                "kind": {"const": "migrate"},
                "adapter": {"const": adapter},
                "source": deepcopy(artifact),
                "target_core_schema": {"const": target},
                "legacy_profile": legacy,
                "source_map": {"type": "boolean"},
            },
            "required": ["kind", "adapter", "source", "target_core_schema"],
            "additionalProperties": False,
        })
    branches = actual["inputSchema"]["properties"]["change"]["oneOf"]
    case.assertEqual(len(branches), 5)
    case.assertEqual(canonical(branches[2:]), canonical(expected))
    actual["description"] = "Create an isolated candidate by importing source or applying an exact-base structured Core patch from a retained artifact. Existing HIA patch schemas define permitted edits and interface policy. Recheck the whole resulting Core. Success means admission only; it does not prove equivalence, execute native code, or adopt the candidate. Reuse a request key only with identical arguments. An explicitly selected Typed workspace producer accepts core-workspace-json.v1 or explicit module-workspace-json.v1 imports. The declared-module form checks exact interfaces through the same native graph and retains its original wrapper and deterministic legacy projection separately. It retains the original workspace separately from canonical Core, binds the compile-only context entry and actual installed three-owner identity, and invokes no module-object or linker entry during admission. Other producers reject those formats; patches do not carry authority to replace this binding. A separate operator-pinned complete-pipeline source profile imports primitive-v8 core-json only and retains one closed workspace with the exact source, cold report, pipeline manifest and executable originals. No tool argument selects these paths or grants execution authority."
    actual["inputSchema"]["properties"]["change"]["oneOf"] = branches[:2]
    case.assertEqual(sha256(canonical(actual)).hexdigest(),
                     "3c524b00dc70201aaa130d15a40d54dc527cdb3f8286e77ae92f6bf8504b4e0f")
    return actual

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

    def test_failed_entry_erases_previous_success_before_returning(self):
        binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
        binding._admission_sequence = 4
        binding._last_admission = canonical(observation())
        rejected = SimpleNamespace(admit=lambda raw: (_ for _ in ()).throw(
            ValueError("synthetic refusal; no native entry")))
        binding.selections = [("core_admission_identity", SimpleNamespace(admission=rejected))]
        with patch.object(binding, "check", return_value=None):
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

    def test_module_selfhost_inverse_preserves_complete_history_and_refuses_typed_drift(self):
        current_catalog, _ = catalog()
        raw = json.dumps(current_catalog).encode("utf-8")
        current_catalog = json.loads(raw)
        before_catalog = _catalog_wire(current_catalog)
        module_previous = _catalog_before_module_selfhost(current_catalog)
        module_previous_raw = (json.dumps(module_previous, indent=2) + "\n").encode("utf-8")
        self.assertEqual((len(module_previous_raw), sha256(module_previous_raw).hexdigest()),
                         (460430, "c48472aa177ddc81914cc59b10ed7a53d80d64a7aac122ad6ece1b97de0931fb"))
        rebuilt = deepcopy(module_previous)
        rebuilt["tools"] = [_module_selfhost_extension(tool) for tool in rebuilt["tools"]]
        self.assertEqual(_catalog_wire(rebuilt), before_catalog)
        self.assertEqual(_catalog_wire(current_catalog), before_catalog)
        for name, suffix in MODULE_SELFHOST_DESCRIPTIONS.items():
            mutations = ["description_missing", "description_duplicate", "description_type",
                         "prior_description"]
            if name != "hia_candidate":
                mutations += ["wrapper", "duplicate_wrapper", "profile", "selector", "required",
                              "required_order", "target", "format", "exclusion", "exclusion_order",
                              "extra_branch", "result_false_is_zero", "old_else", "consistent_old_else"]
                mutations += (["count_true_is_one", "subject_false_is_zero", "claim", "checker"]
                              if name == "hia_verify" else
                              ["backend", "linker_false_is_zero", "extra_backend"])
            for mutation in mutations:
                changed = json.loads(raw)
                tool = next(tool for tool in changed["tools"] if tool["name"] == name)
                if mutation == "description_missing":
                    tool["description"] = tool["description"][:-len(suffix)]
                elif mutation == "description_duplicate":
                    tool["description"] += suffix
                elif mutation == "description_type":
                    tool["description"] = True
                elif mutation == "prior_description":
                    tool["description"] = "unreviewed " + tool["description"]
                else:
                    result = tool["outputSchema"]["properties"]["result"]
                    branch = result["allOf"][0]
                    properties = branch["then"]["properties"]
                    if mutation == "wrapper":
                        result.pop("allOf")
                    elif mutation == "duplicate_wrapper":
                        result["allOf"].append(deepcopy(branch))
                    elif mutation == "profile":
                        result["properties"]["module_selfhost_profile"]["const"] += "-other"
                    elif mutation == "selector":
                        branch["if"]["required"] = ["complete_pipeline_source_profile"]
                    elif mutation == "required":
                        branch["then"]["required"].remove("target_triple")
                    elif mutation == "required_order":
                        branch["then"]["required"].reverse()
                    elif mutation == "target":
                        properties["target_triple"]["const"] = "aarch64-unknown-linux-gnu"
                    elif mutation == "format":
                        properties["object_format"]["const"] = "macho"
                    elif mutation == "exclusion":
                        branch["then"]["not"]["anyOf"].pop()
                    elif mutation == "exclusion_order":
                        branch["then"]["not"]["anyOf"].reverse()
                    elif mutation == "extra_branch":
                        branch["unreviewed"] = False
                    elif mutation == "result_false_is_zero":
                        result["additionalProperties"] = 0
                    elif mutation == "old_else":
                        branch["else"]["additionalProperties"] = 0
                    elif mutation == "consistent_old_else":
                        prior = next(item for item in _catalog_before_module_selfhost(changed)["tools"]
                                     if item["name"] == name)
                        prior["outputSchema"]["properties"]["result"]["additionalProperties"] = 0
                        tool.clear()
                        tool.update(_module_selfhost_extension(prior))
                    elif mutation == "count_true_is_one":
                        properties["checks"]["maxItems"] = True
                    elif mutation == "subject_false_is_zero":
                        properties["subject"]["additionalProperties"] = 0
                    elif mutation == "claim":
                        properties["checks"]["items"]["properties"]["claim"]["const"] = "behavior_equivalence"
                    elif mutation == "checker":
                        properties["checks"]["items"]["properties"]["checker"]["properties"][
                            "method"]["const"] = "independent_scalar_call_core_equivalence"
                    elif mutation == "backend":
                        properties["codegen_backend"]["const"] = "hia-direct"
                    elif mutation == "linker_false_is_zero":
                        properties["linker_used"]["const"] = 0
                    else:
                        result["properties"]["codegen_backend"]["enum"].append("unreviewed")
                before_changed = _catalog_wire(changed)
                with self.subTest(tool=name, module_selfhost_mutation=mutation):
                    with self.assertRaises(AssertionError):
                        prior = _catalog_before_module_selfhost(changed)
                        prior_raw = (json.dumps(prior, indent=2) + "\n").encode("utf-8")
                        self.assertEqual((len(prior_raw), sha256(prior_raw).hexdigest()),
                                         (460430, "c48472aa177ddc81914cc59b10ed7a53d80d64a7aac122ad6ece1b97de0931fb"))
                    self.assertEqual(_catalog_wire(changed), before_changed)

    def test_migration_inverse_preserves_the_complete_prior_catalog(self):
        document, _ = catalog()
        document = _catalog_before_module_selfhost(document)
        document = deepcopy(document)
        document["tools"] = [restore_pre_word64_validation(self, tool)
                             for tool in document["tools"]]
        restored = deepcopy(document)
        restored["tools"] = [restore_pre_migration_candidate(self, tool)
                             for tool in document["tools"]]
        raw = (json.dumps(restored, ensure_ascii=False, indent=2) + "\n").encode()
        self.assertEqual(len(raw), 452436)
        self.assertEqual(sha256(raw).hexdigest(),
                         "a05277154cb444dafa2b986f53df6110a0949fbce15d2e0cf38e4c191ca76394")
        for current, previous in zip(document["tools"], restored["tools"], strict=True):
            if current["name"] != "hia_candidate":
                self.assertEqual(canonical(current), canonical(previous))


    def test_word64_inverse_preserves_the_complete_pre_word64_catalog(self):
        document, _ = catalog()
        document = _catalog_before_module_selfhost(document)
        original = canonical(document)
        before_resource = deepcopy(document)
        before_resource["tools"] = [restore_pre_resource_migration_candidate(self, tool)
                                    for tool in document["tools"]]
        restored = deepcopy(before_resource)
        restored["tools"] = [restore_pre_word64_validation(self, tool)
                             for tool in before_resource["tools"]]
        # Exact catalog from the parent of the declared word64 extension:
        # 85274f6b439d49bb266f4c334a414f9146f9eaf9.
        raw = (json.dumps(restored, ensure_ascii=False, indent=2) + "\n").encode()
        self.assertEqual(len(raw), 458481)
        self.assertEqual(sha256(raw).hexdigest(),
                         "26e19764ac8878faf97c5f901fa6b0265db436266a09243a3d917ba1a403f493")
        self.assertEqual(canonical(document), original)
        for current, previous in zip(before_resource["tools"], restored["tools"], strict=True):
            if current["name"] != "hia_verify":
                self.assertEqual(canonical(current), canonical(previous))

    def test_resource_migration_inverse_refuses_inexact_extension_and_prior_contract_drift(self):
        document, _ = catalog()
        document = _catalog_before_module_selfhost(document)
        untouched = canonical(document)
        previous = deepcopy(document)
        previous["tools"] = [restore_pre_resource_migration_candidate(self, tool)
                             for tool in document["tools"]]
        raw = (json.dumps(previous, ensure_ascii=False, indent=2) + "\n").encode()
        self.assertEqual(len(raw), 458748)
        self.assertEqual(sha256(raw).hexdigest(),
                         "2e235de565e4384e36618590b9c022fd7ee3f8fff697fac04b772e458ba55a80")
        self.assertEqual(canonical(document), untouched)
        for current, restored in zip(document["tools"], previous["tools"], strict=True):
            if current["name"] != "hia_candidate":
                self.assertEqual(canonical(current), canonical(restored))
        original = next(tool for tool in document["tools"] if tool["name"] == "hia_candidate")
        for label in ("missing", "duplicate", "reordered", "wrong_adapter", "wrong_target",
                      "legacy_profile", "map_type", "required_map", "source_pattern",
                      "outer_false_as_zero", "source_false_as_zero", "extra_permission",
                      "description", "existing_input", "existing_result"):
            candidate = deepcopy(original)
            branches = candidate["inputSchema"]["properties"]["change"]["oneOf"]
            extension = branches[-1]
            if label == "missing":
                branches.pop()
            elif label == "duplicate":
                branches.append(deepcopy(extension))
            elif label == "reordered":
                branches[-2], branches[-1] = branches[-1], branches[-2]
            elif label == "wrong_adapter":
                extension["properties"]["adapter"] = {"const": "infer"}
            elif label == "wrong_target":
                extension["properties"]["target_core_schema"] = {"const": "hepta.hia.program.v8"}
            elif label == "legacy_profile":
                extension["properties"]["legacy_profile"] = {"type": "string"}
            elif label == "map_type":
                extension["properties"]["source_map"] = {"type": "integer"}
            elif label == "required_map":
                extension["required"].append("source_map")
            elif label == "source_pattern":
                extension["properties"]["source"]["properties"]["sha256"]["pattern"] = ".*"
            elif label == "outer_false_as_zero":
                extension["additionalProperties"] = 0
            elif label == "source_false_as_zero":
                extension["properties"]["source"]["additionalProperties"] = 0
            elif label == "extra_permission":
                extension["properties"]["execution_authority"] = {"const": True}
            elif label == "description":
                candidate["description"] += " A new unreviewed selection."
            elif label == "existing_input":
                branches[0]["properties"]["format"]["enum"].append("implicit-upgrade")
            else:
                candidate["outputSchema"]["properties"]["result"]["properties"]["unreviewed"] = {"type": "boolean"}
            with self.subTest(label=label), self.assertRaises(AssertionError):
                restore_pre_resource_migration_candidate(self, candidate)

    def test_word64_inverse_refuses_missing_duplicate_or_misplaced_declarations(self):
        document, _ = catalog()
        document = _catalog_before_module_selfhost(document)
        original = next(tool for tool in document["tools"] if tool["name"] == "hia_verify")
        method = "independent_borrowed_word64_supplied_elf_validation"
        for projection in range(3):
            for change in ("missing", "duplicate", "misplaced"):
                tool = deepcopy(original)
                result = tool["outputSchema"]["properties"]["result"]
                for _ in range(projection):
                    result = result["allOf"][0]["else"]
                methods = result["properties"]["checks"]["items"]["properties"]["checker"]["properties"]["method"]["enum"]
                index = methods.index(method)
                if change == "missing":
                    methods.pop(index)
                elif change == "duplicate":
                    methods.insert(index, method)
                else:
                    methods.insert(0, methods.pop(index))
                with self.subTest(projection=projection, change=change):
                    with self.assertRaises(AssertionError):
                        restore_pre_word64_validation(self, tool)

    def test_migration_inverse_refuses_new_and_preexisting_schema_drift(self):
        document, _ = catalog()
        document = _catalog_before_module_selfhost(document)
        original = next(tool for tool in document["tools"] if tool["name"] == "hia_candidate")
        for label in ("missing_map", "wrong_map", "required_map", "nested_map",
                      "wrong_target", "branch_order", "existing_input", "existing_result"):
            candidate = deepcopy(original)
            branches = candidate["inputSchema"]["properties"]["change"]["oneOf"]
            if label == "missing_map":
                branches[2]["properties"].pop("source_map")
            elif label == "wrong_map":
                branches[2]["properties"]["source_map"] = {"type": "integer"}
            elif label == "required_map":
                branches[2]["required"].append("source_map")
            elif label == "nested_map":
                branches[2]["properties"]["source"]["properties"]["source_map"] = {"type": "boolean"}
            elif label == "wrong_target":
                branches[3]["properties"]["target_core_schema"] = {"const": "hepta.hia.program.v6"}
            elif label == "branch_order":
                branches[2], branches[3] = branches[3], branches[2]
            elif label == "existing_input":
                branches[0]["properties"]["format"]["enum"].append("implicit-upgrade")
            else:
                candidate["outputSchema"]["properties"]["result"]["properties"]["unreviewed"] = {"type": "boolean"}
            with self.subTest(label=label), self.assertRaises(AssertionError):
                restore_pre_migration_candidate(self, candidate)

    def test_catalog_keeps_all_eleven_caller_inputs_and_versioned_owner_marker(self):
        document, _catalog_sha256 = catalog()
        document = _catalog_before_module_selfhost(document)
        inputs = {tool["name"]: tool["inputSchema"] for tool in document["tools"]}
        self.assertEqual(len(inputs), 12)
        self.assertIn("hia_slot_status", inputs)
        original_inputs = deepcopy({name: schema for name, schema in inputs.items()
                                    if name != "hia_slot_status"})
        self.assertEqual(len(original_inputs), 11)
        candidate = next(tool for tool in document["tools"] if tool["name"] == "hia_candidate")
        original_inputs["hia_candidate"] = restore_pre_migration_candidate(self, candidate)["inputSchema"]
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
        # Retain the reviewed scalar leaf shape alongside the current
        # twelve-tool catalog and stronger agent-plan admission.
        leaf_inputs = deepcopy(original_inputs)
        choices = leaf_inputs["hia_emit"]["properties"]["codegen"]["oneOf"]
        self.assertEqual([choice["properties"]["kind"]["const"] for choice in choices],
                         ["canonical", "agent_plan", "explicit_scalar_leaf"])
        leaf = choices.pop()
        self.assertEqual(set(leaf["properties"]), {"kind", "plan_profile", "plan"})
        self.assertEqual(leaf["required"], ["kind", "plan_profile", "plan"])
        self.assertIs(leaf["additionalProperties"], False)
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
