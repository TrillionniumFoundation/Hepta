"""Author eight explicit Worker request/schema/terminal native roles.

The historical complete request policy retains all request/response modes.
Its v9 word operations are replaced by the current, existing byte helpers,
then every function is rebuilt as canonical v8 Core. No header-only migration,
cold qualification, installed subject, public provider or hidden Python entry
is created here.
"""
from __future__ import annotations

import argparse
import ast
import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import time

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_author

HERE = Path(__file__).resolve().parent
SCHEMA = "hepta.hia.current-retained-read-request-authors.v1"
PROFILE = "legacy-core7f-request-byte-helpers-development-v1"
WORKER = "tools/generate_hia_worker_request.py"
STDIO = "tools/generate_hia_mcp_stdio_packer.py"
FILTER = "tools/generate_hia_native_filter.py"
MCP_MANIFEST = "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json"
EXTRA_CURRENT = (MCP_MANIFEST, "examples/hia_bootstrap/agent_schema.hepta",
                 "examples/hia_bootstrap/agent_response_schema.hepta",
                 "tools/generate_hia_agent_stdio.py", "tools/generate_hia_core_json_cli.py")
HISTORICAL = (WORKER, STDIO, FILTER)
PROGRAMS = ("worker_request", "agent_schema", "agent_response_schema",
            "retained_request_stdio_packer", "worker_request_filter_packer")
ROLE_PROGRAMS = {
    "hia-worker-admit": "worker_request",
    "hia-worker-journal-call": "worker_request",
    "hia-agent-worker-arguments": "worker_request",
    "hia-agent-mcp-input-schema": "agent_schema",
    "hia-worker-data": "worker_request",
    "hia-worker-response": "worker_request",
    "hia-agent-mcp-response-schema": "agent_response_schema",
    "hia-worker-terminal": "worker_request",
}
ROLE_MODES = {
    "hia-worker-journal-call": 20, "hia-agent-worker-arguments": 26,
    "hia-agent-mcp-input-schema": 6, "hia-worker-data": 18,
    "hia-worker-response": 19, "hia-agent-mcp-response-schema": 6,
    "hia-worker-terminal": 5,
}
MODES = (5, 6, 18, 19, 20, 26)
STDIO_FUNCTIONS = ("elf_prefix", "resolve", "template", "terminal_template",
                   "store_unique_template", "read_reactor_template")
FILTER_FUNCTIONS = ("template", "elf_header", "source_program")
FALSE_BOUNDARIES = (
    "whole_worker_release_qualified", "ordinary_mcp_worker_qualified",
    "subject_publication_authorized", "cold_qualified",
    "installed_worker_qualified", "release_or_recovery_qualified",
    "final_release_pair_qualified",
)
INPUT_SCHEMA_MIGRATION = {
    "profile": "core7f-candidate-hia-asm-v2-enum-v1",
    "json_path": ["tools", 5, "inputSchema", "properties", "change", "oneOf", 0,
                  "properties", "format", "enum"],
    "original_formats": ["hia-asm.v1", "core-json", "core-workspace-json.v1"],
    "current_formats": ["hia-asm.v1", "hia-asm.v2", "core-json", "core-workspace-json.v1"],
    "original_catalog": {"bytes": 451039, "sha256": "6b6800f9033d8f1e54438b241be86f747f9cb2597258a14fbc478f0eec5b5e18"},
    "current_catalog": {"bytes": 451075, "sha256": "28673df88e8a1af7403b68c200f6c39df3f63bc9b3b491e349db07326395be2f"},
    "original_source": {"bytes": 383410, "sha256": "24524463d1937d037e79ac3dfe2143ed9704eb3156a2eb004a272150dd74452d"},
    "current_source": {"bytes": 383646, "sha256": "702f3e2ae7bc223e44e4212434588fcf597813f93205a6d3483d5e7b3f660f54"},
}
ADAPTATIONS = (
    (b"format_program(), worker_hash_program(), terminal_frame_program(),",
     b"format_program(), hash_program(), terminal_frame_program(),"),
    (b"def frame_word(s:readbuf, at:u64) -> u64:\n    return word_load(s, at)",
     b"def frame_word(s:readbuf, at:u64) -> u64:\n    value = 0\n    i = 0\n"
     b"    while i < 8:\n        value = value | (byte(s, at + i) << (i * 8))\n"
     b"        i = i + 1\n    return value"),
    (b"builder = WorkerRequestBuilder(node, names, signatures, total)",
     b"builder = Builder(node, names, signatures, total)"),
    (b"'schema': 'hepta.hia.program.v9', 'module': 'worker_request'",
     b"'schema': 'hepta.hia.program.v8', 'module': 'worker_request'"),
)


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def named(raw, name):
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == name]
    require(len(nodes) == 1, "request author definition is absent or ambiguous: " + name)
    return nodes[0]


