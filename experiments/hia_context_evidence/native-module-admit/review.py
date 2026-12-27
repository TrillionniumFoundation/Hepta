"""Offline corpus-specific, independent syntax and observation replay. No Hepta import."""
import argparse
from base64 import b64encode
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from struct import pack
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
RUNNER="a8f779f28445610055e3377e852be62edf498a7490e0200174a2512a9cc89c69"
CODES={"E_HIA_SSA":4294967285,"E_HIA_CALL":4294967283}


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(b):
    return sha256(b).hexdigest()


def wire(doc,sort=False):
    return json.dumps(doc,sort_keys=sort,separators=(",",":"),allow_nan=False).encode()


def report(name):
    b=(HERE/name).read_bytes()
    doc=json.loads(b)
    check((json.dumps(doc,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()==b,"canonical report")
    return doc


def boot(args):
    path=HERE/"run.py"
    check(sha(path.read_bytes())==RUNNER,"runner")
    trial=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(path)).items() if not k.startswith("_")})
    build=trial.engine()
    driver,p=build.load(args)
    rows={r["name"]:r for r in p[4].samples(p[3]) if r["status"] in (0,3,4,7)}
    graph={r["name"]:r for r in json.loads((args.source_dir/"graph.json").read_bytes())["records"]}
    links={r["name"]:r for r in json.loads(p[2]["controlled.json"])["records"] if not r["core_status"]}
    previous={r["name"]:r for r in json.loads((args.source_dir/"controlled.json").read_bytes())["records"]}
    return trial,build,driver,p,rows,graph,links,previous


def function(raw,side):
    # Only the 12 named files and frozen patches. Every token must be consumed.
    lines=[x.split("#",1)[0].strip() for x in raw.decode().splitlines()]
    if side=="app":
        check(not lines.pop(0) and lines.pop(1)=="exports(entry)","exports")
    check(lines.pop(0)=="hia-asm.v2 hepta.hia.program.v8 "+side,"header")
    name,params=re.fullmatch(r"fn (\w+)\(([^)]*)\) -> \(u64\) effects\(\) entry\(b0\)",lines.pop(0)).groups()
    values=[]
    for p in params.split(",") if params else []:
        ident,typ=re.fullmatch(r"(\w+):(u64|u32)",p).groups()
        values.append(dict(name=ident,type=typ))
    check(lines.pop(0)=="block b0(*)" and lines.pop()=="end","single block")
    ret,=re.fullmatch(r"ret\((\w+)\)",lines.pop()).groups()
    ops=[]
    for expr in lines:
        dest,rhs=re.fullmatch(r"(\w+):u64 = (.+)",expr).groups()
        if m:=re.fullmatch(r"const (0|[1-9][0-9]*)",rhs):
            op,args,attrs="const",[],dict(value=int(m[1]))
        elif m:=re.fullmatch(r"call (\w+)\((\w+(?:,\w+)*)\)",rhs):
            op,args,attrs="call",m[2].split(","),dict(function=m[1])
        else:
            op,x,y=re.fullmatch(r"(int\.(?:add|sub|mul)\.wrap)\((\w+),(\w+)\)",rhs).groups()
            args,attrs=[x,y],{}
        ops.append(dict(out=[dict(name=dest,type="u64")],op=op,args=args,attrs=attrs))
    block=dict(id="b0",params=values,ops=ops,term=dict(op="ret",values=[ret]))
    return dict(name=name,params=values,returns=["u64"],effects=[],entry="b0",blocks=[block])


