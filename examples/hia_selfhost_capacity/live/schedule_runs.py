"""Exercise only the fixed scheduling corpus, comparing both objects and both interpreters."""
from collections import Counter
import ctypes
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from schedule import (pressure, invoke, transform, prove, expected, build, packet, digest,
                      encode, need, verify_program, order, trace, registers, EDITOR, UPDATED)
from pressure_runs import (op, closed, fanout, refusal, loaded, body, vectors,
                           execute_program, WORDS)
from register_runs import PURE


def reductions(word,n):
    """Compute every leaf, then reduce left to right. All operations contribute."""
    kinds = sorted(PURE)
    args = ["arg0","arg1"]
    ops = [op(kinds[i%6],args if i%3 else args[::-1],"v"+str(i),word) for i in range(n)]
    use_now = [0]
    result = "v0"
    for i in range(1,n):
        label = "reduce"+str(i)
        use_now.extend([i,len(ops)])
        ops.append(op("int.sub.wrap" if i==1 else kinds[(i+2)%6],[result,"v"+str(i)],label,word))
        result = label
    return closed(ops,2,result,word),use_now


def arbitrary(raw,seed):
    rng = random.Random(seed)
    _,nodes,_ = trace(verify_program(raw).as_dict())
    seen = set()
    rest = set(range(len(nodes)))
    ids = []
    while rest:
        choices = sorted(i for i in rest if all(x<0 or x in seen for x in nodes[i][2:]))
        i = rng.choice(choices)
        rest.remove(i)
        seen.add(i)
        ids.append(i)
    return ids


def inverse(ids):
    out = [None]*len(ids)
    for i,j in enumerate(ids):
        out[j] = i
    return out


def controls(compiler,tools,word):
    raw,ids = reductions(word,16)
    p,_,wire = registers.prepare(raw)
    obj = p.as_dict()
    cases = [ids[:-1],ids+[len(ids)],ids[:-1]+[ids[0]],ids[:-1]+[2**64-1],
             ids[:1]+[ids[2],ids[1]]+ids[3:],ids[1:]+ids[:1]]
    for i,bad in enumerate(cases):
        refusal(lambda: expected(obj,bad),"permutation" if i<4 else "dependency")
        rc,out = invoke(tools/"schedule",packet(bad,wire))
        need(rc==2 and out==b"","native plan refusal")
    for v in (True,False,1.0,"1",-1):
        refusal(lambda: expected(obj,[ids[0],v]+ids[2:]),"permutation")
    candidate = expected(obj,ids)
    for change in ("order","op","return"):
        bad = json.loads(encode(candidate))
        b = bad["functions"][0]["blocks"][0]
        if change=="order":
            b["ops"][2]["args"].reverse()
        elif change=="op":
            b["ops"][2]["op"] = "bit.xor"
        else:
            b["term"]["values"] = ["arg1"]
        readback = verify_program(encode(bad)).as_dict()
        refusal(lambda: prove(obj,readback,ids),"different scheduled computation")
    refusal(lambda: transform(compiler,tools,raw,list(range(len(ids))),0),
            "register pressure, no stack permitted")
    # An effect or trap changes the reorderability of an otherwise well-formed graph.
    unsafe = json.loads(raw)
    f = unsafe["functions"][0]
    f["effects"] = ["trap"]
    f["blocks"][0]["ops"][0]["op"] = "int.add.checked"
    checked = encode(unsafe)
    verify_program(checked)
    refusal(lambda: transform(compiler,tools,checked,ids,65536),"single pure export")
    return dict(native=len(cases),host=len(cases)+5,graph=3,stack=1,trap=1)


def case(compiler,tools,raw,ids,kind):
    limit = 0 if kind=="interleaved" else 65536
    original,candidate,out,image,row = transform(compiler,tools,raw,ids,limit)
    value = original.as_dict()
    fn, = value["functions"]
    restored = expected(candidate.as_dict(),inverse(ids))
    need(restored==value,"inverse")
    check,prior,baseline = pressure.emit(compiler,tools,raw,65536)
    need(check.sha256==original.sha256 and baseline["proof"]["trace"]==row["proof"]["original"],
         "baseline graph")
    old = body(prior)
    new = body(image)
    product = row["emission"]
    word = row["word"]
    results = []
    with TemporaryDirectory() as td:
        folder = Path(td).resolve()
        (folder/"prior").mkdir()
        a = loaded(folder/"prior",prior,fn,word)
        b = loaded(folder,image,fn,word)
        for phase in ("before","after"):
            need(ctypes.string_at(a,len(old))==old and ctypes.string_at(b,len(new))==new,phase)
            if phase=="before":
                for args in vectors(len(fn["params"]),word):
                    expected_value = a(*args)
                    need(b(*args)==expected_value,"object result")
                    for p in (original,candidate):
                        r = execute_program(p,fn["name"],args)
                        need(r["status"]=="returned" and list(r["values"])==[expected_value],"model")
                    results.append(expected_value)
    def profile(entry):
        return (entry["register_demand"],entry["proof"].get("frame_bytes",0),
                entry["proof"]["text_bytes"])
    need(len(results)==8,"vectors")
    return dict(word=word,kind=kind,n=len(ids),moved=row["proof"]["moved"],
                source=digest(raw),plan=row["proof"]["schedule"],candidate=digest(out),
                prior=digest(prior),product=digest(image),results=digest(encode(results)),
                before=profile(baseline),after=profile(product))


def run(compiler):
    rows,controls_run = [],Counter()
    with TemporaryDirectory() as td:
        tools = Path(td)
        build(compiler,tools)
        for word in WORDS:
            controls_run.update(controls(compiler,tools,word))
            for n in (2,3,7,8,9,10,16,32,64,128,256):
                raw,ids = reductions(word,n)
                rows.append(case(compiler,tools,raw,ids,"interleaved"))
                obj = expected(json.loads(raw),ids)
                rows.append(case(compiler,tools,order(obj),inverse(ids),"batched"))
                a,b = rows[-2:]
                need(a["before"]==b["after"] and b["before"]==a["after"] and
                     a["product"]==b["prior"] and a["prior"]==b["product"],"involution")
            for i in range(24):
                raw = fanout(word,3+i*2,1037+i,i%4==0)
                rows.append(case(compiler,tools,raw,arbitrary(raw,2209+i),"mixed"))
    stats = {}
    for name in ("interleaved","batched","mixed"):
        group = [r for r in rows if r["kind"]==name]
        stats[name] = dict(programs=len(group),improved=sum(r["after"][2]<r["before"][2] for r in group),
                           regains=sum(r["before"][1]>0==r["after"][1] for r in group),
                           grows=sum(r["after"][2]>r["before"][2] for r in group),
                           before=[sum(r["before"][k] for r in group) for k in range(3)],
                           after=[sum(r["after"][k] for r in group) for k in range(3)])
    return dict(schema="hepta.hia.scheduled-object.runs.v1",compiler=UPDATED,editor=EDITOR,
                controls=controls_run,programs=len(rows),machine_calls=16*len(rows),
                interpreter_calls=16*len(rows),stats=stats,rows_sha256=digest(encode(rows)),
                largest_pair=rows[20:22])


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