def ast_pin(node):
    return admission.pin(ast.dump(node, include_attributes=False).encode())


def legacy_input_catalog(raw):
    """Reverse exactly the one Core7f enum extension; preserve all old bytes."""
    require(admission.pin(raw) == INPUT_SCHEMA_MIGRATION["current_catalog"],
            "request schema catalog is not the exact Core7f source")
    current = json.loads(raw, object_pairs_hook=admission.unique_object)
    require(len(current["tools"]) == 12 and current["tools"][5]["name"] == "hia_candidate",
            "schema migration caller inventory differs")
    target = current
    for part in INPUT_SCHEMA_MIGRATION["json_path"][:-1]:
        target = target[part]
    require(target["enum"] == INPUT_SCHEMA_MIGRATION["current_formats"],
            "schema migration is not the one format extension")
    target["enum"] = INPUT_SCHEMA_MIGRATION["original_formats"]
    lines = raw.splitlines(keepends=True)
    indexes = [i for i, line in enumerate(lines) if line.strip() == b'"hia-asm.v2",']
    require(len(indexes) == 1, "schema migration literal is absent or ambiguous")
    previous = b"".join(line for i, line in enumerate(lines) if i != indexes[0])
    require(admission.pin(previous) == INPUT_SCHEMA_MIGRATION["original_catalog"]
            and json.loads(previous, object_pairs_hook=admission.unique_object) == current,
            "schema migration changed other fields or original bytes")
    return previous


def derive_worker_request(original):
    """Select the existing byte helper and rebuild all original policy bodies."""
    for name in ("source_program", "document", "terminal_frame_program", "hash_program", "worker_hash_program",
                 "WorkerRequestBuilder"):
        named(original, name)
    derived = original
    for before, after in ADAPTATIONS:
        require(derived.count(before) == 1 and after not in derived,
                "request author adaptation boundary differs")
        derived = derived.replace(before, after)
    original_nodes, derived_nodes = ast.parse(original).body, ast.parse(derived).body
    require(len(original_nodes) == len(derived_nodes), "request author declaration count differs")
    changed, retained = [], {}
    for old, new in zip(original_nodes, derived_nodes, strict=True):
        if ast.dump(old, include_attributes=False) != ast.dump(new, include_attributes=False):
            require(isinstance(old, ast.FunctionDef) and old.name in ("source_program", "document", "terminal_frame_program")
                    and isinstance(new, ast.FunctionDef) and new.name == old.name,
                    "request author changed an original policy declaration")
            changed.append(old.name)
        elif isinstance(old, (ast.FunctionDef, ast.ClassDef)):
            retained[old.name] = ast_pin(old)
    require(changed == ["terminal_frame_program", "source_program", "document"],
            "request author changed a different boundary")
    restored = derived
    for before, after in reversed(ADAPTATIONS):
        require(restored.count(after) == 1, "request author inverse boundary differs")
        restored = restored.replace(after, before)
    require(restored == original, "request author inverse projection differs")
    return derived, {
        "profile": PROFILE, "original": admission.pin(original), "derived": admission.pin(derived),
        "original_schema": "hepta.hia.program.v9", "derived_schema": "hepta.hia.program.v8",
        "changes": ["existing-byte-helper-selection", "current-byte-frame-word", "current-Builder", "canonical-v8-Core"],
        "changed_declarations": changed, "unchanged_declaration_asts": retained,
        "word_memory_operations_expanded": True, "header_only_migration": False,
    }


