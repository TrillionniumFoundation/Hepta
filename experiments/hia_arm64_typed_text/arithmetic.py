# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise only locally constructed arithmetic functions after byte checks."""
from collections import Counter
import json
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a64
import verify
from a64 import need

MASK = 2**64-1


def arithmetic():
    funcs = {}
    rows = []
    for bits in (32, 64):
        low, top = -2**(bits-1), 2**(bits-1)-1
        values = sorted({low, top, low+1, top-1, -1, 0, 1, 3, -5, 2, -2, 42,
                         -(1 << (bits//2)), 1 << (bits//2)})
        typ = f"i{bits}"
        for tag in ["add", "sub", "mul", "neg", "div", "rem"]:
            name = f"t{bits}_{tag}"
            args = "a" if tag == "neg" else "a,b"
            params = f"a:{typ}" if args == "a" else f"a:{typ},b:{typ}"
            funcs[name] = (params, typ, "trap", f"int.{tag}.checked({args})")
            for a in values:
                for b in ([0] if tag == "neg" else values):
                    q = abs(a)//abs(b) if b else 0
                    if (a < 0) != (b < 0):
                        q = -q
                    expected = dict(add=a+b, sub=a-b, mul=a*b, neg=-a, div=q, rem=a-b*q)[tag]
                    if tag in ("div", "rem") and (b == 0 or (a == low and b == -1)):
                        expected = None
                    elif not low <= expected <= top:
                        expected = None
                    rows.append((name, a, b, expected))
    funcs["narrow"] = ("a:i64", "i32", "trap", 'int.cast(a) {"mode":"checked"}')
    for a in [-2**63, -2**31-1, -2**31, -1, 0, 2**31-1, 2**31, 2**63-1]:
        rows.append(("narrow", a, 0, a if -2**31 <= a < 2**31 else None))
    for bits in (8, 32, 64):
        name = f"left{bits}"
        typ = f"u{bits}"
        funcs[name] = (f"a:{typ},b:{typ}", typ, "trap", "int.shl.checked(a,b)")
        for a in (0, 1, 123, 2**bits-1):
            for b in (0, 1, bits-1, bits, bits+1, 2**bits-1):
                rows.append((name, a, b, (a << b) % (2**bits) if b < bits else None))
    funcs["literal"] = ("a:i64", "i64", "", 'const() {"value":-9223372036854775808}')
    rows.append(("literal", 0, 0, -(1 << 63)))
    funcs["remain"] = ("a:u64,b:u64", "u64", "trap", "int.rem.checked(a,b)")
    for a in [0, MASK, MASK//3]:
        for b in [0, 1, 7, MASK]:
            rows.append(("remain", a, b, a % b if b else None))
    lines = ["hia-asm.v1 hepta.hia.program.v9 arithmetic", "exports(" + ",".join(funcs) + ")"]
    for name, (params, typ, effects, expr) in funcs.items():
        lines.extend([f"fn {name}({params}) -> ({typ}) effects({effects}) entry(b0)",
                      f"block b0({params})", f"  r:{typ} = {expr}", "  ret(r)", "end"])
    return ("\n".join(lines)+"\n").encode(), rows


def harness(rows):
    normal = [x for x in rows if x[-1] is not None]
    traps = [x for x in rows if x[-1] is None]
    block = [".text", ".global _start", "_start:", "ldr x4, [sp]", "cmp x4, #1", "b.eq .Lnormal"]

    def setreg(reg, value):
        for offset in range(0, 64, 16):
            tag = "movk" if offset else "movz"
            block.append(f"{tag} x{reg}, #{(value >> offset) & 65535}, lsl #{offset}")

    # One argument per ordinal. Each trapping case runs in a fresh process.
    need(len(traps) < 4094, "ordinal")
    for i, (name, a, b, _) in enumerate(traps, 2):
        block.extend([f"cmp x4, #{i}", f"b.ne .Lskip{i}"])
        setreg(0, a)
        setreg(1, b)
        block.extend([f"bl {name}", "b .Lfail", f".Lskip{i}:"])
    block.extend(["b .Lfail", ".Lnormal:"])
    for name, a, b, expected in normal:
        setreg(0, a)
        setreg(1, b)
        block.append(f"bl {name}")
        setreg(1, expected)
        block.extend(["cmp x0, x1", "b.ne .Lfail"])
    block.extend(["mov x0, #0", "b .Lexit", ".Lfail:", "mov x0, #1", ".Lexit:", "mov x8, #93", "svc #0"])
    return ("\n".join(block)+"\n").encode(), normal, traps


def test(root, folder, previous, targets, tmp):
    sys.path[:0] = [str(previous), str(root)]
    import compile_filters as tools
    from hepta.hia_agent_assembly import assemble_program
    tools.pin(folder/"builder", tools.IMAGE)
    for name, path in [("frontend", targets/"frontend.hepta"), ("emit", verify.HERE/"emit.hepta.inc")]:
        src, expected = verify.TOOLS[name]
        data = tools.arm(folder/"builder", tools.pin(path, src))
        need(tools.digest(data) == expected, name)
        tools.save(tmp/name, data)
    raw, rows = arithmetic()
    doc = assemble_program(raw).as_dict()
    core = tools.arm(tmp/"frontend", raw)
    need(doc == json.loads(core), "Core")
    obj = tools.arm(tmp/"emit", core)
    code, labels, symbols = a64.statements(doc)
    need(a64.expected(a64.clang_text(code, labels), symbols) == obj, "arithmetic object")
    (tmp/"ops.o").write_bytes(obj)
    driver, returns, traps = harness(rows)
    subprocess.run(["clang-21", "--target=aarch64-linux-gnu", "-c", "-x", "assembler", "-", "-o", tmp/"test.o"],
                   input=driver, check=True, timeout=15)
    subprocess.run(["ld.lld", "-static", "-o", tmp/"check", tmp/"test.o", tmp/"ops.o"], check=True, timeout=10)
    for i in range(len(traps)+1):
        run = subprocess.run(["qemu-aarch64", tmp/"check"] + ["t"]*i, capture_output=True, timeout=3,
                             preexec_fn=tools.limits, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
        need(not run.stdout and run.returncode == (-signal.SIGTRAP if i else 0), (i, run.returncode))
    return dict(source=tools.digest(raw), object=tools.digest(obj), driver=tools.digest(driver),
                returns=Counter(r[0] for r in returns), traps=Counter(r[0] for r in traps),
                normal=len(returns), trapped=len(traps))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        paths = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
        print(json.dumps(test(*paths, Path(tmp)), sort_keys=True, indent=2))
