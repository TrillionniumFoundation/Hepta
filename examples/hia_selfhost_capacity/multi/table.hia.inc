2177 2217 40
  bound:u64 = const() {"value":2296541}
614563 614579 548
  name11:u64 = const() {"value":12410}
  name_ok11:bool = compare.eq(name,name11)
  effects11:u64 = const() {"value":14}
  effects_ok11:bool = compare.eq(effects,effects11)
  previous11:u64 = const() {"value":2131025}
  previous_ok11:bool = compare.eq(previous,previous11)
  size11:u64 = const() {"value":165516}
  size_ok11:bool = compare.eq(size,size11)
  role11:bool = bool.and(name_ok11,effects_ok11)
  span11:bool = bool.and(previous_ok11,size_ok11)
  valid11:bool = bool.and(role11,span11)
  ok11:bool = bool.or(ok10,valid11)
  ret(ok11)
end
