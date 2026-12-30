hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1048576}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":1048576}
  v18:bool = compare.ne(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967294}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u32 = call(v22,v24,v23) {"function":"f5"}
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = call(v28) {"function":"f1"}
  v30:u64 = const() {"value":1048576}
  v31:bool = compare.gt(v29,v30)
  branch v31 b5(v22,v23,v24,v29) b6(v22,v23,v24,v29)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64)
  v40:u32 = int.cast(v35) {"mode":"wrap"}
  ret(v40)
block b6(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64)
  v41:u64 = const() {"value":858112}
  v42:bool = compare.gt(v39,v41)
  branch v42 b7(v36,v37,v38) b8(v36,v37,v38,v39)
block b7(v43:readbuf,v44:mutbuf,v45:mutbuf)
  v51:u64 = const() {"value":4294967294}
  v52:u32 = int.cast(v51) {"mode":"wrap"}
  ret(v52)
block b8(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:u64)
  v53:u64 = const() {"value":1048568}
  v54:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v49,v54,v50)
  v55:u32 = call(v49,v48) {"function":"f28"}
  v56:u64 = int.cast(v55) {"mode":"wrap"}
  v57:u64 = call(v56) {"function":"f1"}
  v58:u64 = const() {"value":1048576}
  v59:bool = compare.gt(v57,v58)
  branch v59 b9(v47,v48,v49,v57) b10(v47,v48,v49,v57)
block b9(v60:readbuf,v61:mutbuf,v62:mutbuf,v64:u64)
  v70:u32 = int.cast(v64) {"mode":"wrap"}
  ret(v70)
block b10(v65:readbuf,v66:mutbuf,v67:mutbuf,v69:u64)
  v71:u64 = const() {"value":0}
  v72:bool = compare.eq(v69,v71)
  v73:u64 = const() {"value":786432}
  v74:bool = compare.gt(v69,v73)
  v75:bool = bool.or(v72,v74)
  v76:u64 = const() {"value":3}
  v77:u64 = bit.and(v69,v76)
  v78:bool = compare.ne(v77,v71)
  v79:bool = bool.or(v75,v78)
  branch v79 b11(v65,v66,v67) b12(v65,v66,v67,v69)
block b11(v80:readbuf,v81:mutbuf,v82:mutbuf)
  v90:u64 = const() {"value":4294967294}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b12(v85:readbuf,v86:mutbuf,v87:mutbuf,v89:u64)
  v92:u64 = const() {"value":0}
  v93:u64 = call(v86,v87,v92,v89) {"function":"f3"}
  v94:u64 = call(v87,v86,v92,v92,v93) {"function":"f2"}
  v95:u32 = int.cast(v93) {"mode":"wrap"}
  ret(v95)
end
fn f1(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  ret(v0)
end
fn f2(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:mutbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v11,v12)
  v14:bool = compare.le(v13,v10)
  branch v14 b2(v6,v7,v8,v9,v10,v11) b4(v6,v7,v8,v9,v10,v11)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = int.add.wrap(v18,v20)
  v28:u64 = int.add.wrap(v17,v20)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u64 = buffer.load.u64.le(v15,v29)
  v31:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v16,v31,v30)
  v32:u64 = const() {"value":8}
  v33:u64 = int.add.wrap(v20,v32)
  jump b1(v15,v16,v17,v18,v19,v33)
block b4(v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v40:bool = compare.lt(v39,v38)
  branch v40 b5(v34,v35,v36,v37,v38,v39) b6(v34,v35)
block b5(v41:mutbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
  v53:u64 = int.add.wrap(v44,v46)
  v54:u64 = int.add.wrap(v43,v46)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  v56:u8 = buffer.load(v41,v55)
  v57:u64 = int.cast(v56) {"mode":"wrap"}
  v58:usize = int.cast(v53) {"mode":"wrap"}
  v59:u8 = int.cast(v57) {"mode":"wrap"}
  _ = buffer.store(v42,v58,v59)
  v60:u64 = const() {"value":1}
  v61:u64 = int.add.wrap(v46,v60)
  jump b4(v41,v42,v43,v44,v45,v61)
block b6(v47:mutbuf,v48:mutbuf)
  v62:u64 = const() {"value":0}
  ret(v62)
end
fn f3(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":64}
  v5:u64 = const() {"value":7}
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = const() {"value":18446744073709551608}
  v8:u64 = bit.and(v6,v7)
  v9:u64 = int.add.wrap(v4,v8)
  v10:u64 = const() {"value":96}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = int.add.wrap(v11,v5)
  v13:u64 = const() {"value":60}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = int.add.wrap(v14,v5)
  v16:u64 = bit.and(v15,v7)
  v17:u64 = const() {"value":448}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = const() {"value":0}
  v20:usize = int.cast(v2) {"mode":"wrap"}
  v21:usize = int.cast(v18) {"mode":"wrap"}
  v22:u8 = int.cast(v19) {"mode":"wrap"}
  _ = buffer.fill_range(v1,v20,v21,v22)
  v23:u64 = const() {"value":282584257676671}
  _ = buffer.store.u64.le(v1,v20,v23)
  v24:u64 = const() {"value":16}
  v25:u64 = int.add.wrap(v2,v24)
  v26:u64 = const() {"value":4306960385}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v27,v26)
  v28:u64 = const() {"value":40}
  v29:u64 = int.add.wrap(v2,v28)
  v30:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v30,v16)
  v31:u64 = const() {"value":48}
  v32:u64 = int.add.wrap(v2,v31)
  v33:u64 = const() {"value":274877906944}
  v34:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v34,v33)
  v35:u64 = const() {"value":56}
  v36:u64 = int.add.wrap(v2,v35)
  v37:u64 = const() {"value":1407404952518656}
  v38:usize = int.cast(v36) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v38,v37)
  v39:u64 = int.add.wrap(v2,v4)
  v40:u64 = call(v0,v1,v19,v39,v3) {"function":"f2"}
  v41:u64 = int.add.wrap(v2,v9)
  v42:u64 = const() {"value":24}
  v43:u64 = int.add.wrap(v41,v42)
  v44:u64 = const() {"value":281487861612544}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v45,v44)
  v46:u64 = int.add.wrap(v41,v31)
  v47:u64 = const() {"value":281474976710657}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v48,v47)
  v49:u64 = const() {"value":72}
  v50:u64 = int.add.wrap(v41,v49)
  v51:u64 = const() {"value":281552286121988}
  v52:usize = int.cast(v50) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v52,v51)
  v53:u64 = const() {"value":88}
  v54:u64 = int.add.wrap(v41,v53)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v55,v3)
  v56:u64 = int.add.wrap(v2,v11)
  v57:u64 = const() {"value":53214652670976}
  v58:usize = int.cast(v56) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v58,v57)
  v59:u64 = int.add.wrap(v2,v12)
  v60:u64 = const() {"value":3314777386191695360}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v61,v60)
  v62:u64 = const() {"value":8}
  v63:u64 = int.add.wrap(v59,v62)
  v64:u64 = const() {"value":8675467999750940018}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v65,v64)
  v66:u64 = int.add.wrap(v59,v24)
  v67:u64 = const() {"value":7022358087368310900}
  v68:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v68,v67)
  v69:u64 = int.add.wrap(v59,v42)
  v70:u64 = const() {"value":7022363563451613282}
  v71:usize = int.cast(v69) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v71,v70)
  v72:u64 = const() {"value":32}
  v73:u64 = int.add.wrap(v59,v72)
  v74:u64 = const() {"value":8247343710068408418}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v75,v74)
  v76:u64 = int.add.wrap(v59,v28)
  v77:u64 = const() {"value":8390045774668521844}
  v78:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v78,v77)
  v79:u64 = int.add.wrap(v59,v31)
  v80:u64 = const() {"value":8391100375130123877}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v81,v80)
  v82:u64 = int.add.wrap(v59,v35)
  v83:u64 = const() {"value":7037793}
  v84:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v84,v83)
  v85:u64 = int.add.wrap(v2,v16)
  v86:u64 = int.add.wrap(v85,v4)
  v87:u64 = const() {"value":1}
  v88:u64 = const() {"value":6}
  v89:u64 = call(v1,v86,v87,v87,v88,v4,v3,v19,v24,v19) {"function":"f4"}
  v90:u64 = const() {"value":128}
  v91:u64 = int.add.wrap(v85,v90)
  v92:u64 = const() {"value":4}
  v93:u64 = const() {"value":4294967299}
  v94:u64 = call(v1,v91,v5,v92,v19,v9,v19,v93,v62,v42) {"function":"f4"}
  v95:u64 = const() {"value":192}
  v96:u64 = int.add.wrap(v85,v95)
  v97:u64 = const() {"value":18}
  v98:u64 = const() {"value":2}
  v99:u64 = const() {"value":12884901892}
  v100:u64 = call(v1,v96,v97,v98,v19,v9,v10,v99,v62,v42) {"function":"f4"}
  v101:u64 = const() {"value":256}
  v102:u64 = int.add.wrap(v85,v101)
  v103:u64 = const() {"value":26}
  v104:u64 = const() {"value":3}
  v105:u64 = call(v1,v102,v103,v104,v19,v11,v5,v19,v87,v19) {"function":"f4"}
  v106:u64 = const() {"value":320}
  v107:u64 = int.add.wrap(v85,v106)
  v108:u64 = const() {"value":34}
  v109:u64 = call(v1,v107,v108,v104,v19,v12,v13,v19,v87,v19) {"function":"f4"}
  v110:u64 = const() {"value":384}
  v111:u64 = int.add.wrap(v85,v110)
  v112:u64 = const() {"value":44}
  v113:u64 = call(v1,v111,v112,v87,v19,v14,v19,v19,v87,v19) {"function":"f4"}
  ret(v18)
end
fn f4(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64)
  v10:u64 = const() {"value":32}
  v11:u64 = int.shl.checked(v3,v10)
  v12:u64 = bit.or(v2,v11)
  v13:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":8}
  v15:u64 = int.add.wrap(v1,v14)
  v16:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v16,v4)
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v1,v17)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v19,v5)
  v20:u64 = int.add.wrap(v1,v10)
  v21:usize = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v6)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v7)
  v25:u64 = const() {"value":48}
  v26:u64 = int.add.wrap(v1,v25)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v8)
  v28:u64 = const() {"value":56}
  v29:u64 = int.add.wrap(v1,v28)
  v30:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v9)
  v31:u64 = const() {"value":0}
  ret(v31)
end
fn f5(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":40}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":54288}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967294}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":0}
  v28:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v28,v27)
  v29:u64 = const() {"value":8}
  v30:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v30,v27)
  v31:u64 = const() {"value":16}
  v32:u64 = const() {"value":40}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v33,v32)
  v34:u64 = const() {"value":24}
  v35:u64 = const() {"value":1592}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  v38:u8 = int.cast(v27) {"mode":"wrap"}
  _ = buffer.fill_range(v24,v36,v37,v38)
  v39:u64 = const() {"value":26128}
  v40:u64 = const() {"value":28160}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.fill_range(v24,v41,v42,v38)
  v43:u64 = const() {"value":2048}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v44,v27)
  v45:u64 = const() {"value":8192}
  v46:usize = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v46,v27)
  v47:u64 = const() {"value":30}
  v48:u64 = const() {"value":3345456959416527208}
  v49:u64 = const() {"value":7022361299818393974}
  v50:u64 = const() {"value":8030604430060120110}
  v51:u64 = const() {"value":129941775676007}
  v52:u64 = call(v22,v24,v47,v48,v49,v50,v51) {"function":"f15"}
  v53:u64 = const() {"value":2}
  v54:u64 = const() {"value":8248}
  v55:u64 = call(v22,v24,v53,v54,v27,v27,v27) {"function":"f14"}
  v56:bool = compare.eq(v55,v27)
  branch v56 b5(v22,v23,v24) b7(v22,v23,v24)
block b5(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v63:u64 = const() {"value":2}
  v64:u64 = const() {"value":8249}
  v65:u64 = const() {"value":0}
  v66:u64 = call(v57,v59,v63,v64,v65,v65,v65) {"function":"f15"}
  jump b7(v57,v58,v59)
block b7(v67:readbuf,v68:mutbuf,v69:mutbuf)
  v70:u64 = call(v67,v69) {"function":"f6"}
  v71:u64 = const() {"value":0}
  v72:bool = compare.eq(v70,v71)
  branch v72 b8(v67,v68,v69) b9(v67,v68,v69)
block b8(v73:readbuf,v74:mutbuf,v75:mutbuf)
  v79:u64 = const() {"value":4294967295}
  v80:u32 = int.cast(v79) {"mode":"wrap"}
  ret(v80)
block b9(v76:readbuf,v77:mutbuf,v78:mutbuf)
  v81:u64 = const() {"value":0}
  jump b10(v76,v77,v78,v81,v81,v81)
block b10(v82:readbuf,v83:mutbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64)
  v88:u64 = const() {"value":0}
  v89:usize = int.cast(v88) {"mode":"wrap"}
  v90:u64 = buffer.load.u64.le(v84,v89)
  v91:usize = buffer.len(v82)
  v92:u64 = int.cast(v91) {"mode":"wrap"}
  v93:bool = compare.lt(v90,v92)
  branch v93 b11(v82,v83,v84,v85,v86,v87) b12(v82,v83,v84,v85,v86,v87)
block b11(v94:readbuf,v95:mutbuf,v96:mutbuf,v97:u64,v98:u64,v99:u64)
  v106:u64 = const() {"value":4}
  v107:u64 = const() {"value":174354021}
  v108:u64 = const() {"value":0}
  v109:u64 = call(v94,v96,v106,v107,v108,v108,v108) {"function":"f14"}
  v110:u64 = const() {"value":1}
  v111:bool = compare.eq(v109,v110)
  branch v111 b13(v94,v95,v96,v97,v98,v99) b14(v94,v95,v96,v97,v98,v99)
block b12(v100:readbuf,v101:mutbuf,v102:mutbuf,v103:u64,v104:u64,v105:u64)
  v332:u64 = const() {"value":0}
  v333:bool = compare.ne(v105,v332)
  v334:u64 = const() {"value":1}
  v335:bool = compare.ne(v104,v334)
  v336:bool = bool.or(v333,v335)
  branch v336 b34(v100,v101,v102) b35(v100,v101,v102,v103,v104)
block b13(v112:readbuf,v113:mutbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64)
  v124:u64 = const() {"value":1}
  v125:bool = compare.ne(v117,v124)
  branch v125 b15(v112,v113,v114) b16(v112,v113,v114,v115,v116)
block b14(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64)
  v141:u64 = const() {"value":16}
  v142:usize = int.cast(v141) {"mode":"wrap"}
  v143:u64 = buffer.load.u64.le(v120,v142)
  v144:usize = buffer.len(v119)
  v145:u64 = int.cast(v144) {"mode":"wrap"}
  v146:u64 = int.sub.wrap(v145,v143)
  v147:u64 = const() {"value":40}
  v148:bool = compare.lt(v146,v147)
  branch v148 b17(v118,v119,v120) b18(v118,v119,v120,v121,v122,v123,v143)
block b15(v126:readbuf,v127:mutbuf,v128:mutbuf)
  v138:u64 = const() {"value":4294967295}
  v139:u32 = int.cast(v138) {"mode":"wrap"}
  ret(v139)
block b16(v132:readbuf,v133:mutbuf,v134:mutbuf,v135:u64,v136:u64)
  v140:u64 = const() {"value":0}
  jump b31(v132,v133,v134,v135,v136,v140)
block b17(v149:readbuf,v150:mutbuf,v151:mutbuf)
  v163:u64 = const() {"value":4294967294}
  v164:u32 = int.cast(v163) {"mode":"wrap"}
  ret(v164)
block b18(v156:readbuf,v157:mutbuf,v158:mutbuf,v159:u64,v160:u64,v161:u64,v162:u64)
  v165:u64 = const() {"value":16}
  v166:u64 = const() {"value":40}
  v167:u64 = int.add.wrap(v162,v166)
  v168:usize = int.cast(v165) {"mode":"wrap"}
  _ = buffer.store.u64.le(v158,v168,v167)
  v169:u64 = const() {"value":3}
  v170:u64 = const() {"value":2125414}
  v171:u64 = const() {"value":0}
  v172:u64 = call(v156,v158,v169,v170,v171,v171,v171) {"function":"f14"}
  v173:u64 = const() {"value":1}
  v174:bool = compare.eq(v172,v173)
  branch v174 b19(v156,v157,v158,v159,v160,v161,v162) b20(v156,v157,v158,v159,v160,v161,v162)
block b19(v175:readbuf,v176:mutbuf,v177:mutbuf,v178:u64,v179:u64,v180:u64,v181:u64)
  v189:u64 = const() {"value":0}
  v190:bool = compare.ne(v180,v189)
  v191:u64 = const() {"value":192}
  v192:bool = compare.eq(v179,v191)
  v193:bool = bool.or(v190,v192)
  branch v193 b21(v175,v176,v177) b22(v175,v176,v177,v178,v179,v181)
block b20(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v186:u64,v187:u64,v188:u64)
  v213:u64 = const() {"value":0}
  v214:bool = compare.eq(v187,v213)
  branch v214 b23(v182,v183,v184) b24(v182,v183,v184,v185,v186,v187,v188)
block b21(v194:readbuf,v195:mutbuf,v196:mutbuf)
  v208:u64 = const() {"value":4294967295}
  v209:u32 = int.cast(v208) {"mode":"wrap"}
  ret(v209)
block b22(v201:readbuf,v202:mutbuf,v203:mutbuf,v204:u64,v205:u64,v207:u64)
  v210:u64 = call(v201,v202,v203,v207,v205) {"function":"f7"}
  v211:u64 = const() {"value":1}
  v212:u64 = int.add.wrap(v205,v211)
  jump b28(v201,v202,v203,v204,v212,v211)
block b23(v215:readbuf,v216:mutbuf,v217:mutbuf)
  v229:u64 = const() {"value":4294967295}
  v230:u32 = int.cast(v229) {"mode":"wrap"}
  ret(v230)
block b24(v222:readbuf,v223:mutbuf,v224:mutbuf,v225:u64,v226:u64,v227:u64,v228:u64)
  v231:u64 = const() {"value":6}
  v232:u64 = const() {"value":35645601836130}
  v233:u64 = const() {"value":0}
  v234:u64 = call(v222,v224,v231,v232,v233,v233,v233) {"function":"f14"}
  v235:u64 = const() {"value":1}
  v236:bool = compare.eq(v234,v235)
  branch v236 b25(v222,v223,v224,v225,v226,v227,v228) b26(v222,v223,v224,v225,v226,v227,v228)
block b25(v237:readbuf,v238:mutbuf,v239:mutbuf,v240:u64,v241:u64,v242:u64,v243:u64)
  v251:u64 = call(v237,v239) {"function":"f24"}
  v252:u64 = const() {"value":32}
  v253:usize = int.cast(v252) {"mode":"wrap"}
  v254:u64 = buffer.load.u64.le(v239,v253)
  v255:u64 = const() {"value":1}
  v256:u64 = int.add.wrap(v254,v255)
  _ = buffer.store.u64.le(v239,v253,v256)
  v257:u64 = const() {"value":40}
  v258:u64 = const() {"value":0}
  v259:u64 = call(v237,v239,v255,v257,v258,v258,v258) {"function":"f15"}
  v260:u64 = call(v237,v238,v239,v255) {"function":"f8"}
  v261:u64 = const() {"value":2}
  v262:u64 = call(v238,v243,v261,v251,v258,v258,v260) {"function":"f18"}
  jump b28(v237,v238,v239,v240,v241,v242)
block b26(v244:readbuf,v245:mutbuf,v246:mutbuf,v247:u64,v248:u64,v249:u64,v250:u64)
  v263:u64 = const() {"value":2}
  v264:u64 = const() {"value":8224}
  v265:u64 = const() {"value":0}
  v266:u64 = call(v244,v246,v263,v264,v265,v265,v265) {"function":"f15"}
  v267:u64 = call(v244,v245,v246,v250) {"function":"f10"}
  jump b28(v244,v245,v246,v247,v248,v249)
block b28(v275:readbuf,v276:mutbuf,v277:mutbuf,v278:u64,v279:u64,v280:u64)
  v282:u64 = const() {"value":1}
  v283:u64 = const() {"value":10}
  v284:u64 = const() {"value":0}
  v285:u64 = call(v275,v277,v282,v283,v284,v284,v284) {"function":"f15"}
  v286:u64 = int.add.wrap(v278,v282)
  v287:u64 = const() {"value":16000}
  v288:bool = compare.gt(v286,v287)
  branch v288 b29(v275,v276,v277) b31(v275,v276,v277,v286,v279,v280)
block b29(v289:readbuf,v290:mutbuf,v291:mutbuf)
  v303:u64 = const() {"value":4294967295}
  v304:u32 = int.cast(v303) {"mode":"wrap"}
  ret(v304)
block b31(v305:readbuf,v306:mutbuf,v307:mutbuf,v308:u64,v309:u64,v310:u64)
  v311:u64 = const() {"value":8}
  v312:usize = int.cast(v311) {"mode":"wrap"}
  v313:u64 = buffer.load.u64.le(v307,v312)
  v314:u64 = const() {"value":0}
  v315:bool = compare.ne(v313,v314)
  branch v315 b32(v305,v306,v307) b10(v305,v306,v307,v308,v309,v310)
block b32(v316:readbuf,v317:mutbuf,v318:mutbuf)
  v328:u64 = const() {"value":8}
  v329:usize = int.cast(v328) {"mode":"wrap"}
  v330:u64 = buffer.load.u64.le(v318,v329)
  v331:u32 = int.cast(v330) {"mode":"wrap"}
  ret(v331)
block b34(v337:readbuf,v338:mutbuf,v339:mutbuf)
  v349:u64 = const() {"value":4294967295}
  v350:u32 = int.cast(v349) {"mode":"wrap"}
  ret(v350)
block b35(v343:readbuf,v344:mutbuf,v345:mutbuf,v346:u64,v347:u64)
  v351:u64 = call(v344,v345,v347) {"function":"f26"}
  v352:u64 = const() {"value":0}
  v353:bool = compare.eq(v351,v352)
  branch v353 b36(v343,v344,v345) b37(v343,v344,v345,v346,v347)
block b36(v354:readbuf,v355:mutbuf,v356:mutbuf)
  v366:u64 = const() {"value":4294967295}
  v367:u32 = int.cast(v366) {"mode":"wrap"}
  ret(v367)
block b37(v360:readbuf,v361:mutbuf,v362:mutbuf,v363:u64,v364:u64)
  v368:u64 = const() {"value":0}
  v369:u64 = const() {"value":4707197519245953352}
  v370:u64 = const() {"value":16}
  v371:usize = int.cast(v370) {"mode":"wrap"}
  v372:u64 = buffer.load.u64.le(v362,v371)
  v373:u64 = const() {"value":1}
  v374:u64 = call(v361,v368,v369,v372,v363,v364,v373) {"function":"f18"}
  v375:u64 = buffer.load.u64.le(v362,v371)
  v376:u32 = int.cast(v375) {"mode":"wrap"}
  ret(v376)
end
fn f6(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  jump b1(v0,v1,v4,v4)
block b1(v5:readbuf,v6:mutbuf,v7:u64,v8:u64)
  v9:usize = buffer.len(v5)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:bool = compare.lt(v8,v10)
  branch v11 b2(v5,v6,v7,v8) b3(v5,v6)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:usize = int.cast(v15) {"mode":"wrap"}
  v21:u8 = buffer.load(v12,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":10}
  v24:bool = compare.eq(v22,v23)
  branch v24 b4(v12,v13,v14,v15) b5(v12,v13,v14,v15,v22)
block b3(v16:readbuf,v17:mutbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b4(v25:readbuf,v26:mutbuf,v27:u64,v28:u64)
  v35:u64 = const() {"value":0}
  v36:u64 = const() {"value":1}
  v37:u64 = int.add.wrap(v28,v36)
  v38:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v26,v38,v37)
  v39:bool = compare.gt(v28,v27)
  v40:u64 = int.sub.wrap(v28,v27)
  v41:u64 = const() {"value":128}
  v42:bool = compare.le(v40,v41)
  v43:bool = bool.and(v39,v42)
  v44:u64 = select(v43,v36,v35)
  ret(v44)
block b5(v30:readbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v45:u64 = const() {"value":95}
  v46:bool = compare.ne(v34,v45)
  v47:u64 = const() {"value":65}
  v48:bool = compare.lt(v34,v47)
  v49:u64 = const() {"value":90}
  v50:bool = compare.gt(v34,v49)
  v51:bool = bool.or(v48,v50)
  v52:bool = bool.and(v46,v51)
  v53:u64 = const() {"value":97}
  v54:bool = compare.lt(v34,v53)
  v55:u64 = const() {"value":122}
  v56:bool = compare.gt(v34,v55)
  v57:bool = bool.or(v54,v56)
  v58:bool = bool.and(v52,v57)
  v59:bool = compare.eq(v33,v32)
  v60:u64 = const() {"value":48}
  v61:bool = compare.lt(v34,v60)
  v62:bool = bool.or(v59,v61)
  v63:u64 = const() {"value":57}
  v64:bool = compare.gt(v34,v63)
  v65:bool = bool.or(v62,v64)
  v66:bool = bool.and(v58,v65)
  branch v66 b6(v30,v31) b7(v30,v31,v32,v33)
block b6(v67:readbuf,v68:mutbuf)
  v77:u64 = const() {"value":0}
  ret(v77)
block b7(v72:readbuf,v73:mutbuf,v74:u64,v75:u64)
  v78:u64 = const() {"value":1}
  v79:u64 = int.add.wrap(v75,v78)
  jump b1(v72,v73,v74,v79)
end
fn f7(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = call(v0,v2,v4) {"function":"f25"}
  v6:u64 = const() {"value":1}
  v7:u64 = const() {"value":40}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v2,v6,v7,v8,v8,v8) {"function":"f15"}
  v10:u64 = call(v0,v1,v2,v8) {"function":"f8"}
  v11:u64 = const() {"value":24584}
  v12:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v2,v12,v10)
  v13:u64 = const() {"value":5}
  v14:u64 = const() {"value":172339637536}
  v15:u64 = call(v0,v2,v13,v14,v8,v8,v8) {"function":"f15"}
  v16:bool = compare.ne(v4,v8)
  branch v16 b1(v0,v1,v2,v3,v4,v10,v8) b2(v0,v1,v2,v3,v4,v10,v8,v16)
block b1(v17:readbuf,v18:mutbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64)
  v33:u64 = const() {"value":24}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u64 = buffer.load.u64.le(v19,v34)
  v36:u64 = const() {"value":1}
  v37:bool = compare.eq(v35,v36)
  jump b2(v17,v18,v19,v20,v21,v22,v23,v37)
block b2(v25:readbuf,v26:mutbuf,v27:mutbuf,v28:u64,v29:u64,v30:u64,v31:u64,v32:bool)
  branch v32 b3(v25,v26,v27,v28,v29,v30,v31) b4(v25,v26,v27,v28,v29,v30)
block b3(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v52:u64 = const() {"value":0}
  v53:bool = compare.ne(v43,v52)
  branch v53 b5(v38,v39,v40,v41,v42,v43,v44) b7(v38,v39,v40,v41,v42,v43,v44)
block b4(v45:readbuf,v46:mutbuf,v47:mutbuf,v48:u64,v49:u64,v50:u64)
  v81:u64 = call(v45,v47) {"function":"f12"}
  v82:u64 = const() {"value":26}
  v83:u64 = const() {"value":8386658421572968489}
  v84:u64 = const() {"value":8587348958965278835}
  v85:u64 = const() {"value":7021802503053535602}
  v86:u64 = const() {"value":10608}
  v87:u64 = call(v45,v47,v82,v83,v84,v85,v86) {"function":"f15"}
  jump b8(v45,v46,v47,v48,v49,v50,v81)
block b5(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64)
  v68:u64 = call(v56) {"function":"f16"}
  jump b7(v54,v55,v56,v57,v58,v59,v60)
block b7(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64)
  v76:u64 = const() {"value":11}
  v77:u64 = const() {"value":8386658421572968489}
  v78:u64 = const() {"value":2697331}
  v79:u64 = const() {"value":0}
  v80:u64 = call(v69,v71,v76,v77,v78,v79,v79) {"function":"f15"}
  jump b8(v69,v70,v71,v72,v73,v74,v75)
block b8(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v92:u64,v93:u64,v94:u64)
  v95:u64 = const() {"value":7}
  v96:u64 = const() {"value":11392531555050784}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v88,v90,v95,v96,v97,v97,v97) {"function":"f15"}
  v99:u64 = call(v88,v90) {"function":"f24"}
  v100:bool = compare.ne(v99,v97)
  branch v100 b9(v88,v89,v90,v91,v92,v93,v94) b11(v88,v89,v90,v91,v92,v93,v94)
block b9(v101:readbuf,v102:mutbuf,v103:mutbuf,v104:u64,v105:u64,v106:u64,v107:u64)
  v115:u64 = call(v103) {"function":"f16"}
  jump b11(v101,v102,v103,v104,v105,v106,v107)
block b11(v116:readbuf,v117:mutbuf,v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64)
  v123:u64 = const() {"value":1}
  v124:u64 = const() {"value":41}
  v125:u64 = const() {"value":0}
  v126:u64 = call(v116,v118,v123,v124,v125,v125,v125) {"function":"f15"}
  v127:u64 = call(v117,v119,v123,v120,v121,v122,v125) {"function":"f18"}
  ret(v125)
end
fn f8(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = const() {"value":1}
  v6:u64 = const() {"value":41}
  v7:u64 = call(v0,v2,v5,v6,v4,v4,v4) {"function":"f14"}
  v8:bool = compare.eq(v7,v5)
  branch v8 b1(v0,v1,v2) b3(v0,v1,v2,v3,v4)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
block b3(v20:readbuf,v21:mutbuf,v22:mutbuf,v23:u64,v24:u64)
  v25:u64 = const() {"value":64}
  v26:bool = compare.lt(v24,v25)
  branch v26 b4(v20,v21,v22,v23,v24) b5(v20,v21,v22,v23,v24,v26)
block b4(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:u64)
  v39:u64 = const() {"value":8}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v29,v40)
  v42:u64 = const() {"value":0}
  v43:bool = compare.eq(v41,v42)
  jump b5(v27,v28,v29,v30,v31,v43)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:bool)
  branch v38 b6(v33,v34,v35,v36,v37) b7(v33,v34,v35)
block b6(v44:readbuf,v45:mutbuf,v46:mutbuf,v47:u64,v48:u64)
  v54:u64 = call(v46,v47) {"function":"f22"}
  v55:u64 = call(v44,v46,v54) {"function":"f23"}
  v56:u64 = const() {"value":1}
  v57:u64 = const() {"value":58}
  v58:u64 = const() {"value":0}
  v59:u64 = call(v44,v46,v56,v57,v58,v58,v58) {"function":"f15"}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  v61:u64 = buffer.load.u64.le(v46,v60)
  v62:u64 = call(v44,v46) {"function":"f12"}
  v63:u64 = const() {"value":3520}
  v64:bool = compare.ge(v55,v63)
  branch v64 b8(v44,v45,v46) b9(v44,v45,v46,v47,v48,v55,v61,v62)
block b7(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v487:u64 = call(v51) {"function":"f16"}
  v488:u64 = const() {"value":0}
  ret(v488)
block b8(v65:readbuf,v66:mutbuf,v67:mutbuf)
  v81:u64 = call(v67) {"function":"f16"}
  v82:u64 = const() {"value":0}
  ret(v82)
block b9(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64)
  v83:u64 = const() {"value":0}
  v84:bool = compare.eq(v76,v83)
  branch v84 b10(v73,v74,v75,v76,v77,v78,v79,v80) b11(v73,v74,v75,v76,v77,v78,v79,v80,v84)
block b10(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v103:u64 = const() {"value":128}
  v104:bool = compare.ne(v92,v103)
  branch v104 b13(v85,v86,v87,v88,v89,v90,v91,v92,v104) b12(v85,v86,v87,v88,v89,v90,v91,v92)
block b11(v94:readbuf,v95:mutbuf,v96:mutbuf,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:bool)
  branch v102 b16(v94,v95,v96) b17(v94,v95,v96,v97,v98,v99,v100,v101)
block b12(v105:readbuf,v106:mutbuf,v107:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64)
  v125:u64 = const() {"value":1}
  v126:bool = compare.gt(v109,v125)
  jump b13(v105,v106,v107,v108,v109,v110,v111,v112,v126)
block b13(v115:readbuf,v116:mutbuf,v117:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v124:bool)
  branch v124 b11(v115,v116,v117,v118,v119,v120,v121,v122,v124) b14(v115,v116,v117,v118,v119,v120,v121,v122)
block b14(v127:readbuf,v128:mutbuf,v129:mutbuf,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64)
  v147:u64 = const() {"value":0}
  v148:usize = int.cast(v147) {"mode":"wrap"}
  v149:u64 = buffer.load.u64.le(v129,v148)
  v150:u64 = int.sub.wrap(v149,v133)
  v151:u64 = int.add.wrap(v150,v131)
  v152:u64 = const() {"value":7}
  v153:bool = compare.ne(v151,v152)
  jump b11(v127,v128,v129,v130,v131,v132,v133,v134,v153)
block b16(v154:readbuf,v155:mutbuf,v156:mutbuf)
  v170:u64 = call(v156) {"function":"f16"}
  v171:u64 = const() {"value":0}
  ret(v171)
block b17(v162:readbuf,v163:mutbuf,v164:mutbuf,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64)
  v172:u64 = const() {"value":26128}
  v173:u64 = const() {"value":8}
  v174:u64 = int.mul.wrap(v173,v167)
  v175:u64 = int.add.wrap(v172,v174)
  v176:usize = int.cast(v175) {"mode":"wrap"}
  _ = buffer.store.u64.le(v164,v176,v169)
  v177:u64 = const() {"value":0}
  v178:usize = int.cast(v177) {"mode":"wrap"}
  v179:u64 = buffer.load.u64.le(v164,v178)
  v180:u64 = int.sub.wrap(v179,v168)
  v181:usize = int.cast(v173) {"mode":"wrap"}
  v182:u64 = buffer.load.u64.le(v164,v181)
  v183:bool = compare.ne(v182,v177)
  branch v183 b18(v162,v163,v164) b19(v162,v163,v164,v165,v166,v167,v168,v180)
block b18(v184:readbuf,v185:mutbuf,v186:mutbuf)
  v202:u64 = const() {"value":0}
  ret(v202)
block b19(v193:readbuf,v194:mutbuf,v195:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64,v201:u64)
  v203:u64 = const() {"value":24592}
  v204:u64 = const() {"value":24}
  v205:u64 = int.mul.wrap(v204,v197)
  v206:u64 = int.add.wrap(v203,v205)
  v207:u64 = const() {"value":0}
  v208:bool = compare.eq(v196,v207)
  branch v208 b20(v193,v194,v195,v196,v197,v198,v199,v201,v206) b21(v193,v194,v195,v196,v197,v198,v199,v201,v206)
block b20(v209:readbuf,v210:mutbuf,v211:mutbuf,v212:u64,v213:u64,v214:u64,v215:u64,v217:u64,v218:u64)
  v229:u64 = const() {"value":0}
  jump b22(v209,v210,v211,v212,v213,v214,v215,v217,v218,v229)
block b21(v219:readbuf,v220:mutbuf,v221:mutbuf,v222:u64,v223:u64,v224:u64,v225:u64,v227:u64,v228:u64)
  v304:u64 = const() {"value":32}
  v305:usize = int.cast(v304) {"mode":"wrap"}
  v306:u64 = buffer.load.u64.le(v221,v305)
  v307:u64 = const() {"value":1}
  v308:bool = compare.eq(v306,v307)
  branch v308 b27(v219,v220,v221,v222,v223,v224,v225,v227,v228) b37(v219,v220,v221,v222,v223,v224)
block b22(v230:readbuf,v231:mutbuf,v232:mutbuf,v233:u64,v234:u64,v235:u64,v236:u64,v238:u64,v239:u64,v240:u64)
  v241:bool = compare.lt(v240,v234)
  branch v241 b23(v230,v231,v232,v233,v234,v235,v236,v238,v239,v240) b24(v230,v231,v232,v233,v234,v235,v236,v238,v239)
block b23(v242:readbuf,v243:mutbuf,v244:mutbuf,v245:u64,v246:u64,v247:u64,v248:u64,v250:u64,v251:u64,v252:u64)
  v264:u64 = const() {"value":24592}
  v265:u64 = const() {"value":24}
  v266:u64 = int.mul.wrap(v265,v252)
  v267:u64 = int.add.wrap(v264,v266)
  v268:usize = int.cast(v267) {"mode":"wrap"}
  v269:u64 = buffer.load.u64.le(v244,v268)
  v270:bool = compare.eq(v269,v247)
  branch v270 b25(v242,v243,v244) b26(v242,v243,v244,v245,v246,v247,v248,v250,v251,v252)
block b24(v253:readbuf,v254:mutbuf,v255:mutbuf,v256:u64,v257:u64,v258:u64,v259:u64,v261:u64,v262:u64)
  v297:usize = int.cast(v262) {"mode":"wrap"}
  _ = buffer.store.u64.le(v255,v297,v258)
  v298:u64 = const() {"value":8}
  v299:u64 = int.add.wrap(v262,v298)
  v300:usize = int.cast(v299) {"mode":"wrap"}
  _ = buffer.store.u64.le(v255,v300,v259)
  v301:u64 = const() {"value":16}
  v302:u64 = int.add.wrap(v262,v301)
  v303:usize = int.cast(v302) {"mode":"wrap"}
  _ = buffer.store.u64.le(v255,v303,v261)
  jump b38(v253,v254,v255,v256,v257)
block b25(v271:readbuf,v272:mutbuf,v273:mutbuf)
  v293:u64 = call(v273) {"function":"f16"}
  v294:u64 = const() {"value":0}
  ret(v294)
block b26(v282:readbuf,v283:mutbuf,v284:mutbuf,v285:u64,v286:u64,v287:u64,v288:u64,v290:u64,v291:u64,v292:u64)
  v295:u64 = const() {"value":1}
  v296:u64 = int.add.wrap(v292,v295)
  jump b22(v282,v283,v284,v285,v286,v287,v288,v290,v291,v296)
block b27(v309:readbuf,v310:mutbuf,v311:mutbuf,v312:u64,v313:u64,v314:u64,v315:u64,v317:u64,v318:u64)
  v329:u64 = const() {"value":24584}
  v330:usize = int.cast(v329) {"mode":"wrap"}
  v331:u64 = buffer.load.u64.le(v311,v330)
  v332:bool = compare.ge(v313,v331)
  branch v332 b29(v309,v310,v311) b30(v309,v310,v311,v312,v313,v314,v315,v317,v318)
block b29(v333:readbuf,v334:mutbuf,v335:mutbuf)
  v353:u64 = call(v335) {"function":"f16"}
  v354:u64 = const() {"value":0}
  ret(v354)
block b30(v343:readbuf,v344:mutbuf,v345:mutbuf,v346:u64,v347:u64,v348:u64,v349:u64,v351:u64,v352:u64)
  v355:usize = int.cast(v352) {"mode":"wrap"}
  v356:u64 = buffer.load.u64.le(v345,v355)
  v357:bool = compare.ne(v356,v348)
  branch v357 b32(v343,v344,v345,v346,v347,v348,v349,v351,v352,v357) b31(v343,v344,v345,v346,v347,v348,v349,v351,v352)
block b31(v358:readbuf,v359:mutbuf,v360:mutbuf,v361:u64,v362:u64,v363:u64,v364:u64,v366:u64,v367:u64)
  v380:u64 = const() {"value":16}
  v381:u64 = int.add.wrap(v367,v380)
  v382:usize = int.cast(v381) {"mode":"wrap"}
  v383:u64 = buffer.load.u64.le(v360,v382)
  v384:bool = compare.ne(v383,v366)
  jump b32(v358,v359,v360,v361,v362,v363,v364,v366,v367,v384)
block b32(v369:readbuf,v370:mutbuf,v371:mutbuf,v372:u64,v373:u64,v374:u64,v375:u64,v377:u64,v378:u64,v379:bool)
  branch v379 b33(v369,v370,v371) b34(v369,v370,v371,v372,v373,v374,v375,v377,v378)
block b33(v385:readbuf,v386:mutbuf,v387:mutbuf)
  v405:u64 = call(v387) {"function":"f16"}
  v406:u64 = const() {"value":0}
  ret(v406)
block b34(v395:readbuf,v396:mutbuf,v397:mutbuf,v398:u64,v399:u64,v400:u64,v401:u64,v403:u64,v404:u64)
  v407:u64 = const() {"value":8}
  v408:u64 = int.add.wrap(v404,v407)
  v409:usize = int.cast(v408) {"mode":"wrap"}
  v410:u64 = buffer.load.u64.le(v397,v409)
  v411:u64 = call(v395,v401,v410,v403) {"function":"f20"}
  v412:u64 = const() {"value":0}
  v413:bool = compare.eq(v411,v412)
  branch v413 b35(v395,v396,v397) b37(v395,v396,v397,v398,v399,v400)
block b35(v414:readbuf,v415:mutbuf,v416:mutbuf)
  v434:u64 = call(v416) {"function":"f16"}
  v435:u64 = const() {"value":0}
  ret(v435)
block b37(v436:readbuf,v437:mutbuf,v438:mutbuf,v439:u64,v440:u64,v441:u64)
  v446:u64 = call(v437,v438,v441) {"function":"f17"}
  jump b38(v436,v437,v438,v439,v440)
block b38(v447:readbuf,v448:mutbuf,v449:mutbuf,v450:u64,v451:u64)
  v457:u64 = const() {"value":1}
  v458:u64 = int.add.wrap(v451,v457)
  v459:u64 = const() {"value":41}
  v460:u64 = const() {"value":0}
  v461:u64 = call(v447,v449,v457,v459,v460,v460,v460) {"function":"f14"}
  v462:bool = compare.eq(v461,v457)
  branch v462 b39(v447,v448,v449,v458) b40(v447,v448,v449,v450,v458)
block b39(v463:readbuf,v464:mutbuf,v465:mutbuf,v467:u64)
  ret(v467)
block b40(v473:readbuf,v474:mutbuf,v475:mutbuf,v476:u64,v477:u64)
  v483:u64 = const() {"value":1}
  v484:u64 = const() {"value":44}
  v485:u64 = const() {"value":0}
  v486:u64 = call(v473,v475,v483,v484,v485,v485,v485) {"function":"f15"}
  jump b3(v473,v474,v475,v476,v477)
end
fn f9(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":1}
  v5:u64 = const() {"value":41}
  v6:u64 = call(v0,v2,v4,v5,v3,v3,v3) {"function":"f14"}
  v7:bool = compare.eq(v6,v4)
  branch v7 b1(v0,v1,v2) b3(v0,v1,v2,v3)
block b1(v8:readbuf,v9:mutbuf,v10:mutbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
block b3(v17:readbuf,v18:mutbuf,v19:mutbuf,v20:u64)
  v21:u64 = const() {"value":64}
  v22:bool = compare.lt(v20,v21)
  branch v22 b4(v17,v18,v19,v20) b5(v17,v18,v19,v20,v22)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64)
  v33:u64 = const() {"value":8}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u64 = buffer.load.u64.le(v25,v34)
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  jump b5(v23,v24,v25,v26,v37)
block b5(v28:readbuf,v29:mutbuf,v30:mutbuf,v31:u64,v32:bool)
  branch v32 b6(v28,v29,v30,v31) b7(v28,v29,v30)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64)
  v46:u64 = const() {"value":0}
  v47:u64 = call(v38,v40,v46) {"function":"f23"}
  v48:u64 = call(v39,v40,v47) {"function":"f17"}
  v49:u64 = const() {"value":1}
  v50:u64 = int.add.wrap(v41,v49)
  v51:u64 = const() {"value":41}
  v52:u64 = call(v38,v40,v49,v51,v46,v46,v46) {"function":"f14"}
  v53:bool = compare.eq(v52,v49)
  branch v53 b8(v38,v39,v40,v50) b9(v38,v39,v40,v50)
block b7(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v66:u64 = call(v44) {"function":"f16"}
  v67:u64 = const() {"value":0}
  ret(v67)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64)
  ret(v57)
block b9(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64)
  v62:u64 = const() {"value":1}
  v63:u64 = const() {"value":44}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v58,v60,v62,v63,v64,v64,v64) {"function":"f15"}
  jump b3(v58,v59,v60,v61)
end
fn f10(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":5}
  v5:u64 = const() {"value":176772375922}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v0,v2,v4,v5,v6,v6,v6) {"function":"f14"}
  v8:u64 = const() {"value":1}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1,v2,v3) b2(v0,v1,v2,v3)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf,v13:u64)
  v18:u64 = const() {"value":3}
  v19:u64 = const() {"value":0}
  v20:u64 = call(v11,v13,v18,v19,v19,v19,v19) {"function":"f18"}
  jump b12(v10,v11,v12)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64)
  v21:u64 = const() {"value":4}
  v22:u64 = const() {"value":678716786}
  v23:u64 = const() {"value":0}
  v24:u64 = call(v14,v16,v21,v22,v23,v23,v23) {"function":"f14"}
  v25:u64 = const() {"value":1}
  v26:bool = compare.eq(v24,v25)
  branch v26 b3(v14,v15,v16,v17) b4(v14,v15,v16,v17)
