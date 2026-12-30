# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Keep the measured modules bound to the exact Core, initial objects and linked .text."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import struct
import sys
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from register_check import decode,require

PINS = {
    "bench.cc": "65029bf8b6ad78844c1d7162df74d046c50948e8",
    "rust.rs": "aae972b0d2c9bbf134fd82d55f52e731e13dd0e6",
    "cpp.cc": "b95bb4e0248bffb64ac8a4d1deac604fc8fd3ccf",
    "job.json": "09f867121f1611ccf2a23a662ca0eab4adbd5c2f",
    "flow_core.py": "11f809eec206774e37d1e2921599f5be7fa481be",
    "flow_machine.py": "a030c644db3fbf647a7dcdba5dfabdf2593317da",
    "../hia_x64_policy/machine.py": "faf4b453a051b8147bcb6a09bc49dff16da31a6b"
}
EXPECTED = ["3d138acfd2ac2d4e895ca7cb2c96ae7e3f1efa9020a42b266d8cfd68ba0293e3",
            "f6efda4ef198cb9ef3edc79f13a59de38faa0afbbe4b3dc29ffefef68eeea672",
            "9026ca9401e045c99ee3cf7766713af5aa41fd0e0f490840ebff1a93f27743dc"]


def check_binary():
    binary = Path("profile").read_bytes()
    offset = struct.unpack_from("<Q",binary,32)[0]
    n = struct.unpack_from("<H",binary,56)[0]
    segments = [struct.unpack_from("<IIQQQQQQ",binary,offset+i*56) for i in range(n)]
    symbols = subprocess.check_output(["nm","-S","--defined-only","profile"],text=True)
    for i, symbol in enumerate(("flow_saturate","hia_select","hia_register")):
        obj = Path(str(i)+".o").read_bytes()
        require(sha256(obj).hexdigest()==EXPECTED[i], "object")
        table = struct.unpack_from("<Q",obj,40)[0]
        size = struct.unpack_from("<Q",obj,table+96)[0]
        target = obj[64:64+size]
        line, = [row.split() for row in symbols.splitlines() if row.endswith(" T "+symbol)]
        start = int(line[0],16) - (len(target)-int(line[1],16))
        segment, = [s for s in segments if s[0]==1 and s[1]==5 and s[3]<=start and
                    start+size<=s[3]+s[5]]
        pos = start-segment[3]+segment[2]
        require(binary[pos:pos+size]==target,(symbol,"linked text changed"))
        print(symbol,"linked bytes",len(target),sha256(target).hexdigest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--hia",type=Path,required=True)
    p.add_argument("--reg",type=Path,required=True)
    opt=p.parse_args()
    flow = opt.runtime/"experiments/hia_flow_policy"
    for f, pin in PINS.items():
        require(subprocess.check_output(["git","hash-object",flow/f],text=True).strip()==pin,f)
    for exe,pin in ((opt.hia,"5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe"),
                    (opt.reg,"35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040")):
        require(sha256(exe.read_bytes()).hexdigest()==pin, "assembler")
    sys.path[:0]=[str(flow),str(flow.parent/"hia_x64_policy"),str(opt.root)]
    from flow_core import Flow,flatten
    from flow_machine import decode_flow
    base=Flow(json.loads((flow/"job.json").read_text())["source"])
    words=z.BitVecs("a b",64)
    goal=base.evaluate(words)

    def validate(value):
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=8000)
        solver.add(value!=goal)
        require(solver.check()==z.unsat,"inconclusive or different")

    for i,src in enumerate((base.source,flatten(base),(HERE/"saturate.reg").read_text())):
        obj=subprocess.check_output([opt.reg if i==2 else opt.hia],input=src.encode(),timeout=10)
        require(sha256(obj).hexdigest()==EXPECTED[i],"unexpected object")
        if i==2:
            value,stats=decode(obj,base.symbol,words)
        else:
            validate(Flow(src).evaluate(words))
            value,_,stats=decode_flow(obj,base.symbol,words)
        validate(value)
        print(i,stats,flush=True)
        with Path(str(i)+".o").open("xb") as f:
            f.write(obj)

    source=(flow/"bench.cc").read_text()
    for old,new in [('int main()','extern "C" U hia_register(U,U);\nint main()'),
                    ('cpp_sat, rust_sat};','cpp_sat, rust_sat, hia_register};'),
                    ('std::array<unsigned,4> order={0,1,2,3}', 'std::array<unsigned,5> order={0,1,2,3,4}'),
                    ('r<32','r<35'),('r%4','r%5'),('pos<4','pos<5'),('(pos+r)%4','(pos+r)%5'),
                    ('#define SAMPLE_SEED 89173','#define SAMPLE_SEED 319617')]:
        require(source.count(old)==1,old)
        source=source.replace(old,new)
    Path("driver.cc").write_text(source)


if __name__=="__main__":
    if sys.argv[1:]==["--verify"]:
        check_binary()
    else:
        main()
