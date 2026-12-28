hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  bytes:usize = buffer.len(src)
  closed_size:usize = const() {"value":332554}
  rebuild_size:usize = const() {"value":29517}
  is_closed:bool = compare.eq(bytes,closed_size)
  is_rebuild:bool = compare.eq(bytes,rebuild_size)
  known:bool = bool.or(is_closed,is_rebuild)
  branch known bounds(src,dst,tmp,is_closed) reject()
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
block full()
  no_space:u32 = const() {"value":4294967294}
  ret(no_space)
block bounds(source:readbuf,out:mutbuf,scratch:mutbuf,use_closed:bool)
  a:usize = const() {"value":332012}
  b:usize = const() {"value":28991}
  need:usize = select(use_closed,a,b)
  capacity:usize = buffer.len(out)
  fits:bool = compare.ge(capacity,need)
  room:usize = buffer.len(scratch)
  minimum:usize = const() {"value":1088}
  space:bool = compare.ge(room,minimum)
  enough:bool = bool.and(fits,space)
  branch enough check(source,out,scratch,use_closed) full()
block check(input:readbuf,words:mutbuf,state:mutbuf,is_first:bool)
  size:u32 = call(input,words,state) {"function":"f1"}
  expected:u32 = const() {"value":32}
  hashed:bool = compare.eq(size,expected)
  branch hashed dispatch(input,words,is_first) reject()
block dispatch(raw:readbuf,buf:mutbuf,first:bool)
  branch first parser(raw,buf) framer(raw,buf)
block parser(p:readbuf,ph:mutbuf)
  p0:u64 = const() {"value":16629684171279097300}
  p1:u64 = const() {"value":14078529869403680055}
  p2:u64 = const() {"value":12801860569180946440}
  p3:u64 = const() {"value":16079456172833008549}
  pr:u64 = call(ph,p0,p1,p2,p3) {"function":"f6"}
  yes:u64 = const() {"value":1}
  matched:bool = compare.eq(pr,yes)
  branch matched copy_parser(p,ph) reject()
block copy_parser(elf:readbuf,flat:mutbuf)
  begin:usize = const() {"value":0}
  prefix:usize = const() {"value":542}
  count:usize = const() {"value":332012}
  _ = buffer.copy_range(flat,elf,begin,prefix,count)
  copied:u32 = const() {"value":332012}
  ret(copied)
block framer(q:readbuf,qh:mutbuf)
  q0:u64 = const() {"value":16332230440534194500}
  q1:u64 = const() {"value":14866865464957374694}
  q2:u64 = const() {"value":18377653517411682258}
  q3:u64 = const() {"value":7704480742391790501}
  qr:u64 = call(qh,q0,q1,q2,q3) {"function":"f6"}
  right:u64 = const() {"value":1}
  approved:bool = compare.eq(qr,right)
  branch approved copy_framer(q,qh) reject()
block copy_framer(executable:readbuf,frame:mutbuf)
  magic:u64 = const() {"value":3544386053794253128}
  length:u64 = const() {"value":28975}
  at0:usize = const() {"value":0}
  at8:usize = const() {"value":8}
  at16:usize = const() {"value":16}
  at542:usize = const() {"value":542}
  n:usize = const() {"value":28975}
  _ = buffer.store.u64.le(frame,at0,magic)
  _ = buffer.store.u64.le(frame,at8,length)
  _ = buffer.copy_range(frame,executable,at16,at542,n)
  total:u32 = const() {"value":28991}
  ret(total)
end
