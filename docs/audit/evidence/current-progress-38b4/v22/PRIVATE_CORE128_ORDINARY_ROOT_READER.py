"""Root reads two original compiler calls without loading or calling target code."""
from pathlib import Path
import hashlib,io,json,stat,struct,zipfile
P=Path(__file__).resolve().parent.parent
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def decode(b):
 def unique(pairs):
  d={}
  for k,v in pairs:
   assert k not in d;d[k]=v
  return d
 return json.loads(b,object_pairs_hook=unique)
raw=(P/'ordinary-custody-v1/ORIGINALS.zip').read_bytes()
assert len(raw)==5730254 and pin(raw)['sha256']=='d6c822291c535a1110f7a61cb3054363143f00bf17dd36c2995e90bd8b4b0029'
z=zipfile.ZipFile(io.BytesIO(raw));manifest=decode((P/'ordinary-custody-v1/MANIFEST.json').read_bytes());expected={x['path']:x for x in manifest['members']}
data={};members={}
for i in z.infolist():
 assert not i.is_dir() and i.filename not in data
 b=z.read(i);assert pin(b)==expected[i.filename]['pin'] and i.external_attr>>16==int(expected[i.filename]['mode'],8)
 data[i.filename]=b;members[i.filename]=dict(pin(b),crc32=i.CRC,mode=i.external_attr>>16)
assert set(data)==set(expected) and len(data)==346 and sum(len(b) for b in data.values())==39387276
frozen_index=decode(data['FROZEN_INPUTS.json']);assert len(frozen_index)==52
for original,row in frozen_index.items():
 b=data[row['member']];assert all(pin(b)[k]==row['record'][k] for k in ('bytes','sha256','git_blob'))
