"""Extend the frozen WSP proof model by the exact JNE / load / store / JMP / load / store diamond."""

import json
import re
import struct
import sys
import tempfile
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
assert (
    __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
)
sys.path[:0] = [
    str(HERE),
    str(Path(sys.argv[1]).resolve()),
    str(Path(sys.argv[2]).resolve()),
]
from inputs import unpack, OLD, MODES, sha  # noqa: E402
from reference.semantics import bv, decode, section  # noqa: E402
import z3 as z  # noqa: E402
import cvc5  # noqa: E402


# Rule, bounded Core and two-solver adapters from reference/compare.py.
def spec(name, x):
    def finite(word):
        return z.Extract(62, 52, word) != 2047

    def negative(word):
        return z.Extract(63, 63, word) == 1

    def nonnegative(word):
        return z.Or(z.Not(negative(word)), z.Extract(62, 0, word) == 0)

    if name == "wsp_clock_select":
        parent, candidate, tick, want = x
        return z.If(z.And(tick == want, z.ULT(tick, bv(7))), candidate, parent)
    if name == "wsp_local_fosd_select":
        a, b, cdf, mean, scope = x
        allow = z.And(
            z.Or(a == 1, a == 2, a == 3),
            z.Or(b == 0, b == 4, b == 5),
            finite(cdf),
            nonnegative(cdf),
            finite(mean),
            nonnegative(mean),
            z.Extract(62, 0, mean) != 0,
            scope == 1,
        )
        return z.If(allow, b, a)
    assert name == "wsp_quality_gate"
    m, r, c, j, minimum, scope = x
    # The public diagnostic mask uses comparisons of binary64 encodings even
    # on nonfinite words. Semantic acceptance of the final mask is separate.
    errors = [
        z.Or(*[z.Not(finite(q)) for q in x[:5]]),
        z.Not(nonnegative(m)),
        z.Not(nonnegative(r)),
        z.Not(nonnegative(c)),
        z.Or(negative(j), z.ULE(j, minimum)),
        negative(minimum),
        scope != 2,
    ]
    result = bv(0)
    for k, cond in enumerate(errors):
        result = result | z.If(cond, bv(1 << k), bv(0))
    return result


def core(fn, x):
    # Interpret only the finite primitive vocabulary of these three kernels.
    d = {a["name"]: b for a, b in zip(fn["params"], x, strict=True)}
    (block,) = fn["blocks"]
    assert fn["params"] == block["params"] and all(
        q["type"] == "u64" for q in fn["params"]
    )
    dispatch = {
        "bit.and": lambda a, b: a & b,
        "bit.or": lambda a, b: a | b,
        "select": z.If,
        "bool.or": z.Or,
        "bool.and": z.And,
        "compare.eq": lambda a, b: a == b,
        "compare.lt": z.ULT,
        "compare.le": z.ULE,
        "compare.gt": z.UGT,
        "compare.ge": z.UGE,
    }
    for r in block["ops"]:
        (out,) = r["out"]
        op = r["op"]
        v = (
            bv(r["attrs"]["value"])
            if op == "const"
            else dispatch[op](*[d[k] for k in r["args"]])
        )
        assert out["name"] not in d and (
            (z.is_bv(v) and out["type"] == "u64")
            or (z.is_bool(v) and out["type"] == "bool")
        )
        d[out["name"]] = v
    (out,) = block["term"]["values"]
    assert block["term"]["op"] == "ret"
    return d[out]


def query(predicate, expect):
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=30000)
    solver.add(predicate)
    smt = "(set-logic QF_BV)\n" + solver.sexpr() + "\n(check-sat)\n"
    zans = str(solver.check())
    other = cvc5.Solver()
    other.setOption("tlimit-per", "30000")
    parser = cvc5.InputParser(other)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt, "wsp-gate")
    ans = []
    while True:
        cmd = parser.nextCommand()
        if cmd.isNull():
            break
        val = cmd.invoke(other, parser.getSymbolManager()).strip()
        if val:
            ans.append(val)
    assert ans == [expect] and zans == expect, (ans, zans, expect)
    return dict(sha256=sha(smt.encode()), result=expect)


