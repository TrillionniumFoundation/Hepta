hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  sz:usize = buffer.len(src)
  short:usize = const() {"value":99999}
  ok:bool = compare.le(sz,short)
  branch ok transform(src,dst,tmp) tool(src,dst,tmp,sz)
block transform(text:readbuf,buffer:mutbuf,workspace:mutbuf)
  product:u32 = call(text,buffer,workspace) {"function":"f75"}
  ret(product)
