hia-asm.v2 hepta.hia.program.v9 selfhost_exec
fn pipeline(source:readbuf,output:mutbuf,scratch:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  in_len:usize = buffer.len(source)
  out_len:usize = buffer.len(output)
  work_len:usize = buffer.len(scratch)
  packet_len:usize = const 18
  min_cap:usize = const 16384
  valid:bool = compare.eq(in_len,packet_len)
  can_write:bool = compare.ge(out_len,min_cap)
  can_link:bool = compare.ge(work_len,min_cap)
  room:bool = bool.and(can_write,can_link)
  ready:bool = bool.and(valid,room)
  branch ready reserve(source,output,scratch,packet_len) reject()
block reserve(raw:readbuf,dest:mutbuf,temp:mutbuf,length:usize)
  packet:buffer,created:bool = buffer.try_new(length)
  branch created suggest(raw,dest,temp,packet) unavailable(packet)
block suggest(query:readbuf,dst:mutbuf,work:mutbuf,storage:buffer)
  response:mutbuf = borrow.mut(storage)
  result:u32 = call sel_recommend(query,response,work)
  _ = loan.end(response)
  expected:u32 = const 18
  accepted:bool = compare.eq(result,expected)
  branch accepted assemble(dst,work,storage) refused(storage)
block assemble(target:mutbuf,stage:mutbuf,choice:buffer)
  selected:readbuf = borrow.read(choice)
  status:u32 = call object_stage(selected,target,stage)
  _ = loan.end(selected)
  _ = owner.drop(choice)
  ret(status)
block refused(unused:buffer)
  _ = owner.drop(unused)
  jump reject()
block reject()
  bad:u32 = const 4294967295
  ret(bad)
block unavailable(empty:buffer)
  _ = owner.drop(empty)
  failure:u32 = const 4294967294
  ret(failure)
end
fn object_stage(packet:readbuf,dest:mutbuf,work:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(emit)
block emit(*)
  result:u32 = call emit_emit(packet,work,dest)
  size:usize = int.cast(result) {"mode":"wrap"}
  min_size:usize = const 656
  max_size:usize = const 1024
  large:bool = compare.ge(size,min_size)
  small:bool = compare.le(size,max_size)
  fits:bool = bool.and(large,small)
  branch fits reserve(packet,dest,work,size) reject()
block reserve(request:readbuf,output:mutbuf,scratch:mutbuf,length:usize)
  file:buffer,ok:bool = buffer.try_new(length)
  branch ok transfer(request,output,scratch,length,file) unavailable(file)
block transfer(choice:readbuf,target:mutbuf,temporary:mutbuf,bytes:usize,exact:buffer)
  zero:usize = const 0
  full:readbuf = borrow.read(temporary)
  first:mutbuf = borrow.mut(exact)
  _ = buffer.copy_range(first,full,zero,zero,bytes)
  _ = loan.end(first)
  _ = loan.end(full)
  source:readbuf = borrow.read(exact)
  status:u32 = call finish(choice,source,target,temporary)
  _ = loan.end(source)
  _ = owner.drop(exact)
  ret(status)
block reject()
  bad:u32 = const 4294967295
  ret(bad)
block unavailable(empty:buffer)
  _ = owner.drop(empty)
  failure:u32 = const 4294967294
  ret(failure)
end
fn finish(packet:readbuf,object:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(link)
block link(*)
  status:u32 = call link_link(object,work,output)
  n:usize = int.cast(status) {"mode":"wrap"}
  low:usize = const 4097
  high:usize = const 13536
  above:bool = compare.ge(n,low)
  below:bool = compare.le(n,high)
  valid:bool = bool.and(above,below)
  branch valid frame(packet,object,output,work,n) reject()
block frame(choice:readbuf,rel:readbuf,dest:mutbuf,temporary:mutbuf,image_bytes:usize)
  image:readbuf = borrow.read(temporary)
  object_bytes:usize = buffer.len(rel)
  start:usize = const 0
  h1:usize = const 8
  h2:usize = const 16
  packet_at:usize = const 24
  packet_bytes:usize = const 18
  object_at:usize = const 42
  image_at:usize = int.add.wrap(object_at,object_bytes)
  total:usize = int.add.wrap(image_at,image_bytes)
  magic:u64 = const 3553427307995679048
  object_size:u64 = int.cast(object_bytes) {"mode":"wrap"}
  image_size:u64 = int.cast(image_bytes) {"mode":"wrap"}
  _ = buffer.store.u64.le(dest,start,magic)
  _ = buffer.store.u64.le(dest,h1,object_size)
  _ = buffer.store.u64.le(dest,h2,image_size)
  _ = buffer.copy_range(dest,choice,packet_at,start,packet_bytes)
  _ = buffer.copy_range(dest,rel,object_at,start,object_bytes)
  _ = buffer.copy_range(dest,image,image_at,start,image_bytes)
  _ = loan.end(image)
  written:u32 = int.cast(total) {"mode":"wrap"}
  ret(written)
block reject()
  bad:u32 = const 4294967295
  ret(bad)
end
