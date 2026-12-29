# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run the parameter selectors and every declared address in the hosted HIA interpreter."""

import argparse
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import re
from struct import pack, pack_into
import sys

HELPERS = ("tuple_limit f96 f98 f37 f39 parameter_limit argument_limit extra_param "
           "param_type_at slot_address graph_count allow_extra").split()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def functions(source):
    frags = {}
    for item in re.finditer(r"^fn (\w+)\(.*?^end$", source.read_bytes().decode("ascii"), re.M | re.S):
        need(item[1] not in frags, "duplicate function")
        frags[item[1]] = item[0]
    return frags


def fragment(source):
    f = functions(source)
    return ("hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
            + "\n".join(f[n] for n in HELPERS) + "\n").encode("ascii")


def trial(repo, source):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean reference environment")
    sys.path.insert(0, str(repo.resolve()))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View

    text = fragment(source)
    checked = assemble_program(text)
    machine = _Machine(checked, 10000000, 0, None, 256)
    ledger = sha256()
    calls = 0

    def expect(expected, fn, *args):
        nonlocal calls
        [actual] = machine.invoke(machine.functions[fn], args)
        need(type(actual) is type(expected) and actual == expected,
             (fn, tuple(v for v in args if type(v) is int), actual, expected))
        ledger.update(pack("<Q", actual))
        calls += 1

    for j, i in product(range(192), range(25)):
        base = 4096 + 320*j
        want = base + 48 + 8*i if i < 16 else 507904 + 8*(9*j+i-16)
        expect(want, "param_type_at", base, i)
    for h, i in product(range(3072), range(25)):
        base = 1048576 + 320*h
        want = base + 32 + 16*i if i < 16 else 65536 + 16*(9*h+i-16)
        expect(want, "slot_address", base, i)
    for n in range(27):
        expect(min(n, 16), "graph_count", n)

    state = bytearray(1048576)
    w = _View(_Owner(-1, state), True)
    # version, format, explicit exports, tag
    profiles = ((9, 2, 0, 0), (9, 2, 0, 1), (9, 1, 1, 0), (9, 0, 0, 0),
                (8, 2, 0, 0), (6, 1, 1, 0), (7, 1, 1, 0))
    columns = (0, 15, 16, 17, 18, 23, 24, 25)
    for version, fmt, marked, tag in profiles:
        for offset, value in ((1048568, version), (232, fmt), (640, marked), (1032, tag),
                              (4096+264, 7)):
            pack_into("<Q", state, offset, value)
        for i, typ in product(columns, range(1, 17)):
            scalar = typ <= 5 or typ >= 10
            extension = version == 9 and fmt == 2 and tag == 0 and i < 25 and scalar
            legacy = (version == 9 and tag == 0 and i < 18 and typ in (1, 5) or
                      version == 6 and fmt == marked == 1 and tag == 0 and i < 25
                      and typ in (2, 3, 4, 5, 13))
            ordinary = i < 16 or extension
            block = ordinary or legacy
            pack_into("<I", state, 96, 7)
            expect(not ordinary, "parameter_limit", w, 1, i, typ, 4096)
            expect(not ordinary, "parameter_limit", w, 0, i, typ, 4096)
            pack_into("<I", state, 96, 8)
            expect(not block, "parameter_limit", w, 0, i, typ, 4096)
            expect(not ordinary, "argument_limit", w, 2, i, typ)
            expect(not block, "argument_limit", w, 1, i, typ)
            expect(i >= 16, "argument_limit", w, 0, i, typ)
    return {"schema": "hepta.param.vm.v1", "scope": "isolated HIA selectors in Python Core VM",
            "fragment_sha256": sha256(text).hexdigest(), "core_sha256": sha256(checked.canonical_bytes).hexdigest(),
            "function_slots": 192*25, "block_slots": 3072*25, "graph_counts": 27,
            "profiles": profiles, "indices": columns, "type_tests": len(profiles)*len(columns)*16*6,
            "calls": calls, "output_words_sha256": ledger.hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--hepta", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(trial(args.hepta, args.source), sort_keys=True, indent=2))
