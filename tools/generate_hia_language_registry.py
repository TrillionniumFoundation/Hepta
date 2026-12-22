#!/usr/bin/env python3
"""Generate/check the common language, target, proof and MCP projections."""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_language_registry import language_registry, mcp_schema_projection, render_language_reference

CAPACITY_START = "<!-- BEGIN GENERATED HIA COMPILER CAPACITY -->"
CAPACITY_END = "<!-- END GENERATED HIA COMPILER CAPACITY -->"


def render_compiler_capacity(root=ROOT):
    """Count the admitted checked-in sources, without producing native code."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_selfhost import SOURCE_FILES, KEYWORD_COMPONENT_SOURCES
    from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS
    sources = (("Classic compiler", SOURCE_FILES[0]),
               ("Keyword semantic compiler", dict(KEYWORD_COMPONENT_SOURCES)["semantic"]))
    limits = (MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS)
    lines = [CAPACITY_START,
        "This source inventory is generated from the current checked-in assembly; "
        "it is separate from the pinned historical execution observations below.", "",
        "| Source | Functions / limit | Blocks / limit | Operations / limit | Source SHA-256 |",
        "| --- | --- | --- | --- | --- |"]
    for label, name in sources:
        raw = (root / name).read_bytes()
        functions = assemble_program(raw).as_dict()["functions"]
        blocks = [block for function in functions for block in function["blocks"]]
        counts = (len(functions), len(blocks), sum(len(block["ops"]) for block in blocks))
        lines.append("| [" + label + "](../" + name + ") | "
            + " | ".join(f"{count:,} / {limit:,}" for count, limit in zip(counts, limits))
            + " | `" + sha256(raw).hexdigest() + "` |")
    lines += ["", "Limits are per compiler image. Counts describe source capacity, "
        "not self-generation, compiler correctness or current installed qualification. "
        "Run `python tools/generate_hia_language_registry.py --check` to detect source/statistic drift.",
        CAPACITY_END]
    return "\n".join(lines)


def update_compiler_capacity(current, root=ROOT):
    if current.count(CAPACITY_START) != 1 or current.count(CAPACITY_END) != 1:
        raise ValueError("CURRENT must contain one compiler-capacity projection block")
    prefix, rest = current.split(CAPACITY_START)
    _old, suffix = rest.split(CAPACITY_END)
    return prefix + render_compiler_capacity(root) + suffix


def outputs():
    return {
        "docs/HIA_LANGUAGE_REGISTRY.json": json.dumps(language_registry(), indent=2, sort_keys=True) + "\n",
        "docs/HIA_MCP_SCHEMA_PROJECTION.json": json.dumps(mcp_schema_projection(), indent=2, sort_keys=True) + "\n",
        "docs/HIA_LANGUAGE_REGISTRY.md": render_language_reference(),
        "docs/CURRENT.md": update_compiler_capacity((ROOT / "docs/CURRENT.md").read_text(encoding="utf-8"))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    stale = []
    for name, text in outputs().items():
        path = ROOT / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8")
    if stale:
        print("Language registry drift: " + ", ".join(stale), file=sys.stderr)
        return 1
    print("Language registry checked" if args.check else "Language registry generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
