"""Small, independent proof replay for the fixed scalar-returning HIA v9 fragment.

This module intentionally has no Hepta import. Inputs are fixed local evidence,
never external requests. It neither creates a VerifiedProgram nor executes code.
"""
from collections import Counter, deque, namedtuple
from hashlib import sha256
import json
import re

WIDTH={"u8":8,"u32":32,"u64":64,"usize":64}
SCALAR=set(WIDTH)|{"bool"}
VIEWS={"readbuf","mutbuf"}
RESOURCES=VIEWS|{"buffer"}
EFFECTS={"alloc","read","write","trap"}
Cap=namedtuple("Cap","typ root parent external origin",defaults=[None,False,None])
NAME=re.compile("[A-Za-z_][A-Za-z_0-9]{0,127}")
RESERVED={"abort","calloc","malloc","free","memcpy","memmove","memset"}


class Denied(ValueError):
    pass


def require(ok,why):
    if not ok:
        raise Denied(why)


def wire(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(",",":")).encode()


def digest(data):
    return sha256(data).hexdigest()


def name(n):
    require(type(n) is str and NAME.fullmatch(n),"name")
    return n


def sequence(seq):
    require(type(seq) is list,"list")
    return seq


def fields(obj,*keys):
    require(type(obj) is dict and set(obj)==set(keys),"fields")


def parameters(params):
    mapping={}
    for item in sequence(params):
        fields(item,"type","name")
        key=name(item["name"])
        typ=item["type"]
        require(key not in mapping and typ in SCALAR|RESOURCES,"parameter")
        mapping[key]=typ
    return mapping


def interface(f):
    fields(f,"name","params","returns","effects","entry","blocks")
    require(name(f["name"]) not in RESERVED,"reserved")
    params=parameters(f["params"])
    require("buffer" not in params.values(),"profile-owned parameter")
    require(len(sequence(f["returns"]))==1 and f["returns"][0] in SCALAR,"profile-return")
    effects=sequence(f["effects"])
    require(set(effects)<=EFFECTS and len(effects)==len(set(effects)),"effects")
    name(f["entry"])
    return (tuple(params.values()),tuple(params),tuple(f["returns"]),(None,),frozenset(effects))


def shape(f):
    blocks=sequence(f["blocks"])
    require(1<=len(blocks)<=4096,"block inventory")
    ids={}
    definitions=set()
    for b in blocks:
        fields(b,"id","params","ops","term")
        key=name(b["id"])
        require(key not in ids,"duplicate block")
        ids[key]=b
        for ins in sequence(b["ops"]):
            fields(ins,"op","args","out","attrs")
            for v in sequence(ins["args"]):
                name(v)
        for seq in [b["params"],*[op["out"] for op in b["ops"]]]:
            new=set(parameters(seq))
            require(not new&definitions,"duplicate SSA")
            definitions|=new
    require(f["entry"] in ids and ids[f["entry"]]["params"]==f["params"],"entry")
    return ids


def scalar_op(op,attrs,a,b):
    """Type and effect check for all scalar instructions in the two experiments."""
    if op=="const":
        fields(attrs,"value")
        v=attrs["value"]
        require(not a and len(b)==1 and ((b[0]=="bool" and type(v) is bool) or
                (b[0] in WIDTH and type(v) is int and 0<=v<1<<WIDTH[b[0]])),"literal")
        return set()
    if op=="int.cast":
        fields(attrs,"mode")
        require(attrs["mode"] in {"wrap","checked"} and len(a)==len(b)==1 and a[0] in WIDTH
                and b[0] in WIDTH,"cast")
        return {"trap"} if attrs["mode"]=="checked" else set()
    fields(attrs)
    pair=len(a)==2 and a[0]==a[1]
    if op in {"int.add.wrap","int.sub.wrap","int.mul.wrap","int.div.checked","int.rem.checked",
              "int.shl.checked","int.shr.checked","bit.and","bit.or","bit.xor"}:
        require(pair and a[0] in WIDTH and b==a[:1],"integer")
        return {"trap"} if op.endswith(".checked") else set()
    if op in {"compare.eq","compare.ne","compare.lt","compare.le","compare.gt","compare.ge"}:
        domain=SCALAR if op in {"compare.eq","compare.ne"} else WIDTH
        require(pair and a[0] in domain and b==["bool"],"compare")
    elif op in {"bool.and","bool.or"}:
        require(a==["bool","bool"] and b==["bool"],"boolean")
    elif op=="select":
        require(len(a)==3 and a[0]=="bool" and a[1]==a[2] and a[1] in SCALAR and b==a[1:2],"select")
    else:
        raise Denied("outside opcode profile")
    return set()


