#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Separate an actual controller capture from the original remote source check.

The original hia_candidate_preflight.py is loaded from the selected exact Git
revision. Capture never opens the remote producer manifests or interpreter.
Join runs that original verifier at its original source roots and independently
checks all original MCP resource pages. Neither role approves an installation,
attests a native build, or attests its own outer process-owner terminal record.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import re
import select
import stat
import subprocess
import sys
import time

CAPTURE_SCHEMA = "hepta.hia.cross-host-controller-capture.v1"
JOIN_SCHEMA = "hepta.hia.cross-host-source-observation.v1"
ORIGINAL = "tools/hia_candidate_preflight.py"
POLICY = "deploy/mac_runtime_upgrade_policy.py"
FILES = frozenset({"native-tools.json", "worker-manifest.json",
                   "stdio-transcript.json", "discovery-resources.json"})
HASH = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
INPUT_LIMIT = 8 * 1024 * 1024
CAPTURE_LIMIT = 16 * 1024 * 1024
EOF_SECONDS = 10
CAPTURE_FIELDS = frozenset({"schema", "status", "candidate_sha256", "configuration_sha256",
    "source_pair_sha256", "full_contract_file_sha256", "local_identity", "remote_source",
    "original_preflight_sha256", "transport_sha256", "observer_sha256", "runtime_binary", "platform",
    "limits", "requires_remote_join", "remote_source_verified", "source_qualified",
    "binary_build_provenance_attested", "outer_owner_terminal_attested", "production_deployed",
    "controller_process", "checks", "close", "entrypoint_observed",
    "local_source_config_binary_unchanged", "captures"})
JOIN_FIELDS = frozenset({"schema", "status", "candidate_sha256", "configuration_sha256",
    "source_pair_sha256", "source_pair", "full_contract_file_sha256", "capture_sha256", "captures",
    "runtime_binary", "controller_process", "controller_platform", "controller_local_identity",
    "remote_source", "checks", "resources", "limits", "close", "observer_sha256",
    "original_preflight_sha256", "runtime_replay_policy_sha256", "original_verify_sha256",
    "original_verify_scope", "original_verify_argv", "original_verify_stdout_sha256",
    "remote_source_verified_before_and_after", "controller_entrypoint_observed",
    "binary_build_provenance_attested", "outer_owner_terminal_attested", "installation_approved",
    "production_deployed"})
BINARY_FIELDS = frozenset({"path", "sha256", "bytes", "mode", "uid", "device", "inode",
                           "mtime_ns", "ctime_ns", "link_count"})


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def wire(value):
    return canonical(value) + b"\n"


def absolute(value):
    path = Path(value)
    require(path.is_absolute() and ".." not in path.parts
            and not any(ord(c) < 32 for c in str(path)), "normal absolute path required")
    return path


def decode(raw, limit=INPUT_LIMIT):
    require(len(raw) <= limit, "bounded JSON input required")
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    def invalid(_value):
        raise ValueError("nonfinite JSON number")
    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)
    canonical(value)
    return value


def bootstrap(path, limit=INPUT_LIMIT):
    """The original bounded bootstrap rules, before loading pinned helpers."""
    path = absolute(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_size <= limit and before.st_uid in (0, os.getuid())
                and not before.st_mode & 0o022, "trusted bounded ordinary file required")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
        fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_mtime_ns", "st_ctime_ns", "st_nlink")
        require(len(raw) == before.st_size
                and all(getattr(before, key) == getattr(after, key) for key in fields),
                "input changed during snapshot")
    return raw, {"path": str(path), "sha256": digest(raw), "bytes": len(raw),
                 "mode": stat.S_IMODE(before.st_mode), "uid": before.st_uid, "device": before.st_dev,
                 "inode": before.st_ino, "mtime_ns": before.st_mtime_ns,
                 "ctime_ns": before.st_ctime_ns, "link_count": before.st_nlink}


def pinned(path, expected, limit=INPUT_LIMIT):
    require(type(expected) is str and HASH.fullmatch(expected), "exact SHA256 required")
    raw, metadata = bootstrap(path, limit)
    require(metadata["sha256"] == expected, "input SHA256 differs")
    return raw, metadata


