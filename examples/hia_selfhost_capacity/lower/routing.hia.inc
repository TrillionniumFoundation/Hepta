fn run_kernel(state:mutbuf,reply:mutbuf,fn:mutbuf,role:u64) -> (u32) effects(read,write,trap) entry(start)
block start(state:mutbuf,reply:mutbuf,fn:mutbuf,role:u64)
  one:u64 = const() {"value":1}
  basic:bool = compare.eq(role,one)
  branch basic records(state,reply,fn) choose(state,reply,fn,role)
block records(s1:mutbuf,r1:mutbuf,f1:mutbuf)
  view1:readbuf = borrow.read(s1)
  n1:u32 = call(view1,r1,f1) {"function":"g0"}
  _ = loan.end(view1)
  ret(n1)
block choose(s2:mutbuf,r2:mutbuf,f2:mutbuf,k2:u64)
  two:u64 = const() {"value":2}
  next:bool = compare.eq(k2,two)
  branch next advanced(s2,r2,f2) terms(s2,r2,f2)
block advanced(s3:mutbuf,r3:mutbuf,f3:mutbuf)
  view3:readbuf = borrow.read(s3)
  n3:u32 = call(view3,r3,f3) {"function":"j0"}
  _ = loan.end(view3)
  ret(n3)
block terms(s4:mutbuf,r4:mutbuf,f4:mutbuf)
  view4:readbuf = borrow.read(s4)
  n4:u32 = call(view4,r4,f4) {"function":"k0"}
  _ = loan.end(view4)
  ret(n4)
end
fn deliver(t:mutbuf,n:usize,r:mutbuf,f:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(t:mutbuf,n:usize,r:mutbuf,f:mutbuf)
  owned:buffer,ok:bool = buffer.try_new(n)
  branch ok run(t,n,r,f,owned) reject(owned)
block run(stage:mutbuf,count:usize,out:mutbuf,work:mutbuf,owner:buffer)
  data:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,data,count)
  _ = loan.end(copy)
  _ = loan.end(data)
  input:readbuf = borrow.read(owner)
  result:u32 = call(input,out,work) {"function":"g0"}
  _ = loan.end(input)
  _ = owner.drop(owner)
  ret(result)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
fn direction(role:u64,action:u64,phase:u64) -> (u64) effects() entry(start)
block start(role:u64,action:u64,phase:u64)
  z:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  code1:u64 = const() {"value":20}
  code2:u64 = const() {"value":21}
  code3:u64 = const() {"value":30}
  mode1:bool = compare.eq(role,one)
  mode2:bool = compare.eq(role,two)
  mode3:bool = compare.eq(role,three)
  service:bool = compare.eq(action,two)
  to_terms:bool = compare.eq(action,code1)
  to_records:bool = compare.eq(action,code2)
  to_advanced:bool = compare.eq(action,code3)
  h100:u64 = const() {"value":100}
  h101:u64 = const() {"value":101}
  h102:u64 = const() {"value":102}
  h110:u64 = const() {"value":110}
  h111:u64 = const() {"value":111}
  h120:u64 = const() {"value":120}
  h121:u64 = const() {"value":121}
  h130:u64 = const() {"value":130}
  h150:u64 = const() {"value":150}
  h1000:u64 = const() {"value":1000}
  h2000:u64 = const() {"value":2000}
  p100:bool = compare.eq(phase,h100)
  p101:bool = compare.eq(phase,h101)
  p102:bool = compare.eq(phase,h102)
  p110:bool = compare.eq(phase,h110)
  p111:bool = compare.eq(phase,h111)
  p120:bool = compare.eq(phase,h120)
  p121:bool = compare.eq(phase,h121)
  p130:bool = compare.eq(phase,h130)
  p150:bool = compare.eq(phase,h150)
  p1000:bool = compare.eq(phase,h1000)
  p2000:bool = compare.eq(phase,h2000)
  basic1:bool = bool.or(p102,p111)
  basic2:bool = bool.or(p121,p130)
  basic3:bool = bool.or(basic1,basic2)
  params:bool = bool.or(basic3,p150)
  record:bool = bool.or(p110,p120)
  ask:bool = bool.and(mode1,service)
  part:bool = bool.and(ask,record)
  simple:bool = bool.and(ask,params)
  forward1:bool = bool.and(mode1,to_terms)
  forward2:bool = bool.and(mode1,to_advanced)
  terminal:bool = bool.and(forward1,p1000)
  advanced:bool = bool.and(forward2,p102)
  back1:bool = bool.and(mode2,p101)
  back2:bool = bool.and(mode3,p100)
  back3:bool = bool.or(back1,back2)
  back:bool = bool.and(back3,to_records)
  final1:bool = bool.and(mode3,service)
  final:bool = bool.and(final1,p2000)
  choice1:u64 = select(back,one,z)
  choice2:u64 = select(advanced,two,choice1)
  choice3:u64 = select(terminal,three,choice2)
  choice4:u64 = select(part,four,choice3)
  choice5:u64 = select(simple,five,choice4)
  result:u64 = select(final,six,choice5)
  ret(result)
end
fn route(s:mutbuf,n:u32,role:u64,previous:u64,slots:u64,id:u64) -> (u64,u64,u64) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,role:u64,previous:u64,slots:u64,id:u64)
  a:usize = const() {"value":8}
  b:usize = const() {"value":24}
  c:usize = const() {"value":32}
  action:u64 = buffer.load.u64.le(s,a)
  phase:u64 = buffer.load.u64.le(s,b)
  serial:u64 = buffer.load.u64.le(s,c)
  move:u64 = call(role,action,phase) {"function":"direction"}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  limit:u64 = const() {"value":512}
  maximum:u64 = const() {"value":8192}
  magic:u64 = const() {"value":3544407953882827080}
  partial:bool = compare.eq(move,four)
  simple:bool = compare.eq(move,five)
  request:bool = bool.or(partial,simple)
  next:u64 = int.add.wrap(id,one)
  req:u64 = select(request,next,id)
  old:bool = compare.le(id,limit)
  new:bool = compare.le(req,limit)
  bounded:bool = bool.and(old,new)
  lower:bool = compare.ge(serial,previous)
  upper:bool = compare.le(serial,maximum)
  monotone:bool = bool.and(lower,upper)
  valid:bool = call(s,n,magic,action,zero,phase,serial,slots,req,zero) {"function":"matches"}
  counts:bool = bool.and(bounded,monotone)
  ok:bool = bool.and(valid,counts)
  result:u64 = select(ok,move,zero)
  ret(result,serial,req)
end
