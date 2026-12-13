"""Read only one fixed Host048 ZIP directory; never inflate or execute a member."""
from __future__ import annotations
import base64,binascii,hashlib,json,os,re,stat,struct,sys,time,traceback,urllib.error,urllib.parse,urllib.request
from pathlib import Path,PurePosixPath

REPOSITORY="TrillionniumFoundation/Hepta"
API="https://api.github.com"
BRANCH="refs/heads/audit/host048-ff02-original-directory-a6095"
START=time.monotonic()
DEADLINE=START+180.0
OUT=None
HTTP=[]
FRAMES=[]
STDOUT_BYTES=0
FRAMED_RAW=0
MAX_STDOUT_BYTES=1800*1024
MAX_FRAMED_RAW=(1<<20)+(128<<10)
RESULT={"schema":"hepta.audit.host048-original-directory-result.v1","status":"INCOMPLETE",
  "scope":"FIXED_ORIGINAL_ZIP_DIRECTORY_ONLY","qualification":False,
  "new_producer_runs":0,"new_cold":0,"new_native":0,"new_solver":0,"new_target_execution":0,
  "ZIP_member_inflations":0,"ZIP_payload_CRC_checks":0,
  "producer_evidence_accepted":False,"objects_independently_accepted":0,
  "physical_production_count":None,"source_or_CI_mutations":0,
  "original_workflow_log_requests":0,"original_workflow_log_body_read":False}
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

FIXED=json.loads(r'''{"repository":"TrillionniumFoundation/Hepta","run_id":49138842838,"job_id":151158800305,"run_attempt":1,"head_sha":"ff02fc344ad258d88b46f1d7122084ad067c89e6","head_tree":"6765133b1437ab02925987cd29438e2e1f4702d8","expected_run_conclusion":"success","expected_job_conclusion":"success","artifact_id":16688790215,"artifact_name":"hia-048-platform-subjects-49138842838-1","zip_bytes":38867833,"zip_sha256":"b84b690ae035c7c3313c70fc24fbd6ef6aefa47ae59a1fbee67ad13ab3da60f7","required_steps":[{"name":"Recover fixed original bytes and observe the current environment","conclusion":"success"},{"name":"Produce two new target batches under the original independent owners","conclusion":"success"},{"name":"Preserve exact current inputs and every original producer outcome","conclusion":"success"},{"name":"Require both original controller steps to succeed","conclusion":"success"}],"upload_step":"Preserve exact current inputs and every original producer outcome","head_parent":"a229547ddc8dd7cbe84172b55db925e9620c7798","expected_job_step_records":13,"expected_product_source_commit":"04874475c36ef4548f99bbb9c6948d3bc3e7c0a5","expected_product_source_tree":"146b81935adce50218282855464ccdf1cb8f92ec"}''')
LIMITS=json.loads(r'''{"transport_seconds":180,"external_cleanup_seconds":3,"compressed_exact_bytes":38867833,"compressed_hard_cap_bytes":41943040,"api_each_max_bytes":1048576,"api_aggregate_max_bytes":131072,"central_raw_max_bytes":1048576,"central_entry_max":16384,"path_utf8_max_bytes":1024,"declared_each_raw_max_bytes":67108864,"declared_total_raw_max_bytes":536870912,"member_inflations":0,"frame_bytes":3072,"framed_raw_central_api_metadata_max_bytes":1179648,"stdout_max_bytes":1843200,"final_stdout_reservation_bytes":65536,"retained_inventory_max_bytes":8388608,"directory_metadata_max_bytes":65536,"final_result_max_bytes":65536}''')

def emit(label,value,final=False):
    global STDOUT_BYTES
    remaining()
    text=label+" "+json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    count=len(text.encode("utf-8"))
    require(STDOUT_BYTES+count<=(MAX_STDOUT_BYTES if final else MAX_STDOUT_BYTES-65536),
      "bounded Host directory stdout exceeded")
    sys.stdout.write(text);sys.stdout.flush();STDOUT_BYTES+=count

