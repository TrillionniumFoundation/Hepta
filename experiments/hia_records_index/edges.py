"""Check inlined indexed names and two-word scans and committed output bytes against both reference readers."""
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
OLD=HERE.parent/"hia_records_lists"/"edges.py"
EDGES="a241a436883e847a8c09ae434761a011756def6a4d0121f29510c827a4eb565d"


def old():
    if sha256(OLD.read_bytes()).hexdigest()!=EDGES:
        raise ValueError("prior controls")
    return runpy.run_path(str(OLD))


def tests(simple):
    yield from old()["tests"](simple)
    for i in range(16):
        for ch in range(256):
            tail=b" "*i+bytes([ch])+b" "*(15-i)
            yield "word",simple.replace(b"block b0()",tail+b"block b0()")
    for sample in more():
        yield "transition",sample(simple)


def more():
    for width in range(1,13):
        name=b"v"+b"4"*(width-1)
        for end in (b"",b" ",b"(",b":",b"_",b"ab",b"5",b",",b")"):
            word=b"branch "+name+end+b" b2(v1,"+name+b") b7(v1)"
            yield lambda s,v=word:s.replace(b"ret(v0)",v)
    for width in range(33):
        for tail in (b"\n",b"\r\n",b"\r",b"\t",b"\x7f",b"\xc2\xa0"):
            word=b" "*width+tail+b" "*16
            yield lambda s,v=word:s.replace(b"block b0()",v+b"block b0()")


def shapes():
    yield from old()["shapes"]()
    yield from more()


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
    for name in ("types","combo"):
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
            expected=base["vm"](programs["types"],*args)
            if base["vm"](programs["combo"],*args)!=expected:
                raise ValueError(("dirty",sha256(raw).hexdigest(),size,marks))
            status,out,scratch=expected
            trace.update(sha256(raw).digest()+status.to_bytes(8,"little")+sha256(out).digest()+sha256(scratch).digest())
            counts[f"{size}_{int(marks)}"]+=1
    validate()
    record=dict(schema="hia.workspace.reader-index.v1",images=paths,prior=EDGES,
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
