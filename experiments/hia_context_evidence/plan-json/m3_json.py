#!/usr/bin/env python3
"""M3 JSON-only observation. Keep all unmodified Worker reports in memory only."""
import argparse
import base64
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import tempfile

POLICY="cf80fde53a8b7fcee670951ba98957b81315da8684bafa720c7eebd545c1b0f9"
SOURCE={"head":"0ef53ce37e3faf910b85c13d7d74c731cc16f481","tree":"08ef1fea0410af5918d8a59e13a2706a6dd456aa"}
# Independently frozen original M3 Direct and M3 Core object observations.
CORE={"original":"508304e76a2a01fa3abb72c5198d6de0612aa9eac8e5244ad4cc884151543554",
      "revised":"fad51f1ee23138e28f192ecb567568d99071d3deeb6f06ce18dc5f4fe09d1696",
      "wrong":"80aa3f77e8f180c58669fc0f0b347cd0d4abaab423174932069b96d06cbc988d"}
OBJECTS={"original":("a1f09396eaa341cb447c2af980ea9f33f00ecf1079c098c532452c326774b0f4",832,172),
         "revised":("9762a259b44cc956d823729782824e7b46246ef6c72b833d1cd89214efad75ee",776,120)}
ROLE_KEYS=("json_decode_identity","json_canonical_identity","core_admission_identity")
MAX=8*1024*1024
STAGE="setup"


class Hold(Exception):
    pass


