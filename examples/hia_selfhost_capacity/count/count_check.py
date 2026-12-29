# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare text and Core inventory routing in the hosted HIA reference interpreter."""

import argparse
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import re
from struct import pack_into, unpack_from
import sys

SAVED = 15728640
NONE = 2**64 - 1
LIMIT = (192, 3072, 16384)


def need(ok, where):
    if not ok:
        raise ValueError(where)


def digest(data):
    return sha256(data).hexdigest()


def extract(source, roots):
    text = source.read_bytes().decode("ascii")
    funcs = {m[1]: m[0] for m in re.finditer(r"^fn (\w+)\(.*?^end$", text, re.S | re.M)}
    pending, marked = list(roots), set()
    while pending:
        name = pending.pop()
        if name not in marked:
            marked.add(name)
            pending.extend(re.findall(r'"function":"(\w+)"', funcs[name]))
    return ("\n".join([text.splitlines()[0], *(fn for name, fn in funcs.items() if name in marked)])
            + "\n").encode("ascii")


def host(repo, source):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean reference environment")
    sys.path.insert(0, str(repo.resolve()))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View

    class Counter(_Machine):
        def invoke(self, fn, arguments, depth=0):
            if fn["name"] == "choose_counted":
                self.rows.append(tuple(arguments[1:]))
            return super().invoke(fn, arguments, depth)

        def call(self, name, *inputs):
            args = []
            for i, (formal, value) in enumerate(zip(self.functions[name]["params"], inputs, strict=True)):
                t = formal["type"]
                if t in ("readbuf", "mutbuf"):
                    data = value if isinstance(value, bytearray) else bytearray(value)
                    args.append(_View(_Owner(-i-1, data), t=="mutbuf"))
                else:
                    args.append(value)
            self.rows = []
            self.steps = 0
            [result] = self.invoke(self.functions[name], args)
            need(not self.owners and not self.chains and self.loans_started == self.loans_ended,
                 "reference resource accounting")
            return result

    programs = {}
    for group, roots in (("text", ["p0", "choose_size"]),
                         ("core", ["a0", "choose_core_size"])):
        fragment = extract(source, roots)
        checked = assemble_program(fragment)
        vm = Counter(checked, 50000000, 0, None, 256)
        vm.source_digest = digest(fragment)
        programs[group] = vm
    return programs


TEXT = b"""hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn ident(x:u64) -> (u64) effects() entry(begin)
block begin(x:u64)
  ret(x)
end
"""


def inventories(doc):
    blocks = [b for fn in doc["functions"] for b in fn["blocks"]]
    return len(doc["functions"]), len(blocks), sum(len(b["ops"]) for b in blocks)


def pair(programs, text, canonical=False):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    a, p = programs["core"], programs["text"]
    work = bytearray(SAVED+8)
    meta, wire = bytearray(65536), bytearray(65536)
    length = p.call("p0", text, wire, meta)
    need(0 < length <= len(wire), ("p0", length))
    core = bytes(wire[:length])
    hosted = assemble_program(text).canonical_bytes
    need(verify_program(core).canonical_bytes == hosted, "parser disagreement")
    if canonical:
        core = hosted
    doc = json.loads(core)
    counts = inventories(doc)
    need(counts == unpack_from("<QQQ", meta, 24), (counts, unpack_from("<QQQ", meta, 24)))
    pack_into("<Q", work, SAVED, 1)
    selected = p.call("choose_size", work, meta)
    need(p.rows == [(1, *counts)], p.rows)
    cells, nodes = bytearray(8388608), bytearray(1048576)
    code = a.call("a0", core, cells, nodes, False)
    need(code == 0, ("a0", code))
    pack_into("<Q", work, SAVED, 1)
    mode = a.call("choose_core_size", work, nodes, False)
    need(a.rows == [(1, *counts)] and mode == selected, (a.rows, mode, selected))
    return {"text_sha256": digest(text), "core_sha256": digest(core), "counts": counts,
            "canonical_sha256": digest(hosted), "text_selection": selected, "core_selection": mode,
            "input_to_a0": "canonical" if canonical else "p0 output",
            "terms": sorted(b["term"]["op"] for fn in doc["functions"] for b in fn["blocks"])}