def reconstruct(a,b):
    alias,symbol,signature=re.fullmatch(r"#module app\.entry (\w+)=lib\.(\w+)\((u64(?:,u64){0,5})\)->u64",
                                       a.decode().splitlines()[0]).groups()
    f=function(a,"app")
    g=function(b,"lib")
    check(f["name"]=="entry" and g["name"]==symbol,"declared symbols")
    schema="hepta.hia.program.v8"
    modules=[dict(core=dict(schema=schema,module="app",functions=[f]),exports=["entry"],
                  imports=[dict(alias=alias,module="lib",symbol=symbol)]),
             dict(core=dict(schema=schema,module="lib",functions=[g]),exports=[symbol],imports=[])]
    workspace=dict(schema="hepta.hia.core-workspace.v1",entry="app",modules=modules)
    out=deepcopy([f,g])
    out[1]["name"]="f1"
    for op in out[0]["blocks"][0]["ops"]:
        if op["op"]=="call":
            check(op["attrs"]["function"]==alias,"wrong alias")
            op["attrs"]["function"]="f1"
    core=dict(schema=schema,module="core_workspace",exports=["entry"],functions=out)
    # Re-evaluate the tiny fragment's arity, argument types, SSA and results.
    error=None
    for fn in out:
        types={v["name"]:v["type"] for v in fn["params"]}
        block=fn["blocks"][0]
        for op in block["ops"]:
            target=op["out"][0]["name"]
            check(target not in types and all(x in types for x in op["args"]),"expression locality")
            actual=[types[x] for x in op["args"]]
            if op["op"]=="call":
                formal=[p["type"] for p in g["params"]]
                if formal!=actual or formal!=signature.split(","):
                    error="E_HIA_CALL"
            else:
                check(all(t=="u64" for t in actual),"scalar types")
            types[target]="u64"
        if types.get(block["term"]["values"][0])!="u64":
            error="E_HIA_SSA"
    return core,workspace,error


def observation(r,program,inputs,outputs,status,runner,stage,native):
    want=dict(status=status,input_sha256=list(map(sha,inputs)),output_sha256=list(map(sha,outputs)))
    if native:
        build=r["build"]
        check(set(build)=={"machine_text_sha256","implementation_sha256","object_sha256","artifact_sha256"}
              and all(re.fullmatch("[0-9a-f]{64}",s) for s in build.values()),"native build")
        msg=dict(schema="hepta.hia.byte-observation.v1",complete=True,
                 artifact_sha256=build["artifact_sha256"],core_sha256=program["sha256"],runner_sha256=runner,
                 function=program["entry"],abi_status=0,core_status=status,
                 arguments=[b64encode(t).decode() for t in [*inputs[:-2],*outputs]])
        want.update(build=build,execution_started=True,runner_source_unchanged=True,returncode=0,abi_status=0,
                    termination_confirmed=True,leader_termination_confirmed=True,
                    stdout_sha256=sha(wire(msg,True)+b"\n"),stderr_sha256=sha(b""))
    else:
        t=r["resources"]
        check(0<r["steps"]<=10_000_000 and 0<t["peak_bytes"]<=(128 if stage==0 else 32)<<20 and
              t["allocations"]==t["frees"]==t["owners_created"]==t["owners_dropped"]==t["allocation_attempts"]
              and t["loans_started"]==t["loans_ended"] and not any(t[k] for k in
                    ("live_owners","live_bytes","live_chains","live_chain_nodes","live_local_loans")),"VM conservation")
        want.update(resources=t,steps=r["steps"])
    check(wire(want,True)==wire(r,True),"observation replay")


