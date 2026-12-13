"""Bind and run one unchanged original gate in a fresh hosted source export."""
from __future__ import annotations
import hashlib,importlib.util,json,os,sys,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
_manifest_raw=(HERE/"method-manifest.json").read_bytes()
_manifest=json.loads(_manifest_raw)
_context_path=HERE/"github_typed_qualification_context_v1.py"
_context_raw=_context_path.read_bytes()
_context_pin=_manifest["methods"][_context_path.name]
if len(_context_raw)!=_context_pin["bytes"] or hashlib.sha256(_context_raw).hexdigest()!=_context_pin["sha256"]:
    raise SystemExit("exact closed context module differs")
_spec=importlib.util.spec_from_file_location("typed_hosted_closed_context",_context_path)
c=importlib.util.module_from_spec(_spec)
sys.modules[_spec.name]=c
_spec.loader.exec_module(c)

START=time.monotonic()
TASK=None
PHASE=None
DRIVER=None
PREPARED_RAW=None
RESULT={"schema":"hepta.audit.typed-hosted-phase-result.v1","status":"FAIL",
  "authoritative_only_with_successful_driver_step_and_original_owner":True}
TRANSPORT={"source32":135,"cold":210,"native6":195}
ANOMALIES=("failures","errors","skipped","expected_failures","unexpected_successes")

def raw_json(path,limit=16*1024*1024):
    data,_=c.regular(path,limit);return data,json.loads(data)
def artifact(row,limit=64*1024*1024):
    data,_=c.regular(Path(row["path"]),limit)
    c.require(len(data)==row["bytes"] and c.sha(data)==row["sha256"],"original bound artifact differs")
    return data
def original_json(row,limit=64*1024*1024):return json.loads(artifact(row,limit))
def no_anomalies(s):return all(s.get(k)==[] for k in ANOMALIES)
def current_methods(prepared,manifest):
    directory=Path(prepared["methods_directory"])
    for name,pin in manifest["methods"].items():
        data,_=c.regular(directory/name)
        c.require(c.record_bytes(data)==pin,"copied frozen method differs: "+name)
def verify_source(prepared,source_map):
    source=Path(prepared["source"])
    c.require(c.source_snapshot(source,source_map)==source_map,"full current source differs")
    c.same_raw_git(source,prepared["raw_git"])
    for name in ("python","git"):
        pin=prepared["tools"][name]
        c.require(c.binary(pin["path"])=={k:pin[k] for k in ("path","bytes","sha256")},"current Python/Git differs")
    c.require(c.regular(source/".git/HEAD")[0]==c.HEAD_TEXT.encode(),"source export HEAD is not the declared unborn identity")
    index=DRIVER/"binding-audit.index"
    c.create(index,c.regular(source/".git/index",2*1024*1024)[0])
    git=prepared["tools"]["git"]["path"]
    c.require(c.git(git,source,["write-tree"],index=index).decode().strip()==prepared["source_tree"],
      "current semantic tree differs")
    stages=c.stages(c.git(git,source,["ls-files","--stage","-z"],index=index))
    c.require(stages=={n:{"mode":r["mode"],"git_blob":r["git_blob"]} for n,r in source_map.items()},
      "complete3237 current stages differ")
    patch=c.git(git,source,["diff","--cached","--binary","--full-index",c.BASE_TREE],index=index)
    c.require(c.sha(patch)==prepared["patch_sha256"],"current exact product patch differs")
    c.same_raw_git(source,prepared["raw_git"])

