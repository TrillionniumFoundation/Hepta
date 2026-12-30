# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Finite fixed, inert, offline numeric and byte-buffer examples."""
from hashlib import sha256
from itertools import product
import json
from collections import Counter
from owned_model import observe, EXTERNAL, MASK
from owned_reference import need, wrapper

MAX = 2**32-1


def samples(name, types):
    if not types:
        return [()]
    if name.startswith(("loan_entry_", "bounds_entry_")):
        return product([0, 1, 3, 4096, 4097], [0, 1, 128, 255])
    if name.startswith(("head_chain_", "multi_")) or name == "partial_shared":
        return [(v,) for v in (0, 1, 2, 127, 128, 254, 255)]
    if name == "chain_task":
        return product([0, 1, 2, 4, 19, 257, 512], [0, 1, 2, 3, 255])
    if name.startswith("chain_"):
        sizes = [0, 1, 2, 3, 11, 255, 256, 257, 510, 511]
        return [(n,) for n in sizes + ({"chain_empty_payloads": [682, 683], "chain_recover": []}.get(name, [512]))]
    if name == "c_bool_to_int":
        return [(False,), (True,)]
    if name in ("c_view_index_signed", "c_view_index_unsigned"):
        offsets = [0, 1, 7, 1 << 62] + (
            [-1, -7, -(1 << 63), (1 << 63)-1] if name.endswith("_signed") else [1 << 63, MASK])
        return product([0, 1, 7, 1 << 63, MASK], offsets, [0, 1, 8, MASK])
    if name == "c_checksum_byte":
        return product([0, 1, 0x10203040, MAX], [0, 1, 3, 128, 255], [0, 1, 7, MAX])
    if name == "legacy_checksum_chunk":
        return [(length, value, initial, coeff) for length in [*range(10), MASK]
                for value, initial, coeff in [(0, 0, 0), (1, MAX, 7), (0x0102030405060708, 5, MAX),
                                              (0x8877665544332211, 9, 31), (MASK, 0, 1)]]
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


def injected_failure(name, vector):
    if name == "chain_empty_payloads" and vector == (683,):
        return 683
    if name == "chain_recover" and vector == (511,):
        return 1024
    if name.startswith("chain_") and vector and vector[0] == 512:
        return 1024
    return 1 if 4097 in vector else None


def checksum_byte(x, byte, coefficient):
    x ^= byte
    for _ in range(8):
        x = (x >> 1) ^ (coefficient if x & 1 else 0)
    return x


def math_check(name, vector, got):
    if name == "c_bool_to_int":
        value = int(vector[0])
    elif name in ("c_view_index_signed", "c_view_index_unsigned"):
        base, offset, count = vector
        value = base + offset
        if not 0 <= value < count:
            value = None
    elif name == "c_checksum_byte":
        value = checksum_byte(*vector)
    elif name == "legacy_checksum_chunk":
        count, data, value, coefficient = vector
        if count > 8:
            value = 1 << 32
        else:
            for byte in data.to_bytes(8, "little")[:count]:
                value = checksum_byte(value, byte, coefficient)
    elif name == "chain_empty_head":
        value = None
    elif name == "chain_empty_pop":
        value = False
    elif name == "chain_empty_payloads":
        value = vector[0] <= 682
    elif name in ("chain_checksum", "chain_head_update", "chain_stored_loan", "chain_cancel", "chain_recover"):
        count = min(511, vector[0])
        total = sum(i % 256 for i in range(count))
        if name == "chain_cancel":
            value = vector[0] <= 511
        elif name == "chain_recover":
            value = total + 73 + (1000000 if count == 511 else 0)
        elif name == "chain_checksum":
            value = total + (1000000 if count < vector[0] else 0)
        else:
            new = 99 if name == "chain_stored_loan" else 255
            value = total - (count-1) % 256 + new if count else 0
    else:
        return False
    need(value == got, ("arithmetic", name, vector, value, got))
    return True


def compare(program, doc, text, symbols):
    from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
    offsets = {name: start for name, _, start, _ in symbols}
    names = {f["name"] for f in doc["functions"] if wrapper(doc, f)}

    class ObservedMachine(_Machine):
        allocated = 0
        pops = 0

        def allocate(self, size, optional):
            owner, ok = super().allocate(size, optional)
            self.allocated += size if ok else 0
            return owner, ok

        def operation(self, ins, env, depth):
            before = self.chain_nodes_dropped
            super().operation(ins, env, depth)
            if ins["op"] == "chain.pop":
                self.pops += self.chain_nodes_dropped-before

    cases = []
    reasons = Counter()
    pushed = popped = mathematical = payload = arena_failures = 0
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
                    clean = int(value) & MASK
                    # The ABI only promises the low bits of narrow parameters.
                    if t in ("bool", "u8", "u32"):
                        clean |= 0xa5a5a5a5 << 32
                    incoming.append(clean)
                    actual.append(value)
            audit = {}
            got, changed, stored, ticks, depth = observe(text, offsets[name], incoming, view, writable, audit)
            fail = injected_failure(name, vector)
            vm = ObservedMachine(program, 100000, 128 << 10, fail, 32)
            try:
                oracle, = vm.invoke(vm.functions[name], actual)
            except HIAProgramTrap as exc:
                need(audit.get("trap") == exc.code, (name, vector, "trap cause", exc.code, audit))
                reasons[exc.code] += 1
                oracle = None
            need(got == oracle and changed == view, (name, vector, got, oracle, changed, bytes(view)))
            need(vm.chain_nodes_created == audit.get("push", 0), (name, vector, "push"))
            need(vm.pops == audit.get("pop", 0), (name, vector, "pop"))
            need(vm.allocated == audit.get("payload", 0) + vm.chain_nodes_created * 24, (name, vector, "sizes"))
            if got is not None:
                need(vm.chain_nodes_created == vm.chain_nodes_dropped, "node release")
                need(not vm.owners and not vm.chains and vm.live_bytes == 0, "owner release")
            if fail:
                need(vm.allocation_attempts >= fail, (name, vector, "failure not reached"))
            mathematical += math_check(name, vector, got)
            pushed += vm.chain_nodes_created
            popped += vm.pops
            payload += audit.get("payload", 0)
            arena_failures += bool(fail and fail != 1)
            returns += got is not None
            traps += got is None
            failures += fail is not None
            writes += stored
            max_stack = max(max_stack, depth)
            longest = max(longest, ticks)
            cases.append((name, [v.hex() if isinstance(v,bytes) else v for v in vector],
                          got, changed.hex(), stored, ticks, depth, fail, sorted(audit.items())))
    need({r[0] for r in cases} == names, "untested function")
    return dict(returns=returns, traps=traps, trap_codes=reasons, external_stores=writes, allocation_controls=failures,
                max_stack=max_stack, max_instructions=longest, pushes=pushed, pops=popped,
                math_checks=mathematical, payload_bytes=payload, arena_controls=arena_failures,
                vectors=sha256(json.dumps(cases).encode()).hexdigest())
