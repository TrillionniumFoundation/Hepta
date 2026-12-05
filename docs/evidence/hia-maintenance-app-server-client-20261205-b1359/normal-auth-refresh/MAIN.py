"""Request one normal official credential refresh, then read only original-thread usage."""
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import resource
import signal
import sqlite3
import sys
import time
import traceback
import types

ROOT = Path("/tmp/hia-maintenance-normal-auth-refresh-desktop-20261205-b1359-v1")
BASE = Path("/tmp/hia-maintenance-codex-01592-desktop-20261205-b1359-v1")
START = time.monotonic_ns()
DEADLINE = START + 180_000_000_000
report = {"schema": "hepta.normal-auth-refresh-original-thread-usage-observation.v1", "passed": False,
          "phase": "OFFICIAL_NORMAL_AUTH_REFRESH_THEN_ORIGINAL_THREAD_READ_NO_MODEL_OR_STUDY",
          "study_cells": 0, "heldout_tasks_opened": 0, "maximum_requested_turns": 0,
          "requested_turns": None, "provider_http_count": None,
          "credential_files_copied": 0, "home_changed": False, "user_config_written": False,
          "original_remaining_wall_seconds": 180, "original_owner_cleanup_seconds": 3}
created = False


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def create(path, raw, mode=0o400):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW, mode)
    try:
        os.fchmod(fd, mode)
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "short private original write")
            view = view[count:]
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    global created
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    signal.signal(signal.SIGALRM, lambda a, b: (_ for _ in ()).throw(TimeoutError("outer original preflight bound")))
    signal.alarm(210)
    raw = sys.stdin.buffer.read((1 << 20) + 1)
    require(0 < len(raw) <= 1 << 20, "bounded full source input")
    payload = json.loads(raw)
    require(set(payload) == {"schema", "profile", "protocol", "driver", "seed", "disabled_mcp_servers"}
            and payload["schema"] == "hepta.native-app-server-preflight-input.v1", "closed preflight input")
    require(payload["disabled_mcp_servers"] == ["hepta-paper-cloud", "node_repl"],
            "frozen actually observed MCP server names")
    report["input"] = pin(raw)
    sources = {}
    for key in ("profile", "protocol", "driver"):
        row = payload[key]
        source = row["content"].encode()
        require(set(row) == {"content", "pin"} and pin(source) == row["pin"], "complete captured source")
        compile(source, key + ".py", "exec")
        sources[key] = source
    driver = types.ModuleType("_preflight_driver_helpers")
    driver.__file__ = str(ROOT / "driver.py")
    sys.modules[driver.__name__] = driver
    exec(compile(sources["driver"], driver.__file__, "exec"), driver.__dict__)
    native = BASE / "codex"
    native_pin, native_physical = driver.identify_fixed(native, 286754152)
    require(native_pin == {"bytes": 286754152,
        "sha256": "1748767b230ebfc3d4ab7e4e254920d0c0ad9691fd8c11f190e7d44511a4a92e"}, "exact official native client")
    owner_path = BASE / "original-owner.py"
    owner_raw, owner_physical = driver.read_fixed(owner_path, 17601)
    require(pin(owner_raw)["sha256"] == driver.OWNER_SHA256, "unchanged original owner")
    owner = types.ModuleType("_preflight_original_owner")
    owner.__file__ = str(owner_path)
    sys.modules[owner.__name__] = owner
    exec(compile(owner_raw, str(owner_path), "exec"), owner.__dict__)
    ROOT.mkdir(mode=0o700)
    created = True
    require(ROOT.resolve(strict=True) == ROOT, "canonical new private output")
    for name in ("cwd", "state", "logs", "native"):
        (ROOT / name).mkdir(mode=0o700)
    captured = {}
    for key, source in sources.items():
        path = ROOT / (key + ".py")
        create(path, source)
        captured[key] = (path, *driver.read_fixed(path, 1 << 20))
    report["sources"] = {key: pin(value) for key, value in sources.items()}
    seed = payload["seed"]
    seed_names = ("goals_1.sqlite", "goals_1.sqlite-wal", "logs_2.sqlite", "logs_2.sqlite-wal",
                  "memories_1.sqlite", "memories_1.sqlite-wal", "queue_1.sqlite", "queue_1.sqlite-wal",
                  "state_5.sqlite", "state_5.sqlite-wal")
    require(set(seed["files"]) == set(seed_names)
            and seed["root"] == "/tmp/hia-maintenance-client-state-build-desktop-20261205-b1359-v1/state",
            "frozen completed normal-client seed")
    seed_originals = {}
    for name in seed_names:
        original = driver.read_fixed(Path(seed["root"]) / name, 8 << 20)
        require(driver.pin(original[0]) == seed["files"][name], "seed complete byte identity differs")
        seed_originals[name] = original
        create(ROOT / "state" / name, original[0], 0o600)
    connection = sqlite3.connect((ROOT / "state/state_5.sqlite").as_uri() + "?mode=ro", uri=True, timeout=1)
    try:
        connection.execute("PRAGMA query_only=ON")
        state = connection.execute("SELECT id,status,last_success_at,updated_at FROM backfill_state ORDER BY id").fetchall()
        count = connection.execute("SELECT count(*) FROM threads").fetchone()[0]
    finally:
        connection.close()
    require(len(state) == 1 and state[0][0] == 1 and state[0][1] == "complete" and state[0][2] is not None,
            "normal client has not completed reusable state")
    report["seed"] = {"manifest": seed, "status": state[0][1], "thread_row_count": count,
                      "last_success_at": str(state[0][2]), "updated_at": str(state[0][3]),
                      "backfill_marker_or_lease_changed": False, "shared_memory_copied": False}
    cfg = {"schema": driver.SCHEMA, "binary": {"path": str(native), "pin": native_pin},
           "model": "gpt-6.1-sol", "cwd": str(ROOT / "cwd"), "output": str(ROOT),
           "disabled_mcp_servers": payload["disabled_mcp_servers"],
           "prompt": 'Unused read-only diagnostic argument; never sent to a model.\n',
           "response_schema": {"type": "object", "properties": {
               "assembly": {"anyOf": [{"type": "string"}, {"type": "null"}]}, "reason": {"type": "string"}},
               "required": ["assembly", "reason"], "additionalProperties": False},
           "driver_pin": driver.pin(sources["driver"]), "invocation_started_ns": START,
           "invocation_deadline_ns": DEADLINE}
    for key in ("profile", "protocol"):
        cfg[key] = {"path": str(ROOT / (key + ".py")), "pin": driver.pin(sources[key])}
    cfg_raw = (json.dumps(cfg, sort_keys=True, separators=(",", ":")) + "\n").encode()
    create(ROOT / "driver-request.json", cfg_raw)
    cfg_original = driver.read_fixed(ROOT / "driver-request.json", 1 << 20)
    require(cfg_original[0] == cfg_raw, "original fixture request publication differs")
    require(not any(key in os.environ for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "CHATGPT_API_KEY")),
            "inherited API secret must not enter owner request")
    environment = {key: os.environ[key] for key in (
        "PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "XDG_CONFIG_HOME", "TMPDIR") if key in os.environ}
    report["unchanged_normal_environment_keys"] = sorted(environment)
    remaining = DEADLINE - time.monotonic_ns()
    require(remaining > 7_000_000_000, "original preflight allowance exhausted before native owner")
    owner_result = owner.run_owned([
        sys.executable, "-I", "-B", str(ROOT / "driver.py"), str(ROOT / "driver-request.json"),
        str(ROOT / "native/owner.json.request.json")], cwd=ROOT, env=environment,
        stdout_path=ROOT / "native/stdout", stderr_path=ROOT / "native/stderr",
        receipt_path=ROOT / "native/owner.json", qualification_seconds=(remaining - 7_000_000_000) / 1e9,
        cleanup_seconds=3)
    report["original_owner"] = owner_result
    originals = {}
    for name in ("owner.json", "owner.json.request.json", "stdout", "stderr", "owner.json.stdout.log", "owner.json.stderr.log"):
        value, _stamp = driver.read_fixed(ROOT / "native" / name, 4 << 20)
        # The owner request remains private; publish its complete hash and the
        # exact environment key names, not its environment values.
        originals[name] = {"pin": pin(value)}
        if name != "owner.json.request.json":
            originals[name]["text"] = value.decode()
    report["originals"] = originals
    observed = json.loads(originals["stdout"]["text"])
    require(observed.get("request_pin") == driver.pin(cfg_raw)
            and observed.get("owner_request_pin") == {
                key: originals["owner.json.request.json"]["pin"][key] for key in ("bytes", "sha256")}
            and owner_result.get("request_sha256") == originals["owner.json.request.json"]["pin"]["sha256"],
            "native driver and original owner must bind this exact fixture invocation")
    report["observation"] = observed
    wire_turns = [row for row in observed.get("wire_requests", []) if row["method"] == "turn/start"]
    report["requested_turns"] = len(wire_turns)
    report["turn_request_complete"] = bool(wire_turns and wire_turns[0]["complete"])
    expected_methods = ["initialize", "initialized", "account/gatewayOAuth/read",
                        "configRequirements/read", "config/read", "account/read", "account/usage/read"]
    require(len(wire_turns) == 0 and [row["method"] for row in observed["wire_requests"]] == expected_methods
            and all(row["complete"] is True for row in observed["wire_requests"]),
            "only one original-thread read and no model, create, resume, or turn requests")
    suffix = observed["private_post_configuration_wire"]
    require(suffix["path"] == str(ROOT / "post-configuration-wire.jsonl")
            and suffix["contains_initial_configuration_response"] is False
            and suffix["published_raw"] is False and suffix["complete_received_suffix"] is True,
            "complete privately retained original response suffix")
    suffix_raw, suffix_stamp = driver.read_fixed(ROOT / "post-configuration-wire.jsonl", 16 << 20)
    require(driver.pin(suffix_raw) == {key: suffix[key] for key in ("bytes", "sha256")},
            "whole original selected-thread response suffix")
    report["private_original_response_suffix"] = {"pin": pin(suffix_raw), "physical": suffix_stamp,
                                                 "published_raw": False}
    report["normal_client_credential_refresh_requested"] = True
    report["model_requests"] = 0
    report["original_six_counters_recovered"] = False
    report["original_v2_model_usage_qualified"] = False
    report["estimated_thread_usage"] = observed["protocol"]["estimated_thread_usage"]
    for key, (path, source, stamp) in captured.items():
        require(driver.read_fixed(path, 1 << 20) == (source, stamp), "captured source changed")
    for name, original in seed_originals.items():
        require(driver.read_fixed(Path(seed["root"]) / name, 8 << 20) == original, "original seed changed")
    require(driver.identify_fixed(native, 286754152) == (native_pin, native_physical), "native executable changed")
    require(driver.read_fixed(owner_path, 17601) == (owner_raw, owner_physical), "original owner changed")
    require(driver.read_fixed(ROOT / "driver-request.json", 1 << 20) == cfg_original,
            "original public fixture request changed")
    report["fixed_sources_seed_client_owner_before_after_equal"] = True
    cleanup = owner_result.get("cleanup", {})
    report["passed"] = bool(owner_result.get("status") == "OWNED_PROCESS_COMPLETED"
        and owner_result.get("returncode") == 0 and owner_result.get("supervisor_returncode") == 0
        and cleanup.get("complete") is True and cleanup.get("observed_echild") is True
        and cleanup.get("leader_reaped") is True and cleanup.get("remaining_direct_children") == []
        and cleanup.get("errors") == [] and not owner_result.get("timed_out", True)
        and observed.get("passed") is True and observed["protocol"]["query_complete"] is True
        and observed["protocol"]["original_thread_id"] == "01a24424-7079-7030-8a88-fc1d2a6b26d6"
        and observed["protocol"]["model_requests"] == 0
        and time.monotonic_ns() <= DEADLINE)
    signal.alarm(0)


try:
    main()
except BaseException as error:
    report["error"] = {"type": type(error).__name__, "frames": [
        {"file": Path(frame.filename).name, "line": frame.lineno, "function": frame.name}
        for frame in traceback.extract_tb(error.__traceback__)]}
    if type(error) is ValueError:
        report["validation_error"] = str(error)
finally:
    report["elapsed_ns"] = str(time.monotonic_ns() - START)
    report["maxrss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if created:
        create(ROOT / "RESULT.json", raw)
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()
raise SystemExit(0 if report["passed"] else 1)
