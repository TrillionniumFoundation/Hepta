hia-asm.v1 hepta.hia.program.v8 selfhost_exec
fn packet(src:readbuf,dst:mutbuf,stage:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,stage:mutbuf)
  length:usize = buffer.len(src)
  limit:usize = const() {"value":49920}
  fits:bool = compare.le(length,limit)
  branch fits reserve(src,dst) reject()
block reserve(raw:readbuf,output:mutbuf)
  size:usize = const() {"value":2097152}
  owner:buffer,allocated:bool = buffer.try_new(size)
  branch allocated encode(raw,output,owner) drop(owner)
block drop(empty:buffer)
  _ = owner.drop(empty)
  jump reject()
block encode(data:readbuf,target:mutbuf,storage:buffer)
  state:mutbuf = borrow.mut(storage)
  result:u32 = call(data,target,state) {"function":"wrapped"}
  _ = loan.end(state)
  _ = owner.drop(storage)
  ret(result)
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn wrapped(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  a:u64 = const() {"value":0}
  b:u64 = const() {"value":8}
  c:u64 = const() {"value":16}
  d:u64 = const() {"value":24}
  e:u64 = const() {"value":32}
  f:u64 = const() {"value":40}
  g:u64 = const() {"value":48}
  h:u64 = const() {"value":56}
  request:u64 = const() {"value":3544422286322911560}
  reply:u64 = const() {"value":3544421186811283784}
  digits:u64 = const() {"value":4300}
  one:u64 = const() {"value":1}
  first:u64 = call(w,a,request) {"function":"f21"}
  second:u64 = call(w,b,digits) {"function":"f21"}
  third:u64 = call(w,c,one) {"function":"f21"}
  fourth:u64 = call(w,d,a) {"function":"f21"}
  fifth:u64 = call(w,e,a) {"function":"f21"}
  sixth:u64 = call(w,f,a) {"function":"f21"}
  seventh:u64 = call(w,g,a) {"function":"f21"}
  eighth:u64 = call(w,h,a) {"function":"f21"}
  result:u32 = call(s,o,w) {"function":"f0"}
  size:u64 = int.cast(result) {"mode":"wrap"}
  in_bytes:usize = buffer.len(s)
  out_bytes:usize = buffer.len(o)
  len:u64 = int.cast(in_bytes) {"mode":"wrap"}
  cap:u64 = int.cast(out_bytes) {"mode":"wrap"}
  enough:bool = compare.ge(size,c)
  fits:bool = compare.le(size,cap)
  valid_size:bool = bool.and(enough,fits)
  magic:u64 = call(w,a) {"function":"f20"}
  written:u64 = call(w,b) {"function":"f20"}
  bound:u64 = call(w,c) {"function":"f20"}
  mode:u64 = call(w,d) {"function":"f20"}
  legacy:u64 = call(w,e) {"function":"f20"}
  read:u64 = call(w,f) {"function":"f20"}
  nodes:u64 = call(w,g) {"function":"f20"}
  version:u64 = call(w,h) {"function":"f20"}
  maximum:u64 = const() {"value":262144}
  header:bool = compare.eq(magic,reply)
  output:bool = compare.eq(written,size)
  policy:bool = compare.eq(bound,digits)
  pair:bool = compare.eq(mode,one)
  current:bool = compare.eq(legacy,a)
  input:bool = compare.eq(read,len)
  present:bool = compare.ge(nodes,one)
  within:bool = compare.le(nodes,maximum)
  correct:bool = compare.eq(version,one)
  range:bool = bool.and(present,within)
  extent:bool = bool.and(valid_size,output)
  shape:bool = bool.and(header,correct)
  manifest:bool = bool.and(extent,shape)
  settings:bool = bool.and(policy,pair)
  data:bool = bool.and(current,input)
  identity:bool = bool.and(settings,data)
  accepted:bool = bool.and(manifest,identity)
  ok:bool = bool.and(accepted,range)
  branch ok done(result) reject()
block done(length:u32)
  ret(length)
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