def git(root, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(absolute(root)), *args],
                                   env=env, timeout=30).decode().strip()


def exact_module(path, name, root, revision, relative, expected=None):
    raw, metadata = bootstrap(path)
    require(expected is None or metadata["sha256"] == expected, "original helper SHA256 differs")
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == git(root, "rev-parse", revision + ":" + relative),
            "helper bytes differ from the selected Git commit")
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, "selected helper is unavailable")
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module, metadata


def load_original(candidate_path, candidate_sha, hepta_root, runtime_root):
    raw, _ = pinned(candidate_path, candidate_sha)
    candidate = decode(raw)
    pair = candidate.get("source_pair")
    require(type(pair) is dict and set(pair) == {"hepta_commit", "runtime_commit", "installation"}
            and all(type(pair[key]) is str and COMMIT.fullmatch(pair[key])
                    for key in ("hepta_commit", "runtime_commit")), "exact source pair required")
    require(candidate.get("source_pair_sha256") == digest(canonical(pair)), "source pair digest differs")
    require(candidate.get("source_qualified") is True and candidate.get("worker_matches_commit") is True,
            "original source-qualified candidate required")
    hepta_root, runtime_root = absolute(hepta_root), absolute(runtime_root)
    require(git(hepta_root, "rev-parse", "HEAD") == pair["hepta_commit"], "local Hepta revision differs")
    require(git(hepta_root, "rev-parse", "--show-toplevel") == str(hepta_root), "exact local Hepta root required")
    require(not git(hepta_root, "status", "--porcelain=v1", "--untracked-files=all"), "local Hepta source is dirty")
    preflight, original = exact_module(hepta_root / ORIGINAL, "hia_original_cross_host_preflight",
                                      hepta_root, pair["hepta_commit"], ORIGINAL,
                                      candidate["preflight_tool_sha256"])
    preflight.configure_runtime(runtime_root, pair["runtime_commit"])
    require(candidate.get("schema") in {preflight.SCHEMA, preflight.SELECTED_SCHEMA, preflight.PIPELINE_SCHEMA},
            "unsupported original candidate schema")
    for name in ("hepta", "runtime"):
        identity = candidate["source"][name]
        require(type(identity) is dict and set(identity) == {"root", "commit", "clean", "changes"}
                and identity["commit"] == pair[name + "_commit"]
                and identity["clean"] is True and identity["changes"] == [], "unclean original source identity")
        absolute(identity["root"])
    preflight.validate_pins(pair["installation"], selection=preflight.candidate_selection(candidate))
    # Once helpers are pinned, re-read the original inputs through their normal
    # descriptor-relative snapshot policy as well.
    preflight.read_pinned(candidate_path, candidate_sha, "original candidate")
    preflight.read_pinned(hepta_root / ORIGINAL, original["sha256"], "original preflight helper")
    return preflight, candidate, original


