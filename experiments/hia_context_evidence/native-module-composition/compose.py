"""Proof composition at the byte and primitive-interface levels, no runtime."""
from collections import Counter
import json
from model import digest,wire,require,interface,replay,sequence,fields,name,EFFECTS

SCHEMA="hepta.hia.program.v9"
REFERENCE="181ebd24e25b8e59063e00f2077b8424c2cc218963bdc5b8cee4f03e71a4f02d"
PAGES=("cf8e1e19232cb90b28d4f3a833a1b6984ded8050f329751c09cb69e3ee9e30c5",
       "75bf6c4c849bd05f2a798f7571a229fd707093149a212e1b7e9feb139613ea23")
SIZES=(150,160)
ENTRY="handoff"


def snapshot(raw):
    # Internal, fixed inputs only. Do not use this analysis as an external decoder.
    require(type(raw) is bytes and raw.isascii() and len(raw)<=8*1024*1024,"wire size")
    doc=json.loads(raw)
    require(wire(doc)==raw,"canonical wire")
    fields(doc,"schema","module","functions")
    require(doc["schema"]==SCHEMA,"schema")
    name(doc["module"])
    require(1<=len(sequence(doc["functions"]))<=1024,"inventory")
    return doc


def size(x,h=0):
    require(h<=64,"depth")
    if type(x) in (dict,list):
        children=x.values() if type(x) is dict else x
        n,depth=1,h
        for v in children:
            k,d=size(v,h+1)
            n+=k
            depth=max(depth,d)
        return n,depth
    require(type(x) in (str,int,bool,type(None)),"primitive")
    return 1,h


def crossing(page):
    return {ins["attrs"]["function"] for f in page for b in f["blocks"] for ins in b["ops"]
            if ins["op"]=="call"}-{f["name"] for f in page}


def witness(f):
    require("trap" in f["effects"],"profile requires trap effect at crossing")
    return dict(f,blocks=[dict(id=f["entry"],params=f["params"],ops=[],term=dict(op="trap",code="user"))])


def index(fns):
    table={f["name"]:f for f in fns}
    require(len(fns)==len(table),"global owner")
    return table


def project(doc,sizes):
    require(sum(sizes)==len(doc["functions"]),"split")
    table=index(doc["functions"])
    pages=[]
    start=0
    for count in sizes:
        body=doc["functions"][start:start+count]
        start+=count
        pages.append(dict(doc,functions=body+[witness(table[k]) for k in sorted(crossing(body))]))
    return pages


def glue(raw,pages,sizes):
    """Rebuild one ordered document, retaining no projected definitions."""
    original=snapshot(raw)
    require(len(pages)==len(sizes)==2 and all(type(n) is int and n>0 for n in sizes),"partition")
    pieces=[snapshot(page) for page in pages]
    owners=[]
    for page,count in zip(pieces,sizes,strict=True):
        require(page["module"]==original["module"],"module")
        require(count<=len(page["functions"]),"truncated owner")
        owners.extend(page["functions"][:count])
    table=index(owners)
    require(wire(dict(original,functions=owners))==raw,"ordered owners")
    sections=[]
    begin=0
    for part,(p,count) in enumerate(zip(pieces,sizes,strict=True)):
        real=p["functions"][:count]
        targets=sorted(crossing(real))
        require(all(k in table for k in targets),"open import")
        expected=[witness(table[k]) for k in targets]
        require(wire(p["functions"][count:])==wire(expected),"interface witness")
        sections.append(dict(offset=begin,count=count,imports=targets,sha256=digest(pages[part])))
        begin+=count
    return owners,sections


def reach(out,seed):
    seen=set()
    todo=list(seed)
    while todo:
        k=todo.pop()
        if k not in seen:
            seen.add(k)
            todo.extend(out[k])
    return seen


def effect_closure(rows,table,entry):
    """Compute the least fixed point, even when the call graph contains cycles."""
    out={r["name"]:{op[2] for op in r["calls"]} for r in rows}
    require(reach(out,[entry])==set(table),"unreachable function")
    recursive=[k for k in out if k in reach(out,out[k])]
    declared={k:set(t[4]) for k,t in table.items()}
    result={r["name"]:set(r["direct"]) for r in rows}
    for k in out:
        require(all(declared[t]<=declared[k] for t in out[k]),"declared propagation")
        require(result[k]<=declared[k],"direct effects")
    step=0
    while True:
        nxt={k:v.union(*(result[c] for c in out[k])) for k,v in result.items()}
        if nxt==result:
            break
        step+=1
        require(step<=len(table)*len(EFFECTS),"finite lattice")
        result=nxt
    require(all(result[k]<=declared[k] for k in result),"global effects")
    # Independent check by call-graph traversal, including recursion.
    intrinsic={r["name"]:r["direct"] for r in rows}
    require(all(result[k]==set().union(*(intrinsic[j] for j in reach(out,[k]))) for k in out),
            "fixed point disagreement")
    annotated={k:dict(declared=sorted(declared[k]),closure=sorted(result[k])) for k in result}
    return dict(recursive=recursive,rounds=step,entry=annotated[entry],closed=digest(wire(annotated)),
                strict_supersets=sum(result[k]!=declared[k] for k in result)),annotated


def summarize(rows,sections,table,entry):
    count=Counter()
    opcodes=Counter()
    calls=[]
    cross=[]
    owner={row["name"]:i for i,p in enumerate(sections) for row in rows[p["offset"]:p["offset"]+p["count"]]}
    for r in rows:
        count.update(r["counts"])
        opcodes.update(r["ops"])
        for block,pos,callee in r["calls"]:
            op=[r["name"],block,pos,callee]
            calls.append(op)
            if owner[r["name"]]!=owner[callee]:
                cross.append(op)
    count["calls"]=len(calls)
    count["crossing_calls"]=len(cross)
    count["functions"]=len(rows)
    fp,effects=effect_closure(rows,table,entry)
    # Bind all fields separately. Body and flow digests are recomputed
    # from source for reporting, never trusted as verifier receipts.
    inventory=[[r["name"],owner[r["name"]],r["body"],r["flow"],r["counts"]["blocks"],
                len(r["calls"]),r["direct"],effects[r["name"]]["closure"]] for r in rows]
    return dict(counts=dict(count),opcode_counts=dict(opcodes),call_sites=digest(wire(calls)),
                crossing_sites=digest(wire(cross)),flow=digest(wire(rows)),effects=fp,
                inventory=digest(wire(inventory))),inventory


def analyze(raw,pages,sizes,entry,observers=None):
    owners,parts=glue(raw,pages,sizes)
    table={f["name"]:interface(f) for f in owners}
    require(owners[0]["name"]==entry and table[entry][0]==("readbuf","readbuf","mutbuf","mutbuf")
            and table[entry][2]==("u32",),"entry signature")
    rows=[]
    for i,p in enumerate(parts):
        obs=None if observers is None else observers[i]
        for fn in owners[p["offset"]:p["offset"]+p["count"]]:
            rows.append(replay(fn,table,obs))
    summary,inventory=summarize(rows,parts,table,entry)
    nodes,depth=size(snapshot(raw))
    return dict(summary,whole=digest(raw),bytes=len(raw),nodes=nodes,depth=depth,sections=parts),inventory,rows