def replay(args):
    trial,build,driver,p,rows,graph,links,previous=boot(args)
    files=[("vm.json","all"),("contrasts.json","contrasts"),("extras.json","extras")]
    vm=report("vm.json")
    check(len(rows)==11 and len(graph)==11,"corpus")
    check([s["nodes"] for s in vm["stages"]]==[194312,235861] and
          [s["functions"] for s in vm["stages"]]==[161,211] and
          tuple(s["entry"] for s in vm["stages"])==build.ENTRIES and
          tuple(s["sha256"] for s in vm["stages"])==trial.IDENTITIES and
          all(s["source_controller"]==driver.CORE for s in vm["stages"]),"program identities")
    builds=[None,None]
    cores=set()
    workspaces=set()
    contrast=[]
    observations=0
    for file,scope in files:
        v=report(file)
        native=scope!="all"
        limits=dict(timeout_ms=5000,memory_bytes=256<<20) if native else trial.LIMITS
        want=dict(schema="hia.two-stage-admission.v1",source_inventory=build.SOURCE,driver_sha256=RUNNER,
                  scope=scope,controlled=native,runner=p[5].RUNNER,checkout=p[5].CHECKOUT,
                  protocol_sha256=trial.LOCK,stages=vm["stages"],records=v["records"],host_relay=True,
                  public_stage_input=False,release_authority=False,generated_target_invoked=False,limits=limits)
        check(wire(want,True)==wire(v,True),"identity")
        names=[name for name in rows if not native or (name in trial.CONTRASTS)==(scope=="contrasts")]
        for item,name in zip(v["records"],names,strict=True):
            case=rows[name]
            a,b,out,proof=case["args"]
            core,ws,error=reconstruct(a,b)
            check(item["name"]==name and item["whole_core"].encode()==wire(core)
                  and item["workspace"].encode()==wire(ws),"independent syntax replay")
            c=sha(wire(core,True))
            w=sha(wire(ws,True))
            workspaces.add(w)
            check(error==trial.REFUSALS.get(name) and graph[name]["input_sha256"]==[sha(a),sha(b)]
                  and graph[name]["admitted"] is (error is None),"semantic comparison")
            if name in trial.CONTRASTS and not native:
                contrast.append(dict(name=name,core=c,graph=graph[name]["graph_input_sha256"],workspace=w,
                                     hia_status=CODES.get(error,0),diagnostic=error))
            if error is None:
                cores.add(c)
                verdict=dict(admitted=True,workspace_sha256=w,linked_core_sha256=c)
                check(c==graph[name]["linked_core_sha256"] and w==graph[name]["workspace_sha256"],"formal Core")
                original=links[case["base"]]
                packet=bytes.fromhex(original["packet_hex"])
                image=bytes.fromhex(original["image_hex"])
                output=pack("<2Q",len(packet),len(image))+packet+image
                frames=bytes.fromhex(previous[name]["frames_hex"])
                final=[output+out[len(output):],frames+proof[len(frames):]]
            else:
                verdict=dict(admitted=False,host_code=error,hia_code=error,workspace_sha256=w)
                final=[out,proof]
            check(wire(verdict,True)==wire(item["verdict"],True) and
                  list(map(sha,final))==previous[name]["output_sha256"],"verdict and prior bytes")
            prepared=[pack("<Q",len(x))+x+initial[8+len(x):] for x,initial in [(wire(core),out),(wire(ws),proof)]]
            for stage,label,inputs,outputs,status in [(0,"materialize",[a,b,out,proof],prepared,0),
                                    (1,"gate",[wire(core),a,b,out,proof],final,CODES.get(error,0))]:
                r=item[label]
                observation(r,v["stages"][stage],inputs,outputs,status,p[5].RUNNER,stage,native)
                observations+=1
                if native:
                    if builds[stage] is None:
                        builds[stage]=r["build"]
                    check(builds[stage]==r["build"],"unstable build")
    check([len({x[k] for x in contrast}) for k in ("graph","workspace","core")]==[1,4,4],"contrast")
    return dict(schema="hia.two-stage-replay.v1",requests_per_path=len(rows),whole_accepted_per_path=8,
            whole_refused_per_path=3,prior_link_outputs_per_path=8,distinct_valid_core=len(cores),
            distinct_workspace=len(workspaces),contrast=contrast,observations=observations,
            files={name:sha((HERE/name).read_bytes()) for name,_ in files},native_builds=builds,
            vm_peaks={k:{metric:max(r[k]["steps"] if metric=="steps" else r[k]["resources"][metric]
                for r in vm["records"]) for metric in ("steps","peak_bytes")} for k in ("materialize","gate")},
            receipts_authenticated=False,generated_target_invoked=False)


def cli():
    p=argparse.ArgumentParser(description=__doc__)
    for key,name in (("source","native-module-source"),("frame","native-module-frame"),("pair","native-link-pair")):
        p.add_argument("--"+key+"-dir",type=Path,default=HERE.parent/name)
    return p


if __name__=="__main__":
    print(json.dumps(replay(cli().parse_args()),indent=2,sort_keys=True))
