fn f3(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":320}
  v5:u64 = int.add.wrap(v4,v3)
  v6:u64 = const() {"value":7}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = const() {"value":4294967288}
  v9:u64 = bit.and(v7,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v11,v12)
  v14:usize = int.cast(v2) {"mode":"wrap"}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  v16:u8 = int.cast(v2) {"mode":"wrap"}
  _ = buffer.fill_range(v1,v14,v15,v16)
  v17:u64 = call(v1,v3) {"function":"f4"}
  v18:u64 = const() {"value":160}
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v19,v9)
  v20:u64 = const() {"value":216}
  v21:usize = int.cast(v20) {"mode":"wrap"}
  v22:u64 = const() {"value":4294967296}
  v23:u64 = bit.or(v9,v22)
  _ = buffer.store.u64.le(v1,v21,v23)
  v24:u64 = const() {"value":224}
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":34359738368}
  v27:u64 = bit.or(v11,v26)
  _ = buffer.store.u64.le(v1,v25,v27)
  v28:u64 = const() {"value":256}
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u64 = const() {"value":1}
  _ = buffer.store.u64.le(v1,v29,v30)
  v31:u64 = const() {"value":1163936137217}
  v32:usize = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v32,v31)
  v33:u64 = const() {"value":812015360}
  v34:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v34,v33)
  v35:u64 = call(v0,v1,v2,v4,v3) {"function":"f2"}
  ret(v13)
end
