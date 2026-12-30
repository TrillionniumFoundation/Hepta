# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed AArch64 and x86-64 models. No solver, native execution, or untrusted object input."""
from struct import iter_unpack
from capture import need, digest, compact

MASK = (1 << 32)-1
REGS = {0, 1, 2, 3, 4, 5, 9, 10, 11}


def vector(coeffs):
    return ("u32", tuple(c & MASK for c in coeffs))


def constant(n):
    need(type(n) is int and 0 <= n <= MASK, "literal")
    return vector([n]+[0]*6)


def args(n):
    need(0 <= n <= 6, "arity")
    return [vector([0]+[int(i == j) for j in range(6)]) for i in range(n)]


def linear(expr):
    need(expr[0] == "u32", "expected affine expression")
    return expr[1]


def scalar(expr):
    row = linear(expr)
    need(not any(row[1:]), "constant operand required")
    return row[0]


def op(kind, left, right):
    a, b = linear(left), linear(right)
    if kind == "add":
        return vector(x+y for x, y in zip(a, b))
    if kind == "sub":
        return vector(x-y for x, y in zip(a, b))
    if kind == "mul":
        if any(a[1:]):
            return vector(x*scalar(right) for x in a)
        return vector(scalar(left)*y for y in b)
    need(kind == "and" and scalar(right) in (1, 255), "mask")
    return ("mask", left, scalar(right))


def equal(x, y):
    need(x[0] in ("u32", "mask") and y[0] in ("u32", "mask"), "comparison")
    return ("equal", x, y)


def select(c, yes, no):
    need(c[0] == "equal" and yes[0] in ("u32", "mask") and no[0] in ("u32", "mask"),
         "conditional value")
    return ("if", c, yes, no)


def core(doc):
    fn, = doc["functions"]
    block, = fn["blocks"]
    n = len(fn["params"])
    need(doc["exports"] == [fn["name"]] and fn["effects"] == [] and
         fn["returns"] == ["u32"] and fn["entry"] == block["id"] and
         block["params"] == fn["params"] and all(p["type"] == "u32" for p in fn["params"]),
         "straight-line flow")
    env = {p["name"]: a for p, a in zip(fn["params"], args(n))}
    need(len(env) == n and len(block["ops"]) <= 64, "inputs")
    arithmetic = {"int.add.wrap": "add", "int.sub.wrap": "sub",
                  "int.mul.wrap": "mul", "bit.and": "and"}
    for instr in block["ops"]:
        dst, = instr["out"]
        cells = [env[x] for x in instr["args"]]
        name = instr["op"]
        if name == "const":
            need(not cells and set(instr["attrs"]) == {"value"}, "constant")
            value = constant(instr["attrs"]["value"])
        else:
            need(not instr["attrs"], "unexpected attribute")
            if name == "compare.eq":
                value = equal(*cells)
            elif name == "select":
                value = select(*cells)
            else:
                value = op(arithmetic[name], *cells)
        need(dst["name"] not in env and dst["type"] ==
             ("bool" if value[0] == "equal" else "u32"), "SSA")
        env[dst["name"]] = value
    term = block["term"]
    out, = term["values"]
    need(term["op"] == "ret" and env[out][0] != "equal", "return")
    return fn["name"], n, env[out]


def plan(text, symbol, arity):
    head, *steps, ret = text.splitlines()
    need(head == f"HIAREG01 {arity} {symbol}" and ret == "ret" and text.endswith("\n")
         and 1 <= len(steps) <= 128, "plan")
    regs = {"r%d"%(i+1): x for i, x in enumerate(args(arity))}
    cond = None
    for line in steps:
        code, dst, src = line.split()
        if code == "lit":
            regs[dst] = constant(int(src, 16))
        elif code == "mov":
            regs[dst] = regs[src]
        elif code == "cmp":
            cond = equal(regs[dst], regs[src])
        elif code == "ceq":
            regs[dst] = select(cond, regs[src], regs[dst])
        else:
            regs[dst] = op(code, regs[dst], regs[src])
            cond = None
    return regs["r0"]


