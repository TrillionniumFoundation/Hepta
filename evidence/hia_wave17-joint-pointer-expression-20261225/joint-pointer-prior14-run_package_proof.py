"""Original bounded owner for explicit pointer package source and isolated wheel proof."""
from pathlib import Path
import argparse,sys,os,hashlib
p=argparse.ArgumentParser()
for name in ('source','installed','wheel','output'):p.add_argument('--'+name,type=lambda x:Path(x).resolve(),required=True)
for name in ('support-sha256','wheel-sha256','source-tree','source-commit'):p.add_argument('--'+name,required=True)
p.add_argument('--mode',choices=('source','installed'),required=True)
a=p.parse_args();out=a.output;out.mkdir();(out/'home').mkdir();(out/'tmp').mkdir();(out/'observations').mkdir()
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
if sha(a.wheel)!=a.wheel_sha256 or sha(a.source/'docs/HIA_SELFHOST_CORE_SUPPORT.json')!=a.support_sha256:
    raise ValueError('actual exact source/wheel identity mismatch')
sys.path.insert(0,str(a.source));from tools.hia_selfhost_process_owner import run_owned
pinned=os.environ['HIA_PINNED_PYTHON']
product=a.source if a.mode=='source' else a.installed
env={'PATH':'' if a.mode=='installed' else '/usr/bin:/bin','HOME':str(out/'home'),'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC',
'HIA_POINTER_PRODUCT':str(product),'HIA_POINTER_SOURCE':str(a.source),'HIA_POINTER_INSTALLED':str(a.installed),'HIA_POINTER_WHEEL':str(a.wheel),
'HIA_POINTER_SUPPORT_SHA256':a.support_sha256,'HIA_POINTER_WHEEL_SHA256':a.wheel_sha256,'HIA_POINTER_MODE':a.mode,'HIA_POINTER_OUT':str(out/'observations'),
'HIA_POINTER_TREE':a.source_tree,'HIA_POINTER_COMMIT':a.source_commit, **{n:os.environ[n] for n in ('HIA_POINTER_NATIVE_MANIFEST','HIA_POINTER_POSITION_MANIFEST','HIA_POINTER_PRIOR_REPORT','HIA_POINTER_FRESH_PRIOR_FIXTURES')}}
argv=[pinned,'-I','-S','-B'] if a.mode=='installed' else [pinned,'-B']
argv.append(str(Path(__file__).resolve().parent/'verify_pointer_package.py'))
r=run_owned(argv,cwd=a.source,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
print(r['status'],r['returncode'],r['cleanup']['observed_echild']);print((out/'stdout.log').read_text()[-2000:]);print((out/'stderr.log').read_text()[-2000:])
raise SystemExit(0 if r['returncode']==0 and r['cleanup']['observed_echild'] else 1)
