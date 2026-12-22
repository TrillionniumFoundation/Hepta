"""Author the bounded retained-read business programs against exact Core 7f.

The eight role bindings below are part of a nineteen-role Worker composition.
This module only constructs and checks their complete canonical HIA programs.
The other roles, native delivery, installed subject and ordinary MCP lifecycle
are separate obligations.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission

SCHEMA = "hepta.hia.current-retained-read-authors.v1"
HERE = Path(__file__).resolve().parent
CATALOG = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
JOURNAL = "tools/generate_hia_agent_journal.py"
CAPTURE_AUTHOR = "tools/qualify_hia_mcp_author_closure.py"
DEPENDENCY = {"commit": "ce2dc2aa32abfa2dd8393c600bdbb37379415dd7",
              "tree": "e3c91f666300e476e0907e7263f27015e9a3841b"}
HISTORICAL_FILES = (
    "hepta/hia_agent_discovery_native.py",
    "tools/generate_hia_agent_journal.py",
    "tools/generate_hia_agent_journal_transport.py",
    "tools/generate_hia_agent_read_page.py",
    "tools/generate_hia_agent_read_request.py",
    "tools/generate_hia_discovery_artifact.py",
    "tools/generate_hia_store_transport.py",
    "tools/hia_emit_metadata_layout.py",
)
PROGRAMS = {
    "agent_read_page": ("tools.generate_hia_agent_read_page", "document"),
    "agent_read_request": ("tools.generate_hia_agent_read_request", "source_program"),
    "agent_journal_transport": ("tools.generate_hia_agent_journal_transport", "transport_program"),
    "agent_store_transport": ("tools.generate_hia_store_transport", "source_program"),
    "agent_journal": ("tools.generate_hia_agent_journal", "document"),
}
ROLE_PROGRAMS = {
    "hia-agent-read-page": "agent_read_page",
    "hia-agent-read-request": "agent_read_request",
    "hia-agent-read-effect": "agent_read_request",
    "hia-agent-journal-cost": "agent_journal_transport",
    "hia-agent-journal-read-workflow": "agent_journal_transport",
    "hia-agent-store-unique": "agent_store_transport",
    "hia-agent-store-ready": "agent_store_transport",
    "hia-agent-journal": "agent_journal",
}
WORKER_ROLES = (
    "hia-worker-admit", "hia-worker-journal-call", "hia-agent-worker-arguments",
    "hia-agent-mcp-input-schema", "hia-agent-journal-read-workflow", "hia-agent-journal",
    "hia-agent-read-carrier", "hia-agent-store", "hia-agent-store-ready",
    "hia-agent-read-effect", "hia-agent-read-request", "hia-agent-read-page",
    "hia-worker-data", "hia-artifact", "hia-agent-store-unique", "hia-worker-response",
    "hia-agent-mcp-response-schema", "hia-agent-journal-cost", "hia-worker-terminal",
)
JOURNAL_COMPATIBILITY = {
    "private_abi": "retained-read-journal-envelope-v2",
    "original_public_tools": 11, "current_public_tools": 12,
    "original_private_tool_ordinal": 11, "appended_current_tool": "hia_slot_status",
}


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def literal_assignment(raw, name):
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == name]
    require(len(nodes) == 1, "author literal is absent or ambiguous: " + name)
    node = nodes[0]
    value = ast.literal_eval(node.value)
    require(type(value) is tuple and all(type(item) is str for item in value),
            "author vocabulary is not a literal tuple")
    return node, value


def derive_journal(original, current, catalog_raw):
    """Preserve all old tool ordinals and bind the exact current public catalog."""
    old_node, old_tools = literal_assignment(original, "TOOLS")
    _, tools = literal_assignment(current, "TOOLS")
    require(len(old_tools) == 12 and old_tools[-1] == "hia_resource_read",
            "original retained-read Journal vocabulary changed")
    require(tools == old_tools + ("hia_slot_status",),
            "current Journal is not the reviewed one-tool extension")
    catalog = json.loads(catalog_raw, object_pairs_hook=admission.unique_object)
    public = tuple(row["name"] for row in catalog["tools"])
    require(public == tuple(name for name in tools if name != "hia_resource_read")
            and len(public) == 12, "current public tools differ from the Journal binding")
    lines = original.splitlines(keepends=True)
    lines[old_node.lineno - 1:old_node.end_lineno] = [
        ("TOOLS = " + repr(tools) + "\n").encode()]
    derived = b"".join(lines)
    before = b"if tuple(row['name'] for row in catalog['tools']) != TOOLS[:-1]:"
    after = (b"if tuple(row['name'] for row in catalog['tools']) != "
             b"tuple(name for name in TOOLS if name != 'hia_resource_read'):")
    require(derived.count(before) == 1, "original Journal catalog guard changed")
    derived = derived.replace(before, after)
    return derived, {
        **JOURNAL_COMPATIBILITY, "catalog": admission.pin(catalog_raw),
        "original_author": admission.pin(original), "current_author": admission.pin(current),
        "derived_author": admission.pin(derived), "original_tools": list(old_tools),
        "current_tools": list(tools), "public_tools": list(public),
    }


def load_inputs(core_root, here=HERE):
    manifest_raw = admission.read_regular(here / "SOURCE_PINS.json")
    manifest = json.loads(manifest_raw, object_pairs_hook=admission.unique_object)
    require(manifest.get("schema") == SCHEMA
            and manifest.get("core") == {"commit": admission.CORE_COMMIT, "tree": admission.CORE_TREE}
            and manifest.get("historical") == {
                "commit": admission.HISTORICAL_COMMIT, "tree": admission.HISTORICAL_TREE}
            and manifest.get("dependency") == DEPENDENCY
            and manifest.get("programs") == list(PROGRAMS)
            and manifest.get("role_programs") == ROLE_PROGRAMS
            and manifest.get("journal_compatibility") == JOURNAL_COMPATIBILITY
            and all(manifest.get(k) is False for k in (
                "whole_worker_release_qualified", "ordinary_mcp_worker_qualified",
                "subject_publication_authorized")), "current read author profile differs")
    require(tuple(manifest["historical_files"]) == HISTORICAL_FILES,
            "retained-read historical source domain differs")
    inventory = manifest["core_inventory"]
    require(inventory == {
        "path": "experiments/hia_native_worker_release_recovery_v1/SOURCE_PINS.json",
        "bytes": 1099739, "mode": "100644",
        "git_blob": "b79103b0d9e21d31393a72dfc33a739c7e16d1cc"},
        "current Core source inventory selection differs")
    inventory_raw = admission.capture(core_root, inventory["path"],
                                      {k: inventory[k] for k in ("bytes", "mode", "git_blob")})
    baseline = json.loads(inventory_raw, object_pairs_hook=admission.unique_object)
    require(baseline["core"] == manifest["core"] and len(baseline["core_files"]) == 4298,
            "complete current Core source boundary differs")
    for name, expected in manifest["current_files"].items():
        require(baseline["core_files"].get(name) == expected,
                "read author input is not an exact current Core source: " + name)
    require(set((CATALOG, JOURNAL, CAPTURE_AUTHOR, "hepta/__init__.py"))
            <= manifest["current_files"].keys(), "current author roots are incomplete")
    current = {name: admission.capture(core_root, name, expected)
               for name, expected in manifest["current_files"].items()}
    retained = {name: admission.capture(here / "historical", name, expected)
                for name, expected in manifest["historical_files"].items()}
    return manifest, manifest_raw, baseline, current, retained


def qualify(core_root, output, *, here=HERE):
    core_root, output, here = Path(core_root), Path(output), Path(here)
    output.mkdir(mode=0o700)
    manifest, manifest_raw, baseline, current, retained = load_inputs(core_root, here)
    author_before = {name: admission.pin(admission.read_regular(here / name))
                     for name in ("__init__.py", "current_author.py", "SOURCE_PINS.json")}
    core_before = admission.capture_core(core_root, baseline)
    original_inputs = {**current, **retained}
    derived, adaptation = derive_journal(retained[JOURNAL], current[JOURNAL], current[CATALOG])
    selected = {**original_inputs, JOURNAL: derived}
    capture_scope = {"__name__": "captured_current_author_loader",
                     "__file__": str(core_root / CAPTURE_AUTHOR)}
    exec(compile(current[CAPTURE_AUTHOR], str(core_root / CAPTURE_AUTHOR), "exec"),
         capture_scope)
    started = time.monotonic()
    programs = {}
    with tempfile.TemporaryDirectory(prefix="hia-current-read-authors-") as temporary:
        materialized = Path(temporary)
        for name, raw in selected.items():
            path = materialized / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
            path.chmod(0o644)
        guard = capture_scope["CapturedAuthors"](materialized, selected, capture_scope["ABSENT"])
        guard.install()
        try:
            from hepta.hia_agent_assembly import render_assembly, assemble_program
            for symbol, (name, factory) in PROGRAMS.items():
                module = __import__(name, fromlist=["*"])
                value = getattr(module, factory)()
                document = value if factory == "document" else module.document(value, symbol)
                raw = render_assembly(document).encode()
                canonical = assemble_program(raw).as_dict()
                require(render_assembly(canonical).encode() == raw,
                        "complete canonical read program roundtrip differs: " + symbol)
                target = output / (symbol + ".hepta")
                with target.open("xb") as stream:
                    stream.write(raw)
                programs[symbol] = {**admission.pin(raw), "schema": canonical["schema"],
                                    "functions": len(canonical["functions"])}
            loaded = {name: admission.pin(selected[name])
                      for name in sorted(set(guard.module_paths.values()))}
            opened = sorted(guard.opened_inputs)
        finally:
            guard.active = False
            sys.meta_path.remove(guard)
        # The read-only author audit governs author execution. Custody rechecks
        # use directory descriptors, after that execution has ended.
        for name, raw in selected.items():
            require(admission.read_regular(materialized / name) == raw,
                    "captured author changed during generation: " + name)
    for name, expected in manifest["current_files"].items():
        require(admission.capture(core_root, name, expected) == current[name],
                "current read author source changed")
    for name, expected in manifest["historical_files"].items():
        require(admission.capture(here / "historical", name, expected) == retained[name],
                "retained read author source changed")
    require(admission.capture_core(core_root, baseline) == core_before,
            "complete current Core source changed")
    require(admission.read_regular(here / "SOURCE_PINS.json") == manifest_raw,
            "current read author manifest changed")
    require(author_before == {
        name: admission.pin(admission.read_regular(here / name)) for name in author_before},
        "current read driver changed")
    report = {
        "schema": "hepta.hia.current-retained-read-author-replay.v1",
        "status": "CURRENT_READ_AUTHORS_REPRODUCED", "core": manifest["core"],
        "complete_core_source_files": len(core_before),
        "complete_core_snapshot": admission.pin(json_bytes(core_before)),
        "source_manifest": admission.pin(manifest_raw), "driver_sources": author_before,
        "current_author_inputs": {n: admission.pin(b) for n, b in current.items()},
        "retained_author_inputs": {n: admission.pin(b) for n, b in retained.items()},
        "journal_compatibility": adaptation, "loaded_author_sources": loaded,
        "opened_author_inputs": opened, "programs": programs, "role_programs": ROLE_PROGRAMS,
        "worker_roles": list(WORKER_ROLES), "native_target_entries": 0,
        "remaining_worker_roles": sorted(set(WORKER_ROLES) - ROLE_PROGRAMS.keys()),
        "elapsed_seconds": time.monotonic() - started,
        "whole_worker_release_qualified": False, "ordinary_mcp_worker_qualified": False,
        "subject_publication_authorized": False, "cold_qualified": False,
        "installed_worker_qualified": False, "release_or_recovery_qualified": False,
    }
    with (output / "REPORT.json").open("xb") as stream:
        stream.write(json_bytes(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = qualify(args.core_source_root, args.output)
    print(json.dumps({"status": report["status"], "programs": len(report["programs"]),
        "roles": len(report["role_programs"]), "native_target_entries": 0,
        "whole_worker_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
