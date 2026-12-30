hia-asm.v1 hepta.hia.program.v9 selfhost_elf
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:usize = buffer.len(v0)
  v5:usize = buffer.len(v1)
  v6:usize = buffer.len(v2)
  v7:u64 = buffer.load.u64.le(v0,v3)
  v8:u64 = buffer.load.u64.le(v2,v3)
  v9:u64 = call(v7,v8) {"function":"f1"}
  _ = buffer.store.u64.le(v1,v3,v9)
  v10:u64 = int.sub.wrap(v7,v8)
  _ = buffer.store.u64.le(v2,v3,v10)
  v11:u64 = int.cast(v4) {"mode":"wrap"}
  v12:u64 = int.cast(v5) {"mode":"wrap"}
  v13:u64 = int.cast(v6) {"mode":"wrap"}
  v14:u64 = const() {"value":8}
  v15:u64 = const() {"value":16}
  v16:u64 = int.shl.checked(v12,v14)
  v17:u64 = int.shl.checked(v13,v15)
  v18:u64 = bit.or(v11,v16)
  v19:u64 = bit.or(v18,v17)
  v20:u32 = int.cast(v19) {"mode":"wrap"}
  ret(v20)
end
fn f1(v0:u64,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64,v1:u64)
  v2:u64 = int.add.wrap(v0,v1)
  ret(v2)
end
