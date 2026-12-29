fn param_type_at(base:u64,i:u64) -> (u64) effects(read,write,trap) entry(start)
block start(base:u64,i:u64)
  width:u64 = const() {"value":8}
  sixteen:u64 = const() {"value":16}
  first:bool = compare.lt(i,sixteen)
  branch first inline(base,i,width) overflow(base,i,width,sixteen)
block inline(row:u64,index:u64,step:u64)
  at:u64 = const() {"value":48}
  start_at:u64 = int.add.checked(row,at)
  distance:u64 = int.mul.checked(index,step)
  slot:u64 = int.add.checked(start_at,distance)
  ret(slot)
block overflow(record:u64,n:u64,size:u64,skip:u64)
  first_row:u64 = const() {"value":4096}
  stride:u64 = const() {"value":320}
  distance_to_row:u64 = int.sub.checked(record,first_row)
  ordinal:u64 = int.div.checked(distance_to_row,stride)
  slots:u64 = const() {"value":9}
  start_slot:u64 = int.mul.checked(ordinal,slots)
  extra:u64 = int.sub.checked(n,skip)
  number:u64 = int.add.checked(start_slot,extra)
  offset:u64 = int.mul.checked(number,size)
  table:u64 = const() {"value":507904}
  address:u64 = int.add.checked(table,offset)
  ret(address)
end
fn extra_param(w:mutbuf,index:u64,t:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,index:u64,t:u64)
  limit:u64 = const() {"value":25}
  six:u64 = const() {"value":6}
  one:u64 = const() {"value":1}
  mode:u64 = call(w) {"function":"tuple_limit"}
  ordinary:bool = compare.eq(mode,six)
  fits:bool = compare.lt(index,limit)
  kind:u64 = call(t) {"function":"f98"}
  scalar:bool = compare.eq(kind,one)
  suitable:bool = bool.and(scalar,fits)
  permit:bool = bool.and(ordinary,suitable)
  ret(permit)
end
