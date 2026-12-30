# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Sensitivity run with separate, uncalled NOP sections for matching symbol residues."""
import json
from itertools import permutations
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect
from collect import arm, read, digest, check

PADS = {"fused": (8, 8), "rust": (16, 8), "cpp": (16, 16), "rust_hot": (16, 28)}
MODES = ("direct", "indirect", "hot")
BLOCKS = 12


def schedule():
    rng = random.Random(765131)
    modes = list(permutations("012")) * 8
    rng.shuffle(modes)
    for b in range(BLOCKS):
        names = list(PADS)
        rng.shuffle(names)
        rows = [[names[(i+j) % 4] for i in (0, 1, 3, 2)] for j in range(4)]
        rng.shuffle(rows)
        for row in rows:
            yield dict(block=b, seed=rng.getrandbits(32), order=row, modes="".join(modes.pop()))


def build(folder, out):
    out.mkdir()
    facts = json.loads(read(HERE/"inventory.json", "0bd39385ad95fd421263da6f0a84386075e71b5e77f60312fc8a21ed1c2ec4db"))
    bench = folder/"bench.o"
    read(bench, facts["caller"])
    clang = "/usr/bin/clang"
    report = {}
    for variant, sizes in PADS.items():
        name = variant.split("_")[0]
        path = folder/(name+".o")
        raw = read(path, collect.PINS[name])
        code, symbols, _ = arm(raw, 1)
        for label, n in zip(("first", "second"), sizes):
            subprocess.run([clang, "-arch", "arm64", "-mmacosx-version-min=13.0", "-x", "assembler",
                            "-c", "-", "-o", out/(label+".o")], input=b".text\n"+b"nop\n"*(n//4), check=True)
        exe = out/variant
        subprocess.run([clang, *collect.FLAGS, out/"first.o", bench, out/"second.o", path, "-o", exe],
                       check=True)
        data = exe.read_bytes()
        actual, final, va = arm(data, 2)
        start = final["step"]-symbols["step"]
        check(actual[start:start+len(code)] == code and final["hot"] == start+symbols["hot"], "linked code")
        pos = {label: (va+final[label]) % 64 for label in ("direct", "indirect", "step", "hot")}
        check(pos["direct"] == 24 and pos["indirect"] == 16, "caller layout")
        check(variant == "rust_hot" or pos["step"] == 0, "step layout")
        check(variant == "rust" or pos["hot"] == 28, "loop layout")
        report[variant] = dict(mod64=pos, image=digest(data))
    return report


def main(folder, out):
    report = build(folder, out)
    with (out/"aligned.jsonl").open("x") as f:
        for row in schedule():
            results, times = set(), {m: {} for m in MODES}
            for name in row["order"]:
                program = out/name
                read(program, report[name]["image"])
                lines = subprocess.check_output([program, str(row["seed"]), row["modes"]], timeout=6).splitlines()
                check(len(lines) == 3, "modes")
                for choice, line in zip(row["modes"], lines):
                    tag, elapsed, result = map(int, line.split())
                    check(str(tag) == choice and elapsed > 0, "mode")
                    results.add(result)
                    times[MODES[tag]][name] = elapsed
            check(len(results) == 1, "equal outcomes")
            row.update(ns=times, result=results.pop())
            print(json.dumps(row, sort_keys=True, separators=(",", ":")), file=f)
    print(json.dumps(dict(layout=report, raw=digest((out/"aligned.jsonl").read_bytes())), indent=2,
                     sort_keys=True))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
