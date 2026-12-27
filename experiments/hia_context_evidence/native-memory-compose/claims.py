"""Two independent parsers for each ground, quantifier-free counterexample."""
import z3 as z
import cvc5
from profile_v5 import require,digest


class Proof:
    def __init__(self,query=None):
        self.ctx=z.main_ctx()
        self.yes=z.BoolVal(True)
        self.no=z.BoolVal(False)
        self.M=self.array("caller")
        self.queries=[]
        self.facts={}
        self.known=set()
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
        if want=="unsat":
            self.facts[label]=z.Not(term)
            self.known.add(self.facts[label])
        if self.query==label:
            self.script=script
        self.queries.append(dict(name=label,z3=want,cvc5=want,query_sha256=digest(script.encode())))

    def prove(self,label,domain,conclusion):
        self.ask(label,z.And(domain,z.Not(conclusion)))

    def witness(self,label,*facts):
        self.ask("witness_"+label,z.And(*facts),"sat")

    def instance(self,label,bindings):
        bindings=list(bindings)
        require(all(z.is_const(x) and x.decl().kind()==z.Z3_OP_UNINTERPRETED and x.sort()==v.sort()
                    for x,v in bindings) and len({x for x,_ in bindings})==len(bindings),
                "only typed, distinct free variables may be instantiated")
        instance=z.substitute(self.facts[label],*bindings)
        self.known.add(instance)
        return instance

    def derive(self,label,premise,conclusion,lemmas,*,propositional=False):
        # Every discharged premise must itself be a checked result, or a
        # capture-free substitution instance of a checked result.
        require(all(term in self.known for term in lemmas),"unproved lemma")
        term=z.And(*lemmas,premise,z.Not(conclusion))
        if propositional:
            # Conservative relaxation: keep the Boolean skeleton, replace
            # every distinct non-logical atom by an independent truth value.
            # Identical Z3 ASTs, including variable names, share one symbol.
            atoms={}
            memo={}
            def encode(x):
                if x in memo:
                    return memo[x]
                if z.is_and(x):
                    y=z.And(*map(encode,x.children()))
                elif z.is_or(x):
                    y=z.Or(*map(encode,x.children()))
                elif z.is_not(x):
                    y=z.Not(encode(x.arg(0)))
                elif z.is_implies(x):
                    y=z.Implies(encode(x.arg(0)),encode(x.arg(1)))
                elif z.is_true(x) or z.is_false(x):
                    y=x
                else:
                    y=atoms.setdefault(x,z.Bool("premise_"+str(len(atoms))))
                memo[x]=y
                return y
            term=encode(term)
        self.ask(label,term)
        result=z.Implies(premise,conclusion)
        self.facts[label]=result
        self.known.add(result)
        return result
