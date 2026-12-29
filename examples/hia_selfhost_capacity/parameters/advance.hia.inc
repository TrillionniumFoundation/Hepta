fn initialize(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,n:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,n:usize)
  data:usize = const() {"value":67108864}
  session:usize = const() {"value":134217728}
  result:buffer,ok1:bool = buffer.try_new(data)
  state:buffer,ok2:bool = buffer.try_new(session)
  ok:bool = bool.and(ok1,ok2)
  branch ok begin(p,o,t,w,nil,v,n,result,state) drop(result,state)
block begin(src:readbuf,out:mutbuf,buf:mutbuf,work:mutbuf,empty:readbuf,version:u64,size:usize,reply:buffer,owner:buffer)
  output:mutbuf = borrow.mut(reply)
  types:mutbuf = borrow.mut(owner)
  status:u32 = call(src,out,buf,work,empty,version,output,types,size) {"function":"cycle"}
  _ = loan.end(types)
  _ = loan.end(output)
  _ = owner.drop(owner)
  _ = owner.drop(reply)
  ret(status)
block drop(dead1:buffer,dead2:buffer)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn cycle(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,d:mutbuf,state:mutbuf,n:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,d:mutbuf,state:mutbuf,n:usize)
  first:usize = const() {"value":208}
  one:u64 = const() {"value":1}
  ten:u64 = const() {"value":10}
  jump send(p,o,t,w,nil,v,d,state,n,first,one,one,ten)
block send(p1:readbuf,o1:mutbuf,t1:mutbuf,w1:mutbuf,e1:readbuf,v1:u64,d1:mutbuf,s1:mutbuf,n1:usize,at1:usize,id1:u64,k1:u64,h1:u64)
  next1:usize = call(o1,at1,t1,n1) {"function":"append"}
  typer:bool = const() {"value":true}
  count1:u32 = call(t1,d1,s1,n1,typer) {"function":"invoke"}
  length1:usize = int.cast(count1) {"mode":"wrap"}
  after1:usize = call(o1,next1,d1,length1) {"function":"append"}
  size1:usize = call(d1,count1,s1,t1,id1,k1) {"function":"response"}
  z1:usize = const() {"value":0}
  room1:bool = compare.gt(after1,z1)
  valid1:bool = compare.gt(size1,z1)
  ok1:bool = bool.and(room1,valid1)
  branch ok1 accept(p1,o1,t1,w1,e1,v1,d1,s1,size1,after1,id1,k1,h1) reject()
block accept(p2:readbuf,o2:mutbuf,t2:mutbuf,w2:mutbuf,e2:readbuf,v2:u64,d2:mutbuf,s2:mutbuf,n2:usize,at2:usize,id2:u64,k2:u64,h2:u64)
  next2:usize = call(o2,at2,t2,n2) {"function":"append"}
  ctor:bool = const() {"value":false}
  count2:u32 = call(t2,d2,w2,n2,ctor) {"function":"invoke"}
  header2:usize = const() {"value":64}
  after2:usize = call(o2,next2,d2,header2) {"function":"append"}
  zero2:u64 = const() {"value":0}
  first2:u64 = const() {"value":1}
  second2:u64 = const() {"value":2}
  third2:u64 = const() {"value":3}
  init2:bool = compare.eq(k2,first2)
  stage2:u64 = select(init2,second2,third2)
  ok2:bool = call(d2,count2,zero2,h2,stage2,v2,id2,zero2) {"function":"frame"}
  branch ok2 resume(p2,o2,t2,w2,e2,v2,d2,s2,after2,id2) reject()
block resume(p3:readbuf,o3:mutbuf,t3:mutbuf,w3:mutbuf,e3:readbuf,v3:u64,d3:mutbuf,s3:mutbuf,at3:usize,id3:u64)
  state3:readbuf = borrow.read(s3)
  count3:u32 = call(state3,t3,w3) {"function":"c0"}
  _ = loan.end(state3)
  header3:usize = const() {"value":64}
  after3:usize = call(o3,at3,t3,header3) {"function":"append"}
  a3:usize = const() {"value":24}
  b3:usize = const() {"value":56}
  phase3:u64 = buffer.load.u64.le(t3,a3)
  kind3:u64 = buffer.load.u64.le(t3,b3)
  one3:u64 = const() {"value":1}
  two3:u64 = const() {"value":2}
  three3:u64 = const() {"value":3}
  zero3:u64 = const() {"value":0}
  done3:bool = compare.eq(kind3,zero3)
  more3:u64 = int.add.checked(id3,one3)
  request3:u64 = select(done3,id3,more3)
  ready3:bool = call(t3,count3,two3,phase3,three3,v3,request3,kind3) {"function":"frame"}
  phaseok3:bool = call(phase3,kind3,request3) {"function":"phase"}
  valid3:bool = bool.and(ready3,phaseok3)
  branch valid3 render(p3,o3,t3,w3,e3,v3,d3,s3,after3,request3,kind3,phase3,done3) reject()
