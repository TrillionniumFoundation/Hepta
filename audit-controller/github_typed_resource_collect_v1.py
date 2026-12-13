"""Preserve original metadata bytes in bounded logs; never execute source or claim qualification."""
from __future__ import annotations
import base64,hashlib,json,os,stat,sys,time,traceback
from pathlib import Path,PurePosixPath
START=time.monotonic()
DEADLINE=START+60.0
MAX_RAW_BYTES=32*1024*1024
MAX_MEMBERS=512
CHUNK_BYTES=3072
BASE="9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1"
TREE="aecd65cf36d4d9ad3096b9f843591550da30e7f4"
def require(ok,message):
    if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def wire(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()
def remaining():require(time.monotonic()<DEADLINE,"collector60-second deadline exhausted")
def regular(path):
    remaining();path=Path(path);before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_uid==os.geteuid()
      and before.st_nlink==1 and not before.st_mode&0o022
      and before.st_size<=16*1024*1024,"owned bounded ordinary collection input required")
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as stream:
        opened=os.fstat(stream.fileno());data=stream.read(16*1024*1024+1);after=os.fstat(stream.fileno())
    final=path.lstat()
    state=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_uid,s.st_nlink,s.st_mode)
    require(state(before)==state(opened)==state(after)==state(final)
      and len(data)==before.st_size,"collection input changed")
    return data,before
def relative(name):
    path=PurePosixPath(name)
    require(type(name) is str and name and "\0" not in name and "\\" not in name
      and not path.is_absolute() and path.as_posix()==name
      and all(p not in ("",".","..",".git") for p in path.parts),"invalid collection path")
    return name
def record(path):
    raw,_=regular(path)
    return {"bytes":len(raw),"sha256":sha(raw),"git_blob":blob(raw)}
def emit(label,value):
    print(label+" "+json.dumps(value,sort_keys=True,separators=(",",":")),flush=True)
