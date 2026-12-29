fn f8(out:mutbuf,state:mutbuf,value:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(out:mutbuf,state:mutbuf,value:u64)
  start:usize = const() {"value":0}
  cursor:u64 = buffer.load.u64.le(state,start)
  at:usize = int.cast(cursor) {"mode":"wrap"}
  byte:u8 = int.cast(value) {"mode":"wrap"}
  _ = buffer.store(out,at,byte)
  one:u64 = const() {"value":1}
  after:u64 = int.add.wrap(cursor,one)
  _ = buffer.store.u64.le(state,start,after)
  zero:u64 = const() {"value":0}
  ret(zero)
end
