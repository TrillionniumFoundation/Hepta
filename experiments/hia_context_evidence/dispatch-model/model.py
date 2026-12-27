"""A single-process model of the HIA dispatch gate. No Rust, SSH or worker is run."""
from collections import Counter, deque
from dataclasses import dataclass
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
VERSION="4334fd2a23041b5e565cfdca1a8bd82b140b857b"
# c is a sticky, locally observable cancellation. R and S abstract private
# semaphore reservations, distinct from completed acquisition at G.
PHASE=("W","Wc","P","Pc","R","Rc","S","Sc","G","Gc","A","Ac","B","Bc","E","F")
CHARGED=("R","Rc","S","Sc","G","Gc","A","Ac","B","Bc")
ACTIVE=("A","Ac","B","Bc","E")
# E is an unguarded dispatch in a deliberately broken variant only.
FIELDS=PHASE+("free","live","bad","n")
IDX={name:i for i,name in enumerate(FIELDS)}


@dataclass(frozen=True)
class Edge:
    label:str
    src:str
    dst:str
    df:int=0       # free permits, independently specified
    dl:int=0       # starts or ends the dispatch
    available:bool=False

    def delta(self):
        d=Counter({self.dst:1,"free":self.df,"live":self.dl})
        if self.src:
            d[self.src]-=1
        else:
            d["n"]+=1
        if self.dst in ACTIVE and self.src not in ACTIVE and (self.src,self.dst)!=("G","A"):
            d["bad"]+=1
        return d


def rules():
    yield Edge("arrive","","W")
    for src in ("W","P","R","S","G","A","B"):
        yield Edge("cancel_"+src,src,src+"c")
    # Biased poll of the local token. An uncontested poll can race the grant.
    yield Edge("poll_free","W","P")
    yield Edge("poll_reserved","R","S")
    yield Edge("biased_refusal","Wc","F")
    yield Edge("biased_refund","Rc","F",1)
    for flag in ("","c"):
        yield Edge("poll_pending"+flag,"P"+flag,"W"+flag)
        yield Edge("reserve_waiter"+flag,"W"+flag,"R"+flag,-1,available=True)
        yield Edge("reserve_polled"+flag,"P"+flag,"S"+flag,-1,available=True)
        yield Edge("acquire_direct"+flag,"P"+flag,"G"+flag,-1,available=True)
        yield Edge("acquire_reserved"+flag,"S"+flag,"G"+flag)
    # The second check is the local admission point. A cancellation can
    # arrive between this check and the first protected provider operation.
    yield Edge("check_refund","Gc","F",1)
    yield Edge("check_admit","G","A",dl=1)
    for flag in ("","c"):
        yield Edge("enter_body"+flag,"A"+flag,"B"+flag)
        yield Edge("finish"+flag,"B"+flag,"F",1,-1)
        # Drop includes pre-admission abandonment, an unwound error path,
        # or destruction of a suspended dispatch. It never restarts a job.
        for src in ("W","P"):
            yield Edge("drop_"+src+flag,src+flag,"F")
        for src in ("R","S","G"):
            yield Edge("drop_"+src+flag,src+flag,"F",1)
        for src in ("A","B"):
            yield Edge("drop_"+src+flag,src+flag,"F",1,-1)


NORMAL=tuple(rules())
MUTANTS={
    "early_release":Edge("early_release","B","E",1),
    "miss_recheck":Edge("miss_recheck","Gc","Ac",dl=1),
    "double_refund":Edge("double_refund","B","F",2,-1),
    "lost_refund":Edge("lost_refund","Gc","F"),
}


def require(condition,why):
    if not condition:
        raise ValueError(why)


def start(cap,n):
    return tuple({"W":n,"free":cap,"n":n}.get(x,0) for x in FIELDS)


def get(state,x):
    return state[IDX[x]]


def counted(state,names):
    return sum(get(state,x) for x in names)


def safe(state,cap):
    return (min(state)>=0 and counted(state,PHASE)==get(state,"n") and
            get(state,"free")+counted(state,CHARGED)==cap and
            get(state,"live")==counted(state,ACTIVE) and
            get(state,"E")==get(state,"bad")==0)


def compile_edge(e):
    return e,tuple((IDX[x],delta) for x,delta in e.delta().items() if delta)


def successor(state,step):
    e,changes=step
    if (e.src and get(state,e.src)==0) or (e.available and get(state,"free")==0):
        return None
    after=list(state)
    for i,delta in changes:
        after[i]+=delta
    return tuple(after)


def shortest(parents,state):
    path=[]
    while parents[state]:
        state,label=parents[state]
        path.append(label)
    return list(reversed(path))


