"""Reduce the completed private MCP run to non-identifying counts and binary identities."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def summary(root):
    raw = (root / "report.json").read_bytes()
    wire = (root / "calls.jsonl").read_bytes()
    d = json.loads(raw)
    require(d["status"] == "PASS" and d["cleanup_errors"] == [] and
            all(v is True for v in d["checks"].values()), "not a successful completed run")
    journal = list(map(json.loads, wire.splitlines()))
    replies = [r for r in journal if r.get("phase") == "response"]
    counts = Counter(r["tool"] for r in d["calls"])
    require([r["tool"] for r in replies] == [r["tool"] for r in d["calls"]] and
            counts == Counter(r["tool"] for r in journal if r.get("phase") == "intent"), "tool journal")
    admin = Counter(r["tool"] for r in journal if r.get("phase") == "owner_response")
    sessions = [x["returncode"] for x in d["transport_sessions"]]
    require(sessions == [0, 0, 0], "sessions")
    jobs = d["final_owned_jobs"]
    require(len(jobs) == len({j["job_id"] for j in jobs}) and all(
        j["state"] == "succeeded" and j["exit_code"] == 0 and j["terminal_publication_confirmed"] is True
        for j in jobs), "job accounting")
    subjects = {}
    for tag, data in d["subjects"].items():
        binary = (root / (tag + ".o")).read_bytes()
        ref = d["expected_object_observations"]["complete" if tag == "complete" else "word"]
        emitted = data["emission"]
        receipt = data["build_receipt"]["native_build"]["producer_receipt"]
        require(sha256(binary).hexdigest() == ref["sha256"] == data["object_sha256"] ==
                receipt["artifact_sha256"] == emitted["native_artifact"]["sha256"] and
                len(binary) == ref["bytes"] == data["object_bytes"] == receipt["artifact_bytes"]
                and emitted["codegen_backend"] == "hia-selfhost"
                and all(emitted[k] is False for k in ("llvm_codegen_used", "external_assembler_used",
                    "linker_used", "native_execution_observed", "adopted")), "object receipt")
        evidence = data["encoding"]["evidence"]
        require(evidence["method"] == "complete_native_rederivation" and evidence["bytes_equal"] is True
                and evidence["object_identity_equal"] is True and
                evidence["native_build"]["producer_receipt"]["artifact_sha256"] == ref["sha256"],
                "native rederivation")
        require(data["encoding"]["result"]["checks"][0]["status"] == data["admission"]["checks"][0]["status"]
                == "proved", "encoding or Core checks")
        row = {k: data[k] for k in ("canonical_core_bytes", "canonical_core_sha256",
               "compiler_wire_sha256", "object_bytes", "object_sha256", "generated_object_invocations")}
        row.update(backend=emitted["codegen_backend"], actual_file_matches_receipt=True)
        if tag in ("word", "complete"):
            for phase in ("controller_restart", "fresh_worker"):
                result = data[phase]
                row[phase] = {k: result[k] for k in ("exact_worker_receipt_equal",
                    "exact_response_equal", "new_codegen_claimed")}
                row[phase]["same_owner"] = result["owner_id"] == result["original_owner_id"]
        subjects[tag] = row
    phases = {}
    for phase, case in d["refusal_phases"].items():
        phases[phase] = {k: case[k] for k in ("context_elapsed_ns", "old_context_renewed",
            "canonical_core_sha256", "object_sha256", "generated_object_invocations")}
        phases[phase]["codes"] = {k: r["error"]["code"] for k, r in case["rejections"].items()}
    return {"hepta": d["sources"]["hepta"]["commit"], "runtime": d["sources"]["runtime"]["commit"],
            "raw_report_sha256": sha256(raw).hexdigest(), "raw_journal_sha256": sha256(wire).hexdigest(),
            "reducer_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "status": d["status"], "runtime_binary_sha256": d["runtime_binary_sha256"],
            "checks": d["checks"], "scope": d["scope"], "elapsed_ns": d["elapsed_ns"],
            "calls": len(d["calls"]), "by_tool": dict(counts), "owner_responses": dict(admin),
            "final_tracked_successes": len(jobs), "cleanup_errors": len(d["cleanup_errors"]),
            "manifest_sha256": d["native_json_selection"]["manifest_sha256"],
            "catalog_sha256": d["wire_catalog"]["sha256"], "session_exit_codes": sessions,
            "subjects": subjects, "refusal_phases": phases, "environment_profile": d["environment_profile"]}


if __name__ == "__main__":
    print(json.dumps(summary(Path(sys.argv[1])), ensure_ascii=False, indent=2, sort_keys=True))