block render(p4:readbuf,o4:mutbuf,t4:mutbuf,w4:mutbuf,e4:readbuf,v4:u64,d4:mutbuf,s4:mutbuf,at4:usize,id4:u64,k4:u64,h4:u64,end4:bool)
  count4:u32 = call(e4,d4,w4) {"function":"r0"}
  size4:usize = int.cast(count4) {"mode":"wrap"}
  after4:usize = call(o4,at4,d4,size4) {"function":"append"}
  zero4:usize = const() {"value":0}
  room4:bool = compare.gt(after4,zero4)
  valid4:bool = call(d4,count4,id4,k4,v4) {"function":"tokens"}
  ok4:bool = bool.and(room4,valid4)
  branch ok4 dispatch(p4,o4,t4,w4,e4,v4,d4,s4,after4,id4,k4,h4,end4,size4) reject()
block dispatch(p5:readbuf,o5:mutbuf,t5:mutbuf,w5:mutbuf,e5:readbuf,v5:u64,d5:mutbuf,s5:mutbuf,at5:usize,id5:u64,k5:u64,h5:u64,end5:bool,size5:usize)
  branch end5 done(at5) prepare(p5,o5,t5,w5,e5,v5,d5,s5,at5,id5,k5,h5,size5)
block prepare(p6:readbuf,o6:mutbuf,t6:mutbuf,w6:mutbuf,e6:readbuf,v6:u64,d6:mutbuf,s6:mutbuf,at6:usize,id6:u64,k6:u64,h6:u64,size6:usize)
  length6:usize = call(p6,d6,t6,k6,size6) {"function":"request"}
  zero6:usize = const() {"value":0}
  valid6:bool = compare.gt(length6,zero6)
  branch valid6 send(p6,o6,t6,w6,e6,v6,d6,s6,length6,at6,id6,k6,h6) reject()
block done(total:usize)
  size:u32 = int.cast(total) {"mode":"checked"}
  ret(size)
block reject()
  failed:u32 = const() {"value":4294967295}
  ret(failed)
end
fn phase(h:u64,k:u64,id:u64) -> (bool) effects(read,write,trap) entry(start)
block start(h:u64,k:u64,id:u64)
  a:u64 = const() {"value":30}
  b:u64 = const() {"value":41}
  c:u64 = const() {"value":81}
  d:u64 = const() {"value":82}
  end:u64 = const() {"value":2000}
  z:u64 = const() {"value":0}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  five:u64 = const() {"value":5}
  cap:u64 = const() {"value":256}
  pa:bool = compare.eq(h,a)
  pb:bool = compare.eq(h,b)
  pc:bool = compare.eq(h,c)
  pd:bool = compare.eq(h,d)
  pe:bool = compare.eq(h,end)
  ka:bool = compare.eq(k,two)
  kb:bool = compare.eq(k,three)
  kd:bool = compare.eq(k,five)
  ke:bool = compare.eq(k,z)
  type:bool = bool.or(pb,pc)
  params:bool = bool.and(pa,ka)
  resolve:bool = bool.and(type,kb)
  task:bool = bool.and(pd,kd)
  final:bool = bool.and(pe,ke)
  pair:bool = bool.or(params,resolve)
  other:bool = bool.or(task,final)
  known:bool = bool.or(pair,other)
  room:bool = compare.le(id,cap)
  ok:bool = bool.and(known,room)
  ret(ok)
