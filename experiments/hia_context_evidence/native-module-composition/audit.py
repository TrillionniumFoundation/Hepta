"""Only accepted source pages and the legal compact control reach production block checks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import setup,cli,UNIFIED
from model import require,digest,wire,interface
from compose import REFERENCE,PAGES,SIZES,ENTRY,analyze,project
from reference import CheckedPage
from collections import Counter
import json


def live(raw,pages,sizes,entry,whole):
    observers=[CheckedPage(p) for p in pages]
    report,inventory,rows=analyze(raw,pages,sizes,entry,observers)
    expected=report["counts"]
    compared=sum((obs.counts for obs in observers),Counter())
    for key in ("functions","blocks","instructions","calls","returns","edges","transferred_capabilities"):
        require(expected[key]==compared[key],"differential "+key)
    if whole:
        ref=CheckedPage(raw)
        from model import replay
        table={n:interface(f) for n,f in ref.funcs.items()}
        result=[replay(f,table,ref) for f in ref.funcs.values()]
        require(result==rows and ref.counts==compared,"whole versus slices")
    report.update(differential=dict(compared),whole_accepted=whole,whole_compared=whole)
    return report,inventory


def run(args):
    c=setup(args)
    from hepta import hia_program as core
    import partition,exercise,build
    doc=partition.flatten(args,c)
    raw=wire(doc)
    require(digest(raw)==REFERENCE,"whole reference")
    rejected={}
    for key,submitted in (("dict",doc),("wire",raw)):
        try:
            core.verify_program(submitted)
        except core.HIAProgramRejected as e:
            require(e.code=="E_HIA_LIMIT","structural refusal")
            rejected[key]=e.code
        else:
            raise ValueError("unexpected admission")
    pages=[wire(p) for _,p in partition.projections(doc)]
    require(tuple(map(digest,pages))==PAGES and pages==list(map(wire,project(doc,SIZES))),"source projections")
    general,_=live(raw,pages,SIZES,ENTRY,False)
    require(general["nodes"]==368250 and core.MAX_NODES==262144,"structural identity")
    general["whole_rejections"]=rejected
    if args.verbose:
        print("large two-page comparison complete",file=sys.stderr,flush=True)
    # Compact, formally legal control: same partition argument, full one-shot oracle.
    owner,text=build.parts(c)
    checked,_=build.build(c,owner,text)
    require(checked.sha256==exercise.CORE,"compact reference")
    sizes=(134,84)
    compact=[wire(p) for p in project(checked.as_dict(),sizes)]
    control,_=live(checked.canonical_bytes,compact,sizes,exercise.ENTRY,True)
    c.parent.checkout(c.h)
    policy={p:digest((c.h/"hepta"/p).read_bytes()) for p in ("hia_program.py","hia_opcodes.py",
            "hia_capability_flow.py","hia_schema.py","hia_json_preflight.py")}
    return dict(schema="hia.observed-composition.v1",general=general,control=control,
               checkout=c.parent.CHECKOUT,source_inventory=UNIFIED,reference_sources=policy,
               no_policy_override=True,combined_verified_program_issued=False,
               execution_authorized=False,backend_invoked=False,target_invoked=False)


if __name__=="__main__":
    print(json.dumps(run(cli().parse_args()),indent=2,sort_keys=True))
