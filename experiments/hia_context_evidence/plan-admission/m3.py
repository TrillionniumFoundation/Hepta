#!/usr/bin/env python3
"""One offline, administrator-selected M3 object experiment. No generated program is run."""
import argparse
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

CATALOG="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"
IMAGE="6ac61d899c14b2ea024cca11e47c7b65579c48518ecd6067071b395bd84bf555"
ROUTES={"m3":"", "m3-core":"-native-core", "m3-json":"-native-json-core"}
ENV={"PATH":"/usr/bin:/bin","LC_ALL":"C.UTF-8"}
ALLOWED={"hia_describe","hia_read","hia_context","hia_candidate","hia_artifact",
         "hia_inspect","hia_verify","hia_emit"}
SWITCH={"section":"manifest","selfhost_module_profile":"module-built-classic-v9-object-development-v1"}


class Stop(Exception):
    pass


def check(value, code):
    if not value:
        raise Stop(code)


def wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()


def sha(raw):
    return sha256(raw).hexdigest()


def digest(value):
    return sha(wire(value))


def hex256(value):
    return isinstance(value,str) and bool(re.fullmatch(r"[0-9a-f]{64}",value))


def profile(route):
    return "module-built-classic-v9-capacity-v97-generational"+ROUTES[route]+"-object-development-v1"


def installation(route):
    return "hia.current-v9-capacity-v97-generational-module"+ROUTES[route]+"-compiler-linux-x86_64.v1"


