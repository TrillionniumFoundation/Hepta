import gzip,hashlib,json,os,stat,subprocess,time
from pathlib import Path
ROOT=Path("/home/qq/hia-audit-38b4-20261213/current-builtin-fields-a18-consumer-v15-38b4/Hepta")
OUT=ROOT.parent.parent/"a18-v15-actual-producer-reconciliation-v1.json"
EXPECTED={"commit":"b456a2dd12b3808f0b3be6994f5c088767634e53","tree":"bf726799c1f6bab1aa303053b48d93ae348fc660"}
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def read(p):
 assert p.resolve(strict=True)==p
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
 raw=p.read_bytes();stamp=[getattr(st,n)for n in FIELDS]
 assert stamp==[getattr(p.lstat(),n)for n in FIELDS] and len(raw)==st.st_size
 return raw,stamp
def git(*args):return subprocess.check_output(["/usr/bin/git","--no-optional-locks","-C",str(ROOT),*args],env=dict(os.environ,GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1"),timeout=30,stderr=subprocess.PIPE)
started=time.monotonic();report={"schema":"hepta.audit.a18-actual-producer-binding-reconciliation.v1","passed":False,"native_calls_executed":0,"ordinary_executed":False,"source_modified":False,"exception":None}
try:
 assert git("rev-parse","HEAD").decode().strip()=="81124ed4a8fd45ffe5a7b20c38617cb8d802e707"
 assert git("rev-parse","HEAD^{tree}").decode().strip()=="a79b9f581529afb8e3edfb68dad452905e0ee0c0"
 assert git("status","--porcelain=v1","--untracked-files=all")==b""
 manifest_path=ROOT/"docs/hia_current_constructor_prepare_evidence/physical-manifest.json"
 raw,manifest_stamp=read(manifest_path)
 assert pin(raw)=={"bytes":1121,"sha256":"7a458ebe2bf26074e57edf628412b2b83c11c2898978dfd806fd26d87dcbf94b"}
 manifest=json.loads(raw);assert manifest["source"]==EXPECTED and manifest["source_capture_count"]==2209 and manifest["ordered_native_calls"]==368
 packed_path=ROOT/"docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz"
 packed,packed_stamp=read(packed_path);assert pin(packed)==manifest["compressed"]
 expanded=gzip.decompress(packed);assert pin(expanded)==manifest["expanded"]
 record=json.loads(expanded)
 assert record["passed"] is True and record["source_before"]==record["source_after"]==EXPECTED
 assert record["consumption"]["source"]==EXPECTED and record["consumption"]["complete_physical_component_evidence_checked"] is True
 assert record["consumption"]["whole_release_qualified"] is False and record["consumption"]["production_activated"] is False
 assert record["budget_seconds"]==1830 and record["per_native_call_seconds"]==120 and 0<record["elapsed_seconds"]<1830
 assert len(record["native_calls"])==368 and len(record["source_inputs"])==2209
 assert len(record["strict_replays"])==3 and all(len(rows)==2 and rows[0]==rows[1]for rows in record["strict_replays"].values())
 assert record["current_products"]==manifest["products"]
 recorded_root=Path(record["source_root"])
 captures={Path(name).relative_to(recorded_root).as_posix():row for name,row in record["input_captures"].items()if Path(name).is_relative_to(recorded_root)}
 assert len(captures)==2209 and set(captures)==set(record["source_inputs"])
 actual={};before_physical={}
 for name,expected in sorted(record["source_inputs"].items()):
  assert Path(name).as_posix()==name and not Path(name).is_absolute() and ".."not in Path(name).parts
  source,stamp=read(ROOT/name);captured=captures[name]
  assert pin(source)==expected=={k:captured[k]for k in("bytes","sha256")},name
  assert len(captured["physical_stamp"])==9 and captured["physical_stamp"][5]==1 and captured["physical_stamp"][6]==captured["bytes"]
  actual[name]=pin(source);before_physical[name]=stamp
 assert "tools/hia_current_prepare_c6_source_generation_binding.py"not in captures and "tests/test_hia_current_constructor_preparation.py"not in captures
 assert read(manifest_path)==(raw,manifest_stamp) and read(packed_path)==(packed,packed_stamp)
 for name,stamp in before_physical.items():assert stamp==[getattr((ROOT/name).lstat(),n)for n in FIELDS]
 assert git("status","--porcelain=v1","--untracked-files=all")==b""
 report.update(passed=True,producer=EXPECTED,manifest=pin(raw),compressed=pin(packed),expanded=pin(expanded),native_calls_recorded=368,strict_replays=6,captured_source_files=2209,captured_source_bytes=sum(p["bytes"]for p in actual.values()),all_captured_bytes_match_current_source=True,all_observed_source_physical_identities_unchanged=True,modified_A18_files_outside_recorded_captures=True,original_component_elapsed_seconds=record["elapsed_seconds"],old_template_producer={"commit":"1fa1abbfbfdfa6587c2d144037b1ead6efd04c76","tree":"978d2dc666c5c2a0eda87f6ce0f11cdb9ae54033"},old_template_producer_matches=False,whole_release_qualified=False)
except BaseException as error:report["exception"]=type(error).__name__+": "+str(error)
report["elapsed_seconds"]=time.monotonic()-started
with OUT.open("xb")as stream:stream.write((json.dumps(report,sort_keys=True,indent=2)+"\n").encode());stream.flush();os.fsync(stream.fileno())
print(json.dumps(report,sort_keys=True),flush=True)
raise SystemExit(0 if report["passed"]else 1)
