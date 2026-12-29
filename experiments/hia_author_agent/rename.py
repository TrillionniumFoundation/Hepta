# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""SSA rename with source-preserving HIA splicing and an independent Core check."""
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bridge import LIMIT, REQUEST_LIMIT, bounded, decode, digest, pinned, require, wire

SCHEMA = "hepta.experimental.hia.rename.v1"
SOURCE = "94fe113d0e6269632cfca215d9e6121e01d953cb70b9d888e065b8bae7916d92"
COMPILER = "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db"
EDITOR = "811acc3eeb6b5c4d2927819dc2964faaa2ebe43225b200fe80f1b3f02cfe4ecb"
FIELDS = {
    "describe": (),
    "bindings": ("source", "function"),
    "rename": ("source", "source_sha256", "function", "mapping"),
}
EXAMPLE = """hia-asm.v2 hepta.hia.program.v9 learn
exports(blend)
fn blend(x:u8,y:u8) -> (u8) effects() entry(start)
block start(*)
    v:u8 = int.sub.wrap(x,y)  # x and y are input positions
    ret(v)
end
"""


def request(tool, **arguments):
    return dict(schema=SCHEMA, tool=tool, arguments=arguments)


def describe():
    example = dict(source=EXAMPLE, function="blend")
    return dict(fields=FIELDS, mapping="simultaneous, within one function, 1 to 256 bindings",
                surface=["hia-asm.v1", "hia-asm.v2"], core=["v6", "v7", "v8", "v9"],
                ranges="half-open UTF-8 byte offsets in the original source",
                max_packet_bytes=LIMIT, write_source_files=False, execute_input=False,
                examples=[request("bindings", **example),
                          request("rename", **example, source_sha256=digest(EXAMPLE.encode()),
                                  mapping={"x": "y", "y": "x", "v": "difference"})])


def function(doc, name):
    for f in doc["functions"]:
        if f["name"] == name:
            return f
    raise ValueError("unknown function")


def bindings(fn):
    # SSA definitions are unique throughout a function. Entry block
    # parameters repeat the signature, including after (*) expansion.
    rows = []
    for b in fn["blocks"]:
        for p in b["params"]:
            rows.append(dict(**p, block=b["id"], kind="formal" if b["id"] == fn["entry"]
                             else "block_parameter"))
        for op in b["ops"]:
            for p in op["out"]:
                rows.append(dict(**p, block=b["id"], kind="instruction_result"))
    return rows


def check_mapping(rows, mapping):
    require(type(mapping) is dict and 1 <= len(mapping) <= 256, "expected 1..256 renamings")
    names = {item["name"] for item in rows}
    for old, new in mapping.items():
        require(old in names, "unknown SSA value")
        require(type(new) is str and re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]{0,127}", new)
                and not new.startswith("__hia_"), "invalid SSA name")
        require(old != new, "unchanged SSA name")
    require(len(names) == len({mapping.get(k, k) for k in names}), "SSA name collision")


def expected_core(program, fn_name, mapping):
    """Rename by Core structure independently of token spans."""
    from hepta.hia_program import verify_program
    doc = program.as_dict()
    fn = function(doc, fn_name)

    def changed(name):
        return mapping.get(name, name)

    def declarations(items):
        for row in items:
            row["name"] = changed(row["name"])

    def references(parent, field):
        parent[field] = [changed(x) for x in parent[field]]

    declarations(fn["params"])
    if "return_loans" in fn:
        references(fn, "return_loans")
    for b in fn["blocks"]:
        declarations(b["params"])
        for op in b["ops"]:
            references(op, "args")
            declarations(op["out"])
        term = b["term"]
        if term["op"] == "ret":
            references(term, "values")
        elif term["op"] == "jump":
            references(term, "args")
        elif term["op"] == "branch":
            term["cond"] = changed(term["cond"])
            for arm in ("then", "else"):
                references(term[arm], "args")
        else:
            require(term["op"] == "trap", "unknown terminator")
    return verify_program(doc)