MIXED = b"""hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn pair(a:u64) -> (u64,u64) effects() entry(start)
block start(a:u64)
  ret(a,a)
end
fn run(b:u64,c:bool) -> (u64) effects(trap) entry(q)
block q(b:u64,c:bool)
  v:u64,w:u64 = call(b) {"function":"pair"}
  branch c yes(v) no(w)
block yes(y:u64)
  h:u64 = int.add.wrap(y,y)
  jump finish(h)
block no(n:u64)
  trap user
block finish(z:u64)
  ret(z)
end
fn scalar() -> (u64) effects() entry(b)
block b()
  x:u64 = const() {"value":8}
  ret(x)
end
"""


def second_syntax():
    return (MIXED.replace(b"hia-asm.v1", b"hia-asm.v2")
            .replace(b'call(b) {"function":"pair"}', b'call pair(b)')
            .replace(b'const() {"value":8}', b'const 8'))


def size_example():
    """Equal inventory below all thresholds, different byte counts around 1 MiB."""
    main = ('hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n'
            'fn main(s:readbuf,d:mutbuf,w:mutbuf) -> (u32) effects() entry(q)\n'
            'block q(s:readbuf,d:mutbuf,w:mutbuf)\n  zero:u32 = const() {"value":0}\n  ret(zero)\nend\n')
    ops = ''.join(f'  t{i}:u64 = const() {{"value":{i}}}\n' for i in range(1200))
    return (main+''.join(f'fn h{j}() -> (u64) effects() entry(b)\nblock b()\n'
                         f'{ops}  ret(t1199)\nend\n' for j in range(11))).encode("ascii")


def arena(rows):
    """Construct the fields read by the inventory pass. This is not a full Core parser."""
    nodes = []

    def new(tag, key=""):
        ident = len(nodes)
        nodes.append([tag, 0, NONE, NONE, 0, key])
        return ident

    def attach(parent, children):
        if children:
            nodes[parent][3] = children[0]
            nodes[parent][4] = len(children)
            for a, b in zip(children, children[1:]):
                nodes[a][2] = b

    root = new(6)
    functions = new(5, "functions")
    attach(root, [new(4, "module"), functions])
    function_ids = []
    for row in rows:
        fun = new(6)
        function_ids.append(fun)
        blocks = new(5, "blocks")
        attach(fun, [blocks])
        block_ids = []
        for n in row:
            block = new(6)
            block_ids.append(block)
            terms = new(6, "term")
            ops = new(5, "ops")
            attach(block, [ops, terms])
            attach(ops, [new(6) for _ in range(n)])
        attach(blocks, block_ids)
    attach(functions, function_ids)
    result = bytearray(64 + 56*len(nodes))
    offsets = {"": 0}
    for key in ("module", "functions", "blocks", "ops", "term"):
        offsets[key] = len(result)
        result += key.encode("ascii")
    pack_into("<Q", result, 8, len(nodes))
    for i, (tag, spare, sibling, head, size, key) in enumerate(nodes):
        pack_into("<7Q", result, 64+56*i, tag, spare, sibling, head, size, offsets[key], len(key))
    return result


def route(work, vm, function, arg, mode=1, bounded=False):
    pack_into("<Q", work, SAVED, mode)
    if function == "choose_size":
        code = vm.call(function, work, arg)
    else:
        code = vm.call(function, work, arg, bounded)
    need(code == unpack_from("<Q", work, SAVED)[0], "returned mode and saved mode disagree")
    return code


def predicted(mode, shape):
    return 0 if mode == 1 and any(x > y for x, y in zip(shape, LIMIT, strict=True)) else mode


