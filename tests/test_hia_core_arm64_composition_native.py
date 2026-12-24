"""Actual three-owner composition through public API and ordinary worker.

Every successful entry below uses the selected ctypes native function. The
existing Python Core policy and retained byte owners are forbidden where
their replacement is under observation. No ARM target code is executed.
"""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack, contextmanager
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
import threading
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_core_admission_native as core_owner
from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_core_native as candidate
from hepta import hia_arm64_scalar_native_lowering as previous
from hepta import hia_program as core_policy
from hepta import hia_hosted_scalar_producer as producer
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_program import verify_program
from tests.test_hia_arm64_scalar import scalar_document
from tests.test_hia_arm64_scalar_lowering_native import TARGETS, forbid_retained
from tests.test_hia_arm64_object_container_native import hosted_object

COLD = "HEPTA_HIA_CORE_ARM64_COMPOSITION_COLD_REPORT"
EVIDENCE = "HEPTA_HIA_CORE_ARM64_COMPOSITION_FIXTURE_EVIDENCE"
PROFILE = producer.CORE_NATIVE_OWNER_PROFILE
ROOT = Path(__file__).resolve().parents[1]


def forbid_hosted_core():
    stack = ExitStack()
    for name in ("_primitive_structure", "_function_interfaces", "_verify_function"):
        stack.enter_context(patch.object(
            core_policy, name, side_effect=AssertionError("hosted Core policy entered: " + name)))
    return stack


