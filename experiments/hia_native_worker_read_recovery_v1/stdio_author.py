"""Author eight explicit retained-read Linux transports from current Core.

The seven single-image modes are closed below. The original Journal adapter
retains its two-image protocol. This module constructs complete HIA packers
and exact fixed transport prefixes; it creates no Worker installation subject.
"""
from __future__ import annotations

import argparse
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile
import time

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_author

HERE = Path(__file__).resolve().parent
SCHEMA = "hepta.hia.current-retained-read-stdio-author.v1"
STDIO = "tools/generate_hia_mcp_stdio_packer.py"
JOURNAL = "tools/generate_hia_journal_stdio_packer.py"
TEMPLATES = (STDIO, JOURNAL)
ROLE_MODES = {
    "hia-agent-read-page": 4,
    "hia-agent-read-request": 16,
    "hia-agent-store-unique": 17,
    "hia-agent-journal-cost": 21,
    "hia-agent-read-effect": 23,
    "hia-agent-store-ready": 24,
    "hia-agent-journal-read-workflow": 25,
}
MODES = tuple(ROLE_MODES.values())
JOURNAL_ROLE = "hia-agent-journal"
FALSE_BOUNDARIES = (
    "whole_worker_release_qualified", "ordinary_mcp_worker_qualified",
    "subject_publication_authorized", "cold_qualified",
    "installed_worker_qualified", "release_or_recovery_qualified",
)
STDIO_FUNCTIONS = ("elf_prefix", "resolve", "template", "store_unique_template", "read_reactor_template")


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def template_namespace(raw):
    tree = ast.parse(raw)
    assignments = [node for node in tree.body if isinstance(node, ast.Assign)]
    require(all(len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                for node in assignments), "template constants changed shape")
    names = [node.targets[0].id for node in assignments]
    require(len(set(names)) == len(names), "template constants are ambiguous")
    functions = []
    for name in STDIO_FUNCTIONS:
        selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
        require(len(selected) == 1, "template definition differs: " + name)
        functions.append(selected[0])
    # These are the original complete declaration ASTs. Import statements and
    # the broad original packer renderer are not installed in this namespace.
    scope = {"struct": struct, "__name__": "captured_retained_read_transport_templates"}
    module = ast.Module(body=copy.deepcopy(assignments + functions), type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), "retained-original:" + STDIO, "exec"), scope)
    require(scope.get("MAGIC") == int.from_bytes(b"HIAMCPK1", "little")
            and {role.removeprefix("hia-agent-"): mode for role, mode in ROLE_MODES.items()}
                == {role.removeprefix("hia-agent-"): scope["MODES"].get(role.removeprefix("hia-agent-"))
                    for role in ROLE_MODES},
            "retained-read transport mode vocabulary differs")
    identities = {node.name: admission.pin(ast.dump(node, include_attributes=False).encode())
                  for node in functions}
    return scope, identities


def closed_template(scope, mode):
    require(type(mode) is int and mode in MODES, "outside the explicit seven-mode transport profile")
    prefix, hole = scope["template"](mode)
    require(type(prefix) is bytes and len(prefix) > 176 and prefix[:7] == b"\x7fELF\x02\x01\x01"
            and type(hole) is int and 176 <= hole <= len(prefix) - 4
            and prefix[hole - 1] == 0xe8 and prefix[hole:hole + 4] == bytes(4),
            "retained transport has an invalid call boundary")
    return prefix, hole


