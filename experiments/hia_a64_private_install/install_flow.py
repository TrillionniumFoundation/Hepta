"""Verify each installed invocation, observed inventory, transition and post-restart result."""
from pathlib import Path
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from install_plan import make,prior,old,cold,pin,need,canonical,pack


def blocks(s,host=False):
    state=s.install
    def exact(data):
        return "",data,b""
    def call(tag,code,request,result,plain=False):
        return tag,request+code+pack("<Q",len(result)),pack("<Q",0)+code+result*(2 if plain else 1)
    if not host:
        yield call("build-i-policy",s.images["stage3"][1],b"",state.image[0])
    for tag,frame,action,mode,status,*_ in state.events:
        if host:
            yield exact(frame+action.encode())
        else:
            yield call(tag,state.image[1],frame,action.encode())
        if action.startswith("X"):
            yield exact((action[1]+mode).encode())
            if not host:
                for label,app,code,request,answer in state.calls[action[1],mode]:
                    if app:
                        yield call(tag+"-"+label,code,request,answer,True)
                    else:
                        for name,a,b in old.calls(s):
                            yield tag+"-"+name,a,b
        yield exact(f"{status:03d}".encode())


def verify(s,raw):
    stream=list(blocks(s))
    size=old.span(stream)
    tail=raw[-size:]
    s.install.obs=old.metrics(stream,tail)
    clocks,exports=prior.verify(s,raw[:-size])
    end=0
    for name,a,b in stream:
        end+=len(a)+len(b)+(8 if name else 0)
        if name.startswith(("run-A-run-","run-B-run-","run-restored-run-")):
            key=name[-1]
            reference=exports["vector-"+key]
            data=tail[end-len(reference):end]
            need(data==reference,"installed vector "+name)
            exports["slot-"+name]=data
        elif name.endswith("-self"):
            image=s.images["stage3"][0]
            data=tail[end-len(image):end]
            need(data==image,"reproduced installed compiler")
            exports["slot-"+name]=data
    need(end==size and len(exports)==96,"all installed results")
    return clocks,exports


def report(s,files,clocks,exports):
    return dict(prior.report(s,files,clocks,exports),installation=s.install.obs)


def rebuild(s,doc):
    return prior.rebuild(s,doc)+old.render(list(blocks(s)),doc["installation"])


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)
