77238 77273 52
  v959:u64 = call(v792) {"function":"result_stack"}
297330 297362 49
  v65:u64 = call(v56) {"function":"tuple_limit"}
298048 298082 51
  v84:u64 = call(v74) {"function":"result_prefix"}
298232 298266 70
  width:u64 = const() {"value":8}
  v89:u64 = int.add.wrap(v84,width)
299783 299817 51
  v29:u64 = call(v22) {"function":"result_prefix"}
299963 299997 70
  width:u64 = const() {"value":8}
  v34:u64 = int.add.wrap(v29,width)
350812 350844 49
  v51:u64 = call(v40) {"function":"tuple_limit"}
357202 357237 35
  v149:u64 = const() {"value":272}
357614 357649 36
  v163:u64 = const() {"value":1160}
358125 358160 53
  v186:u64 = call(v176) {"function":"result_prefix"}
361254 361289 36
  v357:u64 = const() {"value":1160}
363956 363990 51
  v97:u64 = call(v86) {"function":"result_prefix"}
364139 364174 71
  width:u64 = const() {"value":8}
  v102:u64 = int.add.wrap(v97,width)
367656 367691 52
  v289:u64 = call(v269) {"function":"result_stack"}
368405 368440 52
  v320:u64 = call(v300) {"function":"result_stack"}
387556 387591 35
  v287:u64 = const() {"value":272}
393229 393263 34
  v22:u64 = const() {"value":272}
575799 575838 85
  origins_at:u64 = const() {"value":272}
  from0:u64 = int.add.wrap(base,origins_at)
577653 577688 731
  release:bool = bool.and(profile,fits)
  selected:u64 = call(w) {"function":"tuple_limit"}
  enabled:bool = compare.eq(selected,flag)
  six:u64 = const() {"value":6}
  legacy:bool = compare.eq(revision,six)
  earlier:bool = bool.and(enabled,legacy)
  mode:bool = bool.and(earlier,untagged)
  low:u64 = const() {"value":2}
  extra:u64 = const() {"value":13}
  limit:u64 = const() {"value":25}
  tail:bool = compare.lt(i,limit)
  start_type:bool = compare.ge(t,low)
  end_type:bool = compare.le(t,flag)
  small:bool = bool.and(start_type,end_type)
  signed:bool = compare.eq(t,extra)
  pure:bool = bool.or(small,signed)
  valid:bool = bool.and(tail,pure)
  admitted:bool = bool.and(mode,valid)
  ok:bool = bool.or(release,admitted)
580143 580222 80
  width:u64 = const() {"value":144}
  distance:u64 = int.mul.wrap(number,width)
