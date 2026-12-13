from pathlib import Path
import hashlib,json,struct
base=Path("/home/qq/hia-audit-38b4-20261213/core08-enum-nominal-custody-38b4")
out=base/"actual-consumer-v2";obs=out/"observations";root=base/"Hepta"
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def load(path):return json.loads(path.read_bytes())
result=load(out/"RESULT.json");q=load(out/"qualification.json")
assert result["passed"] is True and result["tests_run"]==7 and result["errors"]==result["failures"]==result["skipped"]==0
assert q["passed"] is True and q["tests_run"]==7 and not q["skipped"] and not q["errors"] and not q["failures"]
assert result["consumer_owner"]["qualification_seconds"]==120 and result["consumer_owner"]["cleanup_seconds"]==3 and not result["consumer_owner"]["timed_out"]
assert result["consumer_owner"]["cleanup"]["complete"] and result["consumer_owner"]["cleanup"]["observed_echild"] and result["consumer_owner"]["exit_observed_before_deadline"]
before=(out/"SOURCE_BEFORE.json").read_bytes();after=(out/"SOURCE_AFTER.json").read_bytes()
assert before==after and pin(before)==result["source_before"]==result["source_after"]
source=load(out/"SOURCE_BEFORE.json");assert len(source)==10992
for path,sha in source.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==sha,path
native_cold=Path("/home/qq/hia-audit-38b4-20261213/core08-enum-native-closed-1888-38b4/native-cold-storage-v1/cold/final-cold.json")
assert pin(native_cold.read_bytes())==result["cold"]
cold_report=load(native_cold)
assert len(cold_report["source_manifest"])==1888 and all(source[n]==d for n,d in cold_report["source_manifest"].items())
assert not any(n.endswith(".py") for n in cold_report["source_manifest"])
assert result["head"]=="7e59285f92f4bb95f53f7fc2e26d3ed98dd2faf3" and result["cold_source_head"]=="9edc26e5e1af676d639a956b95bd8268ebc9b9cd"
nominal_report=load(out/"nominal/build.json")
assert nominal_report["input_custody"]["source_head"]==result["head"] and nominal_report["input_custody"]["source_tree"]==result["tree"]
assert nominal_report["input_custody"]["host_authoring_is_native_qualified"] is False
def elf_text(raw,kind):
 assert raw[:7]==b"\x7fELF\x02\x01\x01"
 h=struct.unpack_from("<HHIQQQIHHHHHH",raw,16)
 assert h[0]==kind and h[1]==62 and h[2]==1 and h[10]==64
 offset,count,names=h[5],h[11],h[12]
 assert 0<count<=128 and 0<=names<count and offset+count*64<=len(raw)
 rows=[struct.unpack_from("<IIQQQQIIQQ",raw,offset+i*64) for i in range(count)]
 name_section=rows[names];string_table=raw[name_section[4]:name_section[4]+name_section[5]]
 selected=[]
 for row in rows:
  assert row[0]<len(string_table)
  end=string_table.index(b"\0",row[0]);name=string_table[row[0]:end]
  if name==b".text":selected.append(row)
 assert len(selected)==1
 row=selected[0];assert row[1]==1 and row[2]&4 and not row[2]&1 and row[5]>0
 assert row[4]+row[5]<=len(raw)
 return raw[row[4]:row[4]+row[5]]