def require(value,reason):
    if not value:
        raise Hold(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()


def policy(path):
    raw=path.read_bytes()
    require(sha(raw)==POLICY,"wrong-policy")
    spec=importlib.util.spec_from_file_location("pinned_m3_policy",path)
    module=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module


def blocked(raw,patterns):
    return any(os.fsencode(t) in raw for t in patterns if len(t)>1)


def public_guard(blob,patterns):
    # The v1 block list and size bound also apply to every new output.
    require(len(blob)<=MAX and not blocked(blob,patterns),"nonportable-output")


def safe_values(value):
    # No free-form input, strings from the server, opaque references or URI fields.
    if type(value) is dict:
        for key,item in value.items():
            require(bool(re.fullmatch("[a-z0-9_]+",key)),"summary-key")
            safe_values(item)
    elif type(value) is str:
        require(bool(re.fullmatch("[A-Za-z0-9_.-]{1,128}",value)),"summary-text")
    else:
        require(type(value) in (int,bool),"summary-type")


def classify(value,owners,patterns):
    """Count exact independently pinned private bindings. Export no field data."""
    if isinstance(value,list):
        return sum(classify(e,owners,patterns) for e in value)
    if not isinstance(value,dict):
        require(not blocked(wire(value),patterns),"unexpected-private-field")
        return 0
    count=0
    for name,child in value.items():
        require(not blocked(wire(name),patterns),"private-field-name")
        require(name not in ("manifest_path","image_path"),"unbound-path")
        if name=="owner_binding" and isinstance(child,dict) and any(k in child for k in ROLE_KEYS):
            require(wire(child)==wire(owners),"foreign-owner-binding")
            count+=1
        else:
            count+=classify(child,owners,patterns)
    return count


def audit_pages(records,owners,patterns):
    """Authenticate full pages before inspecting path-bearing JSON nested as text."""
    assets={}
    active=None
    groups=pages=0
    for item in records:
        req=item["request"]
        response=item["report"]["response"]
        if req["tool"]!="hia_read":
            require(active is None and not blocked(wire(item),patterns),"unexpected-outer-field")
            continue
        require(response["status"]=="completed","read-refused")
        page=response["result"]
        outer=deepcopy(item)
        del outer["report"]["response"]["result"]["content"]
        public_guard(wire(outer),patterns)
        args=req["arguments"]
        ref=args["artifact"]
        require(page["artifact"]==ref and page["encoding"] in ("utf8","base64"),"read-binding")
        if active is None:
            active=(ref,None,page["encoding"],bytearray())
        current,cursor,encoding,data=active
        require(current==ref and args.get("cursor")==cursor and page["encoding"]==encoding,"page-cursor")
        chunk=page["content"].encode() if encoding=="utf8" else base64.b64decode(page["content"],validate=True)
        require(0<len(chunk)<=args["max_bytes"] and len(data)+len(chunk)<=MAX,"page-size")
        data.extend(chunk)
        pages+=1
        token=page["next_cursor"]
        if token is not None:
            require(token=="page-"+sha(wire(dict(artifact=ref,offset=len(data)))),"cursor-offset")
            active=(current,token,encoding,data)
            continue
        raw=bytes(data)
        require(sha(raw)==ref["sha256"],"artifact-digest")
        assets[wire(ref)]=raw
        if encoding=="utf8":
            doc=json.loads(raw)
            require(wire(doc)==raw,"artifact-noncanonical")
            groups+=classify(doc,owners,patterns)
        else:
            require(sha(raw) in {r[0] for r in OBJECTS.values()},"unexpected-binary")
            public_guard(raw,patterns)
        active=None
    require(active is None and groups>0,"missing-bound-json")
    return assets,dict(pages=pages,exact_json_owner_bindings=groups,
        bound_manifest_fields=3*groups,bound_image_fields=3*groups,unexpected_private_fields=0)


def gather(m,client,admin,trace):
    """Run the unchanged v1 task, then read six original immutable references."""
    s=client
    observation=m.scenario(s,admin)
    require({k:m.digest(v) for k,v in observation["programs"].items()}==CORE,"wrong-programs")
    inputs=[]
    for item in trace:
        q=item["request"]
        rep=item["report"]["response"]
        if rep["status"]!="completed":
            continue
        args=q["arguments"]
        if q["tool"]=="hia_candidate" and args["change"]["kind"]=="import":
            inputs.extend([args["change"]["source"],rep["result"]["candidate"],rep["result"]["diagnostics"]])
        if q["tool"]=="hia_verify" and args["subject"]["kind"]=="core":
            inputs.append(rep["result"]["checks"][0]["evidence_artifact"])
    require(len(inputs)==6,"missing-intake-references")
    for ref in inputs:
        s.read(ref)
    return observation


def replay(m,raw,admin,Session,validate,tools):
    """Replay byte-for-byte in memory. Never construct a second live Worker."""
    original=json.loads(raw)
    require(wire(original)==raw and len(raw)<=MAX,"transcript-bound")
    consumed=[]
    def read(tool,fields):
        require(len(consumed)<len(original),"short-trace")
        item=original[len(consumed)]
        req=m.request(admin,tool,fields)
        require(wire(item["request"])==wire(req),"policy-replay")
        consumed.append(item)
        return m.response(admin,req,item["report"])
    s=Session(m.Client(read,validate,tools),prefix="m3-object")
    result=gather(m,s,admin,consumed)
    require(len(original)==len(consumed),"extra-records")
    return result


def inspect_bindings(m,records,assets,selected,obs):
    from hepta.hia_module_compiler_v9_generation_core_producer import validate_observation
    from hepta.hia_module_core_json_intake import validate_intake
    from hepta.hia_program import verify_program
    owners=selected["owner_binding"]
    core=selected["native_core_installation"]
    programs={CORE[k]:verify_program(wire(v)) for k,v in obs["programs"].items()}
    native_calls=set()
    raw_calls=set()
    output={}
    def doc(ref):
        return json.loads(assets[wire(ref)])
    def intake(report,program,ref,caller):
        value=report["raw_core_intake_observation"]
        validate_intake(value,assets[wire(ref)],program.canonical_bytes,ref,owners)
        require(value["caller_kind"]==caller,"intake-caller")
        key=(value["observation_scope"],value["invocation"])
        require(key not in raw_calls,"recycled-intake")
        raw_calls.add(key)
    def native(value,program):
        validate_observation(value,program,core)
        key=(value["observation_scope"],value["invocation"])
        require(key not in native_calls,"recycled-native-core")
        native_calls.add(key)
    for item in records:
        req=item["request"]
        rep=item["report"]["response"]
        if rep["status"]!="completed" or req["tool"] not in ("hia_verify","hia_emit","hia_candidate"):
            continue
        tool,args,result=req["tool"],req["arguments"],rep["result"]
        candidate=result["candidate"]
        program=programs[candidate["sha256"]]
        require(assets[wire(candidate)]==program.canonical_bytes,"candidate-bytes")
        if tool=="hia_candidate":
            if args["change"]["kind"]=="import":
                intake(doc(result["diagnostics"]),program,args["change"]["source"],"agent_candidate_import")
            continue
        if tool=="hia_verify":
            evidence=doc(result["checks"][0]["evidence_artifact"])
            if args["subject"]["kind"]=="core":
                require(evidence["core_admission_owner"]=="HIA" and evidence["core_sha256"]==program.sha256,
                        "admission-owner")
                native(evidence["module_native_core_admission"],program)
                intake(evidence,program,candidate,"agent_program")
                continue
            require(args["subject"]["kind"]=="native_artifact","unexpected-proof")
            container=evidence
        else:
            container=doc(result["build_receipt"])
            intake(container,program,candidate,"agent_program")
            label,=[k for k,pin in CORE.items() if pin==program.sha256]
            require(label in OBJECTS and label not in output,"wrong-emission")
            data=assets[wire(result["native_artifact"])]
            info=m.object_info(data)
            require((sha(data),len(data),info["text_bytes"])==OBJECTS[label],"object-mismatch")
            output[label]=data
        receipt=container["native_build"]["producer_receipt"]
        require(wire(receipt["native_json_installation"])==wire(selected),"json-identity")
        native(receipt["native_core_admission"],program)
    require(set(output)==set(OBJECTS) and len(native_calls)==7 and len(raw_calls)==6,"observation-count")
    return output,dict(raw_intakes_checked=len(raw_calls),native_core_observations_checked=len(native_calls))


def public_summary(m,obs,admin,raw,patterns,diagnostic,counts):
    pins=admin["installation"]
    names=("worker_sha256","backend_sha256","catalog_sha256","native_helpers_sha256")
    require(all(m.hex256(pins[key]) for key in names) and m.hex256(admin["manifest_sha256"]),"pins")
    require(obs["behavior"]["checked"]==obs["behavior"]["required"]==256
            and obs["refused_by_client"]["wrong"]==CORE["wrong"]
            and obs["controls"]["emit_machine_plan"]==obs["controls"]["verify_machine_plan"]==
                obs["controls"]["shared"]=="E_HIA_SELFHOST_PROFILE"
            and obs["controls"]["public_selector"]=="E_HIA_SCHEMA"
            and obs["controls"]["unissued_backend"]=="E_HIA_PROFILE"
            and obs["stale_patch"]=="E_HIA_REJECTED","controls")
    summary=dict(schema="hia.agent.m3.json.private-observation.v2",status="VERIFIED_ON_ORIGINAL_HOST",
        policy_sha256=POLICY,client_sha256=sha(Path(__file__).read_bytes()),source=SOURCE,
        route="m3-json",profile=m.profile("m3-json"),manifest_sha256=admin["manifest_sha256"],
        installation={k:pins[k] for k in names},full_transcript_exported=False,
        transcript_sha256=sha(raw),transcript_bytes=len(raw),private_replay_matched=True,
        v1_raw_archive_would_be_blocked=blocked(raw,patterns),calls=len(json.loads(raw)),
        task_calls=obs["calls"],diagnostic=diagnostic,observations=counts,
        all_u8_inputs_checked=256,behavior_refuted_at_input=0,wrong_core_sha256=CORE["wrong"],
        wrong_candidate_emitted=False,public_selector_refused=True,unissued_backend_refused=True,
        changed_base_refused=True,machine_plan_verify_refused=True,machine_plan_emit_refused=True,
        shared_emit_refused=True,adopted=False,mcp=False,generated_object_invocations=0,
        independent_refinement_proved=False,whole_worker_selfhosted=False,performance_measured=False,
        builds={k:dict(core_sha256=CORE[k],object_sha256=row[0],object_bytes=row[1],text_bytes=row[2],
               encoding_check="proved") for k,row in OBJECTS.items()})
    safe_values(summary)
    out=(json.dumps(summary,sort_keys=True,indent=2)+"\n").encode()
    public_guard(out,patterns)
    return out


def execute(args):
    global STAGE
    os.umask(0o077)
    m=policy(args.policy)
    require(not sys.flags.optimize,"optimized-interpreter")
    root=args.checkout.resolve(strict=True)
    require(m.git_source(root)==SOURCE,"selected-source")
    Session,validate,tools=m.setup(root)
    from hepta.hia_module_compiler_v9_generation_json_producer import ModuleV9GenerationJsonSelection
    path=m.operator_manifest(args)
    output=args.out.absolute()
    require(output==output.resolve() and not output.exists() and not output.is_symlink()
        and root not in output.parents and path.parent not in output.parents,"fresh-output")
    STAGE="operator"
    installation=ModuleV9GenerationJsonSelection(path,args.manifest_sha256)
    selected=installation.identity()
    owners=selected["owner_binding"]
    require(set(owners)=={*ROLE_KEYS,"compiler_sha256"}
        and all(Path(owners[role][key]).is_absolute() for role in ROLE_KEYS
                for key in ("manifest_path","image_path")),"json-owners")
    flags=["--selfhost-module-profile",m.profile(args.route),"--selfhost-compiler-manifest",str(path),
           "--selfhost-compiler-sha256",args.manifest_sha256]
    pins=m.invoke(root,flags+["--installation-manifest"],b"")
    STAGE="capture"
    with tempfile.TemporaryDirectory(prefix="m3-private-",dir=output.parent) as private:
        state=Path(private)/"state"
        admin=dict(route=args.route,worker_profile=m.profile(args.route),manifest_sha256=args.manifest_sha256,
                   state_binding_sha256=sha(os.fsencode(state)),installation=pins,source=SOURCE)
        m.check_admin(admin)
        flags+=["--state-root",str(state),"--request-json-stdin"]
        for name in ("worker","backend","catalog"):
            flags+=["--expected-"+name+"-sha256",pins[name+"_sha256"]]
        records=[]
        def send(tool,args):
            req=m.request(admin,tool,args)
            require(len(wire(req))<=524288,"request-size")
            report=m.invoke(root,flags,wire(req)+b"\n")
            reply=m.response(admin,req,report)
            records.append(dict(request=req,report=report))
            print(len(records),tool,file=sys.stderr,flush=True)
            return reply
        def session():
            return Session(m.Client(send,validate,tools),prefix="m3-object")
        observation=gather(m,session(),admin,records)
        raw=wire(records)
        require(len(raw)<=MAX,"transcript-size")
        patterns=(str(root),private,str(path.parent),str(output),str(Path.home()),"/workspace/","/home/","/tmp/")
        STAGE="original-replay"
        repeated=replay(m,raw,admin,Session,validate,tools)
        require(wire(repeated)==wire(observation) and wire(records)==raw,"changed-observation")
        STAGE="path-check"
        assets,diagnostic=audit_pages(records,owners,patterns)
        STAGE="owner-evidence"
        objects,counts=inspect_bindings(m,records,assets,selected,observation)
        STAGE="postflight"
        require(wire(installation.identity())==wire(selected) and m.git_source(root)==SOURCE
            and m.operator_manifest(args)==path and sha(args.policy.read_bytes())==POLICY,"source-change")
        STAGE="output-check"
        summary=public_summary(m,observation,admin,raw,patterns,diagnostic,counts)
        for label,blob in objects.items():
            require(sha(blob)==OBJECTS[label][0],"final-object-pin")
            public_guard(blob,patterns)
    # Static object bytes and an allowlisted summary are the only outputs.
    # No redacted transcript, path substitution, or modified issuer digest.
    STAGE="publish"
    output.mkdir(mode=0o700)
    for label in ("original","revised"):
        with (output/(label+".o")).open("xb") as f:
            f.write(objects[label])
    with (output/"summary.json").open("xb") as f:
        f.write(summary)
    print(summary.decode(),end="")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy",type=Path,required=True)
    p.add_argument("--checkout",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--manifest-sha256",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.set_defaults(route="m3-json")
    try:
        execute(p.parse_args())
    except Exception as exc:
        tb=exc.__traceback__
        lines=[]
        while tb is not None:
            if tb.tb_frame.f_code.co_filename==__file__:
                lines.append(tb.tb_lineno)
            tb=tb.tb_next
        print(json.dumps(dict(status="HOLD",stage=STAGE,lines=lines,
            reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__)),file=sys.stderr)
        raise SystemExit(1)