def transition(ins,env,caps,interfaces,counts):
    op,attrs,args=(ins[k] for k in ("op","attrs","args"))
    outputs=parameters(ins["out"])
    results=list(outputs.values())
    names=list(outputs)
    actual=[lookup(v,env,caps) for v in args]
    intrinsic=set()
    callee=None
    if op=="call":
        fields(attrs,"function")
        callee=name(attrs["function"])
        require(callee in interfaces,"unknown callee")
        formal,_,returns,_,_=interfaces[callee]
        require(len(actual)==len(formal),"call arity")
        seen={}
        for key,t,f in zip(args,actual,formal,strict=True):
            require(t==f or (t=="mutbuf" and f=="readbuf"),"call type")
            if f in VIEWS:
                root=caps[key].root
                require(root not in seen or seen[root]==f=="readbuf","exclusive alias")
                seen[root]=f
                counts["view_arguments"]+=1
                counts["weakened_views"]+=int(t!=f)
        require(tuple(results)==returns,"call result")
    elif op.startswith(("buffer.","owner.","borrow.","loan.")):
        fields(attrs)
        if op=="buffer.new":
            require(actual==["usize"] and results==["buffer"],"allocate")
            caps[names[0]]=Cap("buffer",names[0])
            intrinsic={"alloc","trap"}
        elif op=="owner.drop":
            require(actual==["buffer"] and not results,"drop")
            require(sum(v.root==args[0] for v in caps.values())==1,"borrowed drop")
            del caps[args[0]]
            intrinsic={"alloc"}
        elif op in {"borrow.read","borrow.mut"}:
            # The fixed program uses no reborrows and passes no owners to callees.
            wanted="mutbuf" if op=="borrow.mut" else "readbuf"
            require(actual==["buffer"] and results==[wanted],"borrow profile")
            owner=args[0]
            require(all(v.root!=owner or k==owner or wanted==v.typ=="readbuf"
                        for k,v in caps.items()),"conflicting borrow")
            caps[names[0]]=Cap(wanted,owner,owner)
        elif op=="loan.end":
            require(len(actual)==1 and actual[0] in VIEWS and not results,"end loan")
            require(not caps[args[0]].external,"end external")
            del caps[args[0]]
        elif op=="buffer.len":
            require(len(actual)==1 and actual[0] in RESOURCES and results==["usize"],"extent")
        elif op in {"buffer.load","buffer.load.u64.le"}:
            require(len(actual)==2 and actual[0] in VIEWS and actual[1]=="usize" and
                    results==["u8" if op=="buffer.load" else "u64"],"read")
            intrinsic={"read","trap"}
        elif op in {"buffer.store","buffer.store.u64.le"}:
            require(not results and actual==["mutbuf","usize","u8" if op=="buffer.store" else "u64"],"write")
            intrinsic={"write","trap"}
        elif op=="buffer.copy_range":
            require(not results and actual==["mutbuf","readbuf","usize","usize","usize"],"copy")
            require(caps[args[0]].root!=caps[args[1]].root,"copy alias")
            intrinsic={"read","write","trap"}
        elif op=="buffer.fill_range":
            require(not results and actual==["mutbuf","usize","usize","u8"],"fill")
            intrinsic={"write","trap"}
        else:
            raise Denied("outside memory profile")
    else:
        intrinsic=scalar_op(op,attrs,actual,results)
    env.update(outputs)
    return intrinsic,callee