# Machine-state model from reference/semantics.py, extended for the default plan.
def machine(raw, name, x, dis):
    text, start, addr = section(raw, name)
    # A stack address is a signed distance from the initial RSP. Integer user
    # words are opaque 64-bit vectors and can never be used as pointers here.
    r = [z.BitVec("initial_" + str(i), 64) for i in range(16)]
    saved = {i: r[i] for i in (3, 5, 12, 13, 14, 15)}
    for i, arg in zip((7, 6, 2, 1, 8, 9), x):
        r[i] = arg
    r[4] = 0
    slots = {}
    touched = set()
    reads = stores = probes = 0
    low = 0
    cmp = test = None
    pc = start
    after = None
    saved_pc = None
    inst = {}
    diamonds = 0

    def offset(base, d):
        assert type(r[base]) is int and type(r[4]) is int
        j = r[base] + d
        assert -4096 <= r[4] <= j < 0 and j % 8 == 0
        return j

    while True:
        assert pc not in inst and 0 <= pc < len(text)
        if text[pc : pc + 2] == b"\x0f\x85":
            assert test is not None
            taken = pc + 6 + struct.unpack_from("<i", text, pc + 2)[0]
            inst[pc] = 6
            pc += 6

            def move_pair(pos):
                size, code, arg = decode(text, pos)
                assert code == "load" and arg[:2] == (0, 5)
                source = offset(5, arg[2])
                assert pos not in inst
                inst[pos] = size
                pos += size
                size, code, arg = decode(text, pos)
                assert code == "store" and arg[:2] == (0, 5)
                dest = offset(5, arg[2])
                assert dest not in (saved_pc, -8, r[5])
                assert pos not in inst
                inst[pos] = size
                touched.update((source, dest))
                return pos + size, slots[source], dest

            pc, no, dest = move_pair(pc)
            n, op, join = decode(text, pc)
            assert op == "jmp" and pc not in inst and pc + n == taken
            inst[pc] = n
            pc, yes, other = move_pair(taken)
            assert pc == join and dest == other and z.is_bv(no) and z.is_bv(yes)
            slots[dest] = r[0] = z.If(test, yes, no)
            diamonds += 1
            reads += 1
            stores += 1
            continue
        n, op, arg = decode(text, pc)
        inst[pc] = n
        pc += n
        if op == "push":
            r[4] -= 8
            slots[r[4]] = r[5]
        elif op == "leave":
            assert type(r[5]) is int
            r[4] = r[5]
            r[5] = slots.pop(r[4])
            r[4] += 8
        elif op == "ret":
            if after is None:
                assert r[4] == 0
                break
            assert r[4] == saved_pc and slots.pop(r[4]) == ("return", after)
            r[4] += 8
            pc, after = after, None
        elif op == "call":
            assert after is None and arg == 0 and (8 + r[4]) % 16 == 0
            after = pc
            r[4] -= 8
            saved_pc = r[4]
            slots[r[4]] = ("return", after)
            pc = arg
            cmp = test = None
        elif op == "jmp":
            assert pc == arg
        elif op == "mov":
            dst, src = arg
            assert dst != 4
            r[dst] = r[src]
        elif op == "sub":
            assert 0 < arg <= 4096 and arg % 16 == 0
            r[4] -= arg
            low = min(low, r[4])
            assert low >= -4096
            cmp = test = None
        elif op in ("lea", "store", "load"):
            reg, base, d = arg
            j = offset(base, d)
            touched.add(j)
            if op == "lea":
                r[reg] = j
            elif op == "store":
                assert j not in (saved_pc, -8) and j != r[5]
                slots[j] = r[reg]
                stores += 1
            elif base == 4 and d == 0 and reg == 11:
                probes += 1
                r[reg] = slots.get(j, z.BitVec("probe_" + str(probes), 64))
            else:
                r[reg] = slots[j]
                reads += 1
        elif op == "imm":
            r[0] = bv(arg)
        elif op == "cmp":
            a, b = r[0], r[1]
            assert z.is_bv(a) and z.is_bv(b)
            cmp = {
                0x92: z.ULT(a, b),
                0x93: z.UGE(a, b),
                0x94: a == b,
                0x96: z.ULE(a, b),
                0x97: z.UGT(a, b),
            }
            test = None
        elif op == "set":
            assert cmp is not None
            r[0] = (r[0] & bv(~255)) | z.If(cmp[arg], bv(1), bv(0))
        elif op in ("and", "or"):
            r[0] = r[0] & r[1] if op == "and" else r[0] | r[1]
            cmp = test = None
        elif op == "test":
            test = r[0] != bv(0)
            cmp = None
        elif op == "cmovne":
            assert test is not None
            r[0] = z.If(test, r[1], r[0])
        else:
            raise ValueError(op)
    assert pc == len(text) and saved_pc is not None and probes == 2
    assert all(z.eq(r[i], v) for i, v in saved.items())
    assert z.is_bv(r[0]) and r[0].size() == 64
    seen = set()
    for pc, n in inst.items():
        for i in range(pc, pc + n):
            assert i not in seen
            seen.add(i)
    # Only the fail-stop tail after the internal RET is unreachable.
    assert set(range(len(text))) - seen == set(range(start - 7, start))
    assert text[start - 7] == 0xE8 and text[start - 2 : start] == b"\x0f\x0b"
    ref = {}
    for line in dis.decode().splitlines():
        row = re.fullmatch(r"\s*([0-9a-f]+):\t([0-9a-f ]+)\t.*", line)
        if row:
            pos = int(row[1], 16) - addr
            ref[pos] = bytes.fromhex(row[2])
    assert all(ref[pc] == text[pc : pc + n] for pc, n in inst.items())
    return r[0], dict(
        select_diamonds=diamonds,
        instruction_sites=len(inst),
        text=len(text),
        reachable=len(seen),
        low_water=-low,
        reads=reads,
        stores=stores,
        stack_probes=probes,
        stack_words=len(touched),
        symbol_offset=start,
    )


