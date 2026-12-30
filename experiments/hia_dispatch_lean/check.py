"""Run Lean on the extracted object values and require each control to fail in its theorem."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CONTROLS = {
    "arena": (50331647, "layout"),
    "cmpNew": (51, "version_binding"),
    "oldCount": (15, "version_binding"),
    "newCount": (16, "version_binding"),
    "machineSkip": (15, "shape"),
    "objectHeader": (7, "shape"),
    "sourceMax": (1048577, "normalized_input"),
    "capacity": (8388609, "layout"),
    "imageMax": (8388609, "shape"),
    "stateRead": (4194305, "consistent_addresses"),
    "stopAt": (16777223, "consistent_addresses"),
    "oldPackWork": (1048577, "consistent_addresses"),
    "wideTag": (0x31464248, "separate_modes"),
    "wideSkip": (5, "input_after_tag"),
    "jsonScratch": (2097151, "separate_workspaces"),
    "fpScratch": (3145727, "separate_workspaces"),
    "wideScratch": (12582911, "separate_workspaces"),
    "objMin": (19, "object_observation"),
    "imageMin": (19, "image_observation"),
    "call0": (2232, "call_inventory"),
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    cli.add_argument("dispatch", type=Path)
    cli.add_argument("lean", type=Path)
    args = cli.parse_args()
    lean = args.lean.resolve(strict=True)
    version = subprocess.check_output([lean, "--version"], text=True).strip()
    require("version 4.19.0" in version, version)
    readback = subprocess.run(
        [sys.executable, "-IB", HERE / "extract.py", args.build, args.dispatch],
        capture_output=True, check=True)
    require(readback.stdout == (HERE / "DispatchValues.lean").read_bytes(), "changed operands")
    proof = (HERE / "Dispatch.lean").read_text()
    require(not re.search(r"\b(sorry|admit|axiom|unsafe|native_decide)\b", proof), "proof bypass")
    params = readback.stdout.decode().split("namespace HiaDispatch\n")[1].split("end HiaDispatch")[0]
    source = proof.replace("import DispatchValues\n", "").replace(
        "namespace HiaDispatch\n", "namespace HiaDispatch\n" + params)
    ranges = {}
    matches = list(re.finditer(r"^theorem (\w+)", source, re.M))
    for i, match in enumerate(matches):
        start = source.count("\n", 0, match.start()) + 1
        end = source.count("\n", 0, matches[i+1].start()) + 1 if i+1 < len(matches) else source.count("\n")
        ranges[match[1]] = range(start, end)
    require(len(ranges) == len(matches) and len(ranges) >= 28, "theorem list")
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, LEAN_PATH=temp)

        def compile_lean(name, code):
            path = Path(temp) / (name + ".lean")
            path.write_text(code)
            return subprocess.run(
                [lean, "-DwarningAsError=true", path.name], cwd=temp,
                capture_output=True, text=True, env=env, timeout=75)

        audit = "\n".join("#print axioms HiaDispatch." + name for name in ranges)
        good = compile_lean("Good", source + "\n" + audit + "\n")
        require(good.returncode == 0 and not good.stderr, good.stdout[:500])
        require("sorryAx" not in good.stdout and all("'HiaDispatch." + name + "'" in good.stdout
                                                       for name in ranges), good.stdout[:500])
        axioms = sorted({a.strip() for group in re.findall(r"\[(.*?)\]", good.stdout)
                         for a in group.split(",") if a.strip()})
        require(set(axioms) <= {"propext", "Classical.choice", "Quot.sound"}, axioms)
        for key, (value, theorem) in CONTROLS.items():
            if key == "call0":
                bad, n = re.subn(r"\(649, 2231, 2880\)", f"(649, {value}, 2880)", source)
            else:
                bad, n = re.subn(r"\babbrev " + key + r" : Nat := \d+",
                                 f"abbrev {key} : Nat := {value}", source)
            require(n == 1 and bad != source, key)
            run = compile_lean("Control", bad)
            lines = [int(i) for i in re.findall(r"Control\.lean:(\d+):\d+: error:", run.stdout)]
            require(run.returncode == 1 and any(i in ranges[theorem] for i in lines)
                    and ("decide" in run.stdout or "omega" in run.stdout),
                    (key, ranges[theorem], lines, run.stdout[:300]))
    print(json.dumps(dict(lean=version, theorems=list(ranges), count=len(ranges),
                          changed_parameters_rejected=CONTROLS, readback=readback.stderr.decode().strip(),
                          values_sha256=sha256(readback.stdout).hexdigest(), proof_sha256=sha256(proof.encode()).hexdigest(),
                          core_axioms=axioms), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
