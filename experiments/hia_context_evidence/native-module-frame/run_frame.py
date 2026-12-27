"""Input is two raw sources and an ASCII declaration. Only the trusted controller is callable."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
PINS={
    "frame.hepta":"11696718f1af2068bfc41c633be7c38dd4cfc5cb8c2f061dee430dcbcdb02e1e",
    "corpus.py":"b2f8f16881cf6427b371ab63722a4600bce76b008923ff88f0a109d36bf7369e",
    "declarations.txt":"a0d5579d9cdbf6f4e1267c83b6ee274f3ade81e074f7d51f13502ff47d8da448"}
PARENT={
    "run.py":"c3e1254b26e9d8e0a3380e0a5b4ee7c6d7351c571f9b01d5d600cfbf6412ba36",
    "cases.py":"927fd7df3dc975cf18fc4be6f96012a953e299de0c801c4a575a87d2b42150ec",
    "pair.hepta":"988e849cf44a21ed3da368f47a8be773c2ff60ef74aec8ae68c675795aa9569f",
    "controlled.json":"fa287a6d781bfe6b2c3108abdebb7e2869c175e5bf38be6659ab1a883e6eb11f"}
CORE="da546ccf14cbd1b361c93271770affd1867aa534e71fcc9fc000cbe22f473d0f"
NATIVE={
    "machine_text_sha256":"971e2509a36e716072ebed418d331794f68cad6a9a985a1e1b009b9cd23ee1b7",
    "object_sha256":"7a831939a7695bf29800315efed03f5fa8b69c9142b92de4977e887209a5afc8",
    "artifact_sha256":"7605166926e1902f7bc9e43880a222eeca5a96e15e8d276d92d527058303f62f",
    "implementation_sha256":"b657c65daaf6932af8847853e0952514b5ea973421d827917ef54504b2f52e98"}
ENTRY="frame_pair"
EXTENT=16384


def require(x,reason):
    if not x:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def capture(folder,pins):
    data={}
    for key,pin in pins.items():
        path=folder/key
        require(path.is_file() and path.resolve(strict=True)==path and path.stat().st_size<=1<<20,"input")
        data[key]=path.read_bytes()
        require(digest(data[key])==pin,"source identity")
    return data


def load(path):
    return SimpleNamespace(**{k:v for k,v in runpy.run_path(str(path)).items() if not k.startswith("_")})


def composed(root,parent,original,app):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    base,old=parent.assemble(root)
    source=app+b"\n"+original.split(b"\n",1)[1]
    for _,_,raw,prefix in parent.parts(root):
        source+=re.sub(rb"\bf[0-9]+\b",lambda m:prefix.encode()+m[0],raw.split(b"\n",1)[1])
    current=verify_program(assemble_program(source))
    functions=current.as_dict()["functions"]
    require(current.sha256==CORE and len(functions)==108 and functions[10:]==base.as_dict()["functions"],
            "composition changed owner bodies")
    return current,dict(controller_functions=10,functions=108,unchanged_parent_functions=98,
                        parent_core_sha256=old["core_sha256"],source_sha256=digest(source),core_sha256=CORE)


def observe_vm(program,row,parent):
    from hepta.hia_agent_buffers import reference_observation
    args=row["args"]
    invocation=dict(function=ENTRY,arguments=[dict(bytes_hex=arg.hex()) for arg in args])
    r=reference_observation(program,invocation,((ENTRY,EXTENT),),steps=parent.STEPS,heap=parent.HEAP)
    require(r["status"]=="returned" and r["values"]==[row["status"]],"VM result "+row["name"]+repr(r.get("values")))
    ledger=r["ledger"]
    resources=ledger["resources"]
    require(ledger["program_sha256"]==CORE and not any(resources[k] for k in
            ("live_bytes","live_owners","live_local_loans","live_chains","live_chain_nodes"))
            and resources["allocations"]==resources["frees"] and resources["loans_started"]==resources["loans_ended"],
            "resource ledger")
    got=r["buffers"]
    require([x["sha256"] for x in got[:3]]==list(map(digest,args[:3])) and
            [x["byte_length"] for x in got]==list(map(len,args)),"VM input integrity")
    return [x["sha256"] for x in got[3:]],None,dict(steps=ledger["steps"],resources=resources)


def observe_native(program,row,parent):
    from hepta.hia_native_byte_runner import invoke_byte_program
    args=row["args"]
    r=invoke_byte_program(program,ENTRY,args,maximum_bytes=EXTENT,timeout_ms=5000,memory_bytes=256<<20)
    receipt=r["build_receipt"]
    require(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"]
            and r["leader_termination_confirmed"] and r["returncode"]==0 and r["runner_source_unchanged"]
            and r["runner_sha256"]==parent.RUNNER and r["core_sha256"]==CORE
            and r["artifact_sha256"]==NATIVE["artifact_sha256"]
            and all(receipt[k]==v for k,v in NATIVE.items())
            and receipt["foreign_buffer_exports"]==[[ENTRY,EXTENT]] and r["abi_status"]==0
            and r["core_status"]==row["status"] and r["arguments"][:3]==args[:3]
            and r["stderr_sha256"]==digest(b""),"isolated result "+row["name"])
    outs=r["arguments"][3:]
    return list(map(digest,outs)),outs,dict(child={k:r[k] for k in
            ("status","execution_started","returncode","termination_confirmed","leader_termination_confirmed",
             "runner_sha256","runner_source_unchanged","core_sha256","artifact_sha256","abi_status",
             "core_status","stdout_sha256","stderr_sha256")})


def run(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"isolated interpreter")
    location=args.pair_dir.resolve(strict=True)
    local=capture(HERE,PINS)
    base=capture(location,PARENT)
    self_pin=digest((HERE/"run_frame.py").read_bytes())
    parent=load(location/"run.py")
    root=parent.setup(args)
    corpus=load(HERE/"corpus.py")
    import cases
    from hepta.hia_scalar_modules import module_packet
    from hepta.hia_native_byte_runner import _runner_identity
    require(_runner_identity()==parent.RUNNER,"runner identity")
    p,receipt=composed(root,parent,base["pair.hepta"],local["frame.hepta"])
    sources=parent.capture()
    previous=json.loads(base["controlled.json"],object_pairs_hook=cases.unique)
    baseline={r["name"]:r for r in previous["records"] if r["core_status"]==0}
    require(len(baseline)==6 and previous["controller"]["core_sha256"]==parent.CORE,"parent observations")
    rows=corpus.inputs(sources,local["declarations.txt"])
    require(len(rows)==len({r["name"] for r in rows})==32,"corpus")
    records=[]
    for row in rows:
        observer=observe_native if args.controlled else observe_vm
        hashes,raw,record=observer(p,row,parent)
        # Generate reference packets only AFTER observing the two HIA outputs.
        expected,detail=corpus.expected(row,baseline,module_packet,cases.wire)
        require(hashes==list(map(digest,expected)) and (raw is None or raw==expected),"output "+row["name"])
        if not row["status"]:
            require(hashes[0]==baseline[row["base"]]["output_sha256"],"prior output")
            n,m=detail["app_frame_bytes"],detail["lib_frame_bytes"]
            data=expected[1][16:16+n+m]
            detail.update(app_frame_sha256=digest(data[:n]),lib_frame_sha256=digest(data[n:]))
            if raw is not None:
                record.update(frames_hex=raw[1][:16+n+m].hex())
        record.update(name=row["name"],status=row["status"],input_sha256=list(map(digest,row["args"])),
                      input_bytes=list(map(len,row["args"])),output_sha256=hashes,**detail)
        records.append(record)
        if args.verbose:
            print(row["name"],row["status"],file=sys.stderr,flush=True)
    require(local==capture(HERE,PINS) and base==capture(location,PARENT) and sources==parent.capture()
            and self_pin==digest((HERE/"run_frame.py").read_bytes()) and _runner_identity()==parent.RUNNER,
            "changed inputs")
    parent.checkout(root)
    return dict(schema="hia.typed-source-frames.v1",controller=receipt,parent=PARENT,local=PINS,
                checkout=parent.CHECKOUT,run_sha256=self_pin,records=records,controlled=args.controlled,
                status_counts=dict(Counter(r["status"] for r in records)),entry=ENTRY,
                generated_target_invoked=False,release_qualified=False,whole_loop_proved=False,
                default_enabled=False,runtime_authority=False,
                budgets=(dict(timeout_ms=5000,memory_bytes=256<<20,runner_sha256=parent.RUNNER,**NATIVE)
                         if args.controlled else dict(steps=parent.STEPS,heap=parent.HEAP)))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--pair-dir",type=Path,default=HERE.parent/"native-link-pair")
    cli.add_argument("--controlled",action="store_true")
    cli.add_argument("--verbose",action="store_true")
    sys.stdout.buffer.write((json.dumps(run(cli.parse_args()),indent=2,sort_keys=True)+"\n").encode())
