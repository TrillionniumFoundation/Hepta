"""Pure data comparison of four complete fixed diagnostic profiles; no VM execution."""
from pathlib import Path
import hashlib,json,pstats
BASE=Path(__file__).parent
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def wire(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=True,allow_nan=False)+"\n").encode()
def save(name,value):
 raw=wire(value);(BASE/name).write_bytes(raw);assert (BASE/name).read_bytes()==raw
 return pin(raw)
ROOTS={
 "baseline":"/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1/source",
 "vm2":"/home/alex/HeptaRuntimeTasks/hia-source49-reference-v2-controls-a0c846c577cc-v2/source",
 "vm3":"/home/alex/HeptaRuntimeTasks/hia-source49-reference-v3-controls-a0c846c577cc-v1/source",
 "vm4":"/home/alex/HeptaRuntimeTasks/hia-source49-reference-v4-controls-a0c846c577cc-v1/source",
}
documents={};captures={}
for label,source in ROOTS.items():
 prefix=label+"-" if label!="vm4" else ""
 files={"profile":prefix+"profile.json" if label!="vm4" else "complete-profile.json","pstats":prefix+"profile.pstats" if label!="vm4" else "complete-profile.pstats","diagnostic":prefix+"diagnostic-result.json","owner":prefix+"controller-report.json","observations":label+"-observations.jsonl"}
 raw={k:(BASE/v).read_bytes() for k,v in files.items()}
 captures[label]={k:{"file":files[k],**pin(v)} for k,v in raw.items()}
 table=json.loads(raw["profile"]);diag=json.loads(raw["diagnostic"]);owner=json.loads(raw["owner"])
 assert diag["status"]=="DIAGNOSTIC_COMPLETED" and diag["original49_qualified"] is False
 assert diag["original_full_gate_status"]=="HOLD" and diag["original_full_gate_returncode"]==1 and diag["original_full_gate_planned"]==7574
 assert pin(raw["profile"])==diag["profile"] and pin(raw["pstats"])==table["raw_pstats"]
 stats=pstats.Stats(str(BASE/files["pstats"]))
 assert (stats.total_calls,stats.prim_calls,stats.total_tt)==(table["total_calls"],table["primitive_calls"],table["total_own_seconds"])
 rows={}
 for row in table["all_functions"]:
  key=tuple(row["function"]);primitive,total,own,cumulative,callers=stats.stats[key]
  assert (row["primitive_calls"],row["total_calls"],row["own_seconds"],row["cumulative_seconds"])==(primitive,total,own,cumulative)
  assert row["callers"]==[{"function":list(k),"raw_stats":list(v) if isinstance(v,tuple) else v} for k,v in sorted(callers.items())]
  normalized=(key[0].replace(source,"@source"),key[1],key[2]);assert normalized not in rows;rows[normalized]=row
 assert len(rows)==len(stats.stats)
 selected=diag["selected_case_results"]
 assert len(selected)==1 and selected[0]["started"]==selected[0]["stopped"] and len(selected[0]["started"])==8 and selected[0]["failures"]==[]
 assert hashlib.sha256(raw["observations"]).hexdigest()==selected[0]["raw_observation_sha256"]
 assert diag["original_controller"]["counts"]["returned_entries"]==310 and diag["forbidden_execution_attempts"]==[]
 assert owner["status"]=="SOURCE_DIAGNOSTIC_COMPLETED" and owner["full_source_bytes_and_nine_fields_unchanged"] is True
 assert owner["actual_owner"]["qualification_seconds"]==60 and owner["actual_owner"]["cleanup_seconds"]==3
 assert owner["actual_owner"]["returncode"]==0 and owner["actual_owner"]["timed_out"] is False
 assert owner["actual_owner"]["cleanup"]["observed_echild"] is True and owner["actual_owner"]["cleanup"]["remaining_direct_children"]==[]
 documents[label]={"table":table,"rows":rows,"diagnostic":diag,"owner":owner,"observations":raw["observations"]}
baseline=documents["baseline"];new=documents["vm4"]
for label,data in documents.items():
 assert data["observations"]==baseline["observations"]
 assert data["diagnostic"]["selected_case_results"][0]["started"]==baseline["diagnostic"]["selected_case_results"][0]["started"]
 assert data["diagnostic"]["original_controller"]["counts"]==baseline["diagnostic"]["original_controller"]["counts"]
