"""Read all original source regeneration evidence and every committed source byte."""
import base64,hashlib,io,json,os,pathlib,signal,stat,subprocess,time,urllib.error,urllib.parse,urllib.request,zipfile
REPO="TrillionniumFoundation/Hepta"
HEAD="2b5f6a2f77bfc5b34b4d5804b2153eb53313fcdb";RUN=47137592617;JOB=144363850049
SOURCE="1459543db05885e62075aa5b57fc7fa7b5a982d8";SOURCE_TREE="37a9c7d563972663d68dde7872c9362461f72a30"
ART={"id":15743670760,"name":"combined-original-source-prerequisites","bytes":2919461,"sha256":"33ec74ac60070bc5dbb0938c469cfb1f72b0d9095f616a863db0ef18b35f95ba"}
WORKFLOW_PIN={"bytes":16662,"sha256":"0867e35d3aeba1e00b75fd9b6acbc3d498ccd64115356f9aa43dd593f075502f"}
WORKFLOW_BLOB="41ccbb83396b54d8eece5f810f5f97a2b9f38f34"
ENTRIES_PIN={"bytes":2649,"sha256":"5e4f53de46845aec5f5ea01bb2d13bf8abc0b6dae65d0094081c60cb73c7c5d9"}
PRODUCT_BEFORE={"bytes":2763299,"sha256":"05b4c23344465c0a321ca9ca6c89bc7be59dd66315f6f73dc32c24dfaaa7960b"}
EFFECTS={"bytes":63955,"sha256":"e9667493de34b114570ea150747d79fd38ad3b6034471cd621672dd2dd3ab828"}
def need(ok,message):
    if not ok:raise ValueError(message)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def encoded(value):return (json.dumps(value,sort_keys=True,ensure_ascii=True)+"\n").encode()
def check():need(time.monotonic()<=deadline,"complete independent readback exceeded original 300 seconds")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def api(path,redirect=False):
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\r" in token or "\n" in token:raise ValueError("invalid credential")
    request=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-fixed-source-failure-readback"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
            if redirect or response.status!=200:raise ValueError("unexpected API response")
            raw=response.read(1048577)
            if len(raw)>1048576:raise ValueError("metadata cap exceeded")
            return json.loads(raw)
    except urllib.error.HTTPError as error:
        if redirect and error.code in (301,302,303,307,308):
            url=error.headers["Location"];p=urllib.parse.urlsplit(url);host=p.hostname or ""
            if not(p.scheme=="https" and p.username is None and p.password is None and p.port in (None,443) and not p.fragment):raise ValueError("invalid signed URL")
            if not(host.endswith((".blob.core.windows.net",".githubusercontent.com",".s3.amazonaws.com")) or host=="objects.githubusercontent.com"):raise ValueError("unexpected official storage")
            return url
        raise RuntimeError("GitHub API status "+str(error.code)) from None

def alarm(signum,frame):raise TimeoutError("complete independent readback deadline")
def pairs(rows):
    result={}
    for key,value in rows:
        need(key not in result,"duplicate original JSON field")
        result[key]=value
    return result
