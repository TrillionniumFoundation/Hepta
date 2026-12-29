hia-asm.v1 hepta.hia.program.v9 selfhost_keyword_table
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1048576}
  v6:bool = compare.lt(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v14:u32 = const() {"value":4294967294}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v15:u64 = const() {"value":1016592}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v12,v15,v16) {"function":"f7"}
  v18:u64 = call(v12) {"function":"f1"}
  v19:u64 = call(v12) {"function":"f2"}
  v20:u64 = call(v12) {"function":"f3"}
  v21:u64 = call(v12) {"function":"f4"}
  v22:u64 = call(v12) {"function":"f5"}
  v23:u64 = call(v12) {"function":"f6"}
  v24:u64 = const() {"value":3544425640642038088}
  v25:u64 = call(v12,v15,v24) {"function":"f7"}
  v27:u32 = const() {"value":5536}
  ret(v27)
end
@fn f@(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
@  v@:u64 = const() {"value":@}
@:u64 = call(v0,v@,v@) {"function":"f7"}
@  ret(v@)
end
@fn f7(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":8}
  v9:bool = compare.lt(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = int.add.wrap(v11,v13)
  v19:u64 = const() {"value":255}
  v20:u64 = bit.and(v12,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  v22:u8 = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store(v10,v21,v22)
  v23:u64 = const() {"value":8}
  v24:u64 = int.shr.checked(v12,v23)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v13,v25)
  jump b1(v10,v11,v24,v26)
block b3(v14:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
end
@
