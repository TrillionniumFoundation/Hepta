"""Change data in memory only. A replacement page never grants execution."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import cli,setup
from model import require,digest,wire,interface,replay,Denied
from compose import SIZES,snapshot,glue
from offline import load


def blocks(f):
    return {b["id"]:b for b in f["blocks"]}


def mutate(k,table):
    supervisor=blocks(table["handoff"]) if "handoff" in table else None
    if supervisor:
        entry=supervisor["entry"]
        checked=supervisor["check"]["ops"]
        run=supervisor["run"]["ops"]
    if k=="bad_cross_arity":
        checked[11]["args"].pop()
    elif k=="cross_alias":
        checked[11]["args"][-1]="t"
    elif k=="cross_argument_type":
        checked[11]["args"][-1]="u"
    elif k=="cross_result":
        checked[11]["out"][0]["type"]="u64"
    elif k=="unknown":
        checked[11]["attrs"]["function"]="absent"
    elif k=="lost_child":
        run.pop(5)
    elif k=="external_consumption":
        run[6]["args"]=["left"]
    elif k=="use_ended_view":
        run[6]["args"]=["y"]
    elif k=="missing_drop":
        supervisor["failed"]["ops"].clear()
    elif k=="linear_edge":
        entry["term"]["then"]["args"][1]="app"
    elif k=="bad_edge":
        entry["term"]["then"]["target"]="different"
    elif k=="nonlocal":
        supervisor["failed"]["term"]["values"]=["status"]
    elif k=="missing_effect":
        table["handoff"]["effects"].remove("write")
    elif k=="reverse_import":
        blocks(table["B_1"])["b0"]["ops"][2]["args"]=["v1"]
    elif k=="recursive_alias":
        call=blocks(table["B_182"])["b10"]["ops"][7]
        require(call["attrs"]["function"]=="B_182","recursive test")
        call["args"][1]=call["args"][0]
    elif k=="different_formal":
        f=table["approve_stage"]
        f["params"][0]["name"]="data"
        f["blocks"][0]["params"][0]["name"]="data"
    elif k=="wrong_import_effect":
        table["approve_stage"]["effects"].remove("write")
    elif k=="fake_loan_declaration":
        table["approve_stage"]["return_loans"]=[None]
    elif k=="changed_trap":
        table["approve_stage"]["blocks"][0]["term"]["code"]="bounds"
    elif k=="independent_change":
        entry["ops"][2]["attrs"]["value"]=16383
    elif k=="wrong_order":
        pass
    elif k=="different_module":
        pass
    elif k=="duplicate_global_owner":
        # B_182 is recursive and may also be called elsewhere. Rename it
        # throughout its own page to an existing owner from the other page.
        f=table["B_182"]
        f["name"]="handoff"
        for g in table.values():
            for b in g["blocks"]:
                for op in b["ops"]:
                    if op["attrs"].get("function")=="B_182":
                        op["attrs"]["function"]="handoff"
    else:
        raise ValueError(k)


def cases():
    for k,c,r in (
        ("bad_cross_arity","CALL","call arity"),("cross_alias","LOAN","exclusive alias"),
        ("cross_argument_type","CALL","call type"),("cross_result","TYPE","call result"),
        ("unknown","CALL","unknown callee"),("lost_child","LOAN","borrowed drop"),
        ("external_consumption","LOAN","end external"),("use_ended_view","RESOURCE","consumed"),
        ("missing_drop","RESOURCE","live return"),("linear_edge","RESOURCE","linear edge"),
        ("bad_edge","CFG","edge target"),("nonlocal","SSA","undefined"),("missing_effect","EFFECT","missing effect")):
        yield 0,k,"E_HIA_"+c,r,"handoff"
    yield 1,"reverse_import","E_HIA_CALL","call type","B_1"
    yield 1,"recursive_alias","E_HIA_LOAN","exclusive alias","B_182"
    for k in ("different_formal","wrong_import_effect","fake_loan_declaration","changed_trap"):
        yield 0,k,"accepted","interface witness",None
    for k in ("independent_change","wrong_order"):
        yield 0,k,"accepted","ordered owners",None
    yield 0,"different_module","accepted","module",None
    yield 1,"duplicate_global_owner","accepted","global owner",None


def run(args):
    if args is not None:
        c=setup(args)
        from hepta.hia_program import verify_program,HIAProgramRejected
    else:
        prior=json.loads((Path(__file__).resolve().parent/"controls.json").read_bytes())["cases"]
    raw,pages=load()
    results={}
    for part,k,expected,why,fn in cases():
        d=snapshot(pages[part])
        table={f["name"]:f for f in d["functions"]}
        mutate(k,table)
        if k=="different_module":
            d["module"]="different"
        if k=="wrong_order":
            d["functions"][1:3]=d["functions"][1:3][::-1]
        changed=wire(d)
        require(changed!=pages[part],"inactive control")
        try:
            if fn:
                contracts={n:interface(f) for n,f in table.items()}
                replay(table[fn],contracts)
            else:
                trial=list(pages)
                trial[part]=changed
                glue(raw,trial,SIZES)
        except Denied as e:
            require(str(e)==why,"independent "+k+" found "+str(e))
        else:
            raise ValueError("missing rejection "+k)
        if args is None:
            require(prior[k]==dict(page=part,sha256=digest(changed),official_projection=expected,
                    independent_refusal=why),"control inventory")
            results[k]=why
            continue
        try:
            accepted=verify_program(changed)
        except HIAProgramRejected as exc:
            observed=exc.code
        else:
            require(accepted.canonical_bytes==changed,"mutant identity")
            observed="accepted"
        results[k]=dict(page=part,sha256=digest(changed),official_projection=observed,independent_refusal=why)
        if args.verbose:
            print(k,observed,why,file=sys.stderr,flush=True)
        require(observed==expected,"official "+k)
    if args is None:
        require(set(results)==set(prior),"all controls")
        return dict(independent_refusals=len(results),official_checker_rerun=False)
    c.parent.checkout(c.h)
    return dict(cases=results,mutation_execution=False)


if __name__=="__main__":
    args=None if sys.argv[1:]==["--standalone"] else cli().parse_args()
    print(json.dumps(run(args),sort_keys=True,indent=2))
