from pathlib import Path
from hashlib import sha256
import sys,os,json,zipfile
d=Path('/tmp/hia-wave10-convergence');root=d/'source';installed=d/'package-wheel/installed';wheel,=(d/'package-wheel/wheels').glob('*.whl')
sha=lambda p:sha256(Path(p).read_bytes()).hexdigest()
assert sha(wheel)=='6c11deb2b79f3a007c02e8f8970da699bc500b4cc98c7acf5e02d3ffb55b1cf7'
manifest=Path('/tmp/hia-author-liveness-api-1953-1224/selection/manifest.json')
pin=sha(manifest);tool=root/'tools/qualify_hia_author_liveness_api.py'
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
py='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
for label,package in [('source',root),('installed',installed)]:
 out=d/('author-liveness-'+label);out.mkdir();(out/'home').mkdir();(out/'tmp').mkdir()
 env={'PATH':'/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'}
 cmd=[py,'-I','-S','-B',str(tool),'--root',str(root),'--package-root',str(package),'--manifest',str(manifest),'--manifest-sha256',pin,'--output',str(out/'report.json')]
 r=run_owned(cmd,cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 print(label,r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stderr.log').read_text()[-1200:]);assert r['returncode']==0 and r['cleanup']['observed_echild']
a=d/'author-liveness-source/report.json';b=d/'author-liveness-installed/report.json';assert a.read_bytes()==b.read_bytes()
x=json.loads(a.read_bytes());assert x['actual_selected_native_author_calls']==252 and x['actual_fixture_native_calls']==6 and not x['selected_hosted_fixed_point_calls'] and not x['default_native_calls']
print('exact source/installed native author report',sha(a),252+252,'native full author calls')
