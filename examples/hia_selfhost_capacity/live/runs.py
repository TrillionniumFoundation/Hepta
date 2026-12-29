"""Fixed generated programs only. Never loads an object from stdin."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import example
from inline import build, transform, invoke, need, digest, encode
from inline import WORDS, UPDATED, PLAN, PLAN_CORE, EDITOR
from fields import SECOND
from hepta.hia_program_runtime import execute_program

ABI = {"u8":ctypes.c_uint8,"u32":ctypes.c_uint32,
       "u64":ctypes.c_uint64,"usize":ctypes.c_size_t}


def oracle(n,bits,x,y,sites,distinct):
    mask = (1<<bits)-1
    args = [x if i%3==1 else y for i in range(n)]
    if distinct:
        args = [x]+[(y+j*x)&mask for j in range(n-1)]
    total = 0
    for i in range(sites):
        values = args[::-1] if i%2 else args
        result = values[0]
        for j,v in enumerate(values[1:],1):
            if j%3==0:
                result += v
            elif j%3==1:
                result -= v
            else:
                result ^= v
            result &= mask
        total = (total+result)&mask
    return total


def link(td,blob,typ):
    obj = td/"generated.o"
    lib = td/"generated.so"
    obj.write_bytes(blob)
    subprocess.run(["/usr/bin/ld","-shared","-z","now","-z","noexecstack","-o",lib,obj],
                   cwd=td,env={"PATH":"/usr/bin:/bin"},check=True,timeout=20)
    binding = ctypes.CDLL(str(lib))
    need(not hasattr(binding,"combine"), "helper visibility")
    leaf = binding.reduce_inputs
    leaf.argtypes = [ABI[typ],ABI[typ]]
    leaf.restype = ABI[typ]
    return leaf


def samples(bits):
    mask = (1<<bits)-1
    return [(0,0),(0,mask),(mask,0),(1,mask),(mask,1),
            (mask>>1,(mask>>1)+1),(0x43213456789abcdef&mask,0x21436587abcdef&mask),
            (3,5)]


def check(compiler,editor,n,typ,grouped,sites=1,distinct=False):
    raw = example(n,typ,grouped,sites,distinct)
    code,base = invoke(compiler,(SECOND if grouped else b"")+raw)
    need(code==(2 if n>16 else 0),"direct boundary")
    original,target,body,image,row = transform(compiler,editor,raw,"combine")
    need(row["arity"]==n and row["sites"]==sites and
         row["proof"]["operations"]==(n-1)*sites+sites-1+(n-2 if distinct else 0),
         "complete trace")
    bits = WORDS[typ]
    results = []
    with TemporaryDirectory() as tmp:
        run = link(Path(tmp),image,typ)
        for x,y in samples(bits):
            ref = oracle(n,bits,x,y,sites,distinct)
            before = execute_program(original,"reduce_inputs",[x,y])
            after = execute_program(target,"reduce_inputs",[x,y])
            got = run(x,y)
            need(got==ref and before["status"]==after["status"]=="returned" and
                 list(before["values"])==list(after["values"])==[ref],"execution mismatch")
            results.append(ref)
    return [n,typ,grouped,sites,distinct,code,digest(base),row["source"],row["core"],
            row["wire"],row["target"],row["proof"]["trace"],row["product"],digest(encode(results))]


def run(compiler,smoke):
    records = {}
    rows = []
    with TemporaryDirectory() as tmp:
        editor = Path(tmp)/"inliner"
        build(compiler,editor)
        for typ in WORDS:
            part = []
            primitive = [2,16,17,64,123,124,256,512] if smoke else range(2,513)
            composite = [2,16,17,64,65,123] if smoke else range(2,124)
            for n in primitive:
                part.append(check(compiler,editor,n,typ,False))
            for n in composite:
                part.append(check(compiler,editor,n,typ,True))
            for width,sites in ((17,26),(64,8),(256,4),(512,2)):
                part.append(check(compiler,editor,width,typ,False,sites,True))
            records[typ] = dict(cases=len(part),digest=digest(encode(part)),
                                newly_emitted=sum(r[5]!=0 for r in part),last=part[-1])
            rows.extend(part)
        need(digest(compiler.read_bytes())==UPDATED and digest(editor.read_bytes())==EDITOR,
             "identity after use")
    return dict(schema="hepta.hia.inline-runs.v1",editor=EDITOR,compiler=UPDATED,plan=PLAN,
                core=PLAN_CORE,smoke=smoke,cases=len(rows),by_type=records,
                new_objects=sum(r[5]!=0 for r in rows),unique_objects=len({r[-2] for r in rows}),
                native_calls=8*len(rows),interpreter_calls=16*len(rows),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("cases.py","inline.py","certificate.py","runs.py")},
                hardware="Linux x86-64 SysV",deployed=False)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--smoke",action="store_true")
    opts = cli.parse_args()
    print(json.dumps(run(opts.compiler.resolve(strict=True),opts.smoke),sort_keys=True,indent=2))