def machine(body, arity, flow):
    w = [x for x, in iter_unpack("<I", body)]
    need(3 <= len(w) <= 260 and w[-1] == 0xd65f03c0, "ret x30")
    if flow:
        need(w[0] == 0xd10903ff and w[-2] == 0x910903ff, "576-byte frame")
        w = w[1:-2]
    else:
        need(w[-2] == 0x2a0903e0, "mov w0, w9")
        w = w[:-1]
    regs = dict(enumerate(args(arity)))
    stack = {}
    eq = None
    i = 0
    while i < len(w):
        word = w[i]
        i += 1
        d, n, m = word & 31, (word >> 5) & 31, (word >> 16) & 31
        binary = word & 0xffe0fc00
        if word & 0xffc003e0 in (0xb90003e0, 0xb94003e0):
            slot = (word >> 10) & 4095
            need(flow and slot < 144 and d in REGS, "in-frame u32")
            if (word >> 22) & 1:
                regs[d] = stack[slot]
            else:
                stack[slot] = regs[d]
        elif word & 0xffe00000 == 0x52800000:
            need(d in REGS, "movz")
            num = (word >> 5) & 65535
            if i < len(w) and w[i] & 0xffe0001f == 0x72a00000 | d:
                num |= ((w[i] >> 5) & 65535) << 16
                i += 1
            regs[d] = constant(num)
        elif word & 0xffe0ffe0 == 0x2a0003e0:
            need(d in REGS, "mov")
            regs[d] = regs[m]
        elif binary == 0x6b000000 and d == 31:
            eq = equal(regs[n], regs[m])
        elif word == 0x1a9f17e9:
            need(eq is not None, "cset w9, eq")
            regs[9] = eq
        elif word == 0x7100013f:
            need(i < len(w) and w[i] == 0x1a8b1149, "cmp w9, #0 and csel ne")
            regs[9] = select(regs[9], regs[10], regs[11])
            i += 1
            eq = None
        elif word == 0x1a890009:
            regs[9] = select(eq, regs[0], regs[9])
        else:
            operations = {0x0b000000: "add", 0x2b000000: "add", 0x4b000000: "sub",
                          0x6b000000: "sub", 0x1b007c00: "mul", 0x0a000000: "and"}
            need(d in REGS and binary in operations, "unsupported arithmetic")
            regs[d] = op(operations[binary], regs[n], regs[m])
            eq = None
    return regs[0]