definitions={
 "original_operation":lambda key:key[0]=="@source/hepta/hia_program_runtime.py" and key[2]=="operation",
 "reference_handlers":lambda key:key[0]=="<explicit-prepared-vm-operation>",
 "reference_blocks":lambda key:key[0]=="<independent-vm-reference-block>",
 "independent_invoke":lambda key:key[0]=="<independent-vm-static-blocks>" and key[2]=="invoke",
 "gc_collect":lambda key:"gc.collect" in key[2],
 "scalar_validation":lambda key:key[2]=="scalar_value_valid",
 "independent_active":lambda key:key[0]=="@source/tests/hia_independent_vm.py" and key[2]=="active",
 "actual_tick":lambda key:key[0]=="@source/hepta/hia_program_runtime.py" and key[2]=="tick",
}
groups={name:{label:{"function_count":sum(1 for key in data["rows"] if predicate(key)),"total_calls":sum(row["total_calls"] for key,row in data["rows"].items() if predicate(key)),"own_seconds":sum(row["own_seconds"] for key,row in data["rows"].items() if predicate(key)),"cumulative_seconds":sum(row["cumulative_seconds"] for key,row in data["rows"].items() if predicate(key))} for label,data in documents.items()} for name,predicate in definitions.items()}
comparisons={}
for before_label in ["baseline","vm2","vm3"]:
 old=documents[before_label];rows=[]
 for key in sorted(set(old["rows"])|set(new["rows"])):
  before=old["rows"].get(key);after=new["rows"].get(key)
  delta={field:(after[field] if after else 0)-(before[field] if before else 0) for field in ("primitive_calls","total_calls","own_seconds","cumulative_seconds")}
  rows.append({"normalized_function":list(key),"before":before,"after":after,"delta":delta})
 comparisons[before_label+"_to_vm4"]=rows
stages={}
for label,data in documents.items():
 diag=data["diagnostic"];owner=data["owner"];events=owner["actual_owner"]["events"]
 start=next(e["monotonic_ns"] for e in events if e["kind"]=="qualification_started")
 stop=next(e["monotonic_ns"] for e in events if e["kind"]=="qualification_exit_observed")
 stages[label]={"profiled_wall_ns":diag["selected_case_results"][0]["elapsed_ns"],"child_total_ns":diag["elapsed_ns"],"outside_profiled_observe_ns":str(int(diag["elapsed_ns"])-int(diag["selected_case_results"][0]["elapsed_ns"])),"controller_total_ns":owner["elapsed_ns"],"owner_observed_ns":str(stop-start),"cleanup_ns":str(owner["actual_owner"]["cleanup"]["elapsed_ns"])}
envelope=json.loads((BASE/"phase-files-envelope.json").read_text())
phase=envelope.get("structuredContent") or json.loads(envelope["content"][0]["text"])
phase_times={Path(f["path"]).name:int(f["version"].split(":")[3]) for f in phase["files"]}
window={"runtime_to_admitted_ns":str(phase_times["admitted-selection.json"]-phase_times["runtime.json"]),"admitted_to_report_ns":str(phase_times["report.json"]-phase_times["admitted-selection.json"]),"source":"fixed original file versions from H full-file read","limit":"Filesystem realtime metadata window, not an isolated monotonic prepare timer."}
limits="One same-host eight-case cProfile diagnostic per version. Observation time includes cProfile. Outside-observe includes preparation and evidence work. Group cumulative times overlap, so cannot be added. No original 7574/1800 gate ran in this comparison."
comparison={"schema":"hepta.reference-dispatch.complete-four-profile-comparison.v1","profiles":{label:{"functions":len(data["rows"]),"total_calls":data["table"]["total_calls"],"primitive_calls":data["table"]["primitive_calls"],"total_own_seconds":data["table"]["total_own_seconds"]} for label,data in documents.items()},"comparisons":comparisons,"all_four_complete_rows_and_callers_equal_original_pstats":True,"all_four_complete_raw_observations_equal":True,"groups":groups,"stages":stages,"vm4_initialization_metadata_window":window,"captures":captures,"limits":limits,"benchmark_rerun":False,"original49_qualified":False,"candidate_decision":"REJECT_VM4_AS_SPEEDUP"}
comparison_pin=save("four-profile-comparison.json",comparison)
def concise(row):
 return {"function":row["normalized_function"],"before_calls":row["before"]["total_calls"] if row["before"] else 0,"after_calls":row["after"]["total_calls"] if row["after"] else 0,"before_own":row["before"]["own_seconds"] if row["before"] else 0,"after_own":row["after"]["own_seconds"] if row["after"] else 0,"delta_own":row["delta"]["own_seconds"]}
summary={"schema":"hepta.reference-dispatch.four-profile-summary.v1","comparison":comparison_pin,"profiles":comparison["profiles"],"groups":groups,"stages":stages,"wall_ratio_vm4_over":{label:int(stages["vm4"]["profiled_wall_ns"])/int(stages[label]["profiled_wall_ns"]) for label in ["baseline","vm2","vm3"]},"largest_self_increases_vs_baseline":[concise(row) for row in sorted(comparisons["baseline_to_vm4"],key=lambda row:-row["delta"]["own_seconds"])[:20]],"largest_self_increases_vs_vm3":[concise(row) for row in sorted(comparisons["vm3_to_vm4"],key=lambda row:-row["delta"]["own_seconds"])[:20]],"all_four_complete_rows_and_callers_equal_original_pstats":True,"all_four_complete_raw_observations_equal":True,"raw_observation":pin(new["observations"]),"vm4_initialization_metadata_window":window,"original49_qualified":False,"candidate_decision":"REJECT_VM4_AS_SPEEDUP","limits":limits}
saved=save("four-profile-summary.json",summary)
print(json.dumps({"summary":saved,"comparison":comparison_pin,"groups":groups,"stages":stages,"window":window,"ratios":summary["wall_ratio_vm4_over"]},sort_keys=True))

