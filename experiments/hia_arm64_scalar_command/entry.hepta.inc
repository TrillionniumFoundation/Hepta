hia-asm.v1 hepta.hia.program.v8 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.gt(v4,v5)
  v7:u64 = const() {"value":4294967293}
  v8:u32 = int.cast(v7) {"mode":"wrap"}
  branch v6 b1(v0,v1,v2,v8) b6(v8)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u32)
  v13:u64 = const() {"value":0}
  v14:u64 = call(v9,v13) {"function":"f142"}
  v15:u64 = const() {"value":735272530162379116}
  v16:bool = compare.eq(v14,v15)
  v17:u64 = const() {"value":748839365431815777}
  v18:bool = compare.eq(v14,v17)
  v19:bool = bool.or(v16,v18)
  v20:u64 = const() {"value":734985536051306861}
  v21:bool = compare.eq(v14,v20)
  v22:u64 = const() {"value":734137549554151273}
  v23:bool = compare.eq(v14,v22)
  v24:bool = bool.or(v21,v23)
  v25:bool = bool.or(v19,v24)
  v26:u64 = const() {"value":1}
  v27:u64 = const() {"value":2}
  v28:u64 = const() {"value":3}
  v29:u64 = select(v23,v28,v27)
  v30:u64 = select(v19,v26,v29)
  branch v25 b2(v9,v10,v11,v30) b6(v12)
block b2(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64)
  v35:u32 = call(v31,v32,v33) {"function":"f1"}
  v36:u64 = int.cast(v35) {"mode":"wrap"}
  v37:u64 = const() {"value":0}
  v38:bool = compare.eq(v36,v37)
  branch v38 b3(v31,v32,v33,v34) b6(v35)
block b3(v39:readbuf,v40:mutbuf,v41:mutbuf,v42:u64)
  v43:u64 = const() {"value":0}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u8 = int.cast(v43) {"mode":"wrap"}
  v46:usize = buffer.len(v40)
  v47:usize = buffer.len(v41)
  _ = buffer.fill_range(v40,v44,v46,v45)
  _ = buffer.fill_range(v41,v44,v47,v45)
  v48:u32 = call(v39,v40,v41) {"function":"f77"}
  v49:u64 = int.cast(v48) {"mode":"wrap"}
  v50:u64 = const() {"value":30560}
  v51:bool = compare.le(v49,v50)
  branch v51 b4(v40,v41,v49,v42) b6(v48)
block b4(v52:mutbuf,v53:mutbuf,v54:u64,v55:u64)
  v56:readbuf = borrow.read(v52)
  v57:u32 = call(v56,v53,v54) {"function":"f114"}
  _ = loan.end(v56)
  v58:u64 = int.cast(v57) {"mode":"wrap"}
  v59:u64 = const() {"value":2656}
  v60:bool = compare.le(v58,v59)
  branch v60 b5(v52,v53,v58,v55) b6(v57)
block b5(v61:mutbuf,v62:mutbuf,v63:u64,v64:u64)
  v65:u64 = const() {"value":8}
  v66:u64 = call(v62,v65,v64) {"function":"f127"}
  v67:readbuf = borrow.read(v62)
  v68:u32 = call(v67,v61,v63) {"function":"f131"}
  _ = loan.end(v67)
  ret(v68)
block b6(v69:u32)
  ret(v69)
end
