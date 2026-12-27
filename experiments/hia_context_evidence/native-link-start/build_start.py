"""Compile the HIA binding controller. Native testing is restricted to the fixed reviewed corpus."""
from argparse import ArgumentParser
from pathlib import Path
import re
from struct import unpack_from
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inputs import (CAP,PINS,ROOT,PAIR,PAIRS,bound_packet,bundle,corpus,decode,digest,read,require)
from run import (CHECKOUT,CORE as PAIR_CORE,PARTS,RUNNER,SOURCE as PAIR_SRC,STEPS,HEAP,assemble as pair_program,
                 checkout,setup)
INPUT_SCRIPT = "ae3e579a243741e602d29694681a82adb551bf107faa543cf14cb0fb2e1a0901"
SOURCE = "487fdfe04befbd17ff20eb3beb0adae2bf8052a2f83a225b18236290fe2d87f0"
CORE = "3d9534b3141fc6aa047c6465dec3e9bd9795b4ee1cb1fdff9ee4321f7e9fb6c7"
SHARED = "ee56e1a15ee5ae93620ece28d84d5babe97ff5cedd7970de49ffbcddea705cca"
OBJECT = "bc61ce2e2bf1c6c816f4b3decbf8af4ad1344a4d0ad06771828ad80d2be95fe9"
TEXT = "120cb72f3054f3bc63ba5bb422e17adf11d938c30cdaf3aea1261bd844cde512"


def program(root):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    base,_ = pair_program(root)
    source = read(ROOT/"start.hepta",SOURCE)+read(PAIR/"pair.hepta",PAIR_SRC).split(b"\n",1)[1]
    for filename,(pin,_,prefix) in PARTS.items():
        raw = read(root/"examples"/"hia_bootstrap"/filename,pin)
        source += re.sub(rb"\bf[0-9]+\b",lambda m:prefix.encode()+m[0],raw.split(b"\n",1)[1])
    checked = verify_program(assemble_program(source))
    require(checked.sha256==CORE and base.sha256==PAIR_CORE and len(checked.as_dict()["functions"])==113
            and checked.as_dict()["functions"][15:]==base.as_dict()["functions"],"pair integration")
    return checked


def unpack(case,raw):
    require(case["status"]==0 and len(raw)==CAP,"unexpected successful output")
    width, = unpack_from("<Q",raw)
    require(256<=width<=4096 and raw[8+width+16384:]==b"\xa5"*(CAP-8-width-16384),"outer envelope")
    bound = raw[8:8+width]
    require(bound==bound_packet(case["arguments"][0],case["values"]),"bound source and ABI")
    data = raw[8+width:8+width+16384]
    n,m = unpack_from("<QQ",data)
    require(1077<=n<=8245 and m==4096 and data[16+n+m:]==b"\xa5"*(16384-16-n-m),"pair envelope")
    return bound,data[16:16+n],data[16+n:16+n+m]


def vm_case(p,c):
    from hepta.hia_agent_buffers import reference_observation
    args = c["arguments"]
    vm = reference_observation(p,dict(function="start",arguments=[dict(bytes_hex=x.hex()) for x in args]),
                               (("start",CAP),),steps=STEPS,heap=HEAP)
    require(vm["status"]=="returned" and vm["values"]==[c["status"]]
            and [x["sha256"] for x in vm["buffers"][:3]]==list(map(digest,args[:3])),"VM "+c["name"]+str(vm.get("values")))
    resources = vm["ledger"]["resources"]
    require(not any(resources[k] for k in ("live_owners","live_bytes","live_local_loans","live_chains"))
            and resources["owners_created"]==resources["owners_dropped"] and
            resources["allocations"]==resources["frees"] and resources["loans_started"]==resources["loans_ended"],
            "balanced VM resources")
    output_digest = vm["buffers"][3]["sha256"]
    require((output_digest==digest(args[3]))==bool(c["status"]),"VM publication")
    return dict(vm_steps=vm["ledger"]["steps"],resources=resources,output_sha256=output_digest)


def controlled(p,c,row):
    from hepta.hia_native_byte_runner import invoke_byte_program
    args = c["arguments"]
    r = invoke_byte_program(p,"start",args,maximum_bytes=CAP,timeout_ms=5000,memory_bytes=256<<20)
    receipt = r["build_receipt"]
    require(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"]
            and r["leader_termination_confirmed"] and r["returncode"]==0 and r["runner_source_unchanged"]
            and r["runner_sha256"]==RUNNER and r["core_sha256"]==CORE and r["artifact_sha256"]==SHARED
            and receipt["object_sha256"]==OBJECT and receipt["machine_text_sha256"]==TEXT
            and receipt["foreign_buffer_exports"]==[["start",CAP]] and r["abi_status"]==0
            and r["core_status"]==c["status"] and r["arguments"][:3]==args[:3]
            and r["stderr_sha256"]==digest(b""),"bounded child "+c["name"])
    out = r["arguments"][3]
    require(digest(out)==row["output_sha256"],"VM / native disagreement")
    row["controlled_child"] = {k:r[k] for k in ("status","stdout_sha256","stderr_sha256","termination_confirmed",
        "returncode","execution_started","leader_termination_confirmed","runner_sha256","runner_source_unchanged",
        "artifact_sha256","core_sha256","abi_status","core_status")}
    if c["status"]:
        require(out==args[3],"refusal changed output")
    else:
        source,packet,image = unpack(c,out)
        row.update(bound_hex=source.hex(),packet_hex=packet.hex(),image_hex=image.hex())


def run(args):
    root = setup(args)
    from hepta.hia_native_byte_runner import _runner_identity
    read(ROOT/"inputs.py",INPUT_SCRIPT)
    require(_runner_identity()==RUNNER,"runner identity")
    p = program(root)
    rows = []
    suite = corpus()
    driver = digest(read(Path(__file__)))
    for case in suite:
        row = dict(name=case["name"],module=case["module"],declaration=case["values"],core_status=case["status"],
                   input_sha256=list(map(digest,case["arguments"])),**vm_case(p,case))
        if args.controlled:
            controlled(p,case,row)
        rows.append(row)
        if args.verbose:
            print(row["name"],row["core_status"],file=sys.stderr,flush=True)
    require(corpus()==suite and _runner_identity()==RUNNER and driver==digest(read(Path(__file__))),"unchanged corpus")
    read(ROOT/"start.hepta",SOURCE)
    read(ROOT/"inputs.py",INPUT_SCRIPT)
    checkout(root)
    return dict(schema="hia.external.link-start.v1",checkout=CHECKOUT,previous_entry_files=PINS,
                pair_core_sha256=PAIR_CORE,core_sha256=CORE,source_sha256=SOURCE,source_functions=15,
                unchanged_functions=98,foreign_export="start",vm_steps=STEPS,vm_heap=HEAP,
                controlled_child=args.controlled,generated_target_invoked=False,argv_supported=False,
                default_enabled=False,controller_proved=False,records=rows,
                native=dict(artifact_sha256=SHARED,object_sha256=OBJECT,text_sha256=TEXT,runner_sha256=RUNNER,
                            memory_bytes=256<<20,timeout_ms=5000) if args.controlled else None,
                scripts={"inputs.py":INPUT_SCRIPT,"build_start.py":driver})


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--controlled",action="store_true")
    cli.add_argument("--verbose",action="store_true")
    sys.stdout.buffer.write(bundle(run(cli.parse_args())))
