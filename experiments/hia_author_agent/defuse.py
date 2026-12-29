# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare an HIA def-use query with independently admitted Core and source paths."""
import json

from rename import LIMIT, bindings, function, invoke, pinned, require

SOURCE = "b89e43d59a067075b8586b7ecbc42b632ed12ed0156a540265cfcf2e7fcc47bd"
IMAGE = "7d5f7aae3956dd5569a16f3cb8960ba6f44e4a7490711e52a70452dec8b97c68"
FIELDS = ("kind", "site", "function", "name", "type", "block", "opcode", "op",
          "item", "line", "start", "end", "line_start", "line_end")
HEADER = ("\t".join(FIELDS) + "\n").encode("ascii")


def table(rows):
    return HEADER + b"".join(
        ("\t".join("-" if row[k] is None else str(row[k]) for k in FIELDS) + "\n").encode("ascii")
        for row in rows)


def read_rows(body, raw, fn, name, typ):
    """Decode the native table. Check byte identities without using the host map."""
    require(body.startswith(HEADER), "def-use header")
    rows = []
    end = 0
    for line in body[len(HEADER):].decode("ascii").splitlines():
        row = dict(zip(FIELDS, line.split("\t"), strict=True))
        for k in FIELDS[7:]:
            row[k] = None if k == "op" and row[k] == "-" else int(row[k])
        a, b = row["start"], row["end"]
        require((row["function"], row["name"], row["type"]) == (fn, name, typ), "binding")
        require(0 <= end <= a < b <= len(raw), "range order")
        end = b
        spelling = raw[a:b].decode("ascii")
        if row["kind"] == "loan":
            spelling = json.loads('"' + spelling + '"')
        require(spelling == name, "range spelling")
        require(row["line_start"] == raw.rfind(b"\n", 0, a) + 1 and
                row["line_end"] == line_end(raw, b), "line range")
        rows.append(row)
    require(sum(r["kind"] == "def" for r in rows) == 1 and table(rows) == body,
            "one definition per query and canonical TSV")
    return rows


def line_end(raw, after):
    stop = raw.find(b"\n", after)
    if stop == -1:
        stop = len(raw)
    return stop - int(raw[stop - 1:stop] == b"\r")


def native(tool, raw, fn, name, typ):
    packet = f"uses {fn} {name}\n".encode("ascii") + raw
    require(len(packet) <= LIMIT, "source and query exceed native input limit")
    pinned(tool, IMAGE)
    return read_rows(invoke(tool, packet), raw, fn, name, typ)


def edit(raw, rows, new):
    """Replay a single-name change using exactly the reported physical occurrences."""
    parts, p = [], 0
    for row in rows:
        parts.extend((raw[p:row["start"]], new.encode("ascii")))
        p = row["end"]
    return b"".join([*parts, raw[p:]])


def expected(raw, core, locations, fn, name):
    """Walk every Core role, then join exact paths to the hosted assembler's map."""
    target = function(core, fn)
    matches = [b for b in bindings(target) if b["name"] == name]
    require(len(matches) == 1, "expected one logical value")
    binding, = matches
    relevant = [n for n in locations["nodes"] if n.get("function") == fn and n.get("value") == name
                and n["kind"] in ("value_definition", "expanded_value_definition",
                                  "value_use", "returned_loan_origin")]
    nodes = {n["path"]: n for n in relevant}
    require(len(nodes) == len(relevant), "duplicate source path")
    rows = []

    def add(path, value, kind, site, block, opcode, item, op=None):
        if value != name:
            return
        node = nodes.pop(path)
        if node["kind"] == "expanded_value_definition":
            require(kind == "echo" and node["origin_path"] == f"{root}/params/{item}",
                    "expected synthetic entry")
            return
        category = {"def": "value_definition", "echo": "value_definition",
                    "use": "value_use", "loan": "returned_loan_origin"}[kind]
        require(node["kind"] == category and node.get("block", target["entry"]) == block,
                "source role")
        a, b = node["byte_start"], node["byte_end"]
        rows.append(dict(kind=kind, site=site, function=fn, name=name, type=binding["type"],
                         block=block, opcode=opcode, op=op, item=item, line=node["line"],
                         start=a, end=b, line_start=raw.rfind(b"\n", 0, a)+1, line_end=line_end(raw, b)))

    root = "/functions/" + str(core["functions"].index(target))
    for j, arg in enumerate(target["params"]):
        add(f"{root}/params/{j}", arg["name"], "def", "formal", target["entry"], "fn", j)
    for j, origin in enumerate(target.get("return_loans", ())):
        add(f"{root}/return_loans/{j}", origin, "loan", "origin", target["entry"], "fn", j)
    for i, block in enumerate(target["blocks"]):
        label = block["id"]
        bp = f"{root}/blocks/{i}"
        role = "echo" if label == target["entry"] else "def"
        for j, param in enumerate(block["params"]):
            add(f"{bp}/params/{j}", param["name"], role, "block", label, "block", j)
        for k, op in enumerate(block["ops"]):
            path = f"{bp}/ops/{k}"
            for j, result in enumerate(op["out"]):
                add(f"{path}/out/{j}", result["name"], "def", "result", label, op["op"], j, k)
            for j, value in enumerate(op["args"]):
                add(f"{path}/args/{j}", value, "use", "arg", label, op["op"], j, k)
        term = block["term"]
        if term["op"] == "branch":
            add(bp + "/term/cond", term["cond"], "use", "cond", label, "branch", 0)
            for arm in ("then", "else"):
                for j, value in enumerate(term[arm]["args"]):
                    add(f"{bp}/term/{arm}/args/{j}", value, "use", arm, label, "branch", j)
        elif term["op"] in ("jump", "ret"):
            key, site = ("args", "jump") if term["op"] == "jump" else ("values", "return")
            for j, value in enumerate(term[key]):
                add(f"{bp}/term/{key}/{j}", value, "use", site, label, term["op"], j)
        else:
            require(term["op"] == "trap", "unexpected terminator")
    require(not nodes and sum(x["kind"] == "def" for x in rows) == 1, "unmatched Core positions")
    return rows


def checked(tool, raw, program, locations, fn, name):
    oracle = expected(raw, program.as_dict(), locations, fn, name)
    rows = native(tool, raw, fn, name, oracle[0]["type"])
    require(rows == oracle, "native def-use / hosted Core disagreement")
    return rows
