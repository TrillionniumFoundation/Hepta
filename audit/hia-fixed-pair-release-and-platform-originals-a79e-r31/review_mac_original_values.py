#!/usr/bin/env python3
"""Independently read original Mac cases and objects; never execute native code."""
import hashlib,json,re,struct,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
FILES=ROOT/'mac-observer-originals'
ARCHIVE=Path(sys.argv[1]) if len(sys.argv)==2 else Path('/tmp/hia-b931-db57-mac-readiness-a79e-r1/artifacts/subjects.zip')
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def macho_text(raw,name):
 header=struct.unpack_from('<IIIIIIII',raw)
 assert header[0]==0xfeedfacf and header[1]==0x100000c and header[3]==1
 cursor=32;sections=[];symtab=None
 for _ in range(header[4]):
  command,size=struct.unpack_from('<II',raw,cursor)
  assert size>=8 and cursor+size<=32+header[5]<=len(raw)
  if command==0x19:
   nsects=struct.unpack_from('<I',raw,cursor+64)[0];assert size==72+80*nsects
   sections.extend(struct.unpack_from('<16s16sQQIIIIIIII',raw,cursor+72+80*i) for i in range(nsects))
  if command==2:
   assert size==24 and symtab is None
   symtab=struct.unpack_from('<IIII',raw,cursor+8)
  cursor+=size
 assert cursor==32+header[5] and symtab is not None
 selected=[(i+1,s) for i,s in enumerate(sections) if s[0].rstrip(b'\0')==b'__text' and s[1].rstrip(b'\0')==b'__TEXT']
 assert len(selected)==1
 section_index,section=selected[0];address,length,offset=section[2:5]
 assert section[7]==0 and offset>=cursor and offset+length<=len(raw)
 symoff,nsyms,stroff,strsize=symtab
 assert symoff+16*nsyms<=len(raw) and stroff+strsize<=len(raw)
 symbols=[]
 for i in range(nsyms):
  strx,kind,sect,desc,value=struct.unpack_from('<IBBHQ',raw,symoff+16*i);assert strx<strsize
  end=raw.index(b'\0',stroff+strx,stroff+strsize);symbol=raw[stroff+strx:end].decode('ascii')
  assert kind&0xe!=0,('undefined',symbol)
  if symbol=='_'+name:symbols.append((kind,sect,desc,value))
 assert len(symbols)==1 and symbols[0][0]&0xf==0xf
 assert symbols[0][1]==section_index and symbols[0][3]==address
 return raw[offset:offset+length]
def oracle(core,arguments):
 assert core['schema']=='hepta.hia.program.v8' and len(core['functions'])==1
 f=core['functions'][0];assert f['effects']==[] and len(f['blocks'])==1 and len(f['returns'])==1
 block=f['blocks'][0];assert block['id']==f['entry'] and block['params']==f['params'] and len(arguments)==len(f['params'])
 values={};types={}
 for parameter,value in zip(f['params'],arguments,strict=True):
  typ=parameter['type'];assert typ in ('u8','u32','u64') and type(value) is int and 0<=value<1<<int(typ[1:])
  assert parameter['name'] not in values
  values[parameter['name']]=value;types[parameter['name']]=typ
 for operation in block['ops']:
  assert len(operation['out'])==1
  out=operation['out'][0];name=out['name'];typ=out['type'];assert name not in values and typ in ('u8','u32','u64')
  mask=(1<<int(typ[1:]))-1
  if operation['op']=='const':
   assert operation['args']==[] and set(operation['attrs'])=={'value'}
   value=operation['attrs']['value'];assert type(value) is int and 0<=value<=mask
  else:
   assert operation['attrs']=={} and len(operation['args'])==2
   left,right=operation['args'];assert types[left]==types[right]==typ
   a,b=values[left],values[right]
   if operation['op']=='int.add.wrap':value=(a+b)&mask
   elif operation['op']=='int.sub.wrap':value=(a-b)&mask
   elif operation['op']=='int.mul.wrap':value=(a*b)&mask
   else:raise AssertionError(operation['op'])
  values[name]=value;types[name]=typ
 assert block['term']['op']=='ret' and len(block['term']['values'])==1
 name=block['term']['values'][0];assert types[name]==f['returns'][0]
 return values[name]

packet_raw=(ROOT/'mac-current-pair-original-cases-packet.json').read_bytes()
assert pin(packet_raw)['sha256']=='07cf7f8d16cd3933a7dc5fbedf23fc4554a4e999d2aaf0a55427efd80188b059'
packet=json.loads(packet_raw);assert len(packet['original_files'])==32
for row in packet['original_files']:
 raw=row['content'].encode();assert len(raw)==row['bytes'] and pin(raw)['sha256']==row['sha256']
 assert (FILES/row['path']).read_bytes()==raw