def prior_driver(phase,prepared):
    path=TASK/"evidence"/("phase-"+phase)/"result.json"
    data,record=raw_json(path)
    c.require(record.get("status")=="PASS" and record.get("phase")==phase
      and record.get("prepared_sha256")==c.sha(PREPARED_RAW)
      and record.get("product")==prepared["product"] and record.get("source_unchanged") is True
      and record.get("raw_head_index_and_semantic_tree_unchanged") is True
      and record.get("methods_and_binding_unchanged") is True,"same-chain predecessor did not pass")
    c.require(not (path.parent/"failure.json").exists(),"predecessor has a late or other failure")
    capture=original_json(record["transport_capture"])
    request=original_json(record["transport_request"])
    c.require(c.accepted_capture(capture,TRANSPORT[phase],record["transport_request"],phase)
      and capture["stdout"]==record["step_entry_stdout"] and capture["stderr"]==record["step_entry_stderr"]
      and request["schema"]=="hepta.audit.typed-hosted-entry-capture-request.v1"
      and request["phase"]==phase and request["cwd"]==prepared["source"]
      and request["capture_watchdog_seconds"]==TRANSPORT[phase] and request["capture_cleanup_seconds"]==3
      and request["binding"]==record["binding"] and request["prepared_sha256"]==c.sha(PREPARED_RAW)
      and request["original_limits"]==c.LIMITS and record["transport_elapsed_seconds"]<=TRANSPORT[phase],
      "predecessor entry capture did not complete")
    for row in record["original_artifacts"].values():artifact(row)
    return record,c.art(path)

