"""Compare the already completed two fresh-state calls, without executing them.

Generated artifact identities are related by a complete bijection.  No field
is discarded: both complete manifests and replies must reconstruct forward
and backward, and every leaf artifact is read and compared byte for byte.
The original equality failure and original owner status remain unchanged.
"""
from pathlib import Path
import copy
import hashlib
import json
import os
import re
import stat
import time
import traceback
import types

ROOT=Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-ordinary-native-pair-20261204-b1359-v1')
OUT=Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-ordinary-native-readback-20261204-b1359-v1')
PROFILE=Path('/home/qq/HeptaRuntimeTasks/hia-b0-worker-sha-startup-profile-20261204-b1359-v1-driver.py')
PROFILE_SHA='3a23531afc2f76e7e56b691ac95c43b66e8e9f81fc13d13591b954341f74fed2'
COMPONENT_SHA='fa67c95c3b4740de87ac1ebf6623143f8cb36ce2f3243034d8cd7147d9edd4ee'
DRIVER_SHA='54bc5de5196a2b47d2c544c2f58a97ec4a5bf7475586a557ea468d6863f776ab'
OWNER_SHA='a364fcfefdf3e0df75d3cbac858c316a59c1765f1b26592e36a143acc66a3042'
REQUEST_SHA='e9a9d8e69daf776e0193218f2cdfd1fd421b99b19c9f8d5a74c385a93acbb4e1'

def require(value,message):
    if not value:
        raise ValueError(message)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def pairs(values):
    out={}
    for key,value in values:
        require(key not in out,'duplicate JSON key')
        out[key]=value
    return out

def parse(raw):
    value=json.loads(raw,object_pairs_hook=pairs)
    require(raw in (canonical(value),canonical(value)+b'\n'),'complete canonical JSON encoding')
    return value

def replace(value,mapping):
    if type(value) is str:
        return mapping.get(value,value)
    if type(value) is dict:
        return {key:replace(item,mapping) for key,item in value.items()}
    if type(value) is list:
        return [replace(item,mapping) for item in value]
    return value

def rewritten(raw,mapping):
    suffix=b'\n' if raw.endswith(b'\n') else b''
    return canonical(replace(parse(raw),mapping))+suffix

def compare(artifacts,replies):
    parsed={case:parse(replies[case]) for case in ('A','B')}
    manifests={case:parsed[case]['response']['result']['manifest'] for case in ('A','B')}
    manifest_raw={case:artifacts[case][manifests[case]['sha256']] for case in ('A','B')}
    documents={case:parse(manifest_raw[case]) for case in ('A','B')}
    for case in ('A','B'):
        require(parsed[case]['complete'] is True and parsed[case]['response']['status']=='completed','settled original reply')
        require(set(manifests[case])=={'id','uri','sha256'},'closed manifest reference')
        require(digest(manifest_raw[case])==manifests[case]['sha256'],'actual complete manifest digest')
        require(parsed[case]['response']['result']['resources']==[manifests[case]],'complete response resource alias')
        for sha,raw in artifacts[case].items():
            require(re.fullmatch('[0-9a-f]{64}',sha) is not None and digest(raw)==sha,'complete leaf artifact bytes')
    mapping={};inverse={};relations=[];leaf_shas=set()
    def bind(left,right,role):
        require(type(left) is str and type(right) is str,'generated identity type')
        require(left not in mapping and right not in inverse,'generated identities must form a bijection')
        mapping[left]=right;inverse[right]=left
        relations.append({'role':role,'original':left,'candidate':right})
    for group,count in (('profile_manifests',7),('resources',19)):
        aa=documents['A'][group];bb=documents['B'][group]
        require(type(aa) is dict and type(bb) is dict and set(aa)==set(bb) and len(aa)==count,'complete named bootstrap resources')
        for role in sorted(aa):
            a,b=aa[role],bb[role]
            require(set(a)==set(b)=={'id','uri','sha256'},'closed bootstrap resource reference')
            require(a['sha256']==b['sha256'],'source payload digest changed')
            sha=a['sha256'];require(artifacts['A'][sha]==artifacts['B'][sha],'complete resource payload bytes differ')
            leaf_shas.add(sha)
            for key,pattern in (('id',r'a-[0-9a-f]{32}'),('uri',r'hia://artifacts/[0-9a-f]{32}')):
                require(re.fullmatch(pattern,a[key]) is not None and re.fullmatch(pattern,b[key]) is not None,'original generated identity syntax')
                bind(a[key],b[key],group+'.'+role+'.'+key)
    for case in ('A','B'):
        catalogs=parsed[case]['response']['result']['language_catalogs']
        require(type(catalogs) is list and len(catalogs)==1,'complete discovery language catalog')
        sha=catalogs[0]['sha256'];leaf_shas.add(sha)
        require(artifacts['A'][sha]==artifacts['B'][sha],'complete language catalog bytes')
        require(set(artifacts[case])==leaf_shas|{manifests[case]['sha256']},'entire artifact inventory closure')
    require(len(leaf_shas)==27 and len(mapping)==52,'complete 26 named references plus independent catalog')
    require(rewritten(manifest_raw['A'],mapping)==manifest_raw['B'],'whole manifest forward reconstruction')
    require(rewritten(manifest_raw['B'],inverse)==manifest_raw['A'],'whole manifest inverse reconstruction')
    for key in ('id','uri','sha256'):
        bind(manifests['A'][key],manifests['B'][key],'response.manifest.'+key)
    require(rewritten(replies['A'],mapping)==replies['B'],'whole response forward reconstruction')
    require(rewritten(replies['B'],inverse)==replies['A'],'whole response inverse reconstruction')
    return {'leaf_artifacts':27,'named_resource_references':26,'generated_identity_relation':relations,
            'complete_manifest_forward_and_inverse':True,'complete_response_forward_and_inverse':True,
            'discarded_fields':[],'manifest_sha256':{case:digest(manifest_raw[case]) for case in ('A','B')}}

