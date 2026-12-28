"""Exercise the full command protocol on native Linux without retaining surrogate timings."""
from pathlib import Path
from argparse import ArgumentParser
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import setup_lex as env
from setup_lex import LIMIT,MATCH,require
from a64rust import COMMON
import pack


def test(tmp,rustc,repo):
    p,m=env.fixture(tmp,rustc,repo)
    env.stock(tmp,p)
    from hepta.hia_program_native import emit_program_machine
    both=emit_program_machine(p,foreign_buffer_exports=(("lex_assembly",LIMIT),("count_tokens",LIMIT)))
    (tmp/"both.o").write_bytes(both.object_bytes)
    subprocess.run(["objcopy","--redefine-sym","lex_assembly=hia_lex","--redefine-sym","count_tokens=hia_table",
                    "both.o","hia.o"],cwd=tmp,check=True)
    for src in (HERE/"rust_lex.rs",MATCH/"rust_table.rs"):
        subprocess.run([rustc,*COMMON,"--emit=obj",src,"-o",tmp/(src.stem+".o")],check=True)
    for src in (HERE/"cpp_lex.cc",MATCH/"cpp_table.cc"):
        subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror","-O3","-march=x86-64",
                        "-c",src,"-o",tmp/(src.stem+".o")],check=True)
    subprocess.run(["gcc","-Wall","-Wextra","-Werror","-std=c11","-O3","-no-pie","-Wl,-z,noexecstack",HERE/"runner.c",
                    "hia.o","rust_lex.o","rust_table.o","cpp_lex.o","cpp_table.o","-o","host"],cwd=tmp,check=True)
    _,stream=pack.materialize(HERE.parents[1],verify=False)
    for invalid in (stream[:-1],stream+b"x",stream[:8]+b"x"+stream[9:]):
        proc=subprocess.run([tmp/"host","auto","0"],input=invalid,capture_output=True)
        require(proc.returncode==2 and not proc.stdout,"invalid stream")
    result=json.loads(subprocess.check_output([tmp/"host","auto","0"],input=stream))
    require(len(result["records"])==42 and all(row[-1]==pack.TOKENS for row in result["records"]),"bad counter")
    for key in ("records","pid","cpu","rotation"):
        del result[key]
    result.update(target="x86_64-linux-gnu",device_run=False,invalid_streams=3)
    return result


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        print(json.dumps(test(Path(work),args.rustc.resolve(),args.hepta),sort_keys=True,indent=2))
