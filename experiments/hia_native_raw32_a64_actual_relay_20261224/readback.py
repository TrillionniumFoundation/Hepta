"""Independent raw descriptor→actual native planner/ELF/target stored receipt readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import gzip,hashlib,json,struct,sys
from custody import source_guard
C,D=map(Path,sys.argv[1:3]);identity=source_guard(C)
from source import load_rows,planner_input,parse_guest,expected
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
rows,hist=load_rows(D/'input');r=json.loads((D/'REPORT.json').read_bytes());assert r['source_identity']==identity and r['historical_frontend_scope']==hist
fp=(D/'planner.fixture').read_bytes();assert fp==planner_input(rows) and sha(fp)==r['planner_fixture_sha256']
body=gzip.decompress((D/'planner.body.bin.gz').read_bytes());assert sha(body)==r['planner_body_sha256']
actual,neg=parse_guest(body,rows);assert neg==r['actual_planner_invalid_controls']
assert json.loads(json.dumps(actual))==r['actual_rows_and_machine_words']
caps={'Max cpu time':[10,10],'Max address space':[256<<20]*2,'Max stack size':[8<<20]*2,'Max file size':[16<<20]*2,'Max open files':[32]*2,'Max core file size':[0,0]}
def terminal(record,name,raw=None):
 assert record['host_caps']==caps and record['terminal_exit']==0 and record['released'] and record['actual_ready']
 stdout=(D/(name+'.stdout')).read_bytes();assert stdout==(record['stdout'].encode() if raw is None else raw)
 assert (D/(name+'.stderr')).read_bytes()==b'' and record['stderr_sha256']==sha(b'')
 gate=json.loads((D/(name+'.gate.json')).read_bytes());assert all(record[k]==v for k,v in gate.items() if k in record)
 if raw is not None:assert sha(raw)==record['stdout_sha256']
terminal(r['planner_gate'],'planner',b'ORIGINAL_RESOURCE_GATES_READY\n'+body)
plink=r['planner_link'];assert plink==json.loads((D/'planner.link.json').read_bytes()) and plink['all_exact_function_spans']==13 and sha((D/'planner.o').read_bytes())==r['planner_object_sha256'] and sha((D/'planner.elf').read_bytes())==plink['linked_executable_sha256']
def container(name,record,valid):
 terminal(record,name);p=D/name;data=(p/'input').read_bytes();o=(p/'output').read_bytes();w=(p/'workspace').read_bytes()
 assert [sha(x) for x in (data,o,w)]==[record[k] for k in ('input_sha256','output_sha256','workspace_sha256')] and len(o)==4104 and len(w)==8
 z=record['guest'];assert z['abi_status']==0 and z['actual_abi_guards'] and z['source_unchanged'] and z['loaded_hia_glibc_before_after'] and z['actual_original_numeric_process_bounds']
 assert json.loads(record['stdout'].split('\n',1)[1])==z
 if not valid:assert record['status']==4294967293==z['core_u32'] and o==b'\xa5'*4104 and w==b'\x5a'*8;return
 length=struct.unpack_from('<Q',o)[0];assert record['status']==0==z['core_u32'] and 0<length<=4096 and o[8+length:]==b'\xa5'*(4096-length) and w==struct.pack('<Q',length+8)
 return data,o[8:8+length]
total=0
for old,row in zip(actual,r['actual_serialized_objects']):
 name=old['name'];export=old['export_name'];assert row['name']==name and row['export_name']==export and row['source_core_sha256']==old['core_sha256']
 data,obj=container('serialize_'+name,row['serializer'],True);code=b''.join(struct.pack('<I',int(w,16)) for w in old['actual_words'])
 assert data==struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(export),len(code),0,0,0,0)+export.encode()+code
 assert sha(code)==row['actual_text_sha256'] and sha(obj)==row['object_sha256'] and obj==(D/(name+'.o')).read_bytes()
 q=Elf(obj,1);assert set(q.defs)=={export} and q.body(export)==code and q.relocs('.rela.text',q.symbols)=={} and q.symbols[-1]==(export,18,0,1,0,len(code))
 assert [q.string(q.data(q.sections[5]),s[0]) for s in q.sections]==['','.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack']
 assert q.data(q.by_name['.strtab'][1])==b'\0$x\0'+export.encode()+b'\0'
 link=row['link'];e=(D/(name+'.observer')).read_bytes();assert sha(e)==link['linked_executable_sha256'] and link==json.loads((D/(name+'.link.json')).read_bytes()) and link['relocations']==0 and link['all_exact_function_spans']==1
 assert Elf(e,2).body(export)==code and e[link['linked_text_file_offset']:link['linked_text_file_offset']+link['text_bytes']]==code
 f=(D/(name+'.fixture')).read_bytes();assert sha(f)==row['fixture_sha256'] and f[:24]==b'HIAWDAG1'+struct.pack('<2Q',57,1)
 for idx,a,b,canary,v in struct.iter_unpack('<5Q',f[24:]):assert idx==0 and canary==0x123456789abcdef0 and v==expected(old,a,b);total+=1
 terminal(row['target'],'target_'+name);assert row['target']['stdout']=='READY exact guest caps\nPASS rows=57 native_calls=57 full_loaded_text_equal=1 ABI=1\n'
assert len(actual)==len(r['actual_serialized_objects'])==41 and total==r['actual_target_calls']==2337
for x in r['actual_atomic_refusals']:container('refuse_'+x['name'],x['receipt'],False)
assert len(r['actual_atomic_refusals'])==10 and source_guard(C)==identity
out={'report_sha256':sha((D/'REPORT.json').read_bytes()),'source_identity':identity,'exact_historical_native_descriptor_rows':41,'actual_native_machine_all_input_proofs':41,'actual_native_planner_invalid_controls':neg,'actual_native_serializer_objects':41,'actual_target_ABI_calls':total,'actual_serializer_atomic_refusals':10,'exact_dual_cap_receipts':1+41+41+10,'source_historical_refusals_never_planned':21,'corrected_frontend_claim':False,'physical':False,'production':False}
(D/'READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out))
