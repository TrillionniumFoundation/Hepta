"""Run actual native response-to-audit classification and baseline controls.

These state-machine fixtures execute full response and JSON images. They do
not publish audit files, run public requests, or qualify a complete controller.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time


ROOT = Path(__file__).resolve().parents[1]


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def qualify(bootstrap, prior_bundle, output):
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools import generate_hia_mcp_job_control_v1 as author
    from tools.generate_hia_mcp_service_owner_common import SLOT
    from tools.qualify_hia_mcp_job_control_v1_components import State, require
    from tools.qualify_hia_mcp_request_history_seed import HistorySeeds

    started = time.monotonic()
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.job-control-audit-completion-component.v1",
              "passed": False, "public_endpoint_executed": False,
              "durable_audit_publication_qualified": False, "whole_cold_qualified": False,
              "cases": [], "images": {}, "sources": {},
              "scope": "actual full native response and JSON images with explicit state fixtures"}
    prior_raw = (prior_bundle / "qualification.json").read_bytes()
    prior = json.loads(prior_raw)
    require(prior["passed"] is True and prior["base_source"] == author.BASE_SOURCE,
            "prior bundle is not the exact qualified component construction")
    report["prior_construction"] = pin(prior_raw)
    seeds = HistorySeeds(ROOT, bootstrap, output / "construction")
    paths = {}
    try:
        for name, relative in (("current", "examples/hia_bootstrap/mcp_jobs_v1_service_response.hepta"),
                               ("original", "examples/hia_bootstrap/mcp_service_response.hepta")):
            raw = (ROOT / relative).read_bytes()
            if name == "current":
                require(raw == author.outputs()[relative], "current authored response differs")
            image = seeds.compile(raw, "div-word")
            path = output / (name + ".flat")
            path.write_bytes(image)
            paths[name] = path
            report["sources"][relative] = pin(raw)
            report["images"][name] = pin(image)
        for name, relative, filename in (
                ("prior", "examples/hia_bootstrap/mcp_jobs_v1_service_response.hepta", "mcp_jobs_v1_service_response.flat"),
                ("json", "examples/hia_bootstrap/mcp_service_json.hepta", "mcp_service_json.flat")):
            image = (prior_bundle / filename).read_bytes()
            require(pin(image) == prior["sources"][relative]["image"], "prior native image binding differs")
            if name == "json":
                require(pin((ROOT / relative).read_bytes()) == prior["sources"][relative]["source"],
                        "original JSON source changed")
                report["sources"][relative] = prior["sources"][relative]["source"]
            else:
                report["prior_response_source"] = prior["sources"][relative]["source"]
            paths[name] = prior_bundle / filename
            report["images"][name] = pin(image)

        def execute(image, raw, mode, role=17, kind=2):
            if not isinstance(raw, bytes):
                raw = json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
            state = State(NativeHiaJsonImage, {"response": paths[image], "json": paths["json"]})
            try:
                state.put(author.S_MODE, mode)
                state.put(author.S_UNWRAPPED, int(mode != 0))
                state.bind(author.S_OUTER_TOOL, 1 << 20, b"hia_job_cancel_v1" if mode == 2 else b"hia_job_status_v1")
                state.put(264, role)
                state.put(280, kind)
                state.put(456, 1)
                state.bind(SLOT["response"], 112 << 20, raw)
                require(state.invoke("response") == 4 and state.get(0) == 20,
                        "response did not request its original JSON decoder")
                decoded = state.pure("json")
                require(state.invoke("response") == 6 and state.get(16) == 9 and state.get(0) == 0
                        and state.get(1920) == 2 and state.get(1992) == 5 and state.get(2000) == 21,
                        "response did not use the original audit completion transition")
                return {"completion": state.get(464), "decode_status": decoded}
            finally:
                state.close()

        def record(name, raw, mode, expected, *, kind=2):
            result = execute("current", raw, mode, kind=kind)
            require(result["completion"] == expected, "native completion differs: " + name)
            report["cases"].append({"case": name, "mode": mode, "expected_completion": expected,
                                     "actual": result, "passed": True})

        mismatch = {"contract_version": author.CONTRACT, "status": "rejected", "operation": None,
                    "error": {"code": "HIA_JOB_OPERATION_MISMATCH", "automatic_operation_retry": False}}
        prior_failure = execute("prior", mismatch, 2)
        require(prior_failure["completion"] == 0, "original observed audit mismatch was not reproduced")
        report["original_failure_reproduced"] = prior_failure

        for mode in (1, 2):
            for code in ("HIA_JOB_BINDING_NOT_FOUND", "HIA_JOB_OPERATION_MISMATCH",
                         "HIA_JOB_CONTROL_UNSUPPORTED_TRANSPORT"):
                record(str(mode) + "/proved-refusal/" + code,
                       {**mismatch, "error": {"code": code, "automatic_operation_retry": False}}, mode, 2)
            for code in ("HIA_JOB_CONTROL_OUTCOME_UNKNOWN", "HIA_JOB_OPERATION_MISMATCH_SUFFIX", "other"):
                record(str(mode) + "/unknown-outcome/" + code,
                       {**mismatch, "error": {"code": code, "automatic_operation_retry": False}}, mode, 0)
            record(str(mode) + "/completed-dispatch", {"contract_version": author.CONTRACT,
                   "status": "completed", "result": {"terminal_publication_confirmed": False}}, mode, 1)
            record(str(mode) + "/unadmitted-contract", {**mismatch, "contract_version": "other"}, mode, 0)
            record(str(mode) + "/accepted-is-not-this-contract", {**mismatch, "status": "accepted"}, mode, 0)
            record(str(mode) + "/missing-error", {key: value for key, value in mismatch.items() if key != "error"}, mode, 0)
            record(str(mode) + "/malformed-error", {**mismatch, "error": []}, mode, 0)
            record(str(mode) + "/missing-no-retry", {**mismatch, "error": {"code": "HIA_JOB_OPERATION_MISMATCH"}}, mode, 0)
            record(str(mode) + "/retry-is-not-false", {**mismatch, "error": {
                   "code": "HIA_JOB_OPERATION_MISMATCH", "automatic_operation_retry": True}}, mode, 0)
            record(str(mode) + "/numeric-no-retry", {**mismatch, "error": {
                   "code": "HIA_JOB_OPERATION_MISMATCH", "automatic_operation_retry": 0}}, mode, 0)
            record(str(mode) + "/wrong-reply-kind", mismatch, mode, 0, kind=4)
            record(str(mode) + "/malformed-json", b'{"status":', mode, 0)
            duplicate = (b'{"contract_version":"hepta.hia.job-control.v1","status":"rejected",'
                         b'"error":{"code":"HIA_JOB_OPERATION_MISMATCH","code":"HIA_JOB_OPERATION_MISMATCH",'
                         b'"automatic_operation_retry":false}}')
            record(str(mode) + "/duplicate-code", duplicate, mode, 0)

        for role in range(1, 16):
            for status in ("completed", "accepted", "rejected", "unknown", None):
                raw = {} if status is None else {"status": status}
                for kind in ((2, 4) if role == 12 else (2,)):
                    original = execute("original", raw, 0, role, kind)
                    current = execute("current", raw, 0, role, kind)
                    require(current == original, "original route completion semantics changed")
                    report["cases"].append({"case": "original-route-preservation", "role": role,
                                             "status": status, "kind": kind,
                                             "original": original, "current": current, "passed": True})
        for relative, identity in report["sources"].items():
            require(pin((ROOT / relative).read_bytes()) == identity, "source changed during native controls")
        for name, path in paths.items():
            require(pin(path.read_bytes()) == report["images"][name], "native image changed during controls")
        require((prior_bundle / "qualification.json").read_bytes() == prior_raw, "prior receipt changed")
        report["passed"] = True
        return report
    finally:
        seeds.save()
        report["seconds"] = time.monotonic() - started
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--prior-bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not (sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize):
        raise ValueError("actual native controls require Python -I -B")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cache = args.output.parent / (args.output.name + "-empty-import-cache")
    cache.mkdir(mode=0o700)
    sys.pycache_prefix = str(cache)
    sys.path.insert(0, str(ROOT))
    report = qualify(args.bootstrap, args.prior_bundle, args.output)
    print(json.dumps({"passed": report["passed"], "cases": len(report["cases"]),
                      "seconds": report["seconds"], "original_failure_reproduced": report["original_failure_reproduced"]}))


if __name__ == "__main__":
    main()
