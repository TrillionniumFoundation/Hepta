hia-asm.v1 hepta.hia.program.v9 byte_map_frontend
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  allowed:u64 = call(src) {"function":"f39"}
  yes:u64 = const() {"value":1}
  ok:bool = compare.eq(allowed,yes)
  branch ok parse(src,dst,tmp) refuse()
block refuse()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
block parse(source:readbuf,out:mutbuf,work:mutbuf)
  result:u32 = call(source,out,work) {"function":"f38"}
  count:usize = int.cast(result) {"mode":"wrap"}
  old:usize = const() {"value":66}
  limit:usize = const() {"value":32768}
  valid:bool = compare.gt(count,old)
  small:bool = compare.le(count,limit)
  parsed:bool = bool.and(valid,small)
  branch parsed wrap(out,old,count) refuse()
block wrap(buffer:mutbuf,from:usize,extent:usize)
  rest:usize = int.sub.wrap(extent,from)
  header:usize = const() {"value":2554}
  total:usize = int.add.wrap(header,rest)
  room:usize = buffer.len(buffer)
  fits:bool = compare.ge(room,total)
  branch fits emit(buffer,header,from,rest,total) full()
block full()
  error:u32 = const() {"value":4294967294}
  ret(error)
block emit(image:mutbuf,destination:usize,offset:usize,length:usize,size:usize)
  _ = buffer.move_within(image,destination,offset,length)
  written:u64 = call(image) {"function":"f46"}
  expected:u64 = const() {"value":2554}
  exact:bool = compare.eq(written,expected)
  bytes:u32 = int.cast(size) {"mode":"wrap"}
  branch exact success(bytes) refuse()
block success(n:u32)
  ret(n)
end
