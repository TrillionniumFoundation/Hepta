"""Two independent parsers for each ground, quantifier-free counterexample."""
import z3 as z
import cvc5
from hashlib import sha256
from itertools import combinations
from dataclasses import dataclass

N=1568
HEADER=640
LENGTHS=(2208,N,N)
EXPORT="wsp_f64_196_transaction"


def require(value,label):
    if not value:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


class Proof:
    def __init__(self,query=None):
        self.yes=z.BoolVal(True)
        self.M=self.array("caller")
        self.queries=[]
        self.query=query
        self.script=None

    def array(self,name):
        return z.Array(name,z.BitVecSort(64),z.BitVecSort(8))

    def ask(self,label,term,want="unsat"):
        require(all(q["name"]!=label for q in self.queries),"unique query")
        s=z.Solver()
        s.add(term)
        script="(set-logic QF_ABV)\n"+s.sexpr()+"\n(check-sat)\n"
        fresh=z.Solver(ctx=z.Context())
        fresh.set(timeout=15000)
        fresh.from_string(script)
        answer=str(fresh.check())
        require(len(fresh.assertions())==1 and answer==want,label+" Z3 "+answer)
        solver=cvc5.Solver()
        solver.setOption("tlimit-per","15000")
        parser=cvc5.InputParser(solver)
        parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,script,label+".smt2")
        names=[]
        while True:
            command=parser.nextCommand()
            if command.isNull():
                break
            name=command.getCommandName()
            require(name in ("set-logic","declare-fun","assert","check-sat"),"SMT vocabulary")
            answer=command.invoke(solver,parser.getSymbolManager()).strip()
            require(answer==(want if name=="check-sat" else ""),label+" cvc5 "+answer)
            names.append(name)
        require(names==["set-logic",*(["declare-fun"]*(len(names)-3)),"assert","check-sat"]
                and len(solver.getAssertions())==1,"complete solver replay")
        if self.query==label:
            self.script=script
        self.queries.append(dict(name=label,z3=want,cvc5=want,query_sha256=digest(script.encode())))

    def prove(self,label,domain,conclusion):
        self.ask(label,z.And(domain,z.Not(conclusion)))

    def witness(self,label,*facts):
        self.ask("witness_"+label,z.And(*facts),"sat")


def u(x,width=64):
    return z.BitVecVal(x,width)


def wide(x):
    return z.ZeroExt(1,x)


def word(memory,p):
    return z.Concat(*(z.Select(memory,p+i) for i in reversed(range(8))))


def finite(bits):
    return z.Extract(62,52,bits)!=0x7ff


class Inputs:
    def __init__(self,env):
        self.ptrs=z.BitVecs("artifact expected replacement",64)
        self.k=z.BitVec("offset",64)
        self.lens=z.BitVecs("artifact_length expected_length replacement_length",64)
        self.M=env.M

    def abi(self,segment):
        lengths=self.lens if segment=="entry" else [u(n) for n in LENGTHS]
        return [(ptr,n) for ptr,n in zip(self.ptrs,lengths,strict=True)]

    def domain(self,segment):
        return z.BoolVal(True) if segment=="entry" else z.ULE(self.k,N)


@dataclass
class End:
    path: object
    target: str
    value: object
    memory: object
    accesses: list
    valid: object


def abi_reason(abi,stage):
    if stage==0:
        return u(0)
    if stage<=3:
        p,n=abi[stage-1]
        return z.If(z.UGT(n,2208),u(1),z.If(z.And(n!=0,p==0),u(2),
                    z.If(z.UGE(wide(p)+wide(n),1<<64),u(3),u(0))))
    require(stage in (4,5),"alias stage")
    (p,n),(q,b)=[abi[j] for j in (0,stage-3)]
    alias=z.And(n!=0,b!=0,z.ULT(p,q+b),z.ULT(q,p+n))
    return z.If(alias,u(4),u(0))


def expected(x,segment):
    A,E,R=x.ptrs
    k,M=x.k,x.M
    more=z.ULT(k,N)
    addr=A+HEADER+k
    def load(at):
        return ("R",at,z.Select(M,at))
    if segment=="entry":
        valid=z.And(*[n==c for n,c in zip(x.lens,LENGTHS,strict=True)])
        return [(valid,"validate",u(0),M,[]),(z.Not(valid),"return",u(1),M,[])]
    if segment=="write_loop":
        byte=z.Select(M,R+k)
        return [(z.Not(more),"return",u(0),M,[]),
                (more,"write_loop",k+1,z.Store(M,addr,byte),[load(R+k),("W",addr,byte)])]
    require(segment=="validate","cut")
    aligned=(k&7)==0
    good=z.And(finite(word(M,E+k)),finite(word(M,R+k)))
    same=z.Select(M,addr)==z.Select(M,E+k)
    gates=[load(p+k+d) for p in (E,R) for d in (7,6)]
    payload=[load(addr),load(E+k)]
    rows=[(z.Not(more),"write_loop",u(0),M,[]),
          (z.And(more,aligned,z.Not(good)),"return",u(3),M,gates)]
    for enable,reads in ((z.And(more,aligned,good),gates+payload),(z.And(more,z.Not(aligned)),payload)):
        rows.extend([(z.And(enable,same),"validate",k+1,M,reads),
                     (z.And(enable,z.Not(same)),"return",u(2),M,reads)])
    return rows


def compare(env,x,label,segment,paths):
    """Both interpreters must refine the same independently defined cutpoint relation."""
    domain=x.domain(segment)
    cases=expected(x,segment)
    names=[(target,len(accesses)) for _,target,_,_,accesses in cases]
    require(len(names)==len(set(names)),"distinct event shapes")
    guards=[path.path for path in paths]
    env.prove(label+"_exact_partition",domain,
              z.And(z.Or(*guards),*[z.Not(z.And(a,b)) for a,b in combinations(guards,2)]))
    env.prove(label+"_no_trap_and_bounds",domain,z.And(*[
        z.Implies(row.path,z.And(row.valid,row.target!="abort")) for row in paths]))
    summary=[]
    for index,(cond,target,value,memory,events) in enumerate(cases):
        matches=[row for row in paths if row.target==target and len(row.accesses)==len(events)]
        require(matches,"reachable transition has an implementation")
        equal=[]
        for row in matches:
            aligned=[row.value==value,row.memory==memory]
            for (kind,addr,byte),(other,p,b) in zip(row.accesses,events,strict=True):
                aligned.extend([kind==other,addr==p,byte==b])
            equal.append(z.Implies(row.path,z.And(*aligned)))
        equivalent=z.And(z.Or(*[v.path for v in matches])==cond,*equal)
        env.prove(label+"_transition_"+str(index),domain,equivalent)
        summary.append(dict(destination=target,order="".join(e[0] for e in events)))
    return dict(structural_paths=len(paths),outcomes=summary)