def local_capture_identity(preflight, candidate, hepta_root, runtime_root, config_path):
    pair = candidate["source_pair"]
    selection = preflight.candidate_selection(candidate)
    pins = pair["installation"]
    local = {name: preflight.source_identity(root, pair[name + "_commit"])
             for name, root in (("hepta", hepta_root), ("runtime", runtime_root))}
    for name, root in (("hepta", hepta_root), ("runtime", runtime_root)):
        local[name]["tree"] = git(root, "rev-parse", "HEAD^{tree}")
    config, _ = preflight.read_json(config_path, "original pinned configuration", candidate["configuration_sha256"])
    profile = preflight.validate_config(config, pins)
    require(digest(canonical(profile)) == candidate["worker_profile_sha256"]
            and preflight.profile_selection(profile) == selection,
            "original worker profile or selection differs")
    require(profile["working_directory"] == candidate["source"]["hepta"]["root"], "remote worker root differs")
    entries = preflight.worker_inventory(hepta_root)
    require(entries == candidate["worker_source_files"] and digest(canonical(entries)) == pins["worker_sha256"]
            and preflight.worker_matches_commit(hepta_root, pair["hepta_commit"], entries),
            "local mirror differs from original worker inventory")
    if "complete_pipeline_source_profile" in selection:
        preflight.require_uncached_worker_source(hepta_root, pipeline=True)
        launcher, _ = preflight.read_pinned(hepta_root / preflight.PIPELINE_LAUNCHER,
            candidate["pipeline_launcher_sha256"], "local original pipeline launcher")
        require(preflight.blob_sha(launcher) == git(hepta_root, "rev-parse",
                pair["hepta_commit"] + ":" + preflight.PIPELINE_LAUNCHER), "local launcher Git identity differs")
    catalog, _ = preflight.snapshot(runtime_root / "src/mcp/hia_tool_catalog.json", "local runtime catalog")
    require(digest(catalog) == pins["catalog_sha256"] and preflight.blob_sha(catalog) ==
            git(runtime_root, "rev-parse", pair["runtime_commit"] + ":src/mcp/hia_tool_catalog.json"),
            "local runtime catalog differs")
    transport, _ = preflight.read_pinned(hepta_root / preflight.TRANSPORT, candidate["transport_sha256"],
                                        "local original transport")
    require(preflight.blob_sha(transport) == git(hepta_root, "rev-parse",
            pair["hepta_commit"] + ":" + preflight.TRANSPORT), "local transport Git identity differs")
    preflight.read_pinned(hepta_root / ORIGINAL, candidate["preflight_tool_sha256"], "original preflight after inventory")
    # This deliberately does not call installed_pins/validate_selected_manifests
    # and never treats the remote interpreter or manifest paths as local paths.
    return {"sources": local, "worker_inventory_sha256": digest(canonical(entries)),
            "configuration_sha256": candidate["configuration_sha256"],
            "worker_profile_sha256": candidate["worker_profile_sha256"],
            "transport_sha256": digest(transport)}, config, transport


def binary_identity(preflight, binary, expected):
    preflight.read_pinned(binary, expected, "controller binary", 512 * 1024 * 1024)
    _, metadata = pinned(binary, expected, 512 * 1024 * 1024)
    require(metadata["mode"] & 0o111, "executable controller binary required")
    return metadata


def limits(timeout):
    require(type(timeout) is int and 1 <= timeout <= 3600, "original MCP timeout range required")
    return {"mcp_request_seconds": timeout, "initial_eof_seconds": EOF_SECONDS,
            "resource_references": 64, "resource_pages": 512,
            "resource_page_bytes": 65536, "resource_total_bytes": 8 * 1024 * 1024}


def validate_capture_shape(observed):
    require(type(observed) is dict and set(observed) == CAPTURE_FIELDS, "closed successful capture fields required")
    binary = observed["runtime_binary"]
    require(type(binary) is dict and set(binary) == BINARY_FIELDS, "closed binary identity required")
    absolute(binary["path"])
    require(type(binary["sha256"]) is str and HASH.fullmatch(binary["sha256"])
            and all(type(binary[key]) is int and binary[key] >= 0
                    for key in BINARY_FIELDS - {"path", "sha256"})
            and binary["bytes"] > 0 and binary["mode"] & 0o111 and not binary["mode"] & 0o022
            and binary["mode"] <= 0o7777 and binary["link_count"] == 1, "invalid binary metadata")
    identity = observed["local_identity"]
    require(type(identity) is dict and set(identity) == {"sources", "worker_inventory_sha256",
            "configuration_sha256", "worker_profile_sha256", "transport_sha256"}
            and type(identity["sources"]) is dict and set(identity["sources"]) == {"hepta", "runtime"},
            "closed observer source identity required")
    for source in identity["sources"].values():
        require(type(source) is dict and set(source) == {"root", "commit", "tree", "clean", "changes"}
                and source["clean"] is True and source["changes"] == []
                and all(type(source[k]) is str and COMMIT.fullmatch(source[k]) for k in ("commit", "tree")),
                "exact clean local mirror required")
        absolute(source["root"])
    process = observed["controller_process"]
    require(type(process) is dict and set(process) == {"argv", "cwd", "pid"}
            and type(process["pid"]) is int and process["pid"] > 0
            and type(process["argv"]) is list and len(process["argv"]) == 4
            and process["argv"][:3] == [binary["path"], "mcp", "--runtime-config"]
            and process["cwd"] == identity["sources"]["runtime"]["root"], "actual controller invocation differs")
    absolute(process["argv"][3])
    platform_value = observed["platform"]
    require(type(platform_value) is dict and set(platform_value) == {"system", "machine"}
            and all(type(v) is str and 0 < len(v) <= 128 for v in platform_value.values()),
            "actual controller platform required")
    require(type(observed["captures"]) is dict and set(observed["captures"]) == FILES
            and all(type(v) is str and HASH.fullmatch(v) for v in observed["captures"].values()),
            "closed four-file capture required")


