"""Link real worker ABI inputs through the exact HIA calls to race exclusion."""
from itertools import combinations
import z3 as z
from profile_v5 import require
from machines import abstract, full
from spec import request,wide
from pair_model import intersects

I=range(4)
EDGES=tuple(combinations(I,2))
PARAMS=("owner","base","capacity","p0","n0","p1","n1","p2","n2","i2","p3","n3","grants","occupied")


def setbit(x,i):
    return z.Extract(i,i,x)==1


def match(env,fns):
    # The same universally quantified pair lemma applies to all ten call sites.
    words=[z.BitVec("pair_arg_"+str(i),64) for i in range(6)]
    expected,valid,conflict,n,m,wa,wb=request(words)
    result,calls=abstract(fns["borrow_pair"],words,[])
    require(not calls,"leaf")
    left=request(words[:4]+words[2:4])
    right=request(words[:2]+words[4:]+words[4:])
    x,y=wide(words[2]),wide(words[4])
    overlap=intersects((x,x+wide(n)),(y,y+wide(m)))
    env.ask("pair_matches_request",full(result)!=expected)
    env.ask("pair_self_cross_facts",z.Or((left[0]!=0)!=left[1],(right[0]!=0)!=right[1],
            valid!=z.And(left[1],right[1]),(expected==2)!=z.And(valid,z.Or(wa,wb),overlap)))
    # The helper may regard an exclusive view paired with itself as conflicting.
    # The caller must use nonzero, rather than equality to 1, for validity.
    env.witness("valid_exclusive_self",left[1],left[0]==2)
    env.ask("pair_normalized_status",z.Or(full(z.Extract(31,0,expected))!=expected,
            (z.Extract(31,0,expected)!=0)!=valid,(z.Extract(31,0,expected)!=2)!=(expected!=2)))
    return words


def project(env,program,actors):
    fns={fn["name"]:fn for fn in program.as_dict()["functions"]}
    generic=match(env,fns)
    root=fns["borrow_batch"]
    require(root["params"]==[dict(name=k,type="u64") for k in PARAMS],"public ABI")
    owner,base,cap,grants,busy=z.BitVecs("owner base cap grants busy",64)
    a,b,c,d=actors
    xs=[owner,base,cap,a.ptr,a.n,b.ptr,b.n,c.ptr,c.n,c.i,d.ptr,d.n,grants,busy]
    tokens=[z.BitVec("returned_"+str(i),32) for i in range(12)]
    out,events=abstract(root,xs,tokens)
    # Connect every edge to the two exact slices seen by the self checks.
    positions=[(j,i) for i in I for j in (i,*range(i))]
    require(len(events)==12 and events[10][0]=="waves" and events[11][0]=="dispatch"
            and z.eq(out,tokens[11]),"caller inventory")
    views={i:events[positions.index((i,i))][1][2:4] for i in I}
    code={}
    for k,(j,i) in enumerate(positions):
        name,args=events[k]
        require(name=="borrow_pair" and all(z.eq(x,y) for x,y in zip(args,[owner,cap,*views[j],*views[i]],strict=True)),
                "pair argument binding")
        code[j,i]=tokens[k]
    rows=[z.Extract(31,0,x) for x in events[10][1]]
    plan,extra=abstract(fns["waves"],rows,[])
    require(not extra and z.eq(events[11][1][0],full(tokens[10])),"group call")
    status,extra=abstract(fns["dispatch"],[plan,events[11][1][1]],[])
    require(not extra,"dispatch leaf")
    ready=[z.And(status!=0xffffffff,setbit(status,16+i)) for i in I]
    bad=[(status==0xffffffff)!=z.Or(z.UGT(grants,15),z.UGT(busy,15))]
    for i in I:
        bad.append(z.And(ready[i],z.Or(code[i,i]==0,setbit(busy,i))))
    for j,i in EDGES:
        bad.append(z.And(ready[j],ready[i],code[j,i]==2))
    env.ask("actual_dispatch_ready_requires_nonzero_self_and_zero_conflicts",z.Or(*bad))
    env.witness("fully_ready_tokens",z.And(*ready))

    # Identify every descriptor field with the ABI of the worker it will carry.
    for i,worker in enumerate(actors):
        start,desc=views[i]
        result,valid,_,length,_,mut,_=request([owner,cap,start,desc,start,desc])
        q=worker.tag
        require(z.eq(start,worker.ptr-base),"actual start subtraction")
        absolute=z.And(base!=0,z.ULE(cap,~base),z.UGE(worker.ptr,base))
        eligible=z.And(absolute,setbit(grants,i),z.ULE(worker.n,worker.extent),
                       z.And(z.UGE(worker.n,8),z.ULE(worker.i,worker.n-8)) if i==2 else env.yes)
        identity=z.And(owner!=0,z.ULE(owner,0xffffffff))
        contained=z.ULE(wide(start)+wide(worker.n),wide(cap))
        env.prove(q+"_descriptor_exact_if_valid",valid,z.And(
            identity,eligible,contained,length==worker.n,mut==worker.mutable,result!=0))
        env.prove(q+"_authorized_relative_view_passes",z.And(eligible,identity,contained),valid)
        env.prove(q+"_absolute_storage_and_nontrapping_abi",
                  z.And(eligible,z.ULE(wide(worker.ptr)+wide(worker.n),wide(base)+wide(cap))),
                  z.And(worker.normal,wide(base)+wide(start)==wide(worker.ptr),
                        z.ULT(wide(base)+wide(cap),1<<64)))
    # Substitute the exact helper outputs into the public ready terms.
    # Prove the link for actual self and cross events without any assumed
    # value for a return token. All event arguments above are token-free.
    bindings=[]
    for k in range(10):
        leaf_args=events[k][1]
        value,nested=abstract(fns["borrow_pair"],leaf_args,[])
        require(not nested,"pair leaf")
        # By pair_matches_request the 32-bit value equals the low 32
        # bits of request. Check this is the very same substitution.
        inst=env.instance("pair_matches_request",zip(generic,leaf_args,strict=True))
        expected=request(leaf_args)[0]
        require(z.eq(inst,z.Not(full(value)!=expected)),"exact pair lemma instance")
        bindings.append((tokens[k],z.Extract(31,0,expected)))
    gate=[z.substitute(x,*bindings) for x in ready]
    return dict(base=base,cap=cap,generic=generic,bindings=bindings,views=views,
                positions=positions,events=events,gate=gate)


