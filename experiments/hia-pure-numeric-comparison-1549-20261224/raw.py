"""Exact pure integer scalar/paired binary32/64 ordered masks and raw encoding total order."""
import hashlib
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PRED={'eq':1,'lt':2,'le':4,'gt':8,'ge':16,'unordered':32}
TYPES={'f32':(32,1,'bits32'),'f64':(64,1,'bits64'),'vec2f32':(32,2,'bits2x32'),'vec2f64':(64,2,'bits2x64')}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,y):
 if not x:raise ValueError(y)
def names(w):return f'binary{w}_predicates',f'binary{w}_raw_total_cmp',f'binary{w}_pair_predicates',f'binary{w}_pair_raw_total_cmp'
def generate():
 exports=[v for w in (32,64) for v in names(w)];lines=['hia-asm.v1 hepta.hia.program.v8 binary_numeric_compare','exports('+','.join(exports)+')']
 for w in (32,64):
  sign=1<<(w-1);mask=(1<<w)-1;inf=0x7f800000 if w==32 else 0x7ff0000000000000;mag=sign-1;key=f'key{w}'
  lines += [f'fn {key}(a:u64) -> (u64) effects() entry(start)','block start(a:u64)',f'  mask:u64 = const() {{"value":{mask}}}',f'  sign:u64 = const() {{"value":{sign}}}','  zero:u64 = const() {"value":0}','  x:u64 = bit.and(a,mask)','  s:u64 = bit.and(x,sign)','  neg:bool = compare.ne(s,zero)','  nk:u64 = bit.xor(x,mask)','  pk:u64 = bit.xor(x,sign)','  k:u64 = select(neg,nk,pk)','  ret(k)','end']
  pred,total,pairpred,pairtotal=names(w)
  lines += [f'fn {pred}(a:u64,b:u64) -> (u64) effects() entry(start)','block start(a:u64,b:u64)',f'  mask:u64 = const() {{"value":{mask}}}',f'  magmask:u64 = const() {{"value":{mag}}}',f'  inf:u64 = const() {{"value":{inf}}}','  zero:u64 = const() {"value":0}','  x:u64 = bit.and(a,mask)','  y:u64 = bit.and(b,mask)','  xm:u64 = bit.and(x,magmask)','  ym:u64 = bit.and(y,magmask)','  xn:bool = compare.gt(xm,inf)','  yn:bool = compare.gt(ym,inf)','  un:bool = bool.or(xn,yn)','  ordered:bool = bool.not(un)','  xz:bool = compare.eq(xm,zero)','  yz:bool = compare.eq(ym,zero)','  bothzero:bool = bool.and(xz,yz)','  same:bool = compare.eq(x,y)','  same_value:bool = bool.or(same,bothzero)','  equal:bool = bool.and(ordered,same_value)','  not_equal:bool = bool.not(same_value)','  strict:bool = bool.and(ordered,not_equal)',f'  xkey:u64 = call(x) {{"function":"{key}"}}',f'  ykey:u64 = call(y) {{"function":"{key}"}}','  raw_lt:bool = compare.lt(xkey,ykey)','  raw_gt:bool = compare.gt(xkey,ykey)','  lt:bool = bool.and(strict,raw_lt)','  gt:bool = bool.and(strict,raw_gt)','  le:bool = bool.or(lt,equal)','  ge:bool = bool.or(gt,equal)']
  vals=[]
  for v,flag in PRED.items():
   cond={'eq':'equal','unordered':'un'}.get(v,v);lines += [f'  c_{v}:u64 = const() {{"value":{flag}}}',f'  v_{v}:u64 = select({cond},c_{v},zero)'];vals.append('v_'+v)
  a=vals[0]
  for i,v in enumerate(vals[1:]):lines.append(f'  r{i}:u64 = bit.or({a},{v})');a=f'r{i}'
  lines+=['  ret('+a+')','end',f'fn {total}(a:u64,b:u64) -> (u64) effects() entry(start)','block start(a:u64,b:u64)',f'  ka:u64 = call(a) {{"function":"{key}"}}',f'  kb:u64 = call(b) {{"function":"{key}"}}','  less:bool = compare.lt(ka,kb)','  equal:bool = compare.eq(ka,kb)','  zero:u64 = const() {"value":0}','  one:u64 = const() {"value":1}','  two:u64 = const() {"value":2}','  ne:u64 = select(less,zero,two)','  r:u64 = select(equal,one,ne)','  ret(r)','end']
  for fn,callee,off in ((pairpred,pred,8),(pairtotal,total,2)):
   sig='a:u64,b:u64' if w==32 else 'a0:u64,a1:u64,b0:u64,b1:u64';lines += [f'fn {fn}({sig}) -> (u64) effects(trap) entry(start)',f'block start({sig})']
   if w==32:
    lines += ['  shift:u64 = const() {"value":32}','  a1:u64 = int.shr.checked(a,shift)','  b1:u64 = int.shr.checked(b,shift)'];lo='a,b';hi='a1,b1'
   else:lo='a0,b0';hi='a1,b1'
   lines += [f'  low:u64 = call({lo}) {{"function":"{callee}"}}',f'  high:u64 = call({hi}) {{"function":"{callee}"}}',f'  off:u64 = const() {{"value":{off}}}','  highbits:u64 = int.shl.checked(high,off)','  result:u64 = bit.or(low,highbits)','  ret(result)','end']
 return ('\n'.join(lines)+'\n').encode()
