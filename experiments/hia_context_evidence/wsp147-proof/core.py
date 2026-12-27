"""Closed, typed SSA CFG interpretation, using only the verified program's canonical Core."""
import z3 as z
from logic import End,EXPORT,u,require,compare

CUTS=("entry","validate","write_loop")
WIDTHS={"usize":64,"u32":32,"u8":8}


def segment(x,blocks,start,visited):
    abi=x.abi(start)
    initial=(*abi,) if start=="entry" else (*abi,x.k)
    pending=[(start,initial,z.BoolVal(True),x.M,[],[],())]
    outcomes=[]
    while pending:
        block,args,path,M,events,bounds,trace=pending.pop()
        if block in CUTS[1:] and trace:
            require(len(args)==4,"loop arguments")
            check=[a==b for given,want in zip(args[:3],abi,strict=True)
                   for a,b in zip(given,want,strict=True)]
            outcomes.append(End(path,block,args[-1],M,events,z.And(*check,*bounds)))
            continue
        require(block not in trace and len(trace)<11,"closed acyclic segment")
        visited.add(block)
        trace=trace+(block,)
        b=blocks[block]
        vals={p["name"]:v for p,v in zip(b["params"],args,strict=True)}
        for op in b["ops"]:
            name=op["op"]
            operands=[vals[k] for k in op["args"]]
            require(not op["attrs"] or name=="const","no implicit attributes")
            if name=="buffer.store":
                (ptr,n),i,byte=operands
                require(not op["out"] and z.eq(ptr,abi[0][0]) and byte.size()==8,"mutable target only")
                bounds.append(z.ULT(i,n))
                events.append(("W",ptr+i,byte))
                M=z.Store(M,ptr+i,byte)
                continue
            output,=op["out"]
            t=output["type"]
            if name=="const":
                v=u(op["attrs"]["value"],WIDTHS[t])
            elif name=="buffer.len":
                v=operands[0][1]
            elif name=="buffer.load":
                (ptr,n),i=operands
                v=z.Select(M,ptr+i)
                bounds.append(z.ULT(i,n))
                events.append(("R",ptr+i,v))
            else:
                arithmetic={"compare.eq":lambda a,b:a==b,"compare.lt":z.ULT,"bit.and":lambda a,b:a&b,
                            "bool.or":z.Or,"bool.and":z.And,"int.add.wrap":lambda a,b:a+b}
                require(name in arithmetic,"closed opcode set")
                v=arithmetic[name](*operands)
            require(z.is_bool(v) if t=="bool" else v.size()==WIDTHS[t],"typed result")
            vals[output["name"]]=v
        term=b["term"]
        if term["op"]=="ret":
            key,=term["values"]
            outcomes.append(End(path,"return",z.ZeroExt(32,vals[key]),M,events,z.And(True,*bounds)))
            continue
        if term["op"]=="branch":
            test=vals[term["cond"]]
            edges=[(term["then"],test),(term["else"],z.Not(test))]
        else:
            require(term["op"]=="jump","known terminator")
            edges=[(term,z.BoolVal(True))]
        for edge,guard in edges:
            nxt=[vals[k] for k in edge["args"]]
            pending.append((edge["target"],nxt,z.And(path,guard),M,events.copy(),bounds.copy(),trace))
    return outcomes


def prove(env,x,p):
    doc=p.as_dict()
    f,=doc["functions"]
    require(doc["schema"]=="hepta.hia.program.v8" and f["name"]==EXPORT and f["entry"]=="entry"
            and [a["type"] for a in f["params"]]==["mutbuf","readbuf","readbuf"]
            and f["effects"]==["read","write","trap"] and f["returns"]==["u32"],"fixed transaction")
    blocks={b["id"]:b for b in f["blocks"]}
    visited=set()
    result={}
    for start in CUTS:
        result[start]=compare(env,x,"core_"+start,start,segment(x,blocks,start,visited))
    require(set(blocks)==visited,"complete Core reachability walk")
    return dict(segments=result,blocks=len(blocks),operations=sum(len(b["ops"]) for b in blocks.values()),
                cfg={name:block["term"] for name,block in blocks.items()})
