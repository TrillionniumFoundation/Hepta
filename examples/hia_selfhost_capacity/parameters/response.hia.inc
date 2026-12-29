fn response(d:mutbuf,n:u32,s:mutbuf,t:mutbuf,id:u64,k:u64) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,n:u32,s:mutbuf,t:mutbuf,id:u64,k:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  eight:u64 = const() {"value":8}
  h:u64 = const() {"value":64}
  max:u64 = const() {"value":131072}
  limit:u64 = const() {"value":256}
  types:u64 = const() {"value":3544421251336456520}
  parameters:u64 = const() {"value":3544417922669693256}
  mark:u64 = const() {"value":3544421229576407368}
  first:bool = compare.eq(k,one)
  params:bool = compare.eq(k,two)
  expected:u64 = select(params,parameters,types)
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  b:usize = const() {"value":16}
  c:usize = const() {"value":24}
  e:usize = const() {"value":32}
  f:usize = const() {"value":40}
  g:usize = const() {"value":48}
  j:usize = const() {"value":56}
  magic:u64 = buffer.load.u64.le(d,z)
  code:u64 = buffer.load.u64.le(d,a)
  answer:u64 = buffer.load.u64.le(d,b)
  size:u64 = buffer.load.u64.le(d,c)
  reserved:u64 = buffer.load.u64.le(d,j)
  count:u64 = int.cast(n) {"mode":"wrap"}
  payload:u64 = int.sub.wrap(count,h)
  exact:bool = compare.eq(payload,size)
  bigger:bool = compare.gt(count,h)
  fits:bool = compare.le(count,max)
  good:bool = compare.eq(magic,expected)
  success:bool = compare.eq(code,zero)
  unused:bool = compare.eq(reserved,zero)
  range:bool = bool.and(bigger,fits)
  measured:bool = bool.and(range,exact)
  accepted:bool = bool.and(good,success)
  reserved_ok:bool = bool.and(accepted,unused)
  five:u64 = const() {"value":5}
  expected_size:u64 = const() {"value":12}
  task:bool = compare.eq(k,five)
  other:bool = bool.not(task)
  at1:usize = const() {"value":64}
  at2:usize = const() {"value":68}
  token1:u64 = const() {"value":2482439353359671931}
  token2:u64 = const() {"value":9033476732819301744}
  start1:u64 = buffer.load.u64.le(d,at1)
  start2:u64 = buffer.load.u64.le(d,at2)
  part1:bool = compare.eq(start1,token1)
  part2:bool = compare.eq(start2,token2)
  no_types:bool = compare.eq(size,expected_size)
  body:bool = bool.and(part1,part2)
  stable:bool = bool.and(no_types,body)
  allowed_task:bool = bool.or(other,stable)
  clean:bool = bool.and(reserved_ok,allowed_task)
  defined:bool = call(d,n) {"function":"typed"}
  later:bool = bool.not(first)
  typed:bool = bool.or(later,defined)
  bounded:bool = bool.and(measured,typed)
  scalar:u64 = select(first,zero,one)
  items:u64 = select(params,answer,scalar)
  allowed:bool = compare.le(items,limit)
  valid:bool = bool.and(clean,bounded)
  ok:bool = bool.and(valid,allowed)
  bytes:u64 = int.mul.wrap(items,eight)
  _ = buffer.store.u64.le(t,z,mark)
  _ = buffer.store.u64.le(t,a,id)
  _ = buffer.store.u64.le(t,b,k)
  _ = buffer.store.u64.le(t,c,zero)
  _ = buffer.store.u64.le(t,e,items)
  _ = buffer.store.u64.le(t,f,bytes)
  _ = buffer.store.u64.le(t,g,zero)
  _ = buffer.store.u64.le(t,j,zero)
  branch ok route(s,t,params,first,answer) reject()
block route(data:mutbuf,output:mutbuf,many:bool,init:bool,result:u64)
  branch many list(data,output,result) single(data,output,init,result)
block list(work:mutbuf,dst:mutbuf,number:u64)
  root:u64 = const() {"value":33554496}
  key:u64 = const() {"value":512}
  ref:u64 = call(work,root,key) {"function":"t11"}
  entry:u64 = call(work,ref) {"function":"t8"}
  offset:usize = const() {"value":64}
  jump step(work,dst,entry,number,offset)
