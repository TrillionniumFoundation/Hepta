"""Read complete preserved compiler-build bytes, without loading generated code."""
from pathlib import Path
import hashlib,io,json,re,stat,struct,zipfile
ROOT=Path(__file__).resolve().parent.parent
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def decode(b):
 def unique(pairs):
  d={}
  for k,v in pairs:
   assert k not in d;d[k]=v
  return d
 return json.loads(b,object_pairs_hook=unique)
raw=(ROOT/'native-custody/ORIGINALS.zip').read_bytes();assert len(raw)==7940914 and pin(raw)['git_blob']=='fbf12689717e9c90b73bfea88bd236814eb0c945'
z=zipfile.ZipFile(io.BytesIO(raw));manifest=decode((ROOT/'native-custody/MANIFEST.json').read_bytes())
expected={x['path']:x for x in manifest['members']};data={};members={}
for i in z.infolist():
 assert not i.is_dir() and i.filename not in data
 b=z.read(i);assert pin(b)==expected[i.filename]['pin'] and i.external_attr>>16==int(expected[i.filename]['mode'],8)
 data[i.filename]=b;members[i.filename]=dict(pin(b),crc32=i.CRC,mode=i.external_attr>>16)
assert set(data)==set(expected) and len(data)==443 and sum(len(b) for b in data.values())==58954519
def doc(n):return decode(data[n])
r=doc('attempt001/RESULT.json');initial=doc('attempt001/SOURCE_INITIAL.json');frozen=doc('attempt001/FROZEN_INITIAL.json')
assert r['success'] and r['completed_native_component_calls']==5 and not r['finally_errors']
assert r['source_unchanged'] and r['frozen_inputs_unchanged']
assert not r['target_executed'] and not r['installed_entry_executed'] and not r['normal_component_production_created']
assert initial==doc('attempt001/SOURCE_FINAL.json') and frozen==doc('attempt001/FROZEN_FINAL.json')
assert len(initial['files'])==155 and len(frozen['files'])==120 and not initial['errors'] and not frozen['errors']
for n,row in initial['files'].items():
 assert all(pin(data['source/'+n])[k]==row[k] for k in ('bytes','sha256','git_blob'))
 assert stat.S_IMODE(members['source/'+n]['mode'])==row['mode']
owned=doc('FROZEN_INPUTS.json');excluded=doc('CONFIGURED_RUNTIME_EXCLUSION.json')
assert len(owned)==119 and len(excluded)==1
assert {x['original_path'] for x in owned+excluded}==set(frozen['files'])
for row in owned:
 name=row['original_path'];original=frozen['files'][name]
 assert all(original[k]==row[k] for k in ('bytes','sha256','git_blob','mode','physical','parents'))
 assert all(pin(data[row['archive_path']])[k]==row[k] for k in ('bytes','sha256','git_blob'))
 assert stat.S_IMODE(members[row['archive_path']]['mode'])==row['mode']
phases=['prepare','frontend0','frontend1','object0','object1','link','inspect'];calls=[]
assert [x['phase'] for x in r['phases']]==phases
for i,name in enumerate(phases):
 prefix='attempt001/'+str(i).zfill(2)+'-'+name+'/'
 p=doc(prefix+'PROCESS.json');c=doc(prefix+'CHILD_RESULT.json')
 assert p==r['phases'][i] and p['success'] and c['success']
 assert p['returncode']==0 and not p['timed_out'] and not p['finally_errors']
 assert p['budget_seconds']==(60 if name in ('prepare','inspect') else 30) and p['term_seconds']==p['kill_seconds']==3
 assert p['root_reaped'] and p['group_absent_after_cleanup'] and p['echild_after_reap'] and not p['group_present_after_wait']
 assert c['native_component_calls']==(0 if name in ('prepare','inspect') else 1)
 assert not c['target_executed'] and not c['installed_entry_executed']
 for n in ('stdout','stderr','SPEC.json','CHILD_RESULT.json'):
  assert all(pin(data[prefix+n])[k]==p[n][k] for k in ('bytes','sha256','git_blob'))
 assert doc(prefix+'SOURCE_BEFORE.json')==doc(prefix+'SOURCE_AFTER.json')==initial
 assert doc(prefix+'FROZEN_BEFORE.json')==doc(prefix+'FROZEN_AFTER.json')==frozen
 assert doc(prefix+'INPUTS_BEFORE.json')==doc(prefix+'INPUTS_AFTER.json')
 for n,row in doc(prefix+'OUTPUTS.json')['files'].items():
  assert all(pin(data[prefix+n])[k]==row[k] for k in ('bytes','sha256','git_blob'))
 calls.append(dict(phase=name,returncode=0,budget_seconds=p['budget_seconds'],native_calls=c['native_component_calls'],process=pin(data[prefix+'PROCESS.json'])))
