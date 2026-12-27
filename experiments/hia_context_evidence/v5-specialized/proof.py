"""Bounded instruction model for four named functions in the pinned linked image only."""

import gzip
import json
from pathlib import Path
import re
import sys

import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench import HERE, dump, guard, inputs, sha, verify_link  # noqa:E402

M = 2**32 - 1
CUT = 92681
START = 0x1008  # concrete base for a bounded stack-offset model
X, B, BP = z.BitVecs("word0 word1 incoming_bp", 64)
proofs = []
controls = []


def check(label, condition, *, counterexample=False):
    solver = z.Solver()
    solver.set(timeout=12000)
    solver.add(z.Not(condition))
    answer = solver.check()
    if counterexample:
        guard(answer == z.sat, label)
        controls.append(label)
    else:
        if answer == z.sat:
            raise ValueError((label, str(solver.model())))
        guard(answer == z.unsat, label)
        proofs.append(label)


def word(value):
    return z.BitVecVal(value, 64) if type(value) is int else value


def u32(value):
    return z.ZeroExt(32, z.Extract(31, 0, value))


def math_lemmas():
    """s is unsigned total, k descends. Twice the final value avoids integer division."""
    s, k = z.Ints("s k")
    valid = z.And(0 <= s, s <= M, k >= 1, k <= M)

    def result2(a, b):
        candidate = 2 * a + b * (b + 1)
        return z.If(candidate < 2 * M, candidate, 2 * M)

    check("loop.base", z.Implies(z.And(0 <= s, s <= M), result2(s, 0) == 2 * s))
    check(
        "loop.normal",
        z.Implies(z.And(valid, s + k <= M), result2(s, k) == result2(s + k, k - 1)),
    )
    check(
        "loop.skip_overflow",
        z.Implies(z.And(valid, s + k > M), result2(s, k) == result2(s, k - 1)),
    )
    a, b = z.BitVecs("sum k32", 32)
    check(
        "loop.wrapped_max_step",
        z.If(z.ULT(a, a + b), a + b, a)
        == z.If(z.ULE(z.ZeroExt(1, a) + z.ZeroExt(1, b), M), a + b, a),
    )
    check("loop.strict_descent", z.Implies(b != 0, z.ULT(b - 1, b)))
    check(
        "bound.product_u64",
        z.Implies(z.And(k >= 0, k <= M), z.And(k + 1 < 2**64, k * (k + 1) < 2**64)),
    )
    for parity in (0, 1):
        v = 2 * k + parity
        check(
            f"bound.even_product.{parity}",
            v * (v + 1) == 2 * (k + parity) * (2 * k + 1),
        )
    check(
        "group.cut",
        z.Implies(z.And(k >= 0, k <= M), (k * (k + 1) <= 2 * M) == (k <= CUT)),
    )
    check(
        "group.sum_four",
        z.Implies(
            z.And(valid, k >= 4, 2 * s + k * (k + 1) <= 2 * M),
            z.And(
                4 * k < 2**32,
                4 * k - 6 >= 0,
                s + 4 * k - 6 <= M,
                k - 4 < k,
                k - 4 >= 0,
                2 * (s + 4 * k - 6) + (k - 4) * (k - 3) == 2 * s + k * (k + 1),
            ),
        ),
    )
    check(
        "group.tail",
        z.Implies(z.And(k >= 0, k < 4), 2 * z.If(k < 2, k, 3 * k - 3) == k * (k + 1)),
    )
    check(
        "negative.unsaturated",
        z.Implies(k == CUT + 1, k * (k + 1) == result2(0, k)),
        counterexample=True,
    )
    check(
        "negative.wrong_group_bias",
        z.Implies(k == 4, 2 * (4 * k - 5) == k * (k + 1)),
        counterexample=True,
    )
    check(
        "negative.flow_missing_constant",
        z.Implies(a == 0, a + a == a + a + 2),
        counterexample=True,
    )


def table(assembly, row):
    start = row["base"]
    end = start + row["text_bytes"]
    result = {}
    for line in assembly.splitlines():
        if not re.match(r"\s+[0-9a-f]+:\t", line):
            continue
        addr, hexstr, asm = line.split("\t", 2)
        pc = int(addr[:-1], 16)
        if not start <= pc < end:
            continue
        raw = bytes.fromhex(hexstr)
        opcode, *rest = asm.strip().removeprefix("rex ").split(None, 1)
        operands = rest[0].split(",") if rest else []
        if opcode in ("call", "jmp", "je", "jne", "jae"):
            jump = int(operands[0].split()[0], 16)
            guard(
                jump == pc + len(raw) + int.from_bytes(raw[-4:], "little", signed=True),
                "rel32",
            )
            operands = [jump]
        result[pc] = (opcode, operands, pc + len(raw))
    guard(min(result) == start and result[max(result)][2] == end, "body bounds")
    return result