block b3(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64)
  v35:u64 = const() {"value":0}
  v36:u64 = call(v27,v29,v35) {"function":"f23"}
  v37:u64 = call(v28,v29,v36) {"function":"f17"}
  v38:u64 = const() {"value":1}
  v39:u64 = const() {"value":41}
  v40:u64 = call(v27,v29,v38,v39,v35,v35,v35) {"function":"f15"}
  v41:u64 = const() {"value":3}
  v42:u64 = call(v28,v30,v41,v35,v35,v35,v38) {"function":"f18"}
  jump b12(v27,v28,v29)
block b4(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64)
  v43:u64 = const() {"value":5}
  v44:u64 = const() {"value":139325175146}
  v45:u64 = const() {"value":0}
  v46:u64 = call(v31,v33,v43,v44,v45,v45,v45) {"function":"f14"}
  v47:u64 = const() {"value":1}
  v48:bool = compare.eq(v46,v47)
  branch v48 b5(v31,v32,v33,v34) b6(v31,v32,v33,v34)
block b5(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64)
  v57:u64 = call(v49,v51) {"function":"f24"}
  v58:u64 = const() {"value":1}
  v59:u64 = const() {"value":40}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v49,v51,v58,v59,v60,v60,v60) {"function":"f15"}
  v62:u64 = call(v49,v50,v51) {"function":"f9"}
  v63:u64 = const() {"value":4}
  v64:u64 = call(v50,v52,v63,v57,v60,v60,v62) {"function":"f18"}
  jump b12(v49,v50,v51)
block b6(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64)
  v65:u64 = const() {"value":7}
  v66:u64 = const() {"value":9121975517672034}
  v67:u64 = const() {"value":0}
  v68:u64 = call(v53,v55,v65,v66,v67,v67,v67) {"function":"f14"}
  v69:u64 = const() {"value":1}
  v70:bool = compare.eq(v68,v69)
  branch v70 b7(v53,v54,v55,v56) b8(v53,v54,v55,v56)
block b7(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:u64)
  v79:u64 = const() {"value":0}
  v80:u64 = call(v71,v73,v79) {"function":"f23"}
  v81:u64 = call(v72,v73,v80) {"function":"f17"}
  v82:u64 = const() {"value":1}
  v83:u64 = const() {"value":32}
  v84:u64 = call(v71,v73,v82,v83,v79,v79,v79) {"function":"f15"}
  v85:u64 = call(v71,v73) {"function":"f24"}
  v86:u64 = const() {"value":40}
  v87:u64 = call(v71,v73,v82,v86,v79,v79,v79) {"function":"f15"}
  v88:u64 = call(v71,v72,v73) {"function":"f9"}
  v89:u64 = call(v71,v73,v82,v83,v79,v79,v79) {"function":"f15"}
  v90:u64 = call(v71,v73) {"function":"f24"}
  v91:u64 = call(v71,v73,v82,v86,v79,v79,v79) {"function":"f15"}
  v92:u64 = call(v71,v72,v73) {"function":"f9"}
  v93:u64 = const() {"value":5}
  v94:u64 = int.add.wrap(v88,v92)
  v95:u64 = int.add.wrap(v94,v82)
  v96:u64 = call(v72,v74,v93,v85,v90,v88,v95) {"function":"f18"}
  jump b12(v71,v72,v73)
block b8(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64)
  v97:u64 = call(v75,v76,v77,v78) {"function":"f11"}
  jump b12(v75,v76,v77)
block b12(v110:readbuf,v111:mutbuf,v112:mutbuf)
  v114:u64 = const() {"value":0}
  ret(v114)
end
fn f11(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = const() {"value":1}
  v6:u64 = const() {"value":95}
  v7:u64 = call(v0,v2,v5,v6,v4,v4,v4) {"function":"f14"}
  v8:bool = compare.eq(v7,v4)
  branch v8 b1(v0,v1,v2,v3) b3(v0,v1,v2,v3,v4,v4)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u64)
  v21:u64 = const() {"value":1}
  v22:u64 = call(v9,v11,v21) {"function":"f23"}
  v23:u64 = const() {"value":58}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v9,v11,v21,v23,v24,v24,v24) {"function":"f15"}
  v26:u64 = call(v9,v11) {"function":"f12"}
  jump b3(v9,v10,v11,v12,v22,v26)
block b3(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64)
  v33:u64 = const() {"value":3}
  v34:u64 = const() {"value":2112800}
  v35:u64 = const() {"value":0}
  v36:u64 = call(v27,v29,v33,v34,v35,v35,v35) {"function":"f15"}
  v37:u64 = call(v27,v29) {"function":"f27"}
  v38:u64 = call(v27,v28,v29) {"function":"f9"}
  v39:u64 = const() {"value":6}
  v40:bool = compare.eq(v37,v39)
  branch v40 b4(v27,v28,v29,v30,v31,v32,v37,v38,v35) b5(v27,v28,v29,v30,v31,v32,v37,v38,v35)
block b4(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v59:u64 = const() {"value":10}
  v60:u64 = const() {"value":7310868735955467040}
  v61:u64 = const() {"value":14882}
  v62:u64 = const() {"value":0}
  v63:u64 = call(v41,v43,v59,v60,v61,v62,v62) {"function":"f15"}
  v64:u64 = const() {"value":4}
  v65:u64 = const() {"value":1702195828}
  v66:u64 = call(v41,v43,v64,v65,v62,v62,v62) {"function":"f14"}
  v67:u64 = const() {"value":1}
  v68:bool = compare.eq(v66,v67)
  branch v68 b6(v41,v42,v43,v44,v45,v46,v47,v48) b7(v41,v42,v43,v44,v45,v46,v47,v48,v49)
block b5(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64)
  v226:u64 = const() {"value":7}
  v227:bool = compare.eq(v56,v226)
  branch v227 b19(v50,v51,v52,v53,v54,v55,v56,v57,v58) b20(v50,v51,v52,v53,v54,v55,v56,v57,v58)
block b6(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64)
  v87:u64 = const() {"value":1}
  jump b18(v69,v70,v71,v72,v73,v74,v75,v76,v87)
block b7(v78:readbuf,v79:mutbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64)
  v88:u64 = const() {"value":5}
  v89:u64 = const() {"value":435728179558}
  v90:u64 = const() {"value":0}
  v91:u64 = call(v78,v80,v88,v89,v90,v90,v90) {"function":"f14"}
  v92:bool = compare.eq(v91,v90)
  branch v92 b8(v78,v79,v80,v81,v82,v83,v84,v85) b18(v78,v79,v80,v81,v82,v83,v84,v85,v86)
block b8(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64)
  v111:u64 = const() {"value":1}
  v112:u64 = const() {"value":45}
  v113:u64 = const() {"value":0}
  v114:u64 = call(v93,v95,v111,v112,v113,v113,v113) {"function":"f14"}
  v115:bool = compare.eq(v114,v111)
  branch v115 b10(v93,v94,v95,v96,v97,v98,v99,v100) b11(v93,v94,v95,v96,v97,v98,v99,v100)
block b10(v116:readbuf,v117:mutbuf,v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64)
  v134:u64 = call(v116,v118) {"function":"f13"}
  v135:u64 = const() {"value":65}
  v136:bool = compare.ne(v121,v135)
  v137:u64 = const() {"value":0}
  v138:bool = compare.eq(v134,v137)
  v139:bool = bool.or(v136,v138)
  v140:u64 = const() {"value":9223372036854775808}
  v141:bool = compare.gt(v134,v140)
  v142:bool = bool.or(v139,v141)
  branch v142 b12(v116,v117,v118) b13(v116,v117,v118,v119,v120,v121,v122,v123,v134)
block b11(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64)
  v169:u64 = call(v125,v127) {"function":"f13"}
  v170:u64 = const() {"value":65}
  v171:bool = compare.eq(v130,v170)
  v172:u64 = const() {"value":9223372036854775808}
  v173:bool = compare.ge(v169,v172)
  v174:bool = bool.and(v171,v173)
  branch v174 b14(v125,v126,v127) b18(v125,v126,v127,v128,v129,v130,v131,v132,v169)
block b12(v143:readbuf,v144:mutbuf,v145:mutbuf)
  v163:u64 = call(v145) {"function":"f16"}
  v164:u64 = const() {"value":0}
  ret(v164)
block b13(v153:readbuf,v154:mutbuf,v155:mutbuf,v156:u64,v157:u64,v158:u64,v159:u64,v160:u64,v162:u64)
  v165:u64 = const() {"value":18446744073709551615}
  v166:u64 = int.sub.wrap(v165,v162)
  v167:u64 = const() {"value":1}
  v168:u64 = int.add.wrap(v166,v167)
  jump b18(v153,v154,v155,v156,v157,v158,v159,v160,v168)
block b14(v175:readbuf,v176:mutbuf,v177:mutbuf)
  v193:u64 = call(v177) {"function":"f16"}
  v194:u64 = const() {"value":0}
  ret(v194)
block b18(v213:readbuf,v214:mutbuf,v215:mutbuf,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64)
  v222:u64 = const() {"value":1}
  v223:u64 = const() {"value":125}
  v224:u64 = const() {"value":0}
  v225:u64 = call(v213,v215,v222,v223,v224,v224,v224) {"function":"f15"}
  jump b25(v213,v214,v215,v216,v217,v218,v219,v220,v221)
block b19(v228:readbuf,v229:mutbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64)
  v246:u64 = const() {"value":16}
  v247:u64 = const() {"value":2478497599672449824}
  v248:u64 = const() {"value":9016892967783703098}
  v249:u64 = const() {"value":0}
  v250:u64 = call(v228,v230,v246,v247,v248,v249,v249) {"function":"f15"}
  jump b25(v228,v229,v230,v231,v232,v233,v234,v235,v236)
block b20(v237:readbuf,v238:mutbuf,v239:mutbuf,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64)
  v251:u64 = const() {"value":13}
  v252:bool = compare.eq(v243,v251)
  branch v252 b21(v237,v238,v239,v240,v241,v242,v243,v244) b25(v237,v238,v239,v240,v241,v242,v243,v244,v245)
block b21(v253:readbuf,v254:mutbuf,v255:mutbuf,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64)
  v271:u64 = const() {"value":15}
  v272:u64 = const() {"value":8386668381597760288}
  v273:u64 = const() {"value":28748080705597289}
  v274:u64 = const() {"value":0}
  v275:u64 = call(v253,v255,v271,v272,v273,v274,v274) {"function":"f15"}
  v276:u64 = call(v253,v255) {"function":"f13"}
  v277:u64 = const() {"value":2}
  v278:u64 = const() {"value":32034}
  v279:u64 = call(v253,v255,v277,v278,v274,v274,v274) {"function":"f15"}
  jump b25(v253,v254,v255,v256,v257,v258,v259,v260,v276)
block b25(v298:readbuf,v299:mutbuf,v300:mutbuf,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64,v306:u64)
  v307:u64 = const() {"value":8}
  v308:usize = int.cast(v307) {"mode":"wrap"}
  v309:u64 = buffer.load.u64.le(v300,v308)
  v310:u64 = const() {"value":0}
  v311:bool = compare.ne(v309,v310)
  branch v311 b27(v298,v299,v300,v301,v302,v303,v304,v305,v306,v311) b26(v298,v299,v300,v301,v302,v303,v304,v305,v306)
block b26(v312:readbuf,v313:mutbuf,v314:mutbuf,v315:u64,v316:u64,v317:u64,v318:u64,v319:u64,v320:u64)
  v332:u64 = const() {"value":3520}
  v333:bool = compare.ge(v316,v332)
  jump b27(v312,v313,v314,v315,v316,v317,v318,v319,v320,v333)
block b27(v322:readbuf,v323:mutbuf,v324:mutbuf,v325:u64,v326:u64,v327:u64,v328:u64,v329:u64,v330:u64,v331:bool)
  branch v331 b28(v322,v323,v324) b29(v322,v323,v324,v325,v326,v327,v328,v329,v330)
block b28(v334:readbuf,v335:mutbuf,v336:mutbuf)
  v352:u64 = call(v336) {"function":"f16"}
  v353:u64 = const() {"value":0}
  ret(v353)
block b29(v343:readbuf,v344:mutbuf,v345:mutbuf,v346:u64,v347:u64,v348:u64,v349:u64,v350:u64,v351:u64)
  v354:u64 = const() {"value":0}
  v355:bool = compare.ne(v350,v354)
  branch v355 b30(v343,v344,v345,v346,v347,v348,v349,v350,v351) b42(v343,v344,v345,v346,v347,v348,v349,v350,v351)
block b30(v356:readbuf,v357:mutbuf,v358:mutbuf,v359:u64,v360:u64,v361:u64,v362:u64,v363:u64,v364:u64)
  v374:u64 = const() {"value":40}
  v375:u64 = int.add.wrap(v359,v374)
  v376:usize = int.cast(v375) {"mode":"wrap"}
  v377:u64 = buffer.load.u64.le(v357,v376)
  v378:u64 = const() {"value":3520}
  v379:bool = compare.ge(v377,v378)
  branch v379 b32(v356,v357,v358) b33(v356,v357,v358,v359,v360,v361,v362,v363,v364,v377)
block b32(v380:readbuf,v381:mutbuf,v382:mutbuf)
  v400:u64 = call(v382) {"function":"f16"}
  v401:u64 = const() {"value":0}
  ret(v401)
block b33(v390:readbuf,v391:mutbuf,v392:mutbuf,v393:u64,v394:u64,v395:u64,v396:u64,v397:u64,v398:u64,v399:u64)
  v402:u64 = const() {"value":26128}
  v403:u64 = const() {"value":8}
  v404:u64 = int.mul.wrap(v403,v399)
  v405:u64 = int.add.wrap(v402,v404)
  v406:usize = int.cast(v405) {"mode":"wrap"}
  v407:u64 = buffer.load.u64.le(v392,v406)
  v408:u64 = const() {"value":65}
  v409:bool = compare.eq(v407,v408)
  branch v409 b34(v390,v391,v392,v393,v394,v395,v396,v397,v398) b42(v390,v391,v392,v393,v394,v395,v396,v397,v398)
block b34(v410:readbuf,v411:mutbuf,v412:mutbuf,v413:u64,v414:u64,v415:u64,v416:u64,v417:u64,v418:u64)
  v430:u64 = const() {"value":27}
  v431:bool = compare.ge(v416,v430)
  v432:u64 = const() {"value":30}
  v433:bool = compare.le(v416,v432)
  v434:bool = bool.and(v431,v433)
  branch v434 b36(v410,v411,v412,v413,v414,v415,v416,v417,v418) b37(v410,v411,v412,v413,v414,v415,v416,v417,v418)
block b36(v435:readbuf,v436:mutbuf,v437:mutbuf,v438:u64,v439:u64,v440:u64,v441:u64,v442:u64,v443:u64)
  v455:u64 = const() {"value":17}
  v456:u64 = int.add.wrap(v441,v455)
  jump b42(v435,v436,v437,v438,v439,v440,v456,v442,v443)
block b37(v445:readbuf,v446:mutbuf,v447:mutbuf,v448:u64,v449:u64,v450:u64,v451:u64,v452:u64,v453:u64)
  v457:u64 = const() {"value":25}
  v458:bool = compare.ne(v451,v457)
  v459:u64 = const() {"value":26}
  v460:bool = compare.ne(v451,v459)
  v461:bool = bool.and(v458,v460)
  v462:u64 = const() {"value":7}
  v463:bool = compare.ne(v451,v462)
  v464:bool = bool.and(v461,v463)
  branch v464 b38(v445,v446,v447) b42(v445,v446,v447,v448,v449,v450,v451,v452,v453)
block b38(v465:readbuf,v466:mutbuf,v467:mutbuf)
  v485:u64 = call(v467) {"function":"f16"}
  v486:u64 = const() {"value":0}
  ret(v486)
block b42(v507:readbuf,v508:mutbuf,v509:mutbuf,v510:u64,v511:u64,v512:u64,v513:u64,v514:u64,v515:u64)
  v516:u64 = const() {"value":0}
  v517:bool = compare.ne(v512,v516)
  branch v517 b43(v507,v508,v509,v510,v511,v512,v513,v514,v515) b45(v507,v508,v509,v510,v511,v512,v513,v514,v515)
block b43(v518:readbuf,v519:mutbuf,v520:mutbuf,v521:u64,v522:u64,v523:u64,v524:u64,v525:u64,v526:u64)
  v536:u64 = const() {"value":26128}
  v537:u64 = const() {"value":8}
  v538:u64 = int.mul.wrap(v537,v522)
  v539:u64 = int.add.wrap(v536,v538)
  v540:usize = int.cast(v539) {"mode":"wrap"}
  _ = buffer.store.u64.le(v520,v540,v523)
  jump b45(v518,v519,v520,v521,v522,v523,v524,v525,v526)
block b45(v541:readbuf,v542:mutbuf,v543:mutbuf,v544:u64,v545:u64,v546:u64,v547:u64,v548:u64,v549:u64)
  v550:u64 = const() {"value":65}
  v551:bool = compare.eq(v546,v550)
  branch v551 b46(v541,v542,v543,v544,v545,v547,v548,v549) b50(v541,v542,v543,v544,v545,v546,v547,v548,v549)
block b46(v552:readbuf,v553:mutbuf,v554:mutbuf,v555:u64,v556:u64,v558:u64,v559:u64,v560:u64)
  v570:u64 = const() {"value":6}
  v571:bool = compare.ne(v558,v570)
  v572:u64 = const() {"value":7}
  v573:bool = compare.ne(v558,v572)
  v574:bool = bool.and(v571,v573)
  v575:u64 = const() {"value":14}
  v576:bool = compare.ne(v558,v575)
  v577:bool = bool.and(v574,v576)
  branch v577 b48(v552,v553,v554) b49(v552,v553,v554,v555,v556,v558,v559,v560)
block b48(v578:readbuf,v579:mutbuf,v580:mutbuf)
  v596:u64 = call(v580) {"function":"f16"}
  v597:u64 = const() {"value":0}
  ret(v597)
block b49(v587:readbuf,v588:mutbuf,v589:mutbuf,v590:u64,v591:u64,v593:u64,v594:u64,v595:u64)
  v598:u64 = const() {"value":64}
  jump b50(v587,v588,v589,v590,v591,v598,v593,v594,v595)
block b50(v599:readbuf,v600:mutbuf,v601:mutbuf,v602:u64,v603:u64,v604:u64,v605:u64,v606:u64,v607:u64)
  v608:u64 = call(v600,v602,v605,v603,v607,v604,v606) {"function":"f18"}
  v609:u64 = const() {"value":0}
  ret(v609)
end
fn f12(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":3}
  v3:u64 = const() {"value":3421801}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4,v4) {"function":"f14"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:readbuf,v9:mutbuf)
  v12:u64 = const() {"value":65}
  ret(v12)
block b2(v10:readbuf,v11:mutbuf)
  v13:u64 = const() {"value":7}
  v14:u64 = const() {"value":28839513075836274}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v10,v11,v13,v14,v15,v15,v15) {"function":"f14"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v16,v17)
  branch v18 b3(v10,v11) b4(v10,v11)
