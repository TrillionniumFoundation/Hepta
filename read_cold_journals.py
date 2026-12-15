import struct, base64, fcntl, gzip, hashlib, io, json, os, platform, shutil, stat, subprocess, sys, time, traceback, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path, PurePosixPath
assert sys.platform=="linux" and sys.version_info[:2]==(3,12)
assert os.environ.get("GITHUB_EVENT_NAME")=="push"
assert os.environ.get("GITHUB_REF")=="refs/heads/audit/hia-1242-cold-journal-reader-actions-38b4-v2"
assert os.environ.get("GITHUB_RUN_ATTEMPT")=="1"
assert os.environ.get("GITHUB_REPOSITORY")=="TrillionniumFoundation/Hepta"
audit=Path(__file__).resolve().parent
run_id=os.environ["GITHUB_RUN_ID"]
assert run_id.isdecimal()
root=Path(os.environ["RUNNER_TEMP"])/("hia-1242-cold-journal-reader-"+run_id+"-1")
head=subprocess.check_output(["/usr/bin/git","-C",str(audit),"rev-parse","HEAD"],text=True,timeout=30).strip()
assert head==os.environ["GITHUB_SHA"]
runner={}
for item in subprocess.check_output(["/usr/bin/git","-C",str(audit),"ls-tree","-rz","HEAD"],timeout=30).split(b"\0"):
 if not item:continue
 meta,name=item.split(b"\t",1);mode,kind,digest=meta.decode().split();name=name.decode()
 assert mode=="100644" and kind=="blob" and name in (".github/workflows/hia-1242-cold-journal-reader.yml","read_cold_journals.py")
 b=(audit/name).read_bytes()
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==digest
 runner[name]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":digest}
assert len(runner)==2
available=sorted(os.sched_getaffinity(0));assert available
os.sched_setaffinity(0,{available[0]});os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return None
token=os.environ.pop("GITHUB_TOKEN")
request=urllib.request.Request("https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/16829446700/zip",headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
try:
 urllib.request.build_opener(NoRedirect()).open(request,timeout=30)
except urllib.error.HTTPError as error:
 assert error.code in (301,302,303,307,308)
 location=error.headers["Location"]
else:
 raise AssertionError("artifact API did not supply the expected download redirect")
del request,token
u=urllib.parse.urlsplit(location)
assert u.scheme=="https" and u.username is None and u.password is None and u.hostname
assert u.hostname.endswith((".blob.core.windows.net",".githubusercontent.com",".amazonaws.com"))
cfg={"url":location}
expected_archive={"bytes":103604220,"sha256":"5f647db5cbf8855331b21d91a3b5f808743389533f3b141f84b81660764575d2"}
assert root.is_absolute() and not root.exists()
assert root.parent.is_dir() and not any(p.is_symlink() for p in (root.parent,*root.parents))
reserve=256*1024*1024
free=shutil.disk_usage(root.parent).free
assert free >= 64*1024*1024+reserve, ("insufficient-metadata-space",free)
root.mkdir(mode=0o700)
started=time.monotonic()
capacity_fd=None
lock_path=root.parent/"hia-1242-custody-capacity.lock"
def lock_capacity():
 assert not any(p.is_symlink() for p in (lock_path,*lock_path.parents))
 fd=os.open(lock_path,os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_RDWR,0o600)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX)
  a=os.fstat(fd);b=lock_path.lstat()
  assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.geteuid() and stat.S_IMODE(a.st_mode)==0o600 and a.st_size==0
  assert (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)
  return fd
 except BaseException:
  os.close(fd);raise
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def small_pin(p):return {k:p[k] for k in ("bytes","sha256")}
def canon(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def save(name,raw):
 p=root/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def tree(rows):
 base={}
 for row in rows:
  d=base;parts=row["path"].split("/")
  for part in parts[:-1]:d=d.setdefault(part,{})
  assert parts[-1] not in d and row["mode"] in ("100644","100755")
  d[parts[-1]]=(row["mode"],row["git_blob"])
 def walk(d):
  seq=[]
  for name,value in d.items():
   if isinstance(value,dict):mode,sha="40000",walk(value);key=name.encode()+b"/"
   else:mode,sha=value;key=name.encode()
   seq.append((key,mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha)))
  raw=b"".join(v for _,v in sorted(seq))
  return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
 return walk(base)


