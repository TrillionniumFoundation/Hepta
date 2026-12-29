"""Verify the byte-sum scalar register, tool status and all resident native code."""
from pathlib import Path
from struct import pack
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from recovery_plan import make,prior,flow,need,canonical,pin,cold,response


def segments(stage,host_code=None):
    # Each tuple with a nonempty name has a measured eight-byte time after
    # its prefix. All other bytes are derived from the inputs.
    host=host_code is not None
    def record(tag,code,rc,flag,body):
        data=pack("<Q",flag)+(body+code if host else code+body)
        return tag,code+pack("<Q",rc),data
    def exact(raw):
        return "",raw,b""
    if not host:
        for key in ("B","policy"):
            image,_=stage.products[key]
            yield record("build-"+key,stage.compiler,len(image),0,image)
    for tag,frame,action,status,sample,scalar in stage.rows:
        yield exact(frame.encode())
        if host:
            yield exact(action.encode())
        else:
            yield record(tag+"-decision",stage.products["policy"][1],len(action),0,action.encode())
        if scalar is not None:
            if not host:
                yield exact(b"075" if scalar>1048576 else b"000")
            code=host_code[action[1]] if host else stage.products[action[1]][1]
            yield record(tag+"-scalar",code,scalar,int((scalar&255)==0xa5),response(scalar))
        yield exact(f"{status:03d}".encode())
    yield exact(b"A")


def metrics(blocks,raw):
    offset=0
    samples=[]
    for tag,head,tail in blocks:
        need(raw[offset:offset+len(head)]==head,"execution or observation "+tag+" at "+str(offset))
        offset+=len(head)
        if tag:
            elapsed=int.from_bytes(raw[offset:offset+8],"little")
            need(0<elapsed<20_000_000_000,"positive invocation time "+tag)
            samples.append([tag,elapsed])
            offset+=8
            need(raw[offset:offset+len(tail)]==tail,"native response "+tag)
            offset+=len(tail)
    need(offset==len(raw),"exact observation stream")
    return dict(samples=samples,bytes=offset,digest=pin(raw))


def render(blocks,record):
    data=bytearray()
    measures=iter(record["samples"])
    for tag,head,tail in blocks:
        data.extend(head)
        if tag:
            name,ticks=next(measures)
            need(name==tag,"ordered time records")
            data.extend(pack("<Q",ticks)+tail)
    need(next(measures,None) is None and metrics(blocks,data)==record,"exact replay")
    return data


def blocks(s):
    s.stage.compiler=s.images["stage3"][1]
    return list(segments(s.stage))


def verify(s,raw):
    stream=blocks(s)
    length=sum(len(a)+len(b)+(8 if label else 0) for label,a,b in stream)
    s.recovery=metrics(stream,raw[-length:])
    return prior.verify(s,raw[:-length])


def report(s,files,clocks,exports):
    return dict(prior.report(s,files,clocks,exports),recovery=s.recovery)


def rebuild(s,doc,products):
    return prior.rebuild(s,doc,products)+render(blocks(s),doc["recovery"])


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)