positive=[("mixed","mixed"),("nested","mixed"),("payloadless","payloadless"),("six_return_slots","six"),("two_aliases_same_identity","mixed")]
patterns=(0,0x00000000ffffff00,0xffffffffffffff00,0x8080808080808000)
programs=[]
for name,profile in positive:
 p=obs/name;consumer_raw=(p/"consumer.json").read_bytes();consumer=json.loads(consumer_raw);delivery=load(p/"delivery.json");observation=load(p/"observation.json")
 assert consumer["schema"]=="hepta.hia.enum-workspace-independent-scalar-consumer.v1"
 assert consumer["passed"] and consumer["all_input_soundness_proved"] is False and consumer["profile"]==profile and consumer["calls"]==1024
 assert consumer["loaded_rx_before"] is True and consumer["loaded_rx_after"] is True
 shared=(p/"subject.so").read_bytes();obj=(p/"subject.o").read_bytes()
 text=elf_text(shared,3);object_text=elf_text(obj,1)
 assert bytes.fromhex(consumer["loaded_text_before_hex"])==bytes.fromhex(consumer["loaded_text_after_hex"])==text
 assert len(text)==consumer["text_bytes"] and 0<=consumer["export_offset"]<len(text)
 assert pin(shared)==delivery["linked_shared"] and pin(obj)==delivery["object"] and pin(text)==delivery["text"]
 assert delivery["external_C_consumer"]["returncode"]==delivery["external_linker"]["returncode"]==0
 assert delivery["finite_calls"]==1024 and delivery["whole_object_bytes_preserved"] and delivery["whole_linked_text_before_after_equal"]
 values=consumer["observations"];assert len(values)==1024
 for i,item in enumerate(values):
  x=i%256;pattern=patterns[i//256];assert item["low_u8"]==x and int(item["argument_u64"])==pattern|x
  wanted=(1000+x+sum((((x+k)&255)<<(8*n)) for n,k in enumerate((1,3,7,15),1))) if profile=="six" else ((29 if x&1 else 11) if profile=="payloadless" else (5000 if x%4==0 else (10000+x if x%4==1 else 20257+x)))
  assert item["expected_u64"]==str(wanted) and item["full_rax_u64"]==str(wanted)
 assert not delivery["all_input_soundness_proved"]
 stdout_files=list(obs.glob("*-"+name+"-consumer.stdout"));assert len(stdout_files)==1
 actual_stdout=stdout_files[0].read_bytes();assert json.loads(actual_stdout)==consumer
 assert pin(actual_stdout)==delivery["external_C_consumer"]["stdout"]
 programs.append({"name":name,"profile":profile,"calls":1024,"entire_return_register_compared":True,"distinct_high_patterns":4,"consumer":pin(consumer_raw),"stdout":pin(actual_stdout),"object":pin(obj),"shared":pin(shared),"whole_loaded_text":pin(text),"original_object_text":pin(object_text),"observed_rx_before_after":True,"independent_finite_expected_match":True,"nominal_layout_slots":delivery["nominal_layout_slots"]})
negative_expected={"same_layout_distinct_nominal_identity":"nominal","duplicate_variant":"nominal","duplicate_field_within_variant":"nominal","nonexhaustive_match":"nominal","unknown_variant":"nominal","wrong_payload_type":"nominal","stored_readbuf_payload":"nominal","stored_mutbuf_payload":"nominal","exported_payload_exposes_private_type":"types","enum_record_cycle":"types","unresolved_type_import":"types","generic_enum":"framing","enum_payload_occurrences_above_16":"framing"}
negative=[]
for name,stage in negative_expected.items():
 p=obs/name;raw=(p/"observation.json").read_bytes();row=json.loads(raw)
 assert row["accepted"] is False and row["completed"] is False
 assert row["native_stage_capture"]["failed_stage"]==stage
 assert not list(p.glob("*.o")) and not list(p.glob("*.so"))
 for name2,expected in row["buffers"].items():assert pin((p/name2).read_bytes())==expected
 if stage=="nominal":
  refusal=row["native_nominal_refusal"];assert refusal["admission"]["returncode"]==2 and refusal["diagnostic"]["returncode"]==2
  assert refusal["admission"]["execution"]==refusal["diagnostic"]["execution"]=="sealed-memfd-exec"
  assert not refusal["admission"]["runtime_executable_dependencies"] and not refusal["diagnostic"]["runtime_executable_dependencies"]
 negative.append({"name":name,"stage":stage,"observation":pin(raw),"error":row["error"],"no_publishable_object":True})
review={"schema":"hepta.audit.enum-workspace-independent-retained-review.v1","passed":True,"source_head":result["head"],"candidate_tree":result["tree"],"native_cold_source_head":result["cold_source_head"],"native_cold_report":result["cold"],"source_files":len(source),"source_map":pin(before),"source_bytes_read_back_equal":True,"source_native_registered":True,"native_input_count":1888,"native_source_bytes_exactly_identical":result["native_source_bytes_exactly_identical"],"native_implementation_source_cold_qualified":True,"whole_host_checkout_cold_qualified":False,"result":pin((out/"RESULT.json").read_bytes()),"qualification":pin((out/"qualification.json").read_bytes()),"test_methods":7,"tests_skipped":0,"complete_nominal_program_compiled_in_this_attempt":True,"enum_and_legacy_components_reused_from_same_native_domain":9,"public_core_json_compiler_reused_from_same_native_domain":True,"programs":programs,"total_full_rax_observations":sum(p["calls"] for p in programs),"negative_cases":negative,"native_programs_executed_by_this_review":False,"all_input_soundness_proved":False,"whole_language_qualified":False,"supervisor":{"work_seconds":120,"cleanup_seconds":3,"cleanup_complete":True,"echild_observed":True,"timed_out":False}}
review["original_read_only_attempt"]={"job_id":"1a270a9ed6a-10ced-1486f","historical_execution_outcome":"unknown","future_original_launch_fenced":True,"fence_sha256":"caf7123154c3111947b52ec6e47078872f6c957e4e4e3d1f89f2f9fd5fd9f201"}
path=out/"INDEPENDENT_RETAINED_REVIEW_V2.json"
with path.open("xb") as f:f.write(enc(review))
print(json.dumps({"review":str(path),"pin":pin(path.read_bytes()),"programs":len(programs),"actual_full_rax_observations":5120,"negative_cases":len(negative),"source_map":pin(before),"passed":True},sort_keys=True))
