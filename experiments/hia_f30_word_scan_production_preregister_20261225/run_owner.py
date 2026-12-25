"""Separate original 180+3 owner per preregistered campaign; no automatic next."""
from pathlib import Path
import sys,json
P=Path;home=P(__file__).resolve().parent
root=P('/workspace/scratch/686d2b155c4e/hia-wave17-recovered/historical-source');sys.path.insert(0,str(root))
from tools.hia_selfhost_process_owner import run_owned
op=sys.argv[1]
if op=='preflight':out=home/'preflight';args=[op];report='preflight.json'
elif op=='campaign':
    profile,split=sys.argv[2:4];out=home/(profile+'-'+split);args=[op,profile,split];report='campaign.json'
else:raise ValueError('registered exact scope required')
out.mkdir();tmp=out/'tmp';tmp.mkdir();candidate=out/'candidate';args.append(str(candidate))
cmd=[sys.executable,'-I','-S','-B',str(home/'campaign.py'),*args]
r=run_owned(cmd,cwd=out,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},
 stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
ok=r['status']=='OWNED_PROCESS_COMPLETED' and r['returncode']==0 and r['cleanup']['complete'] and r['cleanup']['observed_echild'] and (candidate/report).is_file()
print(json.dumps({'status':'SCOPED_COMPLETE' if ok else 'REFUSED_OR_INCOMPLETE','returncode':r['returncode'],'cleanup':r['cleanup']},sort_keys=True))
raise SystemExit(not ok)
