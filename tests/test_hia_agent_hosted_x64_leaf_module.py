"""Ordinary selected Worker adapter and independent actual object proof."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import wire
from hepta.hia_hosted_x64_leaf_module_producer import (
    FIELD, VALIDATION_FIELD, KIND, PROFILE, PLAN_SCHEMA, VALIDATION_PROFILE,
    HostedX64LeafModulePlanProducer, hosted_x64_leaf_module_plan_scope,
)
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "tests/fixtures/hia_host_region/scalars.hepta").read_text()
EXPECTED = "ed3f100935a1bf8327c65cb24e47cea66e032a93883511855116ee1e29477326"


class X64AgentPlanTests(unittest.TestCase):
    def prepare(self, session):
        example = session.read_json(session.manifest["resources"]["examples"])
        session.freeze({**example["workload"], "entry": "hia_region_fold"}, objective=example["objective"],
                       budget={"max_native_wall_ms": 60000})
        candidate = session.import_program(SOURCE, format="hia-asm.v1")
        proof = session.verify(candidate)
        self.assertEqual(proof[FIELD], PROFILE)
        self.assertNotIn(VALIDATION_FIELD, proof)
        plan = {"schema": PLAN_SCHEMA, "profile": PROFILE, "core_sha256": sha256(session.read(candidate)).hexdigest(),
          "functions": {"hia_region_fold": [{"op": "lea64", "dst": "rax", "base": "rdi", "index": "rsi"}, {"op": "ret"}],
            "hia_region_byte": [{"op": "lea32", "dst": "rax", "base": "rdi", "index": "rsi"},
                {"op": "zext8", "dst": "rax", "src": "rax"}, {"op": "ret"}]}}
        args = session.arguments(candidate=candidate, backend_profile=session.backend, output_kind="object",
            codegen={"kind": KIND, "plan_profile": session.profiles["plan"], "plan": session.artifact(plan)},
            verification_receipts=[proof["verification_receipt"]])
        return candidate, plan, args

    def check_result(self, session, response, plan):
        self.assertEqual(response["status"], "completed", response)
        result = response["result"]
        self.assertEqual(result[FIELD], PROFILE)
        self.assertEqual(result[VALIDATION_FIELD], VALIDATION_PROFILE)
        self.assertFalse(result["linker_used"] or result["native_execution_observed"] or result["adopted"])
        self.assertEqual(sha256(session.read(result["native_artifact"])).hexdigest(), EXPECTED)
        receipt = session.read_json(result["build_receipt"])
        self.assertEqual(receipt["machine_plan"], plan)
        self.assertEqual(receipt["native_build"]["machine_plan_sha256"],
                         sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest())
        report = receipt["native_build"]["producer_receipt"]["supplied_object_validation"]
        self.assertEqual(report["object_binding"]["object_sha256"], EXPECTED)
        self.assertEqual(report["object_binding"]["text_bytes"], 12)
        self.assertEqual(set(report["entries"]), set(plan["functions"]))
        self.assertTrue(report["ok"])
        self.assertFalse(report["scope"]["execution_authorized"])
        for row in report["entries"].values():
            self.assertEqual([o["result"] for o in row["obligations"]], ["sat", "unsat", "unsat"])

    def test_local_refusals_and_retained_replay(self):
        with tempfile.TemporaryDirectory() as td, hosted_x64_leaf_module_plan_scope(PROFILE):
            service = HIAAgentService(Path(td))
            session = Session(ToolClient(service.call), prefix="x64-local")
            candidate, plan, args = self.prepare(session)
            bad_plan = deepcopy(plan)
            bad_plan["functions"]["hia_region_byte"][0] = {"op": "imm32", "dst": "rax", "value": 1}
            bad = session.arguments(candidate=candidate, backend_profile=session.backend, output_kind="object",
                codegen={**args["codegen"], "plan": session.artifact(bad_plan)},
                verification_receipts=args["verification_receipts"])
            for codegen, receipts, output in (
                ({"kind": "canonical", "lowering_profile": session.profiles["lowering"]}, args["verification_receipts"], "object"),
                (args["codegen"], [], "object"),
                (args["codegen"], args["verification_receipts"], "shared"),
                ({**args["codegen"], "kind": "explicit_scalar_leaf"}, args["verification_receipts"], "object")):
                invalid = session.arguments(candidate=candidate, backend_profile=session.backend,
                    output_kind=output, codegen=codegen, verification_receipts=receipts)
                self.assertEqual(service.call("hia_emit", invalid)["status"], "rejected")
            rejected = service.call("hia_emit", bad)
            self.assertEqual(rejected["status"], "rejected", rejected)
            self.assertEqual(service.store.db.execute("SELECT COUNT(*) FROM artifacts WHERE kind IN ('native','build-object','build-receipt')").fetchone()[0], 0)
            for tool in ("hia_evaluate", "hia_adopt", "hia_rollback", "hia_slot_status"):
                self.assertEqual(service.call(tool, {})["status"], "rejected")
            with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("fallback")):
                response = service.call("hia_emit", args)
            self.check_result(session, response, plan)
            service.close()
            with patch.object(HostedX64LeafModulePlanProducer, "build", side_effect=AssertionError("re-emission")), \
                 patch("hepta.hia_x64_scalar_leaf_module_plan.validate_x64_leaf_module_object", side_effect=AssertionError("re-solve")):
                replay = HIAAgentService(Path(td))
                self.assertEqual(replay.call("hia_emit", args), response)
                replay.close()

    def test_worker_selected_actual_scope(self):
        with tempfile.TemporaryDirectory() as td:
            base = [sys.executable, "-B", "-m", "hepta.hia_agent_worker",
                    "--hosted-x64-scalar-leaf-module-plan-profile", PROFILE]
            identities = json.loads(subprocess.run([*base, "--installation-manifest"], cwd=ROOT,
                capture_output=True, timeout=25, check=True).stdout)
            cmd = [*base, "--state-root", td, "--request-json-stdin"]
            for kind in ("worker", "backend", "catalog"):
                cmd += ["--expected-" + kind + "-sha256", identities[kind + "_sha256"]]
            def invoke(tool, arguments):
                request = {"schema": "hia-agent-worker-request-v1", "tool": tool, "arguments": arguments,
                           "profile_sha256": sha256(wire(PROFILE)).hexdigest(), "catalog_sha256": identities["catalog_sha256"]}
                request["request_sha256"] = sha256(wire(request)).hexdigest()
                proc = subprocess.run(cmd, input=wire(request), cwd=ROOT, capture_output=True, timeout=60, check=True)
                report = json.loads(proc.stdout)
                self.assertTrue(report["complete"])
                self.assertEqual(report["request_sha256"], request["request_sha256"])
                self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
                return report["response"]
            session = Session(ToolClient(invoke), prefix="worker-x64")
            _, plan, args = self.prepare(session)
            response = invoke("hia_emit", args)
            self.check_result(session, response, plan)
            self.assertEqual(invoke("hia_emit", args), response)
            for tool in ("hia_evaluate", "hia_adopt", "hia_rollback", "hia_slot_status"):
                self.assertEqual(invoke(tool, {})["status"], "rejected")
            mixed = subprocess.run([*base, "--native-helpers-manifest", "unopened", "--installation-manifest"],
                cwd=ROOT, capture_output=True, timeout=25)
            self.assertNotEqual(mixed.returncode, 0)


if __name__ == "__main__":
    unittest.main()