def binding(prepared,source_map,manifest):
    root=Path(prepared["source"]);methods=Path(prepared["methods_directory"])
    qualifiers=TASK/"qualifications";output=qualifiers/(PHASE+"-attempt01")
    B={"schema":"hepta.audit.typed-scalar-module-integration."+PHASE+"-binding.v1","status":"PREEXECUTION",
      "source":str(root),"source_tree":prepared["source_tree"],"published_base":c.BASE,"base_tree":c.BASE_TREE,
      "source_files":3237,"source_bytes":prepared["source_bytes"],"source_manifest":prepared["source_manifest"],
      "source_physical_modes":prepared["source_physical_modes"],
      "raw_git":{k:{n:row[n] for n in ("bytes","sha256")} for k,row in prepared["raw_git"].items()},
      "patch_sha256":prepared["patch_sha256"],"git":prepared["tools"]["git"]["path"],
      "git_sha256":prepared["tools"]["git"]["sha256"],"python":sys.executable,
      "python_executable_sha256":prepared["tools"]["python"]["sha256"],
      "owner_sha256":source_map["tools/hia_selfhost_process_owner.py"]["sha256"],
      "expected_source_closure":1040,"qualification_seconds":120 if PHASE=="source32" else 180,
      "cleanup_seconds":3,"output":str(output),
      "metadata_freeze":prepared["original_metadata"]["candidate-freeze.json"],
      "reviewed_method_manifest":prepared["method_manifest"],
      "deferred_source_qualification":prepared["deferred_source_qualification"],
      "core_source_qualification":prepared["core_source_qualification"],
      "actual_commit_materialized":False,"source_export_required":True,
      "publication_scope":"published Typed source bytes; independently copied source-export with honest unborn HEAD",
      "published_candidate_commit":prepared["product"]["commit"],
      "published_candidate_tree":prepared["product"]["tree"],
      "hosted_prepared_sha256":c.sha(PREPARED_RAW),"execution_environment":prepared["environment"],
      "new_host_binding_not_private_ai395_identity":True}
    rows={r["selector"]:r for r in prepared["actual_loader"]}
    if PHASE=="source32":
        names=list(c.GATES[:2])
        B.update(test_count=32,selectors=[rows[s] for s,count in c.SOURCE_SPECS],workload=str(methods/names[0]))
    elif PHASE=="cold":
        names=[c.GATES[2]]
        prior,reference=prior_driver("source32",prepared)
        prior_dir=qualifiers/"source32-attempt01"
        q=original_json(prior["original_artifacts"]["summary"])
        owned=original_json(prior["original_artifacts"]["owned"])
        c.require(q["status"]=="passed" and q["tests_run"]==32 and q["tree"]==prepared["source_tree"]
          and no_anomalies(q) and c.accepted_owner(owned,120),"exact original Source32 prerequisite not satisfied")
        B.update(observer=str(methods/names[0]),
          source_predecessor=c.art(prior_dir/"qualification-summary.json"),
          source_predecessor_owner=c.art(prior_dir/"owned-result.json"),
          hosted_predecessor=reference,replay_sha256=source_map["tools/replay_hia_selfhost_cold.py"]["sha256"],
          qualifier_sha256=source_map["tools/qualify_hia_selfhost.py"]["sha256"])
    else:
        prior,reference=prior_driver("cold",prepared)
        cold_dir=qualifiers/"cold-attempt01";observation=original_json(prior["original_artifacts"]["summary"])
        c.require(observation["status"]=="passed" and observation["formal_outcome"]=="PASS"
          and observation["source_tree"]==prepared["source_tree"] and observation["outer_checks"]==11
          and observation["nested_checks"]==5049 and observation["phase_count"]==38
          and observation["source_closure_files"]==1040,"same-source fresh original cold prerequisite differs")
        cold_ref=observation["cold_report"];nested_ref=observation["nested_report"]
        c.require(Path(cold_ref["path"])==cold_dir/"hia-cold.json"
          and Path(nested_ref["path"])==cold_dir/"hia-cold.cold/qualification.json","current chain cold paths differ")
        cold=original_json(cold_ref);nested=original_json(nested_ref)
        c.require(cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and c.accepted_owner(cold["process_owner"],180)
          and nested["status"]=="SELF_HOSTED_FIXED_CORE_PASS" and nested["checkout"]["kind"]=="source_export",
          "current cold raw reports differ")
        compilers=[x for x in observation["retained_generation_files"] if x["label"]=="B3"]
        c.require(len(compilers)==1,"one actual current B3 required")
        compiler={k:compilers[0][k] for k in ("path","bytes","sha256")}
        c.require(Path(compiler["path"]).is_relative_to(cold_dir),"B3 is outside this fresh cold")
        artifact(compiler)
        names=list(c.GATES[3:])
        B.update(cold=cold_ref,nested=nested_ref,compiler=compiler,
          cold_observation=c.art(cold_dir/"summary.json"),hosted_predecessor=reference,
          test_count=6,command_seconds=150,selectors=[rows[c.NATIVE_SPEC[0]]],
          workload=str(methods/names[0]),child=str(methods/names[2]),
          scope="FINITE_TYPED_SCALAR_MODULE_ABI_CONTROLS",general_module_ABI_qualified=False)
    B["methods"]=[{"path":str(methods/name),"bytes":manifest["methods"][name]["bytes"],
      "sha256":manifest["methods"][name]["sha256"]} for name in names]
    path=methods/(PHASE+"-binding-v1.json")
    c.require(not path.exists() and not output.exists(),"original phase has already been bound or attempted")
    raw=c.wire(B);c.create(path,raw)
    entry=names[1] if PHASE in ("source32","native6") else names[0]
    return B,path,raw,[sys.executable,"-I","-B",str(methods/entry),str(path),c.sha(raw)]