def geometry(env):
    # Generic non-wrapping arithmetic, instantiated by each actual descriptor.
    base,cap,p,n=z.BitVecs("origin capacity pointer length",64)
    B=wide(base)
    env.prove("relative_start_uses_true_pointer",z.UGE(p,base),B+wide(p-base)==wide(p))
    env.prove("absolute_end_equality",B+wide(p-base)==wide(p),B+(wide(p-base)+wide(n))==wide(p)+wide(n))
    env.prove("physical_capacity",z.ULE(cap,~base),z.ULT(B+wide(cap),1<<64))
    # Add the common allocation base to a relative endpoint. Both sums
    # fit in 65 bits. Instantiate endpoint = wide(p-base)+wide(n).
    endpoint=z.BitVec("relative_end",65)
    env.prove("relative_end_within_physical_limit",z.ULE(endpoint,wide(cap)),
              z.ULE(B+endpoint,B+wide(cap)))
    env.prove("relative_end_within_physical_limit_instantiation",
              z.And(B+wide(p-base)==wide(p),z.ULE(B+(wide(p-base)+wide(n)),B+wide(cap))),
              z.ULE(wide(p)+wide(n),B+wide(cap)))
    r,s,u,v,limit=z.BitVecs("left_start left_end right_start right_end limit",65)
    inside=z.And(z.ULE(r,s),z.ULE(s,limit),z.ULE(u,v),z.ULE(v,limit),z.ULT(limit,1<<64),
                 z.ULT(B+limit,1<<64))
    left,right=z.BitVecs("earlier later",65)
    translation=z.Implies(z.And(z.ULT(left,1<<64),z.ULT(right,1<<64)),
                          z.ULT(left,right)==z.ULT(B+left,B+right))
    env.ask("translation_preserves_unsigned_order",z.Not(translation))
    instances=[z.substitute(translation,(left,a),(right,b)) for a,b in ((r,s),(u,v),(r,v),(u,s))]
    env.prove("relative_disjoint_means_physical_disjoint",z.And(inside,*instances),
              intersects((r,s),(u,v))==intersects((B+r,B+s),(B+u,B+v)))
    # One-byte store and another task's arbitrary byte lane. Inactive reads
    # or writes are no-ops and need no address inequality.
    x,y=z.BitVecs("store_address load_address",64)
    j,width=z.BitVecs("lane width",64)
    first,other=wide(x),wide(y)
    valid=z.And(z.ULE(r,first),z.ULT(first,s),z.ULE(u,other),
                z.Or(width==1,width==8),z.ULT(j,width),
                z.ULE(other+wide(width),v),z.ULT(v,1<<64),z.ULT(s,1<<64))
    env.prove("any_active_store_excludes_every_lane",z.And(valid,z.Not(intersects((r,s),(u,v)))),
              z.And(x!=y+j,wide(y+j)==other+wide(j)))
    return (base,cap,p,n), (base,limit,r,s,u,v), (r,s,u,v,x,y,j,width)


def apply(env,name,symbols,inputs):
    return env.instance(name,zip(symbols,inputs,strict=True))


