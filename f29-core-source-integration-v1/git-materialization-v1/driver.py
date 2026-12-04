"""Create private Git metadata for exact F29 plus two reviewed working-tree changes."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1')
SOURCE=BASE/'source'
REFERENCE=Path('/home/alex/HeptaRuntimeTasks/hia-f29-source-history-controls-a0c846c577cc-v1/f29-candidate')
PREDECESSOR=Path('/home/alex/HeptaRuntimeTasks/hia-f29-source-history-controls-a0c846c577cc-v1/f28-source')
OUT=BASE/'git-materialization-v1'
HEAD='ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9'
TREE='2333c1f60b154adc8512c117bd6ca19e76b72ccf'
PARENT='0054e4851ddaffe4cb8caa10de25a886d4f8bcb7'
ENV={'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PATH':'/usr/bin:/bin','GIT_TERMINAL_PROMPT':'0','PYTHONDONTWRITEBYTECODE':'1'}

def need(ok,message):
    if not ok:raise ValueError(message)

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
      'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def save(name,value):
    raw=value if type(value)is bytes else (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    path=OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb')as f:need(f.write(raw)==len(raw),'short evidence write')
    need(path.read_bytes()==raw,'evidence readback differs')
    return {'path':name,**pin(raw)}

def main():
    payload=json.load(sys.stdin)
    OUT.mkdir(exist_ok=False)
    save('driver.py',payload['driver'].encode())
    begin=time.monotonic_ns()
    deadline=begin+180000000000
    report={'schema':'hepta.f29.core-source-integration.git-materialization.v1','status':'NOT_COMPLETE','commands':[],'native_executed':False,'tests_executed':False,'product_reference_changed':False}
    def call(args,seconds=30):
        remaining=(deadline-time.monotonic_ns())/1e9
        need(remaining>0,'Git materialization 180-second budget exhausted')
        index=len(report['commands'])
        started=time.monotonic_ns()
        p=subprocess.run(args,cwd=SOURCE,env=ENV,stdin=subprocess.DEVNULL,capture_output=True,
                         timeout=min(seconds,remaining),check=False)
        row={'args':args,'cwd':str(SOURCE),'returncode':p.returncode,'elapsed_ns':str(time.monotonic_ns()-started),
             'stdout':save('commands/%02d.stdout'%index,p.stdout),'stderr':save('commands/%02d.stderr'%index,p.stderr)}
        report['commands'].append(row)
        need(p.returncode==0,'normal Git command failed: '+repr(args))
        return p.stdout
    spec=importlib.util.spec_from_file_location('_f29_source_preparation',BASE/'prepare_source.py')
    helper=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    need(pin((BASE/'prepare_source.py').read_bytes())['git_blob']=='99d5f4574ab56129971a79587580a7c7746fe078','source preparation helper changed')
    inventory=json.loads((BASE/'evidence/candidate-inventory.json').read_bytes())
    baseline=json.loads((BASE/'evidence/baseline-inventory.json').read_bytes())
    try:
        before=helper.capture(SOURCE,inventory)
        reference_before=helper.capture(REFERENCE,baseline)
        need(not (SOURCE/'.git').exists(),'private source already has Git metadata')
        call(['/usr/bin/git','init','--quiet',str(SOURCE)])
        call(['/usr/bin/git','fetch','--no-tags','--depth=1',str(PREDECESSOR),PARENT],60)
        call(['/usr/bin/git','update-ref','refs/heads/materialization-predecessor',PARENT])
        call(['/usr/bin/git','fetch','--no-tags','--depth=1','https://github.com/TrillionniumFoundation/Hepta',HEAD],150)
        canonical=call(['/usr/bin/git','cat-file','-p',HEAD])
        need(hashlib.sha1(b'commit '+str(len(canonical)).encode()+b'\0'+canonical).hexdigest()==HEAD,'canonical fetched commit SHA differs')
        need(canonical.startswith(('tree '+TREE+'\n').encode()),'actual F29 commit tree differs')
        report['canonical_commit']=save('f29.commit',canonical)
        tree_rows=call(['/usr/bin/git','ls-tree','-r','-z',HEAD])
        entries=[]
        for item in tree_rows.split(b'\0'):
            if not item:continue
            meta,name=item.split(b'\t',1)
            mode,kind,sha=meta.decode().split(' ')
            need(kind=='blob','unexpected recursive Git source type')
            entries.append({'path':name.decode('utf-8'),'mode':mode,'git_blob':sha})
        expected=[{k:r[k] for k in ('path','mode','git_blob')} for r in baseline]
        need(sorted(entries,key=lambda r:r['path'])==sorted(expected,key=lambda r:r['path']),'all 8603 fetched F29 sources differ')
        call(['/usr/bin/git','update-ref','--no-deref','HEAD',HEAD])
        call(['/usr/bin/git','read-tree',HEAD])
        actual_head=call(['/usr/bin/git','rev-parse','HEAD']).decode().strip()
        need(actual_head==HEAD,'private detached HEAD differs')
        need(call(['/usr/bin/git','write-tree']).decode().strip()==TREE,'original baseline index differs')
        changed=call(['/usr/bin/git','diff','--name-only','-z','HEAD'])
        names=sorted(n.decode() for n in changed.split(b'\0') if n)
        need(names==['hepta/hia_vm_integer_divrem_runtime.py','tools/hia_current_source_generation.py'],'dirty source changes exceed reviewed two paths')
        call(['/usr/bin/git','diff','--quiet','--cached','HEAD'])
        call(['/usr/bin/git','diff','--binary','HEAD'])
        call(['/usr/bin/git','status','--porcelain=v1','--untracked-files=all'])
        call(['/usr/bin/git','fsck','--strict','--no-reflogs'],60)
        after=helper.capture(SOURCE,inventory)
        reference_after=helper.capture(REFERENCE,baseline)
        need(before==after and reference_before==reference_after,'physical source bytes or nine fields changed during Git metadata setup')
        report['before']=save('candidate-before.json',before)
        report['after']=save('candidate-after.json',after)
        report['reference_before']=save('reference-before.json',reference_before)
        report['reference_after']=save('reference-after.json',reference_after)
        report['head']=HEAD
        report['baseline_tree']=TREE
        report['physical_candidate_tree']=helper.content_tree(inventory)
        report['whole_source_count']=len(inventory)
        report['dirty_paths']=names
        report['clean_checkout_claimed']=False
        report['source_and_reference_nine_fields_equal']=True
        report['status']='PASS_EXACT_F29_GIT_WITH_TWO_REVIEWED_WORKING_TREE_CHANGES'
    except BaseException as exc:
        report['error']={'type':type(exc).__name__,'text':str(exc)}
        raise
    finally:
        report['elapsed_ns']=str(time.monotonic_ns()-begin)
        record=save('report.json',report)
        print(json.dumps({'status':report['status'],'report':record,'commands':[{'returncode':x['returncode'],'args':x['args'],'elapsed_ns':x['elapsed_ns']} for x in report['commands']]},sort_keys=True),flush=True)

if __name__=='__main__':main()
