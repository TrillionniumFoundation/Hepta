"""Detached immutable evidence selector. Selection is not invocation or admission."""
import gzip,hashlib,json
from pathlib import Path
MANIFEST_SHA='231eb1cfa303e4c2ba6065932bf3eb2c13088a29f943763f0e946cf7b509e800'
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
UNIFIED='4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5';UTREE='bd64486025046f45dd93b4eeec435110437177e1'
RAW_PIN={
 'scalar':(1779,'698842d41c7c334754ee7287c040edfb9385afb9','57d819bc0d40a45e1387c0baf3545c3cfcb08580','08ca9d185404ac5f1427f1fc7f1473c4f3d64aa53735041f51bb52b46af0e014','hia-typed-scalar-abi-1549-20261224'),
 'vector':(1787,'6c08e203ae83aef0a70ad24703852bf840db6eaa','a3a3138b982e348c5a70440ad28856cfac9087b0','d0fc5651d335b3a6f211a10106f63844272caf85fbee6ca116c64867da3573b1','hia-typed-pair-abi-1549-20261224'),
 'mixed_scalar':(1795,'38260342ad1c4b0319c5779f29d20d50dd64fd69','fbf260961c4392038c810f29d6db28b9812a30b3','9e35ca7e5b5cf60fe28d754f8b18a7a16039f2f3909d7b8f2f3786e59988f2f2','hia-typed-mixed-abi-1549-20261224'),
 'nonhfa_return':(1797,'1fa2bb8da6bedeb6cc73bb158bd9410e0176500c','8d39312f0e2521d7d7302e98ad70bf623187c464','f2e37e8a8c2391a86b42c369a283e42eddbae9f1a8bf4141e3c39d182eef5d9b','hia-typed-aggregate-abi-1549-20261224'),
 'hfa_return':(1800,'6325a9490ebc651250a2843f554df890d51bb08b','96235ac771d11c4d23f04e9a8ea6b0f51069e539','f38da07136c5419d81e7f8293226db2c6d94d95a8acb2c302eeecf70dd6d13f5','hia-typed-hfa-abi-1549-20261224'),
 'hfa_input':(1805,'e4355acf9f40bd04b2b57ade2b0d97a7fec55d8f','e2d275b8be47c29f347b4488be945f454af117e0','0c56732f959a81aa4b1b94281334b06c3bbee5707cf5d898685dc22e6e61c62e','hia-typed-hfa-input-1549-20261224'),
 'nonhfa_input':(1809,'b337482ad910efb2a896cc7f938a2b85abc63973','bcdeeb526ab454564e1e8191f782e641f602604c','ebca3a9dd72e209410a9b3e3e75b680ab7c96a306dcdaa6dbb7201cd3a78f4b7','hia-typed-nonhfa-input-1549-20261224')}
FAMILIES={s:i+1 for i,s in enumerate(RAW_PIN)}
TARGETS={'x64_sysv_native':1,'a64_aapcs_qemu_guest':2}
SHAPES={s:i+1 for i,s in enumerate(('f32','f64','u64','i64','vector2f32','vector2f64','struct_f32_f32','struct_f64_f64','struct_f32_u64','struct_f64_u64','struct_u64_u64','struct_u64_i64','struct_u64_f64','struct_f32_f64'))}
KINDS={32:'f32',64:'f64',0:'u64',1:'i64'}
OPS={s:i+1 for i,s in enumerate(('add','sub','mul','div','sqrt','fma',*(f'mixed_{i}' for i in range(9)),'scalar_status_chain','q32_status_chain','f32_u64_roundtrip','f64_i64_roundtrip','f32_iq32_roundtrip','f64_uq32_roundtrip','f32_fma_vs_explicit_separate','f64_fma_vs_explicit_separate','scalar_mixed_width'))}
CAPS={'Max cpu time':[30,30],'Max address space':[256<<20,256<<20],'Max stack size':[8<<20,8<<20],'Max file size':[16<<20,16<<20],'Max open files':[32,32],'Max core file size':[0,0]}
COUNTS={'scalar':12,'vector':12,'mixed_scalar':9,'nonhfa_return':6,'hfa_return':2,'hfa_input':12,'nonhfa_input':2}
def req(p,m):
 if not p:raise ValueError(m)