def accepted_original(B,prepared):
    out=Path(B["output"]);refs={}
    def read(name,key,limit=16*1024*1024):
        path=out/name;raw,value=raw_json(path,limit);refs[key]=c.art(path,limit);return value
    if PHASE in ("source32","native6"):
        q=read("qualification-summary.json","summary")
        owner=read("owned-result.json","owned")
        launch=read("launcher-summary.json","launcher")
        count=32 if PHASE=="source32" else 6
        seconds=120 if PHASE=="source32" else 180
        expected=[test_id for row in B["selectors"] for test_id in row["test_ids"]]
        c.require(q["status"]==launch["status"]=="passed" and q["tests_run"]==count
          and q["test_ids"]==expected and no_anomalies(q)
          and q["tree" if PHASE=="source32" else "source_tree"]==prepared["source_tree"]
          and q["binding_sha256"]==c.sha(c.regular(Path(B["_binding_path"]))[0])
          and q["source_unchanged"] is True and q["raw_head_index_and_semantic_tree_unchanged"] is True
          and c.accepted_owner(owner,seconds),"original exact gate lifecycle/checks failed")
        c.require(launch["summary_sha256"]==refs["summary"]["sha256"]
          and launch["owned_result_sha256"]==refs["owned"]["sha256"]
          and launch["qualification_seconds"]==seconds and launch["cleanup_seconds"]==3
          and launch["source_manifest_sha256"]==prepared["source_manifest"]["sha256"],
          "original launcher/owner/summary binding differs")
        if PHASE=="native6":
            c.require(q["cold_inputs_unchanged"] is True and launch["cold_report_sha256"]==B["cold"]["sha256"],
              "current fresh compiler/cold inputs changed")
            for key in ("cold","nested","compiler","cold_observation"):artifact(B[key])
            refs["test_result"]=c.art(out/"native-test-result.json")
            refs["native_stdout"]=c.art(out/"native-controls.stdout")
            refs["native_stderr"]=c.art(out/"native-controls.stderr")
            refs["selection"]=q["selection_json"];artifact(refs["selection"])
            refs["retained_fixtures"]=q["retained_fixture_manifest"];artifact(refs["retained_fixtures"])
        refs["workload_stdout"]=c.art(out/"workload.stdout")
        refs["workload_stderr"]=c.art(out/"workload.stderr")
        refs["process_owner"]=c.art(out/"process-owner.json")
        refs["process_owner_request"]=c.art(out/"process-owner.json.request.json")
        return refs,{"tests_run":count,"test_ids":expected,"zero_anomalies":True,
          "qualification_seconds":seconds,"cleanup_seconds":3}
    q=read("summary.json","summary")
    c.require(q["status"]=="passed" and q["formal_outcome"]=="PASS"
      and q["source_tree"]==prepared["source_tree"] and q["source_unchanged"] is True
      and q["raw_head_index_and_semantic_tree_unchanged"] is True
      and q["outer_checks"]==11 and q["nested_checks"]==5049 and q["phase_count"]==38
      and q["source_closure_files"]==1040 and c.accepted_owner(q["owner"],180),
      "original formal cold lifecycle did not pass")
    outer=original_json(q["cold_report"]);nested=original_json(q["nested_report"])
    contract_raw=c.regular(Path(prepared["source"])/"docs/HIA_SELFHOST_CORE_SUPPORT.json")[0]
    closure={**json.loads(contract_raw)["source_identity"]["files"],
      "docs/HIA_SELFHOST_CORE_SUPPORT.json":c.sha(contract_raw)}
    c.require(outer["status"]=="COLD_SELFHOST_REPLAY_PASS"
      and outer["process_owner"]==q["owner"] and outer["source_manifest"]==closure
      and outer["qualification_wall_limit_seconds"]==180 and outer["cleanup_wall_limit_seconds"]==3
      and len(outer["checks"])==11 and all(v is True for v in outer["checks"].values())
      and nested["status"]=="SELF_HOSTED_FIXED_CORE_PASS" and nested["source_manifest"]==closure
      and nested["checkout"]["kind"]=="source_export" and len(nested["checks"])==5049
      and all(v is True for v in nested["checks"].values()),"complete cold raw report checks differ")
    c.require(len(closure)==1040 and outer["nested_report_sha256"]==q["nested_report"]["sha256"]
      and outer["nested_report"]==q["nested_report"]["path"],"full nested original identity differs")
    phases=original_json(q["phase_index"])
    c.require(len(phases["phases"])==38 and phases["completed"]==38 and phases["exceptions"]==0
      and all(r["state"]=="completed" and r["report_status"]=="PASS" for r in phases["phases"]),
      "all38 original phases required")
    bh=q["generation_sha256"];mh=q["modified_generation_sha256"]
    c.require(len(bh)==len(mh)==3 and bh[0]==bh[1]==bh[2]
      and mh[0]!=mh[1] and mh[1]==mh[2] and mh[2]!=bh[2],"original fixed point/control differs")
    for r in q["retained_generation_files"]:artifact(r)
    refs.update(outer=q["cold_report"],nested=q["nested_report"],phases=q["phase_index"])
    refs["generation_files"]=c.art(out/"generation-files.json")
    refs["cli_stdout"]=c.art(out/"cli.stdout");refs["cli_stderr"]=c.art(out/"cli.stderr")
    return refs,{"outer_checks":11,"nested_checks":5049,"phases":38,"closure_files":1040,
      "qualification_seconds":180,"cleanup_seconds":3,"capture_watchdog_seconds":195,
      "generation_sha256":bh,"modified_generation_sha256":mh}

