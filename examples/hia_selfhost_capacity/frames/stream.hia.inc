142938 143222 96
  j:usize = call(o,i,r,n,s,f,a,b,q) {"function":"qfinish_function"}
  ok:bool = compare.gt(j,i)
215982 216017 251
  ordinary:u64 = const() {"value":65536}
  combined:u64 = const() {"value":131008}
  function_tag:u64 = const() {"value":3544406910205774152}
  function_stream:bool = compare.eq(magic,function_tag)
  max:u64 = select(function_stream,combined,ordinary)