def prepare(raw, locations, name, mapping):
    # (*) introduces virtual definitions whose original spelling is the
    # function parameter. Its star never participates in a replacement.
    selected = []
    for row in locations["nodes"]:
        if (row.get("function") == name and
                row["kind"] in ("value_definition", "value_use", "returned_loan_origin")
                and row.get("value") in mapping):
            selected.append(row)
    packet = bytearray(struct.pack("<Q", len(raw)) + raw)
    reference = bytearray()
    edits = []
    cursor = 0
    for row in sorted(selected, key=lambda node: node["byte_start"]):
        start, end, old = row["byte_start"], row["byte_end"], row["value"]
        require(cursor <= start < end <= len(raw), "overlapping source ranges")
        token = raw[start:end]
        if row["kind"] == "returned_loan_origin":
            require(decode(b'"' + token + b'"') == old, "loan origin span mismatch")
        else:
            require(token == old.encode(), "identifier span mismatch")
        value = mapping[old].encode()
        packet.extend(struct.pack("<3Q", start, end, len(value)))
        packet.extend(value)
        reference.extend(raw[cursor:start])
        reference.extend(value)
        edits.append(dict(path=row["path"], kind=row["kind"], start=start, end=end,
                          before=token.decode(), after=mapping[old]))
        cursor = end
        require(len(packet) <= LIMIT and len(reference) <= LIMIT, "rename byte budget")
    reference.extend(raw[cursor:])
    require(edits and len(reference) <= LIMIT, "missing edits or result exceeds budget")
    return bytes(packet), bytes(reference), edits


def invoke(tool, packet):
    process = subprocess.run([tool], input=packet, capture_output=True, timeout=60, env={"PATH": ""})
    require(process.returncode == 0 and not process.stderr and process.stdout, "native refusal")
    return process.stdout


def build(root, compiler, editor):
    require(sys.flags.isolated and sys.dont_write_bytecode, "use python3 -IB")
    require(not any(x.startswith("HEPTA_") for x in os.environ), "clean HEPTA_ environment required")
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    src = pinned(HERE / "rename.hepta", SOURCE)
    pinned(compiler, COMPILER)
    assemble_program(src)
    image = invoke(compiler, src)
    require(digest(image) == EDITOR, "rename editor identity")
    with editor.open("xb") as output:
        output.write(image)
    editor.chmod(0o500)


def dispatch(editor, item):
    from hepta.hia_agent_assembly import assemble_program_with_map, assemble_program
    require(type(item) is dict and set(item) == {"schema", "tool", "arguments"}
            and item["schema"] == SCHEMA, "expected " + SCHEMA)
    tool, args = item["tool"], item["arguments"]
    require(type(tool) is str and tool in FIELDS and type(args) is dict
            and set(args) == set(FIELDS[tool]), "unknown tool or argument set")
    if tool == "describe":
        return describe()
    raw = bounded(args["source"])
    name = args["function"]
    if tool == "rename":
        require(args["source_sha256"] == digest(raw), "stale source")
    original, locations = assemble_program_with_map(raw)
    rows = bindings(function(original.as_dict(), name))
    if tool == "bindings":
        return dict(source_sha256=digest(raw), core_sha256=original.sha256,
                    function=name, bindings=rows)
    mapping = args["mapping"]
    check_mapping(rows, mapping)
    expected = expected_core(original, name, mapping)
    packet, reference, edits = prepare(raw, locations, name, mapping)
    pinned(editor, EDITOR)
    candidate = invoke(editor, packet)
    require(candidate == reference, "native edit differs")
    actual = assemble_program(candidate)
    require(actual.canonical_bytes == expected.canonical_bytes, "unexpected Core change")
    inverse = {new: old for old, new in mapping.items()}
    restored = expected_core(actual, name, inverse)
    require(restored.canonical_bytes == original.canonical_bytes, "inverse Core mismatch")
    return dict(source=candidate.decode(), source_sha256=digest(candidate),
                original_sha256=digest(raw), original_core_sha256=original.sha256,
                core_sha256=actual.sha256, function=name, mapping=mapping, edits=edits,
                alpha_checked=True, editor=EDITOR, executed_input=False)


def respond(editor, line):
    try:
        return wire(dict(schema=SCHEMA, ok=True, result=dispatch(editor, decode(line))))
    except (ValueError, TypeError, KeyError, IndexError, RecursionError, OverflowError,
            subprocess.TimeoutExpired) as error:
        return wire(dict(schema=SCHEMA, ok=False, error=dict(
            code=getattr(error, "code", "E_RENAME"), message=str(error)[:2048])))


def main():
    if sys.argv[1:] == ["--describe"]:
        print(wire(describe()).decode())
        return
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 -IB rename.py HEPTA_ROOT FRAMES_COMPILER | --describe")
    with TemporaryDirectory() as temp:
        editor = Path(temp) / "rename"
        build(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True), editor)
        while raw := sys.stdin.buffer.readline(REQUEST_LIMIT + 1):
            sys.stdout.buffer.write(respond(editor, raw) + b"\n")
            sys.stdout.buffer.flush()
            if len(raw) > REQUEST_LIMIT:
                return


if __name__ == "__main__":
    main()
