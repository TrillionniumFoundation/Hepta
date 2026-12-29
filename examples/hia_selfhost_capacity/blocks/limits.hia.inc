fn allow_extra(w:mutbuf,i:u64,t:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,i:u64,t:u64)
  last:u64 = const() {"value":18}
  inrange:bool = compare.lt(i,last)
  word:u64 = const() {"value":1}
  flag:u64 = const() {"value":5}
  integer:bool = compare.eq(t,word)
  boolean:bool = compare.eq(t,flag)
  scalar:bool = bool.or(integer,boolean)
  fits:bool = bool.and(inrange,scalar)
  schema:u64 = const() {"value":1048568}
  revision:u64 = call(w,schema) {"function":"f37"}
  v9:u64 = const() {"value":9}
  current:bool = compare.eq(revision,v9)
  abi:u64 = const() {"value":1032}
  tag:u64 = call(w,abi) {"function":"f37"}
  zero:u64 = const() {"value":0}
  untagged:bool = compare.eq(tag,zero)
  profile:bool = bool.and(current,untagged)
  ok:bool = bool.and(profile,fits)
  ret(ok)
end
fn parameter_limit(w:mutbuf,signature:u64,i:u64,t:u64,record:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,signature:u64,i:u64,t:u64,record:u64)
  old:u64 = const() {"value":16}
  extra:bool = compare.ge(i,old)
  branch extra check(w,signature,i,t,record) normal()
block normal()
  valid:bool = const() {"value":false}
  ret(valid)
block check(data:mutbuf,mode:u64,index:u64,kind:u64,fnbase:u64)
  zero:u64 = const() {"value":0}
  blockmode:bool = compare.eq(mode,zero)
  current:u64 = const() {"value":96}
  ordinal:u64 = call(data,current) {"function":"f39"}
  offset:u64 = const() {"value":264}
  field:u64 = int.add.wrap(fnbase,offset)
  entryid:u64 = call(data,field) {"function":"f37"}
  internal:bool = compare.ne(ordinal,entryid)
  allowed:bool = call(data,index,kind) {"function":"allow_extra"}
  slot:bool = bool.and(blockmode,internal)
  fits:bool = bool.and(slot,allowed)
  reject:bool = bool.not(fits)
  ret(reject)
end
fn argument_limit(w:mutbuf,mode:u64,i:u64,t:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,mode:u64,i:u64,t:u64)
  old:u64 = const() {"value":16}
  extra:bool = compare.ge(i,old)
  branch extra check(w,mode,i,t) normal()
block normal()
  valid:bool = const() {"value":false}
  ret(valid)
block check(data:mutbuf,selector:u64,index:u64,kind:u64)
  one:u64 = const() {"value":1}
  edge:bool = compare.eq(selector,one)
  allowed:bool = call(data,index,kind) {"function":"allow_extra"}
  fits:bool = bool.and(edge,allowed)
  reject:bool = bool.not(fits)
  ret(reject)
end
fn graph_count(n:u64) -> (u64) effects(read,write,trap) entry(start)
block start(n:u64)
  limit:u64 = const() {"value":16}
  wide:bool = compare.gt(n,limit)
  count:u64 = select(wide,limit,n)
  ret(count)
end
fn slot_address(base:u64,i:u64) -> (u64) effects(read,write,trap) entry(start)
block start(base:u64,i:u64)
  sixteen:u64 = const() {"value":16}
  offset:u64 = int.mul.wrap(i,sixteen)
  extra:bool = compare.ge(i,sixteen)
  branch extra tail(base,offset) ordinary(base,offset)
block ordinary(record:u64,inrow:u64)
  first:u64 = const() {"value":32}
  data:u64 = int.add.wrap(record,first)
  address:u64 = int.add.wrap(data,inrow)
  ret(address)
block tail(row:u64,full:u64)
  blocks:u64 = const() {"value":1048576}
  stride:u64 = const() {"value":320}
  delta:u64 = int.sub.wrap(row,blocks)
  number:u64 = int.div.checked(delta,stride)
  startaddr:u64 = const() {"value":65536}
  width:u64 = const() {"value":32}
  distance:u64 = int.mul.wrap(number,width)
  extra_start:u64 = int.add.wrap(startaddr,distance)
  old:u64 = const() {"value":256}
  within:u64 = int.sub.wrap(full,old)
  location:u64 = int.add.wrap(extra_start,within)
  ret(location)
end