archive_raw=ARCHIVE.read_bytes();assert len(archive_raw)==3432001
assert pin(archive_raw)['sha256']=='9d6c39361410017a6c9285c0540085497092b164923ac7b39691043cd0c99a84'
archive=zipfile.ZipFile(ARCHIVE)
assert len(archive.namelist())==len(set(archive.namelist()))==204 and archive.testzip() is None
summary_raw=(ROOT/'mac-current-pair-native-summary.json').read_bytes()
assert pin(summary_raw)['sha256']=='3dd587c8eb30a4ba09ec69058b5f691f91da9e4e8bd8ece77c578b8110da1772'
summary=json.loads(summary_raw)
report=json.loads((ROOT/'mac-current-pair-native-report.json').read_bytes())
index=json.loads((ROOT/'mac-current-pair-original-index.json').read_bytes())
assert report['status']=='PASS' and report['closure']==[]
assert report['producer_run']['hepta_commit']=='b9319740f37d115735655490a5f3a89a5132cd19'
assert report['producer_run']['runtime_commit']=='db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f'
assert report['producer_run']['run_id']=='53142682852' and report['producer_run']['run_attempt']=='1'
assert index['producer_run']['run_id']==53142682852 and index['producer_run']['attempt']==1
assert index['actual_job_id']=='1a2d184388e-5600-e0b'
h=index['original_H_status'];assert not h.get('isError',False)
terminal=h.get('structuredContent') or json.loads(next(r['text'] for r in h['content'] if r['type']=='text'))
assert terminal['job_id']==index['actual_job_id'] and terminal['state']=='succeeded' and terminal['exit_code']==0
assert terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed'] and not terminal['timed_out']
assert summary['source_before']==summary['source_after']
assert summary['source_before']['git_tree']=='a12e52ce85da0ad483b8fc8b68351335323bb7b7'
assert len(summary['source_before']['files'])==7452
for field in ('artifact','observer_source','retained_subjects'):assert summary[field+'_before']==summary[field+'_after'],field
assert len(summary['artifact_before'])==15 and len(summary['observer_source_before'])==3
assert len(summary['commands'])==3
for command in summary['commands']:
 assert command['returncode']==0 and command['status']=='COMPLETED'
 for stream in ('stdout','stderr'):
  raw=(FILES/'native'/(command['label']+'.'+stream)).read_bytes()
  assert len(raw)==command[stream+'_retained_bytes'] and pin(raw)['sha256']==command[stream+'_sha256']

fixture=(FILES/'native/fixture.inc').read_text()
names=re.findall(r'^extern uint(?:8|32|64)_t ([a-zA-Z0-9_]+)\(',fixture,re.M)
assert len(names)==len(set(names))==11
texts={int(i):bytes(int(x) for x in values.split(',')) for i,values in re.findall(r'static const unsigned char text_(\d+)\[\] = \{([0-9,]+)\};',fixture)}
assert sorted(texts)==list(range(11))
targets=re.findall(r'\{\(const unsigned char \*\)\(uintptr_t\)&([a-zA-Z0-9_]+), text_(\d+),(\d+),call_(\d+)\}',fixture)
assert len(targets)==11
for i,(name,text_index,size,call_index) in enumerate(targets):assert names[i]==name and int(text_index)==int(call_index)==i and int(size)==len(texts[i])
body=re.fullmatch(r'.*static const struct test_case cases\[\] = \{(.*)\};\n?',fixture,re.S).group(1)
matches=list(re.finditer(r'\{(\d+),\{([^{}]+)\},UINT64_C\((\d+)\)\}',body))
assert ','.join(m.group(0) for m in matches)==body
c_cases=[]
for match in matches:
 args=match.group(2).split(',');assert len(args)==6 and all(re.fullmatch(r'UINT64_C\(\d+\)',a) for a in args)
 c_cases.append((int(match.group(1)),[int(a[9:-1]) for a in args],int(match.group(3))))
assert len(c_cases)==868
rows=[];programs=[]
for i,name in enumerate(names):
 core_raw=(FILES/'subjects/fixtures'/(name+'.core.json')).read_bytes()
 cases_raw=(FILES/'subjects/fixtures'/(name+'.cases.json')).read_bytes()
 assert core_raw==archive.read('subjects/fixtures/'+name+'.core.json') and cases_raw==archive.read('subjects/fixtures/'+name+'.cases.json')
 assert pin(core_raw)['sha256']==summary['fixture_sha256'][name+'.core.json'] and pin(cases_raw)['sha256']==summary['fixture_sha256'][name+'.cases.json']
 core=json.loads(core_raw);cases=json.loads(cases_raw);assert core['functions'][0]['name']==name
 build=summary['builds'][i];assert list(build['signatures'])==[name]
 canonical_raw=archive.read('subjects/canonical/'+build['core_sha256']+'.core.json')
 assert pin(canonical_raw)['sha256']==build['core_sha256'] and core_raw==canonical_raw+b'\n'
 object_raw=archive.read('subjects/targets/macos/'+name+'/subject.o')
 assert pin(object_raw)['sha256']==build['native_build']['object_sha256']
 original_text=macho_text(object_raw,name);assert original_text==texts[i]
 if '_u8_' in name:assert len(cases)==256 and [row['arguments'] for row in cases]==[[v] for v in range(256)]
 elif '_u32_' in name or '_u64_' in name:assert len(cases)==15
 elif name=='hia_portable_six_u64':assert len(cases)==9
 else:assert name=='hia_portable_constant_u64' and len(cases)==1
 for row in cases:
  value=oracle(core,row['arguments']);assert value==row['expected']
  rows.append({'target':i,'program':name,'arguments':row['arguments'],'expected':value})
 programs.append({'target':i,'program':name,'cases':len(cases),'core':pin(core_raw),'canonical_core':pin(canonical_raw),'cases_file':pin(cases_raw),'object':pin(object_raw),'text':pin(original_text)})