def connect(env,ctx,actors,geometry_symbols):
    # Only already proven implications are admitted as lemmas.
    base,cap=ctx["base"],ctx["cap"]
    end_symbols,overlap_symbols,lane_symbols=geometry_symbols
    base_var=end_symbols[0]
    facts=[]
    links=[env.instance("actual_dispatch_ready_requires_nonzero_self_and_zero_conflicts",ctx["bindings"])]
    for k in range(10):
        args=ctx["events"][k][1]
        val=request(args)
        term=ctx["bindings"][k][1]
        # The wide result is always one of 0, 1 and 2. Bridge status bits
        # to validity and the conflict test without making a host assertion.
        norm=apply(env,"pair_normalized_status",ctx["generic"],args)
        lemma=env.derive("slot_status_"+str(k),env.yes,
                    z.And(z.Implies(z.Not(term==0),val[1]),z.Implies(z.Not(term==2),val[0]!=2)),[norm])
        links.append(lemma)
    for i,a in enumerate(actors):
        args=ctx["events"][ctx["positions"].index((i,i))][1]
        valid=request(args)[1]
        q=a.tag
        cover=apply(env,"relative_end_within_physical_limit",(base_var,end_symbols[1],
                    z.BitVec("relative_end",65)),(base,cap,wide(a.ptr-base)+wide(a.n)))
        lemmas=[env.facts[q+"_descriptor_exact_if_valid"],env.facts[q+"_absolute_storage_and_nontrapping_abi"],
                cover,apply(env,"absolute_end_equality",end_symbols,(base,cap,a.ptr,a.n)),
                apply(env,"relative_start_uses_true_pointer",(base_var,end_symbols[2]),(base,a.ptr)),
                apply(env,"relative_end_within_physical_limit_instantiation",end_symbols,(base,cap,a.ptr,a.n))]
        selected=z.And(a.normal,wide(base)+wide(a.ptr-base)==wide(a.ptr),
                   wide(base)+(wide(a.ptr-base)+wide(a.n))==wide(a.ptr)+wide(a.n),
                   z.ULE(wide(a.ptr-base)+wide(a.n),wide(cap)),z.ULT(wide(base)+wide(cap),1<<64))
        links.append(env.derive(q+"_view_to_actual_worker",valid,selected,lemmas))
        env.prove(q+"_all_accessed_endpoints",z.And(a.normal,a.read),z.And(
                 z.ULE(a.held[0],wide(a.address)),z.ULT(a.held[0],a.held[1]),
                 z.ULE(wide(a.address)+a.width,a.held[1]),z.ULT(a.held[1],1<<64)))
        facts.append((valid,selected))
    for i,j in EDGES:
        if i>=2:
            continue
        a,b=actors[i],actors[j]
        args=ctx["events"][ctx["positions"].index((i,j))][1]
        admitted=request(args)[0]!=2
        x,y=wide(a.ptr-base),wide(b.ptr-base)
        input_bounds=(x,x+wide(a.n),y,y+wide(b.n))
        m=ctx["generic"]
        relative=apply(env,"relative_disjoint_means_physical_disjoint",overlap_symbols,
                       (base,wide(cap),*input_bounds))
        translation=[]
        for e,f in ((0,1),(2,3),(0,3),(2,1)):
            translation.append(apply(env,"translation_preserves_unsigned_order",
                (overlap_symbols[0],z.BitVec("earlier",65),z.BitVec("later",65)),(base,input_bounds[e],input_bounds[f])))
        physical=z.Not(intersects(a.held,b.held))
        lemmas=[env.facts[t.tag+"_descriptor_exact_if_valid"] for t in (a,b)]
        lemmas.append(apply(env,"pair_self_cross_facts",m,args))
        domain=z.And(*facts[i],*facts[j],admitted)
        label=a.tag+b.tag
        r,s,u,v=input_bounds
        separate=z.Not(intersects((r,s),(u,v)))
        B=wide(base)
        translated=z.Not(intersects((B+r,B+s),(B+u,B+v)))
        rel_claim=env.derive(label+"_relative_separation",z.And(facts[i][0],facts[j][0],admitted),
                             separate,lemmas)
        physical_claim=env.derive(label+"_origin_translation",z.And(facts[i][1],facts[j][1],separate),
                                  translated,[relative,*translation])
        end_claim=env.derive(label+"_exact_abi_intervals",z.And(facts[i][1],facts[j][1],translated),
                             physical,[])
        links.append(env.derive(label+"_physical_exclusion",domain,physical,
                                [rel_claim,physical_claim,end_claim],propositional=True))
        active=z.And(a.normal,b.normal,physical,a.read,b.read)
        lanes=[apply(env,"any_active_store_excludes_every_lane",lane_symbols,(*a.held,*b.held,
                a.address,b.address,a.u(k),b.u(b.width))) for k in range(b.width)]
        unequal=[a.address!=b.address+k for k in range(b.width)]
        if b.mutable:
            unequal.append(b.address!=a.address+0)
        cover=[env.facts[t.tag+"_all_accessed_endpoints"] for t in (a,b)]
        links.append(env.derive(label+"_concrete_lanes",active,z.And(*unequal),[*cover,*lanes]))
    env.prove("word_always_reads_if_normal",actors[2].normal,actors[2].read)
    links.append(env.facts["word_always_reads_if_normal"])
    return links
