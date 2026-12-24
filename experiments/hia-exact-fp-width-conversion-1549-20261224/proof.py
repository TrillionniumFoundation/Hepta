"""All-input width-cast checks on the actual canonical source; exact typed routing separately."""
from raw import require,sha

def evaluator(z,program,opaque=None):
 F={f['name']:{b['id']:b for b in f['blocks']} for f in program.as_dict()['functions']};B=lambda x:z.BitVecVal(x,64)
 def block(fn,bl,args):
  b=F[fn][bl];require(len(b['params'])==len(args),'block params');env=dict(zip((p['name'] for p in b['params']),args));t=b['term']
  for o in b['ops']:
   a=[env[v] for v in o['args']];k=o['op'];attrs=o['attrs'];d=o['out'][0];typ=d['type'];w=int(typ[1:]) if typ!='bool' else 0
   if k=='const':r=[z.BoolVal(attrs['value']) if typ=='bool' else z.BitVecVal(attrs['value'],w)]
   elif k=='call':r=execute(attrs['function'],a)
   elif k=='int.cast':r=[z.ZeroExt(w-a[0].size(),a[0]) if w>a[0].size() else z.Extract(w-1,0,a[0]) if w<a[0].size() else a[0]]
   elif k=='int.add.wrap':r=[a[0]+a[1]]
   elif k=='int.sub.wrap':r=[a[0]-a[1]]
   elif k=='int.shl.checked':r=[a[0]<<a[1]]
   elif k=='int.shr.checked':r=[z.LShR(a[0],a[1])]
   elif k=='bit.and':r=[a[0]&a[1]]
   elif k=='bit.or':r=[a[0]|a[1]]
   elif k=='bit.xor':r=[a[0]^a[1]]
   elif k=='compare.eq':r=[a[0]==a[1]]
   elif k=='compare.ne':r=[a[0]!=a[1]]
   elif k=='compare.lt':r=[z.ULT(*a)]
   elif k=='compare.gt':r=[z.UGT(*a)]
   elif k=='compare.ge':r=[z.UGE(*a)]
   elif k=='bool.and':r=[z.And(*a)]
   elif k=='bool.or':r=[z.Or(*a)]
   elif k=='select':r=[z.If(*a)]
   else:raise ValueError('unknown actual canonical operation '+k)
   require(len(r)==len(o['out']),'result arity')
   for x,y in zip(o['out'],r):env[x['name']]=y
  def values(v):return [env[x] for x in v]
  if t['op']=='ret':return env,values(t['values'])
  if t['op']=='jump':return env,values(t['args'])
  require(t['op']=='branch','actual branch');return env,(env[t['cond']],t['then']['target'],values(t['then']['args']),t['else']['target'],values(t['else']['args']))
 def execute(fn,args):
  if opaque and fn in opaque:return opaque[fn](args)
  if fn=='normalize32':
   _,v=block(fn,'start',args)
   for _ in range(23):
    en,c=block(fn,'loop',v);_,r=block(fn,'step',v);v=[z.If(c[0],x,y) for x,y in zip(r,v)]
   return v
  def path(bl,aa):
   t=F[fn][bl]['term'];_,v=block(fn,bl,aa)
   if t['op']=='ret':return v
   if t['op']=='jump':return path(t['target'],v)
   c,y,ya,n,na=v;return [z.If(c,x,w) for x,w in zip(path(y,ya),path(n,na))]
  return path('start',args)
 return execute,block

def proof_query(z,name,expr,dom=None,timeout=5000,record_unknown=False):
 s=z.Solver();s.set(timeout=timeout)
 if dom is not None:s.add(dom)
 s.add(z.Not(expr));r=s.check();require(r!=z.sat,'all-input counterexample '+name)
 if not record_unknown:require(r==z.unsat,'unproved '+name+' '+str(r))
 return {'name':name,'actual':str(r),'unknown_reason':s.reason_unknown() if r==z.unknown else None,'timeout_ms':timeout,'sha256':sha(s.to_smt2().encode())}

