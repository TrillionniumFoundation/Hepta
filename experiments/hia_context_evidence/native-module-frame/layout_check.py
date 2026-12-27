"""Dual-solver replay of the successful-frame offset model only."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
PIN="7ecc122c768148b8acfc6d81f94c8a7a0831145ee64fe438eda69c5b66781449"


def run(args):
    if args.cvc5_dir is not None:
        sys.path.insert(0,str(args.cvc5_dir.resolve(strict=True)))
    import cvc5
    src=(ROOT/"layout.smt2").read_bytes()
    if hashlib.sha256(src).hexdigest()!=PIN:
        raise ValueError("layout bytes")
    z3=subprocess.check_output([args.z3,"-in","-smt2"],input=src,timeout=20).decode().split()
    version=subprocess.check_output([args.z3,"-version"],text=True,timeout=5).split()[2]
    solver=cvc5.Solver()
    solver.setOption("incremental","true")
    parser=cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,src.decode(),"frame")
    answers=[]
    while not parser.done():
        cmd=parser.nextCommand()
        if cmd.isNull():
            break
        val=cmd.invoke(solver,parser.getSymbolManager()).strip()
        if val:
            answers.append(val)
    if answers!=z3 or answers!=["sat","unsat","unsat","sat","sat","sat"]:
        raise ValueError("unexpected geometry check")
    return dict(scope="successful-frame integer layout",model_sha256=PIN,
                controller_sha256=hashlib.sha256((ROOT/"frame.hepta").read_bytes()).hexdigest(),
                z3=version,cvc5=cvc5.__version__,answers=answers,
                rust_or_hia_refinement_proved=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--z3",default="z3")
    p.add_argument("--cvc5-dir",type=Path)
    print(json.dumps(run(p.parse_args()),indent=2,sort_keys=True))
