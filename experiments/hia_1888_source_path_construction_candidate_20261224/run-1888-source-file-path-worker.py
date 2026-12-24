from pathlib import Path
import sys,os
root=Path('hia-root-1788-convergence').resolve();base=root.parent;out=Path('/tmp/hia-source-file-path-1888')
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
(out/'home').mkdir();(out/'tmp').mkdir()
py='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
env={'PATH':'/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONPATH':str(root)}
r=run_owned([py,'-B',str(base/'hia-1702-evidence/1888-source-file-path-worker.py'),str(out/'worker')],cwd=root,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-1000:]);print((out/'stderr.log').read_text()[-1000:]);raise SystemExit(0 if r['returncode']==0 and r['cleanup']['observed_echild'] else 1)