OLD=b'HIAQAZ01'
NEW=b'HIAQAZ02'
MAX_RAW=65504
MAX_ENCODED=65536
def decode(raw: bytes):
    """Independent specification decoder, with no encoder dictionary or state."""
    if not 33 <= len(raw) <= MAX_ENCODED:
        raise ValueError('encoded extent')
    magic, size, payload, mode = struct.unpack('<8s3Q', raw[:32])
    if magic not in (OLD, NEW) or not 1 <= size <= MAX_RAW or payload != len(raw) - 32:
        raise ValueError('header')
    if mode > (1 if magic == OLD else 2):
        raise ValueError('mode')
    if mode == 0:
        if payload != size:
            raise ValueError('raw extent')
        return raw[32:]
    pos = 32
    out = bytearray()
    while pos < len(raw):
        if mode == 1:
            if len(raw) - pos < 8:
                raise ValueError('RLE token')
            token, = struct.unpack_from('<Q', raw, pos)
            pos += 8
            amount = token >> 1
            if not amount:
                raise ValueError('zero token')
            if token & 1:
                if len(raw)-pos < 8 or amount > (size-len(out)) >> 3:
                    raise ValueError('RLE repeat')
                out.extend(raw[pos:pos+8] * amount)
                pos += 8
            else:
                if amount > len(raw)-pos or amount > size-len(out):
                    raise ValueError('RLE literal')
                out.extend(raw[pos:pos+amount])
                pos += amount
        else:
            if len(raw)-pos < 3:
                raise ValueError('LZ token')
            token, amount = struct.unpack_from('<BH', raw, pos)
            pos += 3
            if not amount:
                raise ValueError('zero token')
            if token == 0:
                if amount > len(raw)-pos or amount > size-len(out):
                    raise ValueError('LZ literal')
                out.extend(raw[pos:pos+amount])
                pos += amount
            else:
                if token != 1 or amount < 8 or len(raw)-pos < 2:
                    raise ValueError('LZ match')
                distance, = struct.unpack_from('<H', raw, pos)
                pos += 2
                if distance == 0 or distance > len(out) or amount > size-len(out):
                    raise ValueError('LZ distance/extent')
                for _ in range(amount):
                    out.append(out[-distance])
    if pos != len(raw) or len(out) != size:
        raise ValueError('decoded extent')
    return bytes(out)

EXPECTED={"observation/RESULT.json":{"bytes":3987760,"sha256":"8a3e3697d395c0d02a15b71eec5e3149c5ef5e903157ea36fc543b302ca2100b","git_blob":"4192ceea0299c749d1f5dd5f3882f94f9acf6d30"},"observation/SOURCE_BEFORE.json.gz":{"bytes":947630,"sha256":"1337c1f733037099674decd39390f8a0a5299e76918b494928b4520f13aa4759","git_blob":"bf17d05edca8cd4f7fbaa78b0b0bae7a79937a72"},"observation/SOURCE_AFTER.json.gz":{"bytes":947630,"sha256":"1337c1f733037099674decd39390f8a0a5299e76918b494928b4520f13aa4759","git_blob":"bf17d05edca8cd4f7fbaa78b0b0bae7a79937a72"},"observation/RESTORATION.json":{"bytes":966108,"sha256":"82e38573ce32abb6b9338db979f4bfc3ea25ec5558982bb6d6d3ceee5839796b","git_blob":"5242bec84b0948867e0251eb29761762b875f9e7"},"observation/original-full-cold-post-chain.stdout":{"bytes":95,"sha256":"48c16cb9d441609745aa3b85b0052e85be3a6f4865b57724e86c6eb405f702af","git_blob":"dbc24f6a25af02c9e4f6e5b4126c590d42232e73"},"observation/original-full-cold-post-chain.stderr":{"bytes":2885,"sha256":"c98da78cdb254b658bd609326a1ba9aa82544c81e0d0fbd0b2f74983b451995b","git_blob":"2833b98a40da01b614b941ea2e36009db043acfb"},"chain/qualification.json":{"bytes":6617,"sha256":"87e6ab0ae11046ddaeb34add88f5a09f917f9abb0be11aef57dd997a1c2750ca","git_blob":"e6f3f2c92a80c394f548b08a9987d96e2e469249"},"chain/cold/process-owner.receipt":{"bytes":720,"sha256":"342714d5f95bfdde2857ba94c83bdc6a7d4800ffd70a56ea816788bff4c2fb6f","git_blob":"c94d9d7bcc876dcfa872208f73c5c608c8b5f058"},"chain/full-cold.resources.jsonl":{"bytes":19766,"sha256":"a01a8ee13b2685dcbb068e8c414cedcfe96e1ae03cf9092685d6ee3742fc276b","git_blob":"9164fa6cd33f573baba94ce42f51ae4b888ab57a"},"chain/full-cold.exec.trace":{"bytes":2270075,"sha256":"d705fc7ec26e0cef8ac8a33a5a77a54530fa6f123c8db0d14d68782a976306e4","git_blob":"d92c7ab279daead998f55d3710aaa5c1896b22c7"},"chain/full-cold.stdout":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","git_blob":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"},"chain/full-cold.stderr":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","git_blob":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"},"chain/cold/qualification/reference-exports/evidence.hiaqj":{"bytes":6561377,"sha256":"30d3e06d8bce32089715562c95469335635ca62028d2b079263c84d687e14217","git_blob":"31a5a9878d82e07c263facd37cd0cb0d87a8eb64"},"chain/cold/qualification/reference-chain/evidence.hiaqj":{"bytes":904775,"sha256":"62d665e741e60b6ef6c5f98bbc220b21abfbdaa9c3ce41ad9800ee33d8f319e6","git_blob":"b2cca0bc9cac2125a4afe8da644f17f1b86db46f"}}

