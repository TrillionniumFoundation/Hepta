"""Coverage witness for the full over-limit document. Never enters a VM or backend."""
from pathlib import Path
from copy import deepcopy
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,need,sha,pretty,compact,setup,stage,cli
from capacity import rename,reachable,merge,calls


def flatten(args,c):
    from hepta.hia_agent_assembly import assemble_program
    supervisor=assemble_program((args.hand_dir/"handoff.hepta").read_bytes())
    need(supervisor.sha256==c.project.CONTRACT,"supervisor")
    functions=[supervisor.as_dict()["functions"][0]]
    for k,prefix in enumerate(("A","B")):
        originals=stage(c,k)["functions"]
        byname={f["name"]:prefix+"_"+str(i) for i,f in enumerate(originals)}
        byname[originals[0]["name"]]=("prepare_stage","approve_stage")[k]
        functions.extend(rename(f,byname) for f in originals)
    doc=dict(schema="hepta.hia.program.v9",module="full_handoff",functions=functions)
    cap=json.loads((HERE/"capacity.json").read_bytes())
    need(sha(compact(doc))==cap["raw"]["sha256"] and doc==reachable(doc),"logical owner")
    minimal,aliases=merge(doc)
    need(sha(compact(minimal))==cap["exact_reuse"]["sha256"] and aliases==cap["aliases"],"folded owner")
    return minimal


def declaration(fn):
    need("trap" in fn["effects"],"cannot project effect-free call")
    return dict(fn,blocks=[dict(id=fn["entry"],params=fn["params"],ops=[],term=dict(op="trap",code="user"))])


def projections(doc):
    definitions={f["name"]:f for f in doc["functions"]}
    parts=[]
    for side in range(2):
        names=[k for k in definitions if (k.startswith("B_") or k=="approve_stage")==bool(side)]
        own=[definitions[k] for k in names]
        imports=sorted({r["function"] for f in own for r in calls(f)}-set(names))
        stubs=[declaration(definitions[k]) for k in imports]
        parts.append((names,dict(schema=doc["schema"],module=doc["module"],functions=own+stubs)))
    return parts


def audit(doc,parts):
    definitions={f["name"]:f for f in doc["functions"]}
    need(len(definitions)==len(doc["functions"])==310,"function inventory")
    bodies={}
    summaries=[]
    for own,slice in parts:
        need(slice["schema"]==doc["schema"] and slice["module"]==doc["module"],"program identity")
        names=set(own)
        need(len(names)==len(own) and not (set(bodies)&names),"unique body ownership")
        actual=slice["functions"][:len(own)]
        need([f["name"] for f in actual]==own and
             compact(actual)==compact([definitions[name] for name in own]),"real body binding")
        bodies.update({f["name"]:f for f in actual})
        edges=[(f["name"],r["function"]) for f in actual for r in calls(f)]
        cross=[(src,to) for src,to in edges if to not in names]
        imports=sorted({name for _,name in cross})
        need(all(k in definitions for k in imports) and
             compact(slice["functions"][len(own):])==compact([declaration(definitions[k]) for k in imports]),
             "typed interface binding")
        summaries.append(dict(real_bodies=len(own),imports=imports,real_calls=len(edges),
                              crossing_calls=len(cross),cross_edges=sha(compact(cross)),
                              owned_body_sha256=sha(compact(actual))))
    need(bodies==definitions,"coverage")
    return summaries


def run(args):
    c=setup(args)
    from hepta.hia_program import verify_program,HIAProgramRejected
    doc=flatten(args,c)
    parts=projections(doc)
    sections=audit(doc,parts)
    for (_,page),record in zip(parts,sections,strict=True):
        verified=verify_program(page)
        need(verified.as_dict()==page,"projection mismatch")
        record.update(verified=verified.sha256,nodes=c.engine.nodes(page))
    rejects={}
    def reject(label,trial,reason):
        try:
            audit(doc,trial)
        except ValueError as exc:
            need(str(exc)==reason,"wrong control")
            rejects[label]=reason
        else:
            raise ValueError(label)
    reject("missing_component",parts[:1],"coverage")
    reject("duplicate_owner",[parts[0],*parts],"unique body ownership")
    altered=deepcopy(parts)
    stub=altered[0][1]["functions"][-1]
    need(stub["name"]=="approve_stage","boundary")
    stub["returns"]=["u64"]
    reject("stale_import",altered,"typed interface binding")
    try:
        verify_program(altered[0][1])
    except HIAProgramRejected as error:
        rejects["formal_stale_return"]=error.code
    else:
        raise ValueError("stale declaration")
    stale=deepcopy(parts)
    own,second=stale[1]
    gate=second["functions"][0]
    need(gate["name"]=="approve_stage","callee")
    op,=[op for b in gate["blocks"] for op in b["ops"] if op["op"]=="const" and op["attrs"]["value"]==16376]
    op["attrs"]["value"]=16375
    changed=verify_program(second)
    need(changed.sha256!=sections[1]["verified"],"distinct admissible body")
    reject("admissible_foreign_body",stale,"real body binding")
    c.parent.checkout(c.h)
    return dict(schema="hia.closed-projections.v1",over_limit_sha256=sha(compact(doc)),
                sections=sections,controls=rejects,alternate_callee=changed.sha256,
                production_verified_program_issued=False,generated_target_invoked=False,
                full_single_document_admitted=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
