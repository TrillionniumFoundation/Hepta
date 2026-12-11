"""Actual selfhost object -> pinned GNU ld -> independently called shared image.

Compiler fixtures are explicitly development unless a separate matching source
cold report is supplied. Finite calls do not qualify service evaluation/adoption
or establish universal compiler refinement.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_compiler_producer import compiler_producer_scope
from hepta.hia_program import verify_program
from hepta.hia_selfhost_link import SHARED_SCALAR_LINK_V1, admit_shared_scalar
from tools.hia_agent_native_qualification import (Session, ToolClient, add_program,
    branch_program, exhaustive_u8_workload)

ROOT = Path(__file__).resolve().parents[1]


def scalar_program():
    document = add_program()
    document["schema"] = "hepta.hia.program.v8"
    return document


class SharedScalarConfigurationTests(unittest.TestCase):
    def test_delivery_flags_require_a_complete_explicit_compiler_selection(self):
        with tempfile.TemporaryDirectory(prefix="hia-shared-config-") as temporary:
            state = Path(temporary) / "state"
            fields = {"--selfhost-delivery-profile": SHARED_SCALAR_LINK_V1,
                      "--selfhost-linker": "/usr/bin/ld", "--selfhost-linker-sha256": "0" * 64}
            variants = [[key, value] for key, value in fields.items()]
            variants.append([part for pair in fields.items() for part in pair])
            for selection in variants:
                with self.subTest(selection=selection):
                    result = subprocess.run([sys.executable, "-B", "-E", "-s", "-m",
                        "hepta.hia_agent_worker", "--installation-manifest", "--state-root", str(state),
                        *selection], cwd=ROOT, capture_output=True, timeout=20)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(b"must be selected together with a compiler", result.stderr)
                    self.assertEqual(result.stdout, b"")
                    self.assertFalse(state.exists())

    def test_profile_admits_pure_acyclic_v8_and_refuses_other_language_scope(self):
        self.assertEqual(admit_shared_scalar(verify_program(scalar_program())), ("transform",))
        branch = branch_program()
        branch["schema"] = "hepta.hia.program.v8"
        self.assertEqual(admit_shared_scalar(verify_program(branch)), ("select_value",))
        variants = [add_program()]
        two = scalar_program()
        extra = deepcopy(two["functions"][0])
        extra["name"] = "second"
        two["functions"].append(extra)
        variants.append(two)
        checked = scalar_program()
        checked["functions"][0]["effects"] = ["trap"]
        checked["functions"][0]["blocks"][0]["ops"][-1]["op"] = "int.add.checked"
        variants.append(checked)
        loop = scalar_program()
        function = loop["functions"][0]
        function["blocks"][0]["ops"] = []
        function["blocks"][0]["term"] = {"op": "jump", "target": "again", "args": ["x"]}
        function["blocks"].append({"id": "again", "params": [{"name": "value", "type": "u8"}],
            "ops": [], "term": {"op": "jump", "target": "again", "args": ["value"]}})
        variants.append(loop)
        for index, document in enumerate(variants):
            with self.subTest(index=index), self.assertRaises(AgentRejected) as caught:
                admit_shared_scalar(verify_program(document))
            self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_SHARED_PROFILE")


class AgentSelfhostSharedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_program_selfhost import SelfhostBuildNativeTests
        class CompilerFixture(SelfhostBuildNativeTests):
            pass
        CompilerFixture.setUpClass()
        cls.addClassCleanup(CompilerFixture.doClassCleanups)
        cls.fixture = CompilerFixture

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-selfhost-shared-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest = self.root / "compiler-manifest.json"
        shutil.copyfile(self.fixture.executable, self.root / self.fixture.executable.name)
        self.manifest.write_bytes(wire(self.fixture.manifest_value) + b"\n")
        self.pin = sha256(self.manifest.read_bytes()).hexdigest()
        self.linker = Path(shutil.which("ld")).resolve(strict=True)
        self.linker_pin = sha256(self.linker.read_bytes()).hexdigest()
        scope = compiler_producer_scope(self.manifest, self.pin,
            delivery_profile=SHARED_SCALAR_LINK_V1, linker=self.linker, linker_sha256=self.linker_pin)
        self.producer = scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)
        self.state = self.root / "state"
        self.service = HIAAgentService(self.state)
        self.addCleanup(lambda: self.service.close())
        self.client = ToolClient(self.service.call)
        self.session = Session(self.client, prefix=self._testMethodName)

    def prepare(self, document=None, workload=None):
        self.session.freeze(workload or exhaustive_u8_workload())
        candidate = self.session.import_program(document or scalar_program())
        checked = self.session.verify(candidate)
        self.assertEqual(checked["checks"][0]["status"], "proved")
        return candidate, checked["verification_receipt"]

    def emit_arguments(self, candidate, receipt, kind="shared"):
        return self.session.arguments(candidate=candidate, backend_profile=self.session.backend,
            output_kind=kind, codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
            verification_receipts=[receipt])

    def run_shared_c(self, data, signature, body):
        library, source, caller = (self.root / name for name in ("observed.so", "caller.c", "caller"))
        library.write_bytes(data)
        source.write_text("#include <stdint.h>\n#include <stdbool.h>\n#include <dlfcn.h>\n"
            "int main(int argc, char **argv) { if (argc!=2) return 2; "
            "void *library=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL); if(!library) return 3; "
            + signature + "\n" + body + "\nreturn dlclose(library)!=0; }\n")
        built = subprocess.run(["cc", "-std=c11", "-Werror", str(source), "-ldl", "-o", str(caller)],
                               capture_output=True, timeout=20)
        self.assertEqual(built.returncode, 0, built.stderr.decode(errors="replace"))
        ran = subprocess.run([str(caller), str(library)], capture_output=True, timeout=5)
        self.assertEqual((ran.returncode, ran.stdout, ran.stderr), (0, b"", b""))

    def test_real_shared_delivery_replay_and_all_u8_inputs(self):
        backend = self.session.read_json(self.session.manifest["profile_manifests"]["backend"])
        self.assertEqual(backend["profile"], SHARED_SCALAR_LINK_V1)
        self.assertEqual(backend["output_kinds"], ["object", "shared"])
        self.assertFalse(backend["evaluation_enabled"])
        self.assertFalse(backend["adoption_enabled"])
        candidate, receipt = self.prepare()
        arguments = self.emit_arguments(candidate, receipt)
        with (patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("Python codegen")),
              patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("Python ELF"))):
            response = self.client.call("hia_emit", arguments)
            emitted = response["result"]
            encoded = self.session.encoding(candidate, emitted)
            self.assertEqual(encoded["checks"][0]["status"], "proved")
            evidence = self.session.read_json(encoded["checks"][0]["evidence_artifact"])
            self.assertTrue(evidence["bytes_equal"])
            self.assertTrue(evidence["object_bytes_equal"])
            self.assertEqual(self.client.call("hia_emit", arguments), response)
            self.service.close()
            self.service = HIAAgentService(self.state)
            self.client = ToolClient(self.service.call)
            self.assertEqual(self.client.call("hia_emit", arguments), response)
        self.session = Session(self.client, prefix="retained-shared")
        self.assertEqual(emitted["codegen_backend"], "hia-selfhost")
        self.assertEqual(emitted["delivery_profile"], SHARED_SCALAR_LINK_V1)
        self.assertTrue(emitted["linker_used"])
        self.assertFalse(emitted["native_execution_observed"])
        built = self.session.read_json(emitted["build_receipt"])
        self.assertEqual(built["schema"], "hepta.hia.agent.build.v3")
        native = built["native_build"]
        self.assertEqual(native["schema"], "hepta.hia.agent.selfhost-linked-build.v1")
        obj = self.session.read(native["object_artifact"])
        final = self.session.read(emitted["native_artifact"])
        self.assertNotEqual(obj, final)
        raw, linked = native["producer_receipt"], native["link_receipt"]
        self.assertEqual(raw["artifact_sha256"], sha256(obj).hexdigest())
        self.assertEqual(linked["artifact_sha256"], sha256(final).hexdigest())
        self.assertEqual(linked["object_sha256"], raw["artifact_sha256"])
        self.assertEqual(linked["linker"]["sha256"], self.linker_pin)
        self.assertFalse(raw["claims"]["external_linker_used"])
        self.assertTrue(linked["claims"]["external_linker_used"])
        self.assertEqual(linked["binary_inventory"]["unresolved_imports"], [])
        self.assertEqual(linked["commands"][0]["executable_image"]["execution"], "sealed-parent-memfd-exec-v1")
        self.run_shared_c(final, 'uint8_t (*transform)(uint8_t) = dlsym(library,"transform"); if(!transform) return 4;',
            "for (unsigned x=0; x<256; ++x) if(transform((uint8_t)x)!=(uint8_t)(x+7)) return 5;")

    def test_actual_branch_shared_image_and_object_output_remain_distinct(self):
        document = branch_program()
        document["schema"] = "hepta.hia.program.v8"
        workload = {"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0,
            "repetitions": 1, "cases": [{"function": "select_value", "arguments": [choice],
                "expected": {"status": "returned", "values": [19 if choice else 83]}}
                for choice in (False, True)]}
        candidate, receipt = self.prepare(document, workload)
        shared = self.session.emit(candidate, receipts=[receipt])
        obj = self.session.emit(candidate, receipts=[receipt], kind="object")
        self.assertNotIn("delivery_profile", obj)
        self.assertFalse(obj["linker_used"])
        object_build = self.session.read_json(obj["build_receipt"])
        shared_build = self.session.read_json(shared["build_receipt"])
        self.assertEqual(object_build["schema"], "hepta.hia.agent.build.v2")
        self.assertEqual(self.session.read(obj["native_artifact"]),
                         self.session.read(shared_build["object_artifact"]))
        self.run_shared_c(self.session.read(shared["native_artifact"]),
            'uint8_t (*choose)(bool) = dlsym(library,"select_value"); if(!choose) return 4;',
            "if(choose(false)!=83 || choose(true)!=19) return 5;")

    def test_independent_scalar_proof_keeps_lifecycle_gates_closed(self):
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        proof = self.session.verify(candidate, subject={"kind": "native_artifact",
            "backend_profile": self.session.backend, "native_artifact": emitted["native_artifact"],
            "build_receipt": emitted["build_receipt"]}, claims=["lowering_refinement"])
        self.assertEqual(proof["checks"][0]["status"], "proved")
        self.assertFalse(proof["checks"][0]["execution_authority_granted"])
        receipts = [receipt, proof["verification_receipt"]]
        requests = {
            "hia_evaluate": dict(baseline_artifact=emitted["native_artifact"],
                candidate_artifact=emitted["native_artifact"], build_receipt=emitted["build_receipt"],
                verification_receipts=receipts),
            "hia_adopt": dict(target_slot="shared-test", expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=emitted["native_artifact"], evaluation_receipt=emitted["build_receipt"],
                verification_receipts=receipts),
            "hia_rollback": dict(target_slot="shared-test", expected_current={"generation": "0", "epoch": "0"},
                retained_generation="0", reason="unsupported shared delivery"),
        }
        for tool, fields in requests.items():
            with self.subTest(tool=tool):
                result = self.client.call(tool, self.session.arguments(**fields), expected_status="rejected")
                self.assertEqual(result["error"]["code"], "E_HIA_SELFHOST_LIFECYCLE")
        self.assertEqual(self.service.store.db.execute("SELECT COUNT(*) FROM slots").fetchone()[0], 0)

    def proof_arguments(self, candidate, emitted):
        return self.session.arguments(candidate=candidate, base_program=None,
            validation_profile=self.session.profiles["validation"], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": self.session.backend,
                "native_artifact": emitted["native_artifact"], "build_receipt": emitted["build_receipt"]})

    def test_discovered_proof_binds_actual_bytes_and_replays_without_the_producer(self):
        from hepta.hia_proof_contract import SELFHOST_SCALAR_METHOD, SELFHOST_SCALAR_SERVICE_PROFILE
        from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, SELFHOST_SCALAR_ARTIFACT_PROFILE
        profile = self.session.read_json(self.session.manifest["profile_manifests"]["validation"])
        discovered = profile["independent_native_refinement"]
        self.assertTrue(discovered["available"])
        self.assertEqual(discovered["method"], SELFHOST_SCALAR_METHOD)
        self.assertEqual(discovered["profile"], SELFHOST_SCALAR_SERVICE_PROFILE)
        self.assertEqual(discovered["limits"]["abi_argument_words"], 6)
        examples = self.service._verification_examples()["examples"]["emitted_native"]
        self.assertIn("lowering_refinement", examples["arguments"]["claims"])
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        arguments = self.proof_arguments(candidate, emitted)
        with (patch.object(self.producer, "build", side_effect=AssertionError("native compiler invoked")),
              patch.object(self.producer.linker, "link", side_effect=AssertionError("linker invoked")),
              patch.object(self.service, "_compile", side_effect=AssertionError("service reemission")),
              patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("Python emitter"))):
            response = self.client.call("hia_verify", arguments)
            result = response["result"]
            check = result["checks"][0]
            self.assertEqual(check["status"], "proved")
            self.assertEqual(check["checker"]["method"], SELFHOST_SCALAR_METHOD)
            self.assertEqual(check["checker"]["name"], "hepta.hia_safe_core.validate_selfhost_scalar_artifact")
            self.assertFalse(check["global_safety_proved"])
            self.assertFalse(check["execution_authority_granted"])
            self.assertEqual(self.client.call("hia_verify", arguments), response)
            self.service._verification(result["verification_receipt"], self.session.context, candidate)
        evidence = self.session.read_json(check["evidence_artifact"])
        validation = evidence["validation"]
        self.assertEqual(validation["profile"], SELFHOST_SCALAR_ARTIFACT_PROFILE)
        self.assertEqual([(r["name"], r["result"]) for r in validation["obligations"]],
                         list(ARTIFACT_OBLIGATIONS))
        self.assertEqual(len(evidence["queries"]), 5)
        self.assertIn("hia_safe_core_selfhost_elf.py", evidence["source_identity"])
        self.assertEqual(validation["subject"]["final_image_sha256"], emitted["native_artifact"]["sha256"])
        self.assertEqual(validation["image_binding"]["imports"], [])
        self.assertFalse(validation["checker"]["producer_reemission_used"])
        self.assertLess(validation["total_wall_seconds"], validation["wall_budget_ms"] / 1000)
        self.assertGreaterEqual(validation["total_wall_seconds"], validation["model_elapsed_seconds"])
        self.service.close()
        self.service = HIAAgentService(self.state)
        self.client = ToolClient(self.service.call)
        self.assertEqual(self.client.call("hia_verify", arguments), response)

    def test_signed_extra_word_and_object_proof_scopes_remain_unsupported(self):
        signed = add_program(typ="i8")
        signed["schema"] = "hepta.hia.program.v8"
        extra = scalar_program()
        extra["functions"][0]["params"].extend(
            {"name": "unused" + str(i), "type": "u8"} for i in range(6))
        cases = [(signed, [0], "shared"), (extra, [0] * 7, "shared"),
                 (scalar_program(), [0], "object")]
        for index, (document, arguments, kind) in enumerate(cases):
            with self.subTest(case=index):
                self.session = Session(self.client, prefix="unsupported-" + str(index))
                workload = {"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0,
                    "repetitions": 1, "cases": [{"function": "transform", "arguments": arguments}]}
                candidate, receipt = self.prepare(document, workload)
                emitted = self.session.emit(candidate, receipts=[receipt], kind=kind)
                with patch("hepta.hia_safe_core.validate_selfhost_scalar_artifact",
                           side_effect=AssertionError("unsupported scope must not start the model")):
                    result = self.client.result("hia_verify", self.proof_arguments(candidate, emitted))
                self.assertEqual(result["checks"][0]["status"], "unsupported")
                evidence = self.session.read_json(result["checks"][0]["evidence_artifact"])
                self.assertIsNone(evidence["validation"])
                self.assertIsNone(evidence["solver"])
                self.assertEqual(evidence["queries"], [])

    def test_selfhost_proof_consumption_rejects_scope_query_and_deadline_rebinding(self):
        from hepta.hia_proof_contract import SAFE_CORE_METHOD, SAFE_CORE_SERVICE_PROFILE
        from hepta.hia_safe_core import ARTIFACT_PROFILE
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        result = self.client.result("hia_verify", self.proof_arguments(candidate, emitted))
        self.assertEqual(result["checks"][0]["status"], "proved")
        original = self.session.read_json(result["verification_receipt"])
        raw = self.session.read_json(original["checks"][0]["evidence_artifact"])
        changes = [
            lambda e: e.update(method={"invalid": "non-string"}),
            lambda e: e.update(method=SAFE_CORE_METHOD),
            lambda e: e.update(service_profile=SAFE_CORE_SERVICE_PROFILE),
            lambda e: e.update(profile=ARTIFACT_PROFILE),
            lambda e: e["artifact_binding"].update(object_sha256="0" * 64),
            lambda e: e["source_identity"].update(hia_safe_core_selfhost_elf="0" * 64),
            lambda e: e["validation"]["image_binding"].update(imports=["abort"]),
            lambda e: e["validation"]["limits"].update(abi_argument_words=7),
            lambda e: e["validation"]["claims"].update(service_evaluation_or_slot_lifecycle_qualified=True),
            lambda e: e["validation"].update(core_schema="hepta.hia.program.v1"),
            lambda e: e["validation"]["obligations"].pop(),
            lambda e: e["validation"]["obligations"][-1].update(result="unknown"),
            lambda e: e["queries"][0].update(sha256="0" * 64),
            lambda e: e.update(deadline_met=False),
            lambda e: e.update(requested_timeout_ms=e["requested_timeout_ms"] + 1),
            lambda e: e["validation"].update(total_wall_seconds=e["validation"]["wall_budget_ms"] / 1000),
            lambda e: e["validation"].update(model_elapsed_seconds=e["validation"]["total_wall_seconds"] + 1),
        ]
        for index, change in enumerate(changes):
            with self.subTest(change=index):
                record, evidence = deepcopy(original), deepcopy(raw)
                change(evidence)
                evidence["proof_binding"] = {k: v for k, v in record["checks"][0].items()
                    if k not in {"assumptions_artifact", "evidence_artifact"}}
                record["checks"][0]["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
                forged = self.service.store.json(record, "verification-receipt")
                with self.assertRaises(AgentRejected) as caught:
                    self.service._verification(forged, self.session.context, candidate)
                self.assertEqual(caught.exception.code, "E_HIA_PROOF_SCOPE")

    def test_preparation_deadline_keeps_an_unknown_scoped_result_without_raw_proof(self):
        from hepta.hia_safe_core import SafeCoreRejected, SCHEMA, SELFHOST_SCALAR_ARTIFACT_PROFILE
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        diagnostic = {"schema": SCHEMA, "profile": SELFHOST_SCALAR_ARTIFACT_PROFILE,
            "ok": False, "status": "unknown", "complete": False, "claims": {},
            "phase": "preparation", "total_wall_seconds": 0.2, "model_elapsed_seconds": None}
        with patch("hepta.hia_safe_core.validate_selfhost_scalar_artifact",
                   side_effect=SafeCoreRejected("entry deadline exhausted", validation=diagnostic)):
            result = self.client.result("hia_verify", self.proof_arguments(candidate, emitted))
        self.assertEqual(result["checks"][0]["status"], "unknown")
        evidence = self.session.read_json(result["checks"][0]["evidence_artifact"])
        self.assertEqual(evidence["preparation_failure"], diagnostic)
        self.assertIsNone(evidence["validation"])
        self.assertIsNone(evidence["solver"])
        self.assertEqual(evidence["queries"], [])
        self.service._verification(result["verification_receipt"], self.session.context, candidate)

    def test_completed_selfhost_proof_cannot_be_published_after_context_expiry(self):
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        with patch.object(self.service, "_remaining_ms", side_effect=[60000, 0]):
            result = self.client.result("hia_verify", self.proof_arguments(candidate, emitted))
        self.assertEqual(result["checks"][0]["status"], "unknown")
        evidence = self.session.read_json(result["checks"][0]["evidence_artifact"])
        self.assertTrue(evidence["validation"]["complete"])
        self.assertFalse(evidence["deadline_met"])
        self.assertFalse(result["checks"][0]["execution_authority_granted"])

    def test_proof_artifact_retention_consumes_the_same_context_deadline(self):
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        for kind in ("verification-assumptions", "verification-evidence", "verification-receipt"):
            with self.subTest(delayed_kind=kind):
                expired = [False]
                retain = self.service.store.json

                def delayed(value, artifact_kind, *args, **kwargs):
                    result = retain(value, artifact_kind, *args, **kwargs)
                    if artifact_kind == kind:
                        expired[0] = True
                    return result

                arguments = self.proof_arguments(candidate, emitted)
                with (patch.object(self.service.store, "json", side_effect=delayed),
                      patch.object(self.service, "_remaining_ms", side_effect=lambda _context: 0 if expired[0] else 60000)):
                    result = self.client.call("hia_verify", arguments, expected_status="rejected")
                self.assertTrue(expired[0])
                self.assertEqual(result["error"]["code"], "E_HIA_BUDGET")
                with patch("hepta.hia_safe_core.validate_selfhost_scalar_artifact",
                           side_effect=AssertionError("replay must retain the original rejection")):
                    self.assertEqual(self.client.call("hia_verify", arguments, expected_status="rejected"), result)

    def test_response_schema_validation_cannot_publish_a_late_machine_proof(self):
        from hepta import hia_agent_service as service_module
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        expired = [False]
        validate = service_module.validate

        def delayed(value, schema, label="arguments"):
            result = validate(value, schema, label)
            if (label == "result" and type(value) is dict and value.get("status") == "completed"
                    and type(value.get("result")) is dict and "checks" in value["result"]):
                expired[0] = True
            return result

        arguments = self.proof_arguments(candidate, emitted)
        with (patch.object(service_module, "validate", side_effect=delayed),
              patch.object(self.service, "_remaining_ms", side_effect=lambda _context: 0 if expired[0] else 60000)):
            result = self.client.call("hia_verify", arguments, expected_status="rejected")
        self.assertTrue(expired[0])
        self.assertEqual(result["error"]["code"], "E_HIA_BUDGET")
        self.assertEqual(self.client.call("hia_verify", arguments, expected_status="rejected"), result)

    def test_retained_native_receipts_require_typed_identity_and_owned_capture(self):
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        native = self.session.read_json(emitted["build_receipt"])["native_build"]
        obj = self.session.read(native["object_artifact"])
        final = self.session.read(emitted["native_artifact"])
        program = verify_program(scalar_program())
        raw, linked = native["producer_receipt"], native["link_receipt"]
        # Start from the actual completed native observations. These changes
        # exercise receipt admission only; they never run a modified program.
        for path, value in [(('ok',), 1), (('capture', 'returncode'), False),
                            (('claims', 'compiler_executed'), 1)]:
            changed = deepcopy(raw)
            parent = changed
            for key in path[:-1]:
                parent = parent[key]
            parent[path[-1]] = value
            with self.subTest(layer="producer", path=path), self.assertRaises(AgentRejected) as caught:
                self.producer.check_receipt(changed, program, obj)
            self.assertEqual(caught.exception.code, "E_HIA_RECEIPT_BINDING")
        variants = [(("deadline_met",), 1),
            (("commands", 0, "returncode"), False),
            (("commands", 0, "argv", 0), "/different/sealed/image"),
            (("commands", 0, "process_guard", "sha256"), "0" * 64),
            (("commands", 0, "process_guard", "capture_argv", -1), "/different/output"),
            (("linker", "sha256"), "0" * 64),
            (("linker_version_capture", "stdout_hex"), "")]
        for path, value in variants:
            changed = deepcopy(linked)
            parent = changed
            for key in path[:-1]:
                parent = parent[key]
            parent[path[-1]] = value
            with self.subTest(layer="linker", path=path), self.assertRaises(AgentRejected) as caught:
                self.producer.linker.check_receipt(changed, program, obj, final)
            self.assertEqual(caught.exception.code, "E_HIA_RECEIPT_BINDING")

    def test_real_one_request_worker_binds_the_linker_profile(self):
        candidate, receipt = self.prepare()
        arguments = self.emit_arguments(candidate, receipt)
        identities = installation_manifest()
        argv = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
            "--selfhost-compiler-manifest", str(self.manifest), "--selfhost-compiler-sha256", self.pin,
            "--selfhost-delivery-profile", SHARED_SCALAR_LINK_V1,
            "--selfhost-linker", str(self.linker), "--selfhost-linker-sha256", self.linker_pin]
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
        observed = subprocess.run([*argv, "--installation-manifest"], cwd=ROOT, env=environment,
                                  capture_output=True, timeout=20)
        self.assertEqual(observed.returncode, 0, observed.stderr.decode(errors="replace"))
        self.assertEqual(json.loads(observed.stdout), identities)
        rejected_state = self.root / "wrong-pin-state"
        refused = subprocess.run([*argv[:-1], "0" * 64, "--installation-manifest",
            "--state-root", str(rejected_state)], cwd=ROOT, env=environment,
            capture_output=True, timeout=20)
        self.assertEqual(refused.returncode, 2)
        self.assertIn(b"pinned native ELF image", refused.stderr)
        self.assertEqual(refused.stdout, b"")
        self.assertFalse(rejected_state.exists())
        request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_emit", "arguments": arguments,
                   "profile_sha256": "1" * 64, "catalog_sha256": identities["catalog_sha256"]}
        request["request_sha256"] = sha256(wire(request)).hexdigest()
        argv += ["--state-root", str(self.state), "--request-json-stdin"]
        for field in ("worker", "backend", "catalog"):
            argv += ["--expected-" + field + "-sha256", identities[field + "_sha256"]]
        self.service.close()
        result = subprocess.run(argv, cwd=ROOT, env=environment, input=wire(request),
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        report = json.loads(result.stdout)
        self.assertTrue(report["complete"])
        self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
        self.assertEqual(report["response"]["status"], "completed", report)
        self.assertEqual(report["response"]["result"]["delivery_profile"], SHARED_SCALAR_LINK_V1)
        self.service = HIAAgentService(self.state)


if __name__ == "__main__":
    unittest.main()