def small_bytes(raw):
 return dict(pin(raw),base64=base64.b64encode(raw).decode()) if len(raw)<=8192 else pin(raw)

def scan_journal(raw,name):
 cursor=0;logical=bytearray();chunks=0;chunk_error=None;backrefs=0;by_offset={};cache={}
 def fingerprint(encoded):
  value=14695981039346656037;at=0;mask=(1<<64)-1
  while len(encoded)-at>=8:
   value=((value^struct.unpack_from('<Q',encoded,at)[0])*1099511628211)&mask;at+=8
  for byte in encoded[at:]:value=((value^byte)*1099511628211)&mask
  return value
 if raw[:8]==b'HIAQJL01':logical.extend(raw);cursor=len(raw)
 while cursor<len(raw):
  try:
   assert len(raw)-cursor>=32,"short chunk header"
   magic,size,payload,mode=struct.unpack_from("<8s3Q",raw,cursor)
   assert 0<size<=MAX_RAW and payload<=MAX_ENCODED-32
   end=cursor+32+payload;assert end<=len(raw),"short chunk payload"
   if magic==b'HIAQAZ03':
    assert payload==8 and mode==3,"back-reference header"
    target,=struct.unpack_from("<Q",raw,cursor+32)
    assert target<cursor and cursor-target>=64 and target in by_offset,"prior literal chunk boundary"
    previous_end,previous_size=by_offset[target]
    assert previous_end<=cursor and previous_size==size and 64<=previous_end-target<=MAX_ENCODED,"prior complete matching chunk"
    encoded=raw[target:previous_end];digest=fingerprint(encoded)
    assert cache.get(digest&8191)==(digest,target+1,len(encoded)),"current prior-chunk cache identity"
    part=decode(encoded);backrefs+=1
   else:
    assert magic in (OLD,NEW),"literal codec profile"
    part=decode(raw[cursor:end])
    by_offset[cursor]=(end,size)
    if end-cursor>=64:
     digest=fingerprint(raw[cursor:end]);cache[digest&8191]=(digest,cursor+1,end-cursor)
   assert len(part)==size
   assert len(logical)+len(part)<=128*1024*1024
   logical.extend(part);cursor=end;chunks+=1
  except BaseException as error:
   chunk_error={"offset":cursor,"error":repr(error),"remaining_bytes":len(raw)-cursor};break
 raw_logical=bytes(logical);at=0;count=0;last=[];first=[];bad=[];operations={};record_error=None;rows=[];objects={}
 while at<len(raw_logical):
  try:
   assert len(raw_logical)-at>=64,"short record header"
   h=struct.unpack_from("<8Q",raw_logical,at)
   assert h[0]==int.from_bytes(b"HIAQJL01","little") and h[1]==count
   assert h[4]<=65536 and count<=50000
   begin=at+64+h[4]*8+h[5];end=begin+h[6]
   assert end<=len(raw_logical),"short record body"
   args=list(struct.unpack_from("<"+"Q"*h[4],raw_logical,at+64))
   payload=raw_logical[at+64+h[4]*8:begin];value=raw_logical[begin:end]
   row={"index":h[1],"op":h[2],"id":h[3],"args":args,"failure":h[7],
        "logical_offset":at,"record":pin(raw_logical[at:end]),"payload":small_bytes(payload),"result":small_bytes(value)}
   rows.append({k:v for k,v in row.items() if k not in ("payload","result")}|
               {"payload":pin(payload),"result":pin(value),"payload_offset":at+64+h[4]*8,"result_offset":begin})
   if count<3:first.append(row)
   last.append(row);last=last[-12:]
   if h[7]:
    assert len(bad)<64
    row["argument_objects"]=[]
    for identifier in args:
     if identifier in objects:
      original=objects[identifier];body=raw_logical[original["start"]:original["end"]]
      filename="decoded/"+name+"/failure-"+str(h[1])+"-argument-"+str(identifier)+".bin"
      save(filename,body)
      row["argument_objects"].append({"id":identifier,"produced_at_index":original["index"],"file":filename,**small_bytes(body)})
    bad.append(row)
    save("decoded/"+name+"/failure-"+str(h[1])+"-record.bin",raw_logical[at:end])
    save("decoded/"+name+"/failure-"+str(h[1])+"-payload.bin",payload)
    save("decoded/"+name+"/failure-"+str(h[1])+"-result.bin",value)
   if h[3]:objects[h[3]]={"index":h[1],"start":begin,"end":end}
   operations[str(h[2])]=operations.get(str(h[2]),0)+1
   count+=1;at=end
  except BaseException as error:
   record_error={"offset":at,"error":repr(error),"remaining_bytes":len(raw_logical)-at};break
 rows_pin=save("decoded/"+name+"/records.json",canon(rows))
 return {"physical":pin(raw),"logical":pin(raw_logical),"chunks":chunks,"literal_chunks":len(by_offset),"backrefs":backrefs,
         "consumed_physical_bytes":cursor,"chunk_error":chunk_error,"record_error":record_error,
         "records":count,"consumed_logical_bytes":at,"record_inventory":rows_pin,
         "valid_record_prefix":pin(raw_logical[:at]),"operations":operations,
         "first_records":first,"last_records":last,"nonzero_failure_fields":bad}

