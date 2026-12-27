"""Acyclic symbolic execution of the three actual HIA admission-gate bodies.

Callees and buffer primitives are assumed to return normally with their stated
effects. No inference about correctness of the three abstracted callees.
"""
from collections import namedtuple
from copy import deepcopy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import pretty,compact,sha,need,cli
from exercise import prepare,CORE

View=namedtuple("View","name writable")
State=namedtuple("State","path events live loans copied")
GATE=("authorize_frames","authorize","validate_payload")
EXT=("joint_joined","admit_f0","make_frames")
KEYS=("render","admit","frames","length","byte_index","m","q","l","s","argc")


def model(gate,z):
    make=lambda name:z.BitVec(name,32 if name in KEYS[:3] else 64)
    variables=list(map(make,KEYS))
    render,admit,frames,n,k,*dimensions=variables
    buffers=[View(name,i>=3) for i,name in enumerate(("app","lib","decl","out","proof"))]
    bounds=z.And(z.UGT(n,0),z.ULE(n,16376))
    validate=z.And(render==0,bounds)
    link=z.And(validate,admit==0)
    wanted=z.If(render!=0,render,z.If(z.Not(bounds),z.BitVecVal(35,32),z.If(admit!=0,admit,frames)))
    bad=[]
    def claim(st,ok):
        bad.append(z.And(st.path,z.Not(ok)))
    def call(name,argv,st):
        if name in GATE:
            fn=gate[name]
            def block(key,values,current,visited):
                need(key not in visited,"cyclic gate")
                body,=[b for b in fn["blocks"] if b["id"]==key]
                env={p["name"]:v for p,v in zip(body["params"],values,strict=True)}
                def step(i,s,local):
                    if i==len(body["ops"]):
                        term=body["term"]
                        if term["op"]=="ret":
                            one,=term["values"]
                            return [(local[one],s)]
                        need(term["op"]=="branch","unmodeled terminator")
                        cond=local[term["cond"]]
                        paths=[]
                        for label,guard in [("then",cond),("else",z.Not(cond))]:
                            target=term[label]
                            paths+=block(target["target"],[local[a] for a in target["args"]],
                                         s._replace(path=z.And(s.path,guard)),visited|{key})
                        return paths
                    op=body["ops"][i]
                    done=[]
                    for answer,updated in action(name,op,[local[a] for a in op["args"]],s):
                        if op["out"]:
                            result,=op["out"]
                            next_env=dict(local,**{result["name"]:answer})
                        else:
                            need(answer is None,"unbound result")
                            next_env=local
                        done+=step(i+1,updated,next_env)
                    return done
                return step(0,current,env)
            return block(fn["entry"],argv,st,set())
        need(name in EXT,"unknown callee")
        if name=="joint_joined":
            need(argv[:5]==buffers[:3]+[View("authorize.buf",True),View("authorize.state",True)] and not st.events,
                 "render provenance")
            claim(st,z.And(st.live["authorize.buf"]==16376,st.live["authorize.state"]==48,
                        *[v==w for v,w in zip(argv[5:],dimensions[:4],strict=True)]))
            result=render
        if name=="admit_f0":
            need(argv==[View("validate_payload.payload",False),View("validate_payload.state",True),
                        View("validate_payload.arena",True)] and st.copied,"freshly copied Core")
            claim(st,z.And(validate,st.events==EXT[:1],st.live["validate_payload.payload"]==n,
                   st.live["validate_payload.state"]==1933080,st.live["validate_payload.arena"]==475024))
            result=admit
        if name=="make_frames":
            need(argv[:5]==buffers and not st.live and not st.loans,"original external views")
            claim(st,z.And(link,st.events==EXT[:2],*[v==w for v,w in zip(argv[5:],dimensions,strict=True)]))
            result=frames
        return [(result,st._replace(events=st.events+(name,)))]
    def action(fn,ins,x,st):
        op,attrs=ins["op"],ins["attrs"]
        need(all(v in buffers or v in st.loans for v in x if isinstance(v,View)),"view lifetime")
        if op=="call":
            return call(attrs["function"],x,st)
        value=None
        if op=="const":
            value=z.BitVecVal(attrs["value"],{"u32":32,"u64":64,"usize":64}[ins["out"][0]["type"]])
        elif op in ("compare.eq","compare.gt","compare.le","bool.and"):
            value={"compare.eq":lambda a,b:a==b,"compare.gt":z.UGT,"compare.le":z.ULE,"bool.and":z.And}[op](*x)
        elif op=="int.cast":
            need(attrs=={"mode":"wrap"} and x[0].size()==64 and ins["out"][0]["type"] in ("u64","usize"),"LP64")
            value=x[0]
        elif op=="buffer.new":
            value=fn+"."+ins["out"][0]["name"]
            need(value not in st.live,"fresh root")
            st=st._replace(live={**st.live,value:x[0]})
        elif op=="owner.drop":
            need(x[0] in st.live and all(v.name!=x[0] for v in st.loans),"live root without loan")
            st=st._replace(live={k:v for k,v in st.live.items() if k!=x[0]})
        elif op in ("borrow.read","borrow.mut"):
            need(x[0] in st.live and all(v.name!=x[0] for v in st.loans),"exclusive temporary")
            value=View(x[0],op=="borrow.mut")
            st=st._replace(loans=st.loans|{value})
        elif op=="loan.end":
            need(x[0] in st.loans,"active loan")
            st=st._replace(loans=st.loans-{x[0]})
        elif op=="buffer.load.u64.le":
            need(x[0]==View("authorize.state",False) and st.events==EXT[:1],"fresh render length")
            claim(st,x[1]==0)
            value=n
        elif op=="buffer.copy_range":
            need(not st.copied and x[:2]==[View("validate_payload.payload",True),View("authorize.buf",False)],
                 "only copy complete renderer prefix")
            to,src,count=x[2:]
            claim(st,z.And(validate,st.events==EXT[:1],to==0,src==0,count==n,
                  st.live[x[0].name]==n,st.live[x[1].name]==16376,
                  z.Implies(z.ULT(k,n),z.And(to+k==k,src+k==k,z.ULT(src+k,16376),z.ULT(to+k,n)))))
            st=st._replace(copied=True)
        else:
            raise ValueError(op)
        return [(value,st)]
    roots=State(z.BoolVal(True),(),{},frozenset(),False)
    branches=call(GATE[0],buffers+dimensions,roots)
    paths=[]
    for status,st in branches:
        need(not st.live and not st.loans,"balanced return")
        allowed={EXT[:1]:z.Not(validate),EXT[:2]:z.And(validate,admit!=0),EXT:link}
        claim(st,z.And(status==wanted,z.BoolVal(st.copied)==validate,allowed.get(st.events,False)))
        paths.append(st.path)
    need(len(paths)==6,"gate structural paths")
    bad.append(z.Not(z.Or(paths)))
    bad.extend(z.And(g,h) for i,g in enumerate(paths) for h in paths[:i])
    return z.Or(bad),variables,paths


