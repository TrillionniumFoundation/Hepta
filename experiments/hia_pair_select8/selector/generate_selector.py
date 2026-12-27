"""Development-time authoring for the JSON to pair selector, compiled as HIA v1/v8."""
from __future__ import annotations

import ast
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import _RESERVED_FUNCTIONS
from hepta.hia_scalar_leaf import _RESERVED_EXPORTS
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

# Workspace only. [0,2) stores the cursor, [2,5) the transient token span,
# [5] the predicate index, then one three-byte span per captured field.
SLOTS = {name: 6 + 3 * i for i, name in enumerate((
    "module", "export", "fn", "x", "y", "entry", "id", "bx", "by",
    "test", "left", "right", "result", "cond", "yes", "no", "ret"))}
RELATIONS = ("eq", "ne", "lt", "le", "gt", "ge")

# Objects require the complete set of named fields, in any order. Lists are
# positional and fixed-arity. @ captures an identifier, # calls a subparser.
OBJECTS = {
    "root": {"schema": "hepta.hia.program.v9", "module": "@module",
             "exports": ["@export"], "functions": ["#function"]},
    "function": {"name": "@fn", "params": ["#type_x", "#type_y"], "returns": ["u32"],
                 "effects": [], "entry": "@entry", "blocks": ["#block"]},
    "block": {"id": "@id", "params": ["#type_bx", "#type_by"],
              "ops": ["#comparison", "#selection"], "term": "#term"},
    "comparison": {"out": ["#type_test"], "op": "#predicate", "args": ["@left", "@right"], "attrs": {}},
    "selection": {"out": ["#type_result"], "op": "select", "args": ["@cond", "@yes", "@no"], "attrs": {}},
    "term": {"op": "ret", "values": ["@ret"]},
    **{"type_" + key: {"name": "@" + key, "type": "bool" if key == "test" else "u32"}
       for key in ("x", "y", "bx", "by", "test", "result")},
}

SCANNER = r"""
def cursor(w:mutbuf, slot:u64) -> u64:
    return byte(w, slot) | (byte(w, slot + 1) << 8)

def seek(w:mutbuf, slot:u64, at:u64) -> u64:
    store(w, slot, at & 255)
    store(w, slot + 1, at >> 8)
    return 1

def next_byte(s:readbuf, w:mutbuf) -> u64:
    at = cursor(w, 0)
    while at < length(s):
        ch = byte(s, at)
        if ch != 32 and ch != 9 and ch != 10 and ch != 13:
            return at
        at = at + 1
    return at

def take(s:readbuf, w:mutbuf, expected:u64) -> u64:
    at = next_byte(s, w)
    if at >= length(s) or byte(s, at) != expected:
        return 0
    return seek(w, 0, at + 1)

def scan(s:readbuf, w:mutbuf, slot:u64) -> u64:
    if take(s, w, 34) == 0:
        return 0
    start = cursor(w, 0)
    at = start
    while at < length(s) and at - start <= 128:
        ch = byte(s, at)
        if ch == 34:
            if at == start:
                return 0
            seek(w, slot, start)
            store(w, slot + 2, at - start)
            return seek(w, 0, at + 1)
        if ch < 32 or ch > 126 or ch == 92:
            return 0
        at = at + 1
    return 0

def prefix(s:readbuf, w:mutbuf, slot:u64, count:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    if byte(w, slot + 2) < count:
        return 0
    at = cursor(w, slot)
    i = 0
    while i < count:
        part = a
        if i >= 8:
            part = b
        if i >= 16:
            part = c
        if i >= 24:
            part = d
        if byte(s, at + i) != ((part >> ((i & 7) * 8)) & 255):
            return 0
        i = i + 1
    return 1

def literal(s:readbuf, w:mutbuf, slot:u64, count:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    if byte(w, slot + 2) != count:
        return 0
    return prefix(s, w, slot, count, a, b, c, d)

def same(s:readbuf, w:mutbuf, left:u64, right:u64) -> u64:
    count = byte(w, left + 2)
    if count != byte(w, right + 2):
        return 0
    a = cursor(w, left)
    b = cursor(w, right)
    i = 0
    while i < count:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def name(s:readbuf, w:mutbuf, slot:u64) -> u64:
    if scan(s, w, slot) == 0:
        return 0
    if RESERVED_PREFIX == 1:
        return 0
    at = cursor(w, slot)
    i = 0
    while i < byte(w, slot + 2):
        ch = byte(s, at + i)
        if ch != 95 and (ch < 65 or ch > 90) and (ch < 97 or ch > 122):
            if i == 0 or ch < 48 or ch > 57:
                return 0
        i = i + 1
    return 1
"""