def main():
    require(len(sys.argv)==4,"frozen input, original SHA and original GitHub metadata step outcome required")
    require(os.environ.get("GITHUB_ACTIONS")=="true"
      and os.environ.get("GITHUB_REPOSITORY")=="TrillionniumFoundation/Hepta",
      "hosted original metadata collection only")
    input_path=Path(sys.argv[1]);raw,_=regular(input_path)
    require(sha(raw)==sys.argv[2],"frozen hosted input differs")
    config=json.loads(raw)
    task=input_path.parent.parent
    require(input_path==task/"frozen-inputs/metadata-input.json"
      and config["candidate"]==str(task/"Hepta-metadata-attempt01")
      and config["output"]==str(task/"evidence/metadata-attempt01")
      and config["base_commit"]==BASE and config["base_tree"]==TREE,
      "exact declared task/source boundary required")
    environment=config["execution_environment"]
    require(environment["controller_commit"]==os.environ["GITHUB_SHA"]
      and environment["run_id"]==os.environ["GITHUB_RUN_ID"]
      and environment["run_attempt"]==os.environ["GITHUB_RUN_ATTEMPT"],
      "collection belongs to another original run")
    manifest_raw,_=regular(task/"frozen-inputs/controller-method-manifest.json")
    methods=json.loads(manifest_raw)["methods"]
    for name,row in methods.items():
        require(record(task/"methods"/name)=={key:row[key] for key in ("bytes","sha256","git_blob")},
          "original controller method changed")
    output=Path(config["output"]);candidate=Path(config["candidate"])
    declared=sorted(config["authoring_paths"]+config["derived_paths"])
    require(len(declared)==5 and len(set(declared))==5
      and len(config["authoring_paths"])==1 and len(config["derived_paths"])==4,
      "exact one authored plus four generated publication paths required")
    unchanged_derived=["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json","docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json","docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json"]
    changed_paths=sorted(set(declared)-set(unchanged_derived))
    require(len(changed_paths)==2
      and config["unchanged_official_generated_paths"]==unchanged_derived
      and config["expected_actual_changed_paths"]==changed_paths,
      "three unchanged generated members must remain distinct from two actual differences")
    base_raw,_=regular(task/"frozen-inputs/base-source-manifest.json")
    require(len(base_raw)==config["base_manifest_bytes"]
      and sha(base_raw)==config["base_manifest_sha256"],"original parent map changed")
    base_source=json.loads(base_raw)
    metadata_step_outcome=sys.argv[3]
    require(metadata_step_outcome in ("success","failure","cancelled","skipped"),
      "actual original GitHub metadata step outcome required")
    metadata_pass=False;diagnostic=None;publication=[]
    try:
        require(metadata_step_outcome=="success","original GitHub metadata step did not succeed")
        launcher_raw,_=regular(output/"launcher-summary.json");launcher=json.loads(launcher_raw)
        summary_raw,_=regular(output/"summary.json");summary=json.loads(summary_raw)
        owner_raw,_=regular(output/"owned-result.json");owner=json.loads(owner_raw)
        require(launcher["input_sha256"]==sys.argv[2]
          and launcher["method_before"]==launcher["method_after"]
          and launcher["owned"]=={"path":str(output/"owned-result.json"),
            "bytes":len(owner_raw),"sha256":sha(owner_raw)}
          and launcher["summary"]=={"path":str(output/"summary.json"),
            "bytes":len(summary_raw),"sha256":sha(summary_raw)},
          "original launcher/raw owner/summary binding differs")
        freeze_raw,_=regular(output/"candidate-freeze.json");freeze=json.loads(freeze_raw)
        projection_raw,_=regular(output/"publication-projection.json");projection=json.loads(projection_raw)
        source_raw,_=regular(output/"full-source-manifest.json");source=json.loads(source_raw)
        require(launcher["status"]==summary["status"]=="PASS" and launcher["methods_unchanged"] is True
          and owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0
          and owner["exit_observed_before_deadline"] is True and owner["supervisor_returncode"]==0
          and owner["timed_out"] is False
          and owner["qualification_seconds"]==180 and owner["cleanup_seconds"]==3
          and owner["cleanup"]["leader_reaped"] is True
          and owner["cleanup"]["complete"] is True and owner["cleanup"]["observed_echild"] is True,
          "original metadata owner did not complete within original bounds")
        require(launcher["qualification_seconds"]==180 and launcher["cleanup_seconds"]==3
          and summary["tests_executed"]==0 and summary["compiler_executions"]==0
          and summary["native_qualification"] is False and summary["cold_qualification"] is False
          and summary["solver_qualification"] is False
          and summary["qualification_pass"] is False,"metadata scope or original bounds differ")
        require(summary["candidate"]==freeze and freeze["execution_environment"]==environment,
          "original summary/freeze/environment differs")
        require(freeze["published_base_commit"]==projection["published_parent"]==BASE
          and freeze["published_base_tree"]==projection["parent_tree"]==TREE
          and projection["candidate_tree"]==freeze["tree"]
          and projection["changed_paths"]==freeze["changed_paths"]==changed_paths
          and projection["publication_paths"]==freeze["publication_paths"]==declared
          and projection["unchanged_official_generated_paths"]==freeze["unchanged_official_generated_paths"]==sorted(unchanged_derived)
          and set(projection["files"])==set(declared),"publication/diff scope differs")
        require(set(source)==set(base_source)|set(declared)
          and sorted(name for name in source if source[name]!=base_source.get(name))==changed_paths
          and all(source[name]==base_source[name] for name in base_source if name not in declared),
          "complete source path set or two actual changes differ from the original parent")
        require(all(source[name]==base_source[name] for name in unchanged_derived),
          "regenerated catalog/schema/language coverage differs from original parent bytes")
        coverage_raw,_=regular(output/"language-coverage-projection.json")
        coverage=json.loads(coverage_raw)
        inventory_raw,_=regular(output/"language-inventory-check.json")
        inventory=json.loads(inventory_raw)
        require(freeze["language_coverage_projection"]=={
            "path":str(output/"language-coverage-projection.json"),
            "bytes":len(coverage_raw),"sha256":sha(coverage_raw)}
          and coverage["schema"]=="hepta.audit.typed-resource-registration-language-projection.v1"
          and coverage["source_identity_is_excluded_by_original_semantic_contract"] is True
          and coverage["support_semantics_unchanged"] is True
          and coverage["language_coverage_byte_identical_to_parent"] is True
          and coverage["publication_paths"]==declared
          and coverage["expected_actual_changed_paths"]==changed_paths
          and coverage["unchanged_generated"]=={name:source[name] for name in unchanged_derived}
          and coverage["execution_evidence"] is False
          and freeze["language_inventory_check"]=={
            "path":str(output/"language-inventory-check.json"),
            "bytes":len(inventory_raw),"sha256":sha(inventory_raw)}
          and inventory["path"]=="docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json"
          and inventory["schema"]=="hepta.hia.selfhost-language-coverage.v1"
          and inventory["bytes"]==source[inventory["path"]]["size"]
          and inventory["sha256"]==source[inventory["path"]]["sha256"]
          and inventory["tests_executed"]==inventory["native_executed"]==inventory["solver_executed"]==0,
          "official inventory/source-only semantic projection binding differs")
        loader_raw,_=regular(output/"actual-loader-inventory.json")
        loader=json.loads(loader_raw)
        require(freeze["actual_loader"]=={
            "path":str(output/"actual-loader-inventory.json"),
            "bytes":len(loader_raw),"sha256":sha(loader_raw)}
          and loader["tests_executed"]==0 and summary["actual_loader"]==loader["rows"]
          and {row["selector"]:row["count"] for row in loader["rows"]}==config["expected_selector_counts"]
          and {row["selector"]:row["test_ids"] for row in loader["rows"]}==config["expected_selector_ids"]
          and summary["generation_rounds"]==2 and summary["generation_commands"]==6
          and summary["final_checker_commands"]==2 and summary["capacity_inspector_commands"]==0,
          "actual definition inventory or metadata command counts differ; no tests are claimed")
        deferred_raw,_=regular(output/"deferred-source-qualification.json")
        deferred=json.loads(deferred_raw)
        require(freeze["deferred_source_qualification"]=={
            "path":str(output/"deferred-source-qualification.json"),
            "bytes":len(deferred_raw),"sha256":sha(deferred_raw)}
          and summary["core_source_qualification"]==deferred
          and deferred["schema"]=="hepta.audit.deferred-product-source-qualification.v1"
          and deferred["status"]=="DEFERRED_TO_ORIGINAL_SOURCE_CI"
          and deferred["executed_by_metadata"] is False and deferred["result"]=="PENDING"
          and deferred["accepted_as_pass"] is False
          and deferred["command"]==["python","-B","tools/check_hia_core_only.py"]
          and deferred["workflow"]==".github/workflows/hia-core.yml" and deferred["job"]=="source"
          and deferred["workflow_sha256"]==source[".github/workflows/hia-core.yml"]["sha256"],
          "source qualification deferral must remain identity-bound pending, never PASS")
        require(len(source_raw)==freeze["source_manifest"]["bytes"]
          and sha(source_raw)==freeze["source_manifest"]["sha256"]
          and len(source)==freeze["source_count"]==3237
          and freeze["closure_file_count"]==1040
          and sum(row["size"] for row in source.values())==freeze["source_bytes"],
          "complete frozen candidate map differs")
        authority_raw,_=regular(output/"source-authority-expanded.json")
        authority=json.loads(authority_raw)
        require(authority["closure_file_count"]==1040
          and len(authority["source_authority"])+1==1040
          and all(name in source and source[name]["sha256"]==value
                  for name,value in authority["source_authority"].items()),
          "actual expanded source authority differs")
        index_raw,_=regular(output/"deterministic-index.json")
        index_record=json.loads(index_raw)
        require(freeze["deterministic_index"]=={"path":str(output/"deterministic-index.json"),
            "bytes":len(index_raw),"sha256":sha(index_raw)}
          and index_record["tree"]==freeze["tree"] and index_record["source_count"]==3237
          and index_record["changed_paths"]==changed_paths
          and index_record["objects_written"]=={
            name:source[name]["git_blob"] for name in changed_paths}
          and index_record["temporary_indexes_outside_source"] is True
          and index_record["git_add_used"] is False
          and index_record["source_path_guard_reduced"] is False
          and index_record["full_stage_map"]=={
            name:{"mode":row["mode"],"git_blob":row["git_blob"]} for name,row in source.items()},
          "complete deterministic index/source binding differs")
        require(sha(regular(output/"candidate.patch")[0])==freeze["patch"]["sha256"]
          and sha(projection_raw)==freeze["publication_projection"]["sha256"],
          "original projection or exact full patch differs")
        require(sha(regular(candidate/".git/HEAD")[0])==freeze["head_sha256"]
          and sha(regular(candidate/".git/index")[0])==freeze["index_sha256"],
          "live frozen source metadata changed")
        for name in declared:
            path=candidate/relative(name);data,info=regular(path);row=source[name]
            require(len(data)==row["size"] and sha(data)==row["sha256"] and blob(data)==row["git_blob"]
              and bool(info.st_mode&0o111)==(row["mode"]=="100755")
              and projection["files"][name]=={**row,"artifact_relative_path":"Hepta-metadata-attempt01/"+name},
              "publication bytes/modes differ: "+name)
            publication.append("Hepta-metadata-attempt01/"+name)
        metadata_pass=True
    except BaseException as error:
        diagnostic={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
    # Required publication bytes are framed only after the original owner passes.
    # Original failed metadata streams are still retained, never upgraded by collection.
    selected=set(publication) if metadata_pass else set()
    for directory,dirs,files in os.walk(task/"evidence"):
        dirs[:]=[name for name in dirs if name not in ("tmp","transport")]
        for name in dirs:
            require(not (Path(directory)/name).is_symlink(),"evidence directory symlink")
        for name in files:
            path=Path(directory)/name
            if name.endswith((".json",".patch",".stdout",".stderr",".partial")):
                selected.add(path.relative_to(task).as_posix())
    selected.update("methods/"+name for name in methods)
    selected.update(("frozen-inputs/controller-method-manifest.json",
      "frozen-inputs/metadata-input.json","frozen-inputs/base-source-manifest.json"))
    require(len(selected)<=MAX_MEMBERS,"bounded original evidence member count exceeded")
    members={}
    for name in sorted(selected):
        members[relative(name)]=record(task/name)
    total=sum(row["bytes"] for row in members.values())
    require(total<=MAX_RAW_BYTES,"bounded inline raw evidence exceeds32MiB; no truncation accepted")
    batch={"schema":"hepta.audit.typed-resource-registration-github-inline-originals.v1",
      "scope":"BYTE_PRESERVATION_ONLY_NOT_QUALIFICATION","metadata_original_pass":metadata_pass,
      "github_metadata_step_outcome":metadata_step_outcome,
      "source_parent":BASE,"parent_tree":TREE,"files":members,"raw_bytes":total,
      "file_count":len(members),"publication_file_count":len(publication) if metadata_pass else 0,
      "chunk_bytes":CHUNK_BYTES,"diagnostic":diagnostic,
      "binary_index_snapshots":"retained unchanged in artifact, not duplicated inline",
      "controller_commit":environment["controller_commit"],
      "run_id":environment["run_id"],"run_attempt":environment["run_attempt"],
      "native_cold_solver_or_VM_executions":0,"qualification_pass":False}
    emit("HIA_METADATA_INLINE_BEGIN",{k:v for k,v in batch.items() if k!="files"})
    for name,row in members.items():
        data,_=regular(task/name)
        require({"bytes":len(data),"sha256":sha(data),"git_blob":blob(data)}==row
          and record(task/name)==row,"original evidence changed before inline framing")
        emit("HIA_METADATA_FILE_BEGIN",{"path":name,**row})
        for offset in range(0,len(data),CHUNK_BYTES):
            remaining()
            chunk=data[offset:offset+CHUNK_BYTES]
            emit("HIA_METADATA_FILE_CHUNK",{"path":name,"offset":offset,"bytes":len(chunk),
              "base64":base64.b64encode(chunk).decode("ascii")})
        emit("HIA_METADATA_FILE_END",{"path":name,**row,"complete":True})
    for name,row in members.items():
        require(record(task/name)==row,"original evidence changed during inline preservation")
    remaining()
    batch.update(status="PASS" if metadata_pass else "FAIL",
      preservation_complete=True,seconds=time.monotonic()-START)
    receipt=task/"evidence/transport/inline-originals.json"
    receipt.parent.mkdir(mode=0o700)
    receipt_raw=wire(batch)
    with receipt.open("xb") as stream:stream.write(receipt_raw)
    emit("HIA_METADATA_INLINE_END",{"status":batch["status"],"preservation_complete":True,
      "file_count":len(members),"raw_bytes":total,"publication_file_count":batch["publication_file_count"],
      "receipt_bytes":len(receipt_raw),"receipt_sha256":sha(receipt_raw),
      "receipt_git_blob":blob(receipt_raw),"members":members})
    remaining()
    return 0 if metadata_pass else 1
if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as error:
        emit("HIA_METADATA_COLLECTION_ERROR",{"status":"FAIL","type":type(error).__name__,
          "message":str(error),"traceback":traceback.format_exc(),
          "seconds":time.monotonic()-START,"qualification_executed":False})
    raise SystemExit(code)
