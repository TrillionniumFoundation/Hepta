"""Control both compiler outputs, real source slices, dirty state and bounded refusal behavior."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure_fast.py"))
CHECKER="4fba2d4c442afae697015a4955d097d1bdcc11113ba199194ff3b0a7f6985240"
CONTROL="77790ba4599c4ec4d7732b7e67b0e45382826688cd37dffd9dabb08e7156772e"
LIMITS="dd8dbb87e31358eaed9cfb73246b3bab232761a9f28e2f0965a1aedef37894a8"
FRAMES="e54723e707f75bff777b19bb6bd47f5497492932086bc0e3b841d4017fe6f464"


def extra(simple):
    original=b'v0:u32 = const() {"value":1234}'
    for val in (b"0",b"-0",b"-10",b"01",b"001",b"0.0",b"true",b"false",b"null",b"1e4",
                b"0 "*4,b"truex",b"9"*21,b"9"*22,b"9"*23,b"9"*24,b'9,"value":1'):
        yield "atom",simple.replace(b"1234",val)
    for key in (b"function",b"mode"):
        for word in [b"wrap",b"f3",b"",b'a\\"',b'\\u0062',b'\\uD83D\\uDE00',
                     b"\x00",b"\xc2\xa0",b"\x7f",b'"',b"\\",b"'"]+[b"w"*i for i in range(25)]:
            yield "key",simple.replace(original,b'v0:u32 = call(v0) {"'+key+b'":"'+word+b'"}')
    for body in (b'',b'a',b'a,b',b'a,b,c',b'a,b,c,d',b'a, b',b' a,b ',b'a,,b',b'a,',b' a, ',
                 b'a ',b'a ,b',b'?',b'v,'+b'a'*128,b'v,'+b'a'*129,b'a, (b)',b'\xe2\x80\x84a',
                 b'v0,v1,v2,v3,v4,v5'):
        yield "args",simple.replace(original,b'v8:T = op.code('+body+b')')
    for lhs in (b'_',b'v',b'v:T',b'v:T,v1:T',b'v:T, v1:T',b'v:T,',b'v:T, ',b' v: T',b'0:T',
                b'v:T \t',b'v:T  ',b'v.T',b'v_:a',b'x:b,v:c',b'v1 : t',b'v1:a, v2:'):
        yield "typed",simple.replace(original,lhs+b' = call(v1,v2,v3) {"function":"f122"}')
    for word in (b'v:T = op(v0,v1,v2) {"mode":"wrap"}',b'v:T = call() {"function":"f1"}',
                 b'v:T = const() {"value":-0}',b'v:x,v1:y = op(a,b,c,d)'):
        for ch in (b'\t',b' ',b'0',b',',b'(',b')',b'"',b'\\',b'}',b'\x7f',b'\xc2\xa0'):
            for i in range(len(word)):
                yield "punctuation",simple.replace(original,word[:i]+ch+word[i+1:])
    for n in (254,255,256,257):
        for typed in (True,False):
            items=b",".join([b"x:t" if typed else b"x"]*n)
            frame=items+b' = op()' if typed else b'v:x = op('+items+b')'
            yield "arity",simple.replace(original,frame)


def dirty(base,programs,need):
    vm=base["vm"]
    total=Counter()
    transcript=sha256()
    for category,raw in extra(base["SIMPLE"]):
        if category in ("punctuation","arity"):
            continue
        # An incomplete program with a whole final instruction keeps its line
        # width and list counters visible. Compare the syntax refusal too.
        frame=raw.split(b"  ret(",1)[0]
        for cap,marks in ((4096,False),(4096,True),(251,False)):
            exp=vm(programs["base"],frame,cap,131072,marks)
            for key,prog in programs.items():
                if key!="base":
                    got=vm(prog,frame,cap,131072,marks)
                    need(got==exp,("dirty state",key,category,cap,marks,sha256(raw).hexdigest()))
            status,out,scratch=exp
            transcript.update(sha256(frame).digest()+status.to_bytes(8,"little")+
                              sha256(out).digest()+sha256(scratch).digest())
            total[category]+=1
    return dict(counts=total,transcript=transcript.hexdigest())


def verify(native,scan,**args):
    n=M["load"](native)
    need,pin,bind,digest=(n[k] for k in ("need","pin","bind","digest"))
    pin(scan/"check_reader.py",CHECKER)
    scan_driver=runpy.run_path(str(scan/"check_reader.py"))
    base=scan_driver["BASE"]
    output=args["output"]
    paths=[]
    detail={}

    def compare_vm(programs,commands,run,need):
        result=base["compare_vm"](programs,commands,run,need)
        print("partial writes",sum(result["counts"].values()),flush=True)
        paths.extend(commands)
        detail["dirty"]=dirty(base,programs,need)
        return result

    checked=dict(scan_driver["C"],PINS=M["PINS"])
    validate=bind(base["validate"],COMPARE=checked,controls=scan_driver["controls"],
                  compare_vm=compare_vm,__file__=__file__)
    validate(**args)
    path=output/"validation.json"
    data=json.loads(path.read_bytes())
    need(len(paths)==12 and data["frames"]==71 and data["frame_transcript"]==FRAMES
         and data["transcript"]==CONTROL,"fixed differential coverage")
    for title,cases in (("limits",scan_driver["limits"]()),("extra",extra(base["SIMPLE"]))):
        counts=Counter()
        h=sha256()
        for category,raw,*expected in cases:
            ref=None
            for exe in paths:
                p=subprocess.run([exe],input=raw,capture_output=True,env={"PATH":"","LANG":"C"},
                                 cwd=output,timeout=8)
                need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),
                     ("process",exe.name,category,digest(raw),p.returncode))
                pair=p.returncode,p.stdout
                if ref is None:
                    ref=pair
                need(pair==ref and (not expected or expected[0]==p.returncode),
                     ("result",exe.name,category,digest(raw)))
            status,reply=ref
            counts[category+"_"+str(status)]+=1
            h.update(sha256(raw).digest()+sha256(reply).digest()+bytes([status]))
        detail[title]=dict(counts=counts,transcript=h.hexdigest())
        print(title,sum(counts.values()),h.hexdigest(),flush=True)
    need(detail["limits"]["transcript"]==LIMITS,"resource limits")
    for i,key in enumerate(("base",*M["PINS"])):
        for j,role in enumerate(("seed","optimized")):
            pin(paths[2*i+j],data["images"][key][role])
    detail.update(schema="hia.workspace.fast-control.v1",base=digest(path.read_bytes()),
                  code=digest(Path(__file__).read_bytes()),generator=CHECKER)
    with (output/"controls.json").open("x") as fp:
        fp.write(json.dumps(detail,sort_keys=True,indent=2)+"\n")
    print(digest((output/"controls.json").read_bytes()),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","native","scan","flow","results","compiler","driver","agent","output"):
        p.add_argument("--"+key,type=Path,required=True)
    verify(**vars(p.parse_args()))