def close_original(client):
    """Observe the original close, including its first 10-second normal wait.

    No retry budget is added: the original transport performs its own existing
    terminate/kill cleanup if that first wait expires. Any such cleanup refuses
    a successful capture even if a signal handler later returns zero.
    """
    process, original_wait = client.process, client.process.wait
    result = {"initial_budget_seconds": EOF_SECONDS, "waits": [], "stdout_eof": False,
              "unconsumed_non_whitespace_bytes": None, "normal_exit": False}
    def observed_wait(*args, **kwargs):
        started = time.monotonic()
        row = {"timeout_seconds": kwargs.get("timeout"), "timed_out": False}
        result["waits"].append(row)
        try:
            code = original_wait(*args, **kwargs)
        except subprocess.TimeoutExpired:
            row.update(timed_out=True, duration_seconds=time.monotonic() - started)
            raise
        row.update(exit_code=code, duration_seconds=time.monotonic() - started)
        if len(result["waits"]) == 1:
            deadline = started + EOF_SECONDS
            tail = bytearray(client.pending_bytes)
            while time.monotonic() < deadline and len(tail) <= 4 * 1024 * 1024:
                ready, _, _ = select.select([process.stdout], [], [], max(0, deadline - time.monotonic()))
                if not ready:
                    break
                chunk = os.read(process.stdout.fileno(), 65536)
                if not chunk:
                    result["stdout_eof"] = True
                    break
                tail.extend(chunk)
            result.update(unconsumed_bytes=len(tail), unconsumed_sha256=digest(tail),
                          unconsumed_non_whitespace_bytes=len(tail.strip()),
                          normal_close_duration_seconds=time.monotonic() - started)
        return code
    process.wait = observed_wait
    try:
        client.close()
    finally:
        process.wait = original_wait
        for stream in (process.stdin, process.stdout, client.stderr_file):
            if stream is not None and not stream.closed:
                stream.close()
    result["normal_exit"] = (len(result["waits"]) == 1
        and result["waits"][0].get("timeout_seconds") == EOF_SECONDS
        and result["waits"][0].get("exit_code") == 0
        and not result["waits"][0]["timed_out"] and result["stdout_eof"]
        and result["unconsumed_non_whitespace_bytes"] == 0
        and result["normal_close_duration_seconds"] <= EOF_SECONDS)
    return result


class CaptureRejected(ValueError):
    def __init__(self, report):
        super().__init__(report["error"])
        self.report = report


