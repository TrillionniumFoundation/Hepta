"""Run one closed new-qualification phase, with separate capture and formal ownership."""
from __future__ import annotations
import hashlib,importlib.util,json,os,sys,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
_manifest_raw=(HERE/"method-manifest.json").read_bytes()
_manifest=json.loads(_manifest_raw)
_context_path=HERE/"github_unified65_qualification_context_v1.py"
_context_raw=_context_path.read_bytes()
_context_pin=_manifest["methods"][_context_path.name]
if len(_context_raw)!=_context_pin["bytes"] or hashlib.sha256(_context_raw).hexdigest()!=_context_pin["sha256"]:
    raise SystemExit("exact closed qualification context differs")
_spec=importlib.util.spec_from_file_location("unified65_hosted_closed_context",_context_path)
c=importlib.util.module_from_spec(_spec);sys.modules[_spec.name]=c;_spec.loader.exec_module(c)

START=time.monotonic()
TASK=None
PHASE=None
DRIVER=None
INITIAL_RAW=None
INITIAL=None
PREPARED_RAW=None
RESULT={"schema":"hepta.audit.unified65-phase-result.v1","status":"FAIL",
  "authoritative_only_with_successful_driver_step_and_original_owner":True}
ANOMALIES=("failures","errors","skipped","expected_failures","unexpected_successes")

def raw_json(path,limit=16*1024*1024):
    data,_=c.regular(path,limit);return data,json.loads(data)
def artifact(row,limit=64*1024*1024):
    data,_=c.regular(Path(row["path"]),limit)
    c.require(len(data)==row["bytes"] and c.sha(data)==row["sha256"],"original artifact identity differs")
    return data
def original_json(row,limit=64*1024*1024):return json.loads(artifact(row,limit))
def no_anomalies(value):return all(value.get(k)==[] for k in ANOMALIES)
def current_methods(manifest):
    for name,pin in manifest["methods"].items():
        c.require(c.record_bytes(c.regular(TASK/"methods"/name)[0])==pin,"copied method changed: "+name)
def tools_unchanged(binding):
    for key in ("python","git"):
        pin=binding["tools"][key]
        c.require(c.binary(pin["path"])=={k:pin[k] for k in ("path","bytes","sha256")},"actual Python/Git changed")

def load_initial(plan_raw,p,manifest_raw,environment):
    raw,value=raw_json(TASK/"evidence/initial-source.json")
    c.require(value["schema"]=="hepta.audit.unified65-initial-source-binding.v1"
      and value["status"]=="OBSERVED" and value["task"]==str(TASK)
      and value["author"]==p["author"] and value["subject"]==p["subject"]
      and value["environment"]==environment and value["source_product_commit"] is None,
      "original new-host binding differs")
    c.require(not (TASK/"evidence/preparation/failure.json").exists(),"bootstrap failed, including after its result")
    bootstrap=raw_json(TASK/"evidence/preparation/summary.json")[1]
    c.require(bootstrap["status"]=="OBSERVED" and bootstrap["initial"]==c.art(TASK/"evidence/initial-source.json")
      and bootstrap["qualification_pass"] is False,"bootstrap observation not bound")
    c.require(artifact(value["plan"])==plan_raw and artifact(value["method_manifest"])==manifest_raw,
      "sealed bootstrap inputs changed")
    c.require(Path(value["source"])==Path(os.environ["GITHUB_WORKSPACE"])/"source-author",
      "actual author checkout path differs")
    return raw,value

def load_prepared(p):
    raw,value=raw_json(TASK/"evidence/prepared-source.json")
    c.require(value["schema"]=="hepta.audit.unified65-materialized-source.v1"
      and value["status"]=="PREPARED" and value["scope"]=="BYTE_EXACT_SOURCE_READY_FOR_NEW_QUALIFICATION"
      and value["task"]==str(TASK) and Path(value["source"])==TASK/"Hepta-qualification-source"
      and value["subject"]==p["subject"] and value["source_tree"]==c.SUBJECT_TREE
      and value["source_files"]==3284 and value["source_bytes"]==86819881
      and value["source_manifest"]==INITIAL["source_manifest"]
      and value["source_physical_modes"]=={"100644":0o600,"100755":0o700}
      and value["source_head_raw"]==c.HEAD_TEXT and value["source_head_kind"]=="unborn_source_export"
      and value["actual_product_commit"] is None and value["source_author_checkout"]==p["author"]
      and value["published_base"]==c.AUTHOR_COMMIT and value["base_tree"]==c.AUTHOR_TREE
      and value["expected_source_closure"]==1087 and value["source_selectors"]==p["source_selectors"]
      and value["environment"]==INITIAL["environment"] and value["tools"]==INITIAL["tools"]
      and value["plan"]==INITIAL["plan"] and value["method_manifest"]==INITIAL["method_manifest"]
      and value["original_metadata"]==p["original_metadata"]
      and value["metadata_qualification_inherited"] is False and value["formal_exact_HEAD_still_pending"] is True,
      "actual byte-exact source preparation differs")
    return raw,value

