from pathlib import Path
from hashlib import sha256
import json,os,subprocess,sys,time,traceback
os.umask(0o022)
base=Path("/home/qq/HeptaRuntimeTasks/hia-line-scan-ndu-v5-package-successor-20261203-2c4ada-v2");source=Path("/home/qq/HeptaRuntimeTasks/hia-D6-line-scan-NDU-profile-20261203-2c4ada-v4/source")
out=base/"execution-v1/observations";out.mkdir(mode=0o700,exist_ok=False)
component=Path("/home/qq/HeptaRuntimeTasks/hia-line-scan-native-ndu-v5-package-20261203-2c4ada-v1/execution-v1/observations/wheel")
plan=json.loads((base/"FROZEN-PLAN.json").read_bytes())
report={"schema":"hepta.hia.ndu-package-source-reader-successor.v1","status":"HOLD","source_head":plan["source_head"],
"reader_source_commit":plan["reader_source_commit"],"previous_combined_hold_preserved":True,"successful_wheel_reexecuted":False,
"matching_cold_qualification":False,"whole_native_delivery_qualified":False,"commands":[]}
def pin(path):
 raw=Path(path).read_bytes();return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
begin=time.monotonic_ns()
try:
 assert pin(base/"tools/qualify_hia_ndu_native_package.py")==plan["reader"]
 assert pin(base/"tests/test_hia_ndu_component_source_admission.py")==plan["tests"]
 assert pin(component/"result.json")==plan["original_wheel_report"]
 assert pin(component.parent/"original-173-package-controls/stderr")==plan["original_refusal_stderr"]
 (out/"original-wheel-report.json").write_bytes((component/"result.json").read_bytes())
 (out/"original-173-refusal.stderr").write_bytes((component.parent/"original-173-package-controls/stderr").read_bytes())
 assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=source,text=True,timeout=15).strip()==plan["source_head"]
 assert subprocess.check_output(["git","status","--porcelain=v1","--untracked-files=all"],cwd=source,timeout=15)==b""
 env={k:v for k,v in os.environ.items()if k!="DBUS_SESSION_BUS_ADDRESS"and not k.startswith(("HIA_","HEPTA_HIA_"))}
 env.update(PYTHONDONTWRITEBYTECODE="1",TMPDIR=str(base/"tmp"),LC_ALL="C",LANG="C")
 test_code="import sys,unittest;sys.path.insert(0,"+repr(str(base))+");suite=unittest.defaultTestLoader.loadTestsFromName('tests.test_hia_ndu_component_source_admission');assert suite.countTestCases()==9;result=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(0 if result.wasSuccessful() and result.testsRun==9 and not result.skipped else 1)"
 commands=[("source-admission-controls",[sys.executable,"-I","-B","-c",test_code]),
 ("all-original-173-controls",[sys.executable,"-I","-B",str(base/"tools/qualify_hia_ndu_native_package.py"),"--source",str(source),
 "--component",str(component),"--compiler","/home/qq/HeptaRuntimeTasks/hia-D6-line-scan-candidate-20261203-2c4ada-v1/component-abba-v1/observations/prepare-candidate/B2.image.bin",
 "--output",str(out/"native-package-controls")])]
 for name,cmd in commands:
  d=out/name;d.mkdir(mode=0o700)
  (d/"intent.json").write_text(json.dumps({"argv":cmd,"aggregate_owner_seconds":600,"original_cleanup_seconds":3},sort_keys=True,indent=2)+"\n")
  t=time.monotonic_ns()
  with (d/"stdout").open("xb")as stdout,(d/"stderr").open("xb")as stderr:r=subprocess.run(cmd,cwd=source,env=env,stdout=stdout,stderr=stderr)
  row={"name":name,"returncode":r.returncode,"elapsed_ns":time.monotonic_ns()-t,"stdout":pin(d/"stdout"),"stderr":pin(d/"stderr")}
  (d/"terminal.json").write_text(json.dumps(row,sort_keys=True,indent=2)+"\n");report["commands"].append(row)
  if r.returncode:raise ValueError("successor control refused: "+name)
 p=json.loads((out/"native-package-controls/report.json").read_bytes())
 assert p["passed"] is True and p["controls"]==173 and p["accepted"]==9 and p["refused"]==164
 assert p["complete_physical_source_snapshots_rechecked"] is True and p["physical_inputs_unchanged"] is True
 assert pin(component/"result.json")==plan["original_wheel_report"]
 assert pin(base/"tools/qualify_hia_ndu_native_package.py")==plan["reader"]
 assert pin(base/"tests/test_hia_ndu_component_source_admission.py")==plan["tests"]
 report.update(status="NINE_READER_CONTROLS_AND_ALL_ORIGINAL_173_NATIVE_CONTROLS_PASS",controls=p["controls"],accepted=p["accepted"],refused=p["refused"],reader_controls=9,
 package_report=pin(out/"native-package-controls/report.json"),physical_source_snapshots_checked_twice=True,original_wheel_report=plan["original_wheel_report"])
except BaseException as e:report.update(error=repr(e),traceback=traceback.format_exc())
report["elapsed_ns"]=time.monotonic_ns()-begin
(out/"REPORT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(report,sort_keys=True),flush=True)
if report["status"]!="NINE_READER_CONTROLS_AND_ALL_ORIGINAL_173_NATIVE_CONTROLS_PASS":raise SystemExit(1)
