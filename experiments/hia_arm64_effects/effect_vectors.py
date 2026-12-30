# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Finite fixed, inert, offline numeric and byte-buffer examples."""
from hashlib import sha256
from itertools import product
import json
from effect_model import observe, EXTERNAL, MASK
from effect_reference import need

MAX = 2**32-1


def samples(name, types):
    if not types:
        return [()]
    if name in ("shared_siblings", "mutable_reborrow"):
        return [(1,0,255), (5,3,101), (2,2,3), (0,0,4), (4096,4095,9), (1,MASK,57), (4097,0,1)]
    if name in ("lifecycle", "replace"):
        return [(n,) for n in (0, 1, 5, 4096)] + ([(4097,)] if name == "lifecycle" else [])
    if name == "task_case":
        return [(x,) for x in (0,1,2,3,4,5,6,7,8,255)]
    if name == "root_action":
        points = [0, 1, 127, 255, 256, 427465619, 427465620, 427465621, MAX]
        return product(points, repeat=len(types))
    if name in ("fn0", "entry"):
        return [(n,) for n in ([0, 1, 2, 3, 4, 127, 128, 253, 254, 255] +
                ([MAX-1, MAX] if types == ["u32"] else []))]
    if name in ("add_with_cancelled_bias", "add_with_dead_literal"):
        return product([0, 1, 9, MAX-1, MAX], [0, 1, 2, MAX])
    if name == "increment":
        return [(n,) for n in (0, 1, 17, MAX-1, MAX)]
    if name == "choose":
        return product([False, True], [0, 8, 4096, 4097])
    if name in ("copy_offset", "move_bytes"):
        return [(8, d, s, n, p) for d, s, n in [(0,1,4), (1,0,4), (0,0,5), (3,1,4), (8,8,0)]
                for p in range(8)] + [
            (4,0,0,1,1), (8,7,0,2,2), (8,0,7,2,2), (8,8,8,0,8),
            (8,MASK,0,0,0), (8,0,MASK,0,0), (8,0,0,MASK,0), (0,0,0,0,0)]
    if name == "entry_mut_recursive":
        return product([0, 1, 12], [0, 250, 255])
    if name in ("stored", "diamond_shared"):
        return [(False,), (True,)]
    if name == "probe":
        return product([0,1,3,9], [0,1,33,255], [False,True])
    if name == "read_byte":
        return product([b"", b"\x01\x02\xfd\xff"], [0,1,3,4,MASK])
    if name == "update_byte":
        return product([b"", b"\x01\x02\xfd\xff"], [0,1,3,4,MASK], [0,1,254], [False,True])
    if name == "calculate":
        return product([0,1,5,MAX-1,MAX], [0,1,2,MAX])
    if name in ("full_lifecycle", "packet_xor"):
        return product([0,1,2,5,15,64,257,4097], [0,3,277,MAX])
    if name in ("aliased_shared_mixed", "composed_shared"):
        return [(i,) for i in (0,1,127,128,129,254,255)]
    if name in ("loop_mutable_returns", "loop_reborrow"):
        return [(i,) for i in (0,1,2,3,9,35)]
    if name == "loop_shared_returns":
        return product([0,1,2,3,9,35], [0,1,128,254,255])
    raise ValueError(("missing vectors", name))


def compare(program, doc, text, symbols):
    from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
    offsets = {name: start for name, _, start, _ in symbols}
    names = set(doc.get("exports", list(offsets)))
    cases = []
    returns = traps = writes = failures = max_stack = longest = 0
    for fn in doc["functions"]:
        name = fn["name"]
        if name not in names:
            continue
        types = [p["type"] for p in fn["params"]]
        for vector in samples(name, types):
            incoming = []
            actual = []
            view = bytearray()
            writable = "mutbuf" in types
            for t, value in zip(types, vector, strict=True):
                if t in ("readbuf", "mutbuf"):
                    view = bytearray(value)
                    incoming.extend((EXTERNAL, len(value)))
                    actual.append(_View(_Owner(-1, view), writable))
                else:
                    clean = int(value)
                    # The ABI only promises the low bits of narrow parameters.
                    if t in ("bool", "u8", "u32"):
                        clean |= 0xa5a5a5a5 << 32
                    incoming.append(clean)
                    actual.append(value)
            got, changed, stored, ticks, depth = observe(text, offsets[name], incoming, view, writable)
            fail = 1 if 4097 in vector else None
            vm = _Machine(program, 100000, 128 << 10, fail, 32)
            try:
                oracle, = vm.invoke(vm.functions[name], actual)
            except HIAProgramTrap:
                oracle = None
            need(got == oracle and changed == view, (name, vector, got, oracle, changed, bytes(view)))
            returns += got is not None
            traps += got is None
            failures += fail is not None
            writes += stored
            max_stack = max(max_stack, depth)
            longest = max(longest, ticks)
            cases.append((name, [v.hex() if isinstance(v,bytes) else v for v in vector],
                          got, changed.hex(), stored, ticks, depth))
    need({r[0] for r in cases} == names, "untested function")
    return dict(returns=returns, traps=traps, external_stores=writes, allocation_controls=failures,
                max_stack=max_stack, max_instructions=longest,
                vectors=sha256(json.dumps(cases).encode()).hexdigest())