def verify_donor(before):
    source=Path(INITIAL["source"])
    c.require(c.source_snapshot(source,before)==before,"complete actual33bc donor changed")
    c.require(c.regular(source/".git/HEAD")[0]==artifact(INITIAL["donor_head"])
      and c.regular(source/".git/index",2*1024*1024)[0]==artifact(INITIAL["donor_index"]),
      "read-only donor raw HEAD/index changed")
    tools_unchanged(INITIAL)

def verify_source(prepared,source_map,check_semantic=True):
    source=Path(prepared["source"])
    c.require(c.source_snapshot(source,source_map)==source_map,"complete3284 source changed")
    c.same_raw_git(source,prepared["raw_git"])
    c.require(c.regular(source/".git/HEAD")[0]==c.HEAD_TEXT.encode(),"source export has a different honest HEAD")
    tools_unchanged(prepared)
    if check_semantic:
        index=DRIVER/"binding-audit.index";c.create(index,c.regular(source/".git/index",2*1024*1024)[0])
        git=prepared["tools"]["git"]["path"]
        c.require(c.git(git,source,["write-tree"],index=index).decode().strip()==c.SUBJECT_TREE,
          "current semantic source tree differs")
        c.require(c.stages(c.git(git,source,["ls-files","--stage","-z"],index=index))==c.complete_stage_map(source_map),
          "complete deterministic stage map differs")
        patch=c.git(git,source,["diff","--cached","--binary","--full-index",c.AUTHOR_TREE],index=index)
        c.require(c.sha(patch)==prepared["patch_sha256"],"actual generated-source patch differs")
        c.same_raw_git(source,prepared["raw_git"])

def closed_environment():
    return {"PATH":"/usr/bin:/bin","HOME":str(TASK/"home"),"LANG":"C.UTF-8",
      "LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1",
      "CLANG":"/usr/bin/clang-20","HEPTA_CLANG":"/usr/bin/clang-20"}

def owner_originals(out,owner,seconds,command,cwd,environment,implementation_sha):
    request_path=out/"process-owner.json.request.json";receipt_path=out/"process-owner.json"
    raw_request,request=raw_json(request_path,262144)
    raw_receipt,receipt=raw_json(receipt_path,4*1024*1024)
    c.require(c.accepted_owner(owner,seconds)
      and owner=={**receipt,"supervisor_returncode":0,"receipt_sha256":c.sha(raw_receipt)}
      and receipt["schema"]=="hepta.hia.selfhost-process-owner.v1"
      and receipt["request_sha256"]==c.sha(raw_request)
      and receipt["implementation_sha256"]==implementation_sha,
      "formal owner/actual raw receipt link differs")
    c.require(request["schema"]==receipt["schema"] and request["implementation_sha256"]==implementation_sha
      and request["command"]==command and request["cwd"]==str(cwd) and request["env"]==environment
      and request["qualification_seconds"]==seconds and request["cleanup_seconds"]==3
      and type(request["started_ns"]) is int and type(request["deadline_ns"]) is int
      and request["deadline_ns"]-request["started_ns"]==seconds*1000000000
      and request["stdout_path"]==str(out/"workload.stdout")
      and request["stderr_path"]==str(out/"workload.stderr")
      and request["receipt_path"]==str(receipt_path),
      "formal request command/environment/deadline/output differs")
    return {"process_owner":c.art(receipt_path),"process_owner_request":c.art(request_path),
      "workload_stdout":c.art(out/"workload.stdout"),"workload_stderr":c.art(out/"workload.stderr")}