def parsed(raw):return json.loads(raw,object_pairs_hook=pairs)
def stamp(s):return [getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_uid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")]
started=time.monotonic();deadline=started+300;signal.signal(signal.SIGALRM,alarm);signal.alarm(300)
out=pathlib.Path(os.environ["RUNNER_TEMP"])/"unified-source-prerequisite-readback";out.mkdir(mode=0o700)
report={"schema":"hepta.unified-original-prerequisites-independent-readback.v1","status":"HOLD",
        "source":SOURCE,"source_tree":SOURCE_TREE,"run":RUN,"head":HEAD,"job":JOB,
        "budget_seconds":300,"product_or_original_tests_executed":False,"whole_native_or_installed_qualified":False}
try:
    meta=api("actions/artifacts/"+str(ART["id"]))
    need((meta["id"],meta["name"],meta["size_in_bytes"],meta["digest"],meta["expired"])==
         (ART["id"],ART["name"],ART["bytes"],"sha256:"+ART["sha256"],False),"complete immutable artifact metadata")
    need((meta["workflow_run"]["id"],meta["workflow_run"]["head_sha"])==(RUN,HEAD),"original source run identity")
    job=api("actions/jobs/"+str(JOB))
    need((job["run_id"],job["head_sha"],job["status"],job["conclusion"])==(RUN,HEAD,"completed","success"),"original job terminal")
    required=("Regenerate actual HIA sources","Run python -B tools/check_hia_core_only.py",
              "Run python -B tools/generate_hia_selfhost_contract.py --check",
              "Run python -B tests/test_hia_selfhost_language_coverage.py --generate-inventory","Run git diff --exit-code")
    for name in required:
        matched=[step for step in job["steps"] if step["name"]==name]
        need(len(matched)==1 and matched[0]["status"]=="completed" and matched[0]["conclusion"]=="success","original prerequisite entry incomplete")
    workflow=api("contents/.github/workflows/combined-source-original-gates.yml?ref="+HEAD)
    need(workflow["encoding"]=="base64" and workflow["sha"]==WORKFLOW_BLOB,"source workflow Git identity")
    workflow_raw=base64.b64decode(workflow["content"].replace("\n",""),validate=True)
    need(pin(workflow_raw)==WORKFLOW_PIN,"complete source workflow bytes")
    entries=(pathlib.Path(__file__).resolve().parents[2]/"original-workflow-entries.txt").read_bytes()
    need(pin(entries)==ENTRIES_PIN and workflow_raw.count(entries)==1,"entire unchanged original five entries")
    components=entries.split(b"for component in ",1)[1].split(b"; do",1)[0].split()
    need(len(components)==127 and len(set(components))==127,"entire original generator domain")
    url=api("actions/artifacts/"+str(ART["id"])+"/zip",True)
    with urllib.request.urlopen(url,timeout=20) as response:raw=response.read(ART["bytes"]+1)
    need(pin(raw)=={k:ART[k] for k in ("bytes","sha256")},"whole original ZIP")
    names={"original-prerequisite-product-custody/source-before.json",
           "original-prerequisite-product-custody/source-after.json",
           "original-prerequisite-execution-custody/source-before.json",
           "original-prerequisite-execution-custody/source-after.json",
           "original-prerequisite-execution-custody/original-generator-physical-effects.json"}
    contents={};members=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        need(len(archive.namelist())==5 and set(archive.namelist())==names,"exact five original evidence files")
        for item in archive.infolist():
            check();value=archive.read(item)
            need(len(value)==item.file_size and not item.is_dir() and stat.S_IFMT(item.external_attr>>16) in (0,stat.S_IFREG),"complete ordinary evidence member")
            contents[item.filename]=value
            members.append({"path":item.filename,**pin(value),"crc32":format(item.CRC,"08x"),"zip_mode":item.external_attr>>16})
    product=pathlib.Path(os.environ["GITHUB_WORKSPACE"])/"product"
    def git(*args):return subprocess.check_output(["git","-C",str(product),*args],timeout=min(30,max(.001,deadline-time.monotonic())))
    need(git("rev-parse","HEAD").decode().strip()==SOURCE and git("rev-parse","HEAD^{tree}").decode().strip()==SOURCE_TREE,"independent selected Git source")
    need(git("status","--porcelain=v1","--untracked-files=no")==b"","clean independent product")
    tree_raw=git("ls-tree","-rz","--full-tree",SOURCE);authority={}
    for entry in tree_raw.split(b"\0"):
        if not entry:continue
        meta_entry,name=entry.split(b"\t",1);mode,kind,sha=meta_entry.decode().split();name=name.decode("utf-8")
        need(kind=="blob" and mode in ("100644","100755") and name not in authority,"ordinary unique Git source")
        authority[name]={"git_blob":sha,"git_mode":mode}
    need(len(authority)==8595,"full actual source domain")
    snapshots={}
    for name,value in contents.items():
        if name.endswith("original-generator-physical-effects.json"):continue
        snapshot=parsed(value);files=snapshot["files"]
        need(snapshot["base"]==SOURCE and snapshot["candidate_overrides"]=={} and snapshot["file_count"]==8595
             and snapshot["total_bytes"]==563121248 and snapshot["original_product_qualified"] is False,"whole original source identity")
        need(set(files)==set(authority) and sum(row["bytes"] for row in files.values())==563121248,"complete source byte extent")
        for path,row in files.items():
            need(set(row)=={"bytes","sha256","git_blob","git_mode","identity"} and len(row["identity"])==8,"complete source row")
            need(all(row[k]==v for k,v in authority[path].items()),"snapshot differs from actual Git")
            identity=row["identity"]
            need(stat.S_ISREG(identity[2]) and identity[4]==1 and identity[5]==row["bytes"],"single regular physical source")
            need(("100755" if stat.S_IMODE(identity[2])&0o111 else "100644")==row["git_mode"],"physical Git mode")
        snapshots[name]=snapshot
    product_before=contents["original-prerequisite-product-custody/source-before.json"]
    need(pin(product_before)==PRODUCT_BEFORE and contents["original-prerequisite-product-custody/source-after.json"]==product_before,"whole original product eight-field identity unchanged")
    before=snapshots["original-prerequisite-execution-custody/source-before.json"]
    after=snapshots["original-prerequisite-execution-custody/source-after.json"]
    need({k:v for k,v in before.items() if k!="files"}=={k:v for k,v in after.items() if k!="files"},"original execution metadata")
    changes=[]
    for path in sorted(before["files"]):
        old=before["files"][path];new=after["files"][path]
        need({k:v for k,v in old.items() if k!="identity"}=={k:v for k,v in new.items() if k!="identity"},"all execution byte/Git/mode pins")
        if old["identity"]!=new["identity"]:
            changes.append({"path":path,"before":old["identity"],"after":new["identity"]})
    effects_raw=contents["original-prerequisite-execution-custody/original-generator-physical-effects.json"]
    effects=parsed(effects_raw)
    need(pin(effects_raw)==EFFECTS and effects=={"schema":"hepta.original-source-regeneration-effects.v1",
         "original_git_diff_gate_preserved":True,"execution_copy_only":True,
         "all_files_bytes_modes_git_unchanged":True,"changes":changes} and len(changes)==257,"all original generator effects exactly accounted")
    physical=snapshots["original-prerequisite-product-custody/source-before.json"]["files"]
    for path,row in physical.items():
        check();target=product/path
        fd=os.open(target,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            first=os.fstat(fd)
            need(stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_size==row["bytes"],"independent source descriptor")
            with os.fdopen(fd,"rb",closefd=False) as stream:data=stream.read(row["bytes"]+1)
            need(stamp(first)==stamp(os.fstat(fd))==stamp(target.lstat()),"independent source changed during complete read")
        finally:os.close(fd)
        need(pin(data)=={k:row[k] for k in ("bytes","sha256")} and
             hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==authority[path]["git_blob"],"independent whole source bytes/SHA/Git")
        need(("100755" if first.st_mode&0o111 else "100644")==authority[path]["git_mode"],"independent source execution mode")
    need(git("status","--porcelain=v1","--untracked-files=no")==b"","independent product remains clean")
    report.update(status="ALL_ORIGINAL_PREREQUISITES_AND_COMPLETE_SOURCE_CONFIRMED",official_artifact=meta,
                  whole_zip=pin(raw),complete_members=members,logical_bytes=sum(x["bytes"] for x in members),
                  original_five_entries=ENTRIES_PIN,original_generators=127,actual_complete_job=job,
                  original_generator_effects={**EFFECTS,"changed_file_identities":257},
                  original_product_all_eight_fields_unchanged=True,private_all_source_byte_mode_Git_pins_unchanged=True,
                  independent_all_source_files=8595,independent_all_source_bytes=563121248,
                  complete_Git_tree=pin(tree_raw),every_independent_actual_source_byte_read=True)
    check();report["elapsed_seconds"]=time.monotonic()-started;result=encoded(report)
    with (out/"readback.json").open("xb") as f:f.write(result);f.flush();os.fsync(f.fileno())
    check();need((out/"readback.json").read_bytes()==result,"whole published readback")
    print("PREREQUISITE_COMPLETE_READBACK "+result.decode().strip(),flush=True);check()
except BaseException as error:
    report.update(status="HOLD",error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-started)
    (out/"failure.json").write_bytes(encoded(report))
    print("PREREQUISITE_READBACK_HOLD "+json.dumps({k:report[k] for k in ("status","error_type","error","elapsed_seconds")}),flush=True)
    raise
finally:
    signal.alarm(0)
