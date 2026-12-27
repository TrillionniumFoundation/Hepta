from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import need,setup,stage,cli,HERE,sha,pretty


def parts(c):
    from hepta.hia_agent_assembly import _parse_assembly_document,_render_assembly_document
    import author
    raw=stage(c,1)["functions"]
    need(raw[0]["name"]=="gated_pair" and raw[77]["name"]=="source_pair","owner inventory")
    deps={f["name"]:f for f in raw if f["name"].startswith("v2_f") or f["name"]=="equal_bytes"}
    need(len(deps)==22,"v2 identity")
    helpers=author.helper_functions(deps)
    doc=dict(schema="hepta.hia.program.v9",module="joined_scalar_helpers",functions=helpers)
    text=_render_assembly_document(doc).encode()
    need(_parse_assembly_document(text)==doc,"authoring roundtrip")
    return raw,text


def build(c,raw,text):
    from hepta.hia_agent_assembly import _parse_assembly_document
    from hepta.hia_program import verify_program,MAX_NODES
    gate=_parse_assembly_document((HERE/"gate.hepta").read_bytes())
    helpers=_parse_assembly_document(text)["functions"]
    original=deepcopy(raw[77:])
    caller,=[f for f in original if f["name"]=="frame_pair"]
    target,=[op for b in caller["blocks"] for op in b["ops"] if op["op"]=="call" and op["attrs"]=={"function":"make_frames"}]
    target["attrs"]["function"]="authorize_frames"
    after=original+gate["functions"]+helpers+raw[1:77]
    doc=dict(schema=gate["schema"],module=gate["module"],functions=after)
    count=c.engine.nodes(doc)
    summary=dict(functions=len(after),nodes=count,remaining=MAX_NODES-count,
                 helper_nodes=c.engine.nodes(helpers),gate_nodes=c.engine.nodes(gate["functions"]),
                 unchanged_functions=sum(a==b for a,b in zip(original,raw[77:],strict=True))+76,
                 admission_functions=76,changed_call=target["attrs"]["function"],from_controller=c.identity["owner_cores"][1])
    if count>MAX_NODES:
        raise ValueError(summary)
    verified=verify_program(doc)
    wired=verify_program(verified.canonical_bytes)
    need(verified.as_dict()==wired.as_dict()==doc and wired.sha256==verified.sha256
         and summary["unchanged_functions"]==209,"exact functions on both admission paths")
    return verified,dict(summary,core=verified.sha256,bytes=len(verified.canonical_bytes))


if __name__=="__main__":
    c=setup(cli().parse_args())
    raw,text=parts(c)
    need(text==(HERE/"materialize.hepta").read_bytes(),"checked materializer")
    checked,meta=build(c,raw,text)
    sys.stdout.buffer.write(pretty(meta))
