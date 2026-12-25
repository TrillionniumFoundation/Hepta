"""Pure metadata/dispatch controls for the explicit raw Core JSON composition.

Synthetic records below are not native execution evidence. Native entry,
ordinary worker, packaging and proof controls live in the separate native class.
"""
from __future__ import annotations

from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_worker as worker
from hepta import hia_agent_service as service
from hepta import hia_native_helpers as helpers
from hepta import hia_core_json_intake_native as intake
from hepta import hia_arm64_scalar_core_json_native as composed
from hepta import hia_hosted_scalar_producer as producer
from hepta import hia_json_decode_native as decoder
from hepta import hia_json_canonical_native as canonicalizer
from hepta import hia_core_admission_native as core
from hepta import hia_arm64_scalar_lowering_native as lower
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_packet_native as packet
from hepta.hia_agent_contract import catalog
from tests.test_hia_core_arm64_composition import (
    canonical, FIELDS, VALUES, restore_pre_migration_candidate,
)

JSON_FIELDS = ("hosted-scalar-object-json-decode-manifest",
               "hosted-scalar-object-json-decode-manifest-sha256",
               "hosted-scalar-object-json-canonical-manifest",
               "hosted-scalar-object-json-canonical-manifest-sha256")
PACKET_FIELDS = ("hosted-scalar-object-packet-manifest",
                 "hosted-scalar-object-packet-manifest-sha256")
V3_VALUES = (intake.PROFILE, *VALUES[1:], "/not-opened/decode.json", "d" * 64,
             "/not-opened/canonical.json", "e" * 64, "/not-opened/packet.json", "f" * 64)


def argv(values=V3_VALUES):
    result = ["--installation-manifest", "--hosted-scalar-object-profile", producer.MACOS_PROFILE]
    for name, value in zip((*FIELDS, *JSON_FIELDS, *PACKET_FIELDS), values):
        if value is not None:
            result += ["--" + name, value]
    return result


def synthetic_observation():
    raw, canonical_bytes = b' { "n": 1 } ', b'{"n":1}'
    owners = {name: {"fixture": name} for name in (
        "json_decode_identity", "json_canonical_identity", "core_admission_identity",
        "lowering_identity", "container_identity", "packet_identity")}
    owners["compiler_sha256"] = "a" * 64
    ref = {"id": "artifact-fixture", "sha256": sha256(raw).hexdigest(), "uri": "fixture:raw"}
    scope = "1" * 32
    admitted = {"schema": "hepta.hia.core-admission-observation.v1",
        "observation_scope": scope, "invocation": 7,
        "canonical_core_sha256": sha256(canonical_bytes).hexdigest(),
        "canonical_bytes": len(canonical_bytes), "native_entry_completed": True,
        "return_status": 0, "owner_binding": owners}
    roles = ("json_decode_identity", "json_decode_identity", "json_canonical_identity",
             "json_decode_identity", "core_admission_identity")
    events = []
    for index, (stage, role) in enumerate(zip(intake.STAGES, roles)):
        data = raw if index < 3 else canonical_bytes
        events.append({"stage": stage, "owner_role": role,
            "input_sha256": sha256(data).hexdigest(), "input_bytes": len(data),
            "max_nodes": 262144 if index < 4 else None,
            "max_depth": (128 if index == 0 else 64) if index < 4 else None,
            "api_completed": True,
            "output_sha256": sha256(canonical_bytes).hexdigest() if index == 2 else None,
            "output_bytes": len(canonical_bytes) if index == 2 else None})
    observed = {"schema": intake.OBSERVATION_SCHEMA, "owner_profile": intake.PROFILE,
        "observation_scope": scope, "invocation": 2, "caller_kind": "agent_program",
        "original_artifact_reference": ref, "raw_input_sha256": sha256(raw).hexdigest(),
        "raw_input_bytes": len(raw), "canonical_core_sha256": sha256(canonical_bytes).hexdigest(),
        "canonical_bytes": len(canonical_bytes), "stages": events,
        "completed_owner_calls_by_role": {
            "json_decode_identity": 3, "json_canonical_identity": 1,
            "core_admission_identity": 1, "packet_identity": 0, "lowering_identity": 0, "container_identity": 0},
        "core_admission_observation": admitted, "owner_binding": owners}
    return observed, raw, canonical_bytes, ref, owners


