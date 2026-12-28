hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  prefix:usize = const() {"value":8}
  limit:usize = const() {"value":1048576}
  max:usize = buffer.len(dst)
  ok:bool = compare.le(n,limit)
  room:bool = compare.ge(max,limit)
  full:bool = compare.ge(n,prefix)
  valid:bool = bool.and(ok,room)
  fits:bool = bool.and(valid,full)
  branch fits identify(src,dst,tmp,n) refuse()
block refuse()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
block identify(raw:readbuf,output:mutbuf,work:mutbuf,size:usize)
  start:usize = const() {"value":0}
  tag:u64 = buffer.load.u64.le(raw,start)
  asm:u64 = const() {"value":3345456959416527208}
  draft:u64 = const() {"value":8245937480770087272}
  ordinary:bool = compare.eq(asm,tag)
  branch ordinary pass(raw,output,size,start) check(raw,output,work,tag,draft)
block pass(text:readbuf,buf:mutbuf,count:usize,zero:usize)
  _ = buffer.copy_range(buf,text,zero,zero,count)
  written:u32 = int.cast(count) {"mode":"wrap"}
  ret(written)
block check(data:readbuf,decoded:mutbuf,arena:mutbuf,magic:u64,header:u64)
  author:bool = compare.eq(magic,header)
  branch author expand(data,decoded,arena) refuse()
block expand(document:readbuf,assembled:mutbuf,mem:mutbuf)
  made:u32 = call(document,assembled,mem) {"function":"f16"}
  ret(made)
end