def template_namespace(raw, functions, *, extra=None):
    tree = ast.parse(raw)
    assignments = [node for node in tree.body if isinstance(node, ast.Assign)]
    require(all(len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                for node in assignments), "transport constant declaration differs")
    names = [node.targets[0].id for node in assignments]
    require(len(set(names)) == len(names), "transport constant is ambiguous")
    selected = []
    for name in functions:
        node = named(raw, name)
        require(isinstance(node, ast.FunctionDef), "transport template is not a function")
        selected.append(node)
    scope = {"struct": struct, "__name__": "captured_request_transport_templates", **(extra or {})}
    module = ast.Module(body=copy.deepcopy(assignments + selected), type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), "retained-request-transport", "exec"), scope)
    return scope, {node.name: ast_pin(node) for node in selected}


def validate_prefix(prefix, holes, *, instruction=0xe8):
    require(type(prefix) is bytes and len(prefix) > 176 and prefix[:7] == b"\x7fELF\x02\x01\x01"
            and type(instruction) is int and instruction in (0xe8, 0xe9)
            and type(holes) is tuple and len(holes) == 1
            and all(type(hole) is int and 176 <= hole <= len(prefix) - 4
                    and prefix[hole - 1] == instruction and prefix[hole:hole + 4] == bytes(4)
                    for hole in holes), "request transport call boundary differs")
    return prefix, holes[0]


def closed_template(scope, mode):
    require(type(mode) is int and mode in MODES, "outside the explicit six-mode request transport")
    prefix, hole = scope["template"](mode)
    return validate_prefix(prefix, (hole,), instruction=0xe9 if mode == 5 else 0xe8)


def closed_packer_source(scope, *, writes, helpers, limit):
    require(type(limit) is int and limit == 1 << 20, "request packer bound differs")
    text = f"""def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    count = length(s)
    if count <= 16 or count > {16 + limit} or read_word(s, 0) != {scope["MAGIC"]}:
        return 4294967295
    mode = read_word(s, 8)
"""
    for mode in MODES:
        text += f"    if mode == {mode}:\n        return pack_{mode}(s, o)\n"
    text += "    return 4294967295\n"
    prefixes = {}
    for mode in MODES:
        prefix, hole = closed_template(scope, mode)
        prefixes[mode] = (prefix, hole)
        text += f"""
def pack_{mode}(s:readbuf, o:mutbuf) -> u32:
    size = {len(prefix)} + length(s) - 16
    if length(o) < size:
        return 4294967294
"""
        text += writes(prefix)
        text += f"""    put_word(o, 96, size)
    put_word(o, 104, size)
    put_four(o, {hole}, {len(prefix) - hole - 4})
    i = 16
    while i < length(s):
        store(o, {len(prefix)} + i - 16, byte(s, i))
        i = i + 1
    return size
"""
    require(helpers.count("\ndef read_word(") == 1, "request packer helper boundary differs")
    text += helpers[helpers.index("\ndef read_word("):]
    return text, prefixes