def file_ref(data):
    return {"bytes":len(data),"sha256":sha(data),"git_blob":blob(data)}

def keep_frame(name,data,kind,maximum):
    require(type(data) is bytes and len(data)<=maximum,"bounded original directory/API copy")
    path=OUT/name
    create(path,data)
    row={"reader_path":name,"kind":kind,**file_ref(data)}
    FRAMES.append((path,row))
    return row

def decode_name(raw,flags):
    require(0<len(raw)<=LIMITS["path_utf8_max_bytes"],"bounded member name")
    name=raw.decode("utf-8" if flags&0x800 else "ascii","strict")
    require(not any(ord(c)<32 or ord(c)==127 for c in name),"control in ZIP member name")
    directory=name.endswith("/")
    plain=name[:-1] if directory else name
    safe(plain)
    require(name==plain+("/" if directory else ""),"canonical directory slash")
    return name,plain,directory

def extras(raw,name_raw,name):
    cursor=0;seen=set()
    while cursor<len(raw):
        require(cursor+4<=len(raw),"truncated ZIP extra header")
        tag,size=struct.unpack_from("<HH",raw,cursor);cursor+=4
        require(cursor+size<=len(raw) and tag not in seen,"truncated or duplicate ZIP extra")
        seen.add(tag);value=raw[cursor:cursor+size];cursor+=size
        require(tag!=1,"ZIP64 extra is outside this fixed directory method")
        if tag==0x7075:
            require(len(value)>=5 and value[0]==1
              and struct.unpack_from("<I",value,1)[0]==(binascii.crc32(name_raw)&0xffffffff)
              and value[5:].decode("utf-8","strict")==name,
              "Unicode path extra disagrees with exact directory name")
    require(cursor==len(raw),"ZIP extra range")
    return sorted(seen)