def accepted_original(B,prepared,binding_ref):
    phase=B["phase"];out=Path(B["output"]);refs={}
    c.require(out==TASK/"qualifications"/(phase+"-attempt01"),"phase output path differs")
    def read(name,key,limit=16*1024*1024):
        raw,value=raw_json(out/name,limit);refs[key]={"path":str(out/name),"bytes":len(raw),"sha256":c.sha(raw)}
        return value
    if phase!="cold":
        q=read("qualification-summary.json","summary")
        owner=read("owned-result.json","owned");launch=read("launcher-summary.json","launcher")
        seconds=120 if phase=="source95" else 180
        c.require(q["status"]==launch["status"]=="passed" and q["binding_sha256"]==binding_ref["sha256"]
          and launch["summary_sha256"]==refs["summary"]["sha256"]
          and launch["owned_result_sha256"]==refs["owned"]["sha256"]
          and launch["qualification_seconds"]==seconds and launch["cleanup_seconds"]==3,
          "original summary/launcher/owner binding differs")
        command=[B["python"],"-I","-B",B["workload"],binding_ref["path"],binding_ref["sha256"]]
        env=dict(B["expected_environment"],PYTHONDONTWRITEBYTECODE="1",TMPDIR=str(out/"tmp"))
        refs.update(owner_originals(out,owner,seconds,command,B["source"],env,B["owner_sha256"]))
        c.require(artifact(c.art(out/"binding-original.json"))==artifact(binding_ref),"launcher binding raw changed")
        if phase=="materialize":
            prepared_raw=artifact(q["prepared_source"])
            c.require(q["schema"]=="hepta.audit.unified65-materialization.v1"
              and q["subject_tree"]==c.SUBJECT_TREE and q["generation_commands"]==9 and q["generation_rounds"]==1
              and q["donor_unchanged"] is True and q["materialized_source_unchanged"] is True
              and q["source_files"]==3284 and q["source_bytes"]==86819881 and q["qualification_pass"] is False
              and q["actual_product_commit"] is None and q["deterministic_index"] is True
              and q["derived"]==B["generated"] and q["source_manifest"]==B["source_manifest"]
              and q["prepared_source"]["path"]==str(out/"prepared-source.json")
              and prepared_raw==c.wire(prepared),"original exact materialization did not pass")
            generated=q["original_generations"]
            c.require(len(generated)==9 and len(prepared["generation_commands"])==9
              and generated==prepared["generation_commands"],"nine original generator commands differ")
            for index,(row,args) in enumerate(zip(generated,B["generation_arguments"])):
                command=row["original_command"]
                c.require(row["position"]==index and row["argv"]==[B["python"],*args]
                  and command["argv"]==row["argv"] and command["returncode"]==0
                  and command["timed_out"] is False and 0<command["timeout_seconds"]<=30,
                  "actual official generator command did not finish inside its original cap")
                artifact(command["stdout"]);artifact(command["stderr"])
            refs["prepared_source"]=q["prepared_source"]
            refs["generated_patch"]=c.art(out/"candidate-generated.patch")
            refs["closure"]=c.art(out/"actual-closure.json")
            return refs,{"scope":"MATERIALIZATION_ONLY","generation_commands":9,
              "generation_rounds":1,"qualification_seconds":180,"cleanup_seconds":3,
              "source_tests_executed":0,"cold_executed":False,"qualification_pass":False}
        c.require(q["tree"]==c.SUBJECT_TREE and q["source_unchanged"] is True
          and q["raw_head_index_and_semantic_tree_unchanged"] is True,"original source identity changed")
        if phase=="source95":
            expected=[name for row in B["selectors"] for name in row["test_ids"]]
            c.require(q["schema"]=="hepta.audit.unified65-source-controls.v1"
              and B["selectors"]==prepared["source_selectors"] and q["tests_run"]==95
              and q["expected_tests"]==95 and q["test_ids"]==expected and len(set(expected))==95
              and no_anomalies(q) and launch["test_count"]==95
              and launch["source_manifest_sha256"]==B["source_manifest"]["sha256"],
              "exact14 classes/95 Source tests did not pass without anomalies")
            refs["selected_ids"]=c.art(out/"selected-source-test-ids.json")
            return refs,{"scope":"SOURCE95","tests_run":95,"test_ids":expected,"zero_anomalies":True,
              "qualification_seconds":120,"cleanup_seconds":3,"module_native_tests_executed":0,"solver_executed":False}
        c.require(phase=="core" and q["schema"]=="hepta.audit.unified65-complete-core-controls.v1"
          and q["full_core_command_exit"]==0 and q["full_core_command_timed_out"] is False
          and q["full_core_result"]["schema"]=="hepta.hia.core-only-source-check.v1"
          and q["full_core_result"]["status"]=="PASS"
          and q["full_core_result"]["whole_native_delivery_qualified"] is False,
          "actual original complete Core command did not pass")
        raw_core=c.regular(out/"core.stdout")[0]
        c.require(json.loads(raw_core)==q["full_core_result"] and c.sha(raw_core)==q["full_core_stdout_sha256"]
          and c.sha(c.regular(out/"core.stderr")[0])==q["full_core_stderr_sha256"],
          "complete Core raw stdout/stderr differs")
        cmd=read("core-command.json","core_command")
        c.require(cmd["argv"]==[B["python"],"-B",str(Path(B["source"])/"tools/check_hia_core_only.py")]
          and cmd["cwd"]==B["source"] and cmd["new_owner_seconds"]==180 and cmd["cleanup_seconds"]==3
          and cmd["timeout_source"]=="remaining original owner deadline" and 0<cmd["child_timeout_seconds"]<=180,
          "new complete Core owner/command differs")
        refs["core_stdout"]=c.art(out/"core.stdout");refs["core_stderr"]=c.art(out/"core.stderr")
        return refs,{"scope":"COMPLETE_CORE_SOURCE_CHECK","result":q["full_core_result"],
          "new_outer_qualification_seconds":180,"cleanup_seconds":3,
          "original_metadata_30_seconds_not_inherited":True,"native_delivery_qualified":False}
    q=read("summary.json","summary")
    c.require(q["schema"]=="hepta.audit.unified65-matching-cold-observation.v1" and q["status"]=="passed"
      and q["formal_outcome"]=="PASS" and q["binding_sha256"]==binding_ref["sha256"]
      and q["source_tree"]==c.SUBJECT_TREE and q["source_unchanged"] is True
      and q["raw_head_index_and_semantic_tree_unchanged"] is True
      and q["outer_checks"]==11 and q["nested_checks"]==5049 and q["phase_count"]==38
      and q["source_closure_files"]==1087 and c.accepted_owner(q["owner"],180),"original fresh cold did not pass")
    c.require(Path(q["cold_report"]["path"])==out/"hia-cold.json"
      and Path(q["nested_report"]["path"])==out/"hia-cold.cold/qualification.json",
      "cold reports are not this fresh chain's originals")
    outer=original_json(q["cold_report"]);nested=original_json(q["nested_report"])
    contract_raw=c.regular(Path(B["source"])/"docs/HIA_SELFHOST_CORE_SUPPORT.json")[0]
    closure={**json.loads(contract_raw)["source_identity"]["files"],
      "docs/HIA_SELFHOST_CORE_SUPPORT.json":c.sha(contract_raw)}
    c.require(len(closure)==1087 and outer["process_owner"]==q["owner"]
      and outer["status"]=="COLD_SELFHOST_REPLAY_PASS" and outer["source_manifest"]==closure
      and outer["qualification_wall_limit_seconds"]==180 and outer["cleanup_wall_limit_seconds"]==3
      and len(outer["checks"])==11 and all(v is True for v in outer["checks"].values())
      and outer["nested_report_sha256"]==q["nested_report"]["sha256"]
      and outer["nested_report"]==q["nested_report"]["path"]
      and nested["status"]=="SELF_HOSTED_FIXED_CORE_PASS" and nested["source_manifest"]==closure
      and nested["checkout"]["kind"]=="source_export" and len(nested["checks"])==5049
      and all(v is True for v in nested["checks"].values()),"complete raw cold/nested report differs")
    phases=original_json(q["phase_index"])
    c.require(Path(q["phase_index"]["path"])==out/"hia-cold.cold/qualification.evidence/phase-index.json"
      and len(phases["phases"])==38 and phases["completed"]==38 and phases["exceptions"]==0
      and all(r["state"]=="completed" and r["report_status"]=="PASS" for r in phases["phases"]),
      "all38 original cold phases required")
    bh=q["generation_sha256"];mh=q["modified_generation_sha256"]
    c.require(len(bh)==len(mh)==3 and bh[0]==bh[1]==bh[2] and mh[0]!=mh[1]
      and mh[1]==mh[2] and mh[2]!=bh[2],"actual cold fixed point/control differs")
    expected_generations=[]
    for prefix,rows in (("B",nested["generations"]),("M",nested["modified_generations"])):
        for index,row in enumerate(rows,1):
            path=Path(row["produced_image"]);c.require(path.is_relative_to(out/"hia-cold.cold"),"generation escaped fresh cold")
            raw=c.regular(path,64*1024*1024)[0];c.require(c.sha(raw)==row["produced_sha256"],"actual generation bytes changed")
            expected_generations.append({"label":prefix+str(index),"path":str(path),"bytes":len(raw),"sha256":c.sha(raw)})
    c.require(q["retained_generation_files"]==expected_generations
      and raw_json(out/"generation-files.json")[1]==expected_generations,"six actual original images differ")
    owner_dir=out/"hia-cold.cold"
    request_raw,request=raw_json(owner_dir/"process-owner.json.request.json",262144)
    receipt_raw,receipt=raw_json(owner_dir/"process-owner.json",4*1024*1024)
    expected_command=[B["python"],"-I","-S","-B",str(owner_dir/"source/tools/qualify_hia_selfhost.py"),
      "--output",str(owner_dir/"qualification.json")]
    expected_env={"PATH":"/usr/bin:/bin","HOME":str(owner_dir/"home"),"TMPDIR":str(owner_dir/"tmp"),
      "LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"}
    c.require(q["owner"]=={**receipt,"supervisor_returncode":0,"receipt_sha256":c.sha(receipt_raw)}
      and receipt["request_sha256"]==c.sha(request_raw) and receipt["implementation_sha256"]==B["owner_sha256"]
      and request["implementation_sha256"]==B["owner_sha256"] and request["command"]==expected_command
      and request["cwd"]==str(owner_dir/"home") and request["env"]==expected_env
      and request["qualification_seconds"]==180 and request["cleanup_seconds"]==3
      and request["deadline_ns"]-request["started_ns"]==180000000000
      and request["stdout_path"]==str(owner_dir/"stdout.log")
      and request["stderr_path"]==str(owner_dir/"stderr.log")
      and request["receipt_path"]==str(owner_dir/"process-owner.json"),"actual cold owner/request chain differs")
    refs.update(outer=q["cold_report"],nested=q["nested_report"],phases=q["phase_index"],
      process_owner=c.art(owner_dir/"process-owner.json"),
      process_owner_request=c.art(owner_dir/"process-owner.json.request.json"),
      nested_stdout=c.art(owner_dir/"stdout.log"),nested_stderr=c.art(owner_dir/"stderr.log"),
      generation_files=c.art(out/"generation-files.json"),cli_stdout=c.art(out/"cli.stdout"),
      cli_stderr=c.art(out/"cli.stderr"))
    return refs,{"scope":"ONE_FRESH_SELFHOST_COLD","outer_checks":11,"nested_checks":5049,
      "phases":38,"closure_files":1087,"qualification_seconds":180,"cleanup_seconds":3,
      "CLI_capture_watchdog_seconds":195,"generation_sha256":bh,"modified_generation_sha256":mh,
      "actual_native_selfhost_execution":True,"module_native_unittests_executed":0,"solver_executed":False}