def main():
    global TASK,PHASE,DRIVER,PREPARED_RAW
    c.reset_clock(60)
    c.require(len(sys.argv)==3 and sys.argv[1] in TRANSPORT and c.hex_value(sys.argv[2],64),
      "one closed phase and original prepared SHA required")
    PHASE=sys.argv[1];plan_raw,p=c.plan(HERE);environment=c.environment();manifest_raw,manifest=c.methods(HERE)
    TASK=c.task_path();c.ordinary_dir(TASK)
    PREPARED_RAW,prepared=raw_json(TASK/"evidence/prepared-source.json")
    c.require(c.sha(PREPARED_RAW)==sys.argv[2] and prepared["status"]=="PREPARED"
      and prepared["scope"]=="FRESH_HOST_BINDING_NOT_QUALIFICATION" and prepared["product"]==p["product"]
      and prepared["environment"]==environment and prepared["source_tree"]==p["product"]["tree"]
      and prepared["source_files"]==3237 and prepared["source_bytes"]==p["product"]["source_bytes"]
      and prepared["source_physical_modes"]=={"100644":0o600,"100755":0o700}
      and prepared["source_head_raw"]==c.HEAD_TEXT and prepared["expected_source_closure"]==1040,
      "actual new host binding differs")
    c.require(not (TASK/"evidence/preparation/failure.json").exists(),"host preparation did not finish")
    prep=raw_json(TASK/"evidence/preparation/summary.json")[1]
    c.require(prep["status"]=="PREPARED" and prep["prepared"]==c.art(TASK/"evidence/prepared-source.json"),
      "original preparation summary does not bind this source")
    c.require(artifact(prepared["plan"])==plan_raw and artifact(prepared["method_manifest"])==manifest_raw,
      "current and frozen hosted inputs differ")
    source_map=original_json(prepared["source_manifest"])
    c.require(len(source_map)==3237 and sum(r["size"] for r in source_map.values())==prepared["source_bytes"],
      "complete source map denominator differs")
    for row in prepared["original_metadata"].values():artifact(row)
    artifact(prepared["original_metadata_bundle"])
    c.require(prepared["core_source_qualification"]["result"]=="PENDING"
      and prepared["core_source_qualification"]["accepted_as_pass"] is False,"deferred Core status changed")
    DRIVER=c.mkdir(TASK/"evidence"/("phase-"+PHASE));c.OUT=DRIVER
    current_methods(prepared,manifest);verify_source(prepared,source_map)
    B,binding_path,binding_raw,argv=binding(prepared,source_map,manifest)
    transport_request={"schema":"hepta.audit.typed-hosted-entry-capture-request.v1",
      "phase":PHASE,"command":argv,"cwd":prepared["source"],
      "capture_watchdog_seconds":TRANSPORT[PHASE],"capture_cleanup_seconds":3,
      "scope":"outer entry capture only; not an official process owner or descendant containment claim",
      "original_limits":c.LIMITS,"binding":c.art(binding_path),"prepared_sha256":c.sha(PREPARED_RAW)}
    c.create(DRIVER/"dispatch.json",c.wire(transport_request))
    owner_path=Path(prepared["source"])/"tools/hia_selfhost_process_owner.py"
    c.require(c.sha(c.regular(owner_path)[0])==B["owner_sha256"],"official owner changed before entry")
    c.mkdir(DRIVER/"transport-tmp")
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TMPDIR=str(DRIVER/"transport-tmp"))
    c.remaining();dispatch_start=time.monotonic()
    request_ref=c.art(DRIVER/"dispatch.json")
    captured=c.capture_entry(argv,cwd=Path(prepared["source"]),env=env,directory=DRIVER,
      request=request_ref,phase=PHASE,seconds=TRANSPORT[PHASE])
    c.create(DRIVER/"transport-capture.json",c.wire(captured))
    RESULT.update(phase=PHASE,product=prepared["product"],prepared_sha256=c.sha(PREPARED_RAW),
      binding=c.art(binding_path),transport_capture=c.art(DRIVER/"transport-capture.json"),
      transport_request=request_ref,transport_elapsed_seconds=time.monotonic()-dispatch_start,
      transport_is_not_the_formal_gate=True,original_limits=c.LIMITS,
      step_entry_stdout=c.art(DRIVER/"entry.stdout"),step_entry_stderr=c.art(DRIVER/"entry.stderr"))
    c.require(c.accepted_capture(captured,TRANSPORT[PHASE],request_ref,PHASE)
      and captured["stdout"]==RESULT["step_entry_stdout"] and captured["stderr"]==RESULT["step_entry_stderr"]
      and time.monotonic()-dispatch_start<=TRANSPORT[PHASE],
      "outer hosted entry capture did not finish successfully; no formal result inferred")
    c.reset_clock(60)
    c.require(c.regular(binding_path)[0]==binding_raw,"frozen original binding changed")
    B["_binding_path"]=str(binding_path)
    refs,gate=accepted_original(B,prepared)
    c.require(c.source_snapshot(Path(prepared["source"]),source_map)==source_map,"source changed after original phase")
    c.same_raw_git(Path(prepared["source"]),prepared["raw_git"])
    current_methods(prepared,manifest);c.methods(HERE)
    c.require(c.regular(HERE/"qualification-plan.json")[0]==plan_raw
      and c.regular(TASK/"evidence/prepared-source.json")[0]==PREPARED_RAW,"host bindings changed")
    for key in ("python","git"):
        pin=prepared["tools"][key]
        c.require(c.binary(pin["path"])=={k:pin[k] for k in ("path","bytes","sha256")},"tools changed after phase")
    RESULT.update(status="PASS",original_artifacts=refs,gate=gate,
      source_unchanged=True,raw_head_index_and_semantic_tree_unchanged=True,
      methods_and_binding_unchanged=True,core_source_qualification=prepared["core_source_qualification"],
      source_head_kind="unborn_source_export",actual_published_product=prepared["product"]["commit"],
      source_bytes_authority="exact full3237 manifest and complete semantic tree",
      fresh_current_cold_only=True,general_module_ABI_qualified=False,seconds=time.monotonic()-START)
    c.remaining();c.create(DRIVER/"result.json",c.wire(RESULT))
    print(json.dumps({k:RESULT[k] for k in ("status","phase","gate","seconds")},sort_keys=True),flush=True)
    c.remaining();return 0

if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as e:
        failure={"schema":"hepta.audit.typed-hosted-phase-failure.v1","status":"FAIL","phase":PHASE,
          "error_type":type(e).__name__,"error":str(e),"traceback":traceback.format_exc(),
          "seconds":time.monotonic()-START,"original_report_is_not_relabelled":True,
          "commands":c.COMMANDS,"result_before_failure":RESULT}
        if DRIVER is not None and DRIVER.is_dir() and not (DRIVER/"failure.json").exists():
            c.create(DRIVER/"failure.json",c.wire(failure))
        print(json.dumps(failure,sort_keys=True),flush=True)
    raise SystemExit(code)
