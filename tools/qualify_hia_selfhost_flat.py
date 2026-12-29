"""Check the original B2 flat entry and caller against compiler Core."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import replace
from functools import lru_cache
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta.hia_safe_core_x64 import Instruction
from tools import qualify_hia_selfhost_fill as fill
from tools.qualify_hia_selfhost_fill import (
    EXTENT, bv, caller, checkout_identity, compiler, digest, fragments, passes, require, scan)


FILES = tuple(sorted(set(fill.FILES) | {"tools/qualify_hia_selfhost_flat.py",
    "tests/test_hia_selfhost_flat.py", "docs/HIA_SELFHOST_FLAT.md"}))
EXACT = {bytes.fromhex(raw): (name, args) for raw, name, args in [
    ("0fb6c0", "movzx_al", ()), ("0fb600", "read_byte", ()), ("8810", "write_byte", ()),
    ("488b00", "read_word", ()), ("488910", "write_word", ()),
    ("fc", "cld", ()), ("f3aa", "rep_stosb", ()),
]}
for cc in (2, 3, 4, 5, 6, 7):
    EXACT[bytes((15, 144 + cc, 192))] = "setcc", (cc, 0)


def length(data, pc):
    first = data[pc]
    if first in (0x55, 0xc9, 0xc3):
        return 1
    if first in (0xe8, 0xe9):
        return 5
    if first in (0x89, 0x0f):
        return 6 if data[pc:pc + 2] == b"\x0f\x84" else 2
    require(first in (0x48, 0x4c) and pc + 3 <= len(data), "unexpected flat opcode at " + str(pc))
    op = data[pc + 1]
    if op in (0xb8, 0xb9, 0xba):
        return 10
    if op in (0x89, 0x8b, 0x8d):
        if data[pc:pc + 4] == b"\x48\x8b\x04\x24":
            return 4
        return 3 if data[pc + 2] == 0xe5 else 7
    if op in (0x0f, 0x83, 0xc1):
        return 4
    if op == 0x25:
        return 6
    return 7 if op == 0x81 else 3


@lru_cache(maxsize=8192)
def decode_one(raw):
    if raw in EXACT:
        name, args = EXACT[raw]
        return Instruction(name, args, len(raw))
    if raw[0] in (0x72, 0x73, 0x76):
        require(len(raw) == 2 and raw[1] == 2, "different short guard")
        return Instruction("jcc", (raw[0] & 15, 4), 2)
    if raw[0] in (0xe8, 0xe9) or raw[:2] == b"\x0f\x84":
        width = 6 if raw[0] == 15 else 5
        require(len(raw) == width, "short flat displacement")
        target = width + int.from_bytes(raw[-4:], "little", signed=True)
        if width == 6:
            return Instruction("jcc", (4, target), width)
        return Instruction("call" if raw[0] == 0xe8 else "jmp", (target,), width)
    if raw[:2] == b"\x48\xd3":
        code = caller.decode(raw, _compiler_shift=True, _compiler_buffer=True)
    else:
        code = caller.decode(raw, selfhost_scalar_forms=True, selfhost_u32_forms=True)
    require(len(code) == 1 and code[0].size == len(raw), "unreviewed instruction length")
    return code[0]


def decode(data):
    code, pc = {}, 0
    while pc < len(data):
        raw = data[pc:pc + 3]
        if raw not in EXACT:
            raw = raw[:2] if raw[:2] in EXACT or raw[0] in (0x72, 0x73, 0x76) else (
                raw[:1] if raw[:1] in EXACT else data[pc:pc + length(data, pc)])
        item = decode_one(raw)
        if item.op in ("call", "jmp", "jcc"):
            item = replace(item, args=(*item.args[:-1], item.args[-1] + pc))
        code[pc] = item
        pc += item.size
    require(pc == len(data), "incomplete flat decode")
    require(all(i.args[-1] in code for i in code.values() if i.op in ("call", "jmp", "jcc")),
            "branch misses flat instruction boundary")
    return code


def words(typ):
    return 2 if typ in ("readbuf", "mutbuf") else 1


def layout(fn):
    values = [v for b in fn["blocks"] for v in b["params"] + [k for o in b["ops"] for k in o["out"]]]
    slots = {v["name"]: tuple(-32 - 16 * i + 8 * j for j in range(words(v["type"]))) for i, v in enumerate(values)}
    require(len(slots) == len(values), "repeated flat slot name")
    return slots, (len(values) + 1) * 16 + 576


def prologue(fn, code, start):
    slots, frame = layout(fn)
    cursor = caller.Cursor(code, start)
    cursor.take("push", 5)
    cursor.take("mov", 5, 4)
    remaining = frame
    while remaining:
        amount = min(remaining, 4096)
        cursor.take("immediate_alu", "sub", 4, amount)
        cursor.take("load", 0, 4, 0)
        remaining -= amount
    cursor.take("store", 5, -8, 6)
    for i, param in enumerate(fn["blocks"][0]["params"]):
        for j, offset in enumerate(slots[param["name"]]):
            cursor.take("load", 0, 7, 16 * i + 8 * j)
            cursor.take("store", 5, offset, 0)
    return cursor.pc


def wrapper(code, target):
    cursor = caller.Cursor(code, 0)
    cursor.take("push", 5)
    cursor.take("mov", 5, 4)
    cursor.take("immediate_alu", "sub", 4, 64)
    for i, reg in enumerate((7, 6, 2, 1, 8, 9)):
        cursor.take("store", 5, -64 + i * 8, reg)
    cursor.take("lea", 7, 5, -64)
    cursor.take("lea", 6, 5, -8)
    cursor.take("call", target)
    cursor.take("load", 0, 5, -8)
    cursor.take("leave")
    cursor.take("ret")
    require(cursor.pc == target == 78, "different flat wrapper boundary")


def inventory(functions, code):
    starts = [pc for pc, i in code.items() if i.op == "push"]
    require(starts[0] == 0 and len(starts) == len(functions) + 1 == 127, "flat function partition")
    wrapper(code, starts[1])
    starts = [*starts[1:], fill.FLAT_BYTES]
    owners = {pc: "f" + str(i) for i, pc in enumerate(starts[:-1])}
    ranges = {}
    counts = Counter()
    for i, fn in enumerate(functions):
        name = fn["name"]
        start, end = starts[i:i + 2]
        require(name == owners[start], "different source order")
        first = prologue(fn, code, start)
        cursor = first
        destinations = {first}
        while cursor < end:
            ins = code[cursor]
            if ins.op == "jmp":
                destinations.add(ins.args[0])
            cursor += ins.size
        blocks = fn["blocks"]
        require(cursor == end and min(destinations) == first and len(destinations) == len(blocks),
                "flat block partition in " + name)
        edges = passes.control(blocks)
        layout_pc = sorted(destinations)
        labels = dict(zip(layout_pc, [b["id"] for b in blocks], strict=True))
        ranges[name] = {}
        for b, a, limit in zip(blocks, layout_pc, [*layout_pc[1:], end], strict=True):
            key, pc = b["id"], a
            ranges[name][key] = a, limit
            calls, jumps = [], []
            returns = fills = 0
            while pc < limit:
                ins = code[pc]
                if ins.op == "call":
                    calls.append(owners[ins.args[0]])
                elif ins.op == "jmp":
                    jumps.append(labels[ins.args[0]])
                elif ins.op == "jcc":
                    require(pc < ins.args[1] < limit, "flat branch outside block")
                elif ins.op == "ret":
                    returns += 1
                elif ins.op == "rep_stosb":
                    fills += 1
                pc += ins.size
            expected = [o["attrs"]["function"] for o in b["ops"] if o["op"] == "call"]
            tail = (name, key) == ("f45", "b10")
            if tail:
                require(expected.pop() == name and jumps == ["b0"] and not returns, "different self tail site")
            else:
                require(jumps == edges[key] and returns == int(b["term"]["op"] == "ret"),
                        "wrong edge in " + name + "." + key)
            require(calls == expected and fills == sum(o["op"] == "buffer.fill_range" for o in b["ops"]),
                    "different calls in " + name + "." + key)
            counts.update(blocks=1, calls=len(calls), self_tail_jumps=int(tail), returns=returns, fills=fills)
    return ranges, owners, dict(counts)


def execute(fn, key, code, ranges, owners, frame, memory, events, loan, sig, *, observer=None):
    """Symbolically execute an entire flat interval, including both exit arms."""
    start, end = ranges[fn["name"]][key]
    offsets, size = layout(fn)
    argv, result_slot = -size, -size + 512
    rbp, out_pointer = z.BitVecs("flat_rbp flat_out_pointer", 64)
    p, n = loan
    by_pc = {ranges[fn["name"]][b["id"]][0]: b for b in fn["blocks"]}
    seen, exits, issues, trace = set(), {}, [], []
    frame[-8] = out_pointer
    pending = [(start, {}, frame, z.BoolVal(True), None, memory)]
    while pending:
        pc, regs, stack, live, flags, mem = pending.pop()
        result, cleared = None, False
        while True:
            require(start <= pc < end and pc not in seen, "nonlocal or repeated instruction")
            seen.add(pc)
            ins = code[pc]
            op, args, following = ins.op, ins.args, pc + ins.size
            if op in ("imm", "load", "lea", "and", "or", "imul", "xor", "shl", "shr", "add", "sub"):
                require(args[0] in (0, 1, 2, 6, 7, 8, 9), "reserved register write")
            if op == "imm":
                regs[args[0]] = bv(args[1])
            elif op in ("load", "lea"):
                dst, base, off = args
                require(base == 5 and -size <= off <= -8 and off % 8 == 0, "unsafe frame read")
                regs[dst] = stack[off] if op == "load" else rbp + off
            elif op == "store":
                base, off, src = args
                if base == 2:
                    require(off == 0 and result is None, "unexpected result slot")
                    issues.append(z.And(live, regs[2] != out_pointer))
                    result = regs[src]
                else:
                    require(base == 5 and -size <= off < -8 and off % 8 == 0, "unsafe frame write")
                    stack[off] = regs[src]
            elif op in ("add", "sub", "test", "cmp", "immediate_alu"):
                if op == "immediate_alu":
                    kind, dst, value = args
                    require(dst in (0, 1, 2, 6, 7, 8, 9) and kind in ("and", "cmp"), "unexpected immediate arithmetic")
                    right = bv(value)
                else:
                    dst, src = args
                    kind, right = op, regs[src]
                left = regs[dst]
                if kind in ("test", "and"):
                    value, carry = left & right, z.BoolVal(False)
                elif kind == "add":
                    value, carry = left + right, z.ULT(left + right, left)
                else:
                    value, carry = left - right, z.ULT(left, right)
                flags = carry, value == 0
                if kind not in ("test", "cmp"):
                    regs[dst] = z.simplify(value)
            elif op in ("and", "or", "imul", "xor"):
                dst, src = args
                a, b = regs[dst], regs[src]
                regs[dst] = z.simplify({"and": a & b, "or": a | b, "imul": a * b, "xor": a ^ b}[op])
                flags = None
            elif op in ("shl", "shr", "shl_rax_cl", "shr_rax_cl"):
                dst, count = (0, regs[1] & 63) if not args else args
                if args:
                    count &= 63
                a = regs[dst]
                regs[dst] = z.simplify(a << count if op.startswith("shl") else z.LShR(a, count))
                flags = None
            elif op in ("movzx_al", "normalize_rax_u32"):
                regs[0] = z.simplify(regs[0] & (255 if op == "movzx_al" else 0xffffffff))

            elif op == "cmovne" and observer is not None:
                require(flags is not None and args == (0, 1), "unreviewed CMOV")
                regs[0] = z.simplify(z.If(flags[1], regs[0], regs[1]))
                observer.diamonds += 1
            elif op in ("setcc", "jcc"):
                require(flags is not None, "flags without a definition")
                cf, zf = flags
                cond = {2: cf, 3: z.Not(cf), 4: zf, 5: z.Not(zf), 6: z.Or(cf, zf),
                        7: z.And(z.Not(cf), z.Not(zf))}[args[0]]
                if op == "setcc":
                    require(args[1] == 0, "expected SETcc into AL")
                    regs[0] = z.simplify((regs[0] & bv(~255)) | z.If(cond, bv(1), bv(0)))
                else:
                    target = args[1]
                    require(pc < target < end, "branch outside current interval")
                    if code[following].op == "ud2":
                        require(target == following + 2, "guard skips more than UD2")
                        issues.append(z.And(live, z.Not(cond)) if observer is None else
                                      observer.trap(live, z.Not(cond), mem))
                        seen.add(following)
                        live, following = z.And(live, cond), target
                    elif len(trace) < len(events) and z.is_false(z.simplify(cond)):
                        # Constant nonzero REP counts never take this bypass.
                        pass
                    else:
                        require(len(trace) == len(events) and result is None, "branch before last effect")
                        pending.append((target, dict(regs), dict(stack), z.And(live, cond), flags, mem))
                        live = z.And(live, z.Not(cond))
            elif op in ("read_byte", "write_byte", "read_word", "write_word"):
                address = regs[0]
                width = 1 if op.endswith("byte") else 8
                if observer is None:
                    issues.append(z.And(live, z.Or(z.ULT(n, width), z.UGT(address - p, n - width))))
                else:
                    issues.append(observer.access(live, address, op))
                if op == "read_byte":
                    regs[0] = z.ZeroExt(56, z.Select(mem, address))
                elif op == "write_byte":
                    mem = z.Store(mem, address, z.Extract(7, 0, regs[2]))
                elif op == "read_word":
                    regs[0] = z.Concat(*(z.Select(mem, address + i) for i in range(7, -1, -1)))
                else:
                    for i in range(8):
                        mem = z.Store(mem, address + i, z.Extract(8 * i + 7, 8 * i, regs[2]))
            elif op == "cld":
                require(code[following].op == "rep_stosb", "unmatched CLD")
                cleared = True
            elif op in ("call", "rep_stosb"):
                require(not pending and result is None and len(trace) < len(events), "unexpected effect")
                name, expected, value, before, after = events[len(trace)]
                if observer is None:
                    issues.extend([z.Not(live), mem != before])
                else:
                    issues.extend([live != observer.call_paths[len(trace)], z.And(live, mem != before)])
                if op == "rep_stosb":
                    require(name == "memset" and cleared, "fill without CLD")
                    cleared = False
                    actual = [regs[7], regs[0] & 255, regs[1]]
                    bounds = [regs[1] == 0, z.UGT(regs[7] - p, n), z.UGT(regs[1], n - (regs[7] - p))]
                    issues.extend(bounds if observer is None else [z.And(live, z.Or(*bounds))])
                else:
                    require(owners[args[0]] == name and len(sig[name]) <= 32, "different flat callee")
                    issues.extend([regs[7] != rbp + argv, regs[6] != rbp + result_slot])
                    actual = [stack[argv + 16 * i + 8 * j] for i, typ in enumerate(sig[name]) for j in range(words(typ))]
                    stack[result_slot] = value
                for a, b in zip(actual, expected, strict=True):
                    issues.append(a != b if observer is None else z.And(live, a != b))
                trace.append({"target": name, "pc": pc, "argument_words": len(actual)})
                # An arbitrary common observation remains conditional for any
                # unproved callee. Never assume its volatile registers survive.
                regs, flags, mem = {}, None, after
            elif op in ("leave", "jmp"):
                require(len(trace) == len(events), "omitted effect")
                if op == "leave":
                    require(result is not None and code[following].op == "ret" and following + 1 == end,
                            "unexpected return")
                    seen.add(following)
                    target, actual = "return", [result]
                else:
                    require(result is None, "result written before JMP")
                    block = by_pc[args[0]]
                    target = block["id"]
                    actual = [stack[k] for param in block["params"] for k in offsets[param["name"]]]
                require(target not in exits, "repeated transfer")
                exits[target] = live, actual, mem
                break
            else:
                raise ValueError(f"unexpected flat {op} at {pc}")
            pc = following
    require(sum(code[k].size for k in seen) == end - start, "unobserved bytes")
    return exits, trace, issues



def helpers(functions, code, ranges, owners, sig, queries):
    """Derive each flat word summary on just the domain used by f0."""
    result = {}
    for name, width in caller.PROVED.items():
        fn = functions[int(name[1:])]
        slots, _ = layout(fn)
        p, n, off, data = z.BitVecs(f"{name}_p {name}_n {name}_off {name}_data", 64)
        pre = [n == EXTENT, p != 0, z.UGE(p + n, p), z.ULE(off, n - width)]
        inputs = [p, n, off] + ([data] if name in ("f36", "f38") else [])
        memory = caller.byte_array(name + "_initial")
        expected, after = caller.word_effect(name, memory, p, off, data, bv)
        issues = []
        keys = ["b0", "b1"] if name == "f36" else ["b0"]
        for i, key in enumerate(keys):
            block = fn["blocks"][i]
            require(key == block["id"], "different helper layout")
            offsets = [k for param in block["params"] for k in slots[param["name"]]]
            frame = dict(zip(offsets, inputs, strict=True))
            exits, trace, unsafe = execute(fn, key, code, ranges, owners, frame, memory, [], (p, n), sig)
            require(not trace, "unexpected helper call")
            issues.extend(unsafe)
            if i + 1 < len(keys):
                require(exits.keys() == {"b1", "b2"}, "unexpected f36 guard")
                issues.append(exits["b2"][0])
                path, inputs, memory = exits["b1"]
                issues.append(z.Not(path))
            else:
                require(exits.keys() == {"return"}, "missing helper result")
                guard, (value,), final = exits["return"]
                issues.extend([z.Not(guard), value != expected, final != after])
        queries.prove("flat_" + name + "_exists", pre, off == n - width, "sat")
        queries.prove("flat_" + name + "_word_effect", pre, z.Or(*issues))
        result[name] = keys
    return result


def stack_contract(functions, descriptors, admitted, queries):
    """Check the wrapper, f0 and its verified direct helper stack convention."""
    sp = z.BitVec("flat_foreign_rsp", 64)
    end = (1 << 64) - 16
    profile = [admitted, z.UGE(sp, 32768), z.ULE(sp, end), sp & 15 == 8]
    for i in (0, 2, 4):
        p, n = descriptors[i:i + 2]
        profile.append(z.Or(n == 0, z.ULE(p + n, sp - 32768), z.UGE(p, sp + 8)))
    public = sp - 8
    f0 = public - 64 - 16
    rsp = f0 - layout(functions[0])[1]
    helper = rsp - 16
    low = helper - max(layout(functions[int(k[1:])])[1] for k in caller.PROVED)
    safe = [public & 15 == 0, f0 & 15 == 0, rsp & 15 == 0, helper & 15 == 0,
            z.UGE(low, sp - 32768), z.ULT(low, helper), z.ULT(helper, rsp),
            z.ULT(rsp, rsp + 512), z.ULT(rsp + 520, f0 - 8), z.ULT(f0, public - 64),
            z.ULT(public - 16, public - 8), z.ULT(public, sp)]
    for i in (0, 2, 4):
        p, n = descriptors[i:i + 2]
        safe.append(z.Or(n == 0, z.ULE(p + n, low), z.UGE(p, sp + 8)))
    queries.prove("flat_stack_exists", profile, descriptors[5] == EXTENT, "sat")
    queries.prove("flat_stack", profile, z.Not(z.And(*safe)))


def caller_case(fn, blocks, key, code, ranges, owners, sig, descriptors):
    block = blocks[key]
    slots, _ = layout(fn)
    env, frame, inv = caller.block_input(block, descriptors, slots)
    memory = caller.byte_array("flat_" + key + "_memory")
    events, expected, after, issues = caller.source_step(block, env, memory, descriptors)
    actual, trace, errors = execute(fn, key, code, ranges, owners, frame, memory, events, descriptors[4:6], sig)
    require(set(expected) == set(actual), "different flat exits at " + key)
    issues.extend(errors)
    issues.append(z.Not(z.Or(*(v[0] for v in actual.values()))))
    for target, (guard, args) in expected.items():
        path, values, final = actual[target]
        issues.append(guard != path)
        different = [a != b for a, b in zip(args, values, strict=True)]
        different.append(final != after)
        if target != "return":
            different.extend(a != b for a, b in zip(values[:6], descriptors, strict=True))
            different.append(z.Not(caller.invariant(blocks[target], descriptors, values[6:])))
        else:
            different.append(z.UGT(values[0], 0xffffffff))
        issues.append(z.And(path, z.Or(*different)))
    return inv, z.Or(*issues), trace, list(expected)


def caller_blocks(functions, code, ranges, owners, sig, queries):
    fn = functions[0]
    blocks = {b["id"]: b for b in fn["blocks"]}
    descriptors, _ = scan.scanner_inputs()
    # This wrapper does not have the seed's ABI rejection branches.
    admitted = z.And(*passes.domain(descriptors)[1:])
    stack_contract(functions, descriptors, admitted, queries)
    rows, targets = {}, Counter()
    for key in blocks:
        inv, issue, trace, expected = caller_case(fn, blocks, key, code, ranges, owners, sig, descriptors)
        queries.prove("flat_" + key + "_exists", [admitted], inv, "sat")
        queries.prove("flat_" + key + "_step", [admitted, inv], issue)
        rows[key] = {"interval": list(ranges["f0"][key]), "targets": list(expected), "events": trace}
        targets.update(e["target"] for e in trace)
    require(len(rows) == 52 and targets["memset"] == 3 and sum(targets.values()) == 53
            and sum(targets[k] for k in caller.PROVED) == 26 and sum(targets[k] for k in caller.OPEN) == 24,
            "different flat interface inventory")
    require(rows["b8"]["events"][7]["target"] == "f30" and rows["b8"]["events"][7]["pc"] == 3239,
            "different first open call")
    caller.prefix(blocks, admitted, descriptors, queries)
    return rows


def controls(functions, image, code, ranges, owners, sig, queries):
    """Replay the same step checks after independent one-byte changes."""
    fn = functions[0]
    blocks = {b["id"]: b for b in fn["blocks"]}
    descriptors, _ = scan.scanner_inputs()
    admitted = z.And(*passes.domain(descriptors)[1:])
    results = {}
    for label, key, pc, offset, old, new in (
            ("branch", "b0", 229, 1, 0x92, 0x93), ("return", "b1", 628, 2, 0xfe, 0xff),
            ("fill_count", "b8", 2477, 2, 0, 1), ("fill_data", "b8", 2523, 2, 0, 1),
            ("status_slot", "b8", 3126, 2, 48, 49), ("scanner_argument", "b8", 3197, 3, 0x60, 0x80),
            ("scanner_result", "b8", 3232, 3, 0x90, 0x98)):
        raw = bytearray(image[pc:pc + code[pc].size])
        require(raw[offset] == old and decode_one(bytes(raw)) == code[pc], "changed control source")
        raw[offset] = new
        mutant = dict(code)
        mutant[pc] = decode_one(bytes(raw))
        require(mutant[pc].size == code[pc].size and mutant[pc].op == code[pc].op, "control layout")
        inv, problem, _, _ = caller_case(fn, blocks, key, mutant, ranges, owners, sig, descriptors)
        # The changed body must have a counterexample under the same domain.
        queries.prove("mutated_" + label, [admitted, inv], problem, "sat")
        results[label] = {"offset": pc + offset, "from": old, "to": new}
    return results


def proof(functions, image, queries):
    require(len(image) == fill.FLAT_BYTES and digest(image) == fill.FLAT_SHA, "wrong flat image")
    code = decode(image)
    ranges, owners, counts = inventory(functions, code)
    sig = {f["name"]: [p["type"] for p in f["params"]] for f in functions}
    observed = helpers(functions, code, ranges, owners, sig, queries)
    blocks = caller_blocks(functions, code, ranges, owners, sig, queries)
    mutations = controls(functions, image, code, ranges, owners, sig, queries)
    return {"flat_sha256": digest(image), "controls": mutations, "flat_bytes": len(image), "instructions": len(code),
            "hidden_functions": len(functions), **counts, "proved_helper_blocks": observed,
            "caller": blocks, "conditional_sites": 24, "word_sites": 26, "fill_sites": 3}


def run(output, expected_head, *, supplied, manifest, pin, bootstrap_directory):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    parent = fill.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin,
                      bootstrap_directory=bootstrap_directory)
    require(parent["status"] == "core_fill_progress_and_b3_capture_checked"
            and parent["observed"]["files"]["B2.image.bin"] == fill.FLAT_SHA
            and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "different fill scope")
    source = (ROOT / fragments.SOURCE).read_bytes()
    checked = caller.assemble_program(source.decode("ascii"))
    require(checked.sha256 == parent["core_sha256"] == fragments.CORE_SHA256, "different compiler Core")
    path = bootstrap_directory.resolve(strict=True) / "B2.image.bin"
    require(path.is_file() and not path.is_symlink(), "missing original B2")
    image = fragments._bounded_original(path, fill.FLAT_SHA)
    queries = caller.Queries(output / "flat-queries")
    shape = proof(checked.as_dict()["functions"], image, queries)
    require(len(queries.results) == 125 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete flat verification or changed checkout")
    result = {"schema": "hepta.hia.selfhost-flat.v1", "status": "flat_entry_and_caller_steps_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": parent["object_sha256"],
              "final_image_sha256": parent["final_image_sha256"],
              "fill_report_sha256": digest((output / "fill.json").read_bytes()),
              "queries": queries.results, "shape": shape,
              "assumptions": ["mapped disjoint nonwrapping descriptors of at most 1048576 bytes",
                              "readable source, writable output and workspace, separate immutable code",
                              "SysV AMD64 caller stack with 32768 fresh bytes for the proved prefix",
                              "matching normal returns preserving the caller frame at 24 open sites for local steps"],
              "open_obligations": ["flat semantics of callees beyond the proved word helpers",
                                   "termination, normal return and compilation correctness of the whole flat image"],
              "compiler_executed": False, "execution_authority_granted": False,
              "flat_short_workspace_return_proved": True, "flat_first_scanner_interface_proved": True,
              "b3_flat_machine_termination_proved": False, "b3_normal_return_proved": False,
              "f1_termination_proved": False, "f0_refinement_proved": False,
              "f0_loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "flat.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-directory", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--encoding-manifest", type=Path)
    inputs.add_argument("--supplied-directory", type=Path)
    parser.add_argument("--encoding-manifest-sha256")
    options = parser.parse_args()
    report = run(options.output, options.expected_head, supplied=options.supplied_directory,
                 manifest=options.encoding_manifest, pin=options.encoding_manifest_sha256,
                 bootstrap_directory=options.bootstrap_directory)
    print(json.dumps({"status": report["status"], "flat_queries_replayed": len(report["queries"]),
                      "flat_sha256": report["shape"]["flat_sha256"], "flat_first_scanner_interface_proved": True,
                      "b3_flat_machine_termination_proved": False, "b3_normal_return_proved": False}))


if __name__ == "__main__":
    main()