def capture(*, hepta_root, runtime_root, candidate_path, candidate_sha, config_path,
            contract_path, contract_sha, binary, binary_sha, output, timeout=60):
    hepta_root, runtime_root = absolute(hepta_root), absolute(runtime_root)
    require(not os.path.lexists(absolute(output)), "new capture output directory required")
    preflight, candidate, _ = load_original(candidate_path, candidate_sha, hepta_root, runtime_root)
    before, _config, transport_raw = local_capture_identity(preflight, candidate, hepta_root, runtime_root, config_path)
    contract = preflight.ToolContract.load(contract_path, contract_sha)
    before_binary = binary_identity(preflight, binary, binary_sha)
    observer_raw, observer = preflight.snapshot(Path(__file__), "cross-host observer")
    bound_limits = limits(timeout)
    spec = importlib.util.spec_from_file_location("hia_cross_host_original_transport", hepta_root / preflight.TRANSPORT)
    transport = importlib.util.module_from_spec(spec)
    exec(compile(transport_raw, str(hepta_root / preflight.TRANSPORT), "exec"), transport.__dict__)
    report = {"schema": CAPTURE_SCHEMA, "status": "capturing", "candidate_sha256": candidate_sha,
              "configuration_sha256": candidate["configuration_sha256"],
              "source_pair_sha256": candidate["source_pair_sha256"],
              "full_contract_file_sha256": contract_sha, "local_identity": before,
              "remote_source": copy.deepcopy(candidate["source"]),
              "original_preflight_sha256": candidate["preflight_tool_sha256"],
              "transport_sha256": candidate["transport_sha256"], "observer_sha256": digest(observer_raw),
              "runtime_binary": before_binary, "platform": {"system": platform.system(), "machine": platform.machine()},
              "limits": bound_limits, "requires_remote_join": True, "remote_source_verified": False,
              "source_qualified": False, "binary_build_provenance_attested": False,
              "outer_owner_terminal_attested": False, "production_deployed": False}
    files, client, error = {}, None, None
    try:
        client = transport.MCPStdio([str(binary), "mcp", "--runtime-config", str(config_path)],
                                    cwd=runtime_root, timeout=timeout)
        report["controller_process"] = {"argv": [str(binary), "mcp", "--runtime-config", str(config_path)],
                                        "cwd": str(runtime_root), "pid": client.process.pid}
        tools = {"tools": client.list_tools()}
        contract.verify(preflight.complete_tools(tools))
        args = {"section": "manifest"}
        described = client.call("hia_describe", args)
        if described.get("status") != "completed":
            raise preflight.IncompleteProbe("hia_describe", args, described)
        pins = candidate["source_pair"]["installation"]
        require(described["result"].get("catalog_sha256") == pins["catalog_sha256"], "live catalog differs")
        ref = described["result"]["manifest"]
        args = {"catalog_sha256": pins["catalog_sha256"], "artifact": ref, "max_bytes": 65536}
        read = client.call("hia_read", args)
        if read.get("status") != "completed":
            raise preflight.IncompleteProbe("hia_read", args, read)
        page = read["result"]
        require(page.get("artifact") == ref and page.get("encoding") == "utf8"
                and type(page.get("content")) is str and "next_cursor" in page
                and page["next_cursor"] is None, "incomplete original manifest read")
        raw = page["content"].encode()
        require(digest(raw) == ref["sha256"], "manifest bytes differ")
        manifest = preflight.decode(raw)
        require(manifest.get("schema") == "hepta.hia.agent.manifest.v1", "unsupported live manifest")
        worker = preflight.validate_pins(manifest.get("installation"), selection=preflight.candidate_selection(candidate))
        checks = preflight.verify_captures(candidate, tools, worker, contract)
        resources = preflight.discovery_resources(client, manifest, pins["catalog_sha256"])
        resources.update(manifest=copy.deepcopy(ref), manifest_sha256=digest(raw))
        files.update({"native-tools.json": preflight.json_bytes(tools),
                      "worker-manifest.json": preflight.json_bytes(worker),
                      "discovery-resources.json": preflight.json_bytes(resources)})
        report["checks"] = checks
    except Exception as exc:
        error = exc
    finally:
        if client is not None:
            files["stdio-transcript.json"] = preflight.json_bytes(client.protocol_records)
            try:
                report["close"] = close_original(client)
            except Exception as exc:
                if error is None:
                    error = exc
    if error is None:
        try:
            require(report["close"]["normal_exit"], "original normal EOF budget or exit failed")
            after, _config, _transport = local_capture_identity(preflight, candidate, hepta_root, runtime_root, config_path)
            require(after == before and binary_identity(preflight, binary, binary_sha) == before_binary,
                    "local source, config, or binary changed during capture")
            preflight.read_pinned(candidate_path, candidate_sha, "original candidate after capture")
            preflight.read_pinned(contract_path, contract_sha, "whole contract after capture")
            preflight.read_pinned(Path(__file__), digest(observer_raw), "observer after capture")
            require(set(files) == FILES and all(len(raw) <= CAPTURE_LIMIT for raw in files.values()),
                    "complete bounded original capture set required")
            report.update(status="captured", entrypoint_observed=True,
                          local_source_config_binary_unchanged=True)
        except Exception as exc:
            error = exc
    report["captures"] = {name: digest(raw) for name, raw in files.items()}
    if error is not None:
        report.update(status="incomplete" if isinstance(error, preflight.IncompleteProbe) else "rejected",
                      error_type=type(error).__name__, error=str(error)[:4096], entrypoint_observed=False)
        if isinstance(error, preflight.IncompleteProbe):
            report["recovery"] = copy.deepcopy(error.recovery)
    else:
        validate_capture_shape(report)
    files["capture.json"] = preflight.json_bytes(report)
    preflight.publish(output, files)
    if error is not None:
        raise CaptureRejected(report)
    return report


