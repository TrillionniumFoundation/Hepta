#!/usr/bin/env python3
"""Read-only review of the v97 Linux operator two-profile qualification incidents.

No Runtime/Hepta imports, live job access API, subprocess, network, retry or write.
This evaluates retained evidence, never MCP qualification or execution authority.
"""
import argparse
import base64
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import stat
import sys

VERSION = "hepta.hia.agent-native.v1"
CATALOG = "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"
DIRECT = "module-built-classic-v9-capacity-v97-object-development-v1"
CORE = "module-built-classic-v9-capacity-v97-native-core-object-development-v1"
WORKER_LIMIT = 512 * 1024
MIB = 1024 * 1024
PINS = ("catalog_sha256", "worker_sha256", "backend_sha256")
PROTOCOL = "terminal_publication_protocol"
CODES = {"success": 0, "unknown": 2, "timed_out": 3, "conflict": 4, "failed": 5, "cancelled": 6}


class Stop(Exception):
    def __init__(self, reason, status="conflict"):
        self.reason = reason
        self.status = status


def check(ok, reason):
    if not ok:
        raise Stop(reason)


def available(ok, reason):
    if not ok:
        raise Stop(reason, "unknown")


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def key(value):
    return digest(wire(value))


def same(actual, expected, reason):
    # Python equality would conflate true/1, false/0, and 123.0/123.
    check(wire(actual) == wire(expected), reason)


def integer(value, minimum=0, maximum=2**64-1):
    return type(value) is int and minimum <= value <= maximum


def match(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def parse(data):
    def unique(pairs):
        value = dict(pairs)
        check(len(pairs) == len(value), "duplicate_key")
        return value

    def finite(text):
        value = float(text)
        check(math.isfinite(value), "nonfinite_number")
        return value

    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                     parse_constant=finite, parse_float=finite)
    check(type(obj) is dict, "object_required")
    return obj


