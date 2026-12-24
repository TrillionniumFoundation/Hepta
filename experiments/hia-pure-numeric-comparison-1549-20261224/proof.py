"""All-input proofs over exact straight-line Core; ordered FPA and explicit raw lexicographic total order."""
from raw import PRED,TYPES,names,sha,require

def evaluator(z,program):
 F={f['name']:f for f in program.as_dict()['functions']}
 def run(fn,args):
  f=F[fn];require(len(f['blocks'])==1,'straightline scope');b=f['blocks'][0];require(len(args)==len(b['params']),'arg arity');env=dict(zip((p['name'] for p in b['params']),args))
  for o in b['ops']:
   a=[env[v] for v in o['args']];k=o['op'];at=o['attrs'];d=o['out'][0];typ=d['type'];w=int(typ[1:]) if typ!='bool' else 0
   if k=='const':r=z.BoolVal(at['value']) if typ=='bool' else z.BitVecVal(at['value'],w)
   elif k=='call':r=run(at['function'],a)
   elif k=='int.cast':r=z.ZeroExt(w-a[0].size(),a[0]) if w>a[0].size() else z.Extract(w-1,0,a[0]) if w<a[0].size() else a[0]
   elif k=='bit.and':r=a[0]&a[1]
   elif k=='bit.or':r=a[0]|a[1]
   elif k=='bit.xor':r=a[0]^a[1]
   elif k=='bit.not':r=~a[0]
   elif k=='int.shl.checked':r=a[0]<<a[1]
   elif k=='int.shr.checked':r=z.LShR(a[0],a[1])
   elif k=='compare.eq':r=a[0]==a[1]
   elif k=='compare.ne':r=a[0]!=a[1]
   elif k=='compare.lt':r=z.ULT(*a)
   elif k=='compare.gt':r=z.UGT(*a)
   elif k=='compare.le':r=z.ULE(*a)
   elif k=='compare.ge':r=z.UGE(*a)
   elif k=='bool.or':r=z.Or(*a)
   elif k=='bool.and':r=z.And(*a)
   elif k=='bool.not':r=z.Not(*a)
   elif k=='select':r=z.If(*a)
   else:raise ValueError('actual Core unknown '+k)
   require(len(o['out'])==1 and (z.is_bool(r) if typ=='bool' else r.size()==w),'type');env[d['name']]=r
  require(b['term']['op']=='ret' and len(b['term']['values'])==1,'ret arity');return env[b['term']['values'][0]]
 return run

def specs(z,w,a,b):
 def norm(x):return z.Extract(w-1,0,x) if x.size()>w else x
 a,b=norm(a),norm(b);fp=z.Float32() if w==32 else z.Float64();x=z.fpBVToFP(a,fp);y=z.fpBVToFP(b,fp);pred={'eq':z.fpEQ(x,y),'lt':z.fpLT(x,y),'le':z.fpLEQ(x,y),'gt':z.fpGT(x,y),'ge':z.fpGEQ(x,y),'unordered':z.Or(z.fpIsNaN(x),z.fpIsNaN(y))};B=lambda n:z.BitVecVal(n,64)
 mask=B(0)
 for k,v in PRED.items():mask|=z.If(pred[k],B(v),B(0))
 s1=z.Extract(w-1,w-1,a);s2=z.Extract(w-1,w-1,b);p=23 if w==32 else 52;e1=z.Extract(w-2,p,a);e2=z.Extract(w-2,p,b);f1=z.Extract(p-1,0,a);f2=z.Extract(p-1,0,b);less_fields=z.Or(z.ULT(e1,e2),z.And(e1==e2,z.ULT(f1,f2)));greater_fields=z.Or(z.UGT(e1,e2),z.And(e1==e2,z.UGT(f1,f2)));less=z.If(s1!=s2,s1==1,z.If(s1==1,greater_fields,less_fields));total=z.If(a==b,B(1),z.If(less,B(0),B(2)))
 return pred,mask,total

def q(z,name,test,expected='unsat'):
 s=z.Solver();s.set(timeout=10000);s.add(z.Not(test) if expected=='unsat' else test);r=s.check();require(str(r)==expected,'proof '+name+' '+str(r));return {'name':name,'actual':str(r),'smt2_sha256':sha(s.to_smt2().encode())}

