# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Locate assembly version and closed-block SSA mistakes without admitting an invalid module."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rename import LIMIT, digest, require, wire

PAGE = 64


def lines(raw):
    offset = 0
    for number, row in enumerate(raw.split(b"\n"), 1):
        yield number, offset, row.removesuffix(b"\r").decode()
        offset += len(row)+1


def marker(raw):
    for number, offset, text in lines(raw):
        token = text.lstrip(" \t")
        if not token or token.startswith("#"):
            continue
        if re.match(r"hia-asm\.v1(?=\s|$)", token):
            indent = len(text)-len(token)
            return dict(line=number, column=indent+1, end_column=indent+11,
                        byte_start=offset+indent, byte_end=offset+indent+10,
                        before="hia-asm.v1", after="hia-asm.v2")
        break
    return None


def legacy_sites(raw, asm):
    for line, offset, text in lines(raw):
        def point(kind, start, stop):
            return dict(kind=kind, line=line, column=start+1, end_column=stop+1,
                        byte_start=offset+len(text[:start].encode()),
                        byte_end=offset+len(text[:stop].encode()))
        cleaned = asm._without_comment(text)
        if len(cleaned) < len(text):
            pound = text.find("#", len(cleaned))
            require(pound >= 0, "comment span")
            yield point("v2_comment", pound, pound+1)
        core = cleaned.strip(" \t")
        indent = len(cleaned)-len(cleaned.lstrip(" \t"))
        header = asm._BLOCK.fullmatch(core)
        if header and header[2].strip() == "*":
            at = indent+core.index("*")
            yield point("v2_entry", at, at+1)
        for kind, syntax in (("v2_const", asm._SHORT_CONST), ("v2_call", asm._SHORT_CALL)):
            match = syntax.fullmatch(core)
            if match:
                yield point(kind, indent+match.start(2), indent+match.end(2))


def span(node):
    return {key: node[key] for key in ("line", "column", "end_column", "byte_start", "byte_end",
                                      "function", "block", "value", "path") if key in node}


def binding_notes(document, locations):
    nodes = {node["path"]: node for node in locations}
    functions = defaultdict(list)
    for fi, fn in enumerate(document["functions"]):
        functions[fn["name"]].append(fi)
    for fi, fn in enumerate(document["functions"]):
        base = f"/functions/{fi}"
        if len(functions[fn["name"]]) > 1:
            yield dict(kind="duplicate_function", **span(nodes[base]))
        definitions = defaultdict(list)
        parameters = defaultdict(list)
        by_block = defaultdict(list)
        for j, p in enumerate(fn["params"]):
            parameters[p["name"]].append(nodes[f"{base}/params/{j}"])
        for values in parameters.values():
            if len(values) > 1:
                for node in values:
                    yield dict(kind="duplicate_formal", **span(node))
        for bi, block in enumerate(fn["blocks"]):
            path = f"{base}/blocks/{bi}"
            by_block[block["id"]].append(nodes[path])
            entry = block["id"] == fn["entry"]
            if entry and fn["params"] != block["params"]:
                for i in range(max(len(fn["params"]), len(block["params"]))):
                    formal = fn["params"][i] if i < len(fn["params"]) else None
                    actual = block["params"][i] if i < len(block["params"]) else None
                    if formal != actual:
                        expected = nodes[f"{base}/params/{i}"] if formal else nodes[base]
                        got = nodes[f"{path}/params/{i}"] if actual else nodes[path]
                        yield dict(kind="entry_mismatch", index=i, formal=formal, actual=actual,
                                   expected_at=span(expected), **span(got))
            for j, parameter in enumerate(block["params"]):
                tok = nodes[f"{path}/params/{j}"]
                if tok["kind"] == "expanded_value_definition":
                    tok = nodes[tok["origin_path"]]
                definitions[parameter["name"]].append((bi, -1, tok))
            for oi, op in enumerate(block["ops"]):
                for j, output in enumerate(op["out"]):
                    tok = nodes[f"{path}/ops/{oi}/out/{j}"]
                    definitions[output["name"]].append((bi, oi, tok))
        for values in by_block.values():
            if len(values) > 1:
                for node in values:
                    yield dict(kind="duplicate_block", **span(node))
        for rows in definitions.values():
            if len(rows) > 1:
                for _, _, node in rows:
                    yield dict(kind="duplicate_definition", **span(node))
        # Each real use must refer to an earlier definition in its own block.
        available = set()
        for bi, block in enumerate(fn["blocks"]):
            available.clear()
            available.update(p["name"] for p in block["params"])
            path = f"{base}/blocks/{bi}"
            def inspect(ref):
                item = nodes[ref]
                name = item["value"]
                if name in available:
                    return
                defs = definitions.get(name, [])
                if not defs:
                    yield dict(kind="undefined_operand", **span(item))
                else:
                    here = next((r for r in defs if r[0] == bi), None)
                    yield dict(kind="forward_operand" if here else "nonlocal_operand",
                               defined_at=span((here or defs[0])[2]), **span(item))
            for oi, op in enumerate(block["ops"]):
                for k in range(len(op["args"])):
                    yield from inspect(f"{path}/ops/{oi}/args/{k}")
                available.update(p["name"] for p in op["out"])
            term = block["term"]
            root = path+"/term"
            if term["op"] == "ret":
                for k in range(len(term["values"])):
                    yield from inspect(f"{root}/values/{k}")
            if term["op"] == "branch":
                yield from inspect(root+"/cond")
                for arm in ("then", "else"):
                    for k in range(len(term[arm]["args"])):
                        yield from inspect(f"{root}/{arm}/args/{k}")
            if term["op"] == "jump":
                for k in range(len(term["args"])):
                    yield from inspect(f"{root}/args/{k}")
        for j, name in enumerate(fn.get("return_loans", [])):
            if name is not None and name not in parameters:
                yield dict(kind="unknown_return_origin", **span(nodes[f"{base}/return_loans/{j}"]))


