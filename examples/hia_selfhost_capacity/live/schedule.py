"""Reorder total v8 operations according to an explicit agent proposal."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import registers
import pressure
from registers import need, digest, invoke, encode, order, assemble_program, verify_program, UPDATED, LIMIT
from certificate import trace


def source():
    emitter = registers.source()
    helpers = (HERE/"share.hepta").read_bytes()
    need(digest(emitter)==registers.SOURCE,"base program")
    table = emitter[emitter.index(b"fn field("):emitter.index(b"# SysV argument registers")]
    sep = helpers[helpers.index(b"fn separator("):helpers.index(b"fn name(")]
    scan = helpers[helpers.index(b"fn find("):]
    return (HERE/"schedule.hia.inc").read_bytes()+table+sep+scan


SOURCE = "73ac3e8f832fd2623d48e32ef7814b6140ae80084dcf79d61f9551a6b1356224"
CORE = "84a5ac2990f10e699dd3add61836faa61fedc9a39eef02d3690db60ed1ce5823"
EDITOR = "37a2fb36d77a67c80e8693c6bf9f6bff8e5476973b432898b043600ec1d7e1fc"


def build(compiler,tools):
    need(digest(compiler.read_bytes())==UPDATED,"compiler")
    plan = source()
    need(digest(plan)==SOURCE and assemble_program(plan).sha256==CORE,"editor source")
    rc,out = invoke(compiler,plan)
    need(not rc and digest(out)==EDITOR,"editor")
    path = tools/"schedule"
    with path.open("xb") as handle:
        handle.write(out)
    path.chmod(0o500)


def permutation(ids,n):
    need(type(ids) is list and len(ids)==n and 0<n<=8192 and
         all(type(i) is int and 0<=i<n for i in ids) and len(set(ids))==n,"permutation")


def packet(ids,wire):
    payload = b"".join(i.to_bytes(8,"little") for i in [len(ids),*ids])+wire
    need(len(payload)<=LIMIT,"packet budget")
    return payload


def expected(obj,ids):
    out = deepcopy(obj)
    f, = out["functions"]
    b, = f["blocks"]
    rows = b["ops"]
    permutation(ids,len(rows))
    defined = {x["name"] for x in f["params"]}
    b["ops"] = []
    for i in ids:
        r = rows[i]
        need(defined.issuperset(r["args"]),"dependency")
        b["ops"].append(r)
        defined.add(r["out"][0]["name"])
    return out


def prove(old,new,ids):
    """Re-index old values in the proposed order, retaining argument position."""
    registers.validate(old)
    registers.validate(new)
    left,nodes,ret = trace(old)
    right,actual,end = trace(new)
    permutation(ids,len(nodes))
    renumber = {-1-i:-1-i for i in range(len(left[2]))}
    wanted = []
    for i in ids:
        op,word,x,y = nodes[i]
        need(x in renumber and y in renumber,"topology")
        renumber[i] = len(wanted)
        wanted.append((op,word,renumber[x],renumber[y]))
    need((left,wanted,renumber[ret])==(right,actual,end),"different scheduled computation")
    return dict(operations=len(nodes),moved=sum(i!=j for i,j in enumerate(ids)),
                original=digest(encode((left,nodes,ret))),trace=digest(encode((right,actual,end))),
                schedule=digest(encode(ids)))


def transform(compiler,tools,raw,ids,limit):
    need(type(limit) is int and 0<=limit<=65536,"stack budget")
    need(digest(compiler.read_bytes())==UPDATED,"compiler")
    original,word,wire = registers.prepare(raw)
    obj = original.as_dict()
    wanted = expected(obj,ids)
    message = packet(ids,wire)
    editor = tools/"schedule"
    need(digest(editor.read_bytes())==EDITOR,"editor identity")
    rc,out = invoke(editor,message)
    need(not rc and out==order(wanted),"native schedule")
    candidate = verify_program(out)
    target = candidate.as_dict()
    need(target==wanted,"readback")
    evidence = prove(obj,target,ids)
    admitted,image,emission = pressure.emit(compiler,tools,out,limit)
    need(admitted.sha256==candidate.sha256 and
         emission["proof"]["trace"]==evidence["trace"],"object trace")
    receipt = dict(schema="hepta.hia.scheduled-object.v1",compiler=UPDATED,editor=EDITOR,
                   abi="linux-x86-64-sysv",word=word,stack_limit=limit,source=digest(raw),
                   core=original.sha256,wire=digest(wire),packet=digest(message),
                   target=candidate.sha256,output=digest(out),object_sha256=digest(image),
                   object_bytes=len(image),initial_demand=pressure.pressure(obj),proof=evidence,
                   emission=emission,executed=False,adopted=False)
    return original,candidate,out,image,receipt


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--max-stack",type=int,required=True)
    cli.add_argument("--format",choices=("core","object","receipt"),required=True)
    cli.add_argument("--order",type=Path,required=True,help="JSON array of zero-based operation IDs")
    opt = cli.parse_args()
    try:
        with opt.order.open("rb") as f:
            plan = f.read(65537)
        need(len(plan)<=65536,"plan input")
        ids = json.loads(plan)
        raw = sys.stdin.buffer.read(LIMIT+1)
        compiler = opt.compiler.resolve(strict=True)
        with TemporaryDirectory() as td:
            tools = Path(td)
            build(compiler,tools)
            _,_,out,image,row = transform(compiler,tools,raw,ids,opt.max_stack)
        sys.stdout.buffer.write({"core":out,"object":image,"receipt":encode(row)+b"\n"}[opt.format])
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as err:
        print("schedule refused",str(err)[:200],file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
