"""Read D21 source/root/report edges and raw receipts only. Execute no artifact."""
import hashlib,json,struct,zipfile
from pathlib import Path
ROOT=Path("/workspace/scratch/a0c846c577cc/d21-root")
OUT=Path("/tmp/hia-d21-independent-a0c846c577cc-v1")
RAW=OUT/"raw/evidence"
SOURCE_PREFIX="/home/runner/work/Hepta/Hepta/"
ARTIFACT_PREFIX="/home/runner/work/_temp/hia-native-source-derivation/"
HEAD="398a5507e1b141028d8df4c5348bc968c4817dc9"
TREE="d5d80a0821b2810da429534f9119903db543b58e"
EXTRAS=("examples/hia_bootstrap/cold_build_plans/build-plan.json",
        "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json")
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def p2(row):return {key:row[key] for key in ("bytes","sha256")}
def equal_pin(left,right):
 assert p2(left)==p2(right),(left,right)
 if "git_blob" in left:assert left["git_blob"]==right["git_blob"]
def manifest(raw):
 assert raw[:8]==b"HIASXM01" and len(raw)>=32
 count,version,reserved=struct.unpack_from("<3Q",raw,8);assert version==1 and reserved==0
 rows={};at=32
 for _ in range(count):
  assert at+48<=len(raw)
  n,size=struct.unpack_from("<2Q",raw,at);assert n>0 and at+48+n<=len(raw)
  name=raw[at+48:at+48+n].decode("ascii")
  assert name not in rows and not name.startswith("/") and ".." not in name.split("/")
  rows[name]={"bytes":size,"sha256":raw[at+16:at+48].hex()}
  at+=48+n
 assert at==len(raw) and list(rows)==sorted(rows)
 return rows
def owner(raw):
 assert len(raw)>=256 and raw[:8]==b"HIACOR01"
 w=struct.unpack_from("<32Q",raw)
 assert len(raw)==256+w[18]*48+w[16]*40
 assert w[1]==0 and w[9]==0 and w[6:8]==(180,3000000000)
 assert w[11:14]==(1,1,1) and w[10]==w[14]==w[15]==w[17]==w[21]==w[24]==0
 assert w[22]==1 and w[16]<=16384 and w[18]<=4096
 assert w[25:]==(4096,16384,65536,1,0,0,0)
 assert w[5]==w[4]+180000000000 and w[4]<=w[19]<=w[5]
 assert w[20]==w[19]+3000000000 and w[19]<=w[23]<=w[20]
 children=[struct.unpack_from("<6Q",raw,256+i*48) for i in range(w[18])]
 events=[struct.unpack_from("<5Q",raw,256+w[18]*48+i*40) for i in range(w[16])]
 identities={(c[0],c[1]):c for c in children}
 assert len(identities)==len(children)
 assert all(c[4]==w[2] and c[5]&2 and c[5]<=3 for c in children)
 assert all(w[4]<=e[1]<=w[23] and 1<=e[0]<=5 for e in events)
 assert [e[1] for e in events]==sorted(e[1] for e in events)
 assert sum(e[0]==1 and e[2]==w[8] and e[3:]==(0,0) for e in events)==1
 assert sum(e[0]==3 and e[2]==w[8] for e in events)==1
 for key,c in identities.items():
  assert sum(e[0]==2 and (e[2],e[3])==key and e[4]==c[2] for e in events)==1
  assert sum(e[0]==5 and (e[2],e[3])==key for e in events)==1
  assert sum(e[0]==4 and (e[2],e[3])==key and e[4]==9 for e in events)==bool(c[5]&1)
 assert all((e[2],e[3]) in identities for e in events if e[0] in (2,4,5))
 reap=[e for e in events if e[0]==5 and e[2]==w[8]]
 assert len(reap)==1 and reap[0][4]==w[9]
 return {"pin":pin(raw),"header_words":list(w),"children":[list(c) for c in children],"events":[list(e) for e in events],
         "status":0,"request_budget_seconds":180,"cleanup_budget_seconds":3,
         "request_elapsed_ns":w[19]-w[4],"cleanup_elapsed_ns":w[23]-w[19],
         "all_PID_starttime_reaps_exact":True,"final_children_empty_and_kernel_ECHILD":True}
