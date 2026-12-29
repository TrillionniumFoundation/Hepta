hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Print visible scalar declarations as TSV. An explicit entry block
# repeats the function's formal declarations. A (*) spelling does not.
fn inventory(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  flag:usize = const 136
  one:u64 = const 1
  _ = buffer.store.u64.le(work,flag,one)
  status:u32 = call f0(source,output,work)
  zero:u32 = const 0
  ok:bool = compare.eq(status,zero)
  branch ok header(source,output,work) fail()
block header(hs:readbuf,ho:mutbuf,hw:mutbuf)
  # kind TAB function TAB name TAB type LF
  first:u64 = const 7959380106972916075
  second:u64 = const 7020559239037416547
  third:u64 = const 749128579967182189
  base:usize = const 0
  stride:usize = const 8
  next:usize = const 16
  pos:usize = const 24
  _ = buffer.store.u64.le(ho,base,first)
  _ = buffer.store.u64.le(ho,stride,second)
  _ = buffer.store.u64.le(ho,next,third)
  slot:usize = const 144
  count:u64 = buffer.load.u64.le(hw,slot)
  n:usize = int.cast(count) {"mode":"wrap"}
  start:usize = const 65536
  bytes:usize = int.mul.wrap(n,stride)
  limit:usize = int.add.wrap(start,bytes)
  jump inspect(hs,ho,hw,start,limit,pos)
block inspect(s:readbuf,o:mutbuf,w:mutbuf,i:usize,k:usize,cursor:usize)
  done:bool = compare.eq(i,k)
  branch done finish(cursor) item(s,o,w,i,k,cursor)
block item(rs:readbuf,ro:mutbuf,rw:mutbuf,ri:usize,rk:usize,rc:usize)
  word:u64 = buffer.load.u64.le(rw,ri)
  offset:usize = call row(rs,ro,rc,word)
  step:usize = const 8
  following:usize = int.add.wrap(ri,step)
  valid:bool = compare.gt(offset,rc)
  branch valid inspect(rs,ro,rw,following,rk,offset) fail()
block finish(total:usize)
  result:u32 = int.cast(total) {"mode":"wrap"}
  ret(result)
block fail()
  error:u32 = const 4294967295
  ret(error)
end

fn row(src:readbuf,out:mutbuf,pos:usize,record:u64) -> (usize) effects(read,write,trap) entry(begin)
block begin(*)
  t30:u64 = const 30
  t50:u64 = const 50
  t58:u64 = const 58
  mask:u64 = const 255
  category:u64 = int.shr.checked(record,t58)
  # Position paths 11, 12 and 13 are formals, block params and results.
  eleven:u64 = const 11
  thirteen:u64 = const 13
  isformal:bool = compare.eq(category,eleven)
  isresult:bool = compare.eq(category,thirteen)
  param:u64 = const 10365390971248
  blockName:u64 = const 10356834397282
  resultName:u64 = const 2661283966182770
  part:u64 = select(isformal,param,blockName)
  role:u64 = select(isresult,resultName,part)
  six:usize = const 6
  seven:usize = const 7
  roleLen:usize = select(isresult,seven,six)
  base:u64 = int.shr.checked(record,t30)
  width:u64 = int.shr.checked(record,t50)
  length:u64 = bit.and(width,mask)
  size:usize = int.cast(length) {"mode":"wrap"}
  first:usize = call left(base)
  past:usize = int.add.wrap(first,size)
  a:usize = call left(record)
  b:usize = call right(record)
  yes:bool = const true
  no:bool = const false
  c:usize = call boundary(src,b,yes)
  d:usize = call boundary(src,c,no)
  found:bool = compare.lt(c,d)
  firstLen:usize = int.sub.wrap(b,a)
  secondLen:usize = int.sub.wrap(d,c)
  names:usize = int.add.wrap(firstLen,secondLen)
  withFunction:usize = int.add.wrap(names,size)
  three:usize = const 3
  separators:usize = int.add.wrap(three,roleLen)
  line:usize = int.add.wrap(withFunction,separators)
  end:usize = int.add.wrap(pos,line)
  capacity:usize = buffer.len(out)
  fits:bool = compare.le(end,capacity)
  good:bool = bool.and(fits,found)
  branch good write(src,out,pos,role,roleLen,first,past,a,b,c,d) refuse()
block write(s:readbuf,o:mutbuf,p:usize,label:u64,bytes:usize,i:usize,j:usize,lo:usize,hi:usize,from:usize,to:usize)
  tab:u8 = const 9
  lf:u8 = const 10
  one:usize = const 1
  _ = buffer.store.u64.le(o,p,label)
  start:usize = int.add.wrap(p,bytes)
  afterFn:usize = call copy(s,o,i,j,start)
  _ = buffer.store(o,afterFn,tab)
  next:usize = int.add.wrap(afterFn,one)
  afterName:usize = call copy(s,o,lo,hi,next)
  _ = buffer.store(o,afterName,tab)
  again:usize = int.add.wrap(afterName,one)
  afterType:usize = call copy(s,o,from,to,again)
  _ = buffer.store(o,afterType,lf)
  finish:usize = int.add.wrap(afterType,one)
  ret(finish)
block refuse()
  zero:usize = const 0
  ret(zero)
end

# In the admitted declaration, the next ASCII identifier after the
# selected name is its explicit type.
fn boundary(src:readbuf,pos:usize,findWord:bool) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  limit:usize = buffer.len(src)
  jump scan(src,pos,limit,findWord)
block scan(s:readbuf,i:usize,n:usize,want:bool)
  done:bool = compare.eq(i,n)
  branch done finish(i) read(s,i,n,want)
block read(r:readbuf,p:usize,q:usize,f:bool)
  ch:u8 = buffer.load(r,p)
  bit:u8 = const 32
  low:u8 = bit.or(ch,bit)
  a:u8 = const 97
  length:u8 = const 26
  diff:u8 = int.sub.wrap(low,a)
  letter:bool = compare.lt(diff,length)
  zero:u8 = const 48
  count:u8 = const 10
  value:u8 = int.sub.wrap(ch,zero)
  digit:bool = compare.lt(value,count)
  under:u8 = const 95
  underscore:bool = compare.eq(ch,under)
  cont:bool = bool.or(digit,underscore)
  symbol:bool = bool.or(letter,cont)
  found:bool = compare.eq(symbol,f)
  one:usize = const 1
  step:usize = int.add.wrap(p,one)
  branch found finish(p) scan(r,step,q,f)
block finish(at:usize)
  ret(at)
end

# Retain only declarations and use their path codes as the tags in
# the same packed representation as the direct editor.
fn f21(w:mutbuf,kind:u64,path:u64,item:u64,start:u64,stop:u64,value_start:u64,value_end:u64,flags:u64) -> (u64) effects(read,write,trap) entry(begin)
block begin(*)
  seven:u64 = const 7
  definition:bool = compare.eq(kind,seven)
  branch definition check(w,path,start,stop) skip()
