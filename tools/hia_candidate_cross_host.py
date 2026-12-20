#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Observe an explicit controller/worker source pair through ordinary MCP.

This separately versioned qualification implementation leaves v3's local-source
entry point unchanged. It prepares only a private config and observation bundle.
No service, production selector, host policy or old owner is modified.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import types

SCHEMA = "hepta.hia.unified-candidate.v4"
PREFLIGHT_SCHEMA = "hepta.hia.candidate-preflight.v4"
IMPLEMENTATION_SCHEMA = "hepta.hia.cross-host-preflight-implementation.v1"
SUPPORT_SHA256 = "9e505ef39697fb3f27e05e01e6f363a567c3f0bf90c363e3aaee771741ce709e"
EVIDENCE_SHA256 = "2160ac9fbb31a56cb9e3badc21d1d60ce98e95a200efc776fc53ae66f5af8846"
OWNER_OBSERVATION_SECONDS = 180
HERE = Path(__file__).resolve().parent


def require(value, message):
    if not value:
        raise ValueError(message)


def trusted_bytes(path, expected=None, limit=1024 * 1024):
    path = Path(path)
    require(path.is_absolute() and str(path) == str(path.resolve(strict=True)),
            "qualification implementation path is aliased")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.getuid()) and not before.st_mode & 0o022
                and before.st_size <= limit, "trusted bounded qualification source required")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    require(len(raw) == before.st_size and all(getattr(before, key) == getattr(after, key)
            for key in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns", "st_mode", "st_nlink")),
            "qualification implementation changed during read")
    if expected is not None:
        require(hashlib.sha256(raw).hexdigest() == expected, "qualification implementation SHA256 differs")
    return raw


def module(name, filename, expected):
    path = HERE / filename
    raw = trusted_bytes(path, expected)
    result = types.ModuleType(name)
    result.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), result.__dict__)
    return result, raw


def implementation():
    evidence, evidence_raw = module("hia_cross_host_evidence", "hia_worker_source_evidence.py", EVIDENCE_SHA256)
    observer, observer_raw = module("hia_fixed_worker_source_observer", "hia_worker_source_observer.py", evidence.OBSERVER_SHA256)
    support, support_raw = module("hia_original_local_preflight", "hia_candidate_preflight.py", SUPPORT_SHA256)
    own = trusted_bytes(Path(__file__).absolute())
    identities = {"schema": IMPLEMENTATION_SCHEMA, "files": {
        "hia_candidate_cross_host.py": evidence.sha(own), "hia_worker_source_observer.py": evidence.sha(observer_raw),
        "hia_worker_source_evidence.py": evidence.sha(evidence_raw), "hia_candidate_preflight.py": evidence.sha(support_raw)},
        "scope": "independently reviewed qualification implementation; separate from the Runtime/worker product source pair"}
    return evidence, observer, support, observer_raw, identities


class IncompleteSource(ValueError):
    def __init__(self, message, recovery):
        super().__init__(message)
        self.recovery = copy.deepcopy(recovery)


class PrivateEvidence:
    """Create-only retained records, including intent before each owner call."""
    def __init__(self, path, support, initial):
        self.path, self.support = Path(path), support
        support.publish(self.path, initial)
        parent, name = support.open_parent(self.path)
        try:
            self.fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
        finally:
            os.close(parent)
        self.identity = os.fstat(self.fd)

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def write(self, name, raw):
        require(re.fullmatch(r"[A-Za-z0-9_.-]+\.json", name) and type(raw) is bytes,
                "fixed private evidence filename required")
        parent, leaf = self.support.open_parent(self.path)
        try:
            linked = os.stat(leaf, dir_fd=parent, follow_symlinks=False)
        finally:
            os.close(parent)
        require((linked.st_dev, linked.st_ino) == (self.identity.st_dev, self.identity.st_ino),
                "private evidence directory changed")
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                     0o600, dir_fd=self.fd)
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(self.fd)
        return self.path / name


