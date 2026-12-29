hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn author(src:readbuf,dst:mutbuf,stage:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,stage:mutbuf)
  n:usize = buffer.len(src)
  jump first(src,dst,n)
block first(x0:readbuf,y0:mutbuf,n0:usize)
  size0:usize = const() {"value":605203}
  body0:usize = const() {"value":603932}
  zero0:usize = const() {"value":0}
  ok0:bool = compare.eq(n0,size0)
  branch ok0 step(x0,y0,body0,n0,body0,zero0,zero0) second(x0,y0,n0)
block second(x1:readbuf,y1:mutbuf,n1:usize)
  size1:usize = const() {"value":17903}
  body1:usize = const() {"value":17640}
  zero1:usize = const() {"value":0}
  ok1:bool = compare.eq(n1,size1)
  branch ok1 step(x1,y1,body1,n1,body1,zero1,zero1) third(x1,y1,n1)
block third(x2:readbuf,y2:mutbuf,n2:usize)
  size2:usize = const() {"value":505224}
  body2:usize = const() {"value":437979}
  zero2:usize = const() {"value":0}
  ok2:bool = compare.eq(n2,size2)
  branch ok2 step(x2,y2,body2,n2,body2,zero2,zero2) deny()
