# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Synthetic scalar graphs. Only assemble and compare bytes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def graph(n):
    args = ",".join("x" + str(i) for i in reversed(range(n)))
    params = ",".join("p" + str(i) + ":u32" for i in range(n))
    lines = ["hia-asm.v1 hepta.hia.program.v8 weights",
             "exports(reduce)", "fn reduce(seed:u32) -> (u32) effects() entry(first)",
             "block first(seed:u32)"]
    for i in range(n):
        lines.append(f'  off{i}:u32 = const() {{"value":{3*i+1}}}')
        lines.append(f'  x{i}:u32 = int.add.wrap(seed,off{i})')
    lines.extend([f"  jump last({args})", f"block last({params})"])
    last = "p0"
    for i in range(1,n):
        lines.extend([f"  t{i}:u32 = int.mul.wrap({last},p0)",
                      f"  r{i}:u32 = int.add.wrap(t{i},p{i})"])
        last = "r"+str(i)
    return ("\n".join(lines+[f"  ret({last})","end",""])).encode()


def main():
    c = argparse.ArgumentParser(description=__doc__)
    c.add_argument("old", type=Path)
    c.add_argument("new", type=Path)
    args = c.parse_args()
    h = sha256()
    for n in range(1,38):
        outputs = []
        for tool,maximum in [(args.old,25),(args.new,36)]:
            r = subprocess.run([tool.resolve(strict=True)], input=graph(n),capture_output=True,
                               timeout=5,env={"PATH":"","LC_ALL":"C"})
            if r.stderr or (n<=maximum and (r.returncode or not r.stdout.startswith(b"\x7fELF"))) or (
                n>maximum and (r.returncode!=2 or r.stdout)):
                raise ValueError(n,maximum,r.returncode,len(r.stdout))
            outputs.append(r.stdout)
        if n<=25 and outputs[0]!=outputs[1]:
            raise ValueError(n,"changed prior output")
        h.update(outputs[1])
    print(json.dumps(dict(first=1,last=37,previous_max=25,current_max=36,
                          object_stream=h.hexdigest()),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
