"""Exercise the full command protocol on native Linux without retaining surrogate timings."""
from pathlib import Path
from argparse import ArgumentParser
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import manifest as env
from manifest import require
from a64rust import COMMON
import pack


def test(tmp,rustc,repo):
    env.snapshot(tmp)
    p,_=env.program(repo)
    env.stock(tmp,p,rustc)
    # The x86 backend is the stand-in for both Arm entries. This run
    # only checks protocol and correctness. No timing samples are saved.
    subprocess.run(["objcopy","--redefine-sym","decimal_batch=hia_stock","stock.o","hia.o"],cwd=tmp,check=True)
    for src in (HERE/"rust_decimal.rs",HERE/"rust_checked.rs"):
        subprocess.run([rustc,*COMMON,"--emit=obj",src,"-o",tmp/(src.stem+".o")],check=True)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror","-O3","-march=x86-64",
                    "-c",HERE/"controls.cc","-o",tmp/"cpp.o"],check=True)
    subprocess.run(["gcc","-Wall","-Wextra","-Werror","-std=c11","-O3","-no-pie","-Wl,-z,noexecstack",
                    "-Wl,--defsym=hia_decimal=hia_stock",HERE/"runner.c","hia.o","rust_decimal.o",
                    "rust_checked.o","cpp.o","-o","host"],cwd=tmp,check=True)
    _,stream=pack.materialize(HERE.parents[1],verify=False)
    for invalid in (stream[:-1],stream+b"x",stream[:8]+b"x"+stream[9:]):
        proc=subprocess.run([tmp/"host","auto","0"],input=invalid,capture_output=True)
        require(proc.returncode==2 and not proc.stdout,"invalid stream")
    result=json.loads(subprocess.check_output([tmp/"host","auto","0"],input=stream))
    require(len(result["records"])==42 and all(row[-1]==389270 for row in result["records"]),"bad counter")
    for key in ("records","pid","cpu","rotation","load_ns","prepare_ns"):
        del result[key]
    result.update(target="x86_64-linux-gnu",device_run=False,invalid_streams=3)
    return result


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(test(Path(work),args.rustc.resolve(),args.hepta),sort_keys=True,indent=2))
