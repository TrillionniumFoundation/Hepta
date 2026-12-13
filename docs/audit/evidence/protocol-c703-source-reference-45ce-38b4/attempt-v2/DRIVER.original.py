import hashlib,json,os,stat,subprocess,sys,time,traceback
from datetime import datetime,timezone
from pathlib import Path
p=json.load(sys.stdin)
root=Path("/home/qian-qi/hia-audit-38b4-20261211/protocol-c703-source-reference-45ce-38b4")
source=root/"source-v1"
attempt=root/"protocol-attempt-v2"
attempt.mkdir(mode=0o700)
os.umask(0o077)
(attempt/"DRIVER.original.py").write_text(p["driver"])
(attempt/"DRIVER.original.py").chmod(0o400)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def capture(path):
 path=Path(path);st=path.lstat()
 assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and not path.is_symlink(),str(path)
 raw=path.read_bytes();after=path.lstat()
 assert (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns,after.st_ctime_ns),str(path)
 return {"bytes":len(raw),"sha256":sha(raw),"mode":oct(stat.S_IMODE(st.st_mode)),"device":str(st.st_dev),"inode":str(st.st_ino),"mtime_ns":str(st.st_mtime_ns),"ctime_ns":str(st.st_ctime_ns)}
def write(path,raw):
 with Path(path).open("xb") as f:f.write(raw)
 Path(path).chmod(0o400)
def inventory():
 result={}
 for x in source.rglob("*"):
  assert not x.is_symlink()
  if x.is_file():result[str(x.relative_to(source))]=capture(x)
 return result
before=inventory();assert len(before)==10
for name,pin in p["source_pins"].items():assert before[name]["sha256"]==pin,name
cfg_original=Path(p["config"])
assert capture(cfg_original)["sha256"]==p["config_sha256"]
original=cfg_original.read_bytes()
cfg=json.loads(original)
old="/home/qian-qi/hia-audit-38b4-20261211/fixed-oracle-d022-protocol-reference-38b4/protocol-owned-v3"
new=str(attempt/"protocol-owned")
changes=[]
def relocate(value,path=()):
 if isinstance(value,dict):return {k:relocate(v,path+(k,)) for k,v in value.items()}
 if isinstance(value,list):return [relocate(v,path+(str(i),)) for i,v in enumerate(value)]
 if isinstance(value,str) and value.startswith(old+"/"):
  changes.append({"path":list(path),"before":value,"after":new+value[len(old):]})
  return new+value[len(old):]
 return value
cfg=relocate(cfg)
assert len(changes)==5,changes
def reverse(value):
 if isinstance(value,dict):return {k:reverse(v) for k,v in value.items()}
 if isinstance(value,list):return [reverse(v) for v in value]
 return old+value[len(new):] if isinstance(value,str) and value.startswith(new+"/") else value
assert reverse(cfg)==json.loads(original)
config=attempt/"runtime-config.json"
write(config,(json.dumps(cfg,sort_keys=True,indent=2)+"\n").encode())
supply={key:Path(p[key]) for key in ("reference","service","manifest")}
supply["configuration"]=config
supply["baseline_configuration"]=cfg_original
manifest=json.loads(supply["manifest"].read_bytes())
assert manifest["schema"]=="hepta.hia.mcp.controller.v26"
for name,expected in manifest["files"].items():
 q=supply["manifest"].parent/name
 assert q.parent==supply["manifest"].parent and capture(q)["sha256"]==expected
 supply["controller/"+name]=q
worker_manifest=Path(cfg["hia_worker"]["native_helpers_manifest"])
supply["worker_manifest"]=worker_manifest
supply["worker"]=Path(cfg["hia_worker"]["python_executable"])
supply_before={name:capture(path) for name,path in supply.items()}
for name in ("reference","service","manifest"):
 assert supply_before[name]["sha256"]==p[name+"_sha256"]
assert supply_before["reference"]["bytes"]==24339384
assert supply_before["worker_manifest"]["sha256"]==cfg["hia_worker"]["native_helpers_sha256"]
assert supply_before["worker"]["sha256"]==p["worker_image_sha256"]
assert supply_before["worker"]["bytes"]==764765
selection=attempt/"selection"
output=attempt/"protocol"
command=["/usr/bin/python3","-I","-B",str(source/"tools/qualify_hia_mcp_service_protocol_source_reference.py"),
 "--reference-profile","45ce-c703-native-rust195-source-reference-20261213-v1",
 "--selection-dir",str(selection),"--service",str(supply["service"]),"--service-sha256",p["service_sha256"],
 "--reference",str(supply["reference"]),"--config",str(config),
 "--manifest",str(supply["manifest"]),"--manifest-sha256",p["manifest_sha256"],"--output",str(output)]
