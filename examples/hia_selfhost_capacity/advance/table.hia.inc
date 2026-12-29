2177 2369 82
  bound:u64 = const() {"value":1296467}
  complete:bool = compare.eq(extra,bound)
609105 609143 38
  name0:u64 = const() {"value":12390}
609363 609402 39
  size0:u64 = const() {"value":194710}
609574 609612 38
  name1:u64 = const() {"value":12387}
609741 609784 43
  previous1:u64 = const() {"value":194710}
609837 609876 39
  size1:u64 = const() {"value":149639}
610084 610122 38
  name2:u64 = const() {"value":12402}
610163 610201 38
  effects2:u64 = const() {"value":14}
610251 610289 43
  previous2:u64 = const() {"value":344349}
610342 610381 38
  size2:u64 = const() {"value":25483}
610586 610624 38
  name3:u64 = const() {"value":12404}
610665 610703 38
  effects3:u64 = const() {"value":14}
610753 610796 43
  previous3:u64 = const() {"value":369832}
610849 610888 39
  size3:u64 = const() {"value":493398}
611093 611108 2044
  name4:u64 = const() {"value":12385}
  name_ok4:bool = compare.eq(name,name4)
  effects4:u64 = const() {"value":14}
  effects_ok4:bool = compare.eq(effects,effects4)
  previous4:u64 = const() {"value":863230}
  previous_ok4:bool = compare.eq(previous,previous4)
  size4:u64 = const() {"value":218727}
  size_ok4:bool = compare.eq(size,size4)
  role4:bool = bool.and(name_ok4,effects_ok4)
  span4:bool = bool.and(previous_ok4,size_ok4)
  valid4:bool = bool.and(role4,span4)
  ok4:bool = bool.or(ok3,valid4)
  name5:u64 = const() {"value":12386}
  name_ok5:bool = compare.eq(name,name5)
  effects5:u64 = const() {"value":14}
  effects_ok5:bool = compare.eq(effects,effects5)
  previous5:u64 = const() {"value":1081957}
  previous_ok5:bool = compare.eq(previous,previous5)
  size5:u64 = const() {"value":163544}
  size_ok5:bool = compare.eq(size,size5)
  role5:bool = bool.and(name_ok5,effects_ok5)
  span5:bool = bool.and(previous_ok5,size_ok5)
  valid5:bool = bool.and(role5,span5)
  ok5:bool = bool.or(ok4,valid5)
  name6:u64 = const() {"value":12408}
  name_ok6:bool = compare.eq(name,name6)
  effects6:u64 = const() {"value":14}
  effects_ok6:bool = compare.eq(effects,effects6)
  previous6:u64 = const() {"value":1245501}
  previous_ok6:bool = compare.eq(previous,previous6)
  size6:u64 = const() {"value":25483}
  size_ok6:bool = compare.eq(size,size6)
  role6:bool = bool.and(name_ok6,effects_ok6)
  span6:bool = bool.and(previous_ok6,size_ok6)
  valid6:bool = bool.and(role6,span6)
  ok6:bool = bool.or(ok5,valid6)
  name7:u64 = const() {"value":12409}
  name_ok7:bool = compare.eq(name,name7)
  effects7:u64 = const() {"value":14}
  effects_ok7:bool = compare.eq(effects,effects7)
  previous7:u64 = const() {"value":1270984}
  previous_ok7:bool = compare.eq(previous,previous7)
  size7:u64 = const() {"value":25483}
  size_ok7:bool = compare.eq(size,size7)
  role7:bool = bool.and(name_ok7,effects_ok7)
  span7:bool = bool.and(previous_ok7,size_ok7)
  valid7:bool = bool.and(role7,span7)
  ok7:bool = bool.or(ok6,valid7)
  ret(ok7)
end