def boundaries(programs):
    a, p = programs["core"], programs["text"]
    work, meta = bytearray(SAVED+8), bytearray(65536)
    checked = 0
    for delta in product((-1, 0, 1), repeat=3):
        shape = tuple(x+d for x, d in zip(LIMIT, delta, strict=True))
        pack_into("<QQQ", meta, 24, *shape)
        for mode in (0, 1, 2, 5):
            code = route(work, p, "choose_size", meta, mode)
            need(code == predicted(mode, shape) and p.rows == [(mode, *shape)], (delta, mode))
            checked += 1
    key_records = {}
    for key, bit in {"functions": 4, "blocks": 512, "ops": 4096, "term": 8192}.items():
        data = bytearray(120) + key.encode("ascii")
        pack_into("<QQ", data, 104, 120, len(key))
        got = a.call("modulea0_f21", data, 0)
        need(got == bit, key)
        key_records[key] = got
    for mode, bounded in ((0, False), (2, False), (5, False), (1, True)):
        # An early return may not read any JSON node. No fake root is required.
        code = route(work, a, "choose_core_size", bytearray(), mode, bounded)
        need(code == mode and not a.rows, ("skip", mode, bounded))
    cases = []
    for row in ([[0]]*192, [[0]]*193, [[0]*16]*192, [[0]*16]*191+[[0]*17],
                [[1024]*8, [1024]*8], [[1024]*8, [1024]*8+[1]]):
        shape = (len(row), sum(map(len, row)), sum(map(sum, row)))
        nodes = arena(row)
        pack_into("<QQQ", meta, 24, *shape)
        left = route(work, p, "choose_size", meta)
        right = route(work, a, "choose_core_size", nodes)
        need(left == right == predicted(1, shape), ("shape", shape, left, right))
        need(a.rows == p.rows == [(1, *shape)], ("trace", a.rows, p.rows, shape))
        cases.append({"counts": shape, "selected": right, "arena_sha256": digest(nodes)})
    return {"metadata_cases": checked, "skip_cases": 4, "field_keys": key_records,
            "projected_node_cases": cases}


def trial(repo, source, wide):
    programs = host(repo, source)
    if wide:
        for name in ("p0", "choose_size", "a0", "choose_core_size"):
            need(extract(source, [name]) == extract(wide, [name]), ("source drift", name))
    examples = [pair(programs, TEXT), pair(programs, MIXED), pair(programs, second_syntax(), True)]
    need([item["counts"] for item in examples] == [(1, 1, 0), (3, 6, 3), (3, 6, 3)], "op totals")
    from hepta.hia_agent_assembly import assemble_program
    text = size_example()
    core = assemble_program(text)
    shape = inventories(core.as_dict())
    need(len(text) < 1048576 < len(core.canonical_bytes) and predicted(1, shape) == 1, "byte threshold")
    meta, work = bytearray(65536), bytearray(SAVED+8)
    pack_into("<QQQ", meta, 24, *shape)
    text_route = route(work, programs["text"], "choose_size", meta, 1)
    core_route = route(work, programs["core"], "choose_core_size", bytearray(), 0)
    need((text_route, core_route) == (1, 0), "byte boundary mode")
    result = {"schema": "hepta.routing.inventory.v1",
              "scope": "extracted HIA functions in Python Core VM, no backend invocation",
              "source_sha256": digest(source.read_bytes()),
              "wide_sha256": digest(wide.read_bytes()) if wide else None,
              "fragments_sha256": {k: vm.source_digest for k, vm in programs.items()},
              "admitted": examples,
              "byte_boundary": {"counts": shape, "text_bytes": len(text),
                                "scope": "hosted byte lengths and isolated selectors with request modes",
                                "text_mode": text_route, "core_mode": core_route,
                                "core_bytes": len(core.canonical_bytes), "text_sha256": digest(text),
                                "core_sha256": digest(core.canonical_bytes)}}
    result.update(boundaries(programs))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--wide", type=Path)
    parser.add_argument("--hepta", type=Path, default=Path.cwd())
    parser.add_argument("--sample", choices=("empty", "mixed", "v2", "size"))
    args = parser.parse_args()
    if args.sample:
        sys.stdout.buffer.write({"empty": TEXT, "mixed": MIXED, "v2": second_syntax(),
                                 "size": size_example()}[args.sample])
    else:
        print(json.dumps(trial(args.hepta, args.source, args.wide), sort_keys=True, indent=2))
