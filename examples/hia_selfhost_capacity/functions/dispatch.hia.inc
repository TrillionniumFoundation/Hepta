fn scalar(d:mutbuf,at:usize,flag:bool) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,flag:bool)
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  zero:u8 = const() {"value":0}
  ascii:u8 = const() {"value":48}
  step:usize = const() {"value":8}
  inc:usize = const() {"value":1}
  tag:u64 = select(flag,one,two)
  value:u8 = select(flag,zero,ascii)
  length:usize = int.add.checked(at,step)
  pos:usize = int.add.checked(length,step)
  next:usize = int.add.checked(pos,inc)
  _ = buffer.store.u64.le(d,at,tag)
  _ = buffer.store.u64.le(d,length,one)
  _ = buffer.store(d,pos,value)
  ret(next)
end
fn tail(d:mutbuf,at:usize,fn:bool) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,fn:bool)
  seven:u64 = const() {"value":7}
  six:u64 = const() {"value":6}
  count:u64 = select(fn,seven,six)
  zero:usize = const() {"value":0}
  header:usize = call(d,zero,count) {"function":"array"}
  branch fn function(d,at) outer(d,at)
block function(b1:mutbuf,i1:usize)
  yes1:bool = const() {"value":true}
  no1:bool = const() {"value":false}
  z1:u64 = const() {"value":0}
  origins:usize = call(b1,i1,z1) {"function":"array"}
  serial1:usize = call(b1,origins,no1) {"function":"scalar"}
  slots1:usize = call(b1,serial1,no1) {"function":"scalar"}
  legacy:usize = call(b1,slots1,yes1) {"function":"scalar"}
  index:usize = call(b1,legacy,no1) {"function":"scalar"}
  jump finish(b1,index)
block outer(b2:mutbuf,i2:usize)
  no2:bool = const() {"value":false}
  z2:u64 = const() {"value":0}
  serial2:usize = call(b2,i2,no2) {"function":"scalar"}
  slots2:usize = call(b2,serial2,no2) {"function":"scalar"}
  helpers:usize = call(b2,slots2,z2) {"function":"array"}
  names:usize = call(b2,helpers,z2) {"function":"array"}
  jump finish(b2,names)
block finish(out:mutbuf,next:usize)
  base:usize = const() {"value":0}
  size:usize = call(out,base,next) {"function":"seal"}
  ret(size)
end
fn invoke(data:mutbuf,n:usize,out:mutbuf,at:usize,function:bool) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(data:mutbuf,n:usize,out:mutbuf,at:usize,function:bool)
  first:usize = const() {"value":201326592}
  second:usize = const() {"value":83886080}
  work:usize = select(function,first,second)
  reply:usize = const() {"value":65536}
  exact:buffer,ok1:bool = buffer.try_new(n)
  response:buffer,ok2:bool = buffer.try_new(reply)
  state:buffer,ok3:bool = buffer.try_new(work)
  both:bool = bool.and(ok1,ok2)
  all:bool = bool.and(both,ok3)
  branch all run(data,n,out,at,function,exact,response,state) drop(exact,response,state)
block run(buf:mutbuf,size:usize,dst:mutbuf,pos:usize,admit:bool,s:buffer,d:buffer,w:buffer)
  raw:readbuf = borrow.read(buf)
  copy:mutbuf = borrow.mut(s)
  _ = buffer.copy(copy,raw,size)
  _ = loan.end(copy)
  _ = loan.end(raw)
  input:readbuf = borrow.read(s)
  output:mutbuf = borrow.mut(d)
  workspace:mutbuf = borrow.mut(w)
  result:usize = call(input,output,workspace,dst,pos,admit) {"function":"route"}
  _ = loan.end(workspace)
  _ = loan.end(output)
  _ = loan.end(input)
  _ = owner.drop(w)
  _ = owner.drop(d)
  _ = owner.drop(s)
  ret(result)
block drop(dead1:buffer,dead2:buffer,dead3:buffer)
  _ = owner.drop(dead3)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  z:usize = const() {"value":0}
  ret(z)
end
fn route(s:readbuf,o:mutbuf,w:mutbuf,d:mutbuf,at:usize,admit:bool) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf,d:mutbuf,at:usize,admit:bool)
  branch admit function(s,o,w,d,at) outer(s,o,w,d,at)
block function(s1:readbuf,o1:mutbuf,w1:mutbuf,d1:mutbuf,at1:usize)
  count1:u32 = call(s1,o1,w1) {"function":"a0"}
  magic1:u64 = const() {"value":3544407953882827080}
  size1:usize = const() {"value":0}
  off1:usize = const() {"value":16}
  jump check(s1,o1,d1,at1,count1,magic1,size1,off1)
block outer(s2:readbuf,o2:mutbuf,w2:mutbuf,d2:mutbuf,at2:usize)
  count2:u32 = call(s2,o2,w2) {"function":"b0"}
  magic2:u64 = const() {"value":3544423428800989512}
  size2:usize = const() {"value":8}
  off2:usize = const() {"value":80}
  jump check(s2,o2,d2,at2,count2,magic2,size2,off2)
block check(data:readbuf,reply:mutbuf,out:mutbuf,pos:usize,n:u32,magic:u64,field:usize,offset:usize)
  valid:bool = call(reply,n,magic) {"function":"ready"}
  branch valid write(data,reply,out,pos,field,offset) reject()
block write(src:readbuf,buffered:mutbuf,target:mutbuf,begin:usize,slot:usize,head:usize)
  zero:usize = const() {"value":0}
  width:usize = const() {"value":64}
  raw:readbuf = borrow.read(buffered)
  _ = buffer.copy_range(target,raw,head,zero,width)
  _ = loan.end(raw)
  bytes:usize = buffer.len(src)
  length:u64 = int.cast(bytes) {"mode":"wrap"}
  _ = buffer.store.u64.le(target,slot,length)
  _ = buffer.copy_range(target,src,begin,zero,bytes)
  end:usize = int.add.checked(begin,bytes)
  ret(end)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn ready(o:mutbuf,n:u32,magic:u64) -> (bool) effects(read,write,trap) entry(start)
block start(o:mutbuf,n:u32,magic:u64)
  zero:usize = const() {"value":0}
  width:u32 = const() {"value":64}
  exact:bool = compare.eq(n,width)
  first:u64 = buffer.load.u64.le(o,zero)
  header:bool = compare.eq(first,magic)
  valid:bool = bool.and(header,exact)
  eight:usize = const() {"value":8}
  branch valid visit(o,eight) reject()
block visit(s:mutbuf,at:usize)
  end:usize = const() {"value":64}
  done:bool = compare.eq(at,end)
  branch done accept() check(s,at)
block check(src:mutbuf,pos:usize)
  z:u64 = const() {"value":0}
  value:u64 = buffer.load.u64.le(src,pos)
  ok:bool = compare.eq(value,z)
  step:usize = const() {"value":8}
  next:usize = int.add.checked(pos,step)
  branch ok visit(src,next) reject()
block accept()
  yes:bool = const() {"value":true}
  ret(yes)
block reject()
  no:bool = const() {"value":false}
  ret(no)
end
