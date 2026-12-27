"""Check ordered HIA compilation units against closed, exact Core interfaces.

This profile produces static review evidence only. A joined wire exceeding
the ordinary verifier budget never becomes a VerifiedProgram.
"""
from collections import Counter
from pathlib import Path
import argparse
import os
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bundle import asm, digest, require, Refused, wire
from hepta import hia_program as core

SCHEMA = "hepta.hia.segment-review.v1"
# Extra limits on this experiment, not changes to the assembly or Core gates.
MAX_TOTAL_NODES = core.MAX_NODES * 2
MAX_SEGMENTS = 16


def nodes(value):
    # As in _structure, count values and containers, excluding object keys.
    if type(value) is list:
        return 1 + sum(nodes(x) for x in value)
    if type(value) is dict:
        return 1 + sum(nodes(x) for x in value.values())
    return 1


def parse(part, index):
    """Original byte and node gates apply to every physical input."""
    try:
        parsed = asm._parse_assembly_document(part)
        doc, raw = core._decode(parsed)
        require(doc["functions"], "E_EMPTY_UNIT", unit=index)
        stable = asm._render_assembly_document(doc).encode()
        second = asm._parse_assembly_document(stable)
        require(core._decode(second)[1] == raw, "E_ROUNDTRIP", unit=index)
        return doc, stable, raw
    except (asm.HIAAssemblyRejected, core.HIAProgramRejected) as exc:
        raise Refused(exc.code, unit=index, line=getattr(exc, "line", None),
                      location=getattr(exc, "location", None)) from exc


def shape(doc, index):
    """Validate this segment's real definitions without fake import bodies."""
    local = dict(doc)
    # The public export list belongs to the entire module. Check complete
    # coverage separately. Owner-local shape checks enforce scalar exports.
    if "exports" in doc:
        names = {f["name"] for f in doc["functions"]}
        local["exports"] = [s for s in doc["exports"] if s in names]
    try:
        return core._reference_primitive_structure(local)
    except core.HIAProgramRejected as exc:
        raise Refused(exc.code, unit=index, location=exc.location) from exc


def source_span(part, location):
    """Find the exact UTF-8 range in the original unit after a body error."""
    if not location or location.get("kind") not in {"instruction", "terminator"}:
        return None
    marks = []
    asm._parse_assembly_document(part, locations=marks)
    def matches(row):
        return all(row.get(key) == location.get(key) for key in ("function", "block"))
    rows = [row for row in marks if matches(row)]
    if location["kind"] == "terminator":
        return next((r for r in rows if r["kind"] == "terminator"), None)
    offset = f'/ops/{location["operation"]}'
    for kind, suffix in (("function_reference", offset + "/attrs/function"),
                         ("instruction", offset)):
        for row in rows:
            if row["kind"] == kind and row["path"].endswith(suffix):
                return row
    return None


def choices(parts, candidates):
    """Try only supplied call names at the first failed call. Never select."""
    require(type(candidates) is list and 1 <= len(candidates) <= 8 and
            all(type(c) is str and re.fullmatch("[A-Za-z_][A-Za-z_0-9]{0,127}", c)
                for c in candidates) and len(set(candidates)) == len(candidates), "E_CANDIDATES")
    try:
        review(parts)
    except Refused as exc:
        d = exc.details
        span = d.get("span")
        if exc.code != "E_HIA_CALL" or not span or span["kind"] != "function_reference":
            raise
        failure = dict(code=exc.code, details=d)
    else:
        raise Refused("E_NO_FAILED_CALL")
    index, start, stop = d["unit"], span["byte_start"], span["byte_end"]
    source = parts[index]
    require(0 <= start < stop <= len(source), "E_SPAN")
    results = []
    for name in candidates:
        trial = parts.copy()
        trial[index] = source[:start] + name.encode("ascii") + source[stop:]
        try:
            _, info = review(trial)
        except (Refused, core.HIAProgramRejected) as exc:
            results.append(dict(name=name, accepted=False, code=exc.code))
        else:
            results.append(dict(name=name, accepted=True, review=info,
                                revised_unit_sha256=digest(trial[index])))
    return dict(failure=failure, unit_sha256=digest(source), selected=None, applied=False,
                original_spelling=source[start:stop].decode("utf-8"), candidates=results)


