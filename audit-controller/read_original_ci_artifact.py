"""Recover bounded original failure records from one of two fixed archives; never execute contents."""
from __future__ import annotations
import base64,hashlib,io,json,os,re,stat,sys,time,traceback,urllib.error,urllib.parse,urllib.request,zipfile
from pathlib import Path,PurePosixPath
REPOSITORY="TrillionniumFoundation/Hepta"
API="https://api.github.com"
START=time.monotonic()
DEADLINE=START+180.0
OUT=None
HTTP=[]
ORIGINALS=[]
FRAMED_RAW=0
STDOUT_BYTES=0
MAX_STDOUT_BYTES=1800*1024
MAX_FRAMED_RAW=512*1024
RESULT={"schema":"hepta.audit.failed-qualification-original-readback.v1","status":"INCOMPLETE",
  "scope":"READ_ONLY_FAILURE_ORIGINALS_NO_QUALIFICATION","qualification_status_recomputed":False,
  "new_tests":0,"new_native":0,"new_cold":0,"new_solver":0,
  "qualification_pass":False,"original_failure_reclassified":False,"original_log_full_read":False}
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
def safe(name):
    require(type(name) is str and name and "\0" not in name and "\\" not in name,
      "invalid exact member name")
    p=PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix()==name
      and all(x not in ("",".","..") for x in p.parts),"noncanonical exact member name")
    return name
def emit(label,value,final=False):
    global STDOUT_BYTES
    text=label+" "+json.dumps(value,sort_keys=True,separators=(",",":"))+"\n"
    count=len(text.encode("utf-8"))
    require(STDOUT_BYTES+count<=(MAX_STDOUT_BYTES if final else MAX_STDOUT_BYTES-65536),
      "bounded original failure readback stdout exceeded")
    sys.stdout.write(text);sys.stdout.flush();STDOUT_BYTES+=count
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
FIXED = json.loads(r'''{
  "typed-native6": {
    "schema": "hepta.audit.failed-qualification-original-readback-input.v1",
    "repository": "TrillionniumFoundation/Hepta",
    "run_attempt": 1,
    "published_source_commit": "9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1",
    "source_tree": "aecd65cf36d4d9ad3096b9f843591550da30e7f4",
    "expected_run_conclusion": "failure",
    "expected_job_conclusion": "failure",
    "case": "typed-native6",
    "run_id": 49056849391,
    "job_id": 150898896108,
    "run_head_sha": "7974d68b031475285fd615c43073d1a16795dd50",
    "run_head_tree": "5ee0dbf6995e1a41a433b085cc7e1d892d8d783d",
    "actual_checkout_commit": null,
    "actual_checkout_basis": "Original preparation/source/owner receipts unread; no observed source checkout asserted.",
    "artifact_id": 16657636733,
    "artifact_name": "hia-typed-owned-49056849391-1",
    "zip_bytes": 74361203,
    "zip_sha256": "52d0faf754eab31403bcd8fa040e8cc1f715c1d6c62f627de77ec0da91deeaff",
    "artifact_upload_step": "Retain complete original reports, full nested bytes and native subjects",
    "required_steps": [
      {
        "name": "Run original Source32 under 120 seconds plus 3 cleanup",
        "conclusion": "success"
      },
      {
        "name": "Run one fresh same-source official cold under 180 seconds plus 3 cleanup",
        "conclusion": "success"
      },
      {
        "name": "Run original Native6 under 150 command and 180 whole seconds plus 3 cleanup",
        "conclusion": "failure"
      },
      {
        "name": "Preserve original lifecycle results and bounded raw streams",
        "conclusion": "failure"
      },
      {
        "name": "Retain complete original reports, full nested bytes and native subjects",
        "conclusion": "success"
      }
    ],
    "members": [
      {
        "member": "evidence/phase-native6/failure.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/phase-native6/result.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/phase-native6/dispatch.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/phase-native6/transport-capture.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/phase-native6/entry.stdout",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/phase-native6/entry.stderr",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "methods/native6-binding-v1.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/binding-original.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/qualification-summary.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/owned-result.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/process-owner.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/process-owner.json.request.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/launcher-summary.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/workload.stdout",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/workload.stderr",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/native-test-result.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/selected-native-test-ids.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/native-command.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/native-controls.stdout",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/native-controls.stderr",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/native6-attempt01/fixture-retained/selection.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/prepared-source.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/preparation/summary.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/phase-source32/result.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/source32-attempt01/qualification-summary.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/source32-attempt01/owned-result.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/source32-attempt01/launcher-summary.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/phase-cold/result.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/cold-attempt01/summary.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "qualifications/cold-attempt01/command.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "evidence/collection/inline-originals.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      }
    ],
    "diagnostic_candidates": [
      "evidence/phase-native6/failure.json",
      "evidence/phase-native6/transport-capture.json",
      "qualifications/native6-attempt01/qualification-summary.json",
      "qualifications/native6-attempt01/native-test-result.json",
      "qualifications/native6-attempt01/native-controls.stderr"
    ]
  },
  "keyword-matrix": {
    "schema": "hepta.audit.failed-qualification-original-readback-input.v1",
    "repository": "TrillionniumFoundation/Hepta",
    "run_attempt": 1,
    "published_source_commit": "9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1",
    "source_tree": "aecd65cf36d4d9ad3096b9f843591550da30e7f4",
    "expected_run_conclusion": "failure",
    "expected_job_conclusion": "failure",
    "case": "keyword-matrix",
    "run_id": 49055460721,
    "job_id": 150894309120,
    "run_head_sha": "9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1",
    "run_head_tree": "aecd65cf36d4d9ad3096b9f843591550da30e7f4",
    "actual_checkout_commit": "15a4d0048a9f1cc47d56c05ad971ad89a2afad25",
    "actual_checkout_basis": "Original full log1adcc6c22d46183a8e12cf10a98e40c0135d90fa and Git GET in8360c336e0edd691ab9b06f9ddd3348b7ee984cc.",
    "artifact_id": 16657482490,
    "artifact_name": "hia-keyword-module-evidence",
    "zip_bytes": 66480815,
    "zip_sha256": "70c28d05856d82a232a878d278278618445645f8b9c4893adb6176202206f919",
    "artifact_upload_step": "Preserve keyword-module candidate evidence",
    "required_steps": [
      {
        "name": "Separate keyword-module native delivery controls",
        "conclusion": "success"
      },
      {
        "name": "Separate keyword-module generations and unchanged native matrix",
        "conclusion": "failure"
      },
      {
        "name": "Preserve keyword-module candidate evidence",
        "conclusion": "success"
      }
    ],
    "members": [
      {
        "member": "hia-keyword-bundle.json",
        "mode": "raw",
        "required": true,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/process-owner.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/process-owner.json.request.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/process-owner.json.stdout.log",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/process-owner.json.stderr.log",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/request.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/stdout.log",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/stderr.log",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/phase-index.json",
        "mode": "raw",
        "required": false,
        "max_bytes": 131072,
        "expected_sha256": null
      },
      {
        "member": "hia-keyword-bundle.evidence/qualification.json",
        "mode": "hash_only",
        "required": false,
        "max_bytes": 67108864,
        "expected_sha256": null
      }
    ],
    "diagnostic_candidates": [
      "hia-keyword-bundle.json",
      "hia-keyword-bundle.evidence/process-owner.json"
    ]
  }
}''')

