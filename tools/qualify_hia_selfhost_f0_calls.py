"""Conditional simulation of the pinned f0 caller, with no execution authority.

Proof obligations cover the public wrapper, hidden prologue, every individual
block and all transfers (including loop backedges). Twenty-four call sites
remain open assumptions. No termination or whole-compiler proof is issued.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_safe_core import _Theory, WIDTHS_V2
from hepta import hia_safe_core_compiler as compiler
from hepta.hia_safe_core_elf import _functions
from hepta.hia_safe_core_x64 import decode
from tools import qualify_hia_selfhost_scalar_fragments as fragments
from tools.qualify_hia_capability_trace import checkout_identity

FILES = tuple(sorted(set(fragments.FILES) | {"tools/qualify_hia_selfhost_f0_calls.py",
    "tests/test_hia_selfhost_f0_calls.py", "docs/HIA_SELFHOST_F0_CALLS.md"}))
BODY, WRAPPER, ABORT = 0x1030, 0xabd09, 0x67d0
FRAME, INPUT, OUTPUT = 4624, -4584, -4592
EXTENT, MASK = 1 << 20, (1 << 64) - 1
PROVED = {"f36": 8, "f37": 8, "f38": 4, "f39": 4}
OPEN = frozenset({"f1", "f12", "f13", "f22", "f27", "f30", "f40", "f41", "f81", "f107",
                  "f109", "f110", "f111", "f120", "f121", "f123"})


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def bv(n):
    return z.BitVecVal(n, 64)


def byte_array(name):
    return z.Array(name, z.BitVecSort(64), z.BitVecSort(8))


class Queries:
    def __init__(self, path):
        path.mkdir(mode=0o700, exist_ok=False)
        self.path = path
        self.results = {}

    def prove(self, name, assumptions, formula, expected="unsat"):
        require(name not in self.results, "duplicated proof obligation")
        solver = z.Solver(ctx=formula.ctx)
        solver.set(timeout=30000)
        solver.add(*assumptions, formula)
        raw = (solver.sexpr() + "\n(check-sat)\n").encode()
        require(len(raw) <= 16 << 20, "oversize query")
        filename = self.path / (name + ".smt2")
        with filename.open("xb") as stream:
            stream.write(raw)
        actual = str(solver.check())
        require(actual == expected, f"{name} returned {actual}, expected {expected}")
        replay = z.Solver(ctx=z.Context())
        replay.set(timeout=30000)
        replay.from_string(filename.read_text())
        require(str(replay.check()) == expected, "solver replay differs at " + name)
        self.results[name] = {"result": actual, "replay": expected, "sha256": digest(raw)}


def read_inputs(checked, obj, image):
    # The original binder checks the complete symbol partition, both PLT
    # imports, every relocation and all non-relocated bytes. Reusing that
    # binding changes neither the f37 scope nor the fragment admission rules.
    _, _, scope, _ = compiler.buffer_reference(checked, "f37", compiler.FOREIGN)
    binding = compiler.bind(obj, image, scope)
    require(binding["binding"]["relocations_checked"] == 1956, "incomplete binding")
    a, b = compiler._CompilerELF(obj, 1), compiler._CompilerELF(image, 3)
    text = b.section(".text", 1)
    functions = _functions(b, text, ".symtab")
    require(text["addr"] == BODY, "changed text base")

    def instructions(name, start, size):
        sym = functions[name]
        require(sym["value"] == start and sym["size"] == size, "changed function span")
        data = binding["text"][start - BODY:start - BODY + size]
        return {start + pc: i for pc, i in decode(data).items()}

    wrapper = instructions("f0", WRAPPER, 589)
    code = instructions("__hia_native_fn_0", BODY, 22439)
    symbols, calls = a.symbols(".symtab"), {}
    for offset, info, addend in struct.iter_unpack("<QQq", a.section(".rela.text", 4)["data"]):
        pc = BODY + offset - 1
        if pc not in wrapper and pc not in code:
            continue
        insn, base = (wrapper[pc], WRAPPER) if pc in wrapper else (code[pc], BODY)
        target = symbols[info >> 32]["name"]
        require(insn.op == "call" and pc not in calls and info & 0xffffffff == 4 and addend == -4,
                "unexpected f0 relocation")
        if target in ("abort", "memset"):
            expected = {"abort": 0x1010, "memset": 0x1020}[target]
            name = target
        else:
            require(target.startswith("__hia_native_fn_"), "call outside the internal ABI")
            expected = functions[target]["value"]
            name = "f" + target.split("_")[-1]
        require(insn.args == (expected - base,), "wrong linked displacement")
        calls[pc] = name
    require(set(calls) == {pc for pc, insn in {**wrapper, **code}.items() if insn.op == "call"}
            and len(calls) == 55 and calls[ABORT] == "abort" and code[ABORT + 5].op == "ud2",
            "unexpected f0 call or abort inventory")
    return wrapper, code, calls


class Cursor:
    """Recognize complete fixed instruction sequences and their exact targets."""

    def __init__(self, code, pc):
        self.code, self.pc = code, pc

    def take(self, op, *args):
        i = self.code[self.pc]
        require((i.op, i.args) == (op, args), f"unexpected {op} operands or transfer at {self.pc:x}")
        self.pc += i.size


def public_guard(wrapper, calls, words, queries):
    """Match the entire wrapper and check ordered failure priority for all words."""
    c = Cursor(wrapper, WRAPPER)
    take = c.take
    take("push", 5)
    take("mov", 5, 4)
    take("immediate_alu", "sub", 4, 64)
    take("load", 11, 4, 0)
    for i, reg in enumerate((7, 6, 2, 1, 8, 9)):
        take("mov", 0, reg)
        take("store", 5, -64 + 8 * i, 0)

    # Branch targets refer to the actual status epilogues, decoded below.
    bad = [v - WRAPPER for v in (0xabf26, 0xabf32, 0xabf3e, 0xabf4a)]
    decisions, reference = [], []
    for i, stop in enumerate((0xabd94, 0xabdd0, 0xabe0c)):
        ptr, size = words[2 * i:2 * i + 2]
        slot = -64 + 16 * i
        take("load", 1, 5, slot + 8)
        take("imm", 2, EXTENT)
        take("cmp", 1, 2)
        take("jcc", 7, bad[0])
        take("load", 0, 5, slot)
        take("test", 1, 1)
        take("jcc", 4, stop - WRAPPER)
        take("test", 0, 0)
        take("jcc", 4, bad[1])
        take("add", 0, 1)
        take("jcc", 2, bad[2])
        require(c.pc == stop, "numeric guard bypassed")
        decisions.extend([(z.And(z.Not(z.ULT(size, EXTENT)), size != EXTENT), 1),
                          (z.And(size != 0, ptr == 0), 2), (z.And(size != 0, z.ULT(ptr + size, ptr)), 3)])
        reference.extend([(z.UGT(size, EXTENT), 1), (z.And(size != 0, ptr == 0), 2),
                          (z.UGT(size, ~ptr), 3)])
    for left, right, stop in ((0, 1, 0xabe5e), (0, 2, 0xabeb0), (1, 2, 0xabf02)):
        p, n = words[2 * left:2 * left + 2]
        q, m = words[2 * right:2 * right + 2]
        lo, hi = -64 + 16 * left, -64 + 16 * right
        take("load", 1, 5, lo + 8)
        take("test", 1, 1)
        take("jcc", 4, stop - WRAPPER)
        take("load", 2, 5, hi + 8)
        take("test", 2, 2)
        take("jcc", 4, stop - WRAPPER)
        take("load", 0, 5, lo)
        take("add", 0, 1)
        take("load", 1, 5, hi)
        take("cmp", 0, 1)
        take("jcc", 6, stop - WRAPPER)
        take("add", 1, 2)
        take("load", 0, 5, lo)
        take("cmp", 1, 0)
        take("jcc", 6, stop - WRAPPER)
        take("jmp", bad[3])
        require(c.pc == stop, "alias guard bypassed")
        decisions.append((z.And(n != 0, m != 0, z.Not(z.ULE(p + n, q)), z.Not(z.ULE(q + m, p))), 4))
        reference.append((z.And(n != 0, m != 0, z.ULT(p, q + m), z.ULT(q, p + n)), 4))
    take("lea", 7, 5, -64)
    take("lea", 6, 5, -8)
    require(calls[c.pc] == "f0", "wrapper misses f0")
    take("call", BODY - WRAPPER)
    take("load", 0, 5, -8)
    take("shl", 0, 32)
    take("shr", 0, 32)
    take("leave")
    take("ret")
    for i, dest in enumerate(bad, 1):
        require(c.pc == dest + WRAPPER, "status return target changed")
        take("imm", 0, i << 32)
        take("leave")
        take("ret")
    require(c.pc == WRAPPER + 589, "wrapper not exhausted")

    def status(rows):
        value = bv(0)
        for test, result in reversed(rows):
            value = z.If(test, bv(result << 32), value)
        return value

    value = z.BitVec("internal_result", 64)
    queries.prove("foreign_wrapper_status_and_result", [],
        z.Or(status(decisions) != status(reference), z.LShR(value << 32, 32) != value & 0xffffffff))
    return status(reference) == 0


def prologue(code, first):
    c = Cursor(code, BODY)
    c.take("push", 5)
    c.take("mov", 5, 4)
    for size in (4096, FRAME - 4096):
        c.take("immediate_alu", "sub", 4, size)
        c.take("load", 11, 4, 0)
    c.take("store", 5, -8, 6)
    for index, slot in enumerate((-24, -16, -40, -32, -56, -48)):
        c.take("load", 0, 7, 8 * index)
        c.take("store", 5, slot, 0)
    c.take("jmp", first - BODY)
    require(c.pc == first, "changed entry transfer")


def stack_contract(words, admitted, queries):
    sp = z.BitVec("foreign_rsp", 64)
    caller = [admitted, z.UGE(sp, 32768), z.ULE(sp, MASK - 15), sp & 15 == 8]
    for i in (0, 2, 4):
        p, n = words[i:i + 2]
        caller.append(z.Or(n == 0, z.ULE(p + n, sp - 32768), z.UGE(p, sp + 8)))
    # Public push and allocation, CALL, hidden push, hidden allocation, CALL.
    public = sp - 8
    frame = public - 64 - 8 - 8
    rsp = frame - FRAME
    callee = rsp - 8
    argv, result = frame + INPUT, frame + OUTPUT
    p, n = words[4:6]
    safe = [public & 15 == 0, rsp & 15 == 0, callee & 15 == 8,
            z.UGE(callee, 16384), z.ULE(callee, MASK - 15),
            z.UGE(callee - 16384, sp - 32768), z.UGE(argv, callee + 8),
            z.UGE(result, callee + 8), z.ULE(result + 8, argv), z.ULE(argv + 32, frame),
            argv != 0, result != 0, z.UGE(argv + 32, argv), z.UGE(result + 8, result),
            z.ULE(n, EXTENT), z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p))),
            z.Or(n == 0, z.ULE(p + n, callee - 16384), z.UGE(p, callee + 8))]
    for base, size in ((argv, 32), (result, 8)):
        safe.append(z.Or(n == 0, z.ULE(p + n, base), z.UGE(p, base + size)))
    queries.prove("nested_stack_caller_exists", caller, n == EXTENT, "sat")
    queries.prove("nested_stack_disjointness_and_alignment", caller, z.Not(z.And(*safe)))


def word_effect(name, memory, pointer, offset, data, val):
    width = PROVED[name]
    if name in ("f36", "f38"):
        for i in range(width):
            memory = z.Store(memory, pointer + offset + i, z.Extract(8 * i + 7, 8 * i, data))
        return val(0), memory
    result = z.Concat(*[z.Select(memory, pointer + offset + i) for i in reversed(range(width))])
    return (z.ZeroExt(32, result) if width == 4 else result), memory


def helper_lemmas(checked, queries):
    # Derive the summaries used below from actual unmodified Core semantics.
    # The independent validator also checks each of these bodies on original
    # machine bytes, including abort paths, for the entire valid ABI domain.
    for name, width in PROVED.items():
        fn, blocks, _, closure = compiler.buffer_reference(checked, name, compiler.FOREIGN)
        t = _Theory(z, 30000, widths=WIDTHS_V2)
        t.arguments(fn)
        p, n, offset = t.words[:3]
        data = t.words[3] if len(t.words) == 4 else None
        ref = t.reference(fn, blocks, EXTENT, internal=closure)
        coverage, aborts, value, memory = t.merge(ref)
        result, expected = word_effect(name, t.memory, p, offset, data, t.bv)
        assumptions = [n == EXTENT, p != 0, z.UGE(p + n, p), z.ULE(offset, EXTENT - width)]
        queries.prove(name + "_word_effect", assumptions,
                      z.Or(z.Not(coverage), aborts, value != result, memory != expected))


def layout(blocks):
    # A proposed relation between SSA names and concrete frame words. It is
    # checked at entry and on every incoming edge, never taken from the emitter.
    names, cursor = {}, -8
    for block in blocks:
        for p in block["params"] + [v for op in block["ops"] for v in op["out"]]:
            require(p["name"] not in names, "ambiguous SSA slot")
            size = 16 if p["type"] in ("mutbuf", "readbuf") else 8
            cursor -= size
            names[p["name"]] = tuple(range(cursor, cursor + size, 8))
    require(cursor == -4472 and [names[p["name"]] for p in blocks[0]["params"]] ==
            [(-24, -16), (-40, -32), (-56, -48)], "unexpected entry layout")
    return names


def invariant(block, words, scalar):
    key = block["id"]
    result = []
    if key not in ("b0", "b1"):
        result.append(words[5] == EXTENT)
    if len(scalar) > 0:
        if key in ("b2", "b4", "b6"):
            result.append(scalar[0] == 0)
        else:
            result.append(z.ULE(scalar[0], 3 if key == "b7" else 2))
    if len(scalar) > 1:
        result.append(z.ULE(scalar[1], 1))
    return z.And(*result) if result else z.BoolVal(True)


def block_input(block, words, slots):
    key = block["id"]
    types = [p["type"] for p in block["params"]]
    require(types[:3] == ["readbuf", "mutbuf", "mutbuf"]
            and types[3:] in ([], ["u64"], ["u64", "bool"]), "unexpected block arguments")
    scalars = [z.BitVec(key + "_" + p["name"], 64) for p in block["params"][3:]]
    values = [tuple(words[i:i + 2]) for i in (0, 2, 4)] + scalars
    env, frame = {}, {}
    for param, value in zip(block["params"], values):
        name = param["name"]
        env[name] = value
        frame.update(zip(slots[name], value if isinstance(value, tuple) else (value,), strict=True))
    return env, frame, invariant(block, words, scalars)


def source_step(block, env, memory, words):
    events, faults = [], []
    key = block["id"]
    workspace, n = words[4:6]
    for index, op in enumerate(block["ops"]):
        name, attrs, out = op["op"], op["attrs"], op["out"]
        args = [env[k] for k in op["args"]]
        val = None
        if name == "const":
            val = bv(int(attrs["value"]))
        elif name == "buffer.len":
            val = args[0][1]
        elif name.startswith("compare."):
            a, b = args
            cond = {"eq": a == b, "ne": a != b, "lt": z.ULT(a, b), "gt": z.UGT(a, b)}[name[8:]]
            val = z.If(cond, bv(1), bv(0))
        elif name == "int.cast":
            require(attrs["mode"] == "wrap", "nonwrapping cast")
            width = WIDTHS_V2[out[0]["type"]]
            val = args[0] & bv((1 << width) - 1)
        elif name == "int.add.wrap":
            val = args[0] + args[1]
        elif name in ("buffer.load", "buffer.store", "buffer.fill_range"):
            p, length = args[0]
            off = args[1]
            faults.extend([p != workspace, length != n])
            if name == "buffer.fill_range":
                count, byte = args[2:]
                faults.extend([z.UGT(off, n), z.UGT(count, n - off)])
                q = z.BitVec(f"{key}_fill_index_{index}", 64)
                after = z.Lambda(q, z.If(z.And(z.UGE(q, p + off), z.ULT(q, p + off + count)),
                                          z.Extract(7, 0, byte), z.Select(memory, q)))
                events.append(("memset", [p + off, byte, count], None, memory, after))
                memory = after
            elif name == "buffer.load":
                faults.append(z.UGE(off, n))
                val = z.ZeroExt(56, z.Select(memory, p + off))
            else:
                faults.append(z.UGE(off, n))
                memory = z.Store(memory, p + off, z.Extract(7, 0, args[2]))
        elif name == "call":
            target = attrs["function"]
            flat = [v for a in args for v in (a if isinstance(a, tuple) else (a,))]
            require(out[0]["type"] == "u64" and target in PROVED.keys() | OPEN, "unknown f0 call")
            if target in PROVED:
                p, size, off = flat[:3]
                faults.extend([p != workspace, size != n, n != EXTENT, z.UGT(off, EXTENT - PROVED[target])])
                data = flat[3] if len(flat) == 4 else None
                val, after = word_effect(target, memory, p, off, data, bv)
            else:
                # Conditional interface, not a verified callee. On matching
                # normal returns permit ANY common u64 and caller byte array.
                val = z.BitVec(f"{key}_open_result_{index}", 64)
                after = byte_array(f"{key}_open_memory_{index}")
            events.append((target, flat, val, memory, after))
            memory = after
        else:
            raise ValueError("unexpected f0 operation " + name)
        if val is not None:
            require(len(out) == 1, "wrong value count")
            env[out[0]["name"]] = z.simplify(val)
        else:
            require(not out, "unmodeled output")
    term = block["term"]
    branches = {}
    if term["op"] == "ret":
        branches["return"] = (z.BoolVal(True), [env[term["values"][0]]])
    else:
        if term["op"] == "jump":
            edges = [(term, z.BoolVal(True))]
        else:
            require(term["op"] == "branch", "unrecognized terminator")
            cond = env[term["cond"]] != 0
            edges = [(term["then"], cond), (term["else"], z.Not(cond))]
        for edge, guard in edges:
            require(edge["target"] not in branches, "duplicated target")
            args = [env[k] for k in edge["args"]]
            branches[edge["target"]] = (guard, [w for a in args for w in (a if isinstance(a, tuple) else (a,))])
    return events, branches, memory, faults


def machine_step(code, calls, start, end, frame, memory, events, destinations, words, *, scanner=None):
    """Execute one complete interval. Only explicit edge JMPs leave it."""
    p, n = words[4:6]
    rbp = z.BitVec("body_rbp", 64)
    output_ptr = rbp + 72  # hidden RBP = public RBP - 80, result at public RBP - 8
    base_pc, trap_pc, size, argv, output = BODY, ABORT, FRAME, INPUT, OUTPUT
    if scanner is not None:
        base_pc, trap_pc, size, argv, output = scanner.layout
        output_ptr = z.BitVec("scanner_result_ptr", 64)
    frame[-8] = output_ptr
    pending = [(start, {}, frame, z.BoolVal(True), None)]
    event_index, insns = 0, set()
    faults, transfers, trace = [], {}, []
    while pending:
        pc, regs, stack, path, flags = pending.pop()
        result = None
        while True:
            require(start <= pc < end and pc not in insns, "unmodeled internal transfer")
            insns.add(pc)
            i = code[pc]
            op, a = i.op, i.args
            if op == "imm":
                regs[a[0]] = bv(a[1])
            elif op in ("load", "lea"):
                dst, base, slot = a
                require(base == 5 and -size <= slot <= -8 and slot % 8 == 0, "unbounded frame load")
                regs[dst] = stack[slot] if op == "load" else rbp + slot
            elif op == "store":
                base, disp, src = a
                if base == 10:
                    require(disp == 0 and result is None, "wrong result write")
                    faults.append(z.And(path, regs[10] != output_ptr))
                    result = regs[src]
                else:
                    require(base == 5 and -size <= disp < -8 and disp % 8 == 0, "unbounded frame store")
                    stack[disp] = regs[src]
            elif op in ("cmp", "add", "sub", "test"):
                dst, src = a
                left, right = regs[dst], regs[src]
                val = left & right if op == "test" else left + right if op == "add" else left - right
                cf = z.BoolVal(False) if op == "test" else z.ULT(val, left) if op == "add" else z.ULT(left, right)
                flags = (cf, val == 0)
                if op in ("add", "sub"):
                    regs[dst] = z.simplify(val)
            elif scanner is not None and op == "xor" and getattr(scanner, "allow_xor", False):
                dst, src = a
                regs[dst] = z.simplify(regs[dst] ^ regs[src])
                flags = None
            elif scanner is not None and op in ("and", "or", "imul", "shl_rax_cl", "shr_rax_cl"):
                if op in ("and", "or", "imul"):
                    dst, src = a
                    left, right = regs[dst], regs[src]
                    regs[dst] = z.simplify(left & right if op == "and" else left | right if op == "or" else left * right)
                else:
                    count = regs[1] & bv(63)
                    regs[0] = z.simplify(regs[0] << count if op == "shl_rax_cl" else z.LShR(regs[0], count))
                flags = None  # reject any subsequent use without redefinition
            elif op in ("shl", "shr"):
                dst, count = a
                regs[dst] = z.simplify(regs[dst] << count if op == "shl" else z.LShR(regs[dst], count))
                flags = None  # no flag read after a shift is admitted
            elif op in ("setcc", "jcc"):
                require(flags is not None, "undefined flags")
                require(a[0] != 6 or scanner is not None, "unsigned LE requires the scanner profile")
                cf, zf = flags
                cond = {2: cf, 3: z.Not(cf), 4: zf, 5: z.Not(zf), 6: z.Or(cf, zf), 7: z.And(z.Not(cf), z.Not(zf))}[a[0]]
                if op == "setcc":
                    regs[a[1]] = z.simplify((regs[a[1]] & bv(~255)) | z.If(cond, bv(1), bv(0)))
                else:
                    target = base_pc + a[1]
                    if scanner is not None and a[0] == 5:
                        pc = scanner.select(pc, code, insns, regs, stack, cond)
                        continue
                    if target == trap_pc:
                        if scanner is None:
                            faults.append(z.And(path, cond))
                        else:
                            faults.append(scanner.trap(path, cond, memory))
                    elif pc + i.size <= target < end and z.is_false(z.simplify(cond)):
                        # Zero-count memset bypass. Its decoded fallthrough
                        # remains mandatory and all interval bytes are checked.
                        pass
                    else:
                        require(pc < target < end and event_index == len(events) and result is None,
                                "unexpected branch before calls")
                        pending.append((target, dict(regs), dict(stack), z.And(path, cond), flags))
                    path = z.And(path, z.Not(cond))
            elif op in ("load8", "store8"):
                reg, base, disp = a if op == "load8" else (a[2], a[0], a[1])
                address = z.simplify(regs[base] + disp)
                if scanner is None:
                    faults.append(z.And(path, z.UGE(address - p, n)))
                else:
                    faults.append(scanner.data(path, address, op))
                if op == "load8":
                    regs[reg] = z.ZeroExt(56, z.Select(memory, address))
                else:
                    memory = z.Store(memory, address, z.Extract(7, 0, regs[reg]))
            elif op == "call":
                require(not pending and event_index < len(events) and result is None, "unmatched call")
                name, args, value, before, after = events[event_index]
                require(calls[pc] == name, "Core and original linked targets differ")
                if scanner is None:
                    faults.extend([z.Not(path), memory != before])
                else:
                    faults.extend([path != scanner.call_paths[event_index], z.And(path, memory != before)])
                if name == "memset":
                    actual = [regs[7], regs[6] & 255, regs[2]]
                    faults.extend([z.ULT(regs[7], p), z.UGT(regs[7], p + n), z.UGT(regs[2], p + n - regs[7])])
                else:
                    if scanner is None:
                        require(1 <= len(args) <= 6 and INPUT + 8 * len(args) <= -4528, "invalid argument area")
                    else:
                        scanner.check_call(name, len(args))
                    faults.extend([regs[7] != rbp + argv, regs[6] != rbp + output])
                    actual = [stack[argv + 8 * k] for k in range(len(args))]
                    stack[output] = value
                for left, right in zip(actual, args, strict=True):
                    faults.append(left != right if scanner is None else z.And(path, left != right))
                # The same summarized effect only follows a matched call.
                # Every mismatch above is an unconditional proof failure.
                memory = after
                event_index += 1
                trace.append({"pc": pc, "target": name, "argument_words": len(args),
                              "kind": "libc" if name == "memset" else "verified" if name in PROVED or scanner is not None else "open"})
                regs, flags = {}, None
            elif op in ("leave", "jmp"):
                require(event_index == len(events), "missing expected calls")
                if op == "leave":
                    require(result is not None and code[pc + i.size].op == "ret" and pc + i.size + 1 == end,
                            "return without final result, LEAVE or RET")
                    insns.add(pc + i.size)
                    target, actual = "return", [result]
                else:
                    require(result is None, "result stored before outgoing jump")
                    target, offsets = destinations[base_pc + a[0]]
                    actual = [stack[k] for k in offsets]
                require(target not in transfers, "duplicate outgoing transfer")
                transfers[target] = (path, actual, memory)
                break
            else:
                raise ValueError(f"unexpected f0 instruction {op} at {pc:x}")
            pc += i.size
    require(insns == {pc for pc in code if start <= pc < end}, "unobserved instructions in f0 block")
    if scanner is not None:
        require(not scanner.traps and not scanner.accesses, "unmatched scanner trap or access")
    return transfers, trace, faults


def prefix(by_name, admitted, words, queries):
    """Compose the proved steps up to the first unresolved call or early RET."""
    p, n = words[4:6]
    initial = byte_array("prefix_initial")
    for full, route in ((False, ("b0", "b1")), (True, ("b0", "b2", "b4", "b6", "b7", "b8"))):
        incoming, memory, failures = words, initial, []
        for index, key in enumerate(route):
            block = by_name[key]
            args = [tuple(incoming[i:i + 2]) for i in (0, 2, 4)] + incoming[6:]
            env = {param["name"]: value for param, value in zip(block["params"], args, strict=True)}
            failures.extend(a != b for a, b in zip(incoming[:6], words, strict=True))
            failures.append(z.Not(invariant(block, words, incoming[6:])))
            events, edges, after, _ = source_step(block, env, memory, words)
            if key == "b8":
                require([e[0] for e in events[:8]] == ["memset", "f38", *["f36"] * 5, "f30"],
                        "first open interface changed")
                _, actual, _, before_call, _ = events[7]
                failures.extend(a != b for a, b in zip(actual, [*words[:2], p, n], strict=True))
                # All earlier calls and the only local store in this prefix
                # have been proved in the block obligations. The interface
                # byte is observed before any open-call effect is applied.
                q = z.BitVec("arbitrary_workspace_offset", 64)
                clear = z.Or(*(z.And(z.UGE(q, start), z.ULT(q, stop)) for start, stop in (
                    (0, 256), (264, 280), (344, 352), (360, 376), (432, 440),
                    (858368, 875776), (924928, 926464))))
                expected = z.If(q == 432, 1, z.If(q == 248, 4,
                    z.If(clear, z.BitVecVal(0, 8), z.Select(initial, p + q))))
                failures.append(z.And(z.ULT(q, n), z.Select(before_call, p + q) != expected))
            else:
                require(all(e[0] not in OPEN for e in events), "unexpected earlier open call")
                target = "return" if key == "b1" else route[index + 1]
                guard, incoming = edges[target]
                failures.append(z.Not(guard))
                memory = after
                if key == "b1":
                    failures.extend([incoming[0] != 0xfffffffe, initial != memory])
        label = "first_f30_interface" if full else "short_workspace_return"
        assumptions = [admitted, n == EXTENT if full else z.ULT(n, EXTENT)]
        queries.prove(label + "_exists", assumptions, z.BoolVal(True), "sat")
        queries.prove(label, assumptions, z.Or(*failures))


def prove_blocks(checked, wrapper, code, calls, queries):
    blocks = checked.as_dict()["functions"][0]["blocks"]
    by_name = {b["id"]: b for b in blocks}
    slots = layout(blocks)
    starts = sorted({BODY + i.args[0] for i in code.values() if i.op == "jmp"})
    require(len(starts) == len(by_name) == 52 and len(code) == 3276, "unexpected f0 control flow")
    destinations = {pc: (b["id"], [k for p in b["params"] for k in slots[p["name"]]])
                    for pc, b in zip(starts, blocks, strict=True)}
    words = [z.BitVec(f"descriptor_{i}", 64) for i in range(6)]
    admitted = public_guard(wrapper, calls, words, queries)
    prologue(code, starts[0])
    stack_contract(words, admitted, queries)
    rows, backedges, targets = {}, [], Counter()
    for block, start, end in zip(blocks, starts, starts[1:] + [ABORT], strict=True):
        key = block["id"]
        env, frame, inv = block_input(block, words, slots)
        memory = byte_array(key + "_memory")
        events, expected, final_memory, problems = source_step(block, env, memory, words)
        actual, trace, issues = machine_step(code, calls, start, end, frame, memory, events, destinations, words)
        require(set(expected) == set(actual), "different outgoing edges at " + key)
        problems.extend(issues)
        problems.append(z.Not(z.Or(*(v[0] for v in actual.values()))))
        for target, (guard, arguments) in expected.items():
            path, values, mem = actual[target]
            problems.append(guard != path)
            conditions = [l != r for l, r in zip(arguments, values, strict=True)]
            conditions.append(final_memory != mem)
            if target != "return":
                conditions.extend(a != b for a, b in zip(values[:6], words, strict=True))
                conditions.append(z.Not(invariant(by_name[target], words, values[6:])))
                if starts[list(by_name).index(target)] <= start:
                    backedges.append((key, target))
            problems.append(z.And(path, z.Or(*conditions)))
        queries.prove(key + "_live_in_exists", [admitted], inv, "sat")
        queries.prove(key + "_step", [admitted, inv], z.Or(*problems))
        rows[key] = {"interval": [start, end], "targets": list(expected), "events": trace}
        targets.update(event["target"] for event in trace)
    require(backedges == [("b31", "b28"), ("b61", "b7"), ("b62", "b7")], "changed loop transfers")
    require({k: targets[k] for k in PROVED} == {"f36": 10, "f37": 2, "f38": 2, "f39": 12}
            and targets["memset"] == 3 and sum(targets.values()) == 53 and targets.keys() == OPEN | PROVED.keys() | {"memset"},
            "unexpected f0 call profile")
    prefix(by_name, admitted, words, queries)
    return {"blocks": rows, "backedges": backedges, "targets": dict(targets),
            "verified_helper_sites": 26, "conditional_sites": 24, "memset_sites": 3,
            "conditional_functions": sorted(OPEN), "internal_instructions": len(code),
            "wrapper_instructions": len(wrapper), "source_operations": sum(len(b["ops"]) for b in blocks)}


def run(output, expected_head, *, supplied, manifest, pin):
    before = checkout_identity(expected_head, required_sources=FILES)
    # A report file cannot substitute for fresh checks of any helper.
    proof = fragments.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin, internal_buffers=True)
    require(proof["complete"] and proof["artifact_layout"] == compiler.BUFFER_LAYOUT and
            proof["head"] == before["head"] and proof["tree"] == before["tree"]
            and all(proof["entries"][k]["status"] == "smt_validated" for k in PROVED), "incomplete helper proof")
    checked = assemble_program((ROOT / fragments.SOURCE).read_text(encoding="ascii"))
    obj = fragments._bounded_original(output / "compiler.o", compiler.OBJECT_SHA256)
    image = fragments._bounded_original(output / "compiler.so", compiler.IMAGE_SHA256)
    wrapper, code, calls = read_inputs(checked, obj, image)
    queries = Queries(output / "caller-queries")
    helper_lemmas(checked, queries)
    shape = prove_blocks(checked, wrapper, code, calls, queries)
    require(len(queries.results) == 115 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete proof or changed checkout")
    result = {"schema": "hepta.hia.selfhost-f0-conditional-caller.v1",
        "head": before["head"], "tree": before["tree"], "source_inventory_sha256": before["file_inventory_sha256"],
        "core_sha256": checked.sha256, "object_sha256": digest(obj), "final_image_sha256": digest(image),
        "helper_report_sha256": digest((output / "report.json").read_bytes()),
        "status": "conditional_caller_steps_checked", "shape": shape, "queries": queries.results,
        "assumptions": ["live initialized data, exclusive mutable loans and 32 KiB disjoint caller stack",
            "SysV stack, conforming loader, memset and nonreturning abort",
            "matching behavior on 24 unproved calls, including memory and preserved caller slots",
            "the independent Python models, Core verifier and pinned Z3"],
        "compiler_executed": False, "execution_authority_granted": False, "f0_refinement_proved": False,
        "loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "f0-calls.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--encoding-manifest", type=Path)
    inputs.add_argument("--supplied-directory", type=Path)
    parser.add_argument("--encoding-manifest-sha256")
    options = parser.parse_args()
    result = run(options.output, options.expected_head, supplied=options.supplied_directory,
                 manifest=options.encoding_manifest, pin=options.encoding_manifest_sha256)
    shape = result["shape"]
    print(json.dumps({"status": result["status"], "caller_queries_replayed": len(result["queries"]),
                      "blocks": len(shape["blocks"]), "verified_helper_sites": shape["verified_helper_sites"],
                      "conditional_sites": shape["conditional_sites"], "loop_termination_proved": False,
                      "f0_refinement_proved": False}, sort_keys=True))


if __name__ == "__main__":
    main()