def prior_driver(phase,prepared):
    path=TASK/"evidence"/("phase-"+phase)/"result.json";raw,result=raw_json(path)
    c.require(not (path.parent/"failure.json").exists(),"phase failed before or after its result")
    c.require(result["schema"]=="hepta.audit.unified65-phase-result.v1" and result["status"]=="PASS"
      and result["phase"]==phase and result["subject"]==prepared["subject"]
      and result["initial_sha256"]==c.sha(INITIAL_RAW) and result["prepared_sha256"]==c.sha(PREPARED_RAW)
      and result["source_unchanged"] is True and result["raw_head_index_and_semantic_tree_unchanged"] is True
      and result["methods_and_binding_unchanged"] is True,"same-chain phase result did not pass")
    B=original_json(result["binding"])
    c.require(B["phase"]==phase and B["subject"]==prepared["subject"]
      and B["source_manifest"]==prepared["source_manifest"] and B["source_tree"]==c.SUBJECT_TREE
      and B["source_files"]==3284 and B["source_bytes"]==86819881 and B["expected_source_closure"]==1087
      and B["actual_product_commit"] is None and B["original_metadata_qualification_inherited"] is False
      and B["execution_environment"]==prepared["environment"] and B["expected_environment"]==closed_environment(),
      "same-chain exact phase binding differs")
    expected_input=c.sha(INITIAL_RAW) if phase=="materialize" else c.sha(PREPARED_RAW)
    expected_cwd=INITIAL["source"] if phase=="materialize" else prepared["source"]
    c.require(B["source"]==expected_cwd and B["input_sha256"]==expected_input
      and B["python"]==sys.executable and B["git"]==prepared["tools"]["git"]["path"]
      and B["owner_sha256"]==json.loads(artifact(prepared["source_manifest"]))["tools/hia_selfhost_process_owner.py"]["sha256"],
      "same-chain original source/tool/owner differs")
    request=original_json(result["transport_request"]);captured=original_json(result["transport_capture"])
    entry="unified65_matching_cold_observer_v1.py" if phase=="cold" else (
      "unified65_source95_launcher_v1.py" if phase=="source95" else "unified65_owned_launcher_v1.py")
    command=[B["python"],"-I","-B",str(TASK/"methods"/entry),result["binding"]["path"],result["binding"]["sha256"]]
    c.require(c.accepted_capture(captured,c.CAPTURES[phase],result["transport_request"],phase)
      and request["schema"]=="hepta.audit.unified65-entry-capture-request.v1" and request["phase"]==phase
      and request["command"]==command and request["cwd"]==expected_cwd
      and request["binding"]==result["binding"] and request["input_sha256"]==expected_input
      and request["original_limits"]==c.LIMITS and result["transport_elapsed_seconds"]<=c.CAPTURES[phase]
      and captured["stdout"]==result["step_entry_stdout"] and captured["stderr"]==result["step_entry_stderr"],
      "entry capture does not bind the original successful phase")
    artifact(captured["stdout"]);artifact(captured["stderr"])
    refs,gate=accepted_original(B,prepared,result["binding"])
    c.require(result["original_artifacts"]==refs and result["gate"]==gate,"phase references differ from actual originals")
    return result,c.art(path),B

