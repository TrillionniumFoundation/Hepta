import pathlib,sys,json,shutil
p=pathlib.Path(__file__).resolve().parent;root=pathlib.Path('/tmp/hia24d-current/2017-cold.cold/source');sys.path.insert(0,str(root))
from tools.hia_selfhost_process_owner import run_owned
out=p/'setup-owner-corrected';out.mkdir();tmp=out/'tmp';tmp.mkdir();assert shutil.disk_usage('/tmp').free>=550*1024*1024,'explicit diagnostic resource preflight insufficient';command=[sys.executable,'-I','-S','-B',str(p/'setup_profiles.py'),str(p/'campaign-inputs-corrected')]
r=run_owned(command,cwd=out,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
passed=r['status']=='OWNED_PROCESS_COMPLETED' and r['returncode']==0 and r['cleanup']['complete'] and r['cleanup']['observed_echild'] and (p/'campaign-inputs-corrected/setup.json').is_file();print(json.dumps({'status':'SCOPED_SETUP_PASS' if passed else 'REFUSED_OR_INCOMPLETE','returncode':r['returncode'],'cleanup':r['cleanup']},sort_keys=True));raise SystemExit(not passed)
