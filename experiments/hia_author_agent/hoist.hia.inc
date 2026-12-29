hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Input "hoist FUNCTION RESULT BEFORE" LF followed by admitted HIA text.
# Return a read-only candidate or refuse. Never infer the desired order.
fn hoist(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  size:usize = buffer.len(source)
  minimum:usize = const 13
  room:bool = compare.ge(size,minimum)
  branch room command(source,output,work,size) fail()
block command(cs:readbuf,co:mutbuf,cw:mutbuf,cn:usize)
  start:usize = const 0
  prefix:u64 = buffer.load.u64.le(cs,start)
  mask:u64 = const 281474976710655
  tag:u64 = bit.and(prefix,mask)
  mark:u64 = const 35684524584808
  matched:bool = compare.eq(tag,mark)
  first:usize = const 6
  blank:u8 = const 32
  lf:u8 = const 10
  unit:usize = const 1
  fnend:usize = call scan_name(cs,first,blank)
  a:usize = int.add.wrap(fnend,unit)
  b:usize = call scan_name(cs,a,blank)
  c:usize = int.add.wrap(b,unit)
  d:usize = call scan_name(cs,c,lf)
  base:usize = int.add.wrap(d,unit)
  valid1:bool = compare.ne(fnend,start)
  valid2:bool = compare.ne(b,start)
  valid3:bool = compare.ne(d,start)
  names:bool = bool.and(valid1,valid2)
  complete:bool = bool.and(names,valid3)
  checked:u64 = call f22(cs)
  zero:u64 = const 0
  ok:bool = compare.eq(checked,zero)
  preflight:bool = bool.and(matched,ok)
  valid:bool = bool.and(complete,preflight)
  branch valid parse(cs,co,cw,cn,base,fnend,a,b,c,d) fail()
block parse(ps:readbuf,po:mutbuf,pw:mutbuf,pn:usize,pb:usize,pf:usize,pa:usize,pe:usize,pc:usize,pd:usize)
  low:usize = const 65536
  high:usize = const 65544
  ptr:usize = const 65552
  doc:usize = const 65560
  area:u64 = const 65568
  file:u64 = const 0
  from:u64 = int.cast(pb) {"mode":"wrap"}
  stop:u64 = int.cast(pn) {"mode":"wrap"}
  _ = buffer.store.u64.le(pw,low,from)
  _ = buffer.store.u64.le(pw,high,stop)
  _ = buffer.store.u64.le(pw,ptr,area)
  _ = buffer.store.u64.le(pw,doc,file)
  positionFlag:usize = const 136
  enable:u64 = const 1
  _ = buffer.store.u64.le(pw,positionFlag,enable)
  status:u32 = call f0(ps,po,pw)
  success:u32 = const 0
  parsed:bool = compare.eq(status,success)
  limit:usize = call at(pw,ptr)
  branch parsed bind(ps,po,pw,pb,pf,pa,pe,pc,pd,limit) fail()
block bind(bs:readbuf,bo:mutbuf,bw:mutbuf,bb:usize,bf:usize,ba:usize,be:usize,bc:usize,bd:usize,bn:usize)
  empty:u8 = const 0
  _ = buffer.fill(bo,empty)
  yes:bool = const true
  no:bool = const false
  labels:bool = call link(bs,bo,bw,bn,yes)
  values:bool = call link(bs,bo,bw,bn,no)
  linked:bool = bool.and(labels,values)
  branch linked choose(bs,bo,bw,bb,bf,ba,be,bc,bd,bn) fail()
block choose(ss:readbuf,so:mutbuf,sw:mutbuf,sb:usize,sf:usize,sa:usize,se:usize,sc:usize,sd:usize,sn:usize)
  moving:usize = call find_result(ss,sw,sn,sf,sa,se)
  anchor:usize = call find_result(ss,sw,sn,sf,sc,sd)
  missing:usize = const 0
  present:bool = compare.ne(anchor,missing)
  later:bool = compare.gt(moving,anchor)
  ordered:bool = bool.and(present,later)
  branch ordered inspect(ss,so,sw,sb,sn,anchor,moving) fail()
block inspect(is:readbuf,io:mutbuf,iw:mutbuf,ib:usize,in:usize,ia:usize,im:usize)
  dest:usize,lo:usize,hi:usize = call window(is,iw,in,ia,im)
  found:bool = compare.gt(dest,ib)
  branch found splice(is,io,ib,dest,lo,hi) fail()
block splice(s:readbuf,o:mutbuf,basePos:usize,where:usize,left:usize,right:usize)
  z:usize = const 0
  end:usize = buffer.len(s)
  before:usize = int.sub.wrap(where,basePos)
  middle:usize = int.sub.wrap(left,where)
  length:usize = int.sub.wrap(right,left)
  suffix:usize = int.sub.wrap(end,right)
  next:usize = int.add.wrap(before,length)
  tail:usize = int.sub.wrap(right,basePos)
  _ = buffer.copy_range(o,s,z,basePos,before)
  _ = buffer.copy_range(o,s,before,left,length)
  _ = buffer.copy_range(o,s,next,where,middle)
  _ = buffer.copy_range(o,s,tail,right,suffix)
  total:usize = int.sub.wrap(end,basePos)
  result:u32 = int.cast(total) {"mode":"wrap"}
  ret(result)
block fail()
  error:u32 = const 4294967295
  ret(error)
end

# Only a primary instruction result in the selected function can name
# either endpoint. The spelling of a block or a callee cannot match.
fn find_result(src:readbuf,w:mutbuf,end:usize,fnend:usize,a:usize,b:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  origin:usize = const 65568
  no:bool = const false
  jump next(src,w,origin,end,fnend,a,b,no)
block next(s:readbuf,m:mutbuf,i:usize,n:usize,f:usize,x:usize,y:usize,active:bool)
  done:bool = compare.eq(i,n)
  branch done fail() visit(s,m,i,n,f,x,y,active)
block visit(vs:readbuf,vm:mutbuf,vi:usize,vn:usize,vf:usize,vx:usize,vy:usize,state:bool)
  word:u64 = buffer.load.u64.le(vm,vi)
  tag:u64 = call role(word)
  lo:usize = call left(word)
  hi:usize = call right(word)
  first:usize = const 6
  symbol:bool = call equal(vs,lo,hi,first,vf)
  value:bool = call equal(vs,lo,hi,vx,vy)
  three:u64 = const 3
  thirteen:u64 = const 13
  fn:bool = compare.eq(tag,three)
  local:bool = select(fn,symbol,state)
  output:bool = compare.eq(tag,thirteen)
  wanted:bool = bool.and(value,local)
  match:bool = bool.and(wanted,output)
  step:usize = const 16
  advance:usize = int.add.wrap(vi,step)
  branch match found(vi) next(vs,vm,advance,vn,vf,vx,vy,local)
block found(index:usize)
  ret(index)
block fail()
  zero:usize = const 0
  ret(zero)
end

# Consume exactly the span of instruction groups from anchor through
# moving. Require contiguous pure lines, plus attached comments. A
# jump, call, empty output instruction, block or blank line is a fence.
fn window(src:readbuf,w:mutbuf,end:usize,anchor:usize,moving:usize) -> (usize,usize,usize) effects(read,trap) entry(begin)
block begin(*)
  empty:usize = const 0
  jump inspect(src,w,end,anchor,moving,anchor,empty,empty)
block inspect(s:readbuf,m:mutbuf,n:usize,a:usize,b:usize,i:usize,first:usize,prior:usize)
  word:u64 = buffer.load.u64.le(m,i)
  tag:u64 = call role(word)
  result:u64 = const 13
  isop:bool = compare.eq(tag,result)
  branch isop check(s,m,n,a,b,i,first,prior,word,isop) fail()
block check(cs:readbuf,cw:mutbuf,cn:usize,ca:usize,cb:usize,ci:usize,cf:usize,cp:usize,raw:u64,op:bool)
  start:usize = call left(raw)
  lo:usize,hi:usize = call opcode_span(cs,start,op)
  allowed:bool = call pure(cs,lo,hi)
  slot:u64 = call item(raw)
  zero:u64 = const 0
  primary:bool = compare.eq(slot,zero)
  permitted:bool = bool.and(allowed,primary)
  row:usize = call beginning(cs,start)
  head:usize = call leading(cs,row)
  lf:u8 = const 10
  count:usize = const 1
  tail:usize = call following(cs,hi,lf,count)
  atStart:bool = compare.eq(ca,ci)
  insert:usize = select(atStart,head,cf)
  continuous:bool = compare.eq(cp,head)
  adjacent:bool = bool.or(atStart,continuous)
  valid:bool = bool.and(permitted,adjacent)
  branch valid args(cs,cw,cn,ca,cb,ci,insert,head,tail) fail()
block args(xs:readbuf,xw:mutbuf,xn:usize,xa:usize,xb:usize,xi:usize,xf:usize,xh:usize,xt:usize)
  last:bool = compare.eq(xi,xb)
  threshold:usize = select(last,xa,xi)
  after:usize = call operands_end(xw,xn,xi,threshold)
  advanced:bool = compare.gt(after,xi)
  branch advanced next(xs,xw,xn,xa,xb,after,xf,xh,xt,last) fail()
block next(rs:readbuf,rw:mutbuf,rn:usize,ra:usize,rb:usize,ri:usize,rf:usize,rh:usize,rt:usize,stop:bool)
  branch stop emit(rf,rh,rt) more(rs,rw,rn,ra,rb,ri,rf,rt)
block more(ts:readbuf,tw:mutbuf,tn:usize,ta:usize,tb:usize,ti:usize,tf:usize,tt:usize)
  inside:bool = compare.le(ti,tb)
  branch inside inspect(ts,tw,tn,ta,tb,ti,tf,tt) fail()
block emit(dest:usize,left:usize,right:usize)
  ret(dest,left,right)
block fail()
  none:usize = const 0
  ret(none,none,none)
end

# Resolver pointers are ordered by source. All arguments of the moving
# result must resolve strictly before the new position.
fn operands_end(work:mutbuf,end:usize,position:usize,cut:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  limit:usize = call address(cut)
  number:u64 = call line(work,position)
  step:usize = const 16
  initial:usize = int.add.wrap(position,step)
  jump scan(work,end,initial,limit,number)
block scan(w:mutbuf,n:usize,i:usize,k:usize,l:u64)
  done:bool = compare.eq(i,n)
  branch done finish(i) read(w,n,i,k,l)
block read(rw:mutbuf,rn:usize,ri:usize,rk:usize,rl:u64)
  raw:u64 = buffer.load.u64.le(rw,ri)
  role:u64 = call role(raw)
  fourteen:u64 = const 14
  arg:bool = compare.eq(role,fourteen)
  row:u64 = call line(rw,ri)
  here:bool = compare.eq(row,rl)
  use:bool = bool.and(arg,here)
  branch use check(rw,rn,ri,rk,rl,raw) finish(ri)
block check(cw:mutbuf,cn:usize,ci:usize,ck:usize,cl:u64,word:u64)
  resolved:usize = call pointer(word)
  prior:bool = compare.lt(resolved,ck)
  stride:usize = const 16
  after:usize = int.add.wrap(ci,stride)
  branch prior scan(cw,cn,after,ck,cl) fail()
block finish(result:usize)
  ret(result)
block fail()
  bad:usize = const 0
  ret(bad)
end

fn beginning(src:readbuf,pos:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  jump loop(src,pos)
block loop(s:readbuf,i:usize)
  step:usize = const 1
  prev:usize = int.sub.wrap(i,step)
  ch:u8 = buffer.load(s,prev)
  lf:u8 = const 10
  first:bool = compare.eq(ch,lf)
  branch first done(i) loop(s,prev)
block done(result:usize)
  ret(result)
end

# Attach the maximal immediately preceding group of hash comments to
# each instruction. Indentation is ASCII space or tab. Keep LF or CRLF.
fn leading(src:readbuf,pos:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  jump next(src,pos)
block next(s:readbuf,i:usize)
  step:usize = const 1
  prev:usize = int.sub.wrap(i,step)
  head:usize = call beginning(s,prev)
  jump trim(s,i,head,head)
block trim(t:readbuf,at:usize,lo:usize,cursor:usize)
  byte:u8 = buffer.load(t,cursor)
  space:u8 = const 32
  tab:u8 = const 9
  a:bool = compare.eq(byte,space)
  b:bool = compare.eq(byte,tab)
  white:bool = bool.or(a,b)
  unit:usize = const 1
  advance:usize = int.add.wrap(cursor,unit)
  branch white trim(t,at,lo,advance) classify(t,at,lo,byte)
block classify(cs:readbuf,ci:usize,cp:usize,ch:u8)
  hash:u8 = const 35
  comment:bool = compare.eq(ch,hash)
  branch comment next(cs,cp) done(ci)
block done(result:usize)
  ret(result)
end

# Exact ASCII words up to eight bytes, with the earliest byte high.
fn packed(src:readbuf,a:usize,b:usize) -> (u64) effects(read,trap) entry(begin)
block begin(*)
  zero:u64 = const 0
  jump next(src,a,b,zero)
block next(s:readbuf,i:usize,n:usize,x:u64)
  end:bool = compare.eq(i,n)
  branch end done(x) add(s,i,n,x)
block add(t:readbuf,j:usize,m:usize,y:u64)
  ch:u8 = buffer.load(t,j)
  value:u64 = int.cast(ch) {"mode":"wrap"}
  radix:u64 = const 256
  old:u64 = int.mul.wrap(y,radix)
  acc:u64 = bit.or(old,value)
  one:usize = const 1
  after:usize = int.add.wrap(j,one)
  jump next(t,after,m,acc)
block done(result:u64)
  ret(result)
end

# Positive list. Both endpoints and every crossed instruction must
# have one total, scalar result. The host separately checks the catalog.
fn pure(src:readbuf,a:usize,b:usize) -> (bool) effects(read,trap) entry(begin)
block begin(*)
  size:usize = int.sub.wrap(b,a)
  twelve:usize = const 12
  eight:usize = const 8
  fits:bool = compare.le(size,twelve)
  few:bool = compare.le(size,eight)
  branch fits classify(src,a,b,few) fail()
block classify(cs:readbuf,ca:usize,cb:usize,small:bool)
  branch small single(cs,ca,cb) pair(cs,ca,cb)
block single(ss:readbuf,sa:usize,sb:usize)
  short:u64 = call packed(ss,sa,sb)
  # const
  sKey0:u64 = const 427071271796
  sHit0:bool = compare.eq(short,sKey0)
  # bit.and
  sKey1:u64 = const 27700495432904292
  sHit1:bool = compare.eq(short,sKey1)
  sOk1:bool = bool.or(sHit0,sHit1)
  # bit.or
  sKey2:u64 = const 108205060288370
  sHit2:bool = compare.eq(short,sKey2)
  sOk2:bool = bool.or(sOk1,sHit2)
  # bit.xor
  sKey3:u64 = const 27700495434411890
  sHit3:bool = compare.eq(short,sKey3)
  sOk3:bool = bool.or(sOk2,sHit3)
  # bit.not
  sKey4:u64 = const 27700495433756532
  sHit4:bool = compare.eq(short,sKey4)
  sOk4:bool = bool.or(sOk3,sHit4)
  # bool.not
  sKey5:u64 = const 7093010448557961076
  sHit5:bool = compare.eq(short,sKey5)
  sOk5:bool = bool.or(sOk4,sHit5)
  # bool.and
  sKey6:u64 = const 7093010448557108836
  sHit6:bool = compare.eq(short,sKey6)
  sOk6:bool = bool.or(sOk5,sHit6)
  # bool.or
  sKey7:u64 = const 27707072064679794
  sHit7:bool = compare.eq(short,sKey7)
  sOk7:bool = bool.or(sOk6,sHit7)
  # select
  sKey8:u64 = const 126879447475060
  sHit8:bool = compare.eq(short,sKey8)
  sOk8:bool = bool.or(sOk7,sHit8)
  ret(sOk8)
block pair(ps:readbuf,pa:usize,pb:usize)
  part:usize = const 8
  mid:usize = int.add.wrap(pa,part)
  prefix:u64 = call packed(ps,pa,mid)
  suffix:u64 = call packed(ps,mid,pb)
  # int.add.
  iKey0:u64 = const 7597137363971892270
  iHit0:bool = compare.eq(prefix,iKey0)
  # int.sub.
  iKey1:u64 = const 7597137364274995758
  iHit1:bool = compare.eq(prefix,iKey1)
  iOk1:bool = bool.or(iHit0,iHit1)
  # int.mul.
  iKey2:u64 = const 7597137364174335022
  iHit2:bool = compare.eq(prefix,iKey2)
  iOk2:bool = bool.or(iOk1,iHit2)
  # wrap
  wKey0:u64 = const 2003984752
  wHit0:bool = compare.eq(suffix,wKey0)
  # compare.
  cKey0:u64 = const 7165065861608400174
  cHit0:bool = compare.eq(prefix,cKey0)
  # eq
  eKey0:u64 = const 25969
  eHit0:bool = compare.eq(suffix,eKey0)
  # ne
  eKey1:u64 = const 28261
  eHit1:bool = compare.eq(suffix,eKey1)
  eOk1:bool = bool.or(eHit0,eHit1)
  # gt
  eKey2:u64 = const 26484
  eHit2:bool = compare.eq(suffix,eKey2)
  eOk2:bool = bool.or(eOk1,eHit2)
  # ge
  eKey3:u64 = const 26469
  eHit3:bool = compare.eq(suffix,eKey3)
  eOk3:bool = bool.or(eOk2,eHit3)
  # lt
  eKey4:u64 = const 27764
  eHit4:bool = compare.eq(suffix,eKey4)
  eOk4:bool = bool.or(eOk3,eHit4)
  # le
  eKey5:u64 = const 27749
  eHit5:bool = compare.eq(suffix,eKey5)
  eOk5:bool = bool.or(eOk4,eHit5)
  wrap:bool = bool.and(iOk2,wHit0)
  comparison:bool = bool.and(cHit0,eOk5)
  match:bool = bool.or(wrap,comparison)
  ret(match)
block fail()
  no:bool = const false
  ret(no)
end

