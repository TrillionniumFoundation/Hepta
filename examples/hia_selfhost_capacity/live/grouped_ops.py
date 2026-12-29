"""Run six word operations on uneven record partitions and renamed bindings."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from grouped import build, transform, digest, encode, need, EDITOR
from cases import function, row, unpack, op
from runs import link, samples, execute_program
from inline import WORDS, PURE

OPS = ("bit.and","bit.xor","int.sub.wrap","bit.or","int.mul.wrap","int.add.wrap")
PARTS = ((9,), (1,7), (5,1,3), (1,64,3,55,1), (7,3,18,13,6,41,17,55),
         (64,59,61,62,63,58,57,60))


def make(parts, typ, phase):
    records, params, unpacked, packed, slots, args = [], [], [], [], [], []
    prep = [op("bit.xor",["x","y"],"state",typ)]
    for i,w in enumerate(parts):
        record,formal,actual = "Record"+str(i), "bundle"+str(i), "local"+str(i)
        fields = [row("field"+str(k),typ) for k in range(w)]
        records.append(dict(name=record,kind="record",params=[],fields=fields))
        params.append(row(formal,record))
        names = ["word"+str(i)+"_"+str(w-j) for j in range(w)]
        unpacked.append(unpack(formal,[row(n,typ) for n in names]))
        values = [["y","state","x"][(i+j)%3] for j in range(w)]
        packed.append(op("record.make",values,actual,record))
        slots += names
        args.append(actual)
    acc = slots[0]
    for j,name in enumerate(slots[1:]):
        dst = "mid"+str(j)
        inputs = [name,acc] if j%2 else [acc,name]
        unpacked.append(op(OPS[(phase+j)%6],inputs,dst,typ))
        acc = dst
    helper = function("fold_fields",params,unpacked,acc,typ)
    calls = prep+packed+[op("call",args,"reduced",typ,function="fold_fields"),
                         op("int.sub.wrap",["state","reduced"],"done",typ)]
    caller = function("reduce_inputs",[row("x",typ),row("y",typ)],calls,"done",typ)
    return encode(dict(module="record_operations",types=records,functions=[helper,caller],
                       schema="hepta.hia.composite.v4"))


def oracle(parts,phase,mask,x,y):
    fields = [(y,x^y,x)[(i+j)%3] for i,count in enumerate(parts) for j in range(count)]
    acc = fields[0]
    for k,v in enumerate(fields[1:]):
        a,b = (v,acc) if k%2 else (acc,v)
        acc = (a & b,a ^ b,a-b,a | b,a*b,a+b)[(phase+k)%6] & mask
    return ((x^y)-acc)&mask


def run(compiler):
    need(PURE==set(OPS),"all six")
    rows = []
    with TemporaryDirectory() as tmp:
        ed = Path(tmp)/"editor"
        build(compiler,ed)
        for typ,bits in WORDS.items():
            for parts in PARTS:
                for phase in range(6):
                    raw = make(parts,typ,phase)
                    older,newer,_,product,rc = transform(compiler,ed,raw,"fold_fields")
                    need(rc["width"]==sum(parts) and rc["groups"]==len(parts)
                         and rc["proof"]["operations"]==sum(parts)+1,"partition")
                    results = []
                    with TemporaryDirectory() as folder:
                        fn = link(Path(folder),product,typ)
                        for x,y in samples(bits):
                            left = execute_program(older,"reduce_inputs",[x,y])
                            right = execute_program(newer,"reduce_inputs",[x,y])
                            ref = oracle(parts,phase,(1<<bits)-1,x,y)
                            need(left["status"]==right["status"]=="returned" and
                                 [fn(x,y)]==list(left["values"])==list(right["values"])==[ref],
                                 "result")
                            results.append(ref)
                    rows.append([typ,parts,phase,rc["source"],rc["target"],rc["product"],results])
    return dict(schema="hepta.hia.record-operations.v1",cases=len(rows),parts=PARTS,ops=OPS,
                generated_products=len({r[5] for r in rows}),ordered=digest(encode(rows)),
                driver=digest(Path(__file__).read_bytes()),editor=EDITOR,
                native_invocations=len(rows)*8,interpreter_invocations=len(rows)*16)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
