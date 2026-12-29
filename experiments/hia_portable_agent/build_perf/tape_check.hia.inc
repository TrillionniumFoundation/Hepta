fn agent_compare_tape(s:readbuf,d:mutbuf,c:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,d:mutbuf,c:mutbuf)
  written:u32 = call(s,d,c) {"function":"agent_resume"}
  n:usize = int.cast(written) {"mode":"wrap"}
  cap:usize = buffer.len(d)
  accepted:bool = compare.le(n,cap)
  branch accepted snapshot(s,d,c,n,written) fail()
block snapshot(src:readbuf,data:mutbuf,work:mutbuf,len:usize,expected:u32)
  owner:buffer,ok:bool = buffer.try_new(len)
  branch ok first(src,data,work,len,expected,owner) drop(owner)
block first(input:readbuf,table:mutbuf,scratch:mutbuf,count:usize,code:u32,box:buffer)
  old:readbuf = borrow.read(table)
  retain:mutbuf = borrow.mut(box)
  _ = buffer.copy(retain,old,count)
  _ = loan.end(retain)
  _ = loan.end(old)
  mode_at:usize = const() {"value":40}
  nodes_at:usize = const() {"value":48}
  depth_at:usize = const() {"value":56}
  flat:u64 = const() {"value":0}
  nodes:u64 = const() {"value":1048576}
  depth:u64 = const() {"value":64}
  _ = buffer.store.u64.le(table,mode_at,flat)
  _ = buffer.store.u64.le(table,nodes_at,nodes)
  _ = buffer.store.u64.le(table,depth_at,depth)
  second:u32 = call(input,table,scratch) {"function":"qmodulef0_f7"}
  same:bool = compare.eq(second,code)
  branch same compare(table,box,code,second) drop(box)
block compare(target:mutbuf,saved:buffer,a:u32,b:u32)
  ref:readbuf = borrow.read(saved)
  subsequent:bool = const() {"value":false}
  result:u32 = call(ref,target,subsequent,a,b) {"function":"agent_verify"}
  _ = loan.end(ref)
  _ = owner.drop(saved)
  ret(result)
block drop(owned:buffer)
  _ = owner.drop(owned)
  jump fail()
block fail()
  denied:u32 = const() {"value":4294967293}
  ret(denied)
end
