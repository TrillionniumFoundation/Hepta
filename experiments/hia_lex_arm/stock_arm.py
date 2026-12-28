"""Differential check using the unmodified direct AArch64 emitter as an additional peer."""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from time import monotonic

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify
from setup_lex import snapshot,program,stock,digest,require
from images import header,symbols


def audit(tmp,rustc,repo):
    snapshot(tmp)
    p,_=program(repo)
    _,arm,_=stock(tmp,p)
    root=Path(subprocess.check_output([rustc,"--print","sysroot"],text=True).strip())
    lld=root/"lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld"
    (tmp/"arm.o").write_bytes(arm.object_bytes)
    require(subprocess.check_output(["nm","-u",tmp/"arm.o"],text=True).split()==["U","abort"],"unexpected import")
    sections,*_=header(arm.object_bytes,1)
    offset,=[r[3] for r in symbols(arm.object_bytes,sections) if r[0]=="lex_assembly"]
    # Route abort to an unmapped emulator address. A trap never becomes
    # a valid return, and no host implementation services a helper call.
    subprocess.run([lld,"-flavor","gnu","--oformat=binary","--defsym=abort=0x200000","--image-base=0","-Ttext=0",
                    "-e","lex_assembly","arm.o","-o","reference.bin"],check=True,cwd=tmp)
    code=(tmp/"reference.bin").read_bytes()
    require(len(code)==len(arm.text_bytes),"different linked extent")
    machine=verify.Arm(code)
    machine.peer.entry+=offset
    guards=machine.guards()
    start=monotonic()
    calls=0
    def check(b,exp,cap,right):
        nonlocal calls
        want=verify.SHORT if len(exp)>cap else len(exp)//12
        actual,out=machine.check(b,cap,want,right)
        require(actual==want and out==(exp if want<verify.SHORT else b""),"stock ARM mismatch")
        calls+=1
        if calls in (1,10,50,100,200,400,600):
            print(calls,round(monotonic()-start,1),file=sys.stderr,flush=True)
        return actual
    result=verify.corpus(check)
    initial=json.loads((HERE/"results/verified.json").read_bytes())
    require(initial["stock_arm"]==arm.sha256 and initial["results"]==result,"wrong original")
    return {"object":arm.sha256,"linked_text":digest(code),"entry_offset":offset,"abi_guards":guards,
            "calls":calls,"results":result}


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--rustc",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        print(json.dumps(audit(Path(tmp),args.rustc.resolve(),args.hepta),sort_keys=True,indent=2))
