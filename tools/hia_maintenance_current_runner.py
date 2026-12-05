"""One frozen maintenance cell inside its original 180+3 process owner.

This launcher never creates a task, an answer, an installation or a hidden
oracle. An external canonical plan supplies every source and physical parent
identity. The owned child repeats complete admissions before calling run_cell;
its clock is the original owner's request, never a newly opened 180 seconds.
An output directory is a permanent single-use intent, including UNKNOWN work.
All outcomes remain unqualified until an independent reader admits the complete
original owner, child, provider and loaded-byte evidence.
"""
from __future__ import annotations

import argparse
import base64
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.abc
import importlib.util
import importlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import types


SCHEMA = "hepta.hia.maintenance-current-app-server-runner.v1"
PLAN_SCHEMA = "hepta.hia.maintenance-current-app-server-plan.v1"
STUDY_SCHEMA = "hepta.hia.maintenance-study-source.v3"
SELF = "tools/hia_maintenance_current_runner.py"
OWNER = "tools/hia_selfhost_process_owner.py"
PROTOCOL = "benchmarks/hia_agent_maintenance_v3/PROTOCOL.json"
CURRENT_PROFILE = "benchmarks/hia_agent_maintenance_v3/CURRENT_APP_SERVER_PROFILE.json"
PROFILE_SCHEMA = "hepta.hia.maintenance-current-app-server-profile.v1"
PROVIDER_SELECTION_SCHEMA = "hepta.hia.maintenance-app-server-selection.v2"
PROVIDER_PROFILE = "codex-0.159.2-openai-no-resend-v2"
PROVIDER_EVIDENCE_LAYOUT = "private-post-configuration-wire-v1"
OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
ARMS = ("fixed", "greedy", "ordinary", "ndu")
TASK_COUNTS = {"calibration": 2, "heldout": 8}
BUDGET = {"wall_ns": 180_000_000_000, "cleanup_ns": 3_000_000_000,
          "model_tokens": 32768, "native_ns": 10_000_000_000,
          "native_memory_bytes": 536870912, "mcp_wire_calls": 192,
          "max_provider_turns": 3, "max_candidates": 3}
LIMIT = 64 << 20
ENVIRONMENT = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
               "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_RUNNER: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def strict_json(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, "duplicate JSON field")
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("nonfinite JSON value: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def shape(value, fields, label):
    require(type(value) is dict and set(value) == set(fields), "closed " + label)


def digest(value, label, length=64):
    require(type(value) is str and re.fullmatch("[0-9a-f]{" + str(length) + "}", value)
            and value != "0" * length, "explicit complete " + label)
    return value


def physical_path(value, label):
    require(type(value) is str and value.startswith("/") and not value.startswith("//")
            and "\0" not in value and Path(value).as_posix() == value
            and all(part not in {".", ".."} for part in Path(value).parts),
            "canonical absolute " + label)
    return Path(value)


def identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def read_regular(path, maximum=LIMIT, mode=None):
    path = physical_path(str(path), "input path")
    require(path.parent.resolve(strict=True) == path.parent, "nofollow physical input ancestry")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in {0, os.geteuid()} and not before.st_mode & 0o022
                and 0 <= before.st_size <= maximum
                and (mode is None or stat.S_IMODE(before.st_mode) == mode), "ordinary complete physical input")
        chunks, left = [], before.st_size
        while left:
            chunk = os.read(descriptor, min(left, 1 << 20))
            require(chunk, "short physical input")
            chunks.append(chunk); left -= len(chunk)
        require(not os.read(descriptor, 1) and identity(before) == identity(os.fstat(descriptor))
                == identity(path.lstat()), "physical input changed during complete read")
        return b"".join(chunks), identity(before)
    finally:
        os.close(descriptor)


def file_reference(value):
    shape(value, {"path", "bytes", "sha256", "mode"}, "physical file reference")
    physical_path(value["path"], "referenced path")
    require(type(value["bytes"]) is int and 0 < value["bytes"] <= 512 << 20
            and type(value["mode"]) is int and value["mode"] in {0o400, 0o500, 0o600, 0o644, 0o700, 0o755},
            "bounded complete physical file reference")
    digest(value["sha256"], "file SHA256")
    return value


def read_reference(value):
    file_reference(value)
    raw, stamp = read_regular(Path(value["path"]), value["bytes"], value["mode"])
    require(pin(raw) == {key: value[key] for key in ("bytes", "sha256")}, "complete referenced bytes differ")
    return raw, stamp


def canonical(raw, expected, label):
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT
            and sha256(raw).hexdigest() == digest(expected, label), "complete " + label + " bytes differ")
    value = strict_json(raw)
    require(encoded(value) == raw, label + " must be complete canonical JSON without a suffix")
    return value


def create(path, raw):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent
            and type(raw) is bytes, "new original intent or receipt path")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o400)
    try:
        offset = 0
        while offset < len(raw):
            count = os.write(descriptor, raw[offset:]); require(count > 0, "short original evidence write")
            offset += count
        os.fchmod(descriptor, 0o400); os.fsync(descriptor)
    finally:
        os.close(descriptor)
    require(read_regular(path, max(1, len(raw)), 0o400)[0] == raw, "original evidence publication differs")
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


def boot_id():
    value = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    require(re.fullmatch("[0-9a-f-]{36}", value), "Linux timing boot identity")
    return value


def process_identity(pid):
    raw = (Path("/proc") / str(pid) / "stat").read_bytes()
    require(raw.startswith((str(pid) + " (").encode()) and len(raw) <= 65536, "original process stat")
    fields = raw[raw.rfind(b")") + 2:].split()
    require(len(fields) >= 20, "complete original process stat")
    return {"pid": pid, "ppid": int(fields[1]), "start_ticks": int(fields[19])}


