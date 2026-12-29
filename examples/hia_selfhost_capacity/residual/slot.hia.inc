fn through(source:readbuf,data:mutbuf,result:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(source:readbuf,data:mutbuf,result:mutbuf)
  value:u64 = call(data) {"function":"entry"}
  zero:usize = const() {"value":0}
  jump word(result,zero,value)
block word(dest:mutbuf,i:usize,n:u64)
  byte:u8 = int.cast(n) {"mode":"wrap"}
  _ = buffer.store(dest,i,byte)
  width:u64 = const() {"value":8}
  remaining:u64 = int.shr.checked(n,width)
  one:usize = const() {"value":1}
  next:usize = int.add.wrap(i,one)
  limit:usize = const() {"value":8}
  more:bool = compare.lt(next,limit)
  branch more word(dest,next,remaining) done()
block done()
  size:u32 = const() {"value":8}
  ret(size)
end
