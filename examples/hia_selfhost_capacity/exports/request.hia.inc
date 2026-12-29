fn has_selection(s:readbuf) -> (bool) effects(read,write,trap) entry(start)
block start(s:readbuf)
  n:usize = buffer.len(s)
  width:usize = const() {"value":8}
  enough:bool = compare.ge(n,width)
  branch enough inspect(s) absent()
block inspect(data:readbuf)
  zero:usize = const() {"value":0}
  marker:u64 = const() {"value":2914801418683578469}
  first:u64 = buffer.load.u64.le(data,zero)
  selected:bool = compare.eq(first,marker)
  ret(selected)
block absent()
  missing:bool = const() {"value":false}
  ret(missing)
end
fn module_start(s:readbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf)
  selected:bool = call(s) {"function":"has_selection"}
  n:usize = buffer.len(s)
  zero:usize = const() {"value":0}
  first:usize = const() {"value":8}
  branch selected scan(s,n,first) finish(zero)
block scan(data:readbuf,size:usize,i:usize)
  more:bool = compare.lt(i,size)
  branch more byte(data,size,i) finish(i)
block byte(src:readbuf,count:usize,at:usize)
  ch:u8 = buffer.load(src,at)
  lf:u8 = const() {"value":10}
  found:bool = compare.eq(ch,lf)
  one:usize = const() {"value":1}
  next:usize = int.add.wrap(at,one)
  branch found finish(next) scan(src,count,next)
block finish(pos:usize)
  result:u64 = int.cast(pos) {"mode":"wrap"}
  ret(result)
end
fn begin_header(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  token:u64 = call(s,w) {"function":"f30"}
  selected:bool = call(s) {"function":"has_selection"}
  branch selected read(s,w) normal(token)
block normal(first:u64)
  ret(first)
block read(source:readbuf,state:mutbuf)
  exports:u64 = call(source,state) {"function":"f120"}
  ret(exports)
end
fn end_header(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  selected:bool = call(s) {"function":"has_selection"}
  branch selected verify(w) normal(s,w)
block normal(source:readbuf,state:mutbuf)
  exports:u64 = call(source,state) {"function":"f120"}
  ret(exports)
block verify(data:mutbuf)
  mark:u64 = const() {"value":640}
  mode:u64 = const() {"value":232}
  token:u64 = const() {"value":8}
  active:u64 = call(data,mark) {"function":"f37"}
  target:u64 = call(data,mode) {"function":"f39"}
  next:u64 = call(data,token) {"function":"f39"}
  enabled:u64 = const() {"value":1}
  declaration:u64 = const() {"value":397}
  present:bool = compare.eq(active,enabled)
  elf:bool = compare.eq(target,enabled)
  single:bool = compare.ne(next,declaration)
  allowed:bool = bool.and(present,elf)
  permitted:bool = bool.and(allowed,single)
  branch permitted success() fail(data)
block success()
  ok:u64 = const() {"value":0}
  ret(ok)
block fail(errors:mutbuf)
  reason:u64 = const() {"value":68}
  rejected:u64 = call(errors,reason) {"function":"f35"}
  ret(rejected)
end