def directory_only(raw):
    require(len(raw)==FIXED["zip_bytes"],"fixed ZIP length before directory")
    size=len(raw);candidates=[]
    for offset in range(size-22,max(-1,size-22-65535-1),-1):
        if offset%4096==0:remaining()
        if raw[offset:offset+4]==b"PK\x05\x06":
            comment_size=struct.unpack_from("<H",raw,offset+20)[0]
            if offset+22+comment_size==size:candidates.append(offset)
    require(len(candidates)==1,"one complete terminal EOCD required")
    end=candidates[0]
    disk,central_disk,disk_count,count,central_size,central_start,comment_size=struct.unpack_from("<4H2IH",raw,end+4)
    require(disk==central_disk==0 and disk_count==count and 0<count<=LIMITS["central_entry_max"],
      "single disk bounded complete central-directory inventory")
    require(count!=65535 and central_size!=0xffffffff and central_start!=0xffffffff,
      "ZIP64 EOCD is outside this fixed directory method")
    require(0<central_size<=LIMITS["central_raw_max_bytes"]
      and central_start+central_size==end and central_start>0,
      "exact central/EOCD adjacency and directory size")
    remaining()
    central=raw[central_start:end]
    central_ref=keep_frame("central-directory.bin",central,"complete-central-directory-original-bytes",
      LIMITS["central_raw_max_bytes"])
    RESULT["central_raw"]=central_ref
    RESULT["directory_structural_validation_complete"]=False
    RESULT["EOCD_observation"]={"offset":end,"bytes":22+comment_size,
      "header_base64":base64.b64encode(raw[end:end+22]).decode("ascii"),
      "comment_bytes":comment_size,"comment_sha256":sha(raw[end+22:]),
      "comment_body_returned":False,"disk":disk,"central_disk":central_disk,
      "entry_count":count,"central_offset":central_start,"central_bytes":central_size}
    position=0;total_raw=0;names=set();files=set();plain_names=[]
    ranges=[];rows=[];local_metadata=hashlib.sha256()
    columns=["name","raw_bytes","compressed_bytes","declared_crc32","flags","method",
      "local_header_offset","data_offset","record_end","external_attributes","directory",
      "local_metadata_sha256"]
    for number in range(count):
        remaining()
        require(position+46<=len(central) and central[position:position+4]==b"PK\x01\x02",
          "complete central file header")
        made,needed,flags,method,mt,md,crc,compressed,uncompressed,nlen,xlen,clen,start_disk,intattr,extattr,local=struct.unpack_from("<6H3I5H2I",central,position+4)
        entry_end=position+46+nlen+xlen+clen
        require(entry_end<=len(central) and start_disk==0 and 10<=needed<=63,
          "central entry/version/disk bounds")
        require(method in (0,8) and flags&~0x080e==0 and not(method==0 and flags&6),
          "unencrypted stored/deflated directory entry only")
        require(not(method==8 or flags&8) or needed>=20,
          "deflate and data descriptors require version-needed at least20")
        require(compressed!=0xffffffff and uncompressed!=0xffffffff and local!=0xffffffff,
          "ZIP64 central field")
        require(uncompressed<=LIMITS["declared_each_raw_max_bytes"]
          and compressed<=size,"bounded declared member sizes")
        total_raw+=uncompressed
        require(total_raw<=LIMITS["declared_total_raw_max_bytes"],"bounded total declared raw bytes")
        name_raw=central[position+46:position+46+nlen]
        name,plain,is_directory=decode_name(name_raw,flags)
        require(plain not in names,"duplicate or file/directory alias")
        names.add(plain);plain_names.append(plain)
        if not is_directory:files.add(plain)
        unix_type=stat.S_IFMT(extattr>>16)
        require(unix_type in (0,stat.S_IFREG,stat.S_IFDIR)
          and (unix_type!=stat.S_IFDIR or is_directory)
          and (unix_type!=stat.S_IFREG or not is_directory)
          and (not extattr&0x10 or is_directory),
          "only ordinary file/directory ZIP entries")
        if is_directory:
            require(uncompressed==0 and crc==0,"directory must declare empty payload")
        if method==0:
            require(compressed==uncompressed,"stored size differs")
        extras(central[position+46+nlen:position+46+nlen+xlen],name_raw,name)
        require(local+30<=central_start and raw[local:local+4]==b"PK\x03\x04",
          "local header before central directory")
        lv,lf,lm,lmt,lmd,lc,ls,lu,ln,lx=struct.unpack_from("<5H3I2H",raw,local+4)
        data_start=local+30+ln+lx
        require(data_start<=central_start and (lv,lf,lm,lmt,lmd)==(needed,flags,method,mt,md),
          "central/local version/flags/method/time mismatch")
        require(ln==nlen and raw[local+30:local+30+ln]==name_raw,
          "central/local name mismatch")
        extras(raw[local+30+ln:data_start],name_raw,name)
        data_end=data_start+compressed
        require(data_end<=central_start,"compressed member range")
        metadata=raw[local:data_start]
        record_end=data_end
        if flags&8:
            require(lc in (0,crc) and ls in (0,compressed) and lu in (0,uncompressed),
              "descriptor-mode local size/CRC declaration differs")
            matches=[]
            if data_end+12<=central_start and struct.unpack_from("<III",raw,data_end)==(crc,compressed,uncompressed):
                matches.append(data_end+12)
            if data_end+16<=central_start and raw[data_end:data_end+4]==b"PK\x07\x08" \
              and struct.unpack_from("<III",raw,data_end+4)==(crc,compressed,uncompressed):
                matches.append(data_end+16)
            require(len(matches)==1,"one exact32 data descriptor")
            record_end=matches[0]
            metadata+=raw[data_end:record_end]
        else:
            require((lc,ls,lu)==(crc,compressed,uncompressed),
              "central/local size/CRC declaration differs")
        ranges.append((local,record_end,number))
        local_metadata.update(metadata)
        rows.append([name,uncompressed,compressed,crc,flags,method,local,data_start,
          record_end,extattr,is_directory,sha(metadata)])
        position=entry_end
    require(position==len(central),"central count consumes every declared directory byte")
    prior_end=0
    for begin,finish,number in sorted(ranges):
        remaining()
        require(begin==prior_end and finish>=begin,"local record gap/overlap/preamble")
        prior_end=finish
    require(prior_end==central_start,"local data records do not meet directory")
    for name in plain_names:
        remaining()
        parts=name.split("/")
        require(not any("/".join(parts[:i]) in files for i in range(1,len(parts))),
          "ordinary file used as parent namespace")
    inventory={"schema":"hepta.audit.host048-directory-inventory.v1",
      "columns":columns,"rows":rows,"entries":count,"declared_raw_bytes":total_raw,
      "all_fields_are_directory_observations":True,"member_payload_CRC_checks":0}
    inventory_raw=(json.dumps(inventory,sort_keys=True,separators=(",",":"),
      ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")
    require(len(inventory_raw)<=LIMITS["retained_inventory_max_bytes"],"bounded retained directory inventory")
    create(OUT/"directory-inventory.json",inventory_raw)
    metadata={"schema":"hepta.audit.host048-directory-metadata.v1",
      "central":central_ref,"EOCD":RESULT["EOCD_observation"],
      "entry_count":count,"ordinary_file_count":len(files),
      "directory_count":count-len(files),"declared_total_raw_bytes":total_raw,
      "local_header_and_descriptor_sha256_in_central_order":local_metadata.hexdigest(),
      "bounded_local_header_descriptor_and_ranges_checked_by_this_method":True,
      "local_header_raw_bytes_returned":False,"all_declared_ranges_nonoverlapping":True,
      "all_local_records_contiguous_from_zero_to_central":True,
      "directory_inventory_copy":{"reader_path":"directory-inventory.json",**file_ref(inventory_raw)},
      "directory_inventory_full_bytes_inline":False,"ZIP_member_inflations":0,
      "member_payload_CRC_checks":0,"qualification":False}
    metadata_raw=wire(metadata)
    meta_ref=keep_frame("directory-metadata.json",metadata_raw,"directory-observation-only",LIMITS["directory_metadata_max_bytes"])
    RESULT.update(directory_metadata=meta_ref,directory=metadata,
      directory_structural_validation_complete=True)
    remaining()
    return metadata

def unique_json_pairs(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,"duplicate fixed input JSON key")
        result[key]=value
    return result

def validate_original_apis(token):
    prefix="/repos/"+REPOSITORY
    run=api_get(prefix+"/actions/runs/"+str(FIXED["run_id"])+"/attempts/"+
      str(FIXED["run_attempt"]),"original-run-attempt",token)
    jobs=api_get(prefix+"/actions/runs/"+str(FIXED["run_id"])+"/jobs","original-jobs",token)
    artifacts=api_get(prefix+"/actions/runs/"+str(FIXED["run_id"])+"/artifacts",
      "original-artifacts",token)
    head=api_get(prefix+"/git/commits/"+FIXED["head_sha"],"original-head-commit",token)
    api_paths=sorted((OUT/"api").glob("*"))
    require({p.name for p in api_paths}=={"original-run-attempt.json","original-jobs.json",
      "original-artifacts.json","original-head-commit.json"},"complete four original API files")
    api_bytes=0
    for path in api_paths:
        remaining();api_bytes+=len(regular(path,LIMITS["api_each_max_bytes"]))
    require(api_bytes<=LIMITS["api_aggregate_max_bytes"],"four original API aggregate exceeds128KiB")
    require(run["id"]==FIXED["run_id"] and run["run_attempt"]==1
      and run["head_sha"]==FIXED["head_sha"] and run["repository"]["full_name"]==REPOSITORY
      and run["status"]=="completed" and run["conclusion"]=="success",
      "fixed original successful run/attempt/head/repository")
    require(type(jobs) is dict and type(jobs.get("jobs")) is list
      and jobs.get("total_count")==len(jobs["jobs"])==1,"complete fixed one-job collection")
    job=jobs["jobs"][0]
    require(job["id"]==FIXED["job_id"] and job["run_id"]==FIXED["run_id"]
      and job["run_attempt"]==1 and job["head_sha"]==FIXED["head_sha"]
      and job["status"]=="completed" and job["conclusion"]=="success",
      "fixed original successful job")
    require(type(job["steps"]) is list and len(job["steps"])==FIXED["expected_job_step_records"]
      and all(s["status"]=="completed" and s["conclusion"]=="success" for s in job["steps"]),
      "all13 original job step records remain successful")
    for expected in FIXED["required_steps"]:
        matches=[s for s in job["steps"] if s["name"]==expected["name"]]
        require(len(matches)==1 and matches[0]["status"]=="completed"
          and matches[0]["conclusion"]==expected["conclusion"],"original required step mismatch")
    require(type(artifacts) is dict and type(artifacts.get("artifacts")) is list
      and artifacts.get("total_count")==len(artifacts["artifacts"])==1,
      "complete original one-artifact collection")
    artifact=artifacts["artifacts"][0]
    require(artifact["id"]==FIXED["artifact_id"] and artifact["name"]==FIXED["artifact_name"]
      and artifact["size_in_bytes"]==FIXED["zip_bytes"]
      and artifact.get("digest")=="sha256:"+FIXED["zip_sha256"]
      and artifact["expired"] is False and artifact["workflow_run"]["id"]==FIXED["run_id"]
      and artifact["workflow_run"]["head_sha"]==FIXED["head_sha"],
      "exact original immutable artifact identity")
    require(head["sha"]==FIXED["head_sha"] and head["tree"]["sha"]==FIXED["head_tree"]
      and [p["sha"] for p in head["parents"]]==[FIXED["head_parent"]],
      "original control commit/tree/sole parent")
    RESULT.update(original_run_status="completed",original_run_conclusion="success",
      original_job_status="completed",original_job_conclusion="success",
      original_step_records=len(job["steps"]),original_required_steps=FIXED["required_steps"],
      original_API_identity_checks_complete=True,original_API_raw_bytes=api_bytes)

def main():
    global OUT
    require(len(sys.argv)==3,"fixed input path and exact input SHA required")
    input_raw=regular(sys.argv[1],1<<20)
    require(re.fullmatch("[0-9a-f]{64}",sys.argv[2]) and sha(input_raw)==sys.argv[2],
      "reviewed exact directory input bytes")
    config=json.loads(input_raw,object_pairs_hook=unique_json_pairs)
    require(type(config) is dict and set(config)=={
      "schema","enabled","binding_finalized","controller_ref","controller_parent","method_sha256",
      "fixed_original","limits","actual_directory","selected_members","actual_future_carrier"},
      "closed directory-only input")
    require(config["schema"]=="hepta.audit.host048-original-directory-input.v1"
      and config["enabled"] is True and config["binding_finalized"] is True,
      "new original-directory method remains disabled until independent review")
    require(config["fixed_original"]==FIXED and config["limits"]==LIMITS
      and config["controller_ref"]==BRANCH and config["controller_parent"]==FIXED["head_sha"],
      "one fixed original artifact and exact independent resource envelope")
    require(config["actual_directory"] is None and config["selected_members"] is None
      and config["actual_future_carrier"]=={"commit":None,"run_id":None,"job_id":None,"attempt":None},
      "no guessed directory/member or future execution identity")
    require(os.environ.get("GITHUB_ACTIONS")=="true"
      and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted"
      and os.environ.get("GITHUB_REPOSITORY")==REPOSITORY
      and os.environ.get("GITHUB_EVENT_NAME")=="push"
      and os.environ.get("GITHUB_REF")==BRANCH,"exact separate same-repository read-only carrier")
    require(sys.version_info[:3]==(3,14,10) and sys.dont_write_bytecode
      and sys.flags.isolated==1,"pinned isolated Python3.14.10 -I -B")
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
      "native selection is neither used nor silently cleared")
    require(FIXED["zip_bytes"]<=LIMITS["compressed_hard_cap_bytes"]
      and LIMITS["member_inflations"]==0,"independent fixed compressed-only bounds")
    run=os.environ["GITHUB_RUN_ID"];attempt=os.environ["GITHUB_RUN_ATTEMPT"]
    commit=os.environ["GITHUB_SHA"]
    require(run.isdecimal() and attempt.isdecimal() and re.fullmatch("[0-9a-f]{40}",commit),
      "actual new carrier run/attempt/commit")
    root=Path(os.environ["RUNNER_TEMP"])
    require(root.is_absolute() and root.resolve(strict=True)==root,"canonical carrier temporary root")
    st=root.lstat()
    require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.geteuid() and not st.st_mode&0o022,
      "owned ordinary temporary root")
    OUT=root/("hepta-host048-directory-"+run+"-"+attempt)
    require(not OUT.exists(),"new private directory carrier output")
    OUT.mkdir(mode=0o700)
    create(OUT/"input-original.json",input_raw)
    method_raw=regular(__file__,1<<20)
    require(re.fullmatch("[0-9a-f]{64}",config["method_sha256"])
      and sha(method_raw)==config["method_sha256"],"exact reviewed directory method")
    create(OUT/"method-original.py",method_raw)
    RESULT.update(reader_commit=commit,reader_run_id=run,reader_run_attempt=attempt,
      method_sha256=sha(method_raw),input_sha256=sha(input_raw),
      original_run_id=FIXED["run_id"],original_job_id=FIXED["job_id"],original_run_attempt=1,
      original_head_sha=FIXED["head_sha"],original_head_tree=FIXED["head_tree"],
      original_artifact_id=FIXED["artifact_id"],original_artifact_name=FIXED["artifact_name"],
      expected_product_source_commit=FIXED["expected_product_source_commit"],
      expected_product_source_tree=FIXED["expected_product_source_tree"],
      actual_product_checkout_not_accepted_from_API=True,
      maximums=LIMITS,original_API_identity_checks_complete=False,
      directory_structural_validation_complete=False)
    token=os.environ.get("GH_READ_TOKEN")
    require(type(token) is str and token,"ordinary scoped Actions-read token required")
    validate_original_apis(token)
    remaining()
    archive=download(FIXED,token)
    remaining()
    raw=regular(archive,LIMITS["compressed_hard_cap_bytes"])
    require(len(raw)==FIXED["zip_bytes"] and sha(raw)==FIXED["zip_sha256"],
      "complete exact original ZIP rehash before any directory processing")
    RESULT["original_ZIP"]={**file_ref(raw),"fixed_complete_compressed_SHA_verified":True,
      "full_ZIP_bytes_returned":False,"retained_in_new_readback_artifact":False}
    create(OUT/"original-zip-identity.json",wire(RESULT["original_ZIP"]))
    directory_only(raw)
    remaining()
    require(sum(row["bytes"] for _,row in FRAMES)+RESULT["original_API_raw_bytes"]<=MAX_FRAMED_RAW,
      "central plus metadata plus four original APIs exceed bounded complete output")
    RESULT["status"]="DIRECTORY_READY_NOT_YET_FRAMED"
    return True