def explore(cap,n,mutant=None):
    # Fixed-size orbit enumeration. Deferred arrivals are stuttering W callers.
    edges=[e for e in NORMAL if e.src]
    if mutant:
        edges.append(MUTANTS[mutant])
    edges=[compile_edge(e) for e in edges]
    initial=start(cap,n)
    parents={initial:None}
    queue=deque([initial])
    counts=Counter()
    peak=0
    late=None
    full=None
    while queue:
        state=queue.popleft()
        live=get(state,"live")
        peak=max(peak,live)
        if mutant:
            failed={"early_release":counted(state,("B","Bc","E"))>cap,
                    "miss_recheck":get(state,"bad")>0,
                    "double_refund":get(state,"free")+counted(state,CHARGED)>cap,
                    "lost_refund":get(state,"free")+counted(state,CHARGED)<cap}[mutant]
            if failed:
                return dict(steps=shortest(parents,state),live=live,free=get(state,"free"),
                            charged=counted(state,CHARGED),bad=get(state,"bad"),
                            phases={x:get(state,x) for x in PHASE if get(state,x)})
        else:
            require(safe(state,cap) and live<=cap,"reachable invariant violation")
            if live==cap and full is None:
                full=shortest(parents,state)
            if get(state,"Bc") and late is None:
                # Choose a witness where cancellation precedes entry into B.
                path=shortest(parents,state)
                if "cancel_A" in path:
                    late=path
            if get(state,"F")==n:
                require(get(state,"free")==cap,"quiescent leak")
        any_edge=False
        for edge in edges:
            new=successor(state,edge)
            if new is None:
                continue
            any_edge=True
            counts[edge[0].label]+=1
            if new not in parents:
                parents[new]=(state,edge[0].label)
                queue.append(new)
        if not mutant:
            require(any_edge or get(state,"F")==n,"unexpected sink")
    require(not mutant,"mutation not detected")
    require(set(counts)=={e.label for e,_ in edges} and late and full,"transition coverage")
    return dict(capacity=cap,callers=n,states=len(parents),edges=sum(counts.values()),
                covered_labels=len(counts),max_live=peak,full_witness=full,
                late_cancellation_then_body_witness=late)


def smt():
    # Each query asks for a witness. UNSAT for base, step and consequence
    # proves induction over finite histories with unbounded arrivals.
    lines=["(set-logic QF_LIA)"]
    checks=[]
    for name in ("cap",*FIELDS):
        lines.append(f"(declare-const {name} Int)")
    args=" ".join(f"({x} Int)" for x in FIELDS)
    def total(names):
        return "(+ "+" ".join(names)+")"
    clauses=["(> cap 0)",*(f"(>= {x} 0)" for x in FIELDS),
             f"(= n {total(PHASE)})",f"(= cap (+ free {total(CHARGED)}))",
             f"(= live {total(ACTIVE)})","(= E 0)","(= bad 0)"]
    lines.append(f"(define-fun invariant ({args}) Bool\n  (and "+" ".join(clauses)+"))")
    pre="(invariant "+" ".join(FIELDS)+")"
    base="(invariant "+" ".join({"free":"cap","W":"n","n":"n"}.get(k,"0") for k in FIELDS)+")"
    def check(label,goal,expected):
        lines.extend([f"; {label} expected {expected}","(push 1)",f"(assert {goal})",
                      "(check-sat)","(pop 1)"])
        checks.append((label,expected))
    check("initial",f"(and (> cap 0) (>= n 0) (not {base}))","unsat")
    check("capacity",f"(and {pre} (or (> live cap) (> {total(ACTIVE)} cap) (> free cap)))","unsat")
    check("quiescent",f"(and {pre} (= n F) (or (distinct free cap) (distinct live 0)))","unsat")
    check("tight",f"(and {pre} (= cap 4) (= live 4) (= n 5))","sat")
    for e in (*NORMAL,*MUTANTS.values()):
        guard=[pre]
        if e.src:
            guard.append(f"(> {e.src} 0)")
        if e.available:
            guard.append("(> free 0)")
        delta=e.delta()
        def nextval(x):
            k=delta[x]
            return x if not k else f"({'+' if k>0 else '-'} {x} {abs(k)})"
        post="(invariant "+" ".join(nextval(k) for k in FIELDS)+")"
        g=" ".join(guard)
        check("enabled_"+e.label,f"(and {g} (= cap 4) (= n 5))","sat")
        check("break_"+e.label,f"(and {g} (not {post}))","sat" if e.label in MUTANTS else "unsat")
    return "\n".join(lines)+"\n",checks


def build():
    require(len(set(e.label for e in NORMAL))==len(NORMAL),"duplicate rule")
    require(all(e.src!=e.dst and e.dst in PHASE and (not e.src or e.src in PHASE) for e in NORMAL),
            "bad control edge")
    source,checks=smt()
    main=explore(4,5)
    controls={k:explore(4,5,k) for k in MUTANTS}
    proof={"schema":"hia.dispatch-model.v1","runtime_reference":VERSION,
           "implementation_verified":False,"rule_count":len(NORMAL),
           "finite":main,"counterexamples":controls,
           "smt_sha256":hashlib.sha256(source.encode()).hexdigest(),
           "smt_expected_counts":dict(Counter(x for _,x in checks))}
    return {"obligations.smt2":source,"model.json":json.dumps(proof,sort_keys=True,indent=2)+"\n"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    for name,content in build().items():
        if args.write:
            (ROOT/name).write_bytes(content.encode())
        else:
            require((ROOT/name).read_bytes()==content.encode(),"stored model differs")
    print("dispatch model and reachability controls checked")
