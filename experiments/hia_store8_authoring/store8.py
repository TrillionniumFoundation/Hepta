"""Opt-in experiment. Expand explicit sequences of individual byte stores."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hepta import hia_agent_assembly as asm

_HEADER = "hia-store8.v1"
_NAME = r"[A-Za-z_][A-Za-z_0-9]{0,127}"
_START = re.compile(
    rf"[ \t]*@store8[ \t]+({_NAME})\[(0|[1-9][0-9]{{0,19}}):usize,([1-9][0-9]{{0,2}})\][ \t]+"
)
_ITEM = re.compile(rf"({_NAME})=({_NAME})")


class ExpansionRejected(ValueError):
    """Keep the checker code and an exact item only if it produced that line."""

    def __init__(self, error, pairs):
        self.code = error.code
        self.expanded_line = error.line
        self.item = next((pair.copy() for pair in pairs
                          if error.line in (pair["const_line"], pair["store_line"])), None)
        if self.item is None:
            context = "expanded v2"
        else:
            item = self.item
            context = f'author line {item["line"]}, bytes [{item["byte_start"]},{item["byte_end"]})'
        super().__init__(f"{context}: {error}")


def _expand(raw):
    if type(raw) is not bytes:
        raise TypeError("expected an immutable byte snapshot")
    _, lines = asm._source(raw)
    if not lines[0].startswith(_HEADER + " "):
        raise ValueError("expected hia-store8.v1 on the first line")
    out = []
    pairs = []
    size = 0

    def emit(text):
        nonlocal size
        size += len(text.encode()) + bool(out)
        if len(out) >= asm.MAX_LINES or size > asm.MAX_SOURCE_BYTES:
            raise ValueError("expanded source exceeds the assembly budget")
        out.append(text)

    emit(asm.AUTHORING_HEADER + lines[0][len(_HEADER):])
    start = len(lines[0].encode()) + 1
    for line, row in enumerate(lines[1:], 2):
        offset = start
        start += len(row.encode()) + 1
        if not row.lstrip(" \t").startswith("@"):
            emit(row)
            continue
        # No string literals in a directive. Ordinary v2 lines stay untouched.
        text = row.removesuffix("\r").partition("#")[0].rstrip(" \t")
        header = _START.match(text)
        if not header:
            raise ValueError(f"line {line}: invalid @store8 directive")
        buf, base, count = header.groups()
        base, count = int(base), int(count)
        items = text[header.end():].split(",")
        if len(items) != count or count > asm.MAX_LIST_ITEMS or base + count > 1 << 64:
            raise ValueError(f"line {line}: invalid count or usize range")
        cursor = offset + header.end()
        for index, item in enumerate(items):
            parsed = _ITEM.fullmatch(item)
            if not parsed:
                raise ValueError(f"line {line}, item {index + 1}: expected offset=value")
            # Every character up to and including a valid item is ASCII.
            name, value = parsed.groups()
            pairs.append(dict(line=line, byte_start=cursor, byte_end=cursor + len(item),
                              const_line=len(out) + 1, store_line=len(out) + 2))
            cursor += len(item) + 1
            emit(f"  {name}:usize = const {base + index}")
            emit(f"  _ = buffer.store({buf},{name},{value})")
    if not pairs:
        raise ValueError("expected at least one @store8 directive")
    return "\n".join(out).encode(), pairs


def check(raw, reference=None):
    """Return expanded v2 bytes, canonical v1 bytes and an item-level report."""
    expanded, pairs = _expand(raw)
    try:
        migration = asm.canonicalize_assembly(expanded, source_name="expanded.hepta",
                                              include_provenance=True)
    except asm.HIAAssemblyRejected as error:
        if getattr(error, "source_name", None) != "expanded.hepta":
            raise
        raise ExpansionRejected(error, pairs) from error
    canonical = migration["source"].encode()
    if reference is not None:
        if type(reference) is not bytes:
            raise TypeError("expected an immutable reference snapshot")
        original = asm.assemble_program(reference, source_name="reference.hepta")
        if original.canonical_bytes != asm.assemble_program(canonical).canonical_bytes:
            raise ValueError("reference and expanded Core differ")

    # Index actual instruction nodes, never a search for a repeated operand.
    nodes = migration["normalization_provenance"]["nodes"]
    instructions = {n["source"]["line"]: n for n in nodes if n["kind"] == "instruction"}
    for pair in pairs:
        for op in ("const", "store"):
            node = instructions.get(pair[op + "_line"])
            if node is None:
                raise ValueError("generated instruction has no parser location")
            pair[op + "_path"] = node["path"]
            pair[op + "_canonical_line"] = node["canonical"]["line"]
    report = {
        "schema": "hepta.hia.experiment.store8.v1",
        "author_sha256": sha256(raw).hexdigest(),
        "expanded_sha256": sha256(expanded).hexdigest(),
        "canonical_sha256": sha256(canonical).hexdigest(),
        "core_sha256": migration["core_sha256"],
        "reference_sha256": None if reference is None else sha256(reference).hexdigest(),
        "reference_core_equal": None if reference is None else True,
        "items": pairs,
    }
    return expanded, canonical, report


def _read(path):
    with path.open("rb") as stream:
        return stream.read(asm.MAX_SOURCE_BYTES + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--emit", choices=("report", "v1", "v2"), default="report")
    args = parser.parse_args()
    try:
        reference = _read(args.reference) if args.reference else None
        expanded, canonical, report = check(_read(args.source), reference)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.emit == "report":
        print(json.dumps(report, sort_keys=True, indent=2))
    else:
        sys.stdout.buffer.write(canonical if args.emit == "v1" else expanded)


if __name__ == "__main__":
    main()
