"""Complete read-only byte audit of the original failed aa912 cold artifact."""
import gzip,hashlib,json,os,pathlib,stat,struct,time,traceback,zipfile
A=pathlib.Path("/tmp/hia-aa912-full-cold-original-38b4-v1/original.zip")
R=pathlib.Path("/tmp/hia-aa912-full-cold-readback-38b4-v1")
assert not R.exists();R.mkdir(mode=0o700)
HEAD="aa91273099b1b7e4b358d7e4e19bb2b3263753d3";TREE="4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b"
EXPECTED={"bytes":307922874,"sha256":"edbe89b65492ff567a65cc7a0f691418ecf2bff62c39f13643a7c60f4d20b31c","git_blob":"8c07fc4841a19389df3fea55576a872384e96e98"}
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def small(d):return {k:d[k] for k in ("bytes","sha256")}
def encoded(d):return (json.dumps(d,sort_keys=True,indent=2)+"\n").encode()
def save(n,b):
 p=R/n;p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return pin(b)
def parse(b):
 def unique(rows):
  d={}
  for k,v in rows:assert k not in d;d[k]=v
  return d
 return json.loads(b,object_pairs_hook=unique,parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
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
  raw=b"".join(v for _,v in sorted(seq));return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
 return walk(base)
selected={"chain/qualification.json","chain/cold/process-owner.receipt","chain/full-cold.exec.trace","chain/full-cold.resources.jsonl","chain/full-cold.stdout","chain/full-cold.stderr","observation/RESULT.json","observation/RESTORATION.json","observation/DRIVER.py","observation/SOURCE_BEFORE.json.gz","observation/SOURCE_AFTER.json.gz","observation/original-full-cold-post-chain.stdout","observation/original-full-cold-post-chain.stderr","observation/original-full-cold-post-chain.resources.jsonl","chain/cold/source/docs/HIA_SELFHOST_CORE_SUPPORT.json","chain/cold/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json","chain/cold/source/examples/hia_bootstrap/cold_replay_owner.hepta","chain/cold/source/examples/hia_bootstrap/cold_replay_owner_packer.hepta","chain/cold/source/tools/hia_cold_replay_owner_syscalls.S"}
selected.update("chain/cold/qualification/base/"+n+".flat" for n in ("B0","B1","B2","B3","M1","M2","M3"))
result={"schema":"hepta.audit.aa912-failed-fullcold-original-data-readback.v1","status":"RUNNING","original_run_id":49483320956,"original_job_id":152331927728,"artifact_id":16853137678,"native_executed":False,"whole_cold_qualified":False,"whole_native_delivery_qualified":False,"installed_rebuild_qualified":False}
start=time.monotonic();rows=[];files={};copies=[];headers=[]
try:
 before=A.stat(follow_symlinks=False);assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
 sh=hashlib.sha256();gh=hashlib.sha1(b"blob "+str(before.st_size).encode()+b"\0")
 with A.open("rb") as f:
  while b:=f.read(1048576):sh.update(b);gh.update(b)
 actual={"bytes":before.st_size,"sha256":sh.hexdigest(),"git_blob":gh.hexdigest()};assert actual==EXPECTED
 result["archive"]=actual
 with zipfile.ZipFile(A) as z:
  infos=z.infolist();assert len(infos)==2074 and sum(i.file_size for i in infos)==1300624001
  seen=set()
  for i,info in enumerate(infos):
   n=info.filename;assert not n.startswith("/") and all(p not in ("",".","..") for p in n.split("/")) and "\\" not in n
   assert n not in seen and not info.is_dir() and stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG)
   assert not info.flag_bits&1 and info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED);seen.add(n)
   keep=n in selected or n.startswith("inputs/");parts=[];sha=hashlib.sha256();blob=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0");count=0;first=b"";tail=b""
   if keep:assert info.file_size<=16*1024*1024,n
   with z.open(info) as f:
    while b:=f.read(1048576):
     count+=len(b);assert count<=info.file_size;sha.update(b);blob.update(b)
     if len(first)<256:first=(first+b)[:256]
     tail=(tail+b)[-256:]
     if keep:parts.append(b)
   assert count==info.file_size
   row={"path":n,"bytes":count,"sha256":sha.hexdigest(),"git_blob":blob.hexdigest(),"crc32":info.CRC,"zip_mode":info.external_attr>>16,"compressed_bytes":info.compress_size};rows.append(row)
   if n.endswith(("evidence.hiaqj",".hiaqar")):headers.append({"path":n,"bytes":count,"first256_hex":first.hex(),"last256_hex":tail.hex()})
   if keep:
    b=b"".join(parts);files[n]=b;suffix="" if n.endswith(".gz") else ".gz";payload=b if not suffix else gzip.compress(b,mtime=0,compresslevel=9)
    storage="raw-compressed/"+n+suffix;copies.append({"path":n,"raw":{k:row[k] for k in ("bytes","sha256","git_blob")},"storage_path":storage,"storage":save(storage,payload),"gzip_added":bool(suffix)})
   if (i+1)%400==0:print(json.dumps({"full_members_read":i+1,"expanded_bytes":sum(r["bytes"] for r in rows)}),flush=True)
 assert identity(before)==identity(A.stat(follow_symlinks=False))
 rowmap={r["path"]:r for r in rows}
 result["manifest"]=save("MANIFEST.json",encoded({"archive":actual,"members":rows}))
 save("RAW_COPIES.json",encoded(copies));save("JOURNAL_BOUNDARIES.json",encoded(headers))
 outer=parse(files["observation/RESULT.json"]);chain=parse(files["chain/qualification.json"])
 assert outer["status"]=="FAIL" and chain["passed"] is False and outer["source_head"]==chain["source_head"]==HEAD and outer["source_tree"]==TREE
 assert outer["source_unchanged"] is True and outer["source_modified"] is False and outer["source_state_unchanged"]
 assert outer["runner_unchanged"] and not outer["postflight_errors"] and not outer["changed_sources"]
 assert outer["captured_inputs_before"]==outer["captured_inputs_after"] and outer["all_captured_inputs_attempted"]
 assert outer["restoration_complete"] and outer["restored_all_members_and_directories_unchanged"]
 assert outer["runner_before"]["head"]==outer["runner_after"]["head"]=="0c6efbae4f8d90e9b89587a0db1b245521f95e1a"
 assert pin(files["observation/DRIVER.py"])=={"bytes":40427,"sha256":"3705c08529571280683d17cae96c1e4588d77eed3af08ba1c9bd284633d021b0","git_blob":"7151cd5862b2df67e4f564e0e912f51f5fecfd76"}
 maps=[]
 for label,key in (("SOURCE_BEFORE","source_before"),("SOURCE_AFTER","source_after")):
  b=gzip.decompress(files["observation/"+label+".json.gz"]);rr=parse(b);maps.append(rr)
  assert small(pin(b))==small(outer[key]) and len(rr)==11239 and sum(r["bytes"] for r in rr)==704286500
  assert all(r["matches_git"] and r["git_blob"]==r["expected_git_blob"] and r["actual_mode"]==(0o755 if r["mode"]=="100755" else 0o644) for r in rr)
  assert tree(rr)==TREE
 assert maps[0]==maps[1]
 assert len(outer["calls"])==len(chain["commands"])==1 and chain["commands"][0]["label"]=="full-cold"
 for r,prefix,limit in ((outer["calls"][0],"observation/",5400),(chain["commands"][0],"chain/",360)):
  assert r["returncode"]==1 and r["terminal"] and r["leader_terminal"] and r["process_group_terminal"] and not r.get("observer_timeout",False) and r["observer_timeout_seconds"]==limit
  for stream in ("stdout","stderr"):assert small(rowmap[prefix+r["label"]+"."+stream])==r[stream]
 original=parse(files["inputs/ORIGINAL_MEMBER_MANIFEST.json"])
 originals={r["path"][len("export/run/source/"):]:r for r in original["members"] if r["path"].startswith("export/run/source/")}
 exported={n[len("chain/cold/source/"):]:r for n,r in rowmap.items() if n.startswith("chain/cold/source/")}
 assert originals.keys()==exported.keys() and len(exported)==1913 and sum(r["bytes"] for r in exported.values())==350589660
 assert all(small(originals[n])==small(exported[n]) for n in originals)
 owner=files["chain/cold/process-owner.receipt"];words=struct.unpack_from("<32Q",owner)
 assert owner[:8]==b"HIACOR01" and len(owner)==256+40*words[16]+48*words[18]
 assert words[6:8]==(180,3000000000) and words[5]-words[4]==180000000000
 generations={n:pin(files["chain/cold/qualification/base/"+n+".flat"]) for n in ("B0","B1","B2","B3","M1","M2","M3")}
 assert generations["B1"]==generations["B2"]==generations["B3"]
 assert generations["M1"]!=generations["M2"] and generations["M2"]==generations["M3"] and generations["M3"]!=generations["B3"]
 catalog=parse(files["chain/cold/source/docs/HIA_SELFHOST_CORE_SUPPORT.json"])["native_cold_qualification"]["phase_plan_catalog"]
 phases=[]
 for ph in catalog:
  n=ph["id"];phases.append({"id":n,"expected_nodes":ph["node_count"],"kind":ph["kind"],"family":ph["family"],"journal":rowmap.get("chain/cold/qualification/"+n+"/evidence.hiaqj"),"archive":rowmap.get("chain/cold/qualification/"+n+".hiaqar")})
 assert len(phases)==60 and sum(r["expected_nodes"] for r in phases)==479890
 save("PHASE_FILES.json",encoded(phases))
 for p in ("chain/cold/final-cold.json","chain/source-bootstrap/build.receipt","chain/release/store.hiapack"):assert p not in rowmap
 result.update(status="DATA_READBACK_PASS_ORIGINAL_GATE_FAIL",members=2074,expanded_bytes=1300624001,all_zip_members_crc_size_sha_git_checked=True,source_maps_equal=True,independent_source_tree=TREE,source_files=11239,source_bytes=704286500,native_source_count=1913,native_source_bytes=350589660,actual_native_sources_match_original_export=True,original_outer_status=outer["status"],original_chain_passed=chain["passed"],source_unchanged=True,original_outer=pin(files["observation/RESULT.json"]),original_chain=pin(files["chain/qualification.json"]),native_owner={"raw":pin(owner),"header_u64_decimal":[str(w) for w in words],"elapsed_to_stop_ns":words[19]-words[4],"cleanup_ns":words[23]-words[19]},actual_generations=generations,base_archive_present="chain/cold/qualification/base.hiaqar" in rowmap,phase_journals_present=sum(r["journal"] is not None for r in phases),phase_archives_present=sum(r["archive"] is not None for r in phases),final_cold_report_present=False,post_bootstrap_present=False,ordinary_release_present=False,outer_observer_timeout=False,fullcold_observer_timeout=False,phase_node_semantics_not_yet_parsed=True,original_180_seconds_unchanged=True,original_cleanup_3_seconds_unchanged=True)
except BaseException:result.update(status="READER_ERROR_ORIGINAL_GATE_STILL_FAIL",reader_error=traceback.format_exc());raise
finally:
 result["reader_seconds"]=time.monotonic()-start;b=encoded(result);save("RESULT.json",b);print(json.dumps({"status":result["status"],"result":str(R/"RESULT.json"),**pin(b)},sort_keys=True),flush=True)
