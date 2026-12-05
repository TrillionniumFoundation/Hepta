"""Preserve every original393 raw output via exact existing source bytes or complete new raw members; execute no artifact."""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import time
import traceback
import zipfile

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
SOURCE=BASE/'original393-v2'
NATIVE=BASE/'source-authoring-v2/evidence'
OLD=BASE/'original393-export-v1'
OUT=BASE/'original393-export-v2'
INPUT=BASE/'request/original393-export-v2-transport.json'
TRANSPORT_GIT='f38931bc7aa1257c0f3027c3086edeff4b631888'
TRANSPORT_BYTES=51132
REPO='TrillionniumFoundation/Hepta'
PARENT='d7ff3afc3685d47b659bd143922269ab75c36038'
BASE_TREE='9280b2258620925c39e896ad649a82e323ef39cb'
BRANCH='evidence/hia-d30-private-dictionary-original393-20261204-a0c846c577cc-v2'
PREFIX='d30-private-dictionary-original393-v2/'
VIEW='runtime/hia-retained-original393-source/source-view/'
D30='cebadcf62caa95c50ba989751963c5edc82b42de'
D30_TREE='a9d166a94f1398bee7841a74c4b65b53fece69af'
CANDIDATE_TREE='d9faa0a6f85b7676c697c96198196c9701f5688b'
NATIVE_CUSTODY='90d348e009563b0ca130f2e94694345132e24fc8'
REPORT={'bytes':13057,'sha256':'82bedfb97e896b3cf4959d0afc2b953f02ed32cf41acfb8373de8bb5d6c3bac0','git_blob':'93d547d6e5a5f8ae54353e5d7d3534e266c941c3'}
NATIVE_REPORT={'bytes':63851,'sha256':'0bb1fcfccc00bb9e6819c56689c9ce63d982e1322abd371843c5aae086cee7da','git_blob':'0108afca2622a9db1e08155f4078b491703a1ba5'}
OLD_REPORT={'bytes':2742848,'sha256':'08cad22fa5e6cba8d3c9fa33b2160b08988a96e1c61bf14d1c8cb16b70423ccf','git_blob':'05759ccca88f262acd1bbe102f4dc1604b75b6c8'}
BEFORE={'bytes':2209425,'sha256':'9d33f47f7afcaa45d3d92b9aef769db7f5f3795ba6d8f6f544a2277a74e463b6','git_blob':'61f0496700d6b225b85d63184bc9a0da0170e812'}
AFTER={'bytes':2209425,'sha256':'fcdf2a65a48e15fc7055157afd8407a2e02ec699dc630a6b0885a7c95f5ab32d','git_blob':'8efe52776fd6a9dbac27cad4ebf61450fa7b4bd0'}
PACKET={'bytes':2289467,'sha256':'ef36f70681c588af204568fe40552490bf7016ab75065225be25330632cbc05f','git_blob':'2dcfae3271885e03b9a7dc3d7db5b86c3a9f378a'}

def pin(data):
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()}

def identity(row):
    return {k:row[k] for k in ('bytes','sha256','git_blob')}

