hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn assemble(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  bytes:usize = const() {"value":65536}
  area:buffer,ok:bool = buffer.try_new(bytes)
  branch ok parse(s,o,w,area) release(area)
block parse(s1:readbuf,o1:mutbuf,w1:mutbuf,b1:buffer)
  arena:mutbuf = borrow.mut(b1)
  result:u32 = call(s1,o1,arena) {"function":"p0"}
  _ = loan.end(arena)
  count:usize = int.cast(result) {"mode":"wrap"}
  zero:usize = const() {"value":0}
  maxsize:usize = const() {"value":8388608}
  nonzero:bool = compare.gt(count,zero)
  fits:bool = compare.le(count,maxsize)
  success:bool = bool.and(nonzero,fits)
  branch success profile(s1,o1,w1,b1,count) reject(b1,result)
block reject(b2:buffer,result2:u32)
  _ = owner.drop(b2)
  limit:u32 = const() {"value":4294967294}
  bad:u32 = const() {"value":4294967295}
  exceeded:bool = compare.eq(result2,limit)
  fail:u32 = select(exceeded,limit,bad)
  ret(fail)
block profile(s3:readbuf,o3:mutbuf,w3:mutbuf,b3:buffer,len3:usize)
  info:readbuf = borrow.read(b3)
  allowed:bool = call(s3,info) {"function":"profile_ok"}
  _ = loan.end(info)
  branch allowed own(o3,w3,len3,b3) release(b3)
block own(o4:mutbuf,w4:mutbuf,len4:usize,b4:buffer)
  _ = owner.drop(b4)
  exact:buffer,ready:bool = buffer.try_new(len4)
  branch ready run(o4,w4,len4,exact) release(exact)
block run(o5:mutbuf,w5:mutbuf,len5:usize,b5:buffer)
  original:readbuf = borrow.read(o5)
  target:mutbuf = borrow.mut(b5)
  _ = buffer.copy(target,original,len5)
  _ = loan.end(target)
  _ = loan.end(original)
  source:readbuf = borrow.read(b5)
  status:u32 = call(source,o5,w5) {"function":"compile_core"}
  _ = loan.end(source)
  _ = owner.drop(b5)
  ret(status)
block release(empty:buffer)
  _ = owner.drop(empty)
  full:u32 = const() {"value":4294967294}
  ret(full)
end
fn profile_ok(s:readbuf,c:readbuf) -> (bool) effects(read,trap) entry(begin)
block begin(s:readbuf,c:readbuf)
  length:usize = buffer.len(s)
  zero:usize = const() {"value":0}
  nonempty:bool = compare.gt(length,zero)
  branch nonempty test(s,c,length) invalid(nonempty)
block invalid(denied:bool)
  ret(denied)
block test(s1:readbuf,c1:readbuf,len1:usize)
  mode_at:usize = const() {"value":16}
  schema_at:usize = const() {"value":128}
  functions_at:usize = const() {"value":24}
  blocks_at:usize = const() {"value":32}
  ops_at:usize = const() {"value":40}
  rows_at:usize = const() {"value":112}
  version:u64 = buffer.load.u64.le(c1,mode_at)
  schema:u64 = buffer.load.u64.le(c1,schema_at)
  functions:u64 = buffer.load.u64.le(c1,functions_at)
  blocks:u64 = buffer.load.u64.le(c1,blocks_at)
  ops:u64 = buffer.load.u64.le(c1,ops_at)
  rows:u64 = buffer.load.u64.le(c1,rows_at)
  one:u64 = const() {"value":1}
  nine:u64 = const() {"value":57}
  v1:bool = compare.eq(version,one)
  v9:bool = compare.eq(schema,nine)
  extended:bool = bool.and(v1,v9)
  input_max:usize = const() {"value":1048576}
  function_max:u64 = const() {"value":256}
  block_max:u64 = const() {"value":4096}
  op_max:u64 = const() {"value":16384}
  input_ok:bool = compare.le(len1,input_max)
  functions_ok:bool = compare.le(functions,function_max)
  blocks_ok:bool = compare.le(blocks,block_max)
  ops_ok:bool = compare.le(ops,op_max)
  size:u64 = int.cast(len1) {"mode":"wrap"}
  index:u64 = int.sub.wrap(size,one)
  at:usize = int.cast(index) {"mode":"wrap"}
  last:u8 = buffer.load(s1,at)
  lf:u8 = const() {"value":10}
  empty_last:bool = compare.eq(last,lf)
  next_row:u64 = int.add.wrap(rows,one)
  line_count:u64 = select(empty_last,next_row,rows)
  rows_ok:bool = compare.le(line_count,op_max)
  shape:bool = bool.and(functions_ok,blocks_ok)
  code:bool = bool.and(shape,ops_ok)
  text:bool = bool.and(input_ok,rows_ok)
  standard:bool = bool.and(code,text)
  allowed:bool = bool.or(extended,standard)
  ret(allowed)
end
