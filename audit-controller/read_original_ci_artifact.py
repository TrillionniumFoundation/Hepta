"""Retain one exact original nested report; no source, producer, or qualification is run."""
from __future__ import annotations
import base64,hashlib,json,os,re,stat,sys,time,traceback,urllib.error,urllib.parse,urllib.request,zipfile
from pathlib import Path,PurePosixPath
REPOSITORY="TrillionniumFoundation/Hepta"
API="https://api.github.com"
START=time.monotonic()
DEADLINE=START+180.0
OUT=None
HTTP=[]
ORIGINALS=[]
INLINE_FRAMED_BYTES=0
NESTED_MEMBER="hia-cold.cold/qualification.json"
HISTORICAL_UPLOAD_ROOT="/home/runner/work/_temp"
RESULT={"schema":"hepta.audit.original-ci-artifact-nested-material.v1","status":"INCOMPLETE",
  "scope":"READ_ONLY_SINGLE_ORIGINAL_NESTED_MATERIAL","qualification_status_recomputed":False,
  "new_tests":0,"new_native":0,"new_cold":0,"new_solver":0}
os.umask(0o077)
def require(ok,message):
    if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def wire(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()
def remaining(seconds=10.0):
    left=min(seconds,DEADLINE-time.monotonic())
    require(left>0,"original-byte transport180-second cooperative deadline exhausted")
    return left
def create(path,data):
    path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open("xb") as stream:stream.write(data)
def regular(path,limit):
    path=Path(path);s=path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid()
      and not s.st_mode&0o022 and s.st_size<=limit,"owned bounded ordinary reader input required")
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as stream:
        a=os.fstat(stream.fileno());raw=stream.read(limit+1);b=os.fstat(stream.fileno())
    f=path.lstat()
    identity=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_uid,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    require(identity(s)==identity(a)==identity(b)==identity(f) and len(raw)==s.st_size,
      "reader input changed")
    return raw
def verify_retained_copy(path,expected_bytes,expected_sha256,expected_git_blob):
    """Re-read the owned raw copy in bounded chunks without parsing or normalizing it."""
    path=Path(path);before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.geteuid()
      and not before.st_mode&0o022 and before.st_size==expected_bytes
      and expected_bytes<=67108864,"owned bounded retained original required")
    digest=hashlib.sha256()
    git=hashlib.sha1(b"blob "+str(expected_bytes).encode()+b"\0")
    count=0
    identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as stream:
        opened=os.fstat(stream.fileno())
        while True:
            remaining();data=stream.read(min(65536,expected_bytes+1-count))
            if not data:break
            count+=len(data);require(count<=expected_bytes,"retained original grew during readback")
            digest.update(data);git.update(data)
        closed=os.fstat(stream.fileno())
    after=path.lstat()
    require(identity(before)==identity(opened)==identity(closed)==identity(after)
      and count==expected_bytes and digest.hexdigest()==expected_sha256
      and git.hexdigest()==expected_git_blob,"retained original size/digest/custody changed")
    remaining()
    return {"complete_raw_copy_readback":True,"bytes":count,"sha256":digest.hexdigest(),
      "git_blob":git.hexdigest(),"historical_continuous_custody_claimed":False}
def safe(name):
    require(type(name) is str and name and "\0" not in name and "\\" not in name,
      "invalid exact member name")
    p=PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix()==name
      and all(x not in ("",".","..") for x in p.parts),"noncanonical exact member name")
    return name
def emit(label,value):
    print(label+" "+json.dumps(value,sort_keys=True,separators=(",",":")),flush=True)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
OPENER=urllib.request.build_opener(NoRedirect())
def api_get(path,label,token):
    require(path.startswith("/repos/"+REPOSITORY+"/") and "?" not in path
      and "#" not in path and ".." not in path,"fixed repository API path required")
    url=API+path;record={"operation":"GET","api_path":path,"retry_count":0}
    HTTP.append(record);chunks=[];total=0
    request=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json",
      "Authorization":"Bearer "+token,"User-Agent":"Hepta-original-artifact-readback/1",
      "X-GitHub-Api-Version":"2022-11-28"})
    try:
        with OPENER.open(request,timeout=remaining()) as response:
            record["http_status"]=response.status
            require(response.status==200 and response.geturl()==url,"exact API response required")
            while True:
                remaining();part=response.read(min(65536,1048577-total))
                if not part:break
                chunks.append(part);total+=len(part)
                require(total<=1048576,"original API body exceeds1MiB")
        raw=b"".join(chunks);create(OUT/"api"/(label+".json"),raw)
        record.update(bytes=len(raw),sha256=sha(raw),complete=True)
        return json.loads(raw)
    except BaseException as error:
        raw=b"".join(chunks);create(OUT/"api"/(label+".partial"),raw)
        record.update(bytes=len(raw),sha256=sha(raw),complete=False,
          error_type=type(error).__name__,error=str(error))
        raise
