"""Independent fixed-source/data read. No project imports or native execution."""
from pathlib import Path
import ast, hashlib, io, json, os, stat, time, zipfile
G=Path('/tmp/hia-generic-budgeted-core-001'); H=G/'inline-native-v1/observation'; OLD=G/'native-witness-v2'
OUT=Path('/tmp/hia-root-active-38b4/inline-native-peer-v1')
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns'); files={}
def pin(b):
 return {'bytes':len(b),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),'sha256':hashlib.sha256(b).hexdigest()}
def stamp(s): return {k:getattr(s,k) for k in FIELDS}
def read(p,expected=None,mode=None):
 p=Path(p); fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  before=os.fstat(fd); assert stat.S_ISREG(before.st_mode)
  with os.fdopen(fd,'rb',closefd=False) as f: b=f.read()
  after=os.fstat(fd)
 finally: os.close(fd)
 assert stamp(before)==stamp(after)==stamp(p.stat(follow_symlinks=False))
 if expected is not None: assert pin(b)=={k:expected[k] for k in ('bytes','git_blob','sha256')},p
 if mode is not None: assert stat.S_IMODE(before.st_mode)==mode,p
 row={'pin':pin(b),'physical':stamp(before)}; assert str(p) not in files or files[str(p)]==row
 files[str(p)]=row; return b
def functions(b):
 lines=b.decode().splitlines(True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]).encode() for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)}
def dump(name,value):
 b=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
 with (OUT/name).open('xb') as f:f.write(b)
 return pin(b)