def stamp(st):
    return (st.st_dev, st.st_ino, st.st_uid, st.st_mode, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def read(path, limit, private=True, owner_file=False):
    """Never use evidence-supplied paths. Pin each directory; reject links and unsafe files."""
    check(".." not in path.parts and path.name, "unsafe_path")
    path = path.absolute()
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    parent = os.open("/", flags | os.O_DIRECTORY)
    chain = []
    try:
        dirs = path.parent.parts[1:]
        for i, part in enumerate(dirs):
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=parent)
            os.close(parent)
            parent = child
            d = os.fstat(parent)
            chain.append((d.st_dev, d.st_ino))
            if owner_file and i >= len(dirs) - 3:
                check(d.st_uid == os.geteuid() and stat.S_IMODE(d.st_mode) == 0o700,
                      "unsafe_owner_directory")
        fd = os.open(path.name, flags, dir_fd=parent)
        try:
            info = os.fstat(fd)
            check(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                  and info.st_nlink == 1 and not info.st_mode & (0o077 if private else 0o022),
                  "unsafe_file")
            available(info.st_size <= limit, "file_limit")
            with os.fdopen(fd, "rb", closefd=False) as handle:
                data = handle.read(limit + 1)
            snapshot = stamp(info)
            check(len(data) == info.st_size and snapshot == stamp(os.fstat(fd))
                  and snapshot == stamp(os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
                  "file_changed")
            return data, (chain, snapshot, digest(data))
        finally:
            os.close(fd)
    finally:
        os.close(parent)


class Snapshot:
    def __init__(self):
        self.inputs = []
        self.stage = "inputs"

    def raw(self, label, *args):
        self.stage = label
        data, token = read(*args)
        self.inputs.append((label, args, token))
        return data

    def obj(self, label, *args):
        return parse(self.raw(label, *args))

    def confirm(self):
        # This second read compares original file identities and bytes. Never rerun an operation.
        for label, args, token in self.inputs:
            self.stage = "recheck_" + label
            check(read(*args)[1] == token, "snapshot_changed")


def owner_inputs(options, files, out):
    root = options.output_dir
    cfgpath = options.config or root / "runtime-config.json"
    reportpath = options.report or root / "report.json"
    config = files.obj("config", cfgpath, 4*MIB, False)
    report = files.obj("report", reportpath, 128*MIB, False)
    check(report["schema"] == "hepta.runtime.current-v9-module-mcp.v1", "qualification_schema")
    check(report["status"] == "HOLD", "expected_original_hold")
    calls = report["calls"]
    check(type(calls) is list and integer(options.call, 1, len(calls)), "call_index")
    call = calls[options.call - 1]
    tool, args = call["tool"], call["arguments"]
    available(tool in ("hia_read", "hia_describe"), "unsupported_tool")
    out["tool"] = tool
    response = call["response"]
    op = response["operation"]
    job = op["job_id"]
    check(match(job, r"[0-9a-f]{1,32}-[0-9a-f]{1,8}-[0-9a-f]{1,16}"), "job_id")
    check(response["status"] in ("accepted", "unknown") and "result" not in response,
          "original_status")
    if response["status"] == "unknown":
        error = response["error"]
        check(error["phase"] == "runtime_observation" and error["retry_action"] == "observe_original"
              and error["code"] in ("HIA_OPERATION_UNKNOWN", "HIA_OBSERVATION_UNAVAILABLE",
                                    "HIA_WORKER_TERMINATED"), "observation_envelope")
        out["original_error"] = error["code"]
    else:
        check("error" not in response, "accepted_with_error")
    files.stage = "profile"
    prof = config["hia_worker"]
    selection = prof["selfhost_module_profile"]
    available(selection in (DIRECT, CORE), "unsupported_profile")
    check(selection == report["scope"]["selected_profile"], "profile_selection")
    allowed = set(PINS) | {"host", "python_executable", "working_directory", "state_root",
        "artifact_roots", "timeout_seconds", "memory_max_bytes", "selfhost_compiler_manifest",
        "selfhost_compiler_sha256", "selfhost_module_profile"}
    pins = {k: prof[k] for k in PINS}
    if selection == CORE:
        allowed.add("selfhost_module_native_helpers_sha256")
        pins["native_helpers_sha256"] = prof["selfhost_module_native_helpers_sha256"]
    check(set(prof) == allowed, "profile_fields")
    check(all(match(v, "[0-9a-f]{64}") for v in [*pins.values(), prof["selfhost_compiler_sha256"]])
          and pins["catalog_sha256"] == CATALOG, "profile_pins")
    same(report["installation"], pins, "installation_identity")
    check(prof["host"] == "loopback" and type(prof["artifact_roots"]) is list
          and all(type(p) is str and p.startswith("/") for p in [prof["python_executable"],
          prof["working_directory"], prof["state_root"], prof["selfhost_compiler_manifest"],
          *prof["artifact_roots"]]), "operator_paths")
    check(integer(prof["timeout_seconds"], 1) and integer(prof["memory_max_bytes"], 1),
          "operator_limits")
    host = config["hosts"][prof["host"]]
    check(host["platform"] == "linux" and host["execution_mode"] == "operator"
          and host["allow_job_network"] is True and host["allow_detached_fallback"] is False
          and host.get("allowed_cwd_prefixes", []) == []
          and host["allow_execute"] is True and host["allow_write"] is True,
          "operator_binding")
    if tool == "hia_read":
        check({"artifact", "catalog_sha256"} <= set(args) <=
              {"artifact", "catalog_sha256", "max_bytes", "cursor"}
              and args["catalog_sha256"] == CATALOG and integer(args.get("max_bytes",65536),512,65536),
              "read_request")
        ref = args["artifact"]
        check(set(ref) == {"id", "uri", "sha256"} and match(ref["id"], "a-[0-9a-f]{32}")
              and match(ref["uri"], "hia://artifacts/[0-9a-f]{32}")
              and match(ref["sha256"], "[0-9a-f]{64}"), "read_artifact")
        check("cursor" not in args or match(args["cursor"], "page-[0-9a-f]{64}"), "read_cursor")
    else:
        same(args, {"section":"backend", "backend_profile":"hia.unissued-module-backend.v1"},
             "describe_scope")
    worker = dict(schema="hia-agent-worker-request-v1", tool=tool, arguments=args,
                  profile_sha256=key(prof), catalog_sha256=CATALOG)
    request_hash = key(worker)
    worker["request_sha256"] = request_hash
    same(op, dict(host=prof["host"], job_id=job, request_sha256=request_hash, report_artifact=None),
         "operation_binding")
    check(response["request_id"] == "hia_" + request_hash and response["contract_version"] == VERSION,
          "response_identity")
    out["request_sha256"] = request_hash
    out["profile_sha256"] = worker["profile_sha256"]
    out["original_job_sha256"] = digest(job.encode())
    private = root.with_name(root.name + ".private") if root else None
    controller = options.controller or private / "controller-state/jobs" / (job + ".json")
    directory = options.job_dir or private / "owner-state/jobs" / job
    check(directory.name == job and controller.name == job + ".json", "record_filename")
    original_dir = host["remote_state_dir"].rstrip("/") + "/jobs/" + job
    check(original_dir.startswith("/"), "remote_state_dir")
    unit = "hepta-runtime-job-" + job
    argv = ["-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--state-root", prof["state_root"],
            "--expected-worker-sha256", pins["worker_sha256"], "--expected-backend-sha256",
            pins["backend_sha256"], "--expected-catalog-sha256", CATALOG]
    for path in prof["artifact_roots"]:
        argv += ["--artifact-root", path]
    argv += ["--selfhost-compiler-manifest", prof["selfhost_compiler_manifest"],
             "--selfhost-compiler-sha256", prof["selfhost_compiler_sha256"],
             "--selfhost-module-profile", selection, "--request-json-stdin"]
    stdin = wire(worker) + b"\n"
    env = dict(LC_ALL="C.UTF-8", HIA_TRANSPORT_ARGUMENTS_SHA256=key(args))
    params = dict(args=argv, cwd=prof["working_directory"], executable=prof["python_executable"],
                  env=env, memory_max_bytes=prof["memory_max_bytes"], nice=0, cpu_quota_percent=100,
                  timeout_seconds=prof["timeout_seconds"])
    binding = key(dict(params, host=prof["host"], stdin=stdin.decode()))
    out["process_request_sha256"] = binding
    record = files.obj("controller", controller, 4*MIB)
    available(record["launch_state"] == "launched", "unconfirmed_launch")
    check(integer(record["created_unix_ms"], 1), "controller_timestamp")
    identity = key(dict(tool=tool, readonly_request_sha256=request_hash))
    same(record, dict(execution_mode="operator", system_jobctl=False, id=job,
        host=prof["host"], ssh_target=host["ssh_target"], unit=unit, remote_job_dir=original_dir,
        executable=params["executable"], args=argv, cwd=params["cwd"], env_keys=sorted(env),
        created_unix_ms=record["created_unix_ms"], idempotency_key="hia-agent-" + identity,
        request_fingerprint=int(binding[:16], 16), request_digest=binding, launch_state="launched",
        launch_error=None), "controller_binding")
    req = files.obj("request", directory / "request.json", 4*MIB, True, True)
    nonce = req["launch_nonce"]
    check(match(nonce, "[0-9a-f]{32}") and req["default_cwd"].startswith("/"), "request_identity")
    common = dict(job_id=job, launch_nonce=nonce, terminal_publication_protocol=1)
    same(req, dict(params, **common, request_digest=binding, request_fingerprint=binding,
         job_dir=original_dir, unit=unit, platform="linux", execution_mode="operator",
         allowed_cwd_prefixes=[], allow_job_network=True, allow_detached_fallback=False,
         default_cwd=req["default_cwd"], stdin_path=original_dir+"/stdin.bin"), "remote_binding")
    check(files.raw("stdin", directory / "stdin.bin", WORKER_LIMIT, True, True) == stdin,
          "worker_request")
    return directory, common, unit, pins, worker, calls[:options.call-1], private


def owner_exit(files, directory, common, unit, options, out):
    def load(name, limit=16384):
        return files.obj(name, directory / (name + ".json"), limit, True, True)
    same(load("launch"), dict(backend="systemd", unit=unit, launcher_pid=None), "launch_binding")
    started = load("started")
    check(started["job_id"] == common["job_id"] and started["launch_nonce"] == common["launch_nonce"]
          and integer(started["supervisor_uid"]) and started["supervisor_uid"] == os.geteuid()
          and integer(started["supervisor_pid"], 2, 2**31-1) and integer(started["at_unix_ms"], 1)
          and match(started["invocation_id"], "[0-9a-f]{32}")
          and started["supervisor_identity"]["kind"] == "proc_start_ticks"
          and match(started["supervisor_identity"]["value"], r"[0-9a-f-]{36}:[0-9]+"),
          "supervisor_binding")
    same(load("owner-intent"), started, "intent_binding")
    raw = files.raw("exit", directory / "exit.json", MIB, True, True)
    terminal = parse(raw)
    same(load("exit.witness", 4096), dict(common, exit_sha256=digest(raw)), "terminal_witness")
    out["exit_sha256"] = digest(raw)
    files.stage = "exit"
    same({k: terminal[k] for k in common}, common, "exit_binding")
    for label in ("outcome", "effect_outcome", "status_authoritative", "supervisor_error"):
        available(label not in terminal, "uncertain_terminal")
    check(integer(terminal["at_unix_ms"], 1) and integer(terminal["exit_code"], -2**31, 2**31-1)
          and type(terminal["timed_out"]) is bool and type(terminal["cancelled"]) is bool,
          "terminal_fields")
    available(terminal["output_complete"] is True and terminal["output_durable"] is True,
              "incomplete_output")
    streams = {}
    for name in ("stdout", "stderr"):
        counts = terminal["log_bytes"][name]
        check(integer(counts["stored"]) and integer(counts["seen"]), "stream_counts")
        available(counts["seen"] == counts["stored"] and terminal["log_errors"][name] is None
                  and terminal["log_truncated"][name] is False
                  and terminal["log_synced"][name] is True, "stream_incomplete")
        data = files.raw(name, directory / (name + ".log"), WORKER_LIMIT, True, True)
        check(len(data) == counts["stored"], "retained_length")
        out[name + "_sha256"] = digest(data)
        out[name + "_bytes"] = len(data)
        streams[name] = data
    available(sum(map(len, streams.values())) <= WORKER_LIMIT, "output_budget")
    if options.expected_stdout_sha256:
        check(out["stdout_sha256"] == options.expected_stdout_sha256, "stdout_pin")
    rc = terminal["exit_code"]
    out["exit_code"] = rc
    if terminal["timed_out"]:
        check(rc == 124, "timeout_code")
        state = "timed_out"
    elif terminal["cancelled"]:
        state = "cancelled"
    else:
        state = "succeeded" if rc == 0 else "failed"
    check(not (state == "succeeded" and out.get("original_error") == "HIA_WORKER_TERMINATED"),
          "controller_outcome")
    out["process_state"] = state
    return state, streams["stdout"]


def page(data, text, ref, offset, count):
    # Hepta hia_agent_service._hia_read. UTF-8 is a property of the full artifact.
    size = min(count, len(data)-offset)
    while True:
        check(size >= 0, "page_bounds")
        chunk = data[offset:offset+size]
        if text:
            # The cursor is derived from the preceding page or zero, so a
            # decoding error can only occur at an incomplete final character.
            try:
                content = chunk.decode()
            except UnicodeDecodeError as error:
                check(error.end == len(chunk) and error.start < size, "page_utf8")
                size = error.start
                continue
        else:
            content = base64.b64encode(chunk).decode("ascii")
        encoded = wire(content)
        if len(encoded) + len(wire(encoded.decode())) <= 230000:
            break
        check(size > 1, "page_budget")
        size //= 2
    end = offset + size
    cursor = None if end == len(data) else "page-" + key(dict(artifact=ref, offset=end))
    check(cursor is None or end > offset, "empty_page")
    return dict(artifact=ref, encoding="utf8" if text else "base64",
                content=content, next_cursor=cursor), end


def verify_page(options, files, args, result, history, private, out):
    ref = args["artifact"]
    same(result["artifact"], ref, "reported_artifact")
    path = options.artifact_file
    if path is None:
        root = options.artifact_dir or (private / "worker-state/artifacts" if private else None)
        available(root is not None, "artifact_not_provided")
        path = root / ref["sha256"]
    data = files.raw("artifact", path, 64*MIB)
    check(digest(data) == ref["sha256"], "artifact_digest")
    try:
        data.decode()
        text = True
    except UnicodeDecodeError:
        text = False
    # This qualification reads contiguous pages using Session.read. Work
    # backwards only to the first page of this exact artifact and request.
    pages = [(args, result)]
    while "cursor" in pages[-1][0]:
        available(history and len(pages) < 4096, "page_history_missing")
        previous = history.pop()
        available(previous.get("tool") == "hia_read" and
                  previous.get("response", {}).get("status") == "completed", "page_history_missing")
        prior = previous["arguments"]
        same(prior["artifact"], ref, "prior_artifact")
        check(prior["catalog_sha256"] == CATALOG and
              integer(prior.get("max_bytes", 65536), 512, 65536), "prior_read")
        pages.append((prior, previous["response"]["result"]))
    offset = 0
    cursor = None
    for arg, observed in reversed(pages):
        same(arg.get("cursor"), cursor, "input_cursor")
        expected, end = page(data, text, ref, offset, arg.get("max_bytes", 65536))
        same(observed, expected, "artifact_page")
        if arg is args:
            out.update(page_offset=offset, page_bytes=end-offset, pages_checked=len(pages))
        else:
            check(expected["next_cursor"] is not None, "past_end")
        offset = end
        cursor = expected["next_cursor"]
    out.update(artifact_sha256=ref["sha256"], artifact_page_verified=True)


def domain(options, files, stdout, pins, worker, history, private, out):
    files.stage = "worker_report"
    report = parse(stdout)
    check(stdout == wire(report) + b"\n", "worker_wire")
    tool = worker["tool"]
    args = worker["arguments"]
    response = report["response"]
    same(report, dict(schema="hia-agent-worker-report-v1", tool=tool, complete=True,
         request_sha256=worker["request_sha256"], profile_sha256=worker["profile_sha256"],
         response=response, **pins), "worker_report_binding")
    expected_id = "r-" + key(dict(tool=tool, arguments=args,
                                   current_v9_module_backend=pins["backend_sha256"]))
    check(response["contract_version"] == VERSION, "domain_version")
    if response["status"] == "rejected":
        available(response["error"]["code"] not in
                  ("E_HIA_REQUEST_UNKNOWN", "E_HIA_TERMINATION_UNKNOWN"), "domain_uncertain")
        check(response["request_id"] == expected_id, "domain_request")
        out["domain_status"] = "rejected"
        return "failed", "domain_rejected"
    check(response["status"] == "completed" and response["request_id"] == expected_id
          and set(response) == {"contract_version", "request_id", "status", "result"},
          "domain_binding")
    check(tool == "hia_read", "unissued_backend_claimed_completed")
    verify_page(options, files, args, response["result"], history, private, out)
    out["domain_status"] = "completed"
    return "success", "retained_read_page_matches"


def review(options):
    files = Snapshot()
    out = dict(schema="hepta.offline.owner-review.v1", call=options.call,
               mcp_qualification="HOLD", retry_authorized=False, live_observation=False,
               process_state="unknown", domain_status="unknown", artifact_page_verified=False,
               witness_covers_log_contents=False, snapshot_rechecked=False)
    try:
        directory, common, unit, pins, worker, history, private = owner_inputs(options, files, out)
        state, stdout = owner_exit(files, directory, common, unit, options, out)
        if state == "succeeded":
            status, reason = domain(options, files, stdout, pins, worker, history, private, out)
        else:
            status, reason = state, "retained_process_" + state
        files.confirm()
        out.update(status=status, reason=reason, snapshot_rechecked=True)
    except Stop as error:
        out.update(status=error.status, reason=error.reason, stage=files.stage)
    except OSError:
        out.update(status="unknown", reason="input_missing_or_unreadable", stage=files.stage)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
        out.update(status="conflict", reason="invalid_structure", stage=files.stage)
    if not out["snapshot_rechecked"]:
        out.update(process_state="unknown", domain_status="unknown", artifact_page_verified=False)
    return out


def parse_options(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--call", type=int, required=True, help="one-based ToolClient call number")
    parser.add_argument("--output-dir", type=Path, help="qualification output, sibling NAME.private")
    for name in ("config", "report", "controller", "job-dir"):
        parser.add_argument("--" + name, type=Path)
    artifact = parser.add_mutually_exclusive_group()
    artifact.add_argument("--artifact-file", type=Path)
    artifact.add_argument("--artifact-dir", type=Path)
    parser.add_argument("--expected-stdout-sha256")
    args = parser.parse_args(argv)
    if not args.output_dir and not all((args.config, args.report, args.controller, args.job_dir)):
        parser.error("provide --output-dir or --config --report --controller --job-dir")
    if args.output_dir and not args.output_dir.absolute().name:
        parser.error("expected a specific qualification output")
    if args.output_dir:
        args.output_dir = args.output_dir.absolute()
    return args


if __name__ == "__main__":
    summary = review(parse_options(sys.argv[1:]))
    print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
    raise SystemExit(CODES[summary["status"]])
