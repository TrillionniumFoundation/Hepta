"""Source-only static HCL2 v9 fixed compiler-tool link feasibility."""
import copy,hashlib,json,struct,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
ENV='fa971350e18a14ca02ddac91454d40479f88b79071957456ec925de1cf5129c2'
OP='7c7071501e71f854b8af51b91da5b0b8c061ba246f3d5cea4d41c28c234c799b'
ENVM='native_original_author_envelope_writer';OPM='author_operation_json_fragment';ENTRY='author_fixed_json_tool'
TYPES=[6,7,7];RESULT=3;EFFECTS=14
MAGICS=[int.from_bytes(b'HIAENV01','little'),int.from_bytes(b'HIAOPJ01','little')]
def need(ok,msg):
 if not ok:raise ValueError(msg)
def entry_source():
 return f"""hia-asm.v1 hepta.hia.program.v9 {ENTRY}
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:usize = const() {{"value":8}}
  v5:bool = compare.ge(v3,v4)
  branch v5 b1(v0,v1,v2) b4()
block b1(v6:readbuf,v7:mutbuf,v8:mutbuf)
  v9:usize = const() {{"value":0}}
  v10:u64 = buffer.load.u64.le(v6,v9)
  v11:u64 = const() {{"value":{MAGICS[0]}}}
  v12:bool = compare.eq(v10,v11)
  branch v12 b2(v6,v7,v8) b3(v6,v7,v8,v10)
block b2(v13:readbuf,v14:mutbuf,v15:mutbuf)
  v16:u32 = call(v13,v14,v15) {{"function":"env_render"}}
  ret(v16)
block b3(v17:readbuf,v18:mutbuf,v19:mutbuf,v20:u64)
  v21:u64 = const() {{"value":{MAGICS[1]}}}
  v22:bool = compare.eq(v20,v21)
  branch v22 b5(v17,v18,v19) b4()
block b4()
  v23:u32 = const() {{"value":4294967295}}
  ret(v23)
block b5(v24:readbuf,v25:mutbuf,v26:mutbuf)
  v27:u32 = call(v24,v25,v26) {{"function":"op_render"}}
  ret(v27)
end
""".encode('ascii')
def packet(module,source,imports,exports):
 from hepta.hia_core_loan_module_object_native import module_packet
 p=module_packet(module,source,imports,exports)
 return b'HIACOLN2'+struct.pack('<Q',2)+p[16:]
def typed(module,name):
 from hepta.hia_core_loan_module_object_native import typed_symbol
 return typed_symbol(module,name,TYPES,RESULT,EFFECTS).replace(b'.hia_core_loan_v1.',b'.hia_core_loan_v2.',1)
