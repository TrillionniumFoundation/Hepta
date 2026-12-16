from pathlib import Path,PurePosixPath
import hashlib,json,re,stat,time,traceback,zipfile,zlib
ROOT=Path("/tmp/runtime-joint-worker-entry-readback-001")
OUT=ROOT/"readback"
ZIP=ROOT/"ORIGINAL_ARTIFACT.zip"
SOURCE="57ce1592af7da83a89a25a061f777b1f69846645"
TREE="e46821ad88f33040c68e2ba4b1b37f2474d0246e"
RUNNER="85d8fce37f845957cfe68fce61a8b2c805b656ab"
RUN=49751622283
STAGES=("helpers","report","execution_observation","core_lowering","core_emitter","byte_wrapper","machine_object","profile","identity","read","readonly","native","evaluate_replay","evaluate_intake","evaluate_full","entry","service_slot_lease")
RELEASE="examples/hia_bootstrap/release_stage_job_control_v1.hiastd"
RECIPES=tuple("examples/hia_bootstrap/worker_install_"+x+".hiastd" for x in STAGES)
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def save(name,value):
 (ROOT/name).write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")
def tree(files):
 dirs={}
 for path,row in files.items():
  parts=path.split("/")
  for i in range(len(parts)):dirs.setdefault("/".join(parts[:i]),{})
  dirs["/".join(parts[:-1])][parts[-1]]=("100755" if row["mode"]&0o111 else "100644",row["git_blob"],False)
 for directory in sorted(dirs,key=lambda x:(x.count("/"),len(x)),reverse=True):
  raw=b"".join(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha) for name,(mode,sha,is_dir) in sorted(dirs[directory].items(),key=lambda x:(x[0]+("/" if x[1][2] else "")).encode()))
  sha=hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
  if directory:
   parts=directory.split("/");dirs["/".join(parts[:-1])][parts[-1]]=("40000",sha,True)
  else:return sha
def changed(a,b,keys=None):
 assert set(a)==set(b)
 return sorted(k for k in a if (a[k]!=b[k] if keys is None else any(a[k][x]!=b[k][x] for x in keys)))
