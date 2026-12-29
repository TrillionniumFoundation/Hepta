"""Exercise both sides of the checked operation limit on fixed programs."""
from pathlib import Path
import ctypes
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pressure_runs import (op, closed, emit, prepare, need, refusal, check, loaded, digest,
                           body, encode, vectors, execute_program, UPDATED)


def make(n,word,wide):
    args = ["arg0","arg1"]
    ops = []
    last = "arg0"
    def emit_step(kind,x,y):
        z = "x"+str(len(ops))
        ops.append(op(kind,[x,y],z,word))
        return z
    if wide:
        # Retain 4096 results through the first phase, then consume all.
        terms = [emit_step("int.add.wrap" if i%2 else "bit.xor",*args) for i in range(n//2)]
        last = terms[0]
        for term in terms[1:]:
            last = emit_step("int.sub.wrap",last,term)
    while len(ops)<n:
        last = emit_step("int.add.wrap",last,"arg1")
    return closed(ops,2,last,word)


def run(compiler):
    out = []
    with TemporaryDirectory() as td:
        tools = Path(td).resolve()
        for wide in (False,True):
            raw = make(8192,"u64",wide)
            over = make(8193,"u64",wide)
            need(max(len(raw),len(over))<=1<<20,"fit wire budget")
            refusal(lambda: prepare(over),"operation budget")
            program,blob,r = emit(compiler,tools,raw,65536)
            stats = r["proof"]
            depth = stats.get("frame_bytes",0)
            need(stats["operations"]==8192 and bool(depth)==wide,"profile")
            need((r["register_demand"]>=4096)==wide,"demand")
            if wide:
                refusal(lambda: check(program.as_dict(),blob,stack_limit=depth-1),
                        "defined push within budget")
                need(check(program.as_dict(),blob,stack_limit=depth)==stats,"exact")
            f, = program.as_dict()["functions"]
            expected = body(blob)
            results = []
            with TemporaryDirectory() as folder:
                native = loaded(Path(folder),blob,f,"u64")
                need(ctypes.string_at(native,len(expected))==expected,"mapped")
                for x,y in vectors(2,"u64"):
                    answer = execute_program(program,f["name"],[x,y])
                    reference = (2-2048)*(x^y)-2048*(x+y)+y if wide else x+8192*y
                    value = native(x,y)
                    need(answer["status"]=="returned" and list(answer["values"])==[value] and
                         value==reference % (1<<64),"boundary result")
                    results.append(value)
                need(ctypes.string_at(native,len(expected))==expected,"mapped after calls")
            out.append(dict(proof=r,source_bytes=len(raw),over_bytes=len(over),
                            refused_sha256=digest(over),results=digest(encode(results))))
    return dict(schema="hepta.hia.operation-limit.v1",compiler=UPDATED,
                driver=digest(Path(__file__).read_bytes()),cases=out,
                accepted_operations=8192,refused_operations=8193,native=16,interpreted=16)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
