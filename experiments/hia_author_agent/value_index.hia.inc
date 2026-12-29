hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Index one or more independent modules. A frame consists of seven
# decimal length bytes, LF, the exact module bytes, and a final LF.
# The first 64 KiB of work belong to the unmodified parser state.
# 65536=start, 65544=end, 65552=write cursor, 65560=document ordinal.
fn catalogue(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  preflight:u64 = call f22(source)
  zero:u64 = const 0
  valid:bool = compare.eq(preflight,zero)
  branch valid initialize(source,output,work) fail()
block initialize(is:readbuf,io:mutbuf,iw:mutbuf)
  size:usize = buffer.len(is)
  empty:u8 = const 0
  _ = buffer.fill(io,empty)
  arena:u64 = const 65568
  cursor:usize = const 65552
  _ = buffer.store.u64.le(iw,cursor,arena)
  origin:usize = const 0
  jump next(is,io,iw,origin,size,origin)
block next(s:readbuf,o:mutbuf,w:mutbuf,i:usize,n:usize,doc:usize)
  width:usize = const 9
  need:usize = int.add.wrap(i,width)
  room:bool = compare.lt(need,n)
  maximum:usize = const 256
  fits:bool = compare.lt(doc,maximum)
  ok:bool = bool.and(room,fits)
  branch ok read(s,o,w,i,n,doc) fail()
block read(rs:readbuf,ro:mutbuf,rw:mutbuf,ri:usize,rn:usize,rd:usize)
  bytes:usize = call extent(rs,ri)
  eight:usize = const 8
  start:usize = int.add.wrap(ri,eight)
  stop:usize = int.add.wrap(start,bytes)
  present:bool = compare.gt(stop,start)
  bounded:bool = compare.lt(stop,rn)
  legal:bool = bool.and(present,bounded)
  branch legal delimiter(rs,ro,rw,start,stop,rn,rd) fail()
block delimiter(ds:readbuf,doo:mutbuf,dw:mutbuf,da:usize,db:usize,dn:usize,dd:usize)
  lf:u8 = const 10
  ch:u8 = buffer.load(ds,db)
  correct:bool = compare.eq(ch,lf)
  branch correct parse(ds,doo,dw,da,db,dn,dd) fail()
block parse(ps:readbuf,po:mutbuf,pw:mutbuf,pa:usize,pb:usize,pn:usize,pd:usize)
  low:usize = const 65536
  high:usize = const 65544
  ptr:usize = const 65552
  id:usize = const 65560
  a64:u64 = int.cast(pa) {"mode":"wrap"}
  b64:u64 = int.cast(pb) {"mode":"wrap"}
  d64:u64 = int.cast(pd) {"mode":"wrap"}
  _ = buffer.store.u64.le(pw,low,a64)
  _ = buffer.store.u64.le(pw,high,b64)
  _ = buffer.store.u64.le(pw,id,d64)
  first:usize = call at(pw,ptr)
  status:u32 = call f0(ps,po,pw)
  z:u32 = const 0
  accepted:bool = compare.eq(status,z)
  last:usize = call at(pw,ptr)
  branch accepted resolve(ps,po,pw,pa,pb,pn,pd,first,last) fail()
block resolve(ts:readbuf,to:mutbuf,tw:mutbuf,ta:usize,tb:usize,tn:usize,td:usize,ti:usize,te:usize)
  done:bool = compare.eq(ti,te)
  branch done advance(ts,to,tw,tb,tn,td,te) pair(ts,to,tw,ta,tb,tn,td,ti,te)
block pair(qs:readbuf,qo:mutbuf,qw:mutbuf,qa:usize,qb:usize,qn:usize,qd:usize,qi:usize,qe:usize)
  resolved:bool = call bind(qs,qo,qw,qa,qi)
  stride:usize = const 16
  step:usize = int.add.wrap(qi,stride)
  branch resolved resolve(qs,qo,qw,qa,qb,qn,qd,step,qe) fail()
block advance(vs:readbuf,vo:mutbuf,vw:mutbuf,vb:usize,vn:usize,vd:usize,ve:usize)
  one:usize = const 1
  after:usize = int.add.wrap(vb,one)
  count:usize = int.add.wrap(vd,one)
  final:bool = compare.eq(after,vn)
  branch final emit(vo,vw,count,ve) next(vs,vo,vw,after,vn,count)
block emit(eo:mutbuf,ew:mutbuf,ed:usize,ee:usize)
  # The lookup table in output is no longer needed.
  magic:u64 = const 734465264548137288
  total:u64 = int.cast(ed) {"mode":"wrap"}
  pos:usize = const 0
  slot:usize = const 8
  header:usize = const 16
  offset:usize = const 65568
  length:usize = int.sub.wrap(ee,offset)
  _ = buffer.store.u64.le(eo,pos,magic)
  _ = buffer.store.u64.le(eo,slot,total)
  view:readbuf = borrow.read(ew)
  _ = buffer.copy_range(eo,view,header,offset,length)
  _ = loan.end(view)
  used:usize = int.add.wrap(header,length)
  result:u32 = int.cast(used) {"mode":"wrap"}
  ret(result)
block fail()
  error:u32 = const 4294967295
  ret(error)
end

fn extent(src:readbuf,start:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  seven:usize = const 7
  end:usize = int.add.wrap(start,seven)
  zero:usize = const 0
  jump scan(src,start,end,zero)
block scan(s:readbuf,i:usize,n:usize,v:usize)
  byte:u8 = buffer.load(s,i)
  done:bool = compare.eq(i,n)
  branch done finish(byte,v) digit(s,i,n,v,byte)
block digit(d:readbuf,k:usize,limit:usize,current:usize,x:u8)
  ascii:u8 = const 48
  low:u8 = int.sub.wrap(x,ascii)
  value:usize = int.cast(low) {"mode":"wrap"}
  ten:usize = const 10
  good:bool = compare.lt(value,ten)
  prefix:usize = int.mul.wrap(current,ten)
  total:usize = int.add.wrap(prefix,value)
  one:usize = const 1
  next:usize = int.add.wrap(k,one)
  branch good scan(d,next,limit,total) fail()
block finish(last:u8,size:usize)
  lf:u8 = const 10
  valid:bool = compare.eq(last,lf)
  branch valid success(size) fail()
block success(count:usize)
  ret(count)
block fail()
  none:usize = const 0
  ret(none)
end

fn frame_start(w:mutbuf) -> (u64) effects(read,trap) entry(get)
block get(*)
  pos:usize = const 65536
  offset:u64 = buffer.load.u64.le(w,pos)
  ret(offset)
end

fn frame_limit(w:mutbuf) -> (usize) effects(read,trap) entry(get)
block get(*)
  pos:usize = const 65544
  offset:usize = call at(w,pos)
  ret(offset)
end

# Keep the parser's role, argument slot and exact raw span. During
# resolution replace packet offsets with file offsets and add links.
fn f21(w:mutbuf,kind:u64,path:u64,item:u64,start:u64,stop:u64,value_start:u64,value_end:u64,flags:u64) -> (u64) effects(read,write,trap) entry(begin)
block begin(*)
  seven:u64 = const 7
  eight:u64 = const 8
  eleven:u64 = const 11
  two:u64 = const 2
  isdef:bool = compare.eq(kind,seven)
  isuse:bool = compare.eq(kind,eight)
  named:bool = compare.eq(flags,two)
  returned:bool = compare.eq(kind,eleven)
  origin:bool = bool.and(named,returned)
  ordinary:bool = bool.or(isdef,isuse)
  wanted:bool = bool.or(ordinary,origin)
  branch wanted check(w,path,item,start,stop) skip()
block check(m:mutbuf,p:u64,j:u64,a:u64,b:u64)
  cursor:usize = const 65552
  k:usize = call at(m,cursor)
  stride:usize = const 16
  next:usize = int.add.wrap(k,stride)
  size:usize = buffer.len(m)
  room:bool = compare.le(next,size)
  maxLen:u64 = const 768
  maxItem:u64 = const 256
  bytes:u64 = int.sub.wrap(b,a)
  enough:bool = compare.le(bytes,maxLen)
  short:bool = compare.lt(j,maxItem)
  good:bool = bool.and(enough,short)
  valid:bool = bool.and(room,good)
  branch valid write(m,p,j,a,bytes,k,next) fail(m)
block write(v:mutbuf,role:u64,idx:u64,lo:u64,len:u64,pos:usize,after:usize)
  t8:u64 = const 8
  t16:u64 = const 16
  t20:u64 = const 20
  t29:u64 = const 29
  t30:u64 = const 30
  t35:u64 = const 35
  t44:u64 = const 44
  length:u64 = int.shl.checked(len,t20)
  code:u64 = int.shl.checked(role,t30)
  ordinal:u64 = int.shl.checked(idx,t35)
  token:u64 = bit.or(lo,length)
  slot:u64 = bit.or(code,ordinal)
  first:u64 = bit.or(token,slot)
  d:usize = const 65560
  f:usize = const 24
  h:usize = const 96
  o:usize = const 104
  l:usize = const 112
  file:u64 = buffer.load.u64.le(v,d)
  fnnum:u64 = buffer.load.u64.le(v,f)
  blocknum:u64 = buffer.load.u64.le(v,h)
  opnum:u64 = buffer.load.u64.le(v,o)
  line:u64 = buffer.load.u64.le(v,l)
  zero:u64 = const 0
  one:u64 = const 1
  fnindex:u64 = int.sub.wrap(fnnum,one)
  lineindex:u64 = int.sub.wrap(line,one)
  opindex:u64 = int.add.wrap(opnum,one)
  p11:u64 = const 11
  p24:u64 = const 24
  p13:u64 = const 13
  p14:u64 = const 14
  formal:bool = compare.eq(role,p11)
  loan:bool = compare.eq(role,p24)
  out:bool = compare.eq(role,p13)
  arg:bool = compare.eq(role,p14)
  signature:bool = bool.or(formal,loan)
  instruction:bool = bool.or(out,arg)
  blockid:u64 = select(signature,zero,blocknum)
  opid:u64 = select(instruction,opindex,zero)
  function:u64 = int.shl.checked(fnindex,t8)
  context:u64 = int.shl.checked(blockid,t16)
  operation:u64 = int.shl.checked(opid,t29)
  number:u64 = int.shl.checked(lineindex,t44)
  owner:u64 = bit.or(file,function)
  location:u64 = bit.or(context,operation)
  place:u64 = bit.or(owner,location)
  second:u64 = bit.or(place,number)
  step:usize = const 8
  address:usize = int.add.wrap(pos,step)
  column:usize = const 65552
  advance:u64 = int.cast(after) {"mode":"wrap"}
  _ = buffer.store.u64.le(v,pos,first)
  _ = buffer.store.u64.le(v,address,second)
  _ = buffer.store.u64.le(v,column,advance)
  jump skip()
block fail(s:mutbuf)
  status:usize = const 8
  error:u64 = const 4294967294
  _ = buffer.store.u64.le(s,status,error)
  jump skip()
block skip()
  ok:u64 = const 0
  ret(ok)
end

# Resolve a single occurrence. Bits 0..15 of the context key give the
# document and function, so two modules can use identical local names.
fn bind(src:readbuf,table:mutbuf,work:mutbuf,base:usize,pos:usize) -> (bool) effects(read,write,trap) entry(begin)
block begin(*)
  eight:usize = const 8
  next:usize = int.add.wrap(pos,eight)
  word:u64 = buffer.load.u64.le(work,pos)
  context:u64 = buffer.load.u64.le(work,next)
  mask:u64 = const 65535
  sig:u64 = bit.and(context,mask)
  a:usize = call left(word)
  b:usize = call right(word)
  t30:u64 = const 30
  bits:u64 = int.shr.checked(word,t30)
  code:u64 = const 31
  path:u64 = bit.and(bits,code)
  primary:u64,kind:u64 = call lookup(src,table,sig,a,b,path)
  zero:u64 = const 0
  valid:bool = compare.ne(primary,zero)
  branch valid link(work,pos,next,word,context,base,primary,kind) fail()
block link(w:mutbuf,i:usize,j:usize,raw:u64,location:u64,from:usize,start:u64,type:u64)
  t43:u64 = const 43
  t58:u64 = const 58
  low:u64 = int.cast(from) {"mode":"wrap"}
  first:u64 = int.sub.wrap(raw,low)
  def:u64 = int.sub.wrap(start,low)
  pointer:u64 = int.shl.checked(def,t43)
  typecode:u64 = int.shl.checked(type,t58)
  token:u64 = bit.or(first,pointer)
  second:u64 = bit.or(location,typecode)
  _ = buffer.store.u64.le(w,i,token)
  _ = buffer.store.u64.le(w,j,second)
  yes:bool = const true
  ret(yes)
block fail()
  no:bool = const false
  ret(no)
end

# Decode the ASCII bytes of a returned-loan origin for bucket selection.
# The full original string is compared separately before resolving.
fn bucket(src:readbuf,lo:usize,hi:usize,sig:u64) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  jump scan(src,lo,hi,sig)
block scan(s:readbuf,i:usize,n:usize,h:u64)
  done:bool = compare.ge(i,n)
  branch done finish(h) read(s,i,n,h)
block read(r:readbuf,k:usize,limit:usize,hash:u64)
  ch:u8 = buffer.load(r,k)
  slash:u8 = const 92
  one:usize = const 1
  next:usize = int.add.wrap(k,one)
  six:usize = const 6
  after:usize = int.add.wrap(k,six)
  room:bool = compare.le(after,limit)
  escaped:bool = compare.eq(ch,slash)
  decode:bool = bool.and(room,escaped)
  branch decode unicode(r,k,limit,hash,after) mix(r,next,limit,hash,ch)
block unicode(u:readbuf,a:usize,b:usize,v:u64,d:usize)
  four:usize = const 4
  five:usize = const 5
  high:usize = int.add.wrap(a,four)
  low:usize = int.add.wrap(a,five)
  upper:u8 = buffer.load(u,high)
  lower:u8 = buffer.load(u,low)
  tens:u8 = call hex(upper)
  ones:u8 = call hex(lower)
  sixteen:u8 = const 16
  base:u8 = int.mul.wrap(tens,sixteen)
  code:u8 = bit.or(base,ones)
  jump mix(u,d,b,v,code)
block mix(m:readbuf,j:usize,end:usize,val:u64,c:u8)
  byte:u64 = int.cast(c) {"mode":"wrap"}
  factor:u64 = const 131
  acc:u64 = int.mul.wrap(val,factor)
  folded:u64 = int.add.wrap(acc,byte)
  jump scan(m,j,end,folded)
block finish(key:u64)
  mask:u64 = const 131071
  slot:u64 = bit.and(key,mask)
  width:u64 = const 8
  index:u64 = int.mul.wrap(slot,width)
  result:usize = int.cast(index) {"mode":"wrap"}
  ret(result)
end

# Store a packed source start/length, scope, type and declaration
# role in each occupied bucket. Source byte zero is outside all frames.
fn lookup(src:readbuf,table:mutbuf,scope:u64,lo:usize,hi:usize,role:u64) -> (u64,u64) effects(read,write,trap) entry(begin)
block begin(*)
  slot:usize = call bucket(src,lo,hi,scope)
  jump search(src,table,scope,lo,hi,role,slot)
block search(s:readbuf,t:mutbuf,sig:u64,a:usize,b:usize,k:u64,i:usize)
  entry:u64 = buffer.load.u64.le(t,i)
  zero:u64 = const 0
  free:bool = compare.eq(entry,zero)
  branch free vacant(s,t,sig,a,b,k,i) occupied(s,t,sig,a,b,k,i,entry)
block occupied(os:readbuf,ot:mutbuf,ok:u64,oa:usize,ob:usize,orole:u64,oi:usize,word:u64)
  t30:u64 = const 30
  mask:u64 = const 65535
  bits:u64 = int.shr.checked(word,t30)
  key:u64 = bit.and(bits,mask)
  match:bool = compare.eq(key,ok)
  left:usize = call left(word)
  right:usize = call right(word)
  spelled:bool = call loan_equal(os,oa,ob,left,right)
  same:bool = bool.and(match,spelled)
  step:usize = const 8
  inc:usize = int.add.wrap(oi,step)
  limit:usize = const 1048575
  following:usize = bit.and(inc,limit)
  branch same hit(word,orole) search(os,ot,ok,oa,ob,orole,following)
block hit(sw:u64,current:u64)
  t46:u64 = const 46
  t51:u64 = const 51
  low:u64 = const 1048575
  mask5:u64 = const 31
  start:u64 = bit.and(sw,low)
  types:u64 = int.shr.checked(sw,t46)
  type:u64 = bit.and(types,mask5)
  prior:u64 = int.shr.checked(sw,t51)
  eleven:u64 = const 11
  twelve:u64 = const 12
  thirteen:u64 = const 13
  formal:bool = compare.eq(prior,eleven)
  blockparam:bool = compare.eq(current,twelve)
  repeat:bool = bool.and(formal,blockparam)
  use:bool = compare.gt(current,thirteen)
  accepted:bool = bool.or(repeat,use)
  branch accepted finish(start,type) fail()
block vacant(vs:readbuf,vt:mutbuf,vk:u64,va:usize,vb:usize,vr:u64,vi:usize)
  maxDef:u64 = const 13
  declaration:bool = compare.le(vr,maxDef)
  branch declaration insert(vs,vt,vk,va,vb,vr,vi) fail()
block insert(ds:readbuf,dt:mutbuf,dk:u64,da:usize,db:usize,dr:u64,di:usize)
  tag:u64 = call type_id(ds,db)
  none:u64 = const 0
  known:bool = compare.ne(tag,none)
  t20:u64 = const 20
  shift30:u64 = const 30
  shift46:u64 = const 46
  shift51:u64 = const 51
  width:usize = int.sub.wrap(db,da)
  x:u64 = int.cast(da) {"mode":"wrap"}
  y:u64 = int.cast(width) {"mode":"wrap"}
  len:u64 = int.shl.checked(y,t20)
  owner:u64 = int.shl.checked(dk,shift30)
  label:u64 = int.shl.checked(tag,shift46)
  category:u64 = int.shl.checked(dr,shift51)
  span:u64 = bit.or(x,len)
  typed:u64 = bit.or(owner,label)
  decl:u64 = bit.or(typed,category)
  packed:u64 = bit.or(span,decl)
  _ = buffer.store.u64.le(dt,di,packed)
  branch known finish(x,tag) fail()
block finish(def:u64,typ:u64)
  ret(def,typ)
block fail()
  missing:u64 = const 0
  ret(missing,missing)
end

# The fixed vocabulary is sorted by ASCII bytes and numbered from 1.
# Read a type word into a big-endian integer and compare exact bytes.
fn type_id(src:readbuf,after_name:usize) -> (u64) effects(read,trap) entry(begin)
block begin(*)
  yes:bool = const true
  no:bool = const false
  beginType:usize = call boundary(src,after_name,yes)
  endType:usize = call boundary(src,beginType,no)
  empty:u64 = const 0
  jump scan(src,beginType,endType,empty)
block scan(s:readbuf,i:usize,n:usize,w:u64)
  done:bool = compare.eq(i,n)
  branch done compare(w) read(s,i,n,w)
block read(r:readbuf,j:usize,limit:usize,acc:u64)
  ch:u8 = buffer.load(r,j)
  byte:u64 = int.cast(ch) {"mode":"wrap"}
  eight:u64 = const 8
  high:u64 = int.shl.checked(acc,eight)
  word:u64 = bit.or(high,byte)
  one:usize = const 1
  next:usize = int.add.wrap(j,one)
  jump scan(r,next,limit,word)
block compare(code:u64)
  r0:u64 = const 0
  # 1 bool
  k1:u64 = const 1651470188
  id1:u64 = const 1
  eq1:bool = compare.eq(code,k1)
  r1:u64 = select(eq1,id1,r0)
  # 2 buffer
  k2:u64 = const 108256368682354
  id2:u64 = const 2
  eq2:bool = compare.eq(code,k2)
  r2:u64 = select(eq2,id2,r1)
  # 3 chain
  k3:u64 = const 426952976750
  id3:u64 = const 3
  eq3:bool = compare.eq(code,k3)
  r3:u64 = select(eq3,id3,r2)
  # 4 i16
  k4:u64 = const 6893878
  id4:u64 = const 4
  eq4:bool = compare.eq(code,k4)
  r4:u64 = select(eq4,id4,r3)
  # 5 i32
  k5:u64 = const 6894386
  id5:u64 = const 5
  eq5:bool = compare.eq(code,k5)
  r5:u64 = select(eq5,id5,r4)
  # 6 i64
  k6:u64 = const 6895156
  id6:u64 = const 6
  eq6:bool = compare.eq(code,k6)
  r6:u64 = select(eq6,id6,r5)
  # 7 i8
  k7:u64 = const 26936
  id7:u64 = const 7
  eq7:bool = compare.eq(code,k7)
  r7:u64 = select(eq7,id7,r6)
  # 8 isize
  k8:u64 = const 452907858533
  id8:u64 = const 8
  eq8:bool = compare.eq(code,k8)
  r8:u64 = select(eq8,id8,r7)
  # 9 mutbuf
  k9:u64 = const 120351231210854
  id9:u64 = const 9
  eq9:bool = compare.eq(code,k9)
  r9:u64 = select(eq9,id9,r8)
  # 10 readbuf
  k10:u64 = const 32199616315422054
  id10:u64 = const 10
  eq10:bool = compare.eq(code,k10)
  r10:u64 = select(eq10,id10,r9)
  # 11 u16
  k11:u64 = const 7680310
  id11:u64 = const 11
  eq11:bool = compare.eq(code,k11)
  r11:u64 = select(eq11,id11,r10)
  # 12 u32
  k12:u64 = const 7680818
  id12:u64 = const 12
  eq12:bool = compare.eq(code,k12)
  r12:u64 = select(eq12,id12,r11)
  # 13 u64
  k13:u64 = const 7681588
  id13:u64 = const 13
  eq13:bool = compare.eq(code,k13)
  r13:u64 = select(eq13,id13,r12)
  # 14 u8
  k14:u64 = const 30008
  id14:u64 = const 14
  eq14:bool = compare.eq(code,k14)
  r14:u64 = select(eq14,id14,r13)
  # 15 unit
  k15:u64 = const 1970170228
  id15:u64 = const 15
  eq15:bool = compare.eq(code,k15)
  r15:u64 = select(eq15,id15,r14)
  # 16 usize
  k16:u64 = const 504447466085
  id16:u64 = const 16
  eq16:bool = compare.eq(code,k16)
  r16:u64 = select(eq16,id16,r15)
  ret(r16)
end
