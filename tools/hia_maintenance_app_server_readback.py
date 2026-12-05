"""Physical readback of one captured app-server provider attempt.

This is a distinct evidence layout from the historical exec transport. It does
not manufacture PROCESS.json or raw streams that the new driver never retained.
The private original owner request is read locally; environment values, native
configuration responses and client stderr are not copied into public output.

Caller authentication of the complete cell, study source and installed parent
remains mandatory. This module authenticates the named provider evidence within
that boundary and never grants a parent, task, model-weight or HTTP-count claim.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import stat
import time

from tools import hia_maintenance_app_server_protocol as protocol
from tools import hia_maintenance_client_configuration as configuration

SCHEMA = "hepta.hia.maintenance-app-server-readback.v2"
SELECTION_SCHEMA = "hepta.hia.maintenance-app-server-selection.v2"
EVIDENCE_LAYOUT = "private-post-configuration-wire-v1"
PROVIDER_SCHEMA = "hepta.hia.maintenance-provider.v3"
DRIVER_SCHEMA = "hepta.hia.maintenance-app-server-driver.v1"
OWNER_SCHEMA = "hepta.hia.selfhost-process-owner.v1"
OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
ENVIRONMENT_SCHEMA = "hepta.hia.maintenance-normal-client-environment.v1"
ENVIRONMENT_KEYS = frozenset(("PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "XDG_CONFIG_HOME", "TMPDIR"))
SEED_NAMES = ("goals_1.sqlite", "goals_1.sqlite-wal", "logs_2.sqlite", "logs_2.sqlite-wal",
              "memories_1.sqlite", "memories_1.sqlite-wal", "queue_1.sqlite", "queue_1.sqlite-wal",
              "state_5.sqlite", "state_5.sqlite-wal")
SOURCE_NAMES = {
    "provider": "tools/hia_maintenance_app_server_provider.py",
    "driver": "tools/hia_maintenance_app_server_driver.py",
    "protocol": "tools/hia_maintenance_app_server_protocol.py",
    "profile": "tools/hia_maintenance_client_configuration.py",
    "owner": "tools/hia_selfhost_process_owner.py",
}
_SEAL = object()


def require(ok, reason):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_APP_SERVER_READBACK: " + reason)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def same(left, right):
    """JSON equality must preserve integer, boolean and null distinctions."""
    return encoded(left) == encoded(right)


def strict_json(raw):
    def pairs(rows):
        value = {}
        for key, item in rows:
            require(key not in value, "duplicate original JSON key")
            value[key] = item
        return value
    def nonfinite(_):
        raise ValueError("nonfinite original JSON")
    require(type(raw) is bytes and 0 < len(raw) <= 64 << 20, "bounded complete original JSON")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)


def digest(value, width=64):
    require(type(value) is str and re.fullmatch("[0-9a-f]{" + str(width) + "}", value)
            and value != "0" * width,
            "complete exact content digest")
    return value


def integer(value, lower=0, upper=(1 << 63) - 1):
    require(type(value) is int and lower <= value <= upper, "exact bounded integer")
    return value


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def content(value, maximum=512 << 20):
    require(type(value) is dict and set(value) == {"bytes", "sha256"}, "closed original content pin")
    integer(value["bytes"], 0, maximum)
    digest(value["sha256"])
    return deepcopy(value)


def absolute(value):
    require(type(value) is str and value.startswith("/") and not value.startswith("//")
            and "\0" not in value and "\\" not in value
            and all(part not in ("", ".", "..") for part in value.split("/")[1:])
            and Path(value).as_posix() == value, "canonical absolute recorded path")
    return Path(value)


def reference(value):
    require(type(value) is dict and set(value) == {"path", "bytes", "sha256", "mode"},
            "closed original file reference")
    absolute(value["path"])
    integer(value["bytes"], 1, 512 << 20)
    integer(value["mode"], 0, 0o777)
    require(value["mode"] in {0o400, 0o500, 0o600, 0o644, 0o700, 0o755}, "ordinary frozen file mode")
    digest(value["sha256"])
    return value


def validate_selection(value):
    require(type(value) is dict and set(value) == {
        "schema", "profile", "binary", "model", "version_observation", "state_seed",
        "normal_environment", "disabled_mcp_servers", "evidence_layout"}, "explicit app-server provider selection")
    require(value["schema"] == SELECTION_SCHEMA and value["profile"] == configuration.PROFILE,
            "new app-server profile cannot be relabelled as the historical exec profile")
    require(value["evidence_layout"] == EVIDENCE_LAYOUT,
            "complete private post-configuration wire is required for this new reader")
    require(type(value["model"]) is str
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value["model"]), "frozen model selector")
    for name in ("binary", "version_observation", "state_seed", "normal_environment"):
        reference(value[name])
    require(value["binary"]["mode"] & 0o111, "native provider must be executable")
    names = configuration.mcp_names(value["disabled_mcp_servers"])
    require(type(value["disabled_mcp_servers"]) is list and list(names) == value["disabled_mcp_servers"],
            "frozen observed MCP names must be sorted and complete")
    return deepcopy(value)


def _stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _parent(path):
    descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    ancestry = [_stamp(os.fstat(descriptor))[:5]]
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                            dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
            ancestry.append(_stamp(os.fstat(descriptor))[:5])
        return descriptor, ancestry
    except BaseException:
        os.close(descriptor)
        raise


class Files:
    """Repeated full reads; hashes are never reused in place of physical bytes."""
    def __init__(self, *, read_deadline_ns):
        integer(read_deadline_ns, 1)
        require(0 < read_deadline_ns - time.monotonic_ns() <= 180_000_000_000,
                "separate bounded read-only observation interval")
        self.deadline_ns = read_deadline_ns
        self.started_ns = time.monotonic_ns()
        self.rows, self.failed = {}, False
        self.complete_bytes_read = 0
        self.terminal_complete = False

    def check_clock(self):
        require(not self.failed and time.monotonic_ns() < self.deadline_ns,
                "readback invalidated or original observation deadline exhausted")

    def _read(self, name, maximum, mode, retain):
        self.check_clock()
        self.terminal_complete = False
        path = absolute(str(name))
        parent, ancestry = _parent(path)
        descriptor = None
        try:
            descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                                 dir_fd=parent)
            before = os.fstat(descriptor)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                    and before.st_uid in {0, os.geteuid()} and not before.st_mode & 0o022
                    and 0 <= before.st_size <= maximum
                    and (mode is None or stat.S_IMODE(before.st_mode) == mode), "complete ordinary physical file")
            blocks, header, total, digest_state = [], b"", 0, sha256()
            while total <= before.st_size:
                self.check_clock()
                block = os.read(descriptor, min(1 << 20, before.st_size + 1 - total))
                if not block:
                    break
                total += len(block)
                digest_state.update(block)
                if len(header) < 64:
                    header += block[:64 - len(header)]
                if retain:
                    blocks.append(block)
            fresh, current_ancestry = _parent(path)
            try:
                named = os.stat(path.name, dir_fd=fresh, follow_symlinks=False)
            finally:
                os.close(fresh)
            require(total == before.st_size and _stamp(before) == _stamp(os.fstat(descriptor)) == _stamp(named)
                    and ancestry == current_ancestry, "complete physical file or ancestry changed")
            row = {"path": str(path), "bytes": total, "sha256": digest_state.hexdigest(),
                   "mode": stat.S_IMODE(before.st_mode), "physical": _stamp(before), "ancestors": ancestry,
                   "streamed_without_retaining_binary": not retain}
            require(str(path) not in self.rows or self.rows[str(path)] == row,
                    "fixed original file changed between complete reads")
            self.rows[str(path)] = row
            self.complete_bytes_read += total
            self.check_clock()
            return b"".join(blocks) if retain else header, row
        except BaseException:
            self.failed = True
            raise
        finally:
            if descriptor is not None:
                os.close(descriptor)
            os.close(parent)

    def read(self, name, *, maximum=64 << 20, mode=None):
        return self._read(name, maximum, mode, True)[0]

    def referenced(self, row, *, stream=False):
        try:
            reference(row)
            raw, observed = self._read(row["path"], row["bytes"], row["mode"], not stream)
            require({key: observed[key] for key in ("bytes", "sha256")} ==
                    {key: row[key] for key in ("bytes", "sha256")}, "complete referenced bytes differ")
            return raw
        except BaseException:
            self.failed = True
            raise

    def terminal(self):
        for name, row in list(self.rows.items()):
            self._read(name, row["bytes"], row["mode"], not row["streamed_without_retaining_binary"])
        self.terminal_complete = True
        return self.binding()

    def binding(self):
        self.check_clock()
        return {"files": deepcopy(self.rows), "whole_bytes_rechecked": self.terminal_complete,
                "credentials_or_configuration_files_opened": False}


def source_closure(source_root, source_files, files):
    root = absolute(str(source_root))
    result, raws = {}, {}
    for role, name in SOURCE_NAMES.items():
        require(name in source_files, "frozen study omitted app-server source closure")
        row = source_files[name]
        require(type(row) is dict and set(row) == {"bytes", "sha256", "git_blob", "mode"}
                and row["mode"] in (0o644, 0o755) and type(row["mode"]) is int,
                "complete source Git row")
        integer(row["bytes"], 1, 1 << 20)
        digest(row["sha256"])
        raw = files.read(root / name, maximum=1 << 20, mode=row["mode"])
        require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
                and sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                == digest(row["git_blob"], 40), "captured source differs from frozen whole Git bytes")
        result[role], raws[role] = pin(raw), raw
    require(result["owner"]["sha256"] == OWNER_SHA256, "original process owner source changed")
    for role, module in (("profile", configuration), ("protocol", protocol)):
        require(Path(module.__file__).absolute() == root / SOURCE_NAMES[role],
                "reader executed a different source module")
    return result, raws


def native_and_environment(selected, files):
    validate_selection(selected)
    image = files.referenced(selected["binary"], stream=True)
    require(len(image) == 64 and image[:7] == b"\x7fELF\x02\x01\x01" and image[18:20] == b"\x3e\x00",
            "actual bounded complete x86-64 ELF provider image")
    binary = {key: selected["binary"][key] for key in ("path", "bytes", "sha256")}
    version_raw = files.referenced(selected["version_observation"])
    version = strict_json(version_raw)
    require(type(version) is dict and set(version) == {"returncode", "stdout", "stderr", "cli_identity"}
            and type(version["returncode"]) is int and version["returncode"] == 0
            and version["stdout"] == "codex-cli 0.159.2\n" and version["stderr"] == ""
            and same(version["cli_identity"], binary), "complete exact native version observation")
    normal_raw = files.referenced(selected["normal_environment"])
    normal = strict_json(normal_raw)
    require(type(normal) is dict and set(normal) == {
        "schema", "variables", "cli_identity", "version_observation_sha256", "source_job"}
        and normal["schema"] == ENVIRONMENT_SCHEMA and same(normal["cli_identity"], binary)
        and normal["version_observation_sha256"] == selected["version_observation"]["sha256"]
        and type(normal["variables"]) is dict
        and {"PATH", "HOME"} <= normal["variables"].keys() <= ENVIRONMENT_KEYS
        and all(type(value) is str and value and "\0" not in value for value in normal["variables"].values())
        and type(normal["source_job"]) in (str, dict) and normal["source_job"],
        "frozen normal-client environment observation")
    for name in ("HOME", "CODEX_HOME", "XDG_CONFIG_HOME", "TMPDIR"):
        if name in normal["variables"]:
            absolute(normal["variables"][name])
    # Only values from an externally observed record are returned to the caller.
    # No HOME or credential file is read, created, moved or substituted here.
    seed_raw = files.referenced(selected["state_seed"])
    seed = strict_json(seed_raw)
    require(type(seed) is dict and set(seed) == {
        "root", "files", "source_job", "preparation_receipt_sha256"}
        and type(seed["files"]) is dict and set(seed["files"]) == set(SEED_NAMES)
        and type(seed["source_job"]) in (str, dict) and seed["source_job"],
        "complete original normal-state preparation manifest")
    absolute(seed["root"]); digest(seed["preparation_receipt_sha256"])
    for name in SEED_NAMES:
        row = content(seed["files"][name], 8 << 20)
        raw = files.read(Path(seed["root"]) / name, maximum=8 << 20)
        require(pin(raw) == row, "complete frozen seed DB/WAL differs")
    return binary, version, normal, seed


def usage_readback(parsed, *, require_complete):
    """Recompute inclusive counts from every original retained notification."""
    require(type(parsed) is dict and parsed.get("schema") == protocol.SCHEMA
            and type(require_complete) is bool, "explicit app-server protocol result")
    rows = parsed.get("original_usage_records")
    require(type(rows) is list and len(rows) <= 4096, "bounded complete original usage records")
    last, observed = None, []
    for row in rows:
        require(type(row) is dict and set(row) == {"pin", "original_text"}
                and type(row["original_text"]) is str, "complete original usage text")
        raw = row["original_text"].encode()
        require(raw.endswith(b"\n") and 1 < len(raw) <= 1 << 20 and pin(raw) == content(row["pin"], 1 << 20),
                "original usage text and full pin differ")
        value = strict_json(raw)
        require(type(value) is dict and set(value) in (
            {"method", "params"}, {"method", "params", "emittedAtMs"})
            and value["method"] == "thread/tokenUsage/updated", "original usage notification envelope")
        if "emittedAtMs" in value:
            integer(value["emittedAtMs"])
        params = value["params"]
        require(type(params) is dict and set(params) == {"threadId", "turnId", "tokenUsage"}
                and params["threadId"] == parsed.get("thread_id") and params["turnId"] == parsed.get("turn_id"),
                "usage belongs to a different original thread or turn")
        token = params["tokenUsage"]
        require(type(token) is dict and set(token) == {"total", "last", "modelContextWindow"},
                "original six-counter fields")
        total, recent = protocol.usage(token["total"]), protocol.usage(token["last"])
        if token["modelContextWindow"] is not None:
            integer(token["modelContextWindow"])
        require(all(recent[key] <= total[key] for key in protocol.COUNTERS)
                and (last is None or all(total[key] >= last[key] for key in protocol.COUNTERS)),
                "original usage regressed, reset or exceeded inclusive totals")
        last = total
        observed.append(row["pin"])
    if require_complete:
        require(parsed.get("stream_valid") is True and parsed.get("protocol_error") is None
                and last is not None and last["totalTokens"] > 0, "usage completion remains unknown")
        notifications = parsed.get("notifications")
        require(type(notifications) is list and
                [row.get("pin") for row in notifications if type(row) is dict
                 and row.get("method") == "thread/tokenUsage/updated"] == observed,
                "reported usage lost an original wire notification")
        projected = dict(zip(protocol.PROJECTED, (last[key] for key in protocol.COUNTERS[1:])))
        require(same(parsed.get("six_cumulative_counters"), last) and same(parsed.get("usage"), projected)
                and type(parsed.get("charged_model_tokens")) is int
                and parsed["charged_model_tokens"] == last["inputTokens"] + last["outputTokens"]
                == last["totalTokens"], "inclusive usage projection or charge differs")
        return {"model_usage_complete": True, "six_original_counters": last, "usage": projected,
                "charged_model_tokens": last["totalTokens"], "original_records": deepcopy(rows)}
    return {"model_usage_complete": False, "six_original_counters": last,
            "usage": None, "charged_model_tokens": None, "original_records": deepcopy(rows)}


def expected_wire(cfg, parsed):
    """Reconstruct actual submitted bytes, never synthesize a server response."""
    thread = protocol.identifier(parsed.get("thread_id"))
    return [
        {"id": 0, "method": "initialize", "params": {
            "clientInfo": {"name": "hepta_maintenance_provider", "version": "1"},
            "capabilities": {"experimentalApi": True, "explicitGatewayOauth": True}}},
        {"method": "initialized"},
        {"id": 5, "method": "account/gatewayOAuth/read"},
        {"id": 2, "method": "configRequirements/read"},
        {"id": 1, "method": "config/read", "params": {"includeLayers": False, "cwd": cfg["cwd"]}},
        {"id": 3, "method": "thread/start", "params": {
            "model": cfg["model"], "modelProvider": configuration.PROVIDER_ID,
            "allowProviderModelFallback": False, "cwd": cfg["cwd"],
            "approvalPolicy": "never", "sandbox": "read-only", "ephemeral": True,
            "environments": [], "experimentalRawEvents": False}},
        {"id": 4, "method": "turn/start", "params": {
            "threadId": thread, "input": [{"type": "text", "text": cfg["prompt"], "text_elements": []}],
            "environments": [], "outputSchema": cfg["response_schema"]}},
    ]


def wire_readback(cfg, report, parsed):
    expected = expected_wire(cfg, parsed)
    rows = report.get("wire_requests")
    require(type(rows) is list and len(rows) == len(expected), "seven original writes on the single connection")
    requests = []
    for row, value in zip(rows, expected):
        raw = protocol.wire(value)
        require(type(row) is dict and set(row) == {"method", "id", "pin", "written_bytes", "complete"}
                and row["method"] == value["method"] and type(row["id"]) is type(value.get("id"))
                and row["id"] == value.get("id") and content(row["pin"], 1 << 20) == pin(raw)
                and type(row["written_bytes"]) is int and row["written_bytes"] == len(raw)
                and row["complete"] is True, "original wire write was partial, rebound, duplicated or changed")
        if "id" in value:
            requests.append({"id": value["id"], "method": value["method"], "pin": pin(raw)})
    require(same(parsed.get("requests"), requests), "driver writes differ from protocol submission records")
    responses = parsed.get("responses")
    require(type(responses) is list and len(responses) == len(requests), "all original response identities")
    for row, wanted in zip(responses, requests):
        require(type(row) is dict and set(row) == {"id", "pin"} and type(row["id"]) is int
                and row["id"] == wanted["id"] and content(row["pin"], 1 << 20)["bytes"] > 1,
                "original correlated response identity differs")
    require(type(parsed.get("turn_start_requests")) is int and parsed["turn_start_requests"] == 1
            and parsed.get("same_process_configuration_required") is True,
            "original single turn and same-process configuration required")
    return {"request_count": len(rows), "turn_start_requests": 1,
            "actual_written_request_pins": [deepcopy(row["pin"]) for row in rows],
            "private_response_contents_not_reconstructed": True}


def _owner_readback(request_raw, owner_raw, returned, *, output, cfg, interpreter,
                    provider_parent_pid, environment, original_interval):
    request, owner = strict_json(request_raw), strict_json(owner_raw)
    require(type(request) is dict and set(request) == {
        "schema", "command", "cwd", "env", "stdout_path", "stderr_path", "receipt_path",
        "parent_pid", "started_ns", "deadline_ns", "qualification_seconds", "cleanup_seconds",
        "implementation_sha256"}, "complete original owner request")
    require(type(original_interval) is dict and set(original_interval) ==
            {"origin_ns", "deadline_ns", "boot_id"}, "original cell clock domain")
    start = integer(original_interval["origin_ns"])
    deadline = integer(original_interval["deadline_ns"], 1)
    require(deadline - start == 180_000_000_000
            and type(original_interval["boot_id"]) is str
            and original_interval["boot_id"] ==
                Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip(),
            "original same-host cell interval and boot")
    invocation_start = integer(cfg["invocation_started_ns"])
    invocation_deadline = integer(cfg["invocation_deadline_ns"], 1)
    integer(provider_parent_pid, 1)
    require(start <= invocation_start < invocation_deadline <= deadline
            and type(request["parent_pid"]) is int and request["parent_pid"] == provider_parent_pid
            and request["schema"] == OWNER_SCHEMA and request["implementation_sha256"] == OWNER_SHA256
            and type(request["qualification_seconds"]) in (int, float)
            and 0 < request["qualification_seconds"] <= 180
            and type(request["cleanup_seconds"]) is int and request["cleanup_seconds"] == 3,
            "provider cannot renew or enlarge the original cell owner")
    request_start = integer(request["started_ns"])
    request_end = integer(request["deadline_ns"], 1)
    require(invocation_start <= request_start < request_end
            and request_end - request_start == int(request["qualification_seconds"] * 1_000_000_000)
            and request_end + 3_000_000_000 <= invocation_deadline,
            "original native owner and cleanup must fit the invocation")
    expected_command = [str(absolute(str(interpreter))), "-I", "-B",
                        str(output / "sources/driver.py"), str(output / "driver-request.json"),
                        str(output / "native/owner.json.request.json")]
    require(request["command"] == expected_command and request["cwd"] == str(output)
            and request["env"] == environment
            and request["stdout_path"] == str(output / "native/stdout")
            and request["stderr_path"] == str(output / "native/stderr")
            and request["receipt_path"] == str(output / "native/owner.json"),
            "original owner command, normal environment or output namespace differs")
    require(type(owner) is dict and type(returned) is dict
            and all(key in returned and same(returned[key], value) for key, value in owner.items())
            and returned.get("receipt_sha256") == sha256(owner_raw).hexdigest()
            and returned.get("supervisor_returncode") == 0
            and type(returned.get("supervisor_returncode")) is int,
            "provider return differs from the complete original owner receipt")
    require(owner.get("schema") == OWNER_SCHEMA
            and owner.get("implementation_sha256") == OWNER_SHA256
            and owner.get("request_sha256") == sha256(request_raw).hexdigest()
            and owner.get("parent_pid") == provider_parent_pid
            and type(owner.get("parent_pid")) is int
            and owner.get("qualification_seconds") == request["qualification_seconds"]
            and type(owner.get("cleanup_seconds")) is int and owner["cleanup_seconds"] == 3
            and owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and owner.get("timed_out") is False and owner.get("exit_observed_before_deadline") is True
            and owner.get("subreaper_enabled") is True and owner.get("event_overflow") is False,
            "original native process remains unsettled")
    cleanup = owner.get("cleanup")
    require(type(cleanup) is dict and cleanup.get("complete") is True
            and cleanup.get("leader_reaped") is True and cleanup.get("observed_echild") is True
            and cleanup.get("deadline_exceeded") is False
            and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == [],
            "original native cleanup remains unsettled")
    integer(cleanup.get("elapsed_ns"), 0, 3_000_000_000)
    cleanup_start = integer(cleanup.get("started_ns"))
    require(cleanup_start >= request_start
            and cleanup_start + cleanup["elapsed_ns"] <= invocation_deadline,
            "actual cleanup endpoint exceeds original allowance")
    events = owner.get("events")
    require(type(events) is list and events, "original owner lifecycle events are absent")
    started = [row for row in events if row.get("kind") == "qualification_started"]
    exited = [row for row in events if row.get("kind") == "qualification_exit_observed"]
    require(len(started) == len(exited) == 1
            and started[0].get("pid") == exited[0].get("pid") == owner.get("qualification_pid")
            and type(owner.get("qualification_pid")) is int
            and request_start <= integer(started[0].get("monotonic_ns")) <
                integer(exited[0].get("monotonic_ns")) <= request_end,
            "original driver process endpoints differ")
    return {"request": pin(request_raw), "receipt": pin(owner_raw),
            "native_started_ns": started[0]["monotonic_ns"],
            "native_exit_observed_ns": exited[0]["monotonic_ns"],
            "cleanup_started_ns": cleanup_start,
            "cleanup_ended_ns": cleanup_start + cleanup["elapsed_ns"],
            "normal_environment_sha256": sha256(encoded(environment)).hexdigest(),
            "observed_echild": True}


def _configuration_projection(parsed, selected):
    value = parsed.get("configuration")
    require(type(value) is dict and value.get("schema") == configuration.SCHEMA
            and value.get("profile") == configuration.PROFILE
            and value.get("upstream_commit") == configuration.UPSTREAM_COMMIT
            and value.get("model") == selected["model"] and value.get("reasoning_effort") == "low"
            and value.get("provider_id") == configuration.PROVIDER_ID
            and same(value.get("provider"), configuration.PROVIDER)
            and value.get("disabled_features") == list(configuration.DISABLED_FEATURES)
            and value.get("disabled_mcp_servers") == selected["disabled_mcp_servers"]
            and value.get("managed_requirements_preserved") is True
            and value.get("credential_files_read_by_observer") is False
            and value.get("credentials_copied") is False and value.get("home_or_codex_home_changed") is False
            and value.get("endpoint_override") is False
            and value.get("http_request_count_attested") is False
            and value.get("model_weight_attested") is False,
            "effective same-process configuration projection differs")
    caps = parsed.get("capability_observations")
    require(type(caps) is dict and all(
        type(caps.get(key)) is dict and caps[key].get("exact_requested_value") is True
        for key in ("approval_policy", "sandbox_mode", "web_search", "mcp_servers", "project_doc_max_bytes")),
        "actual capability restrictions differ")
    require(type(caps.get("mcp_server_entries")) is int
            and caps["mcp_server_entries"] == len(selected["disabled_mcp_servers"])
            and same(caps.get("mcp_enabled_counts"),
                {"true": 0, "false": len(selected["disabled_mcp_servers"]), "unspecified": 0})
            and caps.get("mcp_names_sha256") == sha256(encoded(selected["disabled_mcp_servers"])).hexdigest(),
            "effective original MCP inventory differs")
    require(parsed.get("gateway") == {
        "provider_id": configuration.PROVIDER_ID, "required": False,
        "explicit_login_capability_observed": True}, "original normal gateway readiness differs")
    return deepcopy(value)


def _chunk_bytes(root, row, files):
    require(type(row) is dict and set(row) == {"bytes", "sha256", "chunks"},
            "complete evidence object stream")
    integer(row["bytes"], 0, 64 << 20)
    digest(row["sha256"])
    require(type(row["chunks"]) is list and len(row["chunks"]) <= 64,
            "bounded original evidence chunks")
    chunks = []
    for key in row["chunks"]:
        digest(key)
        raw = files.read(root / key, maximum=1 << 20, mode=0o400)
        require(sha256(raw).hexdigest() == key, "original evidence chunk differs")
        chunks.append(raw)
    raw = b"".join(chunks)
    require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")}, "whole evidence object differs")
    return raw


def post_configuration_readback(cfg, report, receipt, parsed, output, files):
    """Replay only actual retained suffix lines after validated configuration.

    The four excluded initial responses are never synthesized. Their reported
    pins and validated projection are the explicitly limited prelude, subject
    to the caller's source/owner authentication. Every later response, event,
    answer, warning and usage update is reprocessed from its complete private
    original bytes. No raw private response is included in the returned report.
    """
    row = report.get("private_post_configuration_wire")
    require(type(row) is dict and set(row) == {
        "path", "bytes", "sha256", "lines", "complete_received_suffix",
        "contains_initial_configuration_response", "published_raw"}
        and row["path"] == str(output / "post-configuration-wire.jsonl")
        and row["complete_received_suffix"] is True
        and row["contains_initial_configuration_response"] is False
        and row["published_raw"] is False, "complete private original suffix identity")
    integer(row["bytes"], 1, 16 << 20); integer(row["lines"], 1, 4096); digest(row["sha256"])
    raw = files.read(row["path"], maximum=16 << 20, mode=0o600)
    require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
            and raw.endswith(b"\n"), "whole private suffix bytes differ or have no final EOF line")
    actual = files.rows[row["path"]]["physical"]
    driver_physical = [actual[0], actual[1], actual[2], actual[5], actual[3], actual[4],
                       actual[6], str(actual[7]), str(actual[8])]
    retained = receipt.get("private_post_configuration_wire")
    require(type(retained) is dict and set(retained) == {"path", "pin", "physical", "raw_delivery_policy"}
            and retained["path"] == row["path"] and content(retained["pin"], 16 << 20) == pin(raw)
            and same(retained["physical"], driver_physical)
            and retained["raw_delivery_policy"] == "private original; publish only digest until reviewed",
            "wrapper private suffix physical custody differs from complete original bytes")
    lines = [line + b"\n" for line in raw.split(b"\n")[:-1]]
    require(len(lines) == row["lines"] and all(1 < len(line) <= 1 << 20 for line in lines),
            "complete bounded suffix line inventory")
    values = [strict_json(line) for line in lines]
    require(all(type(value) is dict and ("id" not in value or
                type(value["id"]) is int and value["id"] in (3, 4)) for value in values),
            "suffix contains an excluded initial response, server request or foreign id")
    after = [{"method": value.get("method"), "pin": pin(line)}
             for line, value in zip(lines, values) if "id" not in value]
    notifications = parsed.get("notifications")
    require(type(notifications) is list and len(notifications) >= len(after)
            and same(notifications[len(notifications) - len(after):], after),
            "post-configuration event inventory differs from private original lines")
    before = notifications[:len(notifications) - len(after)]
    require(all(type(item) is dict and set(item) == {"method", "pin"}
                and item.get("method") in protocol.PASSIVE | {"warning"}
                for item in before), "unreviewed pre-configuration event claims")
    for item in before:
        require(content(item["pin"], 1 << 20)["bytes"] > 1, "original prefix notification pin")
    conversation = protocol.Conversation(model=cfg["model"], cwd=cfg["cwd"],
        prompt=cfg["prompt"].encode(), response_schema=cfg["response_schema"],
        disabled_mcp_servers=cfg["disabled_mcp_servers"])
    # This is a named validation boundary, not manufactured server input.
    # wire_readback already authenticated the exact ordered request records;
    # _configuration_projection checked the actual captured source projection.
    conversation.configuration = deepcopy(parsed["configuration"])
    conversation.capabilities = deepcopy(parsed["capability_observations"])
    conversation.gateway = deepcopy(parsed["gateway"])
    conversation.pending = 3
    conversation.request_ids = {0, 5, 2, 1, 3}
    conversation.sent = deepcopy(parsed["requests"][:5])
    conversation.responses = deepcopy(parsed["responses"][:4])
    conversation.notifications = deepcopy(before)
    conversation.lines = 4 + len(before)
    generated_requests = []
    for line in lines:
        generated_requests.extend(conversation.receive(line))
    require(same(generated_requests, [expected_wire(cfg, parsed)[-1]]),
            "actual private suffix did not yield exactly the original sole turn request")
    replayed = conversation.result(stream_complete=True)
    require(same(replayed, parsed) and replayed["stream_valid"] is True,
            "original suffix answer, usage or completed protocol differs from reported projection")
    require(report["original_stream_pins"]["stdout"]["bytes"] >= len(raw),
            "private suffix exceeds the original whole stdout extent")
    return {"path": row["path"], **pin(raw), "lines": len(lines),
            "physical": deepcopy(actual), "complete_suffix_replayed": True,
            "initial_configuration_response_reconstructed": False,
            "initial_response_pins_only": deepcopy(parsed["responses"][:4]),
            "raw_published": False}


class UnsettledProvider(ValueError):
    """A refusal retains observed file identities without granting completion."""
    def __init__(self, reason, files):
        super().__init__("E_HIA_APP_SERVER_UNSETTLED: " + reason)
        self.observed_file_prefix = deepcopy(files.rows)
        self.known_model_tokens = None
        self.model_usage_complete = False
        self.parent_qualified = False


class AppServerReadback:
    def __init__(self, seal, files, result):
        require(seal is _SEAL, "physical readback must use the original complete reader")
        self._files, self._result = files, deepcopy(result)
        self._failed = False

    @property
    def binding(self):
        require(not self._failed, "provider evidence was invalidated")
        return deepcopy(self._result)

    def check_files(self):
        require(not self._failed, "provider evidence was invalidated")
        try:
            require(self._files.terminal() == self._result["physical_files"],
                    "complete provider evidence changed")
            return self.binding
        except BaseException:
            self._failed = True
            raise


def read_completed_attempt(*, output, object_root, request_raw, receipt_raw, expected_prompt,
                           selected, source_root, source_files, original_interval,
                           provider_parent_pid, interpreter, read_deadline_ns):
    """Re-read a provider whose original complete process and usage both settled.

    Unknown, missing or partial attempts raise UnsettledProvider. Their original
    records remain available and the caller must retain the cell in its
    denominator. No private audit or calibration permission comes from this
    provider-only object.
    """
    files = Files(read_deadline_ns=read_deadline_ns)
    started = time.monotonic_ns()
    try:
        output, objects = absolute(str(output)), absolute(str(object_root))
        require(type(expected_prompt) is bytes and 0 < len(expected_prompt) <= 256 << 10,
                "complete externally reconstructed public prompt")
        selection = validate_selection(selected)
        request, receipt = strict_json(request_raw), strict_json(receipt_raw)
        require(encoded(request) == request_raw and encoded(receipt) == receipt_raw
                and type(request) is dict and type(receipt) is dict
                and receipt.get("schema") == PROVIDER_SCHEMA
                and receipt.get("request_sha256") == sha256(request_raw).hexdigest(),
                "complete canonical original request and provider receipt")
        for raw in (request_raw, receipt_raw):
            require(files.read(objects / sha256(raw).hexdigest(), mode=0o400) == raw,
                    "original cell object differs from supplied whole bytes")
        sources, source_raws = source_closure(source_root, source_files, files)
        binary, version, normal, seed = native_and_environment(selection, files)
        for role in ("driver", "protocol", "profile", "owner"):
            require(files.read(output / "sources" / (role + ".py"), maximum=1 << 20, mode=0o400)
                    == source_raws[role], "captured attempt source differs from admitted source")
        cfg_raw = files.read(output / "driver-request.json", maximum=1 << 20, mode=0o400)
        cfg = strict_json(cfg_raw)
        require(type(cfg) is dict and set(cfg) == {
            "schema", "binary", "model", "cwd", "output", "disabled_mcp_servers",
            "prompt", "response_schema", "driver_pin", "invocation_started_ns",
            "invocation_deadline_ns", "profile", "protocol"}
            and encoded(cfg) + b"\n" == cfg_raw and cfg["schema"] == DRIVER_SCHEMA
            and cfg["binary"] == {"path": binary["path"], "pin": {key: binary[key] for key in ("bytes", "sha256")}}
            and cfg["model"] == selection["model"] and cfg["cwd"] == str(output / "cwd")
            and cfg["output"] == str(output) and cfg["disabled_mcp_servers"] == selection["disabled_mcp_servers"]
            and type(cfg["prompt"]) is str and cfg["prompt"].encode() == expected_prompt
            and same(cfg["response_schema"], request.get("response_schema"))
            and cfg["driver_pin"] == sources["driver"],
            "original invocation differs from frozen public prompt or source selection")
        for role in ("profile", "protocol"):
            require(cfg[role] == {"path": str(output / "sources" / (role + ".py")), "pin": sources[role]},
                    "original driver source descriptor differs")
        raw_report = files.read(output / "native/stdout", maximum=16 << 20)
        report = strict_json(raw_report)
        require(type(report) is dict and report.get("schema") == DRIVER_SCHEMA
                and same(report, receipt.get("driver")) and report.get("request_pin") == pin(cfg_raw)
                and _chunk_bytes(objects, receipt["raw"]["driver_report"], files) == raw_report,
                "original driver output, captured chunks or request binding differs")
        owner_raw = files.read(output / "native/owner.json", maximum=4 << 20, mode=0o600)
        owner_request_raw = files.read(output / "native/owner.json.request.json", maximum=1 << 20, mode=0o600)
        require(_chunk_bytes(objects, receipt["raw"]["owner_receipt"], files) == owner_raw
                and report.get("owner_request_pin") == pin(owner_request_raw)
                and receipt.get("owner_request_pin") == pin(owner_request_raw),
                "original complete owner request/receipt binding differs")
        owner_binding = _owner_readback(owner_request_raw, owner_raw, receipt.get("original_owner"),
            output=output, cfg=cfg, interpreter=interpreter, provider_parent_pid=provider_parent_pid,
            environment=normal["variables"], original_interval=original_interval)
        for name in ("stderr", "owner.json.stdout.log", "owner.json.stderr.log"):
            require(files.read(output / "native" / name, maximum=4 << 20) == b"",
                    "original successful owner/driver stream is not empty")
        provider = receipt.get("provider")
        require(type(provider) is dict and provider.get("schema") == PROVIDER_SCHEMA
                and provider.get("transport") == protocol.SCHEMA
                and provider.get("cli_identity") == binary and provider.get("model") == selection["model"]
                and same(provider.get("version_observation"), version)
                and provider.get("client_profile") == configuration.PROFILE
                and provider.get("reasoning_effort") == "low"
                and provider.get("original_cell_deadline_ns") == original_interval["deadline_ns"]
                and type(provider.get("original_cell_deadline_ns")) is int
                and provider.get("disabled_mcp_servers") == selection["disabled_mcp_servers"]
                and provider.get("source_identities") ==
                    {role: sources[role] for role in ("driver", "protocol", "profile", "owner")}
                and provider.get("state_seed_manifest_sha256") == sha256(encoded(seed)).hexdigest()
                and provider.get("state_preparation_receipt_sha256") == seed["preparation_receipt_sha256"]
                and provider.get("upstream_protocol_blobs") == protocol.UPSTREAM,
                "provider selected a different admitted source, environment or state preparation")
        require(report.get("passed") is True and type(report.get("client_launches")) is int
                and report["client_launches"] == 1 and type(report.get("client_pid")) is int and report["client_pid"] > 0
                and type(report.get("client_returncode_observed")) is int
                and report["client_returncode_observed"] == 0
                and report.get("streams_complete") is True and report.get("remaining_stream_names") == []
                and report.get("pending_line_pin") == pin(b"")
                and report.get("fixed_inputs_before_after_equal") is True
                and report.get("home_changed") is False and report.get("credential_files_read") is False
                and report.get("credential_files_copied") is False
                and report.get("raw_client_config_retained") is False
                and report.get("raw_client_stderr_retained") is False,
                "single original app-server process or its complete streams remain unsettled")
        require(report.get("argv") == configuration.configuration_command(binary["path"], selection["model"], output,
                    disabled_mcp_servers=selection["disabled_mcp_servers"]),
                "actual normal-client command differs")
        stream_pins = report.get("original_stream_pins")
        require(type(stream_pins) is dict and set(stream_pins) == {"stdout", "stderr"},
                "original client stream pins are absent")
        content(stream_pins["stdout"], 16 << 20); content(stream_pins["stderr"], 4 << 20)
        parsed = report.get("protocol")
        projection = _configuration_projection(parsed, selection)
        wire = wire_readback(cfg, report, parsed)
        suffix = post_configuration_readback(cfg, report, receipt, parsed, output, files)
        usage = usage_readback(parsed, require_complete=True)
        for name in ("usage", "charged_model_tokens", "stream_valid", "protocol_error", "answer", "content_error",
                     "six_cumulative_counters", "original_usage_records"):
            require(same(receipt.get(name), parsed.get(name)), "provider receipt differs from original protocol data")
        process = receipt.get("process")
        require(type(process) is dict and set(process) == {
            "status", "wall_ns", "returncode", "cleanup_confirmed", "leader_reaped", "streams_complete"}
            and process["status"] == "exited" and type(process["returncode"]) is int and process["returncode"] == 0
            and process["cleanup_confirmed"] is True and process["leader_reaped"] is True
            and process["streams_complete"] is True and receipt.get("provider_process_and_usage_settled") is True
            and receipt.get("fixed_inputs_before_after_equal") is True,
            "provider wrapper did not close original evidence")
        elapsed = integer(process["wall_ns"])
        total_elapsed = integer(receipt.get("total_observed_wall_ns"))
        require(total_elapsed == elapsed,
                "one final wrapper endpoint must include every original receipt and source readback cost")
        require(cfg["invocation_started_ns"] + total_elapsed >= owner_binding["cleanup_ended_ns"],
                "wrapper final endpoint precedes its actual original owner cleanup")
        remaining = integer(receipt.get("remaining_wall_ns"), 1, 180_000_000_000)
        tokens = integer(receipt.get("remaining_tokens"), 1, 32768)
        started_ns = integer(cfg["invocation_started_ns"])
        deadline_ns = integer(cfg["invocation_deadline_ns"], 1)
        require(deadline_ns == min(original_interval["deadline_ns"], started_ns + remaining)
                and receipt.get("original_remaining_deadline_ns") == deadline_ns,
                "provider invocation renewed the original remaining budget")
        within = (started_ns + total_elapsed <= deadline_ns and total_elapsed <= remaining
                  and usage["charged_model_tokens"] <= tokens)
        require(type(receipt.get("within_original_remaining_allowance")) is bool
                and receipt["within_original_remaining_allowance"] is within,
                "measured original cost does not match its budget classification")
        answer = parsed.get("answer")
        content_rejected = parsed.get("content_rejected_with_known_usage")
        require(type(content_rejected) is bool and (type(answer) is dict or
                answer is None and content_rejected and type(parsed.get("content_error")) is str),
                "original terminal answer or content refusal is missing")
        require(receipt.get("status") == ("completed" if within and answer is not None else "failed")
                and receipt.get("recoverable_content_rejection") is bool(within and content_rejected),
                "known settled failure or answer classification differs")
        files.terminal()
        result = {
            "schema": SCHEMA, "status": "SETTLED_PROVIDER_READBACK",
            "provider_status": receipt["status"], "within_original_remaining_allowance": within,
            "request": pin(request_raw), "receipt": pin(receipt_raw), "driver": pin(raw_report),
            "original_owner": owner_binding, "wire": wire, "configuration_projection": projection,
            "usage": usage, "sources": sources,
            "original_stream_pins": deepcopy(stream_pins), "physical_files": files.binding(),
            "private_post_configuration_wire": suffix,
            "observed_readback_interval": {"started_ns": started, "ended_ns": time.monotonic_ns()},
            "complete_bytes_read": files.complete_bytes_read,
            "original_invocation_interval": {"started_ns": started_ns, "deadline_ns": deadline_ns,
                                             "work_ended_ns": started_ns + elapsed,
                                             "wrapper_endpoint_ns": started_ns + total_elapsed},
            "parent_qualified": False, "cell_qualified": False, "private_audit_authorized": False,
            "model_weight_attested": False, "provider_http_request_count": None,
            "client_stdout_retention": "whole stream hash and complete private post-configuration suffix; excluded initial responses are not reconstructed",
            "client_stderr_retention": "whole original hash only",
        }
        return AppServerReadback(_SEAL, files, result)
    except BaseException as error:
        raise UnsettledProvider(type(error).__name__ + ": " + str(error), files) from error