class CoreArm64CompositionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold = os.environ.get(COLD)
        if not cold:
            raise unittest.SkipTest("requires a matching-source cold report for all three owners")
        evidence = os.environ.get(EVIDENCE)
        if evidence:
            cls.folder = Path(evidence).resolve()
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-core-arm64-native-")
            cls.addClassCleanup(cls.temporary.cleanup)
            cls.folder = Path(cls.temporary.name)
        from tools.build_hia_core_admission import build as build_core
        from tools.build_hia_arm64_scalar_lowering import build as build_lowering
        from tools.build_hia_arm64_object_container import build as build_container
        report = json.loads(Path(cold).read_bytes())
        nested = json.loads(Path(report["nested_report"]).read_bytes())
        compiler = Path(nested["generations"][-1]["produced_image"])
        cls.core_manifest = build_core(cls.folder / "qualified-core-admission", compiler, Path(cold))
        cls.lowering_manifest = build_lowering(cls.folder / "qualified-lowering", compiler, Path(cold))
        cls.container_manifest = build_container(cls.folder / "qualified-container", compiler, Path(cold))
        cls.core_pin = sha256(cls.core_manifest.read_bytes()).hexdigest()
        cls.lowering_pin = sha256(cls.lowering_manifest.read_bytes()).hexdigest()
        cls.container_pin = sha256(cls.container_manifest.read_bytes()).hexdigest()
        cls.owner_fields = (PROFILE, str(cls.lowering_manifest), cls.lowering_pin,
                            str(cls.container_manifest), cls.container_pin,
                            str(cls.core_manifest), cls.core_pin)
        with helpers.native_helpers_scope(core_arm64_object_owner=cls.owner_fields):
            cls.core_selection = core_owner.CoreAdmissionSelection(str(cls.core_manifest), cls.core_pin)
            cls.lowering_selection = lowering.Arm64ScalarLoweringSelection(
                str(cls.lowering_manifest), cls.lowering_pin)
            cls.container_selection = container.Arm64ObjectContainerSelection(
                str(cls.container_manifest), cls.container_pin)
            cls.owners = helpers.require_core_arm64_composition(cls.owner_fields)
            for selected, attribute, native_type in (
                (cls.core_selection, "admission", core_owner.NativeCoreAdmission),
                (cls.lowering_selection, "lowering", lowering.NativeArm64ScalarLowering),
                (cls.container_selection, "container", container.NativeArm64ObjectContainer),
            ):
                image = getattr(selected, attribute)
                if type(image) is not native_type or not isinstance(image._entry, ctypes._CFuncPtr):
                    raise AssertionError("the selected component is not its actual native image")
            if set(cls.owners) != {"core_admission_identity", "lowering_identity",
                                  "container_identity", "compiler_sha256"}:
                raise AssertionError("the complete three-owner identity is required")
        cls.scope = "MATCHING_SOURCE_COLD_THREE_OWNER_COMPOSITION"
        cls.write_record("selection.json", {
            "scope": cls.scope, "owner_profile": PROFILE, **cls.owners,
            "cold_report_sha256": sha256(Path(cold).read_bytes()).hexdigest(),
            "compiler_sha256": sha256(compiler.read_bytes()).hexdigest(),
            "host_native_image": "linux-x86_64-lp64", "target_native_calls": 0,
            "whole_backend_self_hosted": False, "arm_machine_refinement_proved": False})

    @classmethod
    def write_record(cls, name, value):
        (cls.folder / name).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")

    def options(self, target):
        return {"target": target,
                "lowering_manifest": str(self.lowering_manifest), "lowering_manifest_sha256": self.lowering_pin,
                "container_manifest": str(self.container_manifest), "container_manifest_sha256": self.container_pin,
                "core_admission_manifest": str(self.core_manifest), "core_admission_manifest_sha256": self.core_pin}

    def assert_observation(self, observation, canonical):
        self.assertEqual(candidate.validate_retained_core_admission(
            observation, canonical, self.owners), observation)
        self.assertIs(observation["native_entry_completed"], True)
        self.assertEqual(observation["return_status"], 0)
        self.assertEqual(observation["canonical_core_sha256"], sha256(canonical).hexdigest())
        self.assertEqual(observation["canonical_bytes"], len(canonical))
        for role in ("core_admission_identity", "lowering_identity", "container_identity"):
            self.assertEqual(observation["owner_binding"][role], self.owners[role])

    @contextmanager
    def observe_entries(self):
        calls, admissions = Counter(), []
        core_call = core_owner.NativeCoreAdmission.admit
        lower_call = lowering.NativeArm64ScalarLowering.lower_packet
        wrap_call = container.NativeArm64ObjectContainer.wrap
        def actual_core(owner, raw):
            self.assertIsInstance(owner._entry, ctypes._CFuncPtr)
            calls["core"] += 1
            row = {"input_sha256": sha256(raw).hexdigest(), "bytes": len(raw),
                   "source_sha256": owner.admitted_source_sha256, "image_sha256": owner.image_sha256}
            admissions.append(row)
            try:
                result = core_call(owner, raw)
            except BaseException as error:
                row.update(status="refused", exception=type(error).__name__)
                raise
            row["status"] = "admitted"
            return result
        def actual_lower(owner, raw):
            self.assertIsInstance(owner._entry, ctypes._CFuncPtr)
            calls["lowering"] += 1
            return lower_call(owner, raw)
        def actual_wrap(owner, target, symbol, raw):
            self.assertIsInstance(owner._entry, ctypes._CFuncPtr)
            calls["container"] += 1
            return wrap_call(owner, target, symbol, raw)
        with (patch.object(core_owner.NativeCoreAdmission, "admit", actual_core),
              patch.object(lowering.NativeArm64ScalarLowering, "lower_packet", actual_lower),
              patch.object(container.NativeArm64ObjectContainer, "wrap", actual_wrap)):
            yield calls, admissions

    def test_native_counted_proof_inputs_use_fresh_ordinary_admissions(self):
        from tools import hia_native_counted_admission as bridge
        from tools.qualify_hia_counted_call_cfg import CASES
        from tools.qualify_hia_observed_complete import SCALAR_RETURN_CASE
        records = []
        with self.observe_entries() as (calls, admissions):
            for path in (*CASES, SCALAR_RETURN_CASE):
                raw = path.read_bytes()
                trace, observed = bridge.capture(raw, self.owner_fields)
                self.assert_observation(observed["native_admission_observation"],
                                        trace["resource_trace"]["canonical_core_text"].encode())
                self.assertEqual(observed["raw_core_text"].encode(), raw)
                self.assertTrue(observed["proof_input_binding"]["exact_original_and_canonical_bytes_equal"])
                self.assertFalse(observed["kernel_checked"])
                self.assertFalse(observed["native_checker_general_refinement_proved"])
                self.assertFalse(observed["receipt_authorizes_execution"])
                records.append(observed)
        self.assertEqual(calls, Counter(core=3))
        self.assertTrue(all(row["status"] == "admitted" for row in admissions))
        self.assertEqual(len({row["native_admission_observation"]["observation_scope"]
                              for row in records}), 3)
        self.assertFalse(helpers.native_helpers_scope_active())
        self.write_record("native-counted-proof-inputs.json", {"cases": records,
            "actual_native_core_entries": 3, "lowering_or_container_entries": 0,
            "kernel_qualification_still_required": True})

    def test_native_counted_refusal_cannot_enter_reference_preparation(self):
        from tools import hia_native_counted_admission as bridge
        bad = scalar_document()
        bad["functions"][0]["blocks"][0]["term"] = {"op": "ret", "values": ["missing"]}
        with self.observe_entries() as (calls, admissions), patch.object(
                bridge.counted, "capture", side_effect=AssertionError("reference fallback")) as prepare:
            with self.assertRaises(core_policy.HIAProgramRejected):
                bridge.capture(wire(bad), self.owner_fields)
        prepare.assert_not_called()
        self.assertEqual(calls, Counter(core=1))
        self.assertEqual(admissions[0]["status"], "refused")
        self.assertFalse(helpers.native_helpers_scope_active())

    @contextmanager
    def selected_mcp(self, label, target, *, proof_enabled=False, version=2):
        from hepta.hia_agent_service import HIAAgentService
        from tools.hia_agent_native_qualification import Session, ToolClient
        profile = producer.MACOS_PROFILE if target == TARGETS[0] else producer.ANDROID_PROFILE
        options = self.options(target)
        del options["target"]
        selected = PROFILE
        if version == 1:
            options.pop("core_admission_manifest")
            options.pop("core_admission_manifest_sha256")
            selected = producer.NATIVE_OWNER_PROFILE
            scope = helpers.native_helpers_scope(
                arm64_object_owner=(selected, *self.owner_fields[1:5]))
        else:
            scope = helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields)
        visits = getattr(self, "_visits", {})
        visits[label] = visits.get(label, 0) + 1
        self._visits = visits
        with scope, producer.hosted_scalar_producer_scope(
                profile, owner_profile=selected,
                proof_profile=producer.PROOF_PROFILE if proof_enabled else None, **options):
            service = HIAAgentService(self.folder / label)
            client = ToolClient(service.call)
            try:
                yield service, Session(client, prefix=label)
            finally:
                self.write_record(label + "-calls-" + str(visits[label]) + ".json", client.records)
                service.close()

    def prepare_mcp(self, session):
        example = session.read_json(session.manifest["resources"]["examples"])
        session.freeze(example["workload"], objective=example["objective"],
                       budget={"max_total_wall_ms": 60000})
        program = session.import_program(example["core"])
        admitted = session.verify(program)
        self.assertEqual([row["claim"] for row in admitted["checks"]], ["core_admission"])
        self.assertEqual([row["status"] for row in admitted["checks"]], ["proved"])
        self.assertFalse(admitted["checks"][0]["global_safety_proved"])
        self.assertFalse(admitted["checks"][0]["execution_authority_granted"])
        return program, admitted

    def test_actual_three_owners_publish_six_objects_and_keep_v1_refusal(self):
        inputs = [(typ, scalar_document(typ, count=2, operations=4)) for typ in ("u8", "u32", "u64")]
        expected = {(typ, target): hosted_object(verify_program(doc), target)
                    for typ, doc in inputs for target in TARGETS}
        observations = []
        with self.observe_entries() as (calls, admissions):
            with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
                  forbid_hosted_core(), forbid_retained()):
                self.assertEqual(calls, {}, "mapping three owners must not claim an entry")
                for typ, document in inputs:
                    (self.folder / ("public-" + typ + "-core.json")).write_bytes(wire(document))
                    for index, target in enumerate(TARGETS):
                        before = calls.copy()
                        output = self.folder / ("public-" + typ + "-" + str(index) + ".o")
                        record = candidate.build_arm64_scalar_object_with_native_core(
                            document, output, **self.options(target))
                        canonical = wire(document)
                        actual = output.read_bytes()
                        self.assertEqual(actual, expected[typ, target].object_bytes)
                        self.assertEqual(record["text_sha256"], sha256(expected[typ, target].text_bytes).hexdigest())
                        self.assertGreater(calls["core"], before["core"])
                        self.assertEqual(calls["lowering"], before["lowering"] + 1)
                        self.assertEqual(calls["container"], before["container"] + 1)
                        self.assert_observation(record["core_admission_observation"], canonical)
                        self.assertEqual(record["schema"], candidate.BUILD_SCHEMA)
                        self.assertEqual(record["profile"], PROFILE)
                        self.assertEqual(record["core_admission_identity"], self.owners["core_admission_identity"])
                        self.assertFalse(record["target_execution_established"])
                        self.assertFalse(record["backend_refinement_proved"])
                        observations.append(record)
                before = calls.copy()
                with self.assertRaisesRegex(ValueError, "does not accept the native Core ARM64 composition"):
                    previous.build_arm64_scalar_object_with_native_lowering(
                        None, self.folder / "must-not-exist.o", target=TARGETS[0],
                        lowering_manifest=str(self.lowering_manifest), lowering_manifest_sha256=self.lowering_pin,
                        container_manifest=str(self.container_manifest), container_manifest_sha256=self.container_pin)
                self.assertEqual(calls, before)
                self.assertFalse((self.folder / "must-not-exist.o").exists())
        self.write_record("actual-public-three-owner-objects.json", {
            "scope": self.scope, "observations": observations,
            "actual_entry_counts": dict(calls), "actual_core_entries": admissions,
            "target_native_calls": 0})

    def test_actual_core_refusal_and_different_input_cannot_reuse_success(self):
        document = scalar_document("u8", count=2, operations=4)
        canonical = wire(document)
        changed = deepcopy(document)
        changed["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] ^= 1
        bad = deepcopy(document)
        bad["functions"][0]["blocks"][0]["term"]["values"] = ["undefined_value"]
        with (self.observe_entries() as (calls, admissions),
              helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
              forbid_hosted_core(), forbid_retained()):
            checkpoint = helpers.begin_core_arm64_admission()
            checked = verify_program(document)
            first = helpers.core_arm64_admission_observation(checked.canonical_bytes, checkpoint)
            self.assert_observation(first, canonical)
            after_success = helpers.begin_core_arm64_admission()
            with self.assertRaisesRegex(ValueError, "successful current"):
                helpers.core_arm64_admission_observation(canonical, after_success)
            with self.assertRaises(core_policy.HIAProgramRejected):
                verify_program(bad)
            self.assertIsNone(helpers._CORE_ARM64_BINDING._last_admission)
            with self.assertRaisesRegex(ValueError, "successful current"):
                helpers.core_arm64_admission_observation(canonical, checkpoint)
            changed_checkpoint = helpers.begin_core_arm64_admission()
            changed_core = verify_program(changed)
            with self.assertRaisesRegex(ValueError, "differs from this input"):
                helpers.core_arm64_admission_observation(canonical, changed_checkpoint)
            current = helpers.core_arm64_admission_observation(changed_core.canonical_bytes, changed_checkpoint)
            self.assert_observation(current, changed_core.canonical_bytes)
            self.assertNotEqual(current["canonical_core_sha256"], first["canonical_core_sha256"])
            self.assertEqual(calls["lowering"], 0)
            self.assertEqual(calls["container"], 0)
            with self.assertRaises(ValueError):
                candidate.build_arm64_scalar_object_with_native_core(
                    bad, self.folder / "invalid-core.o", **self.options(TARGETS[1]))
            self.assertFalse((self.folder / "invalid-core.o").exists())
        self.assertGreaterEqual(sum(row["status"] == "refused" for row in admissions), 2)
        self.write_record("actual-core-entry-refusals.json", {
            "scope": self.scope, "first": first, "current": current,
            "actual_entries": admissions, "counts": dict(calls),
            "previous_success_reused": False, "target_native_calls": 0})

    def test_actual_scope_keeps_thread_reentry_scheduler_and_other_image_refusals(self):
        from hepta.hia_agent_identity_native import installed_agent_identity
        checks = []
        with helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields):
            self.assertEqual(helpers.native_helpers_identity(), {})
            self.assertEqual(helpers.require_core_arm64_composition(), self.owners)
            with self.assertRaisesRegex(ValueError, "already belongs"):
                with helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields):
                    self.fail("nested composition entered")
            failures = []
            def other_thread():
                try:
                    helpers.require_core_arm64_composition()
                except ValueError as error:
                    failures.append(str(error))
            thread = threading.Thread(target=other_thread)
            thread.start()
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
            self.assertEqual(len(failures), 1)
            self.assertIn("original process and thread", failures[0])
            with patch("hepta.hia_json_preflight_native._load_manifest",
                       side_effect=AssertionError("unregistered image reached general loader")):
                with self.assertRaisesRegex(ValueError, "outside the pinned"):
                    installed_agent_identity(str(self.core_manifest))
            with self.assertRaisesRegex(ValueError, "outside the pinned"):
                helpers.check_native_scheduling_scope()
            with self.assertRaisesRegex(ValueError, "outside the pinned"):
                helpers.pinned_bundle(str(self.core_manifest), core_owner.SCHEMA, core_owner.NativeCoreAdmission)
            checks += ["thread", "reentry", "scheduling", "unregistered-image", "bundle"]
        with helpers.native_helpers_scope():
            with self.assertRaisesRegex(ValueError, "outside the pinned"):
                core_owner.installed_core_admission(str(self.core_manifest))
        self.assertEqual(helpers.native_helpers_identity(), {})
        self.assertIsNone(helpers._CORE_ARM64_BINDING)
        self.write_record("actual-three-owner-scope-refusals.json", {
            "scope": self.scope, "checks": checks, "old_scope_identity": {},
            "default_image_refusal_preserved": True, "target_native_calls": 0})

    def test_current_owner_files_and_three_compiler_pairing_are_rechecked(self):
        observations = []
        for role_index, role in enumerate(("lowering", "container", "core")):
            original = (self.lowering_manifest, self.container_manifest, self.core_manifest)[role_index]
            copied = self.folder / ("drift-" + role + ".json")
            record = json.loads(original.read_bytes())
            # Relocation changes the base of a relative image_path. Preserve the
            # actual original image while giving the copied manifest its own pin.
            record["image_path"] = str((original.parent / record["image_path"]).resolve(strict=True))
            copied.write_bytes(wire(record))
            copied.chmod(0o600)
            fields = list(self.owner_fields)
            fields[1 + role_index * 2] = str(copied)
            fields[2 + role_index * 2] = sha256(copied.read_bytes()).hexdigest()
            old = copied.read_bytes()
            entered = False
            with self.observe_entries() as (calls, admissions):
                with self.assertRaisesRegex(ValueError, "manifest changed"):
                    with helpers.native_helpers_scope(core_arm64_object_owner=tuple(fields)):
                        entered = True
                        checkpoint = helpers.begin_core_arm64_admission()
                        checked = verify_program(scalar_document("u8"))
                        copied.write_bytes(old + b"\n")
                        with self.assertRaisesRegex(ValueError, "manifest changed"):
                            helpers.core_arm64_admission_observation(checked.canonical_bytes, checkpoint)
                self.assertTrue(entered)
                self.assertEqual(calls["lowering"], 0)
                self.assertEqual(calls["container"], 0)
            observations.append({"role": role, "original_sha256": sha256(old).hexdigest(),
                                 "changed_sha256": sha256(copied.read_bytes()).hexdigest(),
                                 "actual_core_entries_before_drift": admissions})
        for role_index, role in enumerate(("lowering", "container", "core")):
            original = (self.lowering_manifest, self.container_manifest, self.core_manifest)[role_index]
            record = json.loads(original.read_bytes())
            record["compiler_sha256"] = "0" * 64 if record["compiler_sha256"] != "0" * 64 else "1" * 64
            copied = self.folder / ("compiler-mismatch-" + role + ".json")
            copied.write_bytes(wire(record))
            copied.chmod(0o600)
            fields = list(self.owner_fields)
            fields[1 + role_index * 2] = str(copied)
            fields[2 + role_index * 2] = sha256(copied.read_bytes()).hexdigest()
            with self.observe_entries() as (calls, _):
                with patch("hepta.hia_json_preflight_native._load_manifest",
                           side_effect=AssertionError("cross-compiler selection mapped an image")):
                    with self.assertRaisesRegex(ValueError, "same compiler SHA256"):
                        with helpers.native_helpers_scope(core_arm64_object_owner=tuple(fields)):
                            self.fail("cross-compiler composition entered")
                self.assertEqual(calls, {})
        self.write_record("actual-owner-custody-refusals.json", {
            "scope": self.scope, "observations": observations,
            "cross_compiler_refused_before_mapping_and_entry": True})

    def test_ordinary_mcp_current_core_and_durable_replay_keep_original_observations(self):
        observations, replay_core_entries = [], []
        with self.observe_entries() as (calls, admissions), forbid_hosted_core(), forbid_retained():
            for index, target in enumerate(TARGETS):
                label = "composed-mcp-" + str(index)
                with self.selected_mcp(label, target) as (service, session):
                    guide = session.manifest["cold_start"]
                    self.assertIn(
                        "read native_arm64_owner_guide and retain all three selected native owner identities and their common compiler SHA256",
                        guide)
                    self.assertIn(
                        "Core admission invokes the selected HIA Core owner for exact canonical input; it does not invoke lower_packet or wrap and does not prove machine code",
                        guide)
                    self.assertNotIn(
                        "Core-admission results identify the selected owner but do not invoke it or prove machine code",
                        guide)
                    before = calls.copy()
                    program, admitted = self.prepare_mcp(session)
                    self.assertGreater(calls["core"], before["core"])
                    self.assertEqual(calls["lowering"], before["lowering"])
                    self.assertEqual(calls["container"], before["container"])
                    self.assertEqual(admitted["hosted_scalar_object_owner_profile"], PROFILE)
                    self.assertNotIn("hosted_scalar_object_proof_profile", admitted)
                    evidence = session.read_json(admitted["checks"][0]["evidence_artifact"])
                    canonical = session.read(program)
                    self.assertEqual(evidence["core_admission_owner"], "HIA")
                    self.assert_observation(evidence["core_admission_observation"], canonical)
                    # Retained evidence is consumed through the real service,
                    # independently of the observation that a later recheck makes.
                    original_record, _ = service.store.get_json(
                        admitted["verification_receipt"], kind="verification-receipt")
                    for field, value in (("invocation", True),
                            ("canonical_core_sha256", "0" * 64),
                            ("native_entry_completed", False), ("owner_binding", {})):
                        invalid_evidence = deepcopy(evidence)
                        invalid_evidence["core_admission_observation"][field] = value
                        invalid_record = deepcopy(original_record)
                        invalid_record["checks"][0]["evidence_artifact"] = service.store.json(
                            invalid_evidence, "verification-evidence")
                        invalid_ref = service.store.json(invalid_record, "verification-receipt")
                        with self.subTest(target=target, retained_observation_field=field):
                            with self.assertRaises((AgentRejected, ValueError)):
                                service._verification(invalid_ref, session.context, program)
                    self.assertEqual(session.read_json(admitted["verification_receipt"]), original_record)
                    self.assertEqual(calls["lowering"], before["lowering"])
                    self.assertEqual(calls["container"], before["container"])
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
                    self.assertEqual(backend["producer"]["schema"], producer.CORE_NATIVE_IDENTITY_SCHEMA)
                    self.assertEqual(backend["producer"]["core_admission_identity"], self.owners["core_admission_identity"])
                    self.assertFalse(backend["whole_backend_self_hosted"])
                    arguments = session.arguments(candidate=program, backend_profile=session.backend,
                        output_kind="object",
                        codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                        verification_receipts=[admitted["verification_receipt"]])
                    first = session.client.call("hia_emit", arguments)
                    result = first["result"]
                    self.assertEqual(result["codegen_backend"], compiler["backend"])
                    data = session.read(result["native_artifact"])
                    record = session.read_json(result["build_receipt"])
                    self.assertEqual(record["schema"], producer.CORE_NATIVE_RECEIPT_SCHEMA)
                    self.assertEqual(record["native_build"]["schema"], producer.CORE_NATIVE_BUILD_SCHEMA)
                    actual = record["native_build"]["producer_receipt"]
                    self.assertEqual(actual["schema"], candidate.BUILD_SCHEMA)
                    self.assertEqual(actual["core_admission_identity"], self.owners["core_admission_identity"])
                    self.assert_observation(actual["core_admission_observation"], canonical)
                    self.assertNotEqual(actual["core_admission_observation"]["invocation"],
                                        evidence["core_admission_observation"]["invocation"])
                    self.assertEqual(actual["artifact_sha256"], sha256(data).hexdigest())
                    self.assertEqual(calls["lowering"], before["lowering"] + 1)
                    self.assertEqual(calls["container"], before["container"] + 1)
                    before_replay = calls.copy()
                    self.assertEqual(session.client.call("hia_emit", arguments), first)
                    self.assertEqual(calls["lowering"], before_replay["lowering"])
                    self.assertEqual(calls["container"], before_replay["container"])
                    replay_core_entries.append(calls["core"] - before_replay["core"])
                    replay_before_restart = calls.copy()
                    observations.append({"target": target, "core_admission_evidence": evidence,
                        "response": first, "build_receipt": record, "object_sha256": sha256(data).hexdigest(),
                        "first_actual_entry_counts": dict(before_replay)})
                with self.selected_mcp(label, target) as (service, _):
                    self.assertEqual(service.call("hia_emit", arguments), first)
                    self.assertEqual(calls["lowering"], replay_before_restart["lowering"])
                    self.assertEqual(calls["container"], replay_before_restart["container"])
                    replay_core_entries.append(calls["core"] - replay_before_restart["core"])
        self.assertEqual(calls["lowering"], 2)
        self.assertEqual(calls["container"], 2)
        self.write_record("actual-composed-mcp-observations.json", {
            "scope": self.scope, "observations": observations, "actual_entry_counts": dict(calls),
            "actual_core_entries": admissions, "replay_invoked_byte_entry": False,
            "replay_core_revalidation_counts": replay_core_entries,
            "replay_returns_original_observation": True,
            "target_native_calls": 0, "machine_proof_claimed": False})

    def test_actual_one_request_worker_uses_all_three_owners_and_original_replay(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_hosted_scalar_producer import (
            CORE_NATIVE_OWNER_PROFILE, MACOS_PROFILE, ANDROID_PROFILE,
            CORE_NATIVE_RECEIPT_SCHEMA, CORE_NATIVE_BUILD_SCHEMA,
        )
        from tools.hia_agent_native_qualification import Session, ToolClient
        observations = []
        for index, target in enumerate(TARGETS):
            label = "actual-native-owner-worker-" + str(index)
            folder = self.folder / label
            folder.mkdir()
            state = folder / "state"
            flags = ["--hosted-scalar-object-profile",
                     MACOS_PROFILE if target == TARGETS[0] else ANDROID_PROFILE,
                     "--hosted-scalar-object-owner-profile", CORE_NATIVE_OWNER_PROFILE,
                     "--hosted-scalar-object-lowering-manifest", str(self.lowering_manifest),
                     "--hosted-scalar-object-lowering-manifest-sha256", self.lowering_pin,
                     "--hosted-scalar-object-container-manifest", str(self.container_manifest),
                     "--hosted-scalar-object-container-manifest-sha256", self.container_pin,
                     "--hosted-scalar-object-core-admission-manifest", str(self.core_manifest),
                     "--hosted-scalar-object-core-admission-manifest-sha256", self.core_pin]
            commands = []

            def worker(request=None):
                arguments = ["--installation-manifest"] if request is None else [
                    "--state-root", str(state), "--request-json-stdin",
                    "--expected-worker-sha256", identities["worker_sha256"],
                    "--expected-backend-sha256", identities["backend_sha256"],
                    "--expected-catalog-sha256", identities["catalog_sha256"]]
                command = [sys.executable, "-B", "-m", "hepta.hia_agent_worker", *arguments, *flags]
                visit = len(commands)
                if request is not None:
                    (folder / (str(visit) + ".request.json")).write_bytes(wire(request))
                try:
                    result = subprocess.run(command, input=b"" if request is None else wire(request),
                        cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=20)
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
                self.assertEqual(admitted["hosted_scalar_object_owner_profile"], CORE_NATIVE_OWNER_PROFILE)
                self.assertEqual(admitted["target_triple"], target)
                self.assertNotIn("hosted_scalar_object_proof_profile", admitted)
                admission_evidence = session.read_json(admitted["checks"][0]["evidence_artifact"])
                canonical = session.read(program)
                self.assertEqual(admission_evidence["core_admission_owner"], "HIA")
                self.assert_observation(admission_evidence["core_admission_observation"], canonical)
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
                self.assertEqual(emitted["hosted_scalar_object_owner_profile"], CORE_NATIVE_OWNER_PROFILE)
                self.assertEqual(emitted["target_triple"], target)
                self.assertEqual(emitted["object_format"], "MACHO64" if index == 0 else "ELF64")
                self.assertFalse(emitted["linker_used"])
                self.assertFalse(emitted["native_execution_observed"])
                self.assertEqual(record["schema"], CORE_NATIVE_RECEIPT_SCHEMA)
                self.assertEqual(record["native_build"]["schema"], CORE_NATIVE_BUILD_SCHEMA)
                raw = record["native_build"]["producer_receipt"]
                self.assertEqual(raw["schema"], "hepta.hia.arm64-scalar-native-lowering-object-build.v2")
                self.assertEqual(raw["artifact_sha256"], sha256(data).hexdigest())
                self.assertEqual(raw["core_sha256"], verify_program(document).sha256)
                self.assertEqual(raw["text_sha256"], sha256(expected.text_bytes).hexdigest())
                self.assertEqual(raw["core_admission_identity"], self.owners["core_admission_identity"])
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
        self.write_record("actual-one-request-worker-three-owners.json", {
            "scope": self.scope, "observations": observations,
            "actual_worker_processes": True, "mocked_worker_success": False, "returned_original_core_observation": True,
            "target_native_calls": 0, "machine_proof_claimed": False})


    def test_actual_supplied_object_proof_binds_three_owners_and_original_admission(self):
        from hepta import hia_arm64_object_proof as proof
        from hepta.hia_hosted_scalar_producer import HostedScalarObjectProducer, CORE_NATIVE_OWNER_PROFILE
        observations = []
        for index, target in enumerate(TARGETS):
            label = "mcp-native-owner-proof-" + str(index)
            with forbid_hosted_core(), forbid_retained(), self.selected_mcp(label, target, proof_enabled=True) as (service, session):
                program, admitted = self.prepare_mcp(session)
                emitted = session.emit(program, receipts=[admitted["verification_receipt"]], kind="object")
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
                self.assertEqual(response["result"]["hosted_scalar_object_owner_profile"], CORE_NATIVE_OWNER_PROFILE)
                self.assertEqual(response["result"]["target_triple"], target)
                self.assertFalse(check["global_safety_proved"])
                self.assertFalse(check["execution_authority_granted"])
                binding = evidence["artifact_binding"]
                retained = session.read_json(emitted["build_receipt"])["native_build"]["producer_receipt"]
                self.assertEqual(binding["core_admission_identity"], self.owners["core_admission_identity"])
                self.assertEqual(binding["original_core_admission_observation"], retained["core_admission_observation"])
                self.assert_observation(binding["original_core_admission_observation"], session.read(program))
                self.assertEqual(binding["hosted_scalar_object_owner_profile"], CORE_NATIVE_OWNER_PROFILE)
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
                observations.append({"target": target, "response": response, "evidence": evidence})
        self.write_record("mcp-three-owner-proof.json", {"scope": self.scope,
            "observations": observations, "fresh_owned_proofs": 2, "original_queries": 10,
            "proof_reemitted_object": False, "replay_reran_owner": False,
            "target_native_calls": 0})


    def test_v1_history_cannot_replay_as_a_v2_admission_or_object(self):
        target, label = TARGETS[1], "version-isolation-state"
        with self.selected_mcp(label, target, version=1) as (service, session):
            self.assertIn(
                "Core-admission results identify the selected owner but do not invoke it or prove machine code",
                session.manifest["cold_start"])
            program, admitted = self.prepare_mcp(session)
            arguments = session.arguments(candidate=program, backend_profile=session.backend,
                output_kind="object", codegen={"kind": "canonical",
                "lowering_profile": session.profiles["lowering"]},
                verification_receipts=[admitted["verification_receipt"]])
            original = session.client.call("hia_emit", arguments)
            old_binding = service.identities
            old_bytes = session.read(original["result"]["build_receipt"])
        with self.observe_entries() as (calls, admissions), self.selected_mcp(label, target) as (service, _):
            self.assertNotEqual(service.identities["backend_sha256"], old_binding["backend_sha256"])
            # Service discovery admits its own example before this request.
            # The old request key must cause no additional semantic or byte entry.
            initialization_calls = calls.copy()
            initialization_admissions = list(admissions)
            self.assertEqual(initialization_calls["lowering"], 0)
            self.assertEqual(initialization_calls["container"], 0)
            refused = service.call("hia_emit", arguments)
            self.assertEqual(refused["status"], "rejected")
            self.assertEqual(refused["error"]["code"], "E_HIA_REQUEST_CONFLICT")
            self.assertEqual(calls, initialization_calls)
            self.assertEqual(admissions, initialization_admissions)
            current_bytes, _ = service.store.get(original["result"]["build_receipt"])
            self.assertEqual(current_bytes, old_bytes)
        with self.selected_mcp(label, target, version=1) as (service, _):
            self.assertEqual(service.call("hia_emit", arguments), original)
        self.write_record("actual-version-isolation.json", {
            "scope": self.scope, "original_v1_response": original, "v2_refusal": refused,
            "original_receipt_sha256": sha256(old_bytes).hexdigest(),
            "v2_service_initialization_entry_counts": dict(initialization_calls),
            "v2_service_initialization_admissions": initialization_admissions,
            "v2_invoked_entry_for_old_key": False, "original_history_unchanged": True})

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
            for module in (core_owner, lowering, container):
                relative = module.SOURCE.relative_to(ROOT).as_posix()
                item = archive.extractfile(prefix + "/" + relative)
                self.assertIsNotNone(item)
                with item:
                    self.assertEqual(item.read(), module.SOURCE.read_bytes())
            item = archive.extractfile(prefix + "/hepta/hia_arm64_scalar_core_native.py")
            self.assertIsNotNone(item)
            with item:
                self.assertEqual(item.read(), (ROOT / "hepta/hia_arm64_scalar_core_native.py").read_bytes())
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
from hepta import hia_arm64_scalar_core_native as candidate
from hepta import hia_program as program
from hepta import hia_native_helpers as helpers
from hepta import hia_hosted_scalar_producer as producer
from hepta import hia_agent_service as agent_service
from hepta import hia_arm64_scalar as retained
from hepta import hia_android_arm64_scalar as retained_android
from hepta import hia_arm64_scalar_native as old_encoding_api
from hepta import hia_arm64_scalar_native_object as old_object_api
from hepta import hia_arm64_encoding_native as old_encoding
from hepta import hia_machine_aarch64_elf as elf
from hepta import hia_machine_aarch64_macho as macho
from hepta.hia_agent_contract import validate
from hepta.hia_agent_store import wire
modules=(core_owner,lowering,container,candidate,program,helpers,producer,agent_service,
         retained,retained_android,old_encoding_api,old_object_api,old_encoding,elf,macho)
locations={module.__name__:str(Path(module.__file__).resolve()) for module in modules}
assert all(installed in Path(location).parents for location in locations.values())
assert all(installed in module.SOURCE.parents for module in (core_owner,lowering,container))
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
]:
    setattr(module,name,forbidden)
