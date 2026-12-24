"""Independent finite source equivalence and actual direct object's relative call binding.
No external symbol execution/authority or general ELF or machine refinement."""
import argparse,copy,gzip,hashlib,json,struct,sys
from pathlib import Path
def req(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
class ELF:
 def __init__(self,b,kind):
  req(b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(kind,62),'exact ELF64 x64 object/shared');self.b=b
  at=struct.unpack_from('<Q',b,40)[0];size,n,names=struct.unpack_from('<HHH',b,58);req(size==64 and 0<names<n and at+n*size<=len(b),'section extent')
  self.sec=[struct.unpack_from('<II4QII2Q',b,at+64*i) for i in range(n)];strs=self.data(self.sec[names]);self.by={self.string(strs,s[0]):s for s in self.sec};t=self.by['.text'];req(t[2]&4 and not t[2]&1,'RX text')
  self.syms=self.symbol_table('.symtab');self.defs={n:(v,sz,s) for n,i,s,v,sz in self.syms if s and i&15==2 and sz}
  if kind==3:
   po=struct.unpack_from('<Q',b,32)[0];pe,pn=struct.unpack_from('<HH',b,54);req(pe==56 and po+pe*pn<=len(b),'program headers');ph=[struct.unpack_from('<II6Q',b,po+pe*i) for i in range(pn)];req(not any(t==1 and fl&3==3 for t,fl,*_ in ph) and any(t==0x6474e551 and not fl&1 for t,fl,*_ in ph),'no RWX or executable stack')
 def data(self,s):
  req(s[4]+s[5]<=len(self.b),'section byte extent');return self.b[s[4]:s[4]+s[5]]
 @staticmethod
 def string(b,n):
  req(0<=n<len(b),'name offset');end=b.find(b'\0',n);req(end>=n,'name terminator');return b[n:end].decode()
 def symbol_table(self,name):
  s=self.by[name];req(s[9]==24 and s[5]%24==0,'symtab extent');names=self.data(self.sec[s[6]]);return [(self.string(names,n),i,ss,v,sz) for n,i,o,ss,v,sz in struct.iter_unpack('<IBBHQQ',self.data(s))]
def bind(obj,shared,expected_native_calls):
 o=ELF(obj,1);s=ELF(shared,3);text=o.data(o.by['.text']);actual=s.data(s.by['.text']);base=s.by['.text'][3];req(len(text)==len(actual) and set(o.defs)==set(s.defs)=={'mix','work32','work64','narrow','cross32','cross64'}|{'__hia_native_fn_'+str(i) for i in range(517)},'exact function inventory/text size')
 req(all(s.defs[name][0]-base==v and s.defs[name][1]==sz for name,(v,sz,_) in o.defs.items()),'exact all function extents')
 rels=list(struct.iter_unpack('<QQq',o.data(o.by['.rela.text'])));req(len(rels)==1157,'one thousand one hundred fifty-seven exact relative call sites');inv=bytearray(actual);internal=[];stubs=[];mut=[];seen=set()
 for off,info,add in rels:
  req(info&0xffffffff==4 and add==-4 and 0<off<len(text)-3 and off not in seen and text[off-1:off+4]==b'\xe8\0\0\0\0' and actual[off-1]==0xe8,'exact PLT32 call placeholder');seen.add(off)
  name=o.syms[info>>32][0];dest=base+off+4+struct.unpack_from('<i',actual,off)[0];inv[off:off+4]=text[off:off+4]
  callers=[x for x,(a,n,_) in o.defs.items() if a<=off-1<a+n];req(len(callers)==1,'call resides in exact function span')
  if name in o.defs:
   req(dest==s.defs[name][0],'resolved actual internal CALL target mismatch');internal.append({'caller':callers[0],'callee':name,'object_displacement_offset':off,'linked_target':dest})
  else:
   req(name=='abort' and s.by['.plt'][3]<=dest<s.by['.plt'][3]+s.by['.plt'][5],'expected defensive non-user abort PLT stub');stubs.append({'caller':callers[0],'symbol':name,'linked_plt_address':dest,'observed_external_call_executed':False})
 req(bytes(inv)==text and len(internal)==640 and len(stubs)==517,'exact raw/linked inverse bytes and 640 internal calls')
 for caller,callee_sequence in expected_native_calls.items():
  observed=[x['callee'] for x in sorted(internal,key=lambda x:x['object_displacement_offset']) if x['caller']==caller]
  req(observed==callee_sequence,'exact ordered native call sequence '+caller)
 req(set(x['caller'] for x in internal)=={k for k,v in expected_native_calls.items() if v},'no additional calling function')
 plt=list(struct.iter_unpack('<QQq',s.data(s.by['.rela.plt'])));dyn=s.symbol_table('.dynsym');req(len(plt)==1 and plt[0][1]&0xffffffff==7 and dyn[plt[0][1]>>32][0]=='abort','only unresolved external defensive PLT symbol')
 return {'stock_object_sha256':sha(obj),'stock_shared_sha256':sha(shared),'object_text_sha256':sha(text),'linked_text_sha256':sha(actual),'internal_calls':internal,'defensive_abort_PLT_stubs':stubs,'all_nonrelocation_text_bytes_equal':True,'module_user_source_contains_no_external_call':True,'full_machine_refinement_proved':False},s.by['.text'][4]
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def check_graph(w,typed,packet,graph,core,report):
 req(w['entry']=='app' and typed['entry']=='app' and typed['target']=='x86_64-unknown-linux-gnu','precise original target/entry')
 h=struct.unpack_from('<10Q',packet);req(h[0]==int.from_bytes(b'HIAMOD01','little') and h[1:6]==(512,517,631,634,517) and h[-1]==0,'actual graph input layout')
 pos=80
 arrays=[]
 for count,width in zip(h[1:6],(4,4,7,3,3)):
  size=count*width*8;arrays.append(list(struct.iter_unpack('<'+'Q'*width,packet[pos:pos+size])));pos+=size
 names=packet[pos:];req(len(names)==h[6],'exact name bytes extent')
 def name(at,n):req(at+n<=len(names),'name extent');return names[at:at+n].decode()
 req(name(h[7],h[8])=='app','actual entry name')
 modules=[];functions=[];imports=[];calls=[];exports=[];definition=[];origin=[]
 refs={};aliases={};public={}
 def sig(n,s):
  U='u32';V='u64'
  if s=='work32' or n.startswith('tree32_') and s=='step':p=[U];t=U
  elif s=='work64' or n.startswith('tree64_') and s=='step':p=[V];t=V
  elif s=='mix':p=[U,V];t=V
  elif s=='narrow':p=[V];t=U
  elif s=='cross32':p=[U,U];t=U
  elif s=='cross64':p=[V,V];t=V
  else:raise ValueError('unexpected exact fixture signature')
  return {'params':p,'results':[t],'effects':[],'return_loans':[None]}
 for mi,mod in enumerate(w['modules']):
  namespace=mod['core']['module'];functions_here=mod['core']['functions'];modules.append((namespace,len(functions),len(functions_here)))
  iface=typed['modules'][mi]['interface'];req(typed['modules'][mi]['core']==mod['core'] and iface['namespace']==namespace and iface['targets']==[typed['target']],'typed module input identity')
  req(iface['imports']==[{'alias':r['alias'],'namespace':r['module'],'symbol':r['symbol'],**sig(r['module'],r['symbol'])} for r in mod['imports']] and iface['exports']==[{'symbol':n,**sig(namespace,n)} for n in mod['exports']],'exact independent declared import/export signatures')
  for fi,f in enumerate(functions_here):
   idx=len(functions);functions.append((mi,f['name'],0));refs[(namespace,f['name'])]=idx;definition.append(f);origin.append((mi,fi))
   for bi,b in enumerate(f['blocks']):
    for oi,op in enumerate(b['ops']):
     if op['op']=='call':calls.append((idx,op['attrs']['function'],bi,oi))
  for item in mod['imports']:imports.append((mi,item['alias'],item['module'],item['symbol']));aliases[(mi,item['alias'])]=(item['module'],item['symbol'])
  for sym in mod['exports']:exports.append((mi,sym));public[(namespace,sym)]=refs[(namespace,sym)]
 req([(name(a,b),c,d) for a,b,c,d in arrays[0]]==modules,'all module name/extent rows')
 req([(mi,name(a,b),r) for mi,a,b,r in arrays[1]]==functions,'all function name rows')
 req([(mi,name(a,b),name(c,d),name(e,f)) for mi,a,b,c,d,e,f in arrays[2]]==imports,'all import name rows')
 req([(fi,name(a,b)) for fi,a,b in arrays[3]]==[(fi,n) for fi,n,_,_ in calls],'all call name rows')
 req([(mi,name(a,b)) for mi,a,b in arrays[4]]==exports,'all export name rows')
 target_import=[public[(n,s)] for _,_,n,s in imports]
 target_call=[]
 for fi,n,bi,oi in calls:
  mi=functions[fi][0];local=(modules[mi][0],n)
  target_call.append(refs[local] if local in refs else public[aliases[(mi,n)]])
 gh=struct.unpack_from('<8Q',graph);req(gh==(int.from_bytes(b'HIAMOR01','little'),512,517,631,634,517,0,0) and len(graph)==18416,'actual graph result extent')
 v=struct.unpack_from('<2294Q',graph,64);order=list(v[:512]);expected_exports=[public[(modules[mi][0],s)] if mi==0 else (1<<64)-1 for mi,s in exports]
 req(sorted(order)==list(range(512)) and all(order.index(next(i for i,m in enumerate(modules) if m[0]==n))<order.index(mi) for mi,_,n,_ in imports) and list(v[512:1143])==target_import and list(v[1143:1777])==target_call and list(v[1777:])==expected_exports,'independent full input/reference/result rows')
 names=['work32','work64','mix','narrow','cross32','cross64']+['f'+str(i) for i in range(6,517)];expected=copy.deepcopy(definition)
 for idx,f in enumerate(expected):f['name']=names[idx]
 actual_origins=[]
 for ci,((fi,n,bi,oi),target) in enumerate(zip(calls,target_call)):
  expected[fi]['blocks'][bi]['ops'][oi]['attrs']['function']=names[target]
  mi,local=origin[fi];pm,pf=origin[target]
  actual_origins.append({'native_call_index':ci,'native_target_function_index':target,'source_path':f'/modules/{mi}/core/functions/{local}/blocks/{bi}/ops/{oi}','linked_path':f'/functions/{fi}/blocks/{bi}/ops/{oi}','provider_source_path':f'/modules/{pm}/core/functions/{pf}','provider_linked_path':f'/functions/{target}'})
 req(core['functions']==expected and core['exports']==['work32','work64','mix','narrow','cross32','cross64'],'all source function bodies and exact materialized references')
 lr=report['actual_stock_typed_link'];req(lr['structural_origin']['calls']==actual_origins,'all exact source reference paths')
 req(lr['structural_origin']['native_graph_input_sha256']==sha(packet) and lr['structural_origin']['native_graph_result_sha256']==sha(graph),'actual graph byte pin in origin')
 req(lr['imports']==[{'namespace':modules[mi][0],'alias':a,'provider_namespace':n,'symbol':s,'native_function_index':t,'linked_name':names[t],'signature_sha256':sha(canonical(sig(n,s)))} for (mi,a,n,s),t in zip(imports,target_import)],'all exact actual provider signature hashes')
 native_calls={'__hia_native_fn_'+str(i):[] for i in range(517)}
 for (fi,_,_,_),target in zip(calls,target_call):native_calls['__hia_native_fn_'+str(fi)].append('__hia_native_fn_'+str(target))
 for i,n in enumerate(names[:6]):native_calls[n]=['__hia_native_fn_'+str(i)]
 return {'expected_ordered_native_calls':native_calls,'all_input_rows_match':True,'all_result_rows_match':True,'all_materialized_core_bodies_match':True,'exact_imports':len(imports),'exact_calls':len(calls),'exact_exports':len(exports),'module_order':order,'distinct_signature_sha256':sorted({sha(canonical(sig(n,s))) for _,_,n,s in imports}),'actual_call_origins':actual_origins}
def read_exact_artifact(d,name):
 raw=d/name;compressed=d/(name+'.gz')
 return raw.read_bytes() if raw.exists() else gzip.decompress(compressed.read_bytes())
def read_terminal(d):
 path=d/'PUBLIC_REPORT.json.gz'
 if path.exists():return gzip.decompress(path.read_bytes())
 index=json.loads((d/'PUBLIC_REPORT.index.json').read_bytes());req(index['schema']=='public-report-gzip-split.v1','exact compact report schema')
 chunks=[]
 for i,row in enumerate(index['chunks']):
  req(row['name']==f'PUBLIC_REPORT.json.gz.{i:03}','ordered original report chunks')
  b=(d/row['name']).read_bytes();req(len(b)==row['bytes'] and sha(b)==row['sha256'],'exact compact report chunk');chunks.append(b)
 b=b''.join(chunks);req(len(b)==index['gzip_bytes'] and sha(b)==index['gzip_sha256'],'exact compressed report')
 raw=gzip.decompress(b);req(len(raw)==index['report_bytes'] and sha(raw)==index['report_sha256'],'exact original terminal bytes');return raw
def main():
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--z3-package',type=Path,required=True);a=p.parse_args();sys.path.insert(0,str(a.z3_package.resolve()));import z3 as z
 req(z.get_version_string()=='4.15.4','pinned solver');d=a.output;raw=read_terminal(d);r=json.loads(raw);core=read_exact_artifact(d,'linked-core.json');obj=read_exact_artifact(d,'modules.o');shared=read_exact_artifact(d,'modules.so')
 w=read_exact_artifact(d,'original-workspace.json');typed=read_exact_artifact(d,'typed-workspace.json');packet=read_exact_artifact(d,'graph-input.bin');graph=read_exact_artifact(d,'graph-result.bin')
 req(r['status']=='ACTUAL_ORIGINAL_STOCK_PURE_512_MODULE_SINGLE_NODE_DAG_LINK_MACHINE_PASS' and r['linked_core']['sha256']==sha(core) and r['builds']['object']['binding']['artifact_sha256']==sha(obj) and r['builds']['shared']['binding']['artifact_sha256']==sha(shared) and r['source_workspace_sha256']==sha(w) and r['typed_workspace_sha256']==sha(typed) and r['graph_packet']['sha256']==sha(packet) and r['graph_result']['sha256']==sha(graph),'exact actual prior terminal artifact pins')
 x=json.loads(core);gproof=check_graph(json.loads(w),json.loads(typed),packet,graph,x,r)
 fns={f['name']:f for f in x['functions']};req(set(fns)=={'mix','work32','work64','narrow','cross32','cross64'}|{'f'+str(i) for i in range(6,517)},'exact linked Core inventory')
 def evalfn(name,arguments,active):
  req(name not in active and name in fns,'acyclic exact Core function');f=fns[name];req(len(f['params'])==len(arguments) and f['returns'] in (['u32'],['u64']) and not f['effects'] and len(f['blocks'])==1,'pure exact primitive function');b=f['blocks'][0];req(f['params']==b['params'] and b['term']['op']=='ret','block signature')
  v={p['name']:a for p,a in zip(f['params'],arguments)};req(all(a.size()==int(p['type'][1:]) for p,a in zip(f['params'],arguments)),'actual typed call signature')
  for op in b['ops']:
   req(len(op['out'])==1 and op['out'][0]['type'] in ('u32','u64'),'one pure integer result');width=int(op['out'][0]['type'][1:]);a=[v[k] for k in op['args']]
   if op['op']=='const':req(not a and set(op['attrs'])=={'value'} and type(op['attrs']['value']) is int and 773<=op['attrs']['value']<=2822,'exact constants');w=z.BitVecVal(op['attrs']['value'],width)
   elif op['op']=='int.add.wrap':req(len(a)==2 and op['attrs']=={} and all(k.size()==width for k in a),'exact wrapping add');w=a[0]+a[1]
   elif op['op']=='int.sub.wrap':req(len(a)==2 and op['attrs']=={} and all(k.size()==width for k in a),'exact wrapping subtract');w=a[0]-a[1]
   elif op['op']=='int.cast':
    req(len(a)==1 and (a[0].size(),width) in ((32,64),(64,32)) and op['attrs']=={'mode':'wrap'},'exact widening/narrowing cast')
    w=z.ZeroExt(32,a[0]) if width==64 else z.Extract(31,0,a[0])
   elif op['op']=='call':req(set(op['attrs'])=={'function'},'exact graph call');w=evalfn(op['attrs']['function'],a,active|{name})
   else:raise ValueError('unexpected pure Core op')
   req(w.size()==width,'exact result type');v[op['out'][0]['name']]=w
  return v[b['term']['values'][0]]
 u=z.BitVec('u32_input',32);w32=z.BitVec('u32_second',32);v=z.BitVec('u64_input',64);t=z.BitVec('u64_second',64);proof={}
 # Independent closed-form leaf multiplicities for two separate
 # single-function typed trees; the mixed provider is a distinct join.
 def coeff(n,bits):
  req(1<=n<=255,'oracle node index')
  d=8-n.bit_length();width=1<<d;first=n*width;last=(n+1)*width-1
  count=lambda limit:sum(max(0,min(limit,(n+1)*(1<<level)-1)-n*(1<<level)+1) for level in range(d))
  total=(first+last)*width//2
  if bits==32:
   x,y=count(63),count(7);return width+x+y,6*total+5*width+1535*x+1529*y
  x,y=count(31),count(15);return width+x+y,11*total+17*width+2800*x+2789*y
 req(coeff(1,32)==(198,255120) and coeff(1,64)==(174,400443) and coeff(2,32)==(98,113740) and coeff(3,64)==(86,219955),'exact independent root/subtree formula')
 mix=z.ZeroExt(32,u*198+255120)+v*174+400443
 formulas={'work32':([u],u*198+255120),'work64':([v],v*174+400443),'mix':([u,v],mix),'narrow':([v],z.Extract(31,0,v*174+400443)),'cross32':([u,w32],u*198+255120-(w32*98+113740)),'cross64':([v,t],v*174+400443+t*86+219955),'f6':([u,v],mix)}
 for n in range(1,256):
  a,b=coeff(n,32);formulas['f'+str(6+n)]=([u],u*a+b)
  a,b=coeff(n,64);formulas['f'+str(261+n)]=([v],v*a+b)
 for name,(args,expected) in formulas.items():
  solver=z.Solver();solver.add(evalfn(name,args,set())!=expected);req(solver.check()==z.unsat,'all input linked Core arithmetic equivalence '+name);proof[name]={'arg_bits':[a.size() for a in args],'result_bits':expected.size(),'oracle':str(expected),'counterexample':'unsat'}
 binding,off=bind(obj,shared,gproof['expected_ordered_native_calls']);mutants=[]
 for call in binding['internal_calls']:
  changed=bytearray(shared);changed[off+call['object_displacement_offset']]^=1
  try:bind(obj,bytes(changed),gproof['expected_ordered_native_calls'])
  except ValueError as exc:mutants.append({'changed_call':call,'refusal':str(exc),'executed':False})
  else:raise ValueError('mutated call target admitted')
 # Changed result reference, changed typed signature and changed source origin
 # are separate unexecuted independent verifier negative controls.
 gm=[]
 for label in ('wire_call_target','typed_import_signature','source_reference_path'):
  wc=json.loads(w);tc=json.loads(typed);gc=bytearray(graph);rc=copy.deepcopy(r)
  if label=='wire_call_target':struct.pack_into('<Q',gc,64+8*1143,3)
  elif label=='typed_import_signature':tc['modules'][0]['interface']['imports'][0]['params']=['u64']
  else:rc['actual_stock_typed_link']['structural_origin']['calls'][0]['provider_source_path']='/modules/2/core/functions/1'
  try:check_graph(wc,tc,packet,bytes(gc),x,rc)
  except ValueError as e:gm.append({'control':label,'refusal':str(e),'executed':False})
  else:raise ValueError('mutated graph contract admitted')
 out={'status':'ORIGINAL_PURE_512_MODULE_SINGLE_NODE_LINKED_CORE_AND_MACHINE_CALL_BINDING_PASS','actual_terminal_sha256':sha(raw),'linked_core_sha256':sha(core),'all_input_linked_mixed_primitive_Core_equivalence':proof,'independent_wire_contract_and_origin':gproof,'binding':binding,'independent_changed_call_controls':mutants,'independent_graph_controls':gm,'scope':'exact already observed artifact source semantics, full graph reference identities and six hundred forty internal call relocations only; no external execution or generic machine proof'}
 print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
