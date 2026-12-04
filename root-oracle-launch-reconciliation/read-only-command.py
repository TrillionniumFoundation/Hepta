from pathlib import Path
import os,stat,subprocess,json,hashlib
job=Path('/home/qian-qi/.local/state/hepta-runtime-mac-worker/jobs/1a23ff67c4b-e37d-8598')
out=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1/nominal-oracle-original-v1')
report={'scope':'READ_ONLY_EXISTING_LAUNCH_RECONCILIATION','test_or_native_started':False,'paths':{}}
for p in (job,out):
    item={'path':str(p),'exists':p.exists(),'symlink':p.is_symlink()}
    if p.exists():
        s=p.lstat();item.update(mode=oct(stat.S_IMODE(s.st_mode)),mtime_ns=s.st_mtime_ns)
        if p.is_dir() and not p.is_symlink():
            item['entries']=sorted(q.name for q in p.iterdir())
            item['receipts']=[]
            for q in sorted(p.rglob('*')):
                if q.is_file() and not q.is_symlink() and any(x in q.name.lower() for x in ('owner','report','result')):
                    raw=q.read_bytes();row={'path':str(q.relative_to(p)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
                    if len(raw)<=65536 and q.suffix in ('.json','.log','.txt'):
                        row['text']=raw.decode('utf-8','replace')
                    item['receipts'].append(row)
    report['paths'][str(p)]=item
r=subprocess.run(['/usr/bin/systemctl','--user','show','hepta-runtime-job-1a23ff67c4b-e37d-8598','--property=Id,LoadState,ActiveState,SubState,Result,ExecMainPID,ExecMainCode,ExecMainStatus,ExecMainStartTimestamp,ExecMainExitTimestamp,FragmentPath'],capture_output=True,timeout=15)
report['systemctl']={'argv':r.args,'returncode':r.returncode,'stdout':r.stdout.decode(),'stderr':r.stderr.decode()}
print(json.dumps(report,sort_keys=True))