def original_bytes(path):return data[frozen_index[path]['member']]
cases={}
for name in ('original','candidate'):
 prefix=name+'/attempt001/';raw_members={n[len(prefix):]:b for n,b in data.items() if n.startswith(prefix)}
 assert len(raw_members)==53
 def d(n):return decode(raw_members[n])
 r=d('RESULT.json');cfg=decode(data[name+'/observer/INPUTS.json'])
 assert r['success'] and r['status']=='FINITE_EXPERIMENTAL_COMPILATION_OBSERVED'
 assert r['completed_native_component_calls']==1 and r['target_executed'] and not r['emitted_output_executed']
 assert not r['whole_compiler_qualified'] and not r['finally_errors'] and not r['complete_output_read_errors']
 assert r['inputs_pin']==pin(data[name+'/observer/INPUTS.json'])
 source=d('SOURCE_INITIAL.json');frozen=d('FROZEN_INITIAL.json')
 assert source==d('SOURCE_FINAL.json') and frozen==d('FROZEN_FINAL.json')
 assert len(source['files'])==157 and len(frozen['files'])==(37 if name=='original' else 38)
 assert not source['errors'] and not frozen['errors']
 for n,row in source['files'].items():assert all(pin(data['source/'+n])[k]==row[k] for k in ('bytes','sha256','git_blob'))
 for path,row in frozen['files'].items():
  if path in frozen_index:assert frozen_index[path]['record']==row
  else:assert path==cfg['host_interpreter_path']
 for i,phase in enumerate(('prepare','compile','inspect')):
  pre=str(i).zfill(2)+'-'+phase+'/';process=d(pre+'PROCESS.json');child=d(pre+'CHILD_RESULT.json')
  assert process==r['phases'][i] and process['phase']==phase and process['success'] and child['success']
  assert process['returncode']==0 and not process['timed_out']
  assert process['budget_seconds']==(30 if phase=='compile' else 60) and process['term_seconds']==process['kill_seconds']==3
  assert process['root_reaped'] and process['group_absent_after_cleanup'] and process['echild_after_reap']
  assert not process['finally_errors'] and not process['output_read_errors']
  assert child['native_component_calls']==(1 if phase=='compile' else 0) and not child['emitted_output_executed']
  assert child['target_executed']==(phase=='compile') and not child['installed_entry_executed']
  if phase=='compile':
   assert child['mapping_closed'] and child['selected_files_preserved'] and child['compiler_image']==cfg['expected_build_image']
  for n in ('stdout','stderr','SPEC.json','CHILD_RESULT.json'):
   assert all(pin(raw_members[pre+n])[k]==process[n][k] for k in ('bytes','sha256','git_blob'))
  assert d(pre+'SOURCE_BEFORE.json')==d(pre+'SOURCE_AFTER.json')==source
  assert d(pre+'FROZEN_BEFORE.json')==d(pre+'FROZEN_AFTER.json')==frozen
  assert d(pre+'INPUTS_BEFORE.json')==d(pre+'INPUTS_AFTER.json')
 source_bytes=data['source/'+cfg['actual_input']['path']]
 assert pin(source_bytes)=={k:cfg['actual_input'][k] for k in ('bytes','sha256','git_blob')}
 assert raw_members['01-compile/source.before.bin']==raw_members['01-compile/source.after.bin']==source_bytes
 output=original_bytes(cfg['reference_path']);workspace=original_bytes(cfg['reference_workspace_path'])
 assert pin(output)==cfg['reference']['expected'] and pin(workspace)==cfg['reference']['expected_workspace']
 assert len(output)==(650214 if name=='original' else 650370) and len(workspace)==1<<20
 assert pin(output)['git_blob']==('0dcf581f59c1592397b4a65130163b74bffdebd9' if name=='original' else '684cc0edc8e49f089ae9ba5920acf78a2a206fe2')
 assert raw_members['01-compile/compiled.bin']==output
 assert raw_members['01-compile/output.bin']==output+b'\xa5'*((1<<20)-len(output))
 assert raw_members['01-compile/workspace.bin']==workspace
 assert raw_members['01-compile/result.bin']==struct.pack('<Q',len(output))+b'\xa5'*8
 slots=raw_members['01-compile/slots.before.bin'];assert slots==raw_members['01-compile/slots.after.bin'] and len(slots)==48
 words=struct.unpack('<6Q',slots);assert words[1::2]==(len(source_bytes),1<<20,1<<20)
 ranges=[(words[i],words[i]+words[i+1]) for i in (0,2,4)]
 assert all(0<a<b<1<<64 for a,b in ranges)
 assert all(max(a[0],b[0])>=min(a[1],b[1]) for i,a in enumerate(ranges) for b in ranges[i+1:])
 selected=d('00-prepare/compiler.manifest.json')
 assert selected['schema']=='hepta.hia.audit-private-header-core-compiler-selection.v1' and selected['experimental_build_only']
 assert not selected['normal_component_production_created'] and not selected['cold_qualification_inherited']
 assert selected['image']==cfg['expected_build_image'] and selected['image']['git_blob']=='1b3af582ff3ebbfb83db968aae596f0cf7d540e1'
 peer=decode(data[name+'/ACTUAL_READBACK.json'])
 assert peer['status']=='ALL_ORIGINAL_DATA_PASS' and set(peer['members'])==set(raw_members)
 assert all(all(pin(b)[k]==peer['members'][n][k] for k in ('bytes','sha256','git_blob')) for n,b in raw_members.items())
 cases[name]=dict(input=pin(source_bytes),output=pin(output),workspace=pin(workspace),compiler_image=selected['image'],original_result=pin(raw_members['RESULT.json']),original_wall_ns=r['wall_ns'],original_native_calls=1,original_phases=3,original_member_count=53,original_member_bytes=sum(len(b) for b in raw_members.values()),source_files=157,frozen_files=len(frozen['files']),complete_output_tail_and_workspace_equal_reference=True,original_limits_seconds=[60,30,60],cleanup_grace_seconds=[3,3],echild=True,emitted_output_executed=False)
report=dict(schema='hepta.root.core128-ordinary-original-peer.v1',status='ROOT_COMPLETE_DATA_READBACK_PASS',archive=pin(raw),member_count=346,expanded_bytes=39387276,members=members,cases=cases,actual_calls=2,actual_phases=6,full_source_files=157,owned_frozen_files=52,configured_interpreter_declaration_only=1,whole_compiler_refinement_proved=False,normal_component_production_created=False,whole_cold_qualified=False,new_product_calls=0,project_imports=0,reader=pin(Path(__file__).read_bytes()))
(P/'ordinary-readback-v1/ROOT_ORDINARY_READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='members'}))
