"""Observe the exact33bc donor and actual new tools; no generation or qualification yet."""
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
def main():
    global TASK
    c.reset_clock(60)
    plan_raw,p=c.plan(HERE);environment=c.environment();manifest_raw,manifest=c.methods(HERE)
    map_raw,before,after=c.expected_map(HERE,p)
    c.require(sys.argv[1:] in (["--select-source"],["--prepare"]),"closed bootstrap action required")
    if sys.argv[1]=="--select-source":
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:stream.write("author_commit="+c.AUTHOR_COMMIT+"\n")
        c.remaining();c.notice({"status":"AUTHOR_PLAN_BOUND","author_commit":c.AUTHOR_COMMIT,
          "qualification_subject_tree":c.SUBJECT_TREE,"source_product_commit":None,"qualification_executed":False})
        c.remaining();return 0
    TASK=c.task_path();c.require(not TASK.exists(),"fresh independent qualification task required");c.mkdir(TASK)
    for name in ("evidence","frozen-inputs","methods","qualifications","home"):c.mkdir(TASK/name)
    c.OUT=c.mkdir(TASK/"evidence/preparation")
    c.create(TASK/"frozen-inputs/qualification-plan.json",plan_raw)
    c.create(TASK/"frozen-inputs/method-manifest.json",manifest_raw)
    c.create(TASK/"frozen-inputs/expected-source-manifest.json",map_raw)
    for name in manifest["methods"]:c.create(TASK/"methods"/name,c.regular(HERE/name)[0])
    donor=c.ordinary_dir(Path(os.environ["GITHUB_WORKSPACE"])/"source-author")
    c.ordinary_dir(donor/".git")
    c.require(not (donor/".git/objects/info/alternates").exists(),"unexpected donor object topology")
    donor_head=c.regular(donor/".git/HEAD",4096)[0];donor_index=c.regular(donor/".git/index",2*1024*1024)[0]
    c.require(donor_head==(c.AUTHOR_COMMIT+"\n").encode(),"actual detached33bc HEAD required")
    c.create(TASK/"frozen-inputs/donor-HEAD.bin",donor_head)
    c.create(TASK/"frozen-inputs/donor-index.bin",donor_index)
    selected=__import__("shutil").which("git");c.require(selected is not None,"actual Git absent")
    git=str(Path(selected).resolve(strict=True))
    tools={"python":c.binary(sys.executable),"git":c.binary(git)}
    versions={"python":sys.version}
    for name,argv in (("git",[git,"--version"]),("clang",["/usr/bin/clang-20","--version"]),
                     ("gcc",["/usr/bin/gcc","--version"]),("ld",["/usr/bin/ld","--version"]),
                     ("cargo",["cargo","--version"]),("rustc",["rustc","--version"])):
        selected=__import__("shutil").which(argv[0]);c.require(selected is not None,"actual tool absent: "+name)
        versions[name]=c.command([selected,*argv[1:]],donor,allow_stderr=True).decode()
        tools[name]=c.binary(selected)
        tools[name]["selected_command"]=selected
        tools[name]["scope"]="observed resolved launcher bytes; cold retains its own actual execution toolchain"
    c.require("clang version 20." in versions["clang"],"original qualified Clang20 required")
    private=c.OUT/"donor-private.index";c.create(private,donor_index)
    commit_raw=c.git(git,donor,["cat-file","commit",c.AUTHOR_COMMIT],index=private)
    c.require(hashlib.sha1(b"commit "+str(len(commit_raw)).encode()+b"\0"+commit_raw).hexdigest()==c.AUTHOR_COMMIT,
      "actual author commit identity differs")
    header=commit_raw.split(b"\n\n",1)[0].splitlines()
    c.require([x[5:].decode() for x in header if x.startswith(b"tree ")]==[c.AUTHOR_TREE]
      and [x[7:].decode() for x in header if x.startswith(b"parent ")]==[c.AUTHOR_PARENT],
      "actual author parent/tree differs")
    c.create(TASK/"frozen-inputs/author-commit.raw",commit_raw)
    c.require(c.git(git,donor,["write-tree"],index=private).decode().strip()==c.AUTHOR_TREE,
      "author donor index tree differs")
    c.require(c.stages(c.git(git,donor,["ls-files","--stage","-z"],index=private))==c.complete_stage_map(before),
      "actual complete3279 donor stage inventory differs")
    c.require(c.source_snapshot(donor,before)==before,"actual complete author source differs")
    controller=HERE.parent
    controller_head=c.git(git,controller,["rev-parse","HEAD"]).decode().strip()
    c.require(controller_head==environment["controller_commit"],"actual controller HEAD differs")
    controller_tree=c.git(git,controller,["rev-parse","HEAD^{tree}"]).decode().strip()
    controller_raw=c.git(git,controller,["cat-file","commit",controller_head])
    c.require(hashlib.sha1(b"commit "+str(len(controller_raw)).encode()+b"\0"+controller_raw).hexdigest()==controller_head,
      "actual raw controller commit differs")
    headers=controller_raw.split(b"\n\n",1)[0].splitlines()
    c.require([x[7:].decode() for x in headers if x.startswith(b"parent ")]==[c.AUTHOR_COMMIT],
      "controller is not the approved independent child of33bc")
    tree_raw=c.git(git,controller,["ls-tree","-rz",controller_tree])
    entries={}
    for part in tree_raw.split(b"\0"):
        if not part:continue
        meta,name=part.split(b"\t",1);mode,kind,sha=meta.split();name=name.decode()
        c.require(name not in entries and mode==b"100644" and kind==b"blob","controller entry differs")
        entries[name]=sha.decode()
    expected={"audit-controller/"+n:pin["git_blob"] for n,pin in manifest["methods"].items()}
    expected.update({"audit-controller/"+n:pin["git_blob"] for n,pin in manifest["sealed"].items()})
    expected[manifest["workflow"]["path"]]=manifest["workflow"]["git_blob"]
    expected["audit-controller/method-manifest.json"]=c.blob(manifest_raw)
    c.require(entries==expected and len(entries)==14,"independent controller-only14-file tree differs")
    c.create(c.OUT/"controller-commit.raw",controller_raw)
    c.create(c.OUT/"controller-tree.raw",tree_raw)
    c.require(c.regular(donor/".git/HEAD")[0]==donor_head
      and c.regular(donor/".git/index",2*1024*1024)[0]==donor_index,"read-only donor HEAD/index changed")
    for name in ("python","git"):
        c.require(c.binary(tools[name]["path"])=={k:tools[name][k] for k in ("path","bytes","sha256")},"tool changed")
    c.methods(HERE);c.require(c.regular(HERE/"qualification-plan.json")[0]==plan_raw,"plan changed")
    free=os.statvfs(TASK)
    space={"filesystem_available_bytes":free.f_bavail*free.f_frsize,
      "per_user_quota":"NOT_ESTABLISHED_BY_STATVFS","guarantee_of_future_space":False}
    c.require(space["filesystem_available_bytes"]>=2*1024*1024*1024,"insufficient observed output space")
    initial={"schema":"hepta.audit.unified65-initial-source-binding.v1","status":"OBSERVED",
      "scope":"ACTUAL_NEW_HOST_BINDING_NOT_GENERATION_OR_QUALIFICATION",
      "task":str(TASK),"author":p["author"],"subject":p["subject"],"source":str(donor),
      "donor_head":c.art(TASK/"frozen-inputs/donor-HEAD.bin"),
      "donor_index":c.art(TASK/"frozen-inputs/donor-index.bin"),
      "source_manifest":c.art(TASK/"frozen-inputs/expected-source-manifest.json"),
      "controller_commit":controller_head,"controller_tree":controller_tree,
      "environment":environment,"tools":tools,"tool_versions":versions,"observed_space":space,
      "plan":c.art(TASK/"frozen-inputs/qualification-plan.json"),
      "method_manifest":c.art(TASK/"frozen-inputs/method-manifest.json"),
      "source_product_commit":None,"source_tests_executed":0,
      "native_module_tests_executed":0,"cold_executed":False,"solver_executed":False}
    c.remaining();c.create(TASK/"evidence/initial-source.json",c.wire(initial))
    summary={"schema":"hepta.audit.unified65-bootstrap.v1","status":"OBSERVED",
      "initial":c.art(TASK/"evidence/initial-source.json"),"commands":c.COMMANDS,
      "seconds":time.monotonic()-START,"qualification_pass":False}
    c.create(c.OUT/"summary.json",c.wire(summary))
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:stream.write("initial_sha256="+summary["initial"]["sha256"]+"\n")
    c.notice({"status":"OBSERVED","initial_sha256":summary["initial"]["sha256"],
      "seconds":summary["seconds"],"qualification_pass":False})
    c.remaining();return 0
if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as e:
        failure={"status":"FAIL","scope":"BOOTSTRAP","error_type":type(e).__name__,
          "error":str(e),"traceback":traceback.format_exc(),"commands":c.COMMANDS,
          "seconds":time.monotonic()-START,"qualification_pass":False}
        if c.OUT is not None and c.OUT.is_dir() and not (c.OUT/"failure.json").exists():
            c.create(c.OUT/"failure.json",c.wire(failure))
        c.notice({"status":"FAIL","scope":"BOOTSTRAP","error_type":type(e).__name__,
          "full_diagnostic":None if c.OUT is None or not (c.OUT/"failure.json").is_file()
            else c.art(c.OUT/"failure.json"),"qualification_pass":False})
    raise SystemExit(code)
