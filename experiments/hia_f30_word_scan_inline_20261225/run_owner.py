from pathlib import Path
import sys,json
p=Path(__file__).resolve().parent
root=Path('/workspace/scratch/686d2b155c4e/hia-wave17-recovered/historical-source')
sys.path.insert(0,str(root))
from tools.hia_selfhost_process_owner import run_owned
op=sys.argv[1];assert op in ('helpers','full')
out=p/('actual-'+op);out.mkdir();tmp=out/'tmp';tmp.mkdir()
cmd=[sys.executable,'-I','-S','-B',str(p/'actual.py'),op,str(out/'candidate')]
if op=='full':cmd.append(str(p/'actual-helpers/candidate'))
r=run_owned(cmd,cwd=out,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},
stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
report='helper-qualification.json' if op=='helpers' else 'qualification.json'
ok=r['status']=='OWNED_PROCESS_COMPLETED' and r['returncode']==0 and r['cleanup']['complete'] and r['cleanup']['observed_echild'] and (out/'candidate'/report).is_file()
print(json.dumps({'status':'SCOPED_PASS' if ok else 'REFUSED_OR_INCOMPLETE','returncode':r['returncode'],'cleanup':r['cleanup']},sort_keys=True))
raise SystemExit(not ok)
