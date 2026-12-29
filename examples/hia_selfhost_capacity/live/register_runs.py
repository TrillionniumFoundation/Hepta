"""Local execution of fixed register-backend tests. No external program input."""
import ctypes
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from registers import build, emit, prepare, digest, need, encode, invoke, IMAGE, UPDATED
from inline import PURE, WORDS, independent, verify_program, order
from cases import op, function, row, example
from machine import check, ALLOWED
from runs import ABI, execute_program, samples


def closed(ops, n, last, typ):
    args = [row("arg"+str(i),typ) for i in range(n)]
    fn = function("calculate",args,ops,last,typ)
    return encode(dict(schema="hepta.hia.program.v8",module="ops",exports=["calculate"],
                       functions=[fn]))


def rotating(n, typ, first, window, length):
    names = ["arg"+str(i) for i in range(n)]
    kinds = sorted(PURE)
    steps = []
    for i in range(length):
        a,b = names[0],names[(i+1)%len(names)]
        label = "v"+str(i)
        steps.append(op(kinds[(first+i)%len(kinds)],[a,b],label,typ))
        names.append(label)
        if len(names)>window:
            names.pop(0)
    index = 0
    while len(names)>1:
        label = "end"+str(index)
        steps.append(op("int.sub.wrap",names[:2],label,typ))
        names = [label]+names[2:]
        index += 1
    return closed(steps,n,names[0],typ)


def vectors(arity,word):
    bits = WORDS[word]
    mask = (1<<bits)-1
    for a,b in samples(bits):
        yield ([a,b]+[((a+257)*(i+3)^b)&mask for i in range(arity-2)])[:arity]


def loaded(folder,blob,fn,typ):
    obj = folder/"input.o"
    lib = folder/"result.so"
    obj.write_bytes(blob)
    subprocess.run(["/usr/bin/ld","-shared","-z","now","-z","noexecstack","-o",lib,obj],
                   check=True,capture_output=True,cwd=folder,env={"PATH":""},timeout=40)
    sym = getattr(ctypes.CDLL(str(lib)),fn["name"])
    sym.argtypes = [ABI[typ]]*len(fn["params"])
    sym.restype = ABI[typ]
    return sym


def body(blob):
    sh, = unpack_from("<Q",blob,40)
    size, = unpack_from("<Q",blob,sh+64+32)
    return blob[64:64+size]


def test(compiler,emitter,raw):
    original,image,report = emit(emitter,raw)
    f, = original.as_dict()["functions"]
    word = report["word"]
    expected = body(image)
    size = report["proof"]["text_bytes"]
    need(size==len(expected),"text size")
    previous,old = invoke(compiler,order(original.as_dict()))
    need(previous in (0,2),"prior command")
    refs = []
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        primary = loaded(root,image,f,word)
        need(ctypes.string_at(primary,size)==expected,"text after linking")
        alt = None
        if previous==0:
            (root/"other").mkdir()
            alt = loaded(root/"other",old,f,word)
        for args in vectors(len(f["params"]),word):
            observed = execute_program(original,f["name"],args)
            value = primary(*args)
            need(observed["status"]=="returned" and list(observed["values"])==[value],"result")
            if alt is not None:
                need(alt(*args)==value,"previous result")
            refs.append(value)
        need(ctypes.string_at(primary,size)==expected,"unchanged after calls")
    return dict(word=word,params=len(f["params"]),old_status=previous,
                old_text_bytes=len(body(old)) if old else None,source=digest(raw),
                object=digest(image),results=digest(encode(refs)),**report["proof"])

def run(compiler):
    rows = []
    pressure = []
    with TemporaryDirectory() as td:
        emitter = Path(td)/"emitter"
        build(compiler,emitter)
        for word in WORDS:
            for arity in range(1,7):
                for start in range(6):
                    window = 9 if arity==6 else arity+2
                    raw = rotating(arity,word,start,window,32+start)
                    rows.append(test(compiler,emitter,raw))
            # The first nine values must survive until the final
            # reduction. A tenth needs storage beyond this register pool.
            full = rotating(6,word,0,10,11)
            program,_,ordered = prepare(full)
            rc,unused = invoke(emitter,ordered)
            need(rc==2 and not unused,"register pressure")
            prev,obj = invoke(compiler,ordered)
            need(not prev and obj,"ordinary fallback")
            pressure.append([word,program.sha256,digest(obj)])
            for width,repeat in ((17,1),(124,1),(512,1),(512,2),(512,8),(256,16)):
                pair = verify_program(example(width,word,False,repeat)).as_dict()
                raw = order(independent(pair))
                rows.append(test(compiler,emitter,raw))
        need(digest(compiler.read_bytes())==UPDATED and digest(emitter.read_bytes())==IMAGE,
             "tool identity")
    common = [r for r in rows if r["old_status"]==0]
    need(set().union(*(set(r["registers"]) for r in rows))==ALLOWED,"register coverage")
    return dict(schema="hepta.hia.register-runs.v1",rows=len(rows),pressure=pressure,
                driver=digest(Path(__file__).read_bytes()),compiler=UPDATED,emitter=IMAGE,
                ordered=digest(encode(rows)),native=8*len(rows),interpreter=8*len(rows),
                old_invocations=8*len(common),old_admitted=len(common),
                common_text_bytes=sum(r["text_bytes"] for r in common),
                common_previous_text_bytes=sum(r["old_text_bytes"] for r in common),
                operations=sum(r["operations"] for r in rows),
                copies=sum(r["moves"] for r in rows),
                distinct_objects=len({r["object"] for r in rows}),
                wide=[r for r in rows if r["operations"]>=100],loaded_text_checked=True)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
