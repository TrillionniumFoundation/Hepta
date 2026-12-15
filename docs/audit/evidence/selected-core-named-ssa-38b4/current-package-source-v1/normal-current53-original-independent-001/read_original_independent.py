"""Independent data-only readback of actual run49633842651 and all history endpoints.
No project imports, subprocesses, native/VM/Worker execution or network calls.
"""
from pathlib import Path, PurePosixPath
import ast,base64,binascii,hashlib,io,json,os,stat,time,traceback,zipfile,zlib
ROOT=Path("/tmp/hia-normal-package-49633842651-original-38b4-v1")
HERE=ROOT/"independent-readback"
HEAD="c5ba1b963bc6c0b993c4b0ed79591526fa154d94"
TREE="c15c2f8884d44074892c747485dc8fc753fa0937"
OLD="d869ec9e0b24d858e50cf1d133604bcb1210e50b"
OLD_TREE="5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc"
SELF="tools/hia_build_profile_current_package.py"
PROFILE="tests/fixtures/hia_build_profile_current_package_v1.json"
HISTORY="tests/fixtures/hia_build_profile_current_package_history_v1.json.gz"
PRODUCTS={SELF,PROFILE,HISTORY}
O="normal-author-001/"
CAP=64<<20
INPUTS={}
def gh(raw,kind="blob"):
 return hashlib.sha1(kind.encode()+b" "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":gh(raw)}
def pair(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def peek(path):
 a=path.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=32<<20,str(path)
 raw=path.read_bytes();b=path.lstat();assert stamp(a)==stamp(b) and len(raw)==a.st_size,str(path)
 return raw,stamp(b)
def read(path):
 raw,s=peek(path);INPUTS[str(path)]={"pin":pin(raw),"physical":s};return raw
def pairs(rows):
 out={}
 for k,v in rows:
  assert k not in out,("duplicate JSON key",k)
  out[k]=v
 return out
def doc(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def wire(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def canonical(name):
 return type(name) is str and "\\" not in name and "\0" not in name and not PurePosixPath(name).is_absolute() and all(p not in ("",".","..") for p in name.split("/")) and PurePosixPath(name).as_posix()==name
def merkle(rows):
 root={}
 for name,row in rows.items():
  assert canonical(name)
  node=root
  for part in name.split("/")[:-1]:
   node=node.setdefault(part,{})
   assert type(node) is dict
  leaf=name.split("/")[-1];assert leaf not in node
  node[leaf]=(row["mode"],row["blob"])
 def visit(node):
  chunks=[]
  for name,value in node.items():
   directory=type(value) is dict
   mode,sha=("40000",visit(value)) if directory else value
   chunks.append(((name+("/" if directory else "")).encode(),mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha)))
  return gh(b"".join(raw for _,raw in sorted(chunks)),"tree")
 return visit(root)
def main():
 HERE.mkdir(mode=0o700,exist_ok=False)
 result={"schema":"hepta.normal-package-current53-independent-original-readback.v1","status":"RUNNING","source_input":HEAD,"source_tree":TREE,"run_id":49633842651,"run_attempt":1,"artifact_id":16924104533,"project_or_control_reexecuted":False,"native_vm_worker_installed_executed":False,"whole_delivery_qualified":False,"physical_source_checkout_reread":False}
 started=time.monotonic_ns();members={}
 try:
  archive=read(ROOT/"original.zip")
  assert pair(archive)=={"bytes":16995049,"sha256":"26609707dcd912b0cbb42ae0e03c82ed9406fcf964f06770ea1495ee85d39d90"}
  manifest={}
  with zipfile.ZipFile(io.BytesIO(archive)) as z:
   infos=z.infolist();assert len(infos)==len({i.filename for i in infos})==30
   assert sum(i.file_size for i in infos)<=128<<20
   for info in infos:
    assert canonical(info.filename) and not info.is_dir() and not info.flag_bits&1
    assert (info.external_attr>>16)&0o170000 in (0,stat.S_IFREG) and info.file_size<=32<<20
    raw=z.read(info);assert len(raw)==info.file_size and binascii.crc32(raw)&0xffffffff==info.CRC
    members[info.filename]=raw
    manifest[info.filename]={**pin(raw),"crc32":info.CRC,"compressed_bytes":info.compress_size,"zip_mode":info.external_attr>>16}
  result["archive"]=pin(archive);result["all_archive_members_crc_and_hash_verified"]=True
  (HERE/"MEMBERS.json").write_bytes(wire(manifest))
  original_names={O+n for n in ("RESULT.json","TESTS.json","BEFORE.json","AFTER_GENERATE.json","AFTER_CHECK.json","AFTER_CONTROLS.json")}
  original_names|={O+stage+"/"+name for stage in ("generate","check","controls") for name in ("RESULT.json","stdout","stderr")}
  original_names|={O+"outputs/"+name for name in PRODUCTS}
  reader_names={"INPUTS.json","observe_normal_package.py","prepare_package_input.py","publish_normal_package_data.py",".github/workflows/hia-normal-package.yml"}
  expected=original_names|{"INPUT_TREE.json","INPUT_COMMIT.bin","RETAINED_BASE_COMMIT.bin","PREFLIGHT.json"}|{"published-data/reader/"+n for n in reader_names}|{"published-data/MANIFEST.json","published-data/READBACK.json","published-data/RECEIPT.json"}
  assert len(original_names)==18 and set(members)==expected
  outer=doc(members[O+"RESULT.json"])
  assert outer["status"]=="PASS" and outer["source_input"]==HEAD and outer["source_tree"]==TREE and outer["native_vm_install_or_worker_executed"] is False
  maps=[]
  for name in ("BEFORE.json","AFTER_GENERATE.json","AFTER_CHECK.json","AFTER_CONTROLS.json"):
   value=doc(members[O+name]);assert set(value)=={"files","errors"} and not value["errors"];maps.append(value["files"])
  before,generated,checked,final=maps
  assert [len(x) for x in maps]==[11342,11344,11344,11344]
  assert sum(x["bytes"] for x in before.values())==709247002
  index_rows=doc(members["INPUT_TREE.json"])["entries"];index={}
  for row in index_rows:
   assert set(row)=={"path","mode","sha","size"} and canonical(row["path"]) and row["path"] not in index
   assert row["mode"] in ("100644","100755") and type(row["size"]) is int and row["size"]>=0
   index[row["path"]]=row
  assert set(index)==set(before)
  entries={}
  for name,row in index.items():
   real=before[name]
   assert (real["git_blob"],real["bytes"],real["mode"],real["nlink"])==(row["sha"],row["size"],int(row["mode"][-3:],8),1),name
   entries[name]={"mode":row["mode"],"kind":"blob","blob":row["sha"]}
  assert merkle(entries)==TREE
  changed={n for n in before.keys()|generated.keys() if before.get(n)!=generated.get(n)}
  assert changed==PRODUCTS and set(generated)-set(before)=={PROFILE,HISTORY} and not set(before)-set(generated)
  assert generated==checked==final and outer["changed_after_generation"]==sorted(PRODUCTS) and outer["check_changes"]==outer["control_changes"]==[]
  assert members[O+"AFTER_GENERATE.json"]==members[O+"AFTER_CHECK.json"]==members[O+"AFTER_CONTROLS.json"]
  cas_request=doc(read(ROOT/"CURRENT_GIT_BYTES_NEEDED.json"));cas={}
  for name,expected_pin in cas_request["files"].items():
   raw=read(ROOT/"current-cas"/expected_pin["git_blob"])
   assert pin(raw)==expected_pin and expected_pin=={k:before[name][k] for k in expected_pin}
   assert expected_pin["git_blob"]==index[name]["sha"]
   cas[name]=raw
  observer=members["published-data/reader/observe_normal_package.py"]
  assert pin(observer)=={"bytes":8488,"sha256":"008e95898125720d50ca66e58f773a819d832c90fb305afbffdcfb4eb2705246","git_blob":"20d97cf91f26339b2f1568b1143ade2b08e4fd1c"}
  m=next(n for n in ast.parse(observer).body if isinstance(n,ast.FunctionDef) and n.name=="main")
  tc=[n.value.value for n in ast.walk(m) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="test_code"]
  assert len(tc)==1
  stages={}
  for name in ("generate","check","controls"):
   row=doc(members[O+name+"/RESULT.json"]);assert row==outer["stages"][name]
   assert row["successful"] is True and row["returncode"]==0 and row["root_process_reaped"] is True
   assert row["timed_out"] is False and row["exception"] is None and row["cleanup"]==row["cleanup_errors"]==[]
   assert row["residual_process_group_after_root_wait"] is False and row["process_group_present_after_cleanup"] is False
   assert row["timeout_seconds"]==180 and row["cleanup_grace_seconds"]==[3,3] and row["historical_descendant_inventory_complete"] is False
   for stream in ("stdout","stderr"):assert pin(members[O+name+"/"+stream])==row[stream]
   if name=="generate":
    exe=row["argv"][0];cwd=row["cwd"];assert Path(exe).name=="python" and Path(exe).parent.name=="bin" and Path(exe).parent.parent.name=="hia-package-normal-venv"
    baseargv=[exe,"-m","tools.generate_hia_build_profile_current_package","--root",cwd,"--object-repository",cwd,"--input-commit",HEAD]
    assert row["argv"]==baseargv
   elif name=="check":assert row["cwd"]==cwd and row["argv"]==baseargv+["--check"]
   else:
    test_path=Path(exe).parent.parent.parent/"hia-package-normal-49633842651-1"/"normal-author-001"/"TESTS.json"
    assert row["cwd"]==cwd and row["argv"]==[exe,"-c",tc[0],str(test_path)]
   stages[name]={k:row[k] for k in ("wall_ns","returncode","timeout_seconds","cleanup_grace_seconds","root_process_reaped","process_group_present_after_cleanup")}
  assert doc(members[O+"TESTS.json"])==outer["tests"]=={"tests_run":8,"failures":0,"errors":0,"skipped":0,"successful":True}
  import re
  cls=next(n for n in ast.parse(cas["tests/test_hia_build_profile_current_package.py"]).body if isinstance(n,ast.ClassDef) and n.name=="CurrentPackageSourceTests")
  wanted=sorted(n.name for n in cls.body if isinstance(n,ast.FunctionDef) and n.name.startswith("test_"))
  found=re.findall(r"^([a-z_]+) \(tests\.test_hia_build_profile_current_package\.CurrentPackageSourceTests\.\1\) \.\.\. ok$",members[O+"controls/stderr"].decode(),re.M)
  assert len(wanted)==len(found)==8 and sorted(found)==wanted
  products={name:members[O+"outputs/"+name] for name in PRODUCTS}
  for name,raw in products.items():
   assert pin(raw)==outer["generated_outputs"][name]=={k:final[name][k] for k in pin(raw)}
   assert final[name]["mode"]==0o644 and final[name]["nlink"]==1
  profile=doc(products[PROFILE]);assert wire(profile)==products[PROFILE]
  assert profile["schema"]=="hepta.hia.build-profile-current-package.v1" and profile["source_input"]=={"head":HEAD,"tree":TREE} and profile["source_base"]=={"head":OLD,"tree":OLD_TREE}
  assert profile["qualification"] and all(v is False for v in profile["qualification"].values())
  template=cas[SELF];assert pair(template)==profile["reader_template"] and template.count(b"PROFILE_PIN = None\n")==1
  assert template.replace(b"PROFILE_PIN = None\n",b"PROFILE_PIN = "+repr(pair(products[PROFILE])).encode()+b"\n")==products[SELF]
  assert pair(products[HISTORY])==profile["history"]["compressed"]
  decoder=zlib.decompressobj(31);payload=decoder.decompress(products[HISTORY],CAP+1)
  assert len(payload)<=CAP and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
  assert pair(payload)==profile["history"]["raw"]
  history=doc(payload);assert wire(history)==payload and set(history)=={"schema","current_git","prior_buffers"}
  assert history["schema"]=="hepta.hia.build-profile-current-package.v1.history"
  current=history["current_git"];assert current["head"]==HEAD and current["tree"]==TREE and current["entries"]==entries
  commit=base64.b64decode(current["commit_base64"],validate=True);assert base64.b64encode(commit).decode()==current["commit_base64"]
  assert commit==members["INPUT_COMMIT.bin"] and gh(commit,"commit")==HEAD and commit.splitlines()[0]==("tree "+TREE).encode()
  old_commit=members["RETAINED_BASE_COMMIT.bin"];assert gh(old_commit,"commit")==OLD and old_commit.splitlines()[0]==("tree "+OLD_TREE).encode()
  old_doc=doc(read(ROOT/"OLD_TREE_API.json"));assert old_doc["sha"]==OLD_TREE and old_doc["truncated"] is False
  old={};all_names=set()
  for row in old_doc["tree"]:
   assert canonical(row["path"]) and row["path"] not in all_names;all_names.add(row["path"])
   if row["type"]=="tree":assert row["mode"]=="040000";continue
   assert row["type"]=="blob" and row["mode"] in ("100644","100755") and type(row["size"]) is int and row["size"]>=0
   old[row["path"]]={"mode":row["mode"],"kind":row["type"],"blob":row["sha"],"bytes":row["size"]}
  assert len(old)==10492 and merkle(old)==OLD_TREE
  delta={n for n in old.keys()&entries.keys() if {k:old[n][k] for k in ("mode","kind","blob")}!=entries[n]}
  removed=set(old)-set(entries);added=set(entries)-set(old)
  assert set(history["prior_buffers"])==delta|removed
  endpoint_rows={};total=0
  for name,row in history["prior_buffers"].items():
   assert set(row)=={"bytes","sha256","git_blob","base64"}
   raw=base64.b64decode(row["base64"],validate=True);assert base64.b64encode(raw).decode()==row["base64"]
   actual=pin(raw);assert actual=={k:row[k] for k in actual}
   assert actual["git_blob"]==old[name]["blob"] and actual["bytes"]==old[name]["bytes"]<=CAP
   endpoint_rows[name]={**actual,"old_git_mode":old[name]["mode"]}
   total+=len(raw)
  assert total==sum(old[n]["bytes"] for n in delta|removed)
  for name,expected_pin in (profile["support"]|profile["registration"]).items():assert pair(cas[name])==expected_pin
  for field,path in cas_request["fields"].items():assert pair(cas[path])==profile[field]
  generated_entries={name:{"mode":"100755" if row["mode"]==0o755 else "100644","blob":row["git_blob"]} for name,row in final.items()}
  generated_tree=merkle(generated_entries)
  receipt=doc(members["published-data/RECEIPT.json"]);published=doc(members["published-data/READBACK.json"])
  assert receipt["readback"]=={**pin(members["published-data/READBACK.json"]),"complete_git_readback":True}
  assert receipt["status"]=="ORIGINAL_NORMAL_PASS_DATA_PUBLISHED" and receipt["original_success_accepted"] is True and receipt["data_integrity_passed"] is True and receipt["publication_complete"] is True
  assert published["generated_tree"]==generated_tree and published["generated_source_files"]==len(final) and published["generated_source_bytes"]==sum(r["bytes"] for r in final.values())
  assert generated_tree=="d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df"
  (HERE/"ENDPOINTS.json").write_bytes(wire(endpoint_rows))
  result.update(status="ORIGINAL_DATA_READBACK_PASS",original_status=outer["status"],original_wall_ns=outer["wall_ns"],stages=stages,test_ids=wanted,
    full_archive_members=30,exact_original_members=18,source_graph_counts=[len(m) for m in maps],source_input_bytes=sum(r["bytes"] for r in before.values()),
    generated_source_bytes=sum(r["bytes"] for r in final.values()),generated_tree=generated_tree,exact_changed_paths=sorted(changed),products={n:pin(b) for n,b in products.items()},
    raw_history=pin(payload),original_history_payload_limit=CAP,all_current_history_entries_equal_fixed_input=True,current_raw_commit=pin(commit),retained_raw_commit=pin(old_commit),
    prior_endpoints=len(endpoint_rows),prior_bytes=total,added_paths=len(added),removed_paths=len(removed),changed_old_paths=len(delta),old_git_file_count=len(old),old_git_tree=OLD_TREE,
    old_git_metadata_source="complete fixed GitHub Git tree API response, root Merkle independently recomputed",old_git_blob_files_physically_downloaded_again=False,
    complete_prior_buffers_decoded_and_hashed=True,actual_current_declared_git_blobs_read=cas_request,qualification=profile["qualification"],
    source_metadata_not_a_new_full_checkout_attestation=True,executed_python_code_attested=False,
    scope="Independent complete data readback. All prior bytes were decoded and SHA256/Git hashed against fixed historical Git tree entries. No project, author, control, native, VM, Worker or installed fixture was reexecuted.")
 except BaseException:
  result["status"]="READBACK_FAIL";result["exception"]=traceback.format_exc()
 finally:
  errors=[]
  for path,expected_pin in list(INPUTS.items()):
   try:
    raw,physical=peek(Path(path));assert pin(raw)==expected_pin["pin"] and physical==expected_pin["physical"]
   except BaseException:errors.append({"path":path,"error":traceback.format_exc()})
  result["all_captured_inputs_rechecked"]=True;result["input_after_errors"]=errors
  if errors:result["status"]="READBACK_FAIL"
  result["inputs_read"]=INPUTS;result["reader"]=pin(Path(__file__).read_bytes());result["readback_wall_ns"]=time.monotonic_ns()-started
  (HERE/"RESULT.json").write_bytes(wire(result))
  print(json.dumps({k:v for k,v in result.items() if k not in ("inputs_read","actual_current_declared_git_blobs_read")},sort_keys=True))
 return 0 if result["status"]=="ORIGINAL_DATA_READBACK_PASS" else 1
if __name__=="__main__":raise SystemExit(main())
