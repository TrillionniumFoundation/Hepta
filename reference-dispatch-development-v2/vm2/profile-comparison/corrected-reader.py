"""Read every original/new profile row and caller; execute no candidate or oracle."""
import hashlib,json,os,pstats,stat
from pathlib import Path
OLD=Path("/home/alex/HeptaRuntimeTasks/hia-f30-slot-vm-profile-a0c846c577cc-v1")
NEW=Path("/home/alex/HeptaRuntimeTasks/hia-source49-reference-v2-profile-a0c846c577cc-v1")
OUT=NEW/"complete-comparison-v3"
OUT.mkdir(mode=0o700,exist_ok=False)
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
captures={}
def read(path):
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
 identity={k:str(getattr(s,k)) for k in FIELDS}
 raw=path.read_bytes()
 assert identity=={k:str(getattr(path.lstat(),k)) for k in FIELDS}
 captures[str(path)]={"pin":pin(raw),"identity":identity}
 return raw
def wire(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=True,allow_nan=False)+"\n").encode()
def save(name,v):
 raw=wire(v)
 with (OUT/name).open("xb") as f:f.write(raw)
 return pin(raw)
documents={}
for label,root,source in (("old",OLD,"/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1/source"),("new",NEW,"/home/alex/HeptaRuntimeTasks/hia-source49-reference-v2-controls-a0c846c577cc-v2/source")):
 obs=root/"evidence/observation"
 diagnostic=json.loads(read(obs/"diagnostic-result.json"))
 assert diagnostic["status"]=="DIAGNOSTIC_COMPLETED" and diagnostic["original49_qualified"] is False
 raw=read(obs/"complete-profile.json");assert pin(raw)==diagnostic["profile"]
 table=json.loads(raw)
 pstat_raw=read(obs/"complete-profile.pstats");assert pin(pstat_raw)==table["raw_pstats"]
 stats=pstats.Stats(str(obs/"complete-profile.pstats"))
 assert table["total_calls"]==stats.total_calls and table["primitive_calls"]==stats.prim_calls and table["total_own_seconds"]==stats.total_tt
 rows={}
 for row in table["all_functions"]:
  key=tuple(row["function"])
  assert key not in rows
  primitive,total,own,cumulative,callers=stats.stats[key]
  assert (row["primitive_calls"],row["total_calls"],row["own_seconds"],row["cumulative_seconds"])==(primitive,total,own,cumulative),key
  expected=[{"function":list(k),"raw_stats":list(v) if isinstance(v,tuple) else v} for k,v in sorted(callers.items())]
  assert row["callers"]==expected,key
  normalized=(key[0].replace(source,"@source"),key[1],key[2])
  assert normalized not in rows,normalized
  rows[normalized]=row
 assert len(rows)==len(stats.stats)
 observation=read(obs/"observations.jsonl")
 assert hashlib.sha256(observation).hexdigest()==diagnostic["selected_case_results"][0]["raw_observation_sha256"]
 report=json.loads(read(root/"evidence/controller-report.json"))
 assert report["status"]=="SOURCE_DIAGNOSTIC_COMPLETED" and report["full_source_bytes_and_nine_fields_unchanged"] is True
 documents[label]={"rows":rows,"table":table,"diagnostic":diagnostic,"observations":observation,"controller":report}
old,new=documents["old"],documents["new"]
assert old["observations"]==new["observations"]
assert old["diagnostic"]["original_controller"]["counts"]==new["diagnostic"]["original_controller"]["counts"]
assert old["diagnostic"]["selected_case_results"][0]["started"]==new["diagnostic"]["selected_case_results"][0]["started"]
all_rows=[]
for key in sorted(set(old["rows"])|set(new["rows"])):
 before=old["rows"].get(key);after=new["rows"].get(key)
 delta={field:(after[field] if after else 0)-(before[field] if before else 0) for field in ("primitive_calls","total_calls","own_seconds","cumulative_seconds")}
 all_rows.append({"normalized_function":list(key),"old":before,"new":after,"delta":delta})
groups={}
definitions={
"original_operation":lambda key:key[0]=="@source/hepta/hia_program_runtime.py" and key[2]=="operation",
"reference_handlers":lambda key:key[0]=="<explicit-prepared-vm-operation>",
"independent_invoke":lambda key:key[0]=="<independent-vm-static-blocks>" and key[2]=="invoke",
"gc_collect":lambda key:"collect" in key[2] and ("gc" in key[2] or "built-in method" in key[2]),
"scalar_validation":lambda key:key[2] == "scalar_value_valid",
"independent_active":lambda key:key[0]=="@source/tests/hia_independent_vm.py" and key[2]=="active",
"actual_tick":lambda key:key[0]=="@source/hepta/hia_program_runtime.py" and key[2]=="tick",
}
for name,predicate in definitions.items():
 groups[name]={label:{"total_calls":sum(row["total_calls"] for key,row in data["rows"].items() if predicate(key)),"own_seconds":sum(row["own_seconds"] for key,row in data["rows"].items() if predicate(key)),"cumulative_seconds":sum(row["cumulative_seconds"] for key,row in data["rows"].items() if predicate(key))} for label,data in documents.items()}
comparison={"schema":"hepta.reference-dispatch.complete-profile-comparison.v2","old_new_all_rows":all_rows,"profiled_cases":8,"returned_entries":310,"all_original_rows_and_callers_equal_raw_pstats":True,"whole_raw_observations_equal":True,"original49_qualified":False,"groups":groups,"captures":captures,"old_functions":len(old["rows"]),"new_functions":len(new["rows"]),"old_wall_ns":old["diagnostic"]["selected_case_results"][0]["elapsed_ns"],"new_wall_ns":new["diagnostic"]["selected_case_results"][0]["elapsed_ns"],"old_total_own_seconds":old["table"]["total_own_seconds"],"new_total_own_seconds":new["table"]["total_own_seconds"]}
comparison["classification_correction"]={"prior_summary":pin(read(NEW/"complete-comparison-v2/summary.json")),"group":"scalar_validation","actual_function":"scalar_value_valid","all_profile_rows_unchanged":True,"benchmark_rerun":False}
comparison_pin=save("complete-profile-comparison.json",comparison)
def concise(row):
 return {"function":row["normalized_function"],"old_calls":row["old"]["total_calls"] if row["old"] else 0,"new_calls":row["new"]["total_calls"] if row["new"] else 0,"old_own":row["old"]["own_seconds"] if row["old"] else 0,"new_own":row["new"]["own_seconds"] if row["new"] else 0,"delta_own":row["delta"]["own_seconds"]}
summary={"comparison":comparison_pin,"all_rows_and_callers_checked":True,"old_functions":len(old["rows"]),"new_functions":len(new["rows"]),"old_wall_ns":comparison["old_wall_ns"],"new_wall_ns":comparison["new_wall_ns"],"wall_ratio_new_over_old":int(comparison["new_wall_ns"])/int(comparison["old_wall_ns"]),"groups":groups,"largest_own_increases":[concise(r) for r in sorted(all_rows,key=lambda r:-r["delta"]["own_seconds"])[:20]],"largest_new_own":[concise(r) for r in sorted(all_rows,key=lambda r:-(r["new"]["own_seconds"] if r["new"] else 0))[:20]],"raw_observation_pin":pin(old["observations"]),"whole_raw_observations_equal":True,"original49_qualified":False}
for name,expected in captures.items():
 raw=read(Path(name))
 assert pin(raw)==expected["pin"] and captures[name]==expected,name
summary_pin=save("summary.json",summary)
print(json.dumps({"summary":summary_pin,**summary},sort_keys=True))