def wire(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()

def stamp(info):
    return (info.st_dev,info.st_ino,info.st_mode,info.st_uid,info.st_gid,info.st_nlink,info.st_size,info.st_mtime_ns,info.st_ctime_ns)

def physical(path):
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and not path.is_symlink(),str(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        opened=os.fstat(fd)
        with os.fdopen(fd,'rb',closefd=False) as f:
            data=f.read()
        ended=os.fstat(fd)
    finally:
        os.close(fd)
    after=path.lstat()
    assert stamp(before)==stamp(opened)==stamp(ended)==stamp(after) and len(data)==before.st_size,str(path)
    return data,before

def checked(path,expected):
    data,info=physical(path)
    assert pin(data)==expected,str(path)
    return data

def save(name,data):
    if not isinstance(data,bytes):data=wire(data)
    path=OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:
        assert f.write(data)==len(data)
        f.flush();os.fsync(f.fileno())
    assert physical(path)[0]==data
    return pin(data)

def stream_pin(path):
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
    sha=hashlib.sha256();git=hashlib.sha1(b'blob '+str(before.st_size).encode()+b'\0')
    count=0
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        opened=os.fstat(fd)
        with os.fdopen(fd,'rb',closefd=False) as f:
            while True:
                chunk=f.read(524288)
                if not chunk:break
                sha.update(chunk);git.update(chunk);count+=len(chunk)
        ended=os.fstat(fd)
    finally:
        os.close(fd)
    assert stamp(before)==stamp(opened)==stamp(ended)==stamp(path.lstat())
    assert count==before.st_size
    return {'bytes':count,'sha256':sha.hexdigest(),'git_blob':git.hexdigest()}

def complete_tree(rows):
    root={}
    for row in rows:
        node=root;parts=row['path'].split('/')
        assert not row['path'].startswith('/') and all(p not in ('','.','..') for p in parts)
        for part in parts[:-1]:node=node.setdefault(part,{})
        assert parts[-1] not in node and row['mode'] in ('100644','100755')
        node[parts[-1]]=(row['mode'],row['git_blob'])
    def build(node):
        records=[]
        for name,value in node.items():
            if isinstance(value,dict):
                records.append((name.encode()+b'/',b'40000 '+name.encode()+b'\0'+bytes.fromhex(build(value))))
            else:
                mode,oid=value
                records.append((name.encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)))
        data=b''.join(v for _,v in sorted(records))
        return hashlib.sha1(b'tree '+str(len(data)).encode()+b'\0'+data).hexdigest()
    return build(root)

def api(method,path,body=None):
    argv=['/usr/bin/gh','api','--method',method,'repos/'+REPO+'/'+path]
    if body is not None:argv+=['--input','-']
    done=subprocess.run(argv,input=None if body is None else wire(body),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
    assert done.returncode==0,{'method':method,'path':path,'returncode':done.returncode,'stderr':done.stderr.decode(errors='replace')}
    return json.loads(done.stdout)

def fetch_blob(oid):
    response=api('GET','git/blobs/'+oid)
    assert response['sha']==oid and response['encoding']=='base64'
    data=base64.b64decode(''.join(response['content'].split()),validate=True)
    assert len(data)==response['size'] and pin(data)['git_blob']==oid
    return data

def upload(data):
    obj=pin(data)
    made=api('POST','git/blobs',{'encoding':'base64','content':base64.b64encode(data).decode('ascii')})
    assert made['sha']==obj['git_blob']
    assert fetch_blob(made['sha'])==data
    return obj

def legal(name):
    value=PurePosixPath(name)
    assert not value.is_absolute() and '..' not in value.parts and '.' not in value.parts
    assert value.as_posix()==name and name
    return name

def add(z,name,data,mode=0o600):
    legal(name)
    member=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
    member.create_system=3;member.external_attr=(stat.S_IFREG|mode)<<16
    member.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(member,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    return {'path':name,'mode':mode,**pin(data)}

def main():
    OUT.mkdir(mode=0o700,exist_ok=False)
    started=time.monotonic_ns()
    result={'schema':'hepta.d30.original393.exact-reference-custody-export.v2','passed':False,
            'artifact_execution':False,'native_or_tests_run':False,'qualification_changed':False}
    try:
        old_raw=checked(OLD/'report.json',OLD_REPORT)
        old=json.loads(old_raw)
        assert old['passed'] is False and 'assert len(whole)<67108864' in old['error']
        rows=old['files']
        assert len(rows)==8634 and sum(r['bytes'] for r in rows)==581836784
        assert len({r['path'] for r in rows})==len(rows)
        for row in rows:legal(row['path'])
        original_raw=checked(SOURCE/'report.json',REPORT)
        original=json.loads(original_raw)
        assert original['status']=='PASS_ORIGINAL_RETAINED_393_SOURCE_DOMAIN'
        assert original['original_outcome']['passed'] and original['original_outcome']['reported_tests']==393
        assert original['original_inner_seconds']==900 and original['original_inner_cleanup_seconds']==3
        assert original['candidate_nine_attributes_equal'] and original['reference_nine_attributes_equal']
        assert original['workflow_leader_reaped'] and original['workflow_leader_after'] is None
        assert not original['physical_current_source_qualified'] and not original['whole_native_stack_qualified']
        native_raw=checked(NATIVE/'report.json',NATIVE_REPORT)
        native=json.loads(native_raw)
        assert native['passed'] and native['actual_complete_source_tree']==CANDIDATE_TREE
        before_raw=checked(NATIVE/'source-before.json',BEFORE)
        after_raw=checked(NATIVE/'source-after.json',AFTER)
        packet_raw=checked(NATIVE/'candidate-source-changes.json',PACKET)
        before=json.loads(before_raw);after=json.loads(after_raw);packet=json.loads(packet_raw)
        assert len(before)==len(after)==8603
        assert complete_tree(before)==D30_TREE and complete_tree(after)==CANDIDATE_TREE
        old_by={r['path']:r for r in before};new_by={r['path']:r for r in after}
        assert len(packet['changed'])==5
        changed={}
        for change in packet['changed']:
            path=change['path'];legal(path)
            previous=base64.b64decode(change['before_base64'],validate=True)
            current=base64.b64decode(change['after_base64'],validate=True)
            assert pin(previous)==identity(old_by[path]) and pin(current)==identity(new_by[path])
            assert change['before']==old_by[path] and change['after']==new_by[path]
            changed[path]=change
        assert {p for p in old_by if old_by[p]!=new_by[p]}==set(changed)
        custody_raw=fetch_blob(NATIVE_CUSTODY)
        native_custody=json.loads(custody_raw)
        assert native_custody['source_author_actual_pass'] and native_custody['original_raw_members']==266
        native_files={r['path']:r for r in native_custody['original_index_file']['files']}
        for path,expected in [('report.json',NATIVE_REPORT),('source-before.json',BEFORE),('source-after.json',AFTER),('candidate-source-changes.json',PACKET)]:
            assert identity(native_files[path])==expected
        parent=api('GET','git/commits/'+PARENT)
        assert parent['sha']==PARENT and parent['tree']['sha']==BASE_TREE
        base_api=api('GET','git/trees/'+BASE_TREE+'?recursive=1')
        assert base_api['sha']==BASE_TREE and not base_api.get('truncated')
        base_map={r['path']:r for r in base_api['tree'] if r['type']=='blob'}
        assert len(base_map)==1926
        d30_commit=api('GET','git/commits/'+D30)
        assert d30_commit['sha']==D30 and d30_commit['tree']['sha']==D30_TREE
        d30_api=api('GET','git/trees/'+D30_TREE+'?recursive=1')
        assert d30_api['sha']==D30_TREE and not d30_api.get('truncated')
        leaves={r['path']:r for r in d30_api['tree'] if r['type']=='blob'}
        assert len(leaves)==8603
        for row in before:
            leaf=leaves[row['path']]
            assert leaf['sha']==row['git_blob'] and leaf['mode']==row['mode'] and leaf['size']==row['bytes']
        references=[];selected=[]
        for row in rows:
            match=False
            if row['path'].startswith(VIEW):
                name=row['path'][len(VIEW):]
                assert name in old_by and name in new_by
                if identity(row)==identity(old_by[name]):
                    references.append({'original':row,'source_path':name,'source_kind':'existing_d30_git_blob',
                        'repository':REPO,'commit':D30,'tree':D30_TREE,'blob':row['git_blob']})
                    match=True
                elif identity(row)==identity(new_by[name]):
                    assert name in changed
                    references.append({'original':row,'source_path':name,'source_kind':'native_author_complete_packet',
                        'repository':REPO,'custody_commit':PARENT,'custody_blob':NATIVE_CUSTODY,
                        'native_archive':native_custody['archive'],'member':'candidate-source-changes.json',
                        'member_pin':PACKET,'json_path':['changed',list(changed).index(name),'after_base64']})
                    match=True
            if not match:selected.append(row)
        assert len(references)+len(selected)==8634
        assert len(references)>8500 and len(references)<=8603
        assert all(r['path'].startswith(VIEW) for r in [x['original'] for x in references])
        original_paths={r['path'] for r in rows}
        assert {r['original']['path'] for r in references}.isdisjoint({r['path'] for r in selected})
        assert {r['original']['path'] for r in references}|{r['path'] for r in selected}==original_paths
        index={'schema':'hepta.d30.original393.all-output-byte-representation.v2',
            'original_inventory_from_full_v1_read':OLD_REPORT,'original_members':rows,
            'referenced_source_members':references,'new_complete_raw_members':selected,
            'reference_scope':'Exact bytes only; original recorded modes/paths remain in original member records.',
            'existing_d30_full_tree_api':pin(wire(d30_api)),
            'native_custody_commit':PARENT,'native_custody_blob':NATIVE_CUSTODY}
        index_raw=wire(index);index_pin=save('complete-output-index.json',index_raw)
        archive=OUT/'complete-proof-and-projected-source.zip'
        entries=[]
        with zipfile.ZipFile(archive,'x') as z:
            for row in selected:
                data,info=physical(SOURCE/row['path'])
                assert pin(data)==identity(row) and stat.S_IMODE(info.st_mode)==row['mode'],row['path']
                entries.append(add(z,'raw/'+row['path'],data,row['mode']))
            entries.append(add(z,'metadata/complete-output-index.json',index_raw))
            entries.append(add(z,'metadata/failed-export-v1/report.json',old_raw))
            for name,expected in [('report.json',NATIVE_REPORT)]:
                entries.append(add(z,'metadata/native-author/'+name,checked(NATIVE/name,expected)))
            entries.append(add(z,'metadata/native-custody.json',custody_raw))
            entries.append(add(z,'metadata/d30-complete-tree-api.json',wire(d30_api)))
            transport_raw=physical(INPUT)[0]
            assert pin(transport_raw)['git_blob']==TRANSPORT_GIT and len(transport_raw)==TRANSPORT_BYTES
            entries.append(add(z,'metadata/transport-responses.json',transport_raw))
            entries.append(add(z,'metadata/exporter-v1.py',checked(BASE/'request/export_original393.py',
                {'bytes':8858,'sha256':'6b32f2e23be33a2f0c22fb4cf6943906dfb77ff2028a83c31bbb19889a8fe32b','git_blob':'4a088a2bb13307253b55dc330d8a731cd283855a'})))
            entries.append(add(z,'metadata/original393-input-preparer.py',checked(BASE/'request/prepare_original393_inputs.py',
                {'bytes':7502,'sha256':'9552d1d101687561964af1be9ca020d671f344d359fb4d17353c4fb08e8d60b7','git_blob':'41308e660a2e1b04fc01eda2b0cbf2a5828f0b9b'})))
        archive_pin=stream_pin(archive)
        assert archive_pin['bytes']<67108864
        assert len({r['path'] for r in entries})==len(entries)
        with zipfile.ZipFile(archive) as z:
            assert z.namelist()==[r['path'] for r in entries]
            for row in entries:
                data=z.read(row['path'])
                assert pin(data)==identity(row),row['path']
                assert (z.getinfo(row['path']).external_attr>>16)&0o7777==row['mode']
            for name in ('candidate','reference'):
                a=gzip.decompress(z.read('raw/'+name+'-before.json.gz'))
                b=gzip.decompress(z.read('raw/'+name+'-after.json.gz'))
                assert a==b
                assert pin(a)==original[name+'_before']['decoded']==original[name+'_after']['decoded']
            original_result=json.loads(z.read('raw/original-result.json'))
            assert original_result['passed'] and original_result['reported_tests']==393
            assert original_result['original_timeout_seconds']==900 and original_result['source_head']==D30
            assert z.read('raw/tests.stderr')==z.read('raw/runtime/hia-retained-original393-source/tests.stderr')
            assert z.read('raw/original-result.json')==z.read('raw/runtime/hia-retained-original393-source/result.json')
        carriers=[];elements=[]
        with archive.open('rb') as f:
            offset=0;number=0
            while True:
                chunk=f.read(524288)
                if not chunk:break
                carrier=base64.b64encode(chunk)+b'\n'
                obj=upload(carrier);name=PREFIX+'carriers/%04d.b64'%number
                carriers.append({'path':name,'offset':offset,'decoded':pin(chunk),'carrier':obj})
                elements.append({'path':name,'mode':'100644','type':'blob','sha':obj['git_blob']})
                offset+=len(chunk);number+=1
        assert offset==archive_pin['bytes']
        for label,blob in [('native-report.json',native_raw),('original393-report.json',original_raw),
                           ('export_complete_original393.py',Path(__file__).read_bytes())]:
            obj=upload(blob);elements.append({'path':PREFIX+label,'mode':'100644','type':'blob','sha':obj['git_blob']})
        custody={'schema':'hepta.d30.original393.exact-source-reference-custody.v2',
            'data_only':True,'native_or_tests_executed_by_exporter':False,
            'original393_job':'1a2436b8b44-e37d-c180','original_report':REPORT,
            'original393_actual_pass':True,'original393_original_budget_seconds':900,
            'physical_current_source_qualified':False,'whole_cold_qualified':False,'qualification_changed':False,
            'full_original_output_members':8634,'full_original_output_bytes':581836784,
            'source_view_members':8603,'existing_exact_source_references':len(references),
            'existing_exact_source_reference_bytes':sum(r['original']['bytes'] for r in references),
            'new_full_raw_original_members':len(selected),'new_full_raw_original_bytes':sum(r['bytes'] for r in selected),
            'selected_archive_members':len(entries),'selected_archive_decoded_bytes':sum(r['bytes'] for r in entries),
            'archive':archive_pin,'archive_all_members_crc_sha_git_mode_verified':True,
            'all_original_output_bytes_represented_by_exact_git_or_native_packet_or_full_new_raw':True,
            'full_index_member':'metadata/complete-output-index.json','full_index_pin':index_pin,
            'all_archive_member_inventory':entries,'carriers':carriers,
            'all_carriers_created_and_full_fresh_readback':True,
            'original393_process_start_full_json_missing':True,
            'original393_full_driver_bytes_preserved':'raw/driver.py',
            'transport_metadata':'metadata/transport-responses.json',
            'prior_64mib_export_failure_preserved':'metadata/failed-export-v1/report.json',
            'prior_125mb_zip_container_not_copied_to_git':True,
            'prior_failure_does_not_change_original393_pass':True,
            'native_source_custody_commit':PARENT,'native_source_custody_blob':NATIVE_CUSTODY,
            'd30_source_commit':D30,'d30_source_tree':D30_TREE,'physical_candidate_tree':CANDIDATE_TREE,
            'parent':PARENT,'parent_tree':BASE_TREE}
        custody_raw=wire(custody);custody_pin=upload(custody_raw)
        elements.append({'path':PREFIX+'CUSTODY.json','mode':'100644','type':'blob','sha':custody_pin['git_blob']})
        assert not set(base_map).intersection(r['path'] for r in elements)
        tree=api('POST','git/trees',{'base_tree':BASE_TREE,'tree':elements})
        fresh_tree=api('GET','git/trees/'+tree['sha']+'?recursive=1')
        assert fresh_tree['sha']==tree['sha'] and not fresh_tree.get('truncated')
        new_map={r['path']:r for r in fresh_tree['tree'] if r['type']=='blob'}
        assert len(new_map)==len(base_map)+len(elements)
        for name,row in base_map.items():
            assert new_map[name]['sha']==row['sha'] and new_map[name]['mode']==row['mode']
        for row in elements:
            assert new_map[row['path']]['sha']==row['sha'] and new_map[row['path']]['mode']==row['mode']
        commit=api('POST','git/commits',{'message':'Preserve complete original393 proof and exact source references; retain prior data export limit failure',
            'tree':tree['sha'],'parents':[PARENT]})
        actual=api('GET','git/commits/'+commit['sha'])
        assert actual['tree']['sha']==tree['sha'] and [r['sha'] for r in actual['parents']]==[PARENT]
        ref=api('POST','git/refs',{'ref':'refs/heads/'+BRANCH,'sha':commit['sha']})
        assert ref['object']['sha']==commit['sha']
        assert api('GET','git/ref/heads/'+BRANCH)['object']['sha']==commit['sha']
        result.update(passed=True,commit=commit['sha'],tree=tree['sha'],branch=BRANCH,custody=custody_pin,
            archive=archive_pin,carriers=len(carriers),original_members=8634,referenced_members=len(references),
            new_full_raw_members=len(selected),archive_members=len(entries),full_tree_new_leaves=len(elements),
            original393_actual_pass=True,whole_cold_qualified=False,
            original393_process_start_full_json_missing=True)
    except BaseException:
        result['error']=traceback.format_exc()
        raise
    finally:
        result['elapsed_ns']=time.monotonic_ns()-started
        record=save('report.json',result)
        print(json.dumps({'passed':result['passed'],'report':record,'path':str(OUT/'report.json'),
                         'commit':result.get('commit'),'tree':result.get('tree'),'custody':result.get('custody'),
                         'original393_actual_pass':result.get('original393_actual_pass'),
                         'native_or_tests_run':False},sort_keys=True),flush=True)

if __name__=='__main__':main()
