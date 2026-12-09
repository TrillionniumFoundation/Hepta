"""Recover exact prior development products from a sealed evidence archive; no product execution."""
from pathlib import Path,PurePosixPath
import argparse,copy,difflib,hashlib,io,json,os,stat,tarfile,time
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
m=json.loads(meta_raw);assert m['schema']=='hepta.audit.returned-e2e-products-recovery-preparation.v2'
assert str(Path(__file__).resolve(strict=True))==m['author']['path'];read(Path(__file__).resolve(strict=True),m['author'])
dest=Path(m['destination']);assert dest.parent.resolve(strict=True)==dest.parent and not dest.exists()
oldprep_raw,_=read(m['old_preparation']['path'],m['old_preparation']);oldprep=json.loads(oldprep_raw)
assert oldprep['passed'] and oldprep['input_count']==21 and len(oldprep['inputs'])==21
assert oldprep['all_new_files_0600_uid_gid1000_single_link'] and oldprep['original_all_bytes_physical_unchanged']
old_inputs={}
for name,row in oldprep['inputs'].items():
    raw,identity=read(row['path'],row)
    assert list(identity)==row['physical'] and stat.S_IMODE(identity[2])==0o600
    assert identity[3]==1 and identity[4]==identity[5]==1000
    old_inputs[name]=raw
baseline=json.loads(old_inputs['BASELINE.json']);request=json.loads(old_inputs['NATIVE-REQUEST.json'])
assert len(baseline['products'])==117 and baseline['planned_native_refusal_programs']==2
assert pin(old_inputs['returned-record-e2e-owner-v1.py'])==m['owner']
assert pin(old_inputs['returned-record-e2e-component-v1.py'])==m['component']
failure_raw,_=read(m['failure']['path'],m['failure']);failure=json.loads(failure_raw)
assert failure['passed'] is False and failure['steps']==[]
assert len(failure['errors'])==1 and 'FileNotFoundError' in failure['errors'][0]
assert failure['source_before']==failure['failure_source_after'] and failure['environment_before']==failure['failure_environment_after']
assert failure['terminal_process_owner']['complete'] and failure['terminal_process_owner']['observed_echild']
assert failure['terminal_process_owner']['errors']==failure['terminal_process_owner']['live_children_killed']==failure['terminal_process_owner']['remaining_direct_children']==[]
read(m['failure_observations']['path'],m['failure_observations'])
native_raw,_=read(m['native_result']['path'],m['native_result']);native=json.loads(native_raw)
assert native['passed'] and native['actual_methods']==319 and native['full_source_environment_products_unchanged']
native_root=Path(m['native_result']['path']).parent
before,_=read(native_root/'INPUTS-before.json',native['source_before']);after,_=read(native_root/'INPUTS-after.json',native['source_after'])
assert before==after and pin(before)==failure['source_before']
source_map=json.loads(before);assert len(source_map['files'])==9372
assert sum(row['bytes'] for row in source_map['files'].values())==605946454
assert logical_tree(source_map['files'])=='7f09534e3ceb4c540da839b7f44119b3173c9b40'
assert source_map['head']==baseline['head']=='0745c5828b32ef4f755b2986c5b9863fc6764002'
assert source_map['tree']==baseline['tree']=='0563162099c63bdf794db55e90212e74becd2d92'
original_products={}
for role,row in baseline['products'].items():
    if role in ('compiler','nominal'):continue
    raw,identity=read(row['path'],row);assert stat.S_IMODE(identity[2])==row['mode']
    original_products[role]={'path':row['path'],**pin(raw),'physical':list(identity)}
assert len(original_products)==115
component_raw,_=read(baseline['prior_component']['path'],baseline['prior_component']);component=json.loads(component_raw)
manifest_path=Path(component['nominal']);manifest_raw,_=read(manifest_path,m['nominal_manifest'])
assert hashlib.sha256(manifest_raw).hexdigest()==component['nominal_sha256']
manifest=json.loads(manifest_raw);assert manifest['executable_path']=='hia-nominal-constructor'
assert manifest['compiler_sha256']==baseline['products']['compiler']['sha256']
existing_nominal=manifest_path.parent/manifest['executable_path'];existing_raw,existing_identity=read(existing_nominal,baseline['products']['nominal'])
assert stat.S_IMODE(existing_identity[2])==0o500 and manifest['executable_bytes']==len(existing_raw)
assert manifest['executable_sha256']==hashlib.sha256(existing_raw).hexdigest()
assert original_products['returned319-build:nominal/hia-nominal-constructor']['path']==str(existing_nominal)
assert original_products['returned319-build:nominal/manifest.json']['path']==str(manifest_path)
archive_raw,_=read(m['archive']['path'],m['archive'])
recovered={};archive_rows=[]
with tarfile.open(fileobj=io.BytesIO(archive_raw),mode='r:xz') as tar:
    members=tar.getmembers();assert 2<=len(members)<=1024
    assert len({x.name for x in members})==len(members)
    assert sum(x.size for x in members)<=512<<20
    for member in members:
        name=PurePosixPath(member.name);assert not name.is_absolute() and '..' not in name.parts
        assert member.isfile() and not member.sparse and 0<=member.size<=16<<20
        assert member.mode&0o7000==0
        archive_rows.append({'name':member.name,'bytes':member.size,'mode':member.mode})
    for role,entry in m['members'].items():
        member=tar.getmember(entry['member']);expected=baseline['products'][role]
        assert member.size==expected['bytes'] and member.mode==expected['mode']
        with tar.extractfile(member) as stream:raw=stream.read(member.size+1)
        assert pin(raw)=={k:expected[k] for k in ('bytes','sha256')}
        recovered[role]=raw
