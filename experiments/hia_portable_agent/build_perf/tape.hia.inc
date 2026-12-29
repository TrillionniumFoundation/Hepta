fn agent_resume(s:readbuf,d:mutbuf,c:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(s:readbuf,d:mutbuf,c:mutbuf)
  dbytes:usize = buffer.len(d)
  cbytes:usize = buffer.len(c)
  size:usize = buffer.len(s)
  dcap:usize = const() {"value":67112960}
  ccap:usize = const() {"value":268435456}
  max:usize = const() {"value":8388608}
  correct:bool = compare.eq(dbytes,dcap)
  ordinary:bool = compare.eq(cbytes,ccap)
  fits:bool = compare.le(size,max)
  capacities:bool = bool.and(correct,ordinary)
  bounded:bool = bool.and(capacities,fits)
  branch bounded header(s,d,c,size) fallback(s,d,c)
block header(src:readbuf,tape:mutbuf,temp:mutbuf,len:usize)
  tag_at:usize = const() {"value":0}
  nodes_at:usize = const() {"value":8}
  mode_at:usize = const() {"value":40}
  limit_at:usize = const() {"value":48}
  depth_at:usize = const() {"value":56}
  tag:u64 = buffer.load.u64.le(tape,tag_at)
  nodes:u64 = buffer.load.u64.le(tape,nodes_at)
  mode:u64 = buffer.load.u64.le(tape,mode_at)
  count:u64 = buffer.load.u64.le(tape,limit_at)
  depth:u64 = buffer.load.u64.le(tape,depth_at)
  saved_count:u64 = buffer.load.u64.le(temp,limit_at)
  saved_depth:u64 = buffer.load.u64.le(temp,depth_at)
  magic:u64 = const() {"value":5208772604367785521}
  zero:u64 = const() {"value":0}
  cap:u64 = const() {"value":1048576}
  levels:u64 = const() {"value":64}
  seen:bool = compare.eq(tag,magic)
  some:bool = compare.gt(nodes,zero)
  within:bool = compare.le(nodes,cap)
  flat:bool = compare.eq(mode,zero)
  limit_ok:bool = compare.eq(count,cap)
  depth_ok:bool = compare.eq(depth,levels)
  same_limit:bool = compare.eq(saved_count,cap)
  same_depth:bool = compare.eq(saved_depth,levels)
  profile:bool = bool.and(seen,flat)
  inventory:bool = bool.and(some,within)
  limits:bool = bool.and(limit_ok,depth_ok)
  saved:bool = bool.and(same_limit,same_depth)
  layout:bool = bool.and(profile,inventory)
  budgets:bool = bool.and(limits,saved)
  valid:bool = bool.and(layout,budgets)
  branch valid spans(src,tape,temp,len,nodes) fallback(src,tape,temp)
block spans(input:readbuf,table:mutbuf,work:mutbuf,length:usize,n:u64)
  base_at:usize = const() {"value":16}
  end_at:usize = const() {"value":24}
  saved_at:usize = const() {"value":32}
  base:u64 = buffer.load.u64.le(table,base_at)
  endpos:u64 = buffer.load.u64.le(table,end_at)
  cursor:u64 = buffer.load.u64.le(table,saved_at)
  header_bytes:u64 = const() {"value":64}
  width:u64 = const() {"value":56}
  entries:u64 = int.mul.checked(width,n)
  expected:u64 = int.add.checked(header_bytes,entries)
  raw:u64 = int.cast(length) {"mode":"wrap"}
  end_limit:u64 = int.add.checked(expected,raw)
  start_ok:bool = compare.eq(base,expected)
  end_ok:bool = compare.eq(cursor,endpos)
  left:bool = compare.ge(endpos,expected)
  right:bool = compare.le(endpos,end_limit)
  exact:bool = bool.and(start_ok,end_ok)
  enclosed:bool = bool.and(left,right)
  good:bool = bool.and(exact,enclosed)
  branch good restore(table,raw,endpos) fallback(input,table,work)
block restore(data:mutbuf,bytes:u64,total:u64)
  at_length:usize = const() {"value":40}
  at_flag:usize = const() {"value":48}
  at_reserved:usize = const() {"value":56}
  present:u64 = const() {"value":1}
  empty:u64 = const() {"value":0}
  _ = buffer.store.u64.le(data,at_length,bytes)
  _ = buffer.store.u64.le(data,at_flag,present)
  _ = buffer.store.u64.le(data,at_reserved,empty)
  written:u32 = int.cast(total) {"mode":"wrap"}
  ret(written)
block fallback(original:readbuf,destination:mutbuf,workspace:mutbuf)
  status:u32 = call(original,destination,workspace) {"function":"qmodulef0_f7"}
  ret(status)
end
