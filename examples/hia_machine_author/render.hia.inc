hia-asm.v1 hepta.hia.program.v8 selfhost_exec
fn render(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(s:readbuf,o:mutbuf,w:mutbuf)
  at_nodes:u64 = const() {"value":48}
  nodes:u64 = const() {"value":16000}
  at_depth:u64 = const() {"value":56}
  depth:u64 = const() {"value":32}
  a:u64 = call(w,at_nodes,nodes) {"function":"f39"}
  b:u64 = call(w,at_depth,depth) {"function":"f39"}
  n:u32 = call(s,o,w) {"function":"f0"}
  ret(n)
end