assert set(recovered)=={'compiler','nominal'} and recovered['nominal']==existing_raw
new_baseline_raw=old_inputs['BASELINE.json']
for role,entry in m['members'].items():
    before_literal=json.dumps(baseline['products'][role]['path']).encode();after_literal=json.dumps(str(dest/entry['filename'])).encode()
    assert new_baseline_raw.count(before_literal)==1;new_baseline_raw=new_baseline_raw.replace(before_literal,after_literal)
before_literal=json.dumps(baseline['output']).encode();after_literal=json.dumps(m['native_output']).encode()
assert new_baseline_raw.count(before_literal)==1;new_baseline_raw=new_baseline_raw.replace(before_literal,after_literal)
assert pin(new_baseline_raw)==m['new_baseline']
new_baseline=json.loads(new_baseline_raw);inverse=copy.deepcopy(new_baseline)
for role in m['members']:inverse['products'][role]['path']=baseline['products'][role]['path']
inverse['output']=baseline['output'];assert inverse==baseline
assert new_baseline['prior_component']==baseline['prior_component'] and new_baseline['budgets']==baseline['budgets']
new_request_raw=old_inputs['NATIVE-REQUEST.json']
for old,new in [(str(Path(oldprep['new_protocol'])/'BASELINE.json'),str(dest/'BASELINE.json')),
                (pin(old_inputs['BASELINE.json'])['sha256'],pin(new_baseline_raw)['sha256']),
                (request['idempotency_key'],m['native_key'])]:
    old_literal=json.dumps(old).encode();new_literal=json.dumps(new).encode()
    assert new_request_raw.count(old_literal)==1;new_request_raw=new_request_raw.replace(old_literal,new_literal)
assert pin(new_request_raw)==m['new_native_request']
new_request=json.loads(new_request_raw);expected_request=copy.deepcopy(request)
expected_request['args'][4]=str(dest/'BASELINE.json');expected_request['args'][6]=pin(new_baseline_raw)['sha256'];expected_request['idempotency_key']=m['native_key']
assert new_request==expected_request and new_request['timeout_seconds']==330
assert new_baseline['budgets']=={'aggregate_seconds':300,'supervisor_seconds':330,'each_original_native_compile_seconds':20,'each_nominal_subprocess_seconds':30,'actual_machine_call_seconds':20,'process_cleanup_seconds':3}
dest.mkdir(mode=0o700);directory=dest.stat();assert stat.S_IMODE(directory.st_mode)==0o700 and directory.st_uid==directory.st_gid==1000
created={}
for role,entry in m['members'].items():created[entry['filename']]=write(dest/entry['filename'],recovered[role],baseline['products'][role]['mode'])
created['BASELINE.json']=write(dest/'BASELINE.json',new_baseline_raw)
created['NATIVE-REQUEST.json']=write(dest/'NATIVE-REQUEST.json',new_request_raw)
write(dest/'BASELINE-v1-to-v2.diff',''.join(difflib.unified_diff(old_inputs['BASELINE.json'].decode().splitlines(keepends=True),new_baseline_raw.decode().splitlines(keepends=True),fromfile='v1/BASELINE.json',tofile='v2/BASELINE.json')).encode())
write(dest/'REQUEST-v1-to-v2.diff',''.join(difflib.unified_diff(old_inputs['NATIVE-REQUEST.json'].decode().splitlines(keepends=True),new_request_raw.decode().splitlines(keepends=True),fromfile='v1/NATIVE-REQUEST.json',tofile='v2/NATIVE-REQUEST.json')).encode())
for path,(raw,identity) in list(captures.items()):
    current,now=read(Path(path));assert current==raw and now==identity
assert stat.S_IMODE(dest.stat().st_mode)==0o700 and time.monotonic()<deadline
result={'schema':'hepta.audit.returned-e2e-products-recovery-result.v2','passed':True,'product_executed':False,
        'original_failure':m['failure'],'original_all_captured_bytes_physical_unchanged':True,'old_protocol_inputs':oldprep['inputs'],
        'unchanged_original_build_products':original_products,'source_map':pin(before),'logical_tree':'7f09534e3ceb4c540da839b7f44119b3173c9b40',
        'source_scope':'SEALED_319_MAPS_AND_ORIGINAL_PROTOCOL_INPUTS; FULL_LIVE_SOURCE_RECAPTURE_REMAINS_NATIVE_OWNER',
        'archive':m['archive'],'archive_member_count':len(archive_rows),'recovered_from_members':m['members'],'created':created,
        'prior_component_unchanged':baseline['prior_component'],'nominal_manifest':{'path':str(manifest_path),**pin(manifest_raw)},
        'actual_selected_nominal':{'path':str(existing_nominal),**pin(existing_raw),'physical':list(existing_identity)},
        'nominal_descriptor_derived':False,'owner_component_bytes_unchanged':True,'budget_seconds':120,'elapsed_seconds':time.monotonic()-began,
        'native_request':pin(new_request_raw),'native_key':m['native_key'],'original_failure_reclassified_as_pass':False,
        'old_temporary_paths_restored':False,'new_product_cold_qualification':False}
write(dest/'PREPARATION.json',encoded(result));print(json.dumps({'passed':True,'output':str(dest),'result':pin(encoded(result))}),flush=True)
