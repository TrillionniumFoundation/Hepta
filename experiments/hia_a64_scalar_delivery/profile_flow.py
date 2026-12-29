"""Record controller inputs, decisions, machine text, stdout, statuses and exact publications."""
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from profile_plan import make,previous,cold,need,pin,canonical,events
from recovery_flow import metrics,render


def blocks(s,host=False,steps=None):
    rows=[]
    images={**s.images,**s.q.images}
    for tag,key,raw,body in s.q.steps if steps is None else steps:
        if not tag:
            rows.append(("",body,b""))
            continue
        if host:
            rows.append(("",b"000"+raw+body,b""))
        else:
            text=images[key][1]
            rows.append((tag,b"000"+raw+text+pack("<Q",len(body)),pack("<Q",0)+text+body))
    return rows


def verify(s,raw):
    rows=blocks(s)
    n=sum(len(head)+len(tail)+(8 if tag else 0) for tag,head,tail in rows)
    s.profile=metrics(rows,raw[-n:])
    actual=raw[-n:]
    cursor=0
    delivered={}
    for tag,head,tail in rows:
        if tag.startswith("deliver-") and tag.endswith("-terminal"):
            label=tag.split("-")[1]
            offset=cursor+len(head)+len(tail)+8
            image=s.q.rows[label][3]
            value=actual[offset:offset+len(image)]
            need(value==image and value.startswith(b"\x7fELF"),"actual job delivery "+label)
            delivered[label]=value
        cursor+=len(head)+len(tail)+(8 if tag else 0)
    need(set(delivered)==set(s.q.rows),"all four products")
    s.published=delivered
    return previous.verify(s,raw[:-n])


def report(s,files,clocks,exports):
    return dict(previous.report(s,files,clocks,exports),profile=s.profile,
                published={k:[len(raw),pin(raw)] for k,raw in s.published.items()})


def rebuild(s,doc,products):
    return previous.rebuild(s,doc,products)+render(blocks(s),doc["profile"])


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)
