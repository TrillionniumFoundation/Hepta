"""Independent stdlib source/retained-data review: no project import or native call."""
import ast,hashlib,json,re,stat,struct,time,traceback
from pathlib import Path
B=Path('/tmp/hia-private-header-core128-001');D=B/'ordinary-experiment-v2'
OUT=Path('/tmp/hia-platform-core128-ordinary-peer-001');OUT.mkdir(exist_ok=True)
seen={}
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def physical(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p,q=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1,str(p)
 b=p.read_bytes();assert physical(a)==physical(p.lstat()),str(p);v=pin(b)
 if q:
  assert all(v[k]==q[k] for k in v if k in q),str(p)
  if 'mode' in q:assert stat.S_IMODE(a.st_mode)==q['mode'],str(p)
 v['physical']=physical(a);assert str(p) not in seen or seen[str(p)]==v,str(p);seen[str(p)]=v;return b
def text(p):return read(p).decode()
def js(p):return json.loads(read(p))
def dump(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def patch(old,d,rev=False):
 src=old.splitlines(True);ls=d.splitlines(True);out=[];pos=0;i=0
 while i<len(ls) and not ls[i].startswith('@@ '):i+=1
 while i<len(ls):
  m=re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@',ls[i]);assert m
  start=int(m[2] if rev else m[1])-1;assert start>=pos;out+=src[pos:start];pos=start;i+=1
  while i<len(ls) and not ls[i].startswith('@@ '):
   x=ls[i];i+=1;s=x[0];assert s in ' +-'
   if rev:s={'+':'-','-':'+',' ':' '}[s]
   if s in ' -':assert src[pos]==x[1:],(pos,x);pos+=1
   if s in ' +':out.append(x[1:])
 return ''.join(out+src[pos:])
def functions(s,cls=False):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.ClassDef if cls else ast.FunctionDef)}
def constant(s,name):return next(ast.literal_eval(n.value) for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets))
R={'status':'FAIL','project_imports':0,'native_calls':0};start=time.monotonic_ns()
try:
 oldouter=text(B/'ordinary-original/observe_compiler.py');oldphase=text(B/'ordinary-original/component_phase.py')
 assert pin(oldouter.encode())['git_blob']=='d3919ce7ccdf2463e82a68b97fed725fd9b3f7bb'
 assert pin(oldphase.encode())['git_blob']=='eb3a0ea106e07af179f2a06233a546ce46d49bf3'
 oc=text(B/'normal-integration-v2/hepta/hia_private_header_core_compiler.py')
 nc=text(B/'ordinary-experiment-v1/source/hepta/hia_private_header_core_experiment.py')
 df=text(B/'ordinary-experiment-v1/CONSUMER.diff')
 assert patch(oc,df)==nc and patch(nc,df,True)==oc and functions(oc,True)==functions(nc,True)
 cases={};configs={};outers={};phases={}
 for name in ('original','candidate'):
  p=D/name;raw=read(p/'INPUTS.json');c=json.loads(raw);configs[name]=c
  outer=text(p/'observe_compiler.py');phase=text(p/'component_phase.py');outers[name]=outer;phases[name]=phase
  assert constant(outer,'INPUTS_PIN')==constant(phase,'INPUTS_PIN')==pin(raw)
  assert not (p/'attempt001').exists()
  for file,old,new in [('OBSERVER.diff',oldouter,outer),('PHASE.diff',oldphase,phase)]:
   d=text(p/file);assert patch(old,d)==new and patch(new,d,True)==old
  a,b=functions(oldouter),functions(outer)
  assert [n for n in a if a[n]==b[n]]==['bound','capture_host_interpreter','snapshot_frozen','group_exists','wait_group']
  assert b['run_stage'].replace('"reference", "reference_workspace"','"reference"')==a['run_stage']
  marker='    except BaseException as error:\n        result["first_exception"]'
  assert oldouter[oldouter.rindex(marker):]==outer[outer.rindex(marker):]
  a,b=functions(oldphase),functions(phase)
  assert a['save_observation']==b['save_observation'] and a['no_ambient_selection']==b['no_ambient_selection']
  marker='    finally:\n        if component is not None:'
  assert oldphase[oldphase.index(marker):]==phase[phase.index(marker):]
  obs=js(p/'OBSERVER_FILES.json');assert set(obs['files'])=={'INPUTS.json','DECLARED_INPUTS.json','prepare_local_inputs.py','observation_io.py','component_phase.py','observe_compiler.py','HOST_INTERPRETER.json'}
  for f,q in obs['files'].items():read(p/f,q)
  assert read(p/'observation_io.py')==read(B/'ordinary-original/observation_io.py')
  lim=c['limits'];assert lim=={'phase_seconds':{'prepare':60,'compile':30,'inspect':60},'term_seconds':3,'kill_seconds':3,'input_bytes':1<<20,'output_bytes':1<<20,'workspace_bytes':1<<20,'result_slot_bytes':16,'result_write_bytes':8,'output_fill':165,'result_fill':165,'expected_abi_status':0,'compiled_output_executions':0}
  assert c['new_native_component_calls']==1 and not c['installed_entry_requested'] and not c['normal_component_production_created'] and not c['normal_compiler_selection_consumed']
  src=Path(c['source_root']);assert len(c['source_files'])==157
  for f,q in c['source_files'].items():read(src/f,q)
  originals={f:read(Path(c['build_root'])/f,q) for f,q in c['build']['selected_files'].items()};assert len(originals)==15
  br=json.loads(read(c['build_readback_path'],c['build']['independent_readback']['pin']));build=json.loads(originals['RESULT.json'])
  assert br['component_result']==pin(originals['RESULT.json']) and br['image']==c['expected_build_image']
  assert br['complete_object_text_with_only_real_relocations_matches_final_image'] and not br['normal_component_production_or_cold_qualification_claimed']
  assert br['native_calls_run']==0 and br['project_imported'] is False
  assert build['success'] and build['completed_native_component_calls']==5 and build['target_executed'] is False
  actual=read(src/c['actual_input']['path'],c['actual_input']);prevsource=read(src/c['predecessor_input']['path'],c['predecessor_input'])
  prev=read(c['predecessor_compiler_path'],c['reference']['predecessor_expected'])
  ref=read(c['reference_path'],c['reference']['expected']);work=read(c['reference_workspace_path'],c['reference']['expected_workspace'])
  pr=json.loads(read(c['reference_readback_path'],c['reference']['prior_data_readback']['pin']))
  assert pr['passed'] and pr['complete_prefix_records']==147 and pr['new_product_calls']==0 and not pr['original_overall_cold_passed']
  assert pr['input_before']['source']['pin']==pin(prevsource)
  for label in ('B1.flat','B2.flat','B3.flat'):
   rows=[x for x in pr['publications'] if x['name']==label];assert len(rows)==1 and {k:rows[0][k] for k in ('bytes','sha256','git_blob')}==pin(prev)
  m={k:read(q['path'],q) for k,q in c['monolithic_originals'].items()};assert len(m)==10
  ph=json.loads(m['phase']);ow=json.loads(m['outer']);rv=json.loads(m['readback'])
  assert ow['phase_result']==rv['phase']==pin(m['phase']) and rv['outer']==pin(m['outer'])
  assert ph['status']==ow['status']=='ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS'
  assert not ph['whole_cold_qualified'] and not ph['default_enabled'] and ow['owner']['cleanup']['observed_echild']
  assert rv['native_calls_observed']==4 and rv['reader_product_calls']==0
  labels=['01-reference-original','02-reference-candidate','03-candidate-original','04-candidate-candidate'];i=0 if name=='original' else 1
  assert [x['label'] for x in ph['calls']]==labels
  call=json.loads(m['call_result']);sem=json.loads(m['call_semantics'])
  assert ph['calls'][i]=={**call,'compiler_semantics':sem} and call['label']==labels[i]
  assert call['returncode']==0 and not call['timed_out'] and call['root_reaped']
  assert call['timeout_seconds']==20 and call['term_seconds']==call['kill_seconds']==3
  assert all(call[s]==pin(m[s]) for s in ('stdin','stdout','stderr'))
  assert m['stdin']==b'HIAOBS02'+struct.pack('<6Q',len(prev),len(actual),1<<20,1<<20,0,(1<<64)-1)+prev+actual
  reply=m['stdout'];off=24+len(actual);ret,elapsed=struct.unpack_from('<QQ',reply,8)
  assert reply[:8]==b'HIAOBR02' and len(reply)==off+(2<<20) and ret==len(ref) and reply[24:off]==actual
  assert reply[off:off+(1<<20)]==m['output']==ref+b'\xa5'*((1<<20)-len(ref))
  assert reply[off+(1<<20):]==m['workspace']==work and len(work)==1<<20 and m['stderr']==b''
  assert sem['compiler']==pin(prev) and sem['source']==pin(actual) and sem['produced_image']==pin(ref)
  assert sem['full_workspace']==pin(work) and sem['native_elapsed_ns']==elapsed and sem['workspace_fill']==0
  host=js(p/'HOST_INTERPRETER.json');read(host['path'],host['pin']);assert seen[host['path']]['physical']==host['physical']
  cases[name]={'observer':pin(outer.encode()),'phase':pin(phase.encode()),'inputs':pin(raw),'actual_input':pin(actual),'reference':pin(ref),'workspace':pin(work),'selected_reference_call':labels[i],'source_files':157,'limits':lim,'attempt_existed':False}
 assert [k for k in configs['original'] if configs['original'][k]!=configs['candidate'][k]]==['actual_input','case','monolithic_originals','reference','reference_path','reference_workspace_path']
 normalize=lambda s:re.sub(r'^INPUTS_PIN = .+$','INPUTS_PIN = FIXED',s,flags=re.M)
 assert normalize(outers['original']).replace('/ordinary-experiment-v2/original/','/ordinary-experiment-v2/candidate/')==normalize(outers['candidate'])
 assert normalize(phases['original'])==normalize(phases['candidate'])
 for p,q in seen.items():assert physical(Path(p).lstat())==q['physical'],p
 R.update(status='SOURCE_AND_RETAINED_INPUT_REVIEW_GO',cases=cases,read_files=len(seen),read_bytes=sum(q['bytes'] for q in seen.values()),all_physical_unchanged=True,three_native_classes_exact=True,normal_selector_changed=False,whole_cold_or_installation_qualified=False,emitted_output_execution_requested=False,scope='Only independent source and retained-data review. Two positive compiler calls have not been started by this reader.')
except BaseException:R['exception']=traceback.format_exc()
finally:
 R['wall_ns']=time.monotonic_ns()-start;R['reader']=pin(Path(__file__).read_bytes());dump(OUT/'INPUTS_READ.json',seen);R['full_inputs']=pin((OUT/'INPUTS_READ.json').read_bytes());dump(OUT/'REVIEW.json',R);print(json.dumps(R))
raise SystemExit(0 if R['status']=='SOURCE_AND_RETAINED_INPUT_REVIEW_GO' else 1)
