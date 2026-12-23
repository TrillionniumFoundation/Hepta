"""Pure metadata/dispatch controls for the explicit raw Core JSON composition.

Synthetic records below are not native execution evidence. Native entry,
ordinary worker, packaging and proof controls live in the separate native class.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stderr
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
from tests.test_hia_core_arm64_composition import canonical, FIELDS, VALUES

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


@contextmanager
def synthetic_identity_preparation():
    """Inert object metadata only: no constructor, mapping, entry or qualification.

    The original check methods use a finite in-memory snapshot reader below.
    This fixture cannot establish freshness of real native owner files.
    """
    roles = (
        ("core_admission_identity", core, core.CoreAdmissionSelection,
         core.NativeCoreAdmission, "admission", "_core_admission_selection", 5),
        ("lowering_identity", lower, lower.Arm64ScalarLoweringSelection,
         lower.NativeArm64ScalarLowering, "lowering", "_lowering_selection", 1),
        ("container_identity", container, container.Arm64ObjectContainerSelection,
         container.NativeArm64ObjectContainer, "container", "_container_selection", 3),
        ("json_decode_identity", decoder, intake.CoreJsonDecoderSelection,
         decoder.NativeJsonDecoder, "decoder", "_json_decode_selection", 7),
        ("json_canonical_identity", canonicalizer, intake.CoreJsonCanonicalSelection,
         canonicalizer.NativeJsonCanonicalizer, "canonicalizer", "_json_canonical_selection", 9),
        ("packet_identity", packet, packet.Arm64ScalarPacketSelection,
         packet.NativeArm64ScalarPacket, "packet", "_packet_selection", 11),
    )
    binding = object.__new__(helpers._CoreArm64ObjectOwnerBinding)
    binding.owner = (helpers.os.getpid(), helpers.threading.get_ident())
    binding.profile = V3_VALUES[0]
    binding.selection = V3_VALUES
    binding.compiler_sha256 = "9" * 64
    binding.selections = []
    binding.images = {}
    binding._manifest_snapshots = []
    binding._observation_scope = "8" * 32
    binding._admission_sequence = 0
    binding._last_admission = None
    binding._json_intake_sequence = 0
    binding._json_intake = None
    selected = object.__new__(producer.HostedScalarObjectProducer)
    fields = ("owner_profile", "lowering_manifest", "lowering_manifest_sha256",
              "container_manifest", "container_manifest_sha256",
              "core_admission_manifest", "core_admission_manifest_sha256",
              "json_decode_manifest", "json_decode_manifest_sha256",
              "json_canonical_manifest", "json_canonical_manifest_sha256",
              "packet_manifest", "packet_manifest_sha256")
    for name, value in zip(fields, V3_VALUES):
        object.__setattr__(selected, name, value)
    object.__setattr__(selected, "profile", producer.MACOS_PROFILE)
    object.__setattr__(selected, "proof_profile", None)
    originals = {}
    reads = []
    producer_selections = []
    for index, (role, module, selection_type, image_type, attribute, producer_attribute, field_index) in enumerate(roles):
        manifest_path = Path(V3_VALUES[field_index])
        source_path = Path("/not-opened/" + role + ".hepta")
        image_path = Path("/not-opened/" + role + ".image")
        snapshots = []
        source_maximum = helpers.MAX_SOURCE_BYTES if index in (0, 3, 4) else 1 << 20
        for kind, (path, maximum) in enumerate(((manifest_path, helpers.MAX_MANIFEST_BYTES),
                (source_path, source_maximum), (image_path, helpers.MAX_IMAGE_BYTES))):
            raw = (role + ":synthetic:" + str(kind)).encode()
            snapshot = helpers._Snapshot(path, raw, (1, index * 3 + kind + 1, len(raw), 1, 1, 0o100600, 0, 1))
            originals[(path, maximum)] = snapshot
            snapshots.append((snapshot, maximum))
        identity = tuple(sorted({"schema": module.SCHEMA, "host": helpers.TARGET,
            "manifest_path": str(manifest_path), "manifest_sha256": V3_VALUES[field_index + 1],
            "source_sha256": sha256(snapshots[1][0].raw).hexdigest(),
            "image_path": str(image_path), "image_sha256": sha256(snapshots[2][0].raw).hexdigest(),
            "compiler_sha256": binding.compiler_sha256}.items()))
        image = object.__new__(image_type)
        image.image_sha256 = dict(identity)["image_sha256"]
        image.admitted_source_sha256 = dict(identity)["source_sha256"]
        pair = []
        for _ in range(2):
            owner = object.__new__(selection_type)
            owner.identity = identity
            owner._snapshots = tuple(snapshots)
            setattr(owner, attribute, image)
            pair.append(owner)
        binding.selections.append((role, pair[0]))
        binding.images[(str(manifest_path), str(source_path), module.SCHEMA, image_type)] = image
        binding._manifest_snapshots.append(snapshots[0][0])
        producer_selections.append(pair[1])
        object.__setattr__(selected, producer_attribute, pair[1])

    def read(path, maximum):
        reads.append((path, maximum))
        return originals[(path, maximum)]

    lock = helpers.threading.Lock()
    lock.acquire()
    with ExitStack() as stack:
        stack.enter_context(patch.dict("os.environ", {}, clear=True))
        for name in ("_ACTIVE", "_SCHEDULER_BUILD", "_ARM64_OBJECT_BINDING",
                     "_ARM64_OBJECT_BUILD", "_CORE_ARM64_BUILD",
                     "_TYPED_WORKSPACE_BINDING", "_TYPED_WORKSPACE_BUILD"):
            stack.enter_context(patch.object(helpers, name, None))
        stack.enter_context(patch.object(helpers, "_SCOPE_LOCK", lock))
        stack.enter_context(patch.object(helpers, "_SCOPE_OWNER", binding.owner))
        stack.enter_context(patch.object(helpers, "_CORE_ARM64_BINDING", binding))
        for module in (helpers, lower, container, packet):
            stack.enter_context(patch.object(module, "_read", side_effect=read))
        stack.enter_context(patch("hepta.hia_compiler_producer.selected_compiler_producer", return_value=None))
        token = producer._ACTIVE.set(selected)
        try:
            yield SimpleNamespace(producer=selected, binding=binding, selection=V3_VALUES,
                producer_selections=tuple(producer_selections), originals=originals,
                reads=reads, roles=roles, lock=lock)
        finally:
            producer._ACTIVE.reset(token)
            lock.release()


@contextmanager
def synthetic_installation_inputs():
    """A tiny hosted hash fixture; no package build or native worker execution."""
    from hepta import hia_agent_contract as contract
    with tempfile.TemporaryDirectory(prefix="hia-v3-identity-inputs-") as directory, ExitStack() as stack:
        root = Path(directory)
        (root / "hepta").mkdir()
        (root / "hepta" / "fixture.py").write_bytes(b"# inert identity fixture\n")
        (root / "docs").mkdir()
        (root / "docs" / "HIA_AGENT_NATIVE_TOOL_CATALOG.json").write_bytes(b"{}")
        stack.enter_context(patch.object(contract, "ROOT", root))
        stack.enter_context(patch.object(contract, "DISCOVERY_FILES", ("HIA_AGENT_NATIVE_TOOL_CATALOG.json",)))
        stack.enter_context(patch.object(contract, "_agent_resource_path", side_effect=lambda name: root / name))
        for name in ("NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES",
                     "SCALAR_LEAF_BUILD_FILES", "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES",
                     "EMITTER_BUILD_FILES", "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
                     "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES", "OBJECT_VALIDATION_FILES"):
            stack.enter_context(patch.object(contract, name, ()))
        stack.enter_context(patch.object(contract, "wire", side_effect=canonical))
        stack.enter_context(patch("hepta.hia_typed_workspace_producer.selected_typed_workspace_producer", return_value=None))
        stack.enter_context(patch("hepta.hia_complete_pipeline_producer.selected_complete_pipeline_producer", return_value=None))
        stack.enter_context(patch("hepta.hia_scalar_call_execution_scope.selected_scalar_call_execution", return_value=None))
        stack.enter_context(patch("hepta.hia_program_native._implementation_hash",
                                  side_effect=AssertionError("selected identity used direct backend")))
        yield contract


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
        # The only input extension is explicit v2 assembly syntax. Remove that
        # reviewed spelling before checking the complete historical schemas;
        # owner paths, authority and every other caller input stay unchanged.
        formats = original_inputs["hia_candidate"]["properties"]["change"]["oneOf"][0]["properties"]["format"]["enum"]
        self.assertEqual(formats, ["hia-asm.v1", "hia-asm.v2", "core-json", "core-workspace-json.v1"])
        formats.remove("hia-asm.v2")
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

    def test_identity_preparation_is_fresh_routing_without_original_reads(self):
        with synthetic_identity_preparation() as fixture:
            before = fixture.producer.__dict__.copy(), fixture.binding.__dict__.copy()
            self.assertIsNone(fixture.producer._check_identity_preparation())
            self.assertIsNone(fixture.producer._check_identity_preparation())
            self.assertEqual(fixture.reads, [])
            self.assertEqual(before, (fixture.producer.__dict__, fixture.binding.__dict__))
            with patch.dict("os.environ", {"HEPTA_HIA_UNKNOWN_MANIFEST": ""}):
                with self.assertRaisesRegex(ValueError, "cannot mix"):
                    fixture.producer._check_identity_preparation()
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_requires_exact_thirteen_field_types(self):
        class Text(str):
            pass
        with synthetic_identity_preparation() as fixture:
            for index in range(13):
                for replacement in (None, True, 1, "", Text(fixture.selection[index])):
                    fields = list(fixture.selection)
                    fields[index] = replacement
                    with self.subTest(index=index, replacement=type(replacement).__name__), self.assertRaises(ValueError):
                        helpers._check_core_json_identity_preparation(tuple(fields), fixture.producer_selections)
            for fields in (list(fixture.selection), fixture.selection[:-1],
                           (producer.CORE_NATIVE_OWNER_PROFILE, *fixture.selection[1:])):
                with self.assertRaises(ValueError):
                    helpers._check_core_json_identity_preparation(fields, fixture.producer_selections)
            for index in (2, 4, 6, 8, 10, 12):
                fields = list(fixture.selection)
                fields[index] = "G" * 64
                with self.assertRaises(ValueError):
                    helpers._check_core_json_identity_preparation(tuple(fields), fixture.producer_selections)
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_refuses_missing_replaced_or_wrong_profile_producer(self):
        with synthetic_identity_preparation() as fixture:
            for active in (None, object()):
                token = producer._ACTIVE.set(active)
                try:
                    with self.assertRaisesRegex(ValueError, "selected producer"):
                        fixture.producer._check_identity_preparation()
                finally:
                    producer._ACTIVE.reset(token)
            for field, value in (("profile", None), ("profile", True),
                                 ("owner_profile", True), ("owner_profile", producer.CORE_NATIVE_OWNER_PROFILE),
                                 ("proof_profile", True), ("proof_profile", "unknown")):
                original = getattr(fixture.producer, field)
                object.__setattr__(fixture.producer, field, value)
                try:
                    with self.assertRaises(ValueError):
                        fixture.producer._check_identity_preparation()
                finally:
                    object.__setattr__(fixture.producer, field, original)
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_preserves_admitted_lexical_manifest_paths(self):
        names = {1: "lowering_manifest", 3: "container_manifest", 5: "core_admission_manifest",
                 7: "json_decode_manifest", 9: "json_canonical_manifest", 11: "packet_manifest"}
        with synthetic_identity_preparation() as fixture:
            for index, name in names.items():
                for value, accepted in (("/not-opened//./" + Path(fixture.selection[index]).name, True),
                                        ("/not-opened/../changed", False),
                                        ("/not-opened/\nchanged", False)):
                    fields = list(fixture.selection)
                    fields[index] = value
                    fixture.binding.selection = tuple(fields)
                    object.__setattr__(fixture.producer, name, value)
                    try:
                        if accepted:
                            self.assertIsNone(fixture.producer._check_identity_preparation())
                        else:
                            with self.assertRaises(ValueError):
                                fixture.producer._check_identity_preparation()
                    finally:
                        fixture.binding.selection = fixture.selection
                        object.__setattr__(fixture.producer, name, fixture.selection[index])
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_refuses_wrong_process_thread_or_unlocked_scope(self):
        with synthetic_identity_preparation() as fixture:
            pid, thread = fixture.binding.owner
            for owner in ((pid + 1, thread), (pid, thread + 1), (True, thread), [pid, thread]):
                with patch.object(fixture.binding, "owner", owner), self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
                with patch.object(helpers, "_SCOPE_OWNER", owner), self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
            fixture.lock.release()
            try:
                with self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
            finally:
                fixture.lock.acquire()
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_refuses_all_competing_scopes_and_empty_ambient_selectors(self):
        from hepta.hia_agent_store import AgentRejected
        with synthetic_identity_preparation() as fixture:
            for name in ("_ACTIVE", "_SCHEDULER_BUILD", "_ARM64_OBJECT_BINDING",
                         "_ARM64_OBJECT_BUILD", "_CORE_ARM64_BUILD",
                         "_TYPED_WORKSPACE_BINDING", "_TYPED_WORKSPACE_BUILD"):
                with self.subTest(name=name), patch.object(helpers, name, object()), self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
            for name in ("HEPTA_HIA_CORE_ADMISSION_MANIFEST", "HEPTA_HIA_UNKNOWN_MANIFEST"):
                for value in ("", "/not-opened/other.json"):
                    with self.subTest(name=name, value=value), patch.dict("os.environ", {name: value}), self.assertRaises(ValueError):
                        fixture.producer._check_identity_preparation()
            with patch("hepta.hia_compiler_producer.selected_compiler_producer", return_value=object()):
                with self.assertRaises(AgentRejected):
                    fixture.producer._check_identity_preparation()
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_requires_concrete_current_binding_and_selection(self):
        class Derived(helpers._CoreArm64ObjectOwnerBinding):
            pass
        with synthetic_identity_preparation() as fixture:
            derived = object.__new__(Derived)
            derived.__dict__.update(fixture.binding.__dict__)
            for binding in (None, SimpleNamespace(**fixture.binding.__dict__), derived):
                with patch.object(helpers, "_CORE_ARM64_BINDING", binding), self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
            for name, value in (("selection", list(fixture.selection)),
                                ("selection", (fixture.selection[0], "/different", *fixture.selection[2:])),
                                ("profile", producer.CORE_NATIVE_OWNER_PROFILE)):
                with patch.object(fixture.binding, name, value), self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_requires_complete_six_owner_construction(self):
        with synthetic_identity_preparation() as fixture:
            for name, value in (("selections", []), ("selections", tuple(fixture.binding.selections)),
                                ("images", {}), ("_manifest_snapshots", []),
                                ("compiler_sha256", "wrong"), ("_observation_scope", None),
                                ("_admission_sequence", True), ("_json_intake_sequence", -1)):
                with self.subTest(name=name), patch.object(fixture.binding, name, value), self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
            for name in ("_last_admission", "_json_intake"):
                value = fixture.binding.__dict__.pop(name)
                try:
                    with self.assertRaises(ValueError):
                        fixture.producer._check_identity_preparation()
                finally:
                    setattr(fixture.binding, name, value)
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_refuses_wrong_selection_role_type_and_snapshot(self):
        with synthetic_identity_preparation() as fixture:
            for index in range(6):
                original = fixture.binding.selections[index]
                for value in (("wrong_role", original[1]), (original[0], SimpleNamespace()), list(original)):
                    fixture.binding.selections[index] = value
                    try:
                        with self.subTest(index=index), self.assertRaises(ValueError):
                            fixture.producer._check_identity_preparation()
                    finally:
                        fixture.binding.selections[index] = original
                original_snapshot = fixture.binding._manifest_snapshots[index]
                fixture.binding._manifest_snapshots[index] = object()
                try:
                    with self.assertRaises(ValueError):
                        fixture.producer._check_identity_preparation()
                finally:
                    fixture.binding._manifest_snapshots[index] = original_snapshot
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_refuses_mixed_identity_and_nonliteral_fields(self):
        with synthetic_identity_preparation() as fixture:
            for owner in fixture.producer_selections:
                original = owner.identity
                for key, value in (("compiler_sha256", "0" * 64), ("manifest_sha256", "0" * 64),
                                   ("schema", "unknown"), ("host", "other"), ("image_sha256", True)):
                    owner.identity = tuple(sorted({**dict(original), key: value}.items()))
                    try:
                        with self.subTest(key=key), self.assertRaises(ValueError):
                            fixture.producer._check_identity_preparation()
                    finally:
                        owner.identity = original
                for identity in (list(original), original[:-1], original[:-1] + (original[0],)):
                    owner.identity = identity
                    try:
                        with self.assertRaises(ValueError):
                            fixture.producer._check_identity_preparation()
                    finally:
                        owner.identity = original
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_refuses_replaced_registered_images(self):
        with synthetic_identity_preparation() as fixture:
            for index, (_role, _module, _select_type, image_type, attribute, _producer_attribute, _field) in enumerate(fixture.roles):
                owner = fixture.producer_selections[index]
                original = getattr(owner, attribute)
                replacement = object.__new__(image_type)
                replacement.image_sha256 = original.image_sha256
                replacement.admitted_source_sha256 = original.admitted_source_sha256
                setattr(owner, attribute, replacement)
                try:
                    with self.assertRaises(ValueError):
                        fixture.producer._check_identity_preparation()
                finally:
                    setattr(owner, attribute, original)
            key = next(iter(fixture.binding.images))
            image = fixture.binding.images.pop(key)
            fixture.binding.images[(key[0], key[1], "wrong-schema", key[3])] = image
            try:
                with self.assertRaises(ValueError):
                    fixture.producer._check_identity_preparation()
            finally:
                del fixture.binding.images[(key[0], key[1], "wrong-schema", key[3])]
                fixture.binding.images[key] = image
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_rechecks_binding_after_metadata_inspection(self):
        with synthetic_identity_preparation() as fixture:
            def replace_binding():
                helpers._CORE_ARM64_BINDING = object()
                return {}
            with patch.object(helpers, "_manifest_environment", side_effect=replace_binding):
                with self.assertRaisesRegex(ValueError, "current process, thread or binding"):
                    fixture.producer._check_identity_preparation()
            self.assertEqual(fixture.reads, [])

    def test_identity_preparation_preserves_full_description_and_terminal_reads_on_every_call(self):
        with synthetic_identity_preparation() as fixture, synthetic_installation_inputs() as contract:
            actual = contract.installation_manifest()
            self.assertEqual(len(fixture.reads), 228)
            fixture.reads.clear()
            self.assertEqual(contract.installation_manifest(), actual)
            self.assertEqual(len(fixture.reads), 228)
            fixture.reads.clear()
            # A control with the old initial full check must compute the same
            # identity over these identical inert inputs. This is not timing.
            with patch.object(producer.HostedScalarObjectProducer, "_check_identity_preparation",
                              side_effect=fixture.producer.check_selection):
                self.assertEqual(contract.installation_manifest(), actual)
            self.assertEqual(len(fixture.reads), 366)

    def test_identity_preparation_cannot_hide_late_changes_to_any_owner_original(self):
        with synthetic_identity_preparation() as fixture, synthetic_installation_inputs() as contract:
            for key, original in tuple(fixture.originals.items()):
                fixture.reads.clear()
                def encode(entries):
                    self.assertEqual(fixture.reads, [])
                    fixture.originals[key] = helpers._Snapshot(original.path, original.raw + b"changed", original.identity)
                    return canonical(entries)
                try:
                    with self.subTest(path=key[0]), patch.object(contract, "wire", side_effect=encode), self.assertRaises(ValueError):
                        contract.installation_manifest()
                    self.assertGreater(len(fixture.reads), 0)
                finally:
                    fixture.originals[key] = original

    def test_identity_preparation_keeps_terminal_check_after_backend_identity(self):
        with synthetic_identity_preparation() as fixture, synthetic_installation_inputs() as contract:
            original_backend = fixture.producer.backend_identity
            key = next(iter(fixture.originals))
            original = fixture.originals[key]
            def changed_after_backend(worker_pin):
                result = original_backend(worker_pin)
                fixture.originals[key] = helpers._Snapshot(original.path, original.raw + b"changed", original.identity)
                return result
            with patch.object(producer.HostedScalarObjectProducer, "backend_identity", side_effect=changed_after_backend):
                with self.assertRaisesRegex(ValueError, "manifest changed"):
                    contract.installation_manifest()
            self.assertGreater(len(fixture.reads), 204)

    def test_identity_preparation_is_not_selected_for_older_profiles(self):
        with synthetic_identity_preparation(), synthetic_installation_inputs() as contract:
            for profile in (None, producer.NATIVE_OWNER_PROFILE, producer.CORE_NATIVE_OWNER_PROFILE):
                events = []
                older = SimpleNamespace(owner_profile=profile,
                    check_selection=lambda: events.append("original_full_check"),
                    _check_identity_preparation=lambda: self.fail("old profile used v3 preparation"),
                    backend_identity=lambda pin: "a" * 64)
                with patch.object(producer, "selected_hosted_scalar_producer", return_value=older):
                    contract.installation_manifest()
                self.assertEqual(events, ["original_full_check"])

    def test_identity_preparation_is_not_used_during_unselected_construction(self):
        with synthetic_identity_preparation() as fixture, ExitStack() as stack:
            token = producer._ACTIVE.set(None)
            try:
                for index, (_role, module, selected_type, _image, _attribute, _producer_attribute, _field) in enumerate(fixture.roles):
                    selection_module = intake if index in (3, 4) else module
                    stack.enter_context(patch.object(selection_module, selected_type.__name__, return_value=fixture.producer_selections[index]))
                stack.enter_context(patch.object(producer.HostedScalarObjectProducer, "_check_identity_preparation",
                                                side_effect=AssertionError("constructor used active-only preparation")))
                checked = stack.enter_context(patch.object(producer.HostedScalarObjectProducer, "check_selection"))
                actual = producer.HostedScalarObjectProducer(producer.MACOS_PROFILE, None, *V3_VALUES)
                self.assertEqual(checked.call_count, 2)
                self.assertEqual(actual._core_selection(), V3_VALUES)
                self.assertIsNone(producer._ACTIVE.get())
            finally:
                producer._ACTIVE.reset(token)


if __name__ == "__main__":
    unittest.main()