selection=(producer.CORE_NATIVE_OWNER_PROFILE,sys.argv[4],sys.argv[5],sys.argv[6],sys.argv[7],
           sys.argv[2],sys.argv[3])
options={'lowering_manifest':sys.argv[4],'lowering_manifest_sha256':sys.argv[5],
         'container_manifest':sys.argv[6],'container_manifest_sha256':sys.argv[7],
         'core_admission_manifest':sys.argv[2],'core_admission_manifest_sha256':sys.argv[3]}
inputs=json.loads(Path(sys.argv[8]).read_bytes())
output_root=Path(sys.argv[9])
counts=Counter()
original_core=core_owner.NativeCoreAdmission.admit
original_lower=lowering.NativeArm64ScalarLowering.lower_packet
original_wrap=container.NativeArm64ObjectContainer.wrap
def actual_core(owner,raw):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    counts['core']+=1
    return original_core(owner,raw)
def actual_lower(owner,raw):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    counts['lowering']+=1
    return original_lower(owner,raw)
def actual_wrap(owner,target,symbol,raw):
    assert isinstance(owner._entry,ctypes._CFuncPtr)
    counts['container']+=1
    return original_wrap(owner,target,symbol,raw)
core_owner.NativeCoreAdmission.admit=actual_core
lowering.NativeArm64ScalarLowering.lower_packet=actual_lower
container.NativeArm64ObjectContainer.wrap=actual_wrap
rows=[]
for i,(target,expected) in enumerate(inputs['expected'].items()):
    with helpers.native_helpers_scope(core_arm64_object_owner=selection):
        owners=helpers.require_core_arm64_composition(selection)
        before=counts.copy()
        output=output_root/('installed-public-'+str(i)+'.o')
        record=candidate.build_arm64_scalar_object_with_native_core(
            inputs['document'],output,target=target,**options)
        assert sha256(output.read_bytes()).hexdigest()==expected==record['artifact_sha256']
        assert counts['core']>before['core']
        assert counts['lowering']==before['lowering']+1
        assert counts['container']==before['container']+1
        assert record['schema']==candidate.BUILD_SCHEMA
        candidate.validate_retained_core_admission(record['core_admission_observation'],wire(inputs['document']),owners)
        assert record['core_admission_owner']=='HIA'
        assert record['core_admission_identity']==owners['core_admission_identity']
        assert not record['target_execution_established'] and not record['whole_backend_self_hosted']
        rows.append(record)
