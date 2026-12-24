"""Independent persisted first original QEMU resource refusal, no new process."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import hashlib,json,struct,sys
from custody import source_guard
C,D=map(Path,sys.argv[1:3]);identity=source_guard(C)
from source import load,plan_queries
sha=lambda b:hashlib.sha256(b).hexdigest()
rows,history=load(D/'input');queries,stats=plan_queries(rows)
caps={'Max cpu time':[10,10],'Max address space':[256<<20]*2,'Max stack size':[8<<20]*2,'Max file size':[16<<20]*2,'Max open files':[32]*2,'Max core file size':[0,0]}
link=json.loads((D/'planner.link.json').read_bytes());assert sha((D/'planner.o').read_bytes())==link['object_sha256']=='21337a1f39ec8e989388dddfe61c327b7697f1ac661f2ce51d70f5c3d4c3c410'
assert sha((D/'planner.elf').read_bytes())==link['linked_executable_sha256']
actual=[];count=0
for start in range(0,10240,2048):
 name=f'planner_{start}';part=queries[start:start+2048];payload=b'HIA64PLN'+struct.pack('<2Q',len(part),4)+b''.join(struct.pack('<8Q',*q) for q in part)
 assert payload==(D/(name+'.fixture')).read_bytes()
 g=json.loads((D/(name+'.gate.json')).read_bytes());out=(D/(name+'.stdout')).read_bytes();err=(D/(name+'.stderr')).read_bytes()
 assert g['stdout'].encode()==out and g['stderr'].encode()==err and g['stderr_sha256']==sha(err)
 if start<8192:
  assert g['host_caps']==caps and g['terminal_exit']==0 and g['actual_ready'] and g['released'] and not err
  assert out==f'READY exact guest caps\nPASS rows={len(part)} native_calls={len(part)} full_loaded_text_equal=1 ABI=1\n'.encode();count+=len(part)
  actual.append({'name':name,'actual_native_queries':len(part),'fixture_sha256':sha(payload),'gate':g})
 else:
  assert g['host_caps'] is None and g['terminal_exit']==1 and not g['actual_ready'] and not g['released'] and not out and err==b'qemu-aarch64: allocate 134217728 bytes for jit buffer: Cannot allocate memory\n'
  first={'name':name,'planned_queries_not_released':len(part),'fixture_sha256':sha(payload),'gate':g}
assert count==8192 and len(list(D.glob('planner_*.gate.json')))==5 and not list(D.glob('serialize_*')) and not list(D.glob('target_*')) and not (D/'REPORT.json').exists()
assert sha((D/'arm64_object_container.o').read_bytes())=='1384502644942a8bb290b3d12679a91b8edd24e0f549d444daa8fdc39a9b67a2'
assert sha((D/'arm64_object_container.so').read_bytes())=='7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374'
assert source_guard(C)==identity
prefix=queries[:count];word_count=sum(q[0]==2 and q[6]==1 and q[-1] not in (0,(1<<64)-1) or q[0]==3 and q[4] in (1,2) and q[-1] not in (0,(1<<64)-1) for q in prefix)
out={'source_identity':identity,'historical_source_head':'2c4d11fe83f4488df3db104e72cdf47186ed8a61','historical_report_sha256':sha((D/'input/evidence/actual.json').read_bytes()),'historical_words_sha256':sha((D/'input/evidence/actual_A64_words.bin').read_bytes()),'preflight_all_68_core_descriptors':68,'preflight_33_historical_native_word_proofs':33,'preflight_35_historical_pressure_refusals':35,'planned_queries_not_claimed_as_executed':stats,'actual_native_query_prefix':count,'actual_historical_word_comparisons_in_prefix':word_count,'complete_successful_batch_receipts':actual,'first_original_unreleased_process':first,'actual_native_serializer_invocations':0,'actual_target_ABI_calls':0,'subsequent_unattempted_query_rows':len(queries)-count,'native_object_exact_reemitted':link['object_sha256'],'actual_planner_link':link,'container_built_not_invoked':True,'first_preflight_literal_typo_no_guest':True,'no_retry':True,'original_caps_relaxed':False,'physical':False,'production':False}
(D/'PARTIAL_READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps({k:x for k,x in out.items() if k not in ('complete_successful_batch_receipts','actual_planner_link')},sort_keys=True))
