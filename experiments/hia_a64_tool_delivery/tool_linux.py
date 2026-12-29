"""Independent compiler check, local queue replay and native x86-64 encoder pipeline."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
from struct import pack
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as trial
from tool_flow import (make,queue,events,pipeline,products,report,verify,metrics,calls,queue_blocks,
                       rebuild,render,pin,canonical,need,cold,TOOLS)
from cross_cli import M3,CROSS


def reconstruct(s,doc):
    image,text=s.images["stage3"]
    boot=cold.HEADER+b"".join(text+pack("<3Q",len(image),g["elapsed_ns"],0)+text+image
                              for g in doc["generations"])+image
    need(cold.parse(boot)==(image,doc["generations"]) and len(boot)==doc["device"]["stdout_bytes"] and
         pin(boot)==doc["device"]["stdout_sha256"],"complete source boot")
    raw=rebuild(s,doc)
    need(len(raw)==doc["suite"]["stream_bytes"] and pin(raw)==doc["suite"]["stream_sha256"],
         "complete device observations")
    clocks,exports=verify(s,raw)
    need(all(doc[k]==v for k,v in report(s,s.package[0],clocks,exports).items()),"physical products and streams")
    return [len(boot),len(raw)],exports


def replay(root,s,compiler,work,external=None,seed=None):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from cli_cases import profile
    pins={}
    builds=[]
    def write(name,raw,mode=0o400):
        path=work/name
        with path.open("xb") as f:
            f.write(raw)
        path.chmod(mode)
    def image(name,raw):
        obj=inspect_executable(raw)
        need(obj["machine"]=="EM_X86_64" and obj["interpreter"] is None and not obj["dynamic_loader"]
             and obj["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],"standalone image "+name)
        write(name,raw,0o500)
        pins[name]=pin(raw)
    def compile(tool,key,raw):
        path=work/tool
        need(pin(path.read_bytes())==pins[tool],"approved compiler")
        p=subprocess.run([path],input=raw,cwd=work,capture_output=True,timeout=30,env={"PATH":"","LANG":"C"})
        need(not p.returncode and not p.stderr and pin(path.read_bytes())==pins[tool],"compiler output "+key)
        builds.append([tool,key,len(raw),pin(raw),len(p.stdout),pin(p.stdout)])
        return p.stdout
    def both(key,raw):
        native=compile("host",key,raw)
        need(native==compile("x86-m3",key,raw),"same x86-64 bytes "+key)
        return native
    baseline=compiler.read_bytes()
    need(pin(baseline)==M3,"known host compiler")
    image("host",baseline)
    for name,raw,digest in (("x86-m3",(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes(),M3),
                            ("x86-cross",cold.files()["cli.hepta"],CROSS)):
        generated=compile("host",name,profile(raw))
        data=(seed/name).read_bytes() if seed else generated
        need(pin(data)==digest and data==generated,"same reviewed compiler "+name)
        image(name,data)
    for i,name in enumerate(("config","q-gate","terminal","q-control")):
        raw=s.subjects[name]
        image("m"+str(i),both(name,profile(raw)))
        need(compile("x86-cross",name,raw)==s.images[name][0],"same phone image "+name)
    cfg=dict(config=pins["m0"],gate=pins["m1"],terminal=pins["m2"],control=pins["m3"],
             compiler="./x86-cross",builder=pins["x86-cross"],audit="")
    files,_,steps,ops=queue(s,cfg)
    need(steps==s.steps,"same job requests")
    for k,v in files.items():
        write(k,v)
    shell=Path("/bin/sh").resolve(strict=True)
    env={"PATH":"/usr/bin:/bin","LANG":"C","TMPDIR":str(work)}
    def supervise(driver):
        p=subprocess.run([shell,driver],cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=120)
        need(not p.returncode and not p.stderr,("native process",driver,p.returncode,p.stderr[:80]))
        return p.stdout
    first=supervise("q-driver")
    q=metrics(queue_blocks(s,True),first)
    gcc=Path(shutil.which("gcc")).resolve(strict=True)
    observer=HERE/"cursor.c"
    identity=pin(observer.read_bytes())
    compiler_pin=pin(gcc.read_bytes())
    flags=["-Wall","-Wextra","-Werror","-O2","-fno-pie","-no-pie","-Wl,-z,noexecstack","-Wl,--build-id=none"]
    text={}
    native={}
    for label,(name,cap) in TOOLS.items():
        source=s.tools.subjects[name]
        original=(work/(label+".artifact")).read_bytes()
        need(original==s.tools.images[name][0]==compile("x86-cross",name,source),"same ARM64 artifact "+name)
        first_line,body=source.split(b"\n",1)
        stem=first_line.rsplit(b" ",1)[0]
        text[name]=both(name+"-text",stem+b" selfhost\n"+body)
        obj=both(name+"-object",stem+b" selfhost_elf\n"+body)
        need(obj[:4]==b"\x7fELF" and text[name] in obj,"flat code in linked input "+name)
        path=label+".o"
        write(path,obj)
        entry="native-"+label
        defines=[f"-DTEXT_BYTES={len(text[name])}",f"-DCURSOR={cap}",f'-DCURSOR_OPTION="--cursor={cap}"']
        p=subprocess.run([gcc,*flags,*defines,observer,path,"-o",entry],cwd=work,env=env,capture_output=True,timeout=40)
        need(not p.returncode and not p.stdout and not p.stderr,("native comparator",name,p.stderr[:200]))
        pins[entry]=pin((work/entry).read_bytes())
        native[name]=entry,pins[entry]
    tests,_,links=pipeline(s,native)
    for k,v in tests.items():
        write(k,v)
    second=supervise("pipeline")
    output=metrics(calls(s,text),second)
    delivered=products(s,first,second,text)
    if external is not None:
        need(external==delivered,"exact device products from queue and execution")
    need(all((work/k).read_bytes()==v for k,v in {**files,**tests}.items()) and
         all(pin((work/k).read_bytes())==v for k,v in pins.items()) and
         compiler.read_bytes()==baseline and pin(gcc.read_bytes())==compiler_pin and
         pin(observer.read_bytes())==identity,"custody after comparison")
    return dict(images=pins,builds=builds,flags=flags,compiler=compiler_pin,caller=identity,
                adapter=pin(files["q-worker"]),driver=pin(files["q-driver"]),pipeline=pin(tests["pipeline"]),
                shell=pin(shell.read_bytes()),links=links,queue=q,events=events(steps),operations=ops,pairs=output,
                exports={k:[len(v),pin(v)] for k,v in delivered.items()}),text


def run(root,compiler,phone,device,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated x86-64 Linux")
    need(not any(out.is_relative_to(q) for q in (root,HERE.parent,phone,device)),"isolated output")
    os.umask(0o077)
    sys.path.insert(0,str(root))
    from plan import r
    before=r.inputs(root)
    raw=(device/"results.json").read_bytes()
    doc=json.loads(raw)
    s,meta=make(root)
    need(doc["device"]["pin_rechecked"] and doc["device"]["cleanup_confirmed"] and doc["sources"]==trial.sources()
         and canonical(meta)==(device/"schedule.json").read_bytes() and pin(canonical(meta))==trial.SCHEDULE
         and doc["schedule"]==trial.SCHEDULE and pin(s.package[0]["driver"])==trial.DRIVER,"fixed physical trial")
    streams,physical=reconstruct(s,doc)
    def stored():
        files={}
        for item,data in physical.items():
            path=device/"products"/item
            files[item]=path.read_bytes()
            need(files[item]==data and path.stat().st_mode & 0o777==0o400,"inert phone product")
        return files
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as d:
        result,_=replay(root,s,compiler,Path(d),stored(),phone/"products")
    need(not Path(d).exists() and before==r.inputs(root) and physical==stored() and
         raw==(device/"results.json").read_bytes(),"unchanged trial and clean observer")
    result.update(schema="hepta.hia.tool-delivery-linux.v1",android=pin(raw),schedule=trial.SCHEDULE,
                  clean=True,observer=pin(Path(__file__).read_bytes()),streams=streams)
    data=canonical(result)
    (out/"linux.json").write_bytes(data)
    print("verified",len(data),pin(data),streams,len(result["pairs"]["samples"]),len(result["exports"]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","phone","device","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(*(v.resolve() for v in vars(p.parse_args()).values()))
