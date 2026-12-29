"""Conservative forwarding of typed buffer arguments through two pinned HIA call graphs.

No compiler invocation. This checks storage dependencies of a narrow transformation,
not arbitrary HIA programs or machine-code correspondence.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

SOURCES = {"shape":"cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6",
           "full":"d905493762243253d28c1d6222875a9a3a92cf60bddfbb151b7078f89941e7c2"}
TOKEN = r"[a-zA-Z_]\w*"
PARAMS = re.compile(rf"^block ({TOKEN})\(([^()]*)\)$")
OP = re.compile(r'^  [\w:,]+ = ([a-zA-Z0-9_.]+)\(([^()]*)\)(?: (\{.*\}))?$')
HEADER = re.compile(rf'^fn ({TOKEN})\(([^()]*)\) -> \(([^()]*)\) effects\([^()]*\) entry\(({TOKEN})\)$')
PARSER = "qmodulef0_f7"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def parts(value):
    return value.split(",") if value else []


def args(value):
    return [tuple(v.split(":")) for v in parts(value)]


def sha(raw):
    return sha256(raw).hexdigest()


def functions(raw):
    src=raw.decode("ascii")
    frags=src.split("\nfn ")[1:]
    fns={item.partition("(")[0]:"fn "+item.rstrip("\n")+"\n" for item in frags}
    check(len(fns)==len(frags),"unique functions")
    return fns


def parse(body):
    lines=body.splitlines()
    head=HEADER.fullmatch(lines[0])
    name, formals, returns, first = head.groups()
    check(not any("buf" in x for x in parts(returns)), "no buffer returns in trace")
    blocks={}
    edges=[]
    uses=[]
    for index,line in enumerate(lines[1:],2):
        block=PARAMS.fullmatch(line)
        if block:
            blocks[block[1]]=args(block[2])
            continue
        if line.startswith(("  jump ","  branch ")):
            routes=re.findall(rf'({TOKEN})\(([^()]*)\)',line)
            check(len(routes)==(2 if line.startswith("  branch ") else 1), "routing")
            edges.extend((tag,parts(values)) for tag,values in routes)
        elif line.startswith("  ret(") or line=="end":
            continue
        else:
            op=OP.fullmatch(line)
            check(op is not None, "operation "+name+" "+line)
            code,params,attrs=op.groups()
            uses.append((index,code,parts(params),json.loads(attrs or "{}")))
    check(blocks[first]==args(formals),"entry parameters")
    flow=[]
    for tag,values in edges:
        flow.extend((value,target) for value,(target,_) in zip(values,blocks[tag],strict=True))
    return blocks[first],flow,uses


def collect(fns, roots, track):
    seen=set()
    sites=[]
    tokens=0
    reads=0
    pending=list(roots)
    while pending:
        name,positions=pending.pop()
        if (name,positions) in seen:
            continue
        seen.add((name,positions))
        parameters,flow,uses=parse(fns[name])
        check(all(parameters[i][1]=="mutbuf" for i in positions), "formal storage "+name)
        live={parameters[i][0] for i in positions}
        while True:
            before=len(live)
            for source,target in flow:
                if source in live:
                    live.add(target)
            if len(live)==before:
                break
        tokens+=len(live)
        for number,op,inputs,attrs in uses:
            binding=tuple(i for i,k in enumerate(inputs) if k in live)
            if not binding:
                continue
            callee=None
            if op=="call":
                callee=attrs["function"]
                if callee != PARSER:
                    pending.append((callee,binding))
                    continue
            if op.startswith("buffer.load") or op=="buffer.len":
                reads+=1
                if track=="state" and op!="buffer.len":
                    raise ValueError("read of prior parser scratch "+name)
                continue
            check(op in ("call","buffer.store"),"no other typed effects "+name+" "+op)
            sites.append([name,number,callee or op,list(binding)])
    sites.sort()
    return dict(trace=[[x,list(ids)] for x,ids in sorted(seen)],writes_or_parser=sites,
                aliases=tokens,reads_including_length=reads)


def inspect(raw, role):
    check(sha(raw)==SOURCES[role],"exact input")
    fns=functions(raw)
    sites=[fn for fn,body in fns.items() if '{"function":"r0"}' in body]
    check(sites==["pipeline"] and fns["pipeline"].count('{"function":"r0"}')==1,"single renderer site")
    check('status:u32 = call(s,c,d,bounded) {"function":"a0"}' in fns["pipeline"] and
          'admitted:bool = compare.eq(status,zero)' in fns["pipeline"] and
          'branch admitted choose(s,o,w,c,d,mode,bounded) reject(status)' in fns["pipeline"] and
          'branch report publish(s0,o0) render(s0,o0,w0,c0,d0,b0)' in fns["pipeline"] and
          'selected:u64 = call(w1,d1,bounded1) {"function":"choose_core_size"}' in fns["pipeline"] and
          'bytes:u32 = call(s1,c1,d1) {"function":"r0"}' in fns["pipeline"],"admission before renderer")
    for k in ("48","56"):
        check('const() {"value":'+k+'}' in fns["modulea0_f1"] and
              'const() {"value":'+k+'}' in fns["r0"],"cap fields")
    check('v33:u32 = call(v22,v24,v23) {"function":"qmodulef0_f7"}' in fns["modulea0_f1"] and
          'v45:u32 = call(v34,v36,v35) {"function":"qmodulef0_f7"}' in fns["r0"],"parser sites")
    check(fns["pipeline"].count("buffer.store.u64.le(d1,")==3 and
          all(f"buffer.store.u64.le(d1,{args})" in fns["pipeline"] for args in
              ["mode_at,flat","nodes_at,nodes","depth_at,depth"]),"overwritten header fields")
    tree=collect(fns,[("a0",(2,)),("choose_core_size",(1,))],"tree")
    state=collect(fns,[("r0",(1,))],"state")
    check(tree["writes_or_parser"]==[["modulea0_f1",29,PARSER,[1]]],"tree lifetime")
    expected=[["r0",37,PARSER,[2]],["moduler0_f19",23,"buffer.store",[0]]]
    check(len(state["writes_or_parser"])==10 and
          all(site in state["writes_or_parser"] for site in expected) and
          sum(site[0]=="qmodulef0_f21" and site[2]=="buffer.store" and site[3]==[0]
              for site in state["writes_or_parser"])==8,"scratch output writes")
    used={k for k,_ in tree["trace"]+state["trace"]} | {"compile_core","pipeline",PARSER}
    return dict(nodes=tree,output=state,functions={k:sha(fns[k].encode()) for k in sorted(used)})


def wire(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()+b"\n"


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--shape",type=Path,required=True)
    cli.add_argument("--full",type=Path,required=True)
    cli.add_argument("--replay",type=Path)
    opts=cli.parse_args()
    first=inspect(opts.shape.read_bytes(),"shape")
    second=inspect(opts.full.read_bytes(),"full")
    check(first==second,"identical transitive HIA slice")
    proof = dict(schema="hepta.hia.admitted-node-table.trace.v1", sources=SOURCES,
                 verifier=sha(Path(__file__).read_bytes()), common=first,
                 scope="Typed block argument flow through pinned source for a0 plus choose_core_size "
                       "and r0 output. Stops at the shared parser. Assumes admitted unique buffers, "
                       "fixed signatures and normal execution. Does not prove parser determinism.")
    raw=wire(proof)
    if opts.replay:
        check(raw==opts.replay.read_bytes(),"repeatability")
    sys.stdout.buffer.write(raw)


if __name__=="__main__":
    main()
