hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn material(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  size:usize = buffer.len(s)
  width:usize = const() {"value":9}
  enough:bool = compare.gt(size,width)
  space:usize = buffer.len(w)
  required:usize = const() {"value":168}
  room:bool = compare.ge(space,required)
  allowed:bool = bool.and(enough,room)
  branch allowed header(s,o,w,size,width) fail()
block header(a:readbuf,b:mutbuf,c:mutbuf,n:usize,p:usize)
  zero:usize = const() {"value":0}
  eight:usize = const() {"value":8}
  expected:u64 = const() {"value":3544425563466844488}
  tag:u64 = buffer.load.u64.le(a,zero)
  mode:u8 = buffer.load(a,eight)
  last:u8 = const() {"value":6}
  valid:bool = compare.le(mode,last)
  good:bool = compare.eq(tag,expected)
  ok:bool = bool.and(valid,good)
  branch ok index(a,b,c,n,p,zero,mode) fail()
block index(xs:readbuf,xo:mutbuf,xw:mutbuf,end:usize,pos:usize,k:usize,m:u8)
  z:u8 = const() {"value":0}
  unit:usize = const() {"value":1}
  count:usize = const() {"value":20}
  stop:usize = call(xs,pos,z) {"function":"seek"}
  at:usize = call(xw,k,pos) {"function":"save"}
  forward:bool = compare.gt(stop,at)
  inside:bool = compare.lt(stop,end)
  ready:bool = bool.and(inside,forward)
  next:usize = int.add.checked(stop,unit)
  j:usize = int.add.checked(k,unit)
  branch ready advance(xs,xo,xw,end,next,j,m,count) fail()
block advance(asrc:readbuf,adst:mutbuf,aw:mutbuf,total:usize,q:usize,i:usize,choice:u8,limit:usize)
  more:bool = compare.lt(i,limit)
  branch more index(asrc,adst,aw,total,q,i,choice) finish(asrc,adst,aw,total,q,i,choice)
block finish(fs:readbuf,fo:mutbuf,fw:mutbuf,until:usize,after:usize,num:usize,recipe:u8)
  recorded:usize = call(fw,num,after) {"function":"save"}
  complete:bool = compare.eq(until,recorded)
  branch complete select(fs,fo,fw,recipe) fail()
block select(ts:readbuf,to:mutbuf,tw:mutbuf,t:u8)
  threshold:u8 = const() {"value":4}
  simple:bool = compare.ge(t,threshold)
  branch simple aux(ts,to,tw,t) main(ts,to,tw,t)
block aux(bs:readbuf,bo:mutbuf,bw:mutbuf,key:u8)
  extra:usize = call(bs,bo,bw,key) {"function":"auxiliary"}
  jump result(extra)
block main(ds:readbuf,od:mutbuf,wd:mutbuf,kind:u8)
  bytes:usize = call(ds,od,wd,kind) {"function":"build"}
  jump result(bytes)
block result(amount:usize)
  result_code:u32 = int.cast(amount) {"mode":"wrap"}
  ret(result_code)
block fail()
  denied:u32 = const() {"value":4294967293}
  ret(denied)
end
fn save(w:mutbuf,i:usize,p:usize) -> (usize) effects(write,trap) entry(start)
block start(w:mutbuf,i:usize,p:usize)
  eight:usize = const() {"value":8}
  off:usize = int.mul.checked(i,eight)
  v:u64 = int.cast(p) {"mode":"wrap"}
  _ = buffer.store.u64.le(w,off,v)
  ret(p)
end
fn begin_at(w:mutbuf,i:usize) -> (usize) effects(read,trap) entry(start)
block start(w:mutbuf,i:usize)
  eight:usize = const() {"value":8}
  off:usize = int.mul.checked(i,eight)
  v:u64 = buffer.load.u64.le(w,off)
  p:usize = int.cast(v) {"mode":"wrap"}
  ret(p)
end
fn end_at(w:mutbuf,i:usize) -> (usize) effects(read,trap) entry(start)
block start(w:mutbuf,i:usize)
  one:usize = const() {"value":1}
  k:usize = int.add.checked(i,one)
  next:usize = call(w,k) {"function":"begin_at"}
  past:usize = int.sub.checked(next,one)
  ret(past)
end
fn copy(s:readbuf,o:mutbuf,i:usize,j:usize,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,i:usize,j:usize,p:usize)
  n:usize = int.sub.checked(j,i)
  _ = buffer.copy_range(o,s,p,i,n)
  after:usize = int.add.checked(p,n)
  ret(after)
end
fn append(s:readbuf,o:mutbuf,w:mutbuf,i:usize,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf,i:usize,p:usize)
  u:usize = call(w,i) {"function":"begin_at"}
  v:usize = call(w,i) {"function":"end_at"}
  q:usize = call(s,o,u,v,p) {"function":"copy"}
  ret(q)
end
fn body(s:readbuf,p:usize) -> (usize) effects(read,trap) entry(start)
block start(s:readbuf,p:usize)
  lf:u8 = const() {"value":10}
  one:usize = const() {"value":1}
  x:usize = call(s,p,lf) {"function":"seek"}
  y:usize = int.add.checked(x,one)
  ret(y)
end
fn seek(s:readbuf,p:usize,c:u8) -> (usize) effects(read,trap) entry(start)
block start(s:readbuf,p:usize,c:u8)
  n:usize = buffer.len(s)
  jump scan(s,p,c,n)
block scan(src:readbuf,i:usize,byte:u8,limit:usize)
  more:bool = compare.lt(i,limit)
  branch more load(src,i,byte,limit) out(limit)
block load(buf:readbuf,j:usize,b:u8,size:usize)
  x:u8 = buffer.load(buf,j)
  eq:bool = compare.eq(x,b)
  one:usize = const() {"value":1}
  next:usize = int.add.checked(j,one)
  branch eq out(j) scan(buf,next,b,size)
block out(result:usize)
  ret(result)
end
fn auxiliary(s:readbuf,o:mutbuf,w:mutbuf,mode:u8) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf,mode:u8)
  four:u8 = const() {"value":4}
  reader:bool = compare.eq(mode,four)
  zero:usize = const() {"value":0}
  branch reader read(s,o,w,zero) check(s,o,w,mode,zero)