def canonical(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canonical(x))
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def key(target,family,op,args,result):
 req(target in TARGETS and family in FAMILIES and op in OPS and result in SHAPES and 1<=len(args)<=3 and all(a in SHAPES for a in args),'unknown target/family/operation/physical shape/arity')
 a=[SHAPES[x] for x in args]+[0]*(3-len(args))
 return TARGETS[target]|FAMILIES[family]<<2|OPS[op]<<5|len(args)<<11|a[0]<<13|a[1]<<18|a[2]<<23|SHAPES[result]<<28
def limbs(h):
 req(type(h)==str and len(h)==64 and all(c in '0123456789abcdef' for c in h),'exact lowercase SHA256')
 return [int(h[i:i+16],16) for i in (0,16,32,48)]
def physical(f,name,r):
 if f in ('scalar','vector','hfa_input'):
  w=r['width'];n=r['arity'];req(w in (32,64) and n in (1,2,3) and name==f'f{w}_'+name.split('_',1)[1],'pair/scalar source shape');op=name.split('_',1)[1]
  req(n=={'add':2,'sub':2,'mul':2,'div':2,'sqrt':1,'fma':3}[op],'operation arity')
  a=(f'f{w}' if f=='scalar' else f'vector2f{w}' if f=='vector' else f'struct_f{w}_f{w}');count=n if f=='scalar' or w==32 else 2*n;out=1 if f=='scalar' or w==32 else 2
  return op,[a]*n,a,count,out
 s=r['physical_signature'];a=[KINDS[x] for x in s['argument_kinds']]
 if f=='mixed_scalar':return name,a,KINDS[s['result_kind']],len(a),1
 assert len(s['result_fields'])==2
 out='struct_'+'_'.join(KINDS[x] for x in s['result_fields'])
 raw_n=len(a)
 if f=='nonhfa_input':a=['struct_'+'_'.join(a)]
 return name,a,out,raw_n,2
def build(paths):
 req(set(paths)==set(RAW_PIN),'exact evidence set');rows=[];reports={}
 for f,(pr,commit,tree,expected,folder) in RAW_PIN.items():
  packed=Path(paths[f]).read_bytes();raw=gzip.decompress(packed);req(sha(raw)==expected,'exact prior terminal report '+f);x=json.loads(raw)
  req(x['core']==CORE and x['tree']==TREE and x['unified_commit']==UNIFIED and x['unified_tree']==UTREE and x['status'].endswith('_PASS') and len(x['reports'])==COUNTS[f] and not x.get('a64_guest_refusal'),'exact stock/core/actual terminal evidence '+f)
  req(set(x['ordinary_type_refusals'])=={'f32','f64','vec2f32','vec2f64','vec4f32'} and all('E_HIA_TYPE' in s for s in x['ordinary_type_refusals'].values()),'unchanged ordinary rejection')
  ref={'pr':pr,'commit':commit,'tree':tree,'path':'experiments/'+folder+'/actual/PUBLIC_REPORT.json.gz','raw_sha256':expected,'gzip_sha256':sha(packed),'git_blob':blob(packed),'ordinary_refusals_sha256':digest(x['ordinary_type_refusals'])};reports[f]=ref
  for name,r in sorted(x['reports'].items()):
   op,args,result,nraw,out=physical(f,name,r);rawp=r['raw_projection'];req(rawp['input_raw_words']==nraw and rawp['output_raw_words']==out and rawp['exports']==[f'entry{i}' for i in range(out)] and rawp['exact_inverse_source_and_Core'] and rawp['ordinary_typed_admission'] is False,'exact source/raw carrier projection')
   req(set(r['targets'])=={'x64','a64'},'exact two observed target lanes')
   for short,target in zip(('x64','a64'),TARGETS):
    t=r['targets'][short];req(t['checked_guest_exit']==0 and t['actual_typed_C_calls']>0 and t['actual_ABI_probe_calls']>0 and t['physical_A64'] is False and t['original_caps']==CAPS and len(t['modes'])==8 and 'PASS rows' in t['receipt'],'exact actual terminal target')
    req(t['raw_binding']['no_rwx'] and t['raw_binding']['nonexec_stack'] and t['adapter_binding']['no_rwx'] and t['adapter_binding']['nonexec_stack'] and len(t['adapter_binding']['relocations'])==out and all(z['executed'] is False for z in t['binding_mutations']),'exact object + refused mutants')
    row={'id':len(rows)+1,'key':key(target,f,op,args,result),'target':target,'family':f,'operation':op,'argument_shapes':args,'result_shape':result,'fixture':name,'source_sha256':sha(r['unified_typed_source'].encode()),'raw_source_sha256':rawp['generated_source_sha256'],'raw_core_sha256':rawp['generated_core_sha256'],'raw_projection_sha256':digest(rawp),'raw_input_words':nraw,'raw_output_words':out,'raw_exports':rawp['exports'],'raw_object':t['raw_binding']['object'],'adapter_object':t['adapter_binding']['object'],'adapter_packet':t['adapter_packet'],'adapter_linked_text':t['adapter_binding']['linked_text'],'linked_executable':t['linked_executable'],'target_receipt_sha256':sha(t['receipt'].encode()),'target_evidence_sha256':digest(t),'reference_fixture':r['fixture'],'reference_rows':r['reference_rows'],'actual_C_calls':t['actual_typed_C_calls'],'actual_ABI_probes':t['actual_ABI_probe_calls'],'prior_report':ref,'ordinary_admission':False,'installed':False,'physical_A64':False}
    row['contract_sha256']=digest(row);rows.append(row)
 req(len(rows)==110 and len({r['key'] for r in rows})==110 and len({r['contract_sha256'] for r in rows})==110,'unique exact keys and row hashes')
 return {'schema':'hia.contextual.physical-abi-evidence-selector.v1','core':CORE,'tree':TREE,'unified':UNIFIED,'unified_tree':UTREE,'reports':reports,'families':FAMILIES,'targets':TARGETS,'shapes':SHAPES,'operations':OPS,'key_fields':{'target':[0,2],'family':[2,3],'operation':[5,6],'arity':[11,2],'arg0':[13,5],'arg1':[18,5],'arg2':[23,5],'result':[28,5],'reserved':[33,31]},'rows':rows,'scope':'detached exact prior observed source+physical ABI evidence lookup only','refusals':['unknown target/family/operation/argument/result key','wrong full contract SHA256','ordinary typed admission','installed ABI','physical A64 qualification','arbitrary or unlisted ABI invocation','any resource or owner authority']}