def review(parts):
    """Return a deterministic canonical envelope and a compact receipt."""
    require(type(parts) is list and 1 <= len(parts) <= MAX_SEGMENTS, "E_UNIT_COUNT")
    require(all(type(x) is bytes for x in parts), "E_SOURCE_TYPE")
    require(sum(map(len, parts)) <= core.MAX_BYTES, "E_SOURCE_BYTES")
    segments, functions, owners, blocks = [], {}, {}, {}
    header = None
    total_nodes = total_size = 0
    for i, part in enumerate(parts):
        doc, stable, raw = parse(part, i)
        current = {k: v for k, v in doc.items() if k != "functions"}
        if header is None:
            header = current
        require(header == current, "E_INTERFACE", unit=i)
        count = nodes(doc)
        total_nodes += count
        total_size += len(raw)
        require(total_nodes <= MAX_TOTAL_NODES and total_size <= core.MAX_BYTES,
                "E_SEGMENT_BUDGET", unit=i)
        local, maps = shape(doc, i)
        require(len(functions) + len(local) <= core.MAX_FUNCTIONS, "E_FUNCTION_COUNT", unit=i)
        segments.append(dict(first=len(functions), functions=len(local), nodes=count,
                             core_fragment_sha256=digest(raw), source_sha256=digest(stable),
                             source=stable.decode()))
        for name in local:
            require(name not in owners, "E_DEFINITION", unit=i, function=name, prior=owners.get(name))
            owners[name] = i
        functions.update(local)
        blocks.update(maps)

    exports = header.get("exports", [])
    require(len(set(exports)) == len(exports), "E_EXPORT_DUPLICATE")
    for name in exports:
        require(name in functions, "E_EXPORT_MISSING", function=name)
    interfaces = core._function_interfaces(functions)
    calls = [Counter() for _ in parts]
    sites = 0
    for name, fn in functions.items():
        i = owners[name]
        try:
            core._verify_function(header["schema"], fn, blocks[name], interfaces)
        except core.HIAProgramRejected as exc:
            raise Refused(exc.code, unit=i, function=name, location=exc.location,
                          span=source_span(parts[i], exc.location),
                          related=list(exc.related_values or ())) from exc
        for block in fn["blocks"]:
            for ins in block["ops"]:
                if ins["op"] == "call":
                    sites += 1
                    target = ins["attrs"]["function"]
                    if owners[target] != i:
                        calls[i][target] += 1

    # A single copy per external symbol limits amplification on dense graphs.
    referenced = sorted(set().union(*(set(row) for row in calls)))
    inventory = {}
    for name in referenced:
        fn = functions[name]
        signature = {k: v for k, v in fn.items() if k not in {"entry", "blocks"}}
        inventory[name] = dict(owner=owners[name], signature=signature)
    for record, imports in zip(segments, calls, strict=True):
        record["imports"] = dict(sorted(imports.items()))

    # Independent of segment boundaries. No host snapshot is constructed
    # from caller-supplied dictionaries, and no over-limit result is runnable.
    joined = wire(dict(header, functions=list(functions.values())))[:-1]
    require(len(joined) <= core.MAX_BYTES, "E_CORE_BYTES")
    core_id = digest(joined)
    # For the bounded overlap require the ordinary gate as well. Never
    # reinterpret a failure unrelated to the node limit as a passing review.
    joined_nodes = total_nodes - (len(parts) - 1) * nodes(dict(header, functions=[]))
    whole = "PASS"
    try:
        standard = core.verify_program(joined)
    except core.HIAProgramRejected as exc:
        if exc.code != "E_HIA_LIMIT" or joined_nodes <= core.MAX_NODES:
            raise
        whole = exc.code
    else:
        require(standard.canonical_bytes == joined and joined_nodes <= core.MAX_NODES,
                "E_FULL_MISMATCH")

    body = dict(schema=SCHEMA, header=header, core_sha256=core_id,
                ordinary_verifier=whole, interfaces=inventory, segments=segments)
    raw = wire(body)
    require(len(raw) <= core.MAX_BYTES, "E_ENVELOPE_BYTES")
    # The manifest is itself one bounded JSON value. Validate that a normal
    # reader can replay it even when the aggregate virtual Core is too large.
    require(core._decode(raw)[1] == raw[:-1], "E_MANIFEST")
    summary = dict(schema=SCHEMA, core_sha256=core_id, core_bytes=len(joined), nodes=joined_nodes,
                   package_sha256=digest(raw), interface_sha256=digest(wire(inventory)),
                   functions=len(functions), segments=len(segments), calls=sites,
                   cross_segment_calls=sum(sum(row.values()) for row in calls),
                   imported_symbols=len(inventory), ordinary_verifier=whole,
                   checked_bodies=len(interfaces), issued_verified_program=False, executed=False)
    return raw, summary


def check(raw, expected):
    require(type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected), "E_EXPECTED_CORE")
    require(type(raw) is bytes and len(raw) <= core.MAX_BYTES, "E_ENVELOPE_BYTES")
    doc = core._decode(raw)[0]
    require(type(doc) is dict and doc.get("schema") == SCHEMA, "E_SCHEMA")
    require(doc.get("core_sha256") == expected, "E_EXPECTED_CORE")
    segments = doc.get("segments")
    require(type(segments) is list and 1 <= len(segments) <= MAX_SEGMENTS, "E_UNIT_COUNT")
    require(all(type(r) is dict and type(r.get("source")) is str for r in segments), "E_SOURCE")
    actual, result = review([r["source"].encode() for r in segments])
    require(result["core_sha256"] == expected, "E_CORE_CHANGED")
    require(actual == raw, "E_SEGMENT_ENVELOPE")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("author", "review"):
        sub.add_parser(name).add_argument("units", nargs="+", type=Path)
    repairs = sub.add_parser("choices", allow_abbrev=False)
    repairs.add_argument("--candidate", action="append", required=True)
    repairs.add_argument("units", nargs="+", type=Path)
    chk = sub.add_parser("check", allow_abbrev=False)
    chk.add_argument("file", type=Path)
    chk.add_argument("--expect", required=True)
    args = parser.parse_args()

    def read(path, limit):
        with path.open("rb") as f:
            value = f.read(limit + 1)
        require(len(value) <= limit, "E_INPUT_BYTES")
        return value

    try:
        require(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
                "E_LAUNCH")
        require(not any(k.startswith(("HEPTA_", "HIA_")) and v for k, v in os.environ.items()),
                "E_SELECTION")
        if args.action == "check":
            output = wire(check(read(args.file, core.MAX_BYTES), args.expect))
        else:
            require(len(args.units) <= MAX_SEGMENTS, "E_UNIT_COUNT")
            parts, remaining = [], core.MAX_BYTES
            for path in args.units:
                parts.append(read(path, min(remaining, asm.MAX_SOURCE_BYTES)))
                remaining -= len(parts[-1])
            if args.action == "choices":
                output = wire(choices(parts, args.candidate))
            else:
                raw, summary = review(parts)
                output = raw if args.action == "author" else wire(summary)
        sys.stdout.buffer.write(output)
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        sys.stderr.buffer.write(wire(dict(code=getattr(exc, "code", "E_INPUT"),
                                         details=getattr(exc, "details", {}))))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
