"""Prepare exact hosted source and true observed bindings; no qualification is run."""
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
PREPARED=None
def frozen_originals(payload,p,original_dir):
    value=json.loads(payload)
    c.require(value["schema"]=="hepta.audit.typed-hosted-original-metadata-bundle-input.v1"
      and value["filled"] is True and value["actual_controller_commit"]==c.META_COMMIT
      and value["actual_run_id"]==c.META_RUN and value["job_id"]==p["original_metadata"]["job_id"]
      and value["attempt"]==p["original_metadata"]["attempt"],"exact original metadata bundle differs")
    originals={};captures={}
    for row in value["files"]:
        name=row["name"];c.require(name in c.ORIGINALS and name not in originals,"unexpected original input file")
        raw=row["content"].encode("utf-8")
        c.require(c.record_bytes(raw)=={k:row[k] for k in ("bytes","sha256","git_blob")},"original byte identity differs")
        c.create(original_dir/name,raw);captures[name]=c.art(original_dir/name);originals[name]=json.loads(raw)
    c.require(set(originals)==set(c.ORIGINALS),"complete original metadata inputs required")
    commit=originals["controller-api.json"];run=originals["run-api.json"];jobs=originals["jobs-api.json"]
    c.require(commit["sha"]==c.META_COMMIT and commit["tree"]["sha"]==c.META_TREE
      and [x["sha"] for x in commit["parents"]]==[c.BASE],"original metadata controller identity differs")
    c.require(run["id"]==c.META_RUN and run["head_sha"]==c.META_COMMIT
      and run["run_attempt"]==p["original_metadata"]["attempt"]
      and run["status"]=="completed" and run["conclusion"]=="success","original metadata run was not success")
    c.require(set(jobs)=={"total_count","jobs"} and jobs["total_count"]==len(jobs["jobs"])
      and len({x["id"] for x in jobs["jobs"]})==len(jobs["jobs"]),"complete unique jobs collection required")
    selected=[x for x in jobs["jobs"] if x["id"]==p["original_metadata"]["job_id"]]
    c.require(len(selected)==1,"exact original metadata job absent")
    job=selected[0]
    c.require(job["run_id"]==c.META_RUN and job["name"]=="metadata"
      and job["status"]=="completed" and job["conclusion"]=="success","metadata job not originally successful")
    for name in ("Run original owned metadata boundaries, 180 seconds plus 3 cleanup",
                 "Preserve exact original metadata and all 16 publication files inline"):
        found=[x for x in job["steps"] if x["name"]==name]
        c.require(len(found)==1 and found[0]["status"]=="completed" and found[0]["conclusion"]=="success",
          "original metadata/collector step did not pass")
    f=originals["candidate-freeze.json"];s=originals["summary.json"]
    launch=originals["launcher-summary.json"];owner=originals["owned-result.json"]
    projection=originals["publication-projection.json"];source=originals["full-source-manifest.json"]
    deferred=originals["deferred-source-qualification.json"];loaded=originals["actual-loader-inventory.json"]
    c.require(s["status"]==launch["status"]=="PASS" and s["candidate"]==f and c.accepted_owner(owner,180)
      and launch["methods_unchanged"] is True and launch["method_before"]==launch["method_after"],
      "original metadata owner/summary was not PASS")
    for key,name in (("owned","owned-result.json"),("summary","summary.json")):
        row=launch[key];raw=c.regular(original_dir/name)[0]
        c.require(row["bytes"]==len(raw) and row["sha256"]==c.sha(raw),"original launcher artifact linkage differs")
    c.require(s["tests_executed"]==0 and s["compiler_executions"]==0
      and s["native_qualification"] is False and s["cold_qualification"] is False
      and s["solver_qualification"] is False and s["qualification_pass"] is False
      and s["generation_rounds"]==2 and s["generation_commands"]==6 and s["final_checker_commands"]==2
      and s["idempotent"] is True and s["core_import_closure_exact"] is True,
      "metadata is not source/native/cold qualification or original generation is incomplete")
    expected=sorted(p["authored_paths"]+p["derived_paths"])
    c.require(f["tree"]==p["product"]["tree"] and f["published_base_commit"]==c.BASE
      and f["published_base_tree"]==c.BASE_TREE and f["source_count"]==3237
      and f["source_bytes"]==p["product"]["source_bytes"] and f["closure_file_count"]==1040
      and f["changed_paths"]==expected and f["publication_paths"]==expected
      and f["unchanged_official_generated_paths"]==[] and f["patch"]["sha256"]==p["product"]["patch_sha256"],
      "actual published product does not bind original metadata")
    c.require(projection["candidate_tree"]==f["tree"] and projection["published_parent"]==c.BASE
      and projection["changed_paths"]==expected and projection["publication_paths"]==expected,
      "original exact16 publication differs")
    source_raw=c.regular(original_dir/"full-source-manifest.json")[0]
    c.require(c.record_bytes(source_raw)==p["product"]["source_manifest"]
      and f["source_manifest"]["bytes"]==len(source_raw) and f["source_manifest"]["sha256"]==c.sha(source_raw)
      and len(source)==3237 and sum(x["size"] for x in source.values())==p["product"]["source_bytes"],
      "original complete3237 source map differs")
    c.require(loaded["tests_executed"]==0 and loaded["rows"]==p["selectors"] and s["actual_loader"]==loaded["rows"],
      "actual original loader IDs/denominators differ")
    c.require(s["core_source_qualification"]==deferred and deferred["status"]=="DEFERRED_TO_ORIGINAL_SOURCE_CI"
      and deferred["result"]=="PENDING" and deferred["accepted_as_pass"] is False
      and deferred["executed_by_metadata"] is False and deferred["workflow"]==".github/workflows/hia-core.yml"
      and deferred["workflow_sha256"]==source[deferred["workflow"]]["sha256"]
      and deferred["command"]==["python","-B","tools/check_hia_core_only.py"],
      "original deferred Core status changed")
    return originals,captures