def closed_packer_source(scope, *, writes, helper_source, limit):
    require(type(limit) is int and limit == 1 << 20, "current packer bound differs")
    parts = [f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    count = length(s)
    if count <= 16 or count > {16 + limit} or read_word(s, 0) != {scope["MAGIC"]}:
        return 4294967295
    mode = read_word(s, 8)
''']
    prefixes = {}
    for mode in MODES:
        parts.append(f"    if mode == {mode}:\n        return pack_{mode}(s, o)\n")
    parts.append("    return 4294967295\n")
    for mode in MODES:
        prefix, hole = closed_template(scope, mode)
        prefixes[mode] = (prefix, hole)
        parts.append(f'''
def pack_{mode}(s:readbuf, o:mutbuf) -> u32:
    size = {len(prefix)} + length(s) - 16
    if length(o) < size:
        return 4294967294
''')
        parts.append(writes(prefix))
        parts.append(f'''    put_word(o, 96, size)
    put_word(o, 104, size)
    put_four(o, {hole}, {len(prefix) - hole - 4})
    i = 16
    while i < length(s):
        store(o, {len(prefix)} + i - 16, byte(s, i))
        i = i + 1
    return size
''')
    require(helper_source.count("\ndef read_word(") == 1, "current packer helper boundary differs")
    parts.append(helper_source[helper_source.index("\ndef read_word("):])
    return "".join(parts), prefixes


def journal_source(raw, stdio, *, render_assembly, document, writes, helper_source, limit):
    tree = ast.parse(raw)
    nodes = []
    for name in ("SOURCE", "MAGIC"):
        values = [node for node in tree.body if isinstance(node, ast.Assign)
                  and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                  and node.targets[0].id == name]
        require(len(values) == 1, "Journal packer constant differs")
        nodes.extend(values)
    for name in ("template", "render"):
        values = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
        require(len(values) == 1, "Journal packer function differs")
        nodes.extend(values)
    scope = {"struct": struct, "elf_prefix": stdio["elf_prefix"], "resolve": stdio["resolve"],
             "render_assembly": render_assembly, "document": document, "writes": writes,
             "source_program": lambda: helper_source, "LIMIT": limit}
    module = ast.Module(body=copy.deepcopy(nodes), type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), "retained-original:" + JOURNAL, "exec"), scope)
    require(scope["MAGIC"] == int.from_bytes(b"HIAJPK01", "little"), "Journal pack magic differs")
    prefix, holes = scope["template"]()
    require(type(prefix) is bytes and prefix[:7] == b"\x7fELF\x02\x01\x01"
            and type(holes) is tuple and len(holes) == 2 and len(set(holes)) == 2
            and all(type(h) is int and 176 <= h <= len(prefix) - 4
                    and prefix[h - 1] in (0xe8, 0xe9) and prefix[h:h + 4] == bytes(4)
                    for h in holes),
            "Journal packer has an invalid two-image call boundary")
    identities = {node.name: admission.pin(ast.dump(node, include_attributes=False).encode())
                  for node in nodes if isinstance(node, ast.FunctionDef)}
    return scope["render"]().encode(), prefix, holes, identities


def qualify(core_root, output):
    core_root, output = Path(core_root), Path(output)
    original, original_raw, baseline, current, retained = current_author.load_inputs(core_root)
    before = admission.capture_core(core_root, baseline)
    raw = admission.read_regular(HERE / "STDIO_SOURCE_PINS.json")
    manifest = json.loads(raw, object_pairs_hook=admission.unique_object)
    require(manifest.get("schema") == SCHEMA and manifest.get("core") == original["core"]
            and manifest.get("historical") == original["historical"]
            and manifest.get("role_modes") == ROLE_MODES
            and manifest.get("journal_role") == JOURNAL_ROLE
            and tuple(manifest.get("historical_files", {})) == TEMPLATES
            and all(manifest.get(key) is False for key in FALSE_BOUNDARIES),
            "explicit retained-read stdio source profile differs")
    historical = {name: admission.capture(HERE / "historical", name, manifest["historical_files"][name])
                  for name in TEMPLATES}
    driver = admission.read_regular(HERE / "stdio_author.py")
    output.mkdir(mode=0o700)
    prefixes_out = output / "prefixes"
    prefixes_out.mkdir(mode=0o700)
    capture_raw = current[current_author.CAPTURE_AUTHOR]
    capture_scope = {"__name__": "captured_stdio_author_loader", "__file__": str(
        core_root / current_author.CAPTURE_AUTHOR)}
    exec(compile(capture_raw, str(core_root / current_author.CAPTURE_AUTHOR), "exec"), capture_scope)
    template_scope, original_asts = template_namespace(historical[STDIO])
    programs, prefixes = {}, {}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="hia-current-read-stdio-") as temporary:
        materialized = Path(temporary)
        for name, data in current.items():
            target = materialized / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
            target.chmod(0o644)
        guard = capture_scope["CapturedAuthors"](materialized, current, capture_scope["ABSENT"])
        guard.install()
        try:
            from hepta.hia_agent_assembly import render_assembly, assemble_program
            from tools.generate_hia_agent_stdio import document, writes
            from tools.generate_hia_core_json_cli import LIMIT, source_program
            helpers = source_program()
            body, transport_prefixes = closed_packer_source(template_scope, writes=writes,
                                                           helper_source=helpers, limit=LIMIT)
            stdio_raw = render_assembly(document(body, "retained_read_stdio_packer")).encode()
            journal_raw, prefix, holes, journal_asts = journal_source(
                historical[JOURNAL], template_scope, render_assembly=render_assembly,
                document=document, writes=writes, helper_source=helpers, limit=LIMIT)
            for symbol, data in (("retained_read_stdio_packer", stdio_raw),
                                 ("agent_journal_stdio_packer", journal_raw)):
                canonical = assemble_program(data).as_dict()
                require(render_assembly(canonical).encode() == data,
                        "complete stdio packer canonical Core roundtrip differs")
                programs[symbol] = {**admission.pin(data), "schema": canonical["schema"],
                                    "functions": len(canonical["functions"])}
                with (output / (symbol + ".hepta")).open("xb") as stream:
                    stream.write(data)
            for role, mode in ROLE_MODES.items():
                transport, call = transport_prefixes[mode]
                with (prefixes_out / (role + ".bin")).open("xb") as stream:
                    stream.write(transport)
                prefixes[role] = {"mode": mode, "prefix": admission.pin(transport), "calls": [call],
                                  "images": [current_author.ROLE_PROGRAMS[role]]}
            with (prefixes_out / (JOURNAL_ROLE + ".bin")).open("xb") as stream:
                stream.write(prefix)
            prefixes[JOURNAL_ROLE] = {
                "mode": "journal-two-image-v1", "prefix": admission.pin(prefix), "calls": list(holes),
                "images": ["agent_journal", "agent_journal_transport"]}
            loaded = {name: admission.pin(current[name])
                      for name in sorted(set(guard.module_paths.values()))}
            opened = sorted(guard.opened_inputs)
        finally:
            guard.active = False
            sys.meta_path.remove(guard)
        for name, data in current.items():
            require(admission.read_regular(materialized / name) == data, "captured current author changed")
    for name, expected in original["current_files"].items():
        require(admission.capture(core_root, name, expected) == current[name], "current stdio author changed")
    for name, expected in original["historical_files"].items():
        require(admission.capture(HERE / "historical", name, expected) == retained[name],
                "retained current read author changed")
    for name, expected in manifest["historical_files"].items():
        require(admission.capture(HERE / "historical", name, expected) == historical[name],
                "retained transport template changed")
    require(admission.capture_core(core_root, baseline) == before,
            "complete Core source changed during stdio authoring")
    require(admission.read_regular(HERE / "STDIO_SOURCE_PINS.json") == raw
            and admission.read_regular(HERE / "SOURCE_PINS.json") == original_raw
            and admission.read_regular(HERE / "stdio_author.py") == driver,
            "retained-read stdio profile or driver changed")
    report = {
        "schema": "hepta.hia.current-retained-read-stdio-author-replay.v1",
        "status": "CURRENT_READ_STDIO_AUTHORED", "core": original["core"],
        "source_manifest": admission.pin(raw), "driver": admission.pin(driver),
        "current_author_manifest": admission.pin(original_raw),
        "complete_core_source_files": len(before),
        "complete_core_snapshot": admission.pin(current_author.json_bytes(before)),
        "historical_templates": {name: admission.pin(data) for name, data in historical.items()},
        "original_template_asts": original_asts, "original_journal_template_asts": journal_asts,
        "loaded_current_sources": loaded, "opened_current_inputs": opened,
        "programs": programs, "role_prefixes": prefixes, "role_modes": ROLE_MODES,
        "native_target_entries": 0, "elapsed_seconds": time.monotonic() - started,
        **{key: False for key in FALSE_BOUNDARIES},
    }
    with (output / "REPORT.json").open("xb") as stream:
        stream.write(current_author.json_bytes(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = qualify(args.core_source_root, args.output)
    print(json.dumps({"status": report["status"], "packer_programs": len(report["programs"]),
                      "role_transports": len(report["role_prefixes"]),
                      "whole_worker_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
