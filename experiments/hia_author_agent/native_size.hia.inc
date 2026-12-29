hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Three independent commands. The harness checks all results.
# "#*" + LF + admitted source proposes every recent right result.
# "#+-+" + LF + source selects by exact discovery order.
# "B" + whole compiler product returns its payload length.
# "G" + count + measured pairs returns the strict all-products choice.
fn native_size(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  n:usize = buffer.len(source)
  zero:usize = const 0
  cap:usize = buffer.len(output)
  minimum:usize = const 32
  size:bool = compare.ge(cap,minimum)
  have:bool = compare.gt(n,zero)
  valid:bool = bool.and(size,have)
  branch valid command(source,output,work,n,zero) reject()
block command(s:readbuf,o:mutbuf,w:mutbuf,len:usize,start:usize)
  cmd:u8 = buffer.load(s,start)
  hash:u8 = const 35
  propose:bool = compare.eq(cmd,hash)
  branch propose edit(s,o,w,len) other(s,o,len,cmd)
block edit(es:readbuf,eo:mutbuf,ew:mutbuf,en:usize)
  written:u32 = call propose_size(es,eo,ew,en)
  ret(written)
block other(ds:readbuf,do:mutbuf,dn:usize,tag:u8)
  measureByte:u8 = const 66
  single:bool = compare.eq(tag,measureByte)
  enough:usize = const 1
  product:bool = compare.gt(dn,enough)
  measure:bool = bool.and(single,product)
  branch measure length(do,dn,enough) pair(ds,do,dn,tag)
block length(lo:mutbuf,ln:usize,one:usize)
  offset:usize = const 0
  bytes:usize = int.sub.wrap(ln,one)
  value:u64 = int.cast(bytes) {"mode":"wrap"}
  _ = buffer.store.u64.le(lo,offset,value)
  count:u32 = const 8
  ret(count)
block pair(ps:readbuf,po:mutbuf,pn:usize,pt:u8)
  goalByte:u8 = const 71
  correct:bool = compare.eq(pt,goalByte)
  header:usize = const 9
  present:bool = compare.ge(pn,header)
  accepted:bool = bool.and(correct,present)
  branch accepted judge(ps,po,pn) reject()
block judge(js:readbuf,jo:mutbuf,jn:usize)
  status:u32 = call decide_size(js,jo,jn)
  ret(status)
block reject()
  bad:u32 = const 4294967295
  ret(bad)
end

fn decide_size(s:readbuf,o:mutbuf,n:usize) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  one:usize = const 1
  count:u64 = buffer.load.u64.le(s,one)
  zero:u64 = const 0
  maxCount:u64 = const 256
  positive:bool = compare.gt(count,zero)
  bounded:bool = compare.le(count,maxCount)
  available:bool = bool.and(positive,bounded)
  header:usize = const 9
  stride:usize = const 16
  items:usize = int.cast(count) {"mode":"wrap"}
  size:usize = int.mul.wrap(stride,items)
  end:usize = int.add.wrap(header,size)
  complete:bool = compare.eq(end,n)
  enough:bool = bool.and(available,complete)
  branch enough loop(s,o,n,header,count,zero,zero,zero) reject()
block loop(data:readbuf,out:mutbuf,stop:usize,i:usize,number:u64,passed:u64,old:u64,new:u64)
  done:bool = compare.eq(i,stop)
  branch done finish(out,number,passed,old,new) read(data,out,stop,i,number,passed,old,new)
block read(rs:readbuf,ro:mutbuf,rn:usize,ri:usize,rc:u64,rp:u64,ra:u64,rb:u64)
  word:usize = const 8
  second:usize = int.add.wrap(ri,word)
  next:usize = int.add.wrap(second,word)
  original:u64 = buffer.load.u64.le(rs,ri)
  candidate:u64 = buffer.load.u64.le(rs,second)
  none:u64 = const 0
  limit:u64 = const 1048575
  firstOk:bool = compare.gt(original,none)
  secondOk:bool = compare.gt(candidate,none)
  thirdOk:bool = compare.le(original,limit)
  fourthOk:bool = compare.le(candidate,limit)
  a:bool = bool.and(firstOk,secondOk)
  b:bool = bool.and(thirdOk,fourthOk)
  valid:bool = bool.and(a,b)
  shorter:bool = compare.lt(candidate,original)
  step:u64 = const 1
  delta:u64 = select(shorter,step,none)
  updated:u64 = int.add.wrap(rp,delta)
  prior:u64 = int.add.wrap(ra,original)
  after:u64 = int.add.wrap(rb,candidate)
  branch valid loop(rs,ro,rn,next,rc,updated,prior,after) reject()
block finish(fo:mutbuf,total:u64,yesCount:u64,originalSize:u64,candidateSize:u64)
  keep:u64 = const 0
  take:u64 = const 1
  all:bool = compare.eq(total,yesCount)
  selected:u64 = select(all,take,keep)
  start:usize = const 0
  offsetA:usize = const 8
  offsetB:usize = const 16
  offsetC:usize = const 24
  _ = buffer.store.u64.le(fo,start,selected)
  _ = buffer.store.u64.le(fo,offsetA,yesCount)
  _ = buffer.store.u64.le(fo,offsetB,originalSize)
  _ = buffer.store.u64.le(fo,offsetC,candidateSize)
  bytes:u32 = const 32
  ret(bytes)
block reject()
  error:u32 = const 4294967295
  ret(error)
end

fn propose_size(s:readbuf,o:mutbuf,w:mutbuf,n:usize) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  first:usize = const 1
  skip:usize = const 2
  lf:u8 = const 10
  end:usize = call find(s,first,n,lf)
  nonempty:bool = compare.ge(end,skip)
  header:usize = int.add.wrap(end,first)
  present:bool = compare.lt(header,n)
  ok:bool = bool.and(nonempty,present)
  branch ok inspect(s,o,w,n,first,end,header) reject()
block inspect(ts:readbuf,to:mutbuf,tw:mutbuf,tn:usize,ti:usize,te:usize,th:usize)
  two:usize = const 2
  allMark:u8 = const 42
  flag:u8 = buffer.load(ts,ti)
  star:bool = compare.eq(flag,allMark)
  exact:bool = compare.eq(te,two)
  all:bool = bool.and(star,exact)
  # The initial selector line is a comment to the suggestion reader.
  # Suggestions are written into work. The output is untouched here.
  code:u32 = call recent(ts,tw,to)
  bad:u32 = const 4294967295
  succeeded:bool = compare.ne(code,bad)
  length:usize = int.cast(code) {"mode":"wrap"}
  table:usize = const 8
  bytes:usize = int.sub.wrap(length,table)
  stride:usize = const 56
  slots:usize = int.sub.wrap(te,ti)
  matched:usize = int.mul.wrap(slots,stride)
  fit:bool = compare.eq(bytes,matched)
  ready:bool = bool.or(all,fit)
  accepted:bool = bool.and(ready,succeeded)
  branch accepted copy(ts,to,tw,th,tn,table,length,ti,all) reject()
block copy(cs:readbuf,co:mutbuf,cw:mutbuf,ch:usize,cn:usize,ck:usize,cl:usize,ci:usize,ca:bool)
  size:usize = int.sub.wrap(cn,ch)
  space:usize = buffer.len(co)
  meta:usize = const 16
  total:usize = int.add.wrap(size,meta)
  fits:bool = compare.le(total,space)
  branch fits init(cs,co,cw,ch,size,meta,ck,cl,ci,ca,total) reject()
block init(xs:readbuf,xo:mutbuf,xw:mutbuf,xh:usize,xn:usize,xm:usize,xk:usize,xl:usize,xi:usize,xa:bool,xt:usize)
  _ = buffer.copy_range(xo,xs,xm,xh,xn)
  zero:u64 = const 0
  jump loop(xs,xo,xw,xh,xk,xl,xi,xa,xt,zero,zero)
block loop(data:readbuf,out:mutbuf,work:mutbuf,prefix:usize,k:usize,last:usize,index:usize,every:bool,count:usize,seen:u64,selected:u64)
  done:bool = compare.eq(k,last)
  branch done finish(out,count,seen,selected) choose(data,out,work,prefix,k,last,index,every,count,seen,selected)
block choose(ds:readbuf,do:mutbuf,dw:mutbuf,dh:usize,dk:usize,dl:usize,di:usize,da:bool,dt:usize,dsum:u64,dsel:u64)
  plus:u8 = const 43
  minus:u8 = const 45
  included:bool = call at(ds,di,plus)
  excluded:bool = call at(ds,di,minus)
  take:bool = bool.or(da,included)
  valid:bool = bool.or(take,excluded)
  branch valid apply(ds,do,dw,dh,dk,dl,di,da,dt,dsum,dsel,take) reject()
block apply(asrc:readbuf,aout:mutbuf,aw:mutbuf,ah:usize,ak:usize,al:usize,ai:usize,aa:bool,ac:usize,am:u64,av:u64,active:bool)
  _ = call transfer(asrc,aout,aw,ah,ak,active)
  increment:u64 = const 1
  plusOne:u64 = int.add.wrap(av,increment)
  newCount:u64 = select(active,plusOne,av)
  seenCount:u64 = int.add.wrap(am,increment)
  step:usize = const 1
  strideA:usize = const 56
  next:usize = int.add.wrap(ak,strideA)
  nextIndex:usize = int.add.wrap(ai,step)
  jump loop(asrc,aout,aw,ah,next,al,nextIndex,aa,ac,seenCount,newCount)
block finish(fo:mutbuf,sizeOut:usize,found:u64,taken:u64)
  low:usize = const 0
  high:usize = const 8
  _ = buffer.store.u64.le(fo,low,found)
  _ = buffer.store.u64.le(fo,high,taken)
  written:u32 = int.cast(sizeOut) {"mode":"wrap"}
  ret(written)
block reject()
  failure:u32 = const 4294967295
  ret(failure)
end

fn transfer(s:readbuf,o:mutbuf,w:mutbuf,h:usize,k:usize,active:bool) -> () effects(read,write,trap) entry(begin)
block begin(*)
  branch active swap(s,o,w,h,k) done()
block swap(src:readbuf,out:mutbuf,work:mutbuf,prefix:usize,start:usize)
  step:usize = const 8
  delta:usize = const 24
  ai:usize = int.add.wrap(start,delta)
  bi:usize = int.add.wrap(ai,step)
  ci:usize = int.add.wrap(bi,step)
  di:usize = int.add.wrap(ci,step)
  a0:u64 = buffer.load.u64.le(work,ai)
  b0:u64 = buffer.load.u64.le(work,bi)
  c0:u64 = buffer.load.u64.le(work,ci)
  d0:u64 = buffer.load.u64.le(work,di)
  a:usize = int.cast(a0) {"mode":"wrap"}
  b:usize = int.cast(b0) {"mode":"wrap"}
  c:usize = int.cast(c0) {"mode":"wrap"}
  d:usize = int.cast(d0) {"mode":"wrap"}
  meta:usize = const 16
  first:usize = int.sub.wrap(a,prefix)
  pos:usize = int.add.wrap(first,meta)
  leftSize:usize = int.sub.wrap(b,a)
  gap:usize = int.sub.wrap(c,b)
  rightSize:usize = int.sub.wrap(d,c)
  after:usize = int.add.wrap(pos,rightSize)
  tail:usize = int.add.wrap(after,gap)
  _ = buffer.copy_range(out,src,pos,c,rightSize)
  _ = buffer.copy_range(out,src,after,b,gap)
  _ = buffer.copy_range(out,src,tail,a,leftSize)
  jump done()
block done()
  ret()
end
