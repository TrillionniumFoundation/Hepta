"""True-width FP32 division/sqrt composition over unchanged prior raw source."""
import hashlib
PRIOR='98fa1f205048f978a22f57b5c31cdb58862d197b';PRIOR_SOURCE_SHA='01cb60a33a5fca09c8e0a09b41d8a128ac8832d65f9784d456e58bc885032466';PRIOR_CORE_SHA='3500f096a38349aac7ce21f3b5067c982fde2db43012a8f045f63fac0a00ae89'
MORE=r'''fn quotient32_digits(a:u64,b:u64) -> (u64,u64,u64) effects(trap) entry(start)
block start(a:u64,b:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  count:u64 = const() {"value":26}
  lower:bool = compare.lt(a,b)
  twice:u64 = int.shl.checked(a,one)
  numerator:u64 = select(lower,twice,a)
  adjust:u64 = select(lower,one,zero)
  remainder:u64 = int.sub.wrap(numerator,b)
  jump loop(one,remainder,b,count,adjust)
block loop(q:u64,r:u64,den:u64,n:u64,adj:u64)
  zero_l:u64 = const() {"value":0}
  more:bool = compare.ne(n,zero_l)
  branch more step(q,r,den,n,adj) done(q,r,adj)
block step(sq:u64,sr:u64,sd:u64,sn:u64,sa:u64)
  zero_s:u64 = const() {"value":0}
  one_s:u64 = const() {"value":1}
  doubled:u64 = int.shl.checked(sr,one_s)
  enough:bool = compare.ge(doubled,sd)
  sub:u64 = int.sub.wrap(doubled,sd)
  next_r:u64 = select(enough,sub,doubled)
  bit:u64 = select(enough,one_s,zero_s)
  q2:u64 = int.shl.checked(sq,one_s)
  next_q:u64 = bit.or(q2,bit)
  next_n:u64 = int.sub.wrap(sn,one_s)
  jump loop(next_q,next_r,sd,next_n,sa)
block done(dq:u64,dr:u64,da:u64)
  ret(dq,dr,da)
end
fn quotient32_finish(ext:u64,e:u64,sign:u64) -> (u64) effects(trap) entry(start)
block start(ext:u64,e:u64,sign:u64)
  first:u64 = const() {"value":513}
  under:bool = compare.lt(e,first)
  branch under denormal(ext,e,sign) upper(ext,e,sign)
block denormal(uext:u64,ue:u64,usg:u64)
  first_u:u64 = const() {"value":513}
  one_u:u64 = const() {"value":1}
  distance:u64 = int.sub.wrap(first_u,ue)
  shifted:u64 = call(uext,distance) {"function":"shift_jam"}
  r:u64 = call(shifted,one_u,usg) {"function":"round32"}
  ret(r)
block upper(x:u64,xe:u64,xs:u64)
  limit:u64 = const() {"value":767}
  overflow:bool = compare.ge(xe,limit)
  branch overflow infinite(xs) pack(x,xe,xs)
block infinite(isg:u64)
  inf:u64 = const() {"value":2139095040}
  result_inf:u64 = bit.or(inf,isg)
  ret(result_inf)
block pack(px:u64,pe:u64,ps:u64)
  bias:u64 = const() {"value":512}
  efield:u64 = int.sub.wrap(pe,bias)
  result:u64 = call(px,efield,ps) {"function":"round32"}
  ret(result)
end
fn binary32_div_bits(a:u64,b:u64) -> (u64) effects(trap) entry(start)
block start(a:u64,b:u64)
  signmask:u64 = const() {"value":2147483648}
  magmask:u64 = const() {"value":2147483647}
  inf:u64 = const() {"value":2139095040}
  zero:u64 = const() {"value":0}
  am:u64 = bit.and(a,magmask)
  bm:u64 = bit.and(b,magmask)
  signs:u64 = bit.xor(a,b)
  sign:u64 = bit.and(signs,signmask)
  an:bool = compare.gt(am,inf)
  bn:bool = compare.gt(bm,inf)
  ai:bool = compare.eq(am,inf)
  bi:bool = compare.eq(bm,inf)
  az:bool = compare.eq(am,zero)
  bz:bool = compare.eq(bm,zero)
  anynan:bool = bool.or(an,bn)
  bothinf:bool = bool.and(ai,bi)
  bothzero:bool = bool.and(az,bz)
  invalid0:bool = bool.or(anynan,bothinf)
  invalid:bool = bool.or(invalid0,bothzero)
  branch invalid nan() special(am,bm,sign,ai,bi,az,bz)
block nan()
  n:u64 = const() {"value":2143289344}
  ret(n)
block special(am_s:u64,bm_s:u64,sg:u64,ai_s:bool,bi_s:bool,az_s:bool,bz_s:bool)
  infinite_r:bool = bool.or(ai_s,bz_s)
  zero_r:bool = bool.or(az_s,bi_s)
  branch infinite_r infinite(sg) zerocheck(am_s,bm_s,sg,zero_r)
block infinite(i:u64)
  infinity:u64 = const() {"value":2139095040}
  rinf:u64 = bit.or(infinity,i)
  ret(rinf)
block zerocheck(zam:u64,zbm:u64,zsg:u64,zz:bool)
  branch zz zeroresult(zsg) finite(zam,zbm,zsg)
block zeroresult(z:u64)
  ret(z)
block finite(fa:u64,fb:u64,fs:u64)
  zero_f:u64 = const() {"value":0}
  one_f:u64 = const() {"value":1}
  bias_f:u64 = const() {"value":639}
  ma:u64,ea:u64 = call(fa) {"function":"normalize32"}
  mb:u64,eb:u64 = call(fb) {"function":"normalize32"}
  q:u64,rem:u64,adjust:u64 = call(ma,mb) {"function":"quotient32_digits"}
  lost:bool = compare.ne(rem,zero_f)
  sticky:u64 = select(lost,one_f,zero_f)
  ext:u64 = bit.or(q,sticky)
  e0:u64 = int.add.wrap(ea,bias_f)
  e1:u64 = int.sub.wrap(e0,eb)
  e:u64 = int.sub.wrap(e1,adjust)
  r:u64 = call(ext,e,fs) {"function":"quotient32_finish"}
  ret(r)
end
fn sqrt32_digits(m:u64,offset:u64) -> (u64,u64,u64) effects(trap) entry(start)
block start(m:u64,offset:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  base_shift:u64 = const() {"value":39}
  bias:u64 = const() {"value":48}
  iterations:u64 = const() {"value":27}
  parity:u64 = bit.and(offset,one)
  odd:u64 = bit.xor(parity,one)
  shift:u64 = int.add.wrap(base_shift,odd)
  stream:u64 = int.shl.checked(m,shift)
  offset_sub:u64 = int.sub.wrap(offset,one)
  half:u64 = int.shr.checked(offset_sub,one)
  e:u64 = int.add.wrap(half,bias)
  jump loop(zero,zero,stream,iterations,e)
block loop(q:u64,r:u64,stream_l:u64,n:u64,ex:u64)
  zero_l:u64 = const() {"value":0}
  more:bool = compare.ne(n,zero_l)
  branch more step(q,r,stream_l,n,ex) done(q,r,ex)
block step(sq:u64,sr:u64,ss:u64,sn:u64,se:u64)
  one_s:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  sixty_two:u64 = const() {"value":62}
  zero_s:u64 = const() {"value":0}
  pair:u64 = int.shr.checked(ss,sixty_two)
  next_stream:u64 = int.shl.checked(ss,two)
  r4:u64 = int.shl.checked(sr,two)
  extended:u64 = bit.or(r4,pair)
  q4:u64 = int.shl.checked(sq,two)
  trial:u64 = bit.or(q4,one_s)
  enough:bool = compare.ge(extended,trial)
  sub:u64 = int.sub.wrap(extended,trial)
  next_r:u64 = select(enough,sub,extended)
  bit:u64 = select(enough,one_s,zero_s)
  q2:u64 = int.shl.checked(sq,one_s)
  next_q:u64 = bit.or(q2,bit)
  next_n:u64 = int.sub.wrap(sn,one_s)
  jump loop(next_q,next_r,next_stream,next_n,se)
block done(dq:u64,dr:u64,de:u64)
  ret(dq,dr,de)
end
fn binary32_sqrt_bits(a:u64) -> (u64) effects(trap) entry(start)
block start(a:u64)
  signmask:u64 = const() {"value":2147483648}
  magmask:u64 = const() {"value":2147483647}
  inf:u64 = const() {"value":2139095040}
  zero:u64 = const() {"value":0}
  sign:u64 = bit.and(a,signmask)
  mag:u64 = bit.and(a,magmask)
  nz:bool = compare.ne(mag,zero)
  neg:bool = compare.ne(sign,zero)
  neg_nonzero:bool = bool.and(neg,nz)
  nan:bool = compare.gt(mag,inf)
  invalid:bool = bool.or(neg_nonzero,nan)
  branch invalid nanresult() special(mag,sign)
block nanresult()
  n:u64 = const() {"value":2143289344}
  ret(n)
block special(m:u64,sg:u64)
  zero_s:u64 = const() {"value":0}
  inf_s:u64 = const() {"value":2139095040}
  z:bool = compare.eq(m,zero_s)
  i:bool = compare.eq(m,inf_s)
  finish:bool = bool.or(z,i)
  branch finish unchanged(m,sg) finite(m)
block unchanged(um:u64,usg:u64)
  r:u64 = bit.or(um,usg)
  ret(r)
block finite(fm:u64)
  zero_f:u64 = const() {"value":0}
  one_f:u64 = const() {"value":1}
  sig:u64,offset:u64 = call(fm) {"function":"normalize32"}
  q:u64,remainder:u64,e:u64 = call(sig,offset) {"function":"sqrt32_digits"}
  lost:bool = compare.ne(remainder,zero_f)
  sticky:u64 = select(lost,one_f,zero_f)
  ext:u64 = bit.or(q,sticky)
  result:u64 = call(ext,e,zero_f) {"function":"round32"}
  ret(result)
end
fn packed_binary32_div_bits(a:u64,b:u64) -> (u64) effects(trap) entry(start)
block start(a:u64,b:u64)
  shift:u64 = const() {"value":32}
  a1:u64 = int.shr.checked(a,shift)
  b1:u64 = int.shr.checked(b,shift)
  lo:u64 = call(a,b) {"function":"binary32_div_bits"}
  hi:u64 = call(a1,b1) {"function":"binary32_div_bits"}
  high:u64 = int.shl.checked(hi,shift)
  r:u64 = bit.or(lo,high)
  ret(r)
end
fn packed_binary32_sqrt_bits(a:u64) -> (u64) effects(trap) entry(start)
block start(a:u64)
  shift:u64 = const() {"value":32}
  a1:u64 = int.shr.checked(a,shift)
  lo:u64 = call(a) {"function":"binary32_sqrt_bits"}
  hi:u64 = call(a1) {"function":"binary32_sqrt_bits"}
  high:u64 = int.shl.checked(hi,shift)
  r:u64 = bit.or(lo,high)
  ret(r)
end
'''
NEW=('quotient32_digits','quotient32_finish','binary32_div_bits','sqrt32_digits','binary32_sqrt_bits','packed_binary32_div_bits','packed_binary32_sqrt_bits')
EXPORTS=('binary32_div_bits','binary32_sqrt_bits','packed_binary32_div_bits','packed_binary32_sqrt_bits')
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,y):
 if not x:raise ValueError(y)
def construct(base):
 from hepta.hia_agent_assembly import assemble_program
 require(sha(base)==PRIOR_SOURCE_SHA,'exact previous raw source');orig=assemble_program(base);require(sha(orig.canonical_bytes)==PRIOR_CORE_SHA,'exact previous raw Core');lines=base.decode().splitlines();lines[1]=lines[1][:-1]+','+','.join(EXPORTS)+')';raw=('\n'.join(lines)+'\n'+MORE).encode();checked=assemble_program(raw);old={f['name']:f for f in orig.as_dict()['functions']};new={f['name']:f for f in checked.as_dict()['functions']};require(len(old)==16 and all(new.get(k)==v for k,v in old.items()) and set(new)-set(old)==set(NEW),'exact previous body identity');return raw,checked