def execute(name, row, assembly):
    """Only the observed MOV, ALU and branch forms are supported."""
    code = table(assembly, row)
    seen = set()
    low = START
    exits = 0
    branches = 0
    backs = {ops[0] for p, (op, ops, _) in code.items() if op == "jmp" and ops[0] < p}
    guard(len(backs) is int(name == "pure_fold"), "one expected back edge")
    loop = next(iter(backs), None)
    reg0 = {"rdi": X, "rsi": B, "rsp": START, "rbp": BP}
    mem0 = {START: "return"}

    def run(position, regs, mem):
        nonlocal low, branches, exits
        work = [(position, regs, mem, None, z.BoolVal(True))]
        results = {}
        while work:
            pc, r, m, flags, path = work.pop()

            def address(loc):
                base, disp = re.fullmatch(
                    r"(?:QWORD PTR )?\[(\w+)([+-]0x[0-9a-f]+)\]", loc
                ).groups()
                ptr = r[base] + int(disp, 16)
                guard(
                    type(ptr) is int and r["rsp"] <= ptr < START and ptr % 8 == 0,
                    "stack address",
                )
                return ptr

            def load(loc):
                if loc.startswith("QWORD"):
                    return m[address(loc)]
                if loc.startswith("0x"):
                    return word(int(loc, 16))
                return r[loc]

            def store(dst, value):
                if dst.startswith("QWORD"):
                    m[address(dst)] = value
                elif dst in {
                    "rax",
                    "rcx",
                    "r8",
                    "r9",
                    "r10",
                    "r11",
                    "rdi",
                    "rsi",
                    "rbp",
                }:
                    r[dst] = value
                elif dst in {"eax", "r11d"}:
                    r[{"eax": "rax", "r11d": "r11"}[dst]] = u32(value)
                else:
                    raise ValueError(dst)

            for _ in range(len(code) + 1):
                op, args, nxt = code[pc]
                seen.add(pc)
                d = args[0] if args else None
                if op == "push":
                    guard(args == ["rbp"], "push")
                    r["rsp"] -= 8
                    m[r["rsp"]] = r["rbp"]
                elif op == "leave":
                    r["rsp"] = r["rbp"] + 8
                    r["rbp"] = m[r["rsp"] - 8]
                elif op == "sub" and d == "rsp":
                    r["rsp"] -= int(args[1], 16)
                    flags = None
                elif op in ("mov", "movabs"):
                    if args == ["r11", "QWORD PTR [rsp+0x0]"]:
                        store(d, z.BitVec(f"probe_{pc}", 64))
                    else:
                        store(d, load(args[1]))
                elif op == "lea":
                    store(d, address(args[1]))
                elif op in ("add", "sub", "and", "imul", "shr", "shl"):
                    x = load(d)
                    if args[1] == "cl":
                        y = z.simplify(r["rcx"])
                        guard(z.is_bv_value(y) and y.as_long() == 1, "constant shift")
                    else:
                        y = load(args[1])
                    zval = {
                        "add": lambda: x + y,
                        "sub": lambda: x - y,
                        "imul": lambda: x * y,
                        "and": lambda: x & y,
                        "shr": lambda: z.LShR(x, y),
                        "shl": lambda: x << y,
                    }[op]()
                    store(d, z.simplify(zval))
                    flags = None
                elif op in ("cmp", "test"):
                    x, y = map(load, args)
                    flags = (
                        {"e": (x & y) == 0, "ne": (x & y) != 0}
                        if op == "test"
                        else {
                            "a": z.UGT(x, y),
                            "ae": z.UGE(x, y),
                            "b": z.ULT(x, y),
                            "be": z.ULE(x, y),
                        }
                    )
                elif op in ("seta", "setb", "setbe"):
                    guard(
                        d == "al" and z.is_true(z.simplify(r["rax"] == 0)),
                        "zeroed upper bits",
                    )
                    r["rax"] = z.If(flags[op[3:]], word(1), word(0))
                elif op == "cmovne":
                    store(d, z.If(flags["ne"], load(args[1]), load(d)))
                elif op == "jmp":
                    nxt = d
                elif op in ("je", "jne", "jae"):
                    yes = flags[op[1:]]
                    branches += 1
                    work.append((d, r.copy(), m.copy(), flags, z.And(path, yes)))
                    path = z.And(path, z.Not(yes))
                elif op == "call":
                    if d != row["base"]:
                        guard(d not in code, "unknown call")
                        check(name + ".trap_unreachable", z.Not(path))
                        break
                    guard(r["rsp"] % 16 == 0, "SysV call alignment")
                    r["rsp"] -= 8
                    m[r["rsp"]] = nxt
                    nxt = d
                    flags = None
                elif op == "ret":
                    nxt = m[r["rsp"]]
                    r["rsp"] += 8
                    if nxt == "return":
                        guard(r["rsp"] == START + 8, "unbalanced rsp")
                        exits += 1
                        check(
                            name + ".rbp." + str(exits), z.Implies(path, r["rbp"] == BP)
                        )
                        results.setdefault("returns", []).append((path, r["rax"]))
                        break
                    guard(type(nxt) is int and nxt in code, "return target")
                else:
                    raise ValueError((op, args))
                low = min(low, r["rsp"])
                guard(START - low <= 512, "stack budget")
                if nxt == loop:
                    guard("head" not in results, "unexpected head")
                    results["head"] = (path, r, m)
                    break
                pc = nxt
            else:
                raise ValueError("unexpected cycle")
        return results

    result = run(row["export"], reg0, mem0)
    n = u32(X)
    if name == "pure_fold":
        ((big, maxvalue),) = result["returns"]
        path, r, m = result["head"]
        check(
            name + ".entry",
            z.And(
                big == z.UGT(n, CUT),
                path == z.ULE(n, CUT),
                maxvalue == M,
                r["r8"] == n,
                r["r9"] == 0,
            ),
        )
        # At the cutpoint, abstract every local except the caller's saved state and out pointer.
        bp = r["rbp"]
        regs = {"rsp": r["rsp"], "rbp": bp}
        frame = {p: v for p, v in m.items() if p >= bp - 8}
        k, s = z.BitVecs("remain accumulated", 32)
        regs.update(r8=z.ZeroExt(32, k), r9=z.ZeroExt(32, s))
        step = run(loop, regs.copy(), frame.copy())
        advance, updated, after = step["head"]
        guard(
            all(updated[key] == regs[key] for key in ("rsp", "rbp"))
            and all(after[p] is v for p, v in frame.items()),
            "inductive frame",
        )
        check(
            name + ".step",
            z.And(
                advance == z.UGE(k, 4),
                updated["r8"] == z.ZeroExt(32, k - 4),
                updated["r9"] == z.ZeroExt(32, s + 4 * k - 6),
            ),
        )
        ((finish, last),) = step["returns"]
        tail = z.If(
            k == 0, 0 + word(0), z.If(k == 1, word(1), z.If(k == 2, word(3), word(6)))
        )
        check(
            name + ".tail",
            z.And(
                finish == z.ULT(k, 4),
                z.Implies(finish, last == u32(z.ZeroExt(32, s) + tail)),
            ),
        )
    else:
        if name.endswith("_choose"):
            expected = u32(z.If((B & 1) == 1, n + 1, n + n + 2))
        else:
            half = z.LShR(n * (n + 1), 1)
            expected = z.If(z.ULE(half, M), half, word(M))
        check(name + ".total", z.Or(*[p for p, v in result["returns"]]))
        for index, (path, value) in enumerate(result["returns"]):
            check(name + ".return." + str(index), z.Implies(path, value == expected))
    dead = [op for pc, (op, args, nxt) in code.items() if pc not in seen]
    guard(dead in (["call", "ud2"], ["ud2"]), "unexpected unreachable section")
    return {
        "modelled_instructions": len(seen),
        "unvisited": dead,
        "path_splits": branches,
        "peak_stack_below_entry": START - low,
        "loop_backedges": len(backs),
        "linked_text_sha256": row["linked_text_sha256"],
    }


