fn tuple_limit(w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf)
  schema:u64 = const() {"value":1048568}
  mark:u64 = const() {"value":640}
  target:u64 = const() {"value":232}
  version:u64 = call(w,schema) {"function":"f37"}
  explicit:u64 = call(w,mark) {"function":"f37"}
  format:u64 = call(w,target) {"function":"f39"}
  six:u64 = const() {"value":6}
  seven:u64 = const() {"value":7}
  one:u64 = const() {"value":1}
  early:bool = compare.eq(version,six)
  later:bool = compare.eq(version,seven)
  admitted:bool = bool.or(early,later)
  selected:bool = compare.eq(explicit,one)
  elf:bool = compare.eq(format,one)
  restricted:bool = bool.and(selected,elf)
  expanded:bool = bool.and(admitted,restricted)
  ordinary:u64 = const() {"value":3}
  extended:u64 = const() {"value":5}
  limit:u64 = select(expanded,extended,ordinary)
  ret(limit)
end
fn result_prefix(index:u64) -> (u64) effects(read,write,trap) entry(start)
block start(index:u64)
  three:u64 = const() {"value":3}
  wide:bool = compare.ge(index,three)
  normal:u64 = const() {"value":296}
  extra:u64 = const() {"value":1072}
  prefix:u64 = select(wide,extra,normal)
  ret(prefix)
end
fn result_stack(w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf)
  slot:u64 = const() {"value":288}
  count:u64 = call(w,slot) {"function":"f37"}
  three:u64 = const() {"value":3}
  wide:bool = compare.gt(count,three)
  normal:u64 = const() {"value":512}
  extra:u64 = const() {"value":496}
  at:u64 = select(wide,extra,normal)
  ret(at)
end
