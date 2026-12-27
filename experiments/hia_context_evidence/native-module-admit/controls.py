"""Exercise the materializer and relay privately in the VM. Never invoke the linker."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent


def run():
    reader=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"review.py")).items() if not k.startswith("_")})
    cli=reader.cli()
    cli.add_argument("--checkout",required=True,type=Path)
    args=cli.parse_args()
    drv,lib,source,p,rows,graph,_,_=reader.boot(args)
    h=p[5].setup(args)
    from hepta.hia_program import verify_program
    prog,meta=lib.build(0,h,source,p)
    drv.require(meta["sha256"]==drv.IDENTITIES[0],"identity")
    a,b,out,proof=rows["launch"]["args"]
    refusals={}
    for name,left,right,status in [
        ("wrong_export",a.replace(b"exports(entry)",b"exports(other)"),b,30),
        ("wrong_module",a,b.replace(b"program.v8 lib",b"program.v8 LIB"),12),
        ("unknown_symbol",a.replace(b"=lib.plus(",b"=lib.lost("),b,33),
        ("bad_provider_syntax",a,b.replace(b"ret(r)",b"not_an_instruction"),31)]:
        outputs,r=drv.invoke(prog,[left,right,out,proof],0,p[5].RUNNER,False)
        if status!=r["status"] or outputs!=[out,proof]:
            raise ValueError((name,status,r["status"]))
        refusals[name]=r
    def render(src):
        bufs,r=drv.invoke(prog,[src,b,out,proof],0,p[5].RUNNER,False)
        drv.require(r["status"]==0,"control materialization")
        return drv.unwrap(bufs[0],out),drv.unwrap(bufs[1],proof)
    edited=a.replace(b"const 30",b"const 31")
    core,ws=render(a)
    moved,changed=render(edited)
    launch=rows["launch"]
    baseline=drv.binding(launch,graph["launch"],core,ws)
    alternate=verify_program(moved)
    drv.require(core!=moved and changed!=ws and baseline["linked_core_sha256"]!=alternate.sha256,
                "two independently admissible bodies")
    rejects={}
    def refusal(name,why,*,row=launch,origin=graph["launch"],body=core,workspace=ws):
        try:
            drv.binding(row,origin,body,workspace)
        except ValueError as exc:
            drv.require(str(exc)==why,"unexpected refusal "+name)
            rejects[name]=why
        else:
            raise ValueError("unexpected relay success "+name)
    wrong_ws="workspace does not bind source"
    wrong_core="whole Core does not bind source"
    refusal("stale_core",wrong_core,body=moved)
    refusal("stale_workspace",wrong_ws,workspace=changed)
    refusal("same_graph_stale_pair",wrong_ws,body=moved,workspace=changed)
    refusal("stale_body_in_arity_case",wrong_ws,row=rows["wrong_call_arity"],origin=graph["wrong_call_arity"])
    refusal("target_rebound",wrong_core,body=core.replace(b'"function":"f1"',b'"function":"entry"'))
    refusal("alias_changed",wrong_ws,workspace=ws.replace(b'"alias":"use"',b'"alias":"other"'))
    refusal("duplicate_keys","noncompact or duplicate JSON",body=b'{"exports":["entry"],'+core[1:])
    refusal("changed_original","frozen request",row=dict(launch,args=[edited,b,out,proof]))
    refusal("stale_graph","frozen request",origin=graph["signature_mismatch"])
    refusal("incorrect_claim","host validation",origin=dict(graph["launch"],linked_core_sha256=alternate.sha256))
    p[5].checkout(h)
    return dict(controller=meta["sha256"],vm_refusals=refusals,relay_refusals=rejects,gate_entered=False,
                generated_target_invoked=False,accepted_original=baseline["linked_core_sha256"],
                independently_valid_other=alternate.sha256,edited_source_sha256=sha256(edited).hexdigest())


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
