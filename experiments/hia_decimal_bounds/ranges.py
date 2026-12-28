"""A checked, agent-supplied block invariant for the explicit streaming HIA source.

All caller lengths start unconstrained in [0,LIMIT]. A codec read
returns any integer of its result type. A source read returns any byte.
Block invariants are obligations on every incoming edge.
"""
from hashlib import sha256
import json
from pathlib import Path
import z3 as z
from location import env,require,digest
from register_core import WIDTH,BUFFERS
from recognize import recognize


def invariant(block,args):
    name=block["id"]
    require(len(args)==len(block["params"]),"invalid assignment")
    if name in ("entry","done","short","invalid"):
        return True
    source,spans,cap=args[:3]
    if name=="capacity":
        return 8*args[3]==spans
    index,out=args[3:5]
    claims=[spans%8==0,3*spans<=2*cap,index%8==0,3*index==2*out,
            index<=spans if name=="loop" else index+8<=spans]
    if name in ("loop","row","bad","good","write"):
        pass
    elif name=="range":
        end,begin=args[5:7]
        claims.extend([end<=source,begin<1<<32])
    elif name in ("head","length","leading","choose"):
        reverse=block["params"][5]["name"].endswith("k")
        a,k=args[5:7][::-1] if reverse else args[5:7]
        claims.extend([k<=19,a+k<source])
        if name in ("leading","choose"):
            claims.append(k>0)
    elif name in ("digit","step","extra","advance") and len(args)==8:
        k,a,_=args[5:]
        claims.extend([k<=18,a+k+int(name in ("extra","advance"))<source])
        if name in ("digit","extra"):
            claims.append(k>0)
    elif name in ("digit","step"):
        a,k,_,wide=args[5:]
        claims.extend([k<=18,a+k+z.If(wide,1,0)<source])
        if name=="digit":
            claims.append(k>0)
    elif name=="check":
        a,_,wide=args[5:]
        claims.append(a+z.If(wide,1,0)<source)
    elif name=="tail":
        claims.append(args[5]+1<source)
    else:
        raise ValueError("no proposed invariant for "+name)
    return z.And(*claims)


class Certificate:
    def __init__(self,plan):
        self.plan=plan
        self.root=plan.main
        self.blocks={b["id"]:b for b in self.root["blocks"]}
        self.calls={}
        self.byte_sites=set()
        self.queries=[]
        self.smt2=[]
        self.buffer_proofs=[]
        self.validated=False

    def require_all(self,claim,where):
        s=z.SolverFor("QF_LIA")
        s.set(timeout=10000)
        s.add(*self.premises)
        require(s.check()==z.sat,"vacuous premise: "+where)
        s.add(z.Not(claim))
        smt=s.to_smt2()
        self.smt2.append(smt.encode())
        status=s.check()
        if status!=z.unsat:
            detail=s.model() if status==z.sat else s.reason_unknown()
            raise ValueError(f"unproved {where}: {status} {detail}")
        self.queries.append({"site":where,"sha256":digest(smt.encode())})

    def fresh(self,ref):
        name,kind="v_"+ref["name"],ref["type"]
        if kind=="bool":
            return z.Bool(name)
        value=z.Int(name)
        maximum=env.LIMIT if kind in BUFFERS else (1<<WIDTH[kind])-1
        self.premises.extend([value>=0,value<=maximum])
        return value

    def access(self,index,amount,count):
        self.require_all(z.And(index>=0,index+amount<=count),self.site+" range")
        self.buffer_proofs.append(self.site)

    def eval(self,ins,values):
        name=ins["op"]
        args=[values[k] for k in ins["args"]]
        out=ins["out"]
        require(len(out)<=1,"unsupported tuple")
        width=WIDTH[out[0]["type"]] if out else None
        if name=="const":
            v=ins["attrs"]["value"]
            return z.BoolVal(v) if type(v) is bool else z.IntVal(v)
        if name=="buffer.len":
            return args[0]
        if name=="buffer.load":
            self.access(args[1],1,args[0])
            self.byte_sites.add(id(ins))
            return self.fresh(out[0])
        if name=="call":
            fn=self.plan.functions[ins["attrs"]["function"]]
            key=fn["name"]
            if key not in self.calls:
                rule=recognize(fn)
                require(rule is not None,"unsupported helper")
                self.calls[key]=rule
            rule=self.calls[key]
            self.access(args[1],rule.size,args[0])
            return None if rule.write else self.fresh(out[0])
        if name=="int.cast" and ins["attrs"]=={"mode":"wrap"}:
            return args[0]%(1<<width)
        if name=="select":
            return z.If(*args)
        if name.startswith("compare."):
            a,b=args
            return {"eq":a==b,"ne":a!=b,"gt":a>b,"ge":a>=b,"lt":a<b,"le":a<=b}[name[8:]]
        if name in ("bool.and","bool.or"):
            return (z.And if name=="bool.and" else z.Or)(*args)
        if name in ("int.add.wrap","int.sub.wrap","int.mul.wrap","int.shr.checked"):
            a,b=args
            if name=="int.shr.checked":
                require(z.is_int_value(b) and 0<=b.as_long()<width,"dynamic shift")
                return a/(1<<b.as_long())
            if name=="int.mul.wrap":
                require(z.is_int_value(a) or z.is_int_value(b),"nonlinear multiplication")
            return {"int.add.wrap":a+b,"int.sub.wrap":a-b,"int.mul.wrap":a*b}[name]%(1<<width)
        raise ValueError("unsupported operation "+name)

    def check(self):
        require(self.root["entry"]=="entry" and self.root["returns"]==["u32"],"unsupported return")
        for b in self.root["blocks"]:
            name=b["id"]
            self.premises=[]
            vals={p["name"]:self.fresh(p) for p in b["params"]}
            inv=invariant(b,tuple(vals.values()))
            if name==self.root["entry"]:
                self.require_all(inv,"entry from ABI")
            self.premises.append(inv)
            for i,ins in enumerate(b["ops"]):
                self.site=f"{name}.{i}"
                result=self.eval(ins,vals)
                if ins["out"]:
                    key=ins["out"][0]["name"]
                    require(key not in vals,"shadowed binding")
                    vals[key]=z.simplify(result)
            term=b["term"]
            def edge(target,condition):
                dst=target["target"]
                args=[vals[k] for k in target["args"]]
                self.require_all(z.Implies(condition,invariant(self.blocks[dst],args)),f"{name} -> {dst}")
            if term["op"]=="branch":
                guard=vals[term["cond"]]
                edge(term["then"],guard)
                edge(term["else"],z.Not(guard))
            elif term["op"]=="jump":
                edge(term,True)
            else:
                require(term["op"]=="ret","unexpected exit")
        self.validated=True
        return dict(core=self.plan.core,solver=z.get_version_string(),range_checks=self.buffer_proofs,
                    queries=self.queries,helper_proofs={k:v.proof_sha256 for k,v in self.calls.items()})
