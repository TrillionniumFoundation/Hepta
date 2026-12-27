"""Measure plain assembly against stock syntax limits. Export canonical Core or two HIA source fragments, never machine code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import cli,need,pretty,sha
from exercise import prepare,CORE


def run(args):
    c,program=prepare(args)
    from hepta import hia_agent_assembly as asm
    data=program.as_dict()
    raw=asm._render_assembly_document(data).encode()
    source=dict(bytes=len(raw),lines=len(raw.splitlines()),sha256=sha(raw),
            functions=len(data["functions"]),blocks=sum(len(f["blocks"]) for f in data["functions"]),
            instructions=sum(len(b["ops"]) for f in data["functions"] for b in f["blocks"]))
    try:
        complete=asm.assemble_program(raw)
    except asm.HIAAssemblyRejected as e:
        source["refusal"]=e.code
    else:
        need(complete.sha256==CORE and complete.as_dict()==data,"complete assembly identity")
        source["verified_core"]=CORE
    limits=dict(bytes=asm.MAX_SOURCE_BYTES,lines=asm.MAX_LINES,functions=asm.MAX_FUNCTIONS,
                blocks=asm.MAX_BLOCKS,instructions=asm.MAX_OPERATIONS)
    need(source.get("refusal")=="E_HIA_ASSEMBLY_LIMIT" and source["lines"]>limits["lines"] and
         all(source[k]<=limits[k] for k in limits if k!="lines"),"independent text budget")
    from hepta.hia_program import verify_program
    fragments={}
    combined=dict(data,functions=[])
    emitted=dict(core=program.canonical_bytes)
    # 134 inherited source, framing and link functions; three gate functions,
    # five materializers and the 76 unmodified admission bodies in fragment two.
    funcs=data["functions"]
    need(funcs[134]["name"]=="authorize_frames","source/admission split")
    for key,functions in [("source",funcs[:134]),("admission",funcs[134:])]:
        subset=dict(data,functions=functions)
        piece=asm._render_assembly_document(subset).encode()
        parsed=asm._parse_assembly_document(piece)
        need(parsed==subset,"exact syntax fragment")
        combined["functions"].extend(parsed["functions"])
        fragments[key]=dict(functions=len(functions),bytes=len(piece),lines=len(piece.splitlines()),sha256=sha(piece))
        emitted[key]=piece
    check=verify_program(combined)
    need(check.sha256==sha(program.canonical_bytes)==CORE and check.as_dict()==data,"Core export identity")
    report=dict(whole_core=CORE,canonical_bytes=len(program.canonical_bytes),source=source,limits=limits,
                fragments=fragments,composed_core=check.sha256,individually_authorized=False)
    c.parent.checkout(c.h)
    return emitted[args.export] if args.export else pretty(report)


if __name__=="__main__":
    p=cli()
    p.add_argument("--export",choices=("core","source","admission"),help="write fixed program or source bytes to stdout")
    sys.stdout.buffer.write(run(p.parse_args()))
