"""Independent standard-library full readback of the two actual complete-HIA syntax calls."""
from pathlib import Path
import hashlib,json,os,stat,struct,time
HERE=Path('/tmp/hia-native-budgeted-projection-001');BUILD=HERE/'whole-hia-syntax-v1';ACTUAL=BUILD/'attempt001';OUT=Path('/tmp/hia-root-active-38b4/whole-hia-syntax-original-peer-v1/results')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def stamp(x):return [x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_uid,x.st_gid,x.st_size,x.st_mtime_ns,x.st_ctime_ns]
def read(p):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not p.is_symlink()
 parents={}
 for parent in p.parents:
  q=parent.lstat();assert stat.S_ISDIR(q.st_mode);parents[str(parent)]=[q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid]
 b=p.read_bytes();z=p.lstat();assert stamp(a)==stamp(z)
 return b,{**pin(b),'mode':stat.S_IMODE(z.st_mode),'physical':stamp(z),'parents':parents}
def load(p):return json.loads(read(p)[0])
def main():
 start=time.monotonic_ns();os.umask(0o077);OUT.mkdir(mode=0o700)
 config=load(BUILD/'INPUTS.json');outer_raw,_=read(ACTUAL/'RESULT.json');outer=json.loads(outer_raw)
 phase_raw,_=read(ACTUAL/'phase/RESULT.json');phase=json.loads(phase_raw);owner=load(ACTUAL/'owner.json')
 assert outer['status']==phase['status']=='WHOLE_HIA_NATIVE_SYNTAX_PASS'
 assert outer['phase_result']==pin(phase_raw) and len(phase['calls'])==2
 derived_owner=dict(outer['owner'])
 assert derived_owner.pop('receipt_sha256')==pin((ACTUAL/'owner.json').read_bytes())['sha256']
 assert derived_owner.pop('supervisor_returncode')==0
 assert derived_owner==owner and owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0
 assert owner['qualification_seconds']==180 and owner['cleanup_seconds']==3 and not owner['timed_out']
 assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['cleanup']['errors']
 assert owner['implementation_sha256']==pin((BUILD/'process_owner.py').read_bytes())['sha256']
 assert outer['complete_input_bytes_and_physical_identity_unchanged'] and phase['complete_input_bytes_and_physical_identity_unchanged']
 assert outer['inputs_before']==outer['inputs_after'] and phase['inputs_before']==phase['inputs_after']
 assert not outer['inputs_before']['errors'] and not phase['inputs_before']['errors']
 current={}
 for expected in (outer['inputs_before']['files'],phase['inputs_before']['files']):
  for path,record in expected.items():
   if path not in current:current[path]=read(path)[1]
   assert current[path]==record,path
 for n,row in config['inputs'].items():
  b,_=read(row['path']);assert pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')}
 for n,row in config['sources'].items():assert pin((BUILD/n).read_bytes())==row
 streams=[]
 for i,row in enumerate(phase['calls']):
  assert row['label']==('01-inline8724-core','02-capacity8262-core')[i]
  assert row['timeout_seconds']==30 and row['term_seconds']==row['kill_seconds']==3
  assert row['returncode']==0 and not row['timed_out'] and row['root_reaped']
  assert not row['group_present_after_wait'] and not row['group_present_after_cleanup'] and not row['observation_error']
  assert row['image_unchanged'] and row['image_before']==row['image_after']==read(row['image_path'])[1]
  folder=ACTUAL/'phase/calls'/row['label'];assert load(folder/'RESULT.json')==row
  parts={}
  for name in ('stdin','stdout','stderr'):
   b,observed=read(folder/(name+'.bin'));assert pin(b)==row[name] and observed==row[name+'_observed'];parts[name]=b
  assert parts['stderr']==b'';streams.append(parts)
 assert config['case_order']==['inline8724','capacity8262']
 for i,name in enumerate(config['case_order']):
  case=config['cases'][name]
  hia=read(config['inputs']['source:'+case['source_path']]['path'])[0]
  core=read(config['inputs']['source:'+case['core_path']]['path'])[0]
  assert streams[i]['stdin']==hia and streams[i]['stdout']==core
  assert read(ACTUAL/'phase'/(name+'.core.json'))[0]==core
  assert phase['calls'][i]['argv']==[config['inputs']['assembly']['path'],'--agent-compact']
  doc=json.loads(core);ops=sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])
  assert doc['schema']=='hepta.hia.program.v9' and ops==case['ordinary_operations'] and len(doc['functions'])==case['functions']
  assert phase['products'][name]=={'hia':pin(hia),'core':pin(core),'functions':len(doc['functions']),'ordinary_operations':ops,'full_core_bytes_equal_reference':True}
 assert phase['actual_complete_hia_text_to_core'] and phase['hosted_whole_core_admission_retained']
 assert not phase['emitted_core_executed'] and not phase['whole_cold_qualified'] and not phase['normal_component_production']
 assert not phase['seed_cli_profile_assumed_from_host'] and not phase['whole_hia_closure_claimed']
 originals={}
 for p in sorted(ACTUAL.rglob('*')):
  if p.is_file():originals[p.relative_to(ACTUAL).as_posix()]=read(p)[1]
 inventory={'actual_original_files':originals,'frozen_inputs_current':current}
 (OUT/'FILES.json').write_text(json.dumps(inventory,indent=2,sort_keys=True)+'\n')
 result={'schema':'hepta.whole-hia.native-syntax-root-original-readback.v1','passed':True,'source_head':config['source_head'],
  'source_tree':config['source_tree'],'original_calls':2,'calls_repeated':0,'project_imports':0,'native_calls':0,
  'complete_input_inventory_and_physical_identity_equal':True,'complete_two_stdin_stdout_stderr_and_receipts_equal':True,
  'original_owner180_cleanup3_complete_ECHILD':True,'all_per_call30_term3_kill3':True,
  'whole_hia_text_to_core_full_bytes_equal':True,'emitted_core_executed':False,'hosted_whole_core_admission_retained':True,
  'normal_component_production':False,'whole_cold_qualified':False,'original_member_count':len(originals),
  'original_expanded_bytes':sum(r['bytes'] for r in originals.values()),'frozen_input_count':len(current),
  'phase_result':pin(phase_raw),'outer_result':pin(outer_raw),'products':phase['products'],
  'original_phase_wall_ns':phase['wall_ns'],'original_outer_wall_ns':outer['wall_ns'],'elapsed_ns':time.monotonic_ns()-start}
 (OUT/'READBACK.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