def main():
    global TASK,PREPARED
    c.reset_clock(60)
    plan_raw,p=c.plan(HERE);env=c.environment();manifest_raw,manifest=c.methods(HERE)
    c.require(sys.argv[1:] in (["--select-source"],["--prepare"]),"closed prepare action required")
    if sys.argv[1]=="--select-source":
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:
            stream.write("product_commit="+p["product"]["commit"]+"\n")
        c.remaining()
        print(json.dumps({"status":"PLAN_BOUND","product_commit":p["product"]["commit"],
          "product_tree":p["product"]["tree"],"qualification_executed":False},sort_keys=True),flush=True)
        c.remaining();return 0
    TASK=c.task_path();c.require(not TASK.exists(),"fresh independent hosted task required");c.mkdir(TASK)
    c.mkdir(TASK/"evidence");c.mkdir(TASK/"frozen-inputs");c.mkdir(TASK/"methods")
    c.mkdir(TASK/"original-metadata");c.mkdir(TASK/"qualifications")
    c.OUT=c.mkdir(TASK/"evidence/preparation")
    c.create(TASK/"frozen-inputs/qualification-plan.json",plan_raw)
    c.create(TASK/"frozen-inputs/method-manifest.json",manifest_raw)
    for name in manifest["methods"]:
        c.create(TASK/"methods"/name,c.regular(HERE/name)[0])
    envelope,payload=c.download_originals(p["original_metadata"]["originals_bundle"])
    c.create(TASK/"frozen-inputs/originals-envelope.json",envelope)
    c.create(TASK/"frozen-inputs/originals-bundle.json",payload)
    originals,captures=frozen_originals(payload,p,TASK/"original-metadata")
    source_map=originals["full-source-manifest.json"]
    donor=c.ordinary_dir(Path(os.environ["GITHUB_WORKSPACE"])/"source-typed")
    c.ordinary_dir(donor/".git");c.require(not (donor/".git/objects/info/alternates").exists(),
      "unexpected donor object database topology")
    donor_head=c.regular(donor/".git/HEAD",4096)[0];donor_index=c.regular(donor/".git/index",2*1024*1024)[0]
    c.require(donor_head==(p["product"]["commit"]+"\n").encode(),"actual detached published product HEAD required")
    c.create(TASK/"frozen-inputs/donor-HEAD.bin",donor_head)
    c.create(TASK/"frozen-inputs/donor-index.bin",donor_index)
    selected_git=__import__("shutil").which("git");c.require(selected_git is not None,"actual Git required")
    git=str(Path(selected_git).resolve(strict=True))
    tools={"python":c.binary(sys.executable),"git":c.binary(git)}
    versions={"python":sys.version}
    for name,argv in (("git",[git,"--version"]),("clang",["/usr/bin/clang-20","--version"]),
                      ("gcc",["/usr/bin/gcc","--version"]),("ld",["/usr/bin/ld","--version"]),
                      ("cargo",["cargo","--version"]),("rustc",["rustc","--version"])):
        selected=__import__("shutil").which(argv[0]);c.require(selected is not None,"actual selected tool absent: "+name)
        versions[name]=c.command([selected,*argv[1:]],donor,allow_stderr=True).decode("utf-8")
        tools[name]=c.binary(selected)
        tools[name]["selected_command"]=selected
        tools[name]["scope"]="resolved selected launcher bytes; original cold independently records reference compiler execution"
    c.require("clang version 20." in versions["clang"],"qualified Clang20 required")
    private=c.OUT/"donor-private.index";c.create(private,donor_index)
    commit_raw=c.git(git,donor,["cat-file","commit",p["product"]["commit"]],index=private)
    c.require(hashlib.sha1(b"commit "+str(len(commit_raw)).encode()+b"\0"+commit_raw).hexdigest()==p["product"]["commit"],
      "actual raw commit identity differs")
    header=commit_raw.split(b"\n\n",1)[0].splitlines()
    c.require([x[5:].decode() for x in header if x.startswith(b"tree ")]==[p["product"]["tree"]]
      and [x[7:].decode() for x in header if x.startswith(b"parent ")]==[c.BASE],"actual sole product parent/tree differs")
    c.create(TASK/"frozen-inputs/product-commit.raw",commit_raw)
    c.require(c.git(git,donor,["write-tree"],index=private).decode().strip()==p["product"]["tree"],
      "actual donor index tree differs")
    expected_stages={n:{"mode":r["mode"],"git_blob":r["git_blob"]} for n,r in source_map.items()}
    c.require(c.stages(c.git(git,donor,["ls-files","--stage","-z"],index=private))==expected_stages,
      "actual donor complete stages differ")
    before=c.source_snapshot(donor,source_map)
    candidate=c.mkdir(TASK/"Hepta-qualified-source")
    for name,row in sorted(source_map.items()):
        c.remaining();data,info=c.regular(donor/name)
        c.require(c.record_bytes(data)=={"bytes":row["size"],"sha256":row["sha256"],"git_blob":row["git_blob"]},
          "source changed during single-link copy")
        path=candidate/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        c.ordinary_dir(path.parent);c.create(path,data)
        path.chmod(0o700 if row["mode"]=="100755" else 0o600)
    c.command([git,"init","--quiet","--initial-branch=authoring/typed-scalar-module-integration-a6095-v1",str(candidate)],TASK)
    c.create(candidate/".git/objects/info/alternates",(str(donor/".git/objects")+"\n").encode())
    c.require(c.source_snapshot(candidate,source_map)==before,"independent source copy differs")
    build_index=c.OUT/"candidate-build.index"
    c.git(git,candidate,["read-tree","--empty"],index=build_index)
    index_input=b"".join((row["mode"]+" "+row["git_blob"]+"\t"+name).encode()+b"\0"
        for name,row in sorted(source_map.items()))
    c.create(c.OUT/"candidate-index-info.bin",index_input)
    c.git(git,candidate,["update-index","-z","--index-info"],index=build_index,input_bytes=index_input)
    c.require(c.stages(c.git(git,candidate,["ls-files","--stage","-z"],index=build_index))==expected_stages,
      "deterministic candidate stages differ")
    c.require(c.git(git,candidate,["write-tree"],index=build_index).decode().strip()==p["product"]["tree"],
      "complete candidate tree differs")
    index_raw=c.regular(build_index,2*1024*1024)[0];c.create(candidate/".git/index",index_raw)
    patch=c.git(git,candidate,["diff","--cached","--binary","--full-index",c.BASE_TREE],index=build_index)
    c.require(c.sha(patch)==p["product"]["patch_sha256"],"same-source original exact patch differs")
    c.create(c.OUT/"candidate.patch",patch)
    raw_head=c.regular(candidate/".git/HEAD",4096)[0]
    c.require(raw_head==c.HEAD_TEXT.encode(),"honest private source-export HEAD differs")
    raw_git={"HEAD":c.art(candidate/".git/HEAD"),"index":c.art(candidate/".git/index")}
    c.create(TASK/"frozen-inputs/candidate-HEAD.bin",raw_head)
    c.create(TASK/"frozen-inputs/candidate-index.bin",index_raw)
    source_raw=c.regular(TASK/"original-metadata/full-source-manifest.json")[0]
    c.create(TASK/"frozen-inputs/full-source-manifest.json",source_raw)
    contract_raw=c.regular(candidate/"docs/HIA_SELFHOST_CORE_SUPPORT.json")[0]
    contract=json.loads(contract_raw)
    closure={**contract["source_identity"]["files"],"docs/HIA_SELFHOST_CORE_SUPPORT.json":c.sha(contract_raw)}
    c.require(len(closure)==1040 and all(source_map.get(n,{}).get("sha256")==h for n,h in closure.items()),
      "actual complete source closure differs")
    c.require(c.source_snapshot(donor,source_map)==before
      and c.regular(donor/".git/HEAD")[0]==donor_head and c.regular(donor/".git/index")[0]==donor_index,
      "read-only donor source/HEAD/index changed")
    c.require(c.source_snapshot(candidate,source_map)==before,"new source changed after construction")
    c.same_raw_git(candidate,raw_git)
    for name in ("python","git"):
        c.require(c.binary(tools[name]["path"])=={k:tools[name][k] for k in ("path","bytes","sha256")},"tool changed")
    c.methods(HERE);c.require(c.regular(HERE/"qualification-plan.json")[0]==plan_raw,"plan changed")
    free=os.statvfs(TASK);space={"filesystem_available_bytes":free.f_bavail*free.f_frsize,
      "per_user_quota":"NOT_ESTABLISHED_BY_STATVFS","guarantee_of_future_space":False}
    c.require(space["filesystem_available_bytes"]>=2*1024*1024*1024,"insufficient observed hosted output space")
    PREPARED={"schema":"hepta.audit.typed-hosted-prepared-source.v1","status":"PREPARED",
      "scope":"FRESH_HOST_BINDING_NOT_QUALIFICATION","task":str(TASK),"source":str(candidate),
      "product":p["product"],"source_tree":p["product"]["tree"],"published_base":c.BASE,"base_tree":c.BASE_TREE,
      "source_files":3237,"source_bytes":p["product"]["source_bytes"],"source_manifest":c.art(TASK/"frozen-inputs/full-source-manifest.json"),
      "source_physical_modes":{"100644":0o600,"100755":0o700},"raw_git":raw_git,"patch_sha256":c.sha(patch),
      "source_head_raw":raw_head.decode(),"qualification_source_checkout_kind":"unborn_source_export",
      "donor":{"path":str(donor),"actual_detached_HEAD":donor_head.decode(),"commit":p["product"]["commit"],
        "tree":p["product"]["tree"],"index_sha256":c.sha(donor_index),"unchanged":True},
      "environment":env,"tools":tools,"tool_versions":versions,"observed_space":space,
      "plan":c.art(TASK/"frozen-inputs/qualification-plan.json"),"method_manifest":c.art(TASK/"frozen-inputs/method-manifest.json"),
      "original_metadata":captures,"original_metadata_bundle":c.art(TASK/"frozen-inputs/originals-bundle.json"),
      "actual_loader":originals["actual-loader-inventory.json"]["rows"],
      "core_source_qualification":originals["deferred-source-qualification.json"],
      "deferred_source_qualification":c.art(TASK/"original-metadata/deferred-source-qualification.json"),
      "methods_directory":str(TASK/"methods"),"expected_source_closure":1040,
      "source_copy_hardlinks":False,"git_add_used":False,"deterministic_stage_count":3237,
      "tests":0,"compiler":0,"cold":0,"native":0,"solver":0,"qualification_pass":False}
    c.remaining();c.create(TASK/"evidence/prepared-source.json",c.wire(PREPARED))
    result={"status":"PREPARED","prepared":c.art(TASK/"evidence/prepared-source.json"),
      "source_tree":p["product"]["tree"],"source_files":3237,"source_bytes":p["product"]["source_bytes"],
      "actual_environment":env,"commands":c.COMMANDS,"seconds":time.monotonic()-START,"qualification_pass":False}
    c.create(c.OUT/"summary.json",c.wire(result))
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:
        stream.write("prepared_sha256="+result["prepared"]["sha256"]+"\n")
    print(json.dumps({"status":"PREPARED","prepared_sha256":result["prepared"]["sha256"],
      "seconds":time.monotonic()-START,"qualification_pass":False},sort_keys=True),flush=True)
    c.remaining();return 0

if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as e:
        failure={"status":"FAILED","scope":"HOST_PREPARATION","error_type":type(e).__name__,
          "error":str(e),"traceback":traceback.format_exc(),"commands":c.COMMANDS,
          "seconds":time.monotonic()-START,"qualification_pass":False}
        if c.OUT is not None and c.OUT.is_dir() and not (c.OUT/"failure.json").exists():
            c.create(c.OUT/"failure.json",c.wire(failure))
        print(json.dumps(failure,sort_keys=True),flush=True)
    raise SystemExit(code)
