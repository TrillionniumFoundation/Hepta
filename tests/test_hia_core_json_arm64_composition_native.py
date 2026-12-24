"""Matching-cold six-owner controls; no ARM target execution.

Every counted image entry delegates to its actual retained ctypes function.
Source-only synthetic observations are in the separate source test module.
"""
from __future__ import annotations
from collections import Counter
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_core_admission_native as core_owner
from hepta import hia_json_decode_native as decoder
from hepta import hia_json_canonical_native as canonicalizer
from hepta import hia_core_json_intake_native as intake
from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_packet_native as packet_owner
from hepta import hia_arm64_scalar_core_json_native as candidate
from hepta import hia_hosted_scalar_producer as producer
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_agent_service import _admit_raw_core_artifact
from hepta.hia_program import verify_program, HIAProgramRejected
from hepta.hia_program_tools import HIAEditRejected
from tests.test_hia_arm64_scalar import scalar_document
from tests.test_hia_arm64_scalar_lowering_native import TARGETS, forbid_retained
from tests.test_hia_arm64_object_container_native import hosted_object
from tests import test_hia_core_arm64_composition_native as previous_tests

forbid_hosted_core = previous_tests.forbid_hosted_core


@contextmanager
def forbid_hosted_packet():
    # Import all existing call sites before patching, so no lazy alias captures
    # a mock and survives after this explicit negative-control scope.
    from hepta import hia_arm64_scalar_core_native as core_object
    from hepta import hia_arm64_scalar_native_lowering as lower_object
    with ExitStack() as stack:
        for module in (lowering, core_object, lower_object):
            stack.enter_context(patch.object(module, "scalar_lowering_packet",
                side_effect=AssertionError("six-owner path used hosted packet serialization")))
        yield

ROOT = Path(__file__).resolve().parents[1]
COLD = "HEPTA_HIA_CORE_JSON_ARM64_COMPOSITION_COLD_REPORT"
EVIDENCE = "HEPTA_HIA_CORE_JSON_ARM64_COMPOSITION_FIXTURE_EVIDENCE"
PROFILE = producer.JSON_CORE_NATIVE_OWNER_PROFILE