def main(root,envp,opp,out):
 root,envp,opp,out=map(lambda p:Path(p).resolve(),(root,envp,opp,out));sys.path.insert(0,str(root))
 from hepta.hia_agent_assembly import _parse_assembly_document
 from hepta.hia_program import verify_program
 env,op=envp.read_bytes(),opp.read_bytes();need(H(env)==ENV and H(op)==OP,'exact original leaves')
 imports=(('env_render',ENVM,'render',TYPES,RESULT,EFFECTS),('op_render',OPM,'render',TYPES,RESULT,EFFECTS))
 sources=((ENVM,env,(),(('f0','render'),)),(OPM,op,(),(('f0','render'),)),(ENTRY,entry_source(),imports,(('f0','run'),)))
 fs=[];rows=[];exports={(m,external):m+'_'+local for m,_,_,es in sources for local,external in es}
 for module,source,im,ex in sources:
  doc=_parse_assembly_document(source);need(doc['module']==module and doc['schema']=='hepta.hia.program.v9','exact v9 source module')
  if not im:verify_program(doc)
  fns=doc['functions'];counts={'functions':len(fns),'blocks':sum(len(f['blocks']) for f in fns),'operations':sum(len(b['ops']) for f in fns for b in f['blocks']),'maximum_block_arity':max(len(b['params']) for f in fns for b in f['blocks'])}
  need(len(im)+counts['functions']<=128 and counts['blocks']<=1536 and counts['operations']<=8192 and counts['maximum_block_arity']<=16,'original native per-module bounds')
  names={f['name']:module+'_'+f['name'] for f in fns};names.update({a:exports[t,n] for a,t,n,*_ in im})
  for f in copy.deepcopy(fns):
   f['name']=names[f['name']]
   for b in f['blocks']:
    for o in b['ops']:
     if o['op']=='call':o['attrs']['function']=names[o['attrs']['function']]
   fs.append(f)
  p=packet(module,source,im,ex);need(len(p)<=1048576,'original producer input capacity')
  rows.append({'module':module,'source_sha256':H(source),'source_bytes':len(source),'packet_sha256':H(p),'packet_bytes':len(p),'counts':counts,'imports':[{'alias':a,'typed_symbol':typed(t,n).decode()} for a,t,n,*_ in im],'exports':[{'local':l,'typed_symbol':typed(module,n).decode()} for l,n in ex]})
  (out/(module+'.packet')).write_bytes(p);(out/(module+'.hepta')).write_bytes(source)
 closed={'schema':'hepta.hia.program.v9','module':'author_fixed_json_tool_closed','functions':fs};verified=verify_program(closed)
 # Complete acyclic call graph; use native original fixed per-function slot cap
 # for conservative stack bound, not measured host process usage. No alloc,
 # owner buffer or dynamic import in these leaves.
 graph={f['name']:set(o['attrs']['function'] for b in f['blocks'] for o in b['ops'] if o['op']=='call') for f in fs}
 need(all(set(f['effects'])=={'read','write','trap'} for f in fs),'fixed effect declarations')
 need(all(not o['op'].startswith(('owner.','borrow.','chain.','loan.')) and o['op'] not in ('buffer.new','buffer.try_new') for f in fs for b in f['blocks'] for o in b['ops']),'no owned allocation/transfer')
 depths={}
 def visit(v,active=()):
  need(v not in active and v in graph,'closed acyclic call graph')
  if v not in depths:depths[v]=1+max((visit(x,(*active,v)) for x in graph[v]),default=0)
  return depths[v]
 max_depth=max(visit(x) for x in graph);entry=ENTRY+'_f0';entry_depth=depths[entry]
 # Original B3 frame(w)=(actual SSA extent+2)*16+576. Add 64 bytes
 # conservative per body for return/old frame/export wrapper overhead.
 body_limit=(2048+2)*16+576+64;stack_bound=max_depth*body_limit+64
 need(stack_bound<=8*1024*1024,'original retained stack budget')
 total=sum(x['counts']['functions'] for x in rows);need(total==155 and total>128,'distinct per-module vs monolithic cap')
 proof={'status':'SOURCE_ONLY_FIXED_V9_HCL2_STATIC_LINK_PLAN','modules':rows,'closed_verified_core_sha256':verified.sha256,'closed_functions':total,'closed_call_graph_edges':sum(len(x) for x in graph.values()),'max_call_depth_bodies':max_depth,'entry_call_depth_bodies':entry_depth,'conservative_stack_bound_bytes':stack_bound,'original_stack_budget_bytes':8*1024*1024,'native_producer_caps_unchanged':True,'original_leaf_sources_unchanged':True,'packet_input_literal_magic_only':['HIAENV01','HIAOPJ01'],'entry_typed_symbol':typed(ENTRY,'run').decode(),'current_cold_admission':False,'HCL2_post_cold_qualified':False,'native_build_or_link_executed':False,'default_changed':False,'runtime_execution':False}
 (out/'PLAN.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n');print(json.dumps(proof,sort_keys=True))
if __name__=='__main__':main(*sys.argv[1:5])
