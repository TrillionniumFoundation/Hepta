"""Close the call precondition for all partitions of the visible shared roots.

An abstract class denotes one whole allocation, not partially overlapping FFI
slices. Fresh local owners are disjoint. There are no escaping resources.
"""
from collections import Counter,deque
from hashlib import sha256
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from offline import load
from compose import REFERENCE,SIZES,ENTRY,analyze,snapshot
from model import (require,wire,Cap,Denied,interface,shape,parameters,VIEWS,transition,terminal,transfer)


def classes(names):
    order={}
    return tuple(order.setdefault(n,len(order)) for n in names)


def legal(types,roots):
    require(len(types)==len(roots),"root arity")
    for i,(typ,root) in enumerate(zip(types,roots,strict=True)):
        for j in range(i):
            require(roots[j]!=root or types[j]==typ=="readbuf","mutable root alias")


def contexts(types):
    """Restricted-growth strings. Each equal-root partition occurs exactly once."""
    def extend(current):
        i=len(current)
        if i==len(types):
            yield current
            return
        fresh=max(current,default=-1)+1
        if types[i]=="readbuf":
            for j in range(fresh):
                if types[current.index(j)]=="readbuf":
                    yield from extend(current+(j,))
        yield from extend(current+(fresh,))
    return frozenset(extend(()))


def check(fn,table,admissible,counts,covered,acc):
    key=fn["name"]
    blocks=shape(fn)
    external={p["name"]:Cap(p["type"],p["name"],None,True) for p in fn["params"] if p["type"] in VIEWS}
    pending=deque((fn["entry"],external,rel) for rel in sorted(admissible[key]))
    visited=set()
    counts["entry_contexts"]+=len(pending)
    while pending:
        ident,start,relation=pending.popleft()
        item=(ident,relation)
        if item in visited:
            continue
        visited.add(item)
        counts["block_contexts"]+=1
        counts["shared_block_contexts"]+=int(len(set(relation))!=len(relation))
        block=blocks[ident]
        env=parameters(block["params"])
        caps=dict(start)
        roots=[n for n in env if n in caps and caps[n].external]
        aliases=dict(zip(roots,relation,strict=True))
        legal([env[n] for n in roots],relation)
        def physical(arg):
            c=caps[arg]
            return ("entry",aliases[arg]) if c.external else ("local",c.root)
        for i,op in enumerate(block["ops"]):
            if op["op"]=="call":
                dst=op["attrs"]["function"]
                args=[(key,t) for key,t in zip(op["args"],table[dst][0],strict=True) if t in VIEWS]
                rel=classes(physical(key) for key,t in args)
                legal([t for key,t in args],rel)
                require(rel in admissible[dst],"unproved callee alias context")
                covered.add((key,ident,i,dst))
                acc.update(wire([key,ident,i,relation,dst,rel])+b"\n")
                counts["call_contexts"]+=1
                counts["shared_call_contexts"]+=int(len(set(rel))!=len(rel))
            if op["op"]=="buffer.copy_range":
                require(physical(op["args"][0])!=physical(op["args"][1]),"overlapping copy")
                counts["copy_contexts"]+=1
            transition(op,env,caps,table,Counter())
        edges=terminal(fn,block,env,caps)
        counts["return_contexts"]+=int(not edges)
        for edge in edges:
            dest,after=transfer(fn,edge,blocks,env,caps)
            rel=classes(aliases[n] for n in edge["args"] if n in caps and caps[n].external)
            pending.append((dest,after,rel))
            counts["edge_contexts"]+=1
    require({k for k,_ in visited}==set(blocks),"complete alias CFG")


def run():
    raw,pages=load()
    summary,_,rows=analyze(raw,pages,SIZES,ENTRY)
    fns=snapshot(raw)["functions"]
    table={f["name"]:interface(f) for f in fns}
    modes={n:[t for t in it[0] if t in VIEWS] for n,it in table.items()}
    allowed={n:contexts(types) for n,types in modes.items()}
    # Bell numbers for 0..4 shared formals. Exclusive roots have singleton classes.
    for n,types in modes.items():
        require(len(allowed[n])==[1,1,2,5,15][types.count("readbuf")],"partition cardinality")
        for rel in allowed[n]:
            legal(types,rel)
    counts=Counter()
    covered=set()
    acc=sha256()
    for f in fns:
        check(f,table,allowed,counts,covered,acc)
    sites={(r["name"],*site) for r in rows for site in r["calls"]}
    require(sites==covered and len(sites)==summary["counts"]["calls"],"call coverage")
    require((0,0,1,2) in allowed[ENTRY],"shared input reads")
    rejected=[]
    for bad in ((0,1,2,2),(0,1,0,2)):
        try:
            legal(modes[ENTRY],bad)
        except Denied as e:
            require(str(e)=="mutable root alias" and bad not in allowed[ENTRY],"invalid alias control")
            rejected.append(bad)
        else:
            raise ValueError("mutable sharing")
    return dict(whole=REFERENCE,states=dict(counts),sites=len(covered),trace=acc.hexdigest(),
            rejected_handoff_roots=rejected,assume_fresh_allocations=True,assume_distinct_external_mutable_roots=True,
            arbitrary_ffi_ranges_checked=False,termination_proved=False)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
