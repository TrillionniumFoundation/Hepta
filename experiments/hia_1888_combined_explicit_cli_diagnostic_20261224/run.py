from pathlib import Path
import sys,os,hashlib
root=Path('hia-root-1788-convergence').resolve();base=root.parent;out=Path('/tmp/hia24d-current/1888-pure-cli-multi-owner-diagnostic');out.mkdir();(out/'home').mkdir();(out/'tmp').mkdir();sys.path.insert(0,str(root));from tools.hia_selfhost_process_owner import run_owned
pinned=base/'hia-cpython3144-sqlite-local-1224/runtime/python';assert hashlib.sha256(pinned.read_bytes()).hexdigest()=='c08e67fa3fd6865386a70c557484e76703c72067208f97d70aadccbf7169a86c'
env={'PATH':'/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONPATH':str(root),'HIA_DOT_MULTI_OWNER_OUTPUT':str(out/'observations')}
r=run_owned([str(pinned),'-B',str(base/'hia-1702-evidence/1888-pure-cli-multi-owner-diagnostic.py')],cwd=root,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-1000:]);print((out/'stderr.log').read_text()[-1000:]);raise SystemExit(0 if r['returncode']==0 and r['cleanup']['observed_echild'] else 1)
