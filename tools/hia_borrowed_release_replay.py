"""Independently replay retained Worker SMT2 queries without running the submitted ELF."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile

import z3
from hepta.hia_agent_store import AgentStore, wire
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS
from hepta.hia_scalar_call_execution_scope import BORROWED_PROFILES, BORROWED_RANGES
from tools.qualify_hia_agent_borrowed_execution import SOURCES
from tools.qualify_hia_capability_trace import checkout_identity


def check(value, message):
    if not value:
        raise ValueError(message)


def replay(store, rows, validation, prefix):
    obligations = validation["obligations"]
    check(validation["status"] == "smt_validated" and validation["complete"] and
          len(obligations) == len(rows) == len(ARTIFACT_OBLIGATIONS) == 5, "incomplete obligations")
    digests = []
    for query, row, expected in zip(rows, obligations, ARTIFACT_OBLIGATIONS):
        data, _ = store.get(query["artifact"], kind="machine-validation-query")
        check(sha256(data).hexdigest() == query["sha256"] == row["query_sha256"]
              and (row["name"], row["result"]) == expected and row["expected"] == expected[1]
              and query["name"] == prefix + row["query_file"], "query subject or digest mismatch")
        solver = z3.Solver(ctx=z3.Context())
        solver.set(timeout=60000)
        solver.from_string(data.decode("utf8"))
        check(str(solver.check()) == expected[1], "fresh solver replay differs")
        digests.append(query["sha256"])
    return digests


def inspect(folder, profile, *, checkout, manifest, manifest_pin, image_pin):
    """Replay the newly run qualification with independent solver contexts."""
    check(profile in BORROWED_PROFILES, "unknown borrowed profile")
    raw = (folder / "report.json").read_bytes()
    report = json.loads(raw)
    check(report["source_checkout"] == checkout == checkout_identity(checkout["head"], required_sources=SOURCES),
          "unexpected source checkout")
    check(report["machine_encoding"]["manifest_sha256"] == manifest_pin == sha256(manifest.read_bytes()).hexdigest()
          and report["machine_encoding"]["image_sha256"] == image_pin
          and report["execution_profile"] == profile and report["acceptance_profile"]["id"] == "hia-checked-release-v1"
          and report["complete"] is True and report["runtime_mcp_qualified"] is False, "profile mismatch")
    expected = bytes.fromhex("0102030405060708") if profile == BORROWED_RANGES else (17).to_bytes(8, "big")
    check(report["target_buffer_sha256"] == sha256(expected).hexdigest()
          and report["actual_owned_children"] == 3 and report["retained_execution_queries"] == 45
          and report["original_native_cap_ms"] == 10000 and report["original_memory_cap_bytes"] == 536870912,
          "borrowed execution limits or output differ")
    check(report["missing_proof_rejected"] == "E_HIA_CLAIM_REQUIRED"
          and report["released_lease_rejected"] == "E_HIA_LEASE" and report["durable_lease_reopened"]
          and report["adopted"] == {"epoch":"1", "generation":"1"} and report["restored"] == {"epoch":"2", "generation":"0"},
          "lifecycle incomplete")
    processes = sorted(folder.glob("worker-*/process.json"))
    check(len(processes) == report["worker_requests"] == 27, "missing Worker processes")
    request_groups, originals = {}, []
    records = json.loads((folder / "tool-records.json").read_bytes())
    selection = ["--borrowed-word-execution-profile", profile, "--borrowed-word-encoding-manifest",
                 str(manifest), "--borrowed-word-encoding-manifest-sha256", manifest_pin,
                 "--state-root", str(folder / "state"), "--request-json-stdin"]
    for field in ("worker", "backend", "catalog"):
        selection += ["--expected-" + field + "-sha256", report["installation"][field + "_sha256"]]
    profile_pin = sha256(wire({"execution_profile": profile, "installation": report["installation"]})).hexdigest()
    for path, record in zip(processes, records, strict=True):
        process = json.loads(path.read_bytes())
        directory = path.parent
        request = json.loads((directory / "stdin.json").read_bytes())
        raw_out = (directory / "stdout.bin").read_bytes()
        response = json.loads(raw_out)
        check(process["returncode"] == 0 and not process["timed_out"] and (directory / "stderr.bin").read_bytes() == b""
              and sha256(raw_out).hexdigest() == process["stdout_sha256"], "incomplete process")
        check(process["command"][1:] == ["-B", "-E", "-s", "-m", "hepta.hia_agent_worker", *selection]
              and process["stderr_sha256"] == sha256(b"").hexdigest()
              and process["timeout_seconds"] == 60 and process["timed_out"] is False
              and response["profile_sha256"] == request["profile_sha256"] == profile_pin
              and response["response"] == record["response"] and request["arguments"] == record["arguments"]
              and request["tool"] == record["tool"], "worker command, selection or logical record differs")
        request_id = request.pop("request_sha256")
        check(sha256(wire(request)).hexdigest() == request_id == response["request_sha256"]
              and request["tool"] == response["tool"] and response["complete"]
              and all(report["installation"][k] == response[k] for k in ("worker_sha256", "backend_sha256", "catalog_sha256")),
              "Worker envelope mismatch")
        originals.append(process["stdout_sha256"])
        request_groups.setdefault(request_id, []).append(response)
    repeated = [rs[0]["tool"] for rs in request_groups.values() if len(rs) == 2 and rs[0] == rs[1]]
    check(repeated == report["replayed"] == ["hia_emit", "hia_verify", "hia_evaluate", "hia_adopt", "hia_rollback"]
          and len(request_groups) == 22, "missing durable response replay")
    proof, = [rs[0]["response"]["result"]["checks"][0] for rs in request_groups.values()
              if len(rs) == 2 and rs[0]["tool"] == "hia_verify"]
    check(proof["status"] == "proved" and proof["execution_authority_granted"] is False, "bad formal result")
    measurements = json.loads((folder / "measurements.json").read_bytes())
    lease = json.loads((folder / "lease-execution.json").read_bytes())
    check(measurements["outcome"] == "unchanged" and measurements["planned_workload_complete"]
          and lease["lease"]["generation"] == "1", "workload or lease differs")
    with tempfile.TemporaryDirectory(prefix="borrowed-query-replay-") as tmp:
        state = Path(tmp) / "state"
        shutil.copytree(folder / "state", state)
        store = AgentStore(state)
        try:
            evidence, _ = store.get_json(proof["evidence_artifact"], kind="verification-evidence")
            subject = evidence["validation"]["subject"]
            check(subject["final_image_sha256"] == report["native_artifact_sha256"], "wrong formal artifact")
            emitted, = {rs[0]["response"]["result"]["native_artifact"]["sha256"]
                        for rs in request_groups.values() if rs[0]["tool"] == "hia_emit"}
            check(emitted == report["native_artifact_sha256"]
                  and sha256((state / "artifacts" / emitted).read_bytes()).hexdigest() == emitted,
                  "emitted file differs from the proved artifact")
            query_digests = replay(store, evidence["queries"], evidence["validation"], "")
            runs = [measurements["native_runs"][side]["normal"] for side in ("baseline", "candidate")] + [lease["outcome"]]
            pids, timing = set(), []
            for run in runs:
                child = run["report"]
                pids.add(child["worker_pid"])
                timing.append(run["wall_ns"])
                check(run["termination_confirmed"] and run["status"] == "returned" and child["complete"]
                      and child["loaded_before"]["loaded_binding"] == child["loaded_after"]["loaded_binding"]
                      and child["loaded_before"]["loaded_binding"]["exact_live_executable_bytes_observed"]
                      and child["loaded_before"]["loaded_binding"]["exact_sealed_file_bytes_observed"]
                      and child["borrowed_word_execution_profile"] == profile and child["original_child_deadline_met"]
                      and child["observations"][0]["buffers"] == run["buffer_snapshots"][0]["buffers"]
                      and child["observations"][0]["buffers"][-1]["sha256"] == report["target_buffer_sha256"]
                      and len(run["execution_queries"]) == 15, "incomplete original process report")
                for stream in ("stdout", "stderr"):
                    data, _ = store.get(run["execution_process_output"][stream], kind="execution-process-" + stream)
                    check(sha256(data).hexdigest() == run[stream + "_sha256"] and
                          (data == b"" if stream == "stderr" else json.loads(data) == child), "lost original stream")
                for i, phase in enumerate(("preload", "before", "after")):
                    validation = child["validation"] if i == 0 else child["loaded_" + phase]["semantic_validation"]
                    check(validation["subject"] == subject, "execution and formal subjects differ")
                    rows = run["execution_queries"][i * 5:i * 5 + 5]
                    query_digests += replay(store, rows, validation, phase + "/")
            check(len(pids) == 3 and len(query_digests) == 50, "missing child or original query")
        finally:
            store.close()
    return {**{k:report[k] for k in ("execution_profile", "acceptance_profile", "installation", "worker_requests",
        "native_artifact_sha256", "target_buffer_sha256", "complete", "missing_proof_rejected", "adopted", "restored",
        "replayed", "released_lease_rejected", "retained_execution_queries", "durable_lease_reopened",
        "actual_owned_children", "original_memory_cap_bytes", "original_native_cap_ms", "runtime_mcp_qualified")},
        "source_inventory_sha256":checkout["file_inventory_sha256"], "child_wall_ns":timing,
        "report_sha256":sha256(raw).hexdigest(), "fresh_solver_replays":len(query_digests),
        "ordered_query_digest_list_sha256":sha256(wire(query_digests)).hexdigest(),
        "ordered_worker_stdout_digest_list_sha256":sha256(wire(originals)).hexdigest()}
