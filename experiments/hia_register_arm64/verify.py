# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct and compare both object streams, Clang text and AArch64 leaf returns."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_read
from arm_read import require
from oracle import Harness, reference

X64 = "35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040"
A64 = "f59de527ae018eab37ac774c3a8851e090775f83168b581616f5247f38d9a764"
HOST = "5890cf3753392747c5529b10eda7ca99bfe415ce2897f1d27b49ffc5878a2629"
PLANS = {
    "external0": "HIAREG01 2 flow_saturate\nlit r0 ffffffff\nadd r1 r2\nclt r0 r1\nret\n",
    "carry": "HIAREG01 2 flow_saturate\nlit r0 ffffffff\nadd r1 r2\ncge r0 r1\nret\n",
    "forward": "HIAREG01 2 flow_saturate\nadd r2 r1\nlit r0 ffffffff\ncmp r2 r1\ncge r0 r2\nret\n",
    "reverse": "HIAREG01 2 flow_saturate\nadd r2 r1\nlit r8 ffffffff\ncmp r2 r1\nclt r2 r8\nmov r0 r2\nret\n"
}


def digest(blob):
    return sha256(blob).hexdigest()


def prove(v, w, answer=z.unsat):
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=8000)
    solver.add(v != w)
    status = solver.check()
    if status != answer:
        detail = solver.reason_unknown() if status == z.unknown else str(status)
        raise ValueError(f"comparison expected {answer}, got {status} ({detail})")


def host_replay(host, raw, expected):
    if host is None:
        return
    p = subprocess.run(["qemu-aarch64", host], input=raw, capture_output=True, timeout=10)
    require(p.returncode == (0 if expected else 75) and p.stdout == expected and not p.stderr,
            ("ARM-hosted assembler", p.returncode, raw[:32]))


def preservation():
    # Keep the same condition across a two-instruction literal, MVN, MOV and CSEL.
    for op in ("add", "sub", "cmp"):
        for cond in (("clt", "cge") if op == "add" else ("clt", "cge", "ceq", "cne", "cle", "cgt")):
            yield [f"{op} r1 r2", "lit r0 12345678", "mov r7 r2", "inv r7", "clt r7 r2", f"{cond} r0 r7"]


def cases(old, words):
    for body in old.all_pairs():
        yield body, 6, "example", None, None
    for i in range(1, 7):
        yield [f"mov r0 r{i}"], i, "T"+"x"*62, None, None
    for body, target in old.formulas(words):
        yield body, 6, "example", target, None

    a, b = [z.Extract(31, 0, w) for w in words[:2]]
    saturated = z.If(z.ULT(a+b, a), z.BitVecVal(0xffffffff, 32), a+b)
    for name, raw in PLANS.items():
        yield raw.splitlines()[1:-1], 2, "flow_saturate", saturated, name
    for body in preservation():
        yield body, 2, "flag_move", None, None
    for length in range(1, 64):
        yield ["mov r0 r1"], 1, "A"+"_"*(length-1), None, None
    for value in (0, 1, 0x1234, 0xffff, 0x10000, 0x12340000, 0xffff0000, 0xffff2abc,
                  0x7777ffff, 0xdeadbeef, 0xffffffff):
        yield [f"lit r0 {value:08x}"], 1, "literal", z.BitVecVal(value, 32), None
    yield ["lit r0 12345678"]*128, 1, "L"+"a"*62, z.BitVecVal(0x12345678, 32), None


