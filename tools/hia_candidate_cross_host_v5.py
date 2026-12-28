#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Version 5 complete-pipeline preflight with bounded paged manifest discovery.

Run beside the four unmodified v4 implementation files. Retain v4 owner,
source and resource checks. This independent candidate is never a v4 receipt.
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

SCHEMA = "hepta.hia.unified-candidate.v5"
PREFLIGHT_SCHEMA = "hepta.hia.candidate-preflight.v5"
IMPLEMENTATION_SCHEMA = "hepta.hia.cross-host-preflight-implementation.v2"
V4_SHA256 = "172e202b4a901c36612bd3a7047939d922d52398d514f6206bfae44262772506"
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


def original():
    path = HERE / "hia_candidate_cross_host.py"
    raw = trusted_bytes(path, V4_SHA256)
    layer = types.ModuleType("original_cross_host")
    layer.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), layer.__dict__)
    return layer


V4 = original()


def implementation():
    evidence, observer, support, payload, identity = V4.implementation()
    require(identity["files"]["hia_candidate_cross_host.py"] == V4_SHA256, "upstream controller changed")
    own = trusted_bytes(Path(__file__).absolute())
    identity["files"]["hia_candidate_cross_host_v5.py"] = evidence.sha(own)
    identity["schema"] = IMPLEMENTATION_SCHEMA
    identity["scope"] = "v5 paged discovery, separately pinned v4 owner and worker source checks"
    return evidence, observer, support, payload, identity


class IssuedPages:
    """One request budget shared by the manifest and every named resource."""

    def __init__(self, client, support, catalog):
        self.client = client
        self.support = support
        self.catalog = catalog
        self.pages = self.size = 0

    def call(self, tool, args):
        s = self.support
        require(tool == "hia_read" and args["catalog_sha256"] == self.catalog
                and args["max_bytes"] == s.DISCOVERY_PAGE_BYTES, "issued discovery reads only")
        require(self.pages < s.MAX_DISCOVERY_PAGES and self.size < s.MAX_JSON_BYTES,
                "complete discovery budget exhausted")
        response = self.client.call(tool, args)
        if type(response) is not dict or response.get("status") != "completed":
            raise s.IncompleteProbe(tool, args, response)
        page = response.get("result")
        require(type(page) is dict and page.get("artifact") == args["artifact"]
                and page.get("encoding") == "utf8" and type(page.get("content")) is str
                and "next_cursor" in page, "incomplete or unrelated discovery page")
        size = len(page["content"].encode("utf-8"))
        self.pages += 1
        self.size += size
        require(0 < size <= s.DISCOVERY_PAGE_BYTES and self.size <= s.MAX_JSON_BYTES,
                "discovery page or total byte bound")
        return response

    def manifest(self, ref):
        s = self.support
        require(type(ref) is dict and set(ref) == {"id", "sha256", "uri"}
                and all(type(ref[k]) is str and 0 < len(ref[k]) <= 4096 for k in ref)
                and ref["uri"].startswith("hia://artifacts/") and re.fullmatch("[0-9a-f]{64}",ref["sha256"]),
                "original issued manifest identity required")
        pages, chunks, seen, cursor = [], [], set(), None
        while True:
            args = {"catalog_sha256": self.catalog, "artifact": copy.deepcopy(ref),
                    "max_bytes": s.DISCOVERY_PAGE_BYTES}
            if cursor is not None:
                args["cursor"] = cursor
            response = self.call("hia_read", args)
            page = response["result"]
            chunks.append(page["content"].encode("utf-8"))
            pages.append({"arguments": copy.deepcopy(args), "response": copy.deepcopy(response)})
            cursor = page["next_cursor"]
            if cursor is None:
                break
            require(type(cursor) is str and 0 < len(cursor) <= 4096 and cursor not in seen,
                    "invalid or repeated discovery cursor")
            seen.add(cursor)
        raw = b"".join(chunks)
        require(s.sha256(raw) == ref["sha256"], "original live manifest digest differs")
        receipt = {"schema": "hepta.hia.discovery-manifest-pages.v1", "artifact": copy.deepcopy(ref),
                   "bytes": len(raw), "sha256": s.sha256(raw), "page_count": len(pages), "pages": pages}
        return raw, receipt


def discovery(client, support, candidate, contract):
    """Bind the complete issued manifest and all resources to the original installation."""
    pins = candidate["source_pair"]["installation"]
    tools = {"tools": client.list_tools()}
    contract.verify(support.complete_tools(tools))
    args = {"section": "manifest"}
    described = client.call("hia_describe", args)
    if type(described) is not dict or described.get("status") != "completed":
        raise support.IncompleteProbe("hia_describe", args, described)
    result = described["result"]
    require(result.get("catalog_sha256") == pins["catalog_sha256"], "live HIA catalog differs")
    ref = result["manifest"]
    reader = IssuedPages(client, support, pins["catalog_sha256"])
    raw, manifest_pages = reader.manifest(ref)
    manifest = support.decode(raw)
    require(manifest.get("schema") == "hepta.hia.agent.manifest.v1", "original live HIA manifest version differs")
    actual_pins = support.validate_pins(manifest.get("installation"), selection=candidate["worker_selection"]["options"])
    require(actual_pins == pins, "observed worker installation differs from the explicit source pair")
    actual_tools = support.complete_tools(tools)
    contract.verify(actual_tools)
    checks = {"tool_count": len(actual_tools), "hia_tool_count": len(support.hia_mcp_catalog.TOOL_NAMES),
              "whole_server_catalog_sha256": contract.catalog_sha256,
              "hia_catalog_sha256": pins["catalog_sha256"]}
    resources = support.discovery_resources(reader, manifest, pins["catalog_sha256"])
    require(reader.pages == resources["total_pages"] + manifest_pages["page_count"]
            and reader.size == resources["total_bytes"] + len(raw), "discovery resource accounting")
    resources["manifest"], resources["manifest_sha256"] = copy.deepcopy(ref), support.sha256(raw)
    return checks, {"manifest-pages.json": support.json_bytes(manifest_pages),
                    "native-tools.json": support.json_bytes(tools),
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
    transport = V4.transport_module(args.transport_path, evidence, observer)
    initial = {"runtime-config.json": configuration, "implementation.json": support.json_bytes(implementation_identity),
               "source-before-binding.json": support.json_bytes(binding),
               "pending.json": support.json_bytes({"schema": PREFLIGHT_SCHEMA, "status": "pending",
                    "source_pair": pair, "controller": controller, "worker": worker, "production_deployed": False})}
    retained = V4.PrivateEvidence(args.output_directory, support, initial)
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
            first_record, first = V4.owner_observation(client, binding, payload, evidence, retained)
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
            last_record, last = V4.owner_observation(client, after_binding, payload, evidence, retained)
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
        if isinstance(error, (V4.IncompleteSource, support.IncompleteProbe)):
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
        if isinstance(error, V4.IncompleteSource):
            result["recovery"] = error.recovery
        print(json.dumps(result, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
