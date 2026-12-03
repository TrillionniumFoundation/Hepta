"""Exercise the real complete portable-source staging path, without source overlays."""
import hashlib,json,os,pathlib,stat,subprocess,sys,time
root=pathlib.Path(sys.argv[1]).resolve(strict=True)
out=pathlib.Path(sys.argv[2]);out.mkdir(mode=0o700)
sys.path.insert(0,str(root))
from tools.hia_native_sdist import stage_source_snapshot,MARKER
from tools.hia_selfhost_contract import CONTRACT_PATH
start=time.monotonic()
stage=out/"source";stage.mkdir(mode=0o700)
record=stage_source_snapshot(stage,root)
closure=[
  ".github/workflows/hia-core.yml",
  "tests/fixtures/hia_delivery_source9_current_to_original_v1.json",
  "tests/test_hia_agent_proof_source_history.py",
  "tests/test_hia_bootstrap_proof_source_history.py",
  "tests/test_hia_core_reference_source.py",
  "tests/test_hia_delivery_source9_history.py",
  "tests/test_hia_delivery_source9_proof_caller.py",
  "tools/hia_agent_proof_source_history.py",
  "tools/hia_core_reference_source.py",
  "tools/hia_delivery_source9_history.py",
  "tests/fixtures/hia_slot_terminal_source_fixture_v1.json",
  "tests/fixtures/hia_verified_record_original_02230712.py.txt",
  "tests/hia_slot_terminal_source_fixture.py",
  "tests/test_hia_slot_terminal_source_fixture.py",
  "tests/test_hia_verified_record_reference.py",
  "tools/hia_verified_record_reference.py"
]
rows={}
for name in closure:
    raw=(root/name).read_bytes()
    target=stage/name
    observed=target.read_bytes()
    mode=stat.S_IMODE(target.stat().st_mode)
    expected={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
              "mode":stat.S_IMODE((root/name).stat().st_mode)}
    if observed!=raw or record["files"][name]!=expected or mode!=expected["mode"]:
        raise ValueError("complete QA resource not preserved: "+name)
    rows[name]=expected
if (stage/CONTRACT_PATH).read_bytes()!=(root/CONTRACT_PATH).read_bytes():
    raise ValueError("native source authority was rewritten")
actual_head=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],timeout=30).decode().strip()
if actual_head!="951a1f8f10463a194e7121ff7fea082eb69cccc1" or record["origin_head"]!=actual_head:
    raise ValueError("actual source snapshot head differs")
raw=(stage/MARKER).read_bytes()
report={"schema":"hepta.combined.actual-portable-source-QA-closure.v1",
        "source_head":actual_head,"complete_file_count":len(record["files"]),
        "complete_files":record["files"],"complete_marker":{"bytes":len(raw),
        "sha256":hashlib.sha256(raw).hexdigest()},"qa_files":rows,
        "native_contract_complete_bytes_unchanged":True,
        "native_or_installed_qualification":False,
        "elapsed_seconds":time.monotonic()-start}
encoded=(json.dumps(report,sort_keys=True)+"\n").encode()
(out/"custody.json").write_bytes(encoded)
print("COMBINED_SOURCE_SNAPSHOT "+json.dumps({key:value for key,value in report.items()
      if key!="complete_files"},sort_keys=True),flush=True)
if time.monotonic()-start>300:
    raise ValueError("new source staging diagnostic exceeded its explicit budget")
