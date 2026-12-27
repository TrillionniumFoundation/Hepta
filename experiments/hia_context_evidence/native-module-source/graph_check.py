"""Independent whole-program check. Executes only the pinned upstream HIA graph controller."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
DRIVER="180bee4e211c08096d884e76bf2e37b909374006964b98de19b1dbcff688f2bf"
GRAPH_SRC="35b7a42093ea22ab67ec27c5109646cf90de21ac83209920286c4a191a549452"
GRAPH_CORE="a6b77d87d5b428b90790895f3fa3300fbf77d736b45b56f8795f0c954dc485ab"
GRAPH_NATIVE={
    "machine_text_sha256":"e22900322043bde04eddc64f585492cbea7ad4bd4648e7a6120fc80579045d1d",
    "object_sha256":"83303b00c732a58d9b25136f42d44520025e99820495b0f39172cb81eb7ec441",
    "artifact_sha256":"347ca2ec8b7763f8e18c460030346484b5678f3bba97df6785fb31bc3f72538e"}
def sha(data):
    return sha256(data).hexdigest()


def expect(ok,reason):
    if not ok:
        raise ValueError(reason)


def driver():
    path=HERE/"run_source.py"
    expect(sha(path.read_bytes())==DRIVER,"source driver")
    return SimpleNamespace(**{k:v for k,v in runpy.run_path(str(path)).items() if not k.startswith("_")})


class IsolatedGraph:
    image_sha256=GRAPH_NATIVE["artifact_sha256"]

    def __init__(self,source,runner):
        from hepta.hia_agent_assembly import assemble_program
        expect(sha(source)==GRAPH_SRC,"pinned graph source")
        self.program=assemble_program(source)
        expect(self.program.sha256==GRAPH_CORE,"graph Core")
        self.runner=runner
        self.last=None

    def run(self,wire):
        from hepta.hia_native_byte_runner import invoke_byte_program
        from hepta.hia_agent_buffers import reference_observation
        args=[wire,b"Z"*128,bytes(8192)]
        inv=dict(function="f0",arguments=[dict(bytes_hex=x.hex()) for x in args])
        vm=reference_observation(self.program,inv,(("f0",8192),),steps=3_000_000,heap=32<<20)
        expect(vm["status"]=="returned" and vm["ledger"]["program_sha256"]==GRAPH_CORE,"graph VM")
        r=invoke_byte_program(self.program,"f0",args,maximum_bytes=8192,timeout_ms=5000,memory_bytes=256<<20)
        expect(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"]
               and r["leader_termination_confirmed"] and r["returncode"]==0 and r["runner_source_unchanged"]
               and r["runner_sha256"]==self.runner and r["core_sha256"]==GRAPH_CORE
               and r["artifact_sha256"]==self.image_sha256 and r["abi_status"]==0
               and all(r["build_receipt"][k]==v for k,v in GRAPH_NATIVE.items())
               and r["build_receipt"]["foreign_buffer_exports"]==[["f0",8192]]
               and r["stderr_sha256"]==sha(b"") and r["arguments"][0]==wire,"graph controller")
        n=r["core_status"]
        out=r["arguments"][1]
        expect(vm["values"]==[n] and [q["sha256"] for q in vm["buffers"]]==list(map(sha,r["arguments"]))
               and 0<n<=128 and out[n:]==args[1][n:],"graph witness")
        self.last=dict(graph_input_sha256=sha(wire),graph_output_sha256=sha(out[:n]),
                       output_bytes=n,graph_vm_steps=vm["ledger"]["steps"],graph_stdout_sha256=r["stdout_sha256"])
        return out[:n]


def run(args):
    src=driver()
    lib,fp,pp,local,samples,parent,corpus,cases=src.bind(args)
    h=parent.setup(args)
    from hepta.hia_agent_assembly import _parse_assembly_document
    from hepta.hia_core_module_graph_native import SOURCE,WORKSPACE_SCHEMA,link_workspace
    from hepta.hia_program import HIAProgramRejected
    graph=IsolatedGraph(SOURCE.read_bytes(),parent.RUNNER)
    records=[]
    for row in samples.samples(local):
        neg=row["name"] in {"wrong_call_arity","invalid_provider","signature_mismatch"}
        if row["status"] and not neg:
            continue
        a,b=row["args"][:2]
        declaration=a.split(b"\n",1)[0]
        match=re.fullmatch(rb"#module ([A-Za-z_][A-Za-z0-9_]*)\.entry ([A-Za-z_][A-Za-z0-9_]*)=([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\((u64(?:,u64){0,5})\)->u64",declaration)
        expect(match,"declaration")
        main,alias,provider,symbol,types=(v.decode("ascii") for v in match.groups())
        left,right=map(_parse_assembly_document,(a,b))
        if not neg:
            x,y,d,*_=samples.unframed_reference(row,cases.capture(),fp["declarations.txt"])
            expect(left==_parse_assembly_document(x) and right==_parse_assembly_document(y)
                   and d==declaration[len(b"#module "):]+b"\n","v2 vs v1 syntax")
            fn,=right["functions"]
            expect(fn["returns"]==["u64"] and [v["type"] for v in fn["params"]]==types.split(","),
                   "declared signature")
        expect(left.pop("exports")==["entry"] and "exports" not in right
               and left["module"]==main and right["module"]==provider,"public surface")
        project=dict(schema=WORKSPACE_SCHEMA,entry=main,modules=[
            dict(core=left,exports=["entry"],imports=[dict(alias=alias,module=provider,symbol=symbol)]),
            dict(core=right,exports=[symbol],imports=[])])
        graph.last=None
        try:
            program,receipt=link_workspace(project,native=graph,include_provenance=True)
        except HIAProgramRejected as exc:
            expect(neg and graph.last is not None,"unexpected whole-program refusal")
            result=dict(admitted=False,reason=type(exc).__name__)
        else:
            expect(not neg and receipt["status"]=="VERIFIED_UNPUBLISHED" and
                   receipt["module_order"]==[1,0] and receipt["entry_module_index"]==0 and
                   receipt["public_export_names"]==["entry"] and receipt["native_image_sha256"]==graph.image_sha256
                   and receipt["linked_core_sha256"]==program.sha256,"linked result")
            origins=receipt["structural_origin"]
            expect(origins["native_graph_result_sha256"]==graph.last["graph_output_sha256"]
                   and origins["native_graph_input_sha256"]==graph.last["graph_input_sha256"]
                   and all(call["native_target_function_index"]==1 for call in origins["calls"])
                   and origins["inventory"]["call_sites"]==(2 if row["name"]=="spread" else 1),
                   "workspace provenance")
            result=dict(admitted=True,workspace_sha256=receipt["workspace_sha256"],
                        linked_core_sha256=program.sha256,inventory=origins["inventory"])
        records.append(dict(name=row["name"],input_sha256=[sha(a),sha(b)],**graph.last,**result))
        if args.verbose:
            print(row["name"],result["admitted"],file=sys.stderr,flush=True)
    parent.checkout(h)
    expect(len(records)==11 and sum(x["admitted"] for x in records)==8,"inventory")
    return dict(schema="hia.two-source-graph-audit.v1",records=records,graph_core_sha256=GRAPH_CORE,
                graph_source_sha256=GRAPH_SRC,native=GRAPH_NATIVE,runner_sha256=parent.RUNNER,
                host_parser_and_core_materialization=True,generated_target_invoked=False,
                inside_main_controller=False,release_qualified=False,checkout=parent.CHECKOUT)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pair-dir",type=Path,default=HERE.parent/"native-link-pair")
    p.add_argument("--frame-dir",type=Path,default=HERE.parent/"native-module-frame")
    p.add_argument("--checkout",type=Path,required=True)
    p.add_argument("--verbose",action="store_true")
    print(json.dumps(run(p.parse_args()),sort_keys=True,indent=2))
