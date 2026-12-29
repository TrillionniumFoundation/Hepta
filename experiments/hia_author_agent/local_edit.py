# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Project a checked Core edit batch back onto the selected assembly tokens."""
import argparse
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bridge import decode
from rename import LIMIT, digest, invoke, pinned, require, wire

IMAGE = "85ed6b95ca7640afea8ce4dcc4f1752d0f3ae0ef970d0243bb90fde45f82b57b"


def json_ranges(text):
    """Locate top-level member values in the original, already decoded JSON."""
    decoder = json.JSONDecoder()
    i = text.index("{")+1
    while True:
        while text[i].isspace():
            i += 1
        if text[i] == "}":
            return
        key, i = decoder.raw_decode(text, i)
        while text[i].isspace():
            i += 1
        require(text[i] == ":", "attribute separator")
        i += 1
        while text[i].isspace():
            i += 1
        _, end = decoder.raw_decode(text, i)
        yield key, i, end
        i = end
        while text[i].isspace():
            i += 1
        if text[i] == "}":
            return
        require(text[i] == ",", "attribute delimiter")
        i += 1


def changes(raw, node, old, new, site):
    from hepta import hia_agent_assembly as asm
    start = node["byte_start"]
    text = raw[start:node["byte_end"]].decode()
    require(node["kind"] == "instruction" and old["out"] == new["out"], "operation identity")
    edits = []

    def replace(lo, hi, value, field):
        before = text[lo:hi]
        if value == before:
            return
        require(0 <= lo < hi <= len(text) and value and "\n" not in value and "\r" not in value,
                "replacement spelling")
        edits.append(dict(site=site, path=node["path"], field=field,
                          line=node["line"], column=node["column"]+lo, end_column=node["column"]+hi,
                          byte_start=start+len(text[:lo].encode()), byte_end=start+len(text[:hi].encode()),
                          before=before, after=value))

    def explicit():
        # The argument/attribute shape changed. Keep the entire assignment
        # prefix and the physical suffix including the original comment.
        rhs = new["op"] + "(" + ",".join(new["args"]) + ")"
        if new["attrs"]:
            rhs += " " + wire(new["attrs"]).decode()
        pos = text.index("=")+1
        while text[pos].isspace():
            pos += 1
        replace(pos, len(text), rhs, "rhs")
        return edits

    if len(old["args"]) != len(new["args"]) or set(old["attrs"]) != set(new["attrs"]):
        return explicit()
    short_const = asm._SHORT_CONST.fullmatch(text)
    short_call = asm._SHORT_CALL.fullmatch(text)
    if short_const:
        if new["op"] != "const":
            return explicit()
        replace(*short_const.span(2), wire(new["attrs"]["value"]).decode(), "attrs/value")
    else:
        match = short_call or asm._INSTRUCTION.fullmatch(text)
        require(match is not None, "instruction syntax")
        if short_call:
            if new["op"] != "call":
                return explicit()
            replace(*match.span(2), new["attrs"]["function"], "attrs/function")
        else:
            replace(*match.span(2), new["op"], "op")
            if wire(old["attrs"]) != wire(new["attrs"]):
                for key, lo, hi in json_ranges(match[4]):
                    value = wire(new["attrs"][key])
                    if wire(old["attrs"][key]) != value:
                        replace(match.start(4)+lo, match.start(4)+hi, value.decode(), "attrs/"+key)
        operands = list(re.finditer(asm._NAME, match[3]))
        require([m[0] for m in operands] == old["args"], "operand spellings")
        for index, item in enumerate(operands):
            replace(match.start(3)+item.start(), match.start(3)+item.end(),
                    new["args"][index], "args/"+str(index))
    return edits