def x86(body, arity, flow, win):
    # Fixed SysV and Win64 encodings described by x86_model, register_check and coff.
    from struct import pack, unpack_from
    values = args(arity)
    abi = (1, 2, 8, 9) if win else (7, 6, 2, 1, 8, 9)
    regs = dict(zip(abi, values))
    stack = {}
    prologue = b""
    epilogue = b"\xc3"
    permits = {0, 1, 2, 8, 9, 10, 11}
    if not win:
        permits.update((6, 7))
    if flow:
        frame = 584 if win else 576
        prologue = b"\x48\x81\xec"+pack("<I", frame)
        epilogue = b"\x48\x81\xc4"+pack("<I", frame)+epilogue
        if win:
            for i in range(4, arity):
                stack[frame+8*(i+1)] = values[i]
    elif win:
        if body.startswith(b"\x57\x56\x48\x83\xec\x08"):
            prologue = b"\x57\x56\x48\x83\xec\x08"
            epilogue = b"\x48\x83\xc4\x08\x5e\x5f"+epilogue
            permits.update((6, 7))
        saved = 24 if prologue else 0
        for i in range(4, arity):
            prologue += bytes((0x44, 0x8b, 0x54+8*(i-4), 0x24, 8*(i+1)+saved))
            regs[10+i-4] = values[i]
    need(body.startswith(prologue) and body.endswith(epilogue) and
         len(prologue)+len(epilogue) < len(body) <= 1024, "x64 calling convention")
    data = body[len(prologue):-len(epilogue)]
    eq = None
    pc = 0
    while pc < len(data):
        if data.startswith(b"\x39\xc8\x0f\x94\xc0\x0f\xb6\xc0", pc):
            need(flow, "cmp, sete, movzx")
            regs[0] = equal(regs[0], regs[1])
            eq = None
            pc += 8
            continue
        if data.startswith(b"\x85\xc0\x0f\x45\xd1\x89\xd0", pc):
            need(flow, "test, cmovne, mov")
            regs[0] = regs[2] = select(regs[0], regs[1], regs[2])
            eq = None
            pc += 7
            continue
        rex = data[pc] if data[pc] in (0x41, 0x44, 0x45) else 0
        pc += int(bool(rex))
        opcode = data[pc]
        pc += 1
        if 0xb8 <= opcode <= 0xbf:
            dst = opcode-0xb8 + 8*(rex & 1)
            need(dst in permits and rex in (0, 0x41), "mov immediate")
            regs[dst] = constant(unpack_from("<I", data, pc)[0])
            pc += 4
            continue
        if opcode == 15:
            opcode = 0xf00 + data[pc]
            pc += 1
        mod = data[pc]
        pc += 1
        reg = ((mod >> 3) & 7)+2*(rex & 4)
        need(reg in permits, "register")
        if mod >> 6 != 3:
            need(flow and rex in (0, 0x44) and mod & 0xc7 == 0x84 and data[pc] == 0x24,
                 "stack address")
            disp = unpack_from("<i", data, pc+1)[0]
            pc += 5
            slot = 0 <= disp < 576 and disp % 4 == 0
            if opcode == 0x89:
                need(slot, "stack write")
                stack[disp] = regs[reg]
            else:
                need(opcode == 0x8b and disp in stack, "stack read")
                regs[reg] = stack[disp]
            continue
        rm = (mod & 7)+8*(rex & 1)
        need(rm in permits, "register operand")
        if opcode == 0x89:
            regs[rm] = regs[reg]
        elif opcode == 0x39:
            eq = equal(regs[rm], regs[reg])
        elif opcode == 0xf44:
            regs[reg] = select(eq, regs[rm], regs[reg])
        elif opcode == 0xfaf:
            regs[reg] = op("mul", regs[reg], regs[rm])
            eq = None
        else:
            regs[rm] = op({0x01: "add", 0x29: "sub", 0x21: "and"}[opcode], regs[rm], regs[reg])
            eq = None
    need(pc == len(data), "complete x64 body")
    return regs[0]


def counterexample(reference, candidate, count):
    # Distinct affine maps must disagree on zero or a unit vector.
    lhs, rhs = linear(reference), linear(candidate)
    for i in range(count+1):
        before = (lhs[0]+(lhs[i] if i else 0)) & MASK
        after = (rhs[0]+(rhs[i] if i else 0)) & MASK
        if before != after:
            return dict(inputs=[int(k == i) for k in range(1, count+1)],
                        original=before, candidate=after)
    raise ValueError("no affine witness")


def check(agent, case, row):
    import json
    from capture import raw, X64, WIN
    symbol, n, expected = core(json.loads(raw(row["core"])))
    target = row["target"]
    base = agent.text_of(raw(row["baseline"]), target)[0]
    def evaluate(data, flow):
        if target in (X64, WIN):
            return x86(data, n, flow, target == WIN)
        return machine(data, n, flow)
    need(evaluate(base, True) == expected, "actual flow vs native Core")
    results = []
    for index, item in enumerate(row["plans"]):
        code = agent.text_of(raw(item["artifact"]), target)[0]
        actual = evaluate(code, False)
        need(actual == plan(case["plans"][index], symbol, n), "plan vs native artifact")
        witness = None if actual == expected else counterexample(expected, actual, n)
        results.append([digest(compact(actual)), witness])
    return [case["case"], target, digest(compact(expected)), results]