def download(config,token):
    artifact_id=config["artifact_id"]
    path="/repos/"+REPOSITORY+"/actions/artifacts/"+str(artifact_id)+"/zip"
    url=API+path
    request=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json",
      "Authorization":"Bearer "+token,"User-Agent":"Hepta-original-artifact-readback/1",
      "X-GitHub-Api-Version":"2022-11-28"})
    record={"operation":"GET","api_path":path,"retry_count":0}
    HTTP.append(record)
    try:
        with OPENER.open(request,timeout=remaining()) as response:
            raise ValueError("expected the original artifact API302 response")
    except urllib.error.HTTPError as response:
        require(response.code==302,"original artifact API did not return302")
        location=response.headers.get("Location");require(type(location) is str,"missing artifact redirect")
        parsed=urllib.parse.urlsplit(location)
        require(parsed.scheme=="https" and parsed.hostname and parsed.port in (None,443)
          and not parsed.username and not parsed.password and not parsed.fragment,
          "ordinary authenticated-API-issued HTTPS artifact location required")
        require(any(parsed.hostname.endswith(suffix) and parsed.hostname!=suffix[1:]
          for suffix in (".blob.core.windows.net",".amazonaws.com")),
          "unexpected artifact storage host; do not broaden or follow another redirect")
        record.update(http_status=302,storage_host=parsed.hostname,
          signed_location_retained=False,authorization_forwarded=False)
    # The signed storage request deliberately has no Authorization header.
    target=OUT/"original-artifact.zip.partial"
    h=hashlib.sha256();total=0
    storage=urllib.request.Request(location,headers={"User-Agent":"Hepta-original-artifact-readback/1"})
    with target.open("xb") as stream:
        with OPENER.open(storage,timeout=remaining()) as response:
            require(response.status==200 and response.geturl()==location,"one fixed storage response required")
            length=response.headers.get("Content-Length")
            require(length is None or int(length)==config["zip_bytes"],"original ZIP HTTP length differs")
            while True:
                remaining();data=response.read(min(1048576,config["zip_bytes"]+1-total))
                if not data:break
                total+=len(data)
                require(total<=config["zip_bytes"],"original ZIP byte bound exceeded")
                h.update(data);stream.write(data)
    require(total==config["zip_bytes"] and h.hexdigest()==config["zip_sha256"],
      "complete original artifact ZIP size/digest differs")
    final=OUT/"original-artifact.zip";require(not final.exists(),"reader archive destination already exists")
    target.rename(final)
    record.update(downloaded_bytes=total,downloaded_sha256=h.hexdigest(),complete=True)
    return final