def diagnose(raw, offset=0, limit=PAGE):
    from hepta import hia_agent_assembly as asm
    require(type(raw) is bytes and len(raw) <= LIMIT, "source_bytes")
    require(type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= PAGE, "page")
    result = asm.diagnose_assembly(raw)
    notes, proposal = [], None
    if not result["accepted"]:
        candidate = raw
        try:
            header = marker(raw)
        except UnicodeDecodeError:
            header = None
        if header:
            a, b = header["byte_start"], header["byte_end"]
            candidate = raw[:a] + b"hia-asm.v2" + raw[b:]
        locations = []
        try:
            syntax = asm._parse_assembly_document(candidate, locations=locations)
        except asm.HIAAssemblyRejected:
            syntax = None
        if syntax is not None:
            if header:
                sites = list(legacy_sites(raw, asm))
                if sites:
                    notes.append(dict(kind="legacy_header", **header))
                    notes.extend(sites)
                    test = asm.diagnose_assembly(candidate)
                    if test["accepted"]:
                        proposal = dict(edit=header, source_sha256=digest(raw), revised_sha256=digest(candidate),
                                        revised_core_sha256=test["core_sha256"], requires_review=True)
            notes.extend(binding_notes(syntax, locations))
    notes.sort(key=lambda n: (n["byte_start"], n["byte_end"], n["kind"]))
    require(offset < len(notes) or offset == len(notes) == 0, "offset_range")
    end = min(offset+limit, len(notes))
    return dict(schema="hepta.experimental.hia.local-diagnostic.v1", original=result,
                source_sha256=digest(raw), notes=notes[offset:end], total=len(notes), offset=offset,
                next_offset=end if end < len(notes) else None, notes_sha256=digest(wire(notes)),
                proposal=proposal, inputs_executed=False, writes_sources=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--offset", type=int, default=0)
    cli.add_argument("--limit", type=int, default=PAGE)
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    answer = diagnose(sys.stdin.buffer.read(LIMIT+1), args.offset, args.limit)
    print(json.dumps(answer, sort_keys=True, indent=2, ensure_ascii=False))
