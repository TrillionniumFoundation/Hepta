"""Independent persisted source/Core, native x64 machine/proof/ABI and compact full reconstruction."""
from pathlib import Path
import json,hashlib,gzip,sys
from hepta.hia_agent_assembly import assemble_program_with_map
from target import ordinary_graph,verify_object
from decoder import expected
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
def req(x,m):
 if not x:raise ValueError(m)
srcbase=Path(sys.argv[1]).resolve();profile=Path(sys.argv[2]).resolve();checks=rows=0;results=[]
old=(profile/'verify.py').read_text();helpers='"""Exact independent #1705 decoder/evaluator/canonical helpers."""\nimport z3\n'+old[old.index('def calc('):old.index('rng=random.Random(202612241834)')]+old[old.index('COMM='):old.index('lemma=[]')]+old[old.index('def canonical('):old.index('direct_unknown=[]')];req((H/'decoder.py').read_text()==helpers and h(H/'observer.S')==h(profile/'observer.S'),'exact previous root independent decoder/ABI observer source');checks+=1
for d in ('output','output-repeat'):
 o=H/d;src=srcbase/d;q=json.loads((o/'report.json').read_bytes());source={z['name']:z for z in json.loads((src/'controls.json').read_bytes())['sources']};raw=gzip.decompress((o/'abi.json.gz').read_bytes());abi=json.loads(raw)
 req(q['source_receipt_sha256']==h(src/'report.json') and q['original_wide_planner_receipt_sha256']==h(profile/'actual.json') and q['original_wide_planner_linked_sha256']==h(profile/'planner.so') and q['decoder_sha256']==h(H/'decoder.py') and q['observer_linked_sha256']==h(profile/'observer.so') and q['abi_raw_sha256']==sha(raw) and q['abi_gzip_sha256']==h(o/'abi.json.gz'),'exact actual raw source/planner/decoder/observer/ABI receipt identities');checks+=7
 req(q['actual_machine_objects']==len(q['actual_objects'])==48 and q['direct_unsat']==48 and not q['direct_unknown'] and q['structural_exact']==48,'exact actual 48 direct all-input UNSAT and structural proof, no unknown');checks+=1
 for name,z in q['actual_objects'].items():
  s=source[name];rawsrc=(o/(name+'.hepta')).read_bytes();core=(o/(name+'.core.json')).read_bytes();c,mp=assemble_program_with_map(rawsrc);sym,ops,ret,desc=ordinary_graph(c)
  req(rawsrc==(src/(name+'.hepta')).read_bytes() and sha(rawsrc)==z['raw_source_sha256']==s['source_sha256'] and c.canonical_bytes==core==(src/(name+'.core.json')).read_bytes() and c.sha256==z['actual_core_sha256']==s['core_sha256'] and mp==s['ordinary_source_map'] and desc==z['native_descriptor']==s['native_descriptor']['actual_words'] and sym==z['actual_public_symbol'],'exact prior actual native descriptor and exact independent ordinary raw/Core proof input');checks+=1
  obj=(o/(name+'.o')).read_bytes();code=bytes.fromhex(z['actual_native_code_hex']);link=(o/(name+'.so')).read_bytes();identity=z['sealed_mapping_identity'];off=identity['symbols'][sym]['file_offset']
  req(sha(obj)==z['object_sha256'] and sha(code)==z['native_code_sha256'] and verify_object(obj,code,sym)==z['object_binding'] and sha(link)==z['linked_sha256'] and link[off:off+len(code)]==code and identity['symbols'][sym]['permissions']=='r-xp','exact actual native ELF and linked sealed code bytes');checks+=1
  req(z['direct_proof']=='unsat' and h(o/(name+'.smt2'))==z['proof_sha256'] and bool(z['independent_exact_normal_form_sha256']),'fresh independent all-input complete native machine proof identity');checks+=1
  a=abi[name];req(sha(wire(a))==z['actual_abi_rows_sha256'] and len(a)==z['actual_abi_calls']==512,'exact actual ABI raw rows');checks+=1
  for x,y,w,g in a:req((expected(ops,ret,x,y)&MASK)==w==g,'independent actual full ABI numeric value');rows+=1
 for z in q['proof_lemmas']:req(z['result']=='unsat' and h(o/(f'lemma-{z["op"]}.smt2'))==z['proof_sha256'],'exact fresh independent normal form lemma');checks+=1
 req(len(q['invalid_descriptor_controls'])==32 and all(x['actual_refusal']==0xffffffff and x['not_executed'] for x in q['invalid_descriptor_controls']),'exact actual native malformed descriptor controls');checks+=1
 for z in q['mutants_not_executed']:
  req(z['not_executed'],'mutation never executed')
  if 'query_sha256' in z:req(z['result']=='sat' and h(o/(z['label']+'.smt2'))==z['query_sha256'],'actual semantic mutant SAT query')
  else:req('actual_refusal' in z,'actual malformed target rejected')
  checks+=1
 results.append({'report_sha256':h(o/'report.json'),'actual_machine_objects':q['actual_machine_objects'],'actual_native_queries':q['actual_native_queries'],'direct_unsat':q['direct_unsat'],'actual_abi_calls':q['actual_abi_calls'],'actual_abi_raw_sha256':sha(raw)})
req(results[0]==results[1],'exact two independent repeated complete machine reports')
D=H/'compact';m=json.loads((D/'manifest.json').read_bytes());objraw=gzip.decompress((D/'objects.json.gz').read_bytes());objs=json.loads(objraw);req(sha(objraw)==m['object_raw_sha256'] and h(D/'objects.json.gz')==m['object_gzip_sha256'] and len(objs)==m['object_count'],'exact compact actual objects');checks+=1
for k,v in objs.items():req(sha(bytes.fromhex(v))==k,'exact restored actual object bytes');checks+=1
query={}
for x in m['queries']:
 data=(D/x['path']).read_bytes();req(sha(data)==x['sha256'] and len(data)==x['bytes'],'exact compact query bytes');query[x['sha256']]=data;checks+=1
abi={}
for x in m['abi']:
 f=D/x['path'];data=gzip.decompress(f.read_bytes());req(h(f)==x['gzip_sha256'] and sha(data)==x['raw_sha256'] and len(data)==x['raw_bytes'],'exact compact full ABI rows');abi[x['raw_sha256']]=json.loads(data);checks+=1
o=H/'output';q=json.loads((o/'report.json').read_bytes());restored={}
for name,z in q['actual_objects'].items():
 req(bytes.fromhex(objs[z['object_sha256']])==(o/(name+'.o')).read_bytes() and query[z['proof_sha256']]==(o/(name+'.smt2')).read_bytes(),'compact exact actual ELF/proof reconstitution');restored[name]=abi[z['actual_abi_rows_sha256']];checks+=1
req(wire(restored)==gzip.decompress((o/'abi.json.gz').read_bytes()) and sha(wire(restored))==m['original_abi_raw_sha256'],'exact complete original ABI raw bytes reconstructed');checks+=1
print(json.dumps({'status':'INDEPENDENT_WIDE_RAW_NATIVE_X64_MACHINE_REPEAT_READBACK_PASS','identity_checks':checks,'independently_rechecked_actual_abi_rows':rows,'runs':results,'whole_ISA_proved':False,'native_B3':False,'production':False},indent=2,sort_keys=True))
