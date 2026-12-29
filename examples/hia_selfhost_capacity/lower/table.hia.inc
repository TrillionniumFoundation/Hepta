2177 2217 40
  bound:u64 = const() {"value":2131025}
613016 613031 1563
  name8:u64 = const() {"value":12391}
  name_ok8:bool = compare.eq(name,name8)
  effects8:u64 = const() {"value":14}
  effects_ok8:bool = compare.eq(effects,effects8)
  previous8:u64 = const() {"value":1296467}
  previous_ok8:bool = compare.eq(previous,previous8)
  size8:u64 = const() {"value":295103}
  size_ok8:bool = compare.eq(size,size8)
  role8:bool = bool.and(name_ok8,effects_ok8)
  span8:bool = bool.and(previous_ok8,size_ok8)
  valid8:bool = bool.and(role8,span8)
  ok8:bool = bool.or(ok7,valid8)
  name9:u64 = const() {"value":12394}
  name_ok9:bool = compare.eq(name,name9)
  effects9:u64 = const() {"value":14}
  effects_ok9:bool = compare.eq(effects,effects9)
  previous9:u64 = const() {"value":1591570}
  previous_ok9:bool = compare.eq(previous,previous9)
  size9:u64 = const() {"value":257308}
  size_ok9:bool = compare.eq(size,size9)
  role9:bool = bool.and(name_ok9,effects_ok9)
  span9:bool = bool.and(previous_ok9,size_ok9)
  valid9:bool = bool.and(role9,span9)
  ok9:bool = bool.or(ok8,valid9)
  name10:u64 = const() {"value":12395}
  name_ok10:bool = compare.eq(name,name10)
  effects10:u64 = const() {"value":14}
  effects_ok10:bool = compare.eq(effects,effects10)
  previous10:u64 = const() {"value":1848878}
  previous_ok10:bool = compare.eq(previous,previous10)
  size10:u64 = const() {"value":282147}
  size_ok10:bool = compare.eq(size,size10)
  role10:bool = bool.and(name_ok10,effects_ok10)
  span10:bool = bool.and(previous_ok10,size_ok10)
  valid10:bool = bool.and(role10,span10)
  ok10:bool = bool.or(ok9,valid10)
  ret(ok10)
end
