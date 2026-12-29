"""Complete observations for both links and direct returns in the same phone process tree."""
from pathlib import Path
from struct import pack
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from link_plan import make,old,cold,pin,need,canonical


def blocks(s):
    rows=[]
    for tag,app,text,raw,body,status,flag,plain in s.link.commands:
        raw_rc=len(body) if status==0 else 4294967295
        prefix=f"{status:03d}".encode()+raw+text+pack("<Q",raw_rc)
        suffix=pack("<Q",flag)+text+body
        if plain:
            suffix+=f"{status:03d}".encode()+body
        rows.append((tag,prefix,suffix))
    return rows


def verify(s,raw):
    rows=blocks(s)
    n=old.span(rows)
    target=raw[-n:]
    s.results=old.metrics(rows,target)
    clocks,exports=old.verify(s,raw[:-n])
    cursor=0
    for tag,head,tail in rows:
        cursor+=len(head)+len(tail)+8
        if tag.startswith("link-"):
            exports["image-"+tag[5:]]=target[cursor-65536:cursor]
        if tag.startswith("run-"):
            row=next(v for v in s.link.rows.values() if v.key==tag[4:])
            result=target[cursor-len(row.answer):cursor]
            need(result==row.answer,"scalar vector "+row.name)
            exports["vector-"+row.key]=result
    need(len(exports)==37,"all tool, object, image and vector bytes")
    return clocks,exports


def report(s,files,clocks,exports):
    return dict(old.report(s,files,clocks,exports),link=s.results)


def rebuild(s,doc):
    return old.rebuild(s,doc)+old.render(blocks(s),doc["link"])


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)
