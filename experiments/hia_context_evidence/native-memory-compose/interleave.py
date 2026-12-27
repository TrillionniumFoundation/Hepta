"""All six-event linear extensions and alias-free commutation on a 64-bit byte array."""
from itertools import permutations
import z3 as z
from workers import reference,LABELS
from profile_v5 import require

EVENTS=("AR","AW","BR","BW","CR","DR")


def orders():
    for row in permutations(EVENTS):
        if row.index("AR")<row.index("AW") and row.index("BR")<row.index("BW"):
            yield row


def prove(env,actors,links,gates):
    # Fresh addresses, payloads and flags give a theorem strictly stronger
    # than the required instances. The required ABI substitutions are checked separately.
    widths=tuple(a.width for a in actors)
    require(widths==(1,1,8,1) and tuple(a.mutable for a in actors)==(True,True,False,False),"task layout")
    ptr=[z.BitVec(s+"_address",64) for s in LABELS]
    data=[z.BitVec(s+"_argument",64) for s in LABELS]
    take=[z.Bool(s+"_ready") for s in LABELS]
    hit=[z.Bool(s+"_shared_read") for s in LABELS]
    on=[z.And(t,h) for t,h in zip(take,hit,strict=True)]
    constraints=[z.Implies(take[2],hit[2])]
    for i in (0,1):
        for j in range(4):
            if i!=j:
                for k in range(widths[j]):
                    constraints.append(z.Implies(z.And(on[i],on[j]),ptr[i]!=ptr[j]+k))
    quiet=z.And(*constraints)
    # Instantiate exactly the premises of the array proof on the workers.
    bindings=[*zip(take,gates,strict=True),*zip(hit,[a.read for a in actors],strict=True),
              *zip(ptr,[a.address for a in actors],strict=True),*zip(data,[a.delta for a in actors],strict=True)]
    instantiated=z.substitute(quiet,*bindings)
    normal=[z.Implies(g,a.normal) for g,a in zip(gates,actors,strict=True)]
    guard=env.derive("controller_to_four_actual_workers",env.yes,z.And(instantiated,*normal),
               links,propositional=True)
    first=env.M
    solo=[reference(i,ptr[i],data[i],hit[i],first) for i in range(4)]

    for i,a in enumerate(actors):
        actual=reference(i,a.address,a.delta,a.read,first)
        require(all(old is None and new is None or z.eq(z.substitute(old,*bindings),new)
                    for old,new in zip(solo[i],actual,strict=True)),"exact scalar operation instance")

    def apply(current,i,value):
        return z.If(on[i],z.Store(current,ptr[i],value),current)

    def replay(row):
        seen={}
        current=first
        for event in row:
            i=LABELS.index(event[0])
            if event[1]=="R":
                seen[i]=reference(i,ptr[i],data[i],hit[i],current)
            else:
                require(event[1]=="W" and i in (0,1) and i in seen,"read before store")
                current=apply(current,i,seen[i][1])
        return current,seen

    independent=apply(apply(first,0,solo[0][1]),1,solo[1][1])
    spot=z.BitVec("arbitrary_observed_address",64)
    unaffected=z.And(*[z.Implies(on[i],spot!=ptr[i]) for i in (0,1)])
    env.prove("outside_writes_is_unchanged",unaffected,z.Select(independent,spot)==z.Select(first,spot))
    for i in (0,1):
        env.prove(LABELS[i]+"_write_is_visible",z.And(quiet,on[i]),z.Select(independent,ptr[i])==solo[i][1])
    env.witness("both_updates_and_read_only_alias",quiet,*on,ptr[2]+7==ptr[3],
                ptr[0]==1,ptr[1]==2,ptr[2]==3,independent!=first)
    # Deduplicate only by AST identity of the entire violation predicate.
    representatives=[]
    classes=[]
    linked=[]
    for row in orders():
        final,seen=replay(row)
        bad=[final!=independent]
        for i in range(4):
            bad.append(z.And(take[i],seen[i][0]!=solo[i][0]))
        term=z.And(quiet,z.Or(*bad))
        group=next((i for i,x in enumerate(representatives) if z.eq(x,term)),None)
        if group is None:
            group=len(representatives)
            representatives.append(term)
            label="interleaving_"+str(group)
            env.derive(label,quiet,z.Not(z.Or(*bad)),[])
            applied=env.instance(label,bindings)
            require(z.eq(applied.arg(0),instantiated),"same non-interference premise")
            linked.append(applied)
        classes.append([" ".join(row),group])
    require(len(classes)==180,"all 6! / 4 linear extensions")
    env.derive("controller_to_all_180_final_arrays_and_results",env.yes,
               z.And(*normal,*[term.arg(1) for term in linked]),[guard,*linked],propositional=True)
    # Rejected, counterfactual observations only. No target execution.
    a,b=replay(("AR","AW","BR","BW","CR","DR"))
    c,d=replay(("AR","BR","AW","BW","CR","DR"))
    env.witness("if_exclusive_alias_were_ignored",on[0],on[1],ptr[0]==ptr[1],
                data[0]==1,data[1]==2,z.Select(first,ptr[0])==0,
                z.Select(a,ptr[0])==3,z.Select(c,ptr[0])==2,b[1][0]!=d[1][0])
    _,before=replay(("CR","AR","AW","BR","BW","DR"))
    _,after=replay(("AR","AW","CR","BR","BW","DR"))
    env.witness("if_last_lane_were_ignored",on[0],on[2],ptr[2]==16,ptr[0]==23,
                data[0]==1,data[2]==0,before[2][0]==1,after[2][0]==0)
    return dict(count=len(classes),distinct=len(representatives),classes=classes)
