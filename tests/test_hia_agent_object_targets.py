"""Hosted ARM Agent routing source and object controls.

These controls execute the ordinary Python worker/service and the hosted object
emitters. They never load, link or invoke a generated target. Cached native
journal controls exercise its Python CACHE consumer with a controlled protocol
owner; they do not qualify an HIA journal image or an MCP transport.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import catalog, installation_manifest, validate
from hepta.hia_agent_object_target import (
    ANDROID, MACOS, HostedObjectTarget, TARGET_NAMES, hosted_object_target_scope,
    selected_hosted_object_target,
)
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, decode_data, digest, wire
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]
FRESH = ROOT / "examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta"
FRESH_SHA256 = "5d2a4740f61d881aa90e4cbbaea25cecb60281242da9ef50ab22c33cc91cab00"
# Actual immutable e81 hardware qualification objects, not regenerated expected
# values. This checks object compatibility, not new-head hardware execution.
OBJECTS = {
    MACOS: (534, "cb47300e5fef74fa084494a406399e12c206ca250d17d2a7203d67aa384fbe4c", b"\xcf\xfa\xed\xfe"),
    ANDROID: (872, "997937db914723c40e1d5bde39fdd40cc6889b27ace659fb681c0af2e0d727ad", b"\x7fELF"),
}


class CheckedClient(ToolClient):
    """Use the installed closed schema checker; no optional schema dependency."""
    def __init__(self, service):
        super().__init__(service.call, validate=False)

    def call(self, tool, arguments, *, expected_status="completed"):
        validate(arguments, self.tools[tool]["inputSchema"], "test.request")
        response = super().call(tool, arguments, expected_status=expected_status)
        validate(response, self.tools[tool]["outputSchema"], "test.response")
        return response


class AgentObjectTargetTests(unittest.TestCase):
    def setUp(self):
        selected = {key: value for key, value in os.environ.items()
                    if not key.startswith("HEPTA_")}
        self.environment = patch.dict(os.environ, selected, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.temporary = tempfile.TemporaryDirectory(
            prefix="hia-agent-object-", dir=Path(tempfile.gettempdir()).resolve())
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.sequence = 0

    @contextmanager
    def opened(self, target, state=None):
        self.sequence += 1
        state = self.root / ("state-" + str(self.sequence)) if state is None else state
        with hosted_object_target_scope(target):
            service = HIAAgentService(state)
            try:
                client = CheckedClient(service)
                session = Session(client, prefix=self._testMethodName + "/" + str(self.sequence))
                yield service, client, session
            finally:
                service.close()

    @contextmanager
    def no_execution(self):
        with ExitStack() as stack:
            for name in ("subprocess.Popen", "ctypes.CDLL",
                         "hepta.hia_program_native.emit_program_machine",
                         "hepta.hia_program_native.compile_program_machine",
                         "hepta.hia_agent_runner.run_native_batch"):
                stack.enter_context(patch(name, side_effect=AssertionError(
                    "object-only route entered a linker, loader, target or x86 emitter: " + name)))
            yield

    @staticmethod
    def workload():
        return {"schema": "hepta.hia.agent.workload.v1",
                "cases": [{"function": "hia_audit_transform", "arguments": [23],
                           "expected": {"status": "returned", "values": [(23 ^ 90) + 17]}}],
                "warmup_iterations": 0, "repetitions": 1}

    def candidate(self, session):
        raw = FRESH.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), FRESH_SHA256)
        session.freeze(self.workload())
        return session.import_program(raw.decode())

    @staticmethod
    def subject(session, built):
        return {"kind": "native_artifact", "backend_profile": session.backend,
                "native_artifact": built["native_artifact"],
                "build_receipt": built["build_receipt"]}

    @staticmethod
    def retained_rows(service):
        return {
            name: [tuple(row) for row in service.store.db.execute(
                "SELECT * FROM " + name + " ORDER BY rowid")]
            for name in ("requests", "costs")
        }

    def rejected(self, service, tool, arguments, code=None):
        response = service.call(tool, deepcopy(arguments))
        validate(response, service.tools[tool]["outputSchema"], "test.rejected")
        self.assertEqual(response["status"], "rejected", response)
        if code is not None:
            self.assertEqual(response["error"]["code"], code, response)
        return response

    def test_admin_selection_is_closed_and_restores_scope(self):
        self.assertEqual(TARGET_NAMES, (MACOS, ANDROID))
        self.assertIsNone(selected_hosted_object_target())
        for invalid in ("", "linux", "macos-arm64-scalar-object-hosted-v1", False, 1, {}):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                with hosted_object_target_scope(invalid):
                    self.fail("invalid selection entered")
        with hosted_object_target_scope(MACOS) as mac:
            self.assertIs(selected_hosted_object_target(), mac)
            with hosted_object_target_scope(ANDROID) as android:
                self.assertIs(selected_hosted_object_target(), android)
            self.assertIs(selected_hosted_object_target(), mac)
        self.assertIsNone(selected_hosted_object_target())

    def test_selfhost_and_any_selected_helper_are_rejected(self):
        with patch("hepta.hia_compiler_producer.selected_compiler_producer", return_value=object()):
            with self.assertRaises(ValueError):
                with hosted_object_target_scope(MACOS):
                    self.fail("selfhost selection entered")
        for name in ("HEPTA_HIA_AGENT_JOURNAL_MANIFEST", "HEPTA_HIA_SOURCE_BUILD_MANIFEST",
                     "HEPTA_HIA_WORKER_REPORT_MANIFEST", "HEPTA_HIA_TEST_UNKNOWN_MANIFEST"):
            with self.subTest(name=name), patch.dict(os.environ, {name: "/unopened-helper"}):
                with self.assertRaises(ValueError):
                    with hosted_object_target_scope(ANDROID):
                        self.fail("native selection entered")

    def test_actual_backend_identity_binds_selected_target_and_sources(self):
        default = installation_manifest()
        from hepta.hia_program_native import _implementation_hash
        self.assertEqual(default["backend_sha256"], _implementation_hash())
        seen = []
        for target in TARGET_NAMES:
            with hosted_object_target_scope(target) as selected:
                identities = installation_manifest()
                self.assertEqual(identities["worker_sha256"], default["worker_sha256"])
                self.assertEqual(identities["catalog_sha256"], default["catalog_sha256"])
                self.assertEqual(identities["backend_sha256"],
                                 selected.backend_identity(identities["worker_sha256"]))
                self.assertNotEqual(identities["backend_sha256"], default["backend_sha256"])
                self.assertNotEqual(selected.backend_identity("0" * 64), identities["backend_sha256"])
                seen.append(identities["backend_sha256"])
        self.assertNotEqual(*seen)

    def test_discovery_and_context_mark_target_hardware_unobserved(self):
        with self.no_execution():
            for target in TARGET_NAMES:
                with self.subTest(target=target), self.opened(target) as (service, client, session):
                    backend = session.read_json(service.profile_artifacts["backend"])
                    validation = session.read_json(service.profile_artifacts["validation"])
                    descriptor = validation["independent_native_refinement"]
                    self.assertEqual(backend["hosted_object_target"], target)
                    self.assertEqual(backend["target"], service.object_target.target)
                    self.assertEqual(backend["output_kinds"], ["object"])
                    self.assertEqual(backend["codegen_kinds"], ["canonical"])
                    self.assertFalse(backend["foreign_buffer_exports"])
                    self.assertFalse(backend["machine_plans"])
                    self.assertEqual(descriptor["status"], "unsupported")
                    self.assertFalse(descriptor["available"])
                    for forbidden in ("method", "limits", "artifact_profile", "output_kind", "proof_scope"):
                        self.assertNotIn(forbidden, descriptor)
                    examples = session.read_json(service.resources["verification_examples"])
                    self.assertEqual(examples["examples"]["emitted_native"]["arguments"]["claims"],
                                     ["encoding_check"])
                    frozen = session.freeze(self.workload())
                    context = session.read_json(frozen["manifest"])
                    self.assertEqual(context["hosted_object_target"], target)
                    self.assertEqual(context["target_observation"]["status"], "not_observed")
                    self.assertEqual(context["target_observation"]["target"], service.object_target.target)
                    self.assertTrue(context["target_observation"]["hosted_cross_emission"])
                    self.assertFalse(context["context_is_execution_authority"])
                    self.assertIn("build_host_observation", context)
                    self.assertNotIn("system", context["target_observation"])
                    self.assertNotIn("cpu_count", context["target_observation"])

    def test_actual_objects_match_retained_hardware_bytes_through_public_tools(self):
        with self.no_execution():
            for target in TARGET_NAMES:
                with self.subTest(target=target), self.opened(target) as (service, client, session):
                    candidate = self.candidate(session)
                    admitted = session.verify(candidate)
                    built = session.emit(candidate, kind="object",
                                         receipts=[admitted["verification_receipt"]])
                    data = session.read(built["native_artifact"], max_bytes=512)
                    size, expected, magic = OBJECTS[target]
                    self.assertEqual((len(data), sha256(data).hexdigest()), (size, expected))
                    self.assertTrue(data.startswith(magic))
                    self.assertEqual(built["target_profile"], session.profiles["target"])
                    self.assertEqual(built["backend_profile"], session.backend)
                    self.assertEqual(built["codegen_backend"], "hia-direct")
                    for name in ("llvm_codegen_used", "external_assembler_used", "linker_used",
                                 "native_execution_observed", "adopted"):
                        self.assertIs(built[name], False)
                    receipt = session.read_json(built["build_receipt"])
                    self.assertEqual(receipt["hosted_object_target"], target)
                    native = receipt["native_build"]
                    self.assertEqual(native["target"], service.object_target.target)
                    self.assertEqual(native["profile"], service.object_target.profile)
                    self.assertEqual(native["implementation_sha256"], service.identities["backend_sha256"])
                    self.assertEqual(native["commands"], [])
                    self.assertEqual(native["source_snapshot_sha256"],
                                     native["producer_receipt"]["source_snapshot_sha256"])
                    self.assertEqual(native["producer_receipt"]["artifact_sha256"], expected)
                    self.assertEqual(native["producer_receipt"]["artifact_bytes"], size)
                    self.assertEqual(session.read(native["object_artifact"]), data)

    def test_encoding_check_replays_only_the_selected_hosted_producer(self):
        with self.no_execution():
            for target in TARGET_NAMES:
                with self.subTest(target=target), self.opened(target) as (service, client, session):
                    candidate = self.candidate(session)
                    built = session.emit(candidate, kind="object")
                    verified = session.encoding(candidate, built)
                    check = verified["checks"][0]
                    self.assertEqual(check["claim"], "encoding_check")
                    self.assertEqual(check["status"], "proved")
                    self.assertEqual(check["checker"]["method"], "complete_native_rederivation")
                    self.assertIs(check["global_safety_proved"], False)
                    self.assertIs(check["execution_authority_granted"], False)
                    evidence = session.read_json(check["evidence_artifact"])
                    self.assertIs(evidence["bytes_equal"], True)
                    self.assertIs(evidence["object_identity_equal"], True)
                    self.assertEqual(evidence["native_build"]["hosted_object_target"], target)
                    session.emit(candidate, kind="object",
                                 receipts=[verified["verification_receipt"]])

    def test_native_refinement_is_strictly_unsupported_without_x86_checker(self):
        with self.no_execution():
            for target in TARGET_NAMES:
                with self.subTest(target=target), self.opened(target) as (service, client, session):
                    candidate = self.candidate(session)
                    built = session.emit(candidate, kind="object")
                    with ExitStack() as stack:
                        for name in ("validate_safe_core_artifact", "validate_selfhost_scalar_artifact",
                                     "_checker_source_identity", "_selfhost_scalar_checker_source_identity",
                                     "_solver_identity"):
                            stack.enter_context(patch("hepta.hia_safe_core." + name,
                                side_effect=AssertionError("unexpected x86 checker " + name)))
                        verified = session.verify(candidate, subject=self.subject(session, built),
                                                  claims=["lowering_refinement"])
                    check = verified["checks"][0]
                    self.assertEqual(check["status"], "unsupported")
                    self.assertEqual(check["checker"]["method"], "canonical_lowering_unsupported")
                    self.assertIs(check["checker"]["solver"], None)
                    self.assertIs(check["checker"]["auxiliary_checker_sha256"], None)
                    self.assertIs(check["execution_authority_granted"], False)
                    self.assertIs(check["global_safety_proved"], False)
                    evidence = session.read_json(check["evidence_artifact"])
                    self.assertEqual(evidence["hosted_object_target"], target)
                    self.assertEqual(evidence["target"], service.object_target.target)
                    self.assertEqual(evidence["context"], session.context)
                    self.assertEqual(evidence["target_profile"], session.profiles["target"])
                    self.assertEqual(evidence["backend_profile"], session.backend)
                    self.assertEqual(evidence["artifact_binding"]["candidate_core_sha256"],
                                     check["subject"]["candidate_core_sha256"])
                    self.assertEqual(evidence["artifact_binding"]["native_artifact"], built["native_artifact"])
                    self.assertEqual(evidence["artifact_binding"]["build_receipt"], built["build_receipt"])
                    self.assertEqual(evidence["artifact_binding"]["output_kind"], "object")
                    self.assertEqual(evidence["queries"], [])
                    self.assertIs(evidence["solver"], None)
                    self.assertIs(evidence["validation"], None)
                    original = next(row for row in reversed(client.records) if row["tool"] == "hia_verify")
                    rows = self.retained_rows(service)
                    self.assertEqual(service.call("hia_verify", original["arguments"]), original["response"])
                    self.assertEqual(self.retained_rows(service), rows)

    def test_unsupported_contract_rejects_status_method_and_binding_changes(self):
        from hepta.hia_proof_contract import _method, SAFE_CORE_METHOD
        with self.no_execution(), self.opened(MACOS) as (service, client, session):
            candidate = self.candidate(session)
            built = session.emit(candidate, kind="object")
            verified = session.verify(candidate, subject=self.subject(session, built),
                                      claims=["lowering_refinement"])
            check = verified["checks"][0]
            original = session.read_json(check["evidence_artifact"])
            self.assertEqual(_method("lowering_refinement", "unsupported", check["subject"], original),
                             "canonical_lowering_unsupported")
            for status in ("proved", "refuted", "unknown"):
                with self.subTest(status=status), self.assertRaises(AgentRejected):
                    _method("lowering_refinement", status, check["subject"], original)
            changes = (
                ("method", SAFE_CORE_METHOD), ("outcome", "proved"),
                ("hosted_object_target", ANDROID), ("target", "x86_64-linux-gnu"),
                ("profile", "wrong"), ("context", {"id": "wrong", "sha256": "0" * 64}),
                ("backend_profile", {"id": "wrong", "sha256": "0" * 64}),
                ("target_profile", {"id": "wrong", "sha256": "0" * 64}),
                ("solver", {}), ("validation", {}), ("queries", [{}]), ("queries", ()),
                ("reason", ""),
            )
            for field, value in changes:
                changed = deepcopy(original)
                changed[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(AgentRejected):
                    _method("lowering_refinement", "unsupported", check["subject"], changed)
            for field in ("candidate_core_sha256", "final_image_sha256", "object_sha256",
                          "build_receipt", "native_artifact", "object_artifact", "output_kind"):
                changed = deepcopy(original)
                changed["artifact_binding"][field] = "wrong"
                with self.subTest(binding=field), self.assertRaises(AgentRejected):
                    _method("lowering_refinement", "unsupported", check["subject"], changed)
            with self.assertRaises(AgentRejected):
                service._check_native_refinement_evidence(
                    {"method": SAFE_CORE_METHOD}, check["subject"], session.context,
                    service._program(candidate))

    def test_shared_and_plan_emission_refuse_before_builder(self):
        with self.no_execution(), self.opened(ANDROID) as (service, client, session):
            candidate = self.candidate(session)
            unused = session.artifact({"schema": "unusable-plan"})
            with patch.object(HostedObjectTarget, "build", side_effect=AssertionError("builder entered")):
                for kind, codegen in (
                    ("shared", {"kind": "canonical", "lowering_profile": session.profiles["lowering"]}),
                    ("object", {"kind": "agent_plan", "plan_profile": session.profiles["plan"],
                                "plan": unused, "verification_receipt": unused}),
                ):
                    args = session.arguments(candidate=candidate, backend_profile=session.backend,
                        output_kind=kind, codegen=codegen, verification_receipts=[])
                    self.rejected(service, "hia_emit", args, "E_HIA_OBJECT_TARGET")

    def test_lowering_inspection_and_machine_plan_verify_refuse_x86(self):
        with self.no_execution(), self.opened(MACOS) as (service, client, session):
            candidate = self.candidate(session)
            unused = session.artifact({"schema": "unusable-plan"})
            with patch("hepta.hia_program_native.validate_block_layout_plan",
                       side_effect=AssertionError("x86 planner entered")):
                self.rejected(service, "hia_inspect",
                    session.arguments(mutable=False, program=candidate, view="lowering"),
                    "E_HIA_OBJECT_TARGET")
                self.rejected(service, "hia_verify", session.arguments(candidate=candidate,
                    base_program=None, validation_profile=session.profiles["validation"],
                    subject={"kind": "agent_machine_plan", "backend_profile": session.backend,
                             "plan_profile": session.profiles["plan"], "plan": unused},
                    claims=["lowering_refinement"]), "E_HIA_OBJECT_TARGET")

    def test_foreign_buffer_context_refuses_before_admission(self):
        with self.no_execution(), self.opened(ANDROID) as (service, client, session):
            session.freeze(self.workload())
            args = deepcopy(next(row["arguments"] for row in reversed(client.records)
                                 if row["tool"] == "hia_context"))
            workload = {"schema": "hepta.hia.agent.workload.v2",
                "foreign_buffer_exports": [{"function": "buffer_entry", "max_buffer_bytes": 16}],
                "cases": [{"function": "buffer_entry", "arguments": [{"bytes_hex": "00"}]}],
                "warmup_iterations": 0, "repetitions": 1}
            args.update(request_key=session.key("foreign"), workload=session.artifact(workload))
            before = service.store.db.execute("SELECT COUNT(*) FROM contexts").fetchone()[0]
            self.rejected(service, "hia_context", args, "E_HIA_OBJECT_TARGET")
            self.assertEqual(service.store.db.execute("SELECT COUNT(*) FROM contexts").fetchone()[0], before)

    def test_lifecycle_and_consumer_entrypoints_refuse_before_effects(self):
        with self.no_execution(), self.opened(MACOS) as (service, client, session):
            candidate = self.candidate(session)
            built = session.emit(candidate, kind="object")
            admitted = session.verify(candidate)
            receipts = [admitted["verification_receipt"]]
            operations = [
                ("hia_evaluate", session.arguments(baseline_artifact=built["native_artifact"],
                    candidate_artifact=built["native_artifact"], build_receipt=built["build_receipt"],
                    verification_receipts=receipts)),
                ("hia_adopt", session.arguments(target_slot="object-only", expected_current={
                    "generation": "0", "epoch": "0"}, candidate_artifact=built["native_artifact"],
                    evaluation_receipt=built["build_receipt"], verification_receipts=receipts)),
                ("hia_rollback", session.arguments(target_slot="object-only", expected_current={
                    "generation": "0", "epoch": "0"}, retained_generation="0", reason="no authority")),
            ]
            before = {name: list(map(tuple, service.store.db.execute("SELECT * FROM " + name)))
                      for name in ("slots", "versions", "leases")}
            for tool, args in operations:
                validate(args, service.tools[tool]["inputSchema"])
                self.rejected(service, tool, args, "E_HIA_OBJECT_TARGET")
            for call in (lambda: service.acquire_slot("object-only"),
                         lambda: service.invoke_lease({}, "hia_audit_transform", [23])):
                with self.assertRaises(AgentRejected) as caught:
                    call()
                self.assertEqual(caught.exception.code, "E_HIA_OBJECT_TARGET")
            for name, rows in before.items():
                self.assertEqual(list(map(tuple, service.store.db.execute("SELECT * FROM " + name))), rows)

    def test_build_receipt_rejects_target_profile_source_and_type_confusion(self):
        with self.no_execution(), self.opened(ANDROID) as (service, client, session):
            candidate = self.candidate(session)
            built = session.emit(candidate, kind="object")
            original = session.read_json(built["build_receipt"])
            changes = [
                (("hosted_object_target",), MACOS),
                (("native_build", "hosted_object_target"), MACOS),
                (("native_build", "target"), "arm64-apple-macos13"),
                (("native_build", "profile"), "wrong"),
                (("native_build", "source_snapshot_sha256"), "0" * 64),
                (("native_build", "producer_receipt", "artifact_bytes"), True),
                (("native_build", "producer_receipt", "source_files_stable"), 1),
                (("native_build", "producer_receipt", "profile"), "wrong"),
                (("native_build", "producer_receipt", "target"), "wrong"),
                (("native_build", "producer_receipt", "source_snapshot_sha256"), "0" * 64),
            ]
            for path, value in changes:
                forged = deepcopy(original)
                cursor = forged
                for key in path[:-1]:
                    cursor = cursor[key]
                cursor[path[-1]] = value
                ref = service.store.json(forged, "build-receipt")
                with self.subTest(path=path), self.assertRaises(ValueError):
                    service._build_inputs(ref, session.context, built["native_artifact"])

    def _replay_setup(self, target, state):
        with self.opened(target, state) as (service, client, session):
            candidate = self.candidate(session)
            session.verify(candidate)
            if target is not None:
                session.emit(candidate, kind="object")
            records = [deepcopy(row) for row in client.records
                       if row["tool"] in {"hia_context", "hia_candidate", "hia_verify", "hia_emit"}]
            self.assertTrue(records)
            return records, self.retained_rows(service)

    def test_same_target_completed_replay_is_read_only(self):
        state = self.root / "same-arm"
        records, rows = self._replay_setup(MACOS, state)
        with self.no_execution(), self.opened(MACOS, state) as (service, client, session):
            with patch.object(HostedObjectTarget, "build", side_effect=AssertionError("replay emitted")):
                before = self.retained_rows(service)
                for record in records:
                    self.assertEqual(service.call(record["tool"], record["arguments"]), record["response"])
                self.assertEqual(self.retained_rows(service), before)

    def _cross_target_replay(self, original, selected):
        state = self.root / "changed-target"
        with self.no_execution():
            records, _ = self._replay_setup(original, state)
            with self.opened(selected, state) as (service, client, session):
                before = self.retained_rows(service)
                with patch.object(HostedObjectTarget, "build", side_effect=AssertionError("replay emitted")):
                    for record in records:
                        self.rejected(service, record["tool"], record["arguments"], "E_HIA_CONTEXT_STALE")
                self.assertEqual(self.retained_rows(service), before)

    def test_arm_to_other_arm_completed_replay_refuses_without_writes(self):
        self._cross_target_replay(MACOS, ANDROID)

    def test_arm_to_default_completed_replay_refuses_without_writes(self):
        self._cross_target_replay(ANDROID, None)

    def test_default_to_arm_completed_replay_refuses_without_writes(self):
        self._cross_target_replay(None, MACOS)

    def test_default_to_default_completed_replay_preserves_existing_results(self):
        state = self.root / "same-default"
        with self.no_execution():
            records, _ = self._replay_setup(None, state)
            with self.opened(None, state) as (service, client, session):
                before = self.retained_rows(service)
                for record in records:
                    self.assertEqual(service.call(record["tool"], record["arguments"]), record["response"])
                self.assertEqual(self.retained_rows(service), before)

    def test_same_service_source_drift_refuses_cached_arm_context_without_writes(self):
        with self.no_execution(), self.opened(MACOS) as (service, client, session):
            session.freeze(self.workload())
            record = next(row for row in reversed(client.records) if row["tool"] == "hia_context")
            before = self.retained_rows(service)
            changed = {**service.identities, "worker_sha256": "0" * 64}
            with patch("hepta.hia_agent_service.installation_manifest", return_value=changed):
                self.rejected(service, "hia_context", record["arguments"], "E_HIA_IMPLEMENTATION_STALE")
            self.assertEqual(self.retained_rows(service), before)
            self.assertEqual(service.call("hia_context", record["arguments"]), record["response"])

    def _native_cache_observation(self, original_target, selected_target):
        """Exercise the real CACHE consumer, without executing a journal image."""
        from hepta.hia_agent_journal_native import (
            CACHE, FINAL, LOOKUP, REPLAY, Instruction, call_with_native_journal,
        )
        state = self.root / "native-cache"
        with self.no_execution(), self.opened(original_target, state) as (service, client, session):
            session.freeze(self.workload())
            record = deepcopy(next(row for row in reversed(client.records) if row["tool"] == "hia_context"))
            key = digest({"tool": "hia_context", "key": record["arguments"]["request_key"]})
            original = dict(service.store.db.execute(
                "SELECT * FROM requests WHERE key=?", (key,)).fetchone())
        finish_calls = []

        class ReplayOwner:
            def __init__(owner):
                owner.key = key
                owner.request_id = record["response"]["request_id"]
                owner.request_digest = original["digest"]

            def prepare(owner, raw, tags):
                if digest(decode_data(raw)) != original["digest"]:
                    raise AssertionError("controlled original request differs")
                return Instruction(LOOKUP)

            def lookup(owner, previous):
                if dict(previous) != original:
                    raise AssertionError("controlled durable row differs")
                return Instruction(CACHE)

            def cached(owner, raw):
                if raw != original["response"]:
                    raise AssertionError("controlled exact response differs")
                return Instruction(REPLAY), decode_data(raw)

            def finish(owner, response):
                finish_calls.append(deepcopy(response))
                return Instruction(FINAL)

        with self.no_execution(), self.opened(selected_target, state) as (service, client, session):
            before = self.retained_rows(service)
            with patch("hepta.hia_agent_journal_native.installed_agent_journal",
                       return_value=SimpleNamespace(session=ReplayOwner)):
                result = call_with_native_journal(service, "hia_context", record["arguments"],
                                                  "/unopened-controlled-journal")
            self.assertEqual(finish_calls, [None])
            self.assertEqual(self.retained_rows(service), before)
            validate(result, service.tools["hia_context"]["outputSchema"])
            if original_target == selected_target:
                self.assertEqual(result, record["response"])
            else:
                self.assertEqual(result["status"], "rejected")
                self.assertEqual(result["error"]["code"], "E_HIA_CONTEXT_STALE")

    def test_native_cache_arm_to_default_refuses_with_none_ack_and_no_writes(self):
        self._native_cache_observation(MACOS, None)

    def test_native_cache_default_to_default_keeps_existing_none_ack(self):
        self._native_cache_observation(None, None)

    def test_midservice_target_switch_and_new_helper_selection_refuse(self):
        with self.no_execution(), self.opened(MACOS) as (service, client, session):
            with hosted_object_target_scope(ANDROID):
                self.rejected(service, "hia_describe", {"section": "manifest"}, "E_HIA_PROFILE")
            with patch.dict(os.environ, {"HEPTA_HIA_AGENT_JOURNAL_MANIFEST": "/never-opened"}):
                self.rejected(service, "hia_describe", {"section": "manifest"})
            response = service.call("hia_describe", {"section": "manifest"})
            self.assertEqual(response["status"], "completed")

    def test_agent_request_cannot_select_administrator_target(self):
        with self.no_execution(), self.opened(MACOS) as (service, client, session):
            self.rejected(service, "hia_describe",
                          {"section": "manifest", "hosted_object_target": ANDROID}, "E_HIA_SCHEMA")
            session.freeze(self.workload())
            args = deepcopy(next(row["arguments"] for row in reversed(client.records)
                                 if row["tool"] == "hia_context"))
            args.update(request_key=session.key("caller-selector"), hosted_object_target=ANDROID)
            self.rejected(service, "hia_context", args, "E_HIA_SCHEMA")

    def test_postbuild_deadline_refuses_native_artifact_publication(self):
        with self.no_execution(), self.opened(ANDROID) as (service, client, session):
            candidate = self.candidate(session)
            put = service.store.put
            def expire_after_object(data, kind, metadata=None):
                ref = put(data, kind, metadata)
                if kind == "build-object":
                    service.store.db.execute("UPDATE contexts SET created_ns='0' WHERE id=?",
                                             (session.context["id"],))
                return ref
            before = service.store.db.execute("SELECT COUNT(*) FROM artifacts WHERE kind='native'").fetchone()[0]
            with patch.object(service.store, "put", side_effect=expire_after_object):
                args = session.arguments(candidate=candidate, backend_profile=session.backend,
                    output_kind="object", codegen={"kind": "canonical",
                    "lowering_profile": session.profiles["lowering"]}, verification_receipts=[])
                self.rejected(service, "hia_emit", args, "E_HIA_BUDGET")
            self.assertEqual(service.store.db.execute(
                "SELECT COUNT(*) FROM artifacts WHERE kind='native'").fetchone()[0], before)

    def test_default_linux_profiles_and_backend_algorithm_are_preserved(self):
        from hepta.hia_program_native import TARGET, PROFILE, _implementation_hash
        with self.no_execution(), self.opened(None) as (service, client, session):
            backend = session.read_json(service.profile_artifacts["backend"])
            target = session.read_json(service.profile_artifacts["target"])
            self.assertEqual((backend["profile"], backend["target"], target["triple"]),
                             (PROFILE, TARGET, TARGET))
            self.assertEqual(service.identities["backend_sha256"], _implementation_hash())
            self.assertNotIn("hosted_object_target", backend)
            self.assertEqual(len(client.tools), 11)
            self.assertEqual(session.catalog_sha256, sha256(
                (ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()).hexdigest())

    def test_real_python_worker_reports_selected_backend_identity(self):
        for target in TARGET_NAMES:
            with self.subTest(target=target), hosted_object_target_scope(target):
                identities = installation_manifest()
                state = self.root / ("worker-" + target)
                envelope = {"schema": "hia-agent-worker-request-v1",
                    "tool": "hia_describe", "arguments": {"section": "backend"},
                    "profile_sha256": "a" * 64, "catalog_sha256": identities["catalog_sha256"]}
                envelope["request_sha256"] = digest(envelope)
                command = [sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                    "--hosted-object-target", target, "--state-root", str(state),
                    "--request-json-stdin", "--expected-worker-sha256", identities["worker_sha256"],
                    "--expected-backend-sha256", identities["backend_sha256"],
                    "--expected-catalog-sha256", identities["catalog_sha256"]]
                result = subprocess.run(command, input=wire(envelope), cwd=ROOT,
                                        capture_output=True, timeout=30, check=False)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                self.assertEqual(result.stderr, b"")
                report = json.loads(result.stdout)
                self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
                self.assertEqual(report["worker_sha256"], identities["worker_sha256"])
                self.assertEqual(report["request_sha256"], envelope["request_sha256"])
                self.assertIs(report["complete"], True)
                self.assertEqual(report["response"]["status"], "completed")
                raw_catalog, _ = catalog()
                tool = next(item for item in raw_catalog["tools"] if item["name"] == "hia_describe")
                validate(report["response"], tool["outputSchema"])

    def test_worker_rejects_every_conflicting_option_before_state_creation(self):
        options = ("--native-helpers-manifest", "--expected-native-helpers-sha256",
                   "--selfhost-compiler-manifest", "--selfhost-compiler-sha256",
                   "--selfhost-delivery-profile", "--selfhost-linker", "--selfhost-linker-sha256")
        for number, option in enumerate(options):
            for empty in (False, True):
                with self.subTest(option=option, empty=empty):
                    state = self.root / ("conflict-" + str(number) + "-" + str(empty))
                    command = [sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                               "--hosted-object-target", MACOS, "--state-root", str(state),
                               "--request-json-stdin", option, "" if empty else "unopened"]
                    result = subprocess.run(command, input=b"", cwd=ROOT,
                                            capture_output=True, timeout=30, check=False)
                    self.assertEqual(result.returncode, 2, result.stderr.decode())
                    self.assertIn(b"cannot be combined", result.stderr)
                    self.assertEqual(result.stdout, b"")
                    self.assertFalse(state.exists())

    def test_canonical_lowering_is_unsupported_for_arm_without_machine_checker(self):
        with self.no_execution(), self.opened(ANDROID) as (service, client, session):
            candidate = self.candidate(session)
            result = session.verify(candidate, subject={
                "kind": "canonical_lowering", "backend_profile": session.backend,
                "lowering_profile": session.profiles["lowering"]}, claims=["lowering_refinement"])
            check = result["checks"][0]
            self.assertEqual(check["status"], "unsupported")
            self.assertEqual(check["checker"]["method"], "canonical_lowering_unsupported")
            self.assertIs(check["checker"]["solver"], None)
            self.assertIs(check["checker"]["auxiliary_checker_sha256"], None)
            self.assertIs(check["execution_authority_granted"], False)


if __name__ == "__main__":
    unittest.main()
