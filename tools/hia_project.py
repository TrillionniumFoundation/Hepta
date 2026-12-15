"""Optional HIA authoring front end for explicitly ordered source fragments.

The existing v1 parser remains the only syntax admission path. The preview
spelling performs two line-local rewrites before that parser. Whole-program
Core verification runs after all declarations have been assembled.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

NAME = r"[A-Za-z_][A-Za-z_0-9]{0,127}"
DEST = rf"([ \t]*{NAME}[ \t]*:[ \t]*{NAME}[ \t]*=[ \t]*)"
VALUE = re.compile(DEST + r"const[ \t]+(0|[1-9][0-9]{0,19})[ \t]*")
CALL = re.compile(DEST + rf"call[ \t]+@({NAME})\(([^()]*)\)[ \t]*")
PREVIEW = "hia-asm.v2-preview"
MAX_PROJECT = 8 << 20


def expand(raw, *, preview=False):
    from hepta.hia_agent_assembly import _source
    _, lines = _source(raw)
    if not preview:
        return raw, []
    seen = False
    changes = []
    for i, original in enumerate(lines):
        line = original.removesuffix("\r")
        if not line.strip(" \t"):
            continue
        if not seen:
            head = line.strip(" \t").split()
            if len(head) != 3 or head[:2] != [PREVIEW, "hepta.hia.program.v8"]:
                raise ValueError(f"line {i+1} requires an explicit {PREVIEW} Core v8 header")
            lines[i] = line.replace(PREVIEW, "hia-asm.v1", 1)
            seen = True
        elif line.lstrip(" \t").startswith("//"):
            lines[i] = ""
        elif m := VALUE.fullmatch(line):
            lines[i] = m[1] + 'const() {"value":' + m[2] + '}'
        elif m := CALL.fullmatch(line):
            lines[i] = m[1] + 'call(' + m[3] + ') {"function":"' + m[2] + '"}'
        else:
            continue
        changes.append(i + 1)
    if not seen:
        raise ValueError("empty HIA preview")
    # Keep the same source line numbers. Expansion must also fit the v1 bounds.
    return "\n".join(lines).encode(), changes


def combine(fragments, *, preview=False):
    from hepta.hia_agent_assembly import _parse_assembly_document
    from hepta.hia_program import verify_program
    from hepta.hia_program_tools import bounded_json_wire
    program = None
    seen = set()
    rows = []
    original = expanded = 0
    for i, raw in enumerate(fragments):
        if i >= 64 or type(raw) is not bytes:
            raise ValueError("expected at most 64 source files")
        original += len(raw)
        if original > MAX_PROJECT:
            raise ValueError("project input exceeds 8 MiB")
        try:
            translated, changes = expand(raw, preview=preview)
            expanded += len(translated)
            if expanded > MAX_PROJECT:
                raise ValueError("expanded project exceeds 8 MiB")
            doc = _parse_assembly_document(translated)
        except ValueError as error:
            raise ValueError(f"file {i+1} {error}") from error
        if doc["schema"] != "hepta.hia.program.v8" or not doc["functions"]:
            raise ValueError(f"file {i+1} requires Core v8 functions")
        if program is None:
            if "exports" not in doc:
                raise ValueError("the first file must explicitly declare exports")
            program = {**doc, "functions": []}
        if doc["module"] != program["module"] or (i and "exports" in doc):
            raise ValueError(f"file {i+1} changes the module or redeclares exports")
        names = [f["name"] for f in doc["functions"]]
        if len(names) != len(set(names)) or seen.intersection(names):
            raise ValueError(f"file {i+1} repeats a function")
        seen.update(names)
        program["functions"].extend(doc["functions"])
        rows.append({"file": i+1, "sha256": sha256(raw).hexdigest(),
                     "v1_sha256": sha256(translated).hexdigest(),
                     "rewritten_lines": changes, "functions": names})
    if not rows:
        raise ValueError("a project requires sources")
    checked = verify_program(bounded_json_wire(program, MAX_PROJECT))
    if len(checked.canonical_bytes) > MAX_PROJECT:
        raise ValueError("canonical Core exceeds the 8 MiB capture limit")
    return checked, {"schema": "hia.project.v1", "preview": preview, "files": rows,
                     "core_sha256": checked.sha256, "source_bytes": original, "v1_bytes": expanded,
                     "operations": sum(len(b["ops"]) for fn in program["functions"] for b in fn["blocks"])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="+", type=Path, help="ordered fragments, exports in first file")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--root", type=Path)
    p.add_argument("--sha256")
    args = p.parse_args()
    if args.root or args.sha256:
        import os
        if not args.root or not args.sha256:
            p.error("use --root and --sha256 together")
        path = Path(__file__).resolve()
        if sys.flags.isolated:
            import hepta
        sys.path.insert(0, str(path.parent.parent))
        from tools.hia_pair_start import command
        argv = command(args.root.resolve(strict=True), args.sha256, "typed")
        if not sys.flags.isolated:
            os.execve(argv[0], [argv[0], "-I", "-B", str(path), *sys.argv[1:]],
                      {"PATH": os.defpath, "LC_ALL": "C.UTF-8"})
        if Path(sys.prefix) != Path(argv[0]).parents[1] or not Path(hepta.__file__).is_relative_to(sys.prefix):
            raise ValueError("the installed Worker environment is required")
    from hepta.hia_agent_store import stable_read
    from hepta.hia_agent_assembly import MAX_SOURCE_BYTES
    core, record = combine((stable_read(f, MAX_SOURCE_BYTES) for f in args.files), preview=args.preview)
    args.output.mkdir(mode=0o700)
    with (args.output / "core.json").open("xb") as file:
        file.write(core.canonical_bytes)
    with (args.output / "sources.json").open("x") as file:
        json.dump(record, file, indent=2)
        file.write("\n")
    print(json.dumps({"core": core.sha256, "operations": record["operations"], "files": len(record["files"])}))


if __name__ == "__main__":
    main()
