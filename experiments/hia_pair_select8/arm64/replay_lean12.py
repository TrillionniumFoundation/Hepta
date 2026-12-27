"""Bind both Lean models to the published AArch64 matrix and freshly encoded text."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARM = ROOT / "experiments/hia_pair_select8/arm64"
NAMES = ("eq", "ne", "lt", "le", "gt", "ge")
PINS = {
    HERE / "PairSelect12.lean": "41fc40c7f6d78273b1d8b02aa7c77afd51347ff3c7c02c69b51adac36fbb0f04",
    HERE / "CrossPair.lean": "6d57c48d7ee159fe03cd48c0188bad680f52f5d957ebe5eeb509b87b127aaa6b",
    ARM.parent / "PairSelect8.lean": "20687a884a522a3ac3489f57423534a287deaa1411af82ee22002338863b465a",
    ARM / "reference.json": "237cc4c2539bfe7b6fef859e0ca2bffbaa466dce91856190cfed2ea1ba0bec79",
    ARM / "matrix.json": "9a427cc62265a8d61f26ce1d3b238bc786f056e9b522ce54efe4c7684b8843cc",
    ARM / "encoder12.py": "c0cc84952f8f0d31c378450918d93e72173a0f7f08f2156efd608f8a78488db2",
    ARM / "pair_select12.hepta": "1ece6fbf019d845a5df05b7c66996daba396a4e025def177dff57d3673ea51eb",
}
LEAN_SHA = "92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023"


def require(test, message):
    if not test:
        raise ValueError(message)


def snapshot(lean):
    pins = {**PINS, lean: LEAN_SHA}
    files = {p: p.read_bytes() for p in pins}
    for p, contents in files.items():
        require(sha256(contents).hexdigest() == pins[p], f"unreviewed input {p.name}")
    return files


def pair_table(raw, report, table):
    sys.path[:0] = [str(ARM), str(ROOT)]
    from encoder12 import RELATIONS, encode
    require(RELATIONS == NAMES, "descriptor enumeration drift")
    pattern = (r"^def body_([0-5])_([01]) : List UInt8 := "
               r"\[((?:0x[0-9a-f]{2}, ){11}0x[0-9a-f]{2})\]$")
    entries = re.findall(pattern, raw.decode("utf-8"), re.MULTILINE)
    descriptors = {}
    images = set()
    for r, d, row in entries:
        op, direction = int(r), int(d)
        name = NAMES[op]
        key = bytes([op, direction]).hex()
        image = bytes(int(x, 16) for x in row.split(", "))
        require(image.hex() == report["subjects"][key]["a64_text"] == table[name + ":" + d]
                and image == encode(op, direction), "literal mismatch for " + key)
        descriptors[key] = (name, "true" if direction else "false")
        images.add(image)
    require(len(entries) == len(descriptors) == len(images) == len(table) == 12, "incomplete literals")
    return descriptors


def checks(rows, descriptors):
    # Each row becomes a proposition about *all* ABI states, not a concrete replay.
    pairs = set()
    statements = ["import CrossPair"]
    count = 0
    for row in rows:
        key = row["arm"], row["core"]
        r, d = descriptors[key[0]]
        q, e = descriptors[key[1]]
        status = row["different_output"]
        require(status in ("sat", "unsat"), "unknown SMT result")
        count += int(status == "unsat")
        negation = "" if status == "unsat" else "¬ "
        statements.append(f"example : {negation}CrossPair.equivalent .{r} .{q} {d} {e} := by")
        statements.append("  rw [CrossPair.classification] <;> decide")
        pairs.add(key)
    require(len(rows) == 144 and count == 40 and pairs == set(product(descriptors, repeat=2)),
            "matrix incomplete or accounting changed")
    return "\n".join(statements) + "\n"


def prove(lean, inputs, statements):
    with TemporaryDirectory(prefix="pair12-") as path:
        work = Path(path)
        env = {"PATH": str(lean.parent), "LEAN_PATH": path}
        for p, contents in inputs.items():
            if p.suffix == ".lean":
                (work / p.name).write_bytes(contents)
        (work / "Cells.lean").write_text(statements, encoding="utf8")
        for module in ("PairSelect8", "PairSelect12", "CrossPair", "Cells"):
            call = subprocess.run(
                [str(lean), "-j1", "-DwarningAsError=true", "-o", module + ".olean", module + ".lean"],
                env=env, cwd=work, capture_output=True, text=True, timeout=120)
            require(call.returncode == 0 and not call.stderr, module + " failed\n" + call.stdout + call.stderr)
            lines = call.stdout.splitlines()
            expected = {"PairSelect8": 5, "PairSelect12": 6, "CrossPair": 2, "Cells": 0}
            require(len(lines) == expected[module] and all(
                line.startswith("'" + module + ".") and "depends on axioms:" in line
                and line.split("depends on axioms: ")[-1] in
                ("[propext]", "[propext, Quot.sound]", "[propext, Classical.choice, Quot.sound]")
                for line in lines), "unexpected proof dependencies or diagnostics in " + module)
            if module == "CrossPair":
                print(call.stdout, end="")
        # One false inequality and one false equality. A syntax or import
        # error cannot satisfy this check for the pinned diagnostic sites.
        (work / "Wrong.lean").write_text(
            "import CrossPair\n"
            "example : ¬ CrossPair.equivalent .eq .eq false false := by\n"
            "  rw [CrossPair.classification] <;> decide\n"
            "example : CrossPair.equivalent .eq .eq true false := by\n"
            "  rw [CrossPair.classification] <;> decide\n", encoding="utf8")
        wrong = subprocess.run(
            [str(lean), "-j1", "-DwarningAsError=true", "Wrong.lean"],
            env=env, cwd=work, capture_output=True, text=True, timeout=120)
        errors = [line for line in wrong.stdout.splitlines() if ": error:" in line]
        require(wrong.returncode == 1 and not wrong.stderr and errors == [
            f"Wrong.lean:{line}:36: error: tactic 'decide' proved that the proposition" for line in (3, 5)
        ], "expected both false cross-ISA assertions to be rejected by decide")
        print("Rejected both a false equality and a false inequality")


def main(lean):
    inputs = snapshot(lean)
    report = json.loads(inputs[ARM / "matrix.json"])
    descriptors = pair_table(inputs[HERE / "PairSelect12.lean"], report, json.loads(inputs[ARM / "reference.json"]))
    prove(lean, inputs, checks(report["matrix"], descriptors))
    require(snapshot(lean) == inputs, "input drift during proof replay")
    print("PASS 12 AArch64 literals, 40 equivalent and 104 inequivalent cross-ISA model pairs")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise SystemExit("use python3 -I -B replay_lean12.py /path/to/lean")
    main(Path(sys.argv[1]).resolve(strict=True))
