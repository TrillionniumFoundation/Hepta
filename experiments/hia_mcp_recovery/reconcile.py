"""Corroborate read-only HIA manifest observations using existing, completed owner records."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROFILE = "private-local-ssh-v1"
KEY = "parallel:race"
TOOL = "hia_describe"
ARGS = {"section": "manifest", "observation_key": KEY}
READER_SHA256 = "ef479b216a5cac136dd1440cf08ede3e5cbd26a93e73d1be2411ecd6b0003091"
SCENARIO_SHA256 = "74693fe15fc2fe1d508f5188717a1b22333675990f4acf6d654964d7ab304589"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def pin(value):
    return digest(canonical(value))


def read_base(folder):
    path = folder / "review.py"
    require(not path.is_symlink() and not (folder / "qualify.py").is_symlink()
            and digest(path.read_bytes()) == READER_SHA256
            and digest((folder / "qualify.py").read_bytes()) == SCENARIO_SHA256, "parallel reader identity changed")
    return runpy.run_path(str(path))


def terminal(receipt):
    owner = receipt["owner"]
    job = owner["id"]
    status = receipt["status"]
    require(type(job) is str and job and job == status["job_id"] == receipt["capture"]["job_id"]
            and owner["host"] == receipt["capture"]["host"] == "loopback", "original job identity changed")
    require(owner["idempotency_key"] == "hia-agent-" + pin({"tool": TOOL, "key": KEY}), "different owner key")
    require(status["state"] == "succeeded" and type(status["exit_code"]) is int and status["exit_code"] == 0
            and status["terminal_publication_confirmed"] is True and status["output_complete"] is True
            and status["output_durable"] is True and status["timed_out"] is False
            and status["automatic_retry"] is False and status["cancelled"] is False, "unconfirmed terminal owner")
    require(receipt["capture"]["status"] == "COMPLETE"
            and receipt["capture"]["streams"]["stderr"]["retained_bytes"] == 0, "incomplete terminal output")
    require(status["audit_recorded"] is True and status["terminal_publication_protocol"] == 1,
            "missing terminal audit")
    for stream in ("stdout", "stderr"):
        size = receipt["capture"]["streams"][stream]["retained_bytes"]
        require(status["log_bytes"][stream] == {"seen": size, "stored": size}
                and status["log_errors"][stream] is None and status["log_synced"][stream] is True
                and status["log_truncated"][stream] is False, "truncated or undurable job log")
    stdout = receipt["capture"]["streams"]["stdout"]
    cursor = stdout["observation"]
    require(cursor["eof"] is True and cursor["next_offset"] == cursor["size"] == stdout["retained_bytes"] > 0,
            "stdout stopped before EOF")
    return job


def verify_original(entry, response, identity, profile):
    job = terminal(entry)
    worker = entry["worker"]
    require(worker["schema"] == "hia-agent-worker-report-v1" and worker["complete"] is True
            and worker["tool"] == TOOL and all(worker[k] == v for k, v in identity.items()),
            "read-only Worker identity required")
    request = pin({"schema": "hia-agent-worker-request-v1", "tool": TOOL, "arguments": ARGS,
                   "profile_sha256": profile, "catalog_sha256": identity["catalog_sha256"]})
    require(worker["request_sha256"] == request and worker["profile_sha256"] == profile,
            "different request or installation profile")
    domain = worker["response"]
    if response["status"] == "completed":
        require(response == domain and response["result"]["observation_key"] == KEY
                and response["result"]["catalog_sha256"] == identity["catalog_sha256"],
                "unbound completed response")
    else:
        require(response["status"] == "unknown" and response["error"]["code"] == "HIA_REQUEST_UNKNOWN"
                and response["error"]["phase"] == "runtime_observation"
                and response["error"]["retry_action"] == "observe_original", "unrelated controller failure")
        operation = response["operation"]
        require(operation["host"] == "loopback" and operation["job_id"] == job
                and operation["request_sha256"] == request and response["request_id"] == "hia_" + request,
                "different owner operation")
        require(domain["status"] == "rejected" and domain["error"]["code"] == "E_HIA_REQUEST_UNKNOWN"
                and domain["error"]["phase"] == "admission"
                and domain["error"]["retry_action"] == "observe_original",
                "only a journal reservation can be corroborated")
    return job, request


def correlate(report, profile):
    """All four lanes must belong to one verified run. Never join on request_id or key alone."""
    require(report["profile"] == PROFILE, "different environment")
    records = [entry for entry in report["receipts"] if entry["key"] == "race"]
    phases = {(entry["round"], entry["lane"]): entry for entry in records}
    require(len(records) == len(phases) == 8, "missing or duplicate race receipts")
    rounds = [row for row in report["rounds"] if row["label"].startswith("race-")]
    require([r["label"] for r in rounds] == ["race-original", "race-retry", "race-restart"]
            and all(r["keys"] == ["race"] * 4 for r in rounds), "missing race controls")
    responses = rounds[0]["responses"]
    require(len(responses) == 4 and all(r["responses"] == responses for r in rounds),
            "controller response changed on retry or restart")
    jobs, observed, confirmed = set(), [], []
    owner_requests, request_ids = set(), set()
    for lane, response in enumerate(responses):
        initial, restart = phases[("initial", lane)], phases[("restart", lane)]
        for field in ("owner", "status", "worker", "capture"):
            require(canonical(initial[field]) == canonical(restart[field]), "original terminal evidence changed")
        job, request = verify_original(initial, response, report["installation"], profile)
        require(job not in jobs, "owner identity reused")
        jobs.add(job)
        owner_requests.add(request)
        request_ids.add(initial["worker"]["response"]["request_id"])
        observed.append((job, response, initial))
        if response["status"] == "completed":
            confirmed.append((job, response, initial))
    require(len(owner_requests) == len(request_ids) == 1, "mixed requests")
    require(confirmed, "no completed peer in this exact request group")
    peer = confirmed[0][1]
    require(all(canonical(result) == canonical(peer) for _, result, _ in confirmed)
            and len({item["capture"]["streams"]["stdout"]["sha256"] for _, _, item in confirmed}) == 1,
            "conflicting completed peers")
    return observed, peer, owner_requests.pop()


def owner_summary(job, response, entry):
    return {
        "original_job_sha256": digest(job.encode("utf-8")),
        "terminal_record_sha256": pin(entry["status"]),
        "worker_stdout_sha256": entry["capture"]["streams"]["stdout"]["sha256"],
        "controller_status": response["status"],
        "worker_status": entry["worker"]["response"]["status"],
    }


def lookup(observed, peer, request, job_id, request_sha256, include_result=False):
    require(request == request_sha256, "request digest does not identify this run")
    selected = [row for row in observed if row[0] == job_id]
    require(len(selected) == 1 and selected[0][1]["status"] == "unknown",
            "expected one uncertain original job")
    result = {
        "original": owner_summary(*selected[0]), "request_sha256": request,
        "peer_response_sha256": pin(peer),
        "corroborating_jobs": [owner_summary(*row) for row in observed if row[1]["status"] == "completed"],
        "original_changed": False, "execution_authority": False,
    }
    if include_result:
        result["peer_response"] = peer
    return result


def owner_reply(response):
    result = response["result"]
    require(result.get("isError") is False, "readback RPC error")
    if "structuredContent" in result:
        return result["structuredContent"]
    content = result["content"]
    require(len(content) == 1 and content[0]["type"] == "text", "ambiguous owner reply")
    return json.loads(content[0]["text"])


def check_live(root, report, observed):
    raw = (root / "readback.json").read_bytes()
    audit = json.loads(raw)
    require(audit["status"] == "PASS" and len(audit["lanes"]) == 4, "incomplete readback")
    require(len({row["pid"] for row in report["sessions"] + audit["lanes"]}) == 12,
            "readback requires four fresh controllers")
    total = 0
    for index, row in enumerate(audit["lanes"]):
        job, _, receipt = observed[index]
        expected = sorted({item["owner"]["id"] for item in report["receipts"] if item["lane"] == index})
        require(row["lane"] == index and row["before"] == row["after"] == expected,
                "recovery changed an owner inventory")
        require(canonical(row["status"]) == canonical(receipt["status"]), "fresh terminal status changed")
        require(row["capture"] == receipt["capture"], "fresh Worker output changed")
        calls = row["calls"]
        require(calls == ["process_list", "process_status"] + ["process_read"] * row["capture"]["read_calls"]
                + ["process_list"], "unexpected operation in recovery")
        protocol = row["protocol"]
        require(len(protocol) == 1 + len(calls) and protocol[0]["request"]["method"] == "initialize",
                "missing or unexpected readback transcript")
        streams = {"stdout": bytearray(), "stderr": bytearray()}
        for tool, frame in zip(calls, protocol[1:]):
            request, response = frame["request"], frame["response"]
            require(request["method"] == "tools/call" and request["id"] == response["id"]
                    and response["result"].get("isError") is not True, "unbound readback response")
            params = request["params"]
            args = {"host": "loopback"}
            reply = owner_reply(response)
            if tool != "process_list":
                args["job_id"] = job
            if tool == "process_list":
                require(reply["inventory_complete"] is True and reply["total"] == len(expected)
                        and sorted(item["id"] for item in reply["jobs"]) == expected, "inventory RPC changed")
            elif tool == "process_status":
                require(canonical(reply) == canonical(receipt["status"]), "terminal status RPC changed")
            elif tool == "process_read":
                args["limit"] = 16384
                require(reply["job_id"] == job, "read RPC returned a different job")
                for channel, data in streams.items():
                    part = reply[channel]
                    args[channel + "_offset"] = len(data)
                    chunk = bytes.fromhex(part["bytes_hex"])
                    require(part["offset"] == len(data) and 0 <= len(chunk) <= args["limit"],
                            "invalid cursor or read length")
                    data.extend(chunk)
                    require(part["next_offset"] == len(data) <= part["size"] <= 512 * 1024
                            and part["eof"] is (len(data) == part["size"]), "read cursor changed")
            require(canonical(params) == canonical({"name": tool, "arguments": args}), "off-scope query")
        path = root / f"readback-{index}" / (job + ".stdout")
        require(path.name == job + ".stdout" and path.resolve() == path.absolute()
                and not streams["stderr"] and path.read_bytes() == streams["stdout"] and digest(streams["stdout"]) ==
                receipt["capture"]["streams"]["stdout"]["sha256"], "fresh stdout differs")
        total += len(calls)
    return {"readback_sha256": digest(raw), "controller_restarts": 4, "read_only_calls": total,
            "new_workers": 0, "inventories_unchanged": True}


def review_one(folder, run, *, live=False, job=None, request=None, expected_report=None, include_result=False):
    raw = (run / "report.json").read_bytes()
    if job is not None:
        require(digest(raw) == expected_report, "selected report differs from its trusted digest")
    baseline = read_base(folder)["summarize"](run)
    require(digest(raw) == baseline["report_sha256"], "report changed during review")
    report = json.loads(raw)
    profile = pin(json.loads((run / "runtime-config-0.json").read_bytes())["hia_worker"])
    rows, peer, request_sha = correlate(report, profile)
    if job is not None:
        return lookup(rows, peer, request_sha, job, request, include_result)
    unknowns = [row for row in rows if row[1]["status"] == "unknown"]
    for original, response, _ in unknowns:
        lookup(rows, peer, request_sha, original, response["operation"]["request_sha256"])
    result = {
        "original_report_sha256": baseline["report_sha256"], "profile_sha256": profile,
        "request_sha256": request_sha, "peer_response_sha256": pin(peer),
        "peer_manifest_sha256": peer["result"]["manifest"]["sha256"],
        "observations": [owner_summary(*row) for row in rows],
        "corroborated_unknowns": len(unknowns), "unknowns_changed": 0,
        "completed_owners": len(rows) - len(unknowns), "execution_authority": False,
    }
    if live:
        evidence = check_live(run, report, rows)
        require(report["readback"] == evidence and report["observer_sha256"] == digest(
            (HERE / "qualify.py").read_bytes()), "readback attestation mismatch")
        result["live"] = {**evidence, "observer_sha256": report["observer_sha256"],
                          **{k: baseline[k] for k in ("sources", "runtime_binary_sha256", "cold_report_sha256",
                                                       "worker_sha256", "ssh_fixture_sha256", "cleanup_sha256")}}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parallel", type=Path, default=HERE.parent / "hia_mcp_parallel")
    parser.add_argument("--live-evidence", action="store_true", help="Require the fresh read-only capture files")
    parser.add_argument("--job-id")
    parser.add_argument("--request-sha256")
    parser.add_argument("--report-sha256")
    parser.add_argument("--include-peer-result", action="store_true", help="Private single-job readback only")
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    if any(x is not None for x in (args.job_id, args.request_sha256, args.report_sha256)) or args.include_peer_result:
        require(len(args.runs) == 1 and args.job_id and args.request_sha256 and args.report_sha256,
                "select one run and the original job, request digest and report digest")
        require(not args.live_evidence, "review the live evidence separately")
    rows = [review_one(args.parallel, run, live=args.live_evidence, job=args.job_id, request=args.request_sha256,
                       expected_report=args.report_sha256, include_result=args.include_peer_result) for run in args.runs]
    if not args.job_id:
        require(len({row["original_report_sha256"] for row in rows}) == len(rows), "duplicate run")
    print(json.dumps(rows, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
