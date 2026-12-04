"""Run only original ordinary Python source selectors on the private F29 candidate."""
import ast
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time

BASE=Path(__file__).resolve().parents[1]
OUT=Path(__file__).resolve().parent
SOURCE=BASE/'source'
REFERENCE=Path('/home/alex/HeptaRuntimeTasks/hia-f29-source-history-controls-a0c846c577cc-v1/f29-candidate')
ENV={'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1'}
PLAN=[('independent-current-boundaries','external-controls',14)]
def require(ok,message):
    if not ok:raise ValueError(message)

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
      'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def save(name,value,compressed=False):
    raw=value if type(value)is bytes else (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    data=gzip.compress(raw,mtime=0) if compressed else raw
    path=OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb')as stream:require(stream.write(data)==len(data),'short evidence write')
    require(path.read_bytes()==data,'evidence readback differs')
    return {'path':name,'decoded':pin(raw),'stored':pin(data)}

def declared(selector):
    if selector=='external-controls':
        raw=(OUT/'test_controls.py').read_bytes()
        tree=ast.parse(raw)
        names=[]
        for cls in sorted((n for n in tree.body if isinstance(n,ast.ClassDef)),key=lambda n:n.name):
            names.extend('__main__.'+cls.name+'.'+n.name for n in sorted((n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')),key=lambda n:n.name))
        return names,{'path':'external/test_controls.py',**pin(raw)}
    parts=selector.split('.')
    module='.'.join(parts[:2])
    path=SOURCE/(module.replace('.','/')+'.py')
    raw=path.read_bytes()
    tree=ast.parse(raw)
    names=[]
    for cls in tree.body:
        if isinstance(cls,ast.ClassDef) and (len(parts)==2 or cls.name==parts[2]):
            methods=sorted(n.name for n in cls.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test_'))
            names.extend(module+'.'+cls.name+'.'+n for n in methods)
    return names,{'path':path.relative_to(SOURCE).as_posix(),**pin(raw)}

def main():
    started=time.monotonic_ns()
    report={'schema':'hepta.f29.core-source-integration.independent-source-controls.v1','status':'NOT_COMPLETE','native_experiments_executed':False,'full_original_ci_gate_qualified':False,'groups':[]}
    spec=importlib.util.spec_from_file_location('_source_preparation',BASE/'prepare_source.py')
    helper=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    require(pin((BASE/'prepare_source.py').read_bytes())['git_blob']=='99d5f4574ab56129971a79587580a7c7746fe078','preparation helper changed')
    inventory=json.loads((BASE/'evidence/candidate-inventory.json').read_bytes())
    baseline=json.loads((BASE/'evidence/baseline-inventory.json').read_bytes())
    require(helper.content_tree(inventory)=='84329d15a34fdbc7c39f90936e6504bb4e6e2aec' and helper.content_tree(baseline)=='2333c1f60b154adc8512c117bd6ca19e76b72ccf','actual source identities differ')
    try:
        before=helper.capture(SOURCE,inventory)
        reference_before=helper.capture(REFERENCE,baseline)
        report['source_before']=save('source-before.json.gz',before,True)
        report['reference_before']=save('reference-before.json.gz',reference_before,True)
        own_before={p.name:{'pin':pin(p.read_bytes()),'stamp':helper.stamp(p.lstat())} for p in (OUT/'run.py',OUT/'payload.json',OUT/'test_controls.py')}
        report['control_before']=own_before
        sys.path.insert(0,str(SOURCE))
        from tools import hia_selfhost_process_owner as owner
        require(Path(owner.__file__).resolve()==SOURCE/'tools/hia_selfhost_process_owner.py','imported different original owner')
        for name,selector,expected in PLAN:
            path=OUT/name
            path.mkdir()
            ids,test_source=declared(selector)
            require(len(ids)==len(set(ids))==expected,'original AST method inventory differs: '+name)
            command=['/usr/bin/python3','-I','-B',str(OUT/'test_controls.py')]
            receipt=owner.run_owned(command,cwd=SOURCE,env=ENV,
                stdout_path=path/'stdout',stderr_path=path/'stderr',receipt_path=path/'owner.json',
                qualification_seconds=60,cleanup_seconds=3)
            stdout=(path/'stdout').read_bytes()
            stderr=(path/'stderr').read_bytes()
            text=stderr.decode('utf-8',errors='strict')
            observed=[]
            for line in text.splitlines():
                match=re.match(r'^test_\S+ \(([^)]+)\) \.\.\. (.+)$',line)
                if match:observed.append({'id':match.group(1),'status':match.group(2)})
            counts=re.findall(r'^Ran (\d+) tests? in ([0-9.]+)s$',text,re.M)
            complete=(len(counts)==1 and int(counts[0][0])==expected and
                      [x['id'] for x in observed]==ids and all(x['status']=='ok' for x in observed))
            clean=(receipt.get('returncode')==0 and receipt.get('supervisor_returncode')==0
                   and receipt.get('status')=='OWNED_PROCESS_COMPLETED'
                   and receipt.get('cleanup',{}).get('complete')is True
                   and receipt.get('cleanup',{}).get('observed_echild')is True
                   and receipt.get('cleanup',{}).get('remaining_direct_children')==[])
            row={'name':name,'selector':selector,'command':command,'expected':expected,
                 'planned_ids':ids,'observed':observed,'counts':counts,'test_source':test_source,
                 'owner':receipt,'stdout':pin(stdout),'stderr':pin(stderr),
                 'complete_method_list_equal':complete,'owner_closed':clean,'passed':complete and clean}
            report['groups'].append(row)
            print(json.dumps({'group':name,'passed':row['passed'],'returncode':receipt.get('returncode'),'counts':counts},sort_keys=True),flush=True)
        after=helper.capture(SOURCE,inventory)
        reference_after=helper.capture(REFERENCE,baseline)
        report['source_after']=save('source-after.json.gz',after,True)
        report['reference_after']=save('reference-after.json.gz',reference_after,True)
        require(before==after and reference_before==reference_after,'complete source bytes or nine attributes changed')
        own_after={p.name:{'pin':pin(p.read_bytes()),'stamp':helper.stamp(p.lstat())} for p in (OUT/'run.py',OUT/'payload.json',OUT/'test_controls.py')}
        require(own_before==own_after,'source control inputs changed')
        report['control_after']=own_after
        report['whole_source_count']=8603
        report['whole_source_nine_fields_equal']=True
        report['full_original_expected_methods']=sum(x[2] for x in PLAN)
        report['status']='PASS_14_INDEPENDENT_CURRENT_BOUNDARIES' if all(x['passed'] for x in report['groups']) else 'FAIL_INDEPENDENT_CURRENT_BOUNDARIES_PRESERVED'
    except BaseException as exc:
        report['error']={'type':type(exc).__name__,'text':str(exc)}
        raise
    finally:
        report['elapsed_ns']=str(time.monotonic_ns()-started)
        result=save('report.json',report)
        print(json.dumps({'status':report['status'],'report':result},sort_keys=True),flush=True)
    return 0 if report['status']=='PASS_14_INDEPENDENT_CURRENT_BOUNDARIES' else 1

if __name__=='__main__':
    raise SystemExit(main())
