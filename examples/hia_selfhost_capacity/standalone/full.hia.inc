fn full_profile(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  length:usize = buffer.len(w)
  required:usize = const() {"value":16777216}
  room:bool = compare.ge(length,required)
  branch room full(s,o,w) limit()
block full(source:readbuf,target:mutbuf,work:mutbuf)
  profile:usize = const() {"value":15728640}
  large:u64 = const() {"value":0}
  _ = buffer.store.u64.le(work,profile,large)
  status:u32 = call(source,target,work) {"function":"dispatch"}
  ret(status)
block limit()
  budget:u32 = const() {"value":4294967294}
  ret(budget)
end