def owner_observation(client, binding, payload, evidence, retained):
    """One start, original status/read only, and one fixed observation deadline."""
    request = evidence.process_request(binding, payload)
    prefix = "source-" + binding["phase"]
    record = {"schema": evidence.SCHEMA, "request": request, "request_digest": evidence.request_digest(request),
              "start": None, "statuses": [], "terminal_before": None, "pages": [], "terminal_after": None,
              "stdout_sha256": None, "stderr_sha256": None}
    recovery = {"host": request["host"], "job_id": None, "idempotency_key": request["idempotency_key"],
                "request_digest": record["request_digest"], "phase": binding["phase"],
                "retry_action": "observe_original_only", "replacement_launch_authorized": False}
    deadline = time.monotonic() + OWNER_OBSERVATION_SECONDS
    counter = 0
    def call(tool, arguments):
        nonlocal counter
        require(time.monotonic() < deadline, "original source observation deadline expired")
        counter += 1
        name = prefix + "-" + format(counter, "03d") + "-" + tool
        intent = {"tool": tool, "arguments": arguments, "recovery": recovery}
        pending = retained.write(name + "-intent.json", evidence.canonical(intent) + b"\n")
        recovery["last_intent"] = str(pending)
        start = len(client.protocol_records)
        try:
            client.rpc("tools/call", {"name": tool, "arguments": arguments}, deadline=deadline)
        except BaseException as error:
            original = copy.deepcopy(client.protocol_records[start:])
            retained.write(name + "-incomplete.json", evidence.canonical({"records": original,
                           "error_type": type(error).__name__, "outcome": "unknown", "recovery": recovery}) + b"\n")
            raise IncompleteSource("original source owner observation incomplete; no launch is replayed", recovery) from error
        original = copy.deepcopy(client.protocol_records[start:])
        retained.write(name + "-records.json", evidence.canonical(original) + b"\n")
        require(len(original) == 1, "source owner RPC returned additional unmatched records")
        result = evidence.rpc_result(original[0], tool, arguments)
        return original[0], result
    try:
        record["start"], started = call("process_start", request)
        job = started.get("job", {})
        require(type(job) is dict and type(job.get("id")) is str and job.get("host") == request["host"]
                and job.get("request_digest") == record["request_digest"], "original source owner binding differs")
        recovery["job_id"] = job["id"]
        require(started.get("reused") is False and job.get("launch_state") == "launched"
                and started.get("launch", {}).get("backend") == "systemd" and started["launch"].get("ok") is True,
                "fresh resource-limited original source launch is not confirmed")
        reference = {"host": request["host"], "job_id": job["id"]}
        for _ in range(evidence.MAX_STATUS):
            status_record, status = call("process_status", reference)
            if status.get("state") == "succeeded":
                first = evidence.terminal(status, job["id"])
                record["terminal_before"] = status_record
                break
            record["statuses"].append(status_record)
            require(status.get("job_id") == job["id"] and status.get("audit_recorded") is True
                    and status.get("state") in ("running", "starting", "pending"),
                    "original source owner is failed or unknown; observe this identity only")
            require(len(record["statuses"]) < evidence.MAX_STATUS, "original status observation bound exceeded")
            wait_record, waited = call("process_wait", {**reference, "timeout_seconds": 10})
            record["statuses"].append(wait_record)
            require(waited.get("job_id") == job["id"] and waited.get("audit_recorded") is True
                    and waited.get("state") in ("running", "starting", "pending", "succeeded"),
                    "original source wait is failed or unknown; observe this identity only")
            if waited["state"] == "succeeded":
                evidence.terminal(waited, job["id"])
        else:
            raise IncompleteSource("original source owner remains nonterminal", recovery)
        sizes = {name: first["log_bytes"][name]["stored"] for name in ("stdout", "stderr")}
        offsets, chunks = {"stdout": 0, "stderr": 0}, {"stdout": [], "stderr": []}
        for _ in range(evidence.MAX_PAGES):
            args = {**reference, "stdout_offset": offsets["stdout"], "stderr_offset": offsets["stderr"], "limit": evidence.PAGE_BYTES}
            page_record, row = call("process_read", args)
            record["pages"].append(page_record)
            require(row.get("job_id") == job["id"], "original source byte page changed owner")
            for name in chunks:
                raw = evidence.page(row.get(name), name, offsets[name], sizes[name])
                chunks[name].append(raw)
                offsets[name] += len(raw)
            if offsets == sizes:
                break
        else:
            raise IncompleteSource("complete original source bytes exceed the page bound", recovery)
        record["terminal_after"], last = call("process_status", reference)
        evidence.same(evidence.terminal(last, job["id"]), first, "original terminal after complete source read")
        for name in chunks:
            record[name + "_sha256"] = evidence.sha(b"".join(chunks[name]))
        reviewed = evidence.verify(record, binding, payload)
        retained.write(prefix + "-owner.json", evidence.canonical(record) + b"\n")
        return record, reviewed
    except BaseException as error:
        retained.write(prefix + "-partial.json", evidence.canonical({"original": record, "recovery": recovery,
                        "error_type": type(error).__name__, "status": "incomplete"}) + b"\n")
        if isinstance(error, IncompleteSource):
            raise
        raise IncompleteSource(str(error), recovery) from error