block read(rs:readbuf,ro:mutbuf,rw:mutbuf,rp:usize)
  seven:usize = const() {"value":7}
  header:usize = call(rw,rp) {"function":"begin_at"}
  next:usize = call(rs,header) {"function":"body"}
  size:usize = call(rs,ro,header,next,rp) {"function":"copy"}
  bytes:usize = call(rs,ro,rw,seven,size) {"function":"append"}
  ret(bytes)
block check(cs:readbuf,co:mutbuf,cw:mutbuf,key:u8,pos:usize)
  five:u8 = const() {"value":5}
  iscanon:bool = compare.eq(key,five)
  branch iscanon canonical(cs,co,cw,pos) bootstrap(cs,co,cw,pos)
block canonical(asrc:readbuf,adst:mutbuf,aw:mutbuf,at:usize)
  entry:usize = const() {"value":17}
  old:usize = const() {"value":18}
  after:usize = call(asrc,adst,aw,entry,at) {"function":"append"}
  first:usize = call(aw,old) {"function":"begin_at"}
  actual:usize = call(asrc,first) {"function":"body"}
  end:usize = call(aw,old) {"function":"end_at"}
  out:usize = call(asrc,adst,actual,end,after) {"function":"copy"}
  ret(out)
block bootstrap(bs:readbuf,bo:mutbuf,bw:mutbuf,bp:usize)
  short:usize = const() {"value":19}
  n:usize = call(bs,bo,bw,short,bp) {"function":"append"}
  ret(n)
end
fn build(s:readbuf,o:mutbuf,w:mutbuf,mode:u8) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf,mode:u8)
  two:u8 = const() {"value":2}
  full:bool = compare.eq(mode,two)
  z:usize = const() {"value":0}
  branch full extra(s,o,w,mode,z) plain(s,o,w,mode,z)
block extra(es:readbuf,eo:mutbuf,ew:mutbuf,em:u8,ez:usize)
  entry:usize = const() {"value":16}
  a:usize = call(ew,ez) {"function":"begin_at"}
  b:usize = call(es,a) {"function":"body"}
  c:usize = call(ew,ez) {"function":"end_at"}
  q:usize = call(es,eo,a,b,ez) {"function":"copy"}
  r:usize = call(es,eo,ew,entry,q) {"function":"append"}
  end:usize = call(es,eo,b,c,r) {"function":"copy"}
  jump tail(es,eo,ew,em,end)
block plain(ps:readbuf,po:mutbuf,pw:mutbuf,pm:u8,pz:usize)
  u:usize = call(ps,po,pw,pz,pz) {"function":"append"}
  jump tail(ps,po,pw,pm,u)
block tail(ts:readbuf,to:mutbuf,tw:mutbuf,t:u8,at:usize)
  one:usize = const() {"value":1}
  core:usize = call(ts,to,tw,one,at) {"function":"append"}
  reader_id:usize = const() {"value":2}
  reader:usize = call(ts,to,tw,reader_id,core) {"function":"append"}
  large_id:usize = const() {"value":3}
  large:usize = call(ts,to,tw,large_id,reader) {"function":"append"}
  ordinary:u8 = const() {"value":0}
  normal:bool = compare.eq(t,ordinary)
  four:usize = const() {"value":4}
  five:usize = const() {"value":5}
  k:usize = select(normal,four,five)
  startup:usize = call(ts,to,tw,k,large) {"function":"append"}
  six:usize = const() {"value":6}
  exports:usize = call(ts,to,tw,six,startup) {"function":"append"}
  seven:usize = const() {"value":7}
  asm:usize = call(ts,to,tw,seven,exports) {"function":"append"}
  both:u8 = const() {"value":3}
  dual:bool = compare.eq(t,both)
  branch dual alternate(ts,to,tw,asm) common(ts,to,tw,asm)
