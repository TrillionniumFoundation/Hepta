# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Original C callers and synthesized HIA callees to exercise AAPCS64 slots."""
import subprocess

SIZES = [(9,0), (18,0), (31,0), (108,0), (127,0), (128,0)]


def case(n, tail):
    symbol = f"polynomial_{n}_{tail}"
    params = ",".join(f"a{i}:u32" for i in range(n))
    src = ["hia-asm.v2 hepta.hia.program.v9 abi", f"exports({symbol})",
           f"fn {symbol}({params}) -> (u32) effects() entry(start)", "block start(*)",
           "  factor:u32 = const 37"]
    result = "a0"
    for j in range(1,n):
        src.extend([f"  p{j}:u32 = int.mul.wrap({result},factor)",
                    f"  r{j}:u32 = int.add.wrap(p{j},a{j})"])
        result = f"r{j}"
    for j in range(tail):
        src.append(f"  t{j}:u32 = int.add.wrap({result},factor)")
        result = f"t{j}"
    src.extend([f"  ret({result})","end"])
    return symbol, ("\n".join(src)+"\n").encode()


def exercise(checked, work, tools):
    objects = []
    result = {}
    source = ["typedef unsigned u32;", "static u32 a[128];", "int test(void) {"]
    for n, tail in SIZES:
        symbol, raw = case(n,tail)
        obj, report = checked(raw)
        dest = work/(symbol+".o")
        dest.write_bytes(obj)
        objects.append(dest)
        result[symbol] = dict(**report, calls=n+257)
        params = ",".join(["u32"]*n)
        args = ",".join(f"a[{i}]" for i in range(n))
        source.append(f"""
    extern u32 {symbol}({params});
    for (u32 t = 0; t < {n+257}; t++) {{
        u32 expected = 0;
        for (u32 j = 0; j < {n}; j++) {{
            a[j] = t < {n} ? (t == j) : (t*2654435761u ^ (j*331u + 9u));
            expected = expected * 37u + a[j];
        }}
        expected += {tail*37}u;
        if ({symbol}({args}) != expected) return 1;
    }}""")
    obj, report = checked(large_frame())
    dest = work/"large.o"
    dest.write_bytes(obj)
    objects.append(dest)
    result["rotate"] = dict(**report,calls=257)
    source.append("""
    extern u32 rotate(u32);
    for (u32 t = 0; t <= 256; t++) {
        if (rotate(t) != (t+35)) return 2;
    }
    return 0;
}""")
    main = "\n".join(source).encode()
    start = b".text\n.global _start\n_start:\n bl test\n mov x8,#93\n svc #0\n"
    for name, language, body in [("start", "assembler", start), ("main", "c", main)]:
        dest = work/(name+".o")
        opts = ["-ffreestanding", "-fno-stack-protector", "-O2"] if language == "c" else []
        subprocess.run(["clang-21", "--target=aarch64-linux-gnu", *opts, "-c", "-x", language,
                        "-", "-o", dest], input=body, check=True, timeout=40)
        objects.append(dest)
    subprocess.run(["ld.lld", "-static", "-o", work/"check", *objects], check=True, timeout=12)
    tools.arm(work/"check",b"")
    return dict(cases=result, caller=tools.digest(main), start=tools.digest(start))


def large_frame(count=63):
    # More than 32 KiB of simultaneously assigned slots, with a nontrivial
    # permutation on every edge. The source calls no code outside this object.
    rows = ["hia-asm.v2 hepta.hia.program.v9 shuffle", "exports(rotate)",
            "fn rotate(x:u32) -> (u32) effects() entry(start)", "block start(*)",
            "  unit:u32 = const 1"]
    names = ["x"]
    for j in range(1, count):
        rows.append(f"  r{j}:u32 = int.add.wrap({names[-1]},unit)")
        names.append("r"+str(j))
    for i in range(36):
        actual = names if i == 0 else names[1:]+names[:1]
        rows.append(f"  jump b{i}(" + ",".join(actual) + ")")
        names = [f"x{i}_{j}" for j in range(count)]
        rows.append(f"block b{i}(" + ",".join(t+":u32" for t in names) + ")")
    rows += [f"  ret({names[0]})","end"]
    return ("\n".join(rows)+"\n").encode()