block step(w1:mutbuf,o1:mutbuf,node:u64,left:u64,pos:usize)
  empty:u64 = const() {"value":18446744073709551615}
  final:bool = compare.eq(node,empty)
  end:u64 = const() {"value":0}
  last:bool = compare.eq(left,end)
  eq:bool = compare.eq(final,last)
  branch eq check(w1,o1,node,left,pos,final) reject()
block check(w2:mutbuf,o2:mutbuf,item:u64,rest:u64,at:usize,done:bool)
  branch done finish(at) write(w2,o2,item,rest,at)
block write(w3:mutbuf,o3:mutbuf,row:u64,remain:u64,index:usize)
  word:u64 = const() {"value":8}
  pointer:u64 = int.add.checked(row,word)
  value:u64 = call(w3,pointer) {"function":"f20"}
  borrowed:readbuf = borrow.read(w3)
  issued:u64 = call(borrowed,value) {"function":"c18"}
  _ = loan.end(borrowed)
  step3:u64 = const() {"value":1}
  known:bool = compare.eq(issued,step3)
  _ = buffer.store.u64.le(o3,index,value)
  next:u64 = call(w3,row) {"function":"t9"}
  remaining:u64 = int.sub.checked(remain,step3)
  width:usize = const() {"value":8}
  after:usize = int.add.checked(index,width)
  branch known step(w3,o3,next,remaining,after) reject()
block single(w4:mutbuf,o4:mutbuf,initial:bool,identifier:u64)
  header:usize = const() {"value":64}
  branch initial finish(header) scalar(w4,o4,identifier,header)
block scalar(w5:mutbuf,o5:mutbuf,type:u64,start:usize)
  view:readbuf = borrow.read(w5)
  status:u64 = call(view,type) {"function":"c18"}
  _ = loan.end(view)
  want:u64 = const() {"value":1}
  valid5:bool = compare.eq(status,want)
  _ = buffer.store.u64.le(o5,start,type)
  full:usize = const() {"value":72}
  branch valid5 finish(full) reject()
block finish(length:usize)
  ret(length)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn request(p:readbuf,d:mutbuf,t:mutbuf,k:u64,n:usize) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,d:mutbuf,t:mutbuf,k:u64,n:usize)
  five:u64 = const() {"value":5}
  task:bool = compare.eq(k,five)
  branch task protocol(p,d,t,n) unary(p,d,t,k)
block protocol(raw:readbuf,tokens:mutbuf,dst:mutbuf,length:usize)
  command:usize = call(raw,tokens,dst,length) {"function":"task_command"}
  ret(command)
block unary(s:readbuf,b:mutbuf,out:mutbuf,kind:u64)
  field:usize = const() {"value":104}
  reference:u64 = buffer.load.u64.le(b,field)
  at:usize = int.cast(reference) {"mode":"wrap"}
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  c:usize = const() {"value":16}
  e:usize = const() {"value":24}
  params:u64 = const() {"value":2}
  list:bool = compare.eq(kind,params)
  p1:u64 = const() {"value":8080084601045721723}
  p2:u64 = const() {"value":8243122671947182689}
  p3:u64 = const() {"value":7021781903261573747}
  p4:u64 = const() {"value":975336301}
  r1:u64 = const() {"value":8224199789121577595}
  r2:u64 = const() {"value":3180215846176781157}
  r3:u64 = const() {"value":63919421223458}
  a1:u64 = select(list,p1,r1)
  a2:u64 = select(list,p2,r2)
  a3:u64 = select(list,p3,r3)
  _ = buffer.store.u64.le(out,z,a1)
  _ = buffer.store.u64.le(out,a,a2)
  _ = buffer.store.u64.le(out,c,a3)
  _ = buffer.store.u64.le(out,e,p4)
  many:usize = const() {"value":28}
  single:usize = const() {"value":22}
  prefix:usize = select(list,many,single)
  end:usize = call(s,out,b,at,prefix) {"function":"definitions"}
  valid:bool = compare.gt(end,z)
  branch valid finish(out,end) reject()
block finish(target:mutbuf,pos:usize)
  close:u8 = const() {"value":125}
  _ = buffer.store(target,pos,close)
  step:usize = const() {"value":1}
  size:usize = int.add.checked(pos,step)
  ret(size)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
