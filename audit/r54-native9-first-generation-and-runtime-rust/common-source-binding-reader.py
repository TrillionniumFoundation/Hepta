import hashlib,json,os,stat,time,zipfile
from pathlib import Path
R=Path("/tmp/hia-root-common-core43-binding-a79e-r1");P=R/"HIA_Runtime_b5ef_Core43_Common_53271436414_Original.zip"
start=time.monotonic()
fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
identity=lambda p:{k:getattr(p.stat(),k) for k in fields}
before=identity(P);assert before["st_size"]==168757923
h=hashlib.sha256()
with P.open("rb") as f:
 for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
assert h.hexdigest()=="470574dce84f0a9d82e77dcd468fdfe69c72f14e60d2968346d4120d066eb6d1"
api=json.loads((R/"CORE43_TREE.original.json").read_bytes())
assert not api["truncated"] and api["sha"]=="54ff8596c8e6d1920bb710c76d644c3f48133bd4"
tracked={r["path"]:r for r in api["tree"] if r["type"]=="blob"};assert len(tracked)==7505
rows=[];mode_differences=[];regular_bytes=0;original_reports={}
with zipfile.ZipFile(P) as z:
 names=z.namelist();assert len(names)==len(set(names))==10103
 assert z.read("hia-common-stage/hepta-commit.txt").decode().strip()=="43f93b153cf2342e11b0e041eac1078a9b9d2107"
 assert z.read("hia-common-stage/hepta-tree.txt").decode().strip()==api["sha"]
 assert z.read("hia-common-stage/runtime-commit.txt").decode().strip()=="b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b"
 assert z.read("hia-common-stage/runtime-tree.txt").decode().strip()=="4bb55b6fd915395247ab14ab4fb01ada6c7f32cf"
 cold_raw=z.read("hia-common-cold.json");cold=json.loads(cold_raw);manifest=cold["source_manifest"];prefix="hia-common-cold.cold/source/"
 members={n[len(prefix):]:n for n in names if n.startswith(prefix) and not n.endswith("/")}
 assert members.keys()==manifest.keys() and len(members)==2925
 assert set(members)<=tracked.keys()
 for path,name in sorted(members.items()):
  info=z.getinfo(name);raw=z.read(name);expected=tracked[path]
  sha=hashlib.sha256(raw).hexdigest();git=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
  assert sha==manifest[path],("source_manifest",path)
  assert git==expected["sha"] and len(raw)==expected["size"],("actual_Git_tree",path)
  archive_mode=(info.external_attr>>16)&0xffff
  assert stat.S_ISREG(archive_mode),("non_regular",path,archive_mode)
  executable=bool(archive_mode&0o111);git_executable=expected["mode"]=="100755"
  if executable!=git_executable:mode_differences.append({"path":path,"archive_mode":oct(archive_mode),"git_mode":expected["mode"]})
  rows.append({"path":path,"bytes":len(raw),"sha256":sha,"git_blob":git,"git_mode":expected["mode"],"archive_mode":archive_mode})
  regular_bytes+=len(raw)
 nested_raw=z.read("hia-common-cold.cold/qualification.json")
 assert hashlib.sha256(nested_raw).hexdigest()==cold["nested_report_sha256"]
 assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and cold["returncode"]==0
 assert cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3
 assert len(cold["checks"])==11 and all(v is True for v in cold["checks"].values())
 owner=cold["process_owner"]
 assert owner["returncode"]==0 and not owner["timed_out"] and owner["cleanup"]["complete"] and owner["cleanup"]["observed_echild"] and not owner["cleanup"]["remaining_direct_children"]
 for name in ["hia-common-stage/source-pair-selection.json","hia-common-cold.json","hia-common-cold.cold/process-owner.json","hia-common-cold.cold/process-owner.json.request.json","hia-common-cold.cold/qualification.json"]:
  raw=z.read(name);original_reports[name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"utf8":raw.decode()}
after=identity(P);assert before==after
assert os.getxattr(P,"user.library-file-version")==b"0"
report={"schema":"hia.root.common-cold-export-to-actual-core-tree.v1","status":"PASS_COMPLETE_EXPORTED_SOURCE_BYTE_BINDING","runtime":"b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b","runtime_tree":"4bb55b6fd915395247ab14ab4fb01ada6c7f32cf","core":"43f93b153cf2342e11b0e041eac1078a9b9d2107","core_tree":api["sha"],"original_run":53271436414,"original_artifact":18455154977,"original_attempt":1,"archive":{"filename":P.name,"bytes":168757923,"sha256":h.hexdigest(),"members":10103,"recovered_from_existing_library_version":0,"first_download_repeated":False,"library_save_repeated":False,"before":before,"after":after},"source_export":{"files":len(rows),"bytes":regular_bytes,"manifest_and_archive_paths_exact":True,"all_git_blob_and_size_equal":True,"whole_core_tree_files":7505,"mode_differences":mode_differences,"rows":rows},"retained_cold":{"status":cold["status"],"checks":11,"qualification_seconds":180,"cleanup_seconds":3,"wall_elapsed_ns":cold["wall_elapsed_ns"],"owner_complete_ECHILD":True},"original_reports":original_reports,"project_executions":0,"native_executions":0,"proof_replay":False,"scope":"Read original saved ZIP bytes, its cold source manifest and all 2925 exported files against the actual Core43 Git tree. This does not upgrade the exported source subset to the entire Core tree, re-prove internal checks, qualify a later head or establish whole-Worker production deployment.","reader_elapsed_seconds":time.monotonic()-start}
out=R/"COMMON_CORE43_SOURCE_BINDING_REVIEW.json";out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k not in ("original_reports","source_export","archive")} | {"source_export":{"files":len(rows),"bytes":regular_bytes,"mode_differences":mode_differences},"report_bytes":out.stat().st_size}))