def token(text, slot=2, op="literal"):
    data = text.encode("ascii")
    if not 0 < len(data) <= 32:
        raise ValueError(text)
    words = [int.from_bytes(data[i:i+8], "little") for i in range(0, 32, 8)]
    return f"{op}(s, w, {slot}, {len(data)}, " + ", ".join(map(str, words)) + ")"


def parser(value):
    if type(value) is list:
        yield "take(s, w, 91)"
        for i, v in enumerate(value):
            if i:
                yield "take(s, w, 44)"
            yield from parser(v)
        yield "take(s, w, 93)"
    elif value == {}:
        yield "take(s, w, 123)"
        yield "take(s, w, 125)"
    elif value.startswith("#"):
        yield f"parse_{value[1:]}(s, w)"
    elif value.startswith("@"):
        yield f"name(s, w, {SLOTS[value[1:]]})"
    else:
        yield "scan(s, w, 2)"
        yield token(value)


def object_rule(rule, fields):
    lines = [f"def parse_{rule}(s:readbuf, w:mutbuf) -> u64:",
             "    if take(s, w, 123) == 0:", "        return 0", "    seen = 0",
             f"    while seen != {(1 << len(fields)) - 1}:",
             "        if seen != 0 and take(s, w, 44) == 0:", "            return 0",
             "        if scan(s, w, 2) == 0 or take(s, w, 58) == 0:", "            return 0"]
    for i, (key, value) in enumerate(fields.items()):
        branch = "if" if not i else "elif"
        lines.append(f"        {branch} {token(key)} == 1:")
        lines += [f"            if (seen & {1 << i}) != 0:", "                return 0"]
        for call in parser(value):
            lines += [f"            if {call} == 0:", "                return 0"]
        lines.append(f"            seen = seen | {1 << i}")
    lines += ["        else:", "            return 0", "    return take(s, w, 125)"]
    return "\n".join(lines)


def predicate():
    lines = ["def parse_predicate(s:readbuf, w:mutbuf) -> u64:",
             "    if scan(s, w, 2) == 0:", "        return 0"]
    for i, rel in enumerate(RELATIONS):
        lines += [f"    if {token('compare.' + rel)} == 1:", f"        store(w, 5, {i})", "        return 1"]
    return "\n".join([*lines, "    return 0"])


def entry():
    def same(x, y):
        return f"same(s, w, {SLOTS[x]}, {SLOTS[y]})"

    lines = ["def select_pair(s:readbuf, o:mutbuf, w:mutbuf) -> u32:",
             f"    if length(o) < 2 or length(w) < {max(SLOTS.values()) + 3}:",
             "        return 4294967294", "    if length(s) > 8192:", "        return 4294967295",
             "    seek(w, 0, 0)",
             "    if parse_root(s, w) == 0 or next_byte(s, w) != length(s):",
             "        return 4294967295"]
    for reserved in sorted(_RESERVED_FUNCTIONS | _RESERVED_EXPORTS):
        lines += [f"    if {token(reserved, SLOTS['fn'])} == 1:", "        return 4294967295"]
    for x, y in (("export", "fn"), ("entry", "id"), ("x", "bx"), ("y", "by"),
                 ("x", "left"), ("y", "right"), ("test", "cond"), ("result", "ret")):
        lines += [f"    if {same(x, y)} == 0:", "        return 4294967295"]
    for x, y in combinations(("x", "y", "test", "result"), 2):
        lines += [f"    if {same(x, y)} == 1:", "        return 4294967295"]
    lines += ["    reverse = 0",
              f"    if {same('yes', 'x')} == 1 and {same('no', 'y')} == 1:",
              "        reverse = 0",
              f"    elif {same('yes', 'y')} == 1 and {same('no', 'x')} == 1:",
              "        reverse = 1", "    else:", "        return 4294967295",
              "    store(o, 0, byte(w, 5))", "    store(o, 1, reverse)", "    return 2"]
    return "\n".join(lines)


def generate():
    scanner = SCANNER.replace("RESERVED_PREFIX", token("__hia_", "slot", "prefix"))
    body = [entry(), scanner, predicate(), *(object_rule(k, v) for k, v in OBJECTS.items())]
    nodes = ast.parse("\n\n".join(body)).body
    names = {node.name: f"f{i}" for i, node in enumerate(nodes)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(p) for p in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    doc = {"schema": "hepta.hia.program.v8", "module": "selfhost_exec", "functions": functions}
    return render_assembly(compact_authoring_cfg(doc)).encode("ascii")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate())
