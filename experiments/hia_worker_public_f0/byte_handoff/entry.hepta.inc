hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  short:usize = const() {"value":4096}
  user:bool = compare.le(n,short)
  branch user transform(src,dst,tmp) tool(src,dst,tmp,n)
block transform(text:readbuf,buffer:mutbuf,workspace:mutbuf)
  product:u32 = call(text,buffer,workspace) {"function":"f66"}
  ret(product)
block tool(unit:readbuf,out:mutbuf,work:mutbuf,len:usize)
  own:usize = const() {"value":366771}
  okown:bool = compare.eq(len,own)
  size0:usize = const() {"value":382713}
  oksize0:bool = compare.eq(len,size0)
  size1:usize = const() {"value":168597}
  oksize1:bool = compare.eq(len,size1)
  size2:usize = const() {"value":468877}
  oksize2:bool = compare.eq(len,size2)
  first:bool = bool.or(oksize0,oksize1)
  second:bool = bool.or(oksize2,okown)
  allowed:bool = bool.or(first,second)
  branch allowed check(unit,out,work,okown) refuse()
block refuse()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
block check(raw:readbuf,res:mutbuf,state:mutbuf,self:bool)
  length:u32 = call(raw,res,state) {"function":"f67"}
  expected:u32 = const() {"value":32}
  valid:bool = compare.eq(length,expected)
  branch valid choose(raw,res,state,self) refuse()
block choose(bytes:readbuf,words:mutbuf,scratch:mutbuf,ownrow:bool)
  branch ownrow verify(bytes,words,scratch) other(bytes,words,scratch)
block verify(source:readbuf,stamp:mutbuf,arena:mutbuf)
  p0:u64 = const() {"value":12606029703}
  p1:u64 = const() {"value":10115552346}
  p2:u64 = const() {"value":10909194851}
  p3:u64 = const() {"value":11939381041}
  p4:u64 = const() {"value":13939316629}
  p5:u64 = const() {"value":14077955080}
  p6:u64 = const() {"value":12812572158}
  p7:u64 = const() {"value":10484616552}
  decimal:u64 = const() {"value":10000000000}
  bits:u64 = const() {"value":32}
  pos0:u64 = const() {"value":1563}
  exact0:bool = call(source,pos0,p0) {"function":"f73"}
  u0:u64 = int.sub.wrap(p0,decimal)
  pos1:u64 = const() {"value":1604}
  exact1:bool = call(source,pos1,p1) {"function":"f73"}
  u1:u64 = int.sub.wrap(p1,decimal)
  good1:bool = bool.and(exact0,exact1)
  pos2:u64 = const() {"value":1645}
  exact2:bool = call(source,pos2,p2) {"function":"f73"}
  u2:u64 = int.sub.wrap(p2,decimal)
  good2:bool = bool.and(good1,exact2)
  pos3:u64 = const() {"value":1686}
  exact3:bool = call(source,pos3,p3) {"function":"f73"}
  u3:u64 = int.sub.wrap(p3,decimal)
  good3:bool = bool.and(good2,exact3)
  pos4:u64 = const() {"value":1727}
  exact4:bool = call(source,pos4,p4) {"function":"f73"}
  u4:u64 = int.sub.wrap(p4,decimal)
  good4:bool = bool.and(good3,exact4)
  pos5:u64 = const() {"value":1768}
  exact5:bool = call(source,pos5,p5) {"function":"f73"}
  u5:u64 = int.sub.wrap(p5,decimal)
  good5:bool = bool.and(good4,exact5)
  pos6:u64 = const() {"value":1809}
  exact6:bool = call(source,pos6,p6) {"function":"f73"}
  u6:u64 = int.sub.wrap(p6,decimal)
  good6:bool = bool.and(good5,exact6)
  pos7:u64 = const() {"value":1850}
  exact7:bool = call(source,pos7,p7) {"function":"f73"}
  u7:u64 = int.sub.wrap(p7,decimal)
  good7:bool = bool.and(good6,exact7)
  hi0:u64 = int.shl.checked(u1,bits)
  w0:u64 = bit.or(hi0,u0)
  hi1:u64 = int.shl.checked(u3,bits)
  w1:u64 = bit.or(hi1,u2)
  hi2:u64 = int.shl.checked(u5,bits)
  w2:u64 = bit.or(hi2,u4)
  hi3:u64 = int.shl.checked(u7,bits)
  w3:u64 = bit.or(hi3,u6)
  matched:u64 = call(stamp,w0,w1,w2,w3) {"function":"f72"}
  yes:u64 = const() {"value":1}
  equal:bool = compare.eq(matched,yes)
  correct:bool = bool.and(good7,equal)
  branch correct parse(source,stamp,arena) refuse()
block other(contents:readbuf,hash:mutbuf,storage:mutbuf)
  m00:u64 = const() {"value":16631024442999695294}
  m01:u64 = const() {"value":5733066147023086219}
  m02:u64 = const() {"value":1318378671066746604}
  m03:u64 = const() {"value":15976376385012444174}
  m0r:u64 = call(hash,m00,m01,m02,m03) {"function":"f72"}
  m10:u64 = const() {"value":8360593421189808399}
  m11:u64 = const() {"value":3479380415285729485}
  m12:u64 = const() {"value":17662108708116331508}
  m13:u64 = const() {"value":18250945592732721017}
  m1r:u64 = call(hash,m10,m11,m12,m13) {"function":"f72"}
  m20:u64 = const() {"value":16629406643610344928}
  m21:u64 = const() {"value":15680127905162832373}
  m22:u64 = const() {"value":18238607493774543112}
  m23:u64 = const() {"value":4473762764134400731}
  m2r:u64 = call(hash,m20,m21,m22,m23) {"function":"f72"}
  a:u64 = bit.or(m0r,m1r)
  b:u64 = bit.or(a,m2r)
  one:u64 = const() {"value":1}
  known:bool = compare.eq(b,one)
  branch known parse(contents,hash,storage) refuse()
block parse(document:readbuf,json:mutbuf,mem:mutbuf)
  begin:usize = const() {"value":0}
  span:usize = const() {"value":65536}
  empty:u8 = const() {"value":0}
  _ = buffer.fill_range(mem,begin,span,empty)
  total:u32 = call(document,json,mem) {"function":"f38"}
  ret(total)
end
