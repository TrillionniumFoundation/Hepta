"""Fixed programs only. Compare checked outputs to the original and both interpreters."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import ctypes
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prune import (build, transform, prove, need, digest, encode, verify_program, order, pressure,
                   TOOLS, UPDATED)
from pressure_runs import (op, closed, rotating, fanout, refusal, loaded, body, vectors,
                           execute_program, WORDS)


def returned(raw,result):
    data = json.loads(raw)
    b = data["functions"][0]["blocks"][0]
    b["term"]["values"] = [result]
    return encode(data)


def short(typ):
    return closed([op("int.add.wrap",["arg0","arg1"],"x",typ),
                   op("bit.xor",["x","x"],"ignored",typ),
                   op("int.mul.wrap",["x","arg1"],"z",typ)],2,"z",typ)


def controls(compiler,tools,word):
    raw = short(word)
    old,new,body,_,r = transform(compiler,tools,raw,0)
    need(r["proof"]["removed"]==1,"one erased")
    a = old.as_dict()
    # Both alternatives are well-typed, but neither computes the same trace.
    for changed in (body.replace(b"int.mul.wrap",b"int.sub.wrap"),returned(body,"x")):
        b = verify_program(changed).as_dict()
        refusal(lambda: prove(a,b),"different returned computation")
    # Do not silently erase even a result-irrelevant checked arithmetic node.
    obj = json.loads(raw)
    f, = obj["functions"]
    f["effects"] = ["trap"]
    f["blocks"][0]["ops"][1]["op"] = "int.add.checked"
    checked = encode(obj)
    admitted = verify_program(checked)
    from hepta.hia_program_runtime import HIAProgramTrap
    try:
        execute_program(admitted,"calculate",[(1<<WORDS[word])-1,0])
    except HIAProgramTrap as exc:
        need(exc.code=="overflow","expected overflow")
    else:
        raise ValueError("checked operation must trap")
    refusal(lambda: transform(compiler,tools,checked,0),"single pure export")
    return [word,admitted.sha256,"overflow"]


def run_case(compiler,tools,raw):
    original,candidate,wire,image,row = transform(compiler,tools,raw,65536)
    f, = original.as_dict()["functions"]
    old,prior,baseline = pressure.emit(compiler,tools,raw,65536)
    need(old.sha256==original.sha256,"ordinary graph")
    expected = body(image)
    new = row["emission"]
    word = row["word"]
    results = []
    with TemporaryDirectory() as td:
        folder = Path(td).resolve()
        (folder/"prior").mkdir()
        current = loaded(folder,image,f,word)
        previous = loaded(folder/"prior",prior,f,word)
        need(ctypes.string_at(current,len(expected))==expected,"mapped")
        for arg in vectors(len(f["params"]),word):
            value = current(*arg)
            need(previous(*arg)==value,"previous")
            for p in (original,candidate):
                answer = execute_program(p,f["name"],arg)
                need(answer["status"]=="returned" and list(answer["values"])==[value],"result")
            results.append(value)
        need(ctypes.string_at(current,len(expected))==expected,"after")
    return dict(word=word,params=len(f["params"]),source=digest(raw),product=digest(image),
                old_bytes=baseline["proof"]["text_bytes"],text=len(expected),
                old_stack=baseline["proof"].get("frame_bytes",0),frame=new["proof"].get("frame_bytes",0),
                result=digest(encode(results)),route=new["route"],prior=baseline["route"],
                **row["proof"])


def run(compiler):
    rows = []
    checked = []
    with TemporaryDirectory() as td:
        tools = Path(td)
        build(compiler,tools)
        for word in WORDS:
            checked.append(controls(compiler,tools,word))
            for n in range(1,7):
                same = rotating(n,word,n%6,12,40)
                for arg in range(n):
                    rows.append(run_case(compiler,tools,returned(same,"arg"+str(arg))))
                for label in ("v0","v16","v38"):
                    rows.append(run_case(compiler,tools,returned(same,label)))
            for width in (8,12,48,128,512):
                for i in range(3):
                    raw = fanout(word,width,130+i,i==2)
                    rows.append(run_case(compiler,tools,raw))
            rows.append(run_case(compiler,tools,short(word)))
    retained = [r for r in rows if not r["removed"]]
    need(all(r["text"]==r["old_bytes"] for r in retained),"unchanged bytes")
    need(sum(r["route"]=="projection" for r in rows)==84,"return coverage")
    return dict(schema="hepta.hia.prune-checks.v1",compiler=UPDATED,
                driver=digest(Path(__file__).read_bytes()),editor=TOOLS["prune"][2],
                projection=TOOLS["projection"][2],host=digest((HERE/"prune.py").read_bytes()),
                cases=len(rows),unchanged=len(retained),routes=Counter(r["route"] for r in rows),
                old_routes=Counter(r["prior"] for r in rows),native=8*len(rows),
                previous_calls=8*len(rows),interpreted=16*len(rows),checked_controls=checked,
                wrong_trace_refusals=8,ordered=digest(encode(rows)),
                no_longer_needs_stack=sum(bool(r["old_stack"]) and not r["frame"] for r in rows),
                totals={k:sum(r[k] for r in rows) for k in ("before","after","removed","text","old_bytes")},
                largest_reduction=max(rows,key=lambda r:r["removed"]))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
