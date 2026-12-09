"""Prepare a finite returned-loan E2E packet and source publication data only."""
from pathlib import Path,PurePosixPath
import argparse,ast,base64,difflib,hashlib,io,json,os,stat,tarfile,time
p=argparse.ArgumentParser();p.add_argument('--metadata',type=Path,required=True);p.add_argument('--sha256',required=True);a=p.parse_args()
began=time.monotonic();deadline=began+120
captures={}
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def physical(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(path,expected=None):
    path=Path(path);assert time.monotonic()<deadline and path.is_absolute() and path.resolve(strict=True)==path
    before=path.lstat();fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        first=os.fstat(fd);identity=physical(first)
        assert identity==physical(before) and stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_size<=16<<20
        chunks=[];remaining=first.st_size+1
        while remaining:
            raw=os.read(fd,min(65536,remaining))
            if not raw:break
            chunks.append(raw);remaining-=len(raw)
        body=b''.join(chunks);assert len(body)==first.st_size and physical(os.fstat(fd))==identity
    finally:os.close(fd)
    assert physical(path.lstat())==identity and path.resolve(strict=True)==path
    if expected:assert pin(body)=={k:expected[k] for k in ('bytes','sha256')},str(path)
    if str(path) in captures:assert captures[str(path)]==(body,identity)
    else:captures[str(path)]=(body,identity)
    return body,identity
def write(path,body,mode=0o600):
    assert time.monotonic()<deadline
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,mode)
    with os.fdopen(fd,'wb') as stream:stream.write(body);stream.flush();os.fsync(stream.fileno())
    raw,identity=read(path,pin(body));assert raw==body and stat.S_IMODE(identity[2])==mode
    assert identity[3]==1 and identity[4]==identity[5]==1000
    return {'path':str(path),**pin(body),'physical':list(identity)}
def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def logical_tree(rows):
    tree={}
    for name,row in rows.items():
        path=PurePosixPath(name);assert not path.is_absolute() and '..' not in path.parts
        node=tree
        for part in path.parts[:-1]:node=node.setdefault(part,{})
        assert path.parts[-1] not in node;node[path.parts[-1]]=(row['git_mode'],row['git_blob'])
    def tree_id(node):
        body=b''
        for name,value in sorted(node.items(),key=lambda x:(x[0]+('/' if isinstance(x[1],dict) else '')).encode()):
            mode,oid=('40000',tree_id(value)) if isinstance(value,dict) else value
            body+=mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)
        return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
    return tree_id(tree)
meta_raw,_=read(a.metadata);assert hashlib.sha256(meta_raw).hexdigest()==a.sha256
m=json.loads(meta_raw);assert m['schema']=='hepta.audit.returned-e2e-pure-preparation.v1'
assert str(Path(__file__).resolve(strict=True))==m['author']['path']
read(Path(__file__).resolve(strict=True),m['author'])
protocol=Path(m['protocol']);output=Path(m['output'])
assert not protocol.exists() and not output.exists()
for parent in (protocol.parent,output.parent):
    assert parent.resolve(strict=True)==parent and parent.is_dir()
source=Path(m['source']);native=Path(m['native_result']['path']).parent
native_raw,_=read(m['native_result']['path'],m['native_result']);actual=json.loads(native_raw)
assert actual['passed'] and actual['actual_methods']==319 and actual['full_source_environment_products_unchanged']
assert actual['base_head']==m['base_commit'] and not actual['new_source_matching_cold']
before_raw,_=read(native/'INPUTS-before.json',actual['source_before'])
after_raw,_=read(native/'INPUTS-after.json',actual['source_after']);assert before_raw==after_raw
source_map=json.loads(before_raw);rows=source_map['files']
assert source_map['head']==m['base_commit'] and source_map['tree']==m['base_tree'] and source_map['parent']==m['base_parent']
assert len(rows)==9372 and sum(x['bytes'] for x in rows.values())==605946454
assert logical_tree(rows)==m['overlay_tree']
native_baseline_raw,_=read(m['native_baseline']['path'],m['native_baseline']);native_baseline=json.loads(native_baseline_raw)
base_rows={n:r for n,r in rows.items() if n not in native_baseline['new_files']}
assert len(base_rows)==9358 and logical_tree(base_rows)==m['base_tree']
assert source_map['staged']=={n:{k:r[k] for k in ('git_mode','git_blob')} for n,r in base_rows.items()}
raw_commit,_=read(m['raw_commit']['path'],m['raw_commit'])
assert hashlib.sha1(b'commit '+str(len(raw_commit)).encode()+b'\0'+raw_commit).hexdigest()==m['base_commit']
headers=raw_commit.split(b'\n\n',1)[0].splitlines()
assert [x for x in headers if x.startswith(b'tree ')]==[('tree '+m['base_tree']).encode()]
assert [x for x in headers if x.startswith(b'parent ')]==[('parent '+m['base_parent']).encode()]
old={}
for role,row in m['old_templates'].items():old[role]=read(row['path'],row)[0].decode()
packet={}
for name,row in m['files'].items():
    path=PurePosixPath(name);assert not path.is_absolute() and '..' not in path.parts
    raw,identity=read(row['path'],row)
    if 'source_path' in row:
        expected=rows[row['source_path']]
        assert pin(raw)=={k:expected[k] for k in ('bytes','sha256')} and list(identity)==expected['physical']
    packet[name]=raw