block alternate(xs:readbuf,xo:mutbuf,xw:mutbuf,x:usize)
  patch:usize = call(xs,xo,xw,x) {"function":"replace_startup"}
  jump suffix(xs,xo,xw,patch)
block common(ys:readbuf,yo:mutbuf,yw:mutbuf,y:usize)
  eight:usize = const() {"value":8}
  small:usize = call(ys,yo,yw,eight,y) {"function":"append"}
  jump suffix(ys,yo,yw,small)
block suffix(ds:readbuf,dst:mutbuf,dw:mutbuf,start_at:usize)
  nine:usize = const() {"value":9}
  jump rest(ds,dst,dw,start_at,nine)
block rest(rs:readbuf,ro:mutbuf,rw:mutbuf,pos:usize,i:usize)
  limit:usize = const() {"value":16}
  amount:usize = call(rs,ro,rw,i,pos) {"function":"append"}
  step:usize = const() {"value":1}
  next:usize = int.add.checked(i,step)
  more:bool = compare.lt(next,limit)
  branch more rest(rs,ro,rw,amount,next) done(amount)
block done(result:usize)
  ret(result)
end
fn find(s:readbuf,i:usize,j:usize,prefix:u64) -> (usize) effects(read,trap) entry(start)
block start(s:readbuf,i:usize,j:usize,prefix:u64)
  jump loop(s,i,j,prefix)
block loop(src:readbuf,pos:usize,end:usize,key:u64)
  eight:usize = const() {"value":8}
  after:usize = int.add.checked(pos,eight)
  fits:bool = compare.le(after,end)
  branch fits read(src,pos,end,key) out(end)
block read(buf:readbuf,at:usize,stop:usize,word:u64)
  got:u64 = buffer.load.u64.le(buf,at)
  same:bool = compare.eq(got,word)
  one:usize = const() {"value":1}
  next:usize = int.add.checked(at,one)
  branch same out(at) loop(buf,next,stop,word)
block out(result:usize)
  ret(result)
end
fn replace_startup(s:readbuf,o:mutbuf,w:mutbuf,i:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf,i:usize)
  small:usize = const() {"value":8}
  wide:usize = const() {"value":5}
  start_key:u64 = const() {"value":2897837873961135718}
  end_key:u64 = const() {"value":2898119348937846374}
  first:usize = call(w,small) {"function":"begin_at"}
  last:usize = call(w,small) {"function":"end_at"}
  a:usize = call(s,first,last,start_key) {"function":"find"}
  b:usize = call(s,a,last,end_key) {"function":"find"}
  has_a:bool = compare.lt(a,b)
  has_b:bool = compare.lt(b,last)
  valid:bool = bool.and(has_a,has_b)
  branch valid prefix(s,o,w,wide,first,a,i,b,last) missing()
block prefix(ps:readbuf,po:mutbuf,pw:mutbuf,k:usize,u:usize,v:usize,p:usize,l:usize,r:usize)
  left:usize = call(ps,po,u,v,p) {"function":"copy"}
  lo:usize = call(pw,k) {"function":"begin_at"}
  hi:usize = call(pw,k) {"function":"end_at"}
  jump strip(ps,po,lo,hi,left,l,r)
block strip(ts:readbuf,to:mutbuf,x:usize,y:usize,q:usize,t:usize,z:usize)
  key:u64 = const() {"value":3489556802782392173}
  word:usize = call(ts,x,y,key) {"function":"find"}
  offset:usize = call(ts,to,x,word,q) {"function":"copy"}
  more:bool = compare.lt(word,y)
  branch more sep(ts,to,word,y,offset,t,z) finish(ts,to,t,z,offset)
block sep(ss:readbuf,so:mutbuf,begin:usize,stop:usize,out:usize,j:usize,end:usize)
  eight:usize = const() {"value":8}
  nine:usize = const() {"value":9}
  char_at:usize = int.add.checked(begin,eight)
  next:usize = int.add.checked(begin,nine)
  underscore:u8 = const() {"value":95}
  ch:u8 = buffer.load(ss,char_at)
  good:bool = compare.eq(ch,underscore)
  branch good strip(ss,so,next,stop,out,j,end) missing()
block finish(fs:readbuf,fo:mutbuf,before:usize,after:usize,at:usize)
  size:usize = call(fs,fo,before,after,at) {"function":"copy"}
  ret(size)
block missing()
  trap user
end