def setup(root):
    check(sys.flags.isolated and sys.dont_write_bytecode,"use-python-I-B")
    check(not any(k.startswith(("HEPTA_","HIA_")) for k in os.environ),"ambient-selectors")
    catalog=(root/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
    check(sha(catalog)==CATALOG,"wrong-catalog")
    sys.path.insert(0,str(root))
    from tools.hia_agent_native_qualification import Session
    from hepta.hia_agent_contract import validate
    return Session,validate,{t["name"]:t for t in json.loads(catalog)["tools"]}


class Client:
    """Validate normal calls. One explicit malformed field is checked at both ends."""
    def __init__(self,send,validate,tools):
        self.send,self.validate,self.tools=send,validate,tools
        self.count=0

    def call(self,tool,args,*,expected_status="completed"):
        check(tool in ALLOWED,"disallowed-call")
        schema=self.tools[tool]
        if tool=="hia_describe" and args==SWITCH:
            from hepta.hia_agent_store import AgentRejected
            try:
                self.validate(args,schema["inputSchema"])
            except AgentRejected as exc:
                check(exc.code=="E_HIA_SCHEMA","wrong-selector-guard")
            else:
                raise Stop("public-selector-accepted")
        else:
            self.validate(args,schema["inputSchema"])
        self.count+=1
        reply=self.send(tool,args)
        self.validate(reply,schema["outputSchema"])
        check(reply["contract_version"]=="hepta.hia.agent-native.v1","contract")
        code=reply.get("error",{}).get("code","")
        check(reply["status"]==expected_status,"unexpected-%s-%s"%(tool,code))
        return reply

    def result(self,tool,args):
        return self.call(tool,args)["result"]


def refuse(session,tool,args,expected):
    err=session.client.call(tool,args,expected_status="rejected")["error"]
    check(err["code"]==expected,"unexpected-refusal-"+err["code"])
    return err["code"]


def wrap(fn,values):
    out=deepcopy(fn)
    block,=out["blocks"]
    x=block["params"][0]["name"]
    for i,k in enumerate(values):
        y,z="delta"+str(i),"acc"+str(i)
        block["ops"].extend([dict(op="const",args=[],out=[dict(name=y,type="u8")],attrs=dict(value=k)),
             dict(op="int.add.wrap",args=[x,y],out=[dict(name=z,type="u8")],attrs={})])
        x=z
    block["term"]["values"]=[x]
    return out


def check_claims(report,candidate,expect,subject):
    check(report["candidate"]==candidate and report["subject"]==subject and report["adopted"] is False
          and [(x["claim"],x["status"]) for x in report["checks"]]==expect,"qualification")
    return report["verification_receipt"]


def core_work(s,sample,templates):
    model=sample["core"]
    fn,=model["functions"]
    check(model["schema"]=="hepta.hia.program.v8" and fn["params"]==[{"name":"value","type":"u8"}]
          and fn["returns"]==["u8"] and fn["effects"]==[] and fn["blocks"][0]["ops"]==[]
          and fn==wrap(fn,[]) and fn["name"]=="identity","identity-template")
    case,=sample["workload"]["cases"]
    k,=case["arguments"]
    check(type(k) is int and 0<k<256 and case["expected"]["values"]==[k]
          and sample["objective"]["metric"]=="artifact_bytes","objective")
    tasks={"original":dict(model,functions=[wrap(fn,[k,256-k])]),"revised":model,
           "wrong":dict(model,functions=[wrap(fn,[1])])}
    work,goal,cost=[s.artifact(sample[field]) for field in ("workload","objective","cost_policy")]
    budget=dict(max_candidates=8,max_model_tokens=0,max_total_wall_ms=600000,
                max_native_wall_ms=10000,max_memory_bytes="536870912",cost_policy=cost)

    def freeze(base):
        res=s.client.result("hia_context",s.arguments(context=False,baseline_program=base,
              workload=work,objective=goal,budget=budget,compiler_profile=s.profiles["compiler"],
              target_profile=s.profiles["target"]))
        s.context=res["context"]
        check(res["context_is_execution_authority"] is False,"context-authority")
        return res["manifest"]

    freeze(None)
    first=s.context
    raw=s.artifact(tasks["original"])
    imp=s.client.result("hia_candidate",s.arguments(change=dict(kind="import",format="core-json",source=raw)))
    orig=imp["candidate"]
    check(imp["core_admitted"] and not imp["behavior_equivalence_proved"] and not imp["adopted"]
          and raw["sha256"]==orig["sha256"]==digest(tasks["original"]),"baseline-intake")
    frozen=s.read_json(freeze(orig))
    check(s.context!=first and frozen["baseline_program"]==orig and frozen["budget"]==budget
          and frozen["workload"]==work and frozen["objective"]==goal
          and not frozen["context_is_execution_authority"],"context-substitution")
    valid=[("core_admission","proved")]
    subject={"kind":"core"}
    admission=s.verify(orig)
    check_claims(admission,orig,valid,subject)
    inspected=s.client.result("hia_inspect",s.arguments(mutable=False,program=orig,
          view="function",selector={"function":fn["name"]}))
    original=s.read_json(inspected["view_artifact"])
    check(inspected["program"]==orig and original==tasks["original"]["functions"][0],"inspection")
    ops=original["blocks"][0]["ops"]
    pair=[ops[i]["attrs"]["value"] for i in (0,2)]
    check(sum(pair)%256==0 and wrap(fn,pair)==original,"unsupported-rewrite")
    shape=templates["examples"]["core_equivalence"]["arguments"]
    check(shape["subject"]==subject and shape["claims"]==["core_admission","behavior_equivalence"]
          and shape["validation_profile"]==s.profiles["validation"],"equivalence-template")

    def revision(name,status):
        patch=dict(schema="hepta.hia.patch.v1",expected_sha256=orig["sha256"],edits=[
            dict(action="replace_function",function=fn["name"],definition=tasks[name]["functions"][0])])
        change=dict(kind="patch",base_program=orig,patch_schema=patch["schema"],patch=s.artifact(patch))
        result=s.client.result("hia_candidate",s.arguments(change=change))
        cand=result["candidate"]
        check(result["core_admitted"] and not result["behavior_equivalence_proved"] and not result["adopted"]
              and result["base_program"]==orig and cand["sha256"]==digest(tasks[name])
              and s.read(cand)==wire(tasks[name]),"patch-admission")
        proof=s.verify(cand,base=orig,subject=subject,claims=shape["claims"])
        check_claims(proof,cand,valid+[("behavior_equivalence",status)],subject)
        evidence=s.read_json(proof["checks"][1]["evidence_artifact"])
        return cand,proof,evidence,change

    revised,verified,good,change=revision("revised","proved")
    wrong,_,bad,_=revision("wrong","refuted")
    check(good["complete"] and good["checked"]==good["required"]==256,"incomplete-equivalence")
    check(bad["counterexample"]=={"function":"identity","arguments":[0]}
          and bad["before"]["values"]==[0] and bad["after"]["values"]==[1],"missing-counterexample")
    stale=refuse(s,"hia_candidate",s.arguments(change=dict(change,base_program=revised)),"E_HIA_REJECTED")
    return (dict(programs=tasks,baseline_context=first,frozen_context=s.context,metric="artifact_bytes",
        behavior=dict(method=good["method"],checked=good["checked"],required=good["required"]),
        refused_by_client=dict(wrong=wrong["sha256"],witness=bad["counterexample"],
            before=bad["before"]["values"],after=bad["after"]["values"]),stale_patch=stale),
        [(orig,admission),(revised,verified)])


def controls(s):
    return dict(public_selector=refuse(s,"hia_describe",SWITCH,"E_HIA_SCHEMA"),
        unissued_backend=refuse(s,"hia_describe",dict(section="backend",
                      backend_profile="hia.unissued-module-backend.v1"),"E_HIA_PROFILE"))


def core_only(root):
    # Actual direct service, intentionally no selfhost claims and no emission.
    Session,validate,tools=setup(root)
    from hepta.hia_agent_service import HIAAgentService
    with tempfile.TemporaryDirectory() as directory:
        svc=HIAAgentService(str(Path(directory)/"state"))
        try:
            def send(name,args):
                check(name!="hia_emit","local-no-emission")
                res=svc.call(name,args)
                print(name,res["status"],res.get("error",{}).get("code",""),file=sys.stderr,flush=True)
                return res
            client=Client(send,validate,tools)
            s=Session(client,prefix="core-only")
            checks=controls(s)
            templates=s.read_json(s.manifest["resources"]["verification_examples"])
            result,_=core_work(s,svc._examples("hepta.hia.program.v8"),templates)
            print(json.dumps(dict(mode="local-direct-service-core-only",m3=False,emitted=False,
                calls=client.count,checks=checks,**result),sort_keys=True,indent=2))
        finally:
            svc.close()


def select(s,admin):
    m=s.manifest
    route=admin["route"]
    pins=admin["installation"]
    check(m["installation"]==pins and m["catalog_sha256"]==s.catalog_sha256==CATALOG,"discovery")
    caps=m["selected_capabilities"]
    compiler=s.read_json(m["profile_manifests"]["compiler"])
    backend=s.read_json(m["profile_manifests"]["backend"])
    p=compiler["producer"]
    check(compiler["backend"]=="hia-selfhost" and p==backend["producer"]==caps["compiler"]["producer"]
          and p["compiler_cold_report_sha256"] is None and backend["codegen_kinds"]==["canonical"]
          and caps["backend"]["output_kinds"]==backend["output_kinds"]==["object"]
          and backend["core_schemas"]==["hepta.hia.program.v8","hepta.hia.program.v9"]
          and caps["backend"]["machine_plan_schemas"]==[] and backend["machine_plans"] is False
          and caps["execution"]["selected_profile_permits_target_execution"] is False
          and all(backend[k] is False for k in ("evaluate_supported","adopt_supported","rollback_supported",
              "slot_status_supported","slot_invocation_supported","universal_backend_refinement_proved")),
          "backend-scope")
    module=p["module_installation"]
    core=p.get("native_core_installation")
    native=p.get("native_json_installation")
    check(module["linked_image_sha256"]==IMAGE and module["scope"]["generation"]==3
          and module["scope"]["object_only_runtime"] is True and module["profile"]==installation("m3")
          and module["scope"]["full_cold_qualification_inherited"] is False
          and (core is not None)==(route!="m3")==("native_helpers_sha256" in pins)
          and (native is not None)==(route=="m3-json"),"lineage")
    if core is not None:
        check(core["profile"]==installation("m3-core") and core["module_installation"]==module
              and core["native_helpers_sha256"]==pins["native_helpers_sha256"]
              and core["core_admission"]["compiler_sha256"]==IMAGE
              and backend["native_core_admission"] is True,"core-composition")
    if native is not None:
        check(native["native_core_installation"]==core and backend["native_raw_core_json_intake"] is True
              and backend["json_environment_selectors"] is False,"json-composition")
    for level in (module,core,native):
        if level is not None:
            check(level["qualification"]=="development" and all(level["scope"][key] is False
                  for key in ("default_selected","release_qualified","execution_authority")),"release-scope")
    outer=native or core or module
    check(outer["profile"]==installation(route) and outer["manifest_sha256"]==admin["manifest_sha256"],
          "wrong-installation")
    return p


def plan_guard(s,candidate,proof):
    # Precisely the public v5 shape from the direct-backend demonstration,
    # retargeted to this revision. It must fail at the M3 profile boundary.
    plan=dict(schema="hepta.hia.agent.machine-plan.v5",core_sha256=candidate["sha256"],
        function_order=["identity"],block_order={},scratch_registers={"r10":"r10","r11":"r11"},
        instruction_selection=dict(move_immediate="mov32_if_exact",alu_immediate="imm8_if_exact",
                                   scalar_select="cmov_scalar"),
        function_alignment=1,value_registers={"identity":{"value":"r8"}})
    ref=s.artifact(plan)
    check(ref["sha256"]==digest(plan),"plan-bytes")
    subject=dict(kind="agent_machine_plan",backend_profile=s.backend,plan_profile=s.profiles["plan"],plan=ref)
    args=s.arguments(candidate=candidate,base_program=None,subject=subject,
                     claims=["lowering_refinement"],validation_profile=s.profiles["validation"])
    err="E_HIA_SELFHOST_PROFILE"
    verify=refuse(s,"hia_verify",args,err)
    receipt=proof["verification_receipt"]
    code=dict(kind="agent_plan",plan_profile=s.profiles["plan"],plan=ref,verification_receipt=receipt)
    args=s.arguments(candidate=candidate,backend_profile=s.backend,output_kind="object",
                     codegen=code,verification_receipts=[receipt])
    emit=refuse(s,"hia_emit",args,err)
    args=s.arguments(candidate=candidate,backend_profile=s.backend,output_kind="shared",
        codegen=dict(kind="canonical",lowering_profile=s.profiles["lowering"]),verification_receipts=[receipt])
    shared=refuse(s,"hia_emit",args,err)
    return dict(plan_sha256=digest(plan),verify_machine_plan=verify,emit_machine_plan=emit,shared=shared)


def object_info(data):
    check(data[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",data,16)==(1,62),"not-x86-object")
    offset=struct.unpack_from("<Q",data,40)[0]
    size,n,strings=struct.unpack_from("<HHH",data,58)
    check(size==64 and strings<n and offset+size*n<=len(data),"object-sections")
    def section(i):
        return struct.unpack_from("<IIQQQQ",data,offset+size*i)
    *_,index,count=section(strings)
    names=data[index:index+count]
    matches=[]
    for i in range(n):
        name,kind,flags,_,start,length=section(i)
        if names[name:].startswith(b".text\0"):
            check(kind==1 and flags & 4 and length>0 and start+length<=len(data),"invalid-text")
            matches.append(length)
    check(len(matches)==1,"missing-text")
    return dict(object_bytes=len(data),text_bytes=matches[0],object_sha256=sha(data))


def deliver(s,program,candidate,proof,producer):
    check(candidate["sha256"]==digest(program) and all(c["status"]=="proved" for c in proof["checks"]),
          "no-authorization")
    refs=[proof["verification_receipt"]]
    emitted=s.emit(candidate,kind="object",receipts=refs)
    check(emitted["codegen_backend"]=="hia-selfhost" and emitted["candidate"]==candidate
          and all(emitted[k] is False for k in ("llvm_codegen_used","external_assembler_used",
              "linker_used","native_execution_observed","adopted")),"unexpected-output")
    build=s.read_json(emitted["build_receipt"])
    data=s.read(emitted["native_artifact"])
    info=object_info(data)
    check(build["native_artifact"]==emitted["native_artifact"] and build["candidate"]==candidate
          and build["core_sha256"]==candidate["sha256"] and build["context"]==s.context
          and build["machine_plan"] is None and build["codegen"]==
              dict(kind="canonical",lowering_profile=s.profiles["lowering"])
          and build["output_kind"]=="object" and build["verification_receipts"]==refs
          and build["object_sha256"]==emitted["native_artifact"]["sha256"]==sha(data),
          "build-binding")
    encoded=s.encoding(candidate,emitted)
    subject=dict(kind="native_artifact",backend_profile=s.backend,native_artifact=emitted["native_artifact"],
                 build_receipt=emitted["build_receipt"])
    check_claims(encoded,candidate,[("encoding_check","proved")],subject)
    again=s.read_json(encoded["checks"][0]["evidence_artifact"])
    check(again["method"]=="complete_native_rederivation" and again["bytes_equal"] is True
          and again["object_identity_equal"] is True and again["actual_sha256"]==again["rederived_sha256"]==sha(data),
          "object-reemission")
    for item in (build,again):
        b=item["native_build"]
        r=b["producer_receipt"]
        check(b["producer"]==producer and b["core_sha256"]==r["core_sha256"]==candidate["sha256"]
              and r["compiler_wire_sha256"]==digest(dict(program,exports=["identity"])) and r["exports"]==["identity"]
              and r["artifact_sha256"]==sha(data)==b["object_sha256"] and r["artifact_bytes"]==len(data)
              and r["capture"]["execution"]=="sealed-memfd-exec" and r["capture"]["leader_reaped"] is True
              and r["capture"]["returncode"]==0 and r["claims"]["generated_program_executed"] is False
              and r["claims"]["compiler_executed"] is True and r["claims"]["fallback_used"] is False
              and all(r.get(key)==producer.get(key) for key in
                       ("module_installation","native_core_installation","native_json_installation")),
              "producer-receipt")
    return dict(**info,core_sha256=candidate["sha256"],compiler_wire_sha256=r["compiler_wire_sha256"],
        encoding_check="proved",actual_object_rederived=True,generated_object_invocations=0)


def scenario(session,admin):
    s=session
    producer=select(s,admin)
    sample=s.read_json(s.manifest["resources"]["examples"])
    templates=s.read_json(s.manifest["resources"]["verification_examples"])
    check(templates["example_references_issued"] is False and templates["execution_authority_granted"] is False
          and templates["examples"]["emitted_native"]["arguments"]["claims"]==["encoding_check"],
          "template-authority")
    guards=controls(s)
    result,rows=core_work(s,sample,templates)
    guards.update(plan_guard(s,*rows[1]))
    objects={name:deliver(s,result["programs"][name],cand,proof,producer)
             for name,(cand,proof) in zip(("original","revised"),rows)}
    check(objects["original"]["object_sha256"]!=objects["revised"]["object_sha256"],"same-objects")
    delta=objects["original"]["object_bytes"]-objects["revised"]["object_bytes"]
    return dict(schema="hia.agent.m3.object-observation.v1",**result,admin=admin,controls=guards,
        builds=objects,object_bytes_saved=delta,decision="review-only" if delta>0 else "keep",
        transport="official Python Worker",calls=s.client.count,mcp=False,adopted=False,
        native_refinement_proved=False,generated_object_invocations=0,performance_measured=False)

def git_source(root):
    def git(*args):
        return subprocess.run(["git","--no-replace-objects","-C",str(root),*args],env=ENV,
                  capture_output=True,timeout=20,check=True).stdout.decode().strip()
    check(git("status","--porcelain=v1")=="","dirty-checkout")
    return dict(head=git("rev-parse","HEAD"),tree=git("rev-parse","HEAD^{tree}"))


def operator_manifest(args):
    path=args.manifest.absolute()
    check(path==path.resolve(strict=True) and path.is_file() and path.stat().st_size<=65536,
          "manifest-path")
    raw=path.read_bytes()
    check(hex256(args.manifest_sha256) and sha(raw)==args.manifest_sha256,"manifest-pin")
    doc=json.loads(raw)
    check(doc["profile"]==installation(args.route) and doc["qualification"]=="development"
          and doc["scope"]["execution_authority"] is False,"manifest-scope")
    return path


def invoke(root,options,raw):
    command=[sys.executable,"-B","-E","-s","-m","hepta.hia_agent_worker",*options]
    try:
        result=subprocess.run(command,cwd=root,input=raw,capture_output=True,env=ENV,timeout=120)
    except subprocess.TimeoutExpired:
        raise Stop("worker-timeout-observe-original-no-retry")
    if result.returncode or result.stderr:
        raise Stop("worker-exit-"+str(result.returncode)+"-stderr-sha256-"+sha(result.stderr))
    check(len(result.stdout)<=524288,"report-size")
    value=json.loads(result.stdout)
    check(wire(value)+b"\n"==result.stdout,"noncanonical-report")
    return value


def check_admin(admin):
    names={"worker_sha256","backend_sha256","catalog_sha256"}
    check(admin["route"] in ROUTES and admin["worker_profile"]==profile(admin["route"])
          and hex256(admin["manifest_sha256"]) and hex256(admin["state_binding_sha256"]),"operator")
    if admin["route"]!="m3":
        names.add("native_helpers_sha256")
    pins=admin["installation"]
    check(set(pins)==names and all(hex256(i) for i in pins.values()) and pins["catalog_sha256"]==CATALOG,
          "installation-keys")


def request(admin,tool,args):
    data=dict(schema="hia-agent-worker-request-v1",tool=tool,arguments=args,
              catalog_sha256=CATALOG,profile_sha256=digest(admin))
    return dict(data,request_sha256=digest(data))


def response(admin,req,report):
    answer=report["response"]
    expected=dict(schema="hia-agent-worker-report-v1",tool=req["tool"],
        profile_sha256=req["profile_sha256"],request_sha256=req["request_sha256"],
        complete=True,response=answer,**admin["installation"])
    check(wire(report)==wire(expected),"response-binding")
    return answer


def execute(args,root,source):
    Session,validate,tools=setup(root)
    path=operator_manifest(args)
    output=args.out.absolute()
    check(output==output.resolve() and root not in output.parents and path.parent not in output.parents,
          "external-output-required")
    output.mkdir(mode=0o700)
    flags=["--selfhost-module-profile",profile(args.route),"--selfhost-compiler-manifest",str(path),
           "--selfhost-compiler-sha256",args.manifest_sha256]
    pins=invoke(root,flags+["--installation-manifest"],b"")
    # Keep private process state outside the archive. Never serialize an
    # administrative path. Every new request binds the original selection.
    with tempfile.TemporaryDirectory(prefix="m3-private-",dir=output.parent) as private:
        state=Path(private)/"state"
        admin=dict(route=args.route,worker_profile=profile(args.route),manifest_sha256=args.manifest_sha256,
                   state_binding_sha256=sha(os.fsencode(state)),installation=pins,source=source)
        check_admin(admin)
        flags+=["--state-root",str(state),"--request-json-stdin"]
        for name in ("worker","backend","catalog"):
            flags+=["--expected-"+name+"-sha256",pins[name+"_sha256"]]
        trace=[]
        def send(name,fields):
            req=request(admin,name,fields)
            check(len(wire(req))<=524288,"request-size")
            print(len(trace)+1,name,req["request_sha256"],file=sys.stderr,flush=True)
            report=invoke(root,flags,wire(req)+b"\n")
            answer=response(admin,req,report)
            trace.append(dict(request=req,report=report))
            print(answer["status"],answer.get("error",{}).get("code",""),file=sys.stderr,flush=True)
            return answer
        client=Client(send,validate,tools)
        observation=scenario(Session(client,prefix="m3-object"),admin)
        raw=wire(trace)
        blocked=(str(root),private,str(path.parent),str(output),str(Path.home()),"/workspace/","/home/","/tmp/")
        check(len(raw)<=8*1024*1024 and not any(os.fsencode(t) in raw for t in blocked if len(t)>1),
              "nonportable-transcript")
        check(source==git_source(root) and operator_manifest(args)==path,"source-drift")
        observation["transcript_sha256"]=sha(raw)
        (output/"transcript.json.gz").write_bytes(gzip.compress(raw,mtime=0))
        (output/"summary.json").write_text(json.dumps(observation,indent=2,sort_keys=True)+"\n")
    return replay(output,root,source)


def replay(folder,root,source):
    Session,validate,tools=setup(root)
    result=json.loads((folder/"summary.json").read_bytes())
    with gzip.open(folder/"transcript.json.gz") as stream:
        raw=stream.read(8*1024*1024+1)
    check(len(raw)<=8*1024*1024 and sha(raw)==result["transcript_sha256"],"trace-digest")
    records=json.loads(raw)
    check(wire(records)==raw,"trace-format")
    admin=result["admin"]
    check_admin(admin)
    check(admin["source"]==source,"source-differs")
    def read(name,fields):
        check(records,"missing-call")
        record=records.pop(0)
        req=request(admin,name,fields)
        check(wire(req)==wire(record["request"]),"policy-drift")
        return response(admin,req,record["report"])
    client=Client(read,validate,tools)
    regenerated=scenario(Session(client,prefix="m3-object"),admin)
    regenerated["transcript_sha256"]=sha(raw)
    check(not records and wire(regenerated)==wire(result),"observation-drift")
    print(json.dumps(dict(replay="matched",**regenerated),sort_keys=True,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest="mode",required=True)
    for mode in ("run","replay","core-check"):
        p=modes.add_parser(mode)
        p.add_argument("--checkout",type=Path,required=True)
        if mode=="run":
            p.add_argument("--route",choices=tuple(ROUTES),required=True)
            p.add_argument("--manifest",type=Path,required=True)
            p.add_argument("--manifest-sha256",required=True)
            p.add_argument("--out",type=Path,required=True)
        if mode=="replay":
            p.add_argument("--evidence",type=Path,required=True)
    args=parser.parse_args()
    root=args.checkout.resolve(strict=True)
    source=git_source(root)
    if args.mode=="core-check":
        return core_only(root)
    if args.mode=="run":
        return execute(args,root,source)
    return replay(args.evidence,root,source)


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        # Avoid including an operator's private manifest, source or state path.
        tb=exc.__traceback__
        lines=[]
        while tb is not None:
            if tb.tb_frame.f_code.co_filename==__file__:
                lines.append(tb.tb_lineno)
            tb=tb.tb_next
        message=str(exc) if isinstance(exc,Stop) else type(exc).__name__
        print(json.dumps(dict(status="stopped",reason=message,lines=lines,
                              automatic_retry=False)),file=sys.stderr)
        raise SystemExit(1)
