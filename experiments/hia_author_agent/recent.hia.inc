hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Input is admitted primitive assembly. Output is HIARHS1, LF, then
# seven little-endian u64 source positions per proposal. These are
# suggestions. The caller checks both complete Core programs and sizes.
fn recent(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  zero:usize = const 0
  eight:usize = const 8
  outputSize:usize = buffer.len(output)
  fits:bool = compare.ge(outputSize,eight)
  branch fits header(source,output,zero,eight) reject()
block header(hs:readbuf,ho:mutbuf,hz:usize,hw:usize)
  mark:u64 = const 734459784320862536
  _ = buffer.store.u64.le(ho,hz,mark)
  length:usize = buffer.len(hs)
  jump line(hs,ho,hz,length,hw,hz,hz)
block line(s:readbuf,o:mutbuf,i:usize,n:usize,k:usize,prev:usize,prevEnd:usize)
  done:bool = compare.ge(i,n)
  branch done finish(k) scan(s,o,i,n,k,prev,prevEnd)
block scan(ts:readbuf,to:mutbuf,ti:usize,tn:usize,tk:usize,ta:usize,tb:usize)
  lf:u8 = const 10
  end:usize = call find(ts,ti,tn,lf)
  one:usize = const 1
  advance:usize = int.add.wrap(end,one)
  start:usize = call skip(ts,ti)
  blank:bool = compare.ge(start,end)
  hash:u8 = const 35
  comment:bool = call at(ts,start,hash)
  cr:u8 = const 13
  carriage:bool = call at(ts,start,cr)
  empty:bool = bool.or(blank,carriage)
  ignore:bool = bool.or(empty,comment)
  branch ignore line(ts,to,advance,tn,tk,ta,tb) result(ts,to,start,end,advance,tn,tk,ta,tb)
block result(rs:readbuf,ro:mutbuf,ri:usize,re:usize,rj:usize,rn:usize,rk:usize,ra:usize,rb:usize)
  # Only a single typed result can become a new recent value.
  # A terminator, block header, zero results or a tuple clears it.
  wordEnd:usize = call identifier(rs,ri)
  after:usize = call skip(rs,wordEnd)
  colon:u8 = const 58
  typed:bool = call at(rs,after,colon)
  equals:u8 = const 61
  assign:usize = call find(rs,after,re,equals)
  present:bool = compare.lt(assign,re)
  comma:u8 = const 44
  another:usize = call find(rs,after,assign,comma)
  single:bool = compare.eq(another,assign)
  first:bool = bool.and(typed,present)
  usable:bool = bool.and(first,single)
  none:usize = const 0
  branch usable operation(rs,ro,ri,wordEnd,assign,rj,rn,rk,ra,rb) line(rs,ro,rj,rn,rk,none,none)
block operation(xs:readbuf,xo:mutbuf,xi:usize,xe:usize,eq:usize,xj:usize,xn:usize,xk:usize,xa:usize,xb:usize)
  jumpSize:usize = const 1
  cursor:usize = int.add.wrap(eq,jumpSize)
  op:usize = call skip(xs,cursor)
  # Both explicit and shorthand constants leave the recent value intact.
  literal:bool = call constant(xs,op)
  branch literal line(xs,xo,xj,xn,xk,xa,xb) inspect(xs,xo,xi,xe,op,xj,xn,xk,xa,xb)
block inspect(ds:readbuf,do:mutbuf,di:usize,de:usize,dp:usize,dj:usize,dn:usize,dk:usize,da:usize,db:usize)
  have:bool = compare.lt(da,db)
  opened:usize = call opening(ds,dp)
  emptyOffset:usize = const 0
  known:bool = compare.ne(opened,emptyOffset)
  check:bool = bool.and(have,known)
  branch check compare(ds,do,di,de,dp,dj,dn,dk,da,db,opened) line(ds,do,dj,dn,dk,di,de)
block compare(cs:readbuf,co:mutbuf,ci:usize,ce:usize,cp:usize,cj:usize,cn:usize,ck:usize,ca:usize,cb:usize,openAt:usize)
  a:usize = call skip(cs,openAt)
  b:usize = call identifier(cs,a)
  separator:usize = call skip(cs,b)
  c:usize = call following(cs,separator)
  d:usize = call identifier(cs,c)
  match:bool = call same(cs,c,d,ca,cb)
  equal:bool = call same(cs,a,b,c,d)
  distinct:bool = bool.not(equal)
  suggest:bool = bool.and(match,distinct)
  branch suggest write(cs,co,ci,ce,cp,cj,cn,ck,ca,a,b,c,d) line(cs,co,cj,cn,ck,ci,ce)
block write(ws:readbuf,wo:mutbuf,wi:usize,we:usize,wp:usize,wj:usize,wn:usize,wk:usize,prior:usize,wa:usize,wb:usize,wc:usize,wd:usize)
  offset:usize = call proposal(wo,wk,wi,prior,wp,wa,wb,wc,wd)
  error:usize = const 0
  valid:bool = compare.ne(offset,error)
  branch valid line(ws,wo,wj,wn,offset,wi,we) reject()
block finish(size:usize)
  count:u32 = int.cast(size) {"mode":"wrap"}
  ret(count)
block reject()
  bad:u32 = const 4294967295
  ret(bad)
end
fn find(s:readbuf,start:usize,end:usize,ch:u8) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  jump scan(s,start,end,ch)
block scan(input:readbuf,i:usize,n:usize,target:u8)
  done:bool = compare.ge(i,n)
  branch done finish(n) test(input,i,n,target)
block test(ts:readbuf,ti:usize,tn:usize,tch:u8)
  byte:u8 = buffer.load(ts,ti)
  match:bool = compare.eq(byte,tch)
  one:usize = const 1
  next:usize = int.add.wrap(ti,one)
  branch match finish(ti) scan(ts,next,tn,tch)
block finish(index:usize)
  ret(index)
end
fn constant(s:readbuf,p:usize) -> (bool) effects(read,trap) entry(begin)
block begin(*)
  n:usize = buffer.len(s)
  remaining:usize = int.sub.wrap(n,p)
  eight:usize = const 8
  fits:bool = compare.ge(remaining,eight)
  branch fits check(s,p) finish(fits)
block check(input:readbuf,index:usize)
  raw:u64 = buffer.load.u64.le(input,index)
  mask:u64 = const 1099511627775
  name:u64 = bit.and(raw,mask)
  tag:u64 = const 500152823651
  matches:bool = compare.eq(name,tag)
  jump finish(matches)
block finish(value:bool)
  ret(value)
end
fn proposal(output:mutbuf,position:usize,result:usize,recent:usize,opcode:usize,left:usize,leftEnd:usize,right:usize,rightEnd:usize) -> (usize) effects(read,write,trap) entry(begin)
block begin(*)
  capacity:usize = buffer.len(output)
  size:usize = const 56
  end:usize = int.add.wrap(position,size)
  enough:bool = compare.le(end,capacity)
  branch enough store(output,position,result,recent,opcode,left,leftEnd,right,rightEnd,end) reject()
block store(o:mutbuf,k:usize,v:usize,p:usize,op:usize,a:usize,b:usize,c:usize,d:usize,next:usize)
  x0:u64 = int.cast(v) {"mode":"wrap"}
  x1:u64 = int.cast(p) {"mode":"wrap"}
  x2:u64 = int.cast(op) {"mode":"wrap"}
  x3:u64 = int.cast(a) {"mode":"wrap"}
  x4:u64 = int.cast(b) {"mode":"wrap"}
  x5:u64 = int.cast(c) {"mode":"wrap"}
  x6:u64 = int.cast(d) {"mode":"wrap"}
  word:usize = const 8
  q1:usize = int.add.wrap(k,word)
  q2:usize = int.add.wrap(q1,word)
  q3:usize = int.add.wrap(q2,word)
  q4:usize = int.add.wrap(q3,word)
  q5:usize = int.add.wrap(q4,word)
  q6:usize = int.add.wrap(q5,word)
  _ = buffer.store.u64.le(o,k,x0)
  _ = buffer.store.u64.le(o,q1,x1)
  _ = buffer.store.u64.le(o,q2,x2)
  _ = buffer.store.u64.le(o,q3,x3)
  _ = buffer.store.u64.le(o,q4,x4)
  _ = buffer.store.u64.le(o,q5,x5)
  _ = buffer.store.u64.le(o,q6,x6)
  ret(next)
block reject()
  zero:usize = const 0
  ret(zero)
end
