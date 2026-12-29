hia-asm.v1 hepta.hia.program.v8 selfhost_exec
fn render(src:readbuf,dst:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,work:mutbuf)
  cap:usize = const() {"value":1048576}
  limit:usize = const() {"value":196608}
  n:usize = buffer.len(src)
  m:usize = buffer.len(dst)
  s:usize = buffer.len(work)
  input_ok:bool = compare.le(n,limit)
  output_ok:bool = compare.eq(m,cap)
  work_ok:bool = compare.ge(s,cap)
  buffers:bool = bool.and(output_ok,work_ok)
  ready:bool = bool.and(input_ok,buffers)
  branch ready run(src,dst,work) reject()
block run(text:readbuf,output:mutbuf,arena:mutbuf)
  mode:u64 = const() {"value":40}
  nodes_at:u64 = const() {"value":48}
  depth_at:u64 = const() {"value":56}
  flat:u64 = const() {"value":0}
  nodes:u64 = const() {"value":14336}
  depth:u64 = const() {"value":128}
  set_mode:u64 = call(arena,mode,flat) {"function":"f39"}
  set_nodes_at:u64 = call(arena,nodes_at,nodes) {"function":"f39"}
  set_depth_at:u64 = call(arena,depth_at,depth) {"function":"f39"}
  status:u32 = call(text,output,arena) {"function":"f0"}
  bytes:usize = int.cast(status) {"mode":"wrap"}
  ceiling:usize = buffer.len(output)
  fits:bool = compare.le(bytes,ceiling)
  zero:usize = const() {"value":0}
  present:bool = compare.gt(bytes,zero)
  success:bool = bool.and(fits,present)
  branch success done(status) reject()
block done(length:u32)
  ret(length)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