assert len(packet)==21
component=packet['returned-record-e2e-component-v1.py'].decode();owner=packet['returned-record-e2e-owner-v1.py'].decode()
def definitions(text):
    parsed=ast.parse(text)
    return {n.name:ast.get_source_segment(text,n) for n in parsed.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
old_owner=definitions(old['owner']);new_owner=definitions(owner)
assert set(old_owner)==set(new_owner)
same_owner=[n for n in old_owner if n!='main']
assert len(same_owner)==16 and all(old_owner[n]==new_owner[n] for n in same_owner)
old_component=definitions(old['component']);new_component=definitions(component)
assert set(new_component)-set(old_component)=={'observed_link'}
same_component=[n for n in old_component if n not in ('link_compile','call_library')]
assert len(same_component)==8 and all(old_component[n]==new_component[n] for n in same_component)
baseline=json.loads(packet['BASELINE.json']);request=json.loads(packet['NATIVE-REQUEST.json'])
assert baseline['head']==m['base_commit'] and baseline['tree']==m['base_tree'] and baseline['parent']==m['base_parent']
assert baseline['source']==str(source) and baseline['new_files']==native_baseline['new_files']
assert baseline['budgets']==json.loads(old['baseline'])['budgets']
assert baseline['budgets']=={'aggregate_seconds':300,'supervisor_seconds':330,'each_original_native_compile_seconds':20,'each_nominal_subprocess_seconds':30,'actual_machine_call_seconds':20,'process_cleanup_seconds':3}
assert request['host']=='ai395' and request['timeout_seconds']==330 and request['executable']==baseline['python']
assert request['args']==['-I','-B',str(protocol/'returned-record-e2e-owner-v1.py'),'--baseline',str(protocol/'BASELINE.json'),'--baseline-sha256',pin(packet['BASELINE.json'])['sha256'],'--runner-sha256',pin(packet['returned-record-e2e-owner-v1.py'])['sha256']]
assert request['idempotency_key']==m['native_key']
assert baseline['component_driver']['path']==str(protocol/'returned-record-e2e-component-v1.py')
assert {k:baseline['component_driver'][k] for k in ('bytes','sha256')}==pin(packet['returned-record-e2e-component-v1.py'])
assert baseline['planned_native_refusal_programs']==2
assert len(baseline['products'])==117 and len(baseline['refused_inputs'])==2
for row,name in [(baseline['input'],'input-workspace.json'),(baseline['refused_inputs'][0],'refused-local-escape.json'),(baseline['refused_inputs'][1],'refused-borrowed-owner.json')]:
    assert row['path']==str(protocol/name) and {k:row[k] for k in ('bytes','sha256')}==pin(packet[name])
assert pin(packet['prior/linked-core.json'])==baseline['prior_actual_primitive_core']
returned=json.loads(packet['prior/RETURNED-NATIVE-TESTS.json']);assert returned['passed'] and returned['tests_run']==60
case_by_name={x['name']:x for x in returned['cases']}
assert case_by_name['three_module_nested_mutable_then_read_return']['input_sha256']==baseline['input']['sha256']
assert case_by_name['three_module_nested_mutable_then_read_return']['captured_outputs']['linked-core.json']==baseline['prior_actual_primitive_core']
for row in baseline['refused_inputs']:
    case=case_by_name[row['case']]
    assert case['input_sha256']==row['sha256'] and case['expected_stage']=='nominal'
    assert case['refusal']==row['diagnostic']['code']+': '+row['diagnostic']['message']
new_sources={}
for name,row in native_baseline['new_files'].items():
    raw,identity=read(source/name,row)
    assert list(identity)==rows[name]['physical']
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
    new_sources[name]=raw
assert len(new_sources)==14
protocol.mkdir(mode=0o700);output.mkdir(mode=0o700)
directories={protocol}
for name in sorted(packet):
    for parent in (protocol/name).parents:
        if parent==protocol:break
        if protocol in parent.parents:directories.add(parent)
for directory in sorted(directories,key=lambda x:len(x.parts)):
    if directory!=protocol:directory.mkdir(mode=0o700)
assert all(stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==p.stat().st_gid==1000 for p in directories)
created={}
for name,raw in sorted(packet.items()):created[name]=write(protocol/name,raw)
comparison={'old_templates':m['old_templates'],'unchanged_owner_definitions':same_owner,'unchanged_component_definitions':same_component,
 'new_mechanical_tee_definition':'observed_link','source_resolver_or_emitter_added':False,'native_execution':False}
write(output/'HELPER-COMPARISON.json',encoded(comparison))
diff=''.join(difflib.unified_diff(old['owner'].splitlines(keepends=True),owner.splitlines(keepends=True),fromfile='resource/owner.py',tofile='returned/owner.py'))
diff+=''.join(difflib.unified_diff(old['component'].splitlines(keepends=True),component.splitlines(keepends=True),fromfile='resource/component.py',tofile='returned/component.py'))
write(output/'RESOURCE-TO-RETURNED-E2E.diff',diff.encode())
write(output/'SOURCE-INPUTS-before.original.json',before_raw)
write(output/'SOURCE-INPUTS-after.original.json',after_raw)
write(output/'BASE-COMMIT.reconstructed.raw',raw_commit)
logical={name:{k:row[k] for k in ('bytes','sha256','git_blob','git_mode','mode')} for name,row in rows.items()}
write(output/'COMPLETE-LOGICAL-SOURCE-MAP.json',encoded({'schema':'hepta.audit.logical-source-map.v1','base_commit':m['base_commit'],'tree':m['overlay_tree'],'files':logical}))
archive=output/'NEW14-SOURCE.tar.xz'
with archive.open('xb') as f:
    with tarfile.open(fileobj=f,mode='w:xz',preset=6) as tar:
        for name,raw in sorted(new_sources.items()):
            entry=tarfile.TarInfo(name);entry.size=len(raw);entry.mode=0o644;entry.uid=entry.gid=0;entry.mtime=0
            tar.addfile(entry,io.BytesIO(raw))
archive_raw,_=read(archive)
with tarfile.open(fileobj=io.BytesIO(archive_raw),mode='r:xz') as tar:
    members=tar.getmembers();assert len(members)==14 and {x.name for x in members}==set(new_sources)
    for member in members:assert member.isfile() and member.mode==0o644 and not member.sparse and tar.extractfile(member).read()==new_sources[member.name]
publication={'schema':'hepta.audit.returned-loan-development-publication-preparation.v1','sole_parent':m['base_commit'],'base_tree':m['base_tree'],'logical_tree':m['overlay_tree'],
 'files':9372,'bytes':605946454,'new_files':native_baseline['new_files'],'actual_native_methods':319,'old259_are_tests_of_new_owners':False,
 'source_archive':{'path':str(archive),**pin(archive_raw)},'native_E2E_executed':False,'cold_qualified':False,'F5_delivery_qualified':False,'whole_language_qualified':False,
 'source_identity':'ACTUAL0745_PLUS14_UNTRACKED_OVERLAY','commit_or_ref_created':False}
write(output/'PUBLICATION-MATERIALS.json',encoded(publication))
for path,(raw,identity) in list(captures.items()):
    again,now=read(Path(path));assert again==raw and now==identity
for name,row in created.items():assert read(protocol/name)[0]==packet[name]
assert set(path.relative_to(protocol).as_posix() for path in protocol.rglob('*') if path.is_file())==set(packet)
assert all(stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==p.stat().st_gid==1000 for p in directories)
assert time.monotonic()<deadline
result={'schema':'hepta.audit.returned-e2e-pure-preparation-result.v1','passed':True,'new_protocol':str(protocol),'output':str(output),
 'input_count':len(created),'inputs':created,'directories':[str(x) for x in sorted(directories)],'original_all_bytes_physical_unchanged':True,
 'all_new_files_0600_uid_gid1000_single_link':True,'all_new_directories_0700_uid_gid1000':True,'source_map_pin':pin(before_raw),
 'logical_tree':m['overlay_tree'],'new14_source_archive':pin(archive_raw),'owner_unchanged_definitions':16,'component_unchanged_definitions':8,
 'product_executed':False,'native_key':m['native_key'],'native_request':pin(packet['NATIVE-REQUEST.json']),'elapsed_seconds':time.monotonic()-began,'budget_seconds':120}
write(output/'PREPARATION.json',encoded(result))
print(json.dumps({'passed':True,'output':str(output),'result':pin(encoded(result))}),flush=True)
