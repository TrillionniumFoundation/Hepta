hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:usize = buffer.len(v1)
  v5:usize = buffer.len(v2)
  v6:usize = int.add.wrap(v3,v4)
  v7:usize = int.add.wrap(v6,v5)
  v8:u32 = int.cast(v7) {"mode":"wrap"}
  ret(v8)
end
