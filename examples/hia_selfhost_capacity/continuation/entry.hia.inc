fn handoff(s:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,dst:mutbuf,tmp:mutbuf)
  count:u32 = call(s,tmp,dst) {"function":"packet"}
  length:usize = int.cast(count) {"mode":"wrap"}
  limit:usize = buffer.len(tmp)
  fits:bool = compare.le(length,limit)
  branch fits reserve(dst,tmp,length) reject()
block reserve(out:mutbuf,data:mutbuf,n:usize)
  size:usize = const() {"value":201326592}
  zero:usize = const() {"value":0}
  source:buffer,first:bool = buffer.try_new(n)
  state:buffer,second:bool = buffer.try_new(size)
  empty:buffer,third:bool = buffer.try_new(zero)
  pair:bool = bool.and(first,second)
  ok:bool = bool.and(pair,third)
  branch ok run(out,data,n,source,state,empty) drop(source,state,empty)
block run(target:mutbuf,stage:mutbuf,extent:usize,orig:buffer,store:buffer,nil:buffer)
  src:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(orig)
  _ = buffer.copy(copy,src,extent)
  _ = loan.end(copy)
  _ = loan.end(src)
  p:readbuf = borrow.read(orig)
  w:mutbuf = borrow.mut(store)
  unused:readbuf = borrow.read(nil)
  result:u32 = call(p,target,stage,w,unused) {"function":"begin"}
  _ = loan.end(unused)
  _ = loan.end(w)
  _ = loan.end(p)
  _ = owner.drop(nil)
  _ = owner.drop(store)
  _ = owner.drop(orig)
  ret(result)
block drop(dead1:buffer,dead2:buffer,dead3:buffer)
  _ = owner.drop(dead3)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  jump reject()
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn begin(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,empty:readbuf) -> (u32) effects(alloc,read,write,trap) entry(first)
block first(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,empty:readbuf)
  n:u32 = call(p,t,w) {"function":"c0"}
  at:usize = const() {"value":40}
  profile:u64 = buffer.load.u64.le(t,at)
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  phase:u64 = const() {"value":10}
  low:bool = compare.ge(profile,one)
  high:bool = compare.le(profile,three)
  allowed:bool = bool.and(low,high)
  checked:bool = call(t,n,two,phase,one,profile,one,one) {"function":"frame"}
  ok:bool = bool.and(checked,allowed)
  branch ok stream(p,o,t,w,empty,profile) reject()
block stream(src:readbuf,dst:mutbuf,tmp:mutbuf,state:mutbuf,nil:readbuf,v:u64)
  h:usize = const() {"value":64}
  size:usize = const() {"value":144}
  zero:usize = const() {"value":0}
  owner:readbuf = borrow.read(tmp)
  _ = buffer.copy(dst,owner,h)
  _ = loan.end(owner)
  bytes:u32 = call(nil,tmp,state) {"function":"r0"}
  render:readbuf = borrow.read(tmp)
  _ = buffer.copy_range(dst,render,h,zero,size)
  _ = loan.end(render)
  id:u64 = const() {"value":1}
  fields:u64 = const() {"value":4}
  payload:u64 = const() {"value":80}
  good:bool = call(tmp,bytes,id,fields,payload) {"function":"message"}
  branch good command(src,dst,tmp,state,nil,v) reject()
block command(s:readbuf,d:mutbuf,a:mutbuf,b:mutbuf,e:readbuf,version:u64)
  length:usize = call(s,a,d,version) {"function":"command"}
  limit:usize = const() {"value":65536}
  z:usize = const() {"value":0}
  positive:bool = compare.gt(length,z)
  small:bool = compare.le(length,limit)
  valid:bool = bool.and(positive,small)
  branch valid start(d,a,b,e,version,length) reject()
block start(out:mutbuf,temp:mutbuf,arena:mutbuf,unused:readbuf,pf:u64,sz:usize)
  status:u32 = call(out,temp,arena,unused,pf,sz) {"function":"initialize"}
  ret(status)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn initialize(o:mutbuf,t:mutbuf,w:mutbuf,empty:readbuf,version:u64,n:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,w:mutbuf,empty:readbuf,version:u64,n:usize)
  cap:usize = const() {"value":67108864}
  size:usize = const() {"value":134217728}
  frame:usize = const() {"value":64}
  request:buffer,ok1:bool = buffer.try_new(n)
  output:buffer,ok2:bool = buffer.try_new(cap)
  session:buffer,ok3:bool = buffer.try_new(size)
  reply:buffer,ok4:bool = buffer.try_new(frame)
  pair:bool = bool.and(ok1,ok2)
  more:bool = bool.and(ok3,ok4)
  ready:bool = bool.and(pair,more)
  branch ready run(o,t,w,empty,version,n,request,output,session,reply) drop(request,output,session,reply)