def transport_module(path, evidence, observer):
    raw, _ = observer.read_pinned(path, evidence.TRANSPORT_SHA256, "original reviewed stdio transport", 1024 * 1024)
    result = types.ModuleType("hia_actual_cross_host_stdio")
    result.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), result.__dict__)
    return result


def discovery(client, support, candidate, contract):
    """Retain the same complete tools/manifest/resource API boundary as v3."""
    pins = candidate["source_pair"]["installation"]
    tools = {"tools": client.list_tools()}
    contract.verify(support.complete_tools(tools))
    args = {"section": "manifest"}
    described = client.call("hia_describe", args)
    if described.get("status") != "completed":
        raise support.IncompleteProbe("hia_describe", args, described)
    result = described["result"]
    require(result.get("catalog_sha256") == pins["catalog_sha256"], "live HIA catalog differs")
    ref = result["manifest"]
    args = {"catalog_sha256": pins["catalog_sha256"], "artifact": ref, "max_bytes": 65536}
    read = client.call("hia_read", args)
    if read.get("status") != "completed":
        raise support.IncompleteProbe("hia_read", args, read)
    page = read["result"]
    require(page.get("artifact") == ref and page.get("encoding") == "utf8"
            and page.get("next_cursor") is None and type(page.get("content")) is str,
            "original live HIA manifest is incomplete or bound to another artifact")
    raw = page["content"].encode()
    require(support.sha256(raw) == ref["sha256"], "original live HIA manifest digest differs")
    manifest = support.decode(raw)
    require(manifest.get("schema") == "hepta.hia.agent.manifest.v1", "original live HIA manifest version differs")
    actual_pins = support.validate_pins(manifest.get("installation"), selection=candidate["worker_selection"]["options"])
    require(actual_pins == pins, "observed worker installation differs from the explicit source pair")
    actual_tools = support.complete_tools(tools)
    contract.verify(actual_tools)
    checks = {"tool_count": len(actual_tools), "hia_tool_count": len(support.hia_mcp_catalog.TOOL_NAMES),
              "whole_server_catalog_sha256": contract.catalog_sha256,
              "hia_catalog_sha256": pins["catalog_sha256"]}
    resources = support.discovery_resources(client, manifest, pins["catalog_sha256"])
    resources["manifest"], resources["manifest_sha256"] = copy.deepcopy(ref), support.sha256(raw)
    return checks, {"native-tools.json": support.json_bytes(tools),
                    "worker-manifest.json": support.json_bytes(actual_pins),
                    "stdio-transcript.json": support.json_bytes(client.protocol_records),
                    "discovery-resources.json": support.json_bytes(resources)}


