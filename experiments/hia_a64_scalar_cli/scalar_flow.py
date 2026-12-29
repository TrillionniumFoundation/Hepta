"""Retain paired plain and audited statuses and exact stdout as well as the resident-code checks."""
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from scalar_plan import make,previous,cold,flow,need,pin,canonical


def blocks(s):
    rows=[]
    def exact(raw):
        rows.append(("",raw,b""))
    def timed(name,code,rc,flag,body):
        rows.append((name,code+pack("<Q",rc),pack("<Q",flag)+code+body))
    for key,(image,code) in s.typed.images.items():
        timed("build-"+key,s.images["stage3"][1],len(image),0,image)
    for name,key,raw,body,rc,flag,status,option in s.typed.tests:
        exact(f"{status:03d}{status:03d}".encode())
        text=s.typed.images[key][1]
        if status==74:
            exact(text)
        elif status!=69:
            timed(name,text,rc,flag,body*2)
    return rows


def verify(s,raw):
    stream=blocks(s)
    n=sum(len(head)+len(tail)+(8 if tag else 0) for tag,head,tail in stream)
    s.scalar=previous.metrics(stream,raw[-n:])
    s.scalar["plain"]=[[name,status,body.hex()] for name,key,payload,body,rc,flag,status,option in s.typed.tests]
    return previous.verify(s,raw[:-n])


def report(s,files,clocks,exports):
    return dict(previous.report(s,files,clocks,exports),scalar=s.scalar)


def rebuild(s,doc,products):
    return previous.rebuild(s,doc,products)+previous.render(blocks(s),{k:doc["scalar"][k]
                                           for k in ("bytes","digest","samples")})


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)
