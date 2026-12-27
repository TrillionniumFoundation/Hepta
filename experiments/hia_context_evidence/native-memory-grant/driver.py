"""Reuse the frozen checker and separate its exact argument equations."""
import z3 as z
from profile_v5 import require
from machines import abstract,body,full

NAMES=("borrow_pair","waves","dispatch","hia_memory_grant_v1")


def prove(proof,program,spans,ops):
    fns={f["name"]:f for f in program.as_dict()["functions"]}
    require(tuple(fns)==NAMES and program.as_dict()["exports"]==["hia_memory_grant_v1"],"private function inventory")
    target={spans[name][0]:(name,len(fns[name]["params"])) for name in NAMES}
    frames,results={},[]
    absolute={"entry":0}
    for role in ("entry","hia_memory_grant_v1","borrow_pair","waves","dispatch"):
        top=role=="entry"
        params=fns["hia_memory_grant_v1" if top else role]["params"]
        args=[z.BitVec(role+"_"+p["name"],int(p["type"][1:])) for p in params]
        tokens=[z.BitVec(role+"_result_"+str(i),32) for i in range(1 if top else 12 if role=="hia_memory_grant_v1" else 0)]
        expected,events=(tokens[0],[("hia_memory_grant_v1",args)]) if top else abstract(fns[role],args,tokens)
        ret,calls,trace=body(role,spans[role],ops,target,args,frames.get(role),tokens)
        require(len(events)==len(calls)==len(tokens),"call count")
        bad=[ret!=full(expected)]
        for (name,xs),(child,ys),frame in zip(events,calls,trace["children"],strict=True):
            require(name==child==frame[0] and len(xs)==len(ys),"exact call sequence")
            bad.extend(x!=y for x,y in zip(xs,ys,strict=True))
            layout=frame[1:3]
            require(frames.setdefault(name,layout)==layout,"all actual relative layouts agree")
            base=absolute[role]+frame[3]
            require(absolute.setdefault(name,base)==base,"all actual depths agree")
        # Repetition is checked by structural equality, including all free variables.
        parts=[]
        for i,predicate in enumerate(bad):
            prior=next((j for j in range(i) if z.eq(predicate,bad[j])),None)
            if prior is None:
                proof.ask(f"{role}_machine_word_{i}",predicate)
            parts.append(i if prior is None else prior)
        trace.update(equal_to=parts)
        trace.update(name=role,absolute_depth=trace["depth"]-absolute[role])
        results.append(trace)
    require(max(x["absolute_depth"] for x in results)<=16384 and
            sum(x["visited"]+len(x["unused"]) for x in results)==len(ops),"stack and complete decoder coverage")
    return results
