"""Direct FP32 integer/Q32 proofs on actual canonical source; preserve direct solver unknown."""
from raw import require,sha,MODES,forward_name,reverse_names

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
   elif k=='compare.le':r=[z.ULE(*a)]
   elif k=='bool.and':r=[z.And(*a)]
   elif k=='bool.or':r=[z.Or(*a)]
   elif k=='bool.not':r=[z.Not(a[0])]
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

def proofs(z,checked,source):
 run,block=evaluator(z,checked);B=lambda x:z.BitVecVal(x,64);U=lambda x:z.BitVecVal(x,32);proof=[];full=[];m=z.BitVec('magnitude',64);b=z.BitVec('base',64);sign=z.BitVec('sign',64)
 def q(n,v,d=None):proof.append(proof_query(z,n,v,d,timeout=10000))
 p=run('highest_bit',[m])[0];q('actual_highest_bit_exact_nonzero',z.And(z.ULE(p,63),z.LShR(m,p)==1),m!=0)
 env,_=block('from_magnitude32','convert',[m,b,sign]);d=z.And(m!=0,z.Or(b==127,b==95),z.Or(sign==0,sign==0x80000000));right=z.If(z.UGT(p,26),p-26,B(0));left=z.If(z.UGT(p,26),B(0),26-p);rr=z.LShR(m,right);jam=rr|z.If((rr<<right)==m,B(0),B(1));ext=z.If(z.UGT(p,26),jam,m<<left)
 q('actual_forward_checked_shift_counts_and_exact_align',z.And(env['left_count']==left,env['right_count']==right,z.ULE(left,26),z.ULE(right,37),env['ext']==ext),d)
 q('actual_forward_round32_normal_domain',z.And(z.UGE(env['ext'],1<<26),z.ULT(env['ext'],1<<27),env['exp']==p+b,z.UGE(env['exp'],95),z.ULE(env['exp'],190)),d)
 q('actual_forward_left_alignment_no_lost_bits',z.LShR(env['expanded'],env['left_count'])==m,z.And(d,z.ULE(p,26)))
 x=z.BitVec('signed_input',64);sgn=z.Extract(63,63,x)==1;env,_=block('from_signed_bits32','start',[x,b]);q('actual_signed_magnitude_and_FP32_sign',z.And(env['mag']==z.If(sgn,-x,x),env['sign']==z.If(sgn,B(0x80000000),B(0))))
 q('actual_forward_zero_positive',run('from_magnitude32',[B(0),b,sign])[0]==0)
 raw=z.BitVec('raw_fp32_bits',64);scale=z.BitVec('scale',64);signed=z.Bool('signed_mode');r,ret=block('convert_pair32','start',[raw,scale,signed]);status,value=ret;sd=z.Or(scale==0,scale==32);ex=z.ZeroExt(56,z.Extract(30,23,raw));frac=z.ZeroExt(41,z.Extract(22,0,raw));neg=z.Extract(31,31,raw)==1;sig=frac|B(1<<23);lo=126-scale;mid=150-scale;high=190-scale;right=z.And(z.UGE(ex,lo),z.ULT(ex,mid));left=z.And(z.UGE(ex,mid),z.ULE(ex,high));rd=z.If(right,mid-ex,B(1));ld=z.If(left,ex-mid,B(0));iq=z.LShR(sig,rd);bias=(B(1)<<(rd-1))-1+(iq&1);rounded=z.LShR(sig+bias,rd);mag=z.If(left,sig<<ld,z.If(right,rounded,B(0)))
 q('actual_reverse_source_fields_and_exponent_partition',z.And(r['exp']==ex,r['frac']==frac,r['sig']==sig,r['negative']==neg,r['right_domain']==right,r['left_domain']==left),sd)
 q('actual_reverse_all_checked_shift_ranges',z.And(r['right_count']==rd,r['left_count']==ld,z.UGE(rd,1),z.ULE(rd,24),z.ULE(ld,40)),sd)
 q('actual_reverse_RNE_independent_additive_bias',r['mag']==mag,sd)
 q('actual_reverse_left_domain_no_overflow',z.LShR(r['larger_mag'],r['left_count'])==sig,z.And(sd,left))
 limit=z.If(signed,z.If(neg,B(1<<63),B((1<<63)-1)),B((1<<64)-1));out=z.Or(z.UGT(ex,high),z.UGT(mag,limit),z.And(z.Not(signed),neg,mag!=0));expected=z.If(ex==255,z.If(frac==0,U(2),U(1)),z.If(out,U(3),U(0)))
 q('actual_reverse_special_priority_and_post_round_range',status==expected,sd)
 q('actual_reverse_exact_status_value_selection',value==z.If(status==0,z.If(z.And(signed,neg),-r['mag'],r['mag']),B(0)),sd)
 q('reverse_below_half_including_subnormal_zero',z.And(status==0,value==0),z.And(sd,z.ULT(ex,lo)))
 q('negative_unsigned_round_to_zero_only',z.Implies(status==0,z.And(mag==0,value==0)),z.And(sd,z.Not(signed),neg))
 # Full independent FPA checks with exact power-of-two scaling. Finite forward
 # scales commute with RNE since even the smallest nonzero Q32 is normal.
 for mode,(signed0,ss) in MODES.items():
  fp=z.fpSignedToFP(z.RNE(),x,z.Float32()) if signed0 else z.fpUnsignedToFP(z.RNE(),x,z.Float32())
  if ss:fp=z.fpMul(z.RNE(),fp,z.FPVal(2.0**(-ss),z.Float32()))
  want=z.ZeroExt(32,z.fpToIEEEBV(fp));actual=run(forward_name(mode),[x])[0];full.append(proof_query(z,mode+'_forward_direct_all_input_FPA',actual==want,record_unknown=True))
  fp=z.fpBVToFP(z.Extract(31,0,raw),z.Float32());scaled=z.fpMul(z.RNE(),fp,z.FPVal(2**ss,z.Float32())) if ss else fp;rr=z.fpRoundToIntegral(z.RNE(),scaled);low=z.FPVal(-(1<<63) if signed0 else 0,z.Float32());upper=z.FPVal(1<<63 if signed0 else 1<<64,z.Float32());valid=z.And(z.fpGEQ(rr,low),z.fpLT(rr,upper));es=z.If(z.fpIsNaN(fp),U(1),z.If(z.fpIsInf(fp),U(2),z.If(valid,U(0),U(3))));ev=z.If(es==0,z.fpToSBV(z.RTZ(),rr,z.BitVecSort(64)) if signed0 else z.fpToUBV(z.RTZ(),rr,z.BitVecSort(64)),B(0));st,va=reverse_names(mode);full.append(proof_query(z,mode+'_reverse_direct_all_input_FPA_status',run(st,[raw])[0]==es,record_unknown=True));full.append(proof_query(z,mode+'_reverse_direct_all_input_FPA_value',run(va,[raw])[0]==ev,record_unknown=True))
 # Actual independently parsed source mutation controls, no machine execution.
 from hepta.hia_agent_assembly import assemble_program
 mutants=[]
 for name,old,new,fn,arg in [('forward_lost_sticky',b'contracted:u64 = call(mag,right_count) {"function":"shift_jam"}',b'contracted:u64 = int.shr.checked(mag,right_count)','u64_to_binary32_bits',B((1<<30)+65)),('reverse_ties_up',b'increment:bool = bool.or(above_half,tie_odd)',b'increment:bool = bool.or(above_half,at_half)','binary32_rne_u64_value',B(0x3f000000)),('signed_positive_limit_wrong',b'positive_limit:u64 = const() {"value":9223372036854775807}',b'positive_limit:u64 = const() {"value":9223372036854775808}','binary32_rne_i64_status',B(0x5f000000)),('negative_unsigned_zero_wrong',b'wrong_unsigned_negative:bool = bool.and(negative_unsigned,nonzero_mag)',b'wrong_unsigned_negative:bool = bool.or(negative_unsigned,negative_unsigned)','binary32_rne_u64_status',B(0x80000000))]:
  require(source.count(old)==1,'actual mutant source seam');mp=assemble_program(source.replace(old,new,1));mr,_=evaluator(z,mp);sol=z.Solver();sol.add(mr(fn,[arg])[0]!=run(fn,[arg])[0]);require(sol.check()==z.sat,'mutant '+name);mutants.append({'name':name,'actual':'sat','executed':False})
 return {'conditional_actual_UNSAT':proof,'direct_all_input_FPA_queries':full,'actual_SAT_mutants':mutants,'scope':'Actual source exact normalization/guard/sticky and quantization range/status composition; direct FPA queries separately report timeout. FP32 direct no FP64 intermediate. Whole machine/ordinary admission not proved.'}

def typed(z,checked,ast):
 m=ast['mode'];fwd=ast['forward'];B=z.BitVecSort(64);U=z.BitVecSort(32);F=z.Function('exact_forward',B,U);S=z.Function('exact_reverse_status',U,U);V=z.Function('exact_reverse_value',U,B);st,va=reverse_names(m);opaque={forward_name(m):lambda a:[z.ZeroExt(32,F(a[0]))],st:lambda a:[S(z.Extract(31,0,a[0]))],va:lambda a:[V(z.Extract(31,0,a[0]))]};run,_=evaluator(z,checked,opaque);a=z.BitVec('typed_input',64 if fwd else 32);want=[F(a)] if fwd else [S(a),V(a)];return [proof_query(z,ast['direction']+'_typed_all_raw_bits_export'+str(i),run('typed_entry'+str(i),[a])[0]==v) for i,v in enumerate(want)]
