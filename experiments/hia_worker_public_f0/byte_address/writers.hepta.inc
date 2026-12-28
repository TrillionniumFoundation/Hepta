fn f2(out:mutbuf,state:mutbuf,v:u64) -> (u64) effects(read,write,trap) entry(start)
block start(out:mutbuf,state:mutbuf,v:u64)
  base:usize = const() {"value":0}
  n:u64 = buffer.load.u64.le(state,base)
  one:u64 = const() {"value":1}
  after:u64 = int.add.wrap(n,one)
  at:usize = int.cast(n) {"mode":"wrap"}
  byte:u8 = int.cast(v) {"mode":"wrap"}
  _ = buffer.store(out,at,byte)
  _ = buffer.store.u64.le(state,base,after)
  success:u64 = const() {"value":0}
  ret(success)
end
fn f3(out:mutbuf,state:mutbuf,v:u64) -> (u64) effects(read,write,trap) entry(start)
block start(out:mutbuf,state:mutbuf,v:u64)
  shift:u64 = const() {"value":8}
  second:u64 = int.shr.checked(v,shift)
  third:u64 = int.shr.checked(second,shift)
  fourth:u64 = int.shr.checked(third,shift)
  a:u64 = call(out,state,v) {"function":"f2"}
  b:u64 = call(out,state,second) {"function":"f2"}
  c:u64 = call(out,state,third) {"function":"f2"}
  d:u64 = call(out,state,fourth) {"function":"f2"}
  ret(d)
end
