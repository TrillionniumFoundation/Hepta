"""Launch the reviewed package observer once, retaining its complete streams."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time
root=Path(__file__).resolve().parent
script=root/'observer-v2/observe_normal.py'
sha='6c6bc8f2bed3109320c89757225afd9a237c99da78685bc0c7f41d8f8a147f70'
assert hashlib.sha256(script.read_bytes()).hexdigest()==sha
assert not (root/'normal-author-001').exists()
assert shutil.disk_usage(root).free>=384*1024*1024
env=dict(os.environ,HIA_CORE_PACKAGE_NORMAL_OBSERVATION_ROOT=str(root),
 HIA_CORE_PACKAGE_NORMAL_SOURCE=str(root/'source'),HIA_CORE_PACKAGE_NORMAL_OBSERVER_SHA256=sha)
argv=[sys.executable,'-I','-B',str(script)]
with (root/'LAUNCH_STARTED.json').open('x') as f:
 json.dump(dict(argv=argv,source='33ef0d377ebc55139013836de906d718ae2c94f9',status='STARTING',source_scope='original generate/check/8 full-source controls only'),f,indent=2);f.write('\n')
start=time.monotonic_ns()
with (root/'outer.stdout').open('xb') as stdout,(root/'outer.stderr').open('xb') as stderr:
 process=subprocess.Popen(argv,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr)
 rc=process.wait()
record=dict(argv=argv,returncode=rc,root_reaped=True,wall_ns=time.monotonic_ns()-start)
with (root/'OUTER_PROCESS.json').open('x') as f:json.dump(record,f,indent=2);f.write('\n')
print(json.dumps(record,sort_keys=True))
raise SystemExit(rc)