block run(dst:mutbuf,tmp:mutbuf,work:mutbuf,nil:readbuf,v:u64,extent:usize,input:buffer,result:buffer,state:buffer,response:buffer)
  raw:readbuf = borrow.read(tmp)
  command:mutbuf = borrow.mut(input)
  _ = buffer.copy(command,raw,extent)
  _ = loan.end(command)
  _ = loan.end(raw)
  src:readbuf = borrow.read(input)
  data:mutbuf = borrow.mut(result)
  types:mutbuf = borrow.mut(state)
  ack:mutbuf = borrow.mut(response)
  status:u32 = call(src,dst,tmp,work,nil,v,data,types,ack) {"function":"session"}
  _ = loan.end(ack)
  _ = loan.end(types)
  _ = loan.end(data)
  _ = loan.end(src)
  _ = owner.drop(response)
  _ = owner.drop(state)
  _ = owner.drop(result)
  _ = owner.drop(input)
  ret(status)
block drop(dead1:buffer,dead2:buffer,dead3:buffer,dead4:buffer)
  _ = owner.drop(dead4)
  _ = owner.drop(dead3)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn session(s:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,d:mutbuf,state:mutbuf,ack:mutbuf) -> (u32) effects(read,write,trap) entry(init)
block init(s:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,d:mutbuf,state:mutbuf,ack:mutbuf)
  n:u32 = call(s,d,state) {"function":"t0"}
  valid:bool = call(d,n) {"function":"typed"}
  branch valid publish(s,o,t,w,nil,v,d,state,ack,n) reject()
block publish(command:readbuf,out:mutbuf,tmp:mutbuf,work:mutbuf,empty:readbuf,version:u64,reply:mutbuf,arena:mutbuf,a:mutbuf,len:u32)
  base:usize = const() {"value":512}
  z:usize = const() {"value":0}
  offset:usize = const() {"value":208}
  h:usize = const() {"value":64}
  length:usize = int.cast(len) {"mode":"wrap"}
  bytes:usize = buffer.len(command)
  cursor:usize = int.add.checked(base,length)
  stop:usize = int.add.checked(cursor,bytes)
  descriptors:readbuf = borrow.read(reply)
  _ = buffer.copy_range(out,descriptors,base,z,length)
  _ = loan.end(descriptors)
  _ = buffer.copy_range(out,command,cursor,z,bytes)
  zero:u64 = const() {"value":0}
  id:u64 = const() {"value":1}
  request:usize = const() {"value":8}
  kind:usize = const() {"value":16}
  magic:u64 = const() {"value":3544421229576407368}
  _ = buffer.store.u64.le(a,z,magic)
  _ = buffer.store.u64.le(a,request,id)
  _ = buffer.store.u64.le(a,kind,id)
  control24:usize = const() {"value":24}
  control32:usize = const() {"value":32}
  control40:usize = const() {"value":40}
  control48:usize = const() {"value":48}
  control56:usize = const() {"value":56}
  _ = buffer.store.u64.le(a,control24,zero)
  _ = buffer.store.u64.le(a,control32,zero)
  _ = buffer.store.u64.le(a,control40,zero)
  _ = buffer.store.u64.le(a,control48,zero)
  _ = buffer.store.u64.le(a,control56,zero)
  ackbuf:readbuf = borrow.read(a)
  _ = buffer.copy_range(out,ackbuf,offset,z,h)
  next:u32 = call(ackbuf,tmp,work) {"function":"c0"}
  _ = loan.end(ackbuf)
  two:u64 = const() {"value":2}
  phase:u64 = const() {"value":10}
  admitted:bool = call(tmp,next,zero,phase,two,version,id,zero) {"function":"frame"}
  branch admitted resume(out,tmp,work,empty,version,arena,stop) reject()
block resume(dst:mutbuf,buf:mutbuf,store:mutbuf,unused:readbuf,pf:u64,types:mutbuf,extent:usize)
  here:usize = const() {"value":272}
  h2:usize = const() {"value":64}
  z2:usize = const() {"value":0}
  after:readbuf = borrow.read(buf)
  _ = buffer.copy_range(dst,after,here,z2,h2)
  _ = loan.end(after)
  current:readbuf = borrow.read(types)
  count:u32 = call(current,buf,store) {"function":"c0"}
  _ = loan.end(current)
  second:u64 = const() {"value":2}
  stage:u64 = const() {"value":3}
  params:u64 = const() {"value":30}
  ok:bool = call(buf,count,second,params,stage,pf,second,second) {"function":"frame"}
  branch ok render(dst,buf,store,unused,extent) reject()
block render(target:mutbuf,staging:mutbuf,owner:mutbuf,nothing:readbuf,total:usize)
  where:usize = const() {"value":336}
  end:usize = const() {"value":400}
  h3:usize = const() {"value":64}
  framebytes:usize = const() {"value":112}
  z3:usize = const() {"value":0}
  verified:readbuf = borrow.read(staging)
  _ = buffer.copy_range(target,verified,where,z3,h3)
  _ = loan.end(verified)
  size:u32 = call(nothing,staging,owner) {"function":"r0"}
  message:readbuf = borrow.read(staging)
  _ = buffer.copy_range(target,message,end,z3,framebytes)
  _ = loan.end(message)
  req:u64 = const() {"value":2}
  packet:u64 = const() {"value":48}
  complete:bool = call(staging,size,req,req,packet) {"function":"message"}
  branch complete done(total) reject()
block done(bound:usize)
  returned:u32 = int.cast(bound) {"mode":"checked"}
  ret(returned)
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