def replay_original_pages(preflight, policy, candidate, contract, captured):
    tools = preflight.complete_tools(captured["native-tools.json"])
    contract.verify(tools)
    transcript = captured["stdio-transcript.json"]
    original_tools = policy.original_native_tools(transcript)
    contract.verify(original_tools)
    require(canonical(original_tools) == canonical(tools), "tools capture differs from original transcript")
    pins = candidate["source_pair"]["installation"]
    require(captured["worker-manifest.json"] == pins, "captured installation differs")
    resources = captured["discovery-resources.json"]
    manifest = policy.original_manifest_and_pages(transcript, resources, pins)
    policy.discovery(resources, pins, manifest)
    allowed = {canonical({"catalog_sha256": pins["catalog_sha256"],
                          "artifact": resources["manifest"], "max_bytes": 65536})}
    for row in resources["resources"]:
        allowed.update(canonical(page["arguments"]) for page in row["pages"])
    for record in transcript:
        request = record["request"]
        method = request.get("method")
        require(method in {"initialize", "tools/list", "tools/call"}, "unexpected MCP method in capture")
        if method == "tools/call":
            params = request["params"]
            require((params.get("name") == "hia_describe" and params.get("arguments") == {"section": "manifest"})
                    or (params.get("name") == "hia_read" and canonical(params.get("arguments")) in allowed),
                    "capture contains a call outside original bounded discovery")
    return {"resource_count": resources["resource_count"], "reference_count": resources["reference_count"],
            "total_pages": resources["total_pages"], "total_bytes": resources["total_bytes"]}


