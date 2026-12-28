"""Run four independent Rust MCP controllers over the official private loopback SSH fixture."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Barrier
import time
import traceback
from types import ModuleType


TOOL = "hia_describe"
CLIENTS = 4
RUNTIME = "ea03612e3814a02c0121e68dab66cd26e2eca0d1"
HEPTA = "0833b58fbced0cbeac2c45b3349ad9474f9aa81d"
SUPPORT = "tests/hia_native_helper_mcp_integration.py"
LIMIT_FAILURE = b"HIA worker resource limits exceed the admitted profile bounds"
GOOD_BOUNDS = ((64 * 1024**2, 1), (16 * 1024**3, 3600))
BAD_BOUNDS = (
    ("memory_max_bytes", 64 * 1024**2 - 1),
    ("memory_max_bytes", 16 * 1024**3 + 1),
    ("timeout_seconds", 0),
    ("timeout_seconds", 3601),
)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read_support(root):
    path = root / SUPPORT
    raw = path.read_bytes()
    selected = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), "show", RUNTIME + ":" + SUPPORT], timeout=15)
    require(path.resolve(strict=True) == path and raw == selected, "Runtime support differs from the selected commit")
    module = ModuleType("selected_hia_fixture")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def build_fixture(support, args, output, private, env, report):
    roots = [args.hepta, args.runtime_source]
    report["imports"] = support.prepare_source_imports(roots, private / "imports")
    sys.path.insert(0, str(args.hepta))
    compiler, cold, _ = support.admit_cold_compiler(args.hepta, args.cold_report)
    report["cold_report_sha256"] = sha256(cold).hexdigest()
    from tools.build_hia_agent_identity import build
    manifest = build(output / "native-helper", compiler, args.cold_report)
    bundle = output / "native-helpers.json"
    support.write_json(bundle, {
        "schema": "hepta.hia.native-helpers.v1", "target": "linux-x86_64-lp64",
        "abi": "hia-byte-six-argument-v1", "helpers": [{
            "selector": "HEPTA_HIA_AGENT_IDENTITY_MANIFEST",
            "manifest_path": str(manifest), "manifest_sha256": support.digest(manifest)}]})
    pin = support.digest(bundle)
    raw = subprocess.check_output([
        sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
        "--installation-manifest", "--native-helpers-manifest", str(bundle),
        "--expected-native-helpers-sha256", pin], cwd=args.hepta, env=env, timeout=30)
    pins = json.loads(raw)
    require(pins["native_helpers_sha256"] == pin and
            pins["catalog_sha256"] == support.digest(args.hepta / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
            == support.digest(args.runtime_source / "src/mcp/hia_tool_catalog.json"), "installation drift")
    report["installation"] = pins
    report["helper_manifest_sha256"] = support.digest(manifest)
    report["helper_image_sha256"] = support.digest(manifest.parent / "agent-identity.image.bin")
    return bundle, pins


def configuration(args, ssh, output, private, bundle, pins, lane):
    inputs = output / "inputs"
    inputs.mkdir(mode=0o700, exist_ok=True)
    return {
        "state_dir": str(private / f"controller-state-{lane}"), "controller_workspace_roots": [str(output)],
        "hosts": {"loopback": {
            "execution_mode": "operator", "ssh_target": ssh.target, "platform": "linux",
            "ssh_config_file": str(ssh.ssh_config_file), "remote_state_dir": str(private / f"owner-state-{lane}"),
            "allow_execute": True, "allow_write": True, "allow_job_network": True, "allow_detached_fallback": False,
            "allowed_read_path_prefixes": [str(args.hepta), str(output), str(private),
                                           str(Path(sys.executable).parent), "/usr/bin"],
            "allowed_write_path_prefixes": [str(private), str(output)]}},
        "hia_worker": {
            "host": "loopback", "python_executable": sys.executable, "working_directory": str(args.hepta),
            "state_root": str(private / "worker-state"), "artifact_roots": [str(inputs)], **pins,
            "native_helpers_manifest": str(bundle), "timeout_seconds": 120, "memory_max_bytes": 1024**3}}


def validate_receipt(receipt, expected):
    owner = receipt["owner"]["id"]
    status = receipt["status"]
    require(status["job_id"] == owner and status["state"] == "succeeded"
            and type(status["exit_code"]) is int and status["exit_code"] == 0
            and status["terminal_publication_confirmed"] is True and status["output_complete"] is True
            and status["automatic_retry"] is False and status["timed_out"] is False
            and status["cancelled"] is False, "unconfirmed or failed original owner")
    worker = receipt["worker"]
    require(worker["response"] == expected and worker["complete"] is True, "different Worker response")
    return owner, worker["request_sha256"], receipt["capture"]["streams"]["stdout"]["sha256"]


def check_inventory(actual, expected):
    require(len(actual) == len(set(actual)) and set(actual) == set(expected), "owner inventory changed")


def require_overlap(intervals):
    require(len(intervals) == CLIENTS and max(a for a, _ in intervals) < min(b for _, b in intervals),
            "the four client call intervals did not overlap")


def simultaneous(clients, fn):
    require(len(clients) == CLIENTS and len({c.process.pid for c in clients}) == CLIENTS,
            "four independent controller processes required")
    barrier = Barrier(CLIENTS, timeout=30)

    def one(index):
        barrier.wait()
        start = time.monotonic_ns()
        response = fn(index, clients[index])
        return start, time.monotonic_ns(), response

    with ThreadPoolExecutor(max_workers=CLIENTS) as pool:
        rows = list(pool.map(one, range(CLIENTS)))
    intervals = [(a, b) for a, b, _ in rows]
    require_overlap(intervals)
    return [result for _, _, result in rows], intervals


def arguments(key):
    return {"section": "manifest", "observation_key": "parallel:" + key}


def observe_completed(key, response, known):
    require(response["status"] == "completed" and
            response["result"]["observation_key"] == arguments(key)["observation_key"],
            "unconfirmed or cross-key response")
    if key in known:
        require(response == known[key], "a repeated discovery changed its original response")
    else:
        require(all(old["request_id"] != response["request_id"] for old in known.values()), "request ID reused")
        known[key] = response


def compare_responses(keys, responses, known):
    require(len(keys) == len(responses) == CLIENTS, "incomplete concurrent round")
    for key, response in zip(keys, responses):
        observe_completed(key, response, known)


def validate_contended(response):
    error, original = response["error"], response["operation"]
    require(response["status"] == "unknown" and error["code"] == "HIA_REQUEST_UNKNOWN"
            and error["phase"] == "runtime_observation" and error["retry_action"] == "observe_original"
            and original["host"] == "loopback" and type(original["job_id"]) is str and original["job_id"]
            and type(original["request_sha256"]) is str and len(original["request_sha256"]) == 64,
            "expected a preserved, bound original operation")
    return original


def contention_response(support, response, client, output, journal, label):
    original = validate_contended(response)
    captured = support.retain_failed_worker_output(
        client, original["job_id"], output, journal, directory_name=label)
    require(captured["status"] == "COMPLETE" and captured["streams"]["stderr"]["retained_bytes"] == 0,
            "unconfirmed contending owner output")
    raw = (output / label / captured["streams"]["stdout"]["path"]).read_bytes()
    worker = json.loads(raw)
    domain = worker["response"]
    require(worker["request_sha256"] == original["request_sha256"] and domain["status"] == "rejected"
            and domain["error"]["code"] == "E_HIA_REQUEST_UNKNOWN"
            and domain["error"]["retry_action"] == "observe_original",
            "an unrelated Worker failure cannot qualify concurrent observation")
    return domain


def pipeline(client, key):
    """Write four independent RPC frames before consuming any replies."""
    deadline = time.monotonic() + 180
    requests, completed, pending = {}, [], []
    for i in range(CLIENTS):
        request = {"jsonrpc": "2.0", "method": "tools/call", "id": 7001 + i,
                   "params": {"name": TOOL, "arguments": arguments(key)}}
        client._write_message(request, deadline)
        requests[request["id"]] = request
    while requests:
        reply = client._read_message(deadline)
        require(reply.get("jsonrpc") == "2.0" and type(reply.get("id")) is int
                and reply["id"] in requests and "error" not in reply, "unexpected pipelined RPC response")
        client.protocol_records.append({"request": requests.pop(reply["id"]), "response": reply})
        domain = client._domain_result(reply["result"])
        if domain.get("status") == "accepted":
            identity = client._pending_operation_identity(domain)
            require(identity is not None and identity[1] == "loopback", "missing controller operation")
            pending.append(identity)
        else:
            require(domain.get("status") == "completed", "pipelined discovery was not admitted")
            completed.append(domain)
    original = client.call(TOOL, arguments(key))
    require(all(item == original for item in completed), "pipelined completion changed")
    return original, pending


def run_cases(support, args, ssh, output, configs, journal, report):
    from tools.hia_agent_native_transport import MCPStdio, QualificationFailure
    paths = [output / f"runtime-config-{i}.json" for i in range(CLIENTS)]
    for path, config in zip(paths, configs):
        support.write_json(path, config)
    config, config_path = configs[0], paths[0]
    require(len({row["state_dir"] for row in configs}) == CLIENTS and
            len({row["hosts"]["loopback"]["remote_state_dir"] for row in configs}) == CLIENTS and
            all(row["hia_worker"] == config["hia_worker"] for row in configs),
            "controllers must have distinct owners and exactly one Worker profile")
    known, receipts, contended = {}, {}, {}

    def command(path):
        return [str(args.runtime), "mcp", "--path", str(output), "--runtime-config", str(path)]

    def bind():
        ssh.check_selection()
        require(report["imports"] == [support.source_import_inventory(p) for p in (args.hepta, args.runtime_source)],
                "importable source changed")
        require(support.digest(args.runtime) == report["runtime_binary_sha256"], "binary changed")

    def open_one(stack, path):
        controller = MCPStdio(command(path), cwd=args.runtime_source, env=ssh.env, timeout=180)
        stack.callback(controller.close)
        require(TOOL in {row["name"] for row in controller.list_tools()}, "missing HIA discovery tool")
        return controller

    def inventory(client):
        return support.job_ids(client, journal)

    def keep(client, key, group, lane):
        result = known[key]
        if key == "race" and contended[lane]["status"] == "unknown":
            result = contention_response(support, contended[lane], client, output, journal,
                                         f"uncertain-{group}-{lane}")
        original = {"tool": TOOL, "arguments": arguments(key), "response": result}
        receipt = support.retain_selected_worker_report(
            client, configs[lane], original, report["installation"], output, journal,
            directory_name=f"capture-{group}-{lane}-{key}")
        identified = validate_receipt(receipt, result)
        if key == "race" and contended[lane]["status"] == "unknown":
            require(identified[0] == contended[lane]["operation"]["job_id"], "contending owner changed")
        identity = (lane, key)
        if identity in receipts:
            require(identified == receipts[identity], "restart replaced owner, request or exact Worker output")
        else:
            for (_, old_key), old in receipts.items():
                require(old[0] != identified[0], "two controllers or keys share an owner ID")
                if old_key == key:
                    require(old[1] == identified[1], "controllers disagree about one request digest")
                    if key != "race":
                        require(old[2] == identified[2], "different committed Worker reports")
                else:
                    require(old[1] != identified[1], "distinct keys share a request digest")
            receipts[identity] = identified
        report["receipts"].append({"round": group, "lane": lane, "key": key, **receipt})

    def batch(clients, label, keys):
        bind()
        values, intervals = simultaneous(clients, lambda i, client: client.call(TOOL, arguments(keys[i])))
        report["rounds"].append({"label": label, "keys": keys, "intervals": intervals, "responses": values})
        if keys == ["race"] * CLIENTS:
            winners = [value for value in values if value["status"] == "completed"]
            require(winners, "concurrent discovery produced no confirmed result")
            observe_completed("race", winners[0], known)
            for i, value in enumerate(values):
                if value["status"] == "unknown":
                    validate_contended(value)
                else:
                    require(value == known["race"], "different committed race responses")
                if label == "race-original":
                    contended[i] = value
                else:
                    require(contended[i] == value, "contending controller lost its original observation")
        else:
            compare_responses(keys, values, known)
        bind()

    def refuse(client):
        args_changed = {**arguments("shared"), "section": "language"}
        start = len(client.protocol_records)
        try:
            client.rpc("tools/call", {"name": TOOL, "arguments": args_changed})
        except QualificationFailure:
            records = [entry for entry in client.protocol_records[start:]
                       if entry["response"].get("id") == entry["request"].get("id")]
            require(len(records) == 1, "expected one bound conflict")
            support.validate_owner_conflict(records[0], TOOL, args_changed)
            return records[0]
        raise ValueError("a changed discovery reused an observation key")

    def recorded_job_ids(index):
        return [job[0] for (lane, _), job in receipts.items() if lane == index]

    def capture(group, clients):
        report["sessions"].extend({"group": group, "pid": client.process.pid,
                                   "protocol": client.protocol_records} for client in clients)

    bind()
    with ExitStack() as stack:
        clients = [open_one(stack, path) for path in paths]
        capture("initial", clients)
        check_inventory(inventory(clients[0]), [])
        busy = subprocess.run(command(config_path), env=ssh.env, cwd=args.runtime_source, input=b"",
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        require(busy.returncode > 0 and b"controller state directory " in busy.stderr
                and b"is already owned or cannot be locked" in busy.stderr and not busy.stdout,
                "second writer did not encounter the exact controller state lock")
        report["exclusive_lock_refused"] = True
        for index, (name, value) in enumerate(BAD_BOUNDS):
            path = output / ("invalid-" + str(index) + ".json")
            support.write_json(path, {**config, "state_dir": str(output / f"invalid-controller-{index}"),
                                      "hia_worker": {**config["hia_worker"], name: value}})
            trial = subprocess.run(command(path), env=ssh.env, cwd=args.runtime_source, input=b"",
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            require(trial.returncode > 0 and LIMIT_FAILURE in trial.stderr and not trial.stdout,
                    "unexpected resource-bound admission response")
            report["refusals"].append({"field": name, "value": value, "code": trial.returncode,
                                        "stderr_sha256": sha256(trial.stderr).hexdigest()})
        for index, (memory, timeout) in enumerate(GOOD_BOUNDS):
            path = output / ("endpoint-" + str(index) + ".json")
            cfg = {**config, "state_dir": str(output / f"endpoint-controller-{index}"),
                   "hia_worker": {**config["hia_worker"], "memory_max_bytes": memory, "timeout_seconds": timeout}}
            support.write_json(path, cfg)
            with ExitStack() as checks:
                boundary = open_one(checks, path)
                check_inventory(inventory(boundary), [])
                report["admissions"].append({"memory_max_bytes": memory, "timeout_seconds": timeout,
                                             "protocol": boundary.protocol_records})
        check_inventory(inventory(clients[0]), [])
        independent = ["client-" + str(i) for i in range(CLIENTS)]
        batch(clients, "four-keys", independent)
        for index, key in enumerate(independent):
            keep(clients[index], key, "initial", index)
        check_inventory(inventory(clients[0]), recorded_job_ids(0))
        # Warm the shared observation once. All four controllers then read the same committed result.
        observe_completed("shared", clients[0].call(TOOL, arguments("shared")), known)
        batch(clients, "committed-key", ["shared"] * CLIENTS)
        for i, client in enumerate(clients):
            keep(client, "shared", "initial", i)
        for i, client in enumerate(clients):
            check_inventory(inventory(client), recorded_job_ids(i))
        report["conflicts"], report["conflict_intervals"] = simultaneous(clients, lambda _, client: refuse(client))
        batch(clients, "after-conflict", ["shared"] * CLIENTS)
        check_inventory(inventory(clients[2]), recorded_job_ids(2))
        batch(clients, "race-original", ["race"] * CLIENTS)
        for i, client in enumerate(clients):
            keep(client, "race", "initial", i)
            check_inventory(inventory(client), recorded_job_ids(i))
        batch(clients, "race-retry", ["race"] * CLIENTS)
        value, pending = pipeline(clients[1], "pipelined")
        observe_completed("pipelined", value, known)
        keep(clients[1], "pipelined", "initial", 1)
        for _, _, job, digest in pending:
            require((job, digest) == receipts[(1, "pipelined")][:2], "pipelined operation drift")
        check_inventory(inventory(clients[1]), recorded_job_ids(1))
        report["pipeline_pending"] = len(pending)
        lost = "undelivered"
        request = {"jsonrpc": "2.0", "method": "tools/call", "id": 8001,
                   "params": {"name": TOOL, "arguments": arguments(lost)}}
        # Publish a complete request, then intentionally leave its reply unread.
        clients[0]._write_message(request, time.monotonic() + 180)
        report["unread_request"] = request
        deadline = time.monotonic() + 120
        while True:
            records = [json.loads(p.read_bytes()) for p in
                       (Path(config["state_dir"]) / "jobs").glob("*.json")]
            delta = {r["id"] for r in records} - set(recorded_job_ids(0))
            require(len(delta) <= 1, "unread request created multiple owners")
            if delta:
                break
            require(time.monotonic() < deadline, "unread request never acquired an owner")
            time.sleep(0.1)
        original_id = delta.pop()
        report["unread_owner"] = original_id
    require(all(client.process.poll() is not None for client in clients), "original controllers are still running")
    bind()
    with ExitStack() as stack:
        restarted = [open_one(stack, path) for path in paths]
        capture("restart", restarted)
        check_inventory(inventory(restarted[0]), [*recorded_job_ids(0), original_id])
        batch(restarted, "recover-unread", [lost] + ["shared"] * (CLIENTS - 1))
        keep(restarted[0], lost, "restart", 0)
        require(receipts[(0, lost)][0] == original_id, "recovery created a replacement owner")
        observe_completed("pipelined", restarted[1].call(TOOL, arguments("pipelined")), known)
        keep(restarted[1], "pipelined", "restart", 1)
        batch(restarted, "restart-independent", independent)
        batch(restarted, "restart-shared", ["shared"] * CLIENTS)
        batch(restarted, "race-restart", ["race"] * CLIENTS)
        for index, client in enumerate(restarted):
            for key in [independent[index], "shared", "race"]:
                keep(client, key, "restart", index)
            check_inventory(inventory(client), recorded_job_ids(index))
    bind()
    report["owner_count"] = len(receipts)
    report["contending_observations"] = [contended[i]["status"] for i in range(CLIENTS)]
    require(len(receipts) == CLIENTS * 3 + 2, "unexpected job count")


def reconcile(support, args, ssh, output, journal, path):
    from tools.hia_agent_native_transport import MCPStdio
    controller = MCPStdio([str(args.runtime), "mcp", "--path", str(output),
                           "--runtime-config", str(path)],
                          cwd=args.runtime_source, env=ssh.env, timeout=180)
    try:
        for job_id in support.job_ids(controller, journal):
            params = {"host": "loopback", "job_id": job_id}
            result = support.generic_call(controller, "process_status", params, journal)
            if result.get("terminal_publication_confirmed") is not True:
                result = support.generic_call(controller, "process_wait", {**params, "timeout_seconds": 120}, journal)
            require(result.get("terminal_publication_confirmed") is True, "unfinished original job")
    finally:
        controller.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("runtime", "runtime-source", "hepta", "cold-report", "private-local-root", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--allow-private-local-sshd", action="store_true", required=True)
    parser.add_argument("--expected-binary-sha256", required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and os.uname().machine == "x86_64", "use isolated Python -I -B on Linux x86-64")
    for path in (args.runtime, args.runtime_source, args.hepta, args.cold_report):
        require(path.resolve(strict=True) == path, "absolute canonical paths required")
    os.umask(0o077)
    support = read_support(args.runtime_source)
    args.environment_profile = support.PRIVATE_LOCAL_ENVIRONMENT
    args.expected_runtime_source = RUNTIME
    args.allow_disposable_sshd = False
    workspace = support.environment_workspace(args, os.environ)
    output = args.output
    require(output.parent == workspace and output.resolve() == output, "select a fresh direct child of the private root")
    binary = support.digest(args.runtime)
    require(binary == args.expected_binary_sha256, "Runtime binary digest changed")
    output.mkdir(mode=0o700)
    private = output.with_name(output.name + ".private")
    private.mkdir(mode=0o700)
    report = dict(status="STARTED", schema="hepta.hia.concurrent-discovery.v1", sessions=[], rounds=[],
                  installation={}, receipts=[], refusals=[], admissions=[], runtime_binary_sha256=binary,
                  profile=args.environment_profile, script_sha256=support.digest(__file__), cleanup_errors=[])

    def sources():
        return {"hepta": support.source_identity(args.hepta, HEPTA),
                "runtime": support.source_identity(args.runtime_source, RUNTIME)}

    def save():
        support.write_json(output / "report.json", report, compact=True)

    env = support.clean_environment()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    ssh = None
    with (output / "calls.jsonl").open("xb") as journal:
        try:
            report["sources"] = sources()
            save()
            bundle, pins = build_fixture(support, args, output, private, env, report)
            ssh = support.environment_ssh(args, runtime_source=args.runtime_source, private=private,
                                          output=output, environment=env)
            report["ssh_fixture_sha256"] = ssh.source_sha256
            ssh.start()
            configs = [configuration(args, ssh, output, private, bundle, pins, i) for i in range(CLIENTS)]
            save()
            run_cases(support, args, ssh, output, configs, journal, report)
            report["sources_after"] = sources()
            require(report["sources"] == report["sources_after"], "source drift")
            report["status"] = "PASS"
        except BaseException as exc:
            report.update(status="HOLD", error={"type": type(exc).__name__, "traceback": traceback.format_exc()})
            if ssh is not None:
                for path in output.glob("runtime-config-*.json"):
                    try:
                        reconcile(support, args, ssh, output, journal, path)
                    except Exception as failure:
                        report["cleanup_errors"].append(str(failure))
        finally:
            if ssh is not None:
                try:
                    report["cleanup_errors"].extend(ssh.close())
                except Exception as exc:
                    report["cleanup_errors"].append(str(exc))
            if report["cleanup_errors"]:
                report["status"] = "HOLD"
            save()
    print(json.dumps({"status": report["status"], "rounds": len(report["rounds"]),
                      "owners": report.get("owner_count"), "refusals": len(report["refusals"]),
                      "cleanup_errors": len(report["cleanup_errors"])}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
