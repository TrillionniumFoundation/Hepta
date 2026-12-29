"""Build the Windows sample ZIP and verify its extracted C and C++ link probes."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_example as kit
from qualify_windows import (checked, pin, SEEDS, TOOLS, PINS, X86, TARGETS, invoke, need,
                             source, check, link, record, verify, tool, reference)

OBSERVED = "910db7871346cc7e84d420a333ce53f4dae2ccee0380b1cefd7766d1bba7df86"
ROOT = "HIA-Windows-Combine/"


def archive(entries):
    out = BytesIO()
    with ZipFile(out,"w",allowZip64=False) as z:
        for name,data in sorted(entries.items()):
            item = ZipInfo(ROOT+name,date_time=(1980,1,1,0,0,0))
            item.create_system = 3
            item.external_attr = 0o100644<<16
            z.writestr(item,data)
    return out.getvalue()


def clients(files,prior,work,paths):
    kit.validate(files)
    for key in ("include/HIACombine.h","examples/client.c","examples/client.cpp"):
        (work/key).parent.mkdir(exist_ok=True)
        (work/key).write_bytes(files[key])
    targets = {}
    for machine,(part,triple) in TARGETS.items():
        expected = prior[part]
        lib = files["lib/"+part+"/HIACombine.lib"]
        obj,body = check.read_library(lib,machine)
        need(pin(lib)==expected["library"] and pin(obj)==expected["object"],"previous observation")
        need(lib==reference(work,paths["link"],obj),"LLD archive")
        callers = {}
        for suffix in ("c","cpp"):
            tool([paths["clang"],"--driver-mode=cl","--target="+triple,"/Brepro","/O2","/Gy-",
                  "/clang:-ffreestanding","/clang:-nostdinc","/clang:-fno-optimize-sibling-calls",
                  "/clang:-funwind-tables","/GS-","/WX","/Iinclude","/c","examples/client."+suffix,
                  "/Foclient.obj"],work)
            caller = (work/"client.obj").read_bytes()
            pe = link(work,paths["link"],machine,caller,lib,True)
            need(pin(pe)==expected["pe"] and link(work,paths["link"],machine,caller,obj,False)==pe,
                 "linked client PE identity")
            code,info = check.probe(pe,machine,2,body)
            queries = verify(files["examples/sum.hepta"],body,machine,info)
            need(queries==expected["queries"] and all(q["result"]=="unsat" for q in queries),
                 "exact final caller and leaf")
            callers[suffix] = pin(caller)
        targets[part] = dict(expected,client_objects=callers)
    return targets


def build(args,work):
    paths = {key:getattr(args,key).absolute() for key in ("clang","link")}
    for key,path in paths.items():
        checked(path,TOOLS[key])
    prior = json.loads(checked(HERE/"observation.json",OBSERVED))["rows"][0]
    need(prior["plan"]=="a+b","known example")
    toolchain = checked(args.x86,SEEDS["x86"])
    emitter = invoke(toolchain,None,checked(HERE/"windows.hepta",PINS["windows.hepta"]),work)
    need(pin(emitter)==X86,"HIA emitter identity")
    files = {"README.md":(HERE/"USAGE.md").read_bytes(),"examples/sum.hepta":source(),
             "include/HIACombine.h":(HERE/"HIACombine.h").read_bytes()}
    for name in ("verify_example.py","windows_check.py"):
        files[name] = (HERE/name).read_bytes()
    for name in ("client.c","client.cpp"):
        files["examples/"+name] = (HERE/name).read_bytes()
    for machine,(part,_) in TARGETS.items():
        for kind,filename in enumerate(("obj/"+part+"/combine.obj","lib/"+part+"/HIACombine.lib")):
            files[filename] = invoke(emitter,None,pack("<QQ",machine,kind)+b"a+b:combine",work)
    results = clients(files,prior,work,paths)
    report = dict(status="PASS",full_observation=OBSERVED,core=prior["core"],targets=results,
                  sum=record(files["examples/sum.hepta"]),windows_execution=False,windows_sdk=False,
                  signed=False,files={k:pin(v) for k,v in sorted(files.items())},
                  scripts={k:pin((HERE/k).read_bytes()) for k in ("qualify_windows.py","build_example.py")})
    files["example.json"] = json.dumps(report,sort_keys=True,indent=2).encode()+b"\n"
    blob = archive(files)
    with ZipFile(BytesIO(blob)) as z:
        need(z.namelist()==[ROOT+k for k in sorted(files)],"exact ZIP entries")
        extracted = {k:z.read(ROOT+k) for k in files}
    need(extracted==files,"round trip")
    after = work/"after"
    after.mkdir()
    need(clients(extracted,prior,after,paths)==results,"same C/C++ clients from final ZIP")
    return blob,files["example.json"]


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("x86","clang","link","output","report"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-win-example-") as directory:
        data,report = build(args,Path(directory))
    with args.output.open("xb") as out:
        out.write(data)
    with args.report.open("xb") as out:
        out.write(report)
    print(pin(data),len(data),pin(report))
