"""Measure one flattened Core, remove unreachable bodies, and merge exact alpha-equivalent functions."""
from copy import deepcopy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import need,sha,pretty,compact,cli,setup,stage


def calls(fn):
    return [op["attrs"] for b in fn["blocks"] for op in b["ops"] if op["op"]=="call"]


def rename(fn,old_to_new):
    f=deepcopy(fn)
    f["name"]=old_to_new[f["name"]]
    for c in calls(f):
        c["function"]=old_to_new[c["function"]]
    return f


def reachable(doc):
    byname={f["name"]:f for f in doc["functions"]}
    pending=["handoff"]
    seen=set()
    while pending:
        name=pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(x["function"] for x in calls(byname[name]))
    return dict(doc,functions=[fn for name,fn in byname.items() if name in seen])


def merge(doc):
    # Partition refinement over op bodies and call labels. No local SSA,
    # instruction, byte-string, type, effect or control-flow rewriting.
    fns=doc["functions"]
    classes={f["name"]:0 for f in fns}
    while True:
        keys={}
        refined={}
        for f in fns:
            norm=rename(f,classes)
            key=compact(norm)
            mark=keys.setdefault(key,len(keys))
            refined[f["name"]]=mark
        if classes==refined:
            break
        classes=refined
    reps={}
    renamed={k:reps.setdefault(v,k) for k,v in classes.items()}
    result=[rename(fn,renamed) for fn in fns if renamed[fn["name"]]==fn["name"]]
    index={f["name"]:f for f in result}
    need(all(index[renamed[f["name"]]]==rename(f,renamed) for f in fns),"exactly preserved typed bodies")
    return dict(doc,functions=result),{a:b for a,b in renamed.items() if a!=b}


def run(args):
    c=setup(args)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program,HIAProgramRejected,MAX_NODES,MAX_BYTES,MAX_FUNCTIONS
    def measure(doc):
        data=compact(doc)
        counts={}
        for kind,value in (("dict",doc),("wire",data)):
            try:
                verify_program(value)
            except HIAProgramRejected as exc:
                counts[kind]=exc.code
            else:
                counts[kind]="accepted"
        n=c.engine.nodes(doc)
        return dict(verdict=counts,sha256=sha(data),nodes=n,over=n-MAX_NODES,bytes=len(data),
                    functions=len(doc["functions"]))
    contract=assemble_program((args.hand_dir/"handoff.hepta").read_bytes())
    need(contract.sha256==c.project.CONTRACT,"controller identity")
    header=contract.as_dict()["functions"][0]
    doc=dict(schema="hepta.hia.program.v9",module="full_handoff",functions=[header])
    for i,prefix in enumerate(("A","B")):
        fs=stage(c,i)["functions"]
        names={f["name"]:prefix+"_"+str(j) for j,f in enumerate(fs)}
        names[fs[0]["name"]]=("prepare_stage","approve_stage")[i]
        doc["functions"].extend(rename(f,names) for f in fs)
    live=reachable(doc)
    minimal,aliases=merge(live)
    result=dict(raw=measure(doc),reachable=measure(live),exact_reuse=measure(minimal),aliases=aliases,
            caps=dict(nodes=MAX_NODES,bytes=MAX_BYTES,functions=MAX_FUNCTIONS),supervisor=contract.sha256,
            closure=c.identity,limits_unchanged=True,generated_target_invoked=False)
    c.parent.checkout(c.h)
    return result


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
