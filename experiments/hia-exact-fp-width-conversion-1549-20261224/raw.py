"""Exact raw binary32/binary64 width conversion, one RNE narrowing."""
import hashlib,re
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';PRIOR='e741a8a2c78a9b4d063863fb3c5952c7978bcdbe';BASE_SHA='97d45e35d22911fc6ab3eb415a05c941ae2296302821258fec09e68736c1a7ed';BASE_CORE='264c66f184972402445f8b60149c7d061eb1de19a75d802c07bc6f195463506c'
HELPERS=('normalize32','floor64','shift_jam','round32');EXPORTS=('binary32_widen_bits','binary64_narrow_bits','binary32_pair_widen_lane0','binary32_pair_widen_lane1','binary64_pair_narrow_bits')
SOURCE=r'''fn widen32_pack(sig:u64,ex:u64,sign:u64) -> (u64) effects(trap) entry(start)
block start(sig:u64,ex:u64,sign:u64)
  fracmask:u64 = const() {"value":8388607}
  e_shift:u64 = const() {"value":52}
  f_shift:u64 = const() {"value":29}
  frac:u64 = bit.and(sig,fracmask)
  shifted:u64 = int.shl.checked(frac,f_shift)
  ebits:u64 = int.shl.checked(ex,e_shift)
  body:u64 = bit.or(shifted,ebits)
  result:u64 = bit.or(body,sign)
  ret(result)
end
fn binary32_widen_bits(a:u64) -> (u64) effects(trap) entry(start)
block start(a:u64)
  smask:u64 = const() {"value":2147483648}
  mmask:u64 = const() {"value":2147483647}
  inf:u64 = const() {"value":2139095040}
  shift:u64 = const() {"value":32}
  zero:u64 = const() {"value":0}
  mag:u64 = bit.and(a,mmask)
  sb:u64 = bit.and(a,smask)
  sign:u64 = int.shl.checked(sb,shift)
  nan:bool = compare.gt(mag,inf)
  i:bool = compare.eq(mag,inf)
  z:bool = compare.eq(mag,zero)
  branch nan nanresult() special(mag,sign,i,z)
block nanresult()
  canonical:u64 = const() {"value":9221120237041090560}
  ret(canonical)
block special(m:u64,s:u64,isinf:bool,iszero:bool)
  branch isinf infinity(s) zerocheck(m,s,iszero)
block infinity(si:u64)
  inf64:u64 = const() {"value":9218868437227405312}
  ri:u64 = bit.or(inf64,si)
  ret(ri)
block zerocheck(zm:u64,zs:u64,zz:bool)
  branch zz zeroresult(zs) finite(zm,zs)
block zeroresult(zr:u64)
  ret(zr)
block finite(fm:u64,fs:u64)
  amount:u64 = const() {"value":23}
  zf:u64 = const() {"value":0}
  exp:u64 = int.shr.checked(fm,amount)
  sub:bool = compare.eq(exp,zf)
  branch sub denormal(fm,fs) normal(fm,fs,exp)
block denormal(dm:u64,ds:u64)
  bias_d:u64 = const() {"value":864}
  sig:u64,offset:u64 = call(dm) {"function":"normalize32"}
  de:u64 = int.add.wrap(offset,bias_d)
  dr:u64 = call(sig,de,ds) {"function":"widen32_pack"}
  ret(dr)
block normal(nm:u64,ns:u64,ne:u64)
  bias_n:u64 = const() {"value":896}
  exp64:u64 = int.add.wrap(ne,bias_n)
  nr:u64 = call(nm,exp64,ns) {"function":"widen32_pack"}
  ret(nr)
end
fn binary64_narrow_bits(a:u64) -> (u64) effects(trap) entry(start)
block start(a:u64)
  signmask:u64 = const() {"value":2147483648}
  magmask:u64 = const() {"value":9223372036854775807}
  inf:u64 = const() {"value":9218868437227405312}
  signshift:u64 = const() {"value":32}
  expshift:u64 = const() {"value":52}
  mag:u64 = bit.and(a,magmask)
  signhigh:u64 = int.shr.checked(a,signshift)
  sign:u64 = bit.and(signhigh,signmask)
  exp:u64 = int.shr.checked(mag,expshift)
  nan:bool = compare.gt(mag,inf)
  branch nan nanresult() classify(mag,exp,sign)
block nanresult()
  canonical:u64 = const() {"value":2143289344}
  ret(canonical)
block classify(m:u64,e:u64,s:u64)
  minround:u64 = const() {"value":873}
  maxround:u64 = const() {"value":1151}
  small:bool = compare.lt(e,minround)
  large:bool = compare.ge(e,maxround)
  branch small zeroresult(s) upper(m,e,s,large)
block zeroresult(z:u64)
  ret(z)
block upper(um:u64,ue:u64,us:u64,large_u:bool)
  branch large_u infinity(us) finite(um,ue,us)
block infinity(i:u64)
  inf32:u64 = const() {"value":2139095040}
  r:u64 = bit.or(inf32,i)
  ret(r)
block finite(fm:u64,fe:u64,fs:u64)
  fracmask:u64 = const() {"value":4503599627370495}
  hidden:u64 = const() {"value":4503599627370496}
  first:u64 = const() {"value":897}
  frac:u64 = bit.and(fm,fracmask)
  sig:u64 = bit.or(frac,hidden)
  sub:bool = compare.lt(fe,first)
  branch sub denormal(sig,fe,fs) normal(sig,fe,fs)
block denormal(ds:u64,de:u64,dsg:u64)
  base:u64 = const() {"value":923}
  one:u64 = const() {"value":1}
  dist:u64 = int.sub.wrap(base,de)
  ext:u64 = call(ds,dist) {"function":"shift_jam"}
  dr:u64 = call(ext,one,dsg) {"function":"round32"}
  ret(dr)
block normal(ns:u64,ne:u64,nsg:u64)
  dist_n:u64 = const() {"value":26}
  bias:u64 = const() {"value":896}
  exp32:u64 = int.sub.wrap(ne,bias)
  ext_n:u64 = call(ns,dist_n) {"function":"shift_jam"}
  nr:u64 = call(ext_n,exp32,nsg) {"function":"round32"}
  ret(nr)
end
fn binary32_pair_widen_lane0(a:u64) -> (u64) effects(trap) entry(start)
block start(a:u64)
  r:u64 = call(a) {"function":"binary32_widen_bits"}
  ret(r)
end
fn binary32_pair_widen_lane1(a:u64) -> (u64) effects(trap) entry(start)
block start(a:u64)
  shift:u64 = const() {"value":32}
  hi:u64 = int.shr.checked(a,shift)
  r:u64 = call(hi) {"function":"binary32_widen_bits"}
  ret(r)
end
fn binary64_pair_narrow_bits(a:u64,b:u64) -> (u64) effects(trap) entry(start)
block start(a:u64,b:u64)
  shift:u64 = const() {"value":32}
  low:u64 = call(a) {"function":"binary64_narrow_bits"}
  high:u64 = call(b) {"function":"binary64_narrow_bits"}
  shifted:u64 = int.shl.checked(high,shift)
  r:u64 = bit.or(low,shifted)
  ret(r)
end
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,y):
 if not x:raise ValueError(y)
def construct(base):
 from hepta.hia_agent_assembly import assemble_program
 require(sha(base)==BASE_SHA,'exact prior raw source');old=assemble_program(base);require(sha(old.canonical_bytes)==BASE_CORE,'exact prior raw Core');f={}
 for body in re.findall(rb'(?ms)^fn [a-zA-Z0-9_]+\(.*?^end\n',base):f[body[3:body.index(b'(')].decode()]=body
 r=('hia-asm.v1 hepta.hia.program.v8 numeric_width_conversion\nexports('+','.join(EXPORTS)+')\n').encode()+b''.join(f[n] for n in HELPERS)+SOURCE.encode();checked=assemble_program(r);before={f['name']:f for f in old.as_dict()['functions']};after={f['name']:f for f in checked.as_dict()['functions']};require(len(after)==10 and all(after[k]==before[k] for k in HELPERS),'exact selected prior helper canonical identity');return r,checked
