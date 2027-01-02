"""Real operator-selected compiler production through the Agent tool boundary.

The existing source-build fixture supplies an actual sealed native compiler.
A development compiler is explicitly labelled; it is not cold qualification.
"""
from __future__ import annotations

from contextvars import Context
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
from hepta.hia_agent_store import wire
from hepta.hia_compiler_producer import (compiler_producer_scope,
    SELFHOST_SCALAR_SHARED_DELIVERY, SELFHOST_SCALAR_SHARED_EXECUTION)
from tools.hia_agent_native_qualification import (Session, ToolClient, add_program,
    branch_program, exhaustive_u8_workload)

ROOT = Path(__file__).resolve().parents[1]


class CompilerProducerConfigurationTests(unittest.TestCase):
    def test_selected_object_profile_rejects_schema_drift_before_producer_effects(self):
        from types import SimpleNamespace
        from hepta.hia_compiler_producer import (
            SelfhostProducer, require_agent_selfhost_core)
        from hepta.hia_program import verify_program
        from hepta.hia_program_selfhost import SelfhostBuildRejected

        value = add_program()
        value['schema'] = 'hepta.hia.program.v8'
        checked = verify_program(value)
        self.assertIs(require_agent_selfhost_core(checked), checked)
        self.assertEqual(require_agent_selfhost_core(value).canonical_bytes,
                         checked.canonical_bytes)

        def forbidden(*args, **kwargs):
            raise AssertionError('unexpected producer effect before schema refusal')

        with tempfile.TemporaryDirectory(prefix='hia-producer-profile-') as temporary:
            root = Path(temporary)
            producer = object.__new__(SelfhostProducer)
            producer.selection = SimpleNamespace(check=forbidden)
            producer.manifest = root / 'absent.json'
            service = object.__new__(HIAAgentService)
            service.module_selfhost = None
            service.producer = producer
            service.store = SimpleNamespace(root=root)
            with (patch.object(producer, 'description', side_effect=forbidden),
                  patch('hepta.hia_compiler_producer._build_program_selfhost_until',
                        side_effect=forbidden),
                  patch('hepta.hia_agent_service.tempfile.TemporaryDirectory',
                        side_effect=forbidden)):
                for schema in ('hepta.hia.program.v7', 'hepta.hia.program.v9'):
                    value = add_program()
                    value['schema'] = schema
                    for subject in (value, verify_program(value)):
                        actions = {
                            'producer_build': lambda: producer.build(
                                subject, root / 'refused.o', kind='object',
                                machine_plan=None, timeout_seconds=30),
                            'service_compile': lambda: service._compile_selfhost(
                                subject, 'object', None, 30000),
                            'producer_receipt': lambda: producer.check_receipt(
                                {}, subject, b''),
                        }
                        for entry, action in actions.items():
                            with self.subTest(schema=schema, entry=entry,
                                              representation=type(subject).__name__):
                                with self.assertRaises(SelfhostBuildRejected) as caught:
                                    action()
                                self.assertEqual(caught.exception.code,
                                                 'E_HIA_SELFHOST_PROFILE')
                                self.assertIn('explicit primitive Core v8',
                                              str(caught.exception))
                self.assertEqual(list(root.iterdir()), [])

    def test_unpaired_operator_flags_refuse_before_worker_state_creation(self):
        with tempfile.TemporaryDirectory(prefix="hia-producer-config-") as temporary:
            state = Path(temporary) / "state"
            environment = {key: value for key, value in os.environ.items()
                           if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
            for option, value in (("--selfhost-compiler-manifest", str(Path(temporary) / "absent.json")),
                                  ("--selfhost-compiler-sha256", "0" * 64)):
                with self.subTest(option=option):
                    result = subprocess.run([sys.executable, "-B", "-E", "-s", "-m",
                        "hepta.hia_agent_worker", "--installation-manifest", "--state-root", str(state),
                        option, value], cwd=ROOT, env=environment, capture_output=True, timeout=20)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(b"must be selected together", result.stderr)
                    self.assertFalse(state.exists())


class AgentSelfhostProducerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_program_selfhost import SelfhostBuildNativeTests
        # Reuse only the real compiler fixture, not its unrelated test methods.
        class CompilerFixture(SelfhostBuildNativeTests):
            pass
        CompilerFixture.setUpClass()
        cls.addClassCleanup(CompilerFixture.doClassCleanups)
        cls.fixture = CompilerFixture

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-agent-selfhost-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest = self.root / "compiler-manifest.json"
        shutil.copyfile(self.fixture.executable, self.root / self.fixture.executable.name)
        self.manifest.write_bytes(wire(self.fixture.manifest_value) + b"\n")
        self.pin = sha256(self.manifest.read_bytes()).hexdigest()
        self.direct_identity = installation_manifest()
        scope = compiler_producer_scope(self.manifest, self.pin)
        self.producer = scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)
        self.state = self.root / "state"
        self.service = HIAAgentService(self.state)
        self.addCleanup(lambda: self.service.close())
        self.client = ToolClient(self.service.call)
        self.session = Session(self.client, prefix=self._testMethodName)

    def prepare(self, document=None, workload=None):
        if document is None:
            document = add_program()
            # This test explicitly authors v8; the producer performs no upgrade.
            document["schema"] = "hepta.hia.program.v8"
        self.session.freeze(workload or exhaustive_u8_workload())
        candidate = self.session.import_program(document)
        checked = self.session.verify(candidate)
        self.assertEqual(checked["checks"][0]["status"], "proved")
        return document, candidate, checked["verification_receipt"]

    def emit_arguments(self, candidate, receipt, *, kind="object"):
        return self.session.arguments(candidate=candidate,
            backend_profile=self.session.backend, output_kind=kind,
            codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
            verification_receipts=[receipt])

    def run_c(self, object_bytes, source):
        obj, main, executable = (self.root / name for name in ("observed.o", "caller.c", "caller"))
        obj.write_bytes(object_bytes)
        main.write_text(source)
        built = subprocess.run(["cc", "-std=c11", "-Werror", str(main), str(obj),
            "-Wl,-z,defs,-z,noexecstack", "-o", str(executable)],
            capture_output=True, timeout=20)
        self.assertEqual(built.returncode, 0, built.stderr.decode(errors="replace"))
        ran = subprocess.run([str(executable)], capture_output=True, timeout=5)
        self.assertEqual((ran.returncode, ran.stdout, ran.stderr), (0, b"", b""))

    def test_discovery_example_matches_the_selected_producer_and_builds(self):
        session = self.session
        compiler = session.read_json(session.manifest["profile_manifests"]["compiler"])
        backend = session.read_json(session.manifest["profile_manifests"]["backend"])
        plan = session.read_json(session.manifest["profile_manifests"]["plan"])
        identity = session.manifest["installation"]
        self.assertEqual(compiler["backend"], "hia-selfhost")
        self.assertEqual(compiler["producer"], backend["producer"])
        self.assertEqual(backend["producer"]["compiler_manifest_sha256"], self.pin)
        self.assertEqual(backend["producer"]["compiler_executable_sha256"],
                         self.fixture.manifest_value["executable_sha256"])
        self.assertEqual(identity["worker_sha256"], self.direct_identity["worker_sha256"])
        self.assertNotEqual(identity["backend_sha256"], self.direct_identity["backend_sha256"])
        self.assertEqual(backend["core_schemas"], ["hepta.hia.program.v8"])
        self.assertEqual(backend["output_kinds"], ["object"])
        self.assertTrue(backend["object_emission_external_tool"])
        self.assertEqual(backend["object_emission_tool"], "operator-pinned HIA selfhost compiler")
        self.assertFalse(backend["external_assembler_used"])
        self.assertEqual(plan["supported_schemas"], [])
        self.assertFalse(backend["whole_worker_self_hosted"])
        self.assertIn("no slot or execution consumer", session.manifest["consumer_api"])
        self.assertIn("unavailable", session.manifest["initial_slot"])
        example = session.read_json(session.manifest["resources"]["examples"])
        self.assertEqual(example["core"]["schema"], "hepta.hia.program.v8")
        _, candidate, receipt = self.prepare(example["core"], example["workload"])
        result = session.emit(candidate, receipts=[receipt], kind="object")
        self.assertEqual(result["codegen_backend"], "hia-selfhost")
        self.assertFalse(result["linker_used"])

    def test_discovery_slot_guidance_requires_the_explicit_execution_profile(self):
        def check_profile(execution):
            with compiler_producer_scope(
                    self.manifest, self.pin, delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY,
                    execution_profile=execution):
                service = HIAAgentService(self.root / ("execution" if execution else "delivery"))
                try:
                    session = Session(ToolClient(service.call), prefix="profile-discovery")
                    backend = session.read_json(session.manifest["profile_manifests"]["backend"])
                    self.assertEqual(backend["evaluate_supported"], execution is not None)
                    self.assertEqual(backend["adopt_supported"], execution is not None)
                    if execution is None:
                        self.assertIn("no slot or execution consumer", session.manifest["consumer_api"])
                        self.assertIn("unavailable", session.manifest["initial_slot"])
                    else:
                        self.assertEqual(session.manifest["consumer_api"],
                                         "HIAAgentService.acquire_slot/invoke_lease/release_slot")
                        self.assertIn("expected 0/0", session.manifest["initial_slot"])
                finally:
                    service.close()
        for execution in (None, SELFHOST_SCALAR_SHARED_EXECUTION):
            with self.subTest(execution=execution):
                # Each worker selects one producer; do not nest a second producer
                # inside the object-only worker selected by this fixture's setUp.
                Context().run(check_profile, execution)

    def test_actual_encoding_replay_and_durable_request_replay_keep_the_same_producer(self):
        _, candidate, receipt = self.prepare()
        arguments = self.emit_arguments(candidate, receipt)
        original = self.producer.build
        with (patch.object(self.producer, "build", wraps=original) as builds,
              patch("hepta.hia_program_native._Emitter.render", side_effect=AssertionError("Python codegen")),
              patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("Python ELF"))):
            response = self.client.call("hia_emit", arguments)
            emitted = response["result"]
            encoded = self.session.encoding(candidate, emitted)
            self.assertEqual(encoded["checks"][0]["status"], "proved")
            self.assertEqual(builds.call_count, 2)
            self.assertEqual(self.client.call("hia_emit", arguments), response)
            self.assertEqual(builds.call_count, 2)
            self.service.close()
            self.service = HIAAgentService(self.state)
            self.client = ToolClient(self.service.call)
            self.assertEqual(self.client.call("hia_emit", arguments), response)
            self.assertEqual(builds.call_count, 2)
        # Retained refs remain readable in the restarted service.
        retained_session = Session(self.client, prefix="after-restart")
        build = retained_session.read_json(emitted["build_receipt"])
        data = retained_session.read(emitted["native_artifact"])
        self.assertEqual(build["schema"], "hepta.hia.agent.build.v2")
        self.assertEqual(build["producer"]["kind"], "selfhost")
        raw = build["native_build"]["producer_receipt"]
        self.assertEqual(raw["artifact_sha256"], sha256(data).hexdigest())
        self.assertEqual(raw["capture"]["execution"], "sealed-memfd-exec")
        self.assertEqual(raw["capture"]["returncode"], 0)
        self.assertTrue(raw["capture"]["leader_reaped"])
        self.assertTrue(raw["capture"]["stdout_complete"])
        self.assertTrue(raw["capture"]["stderr_complete"])
        self.assertFalse(raw["claims"]["python_emitter_used"])
        self.assertFalse(raw["claims"]["external_linker_used"])
        self.assertFalse(raw["claims"]["whole_native_delivery_qualified"])
        self.run_c(data, "#include <stdint.h>\nextern uint8_t transform(uint8_t);\n"
            "int main(void) { for (unsigned x=0; x<256; ++x) "
            "if (transform((uint8_t)x)!=(uint8_t)(x+7)) return 1; return 0; }\n")

    def test_explicit_export_order_survives_agent_emission_and_retained_encoding(self):
        document = add_program()
        document["schema"] = "hepta.hia.program.v8"
        document["functions"].append({**document["functions"][0], "name": "alternate"})
        document["exports"] = ["transform", "alternate"]
        workload = {"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0,
            "repetitions": 1, "cases": [{"function": function, "arguments": [x],
                "expected": {"status": "returned", "values": [(x + 7) % 256]}}
                for function in document["exports"] for x in (0, 255)]}
        _, candidate, admitted = self.prepare(document, workload)
        emitted = self.session.emit(candidate, receipts=[admitted], kind="object")
        build = self.session.read_json(emitted["build_receipt"])
        raw = build["native_build"]["producer_receipt"]
        compiler_wire = wire(document)
        self.assertEqual(raw["exports"], ["transform", "alternate"])
        self.assertEqual(raw["compiler_wire_sha256"], sha256(compiler_wire).hexdigest())
        self.assertEqual(raw["capture"]["stdin_sha256"], sha256(compiler_wire).hexdigest())
        self.assertEqual(raw["capture"]["stdin_written_bytes"], len(compiler_wire))
        encoded = self.session.encoding(candidate, emitted)
        self.assertEqual(encoded["checks"][0]["status"], "proved")

        # A fresh service must reconstruct the same explicit wire from the
        # retained candidate and receipt, then reemit the same object bytes.
        self.service.close()
        self.service = HIAAgentService(self.state)
        self.client = ToolClient(self.service.call)
        retained = Session(self.client, prefix="ordered-exports-after-restart")
        retained.context = self.session.context
        self.assertEqual(retained.read_json(emitted["build_receipt"]), build)
        encoded = retained.encoding(candidate, emitted)
        self.assertEqual(encoded["checks"][0]["status"], "proved")

    def test_branch_and_call_object_matches_public_selfhost_build(self):
        document = branch_program()
        document["schema"] = "hepta.hia.program.v8"
        params = [{"name": "condition", "type": "bool"}]
        document["functions"].append({"name": "call_select", "params": params,
            "returns": ["u8"], "effects": [], "entry": "entry", "blocks": [{
                "id": "entry", "params": params, "ops": [{"op": "call", "args": ["condition"],
                    "out": [{"name": "value", "type": "u8"}], "attrs": {"function": "select_value"}}],
                "term": {"op": "ret", "values": ["value"]}}]})
        workload = {"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0,
            "repetitions": 1, "cases": [{"function": function, "arguments": [choice],
                "expected": {"status": "returned", "values": [19 if choice else 83]}}
                for function in ("select_value", "call_select") for choice in (False, True)]}
        _, candidate, receipt = self.prepare(document, workload)
        emitted = self.session.emit(candidate, receipts=[receipt], kind="object")
        data = self.session.read(emitted["native_artifact"])
        from hepta.hia_core_api import build_core
        output = self.root / "public.o"
        built = build_core(document, output, backend="selfhost", manifest=self.manifest,
                           manifest_sha256=self.pin)
        self.assertEqual(output.read_bytes(), data)
        self.assertEqual(built["exports"], ["call_select", "select_value"])
        self.run_c(data, "#include <stdint.h>\n#include <stdbool.h>\n"
            "extern uint8_t select_value(bool); extern uint8_t call_select(bool);\n"
            "int main(void) { return select_value(false)!=83 || select_value(true)!=19 "
            "|| call_select(false)!=83 || call_select(true)!=19; }\n")

    def test_internal_returned_loans_keep_a_scalar_public_object(self):
        from tests.test_hia_returned_loans import returned_program
        document = returned_program("child", mutable=True)
        workload = {"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0,
            "repetitions": 1, "cases": [{"function": "probe", "arguments": [2, 173, True],
                "expected": {"status": "returned", "values": [173 ^ 90]}}]}
        _, candidate, receipt = self.prepare(document, workload)
        emitted = self.session.emit(candidate, receipts=[receipt], kind="object")
        encoded = self.session.encoding(candidate, emitted)
        self.assertEqual(encoded["checks"][0]["status"], "proved")
        self.run_c(self.session.read(emitted["native_artifact"]),
            "#include <stdint.h>\n#include <stdbool.h>\n#include <stddef.h>\n"
            "extern uint8_t probe(size_t, uint8_t, bool);\nint main(void) { "
            "for (unsigned x=0; x<256; ++x) for (unsigned b=0; b<2; ++b) "
            "if(probe(2,(uint8_t)x,(bool)b)!=(uint8_t)(x^90)) return 1; return 0; }\n")

    def test_actual_one_request_worker_uses_the_admin_manifest_and_backend_pin(self):
        _, candidate, receipt = self.prepare()
        arguments = self.emit_arguments(candidate, receipt)
        identities = installation_manifest()
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        argv = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
                "--selfhost-compiler-manifest", str(self.manifest),
                "--selfhost-compiler-sha256", self.pin]
        probe = subprocess.run([*argv, "--installation-manifest"], cwd=ROOT,
            env=environment, capture_output=True, timeout=20)
        self.assertEqual(probe.returncode, 0, probe.stderr.decode(errors="replace"))
        self.assertEqual(json.loads(probe.stdout), identities)
        request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_emit",
            "arguments": arguments, "profile_sha256": "1" * 64,
            "catalog_sha256": identities["catalog_sha256"]}
        request["request_sha256"] = sha256(wire(request)).hexdigest()
        worker_argv = [*argv, "--state-root", str(self.state), "--request-json-stdin"]
        for field in ("worker", "backend", "catalog"):
            worker_argv += ["--expected-" + field + "-sha256", identities[field + "_sha256"]]
        self.service.close()
        result = subprocess.run(worker_argv, cwd=ROOT, env=environment,
            input=wire(request), capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        report = json.loads(result.stdout)
        self.assertTrue(report["complete"])
        self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
        self.assertEqual(report["request_sha256"], request["request_sha256"])
        self.assertEqual(report["response"]["status"], "completed", report)
        self.assertEqual(report["response"]["result"]["codegen_backend"], "hia-selfhost")
        self.service = HIAAgentService(self.state)
        client = ToolClient(self.service.call)
        session = Session(client, prefix="worker-result")
        built = session.read_json(report["response"]["result"]["build_receipt"])
        self.assertEqual(built["producer"]["compiler_manifest_sha256"], self.pin)
        self.assertEqual(built["native_build"]["producer_receipt"]["capture"]["returncode"], 0)

    def test_v9_Core_admission_does_not_expand_selected_object_producer(self):
        document = add_program()
        document['schema'] = 'hepta.hia.program.v9'
        _, candidate, receipt = self.prepare(document)
        # Core admission remains valid. Emission is independently refused by
        # the selected producer profile before compiler or output-directory effects.
        with (patch.object(self.producer, 'build',
                           side_effect=AssertionError('unexpected compiler execution')),
              patch('hepta.hia_agent_service.tempfile.TemporaryDirectory',
                    side_effect=AssertionError('unexpected compiler directory'))):
            result = self.client.call('hia_emit', self.emit_arguments(candidate, receipt),
                                      expected_status='rejected')
        self.assertEqual(result['error']['code'], 'E_HIA_SELFHOST_PROFILE')
        self.assertIn('explicit primitive Core v8', result['error']['message'])

    def test_unsupported_profiles_stay_explicit_refusals(self):
        _, candidate, receipt = self.prepare()
        with patch.object(self.producer, "build", side_effect=AssertionError("unexpected compiler execution")):
            rejected = self.client.call("hia_emit", self.emit_arguments(candidate, receipt, kind="shared"),
                                        expected_status="rejected")
        self.assertEqual(rejected["error"]["code"], "E_HIA_SELFHOST_PROFILE")
        plan = self.session.artifact({"schema": "hepta.hia.agent.machine-plan.v1",
            "core_sha256": candidate["sha256"], "block_order": {}})
        planned = self.client.call("hia_verify", self.session.arguments(candidate=candidate,
            base_program=None, validation_profile=self.session.profiles["validation"],
            subject={"kind": "agent_machine_plan", "backend_profile": self.session.backend,
                "plan_profile": self.session.profiles["plan"], "plan": plan},
            claims=["lowering_refinement"]), expected_status="rejected")
        self.assertEqual(planned["error"]["code"], "E_HIA_SELFHOST_PROFILE")
        original_context = next(row["arguments"] for row in self.client.records if row["tool"] == "hia_context")
        foreign_workload = {"schema": "hepta.hia.agent.workload.v2",
            "foreign_buffer_exports": [{"function": "read", "max_buffer_bytes": 4}],
            "cases": [{"function": "read", "arguments": [{"bytes_hex": "01"}],
                "expected": {"status": "returned", "values": [1]}}],
            "warmup_iterations": 0, "repetitions": 1}
        foreign = self.client.call("hia_context", {**original_context,
            "request_key": self.session.key("foreign-profile"),
            "workload": self.session.artifact(foreign_workload)}, expected_status="rejected")
        self.assertEqual(foreign["error"]["code"], "E_HIA_SELFHOST_PROFILE")
        document = add_program()
        old_candidate = self.session.import_program(document)
        old_receipt = self.session.verify(old_candidate)["verification_receipt"]
        rejected = self.client.call("hia_emit", self.emit_arguments(old_candidate, old_receipt),
                                    expected_status="rejected")
        self.assertEqual(rejected["error"]["code"], "E_HIA_SELFHOST_PROFILE")
        emitted = self.session.emit(candidate, receipts=[receipt], kind="object")
        proof = self.session.verify(candidate, subject={"kind": "native_artifact",
            "backend_profile": self.session.backend, "native_artifact": emitted["native_artifact"],
            "build_receipt": emitted["build_receipt"]}, claims=["lowering_refinement"])
        self.assertEqual(proof["checks"][0]["status"], "unsupported")
        evaluated = self.client.call("hia_evaluate", self.session.arguments(
            baseline_artifact=emitted["native_artifact"], candidate_artifact=emitted["native_artifact"],
            build_receipt=emitted["build_receipt"], verification_receipts=[receipt]),
            expected_status="rejected")
        self.assertEqual(evaluated["error"]["code"], "E_HIA_EXECUTION_PROFILE")


if __name__ == "__main__":
    unittest.main()