def frame_file(path,row):
    global FRAMED_RAW
    remaining()
    raw=regular(path,MAX_FRAMED_RAW)
    require(file_ref(raw)=={k:row[k] for k in ("bytes","sha256","git_blob")},
      "original directory/API copy changed before framing")
    FRAMED_RAW+=len(raw)
    require(FRAMED_RAW<=MAX_FRAMED_RAW,"all framed central/metadata/API raw bytes exceed1152KiB")
    emit("HIA_ORIGINAL_BYTES_BEGIN",row)
    for offset in range(0,len(raw),3072):
        remaining();chunk=raw[offset:offset+3072]
        emit("HIA_ORIGINAL_BYTES_CHUNK",{"reader_path":row["reader_path"],
          "offset":offset,"bytes":len(chunk),"base64":base64.b64encode(chunk).decode("ascii")})
    emit("HIA_ORIGINAL_BYTES_END",{**row,"complete":True})

def sanitized(error):
    return re.sub(r"https?://\S+","<redacted-url>",str(error))

if __name__=="__main__":
    success=False
    try:
        success=main()
    except BaseException as error:
        RESULT.update(status="INCOMPLETE",error_type=type(error).__name__,error=sanitized(error),
          traceback=sanitized(traceback.format_exc()))
    finally:
        RESULT.update(cooperative_transport_seconds=180,external_cleanup_seconds=3,http=HTTP,
          qualification=False,ZIP_member_inflations=0,ZIP_payload_CRC_checks=0,
          original_ZIP_temporary_copy_excluded_from_upload=True,
          full_ZIP_bytes_returned=False)
        if OUT is not None:
            try:
                paths=sorted((OUT/"api").glob("*"))
                api_copies=[];api_bytes=0
                for path in paths:
                    remaining();raw=regular(path,1<<20);api_bytes+=len(raw)
                    api_copies.append((path,{"reader_path":str(path.relative_to(OUT)),
                      "kind":"original-read-only-api-copy",
                      "complete_API_response":path.suffix==".json",**file_ref(raw)}))
                require(api_bytes<=LIMITS["api_aggregate_max_bytes"]
                  and sum(row["bytes"] for _,row in FRAMES)+api_bytes<=MAX_FRAMED_RAW,
                  "bounded full central/metadata/API output before first frame")
                for path,row in FRAMES+api_copies:frame_file(path,row)
            except BaseException as error:
                success=False
                RESULT.update(status="INCOMPLETE",framing_error_type=type(error).__name__,
                  framing_error=sanitized(error),framing_traceback=sanitized(traceback.format_exc()))
        sampled=time.monotonic()
        success=success and sampled<DEADLINE and RESULT.get("directory_structural_validation_complete") is True
        RESULT.update(status="COMPLETE" if success else "INCOMPLETE",
          seconds=sampled-START,transport_deadline_met=sampled<DEADLINE,
          framed_raw_bytes=FRAMED_RAW,elapsed_includes_all_directory_API_framing=True)
        result_raw=wire(RESULT)
        require(len(result_raw)<=LIMITS["final_result_max_bytes"],"bounded final directory result")
        if OUT is not None:
            try:
                create(OUT/"readback-result.json",result_raw)
            except BaseException as error:
                success=False
                RESULT.update(status="INCOMPLETE",publication_error_type=type(error).__name__,
                  publication_error=sanitized(error))
                result_raw=wire(RESULT)
        emit("HIA_HOST048_DIRECTORY_RESULT",RESULT,final=True)
        finished=time.monotonic()
        final_success=success and RESULT["status"]=="COMPLETE" and finished<DEADLINE
        emit("HIA_HOST048_DIRECTORY_TERMINAL",{
          "schema":"hepta.audit.host048-directory-terminal.v1",
          "status":"COMPLETE" if final_success else "INCOMPLETE",
          "seconds":finished-START,"cooperative_transport_seconds":180,
          "result_sha256":sha(result_raw),"result_bytes":len(result_raw),
          "ZIP_member_inflations":0,"ZIP_payload_CRC_checks":0,"qualification":False},final=True)
        success=final_success and time.monotonic()<DEADLINE
    raise SystemExit(0 if success else 1)
