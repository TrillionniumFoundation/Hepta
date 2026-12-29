"""Observe all relocation decisions, output images and ordered scalar vectors."""
from pathlib import Path
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rela_plan import make,prior,old,cold,pin,need,canonical,pack


def blocks(s):
    rows=[]
    for name,app,code,raw,body,status,plain in s.rela.commands:
        rc=4294967295 if status else len(body)
        begin=f"{status:03d}".encode()+raw+code+pack("<Q",rc)
        end=pack("<Q",0)+code+body*(1+int(plain))
        rows.append((name,begin,end))
    return rows


def verify(s,raw):
    entries=blocks(s)
    count=old.span(entries)
    data=raw[-count:]
    s.results_rela=old.metrics(entries,data)
    clocks,exports=prior.verify(s,raw[:-count])
    offset=0
    for (name,before,after),event in zip(entries,s.rela.commands,strict=True):
        offset+=len(before)+len(after)+8
        if name=="emit" or name.startswith(("link-","run-")):
            body=event[4]
            actual=data[offset-len(body):offset]
            need(actual==body,"delivery "+name)
            exports["rela-"+name]=actual
    need(len(exports)==60,"all retained products")
    return clocks,exports


def report(s,files,clocks,exports):
    return dict(prior.report(s,files,clocks,exports),relocation=s.results_rela)


def rebuild(s,doc):
    return prior.rebuild(s,doc)+old.render(blocks(s),doc["relocation"])


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)