block b3(v19:readbuf,v20:mutbuf)
  v23:u64 = const() {"value":128}
  ret(v23)
block b4(v21:readbuf,v22:mutbuf)
  v24:u64 = const() {"value":6}
  v25:u64 = const() {"value":112654349006189}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v21,v22,v24,v25,v26,v26,v26) {"function":"f14"}
  v28:u64 = const() {"value":1}
  v29:bool = compare.eq(v27,v28)
  branch v29 b5(v21,v22) b6(v21,v22)
block b5(v30:readbuf,v31:mutbuf)
  v34:u64 = const() {"value":128}
  ret(v34)
block b6(v32:readbuf,v33:mutbuf)
  v35:u64 = const() {"value":5}
  v36:u64 = const() {"value":435845428085}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v32,v33,v35,v36,v37,v37,v37) {"function":"f14"}
  v39:u64 = const() {"value":1}
  v40:bool = compare.eq(v38,v39)
  branch v40 b7(v32,v33) b8(v32,v33)
block b7(v41:readbuf,v42:mutbuf)
  v45:u64 = const() {"value":64}
  ret(v45)
block b8(v43:readbuf,v44:mutbuf)
  v46:u64 = const() {"value":3}
  v47:u64 = const() {"value":3421813}
  v48:u64 = const() {"value":0}
  v49:u64 = call(v43,v44,v46,v47,v48,v48,v48) {"function":"f14"}
  v50:u64 = const() {"value":1}
  v51:bool = compare.eq(v49,v50)
  branch v51 b9(v43,v44) b10(v43,v44)
block b9(v52:readbuf,v53:mutbuf)
  v56:u64 = const() {"value":64}
  ret(v56)
block b10(v54:readbuf,v55:mutbuf)
  v57:u64 = const() {"value":3}
  v58:u64 = const() {"value":3289973}
  v59:u64 = const() {"value":0}
  v60:u64 = call(v54,v55,v57,v58,v59,v59,v59) {"function":"f14"}
  v61:u64 = const() {"value":1}
  v62:bool = compare.eq(v60,v61)
  branch v62 b11(v54,v55) b12(v54,v55)
block b11(v63:readbuf,v64:mutbuf)
  v67:u64 = const() {"value":32}
  ret(v67)
block b12(v65:readbuf,v66:mutbuf)
  v68:u64 = const() {"value":2}
  v69:u64 = const() {"value":14453}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v65,v66,v68,v69,v70,v70,v70) {"function":"f14"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b13(v65,v66) b14(v65,v66)
block b13(v74:readbuf,v75:mutbuf)
  v78:u64 = const() {"value":8}
  ret(v78)
block b14(v76:readbuf,v77:mutbuf)
  v79:u64 = const() {"value":4}
  v80:u64 = const() {"value":1819242338}
  v81:u64 = const() {"value":0}
  v82:u64 = call(v76,v77,v79,v80,v81,v81,v81) {"function":"f14"}
  v83:u64 = const() {"value":1}
  v84:bool = compare.eq(v82,v83)
  branch v84 b15(v76,v77) b16(v76,v77)
block b15(v85:readbuf,v86:mutbuf)
  v89:u64 = const() {"value":1}
  ret(v89)
block b16(v87:readbuf,v88:mutbuf)
  v90:u64 = call(v88) {"function":"f16"}
  v91:u64 = const() {"value":0}
  ret(v91)
end
fn f13(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  jump b1(v0,v1,v4,v4,v2)
block b1(v5:readbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:usize = buffer.len(v5)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:bool = compare.lt(v8,v11)
  branch v12 b2(v5,v6,v7,v8,v9) b3(v5,v6)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:usize = int.cast(v16) {"mode":"wrap"}
  v24:u8 = buffer.load(v13,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":48}
  v27:bool = compare.lt(v25,v26)
  v28:u64 = const() {"value":57}
  v29:bool = compare.gt(v25,v28)
  v30:bool = bool.or(v27,v29)
  branch v30 b4(v13,v14,v15,v16,v17) b5(v13,v14,v15,v16,v17,v25)
block b3(v18:readbuf,v19:mutbuf)
  v98:u64 = call(v19) {"function":"f16"}
  v99:u64 = const() {"value":0}
  ret(v99)
block b4(v31:readbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v43:bool = compare.eq(v34,v33)
  branch v43 b6(v31,v32,v34,v35) b8(v31,v32,v34,v35)
block b5(v37:readbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v65:u64 = const() {"value":1844674407370955161}
  v66:bool = compare.gt(v41,v65)
  v67:bool = compare.eq(v41,v65)
  v68:u64 = const() {"value":53}
  v69:bool = compare.gt(v42,v68)
  v70:bool = bool.and(v67,v69)
  v71:bool = bool.or(v66,v70)
  v72:bool = compare.ne(v40,v39)
  v73:u64 = const() {"value":0}
  v74:bool = compare.eq(v41,v73)
  v75:bool = bool.and(v72,v74)
  v76:bool = bool.or(v71,v75)
  branch v76 b9(v37,v38) b10(v37,v38,v39,v40,v41,v42)
block b6(v44:readbuf,v45:mutbuf,v47:u64,v48:u64)
  v56:u64 = call(v45) {"function":"f16"}
  jump b8(v44,v45,v47,v48)
block b8(v57:readbuf,v58:mutbuf,v60:u64,v61:u64)
  v63:u64 = const() {"value":0}
  v64:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v58,v64,v60)
  ret(v61)
block b9(v77:readbuf,v78:mutbuf)
  v89:u64 = call(v78) {"function":"f16"}
  v90:u64 = const() {"value":0}
  ret(v90)
block b10(v83:readbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64)
  v91:u64 = const() {"value":10}
  v92:u64 = int.mul.wrap(v87,v91)
  v93:u64 = const() {"value":48}
  v94:u64 = int.sub.wrap(v88,v93)
  v95:u64 = int.add.wrap(v92,v94)
  v96:u64 = const() {"value":1}
  v97:u64 = int.add.wrap(v86,v96)
  jump b1(v83,v84,v85,v97,v95)
end
fn f14(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":0}
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v1,v8)
  v10:usize = buffer.len(v0)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:u64 = int.sub.wrap(v11,v9)
  v13:bool = compare.gt(v2,v12)
  branch v13 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5,v6,v9)
block b1(v14:readbuf,v15:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b2(v22:readbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64)
  v31:u64 = const() {"value":0}
  jump b3(v22,v23,v24,v26,v27,v28,v29,v31,v25)
block b3(v32:readbuf,v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64)
  v42:bool = compare.lt(v40,v34)
  branch v42 b4(v32,v33,v34,v36,v37,v38,v39,v40,v41) b5(v32,v33,v34,v39)
block b4(v43:readbuf,v44:mutbuf,v45:u64,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v63:u64 = const() {"value":8}
  v64:bool = compare.eq(v51,v63)
  v65:u64 = select(v64,v47,v52)
  v66:u64 = const() {"value":16}
  v67:bool = compare.eq(v51,v66)
  v68:u64 = select(v67,v48,v65)
  v69:u64 = const() {"value":24}
  v70:bool = compare.eq(v51,v69)
  v71:u64 = select(v70,v49,v68)
  v72:u64 = int.add.wrap(v50,v51)
  v73:usize = int.cast(v72) {"mode":"wrap"}
  v74:u8 = buffer.load(v43,v73)
  v75:u64 = int.cast(v74) {"mode":"wrap"}
  v76:u64 = const() {"value":255}
  v77:u64 = bit.and(v71,v76)
  v78:bool = compare.ne(v75,v77)
  branch v78 b6(v43,v44) b7(v43,v44,v45,v47,v48,v49,v50,v51,v71)
block b5(v53:readbuf,v54:mutbuf,v55:u64,v60:u64)
  v104:u64 = const() {"value":0}
  v105:u64 = int.add.wrap(v60,v55)
  v106:usize = int.cast(v104) {"mode":"wrap"}
  _ = buffer.store.u64.le(v54,v106,v105)
  v107:u64 = const() {"value":1}
  ret(v107)
block b6(v79:readbuf,v80:mutbuf)
  v99:u64 = const() {"value":0}
  ret(v99)
block b7(v89:readbuf,v90:mutbuf,v91:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v100:u64 = const() {"value":8}
  v101:u64 = int.shr.checked(v98,v100)
  v102:u64 = const() {"value":1}
  v103:u64 = int.add.wrap(v97,v102)
  jump b3(v89,v90,v91,v93,v94,v95,v96,v103,v101)
end
fn f15(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = call(v0,v1,v2,v3,v4,v5,v6) {"function":"f14"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1) b3(v0,v1)
block b1(v10:readbuf,v11:mutbuf)
  v24:u64 = call(v11) {"function":"f16"}
  jump b3(v10,v11)
block b3(v25:readbuf,v26:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
end
fn f16(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u64 = buffer.load.u64.le(v0,v2)
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0) b3(v0)
block b1(v6:mutbuf)
  v8:u64 = const() {"value":8}
  v9:u64 = const() {"value":4294967295}
  v10:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v6,v10,v9)
  jump b3(v6)
block b3(v11:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
end
fn f17(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":16}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v1,v4)
  v6:usize = buffer.len(v0)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:u64 = int.sub.wrap(v7,v5)
  v9:u64 = const() {"value":8}
  v10:bool = compare.lt(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1,v2,v5)
block b1(v11:mutbuf,v12:mutbuf)
  v19:u64 = const() {"value":8}
  v20:u64 = const() {"value":4294967294}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v12,v21,v20)
  v22:u64 = const() {"value":0}
  ret(v22)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64)
  v23:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v15,v23,v17)
  v24:u64 = const() {"value":16}
  v25:u64 = const() {"value":8}
  v26:u64 = int.add.wrap(v18,v25)
  v27:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v16,v27,v26)
  v28:u64 = const() {"value":0}
  ret(v28)
end
fn f18(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v7,v2)
  v8:u64 = const() {"value":8}
  v9:u64 = int.add.wrap(v1,v8)
  v10:usize = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v10,v3)
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v1,v11)
  v13:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v4)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v16,v5)
  v17:u64 = const() {"value":32}
  v18:u64 = int.add.wrap(v1,v17)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v19,v6)
  v20:u64 = const() {"value":0}
  ret(v20)
end
fn f19(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  jump b1(v0,v1,v4,v4)
block b1(v5:readbuf,v6:mutbuf,v7:u64,v8:u64)
  v9:usize = buffer.len(v5)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:bool = compare.lt(v8,v10)
  branch v11 b2(v5,v6,v7,v8) b3(v5,v6)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:usize = int.cast(v15) {"mode":"wrap"}
  v21:u8 = buffer.load(v12,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":65}
  v24:bool = compare.lt(v22,v23)
  v25:u64 = const() {"value":90}
  v26:bool = compare.gt(v22,v25)
  v27:bool = bool.or(v24,v26)
  v28:u64 = const() {"value":97}
  v29:bool = compare.lt(v22,v28)
  v30:u64 = const() {"value":122}
  v31:bool = compare.gt(v22,v30)
  v32:bool = bool.or(v29,v31)
  v33:bool = bool.and(v27,v32)
  v34:bool = compare.eq(v15,v14)
  v35:u64 = const() {"value":95}
  v36:bool = compare.ne(v22,v35)
  v37:u64 = const() {"value":48}
  v38:bool = compare.lt(v22,v37)
  v39:u64 = const() {"value":57}
  v40:bool = compare.gt(v22,v39)
  v41:bool = bool.or(v38,v40)
  v42:bool = bool.and(v36,v41)
  v43:bool = bool.or(v34,v42)
  v44:bool = bool.and(v33,v43)
  branch v44 b4(v12,v13,v14,v15) b5(v12,v13,v14,v15)
block b3(v16:readbuf,v17:mutbuf)
  v92:u64 = call(v17) {"function":"f16"}
  v93:u64 = const() {"value":0}
  ret(v93)
block b4(v45:readbuf,v46:mutbuf,v47:u64,v48:u64)
  v55:bool = compare.eq(v48,v47)
  branch v55 b6(v45,v46,v47,v48) b8(v45,v46,v47,v48)
block b5(v50:readbuf,v51:mutbuf,v52:u64,v53:u64)
  v75:u64 = int.sub.wrap(v53,v52)
  v76:u64 = const() {"value":63}
  v77:bool = compare.ge(v75,v76)
  branch v77 b9(v50,v51) b10(v50,v51,v52,v53)
block b6(v56:readbuf,v57:mutbuf,v58:u64,v59:u64)
  v66:u64 = call(v57) {"function":"f16"}
  jump b8(v56,v57,v58,v59)
block b8(v67:readbuf,v68:mutbuf,v69:u64,v70:u64)
  v72:u64 = const() {"value":0}
  v73:usize = int.cast(v72) {"mode":"wrap"}
  _ = buffer.store.u64.le(v68,v73,v70)
  v74:u64 = int.sub.wrap(v70,v69)
  ret(v74)
block b9(v78:readbuf,v79:mutbuf)
  v88:u64 = call(v79) {"function":"f16"}
  v89:u64 = const() {"value":0}
  ret(v89)
block b10(v83:readbuf,v84:mutbuf,v85:u64,v86:u64)
  v90:u64 = const() {"value":1}
  v91:u64 = int.add.wrap(v86,v90)
  jump b1(v83,v84,v85,v91)
end
fn f20(v0:readbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:readbuf,v6:u64,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5)
block b2(v11:readbuf,v12:u64,v13:u64,v14:u64,v15:u64)
  v21:u64 = int.add.wrap(v12,v15)
  v22:usize = int.cast(v21) {"mode":"wrap"}
  v23:u8 = buffer.load(v11,v22)
  v24:u64 = int.cast(v23) {"mode":"wrap"}
  v25:u64 = int.add.wrap(v13,v15)
  v26:usize = int.cast(v25) {"mode":"wrap"}
  v27:u8 = buffer.load(v11,v26)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:bool = compare.ne(v24,v28)
  branch v29 b4(v11) b5(v11,v12,v13,v14,v15)
block b3(v16:readbuf)
  v43:u64 = const() {"value":1}
  ret(v43)
block b4(v30:readbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b5(v35:readbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v41:u64 = const() {"value":1}
  v42:u64 = int.add.wrap(v39,v41)
  jump b1(v35,v36,v37,v38,v42)
end
fn f21(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v1,v6)
  v8:u64 = call(v0,v1) {"function":"f19"}
  v9:bool = compare.eq(v8,v5)
  branch v9 b1(v0,v1) b2(v0,v1,v2,v3,v4,v7,v8)
block b1(v10:readbuf,v11:mutbuf)
  v24:u64 = const() {"value":0}
  ret(v24)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64)
  v25:usize = int.cast(v19) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v18,v25)
  v27:u64 = const() {"value":0}
  jump b3(v17,v18,v19,v20,v21,v22,v23,v26,v27)
block b3(v28:readbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v37:bool = compare.lt(v36,v35)
  branch v37 b4(v28,v29,v30,v31,v32,v33,v34,v35,v36) b5(v28,v29,v30,v31,v32,v33,v34,v35)
block b4(v38:readbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64)
  v56:u64 = const() {"value":8}
  v57:u64 = int.add.wrap(v40,v56)
  v58:u64 = const() {"value":16}
  v59:u64 = int.mul.wrap(v46,v58)
  v60:u64 = int.add.wrap(v57,v59)
  v61:u64 = int.add.wrap(v60,v56)
  v62:usize = int.cast(v61) {"mode":"wrap"}
  v63:u64 = buffer.load.u64.le(v39,v62)
  v64:bool = compare.eq(v63,v44)
  branch v64 b6(v38,v39,v40,v41,v42,v43,v44,v45,v46,v60) b7(v38,v39,v40,v41,v42,v43,v44,v45,v46,v64)
block b5(v47:readbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64)
  v147:u64 = const() {"value":0}
  v148:bool = compare.eq(v51,v147)
  v149:bool = compare.ge(v54,v50)
  v150:bool = bool.or(v148,v149)
  branch v150 b13(v47,v48) b14(v47,v48,v49,v52,v53,v54)
block b6(v65:readbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64)
  v87:usize = int.cast(v74) {"mode":"wrap"}
  v88:u64 = buffer.load.u64.le(v66,v87)
  v89:u64 = call(v65,v70,v88,v71) {"function":"f20"}
  v90:u64 = const() {"value":0}
  v91:bool = compare.ne(v89,v90)
  jump b7(v65,v66,v67,v68,v69,v70,v71,v72,v73,v91)
block b7(v76:readbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v86:bool)
  branch v86 b8(v76,v77,v80,v84) b9(v76,v77,v78,v79,v80,v81,v82,v83,v84)
block b8(v92:readbuf,v93:mutbuf,v96:u64,v100:u64)
  v112:u64 = const() {"value":1}
  v113:bool = compare.eq(v96,v112)
  branch v113 b10(v92,v93,v100) b12(v92,v93,v100)
block b9(v102:readbuf,v103:mutbuf,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64)
  v145:u64 = const() {"value":1}
  v146:u64 = int.add.wrap(v110,v145)
  jump b3(v102,v103,v104,v105,v106,v107,v108,v109,v146)
block b10(v114:readbuf,v115:mutbuf,v122:u64)
  v134:u64 = call(v115) {"function":"f16"}
  jump b12(v114,v115,v122)
block b12(v135:readbuf,v136:mutbuf,v143:u64)
  ret(v143)
block b13(v151:readbuf,v152:mutbuf)
  v169:u64 = call(v152) {"function":"f16"}
  v170:u64 = const() {"value":0}
  ret(v170)
block b14(v160:readbuf,v161:mutbuf,v162:u64,v165:u64,v166:u64,v167:u64)
  v171:u64 = const() {"value":1}
  v172:u64 = int.add.wrap(v167,v171)
  v173:usize = int.cast(v162) {"mode":"wrap"}
  _ = buffer.store.u64.le(v161,v173,v172)
  v174:u64 = const() {"value":8}
  v175:u64 = int.add.wrap(v162,v174)
  v176:u64 = const() {"value":16}
  v177:u64 = int.mul.wrap(v167,v176)
  v178:u64 = int.add.wrap(v175,v177)
  v179:usize = int.cast(v178) {"mode":"wrap"}
  _ = buffer.store.u64.le(v161,v179,v165)
  v180:u64 = int.add.wrap(v162,v176)
  v181:u64 = int.add.wrap(v180,v177)
  v182:usize = int.cast(v181) {"mode":"wrap"}
  _ = buffer.store.u64.le(v161,v182,v166)
  ret(v167)
end
fn f22(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v3)
block b1(v4:mutbuf)
  v10:u64 = const() {"value":32}
  v11:usize = int.cast(v10) {"mode":"wrap"}
  v12:u64 = buffer.load.u64.le(v4,v11)
  v13:u64 = const() {"value":1}
  v14:bool = compare.eq(v12,v13)
  jump b2(v4,v14)
block b2(v7:mutbuf,v9:bool)
  v15:u64 = const() {"value":0}
  v16:u64 = const() {"value":1}
  v17:u64 = select(v9,v15,v16)
  ret(v17)
end
fn f23(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":24}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v1,v4)
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf,v10:u64)
  v14:u64 = const() {"value":0}
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v9,v15)
  v17:u64 = const() {"value":1}
  v18:u64 = int.add.wrap(v16,v17)
  v19:usize = buffer.len(v8)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:bool = compare.ge(v18,v20)
  branch v21 b3(v8,v9) b4(v8,v9,v10,v16)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v170:u64 = const() {"value":8192}
  v171:u64 = const() {"value":1024}
  v172:u64 = call(v11,v12,v170,v171,v13) {"function":"f21"}
  ret(v172)
block b3(v22:readbuf,v23:mutbuf)
  v30:u64 = call(v23) {"function":"f16"}
  v31:u64 = const() {"value":0}
  ret(v31)
block b4(v26:readbuf,v27:mutbuf,v28:u64,v29:u64)
  v32:u64 = const() {"value":1}
  v33:u64 = int.add.wrap(v29,v32)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u8 = buffer.load(v26,v34)
  v36:u64 = int.cast(v35) {"mode":"wrap"}
  v37:u64 = const() {"value":40}
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u64 = buffer.load.u64.le(v27,v38)
  v40:usize = int.cast(v29) {"mode":"wrap"}
  v41:u8 = buffer.load(v26,v40)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":118}
  v44:bool = compare.eq(v42,v43)
  branch v44 b5(v26,v27,v28,v36,v39) b6(v26,v27,v28,v36,v39,v44)
block b5(v45:readbuf,v46:mutbuf,v47:u64,v49:u64,v50:u64)
  v59:u64 = const() {"value":48}
  v60:bool = compare.ge(v49,v59)
  jump b6(v45,v46,v47,v49,v50,v60)
block b6(v52:readbuf,v53:mutbuf,v54:u64,v56:u64,v57:u64,v58:bool)
  branch v58 b7(v52,v53,v54,v56,v57) b8(v52,v53,v54,v57,v58)
block b7(v61:readbuf,v62:mutbuf,v63:u64,v65:u64,v66:u64)
  v75:u64 = const() {"value":57}
  v76:bool = compare.le(v65,v75)
  jump b8(v61,v62,v63,v66,v76)
block b8(v68:readbuf,v69:mutbuf,v70:u64,v73:u64,v74:bool)
  branch v74 b9(v68,v69,v73) b10(v68,v69,v70,v73)
block b9(v77:readbuf,v78:mutbuf,v82:u64)
  v89:u64 = const() {"value":1}
  v90:u64 = const() {"value":118}
  v91:u64 = const() {"value":0}
  v92:u64 = call(v77,v78,v89,v90,v91,v91,v91) {"function":"f15"}
  v93:u64 = call(v77,v78) {"function":"f13"}
  v94:u64 = const() {"value":3520}
  v95:u64 = const() {"value":8192}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u64 = buffer.load.u64.le(v78,v96)
  v98:u64 = int.sub.wrap(v94,v97)
  v99:bool = compare.ge(v93,v98)
  branch v99 b11(v77,v78) b12(v77,v78,v82,v93)
block b10(v83:readbuf,v84:mutbuf,v85:u64,v88:u64)
  v144:u64 = const() {"value":8192}
  v145:u64 = const() {"value":1024}
  v146:u64 = call(v83,v84,v144,v145,v85) {"function":"f21"}
  v147:usize = int.cast(v144) {"mode":"wrap"}
  v148:u64 = buffer.load.u64.le(v84,v147)
  v149:u64 = int.add.wrap(v88,v148)
  v150:u64 = const() {"value":3520}
  v151:bool = compare.gt(v149,v150)
  branch v151 b16(v83,v84) b17(v83,v84,v146)
block b11(v100:readbuf,v101:mutbuf)
  v114:u64 = call(v101) {"function":"f16"}
  v115:u64 = const() {"value":0}
  ret(v115)
block b12(v107:readbuf,v108:mutbuf,v112:u64,v113:u64)
  v116:u64 = const() {"value":1}
  v117:u64 = int.add.wrap(v113,v116)
  v118:bool = compare.gt(v117,v112)
  branch v118 b13(v107,v108,v113) b15(v107,v108,v113)
block b13(v119:readbuf,v120:mutbuf,v125:u64)
  v133:u64 = const() {"value":40}
  v134:u64 = const() {"value":1}
  v135:u64 = int.add.wrap(v125,v134)
  v136:usize = int.cast(v133) {"mode":"wrap"}
  _ = buffer.store.u64.le(v120,v136,v135)
  jump b15(v119,v120,v125)
block b15(v137:readbuf,v138:mutbuf,v143:u64)
  ret(v143)
block b16(v152:readbuf,v153:mutbuf)
  v166:u64 = call(v153) {"function":"f16"}
  v167:u64 = const() {"value":0}
  ret(v167)
block b17(v159:readbuf,v160:mutbuf,v165:u64)
  v168:u64 = const() {"value":3519}
  v169:u64 = int.sub.wrap(v168,v165)
  ret(v169)
end
fn f24(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":24}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1)
block b1(v7:readbuf,v8:mutbuf)
  v11:u64 = const() {"value":1}
  v12:u64 = const() {"value":98}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v7,v8,v11,v12,v13,v13,v13) {"function":"f15"}
  v15:u64 = call(v7,v8) {"function":"f13"}
  ret(v15)
block b2(v9:readbuf,v10:mutbuf)
  v16:u64 = const() {"value":2048}
  v17:u64 = const() {"value":256}
  v18:u64 = const() {"value":2}
  v19:u64 = call(v9,v10,v16,v17,v18) {"function":"f21"}
  ret(v19)
end
fn f25(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":24}
  v4:u64 = const() {"value":0}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v5,v4)
  v6:u64 = const() {"value":32}
  v7:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v7,v4)
  v8:u64 = const() {"value":40}
  v9:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v9,v4)
  v10:u64 = const() {"value":2048}
  v11:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v11,v4)
  v12:u64 = const() {"value":8192}
  v13:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v13,v4)
  v14:usize = int.cast(v4) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v1,v14)
  v16:u64 = const() {"value":1}
  v17:u64 = int.add.wrap(v15,v16)
  v18:usize = buffer.len(v0)
  v19:u64 = int.cast(v18) {"mode":"wrap"}
  v20:bool = compare.ge(v17,v19)
  branch v20 b1(v0,v1) b2(v0,v1,v2,v15)
block b1(v21:readbuf,v22:mutbuf)
  v29:u64 = call(v22) {"function":"f16"}
  v30:u64 = const() {"value":0}
  ret(v30)
block b2(v25:readbuf,v26:mutbuf,v27:u64,v28:u64)
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v28,v31)
  v33:usize = int.cast(v32) {"mode":"wrap"}
  v34:u8 = buffer.load(v25,v33)
  v35:u64 = int.cast(v34) {"mode":"wrap"}
  v36:usize = int.cast(v28) {"mode":"wrap"}
  v37:u8 = buffer.load(v25,v36)
  v38:u64 = int.cast(v37) {"mode":"wrap"}
  v39:u64 = const() {"value":102}
  v40:bool = compare.eq(v38,v39)
  branch v40 b3(v25,v26,v27,v35) b4(v25,v26,v27,v35,v40)
block b3(v41:readbuf,v42:mutbuf,v43:u64,v45:u64)
  v53:u64 = const() {"value":48}
  v54:bool = compare.ge(v45,v53)
  jump b4(v41,v42,v43,v45,v54)
block b4(v47:readbuf,v48:mutbuf,v49:u64,v51:u64,v52:bool)
  branch v52 b5(v47,v48,v49,v51) b6(v47,v48,v49,v52)
block b5(v55:readbuf,v56:mutbuf,v57:u64,v59:u64)
  v67:u64 = const() {"value":57}
  v68:bool = compare.le(v59,v67)
  jump b6(v55,v56,v57,v68)
block b6(v61:readbuf,v62:mutbuf,v63:u64,v66:bool)
  branch v66 b7(v61,v62,v63) b8(v61,v62,v63)
block b7(v69:readbuf,v70:mutbuf,v71:u64)
  v79:u64 = const() {"value":1}
  v80:u64 = const() {"value":102}
  v81:u64 = const() {"value":0}
  v82:u64 = call(v69,v70,v79,v80,v81,v81,v81) {"function":"f15"}
  v83:u64 = call(v69,v70) {"function":"f13"}
  v84:u64 = const() {"value":192}
  v85:bool = compare.ge(v83,v84)
  v86:bool = compare.eq(v71,v81)
  v87:bool = compare.ne(v83,v81)
  v88:bool = bool.and(v86,v87)
  v89:bool = bool.or(v85,v88)
  branch v89 b9(v69,v70) b10(v69,v70,v71,v83)
block b8(v74:readbuf,v75:mutbuf,v76:u64)
  v134:u64 = const() {"value":0}
  v135:bool = compare.eq(v76,v134)
  branch v135 b13(v74,v75) b14(v74,v75,v135)
block b9(v90:readbuf,v91:mutbuf)
  v102:u64 = call(v91) {"function":"f16"}
  v103:u64 = const() {"value":0}
  ret(v103)
block b10(v96:readbuf,v97:mutbuf,v98:u64,v101:u64)
  v104:u64 = const() {"value":64}
  v105:u64 = const() {"value":8}
  v106:u64 = int.mul.wrap(v101,v105)
  v107:u64 = int.add.wrap(v104,v106)
  v108:usize = int.cast(v107) {"mode":"wrap"}
  v109:u64 = buffer.load.u64.le(v97,v108)
  v110:u64 = const() {"value":0}
  v111:bool = compare.ne(v109,v110)
  branch v111 b11(v96,v97) b12(v96,v97,v98,v101)
block b11(v112:readbuf,v113:mutbuf)
  v124:u64 = call(v113) {"function":"f16"}
  v125:u64 = const() {"value":0}
  ret(v125)
block b12(v118:readbuf,v119:mutbuf,v120:u64,v123:u64)
  v126:u64 = const() {"value":64}
  v127:u64 = const() {"value":8}
  v128:u64 = int.mul.wrap(v123,v127)
  v129:u64 = int.add.wrap(v126,v128)
  v130:u64 = const() {"value":1}
  v131:u64 = int.add.wrap(v120,v130)
  v132:usize = int.cast(v129) {"mode":"wrap"}
  _ = buffer.store.u64.le(v119,v132,v131)
  v133:u64 = const() {"value":0}
  ret(v133)
block b13(v136:readbuf,v137:mutbuf)
  v148:usize = buffer.len(v136)
  v149:u64 = int.cast(v148) {"mode":"wrap"}
  v150:u64 = const() {"value":131072}
  v151:bool = compare.gt(v149,v150)
  jump b14(v136,v137,v151)
block b14(v142:readbuf,v143:mutbuf,v147:bool)
  branch v147 b15(v142,v143) b16(v142,v143)
block b15(v152:readbuf,v153:mutbuf)
  v162:u64 = call(v153) {"function":"f16"}
  v163:u64 = const() {"value":0}
  ret(v163)
block b16(v157:readbuf,v158:mutbuf)
  v164:u64 = const() {"value":24}
  v165:u64 = const() {"value":1}
  v166:usize = int.cast(v164) {"mode":"wrap"}
  _ = buffer.store.u64.le(v158,v166,v165)
  v167:u64 = call(v157,v158) {"function":"f19"}
  v168:u64 = const() {"value":0}
  ret(v168)
