"""Compare all three standalone readers and workspace writers on independent control frames."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
pin,need,digest=(M[k] for k in ("pin","need","digest"))
CHECKER="4fba2d4c442afae697015a4955d097d1bdcc11113ba199194ff3b0a7f6985240"
CONTROL="77790ba4599c4ec4d7732b7e67b0e45382826688cd37dffd9dabb08e7156772e"
LIMITS="dd8dbb87e31358eaed9cfb73246b3bab232761a9f28e2f0965a1aedef37894a8"


def frames():
    owners=[1,1,0,0]
    head=struct.pack("<3Q",4,4,2)
    fields=b"".join(struct.pack("<5Q",i+1,i*20,i*20+19,3-i,v) for i,v in enumerate(owners))
    graph=bytes(int((i,j) in {(1,2),(0,3)}) for i in range(4) for j in range(4))
    plan=head+fields+graph
    good=plan+struct.pack("<4QB",0,0,4,1,9)+b"x"+(struct.pack("<Q",2)+b"{}")*4
    for i in range(len(good)+1):
        yield "extent",good[:i]
    for i in range(len(good)):
        for mask in (1,2,127,255):
            yield "field",good[:i]+bytes([good[i]^mask])+good[i+1:]
    for version in (8,9):
        for n in (1,2,7,8,9,47,48,49):
            for first in (b"x",b"_",b"0"):
                for variant in (0,1):
                    yield "name",plan+struct.pack("<4QB",variant,0,4,n,version)+first+b"a"*(n-1)+good[-40:]
    for n in range(899995,900003):
        actual=n-len(good)+2
        yield "limit",good[:-10]+struct.pack("<Q",actual)+b"{"+b"x"*(actual-2)+b"}"


def check(scan,tools,output):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    pin(scan/"check_reader.py",CHECKER)
    source=runpy.run_path(str(scan/"check_reader.py"))
    readers=[tools/k for k in ("full","reader_rust","reader_cpp")]
    writers=[tools/k for k in ("writer_opt","writer_rust","writer_cpp")]
    assets={p.name:digest(p.read_bytes()) for p in readers+writers}
    need(len(set(assets.values()))==6 and assets["full"]==M["FULL"],"tools")
    out={"schema":"hia.workspace.native-controls.v1","code":digest(Path(__file__).read_bytes()),
         "generator":CHECKER,"images":assets}
    def compare(paths,raw,kind,code=None):
        result=None
        for exe in paths:
            p=subprocess.run([exe],input=raw,capture_output=True,timeout=10,env={"PATH":"","LANG":"C"},cwd=tools)
            need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),
                 ("status",kind,exe.name,digest(raw),p.returncode))
            if code is not None:
                need(code==p.returncode,("exit",kind,exe.name,digest(raw)))
            row=p.returncode,p.stdout
            if result is None:
                result=row
            need(row==result,("mismatch",kind,exe.name,digest(raw)))
        return result

    for label,inputs,paths,stamp in (
            ("reader",source["controls"](),readers,CONTROL),
            ("limits",source["limits"](),readers,LIMITS),
            ("writer",frames(),writers,None)):
        counts=Counter()
        h=sha256()
        for key,raw,*status in inputs:
            code,reply=compare(paths,raw,key,*status)
            if label!="limits":
                need(code!=3,"unexpected resource refusal")
            counts[key+"_"+str(code)]+=1
            h.update(sha256(raw).digest()+sha256(reply).digest()+bytes([code]))
        if stamp:
            need(h.hexdigest()==stamp,"prior transcript")
        out[label]=dict(counts=counts,transcript=h.hexdigest())
        print(label,sum(counts.values()),h.hexdigest(),flush=True)
    for exe in readers+writers:
        pin(exe,assets[exe.name])
    with output.open("x") as f:
        f.write(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print(digest(output.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("scan","tools","output"):
        p.add_argument("--"+name,type=Path,required=True)
    check(**vars(p.parse_args()))
