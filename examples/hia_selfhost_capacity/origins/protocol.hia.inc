1885 1916 30
four:u64 = const() {"value":4}2003 2028 24
compare.le(profile,four)10251 10270 19
compare.ge(v,three)47942 47964 28
"function":"qorigin_receive"51371 51392 25
"function":"qorigin_send"53402 53436 286
  ordinary:bool = bool.or(pair,other)
  four:u64 = const() {"value":4}
  fifty:u64 = const() {"value":50}
  origin_request:bool = compare.eq(k,four)
  origin_phase:bool = compare.eq(h,fifty)
  origins:bool = bool.and(origin_request,origin_phase)
  known:bool = bool.or(ordinary,origins)54194 54230 278
  four:u64 = const() {"value":4}
  origins:bool = compare.eq(k,four)
  new_profile:bool = compare.eq(profile,four)
  ordinary:bool = bool.not(origins)
  enabled:bool = bool.or(ordinary,new_profile)
  previous:bool = bool.or(done,task)
  variable:bool = bool.or(previous,origins)54357 54394 94
  legacy_fields:u64 = select(task,three,two)
  normal:u64 = select(origins,four,legacy_fields)55620 55654 73
  ready:bool = bool.and(range,header)
  ok:bool = bool.and(ready,enabled)79616 79648 64
  four:u64 = const() {"value":4}
  b7:bool = compare.le(a6,four)82391 82888 151
  tail:usize = call(out,begin,stop) {"function":"qseal"}
  extent:usize = call(src,out,index,tail,begin) {"function":"qorigin_registry"}
  ret(extent)
91301 91386 269
  word1:usize = const() {"value":8}
  field1:usize = int.add.checked(i1,word1)
  body1:usize = int.add.checked(field1,word1)
  length1:u64 = buffer.load.u64.le(b1,field1)
  bytes1:usize = int.cast(length1) {"mode":"wrap"}
  origins:usize = int.add.checked(body1,bytes1)