def run(args):
    evidence, observer, support, payload, implementation_identity = implementation()
    support.configure_runtime(args.runtime_checkout, args.runtime_revision)
    config, config_meta = support.read_json(args.config, "explicit isolated cross-host configuration")
    profile = support.validate_config(config, None)
    pins = support.validate_pins({key: profile[key] for key in evidence.PINS})
    support.validate_config(config, pins)
    require(set(support.profile_selection(profile)) == set(evidence.PIPELINE), "v4 requires the complete source pipeline")
    host = config["hosts"][profile["host"]]
    require(host.get("execution_mode") == "operator", "v4 source observation requires an existing operator host")
    config = copy.deepcopy(config)
    config["hia_worker"] = profile
    configuration = support.json_bytes(config)
    runtime_tree = observer.git(args.runtime_checkout, "rev-parse", args.runtime_revision + "^{tree}").decode().strip()
    local_before = observer.source_snapshot(args.runtime_checkout, args.runtime_revision, runtime_tree)
    _, binary_meta = observer.read_pinned(args.runtime_binary, args.runtime_binary_sha256, "candidate Runtime binary", 512 * 1024 * 1024)
    _, transport_meta = observer.read_pinned(args.transport_path, evidence.TRANSPORT_SHA256, "reviewed original stdio transport", 1024 * 1024)
    catalog, _ = observer.snapshot(args.runtime_checkout / "src/mcp/hia_tool_catalog.json", "exact Runtime HIA catalog")
    require(evidence.sha(catalog) == pins["catalog_sha256"]
            and observer.object_id("blob", catalog) == local_before["files"]["src/mcp/hia_tool_catalog.json"]["git_blob"],
            "controller Runtime catalog differs from product source pair")
    pair = {"runtime_commit": args.runtime_revision, "hepta_commit": args.hepta_revision, "installation": pins}
    controller = {"system": os.uname().sysname, "machine": os.uname().machine,
                  "runtime_root": str(args.runtime_checkout), "runtime_tree": runtime_tree,
                  "runtime_binary": str(args.runtime_binary), "runtime_binary_sha256": args.runtime_binary_sha256,
                  "configuration_sha256": evidence.sha(configuration), "transport_sha256": transport_meta["sha256"]}
    worker = {"host": profile["host"], "root": profile["working_directory"],
              "python_executable": profile["python_executable"], "host_policy_sha256": evidence.sha(evidence.canonical(host))}
    binding = {"schema": evidence.REQUEST_SCHEMA, "observation_id": args.operation_id, "phase": "before",
               "controller": controller, "worker": worker, "source_pair": pair, "hepta_tree": args.hepta_tree,
               "selection": support.profile_selection(profile)}
    evidence.validate_binding(binding)
    contract = support.ToolContract.load(args.full_contract, args.full_contract_sha256)
    transport = transport_module(args.transport_path, evidence, observer)
    initial = {"runtime-config.json": configuration, "implementation.json": support.json_bytes(implementation_identity),
               "source-before-binding.json": support.json_bytes(binding),
               "pending.json": support.json_bytes({"schema": PREFLIGHT_SCHEMA, "status": "pending",
                    "source_pair": pair, "controller": controller, "worker": worker, "production_deployed": False})}
    retained = PrivateEvidence(args.output_directory, support, initial)
    config_path = retained.path / "runtime-config.json"
    try:
        sessions = []
        def new_client():
            observer.read_pinned(args.runtime_binary, args.runtime_binary_sha256, "candidate Runtime binary before session", 512 * 1024 * 1024)
            support.read_pinned(config_path, controller["configuration_sha256"], "private cross-host config")
            return transport.MCPStdio([str(args.runtime_binary), "mcp", "--runtime-config", str(config_path)],
                                      cwd=args.runtime_checkout, timeout=args.timeout_seconds)
        started_ns = time.monotonic_ns()
        client = new_client()
        with closing(client.process.stdout), client:
            first_record, first = owner_observation(client, binding, payload, evidence, retained)
        sessions.append({"phase": "source_before", "started_monotonic_ns": started_ns,
                         "completed_monotonic_ns": time.monotonic_ns(), "job_id": first["owner"]["job_id"]})
        source = first["report"]["source_before"]
        candidate = {"schema": SCHEMA, "source_pair": pair, "source_pair_sha256": evidence.sha(evidence.canonical(pair)),
            "source": {"runtime": local_before, "hepta": source}, "source_qualified": True, "worker_matches_commit": True,
            "worker_source_files": first["report"]["worker_source_files"], "controller": controller, "worker": worker,
            "worker_selection": {"schema": support.PIPELINE_SELECTION_SCHEMA, "options": binding["selection"]},
            "qualification_implementation": implementation_identity, "transport_sha256": evidence.TRANSPORT_SHA256,
            "source_observation_id": args.operation_id,
            "configuration_sha256": controller["configuration_sha256"], "input_configuration_sha256": config_meta["sha256"],
            "worker_profile_sha256": evidence.sha(evidence.canonical(profile)), "production_deployed": False,
            "pin_scope": "complete controller Runtime and remote worker source bytes, original product pins, and actual MCP discovery; qualification implementation separately pinned"}
        started_ns = time.monotonic_ns()
        client = new_client()
        try:
            with closing(client.process.stdout), client:
                checks, files = discovery(client, support, candidate, contract)
        except BaseException:
            retained.write("stdio-transcript-incomplete.json", support.json_bytes(client.protocol_records))
            raise
        sessions.append({"phase": "discovery", "started_monotonic_ns": started_ns,
                         "completed_monotonic_ns": time.monotonic_ns(),
                         "stdio_transcript_sha256": evidence.sha(files["stdio-transcript.json"])})
        after_binding = {**copy.deepcopy(binding), "phase": "after"}
        retained.write("source-after-binding.json", support.json_bytes(after_binding))
        started_ns = time.monotonic_ns()
        client = new_client()
        with closing(client.process.stdout), client:
            last_record, last = owner_observation(client, after_binding, payload, evidence, retained)
        sessions.append({"phase": "source_after", "started_monotonic_ns": started_ns,
                         "completed_monotonic_ns": time.monotonic_ns(), "job_id": last["owner"]["job_id"]})
        evidence.ordered_sessions(sessions, {"before": first["owner"], "after": last["owner"]},
                                  evidence.sha(files["stdio-transcript.json"]))
        for key in ("source_before", "source_after", "worker_source_files", "installation", "selected_originals",
                    "selected_originals_after_sha256", "platform"):
            evidence.same(first["report"][key], last["report"][key], "remote source across actual MCP " + key)
        local_after = observer.source_snapshot(args.runtime_checkout, args.runtime_revision, runtime_tree)
        evidence.same(local_after, local_before, "complete controller Runtime source after actual MCP")
        observer.read_pinned(args.runtime_binary, args.runtime_binary_sha256, "candidate Runtime binary after all sessions", 512 * 1024 * 1024)
        observer.read_pinned(args.transport_path, evidence.TRANSPORT_SHA256, "original transport after all sessions", 1024 * 1024)
        support.read_pinned(config_path, controller["configuration_sha256"], "private config after all sessions")
        _, _, _, _, after_implementation = implementation()
        evidence.same(after_implementation, implementation_identity, "qualification implementation after all sessions")
        owner_bytes = {"source-before-owner.json": evidence.canonical(first_record) + b"\n",
                       "source-after-owner.json": evidence.canonical(last_record) + b"\n"}
        candidate["source_observations"] = {name: evidence.sha(raw) for name, raw in owner_bytes.items()}
        candidate["controller_source_after_sha256"] = evidence.sha(evidence.canonical(local_after))
        candidate_raw = support.json_bytes(candidate)
        result = {"schema": PREFLIGHT_SCHEMA, "status": "passed", "source_pair_sha256": candidate["source_pair_sha256"],
                  "candidate_sha256": evidence.sha(candidate_raw), "configuration_sha256": controller["configuration_sha256"],
                  "full_contract_file_sha256": args.full_contract_sha256, "checks": checks,
                  "evidence": {"origin": "actual_configured_stdio_mcp", "runtime_binary": binary_meta,
                               "captures": {name: evidence.sha(raw) for name, raw in files.items()},
                               "source_observations": candidate["source_observations"],
                               "ordered_sessions": sessions,
                               "source_owners": {"before": first["owner"], "after": last["owner"]}},
                  "entrypoint_observed": True, "binary_build_provenance_attested": False, "production_deployed": False}
        for name, raw in {**files, "candidate.json": candidate_raw, "preflight.json": support.json_bytes(result)}.items():
            retained.write(name, raw)
        return result
    except BaseException as error:
        failure = {"schema": PREFLIGHT_SCHEMA, "status": "rejected", "error_type": type(error).__name__,
                   "error": str(error)[:4096], "production_deployed": False}
        if isinstance(error, (IncompleteSource, support.IncompleteProbe)):
            failure["recovery"] = error.recovery
        retained.write("rejected.json", support.json_bytes(failure))
        raise
    finally:
        retained.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime-checkout", "runtime-binary", "config", "full-contract", "transport-path", "output-directory"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("runtime-revision", "hepta-revision", "hepta-tree", "runtime-binary-sha256", "full-contract-sha256", "operation-id"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--timeout-seconds", type=int, default=60, choices=range(1, 3601), metavar="1..3600")
    args = parser.parse_args(argv)
    try:
        result = run(args)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as error:
        result = {"status": "rejected", "error_type": type(error).__name__, "error": str(error)[:4096],
                  "production_deployed": False}
        if isinstance(error, IncompleteSource):
            result["recovery"] = error.recovery
        print(json.dumps(result, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
