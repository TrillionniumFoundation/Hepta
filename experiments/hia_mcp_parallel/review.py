"""Verify raw private runs offline and print a compact, path-free summary."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
QUALIFIER = HERE / "qualify.py"
app = runpy.run_path(str(QUALIFIER))
require = app["require"]
CLIENTS = app["CLIENTS"]
LANES = range(CLIENTS)
INDEPENDENT = [f"client-{i}" for i in LANES]
ROUNDS = {
    "four-keys": INDEPENDENT,
    "committed-key": ["shared"] * CLIENTS,
    "after-conflict": ["shared"] * CLIENTS,
    "race-original": ["race"] * CLIENTS,
    "race-retry": ["race"] * CLIENTS,
    "recover-unread": ["undelivered"] + ["shared"] * (CLIENTS - 1),
    "restart-independent": INDEPENDENT,
    "restart-shared": ["shared"] * CLIENTS,
    "race-restart": ["race"] * CLIENTS,
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical_digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return sha256(data).hexdigest()


def check_limits(report):
    require(report["exclusive_lock_refused"] is True, "missing controller lock control")
    reason = sha256(b"Error: " + app["LIMIT_FAILURE"] + b"\n").hexdigest()
    require([(item["field"], item["value"]) for item in report["refusals"]] == list(app["BAD_BOUNDS"])
            and all(type(item["code"]) is int and item["code"] > 0 and item["stderr_sha256"] == reason
                    for item in report["refusals"]),
            "missing resource rejection")
    accepted = report["admissions"]
    require([(item["memory_max_bytes"], item["timeout_seconds"]) for item in accepted]
            == list(app["GOOD_BOUNDS"]), "missing exact endpoints")
    for item in accepted:
        calls = [row["request"]["params"]["name"] for row in item["protocol"]
                 if row["request"]["method"] == "tools/call"]
        require(calls == ["process_list"], "endpoint probe must not launch a workload")


def check_rounds(report):
    known, races, windows = {}, [], []
    require([row["label"] for row in report["rounds"]] == list(ROUNDS), "unexpected round sequence")
    for row in report["rounds"]:
        label, keys, values = row["label"], row["keys"], row["responses"]
        require(keys == ROUNDS[label] and len(values) == CLIENTS, label)
        spans = row["intervals"]
        app["require_overlap"](spans)
        windows.append(min(end for _, end in spans) - max(start for start, _ in spans))
        if label.startswith("race-"):
            if label == "race-original":
                races = values
            else:
                require(values == races, "race changed on retry or restart")
            for value in values:
                if value["status"] == "unknown":
                    app["validate_contended"](value)
                else:
                    app["observe_completed"]("race", value, known)
        else:
            app["compare_responses"](keys, values, known)
    require("race" in known and len(known) == CLIENTS + 3, "no confirmed winner or incomplete discovery")
    require(report["contending_observations"] == [value["status"] for value in races], "race summary")
    app["require_overlap"](report["conflict_intervals"])
    conflicts = report["conflicts"]
    require(len(conflicts) == CLIENTS, "missing key conflicts")
    for pair in conflicts:
        request, reply = pair["request"], pair["response"]
        error = reply["error"]
        require(request["id"] == reply["id"] and request["method"] == "tools/call"
                and request["params"] == {"name": app["TOOL"], "arguments": {
                    **app["arguments"]("shared"), "section": "language"}}
                and error["code"] == -32603 and error["data"] == {
                    "code": "HIA_OWNER_UNAVAILABLE", "observation_key": "parallel:shared",
                    "request_key": None, "retry_action": "observe_original", "tool": app["TOOL"]},
                "unexpected observation conflict")
    return known, races, windows


def check_sessions(report):
    sessions = report["sessions"]
    require([s["group"] for s in sessions] == ["initial"] * CLIENTS + ["restart"] * CLIENTS
            and len({s["pid"] for s in sessions}) == 2 * CLIENTS, "controller process reuse")
    for session in sessions:
        records = session["protocol"]
        require(records and records[0]["request"]["method"] == "initialize", "missing MCP handshake")
        for row in records:
            req, res = row["request"], row["response"]
            require(req["id"] == res["id"], "mismatched RPC response")
            if req["method"] == "tools/call":
                require(req["params"]["name"] in {app["TOOL"], "process_list", "process_status", "process_read"},
                        "unexpected tool")
    pipeline = [row for row in sessions[1]["protocol"] if 7001 <= row["request"]["id"] <= 7004]
    require({row["request"]["id"] for row in pipeline} == {7001, 7002, 7003, 7004}
            and len(pipeline) == CLIENTS and all(row["request"]["params"]["arguments"]
            == app["arguments"]("pipelined") for row in pipeline), "pipeline RPC identities")
    require(report["unread_request"]["params"] == {"name": app["TOOL"],
            "arguments": app["arguments"]("undelivered")} and
            all(row["request"]["id"] != report["unread_request"]["id"] for row in sessions[0]["protocol"]),
            "unread reply was consumed")
    return pipeline


def check_pipeline(records, identity, original):
    pending = 0
    for record in records:
        result = record["response"]["result"]
        require(result["isError"] is False, "pipeline returned an MCP error")
        response = result["structuredContent"]
        if response.get("status") == "accepted":
            pending += 1
            operation = response["operation"]
            require(operation["host"] == "loopback" and operation["job_id"] == identity[0]
                    and operation["request_sha256"] == identity[1]
                    and response["request_id"] == "hia_" + identity[1], "unbound pipeline operation")
        else:
            require(response == original and original["status"] == "completed", "unexpected pipeline completion")
    return pending


def check_receipts(root, report, known, races):
    seen, owners = set(), {}
    profile = json.loads((root / "runtime-config-0.json").read_bytes())["hia_worker"]
    require(profile["timeout_seconds"] == 120 and profile["memory_max_bytes"] == 1024**3
            and all(profile[k] == v for k, v in report["installation"].items()), "selected profile")
    controller_states, owner_states = set(), set()
    for i in LANES:
        config = json.loads((root / f"runtime-config-{i}.json").read_bytes())
        require(config["hia_worker"] == profile, "Worker configuration differs")
        controller_states.add(config["state_dir"])
        owner_states.add(config["hosts"]["loopback"]["remote_state_dir"])
    require(len(controller_states) == len(owner_states) == CLIENTS, "owner state reused")
    expected = {(i, key) for i in LANES for key in (INDEPENDENT[i], "shared", "race")}
    expected.update({(0, "undelivered"), (1, "pipelined")})
    for receipt in report["receipts"]:
        i, key, stage = receipt["lane"], receipt["key"], receipt["round"]
        require((i, key) in expected and stage in ("initial", "restart")
                and (stage, i, key) not in seen, "unexpected receipt")
        seen.add((stage, i, key))
        worker = receipt["worker"]
        require(worker["schema"] == "hia-agent-worker-report-v1" and worker["tool"] == app["TOOL"]
                and all(worker[k] == v for k, v in report["installation"].items()), "Worker binding")
        request = {"schema": "hia-agent-worker-request-v1", "tool": app["TOOL"],
                   "arguments": app["arguments"](key), "profile_sha256": canonical_digest(profile),
                   "catalog_sha256": report["installation"]["catalog_sha256"]}
        require(worker["profile_sha256"] == request["profile_sha256"]
                and worker["request_sha256"] == canonical_digest(request), "request binding")
        output = receipt["capture"]["streams"]["stdout"]
        base = root / f"capture-{stage}-{i}-{key}"
        leaf = output["path"]
        require(Path(leaf).name == leaf and not (base / leaf).is_symlink(), "unexpected capture name")
        raw = (base / leaf).read_bytes()
        require(len(raw) == output["retained_bytes"] and sha256(raw).hexdigest() == output["sha256"]
                and json.loads(raw) == worker and receipt["capture"]["streams"]["stderr"]["retained_bytes"] == 0,
                "raw Worker capture differs")
        expected_reply = known.get(key)
        if key == "pipelined":
            expected_reply = worker["response"]
            app["observe_completed"](key, expected_reply, known)
        if key == "race" and races[i]["status"] == "unknown":
            operation = app["validate_contended"](races[i])
            expected_reply = worker["response"]
            require(expected_reply["status"] == "rejected"
                    and expected_reply["error"]["code"] == "E_HIA_REQUEST_UNKNOWN"
                    and expected_reply["error"]["retry_action"] == "observe_original"
                    and operation["job_id"] == receipt["owner"]["id"]
                    and operation["request_sha256"] == worker["request_sha256"], "uncertain operation drift")
        value = app["validate_receipt"](receipt, expected_reply)
        require(receipt["status"]["output_durable"] is True, "non-durable Worker output")
        if (i, key) in owners:
            require(owners[(i, key)] == value, "replaced owner after restart")
        owners[(i, key)] = value
    required = {(phase, i, key) for i, key in expected for phase in ("initial", "restart")
                if phase == "restart" or key != "undelivered"}
    require(seen == required and set(owners) == expected and
            len({owner[0] for owner in owners.values()}) == report["owner_count"] == len(expected),
            "terminal job coverage")
    require(owners[(0, "undelivered")][0] == report["unread_owner"]
            and len({owners[(i, "shared")][1:] for i in LANES}) == 1, "missing original receipt")
    return owners


def summarize(root):
    report = json.loads((root / "report.json").read_bytes())
    cleanup = json.loads((root / "private-local-ssh-cleanup.json").read_bytes())
    require(report["status"] == "PASS" and report["profile"] == "private-local-ssh-v1"
            and report["sources"] == report["sources_after"] and report["cleanup_errors"] == []
            and report["sources"]["hepta"]["commit"] == app["HEPTA"]
            and report["sources"]["runtime"]["commit"] == app["RUNTIME"]
            and report["script_sha256"] == digest(QUALIFIER), "source or status")
    require(cleanup["errors"] == [] and cleanup["original_daemon_returncode"] == 0
            and cleanup["existing_ssh_configuration_restored_or_modified"] is False
            and cleanup["removed_private_credentials"] == ["client_key", "host_key", "authorized_keys"],
            "SSH cleanup")
    check_limits(report)
    known, races, overlaps = check_rounds(report)
    pipeline = check_sessions(report)
    owners = check_receipts(root, report, known, races)
    pending = check_pipeline(pipeline, owners[(1, "pipelined")], known["pipelined"])
    require(pending == report["pipeline_pending"], "pipeline accounting drift")
    count = sum(r["status"] == "completed" for r in races)
    return {
        **{k: report[k] for k in ("sources", "runtime_binary_sha256", "cold_report_sha256", "script_sha256",
                                   "profile", "ssh_fixture_sha256", "helper_manifest_sha256", "helper_image_sha256")},
        "worker_sha256": report["installation"]["worker_sha256"],
        "report_sha256": digest(root / "report.json"),
        "cleanup_sha256": digest(root / "private-local-ssh-cleanup.json"),
        "controllers": CLIENTS, "controller_sessions": len(report["sessions"]),
        "barrier_rounds": len(overlaps), "minimum_overlap_ns": min(overlaps),
        "bound_conflicts": len(report["conflicts"]), "admissions": len(report["admissions"]),
        "budget_rejections": len(report["refusals"]), "exclusive_lock_refused": report["exclusive_lock_refused"],
        "pipelined_rpcs": len(pipeline), "pipelined_owners": 1, "pipelined_pending": pending,
        "pipeline_reply_order": [r["response"]["id"] for r in pipeline],
        "race_completed": count, "race_unknown": CLIENTS - count,
        "distinct_jobs": len(owners), "terminal_receipts": len(report["receipts"]),
        "unread_original_recovered": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    options = parser.parse_args()
    runs = [summarize(path) for path in options.runs]
    require(len({r["report_sha256"] for r in runs}) == len(runs), "duplicate run")
    print(json.dumps({"runs": runs}, indent=2, sort_keys=True))