def splice(tool, raw, edits):
    """The HIA operator checks preimages and original coordinates before copying."""
    head = bytearray(struct.pack("<Q", len(raw)) + raw)
    expected = bytearray()
    inverse = []
    cursor = 0
    for edit in edits:
        start, end = edit["byte_start"], edit["byte_end"]
        before, after = edit["before"].encode(), edit["after"].encode()
        require(cursor <= start < end <= len(raw) and raw[start:end] == before and after, "text span")
        head.extend(struct.pack("<3Q", start, len(before), len(after)) + before + after)
        expected.extend(raw[cursor:start])
        inverse.append(dict(byte_start=len(expected), byte_end=len(expected)+len(after),
                            before=edit["after"], after=edit["before"]))
        expected.extend(after)
        cursor = end
    expected.extend(raw[cursor:])
    require(edits and len(head) <= LIMIT and len(expected) <= LIMIT, "local packet bytes")
    actual = invoke(tool, head)
    require(actual == expected, "native edit disagreement")
    return actual, inverse


def preview(tool, raw, original, requests):
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map, declared_assembly_header
    from hepta.hia_edit_batch import apply_batch, prepare_batch
    pinned(tool, IMAGE)
    require(digest(raw) == original, "stale_source")
    require(type(requests) is list and 1 <= len(requests) <= 16, "expected 1..16 edits")
    selections, edits = [], []
    for i, req in enumerate(requests):
        require(type(req) is dict and set(req) == {"function", "block", "output", "changes"} and
                type(req["changes"]) is dict and req["changes"] and
                set(req["changes"]) <= {"op", "args", "attrs"}, "edit fields")
        selections.append(dict(function=req["function"], block=req["block"], output=req["output"],
                               fields=sorted(req["changes"])))
        edits.append(dict(site=i, changes=req["changes"]))
    admitted, locations = assemble_program_with_map(raw)
    query = prepare_batch(admitted, selections)
    target, receipt = apply_batch(admitted, query, dict(edits=edits))
    require(receipt["edit_batch"]["entire_module_reverified"] and
            not receipt["edit_batch"]["intermediate_candidates_admitted"], "batch recheck")
    paths = {n["path"]: n for n in locations["nodes"] if n["kind"] == "instruction"}
    old, new = admitted.as_dict(), target.as_dict()
    indexes = {(fn["name"], block["id"]): (fi, bi) for fi, fn in enumerate(old["functions"])
               for bi, block in enumerate(fn["blocks"])}
    patches = []
    for site in query["sites"]:
        nested = site["query"]
        select = nested["selector"]
        fi, bi = indexes[select["function"], select["block"]]
        i = nested["context"]["operation_index"]
        path = f"/functions/{fi}/blocks/{bi}/ops/{i}"
        a, b = [doc["functions"][fi]["blocks"][bi]["ops"][i] for doc in (old, new)]
        require(a == nested["context"]["operation"] and wire(a) != wire(b), "unchanged site")
        results = changes(raw, paths[path], a, b, site["site"])
        require(results, "empty projection")
        patches.extend(results)
    patches.sort(key=lambda item: item["byte_start"])
    changed, inverse = splice(tool, raw, patches)
    undone, _ = splice(tool, changed, inverse)
    pinned(tool, IMAGE)
    require(undone == raw, "inverse mismatch")
    final = assemble_program(changed)
    require(final.canonical_bytes == target.canonical_bytes and
            declared_assembly_header(changed) == declared_assembly_header(raw), "unexpected Core change")
    return dict(schema="hepta.experimental.hia.local-edit.v1", version=declared_assembly_header(raw),
                source=changed.decode(), original_sha256=original, source_sha256=digest(changed),
                original_core_sha256=admitted.sha256, core_sha256=final.sha256, editor_sha256=IMAGE,
                edits=patches, inverse=inverse, batch=receipt["edit_batch"],
                untouched_bytes_preserved=True, exact_inverse=True, formatting_normalized=False,
                equivalence_proved=False, requires_review=True, inputs_executed=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "editor", "edits"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--source-sha256")
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    data = sys.stdin.buffer.read(LIMIT+1)
    try:
        result = preview(args.editor.resolve(strict=True), data,
                         args.source_sha256 if args.source_sha256 is not None else digest(data),
                         decode(args.edits.read_bytes()))
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    except ValueError as exc:
        raise SystemExit(str(exc))
