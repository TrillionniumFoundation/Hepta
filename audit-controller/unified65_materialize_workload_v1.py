"""One fresh byte-exact source materialization for new qualification, not a metadata replay."""
from __future__ import annotations
import hashlib,importlib.util,json,os,subprocess,sys,time,traceback
from pathlib import Path
START=time.monotonic();BPATH=Path(sys.argv[1]);BRAW=BPATH.read_bytes()
if hashlib.sha256(BRAW).hexdigest()!=sys.argv[2]:raise SystemExit("materialization binding SHA differs")
B=json.loads(BRAW);OUT=Path(B["output"])
context=Path(B["context"]);context_raw=context.read_bytes()
if hashlib.sha256(context_raw).hexdigest()!=B["context_sha256"]:raise SystemExit("closed helper differs")
spec=importlib.util.spec_from_file_location("unified65_materialize_context",context)
c=importlib.util.module_from_spec(spec);sys.modules[spec.name]=c;spec.loader.exec_module(c)
c.OUT=OUT

def owned_command(argv,cwd,env=None,limit=30,input_bytes=None,allow_stderr=False):
    """Original30/15-second command capture with a3-second drain, inside owner180."""
    c.require(type(argv) is list and argv and all(type(x) is str and x and "\0" not in x for x in argv),
      "explicit original command required")
    c.require(input_bytes is None or type(input_bytes) is bytes and len(input_bytes)<=16*1024*1024,
      "bounded exact stdin required")
    number=len(c.COMMANDS);started=time.monotonic();timeout=c.remaining(limit)
    child=subprocess.Popen(argv,cwd=cwd,env=env,
      stdin=subprocess.PIPE if input_bytes is not None else subprocess.DEVNULL,
      stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
    timed_out=False;stdout=b"";stderr=b""
    try:
        stdout,stderr=child.communicate(input=input_bytes,timeout=max(0.001,timeout-(time.monotonic()-started)))
    except subprocess.TimeoutExpired as error:
        timed_out=True
        if error.output is not None:stdout=error.output
        if error.stderr is not None:stderr=error.stderr
        if child.poll() is None:child.kill()
        try:
            stdout,stderr=child.communicate(timeout=3)
        except subprocess.TimeoutExpired as error:
            if error.output is not None:stdout=error.output
            if error.stderr is not None:stderr=error.stderr
            c.create(OUT/("command-%03d.stdout"%number),stdout)
            c.create(OUT/("command-%03d.stderr"%number),stderr)
            raise RuntimeError("materialization child capture incomplete; original whole owner must reclaim")
    finally:
        c.COMMANDS.append({"argv":argv,"cwd":str(cwd),"timeout_seconds":timeout,"timed_out":timed_out,
          "returncode":child.returncode,"seconds":time.monotonic()-started,
          "stdin_bytes":len(input_bytes) if input_bytes is not None else None,
          "stdin_sha256":c.sha(input_bytes) if input_bytes is not None else None})
    out=OUT/("command-%03d.stdout"%number);err=OUT/("command-%03d.stderr"%number)
    c.create(out,stdout);c.create(err,stderr)
    c.COMMANDS[-1].update(stdout=c.art(out),stderr=c.art(err))
    c.require(not timed_out and child.returncode==0 and (allow_stderr or not stderr),
      "original bounded materialization command failed")
    c.remaining();return stdout

def owned_git(binary,source,args,index=None,input_bytes=None,limit=15):
    env=dict(os.environ,GIT_OPTIONAL_LOCKS="0",GIT_NO_REPLACE_OBJECTS="1",PYTHONDONTWRITEBYTECODE="1")
    if index is not None:env["GIT_INDEX_FILE"]=str(index)
    return owned_command([binary,"--no-replace-objects","-C",str(source),*args],source,env,
      limit=limit,input_bytes=input_bytes)
SUMMARY={"schema":"hepta.audit.unified65-materialization.v1","status":"failed",
  "scope":"NEW_QUALIFICATION_SOURCE_PREPARATION_NOT_OLD_METADATA_RERUN",
  "subject_tree":B["subject"]["tree"],"generation_commands":0,"generation_rounds":1,
  "source_tests_executed":0,"native_module_tests_executed":0,
  "native_compiler_executions":0,"cold_executed":False,"solver_executed":False,
  "qualification_pass":False,"actual_product_commit":None}
try:
    c.require(B["phase"]=="materialize" and B["qualification_seconds"]==180 and B["cleanup_seconds"]==3,
      "fixed materialization180+3 required")
    c.require(sys.flags.isolated==1 and sys.dont_write_bytecode,"isolated no-bytecode materialization required")
    request=json.loads(c.regular(OUT/"process-owner.json.request.json")[0])
    c.require(request["command"]==[sys.executable,"-I","-B",str(Path(__file__)),str(BPATH),sys.argv[2]]
      and request["cwd"]==B["source"] and request["qualification_seconds"]==180
      and request["cleanup_seconds"]==3 and request["implementation_sha256"]==B["owner_sha256"]
      and request["deadline_ns"]-request["started_ns"]==180_000_000_000,
      "original materialization owner request differs")
    c.DEADLINE=request["deadline_ns"]/1e9
    task=c.ordinary_dir(Path(B["task"]));donor=c.ordinary_dir(Path(B["source"]))
    c.ordinary_dir(donor/".git")
    raw_map=c.regular(Path(B["source_manifest"]["path"]),2*1024*1024)[0]
    c.require(c.record_bytes(raw_map)==B["subject"]["source_manifest"],"exact expected3284 source map differs")
    after=json.loads(raw_map);before={n:dict(r) for n,r in after.items()}
    for n,row in B["author_generated_before"].items():
        if row is None:before.pop(n)
        else:before[n]=row
    c.require(len(before)==3279 and sum(r["size"] for r in before.values())==85674995,
      "actual3279 author source map differs")
    c.require(c.source_snapshot(donor,before)==before,"author donor differs before materialization")
    head=c.regular(donor/".git/HEAD",4096)[0];index=c.regular(donor/".git/index",2*1024*1024)[0]
    c.require(head==(c.AUTHOR_COMMIT+"\n").encode() and c.sha(index)==B["donor_index_sha256"],
      "actual detached author donor HEAD/index changed")
    for row in B["methods"]:
        data=c.regular(Path(row["path"]))[0]
        c.require(len(data)==row["bytes"] and c.sha(data)==row["sha256"],"frozen materialization method changed")
    for name in ("python","git"):
        pin=B["tools"][name]
        c.require(c.binary(pin["path"])=={k:pin[k] for k in ("path","bytes","sha256")},"actual tool differs")
    git=B["tools"]["git"]["path"]
    source=c.mkdir(task/"Hepta-qualification-source")
    for name,row in sorted(before.items()):
        c.remaining()
        data=c.regular(donor/name)[0]
        c.require(c.record_bytes(data)=={"bytes":row["size"],"sha256":row["sha256"],"git_blob":row["git_blob"]},
          "donor changed while copying")
        target=source/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        c.ordinary_dir(target.parent);c.create(target,data);target.chmod(0o700 if row["mode"]=="100755" else 0o600)
    c.require(c.source_snapshot(source,before)==before,"private source copy differs")
    owned_command([git,"init","--quiet","--template=","--initial-branch=authoring/unified65-qualification-source",str(source)],
      task,limit=15)
    c.require(not (donor/".git/objects/info/alternates").exists(),"unexpected donor object topology")
    c.create(source/".git/objects/info/alternates",(str(donor/".git/objects")+"\n").encode())
    generated=[]
    for number,args in enumerate(B["generation_arguments"]):
        c.require(type(args) is list and args and all(type(x) is str and x for x in args),"fixed official generator argv required")
        marker=len(c.COMMANDS)
        owned_command([sys.executable,*args],source,limit=30,allow_stderr=True)
        generated.append({"position":number,"argv":[sys.executable,*args],"original_command":c.COMMANDS[marker]})
        SUMMARY["generation_commands"]=len(generated)
    c.require(len(generated)==9 and c.source_snapshot(source,after)==after,
      "nine official generators did not produce the exact original4ff0 subject")
    expected_stages=c.complete_stage_map(after)
    build_index=OUT/"candidate-build.index"
    owned_git(git,source,["read-tree","--empty"],index=build_index,limit=15)
    for name,pin in sorted(B["generated"].items()):
        data=c.regular(source/name)[0]
        c.require(c.record_bytes(data)=={"bytes":pin["size"],"sha256":pin["sha256"],"git_blob":pin["git_blob"]},
          "official derived file does not match the actual original output: "+name)
        observed=owned_git(git,source,["hash-object","-w","--stdin"],index=build_index,input_bytes=data,limit=15).decode().strip()
        c.require(observed==pin["git_blob"],"fresh object storage returned different bytes")
    entries=b"".join((row["mode"]+" "+row["git_blob"]+"\t"+name).encode()+b"\0"
      for name,row in sorted(after.items()))
    c.create(OUT/"candidate-index-info.bin",entries)
    owned_git(git,source,["update-index","-z","--index-info"],index=build_index,input_bytes=entries,limit=15)
    c.require(c.stages(owned_git(git,source,["ls-files","--stage","-z"],index=build_index,limit=15))==expected_stages,
      "all3284 deterministic stage entries differ")
    tree=owned_git(git,source,["write-tree"],index=build_index,limit=15).decode().strip()
    c.require(tree==c.SUBJECT_TREE,"actual complete materialized Git tree differs")
    index_raw=c.regular(build_index,2*1024*1024)[0];c.create(source/".git/index",index_raw)
    patch=owned_git(git,source,["diff","--cached","--binary","--full-index",c.AUTHOR_TREE],index=build_index,limit=15)
    c.create(OUT/"candidate-generated.patch",patch)
    names=owned_git(git,source,["diff","--cached","--name-only","-z",c.AUTHOR_TREE],index=build_index,limit=15)
    c.require(names.endswith(b"\0") and [x.decode() for x in names.split(b"\0")[:-1]]==sorted(B["generated"]),
      "only the exact ten officially generated paths may differ from33bc")
    raw_head=c.regular(source/".git/HEAD",4096)[0]
    c.require(raw_head==c.HEAD_TEXT.encode(),"actual private unborn source identity differs")
    raw_git={"HEAD":c.art(source/".git/HEAD"),"index":c.art(source/".git/index")}
    c.create(OUT/"candidate-HEAD.bin",raw_head);c.create(OUT/"candidate-index.bin",index_raw)
    contract_raw=c.regular(source/"docs/HIA_SELFHOST_CORE_SUPPORT.json")[0]
    contract=json.loads(contract_raw)
    closure={**contract["source_identity"]["files"],"docs/HIA_SELFHOST_CORE_SUPPORT.json":c.sha(contract_raw)}
    c.require(len(closure)==1087 and all(after.get(n,{}).get("sha256")==h for n,h in closure.items()),
      "actual1086+self source closure differs")
    c.create(OUT/"actual-closure.json",c.wire(closure))
    c.require(c.source_snapshot(donor,before)==before and c.regular(donor/".git/HEAD")[0]==head
      and c.regular(donor/".git/index",2*1024*1024)[0]==index,"read-only author donor changed")
    c.require(c.source_snapshot(source,after)==after,"materialized source changed")
    c.same_raw_git(source,raw_git)
    for name in ("python","git"):
        pin=B["tools"][name]
        c.require(c.binary(pin["path"])=={k:pin[k] for k in ("path","bytes","sha256")},"tools changed")
    for row in B["methods"]:
        data=c.regular(Path(row["path"]))[0]
        c.require(len(data)==row["bytes"] and c.sha(data)==row["sha256"],"method changed after materialization")
    c.require(c.regular(BPATH)[0]==BRAW,"materialization binding changed")
    prepared={"schema":"hepta.audit.unified65-materialized-source.v1","status":"PREPARED",
      "scope":"BYTE_EXACT_SOURCE_READY_FOR_NEW_QUALIFICATION",
      "task":str(task),"source":str(source),"subject":B["subject"],
      "source_tree":tree,"source_files":3284,"source_bytes":86819881,
      "source_manifest":B["source_manifest"],"source_physical_modes":{"100644":0o600,"100755":0o700},
      "raw_git":raw_git,"patch_sha256":c.sha(patch),"source_head_raw":raw_head.decode(),
      "source_head_kind":"unborn_source_export","actual_product_commit":None,
      "source_author_checkout":B["author"],"published_base":c.AUTHOR_COMMIT,"base_tree":c.AUTHOR_TREE,
      "environment":B["environment"],"tools":B["tools"],"tool_versions":B["tool_versions"],
      "plan":B["plan"],"method_manifest":B["method_manifest"],
      "methods_directory":str(task/"methods"),"expected_source_closure":1087,
      "source_selectors":B["source_selectors"],"source_copy_hardlinks":False,"git_add_used":False,
      "deterministic_stage_count":3284,"materialization_summary_will_require_owned_terminal":True,
      "generation_commands":generated,"original_metadata":B["original_metadata"],
      "metadata_qualification_inherited":False,"formal_exact_HEAD_still_pending":True,
      "source_tests_executed":0,"native_module_tests_executed":0,"cold_executed":False,
      "solver_executed":False,"qualification_pass":False}
    c.remaining();c.create(OUT/"prepared-source.json",c.wire(prepared))
    SUMMARY.update(status="passed",donor_unchanged=True,materialized_source_unchanged=True,
      source_files=3284,source_bytes=86819881,source_manifest=B["source_manifest"],
      source_export_head=raw_head.decode(),actual_product_commit=None,
      prepared_source=c.art(OUT/"prepared-source.json"),derived={n:after[n] for n in sorted(B["generated"])},
      original_generations=generated,deterministic_index=True)
except BaseException as e:
    SUMMARY.update(status="failed",error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc())
finally:
    SUMMARY.update(binding_sha256=hashlib.sha256(BRAW).hexdigest(),commands=c.COMMANDS,seconds=time.monotonic()-START)
    if c.DEADLINE is not None and time.monotonic()>=c.DEADLINE:SUMMARY.update(status="failed",deadline_exceeded=True)
    c.create(OUT/"qualification-summary.json",c.wire(SUMMARY))
    print(json.dumps({k:SUMMARY.get(k) for k in ("status","scope","generation_commands","seconds","error_type","error")},sort_keys=True),flush=True)
    if c.DEADLINE is not None and time.monotonic()>=c.DEADLINE:SUMMARY["status"]="failed"
raise SystemExit(0 if SUMMARY["status"]=="passed" else 1)