def validate_provider_selection(value):
    shape(value, {"schema", "profile", "binary", "model", "version_observation", "state_seed",
                  "normal_environment", "disabled_mcp_servers", "evidence_layout"},
          "explicit app-server provider selection")
    require(value["schema"] == PROVIDER_SELECTION_SCHEMA and value["profile"] == PROVIDER_PROFILE
            and value["evidence_layout"] == PROVIDER_EVIDENCE_LAYOUT,
            "the current runner requires the explicit app-server evidence profile")
    for name in ("binary", "version_observation", "state_seed", "normal_environment"):
        file_reference(value[name])
    require(value["binary"]["mode"] & 0o111,
            "actual native provider must retain its executable mode")
    require(type(value["model"]) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value["model"]),
            "explicit actual model selector")
    names = value["disabled_mcp_servers"]
    require(type(names) is list and len(names) <= 64
            and all(type(name) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", name) for name in names)
            and names == sorted(set(names)), "complete sorted observed MCP names")
    return value

def inherited_normal_environment(selected):
    """Read one frozen observation, never credentials or a replacement HOME."""
    raw, physical = read_reference(selected["normal_environment"])
    value = canonical(raw, selected["normal_environment"]["sha256"], "normal environment")
    shape(value, {"schema", "variables", "cli_identity", "version_observation_sha256", "source_job"},
          "normal-client environment observation")
    variables = value["variables"]
    keys = {"PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "XDG_CONFIG_HOME", "TMPDIR"}
    require(value["schema"] == "hepta.hia.maintenance-normal-client-environment.v1"
            and type(variables) is dict and {"PATH", "HOME"} <= variables.keys() <= keys
            and all(type(item) is str and item and "\0" not in item for item in variables.values())
            and value["cli_identity"] == {key: selected["binary"][key] for key in ("path", "bytes", "sha256")}
            and value["version_observation_sha256"] == selected["version_observation"]["sha256"]
            and type(value["source_job"]) in (str, dict) and value["source_job"],
            "complete normal environment source observation differs")
    require(not any(key in os.environ for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "CHATGPT_API_KEY")),
            "an inherited credential may not enter the original owner request")
    actual = {key: os.environ[key] for key in keys if key in os.environ}
    require(encoded(actual) == encoded(variables),
            "normal HOME/CODEX_HOME and allowed environment must be inherited unchanged")
    for name in ("HOME", "CODEX_HOME", "XDG_CONFIG_HOME", "TMPDIR"):
        if name in variables:
            physical_path(variables[name], "observed normal environment path")
    return {**variables, "PYTHONDONTWRITEBYTECODE": "1"}, {
        "reference": deepcopy(selected["normal_environment"]), "physical": physical,
        "environment_names": sorted(variables), "environment_sha256": sha256(encoded(variables)).hexdigest(),
        "home_changed": False, "credential_files_read": False, "credential_values_copied": False}

def validate_current_profile(raw, plan, historical_protocol_raw):
    value = canonical(raw, plan["current_profile"]["sha256"], "current study profile")
    shape(value, {"schema", "status", "base_protocol", "arms", "task_counts", "budget", "provider",
                  "parent", "old_records_remain_separate", "contains_private_task_material"}, "current study profile")
    require(value["schema"] == PROFILE_SCHEMA and value["status"] == "FROZEN"
            and value["arms"] == list(ARMS) and value["task_counts"] == TASK_COUNTS
            and value["budget"] == BUDGET and all(type(v) is int for v in value["budget"].values())
            and value["old_records_remain_separate"] is True and value["contains_private_task_material"] is False,
            "current profile is still draft or changes the registered cohort and budgets")
    shape(value["base_protocol"], {"path", "bytes", "sha256", "git_blob"}, "unchanged historical protocol")
    require(value["base_protocol"] == {"path": PROTOCOL, **pin(historical_protocol_raw),
        "git_blob": sha1(b"blob " + str(len(historical_protocol_raw)).encode() + b"\0" + historical_protocol_raw).hexdigest()},
        "the explicit current profile must retain the complete historical protocol")
    require(encoded(value["provider"]) == encoded({"selection_schema": PROVIDER_SELECTION_SCHEMA,
        "profile": PROVIDER_PROFILE, "evidence_layout": PROVIDER_EVIDENCE_LAYOUT,
        "model": plan["provider"]["model"], "charged_fields": ["input_tokens", "output_tokens"],
        "all_six_original_counters_retained": True, "unknown_usage_is_zero": False}),
        "new provider profile differs from the preregistered usage and evidence contract")
    shape(value["parent"], {"reader_profile", "source_selection_sha256", "supplemental_source_profile"},
          "current parent source registration")
    digest(value["parent"]["source_selection_sha256"], "registered F/D/R selection")
    require(value["parent"] == {"reader_profile": "hepta.hia.maintenance-current-parent.v1",
        "source_selection_sha256": plan["parent"]["source_selection"]["sha256"],
        "supplemental_source_profile": "original-lifecycle-jobs-source-v1"},
        "current profile and actual complete parent selection differ")
    return value


def validate_plan(raw, expected):
    plan = canonical(raw, expected, "plan")
    shape(plan, {"schema", "study", "parent", "provider", "grammar", "support", "cells",
                 "budget", "output_root", "shared_preparation", "audit_commitment_sha256", "current_profile"}, "complete runner plan")
    require(plan["schema"] == PLAN_SCHEMA and plan["budget"] == BUDGET
            and all(type(value) is int for value in plan["budget"].values()), "original cell budget and plan schema")
    digest(plan["audit_commitment_sha256"], "preregistered private audit manifest commitment")
    physical_path(plan["output_root"], "single-use output root")
    study = plan["study"]
    shape(study, {"root", "commit", "tree", "inventory"}, "study source")
    physical_path(study["root"], "study root")
    digest(study["commit"], "study commit", 40); digest(study["tree"], "study tree", 40)
    file_reference(study["inventory"])
    selected = plan["parent"]
    shape(selected, {"runtime_source", "frontend_source", "hepta_source", "campaign", "outer_sha256",
                     "binding_sha256", "source_selection", "release_archive"}, "current qualified parent selector")
    for name in ("runtime_source", "frontend_source", "hepta_source", "campaign"):
        physical_path(selected[name], "parent " + name)
    file_reference(selected["source_selection"]); file_reference(selected["release_archive"])
    require(selected["source_selection"]["bytes"] <= 65536,
            "bounded complete separate F/D/R source selection")
    file_reference(plan["current_profile"])
    require(plan["current_profile"]["path"] == str(Path(study["root"]) / CURRENT_PROFILE)
            and plan["current_profile"]["mode"] == 0o644,
            "the current profile must be a tracked complete study source")
    digest(selected["outer_sha256"], "outer report"); digest(selected["binding_sha256"], "parent binding")
    validate_provider_selection(plan["provider"])
    file_reference(plan["grammar"]); file_reference(plan["shared_preparation"])
    support = plan["support"]
    shape(support, {"output", "manifest", "binding_sha256"}, "prepared support")
    support_root = physical_path(support["output"], "support root")
    file_reference(support["manifest"]); digest(support["binding_sha256"], "support binding")
    require(support["manifest"]["path"] == str(support_root / "SUPPORT.json")
            and support["manifest"]["mode"] == 0o400
            and support["manifest"]["sha256"] == support["binding_sha256"], "original complete support manifest")
    cells = plan["cells"]
    require(type(cells) is list and len(cells) == 40,
            "the frozen two-calibration/eight-heldout four-arm plan must be complete")
    identifiers, tasks = set(), {}
    for cell in cells:
        shape(cell, {"id", "arm", "phase", "public", "calibration"}, "registered cell")
        require(type(cell["id"]) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", cell["id"])
                and cell["id"] not in identifiers and cell["arm"] in ARMS
                and cell["phase"] in TASK_COUNTS, "unique original cell identity, phase and arm")
        identifiers.add(cell["id"])
        file_reference(cell["public"])
        tasks.setdefault((cell["phase"], cell["public"]["sha256"]), []).append(cell)
        require(type(cell["calibration"]) is list and len(cell["calibration"]) <= 2, "original calibration count")
        require(all(type(identifier) is str for identifier in cell["calibration"]),
                "future calibration must name its frozen cell, never invent a future receipt hash")
        require(len(set(cell["calibration"])) == len(cell["calibration"]),
                "calibration cannot duplicate one original receipt")
    require(all(sum(phase == wanted for phase, _ in tasks) == count for wanted, count in TASK_COUNTS.items())
            and len({digest for _, digest in tasks}) == 10
            and all(len(rows) == 4 and {row["arm"] for row in rows} == set(ARMS)
            and all(row["public"] == rows[0]["public"] for row in rows) for rows in tasks.values()),
            "every separate calibration and held-out task must give all four arms identical complete public bytes")
    for cell in cells:
        wanted = sorted(row["id"] for row in cells
                        if row["phase"] == "calibration" and row["arm"] == cell["arm"])
        require(cell["calibration"] == ([] if cell["phase"] == "calibration" else wanted),
                "heldout cells require both frozen same-arm calibrations; calibration never reads heldout feedback")
    output = Path(plan["output_root"])
    for root in (Path(study["root"]), support_root, *(Path(selected[name]) for name in ("runtime_source", "frontend_source", "hepta_source", "campaign"))):
        require(not output.is_relative_to(root) and not root.is_relative_to(output), "cell outputs must be independent of fixed inputs")
    return plan


def selected_cell(plan, identifier):
    rows = [row for row in plan["cells"] if row["id"] == identifier]
    require(len(rows) == 1, "cell is not the one originally registered")
    return rows[0]


def git(root, *arguments):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *arguments],
        env={**ENVIRONMENT, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1",
             "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}, timeout=20)


def study_manifest(study):
    raw, stamp = read_reference(study["inventory"])
    value = canonical(raw, study["inventory"]["sha256"], "study inventory")
    shape(value, {"schema", "commit", "tree", "files"}, "complete study inventory")
    require(value["schema"] == STUDY_SCHEMA and value["commit"] == study["commit"]
            and value["tree"] == study["tree"] and type(value["files"]) is dict
            and value["files"] and all(name in value["files"] for name in (SELF, OWNER, PROTOCOL, CURRENT_PROFILE)),
            "complete source freeze must include runner, original owner and complete protocol")
    for name, row in value["files"].items():
        require(type(name) is str and not name.startswith("/")
                and all(part not in {"", ".", ".."} for part in name.split("/")), "safe complete study source path")
        shape(row, {"bytes", "sha256", "mode", "git_blob"}, "complete source entry")
        require(type(row["bytes"]) is int and 0 <= row["bytes"] <= 512 << 20
                and type(row["mode"]) is int and row["mode"] in {0o644, 0o755}, "complete source mode and extent")
        digest(row["sha256"], "source SHA256"); digest(row["git_blob"], "source Git blob", 40)
    return value, raw, stamp


def source_bytes(root, name, row):
    raw, stamp = read_regular(root / name, max(1, row["bytes"]), row["mode"])
    require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
            and sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
            "whole study source bytes differ: " + name)
    return raw, stamp


