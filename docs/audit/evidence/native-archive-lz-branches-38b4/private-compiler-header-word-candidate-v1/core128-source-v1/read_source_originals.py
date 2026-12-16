"""Read all finished portable source observation data; no project imports."""
from pathlib import Path
import copy,difflib,hashlib,json,os,stat,time
P=Path(__file__).resolve().parent;A=P/'admission-attempt001'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def snap(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink()
 return {'pin':pin(p.read_bytes()),'physical':{k:getattr(s,k) for k in ('st_dev','st_ino','st_nlink','st_size','st_mode','st_mtime_ns','st_ctime_ns')}}
start=time.monotonic_ns();r=json.loads((A/'RESULT.json').read_bytes())
assert r['passed'] is True and len(r['controls'])==8 and all(c['passed'] for c in r['controls'])
assert sum('rejected_as' in c for c in r['controls'])==6
assert r['native_product_calls']==r['vm_calls']==r['external_assembler_calls']==0
assert not r['forbidden_events'] and not r['unexpected_project_python']
assert r['source_before']==r['source_after'] and len(r['source_before'])==95
for path,row in r['source_after'].items():assert snap(Path(path))==row,path
bound=json.loads((P/'ADMISSION_INPUTS.json').read_bytes());assert len(bound['inputs'])==93
for row in bound['inputs']:assert row['pin']==r['source_before'][row['path']]['pin']
for path,expected in r['products'].items():
 q=A/path;assert pin(q.read_bytes())==expected and stat.S_IMODE(q.stat().st_mode)==0o600
old=json.loads((A/'original.requests.json').read_bytes());new=json.loads((A/'candidate.requests.json').read_bytes())
op=json.loads((A/'original.projection.json').read_bytes());np=json.loads((A/'candidate.projection.json').read_bytes())
assert old['schema']=='hepta.hia.current-budgeted-core-requests.v1'
assert new['schema']=='hepta.hia.private-header-core-requests.v1'
assert len(old['core_relations'])==127 and len(new['core_relations'])==128
assert old['all_127_current_functions_projected_once'] is True
assert new['all_128_private_header_functions_projected_once'] is True
assert new['source_profile']=='hepta.hia.private-header-compiler-complete-modules.v1'
assert new['predecessor_source']==old['source']
normal=copy.deepcopy(new['call_contract']);normal['frame_formula']='(local_slots + 2) * 16 + 640'
assert normal==old['call_contract']
metrics=[]
for label,req,proj in [('original',old,op),('candidate',new,np)]:
 assert len(req['module_requests'])==2 and not proj['omitted_function_indices']
 assigned={f['name']:i for i,m in enumerate(proj['modules']) for f in m['projected_core']['functions']}
 core={'schema':proj['core_schema'],'module':'selfhost','functions':[]}
 byname={f['name']:f for m in proj['modules'] for f in m['projected_core']['functions']}
 for i in range(len(byname)):core['functions'].append(byname['f'+str(i)])
 # Actual top module comes from its bound canonical source, not a guessed label.
 canonpath=Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001')/(label+'.canonical.core.json')
 canonical=json.loads(canonpath.read_bytes());core['module']=canonical['module']
 assert wire(core)==canonpath.read_bytes() and pin(wire(core))==req['core']
 assert [x['public_roots'] for x in req['module_requests']]==[['f0'],[]]
 for idx,request in enumerate(req['module_requests']):
  packet=request['json_input'];actual=wire(packet)
  assert pin(actual)==request['json_input_pin']
  assert actual==(A/(label+'.'+request['module']+'.bp.json')).read_bytes()
  assert actual==(P/(label+'.'+request['module']+'.request-data.json')).read_bytes()
  defs=packet['core']['functions'];imports=packet['imports'];names={f['name'] for f in defs}
  targets={o['attrs']['function'] for f in defs for b in f['blocks'] for o in b['ops'] if o['op']=='call' and o['attrs']['function'] not in names}
  assert targets=={i['symbol'] for i in imports}
  for declaration in imports:
   target=byname[declaration['symbol']]
   assert declaration['module']==proj['modules'][assigned[target['name']]]['name']
   assert declaration['params']==[p['type'] for p in target['params']]
   assert declaration['returns']==target['returns'] and declaration['effects']==target['effects']
  rows={'variant':label,'module':request['module'],'definitions':len(defs),'imports':len(imports),
   'blocks':sum(len(f['blocks']) for f in defs),'ordinary_operations':sum(len(b['ops']) for f in defs for b in f['blocks']),
   'external_call_sites':sum(o['op']=='call' and o['attrs']['function'] not in names for f in defs for b in f['blocks'] for o in b['ops'])}
  assert rows['definitions']+rows['imports']<=128 and rows['blocks']<=1536 and rows['ordinary_operations']<=8192
  metrics.append(rows)
 # The only inter-module direction is public frontend to closed helpers.
 assert sorted({(assigned[f['name']],assigned[o['attrs']['function']]) for f in byname.values() for b in f['blocks'] for o in b['ops'] if o['op']=='call' and assigned[f['name']]!=assigned[o['attrs']['function']]})==[(0,1)]
# Independent complete canonical inverse from the actual two-module bodies.
original=json.loads(Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001/original.canonical.core.json').read_bytes())
candidate=json.loads(Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001/candidate.canonical.core.json').read_bytes())
inverse=copy.deepcopy(candidate);assert len(inverse['functions'])==128;inverse['functions'].pop()
count=0
for f in inverse['functions']:
 for b in f['blocks']:
  for o in b['ops']:
   if o['op']=='call' and o['attrs']['function']=='f127':o['attrs']['function']='f39';count+=1
assert count==179 and wire(inverse)==wire(original)
# Preserve the two observed data-preparation mistakes and their narrow corrections.
for oldfile,newfile,out in [('check_header_initialization.py','check_header_initialization_v2.py','HEADER_INITIALIZATION.diff'),
 ('prepare_profile_candidate.py','prepare_profile_candidate_v2.py','CANDIDATE_BUILDER.diff')]:
 before=(P/oldfile).read_text();after=(P/newfile).read_text()
 (P/out).write_text(''.join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile=oldfile,tofile=newfile)))
for failure in ('HEADER_INITIALIZATION_V1_TOOL.json','CANDIDATE_BUILDER_V1_TOOL.json'):
 observed=json.loads((P/failure).read_bytes());assert observed['exit_code']==1
for success in ('HEADER_INITIALIZATION_V2_TOOL.json','CANDIDATE_BUILDER_V2_TOOL.json','SOURCE_ADMISSION_TOOL.json'):
 observed=json.loads((P/success).read_bytes());assert observed['exit_code']==0
result={'schema':'hepta.audit.private-header-core128-source-readback.v1','status':'COMPLETE_SOURCE_DATA_READBACK_PASS',
 'original_result':pin((A/'RESULT.json').read_bytes()),'controls':8,'rejection_controls':6,
 'source_files_physically_and_byte_unchanged':95,'actual_products_complete':len(r['products']),
 'module_metrics':metrics,'actual_four_bp_requests_equal_independent_reconstruction':True,
 'complete_179_call_inverse_equal':True,'only_cross_module_direction':[0,1],
 'candidate_native_packets_emitted':False,'candidate_native_objects_emitted':False,
 'candidate_module_abi_qualified':False,'retained_127_profile_unchanged':True,
 'scope':'complete actual source data and finite relation; no new native calls','project_imports':0,'native_calls':0,
 'elapsed_ns':time.monotonic_ns()-start}
(P/'SOURCE_READBACK.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,sort_keys=True))