mcp_rows=[]
for i,(target,expected) in enumerate(inputs['mcp_expected'].items()):
    target_profile=producer.MACOS_PROFILE if target=='arm64-apple-macos13' else producer.ANDROID_PROFILE
    with helpers.native_helpers_scope(core_arm64_object_owner=selection), producer.hosted_scalar_producer_scope(
            target_profile,owner_profile=producer.CORE_NATIVE_OWNER_PROFILE,**options):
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
            assert counts['lowering']==before['lowering'] and counts['container']==before['container']
            assert admitted['hosted_scalar_object_owner_profile']==producer.CORE_NATIVE_OWNER_PROFILE
            assert 'hosted_scalar_object_proof_profile' not in admitted
            admission_evidence=json.loads(read(admitted['checks'][0]['evidence_artifact']))
            assert admission_evidence['core_admission_owner']=='HIA'
            candidate.validate_retained_core_admission(admission_evidence['core_admission_observation'],read(core),owners)
            emit_args=arguments(context=context,candidate=core,backend_profile=profiles['backend'],
                output_kind='object',codegen={'kind':'canonical','lowering_profile':profiles['lowering']},
                verification_receipts=[admitted['verification_receipt']])
            result=call('hia_emit',emit_args)
            data=read(result['native_artifact'])
            record=json.loads(read(result['build_receipt']))
            raw=record['native_build']['producer_receipt']
            assert result['codegen_backend']=='hia-native-arm64'
            assert result['hosted_scalar_object_owner_profile']==producer.CORE_NATIVE_OWNER_PROFILE
            assert not result['native_execution_observed'] and not result['linker_used']
            assert sha256(data).hexdigest()==expected==raw['artifact_sha256']
            assert record['schema']==producer.CORE_NATIVE_RECEIPT_SCHEMA
            assert record['native_build']['schema']==producer.CORE_NATIVE_BUILD_SCHEMA
            assert raw['schema']==candidate.BUILD_SCHEMA
            assert raw['core_admission_identity']==owners['core_admission_identity']
            candidate.validate_retained_core_admission(raw['core_admission_observation'],read(core),owners)
            assert raw['compiler_sha256']==owners['compiler_sha256']
            before_replay=counts.copy()
            original_build=producer.HostedScalarObjectProducer.build
            producer.HostedScalarObjectProducer.build=forbidden
            try:
                assert call('hia_emit',emit_args)==result
            finally:
                producer.HostedScalarObjectProducer.build=original_build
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
print(json.dumps({'status':'INSTALLED_CORE_ARM64_COMPOSITION_PASS','objects':rows,
    'mcp_objects':mcp_rows,'locations':locations,'actual_entry_counts':dict(counts),
    'target_native_calls':0,'whole_backend_self_hosted':False},sort_keys=True))