def query(gate,z,cvc5,witness=None):
    bad,variables,paths=model(gate,z)
    solver=z.Solver()
    solver.add(bad)
    want="unsat" if witness is None else "sat"
    need(str(solver.check())==want,"unrestricted Z3")
    constraints=[bad]
    point=None
    if witness is not None:
        point=dict(zip(KEYS,witness,strict=True))
        constraints.extend(v==fixed for v,fixed in zip(variables,witness,strict=True))
    fresh=z.Solver()
    fresh.add(*constraints)
    script="(set-logic QF_BV)\n"+fresh.sexpr()+"(check-sat)\n"
    need(str(fresh.check())==want,"fixed Z3")
    other=cvc5.Solver()
    parser=cvc5.InputParser(other)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,script,"gate.smt2")
    answers=[]
    while not parser.done():
        command=parser.nextCommand()
        if command.isNull():
            break
        value=command.invoke(other,parser.getSymbolManager()).strip()
        if value:
            answers.append(value)
    need(answers==[want],"cvc5")
    return dict(z3=want,cvc5=want,witness=point,paths=len(paths),smt2=script)


def run(args):
    c,program=prepare(args)
    doc=program.as_dict()
    root={f["name"]:f for f in doc["functions"]}
    gate={k:root[k] for k in GATE}
    # Only the original frame preparer can reach the gate. Only the gate
    # can enter admission, joint materialization and frame construction.
    incoming={}
    for f in root.values():
        for block in f["blocks"]:
            for op in block["ops"]:
                if op["op"]=="call" and op["attrs"]["function"] in GATE+EXT:
                    incoming.setdefault(op["attrs"]["function"],[]).append(f["name"])
    need(incoming=={"authorize_frames":["frame_pair"],"authorize":["authorize_frames"],
          "validate_payload":["authorize"],"joint_joined":["authorize"],"admit_f0":["validate_payload"],
          "make_frames":["authorize_frames"]},"unique incoming edges")
    sys.path.extend(str(d.resolve(strict=True)) for d in args.solvers)
    import z3,cvc5
    from hepta.hia_program import verify_program
    evidence={"original":query(gate,z3,cvc5)}
    for label,fn,field,new,witness in (
        ("link_after_failed_admission","authorize_frames","zero",1,[0,1,0,64,0,3,3,3,4,1]),
        ("admit_failed_render","validate_payload","zero",1,[1,0,0,64,0,3,3,3,4,1]),
        ("overrun_one","validate_payload","cap",16377,[0,0,0,16377,0,3,3,3,4,1]),
        ("shift_both_offsets","validate_payload","first",1,[0,0,0,64,0,3,3,3,4,1]),
        ("wrong_arity","authorize_frames","make_frames","i",[0,0,0,64,0,3,3,3,4,1])):
        variant=deepcopy(gate)
        ops=[op for b in variant[fn]["blocks"] for op in b["ops"]]
        if field=="make_frames":
            call,=[op for op in ops if op["op"]=="call" and op["attrs"]["function"]==field]
            call["args"][-1]=new
        else:
            op,=[op for op in ops if op["op"]=="const" and op["out"][0]["name"]==field]
            op["attrs"]["value"]=new
        edited=dict(doc,functions=[variant.get(k,f) for k,f in root.items()])
        typed=verify_program(edited)
        need(typed.sha256!=CORE and typed.as_dict()==edited,"typeable isolated control")
        evidence[label]=dict(query(variant,z3,cvc5,witness),typed_mutant=typed.sha256)
    c.parent.checkout(c.h)
    return dict(core=CORE,gate=sha(compact(gate)),incoming=incoming,z3=z3.get_version_string(),cvc5=cvc5.__version__,
           abstract_returns=list(EXT),normal_returns_only=True,assume_core_buffer_semantics=True,
           callee_correctness_proven=False,backend_refinement_proven=False,generated_target_invoked=False,queries=evidence)


if __name__=="__main__":
    p=cli()
    p.add_argument("--solver-dir",dest="solvers",type=Path,action="append",default=[])
    sys.stdout.buffer.write(pretty(run(p.parse_args())))