def proofs(z,checked,src):
 run,block=evaluator(z,checked);B=lambda x:z.BitVecVal(x,64);x=z.BitVec('raw_fp32_input',64);y=z.BitVec('raw_fp64_input',64);q=[];part=[];direct=[];mut=[]
 def fpa(w,v):
  if w==32:
   fp=z.fpBVToFP(z.Extract(31,0,v),z.Float32());r=z.fpToFP(z.RNE(),fp,z.Float64());return z.If(z.fpIsNaN(r),B(0x7ff8000000000000),z.fpToIEEEBV(r))
  fp=z.fpBVToFP(v,z.Float64());r=z.fpToFP(z.RNE(),fp,z.Float32());return z.ZeroExt(32,z.If(z.fpIsNaN(r),z.BitVecVal(0x7fc00000,32),z.fpToIEEEBV(r)))
 for w,a,name in [(32,x,'binary32_widen_bits'),(64,y,'binary64_narrow_bits')]:
  actual=run(name,[a])[0];want=fpa(w,a);test=actual==want;d=proof_query(z,name+'_direct_all_input_FPA',test,record_unknown=True);direct.append(d)
  if d['actual']=='unsat':continue
  if w==32:
   exp=z.Extract(30,23,a);frac=z.Extract(22,0,a);regions=[('zero',z.And(exp==0,frac==0)),('special',exp==255),('normal',z.And(z.UGT(exp,0),z.ULT(exp,255))),('subnormal',z.And(exp==0,frac!=0))]
  else:
   exp=z.Extract(62,52,a);regions=[('below_half',z.ULT(exp,873)),('subnormal_round',z.And(z.UGE(exp,873),z.ULT(exp,897))),('normal_round',z.And(z.UGE(exp,897),z.ULT(exp,1151))),('overflow',z.And(z.UGE(exp,1151),z.ULT(exp,2047))),('special',exp==2047)]
  proof_domains=[]
  for label,dom in regions:
   rr=proof_query(z,name+'_'+label,test,dom,record_unknown=True);part.append(rr)
   if rr['actual']=='unsat':proof_domains.append(dom);continue
   if w==32 and label=='subnormal':
    for i in range(23):
     sub=z.And(dom,z.UGE(frac,1<<i),z.ULT(frac,1<<(i+1))) if i<22 else z.And(dom,z.UGE(frac,1<<i));part.append(proof_query(z,name+'_subnormal_leading_bit_'+str(i),test,sub));proof_domains.append(sub)
   elif w==64 and label in ('subnormal_round','normal_round'):
    starts=range(873,897) if label=='subnormal_round' else range(897,1151)
    for e in starts:
     sub=z.And(dom,exp==e);part.append(proof_query(z,name+'_exponent_'+str(e),test,sub));proof_domains.append(sub)
   else:raise ValueError('unresolved proof partition '+label)
  q.append(proof_query(z,name+'_proven_partition_covers_all_inputs',z.Or(*proof_domains)))
 # Exact raw pair layout and typed wrapper composition, using abstract width functions
 # whose semantic equivalence was established above.
 U=z.Function('widen_exact_FP32_bits',z.BitVecSort(32),z.BitVecSort(64));D=z.Function('narrow_RNE_FP64_bits',z.BitVecSort(64),z.BitVecSort(32));opaque={'binary32_widen_bits':lambda a:[U(z.Extract(31,0,a[0]))],'binary64_narrow_bits':lambda a:[z.ZeroExt(32,D(a[0]))]};rr,_=evaluator(z,checked,opaque);q.append(proof_query(z,'pair_widen_lane0_all_raw_bits',rr('binary32_pair_widen_lane0',[x])[0]==U(z.Extract(31,0,x))));q.append(proof_query(z,'pair_widen_lane1_all_raw_bits',rr('binary32_pair_widen_lane1',[x])[0]==U(z.Extract(63,32,x))));q.append(proof_query(z,'pair_narrow_lane_packing_all_raw_bits',rr('binary64_pair_narrow_bits',[x,y])[0]==z.Concat(D(y),D(x))))
 # Actual source mutants: changed biased exponent or missing guard/sticky; never machine execute.
 from hepta.hia_agent_assembly import assemble_program
 for name,old,new,fn,arg in [('wrong_widen_bias',b'bias_n:u64 = const() {"value":896}',b'bias_n:u64 = const() {"value":895}','binary32_widen_bits',B(0x3f800000)),('wrong_narrow_shift',b'dist_n:u64 = const() {"value":26}',b'dist_n:u64 = const() {"value":27}','binary64_narrow_bits',B(0x3ff0000000000000)),('lost_sticky_at_midpoint',b'ext_n:u64 = call(ns,dist_n) {"function":"shift_jam"}',b'ext_n:u64 = int.shr.checked(ns,dist_n)','binary64_narrow_bits',B(0x3ff0000010000001))]:
  require(src.count(old)==1,'mutant seam');mp=assemble_program(src.replace(old,new,1));mr,_=evaluator(z,mp);s=z.Solver();s.add(mr(fn,[arg])[0]!=run(fn,[arg])[0]);require(s.check()==z.sat,'actual width mutation not detected '+name);mut.append({'name':name,'actual':'sat','executed':False})
 return {'direct':direct,'partition_checks':part,'additional_proofs':q,'mutants':mut,'all_input_covered':True,'scope':'Actual canonical width semantic equivalence to direct FPA either whole query or exhaustive proven partition; pair mapping with abstract exact casts. Not full machine proof.'}

def typed(z,checked,ast):
 B=lambda n:z.BitVecVal(n,64);U=z.Function('typed_widen_exact',z.BitVecSort(32),z.BitVecSort(64));D=z.Function('typed_narrow_RNE',z.BitVecSort(64),z.BitVecSort(32));opaque={'binary32_widen_bits':lambda a:[U(z.Extract(31,0,a[0]))],'binary64_narrow_bits':lambda a:[z.ZeroExt(32,D(a[0]))]};run,_=evaluator(z,checked,opaque);d=ast['direction'];a=z.BitVec('a',32 if d=='f32_to_f64' else 64);b=z.BitVec('b',64)
 if d=='f32_to_f64':args=[a];want=[U(a)]
 elif d=='f64_to_f32':args=[a];want=[D(a)]
 elif d=='vec2f32_to_vec2f64':args=[a];want=[U(z.Extract(31,0,a)),U(z.Extract(63,32,a))]
 else:args=[a,b];want=[z.Concat(D(b),D(a))]
 return [proof_query(z,d+'_typed_export'+str(i)+'_all_carrier_bits',run('typed_entry'+str(i),args)[0]==v) for i,v in enumerate(want)]
