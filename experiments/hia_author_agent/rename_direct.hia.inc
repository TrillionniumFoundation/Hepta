hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# In this explicit command, the first LF-terminated line holds
# "rename function old new". The remaining input is admitted v1 or v2.
# Ask the existing assembly frontend for selected source positions.
# Only the leading command is stripped. Leave caller formatting intact.
fn change(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  minimum:usize = const 15
  size:usize = buffer.len(source)
  space:usize = buffer.len(work)
  base:usize = const 65536
  header:bool = compare.ge(size,minimum)
  ample:bool = compare.ge(space,base)
  ready:bool = bool.and(header,ample)
  branch ready command(source,output,work) refuse()
block command(cs:readbuf,co:mutbuf,cw:mutbuf)
  mark:u64 = const 9118719715206514
  zero:usize = const 0
  word:u64 = buffer.load.u64.le(cs,zero)
  mask:u64 = const 72057594037927935
  prefix:u64 = bit.and(word,mask)
  match:bool = compare.eq(prefix,mark)
  branch match names(cs,co,cw) refuse()
block names(ns:readbuf,no:mutbuf,nw:mutbuf)
  first:usize = const 7
  one:usize = const 1
  blank:u8 = const 32
  lf:u8 = const 10
  f:usize = call scan_name(ns,first,blank)
  a:usize = int.add.wrap(f,one)
  b:usize = call scan_name(ns,a,blank)
  c:usize = int.add.wrap(b,one)
  d:usize = call scan_name(ns,c,lf)
  z:usize = const 0
  e1:bool = compare.eq(f,z)
  e2:bool = compare.eq(b,z)
  e3:bool = compare.eq(d,z)
  e12:bool = bool.or(e1,e2)
  invalid:bool = bool.or(e12,e3)
  branch invalid refuse() parse(ns,no,nw,f,a,b,c,d)
block parse(ps:readbuf,po:mutbuf,pw:mutbuf,pf:usize,pa:usize,pb:usize,pc:usize,pd:usize)
  yes:u64 = const 1
  flag:usize = const 136
  _ = buffer.store.u64.le(pw,flag,yes)
  status:u32 = call f0(ps,po,pw)
  count:usize = int.cast(status) {"mode":"wrap"}
  limit:usize = buffer.len(po)
  ok:bool = compare.le(count,limit)
  branch ok setup(ps,po,pw,pf,pa,pb,pc,pd) refuse()
block setup(rs:readbuf,ro:mutbuf,rw:mutbuf,rf:usize,ra:usize,rb:usize,rc:usize,rd:usize)
  # The syntax pass has finished. Reuse its header for three name spans.
  origin:usize = const 0
  fnend:u64 = int.cast(rf) {"mode":"wrap"}
  _ = buffer.store.u64.le(rw,origin,fnend)
  eight:usize = const 8
  oldStart:u64 = int.cast(ra) {"mode":"wrap"}
  _ = buffer.store.u64.le(rw,eight,oldStart)
  sixteen:usize = const 16
  oldEnd:u64 = int.cast(rb) {"mode":"wrap"}
  _ = buffer.store.u64.le(rw,sixteen,oldEnd)
  top:usize = const 65536
  ofs:usize = const 144
  n:usize = call at(rw,ofs)
  step:usize = const 8
  total:usize = int.mul.wrap(n,step)
  stop:usize = int.add.wrap(top,total)
  inc:usize = const 1
  pos:usize = int.add.wrap(rd,inc)
  seen:bool = const false
  jump next(rs,ro,rw,top,stop,pos,origin,rc,rd,seen)
block next(s:readbuf,o:mutbuf,w:mutbuf,k:usize,end:usize,i:usize,j:usize,lo:usize,hi:usize,found:bool)
  final:bool = compare.eq(k,end)
  branch final finish(s,o,i,j,found) classify(s,o,w,k,end,i,j,lo,hi,found)
block classify(ls:readbuf,ln:mutbuf,lw:mutbuf,lk:usize,le:usize,li:usize,lj:usize,ll:usize,lh:usize,lsaw:bool)
  action:u32 = call choice(ls,lw,lk,ll,lh)
  skip:u32 = const 0
  ignore:bool = compare.eq(action,skip)
  stride:usize = const 8
  advance:usize = int.add.wrap(lk,stride)
  branch ignore next(ls,ln,lw,advance,le,li,lj,ll,lh,lsaw) check(ls,ln,lw,lk,le,li,lj,ll,lh,lsaw,action,advance)
block check(es:readbuf,eo:mutbuf,ew:mutbuf,ek:usize,ee:usize,ei:usize,ej:usize,el:usize,eh:usize,prior:bool,act:u32,following:usize)
  deny:u32 = const 3
  bad:bool = compare.eq(act,deny)
  def:u32 = const 1
  definition:bool = compare.eq(act,def)
  observed:bool = bool.or(prior,definition)
  branch bad refuse() span(es,eo,ew,ek,ee,ei,ej,el,eh,observed,following)
block span(us:readbuf,uo:mutbuf,uw:mutbuf,uk:usize,ue:usize,ui:usize,uj:usize,ul:usize,uh:usize,usaw:bool,un:usize)
  spanWord:u64 = buffer.load.u64.le(uw,uk)
  left:usize = call left(spanWord)
  right:usize = call right(spanWord)
  forward:bool = compare.le(ui,left)
  fixed:usize = int.sub.wrap(left,ui)
  length:usize = int.sub.wrap(uh,ul)
  dest:usize = int.add.wrap(uj,fixed)
  past:usize = int.add.wrap(dest,length)
  capacity:usize = buffer.len(uo)
  room:bool = compare.le(past,capacity)
  valid:bool = bool.and(room,forward)
  branch valid write(us,uo,uw,un,ue,ui,uj,ul,uh,usaw,left,right) refuse()
block write(ts:readbuf,to:mutbuf,tw:mutbuf,tk:usize,te:usize,ti:usize,tj:usize,tl:usize,th:usize,tsaw:bool,begin:usize,resume:usize)
  offset:usize = call copy(ts,to,ti,begin,tj)
  after:usize = call copy(ts,to,tl,th,offset)
  jump next(ts,to,tw,tk,te,resume,after,tl,th,tsaw)
block finish(xs:readbuf,xo:mutbuf,xi:usize,xj:usize,xok:bool)
  last:usize = buffer.len(xs)
  tail:usize = int.sub.wrap(last,xi)
  wanted:usize = int.add.wrap(xj,tail)
  available:usize = buffer.len(xo)
  fits:bool = compare.le(wanted,available)
  accept:bool = bool.and(xok,fits)
  branch accept complete(xs,xo,xi,xj,last) refuse()
block complete(ds:readbuf,do:mutbuf,di:usize,dj:usize,de:usize)
  actual:usize = call copy(ds,do,di,de,dj)
  result:u32 = int.cast(actual) {"mode":"wrap"}
  ret(result)
block refuse()
  error:u32 = const 4294967295
  ret(error)
end

fn at(data:mutbuf,pos:usize) -> (usize) effects(read,trap) entry(get)
block get(*)
  value:u64 = buffer.load.u64.le(data,pos)
  number:usize = int.cast(value) {"mode":"wrap"}
  ret(number)
end

# Return 0 to skip, 1 for a matching definition, 2 for an operand or
# loan origin and 3 for a collision.
fn choice(source:readbuf,records:mutbuf,index:usize,target:usize,last:usize) -> (u32) effects(read,trap) entry(start)
block start(*)
  word:u64 = buffer.load.u64.le(records,index)
  t30:u64 = const 30
  t50:u64 = const 50
  t58:u64 = const 58
  mask:u64 = const 255
  category:u64 = int.shr.checked(word,t58)
  seven:u64 = const 7
  eleven:u64 = const 11
  definitionNode:bool = compare.eq(category,seven)
  originNode:bool = compare.eq(category,eleven)
  base:u64 = int.shr.checked(word,t30)
  width:u64 = int.shr.checked(word,t50)
  len:u64 = bit.and(width,mask)
  size:usize = int.cast(len) {"mode":"wrap"}
  first:usize = call left(base)
  past:usize = int.add.wrap(first,size)
  z:usize = const 0
  label:usize = const 7
  finish:usize = call at(records,z)
  same:bool = call equal(source,label,finish,first,past)
  branch same span(source,records,word,target,last,definitionNode,originNode) skip()
block span(s:readbuf,w:mutbuf,token:u64,t:usize,e:usize,d:bool,l:bool)
  lo:usize = call left(token)
  hi:usize = call right(token)
  oldA:usize = const 8
  oldB:usize = const 16
  p:usize = call at(w,oldA)
  q:usize = call at(w,oldB)
  branch l loan(s,lo,hi,p,q) compare(s,t,e,d,lo,hi,p,q)
block loan(rs:readbuf,ra:usize,rb:usize,rp:usize,rq:usize)
  exact:bool = call loan_equal(rs,ra,rb,rp,rq)
  notDefinition:bool = const false
  jump decide(exact,notDefinition)
block compare(bs:readbuf,bt:usize,be:usize,bd:bool,ba:usize,bb:usize,bp:usize,bq:usize)
  collision:bool = call equal(bs,ba,bb,bt,be)
  replace:bool = call equal(bs,ba,bb,bp,bq)
  branch collision refuse() decide(replace,bd)
block decide(found:bool,defined:bool)
  branch found change(defined) skip()
block change(definition:bool)
  formal:u32 = const 1
  use:u32 = const 2
  action:u32 = select(definition,formal,use)
  ret(action)
block skip()
  ignore:u32 = const 0
  ret(ignore)
block refuse()
  fail:u32 = const 3
  ret(fail)
end

fn equal(text:readbuf,a:usize,b:usize,c:usize,d:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  first:usize = int.sub.wrap(b,a)
  second:usize = int.sub.wrap(d,c)
  same:bool = compare.eq(first,second)
  branch same scan(text,a,b,c) mismatch()
block scan(s:readbuf,i:usize,j:usize,k:usize)
  done:bool = compare.eq(i,j)
  branch done finish() read(s,i,j,k)
block read(r:readbuf,p:usize,q:usize,t:usize)
  left:u8 = buffer.load(r,p)
  right:u8 = buffer.load(r,t)
  ok:bool = compare.eq(left,right)
  one:usize = const 1
  next:usize = int.add.wrap(p,one)
  step:usize = int.add.wrap(t,one)
  branch ok scan(r,next,q,step) mismatch()
block finish()
  yes:bool = const true
  ret(yes)
block mismatch()
  no:bool = const false
  ret(no)
end

fn scan_name(src:readbuf,start:usize,stop:u8) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  maximum:usize = const 128
  last:usize = int.add.wrap(start,maximum)
  size:usize = buffer.len(src)
  jump scan(src,start,stop,start,last,size)
block scan(s:readbuf,base:usize,delimiter:u8,cursor:usize,limit:usize,length:usize)
  available:bool = compare.lt(cursor,length)
  short:bool = compare.le(cursor,limit)
  enough:bool = bool.and(available,short)
  branch enough read(s,base,delimiter,cursor,limit,length) fail()
block read(r:readbuf,a:usize,b:u8,i:usize,j:usize,n:usize)
  byte:u8 = buffer.load(r,i)
  first:bool = compare.eq(i,a)
  end:bool = compare.eq(byte,b)
  branch end check(r,a,i,n,first) valid(r,a,b,i,j,n,byte,first)
block valid(t:readbuf,lo:usize,boundary:u8,here:usize,hi:usize,count:usize,x:u8,initial:bool)
  capital:u8 = const 65
  upper:u8 = const 90
  small:u8 = const 97
  lower:u8 = const 122
  underscore:u8 = const 95
  zero:u8 = const 48
  nine:u8 = const 57
  ab:bool = compare.ge(x,capital)
  az:bool = compare.le(x,upper)
  uppercase:bool = bool.and(ab,az)
  lb:bool = compare.ge(x,small)
  lz:bool = compare.le(x,lower)
  lowercase:bool = bool.and(lb,lz)
  letter:bool = bool.or(uppercase,lowercase)
  under:bool = compare.eq(x,underscore)
  ident:bool = bool.or(letter,under)
  digit1:bool = compare.ge(x,zero)
  digit2:bool = compare.le(x,nine)
  digit:bool = bool.and(digit1,digit2)
  rest:bool = bool.not(initial)
  continuation:bool = bool.and(digit,rest)
  ok:bool = bool.or(ident,continuation)
  one:usize = const 1
  next:usize = int.add.wrap(here,one)
  branch ok scan(t,lo,boundary,next,hi,count) fail()
block check(cs:readbuf,ca:usize,ci:usize,cn:usize,empty:bool)
  branch empty fail() prefix(cs,ca,ci,cn)
block prefix(ps:readbuf,pa:usize,pi:usize,pn:usize)
  six:usize = const 6
  step:usize = const 8
  required:usize = int.add.wrap(pa,six)
  window:usize = int.add.wrap(pa,step)
  long:bool = compare.ge(pi,required)
  room:bool = compare.ge(pn,window)
  test:bool = bool.and(long,room)
  branch test reserved(ps,pa,pi) done(pi)
block reserved(vs:readbuf,va:usize,vi:usize)
  mask:u64 = const 281474976710655
  key:u64 = const 104871984914271
  word:u64 = buffer.load.u64.le(vs,va)
  token:u64 = bit.and(word,mask)
  reject:bool = compare.eq(token,key)
  branch reject fail() done(vi)
block done(result:usize)
  ret(result)
block fail()
  error:usize = const 0
  ret(error)
end

# Skip the explicit rename command before the assembly grammar begins.
# Its LF was required by scan_name, and its bytes share parser offsets.
fn command_end(src:readbuf) -> (u64) effects(read,trap) entry(begin)
block begin(*)
  zero:usize = const 0
  jump scan(src,zero)
block scan(s:readbuf,i:usize)
  ch:u8 = buffer.load(s,i)
  lf:u8 = const 10
  found:bool = compare.eq(ch,lf)
  one:usize = const 1
  next:usize = int.add.wrap(i,one)
  branch found done(next) scan(s,next)
block done(offset:usize)
  start:u64 = int.cast(offset) {"mode":"wrap"}
  ret(start)
end

# This consumer asks for source ranges only. The usual JSON sinks
# intentionally produce no Core. Call the normal assembler separately.
fn f19(s:readbuf,o:mutbuf,w:mutbuf,a:u64,b:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  ok:u64 = const 0
  ret(ok)
end

fn f20(o:mutbuf,w:mutbuf,ch:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  ok:u64 = const 0
  ret(ok)
end

# Only scalar definitions, actual uses and non-null loan origins
# participate in renaming. Pack the original 20-bit byte offset, 10-bit
# token length, 20-bit function offset, 8-bit length and 4-bit kind.
fn f21(w:mutbuf,kind:u64,path:u64,item:u64,start:u64,stop:u64,value_start:u64,value_end:u64,flags:u64) -> (u64) effects(read,write,trap) entry(begin)
block begin(*)
  seven:u64 = const 7
  eight:u64 = const 8
  eleven:u64 = const 11
  three:u64 = const 3
  def:bool = compare.eq(kind,seven)
  use:bool = compare.eq(kind,eight)
  loan:bool = compare.eq(kind,eleven)
  present:bool = compare.ne(flags,three)
  origin:bool = bool.and(loan,present)
  scalar:bool = bool.or(def,use)
  retain:bool = bool.or(scalar,origin)
  branch retain check(w,kind,start,stop) skip()
block check(m:mutbuf,k:u64,a:u64,b:u64)
  f:usize = const 160
  g:usize = const 168
  fnlo:u64 = buffer.load.u64.le(m,f)
  fnhi:u64 = buffer.load.u64.le(m,g)
  max:u64 = const 1048576
  length:u64 = int.sub.wrap(b,a)
  width:u64 = int.sub.wrap(fnhi,fnlo)
  maxname:u64 = const 128
  maxtoken:u64 = const 768
  room1:bool = compare.lt(a,max)
  room2:bool = compare.lt(fnlo,max)
  room3:bool = compare.le(length,maxtoken)
  room4:bool = compare.le(width,maxname)
  t1:bool = bool.and(room1,room2)
  t2:bool = bool.and(room3,room4)
  bounded:bool = bool.and(t1,t2)
  count:usize = const 144
  n:u64 = buffer.load.u64.le(m,count)
  scratch:usize = buffer.len(m)
  base:u64 = const 65536
  size:u64 = const 8
  delta:u64 = int.mul.wrap(n,size)
  location:u64 = int.add.wrap(base,delta)
  after64:u64 = int.add.wrap(location,size)
  after:usize = int.cast(after64) {"mode":"wrap"}
  space:bool = compare.le(after,scratch)
  valid:bool = bool.and(bounded,space)
  branch valid pack(m,k,a,length,fnlo,width,n,location) fail(m)
block pack(r:mutbuf,tag:u64,lo:u64,len:u64,fn:u64,flen:u64,total:u64,pos:u64)
  t20:u64 = const 20
  t30:u64 = const 30
  t50:u64 = const 50
  t58:u64 = const 58
  size1:u64 = int.shl.checked(len,t20)
  base2:u64 = int.shl.checked(fn,t30)
  size2:u64 = int.shl.checked(flen,t50)
  code:u64 = int.shl.checked(tag,t58)
  span:u64 = bit.or(lo,size1)
  label:u64 = bit.or(base2,size2)
  pair:u64 = bit.or(span,label)
  encoded:u64 = bit.or(pair,code)
  out:usize = int.cast(pos) {"mode":"wrap"}
  _ = buffer.store.u64.le(r,out,encoded)
  column:usize = const 144
  one:u64 = const 1
  updated:u64 = int.add.wrap(total,one)
  _ = buffer.store.u64.le(r,column,updated)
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

fn left(word:u64) -> (usize) effects() entry(begin)
block begin(*)
  mask:u64 = const 1048575
  addr:u64 = bit.and(word,mask)
  offset:usize = int.cast(addr) {"mode":"wrap"}
  ret(offset)
end

fn right(word:u64) -> (usize) effects(trap) entry(begin)
block begin(*)
  mask:u64 = const 1023
  shift:u64 = const 20
  width:u64 = int.shr.checked(word,shift)
  len:u64 = bit.and(width,mask)
  addr:usize = call left(word)
  count:usize = int.cast(len) {"mode":"wrap"}
  offset:usize = int.add.wrap(addr,count)
  ret(offset)
end

# JSON-escaped return_loans strings can only name ASCII formals.
# Compare each spelling byte or decoded four-hex-digit escape directly.
fn loan_equal(source:readbuf,first:usize,last:usize,lo:usize,hi:usize) -> (bool) effects(read,trap) entry(begin)
block begin(*)
  jump scan(source,first,last,lo,hi)
block scan(s:readbuf,a:usize,b:usize,c:usize,d:usize)
  done:bool = compare.eq(a,b)
  full:bool = compare.eq(c,d)
  branch done finish(full) name(s,a,b,c,d,full)
block name(ns:readbuf,na:usize,nb:usize,nc:usize,nd:usize,empty:bool)
  branch empty mismatch() byte(ns,na,nb,nc,nd)
block byte(ts:readbuf,ta:usize,tb:usize,tc:usize,td:usize)
  slash:u8 = const 92
  x:u8 = buffer.load(ts,ta)
  escaped:bool = compare.eq(x,slash)
  one:usize = const 1
  next:usize = int.add.wrap(ta,one)
  branch escaped check(ts,ta,tb,tc,td) test(ts,next,tb,tc,td,x)
block check(rs:readbuf,ra:usize,rb:usize,rc:usize,rd:usize)
  six:usize = const 6
  past:usize = int.add.wrap(ra,six)
  ok:bool = compare.le(past,rb)
  branch ok unicode(rs,ra,rb,rc,rd,past) mismatch()
block unicode(us:readbuf,ua:usize,ub:usize,uc:usize,ud:usize,after:usize)
  unit:usize = const 1
  i1:usize = int.add.wrap(ua,unit)
  i2:usize = int.add.wrap(i1,unit)
  i3:usize = int.add.wrap(i2,unit)
  i4:usize = int.add.wrap(i3,unit)
  i5:usize = int.add.wrap(i4,unit)
  u:u8 = const 117
  zero:u8 = const 48
  ch1:u8 = buffer.load(us,i1)
  ch2:u8 = buffer.load(us,i2)
  ch3:u8 = buffer.load(us,i3)
  ch4:u8 = buffer.load(us,i4)
  ch5:u8 = buffer.load(us,i5)
  e1:bool = compare.eq(ch1,u)
  e2:bool = compare.eq(ch2,zero)
  e3:bool = compare.eq(ch3,zero)
  e12:bool = bool.and(e1,e2)
  prefix:bool = bool.and(e12,e3)
  high:u8 = call hex(ch4)
  low:u8 = call hex(ch5)
  sixteen:u8 = const 16
  h:bool = compare.lt(high,sixteen)
  l:bool = compare.lt(low,sixteen)
  pair:bool = bool.and(h,l)
  valid:bool = bool.and(prefix,pair)
  tens:u8 = int.mul.wrap(high,sixteen)
  ascii:u8 = bit.or(tens,low)
  branch valid test(us,after,ub,uc,ud,ascii) mismatch()
block test(fs:readbuf,fa:usize,fb:usize,fc:usize,fd:usize,ch:u8)
  target:u8 = buffer.load(fs,fc)
  same:bool = compare.eq(ch,target)
  step:usize = const 1
  later:usize = int.add.wrap(fc,step)
  branch same scan(fs,fa,fb,later,fd) mismatch()
block finish(result:bool)
  ret(result)
block mismatch()
  missing:bool = const false
  ret(missing)
end

fn hex(ch:u8) -> (u8) effects() entry(start)
block start(*)
  zero:u8 = const 48
  diff:u8 = int.sub.wrap(ch,zero)
  ten:u8 = const 10
  digit:bool = compare.lt(diff,ten)
  bit:u8 = const 32
  folded:u8 = bit.or(ch,bit)
  a:u8 = const 97
  letter:u8 = int.sub.wrap(folded,a)
  six:u8 = const 6
  valid:bool = compare.lt(letter,six)
  upper:u8 = int.add.wrap(letter,ten)
  bad:u8 = const 255
  alt:u8 = select(valid,upper,bad)
  out:u8 = select(digit,diff,alt)
  ret(out)
end