def load_inputs(core_root):
    original, _, baseline, current_read, _ = current_author.load_inputs(core_root)
    raw = admission.read_regular(HERE / "REQUEST_SOURCE_PINS.json")
    manifest = json.loads(raw, object_pairs_hook=admission.unique_object)
    require(manifest.get("schema") == SCHEMA and manifest.get("profile") == PROFILE
            and manifest.get("core") == original["core"]
            and manifest.get("historical") == original["historical"]
            and manifest.get("programs") == list(PROGRAMS)
            and manifest.get("role_programs") == ROLE_PROGRAMS
            and manifest.get("role_modes") == ROLE_MODES
            and manifest.get("input_schema_migration") == INPUT_SCHEMA_MIGRATION
            and tuple(manifest.get("historical_files", {})) == HISTORICAL
            and all(manifest.get(key) is False for key in FALSE_BOUNDARIES),
            "request role source profile differs")
    for name, pin in manifest["current_files"].items():
        require(baseline["core_files"].get(name) == pin, "request author input is not current Core")
    current = {name: admission.capture(core_root, name, pin)
               for name, pin in manifest["current_files"].items()}
    mcp = json.loads(current[MCP_MANIFEST], object_pairs_hook=admission.unique_object)
    require(mcp["source_file_count"] == 219 and len(mcp["files"]) == 219,
            "current MCP source-author domain differs")
    require(set(current) == set(mcp["files"]) | set(current_read) | set(EXTRA_CURRENT),
            "request current-source domain differs")
    for name, pin in mcp["files"].items():
        require(admission.pin(current[name]) == {key: pin[key] for key in ("bytes", "sha256")}
                and pin["mode"] == 0o644, "current MCP source author pin differs")
    retained = {name: admission.capture(HERE / "historical", name, manifest["historical_files"][name])
                for name in HISTORICAL}
    return manifest, raw, baseline, current, retained


