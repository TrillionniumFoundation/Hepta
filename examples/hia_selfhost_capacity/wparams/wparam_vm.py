# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run the exact m0 selectors and parameter parsers in the hosted HIA interpreter."""

import argparse
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import re
from struct import pack, pack_into, unpack_from
import sys

HERE = Path(__file__).resolve().parent
BLOCKS, PARAMS = 9437184, 11206656


def need(ok, why):
    if not ok:
        raise ValueError(why)


def fragment(functions, roots):
    needed, todo = set(roots), list(roots)
    while todo:
        current = todo.pop()
        for name in re.findall('"function":"([^"]+)"', functions[current]):
            if name not in needed:
                needed.add(name)
                todo.append(name)
    return ("hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
            + "\n".join(functions[name] for name in sorted(needed)) + "\n").encode("ascii")


def param(j, i):
    return 4096+320*j+48+8*i if i < 16 else PARAMS+72*j+8*(i-16)


def block(h, i):
    return 1048576+320*h+32+16*i if i < 16 else BLOCKS+144*h+16*(i-16)


class Hosted:
    def __init__(self, text):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine
        checked = assemble_program(text)
        self.machine = _Machine(checked, 50000000, 0, None, 256)
        self.ledger = sha256()
        self.calls = 0
        self.fragment_hash = sha256(text).hexdigest()
        self.core_hash = sha256(checked.canonical_bytes).hexdigest()

    def call(self, name, *args):
        [actual] = self.machine.invoke(self.machine.functions[name], args)
        self.ledger.update(pack("<Q", actual))
        self.calls += 1
        return actual

    def expect(self, expected, name, *args):
        actual = self.call(name, *args)
        need(type(actual) is type(expected) and actual == expected,
             (name, tuple(v for v in args if type(v) is int), actual, expected))

    def summary(self):
        return dict(fragment_sha256=self.fragment_hash, core_sha256=self.core_hash,
                    calls=self.calls, output_words_sha256=self.ledger.hexdigest())


def make_input(text, j=1023, h=12286, version=9, fmt=2):
    from hepta.hia_program_runtime import _Owner, _View
    state = bytearray(16777216)
    source = _View(_Owner(-2, bytearray(text.encode("ascii"))), False)
    w = _View(_Owner(-1, state), True)
    for offset, value in ((1048568, version), (232, fmt), (72, j), (88, h)):
        pack_into("<Q", state, offset, value)
    return source, w, state


def word(state, offset):
    return unpack_from("<Q", state, offset)[0]


SELECTORS = ("large_param_type_at large_slot_address large_reject large_extra_param "
             "graph_count modulem0_f66").split()
PARSERS = ["modulem0_f"+str(n) for n in (2, 4, 59, 61)] + ["graph_count"]
TYPE = {t: i for i, t in enumerate(
    "u64 usize u32 u8 bool readbuf mutbuf buffer chain u16 i64 isize i32 i8 i16 unit".split(), 1)}
SCALARS = [t for t, i in TYPE.items() if not 6 <= i <= 9]


def selectors(functions):
    vm = Hosted(fragment(functions, SELECTORS))
    for j, i in product(range(1024), range(25)):
        vm.expect(param(j, i), "large_param_type_at", 4096+320*j, i)
    for h, i in product(range(12288), range(25)):
        vm.expect(block(h, i), "large_slot_address", 1048576+320*h, i)
    for n in range(27):
        vm.expect(min(n, 16), "graph_count", n)
    for t in range(1, 17):
        vm.expect(int(6 <= t <= 9), "modulem0_f66", t)
    profiles = ((9, 2), (9, 1), (9, 0), (8, 2), (6, 1), (7, 1))
    for version, fmt in profiles:
        _, w, _ = make_input("", version=version, fmt=fmt)
        for i, typ in product(range(26), range(1, 17)):
            extra = version == 9 and fmt == 2 and i < 25 and not 6 <= typ <= 9
            vm.expect(extra, "large_extra_param", w, i, typ)
            for allowed in (False, True):
                vm.expect(i >= 16 and not (allowed and extra), "large_reject", w, i, typ, allowed)
    return dict(vm.summary(), function_slots=1024*25, block_slots=12288*25, graph_counts=27,
                resource_kinds=16, profiles=profiles, type_tests=len(profiles)*26*16*3)


def formals(types, prefix="v"):
    return "(" + ",".join(f"{prefix}{i}:{t}" for i, t in enumerate(types)) + ")"


def actuals(order):
    return "(" + ",".join(f"v{i}" for i in order) + ")"


