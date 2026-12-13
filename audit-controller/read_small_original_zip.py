"""Read bounded originals from one fixed Helper metadata artifact; never execute its contents."""
from __future__ import annotations
import time
START=time.monotonic()
DEADLINE=START+60.0
import base64,hashlib,io,json,os,re,stat,sys,traceback,urllib.error,urllib.parse,urllib.request,zipfile
from pathlib import Path,PurePosixPath
REPOSITORY=None
API="https://api.github.com"
OUT=None
HTTP=[]
RESULT={"schema":"hepta.audit.helper-bounded-original-result.v1","status":"INCOMPLETE",
  "scope":"READ_ONLY_FIXED_HELPER_ORIGINALS_NOT_QUALIFICATION","archive_decompressed":False,
  "archive_members_opened":0,"new_tests":0,"new_native":0,"new_cold":0,"new_solver":0,
  "new_producer":0,"original_qualification_status_recomputed":False,
  "metadata_output_accepted":False,"qualification_pass":False,"original_log_full_read":False}
os.umask(0o077)
def require(ok,message):
    if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def wire(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()
def remaining(seconds=10.0):
    left=min(seconds,DEADLINE-time.monotonic())
    require(left>0,"original-byte transport60-second cooperative deadline exhausted")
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
def emit(label,value,final=False):
    global STDOUT_BYTES
    text=label+" "+json.dumps(value,sort_keys=True,separators=(",",":"))+"\n"
    size=len(text.encode("utf-8"))
    limit=MAX_STDOUT_BYTES if final else MAX_STDOUT_BYTES-65536
    require(STDOUT_BYTES+size<=limit,"bounded reader stdout exhausted")
    sys.stdout.write(text);sys.stdout.flush();STDOUT_BYTES+=size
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

# This is a new exact-artifact readback scope. No old ZIP decoder policy is changed.
MAX_PROBE_RAW=512*1024
MAX_STDOUT_BYTES=1800*1024
MAX_CENTRAL_MEMBERS=1024
MAX_DECLARED_RAW=32*1024*1024
MAX_MEMBER_BYTES=16*1024*1024
RANGE_BYTES=1024*1024
PROBE_MEMBERS=(
 "evidence/transport/inline-originals.json",
 "evidence/metadata-attempt01/launcher-summary.json",
 "evidence/metadata-attempt01/summary.json",
 "evidence/metadata-attempt01/owned-result.json",
 "evidence/metadata-attempt01/process-owner.json",
 "evidence/metadata-attempt01/candidate-freeze.json",
 "evidence/metadata-attempt01/publication-projection.json",
 "evidence/metadata-attempt01/generated-authority.json",
 "evidence/metadata-attempt01/actual-loader-inventory.json",
 "evidence/metadata-attempt01/helper-module-component-capacity.json",
 "evidence/metadata-attempt01/deferred-source-qualification.json",
 "evidence/metadata-attempt01/metadata.stdout",
 "evidence/metadata-attempt01/metadata.stderr",
)
FRAMED_RAW=0
STDOUT_BYTES=0
def source_member_name(name,directory=False):
    require(type(name) is str and 0<len(name.encode("utf-8"))<=1024
      and "\0" not in name and "\\" not in name and not any(ord(c)<32 for c in name),
      "bounded ordinary ZIP member name required")
    logical=name[:-1] if directory and name.endswith("/") else name
    path=PurePosixPath(logical)
    require(logical and not path.is_absolute() and path.as_posix()==logical
      and all(part not in ("",".","..") for part in path.parts),
      "unsafe or noncanonical ZIP member name")
    return logical
def raw_identity(data):
    return {"bytes":len(data),"sha256":sha(data),"git_blob":blob(data)}
def frame(path,row,kind,raw_limit):
    global FRAMED_RAW
    remaining();raw=regular(path,raw_limit)
    require(raw_identity(raw)=={key:row[key] for key in ("bytes","sha256","git_blob")},
      "fixed reader copy changed before framing")
    FRAMED_RAW+=len(raw)
    require(FRAMED_RAW<=raw_limit,"aggregate original framing raw bound exceeded")
    header={"kind":kind,"reader_path":str(path.relative_to(OUT)),**row}
    emit("HIA_ORIGINAL_BYTES_BEGIN",header)
    for offset in range(0,len(raw),3072):
        remaining();chunk=raw[offset:offset+3072]
        emit("HIA_ORIGINAL_BYTES_CHUNK",{"reader_path":str(path.relative_to(OUT)),
          "offset":offset,"bytes":len(chunk),"base64":base64.b64encode(chunk).decode("ascii")})
    emit("HIA_ORIGINAL_BYTES_END",{**header,"complete":True})
def ranges_for(raw):
    return [{"index":i,"offset":offset,**raw_identity(raw[offset:offset+RANGE_BYTES])}
      for i,offset in enumerate(range(0,len(raw),RANGE_BYTES))]
def probe(raw):
    originals=[];rows=[];mapping={};logical_names=set();total=0
    with zipfile.ZipFile(io.BytesIO(raw),"r") as archive:
        entries=archive.infolist()
        RESULT["observed_archive_member_count"]=len(entries)
        require(1<=len(entries)<=MAX_CENTRAL_MEMBERS,"bounded central-directory observation exceeded")
        for info in entries:
            remaining();directory=info.is_dir()
            logical=source_member_name(info.filename,directory)
            require(info.orig_filename==info.filename and logical not in logical_names,
              "duplicate or truncated ZIP member name")
            logical_names.add(logical)
            require(not info.flag_bits&1 and info.compress_type in (0,8),
              "encrypted or unsupported ZIP member")
            filetype=stat.S_IFMT(info.external_attr>>16)
            require(filetype in (0,stat.S_IFDIR if directory else stat.S_IFREG),
              "ZIP symlink or special member refused")
            require(0<=info.file_size<=MAX_MEMBER_BYTES and info.compress_size>=0
              and 0<=info.header_offset<len(raw),"invalid declared member bounds")
            require(not directory or info.file_size==0,"directory with original payload refused")
            total+=info.file_size
            require(total<=MAX_DECLARED_RAW,"declared aggregate original raw bound exceeded")
            mapping[info.filename]=info
            rows.append({"member":info.filename,"directory":directory,
              "declared_bytes":info.file_size,"compressed_bytes":info.compress_size,
              "crc32":info.CRC,"compression":info.compress_type,"flag_bits":info.flag_bits,
              "header_offset":info.header_offset,"external_attr":info.external_attr,
              "CRC_verified":False,"original_bytes_read":False})
        inventory={"schema":"hepta.audit.helper-original-zip-central-observation.v1",
          "source":"complete fixed compressed ZIP, central directory only",
          "original_artifact_id":16658510626,"original_zip":raw_identity(raw),
          "member_count":len(entries),"declared_raw_bytes":total,
          "member_count_was_observed_not_predicted":True,"members":rows,
          "whole_archive_CRC_verified":False,"whole_archive_members_read":False}
        inventory_raw=wire(inventory)
        require(len(inventory_raw)<=128*1024,"bounded central-directory JSON exceeded")
        create(OUT/"central-directory-observation.json",inventory_raw)
        originals.append((OUT/"central-directory-observation.json",raw_identity(inventory_raw),
          "derived-central-directory-observation"))
        selected_raw=0;selected=[];missing=[]
        for index,name in enumerate(PROBE_MEMBERS):
            remaining();info=mapping.get(name)
            if info is None:
                missing.append(name);continue
            require(not info.is_dir() and info.file_size<=128*1024,
              "fixed initial original member exceeds128KiB; retain refusal")
            chunks=[];count=0
            with archive.open(info,"r") as stream:
                while True:
                    remaining();part=stream.read(min(65536,info.file_size+1-count))
                    if not part:break
                    count+=len(part);require(count<=info.file_size,"selected original member grew")
                    chunks.append(part)
            data=b"".join(chunks)
            require(count==info.file_size,"selected original member size differs")
            selected_raw+=len(data)
            require(selected_raw+len(inventory_raw)<=MAX_PROBE_RAW,
              "bounded initial original subset exceeds512KiB")
            path=OUT/"originals"/("%02d.bin"%index)
            create(path,data)
            row={"member":name,**raw_identity(data),"zip_crc32":info.CRC,
              "crc_checked_for_this_member":True,"reader_copy":str(path.relative_to(OUT))}
            selected.append(row);originals.append((path,row,"selected-original-member"))
        RESULT.update(archive_decompressed=bool(selected),archive_members_opened=len(selected),
          archive_member_count=len(entries),central_directory_identity=raw_identity(inventory_raw),
          selected_original_members=selected,missing_required_members=missing,
          whole_archive_CRC_verified=False,whole_archive_members_read=False,
          metadata_output_accepted=False,qualification_pass=False)
    range_raw=wire({"schema":"hepta.audit.helper-original-zip-ranges.v1",
      "original_artifact_id":16658510626,"original_zip":raw_identity(raw),
      "range_bytes":RANGE_BYTES,"ranges":ranges_for(raw)})
    create(OUT/"zip-range-observation.json",range_raw)
    originals.append((OUT/"zip-range-observation.json",raw_identity(range_raw),
      "derived-fixed-original-ZIP-range-observation"))
    return originals,not missing
def range_read(raw,config):
    index=config["range_index"];offset=config["range_offset"];length=config["range_length"]
    ranges=ranges_for(raw)
    require(type(index) is int and 0<=index<len(ranges),"fixed ZIP range index differs")
    actual=ranges[index]
    require(type(offset) is int and type(length) is int
      and actual["offset"]==offset and actual["bytes"]==length
      and re.fullmatch("[0-9a-f]{64}",config["range_sha256"] or "")
      and actual["sha256"]==config["range_sha256"],
      "previously observed fixed ZIP range binding differs")
    part=raw[offset:offset+length]
    path=OUT/"original-zip-range.bin";create(path,part)
    row={"range_index":index,"original_offset":offset,**raw_identity(part),
      "original_zip_bytes":len(raw),"original_zip_sha256":sha(raw),
      "original_artifact_id":16658510626,"complete_original_ZIP_returned":False}
    RESULT.update(range=row,archive_decompressed=False,archive_members_opened=0,
      zip_member_count=None,metadata_output_accepted=False,qualification_pass=False)
    return [(path,row,"exact-compressed-original-ZIP-range")],True

def main():
    global OUT,REPOSITORY
    require(len(sys.argv)==3,"fixed input path and exact reviewed SHA required")
    input_raw=regular(sys.argv[1],65536)
    require(sha(input_raw)==sys.argv[2],"reviewed carrier input differs")
    config=json.loads(input_raw)
    require(config["schema"]=="hepta.audit.helper-bounded-original-input.v1"
      and config["binding_finalized"] is True,"fixed material identity must be finalized")
    REPOSITORY=config["repository"]
    require(REPOSITORY in ("TrillionniumFoundation/Hepta","TrillionniumFoundation/hepta-runtime")
      and os.environ.get("GITHUB_ACTIONS")=="true"
      and os.environ.get("GITHUB_REPOSITORY")==REPOSITORY
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")==config["controller_ref"],
      "same-repository token and exact separate carrier branch required")
    require(config["controller_ref"]=="refs/heads/audit/helper-metadata-bounded-original-a6095",
      "fixed independently reviewed carrier ref required")
    require(sys.version_info[:3]==(3,14,10),"official parser runtime3.14.10 required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
      "no native selection is used or silently cleared")
    for key in ("run_id","run_attempt","job_id","artifact_id","zip_bytes"):
        require(type(config[key]) is int and config[key]>0,"exact positive original identity required")
    require(config["zip_bytes"]<=5242880 and re.fullmatch("[0-9a-f]{64}",config["zip_sha256"]),
      "one fixed complete original ZIP of at most5MiB required")
    require(re.fullmatch("[0-9a-f]{40}",config["head_sha"])
      and re.fullmatch("[0-9a-f]{40}",config["head_tree"]),"exact original controller commit/tree required")
    require(config["expected_run_conclusion"] in ("success","failure")
      and config["expected_job_conclusion"] in ("success","failure"),"preserve original completed outcome")
    steps=config["required_steps"]
    require(type(steps) is list and 2<=len(steps)<=8
      and len({r["name"] for r in steps})==len(steps)
      and all(type(r["name"]) is str and 0<len(r["name"])<=256
        and r["conclusion"] in ("success","failure") for r in steps),
      "fixed original step outcomes required")
    require({"name":config["upload_step"],"conclusion":"success"} in steps,
      "original artifact upload must be independently required to have succeeded")
    require(REPOSITORY=="TrillionniumFoundation/Hepta"
      and config["run_id"]==49057464552 and config["run_attempt"]==1
      and config["job_id"]==150900930569 and config["artifact_id"]==16658510626
      and config["zip_bytes"]==4542238
      and config["zip_sha256"]=="50dc149b24c6bf25f55eed22caf830ac4909af398e9be36f9061c4f0c09f84ac"
      and config["head_sha"]=="5714195b02ac093c3225a81a31b6a6d63925b2db"
      and config["head_tree"]=="8d276a1e058cd230de5a35b93f8b0a503e05db82"
      and config["artifact_name"]=="hia-helper-module-metadata-49057464552-1"
      and config["expected_run_conclusion"]==config["expected_job_conclusion"]=="success",
      "this reader has one exact original Helper artifact identity")
    require(config["read_mode"] in ("probe","zip-range"),"explicit reviewed read mode required")
    if config["read_mode"]=="probe":
        require(all(config[key] is None for key in
          ("range_index","range_offset","range_length","range_sha256")),
          "initial original probe may not select a compressed range")
    run=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"]
    require(run.isdecimal() and attempt.isdecimal(),"actual carrier run identity required")
    root=Path(os.environ["RUNNER_TEMP"])
    require(root.is_absolute() and root.resolve()==root,"ordinary private carrier temp required")
    OUT=root/("hepta-helper-bounded-original-"+run+"-"+attempt)
    require(not OUT.exists(),"new carrier output required");OUT.mkdir(mode=0o700)
    create(OUT/"input-original.json",input_raw)
    method_raw=regular(__file__,1048576)
    require(sha(method_raw)==config["method_sha256"],"frozen carrier method differs")
    create(OUT/"method-original.py",method_raw)
    token=os.environ.get("GH_READ_TOKEN")
    require(type(token) is str and token,"ordinary same-repository read token required")
    prefix="/repos/"+REPOSITORY
    original_run=api_get(prefix+"/actions/runs/"+str(config["run_id"])+"/attempts/"+
      str(config["run_attempt"]),"original-run-attempt",token)
    original_job=api_get(prefix+"/actions/jobs/"+str(config["job_id"]),"original-job",token)
    artifact=api_get(prefix+"/actions/artifacts/"+str(config["artifact_id"]),"original-artifact",token)
    commit=api_get(prefix+"/git/commits/"+config["head_sha"],"original-controller-commit",token)
    require(original_run["id"]==config["run_id"] and original_run["run_attempt"]==config["run_attempt"]
      and original_run["head_sha"]==config["head_sha"]
      and original_run["repository"]["full_name"]==REPOSITORY
      and original_run["status"]=="completed"
      and original_run["conclusion"]==config["expected_run_conclusion"],
      "original completed run identity/outcome differs")
    require(original_job["id"]==config["job_id"] and original_job["run_id"]==config["run_id"]
      and original_job["run_attempt"]==config["run_attempt"]
      and original_job["head_sha"]==config["head_sha"]
      and original_job["status"]=="completed"
      and original_job["conclusion"]==config["expected_job_conclusion"],
      "original completed job identity/outcome differs")
    actual_steps=[]
    for expected in steps:
        matches=[row for row in original_job["steps"] if row["name"]==expected["name"]]
        require(len(matches)==1 and matches[0]["status"]=="completed"
          and matches[0]["conclusion"]==expected["conclusion"],
          "original step outcome differs; do not upgrade failure")
        actual_steps.append(matches[0])
    require(artifact["id"]==config["artifact_id"] and artifact["name"]==config["artifact_name"]
      and artifact["size_in_bytes"]==config["zip_bytes"] and artifact["expired"] is False
      and artifact["workflow_run"]["id"]==config["run_id"]
      and artifact["workflow_run"]["head_sha"]==config["head_sha"]
      and artifact.get("digest")=="sha256:"+config["zip_sha256"],"exact original artifact API differs")
    require(commit["sha"]==config["head_sha"] and commit["tree"]["sha"]==config["head_tree"],
      "original controller commit/tree differs")
    RESULT.update(repository=REPOSITORY,original_run_id=config["run_id"],
      original_run_attempt=config["run_attempt"],original_job_id=config["job_id"],
      original_run_conclusion=original_run["conclusion"],original_job_conclusion=original_job["conclusion"],
      original_steps=actual_steps,original_head_sha=config["head_sha"],original_head_tree=config["head_tree"],
      original_artifact_id=config["artifact_id"],original_artifact_name=config["artifact_name"],
      original_zip_bytes=config["zip_bytes"],original_zip_sha256=config["zip_sha256"],
      carrier_run_id=run,carrier_run_attempt=attempt,carrier_commit=os.environ["GITHUB_SHA"],
      input_sha256=sha(input_raw),method_sha256=sha(method_raw))
    archive=download(config,token)
    raw=regular(archive,5242880)
    require(len(raw)==config["zip_bytes"] and sha(raw)==config["zip_sha256"],
      "complete original compressed ZIP changed before framing")
    RESULT.update(whole_original_zip_identity_verified=True,original_zip_git_blob=blob(raw),
      read_mode=config["read_mode"],original_qualification_outcome_unchanged=True)
    originals,complete=probe(raw) if config["read_mode"]=="probe" else range_read(raw,config)
    for path in sorted((OUT/"api").glob("*.json")):
        data=regular(path,1048576)
        originals.append((path,raw_identity(data),"original-read-only-api-response"))
    raw_limit=MAX_PROBE_RAW if config["read_mode"]=="probe" else RANGE_BYTES+128*1024
    require(sum(row["bytes"] for _,row,_ in originals)<=raw_limit,
      "all original and derived initial bytes exceed the fixed aggregate bound")
    for path,row,kind in originals:frame(path,row,kind,raw_limit)
    remaining()
    RESULT.update(status="COMPLETE" if complete else "INCOMPLETE",
      framing={"file_count":len(originals),"raw_bytes":FRAMED_RAW,"chunk_bytes":3072,
        "raw_limit":raw_limit,"method_stdout_limit":MAX_STDOUT_BYTES},
      original_API_bytes_retained_locally=True,artifact_upload_not_yet_observed=True,
      original_log_full_read=False,original_collector_receipt_full_read=config["read_mode"]=="probe" and complete)
    return complete
if __name__=="__main__":
    success=False
    try:
        success=main()
    except BaseException as error:
        RESULT.update(status="INCOMPLETE",error_type=type(error).__name__,
          error=re.sub(r"https?://\S+","<redacted-url>",str(error)),
          traceback=re.sub(r"https?://\S+","<redacted-url>",traceback.format_exc()))
    finally:
        sampled=time.monotonic()
        RESULT.update(seconds=sampled-START,cooperative_transport_seconds=60,http=HTTP,
          elapsed_includes_all_original_byte_framing=True,transport_deadline_met=sampled<DEADLINE,
          signed_download_location_retained=False,authorization_forwarded_to_storage=False)
        if sampled>=DEADLINE:success=False;RESULT.update(status="INCOMPLETE",deadline_exhausted=True)
        result_raw=wire(RESULT)
        try:
            if OUT is not None:create(OUT/"transport-result.json",result_raw)
            emit("HIA_HELPER_BOUNDED_ORIGINAL_RESULT",RESULT,final=True)
        except BaseException as error:
            success=False
            emit("HIA_HELPER_BOUNDED_ORIGINAL_PUBLICATION_ERROR",{"error_type":type(error).__name__},final=True)
        finished=time.monotonic()
        final_success=success and RESULT["status"]=="COMPLETE" and finished<DEADLINE
        emit("HIA_HELPER_BOUNDED_ORIGINAL_TERMINAL",{
          "schema":"hepta.audit.helper-bounded-original-terminal.v1",
          "status":"COMPLETE" if final_success else "INCOMPLETE",
          "seconds":finished-START,"cooperative_transport_seconds":60,
          "result_bytes":len(result_raw),"result_sha256":sha(result_raw),
          "original_qualification_status_recomputed":False},final=True)
        success=final_success and time.monotonic()<DEADLINE
    raise SystemExit(0 if success else 1)
