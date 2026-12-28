#!/usr/bin/env python3
"""Offline consistency checks on retained e8a14ab evidence. No remote actions."""
import json, re, sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

# SHA256 of the complete sorted, LF-joined check names for each selected route.
ROUTES = {
 "f16fcbac42c49a2890a19f1aa6f1e82962829af1789a8512a18c43816223d6c6":"assembly-v2",
 "0b947f8ed2cc09066835db4182fea90aecfe0047870c3a23743359c74d271e1b":"selfhost-slot",
 "8db3d3eeb21f42666c500e7498e9a1b217982fa8ed14b6ac8cdadd14d8d12fdc":"arm64-objects"}
SOURCES = {
 "hepta":dict(commit="8476a26e6890ff57d5525af0154adc89d94c57b6",tree="e22fa1bc816a03d817e5d3ff9d3548d7d77523dc"),
 "runtime":dict(commit="e8a14ab4177824005ae380c371920adf2b4c7f27",tree="291e9ac1aa745188cc06972ea51d9791883b4af9")}
def check(ok):
    if not ok:
        raise ValueError("inconsistent evidence at check "+str(sys._getframe(1).f_lineno))

def unique(items):
    obj=dict(items)
    check(len(items)==len(obj))
    return obj

def load(raw):
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:check(False))

def digest(x):
    if type(x)!=bytes:
        x=json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    return sha256(x).hexdigest()

def refuse(x):
    check(x["ok"] is False and x["error"]["code"]=="E_HIA_LEASE")

def cycle(s):
    m,e,a,r=[s[k] for k in ("measurements","evaluation","adoption","rollback")]
    check(e["adopted"] is False and e["outcome"]==m["outcome"] in ("improved","unchanged"))
    check(all(e[k] is True for k in ("termination_confirmed","planned_workload_complete","report_complete")))
    check(m["planned_cases"]==len(m["observations"])==256 and m["planned_workload_complete"] is True)
    check(m["metric"]=="artifact_bytes" and digest(m)==e["measurements"]["sha256"])
    check(m["universal_equivalence_or_native_refinement_proved"] is False)
    for i,row in enumerate(m["observations"]):
        check(row["index"]==i and row["arguments"]==[i] and row["function"]=="transform")
        for k in ("baseline_vm","candidate_vm","baseline_native","candidate_native"):
            y=row[k]
            check(y["status"]=="returned" and type(y["values"][0]) is int and y["values"]==[(i+7)%256])
    check(a["previous"]==dict(epoch="0",generation="0") and a["current"]==r["previous"]==dict(epoch="1",generation="1"))
    check(a["target_slot"]==r["target_slot"] and r["current"]==dict(epoch="2",generation="0"))
    check(a["future_calls_only"] is r["future_calls_only"] is True and r["past_effects_reversed"] is False)
    for k,t in (("baseline",r),("candidate",a)):
        check(t["active_artifact"]==m[k+"_artifact"]==e[k+"_artifact"]==s[k+"_build"]["native_artifact"])
    b,c=int(m["baseline_value"]),int(m["candidate_value"])
    check(b>=c>0 and (b>c)==(e["outcome"]=="improved"))
    return dict(bytes=[b,c],outputs_checked=1024,outcome=e["outcome"],rollback=r["current"])

def scene(s,calls,v2=False):
    out=cycle(s)
    check(out["outcome"]=="improved")
    counts=dict(describe=1,read=18 if v2 else 16,artifact=8,context=2,candidate=2,inspect=1,verify=3,
                emit=2,evaluate=1,adopt=2,rollback=1,slot_status=int(v2))
    check(Counter(x["tool"] for x in calls)==Counter({"hia_"+k:v for k,v in counts.items()}))
    stale=s["stale_adoption"]
    check(stale["status"]=="rejected" and stale["error"]["code"]=="E_HIA_GENERATION_STALE")
    def results(name):
        return [x["response"] for x in calls if x["tool"]=="hia_"+name]
    check(results("adopt")[1]==stale and sum(x["response"]["status"]=="completed" for x in calls)==len(calls)-1)
    for t,k in (("evaluate","evaluation"),("adopt","adoption"),("rollback","rollback")):
        check(results(t)[0]["result"]==s[k])
    if v2:
        z=s["slot_status"]
        check(z==results("slot_status")[0]["result"] and z["present"] is True and z["current"]==s["rollback"]["current"])
        check(z["active_artifact"]==s["rollback"]["active_artifact"] and s["source_format"]=="hia-asm.v2")
    return dict(out,calls=len(calls),tools=11+v2,stale="E_HIA_GENERATION_STALE")

