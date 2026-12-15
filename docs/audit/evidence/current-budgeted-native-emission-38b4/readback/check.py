"""Read retained observations only; do not execute native outputs or rerun tests."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).resolve().parents[1]
ROOT=Path(__file__).resolve().parent
DIRS=['current-budgeted-native-emission-001','current-budgeted-native-div-emission-001','current-budgeted-native-div-emission-002']
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def take(path):
 raw=path.read_bytes();return raw,pin(raw)
results=[];stream_count=0;calls=[]
for name in DIRS:
 path=BASE/name;raw,rpin=take(path/'RESULT.json');result=json.loads(raw)
 for call in result['calls']:
  for suffix,key in [('stdin','input'),('stdout','stdout'),('stderr','stderr')]:
   _,actual=take(path/'calls'/(call['label']+'.'+suffix+'.bin'))
   assert actual==call[key],(name,call['label'],key)
   stream_count+=1
  assert call['root_reaped'] is True and call['group_present_after_cleanup'] is False and call['timed_out'] is False
  assert call['historical_descendant_inventory_complete'] is False
  assert call['cleanup_grace_seconds']==[3,3]
  assert call['timeout_seconds']==(60 if name==DIRS[0] else 30)
  assert call['stderr']['bytes']==0
  calls.append(dict(observation=name,label=call['label'],returncode=call['returncode'],wall_ns=call['wall_ns']))
 for image,item in result['images'].items():
  _,actual=take(path/'images'/image)
  assert actual==item['pin'],(name,image)
 results.append(dict(directory=name,result=rpin,status=result['status'],error=result.get('error'),wall_ns=result['wall_ns'],call_count=len(result['calls'])))
a,b,c=[json.loads((BASE/d/'RESULT.json').read_bytes()) for d in DIRS]
assert a['status']=='FAIL' and len(a['calls'])==9
assert [x['returncode'] for x in a['calls']]==[0]*8+[2]
assert b['status']=='FAIL' and b['error']=='AssertionError: ' and len(b['calls'])==1 and b['calls'][0]['returncode']==0
assert c['status']=='NATIVE_DIV_LINKER_EMISSION_PASS' and len(c['calls'])==4 and all(x['returncode']==0 for x in c['calls'])
assert c['inputs_before']==c['inputs_after'] and c['complete_input_bytes_and_physical_identity_unchanged'] is True
assert c['profile_flags']==dict(div=True,bulk=False,word=False,endian=False)
assert c['seed_assembly_reexecuted'] is False and c['linker_assembly_and_projection_reexecuted'] is False and c['front_and_object_reexecuted'] is False
assert c['retained_core_original_result']==pin((BASE/DIRS[1]/'RESULT.json').read_bytes())
seed_core=(BASE/DIRS[1]/'calls/seed-div-core.stdout.bin').read_bytes()
assert c['retained_actual_seed_core']==pin(seed_core)
seed=(BASE/'platform-38b4/current-budgeted-object-003/linker-profile-diagnosis/seed_div_backend.hepta').read_bytes()
assert seed.splitlines()[0].split()[1].decode()==json.loads(seed_core)['schema']=='hepta.hia.program.v9'
assert (BASE/DIRS[2]/'calls/seed-div-project.stdin.bin').read_bytes()==b'['+seed_core+b',"f0",1]'
assert (BASE/DIRS[2]/'calls/linker-flat-div.stdin.bin').read_bytes()==(BASE/DIRS[0]/'calls/linker-flat.stdin.bin').read_bytes()
div_image=(BASE/DIRS[2]/'images/div').read_bytes()
assert pin(div_image)==c['constructed_div_image']==pin((BASE/DIRS[2]/'calls/seed-div-transport.stdout.bin').read_bytes())
flat=(BASE/DIRS[2]/'calls/seed-div-flat-v1.stdout.bin').read_bytes()
assert div_image.startswith(b'\x7fELF') and div_image.endswith(flat)
programs=[]
for stem in ['frontend','object','linker']:
 source=(BASE/DIRS[0]/'calls'/(stem+'-core.stdin.bin')).read_bytes()
 core=(BASE/DIRS[0]/'calls'/(stem+'-core.stdout.bin')).read_bytes()
 canonical=(BASE/'platform-38b4/current-budgeted-object-003/capture-attempt001'/('canonical_'+stem+'.json')).read_bytes()
 assert core==canonical
 assert (BASE/DIRS[0]/'calls'/(stem+'-project.stdin.bin')).read_bytes()==b'['+core+b',"f0",1]'
 wire=(BASE/DIRS[0]/'calls'/(stem+'-project.stdout.bin')).read_bytes()
 assert wire.startswith(b'HIAERW02') and (BASE/DIRS[0]/'calls'/(stem+'-flat.stdin.bin')).read_bytes()==wire
 output=(BASE/DIRS[2]/'calls/linker-flat-div.stdout.bin').read_bytes() if stem=='linker' else (BASE/DIRS[0]/'calls'/(stem+'-flat.stdout.bin')).read_bytes()
 assert output and len(output)<1<<20
 programs.append(dict(module=stem,source=pin(source),core=pin(core),canonical_byte_equal=True,projected=pin(wire),native_flat=pin(output)))
def functions(path):
 txt=path.read_text();tree=ast.parse(txt)
 return {n.name:ast.get_source_segment(txt,n) for n in tree.body if isinstance(n,ast.FunctionDef)}
bf=functions(BASE/DIRS[1]/'observe.py');cf=functions(BASE/DIRS[2]/'observe.py')
for n in ('pin','save','stamp','present','run'):assert bf[n]==cf[n],n
review=dict(schema='hepta.current-budgeted-native-emission-original-readback.v1',status='EMISSION_PASS_WITH_PRIOR_FAILURES_PRESERVED',source_candidate='3dafdf1b1fbe8839121d961bf23e2c81563598a1',observations=results,actual_call_count=len(calls),full_streams_read=stream_count,calls=calls,programs=programs,constructed_div_compiler=pin(div_image),whole_helpers_byte_identical=True,old_observation_one_issue='A bulk-word compiler was selected for a source that requires the declared div profile. The actual linker call returned 2; its internal rejecting machine branch is not localized by empty stderr.',old_observation_two_issue='The observer asserted v8 after successful assembly of a source declaring v9. The compiler returned 0; this is an observer assertion failure.',successful_steps_not_reexecuted=True,final_module_outputs_executed=False,installed_entry_fixture=False,whole_core_selfhost_qualified=False,performance_claimed=False,historical_descendant_inventory_complete=False)
(ROOT/'READBACK.json').write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps(dict(status=review['status'],actual_calls=len(calls),streams=stream_count,outputs={p['module']:p['native_flat']['bytes'] for p in programs})))
