# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Extract HIA register fields from pinned source and the actual checked object."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BITS = "BitVec 64"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def pin(path, expected):
    content = path.read_bytes()
    require(sha256(content).hexdigest() == expected, path)
    return content


def call(tool, data):
    p = subprocess.run([tool], input=data, capture_output=True, timeout=12, check=True,
                       env={"LC_ALL": "C", "PATH": ""})
    require(not p.stderr and p.stdout, tool)
    return p.stdout


def extract(register, kit, portable):
    src = pin(register / "assemble.hepta",
              "3f4a8bbb7cb9a33b822d9cc68e1f11ee0fdc4e42d786db82026fe5b461434d39")
    sample = pin(register / "saturate.reg",
                 "e378387af059c30e5c9f15a47333d7584ab04b1b1a59d5c10f74f201a602fa00")
    pin(portable / "late.hepta",
        "429988b23c0db9cda2a7f35d395a480c4cc1fcb315a0b975aa962a68eb66a80c")
    pin(kit / "hia-self", "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9")
    asm = pin(kit / "hia-reg", "35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040")
    pin(kit / "hia-reg-check", "5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955")
    require(call(kit / "hia-self", src) == asm, "reassembly")
    obj = call(kit / "hia-reg", sample)
    result = call(kit / "hia-reg-check", b"HIAREG01 2 flow_saturate\n" + obj)
    require(result[64:] == obj and result[:8] == b"HIAOKR01", "native receipt")
    require(sha256(result).hexdigest() ==
            "a471714725ae76f2eae396ed0f53b4066efb1df2ee08b23d175f71fc8b5d1644", "receipt")
    args, size, length, span, count, mask, flags = struct.unpack_from("<7Q", result, 8)
    require((args,size,length,span,count,mask,flags) == (2,13,len(obj),11,4,193,1), "summary")
    section, = struct.unpack_from("<Q", obj, 40)
    offset, extent = struct.unpack_from("<QQ", obj, section + 64 + 24)
    require((offset,extent) == (64,span), "placement")
    body = list(obj[offset:offset + extent])
    functions = src.decode("ascii").split("\nfn ")
    require(len(functions) == 9, "function count")

    def fields(i, operations):
        fn = functions[i+1]
        require(fn.startswith("f" + str(i) + "("), "name")
        ops = re.findall(r"^  (?:v[0-9]+:[a-z0-9]+|_) = ([a-z.]+)\(", fn, re.M)
        require(ops == operations.split(), i)
        return [int(x) for x in re.findall(r'const\(\) \{"value":([0-9]+)\}', fn)]

    key, stride, mask = fields(1, "const const int.mul.wrap int.shr.checked const bit.and")
    top, r, zero, base, inc = fields(2, "const int.shr.checked const int.shl.checked "
        "int.shr.checked bit.or const compare.ne const bit.or int.cast int.cast "
        "buffer.store const int.add.wrap")
    mode, low, shift = fields(3, "const const bit.and const int.shl.checked bit.or bit.and bit.or")
    table = fields(4, "const compare.eq const " * 14 + "const select")
    require(len(table) == 29 and (stride, top, r, shift, zero, inc) == (4,3,2,3,0,1), "fields")
    # The SHA pins the control flow and operands. The model below is a
    # manual transcription of f1-f4 with all constants read from HIA.
    values = [
        "namespace HiaReg",
        f"def hiaReg (i : {BITS}) : {BITS} :=",
        f"  (({key} : BitVec 64) >>> ({stride} * i)) &&& {mask}",
        f"def hiaMod (r m : {BITS}) : {BITS} :=",
        f"  {mode} ||| ((r &&& {low}) <<< {shift}) ||| (m &&& {low})",
        f"def hiaRex (r m : {BITS}) : {BITS} :=",
        f"  let v := ((r >>> {top}) <<< {r}) ||| (m >>> {top})",
        f"  if v = 0 then 0 else {base} ||| v",
        f"def hiaOp (t : {BITS}) : {BITS} :=",
        *(f"  if t = {table[i]} then {table[i+1]} else" for i in range(0, 28, 2)),
        f"  {table[-1]}",
        f"def observed : List Nat := {body}",
        "end HiaReg",
    ]
    return "\n".join(values) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("experiments", type=Path)
    p.add_argument("kit", type=Path)
    p.add_argument("lean", type=Path)
    args = p.parse_args()
    path = args.experiments.resolve(strict=True)
    kit = args.kit.resolve(strict=True)
    lean = args.lean.resolve(strict=True)
    version = subprocess.check_output([lean, "--version"], text=True).strip()
    require("version 4.19.0" in version, version)
    values = extract(path/"hia_register_x64", kit, path/"hia_portable_flow")
    require(values == (HERE/"RegisterValues.lean").read_text(), "parameter extraction")
    proof = (HERE/"Proof.lean").read_text()
    require(not re.search(r"\b(sorry|admit|axiom|unsafe|native_decide)\b", proof + values),
            "unexpected proof term")
    theorems = re.findall(r"^theorem (\w+)", proof, re.M)
    review = "\n".join("#print axioms HiaReg." + n for n in theorems)
    controls = [
        ("50088453744", "50088453745", "mapping"),
        ("192 |||", "128 |||", "noMemoryMode"),
        ("64 ||| v", "72 ||| v", "noMemoryMode"),
        ("<<< 3)", "<<< 2)", "decodeOperands"),
        ("then 67 else", "then 66 else", "opcodeLookup"),
        (" 15, 67, 199", " 15, 66, 199", "saturation"),
        ("184, 255,", "184, 254,", "saturation"),
        (" 247, 15,", " 246, 15,", "saturation"),
    ]
    with tempfile.TemporaryDirectory() as parent:
        root = Path(parent)
        env = dict(os.environ, LEAN_PATH=parent, LEAN_NUM_THREADS="2")

        def check(label, params):
            code = proof.replace("import RegisterValues\n", params + "\n")
            source = root / (label + ".lean")
            source.write_text(code + "\n" + review + "\n")
            result = subprocess.run([lean,"-DwarningAsError=true",source.name],
                                    cwd=root,env=env,text=True,capture_output=True,timeout=150)
            if label == "Good":
                require(not result.returncode and not result.stderr, result.stdout[:2000])
                require("sorryAx" not in result.stdout and
                        all("HiaReg." + t in result.stdout for t in theorems), result.stdout[:500])
                used = dict(re.findall(r"'HiaReg\.(\w+)' depends on axioms: \[(.*?)\]", result.stdout))
                require(set(used) == set(theorems), result.stdout[:600])
                for name, items in used.items():
                    require(set(items.split(", ")) <= {"Classical.choice","propext","Quot.sound",
                            "Lean.ofReduceBool"}, items)
                    if name in {"saturation","carrySpec","unsignedClamp","wrongCarry"}:
                        require("Lean.ofReduceBool" not in items, name)
                return used
            # Check that the intended theorem body itself fails, so unrelated
            # errors cannot count as a successful negative control.
            lines = code.splitlines()
            lo = next(i+1 for i,s in enumerate(lines) if s.startswith("theorem " + label + " "))
            hi = next((i+1 for i,s in enumerate(lines) if i+1 > lo and s.startswith("theorem ")),
                      len(lines)+1)
            failures = re.findall(r"\.lean:(\d+):\d+: error:", result.stdout)
            require(result.returncode == 1 and any(lo <= int(i) < hi for i in failures),
                    (label,result.stdout[:600]))

        deps = check("Good", values)
        for before, after, label in controls:
            require(values.count(before) == 1, before)
            check(label, values.replace(before, after))
    print(json.dumps(dict(lean=version, count=len(theorems), theorems=theorems, axioms=deps,
                          rejected_changes=controls,
                          values_sha256=sha256(values.encode()).hexdigest(),
                          proof_sha256=sha256(proof.encode()).hexdigest(),
                          leaf="b8ffffffff01f70f43c7c3"), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