def main():
    global OUT
    require(len(sys.argv)==3,"fixed reader input path and exact SHA required")
    input_path=Path(sys.argv[1]);input_raw=regular(input_path,1048576)
    require(sha(input_raw)==sys.argv[2],"reviewed original-artifact input differs")
    config=json.loads(input_raw)
    require(config["schema"]=="hepta.audit.failed-qualification-original-readback-input.v1"
      and config["binding_finalized"] is True and config["repository"]==REPOSITORY,
      "actual original run/artifact/source identity must be finalized before any request")
    require(os.environ.get("GITHUB_ACTIONS")=="true"
      and os.environ.get("GITHUB_REPOSITORY")==REPOSITORY
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")=="refs/heads/audit/typed-native-original-failures-a6095",
      "separate reviewed read-only controller branch required")
    require(sys.version_info[:3]==(3,14,10),"official Python3.14.10 pin required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
      "no native helper selection is used or silently cleared")
    for key in ("run_id","run_attempt","job_id","artifact_id","zip_bytes"):
        require(type(config[key]) is int and config[key]>0,"positive original identity/size required")
    fixed=FIXED.get(config.get("case"))
    require(type(fixed) is dict and all(config.get(k)==v for k,v in fixed.items()),
      "only the two exact original failed-artifact requests are permitted")
    require(config["zip_bytes"]<=80*1024*1024 and re.fullmatch("[0-9a-f]{64}",config["zip_sha256"]),
      "exact original ZIP identity required; maximum80MiB")
    for key in ("published_source_commit","run_head_sha","run_head_tree","source_tree"):
        require(type(config[key]) is str and re.fullmatch("[0-9a-f]{40}",config[key]),
          "exact original source/tree identity required")
    require(config["actual_checkout_commit"] is None or re.fullmatch("[0-9a-f]{40}",config["actual_checkout_commit"]),
      "known actual checkout commit or explicit unknown required")
    selections=config["members"]
    require(type(selections) is list and 1<=len(selections)<=256
      and len({safe(r["member"]) for r in selections})==len(selections),
      "unique explicitly reviewed member set required")
    for row in selections:
        require(row["mode"] in ("raw","hash_only") and type(row["required"]) is bool
          and type(row["max_bytes"]) is int and 0<=row["max_bytes"]<=67108864,
          "bounded raw/hash-only original member request required")
        require(row.get("expected_sha256") is None or re.fullmatch("[0-9a-f]{64}",row["expected_sha256"]),
          "invalid original expected member SHA")
    run=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"]
    require(run.isdecimal() and attempt.isdecimal(),"actual reader run identity required")
    root=Path(os.environ["RUNNER_TEMP"])
    require(root.is_absolute() and root.resolve()==root,"ordinary private reader temp required")
    OUT=root/("hepta-failed-qualification-readback-"+config["case"]+"-"+run+"-"+attempt)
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
    require(original_run["status"]=="completed" and original_job["status"]=="completed"
      and original_run["conclusion"]==config["expected_run_conclusion"]=="failure"
      and original_job["conclusion"]==config["expected_job_conclusion"]=="failure",
      "original run and job failures must remain failures")
    required_steps=[]
    for expected in config["required_steps"]:
        matches=[row for row in original_job["steps"] if row["name"]==expected["name"]]
        require(len(matches)==1 and matches[0]["status"]=="completed"
          and matches[0]["conclusion"]==expected["conclusion"],
          "fixed original step outcome differs")
        required_steps.append(matches[0])
    RESULT["original_required_steps"]=required_steps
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
    require(api_digest=="sha256:"+config["zip_sha256"],
      "authoritative artifact digest differs")
    head=api_get(prefix+"/git/commits/"+config["run_head_sha"],"original-run-head-commit",token)
    require(head["sha"]==config["run_head_sha"] and head["tree"]["sha"]==config["run_head_tree"],
      "original workflow head commit/tree differs")
    commits=[config["published_source_commit"]]
    if config["actual_checkout_commit"] is not None:commits.append(config["actual_checkout_commit"])
    commit_records={}
    for commit in dict.fromkeys(commits):
        record=head if commit==config["run_head_sha"] else api_get(
          prefix+"/git/commits/"+commit,"source-commit-"+commit,token)
        require(record["sha"]==commit and record["tree"]["sha"]==config["source_tree"],
          "reviewed expected product or prior-log checkout tree differs")
        commit_records[commit]={"commit":commit,"tree":record["tree"]["sha"]}
    RESULT.update(original_case=config["case"],original_run_head_sha=config["run_head_sha"],
      original_run_head_tree=config["run_head_tree"],expected_published_source=config["published_source_commit"],
      observed_actual_checkout_from_prior_log=config["actual_checkout_commit"],
      source_qualification_not_accepted_from_API_or_transport=True)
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
    raw_archive=regular(archive,80*1024*1024)
    require(len(raw_archive)==config["zip_bytes"] and sha(raw_archive)==config["zip_sha256"],
      "original complete ZIP changed before read-only selection")
    rows=[];raw_total=0;raw_files=ORIGINALS
    RESULT["members"]=rows
    with zipfile.ZipFile(io.BytesIO(raw_archive),"r") as bundle:
        entries=bundle.infolist()
        require(len(entries)<=100000,"original ZIP central-directory member bound exceeded")
        lookup={};directory=[]
        for info in entries:
            remaining()
            require(info.filename not in lookup and info.orig_filename==info.filename
              and len(info.filename.encode("utf-8"))<=2048,"duplicate, truncated or overlong original archive member")
            lookup[info.filename]=info
            directory.append({"member":info.filename,"directory":info.is_dir(),
              "declared_bytes":info.file_size,"compressed_bytes":info.compress_size,
              "crc32":info.CRC,"header_offset":info.header_offset,
              "compression":info.compress_type,"flag_bits":info.flag_bits,
              "external_attr":info.external_attr})
        directory_raw=wire({"schema":"hepta.audit.failed-original-central-observation.v1",
          "original_artifact_id":config["artifact_id"],"original_zip_sha256":config["zip_sha256"],
          "member_count":len(entries),"members":directory,
          "whole_archive_CRC_verified":False,"member_count_observed_not_predicted":True})
        require(len(directory_raw)<=8*1024*1024,"bounded central-directory observation exceeded")
        create(OUT/"central-directory-observation.json",directory_raw)
        RESULT["central_directory_observation"]={"reader_copy":"central-directory-observation.json",
          "bytes":len(directory_raw),"sha256":sha(directory_raw),"git_blob":blob(directory_raw),
          "member_count":len(entries),"framed_inline":False,"retained_artifact_only":True,
          "whole_archive_CRC_verified":False}

        selected_directory=[]
        for wanted in selections:
            info=lookup.get(wanted["member"])
            selected_directory.append({"member":wanted["member"],"present":info is not None,
              **({"declared_bytes":info.file_size,"compressed_bytes":info.compress_size,
                  "crc32":info.CRC,"directory":info.is_dir()} if info is not None else {})})
        RESULT["selected_directory_entries"]=selected_directory
        roots=sorted({info.filename.split("/",1)[0] for info in entries})
        require(len(roots)<=128,"bounded original archive root inventory exceeded")
        RESULT["observed_archive_roots"]=roots
        for index,wanted in enumerate(selections):
            remaining()
            name=wanted["member"];info=lookup.get(name)
            if info is None:
                rows.append({"member":name,"mode":wanted["mode"],"required":wanted["required"],
                  "present":False,"bytes_returned":False})
                continue
            kind=stat.S_IFMT(info.external_attr>>16)
            require(not info.is_dir() and kind in (0,stat.S_IFREG)
              and not info.flag_bits&1 and info.compress_type in (0,8)
              and 0<=info.file_size<=wanted["max_bytes"],
              "selected original member type/size is outside the reviewed scope")
            raw_total+=info.file_size if wanted["mode"]=="raw" else 0
            require(raw_total<=MAX_FRAMED_RAW,"selected original failure bytes exceed512KiB")
            output=OUT/"originals"/("%04d.bin"%index)
            output.parent.mkdir(mode=0o700,exist_ok=True)
            digest=hashlib.sha256()
            git=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0")
            count=0;destination=output.open("xb") if wanted["mode"]=="raw" else None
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
            if destination is not None:
                row["reader_copy"]=str(output.relative_to(OUT));raw_files.append((output,row))
            rows.append(row)
    missing=[r["member"] for r in rows if r["required"] and not r["present"]]
    diagnostic_present=any(r["present"] and r["member"] in config["diagnostic_candidates"]
      and r.get("bytes",0)>0 for r in rows)
    RESULT.update(status="COMPLETE" if not missing and diagnostic_present else "INCOMPLETE",
      diagnostic_original_present=diagnostic_present,root_cause_not_inferred=True,
      full_Source32_or_cold_or_Native6_acceptance=False,members=rows,
      missing_required=missing,archive_member_count=len(entries),selected_raw_bytes=raw_total,
      complete_original_zip_identity_verified=True,whole_archive_CRC_claimed=False,
      bytes_of_hash_only_members_returned=False,
      original_qualification_outcomes_are_not_reclassified=True)
    return raw_files,not missing and diagnostic_present
