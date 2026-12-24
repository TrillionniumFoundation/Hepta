import os,sys
from pathlib import Path
d=Path('/tmp/hia1943-current-cli');root=Path('/tmp/hia-wave8-convergence/source');out=d/'owner';out.mkdir();(out/'home').mkdir();(out/'tmp').mkdir()
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
env={'PATH':'/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONPATH':str(root)}
py='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
r=run_owned([py,'-B',str(d/'build_current.py')],cwd=root,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-1500:]);print((out/'stderr.log').read_text()[-1500:]);assert r['returncode']==0 and r['cleanup']['observed_echild']
