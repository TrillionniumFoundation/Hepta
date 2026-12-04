"""Independent data reader: verify original streams without executing tests again."""
import ast
import gzip
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1')
SOURCE=BASE/'source'
OUT=BASE/'independent-readback-v1'
REFERENCE=Path('/home/alex/HeptaRuntimeTasks/hia-f29-source-history-controls-a0c846c577cc-v1/f29-candidate')
EXPECTED=[
 ('ordinary-source-controls-v1','integer-divrem',3),
 ('ordinary-source-controls-v1','integer-arithmetic',3),
 ('ordinary-source-controls-v1','integer-scalar',3),
 ('ordinary-source-controls-v1','current-generation',19),
 ('ordinary-source-controls-v1','retained393-store',8),
 ('ordinary-source-controls-v1','caller-qualifier-entry',9),
 ('independent-source-controls-v1','independent-current-boundaries',14),
]

def need(ok,message):
    if not ok:raise ValueError(message)

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def write(name,value):
    raw=value if type(value)is bytes else (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    p=OUT/name
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb')as f:need(f.write(raw)==len(raw),'short evidence write')
    need(p.read_bytes()==raw,'evidence readback differs')
    return {'path':name,**pin(raw)}

def expected_ids(group,root):
    if group['selector']=='external-controls':
        path=root/'test_controls.py'
        prefix='__main__'
        target=None
    else:
        parts=group['selector'].split('.')
        prefix='.'.join(parts[:2])
        path=SOURCE/(prefix.replace('.','/')+'.py')
        target=parts[2] if len(parts)>2 else None
    raw=path.read_bytes()
    need(pin(raw)=={k:group['test_source'][k] for k in ('bytes','sha256','git_blob')},'complete executed source differs')
    tree=ast.parse(raw)
    classes=sorted((n for n in tree.body if isinstance(n,ast.ClassDef) and
                    (target is None or n.name==target)),key=lambda n:n.name)
    ids=[prefix+'.'+cls.name+'.'+n.name for cls in classes
         for n in sorted((x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name.startswith('test_')),key=lambda n:n.name)]
    need(len(ids)==len(set(ids))==group['expected'],'whole original AST test inventory differs')
    return ids

def parse_complete(raw,ids):
    text=raw.decode('utf-8',errors='strict')
    starts=list(re.finditer(r'^test_\S+ \(([^)]+)\) \.\.\. ',text,re.M))
    need([m.group(1) for m in starts]==ids,'whole method IDs/order differ')
    results=[]
    warning=r"/usr/lib/python3\.14/tempfile\.py:961: ResourceWarning: Implicitly cleaning up <TemporaryDirectory '/tmp/hia-source8-dispatch-prior-[A-Za-z0-9_]+'>\n  _warnings\.warn\(warn_message, ResourceWarning\)\n"
    summary=None
    for i,m in enumerate(starts):
        stop=starts[i+1].start() if i+1<len(starts) else len(text)
        body=text[m.end():stop]
        if i+1==len(starts):
            split=re.search(r'\n----------------------------------------------------------------------\nRan (\d+) tests? in ([0-9.]+)s\n\nOK\n\Z',body)
            need(split is not None,'complete final unittest OK summary missing or changed')
            summary={'tests':int(split.group(1)),'elapsed_text_seconds':split.group(2)}
            body=body[:split.start()]
        if body=='ok\n' or body=='ok\n\n':
            warnings=''
        else:
            match=re.fullmatch('('+warning+r')+ok\n(?:\n)?',body)
            need(match is not None,'unknown output interrupted a method terminal; refuse sampling')
            warnings=body[:body.rfind('ok\n')]
        results.append({'id':ids[i],'terminal':'ok','full_interstitial_warning_text':warnings})
    need(summary is not None and summary['tests']==len(ids),'summary method count differs')
    return {'methods':results,'summary':summary,'warning_occurrences':sum(x['full_interstitial_warning_text'].count('ResourceWarning:') for x in results)}

def main():
    payload=json.load(sys.stdin)
    OUT.mkdir(exist_ok=False)
    write('reader.py',payload['reader'].encode())
    start=time.monotonic_ns()
    result={'schema':'hepta.f29.core-source-integration.independent-complete-source-results.v1','status':'NOT_COMPLETE','test_execution_repeated':False,'product_sources_changed':False,'groups':[],'limits':['Original controller FAIL reports remain unmodified.','ResourceWarning text is preserved in full and is not suppressed.','This verifies ordinary source controls, not the original393 complete gate, native or installed qualification.']}
    reports={}
    for parent in ('ordinary-source-controls-v1','independent-source-controls-v1'):
        root=BASE/parent
        raw=(root/'report.json').read_bytes()
        report=json.loads(raw)
        reports[parent]=report
        for part in ('source','reference'):
            before=(root/(part+'-before.json.gz')).read_bytes()
            after=(root/(part+'-after.json.gz')).read_bytes()
            decoded_before=gzip.decompress(before)
            decoded_after=gzip.decompress(after)
            need(pin(before)==report[part+'_before']['stored'] and pin(after)==report[part+'_after']['stored'],'compressed snapshot pin differs')
            need(pin(decoded_before)==report[part+'_before']['decoded'] and pin(decoded_after)==report[part+'_after']['decoded'],'full snapshot decoded pin differs')
            need(decoded_before==decoded_after,'complete original snapshots are not byte equal')
            rows=json.loads(decoded_before)
            need(len(rows)==8603 and len({r['path'] for r in rows})==8603,'whole source snapshot is incomplete')
            need(all(set(r['stamp'])=={'st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns'} for r in rows),'source snapshot nine-field scope differs')
        need(report['control_before']==report['control_after'],'original control file capture differs')
        result.setdefault('original_controllers',[]).append({'path':str(root/'report.json'),'pin':pin(raw),'status':report['status'],'full_source_and_reference_8603_snapshots_equal':True})
    owner_raw=(SOURCE/'tools/hia_selfhost_process_owner.py').read_bytes()
    for parent,name,count in EXPECTED:
        root=BASE/parent
        report=reports[parent]
        groups=[g for g in report['groups'] if g['name']==name]
        need(len(groups)==1,'missing or duplicate group')
        group=groups[0]
        need(group['expected']==count,'original group count differs')
        path=root/name
        stdout=(path/'stdout').read_bytes()
        stderr=(path/'stderr').read_bytes()
        need(pin(stdout)==group['stdout'] and pin(stderr)==group['stderr'],'complete original streams changed')
        ids=expected_ids(group,root)
        parsed=parse_complete(stderr,ids)
        raw=(path/'owner.json').read_bytes()
        request_raw=(path/'owner.json.request.json').read_bytes()
        receipt=json.loads(raw);request=json.loads(request_raw)
        need(hashlib.sha256(raw).hexdigest()==group['owner']['receipt_sha256'],'owner complete raw changed')
        need(hashlib.sha256(request_raw).hexdigest()==receipt['request_sha256'],'owner request full bytes changed')
        need(receipt['implementation_sha256']==hashlib.sha256(owner_raw).hexdigest(),'actual original owner source differs')
        need(receipt['status']=='OWNED_PROCESS_COMPLETED' and receipt['returncode']==0 and group['owner']['supervisor_returncode']==0,'actual owner did not succeed')
        need(request['command']==group['command'] and request['cwd']==str(SOURCE),'actual original command or root differs')
        need(request['qualification_seconds']==60 and request['cleanup_seconds']==3 and request['deadline_ns']-request['started_ns']==60000000000,'original owner budget differs')
        need(receipt['cleanup']['complete'] is True and receipt['cleanup']['observed_echild'] is True and receipt['cleanup']['remaining_direct_children']==[],'actual owner cleanup incomplete')
        need(receipt['cleanup']['elapsed_ns']<=3000000000 and receipt['cleanup']['deadline_exceeded'] is False,'original cleanup budget exceeded')
        events=receipt['events']
        launched=[e for e in events if e['kind']=='qualification_started']
        exited=[e for e in events if e['kind']=='qualification_exit_observed']
        reaped=[e for e in events if e['kind']=='owned_child_reaped']
        need(len(launched)==len(exited)==1 and launched[0]['pid']==exited[0]['pid']==receipt['qualification_pid'],'original qualified process identity differs')
        need(exited[0]['si_status']==0 and exited[0]['monotonic_ns']-launched[0]['monotonic_ns']<=60000000000,'qualification exit exceeded original budget')
        for child in receipt['direct_and_adopted_children']:
            matches=[e for e in reaped if e['pid']==child['pid'] and e['start_ticks']==child['start_ticks']]
            need(len(matches)==1 and matches[0]['returncode']==0,'observed child identity was not reaped')
        result['groups'].append({'parent':parent,'name':name,'original_count':count,'original_controller_passed':group['passed'],'original_planned_ids':group['planned_ids'],'independent_loader_order':ids,'complete_raw_stdout':pin(stdout),'complete_raw_stderr':pin(stderr),'actual_owner':receipt,'actual_request':request,'complete_unittest':parsed,'passed':True})
    result['all_59_source_methods_completed']=sum(g['original_count'] for g in result['groups'])==59
    result['actual_45_original_source_methods_passed']=True
    result['actual_14_new_boundary_methods_passed']=True
    result['historical_descendant_inventory_complete_claimed']=False
    result['git_probe']=[]
    env={'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PATH':'/usr/bin:/bin','GIT_TERMINAL_PROMPT':'0'}
    for args in (['git','-C',str(REFERENCE),'rev-parse','--show-toplevel'],
                 ['git','-C',str(REFERENCE),'rev-parse','--absolute-git-dir'],
                 ['git','-C',str(REFERENCE),'cat-file','-p','ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9']):
        command=subprocess.run(args,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=15,check=False)
        row={'args':args,'returncode':command.returncode,'stdout':command.stdout.decode('utf-8','strict'),'stderr':command.stderr.decode('utf-8','strict')}
        result['git_probe'].append(row)
        if args[-2:] == ['-p','ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9'] and command.returncode==0:
            commit=command.stdout
            need(hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()=='ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9','canonical original commit bytes differ')
            need(commit.startswith(b'tree 2333c1f60b154adc8512c117bd6ca19e76b72ccf\n'),'canonical original source tree differs')
            result['canonical_commit']=write('f29.commit',commit)
    result['status']='PASS_COMPLETE_ORIGINAL45_AND_NEW14_RAW_STREAMS'
    result['elapsed_ns']=str(time.monotonic_ns()-start)
    out=write('report.json',result)
    print(json.dumps({'status':result['status'],'report':out,'git_probe':[{'returncode':x['returncode'],'args':x['args'],'stdout':x['stdout'] if len(x['stdout'])<300 else '[complete canonical source saved]','stderr':x['stderr']} for x in result['git_probe']]},sort_keys=True),flush=True)

if __name__=='__main__':main()