def binding(p,manifest,source_map,prepared):
    methods=TASK/"methods";output=TASK/"qualifications"/(PHASE+"-attempt01")
    source=INITIAL["source"] if PHASE=="materialize" else prepared["source"]
    seconds=120 if PHASE=="source95" else 180
    B={"schema":"hepta.audit.unified65."+PHASE+"-binding.v1","status":"PREEXECUTION","phase":PHASE,
      "task":str(TASK),"source":source,"subject":p["subject"],"source_tree":c.SUBJECT_TREE,
      "published_base":c.AUTHOR_COMMIT,"base_tree":c.AUTHOR_TREE,
      "source_files":3284,"source_bytes":86819881,"source_manifest":INITIAL["source_manifest"],
      "source_physical_modes":{"100644":0o600,"100755":0o700},
      "git":INITIAL["tools"]["git"]["path"],"git_sha256":INITIAL["tools"]["git"]["sha256"],
      "python":sys.executable,"python_executable_sha256":INITIAL["tools"]["python"]["sha256"],
      "owner_path":str(Path(source)/"tools/hia_selfhost_process_owner.py"),
      "owner_sha256":source_map["tools/hia_selfhost_process_owner.py"]["sha256"],
      "expected_source_closure":1087,"qualification_seconds":seconds,"cleanup_seconds":3,
      "output":str(output),"execution_environment":INITIAL["environment"],
      "expected_environment":closed_environment(),"actual_product_commit":None,
      "input_sha256":c.sha(INITIAL_RAW) if PHASE=="materialize" else c.sha(PREPARED_RAW),
      "source_export_required":True,"original_metadata_qualification_inherited":False}
    if PHASE=="materialize":
        workload="unified65_materialize_workload_v1.py"
        B.update(author=p["author"],author_generated_before=p["author_generated_before"],generated=p["generated"],
          generation_arguments=p["generation_arguments"],context=str(methods/c.METHODS[0]),
          context_sha256=manifest["methods"][c.METHODS[0]]["sha256"],
          donor_index_sha256=INITIAL["donor_index"]["sha256"],tools=INITIAL["tools"],
          environment=INITIAL["environment"],tool_versions=INITIAL["tool_versions"],
          plan=INITIAL["plan"],method_manifest=INITIAL["method_manifest"],source_selectors=p["source_selectors"],
          original_metadata=p["original_metadata"])
    else:
        B.update(raw_git={k:{n:v[n] for n in ("bytes","sha256")} for k,v in prepared["raw_git"].items()},
          patch_sha256=prepared["patch_sha256"])
        previous,previous_ref,_=prior_driver("materialize",prepared)
        B["materialization_predecessor"]=previous_ref
        if PHASE=="source95":
            workload="unified65_source95_workload_v1.py";B.update(test_count=95,selectors=p["source_selectors"])
        elif PHASE=="core":
            prior,prior_ref,_=prior_driver("source95",prepared)
            workload="unified65_core_workload_v1.py"
            B.update(source_predecessor=prior["original_artifacts"]["summary"],
              source_predecessor_owner=prior["original_artifacts"]["owned"],hosted_source_predecessor=prior_ref,
              core_checker_sha256=source_map["tools/check_hia_core_only.py"]["sha256"])
        else:
            c.require(PHASE=="cold","closed phase required")
            source_prior,source_ref,_=prior_driver("source95",prepared)
            core_prior,core_ref,_=prior_driver("core",prepared)
            workload=None
            B.update(observer=str(methods/"unified65_matching_cold_observer_v1.py"),
              source_predecessor=source_prior["original_artifacts"]["summary"],
              source_predecessor_owner=source_prior["original_artifacts"]["owned"],hosted_source_predecessor=source_ref,
              core_predecessor=core_prior["original_artifacts"]["summary"],
              core_predecessor_owner=core_prior["original_artifacts"]["owned"],hosted_core_predecessor=core_ref,
              replay_sha256=source_map["tools/replay_hia_selfhost_cold.py"]["sha256"],
              qualifier_sha256=source_map["tools/qualify_hia_selfhost.py"]["sha256"])
    if workload is not None:B["workload"]=str(methods/workload)
    B["methods"]=[{"path":str(methods/name),"bytes":pin["bytes"],"sha256":pin["sha256"]}
      for name,pin in manifest["methods"].items()]
    path=methods/(PHASE+"-binding-v1.json")
    c.require(not path.exists() and not output.exists(),"phase already bound or attempted")
    raw=c.wire(B);c.create(path,raw)
    entry="unified65_matching_cold_observer_v1.py" if PHASE=="cold" else (
      "unified65_source95_launcher_v1.py" if PHASE=="source95" else "unified65_owned_launcher_v1.py")
    return B,path,raw,[sys.executable,"-I","-B",str(methods/entry),str(path),c.sha(raw)]