end
fn f26(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":40}
  v4:u64 = const() {"value":16}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v1,v5)
  jump b1(v0,v1,v2,v3,v6)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v10,v11)
  branch v12 b2(v7,v8,v9,v10,v11) b3(v7,v8)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:u64 = int.sub.wrap(v17,v16)
  v24:u64 = const() {"value":40}
  v25:bool = compare.lt(v23,v24)
  branch v25 b4(v13,v14) b5(v13,v14,v15,v16,v17)
block b3(v18:mutbuf,v19:mutbuf)
  v143:u64 = const() {"value":1}
  ret(v143)
block b4(v26:mutbuf,v27:mutbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b5(v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v37:u64 = const() {"value":32}
  v38:u64 = int.add.wrap(v34,v37)
  v39:usize = int.cast(v38) {"mode":"wrap"}
  v40:u64 = buffer.load.u64.le(v31,v39)
  v41:u64 = const() {"value":129}
  v42:bool = compare.gt(v40,v41)
  v43:u64 = int.sub.wrap(v35,v34)
  v44:u64 = const() {"value":40}
  v45:u64 = int.sub.wrap(v43,v44)
  v46:u64 = const() {"value":8}
  v47:u64 = int.mul.wrap(v40,v46)
  v48:bool = compare.lt(v45,v47)
  v49:bool = bool.or(v42,v48)
  branch v49 b6(v31,v32) b7(v31,v32,v33,v34,v35,v40)
block b6(v50:mutbuf,v51:mutbuf)
  v62:u64 = const() {"value":0}
  ret(v62)
block b7(v56:mutbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64,v61:u64)
  v63:usize = int.cast(v59) {"mode":"wrap"}
  v64:u64 = buffer.load.u64.le(v56,v63)
  v65:u64 = const() {"value":13}
  v66:bool = compare.eq(v64,v65)
  branch v66 b8(v56,v57,v58,v59,v60,v61) b14(v56,v57,v58,v59,v60,v61)
block b8(v67:mutbuf,v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64)
  v79:u64 = const() {"value":16}
  v80:u64 = int.add.wrap(v70,v79)
  v81:usize = int.cast(v80) {"mode":"wrap"}
  v82:u64 = buffer.load.u64.le(v67,v81)
  v83:u64 = const() {"value":192}
  v84:bool = compare.ge(v82,v83)
  branch v84 b10(v67,v68) b11(v67,v68,v69,v70,v71,v72,v82)
block b10(v85:mutbuf,v86:mutbuf)
  v99:u64 = const() {"value":0}
  ret(v99)
block b11(v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v100:u64 = const() {"value":64}
  v101:u64 = const() {"value":8}
  v102:u64 = int.mul.wrap(v98,v101)
  v103:u64 = int.add.wrap(v100,v102)
  v104:usize = int.cast(v103) {"mode":"wrap"}
  v105:u64 = buffer.load.u64.le(v93,v104)
  v106:u64 = const() {"value":2}
  v107:bool = compare.lt(v105,v106)
  v108:bool = compare.gt(v105,v94)
  v109:bool = bool.or(v107,v108)
  branch v109 b12(v92,v93) b13(v92,v93,v94,v95,v96,v97,v105)
block b12(v110:mutbuf,v111:mutbuf)
  v126:u64 = const() {"value":0}
  ret(v126)
block b13(v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v125:u64)
  v127:u64 = const() {"value":16}
  v128:u64 = int.add.wrap(v121,v127)
  v129:u64 = const() {"value":1}
  v130:u64 = int.sub.wrap(v125,v129)
  v131:usize = int.cast(v128) {"mode":"wrap"}
  _ = buffer.store.u64.le(v118,v131,v130)
  jump b14(v118,v119,v120,v121,v122,v123)
block b14(v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:u64)
  v138:u64 = const() {"value":40}
  v139:u64 = int.add.wrap(v135,v138)
  v140:u64 = const() {"value":8}
  v141:u64 = int.mul.wrap(v137,v140)
  v142:u64 = int.add.wrap(v139,v141)
  jump b1(v132,v133,v134,v142,v136)
end
fn f27(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":6}
  v3:u64 = const() {"value":44480617934691}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4,v4) {"function":"f14"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:readbuf,v9:mutbuf)
  v12:u64 = const() {"value":6}
  ret(v12)
block b2(v10:readbuf,v11:mutbuf)
  v13:u64 = const() {"value":9}
  v14:u64 = const() {"value":8391157609330404969}
  v15:u64 = const() {"value":40}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v10,v11,v13,v14,v15,v16,v16) {"function":"f14"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.eq(v17,v18)
  branch v19 b3(v10,v11) b4(v10,v11)
block b3(v20:readbuf,v21:mutbuf)
  v24:u64 = const() {"value":7}
  ret(v24)
block b4(v22:readbuf,v23:mutbuf)
  v25:u64 = const() {"value":11}
  v26:u64 = const() {"value":7795293784860161378}
  v27:u64 = const() {"value":2649701}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v22,v23,v25,v26,v27,v28,v28) {"function":"f14"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b5(v22,v23) b6(v22,v23)
block b5(v32:readbuf,v33:mutbuf)
  v36:u64 = const() {"value":8}
  ret(v36)
block b6(v34:readbuf,v35:mutbuf)
  v37:u64 = const() {"value":12}
  v38:u64 = const() {"value":7795293784860161378}
  v39:u64 = const() {"value":677667183}
  v40:u64 = const() {"value":0}
  v41:u64 = call(v34,v35,v37,v38,v39,v40,v40) {"function":"f14"}
  v42:u64 = const() {"value":1}
  v43:bool = compare.eq(v41,v42)
  branch v43 b7(v34,v35) b8(v34,v35)
block b7(v44:readbuf,v45:mutbuf)
  v48:u64 = const() {"value":9}
  ret(v48)
block b8(v46:readbuf,v47:mutbuf)
  v49:u64 = const() {"value":13}
  v50:u64 = const() {"value":8299696943125656930}
  v51:u64 = const() {"value":173500690292}
  v52:u64 = const() {"value":0}
  v53:u64 = call(v46,v47,v49,v50,v51,v52,v52) {"function":"f14"}
  v54:u64 = const() {"value":1}
  v55:bool = compare.eq(v53,v54)
  branch v55 b9(v46,v47) b10(v46,v47)
block b9(v56:readbuf,v57:mutbuf)
  v60:u64 = const() {"value":10}
  ret(v60)
block b10(v58:readbuf,v59:mutbuf)
  v61:u64 = const() {"value":19}
  v62:u64 = const() {"value":7795293784860161378}
  v63:u64 = const() {"value":3329345901451043183}
  v64:u64 = const() {"value":2647404}
  v65:u64 = const() {"value":0}
  v66:u64 = call(v58,v59,v61,v62,v63,v64,v65) {"function":"f14"}
  v67:u64 = const() {"value":1}
  v68:bool = compare.eq(v66,v67)
  branch v68 b11(v58,v59) b12(v58,v59)
block b11(v69:readbuf,v70:mutbuf)
  v73:u64 = const() {"value":11}
  ret(v73)
block b12(v71:readbuf,v72:mutbuf)
  v74:u64 = const() {"value":20}
  v75:u64 = const() {"value":8299696943125656930}
  v76:u64 = const() {"value":3762323380845571956}
  v77:u64 = const() {"value":677735470}
  v78:u64 = const() {"value":0}
  v79:u64 = call(v71,v72,v74,v75,v76,v77,v78) {"function":"f14"}
  v80:u64 = const() {"value":1}
  v81:bool = compare.eq(v79,v80)
  branch v81 b13(v71,v72) b14(v71,v72)
block b13(v82:readbuf,v83:mutbuf)
  v86:u64 = const() {"value":12}
  ret(v86)
block b14(v84:readbuf,v85:mutbuf)
  v87:u64 = const() {"value":5}
  v88:u64 = const() {"value":173617733987}
  v89:u64 = const() {"value":0}
  v90:u64 = call(v84,v85,v87,v88,v89,v89,v89) {"function":"f14"}
  v91:u64 = const() {"value":1}
  v92:bool = compare.eq(v90,v91)
  branch v92 b15(v84,v85) b16(v84,v85)
block b15(v93:readbuf,v94:mutbuf)
  v97:u64 = const() {"value":13}
  ret(v97)
block b16(v95:readbuf,v96:mutbuf)
  v98:u64 = const() {"value":7}
  v99:u64 = const() {"value":11386969320613235}
  v100:u64 = const() {"value":0}
  v101:u64 = call(v95,v96,v98,v99,v100,v100,v100) {"function":"f14"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.eq(v101,v102)
  branch v103 b17(v95,v96) b18(v95,v96)
block b17(v104:readbuf,v105:mutbuf)
  v108:u64 = const() {"value":14}
  ret(v108)
block b18(v106:readbuf,v107:mutbuf)
  v109:u64 = const() {"value":9}
  v110:u64 = const() {"value":7236828503246597986}
  v111:u64 = const() {"value":40}
  v112:u64 = const() {"value":0}
  v113:u64 = call(v106,v107,v109,v110,v111,v112,v112) {"function":"f14"}
  v114:u64 = const() {"value":1}
  v115:bool = compare.eq(v113,v114)
  branch v115 b19(v106,v107) b20(v106,v107)
block b19(v116:readbuf,v117:mutbuf)
  v120:u64 = const() {"value":15}
  ret(v120)
block b20(v118:readbuf,v119:mutbuf)
  v121:u64 = const() {"value":8}
  v122:u64 = const() {"value":2914514154040553314}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v118,v119,v121,v122,v123,v123,v123) {"function":"f14"}
  v125:u64 = const() {"value":1}
  v126:bool = compare.eq(v124,v125)
  branch v126 b21(v118,v119) b22(v118,v119)
block b21(v127:readbuf,v128:mutbuf)
  v131:u64 = const() {"value":16}
  ret(v131)
block b22(v129:readbuf,v130:mutbuf)
  v132:u64 = const() {"value":13}
  v133:u64 = const() {"value":3342907191969738345}
  v134:u64 = const() {"value":173684126327}
  v135:u64 = const() {"value":0}
  v136:u64 = call(v129,v130,v132,v133,v134,v135,v135) {"function":"f14"}
  v137:u64 = const() {"value":1}
  v138:bool = compare.eq(v136,v137)
  branch v138 b23(v129,v130) b24(v129,v130)
block b23(v139:readbuf,v140:mutbuf)
  v143:u64 = const() {"value":17}
  ret(v143)
block b24(v141:readbuf,v142:mutbuf)
  v144:u64 = const() {"value":13}
  v145:u64 = const() {"value":3342363011023400553}
  v146:u64 = const() {"value":173684126327}
  v147:u64 = const() {"value":0}
  v148:u64 = call(v141,v142,v144,v145,v146,v147,v147) {"function":"f14"}
  v149:u64 = const() {"value":1}
  v150:bool = compare.eq(v148,v149)
  branch v150 b25(v141,v142) b26(v141,v142)
block b25(v151:readbuf,v152:mutbuf)
  v155:u64 = const() {"value":18}
  ret(v155)
block b26(v153:readbuf,v154:mutbuf)
  v156:u64 = const() {"value":13}
  v157:u64 = const() {"value":3345177735020703337}
  v158:u64 = const() {"value":173684126327}
  v159:u64 = const() {"value":0}
  v160:u64 = call(v153,v154,v156,v157,v158,v159,v159) {"function":"f14"}
  v161:u64 = const() {"value":1}
  v162:bool = compare.eq(v160,v161)
  branch v162 b27(v153,v154) b28(v153,v154)
block b27(v163:readbuf,v164:mutbuf)
  v167:u64 = const() {"value":19}
  ret(v167)
block b28(v165:readbuf,v166:mutbuf)
  v168:u64 = const() {"value":8}
  v169:u64 = const() {"value":2910572622858447202}
  v170:u64 = const() {"value":0}
  v171:u64 = call(v165,v166,v168,v169,v170,v170,v170) {"function":"f14"}
  v172:u64 = const() {"value":1}
  v173:bool = compare.eq(v171,v172)
  branch v173 b29(v165,v166) b30(v165,v166)
block b29(v174:readbuf,v175:mutbuf)
  v178:u64 = const() {"value":20}
  ret(v178)
block b30(v176:readbuf,v177:mutbuf)
  v179:u64 = const() {"value":7}
  v180:u64 = const() {"value":11384820914743650}
  v181:u64 = const() {"value":0}
  v182:u64 = call(v176,v177,v179,v180,v181,v181,v181) {"function":"f14"}
  v183:u64 = const() {"value":1}
  v184:bool = compare.eq(v182,v183)
  branch v184 b31(v176,v177) b32(v176,v177)
block b31(v185:readbuf,v186:mutbuf)
  v189:u64 = const() {"value":21}
  ret(v189)
block b32(v187:readbuf,v188:mutbuf)
  v190:u64 = const() {"value":8}
  v191:u64 = const() {"value":2914514470828271970}
  v192:u64 = const() {"value":0}
  v193:u64 = call(v187,v188,v190,v191,v192,v192,v192) {"function":"f14"}
  v194:u64 = const() {"value":1}
  v195:bool = compare.eq(v193,v194)
  branch v195 b33(v187,v188) b34(v187,v188)
block b33(v196:readbuf,v197:mutbuf)
  v200:u64 = const() {"value":22}
  ret(v200)
block b34(v198:readbuf,v199:mutbuf)
  v201:u64 = const() {"value":16}
  v202:u64 = const() {"value":3345163467139346025}
  v203:u64 = const() {"value":2910562771091679331}
  v204:u64 = const() {"value":0}
  v205:u64 = call(v198,v199,v201,v202,v203,v204,v204) {"function":"f14"}
  v206:u64 = const() {"value":1}
  v207:bool = compare.eq(v205,v206)
  branch v207 b35(v198,v199) b36(v198,v199)
block b35(v208:readbuf,v209:mutbuf)
  v212:u64 = const() {"value":23}
  ret(v212)
block b36(v210:readbuf,v211:mutbuf)
  v213:u64 = const() {"value":16}
  v214:u64 = const() {"value":3346852316999609961}
  v215:u64 = const() {"value":2910562771091679331}
  v216:u64 = const() {"value":0}
  v217:u64 = call(v210,v211,v213,v214,v215,v216,v216) {"function":"f14"}
  v218:u64 = const() {"value":1}
  v219:bool = compare.eq(v217,v218)
  branch v219 b37(v210,v211) b38(v210,v211)
block b37(v220:readbuf,v221:mutbuf)
  v224:u64 = const() {"value":24}
  ret(v224)
block b38(v222:readbuf,v223:mutbuf)
  v225:u64 = const() {"value":11}
  v226:u64 = const() {"value":3343204061216075619}
  v227:u64 = const() {"value":2650469}
  v228:u64 = const() {"value":0}
  v229:u64 = call(v222,v223,v225,v226,v227,v228,v228) {"function":"f14"}
  v230:u64 = const() {"value":1}
  v231:bool = compare.eq(v229,v230)
  branch v231 b39(v222,v223) b40(v222,v223)
block b39(v232:readbuf,v233:mutbuf)
  v236:u64 = const() {"value":25}
  ret(v236)
block b40(v234:readbuf,v235:mutbuf)
  v237:u64 = const() {"value":11}
  v238:u64 = const() {"value":3343204061216075619}
  v239:u64 = const() {"value":2647406}
  v240:u64 = const() {"value":0}
  v241:u64 = call(v234,v235,v237,v238,v239,v240,v240) {"function":"f14"}
  v242:u64 = const() {"value":1}
  v243:bool = compare.eq(v241,v242)
  branch v243 b41(v234,v235) b42(v234,v235)
block b41(v244:readbuf,v245:mutbuf)
  v248:u64 = const() {"value":26}
  ret(v248)
block b42(v246:readbuf,v247:mutbuf)
  v249:u64 = const() {"value":11}
  v250:u64 = const() {"value":3343204061216075619}
  v251:u64 = const() {"value":2651244}
  v252:u64 = const() {"value":0}
  v253:u64 = call(v246,v247,v249,v250,v251,v252,v252) {"function":"f14"}
  v254:u64 = const() {"value":1}
  v255:bool = compare.eq(v253,v254)
  branch v255 b43(v246,v247) b44(v246,v247)
block b43(v256:readbuf,v257:mutbuf)
  v260:u64 = const() {"value":27}
  ret(v260)
block b44(v258:readbuf,v259:mutbuf)
  v261:u64 = const() {"value":11}
  v262:u64 = const() {"value":3343204061216075619}
  v263:u64 = const() {"value":2647404}
  v264:u64 = const() {"value":0}
  v265:u64 = call(v258,v259,v261,v262,v263,v264,v264) {"function":"f14"}
  v266:u64 = const() {"value":1}
  v267:bool = compare.eq(v265,v266)
  branch v267 b45(v258,v259) b46(v258,v259)
block b45(v268:readbuf,v269:mutbuf)
  v272:u64 = const() {"value":28}
  ret(v272)
block b46(v270:readbuf,v271:mutbuf)
  v273:u64 = const() {"value":11}
  v274:u64 = const() {"value":3343204061216075619}
  v275:u64 = const() {"value":2651239}
  v276:u64 = const() {"value":0}
  v277:u64 = call(v270,v271,v273,v274,v275,v276,v276) {"function":"f14"}
  v278:u64 = const() {"value":1}
  v279:bool = compare.eq(v277,v278)
  branch v279 b47(v270,v271) b48(v270,v271)
block b47(v280:readbuf,v281:mutbuf)
  v284:u64 = const() {"value":29}
  ret(v284)
block b48(v282:readbuf,v283:mutbuf)
  v285:u64 = const() {"value":11}
  v286:u64 = const() {"value":3343204061216075619}
  v287:u64 = const() {"value":2647399}
  v288:u64 = const() {"value":0}
  v289:u64 = call(v282,v283,v285,v286,v287,v288,v288) {"function":"f14"}
  v290:u64 = const() {"value":1}
  v291:bool = compare.eq(v289,v290)
  branch v291 b49(v282,v283) b50(v282,v283)
block b49(v292:readbuf,v293:mutbuf)
  v296:u64 = const() {"value":30}
  ret(v296)
block b50(v294:readbuf,v295:mutbuf)
  v297:u64 = const() {"value":18}
  v298:u64 = const() {"value":7362948220632593762}
  v299:u64 = const() {"value":7453001577199856745}
  v300:u64 = const() {"value":10341}
  v301:u64 = const() {"value":0}
  v302:u64 = call(v294,v295,v297,v298,v299,v300,v301) {"function":"f14"}
  v303:u64 = const() {"value":1}
  v304:bool = compare.eq(v302,v303)
  branch v304 b51(v294,v295) b52(v294,v295)
block b51(v305:readbuf,v306:mutbuf)
  v309:u64 = const() {"value":31}
  ret(v309)
block b52(v307:readbuf,v308:mutbuf)
  v310:u64 = const() {"value":16}
  v311:u64 = const() {"value":3347979251993570921}
  v312:u64 = const() {"value":2910562771091679331}
  v313:u64 = const() {"value":0}
  v314:u64 = call(v307,v308,v310,v311,v312,v313,v313) {"function":"f14"}
  v315:u64 = const() {"value":1}
  v316:bool = compare.eq(v314,v315)
  branch v316 b53(v307,v308) b54(v307,v308)
block b53(v317:readbuf,v318:mutbuf)
  v321:u64 = const() {"value":32}
  ret(v321)
block b54(v319:readbuf,v320:mutbuf)
  v322:u64 = const() {"value":16}
  v323:u64 = const() {"value":3345441639286206057}
  v324:u64 = const() {"value":2910562771091679331}
  v325:u64 = const() {"value":0}
  v326:u64 = call(v319,v320,v322,v323,v324,v325,v325) {"function":"f14"}
  v327:u64 = const() {"value":1}
  v328:bool = compare.eq(v326,v327)
  branch v328 b55(v319,v320) b56(v319,v320)
block b55(v329:readbuf,v330:mutbuf)
  v333:u64 = const() {"value":33}
  ret(v333)
block b56(v331:readbuf,v332:mutbuf)
  v334:u64 = const() {"value":18}
  v335:u64 = const() {"value":7146775438518809954}
  v336:u64 = const() {"value":7453001577200709743}
  v337:u64 = const() {"value":10341}
  v338:u64 = const() {"value":0}
  v339:u64 = call(v331,v332,v334,v335,v336,v337,v338) {"function":"f14"}
  v340:u64 = const() {"value":1}
  v341:bool = compare.eq(v339,v340)
  branch v341 b57(v331,v332) b58(v331,v332)
block b57(v342:readbuf,v343:mutbuf)
  v346:u64 = const() {"value":34}
  ret(v346)
block b58(v344:readbuf,v345:mutbuf)
  v347:u64 = const() {"value":19}
  v348:u64 = const() {"value":7795293784860161378}
  v349:u64 = const() {"value":3329345901451043183}
  v350:u64 = const() {"value":2647394}
  v351:u64 = const() {"value":0}
  v352:u64 = call(v344,v345,v347,v348,v349,v350,v351) {"function":"f14"}
  v353:u64 = const() {"value":1}
  v354:bool = compare.eq(v352,v353)
  branch v354 b59(v344,v345) b60(v344,v345)
block b59(v355:readbuf,v356:mutbuf)
  v359:u64 = const() {"value":35}
  ret(v359)
block b60(v357:readbuf,v358:mutbuf)
  v360:u64 = const() {"value":20}
  v361:u64 = const() {"value":8299696943125656930}
  v362:u64 = const() {"value":3762323380845571956}
  v363:u64 = const() {"value":677732910}
  v364:u64 = const() {"value":0}
  v365:u64 = call(v357,v358,v360,v361,v362,v363,v364) {"function":"f14"}
  v366:u64 = const() {"value":1}
  v367:bool = compare.eq(v365,v366)
  branch v367 b61(v357,v358) b62(v357,v358)
block b61(v368:readbuf,v369:mutbuf)
  v372:u64 = const() {"value":36}
  ret(v372)
block b62(v370:readbuf,v371:mutbuf)
  v373:u64 = const() {"value":12}
  v374:u64 = const() {"value":8227644889797652322}
  v375:u64 = const() {"value":677667173}
  v376:u64 = const() {"value":0}
  v377:u64 = call(v370,v371,v373,v374,v375,v376,v376) {"function":"f14"}
  v378:u64 = const() {"value":1}
  v379:bool = compare.eq(v377,v378)
  branch v379 b63(v370,v371) b64(v370,v371)
block b63(v380:readbuf,v381:mutbuf)
  v384:u64 = const() {"value":37}
  ret(v384)
block b64(v382:readbuf,v383:mutbuf)
  v385:u64 = const() {"value":9}
  v386:u64 = const() {"value":7236832901325746028}
  v387:u64 = const() {"value":40}
  v388:u64 = const() {"value":0}
  v389:u64 = call(v382,v383,v385,v386,v387,v388,v388) {"function":"f14"}
  v390:u64 = const() {"value":1}
  v391:bool = compare.eq(v389,v390)
  branch v391 b65(v382,v383) b66(v382,v383)
block b65(v392:readbuf,v393:mutbuf)
  v396:u64 = const() {"value":38}
  ret(v396)
block b66(v394:readbuf,v395:mutbuf)
  v397:u64 = const() {"value":19}
  v398:u64 = const() {"value":7867351378898089314}
  v399:u64 = const() {"value":7526756838665451119}
  v400:u64 = const() {"value":2649705}
  v401:u64 = const() {"value":0}
  v402:u64 = call(v394,v395,v397,v398,v399,v400,v401) {"function":"f14"}
  v403:u64 = const() {"value":1}
  v404:bool = compare.eq(v402,v403)
  branch v404 b67(v394,v395) b68(v394,v395)
block b67(v405:readbuf,v406:mutbuf)
  v409:u64 = const() {"value":39}
  ret(v409)
block b68(v407:readbuf,v408:mutbuf)
  v410:u64 = const() {"value":16}
  v411:u64 = const() {"value":3342907191969738345}
  v412:u64 = const() {"value":2910562771091679331}
  v413:u64 = const() {"value":0}
  v414:u64 = call(v407,v408,v410,v411,v412,v413,v413) {"function":"f14"}
  v415:u64 = const() {"value":1}
  v416:bool = compare.eq(v414,v415)
  branch v416 b69(v407,v408) b70(v407,v408)
block b69(v417:readbuf,v418:mutbuf)
  v421:u64 = const() {"value":40}
  ret(v421)
block b70(v419:readbuf,v420:mutbuf)
  v422:u64 = const() {"value":16}
  v423:u64 = const() {"value":3342363011023400553}
  v424:u64 = const() {"value":2910562771091679331}
  v425:u64 = const() {"value":0}
  v426:u64 = call(v419,v420,v422,v423,v424,v425,v425) {"function":"f14"}
  v427:u64 = const() {"value":1}
  v428:bool = compare.eq(v426,v427)
  branch v428 b71(v419,v420) b72(v419,v420)
block b71(v429:readbuf,v430:mutbuf)
  v433:u64 = const() {"value":41}
  ret(v433)
block b72(v431:readbuf,v432:mutbuf)
  v434:u64 = const() {"value":16}
  v435:u64 = const() {"value":3345177735020703337}
  v436:u64 = const() {"value":2910562771091679331}
  v437:u64 = const() {"value":0}
  v438:u64 = call(v431,v432,v434,v435,v436,v437,v437) {"function":"f14"}
  v439:u64 = const() {"value":1}
  v440:bool = compare.eq(v438,v439)
  branch v440 b73(v431,v432) b74(v431,v432)
block b73(v441:readbuf,v442:mutbuf)
  v445:u64 = const() {"value":42}
  ret(v445)
block b74(v443:readbuf,v444:mutbuf)
  v446:u64 = const() {"value":9}
  v447:u64 = const() {"value":8390045776481316706}
  v448:u64 = const() {"value":40}
  v449:u64 = const() {"value":0}
  v450:u64 = call(v443,v444,v446,v447,v448,v449,v449) {"function":"f14"}
  v451:u64 = const() {"value":1}
  v452:bool = compare.eq(v450,v451)
  branch v452 b75(v443,v444) b76(v443,v444)
block b75(v453:readbuf,v454:mutbuf)
  v457:u64 = const() {"value":43}
  ret(v457)
block b76(v455:readbuf,v456:mutbuf)
  v458:u64 = call(v456) {"function":"f16"}
  v459:u64 = const() {"value":0}
  ret(v459)
end
fn f28(v0:mutbuf,v1:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1048568}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":40}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v6) b1(v0,v1)
block b1(v7:mutbuf,v8:mutbuf)
  v13:u64 = const() {"value":1048568}
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v7,v14)
  v16:u64 = const() {"value":1048576}
  v17:bool = compare.gt(v15,v16)
  jump b2(v7,v8,v17)
block b2(v10:mutbuf,v11:mutbuf,v12:bool)
  branch v12 b4(v10,v11,v12) b3(v10,v11)
block b3(v18:mutbuf,v19:mutbuf)
  v24:u64 = const() {"value":1048568}
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v18,v25)
  v27:u64 = const() {"value":7}
  v28:u64 = bit.and(v26,v27)
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  jump b4(v18,v19,v30)
block b4(v21:mutbuf,v22:mutbuf,v23:bool)
  branch v23 b5(v21,v22) b6(v21,v22)
block b5(v31:mutbuf,v32:mutbuf)
  v35:u64 = const() {"value":4294967295}
  v36:u32 = int.cast(v35) {"mode":"wrap"}
  ret(v36)
block b6(v33:mutbuf,v34:mutbuf)
  v37:usize = buffer.len(v33)
  v38:u64 = int.cast(v37) {"mode":"wrap"}
  v39:u64 = const() {"value":1048576}
  v40:bool = compare.lt(v38,v39)
  branch v40 b8(v33,v34,v40) b7(v33,v34)
block b7(v41:mutbuf,v42:mutbuf)
  v47:usize = buffer.len(v42)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:u64 = const() {"value":4}
  v50:bool = compare.lt(v48,v49)
  jump b8(v41,v42,v50)
block b8(v44:mutbuf,v45:mutbuf,v46:bool)
  branch v46 b9(v44,v45) b10(v44,v45)
block b9(v51:mutbuf,v52:mutbuf)
  v55:u64 = const() {"value":4294967294}
  v56:u32 = int.cast(v55) {"mode":"wrap"}
  ret(v56)
block b10(v53:mutbuf,v54:mutbuf)
  v57:u64 = const() {"value":0}
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u64 = buffer.load.u64.le(v53,v58)
  v60:u64 = const() {"value":4707197519245953352}
  v61:bool = compare.ne(v59,v60)
  branch v61 b12(v53,v54,v61) b11(v53,v54)
block b11(v62:mutbuf,v63:mutbuf)
  v68:u64 = const() {"value":8}
  v69:usize = int.cast(v68) {"mode":"wrap"}
  v70:u64 = buffer.load.u64.le(v62,v69)
  v71:u64 = const() {"value":1048568}
  v72:usize = int.cast(v71) {"mode":"wrap"}
  v73:u64 = buffer.load.u64.le(v62,v72)
  v74:bool = compare.ne(v70,v73)
  jump b12(v62,v63,v74)
block b12(v65:mutbuf,v66:mutbuf,v67:bool)
  branch v67 b14(v65,v66,v67) b13(v65,v66)
block b13(v75:mutbuf,v76:mutbuf)
  v81:u64 = const() {"value":32}
  v82:usize = int.cast(v81) {"mode":"wrap"}
  v83:u64 = buffer.load.u64.le(v75,v82)
  v84:u64 = const() {"value":1}
  v85:bool = compare.ne(v83,v84)
  jump b14(v75,v76,v85)
block b14(v78:mutbuf,v79:mutbuf,v80:bool)
  branch v80 b15(v78,v79) b16(v78,v79)
block b15(v86:mutbuf,v87:mutbuf)
  v90:u64 = const() {"value":4294967295}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b16(v88:mutbuf,v89:mutbuf)
  v92:u64 = const() {"value":16}
  v93:usize = int.cast(v92) {"mode":"wrap"}
  v94:u64 = buffer.load.u64.le(v88,v93)
  v95:u64 = const() {"value":24}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u64 = buffer.load.u64.le(v88,v96)
  v98:u64 = const() {"value":0}
  v99:bool = compare.eq(v97,v98)
  v100:u64 = const() {"value":192}
  v101:bool = compare.gt(v97,v100)
  v102:bool = bool.or(v99,v101)
  v103:bool = compare.eq(v94,v98)
  v104:bool = bool.or(v102,v103)
  v105:u64 = const() {"value":16000}
  v106:bool = compare.gt(v94,v105)
  v107:bool = bool.or(v104,v106)
  branch v107 b17(v88,v89) b18(v88,v89,v94,v97)
block b17(v108:mutbuf,v109:mutbuf)
  v116:u64 = const() {"value":4294967295}
  v117:u32 = int.cast(v116) {"mode":"wrap"}
  ret(v117)
block b18(v112:mutbuf,v113:mutbuf,v114:u64,v115:u64)
  v118:u64 = const() {"value":0}
  jump b19(v112,v113,v114,v115,v118)
block b19(v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64)
  v124:u64 = const() {"value":107000}
  v125:bool = compare.lt(v123,v124)
  branch v125 b20(v119,v120,v121,v122,v123) b21(v119,v120,v121,v122)
block b20(v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64)
  v136:u64 = const() {"value":858112}
  v137:u64 = int.add.wrap(v136,v130)
  v138:u64 = const() {"value":0}
  v139:usize = int.cast(v137) {"mode":"wrap"}
  _ = buffer.store.u64.le(v126,v139,v138)
  v140:u64 = const() {"value":8}
  v141:u64 = int.add.wrap(v130,v140)
  jump b19(v126,v127,v128,v129,v141)
block b21(v131:mutbuf,v132:mutbuf,v133:u64,v134:u64)
  v142:u64 = call(v131,v134,v133) {"function":"f29"}
  v143:u64 = const() {"value":1}
  v144:bool = compare.ne(v142,v143)
  branch v144 b22(v131,v132) b23(v131,v132)
block b22(v145:mutbuf,v146:mutbuf)
  v155:u64 = const() {"value":4294967295}
  v156:u32 = int.cast(v155) {"mode":"wrap"}
  ret(v156)
block b23(v150:mutbuf,v151:mutbuf)
  v157:u64 = const() {"value":40}
  v158:u64 = const() {"value":0}
  jump b24(v150,v151,v157,v158)
block b24(v159:mutbuf,v160:mutbuf,v164:u64,v165:u64)
  v166:u64 = const() {"value":1048568}
  v167:usize = int.cast(v166) {"mode":"wrap"}
  v168:u64 = buffer.load.u64.le(v159,v167)
  v169:bool = compare.lt(v164,v168)
  branch v169 b25(v159,v160,v164,v165) b26(v159,v160)
block b25(v170:mutbuf,v171:mutbuf,v175:u64,v176:u64)
  v184:usize = int.cast(v175) {"mode":"wrap"}
  v185:u64 = buffer.load.u64.le(v170,v184)
  v186:u64 = const() {"value":8}
  v187:u64 = int.add.wrap(v175,v186)
  v188:usize = int.cast(v187) {"mode":"wrap"}
  v189:u64 = buffer.load.u64.le(v170,v188)
  v190:u64 = const() {"value":16}
  v191:u64 = int.add.wrap(v175,v190)
  v192:usize = int.cast(v191) {"mode":"wrap"}
  v193:u64 = buffer.load.u64.le(v170,v192)
  v194:u64 = const() {"value":24}
  v195:u64 = int.add.wrap(v175,v194)
  v196:usize = int.cast(v195) {"mode":"wrap"}
  v197:u64 = buffer.load.u64.le(v170,v196)
  v198:u64 = const() {"value":32}
  v199:u64 = int.add.wrap(v175,v198)
  v200:usize = int.cast(v199) {"mode":"wrap"}
  v201:u64 = buffer.load.u64.le(v170,v200)
  v202:u64 = const() {"value":40}
  v203:u64 = int.add.wrap(v175,v202)
  v204:u64 = const() {"value":1}
  v205:bool = compare.eq(v185,v204)
  branch v205 b27(v170,v171,v189,v193,v201,v203) b28(v170,v171,v175,v176,v185,v189,v193,v197,v201,v203)
block b26(v177:mutbuf,v178:mutbuf)
  v783:u64 = call(v178,v177) {"function":"f35"}
  v784:u64 = const() {"value":1}
  v785:bool = compare.ne(v783,v784)
  branch v785 b58(v177,v178) b59(v177,v178)
block b27(v206:mutbuf,v207:mutbuf,v214:u64,v215:u64,v217:u64,v218:u64)
  v232:u64 = const() {"value":858112}
  v233:u64 = const() {"value":64}
  v234:u64 = const() {"value":8}
  v235:u64 = int.mul.wrap(v214,v234)
  v236:u64 = int.add.wrap(v233,v235)
  v237:u64 = int.add.wrap(v232,v236)
  v238:usize = int.cast(v237) {"mode":"wrap"}
  v239:u64 = buffer.load.u64.le(v206,v238)
  v240:u64 = call(v206,v239) {"function":"f33"}
  v241:u64 = const() {"value":40}
  v242:u64 = int.add.wrap(v218,v241)
  v243:u64 = call(v207,v206,v214,v215,v242) {"function":"f38"}
  jump b55(v206,v207,v214,v217,v218)
block b28(v219:mutbuf,v220:mutbuf,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64)
  v244:u64 = const() {"value":2}
  v245:bool = compare.eq(v226,v244)
  branch v245 b29(v219,v220,v225,v227,v230,v231) b30(v219,v220,v224,v225,v226,v227,v228,v229,v230,v231)
block b29(v246:mutbuf,v247:mutbuf,v252:u64,v254:u64,v257:u64,v258:u64)
  v272:u64 = const() {"value":858112}
  v273:u64 = const() {"value":64}
  v274:u64 = const() {"value":8}
  v275:u64 = int.mul.wrap(v252,v274)
  v276:u64 = int.add.wrap(v273,v275)
  v277:u64 = int.add.wrap(v272,v276)
  v278:usize = int.cast(v277) {"mode":"wrap"}
  v279:u64 = buffer.load.u64.le(v246,v278)
  v280:u64 = const() {"value":1}
  v281:u64 = int.add.wrap(v279,v280)
  v282:u64 = int.add.wrap(v281,v254)
  v283:u64 = call(v246,v282) {"function":"f33"}
  jump b55(v246,v247,v252,v257,v258)
block b30(v259:mutbuf,v260:mutbuf,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64)
  v284:u64 = const() {"value":3}
  v285:bool = compare.eq(v266,v284)
  branch v285 b31(v259,v260,v265,v270,v271) b32(v259,v260,v264,v265,v266,v267,v268,v269,v270,v271)
block b31(v286:mutbuf,v287:mutbuf,v292:u64,v297:u64,v298:u64)
  v312:u64 = const() {"value":1}
  v313:bool = compare.eq(v297,v312)
  branch v313 b33(v286,v287,v292,v297,v298) b35(v286,v287,v292,v297,v298)
block b32(v299:mutbuf,v300:mutbuf,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64)
  v365:u64 = const() {"value":4}
  v366:bool = compare.eq(v306,v365)
  branch v366 b36(v299,v300,v305,v307,v310,v311) b37(v299,v300,v304,v305,v306,v307,v308,v309,v310,v311)
block b33(v314:mutbuf,v315:mutbuf,v320:u64,v325:u64,v326:u64)
  v340:u64 = const() {"value":0}
  v341:u64 = const() {"value":64}
  v342:usize = int.cast(v326) {"mode":"wrap"}
  v343:u64 = buffer.load.u64.le(v314,v342)
  v344:u64 = int.add.wrap(v341,v343)
  v345:u64 = call(v315,v314,v340,v344,v340) {"function":"f36"}
  jump b35(v314,v315,v320,v325,v326)
block b35(v346:mutbuf,v347:mutbuf,v352:u64,v357:u64,v358:u64)
  v359:u64 = const() {"value":2432697279}
  v360:u64 = call(v347,v346,v359) {"function":"f31"}
  v361:u64 = const() {"value":2831252477}
  v362:u64 = call(v347,v346,v361) {"function":"f31"}
  v363:u64 = const() {"value":3596551104}
  v364:u64 = call(v347,v346,v363) {"function":"f31"}
  jump b55(v346,v347,v352,v357,v358)
block b36(v367:mutbuf,v368:mutbuf,v373:u64,v375:u64,v378:u64,v379:u64)
  v393:u64 = const() {"value":858112}
  v394:u64 = const() {"value":64}
  v395:u64 = const() {"value":8}
  v396:u64 = int.mul.wrap(v373,v395)
  v397:u64 = int.add.wrap(v394,v396)
  v398:u64 = int.add.wrap(v393,v397)
  v399:usize = int.cast(v398) {"mode":"wrap"}
  v400:u64 = buffer.load.u64.le(v367,v399)
  v401:u64 = const() {"value":1}
  v402:u64 = int.add.wrap(v400,v401)
  v403:u64 = int.add.wrap(v402,v375)
  v404:u64 = call(v367,v368,v403,v379,v378) {"function":"f40"}
  jump b55(v367,v368,v373,v378,v379)
block b37(v380:mutbuf,v381:mutbuf,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64,v391:u64,v392:u64)
  v405:u64 = const() {"value":5}
  v406:bool = compare.eq(v387,v405)
  branch v406 b38(v380,v381,v386,v388,v389,v390,v391,v392) b39(v380,v381,v385,v386,v387,v388,v389,v391,v392)
block b38(v407:mutbuf,v408:mutbuf,v413:u64,v415:u64,v416:u64,v417:u64,v418:u64,v419:u64)
  v433:u64 = const() {"value":9}
  v434:u64 = const() {"value":64}
  v435:usize = int.cast(v419) {"mode":"wrap"}
  v436:u64 = buffer.load.u64.le(v407,v435)
  v437:u64 = int.add.wrap(v434,v436)
  v438:u64 = const() {"value":0}
  v439:u64 = call(v408,v407,v433,v437,v438) {"function":"f36"}
  v440:u64 = const() {"value":4043309375}
  v441:u64 = call(v408,v407,v440) {"function":"f31"}
  v442:u64 = const() {"value":858112}
  v443:u64 = int.add.wrap(v442,v438)
  v444:usize = int.cast(v443) {"mode":"wrap"}
  v445:u64 = buffer.load.u64.le(v407,v444)
  v446:u64 = call(v408,v407,v438) {"function":"f31"}
  v447:u64 = const() {"value":8}
  v448:u64 = int.mul.wrap(v413,v447)
  v449:u64 = int.add.wrap(v434,v448)
  v450:u64 = int.add.wrap(v442,v449)
  v451:usize = int.cast(v450) {"mode":"wrap"}
  v452:u64 = buffer.load.u64.le(v407,v451)
  v453:u64 = const() {"value":1}
  v454:u64 = int.add.wrap(v452,v453)
  v455:u64 = int.add.wrap(v454,v415)
  v456:u64 = int.add.wrap(v419,v447)
  v457:u64 = call(v407,v408,v455,v456,v417) {"function":"f40"}
  v458:u64 = int.add.wrap(v442,v447)
  v459:usize = int.cast(v458) {"mode":"wrap"}
  v460:u64 = buffer.load.u64.le(v407,v459)
  v461:bool = compare.ne(v460,v438)
  branch v461 b40(v407,v408) b41(v407,v408,v413,v416,v417,v418,v419,v445)
block b39(v420:mutbuf,v421:mutbuf,v425:u64,v426:u64,v427:u64,v428:u64,v429:u64,v431:u64,v432:u64)
  v560:u64 = const() {"value":13}
  v561:bool = compare.eq(v427,v560)
  branch v561 b44(v420,v421,v425,v426,v428,v429,v431,v432) b45(v420,v421,v425,v426,v428,v431,v432,v561)
block b40(v462:mutbuf,v463:mutbuf)
  v490:u64 = const() {"value":858112}
  v491:u64 = const() {"value":8}
  v492:u64 = int.add.wrap(v490,v491)
  v493:usize = int.cast(v492) {"mode":"wrap"}
  v494:u64 = buffer.load.u64.le(v462,v493)
  v495:u32 = int.cast(v494) {"mode":"wrap"}
  ret(v495)
block b41(v476:mutbuf,v477:mutbuf,v482:u64,v485:u64,v486:u64,v487:u64,v488:u64,v489:u64)
  v496:u64 = const() {"value":858112}
  v497:u64 = const() {"value":0}
  v498:u64 = int.add.wrap(v496,v497)
  v499:usize = int.cast(v498) {"mode":"wrap"}
  v500:u64 = buffer.load.u64.le(v476,v499)
  v501:u64 = int.sub.wrap(v500,v489)
  v502:u64 = const() {"value":2}
  v503:u64 = int.shr.checked(v501,v502)
  v504:u64 = const() {"value":262144}
  v505:bool = compare.ge(v503,v504)
  branch v505 b42(v476,v477) b43(v476,v477,v482,v485,v486,v487,v488,v489,v503)
block b42(v506:mutbuf,v507:mutbuf)
  v536:u64 = const() {"value":4294967295}
  v537:u32 = int.cast(v536) {"mode":"wrap"}
  ret(v537)
block b43(v521:mutbuf,v522:mutbuf,v527:u64,v530:u64,v531:u64,v532:u64,v533:u64,v534:u64,v535:u64)
  v538:u64 = const() {"value":1409286144}
  v539:u64 = const() {"value":5}
  v540:u64 = int.shl.checked(v535,v539)
  v541:u64 = bit.or(v538,v540)
  v542:u64 = call(v522,v534,v541) {"function":"f32"}
  v543:u64 = const() {"value":858112}
  v544:u64 = const() {"value":64}
  v545:u64 = const() {"value":8}
  v546:u64 = int.mul.wrap(v527,v545)
  v547:u64 = int.add.wrap(v544,v546)
  v548:u64 = int.add.wrap(v543,v547)
  v549:usize = int.cast(v548) {"mode":"wrap"}
  v550:u64 = buffer.load.u64.le(v521,v549)
  v551:u64 = const() {"value":1}
  v552:u64 = int.add.wrap(v550,v551)
  v553:u64 = int.add.wrap(v552,v530)
  v554:u64 = int.add.wrap(v533,v545)
  v555:u64 = int.mul.wrap(v531,v545)
  v556:u64 = int.add.wrap(v554,v555)
  v557:u64 = int.sub.wrap(v532,v531)
  v558:u64 = int.sub.wrap(v557,v551)
  v559:u64 = call(v521,v522,v553,v556,v558) {"function":"f40"}
  jump b55(v521,v522,v527,v532,v533)
block b44(v562:mutbuf,v563:mutbuf,v567:u64,v568:u64,v570:u64,v571:u64,v573:u64,v574:u64)
  v590:bool = compare.eq(v571,v568)
  jump b45(v562,v563,v567,v568,v570,v573,v574,v590)
block b45(v576:mutbuf,v577:mutbuf,v581:u64,v582:u64,v584:u64,v587:u64,v588:u64,v589:bool)
  branch v589 b46(v576,v577,v581,v582,v584,v587,v588) b47(v576,v577,v581,v582,v587,v588,v589)
block b46(v591:mutbuf,v592:mutbuf,v596:u64,v597:u64,v599:u64,v602:u64,v603:u64)
  v619:u64 = const() {"value":8}
  v620:u64 = int.mul.wrap(v602,v619)
  v621:u64 = int.add.wrap(v603,v620)
  v622:u64 = call(v591,v621,v599) {"function":"f47"}
  v623:u64 = const() {"value":1}
  v624:bool = compare.eq(v622,v623)
  jump b47(v591,v592,v596,v597,v602,v603,v624)
block b47(v605:mutbuf,v606:mutbuf,v610:u64,v611:u64,v616:u64,v617:u64,v618:bool)
  branch v618 b48(v605,v606,v611,v616,v617) b49(v605,v606,v610,v611,v616,v617)
block b48(v625:mutbuf,v626:mutbuf,v631:u64,v636:u64,v637:u64)
  v651:u64 = const() {"value":858112}
  v652:u64 = const() {"value":64}
  v653:u64 = const() {"value":8}
  v654:u64 = int.mul.wrap(v631,v653)
  v655:u64 = int.add.wrap(v652,v654)
  v656:u64 = int.add.wrap(v651,v655)
  v657:usize = int.cast(v656) {"mode":"wrap"}
  v658:u64 = buffer.load.u64.le(v625,v657)
  v659:u64 = const() {"value":1}
  v660:u64 = int.add.wrap(v658,v659)
  v661:u64 = call(v625,v626,v660,v637,v636) {"function":"f40"}
  jump b55(v625,v626,v631,v636,v637)
block b49(v638:mutbuf,v639:mutbuf,v643:u64,v644:u64,v649:u64,v650:u64)
  v662:u64 = call(v638,v639,v643) {"function":"f41"}
  jump b55(v638,v639,v644,v649,v650)
block b55(v728:mutbuf,v729:mutbuf,v734:u64,v739:u64,v740:u64)
  v741:u64 = const() {"value":858112}
  v742:u64 = const() {"value":8}
  v743:u64 = int.add.wrap(v741,v742)
  v744:usize = int.cast(v743) {"mode":"wrap"}
  v745:u64 = buffer.load.u64.le(v728,v744)
  v746:u64 = const() {"value":0}
  v747:bool = compare.ne(v745,v746)
  branch v747 b56(v728,v729) b57(v728,v729,v734,v739,v740)
block b56(v748:mutbuf,v749:mutbuf)
  v774:u64 = const() {"value":858112}
  v775:u64 = const() {"value":8}
  v776:u64 = int.add.wrap(v774,v775)
  v777:usize = int.cast(v776) {"mode":"wrap"}
  v778:u64 = buffer.load.u64.le(v748,v777)
  v779:u32 = int.cast(v778) {"mode":"wrap"}
  ret(v779)
block b57(v761:mutbuf,v762:mutbuf,v767:u64,v772:u64,v773:u64)
  v780:u64 = const() {"value":8}
  v781:u64 = int.mul.wrap(v772,v780)
  v782:u64 = int.add.wrap(v773,v781)
  jump b24(v761,v762,v782,v767)
block b58(v786:mutbuf,v787:mutbuf)
  v800:u64 = const() {"value":4294967295}
  v801:u32 = int.cast(v800) {"mode":"wrap"}
  ret(v801)
block b59(v793:mutbuf,v794:mutbuf)
  v802:u64 = const() {"value":858112}
  v803:u64 = const() {"value":0}
  v804:u64 = int.add.wrap(v802,v803)
  v805:usize = int.cast(v804) {"mode":"wrap"}
  v806:u64 = buffer.load.u64.le(v793,v805)
  v807:u32 = int.cast(v806) {"mode":"wrap"}
  ret(v807)
end
fn f29(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = const() {"value":40}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v5,v5,v5,v5,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64,v16:u64)
  v17:u64 = const() {"value":1048568}
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u64 = buffer.load.u64.le(v6,v18)
  v20:bool = compare.lt(v10,v19)
  branch v20 b2(v6,v7,v8,v9,v10,v11,v12,v13,v14,v15,v16) b3(v6,v7,v8,v11,v12,v15)
block b2(v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v43:u64 = const() {"value":1048568}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u64 = buffer.load.u64.le(v21,v44)
  v46:u64 = int.sub.wrap(v45,v25)
  v47:u64 = const() {"value":40}
  v48:bool = compare.lt(v46,v47)
  branch v48 b4(v21) b5(v21,v22,v23,v24,v25,v26,v27,v28,v29,v30,v31)
block b3(v32:mutbuf,v33:u64,v34:u64,v37:u64,v38:u64,v41:u64)
  v1575:u64 = const() {"value":3}
  v1576:bool = compare.eq(v41,v1575)
  v1577:bool = compare.eq(v37,v34)
  v1578:bool = bool.and(v1576,v1577)
  v1579:bool = compare.eq(v38,v33)
  v1580:bool = bool.and(v1578,v1579)
  v1581:u64 = const() {"value":1}
  v1582:u64 = const() {"value":0}
  v1583:u64 = select(v1580,v1581,v1582)
  ret(v1583)
block b4(v49:mutbuf)
  v71:u64 = const() {"value":0}
  ret(v71)
block b5(v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v72:u64 = const() {"value":32}
  v73:u64 = int.add.wrap(v64,v72)
  v74:usize = int.cast(v73) {"mode":"wrap"}
  v75:u64 = buffer.load.u64.le(v60,v74)
  v76:u64 = const() {"value":40}
  v77:u64 = int.add.wrap(v64,v76)
  v78:u64 = const() {"value":129}
  v79:bool = compare.gt(v75,v78)
  branch v79 b7(v60,v61,v62,v63,v64,v65,v66,v67,v68,v69,v70,v75,v77,v79) b6(v60,v61,v62,v63,v64,v65,v66,v67,v68,v69,v70,v75,v77)
block b6(v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v108:u64 = const() {"value":1048568}
  v109:usize = int.cast(v108) {"mode":"wrap"}
  v110:u64 = buffer.load.u64.le(v80,v109)
  v111:u64 = int.sub.wrap(v110,v92)
  v112:u64 = const() {"value":8}
  v113:u64 = int.mul.wrap(v91,v112)
  v114:bool = compare.lt(v111,v113)
  jump b7(v80,v81,v82,v83,v84,v85,v86,v87,v88,v89,v90,v91,v92,v114)
block b7(v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:bool)
  branch v107 b8(v94) b9(v94,v95,v96,v97,v98,v99,v100,v101,v102,v103,v104,v105,v106)
block b8(v115:mutbuf)
  v141:u64 = const() {"value":0}
  ret(v141)
block b9(v128:mutbuf,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64,v140:u64)
  v142:u64 = const() {"value":0}
  jump b10(v128,v129,v130,v131,v132,v133,v134,v135,v136,v137,v138,v139,v140,v142,v142)
block b10(v143:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v156:u64,v157:u64)
  v158:bool = compare.lt(v157,v154)
  branch v158 b11(v143,v144,v145,v146,v147,v148,v149,v150,v151,v152,v153,v154,v155,v156,v157) b12(v143,v144,v145,v146,v147,v148,v149,v150,v151,v152,v153,v154,v155,v156)
block b11(v159:mutbuf,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64)
  v189:u64 = const() {"value":8}
  v190:u64 = int.mul.wrap(v173,v189)
  v191:u64 = int.add.wrap(v171,v190)
  v192:usize = int.cast(v191) {"mode":"wrap"}
  v193:u64 = buffer.load.u64.le(v159,v192)
  v194:bool = compare.gt(v193,v172)
  v195:u64 = select(v194,v193,v172)
  v196:u64 = const() {"value":3520}
  v197:bool = compare.ge(v193,v196)
  branch v197 b13(v159) b14(v159,v160,v161,v162,v163,v164,v165,v166,v167,v168,v169,v170,v171,v195,v173)
block b12(v174:mutbuf,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64)
  v233:usize = int.cast(v178) {"mode":"wrap"}
  v234:u64 = buffer.load.u64.le(v174,v233)
  v235:u64 = const() {"value":8}
  v236:u64 = int.add.wrap(v178,v235)
  v237:usize = int.cast(v236) {"mode":"wrap"}
  v238:u64 = buffer.load.u64.le(v174,v237)
  v239:u64 = const() {"value":16}
  v240:u64 = int.add.wrap(v178,v239)
  v241:usize = int.cast(v240) {"mode":"wrap"}
  v242:u64 = buffer.load.u64.le(v174,v241)
  v243:u64 = const() {"value":24}
  v244:u64 = int.add.wrap(v178,v243)
  v245:usize = int.cast(v244) {"mode":"wrap"}
  v246:u64 = buffer.load.u64.le(v174,v245)
  v247:u64 = const() {"value":1}
  v248:bool = compare.ne(v234,v247)
  v249:u64 = const() {"value":1984}
  v250:bool = compare.ge(v187,v249)
  v251:bool = bool.and(v248,v250)
  branch v251 b15(v174,v175,v176,v177,v178,v179,v180,v181,v182,v183,v184,v185,v186,v187,v234,v238,v242,v246) b17(v174,v175,v176,v177,v178,v179,v180,v181,v182,v183,v184,v185,v186,v234,v238,v242,v246)
block b13(v198:mutbuf)
  v230:u64 = const() {"value":0}
  ret(v230)
block b14(v214:mutbuf,v215:u64,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64)
  v231:u64 = const() {"value":1}
  v232:u64 = int.add.wrap(v228,v231)
  jump b10(v214,v215,v216,v217,v218,v219,v220,v221,v222,v223,v224,v225,v226,v227,v232)
block b15(v252:mutbuf,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64,v267:u64,v268:u64,v269:u64,v270:u64)
  v290:u64 = call(v252,v259,v265) {"function":"f48"}
  jump b17(v252,v253,v254,v255,v256,v257,v258,v259,v260,v261,v262,v263,v264,v267,v268,v269,v270)
block b17(v291:mutbuf,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64,v302:u64,v303:u64,v306:u64,v307:u64,v308:u64,v309:u64)
  v310:u64 = const() {"value":1}
  v311:bool = compare.eq(v306,v310)
  branch v311 b18(v291,v292,v293,v295,v296,v297,v300,v301,v302,v303,v307,v308,v309) b19(v291,v292,v293,v294,v295,v296,v297,v298,v299,v300,v301,v302,v303,v306,v307,v308,v309)
block b18(v312:mutbuf,v313:u64,v314:u64,v316:u64,v317:u64,v318:u64,v321:u64,v322:u64,v323:u64,v324:u64,v328:u64,v329:u64,v330:u64)
  v350:u64 = const() {"value":0}
  v351:bool = compare.ne(v321,v350)
  v352:u64 = const() {"value":3}
  v353:bool = compare.ne(v321,v352)
  v354:bool = bool.and(v351,v353)
  v355:bool = compare.ne(v328,v318)
  v356:bool = bool.or(v354,v355)
  v357:bool = compare.ge(v328,v313)
  v358:bool = bool.or(v356,v357)
  v359:u64 = const() {"value":64}
  v360:bool = compare.gt(v329,v359)
  v361:bool = bool.or(v358,v360)
  v362:bool = compare.ne(v323,v350)
  v363:bool = bool.or(v361,v362)
  branch v363 b20(v312) b21(v312,v313,v314,v316,v317,v318,v322,v323,v324,v328,v329,v330)
block b19(v331:mutbuf,v332:u64,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v346:u64,v347:u64,v348:u64,v349:u64)
  v510:u64 = const() {"value":2}
  v511:bool = compare.eq(v346,v510)
  branch v511 b26(v331,v332,v333,v334,v335,v336,v337,v338,v339,v340,v341,v342,v343,v347,v348,v349) b27(v331,v332,v333,v334,v336,v337,v338,v339,v340,v341,v342,v343,v346,v347,v348,v349)
block b20(v364:mutbuf)
  v402:u64 = const() {"value":0}
  ret(v402)
block b21(v383:mutbuf,v384:u64,v385:u64,v387:u64,v388:u64,v389:u64,v393:u64,v394:u64,v395:u64,v399:u64,v400:u64,v401:u64)
  v403:u64 = const() {"value":0}
  v404:bool = compare.eq(v399,v403)
  v405:u64 = const() {"value":2}
  v406:bool = compare.ne(v400,v405)
  v407:u64 = const() {"value":32}
  v408:bool = compare.ne(v401,v407)
  v409:bool = bool.or(v406,v408)
  v410:bool = bool.and(v404,v409)
  branch v410 b22(v383) b23(v383,v384,v385,v387,v388,v389,v393,v394,v395,v399,v401)
block b22(v411:mutbuf)
  v449:u64 = const() {"value":0}
  ret(v449)
block b23(v430:mutbuf,v431:u64,v432:u64,v434:u64,v435:u64,v436:u64,v440:u64,v441:u64,v442:u64,v446:u64,v448:u64)
  v450:u64 = const() {"value":0}
  v451:bool = compare.eq(v448,v450)
  v452:u64 = const() {"value":1}
  v453:u64 = select(v451,v450,v452)
  v454:u64 = int.add.wrap(v436,v452)
  v455:u64 = const() {"value":6200}
  v456:bool = compare.ge(v440,v455)
  branch v456 b24(v430) b25(v430,v431,v432,v453,v434,v435,v454,v446,v450,v452,v440,v441,v442)
block b24(v457:mutbuf)
  v495:u64 = const() {"value":0}
  ret(v495)
block b25(v476:mutbuf,v477:u64,v478:u64,v479:u64,v480:u64,v481:u64,v482:u64,v483:u64,v484:u64,v485:u64,v486:u64,v487:u64,v488:u64)
  v496:u64 = const() {"value":858112}
  v497:u64 = const() {"value":64}
  v498:u64 = const() {"value":8}
  v499:u64 = int.mul.wrap(v483,v498)
  v500:u64 = int.add.wrap(v497,v499)
  v501:u64 = int.add.wrap(v496,v500)
  v502:usize = int.cast(v501) {"mode":"wrap"}
  _ = buffer.store.u64.le(v476,v502,v486)
  v503:u64 = const() {"value":4096}
  v504:u64 = int.mul.wrap(v486,v498)
  v505:u64 = int.add.wrap(v503,v504)
  v506:u64 = int.add.wrap(v496,v505)
  v507:usize = int.cast(v506) {"mode":"wrap"}
  _ = buffer.store.u64.le(v476,v507,v480)
  v508:u64 = const() {"value":1}
  v509:u64 = int.add.wrap(v486,v508)
  jump b71(v476,v477,v478,v479,v481,v482,v483,v484,v485,v509,v487,v488)
block b26(v512:mutbuf,v513:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64,v519:u64,v520:u64,v521:u64,v522:u64,v523:u64,v524:u64,v528:u64,v529:u64,v530:u64)
  v550:u64 = const() {"value":1}
  v551:bool = compare.ne(v521,v550)
  v552:u64 = const() {"value":3}
  v553:bool = compare.ne(v521,v552)
  v554:bool = bool.and(v551,v553)
  v555:u64 = const() {"value":512}
  v556:bool = compare.ge(v528,v555)
  v557:bool = bool.or(v554,v556)
  v558:u64 = const() {"value":64}
  v559:bool = compare.gt(v523,v558)
  v560:bool = bool.or(v557,v559)
  v561:u64 = const() {"value":0}
  v562:bool = compare.ne(v529,v561)
  v563:bool = bool.or(v560,v562)
  v564:bool = compare.ne(v530,v561)
  v565:bool = bool.or(v563,v564)
  branch v565 b28(v512) b29(v512,v513,v514,v515,v516,v517,v518,v519,v520,v522,v523,v524,v528)
block b27(v531:mutbuf,v532:u64,v533:u64,v534:u64,v536:u64,v537:u64,v538:u64,v539:u64,v540:u64,v541:u64,v542:u64,v543:u64,v546:u64,v547:u64,v548:u64,v549:u64)
  v893:u64 = const() {"value":2}
  v894:bool = compare.ne(v540,v893)
  v895:u64 = const() {"value":3}
  v896:bool = compare.lt(v546,v895)
  v897:bool = bool.or(v894,v896)
  v898:u64 = const() {"value":47}
  v899:bool = compare.gt(v546,v898)
  v900:bool = bool.or(v897,v899)
  branch v900 b41(v531) b42(v531,v532,v533,v534,v536,v537,v538,v539,v540,v541,v542,v543,v546,v547,v548,v549)
block b28(v566:mutbuf)
  v604:u64 = const() {"value":0}
  ret(v604)
block b29(v585:mutbuf,v586:u64,v587:u64,v588:u64,v589:u64,v590:u64,v591:u64,v592:u64,v593:u64,v595:u64,v596:u64,v597:u64,v601:u64)
  v605:u64 = const() {"value":858112}
  v606:u64 = const() {"value":64}
  v607:u64 = const() {"value":8}
  v608:u64 = int.mul.wrap(v592,v607)
  v609:u64 = int.add.wrap(v606,v608)
  v610:u64 = int.add.wrap(v605,v609)
  v611:usize = int.cast(v610) {"mode":"wrap"}
  v612:u64 = buffer.load.u64.le(v585,v611)
  v613:u64 = int.add.wrap(v612,v601)
  v614:u64 = const() {"value":2}
  v615:u64 = int.add.wrap(v613,v614)
  v616:u64 = const() {"value":6200}
  v617:bool = compare.gt(v615,v616)
  branch v617 b30(v585) b31(v585,v586,v587,v588,v589,v590,v591,v592,v593,v595,v596,v597,v601,v615)
block b30(v618:mutbuf)
  v658:u64 = const() {"value":0}
  ret(v658)
block b31(v638:mutbuf,v639:u64,v640:u64,v641:u64,v642:u64,v643:u64,v644:u64,v645:u64,v646:u64,v648:u64,v649:u64,v650:u64,v654:u64,v657:u64)
  v659:bool = compare.gt(v657,v648)
  v660:u64 = select(v659,v657,v648)
  v661:u64 = const() {"value":858112}
  v662:u64 = const() {"value":4096}
  v663:u64 = const() {"value":1}
  v664:u64 = int.sub.wrap(v657,v663)
  v665:u64 = const() {"value":8}
  v666:u64 = int.mul.wrap(v664,v665)
  v667:u64 = int.add.wrap(v662,v666)
  v668:u64 = int.add.wrap(v661,v667)
  v669:usize = int.cast(v668) {"mode":"wrap"}
  v670:u64 = buffer.load.u64.le(v638,v669)
  v671:u64 = const() {"value":0}
  v672:bool = compare.ne(v670,v671)
  branch v672 b33(v638,v639,v640,v641,v642,v643,v644,v645,v646,v660,v649,v650,v657,v672) b32(v638,v639,v640,v641,v642,v643,v644,v645,v646,v660,v649,v650,v654,v657)
block b32(v673:mutbuf,v674:u64,v675:u64,v676:u64,v677:u64,v678:u64,v679:u64,v680:u64,v681:u64,v683:u64,v684:u64,v685:u64,v689:u64,v692:u64)
  v715:u64 = const() {"value":0}
  v716:bool = compare.eq(v681,v715)
  v717:bool = compare.ne(v689,v715)
  v718:bool = bool.and(v716,v717)
  jump b33(v673,v674,v675,v676,v677,v678,v679,v680,v681,v683,v684,v685,v692,v718)
block b33(v694:mutbuf,v695:u64,v696:u64,v697:u64,v698:u64,v699:u64,v700:u64,v701:u64,v702:u64,v704:u64,v705:u64,v706:u64,v713:u64,v714:bool)
  branch v714 b34(v694) b35(v694,v695,v696,v697,v698,v699,v700,v701,v702,v704,v705,v706,v713)
block b34(v719:mutbuf)
  v759:u64 = const() {"value":0}
  ret(v759)
block b35(v739:mutbuf,v740:u64,v741:u64,v742:u64,v743:u64,v744:u64,v745:u64,v746:u64,v747:u64,v749:u64,v750:u64,v751:u64,v758:u64)
  v760:u64 = const() {"value":0}
  v761:bool = compare.eq(v747,v760)
  branch v761 b36(v739,v740,v741,v742,v743,v744,v745,v746,v747,v749,v750,v751,v758) b40(v739,v740,v741,v742,v743,v744,v745,v746,v747,v749,v750,v751,v758)
block b36(v762:mutbuf,v763:u64,v764:u64,v765:u64,v766:u64,v767:u64,v768:u64,v769:u64,v770:u64,v772:u64,v773:u64,v774:u64,v781:u64)
  v802:u64 = const() {"value":858112}
  v803:u64 = const() {"value":4096}
  v804:u64 = const() {"value":64}
  v805:u64 = const() {"value":8}
  v806:u64 = int.mul.wrap(v769,v805)
  v807:u64 = int.add.wrap(v804,v806)
  v808:u64 = int.add.wrap(v802,v807)
  v809:usize = int.cast(v808) {"mode":"wrap"}
  v810:u64 = buffer.load.u64.le(v762,v809)
  v811:u64 = int.mul.wrap(v810,v805)
  v812:u64 = int.add.wrap(v803,v811)
  v813:u64 = int.add.wrap(v802,v812)
  v814:usize = int.cast(v813) {"mode":"wrap"}
  v815:u64 = buffer.load.u64.le(v762,v814)
  v816:u64 = const() {"value":16}
  v817:u64 = int.add.wrap(v815,v816)
  v818:usize = int.cast(v817) {"mode":"wrap"}
  v819:u64 = buffer.load.u64.le(v762,v818)
  v820:bool = compare.ne(v773,v819)
  branch v820 b38(v762) b40(v762,v763,v764,v765,v766,v767,v768,v769,v770,v772,v773,v774,v781)
block b38(v821:mutbuf)
  v861:u64 = const() {"value":0}
  ret(v861)
block b40(v862:mutbuf,v863:u64,v864:u64,v865:u64,v866:u64,v867:u64,v868:u64,v869:u64,v870:u64,v872:u64,v873:u64,v874:u64,v881:u64)
  v882:u64 = const() {"value":2}
  v883:u64 = const() {"value":1}
  v884:u64 = int.add.wrap(v870,v883)
  v885:u64 = const() {"value":858112}
  v886:u64 = const() {"value":4096}
  v887:u64 = int.sub.wrap(v881,v883)
  v888:u64 = const() {"value":8}
  v889:u64 = int.mul.wrap(v887,v888)
  v890:u64 = int.add.wrap(v886,v889)
  v891:u64 = int.add.wrap(v885,v890)
  v892:usize = int.cast(v891) {"mode":"wrap"}
  _ = buffer.store.u64.le(v862,v892,v866)
  jump b71(v862,v863,v864,v865,v867,v868,v869,v884,v882,v872,v873,v874)
block b41(v901:mutbuf)
  v939:u64 = const() {"value":0}
  ret(v939)
block b42(v920:mutbuf,v921:u64,v922:u64,v923:u64,v925:u64,v926:u64,v927:u64,v928:u64,v929:u64,v930:u64,v931:u64,v932:u64,v935:u64,v936:u64,v937:u64,v938:u64)
  v940:u64 = const() {"value":3}
  v941:bool = compare.eq(v935,v940)
  branch v941 b43(v920,v921,v922,v923,v925,v926,v927,v928,v930,v931,v932,v935,v936,v937,v938) b44(v920,v921,v922,v923,v925,v926,v927,v928,v929,v930,v931,v932,v935,v936,v937,v938)
block b43(v942:mutbuf,v943:u64,v944:u64,v945:u64,v947:u64,v948:u64,v949:u64,v950:u64,v952:u64,v953:u64,v954:u64,v957:u64,v958:u64,v959:u64,v960:u64)
  v980:bool = compare.ne(v953,v945)
  v981:u64 = const() {"value":0}
  v982:bool = compare.ne(v958,v981)
  v983:bool = bool.or(v980,v982)
  v984:bool = compare.ne(v959,v981)
  v985:bool = bool.or(v983,v984)
  v986:bool = compare.ne(v960,v981)
  v987:bool = bool.or(v985,v986)
  branch v987 b45(v942) b46(v942,v943,v944,v945,v947,v948,v949,v950,v952,v953,v954,v957,v958,v959)
block b44(v961:mutbuf,v962:u64,v963:u64,v964:u64,v966:u64,v967:u64,v968:u64,v969:u64,v970:u64,v971:u64,v972:u64,v973:u64,v976:u64,v977:u64,v978:u64,v979:u64)
  v1028:u64 = const() {"value":4}
  v1029:bool = compare.eq(v976,v1028)
  branch v1029 b47(v961,v962,v963,v964,v966,v967,v968,v969,v971,v972,v973,v976,v977,v978,v979) b48(v961,v962,v963,v964,v966,v967,v968,v969,v970,v971,v972,v973,v976,v977,v978,v979)
block b45(v988:mutbuf)
  v1026:u64 = const() {"value":0}
  ret(v1026)
block b46(v1007:mutbuf,v1008:u64,v1009:u64,v1010:u64,v1012:u64,v1013:u64,v1014:u64,v1015:u64,v1017:u64,v1018:u64,v1019:u64,v1022:u64,v1023:u64,v1024:u64)
  v1027:u64 = const() {"value":3}
  jump b64(v1007,v1008,v1009,v1010,v1012,v1013,v1014,v1015,v1027,v1017,v1018,v1019,v1022,v1023,v1024)
block b47(v1030:mutbuf,v1031:u64,v1032:u64,v1033:u64,v1035:u64,v1036:u64,v1037:u64,v1038:u64,v1040:u64,v1041:u64,v1042:u64,v1045:u64,v1046:u64,v1047:u64,v1048:u64)
  v1068:u64 = const() {"value":512}
  v1069:bool = compare.ge(v1046,v1068)
  v1070:u64 = const() {"value":64}
  v1071:bool = compare.gt(v1041,v1070)
  v1072:bool = bool.or(v1069,v1071)
  v1073:u64 = const() {"value":0}
  v1074:bool = compare.ne(v1047,v1073)
  v1075:bool = bool.or(v1072,v1074)
  v1076:bool = compare.ne(v1048,v1073)
  v1077:bool = bool.or(v1075,v1076)
  branch v1077 b49(v1030) b50(v1030,v1031,v1032,v1033,v1035,v1036,v1037,v1038,v1040,v1041,v1042,v1045,v1046,v1047)
block b48(v1049:mutbuf,v1050:u64,v1051:u64,v1052:u64,v1054:u64,v1055:u64,v1056:u64,v1057:u64,v1058:u64,v1059:u64,v1060:u64,v1061:u64,v1064:u64,v1065:u64,v1066:u64,v1067:u64)
  v1118:u64 = const() {"value":5}
  v1119:bool = compare.eq(v1064,v1118)
  branch v1119 b51(v1049,v1050,v1051,v1052,v1054,v1055,v1056,v1057,v1059,v1060,v1061,v1064,v1065,v1066,v1067) b52(v1049,v1050,v1051,v1052,v1054,v1055,v1056,v1057,v1058,v1059,v1060,v1061,v1064,v1065,v1066,v1067)
block b49(v1078:mutbuf)
  v1116:u64 = const() {"value":0}
  ret(v1116)
block b50(v1097:mutbuf,v1098:u64,v1099:u64,v1100:u64,v1102:u64,v1103:u64,v1104:u64,v1105:u64,v1107:u64,v1108:u64,v1109:u64,v1112:u64,v1113:u64,v1114:u64)
  v1117:u64 = const() {"value":3}
  jump b64(v1097,v1098,v1099,v1100,v1102,v1103,v1104,v1105,v1117,v1107,v1108,v1109,v1112,v1113,v1114)
block b51(v1120:mutbuf,v1121:u64,v1122:u64,v1123:u64,v1125:u64,v1126:u64,v1127:u64,v1128:u64,v1130:u64,v1131:u64,v1132:u64,v1135:u64,v1136:u64,v1137:u64,v1138:u64)
  v1158:u64 = const() {"value":512}
  v1159:bool = compare.ge(v1136,v1158)
  v1160:bool = compare.ge(v1137,v1158)
  v1161:bool = bool.or(v1159,v1160)
  v1162:u64 = const() {"value":64}
  v1163:bool = compare.gt(v1138,v1162)
  v1164:bool = bool.or(v1161,v1163)
  v1165:bool = compare.le(v1131,v1138)
  v1166:bool = bool.or(v1164,v1165)
  v1167:u64 = const() {"value":65}
  v1168:u64 = int.add.wrap(v1138,v1167)
  v1169:bool = compare.gt(v1131,v1168)
  v1170:bool = bool.or(v1166,v1169)
  branch v1170 b53(v1120) b54(v1120,v1121,v1122,v1123,v1125,v1126,v1127,v1128,v1130,v1131,v1132,v1135,v1136,v1137)
block b52(v1139:mutbuf,v1140:u64,v1141:u64,v1142:u64,v1144:u64,v1145:u64,v1146:u64,v1147:u64,v1148:u64,v1149:u64,v1150:u64,v1151:u64,v1154:u64,v1155:u64,v1156:u64,v1157:u64)
  v1211:u64 = const() {"value":1984}
  v1212:bool = compare.ge(v1155,v1211)
  branch v1212 b55(v1139,v1140,v1141,v1142,v1144,v1145,v1146,v1147,v1148,v1149,v1150,v1151,v1154,v1155,v1156,v1157) b57(v1139,v1140,v1141,v1142,v1144,v1145,v1146,v1147,v1148,v1149,v1150,v1151,v1154,v1155,v1156,v1157)
block b53(v1171:mutbuf)
  v1209:u64 = const() {"value":0}
  ret(v1209)
block b54(v1190:mutbuf,v1191:u64,v1192:u64,v1193:u64,v1195:u64,v1196:u64,v1197:u64,v1198:u64,v1200:u64,v1201:u64,v1202:u64,v1205:u64,v1206:u64,v1207:u64)
  v1210:u64 = const() {"value":3}
  jump b64(v1190,v1191,v1192,v1193,v1195,v1196,v1197,v1198,v1210,v1200,v1201,v1202,v1205,v1206,v1207)
block b55(v1213:mutbuf,v1214:u64,v1215:u64,v1216:u64,v1218:u64,v1219:u64,v1220:u64,v1221:u64,v1222:u64,v1223:u64,v1224:u64,v1225:u64,v1228:u64,v1229:u64,v1230:u64,v1231:u64)
  v1251:u64 = call(v1213,v1220,v1229) {"function":"f48"}
  jump b57(v1213,v1214,v1215,v1216,v1218,v1219,v1220,v1221,v1222,v1223,v1224,v1225,v1228,v1229,v1230,v1231)
block b57(v1252:mutbuf,v1253:u64,v1254:u64,v1255:u64,v1257:u64,v1258:u64,v1259:u64,v1260:u64,v1261:u64,v1262:u64,v1263:u64,v1264:u64,v1267:u64,v1268:u64,v1269:u64,v1270:u64)
  v1271:u64 = const() {"value":3520}
  v1272:bool = compare.ge(v1268,v1271)
  branch v1272 b59(v1252,v1253,v1254,v1255,v1257,v1258,v1259,v1260,v1261,v1262,v1263,v1264,v1267,v1268,v1269,v1272) b58(v1252,v1253,v1254,v1255,v1257,v1258,v1259,v1260,v1261,v1262,v1263,v1264,v1267,v1268,v1269,v1270)
block b58(v1273:mutbuf,v1274:u64,v1275:u64,v1276:u64,v1278:u64,v1279:u64,v1280:u64,v1281:u64,v1282:u64,v1283:u64,v1284:u64,v1285:u64,v1288:u64,v1289:u64,v1290:u64,v1291:u64)
  v1313:u64 = call(v1288,v1291,v1290,v1284,v1274) {"function":"f30"}
  v1314:u64 = const() {"value":0}
  v1315:bool = compare.eq(v1313,v1314)
  jump b59(v1273,v1274,v1275,v1276,v1278,v1279,v1280,v1281,v1282,v1283,v1284,v1285,v1288,v1289,v1290,v1315)
block b59(v1293:mutbuf,v1294:u64,v1295:u64,v1296:u64,v1298:u64,v1299:u64,v1300:u64,v1301:u64,v1302:u64,v1303:u64,v1304:u64,v1305:u64,v1308:u64,v1309:u64,v1310:u64,v1312:bool)
  branch v1312 b60(v1293) b64(v1293,v1294,v1295,v1296,v1298,v1299,v1300,v1301,v1302,v1303,v1304,v1305,v1308,v1309,v1310)
block b60(v1316:mutbuf)
  v1354:u64 = const() {"value":0}
  ret(v1354)
block b64(v1393:mutbuf,v1394:u64,v1395:u64,v1396:u64,v1398:u64,v1399:u64,v1400:u64,v1401:u64,v1402:u64,v1403:u64,v1404:u64,v1405:u64,v1408:u64,v1409:u64,v1410:u64)
  v1412:u64 = const() {"value":4}
  v1413:bool = compare.eq(v1408,v1412)
  v1414:u64 = const() {"value":5}
  v1415:bool = compare.eq(v1408,v1414)
  v1416:bool = bool.or(v1413,v1415)
  branch v1416 b65(v1393,v1394,v1395,v1396,v1398,v1399,v1400,v1401,v1402,v1403,v1404,v1405,v1409,v1410) b71(v1393,v1394,v1395,v1396,v1398,v1399,v1400,v1401,v1402,v1403,v1404,v1405)
block b65(v1417:mutbuf,v1418:u64,v1419:u64,v1420:u64,v1422:u64,v1423:u64,v1424:u64,v1425:u64,v1426:u64,v1427:u64,v1428:u64,v1429:u64,v1433:u64,v1434:u64)
  v1455:u64 = const() {"value":858112}
  v1456:u64 = const() {"value":64}
  v1457:u64 = const() {"value":8}
  v1458:u64 = int.mul.wrap(v1424,v1457)
  v1459:u64 = int.add.wrap(v1456,v1458)
  v1460:u64 = int.add.wrap(v1455,v1459)
  v1461:usize = int.cast(v1460) {"mode":"wrap"}
  v1462:u64 = buffer.load.u64.le(v1417,v1461)
  v1463:bool = compare.gt(v1433,v1434)
  v1464:u64 = select(v1463,v1433,v1434)
  v1465:u64 = int.add.wrap(v1462,v1464)
  v1466:u64 = const() {"value":2}
  v1467:u64 = int.add.wrap(v1465,v1466)
  v1468:u64 = const() {"value":6200}
  v1469:bool = compare.gt(v1467,v1468)
  branch v1469 b67(v1417) b68(v1417,v1418,v1419,v1420,v1422,v1423,v1424,v1425,v1426,v1427,v1428,v1429,v1467)
block b67(v1470:mutbuf)
  v1510:u64 = const() {"value":0}
  ret(v1510)
block b68(v1490:mutbuf,v1491:u64,v1492:u64,v1493:u64,v1495:u64,v1496:u64,v1497:u64,v1498:u64,v1499:u64,v1500:u64,v1501:u64,v1502:u64,v1509:u64)
  v1511:bool = compare.gt(v1509,v1500)
  v1512:u64 = select(v1511,v1509,v1500)
  jump b71(v1490,v1491,v1492,v1493,v1495,v1496,v1497,v1498,v1499,v1512,v1501,v1502)
block b71(v1551:mutbuf,v1552:u64,v1553:u64,v1554:u64,v1556:u64,v1557:u64,v1558:u64,v1559:u64,v1560:u64,v1561:u64,v1562:u64,v1563:u64)
  v1570:u64 = const() {"value":1}
  v1571:u64 = int.add.wrap(v1556,v1570)
  v1572:u64 = const() {"value":8}
  v1573:u64 = int.mul.wrap(v1562,v1572)
  v1574:u64 = int.add.wrap(v1563,v1573)
  jump b1(v1551,v1552,v1553,v1554,v1574,v1571,v1557,v1558,v1559,v1560,v1561)
end
fn f30(v0:u64,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":43}
  v6:bool = compare.eq(v0,v5)
  branch v6 b1(v1,v2,v3) b2(v0,v1,v2,v3,v4)
block b1(v8:u64,v9:u64,v10:u64)
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v8,v17)
  v19:bool = compare.eq(v10,v17)
  v20:bool = bool.and(v18,v19)
  v21:u64 = const() {"value":0}
  v22:bool = compare.eq(v9,v21)
  v23:bool = bool.and(v20,v22)
  v24:u64 = select(v23,v17,v21)
  ret(v24)
block b2(v12:u64,v13:u64,v14:u64,v15:u64,v16:u64)
  v25:u64 = const() {"value":40}
  v26:bool = compare.eq(v12,v25)
  v27:u64 = const() {"value":41}
  v28:bool = compare.eq(v12,v27)
  v29:bool = bool.or(v26,v28)
  v30:u64 = const() {"value":42}
  v31:bool = compare.eq(v12,v30)
  v32:bool = bool.or(v29,v31)
  branch v32 b3(v13,v14,v15) b4(v12,v13,v14,v15,v16)
block b3(v34:u64,v35:u64,v36:u64)
  v43:u64 = const() {"value":8}
  v44:bool = compare.eq(v34,v43)
  v45:u64 = const() {"value":32}
  v46:bool = compare.eq(v34,v45)
  v47:bool = bool.or(v44,v46)
  v48:u64 = const() {"value":64}
  v49:bool = compare.eq(v34,v48)
  v50:bool = bool.or(v47,v49)
  v51:u64 = const() {"value":2}
  v52:bool = compare.eq(v36,v51)
  v53:bool = bool.and(v50,v52)
  v54:u64 = const() {"value":0}
  v55:bool = compare.eq(v35,v54)
  v56:bool = bool.and(v53,v55)
  v57:u64 = const() {"value":1}
  v58:u64 = select(v56,v57,v54)
  ret(v58)
block b4(v38:u64,v39:u64,v40:u64,v41:u64,v42:u64)
  v59:u64 = const() {"value":44}
  v60:bool = compare.ge(v38,v59)
  v61:u64 = const() {"value":47}
  v62:bool = compare.le(v38,v61)
  v63:bool = bool.and(v60,v62)
  branch v63 b5(v39,v40,v41) b6(v38,v39,v40,v41,v42)
block b5(v65:u64,v66:u64,v67:u64)
  v74:u64 = const() {"value":1}
  v75:bool = compare.eq(v65,v74)
  v76:u64 = const() {"value":2}
  v77:bool = compare.eq(v67,v76)
  v78:bool = bool.and(v75,v77)
  v79:u64 = const() {"value":0}
  v80:bool = compare.eq(v66,v79)
  v81:bool = bool.and(v78,v80)
  v82:u64 = select(v81,v74,v79)
  ret(v82)
block b6(v69:u64,v70:u64,v71:u64,v72:u64,v73:u64)
  v83:u64 = const() {"value":37}
  v84:bool = compare.eq(v69,v83)
  branch v84 b7(v70,v71,v72) b8(v69,v70,v71,v72,v73)
block b7(v86:u64,v87:u64,v88:u64)
  v95:u64 = const() {"value":128}
  v96:bool = compare.eq(v86,v95)
  v97:u64 = const() {"value":1}
  v98:bool = compare.eq(v88,v97)
  v99:bool = bool.and(v96,v98)
  v100:u64 = const() {"value":0}
  v101:bool = compare.eq(v87,v100)
  v102:bool = bool.and(v99,v101)
  v103:u64 = select(v102,v97,v100)
  ret(v103)
block b8(v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v104:u64 = const() {"value":38}
  v105:bool = compare.eq(v90,v104)
  branch v105 b9(v91,v92,v93) b10(v90,v91,v92,v93,v94)
block b9(v107:u64,v108:u64,v109:u64)
  v116:u64 = const() {"value":0}
  v117:bool = compare.eq(v107,v116)
  v118:u64 = const() {"value":1}
  v119:bool = compare.eq(v109,v118)
  v120:bool = bool.and(v117,v119)
  v121:bool = compare.eq(v108,v116)
  v122:bool = bool.and(v120,v121)
  v123:u64 = select(v122,v118,v116)
  ret(v123)
block b10(v111:u64,v112:u64,v113:u64,v114:u64,v115:u64)
  v124:u64 = const() {"value":39}
  v125:bool = compare.eq(v111,v124)
  branch v125 b11(v112,v113,v114) b12(v111,v112,v113,v114,v115)
block b11(v127:u64,v128:u64,v129:u64)
  v136:u64 = const() {"value":0}
  v137:bool = compare.eq(v127,v136)
  v138:u64 = const() {"value":4}
  v139:bool = compare.eq(v129,v138)
  v140:bool = bool.and(v137,v139)
  v141:bool = compare.eq(v128,v136)
  v142:bool = bool.and(v140,v141)
  v143:u64 = const() {"value":1}
  v144:u64 = select(v142,v143,v136)
  ret(v144)
block b12(v131:u64,v132:u64,v133:u64,v134:u64,v135:u64)
  v145:u64 = const() {"value":34}
  v146:bool = compare.eq(v131,v145)
  branch v146 b13(v132,v133,v134) b14(v131,v132,v133,v134,v135)
block b13(v148:u64,v149:u64,v150:u64)
  v157:u64 = const() {"value":0}
  v158:bool = compare.eq(v148,v157)
  v159:u64 = const() {"value":5}
  v160:bool = compare.eq(v150,v159)
  v161:bool = bool.and(v158,v160)
  v162:bool = compare.eq(v149,v157)
  v163:bool = bool.and(v161,v162)
  v164:u64 = const() {"value":1}
  v165:u64 = select(v163,v164,v157)
  ret(v165)
block b14(v152:u64,v153:u64,v154:u64,v155:u64,v156:u64)
  v166:u64 = const() {"value":35}
  v167:bool = compare.eq(v152,v166)
  branch v167 b15(v153,v154,v155) b16(v152,v153,v154,v155,v156)
block b15(v169:u64,v170:u64,v171:u64)
  v178:u64 = const() {"value":64}
  v179:bool = compare.eq(v169,v178)
  v180:u64 = const() {"value":2}
  v181:bool = compare.eq(v171,v180)
  v182:bool = bool.and(v179,v181)
  v183:u64 = const() {"value":0}
  v184:bool = compare.eq(v170,v183)
  v185:bool = bool.and(v182,v184)
  v186:u64 = const() {"value":1}
  v187:u64 = select(v185,v186,v183)
  ret(v187)
block b16(v173:u64,v174:u64,v175:u64,v176:u64,v177:u64)
  v188:u64 = const() {"value":36}
  v189:bool = compare.eq(v173,v188)
  branch v189 b17(v174,v175,v176) b18(v173,v174,v175,v176,v177)
block b17(v191:u64,v192:u64,v193:u64)
  v200:u64 = const() {"value":0}
  v201:bool = compare.eq(v191,v200)
  v202:u64 = const() {"value":3}
  v203:bool = compare.eq(v193,v202)
  v204:bool = bool.and(v201,v203)
  v205:bool = compare.eq(v192,v200)
  v206:bool = bool.and(v204,v205)
  v207:u64 = const() {"value":1}
  v208:u64 = select(v206,v207,v200)
  ret(v208)
block b18(v195:u64,v196:u64,v197:u64,v198:u64,v199:u64)
  v209:u64 = const() {"value":31}
  v210:bool = compare.eq(v195,v209)
  branch v210 b19(v196,v197,v198) b20(v195,v196,v197,v198,v199)
block b19(v212:u64,v213:u64,v214:u64)
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v212,v221)
  v223:u64 = const() {"value":4}
  v224:bool = compare.eq(v214,v223)
  v225:bool = bool.and(v222,v224)
  v226:bool = compare.eq(v213,v221)
  v227:bool = bool.and(v225,v226)
  v228:u64 = const() {"value":1}
  v229:u64 = select(v227,v228,v221)
  ret(v229)
block b20(v216:u64,v217:u64,v218:u64,v219:u64,v220:u64)
  v230:u64 = const() {"value":10}
  v231:bool = compare.eq(v216,v230)
  v232:u64 = const() {"value":12}
  v233:bool = compare.eq(v216,v232)
  v234:bool = bool.or(v231,v233)
  branch v234 b21(v217,v218,v219) b22(v216,v217,v218,v219,v220)
block b21(v236:u64,v237:u64,v238:u64)
  v245:u64 = const() {"value":0}
  v246:bool = compare.eq(v236,v245)
  v247:u64 = const() {"value":3}
  v248:bool = compare.eq(v238,v247)
  v249:bool = bool.and(v246,v248)
  v250:bool = compare.eq(v237,v245)
  v251:bool = bool.and(v249,v250)
  v252:u64 = const() {"value":1}
  v253:u64 = select(v251,v252,v245)
  ret(v253)
block b22(v240:u64,v241:u64,v242:u64,v243:u64,v244:u64)
  v254:u64 = const() {"value":64}
  v255:bool = compare.ne(v241,v254)
  v256:u64 = const() {"value":32}
  v257:bool = compare.ne(v241,v256)
  v258:bool = bool.and(v255,v257)
  v259:u64 = const() {"value":8}
  v260:bool = compare.ne(v241,v259)
  v261:bool = bool.and(v258,v260)
  v262:u64 = const() {"value":1}
  v263:bool = compare.ne(v241,v262)
  v264:bool = bool.and(v261,v263)
  branch v264 b23() b24(v240,v242,v243,v244)
block b23()
  v275:u64 = const() {"value":0}
  ret(v275)
block b24(v270:u64,v272:u64,v273:u64,v274:u64)
  v276:u64 = const() {"value":6}
  v277:bool = compare.eq(v270,v276)
  branch v277 b25(v273) b26(v270,v272,v273,v274)
block b25(v281:u64)
  v288:u64 = const() {"value":0}
  v289:bool = compare.eq(v281,v288)
  v290:u64 = const() {"value":1}
  v291:u64 = select(v289,v290,v288)
  ret(v291)
block b26(v283:u64,v285:u64,v286:u64,v287:u64)
  v292:u64 = const() {"value":13}
  v293:bool = compare.eq(v283,v292)
  branch v293 b27(v285,v286,v287) b28(v283,v285,v286)
block b27(v296:u64,v297:u64,v298:u64)
  v304:u64 = const() {"value":0}
  v305:bool = compare.gt(v296,v304)
  v306:bool = compare.lt(v296,v298)
  v307:bool = bool.and(v305,v306)
  v308:u64 = const() {"value":64}
  v309:bool = compare.le(v297,v308)
  v310:bool = bool.and(v307,v309)
  v311:u64 = const() {"value":1}
  v312:u64 = select(v310,v311,v304)
  ret(v312)
block b28(v299:u64,v301:u64,v302:u64)
  v313:u64 = const() {"value":0}
  v314:bool = compare.ne(v301,v313)
  branch v314 b29() b30(v299,v302)
block b29()
  v325:u64 = const() {"value":0}
  ret(v325)
block b30(v320:u64,v323:u64)
  v326:u64 = const() {"value":7}
  v327:bool = compare.eq(v320,v326)
  v328:u64 = const() {"value":8}
  v329:bool = compare.eq(v320,v328)
  v330:bool = bool.or(v327,v329)
  branch v330 b31(v323) b32(v320,v323)
block b31(v334:u64)
  v341:u64 = const() {"value":1}
  v342:bool = compare.eq(v334,v341)
  v343:u64 = const() {"value":0}
  v344:u64 = select(v342,v341,v343)
  ret(v344)
block b32(v336:u64,v339:u64)
  v345:u64 = const() {"value":14}
  v346:bool = compare.eq(v336,v345)
  branch v346 b33(v339) b34(v339)
block b33(v350:u64)
  v357:u64 = const() {"value":3}
  v358:bool = compare.eq(v350,v357)
  v359:u64 = const() {"value":1}
  v360:u64 = const() {"value":0}
  v361:u64 = select(v358,v359,v360)
  ret(v361)
block b34(v355:u64)
  v362:u64 = const() {"value":2}
  v363:bool = compare.eq(v355,v362)
  v364:u64 = const() {"value":1}
  v365:u64 = const() {"value":0}
  v366:u64 = select(v363,v364,v365)
  ret(v366)
end
fn f31(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":858112}
  v4:u64 = const() {"value":0}
  v5:u64 = int.add.wrap(v3,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v1,v6)
  v8:usize = buffer.len(v0)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = int.sub.wrap(v9,v7)
  v11:u64 = const() {"value":4}
  v12:bool = compare.lt(v10,v11)
  branch v12 b1(v0,v1) b2(v0,v1,v2,v7)
block b1(v13:mutbuf,v14:mutbuf)
  v21:u64 = const() {"value":858112}
  v22:u64 = const() {"value":8}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = const() {"value":4294967294}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v14,v25,v24)
  v26:u64 = const() {"value":0}
  ret(v26)
block b2(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v27:u64 = call(v17,v20,v19) {"function":"f32"}
  v28:u64 = const() {"value":858112}
  v29:u64 = const() {"value":0}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = const() {"value":4}
  v32:u64 = int.add.wrap(v20,v31)
  v33:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v18,v33,v32)
  ret(v29)
end
fn f32(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u8 = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store(v0,v3,v4)
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.shr.checked(v2,v7)
  v9:usize = int.cast(v6) {"mode":"wrap"}
  v10:u8 = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store(v0,v9,v10)
  v11:u64 = const() {"value":2}
  v12:u64 = int.add.wrap(v1,v11)
  v13:u64 = const() {"value":16}
  v14:u64 = int.shr.checked(v2,v13)
  v15:usize = int.cast(v12) {"mode":"wrap"}
  v16:u8 = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store(v0,v15,v16)
  v17:u64 = const() {"value":3}
  v18:u64 = int.add.wrap(v1,v17)
  v19:u64 = const() {"value":24}
  v20:u64 = int.shr.checked(v2,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  v22:u8 = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store(v0,v21,v22)
  v23:u64 = const() {"value":0}
  ret(v23)
end
fn f33(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":858112}
  v3:u64 = const() {"value":56000}
  v4:u64 = const() {"value":8}
  v5:u64 = int.mul.wrap(v1,v4)
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = const() {"value":0}
  v9:u64 = int.add.wrap(v2,v8)
  v10:usize = int.cast(v9) {"mode":"wrap"}
  v11:u64 = buffer.load.u64.le(v0,v10)
  v12:u64 = const() {"value":1}
  v13:u64 = int.add.wrap(v11,v12)
  v14:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v14,v13)
  ret(v8)
end
fn f34(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":858112}
  v5:u64 = const() {"value":16}
  v6:u64 = int.add.wrap(v4,v5)
  v7:usize = int.cast(v6) {"mode":"wrap"}
  v8:u64 = buffer.load.u64.le(v1,v7)
  v9:u64 = const() {"value":5000}
  v10:bool = compare.ge(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1,v2,v3,v8)
block b1(v11:mutbuf,v12:mutbuf)
  v21:u64 = const() {"value":858112}
  v22:u64 = const() {"value":8}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = const() {"value":4294967294}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v12,v25,v24)
  v26:u64 = const() {"value":0}
  ret(v26)
block b2(v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64)
  v27:u64 = const() {"value":858112}
  v28:u64 = const() {"value":107000}
  v29:u64 = const() {"value":16}
  v30:u64 = int.mul.wrap(v20,v29)
  v31:u64 = int.add.wrap(v28,v30)
  v32:u64 = int.add.wrap(v27,v31)
  v33:u64 = const() {"value":0}
  v34:u64 = int.add.wrap(v27,v33)
  v35:usize = int.cast(v34) {"mode":"wrap"}
  v36:u64 = buffer.load.u64.le(v17,v35)
  v37:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v17,v37,v36)
  v38:u64 = const() {"value":107008}
  v39:u64 = int.add.wrap(v38,v30)
  v40:u64 = int.add.wrap(v27,v39)
  v41:u64 = const() {"value":32}
  v42:u64 = int.shl.checked(v19,v41)
  v43:u64 = bit.or(v18,v42)
  v44:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v17,v44,v43)
  v45:u64 = int.add.wrap(v27,v29)
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v20,v46)
  v48:usize = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store.u64.le(v17,v48,v47)
  v49:u64 = call(v16,v17,v33) {"function":"f31"}
  ret(v33)
end
fn f35(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":858112}
  v3:u64 = const() {"value":16}
  v4:u64 = int.add.wrap(v2,v3)
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v1,v5)
  v7:u64 = const() {"value":0}
  jump b1(v0,v1,v6,v7)
block b1(v8:mutbuf,v9:mutbuf,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v8,v9,v10,v11) b3(v8,v9)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v21:u64 = const() {"value":858112}
  v22:u64 = const() {"value":107000}
  v23:u64 = const() {"value":16}
  v24:u64 = int.mul.wrap(v16,v23)
  v25:u64 = int.add.wrap(v22,v24)
  v26:u64 = int.add.wrap(v21,v25)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u64 = buffer.load.u64.le(v14,v27)
  v29:u64 = const() {"value":107008}
  v30:u64 = int.add.wrap(v29,v24)
  v31:u64 = int.add.wrap(v21,v30)
  v32:usize = int.cast(v31) {"mode":"wrap"}
  v33:u64 = buffer.load.u64.le(v14,v32)
  v34:u64 = const() {"value":56000}
  v35:u64 = const() {"value":65535}
  v36:u64 = bit.and(v33,v35)
  v37:u64 = const() {"value":8}
  v38:u64 = int.mul.wrap(v36,v37)
  v39:u64 = int.add.wrap(v34,v38)
  v40:u64 = int.add.wrap(v21,v39)
  v41:usize = int.cast(v40) {"mode":"wrap"}
  v42:u64 = buffer.load.u64.le(v14,v41)
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b5(v13,v14,v15,v16,v28,v33,v42,v44) b4(v13,v14,v15,v16,v28,v33,v42)
block b3(v17:mutbuf,v18:mutbuf)
  v120:u64 = const() {"value":1}
  ret(v120)
block b4(v45:mutbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64)
  v61:u64 = const() {"value":858112}
  v62:u64 = const() {"value":0}
  v63:u64 = int.add.wrap(v61,v62)
  v64:usize = int.cast(v63) {"mode":"wrap"}
  v65:u64 = buffer.load.u64.le(v46,v64)
  v66:bool = compare.gt(v51,v65)
  jump b5(v45,v46,v47,v48,v49,v50,v51,v66)
block b5(v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:bool)
  branch v60 b7(v53,v54,v55,v56,v57,v58,v59,v60) b6(v53,v54,v55,v56,v57,v58,v59)
block b6(v67:mutbuf,v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64)
  v83:u64 = const() {"value":858112}
  v84:u64 = const() {"value":0}
  v85:u64 = int.add.wrap(v83,v84)
  v86:usize = int.cast(v85) {"mode":"wrap"}
  v87:u64 = buffer.load.u64.le(v68,v86)
  v88:bool = compare.ge(v71,v87)
  jump b7(v67,v68,v69,v70,v71,v72,v73,v88)
block b7(v75:mutbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:bool)
  branch v82 b8(v75,v76) b9(v75,v76,v77,v78,v79,v80,v81)
block b8(v89:mutbuf,v90:mutbuf)
  v103:u64 = const() {"value":0}
  ret(v103)
block b9(v96:mutbuf,v97:mutbuf,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64)
  v104:u64 = const() {"value":1}
  v105:u64 = int.sub.wrap(v102,v104)
  v106:u64 = int.sub.wrap(v105,v100)
  v107:u64 = const() {"value":2}
  v108:u64 = int.shr.checked(v106,v107)
  v109:u64 = const() {"value":67108863}
  v110:u64 = bit.and(v108,v109)
  v111:u64 = const() {"value":335544320}
  v112:u64 = const() {"value":32}
  v113:u64 = int.shr.checked(v101,v112)
  v114:u64 = const() {"value":31}
  v115:u64 = int.shl.checked(v113,v114)
  v116:u64 = bit.or(v111,v115)
  v117:u64 = bit.or(v116,v110)
  v118:u64 = call(v96,v100,v117) {"function":"f32"}
  v119:u64 = int.add.wrap(v99,v104)
  jump b1(v96,v97,v98,v119)
end
fn f36(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":2048}
  v6:bool = compare.ge(v3,v5)
  branch v6 b1(v0,v1,v2,v3,v4) b2(v0,v1,v2,v3,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v17:u64 = const() {"value":2436899823}
  v18:u64 = call(v7,v8,v17) {"function":"f31"}
  v19:u64 = const() {"value":4181721568}
  v20:u64 = bit.or(v19,v9)
  v21:u64 = const() {"value":2048}
  v22:u64 = int.sub.wrap(v10,v21)
  v23:u64 = const() {"value":11}
  v24:u64 = int.shl.checked(v22,v23)
  v25:u64 = bit.or(v20,v24)
  v26:u64 = const() {"value":10}
  v27:u64 = int.shl.checked(v11,v26)
  v28:u64 = bit.or(v25,v27)
  v29:u64 = call(v7,v8,v28) {"function":"f31"}
  jump b3(v7,v8)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64)
  v30:u64 = const() {"value":4181722080}
  v31:u64 = bit.or(v30,v14)
  v32:u64 = const() {"value":11}
  v33:u64 = int.shl.checked(v15,v32)
  v34:u64 = bit.or(v31,v33)
  v35:u64 = const() {"value":10}
  v36:u64 = int.shl.checked(v16,v35)
  v37:u64 = bit.or(v34,v36)
  v38:u64 = call(v12,v13,v37) {"function":"f31"}
  jump b3(v12,v13)
block b3(v39:mutbuf,v40:mutbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
end
fn f37(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":2048}
  v6:bool = compare.ge(v3,v5)
  branch v6 b1(v0,v1,v2,v3,v4) b2(v0,v1,v2,v3,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v17:u64 = const() {"value":2436899823}
  v18:u64 = call(v7,v8,v17) {"function":"f31"}
  v19:u64 = const() {"value":4177527264}
  v20:u64 = bit.or(v19,v9)
  v21:u64 = const() {"value":2048}
  v22:u64 = int.sub.wrap(v10,v21)
  v23:u64 = const() {"value":11}
  v24:u64 = int.shl.checked(v22,v23)
  v25:u64 = bit.or(v20,v24)
  v26:u64 = const() {"value":10}
  v27:u64 = int.shl.checked(v11,v26)
  v28:u64 = bit.or(v25,v27)
  v29:u64 = call(v7,v8,v28) {"function":"f31"}
  jump b3(v7,v8)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64)
  v30:u64 = const() {"value":4177527776}
  v31:u64 = bit.or(v30,v14)
  v32:u64 = const() {"value":11}
  v33:u64 = int.shl.checked(v15,v32)
  v34:u64 = bit.or(v31,v33)
  v35:u64 = const() {"value":10}
  v36:u64 = int.shl.checked(v16,v35)
  v37:u64 = bit.or(v34,v36)
  v38:u64 = call(v12,v13,v37) {"function":"f31"}
  jump b3(v12,v13)
block b3(v39:mutbuf,v40:mutbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
end
fn f38(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":2847898621}
  v6:u64 = call(v0,v1,v5) {"function":"f31"}
  v7:u64 = const() {"value":2432697341}
  v8:u64 = call(v0,v1,v7) {"function":"f31"}
  v9:u64 = const() {"value":3510641663}
  v10:u64 = const() {"value":858112}
  v11:u64 = const() {"value":1664}
  v12:u64 = const() {"value":8}
  v13:u64 = int.mul.wrap(v2,v12)
  v14:u64 = int.add.wrap(v11,v13)
  v15:u64 = int.add.wrap(v10,v14)
  v16:usize = int.cast(v15) {"mode":"wrap"}
  v17:u64 = buffer.load.u64.le(v1,v16)
  v18:u64 = const() {"value":10}
  v19:u64 = int.shl.checked(v17,v18)
  v20:u64 = int.add.wrap(v9,v19)
  v21:u64 = call(v0,v1,v20) {"function":"f31"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v2,v22)
  branch v23 b1(v0,v1,v2,v3,v4) b3(v0,v1,v2,v3,v4)
block b1(v24:mutbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64)
  v34:u64 = const() {"value":3531608048}
  v35:u64 = call(v24,v25,v34) {"function":"f31"}
  jump b3(v24,v25,v26,v27,v28)
block b3(v36:mutbuf,v37:mutbuf,v38:u64,v39:u64,v40:u64)
  v41:u64 = const() {"value":0}
  jump b4(v36,v37,v38,v39,v40,v41)
block b4(v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64)
  v48:bool = compare.lt(v47,v45)
  branch v48 b5(v42,v43,v44,v45,v46,v47) b6(v42,v43)
block b5(v49:mutbuf,v50:mutbuf,v51:u64,v52:u64,v53:u64,v54:u64)
  v61:u64 = const() {"value":8}
  v62:u64 = int.mul.wrap(v61,v54)
  v63:u64 = int.add.wrap(v53,v62)
  v64:usize = int.cast(v63) {"mode":"wrap"}
  v65:u64 = buffer.load.u64.le(v50,v64)
  v66:u64 = const() {"value":0}
  v67:bool = compare.eq(v51,v66)
  branch v67 b7(v49,v50,v51,v52,v53,v54,v65) b8(v49,v50,v51,v52,v53,v54,v65)
block b6(v55:mutbuf,v56:mutbuf)
  v117:u64 = const() {"value":0}
  ret(v117)
block b7(v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64)
  v82:u64 = const() {"value":2}
  v83:u64 = int.mul.wrap(v82,v73)
  v84:u64 = const() {"value":64}
  v85:u64 = int.add.wrap(v84,v74)
  v86:u64 = const() {"value":0}
  v87:u64 = call(v68,v69,v83,v85,v86) {"function":"f37"}
  v88:u64 = const() {"value":1}
  v89:u64 = int.add.wrap(v83,v88)
  v90:u64 = call(v68,v69,v89,v85,v88) {"function":"f37"}
  jump b9(v68,v69,v70,v71,v72,v73)
block b8(v75:mutbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v91:u64 = const() {"value":4181721097}
  v92:u64 = const() {"value":11}
  v93:u64 = int.shl.checked(v80,v92)
  v94:u64 = bit.or(v91,v93)
  v95:u64 = call(v75,v76,v94) {"function":"f31"}
  v96:u64 = const() {"value":4181722122}
  v97:u64 = int.shl.checked(v80,v92)
  v98:u64 = bit.or(v96,v97)
  v99:u64 = call(v75,v76,v98) {"function":"f31"}
  v100:u64 = const() {"value":9}
  v101:u64 = const() {"value":64}
  v102:u64 = int.add.wrap(v101,v81)
  v103:u64 = const() {"value":0}
  v104:u64 = call(v75,v76,v100,v102,v103) {"function":"f37"}
  v105:u64 = const() {"value":10}
  v106:u64 = const() {"value":1}
  v107:u64 = call(v75,v76,v105,v102,v106) {"function":"f37"}
  jump b9(v75,v76,v77,v78,v79,v80)
block b9(v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v113:u64)
  v115:u64 = const() {"value":1}
  v116:u64 = int.add.wrap(v113,v115)
  jump b4(v108,v109,v110,v111,v112,v116)
end
fn f39(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:mutbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5,v6)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64,v15:u64)
  v21:u64 = const() {"value":64}
  v22:u64 = const() {"value":8}
  v23:u64 = int.mul.wrap(v22,v15)
  v24:u64 = int.add.wrap(v13,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v11,v25)
  v27:u64 = int.add.wrap(v21,v26)
  v28:u64 = const() {"value":9}
  v29:u64 = const() {"value":0}
  v30:u64 = call(v12,v11,v28,v27,v29) {"function":"f36"}
  v31:u64 = const() {"value":10}
  v32:u64 = const() {"value":1}
  v33:u64 = call(v12,v11,v31,v27,v32) {"function":"f36"}
  v34:u64 = call(v12,v11,v28,v15,v29) {"function":"f37"}
  v35:u64 = call(v12,v11,v31,v15,v32) {"function":"f37"}
  v36:u64 = int.add.wrap(v15,v32)
  jump b1(v11,v12,v13,v14,v36)
block b3(v16:mutbuf,v17:mutbuf)
  v37:u64 = const() {"value":0}
  ret(v37)
end
fn f40(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":858112}
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":8}
  v8:u64 = int.mul.wrap(v7,v2)
  v9:u64 = int.add.wrap(v6,v8)
  v10:u64 = int.add.wrap(v5,v9)
  v11:usize = int.cast(v10) {"mode":"wrap"}
  v12:u64 = buffer.load.u64.le(v0,v11)
  v13:u64 = const() {"value":0}
  v14:bool = compare.eq(v12,v13)
  branch v14 b2(v0,v1,v2,v3,v4,v12,v14) b1(v0,v1,v2,v3,v4,v12)
block b1(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v29:u64 = const() {"value":32}
  v30:u64 = int.add.wrap(v20,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u64 = buffer.load.u64.le(v15,v31)
  v33:bool = compare.ne(v32,v19)
  jump b2(v15,v16,v17,v18,v19,v20,v33)
block b2(v22:mutbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:bool)
  branch v28 b3(v22,v23) b4(v22,v23,v24,v25,v26,v27)
block b3(v34:mutbuf,v35:mutbuf)
  v46:u64 = const() {"value":858112}
  v47:u64 = const() {"value":8}
  v48:u64 = int.add.wrap(v46,v47)
  v49:u64 = const() {"value":4294967295}
  v50:usize = int.cast(v48) {"mode":"wrap"}
  _ = buffer.store.u64.le(v34,v50,v49)
  v51:u64 = const() {"value":0}
  ret(v51)
block b4(v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64)
  v52:u64 = call(v40,v41,v43,v44) {"function":"f39"}
  v53:u64 = const() {"value":0}
  jump b5(v40,v41,v42,v44,v45,v53)
block b5(v54:mutbuf,v55:mutbuf,v56:u64,v58:u64,v59:u64,v60:u64)
  v61:bool = compare.lt(v60,v58)
  branch v61 b6(v54,v55,v56,v58,v59,v60) b7(v54,v55,v56)
block b6(v62:mutbuf,v63:mutbuf,v64:u64,v66:u64,v67:u64,v68:u64)
  v76:u64 = const() {"value":64}
  v77:u64 = const() {"value":40}
  v78:u64 = int.add.wrap(v67,v77)
  v79:u64 = const() {"value":8}
  v80:u64 = int.mul.wrap(v68,v79)
  v81:u64 = int.add.wrap(v78,v80)
  v82:usize = int.cast(v81) {"mode":"wrap"}
  v83:u64 = buffer.load.u64.le(v62,v82)
  v84:u64 = int.add.wrap(v76,v83)
  v85:u64 = const() {"value":9}
  v86:u64 = const() {"value":0}
  v87:u64 = call(v63,v62,v85,v68,v86) {"function":"f36"}
  v88:u64 = const() {"value":10}
  v89:u64 = const() {"value":1}
  v90:u64 = call(v63,v62,v88,v68,v89) {"function":"f36"}
  v91:u64 = call(v63,v62,v85,v84,v86) {"function":"f37"}
  v92:u64 = call(v63,v62,v88,v84,v89) {"function":"f37"}
  v93:u64 = int.add.wrap(v68,v89)
  jump b5(v62,v63,v64,v66,v67,v93)
block b7(v69:mutbuf,v70:mutbuf,v71:u64)
  v94:u64 = const() {"value":0}
  v95:u64 = call(v70,v69,v71,v94) {"function":"f34"}
  ret(v94)
end
fn f41(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":64}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v2,v6)
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v0,v8)
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v2,v11)
  v13:usize = int.cast(v12) {"mode":"wrap"}
  v14:u64 = buffer.load.u64.le(v0,v13)
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v2,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v0,v17)
  v19:u64 = const() {"value":32}
  v20:u64 = int.add.wrap(v2,v19)
  v21:usize = int.cast(v20) {"mode":"wrap"}
  v22:u64 = buffer.load.u64.le(v0,v21)
  v23:u64 = const() {"value":40}
  v24:u64 = int.add.wrap(v2,v23)
  v25:u64 = const() {"value":6}
  v26:bool = compare.eq(v4,v25)
  branch v26 b1(v0,v1,v10,v14,v18) b2(v0,v1,v4,v10,v14,v18,v22,v24)
block b1(v27:mutbuf,v28:mutbuf,v31:u64,v32:u64,v33:u64)
  v45:u64 = call(v28,v27,v32) {"function":"f42"}
  jump b43(v27,v28,v31,v33)
block b2(v36:mutbuf,v37:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v46:u64 = const() {"value":13}
  v47:bool = compare.eq(v39,v46)
  branch v47 b3(v36,v37,v40,v41,v42,v43,v44) b4(v36,v37,v39,v40,v42,v43,v44)
block b3(v48:mutbuf,v49:mutbuf,v52:u64,v53:u64,v54:u64,v55:u64,v56:u64)
  v66:u64 = const() {"value":858112}
  v67:u64 = const() {"value":64}
  v68:u64 = const() {"value":8}
  v69:u64 = int.mul.wrap(v53,v68)
  v70:u64 = int.add.wrap(v67,v69)
  v71:u64 = int.add.wrap(v66,v70)
  v72:usize = int.cast(v71) {"mode":"wrap"}
  v73:u64 = buffer.load.u64.le(v48,v72)
  v74:u64 = const() {"value":4096}
  v75:u64 = int.mul.wrap(v68,v73)
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = int.add.wrap(v66,v76)
  v78:usize = int.cast(v77) {"mode":"wrap"}
  v79:u64 = buffer.load.u64.le(v48,v78)
  v80:u64 = const() {"value":0}
  v81:bool = compare.eq(v79,v80)
  branch v81 b6(v48,v49,v52,v54,v55,v56,v73,v81) b5(v48,v49,v52,v54,v55,v56,v73,v79)
block b4(v57:mutbuf,v58:mutbuf,v60:u64,v61:u64,v63:u64,v64:u64,v65:u64)
  v152:u64 = const() {"value":38}
  v153:bool = compare.eq(v60,v152)
  branch v153 b9(v57,v58) b10(v57,v58,v60,v61,v63,v64,v65)
block b5(v82:mutbuf,v83:mutbuf,v86:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v106:u64 = const() {"value":16}
  v107:u64 = int.add.wrap(v92,v106)
  v108:usize = int.cast(v107) {"mode":"wrap"}
  v109:u64 = buffer.load.u64.le(v82,v108)
  v110:bool = compare.ne(v109,v89)
  jump b6(v82,v83,v86,v88,v89,v90,v91,v110)
block b6(v94:mutbuf,v95:mutbuf,v98:u64,v100:u64,v101:u64,v102:u64,v103:u64,v105:bool)
  branch v105 b7(v94,v95) b8(v94,v95,v98,v100,v101,v102,v103)
block b7(v111:mutbuf,v112:mutbuf)
  v133:u64 = const() {"value":858112}
  v134:u64 = const() {"value":8}
  v135:u64 = int.add.wrap(v133,v134)
  v136:u64 = const() {"value":4294967295}
  v137:usize = int.cast(v135) {"mode":"wrap"}
  _ = buffer.store.u64.le(v111,v137,v136)
  v138:u64 = const() {"value":0}
  ret(v138)
block b8(v122:mutbuf,v123:mutbuf,v126:u64,v128:u64,v129:u64,v130:u64,v131:u64)
  v139:u64 = call(v122,v123,v130,v129) {"function":"f39"}
  v140:u64 = const() {"value":2432697312}
  v141:u64 = call(v123,v122,v140) {"function":"f31"}
  v142:u64 = const() {"value":4043310608}
  v143:u64 = call(v123,v122,v142) {"function":"f31"}
  v144:u64 = const() {"value":2}
  v145:u64 = call(v123,v122,v144) {"function":"f43"}
  v146:u64 = const() {"value":1}
  v147:u64 = call(v123,v122,v131,v146) {"function":"f34"}
  v148:u64 = const() {"value":2852127721}
  v149:u64 = call(v123,v122,v148) {"function":"f31"}
  v150:u64 = const() {"value":2432697872}
  v151:u64 = call(v123,v122,v150) {"function":"f31"}
  jump b43(v122,v123,v126,v128)
block b9(v154:mutbuf,v155:mutbuf)
  v172:u64 = const() {"value":0}
  ret(v172)
block b10(v163:mutbuf,v164:mutbuf,v166:u64,v167:u64,v169:u64,v170:u64,v171:u64)
  v173:u64 = const() {"value":8}
  v174:bool = compare.eq(v166,v173)
  branch v174 b11(v163,v164,v167,v169,v171) b12(v163,v164,v166,v167,v169,v170,v171)
block b11(v175:mutbuf,v176:mutbuf,v179:u64,v181:u64,v183:u64)
  v193:u64 = const() {"value":9}
  v194:u64 = const() {"value":64}
  v195:usize = int.cast(v183) {"mode":"wrap"}
  v196:u64 = buffer.load.u64.le(v175,v195)
  v197:u64 = int.add.wrap(v194,v196)
  v198:u64 = const() {"value":1}
  v199:u64 = call(v176,v175,v193,v197,v198) {"function":"f36"}
  jump b43(v175,v176,v179,v181)
block b12(v184:mutbuf,v185:mutbuf,v187:u64,v188:u64,v190:u64,v191:u64,v192:u64)
  v200:u64 = const() {"value":64}
  v201:usize = int.cast(v192) {"mode":"wrap"}
  v202:u64 = buffer.load.u64.le(v184,v201)
  v203:u64 = int.add.wrap(v200,v202)
  v204:u64 = const() {"value":9}
  v205:u64 = const() {"value":0}
  v206:u64 = call(v185,v184,v204,v203,v205) {"function":"f36"}
  v207:u64 = const() {"value":1}
  v208:bool = compare.gt(v191,v207)
  branch v208 b13(v184,v185,v187,v188,v190,v191,v192,v203) b15(v184,v185,v187,v188,v190,v191,v192,v203)
block b13(v209:mutbuf,v210:mutbuf,v212:u64,v213:u64,v215:u64,v216:u64,v217:u64,v218:u64)
  v229:u64 = const() {"value":10}
  v230:u64 = const() {"value":64}
  v231:u64 = const() {"value":8}
  v232:u64 = int.add.wrap(v217,v231)
  v233:usize = int.cast(v232) {"mode":"wrap"}
  v234:u64 = buffer.load.u64.le(v209,v233)
  v235:u64 = int.add.wrap(v230,v234)
  v236:u64 = const() {"value":0}
  v237:u64 = call(v210,v209,v229,v235,v236) {"function":"f36"}
  jump b15(v209,v210,v212,v213,v215,v216,v217,v218)
block b15(v238:mutbuf,v239:mutbuf,v241:u64,v242:u64,v244:u64,v245:u64,v246:u64,v247:u64)
  v248:u64 = const() {"value":2}
  v249:bool = compare.gt(v245,v248)
  branch v249 b16(v238,v239,v241,v242,v244,v246,v247) b18(v238,v239,v241,v242,v244,v246,v247)
block b16(v250:mutbuf,v251:mutbuf,v253:u64,v254:u64,v256:u64,v258:u64,v259:u64)
  v270:u64 = const() {"value":11}
  v271:u64 = const() {"value":64}
  v272:u64 = const() {"value":16}
  v273:u64 = int.add.wrap(v258,v272)
  v274:usize = int.cast(v273) {"mode":"wrap"}
  v275:u64 = buffer.load.u64.le(v250,v274)
  v276:u64 = int.add.wrap(v271,v275)
  v277:u64 = const() {"value":0}
  v278:u64 = call(v251,v250,v270,v276,v277) {"function":"f36"}
  jump b18(v250,v251,v253,v254,v256,v258,v259)
block b18(v279:mutbuf,v280:mutbuf,v282:u64,v283:u64,v285:u64,v287:u64,v288:u64)
  v289:u64 = const() {"value":37}
  v290:bool = compare.eq(v282,v289)
  branch v290 b19(v279,v280,v283,v288) b20(v279,v280,v282,v283,v285,v287,v288)
block b19(v291:mutbuf,v292:mutbuf,v295:u64,v300:u64)
  v311:u64 = const() {"value":10}
  v312:u64 = const() {"value":1}
  v313:u64 = call(v292,v291,v311,v300,v312) {"function":"f36"}
  v314:u64 = const() {"value":9}
  v315:u64 = const() {"value":0}
  v316:u64 = call(v292,v291,v314,v295,v315) {"function":"f37"}
  v317:u64 = call(v292,v291,v311,v295,v312) {"function":"f37"}
  ret(v315)
block b20(v301:mutbuf,v302:mutbuf,v304:u64,v305:u64,v307:u64,v309:u64,v310:u64)
  v318:u64 = const() {"value":34}
  v319:bool = compare.eq(v304,v318)
  v320:u64 = const() {"value":39}
  v321:bool = compare.eq(v304,v320)
  v322:bool = bool.or(v319,v321)
  branch v322 b21(v301,v302,v304,v309,v310) b22(v301,v302,v304,v305,v307,v309,v310)
block b21(v323:mutbuf,v324:mutbuf,v326:u64,v331:u64,v332:u64)
  v343:u64 = const() {"value":39}
  v344:bool = compare.eq(v326,v343)
  v345:u64 = const() {"value":1}
  v346:u64 = const() {"value":0}
  v347:u64 = select(v344,v345,v346)
  v348:u64 = call(v324,v323,v331,v332,v347) {"function":"f49"}
  ret(v346)
block b22(v333:mutbuf,v334:mutbuf,v336:u64,v337:u64,v339:u64,v341:u64,v342:u64)
  v349:u64 = const() {"value":35}
  v350:bool = compare.eq(v336,v349)
  branch v350 b23(v333,v334,v337,v339,v342) b24(v333,v334,v336,v337,v339,v341,v342)
block b23(v351:mutbuf,v352:mutbuf,v355:u64,v357:u64,v360:u64)
  v371:u64 = const() {"value":11}
  v372:u64 = call(v352,v351,v371,v360) {"function":"f44"}
  v373:u64 = const() {"value":3670019369}
  v374:u64 = call(v352,v351,v373) {"function":"f31"}
  jump b43(v351,v352,v355,v357)
block b24(v361:mutbuf,v362:mutbuf,v364:u64,v365:u64,v367:u64,v369:u64,v370:u64)
  v375:u64 = const() {"value":36}
  v376:bool = compare.eq(v364,v375)
  branch v376 b25(v361,v362,v370) b26(v361,v362,v364,v365,v367,v369,v370)
block b25(v377:mutbuf,v378:mutbuf,v386:u64)
  v397:u64 = const() {"value":3670019435}
  v398:u64 = call(v378,v377,v397) {"function":"f31"}
  v399:u64 = const() {"value":12}
  v400:u64 = call(v378,v377,v399,v386) {"function":"f44"}
  v401:u64 = const() {"value":0}
  ret(v401)
block b26(v387:mutbuf,v388:mutbuf,v390:u64,v391:u64,v393:u64,v395:u64,v396:u64)
  v402:u64 = const() {"value":31}
  v403:bool = compare.eq(v390,v402)
  branch v403 b27(v387,v388,v395,v396) b28(v387,v388,v390,v391,v393,v396)
block b27(v404:mutbuf,v405:mutbuf,v412:u64,v413:u64)
  v424:u64 = const() {"value":12}
  v425:u64 = const() {"value":64}
  v426:u64 = const() {"value":24}
  v427:u64 = int.add.wrap(v412,v426)
  v428:usize = int.cast(v427) {"mode":"wrap"}
  v429:u64 = buffer.load.u64.le(v404,v428)
  v430:u64 = int.add.wrap(v425,v429)
  v431:u64 = const() {"value":0}
  v432:u64 = call(v405,v404,v424,v430,v431) {"function":"f36"}
  v433:u64 = const() {"value":13}
  v434:u64 = const() {"value":1}
  v435:u64 = call(v405,v404,v433,v413,v434) {"function":"f36"}
  v436:u64 = call(v405,v404) {"function":"f45"}
  ret(v431)
block b28(v414:mutbuf,v415:mutbuf,v417:u64,v418:u64,v420:u64,v423:u64)
  v437:u64 = const() {"value":9}
  v438:bool = compare.ge(v417,v437)
  v439:u64 = const() {"value":12}
  v440:bool = compare.le(v417,v439)
  v441:bool = bool.and(v438,v440)
  branch v441 b29(v414,v415,v417,v418,v420,v423) b30(v414,v415,v417,v418,v420)
block b29(v442:mutbuf,v443:mutbuf,v445:u64,v446:u64,v448:u64,v451:u64)
  v462:u64 = call(v443,v442,v445,v451) {"function":"f44"}
  v463:u64 = const() {"value":10}
  v464:bool = compare.eq(v445,v463)
  v465:u64 = const() {"value":12}
  v466:bool = compare.eq(v445,v465)
  v467:bool = bool.or(v464,v466)
  branch v467 b31(v442,v443) b43(v442,v443,v446,v448)
block b30(v452:mutbuf,v453:mutbuf,v455:u64,v456:u64,v458:u64)
  v489:u64 = const() {"value":14}
  v490:bool = compare.eq(v455,v489)
  branch v490 b33(v452,v453,v456,v458) b34(v452,v453,v455,v456,v458)
block b31(v468:mutbuf,v469:mutbuf)
  v488:u64 = const() {"value":0}
  ret(v488)
block b33(v491:mutbuf,v492:mutbuf,v495:u64,v497:u64)
  v511:u64 = const() {"value":4043309375}
  v512:u64 = call(v492,v491,v511) {"function":"f31"}
  v513:u64 = const() {"value":2592805193}
  v514:u64 = call(v492,v491,v513) {"function":"f31"}
  jump b43(v491,v492,v495,v497)
block b34(v501:mutbuf,v502:mutbuf,v504:u64,v505:u64,v507:u64)
  v515:u64 = const() {"value":15}
  v516:bool = compare.ge(v504,v515)
  branch v516 b35(v501,v502,v504,v505,v507) b43(v501,v502,v505,v507)
block b35(v517:mutbuf,v518:mutbuf,v520:u64,v521:u64,v523:u64)
  v537:u64 = call(v518,v517,v520,v523) {"function":"f46"}
  jump b43(v517,v518,v521,v523)
block b43(v596:mutbuf,v597:mutbuf,v600:u64,v602:u64)
  v605:u64 = const() {"value":8}
  v606:bool = compare.eq(v602,v605)
  branch v606 b44(v596,v597,v600) b45(v596,v597,v600,v602)
block b44(v607:mutbuf,v608:mutbuf,v611:u64)
  v625:u64 = const() {"value":1392516393}
  v626:u64 = call(v608,v607,v625) {"function":"f31"}
  jump b49(v607,v608,v611)
block b45(v616:mutbuf,v617:mutbuf,v620:u64,v622:u64)
  v627:u64 = const() {"value":32}
  v628:bool = compare.eq(v622,v627)
  branch v628 b46(v616,v617,v620) b49(v616,v617,v620)
block b46(v629:mutbuf,v630:mutbuf,v633:u64)
  v647:u64 = const() {"value":705233897}
  v648:u64 = call(v630,v629,v647) {"function":"f31"}
  jump b49(v629,v630,v633)
block b49(v658:mutbuf,v659:mutbuf,v662:u64)
  v667:u64 = const() {"value":9}
  v668:u64 = const() {"value":0}
  v669:u64 = call(v659,v658,v667,v662,v668) {"function":"f37"}
  v670:u64 = const() {"value":31}
  v671:u64 = const() {"value":1}
  v672:u64 = call(v659,v658,v670,v662,v671) {"function":"f37"}
  ret(v668)
end
fn f42(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":3531603977}
  v4:u64 = const() {"value":65535}
  v5:u64 = bit.and(v2,v4)
  v6:u64 = const() {"value":5}
  v7:u64 = int.shl.checked(v5,v6)
  v8:u64 = bit.or(v3,v7)
  v9:u64 = call(v0,v1,v8) {"function":"f31"}
  v10:u64 = const() {"value":1}
  jump b1(v0,v1,v2,v10)
block b1(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v15:u64 = const() {"value":4}
  v16:bool = compare.lt(v14,v15)
  branch v16 b2(v11,v12,v13,v14) b3(v11,v12)
block b2(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v25:u64 = const() {"value":16}
  v26:u64 = int.mul.wrap(v20,v25)
  v27:u64 = int.shr.checked(v19,v26)
  v28:u64 = const() {"value":65535}
  v29:u64 = bit.and(v27,v28)
  v30:u64 = const() {"value":0}
  v31:bool = compare.ne(v29,v30)
  branch v31 b4(v17,v18,v19,v20,v29) b6(v17,v18,v19,v20)
block b3(v21:mutbuf,v22:mutbuf)
  v57:u64 = const() {"value":0}
  ret(v57)
block b4(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64)
  v42:u64 = const() {"value":4068474889}
  v43:u64 = const() {"value":21}
  v44:u64 = int.shl.checked(v35,v43)
  v45:u64 = bit.or(v42,v44)
  v46:u64 = const() {"value":5}
  v47:u64 = int.shl.checked(v36,v46)
  v48:u64 = bit.or(v45,v47)
  v49:u64 = call(v32,v33,v48) {"function":"f31"}
  jump b6(v32,v33,v34,v35)
block b6(v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":1}
  v56:u64 = int.add.wrap(v53,v55)
  jump b1(v50,v51,v52,v56)
end
fn f43(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1409286272}
  v4:u64 = bit.or(v3,v2)
  v5:u64 = call(v0,v1,v4) {"function":"f31"}
  v6:u64 = const() {"value":3531606720}
  v7:u64 = call(v0,v1,v6) {"function":"f31"}
  v8:u64 = const() {"value":3531606984}
  v9:u64 = call(v0,v1,v8) {"function":"f31"}
  v10:u64 = const() {"value":3556769793}
  v11:u64 = call(v0,v1,v10) {"function":"f31"}
  v12:u64 = const() {"value":0}
  ret(v12)
end
fn f44(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":12}
  v5:u64 = const() {"value":1}
  v6:u64 = call(v0,v1,v4,v3,v5) {"function":"f36"}
  v7:u64 = const() {"value":3943432543}
  v8:u64 = call(v0,v1,v7) {"function":"f31"}
  v9:u64 = const() {"value":3}
  v10:u64 = call(v0,v1,v9) {"function":"f43"}
  v11:u64 = const() {"value":11}
  v12:bool = compare.ge(v2,v11)
  branch v12 b1(v0,v1,v2) b3(v0,v1,v2)
block b1(v13:mutbuf,v14:mutbuf,v15:u64)
  v21:u64 = const() {"value":3406430604}
  v22:u64 = call(v13,v14,v21) {"function":"f31"}
  v23:u64 = const() {"value":4043317663}
  v24:u64 = call(v13,v14,v23) {"function":"f31"}
  v25:u64 = const() {"value":2}
  v26:u64 = call(v13,v14,v25) {"function":"f43"}
  jump b3(v13,v14,v15)
block b3(v27:mutbuf,v28:mutbuf,v29:u64)
  v31:u64 = const() {"value":2869559593}
  v32:u64 = call(v27,v28,v31) {"function":"f31"}
  v33:u64 = const() {"value":9}
  v34:bool = compare.eq(v29,v33)
  branch v34 b4(v27,v28) b5(v27,v28,v29)
block b4(v35:mutbuf,v36:mutbuf)
  v43:u64 = const() {"value":960495913}
  v44:u64 = call(v35,v36,v43) {"function":"f31"}
  jump b12(v35,v36)
block b5(v39:mutbuf,v40:mutbuf,v41:u64)
  v45:u64 = const() {"value":10}
  v46:bool = compare.eq(v41,v45)
  branch v46 b6(v39,v40) b7(v39,v40,v41)
block b6(v47:mutbuf,v48:mutbuf)
  v55:u64 = const() {"value":956301611}
  v56:u64 = call(v47,v48,v55) {"function":"f31"}
  jump b12(v47,v48)
block b7(v51:mutbuf,v52:mutbuf,v53:u64)
  v57:u64 = const() {"value":11}
  v58:bool = compare.eq(v53,v57)
  branch v58 b8(v51,v52) b9(v51,v52)
block b8(v59:mutbuf,v60:mutbuf)
  v67:u64 = const() {"value":4181721385}
  v68:u64 = call(v59,v60,v67) {"function":"f31"}
  jump b12(v59,v60)
block b9(v63:mutbuf,v64:mutbuf)
  v69:u64 = const() {"value":4177527083}
  v70:u64 = call(v63,v64,v69) {"function":"f31"}
  jump b12(v63,v64)
block b12(v79:mutbuf,v80:mutbuf)
  v83:u64 = const() {"value":0}
  ret(v83)
end
fn f45(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":3943498079}
  v3:u64 = call(v0,v1,v2) {"function":"f31"}
  v4:u64 = const() {"value":9}
  v5:u64 = call(v0,v1,v4) {"function":"f43"}
  v6:u64 = const() {"value":3406430637}
  v7:u64 = call(v0,v1,v6) {"function":"f31"}
  v8:u64 = const() {"value":3943498111}
  v9:u64 = call(v0,v1,v8) {"function":"f31"}
  v10:u64 = call(v0,v1,v4) {"function":"f43"}
  v11:u64 = const() {"value":2869559593}
  v12:u64 = call(v0,v1,v11) {"function":"f31"}
  v13:u64 = const() {"value":3019899051}
  v14:u64 = call(v0,v1,v13) {"function":"f31"}
  v15:u64 = const() {"value":956301612}
  v16:u64 = call(v0,v1,v15) {"function":"f31"}
  v17:u64 = const() {"value":2432697641}
  v18:u64 = call(v0,v1,v17) {"function":"f31"}
  v19:u64 = const() {"value":4043310443}
  v20:u64 = call(v0,v1,v19) {"function":"f31"}
  v21:u64 = const() {"value":1426063265}
  v22:u64 = call(v0,v1,v21) {"function":"f31"}
  v23:u64 = const() {"value":0}
  ret(v23)
end
fn f46(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":40}
  v5:bool = compare.eq(v2,v4)
  v6:u64 = const() {"value":41}
  v7:bool = compare.eq(v2,v6)
  v8:bool = bool.or(v5,v7)
  v9:u64 = const() {"value":42}
  v10:bool = compare.eq(v2,v9)
  v11:bool = bool.or(v8,v10)
  branch v11 b1(v0,v1,v2,v3) b2(v0,v1,v2,v3)
block b1(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:u64 = const() {"value":40}
  v21:bool = compare.eq(v14,v20)
  branch v21 b3(v12,v13,v14,v15) b4(v12,v13,v14,v15)
block b2(v16:mutbuf,v17:mutbuf,v18:u64,v19:u64)
  v106:u64 = const() {"value":43}
  v107:bool = compare.eq(v18,v106)
  branch v107 b15(v16,v17) b16(v16,v17,v18,v19)
block b3(v22:mutbuf,v23:mutbuf,v24:u64,v25:u64)
  v30:u64 = const() {"value":2869559593}
  v31:u64 = call(v22,v23,v30) {"function":"f31"}
  v32:u64 = const() {"value":3}
  v33:u64 = call(v22,v23,v32) {"function":"f43"}
  jump b11(v22,v23,v24,v25)
block b4(v26:mutbuf,v27:mutbuf,v28:u64,v29:u64)
  v34:u64 = const() {"value":41}
  v35:bool = compare.eq(v28,v34)
  branch v35 b5(v26,v27,v28,v29) b6(v26,v27,v28,v29)
block b5(v36:mutbuf,v37:mutbuf,v38:u64,v39:u64)
  v44:u64 = const() {"value":3943301417}
  v45:u64 = call(v36,v37,v44) {"function":"f31"}
  v46:u64 = const() {"value":2}
  v47:u64 = call(v36,v37,v46) {"function":"f43"}
  jump b11(v36,v37,v38,v39)
block b6(v40:mutbuf,v41:mutbuf,v42:u64,v43:u64)
  v48:u64 = const() {"value":64}
  v49:bool = compare.eq(v43,v48)
  branch v49 b7(v40,v41,v42,v43) b9(v40,v41,v42,v43)
block b7(v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v58:u64 = const() {"value":2613738796}
  v59:u64 = call(v50,v51,v58) {"function":"f31"}
  v60:u64 = const() {"value":4043309471}
  v61:u64 = call(v50,v51,v60) {"function":"f31"}
  v62:u64 = const() {"value":0}
  v63:u64 = call(v50,v51,v62) {"function":"f43"}
  jump b9(v50,v51,v52,v53)
block b9(v64:mutbuf,v65:mutbuf,v66:u64,v67:u64)
  v68:u64 = const() {"value":2601155881}
  v69:u64 = call(v64,v65,v68) {"function":"f31"}
  jump b11(v64,v65,v66,v67)
block b11(v74:mutbuf,v75:mutbuf,v76:u64,v77:u64)
  v78:u64 = const() {"value":64}
  v79:bool = compare.ne(v77,v78)
  v80:u64 = const() {"value":41}
  v81:bool = compare.ne(v76,v80)
  v82:bool = bool.and(v79,v81)
  branch v82 b12(v74,v75,v77) b14(v74,v75)
block b12(v83:mutbuf,v84:mutbuf,v86:u64)
  v91:u64 = const() {"value":8}
  v92:bool = compare.eq(v86,v91)
  v93:u64 = const() {"value":3544775980}
  v94:u64 = const() {"value":3546348844}
  v95:u64 = select(v92,v93,v94)
  v96:u64 = call(v83,v84,v95) {"function":"f31"}
  v97:u64 = const() {"value":4043309471}
  v98:u64 = call(v83,v84,v97) {"function":"f31"}
  v99:u64 = const() {"value":0}
  v100:u64 = call(v83,v84,v99) {"function":"f43"}
  jump b14(v83,v84)
block b14(v101:mutbuf,v102:mutbuf)
  v105:u64 = const() {"value":0}
  ret(v105)
block b15(v108:mutbuf,v109:mutbuf)
  v116:u64 = const() {"value":4043309375}
  v117:u64 = call(v108,v109,v116) {"function":"f31"}
  v118:u64 = const() {"value":2594117609}
  v119:u64 = call(v108,v109,v118) {"function":"f31"}
  v120:u64 = const() {"value":0}
  ret(v120)
block b16(v112:mutbuf,v113:mutbuf,v114:u64,v115:u64)
  v121:u64 = const() {"value":44}
  v122:bool = compare.ge(v114,v121)
  v123:u64 = const() {"value":47}
  v124:bool = compare.le(v114,v123)
  v125:bool = bool.and(v122,v124)
  branch v125 b17(v112,v113,v114) b18(v112,v113,v114,v115)
block b17(v126:mutbuf,v127:mutbuf,v128:u64)
  v134:u64 = const() {"value":3943301439}
  v135:u64 = call(v126,v127,v134) {"function":"f31"}
  v136:u64 = const() {"value":44}
  v137:bool = compare.eq(v128,v136)
  branch v137 b19(v126,v127) b20(v126,v127,v128)
block b18(v130:mutbuf,v131:mutbuf,v132:u64,v133:u64)
  v187:u64 = const() {"value":32}
  v188:bool = compare.eq(v132,v187)
  v189:u64 = const() {"value":33}
  v190:bool = compare.eq(v132,v189)
  v191:bool = bool.or(v188,v190)
  branch v191 b28(v130,v131,v132) b29(v130,v131,v132,v133)
block b19(v138:mutbuf,v139:mutbuf)
  v146:u64 = const() {"value":2594154473}
  v147:u64 = call(v138,v139,v146) {"function":"f31"}
  jump b27(v138,v139)
block b20(v142:mutbuf,v143:mutbuf,v144:u64)
  v148:u64 = const() {"value":45}
  v149:bool = compare.eq(v144,v148)
  branch v149 b21(v142,v143) b22(v142,v143,v144)
block b21(v150:mutbuf,v151:mutbuf)
  v158:u64 = const() {"value":2594162665}
  v159:u64 = call(v150,v151,v158) {"function":"f31"}
  jump b27(v150,v151)
block b22(v154:mutbuf,v155:mutbuf,v156:u64)
  v160:u64 = const() {"value":46}
  v161:bool = compare.eq(v156,v160)
  branch v161 b23(v154,v155) b24(v154,v155)
block b23(v162:mutbuf,v163:mutbuf)
  v170:u64 = const() {"value":2594166761}
  v171:u64 = call(v162,v163,v170) {"function":"f31"}
  jump b27(v162,v163)
block b24(v166:mutbuf,v167:mutbuf)
  v172:u64 = const() {"value":2594158569}
  v173:u64 = call(v166,v167,v172) {"function":"f31"}
  jump b27(v166,v167)
block b27(v182:mutbuf,v183:mutbuf)
  v186:u64 = const() {"value":0}
  ret(v186)
block b28(v192:mutbuf,v193:mutbuf,v194:u64)
  v200:u64 = const() {"value":4043309407}
  v201:u64 = call(v192,v193,v200) {"function":"f31"}
  v202:u64 = const() {"value":1}
  v203:u64 = call(v192,v193,v202) {"function":"f43"}
  v204:u64 = const() {"value":2596931884}
  v205:u64 = call(v192,v193,v204) {"function":"f31"}
  v206:u64 = const() {"value":32}
  v207:bool = compare.eq(v194,v206)
  branch v207 b30(v192,v193) b31(v192,v193)
block b29(v196:mutbuf,v197:mutbuf,v198:u64,v199:u64)
  v224:u64 = const() {"value":15}
  v225:bool = compare.eq(v198,v224)
  v226:u64 = const() {"value":20}
  v227:bool = compare.eq(v198,v226)
  v228:bool = bool.or(v225,v227)
  branch v228 b33(v196,v197) b34(v196,v197,v198,v199)
block b30(v208:mutbuf,v209:mutbuf)
  v216:u64 = const() {"value":2852914153}
  v217:u64 = call(v208,v209,v216) {"function":"f31"}
  jump b66(v208,v209)
block b31(v212:mutbuf,v213:mutbuf)
  v218:u64 = const() {"value":2601166217}
  v219:u64 = call(v212,v213,v218) {"function":"f31"}
  jump b66(v212,v213)
block b33(v229:mutbuf,v230:mutbuf)
  v237:u64 = const() {"value":3926524201}
  v238:u64 = call(v229,v230,v237) {"function":"f31"}
  jump b66(v229,v230)
block b34(v233:mutbuf,v234:mutbuf,v235:u64,v236:u64)
  v239:u64 = const() {"value":16}
  v240:bool = compare.eq(v235,v239)
  v241:u64 = const() {"value":21}
  v242:bool = compare.eq(v235,v241)
  v243:bool = bool.or(v240,v242)
  branch v243 b35(v233,v234) b36(v233,v234,v235,v236)
block b35(v244:mutbuf,v245:mutbuf)
  v252:u64 = const() {"value":2852782377}
  v253:u64 = call(v244,v245,v252) {"function":"f31"}
  jump b66(v244,v245)
block b36(v248:mutbuf,v249:mutbuf,v250:u64,v251:u64)
  v254:u64 = const() {"value":17}
  v255:bool = compare.eq(v250,v254)
  branch v255 b37(v248,v249) b38(v248,v249,v250,v251)
block b37(v256:mutbuf,v257:mutbuf)
  v264:u64 = const() {"value":2869559593}
  v265:u64 = call(v256,v257,v264) {"function":"f31"}
  jump b66(v256,v257)
block b38(v260:mutbuf,v261:mutbuf,v262:u64,v263:u64)
  v266:u64 = const() {"value":18}
  v267:bool = compare.eq(v262,v266)
  branch v267 b39(v260,v261) b40(v260,v261,v262,v263)
block b39(v268:mutbuf,v269:mutbuf)
  v276:u64 = const() {"value":3943301417}
  v277:u64 = call(v268,v269,v276) {"function":"f31"}
  jump b66(v268,v269)
block b40(v272:mutbuf,v273:mutbuf,v274:u64,v275:u64)
  v278:u64 = const() {"value":19}
  v279:bool = compare.eq(v274,v278)
  branch v279 b41(v272,v273) b42(v272,v273,v274,v275)
block b41(v280:mutbuf,v281:mutbuf)
  v288:u64 = const() {"value":2601155881}
  v289:u64 = call(v280,v281,v288) {"function":"f31"}
  jump b66(v280,v281)
block b42(v284:mutbuf,v285:mutbuf,v286:u64,v287:u64)
  v290:u64 = const() {"value":22}
  v291:bool = compare.eq(v286,v290)
  branch v291 b43(v284,v285) b44(v284,v285,v286,v287)
block b43(v292:mutbuf,v293:mutbuf)
  v300:u64 = const() {"value":3389653289}
  v301:u64 = call(v292,v293,v300) {"function":"f31"}
  jump b66(v292,v293)
block b44(v296:mutbuf,v297:mutbuf,v298:u64,v299:u64)
  v302:u64 = const() {"value":23}
  v303:bool = compare.eq(v298,v302)
  v304:u64 = const() {"value":24}
  v305:bool = compare.eq(v298,v304)
  v306:bool = bool.or(v303,v305)
  branch v306 b45(v296,v297,v298,v299) b46(v296,v297,v298)
block b45(v307:mutbuf,v308:mutbuf,v309:u64,v310:u64)
  v315:u64 = const() {"value":4043309407}
  v316:u64 = const() {"value":10}
  v317:u64 = int.shl.checked(v310,v316)
  v318:u64 = bit.or(v315,v317)
  v319:u64 = call(v307,v308,v318) {"function":"f31"}
  v320:u64 = const() {"value":3}
  v321:u64 = call(v307,v308,v320) {"function":"f43"}
  v322:u64 = const() {"value":23}
  v323:bool = compare.eq(v309,v322)
  v324:u64 = const() {"value":2596938025}
  v325:u64 = const() {"value":2596939049}
  v326:u64 = select(v323,v324,v325)
  v327:u64 = call(v307,v308,v326) {"function":"f31"}
  jump b66(v307,v308)
block b46(v311:mutbuf,v312:mutbuf,v313:u64)
  v328:u64 = const() {"value":3943301439}
  v329:u64 = call(v311,v312,v328) {"function":"f31"}
  v330:u64 = const() {"value":0}
  v331:u64 = const() {"value":26}
  v332:bool = compare.eq(v313,v331)
  branch v332 b47(v311,v312) b48(v311,v312,v313,v330)
block b47(v333:mutbuf,v334:mutbuf)
  v343:u64 = const() {"value":1}
  jump b58(v333,v334,v343)
block b48(v338:mutbuf,v339:mutbuf,v340:u64,v342:u64)
  v344:u64 = const() {"value":27}
  v345:bool = compare.eq(v340,v344)
  branch v345 b49(v338,v339) b50(v338,v339,v340,v342)
block b49(v346:mutbuf,v347:mutbuf)
  v356:u64 = const() {"value":3}
  jump b58(v346,v347,v356)
block b50(v351:mutbuf,v352:mutbuf,v353:u64,v355:u64)
  v357:u64 = const() {"value":28}
  v358:bool = compare.eq(v353,v357)
  branch v358 b51(v351,v352) b52(v351,v352,v353,v355)
block b51(v359:mutbuf,v360:mutbuf)
  v369:u64 = const() {"value":9}
  jump b58(v359,v360,v369)
block b52(v364:mutbuf,v365:mutbuf,v366:u64,v368:u64)
  v370:u64 = const() {"value":29}
  v371:bool = compare.eq(v366,v370)
  branch v371 b53(v364,v365) b54(v364,v365,v366,v368)
block b53(v372:mutbuf,v373:mutbuf)
  v382:u64 = const() {"value":8}
  jump b58(v372,v373,v382)
block b54(v377:mutbuf,v378:mutbuf,v379:u64,v381:u64)
  v383:u64 = const() {"value":30}
  v384:bool = compare.eq(v379,v383)
  v385:u64 = const() {"value":2}
  v386:u64 = select(v384,v385,v381)
  jump b58(v377,v378,v386)
block b58(v402:mutbuf,v403:mutbuf,v406:u64)
  v407:u64 = const() {"value":2594113513}
  v408:u64 = const() {"value":1}
  v409:u64 = bit.xor(v406,v408)
  v410:u64 = const() {"value":12}
  v411:u64 = int.shl.checked(v409,v410)
  v412:u64 = bit.or(v407,v411)
  v413:u64 = call(v402,v403,v412) {"function":"f31"}
  jump b66(v402,v403)
block b66(v442:mutbuf,v443:mutbuf)
  v446:u64 = const() {"value":0}
  ret(v446)
end
fn f47(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1048568}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v0,v4)
  v6:u64 = int.sub.wrap(v5,v1)
  v7:u64 = const() {"value":48}
  v8:bool = compare.lt(v6,v7)
  branch v8 b2(v0,v1,v2,v8) b1(v0,v1,v2)
block b1(v9:mutbuf,v10:u64,v11:u64)
  v17:usize = int.cast(v10) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v9,v17)
  v19:u64 = const() {"value":3}
  v20:bool = compare.ne(v18,v19)
  jump b2(v9,v10,v11,v20)
block b2(v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v13) b4(v13,v14,v15)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":40}
  v29:u64 = int.add.wrap(v25,v28)
  v30:usize = int.cast(v29) {"mode":"wrap"}
  v31:u64 = buffer.load.u64.le(v24,v30)
  v32:bool = compare.eq(v31,v26)
  v33:u64 = const() {"value":1}
  v34:u64 = const() {"value":0}
  v35:u64 = select(v32,v33,v34)
  ret(v35)
end
fn f48(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1984}
  v4:bool = compare.ge(v2,v3)
  v5:u64 = const() {"value":3520}
  v6:bool = compare.lt(v2,v5)
  v7:bool = bool.and(v4,v6)
  branch v7 b1(v0,v1,v2) b6(v0)
block b1(v8:mutbuf,v9:u64,v10:u64)
  v14:u64 = const() {"value":1}
  v15:u64 = const() {"value":1984}
  v16:u64 = int.sub.wrap(v10,v15)
  v17:u64 = const() {"value":8}
  v18:u64 = int.shr.checked(v16,v17)
  v19:u64 = int.add.wrap(v14,v18)
  v20:u64 = const() {"value":858112}
  v21:u64 = const() {"value":1664}
  v22:u64 = int.add.wrap(v20,v21)
  v23:u64 = int.mul.wrap(v9,v17)
  v24:u64 = int.add.wrap(v22,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v8,v25)
  v27:bool = compare.lt(v26,v19)
  branch v27 b3(v8,v19,v24) b6(v8)
block b3(v28:mutbuf,v31:u64,v32:u64)
  v38:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v28,v38,v31)
  jump b6(v28)
block b6(v44:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
end
fn f49(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":12}
  v6:u64 = const() {"value":64}
  v7:u64 = const() {"value":24}
  v8:u64 = int.add.wrap(v2,v7)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  v10:u64 = buffer.load.u64.le(v1,v9)
  v11:u64 = int.add.wrap(v6,v10)
  v12:u64 = const() {"value":0}
  v13:u64 = call(v0,v1,v5,v11,v12) {"function":"f36"}
  v14:bool = compare.eq(v4,v12)
  branch v14 b1(v0,v1,v2,v3,v4) b2(v0,v1,v3,v4,v3)
block b1(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64)
  v27:u64 = const() {"value":13}
  v28:u64 = const() {"value":64}
  v29:u64 = const() {"value":32}
  v30:u64 = int.add.wrap(v17,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u64 = buffer.load.u64.le(v16,v31)
  v33:u64 = int.add.wrap(v28,v32)
  v34:u64 = const() {"value":0}
  v35:u64 = call(v15,v16,v27,v33,v34) {"function":"f36"}
  v36:u64 = const() {"value":8}
  v37:u64 = int.add.wrap(v17,v36)
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u64 = buffer.load.u64.le(v16,v38)
  v40:u64 = int.add.wrap(v28,v39)
  jump b3(v15,v16,v18,v19,v40)
block b2(v21:mutbuf,v22:mutbuf,v24:u64,v25:u64,v26:u64)
  v41:u64 = const() {"value":2852914157}
  v42:u64 = call(v21,v22,v41) {"function":"f31"}
  v43:u64 = const() {"value":2852848620}
  v44:u64 = call(v21,v22,v43) {"function":"f31"}
  v45:u64 = const() {"value":2852783083}
  v46:u64 = call(v21,v22,v45) {"function":"f31"}
  v47:u64 = const() {"value":2852717546}
  v48:u64 = call(v21,v22,v47) {"function":"f31"}
  jump b3(v21,v22,v24,v25,v26)
block b3(v49:mutbuf,v50:mutbuf,v52:u64,v53:u64,v54:u64)
  v55:u64 = const() {"value":14}
  v56:u64 = const() {"value":1}
  v57:u64 = call(v49,v50,v55,v52,v56) {"function":"f36"}
  v58:u64 = const() {"value":3943563647}
  v59:u64 = call(v49,v50,v58) {"function":"f31"}
  v60:u64 = const() {"value":9}
  v61:u64 = call(v49,v50,v60) {"function":"f43"}
  v62:u64 = const() {"value":3406496206}
  v63:u64 = call(v49,v50,v62) {"function":"f31"}
  v64:u64 = const() {"value":3943563711}
  v65:u64 = call(v49,v50,v64) {"function":"f31"}
  v66:u64 = call(v49,v50,v60) {"function":"f43"}
  v67:u64 = call(v49,v50,v55,v54,v56) {"function":"f36"}
  v68:u64 = const() {"value":3943563679}
  v69:u64 = call(v49,v50,v68) {"function":"f31"}
  v70:u64 = call(v49,v50,v60) {"function":"f43"}
  v71:u64 = const() {"value":3406561742}
  v72:u64 = call(v49,v50,v71) {"function":"f31"}
  v73:u64 = call(v49,v50,v64) {"function":"f31"}
  v74:u64 = call(v49,v50,v60) {"function":"f43"}
  v75:u64 = const() {"value":2332754217}
  v76:u64 = call(v49,v50,v75) {"function":"f31"}
  v77:u64 = const() {"value":2332819786}
  v78:u64 = call(v49,v50,v77) {"function":"f31"}
  v79:u64 = const() {"value":0}
  v80:bool = compare.ne(v53,v79)
  branch v80 b4(v49,v50) b6(v49,v50)
block b4(v81:mutbuf,v82:mutbuf)
  v93:u64 = const() {"value":3943432575}
  v94:u64 = call(v81,v82,v93) {"function":"f31"}
  v95:u64 = const() {"value":1409286441}
  v96:u64 = call(v81,v82,v95) {"function":"f31"}
  v97:u64 = const() {"value":2332885289}
  v98:u64 = call(v81,v82,v97) {"function":"f31"}
  v99:u64 = const() {"value":2332885322}
  v100:u64 = call(v81,v82,v99) {"function":"f31"}
  v101:u64 = const() {"value":3019899437}
  v102:u64 = call(v81,v82,v101) {"function":"f31"}
  v103:u64 = const() {"value":945814862}
  v104:u64 = call(v81,v82,v103) {"function":"f31"}
  v105:u64 = const() {"value":941620526}
  v106:u64 = call(v81,v82,v105) {"function":"f31"}
  v107:u64 = const() {"value":4043310509}
  v108:u64 = call(v81,v82,v107) {"function":"f31"}
  v109:u64 = const() {"value":1426063265}
  v110:u64 = call(v81,v82,v109) {"function":"f31"}
  v111:u64 = const() {"value":335544332}
  v112:u64 = call(v81,v82,v111) {"function":"f31"}
  jump b6(v81,v82)
block b6(v113:mutbuf,v114:mutbuf)
  v119:u64 = const() {"value":4043317695}
  v120:u64 = call(v113,v114,v119) {"function":"f31"}
  v121:u64 = const() {"value":1409286307}
  v122:u64 = call(v113,v114,v121) {"function":"f31"}
  v123:u64 = const() {"value":4164977998}
  v124:u64 = call(v113,v114,v123) {"function":"f31"}
  v125:u64 = const() {"value":4160783662}
  v126:u64 = call(v113,v114,v125) {"function":"f31"}
  v127:u64 = const() {"value":3506446765}
  v128:u64 = call(v113,v114,v127) {"function":"f31"}
  v129:u64 = const() {"value":402653179}
  v130:u64 = call(v113,v114,v129) {"function":"f31"}
  v131:u64 = const() {"value":3019899053}
  v132:u64 = call(v113,v114,v131) {"function":"f31"}
  v133:u64 = const() {"value":943723854}
  v134:u64 = call(v113,v114,v133) {"function":"f31"}
  v135:u64 = const() {"value":939529518}
  v136:u64 = call(v113,v114,v135) {"function":"f31"}
  v137:u64 = const() {"value":4043310509}
  v138:u64 = call(v113,v114,v137) {"function":"f31"}
  v139:u64 = const() {"value":1426063265}
  v140:u64 = call(v113,v114,v139) {"function":"f31"}
  v141:u64 = const() {"value":0}
  ret(v141)
end
