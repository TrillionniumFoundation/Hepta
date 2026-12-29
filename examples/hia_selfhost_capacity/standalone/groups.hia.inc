hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Partition regular rendered v1 source for separate public checks.
# Each output frame is [first, past, byte count] little-endian u64 + v1.
# At work + 48*i keep start, entry end, lines, name end, group tag, end.
fn partition(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  head:usize = const 46
  limit:usize = const 4194304
  minw:usize = const 49152
  room:usize = buffer.len(w)
  a:bool = compare.gt(n,head)
  b:bool = compare.le(n,limit)
  c:bool = compare.ge(room,minw)
  d:bool = bool.and(a,b)
  ok:bool = bool.and(c,d)
  zero:usize = const 0
  branch ok index(s,o,w,head,zero,n) fail()
block index(isrc:readbuf,idst:mutbuf,iw:mutbuf,at:usize,count:usize,size:usize)
  cap:usize = const 1024
  fits:bool = compare.lt(count,cap)
  branch fits record(isrc,idst,iw,at,count,size) fail()
block record(rs:readbuf,ro:mutbuf,rw:mutbuf,pos:usize,number:usize,nbytes:usize)
  after:usize = call enter(rs,rw,number,pos)
  one:usize = const 1
  next:usize = int.add.checked(number,one)
  less:bool = compare.lt(after,nbytes)
  forward:bool = compare.gt(after,pos)
  more:bool = bool.and(less,forward)
  branch more index(rs,ro,rw,after,next,nbytes) finish(rs,ro,rw,next,after,nbytes)
block finish(fs:readbuf,fo:mutbuf,fw:mutbuf,total:usize,stop:usize,endpos:usize)
  exact:bool = compare.eq(stop,endpos)
  first:usize = const 0
  branch exact group(fs,fo,fw,total,first,first) fail()
block group(gs:readbuf,go:mutbuf,gw:mutbuf,all:usize,lo:usize,used:usize)
  hi:usize = call boundary(gw,lo,all)
  grows:bool = compare.gt(hi,lo)
  branch grows plan(gs,go,gw,all,lo,hi,used) fail()
block plan(ps:readbuf,po:mutbuf,pw:mutbuf,nb:usize,left:usize,right:usize,here:usize)
  dz:usize = const 0
  dm:usize = const 40
  unit:usize = const 1
  last:usize = int.sub.checked(right,unit)
  begin:usize = call get(pw,left,dz)
  end:usize = call get(pw,last,dm)
  tag:usize = int.add.checked(left,unit)
  done:bool = call mark(ps,pw,nb,tag,begin,end)
  branch done ship(ps,po,pw,nb,left,right,here,begin,end,tag) fail()
block ship(ss:readbuf,so:mutbuf,sw:mutbuf,nf:usize,l:usize,r:usize,p:usize,u:usize,v:usize,t:usize)
  start_at:usize = call frame(ss,so,l,r,p,u,v)
  final:usize = call append_imports(ss,so,sw,nf,l,r,t,start_at)
  header_bytes:usize = const 24
  lenoffset:usize = const 16
  data_at:usize = int.add.checked(p,header_bytes)
  len_at:usize = int.add.checked(p,lenoffset)
  length:usize = int.sub.checked(final,data_at)
  value:u64 = int.cast(length) {"mode":"wrap"}
  _ = buffer.store.u64.le(so,len_at,value)
  remaining:bool = compare.lt(r,nf)
  branch remaining group(ss,so,sw,nf,r,final) success(final)
block success(result:usize)
  bytes:u32 = int.cast(result) {"mode":"wrap"}
  ret(bytes)
block fail()
  denied:u32 = const 4294967293
  ret(denied)
end
fn get(w:mutbuf,i:usize,k:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  stride:usize = const 48
  offset:usize = int.mul.checked(i,stride)
  at:usize = int.add.checked(offset,k)
  raw:u64 = buffer.load.u64.le(w,at)
  n:usize = int.cast(raw) {"mode":"wrap"}
  ret(n)
end
fn put(w:mutbuf,i:usize,k:usize,x:usize) -> (usize) effects(write,trap) entry(start)
block start(*)
  stride:usize = const 48
  offset:usize = int.mul.checked(i,stride)
  at:usize = int.add.checked(offset,k)
  raw:u64 = int.cast(x) {"mode":"wrap"}
  _ = buffer.store.u64.le(w,at,raw)
  ret(x)
end
fn seek(s:readbuf,p:usize,c:u8) -> (usize) effects(read,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  jump scan(s,p,c,n)
block scan(src:readbuf,i:usize,byte:u8,limit:usize)
  more:bool = compare.lt(i,limit)
  branch more load(src,i,byte,limit) out(limit)
block load(buf:readbuf,j:usize,b:u8,size:usize)
  x:u8 = buffer.load(buf,j)
  eq:bool = compare.eq(x,b)
  one:usize = const 1
  next:usize = int.add.checked(j,one)
  branch eq out(j) scan(buf,next,b,size)
block out(result:usize)
  ret(result)
end
fn enter(s:readbuf,w:mutbuf,i:usize,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  lf:u8 = const 10
  paren:u8 = const 40
  one:usize = const 1
  zero:usize = const 0
  eight:usize = const 8
  name:usize = const 24
  tag:usize = const 32
  last:usize = call seek(s,p,paren)
  title:usize = call seek(s,p,lf)
  block_at:usize = int.add.checked(title,one)
  line:usize = call seek(s,block_at,lf)
  body:usize = int.add.checked(line,one)
  end:usize = buffer.len(s)
  put_0:usize = call put(w,i,zero,p)
  put_1:usize = call put(w,i,eight,body)
  put_2:usize = call put(w,i,name,last)
  put_3:usize = call put(w,i,tag,zero)
  two:usize = const 2
  jump rows(s,w,i,body,two,end)
block rows(rs:readbuf,rw:mutbuf,idx:usize,at:usize,count:usize,n:usize)
  fits:bool = compare.lt(at,n)
  branch fits read(rs,rw,idx,at,count,n) fail()
block read(bs:readbuf,bw:mutbuf,number:usize,pos:usize,lines:usize,limit:usize)
  e:u8 = const 101
  nl:u8 = const 10
  step:usize = const 1
  byte:u8 = buffer.load(bs,pos)
  term:bool = compare.eq(byte,e)
  stop:usize = call seek(bs,pos,nl)
  past:usize = int.add.checked(stop,step)
  total:usize = int.add.checked(lines,step)
  branch term save(bw,number,total,past) rows(bs,bw,number,past,total,limit)
block save(dst:mutbuf,ordinal:usize,num:usize,after:usize)
  nlines:usize = const 16
  finish:usize = const 40
  put_4:usize = call put(dst,ordinal,nlines,num)
  put_5:usize = call put(dst,ordinal,finish,after)
  ret(after)
block fail()
  bad:usize = const 0
  ret(bad)
end
fn boundary(w:mutbuf,lo:usize,n:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  cap:usize = const 135
  stop:usize = int.add.checked(lo,cap)
  z:usize = const 0
  jump loop(w,lo,n,stop,z)
block loop(work:mutbuf,i:usize,size:usize,until:usize,lines:usize)
  a:bool = compare.lt(i,size)
  b:bool = compare.lt(i,until)
  more:bool = bool.and(a,b)
  branch more add(work,i,size,until,lines) done(i)
block add(ws:mutbuf,j:usize,all:usize,end:usize,current:usize)
  k:usize = const 16
  limit:usize = const 9400
  one:usize = const 1
  count:usize = call get(ws,j,k)
  total:usize = int.add.checked(current,count)
  pass:bool = compare.le(total,limit)
  next:usize = int.add.checked(j,one)
  branch pass loop(ws,next,all,end,total) done(j)
block done(hi:usize)
  ret(hi)
end
fn equal(s:readbuf,i:usize,j:usize,k:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  jump loop(s,i,j,k)
block loop(src:readbuf,a:usize,b:usize,len:usize)
  z:usize = const 0
  done:bool = compare.eq(len,z)
  branch done yes() read(src,a,b,len)
block read(buf:readbuf,p:usize,q:usize,n:usize)
  one:usize = const 1
  x:u8 = buffer.load(buf,p)
  y:u8 = buffer.load(buf,q)
  same:bool = compare.eq(x,y)
  px:usize = int.add.checked(p,one)
  qx:usize = int.add.checked(q,one)
  left:usize = int.sub.checked(n,one)
  branch same loop(buf,px,qx,left) no()
block yes()
  t:bool = const true
  ret(t)
block no()
  f:bool = const false
  ret(f)
end
fn resolve(s:readbuf,w:mutbuf,n:usize,p:usize,k:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  zero:usize = const 0
  jump loop(s,w,n,p,k,zero)
block loop(ls:readbuf,lw:mutbuf,num:usize,at:usize,len:usize,i:usize)
  more:bool = compare.lt(i,num)
  branch more test(ls,lw,num,at,len,i) done(num)
block test(ts:readbuf,tw:mutbuf,total:usize,key:usize,width:usize,idx:usize)
  begin:usize = const 0
  end:usize = const 24
  prefix:usize = const 3
  offset:usize = call get(tw,idx,begin)
  last:usize = call get(tw,idx,end)
  first:usize = int.add.checked(offset,prefix)
  target:usize = int.add.checked(first,width)
  candidate:bool = compare.eq(target,last)
  branch candidate check(ts,tw,total,key,width,idx,first) step(ts,tw,total,key,width,idx)
block check(cs:readbuf,cw:mutbuf,all:usize,current:usize,bytes:usize,j:usize,other:usize)
  same:bool = call equal(cs,current,other,bytes)
  branch same done(j) step(cs,cw,all,current,bytes,j)
block step(xs:readbuf,xw:mutbuf,count:usize,pos:usize,size:usize,t:usize)
  one:usize = const 1
  next:usize = int.add.checked(t,one)
  jump loop(xs,xw,count,pos,size,next)
block done(result:usize)
  ret(result)
end
fn mark(s:readbuf,w:mutbuf,n:usize,tag:usize,begin:usize,end:usize) -> (bool) effects(read,write,trap) entry(start)
block start(*)
  jump find(s,w,n,tag,begin,end)
block find(fs:readbuf,fw:mutbuf,total:usize,group:usize,i:usize,limit:usize)
  width:usize = const 13
  enough:usize = int.add.checked(i,width)
  more:bool = compare.lt(enough,limit)
  branch more read(fs,fw,total,group,i,limit,enough) yes()
block read(rs:readbuf,rw:mutbuf,num:usize,id:usize,at:usize,stop:usize,after:usize)
  head:u64 = const 7598807797348049531
  tail:u64 = const 2466321603649696867
  five:usize = const 5
  one:usize = const 1
  other:usize = int.add.checked(at,five)
  a:u64 = buffer.load.u64.le(rs,at)
  b:u64 = buffer.load.u64.le(rs,other)
  aok:bool = compare.eq(a,head)
  bok:bool = compare.eq(b,tail)
  ok:bool = bool.and(aok,bok)
  next:usize = int.add.checked(at,one)
  branch ok name(rs,rw,num,id,after,stop) find(rs,rw,num,id,next,stop)
block name(ns:readbuf,nw:mutbuf,all:usize,stamp:usize,p:usize,until:usize)
  quote:u8 = const 34
  last:usize = call seek(ns,p,quote)
  k:usize = int.sub.checked(last,p)
  result:usize = call resolve(ns,nw,all,p,k)
  matched:bool = compare.lt(result,all)
  local:bool = compare.lt(last,until)
  valid:bool = bool.and(matched,local)
  branch valid save(ns,nw,all,stamp,last,until,result) no()
block save(ss:readbuf,sw:mutbuf,count:usize,key:usize,q:usize,finish:usize,idx:usize)
  slot:usize = const 32
  saved:usize = call put(sw,idx,slot,key)
  jump find(ss,sw,count,key,q,finish)
block yes()
  t:bool = const true
  ret(t)
block no()
  f:bool = const false
  ret(f)
end
fn frame(s:readbuf,o:mutbuf,l:usize,r:usize,p:usize,u:usize,v:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  lower:u64 = int.cast(l) {"mode":"wrap"}
  upper:u64 = int.cast(r) {"mode":"wrap"}
  eight:usize = const 8
  prefix:usize = const 24
  zero:usize = const 0
  width:usize = const 46
  bound:usize = int.add.checked(p,eight)
  _ = buffer.store.u64.le(o,p,lower)
  _ = buffer.store.u64.le(o,bound,upper)
  head:usize = int.add.checked(p,prefix)
  body:usize = int.add.checked(head,width)
  length:usize = int.sub.checked(v,u)
  _ = buffer.copy_range(o,s,head,zero,width)
  _ = buffer.copy_range(o,s,body,u,length)
  final:usize = int.add.checked(body,length)
  ret(final)
end
fn append_imports(s:readbuf,o:mutbuf,w:mutbuf,n:usize,l:usize,r:usize,t:usize,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  jump scan(s,o,w,n,l,r,t,p,zero)
block scan(ss:readbuf,so:mutbuf,sw:mutbuf,count:usize,lo:usize,hi:usize,tag:usize,at:usize,i:usize)
  more:bool = compare.lt(i,count)
  branch more test(ss,so,sw,count,lo,hi,tag,at,i) done(at)
block test(ts:readbuf,to:mutbuf,tw:mutbuf,total:usize,left:usize,right:usize,id:usize,pos:usize,j:usize)
  key:usize = const 32
  one:usize = const 1
  next:usize = int.add.checked(j,one)
  before:bool = compare.lt(j,left)
  after:bool = compare.ge(j,right)
  external:bool = bool.or(before,after)
  group:usize = call get(tw,j,key)
  member:bool = compare.eq(group,id)
  wanted:bool = bool.and(external,member)
  branch wanted emit(ts,to,tw,total,left,right,id,pos,j,next) scan(ts,to,tw,total,left,right,id,pos,next)
block emit(es:readbuf,eo:mutbuf,ew:mutbuf,all:usize,a:usize,b:usize,stamp:usize,off:usize,k:usize,q:usize)
  first:usize = const 0
  eight:usize = const 8
  begin:usize = call get(ew,k,first)
  end:usize = call get(ew,k,eight)
  length:usize = int.sub.checked(end,begin)
  _ = buffer.copy_range(eo,es,off,begin,length)
  x:u64 = const 8439869265526661152
  y:u64 = const 748844818296366451
  atx:usize = int.add.checked(off,length)
  aty:usize = int.add.checked(atx,eight)
  past:usize = int.add.checked(aty,eight)
  _ = buffer.store.u64.le(eo,atx,x)
  _ = buffer.store.u64.le(eo,aty,y)
  jump scan(es,eo,ew,all,a,b,stamp,past,q)
block done(result:usize)
  ret(result)
end