def parser_roundtrip(vm, n, j, h):
    # Swap the two borrowed inputs in the edge and reverse all extra scalars.
    # This makes both type order and resource positions observable.
    types = [SCALARS[(i+n) % len(SCALARS)] for i in range(n)]
    types[0], types[15] = "readbuf", "mutbuf"
    order = list(reversed(range(16))) + list(reversed(range(16, n)))
    target = [types[p] for p in order]
    text = formals(types)*2 + actuals(range(n)) + actuals(order) + formals(target, "q") + "\n"
    s, w, state = make_input(text, j, h)

    def invoke(fn, expected, *args):
        vm.expect(expected, "modulem0_f"+str(fn), *args)
        need(word(state, 40) == 0, (fn, n, "error", word(state, 40)))

    def check_block(b, first, expected):
        for i, t in enumerate(expected):
            slot = block(b, i)
            need((word(state, slot), word(state, slot+8)) == (first+i, TYPE[t]), (b, i, t))

    def check_args(expected):
        need(unpack_from("<I", state, 136)[0] == n, "full argument count")
        need(list(unpack_from("<"+"Q"*n, state, 569344)) == list(expected), "argument order")

    def check_graph(b, first, last):
        start = 6069056+16*b
        expected = bytes([first] + [0]*14 + [last])
        need(state[6056768+b] == 1 and state[start:start+16] == expected, ("graph", b))
        need(word(state, 264) == 1, "resource tracking")

    invoke(30, 0, s, w)
    invoke(2, n, s, w, 1)
    need([word(state, param(j, i)) for i in range(n)] == [TYPE[t] for t in types], "signature")
    invoke(2, n, s, w, 0)
    check_block(h, 0, types)
    tracked = vm.call("graph_count", n)
    need(tracked == 16, "resource prefix")
    invoke(59, 0, w, 1048576+320*h, tracked, 0)
    check_graph(h, 1, 16)
    invoke(4, n, s, w, 2)
    check_args(range(n))
    invoke(4, n, s, w, 1)
    check_args(order)
    invoke(61, 0, w, h+1, tracked)
    check_graph(h+1, 16, 1)
    pack_into("<Q", state, 88, h+1)
    pack_into("<Q", state, 96, 1)
    invoke(2, n, s, w, 0)
    check_block(h+1, n, target)
    invoke(59, 0, w, 1048576+320*(h+1), tracked, 1)
    check_graph(h+1, 16, 1)
    return dict(count=n, function=j, entry=h, edge=h+1, input_sha256=sha256(text.encode("ascii")).hexdigest(),
                tracked=tracked, resource_origins=[16, 1], state_sha256=sha256(state).hexdigest())


def parser_controls(vm):
    rows = []
    for n, suffix, fmt, expected in [(26, "u64", 2, 7), (17, "readbuf", 2, 7),
                                     (25, "mutbuf", 2, 7), (17, "u32", 1, 7)]:
        text = formals(["u64"]*(n-1) + [suffix]) + "\n"
        s, w, state = make_input(text, fmt=fmt)
        vm.expect(0, "modulem0_f30", s, w)
        vm.expect(0, "modulem0_f2", s, w, 1)
        need(word(state, 40) == expected, (n, suffix, fmt, word(state, 40)))
        rows.append(dict(count=n, suffix=suffix, format=fmt, error=expected))
    for mode in (0, 1, 2):
        # The ordinary operation mode stops at 16. Edge and call modes accept
        # repeated scalar operands through 25 and reject the 26th.
        n = 17 if mode == 0 else 26
        text = formals(["u64"])*2 + actuals([0]*n) + "\n"
        s, w, state = make_input(text)
        vm.expect(0, "modulem0_f30", s, w)
        vm.expect(1, "modulem0_f2", s, w, 1)
        vm.expect(1, "modulem0_f2", s, w, 0)
        vm.expect(0, "modulem0_f4", s, w, mode)
        need(word(state, 40) == 15, (n, mode, word(state, 40)))
        rows.append(dict(actuals=n, mode=mode, error=15))
    return rows


def trial(repo, source, param_dir):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean reference environment")
    sys.path[:0] = [str(repo.resolve()), str(param_dir.resolve())]
    import param_vm
    from hepta.hia_opcodes import SCALARS as admitted, TYPES
    need(set(TYPE) == TYPES and set(SCALARS) == admitted, "type model drift")
    functions = param_vm.functions(source)
    vm = Hosted(fragment(functions, PARSERS))
    rows = [parser_roundtrip(vm, n, j, h) for n, j, h in
            [(16, 0, 0), (17, 191, 3071), (18, 192, 3072), (19, 255, 4095),
             (20, 256, 4096), (21, 511, 8191), (22, 512, 8192), (23, 768, 9216),
             (24, 1022, 12285), (25, 1023, 12286)]]
    controls = parser_controls(vm)
    return {"schema": "hepta.wparam.vm.v1", "scope": "isolated m0 functions in Python Core VM",
            "source_sha256": sha256(source.read_bytes()).hexdigest(),
            "parsers": dict(vm.summary(), controls=controls, roundtrips=rows),
            "selectors": selectors(functions)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--hepta", type=Path, default=Path.cwd())
    parser.add_argument("--param", type=Path, default=HERE.parent/"params")
    args = parser.parse_args()
    print(json.dumps(trial(args.hepta, args.source, args.param), sort_keys=True, indent=2))
