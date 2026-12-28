"""Construct the source-preserving and explicitly rewritten register fixtures."""
from argparse import ArgumentParser
from base64 import b64encode,b64decode
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import env,EXPORTED,OLD,HERE,digest,require,body
from assemble import build
from validate import Arm,Native,corpus,boundaries


def changed_source(repo):
    raw=env.source_text(repo)
    left,sep,right=raw.partition(b"fn unsigned_decimal(")
    require(sep and right.count(b"fn read_offset(")==1,"helper boundaries changed")
    return left+(HERE/"length.hepta.inc").read_bytes()+b"fn read_offset("+right.split(b"fn read_offset(",1)[1]


def updated(repo):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    src=changed_source(repo)
    return verify_program(assemble_program(src)),src


def produce(tmp,repo,rustc):
    from hepta.hia_program_native import emit_program_machine
    from register_core import Plan
    import subprocess
    base,_=env.program(repo)
    revised,raw=updated(repo)
    require(base.sha256==env.CORE,"unexpected parent")
    arm={}
    for key,p in (("hia_plan",base),("hia_source",revised)):
        obj,info=Plan(p,"decimal_batch").build(key)
        arm[key]={"elf":b64encode(obj).decode(),"sha256":digest(obj),"text_sha256":digest(body(obj,key)),
                  "plan":info}
    host=emit_program_machine(revised,foreign_buffer_exports=EXPORTED)
    (tmp/"revised.o").write_bytes(host.object_bytes)
    subprocess.run(["gcc","-shared","-Wl,-z,noexecstack,-z,defs,-Bsymbolic","revised.o","-o","revised.so"],
                   check=True,cwd=tmp)
    return arm,digest(raw),host.sha256


def audit(tmp,repo,rustc,dest):
    lib,text,raw,_=build(tmp,rustc,repo)
    expected=json.loads((OLD/"results/verified.json").read_bytes())
    require(digest(raw)==expected["objects_sha256"],"old controls changed")
    manifest=json.loads(raw)
    revised,src_sha,host_sha=produce(tmp,repo,rustc)
    manifest["objects"].pop("rust_checked")
    manifest["objects"].update(revised)
    manifest["revised_source_sha256"]=src_sha
    entries={"stock":Native(lib,"decimal_batch"),"revised_host":Native(tmp/"revised.so","decimal_batch")}
    for key,record in revised.items():
        entries[key]=Arm(body(b64decode(record["elf"],validate=True),key))
    guards={key:fn.guards() for key,fn in entries.items()}
    calls=0
    def check(data,spans,out,index):
        nonlocal calls
        for fn in entries.values():
            n=len(out)
            fn.check(data,spans,n,out,n//12,index%2)
            fn.check(data,spans+b"\x01",0,b"",env.INVALID,index%2)
            if n:
                fn.check(data,spans,n-1,b"",env.SHORT,index%2)
            if n<env.LIMIT-1 and index%13==0:
                fn.check(data,spans,n+1,out,n//12,index%2)
        calls+=2+bool(n)+int(n<env.LIMIT-1 and index%13==0)
    cases=boundaries(check)
    result=corpus(check)
    require(expected["corpus"]==result and cases==expected["generated_examples"] and calls==expected["calls_per_peer"],
            "incomplete checks")
    output=(json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
    if dest:
        with dest.open("xb") as f:
            f.write(output)
    return {"base_objects":digest(raw),"objects_sha256":digest(output),"revised_source_sha256":src_sha,
            "host_sha256":host_sha,"calls_per_entry":calls,"abi_guards":guards,"generated_examples":cases,"corpus":result,
            "plans":{key:{k:v for k,v in record.items() if k!="elf"} for key,record in revised.items()}}


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--write",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),args.hepta,args.rustc.resolve(),args.write),sort_keys=True,indent=2))
