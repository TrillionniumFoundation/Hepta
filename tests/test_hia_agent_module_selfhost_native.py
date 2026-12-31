"""Real Core worker module emission from this source tree's fresh cold B3.

No graph or compiler result is mocked. Independent C callers consume emitted
objects after the build receipt; they do not enlarge that receipt's claims.
Rust MCP/SSH transport and machine refinement remain separate qualifications.
"""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from hepta import hia_core_api as api
from hepta import hia_module_selfhost_producer as producer_module
from hepta import hia_module_selfhost_agent as agent
from hepta import hia_program_selfhost as selfhost
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import wire
from hepta.hia_module_interface import TARGET
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_runtime import execute_program
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_module_interface import returned_loan_workspace
from tests.test_hia_module_selfhost_native import ModuleSelfhostNativeTests
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]
_NATIVE = (platform.system() == "Linux" and platform.machine() == "x86_64"
           and shutil.which("cc") and shutil.which("ld"))


@unittest.skipUnless(_NATIVE, "module Agent native controls require Linux x86-64 and C tools")
class ModuleSelfhostAgentNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This delegates fixture construction only, without inheriting another
        # TestCase's methods or selecting a second compiler.
        ModuleSelfhostNativeTests.setUpClass.__func__(cls)
        outer = json.loads(cls.cold_report.read_bytes())
        inner = json.loads(Path(outer["nested_report"]).read_bytes())
        last = inner["generations"][-1]
        if (Path(last["produced_image"]) != cls.compiler
                or sha256(cls.compiler.read_bytes()).hexdigest() != last["produced_sha256"]
                or outer["status"] != "COLD_SELFHOST_REPLAY_PASS"):
            raise AssertionError("the actual fresh cold final generation is required")
        cls.cold_generation_list = inner["generations"]

    def setUp(self):
        ModuleSelfhostNativeTests.setUp(self)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        # Copies are unique ordinary operator files, separate from Agent state.
        self.graph_path = self.root / "graph-manifest.json"
        image = self.root / self.graph_image.name
        shutil.copyfile(self.graph_image, image)
        self.graph_path.write_bytes(self.graph_manifest.read_bytes())
        self.graph_pin = sha256(self.graph_path.read_bytes()).hexdigest()

    call_object = ModuleSelfhostNativeTests.call_object
    typed_workspace = ModuleSelfhostNativeTests.typed_workspace

    def select(self, **changes):
        fields = {"profile": producer_module.PROFILE,
                  "graph_manifest": str(self.graph_path),
                  "graph_manifest_sha256": self.graph_pin,
                  "compiler_manifest": str(self.manifest),
                  "compiler_manifest_sha256": self.pin}
        fields.update(changes)
        return self.stack.enter_context(producer_module.module_selfhost_producer_scope(**fields))

    def session(self, entry, *, label="state"):
        service = HIAAgentService(self.root / label)
        self.addCleanup(service.close)
        session = Session(ToolClient(service.call), prefix=self._testMethodName + "/" + label)
        session.freeze({"schema": "hepta.hia.agent.compile-only-workload.v1", "entry": entry},
            objective={"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                "required_claims": ["core_admission"], "allow_unchanged": True,
                "min_improvement_ratio": 0.0},
            budget={"max_native_wall_ms": 30000})
        return service, session

    def import_candidate(self, session, workspace):
        source = session.artifact(workspace)
        result = session.client.result("hia_candidate", session.arguments(change={
            "kind": "import", "format": producer_module.MCP_FORMAT, "source": source}))
        return result["candidate"], session.read_json(result["diagnostics"]), source

    def check_receipt(self, service, session, candidate, result, checked, data):
        record = session.read_json(result["build_receipt"])
        built = session.read_json(record["producer_receipt"])
        self.assertEqual(session.read(candidate), checked.canonical_bytes)
        self.assertEqual(result["codegen_backend"], "hia-selfhost-module")
        self.assertEqual(built["binding"]["linked_core_sha256"], checked.sha256)
        self.assertEqual(built["binding"]["compiler_manifest_sha256"], self.pin)
        self.assertEqual(built["binding"]["native_graph_image_sha256"], self.graph.image_sha256)
        self.assertEqual(built["native"]["compiler_cold_report_sha256"],
                         sha256(self.cold_report.read_bytes()).hexdigest())
        self.assertEqual(built["binding"]["object_sha256"], sha256(data).hexdigest())
        self.assertEqual(built["native"]["capture"]["returncode"], 0)
        for flag in ("stdout_complete", "stderr_complete", "leader_reaped"):
            self.assertIs(built["native"]["capture"][flag], True)
        for flag in ("python_emitter_used", "llvm_codegen_used", "external_linker_used",
                     "module_adapter_inlining_used", "fallback_used", "machine_map_emitted",
                     "backend_refinement_proved", "generated_program_executed", "MCP_available"):
            self.assertIs(built["claims"][flag], False)
        observed, retained, _, admitted = agent.read_build(
            service, result["build_receipt"], session.context, result["native_artifact"], candidate)
        self.assertEqual(wire(observed), wire(record))
        self.assertEqual(retained, data)
        self.assertEqual(admitted.canonical_bytes, checked.canonical_bytes)
        return built

    def test_whole_cross_module_object_and_durable_replay_preserve_canonical_core(self):
        workspace = self.typed_workspace(project(increment=7))
        checked, _ = api.link_module_workspace(workspace, native=self.graph, target=TARGET)
        selected = self.select()
        service, session = self.session("work")
        with (patch.object(selected.native, "run", wraps=selected.native.run) as graph,
              patch.object(selfhost, "_run", wraps=selfhost._run) as compiler,
              patch("hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("direct emitter fallback")),
              patch("hepta.hia_machine_elf.write_elf_object",
                    side_effect=AssertionError("host ELF fallback"))):
            candidate, diagnostic, source = self.import_candidate(session, workspace)
            self.assertEqual(graph.call_count, 1)
            self.assertEqual(session.read(source), wire(workspace))
            self.assertTrue(diagnostic["native_graph_called"])
            self.assertFalse(diagnostic["selfhost_compiler_called"])
            self.assertEqual(diagnostic["complete_source_mapping"]["status"], "complete")
            self.assertTrue(diagnostic["complete_source_mapping"]["same_native_graph"])
            self.assertEqual(diagnostic["machine_mapping"]["status"], "unavailable")
            complete = session.read_json(diagnostic["complete_source_map"])
            self.assertTrue(complete)
            verified = session.verify(candidate)
            self.assertEqual(graph.call_count, 2)
            arguments = session.arguments(candidate=candidate, backend_profile=session.backend,
                output_kind="object", codegen={"kind": "canonical",
                    "lowering_profile": session.profiles["lowering"]},
                verification_receipts=[verified["verification_receipt"]])
            response = session.client.call("hia_emit", arguments)
            result = response["result"]
            data = session.read(result["native_artifact"])
            self.assertEqual(graph.call_count, 3)
            self.assertEqual(compiler.call_count, 1)
            self.check_receipt(service, session, candidate, result, checked, data)
            self.assertEqual(session.client.call("hia_emit", arguments), response)
            service.close()
            restarted = HIAAgentService(self.root / "state")
            self.addCleanup(restarted.close)
            self.assertEqual(ToolClient(restarted.call).call("hia_emit", arguments), response)
            self.assertEqual((graph.call_count, compiler.call_count), (3, 1))
        direct = self.root / "same-core-api.o"
        api.build_module_workspace(workspace, direct, native=self.graph, target=TARGET,
            backend="selfhost", manifest=self.manifest, manifest_sha256=self.pin)
        self.assertEqual(direct.read_bytes(), data)
        output = self.root / "mcp-cross-module.o"
        output.write_bytes(data)
        self.call_object(checked, output, "work",
                         [[0], [1], [41], [0xFFFFFFFE], [0xFFFFFFFF]], "mcp-cross-module")

    def test_v8_v9_internal_returned_loans_retain_origins_and_release_owners(self):
        from tests.test_hia_program import ret
        selected = self.select()
        for version in (8, 9):
            for right in (False, True):
                with self.subTest(version=version, right=right):
                    workspace = self.typed_workspace(returned_loan_workspace(version))
                    if right:
                        provider = workspace["modules"][1]["core"]["functions"][0]
                        provider["return_loans"] = ["right"]
                        provider["blocks"][0]["term"] = ret("right")
                        workspace["modules"][0]["interface"]["imports"][0]["return_loans"] = [1]
                        workspace["modules"][1]["interface"]["exports"][0]["return_loans"] = [1]
                    checked, _ = api.link_module_workspace(workspace, native=self.graph, target=TARGET)
                    label = "loan-v" + str(version) + ("-right" if right else "-left")
                    service, session = self.session("entrypoint", label=label)
                    with (patch.object(selected.native, "run", wraps=selected.native.run) as graph,
                          patch.object(selfhost, "_run", wraps=selfhost._run) as compiler):
                        candidate, diagnostic, _ = self.import_candidate(session, workspace)
                        verification = session.verify(candidate)
                        result = session.emit(candidate, receipts=[verification["verification_receipt"]],
                                              kind="object")
                        data = session.read(result["native_artifact"])
                        self.check_receipt(service, session, candidate, result, checked, data)
                        self.assertEqual((graph.call_count, compiler.call_count), (3, 1))
                        self.assertEqual(diagnostic["complete_source_mapping"]["status"], "complete")
                        self.assertEqual(diagnostic["machine_mapping"]["status"], "unavailable")
                    observed = execute_program(checked, "entrypoint", [])
                    self.assertEqual(observed["result"], 29 if right else 17)
                    self.assertEqual(observed["resources"]["live_owners"], 0)
                    output = self.root / (label + ".o")
                    output.write_bytes(data)
                    self.call_object(checked, output, "entrypoint", [[]], label)

    def test_actual_worker_manifest_forwards_all_five_pins_without_emitting(self):
        selected = self.select()
        expected = installation_manifest()
        command = [sys.executable, "-B", "-m", "hepta.hia_agent_worker",
            "--module-selfhost-profile", producer_module.PROFILE,
            "--module-selfhost-graph-manifest", str(self.graph_path),
            "--module-selfhost-graph-manifest-sha256", self.graph_pin,
            "--selfhost-compiler-manifest", str(self.manifest),
            "--selfhost-compiler-sha256", self.pin, "--installation-manifest"]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(wire(json.loads(result.stdout)), wire(expected))
        self.assertEqual(selected.binding()["compiler"]["compiler_manifest_sha256"], self.pin)
        altered = list(command)
        altered[altered.index("--selfhost-compiler-sha256") + 1] = "0" * 64
        refused = subprocess.run(altered, cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(refused.returncode, 2)
        self.assertEqual(refused.stdout, b"")
        self.assertIn(b"E_HIA_SELFHOST_PIN", refused.stderr)

    def test_valid_return_origin_mismatch_and_resource_export_refuse_before_compiler(self):
        from tests.test_hia_program import ret
        workspace = self.typed_workspace(returned_loan_workspace(9))
        provider = workspace["modules"][1]["core"]["functions"][0]
        provider["return_loans"] = ["right"]
        provider["blocks"][0]["term"] = ret("right")
        workspace["modules"][1]["interface"]["exports"][0]["return_loans"] = [1]
        selected = self.select()
        with patch.object(selfhost, "_run", side_effect=AssertionError("unexpected compiler")) as compiler:
            with self.assertRaisesRegex(ValueError, "imports.*return_loans"):
                selected.admit_workspace(wire(workspace), entry="entrypoint", timeout_seconds=30)
            original = returned_loan_workspace(8)
            original["entry"] = "lib"
            with self.assertRaises(HIAProgramRejected) as error:
                self.typed_workspace(original)
            self.assertEqual(error.exception.code, "E_HIA_TYPE")
            self.assertEqual(str(error.exception),
                             "E_HIA_TYPE: public exports cannot carry resource descriptors")
            compiler.assert_not_called()

    def test_actual_graph_manifest_drift_is_refused_before_new_request(self):
        selected = self.select()
        raw = self.graph_path.read_bytes()
        self.graph_path.write_bytes(raw + b" ")
        try:
            with patch.object(selfhost, "_run", side_effect=AssertionError("unexpected compiler")) as compiler:
                with self.assertRaisesRegex(selfhost.SelfhostBuildRejected, "module graph manifest"):
                    selected.admit_workspace(wire(self.typed), entry="work", timeout_seconds=30)
                compiler.assert_not_called()
        finally:
            # A mutation remains a refusal even if text is restored. Close the
            # selected scope while observing its expected physical drift error.
            self.graph_path.write_bytes(raw)
            with self.assertRaisesRegex(selfhost.SelfhostBuildRejected, "module graph manifest"):
                self.stack.close()
        self.assertIsNone(producer_module.selected_module_selfhost_producer())

    def test_machine_claims_execution_and_shared_outputs_do_not_expand_object_authority(self):
        selected = self.select()
        service, session = self.session("work")
        candidate, _, _ = self.import_candidate(session, self.typed)
        backend = session.read_json(session.manifest["profile_manifests"]["backend"])
        for field in ("target_execution_enabled", "machine_map_available", "evaluate_supported",
                      "adopt_supported", "rollback_supported", "slot_invocation_supported"):
            self.assertIs(backend[field], False)
        with patch.object(selfhost, "_run", side_effect=AssertionError("unexpected compiler")) as compiler:
            subject = {"kind": "native_artifact", "backend_profile": session.backend,
                       "native_artifact": candidate, "build_receipt": candidate}
            for claim in ("encoding_check", "lowering_refinement"):
                reply = session.client.call("hia_verify", session.arguments(candidate=candidate,
                    base_program=None, validation_profile=session.profiles["validation"],
                    subject=subject, claims=[claim]), expected_status="rejected")
                self.assertEqual(reply["error"]["code"], "E_HIA_MODULE_SELFHOST_PROFILE")
            verified = session.verify(candidate)
            rejected = session.client.call("hia_emit", session.arguments(candidate=candidate,
                backend_profile=session.backend, output_kind="shared",
                codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                verification_receipts=[verified["verification_receipt"]]),
                expected_status="rejected")
            self.assertEqual(rejected["error"]["code"], "E_HIA_MODULE_SELFHOST_PROFILE")
            compiler.assert_not_called()


if __name__ == "__main__":
    unittest.main()
