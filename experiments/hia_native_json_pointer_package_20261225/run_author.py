from pathlib import Path
import sys,os,json
d=Path('/workspace/scratch/686d2b155c4e/hia-json-pointer-package-2030');root=d/'source';out=d/'author-owner';out.mkdir();(out/'tmp').mkdir();(out/'home').mkdir()
sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
pinned=Path('/workspace/scratch/686d2b155c4e/hia-cpython3144-sqlite-local-1224/runtime/python')
py='/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python'
env={'PATH':'/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONPATH':str(root),'HIA_DOT_PINNED_PYTHON':str(pinned)}
r=run_owned([py,'-B','tools/qualify_hia_mcp_author_closure.py','--output',str(out/'evidence')],cwd=root,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-500:]);print((out/'stderr.log').read_text()[-1000:]);raise SystemExit(0 if r['returncode']==0 and r['cleanup']['observed_echild'] else 1)