def summarize(directory:Path)->dict:
    hashes={}
    def raw(name):
        p=directory/name
        check(p.resolve()==directory.resolve()/name and p.is_file())
        data=p.read_bytes()
        hashes[name]=digest(data)
        return data
    def read(name):
        return load(raw(name+".json"))
    d=read("report")
    check(d["schema"]=="hepta.runtime.hia-native-helper-integration.v1" and d["status"]=="PASS")
    checks=sorted(d["checks"])
    mode=ROUTES[digest("\n".join(checks).encode())]
    check(all(re.fullmatch("[a-zA-Z0-9_-]+",k) for k in checks))
    check(all(v is True for v in d["checks"].values()) and d["cleanup_errors"]==[])
    check(d["sources"]==d["sources_after"]==SOURCES and d["original_github_qualification_inherited"] is False)
    check(d["client_sha256"]=="fcabfaf3bf298b26d62c272555a0f5f7f854ee27822d6e073a64ef7058d1f725")
    check(d["private_local_ssh_fixture_sha256"]=="67aac151fcc6337766f3e52703ac49a12c700665b21a6ccf9c3725f9ebc7ede9")
    check(d["environment_profile"]=="private-local-ssh-v1" and re.fullmatch("[0-9a-f]{64}",d["runtime_binary_sha256"]))
    check(all(d["scope"][k] is False for k in ("production_deployed","whole_worker_native","net_optimization_benefit_proved","fresh_model_learning_test")))
    cl=read("private-local-ssh-cleanup")
    check(cl["errors"]==[] and cl["existing_ssh_configuration_restored_or_modified"] is False)
    check(sorted(cl["removed_private_credentials"])==["authorized_keys","client_key","host_key"])
    pins=dict(worker_sha256="f02acaf23404ca69116cec3a1570d7162e6b870d6ac356be5733d80aa31d23d8",
              catalog_sha256="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
              backend_sha256="8308a2fe5cc0641e8504f6fd0cd18ba4e0d89bef3e6a409cd9fc026cc06b2fcc",
              native_helpers_sha256=digest(raw("native-helpers.json")))
    check(d["installation"]==pins==d["native_identity_probe"]["installation"])
    check(d["native_identity_probe"]==dict(u64_max=2**64-1,u64_overflow=None,lowercase_digest=True,
                                        uppercase_digest=False,installation=pins))
    cfg=read("runtime-config")
    host=cfg["hosts"]["loopback"]
    check(host["ssh_config_file"] and host["allow_detached_fallback"] is False)
    w=cfg["hia_worker"]
    calls=d["calls"]
    events=list(map(load,raw("calls.jsonl").splitlines()))
    rows=[x for x in events if x["phase"]=="response"]
    intents=[x for x in events if x["phase"]=="intent"]
    check(len(rows)==len(intents) and not any(x["phase"]=="error" for x in events))
    def match(group,start):
        for i,x in enumerate(group,1):
            y={"phase":"intent","sequence":i,"tool":x["tool"],"arguments":x["arguments"]}
            if start:
                y["assembly_v2"]=True
            check(intents[start+i-1]==y and rows[start+i-1]==dict(y,phase="response",**x))
    match(calls,0)
    s=d["scenario"]
    result=dict(status="PASS",route=mode,sources=SOURCES,installation=pins,checks=checks,
        elapsed_ns=int(d["elapsed_ns"]),runtime_sha256=d["runtime_binary_sha256"],files=hashes,
        journal_lines=len(events),journal_calls=len(rows),sessions=len(d["transport_sessions"]),
        base=scene(s,calls),cleanup="PASS")
    l=d["lease_consumption"]
    for k,side,g in (("before","adoption","1"),("retained_after_rollback","adoption","1"),("following_generation","rollback","0")):
        t=l[k]
        check(t["generation"]==g and t["artifact"]==s[side]["active_artifact"] and t["values"]==[16])
        check(t["status"]=="returned" and t["termination_confirmed"] is True)
    check(l["released"]["released"] is True and l["released"]["generation"]=="1")
    refuse(l["released_lease_refusal"])
    x=next(x for x in calls if x["tool"]=="hia_artifact")
    o=d["original_operation"]
    check(o["idempotency_key"]=="hia-agent-"+digest(dict(tool=x["tool"],key=x["arguments"]["request_key"])))
    rr=d["retained_original_worker_report"]
    check(rr["response"]==x["response"]==d["replayed_response"] and rr["complete"] is True)
    check(all(rr[k]==w[k]==v for k,v in pins.items()) and rr["profile_sha256"]==digest(w))
    req=dict(schema="hia-agent-worker-request-v1",tool=x["tool"],arguments=x["arguments"],
             profile_sha256=digest(w),catalog_sha256=pins["catalog_sha256"])
    check(rr["request_sha256"]==digest(req))
    wrong=read("wrong-native-pin-config")
    check(wrong["hia_worker"].pop("native_helpers_sha256")=="0"*64)
    w.pop("native_helpers_sha256")
    check(wrong==cfg)
    bad=d["wrong_pin_original_failure"]
    u=bad["response"]
    check(u["error"]["retry_action"]=="observe_original")
    for k in ("response","repeat","after_restart"):
        check(bad[k]["operation"]==u["operation"] and bad[k]["status"]=="unknown")
    job=u["operation"]["job_id"]
    check(job!=o["id"] and bad["owner_output"]["job_id"]==job)
    for row,j,state,code in ((bad["owner_status"],job,"failed",2),(d["old_operation_observation"],o["id"],"succeeded",0)):
        check(row["terminal_publication_confirmed"] is True and (row["job_id"],row["state"],row["exit_code"])==(j,state,code))
    result.update(wrong_pin="unknown/failed/2",restart="succeeded/0",released="E_HIA_LEASE")
    if mode=="assembly-v2":
        v=d["assembly_v2"]
        check(v["status"]=="PASS" and len(v["restart_replays"])==2 and len(rows)==81)
        match(v["calls"],39)
        result["v2"]=scene(v["scenario"],v["calls"],True)
        for t,z in zip(("hia_candidate","hia_slot_status"),v["restart_replays"]):
            x=next(x for x in v["calls"] if x["tool"]==t)
            check(z=={k:x[k] for k in ("tool","arguments","response")})
    elif mode=="selfhost-slot":
        slot=d["native_slot_status"]
        check(slot["status"]=="PASS" and slot["restart_replay"]==slot["observations"]["held-before-rollback"]["response"])
        result["slot"]=scene(slot["original_eleven_tool_scenario"],slot["original_loop_calls"])
        refuse(slot["lease_consumption"]["released_refusal"])
        check(slot["observations"]["released"]["response"]["result"]["in_flight_leases"]==0)
        obj=d["selfhost_object"]
        obs=obj["object_consumer"]
        check(obs["status"]=="PASS" and obs["native_returncode"]==0 and obs["actual_outputs"]==list(range(256)))
        data=raw("selfhost-object.o")
        check(digest(data)==obj["object_sha256"] and data==raw("selfhost-object-consumer/cli.o"))
        result["object_bytes"]=len(data)
        for kind in ("shared","leaf"):
            key="selfhost_scalar_"+kind
            delivery,x=d[key],d[key+"_execution"]
            for name in ("evaluation_refusal","adoption_refusal"):
                check(delivery[name]["error"]["code"]=="E_HIA_EXECUTION_PROFILE")
            result[kind]=cycle(x)
            check(len(x["released"])==2 and all(z["released"] is True for z in x["released"]))
            refuse(x["released_lease_refusal"])
            for item,val,g in zip(x["lease_observations"],(6,135,7),"110",strict=True):
                z=item["observation"]
                check(z["values"]==[val] and z["generation"]==g and z["termination_confirmed"] is True)
            for prefix,row in (("selfhost-scalar-"+kind+"-",delivery),*(
                (("selfhost-execution-images/" if kind=="shared" else "selfhost-leaf-execution-")+side+"-",
                 (x["retained_images"]["images"] if kind=="shared" else x["publication"])[side])
                for side in ("baseline","candidate"))):
                for suffix,field in (("object.o","object_sha256"),("final.so","final_image_sha256")):
                    check(digest(raw(prefix+suffix))==row[field])
    else:
        sizes=[]
        groups=[("hosted_arm64_objects","hosted-arm64-"),("hosted_arm64_object_proofs","hosted-arm64-proof-")]
        for n in ("native","native_core","native_json_core"):
            groups.append((n+"_arm64_owner_objects",n.replace("_","-")+"-arm64-owner-"))
        for name,prefix in groups:
            tags=("core-","proof-") if name.startswith("native") else ("",)
            labels=[t+k for t in tags for k in ("macos","android")]
            for row,label in zip(d[name],labels,strict=True):
                scope=row["scope"]
                check(row["status"]=="PASS" and scope["target_native_calls"]==0)
                check(scope["target_hardware_observed"] is scope["target_linked_or_loaded"] is False)
                data=raw(prefix+label+"/object.o")
                check(digest(data)==row["object_sha256"] and len(data)==row["object_bytes"])
                sizes.append(len(data))
        result["check_names_sha256"]=digest("\n".join(checks).encode())
        result["checks"]=list(dict.fromkeys(re.sub("-(android|macos)_","-{android,macos}_",k) for k in checks))
        result["object_bytes"]=sizes
        result["target_native_calls"]=0
    check(result["elapsed_ns"]>0 and result["sessions"]>=4)
    result["check_count"]=len(checks)
    return result

if __name__=="__main__":
    try:
        result=summarize(Path(sys.argv[1]))
        print(json.dumps(result,sort_keys=True,separators=(",",":")))
    except Exception as e:
        tb=e.__traceback__
        while tb.tb_next and tb.tb_next.tb_frame.f_code.co_filename==__file__ and tb.tb_next.tb_frame.f_code.co_name!="check":
            tb=tb.tb_next
        print(json.dumps(dict(status="HOLD",line=tb.tb_lineno)))
        sys.exit(1)
