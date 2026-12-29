fn six_scalar(w:mutbuf,base:u64,n:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,base:u64,n:u64)
  six:u64 = const() {"value":6}
  check:bool = compare.eq(n,six)
  first:u64 = const() {"value":192}
  last:u64 = const() {"value":240}
  branch check scan(w,base,first,last) done()
block scan(m:mutbuf,b:u64,i:u64,stop:u64)
  p:u64 = int.add.wrap(b,i)
  t:u64 = call(m,p) {"function":"f37"}
  valid:u64 = call(t) {"function":"f98"}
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
  refused:u64 = call(state,code) {"function":"f35"}
  ret(refused)
block done()
  zero:u64 = const() {"value":0}
  ret(zero)
end
