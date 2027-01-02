from pathlib import Path
import base64,hashlib,json,os,re,zipfile
R=Path(__file__).resolve().parent
ZIP=R/"Hepta_CLI_R5_Cloud143_First_Success_Original.zip"
def pin(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def native(s):
 return dict(zip(("dev","ino","mode","nlink","uid","gid","size","mtime_ns","ctime_ns"),(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)))
before=native(ZIP.stat()); zb=ZIP.read_bytes()
assert len(zb)==14600951 and hashlib.sha256(zb).hexdigest()=="38e3122976ee4c0e76f1308a6c50d76f895ba33d2631e111dbfb0676033c7013"
manifest_raw=(R/"MANIFEST.original.json").read_bytes()
assert pin(manifest_raw)=={"bytes":249715,"sha256":"d2a4d17c70b1ad0693f92d0f0a148203f3b8306fb4269896b4cc130aeeadf538","git_blob":"69c960bf5fcf1c998f7ee8a224cf5cdd236297ca"}
manifest=json.loads(manifest_raw); inp=json.loads((R/"EXPECTED_INPUT.json").read_bytes())
assert manifest["source_seed"]=="84ef0b9de72b6d1833132f5c50cd4e5b3b3fbc56"
assert manifest["source_seed_tree"]=="c3d6a82810a972dcf6d3094415e5160978ce0038"
assert manifest["generated_source_tree"]=="54ff8596c8e6d1920bb710c76d644c3f48133bd4"
assert manifest["refs_updated"] is False and manifest["historical_h4021_status"]=="UNKNOWN"
assert manifest["original_budgets"]=={"cleanup":3,"maintenance":1800,"prepare":180,"related":180,"whole":2040}
manifest_rows={x["path"]:x for x in manifest["files"]}
with zipfile.ZipFile(ZIP) as z:
 infos=z.infolist(); assert len(infos)==99 and len(z.namelist())==len(set(z.namelist()))
 raws={i.filename:z.read(i) for i in infos}
 index=[{"path":i.filename,**pin(raws[i.filename]),"zip_mode":i.external_attr>>16,"crc32":format(i.CRC,"08x")} for i in infos]
 assert len(manifest_rows)==manifest["original_file_count"]==95
 assert sum(x["bytes"] for x in manifest_rows.values())==manifest["original_bytes"]==63997872
 part_count=0
 for path,row in manifest_rows.items():
  raw=raws[path]; assert pin(raw)=={k:row[k] for k in ("bytes","sha256","git_blob")}
  offset=0
  for part in row["parts"]:
   assert part["offset"]==offset and 0<=part["bytes"]<=262144
   b=raw[offset:offset+part["bytes"]]
   assert pin(b)=={k:part[k] for k in ("bytes","sha256","git_blob")}
   assert pin(base64.b64encode(b)+b"\n")==part["encoded"]
   offset+=len(b); part_count+=1
  assert offset==len(raw)
 def doc(p): return json.loads(raws[p])
 def bound(ref,path):
  row=manifest_rows[path]
  assert all(ref[k]==row[k] for k in ("bytes","sha256","git_blob")),(path,"bytes pin")
  if "native9" in ref: assert ref["native9"]==row["native9"],(path,"native9 pin")
 final=doc("FINAL.json"); prep=doc("prepare/REPORT.json"); maint=doc("maintenance/REPORT.json"); refresh=doc("maintenance/REFRESH_REPORT.json")
 assert all(d["status"]=="PASS" and d["closure_failures"]==[] for d in (final,prep,maint))
 assert final["github"]["sha"]==manifest["source_seed"] and final["github"]["run_id"]=="53260553766" and final["github"]["run_attempt"]=="1"
 assert prep["head"]==manifest["source_seed"] and prep["tree"]==manifest["source_seed_tree"]
 assert final["candidate_tree"]==maint["candidate_tree"]==manifest["generated_source_tree"]
 assert final["whole_budget_seconds"]==2040 and final["elapsed_seconds"]<2040
 assert final["maintenance_seconds"]==1800 and final["prepare_seconds"]==180 and final["cleanup_seconds"]==3
 for phase,budget,sha in [("prepare",180,"415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"),("maintenance",1800,"45d8226e159a328eeba8daa541b1e1135f282a27cdb9dca395fd9290dd7b256c")]:
  owner=doc(phase+"/owner.json")
  assert owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["timed_out"] is False
  assert owner["qualification_seconds"]==budget and owner["cleanup_seconds"]==3 and owner["implementation_sha256"]==sha
  assert owner["request_sha256"]==pin(raws[phase+"/owner.json.request.json"])["sha256"]
  assert owner["exit_observed_before_deadline"] is True and owner["event_overflow"] is False
  cleanup=owner["cleanup"]
  assert cleanup["complete"] is True and cleanup["observed_echild"] is True and cleanup["leader_reaped"] is True
  assert cleanup["deadline_exceeded"] is False and cleanup["errors"]==[] and cleanup["remaining_direct_children"]==[]
  bound(final[phase],phase+"/REPORT.json"); bound(final["owners"][phase]["receipt"],phase+"/owner.json")
 assert refresh["status"]=="CURRENT" and refresh["mode"]=="write"
 records=refresh["author_records"]
 assert len(records)==maint["completed_stages"]==143
 assert [[x["stage"],x["arguments"]] for x in records]==inp["expected_commands"]
 assert all(type(x["returncode"]) is int and x["returncode"]==0 for x in records)
 bound(maint["refresh_report"],"maintenance/REFRESH_REPORT.json")
 commands=maint["commands"]
 assert [x["label"] for x in commands]==["refresh","related-discovery","related-full","cli-source-discovery","cli-source-full","cli-module-discovery"]
 assert all(x["returncode"]==0 and x["elapsed_seconds"]<=x["budget_seconds"] for x in commands)
 assert 0<commands[0]["budget_seconds"]<=1800 and all(0<x["budget_seconds"]<=180 for x in commands[1:])
 for cmd in commands:
  for stream in ("stdout","stderr"): bound(cmd[stream],"maintenance/"+cmd["label"]+"."+stream)
 related=doc("maintenance/related-discovery.stdout"); source=doc("maintenance/cli-source-discovery.stdout"); module=doc("maintenance/cli-module-discovery.stdout")
 assert related["selectors"]==inp["related_selectors"] and related["count"]==len(related["ids"])==144
 assert source=={"selectors":inp["cli_source_selectors"],"count":28,"ids":inp["cli_expected_source_ids"]}
 assert module=={"selectors":inp["cli_module_selectors"],"count":69,"ids":inp["cli_expected_module_ids"]}
 assert [x for x in module["ids"] if ".CliNativeTests." in x]==inp["cli_expected_native_ids"] and len(inp["cli_expected_native_ids"])==41
 assert set(module["ids"])==set(source["ids"])|set(inp["cli_expected_native_ids"])
 actual={}
 for label,discovery in (("related-full",related),("cli-source-full",source)):
  stderr=raws["maintenance/"+label+".stderr"].decode()
  matches=list(re.finditer(r"(?m)^test_\S+ \((tests\.[^)]+)\)",stderr))
  ids=[m.group(1) for m in matches]
  assert ids==discovery["ids"],(label,len(ids),discovery["count"])
  for i,m in enumerate(matches):
   block=stderr[m.start():matches[i+1].start() if i+1<len(matches) else len(stderr)]
   assert re.search(r"(?:\.\.\.\s*)?\bok\s*$",block,re.M),(label,m.group(1))
   assert not re.search(r"\.\.\. (?:FAIL|ERROR|skipped|expected failure|unexpected success)",block),(label,m.group(1))
  assert re.search(r"Ran "+str(discovery["count"])+r" tests in [0-9.]+s\s+OK\s*$",stderr)
  actual[label]={"count":len(ids),"ids":ids,"complete_without_skip":True,"stderr":pin(raws["maintenance/"+label+".stderr"])}
 for key in ("full_refresh_passed","related_controls_passed","cli_source_controls_passed","cli_module_discovery_complete"): assert maint[key] is True
 for d in (final,maint,prep):
  for k in ("native_execution_qualified","formal_qualified","release_qualified","source_ref_moved"): assert d[k] is False
 assert final["cli_native_execution_qualified"] is False and maint["cli_native_execution_qualified"] is False
 assert final["historical_h4021_status"]=="UNKNOWN" and final["historical_job_replayed"] is False
 assert final["source_files"]==maint["source_files"]==7505 and final["source_bytes"]==maint["source_bytes"]==303620946
 counts={k:v for k,v in refresh.items() if k not in ("author_records","changed")}
 report={"schema":"hia.cli-r5.actual-source-gates-original-review.v1","status":"PASS","seed":manifest["source_seed"],"seed_tree":manifest["source_seed_tree"],"generated_tree":manifest["generated_source_tree"],"run_id":53260553766,"job_id":164938350688,"attempt":1,"zip":pin(zb),"zip_member_count":len(infos),"zip_expanded_bytes":sum(i.file_size for i in infos),"original_files":95,"original_bytes":63997872,"part_count":part_count,"manifest":pin(manifest_raw),"all_manifest_originals_and_encoded_parts_verified":True,"all_zip_crc_verified":True,"author_stage_count":143,"author_sequence_matches_reviewed_input":True,"refresh_counts":counts,"actual_completed_gates":actual,"cli_native_discovered_ids":inp["cli_expected_native_ids"],"cli_module_discovered_ids":module["ids"],"owners":{p:doc(p+"/owner.json") for p in ("prepare","maintenance")},"final":final,"maintenance_commands":commands,"qualification":"Source maintenance, original four source gates, CLI source controls and full module discovery only; no native CLI execution/formal/release or child CI inheritance.","reader_product_execution":False,"zip_before":before}
after=native(ZIP.stat()); assert after==before; report["zip_after"]=after
for name,obj in (("EXECUTION_REVIEW.json",report),("ARCHIVE_INDEX.json",index)):
 raw=(json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode()
 with (R/name).open("xb") as f:f.write(raw)
 print(json.dumps({"path":name,**pin(raw)}))
print(json.dumps({"status":"PASS","commands":143,"related_tests":144,"cli_source_tests":28,"module_discovery":69,"native_discovered_not_executed":41,"zip_members":99,"original_files":95,"encoded_parts":part_count}))
