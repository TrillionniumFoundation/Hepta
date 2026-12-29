fn large_limit(w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf)
  schema:u64 = const() {"value":1048568}
  target:u64 = const() {"value":232}
  version:u64 = call(w,schema) {"function":"modulem0_f37"}
  format:u64 = call(w,target) {"function":"modulem0_f39"}
  current:u64 = const() {"value":9}
  exec_format:u64 = const() {"value":2}
  local_schema:bool = compare.eq(version,current)
  executable:bool = compare.eq(format,exec_format)
  local:bool = bool.and(local_schema,executable)
  three:u64 = const() {"value":3}
  six:u64 = const() {"value":6}
  size:u64 = select(local,six,three)
  ret(size)
end
fn large_results(w:mutbuf,base:u64,n:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,base:u64,n:u64)
  three:u64 = const() {"value":3}
  check:bool = compare.gt(n,three)
  first:u64 = const() {"value":192}
  width:u64 = const() {"value":8}
  bytes:u64 = int.mul.wrap(n,width)
  last:u64 = int.add.wrap(first,bytes)
  branch check scan(w,base,first,last) done()
block scan(m:mutbuf,b:u64,i:u64,stop:u64)
  p:u64 = int.add.wrap(b,i)
  t:u64 = call(m,p) {"function":"modulem0_f37"}
  valid:u64 = call(t) {"function":"modulem0_f98"}
  one:u64 = const() {"value":1}
  scalar:bool = compare.eq(valid,one)
  branch scalar advance(m,b,i,stop) reject(m)
block advance(d:mutbuf,row:u64,index:u64,limit:u64)
  eight:u64 = const() {"value":8}
  next:u64 = int.add.wrap(index,eight)
  more:bool = compare.lt(next,limit)
  branch more scan(d,row,next,limit) done()
block reject(state:mutbuf)
  code:u64 = const() {"value":3}
  refused:u64 = call(state,code) {"function":"modulem0_f35"}
  ret(refused)
block done()
  zero:u64 = const() {"value":0}
  ret(zero)
end
