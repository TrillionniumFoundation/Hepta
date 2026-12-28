"""Differential assembly tests with two native compiler drivers and a checked Core interpreter."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


HERE = Path(__file__).resolve().parent
COMPARE = runpy.run_path(str(HERE/"compare_reader.py"))
AGENT = "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2"
HEAD = b"hia-asm.v1 hepta.hia.program.v9 test\n"
SIMPLE = (HEAD + b"fn f0() -> (u32) effects() entry(b0)\nblock b0()\n"
          b'  v0:u32 = const() {"value":1234}\n  ret(v0)\nend\n')


def controls():
    for k in range(len(SIMPLE)+1):
        yield "prefix", SIMPLE[:k]
    for marker in (b"test", b"value", b"1234", b"b0"):
        loc = SIMPLE.index(marker)
        for ch in range(256):
            yield marker.decode(), SIMPLE[:loc] + bytes([ch]) + SIMPLE[loc+1:]
    for n in range(80):
        yield "copy", SIMPLE.replace(b"test", b"m" * n)
    for version in range(5, 11):
        for asm in (1,2):
            raw = SIMPLE.replace(b".v9",b".v%d" % version).replace(b".v1 ",b".v%d " % asm)
            yield "version",raw
            yield "version",raw.replace(b"\n",b"\r\n")
    for value in (b"{}",b'{"invalid":true}',b'{"value":17,"value":3}',b'{"value":0.01}',b'{"value":-1}',
                  b'{"value":true}',b'{"value":null}',b'{"value":[2]}',b'{"value":"test"}',b'{"value":0}'):
        yield "attribute",SIMPLE.replace(b'{"value":1234}',value)


def vm(program, source, capacity, workspace, marks):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    owners=[_Owner(-1,bytearray(source)),_Owner(-2,bytearray(b"\xa5")*capacity),
            _Owner(-3,bytearray(b"\xcc")*workspace)]
    owners[-1].data[136:144]=int(marks).to_bytes(8,"little")
    machine=_Machine(program,10000000,64<<20,None,128)
    status,=machine.invoke(program.as_dict()["functions"][0],[_View(o,i!=0) for i,o in enumerate(owners)])
    if owners[0].data!=source:
        raise ValueError("source mutation")
    return status,bytes(owners[1].data),bytes(owners[2].data)


def compare_vm(programs, commands, run, need):
    trace=sha256()
    totals=Counter()
    for source in (HEAD,SIMPLE,SIMPLE.replace(b".v1 ",b".v2 ")):
        valid=run(commands[0],source)
        need(valid,"fixture")
        size=len(valid)
        samples=[(cap,65536,False) for cap in sorted({0,1,7,8,9,10,11,12,16,30,31,32,33,42,
                                                       43,44,45,51,52,53,54,55,56,63,64,size-1,size,size+1})]
        samples.extend([(size,65535,False),(size,65536,True),(size,65536+128,True),
                        (size+16,131072,True),(size-1,131072,True)])
        for cap,workspace,marks in samples:
            expected=vm(programs["base"],source,cap,workspace,marks)
            status,out,scratch=expected
            need(len(out)==cap and len(scratch)==workspace,"length")
            if workspace<65536:
                need(status==0xfffffffd,"scratch refusal")
            elif cap<size:
                need(status==0xfffffffe and out==valid[:cap],"output refusal")
            elif marks and workspace<131072:
                need(status in (0xfffffffe,size),"source positions")
            else:
                need(status==size and out[:size]==valid and out[size:]==b"\xa5"*(cap-size),"full output")
            for key,program in programs.items():
                if key!="base":
                    need(vm(program,source,cap,workspace,marks)==expected,key+" partial output or state")
            totals["short_scratch" if workspace<65536 else "full" if status==size else "limit"]+=1
            trace.update(sha256(source).digest()+status.to_bytes(8,"little")+sha256(out).digest()+sha256(scratch).digest())
    return dict(counts=totals,transcript=trace.hexdigest())


def validate(root,flow,results,compiler,driver,agent,output):
    F=COMPARE["loaded"](flow)
    need,pin,digest=(F[k] for k in ("need","pin","digest"))
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(all(p.resolve()==p for p in (root,flow,results,compiler,driver,agent,output)) and
         not any(output.is_relative_to(p) for p in (root,flow,results)),"private paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    tools=results/"bin"
    meta=json.loads(pin(flow/"bin/build.json",COMPARE["BUILD"]))
    pin(compiler,meta["seed"])
    pin(driver,meta["driver"])
    pin(agent,AGENT)
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    exp=root/"experiments"
    pin(exp/"hia_workspace_frontend/producer.py",F["PRODUCER"])
    producer=runpy.run_path(str(exp/"hia_workspace_frontend/producer.py"))
    m=runpy.run_path(str(exp/"hia_partition_compare/measure.py"))
    env=m["ENV"]

    def run(path,source):
        p=subprocess.run([path],input=source,capture_output=True,env=env,cwd=output,timeout=8)
        need(not p.stderr and ((p.returncode==0 and p.stdout) or (p.returncode==2 and not p.stdout)),"exit")
        return p.stdout

    programs,images={},{}
    commands=[]
    raw=(root/"examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes()
    base=raw.replace(b" assembly_core_frontend\n",b" selfhost_exec\n",1)
    for key,(source,image) in dict(base=(meta["sources"]["reader_opt"],meta["images"]["reader_opt"]["sha256"]),
                                    **COMPARE["PINS"]).items():
        content=base if key=="base" else pin(results/(key+".hepta"),source)
        need(digest(content)==source,"source identity")
        path=tools/("reader_opt" if key=="base" else key)
        measured=pin(path,image)
        programs[key]=assemble_program(content)
        compiled=[]
        for argv in ([compiler],[agent,"assemble"],[driver]):
            proc=subprocess.run(argv,input=content,capture_output=True,env=env,cwd=output,timeout=45)
            need(proc.returncode==0 and proc.stdout and not proc.stderr,"compile "+key)
            compiled.append(proc.stdout)
        need(compiled[0]==compiled[1] and compiled[2]==measured,"compiler comparison")
        original=output/(key+"-seed")
        original.write_bytes(compiled[0])
        original.chmod(0o500)
        commands.extend([original,path])
        images[key]=dict(seed=digest(compiled[0]),optimized=digest(measured),source=source)
        print("compiled",key,flush=True)
    need(images["base"]["seed"]==producer["READER"],"seed reader")
    inventory=json.loads(pin(exp/"hia_workspace_frontend/results.json",F["FRONTEND"]))["rows"]
    count=0
    replay=sha256()
    for name,row in inventory.items():
        raw=(root/"examples/hia_bootstrap"/(name+".hepta")).read_bytes()
        graph=producer["command"](tools/"planner",producer["PLANNER"],b"\x04"+raw)
        observed=[]
        for lo,hi,source in producer["slices"](raw,graph):
            ref=run(commands[0],source)
            need(ref and all(run(path,source)==ref for path in commands[1:]),"frame")
            packet=producer["command"](tools/"hia",producer["BATCH"],ref)
            observed.append([lo,hi,digest(source),digest(ref),digest(packet),len(packet)])
            replay.update(sha256(source).digest()+sha256(ref).digest())
            count+=1
        need(digest(F["wire"](observed))==row["batch_sha256"],"canonical packets")
    need(count==71,"all frames")
    print("matched real frames",count,flush=True)
    trace=sha256()
    counts=Counter()
    for kind,frame in controls():
        ref=run(commands[0],frame)
        need(all(run(path,frame)==ref for path in commands[1:]),"differential "+kind)
        counts[kind+("_pass" if ref else "_refusal")]+=1
        trace.update(sha256(frame).digest()+sha256(ref).digest()+bytes([0 if ref else 2]))
    print("matched controls",sum(counts.values()),flush=True)
    dirty=compare_vm(programs,commands,run,need)
    for i,key in enumerate(images):
        pin(commands[2*i],images[key]["seed"])
        pin(commands[2*i+1],images[key]["optimized"])
    pin(compiler,meta["seed"])
    pin(driver,meta["driver"])
    pin(agent,AGENT)
    report=dict(schema="hia.workspace.reader-control.v1",source=meta["head"],tree=meta["tree"],compiler=meta["seed"],
                candidate=meta["driver"],agent=AGENT,code=digest(Path(__file__).read_bytes()),images=images,
                controls=counts,transcript=trace.hexdigest(),frames=count,frame_transcript=replay.hexdigest(),vm=dirty)
    path=output/"validation.json"
    path.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(digest(path.read_bytes()),dirty)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","flow","results","compiler","driver","agent","output"):
        p.add_argument("--"+name,type=Path,required=True)
    validate(**vars(p.parse_args()))
