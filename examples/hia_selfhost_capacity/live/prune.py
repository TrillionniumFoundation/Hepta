"""Explicitly eliminate unreachable total arithmetic from a single v8 return."""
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
import machine
from registers import need, digest, invoke, encode, order, assemble_program, verify_program, UPDATED, LIMIT
from certificate import trace


def sources():
    emitter = registers.source()
    helpers = (HERE/"share.hepta").read_bytes()
    need(digest(emitter)==registers.SOURCE,"base program")
    table = emitter[emitter.index(b"fn field("):emitter.index(b"# SysV argument registers")]
    sep = helpers[helpers.index(b"fn separator("):helpers.index(b"fn name(")]
    scan = helpers[helpers.index(b"fn find("):]
    prune = (HERE/"prune.hia.inc").read_bytes()+table+sep+scan
    # A fully eliminated body only has parameters. Enter the ordinary
    # return emission step with both ends of the body at the same slot.
    projection = emitter.replace(b"last:usize = call collect(s,w,begin,end,available)",
                                 b"last:usize = int.add.wrap(available,zero)")
    return {"prune":prune,"projection":projection}


TOOLS = {
    "prune": ("5e72cacc76f6ef5e58a1d5d12eaa5cd54cce8837b27f52fa26f02bb1b0f3119f",
              "37001dda0395e50a71dd97dba3306bb13df18cabd89a3e40a69257a1bbefd9b9",
              "b677728f05cb1fbd29e2c0d06b3ca87573f4c7239ad21e7502d6bc7c9d80c1b7"),
    "projection": ("952dc27a2912aef424721484db74f33d7e01550fb576c003d73447fe6ad3fd33",
                   "955121b574c17d75e1ad395f4ffe0818dc9de6231d639d02a5a2de7e3a2bee38",
                   "cef35d815870a2e42038942bd1ca0059c3bf63a8d85d57311e97bf23ebc76f5a")
}


def build(compiler,folder):
    need(digest(compiler.read_bytes())==UPDATED,"compiler")
    for name,src in sources().items():
        source,core,image = TOOLS[name]
        need(digest(src)==source and assemble_program(src).sha256==core,"tool source")
        status,obj = invoke(compiler,src)
        need(not status and digest(obj)==image,"tool product")
        file = folder/name
        with file.open("xb") as dst:
            dst.write(obj)
        file.chmod(0o500)


def run_tool(tools,name,wire):
    tool = tools/name
    need(digest(tool.read_bytes())==TOOLS[name][2],"tool image")
    rc,data = invoke(tool,wire)
    need(not rc,"tool refused")
    return data


def expected(obj):
    candidate = deepcopy(obj)
    b = candidate["functions"][0]["blocks"][0]
    defs = {r["out"][0]["name"]:r for r in b["ops"]}
    pending = list(b["term"]["values"])
    used = set()
    while pending:
        name = pending.pop()
        if name in defs and name not in used:
            used.add(name)
            pending.extend(defs[name]["args"])
    b["ops"] = [r for name,r in defs.items() if name in used]
    return candidate


def prove(original,candidate):
    # An independent check on node numbers, with no dependence on SSA names.
    registers.validate(original)
    left,nodes,result = trace(original)
    right,actual,end = trace(candidate)
    reachable = {result}
    for i in reversed(range(len(nodes))):
        if i in reachable:
            reachable.update(nodes[i][2:])
    mapping = {i:i for i in reachable if i<0}
    reduced = []
    for i,(op,word,lhs,rhs) in enumerate(nodes):
        if i in reachable:
            mapping[i] = len(reduced)
            reduced.append((op,word,mapping[lhs],mapping[rhs]))
    need((left,reduced,mapping[result])==(right,actual,end),"different returned computation")
    return dict(before=len(nodes),after=len(actual),removed=len(nodes)-len(actual),
                trace=digest(encode((right,actual,end))))


def projection(tools,obj,wire,word):
    # Called only for exact output of expected() on the admitted pure profile.
    f, = obj["functions"]
    b, = f["blocks"]
    need(not b["ops"] and b["term"]["op"]=="ret" and b["params"]==f["params"],
         "identity projection")
    result, = b["term"]["values"]
    index, = [i for i,p in enumerate(f["params"]) if p["name"]==result]
    code = bytes.fromhex(("4889f8","4889f0","4889d0","4889c8","4c89c0","4c89c8")[index])
    tail = {"u8":"0fb6c0","u32":"89c0","u64":"","usize":""}[word]
    text = code+bytes.fromhex(tail+"c3")
    image = run_tool(tools,"projection",wire)
    need(machine.envelope(text,f["name"])==image,"exact projection")
    proof = dict(operations=0,moves=1,parameter=index,frame_bytes=0,
                 trace=digest(encode(trace(obj))),text=digest(text),text_bytes=len(text))
    return image,dict(route="projection",emitter=TOOLS["projection"][2],proof=proof)


def transform(compiler,tools,raw,limit):
    need(type(limit) is int and 0<=limit<=65536,"stack budget")
    need(digest(compiler.read_bytes())==UPDATED,"compiler")
    original,word,source = registers.prepare(raw)
    obj = original.as_dict()
    wanted = expected(obj)
    body = run_tool(tools,"prune",source)
    need(body==order(wanted),"source projection")
    candidate = verify_program(body)
    target = candidate.as_dict()
    need(target==wanted,"readback")
    evidence = prove(obj,target)
    if evidence["after"]:
        admitted,image,receipt = pressure.emit(compiler,tools,body,limit)
        need(admitted.sha256==candidate.sha256,"object Core")
    else:
        image,receipt = projection(tools,target,body,word)
    need(receipt["proof"]["trace"]==evidence["trace"],"proof chain")
    row = dict(schema="hepta.hia.pruned-object.v1",compiler=UPDATED,editor=TOOLS["prune"][2],
               abi="linux-x86-64-sysv",word=word,stack_limit=limit,source=digest(raw),
               core=original.sha256,wire=digest(source),target=candidate.sha256,
               output=digest(body),object_sha256=digest(image),object_bytes=len(image),
               proof=evidence,emission=receipt,executed=False,adopted=False)
    return original,candidate,body,image,row


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("compiler",type=Path)
    cli.add_argument("--max-stack",type=int,required=True)
    cli.add_argument("--format",choices=("core","object","receipt"),required=True)
    args = cli.parse_args()
    try:
        raw = sys.stdin.buffer.read(LIMIT+1)
        compiler = args.compiler.resolve(strict=True)
        with TemporaryDirectory() as td:
            tools = Path(td)
            build(compiler,tools)
            _,_,body,image,row = transform(compiler,tools,raw,args.max_stack)
        sys.stdout.buffer.write({"core":body,"object":image,"receipt":encode(row)+b"\n"}[args.format])
    except (OSError,ValueError,KeyError,TypeError) as err:
        print("prune refused",str(err)[:200],file=sys.stderr)
        raise SystemExit(2)


if __name__=="__main__":
    main()