def main():
 source_raw=Path("/workspace/scratch/a0c846c577cc/f21-root/actual-authoring/selected/source-after.json").read_bytes()
 assert hashlib.sha256(source_raw).hexdigest()=="8595aac9672536c247b119b5442eb48f7bd20991d5ab9a52b8bf52c213e5d102"
 S={row["path"]:row for row in json.loads(source_raw)}
 archives=json.loads((OUT/"archive-readback.json").read_text())
 A={row["path"]:row for row in archives["evidence"]["members"]}
 captures=[]
 with zipfile.ZipFile(ROOT/"evidence/original.zip") as zipdata:
  def asset(name):
   assert name in A,name
   raw=(RAW/name).read_bytes() if (RAW/name).is_file() else zipdata.read(name)
   equal_pin(pin(raw),A[name])
   return raw
  def document(name):return json.loads(asset(name))
  def resolve(path):
   if path.startswith(SOURCE_PREFIX):
    name=path[len(SOURCE_PREFIX):];assert name in S,name;return S[name]
   assert path.startswith(ARTIFACT_PREFIX),path
   name=path[len(ARTIFACT_PREFIX):];assert name in A,name;return A[name]
  def source_map(value):
   for name,row in value.items():
    assert name in S,name;equal_pin(row,S[name])
   return len(value)
  def capture_map(label,value,extra_pins):
   counts={"source":0,"artifact":0,"missing_original_development_JSON":0};gaps=[]
   for path,row in value.items():
    if path.startswith(SOURCE_PREFIX) and path[len(SOURCE_PREFIX):] in EXTRAS:
     name=path[len(SOURCE_PREFIX):];equal_pin(row,extra_pins[name])
     assert name not in S and name not in A
     gaps.append({"path":name,**p2(row),"original_raw_bytes_retained":False,"status":"OPEN_MISSING_ORIGINAL_RAW_DEVELOPMENT_CONSUMER_INPUT"})
     counts["missing_original_development_JSON"]+=1
    else:
     equal_pin(row,resolve(path));counts["source" if path.startswith(SOURCE_PREFIX) else "artifact"]+=1
    if "identity" in row:
     ident=row["identity"];assert len(ident)==9 and ident[3]==1 and ident[6]==row["bytes"] and ident[2]&0o170000==0o100000
   captures.append({"report":label,"total":len(value),"bound":counts,"unresolved":gaps})
  def invocations(name,value):
   for i,row in enumerate(value):
    assert row["returncode"]==0 and row["stderr"]["bytes"]==0
    equal_pin(row["executable_pin"],resolve(row["executable"]))
    prefix=f"{name}/calls/{i:03d}-{row['label']}."
    for field,suffix in (("input","stdin.bin"),("stdout","stdout.bin"),("stderr","stderr.bin")):
     equal_pin(row[field],A[prefix+suffix])
   return len(value)
  delivery=document("delivery-manifest.json")
  assert delivery["source"]=={"head":HEAD,"tree":TREE,"tracked_status":""}
  reports={name:document(name) for name in delivery["reports"]}
  assert len(reports)==6
  for name,expected in delivery["reports"].items():
   equal_pin(expected,A[name]);assert reports[name]["passed"] is True
   assert reports[name].get("whole_cold_qualified",False) is False
   assert reports[name].get("whole_native_delivery_qualified",False) is False
   assert reports[name].get("whole_native_distribution_qualified",False) is False
  prep=reports["preparation/report.json"];seed=reports["preseed/report.json"]
  build=reports["build/qualification.json"];export=reports["bootstrap.export.json"]
  author=reports["authoring/report.json"];front=reports["frontend/qualification.json"]
  assert prep["base_commit"]==build["source_head"]==HEAD
  assert prep["changed_sources"]==[] and prep["source_count"]==build["source_count"]==1897
  assert prep["phase_count"]==60 and prep["qualification_nodes"]==479882
  sm=asset("build/toolchain/source.manifest.hiasxm")
  assert sm==asset("preparation/source-manifest.hiasxm")
  native=manifest(sm);assert len(native)==1897
  assert sum(x["bytes"] for x in native.values())==prep["source_bytes"]==343342889
  for name,row in native.items():equal_pin(row,S[name])
  source_hashes=document("preparation/source-manifest.json")
  assert source_hashes=={name:row["sha256"] for name,row in native.items()}
  after=document("preparation/after-source-pins.json")
  assert set(after)==set(native)|set(EXTRAS) and not set(EXTRAS)&set(S)
  for name,row in native.items():equal_pin(row,after[name])
  for value in (prep,build):equal_pin(value["source_manifest"],pin(sm))
  source_counts={"preseed":source_map(seed["sources"]),"bootstrap_export":source_map(export["source_inputs"]),"authoring":source_map(author["author_inputs"]),"frontend_native":source_map(front["native_sources"])}
  assert source_counts=={"preseed":14,"bootstrap_export":1902,"authoring":80,"frontend_native":14}
  source_map(author["outputs"])
  for value in (author,front,export):
   assert value["source_before"]==value["source_after"]=={"head":HEAD,"tree":TREE,"tracked_status":""}
  for label,value in (("authoring/report.json",author),("bootstrap.export.json",export),("frontend/qualification.json",front)):
   capture_map(label,value["capture"],after)
  assert sum(x["bound"]["missing_original_development_JSON"] for x in captures)==2
  original=document("original-roots/original-roots.json")
  assert original["historical_qualification_reused"] is False and len(original["bootstrap"])==7
  historical={x["name"]:p2(x) for x in original["bootstrap"]}
  for row in original["bootstrap"]:equal_pin(row,resolve(row["path"]))
  assert {x["name"]:p2(x) for x in seed["historical_bootstrap_inputs"]}==historical
  current={x["name"]:p2(x) for x in seed["initial_roots"]}
  assert len(current)==7
  for row in seed["initial_roots"]:equal_pin(row,resolve(row["path"]))
  assert {x["name"]:p2(x) for x in build["bootstrap"]}==current
  for row in build["bootstrap"]:equal_pin(row,resolve(row["path"]))
  assert {name for name in current if current[name]!=historical[name]}=={"hia-cold-qualification-driver"}
  deriv=seed["current_root_derivations"]["hia-cold-qualification-driver"]
  equal_pin(deriv["source"],S[deriv["source_path"]]);equal_pin(deriv["product"],current["hia-cold-qualification-driver"])
  assert deriv["independent_complete_byte_comparison"] is True
  equal_pin(deriv["independent_reference_author"],resolve(deriv["independent_reference_author"]["path"]))
  equal_pin(seed["initial_root_receipt"],A["original-roots/original-roots.json"])
  seed_calls=invocations("preseed",seed["invocations"]);assert seed_calls==53
  for name,row in seed["products"].items():equal_pin(row,resolve(row["path"]))
  for i,row in enumerate(prep["calls"]):
   assert row["returncode"]==0
   for field in ("stdout","stderr"):equal_pin(row[field],A[f"preparation/{row['label']}.{field}"])
  tm=asset("build/toolchain/toolchain.manifest.hiasxm");installed=manifest(tm)
  assert len(installed)==build["installed_count"]==47 and installed==build["installed"]
  for name,row in installed.items():equal_pin(row,A["build/toolchain/"+name])
  receipt=asset("build/toolchain/build.receipt")
  assert receipt==asset("build/stdout.bin") and receipt.hex()==build["stdout_hex"]
  assert len(receipt)==128 and receipt[:8]==b"HIATBOK1"
  assert struct.unpack_from("<7Q",receipt,8)==(1,7,1897,47,len(sm),len(tm),0)
  assert receipt[64:96]==hashlib.sha256(sm).digest() and receipt[96:]==hashlib.sha256(tm).digest()
  equal_pin(build["tool_manifest"],pin(tm));equal_pin(build["stdout"],pin(receipt))
  assert asset("build/stderr.bin")==b"" and build["returncode"]==0
  owner_raw=asset("build/toolchain/process-owner.receipt");owned=owner(owner_raw)
  equal_pin(build["owner_receipt"],pin(owner_raw))
  assert owned["request_elapsed_ns"]==build["native_nested_ns"]==62801163102
  assert owned["cleanup_elapsed_ns"]==build["native_cleanup_ns"]==5923899
  assert build["native_qualification_limit_seconds"]==180 and build["native_cleanup_limit_seconds"]==3
  assert build["wall_elapsed_ns"]==101022087720 and build["wall_elapsed_ns"]<360000000000
  stages=[]
  assert len(build["stages"])==7 and export["original_stages"]==build["stages"]
  for i,stage in enumerate(build["stages"]):
   assert stage["id"]==i
   plan_name=f"examples/hia_bootstrap/cold_build_plans/{i:02d}-{stage['name']}.hiacases"
   plan=S[plan_name];assert plan["sha256"]==stage["plan_sha256"] and plan_name in native
   rec=asset(f"build/toolchain/build-evidence/s{i}/driver.receipt")
   journal=A[f"build/toolchain/build-evidence/s{i}/evidence.hiaqj"]
   equal_pin(stage["receipt"],pin(rec));equal_pin(stage["journal"],journal)
   assert len(rec)==64 and struct.unpack_from("<4Q",rec)==(int.from_bytes(b"HIAQOK01","little"),stage["nodes"],plan["bytes"],journal["bytes"])
   assert rec[32:].hex()==journal["sha256"]
   stages.append({"id":i,"name":stage["name"],"nodes":stage["nodes"],"tracked_plan":plan,"receipt":pin(rec),"journal":journal})
  assert sum(x["nodes"] for x in stages)==build["total_nodes"]==4818
  trace=asset("build/execution.trace");equal_pin(build["execution_trace"],pin(trace));lines=trace.decode().splitlines()
  execs=[line for line in lines if " execve(" in line]
  assert len(execs)==build["execve"]==1 and build["argv"][0] in execs[0]
  assert trace.count(b"execveat(")==build["execveat"]==883
  assert all("execveat(" not in line or "AT_EMPTY_PATH" in line or "<unfinished ...>" in line for line in lines)
  D=ROOT/"delivery/decoded"
  braw=(D/"native/bootstrap/linux-x86_64/manifest.json").read_bytes();bman=json.loads(braw)
  fraw=(D/"native/frontend/linux-x86_64/manifest.json").read_bytes();fman=json.loads(fraw)
  equal_pin(export["manifest"],pin(braw));equal_pin(front["bootstrap_manifest"],pin(braw));equal_pin(front["frontend_manifest"],pin(fraw))
  assert bman["source"]=={"commit":HEAD,"tree":TREE,"repository":"TrillionniumFoundation/Hepta"}
  equal_pin(bman["source_manifest"],pin(sm));assert bman["historical_initial_root_inputs"]==historical
  assert bman["executables"]==export["executables"] and len(bman["executables"])==8
  assert bman["construction"]["reports"]==export["original_reports"]
  for name,row in export["original_reports"].items():equal_pin(row,resolve(row["path"]))
  for name,row in bman["executables"].items():
   data=(D/"native/bootstrap/linux-x86_64"/row["path"]).read_bytes();equal_pin(row,pin(data))
   assert data==zipdata.read("bootstrap/"+row["path"])
   if name in current:equal_pin(row,current[name])
   else:assert name=="hia-cold-build";equal_pin(row,A["build/hia-cold-build"])
  equal_pin(fman["bootstrap"]["manifest"],pin(braw))
  assert fman["bootstrap"]["executables"]=={n:p2(r) for n,r in bman["executables"].items()}
  fsource=(D/"native/frontend/linux-x86_64/sources.hiasxm").read_bytes()
  equal_pin(fman["source_manifest"],pin(fsource))
  assert manifest(fsource)==fman["native_sources"]==front["native_sources"]
  source_map(fman["native_sources"])
  iters=[]
  assert len(front["iterations"])==front["independent_rebuilds"]==2
  for i,row in enumerate(front["iterations"],1):
   name=f"frontend/construction-{i}/report.json";equal_pin(row,A[name]);value=document(name)
   assert value["passed"] is True and value["target_or_successor_compiler_used"] is False and value["native_distribution_execution_claimed"] is False
   assert len(value["initial_roots"])==value["bootstrap_root_count"]==7
   assert {x["name"]:p2(x) for x in value["initial_roots"]}==historical
   for x in value["initial_roots"]:equal_pin(x,resolve(x["path"]))
   assert source_map(value["sources"])==14
   n=invocations(f"frontend/construction-{i}",value["invocations"]);assert n==55
   for product,entry in value["products"].items():
    equal_pin(entry,resolve(entry["path"]));equal_pin(entry,fman["executables"][product]);equal_pin(row["products"][product],entry)
    data=zipdata.read(entry["path"][len(ARTIFACT_PREFIX):])
    assert data==(D/"native/frontend/linux-x86_64"/fman["executables"][product]["path"]).read_bytes()
   iters.append({"report":A[name],"all_original_calls":n,"complete_products_equal_actual_delivery":True,"original_seven_historical_roots_bound":True})
  bound=fman["entry_binding"];assert len(bound["order"])==len(bound["sha256"])==9
  expected=[]
  for name in bound["order"]:
   expected.append((bman["executables"][name] if name in bman["executables"] else fman["executables"][name])["sha256"])
  assert bound["sha256"]==expected
  image=(D/"native/frontend/linux-x86_64/bin/hia-native-distribution").read_bytes()
  raw_table=b"".join(bytes.fromhex(x) for x in expected)
  assert image[bound["table_offset"]:bound["table_offset"]+len(raw_table)]==raw_table
  assert front["native_distribution_executed"] is False and front["additional_trust_roots"]==0
  for lane,report in archives.items():
   original_raw=(ROOT/lane/"original.zip").read_bytes();equal_pin(pin(original_raw),report["zip"])
  result={"schema":"hepta.hia.d21.independent-source-root-binding.v1",
   "status":"PASS_EXACT_ROOT_BINDINGS_WITH_TWO_OPEN_ORIGINAL_DEVELOPMENT_JSON_CUSTODY_GAPS",
   "source_head":HEAD,"source_tree":TREE,"complete_supplied_F21_inventory":pin(source_raw),
   "original_artifact_ids":{"delivery":15812042934,"evidence":15811997969},
   "six_delivery_reports":{name:A[name] for name in reports},
   "native_source_manifest":pin(sm),"all1897_native_rows_match_F21_inventory":True,
   "native_source_count":len(native),"native_source_bytes":sum(x["bytes"] for x in native.values()),
   "source_binding_counts":source_counts,"source_capture_bindings":captures,
   "historical_initial_seven_roots":historical,"current_construction_seven_roots":current,
   "original_preseed_calls_with_complete_raw_IO":seed_calls,"preparation_calls_bound":len(prep["calls"]),
   "installed47_original_tool_bytes_verified":True,"seven_original_stages":stages,"total_construction_nodes":4818,
   "original_owner":owned,"outer_observer_elapsed_ns":build["wall_elapsed_ns"],"outer_observer_original_budget_seconds":360,
   "complete_original_exec_trace":{"pin":pin(trace),"execve":1,"execveat":883,"all_execveat_sealed_descriptor_forms":True},
   "bootstrap_export8_complete_actual_bytes_equal":True,"frontend_two_independent_rebuilds":iters,
   "actual_frontend_nine_input_digest_table":{"offset":bound["table_offset"],"bytes":len(raw_table),"sha256":hashlib.sha256(raw_table).hexdigest(),"matches_all_actual_delivered_inputs":True},
   "only_two_manifest_changes":json.loads((OUT/"delivery-file-binding.json").read_text())["changed_files"],
   "original_development_metadata_gap_count":2,"whole_original_evidence_custody_closed":False,
   "whole_cold_qualified":False,"whole_native_delivery_qualified":False,"artifact_executed":False,
   "limits":["Two original generated development plan JSON files were consumed by the original constructor/exporter but were not retained in the original artifact. Their repeated pins are not original raw-byte custody.",
             "Native authority1897 excludes those two development JSON files; the seven actual tracked hiacases plan identities and receipts are independently bound.",
             "This reader checks existing original bytes and declared source inventory. It does not execute any native artifact or create a D21 product ref."]}
  (OUT/"root-binding.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
  print(json.dumps({"result":pin((OUT/"root-binding.json").read_bytes()),"status":result["status"],"native_sources":len(native),"stages":len(stages),"owner_request_ns":owned["request_elapsed_ns"],"owner_cleanup_ns":owned["cleanup_elapsed_ns"],"preseed_calls":seed_calls,"frontend_calls":sum(x["all_original_calls"] for x in iters),"missing_original_development_JSON":2,"artifact_executed":False},sort_keys=True))
if __name__=="__main__":main()