result={"schema":"hepta.audit.original-cold-journal-readback.v2","status":"RUNNING","original_run_id":49431346334,
 "original_job_id":152157000710,"artifact_id":16829446700,"source_reexecuted":False,"native_executed":False,
 "qualification_transferred":False,"reader_run_id":run_id,"runner_head":head,"runner_files":runner,
 "decoder_origin":{"source_git_blob":"5ee1ef7bf39559a083ce61c1777e4104442356b9",
 "source_sha256":"d5efd66650d918b44b3592f060aa3bca553a86be9c5ac9b0d738ae88eecbc273",
 "backref_driver_git_blob":"40435e8e793d0846c846b87deb34480a5be43f8d",
 "backref_helper_git_blob":"761ff13fb2517dc0598c4a43c9a81ba6780b91d2",
 "backref_archive_git_blob":"b68a8f9fca2a69b9e6ed68b082785dde0a71d298",
 "scope":"read actual prior literal chunk at exact physical boundary and current 8192-slot cache identity; no execution-result memo"},
 "complete_upstream_manifest_git_blob":"3fbd007c4014f7052fe47bf01a79998eb839642a",
 "archive":expected_archive}
members={}
try:
 with urllib.request.urlopen(cfg["url"],timeout=45) as response:
  archive_raw=response.read(expected_archive["bytes"]+1)
 assert small_pin(pin(archive_raw))==expected_archive
 with zipfile.ZipFile(io.BytesIO(archive_raw)) as z:
  allnames=z.namelist();assert len(allnames)==1959 and len(set(allnames))==1959
  for name,expected in EXPECTED.items():
   raw=z.read(name)
   assert pin(raw)==expected,name
   members[name]=raw
   save("members/"+name,raw)
 scans={}
 for phase in ("reference-exports","reference-chain"):
  name="chain/cold/qualification/"+phase+"/evidence.hiaqj"
  scans[phase]=scan_journal(members[name],phase)
 result["journals"]=scans
 trace=members["chain/full-cold.exec.trace"].decode("utf-8")
 trace_lines=trace.splitlines()
 result["trace"]={"pin":pin(members["chain/full-cold.exec.trace"]),"lines":len(trace_lines),
  "execve":[l for l in trace_lines if "execve(" in l],
  "nonzero_exits":[l for l in trace_lines if "exited with " in l and "exited with 0" not in l],
  "signals":[l for l in trace_lines if "killed by " in l],
  "last_lines":trace_lines[-80:]}
 result["status"]="PASS"
 result["original_failure_preserved"]=True
except BaseException as error:
 result.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
 raise
finally:
 result["reader_seconds"]=time.monotonic()-started
 save("RESULT.json",canon(result))
 print("HIA_COLD_JOURNAL_SUMMARY "+json.dumps(result,sort_keys=True),flush=True)

assert result["status"]=="PASS"
# Preserve every exact raw member and decoded failure operand in the artifact.
# Transport only the compact result and selected failed buffers through the log.
for p in sorted((root/"decoded").rglob("failure-*.bin")):
 raw=p.read_bytes()
 if len(raw)<=65536:
  print("HIA_COLD_FAILURE_BUFFER "+json.dumps({"path":p.relative_to(root).as_posix(),**pin(raw),"base64":base64.b64encode(raw).decode()},sort_keys=True),flush=True)
assert {n:{"bytes":len((audit/n).read_bytes()),"sha256":hashlib.sha256((audit/n).read_bytes()).hexdigest(),
 "git_blob":hashlib.sha1(b"blob "+str(len((audit/n).read_bytes())).encode()+b"\0"+(audit/n).read_bytes()).hexdigest()} for n in runner}==runner
