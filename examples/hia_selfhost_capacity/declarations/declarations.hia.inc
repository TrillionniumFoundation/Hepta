7793 7809 44
(s:mutbuf,n:u32,session:mutbuf,initial:bool)7869 7885 44
(s:mutbuf,n:u32,session:mutbuf,initial:bool)8388 8423 80
  capacity:u64 = const() {"value":128}
  ok32:bool = compare.le(word32,capacity)8620 8655 84
  ok48:bool = call(session,initial,word32,word48) {"function":"qdeclaration_counts"}9459 9471 3135
  ret(same8)
end
fn qdeclaration_counts(state_0:mutbuf,initial_0:bool,cache_0:u64,steps_0:u64) -> (bool) effects(read,write,trap) entry(start)
block start(state_0:mutbuf,initial_0:bool,cache_0:u64,steps_0:u64)
  size_0:usize = buffer.len(state_0)
  literal1_0:usize = const() {"value":100663368}
  room_0:bool = compare.ge(size_0,literal1_0)
  ok_0:bool = bool.and(initial_0,room_0)
  branch ok_0 inspect(state_0,cache_0,steps_0) reject()
block inspect(w_1:mutbuf,cache_1:u64,steps_1:u64)
  literal2_1:usize = const() {"value":100663296}
  magic_1:u64 = buffer.load.u64.le(w_1,literal2_1)
  literal3_1:usize = const() {"value":100663304}
  error_1:u64 = buffer.load.u64.le(w_1,literal3_1)
  literal4_1:usize = const() {"value":100663312}
  total_1:u64 = buffer.load.u64.le(w_1,literal4_1)
  literal5_1:usize = const() {"value":100663320}
  cached_1:u64 = buffer.load.u64.le(w_1,literal5_1)
  literal6_1:usize = const() {"value":100663328}
  charged_1:u64 = buffer.load.u64.le(w_1,literal6_1)
  literal7_1:usize = const() {"value":100663336}
  partials_1:u64 = buffer.load.u64.le(w_1,literal7_1)
  literal8_1:usize = const() {"value":100663344}
  ready_1:u64 = buffer.load.u64.le(w_1,literal8_1)
  literal9_1:usize = const() {"value":100663360}
  enabled_1:u64 = buffer.load.u64.le(w_1,literal9_1)
  literal10_1:u64 = const() {"value":3544424549871339848}
  signature_1:bool = compare.eq(magic_1,literal10_1)
  literal11_1:u64 = const() {"value":0}
  clean_1:bool = compare.eq(error_1,literal11_1)
  literal12_1:u64 = const() {"value":1}
  done_1:bool = compare.eq(ready_1,literal12_1)
  known_1:bool = bool.and(signature_1,clean_1)
  active_1:bool = bool.and(known_1,done_1)
  literal13_1:u64 = const() {"value":128}
  within_1:bool = compare.le(cache_1,literal13_1)
  literal14_1:u64 = const() {"value":32768}
  budget_1:bool = compare.le(steps_1,literal14_1)
  counted_1:bool = compare.eq(cache_1,cached_1)
  same_1:bool = compare.eq(steps_1,charged_1)
  literal15_1:u64 = const() {"value":16}
  base_1:u64 = int.add.wrap(cache_1,literal15_1)
  complete_1:bool = compare.eq(total_1,base_1)
  cost_1:bool = bool.and(budget_1,same_1)
  bounds_1:bool = bool.and(within_1,counted_1)
  tracked_1:bool = bool.and(bounds_1,complete_1)
  matches_1:bool = bool.and(tracked_1,cost_1)
  valid_1:bool = bool.and(active_1,matches_1)
  zero_cache_1:bool = compare.eq(cache_1,literal11_1)
  zero_steps_1:bool = compare.eq(steps_1,literal11_1)
  absent_1:bool = compare.eq(partials_1,literal11_1)
  empty_1:bool = bool.and(zero_cache_1,zero_steps_1)
  basic_1:bool = bool.and(absent_1,empty_1)
  support_1:bool = compare.eq(enabled_1,literal12_1)
  present_1:bool = compare.gt(partials_1,literal11_1)
  paid_1:bool = compare.ge(steps_1,partials_1)
  charged_work_1:bool = bool.and(present_1,paid_1)
  partial_1:bool = bool.and(charged_work_1,support_1)
  eligible_1:bool = bool.or(basic_1,partial_1)
  schema_1:bool = compare.le(enabled_1,literal12_1)
  permitted_1:bool = bool.and(schema_1,eligible_1)
  accepted_1:bool = bool.and(valid_1,permitted_1)
  ret(accepted_1)
block reject()
  literal16_2:bool = const() {"value":false}
  ret(literal16_2)60678 60726 56
  defined:bool = call(d,n,s,first) {"function":"qtyped"}