def lookup(key,env,caps):
    require(name(key) in env,"undefined")
    require(env[key] not in RESOURCES or key in caps,"consumed")
    return env[key]


def terminal(f,b,env,caps):
    term=b["term"]
    def read(k):
        return lookup(k,env,caps)
    if term["op"]=="ret":
        fields(term,"op","values")
        require([read(k) for k in sequence(term["values"])]==f["returns"],"return type")
        require(all(v.external for v in caps.values()),"live return")
        return []
    if term["op"]=="jump":
        fields(term,"op","target","args")
        return [dict(target=term["target"],args=term["args"])]
    require(term["op"]=="branch","outside terminator profile")
    fields(term,"op","cond","then","else")
    require(read(term["cond"])=="bool","branch type")
    return [term["then"],term["else"]]


def transfer(f,edge,blocks,env,caps):
    fields(edge,"target","args")
    dest=name(edge["target"])
    require(dest in blocks and dest!=f["entry"],"edge target")
    src=sequence(edge["args"])
    dst=blocks[dest]["params"]
    require([lookup(n,env,caps) for n in src]==[p["type"] for p in dst],"edge type")
    pairs=[(k,p["name"]) for k,p in zip(src,dst,strict=True) if k in caps]
    rename=dict(pairs)
    require(len(rename)==len(pairs),"linear edge")
    require(all(v.external or k in rename for k,v in caps.items()),"forgotten local")
    after={}
    for k,out in pairs:
        c=caps[k]
        require(c.root in rename and (c.parent is None or c.parent in rename),"root closure")
        after[out]=Cap(c.typ,rename[c.root],rename.get(c.parent),c.external,c.origin)
    return dest,after


def replay(f,interfaces,reference=None):
    """One function, closed SSA blocks and equality at every back edge and join."""
    fn=f["name"]
    blocks=shape(f)
    initial={p["name"]:Cap(p["type"],p["name"],None,True)
             for p in f["params"] if p["type"] in VIEWS}
    pending=deque([f["entry"]])
    incoming={f["entry"]:initial}
    totals=Counter()
    operations=Counter()
    direct=set()
    calls=[]
    flow=sha256()
    while pending:
        ident=pending.popleft()
        b=blocks[ident]
        caps=dict(incoming[ident])
        env=parameters(b["params"])
        require({k:v for k,v in env.items() if v in RESOURCES}=={k:v.typ for k,v in caps.items()},
                "entry resources")
        need=set()
        if reference:
            reference.start(f,b,caps,env)
        totals["blocks"]+=1
        for i,ins in enumerate(b["ops"]):
            base,target=transition(ins,env,caps,interfaces,totals)
            operations[ins["op"]]+=1
            totals["instructions"]+=1
            direct.update(base)
            need.update(base)
            if target is not None:
                need.update(interfaces[target][4])
                calls.append([ident,i,target])
            if reference:
                reference.instruction(ins,env,caps,need)
        edges=terminal(f,b,env,caps)
        require(need<=interfaces[fn][4],"missing effect")
        if reference:
            reference.finish(b,edges,caps,need)
        totals["returns"]+=not edges
        ledger=[]
        for index,edge in enumerate(edges):
            dest,after=transfer(f,edge,blocks,env,caps)
            if reference:
                reference.edge(edge,blocks[dest],after)
            totals["edges"]+=1
            totals["transferred_capabilities"]+=len(after)
            if dest in incoming:
                totals["repeat_edges"]+=1
                require(incoming[dest]==after,"inconsistent predecessor")
            else:
                incoming[dest]=after
                pending.append(dest)
            ledger.append([index,dest,after])
        flow.update(wire([ident,incoming[ident],caps,sorted(need),ledger])+b"\n")
    require(set(blocks)==set(incoming),"unreachable")
    return dict(name=fn,body=digest(wire(f)),calls=calls,direct=sorted(direct),ops=dict(operations),
                counts=dict(totals),flow=flow.hexdigest())
