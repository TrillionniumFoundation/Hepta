"""Read one fixed slice of an actual generated source; never execute archive contents."""
from __future__ import annotations
import time
START=time.monotonic()
DEADLINE=START+60.0
import base64,binascii,hashlib,io,json,os,re,stat,sys,traceback,urllib.error,urllib.parse,urllib.request,zipfile
from pathlib import Path,PurePosixPath
REPOSITORY=None
API="https://api.github.com"
OUT=None
HTTP=[]
RESULT={"schema":"hepta.audit.unified-generated-member-slice-result.v1","status":"INCOMPLETE",
  "scope":"READ_ONLY_FIXED_GENERATED_SOURCE_SLICE_NOT_QUALIFICATION","archive_decompressed":False,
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

# A separate exact-artifact scope. All old readers and ZIP policies remain unchanged.
MAX_STDOUT_BYTES=448*1024
MAX_CENTRAL_MEMBERS=1024
MAX_DECLARED_RAW=32*1024*1024
MAX_MEMBER_BYTES=16*1024*1024
SLICE_BYTES=128*1024
MAX_RAW_RETURN=SLICE_BYTES+128*1024
EXPECTED_FILES=json.loads(r'''{
  "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json": {
    "git_blob": "81af8abc8d34b68e37b565eeba21c00e0fd7bd74",
    "mode": "100644",
    "sha256": "281c9c0c6f9c1d73e1df04d9f1663e790c54fe7df1f7be9f700f5b68f1e6a7a3",
    "size": 31153
  },
  "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json": {
    "git_blob": "0a4065ab187700eb01abb127c85b77d1e3930f69",
    "mode": "100644",
    "sha256": "53948f3e8db116fa5e9afb0448e28101cdfc8fa99620f6ffac93f3409e1fdfdd",
    "size": 331248
  },
  "docs/HIA_SELFHOST_CORE_SUPPORT.json": {
    "git_blob": "02124beab8a31a7ad23f3cf4b54ebc8bb698c76d",
    "mode": "100644",
    "sha256": "c800882f6ef93818e8ad6469b84f275efc4fa392a34f643a8354fc7f4937cc15",
    "size": 197068
  },
  "docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json": {
    "git_blob": "3c9a8a3dfc4d05714d8664f3bde9243bf27c4f40",
    "mode": "100644",
    "sha256": "977dfd515fb61acf7fd530542f12a899b89a97f769362cb0466675f7eb4201a2",
    "size": 176641
  },
  "examples/hia_bootstrap/agent_journal.hepta": {
    "git_blob": "11a15bae97b7771ee87278052c0dce0723d9868a",
    "mode": "100644",
    "sha256": "37f98d61838f8b141315b035570015b822b994877787cdb5beabe4074708f956",
    "size": 403953
  },
  "examples/hia_bootstrap/scalar_helper_module_object.hepta": {
    "git_blob": "a4ac6aac17f77d154258a77008238de8aa263af1",
    "mode": "100644",
    "sha256": "e2bb66eea8c3fe551d16795f536be7a95d0a2672fea703fbb3bf1e7d58be0bc0",
    "size": 266635
  }
}''')
INVENTORY_BASIS=json.loads(r'''{
  "repository": "TrillionniumFoundation/Hepta",
  "original_inventory_git_blob": "52695944aea33cf53cf83df8c93fdea0e7bea78e",
  "original_inventory_bytes": 2023,
  "original_inventory_sha256": "6dba57b71d65d98f303664c969a876122b14137b155995cddceae9909596bc54",
  "original_inventory_source": "e877 original generated-output-inventory.json",
  "de049_equal_source": "Root independently compared all six actual de049 and e877 inventory entries",
  "source_bodies_read": false,
  "qualification_pass": false
}''')
SLICE_PLAN=[]
for product_path in sorted(EXPECTED_FILES):
    size=EXPECTED_FILES[product_path]["size"]
    for offset in range(0,size,SLICE_BYTES):
        SLICE_PLAN.append({"index":len(SLICE_PLAN),"product_path":product_path,
          "member_offset":offset,"bytes":min(SLICE_BYTES,size-offset)})
require(len(EXPECTED_FILES)==6 and len(SLICE_PLAN)==15
  and sum(row["bytes"] for row in SLICE_PLAN)==1406698,"fixed actual source extents differ")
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
def validate_slice_binding(config):
    require(config["read_mode"]=="member-slice",
      "only the explicit fixed generated-source member-slice mode is allowed")
    require(config["generated_files"]==EXPECTED_FILES and config["slice_plan"]==SLICE_PLAN,
      "actual six-source inventory or deterministic uncompressed slice plan differs")
    require(config["inventory_basis"]==INVENTORY_BASIS,
      "original generated-output inventory identity differs")
    observed=config["central_observation"]
    require(type(observed) is dict and set(observed)=={
      "bytes","sha256","git_blob","member_count","declared_raw_bytes"},
      "one original complete central observation must be bound")
    require(type(observed["bytes"]) is int and 0<observed["bytes"]<=128*1024
      and re.fullmatch("[0-9a-f]{64}",observed["sha256"] or "")
      and re.fullmatch("[0-9a-f]{40}",observed["git_blob"] or "")
      and type(observed["member_count"]) is int and 1<=observed["member_count"]<=MAX_CENTRAL_MEMBERS
      and type(observed["declared_raw_bytes"]) is int
      and 0<=observed["declared_raw_bytes"]<=MAX_DECLARED_RAW,
      "actual central identity/counts are pending or invalid")
    require(re.fullmatch("[0-9a-f]{40}",config["original_zip_git_blob"] or ""),
      "actual complete original ZIP Git identity is pending")
    evidence=config["probe_evidence"]
    require(type(evidence) is dict and set(evidence)=={
      "carrier_commit","carrier_tree","run_id","job_id","raw_log_sha256","acceptance_receipt_git_blob"}
      and evidence["carrier_commit"]=="501eb5e2804cb3466040fd2b0587b17ceae88fc8"
      and evidence["carrier_tree"]=="7a4964c1422ba4dc227389d091263ebdd46909b2"
      and evidence["run_id"]==49088940944 and evidence["job_id"]==151000798566
      and re.fullmatch("[0-9a-f]{64}",evidence["raw_log_sha256"] or "")
      and re.fullmatch("[0-9a-f]{40}",evidence["acceptance_receipt_git_blob"] or ""),
      "independently accepted actual probe provenance is still pending")
    bindings=config["member_bindings"]
    require(type(bindings) is dict and set(bindings)==set(EXPECTED_FILES),
      "exact six actual member bindings are required")
    keys={"member","directory","declared_bytes","compressed_bytes","crc32",
      "compression","flag_bits","header_offset","external_attr","CRC_verified","original_bytes_read"}
    for path,expected in EXPECTED_FILES.items():
        binding=bindings[path]
        require(type(binding) is dict and set(binding)=={"member","central"}
          and type(binding["member"]) is str
          and (binding["member"]==path or binding["member"].endswith("/"+path))
          and source_member_name(binding["member"])==binding["member"],
          "the exact observed publication member is pending or differs")
        row=binding["central"]
        require(type(row) is dict and set(row)==keys
          and row["member"]==binding["member"] and row["directory"] is False
          and type(row["declared_bytes"]) is int and row["declared_bytes"]==expected["size"]
          and row["CRC_verified"] is False and row["original_bytes_read"] is False,
          "actual central member declaration is pending or differs")
        for field,maximum in (("compressed_bytes",6114690),("crc32",4294967295),
                              ("flag_bits",65535),("header_offset",6114689),
                              ("external_attr",4294967295)):
            require(type(row[field]) is int and 0<=row[field]<=maximum,
              "actual bounded central member field differs")
        require(type(row["compression"]) is int and row["compression"] in (0,8),
          "actual member compression differs")
    require(type(sys.argv[3]) is str and re.fullmatch("0|[1-9][0-9]*",sys.argv[3]),
      "one exact reviewed matrix slice index is required")
    index=int(sys.argv[3])
    require(0<=index<len(SLICE_PLAN),"slice index outside the fixed fifteen pieces")
    return SLICE_PLAN[index]

def member_slice(raw,config,selected):
    rows=[];mapping={};logical_names=set();total=0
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
        inventory={"schema":"hepta.audit.unified-original-zip-central-observation.v1",
          "source":"complete fixed compressed ZIP, central directory only",
          "original_artifact_id":16664690009,"original_zip":raw_identity(raw),
          "member_count":len(entries),"declared_raw_bytes":total,
          "member_count_was_observed_not_predicted":True,"members":rows,
          "whole_archive_CRC_verified":False,"whole_archive_members_read":False}
        inventory_raw=wire(inventory)
        require(len(inventory_raw)<=128*1024,"bounded central-directory JSON exceeded")
        create(OUT/"central-directory-observation.json",inventory_raw)
        expected_central=config["central_observation"]
        require(raw_identity(inventory_raw)=={
          key:expected_central[key] for key in ("bytes","sha256","git_blob")}
          and len(entries)==expected_central["member_count"]
          and total==expected_central["declared_raw_bytes"],
          "full current directory differs from the already observed exact original directory")
        actual_rows={row["member"]:row for row in rows}
        for path,binding in config["member_bindings"].items():
            require(actual_rows.get(binding["member"])==binding["central"],
              "one of the six actual original member bindings differs: "+path)
        path=selected["product_path"];expected=EXPECTED_FILES[path]
        member=config["member_bindings"][path]["member"];info=mapping[member]
        require(not info.is_dir() and info.file_size==expected["size"],
          "selected complete member extent differs from original inventory")
        offset,length=selected["member_offset"],selected["bytes"]
        require(0<=offset<info.file_size and 0<length<=SLICE_BYTES
          and length<=info.file_size-offset,
          "exact uncompressed original member slice differs")
        target=OUT/"selected-original-member.bin.partial"
        digest=hashlib.sha256()
        git=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0")
        crc=0;count=0;pieces=[]
        RESULT.update(archive_members_opened=0,selected_member=member,
          selected_product_path=path,selected_member_bytes_expected=info.file_size,
          selected_member_stream_complete=False)
        try:
            with target.open("xb") as copy:
                with archive.open(info,"r") as stream:
                    RESULT["archive_members_opened"]=1
                    while True:
                        remaining();part=stream.read(min(65536,info.file_size+1-count))
                        if not part:break
                        start=count;count+=len(part)
                        require(count<=info.file_size,"selected original member grew")
                        digest.update(part);git.update(part)
                        crc=binascii.crc32(part,crc)&0xffffffff
                        RESULT["archive_decompressed"]=True
                        require(copy.write(part)==len(part),"selected member copy was short")
                        left=max(start,offset);right=min(count,offset+length)
                        if left<right:pieces.append(part[left-start:right-start])
        finally:
            RESULT["selected_member_prefix"]={"bytes":count,
              "sha256":digest.hexdigest(),"crc32":crc,"complete":False}
        remaining()
        require(count==info.file_size and digest.hexdigest()==expected["sha256"]
          and git.hexdigest()==expected["git_blob"] and crc==info.CRC,
          "complete original member size/SHA/Git/CRC differs")
        data=b"".join(pieces)
        require(len(data)==length,"selected original byte slice is incomplete")
        final=OUT/"selected-original-member.bin"
        require(not final.exists(),"retained full member destination already exists")
        target.rename(final)
        copied=regular(final,expected["size"])
        require(raw_identity(copied)=={"bytes":expected["size"],
          "sha256":expected["sha256"],"git_blob":expected["git_blob"]}
          and (binascii.crc32(copied)&0xffffffff)==info.CRC
          and copied[offset:offset+length]==data,
          "retained full member or slice copy changed")
        del copied
        remaining()
        output=OUT/"member-slice.bin";create(output,data)
        row={"slice_index":selected["index"],"product_path":path,
          "original_member":member,"original_member_offset":offset,
          "complete_original_member_returned":offset==0 and length==info.file_size,
          "member_bytes":info.file_size,"member_sha256":expected["sha256"],
          "member_git_blob":expected["git_blob"],"expected_source_git_mode":expected["mode"],
          "zip_crc32":crc,"full_member_SHA_Git_CRC_verified_by_carrier":True,
          "central_identity":raw_identity(inventory_raw),**raw_identity(data)}
        create(OUT/"member-readback.json",wire(row))
        RESULT.update(selected_member_stream_complete=True,
          selected_member_prefix={"bytes":count,"sha256":digest.hexdigest(),
            "crc32":crc,"complete":True},member_slice=row,
          archive_member_count=len(entries),central_directory_identity=raw_identity(inventory_raw),
          archive_members_opened=1,whole_archive_CRC_verified=False,
          whole_archive_members_read=False,all_six_original_sources_returned=False,
          source_bytes_accepted_by_consumer=False,metadata_output_accepted=False,
          qualification_pass=False)
    return [(output,row,"exact-original-generated-member-byte-slice")],True

def main():
    global OUT,REPOSITORY
    require(len(sys.argv)==4,"fixed input path, exact reviewed SHA, and one fixed slice index required")
    input_raw=regular(sys.argv[1],65536)
    require(sha(input_raw)==sys.argv[2],"reviewed carrier input differs")
    config=json.loads(input_raw)
    require(config["schema"]=="hepta.audit.unified-generated-member-slice-input.v1"
      and config["binding_finalized"] is True,"fixed material identity must be finalized")
    REPOSITORY=config["repository"]
    require(REPOSITORY in ("TrillionniumFoundation/Hepta","TrillionniumFoundation/hepta-runtime")
      and os.environ.get("GITHUB_ACTIONS")=="true"
      and os.environ.get("GITHUB_REPOSITORY")==REPOSITORY
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")==config["controller_ref"],
      "same-repository token and exact separate carrier branch required")
    require(config["controller_ref"]=="refs/heads/audit/unified-de049-derived-source-slices-a6095",
      "fixed independently reviewed carrier ref required")
    require(sys.version_info[:3]==(3,14,10),"official parser runtime3.14.10 required")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
      "no native selection is used or silently cleared")
    for key in ("run_id","run_attempt","job_id","artifact_id","zip_bytes"):
        require(type(config[key]) is int and config[key]>0,"exact positive original identity required")
    require(config["zip_bytes"]==6114690 and re.fullmatch("[0-9a-f]{64}",config["zip_sha256"]),
      "only the independently fixed6114690-byte original ZIP is allowed")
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
      and config["run_id"]==49079230701 and config["run_attempt"]==1
      and config["job_id"]==150970210538 and config["artifact_id"]==16664690009
      and config["zip_bytes"]==6114690
      and config["zip_sha256"]=="b2a103f1f57f29a1cd259c2b6093f7680f8219720e39edbdf9953d8438bd9da2"
      and config["head_sha"]=="de04918319eafe4edc1a1b2c50ccc4ad922e42d8"
      and config["head_tree"]=="7e3403de5858cf379413ef8fa014cc28ca1746a3"
      and config["artifact_name"]=="hia-typed-workspace-unified-metadata-49079230701-1"
      and config["expected_run_conclusion"]==config["expected_job_conclusion"]=="success",
      "this reader has one exact original unified metadata artifact identity")
    selected=validate_slice_binding(config)
    run=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"]
    require(run.isdecimal() and attempt.isdecimal(),"actual carrier run identity required")
    root=Path(os.environ["RUNNER_TEMP"])
    require(root.is_absolute() and root.resolve()==root,"ordinary private carrier temp required")
    OUT=root/("hepta-unified-generated-slice-"+run+"-"+attempt+"-"+str(selected["index"]))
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
    raw=regular(archive,6114690)
    require(len(raw)==config["zip_bytes"] and sha(raw)==config["zip_sha256"]
      and blob(raw)==config["original_zip_git_blob"],
      "complete original compressed ZIP changed before framing")
    RESULT.update(whole_original_zip_identity_verified=True,original_zip_git_blob=blob(raw),
      read_mode=config["read_mode"],original_qualification_outcome_unchanged=True)
    originals,complete=member_slice(raw,config,selected)
    api_bytes=0
    for path in sorted((OUT/"api").glob("*.json")):
        data=regular(path,1048576);api_bytes+=len(data)
        require(api_bytes<=128*1024,"aggregate original API framing exceeds128KiB")
        originals.append((path,raw_identity(data),"original-read-only-api-response"))
    raw_limit=MAX_RAW_RETURN
    require(sum(row["bytes"] for _,row,_ in originals)<=raw_limit,
      "all original and derived initial bytes exceed the fixed aggregate bound")
    for path,row,kind in originals:frame(path,row,kind,raw_limit)
    remaining()
    RESULT.update(status="COMPLETE" if complete else "INCOMPLETE",
      framing={"file_count":len(originals),"raw_bytes":FRAMED_RAW,"chunk_bytes":3072,
        "raw_limit":raw_limit,"method_stdout_limit":MAX_STDOUT_BYTES},
      original_API_bytes_retained_locally=True,artifact_upload_not_yet_observed=True,
      original_log_full_read=False,original_collector_receipt_full_read=False,
      original_API_framed_bytes=api_bytes,selected_slice_index=selected["index"],
      complete_selected_member_retained_locally=True,
      complete_selected_member_artifact_upload_observed=False,all_six_original_sources_returned=False)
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
            emit("HIA_UNIFIED_GENERATED_MEMBER_SLICE_RESULT",RESULT,final=True)
        except BaseException as error:
            success=False
            emit("HIA_UNIFIED_GENERATED_MEMBER_SLICE_PUBLICATION_ERROR",{"error_type":type(error).__name__},final=True)
        finished=time.monotonic()
        final_success=success and RESULT["status"]=="COMPLETE" and finished<DEADLINE
        emit("HIA_UNIFIED_GENERATED_MEMBER_SLICE_TERMINAL",{
          "schema":"hepta.audit.unified-generated-member-slice-terminal.v1",
          "status":"COMPLETE" if final_success else "INCOMPLETE",
          "seconds":finished-START,"cooperative_transport_seconds":60,
          "result_bytes":len(result_raw),"result_sha256":sha(result_raw),
          "original_qualification_status_recomputed":False},final=True)
        success=final_success and time.monotonic()<DEADLINE
    raise SystemExit(0 if success else 1)