def main():
    global OUT
    require(len(sys.argv)==3,"fixed reader input path and exact SHA required")
    input_path=Path(sys.argv[1]);input_raw=regular(input_path,1048576)
    require(sha(input_raw)==sys.argv[2],"reviewed original-artifact input differs")
    config=json.loads(input_raw)
    require(config["schema"]=="hepta.audit.original-ci-artifact-nested-material-input.v1"
      and config["binding_finalized"] is True and config["repository"]==REPOSITORY,
      "actual original run/artifact/source identity must be finalized before any request")
    require(os.environ.get("GITHUB_ACTIONS")=="true"
      and os.environ.get("GITHUB_REPOSITORY")==REPOSITORY
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")=="refs/heads/audit/048-original-nested-material-a6095",
      "separate reviewed read-only controller branch required")
    require(sys.version_info[:3]==(3,14,10),"official Python3.14.10 pin required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
      "no native helper selection is used or silently cleared")
    for key in ("run_id","run_attempt","job_id","artifact_id","zip_bytes"):
        require(type(config[key]) is int and config[key]>0,"positive original identity/size required")
    require(config["zip_bytes"]<=1073741824 and re.fullmatch("[0-9a-f]{64}",config["zip_sha256"]),
      "exact original ZIP identity required; maximum1GiB")
    for key in ("published_source_commit","actual_checkout_commit","run_head_sha","source_tree"):
        require(type(config[key]) is str and re.fullmatch("[0-9a-f]{40}",config[key]),
          "exact original source/tree identity required")
    selections=config["members"]
    require(type(selections) is list and 1<=len(selections)<=256
      and len({safe(r["member"]) for r in selections})==len(selections),
      "unique explicitly reviewed member set required")
    require(len(selections)==1 and selections[0]["member"]==NESTED_MEMBER
      and selections[0]["mode"]=="artifact_only" and selections[0]["required"] is True
      and selections[0]["max_bytes"]==67108864
      and config["historical_upload_root"]==HISTORICAL_UPLOAD_ROOT,
      "only the fixed original nested report may be retained, with no path rewriting")
    for row in selections:
        require(row["mode"] in ("raw","hash_only","artifact_only") and type(row["required"]) is bool
          and type(row["max_bytes"]) is int and 0<=row["max_bytes"]<=67108864,
          "bounded original member request required")
        require(row.get("expected_sha256") is None or re.fullmatch("[0-9a-f]{64}",row["expected_sha256"]),
          "invalid original expected member SHA")
    run=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"]
    require(run.isdecimal() and attempt.isdecimal(),"actual reader run identity required")
    root=Path(os.environ["RUNNER_TEMP"])
    require(root.is_absolute() and root.resolve()==root,"ordinary private reader temp required")
    OUT=root/("hepta-048-original-nested-material-"+run+"-"+attempt)
    require(not OUT.exists(),"reader run output must be new")
    OUT.mkdir(mode=0o700)
    create(OUT/"input-original.json",input_raw)
    method_raw=regular(__file__,1048576)
    require(sha(method_raw)==config["method_sha256"],"frozen read-only method differs")
    create(OUT/"method-original.py",method_raw)
    token=os.environ.get("GH_READ_TOKEN")
    require(type(token) is str and token,"ordinary scoped GitHub Actions read token required")
    prefix="/repos/"+REPOSITORY
    original_run=api_get(prefix+"/actions/runs/"+str(config["run_id"])+"/attempts/"+
      str(config["run_attempt"]),"original-run-attempt",token)
    original_job=api_get(prefix+"/actions/jobs/"+str(config["job_id"]),"original-job",token)
    original_artifact=api_get(prefix+"/actions/artifacts/"+str(config["artifact_id"]),"original-artifact",token)
    require(original_run["id"]==config["run_id"] and original_run["run_attempt"]==config["run_attempt"]
      and original_run["head_sha"]==config["run_head_sha"]
      and original_run["repository"]["full_name"]==REPOSITORY,"original run/attempt/source binding differs")
    require(original_job["id"]==config["job_id"] and original_job["run_id"]==config["run_id"]
      and original_job["run_attempt"]==config["run_attempt"]
      and original_job["head_sha"]==config["run_head_sha"],"original job binding differs")
    upload_steps=[step for step in original_job["steps"] if step["name"]==config["artifact_upload_step"]]
    require(len(upload_steps)==1 and upload_steps[0]["status"]=="completed"
      and upload_steps[0]["conclusion"]=="success",
      "exact original job artifact-upload step did not complete successfully")
    RESULT["original_artifact_upload_step"]=upload_steps[0]
    require(original_artifact["id"]==config["artifact_id"]
      and original_artifact["name"]==config["artifact_name"]
      and original_artifact["size_in_bytes"]==config["zip_bytes"]
      and original_artifact["expired"] is False
      and original_artifact["workflow_run"]["id"]==config["run_id"]
      and original_artifact["workflow_run"]["head_sha"]==config["run_head_sha"],
      "original immutable artifact binding differs")
    api_digest=original_artifact.get("digest")
    require(api_digest is None or api_digest=="sha256:"+config["zip_sha256"],
      "authoritative artifact digest differs")
    commit_records={}
    for commit in dict.fromkeys((config["published_source_commit"],config["actual_checkout_commit"])):
        record=api_get(prefix+"/git/commits/"+commit,"source-commit-"+commit,token)
        require(record["sha"]==commit and record["tree"]["sha"]==config["source_tree"],
          "published/actual checkout trees differ from the reviewed source")
        commit_records[commit]={"commit":commit,"tree":record["tree"]["sha"]}
    RESULT.update(original_run_id=config["run_id"],original_run_attempt=config["run_attempt"],
      original_job_id=config["job_id"],original_job_status=original_job["status"],
      original_job_conclusion=original_job["conclusion"],
      original_run_status=original_run["status"],original_run_conclusion=original_run["conclusion"],
      source_commits=commit_records,source_tree=config["source_tree"],
      original_artifact_id=config["artifact_id"],original_artifact_name=config["artifact_name"],
      original_artifact_digest_available=api_digest is not None,
      expected_original_zip_bytes=config["zip_bytes"],expected_original_zip_sha256=config["zip_sha256"],
      reader_run_id=run,reader_run_attempt=attempt,reader_commit=os.environ["GITHUB_SHA"],
      authorization_scope="contents:read and actions:read; no repository/source/CI mutation")
    archive=download(config,token)
    require(archive.stat().st_size==config["zip_bytes"],"original ZIP changed")
    rows=[];raw_total=0;artifact_total=0;raw_files=ORIGINALS
    RESULT["members"]=rows
    with zipfile.ZipFile(archive,"r") as bundle:
        entries=bundle.infolist()
        require(len(entries)<=100000,"original ZIP central-directory member bound exceeded")
        lookup={}
        for info in entries:
            require(info.filename not in lookup,"duplicate original archive member")
            lookup[info.filename]=info
        for index,wanted in enumerate(selections):
            remaining()
            name=wanted["member"];info=lookup.get(name)
            if info is None:
                rows.append({"member":name,"mode":wanted["mode"],"required":wanted["required"],
                  "present":False,"bytes_returned":False})
                continue
            kind=stat.S_IFMT(info.external_attr>>16)
            require(not info.is_dir() and kind in (0,stat.S_IFREG)
              and not info.flag_bits&1 and info.file_size<=wanted["max_bytes"],
              "selected original member type/size is outside the reviewed scope")
            raw_total+=info.file_size if wanted["mode"]=="raw" else 0
            require(raw_total<=16777216,"selected original inline bytes exceed16MiB")
            artifact_only=wanted["mode"]=="artifact_only"
            if artifact_only:
                artifact_total+=info.file_size
                require(artifact_total<=67108864,"single retained nested member exceeds64MiB")
            output=(OUT/"retained-original-root"/name if artifact_only
                    else OUT/"originals"/("%04d.bin"%index))
            output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            partial=output.with_name(output.name+".partial") if artifact_only else output
            digest=hashlib.sha256()
            git=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0")
            count=0;destination=partial.open("xb") if wanted["mode"] in ("raw","artifact_only") else None
            try:
                with bundle.open(info,"r") as original:
                    while True:
                        remaining();data=original.read(min(65536,info.file_size+1-count))
                        if not data:break
                        count+=len(data);require(count<=info.file_size,"original member byte bound exceeded")
                        digest.update(data);git.update(data)
                        if destination is not None:destination.write(data)
            finally:
                if destination is not None:destination.close()
            require(count==info.file_size and (wanted.get("expected_sha256") is None
              or digest.hexdigest()==wanted["expected_sha256"]),"original selected member size/SHA differs")
            row={"member":name,"mode":wanted["mode"],"required":wanted["required"],"present":True,
              "bytes":count,"sha256":digest.hexdigest(),"git_blob":git.hexdigest(),
              "zip_crc32":info.CRC,"compressed_bytes":info.compress_size,
              "crc_checked_for_this_member":True,
              "expected_sha256_was_previously_bound":wanted.get("expected_sha256") is not None,
              "bytes_returned":wanted["mode"]=="raw"}
            if artifact_only:
                require(not output.exists(),"retained original final path must be new")
                partial.rename(output)
                row.update(reader_copy=str(output.relative_to(OUT)),
                  original_upload_root=HISTORICAL_UPLOAD_ROOT,
                  original_archive_member_path=HISTORICAL_UPLOAD_ROOT+"/"+name,
                  preserved_complete_raw_copy=True,inline_bytes_returned=False,
                  original_json_parsed=False,original_bytes_rewritten=False,
                  original_absolute_location_materialized=False,
                  retained_copy_readback=verify_retained_copy(output,count,digest.hexdigest(),git.hexdigest()))
            elif destination is not None:
                row["reader_copy"]=str(output.relative_to(OUT));raw_files.append((output,row))
            rows.append(row)
    missing=[r["member"] for r in rows if r["required"] and not r["present"]]
    RESULT.update(status="COMPLETE" if not missing else "INCOMPLETE",members=rows,
      missing_required=missing,archive_member_count=len(entries),selected_raw_bytes=raw_total,
      complete_original_zip_identity_verified=True,whole_archive_CRC_claimed=False,
      bytes_of_hash_only_members_returned=False,artifact_only_raw_bytes=artifact_total,
      selected_raw_inline_limit_bytes=16777216,artifact_only_raw_limit_bytes=67108864,
      original_absolute_locations_materialized=False,original_receipt_paths_rewritten=False,
      producer_bindings_resolved=False,artifact_upload_outcome_observed=False,
      original_qualification_outcomes_are_not_reclassified=True)
    return raw_files,not missing
