#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Observe complete original HIA business through explicit connected selection.

This separate external profile consumes two real installed subjects and their
initialized native ledgers. It runs the unchanged Core scripted_loop, including
stale-adopt rejection, then re-observes the same keys after restart and selection
change. It never creates a subject, installs a Worker, changes security policy,
fabricates a terminal report or releases a lease through a helper. The original
selected-release v1 gate remains a separate unchanged source input.
"""
from __future__ import annotations

import argparse
import base64
import copy
from hashlib import sha1, sha256
import errno
import json
import math
import os
import signal
import time
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import traceback

import importlib.machinery
import importlib.util

SCHEMA = "hepta.runtime.cross-host-selected-business.connected.v2"
NATIVE_FIELDS = ("args", "cpu_quota_percent", "cwd", "env", "executable", "host",
                 "memory_max_bytes", "nice", "stdin", "timeout_seconds")
REMOTE_READER = r'''
import base64,hashlib,json,os,pathlib,stat,sys
rows=json.load(sys.stdin); result={}
assert type(rows) is dict and len(rows)<=16
stamp=lambda s:(s.st_dev,s.st_ino,s.st_uid,s.st_gid,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
for name,row in rows.items():
 p=pathlib.Path(row['path']); limit=row['limit']
 assert p.is_absolute() and p.resolve(strict=False)==p and type(limit) is int and 0<limit<=4<<20
 try: fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 except FileNotFoundError:
  assert row.get('optional') is True
  result[name]={'missing':True,'path':str(p)};continue
 with os.fdopen(fd,'rb') as f:
  before=os.fstat(f.fileno())
  assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid in (0,os.geteuid()) and not before.st_mode&0o022 and 0<before.st_size<=limit
  raw=f.read(limit+1);after=os.fstat(f.fileno())
 assert len(raw)==before.st_size and stamp(before)==stamp(after)==stamp(p.lstat())
 result[name]={'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'base64':base64.b64encode(raw).decode(),'mode':stat.S_IMODE(before.st_mode)}
print(json.dumps(result,sort_keys=True,separators=(',',':')))
'''
REMOTE_PREREQUISITES = r'''
import hashlib,json,os,pathlib,platform,subprocess,sys
r=json.load(sys.stdin); source=pathlib.Path(r['source']); root=pathlib.Path(r['root'])
assert source.resolve(strict=True)==source and root.resolve(strict=True)==root
assert root.stat().st_uid==os.geteuid() and root.stat().st_mode&0o7777==0o700
git=lambda *a:subprocess.check_output(['git','--no-replace-objects','-C',str(source),*a],timeout=20)
head=git('rev-parse','HEAD').decode().strip();assert head==r['revision'] and not git('status','--porcelain','--untracked-files=no')
for name in ('owner-state','worker-state'): assert not (root/name).exists()
print(json.dumps({'source':head,'tree':git('rev-parse','HEAD^{tree}').decode().strip(),'identity':{'system':platform.system(),'machine':platform.machine(),'node':platform.node(),'machine_identity_sha256':hashlib.sha256(pathlib.Path('/etc/machine-id').read_bytes().strip()).hexdigest()}},sort_keys=True))
'''



REMOTE_SOURCE_FINAL = r'''
import hashlib,json,pathlib,platform,subprocess,sys
r=json.load(sys.stdin); source=pathlib.Path(r['source'])
assert source.is_absolute() and source.resolve(strict=True)==source
git=lambda *a:subprocess.check_output(['git','--no-replace-objects','-C',str(source),*a],timeout=20)
head=git('rev-parse','HEAD').decode().strip()
assert head==r['revision'] and not git('status','--porcelain','--untracked-files=no')
print(json.dumps({'source':head,'tree':git('rev-parse','HEAD^{tree}').decode().strip(),
 'identity':{'system':platform.system(),'machine':platform.machine(),'node':platform.node(),
 'machine_identity_sha256':hashlib.sha256(pathlib.Path('/etc/machine-id').read_bytes().strip()).hexdigest()}},sort_keys=True))
'''

BOUND_RUNTIME_SOURCES = {
    "tests/hia_selected_release_prepare.py": {
        "bytes": 12993,
        "sha256": "977852284818c2b5473864fcb0ceaa9482ab383dd86d5783252413416721b2c0"
    },
    "tests/hia_cross_host_lifecycle.py": {
        "bytes": 34851,
        "sha256": "a821977441c4fa9f438097f78ac8397cfa7139b1bb074bc1d59e2f17a84ccea5"
    },
    "tests/hia_cross_host_selected.py": {
        "bytes": 35061,
        "sha256": "82927905ba44c76062f9a059eb215e5ea1e9705f347b8fdbe9e82684a5a74168"
    },
    "src/mcp/runtime/hia_worker_connected_exec_v2.py": {
        "bytes": 34066,
        "sha256": "4e65edf42c25b26b5941abf79c0e615eeb7b9425171a3d5cfd248983a1a57187"
    },
    "src/mcp/runtime/hia_worker_connected_sources.rs": {
        "bytes": 4851,
        "sha256": "4cb6012ce64c95b99dd13ef3abcf50659e3475a097c23c9fc7532b71a9a4d857"
    },
    "src/mcp/runtime/hia_worker_entry.py": {
        "bytes": 47483,
        "sha256": "8001508ae7a09753e8061a014d5efba80867c453fbb4b61e91590a054a0a41de"
    },
    "src/mcp/runtime/jobs.rs": {
        "bytes": 220849,
        "sha256": "c3a7e163a8b42c816fa43aa81185bda42532c8bc021ef5c10f68a7c44ac85cdf"
    },
    "src/mcp/runtime/hia_release_selection.rs": {
        "bytes": 8114,
        "sha256": "8afcbcca9c9dbbd88509a3d83bd348a8ec2ddfbe1388231e793249c680781e50"
    },
    "src/mcp/runtime/hia_release_binding.rs": {
        "bytes": 5930,
        "sha256": "21d4ed0ca2f0b0f6ecdb4c0caa4be5813c70c2b59b28a89988174522b55e3e25"
    },
    "src/mcp/hia_provider.rs": {
        "bytes": 116889,
        "sha256": "3959062dd1b7ebe0edafbeecbc664906aeab803c0152b37797508d00374b58ff"
    }
}
BOUND_CORE_SOURCES = {
    "tools/hia_agent_native_transport.py": {
        "bytes": 14525,
        "sha256": "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4"
    },
    "tools/hia_agent_native_qualification.py": {
        "bytes": 26017,
        "sha256": "6c3cc066fec04a9a70963c0c974c14a81af73a5dc3a21ae295cfd9dbaab05dbd"
    },
    "tools/hia_word_memory_cases.py": {
        "bytes": 11418,
        "sha256": "82d39b01c60992e1db32eca2361f374001a560a23d3eb6a0162f834b2a5aa4b3"
    },
    "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json": {
        "bytes": 565719,
        "sha256": "54fb97b30be7eec5c31762178f4aa8c8fd7a14591882def388f7be22db57f573"
    }
}
CONNECTED_SELECTION = {
    "schema": "hepta.hia.worker-connected-exec.selection.v2",
    "protocol": 2,
    "source_sha256": "4e65edf42c25b26b5941abf79c0e615eeb7b9425171a3d5cfd248983a1a57187",
    "projected_start_sha256": "e4e71d008383a0aa59ea0b507d17923507648edc12787038c74b1d2587431580",
    "original_start_sha256": "62836c4de2095ee9e0a42ff8dd8c21b6547807c6f9bea1bd22ec8b3dc2c535a2",
    "reference_capture_sha256": "8001508ae7a09753e8061a014d5efba80867c453fbb4b61e91590a054a0a41de"
}

# New connected-business profile; the retained v1 gate remains byte-bound.
CONNECTED_PROFILE = "hepta.runtime.cross-host-selected-business.connected.v2"
MAX_ORIGINAL_JOBS = 256
MAX_CALLS_PER_SCENE = 256
OUTER_MAX_SECONDS = 10800
_DEADLINE_NS = None
prep = gate = None


def require(value, message):
    if not value:
        raise ValueError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def write_new(path, raw):
    with Path(path).open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def time_left(limit):
    require(type(limit) in (int, float) and math.isfinite(limit) and limit > 0,
            "invalid finite phase limit")
    require(type(_DEADLINE_NS) is int, "explicit outer deadline is absent")
    remaining = (_DEADLINE_NS - time.monotonic_ns()) / 1_000_000_000
    if remaining <= 0:
        raise TimeoutError("original connected-business outer deadline expired")
    return min(limit, remaining)


def decode_object(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    def constant(value):
        raise ValueError("non-finite JSON constant: " + value)
    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    require(type(value) is dict, "complete JSON object required")
    return value


def same(left, right):
    return wire(left) == wire(right)


def stamp(value):
    return [getattr(value, key) for key in
            ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink",
             "st_size", "st_mtime_ns", "st_ctime_ns")]


def source_bytes(path, limit):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "normal absolute source path required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.geteuid()) and not before.st_mode & 0o022
                and 0 < before.st_size <= limit, "source physical custody differs")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    require(len(raw) == before.st_size
            and stamp(before) == stamp(after) == stamp(path.lstat()),
            "source changed during full capture")
    return raw, {"path": str(path), "bytes": len(raw),
                 "sha256": sha256(raw).hexdigest(), "native9": stamp(before)}


def binary_pin(path, expected):
    # Only this completed Cargo executable uses the explicit 2-GiB profile.
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path
            and re.fullmatch(r"[0-9a-f]{64}", expected), "explicit normal binary required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == os.geteuid() and stat.S_IMODE(before.st_mode) == 0o500
                and 4 <= before.st_size <= 2 << 30, "selected Cargo executable custody differs")
        digest = sha256()
        count = 0
        first = b""
        while True:
            time_left(180)
            part = stream.read(1 << 20)
            if not part:
                break
            if not count:
                first = part[:4]
            count += len(part)
            require(count <= before.st_size, "selected Cargo executable grew")
            digest.update(part)
        after = os.fstat(stream.fileno())
    require(first == b"\x7fELF" and count == before.st_size and digest.hexdigest() == expected
            and stamp(before) == stamp(after) == stamp(path.lstat()),
            "selected complete ELF bytes or identity changed")
    return {"path": str(path), "bytes": count, "sha256": expected, "native9": stamp(before)}


def source_git(root, *arguments):
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(root), *arguments],
        capture_output=True, timeout=time_left(30))
    time_left(30)
    require(result.returncode == 0 and not result.stderr,
            "normal selected Git observation failed: " + repr(arguments))
    return result.stdout


def source_bundle(root, revision, pins):
    root = Path(root)
    require(root.is_absolute() and root.resolve(strict=True) == root
            and re.fullmatch(r"[0-9a-f]{40}", revision), "complete normal source identity required")
    require(source_git(root, "rev-parse", "HEAD") == (revision + "\n").encode()
            and not source_git(root, "status", "--porcelain", "--untracked-files=no"),
            "selected checkout is not the exact clean ordinary commit")
    commit = source_git(root, "cat-file", "commit", revision)
    require(0 < len(commit) <= 131072 and sha1(
        b"commit " + str(len(commit)).encode() + b"\0" + commit).hexdigest() == revision,
        "complete raw commit identity differs")
    header, separator, _message = commit.partition(b"\n\n")
    require(separator, "raw commit has no complete header")
    headers = header.decode("utf-8").splitlines()
    trees = [line[5:] for line in headers if line.startswith("tree ")]
    parents = [line[7:] for line in headers if line.startswith("parent ")]
    require(len(trees) == 1 and re.fullmatch(r"[0-9a-f]{40}", trees[0])
            and all(re.fullmatch(r"[0-9a-f]{40}", parent) for parent in parents)
            and source_git(root, "rev-parse", "HEAD^{tree}") == (trees[0] + "\n").encode(),
            "raw tree or ordered parents differ")
    rows = {}
    for name, expected in pins.items():
        raw, row = source_bytes(root / name, 4 << 20)
        require({"bytes": len(raw), "sha256": row["sha256"]} == expected
                and raw == source_git(root, "show", revision + ":" + name),
                "complete selected source differs: " + name)
        rows[name] = row
    return {"head": revision, "tree": trees[0], "parents": parents,
            "raw_commit": {"bytes": len(commit), "sha256": sha256(commit).hexdigest(),
                           "base64": base64.b64encode(commit).decode("ascii")},
            "files": rows}


def load_original_preparation(root):
    global prep, gate
    require(prep is None and gate is None, "original helpers were already loaded")
    path = Path(root) / "tests/hia_selected_release_prepare.py"
    spec = importlib.util.spec_from_file_location("_selected_business_preparation", path)
    require(spec is not None and spec.loader is not None, "normal source loader is unavailable")
    prep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prep)
    gate = prep.gate
    for module, selected in ((prep, path),
                             (gate, Path(root) / "tests/hia_cross_host_lifecycle.py")):
        require(Path(module.__file__) == selected and module.__spec__.origin == str(selected)
                and isinstance(module.__spec__.loader, importlib.machinery.SourceFileLoader),
                "original helper import source differs")


def loaded_client_sources(root, selected):
    root = Path(root)
    result = {}
    for name, module in tuple(sys.modules.items()):
        if not (name == "tools" or name.startswith("tools.")
                or name == "hepta" or name.startswith("hepta.")):
            continue
        require(module is not None, "project module import is incomplete")
        spec = getattr(module, "__spec__", None)
        require(spec is not None, "project module has no normal source specification")
        if name == "tools" and getattr(module, "__file__", None) is None:
            require(spec.origin is None and list(module.__path__) == [str(root / "tools")]
                    and list(spec.submodule_search_locations or []) == [str(root / "tools")]
                    and not (root / "tools/__init__.py").exists(),
                    "project namespace has mixed or unbound sources")
            result[name] = {"namespace": [str(root / "tools")]}
            continue
        path = Path(getattr(module, "__file__", ""))
        require(path.is_absolute() and path.resolve(strict=True) == path
                and path.is_relative_to(root) and spec.origin == str(path)
                and isinstance(spec.loader, importlib.machinery.SourceFileLoader)
                and spec.loader.path == str(path),
                "project import is not the selected normal source")
        relative = path.relative_to(root).as_posix()
        require(relative in selected["files"], "project import is outside the captured closure")
        _raw, row = source_bytes(path, 4 << 20)
        require(row == selected["files"][relative], "loaded project source changed")
        result[name] = row
    return result


def original_call_owners(records, worker):
    require(type(records) is list and 0 < len(records) <= MAX_CALLS_PER_SCENE,
            "complete finite original scene calls required")
    profile = sha256(wire(worker)).hexdigest()
    owners = {}
    for record in records:
        require(type(record) is dict and set(("tool", "arguments", "response")) <= set(record)
                and type(record["tool"]) is str and type(record["arguments"]) is dict
                and type(record["response"]) is dict
                and record["response"].get("status") in ("completed", "rejected")
                and not (record["response"].get("status") == "rejected"
                    and record["response"].get("error", {}).get("code") in
                        ("E_HIA_REQUEST_UNKNOWN", "E_HIA_TERMINATION_UNKNOWN")),
                "scene contains an incomplete or uncertain application result")
        body = {"schema": "hia-agent-worker-request-v1", "tool": record["tool"],
                "arguments": record["arguments"], "profile_sha256": profile,
                "catalog_sha256": worker["catalog_sha256"]}
        digest = sha256(wire(body)).hexdigest()
        field = "observation_key" if record["tool"] == "hia_describe" else "request_key"
        explicit = record["arguments"].get(field)
        identity = {"tool": record["tool"], **({"key": explicit} if explicit is not None
                     else {"readonly_request_sha256": digest})}
        key = "hia-agent-" + sha256(wire(identity)).hexdigest()
        row = {"tool": record["tool"], "arguments": record["arguments"],
               "response": record["response"], "request_sha256": digest}
        require(key not in owners or same(owners[key], row),
                "one original key was reused with different request or response bytes")
        owners[key] = row
    require(len(owners) <= MAX_ORIGINAL_JOBS, "original scene exceeds the declared owner bound")
    return owners


def validate_original_inventory(jobs, calls, worker):
    expected = original_call_owners(calls, worker)
    require(type(jobs) is dict and len(jobs) == len(expected)
            and len(jobs) <= MAX_ORIGINAL_JOBS, "original owner count differs from distinct scene keys")
    actual = {}
    for job_id, row in jobs.items():
        require(type(row) is dict and row.get("id") == job_id
                and type(row.get("idempotency_key")) is str
                and row["idempotency_key"] not in actual,
                "original inventory contains a duplicate or mismatched owner")
        actual[row["idempotency_key"]] = job_id
    require(set(actual) == set(expected), "scene has a missing, foreign or replacement native owner")
    return actual


def replay_originals(client, records):
    for row in records:
        require(row["response"].get("status") in ("completed", "rejected"),
                "only complete original domain results can be replayed")
        observed = client.call(row["tool"], row["arguments"],
                               expected_status=row["response"]["status"])
        require(same(observed, row["response"]), "restart or upgrade changed an original domain response")


def keyed_originals(records):
    result = []
    for row in records:
        field = "observation_key" if row["tool"] == "hia_describe" else "request_key"
        key = row["arguments"].get(field)
        if key is not None:
            require(type(key) is str and key, "original explicit key is invalid")
            result.append(row)
    require(result, "business scene did not create explicit original keys")
    return result


def validate_connected(binding, files, frozen, job, subject):
    required = ("request.json", "started.json", "child.json", "stdin.bin",
                "worker-release-entry.json", "worker-connected-exec.json",
                "worker-connected-exec-release.json")
    require(all(type(files.get(name)) is bytes and files[name] for name in required),
            "complete original connected custody is missing")
    request, started, child = [decode_object(files[name]) for name in required[:3]]
    entry = decode_object(files["worker-release-entry.json"])
    stopped = decode_object(files["worker-connected-exec.json"])
    released = decode_object(files["worker-connected-exec-release.json"])
    params = frozen["prepared"]["params"]
    selection = CONNECTED_SELECTION
    require(same(frozen.get("execution_protocol"), selection)
            and same(job.get("hia_worker_execution_protocol"), selection)
            and same(request.get("hia_worker_exec_protocol"), selection)
            and all(name not in job for name in
                    ("hia_native_read_execution_protocol", "hia_worker_verity_execution_protocol"))
            and all(name not in request for name in
                    ("hia_native_read_exec_protocol", "hia_worker_verity_protocol"))
            and frozen.get("verity_protocol") is None and frozen.get("manager_scope") is None,
            "original frozen/native/remote route is not the explicit connected profile")
    require(same(request.get("hia_worker_release"), frozen["capture"])
            and request.get("platform") == "linux" and request.get("execution_mode") == "operator"
            and request.get("job_id") == binding["job_id"] and request.get("unit") == binding["unit"]
            and request.get("job_dir") == binding["job_dir"]
            and request.get("request_digest") == binding["request_digest"]
            and all(same(request.get(name), params[name]) for name in NATIVE_FIELDS if name not in ("stdin", "host"))
            and request.get("stdin_path") == binding["job_dir"] + "/stdin.bin"
            and files["stdin.bin"] == params["stdin"].encode("utf-8")
            and type(request.get("timeout_seconds")) is int and request["timeout_seconds"] == 120,
            "connected request differs from the complete original frozen operation")
    stop_fields = {
        "schema", "selection", "job_id", "request_digest", "subject_sha256",
        "reference_entry_sha256", "stdin_sha256", "original_deadline_monotonic",
        "protocol", "gate_opened", "ptrace_seized", "first_business_instruction_released",
        "parent_security_context", "sealed_reference", "connected_image",
        "entry_capture_schema", "child_birth", "pidfd_opened", "ptrace_options",
        "initial_wait_status", "child", "mapped_image", "kernel_write_open_errno",
        "kernel_exec_stop", "capture_complete_monotonic"}
    release_fields = {"release_submitted_monotonic", "ptrace_detach_returned",
                      "release_returned_monotonic", "released_after_deadline"}
    require(set(stopped) == stop_fields and set(released) == stop_fields | release_fields,
            "connected receipt is incomplete or contains refusal/unknown fields")
    for value in (stopped, released):
        require(value["schema"] == "hepta.hia.worker-connected-exec-custody.v2"
                and same(value["selection"], selection)
                and all(value[name] == binding[name] for name in
                        ("job_id", "request_digest", "subject_sha256"))
                and value["reference_entry_sha256"] == subject["worker"]["entry"]["sha256"]
                and value["stdin_sha256"] == sha256(files["stdin.bin"]).hexdigest()
                and value["entry_capture_schema"] == "hepta.hia.worker-release-entry-capture.v1"
                and type(value["protocol"]) is int and value["protocol"] == 2
                and value["gate_opened"] is True and value["ptrace_seized"] is True
                and value["pidfd_opened"] is True,
                "connected receipt identity, selected entry or custody differs")
    expected_release = copy.deepcopy(stopped)
    expected_release["first_business_instruction_released"] = True
    for name in release_fields:
        expected_release[name] = released[name]
    require(stopped["first_business_instruction_released"] is False
            and same(expected_release, released)
            and released["ptrace_detach_returned"] is True
            and released["released_after_deadline"] is False,
            "release changed the verified stop or did not detach before the original deadline")
    for name, expected in (("ptrace_options", 0x100010), ("kernel_exec_stop", 4),
                           ("kernel_write_open_errno", errno.ETXTBSY)):
        require(type(stopped[name]) is int and stopped[name] == expected,
                "kernel EXEC-stop/write-exclusion evidence differs: " + name)
    status = stopped["initial_wait_status"]
    require(type(status) is int and os.WIFSTOPPED(status)
            and os.WSTOPSIG(status) == signal.SIGTRAP and status >> 16 == 4,
            "original wait status is not the verified EXEC event")

    parent, birth = stopped["parent_security_context"], stopped["child_birth"]
    context_fields = {"pid", "parent_pid", "process_group", "session", "start_ticks",
                      "status", "profile", "namespaces", "cgroup"}
    status_fields = {"Uid", "Gid", "NoNewPrivs", "CapInh", "CapPrm", "CapEff",
                     "CapBnd", "CapAmb", "Seccomp"}
    for context in (parent, birth, stopped["child"]):
        require(type(context) is dict and set(context) == context_fields
                and all(type(context[name]) is int and context[name] > 0 for name in
                        ("pid", "parent_pid", "process_group", "session"))
                and re.fullmatch(r"[0-9]+", context["start_ticks"])
                and type(context["status"]) is dict and set(context["status"]) == status_fields
                and all(type(value) is str for value in context["status"].values())
                and context["status"]["NoNewPrivs"] == "1"
                and type(context["profile"]) is str and context["profile"]
                and type(context["namespaces"]) is dict
                and set(context["namespaces"]) == {"user", "mnt", "pid", "cgroup"}
                and all(type(value) is str and value for value in context["namespaces"].values())
                and type(context["cgroup"]) is str and context["cgroup"],
                "original process identity or security context is incomplete")
    require(same(birth, stopped["child"])
            and birth["parent_pid"] == parent["pid"]
            and birth["process_group"] == birth["session"] == birth["pid"]
            and all(same(parent[name], birth[name]) for name in
                    ("status", "profile", "namespaces", "cgroup")),
            "original child/security context changed before or across exec")
    uid_fields = parent["status"]["Uid"].split()
    require(len(uid_fields) == 4 and all(value.isdecimal() for value in uid_fields)
            and int(uid_fields[0]) == int(uid_fields[1]) > 0
            and started.get("supervisor_pid") == parent["pid"]
            and started.get("supervisor_uid") == int(uid_fields[1])
            and started.get("job_id") == binding["job_id"]
            and type(request.get("launch_nonce")) is str
            and re.fullmatch(r"[0-9a-f]{32}", request["launch_nonce"])
            and started.get("launch_nonce") == request["launch_nonce"],
            "connected parent is not the original unprivileged supervisor")
    original_identity = started.get("supervisor_identity", {})
    child_identity = child.get("identity", {})
    require(original_identity.get("kind") == child_identity.get("kind") == "proc_start_ticks"
            and type(original_identity.get("value")) is str
            and original_identity["value"].count(":") == 1,
            "original supervisor/child boot and start identities are absent")
    boot, ticks = original_identity["value"].split(":")
    require(re.fullmatch(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", boot)
            and ticks == parent["start_ticks"] and child.get("pid") == birth["pid"]
            and child_identity.get("value") == boot + ":" + birth["start_ticks"],
            "original child boot/start identity differs from EXEC-stop custody")
    identities = ("device", "inode", "uid", "gid", "mode", "links", "bytes", "sha256")
    image_fields = set(identities)
    sealed, image, mapped = stopped["sealed_reference"], stopped["connected_image"], stopped["mapped_image"]
    require(type(sealed) is dict and set(sealed) == image_fields | {"seals"}
            and type(image) is dict and set(image) == image_fields
            and type(mapped) is dict and set(mapped) == image_fields
            and type(sealed["seals"]) is int and sealed["seals"] == 15
            and same(image, mapped)
            and (sealed["device"], sealed["inode"]) != (image["device"], image["inode"]),
            "sealed reference, independent connected inode or mapped image differs")
    for value in (sealed, image):
        require(all(type(value[name]) is int and value[name] >= 0 for name in identities if name != "sha256")
                and value["inode"] > 0 and value["uid"] == int(uid_fields[1])
                and value["mode"] == 0o500 and 184 <= value["bytes"] <= 1 << 20
                and value["bytes"] == subject["worker"]["entry"]["bytes"]
                and value["sha256"] == subject["worker"]["entry"]["sha256"],
                "complete executed ELF identity differs from the actual installation")
    require(image["links"] == 1, "connected executable is not singly linked")
    require(entry.get("schema") == "hepta.hia.worker-release-entry-capture.v1"
            and all(entry.get(name) == binding[name] for name in
                    ("job_id", "request_digest", "subject_sha256"))
            and entry.get("entry_sha256") == image["sha256"]
            and entry.get("image_bytes") == image["bytes"] and entry.get("image_mode") == 0o500
            and entry.get("image_seals") == 15
            and entry.get("stdin_sha256") == sha256(files["stdin.bin"]).hexdigest()
            and entry.get("stdin_bytes") == len(files["stdin.bin"])
            and entry.get("stdin_mode") == 0o400 and entry.get("stdin_seals") == 15,
            "connected execution is not bound to the original sealed capture and stdin")
    times = [entry.get("original_deadline_monotonic"), entry.get("capture_complete_monotonic"),
             stopped["original_deadline_monotonic"], stopped["capture_complete_monotonic"],
             released["release_submitted_monotonic"], released["release_returned_monotonic"]]
    require(all(type(value) in (int, float) and math.isfinite(value) and value > 0 for value in times)
            and times[0] == times[2]
            and times[0] - 120 <= times[1] <= times[3] <= times[4] <= times[5] < times[0],
            "connected capture or release exceeded the same original 120-second deadline")
    return {"profile": CONNECTED_PROFILE, "selection": selection,
            "stop_sha256": sha256(files["worker-connected-exec.json"]).hexdigest(),
            "release_sha256": sha256(files["worker-connected-exec-release.json"]).hexdigest(),
            "entry_sha256": sha256(files["worker-release-entry.json"]).hexdigest(),
            "original_stdin_sha256": sha256(files["stdin.bin"]).hexdigest(),
            "original_child": {"pid": birth["pid"], "boot_id": boot, "start_ticks": birth["start_ticks"]},
            "first_business_instruction_released": True, "execution_policy_changed": False,
            "metadata_only_qualification_inherited": False}


def validate_pair(configs, output, remote_root):
    require(set(configs) == {"a", "b"}, "two explicit real release selections required")
    baseline = None
    for name, config in configs.items():
        worker = config["hia_worker"]
        require(set(config["hosts"]) == {worker["host"]}, "exactly one private remote host required")
        host = config["hosts"][worker["host"]]
        require(host.get("platform") == "linux" and host.get("execution_mode") == "operator"
                and host.get("allow_execute") is True and host.get("allow_write") is True
                and host.get("allow_job_network") is True and host.get("allow_detached_fallback") is False,
                "existing Linux systemd operator authority required")
        require(not any(host.get(key) for key in ("allowed_cwd_prefixes", "protected_path_prefixes",
                "protected_argument_substrings", "denied_executables", "allowed_dangerous_executables")),
                "operator profile cannot claim isolated command restrictions")
        require(Path(config["state_dir"]) == Path(str(output) + ".controller-state")
                and config.get("controller_workspace_roots") == [str(output)]
                and host["remote_state_dir"] == str(remote_root / "owner-state")
                and worker["state_root"] == str(remote_root / "worker-state")
                and host["allowed_write_path_prefixes"] == [str(remote_root)],
                "selection must preserve the same fresh private state and write authority")
        require(remote_root.is_absolute() and remote_root != Path("/")
                and not Path(worker["working_directory"]).is_relative_to(remote_root)
                and not remote_root.is_relative_to(Path(worker["working_directory"])),
                "source and mutable namespaces must be disjoint")
        require(worker["timeout_seconds"] == 120 and worker["memory_max_bytes"] == 1 << 30,
                "retain the ordinary 120-second / 1-GiB Worker budget")
        require(prep.SELECTION_FIELDS <= set(worker)
                and all(re.fullmatch(r"[0-9a-f]{64}", worker[key]) for key in
                        (*gate.PIN_FIELDS, "worker_release_sha256", "worker_release_ledger_sha256")),
                "explicit complete installed-release selection required")
        remaining = copy.deepcopy(config)
        for key in prep.SELECTION_FIELDS | prep.OVERRIDE_FIELDS:
            remaining["hia_worker"].pop(key, None)
        if baseline is None:
            baseline = remaining
        else:
            require(remaining == baseline and prep.authority(config) == prep.authority(configs["a"])
                    and worker["catalog_sha256"] == configs["a"]["hia_worker"]["catalog_sha256"],
                    "release upgrade changed authority, protocol, resources or an unrelated option")
    require(configs["a"]["hia_worker"]["worker_release_sha256"] !=
            configs["b"]["hia_worker"]["worker_release_sha256"], "two different real subjects required")
    return configs["a"]["hia_worker"]["host"], configs["a"]["hosts"][configs["a"]["hia_worker"]["host"]]


def validate_frozen(value, raw, job, config, subject_raw, ledger_raw):
    worker, params = value["prepared"]["worker"], value["prepared"]["params"]
    profile = value["prepared"]["profile"]
    subject = prep.parse_subject(subject_raw, profile["worker_release_sha256"], profile)
    require(value.get("schema") == "hepta.hia.worker-release-request-owner.v1"
            and value["job_id"] == job["id"] and value["owner_key"] == job["idempotency_key"]
            and value["authority"] == prep.authority(config)
            and value["capture"] == {"subject_json": subject_raw.decode(),
                "subject_sha256": sha256(subject_raw).hexdigest(), "profile_json": wire(profile).decode()}
            and profile == config["hia_worker"]
            and value["ledger"] == {"config_path": profile["worker_release_ledger_config"],
                "config_sha256": sha256(ledger_raw).hexdigest(), "config_json": ledger_raw.decode()},
            "frozen original owner differs from its actual selected release or authority")
    body = {key: worker[key] for key in ("schema", "tool", "arguments", "profile_sha256", "catalog_sha256")}
    digest = sha256(wire(body)).hexdigest()
    require(worker["schema"] == "hia-agent-worker-request-v1" and worker["request_sha256"] == digest
            and worker["profile_sha256"] == sha256(wire(profile)).hexdigest()
            and worker["catalog_sha256"] == profile["catalog_sha256"]
            and worker["tool"] == value["tool"] and worker["arguments"] == value["transport_arguments"],
            "frozen original Worker body or profile differs")
    explicit = worker["arguments"].get("observation_key" if worker["tool"] == "hia_describe" else "request_key")
    key = "hia-agent-" + sha256(wire({"tool": worker["tool"], **({"key": explicit} if explicit is not None
                                    else {"readonly_request_sha256": digest})})).hexdigest()
    argv = ["-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--state-root", profile["state_root"]]
    for name in gate.PIN_FIELDS:
        argv.extend(["--expected-" + name.replace("_", "-"), profile[name]])
    for root in profile["artifact_roots"]:
        argv.extend(["--artifact-root", root])
    argv.extend(["--native-helpers-manifest", profile["native_helpers_manifest"],
                 "--expected-native-helpers-sha256", profile["native_helpers_sha256"], "--request-json-stdin"])
    expected = {"args": argv, "cpu_quota_percent": 100, "cwd": profile["working_directory"],
        "env": {"LC_ALL": "C.UTF-8", "HIA_TRANSPORT_ARGUMENTS_SHA256": sha256(wire(value["transport_arguments"])).hexdigest()},
        "executable": profile["python_executable"], "host": profile["host"],
        "memory_max_bytes": profile["memory_max_bytes"], "nice": 0,
        "stdin": (wire(worker) + b"\n").decode(), "timeout_seconds": profile["timeout_seconds"]}
    require({name: params[name] for name in NATIVE_FIELDS} == expected and params["idempotency_key"] == key
            and key == value["owner_key"] and job["request_digest"] == sha256(wire(expected)).hexdigest(),
            "frozen native request, stdin, limits or key changed")
    lease_subject = {"subject_sha256": sha256(subject_raw).hexdigest(),
        "collection_sha256": subject["collection"]["sha256"], "inventory_sha256": subject["worker"]["inventory_sha256"],
        "authority_sha256": sha256(wire(value["authority"])).hexdigest()}
    require(value["lease_subject"] == lease_subject, "original lease subject differs")
    lease = {"schema": "hepta.hia.worker-release-lease.v1", "owner_key": key, "job_id": job["id"],
             "subject_sha256": lease_subject["subject_sha256"], "authority_sha256": lease_subject["authority_sha256"]}
    return {"owner_key": key, "owner_sha256": sha256(raw).hexdigest(), "job_id": job["id"],
        "job_dir": job["remote_job_dir"], "unit": job["unit"], "request_digest": job["request_digest"],
        **lease_subject, "lease_sha256": sha256(wire(lease)).hexdigest(),
        "job_sha256": sha256(b"hepta.hia.worker-release-job.v1\0" + job["id"].encode()).hexdigest()}


def validate_release(binding, files, observed, ledger, ledger_pin):
    raw = files.get("worker-release-terminal.json")
    require(raw is not None, "MCP completion has no durable original terminal lease proof")
    proof = json.loads(raw)
    require(wire(proof) + b"\n" == raw and proof.get("schema") == "hepta.hia.worker-release-terminal-proof.v1"
            and proof["bindings"] == binding
            and proof["request_sha256"] == sha256(files["request.json"]).hexdigest()
            and proof["started_sha256"] == sha256(files["started.json"]).hexdigest(),
            "terminal proof differs from the exact original owner and remote request")
    evidence = proof["evidence"]
    require(evidence.get("schema") == "hepta.hia.worker-cgroup-observation.v1"
            and all(evidence.get(key) == binding[key] for key in ("job_id", "request_digest", "subject_sha256"))
            and evidence.get("kernel_cgroup_empty") is True
            and evidence.get("origin_sha256") == sha256(files["worker-release-cgroup.json"]).hexdigest()
            and evidence.get("exit_sha256") == sha256(files["exit.json"]).hexdigest()
            and evidence.get("witness_sha256") == sha256(files["exit.witness.json"]).hexdigest()
            and all(evidence.get(key) is False for key in ("lease_release_authorized",
                "installed_release_deletion_authorized", "business_effect_success_claimed",
                "hostile_operator_containment_claimed")), "terminal proof lacks the original kernel custody evidence")
    require(observed.get("schema") == "hepta.hia.installed-release-ledger-helper-result.v1"
            and observed.get("operation") == "observe" and observed.get("status") == "OBSERVED"
            and observed.get("subject_sha256") == binding["subject_sha256"]
            and observed.get("collection_sha256") == binding["collection_sha256"]
            and observed.get("worker_inventory_sha256") == binding["inventory_sha256"]
            and observed.get("authority_sha256") == binding["authority_sha256"]
            and observed.get("lease_sha256") == binding["lease_sha256"]
            and observed.get("body_sha256") == binding["request_digest"]
            and observed.get("job_sha256") == binding["job_sha256"]
            and observed.get("retained_lease") == {"lease": binding["lease_sha256"],
                "body": binding["request_digest"], "job": binding["job_sha256"],
                "receipt": sha256(raw).hexdigest(), "state": 3}
            and observed.get("state_sha256") == sha256(files["ledger.bin"]).hexdigest()
            and observed.get("state_bytes") == len(files["ledger.bin"])
            and type(observed.get("sequence")) is int and observed["sequence"] >= 4
            and observed.get("phase") in (1, 2)
            and all(observed.get(key) is False for key in ("changed", "pending_intent", "recovered_original_update",
                "process_launch_authorized", "installed_release_deletion_authorized"))
            and observed.get("native_policy") is True and observed.get("captured_sources_rechecked") is True
            and observed.get("config_sha256") == ledger_pin
            and all(observed.get(key + "_sha256") == ledger[key]["sha256"]
                    for key in ("helper", "policy_image", "policy_source"))
            and observed.get("module_sha256") == {key: row["sha256"] for key, row in ledger["modules"].items()},
            "native ledger has not released the exact original lease with its durable terminal proof")
    return {"proof_sha256": sha256(raw).hexdigest(), "lease_sha256": binding["lease_sha256"],
            "state": 3, "sequence": observed["sequence"], "state_sha256": observed["state_sha256"]}


def run(args):
    global _DEADLINE_NS
    require(sys.flags.isolated and sys.dont_write_bytecode
            and sys.platform == "linux" and os.uname().machine == "x86_64",
            "this explicit connected-business profile requires Linux x86-64 Python -I -B")
    started_ns = time.monotonic_ns()
    require(args.profile == CONNECTED_PROFILE and type(args.deadline_ns) is int
            and started_ns < args.deadline_ns <= started_ns + OUTER_MAX_SECONDS * 1_000_000_000,
            "explicit new finite connected-business profile/deadline required")
    _DEADLINE_NS = args.deadline_ns
    output, hepta = args.output.absolute(), args.hepta.absolute()
    runtime_source = args.runtime_source.absolute()
    require(args.worker_revision == args.hepta_revision, "controller and Worker must select the same actual Core")
    require(output.resolve(strict=False) == output and output.parent.is_dir()
            and not output.exists() and not Path(str(output) + ".controller-state").exists()
            and not output.is_relative_to(hepta) and not output.is_relative_to(runtime_source),
            "fresh disjoint output required; do not rerun an uncertain selected lifecycle")
    runtime_sources = source_bundle(runtime_source, args.runtime_revision, BOUND_RUNTIME_SOURCES)
    core_sources = source_bundle(hepta, args.hepta_revision, BOUND_CORE_SOURCES)
    load_original_preparation(runtime_source)
    require(source_bundle(runtime_source, args.runtime_revision, BOUND_RUNTIME_SOURCES) == runtime_sources,
            "helper import changed the source closure")
    self_raw, self_pin = source_bytes(Path(__file__).absolute(), 256 << 10)
    inputs, config_pins = {}, {}
    for key, path in (("a", args.config_a), ("b", args.config_b)):
        inputs[key], config_pins[key] = source_bytes(path.absolute(), 1 << 20)
    configs = {key: decode_object(raw) for key, raw in inputs.items()}
    host_name, host = validate_pair(configs, output, args.remote_root)
    runtime_binary = binary_pin(args.runtime.absolute(), args.runtime_sha256)
    sources = gate.client_sources(hepta, args.hepta_revision)
    catalog_raw, catalog_pin = source_bytes(args.catalog.absolute(), 4 << 20)
    require(sha256(catalog_raw).hexdigest() == args.catalog_sha256
                == configs["a"]["hia_worker"]["catalog_sha256"]
                == BOUND_CORE_SOURCES["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"]["sha256"]
            and catalog_raw == source_git(runtime_source, "show",
                args.runtime_revision + ":src/mcp/hia_tool_catalog.json"),
            "selected current Core/compiled Runtime catalog differs")
    output.mkdir(mode=0o700)
    for name, raw in inputs.items():
        write_new(output / ("config-" + name + ".json"), raw)
    write_new(output / "selected-catalog.json", catalog_raw)
    report = {"schema": SCHEMA, "status": "STARTED", "checks": {}, "sessions": [], "phases": {},
        "profile": CONNECTED_PROFILE, "deadline_ns": str(_DEADLINE_NS),
        "started_monotonic_ns": str(started_ns), "runtime_source": runtime_sources,
        "core_source": core_sources, "binary_before": runtime_binary,
        "observer_source": self_pin, "config_inputs": config_pins, "catalog_input": catalog_pin,
        "client_source": {"hepta_revision": args.hepta_revision, "files": sources},
        "working_directory_source": {"root": str(args.worker_source), "revision": args.worker_revision},
        "runtime": {"path": str(args.runtime), "sha256": args.runtime_sha256,
                    "catalog_sha256": args.catalog_sha256},
        "gate_sources": {p.name: sha256(p.read_bytes()).hexdigest() for p in
                         (Path(__file__), Path(prep.__file__), Path(gate.__file__))},
        "scope": {"production_activated": False, "subjects_created": False,
                  "worker_timeout_seconds": 120, "installation_deletion_tested": False,
                  "installed_construction_qualification_inherited": False,
                  "terminal_consumer": "validated-successful-original-native-report",
                  "retained_v1_gate_changed": False, "installed_manager_gate_inherited": False,
                  "hosted_python": True, "whole_worker_native": False,
                  "full_runtime_build_qualification_inherited": False,
                  "metadata_subject_qualification_inherited": False,
                  "ordinary_protocol_fallback_allowed": False,
                  "maximum_original_native_jobs": MAX_ORIGINAL_JOBS,
                  "scenes": ["core-json", "hia-asm.v2"]}, "lease_observations": []}
    journal = (output / "journal.jsonl").open("xb")
    transport = None
    command_number = 0
    captures, initial_business, previous_proofs = {}, {}, {}
    calls_by_release = {}
    loaded_before = None

    def event(row):
        journal.write(wire(row) + b"\n"); journal.flush(); os.fsync(journal.fileno())

    def remote(argv, data=b"", timeout=45):
        nonlocal command_number
        command_number += 1
        prefix = "remote-%04d" % command_number
        event({"phase": "remote_intent", "sequence": command_number, "argv": argv,
               "stdin_sha256": sha256(data).hexdigest()})
        write_new(output / (prefix + ".stdin"), data)
        try:
            result = subprocess.run([*gate.ssh_argv(host), shlex.join(argv)], input=data,
                                    capture_output=True, timeout=time_left(timeout))
        except subprocess.TimeoutExpired as error:
            stdout, stderr = error.stdout or b"", error.stderr or b""
            write_new(output / (prefix + ".stdout"), stdout)
            write_new(output / (prefix + ".stderr"), stderr)
            event({"phase": "remote_timeout", "sequence": command_number,
                   "stdout_sha256": sha256(stdout).hexdigest(),
                   "stderr_sha256": sha256(stderr).hexdigest(),
                   "original_observation_timeout_seconds": timeout})
            raise
        write_new(output / (prefix + ".stdout"), result.stdout)
        write_new(output / (prefix + ".stderr"), result.stderr)
        event({"phase": "remote_result", "sequence": command_number, "returncode": result.returncode,
               "stdout_sha256": sha256(result.stdout).hexdigest(), "stderr_sha256": sha256(result.stderr).hexdigest()})
        require(result.returncode == 0 and not result.stderr, "private remote observation failed; exact streams retained")
        time_left(timeout)
        return decode_object(result.stdout)

    def read_remote(rows):
        observed = remote([args.observation_python, "-I", "-S", "-B", "-c", REMOTE_READER], wire(rows))
        require(set(observed) == set(rows), "private file observation members differ")
        result = {}
        for name, row in observed.items():
            if row.get("missing") is True:
                require(rows[name].get("optional") is True, "required original evidence is missing")
                result[name] = None
            else:
                raw = base64.b64decode(row["base64"], validate=True)
                require(len(raw) == row["bytes"] and sha256(raw).hexdigest() == row["sha256"],
                        "private file capture differs from complete bytes")
                result[name] = raw
        return result

    def opened(selection):
        require(gate.client_sources(hepta, args.hepta_revision) == sources
                and source_bundle(runtime_source, args.runtime_revision, BOUND_RUNTIME_SOURCES) == runtime_sources
                and source_bundle(hepta, args.hepta_revision, BOUND_CORE_SOURCES) == core_sources
                and binary_pin(args.runtime.absolute(), args.runtime_sha256) == runtime_binary
                and source_bytes(args.catalog.absolute(), 4 << 20) == (catalog_raw, catalog_pin)
                and all((output / ("config-" + name + ".json")).read_bytes() == raw
                        for name, raw in inputs.items())
                and loaded_client_sources(hepta, core_sources) == loaded_before,
                "selected executable, loaded source or client input changed")
        return MCPStdio([str(args.runtime), "mcp", "--path", str(output), "--runtime-config",
                        str(output / ("config-" + selection + ".json"))],
                        cwd=output, timeout=time_left(180))

    def close():
        nonlocal transport
        if transport is None:
            return
        current, transport = transport, None
        row = {"pid": current.process.pid, "protocol": current.protocol_records}
        report["sessions"].append(row)
        try:
            current.process.stdin.close(); row["exit_code"] = current.process.wait(timeout=10)
            tail = current.pending_bytes + current.process.stdout.read()
            row["unconsumed_bytes"] = len(tail.strip()); row["stderr"] = current.stderr()
            require(row["exit_code"] == 0 and not tail.strip(), "controller did not exit normally")
        finally:
            current.close()

    def generic(tool, fields):
        event({"phase": "owner_intent", "tool": tool, "arguments": fields})
        response = gate.generic_result(transport.rpc("tools/call", {"name": tool, "arguments": fields},
            deadline=time.monotonic() + time_left(180)))
        event({"phase": "owner_response", "tool": tool, "arguments": fields, "response": response})
        time_left(180)
        return response

    def owners():
        listing = generic("process_list", {"host": host_name})
        rows = listing.get("jobs")
        require(listing.get("inventory_complete") is True and type(rows) is list
                and type(listing.get("total")) is int and listing["total"] == len(rows)
                and len(rows) <= MAX_ORIGINAL_JOBS
                and all(type(row) is dict and type(row.get("id")) is str for row in rows)
                and len({row["id"] for row in rows}) == len(rows),
                "complete bounded private original job inventory required")
        return {row["id"]: row for row in rows}

    def scene_inventory(jobs, release):
        config = configs[release]
        worker = config["hia_worker"]
        durable = {job_id: gate.owned_record(config, summary, worker, host)[0]
                   for job_id, summary in jobs.items()}
        return validate_original_inventory(durable, calls_by_release[release], worker)

    def snapshot(jobs, release, phase):
        config = configs[release]
        worker = config["hia_worker"]
        retained = captures[release]
        folder = output / phase
        folder.mkdir(mode=0o700)
        report["phases"][phase] = {}
        results = {}
        for job_id, summary in jobs.items():
            job, job_raw = gate.owned_record(config, summary, worker, host)
            owner_path = Path(config["state_dir"]) / "hia-worker-release-owners" / (job["idempotency_key"] + ".json")
            frozen_raw, _ = prep.ordinary(owner_path, 4 << 20)
            require(stat.S_IMODE(owner_path.stat().st_mode) == 0o600, "frozen owner is not private")
            frozen = json.loads(frozen_raw)
            binding = validate_frozen(frozen, frozen_raw, job, config, retained["subject"], retained["ledger"])
            status = gate.terminal(generic("process_status", {"host": host_name, "job_id": job_id}), job_id)
            streams = {"stdout": bytearray(), "stderr": bytearray()}
            for _ in range(512):
                page = generic("process_read", {"host": host_name, "job_id": job_id, "limit": 16384,
                    "stdout_offset": len(streams["stdout"]), "stderr_offset": len(streams["stderr"])})
                require(page.get("job_id") == job_id, "log observation changed original job")
                for name in streams:
                    streams[name].extend(gate.page_bytes(page[name], len(streams[name]), status["log_bytes"][name]["stored"]))
                if all(page[name]["eof"] for name in streams):
                    break
            else:
                raise ValueError("original output exceeds fixed observation bound")
            require(not streams["stderr"] and generic("process_status", {"host": host_name, "job_id": job_id}) == status,
                    "original successful terminal or complete logs changed")
            gate.bind_worker_report(bytes(streams["stdout"]), job, calls_by_release[release], worker)
            business = {"owner_sha256": sha256(job_raw).hexdigest(), "frozen_owner_sha256": sha256(frozen_raw).hexdigest(),
                "terminal": status, "stdout_sha256": sha256(streams["stdout"]).hexdigest(),
                "stderr_sha256": sha256(streams["stderr"]).hexdigest()}
            if job_id in initial_business:
                require(business == initial_business[job_id], "restart/upgrade changed the frozen original Worker")
            else:
                initial_business[job_id] = business
            for suffix, raw in (("owner.json", job_raw), ("frozen.json", frozen_raw),
                                ("stdout", bytes(streams["stdout"])), ("stderr", bytes(streams["stderr"]))):
                write_new(folder / (job_id + "." + suffix), raw)
            ledger = json.loads(retained["ledger"])
            query = {"schema": "hepta.hia.installed-release-ledger-helper-request.v1", "operation": "observe",
                "subject_sha256": binding["subject_sha256"], "lease_sha256": binding["lease_sha256"],
                "body_sha256": binding["request_digest"], "job_sha256": binding["job_sha256"]}
            observed = remote([args.observation_python, "-I", "-S", "-B", ledger["helper"]["path"],
                "--config", worker["worker_release_ledger_config"], "--config-sha256",
                worker["worker_release_ledger_sha256"]], wire(query) + b"\n", timeout=20)
            rows = {name: {"path": job["remote_job_dir"] + "/" + name, "limit": bound, "optional": optional}
                for name, bound, optional in (("request.json", 4 << 20, False), ("started.json", 16384, False),
                    ("worker-release-cgroup.json", 16384, False), ("exit.json", 1 << 20, False),
                    ("exit.witness.json", 4096, False), ("worker-release-terminal.json", 32768, True),
                    ("worker-release-entry.json", 16384, False), ("child.json", 16384, False),
                    ("worker-connected-exec.json", 65536, False),
                    ("worker-connected-exec-release.json", 65536, False), ("stdin.bin", 1 << 20, False))}
            rows["ledger.bin"] = {"path": ledger["journal_root"] + "/ledger.bin", "limit": 1 << 20}
            files = read_remote(rows)
            for name, raw in files.items():
                if raw is not None:
                    write_new(folder / (job_id + ".remote-" + name), raw)
            row = {"business": business, "bindings": binding, "ledger_observation": observed}
            report["phases"][phase][job_id] = row
            row["connected_execution"] = validate_connected(binding, files, frozen, job,
                                                             json.loads(retained["subject"]))
            try:
                row["release"] = validate_release(binding, files, observed, ledger, worker["worker_release_ledger_sha256"])
                proof = row["release"]["proof_sha256"]
                require(job_id not in previous_proofs or previous_proofs[job_id] == proof,
                        "a consumed lease changed its original durable proof")
                previous_proofs[job_id] = proof
                results[job_id] = True
            except ValueError as error:
                row["release_hold"] = str(error)
                report["lease_observations"].append({"phase": phase, "job_id": job_id, "reason": str(error)})
                results[job_id] = False
            require(owner_path.read_bytes() == frozen_raw and gate.owned_record(config, summary, worker, host)[1] == job_raw,
                    "read-only lease inspection changed original controller records")
        return results

    try:
        policy = subprocess.run([*gate.ssh_argv(host)[:1], "-G", *gate.ssh_argv(host)[1:]],
                                capture_output=True, timeout=time_left(15), check=True)
        require(not policy.stderr, "existing SSH policy observation failed")
        report["ssh_policy_sha256"] = sha256(policy.stdout).hexdigest()
        report["controller_identity"] = gate.host_identity()
        report["remote_before"] = remote([args.observation_python, "-I", "-S", "-B", "-c", REMOTE_PREREQUISITES],
            wire({"source": str(args.worker_source), "revision": args.worker_revision, "root": str(args.remote_root)}))
        gate.distinct_hosts(report["controller_identity"], report["remote_before"]["identity"], policy.stdout.decode())
        for release in ("a", "b"):
            worker = configs[release]["hia_worker"]
            require(worker["working_directory"] == str(args.worker_source), "actual Worker source locator differs")
            raw = read_remote({"subject": {"path": worker["worker_release_manifest"], "limit": 1 << 20},
                               "ledger": {"path": worker["worker_release_ledger_config"], "limit": 65536},
                               "installation-receipt": {"path": str(getattr(args, "receipt_" + release)), "limit": 1 << 20}})
            subject = prep.parse_subject(raw["subject"], worker["worker_release_sha256"], worker)
            receipt = json.loads(raw["installation-receipt"])
            require(subject["installation_receipt"] == {"schema": "hepta.hia.native-worker-install.v1",
                        "bytes": len(raw["installation-receipt"]), "sha256": sha256(raw["installation-receipt"]).hexdigest()}
                    and receipt.get("schema") == "hepta.hia.native-worker-install.v1",
                    "subject lacks the exact original real Worker installation receipt")
            require(all(worker.get(name) == value for name, value in subject["profile_overrides"].items()),
                    "gate requires the explicit selected profile, not placeholder installation pins")
            ledger = json.loads(raw["ledger"])
            require(wire(ledger) + b"\n" == raw["ledger"] and sha256(raw["ledger"]).hexdigest() == worker["worker_release_ledger_sha256"]
                    and ledger["subject"] == {"path": worker["worker_release_manifest"], "sha256": worker["worker_release_sha256"]}
                    and ledger["authority_sha256"] == sha256(wire(prep.authority(configs[release]))).hexdigest()
                    and Path(ledger["journal_root"]).is_relative_to(args.remote_root),
                    "prepared native ledger differs from its exact subject and private authority")
            captures[release] = raw
            for name, data in raw.items():
                write_new(output / (release + "-" + name + ".json"), data)
        subjects = {name: json.loads(rows["subject"]) for name, rows in captures.items()}
        require(json.loads(captures["a"]["ledger"])["journal_root"] != json.loads(captures["b"]["ledger"])["journal_root"],
                "distinct real release subjects need separate original ledgers")
        report["selection_difference"] = {"different_collection": subjects["a"]["collection"] != subjects["b"]["collection"],
            "different_worker_identity": subjects["a"]["identity"] != subjects["b"]["identity"],
            "different_installation_root": subjects["a"]["worker"]["installation_root"] != subjects["b"]["worker"]["installation_root"]}
        require(any(report["selection_difference"].values()), "selection does not change a real installation identity")
        require(not any(name == "tools" or name.startswith("tools.")
                        or name == "hepta" or name.startswith("hepta.") for name in sys.modules),
                "project modules were loaded before their selected source binding")
        sys.path.insert(0, str(hepta))
        from tools.hia_agent_native_transport import MCPStdio
        from tools.hia_agent_native_qualification import ToolClient, Session, scripted_loop, campaign_binding
        from jsonschema import Draft202012Validator
        require(Draft202012Validator is not None, "original schema validator is unavailable")
        loaded_before = loaded_client_sources(hepta, core_sources)
        report["loaded_project_sources_before"] = loaded_before
        campaign = campaign_binding(args.campaign)
        report["campaign"] = campaign
        report["original_calls"] = calls_by_release

        def client(release, phase):
            count = 0
            def application_call(tool, fields):
                nonlocal count
                count += 1
                require(count <= MAX_CALLS_PER_SCENE
                        and loaded_client_sources(hepta, core_sources) == loaded_before,
                        "scene call bound or loaded source closure changed")
                previous_timeout = transport.timeout
                transport.timeout = time_left(180)
                try:
                    response = transport.call(tool, fields)
                    time_left(180)
                    require(loaded_client_sources(hepta, core_sources) == loaded_before,
                            "project source changed during the original application call")
                    return response
                finally:
                    transport.timeout = previous_timeout
            return ToolClient(application_call, catalog_path=output / "selected-catalog.json",
                journal=lambda row: event({"selected_release": release, "lifecycle_phase": phase, **row}))

        def complete_scene(release, session, source_format):
            require(all(session.manifest["installation"].get(name) == value
                        for name, value in subjects[release]["identity"].items()),
                    "discovery differs from the actual installed release")
            result = scripted_loop(session, target_slot=campaign["target_slot"] + "/" + release,
                                   source_format=source_format)
            require(result["stale_adoption"]["status"] == "rejected"
                    and result["evaluation"]["planned_workload_complete"] is True
                    and result["evaluation"]["outcome"] == "improved",
                    "the unchanged complete business loop did not reach its original assertions")
            matches = [row for row in session.client.records if row["tool"] == "hia_adopt"
                       and same(row["response"], result["stale_adoption"])]
            require(len(matches) == 1 and type(matches[0]["arguments"].get("request_key")) is str,
                    "complete original stale-adopt rejection/key is missing")
            original_call_owners(session.client.records, configs[release]["hia_worker"])
            report.setdefault("scenes", {})[release] = result
            return result

        transport = opened("a")
        expected = {row["name"]: row for row in json.loads(catalog_raw)["tools"]}
        actual = {row["name"]: row for row in transport.list_tools() if row["name"].startswith("hia_")}
        time_left(180)
        require(set(actual) == set(expected) and all(all(wire(actual[name][key]) == wire(expected[name][key])
                for key in ("description", "inputSchema", "outputSchema")) for name in expected),
                "actual compiled dedicated catalog differs")
        require(not owners(), "private controller already contains Worker jobs")
        first = client("a", "original")
        calls_by_release["a"] = first.records
        first_session = Session(first, prefix=campaign["request_prefix"] + "/a")
        complete_scene("a", first_session, "core-json")
        calls_by_release["a"] = copy.deepcopy(first.records)
        jobs_a = owners()
        report.setdefault("original_owner_keys", {})["a"] = scene_inventory(jobs_a, "a")
        snapshot(jobs_a, "a", "a-original")
        close()
        transport = opened("a")
        replay = client("a", "same-release-restart")
        replay_originals(replay, calls_by_release["a"])
        require(set(owners()) == set(jobs_a), "same-release restart launched a replacement Worker")
        snapshot(jobs_a, "a", "a-restarted")
        close()
        transport = opened("b")
        upgrade = client("a", "original-keys-under-b")
        # Read-only requests without an explicit key are profile-bound. They
        # are recovered above under A and below by their original native job;
        # never relabel their body as a B request or invent a new old key.
        replay_originals(upgrade, keyed_originals(calls_by_release["a"]))
        require(set(owners()) == set(jobs_a), "old-key observation under B launched a new Worker")
        snapshot(jobs_a, "a", "a-frozen-under-b")
        second = client("b", "original")
        calls_by_release["b"] = second.records
        second_session = Session(second, prefix=campaign["request_prefix"] + "/b")
        complete_scene("b", second_session, "hia-asm.v2")
        calls_by_release["b"] = copy.deepcopy(second.records)
        all_jobs = owners()
        jobs_b = {key: value for key, value in all_jobs.items() if key not in jobs_a}
        require(set(all_jobs) == set(jobs_a) | set(jobs_b),
                "new selection replaced an original native job")
        report["original_owner_keys"]["b"] = scene_inventory(jobs_b, "b")
        snapshot(jobs_b, "b", "b-original")
        close()
        transport = opened("b")
        replay = client("b", "final-restart")
        replay_originals(replay, calls_by_release["b"])
        replay = client("a", "final-original-keys")
        replay_originals(replay, keyed_originals(calls_by_release["a"]))
        require(set(owners()) == set(all_jobs), "final restart allocated a replacement Worker")
        final_a = snapshot(jobs_a, "a", "a-final")
        final_b = snapshot(jobs_b, "b", "b-final")
        report["original_calls"] = calls_by_release
        report["checks"] = {"distinct_machines": True, "exact_current_compiled_catalog": True,
            "real_selected_native_entry": True, "original_jobs_only": True,
            "both_unchanged_scripted_loops_completed": True,
            "original_stale_adopt_refusals_preserved": True,
            "all_original_jobs_have_connected_stop_and_release_receipts": True,
            "all_original_responses_bound_to_successful_native_terminals": True,
            "restart_preserves_original_owner_and_complete_logs": True,
            "upgrade_observes_old_frozen_mutation_before_new_selection": True,
            "both_real_subjects_created_their_own_frozen_owners": True,
            "all_original_terminal_leases_consumed": all(final_a.values()) and all(final_b.values())}
        require(report["checks"]["all_original_terminal_leases_consumed"],
                "business responses passed but at least one original lease remains unconfirmed")
        report["status"] = "PASSED"
    except BaseException as error:
        report.update(status="INCOMPLETE", error_type=type(error).__name__, error=str(error), traceback=traceback.format_exc())
    finally:
        report["closure"] = []
        try:
            close()
        except BaseException as error:
            report["closure"].append({"domain": "original_mcp_close",
                "error_type": type(error).__name__, "error": str(error)})
        try:
            report["runtime_source_after"] = source_bundle(runtime_source, args.runtime_revision, BOUND_RUNTIME_SOURCES)
            report["core_source_after"] = source_bundle(hepta, args.hepta_revision, BOUND_CORE_SOURCES)
            report["binary_after"] = binary_pin(args.runtime.absolute(), args.runtime_sha256)
            require(report["runtime_source_after"] == runtime_sources
                    and report["core_source_after"] == core_sources
                    and report["binary_after"] == runtime_binary
                    and source_bytes(Path(__file__).absolute(), 256 << 10) == (self_raw, self_pin)
                    and source_bytes(args.catalog.absolute(), 4 << 20) == (catalog_raw, catalog_pin)
                    and all(source_bytes(path.absolute(), 1 << 20) == (inputs[name], config_pins[name])
                            for name, path in (("a", args.config_a), ("b", args.config_b))),
                    "complete source/binary/configuration changed during business")
            if loaded_before is not None:
                report["loaded_project_sources_after"] = loaded_client_sources(hepta, core_sources)
                require(report["loaded_project_sources_after"] == loaded_before,
                        "loaded project module closure changed")
        except BaseException as error:
            report["closure"].append({"domain": "controller_source_inputs",
                "error_type": type(error).__name__, "error": str(error)})
        try:
            if "remote_before" in report:
                observed = remote([args.observation_python, "-I", "-S", "-B", "-c", REMOTE_SOURCE_FINAL],
                    wire({"source": str(args.worker_source), "revision": args.worker_revision}))
                report["remote_after"] = observed
                require(observed == report["remote_before"], "actual Worker source/host identity changed")
            for release, before in captures.items():
                worker = configs[release]["hia_worker"]
                after = read_remote({
                    "subject": {"path": worker["worker_release_manifest"], "limit": 1 << 20},
                    "ledger": {"path": worker["worker_release_ledger_config"], "limit": 65536},
                    "installation-receipt": {"path": str(getattr(args, "receipt_" + release)), "limit": 1 << 20}})
                require(after == before, "actual subject/ledger configuration/installation receipt changed")
        except BaseException as error:
            report["closure"].append({"domain": "worker_source_installed_inputs",
                "error_type": type(error).__name__, "error": str(error)})
        if report["closure"]:
            report["status"] = "INCOMPLETE"
        finished = time.monotonic_ns()
        report["finished_monotonic_ns"] = str(finished)
        if finished >= _DEADLINE_NS:
            report.update(status="INCOMPLETE", outer_deadline_expired=True)
        journal.close()
        write_new(output / "report.json", wire(report) + b"\n")
    final_ns = time.monotonic_ns()
    passed = report["status"] == "PASSED" and final_ns < _DEADLINE_NS
    final = {"schema": SCHEMA + ".final", "status": "PASSED" if passed else "INCOMPLETE",
        "report_sha256": sha256((output / "report.json").read_bytes()).hexdigest(),
        "deadline_ns": str(_DEADLINE_NS), "final_monotonic_ns": str(final_ns),
        "actual_process_rc_zero_also_required": True,
        "checks": report["checks"], "closure": report["closure"]}
    write_new(output / "FINAL.json", wire(final) + b"\n")
    returned = time.monotonic_ns()
    passed = passed and returned < _DEADLINE_NS
    print(json.dumps({"status": "PASSED" if passed else "INCOMPLETE",
        "report": str(output / "report.json"), "final": str(output / "FINAL.json"),
        "returned_monotonic_ns": str(returned), "deadline_ns": str(_DEADLINE_NS)}, sort_keys=True))
    return 0 if passed and time.monotonic_ns() < _DEADLINE_NS else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("runtime", "hepta", "catalog", "config-a", "config-b", "output", "remote-root", "worker-source",
                 "receipt-a", "receipt-b", "runtime-source"):
        parser.add_argument("--" + name, required=True, type=Path)
    for name in ("runtime-sha256", "runtime-revision", "hepta-revision", "catalog-sha256",
                 "worker-revision", "observation-python", "campaign"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--profile", required=True, choices=(CONNECTED_PROFILE,))
    parser.add_argument("--deadline-ns", required=True, type=int)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