class CoreJsonArm64SourceTests(unittest.TestCase):
    def rejected_worker(self, arguments):
        with (redirect_stderr(io.StringIO()),
              patch.object(helpers, "native_helpers_scope",
                           side_effect=AssertionError("invalid fields opened a scope")) as opened,
              patch.object(worker, "_run",
                           side_effect=AssertionError("invalid fields entered worker")) as run):
            self.assertEqual(worker.main(arguments), 2)
        opened.assert_not_called()
        run.assert_not_called()

    def test_complete_thirteen_fields_and_old_version_exclusion(self):
        self.assertEqual(len(V3_VALUES), 13)
        for index in range(13):
            fields = list(V3_VALUES)
            fields[index] = None
            with self.subTest(missing=index):
                self.rejected_worker(argv(fields))
        for old in (producer.NATIVE_OWNER_PROFILE, producer.CORE_NATIVE_OWNER_PROFILE):
            self.rejected_worker(argv((old, *V3_VALUES[1:])))
        for option in ("--native-helpers-manifest", "--selfhost-compiler-manifest"):
            self.rejected_worker(argv() + [option, "/not-opened/other.json"])

    def test_all_six_compiler_pairing_precedes_any_mapping(self):
        modules = (lower, container, core, decoder, canonicalizer, packet)
        with tempfile.TemporaryDirectory(prefix="hia-six-owner-source-") as directory:
            fields = [intake.PROFILE]
            for index, module in enumerate(modules):
                value = {"schema": module.SCHEMA, "source_sha256": "1" * 64,
                         "image_path": "/not-opened/image", "image_sha256": "2" * 64,
                         "compiler_sha256": ("3" if index < 5 else "4") * 64}
                raw = canonical(value)
                path = Path(directory) / (str(index) + ".json")
                path.write_bytes(raw)
                path.chmod(0o600)
                fields.extend((str(path), sha256(raw).hexdigest()))
            with patch("hepta.hia_json_preflight_native._load_manifest",
                       side_effect=AssertionError("mismatched set mapped an image")) as loader:
                with self.assertRaisesRegex(ValueError, "same compiler SHA256"):
                    with helpers.native_helpers_scope(core_arm64_object_owner=tuple(fields)):
                        self.fail("six-owner mismatch entered")
                duplicate = fields[:]
                duplicate[-2:] = duplicate[-4:-2]
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    with helpers.native_helpers_scope(core_arm64_object_owner=tuple(duplicate)):
                        self.fail("duplicate fixed owner role entered")
                loader.assert_not_called()

    def test_unselected_two_caller_gate_is_unchanged(self):
        checked = object()
        with (patch.object(helpers, "core_json_arm64_composition_selected", return_value=False),
              patch.object(service, "decode_json", return_value={"original": True}) as decode,
              patch.object(service, "verify_program", return_value=checked) as verify):
            actual, observed = service._admit_raw_core_artifact(b"{}", {}, "agent_program")
        self.assertIs(actual, checked)
        self.assertIsNone(observed)
        decode.assert_called_once_with(b"{}")
        verify.assert_called_once_with({"original": True})
        with (patch.object(helpers, "core_json_arm64_composition_selected", return_value=False),
              patch.object(service, "decode_json", side_effect=ValueError("original refusal")),
              patch.object(service, "verify_program") as verify):
            with self.assertRaisesRegex(ValueError, "original refusal"):
                service._admit_raw_core_artifact(b"bad", {}, "agent_candidate_import")
            verify.assert_not_called()

    def test_retained_intake_validates_typed_chain_not_a_prior_success(self):
        values = synthetic_observation()
        observed, raw, canon, ref, owners = values
        self.assertEqual(composed.validate_retained_json_intake(*values), observed)
        changes = [
            ("invocation", True), ("invocation", 0), ("owner_profile", producer.CORE_NATIVE_OWNER_PROFILE),
            ("caller_kind", "public_dict"), ("raw_input_sha256", "0" * 64),
            ("raw_input_bytes", True), ("canonical_bytes", True),
            ("original_artifact_reference", {}), ("owner_binding", {}),
            ("stages", list(reversed(observed["stages"]))),
            ("completed_owner_calls_by_role", {}),
            ("completed_owner_calls_by_role", {
                **observed["completed_owner_calls_by_role"], "packet_identity": 1}),
        ]
        for field, value in changes:
            bad = deepcopy(observed)
            bad[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                composed.validate_retained_json_intake(bad, raw, canon, ref, owners)
        for index in range(5):
            for key, value in (("api_completed", 1), ("input_sha256", "0" * 64),
                               ("owner_role", "container_identity")):
                bad = deepcopy(observed)
                bad["stages"][index][key] = value
                with self.subTest(stage=index, field=key), self.assertRaises(ValueError):
                    composed.validate_retained_json_intake(bad, raw, canon, ref, owners)
        for field, value in (("native_entry_completed", False), ("return_status", True)):
            bad = deepcopy(observed)
            bad["core_admission_observation"][field] = value
            with self.assertRaises(ValueError):
                composed.validate_retained_json_intake(bad, raw, canon, ref, owners)
        with self.assertRaises(ValueError):
            composed.validate_retained_json_intake(observed, raw + b" ", canon, ref, owners)

    def test_failed_scope_clears_prior_success_without_fallback(self):
        binding = SimpleNamespace(
            profile=intake.PROFILE, _json_intake=None, _json_intake_sequence=0,
            _observation_scope="2" * 32, _last_admission=b"prior",
            check=lambda: None, checkpoint=lambda: object(), identity=lambda: {})
        with (patch.object(helpers, "core_json_arm64_composition_selected", return_value=True),
              patch.object(helpers, "_CORE_ARM64_BINDING", binding),
              patch.object(service, "decode_json", side_effect=ValueError("selected refusal")) as decode,
              patch.object(service, "verify_program") as verify):
            with self.assertRaisesRegex(ValueError, "selected refusal"):
                service._admit_raw_core_artifact(b"bad", {}, "agent_program")
            self.assertIsNone(binding._last_admission)
            self.assertIsNone(binding._json_intake)
            verify.assert_not_called()
            decode.assert_called_once()
            with self.assertRaisesRegex(ValueError, "no completed"):
                with helpers.raw_core_artifact_intake_scope(
                        b"{}", artifact_ref={}, caller="agent_program"):
                    pass
            self.assertIsNone(binding._json_intake)
            self.assertIsNone(binding._last_admission)

    def test_original_json_gate_types_precede_selected_dispatch(self):
        from hepta.hia_json_decode import decode_hia_json
        with patch.object(helpers, "current_core_json_intake",
                          side_effect=AssertionError("invalid gate reached selection")) as selected:
            for value, nodes, depth in ((b"{}", 1, 0), ("{}", True, 0), ("{}", 1, -1)):
                with self.assertRaises(ValueError):
                    decode_hia_json(value, max_nodes=nodes, max_depth=depth)
            selected.assert_not_called()

    def test_public_builder_refuses_active_raw_intake_before_verifying_or_writing(self):
        with (patch.object(composed, "require_no_raw_core_intake",
                           side_effect=ValueError("active raw scope")),
              patch.object(composed, "verify_program",
                           side_effect=AssertionError("builder verified inside intake")) as verify,
              patch.object(composed, "_destination",
                           side_effect=AssertionError("builder opened output")) as destination):
            options = dict(zip((
                "lowering_manifest", "lowering_manifest_sha256",
                "container_manifest", "container_manifest_sha256",
                "core_admission_manifest", "core_admission_manifest_sha256",
                "json_decode_manifest", "json_decode_manifest_sha256",
                "json_canonical_manifest", "json_canonical_manifest_sha256",
                "packet_manifest", "packet_manifest_sha256"), V3_VALUES[1:]))
            with self.assertRaisesRegex(ValueError, "active raw scope"):
                composed.build_arm64_scalar_object_with_native_core_json(
                    {}, "/not-created/object.o", target="arm64-apple-macos13", **options)
            verify.assert_not_called()
            destination.assert_not_called()

    def test_catalog_is_same_eleven_caller_inputs_and_explicit_version_only(self):
        document, _ = catalog()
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
        encoded = canonical(inputs).decode()
        for name in (*FIELDS, *JSON_FIELDS, *PACKET_FIELDS):
            self.assertNotIn(name.replace("-", "_"), encoded)
        for name in ("hia_emit", "hia_verify"):
            output = next(t["outputSchema"] for t in document["tools"] if t["name"] == name)
            output = canonical(output).decode()
            for profile in (producer.NATIVE_OWNER_PROFILE, producer.CORE_NATIVE_OWNER_PROFILE, intake.PROFILE):
                self.assertIn(profile, output)
            self.assertNotIn("json_decode_manifest", output)
            self.assertNotIn("packet_manifest", output)


if __name__ == "__main__":
    unittest.main()