def main():
    files = inputs()
    dest = HERE / "measurements"
    raw = (dest / "build.json").read_bytes()
    guard(
        sha(raw) == "fec9dc71b4137942bc2453ee4ff7a2494134f6d5b53d50c6bc048343647e9652",
        "fixed linked run",
    )
    receipt = json.loads(raw)
    assembly = gzip.decompress((dest / "disassembly.txt.gz").read_bytes()).decode()
    sym = (dest / "symbols.txt").read_text()
    guard(
        sha(assembly.encode()) == receipt["asm_sha256"]
        and sha(sym.encode()) == receipt["symbols_sha256"],
        "decoded image",
    )
    linked = verify_link(None, files, sym, assembly)
    guard(linked["hia"] == receipt["linked"]["hia"], "linked bytes")
    for case in ("FLOW", "LOOP"):
        for method in ("pure", "special"):
            key = f"cases/{case}.{method}.o"
            corrupt = bytearray(files[key])
            corrupt[64] ^= 1
            try:
                verify_link(None, {**files, key: bytes(corrupt)}, sym, assembly)
            except ValueError as exc:
                guard(str(exc) == "new linked text", "unexpected rejection")
            else:
                raise ValueError("linked mutation accepted")
    math_lemmas()
    reports = {
        k: execute(k, linked["hia"][k], assembly)
        for k in ("pure_choose", "special_choose", "pure_fold", "special_fold")
    }
    print(
        dump(
            {
                "z3": z.get_version_string(),
                "all_unsat": proofs,
                "sat_controls": controls,
                "linked_mutations_rejected": 4,
                "linked": reports,
                "image_sha256": receipt["linked"]["sha256"],
            }
        ),
        end="",
    )


if __name__ == "__main__":
    main()
