"""Preserve original metadata bytes in bounded logs; never execute source or claim qualification."""
from __future__ import annotations
import base64,hashlib,json,os,stat,sys,time,traceback
from pathlib import Path,PurePosixPath
START=time.monotonic()
DEADLINE=START+60.0
MAX_RAW_BYTES=32*1024*1024
MAX_MEMBERS=512
CHUNK_BYTES=3072
MAX_INLINE_BYTES=448*1024
MAX_ERROR_BYTES=8192
EMITTED=0
BASE="13ff09669a6cf825078d9aa36aa6372366b4e984"
TREE="2efb27f14c2ebad1f98195a8526c0013d0347461"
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
def line(label,value):
    return (label+" "+json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("utf-8")
def emit_raw(raw,error=False):
    global EMITTED
    bound=MAX_INLINE_BYTES+MAX_ERROR_BYTES if error else MAX_INLINE_BYTES
    require(EMITTED+len(raw)<=bound,"controlled inline byte cap exceeded")
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush();EMITTED+=len(raw)
def emit(label,value,error=False):
    emit_raw(line(label,value),error)
def frames(name,data,row):
    result=[line("HIA_METADATA_FILE_BEGIN",{"path":name,**row})]
    for offset in range(0,len(data),CHUNK_BYTES):
        chunk=data[offset:offset+CHUNK_BYTES]
        result.append(line("HIA_METADATA_FILE_CHUNK",{"path":name,"offset":offset,"bytes":len(chunk),
          "base64":base64.b64encode(chunk).decode("ascii")}))
    result.append(line("HIA_METADATA_FILE_END",{"path":name,**row,"complete":True}))
    return result
def create(path,data):
    path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open("xb") as stream:stream.write(data)
def captured_reference(task,reference):
    require(type(reference) is dict and set(reference)=={"path","bytes","sha256"},
      "original path/bytes/SHA reference required")
    path=Path(reference["path"])
    require(path.is_absolute() and path.is_relative_to(task)
      and path.resolve(strict=True)==path,"original reference outside declared task")
    data,_=regular(path)
    require(reference=={"path":str(path),"bytes":len(data),"sha256":sha(data)},
      "original referenced bytes differ")
    return data
def capture_retained(task,declared,methods):
    names=set()
    for base in (task/"evidence",task/"frozen-inputs",task/"methods"):
        if not base.exists():continue
        for directory,dirs,files in os.walk(base):
            dirs[:]=[name for name in dirs if name not in ("tmp","transport")]
            for name in dirs:
                require(not (Path(directory)/name).is_symlink(),"retained directory symlink")
            for name in files:names.add((Path(directory)/name).relative_to(task).as_posix())
    candidate=task/"Hepta-metadata-attempt01"
    for name in declared:
        path=candidate/relative(name)
        if path.exists() or path.is_symlink():
            names.add(path.relative_to(task).as_posix())
    require(len(names)<=MAX_MEMBERS,"full retained member inventory exceeds512")
    members={};total=0
    for name in sorted(names):
        row=record(task/relative(name));total+=row["bytes"]
        require(total<=MAX_RAW_BYTES,"full retained raw bytes exceed32MiB")
        members[name]=row
    receipt={"schema":"hepta.audit.unified-original-file-inventory.v1",
      "scope":"RAW_FILE_IDENTITY_ONLY_NOT_METADATA_ACCEPTANCE","files":members,
      "file_count":len(members),"raw_bytes":total,
      "raw_files_preserved_even_if_json_is_partial":True,
      "artifact_zip_not_yet_created_or_read":True}
    path=task/"evidence/transport/retained-original-inventory.json"
    create(path,wire(receipt))
    return members,record(path)

def main():
    require(type(BASE) is str and len(BASE)==40 and all(c in "0123456789abcdef" for c in BASE),
      "actual reviewed integrated source commit binding differs")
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
    require(len(declared)==13 and len(set(declared))==13
      and config["authoring_paths"]==[] and config["changes"]==[] and len(config["derived_paths"])==13
      and declared==config["allowed_source_changes"] and config["enabled"] is True,
      "published integrated source with exactly13 allowed generated paths required")
    # Capture raw files before parsing any possibly partial result JSON.
    retained_members,retained_identity=capture_retained(task,declared,methods)
    unchanged_derived=None
    changed_paths=None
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
        owner_receipt_raw,_=regular(output/"process-owner.json")
        original_owner=json.loads(owner_receipt_raw)
        owner_request_raw,_=regular(output/"process-owner.json.request.json")
        owner_request=json.loads(owner_request_raw)
        require(sha(owner_receipt_raw)==owner["receipt_sha256"]
          and {key:value for key,value in owner.items()
               if key not in ("supervisor_returncode","receipt_sha256")}==original_owner
          and original_owner["request_sha256"]==sha(owner_request_raw)
          and original_owner["implementation_sha256"]==owner_request["implementation_sha256"]==config["owner_sha256"]
          and owner_request["qualification_seconds"]==180 and owner_request["cleanup_seconds"]==3
          and owner_request["command"][1:]==["-I","-B",config["workload_path"],str(input_path),sys.argv[2]]
          and Path(owner_request["command"][0]).resolve(strict=True)==Path(environment["python_executable"]),
          "original owner receipt/request/tool binding differs")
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
        changed_paths=sorted(name for name in source if source[name]!=base_source.get(name))
        unchanged_derived=sorted(set(config["derived_paths"])-set(changed_paths))
        require(set(config["authoring_paths"])<=set(changed_paths)<=set(declared),
          "actual source changes outside the13 official generated paths")
        require(freeze["published_base_commit"]==projection["published_parent"]==BASE
          and freeze["published_base_tree"]==projection["parent_tree"]==TREE
          and projection["candidate_tree"]==freeze["tree"]
          and projection["changed_paths"]==freeze["changed_paths"]==changed_paths
          and projection["publication_paths"]==freeze["publication_paths"]==declared
          and projection["unchanged_official_generated_paths"]==freeze["unchanged_official_generated_paths"]==unchanged_derived
          and set(projection["files"])==set(declared),"publication/diff scope differs")
        require(set(source)==set(base_source)|set(declared)
          and sorted(name for name in source if source[name]!=base_source.get(name))==changed_paths
          and all(source[name]==base_source[name] for name in base_source if name not in declared),
          "complete source path set or actual authorized changes differ from the original parent")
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
          and len(source)==freeze["source_count"]==config["expected_candidate_file_count"]==3303
          and freeze["closure_file_count"]==config["expected_source_closure"]==1103
          and sum(row["size"] for row in source.values())==freeze["source_bytes"],
          "complete frozen candidate map differs")
        authority_raw,_=regular(output/"source-authority-expanded.json")
        authority=json.loads(authority_raw)
        require(authority["closure_file_count"]==1103
          and len(authority["source_authority"])+1==1103
          and sorted(authority["source_authority"])==config["expected_authority_paths"]
          and all(name in source and source[name]["sha256"]==value
                  for name,value in authority["source_authority"].items()),
          "actual expanded source authority differs")
        index_raw,_=regular(output/"deterministic-index.json")
        index_record=json.loads(index_raw)
        require(freeze["deterministic_index"]=={"path":str(output/"deterministic-index.json"),
            "bytes":len(index_raw),"sha256":sha(index_raw)}
          and index_record["tree"]==freeze["tree"] and index_record["source_count"]==3303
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
        require(summary["generation_rounds"]==2 and summary["generation_commands"]==20
          and summary["idempotent"] is True and summary["core_import_closure_exact"] is True
          and summary["qualification_pass"] is False
          and summary["prior_qualification_inherited"] is False,
          "two-round generation or no-inheritance scope differs")
        require(regular(output/"generation-round-1.json")[0]==source_raw
          and regular(output/"generation-round-2.json")[0]==source_raw,
          "original complete generated source maps are not byte-identical")
        for command in summary["commands"]:
            require(command["returncode"]==0 and command["timed_out"] is False,
              "a metadata command did not succeed")
            captured_reference(task,command["stdout"])
            captured_reference(task,command["stderr"])
        for field in ("source_manifest","patch","generated_authority","actual_loader",
                      "component_capacity","packet_component_capacity","borrowed_object_capacity",
                      "borrowed_frontend_capacity","borrowed_linker_capacity","deferred_source_qualification",
                      "publication_projection","deterministic_index","generated_output_inventory"):
            captured_reference(task,freeze[field])
        syntax=json.loads(regular(output/"authoring-ast.json")[0])
        require(syntax==[{"path":name,"source_sha256":source[name]["sha256"],
                         "published_source":True,"test_executed":False}
                        for name in config["syntax_check_paths"]],
          "published-source syntax checks differ from exact selected source files")
        loader=json.loads(regular(output/"actual-loader-inventory.json")[0])
        require(loader["tests_executed"]==0
          and {row["selector"]:row["count"] for row in loader["rows"]}==config["expected_selector_counts"]
          and {row["selector"]:row["test_ids"] for row in loader["rows"]}==config["expected_selector_ids"],
          "actual loader differs from exact declared test IDs")
        closure=json.loads(regular(output/"core-import-closure.json")[0])
        require(closure["exact"] is True and closure["expected"]==closure["explicit"]==config["expected_core_admission_paths"]
          and closure["native_execution"] is False and closure["original_test_executed"] is False,
          "actual original Core AST closure mismatch")
        for row in config["changes"]:
            require(source[row["path"]]=={"mode":row["mode"],"size":row["after"]["bytes"],
              "sha256":row["after"]["sha256"],"git_blob":row["after"]["git_blob"]},
              "generated candidate changed an exact reviewed author")
        require(environment["controller_parent"]==BASE and freeze["actual_runtime_pair"] is None,
          "controller ancestry or unbound Runtime pair differs")
        generated_inventory=json.loads(regular(output/"generated-output-inventory.json")[0])
        require(generated_inventory["files"]=={name:source[name] for name in config["derived_paths"]}
          and generated_inventory["source_manifest_bytes"]==len(source_raw)
          and generated_inventory["source_manifest_sha256"]==sha(source_raw)
          and generated_inventory["source_manifest_git_blob"]==blob(source_raw),
          "original generated-output/source-map reconstruction inventory differs")
        metadata_pass=True
    except BaseException as error:
        diagnostic={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
    # Log a deterministic bounded subset of complete original files. No original
    # file is shortened and no omitted file is labelled read by a future reader.
    md="evidence/metadata-attempt01/"
    mandatory=[
      md+"owned-result.json",md+"process-owner.json",md+"launcher-summary.json",md+"summary.json",
      md+"process-owner.json.request.json",
      md+"metadata.stdout",md+"metadata.stderr",md+"candidate-freeze.json",
      md+"generated-authority.json",md+"generated-output-inventory.json",
      md+"publication-projection.json",md+"catalog-interface-delta.json",
      "evidence/preparation/preparation-summary.json",
      "evidence/preparation/controller-source-binding.json"]
    optional=[
      md+"core-import-closure.json",
      md+"actual-loader-inventory.json",md+"authoring-ast.json",
      md+"helper-module-component-capacity.json",md+"deferred-source-qualification.json",
      md+"packet-module-component-capacity.json",
      md+"borrowed-object-component-capacity.json",md+"borrowed-frontend-component-capacity.json",
      md+"borrowed-linker-component-capacity.json",
      md+"private-capacity-probe.json","evidence/preparation/input-adaptation.json"]
    # Small complete original command streams are useful; larger Git listings,
    # full maps/patches and generated source files remain in the original artifact.
    commands=sorted(name for name in retained_members if name.startswith(md+"command-")
                    and name.endswith((".stdout",".stderr",".partial")))
    optional += commands
    all_members=dict(retained_members)
    inventory_name="evidence/transport/retained-original-inventory.json"
    all_members[inventory_name]=retained_identity
    require(len(all_members)<=MAX_MEMBERS
      and sum(row["bytes"] for row in all_members.values())<=MAX_RAW_BYTES,
      "complete retained plus inventory exceeds original bounds")
    optional.append(inventory_name)
    selected={};omitted={}
    reserve=65536
    pieces=[]
    missing_mandatory=[name for name in mandatory if name not in all_members]
    for name in dict.fromkeys(mandatory+optional):
        if name not in all_members:continue
        row=all_members[name]
        if row["bytes"]>128*1024:
            omitted[name]={"reason":"complete original exceeds inline member selection cap",**row}
            continue
        data,_=regular(task/name)
        require(record(task/name)==row,"original selected file changed")
        proposed=frames(name,data,row)
        cost=sum(len(value) for value in proposed)
        if sum(len(value) for value in pieces)+cost>MAX_INLINE_BYTES-reserve:
            omitted[name]={"reason":"complete original deferred under aggregate inline cap",**row}
            continue
        selected[name]=row;pieces.extend(proposed)
    all_omitted={name:row for name,row in all_members.items() if name not in selected}
    batch={"schema":"hepta.audit.typed-workspace-unified-inline-originals.v1",
      "scope":"COMPLETE_SELECTED_BYTES_ONLY_NOT_QUALIFICATION",
      "metadata_original_pass":metadata_pass,"github_metadata_step_outcome":metadata_step_outcome,
      "source_parent":BASE,"parent_tree":TREE,
      "controller_commit":environment["controller_commit"],"controller_tree":environment["controller_tree"],
      "controller_parent":environment["controller_parent"],
      "run_id":environment["run_id"],"run_attempt":environment["run_attempt"],
      "metadata_diagnostic":diagnostic,"publication_file_count":len(publication) if metadata_pass else 0,
      "selected_files":selected,"selected_file_count":len(selected),
      "selected_raw_bytes":sum(row["bytes"] for row in selected.values()),
      "retained_original_inventory":retained_identity,
      "retained_file_count":len(retained_members),"retained_raw_bytes":sum(row["bytes"] for row in retained_members.values()),
      "not_inlined_files":all_omitted,"not_inlined_count":len(all_omitted),
      "missing_control_files":missing_mandatory,"inline_selection_omissions":omitted,
      "original_artifact_read_by_this_collection":False,
      "inline_read_depth":"Only selected_files are emitted. All other originals remain unread by an external reader.",
      "qualification_pass":False,"native_cold_solver_VM_tests_executed":0,
      "maximum_inline_bytes":MAX_INLINE_BYTES,"chunk_bytes":CHUNK_BYTES}
    require(len(pieces)<=MAX_INLINE_BYTES//64,"bounded framing record count exceeded")
    for name,row in retained_members.items():
        require(record(task/name)==row,"original retained bytes changed during collection")
    remaining()
    batch.update(status="PASS" if metadata_pass else "FAIL",
      selected_preservation_complete=True,all_original_files_still_retained=True,
      seconds=time.monotonic()-START)
    receipt=task/"evidence/transport/inline-originals.json"
    receipt_raw=wire(batch)
    create(receipt,receipt_raw)
    begin=line("HIA_METADATA_INLINE_BEGIN",{
      "schema":batch["schema"],"scope":batch["scope"],
      "metadata_original_pass":metadata_pass,"github_metadata_step_outcome":metadata_step_outcome,
      "source_parent":BASE,"parent_tree":TREE,"controller_commit":environment["controller_commit"],
      "run_id":environment["run_id"],"run_attempt":environment["run_attempt"],
      "file_count":len(selected),"raw_bytes":batch["selected_raw_bytes"],
      "chunk_bytes":CHUNK_BYTES,"maximum_inline_bytes":MAX_INLINE_BYTES,
      "not_inlined_count":len(all_omitted),"unread_large_originals_remain_unread":True,
      "diagnostic_projection":None if diagnostic is None else {
        "type":diagnostic["type"],"message":diagnostic["message"][:1024],
        "complete_original_retained_in":str(receipt)}})
    finish=line("HIA_METADATA_INLINE_END",{
      "status":batch["status"],"preservation_complete":True,"selected_only":True,
      "file_count":len(selected),"raw_bytes":batch["selected_raw_bytes"],"members":selected,
      "receipt_path":str(receipt),"receipt_bytes":len(receipt_raw),
      "receipt_sha256":sha(receipt_raw),"receipt_git_blob":blob(receipt_raw),
      "retained_original_inventory":retained_identity,"not_inlined_count":len(all_omitted),
      "publication_file_count":batch["publication_file_count"],"qualification_pass":False,
      "independent_outer_step_success_required":True})
    framed=[begin,*pieces,finish]
    require(sum(len(value) for value in framed)<=MAX_INLINE_BYTES,
      "complete framing would exceed original first-read cap; raw artifact remains intact")
    for raw_line in framed:
        remaining()
        emit_raw(raw_line)
    remaining()
    if metadata_pass:
        # Job outputs bind the separate publisher to this exact original receipt.
        # Only the successful outer collection step may authorize that job.
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
            output.write("receipt_sha256="+sha(receipt_raw)+"\n")
            output.write("source_manifest_sha256="+sha(source_raw)+"\n")
            output.write("projection_sha256="+sha(projection_raw)+"\n")
            output.write("candidate_tree="+freeze["tree"]+"\n")
        remaining()
    return 0 if metadata_pass else 1

if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as error:
        detail={"status":"FAIL","type":type(error).__name__,"message":str(error),
          "traceback":traceback.format_exc(),"seconds":time.monotonic()-START,
          "qualification_executed":False}
        try:
            if len(sys.argv)>=2:
                root=Path(sys.argv[1]).parent.parent
                path=root/"evidence/transport/collection-error.json"
                if root.is_dir() and not path.exists():create(path,wire(detail))
        except BaseException:
            pass
        # A bounded diagnostic projection; the complete exception is retained above.
        emit("HIA_METADATA_COLLECTION_ERROR",{"status":"FAIL","type":type(error).__name__,
          "message_projection":str(error)[:1024],"complete_error_retained_if_task_writable":True,
          "seconds":time.monotonic()-START,"qualification_executed":False},error=True)
    raise SystemExit(code)