assert len(rows)==868
for c_case,row in zip(c_cases,rows,strict=True):assert c_case==(row['target'],row['arguments']+[0]*(6-len(row['arguments'])),row['expected'])
stdout=(FILES/'native/native-observer.stdout').read_bytes();assert len(stdout)==269802 and stdout.endswith(b'\n')
lines=stdout.decode('ascii').splitlines();assert len(lines)==912
maps={};loaded_texts={}
for phase,selected in [('before',lines[:22]),('after',lines[-22:])]:
 for i in range(11):
  mapping=selected[2*i].split();text=selected[2*i+1].split()
  assert mapping[:3]==['mapping',str(i),phase] and len(mapping)==13
  assert text[:3]==['text',str(i),phase] and len(text)==4
  data=[int(x) for x in mapping[3:]];pointer,base,start,size,protection,max_protection,shared,inheritance,offset,share_mode=data
  assert pointer>0 and pointer%4==0 and base<=pointer
  assert protection==max_protection==5 and shared==0 and inheritance==1 and share_mode==1
  assert start<=pointer and len(texts[i])<=size and pointer-start<=size-len(texts[i])
  actual_text=bytes.fromhex(text[3]);assert actual_text==texts[i]
  maps[(phase,i)]=data;loaded_texts[(phase,i)]=actual_text
for i in range(11):assert maps[('before',i)]==maps[('after',i)] and loaded_texts[('before',i)]==loaded_texts[('after',i)]
for i,(line,row) in enumerate(zip(lines[22:-22],rows,strict=True)):
 parts=line.split();assert parts[:2]==['case',str(i)] and len(parts)==19
 assert all(re.fullmatch(r'[0-9a-f]{16}',p) for p in parts[2:])
 values=[int(v,16) for v in parts[2:]]
 assert values[0]==values[1]==row['expected']
 assert values[2]==values[3] and values[2]%16==0
 assert values[4:15]==[0x13579bdf24680000|r for r in range(19,30)] and values[15]==values[16]
 row.update({'case_index':i,'actual':values[0],'x0':values[1],'sp_before':values[2],'sp_after':values[3],
             'x19_through_x29':values[4:15],'x18_before':values[15],'x18_after':values[16]})
case_bytes=(json.dumps(rows,sort_keys=True,indent=2)+'\n').encode()
(ROOT/'mac-current-pair-independent-case-readback.json').write_bytes(case_bytes)
review={'schema':'hepta.audit.current-pair-Mac-original868-root-independent-review.v1','status':'PASS',
 'core':'b9319740f37d115735655490a5f3a89a5132cd19','runtime':'db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f',
 'producer_run':53142682852,'producer_attempt':1,'consumer_job':'1a2d184388e-5600-e0b',
 'raw_original_files_verified':32,'archive':pin(archive_raw),'archive_members_crc_verified':204,
 'original_native_stdout':pin(stdout),'case_readback':pin(case_bytes),'programs':programs,'actual_case_count':868,
 'u8_exhaustive_cases':768,'u32_u64_boundary_cases':90,'six_argument_cases':9,'constant_cases':1,
 'independent_oracle':'Direct Python integer interpretation of original v8 Core operations with explicit bit-width wrapping; no Hepta implementation imported.',
 'object_container_review':'Parsed original ARM64 Mach-O sections and symbols; full __text equals C arrays and both loaded-byte observations.',
 'all_868_returns_and_integer_ABI_observations_match':True,'all_11_loaded_regions_rx_and_unchanged':True,
 'complete_Core_source_files_unchanged':7452,'Core_git_tree':'a12e52ce85da0ad483b8fc8b68351335323bb7b7',
 'original_native_owner_seconds':90,'original_outer_owner_seconds':180,'native_reexecutions':0,'new_product_executions':0,
 'Runtime_product_execution':False,'native_owner_images_mapped_on_target':False,'whole_language_qualified':False,
 'whole_ABI_formally_proved':False,'installation_or_recovery_qualified':False,'whole_release_qualified':False,
 'physical_page_privacy_inferred':False,'refinement_proof':False}
raw=(json.dumps(review,sort_keys=True,indent=2)+'\n').encode();(ROOT/'mac-current-pair-independent-root-review.json').write_bytes(raw)
print(json.dumps({'status':'PASS','programs':11,'cases':868,'original_files':32,'archive_members':204,'review':pin(raw),'case_readback':pin(case_bytes),'native_reexecutions':0},sort_keys=True))
