"""Independent full exact M2 replay readback; no new guest calls."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import hashlib,json,struct,sys
from custody import source_guard
C,D=map(Path,sys.argv[1:3]);identity=source_guard(C)
from plan import select_source,groups,wire,controls,fixture,exact_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
rows,cases,old=select_source(C);chosen=groups(rows,cases);r=json.loads((D/'REPORT.json').read_bytes());assert r['source_identity']==identity
caps={'Max cpu time':[10,10],'Max address space':[256<<20]*2,'Max stack size':[8<<20]*2,'Max file size':[16<<20]*2,'Max open files':[32]*2,'Max core file size':[0,0]}
def terminal(record,name):
 assert record['host_caps']==caps and record['terminal_exit']==0 and record['released'] and record['actual_ready']
 assert (D/(name+'.stdout')).read_bytes()==record['stdout'].encode() and (D/(name+'.stderr')).read_bytes()==b'' and record['stderr_sha256']==sha(b'')
 gate=json.loads((D/(name+'.gate.json')).read_bytes());assert all(record[k]==v for k,v in gate.items())
def helper(name,record,body,valid):
 terminal(record,name);p=D/name;data=(p/'input').read_bytes();o=(p/'output').read_bytes();w=(p/'workspace').read_bytes()
 assert data==body and [sha(x) for x in (data,o,w)]==[record[k] for k in ('input_sha256','output_sha256','workspace_sha256')] and len(o)==record['output_cap'] and len(w)==record['workspace_cap']
 z=record['guest'];assert z['abi_status']==0 and z['actual_abi_guards'] and z['source_unchanged'] and z['loaded_hia_glibc_before_after'] and z['actual_original_numeric_process_bounds']
 assert json.loads(record['stdout'].split('\n',1)[1])==z
 if not valid:assert record['status']==4294967293==z['core_u32'] and o==b'\xa5'*len(o) and w==b'\x5a'*len(w);return
 length=struct.unpack_from('<Q',o)[0];assert record['status']==0==z['core_u32'] and 0<length<=4096 and o[8+length:]==b'\xa5'*(4096-length) and w==struct.pack('<Q',length+8)
 return o[8:8+length]
count=exports=0;names={}
for i,((name,family,al,part),row) in enumerate(zip(chosen,r['actual_objects'])):
 names[name]=(family,al,part);assert row['name']==name and row['family']==family and row['alignment']==al
 assert row['actual_source_names']==[c['name'] for c,*_ in part] and row['actual_export_names']==[c['export_name'] for c,*_ in part]
 obj=helper('serialize_'+name,row['serializer'],wire(family,al,part),True);assert obj==(D/(name+'.o')).read_bytes()
 m=exact_object(obj,al,part);assert m==row['actual_object'] and (i>=30 or m==old['actual_native_serialized_object_rows'][i]['actual_object'])
 f=fixture(part);assert f==(D/(name+'.fixture')).read_bytes() and sha(f)==row['fixture_sha256']
 link=row['link'];e=(D/(name+'.observer')).read_bytes();assert link==json.loads((D/(name+'.link.json')).read_bytes()) and sha(e)==link['linked_executable_sha256'] and link['relocations']==0 and link['all_exact_function_spans']==len(part)
 a=Elf(obj,1);x=Elf(e,2)
 assert all(a.body(c['export_name'])==x.body(c['export_name'])==t for c,rs,t,*_ in part)
 text=b''.join(t for c,rs,t,*_ in part);assert e[link['linked_text_file_offset']:link['linked_text_file_offset']+link['text_bytes']]==text
 terminal(row['target'],'target_'+name);n=57*len(part);assert row['actual_target_calls']==n and row['target']['stdout']==f'READY exact guest caps\nPASS rows={n} native_calls={n} full_loaded_text_equal=1 ABI=1\n';count+=n;exports+=len(part)
assert len(r['actual_objects'])==45 and exports==279 and count==r['actual_target_calls']==15903
for row in r['actual_repeats']:
 name=row['name'];family,al,part=names[name];obj=helper('repeat_'+name,row['receipt'],wire(family,al,part),True);assert obj==(D/(name+'.o')).read_bytes()
assert len(r['actual_repeats'])==3
assert len(r['actual_atomic_refusals'])==32
for (name,body,cap,wcap),row in zip(controls(),r['actual_atomic_refusals']):
 assert name==row['name'] and row['receipt']['output_cap']==cap and row['receipt']['workspace_cap']==wcap;helper('refuse_'+name,row['receipt'],body,False)
assert r['original_partial_first_unreleased']==old['actual_first_unreleased_process']
assert source_guard(C)==identity
out={'report_sha256':sha((D/'REPORT.json').read_bytes()),'source_identity':identity,'independent_structural_proofs_parent':len(rows),'exact_native_objects':45,'export_occurrences':exports,'actual_target_ABI_calls':count,'actual_native_serializer_invocations':80,'atomic_refusals':32,'repeats':3,'exact_dual_cap_receipts':125,'old_partial_refusal_preserved':True,'physical':False,'production':False}
(D/'READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out))