'''
        child_path = case / "installed_composition.py"
        child_path.write_text(child)
        environment = {**os.environ, "PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}
        result = command([sys.executable, "-I", "-S", "-B", str(child_path), str(installed),
            str(self.core_manifest), self.core_pin, str(self.lowering_manifest), self.lowering_pin,
            str(self.container_manifest), self.container_pin, str(inputs), str(case)],
            "isolated-installed", env=environment)
        observed = json.loads(result.stdout)
        self.assertEqual(observed["status"], "INSTALLED_CORE_ARM64_COMPOSITION_PASS")
        self.assertEqual(len(observed["objects"]), 2)
        self.assertEqual(len(observed["mcp_objects"]), 2)
        self.assertGreater(observed["actual_entry_counts"]["core"], 0)
        self.assertEqual(observed["actual_entry_counts"]["lowering"], 4)
        self.assertEqual(observed["actual_entry_counts"]["container"], 4)
        self.assertEqual(observed["target_native_calls"], 0)
        self.write_record("installed-composition.json", {"scope": self.scope,
            "sdist_sha256": sha256(sdist.read_bytes()).hexdigest(),
            "wheel_sha256": sha256(wheel.read_bytes()).hexdigest(),
            "installed_child_sha256": sha256(child_path.read_bytes()).hexdigest(),
            "processes": records, "observed": observed})


if __name__ == "__main__":
    unittest.main()
