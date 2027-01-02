import hashlib,json,re,time
from pathlib import Path
root=Path("/tmp/hia-root-r52-a79e-r1");start=time.monotonic()
raw=json.loads((root/"CORE2B7_RETAINED_CARRIER_RAW.json").read_bytes())["utf8"].encode()
def pin(p,b):
 assert len(b)==p["bytes"]
 assert hashlib.sha256(b).hexdigest()==p["sha256"]
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==p["git_blob"]
pin({"bytes":1348759,"sha256":"5564cac85442ac64c8420e09f4d06f8b1360262d9db24f689380547c92eae6d8","git_blob":"6531f3d94054ca2703de18ef2f02d672f0985e62"},raw)
c=json.loads(raw);files={}
for f in c["files"]:
 b=f["utf8"].encode();pin(f,b);assert f["path"] not in files;files[f["path"]]=b
assert len(files)==47 and sum(map(len,files.values()))==1244021
def obj(path):return json.loads(files[path])
fin=obj("originals/FINAL.json");maint=obj("originals/maintenance/REPORT.json")
assert fin["status"]==maint["status"]=="PASS"
assert fin["candidate_tree"]==maint["candidate_tree"]==c["child_tree"]=="548f9bd949ae7271d53fa5ab41c0381e42513145"
assert c["seed"]=="ae8eec6f88bc1adce0f956c34593437206fa7100"
assert c["child"]=="2b7ea66096e3e4d1405b768fcff187a2959d3696"
assert c["run"]=="53277014169" and c["job"]=="164990734793" and c["attempt"]==1
assert fin["source_files"]==7511 and fin["source_bytes"]==303865034
assert (fin["prepare_seconds"],fin["maintenance_seconds"],fin["whole_budget_seconds"],fin["cleanup_seconds"])==(180,1800,2040,3)
assert maint["completed_stages"]==143 and len(maint["commands"])==14
assert fin["closure_failures"]==maint["closure_failures"]==[]
groups={}
for prefix,n,field in [("related",144,"related"),("cli-source",28,"cli_source"),("proof-source",24,"proof_source"),("source-map-source",69,"source_map_source"),("json-spans-source",11,"json_spans_source")]:
 d=obj("originals/maintenance/"+prefix+"-discovery.stdout")
 assert d["count"]==len(d["ids"])==len(set(d["ids"]))==n
 err=files["originals/maintenance/"+prefix+"-full.stderr"].decode()
 starts=list(re.finditer(r"^test_[^\n]*?\(([^\n]+)\) \.\.\. ",err,re.M))
 done=[m.group(1) for m in starts]
 assert done==d["ids"],(prefix,len(done),n)
 for index,mark in enumerate(starts):
  end=starts[index+1].start() if index+1<len(starts) else len(err)
  body=err[mark.end():end]
  assert len(re.findall(r"^ok$",body,re.M))==1,(prefix,mark.group(1))
 assert len(re.findall(r"^OK$",err,re.M))==1
 assert re.search(r"^Ran "+str(n)+r" tests in [^\n]+\n",err,re.M)
 assert not re.search(r"^FAILED|\.\.\. (?:FAIL|ERROR|skipped)",err,re.M)
 assert not files["originals/maintenance/"+prefix+"-full.stdout"]
 assert maint[field+"_natural_count"]==n
 pin(maint[field+"_natural_ids"],files["originals/maintenance/"+prefix+"-discovery.stdout"])
 groups[prefix]={"natural_ids":n,"complete_success_lines":len(done),"single_OK":True,"stdout_empty":True}
for prefix,n,source in [("cli",69,28),("source-map",91,69),("json-spans",14,11)]:
 d=obj("originals/maintenance/"+prefix+"-module-discovery.stdout")
 assert d["count"]==len(d["ids"])==n
 assert fin[prefix.replace("-","_")+"_native_discovered_count"]==n-source
 assert fin[prefix.replace("-","_")+"_native_execution_qualified"] is False
for phase,budget in [("prepare",180),("maintenance",1800)]:
 o=obj("originals/"+phase+"/owner.json")
 assert o["qualification_seconds"]==budget and o["cleanup_seconds"]==3
 assert o["returncode"]==0 and not o["timed_out"]
 assert o["cleanup"]["complete"] and o["cleanup"]["observed_echild"] and not o["cleanup"]["remaining_direct_children"]
 assert not o["cleanup"]["errors"] and not o["cleanup"]["deadline_exceeded"]
assert not fin["native_execution_qualified"] and not fin["formal_qualified"] and not fin["release_qualified"]
report={"schema":"hia.root.core2b7-retained-source-original-review.v1","status":"PASS_BYTES_NATURAL_IDS_AND_OWNER_RECORDS","seed":c["seed"],"child":c["child"],"child_tree":c["child_tree"],"run":c["run"],"job":c["job"],"attempt":1,"full_carrier_pin_verified":True,"embedded_files":47,"embedded_bytes":1244021,"source_files":7511,"source_bytes":303865034,"authors":143,"commands":14,"groups":groups,"native_discovery_only":{"cli":41,"source_map":22,"json_spans":3},"original_whole_elapsed_seconds":fin["elapsed_seconds"],"original_maintenance_elapsed_seconds":maint["elapsed_seconds"],"both_original_owners_complete_ECHILD":True,"project_executions":0,"native_qualified":False,"formal_qualified":False,"release_qualified":False,"reader_elapsed_seconds":time.monotonic()-start}
(root/"CORE2B7_RETAINED_ROOT_REVIEW.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report))