started=time.monotonic_ns();report={"status":"RUNNING","product_executed":False,"project_imported":False,"original_run":RUN,"original_job":153264179224,"artifact_id":16977676034}
manifest=[];members={}
try:
 raw=ZIP.read_bytes();report["archive"]=pin(raw)
 assert report["archive"]=={"bytes":10771498,"sha256":"166510752c4f68f0bfbe1001e9a9065ebcb114efede5fe28daa8371f403b48e0","git_blob":"6716b6655681a4d3c113953ef6ff4087c45e5f91"}
 OUT.mkdir(exist_ok=False)
 with zipfile.ZipFile(ZIP) as archive:
  infos=archive.infolist()
  assert len(infos)==73 and sum(i.file_size for i in infos)==30872229
  assert len({i.filename for i in infos})==len(infos)
  for i in infos:
   name=i.filename;parts=PurePosixPath(name).parts
   assert name and not name.startswith("/") and "\\" not in name and "\0" not in name and all(x not in ("",".","..") for x in parts)
   assert not i.is_dir() and not i.flag_bits&1 and i.file_size<=16*1024*1024
   mode=i.external_attr>>16
   assert stat.S_IFMT(mode) in (0,stat.S_IFREG)
   data=archive.read(i)
   assert len(data)==i.file_size and zlib.crc32(data)&0xffffffff==i.CRC
   path=OUT/"members"/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
   assert path.read_bytes()==data
   members[name]=data
   manifest.append({"path":name,**pin(data),"crc32":i.CRC,"compressed_bytes":i.compress_size,"zip_mode":mode,"header_offset":i.header_offset})
 report["member_count"]=len(manifest);report["expanded_bytes"]=sum(r["bytes"] for r in manifest)
 original={k.removeprefix("task/original/"):v for k,v in members.items() if k.startswith("task/original/")}
 retained={k.removeprefix("retained/").removesuffix(".gz"):v for k,v in members.items() if k.startswith("retained/")}
 assert set(original)==set(retained) and len(original)==33
 for name,packed in retained.items():
  decoder=zlib.decompressobj(16+zlib.MAX_WBITS);plain=decoder.decompress(packed)+decoder.flush()
  assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and plain==original[name],name
 result=json.loads(original["RESULT.json"]);report["original_status"]=result["status"]
 assert result["status"]=="PASS" and result["source_head"]==SOURCE and result["source_tree"]==TREE
 assert result["github_sha"]==RUNNER and int(result["github_run_id"])==RUN and int(result["github_run_attempt"])==1
 assert result["native_product_executed"] is False and result["installed_fixture_executed"] is False and result["whole_worker_qualified"] is False
 expected_raw=members["audit/EXPECTED_FILES.json"]
 assert pin(expected_raw)=={"bytes":1838955,"sha256":"fe52402555302f0c52826abf61d815befda2118f3fabc37abd52981f9a9816c4","git_blob":"fd92a49d4ff079f6af6903850726eb93d6c7fd8c"}
 expected=json.loads(expected_raw)
 assert len(expected)==11419 and sum(r["bytes"] for r in expected.values())==725679522 and tree(expected)==TREE
 runner_expected={".github/workflows/hia-worker-entry-joint-normal.yml":"bf279ef04ca985e1b663db925b77b944273727a4","observe_joint.py":"ea0af88be53d5fe7a724a988f4a0bcccfd4b8e23","preflight.py":"4ee4f4178fa40a94343f3f2de607363b97a124c7","PREVIOUS_OBSERVER.py":"e5c355037edbd795b63f898ed6ef45029ed30ab1","INPUTS.json":"ac79d0e725e58448e6e3a7b7095deba44d460048"}
 for name,sha in runner_expected.items():assert pin(members["audit/"+name])["git_blob"]==sha,name
 assert json.loads(members["audit/PREFLIGHT_RESULT.json"])["status"]=="STATIC_RUNNER_SOURCE_AND_DATA_PASS"
 map_names=("SOURCE_BEFORE.json","SOURCE_AFTER_RELEASE.json","SOURCE_AFTER_WORKER.json","SOURCE_AFTER_CONTROLS.json","SOURCE_FINAL.json")
 maps={}
 for name in map_names:
  doc=json.loads(original[name]);assert set(doc)=={"files","errors"} and doc["errors"]=={}
  files=doc["files"];assert len(files)==11419 and set(files)==set(expected)
  for path,row in files.items():
   assert set(row)=={"bytes","sha256","git_blob","mode","inode","device","mtime_ns","ctime_ns","nlink"}
   assert all(type(row[k]) is int for k in ("bytes","mode","inode","device","mtime_ns","ctime_ns","nlink"))
   assert row["mode"]==expected[path]["mode"] and row["nlink"]==1
  maps[name]=files
 initial=maps[map_names[0]]
 assert {p:{k:r[k] for k in ("bytes","git_blob","mode")} for p,r in initial.items()}==expected
 assert tree(initial)==TREE
 assert initial["tests/test_hia_job_control_v1_release.py"]["git_blob"]=="b88eaddd3afa8b3d45296f2d6825b665ae89bd33"
 assert initial["tools/hia_worker_protocols.py"]["git_blob"]=="fc99d21c375bc49ad887b79d62735cb49fb95507"
 assert [r["label"] for r in result["calls"]]==["release-writer","worker-writer","controls"]
 previous=initial;phase_reports=[]
 for index,(label,allowed) in enumerate((("release-writer",(RELEASE,)),("worker-writer",RECIPES),("controls",()))):
  call=json.loads(original[label+"/RESULT.json"]);top=result["calls"][index]
  assert {k:v for k,v in top.items() if k not in ("label","source_difference")}==call
  for channel in ("stdout","stderr"):assert pin(original[label+"/"+channel])==call[channel]
  assert call["returncode"]==0 and call["successful"] is True and call["timed_out"] is False and call["exception"] is None
  assert call["root_process_reaped"] is True and call["residual_process_group_after_root_wait"] is False and call["process_group_present_after_cleanup"] is False
  assert call["cleanup_errors"]==[] and call["historical_descendant_inventory_complete"] is False
  assert call["timeout_seconds"]==180 and call["cleanup_grace_seconds"]==[3,3]
  argv=call["argv"];cwd=call["cwd"]
  tails={"release-writer":["-B","-m","tools.generate_hia_job_control_v1_release","--source",cwd],"worker-writer":["-B","-m","tools.generate_hia_worker_install_recipes","--native-source-authority",cwd+"/docs/HIA_NATIVE_SOURCE_AUTHORITY.json"],"controls":["-B","tools/run_hia_unittest_gate.py","tests.test_hia_job_control_v1_release"]}
  assert argv[0]==result["python_executable"] and argv[1:]==tails[label]
  current=maps[map_names[index+1]]
  physical=changed(previous,current);byte_changes=changed(previous,current,("bytes","sha256","git_blob"))
  assert set(physical)<=set(allowed)
  assert top["source_difference"]=={"physical_changed":physical,"bytes_changed":byte_changes}
  phase_reports.append({"label":label,"wall_ns":call["wall_ns"],"returncode":0,"physical_changed":physical,"bytes_changed":byte_changes,"stdout":call["stdout"],"stderr":call["stderr"]})
  previous=current
 assert maps["SOURCE_AFTER_CONTROLS.json"]==maps["SOURCE_AFTER_WORKER.json"]==maps["SOURCE_FINAL.json"]
 final=maps["SOURCE_FINAL.json"];final_tree=tree(final)
 assert final_tree==result["actual_output_tree"]==result["final_source_tree"]=="719df6efdeb73fd6dd02a4be64761d558767a6b3"
 byte_changes=changed(initial,final,("bytes","sha256","git_blob"))
 assert byte_changes==[RELEASE,"examples/hia_bootstrap/worker_install_entry.hiastd"]
 physical=changed(initial,final)
 assert result["complete_source_difference"]==result["final_source_difference"]=={"physical_changed":physical,"bytes_changed":byte_changes}
 assert len(result["actual_outputs"])==18 and {x["source_path"] for x in result["actual_outputs"]}==set((RELEASE,)+RECIPES)
 outputs=[]
 for row in result["actual_outputs"]:
  name=row["source_path"];data=original["generated/"+name]
  assert pin(data)=={k:row[k] for k in ("bytes","sha256","git_blob")}
  assert pin(data)=={k:final[name][k] for k in ("bytes","sha256","git_blob")}
  assert row["mode"]==final[name]["mode"]
  outputs.append({"path":name,"mode":row["mode"],**pin(data),"bytes_changed":name in byte_changes})
 entry=original["generated/examples/hia_bootstrap/worker_install_entry.hiastd"]
 assert pin(entry)=={"bytes":20753,"git_blob":"e37f3a15ce9d29155467cd44a5a74de5d0bffee9","sha256":"88577b148cc0f3adb1d30d4717581482def4d81fce44605c92a429b95b9b4c38"}
 worker=json.loads(original["worker-writer/stdout"]);assert [x["kind"] for x in worker]==list(STAGES)
 for row in worker:
  name="examples/hia_bootstrap/worker_install_"+row["kind"]+".hiastd";p=pin(original["generated/"+name])
  assert row["bytes"]==p["bytes"] and row["sha256"]==p["sha256"]
  assert row["nodes"]<=8192 and row["handles"]<=2048 and row["bytes"]<=1048576
 stderr=original["controls/stderr"]
 assert re.findall(rb"^Ran ([0-9]+) tests? in ",stderr,re.M)==[b"34"] and re.search(rb"\nOK\r?\n?\Z",stderr)
 assert len(re.findall(rb"^test_.*\.\.\. ok$",stderr,re.M))==34
 assert result["tests"]=={"run":34,"skip":0,"retained_scope_methods":5,"stderr":pin(stderr)}
 assert len(result["retained_files"])==32
 for row in result["retained_files"]:
  name=row["path"];assert pin(original[name])=={k:row[k] for k in ("bytes","sha256","git_blob")}
  assert pin(retained[name])==row["retained_compressed"]
 assert result["git_before"]==result["git_after"]=={"head":SOURCE,"tree":TREE}
 report.update(status="FULL_ORIGINAL_READBACK_PASS",source=SOURCE,source_tree=TREE,generated_tree=final_tree,source_files=11419,source_bytes_before=sum(x["bytes"] for x in initial.values()),source_bytes_after=sum(x["bytes"] for x in final.values()),maps={n:{"raw":pin(original[n]),"files":len(maps[n]),"tree":tree(maps[n])} for n in map_names},calls=phase_reports,tests={"run":34,"skip":0,"stderr":pin(stderr),"retained_scope_methods":5},outputs=outputs,changed_output_paths=byte_changes,original_result=pin(original["RESULT.json"]),original_outer_wall_ns=result["wall_ns"],original_65815_maps_recovered=False,normal_generation_qualified_for_source=SOURCE,native_product_qualified=False,installed_worker_qualified=False)
except BaseException:
 report.update(status="FAIL",exception=traceback.format_exc())
finally:
 save("MEMBERS.json",manifest);report["reader_wall_ns"]=time.monotonic_ns()-started
 save("READBACK.json",report);print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report["status"]=="FULL_ORIGINAL_READBACK_PASS" else 1)
