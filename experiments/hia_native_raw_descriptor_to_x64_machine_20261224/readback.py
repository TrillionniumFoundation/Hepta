"""Independent raw source descriptor, actual machine object/proof/ABI custody and compact reconstitution."""
from pathlib import Path
import json,gzip,hashlib,sys,importlib.util
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from target import alpha
from bind import bind,bind_linked
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
srcbase=Path(sys.argv[1]).resolve();packed=Path(sys.argv[2]).resolve();prior=Path(sys.argv[3]).resolve();spec=importlib.util.spec_from_file_location('codec',packed.parent/'generate.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
checks=0;actualrows=0;results=[]
req(all(h(H/x)==h(prior.parent/x) for x in ('verify_call.py','verify_tail.py','bind.py','abi3.S')),'exact unchanged independent decoder/evaluator/binder/ABI code');checks+=1
for d in ('output','output-repeat'):
 o=H/d;src=srcbase/d;q=json.loads((o/'generate.json').read_bytes());p=json.loads((o/'qualification.json').read_bytes());control=json.loads((src/'controls.json').read_bytes());source={z['case']:z for z in control['source_rows']};rawabi=gzip.decompress((o/'actual-abi.json.gz').read_bytes());abi=json.loads(rawabi)
 req(q['source_receipt_sha256']==h(src/'report.json')=='8df26040ee454166e04d72e4bbf47a64ab065dee423635c6cb014e3cf99f6fe0' and q['native_planner_receipt_sha256']==h(packed/'generate.json') and q['native_planner_linked_sha256']==h(packed/'source-parser.so') and p['generate_sha256']==h(o/'generate.json') and p['actual_abi_raw_sha256']==sha(rawabi) and p['actual_abi_gzip_sha256']==h(o/'actual-abi.json.gz') and p['observer_linked_sha256']==h(o/'observer.so'),'actual exact prior source and native planner/proof/ABI identities');checks+=7
 req(len(q['source_objects'])==48 and len(p['actual_native_objects'])==48 and q['actual_source_cases']==12 and len(source)==12 and len(q['changed_descriptor_metadata_refusals'])==2 and all(x['actual_metadata_refusal']==0 and x['no_machine_output_or_execution'] for x in q['changed_descriptor_metadata_refusals']),'actual full source target roster and unchanged altered-profile metadata refusal');checks+=1
 for name,z in q['source_objects'].items():
  sr=source[z['source_case']];pr=p['actual_native_objects'][name];raw=(o/(name+'.hepta')).read_bytes();core=(o/(name+'.core.json')).read_bytes();obj=(o/(name+'.o')).read_bytes();text=(o/(name+'.text')).read_bytes();c,mp=assemble_program_with_map(raw)
  req(z['actual_native_descriptor']==sr['actual_descriptor']['actual_words'] and raw==(src/(z['source_case']+'.hepta')).read_bytes() and sha(raw)==z['source_sha256'] and c.canonical_bytes==core==(src/(z['source_case']+'.core.json')).read_bytes() and c.sha256==z['actual_renamed_core_sha256']==pr['proof']['core_sha256'] and mp==sr['source_map'],'exact actual native descriptor-to-raw renamed source/Core proof custody');checks+=1
  projected=assemble_program((H/'internal.hepta').read_bytes().replace(b'17}',(str(z['factor'])+'}').encode()));req(projected.sha256==z['original_projected_core_sha256'] and alpha(c)==alpha(projected) and tuple(z['actual_native_descriptor'])==codec.source_words(c),'independent exact alpha and ordinary descriptor comparison (not proof substitution)');checks+=1
  bound,bi=bind(obj);req(obj and text==bound and sha(text)==z['text_sha256'] and obj.hex() and sha(obj)==z['object_sha256']==pr['proof']['object_sha256'] and bi==z['binding'] and bytes.fromhex(z['actual_native_text_hex'])==text,'actual native emitted ELF/text exact independent binder');checks+=1
  link=(o/(name+'.so')).read_bytes();req(bind_linked(link,text,bi)==pr['linked_artifact'] and sha(link)==pr['linked_artifact']['linked_sha256'] and pr['actual_loaded_before']==pr['actual_loaded_after']==sha(text),'exact actual linked object/loaded RX evidence');checks+=1
  for v in pr['proof']['queries']:
   req(h(o/(name+'-'+v['name']+'.smt2'))==v['sha256'] and v['actual']==v['expected'],'actual fresh complete proof query exact bytes/result');checks+=1
  if z['exact_previous_machine_subject']:
   old=('tail-' if z['strategy'] else 'call-')+f'factor{z["factor"]}-'+('backward' if z['layout_order'] else 'forward');req(obj==(prior/(old+'.o')).read_bytes() and all(h(o/(name+'-'+v['name']+'.smt2'))==h(prior/(old+'-'+v['name']+'.smt2')) for v in pr['proof']['queries']),'actual exact previous 17/128 machine and solver bytes');checks+=1
  rows=abi[name];req(sha(wire(rows))==pr['actual_abi_rows_sha256'] and len(rows)==pr['actual_full_abi_calls']==2048,'actual complete ABI rows hash');checks+=1
  for a,b,n,expected,got in rows:req((((a*z['factor']+b)*z['factor']+n)&MASK)==expected==got,'independently actual full ABI numeric value');actualrows+=1
 for m in p['negative_machine_controls']:
  if 'proof' in m:
   for v in m['proof']['queries']:req(v['actual']=='sat' and h(o/('mut-'+m['case']+'-'+v['name']+'.smt2'))==v['sha256'],'fresh actual semantic mutant SAT, never executed');checks+=1
  else:req(m['actual_refusal'] and m['not_executed'],'fresh malformed relative call rejected prior execution');checks+=1
 results.append({'generate_sha256':h(o/'generate.json'),'qualification_sha256':h(o/'qualification.json'),'actual_native_planner_queries':q['actual_native_planner_queries'],'machine_objects':q['actual_machine_objects'],'fresh_proof_queries':p['fresh_independent_proof_queries'],'actual_full_abi_calls':p['actual_full_abi_calls'],'actual_raw_abi_sha256':sha(rawabi)})
req(results[0]==results[1],'exact independent raw->native machine repeated receipts')
D=H/'compact';m=json.loads((D/'manifest.json').read_bytes());objraw=gzip.decompress((D/'actual-objects.json.gz').read_bytes());objects=json.loads(objraw);req(sha(objraw)==m['object_raw_sha256'] and h(D/'actual-objects.json.gz')==m['object_gzip_sha256'] and len(objects)==m['object_count']==32,'compact actual objects exact bytes');checks+=1
for k,v in objects.items():req(sha(bytes.fromhex(v))==k,'exact compressed actual object digest');checks+=1
qs={}
for x in m['queries']:
 raw=(D/x['path']).read_bytes();req(sha(raw)==x['sha256'] and len(raw)==x['bytes'],'exact deduplicated original solver query');qs[x['sha256']]=raw;checks+=1
rows={}
for x in m['abi']:
 gz=D/x['path'];raw=gzip.decompress(gz.read_bytes());req(h(gz)==x['gzip_sha256'] and sha(raw)==x['raw_sha256'] and len(raw)==x['raw_bytes'],'exact compressed full ABI row set');rows[x['raw_sha256']]=json.loads(raw);checks+=1
o=H/'output';q=json.loads((o/'generate.json').read_bytes());p=json.loads((o/'qualification.json').read_bytes());restored={}
for name,z in q['source_objects'].items():
 req(bytes.fromhex(objects[z['object_sha256']])==(o/(name+'.o')).read_bytes(),'exact compact actual machine restored');checks+=1
 for v in p['actual_native_objects'][name]['proof']['queries']:req(qs[v['sha256']]==(o/(name+'-'+v['name']+'.smt2')).read_bytes(),'actual complete per-object proof reconstructed');checks+=1
 restored[name]=rows[p['actual_native_objects'][name]['actual_abi_rows_sha256']]
req(wire(restored)==gzip.decompress((o/'actual-abi.json.gz').read_bytes()) and sha(wire(restored))==m['original_abi_raw_sha256'],'exact original complete raw ABI reconstituted');checks+=1
print(json.dumps({'status':'INDEPENDENT_ACTUAL_RAW_NATIVE_DESCRIPTOR_X64_PROOF_ABI_REPEAT_READBACK_PASS','identity_checks':checks,'actual_independent_abi_numeric_rows':actualrows,'runs':results,'exact_raw_renamed_core_proved':True,'whole_ISA_proved':False,'native_B3':False,'production':False},sort_keys=True,indent=2))
