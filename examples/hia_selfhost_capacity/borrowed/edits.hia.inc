12922 12991 69
  v418:u64 = const() {"value":1}
  v419:bool = compare.ne(v417,v418)
132843 132902 118
  staged:u64 = call(v0,v1) {"function":"borrow_arguments"}
  v43:u64 = call(v0,v1,v39,v17,v18,v19) {"function":"f20"}
133557 133610 133
  selected_target:u64 = call(v58) {"function":"borrow_destination"}
  v63:u64 = call(v57,v58,v61,selected_target) {"function":"f21"}
133788 133822 97
  copied_word:u64 = call(v57,v58) {"function":"borrow_result"}
  v68:u64 = const() {"value":201}
445347 445627 892
  resolved:u64 = int.add.wrap(v115,v117)
  request_at:u64 = const() {"value":1200}
  kind:u64 = call(v104,request_at) {"function":"f37"}
  zero:u64 = const() {"value":0}
  borrowed:bool = compare.ne(kind,zero)
  branch borrowed typed(v104,resolved,kind) scalar(v103,v104,v105,resolved)
block typed(work:mutbuf,record:u64,profile:u64)
  valid:bool = call(work,record,profile) {"function":"borrow_signature"}
  invalid:bool = bool.not(valid)
  reason:u64 = const() {"value":68}
  status:u64 = call(invalid,work,reason) {"function":"f110"}
  ret(status)
block scalar(found_src:readbuf,found_mem:mutbuf,found_i:u64,v118:u64)
  v119:u64 = const() {"value":184}
  v120:u64 = int.add.wrap(v118,v119)
  v121:u64 = call(found_mem,v120) {"function":"f37"}
  v122:u64 = const() {"value":1}
  v123:bool = compare.gt(v121,v122)
  branch v123 b10(found_src,found_mem) b11(found_src,found_mem,found_i,v118)
581817 581860 230
  explicit:bool = compare.eq(first,marker)
  profile:u64 = call(data) {"function":"borrowed_mode"}
  absent_mode:u64 = const() {"value":0}
  bridge:bool = compare.ne(profile,absent_mode)
  selected:bool = bool.or(explicit,bridge)
582826 582869 98
  token:u64 = call(s,w) {"function":"f30"}
  prepared:u64 = call(s,w) {"function":"begin_borrow"}
584006 584093 126
  branch permitted success(data) fail(data)
block success(state2:mutbuf)
  ok:u64 = call(state2) {"function":"finish_borrow"}
