fn decode(bytes:readbuf) -> (usize) effects(read,trap) entry(start)
block start(bytes:readbuf)
  zero:usize = const() {"value":0}
  initial:u64 = const() {"value":0}
  jump word(bytes,zero,initial)
block word(data:readbuf,i:usize,n:u64)
  ch:u8 = buffer.load(data,i)
  byte:u64 = int.cast(ch) {"mode":"wrap"}
  width:u64 = const() {"value":8}
  index:u64 = int.cast(i) {"mode":"wrap"}
  shift:u64 = int.mul.wrap(index,width)
  part:u64 = int.shl.checked(byte,shift)
  joined:u64 = bit.or(n,part)
  one:usize = const() {"value":1}
  next:usize = int.add.wrap(i,one)
  limit:usize = const() {"value":8}
  more:bool = compare.lt(next,limit)
  branch more word(data,next,joined) done(joined)
block done(value:u64)
  exact:usize = int.cast(value) {"mode":"wrap"}
  ret(exact)
end
