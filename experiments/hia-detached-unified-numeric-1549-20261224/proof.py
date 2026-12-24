"""Independent symbolic mixed-SSA lowering refinement conditional on exact pinned raw kernels."""
import re
from unified import FP,INT,FROM_FP,FROM_INT,INPUT,PRED,ARITH,sha,req

def prove(z,descriptor,checked,mutate=False):
 B=lambda x:z.BitVecVal(x,64);BV=lambda w:z.BitVecSort(w);uf={}
 def U(name,types,out):
  key=(name,tuple(types),out)
  if key not in uf:uf[key]=z.Function(name,*([BV(x) for x in types]+[BV(out)]))
  return uf[key]
 def cast(x,w):return z.ZeroExt(w-x.size(),x) if w>x.size() else z.Extract(w-1,0,x) if w<x.size() else x
 def ar(w,op,a):return U(f'ar_{w}_{op}',[w]*len(a),w)(*(cast(x,w) for x in a))
 def cmp(w,kind,a,b):
  # Previously proved mask is six bits, total code is two; preserve that exact semantic contract.
  size=6 if kind=='mask' else 2;return z.ZeroExt(64-size,U(f'cmp_{w}_{kind}',[w,w],size)(cast(a,w),cast(b,w)))
 def width(w,x):return U('widen' if w==32 else 'narrow',[w],64 if w==32 else 32)(cast(x,w))
 def forward(w,mode,x):return U(f'from_{w}_{mode}',[64],w)(x)
 def reverse(w,mode,field,x):return U(f'to_{w}_{mode}_{field}',[w],32 if field=='status' else 64)(cast(x,w))
 def lane_unpack(w,n,vals):return [z.Extract(31,0,vals[0]),z.Extract(63,32,vals[0])] if w==32 and n==2 else [cast(x,w) for x in vals]
 def lane_pack(w,n,vals):return [z.Concat(cast(vals[1],32),cast(vals[0],32))] if w==32 and n==2 else [cast(x,64) for x in vals]
 # Descriptor reference uses logical lanes rather than canonical raw helper routing.
 env={};types=dict(descriptor['params']);flat=[]
 for i,(p,t) in enumerate(descriptor['params']):
  args=[z.BitVec(f'p{i}_{j}',32 if t=='bits32' else 64) for j in range(INPUT[t])];flat+=args
  if t in FROM_FP:w,n,_=FP[FROM_FP[t]];env[p]=lane_unpack(w,n,args)
  else:env[p]=args
 for d,t,op,args in descriptor['rows']:
  k=op.split('.');a=[env[x] for x in args] if not op.endswith('const_bits') else []
  if op.endswith('const_bits'):
   w=FP[t][0] if t in FP else 64;r=[z.BitVecVal(v,w) for v in args]
  elif op in ('fp.from_bits','fp.to_bits','int.from_bits','int.to_bits','int.status_bits'):r=a[0]
  elif op=='int.status':r=[a[0][0]]
  elif op=='int.value_or_zero_bits':r=[a[0][1]]
  elif len(k)==3 and k[1] in ARITH:
   w,n,_=FP[t];r=[ar(w,k[1],[v[i] for v in a]) for i in range(n)]
  elif len(k)==2 and k[1] in (*PRED,'raw_total_cmp'):
   w,n,_=FP[types[args[0]]];v=B(0)
   for i in range(n):
    if k[1]=='raw_total_cmp':c=cmp(w,'total',a[0][i],a[1][i])
    else:c=z.LShR(cmp(w,'mask',a[0][i],a[1][i]),PRED[k[1]].bit_length()-1)&1
    v|=c<<(i*2 if k[1]=='raw_total_cmp' else i)
   r=[v]
  elif op in ('fp.widen.exact','fp.narrow.rne'):r=[width(FP[types[args[0]]][0],x) for x in a[0]]
  elif op in ('fp.from_integer.rne','fp.from_q32.rne'):r=[forward(FP[t][0],INT[types[args[0]]][1],a[0][0])]
  else:
   req(op in ('fp.to_integer.rne.status','fp.to_q32.rne.status'),'reference op');w=FP[types[args[0]]][0];m=INT[t[:-7]][1];r=[reverse(w,m,'status',a[0][0]),reverse(w,m,'value',a[0][0])]
  env[d]=r;types[d]=t
 want=[]
 for d,t in zip(descriptor['ret'],descriptor['returns']):
  v=env[d]
  if t in FROM_FP:w,n,_=FP[FROM_FP[t]];want+=lane_pack(w,n,v)
  else:want += [cast(x,64) for x in v]
 # Canonical wrapper actual calls are interpreted from their selected original namespace/name.
 def raw_call(target,a):
  module,fn=target[1:].split('__',1);req(module in ('f32','f64','fma64','cmp','width','int32','int64','is64'),'raw call namespace')
  if module in ('f32','f64','fma64'):
   w=32 if module=='f32' else 64;packed=fn.startswith('packed_');op='fma' if fn in ('fma32','packed_binary32_fma') or module=='fma64' else fn.split('binary'+str(w)+'_')[1].split('_bits')[0];req(op in ARITH,'raw arithmetic name');n=2 if packed else 1;vals=[lane_unpack(w,n,[x]) for x in a];return lane_pack(w,n,[ar(w,op,[v[j] for v in vals]) for j in range(n)])[0]
  if module=='cmp':
   w=int(re.search(r'binary(32|64)',fn)[1]);pair='_pair_' in fn;kind='total' if 'total' in fn else 'mask';n=2 if pair else 1;pieces=2 if w==64 and pair else 1;aa=lane_unpack(w,n,a[:pieces]);bb=lane_unpack(w,n,a[pieces:]);v=B(0)
   for i in range(n):v|=cmp(w,kind,aa[i],bb[i])<<(2*i if kind=='total' else 8*i)
   return v
  if module=='width':
   if fn=='binary32_widen_bits':return width(32,a[0])
   if fn=='binary64_narrow_bits':return cast(width(64,a[0]),64)
   if fn.startswith('binary32_pair_widen_lane'):idx=int(fn[-1]);return width(32,z.Extract(31+idx*32,idx*32,a[0]))
   req(fn=='binary64_pair_narrow_bits','width call');return z.Concat(width(64,a[1]),width(64,a[0]))
  w=32 if module=='int32' else 64
  if '_to_binary' in fn:
   mode=fn.split('_to_binary')[0].replace('i64_bits','i64');return cast(forward(w,mode,a[0]),64)
  mm=re.fullmatch(r'binary(?:32|64)_rne_(u64|i64|u64_q32|i64_q32)_(status|value|bits)',fn);req(mm,'reverse raw callee');return reverse(w,mm[1],'status' if mm[2]=='status' else 'value',a[0])
 actual={f['name']:f for f in checked.as_dict()['functions']};proofs=[];mutants=[]
 def expr(fn,mut=False):
  b=actual[fn]['blocks'][0];req(len(actual[fn]['blocks'])==1 and len(b['params'])==len(flat),'actual wrapper shape');v=dict(zip([p['name'] for p in b['params']],flat));changed=False;live=set(b['term']['values'])
  for ins in reversed(b['ops']):
   if any(o['name'] in live for o in ins['out']):live.update(ins['args'])
  for ins in b['ops']:
   a=[v[x] for x in ins['args']];k=ins['op'];at=ins['attrs'];d=ins['out'][0];w=int(d['type'][1:]);name=d['name']
   if k=='const':r=z.BitVecVal(at['value'],w)
   elif k=='int.cast':req(at=={'mode':'wrap'},'actual raw cast');r=cast(a[0],w)
   elif k=='call':
    if mut and not changed and d['name'] in live and ('_div_bits' in at['function'] or '_sub_bits' in at['function'] or 'fma' in at['function'] and len(a)==3):
     if len(a)==3:a[1],a[2]=a[2],a[1]
     else:a[0],a[1]=a[1],a[0]
     changed=True
    r=raw_call(at['function'],a)
   elif k=='bit.and':r=a[0]&a[1]
   elif k=='bit.or':r=a[0]|a[1]
   elif k=='int.shl.checked':r=a[0]<<a[1]
   elif k=='int.shr.checked':r=z.LShR(a[0],a[1])
   else:raise ValueError('unexpected actual wrapper op '+k)
   req(r.size()==w,'actual wrapper result width');v[name]=r
  req(b['term']['op']=='ret','exact wrapper return');return v[b['term']['values'][0]],changed
 for i,w in enumerate(want):
  name='entry'+str(i);a,_=expr(name);s=z.Solver();s.set(timeout=10000);s.add(a!=w);q=s.check();req(q==z.unsat,'mixed SSA conditional refinement '+descriptor['label']+' '+str(q));proofs.append({'export':name,'actual':'unsat','smt2_sha256':sha(s.to_smt2().encode())})
  if mutate:
   a,changed=expr(name,True)
   if changed:
    s=z.Solver();s.add(a!=w);q=s.check();req(q==z.sat,'actual chosen call mutation distinguishable');mutants.append({'export':name,'actual':'sat','mutant':'one noncommutative operand route swapped'})
 return proofs,mutants
