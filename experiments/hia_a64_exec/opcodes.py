"""Count verified Core operators in sources and on reference paths for the physical fixtures."""
from collections import Counter
from mmap import mmap
from pathlib import Path
from struct import unpack_from
from types import FunctionType
import argparse
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_exec
from verify_exec import canonical,need,pin


def blocks(unit):
    for f in unit.doc["functions"]:
        for b in f["blocks"]:
            yield f["name"],b["id"],[op["op"] for op in b["ops"]]+[b["term"]["op"]]


def instrument(unit,r):
    # The existing reference emits one budget debit on entrance to
    # each block. Add one independent counter at each of those sites.
    ev = r.interpreter
    operators = {**ev.BINARY, "int.div.checked":"//", "int.rem.checked":"%"}
    render = FunctionType(ev.render.__code__,dict(vars(ev),BINARY=operators))
    index = []
    table = list(blocks(unit))
    name = label = None
    text = []
    for line in render(unit).splitlines():
        text.append(line)
        if line.startswith("def fn"):
            name = "f"+line.split("(",1)[0][6:]
        if line.startswith("        if pc == "):
            label = "b"+line.split()[-1][:-1]
        if line.startswith("            budget -= "):
            fn,b,ops = table[len(index)]
            need((fn,b,len(ops))==(name,label,int(line.split()[-1])),"reference block identity")
            text.append(f"            visits[{len(index)}] += 1")
            index.append(ops)
    need(len(index)==len(table),"all block identities")
    budget = 2_000_000_000
    namespace = dict(__builtins__={},budget=budget,visits=[0]*len(index),exhausted=ev.exhausted,len=len,
                     word=ev.word,store=ev.store,write=ev.write,fill=ev.fill,left=ev.left,right=ev.right)
    exec(compile("\n".join(text)+"\n","<reference coverage>","exec",dont_inherit=True),namespace)

    def report():
        counts = Counter()
        active = 0
        for n,ops in zip(namespace["visits"],index,strict=True):
            if n:
                active += 1
                for key in ops:
                    counts[key] += n
        need(sum(counts.values())==budget-namespace["budget"],"independent step count")
        return dict(blocks=len(index),entered=active,steps=sum(counts.values()),paths=counts)

    return namespace,report


def run(key,unit,s,r,roles):
    namespace,report = instrument(unit,r)
    rows = []
    if key=="stage3":
        rows.append(("self",unit.raw,s.images[key][0],len(s.images[key][0]),0))
    for name,tool,_,_,cap,_,rc,_,_,_ in s.rows:
        if tool==key or tool=="run-"+key:
            rows.append((name,s.raw[name],s.expected[name],rc,cap))
    need(rows,"reference workloads")
    for name,src,expected,rc,cap in rows:
        out,work = roles.get(key,(cap or 1048576,8 if cap else 1048576))
        before = namespace["budget"]
        with mmap(-1,out) as o,mmap(-1,work) as w:
            got = namespace["fn0"](src,o,w)
            need(got==rc,"reference return "+name)
            length = unpack_from("<Q",w)[0] if cap and not got else got
            if got>1048576:
                need(expected==b"","unpublished "+name)
            else:
                need(length<=out and o[:length]==expected,"reference bytes "+name)
        if name in s.steps:
            need(before-namespace["budget"]==s.steps[name],"measured steps "+name)
        if name=="self":
            need(before-namespace["budget"]==19769062,"cold steps")
    summary = report()
    summary["calls"] = len(rows)
    print(key,len(rows),summary["steps"],len(summary["paths"]),flush=True)
    return summary


def compute(root):
    sys.path.insert(0,str(root))
    from plan import r
    from exec_cases import Schedule
    from service_cases import ROLES
    import cli
    r.inputs(root)
    s = Schedule(root)
    recorded = verify_exec.retained()
    need(s.rows==recorded[0] and s.docs==recorded[1],"same native trial")
    old = verify_exec.cli.load("subjects.json",verify_exec.cli.SUBJECTS)
    corpus,_ = r.resume.roster(root)
    need(len(corpus)==62 and {k for k in old if k.startswith("role-")}=={"role-"+n for n in corpus},
         "historical role coverage")
    tags = set(r.wide.TAGS[3:])
    full = Counter()
    units = {}
    for name,src in corpus.items():
        unit = r.wide.admit(src)
        previous = old["role-"+name]
        need(previous[:3]==[len(src),pin(src),unit.core],"checked role")
        for _,_,ops in blocks(unit):
            full.update(ops)
        if name in ROLES:
            need(s.docs[name]==previous,"unchanged installed role body")
            units[name] = unit
    need(set(full)<=tags,"all observed tags")
    programs = {"stage3":cli.source(),**s.subjects}
    rows = {}
    totals = Counter()
    seen = Counter()
    for key,src in programs.items():
        unit = units.get(key) or r.wide.admit(src)
        rows[key] = run(key,unit,s,r,ROLES)
        totals.update(rows[key]["paths"])
        for _,_,ops in blocks(unit):
            seen.update(ops)
    need(set(totals)<=set(seen)<=tags and len(rows)==10 and
         sum(v["calls"] for v in rows.values())==145,"reference subjects")
    return dict(schema="hepta.hia.a64-exec-paths.v1",tasks_sha256=verify_exec.TASKS,
                source_sha256=pin(Path(__file__).read_bytes()),profile=sorted(tags),roles62=full,subjects10=seen,
                reference=rows,counts=totals,steps=sum(totals.values()),uncovered=sorted(tags-set(totals)),
                unvisited_roles=sorted(set(full)-set(totals)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    result = compute(root)
    raw = canonical(result)
    if args.output:
        target = args.output.resolve()
        need(not target.is_relative_to(root) and not target.exists(),"fresh independent destination")
        with target.open("xb") as f:
            f.write(raw)
    else:
        need((HERE/"opcodes.json").read_bytes()==raw,"verified reference paths")
    print("PASS",result["steps"],"steps",len(result["counts"]),"operations. Untested",result["uncovered"],pin(raw))
