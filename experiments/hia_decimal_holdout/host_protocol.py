"""Run the exact host protocol with x86 substitutes and discard their times."""
from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixture import env,recipe,require,digest,HERE
from a64rust import COMMON


def verify(tmp,kit,repo,rustc):
    parts,data,record=recipe(kit,repo,tmp)
    for key,value in parts.items():
        (tmp/key).write_bytes(value)
    p,_=env.program(repo)
    env.stock(tmp,p,rustc)
    subprocess.run([rustc,*COMMON,"--emit=obj","rust_decimal.rs","-o","rust.o"],cwd=tmp,check=True)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror","-O3","-march=x86-64",
                    "-c","controls.cc","-o","cpp.o"],cwd=tmp,check=True)
    aliases=[f"-Wl,--defsym={name}=decimal_batch" for name in ("hia_cursor","hia_bound","hia_stream","hia_decimal")]
    subprocess.run(["gcc","-Wall","-Wextra","-Werror","-std=c11","-O3","-no-pie","-Wl,-z,noexecstack",
                    *aliases,"runner.c","stock.o","rust.o","cpp.o","-o","host"],cwd=tmp,check=True)
    result=subprocess.check_output([sys.executable,"-I","-B","pack.py","--hepta",repo.resolve(),
                       "--gzip","--output",tmp/"reproduced.gz"],cwd=tmp)
    require((tmp/"reproduced.gz").read_bytes()==data,"different packer output")
    stream=gzip.decompress(data)
    for invalid in (stream[:-1],stream+b"x",stream[:8]+b"x"+stream[9:]):
        proc=subprocess.run([tmp/"host","auto","0"],input=invalid,capture_output=True)
        require(proc.returncode==2 and not proc.stdout,"invalid stream")
    run=subprocess.check_output([tmp/"host","auto","0"],input=stream)
    code="""import sys,json
sys.path.insert(0,sys.argv[1])
from analyze import summarize,fixtures
fixtures()
x=summarize([json.load(sys.stdin)])
print(json.dumps(x["coverage"]))
"""
    check=subprocess.check_output([sys.executable,"-I","-B","-c",code,tmp],input=run)
    return dict(device_run=False,coverage=json.loads(check),inputs=json.loads(result),invalid_streams=3,
                observations=len(json.loads(run)["records"]))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--kit",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(verify(Path(tmp),args.kit,args.hepta,args.rustc.resolve()),sort_keys=True,indent=2))