def raw_proofs(z,program,source,prior):
 run=evaluator(z,program);old=evaluator(z,prior);proof=[];mutants=[];B=lambda n:z.BitVecVal(n,64)
 for w in (32,64):
  a,b,c,d=[z.BitVec(f'x{w}_{i}',64) for i in range(4)];p,t,pp,pt=names(w);_,mask,total=specs(z,w,a,b);got=run(p,[a,b]);order=run(t,[a,b]);proof.append(q(z,f'fp{w}_all_input_ordered_FPA_predicates',got==mask));proof.append(q(z,f'fp{w}_all_input_raw_lexicographic_total_order',order==total))
  rev=run(t,[b,a]);proof.append(q(z,f'fp{w}_all_input_total_reversal',order+rev==2));oc=run(t,[b,c]);ac=run(t,[a,c]);proof.append(q(z,f'fp{w}_all_input_total_transitivity',z.Implies(z.And(z.ULE(order,B(1)),z.ULE(oc,B(1))),z.ULE(ac,B(1)))))
  if w==32:
   _,lo,tl=specs(z,w,a,b);_,hi,th=specs(z,w,z.LShR(a,32),z.LShR(b,32));pairargs=[a,b]
  else:
   _,lo,tl=specs(z,w,a,c);_,hi,th=specs(z,w,b,d);pairargs=[a,b,c,d]
  proof.append(q(z,f'fp{w}_all_input_pair_mask_lane_identity',run(pp,pairargs)==(lo|(hi<<8))));proof.append(q(z,f'fp{w}_all_input_pair_raw_total_lane_identity',run(pt,pairargs)==(tl|(th<<2))))
  if w==64:
   previous=old('binary64_partial_order',[a,b]);expected=z.If((got&B(32))!=0,z.BitVecVal(3,32),z.If((got&B(1))!=0,z.BitVecVal(1,32),z.If((got&B(2))!=0,z.BitVecVal(0,32),z.BitVecVal(2,32))));proof.append(q(z,'fp64_all_input_exact_prior_partial_order_reconciliation',previous==expected))
 from hepta.hia_agent_assembly import assemble_program
 for name,oldb,newb in [('signed_zero_not_equal',b'same_value:bool = bool.or(same,both_zero)',b'same_value:bool = bool.or(same,same)'),('unordered_removed',b'ordered:bool = bool.not(un)',b'ordered:bool = bool.or(un,un)'),('negative_raw_key_not_inverted',b'nk:u64 = bit.xor(x,mask)',b'nk:u64 = bit.xor(x,sign)')]:
  if oldb not in source and name=='signed_zero_not_equal':oldb=b'same_value:bool = bool.or(same,bothzero)'
  require(source.count(oldb)==2,'exact two-width mutant seam');mut=assemble_program(source.replace(oldb,newb));mrun=evaluator(z,mut);a,b=z.BitVecs('ma mb',64);target='binary64_raw_total_cmp' if name=='negative_raw_key_not_inverted' else 'binary64_predicates';mutants.append(q(z,name,mrun(target,[a,b])!=run(target,[a,b]),'sat'))
 # Canonicalizing both NaNs before a total order would erase intentional raw distinctions.
 a=z.BitVecVal(0x7f800001,64);b=z.BitVecVal(0x7fc00001,64);mutants.append(q(z,'canonicalizing_NaNs_erases_raw_total_order',run('binary32_raw_total_cmp',[a,b])!=B(1),'sat'))
 return proof,mutants

def typed_proof(z,checked,ast):
 w,n=ast['width'],ast['lanes'];p=2 if w==64 and n==2 else 1;inwidth=32 if w==32 and n==1 else 64;args=[z.BitVec(f'typed_{i}',inwidth) for i in range(2*p)];aliases=dict(ast['aliases']);idx=[ast['params'].index(aliases[x]) for x in ast['operand_order']];chunks=[args[i*p:(i+1)*p] for i in idx];B=lambda n:z.BitVecVal(n,64)
 if n==1:pairs=[(chunks[0][0],chunks[1][0])]
 elif w==32:pairs=[(chunks[0][0],chunks[1][0]),(z.LShR(chunks[0][0],32),z.LShR(chunks[1][0],32))]
 else:pairs=list(zip(*chunks))
 target=B(0)
 for lane,(a,b) in enumerate(pairs):
  pred,_,total=specs(z,w,a,b);op=ast['operation'];v=total if op=='raw_total_cmp' else z.If(pred[op],B(1),B(0));target|=v<<(2*lane if op=='raw_total_cmp' else lane)
 return q(z,ast['type']+'_'+ast['operation']+'_all_input_detached_wrapper',evaluator(z,checked)('typed_entry0',args)==target)