def load_frozen(root, name, row, module_name):
    raw, _ = source_bytes(root, name, row)
    require(module_name not in sys.modules, "foreign study module was already loaded")
    spec = importlib.util.spec_from_file_location(module_name, root / name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        exec(compile(raw, str(root / name), "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(module_name, None)
        raise
    return module


class Study:
    def __init__(self, selected):
        self.selected = deepcopy(selected)
        self.root = Path(selected["root"])
        require(self.root.resolve(strict=True) == self.root, "physical study source root")
        self.document, self.raw, self.manifest_stamp = study_manifest(selected)
        self.files = self.document["files"]
        self.physical = self.check()

    def check(self):
        require(git(self.root, "rev-parse", "HEAD").decode().strip() == self.selected["commit"]
                and git(self.root, "rev-parse", "HEAD^{tree}").decode().strip() == self.selected["tree"], "study HEAD/tree changed")
        expected = {}
        for entry in git(self.root, "ls-tree", "-r", "-z", self.selected["commit"]).split(b"\0"):
            if entry:
                header, name = entry.split(b"\t", 1)
                mode, kind, blob = header.split(b" ")
                require(kind == b"blob" and mode in {b"100644", b"100755"}, "ordinary complete study Git tree")
                expected[name.decode()] = (int(mode, 8) & 0o777, blob.decode())
        require(set(expected) == set(self.files), "source freeze omitted or added a complete Git member")
        physical = {}
        for name, row in self.files.items():
            require(expected[name] == (row["mode"], row["git_blob"]), "source freeze relabelled its Git tree")
            _, physical[name] = source_bytes(self.root, name, row)
        raw, stamp = read_reference(self.selected["inventory"])
        require(raw == self.raw and stamp == self.manifest_stamp, "study inventory was replaced")
        if hasattr(self, "physical"):
            require(physical == self.physical, "study physical custody changed")
        return physical


def validate_owner_request(request, launch, *, now_ns, current_boot, command):
    shape(request, {"schema", "command", "cwd", "env", "stdout_path", "stderr_path", "receipt_path",
                    "parent_pid", "started_ns", "deadline_ns", "qualification_seconds", "cleanup_seconds",
                    "implementation_sha256"}, "original owner request")
    output = Path(launch["output"])
    require(request["schema"] == "hepta.hia.selfhost-process-owner.v1"
            and request["implementation_sha256"] == OWNER_SHA256
            and type(request["qualification_seconds"]) is int and request["qualification_seconds"] == 180
            and type(request["cleanup_seconds"]) is int and request["cleanup_seconds"] == 3,
            "the original complete 180+3 owner must remain unchanged")
    require(type(request["started_ns"]) is type(request["deadline_ns"]) is type(now_ns) is int
            and launch["created_ns"] <= request["started_ns"] <= now_ns < request["deadline_ns"]
            and request["deadline_ns"] - request["started_ns"] == BUDGET["wall_ns"],
            "owned child cannot renew, extend or resume an expired original interval")
    require(current_boot == launch["boot_id"] and request["parent_pid"] == launch["launcher"]["pid"]
            and request["command"] == command and request["cwd"] == launch["study"]["root"]
            and request["env"] == launch["child_environment"]
            and request["stdout_path"] == str(output / "child.stdout")
            and request["stderr_path"] == str(output / "child.stderr")
            and request["receipt_path"] == str(output / "owner.json"),
            "original owner clock, process, command or output namespace differs")
    return {"origin_ns": request["started_ns"], "deadline_ns": request["deadline_ns"],
            "boot_id": current_boot}


def owned_interval(output, launch, launch_sha256):
    launch_raw, _ = read_regular(output / "LAUNCH.json", LIMIT, 0o400)
    require(sha256(launch_raw).hexdigest() == launch_sha256
            and canonical(launch_raw, launch_sha256, "launch") == launch, "original single-use launch intent changed")
    path = output / "owner.json.request.json"
    raw, _ = read_regular(path, 262144, 0o600)
    request = strict_json(raw)
    interval = validate_owner_request(request, launch, now_ns=time.monotonic_ns(), current_boot=boot_id(),
                                      command=list(sys.orig_argv))
    supervisor = process_identity(os.getppid())
    require(supervisor["ppid"] == launch["launcher"]["pid"]
            and process_identity(launch["launcher"]["pid"])["start_ticks"] == launch["launcher"]["start_ticks"],
            "original owner or launcher process identity changed")
    expected = [sys.executable, "-I", "-S", "-B", str(Path(launch["study"]["root"]) / OWNER),
                "--request", str(path), "--request-sha256", sha256(raw).hexdigest()]
    actual = (Path("/proc") / str(supervisor["pid"]) / "cmdline").read_bytes()
    require(actual == b"\0".join(part.encode() for part in expected) + b"\0",
            "owned child was not started by the original bound supervisor")
    return interval, raw, supervisor


def complete_owner(value, request_raw):
    try:
        request = strict_json(request_raw)
    except (TypeError, ValueError, UnicodeError):
        return False
    if type(request) is not dict:
        return False
    cleanup = value.get("cleanup", {}) if type(value) is dict else {}
    return (type(value) is dict and type(cleanup) is dict
        and value.get("schema") == "hepta.hia.selfhost-process-owner.v1"
        and value.get("request_sha256") == sha256(request_raw).hexdigest()
        and value.get("implementation_sha256") == OWNER_SHA256 == request.get("implementation_sha256")
        and type(value.get("qualification_seconds")) is int and value["qualification_seconds"] == 180
        and type(value.get("cleanup_seconds")) is int and value["cleanup_seconds"] == 3
        and request.get("qualification_seconds") == 180 and request.get("cleanup_seconds") == 3
        and type(request.get("started_ns")) is type(request.get("deadline_ns")) is int
        and request["deadline_ns"] - request["started_ns"] == BUDGET["wall_ns"]
        and value.get("subreaper_enabled") is True and value.get("event_overflow") is False
        and cleanup.get("complete") is True and cleanup.get("observed_echild") is True
        and cleanup.get("leader_reaped") is True and cleanup.get("deadline_exceeded") is False
        and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == []
        and type(cleanup.get("elapsed_ns")) is int and 0 <= cleanup["elapsed_ns"] <= BUDGET["cleanup_ns"])


class SourceFinder(importlib.abc.MetaPathFinder):
    def __init__(self, reader, study, audit):
        self.reader, self.study, self.audit = reader, study, audit
        self.support = None

    def find_spec(self, fullname, path=None, target=None):
        prefix = fullname.split(".", 1)[0]
        if prefix == "tools":
            return self.reader.CapturedImports(self.study.root, self.study.files, self.audit).find_spec(fullname, path, target)
        if prefix == "hepta":
            require(self.support is not None, "support must be completely admitted before importing hepta")
            root, files, audit = self.support
            return self.reader.CapturedImports(root, files, audit).find_spec(fullname, path, target)
        return None


class CombinedAdmission:
    def __init__(self, original, support, study):
        self.original, self.support = original, support
        self.command, self.cwd = list(original.command), original.cwd
        self.environment, self.catalog_raw = deepcopy(original.environment), original.catalog_raw
        self._parent, self._support = deepcopy(original.binding), deepcopy(support.binding)
        self.binding = {**deepcopy(self._parent), "study_support": deepcopy(self._support),
            "study_source": {key: deepcopy(study[key]) for key in ("commit", "tree", "inventory")}}
        self._expected = encoded(self.binding)

    def check_parent(self):
        require(encoded(self.original.check_parent()) == encoded(self._parent)
                and encoded(self.support.check_files()) == encoded(self._support),
                "complete parent or prepared support changed")
        require(encoded(self.binding) == self._expected, "combined admission was modified")
        return deepcopy(self.binding)


def observed_reference(path, references, *, mode=0o400):
    raw, physical = read_regular(path, LIMIT, mode)
    reference = {"path": str(path), **pin(raw), "mode": stat.S_IMODE(physical[2])}
    return references.read(reference), reference


def calibration_turn(root, turn, number, public, grammar, plan, provider_module, references, *,
                     study, original_interval, provider_parent_pid, interpreter, read_deadline_ns,
                     settled_failure=False, expected_calibration=()):
    """Use the real new-layout reader; no legacy PROCESS or stream is fabricated."""
    module = importlib.import_module("tools.hia_maintenance_app_server_admission")
    observed = module.read_app_server_turn(cell_root=root, turn=turn, number=number,
        public=public, grammar=grammar, selection=plan["provider"], source_root=study.root,
        source_files=study.files, original_interval=original_interval,
        provider_parent_pid=provider_parent_pid, interpreter=interpreter,
        read_deadline_ns=read_deadline_ns, settled_failure=settled_failure,
        expected_calibration=expected_calibration)
    require(observed.get("model_usage_complete") is True
            and type(observed.get("charged_model_tokens")) is int
            and observed["charged_model_tokens"] >= 0,
            "complete original app-server usage is required")
    references.retain_provider(observed["provider_readback"])
    return observed["charged_model_tokens"]


def calibrations(identifiers, arm, plan, provider_module, references, *, study, read_deadline_ns):
    """Only settled earlier public feedback is disclosed, never an arm/oracle."""
    require(type(identifiers) is list and len(identifiers) <= 2 and arm in ARMS,
            "only the original arm's two calibration receipts")
    heldout = {row["public"]["sha256"] for row in plan["cells"] if row["phase"] == "heldout"}
    result, bindings = [], []
    for identifier in identifiers:
        registered = selected_cell(plan, identifier)
        require(registered["phase"] == "calibration" and registered["arm"] == arm
                and registered["calibration"] == [], "only the original same-arm calibration phase is readable")
        output = Path(plan["output_root"]) / identifier
        raw, reference = observed_reference(output / "RUNNER-RESULT.json", references)
        receipt = canonical(raw, reference["sha256"], "calibration runner receipt")
        require(receipt.get("schema") == SCHEMA and receipt.get("status") in {"completed", "failed"}
                and receipt.get("cell_id") == identifier and receipt.get("phase") == "calibration"
                and receipt.get("arm") == arm and receipt.get("study") == plan["study"]
                and receipt.get("provider") == plan["provider"]
                and receipt.get("plan", {}).get("sha256") == sha256(encoded(plan)).hexdigest()
                and receipt.get("parent_binding_sha256") == plan["parent"]["binding_sha256"]
                and receipt.get("support_binding_sha256") == plan["support"]["binding_sha256"]
                and receipt.get("public_task") == registered["public"]
                and receipt.get("public_task", {}).get("sha256") not in heldout,
                "calibration must be a distinct previously settled same-arm public task")
        for field, name in (("owner_receipt", "owner.json"), ("owner_request", "owner.json.request.json"),
                            ("child_result", "CHILD-RESULT.json"), ("cell_result", "cell/CELL-RESULT.json"),
                            ("cell_origin", "cell/CELL-ORIGIN.json")):
            file_reference(receipt[field])
            require(receipt[field]["path"] == str(output / name), "calibration escaped its original fixed output namespace")
        owner_raw = references.read(receipt["owner_receipt"])
        request_raw = references.read(receipt["owner_request"])
        owner = strict_json(owner_raw)
        require(complete_owner(owner, request_raw) and owner.get("status") in {"OWNED_PROCESS_COMPLETED", "QUALIFICATION_FAILED"}
                and type(owner.get("returncode")) is int and owner.get("exit_observed_before_deadline") is True
                and owner.get("timed_out") is False, "calibration original owner is not complete")
        child_raw = references.read(receipt["child_result"])
        cell_raw = references.read(receipt["cell_result"])
        origin_raw = references.read(receipt["cell_origin"])
        cell = strict_json(cell_raw)
        require(cell.get("schema") == "hepta.hia.maintenance-cell.v3" and cell.get("status") == receipt["status"]
                and cell.get("cell_id") == identifier and cell.get("phase") == "calibration"
                and cell.get("arm") == arm and cell.get("public_task_sha256") == receipt["public_task"]["sha256"]
                and cell.get("costs", {}).get("cohort") == "calibration"
                and cell.get("costs", {}).get("model_usage_complete") is True
                and cell["costs"].get("pending_phase") is None
                and cell.get("original_pending_mcp_request") is None and cell.get("native_outcomes_complete") is True
                and (receipt["status"] == "failed" or cell["costs"].get("child_measurement_within_original_budget") is True),
                "calibration child or complete original usage is unsettled")
        launch_raw, launch_reference = observed_reference(output / "LAUNCH.json", references)
        launch = canonical(launch_raw, launch_reference["sha256"], "calibration original launch")
        require(launch.get("cell_id") == identifier and launch.get("phase") == "calibration"
                and launch.get("arm") == arm and launch.get("study") == plan["study"]
                and launch.get("provider") == plan["provider"] and launch.get("public_task") == registered["public"]
                and launch.get("output") == str(output) and launch.get("boot_id") == boot_id()
                and launch.get("plan") == receipt["plan"]
                and launch_reference["sha256"] == receipt.get("launch_sha256"),
                "calibration original permanent intent differs from this frozen same-host study")
        packet = {"plan": receipt["plan"]["path"], "plan_sha256": receipt["plan"]["sha256"],
                  "cell_id": identifier, "output": str(output), "launch_sha256": launch_reference["sha256"]}
        study_document, _, _ = study_manifest(plan["study"])
        runner_raw, _ = source_bytes(Path(plan["study"]["root"]), SELF, study_document["files"][SELF])
        command = [sys.executable, "-I", "-B", "-c",
                   bootstrap(runner_raw, packet, Path(plan["study"]["root"]) / SELF)]
        actual_cell_row, actual_cell_raw = raw_evidence(Path(receipt["cell_result"]["path"]))
        actual_origin_row, actual_origin_raw = raw_evidence(Path(receipt["cell_origin"]["path"]))
        require(actual_cell_raw == cell_raw, "calibration complete cell bytes changed")
        require(actual_origin_raw == origin_raw, "calibration complete origin bytes changed")
        original_links(launch, command, {"cell/CELL-RESULT.json": actual_cell_row, "cell/CELL-ORIGIN.json": actual_origin_row},
                       {"owner.json.request.json": request_raw, "cell/CELL-ORIGIN.json": origin_raw},
                       {"owner.json": owner, "CHILD-RESULT.json": strict_json(child_raw), "cell/CELL-RESULT.json": cell})
        require(classify(owner, request_raw, strict_json(child_raw), cell) == receipt["status"],
                "calibration original child terminal readback is incomplete")
        root = Path(receipt["cell_result"]["path"]).parent
        turns = cell.get("provider_turns")
        require(type(turns) is list and 0 <= len(turns) <= 3,
                "settled calibration requires its original complete provider turns")
        model_rows = [entry for entry in cell["costs"]["entries"] if entry["phase"] == "model"]
        require(len(model_rows) == len(turns), "a calibration model intent cannot lose its original provider outcome")
        public_raw = references.read(registered["public"])
        public = canonical(public_raw, registered["public"]["sha256"], "calibration public task")
        grammar = references.read(plan["grammar"]).decode("utf-8", "strict")
        charged = 0
        for number, turn in enumerate(turns, 1):
            original_request = strict_json(request_raw)
            tokens = calibration_turn(root, turn, number, public, grammar, plan, provider_module, references,
                study=study, original_interval={"origin_ns": original_request["started_ns"],
                    "deadline_ns": original_request["deadline_ns"], "boot_id": launch["boot_id"]},
                provider_parent_pid=owner["qualification_pid"], interpreter=command[0],
                read_deadline_ns=read_deadline_ns,
                settled_failure=receipt["status"] == "failed" and number == len(turns))
            event_key = digest(model_rows[number - 1]["receipt_sha256"], "original model phase receipt")
            event_raw, _ = observed_reference(root / "objects" / event_key, references)
            event = canonical(event_raw, event_key, "original model phase")
            require(event.get("schema") == "hepta.hia.maintenance-phase-result.v3"
                    and event.get("cell_id") == identifier and event.get("phase") == "model"
                    and event.get("output") == turn["receipt"] and event.get("model_tokens") == tokens
                    and event.get("status") in {"completed", "rejected", "failed"}
                    and event.get("original_deadline_ns") == strict_json(request_raw)["deadline_ns"],
                    "actual calibration provider does not match the original cell cost event")
            charged += tokens
        require(type(cell["costs"].get("known_model_tokens")) is int
                and charged == cell["costs"]["known_model_tokens"]
                and (receipt["status"] == "failed" or charged <= BUDGET["model_tokens"]),
                "calibration complete raw usage differs from the original ledger")
        result.append(calibration_feedback(receipt["public_task"]["sha256"], cell))
        bindings.append({"cell_id": identifier, "phase": "calibration", "original_runner_receipt": reference,
                         "owner_receipt": receipt["owner_receipt"], "owner_request": receipt["owner_request"],
                         "status": receipt["status"], "child_result": receipt["child_result"],
                         "cell_result": receipt["cell_result"], "cell_origin": receipt["cell_origin"],
                         "launch": launch_reference, "complete_raw_provider_tokens": charged})
    return result, bindings


def calibration_feedback(public_sha256, cell):
    """Expose settled public failures as well as successful public measurements."""
    require(cell.get("status") in {"completed", "failed"}
            and cell.get("costs", {}).get("model_usage_complete") is True
            and cell["costs"].get("pending_phase") is None
            and cell.get("native_outcomes_complete") is True
            and cell.get("original_pending_mcp_request") is None,
            "unknown or partial calibration effects cannot be public settled feedback")
    feedback = []
    for row in cell.get("proposals", []):
        if row.get("status") == "rejected":
            feedback.append({key: deepcopy(row[key]) for key in ("attempt", "status", "tool", "response")})
        elif row.get("feedback", {}).get("status") == "completed":
            feedback.append(deepcopy(row["feedback"]))
        else:
            raise ValueError("E_HIA_MAINTENANCE_RUNNER: unsettled calibration proposal feedback")
    refusals = [{"attempt": row["index"], "status": "rejected", "reason": row["receipt"]["content_error"]}
                for row in cell.get("provider_turns", [])
                if row["receipt"].get("recoverable_content_rejection") is True]
    return {"public_task_sha256": public_sha256, "calibration_status": cell["status"],
            "settled_feedback": feedback, "public_model_refusals": refusals,
            "public_cell_error": deepcopy(cell.get("error")), "observed_costs": deepcopy(cell["costs"])}


def protocol_admission(study, plan, reader):
    raw, _ = source_bytes(study.root, PROTOCOL, study.files[PROTOCOL])
    value = strict_json(raw)
    require(value.get("schema") == "hepta.hia.prospective-maintenance-protocol.v3"
            and value.get("arms") == list(ARMS)
            and value.get("calibration_tasks") == TASK_COUNTS["calibration"]
            and value.get("heldout_tasks") == TASK_COUNTS["heldout"], "complete original protocol cohort differs")
    per_cell = {"wall_ns": BUDGET["wall_ns"], "model_tokens": BUDGET["model_tokens"],
        "max_provider_turns": BUDGET["max_provider_turns"], "max_candidates": BUDGET["max_candidates"],
        "native_wall_ms": BUDGET["native_ns"] // 1_000_000, "memory_bytes": BUDGET["native_memory_bytes"],
        "max_mcp_wire_calls": BUDGET["mcp_wire_calls"], "owner_cleanup_seconds": BUDGET["cleanup_ns"] // 1_000_000_000}
    require(value.get("per_cell") == per_cell and all(type(v) is int for v in value["per_cell"].values())
            and value.get("finite_domain", {}).get("variants_including_original") == 4,
            "complete original protocol budgets and finite domain differ")
    provider = value.get("provider", {})
    require(provider.get("profile") == "codex-0.159.2" and provider.get("reasoning_effort") == "low"
            and provider.get("requested_model") == plan["provider"]["model"]
            and provider.get("same_profile_for_every_arm") is True
            and provider.get("zero_counter_usage_is_unknown") is True
            and provider.get("charged_fields") == ["input_tokens", "output_tokens"]
            and provider.get("detail_fields_included_in_totals") == {
                "cached_input_tokens": "input_tokens", "cache_write_input_tokens": "input_tokens",
                "reasoning_output_tokens": "output_tokens"},
            "actual provider selector differs from the frozen complete protocol")
    profile_raw, _ = source_bytes(study.root, CURRENT_PROFILE, study.files[CURRENT_PROFILE])
    require({"path": str(study.root / CURRENT_PROFILE), **pin(profile_raw),
            "mode": study.files[CURRENT_PROFILE]["mode"]} == plan["current_profile"],
            "actual current profile differs from the frozen plan")
    validate_current_profile(profile_raw, plan, raw)
    return {"historical_protocol": {"path": str(study.root / PROTOCOL), **pin(raw),
                "git_blob": study.files[PROTOCOL]["git_blob"], "mode": study.files[PROTOCOL]["mode"]},
            "current_profile": {**deepcopy(plan["current_profile"]),
                "git_blob": study.files[CURRENT_PROFILE]["git_blob"]},
            "original_budgets_and_cohorts_retained": True,
            "historical_parent_and_exec_profile_not_relabelled": True}


def before_deadline(interval):
    now = time.monotonic_ns()
    require(interval["origin_ns"] <= now < interval["deadline_ns"],
            "the original owner interval expired during admission or terminal readback")
    return now


class References:
    """Capture full files and repeat their bytes and physical identity at exit."""
    def __init__(self):
        self.rows = {}
        self.empty_rows = {}
        self.provider_capabilities = []

    def read(self, reference):
        raw, physical = read_reference(reference)
        row = (deepcopy(reference), raw, physical)
        name = reference["path"]
        require(name not in self.rows or self.rows[name] == row,
                "one fixed input path was rebound")
        self.rows[name] = row
        return raw

    def empty(self, path, physical):
        name = str(path)
        require(name not in self.rows and (name not in self.empty_rows or self.empty_rows[name] == physical),
                "empty original output identity changed")
        self.empty_rows[name] = physical

    def retain_provider(self, capability):
        admission = importlib.import_module("tools.hia_maintenance_app_server_admission")
        require(type(capability) in (admission.ProviderAdmission, admission.readback.AppServerReadback),
                "only actual new-profile provider admissions or original turn readbacks")
        binding = capability.binding
        require(encoded(capability.check_files()) == encoded(binding), "provider capability changed at capture")
        self.provider_capabilities.append((capability, deepcopy(binding)))

    def terminal(self):
        for reference, raw, physical in self.rows.values():
            current, identity_now = read_reference(reference)
            require(current == raw and identity_now == physical,
                    "fixed input changed between admission and terminal readback")
        for name, physical in self.empty_rows.items():
            raw, current = read_regular(Path(name), 0, stat.S_IMODE(physical[2]))
            require(raw == b"" and current == physical, "original empty output changed")

        for capability, binding in self.provider_capabilities:
            require(encoded(capability.check_files()) == encoded(binding),
                    "actual provider source, native bytes, seed or original turn changed")

    def binding(self):
        return {"files": {name: {"reference": row[0], "physical": row[2]}
                          for name, row in sorted(self.rows.items())},
                "observed_empty_outputs": deepcopy(self.empty_rows),
                "app_server_capabilities": [deepcopy(binding) for _, binding in self.provider_capabilities]}


class AdmissionLog:
    """Append and fsync each original admission endpoint, even on later failure."""
    def __init__(self, output, interval, phase):
        self.path = Path(output) / "CHILD-ADMISSION.jsonl"
        self.interval, self.sequence = deepcopy(interval), 0
        require(phase in TASK_COUNTS, "explicit original admission phase")
        self.phase = phase
        self.fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                          | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        os.fchmod(self.fd, 0o600)

    def write(self, stage, **values):
        self.sequence += 1
        raw = encoded({"schema": SCHEMA, "sequence": self.sequence, "stage": stage,
                       "observed_ns": time.monotonic_ns(), "owner_interval": self.interval, "phase": self.phase,
                       **values}) + b"\n"
        offset = 0
        while offset < len(raw):
            written = os.write(self.fd, raw[offset:]); require(written > 0, "short original admission log")
            offset += written
        os.fsync(self.fd)

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def provider_admission(plan, references, module, study, interval):
    selected_raw = encoded(plan["provider"])
    cap = module.admit_app_server_provider(selection_raw=selected_raw,
        selection_sha256=sha256(selected_raw).hexdigest(), source_root=study.root,
        source_files=study.files, original_interval=interval)
    references.retain_provider(cap)
    return cap


def preparation(plan, references):
    raw = references.read(plan["shared_preparation"])
    value = canonical(raw, plan["shared_preparation"]["sha256"], "shared preparation ledger")
    shape(value, {"schema", "receipts", "costs", "scope"}, "shared preparation ledger")
    require(value["schema"] == "hepta.hia.maintenance-shared-preparation.v3"
            and value["scope"] == "outside-each-cell-separately-charged"
            and type(value["receipts"]) is list and 1 <= len(value["receipts"]) <= 128,
            "actual shared preparation receipts required")
    shape(value["costs"], {"measured_wall_ns", "known_model_tokens", "model_usage_complete", "billed_cost"},
          "separately reported preparation costs")
    costs = value["costs"]
    require(type(costs["measured_wall_ns"]) is int and costs["measured_wall_ns"] >= 0
            and (costs["known_model_tokens"] is None or type(costs["known_model_tokens"]) is int
                 and costs["known_model_tokens"] >= 0)
            and type(costs["model_usage_complete"]) is bool
            and (not costs["model_usage_complete"] or costs["known_model_tokens"] is not None)
            and costs["billed_cost"] is None,
            "unknown preparation usage or billing cannot become zero")
    require(len({row["path"] for row in value["receipts"]}) == len(value["receipts"]),
            "each complete preparation receipt is retained once")
    for row in value["receipts"]:
        references.read(row)
    return {"document": value, "independent_cost_reconciliation_required": True,
            "grants_extra_cell_time_or_tokens": False}


def support_sources(support, reader):
    """Admit source imports from the already reconstructed private package."""
    root = Path(support.package_root)
    audit = reader.PhysicalInputs((root,))
    inventory = {}
    for name, row in support.binding["package_inventory"].items():
        if name.endswith(".py"):
            raw = audit.expected(root / name, row, mode=row["mode"])
            inventory[name] = {**pin(raw), "mode": row["mode"],
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
    require("hepta/__init__.py" in inventory, "complete prepared Python package source required")
    # The prepared package legitimately contains qualified native ELF resources;
    # only Python caches/extensions are forbidden by this import-domain reader.
    reader.import_source_inventory(root, inventory, audit)
    return root, inventory, audit


def child_main(packet):
    """Owned child only; no admission clock or output identity can be renewed."""
    shape(packet, {"plan", "plan_sha256", "cell_id", "output", "launch_sha256"}, "owned child bootstrap")
    output = physical_path(packet["output"], "original child output")
    launch_raw, _ = read_regular(output / "LAUNCH.json", LIMIT, 0o400)
    launch = canonical(launch_raw, packet["launch_sha256"], "launch")
    interval, request_raw, supervisor = owned_interval(output, launch, packet["launch_sha256"])
    log = AdmissionLog(output, interval, launch["phase"])
    result = {"schema": SCHEMA, "status": "unsettled", "cell_id": packet["cell_id"],
              "phase": launch["phase"], "launch_sha256": packet["launch_sha256"], "owner_request": pin(request_raw),
              "owner_interval": interval, "supervisor": supervisor,
              "run_cell_entered": False, "cell_result": None,
              "cell_origin": None,
              "actual_model_usage": None, "model_usage_complete": False,
              "native_or_model_qualification_granted": False}
    try:
        before_deadline(interval)
        references = References()
        plan_raw = references.read(launch["plan"])
        require(launch["plan"]["path"] == packet["plan"]
                and launch["plan"]["sha256"] == packet["plan_sha256"], "original canonical plan selector differs")
        plan = validate_plan(plan_raw, packet["plan_sha256"])
        row = selected_cell(plan, packet["cell_id"])
        require(str(Path(plan["output_root"]) / row["id"]) == str(output)
                and launch["output"] == str(output) and launch["study"] == plan["study"]
                and launch["provider"] == plan["provider"] and launch["public_task"] == row["public"]
                and launch["arm"] == row["arm"] and launch["phase"] == row["phase"], "original launch and frozen cell differ")
        log.write("original-plan", plan=pin(plan_raw), arm=row["arm"], public_task=row["public"])
        study = Study(plan["study"])
        require(not any(name == "tools" or name.startswith("tools.") or name == "hepta"
                        or name.startswith("hepta.") for name in sys.modules), "foreign project modules preceded admission")
        parent_name = "tools/hia_maintenance_parent.py"
        reader = load_frozen(study.root, parent_name, study.files[parent_name],
                             "_hia_maintenance_runner_parent_bootstrap")
        result["protocol"] = protocol_admission(study, plan, reader)
        audit = reader.PhysicalInputs((study.root,))
        source_imports = reader.import_source_inventory(study.root, study.files, audit)
        finder = SourceFinder(reader, study, audit)
        sys.meta_path.insert(0, finder)
        try:
            with ExitStack() as guards:
                guards.enter_context(reader.CapturedSourceLoaders(((study.root, study.files),), audit))
                # The exact same class object is needed by read_support's strict
                # ParentAdmission type check. It is captured before publication
                # into the admitted tools namespace; no foreign module is reused.
                importlib.import_module("tools")
                require("tools.hia_maintenance_parent" not in sys.modules,
                        "foreign parent admission module preceded capture")
                sys.modules["tools.hia_maintenance_parent"] = reader
                before_deadline(interval)
                parent_module = importlib.import_module("tools.hia_maintenance_current_parent")
                selection_raw = references.read(plan["parent"]["source_selection"])
                parent = parent_module.admit_current_parent(**{key: plan["parent"][key] for key in
                    ("runtime_source", "frontend_source", "hepta_source", "campaign", "outer_sha256")},
                    source_selection_raw=selection_raw,
                    source_selection_sha256=plan["parent"]["source_selection"]["sha256"],
                    release_archive_reference=plan["parent"]["release_archive"], owner_interval=interval)
                require(sha256(encoded(parent.binding)).hexdigest() == plan["parent"]["binding_sha256"],
                        "actual complete parent differs from the frozen admission")
                log.write("original-parent", binding_sha256=plan["parent"]["binding_sha256"],
                          measurements=parent.measurements)
                before_deadline(interval)
                support_module = importlib.import_module("tools.hia_maintenance_current_support")
                support = support_module.read_support(parent, plan["parent"]["hepta_source"],
                                                      plan["support"]["output"])
                support_raw = references.read(plan["support"]["manifest"])
                require(encoded(support.binding) == support_raw
                        and sha256(support_raw).hexdigest() == plan["support"]["binding_sha256"],
                        "actual complete support differs from its frozen manifest")
                package_root, package_files, package_audit = support_sources(support, reader)
                finder.support = (package_root, package_files, package_audit)
                guards.enter_context(reader.CapturedSourceLoaders(((package_root, package_files),), package_audit))
                sys.path.insert(0, str(package_root))
                combined = CombinedAdmission(parent, support, plan["study"])
                require(combined.binding["auxiliary_inventory"] == parent.binding["auxiliary_inventory"],
                        "all original auxiliary tools must remain frozen unchanged")
                log.write("original-support", binding_sha256=plan["support"]["binding_sha256"],
                          package_sources=len(package_files), original_auxiliary_tools=len(parent.binding["auxiliary_inventory"]))
                before_deadline(interval)
                provider_module = importlib.import_module("tools.hia_maintenance_app_server_admission")
                provider_capability = provider_admission(plan, references, provider_module, study, interval)
                provider = provider_capability.provider
                result["provider_admission"] = provider_capability.binding
                public_raw = references.read(row["public"])
                public = canonical(public_raw, row["public"]["sha256"], "public task")
                grammar_raw = references.read(plan["grammar"])
                grammar = grammar_raw.decode("utf-8", "strict")
                require(0 < len(grammar_raw) <= 128 * 1024 and "\0" not in grammar,
                        "complete bounded normative grammar")
                shared = preparation(plan, references)
                calibration, calibration_binding = calibrations(row["calibration"], row["arm"], plan,
                    provider_module, references, study=study, read_deadline_ns=interval["deadline_ns"])
                result["calibration_binding"] = calibration_binding
                cell_module = importlib.import_module("tools.hia_maintenance_cell")
                public = cell_module.public_task(public)
                require(encoded(public) == public_raw, "public task admission changed its original bytes")
                audit.terminal(); package_audit.terminal(); study.check(); references.terminal()
                combined.check_parent()
                before_deadline(interval)
                log.write("before-original-cell", source_imports=source_imports,
                          provider=provider.description(), calibration_count=len(calibration),
                          original_parent_binding_sha256=plan["parent"]["binding_sha256"],
                          support_binding_sha256=plan["support"]["binding_sha256"],
                          complete_combined_binding_sha256=sha256(encoded(combined.binding)).hexdigest())
                result.update(run_cell_entered=True, arm=row["arm"], public_task=row["public"],
                              shared_preparation=shared)
                cell = cell_module.run_cell(public=public, cell_id=row["id"], arm=row["arm"], phase=row["phase"],
                    owner_interval=interval, admission=combined, provider=provider, output=output / "cell",
                    grammar=grammar, calibration=calibration, ndu_bridge=support.ndu_bridge)
                cell_raw, cell_physical = read_regular(output / "cell/CELL-RESULT.json", LIMIT, 0o400)
                require(strict_json(cell_raw) == cell and cell.get("phase") == row["phase"]
                        and cell.get("costs", {}).get("cohort") == row["phase"],
                        "original cell return or phase differs from its complete receipt")
                result["cell_result"] = {"path": str(output / "cell/CELL-RESULT.json"), **pin(cell_raw),
                                         "mode": 0o400, "physical": cell_physical}
                origin_raw, origin_physical = read_regular(output / "cell/CELL-ORIGIN.json", LIMIT, 0o400)
                result["cell_origin"] = {"path": str(output / "cell/CELL-ORIGIN.json"), **pin(origin_raw),
                                         "mode": 0o400, "physical": origin_physical}
                result["actual_model_usage"] = cell.get("costs", {}).get("known_model_tokens")
                result["model_usage_complete"] = cell.get("costs", {}).get("model_usage_complete") is True
                log.write("original-cell-returned", status=cell.get("status"), cell_result=pin(cell_raw),
                          model_usage_complete=result["model_usage_complete"])
                # All terminal admissions remain inside the original owner's
                # 180 seconds. Its receipt also covers their cost and JSON I/O.
                before_deadline(interval)
                combined.check_parent()
                audit.terminal(); package_audit.terminal(); study.check(); references.terminal()
                before_deadline(interval)
                result["fixed_inputs"] = references.binding()
                result["parent_measurements"] = parent.measurements
                result["source_imports"] = source_imports
                result["complete_terminal_readback"] = True
                result["status"] = cell.get("status") if cell.get("status") in {"completed", "failed", "unknown"} else "unknown"
                if not result["model_usage_complete"] or cell.get("original_pending_mcp_request") is not None:
                    result["status"] = "unknown"
        finally:
            sys.meta_path.remove(finder)
    except BaseException as error:
        result["status"] = "unknown" if result["run_cell_entered"] else "refused"
        result["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
        # Missing provider completion is not a zero-token model attempt.
        result["provider_invocation_prevented_by_admission"] = not result["run_cell_entered"]
        log.write("admission-or-cell-unsettled", error=result["error"], run_cell_entered=result["run_cell_entered"])
    finally:
        result["endpoint_ns"] = time.monotonic_ns()
        log.write("child-endpoint", status=result["status"], endpoint_ns=result["endpoint_ns"])
        log.close()
        create(output / "CHILD-RESULT.json", encoded(result))
    return 0 if result["status"] == "completed" else 2


def raw_evidence(path, maximum=LIMIT):
    """Retain absent/empty original outputs without inventing terminal meaning."""
    path = Path(path)
    try:
        raw, physical = read_regular(path, maximum)
    except FileNotFoundError:
        return {"path": str(path), "present": False}, None
    return {"path": str(path), "present": True, **pin(raw),
            "mode": stat.S_IMODE(physical[2]), "physical": physical}, raw


def classify(owner, request_raw, child, cell):
    """Only a fully settled original owner and full child can finish a cell."""
    if request_raw is None or not complete_owner(owner, request_raw):
        return "unknown"
    if owner.get("status") == "QUALIFICATION_TIMEOUT":
        return "unknown" if child is None or child.get("run_cell_entered") is not False else "timed_out"
    if type(child) is not dict:
        return "unknown"
    if child.get("run_cell_entered") is False and child.get("status") == "refused":
        return "refused" if owner.get("status") == "QUALIFICATION_FAILED" else "unknown"
    if type(cell) is not dict or child.get("complete_terminal_readback") is not True:
        return "unknown"
    costs = cell.get("costs", {})
    if (type(costs) is not dict or costs.get("model_usage_complete") is not True or costs.get("pending_phase") is not None
            or cell.get("original_pending_mcp_request") is not None):
        return "unknown"
    if (owner.get("status") == "OWNED_PROCESS_COMPLETED" and type(owner.get("returncode")) is int
            and owner["returncode"] == 0 and owner.get("exit_observed_before_deadline") is True
            and owner.get("timed_out") is False and child.get("status") == "completed"
            and cell.get("status") == "completed" and costs.get("child_measurement_within_original_budget") is True):
        return "completed"
    if owner.get("status") == "QUALIFICATION_FAILED" and child.get("status") == cell.get("status") == "failed":
        return "failed"
    return "unknown"


def original_links(launch, command, originals, raw, documents):
    """Join actual request/owner/child/cell bytes before classifying anything."""
    request_raw = raw["owner.json.request.json"]
    require(type(request_raw) is bytes and bool(request_raw), "original owner request is absent")
    request = strict_json(request_raw)
    output = Path(launch["output"])
    require(request.get("command") == command and request.get("cwd") == launch["study"]["root"]
            and request.get("env") == launch["child_environment"]
            and request.get("parent_pid") == launch["launcher"]["pid"]
            and request.get("stdout_path") == str(output / "child.stdout")
            and request.get("stderr_path") == str(output / "child.stderr")
            and request.get("receipt_path") == str(output / "owner.json")
            and type(request.get("started_ns")) is int and request["started_ns"] >= launch["created_ns"]
            and request.get("implementation_sha256") == OWNER_SHA256
            and type(request.get("qualification_seconds")) is int and request["qualification_seconds"] == 180
            and type(request.get("cleanup_seconds")) is int and request["cleanup_seconds"] == 3,
            "actual original owner request does not match its permanent intent")
    owner = documents["owner.json"]
    require(type(owner) is dict and owner.get("parent_pid") == launch["launcher"]["pid"]
            and owner.get("request_sha256") == sha256(request_raw).hexdigest(),
            "actual original owner receipt does not bind its request")
    child = documents["CHILD-RESULT.json"]
    if child is None:
        return
    require(type(child) is dict and child.get("schema") == SCHEMA
            and child.get("cell_id") == launch["cell_id"]
            and child.get("phase") == launch["phase"]
            and child.get("launch_sha256") == sha256(encoded(launch)).hexdigest()
            and child.get("owner_request") == pin(request_raw)
            and type(child.get("owner_interval", {}).get("origin_ns")) is int
            and type(child.get("owner_interval", {}).get("deadline_ns")) is int
            and child.get("owner_interval") == {"origin_ns": request["started_ns"],
                "deadline_ns": request["deadline_ns"], "boot_id": launch["boot_id"]}
            and child.get("supervisor", {}).get("pid") == owner.get("supervisor_pid"),
            "original child did not use the original owner clock and launch")
    if child.get("cell_result") is None:
        require(documents["cell/CELL-RESULT.json"] is None, "original cell receipt is unlinked")
        return
    expected = {key: originals["cell/CELL-RESULT.json"].get(key)
                for key in ("path", "bytes", "sha256", "mode", "physical")}
    require(child.get("cell_result") == expected, "child and actual complete cell receipt differ")
    origin_expected = {key: originals["cell/CELL-ORIGIN.json"].get(key)
                       for key in ("path", "bytes", "sha256", "mode", "physical")}
    require(child.get("cell_origin") == origin_expected, "child and actual immutable cell origin differ")
    cell = documents["cell/CELL-RESULT.json"]
    require(type(cell) is dict and cell.get("schema") == "hepta.hia.maintenance-cell.v3"
            and cell.get("cell_id") == launch["cell_id"] and cell.get("arm") == launch["arm"]
            and cell.get("phase") == launch["phase"] and cell.get("costs", {}).get("cohort") == launch["phase"]
            and cell.get("public_task_sha256") == launch["public_task"]["sha256"]
            and cell.get("costs", {}).get("scope") == "learner"
            and cell.get("costs", {}).get("original_deadline_ns") == request["deadline_ns"],
            "original cell source, task, scope or original deadline differs")
    origin = strict_json(raw["cell/CELL-ORIGIN.json"])
    public_raw, _ = read_reference(launch["public_task"])
    public = canonical(public_raw, launch["public_task"]["sha256"], "original cell public task")
    require(type(origin.get("origin_ns")) is int and type(origin.get("deadline_ns")) is int
            and type(origin.get("budget")) is dict and all(type(value) is int for value in origin["budget"].values())
            and origin == {"schema": "hepta.hia.maintenance-cell-origin.v3", "cell_id": launch["cell_id"],
                       "arm": launch["arm"], "scope": "learner", "cohort": launch["phase"],
                       "task_id": public["id"], "origin_ns": request["started_ns"],
                       "deadline_ns": request["deadline_ns"], "boot_id": launch["boot_id"],
                       "budget": {"wall_ns": BUDGET["wall_ns"], "model_tokens": BUDGET["model_tokens"]}}
            and cell.get("task_id") == public["id"],
            "immutable cell origin is not the original owner's task, phase, clock and budget")


def evidence_reference(row):
    if row.get("present") is not True or not row.get("bytes"):
        return None
    return {key: row[key] for key in ("path", "bytes", "sha256", "mode")}


def bootstrap(raw, packet, source_path):
    """Compile exactly captured runner bytes; the child never loads a .pyc."""
    return ("import base64,sys,types\n"
            "m=types.ModuleType('_hia_original_owned_maintenance_runner')\n"
            "m.__file__=" + repr(str(source_path)) + "\n"
            "sys.modules[m.__name__]=m\n"
            "exec(compile(base64.b64decode(" + repr(base64.b64encode(raw).decode())
            + "),m.__file__,'exec'),m.__dict__)\n"
            "raise SystemExit(m.child_main(" + repr(packet) + "))\n")


def launch_cell(plan_path, plan_sha256, cell_id):
    outer_started = time.monotonic_ns()
    plan_path = physical_path(str(plan_path), "canonical plan path")
    plan_raw, plan_physical = read_regular(plan_path, LIMIT)
    plan = validate_plan(plan_raw, plan_sha256)
    row = selected_cell(plan, cell_id)
    manifest, _, _ = study_manifest(plan["study"])
    study_root = Path(plan["study"]["root"])
    self_raw, self_physical = source_bytes(study_root, SELF, manifest["files"][SELF])
    require(Path(__file__).resolve(strict=True) == study_root / SELF
            and read_regular(Path(__file__).absolute(), LIMIT)[0] == self_raw,
            "launcher must execute the externally frozen runner source")
    owner_raw, owner_physical = source_bytes(study_root, OWNER, manifest["files"][OWNER])
    require(sha256(owner_raw).hexdigest() == OWNER_SHA256, "original complete process owner changed")
    child_environment, normal_environment = inherited_normal_environment(plan["provider"])
    output_root = Path(plan["output_root"])
    require(output_root.resolve(strict=True) == output_root, "existing physical cell output root required")
    output = output_root / row["id"]
    os.mkdir(output, 0o700)  # Permanent namespace, even if publication or launch fails.
    launch = {"schema": SCHEMA, "plan": {"path": str(plan_path), **pin(plan_raw),
               "mode": stat.S_IMODE(plan_physical[2])},
              "cell_id": row["id"], "arm": row["arm"], "phase": row["phase"], "public_task": row["public"],
              "study": plan["study"], "provider": plan["provider"], "output": str(output),
              "boot_id": boot_id(), "launcher": process_identity(os.getpid()),
              "created_ns": time.monotonic_ns(), "child_environment": child_environment,
              "normal_environment_observation": normal_environment,
              "bootstrap_reads": {"plan": plan_physical, "runner": self_physical, "owner": owner_physical},
              "pre_owner_admission_wall_ns": time.monotonic_ns() - outer_started,
              "pre_owner_cost_is_separately_recorded": True, "grants_extra_cell_budget": False}
    launch_raw = encoded(launch)
    create(output / "LAUNCH.json", launch_raw)
    packet = {"plan": str(plan_path), "plan_sha256": plan_sha256, "cell_id": row["id"],
              "output": str(output), "launch_sha256": sha256(launch_raw).hexdigest()}
    command = [sys.executable, "-I", "-B", "-c", bootstrap(self_raw, packet, study_root / SELF)]
    owner = load_frozen(study_root, OWNER, manifest["files"][OWNER], "_hia_maintenance_original_owner")
    response, launch_error = None, None
    try:
        response = owner.run_owned(command, cwd=study_root, env=launch["child_environment"],
            stdout_path=output / "child.stdout", stderr_path=output / "child.stderr",
            receipt_path=output / "owner.json", qualification_seconds=180, cleanup_seconds=3)
    except BaseException as error:
        launch_error = {"type": type(error).__name__, "message": str(error)[:2048]}
    originals, raw = {}, {}
    for name in ("owner.json", "owner.json.request.json", "owner.json.stdout.log", "owner.json.stderr.log",
                 "child.stdout", "child.stderr", "CHILD-ADMISSION.jsonl", "CHILD-RESULT.json",
                 "cell/CELL-RESULT.json", "cell/CELL-ORIGIN.json"):
        try:
            originals[name], raw[name] = raw_evidence(output / name)
        except BaseException as error:
            originals[name] = {"path": str(output / name), "read_error": {"type": type(error).__name__, "message": str(error)[:2048]}}
            raw[name] = None
    documents = {}
    for name in ("owner.json", "CHILD-RESULT.json", "cell/CELL-RESULT.json"):
        try:
            documents[name] = None if raw[name] is None else strict_json(raw[name])
        except (ValueError, TypeError, UnicodeError):
            documents[name] = None
    status = "unknown"
    try:
        original_links(launch, command, originals, raw, documents)
        status = classify(documents["owner.json"], raw["owner.json.request.json"],
                          documents["CHILD-RESULT.json"], documents["cell/CELL-RESULT.json"])
        require(read_regular(plan_path, LIMIT)[0:2] == (plan_raw, plan_physical)
                and source_bytes(study_root, SELF, manifest["files"][SELF]) == (self_raw, self_physical)
                and source_bytes(study_root, OWNER, manifest["files"][OWNER]) == (owner_raw, owner_physical)
                and read_regular(output / "LAUNCH.json", LIMIT, 0o400)[0] == launch_raw,
                "bootstrap input custody changed")
        terminal_environment, terminal_observation = inherited_normal_environment(plan["provider"])
        require(terminal_environment == child_environment and terminal_observation == normal_environment,
                "normal-client environment custody changed")
    except BaseException as error:
        status = "unknown"
        launch_error = launch_error or {"type": type(error).__name__, "message": str(error)[:2048]}
    if (response is None or type(response.get("supervisor_returncode")) is not int
            or response["supervisor_returncode"] not in (0, 1) or launch_error):
        status = "unknown"
    child = documents["CHILD-RESULT.json"]
    cell = documents["cell/CELL-RESULT.json"]
    result = {"schema": SCHEMA, "status": status, "cell_id": row["id"], "arm": row["arm"], "phase": row["phase"],
        "study": plan["study"], "provider": plan["provider"], "public_task": row["public"],
        "plan": launch["plan"], "launch_sha256": sha256(launch_raw).hexdigest(),
        "owner_receipt": evidence_reference(originals["owner.json"]),
        "owner_request": evidence_reference(originals["owner.json.request.json"]),
        "cell_result": evidence_reference(originals["cell/CELL-RESULT.json"]),
        "cell_origin": evidence_reference(originals["cell/CELL-ORIGIN.json"]),
        "child_result": evidence_reference(originals["CHILD-RESULT.json"]),
        "originals": originals, "original_owner_return": response, "launch_error": launch_error,
        "parent_binding_sha256": plan["parent"]["binding_sha256"],
        "support_binding_sha256": plan["support"]["binding_sha256"],
        "shared_preparation": plan["shared_preparation"],
        "protocol": None if child is None else child.get("protocol"),
        "current_profile": deepcopy(plan["current_profile"]),
        "provider_admission": None if child is None else child.get("provider_admission"),
        "normal_environment_observation": normal_environment,
        "calibration_binding": None if child is None else child.get("calibration_binding"),
        "known_model_tokens": None if cell is None else cell.get("costs", {}).get("known_model_tokens"),
        "model_usage_complete": False if cell is None else cell.get("costs", {}).get("model_usage_complete") is True,
        "provider_invocation_prevented_by_admission": bool(child is not None and child.get("run_cell_entered") is False),
        "pre_owner_admission_wall_ns": launch["pre_owner_admission_wall_ns"],
        "outer_observed_wall_ns": time.monotonic_ns() - outer_started,
        "original_interval_is_not_renewed": True, "automatically_retry_unknown": False,
        "serialized_receipts_are_not_independent_authentication": True,
        "hidden_oracle_was_not_an_input": True, "whole_study_qualified": False}
    create(output / "RUNNER-RESULT.json", encoded(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--cell-id", required=True)
    args = parser.parse_args()
    result = launch_cell(args.plan, args.plan_sha256, args.cell_id)
    print(json.dumps({"schema": SCHEMA, "cell_id": result["cell_id"], "status": result["status"]}, sort_keys=True))
    return 0 if result["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
