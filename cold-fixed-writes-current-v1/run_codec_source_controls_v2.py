"""Preserve complete real codec source-test outcomes under the original owner."""
from pathlib import Path
import hashlib,json,os,sys,time
sys.dont_write_bytecode=True
BASE=Path('/workspace/scratch/a0c846c577cc/cold-fixed-writes-current-v1')
FIXTURE=Path('/tmp/hia-cold-fixed-writes-codec-controls-a0c846c577cc-v1')
SOURCE=FIXTURE/'source'
LABEL=sys.argv[1]
assert LABEL in ('unmodified-test','unmodified-complete','scoped-test')
OUT=BASE/('codec-'+LABEL)
OUT.mkdir(mode=0o700,exist_ok=False)
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
             git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def inventory():
 rows=[]
 for p in sorted(SOURCE.rglob('*')):
  if not p.is_file():continue
  assert not p.is_symlink()
  rows.append(dict(path=str(p.relative_to(SOURCE)),**pin(p.read_bytes())))
 return rows
before=inventory()
assert not any(r['path'].endswith(('.bin','.elf','.so','.pyc')) for r in before)
original=json.loads((FIXTURE/'original-inventory.json').read_text())
allow={'tools/generate_hia_cold_qualification_driver.py','tools/hia_cold_fixed_write_groups.py',
       'examples/hia_bootstrap/cold_qualification_driver.hepta'}
if LABEL=='scoped-test':allow.add('tests/test_hia_cold_codec_loops.py')
for row in before:
 if row['path'] not in allow:
  expected=original[row['path']]
  assert all(row[k]==expected[k] for k in ('bytes','sha256','git_blob')),row['path']
(OUT/'fixture-before.json').write_text(json.dumps(before,sort_keys=True,indent=2)+'\n')
sys.path.insert(0,str(SOURCE))
from tools.hia_selfhost_process_owner import run_owned
ownerpin=pin((SOURCE/'tools/hia_selfhost_process_owner.py').read_bytes())
assert ownerpin['git_blob']=='6f600ab75894859b9840c0311cc8891a67b6c53a'
command=[sys.executable,'-B','-m','unittest','tests.test_hia_cold_codec_loops','-v']
env=dict(PATH=str(Path(sys.executable).parent)+':/usr/bin:/bin',LANG='C.UTF-8',LC_ALL='C.UTF-8',TZ='UTC',PYTHONDONTWRITEBYTECODE='1')
started=time.monotonic_ns()
result=run_owned(command,cwd=str(SOURCE),env=env,stdout_path=OUT/'stdout',
 stderr_path=OUT/'stderr',receipt_path=OUT/'owner.json',qualification_seconds=60,cleanup_seconds=3)
after=inventory();assert after==before
report=dict(schema='hepta.cold-fixed-write.actual-codec-source-controls.v1',
 label=LABEL,command=command,cwd=str(SOURCE),environment=env,python=sys.version,
 wrapper_elapsed_ns=time.monotonic_ns()-started,result=result,
 original_test_git_blob='84a3e5d7cb41a148acfea934e9b39aa6168ed949',
 actual_test=pin((SOURCE/'tests/test_hia_cold_codec_loops.py').read_bytes()),
 all_fixture_bytes_unchanged=True,fixture_files=len(before),
 stdout=pin((OUT/'stdout').read_bytes()),stderr=pin((OUT/'stderr').read_bytes()),
 native_executed=False,whole_cold_qualified=False,performance_gain_claimed=False,
 actual_owner_source=ownerpin,gate_kind='development author source tests only')
(OUT/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(dict(label=LABEL,returncode=result['returncode'],status=result['status'],timed_out=result['timed_out'],wrapper_elapsed_ns=report['wrapper_elapsed_ns'],source_unchanged=True)),flush=True)
raise SystemExit(result['returncode'])