env={k:v for k,v in os.environ.items() if not k.startswith(("HEPTA_HIA_","HIA_LOCAL_MCP_","HIA_TRANSPORT_","HEPTA_EFFECT_OWNER_"))}
env.update(PYTHONDONTWRITEBYTECODE="1")
record={"schema":"hepta.audit.fixed-c703-source-reference-actual-gate.v1","passed":False,"started":datetime.now(timezone.utc).isoformat(),
 "source_commit":"05010656b3fbde9837696eecc2f32b4598600223","source_tree":"1489b92c861fa4131021dac85e9f65e21a050907",
 "profile":"45ce-c703-native-rust195-source-reference-20261213-v1","command":command,
 "external_supervisor_timeout_seconds":14400,"original_ordinary_case_timeout_seconds":15,"original_stream_case_timeout_seconds":90,"original_worker_threads":4,"expected_cases":1146,
 "configuration_changes":changes,"configuration_complete_value_inverse":True,"source_before":before,
 "worker_source_inventory_sha256":cfg["hia_worker"]["worker_sha256"],"worker_image_expected_source":p["worker_image_expected_source"],
 "previous_observer_attempt":{"job_id":"1a270caec26-10ced-149de","state":"failed","exit_code":1,"native_or_reference_launched":False,"reason":"observer compared worker source inventory hash with executable image hash"},
 "supply_paths":{k:str(v) for k,v in supply.items()},"supply_before":supply_before,
 "historical_beb_reference_qualified":False,"whole_worker_qualified":False,"whole_platform_qualified":False}
write(attempt/"FROZEN_COMMAND.json",(json.dumps(record,sort_keys=True,indent=2)+"\n").encode())
start=time.monotonic()
print(json.dumps({"started":record["started"],"attempt":str(attempt),"command":command,"case_timeouts_unchanged":True}),flush=True)
try:
 with (attempt/"stdout.log").open("xb") as stdout,(attempt/"stderr.log").open("xb") as stderr:
  proc=subprocess.run(command,cwd=source,env=env,stdout=stdout,stderr=stderr,check=False)
 record["returncode"]=proc.returncode
 record["seconds"]=time.monotonic()-start
 record["source_after"]=inventory()
 record["source_unchanged"]=before==record["source_after"]
 record["supply_after"]={name:capture(path) for name,path in supply.items()}
 record["supplies_unchanged"]=supply_before==record["supply_after"]
 for name,path in (("source_reference",selection/"SOURCE_REFERENCE_RESULT.json"),("startup_preflight",selection/"STARTUP_PREFLIGHT/RESULT.json"),("selection",selection/"SELECTION.json"),("protocol_status",output/"status.json"),("independent_readback",selection/"INDEPENDENT_READBACK.json"),("stdout",attempt/"stdout.log"),("stderr",attempt/"stderr.log")):
  if path.exists():record[name+"_pin"]=capture(path)
 source_result=json.loads((selection/"SOURCE_REFERENCE_RESULT.json").read_bytes())
 record["source_reference_passed"]=source_result.get("passed") is True
 record["preflight_passed"]=source_result.get("startup_preflight",{}).get("passed") is True
 status=source_result.get("status",{})
 record["protocol_phase"]=status.get("phase")
 record["completed_cases"]=status.get("count")
 record["failed_cases"]=status.get("failed")
 record["reader_returncode"]=source_result.get("reader_returncode")
 record["passed"]=proc.returncode==0 and record["source_unchanged"] and record["supplies_unchanged"] and record["source_reference_passed"] and status.get("phase")=="completed" and status.get("count")==1146 and status.get("failed")==0 and source_result.get("reader_returncode")==0
except BaseException:
 record["error"]=traceback.format_exc()
 raise
finally:
 record["finished"]=datetime.now(timezone.utc).isoformat()
 (attempt/"RESULT.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
 print(json.dumps({k:v for k,v in record.items() if k not in ("source_before","source_after","supply_before","supply_after","supply_paths","command","configuration_changes")},sort_keys=True),flush=True)
raise SystemExit(0 if record["passed"] else 1)
