"""Verify actual private publications and the command stream on either target."""
from pathlib import Path
from struct import pack,unpack_from
from types import FunctionType,SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from delivery_plan import MODES,make,need,pin,canonical,cold,flow

NAMES={"alpha":"partition-arm64","delta":"bytesum-arm64"}


def commands(s,products):
    for name,parts,expected in s.frames:
        raw=b"".join(part if isinstance(part,bytes) else products[part] if part in products
                     else s.expected[part] for part in parts)
        yield name,raw,expected


def observe(s,raw):
    pos=0
    products={}
    clocks=[]
    for i,row in enumerate(s.rows):
        name,tool,n,identity,cap,status,rc,size,expected,plain=row
        if s.linux and i<len(MODES):
            continue
        need(raw[pos:pos+7]==f"{i:04d}{status:03d}".encode(),"process "+name)
        pos+=7
        if not s.linux:
            pos+=2*len(s.images[tool][1])+24
        data=raw[pos:pos+size]
        need(len(data)==size and pin(data)==expected and
             (s.expected[name] is None or s.expected[name]==data),"response "+name)
        if s.expected[name] is None:
            products[name]=data
        pos+=size
    need(set(products)=={"beta-launch","gamma-launch"},"actual partition outputs")
    if not s.linux:
        check=FunctionType(flow.verify.__code__,dict(flow.verify.__globals__,EXPORT=()))
        clocks,_=check(s,raw[:pos])
    need(raw[pos:pos+len(s.journal)]==s.journal,"queue exits, observed dispatches and receipts")
    pos+=len(s.journal)
    exports={}
    for key,expected in s.artifacts.items():
        value=raw[pos:pos+len(expected)]
        need(value==expected==s.expected[key+"-launch"] and value.startswith(b"\x7fELF"),"delivered image "+key)
        pos+=len(value)
        exports[NAMES[key]]=value
    start=pos
    code=s.images["controller"][1]
    samples=[]
    events=[]
    for name,wire,answer in commands(s,products):
        frame=f"{len(wire):07d}".encode()+wire
        need(raw[pos:pos+len(frame)]==frame,"effect input "+name)
        pos+=len(frame)
        if not s.linux:
            need(raw[pos:pos+len(code)]==code,"resident code before "+name)
            pos+=len(code)
            count,ns,flag=unpack_from("<3Q",raw,pos)
            need(count==len(answer) and 0<ns<20_000_000_000 and flag in (0,1),"effect return "+name)
            samples.append([ns,flag])
            pos+=24
            need(raw[pos:pos+len(code)]==code,"resident code after "+name)
            pos+=len(code)
        need(raw[pos:pos+len(answer)]==answer,"effect command "+name)
        pos+=len(answer)
        decision=answer.decode() if answer.startswith(b"!") else answer[:2 if answer[0] in (67,82) else 1].decode()
        events.append([name,len(wire),pin(wire),decision,len(answer),pin(answer)])
    need(pos==len(raw),"entire stream")
    s.observation=dict(events=events,samples=samples,bytes=pos-start,digest=pin(raw[start:]))
    return clocks,exports,products


def rebuild(s,doc,products):
    data=flow.rebuild(s,doc["samples"],products)+s.journal+s.delivery
    extra=bytearray()
    code=s.images["controller"][1]
    for (_,wire,answer),sample in zip(commands(s,products),doc["control"]["samples"],strict=True):
        extra.extend(f"{len(wire):07d}".encode()+wire+code+pack("<3Q",len(answer),*sample)+code+answer)
    return data+extra


def report(s,files,clocks,exports):
    return dict(flow.report(s,files,clocks,exports),control=s.observation)


def verify(s,raw):
    clocks,exports,_=observe(s,raw)
    return clocks,exports


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)
