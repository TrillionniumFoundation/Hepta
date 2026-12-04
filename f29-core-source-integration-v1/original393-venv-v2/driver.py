"""Install only the three exact original workflow host dependencies into a new private venv."""
import email.parser
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
import zipfile

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1')
OUT=BASE/'original393-venv-v2'
PRIOR=BASE/'original393-venv-v1'
VENV=PRIOR/'venv'
WHEELS=PRIOR/'wheelhouse'
EXPECTED={'jsonschema':'4.26.0','setuptools':'78.1.1','z3-solver':'4.15.4.0'}
ENV={'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','PIP_CACHE_DIR':str(OUT/'pip-cache'),'PIP_DISABLE_PIP_VERSION_CHECK':'1'}

def need(ok,message):
    if not ok:raise ValueError(message)

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
      'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def save(name,value):
    raw=value if type(value)is bytes else (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb')as f:need(f.write(raw)==len(raw),'short owned setup evidence write')
    need(p.read_bytes()==raw,'setup evidence readback differs')
    return {'path':name,**pin(raw)}

def main():
    payload=json.load(sys.stdin)
    OUT.mkdir(exist_ok=False)
    need(VENV.is_dir() and WHEELS.is_dir(),'original completed download domain is absent')
    save('driver.py',payload['driver'].encode())
    start=time.monotonic_ns();deadline=start+600000000000
    report={'schema':'hepta.original393.exact-private-host-dependencies.v2','status':'NOT_COMPLETE','expected':EXPECTED,'commands':[],'native_product_executed':False,'original_gate_started':False,'original_gate_qualification_seconds':900,'original_gate_outer_seconds':1800,'original_gate_cleanup_seconds':3}
    def command(args,budget):
        left=(deadline-time.monotonic_ns())/1e9
        need(left>0,'host setup budget exhausted')
        n=len(report['commands']);out=OUT/('%02d.stdout'%n);err=OUT/('%02d.stderr'%n)
        now=time.monotonic_ns()
        with out.open('xb')as stdout,err.open('xb')as stderr:
            p=subprocess.Popen(args,cwd=OUT,env=ENV,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr)
            try:rc=p.wait(timeout=min(budget,left))
            except subprocess.TimeoutExpired:
                p.terminate()
                try:p.wait(timeout=3)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)
                raise
        row={'args':args,'returncode':rc,'elapsed_ns':str(time.monotonic_ns()-now),'stdout':pin(out.read_bytes()),'stderr':pin(err.read_bytes())}
        report['commands'].append(row)
        print(json.dumps({'step':n,'returncode':rc,'elapsed_ns':row['elapsed_ns']},sort_keys=True),flush=True)
        need(rc==0,'original host dependency setup command failed')
        return out.read_bytes()
    try:
        prior_raw=(PRIOR/'report.json').read_bytes()
        need(pin(prior_raw)=={'bytes':2152,'sha256':'99fc89a531332f0fb5e20dd4b3219f2337766a69b0d9105d18fb928f072b2862','git_blob':'0c72ec3c3ac70b8021b79674773841490a867d6b'},'original setup failure report changed')
        prior=json.loads(prior_raw)
        need(prior['status']=='NOT_COMPLETE' and len(prior['commands'])==2 and all(r['returncode']==0 for r in prior['commands']),'original completed download state differs')
        need(prior['error']=={'type':'ValueError','text':'wheel metadata domain differs'},'original metadata failure differs')
        report['predecessor_failure']=save('predecessor-report.json',prior_raw)
        python=str(VENV/'bin/python')
        pins=[name+'=='+version for name,version in EXPECTED.items()]
        wheels=[]
        for path in sorted(WHEELS.iterdir()):
            need(path.is_file() and path.suffix=='.whl','unexpected non-wheel host dependency artifact')
            raw=path.read_bytes()
            with zipfile.ZipFile(path)as z:
                all_metadata=[n for n in z.namelist() if n.endswith('.dist-info/METADATA')]
                names=[n for n in all_metadata if len(n.split('/'))==2]
                need(len(names)==1,'top-level wheel metadata domain differs')
                meta=z.read(names[0])
                fields=email.parser.BytesParser().parsebytes(meta)
                package=fields['Name'];version=fields['Version']
            url='https://pypi.org/pypi/'+package+'/'+version+'/json'
            with urllib.request.urlopen(url,timeout=60)as response:
                published=response.read(8*1024*1024+1)
            need(len(published)<=8*1024*1024,'official release metadata exceeds bound')
            release=json.loads(published)
            matches=[r for r in release['urls'] if r['filename']==path.name]
            need(len(matches)==1 and matches[0]['digests']['sha256']==hashlib.sha256(raw).hexdigest(),'complete host wheel differs from official PyPI SHA256')
            need(matches[0]['url'].startswith('https://files.pythonhosted.org/'),'host wheel publication URL is not official')
            metadata=save('pypi/'+path.name+'.json',published)
            wheels.append({'filename':path.name,'all_metadata_members':all_metadata,'selected_distribution_metadata':names[0],'package':package,'version':version,'pin':pin(raw),'official_metadata':metadata,'official_url':matches[0]['url'],'official_complete_sha256_match':True})
        report['wheels']=wheels
        need(any(len(r['all_metadata_members'])>1 for r in wheels),'original broad metadata failure was not reproduced from the actual wheels')
        command([python,'-m','pip','install','--no-index','--find-links',str(WHEELS),*pins],120)
        inspect="import importlib.metadata as m,json,sys;print(json.dumps({'python':{'executable':sys.executable,'version':sys.version},'packages':{n:m.version(n) for n in ('jsonschema','setuptools','z3-solver')},'all_distributions':sorted([{'name':d.metadata['Name'],'version':d.version} for d in m.distributions()],key=lambda r:r['name'].lower())},sort_keys=True))"
        actual=json.loads(command([python,'-I','-B','-c',inspect],30))
        need(actual['packages']==EXPECTED,'installed original three frozen dependencies differ')
        report['actual_environment']=actual
        report['python_invoked']=python
        resolved=(VENV/'bin/python').resolve(strict=True)
        report['resolved_python']={'path':str(resolved),'pin':pin(resolved.read_bytes())}
        report['private_venv_config']=pin((VENV/'pyvenv.cfg').read_bytes())
        report['status']='PASS_EXACT_ORIGINAL_THREE_HOST_DEPENDENCIES'
    except BaseException as exc:
        report['error']={'type':type(exc).__name__,'text':str(exc)}
        raise
    finally:
        report['elapsed_ns']=str(time.monotonic_ns()-start)
        record=save('report.json',report)
        print(json.dumps({'status':report['status'],'report':record},sort_keys=True),flush=True)

if __name__=='__main__':main()
