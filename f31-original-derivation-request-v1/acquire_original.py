"""Read exact original F31 Actions artifacts and Git bytes; execute no artifact."""
from pathlib import Path, PurePosixPath
import base64, hashlib, io, json, os, resource, stat, subprocess, sys, tarfile, time, zipfile, zlib
BASE=Path('/home/alex/HeptaRuntimeTasks/hia-f31-original-derivation-readback-a0c846c577cc-v1')
REPO='TrillionniumFoundation/Hepta'
HEAD='d21c6f7e9d1ff317a58124d03a3cc5c66e8ddd95'
TREE='159a3ebda4414976e4efcc07a54d77cb7290dd8e'
RUN=47455748940
JOB=145468640029
START=time.monotonic_ns()
DEADLINE=time.monotonic()+270
COMMANDS=[]
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def filepin(path):
    n=path.stat().st_size; a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(n).encode()+b'\0')
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):a.update(chunk);b.update(chunk)
    return {'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest()}
def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    assert path.read_bytes()==raw
def js(path,obj):write(path,(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())
def gh(endpoint,path):
    left=DEADLINE-time.monotonic()
    assert left>1,('data-reader-budget',left)
    argv=['/usr/bin/gh','api',endpoint]
    err=BASE/'commands'/('%03d.stderr'%len(COMMANDS));err.parent.mkdir(exist_ok=True)
    before=time.monotonic_ns()
    with path.open('xb') as output,err.open('xb') as stderr:
        child=subprocess.run(argv,stdout=output,stderr=stderr,timeout=min(180,left),check=False)
    row={'argv':argv,'returncode':child.returncode,'elapsed_ns':time.monotonic_ns()-before,'stdout':filepin(path),'stderr':filepin(err)}
    COMMANDS.append(row);js(BASE/'commands'/('%03d.json'%(len(COMMANDS)-1)),row)
    assert child.returncode==0,row
    return json.loads(path.read_bytes()) if path.suffix=='.json' else None
def safe_name(name):
    p=PurePosixPath(name)
    assert name and not p.is_absolute() and '..' not in p.parts and '\\' not in name
    return p
def full_zip(kind,expected):
    path=BASE/(kind+'.zip')
    gh('repos/'+REPO+'/actions/artifacts/'+str(expected['id'])+'/zip',path)
    actual=filepin(path)
    assert actual['bytes']==expected['size_in_bytes'] and 'sha256:'+actual['sha256']==expected['digest'],(kind,actual,expected)
    rows=[]
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();assert len({x.filename for x in infos})==len(infos)
        for x in infos:
            safe_name(x.filename);assert not x.is_dir()
            a=hashlib.sha256();b=hashlib.sha1(b'blob '+str(x.file_size).encode()+b'\0');n=0;crc=0
            with z.open(x) as f:
                for chunk in iter(lambda:f.read(1048576),b''):
                    n+=len(chunk);a.update(chunk);b.update(chunk);crc=zlib.crc32(chunk,crc)
            assert n==x.file_size and crc&0xffffffff==x.CRC
            rows.append({'path':x.filename,'bytes':n,'sha256':a.hexdigest(),'git_blob':b.hexdigest(),
                         'original_zip_crc32':x.CRC,'compress_size':x.compress_size,'compress_type':x.compress_type,
                         'external_attr':x.external_attr,'date_time':list(x.date_time),'header_offset':x.header_offset})
    rows.sort(key=lambda x:x['path'])
    js(BASE/kind/'all-raw-members.json',rows)
    result={'schema':'hepta.f31.original-artifact-full-byte-readback.v1','passed':True,'run_id':RUN,'job_id':JOB,
            'source_head':HEAD,'artifact':expected,'archive':actual,'member_count':len(rows),
            'raw_bytes':sum(x['bytes'] for x in rows),'all_raw_member_bytes_crc_sha_git_verified':True,
            'native_artifacts_executed':False}
    js(BASE/kind/'full-readback.json',result)
    return result
def blob(sha,path):
    api=path.with_name(path.name+'.git-api.json')
    obj=gh('repos/'+REPO+'/git/blobs/'+sha,api)
    assert obj['sha']==sha and obj['encoding']=='base64'
    raw=base64.b64decode(''.join(obj['content'].splitlines()),validate=True)
    assert pin(raw)['git_blob']==sha and len(raw)==obj['size']
    write(path,raw);return raw
def main():
    payload=sys.stdin.buffer.read();spec=json.loads(payload)
    assert spec['head']==HEAD and spec['tree']==TREE and spec['run_id']==RUN and spec['job_id']==JOB
    assert not BASE.exists()
    BASE.mkdir(mode=0o700);write(BASE/'original-input.json',payload);write(BASE/'acquire_original.py',Path(__file__).read_bytes())
    js(BASE/'resource-before.json',{'time_ns':time.time_ns(),'python':sys.version,'usage':list(resource.getrusage(resource.RUSAGE_SELF)),'statvfs':list(os.statvfs(BASE))})
    run=gh('repos/'+REPO+'/actions/runs/'+str(RUN),BASE/'run-api.json')
    assert run['head_sha']==HEAD and run['head_commit']['tree_id']==TREE and run['conclusion']=='success' and run['run_attempt']==1 and run['event']=='push'
    jobs=gh('repos/'+REPO+'/actions/runs/'+str(RUN)+'/jobs',BASE/'jobs-api.json')
    job=next(x for x in jobs['jobs'] if x['id']==JOB)
    assert job['conclusion']=='success' and all(x['conclusion']=='success' for x in job['steps'])
    artifacts=gh('repos/'+REPO+'/actions/runs/'+str(RUN)+'/artifacts',BASE/'artifacts-api.json')
    assert artifacts['total_count']==2
    byid={x['id']:x for x in artifacts['artifacts']}
    for expected in spec['artifacts'].values():
        assert all(byid[expected['id']][k]==expected[k] for k in ('id','name','size_in_bytes','digest'))
        assert byid[expected['id']]['workflow_run']['head_sha']==HEAD
    gh('repos/'+REPO+'/actions/jobs/'+str(JOB)+'/logs',BASE/'original-job.log')
    assert filepin(BASE/'original-job.log')==spec['job_log']
    result={kind:full_zip(kind,expected) for kind,expected in spec['artifacts'].items()}
    tree=gh('repos/'+REPO+'/git/trees/'+TREE+'?recursive=1',BASE/'frozen-source-tree.json')
    assert tree['sha']==TREE and tree['truncated'] is False
    files={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    assert len(files)==8603
    for source,target in [
        ('docs/HIA_NATIVE_SOURCE_AUTHORITY.json','frozen-native-authority.json'),
        ('tools/generate_hia_cold_replay_owner.py','generate_hia_cold_replay_owner.py'),
        ('tools/hia_native_cold_construct.py','hia_native_cold_construct.py')]:
        blob(files[source]['sha'],BASE/target)
    with zipfile.ZipFile(BASE/'evidence.zip') as z:
        selected=('source-identity.json','source-input/report.json','source-input/source-manifest.hiasxm',
          'preseed/report.json','preparation/report.json','preparation/source-manifest.json',
          'preparation/native-contract-producer.stdout','authoring/report.json','build/qualification.json',
          'build/toolchain/process-owner.receipt','build/toolchain/build.receipt','bootstrap.export.json',
          'frontend/qualification.json',
          'preparation/development-plans/examples/hia_bootstrap/cold_build_plans/build-plan.json')
        for name in selected:write(BASE/'selected'/name,z.read(name))
        plan=json.loads(z.read(selected[-1]))
        assert len(plan['stages'])==7
        (BASE/'original-plan-git').mkdir()
        for row in plan['stages']:
            name='%02d-%s'%(row['id'],row['name'])
            source='examples/hia_bootstrap/cold_build_plans/'+name+'.hiacases'
            obj=gh('repos/'+REPO+'/git/blobs/'+files[source]['sha'],BASE/'original-plan-git'/(name+'.json'))
            assert obj['sha']==files[source]['sha'] and obj['encoding']=='base64'
            body=base64.b64decode(''.join(obj['content'].splitlines()),validate=True)
            assert pin(body)['git_blob']==files[source]['sha'] and len(body)==files[source]['size']
    with zipfile.ZipFile(BASE/'delivery.zip') as z:
        dm=json.loads(z.read('delivery-manifest.json'))
        assert dm['source']=={'head':HEAD,'tree':TREE,'tracked_status':''}
        assert dm['source_derivation_only'] is True and not dm['whole_cold_qualified'] and not dm['whole_native_delivery_qualified']
        write(BASE/'delivery-manifest.json',z.read('delivery-manifest.json'))
        write(BASE/'ci-outcomes.json',z.read('ci-outcomes.json'))
        body=z.read('delivery.tar');assert {k:pin(body)[k] for k in ('bytes','sha256')}==dm['archive']
        with tarfile.open(fileobj=io.BytesIO(body),mode='r:') as t:
            members=t.getmembers()
            assert len(members)==13 and len({m.name for m in members})==13 and set(m.name for m in members)==set(dm['files'])
            delivery=[]
            for m in members:
                safe_name(m.name);assert m.isfile()
                b=t.extractfile(m).read();expected=dm['files'][m.name]
                assert pin(b)=={k:expected[k] for k in ('bytes','sha256','git_blob')} and m.mode==expected['mode']
                write(BASE/'product'/m.name,b)
                delivery.append({'path':m.name,**expected})
        js(BASE/'delivery-files.json',delivery)
    js(BASE/'resource-after.json',{'time_ns':time.time_ns(),'python':sys.version,'usage':list(resource.getrusage(resource.RUSAGE_SELF)),'statvfs':list(os.statvfs(BASE))})
    report={'schema':'hepta.f31.exact-original-derivation-data-acquisition.v1','passed':True,
            'source_head':HEAD,'source_tree':TREE,'run_id':RUN,'job_id':JOB,'artifacts':result,
            'job_log':filepin(BASE/'original-job.log'),'frozen_source_tree':filepin(BASE/'frozen-source-tree.json'),
            'original13':delivery,'commands':COMMANDS,'native_artifacts_executed':False,
            'whole_cold_qualified':False,'elapsed_ns':time.monotonic_ns()-START}
    js(BASE/'acquisition-report.json',report)
    print(json.dumps({'passed':True,'root':str(BASE),'members':sum(x['member_count'] for x in result.values()),'raw_bytes':sum(x['raw_bytes'] for x in result.values()),'delivery_inputs':len(delivery),'elapsed_ns':report['elapsed_ns']}))
if __name__=='__main__':main()