def main():
    rules = unpack()
    results = {}
    with tempfile.TemporaryDirectory(dir=HERE) as d:

        def tool(*args):
            return subprocess.check_output(
                args, cwd=d, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
            )

        for name, record in rules.items():
            (fn,) = record["core"]["functions"]
            xs = [z.BitVec("arg_" + str(i), 64) for i in range(len(fn["params"]))]
            logic = spec(name, xs)
            ir = core(fn, xs)
            info = {
                "rule_core": query(ir != logic, "unsat"),
                "zero": query(logic == 0, "sat"),
                "nonzero": query(logic != 0, "sat"),
                "images": {},
            }
            for mode in MODES[:3]:
                obj = record["modes"][mode]["object"]
                (Path(d) / "kernel.o").write_bytes(obj)
                tool(
                    "/usr/bin/ld",
                    "-shared",
                    "-z",
                    "noexecstack",
                    "-o",
                    "kernel.so",
                    "kernel.o",
                )
                linked = (Path(d) / "kernel.so").read_bytes()
                assert sha(linked) == OLD[name]["outputs"][mode]["elf"]
                dis = tool(
                    "/usr/bin/objdump", "-dw", "-Mintel", "-j", ".text", "kernel.so"
                )
                value, shape = machine(linked, name, xs, dis)
                assert shape["select_diamonds"] == (
                    (7 if name == "wsp_quality_gate" else 1)
                    if mode == "baseline"
                    else 0
                )
                info["images"][mode] = {
                    "elf": sha(linked),
                    "geometry": shape,
                    "rule": query(value != logic, "unsat"),
                    "core": query(value != ir, "unsat"),
                }
            results[name] = info
    print(
        json.dumps(
            {"z3": z.get_version_string(), "cvc5": cvc5.__version__, "rules": results},
            sort_keys=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
