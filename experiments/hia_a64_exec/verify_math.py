"""Offline consistency checks and full source replay for the arithmetic supplement."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from struct import pack
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_math
import verify_cli as cli
import cli_seed as cold
from cli_seed import need,canonical,pin
from run_math import cli_flow

PATHS = "249b54902e24e041e3c184a9628cc335a5d91ab9f3a1cc224f565875773f2c55"
TASKS = "1c35be9bf728d388bc8f931efdea8022952663d20b12e03774073a25ffba2d80"
DOC = "f2ebd38ac9c7f217cebd1246a2f9aa6f05966fa504fe72fc58ed4f0198ec558e"
REPEAT = "bc5e8996092c4dc05fe3df672e88065f1a34eabfe54206892d68b198826e6789"
COMMON = "5c82da68cd050e2ea9144921e811a0df6bae47ffc684e98a156077e58c679471"


def paths(source):
    d = cli.load(HERE/"opcodes.json",PATHS)
    need(d["source_sha256"]==pin((HERE/"opcodes.py").read_bytes()) and d["tasks_sha256"]==source,
         "instrument and physical case identities")
    count = Counter()
    entries = d["reference"]
    for summary in entries.values():
        need(0<summary["entered"]<=summary["blocks"] and summary["steps"]==sum(summary["paths"].values()),
             "operator and block counts")
        count.update(summary["paths"])
    gaps = {"int.div.checked","int.rem.checked"}
    need(len(entries)==10 and sum(x["calls"] for x in entries.values())==145 and
         len(d["profile"])==31 and set(d["profile"])==set(d["roles62"]) and
         len(count)==29 and d["counts"]==count and set(count)==set(d["subjects10"]) and
         d["uncovered"]==d["unvisited_roles"]==sorted(gaps) and set(d["profile"])-set(count)==gaps and
         d["steps"]==sum(count.values())==492180232,"reference reachability")


def common(data):
    d = deepcopy(data)
    del d["device"]["elapsed_ns"],d["device"]["stdout_sha256"]
    del d["suite"]["elapsed_ns"],d["suite"]["stream_sha256"]
    for row in d["generations"]:
        del row["observed"],row["elapsed_ns"]
    for pair in d["samples"]:
        pair[0] = 0
    return pin(canonical(d))


def validate(d):
    need(d["schema"]==run_math.SCHEMA and d["sources"]==run_math.sources() and
         pin(canonical(d["rows"]))==TASKS and d["suite"]["controls"]=={"badseed":91,"badchild":92},
         "arithmetic custody")
    co = d["device"]
    need(co["cleanup_confirmed"] is True and co["pin_rechecked"] is True and
         co["sources"]==cli.inputs() and cli.digest(co["stdout_sha256"]) and
         0<co["elapsed_ns"]<240000000000 and cli.digest(d["suite"]["stream_sha256"]) and
         [g["generation"] for g in d["generations"]]==[1,2,3] and all(
             g["product"]==cold.IMAGE and 0<g["elapsed_ns"]<20000000000 and cli.digest(g["observed"])
             for g in d["generations"]),"clean math boot")
    need(len(d["samples"])==len(d["rows"])==32 and len(d["subjects"])==8,"eight compiled variants")
    size = 0
    total = 0
    for i,(row,pair) in enumerate(zip(d["rows"],d["samples"],strict=True)):
        name,key,n,identity,cap,status,rc,length,digest,plain = row
        ns,flag = pair
        text = 272888 if key=="stage3" else d["subjects"][key][3]
        size += 7+text
        if status==86:
            need(ns==flag==rc==length==plain==0 and digest==pin(b""),"guard has no post-call payload")
        else:
            need(status==0 and plain==1 and 0<ns<20000000000 and flag in (0,1) and rc==length,
                 "normal math response")
            size += text+24+length
            if key=="stage3":
                subject = d["subjects"][name]
                need(subject[:2]==[n,identity] and subject[-2:]==[length,digest],"build identity")
            else:
                ty,op = key.split("-")
                k = d["pairs"][ty][int(op=="rem")][0]
                need(n==length==16*k and k==(65280 if ty=="u8" else 8432),"pair coverage")
                total += k
    need(total==181152 and size==d["suite"]["stream_bytes"] and
         sum(k[0] for k in d["samples"])<d["suite"]["elapsed_ns"]<1200000000000 and
         common(d)==COMMON,"all arithmetic observations")


def fresh(a,b):
    need(b["device"]["stdout_sha256"]!=a["device"]["stdout_sha256"] and
         b["suite"]["stream_sha256"]!=a["suite"]["stream_sha256"] and
         sum(x[0]!=y[0] for x,y in zip(a["samples"],b["samples"],strict=True))>=12,"fresh arithmetic trial")


def retained(source,extra=None):
    paths(source)
    result = [cli.load(HERE/"math.json",DOC),cli.load(HERE/"math2.json",REPEAT)]
    if extra:
        result.append(cli.load(extra.resolve()))
    for i,item in enumerate(result):
        validate(item)
        for prev in result[:i]:
            fresh(prev,item)
    return result


def rebuild(root,docs):
    sys.path.insert(0,str(root))
    from arithmetic import Schedule
    s = Schedule()
    image,text = s.images["stage3"]
    files,_ = cli_flow.recipe(s)
    for d in docs:
        data = cold.HEADER+b"".join(text+pack("<3Q",len(image),g["elapsed_ns"],0)+text+image
                                  for g in d["generations"])+image
        need(cold.parse(data)==(image,d["generations"]) and pin(data)==d["device"]["stdout_sha256"],
             "arithmetic compiler stream")
        need(all(d[k]==v for k,v in run_math.report(s,files,d["samples"],{}).items()),"arithmetic inputs")
        raw = b"".join(run_math.observation(i,row,s.images[row[1]][1],s.expected[row[0]],*d["samples"][i])
                       for i,row in enumerate(s.rows))
        need(pin(raw)==d["suite"]["stream_sha256"] and run_math.verify(s,raw)==(d["samples"],{}),
             "complete arithmetic stream")
    print("PASS checked 181152 paired arithmetic evaluations and 16 guard exits")
