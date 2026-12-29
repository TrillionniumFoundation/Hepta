"""Replay the command and keep frontend, expansion and object limits separate."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import example
from inline import WORDS, build, transform, order, shape, digest, encode, need, verify_program
from fields import FIRST, invoke
from certificate import certificate


def reject(fn, reason):
    try:
        fn()
    except ValueError as e:
        need(reason in str(e), repr(e))
    else:
        raise ValueError("expected refusal "+reason)


def check(compiler):
    def cli(raw, label, mode, want=0):
        r = subprocess.run([sys.executable,"-IB",HERE/"inline.py",compiler,"--helper",label,
                            "--format",mode],capture_output=True,input=raw,cwd=Path.cwd(),timeout=120)
        need(r.returncode==want and bool(r.stderr)==(want!=0) and bool(r.stdout)==(want==0),
             (r.returncode,r.stderr[:240]))
        return r.stdout

    kept = []
    altered = []
    limits = []
    with TemporaryDirectory() as d:
        ed = Path(d)/"editor"
        build(compiler,ed)
        for n,grouped,sites in ((17,True,1),(123,True,1),(512,False,2),(17,False,26)):
            raw = example(n,"u64",grouped,sites,not grouped)
            prior,target,body,image,receipt = transform(compiler,ed,raw,"combine")
            need(cli(raw,"combine","object")==image and cli(raw,"combine","core")==body and
                 json.loads(cli(raw,"combine","receipt"))==receipt,"CLI equivalence")
            old = prior.as_dict()
            candidate = target.as_dict()
            op = next(op for op in candidate["functions"][0]["blocks"][0]["ops"]
                      if op["op"]=="int.sub.wrap")
            for change in ("order","opcode"):
                saved = deepcopy(op)
                if change=="order":
                    op["args"].reverse()
                    need(saved!=op,"asymmetric operands")
                else:
                    op["op"]="int.add.wrap"
                mismatch = verify_program(order(candidate)).as_dict()
                reject(lambda:certificate(old,mismatch),"different evaluation traces")
                op.update(saved)
                altered.append([n,change,digest(order(mismatch))])
            kept.append(receipt)
        for typ in WORDS:
            for n in (124,128,256,512):
                raw = example(n,typ)
                original = verify_program(raw)
                rc,wire = invoke(compiler,FIRST+raw)
                need(rc==2 and not wire,"v4 elaboration boundary")
                reject(lambda:transform(compiler,ed,raw,"combine"),"native elaboration")
                limits.append([typ,n,"frontend",original.sha256])
        for n,sites in ((512,8),(256,16)):
            raw = example(n,"u64",False,sites)
            _,target,body,image,receipt = transform(compiler,ed,raw,"combine",False)
            need(not image and cli(raw,"combine","core")==body,"explicit Core only")
            reject(lambda:transform(compiler,ed,raw,"combine"),"native emission refused")
            cli(raw,"combine","object",2)
            limits.append(["u64",n,sites,"backend",target.sha256])
        raw = example(17,"u64",False,27)
        reject(lambda:transform(compiler,ed,raw,"combine"),"site count")
        cli(raw,"combine","object",2)
        raw = example(17)
        for name in ("reduce_inputs","missing"):
            cli(raw,name,"core",2)
        cases = []
        for rule in ("public","entry","tail","effects","checked","indirect","small","large"):
            x = verify_program(raw).as_dict()
            fn,caller = x["functions"]
            b = fn["blocks"][0]
            if rule=="public": x["exports"].append("combine")
            elif rule=="entry": b["id"]="other"
            elif rule=="tail": b["term"]["values"]=["r1"]
            elif rule=="effects": fn["effects"]=["trap"]
            elif rule=="checked": b["ops"][0]["op"]="int.sub.checked"
            elif rule=="indirect": caller["blocks"][0]["ops"][0]["attrs"]["function"]="other"
            elif rule=="small": fn["params"]=fn["params"][:1]
            elif rule=="large": fn["params"]*=31
            reject(lambda:shape(x,"combine"),"")
            cases.append(rule)
        # These are legal inputs. Changing a name would capture a caller SSA value.
        colliding = example(17,"u64",False).replace(b'"x"', b'"ia_r1"')
        verify_program(colliding)
        reject(lambda:transform(compiler,ed,colliding,"combine"),"collision")
        cli(colliding,"combine","receipt",2)
    return dict(schema="hepta.hia.inline-checks.v1",driver=digest(Path(__file__).read_bytes()),
                kept=kept,cli_accepts=14,cli_refusals=6,trace_refusals=altered,
                boundary=limits,shape_refusals=cases,capture_refused=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.compiler.resolve(strict=True)),sort_keys=True,indent=2))
