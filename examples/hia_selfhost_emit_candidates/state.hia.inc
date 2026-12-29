fn f38(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u8 = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store(v0,v3,v4)
  v5:usize = const() {"value":1}
  v6:usize = int.add.wrap(v3,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.shr.checked(v2,v7)
  v9:u8 = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store(v0,v6,v9)
  v10:usize = int.add.wrap(v6,v5)
  v11:u64 = const() {"value":16}
  v12:u64 = int.shr.checked(v2,v11)
  v13:u8 = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store(v0,v10,v13)
  v14:usize = int.add.wrap(v10,v5)
  v15:u64 = const() {"value":24}
  v16:u64 = int.shr.checked(v2,v15)
  v17:u8 = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store(v0,v14,v17)
  v18:u64 = const() {"value":0}
  ret(v18)
end
fn f39(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:usize = buffer.len(v0)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:bool = compare.le(v3,v2)
  branch v4 b1(v0,v3,v2) b3(v0,v3)
block b1(v5:mutbuf,v6:usize,v7:usize)
  v8:usize = int.sub.wrap(v7,v6)
  v9:usize = const() {"value":8}
  v10:bool = compare.ge(v8,v9)
  branch v10 b2(v5,v6) b3(v5,v6)
block b2(v11:mutbuf,v12:usize)
  v13:u64 = buffer.load.u64.le(v11,v12)
  v14:u64 = const() {"value":4294967295}
  v15:u64 = bit.and(v13,v14)
  ret(v15)
block b3(v16:mutbuf,v17:usize)
  v18:u8 = buffer.load(v16,v17)
  v19:u64 = int.cast(v18) {"mode":"wrap"}
  v20:usize = const() {"value":1}
  v21:usize = int.add.wrap(v17,v20)
  v22:u8 = buffer.load(v16,v21)
  v23:u64 = int.cast(v22) {"mode":"wrap"}
  v24:u64 = const() {"value":8}
  v25:u64 = int.shl.checked(v23,v24)
  v26:u64 = bit.or(v19,v25)
  v27:usize = int.add.wrap(v21,v20)
  v28:u8 = buffer.load(v16,v27)
  v29:u64 = int.cast(v28) {"mode":"wrap"}
  v30:u64 = const() {"value":16}
  v31:u64 = int.shl.checked(v29,v30)
  v32:u64 = bit.or(v26,v31)
  v33:usize = int.add.wrap(v27,v20)
  v34:u8 = buffer.load(v16,v33)
  v35:u64 = int.cast(v34) {"mode":"wrap"}
  v36:u64 = const() {"value":24}
  v37:u64 = int.shl.checked(v35,v36)
  v38:u64 = bit.or(v32,v37)
  ret(v38)
end
