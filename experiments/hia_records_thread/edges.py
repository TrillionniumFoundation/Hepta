"""Command and dirty-state comparisons targeting delimiter, token and constant shortcuts."""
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
TARGET=b'v0:u32 = const() {"value":1234}'


def focus():
    for val in (b"0",b"1",b"-0",b"-000",b"12345678",b"true",b"false",b"null",b"1.5",b'""',b'[1]',b'2,"value":1'):
        yield "u64",b'v8:u64 = const() {"value":'+val+b'}'
    for val in (b'{"function":"f11"}',b'{"mode":"wrap"}',b'{"mode":""}',b'{}',b'{"value":0} '):
        yield "object",b'v8:u64 = const() '+val
    for suffix in (b"0",b"07",b"1234567",b"12345678",b"1x3",b"_1",b"1:",b"3,4",b"12 "*3,
                   b"9"*127,b"9"*128,b"9"*129):
        yield "width",b'v'+suffix+b':u64 = const() {"value":3}'
        yield "argument",b'v0:bool = compare.eq(v012,v'+suffix+b')'
    for op in (b"int.add.wrap",b"int.cast",b"compare.eq",b"compare.ne",b"buffer.store",b"buffer.load",
               b"compare.lt",b"int.sub.wrap",b"call",b"bit.or",b"bit.xor",b"select",b"const"):
        yield "opcode",b'v37:usize = '+op+b'(v1,v234,v0567)'
    for typ in (b"bool",b"u8",b"u32",b"u64",b"usize",b"usize64",b"u64_t",b"u64 "):
        yield "type",b'v0:'+typ+b' = call(v0) {"function":"f122"}'


def controls(simple):
    for group,body in focus():
        yield group,simple.replace(TARGET,body)
    for lane in range(8):
        for ch in range(256):
            word=b"1"*lane+bytes([ch])+b"7"*(7-lane)
            yield "digit",simple.replace(TARGET,b'v'+word+b':u64 = const() {"value":10}')
            yield "args",simple.replace(TARGET,b'v0:u8 = call(v0,v'+word+b') {"function":"f3"}')
    for template in (b'v031:u64 = const() {"value":7}',b'v9:bool = compare.eq(v1,v2)',
                     b'v11:usize = int.add.wrap(v11,v12)',b'v6:u8 = int.cast(v2) {"mode":"wrap"}'):
        for i in range(len(template)):
            for value in (b"\t",b":",b"=",b" ",b"\n",b"_",b"9",b".",b"\x7f",b"\x80",b"\xc2\xa0",b""):
                yield "pattern",simple.replace(TARGET,template[:i]+value+template[i+1:])
    for n in range(16):
        for suffix in (b"\n",b"\r",b"\r\n",b"\t\n",b"\x00\n",b"\xc2\xa0\n",b"\n\n",
                       b"\n\x0b",b"\x0b\n",b"\x0c\n",b"\x1f\n",b"\xef\xbb\xbf\n"):
            yield "window",b" "*n+suffix+simple


def run(root,scan,results,check,output):
    if not (sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize):
        raise ValueError("isolation")
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    if sha256((scan/"check_reader.py").read_bytes()).hexdigest()!=R["C"]["CHECKER"]:
        raise ValueError("control generator")
    base=runpy.run_path(str(scan/"check_reader.py"))["BASE"]
    simple=base["SIMPLE"]
    prior=json.loads((check/"validation.json").read_bytes())["images"]
    programs={}
    paths={results/"bin"/"reader":prior["base"]["seed"]}
    for name in ("fused","regular"):
        source=(results/(name+".hepta")).read_bytes()
        if sha256(source).hexdigest()!=R["PINS"][name][0]:
            raise ValueError(name)
        programs[name]=assemble_program(source)
        paths[results/"bin"/name]=R["PINS"][name][1]
    paths[check/"regular-seed"]=prior["regular"]["seed"]

    def validate():
        if len(set(paths.values()))!=4 or any(sha256(p.read_bytes()).hexdigest()!=x for p,x in paths.items()):
            raise ValueError("identity")

    validate()
    table={}
    counts=Counter()
    trace=sha256()
    for key,raw in controls(simple):
        ref=None
        for exe in paths:
            proc=subprocess.run([exe],input=raw,capture_output=True,env={"PATH":"","LANG":"C"},
                                cwd=results,timeout=8)
            if proc.stderr or proc.returncode not in (0,2,3) or bool(proc.stdout)!=(proc.returncode==0):
                raise ValueError((key,exe.name,"exit",proc.returncode,sha256(raw).hexdigest()))
            item=(proc.returncode,proc.stdout)
            if ref is None:
                ref=item
            if item!=ref:
                raise ValueError((key,exe.name,"output",sha256(raw).hexdigest()))
        code,reply=ref
        counts[key+"_"+str(code)]+=1
        trace.update(sha256(raw).digest()+sha256(reply).digest()+bytes([code]))
    table["process"]=dict(counts=counts,transcript=trace.hexdigest())
    print("extra commands",sum(counts.values()),trace.hexdigest(),flush=True)
    counts=Counter()
    trace=sha256()
    for key,body in focus():
        frame=simple.replace(TARGET,body).split(b"  ret(",1)[0]
        for cap,marks in ((2048,False),(2048,True),(251,False)):
            args=frame,cap,131072,marks
            expected=base["vm"](programs["fused"],*args)
            if base["vm"](programs["regular"],*args)!=expected:
                raise ValueError((key,"dirty",cap,marks,sha256(frame).hexdigest()))
            status,out,scratch=expected
            counts[key]+=1
            trace.update(sha256(frame).digest()+status.to_bytes(8,"little")+
                         sha256(out).digest()+sha256(scratch).digest())
    table["vm"]=dict(counts=counts,transcript=trace.hexdigest())
    print("extra VM",sum(counts.values()),trace.hexdigest(),flush=True)
    validate()
    table.update(schema="hia.workspace.reader-edges.v1",images={p.name:v for p,v in paths.items()},
                 code=sha256(Path(__file__).read_bytes()).hexdigest())
    with output.open("x") as fp:
        fp.write(json.dumps(table,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("root","scan","results","check","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    run(**vars(p.parse_args()))
