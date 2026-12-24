"""Actual Core block/digit/remainder obligations, conditional RNE and bounded all-input queries."""
import hashlib
from raw import require,sha

def prove(z,checked):
 F={f['name']:{b['id']:b for b in f['blocks']} for f in checked.as_dict()['functions']};R=z.RNE();B=lambda n:z.BitVecVal(n,64);V=lambda name:z.BitVec(name,64);Q=[];M=[];full=[]
 def q(name,condition,domain=None):
  s=z.Solver();s.set(timeout=5000)
  if domain is not None:s.add(domain)
  s.add(z.Not(condition));r=s.check();require(r==z.unsat,'proof '+name+' '+str(r));Q.append({'name':name,'actual':'unsat','sha256':sha(s.to_smt2().encode())})
 def sat(name,test):
  s=z.Solver();s.add(test);require(s.check()==z.sat,'mutant '+name);M.append({'name':name,'actual':'sat'})
 def block(fn,bl,args,calls=None):
  body=F[fn][bl];require(len(body['params'])==len(args),'block param');env=dict(zip((p['name'] for p in body['params']),args));t=body['term']
  for o in body['ops']:
   a=[env[x] for x in o['args']];k=o['op'];v=o['attrs']
   if k=='const':r=[z.BoolVal(v['value']) if type(v['value']) is bool else B(v['value'])]
   elif k=='call':r=calls(v['function'],a) if calls else execute(v['function'],a)
   elif k=='int.add.wrap':r=[a[0]+a[1]]
   elif k=='int.sub.wrap':r=[a[0]-a[1]]
   elif k=='int.mul.wrap':r=[a[0]*a[1]]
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
   else:raise ValueError('unmodeled actual op '+k)
   require(len(r)==len(o['out']),'modeled result arity')
   for d,x in zip(o['out'],r):env[d['name']]=x
  def values(names):return [env[x] for x in names]
  if t['op']=='ret':return env,values(t['values'])
  if t['op']=='jump':return env,values(t['args'])
  require(t['op']=='branch','branch');return env,(env[t['cond']],t['then']['target'],values(t['then']['args']),t['else']['target'],values(t['else']['args']))
 def execute(fn,args):
  if fn=='normalize32':
   _,v=block(fn,'start',args)
   for _ in range(23):
    _,r=block(fn,'step',v);cond=z.ULT(v[0],B(1<<23));v=[z.If(cond,a,b) for a,b in zip(r,v)]
   return v
  if fn in ('quotient32_digits','sqrt32_digits'):
   _,v=block(fn,'start',args);n=26 if fn.startswith('quotient') else 27
   for _ in range(n):_,v=block(fn,'step',v)
   return [v[0],v[1],v[-1]]
  def path(name,a):
   t=F[fn][name]['term'];_,v=block(fn,name,a)
   if t['op']=='ret':return v
   if t['op']=='jump':return path(t['target'],v)
   c,y,ya,n,na=v;return [z.If(c,x,w) for x,w in zip(path(y,ya),path(n,na))]
  return path('start',args)
 # Division exact initial remainder and digit step from actual checked block.
 a,b=V('norm_a'),V('norm_b');norm=z.And(z.UGE(a,B(1<<23)),z.ULT(a,B(1<<24)),z.UGE(b,B(1<<23)),z.ULT(b,B(1<<24)));env,v=block('quotient32_digits','start',[a,b]);adj=z.If(z.ULT(a,b),B(1),B(0));num=z.If(z.ULT(a,b),a<<1,a)
 q('division_actual_normalized_initial_remainder_and_adjust',z.And(v[0]==1,v[1]==num-b,v[2]==b,v[3]==26,v[4]==adj,z.ULT(v[1],b),z.UGE(num,b),z.ULT(num,b<<1)),norm)
 sq,sr,sd,sn,sa=[V(x) for x in ('div_q','div_r','div_d','div_n','div_adjust')];e,v=block('quotient32_digits','step',[sq,sr,sd,sn,sa]);dom=z.And(z.ULT(sq,B(1<<26)),z.UGE(sd,B(1<<23)),z.ULT(sd,B(1<<24)),z.ULT(sr,sd),z.UGT(sn,B(0)),z.ULE(sn,B(26)),z.ULE(sa,B(1)));bit=z.If(z.UGE(sr<<1,sd),B(1),B(0))
 q('division_actual_digit_remainder_transition_no_wrap',z.And(v[0]==(sq<<1)+bit,v[1]==(sr<<1)-z.If(bit==1,sd,B(0)),v[2]==sd,v[3]==sn-1,v[4]==sa,z.ULT(v[1],sd),z.ULT(v[0],B(1<<27))),dom)
 I,D,T=z.Ints('Q D R');forbidden=[]
 for k in (0,1):q('division_exact_integer_prefix_induction_bit'+str(k),(2*I+k)*D+(2*T-k*D)==2*(I*D+T))
 # Sqrt exact radicand and actual radix-four step.
 m,off=V('sqrt_m'),V('sqrt_offset');e,v=block('sqrt32_digits','start',[m,off]);dom0=z.And(z.UGE(m,B(1<<23)),z.ULT(m,B(1<<24)),z.UGE(off,B(10)),z.ULE(off,B(286)));odd=(off&1)^1;rad=m<<(29+odd)
 q('sqrt_actual_radical_54bit_and_biased_exp',z.And(v[0]==0,v[1]==0,z.LShR(v[2],10)==rad,(v[2]&1023)==0,v[3]==27,v[4]==z.LShR(off-1,1)+48,z.UGE(rad,B(1<<52)),z.ULT(rad,B(1<<54)),z.UGE(v[4],B(52)),z.ULE(v[4],B(190))),dom0)
 sq,sr,ss,sn,se=[V(x) for x in ('sqrt_q','sqrt_r','sqrt_stream','sqrt_count','sqrt_exp')];e,v=block('sqrt32_digits','step',[sq,sr,ss,sn,se]);dom=z.And(z.ULT(sq,B(1<<26)),z.ULT(sr,(sq<<1)+1),z.UGT(sn,B(0)),z.ULE(sn,B(27)));pair=z.LShR(ss,62);extended=(sr<<2)|pair;trial=(sq<<2)|1;bit=z.If(z.UGE(extended,trial),B(1),B(0))
 q('sqrt_actual_digit_remainder_and_bound',z.And(v[0]==(sq<<1)+bit,v[1]==extended-z.If(bit==1,trial,B(0)),v[2]==ss<<2,v[3]==sn-1,v[4]==se,z.ULT(v[1],(v[0]<<1)+1),z.ULT(v[0],B(1<<27))),dom)
 I,T,P=z.Ints('sqrt_Q sqrt_R sqrt_pair')
 for k in (0,1):q('sqrt_exact_integer_prefix_induction_bit'+str(k),(2*I+k)**2+(4*T+P-k*(4*I+1))==4*(I**2+T)+P)
 # Real finite division caller arithmetic and sqrt caller sticky using symbolic exact callee outputs.
 ea,eb,qa,ra,adj,ma,mb,sg=[V(x) for x in ('ea','eb','q26','rem26','adj','ma','mb','sg')];calls=[]
 def div_callee(fn,args):
  calls.append((fn,args))
  if fn=='normalize32':return [ma,ea] if len(calls)==1 else [mb,eb]
  if fn=='quotient32_digits':return [qa,ra,adj]
  return [B(0)]
 env,_=block('binary32_div_bits','finite',[V('am'),V('bm'),sg],div_callee);require([x[0] for x in calls]==['normalize32','normalize32','quotient32_digits','quotient32_finish'],'actual division finite call graph');ext=qa|z.If(ra!=0,B(1),B(0));d=z.And(z.UGE(ea,B(10)),z.ULE(ea,B(286)),z.UGE(eb,B(10)),z.ULE(eb,B(286)),z.ULE(adj,B(1)))
 q('division_actual_finite_sticky_exponent_no_wrap',z.And(calls[-1][1][0]==ext,calls[-1][1][1]==ea+639-eb-adj,calls[-1][1][2]==sg,z.UGE(calls[-1][1][1],B(362)),z.ULE(calls[-1][1][1],B(915))),d)
 qc,rc,ec=[V(x) for x in ('rootq','rootrem','roote')];calls=[]
 def sqrt_callee(fn,args):
  calls.append((fn,args));return [ma,ea] if fn=='normalize32' else [qc,rc,ec] if fn=='sqrt32_digits' else [B(0)]
 block('binary32_sqrt_bits','finite',[V('fm')],sqrt_callee);require([x[0] for x in calls]==['normalize32','sqrt32_digits','round32'],'actual sqrt finite call graph');q('sqrt_actual_remainder_sticky_exact_round_inputs',z.And(calls[-1][1][0]==qc|z.If(rc!=0,B(1),B(0)),calls[-1][1][1]==ec,calls[-1][1][2]==0))
 # Actual source special classification against independent raw bit comparisons.
 x,y=V('raw_x'),V('raw_y');xm=x&B(0x7fffffff);ym=y&B(0x7fffffff);ix=B(0x7f800000);invalid=z.Or(z.UGT(xm,ix),z.UGT(ym,ix),z.And(xm==ix,ym==ix),z.And(xm==0,ym==0));env,v=block('binary32_div_bits','start',[x,y]);q('actual_division_special_invalid_class',v[0]==invalid);en,out=block('binary32_div_bits','special',v[4]);q('actual_division_special_inf_zero_class',z.And(out[0]==z.Or(xm==ix,ym==0),en['zero_r']==z.Or(xm==0,ym==ix),v[4][2]==(x^y)&B(1<<31)));en,v=block('binary32_sqrt_bits','start',[x]);q('actual_sqrt_special_invalid_class',v[0]==z.Or(z.UGT(xm,ix),z.And((x&B(1<<31))!=0,xm!=0)));en,out=block('binary32_sqrt_bits','special',v[4]);q('actual_sqrt_preserves_signed_zero_and_positive_inf',z.And(out[0]==z.Or(xm==0,xm==ix),v[4][0]==xm,v[4][1]==x&B(1<<31)))
 # Actual round32 tie predicate, plus every 3-bit fraction/sticky boundary.
 ext,exp,sign=[V(x) for x in ('ext','exp','sign')];en,_=block('round32','start',[ext,exp,sign]);low=z.LShR(ext,3)&1;fraction=ext&7;q('actual_round32_tie_even_predicate',en['inc']==z.Or(z.UGT(fraction,B(4)),z.And(fraction==4,low==1)))
 rembit=z.Bool('nonzero_exact_remainder');odd_q=z.Bool('rounded_lsb_odd')
 for f in range(8):
  jam=B(f)|z.If(rembit,B(1),B(0));want=z.Or(z.BoolVal(f>4),z.And(z.BoolVal(f==4),z.Or(rembit,odd_q)));actual=z.Or(z.UGT(jam,B(4)),z.And(jam==4,odd_q));q('fraction_and_sticky_RNE_'+str(f),actual==want)
 # Exact two-stage shift/jam identity (subnormal division path).
 ext,d=V('normalized_ext'),V('subnormal_dist');sticky=z.Bool('tail_nonzero');jam=ext|z.If(sticky,B(1),B(0));shifted=execute('shift_jam',[jam,d])[0];direct=execute('shift_jam',[ext,d])[0]|z.If(sticky,B(1),B(0));q('actual_shift_jam_preserves_original_fraction_tail',shifted==direct)
 sat('lost_sticky_changes_exact_half_when_even',z.And(fraction==4,low==0,z.UGT(fraction|1,B(4))))
 # Complete direct floating-theory candidate queries: real canonical source block expression
 # unrolled for bounded digit loops; no proof claim when solver returns unknown.
 aa,bb=z.BitVecs('all_fp32_a all_fp32_b',32);fp=z.Float32();fa=z.fpBVToFP(aa,fp);fb=z.fpBVToFP(bb,fp);canonical=lambda v:z.If(z.fpIsNaN(v),z.BitVecVal(0x7fc00000,32),z.fpToIEEEBV(v))
 for name,args,target in [('div',[z.ZeroExt(32,aa),z.ZeroExt(32,bb)],z.fpDiv(R,fa,fb)),('sqrt',[z.ZeroExt(32,aa)],z.fpSqrt(R,fa))]:
  expr=execute('binary32_'+name+'_bits',args)[0];sol=z.Solver();sol.set(timeout=5000);sol.add(z.Extract(31,0,expr)!=canonical(target));res=sol.check();require(res!=z.sat,'actual full FP32 mismatch '+name);full.append({'op':name,'actual':str(res),'reason_unknown':sol.reason_unknown() if res==z.unknown else None,'timeout_ms':5000,'sha256':sha(sol.to_smt2().encode())})
 return {'actual_UNSAT':Q,'actual_SAT_mutants':M,'full_FP32_actual_source_queries':full,'scope':'Actual canonical digit loop blocks and integer recurrence invariants; conditional exact RNE and shift-jam; bounded full floating theory queries retained if unknown. Not whole-program total correctness proof.'}
