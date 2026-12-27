"""Connect verifier symbolic read/write regions to descriptor slices on one allocation."""
import z3 as z
import pair_model as pm
from spec import wide,dual,request
from project import PARAMETERS
from profile_v5 import digest,bundle,require


def relocation():
    rows=[]
    base,cap,x,y,n,m=z.BitVecs("base cap x y n m",64)
    bounds=z.ULT(wide(base)+wide(cap),1<<64)
    a,b,c,d=map(wide,(x,y,n,m))
    A,B=wide(base+x),wide(base+y)
    # Single-slice endpoint lift, repeated for the other slice by substitution.
    frame=z.And(bounds,z.ULE(a+c,wide(cap)))
    view=z.Implies(frame,z.And(A==wide(base)+a,A+c==wide(base)+(a+c),z.ULT(A+c,1<<64),
                                   z.ULE(a,wide(cap)),z.ULT(a,a+c)==z.ULT(A,A+c)))
    rows.append(dual("view_absolute_endpoints",z.Not(view)))
    s,t=z.BitVecs("left_endpoint right_endpoint",65)
    order=z.Implies(z.And(bounds,z.ULE(s,wide(cap)),z.ULE(t,wide(cap))),
                    z.ULT(s,t)==z.ULT(wide(base)+s,wide(base)+t))
    rows.append(dual("translate_strict_order",z.Not(order)))
    instances=[view,z.substitute(view,(x,y),(n,m)),
               z.substitute(order,(s,a),(t,b+d)),z.substitute(order,(s,b),(t,a+c))]
    domain=z.And(frame,z.ULE(b+d,wide(cap)))
    relative=pm.intersects((a,a+c),(b,b+d))
    physical=pm.intersects((A,A+c),(B,B+d))
    rows.append(dual("preserve_actual_borrow_intersection",
                     z.And(domain,*instances,relative!=physical)))
    words=[z.BitVec(k,64) for k in PARAMETERS]
    goal,valid,unsafe,count_a,count_b,mut_a,mut_b=request(words)
    first,second=wide(words[2]),wide(words[4])
    alias=pm.intersects((first,first+wide(count_a)),(second,second+wide(count_b)))
    exclusive=z.Not(z.And(z.Or(mut_a,mut_b),alias))
    rows.append(dual("decision_uses_prior_exclusivity",z.Or(
        (goal==1)!=z.And(valid,exclusive),(goal==2)!=z.And(valid,z.Not(exclusive)))))
    return rows


def workers(old,proof):
    """Re-derive every prior address guard and policy => no-conflict theorem.

    The old geometry and 34 schedule proofs are identified by the pinned
    transcript. Only the original policy prefix is re-solved here.
    """
    from elf_bytes import compare,code,disassembly
    terms={}
    for item,bound in zip(old["records"],proof["actors"],strict=True):
        name,key=item["name"],item["name"]+"."+item["variant"]
        obj,final=bytes.fromhex(item["obj_hex"]),bytes.fromhex(item["final_hex"])
        body,meta=compare(name,obj,final)
        listing=disassembly(final,meta,body)
        require(bound["key"]==key and bound["text_sha256"]==digest(body) and
                bound["linked_sha256"]==digest(final) and bound["object_sha256"]==digest(obj) and
                listing==item["listing"],"prior actual ELF binding")
        terms[key]=(name,meta,code(meta,body,listing))
    checks=[]
    for pair in proof["pairs"]:
        env=pm.Scope()
        a,b=pm.Actor(env,"A",*terms[pair["left"]]),pm.Actor(env,"B",*terms[pair["right"]])
        p=pm.Pair(env,a,b)
        env.prove("no_read_write_or_write_write_conflict",p.policy,p.quiet)
        require(env.report==pair["queries"][:len(env.report)],"exact old guard and address queries")
        # Verify that the very same predicate is what this pair's policy uses.
        # The remaining p.valid preconditions stay with the host and wrapper.
        def held(actor):
            return wide(actor.ptr),wide(actor.ptr)+wide(actor.n)
        required=z.Not(pm.intersects(held(a),held(b))) if a.mutable or b.mutable else env.yes
        require(z.eq(required,p.exclusive) and z.eq(p.policy,z.And(p.valid,required)),
                "prior admission predicate changed")
        schedules=[list(order) for order in p.schedules()]
        require(schedules==pair["schedules"] and all(next(q["result"] for q in pair["queries"]
                if q["name"]=="schedule_"+"_".join(order))=="unsat" for order in schedules),
                "prior schedule coverage")
        checks.append(dict(left=pair["left"],right=pair["right"],left_mode="mut" if a.mutable else "read",
                           right_mode="mut" if b.mutable else "read",left_limit=a.extent,right_limit=b.extent,
                           prefix=env.report,schedules=len(schedules),pair_sha256=digest(bundle(pair))))
    require(len(checks)==11 and sum(q["schedules"] for q in checks)==34,"prior pair count")
    return checks
