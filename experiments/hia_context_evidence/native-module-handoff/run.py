"""One verified HIA supervisor handoff. Only the fixed controller may enter the official child."""
import argparse
from base64 import b64decode,b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from struct import unpack_from
import sys
import tempfile
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
PINS="db7e569673386081b78297c7b353bbfa5829e049aeaf88a7267c8714889795ec"
IMAGE="0a8ad4f43ca69cfae402846fe2cdd1a86652f319bc8e76027a4b3bf715d460f2"
ENTRY="handoff"
MAX_BYTES=16384
TIMEOUT=5
MEMORY=256<<20


def need(ok,label):
    if not ok:
        raise ValueError(label)


def sha(b):
    return sha256(b).hexdigest()


def compact(v):
    return json.dumps(v,sort_keys=True,allow_nan=False,separators=(",",":")).encode()


def pretty(v):
    return (json.dumps(v,sort_keys=True,allow_nan=False,indent=2)+"\n").encode()


def inputs():
    pins=(HERE/"inputs.lock").read_bytes()
    need(sha(pins)==PINS,"link inputs")
    for line in pins.decode().splitlines():
        digest,name=line.split("  ")
        path=HERE/name
        need(path.resolve()==path and sha(path.read_bytes())==digest,"input identity")
    def load(name):
        d=runpy.run_path(str(HERE/(name+".py")))
        return SimpleNamespace(**{k:v for k,v in d.items() if not k.startswith("_")})
    link=json.loads((HERE/"link.json").read_bytes())
    need(link["linked"]["image_sha256"]==IMAGE,"known controller")
    identity=dict(schema="hia.fixed-supervisor-composition.v1",supervisor=link["metadata"][0]["supervisor_function"],
          owner_cores=[m["owner_core"] for m in link["metadata"]],
          projection_cores=[m["projection_core"] for m in link["metadata"]],entry=ENTRY)
    return load("project"),load("audit"),load("combine"),load("trials"),identity


def expected_report(identity,runner,status,allbytes):
    # The child echoes an opaque caller identity. This field binds our
    # composition descriptor, not a monolithic VerifiedProgram.
    return dict(schema="hepta.hia.byte-observation.v1",artifact_sha256=IMAGE,core_sha256=sha(compact(identity)),
                runner_sha256=runner,function=ENTRY,abi_status=0,core_status=status,
                arguments=[b64encode(b).decode() for b in allbytes],complete=True)


def call(h,image,identity,runner,fn,trial,oracle):
    from hepta.hia_native_byte_runner import _runner_identity,MAX_WIRE,_arguments
    from hepta.clang_capture import run_bounded
    name,args,status,expected=trial
    need(sha(image.read_bytes())==IMAGE and _runner_identity()==runner,"child identities")
    request=dict(schema="hepta.hia.byte-call.v1",artifact=str(image),artifact_sha256=IMAGE,
                 core_sha256=sha(compact(identity)),runner_sha256=runner,function=ENTRY,
                 arguments=_arguments(fn,args,MAX_BYTES),maximum_bytes=MAX_BYTES)
    observed=run_bounded([sys.executable,"-B","-E","-s","-m","hepta.hia_native_byte_runner",
                         str(os.getpid()),str(MEMORY),str(TIMEOUT)],cwd=h,input_text=compact(request).decode(),
                         timeout=TIMEOUT,stdin_limit=MAX_WIRE,stdout_limit=MAX_WIRE,stderr_limit=65536)
    need(not observed.returncode and observed.raw_stderr==b"" and observed.raw_stdout==observed.stdout.encode()
         and _runner_identity()==runner and sha(image.read_bytes())==IMAGE,"isolated return "+name)
    raw=observed.raw_stdout
    message=json.loads(raw)
    allbytes=[b64decode(x,validate=True) for x in message["arguments"]]
    need(compact(expected_report(identity,runner,status,allbytes))+b"\n"==raw,
         name+" status "+str(message["core_status"]))
    need(allbytes[:2]==args[:2] and list(map(len,allbytes))==list(map(len,args)),"input and extent")
    result=allbytes[2:]
    extra={}
    if expected is not None:
        need(result==expected,"output "+name)
    else:
        need(name=="body_31" and list(map(sha,result))==oracle["output_sha256"],"independent VM")
        for label,out,sentinel in zip(("output","frames"),result,args[2:],strict=True):
            a,b=unpack_from("<2Q",out)
            n=16+a+b
            need(n<=len(out) and out[n:]==sentinel[n:],"unwritten tail")
            extra[label+"_hex"]=out[:n].hex()
    return dict(name=name,abi_status=0,core_status=status,input_sha256=list(map(sha,args)),
                output_sha256=list(map(sha,result)),stdout_sha256=sha(raw),stderr_sha256=sha(b""),
                returncode=observed.returncode,**extra)


def run(args,modules):
    need(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    driver=sha((HERE/"run.py").read_bytes())
    proj,audit,elf,trials,identity=modules
    info=proj.support(args)
    parent=info[3][5]
    h=parent.setup(args)
    from hepta.hia_program_native import _implementation_hash
    from hepta.hia_agent_assembly import assemble_program
    fn=assemble_program((HERE/"handoff.hepta").read_bytes()).as_dict()["functions"][0]
    objects=[]
    for i in (0,1):
        objects.append(proj.project(args,h,info,i))
        if args.verbose:
            print("verified projection",i,file=sys.stderr,flush=True)
    obj,pieces,proof=elf.combine(objects)
    with tempfile.TemporaryDirectory(prefix=".handoff-",dir=HERE) as temp:
        image,audited=audit.link(Path(temp),obj,pieces,elf)
        linked=dict(metadata=[m for o,p,m in objects],relocatable=proof,linked=audited)
        need(pretty(linked)==(HERE/"link.json").read_bytes(),"fixed link and identity")
        need(_implementation_hash()==objects[0][2]["implementation"] and sha(image.read_bytes())==IMAGE,
             "pre-invocation binding")
        rows=trials.cases(args,info)
        need(len({r[0] for r in rows})==len(rows)==31,"corpus")
        oracle=trials.changed_reference(h,info,rows)
        need(pretty(oracle)==(HERE/"oracle.json").read_bytes(),"reference")
        records=[]
        for row in rows:
            record=call(h,image,identity,parent.RUNNER,fn,row,oracle[-1])
            records.append(record)
            if args.verbose:
                print(record["name"],record["core_status"],file=sys.stderr,flush=True)
    inputs()[0].support(args)
    need(driver==sha((HERE/"run.py").read_bytes()) and _implementation_hash()==objects[0][2]["implementation"],
         "inputs unchanged")
    parent.checkout(h)
    return dict(schema="hia.fixed-handoff.v1",checkout=parent.CHECKOUT,inputs_lock=PINS,
                runner_sha256=parent.RUNNER,driver_sha256=driver,artifact_sha256=IMAGE,
                composition=identity,composition_sha256=sha(compact(identity)),records=records,
                budget=dict(timeout_seconds=TIMEOUT,memory_bytes=MEMORY,max_extent=MAX_BYTES),
                host_between_stages=False,monolithic_core_verified=False,release_authority=False,
                generated_target_invoked=False)


if __name__=="__main__":
    support=inputs()
    p=support[0].paths(argparse.ArgumentParser(description=__doc__))
    p.add_argument("--verbose",action="store_true")
    sys.stdout.buffer.write(pretty(run(p.parse_args(),support)))
