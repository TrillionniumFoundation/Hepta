"""Fixed two-stage HIA trial. There is no public input for intermediate programs."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from struct import unpack_from
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
LOCK="2709f5a9fb2e425e61efb3466add3309b0f94f336593b744843d69ea4e015820"
IDENTITIES=("78faf0fc1f01fe50da6194a69f9a1a565610b89e2b9c6e7138fa5e64e63d8cb9",
            "686b32720480dcf5502df2a14a5b0d5127102fcf34b6cb9dda3991f752e408be")
REFUSALS={"wrong_call_arity":"E_HIA_CALL","invalid_provider":"E_HIA_SSA","signature_mismatch":"E_HIA_CALL"}
CONTRASTS={"launch",*REFUSALS}
LIMITS=((10_000_000,128<<20),(10_000_000,32<<20))


def digest(b):
    return sha256(b).hexdigest()


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def engine():
    pin=(HERE/"protocol.lock").read_bytes()
    require(digest(pin)==LOCK,"protocol")
    for line in pin.decode().splitlines():
        expected,name=line.split("  ")
        path=HERE/name
        require(path.resolve()==path and digest(path.read_bytes())==expected,"component")
    require(runpy.run_path(str(HERE/"fragments.py"))["write"]()==(HERE/"fragments.hepta").read_bytes(),"constants")
    return SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"build.py")).items() if not k.startswith("_")})


def unwrap(observed,before):
    n=unpack_from("<Q",observed)[0]
    require(type(observed) is bytes and len(observed)==len(before) and 0<n<=len(before)-8
            and observed[n+8:]==before[n+8:],"length or tail")
    return observed[8:n+8]


def canonical(doc):
    return json.dumps(doc,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def decode(wire):
    doc=json.loads(wire)
    require(json.dumps(doc,separators=(",",":"),allow_nan=False).encode()==wire,"noncompact or duplicate JSON")
    return doc


def binding(row,graph,core,workspace):
    """Freshly bind all fields to original sources. No graph-only or digest-only admission."""
    from hepta.hia_agent_assembly import _parse_assembly_document
    from hepta.hia_program import verify_program,HIAProgramRejected
    from hepta.hia_program_tools import bounded_json_wire
    name=row["name"]
    a,b=row["args"][:2]
    require(name==graph["name"] and graph["input_sha256"]==[digest(a),digest(b)],"frozen request")
    declaration=re.fullmatch(rb"#module app\.entry (\w+)=lib\.(\w+)\((u64(?:,u64){0,5})\)->u64",a.splitlines()[0])
    require(declaration,"declaration")
    alias,symbol,types=(v.decode() for v in declaration.groups())
    left,right=map(_parse_assembly_document,(a,b))
    require(left.pop("exports")==["entry"] and left["module"]=="app" and right["module"]=="lib"
            and left["schema"]==right["schema"]=="hepta.hia.program.v8" and "exports" not in right,"module scope")
    project=dict(schema="hepta.hia.core-workspace.v1",entry="app",modules=[
            dict(core=left,exports=["entry"],imports=[dict(alias=alias,module="lib",symbol=symbol)]),
            dict(core=right,exports=[symbol],imports=[])])
    require(canonical(decode(workspace))==canonical(project),"workspace does not bind source")
    app,=deepcopy(left["functions"])
    lib,=deepcopy(right["functions"])
    require(app["name"]=="entry" and lib["name"]==symbol and len(app["blocks"])==len(lib["blocks"])==1,
            "function inventory")
    require(all(op["op"]!="call" for op in lib["blocks"][0]["ops"]),"provider call")
    calls=[op for op in app["blocks"][0]["ops"] if op["op"]=="call"]
    require(len(calls)==(2 if name=="spread" else 1) and all(op["attrs"]=={"function":alias} for op in calls),
            "call binding")
    for op in calls:
        op["attrs"]["function"]="f1"
    lib["name"]="f1"
    expected=dict(schema=left["schema"],module="core_workspace",exports=["entry"],functions=[app,lib])
    require(canonical(decode(core))==canonical(expected),"whole Core does not bind source")
    wc=digest(bounded_json_wire(project,8<<20))
    try:
        verified=verify_program(core)
    except HIAProgramRejected as exc:
        # The three fixed negative controls may exercise the gate privately.
        # This is not a generic submit-on-failure path.
        require(name in REFUSALS and graph["admitted"] is False and exc.code==REFUSALS[name],
                "unexpected formal refusal")
        return dict(admitted=False,host_code=exc.code,workspace_sha256=wc)
    require(name not in REFUSALS and graph["admitted"] is True and verified.sha256==graph["linked_core_sha256"]
            and wc==graph["workspace_sha256"] and lib["returns"]==["u64"]
            and [p["type"] for p in lib["params"]]==types.split(","),"host validation")
    return dict(admitted=True,linked_core_sha256=verified.sha256,workspace_sha256=wc)


def invoke(program,inputs,stage,runner,native):
    from hepta.hia_native_byte_runner import invoke_byte_program
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    fn=program.as_dict()["functions"][0]
    split=len(inputs)-2
    if native:
        r=invoke_byte_program(program,fn["name"],inputs,maximum_bytes=16384,timeout_ms=5000,memory_bytes=256<<20)
        require(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"] and
                r["leader_termination_confirmed"] and r["runner_source_unchanged"] and r["returncode"]==0
                and r["core_sha256"]==IDENTITIES[stage] and r["runner_sha256"]==runner
                and r["artifact_sha256"]==r["build_receipt"]["artifact_sha256"] and r["abi_status"]==0
                and r["build_receipt"]["foreign_buffer_exports"]==[[fn["name"],16384]]
                and r["stderr_sha256"]==digest(b""),"child "+str(r.get("status")))
        code=r["core_status"]
        allbytes=r["arguments"]
        meta={k:r[k] for k in ("abi_status","execution_started","termination_confirmed","leader_termination_confirmed",
              "runner_source_unchanged","returncode","stdout_sha256","stderr_sha256")}
        meta.update(build={k:r["build_receipt"][k] for k in ("implementation_sha256","machine_text_sha256",
                                                            "object_sha256","artifact_sha256")})
    else:
        m=_Machine(program,*LIMITS[stage],None,256)
        owners=tuple(_Owner(-i-1,bytearray(b)) for i,b in enumerate(inputs))
        views=[_View(o,i>=split) for i,o in enumerate(owners)]
        result=m.invoke(fn,views)
        require(len(result)==1 and not m.owners and not m.chains and m.loans_started==m.loans_ended
                and all(v.active and v.parent is owners[i] and v.mutable is (i>=split) for i,v in enumerate(views)),
                "VM loans")
        code=result[0]
        ledger=m.report(fn["name"],"returned",values=result,external_roots=owners)
        require(ledger["program_sha256"]==IDENTITIES[stage],"VM ledger")
        allbytes=[bytes(o.data) for o in owners]
        meta={k:ledger[k] for k in ("steps","resources")}
    require(allbytes[:split]==inputs[:split] and [len(b) for b in allbytes]==[len(b) for b in inputs],
            "borrowed buffers")
    return allbytes[split:],dict(**meta,status=code,input_sha256=list(map(digest,inputs)),
                                 output_sha256=list(map(digest,allbytes[split:])))


def run(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    self_digest=digest((HERE/"run.py").read_bytes())
    lib=engine()
    src,pack=lib.load(args)
    h=pack[5].setup(args)
    from hepta.hia_native_byte_runner import _runner_identity
    from hepta.hia_core_admission_native import ERROR_CODES
    runner=pack[5].RUNNER
    require(_runner_identity()==runner,"runner")
    graph={r["name"]:r for r in json.loads((args.source_dir/"graph.json").read_bytes())["records"]}
    earlier={r["name"]:r for r in json.loads((args.source_dir/"controlled.json").read_bytes())["records"]}
    programs=[]
    stages=[]
    for i in range(2):
        program,meta=lib.build(i,h,src,pack)
        require(meta["entry"]==program.as_dict()["functions"][0]["name"] and meta["sha256"]==IDENTITIES[i],"identity")
        programs.append(program)
        stages.append(meta)
        if args.verbose:print("built",i,meta["sha256"],file=sys.stderr,flush=True)
    cases=pack[4].samples(pack[3])
    records=[]
    for sample in cases:
        name=sample["name"]
        if name not in graph or (args.scope=="contrasts" and name not in CONTRASTS) or (args.scope=="extras" and name in CONTRASTS):
            continue
        original=list(sample["args"])
        require(list(map(digest,original))==earlier[name]["input_sha256"],"frozen inputs")
        returned,a=invoke(programs[0],original,0,runner,args.controlled)
        require(a["status"]==0,"no materialization")
        core,workspace=[unwrap(v,b) for v,b in zip(returned,original[2:],strict=True)]
        verdict=binding(sample,graph[name],core,workspace)
        if args.verbose: print(name,"bound",verdict,file=sys.stderr,flush=True)
        # Only the exact immutable return from the immediately preceding call
        # is passed to B. There is no file, cache, public token or replay input.
        final,b=invoke(programs[1],[core,*original],1,runner,args.controlled)
        if verdict["admitted"]:
            require(b["status"]==0 and b["output_sha256"]==earlier[name]["output_sha256"],"link output")
        else:
            require(b["status"] in ERROR_CODES and final==original[2:],"refusal")
            verdict["hia_code"]=ERROR_CODES[b["status"]]
            require(verdict["hia_code"]==verdict["host_code"],"diagnostic agreement")
        records.append(dict(name=name,materialize=a,gate=b,whole_core=core.decode(),
                            workspace=workspace.decode(),verdict=verdict))
        if args.verbose: print(name,"gate",b["status"],verdict.get("hia_code"),file=sys.stderr,flush=True)
    require(len(records)=={"all":11,"contrasts":4,"extras":7}[args.scope],"coverage")
    for label in ("materialize","gate"):
        if args.controlled:
            require(all(r[label]["build"]==records[0][label]["build"] for r in records),"build stability")
    engine().load(args)
    require(self_digest==digest((HERE/"run.py").read_bytes()) and _runner_identity()==runner,"stable source")
    pack[5].checkout(h)
    return dict(schema="hia.two-stage-admission.v1",source_inventory=lib.SOURCE,driver_sha256=self_digest,
        scope=args.scope,controlled=args.controlled,runner=runner,checkout=pack[5].CHECKOUT,
        protocol_sha256=LOCK,stages=stages,records=records,host_relay=True,public_stage_input=False,
        release_authority=False,generated_target_invoked=False,
        limits=dict(timeout_ms=5000,memory_bytes=256<<20) if args.controlled else LIMITS)


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",type=Path,required=True)
    for key,name in (("source","native-module-source"),("frame","native-module-frame"),("pair","native-link-pair")):
        p.add_argument("--"+key+"-dir",type=Path,default=HERE.parent/name)
    p.add_argument("--scope",choices=("all","contrasts","extras"),default="all")
    p.add_argument("--controlled",action="store_true")
    p.add_argument("--verbose",action="store_true")
    return p


if __name__=="__main__":
    print(json.dumps(run(parser().parse_args()),indent=2,sort_keys=True))
