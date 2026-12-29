# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read HIA's complete binding graph, or compare it with admitted Core."""
from collections import Counter
import struct

from rename import LIMIT, invoke, pinned, require

IMAGE = "695853e9d574425075b3519ac1b58c29e48fe3ae473fc71c3f44ae2e10119075"
SOURCE = "9773b7cb191b37cc636024d61262c2d7d6d1d8e1f608c40565133ae465888ad3"
MAGIC = b"HIAIDX1\n"
RECORD = struct.Struct("<QQ")
TYPES = ("", "bool", "buffer", "chain", "i16", "i32", "i64", "i8", "isize", "mutbuf",
         "readbuf", "u16", "u32", "u64", "u8", "unit", "usize")
CODES = {name: i for i, name in enumerate(TYPES) if i}
SITES = {11: "formal", 12: "block", 13: "result", 14: "arg", 15: "return", 16: "jump",
         17: "then", 18: "else", 19: "cond", 24: "origin"}


def frame(raw):
    return b"%07d\n" % len(raw) + raw + b"\n"


def bundle(modules):
    packet = b"".join(map(frame, modules))
    require(1 <= len(modules) <= 256 and len(packet) <= LIMIT and packet.count(b"\n") < 16384,
            "index frame budget")
    return packet


def header(count):
    return MAGIC + struct.pack("<Q", count)


def native(tool, modules):
    pinned(tool, IMAGE)
    result = invoke(tool, bundle(modules))
    require(result.startswith(header(len(modules))) and len(result) % 16 == 0, "index format")
    return result[16:]


def placed(payload, index):
    """In a mixed batch the only change to an individual index is its document byte."""
    require(len(payload) % 16 == 0 and not any(payload[8::16]), "expected single-source index")
    copy = bytearray(payload)
    copy[8::16] = bytes([index]) * (len(payload) // 16)
    return bytes(copy)


def decode(payload):
    """Yield physical positions. Definition pointers are local to their document."""
    for token, context in RECORD.iter_unpack(payload):
        start = token & 1048575
        definition = token >> 43
        role = (token >> 30) & 31
        kind = ("def" if definition == start else "echo") if role <= 13 else (
            "loan" if role == 24 else "use")
        bi, oi = (context >> 16) & 8191, (context >> 29) & 32767
        yield dict(document=context & 255, function=(context >> 8) & 255,
                   block=bi - 1 if bi else None, op=oi - 1 if oi else None,
                   type=TYPES[context >> 58], line=1+((context >> 44) & 16383),
                   start=start, end=start+((token >> 20) & 1023), definition=definition,
                   kind=kind, site=SITES[role], item=(token >> 35) & 255)


def expected(program, locations, document=0):
    """Build the exact wire bytes in linear time from verified Core and hosted paths."""
    from hepta.hia_opcodes import TYPES as CORE_TYPES
    require(set(CODES) == CORE_TYPES, "type vocabulary")
    selected = [n for n in locations["nodes"] if n["kind"] in
                ("value_definition", "expanded_value_definition", "value_use", "returned_loan_origin")
                and n.get("value") is not None]
    nodes = {n["path"]: n for n in selected}
    require(len(nodes) == len(selected), "repeated source path")
    del selected
    payload, sites, types = bytearray(), Counter(), Counter()
    uses, aliases = Counter(), 0
    previous = 0
    for fi, fn in enumerate(program.as_dict()["functions"]):
        defs = {}
        root = f"/functions/{fi}"
        entry = fn["entry"]

        def emit(path, role, name, slot, block=-1, op=-1, typ=None):
            nonlocal previous, aliases
            node = nodes.pop(path)
            require(node["function"] == fn["name"] and node["value"] == name and
                    node.get("block") == (None if block < 0 else fn["blocks"][block]["id"]),
                    "source scope")
            echo = role == 12 and fn["blocks"][block]["id"] == entry
            if node["kind"] == "expanded_value_definition":
                require(echo and node["origin_path"] == f"{root}/params/{slot}" and
                        defs[name][1] == typ, "synthetic entry")
                return
            a, b = node["byte_start"], node["byte_end"]
            require(previous <= a < b, "source position order")
            previous = b
            if role <= 13:
                require(node["kind"] == "value_definition", "declaration")
                if echo:
                    require(defs[name][1] == typ, "entry type")
                    aliases += 1
                else:
                    require(name not in defs, "duplicate definition")
                    defs[name] = (a, typ)
                    uses[a] = 0
                    types[typ] += 1
            else:
                require(node["kind"] == ("returned_loan_origin" if role == 24 else "value_use"),
                        "operand kind")
            primary, type_name = defs[name]
            if 14 <= role <= 19:
                uses[primary] += 1
            sites[SITES[role]] += 1
            token = a | ((b-a) << 20) | (role << 30) | (slot << 35) | (primary << 43)
            context = (document | (fi << 8) | ((block+1) << 16) | ((op+1) << 29) |
                       ((node["line"]-1) << 44) | (CODES[type_name] << 58))
            payload.extend(RECORD.pack(token, context))

        for j, param in enumerate(fn["params"]):
            emit(f"{root}/params/{j}", 11, param["name"], j, typ=param["type"])
        for j, name in enumerate(fn.get("return_loans", ())):
            if name is not None:
                emit(f"{root}/return_loans/{j}", 24, name, j)
        for bi, block in enumerate(fn["blocks"]):
            bp = f"{root}/blocks/{bi}"
            for j, param in enumerate(block["params"]):
                emit(f"{bp}/params/{j}", 12, param["name"], j, bi, typ=param["type"])
            for oi, op in enumerate(block["ops"]):
                path = f"{bp}/ops/{oi}"
                for j, result in enumerate(op["out"]):
                    emit(f"{path}/out/{j}", 13, result["name"], j, bi, oi, result["type"])
                for j, name in enumerate(op["args"]):
                    emit(f"{path}/args/{j}", 14, name, j, bi, oi)
            term = block["term"]
            if term["op"] == "branch":
                emit(bp + "/term/cond", 19, term["cond"], 0, bi)
                for arm, role in (("then", 17), ("else", 18)):
                    for j, name in enumerate(term[arm]["args"]):
                        emit(f"{bp}/term/{arm}/args/{j}", role, name, j, bi)
            elif term["op"] in ("ret", "jump"):
                key, role = ("values", 15) if term["op"] == "ret" else ("args", 16)
                for j, name in enumerate(term[key]):
                    emit(f"{bp}/term/{key}/{j}", role, name, j, bi)
            else:
                require(term["op"] == "trap", "unknown terminator")
    require(not nodes and len(uses) == sum(types.values()), "complete binding coverage")
    return bytes(payload), dict(sites=sites, types=types, aliases=aliases,
                                bindings=len(uses), operands=sum(uses.values()),
                                unused=sum(n == 0 for n in uses.values()), most=max(uses.values(), default=0))
