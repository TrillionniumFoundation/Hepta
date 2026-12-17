#!/usr/bin/env python3
"""Local contract preflight only: no Rust server, SSH or candidate execution.

Exercise the new fixture/profile/proof readers and retained-metadata negative
control against an exact selected Hepta source. This is not the MCP smoke and
cannot qualify its transport, fresh remote worker or native lease observations.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hepta", "runtime-source", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--expected-hepta-source", required=True)
    parser.add_argument("--expected-runtime-source", required=True)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith(("HEPTA_HIA_", "HIA_TRANSPORT_")):
            del os.environ[key]
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    hepta = args.hepta.resolve()
    spec = importlib.util.spec_from_file_location("scalar_calls_smoke", Path(__file__).with_name("run.py"))
    smoke = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(smoke)
    helper, fixture_sha = smoke.load_fixture(args.runtime_source.resolve(), args.expected_runtime_source)
    service = client = None
    report = {"schema": "hepta.scalar-calls-mcp-contract-preflight.v1", "status": "HOLD", "checks": {},
              "scope": {"Rust_MCP_calls": 0, "SSH_calls": 0, "candidate_native_calls": 0,
                        "transport_qualified": False, "native_lease_qualified": False}}
    try:
        report["hepta_source"] = helper.source_identity(hepta, args.expected_hepta_source)
        report["reused_fixture_sha256"] = fixture_sha
        helper.prepare_source_imports([hepta], output / "import-cache")
        sys.path.insert(0, str(hepta))
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_program_runtime import execute_program
        from tools.hia_agent_native_qualification import Session, ToolClient
        files = output / "files"
        files.mkdir(mode=0o700)
        state = output / "state"
        service = HIAAgentService(state, artifact_roots=(files,))
        client = ToolClient(service.call, catalog_path=hepta / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
        session = Session(client, prefix="new-mcp-smoke-local-contract")
        report["profile"] = smoke.selected_profile(session)
        report["checks"]["actual_explicit_direct_profile_read"] = True
        document = smoke.fixture_document()
        report["Core_observations"] = []
        for value in (0, 35, 0xffffffff):
            result = execute_program(document, "entry", [value])
            smoke.require(result["status"] == "returned" and result["values"] == [(value + 2) & 0xffffffff],
                          "new fixture differs from its independent wrapping-add oracle")
            report["Core_observations"].append(result)
        report["checks"]["original_last_export_fixture_and_wrap_oracle"] = True
        session.freeze({"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0, "repetitions": 1,
            "cases": [{"function": "entry", "arguments": [35],
                       "expected": {"status": "returned", "values": [37]}}]},
            objective={"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                "required_claims": ["core_admission", "lowering_refinement"], "allow_unchanged": True,
                "min_improvement_ratio": 0.0})
        candidate = session.import_program(document)
        admitted = session.verify(candidate)
        built = session.emit(candidate, receipts=[admitted["verification_receipt"]])
        args_verify = session.arguments(candidate=candidate, base_program=None,
            validation_profile=session.profiles["validation_scalar_calls"], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": session.backend,
                     "native_artifact": built["native_artifact"], "build_receipt": built["build_receipt"]})
        response = client.call("hia_verify", args_verify)
        report["proof"] = smoke.checked_proof(session, response, built)
        report["checks"]["new_proof_reader_matches_actual_final_export"] = True
        wrong = smoke.wrong_method_fixture(service, response["result"]["verification_receipt"])
        report["controlled_wrong_method"] = wrong
        old = dict(args_verify, request_key=session.key("old"), validation_profile=session.profiles["validation"])
        unsupported = client.result("hia_verify", old)
        smoke.require(unsupported["checks"][0]["status"] == "unsupported", "default profile no longer refuses calls")
        before = smoke.budget_observation(state, session.context)
        report["rejections"] = {}
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("unproved candidate executed")):
            for name, refs, code in (
                ("missing_proof", [admitted["verification_receipt"]], "E_HIA_CLAIM_REQUIRED"),
                ("default_unsupported", [admitted["verification_receipt"], unsupported["verification_receipt"]], "E_HIA_CLAIM_REQUIRED"),
                ("wrong_method", [admitted["verification_receipt"], wrong["receipt"]], "E_HIA_PROOF_SCOPE"),
            ):
                denied = client.call("hia_evaluate", session.arguments(baseline_artifact=built["native_artifact"],
                    candidate_artifact=built["native_artifact"], build_receipt=built["build_receipt"],
                    verification_receipts=refs), expected_status="rejected")
                smoke.require(denied["error"]["code"] == code, "control rejected for an unrelated reason")
                report["rejections"][name] = denied
        after = smoke.budget_observation(state, session.context)
        smoke.require(before == after and before["used_native_ns"] == "0" and before["owner"] is None,
                      "rejected controls acquired or consumed native execution budget")
        report["negative_budget"] = {"before": before, "after": after}
        report["checks"]["wrong_method_and_missing_proof_refused_before_candidate_execution"] = True
        report["installation"] = service.identities
        report["status"] = "PASS"
    except BaseException as exc:
        report["error"] = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
    finally:
        if client is not None:
            report["calls"] = client.records
        if service is not None:
            service.close()
        helper.write_json(output / "report.json", report)
    print(json.dumps({"status": report["status"], "checks": report["checks"], "scope": report["scope"]}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
