fn f44(buf:mutbuf,a:u64,b:u64,c:u64,d:u64) -> (u64) effects(read,write,trap) entry(start)
block start(buf:mutbuf,a:u64,b:u64,c:u64,d:u64)
  off0:usize = const() {"value":0}
  off1:usize = const() {"value":8}
  off2:usize = const() {"value":16}
  off3:usize = const() {"value":24}
  w0:u64 = buffer.load.u64.le(buf,off0)
  w1:u64 = buffer.load.u64.le(buf,off1)
  w2:u64 = buffer.load.u64.le(buf,off2)
  w3:u64 = buffer.load.u64.le(buf,off3)
  eq0:bool = compare.eq(w0,a)
  eq1:bool = compare.eq(w1,b)
  eq2:bool = compare.eq(w2,c)
  eq3:bool = compare.eq(w3,d)
  lo:bool = bool.and(eq0,eq1)
  hi:bool = bool.and(eq2,eq3)
  both:bool = bool.and(lo,hi)
  yes:u64 = const() {"value":1}
  no:u64 = const() {"value":0}
  result:u64 = select(both,yes,no)
  ret(result)
end