def load_manifest(p):
 raw=gzip.decompress(Path(p).read_bytes());req(sha(raw)==MANIFEST_SHA,'exact immutable manifest digest');x=json.loads(raw);req(x['schema']=='hia.contextual.physical-abi-evidence-selector.v1' and x['families']==FAMILIES and x['targets']==TARGETS and x['shapes']==SHAPES and x['operations']==OPS and len(x['rows'])==110,'manifest shape')
 keys=set()
 for i,r in enumerate(x['rows'],1):
  rr=dict(r);h=rr.pop('contract_sha256');req(r['id']==i and h==digest(rr) and r['key']==key(r['target'],r['family'],r['operation'],r['argument_shapes'],r['result_shape']) and r['key'] not in keys and not r['ordinary_admission'] and not r['installed'] and not r['physical_A64'],'exact manifest row identity');keys.add(r['key'])
 return x
def source(x):
 lines=['hia-asm.v1 hepta.hia.program.v8 contextual_abi_evidence_selector','exports(select_exact)','fn select_exact(k:u64,d0:u64,d1:u64,d2:u64,d3:u64) -> (u64) effects() entry(start)','block start(k:u64,d0:u64,d1:u64,d2:u64,d3:u64)','  zero:u64 = const() {"value":0}'];last='zero'
 for r in x['rows']:
  i=r['id'];vals=[r['key'],*limbs(r['contract_sha256'])];tests=[]
  for j,(a,v) in enumerate(zip(('k','d0','d1','d2','d3'),vals)):
   c=f'c{i}_{j}';m=f'm{i}_{j}';lines += [f'  {c}:u64 = const() {{"value":{v}}}',f'  {m}:bool = compare.eq({a},{c})'];tests.append(m)
  m=tests[0]
  for j,v in enumerate(tests[1:]):
   nn=f'b{i}_{j}';lines.append(f'  {nn}:bool = bool.and({m},{v})');m=nn
  lines += [f'  rid{i}:u64 = const() {{"value":{i}}}',f'  s{i}:u64 = select({m},rid{i},{last})'];last=f's{i}'
 lines += ['  ret('+last+')','end'];return ('\n'.join(lines)+'\n').encode()