objects=[data['attempt001/'+str(i+3).zfill(2)+'-object'+str(i)+'/output.bin'] for i in range(2)]
image=data['attempt001/06-inspect/linked-image.elf'];descriptor=data['attempt001/06-inspect/descriptor.bin']
assert image+descriptor==data['attempt001/05-link/output.bin'] and len(image)==720896 and len(descriptor)==256
assert pin(image)['git_blob']=='1b3af582ff3ebbfb83db968aae596f0cf7d540e1'
words=struct.unpack('<32Q',descriptor);assert words[2]==len(image)
decoded=[]
for obj in objects:
 assert obj[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HHI',obj,16)==(1,62,1)
 at=struct.unpack_from('<Q',obj,40)[0];assert struct.unpack_from('<3H',obj,58)==(64,7,4)
 sections=[struct.unpack_from('<IIQQQQIIQQ',obj,at+i*64) for i in range(7)]
 for s in sections:assert s[4]+s[5]<=len(obj)
 text,sym,names,rela=[sections[i] for i in (1,2,3,6)]
 assert text[4]==64 and sym[9]==24 and rela[9]==24
 syms=[]
 for k in range(sym[4],sym[4]+sym[5],24):
  f=struct.unpack_from('<IBBHQQ',obj,k);p=names[4]+f[0];end=obj.index(b'\0',p,names[4]+names[5])
  syms.append((obj[p:end].decode('ascii'),f))
 rel=[struct.unpack_from('<QQq',obj,k) for k in range(rela[4],rela[4]+rela[5],24)]
 decoded.append((obj[text[4]:text[4]+text[5]],syms,rel))
bases=[];cursor=256;definitions={}
for text,syms,rel in decoded:
 cursor=(cursor+15)&~15;bases.append(cursor)
 for name,f in syms:
  if f[1]==18 and f[3]==1:
   assert name not in definitions;definitions[name]=cursor+f[4]
 cursor+=len(text)
assert cursor==words[7]
relocations=[]
for i,(text,syms,rel) in enumerate(decoded):
 amended=bytearray(text)
 for position,info,addend in rel:
  assert info&0xffffffff==4 and addend==-4 and position+4<=len(text)
  name,f=syms[info>>32];assert f[3]==0
  field=bases[i]+position;target=definitions[name];value=target-field-4
  assert -(1<<31)<=value<(1<<31);amended[position:position+4]=struct.pack('<i',value)
  relocations.append(dict(object=i,offset=position,linked_field=field,target=target,rel32=value,symbol=name))
 assert image[bases[i]:bases[i]+len(text)]==amended
peer=doc('support/native-readback-v1/READBACK.json')
assert peer['status']=='COMPLETE_ORIGINAL_DATA_READBACK_PASS' and peer['relocations']==relocations
assert len(relocations)==1116 and len({x['symbol'] for x in relocations})==53
core=doc('attempt001/00-prepare/projection/complete-private-header.core.json');request=doc('attempt001/00-prepare/requests.json')
functions={f['name']:f for f in core['functions']};seen=set()
for req in request['module_requests']:
 for f in req['json_input']['core']['functions']:
  assert f['name'] not in seen and f==functions[f['name']];seen.add(f['name'])
assert len(seen)==128 and seen==set(functions)
helper=doc('support/native-readback-v1/F127_CODE_RELATION.json');f127=data['support/native-readback-v1/F127.text.bin']
assert len(f127)==227 and pin(f127)==helper['text']
at=helper['linked_image_offset'];assert image[at:at+len(f127)]==f127
assert helper['incoming_external_relocations']==[r for r in relocations if r['symbol']==helper['symbol']]
assert len(helper['incoming_external_relocations'])==99 and not helper['all_object_relocations_inside_function']
assert pin((ROOT/'native-custody/ORIGINALS.zip').read_bytes())==pin(raw)
out=dict(schema='hepta.root.private-core128-native-original-data-peer.v1',status='ROOT_COMPLETE_DATA_READBACK_PASS',archive=pin(raw),member_count=443,expanded_bytes=58954519,members=members,source_files=155,owned_frozen_files=119,configured_interpreter_declaration_only=1,configured_interpreter_bytes_not_in_archive=True,all_phase_source_frozen_maps_equal=True,phases=calls,actual_native_calls=5,actual_phases=7,original_wall_ns=r['wall_ns'],all128_actual_module_functions_equal_full_core=True,all1116_relocations_reconstructed=True,complete_relocated_object_texts_equal_image=True,relocation_import_symbols=53,final_image=pin(image),private_helper=pin(f127),private_helper_incoming_calls=99,original_final_image_executed=False,normal_component_production_created=False,whole_cold_qualified=False,safecore_current_public_abi_profile_eligible=False,new_product_calls=0,project_imports=0,reader=pin(Path(__file__).read_bytes()),reviewed_original_reader=pin(data['support/native-readback-v1/read_originals.py']))
(ROOT/'native-readback-v1/ROOT_CAPSULE_READBACK.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ('members','phases')}))
