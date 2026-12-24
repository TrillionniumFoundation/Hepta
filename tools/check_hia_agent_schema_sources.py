"""Replay the current schema/diagnostic sources and admit their explicit partitions.

This source-only guard never compiles, maps or executes a native owner.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_native_helpers import HELPERS, native_helpers_scope_active
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
from tools.generate_hia_agent_schema import document

CATALOG = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
SOURCES = (
    ("input", "examples/hia_bootstrap/agent_schema.hepta"),
    ("response", "examples/hia_bootstrap/agent_response_schema.hepta"),
    ("verify", "examples/hia_bootstrap/agent_verify_response_schema.hepta"),
)
DIAGNOSTIC = "examples/hia_bootstrap/mcp_input_diagnostic.hepta"
PARTS = 4


def _identity(value):
    return tuple(getattr(value, name) for name in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"))


def _capture(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("schema source must be one regular file: " + str(path))
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if _identity(opened) != _identity(before):
            raise ValueError("schema source changed before capture: " + str(path))
        raw = stream.read(opened.st_size + 1)
        if (len(raw) != opened.st_size
                or _identity(os.fstat(stream.fileno())) != _identity(opened)
                or _identity(path.lstat()) != _identity(opened)):
            raise ValueError("schema source changed during capture: " + str(path))
    return raw, _identity(opened)


def _require_source_scope():
    if (any(name in os.environ for name in HELPERS)
            or native_helpers_scope_active()
            or MODULE_CORE_JSON_INTAKE.get() is not None):
        raise ValueError("schema source replay refuses native owner selection")


def diagnostic_document(catalog):
    from tools import generate_hia_mcp_input_diagnostic as author
    return author.document(author.source_program(catalog), "mcp_input_diagnostic")


def partition_route(raw, namespace):
    """Admit the existing exact four-module source route, never its native owners."""
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_compiler_owners_modular.owner_partition import counts
    from experiments.hia_word64_consumers import word64_partition_binding as binding
    from experiments.hia_word64_consumers import word64_workspace_protocol as protocol

    _require_source_scope()
    complete = assemble_program(raw).as_dict()
    workspace_raw, facts_raw = binding.partition(raw, namespace, PARTS)
    facts = binding.bind_partition(workspace_raw, facts_raw, namespace, PARTS)
    captured = protocol.capture_workspace(workspace_raw, entry="f0")
    workspace = json.loads(workspace_raw)
    original = complete["functions"]
    merged = [fn for module in workspace["modules"] for fn in module["core"]["functions"]]
    before = {fn["name"]: protocol.wire(fn) for fn in original}
    after = {fn["name"]: protocol.wire(fn) for fn in merged}
    budgets = json.loads(captured.budgets_json)
    if not (len(before) == len(original) == len(merged) == len(after)
            and before == after
            and all(module["core"]["schema"] == complete["schema"] for module in workspace["modules"])
            and facts["complete_core_sha256"] == sha256(protocol.wire(complete)).hexdigest()
            and facts["counts"] == counts(original)
            and facts["budgets"] == budgets):
        raise ValueError("complete schema partition differs from original function bodies, schema or budgets")
    limits = {"functions": protocol.MAX_FUNCTION_RECORDS, "blocks": protocol.MAX_BLOCKS,
              "ops": protocol.MAX_OPERATIONS}
    _require_source_scope()
    return {"source_sha256": sha256(raw).hexdigest(), "core_schema": complete["schema"],
            "complete_core_sha256": facts["complete_core_sha256"], "counts": facts["counts"],
            "monolithic_aggregate_capacity": limits,
            "monolithic_over_capacity": [name for name, limit in limits.items()
                                          if facts["counts"][name] > limit],
            "route": "explicit-current-g3-word64-consumer-source-preparation",
            "namespace": namespace, "parts": PARTS, "entry": "f0",
            "workspace_sha256": sha256(workspace_raw).hexdigest(),
            "partition_sha256": sha256(facts_raw).hexdigest(),
            "module_budgets": budgets, "exact_complete_body_binding": True,
            "native_graph_executed": False, "native_compile_link_qualified": False,
            "native_target_executed": False, "matching_source_cold_qualified": False,
            "ordinary_compiler_profile_changed": False,
            "installed_owner_qualified": False, "whole_native_delivery_qualified": False}


def _recheck(root, captures):
    for name, original in captures.items():
        if _capture(root / name) != original:
            raise ValueError("catalog or schema source changed during replay: " + name)


def check(root=ROOT):
    _require_source_scope()
    root = Path(root)
    captures = {name: _capture(root / name) for name in (
        CATALOG, *(name for _, name in SOURCES), DIAGNOSTIC)}
    catalog = captures[CATALOG][0]
    mismatches = []
    files, routes = {}, {}
    try:
        for profile, name in SOURCES:
            _require_source_scope()
            authored = document(raw=catalog, profile=profile)
            _require_source_scope()
            expected = render_assembly(authored).encode("utf-8")
            _require_source_scope()
            actual = captures[name][0]
            if expected != actual:
                mismatches.append(name)
            files[name] = {"profile": profile, "bytes": len(actual),
                           "sha256": sha256(actual).hexdigest()}
        _require_source_scope()
        diagnostic = render_assembly(diagnostic_document(catalog)).encode("utf-8")
        if diagnostic != captures[DIAGNOSTIC][0]:
            mismatches.append(DIAGNOSTIC)
        _recheck(root, captures)
        if mismatches:
            raise ValueError("complete current schema replay differs: " + ", ".join(mismatches))
        for name in (*(name for _, name in SOURCES), DIAGNOSTIC):
            routes[name] = partition_route(captures[name][0], Path(name).stem)
    finally:
        _recheck(root, captures)
    _require_source_scope()
    return {"schema": "hepta.hia.agent-schema-source-check.v2", "status": "PASS",
            "catalog_sha256": sha256(catalog).hexdigest(), "files": files,
            "compiler_partitions": routes, "native_execution": False}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