def qualify(core_root, output):
    core_root, output = Path(core_root), Path(output)
    manifest, manifest_raw, baseline, current, retained = load_inputs(core_root)
    before = admission.capture_core(core_root, baseline)
    driver = admission.read_regular(HERE / "request_author.py")
    derived, adaptation = derive_worker_request(retained[WORKER])
    selected = {**current, WORKER: derived}
    capture_scope = {"__name__": "captured_request_author_loader",
                     "__file__": str(core_root / current_author.CAPTURE_AUTHOR)}
    exec(compile(current[current_author.CAPTURE_AUTHOR],
                 str(core_root / current_author.CAPTURE_AUTHOR), "exec"), capture_scope)
    output.mkdir(mode=0o700)
    prefix_dir = output / "prefixes"
    prefix_dir.mkdir(mode=0o700)
    programs, prefixes, template_asts = {}, {}, {}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="hia-current-request-authors-") as temporary:
        materialized = Path(temporary)
        for name, data in selected.items():
            target = materialized / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
            target.chmod(0o644)
        guard = capture_scope["CapturedAuthors"](materialized, selected, capture_scope["ABSENT"])
        guard.install()
        try:
            from hepta.hia_agent_assembly import render_assembly, assemble_program
            from tools import generate_hia_worker_request as worker
            from tools import generate_hia_agent_schema as schema
            from tools import generate_hia_agent_stdio as stdio
            from tools.generate_hia_core_json_cli import source_program as core_helpers
            from tools.generate_hia_elf_linker import SOURCE as link_helpers
            reference_scope = {"__name__": "current_worker_byte_helper_reference",
                               "__file__": str(materialized / WORKER)}
            exec(compile(current[WORKER], "current-original:" + WORKER, "exec"), reference_scope)
            require(worker.hash_program() == reference_scope["hash_program"](),
                    "retained request does not use the exact current byte helper")
            request_source = worker.source_program()
            require("word_load(" not in request_source and "word_store(" not in request_source,
                    "request source still contains an unexpanded word operation")
            frame_helper = copy.deepcopy(named(request_source, "frame_word"))
            frame_helper.name = "read_word"
            current_frame = named(core_helpers(), "read_word")
            require(ast.dump(frame_helper, include_attributes=False)
                    == ast.dump(current_frame, include_attributes=False),
                    "terminal frame word differs from the exact current byte helper")
            adaptation["current_frame_word_helper"] = ast_pin(current_frame)
            adaptation["current_byte_helper"] = admission.pin(worker.hash_program().encode())
            adaptation["current_byte_helper_author"] = admission.pin(current[WORKER])
            catalog = current[current_author.CATALOG]
            documents = {
                "worker_request": worker.document(),
                "agent_schema": schema.document(catalog, profile="input"),
                "agent_response_schema": schema.document(catalog, profile="response"),
            }
            legacy_catalog = legacy_input_catalog(catalog)
            legacy_schema = render_assembly(schema.document(legacy_catalog, profile="input")).encode()
            require(legacy_schema == current["examples/hia_bootstrap/agent_schema.hepta"]
                    and admission.pin(legacy_schema) == INPUT_SCHEMA_MIGRATION["original_source"],
                    "single enum inverse does not reproduce the complete original input schema")
            schema_migration = {**INPUT_SCHEMA_MIGRATION,
                "complete_original_source_reproduced": True, "all_original_callers_preserved": 12,
                "original_fixture_relabelled": False}
            native_filter, filter_asts = template_namespace(retained[FILTER], FILTER_FUNCTIONS,
                                                            extra={"LINK_SOURCE": link_helpers})
            require(native_filter["WORKER_FILTER_MAGIC"] == int.from_bytes(b"HIAWRF01", "little")
                    and native_filter["WORKER_WORKSPACE_BYTES"] == 64 + 262144 * 56 + (8 << 20) + 16384,
                    "Worker admission transport dimensions differ")
            stdio_scope, stdio_asts = template_namespace(retained[STDIO], STDIO_FUNCTIONS, extra={
                "WORKER_WORKSPACE_BYTES": native_filter["WORKER_WORKSPACE_BYTES"],
                "WORKER_PRIVATE_BYTES": native_filter["WORKER_PRIVATE_BYTES"],
            })
            require(stdio_scope["MAGIC"] == int.from_bytes(b"HIAMCPK1", "little")
                    and (stdio_scope["TERMINAL_MODE"], stdio_scope["SCHEMA_MODE"],
                         stdio_scope["WORKER_DATA_MODE"], stdio_scope["WORKER_RESPONSE_MODE"],
                         stdio_scope["WORKER_JOURNAL_MODE"], stdio_scope["WORKER_ARGUMENTS_MODE"]) == MODES,
                    "request transport mode vocabulary differs")
            text, modes = closed_packer_source(stdio_scope, writes=stdio.writes,
                                               helpers=core_helpers(), limit=1 << 20)
            documents["retained_request_stdio_packer"] = stdio.document(text, "retained_request_stdio_packer")
            prefix, holes = native_filter["template"](
                worker_request=True, workspace_bytes=native_filter["WORKER_WORKSPACE_BYTES"])
            prefix, hole = validate_prefix(prefix, holes)
            filter_source = native_filter["source_program"](
                magic=native_filter["WORKER_FILTER_MAGIC"], image_template=(prefix, (hole,)),
                workspace_bytes=native_filter["WORKER_WORKSPACE_BYTES"], worker_request=True)
            documents["worker_request_filter_packer"] = stdio.document(filter_source, "worker_request_filter_packer")
            for symbol in PROGRAMS:
                document = documents[symbol]
                require(document["schema"] == "hepta.hia.program.v8", "request source has a different Core version")
                encoded = render_assembly(document).encode()
                canonical_document = assemble_program(encoded).as_dict()
                require(render_assembly(canonical_document).encode() == encoded,
                        "request program canonical roundtrip differs")
                forbidden = {"buffer.load.u64.le", "buffer.store.u64.le",
                             "borrow.load.u64.le", "borrow.store.u64.le"}
                operations = {op["op"] for fn in canonical_document["functions"]
                              for block in fn["blocks"] for op in block["ops"]}
                require(not operations.intersection(forbidden), "request word operations are not expanded")
                if symbol == "agent_schema":
                    require(admission.pin(encoded) == INPUT_SCHEMA_MIGRATION["current_source"],
                            "Core7f registry input schema differs from the independently replayed source")
                elif symbol == "agent_response_schema":
                    require(encoded == current["examples/hia_bootstrap/" + symbol + ".hepta"],
                            "schema does not reproduce its exact current Core source")
                (output / (symbol + ".hepta")).write_bytes(encoded)
                programs[symbol] = {**admission.pin(encoded), "schema": document["schema"],
                                    "functions": len(document["functions"])}
            for role, mode in ROLE_MODES.items():
                body, call = modes[mode]
                (prefix_dir / (role + ".bin")).write_bytes(body)
                prefixes[role] = {**admission.pin(body), "mode": mode, "call": call,
                                  "image": ROLE_PROGRAMS[role], "packer": "retained_request_stdio_packer"}
            (prefix_dir / "hia-worker-admit.bin").write_bytes(prefix)
            prefixes["hia-worker-admit"] = {**admission.pin(prefix), "magic": "HIAWRF01",
                "call": hole, "image": "worker_request", "packer": "worker_request_filter_packer"}
            template_asts = {"stdio": stdio_asts, "worker_filter": filter_asts}
            loaded = {name: admission.pin(selected[name]) for name in sorted(set(guard.module_paths.values()))}
            opened = sorted(guard.opened_inputs)
        finally:
            guard.active = False
            sys.meta_path.remove(guard)
        for name, data in selected.items():
            require(admission.read_regular(materialized / name) == data,
                    "captured request author changed")
    for name, pin in manifest["current_files"].items():
        require(admission.capture(core_root, name, pin) == current[name], "current request source changed")
    for name, pin in manifest["historical_files"].items():
        require(admission.capture(HERE / "historical", name, pin) == retained[name],
                "retained request source changed")
    require(admission.capture_core(core_root, baseline) == before
            and admission.read_regular(HERE / "REQUEST_SOURCE_PINS.json") == manifest_raw
            and admission.read_regular(HERE / "request_author.py") == driver,
            "request source author or complete current Core changed")
    report = {"schema": "hepta.hia.current-retained-read-request-author-replay.v1",
        "status": "CURRENT_REQUEST_AUTHORS_REPRODUCED", "profile": PROFILE, "core": manifest["core"],
        "source_manifest": admission.pin(manifest_raw), "driver": admission.pin(driver),
        "complete_core_source_files": len(before), "complete_core_snapshot": admission.pin(canonical(before)),
        "current_source_inputs": {name: admission.pin(raw) for name, raw in current.items()},
        "retained_source_inputs": {name: admission.pin(raw) for name, raw in retained.items()},
        "current_mcp_author_source_count": 219, "current_public_tool_count": 12,
        "catalog": admission.pin(current[current_author.CATALOG]), "request_adaptation": adaptation,
        "input_schema_migration": schema_migration,
        "programs": programs, "role_programs": ROLE_PROGRAMS, "role_modes": ROLE_MODES,
        "role_prefixes": prefixes, "original_template_asts": template_asts,
        "loaded_author_sources": loaded, "opened_author_inputs": opened,
        "native_target_entries": 0, "elapsed_seconds": time.monotonic() - started,
        **{key: False for key in FALSE_BOUNDARIES}}
    require(len(json.loads(current[current_author.CATALOG])["tools"]) == 12,
            "current public catalog count differs")
    (output / "REPORT.json").write_bytes(canonical(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = qualify(args.core_source_root, args.output)
    print(json.dumps({"status": report["status"], "programs": len(report["programs"]),
                      "roles": len(report["role_programs"]), "native_target_entries": 0},
                     sort_keys=True))


if __name__ == "__main__":
    main()
