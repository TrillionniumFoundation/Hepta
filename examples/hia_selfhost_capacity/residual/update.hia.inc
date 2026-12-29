fn through(parameters:readbuf,data:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(parameters:readbuf,data:mutbuf,work:mutbuf)
  index:usize = call(parameters) {"function":"decode"}
  eight:usize = const() {"value":8}
  nine:usize = const() {"value":9}
  delta:u8 = buffer.load(parameters,eight)
  flag:u8 = buffer.load(parameters,nine)
  one:u8 = const() {"value":1}
  typed:bool = compare.le(flag,one)
  active:bool = compare.eq(flag,one)
  branch typed apply(data,index,delta,active) invalid()
block apply(target:mutbuf,at:usize,d:u8,go:bool)
  code:u32 = call(target,at,d,go) {"function":"update_byte"}
  ret(code)
block invalid()
  error:u32 = const() {"value":4294967295}
  ret(error)
end