def frame_original(path,row,kind):
    global FRAMED_RAW
    remaining();raw=regular(path,MAX_FRAMED_RAW)
    FRAMED_RAW+=len(raw)
    require(FRAMED_RAW<=MAX_FRAMED_RAW,"all framed originals and API bytes exceed512KiB")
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
          error=re.sub(r"https?://\S+","<redacted-url>",str(error)),
          traceback=re.sub(r"https?://\S+","<redacted-url>",traceback.format_exc()))
    finally:
        RESULT.update(cooperative_transport_seconds=180,http=HTTP,
          original_qualification_status_recomputed=False,source_or_CI_mutations=0,
          original_ZIP_retained_only_at_its_authoritative_artifact_id=True,
          maximum_framed_raw_bytes=MAX_FRAMED_RAW,maximum_method_stdout_bytes=MAX_STDOUT_BYTES)
        if OUT is not None:
            # API originals and completed selected members only. No source is imported or run.
            try:
                expected_raw=sum(row["bytes"] for _,row in ORIGINALS)
                expected_raw+=sum(path.lstat().st_size for path in (OUT/"api").glob("*"))
                require(expected_raw<=MAX_FRAMED_RAW,"all completed original and API bytes exceed512KiB")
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
          transport_deadline_met=framed<DEADLINE)
        if not RESULT["transport_deadline_met"]:
            success=False
            RESULT.update(status="INCOMPLETE",deadline_exhausted=True)
        result_raw=wire(RESULT)
        if OUT is not None:create(OUT/"readback-result.json",result_raw)
        emit("HIA_FAILED_ORIGINAL_READBACK_RESULT",RESULT,final=True)
        # Final publication is sampled after every original frame and result flush.
        # Neither an earlier COMPLETE snapshot nor this marker replaces exit0.
        finished=time.monotonic()
        final_success=success and RESULT["status"]=="COMPLETE" and finished<DEADLINE
        emit("HIA_FAILED_ORIGINAL_READBACK_TERMINAL",{
          "schema":"hepta.audit.failed-original-transport-terminal.v1",
          "status":"COMPLETE" if final_success else "INCOMPLETE",
          "seconds":finished-START,"cooperative_transport_seconds":180,
          "result_sha256":sha(result_raw),"result_bytes":len(result_raw),
          "original_qualification_status_recomputed":False},final=True)
        success=final_success and time.monotonic()<DEADLINE
    raise SystemExit(0 if success else 1)
