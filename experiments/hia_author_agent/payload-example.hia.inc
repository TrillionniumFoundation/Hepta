hia-asm.v2 hepta.hia.program.v9 selfhost_exec
fn count(src:readbuf,dst:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  length:usize = buffer.len(src)
  size:u32 = int.cast(length) {"mode":"wrap"}
  one:u32 = const 1
  # Independent of one. The input size is available here.
  pair:u32 = int.add.wrap(size,size)
  total:u32 = int.add.wrap(pair,one)
  byte:u8 = int.cast(total) {"mode":"wrap"}
  zero:usize = const 0
  _ = buffer.store(dst,zero,byte)
  ret(one)
end