def invalid(old):
    yield from old.format_cases()
    prefix = "HIAREG01 2 t\nmov r0 r1\n"
    for op in ("ceq", "cne", "cle", "cgt"):
        yield prefix + "add r1 r2\nmov r0 r2\n"+op+" r0 r2\nret\n"
    for op in ("mul", "xor", "ior", "and"):
        yield prefix + "sub r1 r2\n"+op+" r1 r2\nclt r0 r1\nret\n"
    for body in ("mov r0 r6", "mov r0 r8", "cmp r0 r2\nclt r8 r0", "cge r1 r0", "lit r0 FFFFFFFF",
                 "lit r0 000000000", "mov r9 r2", "load r0 r1", "mov w0 w1", "lit r1 12345678\n"*128):
        yield prefix + body + "\nret\n"
    yield prefix + "ret\r\n"
    yield "HIAREG01 2 t\n" + "lit r0 12345678\n"*129 + "ret\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--x64-root", type=Path, default=HERE.parent/"hia_register_x64")
    p.add_argument("--x64", type=Path, required=True)
    p.add_argument("--arm64", type=Path, required=True)
    p.add_argument("--arm-host", type=Path, help="independent AArch64-hosted assembler for QEMU")
    a = p.parse_args()
    if a.arm_host:
        a.arm_host = a.arm_host.resolve(strict=True)
        require(digest(a.arm_host.read_bytes()) == HOST, "Arm host identity")
    x64, arm = (path.resolve(strict=True) for path in (a.x64, a.arm64))
    require(digest(x64.read_bytes()) == X64 and digest(arm.read_bytes()) == A64, "assembler identity")
    require(digest((a.x64_root/"check.py").read_bytes()) ==
            "1bca9e0c4799131367fb4f6a41746dafdb51af955a3d60f498beca9237d56862", "x64 cases")
    require(digest((a.x64_root/"register_check.py").read_bytes()) ==
            "17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8", "x64 decoder")
    require(PLANS["carry"] == (a.x64_root/"saturate.reg").read_text(), "original saturate")
    sys.path.insert(0, str(a.x64_root.resolve(strict=True)))
    import check as old
    from register_check import decode
    words = [z.BitVec("word"+str(i), 64) for i in range(6)]
    corpus = list(cases(old, words))
    arm_stream, originals = sha256(), sha256()
    rejected = equal = different = 0
    saturated = {}
    largest = dict(text_bytes=0, object_bytes=0)
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        codes = reference(work, [body for body, *_ in corpus])
        harness = Harness(work)
        for i, ((body, arity, symbol, target, name), code) in enumerate(zip(corpus, codes, strict=True)):
            raw = "\n".join([f"HIAREG01 {arity} {symbol}", *body, "ret", ""])
            if name:
                require(PLANS[name] == raw, "plan")
            input_bytes = raw.encode("ascii")
            xobj = old.launch(x64, input_bytes, True)
            aobj = old.launch(arm, input_bytes, True)
            host_replay(a.arm_host, input_bytes, aobj)
            require(arm_read.inspect(aobj, symbol) == code, ("different Clang bytes", i))
            ref, _ = decode(xobj, symbol, words[:arity])
            actual, stats = arm_read.decode(aobj, symbol, words[:arity])
            require(stats["operations"] == len(body), "instruction envelope")
            try:
                prove(actual, ref)
            except ValueError as exc:
                raise ValueError(("cross-target comparison", i, body[:8])) from exc
            if target is not None:
                expect = z.sat if name == "external0" else z.unsat
                prove(actual, z.ZeroExt(32, target), expect)
                different += int(expect == z.sat)
                equal += int(expect == z.unsat)
            if name:
                saturated[name] = dict(source_sha256=digest(input_bytes), object_sha256=digest(aobj),
                                       x64_sha256=digest(xobj), saturation_difference=str(expect), **stats)
            arm_stream.update(aobj)
            if i < 247:
                originals.update(xobj)
            largest["text_bytes"] = max(largest["text_bytes"], len(code))
            largest["object_bytes"] = max(largest["object_bytes"], len(aobj))
            harness.check(symbol, arity, body, aobj, code)
        require(originals.hexdigest() == json.loads((a.x64_root/"observed.json").read_text())[
            "object_stream_sha256"], "original x64 object stream")
        for text in invalid(old):
            for exe in (x64, arm):
                old.launch(exe, text.encode(), False)
            host_replay(a.arm_host, text.encode(), b"")
            rejected += 1
    report = dict(source=digest((HERE/"assemble.hepta").read_bytes()), assembler=A64, x64_assembler=X64,
                  clang_text_comparisons=len(corpus), x64_originals=247,
                  binary_register_pairs=81*len(old.OP), x64_equals_arm64=len(corpus),
                  arm64_object_stream=arm_stream.hexdigest(), largest=largest, rejected=rejected,
                  qemu_returns=harness.calls, qemu_sha256=harness.digest.hexdigest(),
                  specification=dict(equal=equal, different=different), saturation=saturated,
                  sub_lemma_counterexample=arm_read.sub_lemma(), z3=z.get_version_string())
    if a.arm_host:
        report["arm_host"] = dict(assembler=HOST, matching_objects=len(corpus), refusals=rejected)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