def main():
 start=time.monotonic_ns(); OUT.mkdir(mode=0o700); assert not (H/'attempt001').exists()
 raw=read(H/'INPUTS.json'); c=json.loads(raw); old=json.loads(read(OLD/'INPUTS.json'))
 replacements=json.loads(read(H/'REPLACEMENTS.json')); static=json.loads(read(H/'STATIC_REVIEW.json'))
 manifest=json.loads(read(H/'OBSERVER_FILES.json')); assert static['inputs']==pin(raw)
 assert c['source_candidate']=='943c2b5ff362d50d2bf13260279776fe5ef10884'
 assert c['source_tree']=='4b744a1353c1b9e6ee75bc9627b0ca8afe08b982'
 assert c['limits']==old['limits']=={'prepare_seconds':60,'native_call_seconds':30,'inspect_seconds':60,'term_seconds':3,'kill_seconds':3,'native_calls':5,'module_count':2,'json_bytes':8388608,'json_nodes':1048576,'json_depth':128,'object_bytes':1048576,'link_bytes':8388608,'link_workspace_bytes':16777216}
 for k in ('roles','retained_roles','canonical_core','original_report_status','component_producer_source_candidate','component_producer_source_tree'):assert c[k]==old[k],k
 checked={}
 for label,name in [('outer','observe_module_build.py'),('phase','component_phase.py')]:
  before=read(OLD/name); assert read(H/'retained'/name)==before; after=read(H/name); current=before.decode()
  for row in replacements[label]:
   assert current.count(row['old'])==row['occurrences']; current=current.replace(row['old'],row['new'])
  assert current.encode()==after
  for row in reversed(replacements[label]):
   assert current.count(row['new'])==row['occurrences']; current=current.replace(row['new'],row['old'])
  assert current.encode()==before
  previous,actual=functions(before),functions(after); unchanged=sorted(n for n in previous if previous[n]==actual.get(n))
  assert unchanged==static[label]['unchanged_functions']
  anchor=b'    except BaseException as error:\n        result["first_exception"]' if label=='outer' else b'    except BaseException as error:\n        record["first_exception"]'
  tail=before[before.rindex(anchor):]; assert after.endswith(tail)
  assert pin(tail)==static[label]['complete_exception_and_finally_tail']
  assert pin(before)==static[label]['before'] and pin(after)==static[label]['after']
  checked[label]={'old':pin(before),'new':pin(after),'unchanged_functions':unchanged,'whole_forward_inverse_equal':True,'exception_finally_tail':pin(tail)}
 for name,expected in manifest['files'].items():read(H/name,expected)
 for name in ('HOST_INTERPRETER.json','observation_io.py'):assert read(H/name)==read(OLD/name)
 assert len(c['source_files'])==170 and len(old['source_files'])==165
 for relative,row in c['source_files'].items():read(Path(c['source_root'])/relative,row,row['mode'])
 assert all(c['source_files'][name]==row for name,row in old['source_files'].items())
 public=json.loads(read('/tmp/hia-private-header-inline-core-002/PUBLIC_SOURCE.json'))
 assert set(c['source_files'])-set(old['source_files'])=={r['path'] for r in public['new_files']}
 assert len(public['new_files'])==5
 for row in public['new_files']:
  actual=c['source_files'][row['path']]; assert (actual['git_blob'],actual['bytes'])==(row['git_blob'],row['bytes'])
 retained=[r for r in old['producer_files'] if r['group']!='generic_source_data']
 assert len(retained)==99 and c['producer_files'][:99]==retained
 assert sorted(c['producer_files'][99:],key=lambda r:r['path'])==sorted(c['source_data'].values(),key=lambda r:r['path'])
 assert len(c['producer_files'])==128 and len(c['source_data'])==29
 for row in c['producer_files']:read(row['path'],row,row['mode'])
 data={k:read(r['path'],r,r['mode']) for k,r in c['source_data'].items()}
 result,custody,peer=(json.loads(data[k]) for k in ('result','readback','peer'))
 assert result['passed'] and result['before']==result['after'] and len(result['before'])==171
 assert result['elapsed_ns']<180_000_000_000 and not result['forbidden_events'] and not result['unexpected_project_files']
 assert all(result[k]==0 for k in ('native_component_calls','vm_calls','external_assembler_calls'))
 assert [r['name'] for r in result['calls']]==['generate','check','hia-requests','hia-requests-check','core-requests','core-requests-check']
 assert result['tests']=={'new_test_methods':0,'complete_source_relation_checks':179,'failures':0,'skips':0}
 for row in result['calls']:
  assert row['returncode']==0
  for channel in ('stdout','stderr'):
   stream=data[row['name']+'.'+channel]; assert pin(stream)==row[channel]; assert channel!='stderr' or not stream
 for path,row in result['before'].items():
  read(path,row['pin']); assert all(files[path]['physical'][k]==v for k,v in row['physical'].items()),path
 assert custody['status']=='COMPLETE_ORIGINAL_CUSTODY_READBACK_PASS'
 assert custody['original_result']==pin(data['result']) and custody['archive']==pin(data['capsule'])
 assert custody['manifest']==pin(data['manifest']) and custody['members']==194
 members=json.loads(data['manifest'])
 with zipfile.ZipFile(io.BytesIO(data['capsule'])) as archive:
  assert len(archive.infolist())==len(members)==194 and len(set(archive.namelist()))==194
  assert set(archive.namelist())==set(members)
  for name in archive.namelist():
   b=archive.read(name); row=members[name]; assert pin(b)==(row['pin'] if 'pin' in row else {k:row[k] for k in ('bytes','git_blob','sha256')}),name
 assert peer['status']=='SOURCE_AND_COMPLETE_DATA_PEER_PASS'
 assert peer['original_result']==pin(data['result']) and peer['full_current']==pin(data['core'])
 assert peer['full_parent']==pin(data['parent_core']) and peer['complete_forward_and_inverse_byte_equal']
 assert peer['actual_source_commit']==c['source_candidate']
 assert [r['ordinary_operations'] for r in peer['modules']]==[4917,3807]
 assert [r['external_call_sites'] for r in peer['modules']]==[1017,0]
 assert c['expected_capacity']['retained_monolithic_input_instruction_limit']==8192
 for path,row in files.items():
  assert stamp(Path(path).stat(follow_symlinks=False))==row['physical'],path
  assert pin(Path(path).read_bytes())==row['pin'],path
 assert not (H/'attempt001').exists()
 fm=dump('FILES.json',files)
 review={'schema':'hepta.audit.root-inline-native-shell-peer.v1','status':'SOURCE_AND_FIXED_INPUT_PEER_PASS','source_commit':c['source_candidate'],'source_tree':c['source_tree'],'complete_files_read':len(files),'complete_bytes_read':sum(r['pin']['bytes'] for r in files.values()),'full_byte_and_physical_after_equal':True,'files_manifest':fm,'inputs':pin(raw),'shells':checked,'limits':c['limits'],'source_files':170,'retained_source_files':165,'added_source_files':5,'producer_files':128,'retained_producer_files':99,'actual_source_data_originals':29,'original_complete_input_rows':171,'actual_original_zip_members_full_read':194,'expected_capacity':c['expected_capacity'],'native_calls_executed_by_peer':0,'project_imports':0,'original_source_data_operations_repeated':0,'ordinary_native_build_may_proceed_once_under_existing_bounds':True,'installed_entry_execution_authorized_by_peer':False,'complete_8724_input_accepted_by_monolithic_compiler_claimed':False,'all_project_blockers_closed':False,'elapsed_ns':time.monotonic_ns()-start}
 dump('REVIEW.json',review); print(json.dumps(review,sort_keys=True))
if __name__=='__main__':main()
