# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional generated differential controls for the unsigned-word experiment."""
import argparse
from hashlib import sha256
import itertools
import json
import operator
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
TRIAL = "75c89ac615438361966e44f6e4f486d249522498386db084d162d38074a4e2d8"


def need(value, reason):
    if not value:
        raise AssertionError(reason)


def leaf(typ, body, *, checked=False):
    return (f"hia-asm.v2 hepta.hia.program.v8 generated\nexports(lane)\n"
            f"fn lane(x:{typ},y:{typ},z:{typ}) -> ({typ}) effects({'trap' if checked else ''}) entry(start)\n"
            f"block start(*)\n{body}  ret(value)\nend\n")


def programs():
    for width in (8, 32, 64):
        typ = f"u{width}"
        top = (1 << width)-1
        cases = [(a,b,top//3) for a,b in itertools.product((0, 1, top//2, top), repeat=2)]
        for condition in ("eq", "ne", "lt", "le", "gt", "ge"):
            cmp = getattr(operator, condition)
            source = leaf(typ, f"  flag:bool = compare.{condition}(x,y)\n"
                               f"  value:{typ} = select(flag,x,z)\n")
            yield f"{typ}.{condition}", source, [(p, p[0] if cmp(p[0],p[1]) else p[2]) for p in cases]
        for op, count in itertools.product(("shl", "shr"), (0, width-1)):
            source = leaf(typ, f"  step:{typ} = const {count}\n"
                               f"  value:{typ} = int.{op}.checked(x,step)\n", checked=True)
            yield f"{typ}.{op}.{count}", source, [
                (p, ((p[0] << count) & top) if op == "shl" else p[0] >> count) for p in cases]
        source = leaf(typ, f"  divisor:{typ} = const 3\n"
                           f"  fraction:{typ} = int.div.checked(x,divisor)\n"
                           f"  value:{typ} = int.add.wrap(fraction,z)\n", checked=True)
        yield f"{typ}.division", source, [(p, (p[0]//3+p[2]) & top) for p in cases]
        source = leaf(typ, f"  mask:{typ} = const {top}\n"
                           f"  value:{typ} = bit.xor(x,mask)\n")
        yield f"{typ}.constant", source, [(p, top ^ p[0]) for p in cases]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not any(k.startswith("HEPTA_") for k in os.environ), "clean -IB")
    root = args.hepta.resolve(strict=True)
    path = HERE / "trial.py"
    need(not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == TRIAL, "trial identity")
    trial = runpy.run_path(str(path))
    for file, pin in trial["FILES"].items():
        trial["checked"](root / file, pin)
    for file, pin in trial["MODULES"].items():
        trial["checked"](HERE / file, pin)
    sys.path.insert(0, str(root))
    word = runpy.run_path(str(HERE / "word.py"))
    checker = runpy.run_path(str(HERE / "check.py"))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    rows = []
    targets = word["targets"]()
    for name, text, cases in programs():
        core = assemble_program(text)
        for values, expected in cases:
            need(execute_program(core, "lane", values)["result"] == expected, name)
        objects, texts = {}, set()
        proof = None
        for target, backend in targets.items():
            image = word["emit"](core, target=target)
            objects[target] = sha256(image.object_bytes).hexdigest()
            if backend in word["ARM"]:
                data = checker["extract"](image.object_bytes, target, "lane")
                need(data == image.text_bytes, "extracted text")
                texts.add(data)
                if word["ARM"][backend] == "android":
                    proof = checker["validate"](core, target, image.object_bytes)
        need(len(texts) == 1 and proof["result"] == "unsat", (name, proof))
        rows.append(dict(name=name, source_sha256=sha256(text.encode()).hexdigest(),
                         core_sha256=core.sha256, cases=len(cases), objects=objects,
                         android_check=proof))
    need(len(rows) == 36, "case count")
    # Ten live definitions exceed the admitted register pool. No spilling.
    defs = "".join(f"  a{i}:u32 = const {i}\n" for i in range(10))
    add = "  s1:u32 = int.add.wrap(a0,a1)\n"
    add += "".join(f"  s{i}:u32 = int.add.wrap(s{i-1},a{i})\n" for i in range(2,9))
    add += "  value:u32 = int.add.wrap(s8,a9)\n"
    program = assemble_program(leaf("u32", defs + add))
    try:
        word["emit"](program, target="aarch64-linux-android")
    except word["Unsupported"] as exc:
        need(str(exc) == "more than nine live register values", str(exc))
    else:
        raise AssertionError("register pressure")
    trace = sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return dict(schema="hepta.experiment.unsigned-word-matrix.v1", trace_sha256=trace,
                programs=len(rows), interpreter_cases=sum(row["cases"] for row in rows),
                objects=sum(len(row["objects"]) for row in rows), android_checks=len(rows),
                widths=[8,32,64], pressure_refused=True, rows=rows,
                native_execution=False, deployment_authorized=False)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