def main():
    os.umask(0o077);OUT.mkdir(mode=0o700)
    started=time.monotonic_ns()
    report={'schema':'hepta.worker-sha-ordinary-observation-readback.v1','passed':False,
        'native_products_executed':0,'original_owner_status':'QUALIFICATION_FAILED',
        'original_run_qualification_changed':False,'whole_candidate_cold_qualified':False,
        'whole_installation_qualified':False,'actual_rust_mcp_qualified':False}
    try:
        raw=PROFILE.read_bytes();require(digest(raw)==PROFILE_SHA,'complete captured original physical reader')
        reader=types.ModuleType('ordinary_original_reader');reader.__file__=str(PROFILE)
        exec(compile(raw,str(PROFILE),'exec'),reader.__dict__)
        pins={}
        def read(path,sha=None):
            raw,pin=reader.read(path,sha)
            pins[str(path)]=pin
            return raw
        read(PROFILE,PROFILE_SHA)
        read(ROOT.with_name(ROOT.name+'-driver.py'),DRIVER_SHA)
        component_raw=read(ROOT/'COMPONENT.json',COMPONENT_SHA);component=parse(component_raw)
        owner_raw=read(ROOT/'owner.json',OWNER_SHA);owner=parse(owner_raw)
        owner_request=parse(read(ROOT/'owner.json.request.json',REQUEST_SHA))
        require(component['passed'] is False and 'full original/candidate ordinary business response differs' in component['error'],
                'retain exact original equality failure')
        require(component.get('original_inputs_unchanged_after_failure') is True and 'input_custody_error' not in component,
                'original full source and installation terminal custody')
        require(owner['status']=='QUALIFICATION_FAILED' and owner['returncode']==1 and owner['timed_out'] is False
                and owner['cleanup']['observed_echild'] is True and owner['cleanup']['complete'] is True,
                'complete original owner terminal including cleanup')
        require(owner_request['qualification_seconds']==120 and owner_request['cleanup_seconds']==3
                and owner_request['deadline_ns']-owner_request['started_ns']==120_000_000_000,'unmodified original shared budget')
        calls=component['calls'];require([c['case'] for c in calls]==['A','B'],'both original calls exactly once')
        states={};artifacts={};replies={};requests=[]
        for call in calls:
            case=call['case'];directory=ROOT/('ordinary-'+case);state=directory/'fresh-state'
            require(call['complete_initial_call'] is True and call['returncode']==0 and call['timed_out'] is False,
                    'complete ordinary Worker process')
            require(owner_request['started_ns']<=call['monotonic_started_ns']
                    and call['monotonic_started_ns']+call['elapsed_ns']<=owner_request['deadline_ns'],'actual call within original absolute budget')
            require(call['input_physical_before']==call['input_physical_after'] and call['input_seals']==15
                    and call['input_full_bytes_unchanged'] is True,'actual complete sealed request')
            requests.append(read(directory/'request.json',call['command']['request_sha256']))
            replies[case]=read(directory/'worker.stdout',call['stdout']['sha256'])
            require(not read(directory/'worker.stderr',call['stderr']['sha256']),'complete clean stderr')
            require(parse(replies[case])==call['response'],'original stdout linked to retained observation')
            row=component['constructed'][case]
            require(digest(read(directory/'hia-agent-worker',row['entry_sha256']))==row['entry_sha256'],'actual private entry whole bytes')
            require(digest(read(ROOT/'build'/('launcher-'+case+'.elf'),row['launcher_sha256']))==row['launcher_sha256'],
                    'actual private launcher whole bytes')
            states[case]=reader.full_tree(state)
            artifacts[case]={}
            for relative,pin in states[case]['files'].items():
                if relative.startswith('artifacts/'):
                    name=relative.split('/')
                    require(len(name)==2 and stat.S_IMODE(pin['physical'][2])==0o400,'ordinary immutable artifact layout')
                    artifacts[case][name[1]]=read(state/relative,pin['sha256'])
        require(requests[0]==requests[1],'complete identical actual requests')
        comparison=compare(artifacts,replies)
        negatives=[]
        def refused(name,changed_artifacts,changed_replies):
            try:
                compare(changed_artifacts,changed_replies)
            except (ValueError,KeyError,TypeError):
                negatives.append(name);return
            raise ValueError('negative comparison admitted: '+name)
        q={case:dict(value) for case,value in artifacts.items()};leaf=next(k for k in q['B'] if k!=comparison['manifest_sha256']['B'])
        q['B'][leaf]=q['B'][leaf]+b' ';refused('leaf payload one-byte change',q,replies)
        q={case:dict(value) for case,value in artifacts.items()};q['B'][digest(b'orphan')]=b'orphan'
        refused('unreferenced artifact added',q,replies)
        for field,value in (('backend_sha256','0'*64),('complete',False)):
            q=dict(replies);obj=parse(q['B']);obj[field]=value;q['B']=canonical(obj)+b'\n'
            refused('response '+field+' changed',artifacts,q)
        q=dict(replies);obj=parse(q['B']);obj['response']['result']['manifest']['sha256']='0'*64
        q['B']=canonical(obj)+b'\n';refused('manifest digest relabel',artifacts,q)
        # This changes a static manifest semantic field and honestly republishes its
        # digest in the copied response; only the complete inverse comparison rejects it.
        q={case:dict(value) for case,value in artifacts.items()};rr=dict(replies);old=comparison['manifest_sha256']['B']
        obj=parse(q['B'].pop(old));obj['execution_authority']+=' changed';new=canonical(obj)
        new_sha=digest(new);q['B'][new_sha]=new;response=parse(rr['B'])
        response['response']['result']['manifest']['sha256']=new_sha
        response['response']['result']['resources'][0]['sha256']=new_sha
        rr['B']=canonical(response)+b'\n';refused('semantic manifest change with consistent new digest',q,rr)
        for case in ('A','B'):
            require(reader.full_tree(ROOT/('ordinary-'+case)/'fresh-state')==states[case],'complete terminal state bytes/modes/identities')
        for path,pin in pins.items():
            require(reader.read(Path(path),pin['sha256'])[1]==pin,'complete terminal source/output binding')
        report.update(passed=True,comparison=comparison,negative_refusals=negatives,
            original_component={'bytes':len(component_raw),'sha256':COMPONENT_SHA},
            original_owner={'bytes':len(owner_raw),'sha256':OWNER_SHA},
            whole_state_files=sum(len(v['files']) for v in states.values()),
            whole_state_bytes=sum(v['bytes'] for v in states.values()),
            complete_terminal_physical_unchanged=True,
            actual_worker_elapsed_ns=[call['elapsed_ns'] for call in calls],
            actual_worker_user_cpu_seconds=[call['user_cpu_seconds'] for call in calls],
            ordinary_bootstrap_retained=True,pins=pins,state_inventories=states)
    except BaseException:
        report['error']=traceback.format_exc()
    report['elapsed_ns']=time.monotonic_ns()-started
    raw=canonical(report)+b'\n'
    with (OUT/'REPORT.json').open('xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno());os.fchmod(stream.fileno(),0o400)
    print(json.dumps({'passed':report['passed'],'bytes':len(raw),'sha256':digest(raw),'error':report.get('error'),
                      'actual_worker_elapsed_ns':report.get('actual_worker_elapsed_ns')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