class CoreJsonArm64CompositionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold = os.environ.get(COLD)
        if not cold:
            raise unittest.SkipTest("requires one matching-source cold report for all six owners")
        evidence = os.environ.get(EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).resolve()
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-six-owner-native-")
            cls.addClassCleanup(temporary.cleanup)
            cls.folder = Path(temporary.name)
        from tools.build_hia_core_admission import build as build_core
        from tools.build_hia_arm64_scalar_lowering import build as build_lowering
        from tools.build_hia_arm64_object_container import build as build_container
        from tools.build_hia_json_decode import build as build_decode
        from tools.build_hia_json_canonical import build as build_canonical
        from tools.build_hia_arm64_scalar_packet import build as build_packet
        report = json.loads(Path(cold).read_bytes())
        nested = json.loads(Path(report["nested_report"]).read_bytes())
        compiler = Path(nested["generations"][-1]["produced_image"])
        for name, builder in (("core", build_core), ("lowering", build_lowering),
                              ("container", build_container), ("decode", build_decode),
                              ("canonical", build_canonical), ("packet", build_packet)):
            manifest = builder(cls.folder / ("qualified-" + name), compiler, Path(cold))
            setattr(cls, name + "_manifest", manifest)
            setattr(cls, name + "_pin", sha256(manifest.read_bytes()).hexdigest())
        cls.owner_fields = (PROFILE, str(cls.lowering_manifest), cls.lowering_pin,
                            str(cls.container_manifest), cls.container_pin,
                            str(cls.core_manifest), cls.core_pin,
                            str(cls.decode_manifest), cls.decode_pin,
                            str(cls.canonical_manifest), cls.canonical_pin,
                            str(cls.packet_manifest), cls.packet_pin)
        with helpers.native_helpers_scope(core_arm64_object_owner=cls.owner_fields):
            cls.owners = helpers.require_core_arm64_composition(cls.owner_fields)
            cls.core_selection = core_owner.CoreAdmissionSelection(str(cls.core_manifest), cls.core_pin)
            cls.lowering_selection = lowering.Arm64ScalarLoweringSelection(
                str(cls.lowering_manifest), cls.lowering_pin)
            cls.container_selection = container.Arm64ObjectContainerSelection(
                str(cls.container_manifest), cls.container_pin)
            cls.decode_selection = intake.CoreJsonDecoderSelection(str(cls.decode_manifest), cls.decode_pin)
            cls.canonical_selection = intake.CoreJsonCanonicalSelection(
                str(cls.canonical_manifest), cls.canonical_pin)
            cls.packet_selection = packet_owner.Arm64ScalarPacketSelection(
                str(cls.packet_manifest), cls.packet_pin)
            for selected, attribute, native_type in (
                    (cls.core_selection, "admission", core_owner.NativeCoreAdmission),
                    (cls.lowering_selection, "lowering", lowering.NativeArm64ScalarLowering),
                    (cls.container_selection, "container", container.NativeArm64ObjectContainer),
                    (cls.decode_selection, "decoder", decoder.NativeJsonDecoder),
                    (cls.canonical_selection, "canonicalizer", canonicalizer.NativeJsonCanonicalizer),
                    (cls.packet_selection, "packet", packet_owner.NativeArm64ScalarPacket)):
                actual = getattr(selected, attribute)
                if type(actual) is not native_type or not isinstance(actual._entry, ctypes._CFuncPtr):
                    raise AssertionError("a fixed role did not map its actual native image")
        if set(cls.owners) != {"core_admission_identity", "lowering_identity", "container_identity",
                              "json_decode_identity", "json_canonical_identity", "packet_identity", "compiler_sha256"}:
            raise AssertionError("six complete original owner identities required")
        cls.scope = "MATCHING_SOURCE_COLD_SIX_OWNER_RAW_CORE_INTAKE"
        cls.write_record("selection.json", {
            "scope": cls.scope, "owner_profile": PROFILE, **cls.owners,
            "cold_report_sha256": sha256(Path(cold).read_bytes()).hexdigest(),
            "compiler_sha256": sha256(compiler.read_bytes()).hexdigest(),
            "target_native_calls": 0, "whole_backend_self_hosted": False})

    @classmethod
    def write_record(cls, name, value):
        (cls.folder / name).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")

    def options(self, target):
        return {"target": target, "lowering_manifest": str(self.lowering_manifest),
                "lowering_manifest_sha256": self.lowering_pin,
                "container_manifest": str(self.container_manifest),
                "container_manifest_sha256": self.container_pin,
                "core_admission_manifest": str(self.core_manifest), "core_admission_manifest_sha256": self.core_pin,
                "json_decode_manifest": str(self.decode_manifest), "json_decode_manifest_sha256": self.decode_pin,
                "json_canonical_manifest": str(self.canonical_manifest), "json_canonical_manifest_sha256": self.canonical_pin,
                "packet_manifest": str(self.packet_manifest), "packet_manifest_sha256": self.packet_pin}

    def assert_observation(self, observed, canonical):
        from hepta.hia_arm64_scalar_core_native import validate_retained_core_admission
        self.assertEqual(validate_retained_core_admission(observed, canonical, self.owners), observed)

    def assert_intake(self, observed, raw, canonical, ref):
        self.assertEqual(candidate.validate_retained_json_intake(
            observed, raw, canonical, ref, self.owners), observed)
        self.assertEqual(observed["completed_owner_calls_by_role"], {
            "json_decode_identity": 3, "json_canonical_identity": 1,
            "core_admission_identity": 1, "packet_identity": 0, "lowering_identity": 0, "container_identity": 0})

    def assert_packet_observation(self, record, canonical, entries):
        self.assertEqual(record["packet_identity"], self.owners["packet_identity"])
        self.assertEqual(record["packet_input_core_sha256"], sha256(canonical).hexdigest())
        self.assertEqual(record["packet_input_bytes"], len(canonical))
        packet_indices = [index for index, row in enumerate(entries) if row["role"] == "packet"]
        self.assertTrue(packet_indices)
        index = packet_indices[-1]
        packet = entries[index]
        self.assertTrue(packet["completed"])
        self.assertEqual(packet["input_sha256"], sha256(canonical).hexdigest())
        self.assertEqual(packet["input_bytes"], len(canonical))
        self.assertEqual(packet["output_sha256"], record["packet_sha256"])
        self.assertEqual(packet["output_bytes"], record["packet_bytes"])
        self.assertEqual(packet["image_sha256"], self.owners["packet_identity"]["image_sha256"])
        self.assertEqual(packet["source_sha256"], self.owners["packet_identity"]["source_sha256"])
        self.assertGreater(index, 0)
        core = entries[index - 1]
        self.assertEqual(core["role"], "core")
        self.assertTrue(core["completed"])
        self.assertEqual(core["input_sha256"], packet["input_sha256"])
        self.assertEqual([row["role"] for row in entries[index:index + 3]],
                         ["packet", "lowering", "container"])
        self.assertEqual(entries[index + 1]["input_sha256"], packet["output_sha256"])

    @contextmanager
    def observe_entries(self):
        calls, records = Counter(), []
        def wrap(role, original):
            def actual(owner, *arguments, **kwargs):
                self.assertIsInstance(owner._entry, ctypes._CFuncPtr)
                calls[role] += 1
                row = {"role": role, "image_sha256": owner.image_sha256,
                       "source_sha256": owner.admitted_source_sha256, "completed": False}
                if arguments and type(arguments[0]) is bytes:
                    row.update(input_bytes=len(arguments[0]), input_sha256=sha256(arguments[0]).hexdigest())
                records.append(row)
                result = original(owner, *arguments, **kwargs)
                row["completed"] = True
                if type(result) is bytes:
                    row.update(output_bytes=len(result), output_sha256=sha256(result).hexdigest())
                return result
            return actual
        with ExitStack() as stack:
            for role, owner, name in (
                    ("decode", decoder.NativeJsonDecoder, "decode"),
                    ("canonical", canonicalizer.NativeJsonCanonicalizer, "canonicalize"),
                    ("core", core_owner.NativeCoreAdmission, "admit"),
                    ("packet", packet_owner.NativeArm64ScalarPacket, "pack_core"),
                    ("lowering", lowering.NativeArm64ScalarLowering, "lower_packet"),
                    ("container", container.NativeArm64ObjectContainer, "wrap")):
                original = getattr(owner, name)
                stack.enter_context(patch.object(owner, name, wrap(role, original)))
            yield calls, records

    @contextmanager
    def selected_mcp(self, label, target, *, proof_enabled=False):
        from hepta.hia_agent_service import HIAAgentService
        from tools.hia_agent_native_qualification import Session, ToolClient
        profile = producer.MACOS_PROFILE if target == TARGETS[0] else producer.ANDROID_PROFILE
        options = self.options(target)
        del options["target"]
        visits = getattr(self, "_visits", {})
        visits[label] = visits.get(label, 0) + 1
        self._visits = visits
        with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
              producer.hosted_scalar_producer_scope(profile, owner_profile=PROFILE,
                proof_profile=producer.PROOF_PROFILE if proof_enabled else None, **options)):
            service = HIAAgentService(self.folder / label)
            client = ToolClient(service.call)
            try:
                yield service, Session(client, prefix=label)
            finally:
                self.write_record(label + "-calls-" + str(visits[label]) + ".json", client.records)
                service.close()

    prepare_mcp = previous_tests.CoreArm64CompositionNativeTests.prepare_mcp


    def test_raw_two_callers_use_native_json_and_original_depth_limits(self):
        rows = []
        for typ in ("u8", "u32", "u64"):
            document = scalar_document(typ, count=2, operations=4)
            canonical = verify_program(document).canonical_bytes
            raw = ("\n " + json.dumps(document, indent=2) + "\n").encode()
            ref = {"id": "retained-" + typ, "sha256": sha256(raw).hexdigest(), "uri": "fixture:" + typ}
            for caller in intake.CALLERS:
                with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
                      self.observe_entries() as (calls, entries), forbid_hosted_core(), forbid_hosted_packet(), forbid_retained()):
                    original_loads = json.loads
                    def forbid_payload_parse(value, *args, **kwargs):
                        submitted = value.encode() if type(value) is str else value
                        if submitted in (raw, canonical):
                            raise AssertionError("raw/canonical Core reached hosted JSON parser")
                        return original_loads(value, *args, **kwargs)
                    with patch.object(json, "loads", forbid_payload_parse):
                        checked, observation = _admit_raw_core_artifact(raw, ref, caller)
                    self.assertEqual(checked.canonical_bytes, canonical)
                    self.assert_intake(observation, raw, canonical, ref)
                    self.assertEqual(calls, {"decode": 3, "canonical": 1, "core": 1})
                    self.assertEqual([e["role"] for e in entries],
                                     ["decode", "decode", "canonical", "decode", "core"])
                    self.assertTrue(all(e["completed"] for e in entries))
                    self.assertIsNone(helpers.current_core_json_intake())
                rows.append({"type": typ, "caller": caller, "observation": observation, "entries": entries})
                (self.folder / (typ + "-raw.json")).write_bytes(raw)
                (self.folder / (typ + "-canonical.json")).write_bytes(canonical)
        self.write_record("actual-raw-callers.json", {"scope": self.scope, "rows": rows, "target_native_calls": 0})

    def test_actual_raw_refusals_preserve_first_gate_and_erase_old_success(self):
        good = wire(scalar_document("u8"))
        bad_depth = b"[" * 80 + b"0" + b"]" * 80
        invalid = ((b'{"same":1,"same":2}', HIAEditRejected),
                   (b"\xff", HIAEditRejected),
                   (bad_depth, HIAProgramRejected))
        rows = []
        with helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields), forbid_hosted_core():
            for index, (raw, error_type) in enumerate(invalid):
                good_ref = {"id": "good", "sha256": sha256(good).hexdigest(), "uri": "fixture:good"}
                _admit_raw_core_artifact(good, good_ref, "agent_program")
                self.assertIsNotNone(helpers._CORE_ARM64_BINDING._last_admission)
                bad_ref = {"id": "bad", "sha256": sha256(raw).hexdigest(), "uri": "fixture:bad"}
                with self.observe_entries() as (calls, entries):
                    with self.assertRaises(error_type) as captured:
                        _admit_raw_core_artifact(raw, bad_ref, "agent_program")
                self.assertIsNone(helpers._CORE_ARM64_BINDING._last_admission)
                self.assertIsNone(helpers.current_core_json_intake())
                self.assertEqual(calls["packet"], 0)
                self.assertEqual(calls["lowering"], 0)
                self.assertEqual(calls["container"], 0)
                self.assertEqual(calls["core"], 0)
                if raw == bad_depth:
                    self.assertEqual(captured.exception.code, "E_HIA_LIMIT")
                    self.assertEqual(calls["decode"], 2)
                rows.append({"case": index, "raw_sha256": sha256(raw).hexdigest(),
                             "error": str(captured.exception), "entries": entries,
                             "prior_success_erased": True})
        self.write_record("actual-raw-refusals.json", {"scope": self.scope, "rows": rows})

    def test_public_dict_builder_does_not_claim_raw_json_history(self):
        document = scalar_document("u32", count=2, operations=4)
        canonical = verify_program(document).canonical_bytes
        expected = {target: hosted_object(verify_program(document), target) for target in TARGETS}
        rows = []
        with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
              self.observe_entries() as (calls, entries), forbid_hosted_core(), forbid_hosted_packet(), forbid_retained()):
            for index, target in enumerate(TARGETS):
                before = calls.copy()
                output = self.folder / ("public-dict-" + str(index) + ".o")
                receipt = candidate.build_arm64_scalar_object_with_native_core_json(
                    document, output, **self.options(target))
                self.assertEqual(output.read_bytes(), expected[target].object_bytes)
                self.assertEqual(calls["decode"], 0)
                self.assertEqual(calls["canonical"], 0)
                self.assertGreater(calls["core"], before["core"])
                self.assertEqual(calls["packet"], before["packet"] + 1)
                self.assertEqual(calls["lowering"], before["lowering"] + 1)
                self.assertEqual(calls["container"], before["container"] + 1)
                self.assert_packet_observation(receipt, canonical, entries)
                self.assertNotIn("raw_core_intake_observation", receipt)
                self.assertIs(receipt["public_object_api_implies_raw_intake"], False)
                for role in ("json_decode_identity", "json_canonical_identity", "core_admission_identity",
                             "lowering_identity", "container_identity", "packet_identity"):
                    self.assertEqual(receipt[role], self.owners[role])
                # An injected adapter failure is a refusal control, not a
                # native-packet result. No fallback or partial object is allowed.
                failed_output = self.folder / ("public-packet-refusal-" + str(index) + ".o")
                before_failure = calls.copy()
                with patch.object(packet_owner.NativeArm64ScalarPacket, "pack_core",
                                  side_effect=ValueError("selected packet refusal")):
                    with self.assertRaisesRegex(ValueError, "selected packet refusal"):
                        candidate.build_arm64_scalar_object_with_native_core_json(
                            document, failed_output, **self.options(target))
                self.assertFalse(failed_output.exists())
                for role in ("packet", "lowering", "container"):
                    self.assertEqual(calls[role], before_failure[role])
                self.assertEqual(output.read_bytes(), expected[target].object_bytes)
                rows.append({"target": target, "receipt": receipt,
                             "injected_packet_failure": {"native_packet_invoked": False,
                                 "fallback_or_partial_object": False, "prior_object_unchanged": True}})
        self.write_record("actual-public-dict.json", {
            "scope": self.scope, "rows": rows, "entries": entries, "target_native_calls": 0})

    def test_ordinary_mcp_import_verify_emit_and_replay_bind_raw_intake(self):
        from hepta.hia_hosted_scalar_producer import HostedScalarObjectProducer
        rows = []
        for index, target in enumerate(TARGETS):
            label = "six-mcp-" + str(index)
            with (self.observe_entries() as (calls, entries), forbid_hosted_core(),
                  forbid_hosted_packet(), forbid_retained(), self.selected_mcp(label, target) as (service, session)):
                # Service initialization and example preparation may admit Core.
                # This baseline is after them, not before the service existed.
                before = calls.copy()
                program, admitted = self.prepare_mcp(session)
                self.assertEqual(calls["packet"], before["packet"])
                self.assertEqual(calls["lowering"], before["lowering"])
                self.assertEqual(calls["container"], before["container"])
                core = session.read(program)
                evidence = session.read_json(admitted["checks"][0]["evidence_artifact"])
                raw = evidence["raw_core_intake_observation"]
                self.assert_intake(raw, core, core, program)
                self.assertEqual(raw["caller_kind"], "agent_program")
                self.assert_observation(evidence["core_admission_observation"], core)
                self.assertEqual(admitted["hosted_scalar_object_owner_profile"], PROFILE)
                self.assertNotIn("hosted_scalar_object_proof_profile", admitted)
                backend = session.read_json(session.manifest["profile_manifests"]["backend"])
                compiler_artifact = session.manifest["profile_manifests"]["compiler"]
                compiler = session.read_json(compiler_artifact)
                selected_compiler = session.manifest["selected_capabilities"]["compiler"]
                self.assertEqual(compiler["backend"], "hia-native-arm64")
                self.assertEqual(compiler["backend"], backend["producer"]["codegen_backend"])
                self.assertEqual(compiler["producer"], backend["producer"])
                self.assertEqual(selected_compiler["backend"], compiler["backend"])
                self.assertEqual(selected_compiler["producer"], compiler["producer"])
                self.assertEqual(selected_compiler["profile"], session.profiles["compiler"])
                self.assertEqual(selected_compiler["manifest"], compiler_artifact)
                self.assertEqual(selected_compiler["profile"]["sha256"], compiler_artifact["sha256"])
                imports = [r for r in session.client.records if r.get("tool") == "hia_candidate"]
                self.assertTrue(imports)
                imported = imports[-1]["response"]["result"]
                diagnostics = session.read_json(imported["diagnostics"])
                original = diagnostics["raw_core_intake_observation"]
                source_ref = original["original_artifact_reference"]
                self.assert_intake(original, session.read(source_ref), core, source_ref)
                self.assertEqual(original["caller_kind"], "agent_candidate_import")
                arguments = session.arguments(candidate=program, backend_profile=session.backend,
                    output_kind="object", codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                    verification_receipts=[admitted["verification_receipt"]])
                first = session.client.call("hia_emit", arguments)
                self.assertEqual(first["result"]["codegen_backend"], compiler["backend"])
                built = session.read_json(first["result"]["build_receipt"])
                self.assertEqual(built["schema"], producer.JSON_CORE_NATIVE_RECEIPT_SCHEMA)
                self.assertEqual(built["native_build"]["schema"], producer.JSON_CORE_NATIVE_BUILD_SCHEMA)
                self.assert_intake(built["raw_core_intake_observation"], core, core, program)
                object_bytes = session.read(first["result"]["native_artifact"])
                self.assertEqual(sha256(object_bytes).hexdigest(), built["native_build"]["producer_receipt"]["artifact_sha256"])
                self.assertEqual(calls["packet"], before["packet"] + 1)
                self.assertEqual(calls["lowering"], before["lowering"] + 1)
                self.assertEqual(calls["container"], before["container"] + 1)
                self.assert_packet_observation(built["native_build"]["producer_receipt"], core, entries)
                before_replay = calls.copy()
                with patch.object(HostedScalarObjectProducer, "build",
                                  side_effect=AssertionError("same-key replay rebuilt bytes")):
                    self.assertEqual(service.call("hia_emit", arguments), first)
                self.assertEqual(calls["packet"], before_replay["packet"])
                self.assertEqual(calls["lowering"], before_replay["lowering"])
                self.assertEqual(calls["container"], before_replay["container"])
                # Retained metadata tampering is a refusal, without new byte production.
                invalid = deepcopy(built)
                invalid["raw_core_intake_observation"]["stages"][0]["input_sha256"] = "0" * 64
                invalid_ref = service.store.json(invalid, "build-receipt")
                with self.assertRaises((ValueError, AgentRejected)):
                    service._build_inputs(invalid_ref, session.context, first["result"]["native_artifact"])
                (self.folder / (label + ".o")).write_bytes(object_bytes)
                rows.append({"target": target, "response": first, "build": built,
                             "admission_evidence": evidence, "import_diagnostics": diagnostics,
                             "original_entry_observations": entries})
            with (self.observe_entries() as (restart_calls, restart_entries),
                  forbid_hosted_packet(), self.selected_mcp(label, target) as (service, _)):
                restart_before = restart_calls.copy()
                with patch.object(HostedScalarObjectProducer, "build",
                                  side_effect=AssertionError("restarted replay rebuilt bytes")):
                    self.assertEqual(service.call("hia_emit", arguments), first)
                for role in ("packet", "lowering", "container"):
                    self.assertEqual(restart_calls[role], restart_before[role])
                rows[-1]["restart_entry_observations"] = restart_entries
        self.write_record("ordinary-mcp-six-owner.json", {"scope": self.scope, "rows": rows,
            "target_native_calls": 0, "machine_proof_claimed": False})

    def _run_one_request_worker(self, installed=None):
        installed = None if installed is None else Path(installed).resolve(strict=True)
        from hepta.hia_agent_store import wire
        from hepta.hia_hosted_scalar_producer import (
            JSON_CORE_NATIVE_OWNER_PROFILE, MACOS_PROFILE, ANDROID_PROFILE,
            JSON_CORE_NATIVE_RECEIPT_SCHEMA, JSON_CORE_NATIVE_BUILD_SCHEMA,
        )
        from tools.hia_agent_native_qualification import Session, ToolClient
        observations = []
        for index, target in enumerate(TARGETS):
            label = ("actual-native-owner-worker-" if installed is None else "installed-native-owner-worker-") + str(index)
            folder = self.folder / label
            folder.mkdir()
            state = folder / "state"
            flags = ["--hosted-scalar-object-profile",
                     MACOS_PROFILE if target == TARGETS[0] else ANDROID_PROFILE,
                     "--hosted-scalar-object-owner-profile", JSON_CORE_NATIVE_OWNER_PROFILE,
                     "--hosted-scalar-object-lowering-manifest", str(self.lowering_manifest),
                     "--hosted-scalar-object-lowering-manifest-sha256", self.lowering_pin,
                     "--hosted-scalar-object-container-manifest", str(self.container_manifest),
                     "--hosted-scalar-object-container-manifest-sha256", self.container_pin,
                     "--hosted-scalar-object-core-admission-manifest", str(self.core_manifest),
                     "--hosted-scalar-object-core-admission-manifest-sha256", self.core_pin,
                     "--hosted-scalar-object-json-decode-manifest", str(self.decode_manifest),
                     "--hosted-scalar-object-json-decode-manifest-sha256", self.decode_pin,
                     "--hosted-scalar-object-json-canonical-manifest", str(self.canonical_manifest),
                     "--hosted-scalar-object-json-canonical-manifest-sha256", self.canonical_pin,
                     "--hosted-scalar-object-packet-manifest", str(self.packet_manifest),
                     "--hosted-scalar-object-packet-manifest-sha256", self.packet_pin]
            commands = []
            entry = None
            if installed is not None:
                entry = folder / "installed_worker.py"
                entry.write_text("""import importlib,importlib.abc,runpy,sys
from pathlib import Path
root=Path(sys.argv.pop(1)).resolve(strict=True)
sys.path.insert(0,str(root))
class NoAuthoring(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in {'tools','tests'} or fullname.startswith(('tools.','tests.')):
            raise AssertionError('installed worker imported authoring code')
sys.meta_path.insert(0,NoAuthoring())
for name in ('hia_core_json_intake_native','hia_arm64_scalar_core_json_native',
             'hia_native_helpers','hia_json_decode','hia_json_canonical_native',
             'hia_arm64_scalar_packet_native'):
    module=importlib.import_module('hepta.'+name)
    assert root in Path(module.__file__).resolve(strict=True).parents
runpy.run_module('hepta.hia_agent_worker',run_name='__main__')
""")

            def worker(request=None):
                arguments = ["--installation-manifest"] if request is None else [
                    "--state-root", str(state), "--request-json-stdin",
                    "--expected-worker-sha256", identities["worker_sha256"],
                    "--expected-backend-sha256", identities["backend_sha256"],
                    "--expected-catalog-sha256", identities["catalog_sha256"]]
                command = ([sys.executable, "-B", "-m", "hepta.hia_agent_worker", *arguments, *flags]
                           if entry is None else [sys.executable, "-I", "-S", "-B", str(entry),
                                                  str(installed), *arguments, *flags])
                visit = len(commands)
                if request is not None:
                    (folder / (str(visit) + ".request.json")).write_bytes(wire(request))
                try:
                    result = subprocess.run(command, input=b"" if request is None else wire(request),
                        cwd=ROOT if installed is None else folder,
                        env=None if installed is None else {**os.environ, "PATH": "", "PYTHONDONTWRITEBYTECODE": "1"},
                        capture_output=True, timeout=20)
                except subprocess.TimeoutExpired as error:
                    stdout, stderr = error.stdout or b"", error.stderr or b""
                    (folder / (str(visit) + ".stdout")).write_bytes(stdout)
                    (folder / (str(visit) + ".stderr")).write_bytes(stderr)
                    commands.append({"argv": command, "status": "TIMEOUT", "timeout_seconds": 20,
                        "request_sha256": None if request is None else request["request_sha256"],
                        "stdout_sha256": sha256(stdout).hexdigest(),
                        "stderr_sha256": sha256(stderr).hexdigest()})
                    (folder / "commands.json").write_text(json.dumps(commands, indent=2, sort_keys=True) + "\n")
                    raise
                (folder / (str(visit) + ".stdout")).write_bytes(result.stdout)
                (folder / (str(visit) + ".stderr")).write_bytes(result.stderr)
                commands.append({"argv": command, "returncode": result.returncode,
                    "timeout_seconds": 20, "request_sha256": None if request is None else request["request_sha256"],
                    "stdout_sha256": sha256(result.stdout).hexdigest(),
                    "stderr_sha256": sha256(result.stderr).hexdigest()})
                (folder / "commands.json").write_text(json.dumps(commands, indent=2, sort_keys=True) + "\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            identities = worker()
            self.assertEqual(set(identities), {"worker_sha256", "backend_sha256", "catalog_sha256"})
            profile_sha = sha256(wire({"schema": "hepta.test.native-arm64-worker-profile.v1",
                "target": target, "operator_flags": flags, "installation": identities})).hexdigest()

            def call(tool, arguments):
                request = {"schema": "hia-agent-worker-request-v1", "tool": tool,
                    "arguments": arguments, "profile_sha256": profile_sha,
                    "catalog_sha256": identities["catalog_sha256"]}
                request["request_sha256"] = sha256(wire(request)).hexdigest()
                report = worker(request)
                self.assertEqual(report["schema"], "hia-agent-worker-report-v1")
                self.assertIs(report["complete"], True)
                for field in ("tool", "request_sha256", "profile_sha256", "catalog_sha256"):
                    self.assertEqual(report[field], request[field])
                for field in ("worker_sha256", "backend_sha256", "catalog_sha256"):
                    self.assertEqual(report[field], identities[field])
                self.assertNotIn("native_helpers_sha256", report)
                return report["response"]

            client = ToolClient(call)
            try:
                session = Session(client, prefix=label)
                program, admitted = self.prepare_mcp(session)
                self.assertEqual(admitted["hosted_scalar_object_owner_profile"], JSON_CORE_NATIVE_OWNER_PROFILE)
                self.assertEqual(admitted["target_triple"], target)
                self.assertNotIn("hosted_scalar_object_proof_profile", admitted)
                admission_evidence = session.read_json(admitted["checks"][0]["evidence_artifact"])
                canonical = session.read(program)
                self.assertEqual(admission_evidence["core_admission_owner"], "HIA")
                self.assert_observation(admission_evidence["core_admission_observation"], canonical)
                self.assert_intake(admission_evidence["raw_core_intake_observation"],
                                   canonical, canonical, program)
                document = json.loads(canonical)
                expected = hosted_object(verify_program(document), target)
                arguments = session.arguments(candidate=program, backend_profile=session.backend,
                    output_kind="object",
                    codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                    verification_receipts=[admitted["verification_receipt"]])
                first = client.call("hia_emit", arguments)
                emitted = first["result"]
                data = session.read(emitted["native_artifact"])
                record = session.read_json(emitted["build_receipt"])
                self.assertEqual(data, expected.object_bytes)
                self.assertEqual(emitted["codegen_backend"], "hia-native-arm64")
                self.assertEqual(emitted["hosted_scalar_object_owner_profile"], JSON_CORE_NATIVE_OWNER_PROFILE)
                self.assertEqual(emitted["target_triple"], target)
                self.assertEqual(emitted["object_format"], "MACHO64" if index == 0 else "ELF64")
                self.assertFalse(emitted["linker_used"])
                self.assertFalse(emitted["native_execution_observed"])
                self.assertEqual(record["schema"], JSON_CORE_NATIVE_RECEIPT_SCHEMA)
                self.assertEqual(record["native_build"]["schema"], JSON_CORE_NATIVE_BUILD_SCHEMA)
                raw = record["native_build"]["producer_receipt"]
                self.assertEqual(raw["schema"], "hepta.hia.arm64-scalar-native-lowering-object-build.v3")
                self.assertEqual(raw["artifact_sha256"], sha256(data).hexdigest())
                self.assertEqual(raw["core_sha256"], verify_program(document).sha256)
                self.assertEqual(raw["text_sha256"], sha256(expected.text_bytes).hexdigest())
                self.assertEqual(raw["core_admission_identity"], self.owners["core_admission_identity"])
                for role in ("json_decode_identity", "json_canonical_identity", "packet_identity"):
                    self.assertEqual(raw[role], self.owners[role])
                self.assertEqual(raw["packet_input_core_sha256"], sha256(canonical).hexdigest())
                self.assertEqual(raw["packet_input_bytes"], len(canonical))
                self.assertRegex(raw["packet_sha256"], r"^[0-9a-f]{64}$")
                self.assertEqual(raw["packet_bytes"], 192 + 432 * (
                    len(document["functions"][0]["params"]) + len(document["functions"][0]["blocks"][0]["ops"])))
                self.assert_intake(record["raw_core_intake_observation"], canonical, canonical, program)
                self.assert_observation(raw["core_admission_observation"], canonical)
                self.assertEqual(raw["lowering_identity"], dict(self.lowering_selection.identity))
                self.assertEqual(raw["container_identity"], dict(self.container_selection.identity))
                self.assertEqual(raw["compiler_sha256"], dict(self.lowering_selection.identity)["compiler_sha256"])
                self.assertTrue(raw["native_owners_share_compiler_sha256"])
                self.assertFalse(raw["fallback_used"])
                # Each call starts the ordinary one-request worker anew. Reusing
                # exactly this key/body must observe the persisted result.
                self.assertEqual(client.call("hia_emit", arguments), first)
                self.assertEqual(session.read(emitted["native_artifact"]), data)
                (folder / "actual-object.o").write_bytes(data)
                (folder / "actual-core.json").write_bytes(wire(document))
                observations.append({"target": target, "installation": identities,
                    "profile_sha256": profile_sha, "response": first, "build_receipt": record,
                    "core_admission_evidence": admission_evidence,
                    "object_sha256": sha256(data).hexdigest(),
                    "fresh_worker_commands": len(commands), "same_key_replay_equal": True})
            finally:
                (folder / "tool-calls.json").write_text(json.dumps(client.records, indent=2, sort_keys=True) + "\n")
        self.write_record(("actual-one-request-worker-six-owners.json" if installed is None
                           else "installed-one-request-worker-six-owners.json"), {
            "scope": self.scope, "observations": observations,
            "actual_worker_processes": True, "mocked_worker_success": False, "returned_original_core_observation": True,
            "target_native_calls": 0, "machine_proof_claimed": False})


    def test_actual_one_request_worker_uses_all_six_owners_and_original_replay(self):
        self._run_one_request_worker()

    def test_actual_supplied_object_proof_binds_six_owners_and_original_admission(self):
        from hepta import hia_arm64_object_proof as proof
        from hepta.hia_hosted_scalar_producer import HostedScalarObjectProducer, JSON_CORE_NATIVE_OWNER_PROFILE
        observations = []
        for index, target in enumerate(TARGETS):
            label = "mcp-native-owner-proof-" + str(index)
            with (self.observe_entries() as (calls, entries), forbid_hosted_core(),
                  forbid_hosted_packet(), forbid_retained(),
                  self.selected_mcp(label, target, proof_enabled=True) as (service, session)):
                program, admitted = self.prepare_mcp(session)
                emitted = session.emit(program, receipts=[admitted["verification_receipt"]], kind="object")
                before_proof = calls.copy()
                arguments = session.arguments(candidate=program, base_program=None,
                    validation_profile=session.profiles["validation"], claims=["lowering_refinement"],
                    subject={"kind": "native_artifact", "backend_profile": session.backend,
                             "native_artifact": emitted["native_artifact"], "build_receipt": emitted["build_receipt"]})
                with patch.object(HostedScalarObjectProducer, "build",
                                  side_effect=AssertionError("proof reemitted the object")):
                    response = session.client.call("hia_verify", arguments)
                self.write_record(label + "-response.json", response)
                check = response["result"]["checks"][0]
                evidence, _ = service.store.get_json(check["evidence_artifact"], kind="verification-evidence")
                self.write_record(label + "-evidence.json", evidence)
                self.assertEqual(check["status"], "proved", evidence)
                self.assertEqual(check["checker"]["method"], proof.METHOD)
                self.assertEqual(check["checker"]["name"], proof.CHECKER)
                self.assertEqual(check["checker"]["solver"]["version"], "4.15.4")
                self.assertEqual(response["result"]["hosted_scalar_object_owner_profile"], JSON_CORE_NATIVE_OWNER_PROFILE)
                self.assertEqual(response["result"]["target_triple"], target)
                self.assertFalse(check["global_safety_proved"])
                self.assertFalse(check["execution_authority_granted"])
                binding = evidence["artifact_binding"]
                build = session.read_json(emitted["build_receipt"])
                retained = build["native_build"]["producer_receipt"]
                for role in ("json_decode_identity", "json_canonical_identity", "packet_identity"):
                    self.assertEqual(binding[role], self.owners[role])
                self.assertEqual(binding["original_packet_sha256"], retained["packet_sha256"])
                self.assertEqual(binding["original_packet_bytes"], retained["packet_bytes"])
                self.assert_packet_observation(retained, session.read(program), entries)
                self.assertEqual(binding["original_raw_core_intake_observation"],
                                 build["raw_core_intake_observation"])
                self.assert_intake(binding["original_raw_core_intake_observation"],
                                   session.read(program), session.read(program), program)
                self.assertEqual(binding["core_admission_identity"], self.owners["core_admission_identity"])
                self.assertEqual(binding["original_core_admission_observation"], retained["core_admission_observation"])
                self.assert_observation(binding["original_core_admission_observation"], session.read(program))
                self.assertEqual(binding["hosted_scalar_object_owner_profile"], JSON_CORE_NATIVE_OWNER_PROFILE)
                self.assertEqual(binding["lowering_identity"], dict(self.lowering_selection.identity))
                self.assertEqual(binding["container_identity"], dict(self.container_selection.identity))
                self.assertEqual(binding["compiler_sha256"], dict(self.lowering_selection.identity)["compiler_sha256"])
                self.assertTrue(evidence["owner"]["terminal_accepted"])
                self.assertTrue(evidence["owner"]["leader_reaped"])
                self.assertTrue(evidence["retention_complete"])
                self.assertFalse(evidence["owner"]["workspace_retained"])
                self.assertLessEqual(evidence["owner"]["internal_timeout_ms"], 15000)
                self.assertEqual([(row["name"], row["result"]) for row in evidence["validation"]["obligations"]],
                                 list(proof.OBLIGATIONS))
                self.assertEqual(len(evidence["queries"]), 5)
                for row, query in zip(evidence["validation"]["obligations"], evidence["queries"]):
                    raw = session.read(query["artifact"])
                    self.assertEqual(sha256(raw).hexdigest(), row["smt2_sha256"])
                    self.assertEqual(len(raw), row["bytes"])
                service._verification(response["result"]["verification_receipt"], session.context, program)
                with patch.object(proof, "run", side_effect=AssertionError("replay relaunched proof owner")):
                    self.assertEqual(service.call("hia_verify", arguments), response)
                for role in ("packet", "lowering", "container"):
                    self.assertEqual(calls[role], before_proof[role])
                observations.append({"target": target, "response": response, "evidence": evidence,
                                     "original_entry_observations": entries})
        self.write_record("mcp-six-owner-proof.json", {"scope": self.scope,
            "observations": observations, "fresh_owned_proofs": 2, "original_queries": 10,
            "proof_reemitted_object": False, "replay_reran_owner": False,
            "target_native_calls": 0})


    def test_actual_sdist_wheel_install_runs_composed_api_and_ordinary_mcp(self):
        from hepta import hia_agent_contract as contract
        from hepta.hia_agent_service import HIAAgentService
        case = self.folder / "installed-control"
        case.mkdir()
        source = case / "source"
        source.mkdir()
        shutil.copytree(ROOT / "hepta", source / "hepta",
                        ignore=shutil.ignore_patterns("__pycache__"))
        resources = {"docs/" + name for name in contract.DISCOVERY_FILES}
        for group in (
            contract.NATIVE_SOURCE_FILES, contract.SOURCE_BUILD_FILES,
            contract.COMPILER_BUILD_FILES, contract.BACKEND_BUILD_FILES,
            contract.SCALAR_LEAF_BUILD_FILES,
            contract.PUBLICATION_BUILD_FILES, contract.EMITTER_BUILD_FILES,
            contract.BYTE_WRAPPER_BUILD_FILES, contract.MACHINE_OBJECT_BUILD_FILES,
            contract.EXECUTION_OBSERVATION_BUILD_FILES, contract.CONTINUATION_BUILD_FILES,
            contract.OBJECT_VALIDATION_FILES,
        ):
            resources.update(group)
        for line in (ROOT / "MANIFEST.in").read_text().splitlines():
            if line.startswith("include "):
                resources.add(line.removeprefix("include ").strip())
        for name in sorted(resources | {"setup.py", "pyproject.toml", "MANIFEST.in"}):
            destination = source / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        sdists, wheels, installed = case / "sdists", case / "wheels", case / "installed"
        records = []
        def command(argv, label, *, env=None, cwd=case):
            try:
                result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired as error:
                (case / (label + ".stdout")).write_bytes(error.stdout or b"")
                (case / (label + ".stderr")).write_bytes(error.stderr or b"")
                records.append({"argv": argv, "status": "TIMEOUT", "timeout_seconds": 120})
                (case / "processes.json").write_text(json.dumps(records, indent=2) + "\n")
                raise
            (case / (label + ".stdout")).write_bytes(result.stdout)
            (case / (label + ".stderr")).write_bytes(result.stderr)
            records.append({"argv": argv, "returncode": result.returncode, "timeout_seconds": 120,
                "stdout_sha256": sha256(result.stdout).hexdigest(),
                "stderr_sha256": sha256(result.stderr).hexdigest()})
            (case / "processes.json").write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result
        command([sys.executable, "-B", "setup.py", "sdist", "--dist-dir", str(sdists)], "sdist", cwd=source)
        sdist, = sdists.glob("*.tar.gz")
        with tarfile.open(sdist, "r:gz") as archive:
            members = archive.getmembers()
            prefix, = {member.name.split("/", 1)[0] for member in members}
            for module in (core_owner, lowering, container, decoder, canonicalizer, packet_owner):
                relative = module.SOURCE.relative_to(ROOT).as_posix()
                item = archive.extractfile(prefix + "/" + relative)
                self.assertIsNotNone(item)
                with item:
                    self.assertEqual(item.read(), module.SOURCE.read_bytes())
            item = archive.extractfile(prefix + "/hepta/hia_arm64_scalar_core_json_native.py")
            self.assertIsNotNone(item)
            with item:
                self.assertEqual(item.read(), (ROOT / "hepta/hia_arm64_scalar_core_json_native.py").read_bytes())
        command([sys.executable, "-B", "-m", "pip", "wheel", "--no-cache-dir", "--no-deps",
                 "--no-index", "--no-build-isolation", "--wheel-dir", str(wheels), str(sdist)], "wheel")
        wheel, = wheels.glob("*.whl")
        command([sys.executable, "-B", "-m", "pip", "install", "--no-cache-dir", "--no-deps",
                 "--no-index", "--target", str(installed), str(wheel)], "install")
        document = scalar_document("u32", count=2, operations=4)
        mcp_document = HIAAgentService._examples("hepta.hia.program.v8")["core"]
        expected = {target: hosted_object(verify_program(document), target).sha256 for target in TARGETS}
        mcp_expected = {target: hosted_object(verify_program(mcp_document), target).sha256 for target in TARGETS}
        inputs = case / "inputs.json"
        inputs.write_bytes(wire({"document": document, "expected": expected, "mcp_expected": mcp_expected}))
        child = r'''import base64,ctypes,importlib.abc,json,os,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
installed=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(installed))
class NoAuthoring(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in {'tools','tests'} or fullname.startswith(('tools.','tests.')):
            raise AssertionError('installed composition imported authoring code')
sys.meta_path.insert(0,NoAuthoring())
from hepta import hia_core_admission_native as core_owner
from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_packet_native as packet_owner
from hepta import hia_arm64_scalar_core_json_native as candidate
from hepta import hia_core_json_intake_native as intake
from hepta import hia_json_decode_native as decoder
from hepta import hia_json_canonical_native as canonicalizer
from hepta import hia_program as program
from hepta import hia_native_helpers as helpers
from hepta import hia_hosted_scalar_producer as producer
from hepta import hia_agent_service as agent_service
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta import hia_arm64_scalar_native as old_encoding_api
from hepta import hia_arm64_scalar_native_object as old_object_api
from hepta import hia_arm64_encoding_native as old_encoding
from hepta import hia_arm64_scalar_core_native as core_object
from hepta import hia_arm64_scalar_native_lowering as lower_object
from hepta import hia_machine_aarch64_elf as elf
from hepta import hia_machine_aarch64_macho as macho
from hepta.hia_agent_contract import validate
from hepta.hia_agent_store import wire
modules=(core_owner,lowering,container,packet_owner,candidate,intake,decoder,canonicalizer,program,helpers,producer,agent_service,
         retained,retained_android,old_encoding_api,old_object_api,old_encoding,core_object,lower_object,elf,macho)
locations={module.__name__:str(Path(module.__file__).resolve()) for module in modules}
assert all(installed in Path(location).parents for location in locations.values())
assert all(installed in module.SOURCE.parents for module in (core_owner,lowering,container,decoder,canonicalizer,packet_owner))
def forbidden(*args,**kwargs):
    raise AssertionError('installed composition entered retained Core policy or byte producer')
for module,name in [
    (program,'_primitive_structure'),(program,'_function_interfaces'),(program,'_verify_function'),
    (retained,'_ScalarA64'),(retained,'_lower_checked_scalar_a64'),
    (retained_android,'_lower_checked_scalar_a64'),
    (retained,'emit_macos_arm64_scalar_object'),(retained_android,'emit_android_arm64_scalar_object'),
    (retained,'write_macho_object'),(retained_android,'write_elf_object'),
    (old_encoding_api,'_lower_with_encoding'),(old_object_api,'_lower_with_encoding'),
    (old_encoding.NativeArm64Encoding,'encode'),(elf,'write_elf_object'),(macho,'write_macho_object'),
    (lowering,'scalar_lowering_packet'),(core_object,'scalar_lowering_packet'),
    (lower_object,'scalar_lowering_packet'),
]:
    setattr(module,name,forbidden)
selection=(producer.JSON_CORE_NATIVE_OWNER_PROFILE,sys.argv[4],sys.argv[5],sys.argv[6],sys.argv[7],
           sys.argv[2],sys.argv[3],sys.argv[10],sys.argv[11],sys.argv[12],sys.argv[13],sys.argv[14],sys.argv[15])
options={'lowering_manifest':sys.argv[4],'lowering_manifest_sha256':sys.argv[5],
         'container_manifest':sys.argv[6],'container_manifest_sha256':sys.argv[7],
         'core_admission_manifest':sys.argv[2],'core_admission_manifest_sha256':sys.argv[3],
         'json_decode_manifest':sys.argv[10],'json_decode_manifest_sha256':sys.argv[11],
         'json_canonical_manifest':sys.argv[12],'json_canonical_manifest_sha256':sys.argv[13],
         'packet_manifest':sys.argv[14],'packet_manifest_sha256':sys.argv[15]}
inputs=json.loads(Path(sys.argv[8]).read_bytes())
output_root=Path(sys.argv[9])
counts=Counter()
packet_entries=[]
last_core=None
original_packet=packet_owner.NativeArm64ScalarPacket.pack_core
original_core=core_owner.NativeCoreAdmission.admit
original_lower=lowering.NativeArm64ScalarLowering.lower_packet
original_wrap=container.NativeArm64ObjectContainer.wrap
original_decode=decoder.NativeJsonDecoder.decode
original_canonical=canonicalizer.NativeJsonCanonicalizer.canonicalize
def actual_decode(owner,raw,**options):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    counts['decode']+=1
    return original_decode(owner,raw,**options)
def actual_canonical(owner,raw,**options):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    counts['canonical']+=1
    return original_canonical(owner,raw,**options)
decoder.NativeJsonDecoder.decode=actual_decode
canonicalizer.NativeJsonCanonicalizer.canonicalize=actual_canonical
def actual_core(owner,raw):
    global last_core
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    counts['core']+=1
    result=original_core(owner,raw)
    last_core={'sha256':sha256(raw).hexdigest(),'bytes':len(raw)}
    return result
def actual_packet(owner,raw):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    assert last_core=={'sha256':sha256(raw).hexdigest(),'bytes':len(raw)}
    counts['packet']+=1
    row={'input_sha256':sha256(raw).hexdigest(),'input_bytes':len(raw),
         'image_sha256':owner.image_sha256,'source_sha256':owner.admitted_source_sha256,'completed':False}
    packet_entries.append(row)
    result=original_packet(owner,raw)
    row.update(output_sha256=sha256(result).hexdigest(),output_bytes=len(result),completed=True)
    return result
def actual_lower(owner,raw):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    assert packet_entries[-1]['completed']
    assert packet_entries[-1]['output_sha256']==sha256(raw).hexdigest()
    counts['lowering']+=1
    return original_lower(owner,raw)
def actual_wrap(owner,target,symbol,raw):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    counts['container']+=1
    return original_wrap(owner,target,symbol,raw)
core_owner.NativeCoreAdmission.admit=actual_core
packet_owner.NativeArm64ScalarPacket.pack_core=actual_packet
lowering.NativeArm64ScalarLowering.lower_packet=actual_lower
container.NativeArm64ObjectContainer.wrap=actual_wrap
rows=[]
for i,(target,expected) in enumerate(inputs['expected'].items()):
    with helpers.native_helpers_scope(core_arm64_object_owner=selection):
        owners=helpers.require_core_arm64_composition(selection)
        before=counts.copy()
        output=output_root/('installed-public-'+str(i)+'.o')
        record=candidate.build_arm64_scalar_object_with_native_core_json(
            inputs['document'],output,target=target,**options)
        assert sha256(output.read_bytes()).hexdigest()==expected==record['artifact_sha256']
        assert counts['core']>before['core']
        assert counts['packet']==before['packet']+1
        assert counts['lowering']==before['lowering']+1
        assert counts['container']==before['container']+1
        assert record['schema']==candidate.BUILD_SCHEMA
        assert counts['decode']==0 and counts['canonical']==0
        assert 'raw_core_intake_observation' not in record
        assert record['public_object_api_implies_raw_intake'] is False
        candidate.validate_retained_core_admission(record['core_admission_observation'],wire(inputs['document']),owners)
        assert record['core_admission_owner']=='HIA'
        assert record['core_admission_identity']==owners['core_admission_identity']
        assert record['packet_identity']==owners['packet_identity']
        assert record['packet_input_core_sha256']==record['core_sha256']==packet_entries[-1]['input_sha256']
        assert record['packet_input_bytes']==packet_entries[-1]['input_bytes']
        assert record['packet_sha256']==packet_entries[-1]['output_sha256']
        assert record['packet_bytes']==packet_entries[-1]['output_bytes']
        assert packet_entries[-1]['image_sha256']==owners['packet_identity']['image_sha256']
        assert packet_entries[-1]['source_sha256']==owners['packet_identity']['source_sha256']
        assert not record['target_execution_established'] and not record['whole_backend_self_hosted']
        rows.append(record)
mcp_rows=[]
for i,(target,expected) in enumerate(inputs['mcp_expected'].items()):
    target_profile=producer.MACOS_PROFILE if target=='arm64-apple-macos13' else producer.ANDROID_PROFILE
    with helpers.native_helpers_scope(core_arm64_object_owner=selection), producer.hosted_scalar_producer_scope(
            target_profile,owner_profile=producer.JSON_CORE_NATIVE_OWNER_PROFILE,**options):
        owners=helpers.require_core_arm64_composition(selection)
        service=agent_service.HIAAgentService(output_root/('installed-mcp-'+str(i)))
        try:
            calls=[]
            sequence=0
            def call(tool,arguments):
                response=service.call(tool,arguments)
                validate(response,service.tools[tool]['outputSchema'])
                calls.append({'tool':tool,'arguments':arguments,'response':response})
                assert response['status']=='completed',response
                return response['result']
            description=call('hia_describe',{'section':'manifest'})
            catalog_sha=description['catalog_sha256']
            def read(artifact):
                result=bytearray()
                cursor=None
                while True:
                    args={'catalog_sha256':catalog_sha,'artifact':artifact,'max_bytes':65536}
                    if cursor is not None:args['cursor']=cursor
                    page=call('hia_read',args)
                    assert page['artifact']==artifact
                    result.extend(page['content'].encode('utf-8') if page['encoding']=='utf8'
                                  else base64.b64decode(page['content'],validate=True))
                    cursor=page['next_cursor']
                    if cursor is None:break
                assert sha256(result).hexdigest()==artifact['sha256']
                return bytes(result)
            manifest=json.loads(read(description['manifest']))
            profiles=manifest['profiles']
            catalog_bytes=read(manifest['resources']['tool_catalog'])
            assert sha256(catalog_bytes).hexdigest()==catalog_sha
            assert len(json.loads(catalog_bytes)['tools'])==12
            example=json.loads(read(manifest['resources']['examples']))
            def arguments(**fields):
                global sequence
                sequence+=1
                return {'catalog_sha256':catalog_sha,'request_key':'installed-core-arm/'+str(sequence),**fields}
            def artifact(value):
                return call('hia_artifact',arguments(artifact_profile=profiles['artifact'],
                    source={'kind':'utf8','text':json.dumps(value)}))['artifact']
            context=call('hia_context',arguments(
                compiler_profile=profiles['compiler'],target_profile=profiles['target'],
                baseline_program=None,workload=artifact(example['workload']),
                objective=artifact(example['objective']),budget={
                    'max_candidates':2,'max_model_tokens':0,'max_total_wall_ms':30000,
                    'max_native_wall_ms':1000,'max_memory_bytes':'67108864',
                    'cost_policy':artifact(example['cost_policy'])}))['context']
            before=counts.copy()
            core=call('hia_candidate',arguments(context=context,change={
                'kind':'import','format':'core-json','source':artifact(example['core'])}))['candidate']
            admitted=call('hia_verify',arguments(context=context,candidate=core,base_program=None,
                validation_profile=profiles['validation'],subject={'kind':'core'},claims=['core_admission']))
            assert counts['core']>before['core']
            assert counts['packet']==before['packet']
            assert counts['lowering']==before['lowering'] and counts['container']==before['container']
            assert admitted['hosted_scalar_object_owner_profile']==producer.JSON_CORE_NATIVE_OWNER_PROFILE
            assert 'hosted_scalar_object_proof_profile' not in admitted
            admission_evidence=json.loads(read(admitted['checks'][0]['evidence_artifact']))
            assert admission_evidence['core_admission_owner']=='HIA'
            candidate.validate_retained_core_admission(admission_evidence['core_admission_observation'],read(core),owners)
            candidate.validate_retained_json_intake(
                admission_evidence['raw_core_intake_observation'],read(core),read(core),core,owners)
            assert counts['decode']>before['decode'] and counts['canonical']>before['canonical']
            emit_args=arguments(context=context,candidate=core,backend_profile=profiles['backend'],
                output_kind='object',codegen={'kind':'canonical','lowering_profile':profiles['lowering']},
                verification_receipts=[admitted['verification_receipt']])
            result=call('hia_emit',emit_args)
            data=read(result['native_artifact'])
            record=json.loads(read(result['build_receipt']))
            raw=record['native_build']['producer_receipt']
            assert result['codegen_backend']=='hia-native-arm64'
            assert result['hosted_scalar_object_owner_profile']==producer.JSON_CORE_NATIVE_OWNER_PROFILE
            assert not result['native_execution_observed'] and not result['linker_used']
            assert sha256(data).hexdigest()==expected==raw['artifact_sha256']
            assert record['schema']==producer.JSON_CORE_NATIVE_RECEIPT_SCHEMA
            assert record['native_build']['schema']==producer.JSON_CORE_NATIVE_BUILD_SCHEMA
            assert raw['schema']==candidate.BUILD_SCHEMA
            assert raw['core_admission_identity']==owners['core_admission_identity']
            candidate.validate_retained_core_admission(raw['core_admission_observation'],read(core),owners)
            candidate.validate_retained_json_intake(
                record['raw_core_intake_observation'],read(core),read(core),core,owners)
            for role in ('json_decode_identity','json_canonical_identity','packet_identity'):
                assert raw[role]==owners[role]
            assert raw['compiler_sha256']==owners['compiler_sha256']
            assert counts['packet']==before['packet']+1
            assert counts['lowering']==before['lowering']+1
            assert counts['container']==before['container']+1
            assert raw['packet_input_core_sha256']==raw['core_sha256']==sha256(read(core)).hexdigest()
            assert raw['packet_input_core_sha256']==packet_entries[-1]['input_sha256']
            assert raw['packet_input_bytes']==packet_entries[-1]['input_bytes']
            assert raw['packet_sha256']==packet_entries[-1]['output_sha256']
            assert raw['packet_bytes']==packet_entries[-1]['output_bytes']
            assert packet_entries[-1]['image_sha256']==owners['packet_identity']['image_sha256']
            assert packet_entries[-1]['source_sha256']==owners['packet_identity']['source_sha256']
            before_replay=counts.copy()
            original_build=producer.HostedScalarObjectProducer.build
            producer.HostedScalarObjectProducer.build=forbidden
            try:
                assert call('hia_emit',emit_args)==result
            finally:
                producer.HostedScalarObjectProducer.build=original_build
            assert counts['packet']==before_replay['packet']
            assert counts['lowering']==before_replay['lowering']
            assert counts['container']==before_replay['container']
            (output_root/('installed-mcp-'+str(i)+'.o')).write_bytes(data)
            (output_root/('installed-mcp-'+str(i)+'-calls.json')).write_text(json.dumps(calls,sort_keys=True))
            mcp_rows.append({'target':target,'result':result,'build_receipt':record,
                'core_admission_evidence':admission_evidence,
                'replay_core_revalidation_count':counts['core']-before_replay['core'],
                'replay_reemitted_object':False,'returned_original_observation':True})
        finally:
            service.close()
print(json.dumps({'status':'INSTALLED_CORE_JSON_ARM64_COMPOSITION_PASS','objects':rows,
    'mcp_objects':mcp_rows,'locations':locations,'actual_entry_counts':dict(counts),'packet_entries':packet_entries,
    'target_native_calls':0,'whole_backend_self_hosted':False},sort_keys=True))
'''
        child_path = case / "installed_composition.py"
        child_path.write_text(child)
        environment = {**os.environ, "PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}
        result = command([sys.executable, "-I", "-S", "-B", str(child_path), str(installed),
            str(self.core_manifest), self.core_pin, str(self.lowering_manifest), self.lowering_pin,
            str(self.container_manifest), self.container_pin, str(inputs), str(case),
            str(self.decode_manifest), self.decode_pin,
            str(self.canonical_manifest), self.canonical_pin,
            str(self.packet_manifest), self.packet_pin],
            "isolated-installed", env=environment)
        observed = json.loads(result.stdout)
        self.assertEqual(observed["status"], "INSTALLED_CORE_JSON_ARM64_COMPOSITION_PASS")
        self.assertEqual(len(observed["objects"]), 2)
        self.assertEqual(len(observed["mcp_objects"]), 2)
        self.assertGreater(observed["actual_entry_counts"]["core"], 0)
        self.assertEqual(observed["actual_entry_counts"]["packet"], 4)
        self.assertEqual(len(observed["packet_entries"]), 4)
        self.assertTrue(all(row["completed"] for row in observed["packet_entries"]))
        self.assertEqual(observed["actual_entry_counts"]["lowering"], 4)
        self.assertEqual(observed["actual_entry_counts"]["container"], 4)
        self.assertEqual(observed["target_native_calls"], 0)
        self.assertGreater(observed["actual_entry_counts"]["decode"], 0)
        self.assertGreater(observed["actual_entry_counts"]["canonical"], 0)
        # The installed wheel also runs the actual public one-request entry,
        # outside the checkout with isolated imports and all six fixed pins.
        self._run_one_request_worker(installed)
        self.write_record("installed-composition.json", {"scope": self.scope,
            "sdist_sha256": sha256(sdist.read_bytes()).hexdigest(),
            "wheel_sha256": sha256(wheel.read_bytes()).hexdigest(),
            "installed_child_sha256": sha256(child_path.read_bytes()).hexdigest(),
            "processes": records, "observed": observed})


if __name__ == "__main__":
    unittest.main()
