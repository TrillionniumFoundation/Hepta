fn f10(out:mutbuf,at:u64,value:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(out:mutbuf,at:u64,value:u64)
  index:usize = int.cast(at) {"mode":"wrap"}
  _ = buffer.store.u64.le(out,index,value)
  zero:u64 = const() {"value":0}
  ret(zero)
end
fn f11(packet:readbuf,at:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(packet:readbuf,at:u64)
  index:usize = int.cast(at) {"mode":"wrap"}
  value:u64 = buffer.load.u64.le(packet,index)
  ret(value)
end
fn f12(state:mutbuf,at:u64,value:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(state:mutbuf,at:u64,value:u64)
  index:usize = int.cast(at) {"mode":"wrap"}
  _ = buffer.store.u64.le(state,index,value)
  zero:u64 = const() {"value":0}
  ret(zero)
end
fn f13(state:mutbuf,at:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(state:mutbuf,at:u64)
  index:usize = int.cast(at) {"mode":"wrap"}
  value:u64 = buffer.load.u64.le(state,index)
  ret(value)
end
