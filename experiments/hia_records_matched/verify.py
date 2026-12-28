"""Require process and byte agreement on both generations of all three readers."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
FILES={"scan":"4fba2d4c442afae697015a4955d097d1bdcc11113ba199194ff3b0a7f6985240",
       "extended":"f6483395d6ee1c067bf22dc4ad53d37275791a4cb14ed783981591eee027d50a",
       "edge":"a241a436883e847a8c09ae434761a011756def6a4d0121f29510c827a4eb565d"}
TRANSCRIPTS={
    "syntax":(6350,"77790ba4599c4ec4d7732b7e67b0e45382826688cd37dffd9dabb08e7156772e"),
    "limits":(80,"dd8dbb87e31358eaed9cfb73246b3bab232761a9f28e2f0965a1aedef37894a8"),
    "extra":(1365,"6691307a0b6500da63f2517e99ad597f6b422f25c339bff8a2dab963c7e8d467"),
    "edges":(12256,"09d522c8de88ff5a7777b54c045764032537f4f264165156e769a1db57daf324"),
}


def verify(native,scan,results):
    n=M["load"](native)
    need,pin,digest=(n[k] for k in ("need","pin","digest"))
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    files={"scan":scan/"check_reader.py","extended":HERE.parent/"hia_records_fast"/"check_fast.py",
           "edge":HERE.parent/"hia_records_lists"/"edges.py"}
    for name,filename in files.items():
        pin(filename,FILES[name])
    generator=runpy.run_path(str(files["scan"]))
    extra=runpy.run_path(str(files["extended"]))["extra"]
    edges=runpy.run_path(str(files["edge"]))["tests"]
    manifest=results/"matched.json"
    raw=manifest.read_bytes()
    data=json.loads(raw)
    need(data["routes"]=={k:list(v) for k,v in M["ROUTES"].items()} and data["code"]==M["sources"](),"routes")
    tools=results/"bin"
    commands={v[1]:data["images"][v[1]]["sha256"] for v in M["ROUTES"].values()}
    need(len(commands)==len(set(commands.values()))==6 and all(commands[k]==v for k,v in M["NEW"].items()),
         "images")
    report=dict(schema="hia.workspace.matched-control.v1",code=digest(Path(__file__).read_bytes()),
                generators=FILES,images=commands,source=digest(raw),sets={})
    simple=generator["BASE"]["SIMPLE"]
    for name,controls in (("syntax",generator["controls"]()),("limits",generator["limits"]()),
                          ("extra",extra(simple)),("edges",edges(simple))):
        for path,pinned in commands.items():
            pin(tools/path,pinned)
        counts=Counter()
        stamp=sha256()
        for kind,frame,*expected in controls:
            response=None
            for cmd in commands:
                p=subprocess.run([tools/cmd],input=frame,capture_output=True,cwd=tools,
                                 env={"PATH":"","LANG":"C"},timeout=10)
                need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0)
                     and (not expected or p.returncode==expected[0]),(cmd,kind,digest(frame),p.returncode))
                if response is None:
                    response=(p.returncode,p.stdout)
                need(response==(p.returncode,p.stdout),(cmd,kind,digest(frame)))
            status,reply=response
            stamp.update(sha256(frame).digest()+sha256(reply).digest()+bytes([status]))
            counts[kind+"_"+str(status)]+=1
        need((sum(counts.values()),stamp.hexdigest())==TRANSCRIPTS[name],name)
        report["sets"][name]=dict(counts=counts,transcript=stamp.hexdigest())
        print(name,sum(counts.values()),stamp.hexdigest(),flush=True)
    for path,pinned in commands.items():
        pin(tools/path,pinned)
    need(manifest.read_bytes()==raw,"changed receipt")
    with (results/"verified.json").open("x") as f:
        f.write(json.dumps(report,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("native","scan","results"):
        p.add_argument("--"+key,type=Path,required=True)
    verify(**vars(p.parse_args()))
