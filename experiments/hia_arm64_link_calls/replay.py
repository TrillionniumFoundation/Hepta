# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Two fixed modules. Data flows only between trusted language interfaces."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import Native,need,TARGETS,DIRECT,M
from inspect_link import validate
import steps

# profile, frontends, writer, linker. Writer IDs have an earlier identity test.
CASES = {1:((208,),210,209),2:((211,),213,212),3:((205,),207,206),
         4:((497,),496,498),5:((500,503,504),499,501),6:((450,),451,313),
         7:((),265,264)}
REQUESTS = (("left",True,37),("changed",True,73),("right",False,None))


def sources(spec,v):
    for label,provider,value in REQUESTS:
        src,frame = spec.fixtures(v,provider)
        if value == 73:
            need(src.count(b'"value":37') == frame.count(b'"value":37') == 1,"literal")
            src,frame = [s.replace(b'"value":37',b'"value":73') for s in (src,frame)]
        yield label,provider,src,frame


def frontend(t,i,v):
    frames = []
    for label,provider,src,expected in sources(t.spec,v):
        ram = bytes(40)+t.spec.q(int(not provider),2048,48)
        n,out,_ = t.call(i,label,src,M,131072,ram)
        need(n == len(expected) and out[:n] == expected,(v,i,label,n,"typed frame"))
        frames.append(out[:n])
    n,_,_ = t.call(i,"wrong-schema",src.replace(b"hepta.hia.",b"bad.",1),M,131072,ram,negative=True)
    need(n == 0xfffffffb,"wrong schema")
    return frames


def change(pieces):
    first,second = pieces[:2]
    need(len(first) == len(second),"layout")
    delta = [i for i,(x,y) in enumerate(zip(first,second,strict=True)) if x != y]
    need(len(delta) == 1 and first[delta[0]] == 37 and second[delta[0]] == 73,"one constant changed")
    return delta[0]


def chain(t,v):
    fronts,writer,linker = CASES[v]
    spec = t.spec
    more = {"graph":steps.graph(t,v)} if v == 5 else {}
    if fronts:
        frames = frontend(t,fronts[0],v)
        for alternate in fronts[1:]:
            need(frontend(t,alternate,v) == frames,"same native frames")
    else:
        frames = [r[3] for r in sources(spec,v)]
    objects = []
    for (name,_,_),frame in zip(REQUESTS,frames,strict=True):
        n,raw,_ = t.call(writer,name,frame,M,M,fill=90)
        need(64 <= n <= M and raw[n:] == b"Z"*(M-n),"writer extent")
        objects.append(raw[:n])
    magic,entry,argc,_ = spec.signature(v)

    def packet(parts):
        return magic+spec.q(len(parts),len(entry),argc)+entry+b"".join(map(spec.record,parts))

    report,images = [],[]
    for j,value in enumerate((37,73)):
        parts = [objects[j],objects[2]]
        n,buf,_ = t.call(linker,"link-"+str(value),packet(parts),8*M,16*M)
        need(256 < n <= 65536 and not any(buf[n:]),("executable extent",v,n))
        image = buf[:n]
        note = validate(v,spec,parts,image,value)
        images.append(image)
        report.append(dict(**note,digest=t.c.digest(image),size=n))
    n,out,_ = t.call(linker,"unresolved",packet(objects[2:]),8*M,16*M,negative=True)
    need(n == 0xffffffff and not any(out[:65536]),("provider missing",v,n))
    if v == 5:
        more["bridges"] = {i:steps.bridge(t,i,images) for i in steps.BRIDGES}
    if v == 6:
        more["embedded"] = steps.embed(t,images)
    return dict(**more,frontends=fronts,object_writer=writer,linker=linker,object_change=change(objects),
                image_change=change(images),images=report,frames=list(map(t.c.digest,frames)),
                objects=list(map(t.c.digest,objects)))


def replay(root,kit,profiles):
    old = {CASES[v][1] for v in profiles}
    ids = {i for v in profiles for i in (*CASES[v][0],*CASES[v][1:])}
    if 5 in profiles:
        ids.update((299,*steps.BRIDGES))
    if 6 in profiles:
        ids.add(312)
    with TemporaryDirectory() as scratch:
        t = Native(root,kit,Path(scratch),ids)
        checks = {v:chain(t,v) for v in profiles}
        need(t.records.keys() == ids and len({r["objects"][0] for r in t.records.values()}) == len(ids),"object count")
        calls = [e for r in t.records.values() for e in r["runs"]]
        summary = dict(paths=len(ids),new_paths=len(ids-old),old_writers=sorted(old),objects=len(ids)*len(TARGETS),
                       calls=len(calls),negative=sum(e["negative"] for e in calls),
                       input_bytes=sum(e["input_bytes"] for e in calls),verified_bytes=sum(e["frame_bytes"] for e in calls),
                       vm_steps=sum(e["steps"] for e in calls),peak=max(e["peak"] for e in calls))
        return dict(assembler=DIRECT,targets=TARGETS,summary=summary,records=t.records,chains=checks)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("hepta",type=Path)
    p.add_argument("kit",type=Path)
    p.add_argument("--profile",type=int,choices=CASES)
    args = p.parse_args()
    keys = [args.profile] if args.profile else list(CASES)
    data = replay(args.hepta.resolve(strict=True),args.kit.resolve(strict=True),keys)
    print(json.dumps(data,sort_keys=True,indent=1))
