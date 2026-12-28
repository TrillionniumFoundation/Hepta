"""Compare HIA list readers with the original parse status, bytes and dirty memory."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/"hia_records_pairs"


def boundary(simple):
    # Every byte follows each of the four known types. The other entries
    # make a short token eligible for the full eight-byte probe.
    for typ in (b"u64",b"bool",b"mutbuf",b"readbuf"):
        for b in range(256):
            name=b"v123:"+typ+bytes([b])+b"t,v6:u64"
            yield "suffix",simple.replace(b"block b0()",b"block b0("+name+b")")
        for extra in (b"",b"1",b"2",b"x",b"_",b":v",b",",b"\r",b" ",b"\xc2\xa0",b"\xff"):
            for suffix in (b"",b",v2:u64"):
                item=b"block b0(v0:"+typ+extra+suffix+b")"
                yield "ending",simple.replace(b"block b0()",item)
    for width in (0,1,2,3,4,5,6,7,8,9,15,16,63,126,127,128,129):
        val=b"v"+b"7"*width
        for tag in (b"",b"9",b"_",b".",b"x",b"\x00",b"\xef\xbb\xbf",b":",b",",b"("):
            yield "name",simple.replace(b"ret(v0)",b"ret("+val+tag+b",v1)")
            yield "colon",simple.replace(b"block b0()",b"block b0("+val+tag+b":u64,v1:bool)")
    for count in (1,2,3,7,8,15,16,31,63,127,128,129,254,255,256,257):
        names=b",".join(b"v%d"%i for i in range(count))
        params=b",".join(b"v%d:u64"%i for i in range(count))
        yield "length",simple.replace(b"ret(v0)",b"ret("+names+b")")
        yield "entries",simple.replace(b"block b0()",b"block b0("+params+b")")


def checks(root,tools,need):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    edge=runpy.run_path(str(PARENT/"edges.py"))
    prior=runpy.run_path(str(HERE.parent/"hia_reader_fast/controls.py"))
    scan=prior["controls"]()
    base=scan["BASE"]
    simple=base["SIMPLE"]
    keys=("reader","paren","paired","digits","types","listed","listed_seed")
    cases=(("syntax",scan["controls"]()),("limits",scan["limits"]()),
           ("lists",(("list",data) for data in prior["extra"](simple))),
           ("edges",edge["tests"](simple)),("boundary",boundary(simple)))
    result={"paths":list(keys)}
    for label,items in cases:
        counts=Counter()
        transcript=sha256()
        for index,item in enumerate(items):
            group,msg=item[:2]
            for key in keys:
                p=subprocess.run([tools/key],input=msg,capture_output=True,cwd=tools,timeout=8,
                                 env={"PATH":"","LANG":"C"})
                if key=="reader":
                    rc,reply=p.returncode,p.stdout
                    need(rc in (0,2,3) and bool(reply)==(rc==0),"original reader")
                    if label=="limits":
                        need(rc==item[2],"resource priority")
                need((p.returncode,p.stdout,p.stderr)==(rc,reply,b""),
                     (label,index,group,key,sha256(msg).hexdigest()))
            name=str(rc) if label in ("syntax","limits","lists") else group+"_"+str(rc)
            counts[name]+=1
            transcript.update(sha256(msg).digest()+sha256(reply).digest()+bytes([rc]))
        result[label]=dict(counts=dict(counts),transcript=transcript.hexdigest())
        print(label,sum(counts.values()),transcript.hexdigest(),flush=True)

    programs={k:assemble_program((tools.parent/(k+".hepta")).read_bytes()) for k in ("paren","listed")}
    vm=base["vm"]
    for label,tests in (
        ("vm",((fn(simple),size,131072,marks) for fn in edge["shapes"]()
               for size,marks in ((256,False),(8192,False),(8192,True)))),
        ("partial",((raw,size,scratch,marks) for name,raw in boundary(simple)
                    if name=="ending" for size,scratch,marks in
                    ((8192,65535,False),(256,65536,False),(8192,131072,False),(8192,131072,True))))):
        counts=Counter()
        transcript=sha256()
        for raw,size,scratch,marks in tests:
            expected=vm(programs["paren"],raw,size,scratch,marks)
            observed=vm(programs["listed"],raw,size,scratch,marks)
            need(expected==observed,("dirty memory",sha256(raw).hexdigest(),size,scratch,marks))
            status,out,state=expected
            counts[f"{size}_{int(marks)}"]+=1
            transcript.update(sha256(raw).digest()+status.to_bytes(8,"little")+
                              sha256(out).digest()+sha256(state).digest())
        result[label]=dict(counts=dict(counts),transcript=transcript.hexdigest())
        print(label,sum(counts.values()),transcript.hexdigest(),flush=True)
    return result