def join(*, hepta_root, runtime_root, candidate_path, candidate_sha, config_path,
         contract_path, contract_sha, capture_directory, capture_sha, binary_sha, output):
    hepta_root, runtime_root = absolute(hepta_root), absolute(runtime_root)
    preflight, initial, _ = load_original(candidate_path, candidate_sha, hepta_root, runtime_root)
    require(str(hepta_root) == initial["source"]["hepta"]["root"], "join requires the original remote Hepta root")
    require(not os.path.lexists(absolute(output)), "new join output directory required")
    candidate, _, _ = preflight.load_candidate(candidate_path, candidate_sha, config_path)
    require(candidate == initial, "candidate changed before remote verification")
    capture_directory, output = absolute(capture_directory), absolute(output)
    observed, capture_meta = preflight.read_json(capture_directory / "capture.json", "controller capture", capture_sha)
    validate_capture_shape(observed)
    require(observed.get("schema") == CAPTURE_SCHEMA and observed.get("status") == "captured"
            and observed.get("requires_remote_join") is True and observed.get("remote_source_verified") is False
            and observed.get("source_qualified") is False and observed.get("entrypoint_observed") is True
            and observed.get("production_deployed") is False
            and observed.get("binary_build_provenance_attested") is False
            and observed.get("outer_owner_terminal_attested") is False
            and observed.get("local_source_config_binary_unchanged") is True,
            "complete controller-only capture required")
    self_raw, _ = preflight.snapshot(Path(__file__), "cross-host join observer")
    for key, expected in {"candidate_sha256": candidate_sha,
            "configuration_sha256": candidate["configuration_sha256"],
            "source_pair_sha256": candidate["source_pair_sha256"],
            "full_contract_file_sha256": contract_sha, "observer_sha256": digest(self_raw),
            "original_preflight_sha256": candidate["preflight_tool_sha256"],
            "transport_sha256": candidate["transport_sha256"], "remote_source": candidate["source"]}.items():
        require(observed.get(key) == expected, "capture subject differs: " + key)
    require(type(binary_sha) is str and HASH.fullmatch(binary_sha)
            and observed["runtime_binary"]["sha256"] == binary_sha
            and type(observed["runtime_binary"]["mode"]) is int and observed["runtime_binary"]["mode"] & 0o111,
            "independently selected controller binary differs")
    require(observed["limits"] == limits(observed["limits"]["mcp_request_seconds"]), "original capture limits differ")
    closed = observed["close"]
    require(closed.get("normal_exit") is True and closed.get("stdout_eof") is True
            and closed.get("unconsumed_non_whitespace_bytes") == 0
            and closed.get("initial_budget_seconds") == EOF_SECONDS
            and len(closed.get("waits", [])) == 1
            and closed["waits"][0].get("timeout_seconds") == EOF_SECONDS
            and closed["waits"][0].get("exit_code") == 0
            and closed["waits"][0].get("timed_out") is False
            and type(closed.get("normal_close_duration_seconds")) in (int, float)
            and 0 <= closed["normal_close_duration_seconds"] <= EOF_SECONDS,
            "normal original EOF was not observed")
    local = observed["local_identity"]
    for name, root in (("hepta", hepta_root), ("runtime", runtime_root)):
        identity = local["sources"][name]
        absolute(identity["root"])
        require(identity["commit"] == candidate["source_pair"][name + "_commit"]
                and identity["tree"] == git(root, "rev-parse", "HEAD^{tree}")
                and identity["clean"] is True and identity["changes"] == [], "observer mirror source identity differs")
    require(local["worker_inventory_sha256"] == candidate["source_pair"]["installation"]["worker_sha256"]
            and local["configuration_sha256"] == candidate["configuration_sha256"]
            and local["worker_profile_sha256"] == candidate["worker_profile_sha256"]
            and local["transport_sha256"] == candidate["transport_sha256"], "observer mirror/profile binding differs")
    require(set(observed["captures"]) == FILES, "complete four-file capture required")
    captured, raw_files = {}, {}
    for name in sorted(FILES):
        raw, _ = preflight.read_pinned(capture_directory / name, observed["captures"][name],
                                      "original controller capture " + name, CAPTURE_LIMIT)
        captured[name], raw_files[name] = decode(raw, CAPTURE_LIMIT), raw
    contract = preflight.ToolContract.load(contract_path, contract_sha)
    policy, policy_meta = exact_module(runtime_root / POLICY, "hia_cross_host_runtime_policy", runtime_root,
                                      candidate["source_pair"]["runtime_commit"], POLICY)
    policy.P = preflight
    policy.C = sys.modules["mcp_tool_contract"]
    resources = replay_original_pages(preflight, policy, candidate, contract, captured)
    checks = preflight.verify_captures(candidate, captured["native-tools.json"], captured["worker-manifest.json"], contract)
    require(checks == observed.get("checks"), "controller capture checks differ")
    # Preserve the original verifier and its operator_supplied_captures origin.
    # Its output is a distinct sibling, never relabelled as an original probe.
    original_output = output.with_name(output.name + "-original-verify")
    arguments = ["verify", "--runtime-checkout", str(runtime_root), "--candidate", str(candidate_path),
                 "--candidate-sha256", candidate_sha, "--config", str(config_path),
                 "--full-contract", str(contract_path), "--full-contract-sha256", contract_sha,
                 "--native-tools", str(capture_directory / "native-tools.json"),
                 "--worker-manifest", str(capture_directory / "worker-manifest.json"),
                 "--output-directory", str(original_output)]
    original_stdout = io.StringIO()
    with contextlib.redirect_stdout(original_stdout):
        status = preflight.main(arguments)
    require(status == 0, "original remote capture verifier refused")
    original_raw, original_meta = preflight.snapshot(original_output / "preflight.json", "original verifier result")
    original = preflight.decode(original_raw)
    original_stdout_raw = original_stdout.getvalue().encode()
    require(preflight.decode(original_stdout_raw) == original, "original verifier stdout differs from its report")
    require(original.get("status") == "passed" and original.get("entrypoint_observed") is False
            and original["evidence"]["origin"] == "operator_supplied_captures", "original verification scope differs")
    require(preflight.load_candidate(candidate_path, candidate_sha, config_path)[0] == candidate,
            "remote source changed during join")
    preflight.read_pinned(capture_directory / "capture.json", capture_sha, "controller capture after join")
    for name, raw in raw_files.items():
        preflight.read_pinned(capture_directory / name, digest(raw), "capture after join " + name, CAPTURE_LIMIT)
    preflight.read_pinned(contract_path, contract_sha, "contract after join")
    preflight.read_pinned(runtime_root / POLICY, policy_meta["sha256"], "runtime replay policy after join")
    preflight.read_pinned(Path(__file__), digest(self_raw), "join observer after verification")
    report = {"schema": JOIN_SCHEMA, "status": "joined", "candidate_sha256": candidate_sha,
              "configuration_sha256": candidate["configuration_sha256"],
              "source_pair_sha256": candidate["source_pair_sha256"], "source_pair": candidate["source_pair"],
              "full_contract_file_sha256": contract_sha, "capture_sha256": capture_meta["sha256"],
              "captures": observed["captures"], "runtime_binary": observed["runtime_binary"],
              "controller_process": observed["controller_process"],
              "controller_platform": observed["platform"], "controller_local_identity": local,
              "remote_source": candidate["source"], "checks": checks, "resources": resources,
              "limits": observed["limits"], "close": closed, "observer_sha256": digest(self_raw),
              "original_preflight_sha256": candidate["preflight_tool_sha256"],
              "runtime_replay_policy_sha256": policy_meta["sha256"],
              "original_verify_sha256": original_meta["sha256"], "original_verify_scope": "operator_supplied_captures",
              "original_verify_argv": arguments, "original_verify_stdout_sha256": digest(original_stdout_raw),
              "remote_source_verified_before_and_after": True, "controller_entrypoint_observed": True,
              "binary_build_provenance_attested": False, "outer_owner_terminal_attested": False,
              "installation_approved": False, "production_deployed": False}
    require(set(report) == JOIN_FIELDS, "closed join fields required")
    preflight.publish(output, {"cross-host.json": preflight.json_bytes(report),
                               "original-verify.json": original_raw,
                               "original-verify-stdout.json": original_stdout_raw})
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("capture", "join"):
        item = sub.add_parser(command)
        item.add_argument("--hepta-checkout", type=Path, required=True)
        item.add_argument("--runtime-checkout", type=Path, required=True)
        item.add_argument("--candidate", type=Path, required=True)
        item.add_argument("--candidate-sha256", required=True)
        item.add_argument("--config", type=Path, required=True)
        item.add_argument("--full-contract", type=Path, required=True)
        item.add_argument("--full-contract-sha256", required=True)
        item.add_argument("--runtime-binary-sha256", required=True)
        item.add_argument("--output-directory", type=Path, required=True)
        if command == "capture":
            item.add_argument("--runtime-binary", type=Path, required=True)
            item.add_argument("--timeout-seconds", type=int, default=60, choices=range(1, 3601))
        else:
            item.add_argument("--capture-directory", type=Path, required=True)
            item.add_argument("--capture-sha256", required=True)
    args = parser.parse_args(argv)
    common = dict(hepta_root=args.hepta_checkout, runtime_root=args.runtime_checkout,
                  candidate_path=args.candidate, candidate_sha=args.candidate_sha256, config_path=args.config,
                  contract_path=args.full_contract, contract_sha=args.full_contract_sha256,
                  binary_sha=args.runtime_binary_sha256, output=args.output_directory)
    try:
        if args.command == "capture":
            result = capture(**common, binary=args.runtime_binary, timeout=args.timeout_seconds)
        else:
            result = join(**common, capture_directory=args.capture_directory, capture_sha=args.capture_sha256)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError, AssertionError,
            RuntimeError, SyntaxError, subprocess.SubprocessError) as exc:
        error = {"status": "rejected", "error_type": type(exc).__name__, "error": str(exc)[:4096],
                 "installation_approved": False, "production_deployed": False}
        if isinstance(exc, CaptureRejected):
            error["capture_status"] = exc.report["status"]
            if "recovery" in exc.report:
                error["recovery"] = exc.report["recovery"]
        print(json.dumps(error, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
