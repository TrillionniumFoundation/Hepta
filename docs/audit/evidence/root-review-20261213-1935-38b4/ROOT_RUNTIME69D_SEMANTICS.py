out=[];pids=set();rows_total=0;abi_total=0;obl_total=0
assert len(workers)==10 and report["status"]=="PASS"
assert len(report["checks"])==112 and all(x is True for x in report["checks"].values())
for path,run in workers:
 group=path[0];profile=projection["execution"][group]
 ad=next(r for r in profile["runs"] if r["worker_pid"]==run["worker_pid"])
 assert run["schema"]==ad["schema"] and run["worker_pid"] not in pids
 pids.add(run["worker_pid"])
 for key in ("loaded_before","loaded_after","artifact_sha256","argument_high_bit_patterns","planned_cases","completed_cases","abi_probe_calls","total_native_ns","warmup","repetitions"):
  assert run[key]==ad[key],key
 for key in ("native_code_executed","full_rax_observed","fresh_execution_process","fresh_supplied_byte_validation","admitted","complete","original_child_deadline_met"):
  assert run[key] is ad[key] is True,key
 for key in ("successor_process_reuse","retained_receipt_authorizes_execution"):
  assert run[key] is ad[key] is False,key
 parent=report
 for part in path[:-1]:parent=parent[part]
 assert parent["returncode"]==0 and parent["termination_confirmed"] is True and parent["status"]=="returned"
 rows=run["observations"];assert len(rows)==ad["observation_count"] and rows[0]==ad["first_observation"]
 for row in rows:
  assert row["mismatch"] is False and row["status"]=="returned"
  assert len(row["values"])==1 and len(row["abi_probe_rax"])==4
  assert all(int(x)==int(row["values"][0]) and 0<=int(x)<256 for x in row["abi_probe_rax"])
 for key in ("loaded_before","loaded_after"):
  bound=run[key]
  assert bound["exact_live_executable_bytes_observed"] is True and bound["exact_sealed_file_bytes_observed"] is True
  assert bound["loaded_mapping"]["serialized_evidence_is_authority"] is False
  assert bound["loaded_executable_sha256"]==bound["image_binding"]["linked_text_sha256"]
  assert bound["image_binding"]["final_image_sha256"]==run["artifact_sha256"]
 assert run["loaded_before"]==run["loaded_after"]
 valid=run["validation"];assert valid["ok"] is True and valid["complete"] is True
 obligations=valid["obligations"];assert len(obligations)==5
 for actual,adv in zip(obligations,ad["obligations"]):
  for key in ("name","expected","result","query_sha256"):assert actual[key]==adv[key],key
  assert actual["expected"]==actual["result"]
 assert [x["result"] for x in obligations]==["sat","unsat","unsat","unsat","unsat"]
 assert valid["claims"]["whole_language_soundness_proved"] is False
 assert valid["claims"]["serialized_receipt_authorizes_execution"] is False
 rows_total+=len(rows);abi_total+=4*len(rows);obl_total+=len(obligations)
 out.append({"profile":group,"worker_pid":run["worker_pid"],"path":path,"observations":len(rows),"abi_probes":4*len(rows),"full_live_bindings_equal":True,"original_parent_terminal":True,"obligations":5})
assert rows_total==1030 and abi_total==4120 and obl_total==50
arm=[]
assert len(projection["arm"])==len(chain["scenes"])==8
for projected,scene in zip(projection["arm"],chain["scenes"]):
 assert projected["directory"]==scene["directory"]
 assert projected["ok"] is False and projected["status"]=="partial_diagnostic"
 original={}
 for name,record in scene["files"].items():
  data=raw["original/"+record["path"]];check(data,record);original[name]=json.loads(data)
 attempt=original["attempt"];worker=original["worker"];outer=original["outer"];diag=original["diagnostic"]
 assert attempt["ok"] is True and attempt["status"]=="smt_validated_not_executed"
 assert attempt["process"]["returncode"]==0 and attempt["process"]["cleanup_confirmed"] is True
 assert worker["ok"] is True and worker["status"]=="smt_validated_not_executed"
 assert worker["native_execution_observed"] is False
 assert outer["ok"] is True and outer["receipt_sha256"]==scene["files"]["attempt"]["sha256"]
 assert diag["ok"] is False and diag["status"]=="partial_diagnostic"
 assert diag["computed_ok"] is True and diag["computed_status"]=="smt_validated_not_executed"
 assert worker["inputs"]==outer["inputs"]
 assert len(projected["queries"])==5
 for q,o in zip(projected["queries"],projected["obligations"]):
  data=raw["original/"+q["path"]];check(data,q)
  assert o["smt2_sha256"]==q["sha256"] and o["result"]==o["expected"]
 assert [o["result"] for o in projected["obligations"]]==["sat","unsat","unsat","unsat","unsat"]
 arm.append({"directory":projected["directory"],"query_count":5,"original_worker_terminal":True,"original_outer_receipt_binding":True,"partial_diagnostic_not_authority":True,"native_target_execution":False})
emit({"schema":"hepta.audit.root-runtime69d-original-archive-review.v1","status":"PASS","public_archive_commit":"a94c88c438e4dacea9fd80e36d0eb168f50e40e1","source_runtime":projection["source_runtime"],"source_hepta":projection["source_hepta"],"archive":index["archive"],"originals_index_sha256":sha(head["manifest_text"].encode()),"original_members":len(raw),"uncompressed_bytes":sum(map(len,raw.values())),"all_original_names_modes_sizes_sha256_checked":True,"joint_report_bytes":len(raw["original/hia-common-native/report.json"]),"joint_report_sha256":sha(raw["original/hia-common-native/report.json"]),"mcp_checks":112,"original_x86_processes":out,"original_x86_observations":rows_total,"original_full_rax_abi_probes":abi_total,"original_x86_obligations":obl_total,"x86_raw_query_files_in_selected_archive":False,"arm_scenes":arm,"original_arm_raw_queries":40,"native_code_executed_by_this_review":False,"solver_executed_by_this_review":False,"execution_authority_granted":False,"whole_language_soundness_proved":False,"all_goal_blockers_closed":False})
