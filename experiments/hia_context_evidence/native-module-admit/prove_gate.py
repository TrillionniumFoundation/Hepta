"""Counterexample queries over the one verified dispatcher. Callees are opaque."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent


def need(ok,label):
    if not ok:
        raise ValueError(label)


def solve(fn,example):
    import cvc5
    import z3 as z
    n=z.BitVec("input_bytes",64)
    status=z.BitVec("admission_status",32)
    emitted=z.BitVec("source_status",32)
    blocks={b["id"]:b for b in fn["blocks"]}
    leaves=[]
    def step(label,arguments,guard,events,visited):
        need(label not in visited,"acyclic dispatcher")
        b=blocks[label]
        env={p["name"]:v for p,v in zip(b["params"],arguments,strict=True)}
        for ins in b["ops"]:
            op=ins["op"]
            args=[env[v] for v in ins["args"]]
            out=ins["out"]
            if op=="buffer.len":
                need(args==["core"],"correct bound")
                value=n
            elif op=="const":
                value=z.BitVecVal(ins["attrs"]["value"],{"usize":64,"u32":32}[out[0]["type"]])
            elif op in ("compare.gt","compare.le","compare.eq","bool.and"):
                value={"compare.gt":z.UGT,"compare.le":z.ULE,"compare.eq":lambda a,b:a==b,"bool.and":z.And}[op](*args)
            elif op=="buffer.new":
                size=args[0].as_long()
                need(size in (1933080,475024),"scratch")
                value=("private",size)
            elif op in ("borrow.mut","loan.end","owner.drop"):
                need(len(args)==1 and args[0][0]=="private","private owners only")
                value=args[0]
            elif op=="call" and ins["attrs"]=={"function":"admit_f0"}:
                need(args==["core",("private",1933080),("private",475024)],"verifier receives only Core and scratch")
                value=status
                events=events+("admit",)
            elif op=="call" and ins["attrs"]=={"function":"source_pair"}:
                need(args==["app","lib","out","proof"],"exact original inputs and outputs")
                value=emitted
                events=events+("emit",)
            else:
                raise ValueError("unmodeled instruction")
            if out:
                need(len(out)==1,"single result")
                env[out[0]["name"]]=value
        term=b["term"]
        if term["op"]=="ret":
            leaves.append((guard,events,env[term["values"][0]]))
            return
        need(term["op"]=="branch","modeled edges")
        for side in ("then","else"):
            edge=term[side]
            cond=env[term["cond"]]
            step(edge["target"],[env[name] for name in edge["args"]],
                 z.And(guard,cond if side=="then" else z.Not(cond)),events,visited|{label})
    signature=[(p["name"],p["type"]) for p in fn["params"]]
    need(signature==list(zip(("core","app","lib","out","proof"),["readbuf"]*3+["mutbuf"]*2)),"ABI")
    step(fn["entry"],[p[0] for p in signature],z.BoolVal(True),(),set())
    # The contract has three disjoint normal-return alternatives. Any
    # divergent return or call order, overlap or absence is a counterexample.
    ok=z.And(z.UGE(n,1),z.ULE(n,16376))
    valid={():z.Not(ok),("admit",):z.And(ok,status!=0),("admit","emit"):z.And(ok,status==0)}
    wanted=z.If(ok,z.If(status==0,emitted,status),z.BitVecVal(35,32))
    bad=[z.Not(z.Or([g for g,_,_ in leaves]))]
    for i,(g,trace,returned) in enumerate(leaves):
        bad.extend([z.And(g,z.Or(z.Not(valid.get(trace,False)),returned!=wanted))])
        bad.extend(z.And(g,h) for h,_,_ in leaves[:i])
    s=z.Solver()
    s.add(z.Or(bad))
    expected="sat" if example else "unsat"
    need(str(s.check())==expected,"Z3")
    if example:
        s.add(n==example[0],status==example[1],emitted==example[2])
        need(str(s.check())=="sat","named counterexample")
    text="(set-logic QF_BV)\n"+s.sexpr()+"(check-sat)\n"
    target=cvc5.Solver()
    parser=cvc5.InputParser(target)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,text,"gate.smt2")
    answers=[]
    while not parser.done():
        command=parser.nextCommand()
        if command.isNull():
            break
        answer=command.invoke(target,parser.getSymbolManager()).strip()
        if answer:
            answers.append(answer)
    need(answers==[expected],"cvc5")
    return dict(z3=expected,cvc5=expected,example=example,smt2=text)


def run():
    reader=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"review.py")).items() if not k.startswith("_")})
    cli=reader.cli()
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",dest="solver_dirs",action="append",type=Path,default=[])
    args=cli.parse_args()
    drv,lib,source,p,*_=reader.boot(args)
    h=p[5].setup(args)
    program,meta=lib.build(1,h,source,p)
    need(meta["sha256"]==drv.IDENTITIES[1],"program")
    f, *others=program.as_dict()["functions"]
    need(f["name"]=="gated_pair" and len(others)==210,"entry")
    # Check the two call subgraphs are closed, so an opaque verifier call
    # cannot reach the emitter or reenter this dispatcher.
    for group in (others[:76],others[76:]):
        names={g["name"] for g in group}
        need(all(op["attrs"]["function"] in names for g in group for b in g["blocks"]
                 for op in b["ops"] if op["op"]=="call"),"closed callees")
    sys.path.extend(str(path.resolve(strict=True)) for path in args.solver_dirs)
    import cvc5,z3
    answers={"dispatcher":solve(f,None)}
    for label,name,other,witness in [
        ("incorrect_zero","zero",1,[1030,1,0]),
        ("oversize_core","max",16377,[16377,0,0]),
        ("refusal_turned_success","extent",0,[0,0,0])]:
        altered=deepcopy(f)
        op,=[op for b in altered["blocks"] for op in b["ops"] if op["op"]=="const" and op["out"][0]["name"]==name]
        op["attrs"]["value"]=other
        answers[label]=solve(altered,witness)
    p[5].checkout(h)
    return dict(controller=meta["sha256"],entry_sha256=reader.sha(reader.wire(f,True)),
            z3=z3.get_version_string(),cvc5=cvc5.__version__,queries=answers,closed_callees=[76,134],
            generated_target_invoked=False,normal_returns_only=True,callee_semantics_proved=False)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
