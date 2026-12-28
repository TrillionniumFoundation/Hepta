"""Check typed block parameters and edge arguments and committed output bytes against both reference readers."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys


HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"run.py"))
OLD=HERE.parent/"hia_records_pairs"/"edges.py"
EDGES="cddfbbc870687ab7806b0372a97c0fecca3e54c8cb04ad36d940e1242ddf8d7c"
TAGS=(b"u64",b"mutbuf",b"readbuf",b"bool",b"u8",b"u32",b"usize")


def old():
    if sha256(OLD.read_bytes()).hexdigest()!=EDGES:
        raise ValueError("prior controls")
    return runpy.run_path(str(OLD))


def tests(simple):
    yield from old()["tests"](simple)
    for tag in TAGS:
        # Even a full type prefix must fall back when followed by another byte.
        for ch in range(256):
            body=b"block b0(v:"+tag+bytes([ch])+b",v0:u8)"
            yield "type",simple.replace(b"block b0()",body)
    for sample in list_shapes():
        yield "list",sample(simple)


def list_shapes():
    for width in range(1,10):
        name=b"v"+b"1"*(width-1)
        for tag in TAGS:
            for suffix in (b"",b",v9:u64",b",z:x,",b"XYZ"):
                body=b"block b0("+name+b":"+tag+suffix+b")"
                yield lambda s,word=body:s.replace(b"block b0()",word)
        for suffix in (b"",b",v9",b",z,",b",abc,qq,wwwwwww",b", #"):
            body=b"branch v0 b2(v,"+name+suffix+b") b7("+name+b")"
            yield lambda s,word=body:s.replace(b"ret(v0)",word)


def shapes():
    yield from old()["shapes"]()
    yield from list_shapes()


def run(root,scan,results,output):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    if sha256((scan/"check_reader.py").read_bytes()).hexdigest()!=R["C"]["CHECKER"]:
        raise ValueError("generator")
    base=runpy.run_path(str(scan/"check_reader.py"))["BASE"]
    simple=base["SIMPLE"]
    tools=results/"bin"
    paths={"reader":json.loads((results/"fast.json").read_bytes())["images"]["reader"]["sha256"]}
    paths.update({k:v[1] for k,v in R["PINS"].items()})
    programs={}
    for name in ("paired","join"):
        content=(results/(name+".hepta")).read_bytes()
        if sha256(content).hexdigest()!=R["PINS"][name][0]:
            raise ValueError("assembly")
        programs[name]=assemble_program(content)

    def validate():
        for name,expected in paths.items():
            if sha256((tools/name).read_bytes()).hexdigest()!=expected:
                raise ValueError("command")

    validate()
    counts=Counter()
    trace=sha256()
    for key,raw in tests(simple):
        response=None
        for name in paths:
            p=subprocess.run([tools/name],input=raw,capture_output=True,cwd=results,timeout=8,
                             env={"PATH":"","LANG":"C"})
            if p.stderr or p.returncode not in (0,2,3) or bool(p.stdout)!=(p.returncode==0):
                raise ValueError((key,name,"status",sha256(raw).hexdigest()))
            if response is None:
                response=(p.returncode,p.stdout)
            if response!=(p.returncode,p.stdout):
                raise ValueError((key,name,"bytes",sha256(raw).hexdigest()))
        status,reply=response
        counts[key+"_"+str(status)]+=1
        trace.update(sha256(raw).digest()+sha256(reply).digest()+bytes([status]))
    detail=dict(counts=counts,transcript=trace.hexdigest())
    print("commands",sum(counts.values()),trace.hexdigest(),flush=True)
    counts=Counter()
    trace=sha256()
    for sample in shapes():
        raw=sample(simple)
        for size,marks in ((256,False),(8192,False),(8192,True)):
            args=raw,size,131072,marks
            expected=base["vm"](programs["paired"],*args)
            if base["vm"](programs["join"],*args)!=expected:
                raise ValueError(("dirty",sha256(raw).hexdigest(),size,marks))
            status,out,scratch=expected
            trace.update(sha256(raw).digest()+status.to_bytes(8,"little")+sha256(out).digest()+sha256(scratch).digest())
            counts[f"{size}_{int(marks)}"]+=1
    validate()
    record=dict(schema="hia.workspace.reader-lists.v1",images=paths,prior=EDGES,
                code=sha256(Path(__file__).read_bytes()).hexdigest(),process=detail,
                vm=dict(counts=counts,transcript=trace.hexdigest()))
    with output.open("x") as f:
        f.write(json.dumps(record,sort_keys=True,indent=2)+"\n")
    print("VM",sum(counts.values()),trace.hexdigest(),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","scan","results","output"):
        p.add_argument("--"+name,type=Path,required=True)
    run(**vars(p.parse_args()))
