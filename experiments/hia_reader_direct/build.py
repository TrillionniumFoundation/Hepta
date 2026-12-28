"""Build three isolated HIA sources with both compilers and check byte/VM equivalence."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"hia_reader_native"
N=runpy.run_path(str(PREVIOUS/"measure.py"))
G=runpy.run_path(str(HERE/"generate.py"))
B,M,F,pin,need,digest=(N[k] for k in ("B","M","F","pin","need","digest"))
BASE=G["BASE"]
REPORT="bf0bef0bf90005914aed312821b8738475f0e50af943efbbc66a111fa099f4ae"
CONTROL="e0aa87f5b886de16dc490f8dfe0dedfb62bc793c9cf96481f74a438e57184e7d"
PINS={
    "fused": (G["FUSED"], "f4006358fac49703cf75777995735234d9f73184252d99ef99c8efae87bf4f84",
              "d28a8113f16887ad84cbb5c0592b2b0123bbdd79a6dea2c3d7ba29d3363d5334"),
    "lines": ("2200d1d3813a779e31d39c40045598385045501668758ef5d89bb4f4066f4c3d",
              "6ee08c9cb57eada52a128e265b1107733ac2bb98c8811b9b00e6b6be1c6fdc3b",
              "36a53e13e2ed9178efffe937932717e5732970f041a04f941e6d82318e9d1d35"),
    "direct": ("76bc0f004340707fbad60823e081ad9109a0794384dd7be2d45c83589444cb4d",
               "9832772adfb49c0383743f618101cb4d328e8dec0f8482f357e9dc3624cb65be",
               "0a0cf1ca15646c14ef1903add4bf3dfb84392fa46e822c2e9ca6dc2f85ab2ab7")
}


def original(doc):
    pin(PREVIOUS/"measure.py","397552505c6918dafab2e5d844862299420011ea880eea1c4e1e07bc340b0ade")
    inventory,flow=N["validate"](doc)
    fast=json.loads(pin(BASE/"fast.json",REPORT))
    prior=json.loads(pin(BASE/"controls.json",CONTROL))
    for key,sha in fast["code"].items():
        pin(BASE/key,sha)
    pin(BASE/"check_fast.py",prior["code"])
    pin(BASE/"fused.hepta",G["FUSED"])
    need(fast["inventory"]==inventory and fast["images"]["fused"]["sha256"]==PINS["fused"][2],
         "baseline frames")
    return inventory,flow,prior


def additions(simple):
    for lane in range(8):
        prefix=b"v"+b"7"*lane
        for ch in range(256):
            yield "digit",simple.replace(b"v0:u32",prefix+bytes([ch])+b"3:u32")
        for end in (b")",b"(",b"()",b")(",b"))",b"((",b",",b"\t",b"\r",b"\x80",b"\xc2\xa0"):
            yield "paren",simple.replace(b"ret(v0)",b"ret("+b"a"*lane+end+b"x"*10+b")")
        for ending in (b"",b"\n",b"\r\n",b"\n\n",b"\r",b"\n\x0b",b"\n\x80",b"\xc2\x80",b"\xf0\x90\x80\x80"):
            yield "text",simple+b" "*lane+ending
    for n in (7,8,9,126,127,128,129):
        for token in (b"0",b"a",b"9",b"_"):
            yield "length",simple.replace(b"v0",b"v"+token*n)
    for lead in (b"",b" ",b"  ",b"   ",b"\t",b"\t ",b" \t"):
        for tail in (b"",b" ",b"\t",b"\r",b"\xc2\xa0",b" #tail"):
            raw=simple.replace(b"  v0:u32",lead+b"v0:u32").replace(b"1234}",b"1234}"+tail)
            yield "line",raw
            yield "line",raw.replace(b"asm.v1",b"asm.v2")
    for part in (b"call",b"call1",b"const",b"const.",b"int.cast",b"int.cast_",b"int.cast1"):
        for body in (b"()",b"(v1)",b"(v0,v1)",b"(v0,v1,v2,v3)",b"((x))"):
            yield "opcode",simple.replace(b"const()",part+body)


def controls(tools, programs, prior):
    original=runpy.run_path(str(BASE/"check_fast.py"))
    scan=M["CHECK"]["controls"]()
    base=scan["BASE"]
    simple=base["SIMPLE"]
    paths=[tools/key for key in ("full", "combined", "fused", "lines", "direct",
                                 "fused_seed", "lines_seed", "direct_seed")]

    def observe(path, raw):
        p=subprocess.run([path],input=raw,capture_output=True,timeout=8,cwd=tools,env={"LANG":"C","PATH":""})
        need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),"reader refusal")
        return p.returncode,p.stdout

    result={}
    for name,cases,reference in (
        ("syntax",scan["controls"](),original["CONTROL"]), ("limits",scan["limits"](),original["LIMITS"]),
        ("extra",original["extra"](simple),prior["extra"]["transcript"]), ("lanes",additions(simple),None)):
        counts=Counter()
        receipt=sha256()
        for j,(tag,raw,*status) in enumerate(cases):
            code,out=observe(paths[0],raw)
            need(not status or status==[code],"limit status")
            for path in paths[1:]:
                need(observe(path,raw)==(code,out),(name,tag,j,path.name))
            counts[str(code)]+=1
            receipt.update(sha256(raw).digest()+sha256(out).digest()+bytes([code]))
        result[name]=dict(counts=dict(counts),transcript=receipt.hexdigest())
        need(not reference or receipt.hexdigest()==reference,name)
        print(name,result[name],flush=True)
    result["vm"]=base["compare_vm"](programs,paths,lambda path,raw:observe(path,raw)[1],need)
    need(result["vm"]["transcript"]==M["CHECK"]["DIRTY"],"prior dirty bytes")
    result["dirty"]=original["dirty"](base,programs,need)
    need(result["dirty"]==prior["dirty"],"fused dirty bytes")
    count=0
    receipt=sha256()
    for j,(_,raw) in enumerate(additions(simple)):
        if j%23:
            continue
        for cap,marks in ((4096,False),(4096,True),(251,False)):
            baseline=base["vm"](programs["base"],raw,cap,131072,marks)
            for key,prog in programs.items():
                if key!="base":
                    need(base["vm"](prog,raw,cap,131072,marks)==baseline,("dirty",j,key))
            status,out,scratch=baseline
            receipt.update(sha256(raw).digest()+status.to_bytes(8,"little")+
                           sha256(out).digest()+sha256(scratch).digest())
            count+=1
    result["lane_vm"]=dict(cases=count,transcript=receipt.hexdigest())
    print("VM",result["lane_vm"],flush=True)
    return result


def sources():
    return {key:digest((HERE/key).read_bytes()) for key in ("generate.py","build.py")}


def run(root,bootstrap,current,output):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(not any(output.is_relative_to(p) for p in (root,bootstrap,current,HERE.parent)),"private path")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    tools=output/"bin"
    tools.mkdir()
    doc=json.loads((current/"build.json").read_bytes())
    _,flow,prior=original(doc)
    comp,m,_=B["modules"](root,flow)
    code=sources()
    for key,entry in doc["images"].items():
        (tools/key).write_bytes(pin(current/"bin"/key,entry["sha256"]))
        (tools/key).chmod(0o500)
    drivers=(bootstrap/"seed/compiler",bootstrap/"tight/build-0/lanes-2")
    programs={}
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    for mode,(sha,seed,optimized) in PINS.items():
        raw=G["generate"](root,mode)
        need(digest(raw)==sha,"source "+mode)
        (output/(mode+".hepta")).write_bytes(raw)
        programs["base" if mode=="fused" else mode]=assemble_program(raw)
        for driver,identity,key,expected in zip(drivers,(flow["seed"],flow["driver"]),
                                              (mode+"_seed",mode),(seed,optimized),strict=True):
            pin(driver,identity)
            p=subprocess.run([driver],input=raw,capture_output=True,timeout=60,cwd=output,env=m["ENV"])
            need(not p.returncode and not p.stderr and digest(p.stdout)==expected,"image "+key)
            (tools/key).write_bytes(p.stdout)
            (tools/key).chmod(0o500)
        print("Built",mode,flush=True)
    images={p.name:m["binary_info"](p) for p in tools.iterdir()}
    need(len({v["sha256"] for v in images.values()})==len(images)==25,"duplicate binary")
    cases=controls(tools,programs,prior)
    need(sources()==code and all(m["binary_info"](tools/k)==v for k,v in images.items()),"drift")
    result=dict(schema="hia.reader.direct-build.v1",previous=doc,images=images,code=code,controls=cases,
                pins=PINS,reference=REPORT,checks=CONTROL)
    (output/"build.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("root","bootstrap","current","output"):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    run(args.root.resolve(),args.bootstrap.resolve(),args.current.resolve(),args.output.resolve())
