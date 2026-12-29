"""Only link and call fixed, checked cases. Never execute a caller-supplied object."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import ctypes
import json
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pressure import (build, emit, prepare, invoke, check, need, encode, digest,
                      IMAGE, UPDATED, registers)
from register_runs import (WORDS, PURE, op, rotating, closed, loaded, body, vectors,
                           execute_program)


def fanout(word, width, seed, earlier):
    # Keep one complete level live before any reductions and permute
    # operands. Some values are needed more than once.
    rng = random.Random(seed)
    kinds = sorted(PURE)
    operations = []
    args = ["arg"+str(i) for i in range(6)]
    def step(a,b):
        result = "s"+str(len(operations))
        operations.append(op(rng.choice(kinds),[a,b],result,word))
        return result
    values = [step(rng.choice(args),rng.choice(args)) for _ in range(width)]
    named = values[-1]
    while len(values)>1:
        rng.shuffle(values)
        new = []
        for a,b in zip(values[::2],values[1::2]):
            dest = step(a,b)
            if rng.randrange(7)==0:
                dest = step(b,dest)
            new.append(dest)
        values = new+(values[-1:] if len(values)%2 else [])
    return closed(operations,6,named if earlier else values[0],word)


def refusal(fn, expected):
    try:
        fn()
    except ValueError as e:
        need(str(e)==expected, "different refusal: "+str(e))
    else:
        raise ValueError("required refusal: "+expected)


def case(compiler,tools,raw):
    program,image,receipt = emit(compiler,tools,raw,65536)
    f, = program.as_dict()["functions"]
    word = receipt["word"]
    evidence = receipt["proof"]
    size = evidence.get("frame_bytes",0)
    need(size%8==0 and size<=8*evidence["operations"],"bounded spills")
    _,_,wire = prepare(raw)
    status,standard = invoke(tools/"register",wire)
    if size:
        need(status==2 and not standard,"independent pressure boundary")
        refusal(lambda: check(program.as_dict(),image), "register operands")
        refusal(lambda: check(program.as_dict(),image,stack_limit=size-1),
                "defined push within budget")
        refusal(lambda: emit(compiler,tools,raw,0),"register pressure, no stack permitted")
        exact = check(program.as_dict(),image,stack_limit=size)
        need(exact==evidence,"tight stack")
    else:
        need(not status and standard==image,"register route")
    base,prior = invoke(compiler,wire)
    need(base in (0,2),"ordinary backend")
    expected = body(image)
    results = []
    with TemporaryDirectory() as td:
        root = Path(td).resolve()
        native = loaded(root,image,f,word)
        need(ctypes.string_at(native,len(expected))==expected,"linked text")
        if not base:
            (root/"baseline").mkdir()
            reference = loaded(root/"baseline",prior,f,word)
        for args in vectors(len(f["params"]),word):
            answer = execute_program(program,f["name"],args)
            value = native(*args)
            need(answer["status"]=="returned" and list(answer["values"])==[value],"interpreter")
            if not base:
                need(reference(*args)==value,"ordinary result")
            results.append(value)
        need(ctypes.string_at(native,len(expected))==expected,"text after calls")
    return dict(word=word,operations=evidence["operations"],demand=receipt["register_demand"],
                frame=size,loads=evidence.get("loads",0),stores=evidence.get("stores",0),
                route=receipt["route"],object=digest(image),source=digest(raw),
                results=digest(encode(results)),text=len(expected),baseline=len(body(prior)) if prior else 0)


def command(compiler):
    data = rotating(6,"u64",0,10,11)
    rows = []
    for limit in (0,23,24,65536):
        r = subprocess.run([sys.executable,"-IB",HERE/"pressure.py",compiler,"--format","object",
                            "--max-stack",str(limit)],input=data,capture_output=True,timeout=200)
        if limit<24:
            need(r.returncode==2 and not r.stdout and r.stderr,"declined smaller budget")
        else:
            need(not r.returncode and not r.stderr,"enough budget")
            program,_,_ = prepare(data)
            stats = check(program.as_dict(),r.stdout,stack_limit=limit)
            need(stats["frame_bytes"]==24,"CLI exact frame")
        rows.append([limit,r.returncode,digest(r.stdout)])
    need(rows[2][2]==rows[3][2],"same product")
    return rows


def run(compiler):
    records = []
    with TemporaryDirectory() as td:
        tools = Path(td).resolve()
        registers.build(compiler,tools/"register")
        build(compiler,tools/"spill")
        for word in WORDS:
            for width in (7,8,9,10,11,12,16,24,48,64,128,512):
                for first in range(3):
                    records.append(case(compiler,tools,rotating(6,word,first,width,width+11+first)))
            for width in (6,8,12,35,100,256,512):
                for repeat in range(4):
                    raw = fanout(word,width,74+repeat,repeat==3)
                    records.append(case(compiler,tools,raw))
        need(digest((tools/"spill").read_bytes())==IMAGE and
             digest((tools/"register").read_bytes())==registers.IMAGE,"tool recheck")
    common = [r for r in records if r["baseline"]]
    return dict(schema="hepta.hia.pressure-runs.v1",compiler=UPDATED,emitter=IMAGE,
                driver=digest(Path(__file__).read_bytes()),checker=digest((HERE/"machine.py").read_bytes()),
                policy=digest((HERE/"pressure.py").read_bytes()),commands=command(compiler),
                ordered=digest(encode(records)),cases=len(records),routes=Counter(r["route"] for r in records),
                native=8*len(records),interpreted=8*len(records),ordinary=8*len(common),
                max_required=max(r["demand"] for r in records),max_frame=max(r["frame"] for r in records),
                min_frame=min(r["frame"] for r in records if r["frame"]),
                common_text=sum(r["text"] for r in common),ordinary_text=sum(r["baseline"] for r in common),
                common=len(common),loads=sum(r["loads"] for r in records),
                stores=sum(r["stores"] for r in records),pushes=sum(r["frame"]//8 for r in records),
                operations=sum(r["operations"] for r in records),loaded_text_checked=True,
                distinct_objects=len({r["object"] for r in records}),
                largest=max(records,key=lambda r:r["frame"]))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