end
fn tokens(s:mutbuf,n:u32,id:u64,k:u64,profile:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,id:u64,k:u64,profile:u64)
  z:u64 = const() {"value":0}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  h:u64 = const() {"value":64}
  fixed:u64 = const() {"value":48}
  count:u64 = int.cast(n) {"mode":"wrap"}
  actual:u64 = int.sub.wrap(count,h)
  min_size:u64 = const() {"value":112}
  enough:bool = compare.ge(count,min_size)
  cap:u64 = const() {"value":65536}
  small:bool = compare.le(count,cap)
  done:bool = compare.eq(k,z)
  task:bool = compare.eq(k,five)
  variable:bool = bool.or(done,task)
  usable:bool = bool.and(enough,small)
  chosen:bool = bool.and(usable,variable)
  expected:u64 = select(chosen,actual,fixed)
  normal:u64 = select(task,three,two)
  fields:u64 = select(done,six,normal)
  item:u64 = select(done,three,k)
  other:u64 = select(task,two,z)
  tag:u64 = select(done,two,other)
  header:bool = call(s,n,k,id,fields,expected,item,tag) {"function":"message"}
  final_min:u64 = const() {"value":160}
  p1:usize = const() {"value":104}
  p2:usize = const() {"value":112}
  p3:usize = const() {"value":120}
  p4:usize = const() {"value":128}
  p5:usize = const() {"value":136}
  offset:u64 = const() {"value":24}
  ver:u64 = buffer.load.u64.le(s,p1)
  boolean:u64 = buffer.load.u64.le(s,p2)
  legacy:u64 = buffer.load.u64.le(s,p3)
  source:u64 = buffer.load.u64.le(s,p4)
  index:u64 = buffer.load.u64.le(s,p5)
  match0:bool = compare.ge(count,final_min)
  match1:bool = compare.eq(ver,profile)
  match2:bool = compare.eq(boolean,three)
  match3:bool = compare.eq(legacy,z)
  match4:bool = compare.eq(source,z)
  match5:bool = compare.eq(index,offset)
  pair1:bool = bool.and(match0,match1)
  pair2:bool = bool.and(match2,match3)
  pair3:bool = bool.and(match4,match5)
  shape:bool = bool.and(pair1,pair2)
  complete:bool = bool.and(shape,pair3)
  intermediate:bool = bool.not(done)
  valid:bool = bool.or(intermediate,complete)
  range:bool = bool.and(valid,usable)
  ok:bool = bool.and(range,header)
  ret(ok)
end
fn append(o:mutbuf,at:usize,s:mutbuf,n:usize) -> (usize) effects(read,write,trap) entry(start)
block start(o:mutbuf,at:usize,s:mutbuf,n:usize)
  zero:usize = const() {"value":0}
  lower:bool = compare.gt(at,zero)
  hdr:usize = const() {"value":8}
  cap:usize = const() {"value":131072}
  valid:bool = compare.le(n,cap)
  extent:usize = buffer.len(o)
  left:usize = int.sub.wrap(extent,at)
  need:usize = int.add.wrap(n,hdr)
  fits:bool = compare.ge(left,need)
  upper:bool = compare.le(at,extent)
  inside:bool = bool.and(lower,upper)
  space:bool = bool.and(fits,inside)
  ok:bool = bool.and(valid,space)
  branch ok write(o,at,s,n,hdr) reject()
block write(out:mutbuf,pos:usize,src:mutbuf,size:usize,head:usize)
  len:u64 = int.cast(size) {"mode":"wrap"}
  _ = buffer.store.u64.le(out,pos,len)
  begin:usize = int.add.checked(pos,head)
  z:usize = const() {"value":0}
  raw:readbuf = borrow.read(src)
  _ = buffer.copy_range(out,raw,begin,z,size)
  _ = loan.end(raw)
  end:usize = int.add.checked(begin,size)
  ret(end)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn invoke(s:mutbuf,d:mutbuf,w:mutbuf,n:usize,types:bool) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:mutbuf,d:mutbuf,w:mutbuf,n:usize,types:bool)
  copy:buffer,ok:bool = buffer.try_new(n)
  branch ok prepare(s,d,w,n,types,copy) reject(copy)
block prepare(src:mutbuf,dst:mutbuf,work:mutbuf,size:usize,typed:bool,owner:buffer)
  view:readbuf = borrow.read(src)
  exact:mutbuf = borrow.mut(owner)
  _ = buffer.copy(exact,view,size)
  _ = loan.end(exact)
  _ = loan.end(view)
  branch typed type(owner,dst,work) ctor(owner,dst,work)
block type(a:buffer,b:mutbuf,c:mutbuf)
  raw1:readbuf = borrow.read(a)
  count1:u32 = call(raw1,b,c) {"function":"t0"}
  _ = loan.end(raw1)
  _ = owner.drop(a)
  ret(count1)
block ctor(x:buffer,y:mutbuf,z:mutbuf)
  raw2:readbuf = borrow.read(x)
  count2:u32 = call(raw2,y,z) {"function":"c0"}
  _ = loan.end(raw2)
  _ = owner.drop(x)
  ret(count2)
block reject(dead:buffer)
  _ = owner.drop(dead)
  failed:u32 = const() {"value":4294967295}
  ret(failed)
end
