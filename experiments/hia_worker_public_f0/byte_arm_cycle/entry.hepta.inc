hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(file:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(file:readbuf,dst:mutbuf,tmp:mutbuf)
  sz:usize = buffer.len(file)
  limit:usize = const() {"value":374322}
  ok:bool = compare.le(sz,limit)
  branch ok transform(file,dst,tmp) tool(file,dst,tmp,sz)
block transform(text:readbuf,buffer:mutbuf,workspace:mutbuf)
  made:u32 = call(text,buffer,workspace) {"function":"f75"}
  ret(made)
block tool(unit:readbuf,out:mutbuf,work:mutbuf,len:usize)
  own:usize = const() {"value":377087}
  okown:bool = compare.eq(len,own)
  size0:usize = const() {"value":382713}
  oksize0:bool = compare.eq(len,size0)
  size1:usize = const() {"value":168597}
  oksize1:bool = compare.eq(len,size1)
  size2:usize = const() {"value":472565}
  oksize2:bool = compare.eq(len,size2)
  first:bool = bool.or(oksize0,oksize1)
  second:bool = bool.or(oksize2,okown)
  allowed:bool = bool.or(first,second)
  branch allowed check(unit,out,work,okown) refuse()
block refuse()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
block check(raw:readbuf,res:mutbuf,state:mutbuf,self:bool)
  length:u32 = call(raw,res,state) {"function":"f67"}
  expected:u32 = const() {"value":32}
  valid:bool = compare.eq(length,expected)
  branch valid choose(raw,res,state,self) refuse()
block choose(bytes:readbuf,words:mutbuf,scratch:mutbuf,ownrow:bool)
  branch ownrow verify(bytes,words,scratch) other(bytes,words,scratch)
block verify(source:readbuf,stamp:mutbuf,arena:mutbuf)
  p0:u64 = const() {"value":12672725566}
  p1:u64 = const() {"value":10968530651}
  p2:u64 = const() {"value":12227547661}
  p3:u64 = const() {"value":11636342028}
  p4:u64 = const() {"value":13541770021}
  p5:u64 = const() {"value":13243179626}
  p6:u64 = const() {"value":10255762760}
  p7:u64 = const() {"value":13908884580}