def main():
    global TASK,PHASE,DRIVER,INITIAL_RAW,INITIAL,PREPARED_RAW
    c.reset_clock(60)
    c.require(len(sys.argv)==3 and sys.argv[1] in c.PHASES and c.hex_value(sys.argv[2],64),
      "one closed phase and exact prior raw binding SHA required")
    PHASE=sys.argv[1];plan_raw,p=c.plan(HERE);environment=c.environment();manifest_raw,manifest=c.methods(HERE)
    TASK=c.task_path();c.ordinary_dir(TASK)
    INITIAL_RAW,INITIAL=load_initial(plan_raw,p,manifest_raw,environment)
    map_raw,before,source_map=c.expected_map(HERE,p)
    c.require(artifact(INITIAL["source_manifest"])==map_raw,"sealed complete source map differs")
    prepared=None
    if PHASE=="materialize":c.require(c.sha(INITIAL_RAW)==sys.argv[2],"actual bootstrap SHA differs")
    else:
        PREPARED_RAW,prepared=load_prepared(p)
        c.require(c.sha(PREPARED_RAW)==sys.argv[2],"actual materialized source SHA differs")
    DRIVER=c.mkdir(TASK/"evidence"/("phase-"+PHASE));c.OUT=DRIVER
    current_methods(manifest)
    if prepared is None:verify_donor(before)
    else:verify_source(prepared,source_map)
    B,binding_path,binding_raw,argv=binding(p,manifest,source_map,prepared)
    request={"schema":"hepta.audit.unified65-entry-capture-request.v1","phase":PHASE,
      "command":argv,"cwd":B["source"],"binding":c.art(binding_path),"input_sha256":B["input_sha256"],
      "capture_watchdog_seconds":c.CAPTURES[PHASE],"capture_cleanup_seconds":3,"original_limits":c.LIMITS,
      "scope":"ENTRY_LEADER_AND_PIPE_CAPTURE_ONLY_NOT_FORMAL_DESCENDANT_OWNERSHIP"}
    c.create(DRIVER/"dispatch.json",c.wire(request));request_ref=c.art(DRIVER/"dispatch.json")
    c.require(c.sha(c.regular(B["owner_path"])[0])==B["owner_sha256"],"original owner changed before dispatch")
    c.mkdir(DRIVER/"transport-tmp")
    env=dict(B["expected_environment"],TMPDIR=str(DRIVER/"transport-tmp"))
    c.remaining();dispatch_start=time.monotonic()
    captured=c.capture_entry(argv,cwd=Path(B["source"]),env=env,directory=DRIVER,request=request_ref,
      phase=PHASE,seconds=c.CAPTURES[PHASE])
    c.create(DRIVER/"transport-capture.json",c.wire(captured))
    RESULT.update(phase=PHASE,subject=p["subject"],initial_sha256=c.sha(INITIAL_RAW),
      input_sha256=B["input_sha256"],binding=c.art(binding_path),
      transport_capture=c.art(DRIVER/"transport-capture.json"),transport_request=request_ref,
      transport_elapsed_seconds=time.monotonic()-dispatch_start,transport_is_not_the_formal_owner=True,
      original_limits=c.LIMITS,step_entry_stdout=c.art(DRIVER/"entry.stdout"),step_entry_stderr=c.art(DRIVER/"entry.stderr"))
    c.require(c.accepted_capture(captured,c.CAPTURES[PHASE],request_ref,PHASE)
      and captured["stdout"]==RESULT["step_entry_stdout"] and captured["stderr"]==RESULT["step_entry_stderr"]
      and RESULT["transport_elapsed_seconds"]<=c.CAPTURES[PHASE],
      "entry capture failed or was late; no qualification result inferred")
    c.reset_clock(60)
    c.require(c.regular(binding_path)[0]==binding_raw,"phase binding changed")
    if PHASE=="materialize":
        PREPARED_RAW,prepared=raw_json(Path(B["output"])/"prepared-source.json")
        c.require(c.wire(prepared)==PREPARED_RAW,"original prepared-source serialization differs")
    refs,gate=accepted_original(B,prepared,c.art(binding_path))
    verify_source(prepared,source_map,check_semantic=PHASE=="materialize")
    verify_donor(before);current_methods(manifest);c.methods(HERE)
    c.require(c.regular(HERE/"qualification-plan.json")[0]==plan_raw
      and c.regular(TASK/"evidence/initial-source.json")[0]==INITIAL_RAW,"host source bindings changed")
    if PHASE=="materialize":
        target=TASK/"evidence/prepared-source.json";c.create(target,PREPARED_RAW)
        _,verified=load_prepared(p);c.require(verified==prepared,"materialized source publication differs")
    else:c.require(c.regular(TASK/"evidence/prepared-source.json")[0]==PREPARED_RAW,"prepared-source changed")
    RESULT.update(status="PASS",prepared_sha256=c.sha(PREPARED_RAW),original_artifacts=refs,gate=gate,
      source_unchanged=True,raw_head_index_and_semantic_tree_unchanged=True,methods_and_binding_unchanged=True,
      source_head_kind="unborn_source_export",actual_product_commit=None,formal_product_HEAD_pending=True,
      ordinary_product_Source_workflow_qualified=False,module_native_tests_executed=0,solver_executed=False,
      cold_execution_in_this_phase=PHASE=="cold",seconds=time.monotonic()-START)
    c.remaining();c.create(DRIVER/"result.json",c.wire(RESULT))
    if PHASE=="materialize":
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:stream.write("prepared_sha256="+c.sha(PREPARED_RAW)+"\n")
    notice={"status":RESULT["status"],"phase":PHASE,"gate_scope":gate["scope"],"seconds":RESULT["seconds"],
      "tests_run":gate.get("tests_run"),"cold_checks":gate.get("nested_checks"),
      "actual_product_commit":None,"full_original_result":c.art(DRIVER/"result.json")}
    c.notice(notice)
    c.remaining();return 0

if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as e:
        failure={"schema":"hepta.audit.unified65-phase-failure.v1","status":"FAIL","phase":PHASE,
          "error_type":type(e).__name__,"error":str(e),"traceback":traceback.format_exc(),
          "seconds":time.monotonic()-START,"commands":c.COMMANDS,"result_before_failure":RESULT,
          "original_report_is_not_relabelled":True}
        if DRIVER is not None and DRIVER.is_dir() and not (DRIVER/"failure.json").exists():
            c.create(DRIVER/"failure.json",c.wire(failure))
        c.notice({"status":"FAIL","phase":PHASE,"error_type":type(e).__name__,
          "full_diagnostic":None if DRIVER is None or not (DRIVER/"failure.json").is_file()
            else c.art(DRIVER/"failure.json"),"qualification_inferred":False})
    raise SystemExit(code)
