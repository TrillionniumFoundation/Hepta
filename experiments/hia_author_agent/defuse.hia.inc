hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Input is "uses FUNCTION NAME" LF followed by an admitted HIA module.
# The query line is outside both the reported byte and line coordinates.
fn usages(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  minimum:usize = const 10
  size:usize = buffer.len(source)
  ready:bool = compare.ge(size,minimum)
  branch ready command(source,output,work) fail()
block command(cs:readbuf,co:mutbuf,cw:mutbuf)
  base:usize = const 0
  mask:u64 = const 1099511627775
  prefix:u64 = const 139374982005
  word:u64 = buffer.load.u64.le(cs,base)
  token:u64 = bit.and(word,mask)
  correct:bool = compare.eq(token,prefix)
  five:usize = const 5
  blank:u8 = const 32
  lf:u8 = const 10
  one:usize = const 1
  fe:usize = call scan_name(cs,five,blank)
  a:usize = int.add.wrap(fe,one)
  b:usize = call scan_name(cs,a,lf)
  fnok:bool = compare.ne(fe,base)
  nameok:bool = compare.ne(b,base)
  names:bool = bool.and(fnok,nameok)
  valid:bool = bool.and(correct,names)
  branch valid parse(cs,co,cw,a,b) fail()
block parse(ps:readbuf,po:mutbuf,pw:mutbuf,pa:usize,pb:usize)
  flag:usize = const 136
  active:u64 = const 1
  _ = buffer.store.u64.le(pw,flag,active)
  status:u32 = call f0(ps,po,pw)
  success:u32 = const 0
  parsed:bool = compare.eq(status,success)
  branch parsed begin_rows(ps,po,pw,pa,pb) fail()
block begin_rows(rs:readbuf,ro:mutbuf,rw:mutbuf,ra:usize,rb:usize)
  slot:usize = const 144
  count:usize = call at(rw,slot)
  stride:usize = const 128
  first:usize = const 65536
  bytes:usize = int.mul.wrap(count,stride)
  endpos:usize = int.add.wrap(first,bytes)
  jump locate(rs,ro,rw,ra,rb,first,endpos)
block locate(ls:readbuf,lo:mutbuf,lw:mutbuf,la:usize,lb:usize,idx:usize,last:usize)
  more:bool = compare.lt(idx,last)
  branch more inspect(ls,lo,lw,la,lb,idx,last) fail()
block inspect(is:readbuf,io:mutbuf,iw:mutbuf,ia:usize,ib:usize,ix:usize,ie:usize)
  seven:usize = const 7
  kind:usize = call at(iw,ix)
  definition:bool = compare.eq(kind,seven)
  width:usize = const 128
  advance:usize = int.add.wrap(ix,width)
  branch definition select_type(is,io,iw,ia,ib,ix,ie) locate(is,io,iw,ia,ib,advance,ie)
block select_type(ts:readbuf,to:mutbuf,tw:mutbuf,ta:usize,tb:usize,primary:usize,te:usize)
  fiftysix:usize = const 56
  after:usize = call field(tw,primary,fiftysix)
  yes:bool = const true
  no:bool = const false
  c:usize = call boundary(ts,after,yes)
  d:usize = call boundary(ts,c,no)
  start:usize = const 65536
  pos:usize = call header(to)
  present:bool = compare.lt(c,d)
  branch present visit(ts,to,tw,ta,tb,primary,c,d,start,te,pos) fail()
block visit(s:readbuf,o:mutbuf,w:mutbuf,qa:usize,qb:usize,def:usize,tc:usize,td:usize,i:usize,k:usize,p:usize)
  done:bool = compare.eq(i,k)
  branch done finish(p) show(s,o,w,qa,qb,def,tc,td,i,k,p)
block show(vs:readbuf,vo:mutbuf,vw:mutbuf,va:usize,vb:usize,vd:usize,vc:usize,vh:usize,vi:usize,vk:usize,vp:usize)
  chosen:bool = compare.eq(vi,vd)
  next:usize = call row(vs,vo,vw,vi,vp,va,vb,vc,vh,chosen)
  step:usize = const 128
  following:usize = int.add.wrap(vi,step)
  ok:bool = compare.gt(next,vp)
  branch ok visit(vs,vo,vw,va,vb,vd,vc,vh,following,vk,next) fail()
block finish(total:usize)
  result:u32 = int.cast(total) {"mode":"wrap"}
  ret(result)
block fail()
  error:u32 = const 4294967295
  ret(error)
end

# Filter as each position arrives. Only the selected binding consumes
# position storage. In particular, a call's callee and a branch target
# never enter this set. Neither do null origins or synthetic (*) values.
fn matched(src:readbuf,w:mutbuf,kind:u64,path:u64,item:u64,start:u64,stop:u64,value_start:u64,value_end:u64,flags:u64) -> (u64) effects(read,write,trap) entry(begin)
block begin(*)
  seven:u64 = const 7
  eight:u64 = const 8
  eleven:u64 = const 11
  two:u64 = const 2
  isdef:bool = compare.eq(kind,seven)
  isuse:bool = compare.eq(kind,eight)
  origin:bool = compare.eq(kind,eleven)
  named:bool = compare.eq(flags,two)
  loan:bool = bool.and(origin,named)
  ordinary:bool = bool.or(isdef,isuse)
  relevant:bool = bool.or(ordinary,loan)
  branch relevant check(src,w,kind,path,item,start,stop,value_start,value_end,flags) skip()
block check(s:readbuf,m:mutbuf,k:u64,p:u64,i:u64,a:u64,b:u64,c:u64,d:u64,f:u64)
  first:usize = const 5
  blank:u8 = const 32
  last:usize = call scan_name(s,first,blank)
  fs:usize = const 160
  fe:usize = const 168
  lo:usize = call at(m,fs)
  hi:usize = call at(m,fe)
  target:bool = call equal(s,first,last,lo,hi)
  branch target value(s,m,k,p,i,a,b,c,d,f,last) skip()
block value(vs:readbuf,vm:mutbuf,vk:u64,vp:u64,vi:u64,va:u64,vb:u64,vc:u64,vd:u64,vf:u64,space:usize)
  one:usize = const 1
  lf:u8 = const 10
  from:usize = int.add.wrap(space,one)
  to:usize = call scan_name(vs,from,lf)
  left:usize = int.cast(va) {"mode":"wrap"}
  right:usize = int.cast(vb) {"mode":"wrap"}
  # loan_equal also compares ordinary ASCII when no escape is present.
  same:bool = call loan_equal(vs,left,right,from,to)
  branch same retain(vm,vk,vp,vi,va,vb,vc,vd,vf) skip()
block retain(rw:mutbuf,rk:u64,rp:u64,ri:u64,ra:u64,rb:u64,rc:u64,rd:u64,rf:u64)
  result:u64 = call f21(rw,rk,rp,ri,ra,rb,rc,rd,rf)
  ret(result)
block skip()
  zero:u64 = const 0
  ret(zero)
end

fn field(w:mutbuf,i:usize,delta:usize) -> (usize) effects(read,trap) entry(read)
block read(*)
  index:usize = int.add.wrap(i,delta)
  value:usize = call at(w,index)
  ret(value)
end

# kind site function name type block opcode op item line start end line_start line_end
fn header(o:mutbuf) -> (usize) effects(write,trap) entry(emit)
block emit(*)
  at0:usize = const 0
  bytes0:u64 = const 8388362265131116907
  _ = buffer.store.u64.le(o,at0,bytes0)
  at8:usize = const 8
  bytes8:u64 = const 7598807797348043109
  _ = buffer.store.u64.le(o,at8,bytes8)
  at16:usize = const 16
  bytes16:u64 = const 677067584214494831
  _ = buffer.store.u64.le(o,at16,bytes16)
  at24:usize = const 24
  bytes24:u64 = const 8028900028190849396
  _ = buffer.store.u64.le(o,at24,bytes24)
  at32:usize = const 32
  bytes32:u64 = const 7237112460758051683
  _ = buffer.store.u64.le(o,at32,bytes32)
  at40:usize = const 40
  bytes40:u64 = const 7310583584391104869
  _ = buffer.store.u64.le(o,at40,bytes40)
  at48:usize = const 48
  bytes48:u64 = const 8289268114041604461
  _ = buffer.store.u64.le(o,at48,bytes48)
  at56:usize = const 56
  bytes56:u64 = const 7236832742513729908
  _ = buffer.store.u64.le(o,at56,bytes56)
  at64:usize = const 64
  bytes64:u64 = const 8391155419970104329
  _ = buffer.store.u64.le(o,at64,bytes64)
  at72:usize = const 72
  bytes72:u64 = const 7308895158004904545
  _ = buffer.store.u64.le(o,at72,bytes72)
  at80:usize = const 80
  bytes80:u64 = const 44634629471
  _ = buffer.store.u64.le(o,at80,bytes80)
  pos:usize = const 85
  ret(pos)
end

# Each u64 below holds an ASCII spelling including the trailing TAB.
fn tag(o:mutbuf,pos:usize,word:u64) -> (usize) effects(write,trap) entry(emit)
block emit(*)
  _ = buffer.store.u64.le(o,pos,word)
  jump scan(pos,word)
block scan(p:usize,n:u64)
  one:usize = const 1
  eight:u64 = const 8
  zero:u64 = const 0
  step:usize = int.add.wrap(p,one)
  rest:u64 = int.shr.checked(n,eight)
  done:bool = compare.eq(rest,zero)
  branch done finish(step) scan(step,rest)
block finish(next:usize)
  ret(next)
end

fn kinds(o:mutbuf,pos:usize,path:usize,chosen:bool) -> (usize) effects(write,trap) entry(emit)
block emit(*)
  p11:usize = const 11
  p12:usize = const 12
  p13:usize = const 13
  p14:usize = const 14
  p15:usize = const 15
  p16:usize = const 16
  p17:usize = const 17
  p18:usize = const 18
  p19:usize = const 19
  p24:usize = const 24
  formal:bool = compare.eq(path,p11)
  param:bool = compare.eq(path,p12)
  out:bool = compare.eq(path,p13)
  arg:bool = compare.eq(path,p14)
  values:bool = compare.eq(path,p15)
  transfer:bool = compare.eq(path,p16)
  taken:bool = compare.eq(path,p17)
  other:bool = compare.eq(path,p18)
  condition:bool = compare.eq(path,p19)
  loan:bool = compare.eq(path,p24)
  defName:u64 = const 157705572
  echoName:u64 = const 40523817829
  useName:u64 = const 157643637
  loanName:u64 = const 40506584940
  ref:u64 = select(loan,loanName,useName)
  more:u64 = select(param,echoName,ref)
  kind:u64 = select(chosen,defName,more)
  mid:usize = call tag(o,pos,kind)
  formalName:u64 = const 2652440494239590
  blockName:u64 = const 10356834397282
  resultName:u64 = const 2661283966182770
  argName:u64 = const 157774433
  returnName:u64 = const 2654712666285426
  jumpName:u64 = const 40540927338
  thenName:u64 = const 40506845300
  elseName:u64 = const 40356768869
  condName:u64 = const 40339664739
  originName:u64 = const 2654673775981167
  a:u64 = select(condition,condName,originName)
  b:u64 = select(other,elseName,a)
  c:u64 = select(taken,thenName,b)
  d:u64 = select(transfer,jumpName,c)
  e:u64 = select(values,returnName,d)
  f:u64 = select(arg,argName,e)
  g:u64 = select(out,resultName,f)
  h:u64 = select(param,blockName,g)
  label:u64 = select(formal,formalName,h)
  result:usize = call tag(o,mid,label)
  ret(result)
end

fn text(s:readbuf,o:mutbuf,pos:usize,lo:usize,hi:usize) -> (usize) effects(read,write,trap) entry(emit)
block emit(*)
  next:usize = call copy(s,o,lo,hi,pos)
  tab:u8 = const 9
  _ = buffer.store(o,next,tab)
  one:usize = const 1
  after:usize = int.add.wrap(next,one)
  ret(after)
end

# Decimal fields are <= 1048576, including the exclusive EOF byte.
fn number(o:mutbuf,pos:usize,n:usize,delim:u8) -> (usize) effects(write,trap) entry(begin)
block begin(*)
  million:usize = const 1000000
  jump scale(o,pos,n,delim,million)
block scale(s:mutbuf,p:usize,x:usize,sep:u8,power:usize)
  ten:usize = const 10
  one:usize = const 1
  enough:bool = compare.ge(x,power)
  units:bool = compare.eq(power,one)
  ready:bool = bool.or(enough,units)
  reduced:usize = int.div.checked(power,ten)
  branch ready digit(s,p,x,sep,power) scale(s,p,x,sep,reduced)
block digit(d:mutbuf,k:usize,v:usize,endchar:u8,weight:usize)
  base:usize = const 10
  zero:usize = const 0
  step:usize = const 1
  q:usize = int.div.checked(v,weight)
  rem:usize = int.rem.checked(v,weight)
  low:u8 = int.cast(q) {"mode":"wrap"}
  ascii:u8 = const 48
  ch:u8 = int.add.wrap(ascii,low)
  _ = buffer.store(d,k,ch)
  next:usize = int.add.wrap(k,step)
  rest:usize = int.div.checked(weight,base)
  done:bool = compare.eq(rest,zero)
  branch done finish(d,next,endchar) digit(d,next,rem,endchar,rest)
block finish(f:mutbuf,i:usize,last:u8)
  _ = buffer.store(f,i,last)
  unit:usize = const 1
  result:usize = int.add.wrap(i,unit)
  ret(result)
end

# The leading command guarantees an LF before the first source line.
# Keep indentation and comments. Exclude the CR in CRLF endings.
fn line_span(src:readbuf,lo:usize,hi:usize) -> (usize,usize) effects(read,trap) entry(begin)
block begin(*)
  len:usize = buffer.len(src)
  jump left(src,lo,hi,len)
block left(s:readbuf,a:usize,b:usize,n:usize)
  one:usize = const 1
  prev:usize = int.sub.wrap(a,one)
  ch:u8 = buffer.load(s,prev)
  lf:u8 = const 10
  first:bool = compare.eq(ch,lf)
  branch first right(s,a,b,n) left(s,prev,b,n)
block right(r:readbuf,i:usize,j:usize,k:usize)
  endfile:bool = compare.eq(j,k)
  branch endfile trim(r,i,j) read(r,i,j,k)
block read(t:readbuf,ta:usize,tb:usize,tn:usize)
  unit:usize = const 1
  c:u8 = buffer.load(t,tb)
  newline:u8 = const 10
  last:bool = compare.eq(c,newline)
  after:usize = int.add.wrap(tb,unit)
  branch last trim(t,ta,tb) right(t,ta,after,tn)
block trim(z:readbuf,start:usize,stop:usize)
  step:usize = const 1
  back:usize = int.sub.wrap(stop,step)
  byte:u8 = buffer.load(z,back)
  cr:u8 = const 13
  drop:bool = compare.eq(byte,cr)
  high:usize = select(drop,back,stop)
  ret(start,high)
end

# The fourth '(' in any admitted function signature introduces entry.
# Operation mnemonics follow the first '=' in an instruction.
fn following(src:readbuf,pos:usize,delimiter:u8,count:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  jump scan(src,pos,delimiter,count)
block scan(s:readbuf,i:usize,c:u8,n:usize)
  byte:u8 = buffer.load(s,i)
  found:bool = compare.eq(byte,c)
  unit:usize = const 1
  zero:usize = const 0
  dec:usize = int.sub.wrap(n,unit)
  remain:usize = select(found,dec,n)
  end:bool = compare.eq(remain,zero)
  next:usize = int.add.wrap(i,unit)
  branch end finish(next) scan(s,next,c,remain)
block finish(result:usize)
  ret(result)
end

fn block_span(src:readbuf,w:mutbuf,i:usize,path:usize) -> (usize,usize) effects(read,trap) entry(begin)
block begin(*)
  eleven:usize = const 11
  twentyfour:usize = const 24
  param:bool = compare.eq(path,eleven)
  origin:bool = compare.eq(path,twentyfour)
  signature:bool = bool.or(param,origin)
  branch signature declared(src,w,i) actual(w,i)
block declared(s:readbuf,m:mutbuf,k:usize)
  fn:usize = const 104
  pos:usize = call field(m,k,fn)
  open:u8 = const 40
  four:usize = const 4
  a:usize = call following(s,pos,open,four)
  no:bool = const false
  b:usize = call boundary(s,a,no)
  ret(a,b)
block actual(v:mutbuf,j:usize)
  start:usize = const 112
  stop:usize = const 120
  low:usize = call field(v,j,start)
  high:usize = call field(v,j,stop)
  ret(low,high)
end

fn opcode_span(src:readbuf,line:usize,isop:bool) -> (usize,usize) effects(read,trap) entry(begin)
block begin(*)
  branch isop rhs(src,line) keyword(src,line)
block rhs(rs:readbuf,rp:usize)
  eq:u8 = const 61
  one:usize = const 1
  after:usize = call following(rs,rp,eq,one)
  jump keyword(rs,after)
block keyword(ks:readbuf,kp:usize)
  yes:bool = const true
  first:usize = call boundary(ks,kp,yes)
  jump part(ks,first,first)
block part(s:readbuf,a:usize,i:usize)
  no:bool = const false
  end:usize = call boundary(s,i,no)
  byte:u8 = buffer.load(s,end)
  dot:u8 = const 46
  another:bool = compare.eq(byte,dot)
  unit:usize = const 1
  following:usize = int.add.wrap(end,unit)
  branch another part(s,a,following) finish(a,end)
block finish(lo:usize,hi:usize)
  ret(lo,hi)
end

fn index_field(o:mutbuf,pos:usize,w:mutbuf,k:usize,isop:bool) -> (usize) effects(read,write,trap) entry(begin)
block begin(*)
  branch isop ordinal(o,pos,w,k) none(o,pos)
block ordinal(t:mutbuf,p:usize,m:mutbuf,i:usize)
  slot:usize = const 32
  op:usize = call field(m,i,slot)
  tab:u8 = const 9
  end:usize = call number(t,p,op,tab)
  ret(end)
block none(s:mutbuf,j:usize)
  dash:u64 = const 2349
  after:usize = call tag(s,j,dash)
  ret(after)
end

fn row(src:readbuf,out:mutbuf,records:mutbuf,ptr:usize,pos:usize,na:usize,nb:usize,ta:usize,tb:usize,primary:bool) -> (usize) effects(read,write,trap) entry(begin)
block begin(*)
  # Five identifiers of <=128 bytes, two labels and seven decimal fields.
  room:usize = const 768
  limit:usize = int.add.wrap(pos,room)
  length:usize = buffer.len(out)
  fits:bool = compare.le(limit,length)
  branch fits write(src,out,records,ptr,pos,na,nb,ta,tb,primary) fail()
block write(s:readbuf,o:mutbuf,w:mutbuf,i:usize,p:usize,a:usize,b:usize,c:usize,d:usize,chosen:bool)
  f8:usize = const 8
  f40:usize = const 40
  f48:usize = const 48
  f56:usize = const 56
  f80:usize = const 80
  f96:usize = const 96
  f104:usize = const 104
  path:usize = call field(w,i,f8)
  item:usize = call field(w,i,f40)
  start:usize = call field(w,i,f48)
  stop:usize = call field(w,i,f56)
  line:usize = call field(w,i,f80)
  fnstart:usize = call field(w,i,f96)
  fnstop:usize = call field(w,i,f104)
  left:usize,right:usize = call block_span(s,w,i,path)
  lo:usize,hi:usize = call line_span(s,start,stop)
  thirteen:usize = const 13
  fourteen:usize = const 14
  definition:bool = compare.eq(path,thirteen)
  argument:bool = compare.eq(path,fourteen)
  isop:bool = bool.or(definition,argument)
  u:usize,v:usize = call opcode_span(s,lo,isop)
  p1:usize = call kinds(o,p,path,chosen)
  p2:usize = call text(s,o,p1,fnstart,fnstop)
  p3:usize = call text(s,o,p2,a,b)
  p4:usize = call text(s,o,p3,c,d)
  p5:usize = call text(s,o,p4,left,right)
  p6:usize = call text(s,o,p5,u,v)
  p7:usize = call index_field(o,p6,w,i,isop)
  tab:u8 = const 9
  lf:u8 = const 10
  one:usize = const 1
  base:usize = int.add.wrap(b,one)
  from:usize = int.sub.wrap(start,base)
  to:usize = int.sub.wrap(stop,base)
  low:usize = int.sub.wrap(lo,base)
  high:usize = int.sub.wrap(hi,base)
  p8:usize = call number(o,p7,item,tab)
  p9:usize = call number(o,p8,line,tab)
  p10:usize = call number(o,p9,from,tab)
  p11:usize = call number(o,p10,to,tab)
  p12:usize = call number(o,p11,low,tab)
  p13:usize = call number(o,p12,high,lf)
  ret(p13)
block fail()
  zero:usize = const 0
  ret(zero)
end