def frame_original(path,row,kind):
    global INLINE_FRAMED_BYTES
    raw=regular(path,16777216)
    INLINE_FRAMED_BYTES+=len(raw)
    require(INLINE_FRAMED_BYTES<=16777216,"all inline original bytes exceed16MiB")
    require(len(raw)==row["bytes"] and sha(raw)==row["sha256"] and blob(raw)==row["git_blob"],
      "original reader copy changed before framing")
    header={"kind":kind,"reader_path":str(path.relative_to(OUT)),**row}
    emit("HIA_ORIGINAL_BYTES_BEGIN",header)
    for offset in range(0,len(raw),3072):
        remaining()
        chunk=raw[offset:offset+3072]
        emit("HIA_ORIGINAL_BYTES_CHUNK",{"reader_path":str(path.relative_to(OUT)),
          "offset":offset,"bytes":len(chunk),"base64":base64.b64encode(chunk).decode("ascii")})
    emit("HIA_ORIGINAL_BYTES_END",{**header,"complete":True})
if __name__=="__main__":
    success=False
    try:
        originals,success=main()
    except BaseException as error:
        RESULT.update(status="INCOMPLETE",error_type=type(error).__name__,
          error=str(error),traceback=traceback.format_exc())
    finally:
        RESULT.update(cooperative_transport_seconds=180,http=HTTP,
          original_qualification_status_recomputed=False,source_or_CI_mutations=0,
          original_ZIP_retained_only_at_its_authoritative_artifact_id=True)
        if OUT is not None:
            # Only small API originals are framed. The nested member is retained through the artifact, never inline.
            try:
                for path,row in ORIGINALS:frame_original(path,row,"selected-original-member")
                for path in sorted((OUT/"api").glob("*")):
                    raw=regular(path,1048576)
                    row={"bytes":len(raw),"sha256":sha(raw),"git_blob":blob(raw)}
                    frame_original(path,row,"original-read-only-api-response")
            except BaseException as error:
                success=False
                RESULT.update(status="INCOMPLETE",framing_error_type=type(error).__name__,
                  framing_error=str(error),framing_traceback=traceback.format_exc())
        framed=time.monotonic()
        RESULT.update(seconds=framed-START,elapsed_includes_all_original_byte_framing=True,
          transport_deadline_met=framed<DEADLINE,inline_original_bytes=INLINE_FRAMED_BYTES)
        if not RESULT["transport_deadline_met"]:
            success=False
            RESULT.update(status="INCOMPLETE",deadline_exhausted=True)
        result_raw=wire(RESULT)
        if OUT is not None:create(OUT/"readback-result.json",result_raw)
        emit("HIA_ORIGINAL_READBACK_RESULT",RESULT)
        # Final publication is sampled after every original frame and result flush.
        # Neither an earlier COMPLETE snapshot nor this marker replaces exit0.
        finished=time.monotonic()
        final_success=success and RESULT["status"]=="COMPLETE" and finished<DEADLINE
        emit("HIA_ORIGINAL_READBACK_TERMINAL",{
          "schema":"hepta.audit.original-ci-artifact-transport-terminal.v1",
          "status":"COMPLETE" if final_success else "INCOMPLETE",
          "seconds":finished-START,"cooperative_transport_seconds":180,
          "result_sha256":sha(result_raw),"result_bytes":len(result_raw),
          "original_qualification_status_recomputed":False})
        success=final_success and time.monotonic()<DEADLINE
    raise SystemExit(0 if success else 1)
