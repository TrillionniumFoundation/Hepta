"""Ordered, bounded HIA assembly units with a single whole-program admission."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from hepta import hia_agent_assembly as asm
from hepta.hia_program import MAX_BYTES, verify_program

SCHEMA = "hepta.hia.assembly-bundle.v1"


class Refused(ValueError):
    def __init__(self, code, **details):
        self.code = code
        self.details = details
        super().__init__(code)


def require(condition, code, **details):
    if not condition:
        raise Refused(code, **details)


def wire(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode() + b"\n"


def digest(raw):
    return sha256(raw).hexdigest()


def units(parts, *, canonical=False):
    """Parse bounded units into one candidate. No fragment receives execution authority."""
    require(type(parts) is list and 1 <= len(parts) <= asm.MAX_FUNCTIONS, "E_UNIT_COUNT")
    require(all(type(p) is bytes for p in parts), "E_SOURCE_TYPE")
    require(sum(map(len, parts)) <= asm.MAX_SOURCE_BYTES, "E_SOURCE_BYTES")
    functions = []
    header, spans, seen = None, [], {}
    blocks = ops = 0
    for index, part in enumerate(parts):
        try:
            doc = asm._parse_assembly_document(part)
        except asm.HIAAssemblyRejected as exc:
            raise Refused(exc.code, unit=index, line=getattr(exc, "line", None)) from exc
        rows = doc.pop("functions")
        require(rows, "E_EMPTY_UNIT", unit=index)
        if header is None:
            header = doc
        require(doc == header, "E_INTERFACE", unit=index)
        begin = len(functions)
        require(begin + len(rows) <= asm.MAX_FUNCTIONS, "E_FUNCTION_COUNT")
        for f in rows:
            name = f["name"]
            require(name not in seen, "E_DEFINITION", unit=index, function=name, prior=seen.get(name))
            seen[name] = index
            blocks += len(f["blocks"])
            ops += sum(len(block["ops"]) for block in f["blocks"])
            require(blocks <= asm.MAX_BLOCKS and ops <= asm.MAX_OPERATIONS, "E_INVENTORY")
        functions.extend(rows)
        spans.append((begin, len(functions)))
        if canonical:
            require(part == asm._render_assembly_document(dict(doc, functions=rows)).encode(),
                    "E_SPELLING", unit=index)
    checked = verify_program(dict(header, functions=functions))
    return checked, spans


def partition(checked):
    """Greedy function boundaries. Units repeat the exact schema, module and export list."""
    data = checked.as_dict()
    require(checked.structured_bytes is None and data["schema"] in asm.CORE_SCHEMAS,
            "E_PRIMITIVE_CORE")
    functions = data.pop("functions")
    header = asm._render_assembly_document(dict(data, functions=[])).encode()
    head_lines = header.count(b"\n")
    bodies, group, count = [], [], head_lines
    for fn in functions:
        raw = asm._render_assembly_document(dict(data, functions=[fn])).encode()
        require(raw.startswith(header), "E_HEADER")
        body = raw[len(header):]
        lines = body.count(b"\n")
        # _source splits on LF, including the final empty line.
        require(head_lines + lines < asm.MAX_LINES, "E_FUNCTION_LINES", function=fn["name"])
        if count + lines >= asm.MAX_LINES:
            bodies.append(header + b"".join(group))
            group, count = [], head_lines
        count += lines
        group.append(body)
    if group:
        bodies.append(header + b"".join(group))
    require(sum(map(len, bodies)) <= asm.MAX_SOURCE_BYTES, "E_SOURCE_BYTES")
    return bodies


def envelope(checked, parts, spans):
    data = checked.as_dict()
    fns = data["functions"]
    owners = {fns[i]["name"]: n for n, (start, stop) in enumerate(spans) for i in range(start, stop)}
    by_name = {f["name"]: f for f in fns}
    items = []
    for n, ((start, stop), raw) in enumerate(zip(spans, parts, strict=True)):
        calls = Counter(op["attrs"]["function"] for fn in fns[start:stop]
                        for b in fn["blocks"] for op in b["ops"] if op["op"] == "call")
        imports = []
        for name, sites in sorted(calls.items()):
            if owners[name] == n:
                continue
            signature = {k: v for k, v in by_name[name].items() if k not in ("entry", "blocks")}
            imports.append(dict(owner=owners[name], signature=signature, call_sites=sites))
        items.append(dict(first=start, functions=stop-start, imports=imports, sha256=digest(raw),
                          source=raw.decode("utf-8")))
    return dict(schema=SCHEMA, module=data["module"], core_sha256=checked.sha256, units=items)


def encode(checked):
    parts = partition(checked)
    replayed, spans = units(parts, canonical=True)
    require(replayed.canonical_bytes == checked.canonical_bytes, "E_ROUNDTRIP")
    payload = wire(envelope(replayed, parts, spans))
    require(len(payload) <= MAX_BYTES, "E_BUNDLE_BYTES")
    return payload


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "E_DUPLICATE_KEY")
    return dict(pairs)


def decode(raw, expected):
    require(type(expected) is str and re.fullmatch("[a-f0-9]{64}", expected), "E_EXPECTED_CORE")
    require(type(raw) is bytes and len(raw) <= MAX_BYTES, "E_BUNDLE_BYTES")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(type(obj) is dict and obj.get("schema") == SCHEMA, "E_SCHEMA")
    require(obj.get("core_sha256") == expected, "E_EXPECTED_CORE")
    rows = obj.get("units")
    require(type(rows) is list and 1 <= len(rows) <= asm.MAX_FUNCTIONS, "E_UNIT_COUNT")
    require(all(type(r) is dict and type(r.get("source")) is str for r in rows), "E_UNIT_FORMAT")
    parts = [r["source"].encode("utf-8") for r in rows]
    checked, spans = units(parts, canonical=True)
    require(checked.sha256 == expected, "E_CORE_CHANGED")
    require(parts == partition(checked), "E_PARTITION")
    require(wire(envelope(checked, parts, spans)) == raw, "E_ENVELOPE")
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("export").add_argument("core", type=Path)
    commands.add_parser("author").add_argument("inputs", nargs="+", type=Path)
    for name in ("check", "core"):
        p = commands.add_parser(name)
        p.add_argument("bundle", type=Path)
        p.add_argument("--expect", required=True)
    args = parser.parse_args()

    def bounded(path, limit):
        with path.open("rb") as f:
            data = f.read(limit+1)
        require(len(data) <= limit, "E_INPUT_BYTES")
        return data

    try:
        require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,
                "E_LAUNCH")
        require(not any(k.startswith(("HEPTA_", "HIA_")) and v for k, v in os.environ.items()),
                "E_SELECTION")
        if args.command == "export":
            output = encode(verify_program(bounded(args.core, MAX_BYTES)))
        elif args.command == "author":
            require(len(args.inputs) <= asm.MAX_FUNCTIONS, "E_UNIT_COUNT")
            parts, remain = [], asm.MAX_SOURCE_BYTES
            for path in args.inputs:
                parts.append(bounded(path, remain))
                remain -= len(parts[-1])
            output = encode(units(parts)[0])
        else:
            payload = bounded(args.bundle, MAX_BYTES)
            checked = decode(payload, args.expect)
            output = checked.canonical_bytes if args.command == "core" else wire(dict(
                core_sha256=checked.sha256, bundle_sha256=digest(payload),
                core_bytes=len(checked.canonical_bytes), units=len(json.loads(payload)["units"]),
                executed=False, published=False))
        sys.stdout.buffer.write(output)
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        sys.stderr.buffer.write(wire(dict(code=getattr(exc, "code", "E_INPUT"),
                                         details=getattr(exc, "details", {}))))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
