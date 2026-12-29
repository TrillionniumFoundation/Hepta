fn forward(p:readbuf,o:mutbuf,n:usize,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,n:usize,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf)
  total:usize = call(o,n,t) {"function":"prepare"}
  zero:usize = const() {"value":0}
  valid:bool = compare.gt(total,zero)
  branch valid reserve(p,o,t,s,d,nil,total) reject()
block reserve(src:readbuf,dest:mutbuf,tmp:mutbuf,types:mutbuf,result:mutbuf,empty:readbuf,bytes:usize)
  first:usize = const() {"value":201326592}
  second:usize = const() {"value":83886080}
  cap:usize = const() {"value":65536}
  owner1:buffer,ok1:bool = buffer.try_new(first)
  owner2:buffer,ok2:bool = buffer.try_new(second)
  owner3:buffer,ok3:bool = buffer.try_new(cap)
  both:bool = bool.and(ok1,ok2)
  ok:bool = bool.and(both,ok3)
  branch ok run(src,dest,tmp,types,result,empty,bytes,owner1,owner2,owner3) drop(owner1,owner2,owner3)
block run(raw:readbuf,out:mutbuf,stage:mutbuf,state:mutbuf,data:mutbuf,z:readbuf,size:usize,a:buffer,b:buffer,c:buffer)
  functions:mutbuf = borrow.mut(a)
  outer:mutbuf = borrow.mut(b)
  frame:mutbuf = borrow.mut(c)
  status:u32 = call(raw,out,stage,state,data,z,size,functions,outer,frame) {"function":"issue"}
  _ = loan.end(frame)
  _ = loan.end(outer)
  _ = loan.end(functions)
  _ = owner.drop(c)
  _ = owner.drop(b)
  _ = owner.drop(a)
  ret(status)
block drop(dead1:buffer,dead2:buffer,dead3:buffer)
  _ = owner.drop(dead3)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  jump reject()
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn prepare(o:mutbuf,n:usize,t:mutbuf) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,n:usize,t:mutbuf)
  owned:buffer,ok:bool = buffer.try_new(n)
  branch ok run(o,n,t,owned) drop(owned)
block run(src:mutbuf,bytes:usize,out:mutbuf,owner:buffer)
  input:readbuf = borrow.read(src)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,input,bytes)
  _ = loan.end(copy)
  _ = loan.end(input)
  packet:readbuf = borrow.read(owner)
  total:usize = call(packet,out) {"function":"document"}
  _ = loan.end(packet)
  _ = owner.drop(owner)
  ret(total)
block drop(empty:buffer)
  _ = owner.drop(empty)
  zero:usize = const() {"value":0}
  ret(zero)
end
fn document(s:readbuf,t:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,t:mutbuf)
  n:usize = call(s) {"function":"envelope"}
  z:usize = const() {"value":0}
  good:bool = compare.gt(n,z)
  branch good document(s,t,n) reject()
block document(packet:readbuf,work:mutbuf,count:usize)
  base:usize = const() {"value":24}
  suffix:usize = const() {"value":17}
  before:usize = int.sub.checked(count,suffix)
  body:usize = int.sub.checked(before,base)
  _ = buffer.copy_range(work,packet,base,base,body)
  extent:usize = call(packet,work,count,before) {"function":"registry"}
  zero:usize = const() {"value":0}
  maximum:usize = const() {"value":400000}
  small:bool = compare.le(extent,maximum)
  known:bool = compare.gt(extent,zero)
  ok:bool = bool.and(small,known)
  branch ok done(extent) reject()
block done(total:usize)
  ret(total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn send(s:mutbuf,n:usize,o:mutbuf,w:mutbuf,fn:bool) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:mutbuf,n:usize,o:mutbuf,w:mutbuf,fn:bool)
  exact:buffer,ok:bool = buffer.try_new(n)
  branch ok run(s,n,o,w,fn,exact) reject(exact)
block run(stage:mutbuf,count:usize,out:mutbuf,work:mutbuf,admit:bool,owner:buffer)
  data:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,data,count)
  _ = loan.end(copy)
  _ = loan.end(data)
  branch admit function(owner,out,work) outer(owner,out,work)
block function(a:buffer,b:mutbuf,c:mutbuf)
  input1:readbuf = borrow.read(a)
  result1:u32 = call(input1,b,c) {"function":"a0"}
  _ = loan.end(input1)
  _ = owner.drop(a)
  ret(result1)
block outer(x:buffer,y:mutbuf,z:mutbuf)
  input2:readbuf = borrow.read(x)
  result2:u32 = call(input2,y,z) {"function":"b0"}
  _ = loan.end(input2)
  _ = owner.drop(x)
  ret(result2)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
