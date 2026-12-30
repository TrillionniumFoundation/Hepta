hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":4194304}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":4194304}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v19)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":262144}
  v30:bool = compare.gt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967295}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u32 = call(v34,v35,v36) {"function":"f32"}
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:u64 = call(v40) {"function":"f60"}
  v42:u64 = const() {"value":0}
  v43:bool = compare.ne(v41,v42)
  branch v43 b8(v34,v35,v36,v43) b7(v34,v35,v36)
block b7(v44:readbuf,v45:mutbuf,v46:mutbuf)
  v52:u64 = const() {"value":8}
  v53:u64 = call(v46,v52) {"function":"f72"}
  v54:u64 = const() {"value":18000}
  v55:bool = compare.gt(v53,v54)
  jump b8(v44,v45,v46,v55)
block b8(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:bool)
  branch v51 b9(v48,v49,v50) b10(v48,v49,v50)
block b9(v56:readbuf,v57:mutbuf,v58:mutbuf)
  v62:u64 = const() {"value":4294967295}
  v63:u32 = int.cast(v62) {"mode":"wrap"}
  ret(v63)
block b10(v59:readbuf,v60:mutbuf,v61:mutbuf)
  v64:u64 = const() {"value":24}
  v65:u64 = call(v60,v64) {"function":"f72"}
  v66:u64 = const() {"value":1}
  v67:bool = compare.lt(v65,v66)
  branch v67 b12(v59,v60,v61,v67) b11(v59,v60,v61)
block b11(v68:readbuf,v69:mutbuf,v70:mutbuf)
  v76:u64 = const() {"value":24}
  v77:u64 = call(v69,v76) {"function":"f72"}
  v78:u64 = const() {"value":9}
  v79:bool = compare.gt(v77,v78)
  jump b12(v68,v69,v70,v79)
block b12(v72:readbuf,v73:mutbuf,v74:mutbuf,v75:bool)
  branch v75 b13(v72,v73,v74) b14(v72,v73,v74)
block b13(v80:readbuf,v81:mutbuf,v82:mutbuf)
  v86:u64 = const() {"value":4294967295}
  v87:u32 = int.cast(v86) {"mode":"wrap"}
  ret(v87)
block b14(v83:readbuf,v84:mutbuf,v85:mutbuf)
  v88:u64 = const() {"value":1900000}
  v89:u64 = const() {"value":1024}
  v90:u64 = const() {"value":0}
  v91:usize = int.cast(v88) {"mode":"wrap"}
  v92:usize = int.cast(v89) {"mode":"wrap"}
  v93:u8 = int.cast(v90) {"mode":"wrap"}
  _ = buffer.fill_range(v85,v91,v92,v93)
  v94:u64 = const() {"value":64}
  _ = buffer.store.u64.le(v85,v91,v94)
  v95:u64 = const() {"value":4}
  v96:u64 = call(v85,v90,v95) {"function":"f49"}
  v97:u64 = call(v85,v96) {"function":"f48"}
  v98:u64 = const() {"value":1}
  jump b15(v83,v84,v85,v97,v98)
block b15(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64)
  v104:u64 = const() {"value":18446744073709551615}
  v105:bool = compare.ne(v102,v104)
  branch v105 b16(v99,v100,v101,v102,v103) b17(v99,v100,v101)
block b16(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64,v110:u64)
  v116:u64 = const() {"value":96}
  v117:u64 = const() {"value":32}
  v118:u64 = int.shl.checked(v110,v117)
  v119:u64 = call(v107,v116,v118) {"function":"f73"}
  v120:u64 = call(v106,v108,v107,v109) {"function":"f16"}
  v121:u64 = const() {"value":0}
  v122:bool = compare.eq(v120,v121)
  branch v122 b19(v106,v107,v108,v109,v110,v122) b18(v106,v107,v108,v109,v110)
block b17(v111:readbuf,v112:mutbuf,v113:mutbuf)
  v155:u64 = call(v113) {"function":"f8"}
  v156:u64 = call(v113,v112) {"function":"f27"}
  v157:u32 = int.cast(v156) {"mode":"wrap"}
  ret(v157)
block b18(v123:readbuf,v124:mutbuf,v125:mutbuf,v126:u64,v127:u64)
  v135:u64 = const() {"value":1900040}
  v136:usize = int.cast(v135) {"mode":"wrap"}
  v137:u64 = buffer.load.u64.le(v125,v136)
  v138:u64 = const() {"value":0}
  v139:bool = compare.ne(v137,v138)
  jump b19(v123,v124,v125,v126,v127,v139)
block b19(v129:readbuf,v130:mutbuf,v131:mutbuf,v132:u64,v133:u64,v134:bool)
  branch v134 b20(v129,v130,v131) b21(v129,v130,v131,v132,v133)
block b20(v140:readbuf,v141:mutbuf,v142:mutbuf)
  v150:u64 = const() {"value":4294967295}
  v151:u32 = int.cast(v150) {"mode":"wrap"}
  ret(v151)
block b21(v145:readbuf,v146:mutbuf,v147:mutbuf,v148:u64,v149:u64)
  v152:u64 = const() {"value":1}
  v153:u64 = int.add.wrap(v149,v152)
  v154:u64 = call(v147,v148) {"function":"f58"}
  jump b15(v145,v146,v147,v154,v153)
end
fn f1(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1500000}
  v3:u64 = const() {"value":16}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v0,v6)
  ret(v7)
end
fn f2(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1500000}
  v4:u64 = const() {"value":16}
  v5:u64 = int.mul.wrap(v1,v4)
  v6:u64 = int.add.wrap(v3,v5)
  v7:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v7,v2)
  v8:u64 = const() {"value":0}
  ret(v8)
end
fn f3(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1500000}
  v3:u64 = const() {"value":16}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v5,v6)
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v0,v8)
  ret(v9)
end
fn f4(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":5}
  v2:bool = compare.eq(v0,v1)
  branch v2 b1() b2(v0)
block b1()
  v5:u64 = const() {"value":8}
  ret(v5)
block b2(v4:u64)
  v6:u64 = const() {"value":7}
  v7:bool = compare.eq(v4,v6)
  v8:u64 = const() {"value":3}
  v9:bool = compare.eq(v4,v8)
  v10:bool = bool.or(v7,v9)
  branch v10 b3() b4(v4)
block b3()
  v13:u64 = const() {"value":32}
  ret(v13)
block b4(v12:u64)
  v14:u64 = const() {"value":4}
  v15:bool = compare.eq(v12,v14)
  v16:u64 = const() {"value":8}
  v17:bool = compare.eq(v12,v16)
  v18:bool = bool.or(v15,v17)
  v19:u64 = const() {"value":10}
  v20:bool = compare.eq(v12,v19)
  v21:bool = bool.or(v18,v20)
  v22:u64 = const() {"value":14}
  v23:bool = compare.eq(v12,v22)
  v24:bool = bool.or(v21,v23)
  branch v24 b5() b6(v12)
block b5()
  v27:u64 = const() {"value":64}
  ret(v27)
block b6(v26:u64)
  v28:u64 = const() {"value":11}
  v29:bool = compare.eq(v26,v28)
  branch v29 b7() b8(v26)
block b7()
  v32:u64 = const() {"value":1}
  ret(v32)
block b8(v31:u64)
  v33:u64 = const() {"value":13}
  v34:bool = compare.eq(v31,v33)
  v35:u64 = const() {"value":15}
  v36:bool = compare.eq(v31,v35)
  v37:bool = bool.or(v34,v36)
  v38:u64 = const() {"value":16}
  v39:bool = compare.eq(v31,v38)
  v40:bool = bool.or(v37,v39)
  v41:u64 = const() {"value":128}
  v42:u64 = const() {"value":0}
  v43:u64 = select(v40,v41,v42)
  ret(v43)
end
fn f5(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f6(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1900000}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":524288}
  v6:bool = compare.ge(v4,v5)
  branch v6 b1(v0) b2(v0,v1,v4)
block b1(v7:mutbuf)
  v13:u64 = const() {"value":1900040}
  v14:u64 = const() {"value":1}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v7,v15,v14)
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v10:mutbuf,v11:u64,v12:u64)
  v17:u64 = const() {"value":2200000}
  v18:u64 = int.add.wrap(v17,v12)
  v19:u64 = const() {"value":4294967295}
  v20:u64 = bit.and(v11,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v10,v21,v20)
  v22:u64 = const() {"value":1900000}
  v23:u64 = const() {"value":4}
  v24:u64 = int.add.wrap(v12,v23)
  v25:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v10,v25,v24)
  ret(v12)
end
fn f7(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1900016}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v0,v4)
  v6:u64 = const() {"value":4096}
  v7:bool = compare.ge(v5,v6)
  branch v7 b1(v0) b2(v0,v1,v2,v5)
block b1(v8:mutbuf)
  v16:u64 = const() {"value":1900040}
  v17:u64 = const() {"value":1}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v8,v18,v17)
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v12:mutbuf,v13:u64,v14:u64,v15:u64)
  v20:u64 = const() {"value":2000000}
  v21:u64 = const() {"value":16}
  v22:u64 = int.mul.wrap(v21,v15)
  v23:u64 = int.add.wrap(v20,v22)
  v24:u64 = call(v12,v13) {"function":"f6"}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v12,v25,v24)
  v26:u64 = const() {"value":8}
  v27:u64 = int.add.wrap(v23,v26)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v12,v28,v14)
  v29:u64 = const() {"value":1900016}
  v30:u64 = const() {"value":1}
  v31:u64 = int.add.wrap(v15,v30)
  v32:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v12,v32,v31)
  ret(v30)
end
fn f8(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":0}
  jump b1(v0,v1)
block b1(v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":1900016}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v2,v5)
  v7:bool = compare.lt(v3,v6)
  branch v7 b2(v2,v3) b3(v2)
block b2(v8:mutbuf,v9:u64)
  v12:u64 = const() {"value":2000000}
  v13:u64 = const() {"value":16}
  v14:u64 = int.mul.wrap(v13,v9)
  v15:u64 = int.add.wrap(v12,v14)
  v16:usize = int.cast(v15) {"mode":"wrap"}
  v17:u64 = buffer.load.u64.le(v8,v16)
  v18:u64 = const() {"value":8}
  v19:u64 = int.add.wrap(v15,v18)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  v21:u64 = buffer.load.u64.le(v8,v20)
  v22:u64 = call(v8,v21) {"function":"f1"}
  v23:u64 = const() {"value":2200000}
  v24:u64 = int.add.wrap(v23,v17)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v8,v25)
  v27:u64 = const() {"value":2147483648}
  v28:u64 = bit.and(v26,v27)
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  branch v30 b4(v8,v9,v17,v21,v24) b6(v8,v9,v17,v22,v24)
block b3(v10:mutbuf)
  v66:u64 = const() {"value":1}
  ret(v66)
block b4(v31:mutbuf,v32:u64,v33:u64,v34:u64,v36:u64)
  v43:u64 = const() {"value":3000000}
  v44:u64 = const() {"value":8}
  v45:u64 = int.mul.wrap(v34,v44)
  v46:u64 = int.add.wrap(v43,v45)
  v47:usize = int.cast(v46) {"mode":"wrap"}
  v48:u64 = buffer.load.u64.le(v31,v47)
  jump b6(v31,v32,v33,v48,v36)
block b6(v49:mutbuf,v50:u64,v51:u64,v53:u64,v54:u64)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  v56:u64 = buffer.load.u64.le(v49,v55)
  v57:u64 = int.sub.wrap(v53,v51)
  v58:u64 = const() {"value":2}
  v59:u64 = int.shr.checked(v57,v58)
  v60:u64 = const() {"value":67108863}
  v61:u64 = bit.and(v59,v60)
  v62:u64 = bit.or(v56,v61)
  v63:u64 = call(v49,v54,v62) {"function":"f5"}
  v64:u64 = const() {"value":1}
  v65:u64 = int.add.wrap(v50,v64)
  jump b1(v49,v65)
end
fn f9(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":1}
  v5:bool = compare.eq(v1,v4)
  v6:u64 = const() {"value":4181722080}
  v7:u64 = const() {"value":4177527776}
  v8:u64 = select(v5,v6,v7)
  v9:u64 = const() {"value":3}
  v10:u64 = int.shr.checked(v3,v9)
  v11:u64 = const() {"value":10}
  v12:u64 = int.shl.checked(v10,v11)
  v13:u64 = bit.or(v8,v12)
  v14:u64 = bit.or(v13,v2)
  v15:u64 = call(v0,v14) {"function":"f6"}
  ret(v15)
end
fn f10(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":64}
  v4:bool = compare.lt(v2,v3)
  branch v4 b1(v0,v1,v2) b3(v0)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v11:u64 = const() {"value":3544186880}
  v12:u64 = const() {"value":1}
  v13:u64 = int.sub.wrap(v7,v12)
  v14:u64 = const() {"value":10}
  v15:u64 = int.shl.checked(v13,v14)
  v16:u64 = bit.or(v11,v15)
  v17:u64 = const() {"value":5}
  v18:u64 = int.shl.checked(v6,v17)
  v19:u64 = bit.or(v16,v18)
  v20:u64 = bit.or(v19,v6)
  v21:u64 = call(v5,v20) {"function":"f6"}
  jump b3(v5)
block b3(v22:mutbuf)
  v25:u64 = const() {"value":1}
  ret(v25)
end
fn f11(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1409286208}
  v4:u64 = bit.or(v3,v1)
  v5:u64 = call(v0,v4) {"function":"f6"}
  v6:u64 = const() {"value":3558866944}
  v7:u64 = const() {"value":5}
  v8:u64 = int.shl.checked(v2,v7)
  v9:u64 = bit.or(v6,v8)
  v10:u64 = call(v0,v9) {"function":"f6"}
  ret(v10)
end
fn f12(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f48"}
  jump b1(v0,v2)
block b1(v3:mutbuf,v5:u64)
  v6:u64 = const() {"value":18446744073709551615}
  v7:bool = compare.ne(v5,v6)
  branch v7 b2(v3,v5) b3(v3)
block b2(v8:mutbuf,v10:u64)
  v14:u64 = const() {"value":1900008}
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v8,v15)
  v17:u64 = const() {"value":24576}
  v18:bool = compare.ge(v16,v17)
  branch v18 b5(v8,v10,v16,v18) b4(v8,v10,v16)
block b3(v11:mutbuf)
  v55:u64 = const() {"value":1}
  ret(v55)
block b4(v19:mutbuf,v21:u64,v22:u64)
  v29:u64 = call(v19,v21) {"function":"f78"}
  v30:u64 = call(v29) {"function":"f4"}
  v31:u64 = const() {"value":0}
  v32:bool = compare.eq(v30,v31)
  jump b5(v19,v21,v22,v32)
block b5(v24:mutbuf,v26:u64,v27:u64,v28:bool)
  branch v28 b6(v24) b7(v24,v26,v27)
block b6(v33:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
block b7(v37:mutbuf,v39:u64,v40:u64)
  v42:u64 = call(v37,v39,v40) {"function":"f2"}
  v43:u64 = const() {"value":1500000}
  v44:u64 = const() {"value":16}
  v45:u64 = int.mul.wrap(v39,v44)
  v46:u64 = int.add.wrap(v43,v45)
  v47:u64 = const() {"value":8}
  v48:u64 = int.add.wrap(v46,v47)
  v49:u64 = const() {"value":0}
  v50:usize = int.cast(v48) {"mode":"wrap"}
  _ = buffer.store.u64.le(v37,v50,v49)
  v51:u64 = const() {"value":1900008}
  v52:u64 = int.add.wrap(v40,v44)
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v37,v53,v52)
  v54:u64 = call(v37,v39) {"function":"f58"}
  jump b1(v37,v54)
end
fn f13(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1900008}
  v3:u64 = const() {"value":1024}
  v4:usize = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v4,v3)
  v5:u64 = const() {"value":64}
  v6:u64 = call(v0,v1,v5) {"function":"f49"}
  v7:u64 = call(v0,v6) {"function":"f48"}
  v8:u64 = call(v0,v6) {"function":"f47"}
  v9:u64 = const() {"value":1}
  v10:bool = compare.eq(v8,v9)
  v11:u64 = const() {"value":0}
  v12:u64 = select(v10,v9,v11)
  jump b1(v0,v1,v7,v12)
block b1(v13:mutbuf,v14:u64,v16:u64,v17:u64)
  v18:u64 = const() {"value":18446744073709551615}
  v19:bool = compare.ne(v16,v18)
  branch v19 b2(v13,v14,v16,v17) b3(v13,v14,v17)
block b2(v20:mutbuf,v21:u64,v23:u64,v24:u64)
  v30:u64 = call(v20,v23) {"function":"f54"}
  v31:u64 = call(v30) {"function":"f4"}
  v32:u64 = const() {"value":0}
  v33:bool = compare.eq(v31,v32)
  branch v33 b4(v20) b5(v20,v21,v23,v24,v30)
block b3(v25:mutbuf,v26:u64,v29:u64)
  v52:u64 = const() {"value":512}
  v53:u64 = call(v25,v26,v52) {"function":"f49"}
  v54:u64 = call(v25,v53) {"function":"f48"}
  jump b6(v25,v26,v29,v54,v54)
block b4(v34:mutbuf)
  v46:u64 = const() {"value":0}
  ret(v46)
block b5(v40:mutbuf,v41:u64,v43:u64,v44:u64,v45:u64)
  v47:u64 = const() {"value":13}
  v48:bool = compare.ge(v45,v47)
  v49:u64 = const() {"value":0}
  v50:u64 = select(v48,v49,v44)
  v51:u64 = call(v40,v43) {"function":"f58"}
  jump b1(v40,v41,v51,v50)
block b6(v55:mutbuf,v56:u64,v59:u64,v60:u64,v61:u64)
  v62:u64 = const() {"value":18446744073709551615}
  v63:bool = compare.ne(v60,v62)
  branch v63 b7(v55,v56,v59,v60,v61) b8(v55,v56,v59,v60,v61,v63)
block b7(v64:mutbuf,v65:u64,v68:u64,v69:u64,v70:u64)
  v80:u64 = const() {"value":2048}
  v81:u64 = call(v64,v69,v80) {"function":"f49"}
  v82:u64 = const() {"value":256}
  v83:u64 = call(v64,v65,v82) {"function":"f49"}
  v84:u64 = call(v64,v81,v83) {"function":"f44"}
  v85:u64 = const() {"value":0}
  v86:bool = compare.eq(v84,v85)
  jump b8(v64,v65,v68,v69,v70,v86)
block b8(v72:mutbuf,v73:u64,v76:u64,v77:u64,v78:u64,v79:bool)
  branch v79 b9(v72,v73,v76,v77,v78) b10(v72,v73,v76,v77,v78)
block b9(v87:mutbuf,v88:u64,v91:u64,v92:u64,v93:u64)
  v101:u64 = call(v87,v92) {"function":"f58"}
  jump b6(v87,v88,v91,v101,v93)
block b10(v94:mutbuf,v95:u64,v98:u64,v99:u64,v100:u64)
  v102:u64 = const() {"value":18446744073709551615}
  v103:bool = compare.eq(v99,v102)
  branch v103 b11(v94) b12(v94,v95,v98,v99,v100)
block b11(v104:mutbuf)
  v118:u64 = const() {"value":0}
  ret(v118)
block b12(v111:mutbuf,v112:u64,v115:u64,v116:u64,v117:u64)
  v119:u64 = const() {"value":1900000}
  v120:u64 = const() {"value":80}
  v121:u64 = int.add.wrap(v119,v120)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  _ = buffer.store.u64.le(v111,v122,v116)
  v123:u64 = const() {"value":32}
  v124:u64 = call(v111,v116,v123) {"function":"f49"}
  v125:u64 = call(v111,v124) {"function":"f48"}
  v126:u64 = const() {"value":0}
  jump b13(v111,v112,v115,v117,v125,v126)
block b13(v127:mutbuf,v128:u64,v131:u64,v133:u64,v134:u64,v135:u64)
  v136:u64 = const() {"value":18446744073709551615}
  v137:bool = compare.ne(v134,v136)
  branch v137 b14(v127,v128,v131,v133,v134,v135) b15(v127,v128,v131,v133,v135)
block b14(v138:mutbuf,v139:u64,v142:u64,v144:u64,v145:u64,v146:u64)
  v156:u64 = call(v138,v145) {"function":"f78"}
  v157:u64 = const() {"value":13}
  v158:bool = compare.eq(v156,v157)
  v159:u64 = const() {"value":14}
  v160:bool = compare.eq(v156,v159)
  v161:bool = bool.or(v158,v160)
  v162:u64 = const() {"value":0}
  v163:u64 = select(v161,v162,v142)
  v164:u64 = call(v156) {"function":"f4"}
  v165:u64 = const() {"value":128}
  v166:bool = compare.eq(v164,v165)
  v167:u64 = const() {"value":2}
  v168:u64 = const() {"value":1}
  v169:u64 = select(v166,v167,v168)
  v170:u64 = int.add.wrap(v146,v169)
  v171:u64 = call(v138,v145) {"function":"f58"}
  jump b13(v138,v139,v163,v144,v171,v170)
block b15(v147:mutbuf,v148:u64,v151:u64,v153:u64,v155:u64)
  v172:u64 = const() {"value":8}
  v173:bool = compare.gt(v155,v172)
  v174:u64 = const() {"value":0}
  v175:u64 = select(v173,v174,v151)
  v176:u64 = call(v147,v148) {"function":"f26"}
  v177:u64 = const() {"value":1}
  v178:bool = compare.eq(v176,v177)
  branch v178 b16(v147,v148,v175,v153) b17(v147,v148,v175,v153)
block b16(v179:mutbuf,v180:u64,v183:u64,v185:u64)
  v197:u64 = const() {"value":0}
  v198:bool = compare.eq(v183,v197)
  branch v198 b18(v179) b20(v179,v180,v183,v185)
block b17(v188:mutbuf,v189:u64,v192:u64,v194:u64)
  v218:u64 = const() {"value":0}
  v219:u64 = const() {"value":8}
  v220:u64 = call(v188,v218,v219) {"function":"f49"}
  v221:u64 = call(v188,v220) {"function":"f48"}
  v222:u64 = const() {"value":18446744073709551615}
  v223:bool = compare.ne(v221,v222)
  v224:u64 = select(v223,v218,v192)
  jump b20(v188,v189,v224,v194)
block b18(v199:mutbuf)
  v217:u64 = const() {"value":0}
  ret(v217)
block b20(v225:mutbuf,v226:u64,v229:u64,v231:u64)
  v234:u64 = const() {"value":1900048}
  v235:u64 = const() {"value":0}
  v236:usize = int.cast(v234) {"mode":"wrap"}
  _ = buffer.store.u64.le(v225,v236,v235)
  v237:u64 = const() {"value":128}
  v238:u64 = call(v225,v226,v237) {"function":"f49"}
  v239:u64 = call(v225,v238) {"function":"f48"}
  jump b21(v225,v229,v231,v239)
block b21(v240:mutbuf,v244:u64,v246:u64,v249:u64)
  v250:u64 = const() {"value":18446744073709551615}
  v251:bool = compare.ne(v249,v250)
  branch v251 b22(v240,v244,v246,v249) b23(v240,v246)
block b22(v252:mutbuf,v256:u64,v258:u64,v261:u64)
  v272:u64 = const() {"value":5}
  v273:u64 = const() {"value":427071138913}
  v274:u64 = const() {"value":0}
  v275:u64 = call(v252,v261,v272,v273,v274,v274) {"function":"f52"}
  v276:bool = compare.ne(v275,v274)
  branch v276 b24(v252,v256,v258,v261) b26(v252,v256,v258,v261)
block b23(v262:mutbuf,v268:u64)
  v310:u64 = const() {"value":0}
  jump b27(v262,v268,v310)
block b24(v277:mutbuf,v281:u64,v283:u64,v286:u64)
  v297:u64 = const() {"value":1900048}
  v298:usize = int.cast(v297) {"mode":"wrap"}
  _ = buffer.store.u64.le(v277,v298,v281)
  jump b26(v277,v281,v283,v286)
block b26(v299:mutbuf,v303:u64,v305:u64,v308:u64)
  v309:u64 = call(v299,v308) {"function":"f58"}
  jump b21(v299,v303,v305,v309)
block b27(v311:mutbuf,v316:u64,v321:u64)
  v322:u64 = const() {"value":18446744073709551615}
  v323:bool = compare.ne(v316,v322)
  branch v323 b28(v311,v316,v321) b29(v311)
block b28(v324:mutbuf,v329:u64,v334:u64)
  v346:u64 = const() {"value":32}
  v347:u64 = call(v324,v329,v346) {"function":"f49"}
  v348:u64 = call(v324,v347) {"function":"f47"}
  v349:bool = compare.gt(v348,v346)
  branch v349 b31(v324,v329,v334,v349) b30(v324,v329,v334)
block b29(v335:mutbuf)
  v516:u64 = const() {"value":1900032}
  v517:u64 = const() {"value":1900008}
  v518:usize = int.cast(v517) {"mode":"wrap"}
  v519:u64 = buffer.load.u64.le(v335,v518)
  v520:u64 = const() {"value":1}
  v521:u64 = int.sub.wrap(v519,v520)
  v522:u64 = const() {"value":12}
  v523:u64 = int.shr.checked(v521,v522)
  v524:usize = int.cast(v516) {"mode":"wrap"}
  _ = buffer.store.u64.le(v335,v524,v523)
  ret(v520)
block b30(v350:mutbuf,v355:u64,v360:u64)
  v374:u64 = const() {"value":32}
  v375:u64 = call(v350,v355,v374) {"function":"f49"}
  v376:u64 = call(v350,v375) {"function":"f12"}
  v377:u64 = const() {"value":0}
  v378:bool = compare.eq(v376,v377)
  jump b31(v350,v355,v360,v378)
block b31(v362:mutbuf,v367:u64,v372:u64,v373:bool)
  branch v373 b32(v362) b33(v362,v367,v372)
block b32(v379:mutbuf)
  v401:u64 = const() {"value":0}
  ret(v401)
block b33(v390:mutbuf,v395:u64,v400:u64)
  v402:u64 = const() {"value":1900000}
  v403:u64 = const() {"value":256}
  v404:u64 = int.add.wrap(v402,v403)
  v405:u64 = const() {"value":8}
  v406:u64 = int.mul.wrap(v400,v405)
  v407:u64 = int.add.wrap(v404,v406)
  v408:usize = int.cast(v407) {"mode":"wrap"}
  _ = buffer.store.u64.le(v390,v408,v395)
  v409:u64 = const() {"value":4096}
  v410:u64 = call(v390,v395,v409) {"function":"f49"}
  v411:u64 = call(v390,v410) {"function":"f48"}
  jump b34(v390,v395,v400,v411)
block b34(v412:mutbuf,v417:u64,v422:u64,v423:u64)
  v424:u64 = const() {"value":18446744073709551615}
  v425:bool = compare.ne(v423,v424)
  branch v425 b35(v412,v417,v422,v423) b36(v412,v417,v422)
block b35(v426:mutbuf,v431:u64,v436:u64,v437:u64)
  v450:u64 = const() {"value":65536}
  v451:u64 = call(v426,v437,v450) {"function":"f49"}
  v452:u64 = call(v426,v451) {"function":"f12"}
  v453:u64 = const() {"value":0}
  v454:bool = compare.eq(v452,v453)
  branch v454 b37(v426) b38(v426,v431,v436,v437)
block b36(v438:mutbuf,v443:u64,v448:u64)
  v513:u64 = const() {"value":1}
  v514:u64 = int.add.wrap(v448,v513)
  v515:u64 = call(v438,v443) {"function":"f58"}
  jump b27(v438,v515,v514)
block b37(v455:mutbuf)
  v479:u64 = const() {"value":0}
  ret(v479)
block b38(v467:mutbuf,v472:u64,v477:u64,v478:u64)
  v480:u64 = const() {"value":16384}
  v481:u64 = call(v467,v478,v480) {"function":"f49"}
  v482:u64 = call(v467,v481) {"function":"f30"}
  v483:u64 = const() {"value":0}
  v484:bool = compare.eq(v482,v483)
  branch v484 b39(v467) b40(v467,v472,v477,v478)
block b39(v485:mutbuf)
  v511:u64 = const() {"value":0}
  ret(v511)
block b40(v498:mutbuf,v503:u64,v508:u64,v509:u64)
  v512:u64 = call(v498,v509) {"function":"f58"}
  jump b34(v498,v503,v508,v512)
end
fn f14(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f48"}
  v4:u64 = const() {"value":0}
  jump b1(v0,v2,v3,v4)
block b1(v5:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:u64 = const() {"value":18446744073709551615}
  v11:bool = compare.ne(v8,v10)
  branch v11 b2(v5,v7,v8,v9) b3(v5)
block b2(v12:mutbuf,v14:u64,v15:u64,v16:u64)
  v22:u64 = call(v12,v15) {"function":"f78"}
  v23:u64 = call(v22) {"function":"f4"}
  v24:u64 = const() {"value":10}
  v25:bool = compare.ge(v16,v24)
  v26:u64 = const() {"value":128}
  v27:bool = compare.eq(v23,v26)
  v28:u64 = const() {"value":9}
  v29:bool = compare.ge(v16,v28)
  v30:bool = bool.and(v27,v29)
  v31:bool = bool.or(v25,v30)
  branch v31 b4(v12) b5(v12,v14,v15,v16,v23)
block b3(v17:mutbuf)
  v126:u64 = const() {"value":1}
  ret(v126)
block b4(v32:mutbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
block b5(v38:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64)
  v45:u64 = const() {"value":1}
  v46:bool = compare.eq(v40,v45)
  branch v46 b6(v38,v40,v41,v42,v43) b11(v38,v40,v41,v42,v43)
block b6(v47:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64)
  v59:u64 = call(v47,v50) {"function":"f78"}
  v60:u64 = const() {"value":3}
  v61:bool = compare.eq(v59,v60)
  branch v61 b8(v47,v49,v50,v51,v52) b9(v47,v49,v50,v51,v52)
block b8(v62:mutbuf,v64:u64,v65:u64,v66:u64,v67:u64)
  v74:u64 = const() {"value":2470476800}
  v75:u64 = const() {"value":5}
  v76:u64 = int.shl.checked(v66,v75)
  v77:u64 = bit.or(v74,v76)
  v78:u64 = bit.or(v77,v66)
  v79:u64 = call(v62,v78) {"function":"f6"}
  jump b11(v62,v64,v65,v66,v67)
block b9(v68:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64)
  v80:u64 = call(v68,v72,v73) {"function":"f10"}
  jump b11(v68,v70,v71,v72,v73)
block b11(v87:mutbuf,v89:u64,v90:u64,v91:u64,v92:u64)
  v93:u64 = const() {"value":0}
  v94:u64 = call(v87,v90) {"function":"f1"}
  v95:u64 = call(v87,v93,v91,v94) {"function":"f9"}
  v96:u64 = const() {"value":1}
  v97:u64 = int.add.wrap(v91,v96)
  v98:u64 = const() {"value":128}
  v99:bool = compare.eq(v92,v98)
  branch v99 b12(v87,v89,v90,v97) b14(v87,v89,v90,v97)
block b12(v100:mutbuf,v102:u64,v103:u64,v104:u64)
  v112:u64 = const() {"value":0}
  v113:u64 = call(v100,v103) {"function":"f1"}
  v114:u64 = const() {"value":8}
  v115:u64 = int.add.wrap(v113,v114)
  v116:u64 = call(v100,v112,v104,v115) {"function":"f9"}
  v117:u64 = const() {"value":1}
  v118:u64 = int.add.wrap(v104,v117)
  jump b14(v100,v102,v103,v118)
block b14(v119:mutbuf,v121:u64,v122:u64,v123:u64)
  v125:u64 = call(v119,v122) {"function":"f58"}
  jump b1(v119,v121,v125,v123)
end
fn f15(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v2) {"function":"f48"}
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v3,v4)
block b1(v5:mutbuf,v6:mutbuf,v8:u64,v9:u64)
  v10:u64 = const() {"value":18446744073709551615}
  v11:bool = compare.ne(v8,v10)
  branch v11 b2(v5,v6,v8,v9) b3(v5,v6)
block b2(v12:mutbuf,v13:mutbuf,v15:u64,v16:u64)
  v22:u64 = call(v12,v13,v15) {"function":"f76"}
  v23:u64 = call(v12,v22) {"function":"f78"}
  v24:u64 = call(v23) {"function":"f4"}
  v25:u64 = const() {"value":10}
  v26:bool = compare.ge(v16,v25)
  v27:u64 = const() {"value":128}
  v28:bool = compare.eq(v24,v27)
  v29:u64 = const() {"value":9}
  v30:bool = compare.ge(v16,v29)
  v31:bool = bool.and(v28,v30)
  v32:bool = bool.or(v26,v31)
  branch v32 b4(v12,v13) b5(v12,v13,v15,v16,v22,v24)
block b3(v17:mutbuf,v18:mutbuf)
  v82:u64 = const() {"value":1}
  ret(v82)
block b4(v33:mutbuf,v34:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
block b5(v40:mutbuf,v41:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
  v48:u64 = const() {"value":1}
  v49:u64 = call(v40,v45) {"function":"f1"}
  v50:u64 = call(v40,v48,v44,v49) {"function":"f9"}
  v51:u64 = int.add.wrap(v44,v48)
  v52:u64 = const() {"value":128}
  v53:bool = compare.eq(v46,v52)
  branch v53 b6(v40,v41,v43,v51,v45) b8(v40,v41,v43,v51)
block b6(v54:mutbuf,v55:mutbuf,v57:u64,v58:u64,v59:u64)
  v68:u64 = const() {"value":1}
  v69:u64 = call(v54,v59) {"function":"f1"}
  v70:u64 = const() {"value":8}
  v71:u64 = int.add.wrap(v69,v70)
  v72:u64 = call(v54,v68,v58,v71) {"function":"f9"}
  v73:u64 = int.add.wrap(v58,v68)
  jump b8(v54,v55,v57,v73)
block b8(v74:mutbuf,v75:mutbuf,v77:u64,v78:u64)
  v81:u64 = call(v74,v77) {"function":"f58"}
  jump b1(v74,v75,v81,v78)
end
fn f16(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":512}
  v5:u64 = call(v1,v3,v4) {"function":"f49"}
  v6:u64 = call(v1,v5) {"function":"f47"}
  v7:u64 = const() {"value":96}
  v8:bool = compare.gt(v6,v7)
  branch v8 b2(v0,v1,v2,v3,v5,v8) b1(v0,v1,v2,v3,v5)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u64,v13:u64)
  v21:u64 = call(v10,v12) {"function":"f13"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  jump b2(v9,v10,v11,v12,v13,v23)
block b2(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:bool)
  branch v20 b3(v15,v16,v17) b4(v15,v16,v17,v18,v19)
block b3(v24:readbuf,v25:mutbuf,v26:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b4(v29:readbuf,v30:mutbuf,v31:mutbuf,v32:u64,v33:u64)
  v35:u64 = const() {"value":1900000}
  v36:usize = int.cast(v35) {"mode":"wrap"}
  v37:u64 = buffer.load.u64.le(v30,v36)
  v38:u64 = call(v30,v32,v37) {"function":"f2"}
  v39:u64 = const() {"value":1900048}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v30,v40)
  v42:u64 = const() {"value":1}
  v43:bool = compare.eq(v41,v42)
  branch v43 b5(v29,v30,v31,v32,v33) b10(v29,v30,v31,v32,v33)
block b5(v44:readbuf,v45:mutbuf,v46:mutbuf,v47:u64,v48:u64)
  v54:u64 = const() {"value":0}
  jump b7(v44,v45,v46,v47,v48,v54)
block b7(v55:readbuf,v56:mutbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64)
  v61:u64 = const() {"value":4}
  v62:bool = compare.lt(v60,v61)
  branch v62 b8(v55,v56,v57,v58,v59,v60) b9(v55,v56,v57,v58,v59)
block b8(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:u64,v67:u64,v68:u64)
  v75:u64 = const() {"value":3510634495}
  v76:u64 = call(v64,v75) {"function":"f6"}
  v77:u64 = const() {"value":4177527806}
  v78:u64 = call(v64,v77) {"function":"f6"}
  v79:u64 = const() {"value":1}
  v80:u64 = int.add.wrap(v68,v79)
  jump b7(v63,v64,v65,v66,v67,v80)
block b9(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64,v73:u64)
  v81:u64 = const() {"value":2432713706}
  v82:u64 = call(v70,v81) {"function":"f6"}
  v83:u64 = const() {"value":2436895723}
  v84:u64 = call(v70,v83) {"function":"f6"}
  v85:u64 = const() {"value":2483027972}
  v86:u64 = call(v70,v85) {"function":"f6"}
  v87:u64 = const() {"value":4181722110}
  v88:u64 = call(v70,v87) {"function":"f6"}
  v89:u64 = const() {"value":2436895743}
  v90:u64 = call(v70,v89) {"function":"f6"}
  v91:u64 = const() {"value":3596551104}
  v92:u64 = call(v70,v91) {"function":"f6"}
  jump b10(v69,v70,v71,v72,v73)
block b10(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64)
  v98:u64 = const() {"value":3000000}
  v99:u64 = const() {"value":8}
  v100:u64 = int.mul.wrap(v96,v99)
  v101:u64 = int.add.wrap(v98,v100)
  v102:u64 = const() {"value":1900000}
  v103:usize = int.cast(v102) {"mode":"wrap"}
  v104:u64 = buffer.load.u64.le(v94,v103)
  v105:usize = int.cast(v101) {"mode":"wrap"}
  _ = buffer.store.u64.le(v94,v105,v104)
  v106:u64 = const() {"value":0}
  jump b11(v93,v94,v95,v96,v97,v106)
block b11(v107:readbuf,v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64)
  v113:u64 = const() {"value":1900032}
  v114:usize = int.cast(v113) {"mode":"wrap"}
  v115:u64 = buffer.load.u64.le(v108,v114)
  v116:bool = compare.le(v112,v115)
  branch v116 b12(v107,v108,v109,v110,v111,v112) b13(v107,v108,v109,v110,v111)
block b12(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64)
  v129:u64 = const() {"value":3510634495}
  v130:u64 = call(v118,v129) {"function":"f6"}
  v131:u64 = const() {"value":4177527806}
  v132:u64 = call(v118,v131) {"function":"f6"}
  v133:u64 = const() {"value":1}
  v134:u64 = int.add.wrap(v122,v133)
  jump b11(v117,v118,v119,v120,v121,v134)
block b13(v123:readbuf,v124:mutbuf,v125:mutbuf,v126:u64,v127:u64)
  v135:u64 = call(v124,v127) {"function":"f48"}
  v136:u64 = const() {"value":1900000}
  v137:u64 = const() {"value":80}
  v138:u64 = int.add.wrap(v136,v137)
  v139:usize = int.cast(v138) {"mode":"wrap"}
  v140:u64 = buffer.load.u64.le(v124,v139)
  v141:u64 = const() {"value":32}
  v142:u64 = call(v124,v140,v141) {"function":"f49"}
  v143:u64 = const() {"value":1}
  v144:u64 = call(v124,v142,v143) {"function":"f14"}
  v145:u64 = const() {"value":0}
  v146:bool = compare.eq(v144,v145)
  branch v146 b14(v123,v124,v125) b15(v123,v124,v125,v126,v135,v140)
block b14(v147:readbuf,v148:mutbuf,v149:mutbuf)
  v163:u64 = const() {"value":0}
  ret(v163)
block b15(v155:readbuf,v156:mutbuf,v157:mutbuf,v158:u64,v161:u64,v162:u64)
  v164:bool = compare.ne(v162,v161)
  branch v164 b16(v155,v156,v157,v158,v161,v162) b18(v155,v156,v157,v158,v161)
block b16(v165:readbuf,v166:mutbuf,v167:mutbuf,v168:u64,v171:u64,v172:u64)
  v181:u64 = const() {"value":335544320}
  v182:u64 = call(v166,v181,v172) {"function":"f7"}
  jump b18(v165,v166,v167,v168,v171)
block b18(v183:readbuf,v184:mutbuf,v185:mutbuf,v186:u64,v189:u64)
  v191:u64 = const() {"value":0}
  jump b19(v183,v184,v185,v186,v189,v191)
block b19(v192:readbuf,v193:mutbuf,v194:mutbuf,v195:u64,v198:u64,v200:u64)
  v201:u64 = const() {"value":18446744073709551615}
  v202:bool = compare.ne(v198,v201)
  branch v202 b20(v192,v193,v194,v195,v198,v200) b21(v192,v193,v194,v195)
block b20(v203:readbuf,v204:mutbuf,v205:mutbuf,v206:u64,v209:u64,v211:u64)
  v221:u64 = const() {"value":1900000}
  v222:usize = int.cast(v221) {"mode":"wrap"}
  v223:u64 = buffer.load.u64.le(v204,v222)
  v224:u64 = call(v204,v209,v223) {"function":"f2"}
  v225:u64 = const() {"value":1900024}
  v226:usize = int.cast(v225) {"mode":"wrap"}
  _ = buffer.store.u64.le(v204,v226,v211)
  v227:u64 = const() {"value":4096}
  v228:u64 = call(v204,v209,v227) {"function":"f49"}
  v229:u64 = call(v204,v228) {"function":"f48"}
  jump b22(v203,v204,v205,v206,v209,v211,v229)
block b21(v212:readbuf,v213:mutbuf,v214:mutbuf,v215:u64)
  v316:u64 = const() {"value":1500000}
  v317:u64 = const() {"value":16}
  v318:u64 = int.mul.wrap(v215,v317)
  v319:u64 = int.add.wrap(v316,v318)
  v320:u64 = const() {"value":8}
  v321:u64 = int.add.wrap(v319,v320)
  v322:u64 = const() {"value":1900000}
  v323:usize = int.cast(v322) {"mode":"wrap"}
  v324:u64 = buffer.load.u64.le(v213,v323)
  v325:u64 = call(v213,v215) {"function":"f1"}
  v326:u64 = int.sub.wrap(v324,v325)
  v327:usize = int.cast(v321) {"mode":"wrap"}
  _ = buffer.store.u64.le(v213,v327,v326)
  v328:u64 = const() {"value":1}
  ret(v328)
block b22(v230:readbuf,v231:mutbuf,v232:mutbuf,v233:u64,v236:u64,v238:u64,v239:u64)
  v240:u64 = const() {"value":18446744073709551615}
  v241:bool = compare.ne(v239,v240)
  branch v241 b23(v230,v231,v232,v233,v236,v238,v239) b24(v230,v231,v232,v233,v236,v238)
block b23(v242:readbuf,v243:mutbuf,v244:mutbuf,v245:u64,v248:u64,v250:u64,v251:u64)
  v262:u64 = call(v242,v243,v244,v251) {"function":"f25"}
  v263:u64 = const() {"value":0}
  v264:bool = compare.eq(v262,v263)
  branch v264 b25(v242,v243,v244) b26(v242,v243,v244,v245,v248,v250,v251)
block b24(v252:readbuf,v253:mutbuf,v254:mutbuf,v255:u64,v258:u64,v260:u64)
  v287:u64 = const() {"value":8192}
  v288:u64 = call(v253,v258,v287) {"function":"f49"}
  v289:u64 = call(v253,v254,v288) {"function":"f18"}
  v290:u64 = const() {"value":0}
  v291:bool = compare.eq(v289,v290)
  branch v291 b27(v252,v253,v254) b28(v252,v253,v254,v255,v258,v260)
block b25(v265:readbuf,v266:mutbuf,v267:mutbuf)
  v285:u64 = const() {"value":0}
  ret(v285)
block b26(v275:readbuf,v276:mutbuf,v277:mutbuf,v278:u64,v281:u64,v283:u64,v284:u64)
  v286:u64 = call(v276,v284) {"function":"f58"}
  jump b22(v275,v276,v277,v278,v281,v283,v286)
block b27(v292:readbuf,v293:mutbuf,v294:mutbuf)
  v312:u64 = const() {"value":0}
  ret(v312)
block b28(v302:readbuf,v303:mutbuf,v304:mutbuf,v305:u64,v308:u64,v310:u64)
  v313:u64 = call(v303,v308) {"function":"f58"}
  v314:u64 = const() {"value":1}
  v315:u64 = int.add.wrap(v310,v314)
  jump b19(v302,v303,v304,v305,v313,v315)
end
fn f17(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":524288}
  v4:u64 = call(v0,v2,v3) {"function":"f49"}
  v5:u64 = const() {"value":2}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v0,v1,v4,v5,v6,v6) {"function":"f45"}
  v8:u64 = const() {"value":1900000}
  v9:u64 = const() {"value":256}
  v10:u64 = int.add.wrap(v8,v9)
  v11:u64 = const() {"value":8}
  v12:u64 = int.mul.wrap(v7,v11)
  v13:u64 = int.add.wrap(v10,v12)
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v0,v14)
  v16:u64 = const() {"value":32768}
  v17:u64 = call(v0,v2,v16) {"function":"f49"}
  v18:u64 = const() {"value":32}
  v19:u64 = call(v0,v15,v18) {"function":"f49"}
  jump b1(v0,v1,v15,v17,v19,v6)
block b1(v20:mutbuf,v21:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64)
  v28:u64 = const() {"value":2}
  v29:bool = compare.lt(v27,v28)
  branch v29 b2(v20,v21,v24,v25,v26,v27) b3(v20,v21,v24)
block b2(v30:mutbuf,v31:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64)
  v46:u64 = const() {"value":0}
  jump b4(v30,v31,v34,v35,v36,v37,v46)
block b3(v38:mutbuf,v39:mutbuf,v42:u64)
  v205:u64 = const() {"value":335544320}
  v206:u64 = call(v38,v205,v42) {"function":"f7"}
  ret(v206)
block b4(v47:mutbuf,v48:mutbuf,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64)
  v56:u64 = call(v47,v52) {"function":"f47"}
  v57:bool = compare.lt(v55,v56)
  branch v57 b5(v47,v48,v51,v52,v53,v54,v55) b6(v47,v48,v51,v52,v53,v54)
block b5(v58:mutbuf,v59:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64)
  v76:u64 = call(v58,v63,v66) {"function":"f88"}
  v77:u64 = call(v58,v59,v76) {"function":"f76"}
  v78:u64 = call(v58,v77) {"function":"f1"}
  v79:u64 = const() {"value":16}
  v80:u64 = int.mul.wrap(v79,v66)
  v81:u64 = int.add.wrap(v79,v80)
  v82:u64 = const() {"value":1}
  v83:bool = compare.eq(v65,v82)
  branch v83 b7(v58,v59,v62,v63,v64,v65,v66,v77,v81) b9(v58,v59,v62,v63,v64,v65,v66,v77,v78,v81)
block b6(v67:mutbuf,v68:mutbuf,v71:u64,v72:u64,v73:u64,v74:u64)
  v203:u64 = const() {"value":1}
  v204:u64 = int.add.wrap(v74,v203)
  jump b1(v67,v68,v71,v72,v73,v204)
block b7(v84:mutbuf,v85:mutbuf,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v95:u64)
  v108:u64 = call(v84,v90,v92) {"function":"f88"}
  v109:u64 = call(v84,v108) {"function":"f1"}
  jump b9(v84,v85,v88,v89,v90,v91,v92,v93,v95,v109)
block b9(v110:mutbuf,v111:mutbuf,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64)
  v122:u64 = const() {"value":1}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v110,v122,v123,v120) {"function":"f9"}
  v125:u64 = call(v110,v123,v123,v121) {"function":"f9"}
  v126:u64 = call(v110,v119) {"function":"f78"}
  v127:u64 = const() {"value":13}
  v128:bool = compare.eq(v126,v127)
  branch v128 b11(v110,v111,v114,v115,v116,v117,v118,v120,v121,v128) b10(v110,v111,v114,v115,v116,v117,v118,v119,v120,v121)
block b10(v129:mutbuf,v130:mutbuf,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64,v140:u64)
  v155:u64 = call(v129,v138) {"function":"f78"}
  v156:u64 = const() {"value":14}
  v157:bool = compare.gt(v155,v156)
  jump b11(v129,v130,v133,v134,v135,v136,v137,v139,v140,v157)
block b11(v142:mutbuf,v143:mutbuf,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v152:u64,v153:u64,v154:bool)
  branch v154 b12(v142,v143,v146,v147,v148,v149,v150,v152,v153) b14(v142,v143,v146,v147,v148,v149,v150)
block b12(v158:mutbuf,v159:mutbuf,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v168:u64,v169:u64)
  v182:u64 = const() {"value":1}
  v183:u64 = const() {"value":0}
  v184:u64 = const() {"value":8}
  v185:u64 = int.add.wrap(v168,v184)
  v186:u64 = call(v158,v182,v183,v185) {"function":"f9"}
  v187:u64 = int.add.wrap(v169,v184)
  v188:u64 = call(v158,v183,v183,v187) {"function":"f9"}
  jump b14(v158,v159,v162,v163,v164,v165,v166)
block b14(v189:mutbuf,v190:mutbuf,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64)
  v201:u64 = const() {"value":1}
  v202:u64 = int.add.wrap(v197,v201)
  jump b4(v189,v190,v193,v194,v195,v196,v202)
end
fn f18(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":16384}
  v4:u64 = call(v0,v2,v3) {"function":"f49"}
  v5:u64 = call(v0,v4) {"function":"f30"}
  v6:u64 = const() {"value":32}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2,v5)
block b1(v8:mutbuf,v9:mutbuf,v10:u64)
  v16:u64 = const() {"value":262144}
  v17:u64 = call(v8,v10,v16) {"function":"f49"}
  v18:u64 = call(v8,v9,v17) {"function":"f15"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v18,v19)
  branch v20 b3(v8,v9) b4(v8,v9)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v44:u64 = const() {"value":35}
  v45:bool = compare.eq(v15,v44)
  branch v45 b5(v12,v13,v14) b6(v12,v13,v14,v15)
block b3(v21:mutbuf,v22:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
block b4(v25:mutbuf,v26:mutbuf)
  v30:u64 = const() {"value":4181722110}
  v31:u64 = call(v25,v30) {"function":"f6"}
  v32:u64 = const() {"value":2436891647}
  v33:u64 = const() {"value":1900032}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u64 = buffer.load.u64.le(v25,v34)
  v36:u64 = const() {"value":1}
  v37:u64 = int.add.wrap(v35,v36)
  v38:u64 = const() {"value":10}
  v39:u64 = int.shl.checked(v37,v38)
  v40:u64 = bit.or(v32,v39)
  v41:u64 = call(v25,v40) {"function":"f6"}
  v42:u64 = const() {"value":3596551104}
  v43:u64 = call(v25,v42) {"function":"f6"}
  ret(v36)
block b5(v46:mutbuf,v47:mutbuf,v48:u64)
  v54:u64 = const() {"value":8388608}
  v55:u64 = call(v46,v48,v54) {"function":"f49"}
  v56:u64 = const() {"value":4}
  v57:u64 = const() {"value":1919251317}
  v58:u64 = const() {"value":0}
  v59:u64 = call(v46,v55,v56,v57,v58,v58) {"function":"f52"}
  v60:bool = compare.eq(v59,v58)
  branch v60 b7(v46,v47) b8(v46,v47)
block b6(v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v73:u64 = const() {"value":33}
  v74:bool = compare.eq(v53,v73)
  branch v74 b9(v50,v51,v52) b10(v50,v51,v52,v53)
block b7(v61:mutbuf,v62:mutbuf)
  v69:u64 = const() {"value":0}
  ret(v69)
block b8(v65:mutbuf,v66:mutbuf)
  v70:u64 = const() {"value":3558866976}
  v71:u64 = call(v65,v70) {"function":"f6"}
  v72:u64 = const() {"value":1}
  ret(v72)
block b9(v75:mutbuf,v76:mutbuf,v77:u64)
  v83:u64 = call(v75,v76,v77) {"function":"f17"}
  ret(v83)
block b10(v79:mutbuf,v80:mutbuf,v81:u64,v82:u64)
  v84:u64 = const() {"value":34}
  v85:bool = compare.eq(v82,v84)
  branch v85 b11(v79,v80,v81) b12(v79,v80)
block b11(v86:mutbuf,v87:mutbuf,v88:u64)
  v94:u64 = const() {"value":1}
  v95:u64 = const() {"value":0}
  v96:u64 = const() {"value":1048576}
  v97:u64 = call(v86,v88,v96) {"function":"f49"}
  v98:u64 = call(v86,v87,v97) {"function":"f76"}
  v99:u64 = call(v86,v98) {"function":"f1"}
  v100:u64 = call(v86,v94,v95,v99) {"function":"f9"}
  v101:u64 = call(v86,v95) {"function":"f6"}
  v102:u64 = const() {"value":2097152}
  v103:u64 = call(v86,v88,v102) {"function":"f49"}
  v104:u64 = call(v86,v87,v103) {"function":"f17"}
  v105:bool = compare.eq(v104,v95)
  branch v105 b13(v86,v87) b14(v86,v87,v88,v101)
block b12(v90:mutbuf,v91:mutbuf)
  v131:u64 = const() {"value":0}
  ret(v131)
block b13(v106:mutbuf,v107:mutbuf)
  v116:u64 = const() {"value":0}
  ret(v116)
block b14(v111:mutbuf,v112:mutbuf,v113:u64,v115:u64)
  v117:u64 = const() {"value":2200000}
  v118:u64 = int.add.wrap(v117,v115)
  v119:u64 = const() {"value":3019898880}
  v120:u64 = const() {"value":1900000}
  v121:usize = int.cast(v120) {"mode":"wrap"}
  v122:u64 = buffer.load.u64.le(v111,v121)
  v123:u64 = int.sub.wrap(v122,v115)
  v124:u64 = const() {"value":3}
  v125:u64 = int.shl.checked(v123,v124)
  v126:u64 = bit.or(v119,v125)
  v127:u64 = call(v111,v118,v126) {"function":"f5"}
  v128:u64 = const() {"value":4194304}
  v129:u64 = call(v111,v113,v128) {"function":"f49"}
  v130:u64 = call(v111,v112,v129) {"function":"f17"}
  ret(v130)
end
fn f19(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":3406430562}
  v3:u64 = call(v0,v2) {"function":"f6"}
  v4:u64 = const() {"value":3531735048}
  v5:u64 = call(v0,v4) {"function":"f6"}
  v6:u64 = const() {"value":3943170143}
  v7:u64 = call(v0,v6) {"function":"f6"}
  v8:u64 = const() {"value":2592641090}
  v9:u64 = call(v0,v8) {"function":"f6"}
  v10:u64 = const() {"value":3942776863}
  v11:u64 = call(v0,v10) {"function":"f6"}
  v12:u64 = const() {"value":1}
  v13:bool = compare.eq(v1,v12)
  branch v13 b1(v0) b2(v0)
block b1(v14:mutbuf)
  v18:u64 = const() {"value":2594146274}
  v19:u64 = call(v14,v18) {"function":"f6"}
  v20:u64 = const() {"value":2594148353}
  v21:u64 = call(v14,v20) {"function":"f6"}
  jump b3(v14)
block b2(v16:mutbuf)
  v22:u64 = const() {"value":9}
  v23:u64 = const() {"value":3}
  v24:u64 = call(v16,v22,v23) {"function":"f11"}
  v25:u64 = const() {"value":2852127713}
  v26:u64 = call(v16,v25) {"function":"f6"}
  jump b3(v16)
block b3(v27:mutbuf)
  v29:u64 = const() {"value":2852783072}
  v30:u64 = call(v27,v29) {"function":"f6"}
  v31:u64 = const() {"value":2332098890}
  v32:u64 = call(v27,v31) {"function":"f6"}
  v33:u64 = const() {"value":2852193251}
  v34:u64 = call(v27,v33) {"function":"f6"}
  v35:u64 = const() {"value":3019899011}
  v36:u64 = call(v27,v35) {"function":"f6"}
  v37:u64 = const() {"value":3506439267}
  v38:u64 = call(v27,v37) {"function":"f6"}
  v39:u64 = const() {"value":941844511}
  v40:u64 = call(v27,v39) {"function":"f6"}
  v41:u64 = const() {"value":3053453251}
  v42:u64 = call(v27,v41) {"function":"f6"}
  v43:u64 = const() {"value":1}
  ret(v43)
end
fn f20(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":40}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":3531603971}
  v9:u64 = call(v4,v8) {"function":"f6"}
  v10:u64 = const() {"value":2432703817}
  v11:u64 = call(v4,v10) {"function":"f6"}
  v12:u64 = const() {"value":2457727273}
  v13:u64 = call(v4,v12) {"function":"f6"}
  v14:u64 = const() {"value":3406365032}
  v15:u64 = call(v4,v14) {"function":"f6"}
  v16:u64 = const() {"value":4043333919}
  v17:u64 = call(v4,v16) {"function":"f6"}
  v18:u64 = const() {"value":1409286435}
  v19:u64 = call(v4,v18) {"function":"f6"}
  v20:u64 = const() {"value":4177527072}
  v21:u64 = call(v4,v20) {"function":"f6"}
  v22:u64 = const() {"value":4177528097}
  v23:u64 = call(v4,v22) {"function":"f6"}
  v24:u64 = const() {"value":4177529122}
  v25:u64 = call(v4,v24) {"function":"f6"}
  v26:u64 = const() {"value":2432721194}
  v27:u64 = call(v4,v26) {"function":"f6"}
  v28:u64 = const() {"value":2852717536}
  v29:u64 = call(v4,v28) {"function":"f6"}
  v30:u64 = const() {"value":3531603969}
  v31:u64 = call(v4,v30) {"function":"f6"}
  v32:u64 = const() {"value":3531603970}
  v33:u64 = call(v4,v32) {"function":"f6"}
  v34:u64 = const() {"value":3531604003}
  v35:u64 = call(v4,v34) {"function":"f6"}
  jump b9(v4)
block b2(v6:mutbuf,v7:u64)
  v36:u64 = const() {"value":41}
  v37:bool = compare.eq(v7,v36)
  branch v37 b3(v6) b4(v6,v7)
block b3(v38:mutbuf)
  v42:u64 = const() {"value":3531603969}
  v43:u64 = call(v38,v42) {"function":"f6"}
  v44:u64 = const() {"value":3531603970}
  v45:u64 = call(v38,v44) {"function":"f6"}
  v46:u64 = const() {"value":3531603971}
  v47:u64 = call(v38,v46) {"function":"f6"}
  v48:u64 = const() {"value":3019899040}
  v49:u64 = call(v38,v48) {"function":"f6"}
  v50:u64 = const() {"value":4181722113}
  v51:u64 = call(v38,v50) {"function":"f6"}
  v52:u64 = const() {"value":4181723138}
  v53:u64 = call(v38,v52) {"function":"f6"}
  v54:u64 = const() {"value":4181721088}
  v55:u64 = call(v38,v54) {"function":"f6"}
  v56:u64 = const() {"value":3531604003}
  v57:u64 = call(v38,v56) {"function":"f6"}
  jump b9(v38)
block b4(v40:mutbuf,v41:u64)
  v58:u64 = const() {"value":39}
  v59:bool = compare.eq(v41,v58)
  branch v59 b5(v40) b6(v40)
block b5(v60:mutbuf)
  v64:u64 = const() {"value":4043309087}
  v65:u64 = call(v60,v64) {"function":"f6"}
  v66:u64 = const() {"value":2594117600}
  v67:u64 = call(v60,v66) {"function":"f6"}
  jump b9(v60)
block b6(v62:mutbuf)
  v68:u64 = const() {"value":3036676160}
  v69:u64 = call(v62,v68) {"function":"f6"}
  v70:u64 = const() {"value":3558867008}
  v71:u64 = call(v62,v70) {"function":"f6"}
  v72:u64 = const() {"value":4181723137}
  v73:u64 = call(v62,v72) {"function":"f6"}
  v74:u64 = const() {"value":4181722112}
  v75:u64 = call(v62,v74) {"function":"f6"}
  jump b9(v62)
block b9(v80:mutbuf)
  v82:u64 = const() {"value":1}
  ret(v82)
end
fn f21(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":3942711391}
  v2:u64 = call(v0,v1) {"function":"f6"}
  v3:u64 = const() {"value":9}
  v4:u64 = const() {"value":2}
  v5:u64 = call(v0,v3,v4) {"function":"f11"}
  v6:u64 = const() {"value":3405905953}
  v7:u64 = call(v0,v6) {"function":"f6"}
  v8:u64 = const() {"value":3942711423}
  v9:u64 = call(v0,v8) {"function":"f6"}
  v10:u64 = call(v0,v3,v4) {"function":"f11"}
  v11:u64 = const() {"value":2332164096}
  v12:u64 = call(v0,v11) {"function":"f6"}
  v13:u64 = const() {"value":3019899011}
  v14:u64 = call(v0,v13) {"function":"f6"}
  v15:u64 = const() {"value":3506439267}
  v16:u64 = call(v0,v15) {"function":"f6"}
  v17:u64 = const() {"value":941844484}
  v18:u64 = call(v0,v17) {"function":"f6"}
  v19:u64 = const() {"value":3053453251}
  v20:u64 = call(v0,v19) {"function":"f6"}
  v21:u64 = const() {"value":1}
  ret(v21)
end
fn f22(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b3(v0)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":2852389862}
  v9:u64 = call(v4,v8) {"function":"f6"}
  v10:u64 = const() {"value":2852324325}
  v11:u64 = call(v4,v10) {"function":"f6"}
  v12:u64 = const() {"value":2852258788}
  v13:u64 = call(v4,v12) {"function":"f6"}
  v14:u64 = const() {"value":2852193251}
  v15:u64 = call(v4,v14) {"function":"f6"}
  v16:u64 = const() {"value":2852127714}
  v17:u64 = call(v4,v16) {"function":"f6"}
  jump b3(v4)
block b3(v18:mutbuf)
  v20:u64 = const() {"value":3942711455}
  v21:u64 = call(v18,v20) {"function":"f6"}
  v22:u64 = const() {"value":9}
  v23:u64 = const() {"value":2}
  v24:u64 = call(v18,v22,v23) {"function":"f11"}
  v25:u64 = const() {"value":3406037031}
  v26:u64 = call(v18,v25) {"function":"f6"}
  v27:u64 = const() {"value":3943104735}
  v28:u64 = call(v18,v27) {"function":"f6"}
  v29:u64 = call(v18,v22,v23) {"function":"f11"}
  v30:u64 = const() {"value":3942842559}
  v31:u64 = call(v18,v30) {"function":"f6"}
  v32:u64 = call(v18,v22,v23) {"function":"f11"}
  v33:u64 = const() {"value":3406102631}
  v34:u64 = call(v18,v33) {"function":"f6"}
  v35:u64 = call(v18,v27) {"function":"f6"}
  v36:u64 = call(v18,v22,v23) {"function":"f11"}
  v37:u64 = const() {"value":2332295168}
  v38:u64 = call(v18,v37) {"function":"f6"}
  v39:u64 = const() {"value":2332360770}
  v40:u64 = call(v18,v39) {"function":"f6"}
  v41:u64 = const() {"value":3019899270}
  v42:u64 = call(v18,v41) {"function":"f6"}
  v43:u64 = const() {"value":3942776863}
  v44:u64 = call(v18,v43) {"function":"f6"}
  v45:u64 = const() {"value":1409286344}
  v46:u64 = call(v18,v45) {"function":"f6"}
  v47:u64 = const() {"value":943723588}
  v48:u64 = call(v18,v47) {"function":"f6"}
  v49:u64 = const() {"value":939529220}
  v50:u64 = call(v18,v49) {"function":"f6"}
  v51:u64 = const() {"value":4043310278}
  v52:u64 = call(v18,v51) {"function":"f6"}
  v53:u64 = const() {"value":1426063265}
  v54:u64 = call(v18,v53) {"function":"f6"}
  v55:u64 = const() {"value":335544325}
  v56:u64 = call(v18,v55) {"function":"f6"}
  v57:u64 = const() {"value":3506439366}
  v58:u64 = call(v18,v57) {"function":"f6"}
  v59:u64 = const() {"value":946235460}
  v60:u64 = call(v18,v59) {"function":"f6"}
  v61:u64 = const() {"value":942041092}
  v62:u64 = call(v18,v61) {"function":"f6"}
  v63:u64 = const() {"value":3053453222}
  v64:u64 = call(v18,v63) {"function":"f6"}
  v65:u64 = const() {"value":1}
  ret(v65)
end
fn f23(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = call(v1,v2) {"function":"f46"}
  v5:u64 = const() {"value":2}
  v6:bool = compare.eq(v4,v5)
  v7:u64 = const() {"value":1}
  v8:u64 = select(v6,v7,v3)
  v9:u64 = call(v1,v2) {"function":"f46"}
  v10:u64 = const() {"value":3}
  v11:bool = compare.eq(v9,v10)
  branch v11 b1(v0,v1,v2,v8) b8(v0,v1,v8)
block b1(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:u64 = const() {"value":64}
  v21:u64 = const() {"value":56}
  v22:u64 = int.mul.wrap(v14,v21)
  v23:u64 = int.add.wrap(v20,v22)
  v24:u64 = const() {"value":24}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v13,v25) {"function":"f72"}
  v27:u64 = call(v13,v14) {"function":"f47"}
  v28:u64 = int.add.wrap(v26,v27)
  v29:usize = int.cast(v26) {"mode":"wrap"}
  v30:u8 = buffer.load(v12,v29)
  v31:u64 = int.cast(v30) {"mode":"wrap"}
  v32:u64 = const() {"value":45}
  v33:bool = compare.eq(v31,v32)
  v34:u64 = const() {"value":1}
  v35:u64 = const() {"value":0}
  v36:u64 = select(v33,v34,v35)
  v37:u64 = int.add.wrap(v26,v36)
  jump b3(v12,v13,v15,v37,v28,v36)
block b3(v38:readbuf,v39:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v45:bool = compare.lt(v42,v43)
  branch v45 b4(v38,v39,v41,v42,v43,v44) b5(v38,v39,v41,v44)
block b4(v46:readbuf,v47:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64)
  v60:usize = int.cast(v50) {"mode":"wrap"}
  v61:u8 = buffer.load(v46,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = const() {"value":48}
  v64:bool = compare.lt(v62,v63)
  v65:u64 = const() {"value":57}
  v66:bool = compare.gt(v62,v65)
  v67:bool = bool.or(v64,v66)
  branch v67 b6(v46,v47) b7(v46,v47,v49,v50,v51,v52,v62)
block b5(v53:readbuf,v54:mutbuf,v56:u64,v59:u64)
  v92:u64 = const() {"value":1}
  v93:bool = compare.eq(v59,v92)
  v94:u64 = const() {"value":0}
  v95:u64 = int.sub.wrap(v94,v56)
  v96:u64 = select(v93,v95,v56)
  jump b8(v53,v54,v96)
block b6(v68:readbuf,v69:mutbuf)
  v84:u64 = const() {"value":0}
  ret(v84)
block b7(v76:readbuf,v77:mutbuf,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v85:u64 = const() {"value":10}
  v86:u64 = int.mul.wrap(v79,v85)
  v87:u64 = int.add.wrap(v86,v83)
  v88:u64 = const() {"value":48}
  v89:u64 = int.sub.wrap(v87,v88)
  v90:u64 = const() {"value":1}
  v91:u64 = int.add.wrap(v80,v90)
  jump b3(v76,v77,v89,v91,v81,v82)
block b8(v97:readbuf,v98:mutbuf,v100:u64)
  v101:u64 = const() {"value":3531603968}
  v102:u64 = const() {"value":65535}
  v103:u64 = bit.and(v100,v102)
  v104:u64 = const() {"value":5}
  v105:u64 = int.shl.checked(v103,v104)
  v106:u64 = bit.or(v101,v105)
  v107:u64 = call(v98,v106) {"function":"f6"}
  v108:u64 = const() {"value":4070572032}
  v109:u64 = const() {"value":16}
  v110:u64 = int.shr.checked(v100,v109)
  v111:u64 = bit.and(v110,v102)
  v112:u64 = int.shl.checked(v111,v104)
  v113:u64 = bit.or(v108,v112)
  v114:u64 = call(v98,v113) {"function":"f6"}
  v115:u64 = const() {"value":4072669184}
  v116:u64 = const() {"value":32}
  v117:u64 = int.shr.checked(v100,v116)
  v118:u64 = bit.and(v117,v102)
  v119:u64 = int.shl.checked(v118,v104)
  v120:u64 = bit.or(v115,v119)
  v121:u64 = call(v98,v120) {"function":"f6"}
  v122:u64 = const() {"value":4074766336}
  v123:u64 = const() {"value":48}
  v124:u64 = int.shr.checked(v100,v123)
  v125:u64 = int.shl.checked(v124,v104)
  v126:u64 = bit.or(v122,v125)
  v127:u64 = call(v98,v126) {"function":"f6"}
  v128:u64 = const() {"value":1}
  ret(v128)
end
fn f24(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = call(v2) {"function":"f4"}
  v6:u64 = const() {"value":3}
  v7:bool = compare.eq(v3,v6)
  v8:u64 = const() {"value":4}
  v9:bool = compare.eq(v3,v8)
  v10:bool = bool.or(v7,v9)
  v11:u64 = const() {"value":1}
  v12:u64 = const() {"value":0}
  v13:u64 = select(v10,v11,v12)
  v14:bool = compare.eq(v13,v11)
  v15:bool = compare.eq(v2,v6)
  v16:bool = bool.or(v14,v15)
  v17:bool = compare.eq(v2,v8)
  v18:bool = bool.or(v16,v17)
  branch v18 b1(v0,v1,v2,v4,v5,v13,v12) b36(v0,v1,v2,v4,v5,v13,v12)
block b1(v19:mutbuf,v20:u64,v21:u64,v23:u64,v24:u64,v25:u64,v26:u64)
  v35:u64 = const() {"value":20}
  v36:bool = compare.eq(v20,v35)
  branch v36 b3(v19,v20,v21,v23,v24,v25,v26) b4(v19,v20,v21,v23,v24,v25,v26)
block b3(v37:mutbuf,v38:u64,v39:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v53:u64 = call(v37,v41) {"function":"f48"}
  v54:u64 = call(v37,v53) {"function":"f105"}
  v55:u64 = const() {"value":1}
  v56:bool = compare.eq(v54,v55)
  branch v56 b5(v37,v39,v43) b36(v37,v38,v39,v41,v42,v43,v44)
block b4(v45:mutbuf,v46:u64,v47:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v118:u64 = const() {"value":19}
  v119:bool = compare.eq(v46,v118)
  v120:u64 = const() {"value":52}
  v121:bool = compare.eq(v46,v120)
  v122:bool = bool.or(v119,v121)
  branch v122 b11(v45,v46,v47) b12(v45,v46,v47,v49,v50,v51,v52)
block b5(v57:mutbuf,v59:u64,v63:u64)
  v73:u64 = const() {"value":0}
  v74:bool = compare.eq(v63,v73)
  v75:u64 = const() {"value":3}
  v76:bool = compare.ne(v59,v75)
  v77:u64 = const() {"value":4}
  v78:bool = compare.ne(v59,v77)
  v79:bool = bool.and(v76,v78)
  v80:bool = bool.or(v74,v79)
  branch v80 b7(v57) b8(v57,v59)
block b7(v81:mutbuf)
  v97:u64 = const() {"value":0}
  ret(v97)
block b8(v89:mutbuf,v91:u64)
  v98:u64 = const() {"value":3}
  v99:bool = compare.eq(v91,v98)
  branch v99 b9(v89) b10(v89)
block b9(v100:mutbuf)
  v116:u64 = call(v100) {"function":"f29"}
  ret(v116)
block b10(v108:mutbuf)
  v117:u64 = const() {"value":1}
  ret(v117)
block b11(v123:mutbuf,v124:u64,v125:u64)
  v139:u64 = const() {"value":3036676161}
  v140:u64 = call(v123,v139) {"function":"f6"}
  v141:u64 = const() {"value":3558867104}
  v142:u64 = call(v123,v141) {"function":"f6"}
  v143:u64 = const() {"value":2969568319}
  v144:u64 = call(v123,v143) {"function":"f6"}
  v145:u64 = const() {"value":3}
  v146:bool = compare.eq(v125,v145)
  branch v146 b13(v123,v124) b14(v123,v124)
block b12(v131:mutbuf,v132:u64,v133:u64,v135:u64,v136:u64,v137:u64,v138:u64)
  v219:u64 = const() {"value":30}
  v220:bool = compare.ne(v132,v219)
  v221:u64 = const() {"value":24}
  v222:bool = compare.lt(v132,v221)
  v223:u64 = const() {"value":29}
  v224:bool = compare.gt(v132,v223)
  v225:bool = bool.or(v222,v224)
  v226:bool = bool.and(v220,v225)
  branch v226 b19(v131,v132,v133) b36(v131,v132,v133,v135,v136,v137,v138)
block b13(v147:mutbuf,v148:u64)
  v163:u64 = const() {"value":1409286337}
  v164:u64 = call(v147,v163) {"function":"f6"}
  v165:u64 = const() {"value":3534749698}
  v166:u64 = call(v147,v165) {"function":"f6"}
  v167:u64 = const() {"value":2470476866}
  v168:u64 = call(v147,v167) {"function":"f6"}
  jump b15(v147,v148)
block b14(v155:mutbuf,v156:u64)
  v169:u64 = const() {"value":1409286305}
  v170:u64 = call(v155,v169) {"function":"f6"}
  v171:u64 = const() {"value":3538944002}
  v172:u64 = call(v155,v171) {"function":"f6"}
  jump b15(v155,v156)
block b15(v173:mutbuf,v174:u64)
  v181:u64 = const() {"value":3942776863}
  v182:u64 = call(v173,v181) {"function":"f6"}
  v183:u64 = const() {"value":1}
  v184:u64 = const() {"value":4}
  v185:u64 = call(v173,v183,v184) {"function":"f11"}
  v186:u64 = const() {"value":52}
  v187:bool = compare.eq(v174,v186)
  branch v187 b16(v173) b17(v173)
block b16(v188:mutbuf)
  v204:u64 = const() {"value":2596342786}
  v205:u64 = call(v188,v204) {"function":"f6"}
  v206:u64 = const() {"value":2600566848}
  v207:u64 = call(v188,v206) {"function":"f6"}
  jump b18(v188)
block b17(v196:mutbuf)
  v208:u64 = const() {"value":2596342784}
  v209:u64 = call(v196,v208) {"function":"f6"}
  jump b18(v196)
block b18(v210:mutbuf)
  v218:u64 = const() {"value":1}
  ret(v218)
block b19(v227:mutbuf,v228:u64,v229:u64)
  v243:u64 = const() {"value":37}
  v244:bool = compare.eq(v228,v243)
  branch v244 b21(v227,v229) b22(v227,v228,v229)
block b21(v245:mutbuf,v247:u64)
  v261:u64 = const() {"value":2604760066}
  v262:u64 = call(v245,v261) {"function":"f6"}
  v263:u64 = const() {"value":2600565760}
  v264:u64 = call(v245,v263) {"function":"f6"}
  v265:u64 = const() {"value":3951098975}
  v266:u64 = call(v245,v265) {"function":"f6"}
  v267:u64 = const() {"value":0}
  v268:u64 = const() {"value":4}
  v269:u64 = call(v245,v267,v268) {"function":"f11"}
  v270:u64 = const() {"value":3}
  v271:bool = compare.eq(v247,v270)
  branch v271 b23(v245) b24(v245)
block b22(v253:mutbuf,v254:u64,v255:u64)
  v290:u64 = const() {"value":18}
  v291:bool = compare.eq(v254,v290)
  branch v291 b25(v253,v255) b26(v253,v254,v255)
block b23(v272:mutbuf)
  v288:u64 = call(v272) {"function":"f29"}
  ret(v288)
block b24(v280:mutbuf)
  v289:u64 = const() {"value":1}
  ret(v289)
block b25(v292:mutbuf,v294:u64)
  v308:u64 = const() {"value":3}
  v309:bool = compare.eq(v294,v308)
  v310:u64 = const() {"value":3405840384}
  v311:u64 = const() {"value":3942711296}
  v312:u64 = select(v309,v310,v311)
  v313:u64 = call(v292,v312) {"function":"f6"}
  jump b32(v292,v294)
block b26(v300:mutbuf,v301:u64,v302:u64)
  v314:u64 = const() {"value":17}
  v315:bool = compare.eq(v301,v314)
  branch v315 b27(v300,v302) b28(v300,v301,v302)
block b27(v316:mutbuf,v318:u64)
  v332:u64 = const() {"value":2868969472}
  v333:u64 = call(v316,v332) {"function":"f6"}
  jump b32(v316,v318)
block b28(v324:mutbuf,v325:u64,v326:u64)
  v334:u64 = const() {"value":51}
  v335:bool = compare.eq(v325,v334)
  branch v335 b29(v324,v326) b30(v324)
block b29(v336:mutbuf,v338:u64)
  v352:u64 = const() {"value":3942646752}
  v353:u64 = call(v336,v352) {"function":"f6"}
  jump b32(v336,v338)
block b30(v344:mutbuf)
  v354:u64 = const() {"value":0}
  ret(v354)
block b32(v363:mutbuf,v365:u64)
  v371:u64 = const() {"value":3}
  v372:bool = compare.eq(v365,v371)
  branch v372 b33(v363) b34(v363)
block b33(v373:mutbuf)
  v389:u64 = call(v373) {"function":"f29"}
  ret(v389)
block b34(v381:mutbuf)
  v390:u64 = const() {"value":7}
  v391:u64 = const() {"value":4}
  v392:u64 = call(v381,v390,v391) {"function":"f11"}
  v393:u64 = const() {"value":1}
  ret(v393)
block b36(v402:mutbuf,v403:u64,v404:u64,v406:u64,v407:u64,v408:u64,v409:u64)
  v410:u64 = const() {"value":14}
  v411:bool = compare.eq(v403,v410)
  branch v411 b37(v402,v404,v407,v409) b38(v402,v403,v404,v406,v407,v408,v409)
block b37(v412:mutbuf,v414:u64,v417:u64,v419:u64)
  v428:u64 = const() {"value":2332098560}
  v429:u64 = call(v412,v428) {"function":"f6"}
  jump b98(v412,v414,v417,v419)
block b38(v420:mutbuf,v421:u64,v422:u64,v424:u64,v425:u64,v426:u64,v427:u64)
  v430:u64 = const() {"value":15}
  v431:bool = compare.eq(v421,v430)
  branch v431 b39(v420,v422,v425,v427) b40(v420,v421,v422,v424,v425,v426,v427)
block b39(v432:mutbuf,v434:u64,v437:u64,v439:u64)
  v448:u64 = const() {"value":3405840384}
  v449:u64 = call(v432,v448) {"function":"f6"}
  jump b98(v432,v434,v437,v439)
block b40(v440:mutbuf,v441:u64,v442:u64,v444:u64,v445:u64,v446:u64,v447:u64)
  v450:u64 = const() {"value":16}
  v451:bool = compare.eq(v441,v450)
  branch v451 b41(v440,v442,v445,v447) b42(v440,v441,v442,v444,v445,v446,v447)
block b41(v452:mutbuf,v454:u64,v457:u64,v459:u64)
  v468:u64 = const() {"value":2600565760}
  v469:u64 = call(v452,v468) {"function":"f6"}
  jump b98(v452,v454,v457,v459)
block b42(v460:mutbuf,v461:u64,v462:u64,v464:u64,v465:u64,v466:u64,v467:u64)
  v470:u64 = const() {"value":37}
  v471:bool = compare.eq(v461,v470)
  branch v471 b43(v460,v462,v465) b44(v460,v461,v462,v464,v465,v466,v467)
block b43(v472:mutbuf,v474:u64,v477:u64)
  v488:u64 = const() {"value":2613148674}
  v489:u64 = call(v472,v488) {"function":"f6"}
  v490:u64 = const() {"value":3019898946}
  v491:u64 = call(v472,v490) {"function":"f6"}
  v492:u64 = const() {"value":3558867072}
  v493:u64 = call(v472,v492) {"function":"f6"}
  v494:u64 = const() {"value":2600565760}
  v495:u64 = call(v472,v494) {"function":"f6"}
  v496:u64 = const() {"value":1}
  jump b98(v472,v474,v477,v496)
block b44(v480:mutbuf,v481:u64,v482:u64,v484:u64,v485:u64,v486:u64,v487:u64)
  v497:u64 = const() {"value":17}
  v498:bool = compare.eq(v481,v497)
  branch v498 b45(v480,v482,v485) b46(v480,v481,v482,v484,v485,v486,v487)
block b45(v499:mutbuf,v501:u64,v504:u64)
  v515:u64 = const() {"value":2868969472}
  v516:u64 = call(v499,v515) {"function":"f6"}
  v517:u64 = const() {"value":3}
  v518:u64 = const() {"value":4}
  v519:u64 = call(v499,v517,v518) {"function":"f11"}
  v520:u64 = const() {"value":1}
  jump b98(v499,v501,v504,v520)
block b46(v507:mutbuf,v508:u64,v509:u64,v511:u64,v512:u64,v513:u64,v514:u64)
  v521:u64 = const() {"value":18}
  v522:bool = compare.eq(v508,v521)
  branch v522 b47(v507,v509,v512,v514) b48(v507,v508,v509,v511,v512,v513,v514)
block b47(v523:mutbuf,v525:u64,v528:u64,v530:u64)
  v539:u64 = const() {"value":3942711296}
  v540:u64 = call(v523,v539) {"function":"f6"}
  v541:u64 = const() {"value":2}
  v542:u64 = const() {"value":4}
  v543:u64 = call(v523,v541,v542) {"function":"f11"}
  jump b98(v523,v525,v528,v530)
block b48(v531:mutbuf,v532:u64,v533:u64,v535:u64,v536:u64,v537:u64,v538:u64)
  v544:u64 = const() {"value":48}
  v545:bool = compare.eq(v532,v544)
  v546:u64 = const() {"value":38}
  v547:bool = compare.eq(v532,v546)
  v548:bool = bool.or(v545,v547)
  branch v548 b49(v531,v532,v533,v536,v538) b50(v531,v532,v533,v535,v536,v537,v538)
block b49(v549:mutbuf,v550:u64,v551:u64,v554:u64,v556:u64)
  v565:u64 = const() {"value":4043309119}
  v566:u64 = const() {"value":10}
  v567:u64 = int.shl.checked(v554,v566)
  v568:u64 = bit.or(v565,v567)
  v569:u64 = call(v549,v568) {"function":"f6"}
  v570:u64 = const() {"value":3}
  v571:u64 = const() {"value":4}
  v572:u64 = call(v549,v570,v571) {"function":"f11"}
  v573:u64 = const() {"value":48}
  v574:bool = compare.eq(v550,v573)
  v575:u64 = const() {"value":2596347904}
  v576:u64 = const() {"value":2596348928}
  v577:u64 = select(v574,v575,v576)
  v578:u64 = call(v549,v577) {"function":"f6"}
  jump b98(v549,v551,v554,v556)
block b50(v557:mutbuf,v558:u64,v559:u64,v561:u64,v562:u64,v563:u64,v564:u64)
  v579:u64 = const() {"value":19}
  v580:bool = compare.eq(v558,v579)
  branch v580 b51(v557,v559,v562,v564) b52(v557,v558,v559,v561,v562,v563,v564)
block b51(v581:mutbuf,v583:u64,v586:u64,v588:u64)
  v597:u64 = const() {"value":3036676161}
  v598:u64 = call(v581,v597) {"function":"f6"}
  v599:u64 = const() {"value":3558867104}
  v600:u64 = call(v581,v599) {"function":"f6"}
  v601:u64 = const() {"value":2596341760}
  v602:u64 = call(v581,v601) {"function":"f6"}
  jump b98(v581,v583,v586,v588)
block b52(v589:mutbuf,v590:u64,v591:u64,v593:u64,v594:u64,v595:u64,v596:u64)
  v603:u64 = const() {"value":20}
  v604:bool = compare.eq(v590,v603)
  branch v604 b53(v589,v591,v593,v594) b54(v589,v590,v591,v594,v595,v596)
block b53(v605:mutbuf,v607:u64,v609:u64,v610:u64)
  v621:u64 = call(v605,v609) {"function":"f48"}
  v622:u64 = call(v605,v621) {"function":"f105"}
  v623:u64 = const() {"value":1}
  v624:bool = compare.eq(v622,v623)
  v625:u64 = const() {"value":0}
  v626:u64 = select(v624,v623,v625)
  jump b98(v605,v607,v610,v626)
block b54(v613:mutbuf,v614:u64,v615:u64,v618:u64,v619:u64,v620:u64)
  v627:u64 = const() {"value":47}
  v628:bool = compare.eq(v614,v627)
  v629:u64 = const() {"value":53}
  v630:bool = compare.eq(v614,v629)
  v631:bool = bool.or(v628,v630)
  branch v631 b55(v613,v615,v618,v620) b56(v613,v614,v615,v618,v619,v620)
block b55(v632:mutbuf,v634:u64,v637:u64,v639:u64)
  v648:u64 = const() {"value":2854224864}
  v649:u64 = call(v632,v648) {"function":"f6"}
  jump b98(v632,v634,v637,v639)
block b56(v640:mutbuf,v641:u64,v642:u64,v645:u64,v646:u64,v647:u64)
  v650:u64 = const() {"value":45}
  v651:bool = compare.eq(v641,v650)
  v652:u64 = const() {"value":46}
  v653:bool = compare.eq(v641,v652)
  v654:bool = bool.or(v651,v653)
  branch v654 b57(v640,v642,v645,v647) b58(v640,v641,v642,v645,v646,v647)
block b57(v655:mutbuf,v657:u64,v660:u64,v662:u64)
  v671:u64 = const() {"value":2852192256}
  v672:u64 = call(v655,v671) {"function":"f6"}
  jump b98(v655,v657,v660,v662)
block b58(v663:mutbuf,v664:u64,v665:u64,v668:u64,v669:u64,v670:u64)
  v673:u64 = const() {"value":52}
  v674:bool = compare.eq(v664,v673)
  branch v674 b59(v663,v665,v668,v670) b60(v663,v664,v665,v668,v669,v670)
block b59(v675:mutbuf,v677:u64,v680:u64,v682:u64)
  v691:u64 = const() {"value":3036676161}
  v692:u64 = call(v675,v691) {"function":"f6"}
  v693:u64 = const() {"value":3558867104}
  v694:u64 = call(v675,v693) {"function":"f6"}
  v695:u64 = const() {"value":2596341762}
  v696:u64 = call(v675,v695) {"function":"f6"}
  v697:u64 = const() {"value":2600566848}
  v698:u64 = call(v675,v697) {"function":"f6"}
  jump b98(v675,v677,v680,v682)
block b60(v683:mutbuf,v684:u64,v685:u64,v688:u64,v689:u64,v690:u64)
  v699:u64 = const() {"value":21}
  v700:bool = compare.eq(v684,v699)
  branch v700 b61(v683,v685,v688,v690) b62(v683,v684,v685,v688,v689,v690)
block b61(v701:mutbuf,v703:u64,v706:u64,v708:u64)
  v717:u64 = const() {"value":3389063168}
  v718:u64 = call(v701,v717) {"function":"f6"}
  jump b98(v701,v703,v706,v708)
block b62(v709:mutbuf,v710:u64,v711:u64,v714:u64,v715:u64,v716:u64)
  v719:u64 = const() {"value":22}
  v720:bool = compare.eq(v710,v719)
  v721:u64 = const() {"value":23}
  v722:bool = compare.eq(v710,v721)
  v723:bool = bool.or(v720,v722)
  branch v723 b63(v709,v711,v714,v716) b64(v709,v710,v711,v714,v715,v716)
block b63(v724:mutbuf,v726:u64,v729:u64,v731:u64)
  v740:u64 = const() {"value":2315321344}
  v741:u64 = call(v724,v740) {"function":"f6"}
  jump b98(v724,v726,v729,v731)
block b64(v732:mutbuf,v733:u64,v734:u64,v737:u64,v738:u64,v739:u64)
  v742:u64 = const() {"value":30}
  v743:bool = compare.eq(v733,v742)
  branch v743 b65(v732,v734,v737,v739) b66(v732,v733,v734,v737,v738,v739)
block b65(v744:mutbuf,v746:u64,v749:u64,v751:u64)
  v760:u64 = const() {"value":4043309087}
  v761:u64 = call(v744,v760) {"function":"f6"}
  v762:u64 = const() {"value":2592215072}
  v763:u64 = call(v744,v762) {"function":"f6"}
  jump b98(v744,v746,v749,v751)
block b66(v752:mutbuf,v753:u64,v754:u64,v757:u64,v758:u64,v759:u64)
  v764:u64 = const() {"value":24}
  v765:bool = compare.ge(v753,v764)
  v766:u64 = const() {"value":29}
  v767:bool = compare.le(v753,v766)
  v768:bool = bool.and(v765,v767)
  branch v768 b67(v752,v753,v754,v757,v758,v759) b68(v752)
block b67(v769:mutbuf,v770:u64,v771:u64,v774:u64,v775:u64,v776:u64)
  v785:u64 = const() {"value":3942711327}
  v786:u64 = call(v769,v785) {"function":"f6"}
  v787:u64 = const() {"value":0}
  v788:u64 = const() {"value":25}
  v789:bool = compare.eq(v770,v788)
  branch v789 b69(v769,v771,v774,v776) b70(v769,v770,v771,v774,v775,v776,v787)
block b68(v777:mutbuf)
  v961:u64 = const() {"value":0}
  ret(v961)
block b69(v790:mutbuf,v792:u64,v795:u64,v797:u64)
  v808:u64 = const() {"value":1}
  jump b83(v790,v792,v795,v797,v808)
block b70(v799:mutbuf,v800:u64,v801:u64,v804:u64,v805:u64,v806:u64,v807:u64)
  v809:u64 = const() {"value":26}
  v810:bool = compare.eq(v800,v809)
  branch v810 b71(v799,v801,v804,v805,v806) b72(v799,v800,v801,v804,v805,v806,v807)
block b71(v811:mutbuf,v813:u64,v816:u64,v817:u64,v818:u64)
  v829:u64 = const() {"value":1}
  v830:bool = compare.eq(v817,v829)
  v831:u64 = const() {"value":11}
  v832:u64 = const() {"value":3}
  v833:u64 = select(v830,v831,v832)
  jump b83(v811,v813,v816,v818,v833)
block b72(v820:mutbuf,v821:u64,v822:u64,v825:u64,v826:u64,v827:u64,v828:u64)
  v834:u64 = const() {"value":27}
  v835:bool = compare.eq(v821,v834)
  branch v835 b73(v820,v822,v825,v826,v827) b74(v820,v821,v822,v825,v826,v827,v828)
block b73(v836:mutbuf,v838:u64,v841:u64,v842:u64,v843:u64)
  v854:u64 = const() {"value":1}
  v855:bool = compare.eq(v842,v854)
  v856:u64 = const() {"value":13}
  v857:u64 = const() {"value":9}
  v858:u64 = select(v855,v856,v857)
  jump b83(v836,v838,v841,v843,v858)
block b74(v845:mutbuf,v846:u64,v847:u64,v850:u64,v851:u64,v852:u64,v853:u64)
  v859:u64 = const() {"value":28}
  v860:bool = compare.eq(v846,v859)
  branch v860 b75(v845,v847,v850,v851,v852) b76(v845,v846,v847,v850,v851,v852,v853)
block b75(v861:mutbuf,v863:u64,v866:u64,v867:u64,v868:u64)
  v879:u64 = const() {"value":1}
  v880:bool = compare.eq(v867,v879)
  v881:u64 = const() {"value":12}
  v882:u64 = const() {"value":8}
  v883:u64 = select(v880,v881,v882)
  jump b83(v861,v863,v866,v868,v883)
block b76(v870:mutbuf,v871:u64,v872:u64,v875:u64,v876:u64,v877:u64,v878:u64)
  v884:u64 = const() {"value":29}
  v885:bool = compare.eq(v871,v884)
  branch v885 b77(v870,v872,v875,v876,v877) b83(v870,v872,v875,v877,v878)
block b77(v886:mutbuf,v888:u64,v891:u64,v892:u64,v893:u64)
  v904:u64 = const() {"value":1}
  v905:bool = compare.eq(v892,v904)
  v906:u64 = const() {"value":10}
  v907:u64 = const() {"value":2}
  v908:u64 = select(v905,v906,v907)
  jump b83(v886,v888,v891,v893,v908)
block b83(v945:mutbuf,v947:u64,v950:u64,v952:u64,v953:u64)
  v954:u64 = const() {"value":2594113504}
  v955:u64 = const() {"value":1}
  v956:u64 = bit.xor(v953,v955)
  v957:u64 = const() {"value":12}
  v958:u64 = int.shl.checked(v956,v957)
  v959:u64 = bit.or(v954,v958)
  v960:u64 = call(v945,v959) {"function":"f6"}
  jump b98(v945,v947,v950,v952)
block b98(v1074:mutbuf,v1076:u64,v1079:u64,v1081:u64)
  v1082:u64 = const() {"value":64}
  v1083:bool = compare.lt(v1079,v1082)
  v1084:u64 = const() {"value":0}
  v1085:bool = compare.ne(v1081,v1084)
  v1086:bool = bool.and(v1083,v1085)
  branch v1086 b99(v1074,v1076,v1079) b101(v1074,v1076,v1079)
block b99(v1087:mutbuf,v1089:u64,v1092:u64)
  v1103:u64 = const() {"value":3544251393}
  v1104:u64 = const() {"value":16}
  v1105:u64 = int.shl.checked(v1092,v1104)
  v1106:u64 = bit.or(v1103,v1105)
  v1107:u64 = call(v1087,v1106) {"function":"f6"}
  v1108:u64 = const() {"value":3019898945}
  v1109:u64 = call(v1087,v1108) {"function":"f6"}
  v1110:u64 = const() {"value":3558867072}
  v1111:u64 = call(v1087,v1110) {"function":"f6"}
  jump b101(v1087,v1089,v1092)
block b101(v1112:mutbuf,v1114:u64,v1117:u64)
  v1120:u64 = const() {"value":3}
  v1121:bool = compare.eq(v1114,v1120)
  branch v1121 b102(v1112) b103(v1112,v1117)
block b102(v1122:mutbuf)
  v1138:u64 = const() {"value":2470476800}
  v1139:u64 = call(v1122,v1138) {"function":"f6"}
  v1140:u64 = const() {"value":1}
  ret(v1140)
block b103(v1130:mutbuf,v1135:u64)
  v1141:u64 = const() {"value":0}
  v1142:u64 = call(v1130,v1141,v1135) {"function":"f10"}
  ret(v1142)
end
fn f25(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16384}
  v5:u64 = call(v1,v3,v4) {"function":"f49"}
  v6:u64 = call(v1,v5) {"function":"f30"}
  v7:u64 = const() {"value":131072}
  v8:u64 = call(v1,v3,v7) {"function":"f49"}
  v9:u64 = const() {"value":65536}
  v10:u64 = call(v1,v3,v9) {"function":"f49"}
  v11:u64 = const() {"value":4}
  v12:bool = compare.eq(v6,v11)
  v13:u64 = const() {"value":5}
  v14:bool = compare.eq(v6,v13)
  v15:bool = bool.or(v12,v14)
  branch v15 b1(v0,v1,v2) b2(v0,v1,v2,v3,v6,v8,v10)
block b1(v16:readbuf,v17:mutbuf,v18:mutbuf)
  v30:u64 = const() {"value":1}
  ret(v30)
block b2(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64)
  v31:u64 = const() {"value":32768}
  v32:u64 = call(v24,v26,v31) {"function":"f49"}
  v33:u64 = call(v24,v25,v32) {"function":"f15"}
  v34:u64 = const() {"value":0}
  v35:bool = compare.eq(v33,v34)
  branch v35 b3(v23,v24,v25) b4(v23,v24,v25,v26,v27,v28,v29)
block b3(v36:readbuf,v37:mutbuf,v38:mutbuf)
  v50:u64 = const() {"value":0}
  ret(v50)
block b4(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64)
  v51:u64 = const() {"value":1}
  v52:bool = compare.eq(v47,v51)
  branch v52 b5(v43,v44,v45,v48,v49) b6(v43,v44,v45,v46,v47,v48,v49)
block b5(v53:readbuf,v54:mutbuf,v55:mutbuf,v58:u64,v59:u64)
  v67:u64 = call(v54,v58) {"function":"f48"}
  v68:u64 = call(v53,v54,v67) {"function":"f23"}
  v69:u64 = const() {"value":0}
  v70:bool = compare.eq(v68,v69)
  branch v70 b7(v53,v54,v55) b53(v53,v54,v55,v59)
block b6(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64,v66:u64)
  v86:u64 = const() {"value":36}
  v87:bool = compare.eq(v64,v86)
  branch v87 b9(v60,v61,v62,v66) b10(v60,v61,v62,v63,v64,v65,v66)
block b7(v71:readbuf,v72:mutbuf,v73:mutbuf)
  v85:u64 = const() {"value":0}
  ret(v85)
block b9(v88:readbuf,v89:mutbuf,v90:mutbuf,v94:u64)
  v102:u64 = const() {"value":3531603968}
  v103:u64 = call(v89,v102) {"function":"f6"}
  jump b53(v88,v89,v90,v94)
block b10(v95:readbuf,v96:mutbuf,v97:mutbuf,v98:u64,v99:u64,v100:u64,v101:u64)
  v104:u64 = const() {"value":39}
  v105:bool = compare.ge(v99,v104)
  v106:u64 = const() {"value":43}
  v107:bool = compare.le(v99,v106)
  v108:bool = bool.and(v105,v107)
  branch v108 b11(v95,v96,v97,v99,v101) b12(v95,v96,v97,v98,v99,v100,v101)
block b11(v109:readbuf,v110:mutbuf,v111:mutbuf,v113:u64,v115:u64)
  v123:u64 = call(v110,v113) {"function":"f20"}
  jump b53(v109,v110,v111,v115)
block b12(v116:readbuf,v117:mutbuf,v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64)
  v124:u64 = const() {"value":10}
  v125:bool = compare.eq(v120,v124)
  v126:u64 = const() {"value":11}
  v127:bool = compare.eq(v120,v126)
  v128:bool = bool.or(v125,v127)
  branch v128 b13(v116,v117,v118,v120,v122) b14(v116,v117,v118,v119,v120,v121,v122)
block b13(v129:readbuf,v130:mutbuf,v131:mutbuf,v133:u64,v135:u64)
  v143:u64 = const() {"value":11}
  v144:bool = compare.eq(v133,v143)
  v145:u64 = const() {"value":1}
  v146:u64 = const() {"value":0}
  v147:u64 = select(v144,v145,v146)
  v148:u64 = call(v130,v147) {"function":"f19"}
  jump b53(v129,v130,v131,v135)
block b14(v136:readbuf,v137:mutbuf,v138:mutbuf,v139:u64,v140:u64,v141:u64,v142:u64)
  v149:u64 = const() {"value":55}
  v150:bool = compare.eq(v140,v149)
  branch v150 b15(v136,v137,v138,v142) b16(v136,v137,v138,v139,v140,v141,v142)
block b15(v151:readbuf,v152:mutbuf,v153:mutbuf,v157:u64)
  v165:u64 = const() {"value":2852389862}
  v166:u64 = call(v152,v165) {"function":"f6"}
  v167:u64 = const() {"value":3531603972}
  v168:u64 = call(v152,v167) {"function":"f6"}
  v169:u64 = const() {"value":3531603973}
  v170:u64 = call(v152,v169) {"function":"f6"}
  v171:u64 = const() {"value":0}
  v172:u64 = call(v152,v171) {"function":"f22"}
  jump b53(v151,v152,v153,v157)
block b16(v158:readbuf,v159:mutbuf,v160:mutbuf,v161:u64,v162:u64,v163:u64,v164:u64)
  v173:u64 = const() {"value":54}
  v174:bool = compare.eq(v162,v173)
  branch v174 b17(v158,v159,v160,v164) b18(v158,v159,v160,v161,v162,v163,v164)
block b17(v175:readbuf,v176:mutbuf,v177:mutbuf,v181:u64)
  v189:u64 = const() {"value":2852258788}
  v190:u64 = call(v176,v189) {"function":"f6"}
  v191:u64 = const() {"value":2852193251}
  v192:u64 = call(v176,v191) {"function":"f6"}
  v193:u64 = const() {"value":3531603970}
  v194:u64 = call(v176,v193) {"function":"f6"}
  v195:u64 = call(v176) {"function":"f21"}
  jump b53(v175,v176,v177,v181)
block b18(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v186:u64,v187:u64,v188:u64)
  v196:u64 = const() {"value":44}
  v197:bool = compare.eq(v186,v196)
  branch v197 b19(v182,v183,v184,v188) b20(v182,v183,v184,v185,v186,v187,v188)
block b19(v198:readbuf,v199:mutbuf,v200:mutbuf,v204:u64)
  v212:u64 = call(v199) {"function":"f21"}
  jump b53(v198,v199,v200,v204)
block b20(v205:readbuf,v206:mutbuf,v207:mutbuf,v208:u64,v209:u64,v210:u64,v211:u64)
  v213:u64 = const() {"value":7}
  v214:bool = compare.eq(v209,v213)
  v215:u64 = const() {"value":8}
  v216:bool = compare.eq(v209,v215)
  v217:bool = bool.or(v214,v216)
  branch v217 b21(v205,v206,v207,v209,v211) b22(v205,v206,v207,v208,v209,v210,v211)
block b21(v218:readbuf,v219:mutbuf,v220:mutbuf,v222:u64,v224:u64)
  v232:u64 = const() {"value":3942711391}
  v233:u64 = call(v219,v232) {"function":"f6"}
  v234:u64 = const() {"value":3}
  v235:u64 = const() {"value":2}
  v236:u64 = call(v219,v234,v235) {"function":"f11"}
  v237:u64 = const() {"value":7}
  v238:bool = compare.eq(v222,v237)
  v239:u64 = const() {"value":945973248}
  v240:u64 = const() {"value":941778947}
  v241:u64 = select(v238,v239,v240)
  v242:u64 = call(v219,v241) {"function":"f6"}
  jump b53(v218,v219,v220,v224)
block b22(v225:readbuf,v226:mutbuf,v227:mutbuf,v228:u64,v229:u64,v230:u64,v231:u64)
  v243:u64 = const() {"value":49}
  v244:bool = compare.eq(v229,v243)
  v245:u64 = const() {"value":50}
  v246:bool = compare.eq(v229,v245)
  v247:bool = bool.or(v244,v246)
  branch v247 b23(v225,v226,v227,v229,v231) b24(v225,v226,v227,v228,v229,v230,v231)
block b23(v248:readbuf,v249:mutbuf,v250:mutbuf,v252:u64,v254:u64)
  v262:u64 = const() {"value":3942711391}
  v263:u64 = call(v249,v262) {"function":"f6"}
  v264:u64 = const() {"value":9}
  v265:u64 = const() {"value":2}
  v266:u64 = call(v249,v264,v265) {"function":"f11"}
  v267:u64 = const() {"value":3405905956}
  v268:u64 = call(v249,v267) {"function":"f6"}
  v269:u64 = const() {"value":4043317407}
  v270:u64 = call(v249,v269) {"function":"f6"}
  v271:u64 = call(v249,v265,v265) {"function":"f11"}
  v272:u64 = const() {"value":49}
  v273:bool = compare.eq(v252,v272)
  v274:u64 = const() {"value":4167198720}
  v275:u64 = const() {"value":4163004419}
  v276:u64 = select(v273,v274,v275)
  v277:u64 = call(v249,v276) {"function":"f6"}
  jump b53(v248,v249,v250,v254)
block b24(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64,v261:u64)
  v278:u64 = const() {"value":9}
  v279:bool = compare.eq(v259,v278)
  branch v279 b25(v255,v256,v257,v261) b26(v255,v256,v257,v258,v259,v260,v261)
block b25(v280:readbuf,v281:mutbuf,v282:mutbuf,v286:u64)
  v294:u64 = const() {"value":2852193248}
  v295:u64 = call(v281,v294) {"function":"f6"}
  jump b53(v280,v281,v282,v286)
block b26(v287:readbuf,v288:mutbuf,v289:mutbuf,v290:u64,v291:u64,v292:u64,v293:u64)
  v296:u64 = const() {"value":12}
  v297:bool = compare.eq(v291,v296)
  v298:u64 = const() {"value":13}
  v299:bool = compare.eq(v291,v298)
  v300:bool = bool.or(v297,v299)
  branch v300 b27(v287,v288,v289,v291,v293) b28(v287,v288,v289,v290,v291,v292,v293)
block b27(v301:readbuf,v302:mutbuf,v303:mutbuf,v305:u64,v307:u64)
  v315:u64 = const() {"value":13}
  v316:bool = compare.eq(v305,v315)
  v317:u64 = const() {"value":1}
  v318:u64 = const() {"value":0}
  v319:u64 = select(v316,v317,v318)
  v320:u64 = call(v302,v319) {"function":"f22"}
  jump b53(v301,v302,v303,v307)
block b28(v308:readbuf,v309:mutbuf,v310:mutbuf,v311:u64,v312:u64,v313:u64,v314:u64)
  v321:u64 = const() {"value":31}
  v322:bool = compare.eq(v312,v321)
  branch v322 b29(v308,v309,v310,v313,v314) b30(v308,v309,v310,v311,v312,v313,v314)
block b29(v323:readbuf,v324:mutbuf,v325:mutbuf,v328:u64,v329:u64)
  v337:u64 = call(v324,v328) {"function":"f48"}
  v338:u64 = call(v324,v325,v337) {"function":"f96"}
  v339:u64 = const() {"value":18446744073709551615}
  v340:bool = compare.eq(v338,v339)
  branch v340 b32(v323,v324,v325,v329,v340) b31(v323,v324,v325,v329,v338)
block b30(v330:readbuf,v331:mutbuf,v332:mutbuf,v333:u64,v334:u64,v335:u64,v336:u64)
  v380:u64 = const() {"value":2}
  v381:bool = compare.ne(v334,v380)
  v382:u64 = const() {"value":3}
  v383:bool = compare.ne(v334,v382)
  v384:bool = bool.and(v381,v383)
  v385:u64 = const() {"value":6}
  v386:bool = compare.ne(v334,v385)
  v387:bool = bool.and(v384,v386)
  branch v387 b35(v330,v331,v332,v333,v334,v335,v336) b53(v330,v331,v332,v336)
block b31(v341:readbuf,v342:mutbuf,v343:mutbuf,v347:u64,v348:u64)
  v359:u64 = const() {"value":2483027968}
  v360:u64 = call(v342,v359,v348) {"function":"f7"}
  v361:u64 = const() {"value":0}
  v362:bool = compare.eq(v360,v361)
  jump b32(v341,v342,v343,v347,v362)
block b32(v350:readbuf,v351:mutbuf,v352:mutbuf,v356:u64,v358:bool)
  branch v358 b33(v350,v351,v352) b53(v350,v351,v352,v356)
block b33(v363:readbuf,v364:mutbuf,v365:mutbuf)
  v379:u64 = const() {"value":0}
  ret(v379)
block b35(v388:readbuf,v389:mutbuf,v390:mutbuf,v391:u64,v392:u64,v393:u64,v394:u64)
  v402:u64 = call(v389,v394) {"function":"f47"}
  v403:u64 = const() {"value":1}
  v404:bool = compare.ne(v402,v403)
  branch v404 b38(v388,v389,v390,v394,v404) b37(v388,v389,v390,v391,v392,v393,v394)
block b37(v405:readbuf,v406:mutbuf,v407:mutbuf,v408:u64,v409:u64,v410:u64,v411:u64)
  v421:u64 = call(v406,v411) {"function":"f48"}
  v422:u64 = call(v406,v421) {"function":"f78"}
  v423:u64 = const() {"value":0}
  v424:u64 = call(v406,v407,v408,v423) {"function":"f90"}
  v425:u64 = call(v406,v424) {"function":"f78"}
  v426:u64 = call(v406,v409,v422,v425,v410) {"function":"f24"}
  v427:bool = compare.eq(v426,v423)
  jump b38(v405,v406,v407,v411,v427)
block b38(v413:readbuf,v414:mutbuf,v415:mutbuf,v419:u64,v420:bool)
  branch v420 b39(v413,v414,v415) b53(v413,v414,v415,v419)
block b39(v428:readbuf,v429:mutbuf,v430:mutbuf)
  v442:u64 = const() {"value":0}
  ret(v442)
block b53(v527:readbuf,v528:mutbuf,v529:mutbuf,v533:u64)
  v534:u64 = const() {"value":0}
  v535:u64 = call(v528,v533,v534) {"function":"f14"}
  ret(v535)
end
fn f26(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v2,v3) {"function":"f49"}
  v5:u64 = call(v0,v4) {"function":"f48"}
  jump b1(v0,v1,v5)
block b1(v6:mutbuf,v7:u64,v8:u64)
  v9:u64 = const() {"value":18446744073709551615}
  v10:bool = compare.ne(v8,v9)
  branch v10 b2(v6,v7,v8) b3(v6)
block b2(v11:mutbuf,v12:u64,v13:u64)
  v17:u64 = const() {"value":16}
  v18:u64 = call(v11,v12,v17) {"function":"f49"}
  v19:u64 = call(v11,v18,v13) {"function":"f44"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.ne(v19,v20)
  branch v21 b4(v11) b5(v11,v12,v13)
block b3(v14:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b4(v22:mutbuf)
  v28:u64 = const() {"value":1}
  ret(v28)
block b5(v25:mutbuf,v26:u64,v27:u64)
  v29:u64 = call(v25,v27) {"function":"f58"}
  jump b1(v25,v26,v29)
end
fn f27(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1900000}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":7}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = const() {"value":18446744073709551608}
  v8:u64 = bit.and(v6,v7)
  v9:u64 = const() {"value":0}
  v10:u64 = const() {"value":4}
  v11:u64 = call(v0,v9,v10) {"function":"f49"}
  v12:u64 = const() {"value":24}
  v13:u64 = call(v0,v11) {"function":"f47"}
  v14:u64 = const() {"value":1}
  v15:u64 = int.add.wrap(v13,v14)
  v16:u64 = int.mul.wrap(v12,v15)
  v17:u64 = int.add.wrap(v8,v16)
  v18:u64 = const() {"value":1048576}
  v19:usize = int.cast(v9) {"mode":"wrap"}
  v20:usize = int.cast(v18) {"mode":"wrap"}
  v21:u8 = int.cast(v9) {"mode":"wrap"}
  _ = buffer.fill_range(v1,v19,v20,v21)
  v22:u64 = const() {"value":64}
  jump b1(v0,v1,v4,v8,v11,v16,v17,v22)
block b1(v23:mutbuf,v24:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64)
  v31:bool = compare.lt(v30,v25)
  branch v31 b2(v23,v24,v25,v26,v27,v28,v29,v30) b3(v23,v24,v25,v26,v27,v28,v29)
block b2(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64)
  v48:u64 = const() {"value":2200000}
  v49:u64 = int.add.wrap(v48,v39)
  v50:usize = int.cast(v49) {"mode":"wrap"}
  v51:u64 = buffer.load.u64.le(v32,v50)
  v52:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v33,v52,v51)
  v53:u64 = const() {"value":8}
  v54:u64 = int.add.wrap(v39,v53)
  jump b1(v32,v33,v34,v35,v36,v37,v38,v54)
block b3(v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64)
  v55:u64 = const() {"value":1}
  v56:u64 = int.add.wrap(v46,v55)
  v57:u64 = const() {"value":0}
  jump b4(v40,v41,v42,v43,v44,v45,v46,v55,v56,v57,v55)
block b4(v58:mutbuf,v59:mutbuf,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v66:u64,v67:u64,v68:u64,v69:u64)
  v70:u64 = const() {"value":2}
  v71:bool = compare.lt(v68,v70)
  branch v71 b5(v58,v59,v60,v61,v62,v63,v64,v66,v67,v68,v69) b6(v58,v59,v60,v61,v63,v64,v67,v69)
block b5(v72:mutbuf,v73:mutbuf,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v96:u64 = call(v72,v76) {"function":"f48"}
  jump b7(v72,v73,v74,v75,v76,v77,v78,v80,v81,v82,v83,v96)
block b6(v84:mutbuf,v85:mutbuf,v86:u64,v87:u64,v89:u64,v90:u64,v93:u64,v95:u64)
  v281:u64 = call(v85,v93) {"function":"f31"}
  v282:u64 = const() {"value":33}
  v283:u64 = int.add.wrap(v93,v282)
  v284:u64 = const() {"value":7}
  v285:u64 = int.add.wrap(v283,v284)
  v286:u64 = const() {"value":18446744073709551608}
  v287:u64 = bit.and(v285,v286)
  v288:u64 = const() {"value":0}
  v289:u64 = const() {"value":282584257676671}
  v290:usize = int.cast(v288) {"mode":"wrap"}
  _ = buffer.store.u64.le(v85,v290,v289)
  v291:u64 = const() {"value":16}
  v292:u64 = const() {"value":4306960385}
  v293:usize = int.cast(v291) {"mode":"wrap"}
  _ = buffer.store.u64.le(v85,v293,v292)
  v294:u64 = const() {"value":40}
  v295:usize = int.cast(v294) {"mode":"wrap"}
  _ = buffer.store.u64.le(v85,v295,v287)
  v296:u64 = const() {"value":48}
  v297:u64 = const() {"value":64}
  v298:u64 = const() {"value":32}
  v299:u64 = int.shl.checked(v297,v298)
  v300:usize = int.cast(v296) {"mode":"wrap"}
  _ = buffer.store.u64.le(v85,v300,v299)
  v301:u64 = const() {"value":56}
  v302:u64 = const() {"value":1125921385873408}
  v303:usize = int.cast(v301) {"mode":"wrap"}
  _ = buffer.store.u64.le(v85,v303,v302)
  v304:u64 = int.add.wrap(v287,v297)
  v305:u64 = const() {"value":1}
  v306:u64 = const() {"value":6}
  v307:u64 = int.sub.wrap(v86,v297)
  v308:u64 = const() {"value":4}
  v309:u64 = call(v85,v304,v305,v305,v306,v297,v307,v308) {"function":"f28"}
  v310:u64 = const() {"value":128}
  v311:u64 = int.add.wrap(v287,v310)
  v312:u64 = const() {"value":2}
  v313:u64 = const() {"value":8}
  v314:u64 = call(v85,v311,v284,v312,v288,v87,v89,v313) {"function":"f28"}
  v315:u64 = const() {"value":168}
  v316:u64 = int.add.wrap(v287,v315)
  v317:u64 = const() {"value":3}
  v318:u64 = int.shl.checked(v95,v298)
  v319:u64 = bit.or(v317,v318)
  v320:usize = int.cast(v316) {"mode":"wrap"}
  _ = buffer.store.u64.le(v85,v320,v319)
  v321:u64 = const() {"value":184}
  v322:u64 = int.add.wrap(v287,v321)
  v323:u64 = const() {"value":24}
  v324:usize = int.cast(v322) {"mode":"wrap"}
  _ = buffer.store.u64.le(v85,v324,v323)
  v325:u64 = const() {"value":192}
  v326:u64 = int.add.wrap(v287,v325)
  v327:u64 = const() {"value":15}
  v328:u64 = int.sub.wrap(v93,v90)
  v329:u64 = call(v85,v326,v327,v317,v288,v90,v328,v305) {"function":"f28"}
  v330:u64 = const() {"value":256}
  v331:u64 = int.add.wrap(v287,v330)
  v332:u64 = const() {"value":23}
  v333:u64 = call(v85,v331,v332,v317,v288,v93,v282,v305) {"function":"f28"}
  v334:u64 = const() {"value":320}
  v335:u64 = int.add.wrap(v287,v334)
  ret(v335)
block b7(v97:mutbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v110:u64 = const() {"value":18446744073709551615}
  v111:bool = compare.ne(v109,v110)
  branch v111 b8(v97,v98,v99,v100,v101,v102,v103,v105,v106,v107,v108,v109) b9(v97,v98,v99,v100,v101,v102,v103,v105,v106,v107,v108)
block b8(v112:mutbuf,v113:mutbuf,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64)
  v138:u64 = call(v112,v124) {"function":"f26"}
  v139:bool = compare.eq(v138,v122)
  branch v139 b10(v112,v113,v114,v115,v116,v117,v118,v120,v121,v122,v123,v124) b15(v112,v113,v114,v115,v116,v117,v118,v120,v121,v122,v123,v124)
block b9(v125:mutbuf,v126:mutbuf,v127:u64,v128:u64,v129:u64,v130:u64,v131:u64,v133:u64,v134:u64,v135:u64,v136:u64)
  v276:u64 = const() {"value":0}
  v277:bool = compare.eq(v135,v276)
  v278:u64 = select(v277,v133,v136)
  v279:u64 = const() {"value":1}
  v280:u64 = int.add.wrap(v135,v279)
  jump b4(v125,v126,v127,v128,v129,v130,v131,v133,v134,v280,v278)
block b10(v140:mutbuf,v141:mutbuf,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v166:u64 = const() {"value":16}
  v167:u64 = call(v140,v152,v166) {"function":"f49"}
  v168:u64 = const() {"value":24}
  v169:u64 = int.mul.wrap(v168,v148)
  v170:u64 = int.add.wrap(v143,v169)
  v171:u64 = int.sub.wrap(v149,v146)
  v172:u64 = const() {"value":2}
  v173:u64 = int.mul.wrap(v150,v166)
  v174:u64 = int.add.wrap(v172,v173)
  v175:u64 = const() {"value":32}
  v176:u64 = int.shl.checked(v174,v175)
  v177:u64 = bit.or(v171,v176)
  v178:u64 = const() {"value":1}
  v179:u64 = const() {"value":48}
  v180:u64 = int.shl.checked(v178,v179)
  v181:u64 = bit.or(v177,v180)
  v182:usize = int.cast(v170) {"mode":"wrap"}
  _ = buffer.store.u64.le(v141,v182,v181)
  v183:u64 = const() {"value":8}
  v184:u64 = int.add.wrap(v170,v183)
  v185:u64 = call(v140,v152) {"function":"f1"}
  v186:u64 = const() {"value":64}
  v187:u64 = int.sub.wrap(v185,v186)
  v188:usize = int.cast(v184) {"mode":"wrap"}
  _ = buffer.store.u64.le(v141,v188,v187)
  v189:u64 = int.add.wrap(v170,v166)
  v190:u64 = call(v140,v152) {"function":"f3"}
  v191:usize = int.cast(v189) {"mode":"wrap"}
  _ = buffer.store.u64.le(v141,v191,v190)
  v192:u64 = const() {"value":0}
  jump b12(v140,v141,v142,v143,v144,v145,v146,v148,v149,v150,v151,v152,v167,v192)
block b12(v193:mutbuf,v194:mutbuf,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64,v208:u64)
  v209:u64 = call(v193,v206) {"function":"f47"}
  v210:bool = compare.lt(v208,v209)
  branch v210 b13(v193,v194,v195,v196,v197,v198,v199,v201,v202,v203,v204,v205,v206,v208) b14(v193,v194,v195,v196,v197,v198,v199,v201,v202,v203,v204,v205)
block b13(v211:mutbuf,v212:mutbuf,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v226:u64)
  v243:u64 = const() {"value":64}
  v244:u64 = const() {"value":56}
  v245:u64 = int.mul.wrap(v244,v224)
  v246:u64 = int.add.wrap(v243,v245)
  v247:u64 = const() {"value":24}
  v248:u64 = int.add.wrap(v246,v247)
  v249:u64 = call(v211,v248) {"function":"f72"}
  v250:u64 = int.add.wrap(v249,v226)
  v251:usize = int.cast(v250) {"mode":"wrap"}
  v252:u8 = buffer.load(v211,v251)
  v253:u64 = int.cast(v252) {"mode":"wrap"}
  v254:usize = int.cast(v220) {"mode":"wrap"}
  v255:u8 = int.cast(v253) {"mode":"wrap"}
  _ = buffer.store(v212,v254,v255)
  v256:u64 = const() {"value":1}
  v257:u64 = int.add.wrap(v220,v256)
  v258:u64 = int.add.wrap(v226,v256)
  jump b12(v211,v212,v213,v214,v215,v216,v217,v219,v257,v221,v222,v223,v224,v258)
block b14(v227:mutbuf,v228:mutbuf,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v235:u64,v236:u64,v237:u64,v238:u64,v239:u64)
  v259:u64 = const() {"value":1}
  v260:u64 = int.add.wrap(v236,v259)
  v261:u64 = int.add.wrap(v235,v259)
  jump b15(v227,v228,v229,v230,v231,v232,v233,v261,v260,v237,v238,v239)
block b15(v262:mutbuf,v263:mutbuf,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64)
  v275:u64 = call(v262,v274) {"function":"f58"}
  jump b7(v262,v263,v264,v265,v266,v267,v268,v270,v271,v272,v273,v275)
end
fn f28(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":32}
  v9:u64 = int.shl.checked(v3,v8)
  v10:u64 = bit.or(v2,v9)
  v11:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v11,v10)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v1,v12)
  v14:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v14,v4)
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v1,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v5)
  v18:u64 = int.add.wrap(v1,v8)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v19,v6)
  v20:u64 = const() {"value":48}
  v21:u64 = int.add.wrap(v1,v20)
  v22:usize = int.cast(v21) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v22,v7)
  v23:u64 = const() {"value":1}
  ret(v23)
end
fn f29(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":2470476801}
  v2:u64 = call(v0,v1) {"function":"f6"}
  v3:u64 = const() {"value":3942711327}
  v4:u64 = call(v0,v3) {"function":"f6"}
  v5:u64 = const() {"value":0}
  v6:u64 = const() {"value":4}
  v7:u64 = call(v0,v5,v6) {"function":"f11"}
  v8:u64 = const() {"value":1}
  ret(v8)
end
fn f30(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":500152823651}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f52"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":1}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":11}
  v14:u64 = const() {"value":8227644889797652322}
  v15:u64 = const() {"value":6578533}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v10,v11,v13,v14,v15,v16) {"function":"f52"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.eq(v17,v18)
  branch v19 b3(v10) b4(v10,v11)
block b3(v20:mutbuf)
  v24:u64 = const() {"value":2}
  ret(v24)
block b4(v22:mutbuf,v23:u64)
  v25:u64 = const() {"value":10}
  v26:u64 = const() {"value":7867356919608012642}
  v27:u64 = const() {"value":29813}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v22,v23,v25,v26,v27,v28) {"function":"f52"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b5(v22) b6(v22,v23)
block b5(v32:mutbuf)
  v36:u64 = const() {"value":3}
  ret(v36)
block b6(v34:mutbuf,v35:u64)
  v37:u64 = const() {"value":8}
  v38:u64 = const() {"value":7236832901325746028}
  v39:u64 = const() {"value":0}
  v40:u64 = call(v34,v35,v37,v38,v39,v39) {"function":"f52"}
  v41:u64 = const() {"value":1}
  v42:bool = compare.eq(v40,v41)
  branch v42 b7(v34) b8(v34,v35)
block b7(v43:mutbuf)
  v47:u64 = const() {"value":4}
  ret(v47)
block b8(v45:mutbuf,v46:u64)
  v48:u64 = const() {"value":10}
  v49:u64 = const() {"value":8242764286857738095}
  v50:u64 = const() {"value":28783}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v45,v46,v48,v49,v50,v51) {"function":"f52"}
  v53:u64 = const() {"value":1}
  v54:bool = compare.eq(v52,v53)
  branch v54 b9(v45) b10(v45,v46)
block b9(v55:mutbuf)
  v59:u64 = const() {"value":5}
  ret(v59)
block b10(v57:mutbuf,v58:u64)
  v60:u64 = const() {"value":10}
  v61:u64 = const() {"value":8029124779534350191}
  v62:u64 = const() {"value":25974}
  v63:u64 = const() {"value":0}
  v64:u64 = call(v57,v58,v60,v61,v62,v63) {"function":"f52"}
  v65:u64 = const() {"value":1}
  v66:bool = compare.eq(v64,v65)
  branch v66 b11(v57) b12(v57,v58)
block b11(v67:mutbuf)
  v71:u64 = const() {"value":6}
  ret(v71)
block b12(v69:mutbuf,v70:u64)
  v72:u64 = const() {"value":11}
  v73:u64 = const() {"value":7795293784860161378}
  v74:u64 = const() {"value":6578543}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v69,v70,v72,v73,v74,v75) {"function":"f52"}
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v76,v77)
  branch v78 b13(v69) b14(v69,v70)
block b13(v79:mutbuf)
  v83:u64 = const() {"value":7}
  ret(v83)
block b14(v81:mutbuf,v82:u64)
  v84:u64 = const() {"value":12}
  v85:u64 = const() {"value":8299696943125656930}
  v86:u64 = const() {"value":1701998452}
  v87:u64 = const() {"value":0}
  v88:u64 = call(v81,v82,v84,v85,v86,v87) {"function":"f52"}
  v89:u64 = const() {"value":1}
  v90:bool = compare.eq(v88,v89)
  branch v90 b15(v81) b16(v81,v82)
block b15(v91:mutbuf)
  v95:u64 = const() {"value":8}
  ret(v95)
block b16(v93:mutbuf,v94:u64)
  v96:u64 = const() {"value":10}
  v97:u64 = const() {"value":7795293784860161378}
  v98:u64 = const() {"value":28261}
  v99:u64 = const() {"value":0}
  v100:u64 = call(v93,v94,v96,v97,v98,v99) {"function":"f52"}
  v101:u64 = const() {"value":1}
  v102:bool = compare.eq(v100,v101)
  branch v102 b17(v93) b18(v93,v94)
block b17(v103:mutbuf)
  v107:u64 = const() {"value":9}
  ret(v107)
block b18(v105:mutbuf,v106:u64)
  v108:u64 = const() {"value":10}
  v109:u64 = const() {"value":7939408972936017250}
  v110:u64 = const() {"value":30565}
  v111:u64 = const() {"value":0}
  v112:u64 = call(v105,v106,v108,v109,v110,v111) {"function":"f52"}
  v113:u64 = const() {"value":1}
  v114:bool = compare.eq(v112,v113)
  branch v114 b19(v105) b20(v105,v106)
block b19(v115:mutbuf)
  v119:u64 = const() {"value":10}
  ret(v119)
block b20(v117:mutbuf,v118:u64)
  v120:u64 = const() {"value":14}
  v121:u64 = const() {"value":8371754537163584866}
  v122:u64 = const() {"value":131277527153010}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v117,v118,v120,v121,v122,v123) {"function":"f52"}
  v125:u64 = const() {"value":1}
  v126:bool = compare.eq(v124,v125)
  branch v126 b21(v117) b22(v117,v118)
block b21(v127:mutbuf)
  v131:u64 = const() {"value":11}
  ret(v131)
block b22(v129:mutbuf,v130:u64)
  v132:u64 = const() {"value":17}
  v133:u64 = const() {"value":7146775438518809954}
  v134:u64 = const() {"value":7453001577200709743}
  v135:u64 = const() {"value":101}
  v136:u64 = call(v129,v130,v132,v133,v134,v135) {"function":"f52"}
  v137:u64 = const() {"value":1}
  v138:bool = compare.eq(v136,v137)
  branch v138 b23(v129) b24(v129,v130)
block b23(v139:mutbuf)
  v143:u64 = const() {"value":12}
  ret(v143)
block b24(v141:mutbuf,v142:u64)
  v144:u64 = const() {"value":18}
  v145:u64 = const() {"value":7867351378898089314}
  v146:u64 = const() {"value":7526756838665451119}
  v147:u64 = const() {"value":28265}
  v148:u64 = call(v141,v142,v144,v145,v146,v147) {"function":"f52"}
  v149:u64 = const() {"value":1}
  v150:bool = compare.eq(v148,v149)
  branch v150 b25(v141) b26(v141,v142)
block b25(v151:mutbuf)
  v155:u64 = const() {"value":13}
  ret(v155)
block b26(v153:mutbuf,v154:u64)
  v156:u64 = const() {"value":12}
  v157:u64 = const() {"value":3342907191969738345}
  v158:u64 = const() {"value":1885434487}
  v159:u64 = const() {"value":0}
  v160:u64 = call(v153,v154,v156,v157,v158,v159) {"function":"f52"}
  v161:u64 = const() {"value":1}
  v162:bool = compare.eq(v160,v161)
  branch v162 b27(v153) b28(v153,v154)
block b27(v163:mutbuf)
  v167:u64 = const() {"value":14}
  ret(v167)
block b28(v165:mutbuf,v166:u64)
  v168:u64 = const() {"value":12}
  v169:u64 = const() {"value":3342363011023400553}
  v170:u64 = const() {"value":1885434487}
  v171:u64 = const() {"value":0}
  v172:u64 = call(v165,v166,v168,v169,v170,v171) {"function":"f52"}
  v173:u64 = const() {"value":1}
  v174:bool = compare.eq(v172,v173)
  branch v174 b29(v165) b30(v165,v166)
block b29(v175:mutbuf)
  v179:u64 = const() {"value":15}
  ret(v179)
block b30(v177:mutbuf,v178:u64)
  v180:u64 = const() {"value":12}
  v181:u64 = const() {"value":3345177735020703337}
  v182:u64 = const() {"value":1885434487}
  v183:u64 = const() {"value":0}
  v184:u64 = call(v177,v178,v180,v181,v182,v183) {"function":"f52"}
  v185:u64 = const() {"value":1}
  v186:bool = compare.eq(v184,v185)
  branch v186 b31(v177) b32(v177,v178)
block b31(v187:mutbuf)
  v191:u64 = const() {"value":16}
  ret(v191)
block b32(v189:mutbuf,v190:u64)
  v192:u64 = const() {"value":15}
  v193:u64 = const() {"value":3342907191969738345}
  v194:u64 = const() {"value":28259009574561891}
  v195:u64 = const() {"value":0}
  v196:u64 = call(v189,v190,v192,v193,v194,v195) {"function":"f52"}
  v197:u64 = const() {"value":1}
  v198:bool = compare.eq(v196,v197)
  branch v198 b33(v189) b34(v189,v190)
block b33(v199:mutbuf)
  v203:u64 = const() {"value":17}
  ret(v203)
block b34(v201:mutbuf,v202:u64)
  v204:u64 = const() {"value":15}
  v205:u64 = const() {"value":3342363011023400553}
  v206:u64 = const() {"value":28259009574561891}
  v207:u64 = const() {"value":0}
  v208:u64 = call(v201,v202,v204,v205,v206,v207) {"function":"f52"}
  v209:u64 = const() {"value":1}
  v210:bool = compare.eq(v208,v209)
  branch v210 b35(v201) b36(v201,v202)
block b35(v211:mutbuf)
  v215:u64 = const() {"value":18}
  ret(v215)
block b36(v213:mutbuf,v214:u64)
  v216:u64 = const() {"value":15}
  v217:u64 = const() {"value":3347979251993570921}
  v218:u64 = const() {"value":28259009574561891}
  v219:u64 = const() {"value":0}
  v220:u64 = call(v213,v214,v216,v217,v218,v219) {"function":"f52"}
  v221:u64 = const() {"value":1}
  v222:bool = compare.eq(v220,v221)
  branch v222 b37(v213) b38(v213,v214)
block b37(v223:mutbuf)
  v227:u64 = const() {"value":19}
  ret(v227)
block b38(v225:mutbuf,v226:u64)
  v228:u64 = const() {"value":8}
  v229:u64 = const() {"value":8391157609330404969}
  v230:u64 = const() {"value":0}
  v231:u64 = call(v225,v226,v228,v229,v230,v230) {"function":"f52"}
  v232:u64 = const() {"value":1}
  v233:bool = compare.eq(v231,v232)
  branch v233 b39(v225) b40(v225,v226)
block b39(v234:mutbuf)
  v238:u64 = const() {"value":20}
  ret(v238)
block b40(v236:mutbuf,v237:u64)
  v239:u64 = const() {"value":7}
  v240:u64 = const() {"value":32210709311154530}
  v241:u64 = const() {"value":0}
  v242:u64 = call(v236,v237,v239,v240,v241,v241) {"function":"f52"}
  v243:u64 = const() {"value":1}
  v244:bool = compare.eq(v242,v243)
  branch v244 b41(v236) b42(v236,v237)
block b41(v245:mutbuf)
  v249:u64 = const() {"value":21}
  ret(v249)
block b42(v247:mutbuf,v248:u64)
  v250:u64 = const() {"value":7}
  v251:u64 = const() {"value":28268861341329762}
  v252:u64 = const() {"value":0}
  v253:u64 = call(v247,v248,v250,v251,v252,v252) {"function":"f52"}
  v254:u64 = const() {"value":1}
  v255:bool = compare.eq(v253,v254)
  branch v255 b43(v247) b44(v247,v248)
block b43(v256:mutbuf)
  v260:u64 = const() {"value":22}
  ret(v260)
block b44(v258:mutbuf,v259:u64)
  v261:u64 = const() {"value":8}
  v262:u64 = const() {"value":7236828503246597986}
  v263:u64 = const() {"value":0}
  v264:u64 = call(v258,v259,v261,v262,v263,v263) {"function":"f52"}
  v265:u64 = const() {"value":1}
  v266:bool = compare.eq(v264,v265)
  branch v266 b45(v258) b46(v258,v259)
block b45(v267:mutbuf)
  v271:u64 = const() {"value":23}
  ret(v271)
block b46(v269:mutbuf,v270:u64)
  v272:u64 = const() {"value":10}
  v273:u64 = const() {"value":3343204061216075619}
  v274:u64 = const() {"value":29029}
  v275:u64 = const() {"value":0}
  v276:u64 = call(v269,v270,v272,v273,v274,v275) {"function":"f52"}
  v277:u64 = const() {"value":1}
  v278:bool = compare.eq(v276,v277)
  branch v278 b47(v269) b48(v269,v270)
block b47(v279:mutbuf)
  v283:u64 = const() {"value":24}
  ret(v283)
block b48(v281:mutbuf,v282:u64)
  v284:u64 = const() {"value":10}
  v285:u64 = const() {"value":3343204061216075619}
  v286:u64 = const() {"value":25966}
  v287:u64 = const() {"value":0}
  v288:u64 = call(v281,v282,v284,v285,v286,v287) {"function":"f52"}
  v289:u64 = const() {"value":1}
  v290:bool = compare.eq(v288,v289)
  branch v290 b49(v281) b50(v281,v282)
block b49(v291:mutbuf)
  v295:u64 = const() {"value":25}
  ret(v295)
block b50(v293:mutbuf,v294:u64)
  v296:u64 = const() {"value":10}
  v297:u64 = const() {"value":3343204061216075619}
  v298:u64 = const() {"value":29804}
  v299:u64 = const() {"value":0}
  v300:u64 = call(v293,v294,v296,v297,v298,v299) {"function":"f52"}
  v301:u64 = const() {"value":1}
  v302:bool = compare.eq(v300,v301)
  branch v302 b51(v293) b52(v293,v294)
block b51(v303:mutbuf)
  v307:u64 = const() {"value":26}
  ret(v307)
block b52(v305:mutbuf,v306:u64)
  v308:u64 = const() {"value":10}
  v309:u64 = const() {"value":3343204061216075619}
  v310:u64 = const() {"value":25964}
  v311:u64 = const() {"value":0}
  v312:u64 = call(v305,v306,v308,v309,v310,v311) {"function":"f52"}
  v313:u64 = const() {"value":1}
  v314:bool = compare.eq(v312,v313)
  branch v314 b53(v305) b54(v305,v306)
block b53(v315:mutbuf)
  v319:u64 = const() {"value":27}
  ret(v319)
block b54(v317:mutbuf,v318:u64)
  v320:u64 = const() {"value":10}
  v321:u64 = const() {"value":3343204061216075619}
  v322:u64 = const() {"value":29799}
  v323:u64 = const() {"value":0}
  v324:u64 = call(v317,v318,v320,v321,v322,v323) {"function":"f52"}
  v325:u64 = const() {"value":1}
  v326:bool = compare.eq(v324,v325)
  branch v326 b55(v317) b56(v317,v318)
block b55(v327:mutbuf)
  v331:u64 = const() {"value":28}
  ret(v331)
block b56(v329:mutbuf,v330:u64)
  v332:u64 = const() {"value":10}
  v333:u64 = const() {"value":3343204061216075619}
  v334:u64 = const() {"value":25959}
  v335:u64 = const() {"value":0}
  v336:u64 = call(v329,v330,v332,v333,v334,v335) {"function":"f52"}
  v337:u64 = const() {"value":1}
  v338:bool = compare.eq(v336,v337)
  branch v338 b57(v329) b58(v329,v330)
block b57(v339:mutbuf)
  v343:u64 = const() {"value":29}
  ret(v343)
block b58(v341:mutbuf,v342:u64)
  v344:u64 = const() {"value":6}
  v345:u64 = const() {"value":127970252186995}
  v346:u64 = const() {"value":0}
  v347:u64 = call(v341,v342,v344,v345,v346,v346) {"function":"f52"}
  v348:u64 = const() {"value":1}
  v349:bool = compare.eq(v347,v348)
  branch v349 b59(v341) b60(v341,v342)
block b59(v350:mutbuf)
  v354:u64 = const() {"value":30}
  ret(v354)
block b60(v352:mutbuf,v353:u64)
  v355:u64 = const() {"value":4}
  v356:u64 = const() {"value":1819042147}
  v357:u64 = const() {"value":0}
  v358:u64 = call(v352,v353,v355,v356,v357,v357) {"function":"f52"}
  v359:u64 = const() {"value":1}
  v360:bool = compare.eq(v358,v359)
  branch v360 b61(v352) b62(v352,v353)
block b61(v361:mutbuf)
  v365:u64 = const() {"value":31}
  ret(v365)
block b62(v363:mutbuf,v364:u64)
  v366:u64 = const() {"value":3}
  v367:u64 = const() {"value":7628146}
  v368:u64 = const() {"value":0}
  v369:u64 = call(v363,v364,v366,v367,v368,v368) {"function":"f52"}
  v370:u64 = const() {"value":1}
  v371:bool = compare.eq(v369,v370)
  branch v371 b63(v363) b64(v363,v364)
block b63(v372:mutbuf)
  v376:u64 = const() {"value":32}
  ret(v376)
block b64(v374:mutbuf,v375:u64)
  v377:u64 = const() {"value":4}
  v378:u64 = const() {"value":1886221674}
  v379:u64 = const() {"value":0}
  v380:u64 = call(v374,v375,v377,v378,v379,v379) {"function":"f52"}
  v381:u64 = const() {"value":1}
  v382:bool = compare.eq(v380,v381)
  branch v382 b65(v374) b66(v374,v375)
block b65(v383:mutbuf)
  v387:u64 = const() {"value":33}
  ret(v387)
block b66(v385:mutbuf,v386:u64)
  v388:u64 = const() {"value":6}
  v389:u64 = const() {"value":114776262931042}
  v390:u64 = const() {"value":0}
  v391:u64 = call(v385,v386,v388,v389,v390,v390) {"function":"f52"}
  v392:u64 = const() {"value":1}
  v393:bool = compare.eq(v391,v392)
  branch v393 b67(v385) b68(v385,v386)
block b67(v394:mutbuf)
  v398:u64 = const() {"value":34}
  ret(v398)
block b68(v396:mutbuf,v397:u64)
  v399:u64 = const() {"value":4}
  v400:u64 = const() {"value":1885434484}
  v401:u64 = const() {"value":0}
  v402:u64 = call(v396,v397,v399,v400,v401,v401) {"function":"f52"}
  v403:u64 = const() {"value":1}
  v404:bool = compare.eq(v402,v403)
  branch v404 b69(v396) b70(v396,v397)
block b69(v405:mutbuf)
  v409:u64 = const() {"value":35}
  ret(v409)
block b70(v407:mutbuf,v408:u64)
  v410:u64 = const() {"value":11}
  v411:u64 = const() {"value":7882757774531192931}
  v412:u64 = const() {"value":7959664}
  v413:u64 = const() {"value":0}
  v414:u64 = call(v407,v408,v410,v411,v412,v413) {"function":"f52"}
  v415:u64 = const() {"value":1}
  v416:bool = compare.eq(v414,v415)
  branch v416 b71(v407) b72(v407,v408)
block b71(v417:mutbuf)
  v421:u64 = const() {"value":36}
  ret(v421)
block b72(v419:mutbuf,v420:u64)
  v422:u64 = const() {"value":15}
  v423:u64 = const() {"value":3345177735020703337}
  v424:u64 = const() {"value":28259009574561891}
  v425:u64 = const() {"value":0}
  v426:u64 = call(v419,v420,v422,v423,v424,v425) {"function":"f52"}
  v427:u64 = const() {"value":1}
  v428:bool = compare.eq(v426,v427)
  branch v428 b73(v419) b74(v419,v420)
block b73(v429:mutbuf)
  v433:u64 = const() {"value":37}
  ret(v433)
block b74(v431:mutbuf,v432:u64)
  v434:u64 = const() {"value":15}
  v435:u64 = const() {"value":3346852316999609961}
  v436:u64 = const() {"value":28259009574561891}
  v437:u64 = const() {"value":0}
  v438:u64 = call(v431,v432,v434,v435,v436,v437) {"function":"f52"}
  v439:u64 = const() {"value":1}
  v440:bool = compare.eq(v438,v439)
  branch v440 b75(v431) b76(v431,v432)
block b75(v441:mutbuf)
  v445:u64 = const() {"value":38}
  ret(v445)
block b76(v443:mutbuf,v444:u64)
  v446:u64 = const() {"value":14}
  v447:u64 = const() {"value":8316229238665603171}
  v448:u64 = const() {"value":133541009384799}
  v449:u64 = const() {"value":0}
  v450:u64 = call(v443,v444,v446,v447,v448,v449) {"function":"f52"}
  v451:u64 = const() {"value":1}
  v452:bool = compare.eq(v450,v451)
  branch v452 b77(v443) b78(v443,v444)
block b77(v453:mutbuf)
  v457:u64 = const() {"value":39}
  ret(v457)
block b78(v455:mutbuf,v456:u64)
  v458:u64 = const() {"value":14}
  v459:u64 = const() {"value":8247267869371492451}
  v460:u64 = const() {"value":114845100826489}
  v461:u64 = const() {"value":0}
  v462:u64 = call(v455,v456,v458,v459,v460,v461) {"function":"f52"}
  v463:u64 = const() {"value":1}
  v464:bool = compare.eq(v462,v463)
  branch v464 b79(v455) b80(v455,v456)
block b79(v465:mutbuf)
  v469:u64 = const() {"value":40}
  ret(v469)
block b80(v467:mutbuf,v468:u64)
  v470:u64 = const() {"value":9}
  v471:u64 = const() {"value":8029969187350866019}
  v472:u64 = const() {"value":112}
  v473:u64 = const() {"value":0}
  v474:u64 = call(v467,v468,v470,v471,v472,v473) {"function":"f52"}
  v475:u64 = const() {"value":1}
  v476:bool = compare.eq(v474,v475)
  branch v476 b81(v467) b82(v467,v468)
block b81(v477:mutbuf)
  v481:u64 = const() {"value":41}
  ret(v481)
block b82(v479:mutbuf,v480:u64)
  v482:u64 = const() {"value":14}
  v483:u64 = const() {"value":7307141447157901411}
  v484:u64 = const() {"value":128047694963809}
  v485:u64 = const() {"value":0}
  v486:u64 = call(v479,v480,v482,v483,v484,v485) {"function":"f52"}
  v487:u64 = const() {"value":1}
  v488:bool = compare.eq(v486,v487)
  branch v488 b83(v479) b84(v479,v480)
block b83(v489:mutbuf)
  v493:u64 = const() {"value":42}
  ret(v493)
block b84(v491:mutbuf,v492:u64)
  v494:u64 = const() {"value":15}
  v495:u64 = const() {"value":7307141447157901411}
  v496:u64 = const() {"value":28254586009511009}
  v497:u64 = const() {"value":0}
  v498:u64 = call(v491,v492,v494,v495,v496,v497) {"function":"f52"}
  v499:u64 = const() {"value":1}
  v500:bool = compare.eq(v498,v499)
  branch v500 b85(v491) b86(v491,v492)
block b85(v501:mutbuf)
  v505:u64 = const() {"value":43}
  ret(v505)
block b86(v503:mutbuf,v504:u64)
  v506:u64 = const() {"value":17}
  v507:u64 = const() {"value":7362948220632593762}
  v508:u64 = const() {"value":7453001577199856745}
  v509:u64 = const() {"value":101}
  v510:u64 = call(v503,v504,v506,v507,v508,v509) {"function":"f52"}
  v511:u64 = const() {"value":1}
  v512:bool = compare.eq(v510,v511)
  branch v512 b87(v503) b88(v503,v504)
block b87(v513:mutbuf)
  v517:u64 = const() {"value":44}
  ret(v517)
block b88(v515:mutbuf,v516:u64)
  v518:u64 = const() {"value":6}
  v519:u64 = const() {"value":125821846317410}
  v520:u64 = const() {"value":0}
  v521:u64 = call(v515,v516,v518,v519,v520,v520) {"function":"f52"}
  v522:u64 = const() {"value":1}
  v523:bool = compare.eq(v521,v522)
  branch v523 b89(v515) b90(v515,v516)
block b89(v524:mutbuf)
  v528:u64 = const() {"value":45}
  ret(v528)
block b90(v526:mutbuf,v527:u64)
  v529:u64 = const() {"value":7}
  v530:u64 = const() {"value":32210392523435874}
  v531:u64 = const() {"value":0}
  v532:u64 = call(v526,v527,v529,v530,v531,v531) {"function":"f52"}
  v533:u64 = const() {"value":1}
  v534:bool = compare.eq(v532,v533)
  branch v534 b91(v526) b92(v526,v527)
block b91(v535:mutbuf)
  v539:u64 = const() {"value":46}
  ret(v539)
block b92(v537:mutbuf,v538:u64)
  v540:u64 = const() {"value":7}
  v541:u64 = const() {"value":32773616314902882}
  v542:u64 = const() {"value":0}
  v543:u64 = call(v537,v538,v540,v541,v542,v542) {"function":"f52"}
  v544:u64 = const() {"value":1}
  v545:bool = compare.eq(v543,v544)
  branch v545 b93(v537) b94(v537,v538)
block b93(v546:mutbuf)
  v550:u64 = const() {"value":47}
  ret(v550)
block b94(v548:mutbuf,v549:u64)
  v551:u64 = const() {"value":15}
  v552:u64 = const() {"value":3345163467139346025}
  v553:u64 = const() {"value":28259009574561891}
  v554:u64 = const() {"value":0}
  v555:u64 = call(v548,v549,v551,v552,v553,v554) {"function":"f52"}
  v556:u64 = const() {"value":1}
  v557:bool = compare.eq(v555,v556)
  branch v557 b95(v548) b96(v548,v549)
block b95(v558:mutbuf)
  v562:u64 = const() {"value":48}
  ret(v562)
block b96(v560:mutbuf,v561:u64)
  v563:u64 = const() {"value":18}
  v564:u64 = const() {"value":7795293784860161378}
  v565:u64 = const() {"value":3329345901451043183}
  v566:u64 = const() {"value":25964}
  v567:u64 = call(v560,v561,v563,v564,v565,v566) {"function":"f52"}
  v568:u64 = const() {"value":1}
  v569:bool = compare.eq(v567,v568)
  branch v569 b97(v560) b98(v560,v561)
block b97(v570:mutbuf)
  v574:u64 = const() {"value":49}
  ret(v574)
block b98(v572:mutbuf,v573:u64)
  v575:u64 = const() {"value":19}
  v576:u64 = const() {"value":8299696943125656930}
  v577:u64 = const() {"value":3762323380845571956}
  v578:u64 = const() {"value":6646830}
  v579:u64 = call(v572,v573,v575,v576,v577,v578) {"function":"f52"}
  v580:u64 = const() {"value":1}
  v581:bool = compare.eq(v579,v580)
  branch v581 b99(v572) b100(v572,v573)
block b99(v582:mutbuf)
  v586:u64 = const() {"value":50}
  ret(v586)
block b100(v584:mutbuf,v585:u64)
  v587:u64 = const() {"value":15}
  v588:u64 = const() {"value":3343752772246072937}
  v589:u64 = const() {"value":28259009574561891}
  v590:u64 = const() {"value":0}
  v591:u64 = call(v584,v585,v587,v588,v589,v590) {"function":"f52"}
  v592:u64 = const() {"value":1}
  v593:bool = compare.eq(v591,v592)
  branch v593 b101(v584) b102(v584,v585)
block b101(v594:mutbuf)
  v598:u64 = const() {"value":51}
  ret(v598)
block b102(v596:mutbuf,v597:u64)
  v599:u64 = const() {"value":15}
  v600:u64 = const() {"value":3345441639286206057}
  v601:u64 = const() {"value":28259009574561891}
  v602:u64 = const() {"value":0}
  v603:u64 = call(v596,v597,v599,v600,v601,v602) {"function":"f52"}
  v604:u64 = const() {"value":1}
  v605:bool = compare.eq(v603,v604)
  branch v605 b103(v596) b104(v596,v597)
block b103(v606:mutbuf)
  v610:u64 = const() {"value":52}
  ret(v610)
block b104(v608:mutbuf,v609:u64)
  v611:u64 = const() {"value":8}
  v612:u64 = const() {"value":8390045776481316706}
  v613:u64 = const() {"value":0}
  v614:u64 = call(v608,v609,v611,v612,v613,v613) {"function":"f52"}
  v615:u64 = const() {"value":1}
  v616:bool = compare.eq(v614,v615)
  branch v616 b105(v608) b106(v608,v609)
block b105(v617:mutbuf)
  v621:u64 = const() {"value":53}
  ret(v621)
block b106(v619:mutbuf,v620:u64)
  v622:u64 = const() {"value":11}
  v623:u64 = const() {"value":7362948220632593762}
  v624:u64 = const() {"value":7105641}
  v625:u64 = const() {"value":0}
  v626:u64 = call(v619,v620,v622,v623,v624,v625) {"function":"f52"}
  v627:u64 = const() {"value":1}
  v628:bool = compare.eq(v626,v627)
  branch v628 b107(v619) b108(v619,v620)
block b107(v629:mutbuf)
  v633:u64 = const() {"value":54}
  ret(v633)
block b108(v631:mutbuf,v632:u64)
  v634:u64 = const() {"value":11}
  v635:u64 = const() {"value":7146775438518809954}
  v636:u64 = const() {"value":7958639}
  v637:u64 = const() {"value":0}
  v638:u64 = call(v631,v632,v634,v635,v636,v637) {"function":"f52"}
  v639:u64 = const() {"value":1}
  v640:bool = compare.eq(v638,v639)
  v641:u64 = const() {"value":55}
  v642:u64 = select(v640,v641,v637)
  ret(v642)
end
fn f31(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":3314777386191695360}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":3314757496449366387}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":3314757496449692787}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7089075323386685555}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v2)
  ret(v2)
end
fn f32(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u32 = call(v0,v1,v2) {"function":"f33"}
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = call(v4) {"function":"f60"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.ne(v5,v6)
  branch v7 b1(v0,v1,v2,v5) b2(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf,v10:mutbuf,v11:u64)
  v16:u32 = int.cast(v11) {"mode":"wrap"}
  ret(v16)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf)
  v17:u64 = const() {"value":8}
  v18:u64 = call(v14,v17) {"function":"f72"}
  v19:u64 = const() {"value":32}
  v20:u64 = call(v13,v19) {"function":"f72"}
  v21:u64 = const() {"value":4096}
  v22:u64 = const() {"value":40}
  v23:u64 = int.mul.wrap(v21,v22)
  v24:u64 = int.add.wrap(v20,v23)
  v25:usize = buffer.len(v13)
  v26:u64 = int.cast(v25) {"mode":"wrap"}
  v27:u64 = const() {"value":120}
  v28:u64 = int.mul.wrap(v18,v27)
  v29:u64 = int.add.wrap(v24,v28)
  v30:bool = compare.lt(v26,v29)
  branch v30 b3(v12,v13,v14) b4(v12,v13,v14,v18,v24)
block b3(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v43:u64 = const() {"value":4294967293}
  v44:u32 = int.cast(v43) {"mode":"wrap"}
  ret(v44)
block b4(v37:readbuf,v38:mutbuf,v39:mutbuf,v41:u64,v42:u64)
  v45:u64 = const() {"value":0}
  v46:u64 = call(v38,v45,v45) {"function":"f73"}
  v47:u64 = const() {"value":24}
  v48:u64 = const() {"value":1}
  v49:u64 = call(v39,v45,v48) {"function":"f49"}
  v50:u64 = call(v39,v49) {"function":"f74"}
  v51:u64 = call(v38,v47,v50) {"function":"f73"}
  v52:u64 = const() {"value":40}
  v53:u64 = call(v38,v52,v42) {"function":"f73"}
  v54:u64 = const() {"value":48}
  v55:u64 = const() {"value":112}
  v56:u64 = int.mul.wrap(v41,v55)
  v57:u64 = int.add.wrap(v42,v56)
  v58:u64 = call(v38,v54,v57) {"function":"f73"}
  v59:u64 = call(v38,v55,v48) {"function":"f73"}
  jump b5(v37,v38,v39,v41,v42,v45)
block b5(v60:readbuf,v61:mutbuf,v62:mutbuf,v64:u64,v65:u64,v66:u64)
  v67:bool = compare.lt(v66,v64)
  branch v67 b6(v60,v61,v62,v64,v65,v66) b7(v60,v61,v62)
block b6(v68:readbuf,v69:mutbuf,v70:mutbuf,v72:u64,v73:u64,v74:u64)
  v82:u64 = const() {"value":112}
  v83:u64 = int.mul.wrap(v74,v82)
  v84:u64 = int.add.wrap(v73,v83)
  v85:u64 = const() {"value":0}
  v86:u64 = call(v69,v84,v85) {"function":"f73"}
  v87:u64 = const() {"value":8}
  v88:u64 = int.add.wrap(v84,v87)
  v89:u64 = call(v69,v88,v85) {"function":"f73"}
  v90:u64 = const() {"value":80}
  v91:u64 = int.add.wrap(v84,v90)
  v92:u64 = call(v69,v91,v85) {"function":"f73"}
  v93:u64 = const() {"value":96}
  v94:u64 = int.add.wrap(v84,v93)
  v95:u64 = call(v69,v94,v85) {"function":"f73"}
  v96:u64 = const() {"value":1}
  v97:u64 = int.add.wrap(v74,v96)
  jump b5(v68,v69,v70,v72,v73,v97)
block b7(v75:readbuf,v76:mutbuf,v77:mutbuf)
  v98:u64 = const() {"value":0}
  v99:u64 = const() {"value":4}
  v100:u64 = call(v77,v98,v99) {"function":"f49"}
  v101:u64 = call(v77,v100) {"function":"f48"}
  v102:u64 = const() {"value":1}
  jump b8(v75,v76,v77,v101,v102)
block b8(v103:readbuf,v104:mutbuf,v105:mutbuf,v110:u64,v111:u64)
  v112:u64 = const() {"value":18446744073709551615}
  v113:bool = compare.ne(v110,v112)
  branch v113 b9(v103,v104,v105,v110,v111) b10(v103,v104,v105)
block b9(v114:readbuf,v115:mutbuf,v116:mutbuf,v121:u64,v122:u64)
  v132:u64 = const() {"value":96}
  v133:u64 = const() {"value":32}
  v134:u64 = int.shl.checked(v122,v133)
  v135:u64 = call(v115,v132,v134) {"function":"f73"}
  v136:u64 = call(v114,v116,v115,v121) {"function":"f101"}
  v137:u64 = const() {"value":0}
  v138:u64 = call(v115,v137) {"function":"f72"}
  v139:bool = compare.ne(v138,v137)
  branch v139 b11(v114,v115,v116) b12(v114,v115,v116,v121,v122)
block b10(v123:readbuf,v124:mutbuf,v125:mutbuf)
  v164:u64 = const() {"value":0}
  v165:u32 = int.cast(v164) {"mode":"wrap"}
  ret(v165)
block b11(v140:readbuf,v141:mutbuf,v142:mutbuf)
  v158:u64 = const() {"value":0}
  v159:u64 = call(v141,v158) {"function":"f72"}
  v160:u32 = int.cast(v159) {"mode":"wrap"}
  ret(v160)
block b12(v149:readbuf,v150:mutbuf,v151:mutbuf,v156:u64,v157:u64)
  v161:u64 = call(v151,v156) {"function":"f58"}
  v162:u64 = const() {"value":1}
  v163:u64 = int.add.wrap(v157,v162)
  jump b8(v149,v150,v151,v161,v163)
end
fn f33(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":128}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967293}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":48}
  v28:u64 = const() {"value":262144}
  v29:u64 = call(v23,v27,v28) {"function":"f73"}
  v30:u64 = const() {"value":56}
  v31:u64 = const() {"value":64}
  v32:u64 = call(v23,v30,v31) {"function":"f73"}
  v33:u32 = call(v22,v24,v23) {"function":"f59"}
  v34:u64 = int.cast(v33) {"mode":"wrap"}
  v35:u64 = call(v34) {"function":"f60"}
  v36:u64 = const() {"value":4294967292}
  v37:bool = compare.ge(v35,v36)
  branch v37 b5(v22,v23,v24,v35) b6(v22,v23,v24)
block b5(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64)
  v46:u32 = int.cast(v41) {"mode":"wrap"}
  ret(v46)
block b6(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v47:u64 = const() {"value":2}
  jump b7(v42,v43,v44,v47)
block b7(v48:readbuf,v49:mutbuf,v50:mutbuf,v52:u64)
  v53:u64 = const() {"value":8}
  v54:u64 = call(v50,v53) {"function":"f72"}
  v55:u64 = const() {"value":3}
  v56:u64 = int.mul.wrap(v54,v55)
  v57:bool = compare.lt(v52,v56)
  branch v57 b8(v48,v49,v50,v52) b9(v48,v49,v50,v52)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v62:u64)
  v68:u64 = const() {"value":2}
  v69:u64 = int.mul.wrap(v62,v68)
  jump b7(v58,v59,v60,v69)
block b9(v63:readbuf,v64:mutbuf,v65:mutbuf,v67:u64)
  v70:u64 = const() {"value":128}
  v71:u64 = const() {"value":24}
  v72:u64 = int.mul.wrap(v67,v71)
  v73:u64 = int.add.wrap(v70,v72)
  v74:usize = buffer.len(v64)
  v75:u64 = int.cast(v74) {"mode":"wrap"}
  v76:u64 = const() {"value":4096}
  v77:u64 = const() {"value":40}
  v78:u64 = int.mul.wrap(v76,v77)
  v79:u64 = int.add.wrap(v73,v78)
  v80:bool = compare.lt(v75,v79)
  branch v80 b10(v63,v64,v65) b11(v63,v64,v65,v67,v73)
block b10(v81:readbuf,v82:mutbuf,v83:mutbuf)
  v93:u64 = const() {"value":4294967293}
  v94:u32 = int.cast(v93) {"mode":"wrap"}
  ret(v94)
block b11(v87:readbuf,v88:mutbuf,v89:mutbuf,v91:u64,v92:u64)
  v95:u64 = const() {"value":16}
  v96:u64 = call(v88,v95,v91) {"function":"f73"}
  v97:u64 = const() {"value":32}
  v98:u64 = call(v88,v97,v92) {"function":"f73"}
  v99:u64 = const() {"value":96}
  v100:u64 = const() {"value":0}
  v101:u64 = call(v88,v99,v100) {"function":"f73"}
  v102:u64 = const() {"value":128}
  jump b12(v87,v88,v89,v92,v102)
block b12(v103:readbuf,v104:mutbuf,v105:mutbuf,v108:u64,v109:u64)
  v110:bool = compare.lt(v109,v108)
  branch v110 b13(v103,v104,v105,v108,v109) b14(v103,v104,v105)
block b13(v111:readbuf,v112:mutbuf,v113:mutbuf,v116:u64,v117:u64)
  v125:u64 = const() {"value":0}
  v126:u64 = call(v112,v117,v125) {"function":"f73"}
  v127:u64 = const() {"value":24}
  v128:u64 = int.add.wrap(v117,v127)
  jump b12(v111,v112,v113,v116,v128)
block b14(v118:readbuf,v119:mutbuf,v120:mutbuf)
  v129:u64 = const() {"value":1}
  v130:u64 = const() {"value":2}
  v131:u64 = bit.or(v129,v130)
  v132:u64 = const() {"value":4}
  v133:u64 = bit.or(v131,v132)
  v134:u64 = const() {"value":0}
  v135:u64 = const() {"value":8}
  v136:u64 = call(v120,v134,v135) {"function":"f49"}
  v137:u64 = const() {"value":18446744073709551615}
  v138:bool = compare.ne(v136,v137)
  v139:u64 = bit.or(v133,v135)
  v140:u64 = select(v138,v139,v133)
  v141:u64 = call(v120,v134,v140) {"function":"f50"}
  v142:bool = compare.eq(v141,v134)
  branch v142 b15(v118,v119,v120) b16(v118,v119,v120,v136)
block b15(v143:readbuf,v144:mutbuf,v145:mutbuf)
  v161:u64 = const() {"value":4294967291}
  v162:u32 = int.cast(v161) {"mode":"wrap"}
  ret(v162)
block b16(v152:readbuf,v153:mutbuf,v154:mutbuf,v160:u64)
  v163:u64 = const() {"value":0}
  v164:u64 = const() {"value":1}
  v165:u64 = call(v154,v163,v164) {"function":"f49"}
  v166:u64 = call(v154,v165) {"function":"f74"}
  v167:bool = compare.eq(v166,v163)
  branch v167 b17(v152,v153,v154) b18(v152,v153,v154,v160,v166)
block b17(v168:readbuf,v169:mutbuf,v170:mutbuf)
  v188:u64 = const() {"value":4294967284}
  v189:u32 = int.cast(v188) {"mode":"wrap"}
  ret(v189)
block b18(v178:readbuf,v179:mutbuf,v180:mutbuf,v186:u64,v187:u64)
  v190:u64 = const() {"value":0}
  v191:u64 = const() {"value":2}
  v192:u64 = call(v180,v190,v191) {"function":"f49"}
  v193:u64 = call(v180,v192) {"function":"f43"}
  v194:bool = compare.eq(v193,v190)
  branch v194 b19(v178,v179,v180) b20(v178,v179,v180,v186,v187)
block b19(v195:readbuf,v196:mutbuf,v197:mutbuf)
  v215:u64 = const() {"value":4294967290}
  v216:u32 = int.cast(v215) {"mode":"wrap"}
  ret(v216)
block b20(v205:readbuf,v206:mutbuf,v207:mutbuf,v213:u64,v214:u64)
  v217:u64 = const() {"value":0}
  v218:u64 = const() {"value":4}
  v219:u64 = call(v207,v217,v218) {"function":"f49"}
  v220:u64 = call(v207,v219) {"function":"f46"}
  v221:u64 = const() {"value":5}
  v222:bool = compare.ne(v220,v221)
  branch v222 b22(v205,v206,v207,v213,v214,v219,v222) b21(v205,v206,v207,v213,v214,v219)
block b21(v223:readbuf,v224:mutbuf,v225:mutbuf,v231:u64,v232:u64,v233:u64)
  v247:u64 = call(v225,v233) {"function":"f47"}
  v248:u64 = const() {"value":0}
  v249:bool = compare.eq(v247,v248)
  jump b22(v223,v224,v225,v231,v232,v233,v249)
block b22(v235:readbuf,v236:mutbuf,v237:mutbuf,v243:u64,v244:u64,v245:u64,v246:bool)
  branch v246 b24(v235,v236,v237,v243,v244,v245,v246) b23(v235,v236,v237,v243,v244,v245)
block b23(v250:readbuf,v251:mutbuf,v252:mutbuf,v258:u64,v259:u64,v260:u64)
  v274:u64 = call(v252,v260) {"function":"f47"}
  v275:u64 = const() {"value":1024}
  v276:bool = compare.gt(v274,v275)
  jump b24(v250,v251,v252,v258,v259,v260,v276)
block b24(v262:readbuf,v263:mutbuf,v264:mutbuf,v270:u64,v271:u64,v272:u64,v273:bool)
  branch v273 b25(v262,v263,v264) b26(v262,v263,v264,v270,v271,v272)
block b25(v277:readbuf,v278:mutbuf,v279:mutbuf)
  v299:u64 = const() {"value":4294967291}
  v300:u32 = int.cast(v299) {"mode":"wrap"}
  ret(v300)
block b26(v288:readbuf,v289:mutbuf,v290:mutbuf,v296:u64,v297:u64,v298:u64)
  v301:u64 = const() {"value":7}
  v302:bool = compare.ge(v297,v301)
  v303:u64 = const() {"value":1}
  v304:u64 = const() {"value":0}
  v305:u64 = select(v302,v303,v304)
  v306:u64 = const() {"value":8}
  v307:bool = compare.ge(v297,v306)
  v308:u64 = const() {"value":2}
  v309:u64 = select(v307,v308,v304)
  v310:u64 = bit.or(v305,v309)
  v311:u64 = call(v290,v298) {"function":"f48"}
  jump b27(v288,v289,v290,v296,v310,v311,v303)
block b27(v312:readbuf,v313:mutbuf,v314:mutbuf,v320:u64,v323:u64,v324:u64,v325:u64)
  v326:u64 = const() {"value":18446744073709551615}
  v327:bool = compare.ne(v324,v326)
  branch v327 b28(v312,v313,v314,v320,v323,v324,v325) b29(v312,v313,v314,v320)
block b28(v328:readbuf,v329:mutbuf,v330:mutbuf,v336:u64,v339:u64,v340:u64,v341:u64)
  v356:u64 = const() {"value":96}
  v357:u64 = const() {"value":32}
  v358:u64 = int.shl.checked(v341,v357)
  v359:u64 = call(v329,v356,v358) {"function":"f73"}
  v360:u64 = call(v330,v329,v340,v339) {"function":"f34"}
  v361:u64 = const() {"value":0}
  v362:bool = compare.ne(v360,v361)
  branch v362 b30(v328,v329,v330,v360) b31(v328,v329,v330,v336,v339,v340,v341)
block b29(v342:readbuf,v343:mutbuf,v344:mutbuf,v350:u64)
  v438:u64 = const() {"value":18446744073709551615}
  v439:bool = compare.ne(v350,v438)
  branch v439 b34(v342,v343,v344,v350) b58(v342,v343,v344)
block b30(v363:readbuf,v364:mutbuf,v365:mutbuf,v377:u64)
  v393:u32 = int.cast(v377) {"mode":"wrap"}
  ret(v393)
block b31(v378:readbuf,v379:mutbuf,v380:mutbuf,v386:u64,v389:u64,v390:u64,v391:u64)
  v394:u64 = const() {"value":96}
  v395:u64 = const() {"value":0}
  v396:u64 = call(v379,v394,v395) {"function":"f73"}
  v397:u64 = const() {"value":16}
  v398:u64 = call(v380,v390,v397) {"function":"f49"}
  v399:u64 = const() {"value":1}
  v400:u64 = call(v380,v379,v398,v399,v399,v390) {"function":"f45"}
  v401:u64 = const() {"value":18446744073709551615}
  v402:bool = compare.ne(v400,v401)
  branch v402 b32(v378,v379,v380) b33(v378,v379,v380,v386,v389,v390,v391)
block b32(v403:readbuf,v404:mutbuf,v405:mutbuf)
  v433:u64 = const() {"value":4294967290}
  v434:u32 = int.cast(v433) {"mode":"wrap"}
  ret(v434)
block b33(v418:readbuf,v419:mutbuf,v420:mutbuf,v426:u64,v429:u64,v430:u64,v431:u64)
  v435:u64 = call(v420,v430) {"function":"f58"}
  v436:u64 = const() {"value":1}
  v437:u64 = int.add.wrap(v431,v436)
  jump b27(v418,v419,v420,v426,v429,v435,v437)
block b34(v440:readbuf,v441:mutbuf,v442:mutbuf,v448:u64)
  v468:u64 = call(v442,v448) {"function":"f38"}
  v469:u64 = const() {"value":0}
  v470:bool = compare.ne(v468,v469)
  branch v470 b36(v440,v441,v442,v468) b37(v440,v441,v442,v448)
block b36(v471:readbuf,v472:mutbuf,v473:mutbuf,v485:u64)
  v501:u32 = int.cast(v485) {"mode":"wrap"}
  ret(v501)
block b37(v486:readbuf,v487:mutbuf,v488:mutbuf,v494:u64)
  v502:u64 = call(v488,v494) {"function":"f48"}
  jump b38(v486,v487,v488,v494,v502)
block b38(v503:readbuf,v504:mutbuf,v505:mutbuf,v511:u64,v518:u64)
  v519:u64 = const() {"value":18446744073709551615}
  v520:bool = compare.ne(v518,v519)
  branch v520 b39(v503,v504,v505,v511,v518) b40(v503,v504,v505,v511)
block b39(v521:readbuf,v522:mutbuf,v523:mutbuf,v529:u64,v536:u64)
  v553:u64 = const() {"value":2}
  v554:u64 = const() {"value":1}
  v555:u64 = const() {"value":0}
  v556:u64 = call(v523,v522,v536,v553,v554,v555) {"function":"f45"}
  v557:u64 = const() {"value":18446744073709551615}
  v558:bool = compare.ne(v556,v557)
  branch v558 b41(v521,v522,v523) b42(v521,v522,v523,v529,v536)
block b40(v537:readbuf,v538:mutbuf,v539:mutbuf,v545:u64)
  v594:u64 = call(v539,v545) {"function":"f48"}
  jump b43(v537,v538,v539,v594)
block b41(v559:readbuf,v560:mutbuf,v561:mutbuf)
  v591:u64 = const() {"value":4294967290}
  v592:u32 = int.cast(v591) {"mode":"wrap"}
  ret(v592)
block b42(v575:readbuf,v576:mutbuf,v577:mutbuf,v583:u64,v590:u64)
  v593:u64 = call(v577,v590) {"function":"f58"}
  jump b38(v575,v576,v577,v583,v593)
block b43(v595:readbuf,v596:mutbuf,v597:mutbuf,v610:u64)
  v611:u64 = const() {"value":18446744073709551615}
  v612:bool = compare.ne(v610,v611)
  branch v612 b44(v595,v596,v597,v610) b58(v595,v596,v597)
block b44(v613:readbuf,v614:mutbuf,v615:mutbuf,v628:u64)
  v645:u64 = const() {"value":1}
  v646:u64 = const() {"value":0}
  v647:u64 = call(v615,v614,v628,v645,v646,v646) {"function":"f45"}
  v648:u64 = const() {"value":18446744073709551615}
  v649:bool = compare.eq(v647,v648)
  branch v649 b46(v613,v614,v615) b47(v613,v614,v615,v647,v628)
block b46(v650:readbuf,v651:mutbuf,v652:mutbuf)
  v682:u64 = const() {"value":4294967283}
  v683:u32 = int.cast(v682) {"mode":"wrap"}
  ret(v683)
block b47(v666:readbuf,v667:mutbuf,v668:mutbuf,v678:u64,v681:u64)
  v684:u64 = const() {"value":32}
  v685:u64 = call(v668,v678,v684) {"function":"f49"}
  v686:u64 = call(v668,v685) {"function":"f48"}
  jump b48(v666,v667,v668,v678,v681,v686)
block b48(v687:readbuf,v688:mutbuf,v689:mutbuf,v699:u64,v702:u64,v703:u64)
  v704:u64 = const() {"value":18446744073709551615}
  v705:bool = compare.ne(v703,v704)
  branch v705 b49(v687,v688,v689,v699,v702,v703) b50(v687,v688,v689,v699,v702)
block b49(v706:readbuf,v707:mutbuf,v708:mutbuf,v718:u64,v721:u64,v722:u64)
  v740:u64 = const() {"value":16777216}
  v741:u64 = call(v708,v722,v740) {"function":"f49"}
  v742:u64 = call(v708,v741) {"function":"f54"}
  v743:u64 = const() {"value":12}
  v744:bool = compare.gt(v742,v743)
  branch v744 b51(v706,v707,v708) b52(v706,v707,v708,v718,v721,v722)
block b50(v723:readbuf,v724:mutbuf,v725:mutbuf,v735:u64,v738:u64)
  v782:u64 = const() {"value":64}
  v783:u64 = call(v725,v735,v782) {"function":"f49"}
  v784:u64 = call(v725,v783) {"function":"f48"}
  jump b53(v723,v724,v725,v738,v784)
block b51(v745:readbuf,v746:mutbuf,v747:mutbuf)
  v779:u64 = const() {"value":4294967282}
  v780:u32 = int.cast(v779) {"mode":"wrap"}
  ret(v780)
block b52(v762:readbuf,v763:mutbuf,v764:mutbuf,v774:u64,v777:u64,v778:u64)
  v781:u64 = call(v764,v778) {"function":"f58"}
  jump b48(v762,v763,v764,v774,v777,v781)
block b53(v785:readbuf,v786:mutbuf,v787:mutbuf,v800:u64,v802:u64)
  v803:u64 = const() {"value":18446744073709551615}
  v804:bool = compare.ne(v802,v803)
  branch v804 b54(v785,v786,v787,v800,v802) b55(v785,v786,v787,v800)
block b54(v805:readbuf,v806:mutbuf,v807:mutbuf,v820:u64,v822:u64)
  v841:u64 = call(v807,v822) {"function":"f54"}
  v842:u64 = const() {"value":12}
  v843:bool = compare.gt(v841,v842)
  branch v843 b56(v805,v806,v807) b57(v805,v806,v807,v820,v822)
block b55(v823:readbuf,v824:mutbuf,v825:mutbuf,v838:u64)
  v883:u64 = call(v825,v838) {"function":"f58"}
  jump b43(v823,v824,v825,v883)
block b56(v844:readbuf,v845:mutbuf,v846:mutbuf)
  v880:u64 = const() {"value":4294967282}
  v881:u32 = int.cast(v880) {"mode":"wrap"}
  ret(v881)
block b57(v862:readbuf,v863:mutbuf,v864:mutbuf,v877:u64,v879:u64)
  v882:u64 = call(v864,v879) {"function":"f58"}
  jump b53(v862,v863,v864,v877,v882)
block b58(v884:readbuf,v885:mutbuf,v886:mutbuf)
  v898:u64 = const() {"value":0}
  v899:u32 = int.cast(v898) {"mode":"wrap"}
  ret(v899)
end
fn f34(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":32}
  v5:u64 = call(v1,v4) {"function":"f72"}
  v6:u64 = const() {"value":8}
  v7:u64 = const() {"value":4}
  v8:u64 = call(v1,v6,v7) {"function":"f73"}
  v9:u64 = const() {"value":24}
  v10:u64 = const() {"value":0}
  v11:u64 = call(v1,v9,v10) {"function":"f73"}
  v12:u64 = const() {"value":16}
  v13:u64 = bit.or(v12,v4)
  v14:u64 = const() {"value":64}
  v15:u64 = bit.or(v13,v14)
  v16:u64 = const() {"value":128}
  v17:u64 = bit.or(v15,v16)
  v18:u64 = const() {"value":256}
  v19:u64 = bit.or(v17,v18)
  v20:u64 = const() {"value":512}
  v21:u64 = bit.or(v19,v20)
  v22:u64 = const() {"value":1024}
  v23:u64 = call(v0,v2,v22) {"function":"f49"}
  v24:u64 = const() {"value":2}
  v25:u64 = bit.and(v3,v24)
  v26:bool = compare.ne(v25,v10)
  v27:u64 = const() {"value":18446744073709551615}
  v28:bool = compare.ne(v23,v27)
  v29:bool = bool.and(v26,v28)
  v30:u64 = bit.or(v21,v22)
  v31:u64 = select(v29,v30,v21)
  v32:u64 = call(v0,v2,v31) {"function":"f50"}
  v33:bool = compare.eq(v32,v10)
  branch v33 b1(v0,v1) b2(v0,v1,v2,v3,v5,v23)
block b1(v34:mutbuf,v35:mutbuf)
  v48:u64 = const() {"value":4294967291}
  ret(v48)
block b2(v41:mutbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v47:u64)
  v49:u64 = const() {"value":16}
  v50:u64 = call(v41,v43,v49) {"function":"f49"}
  v51:u64 = call(v41,v50) {"function":"f43"}
  v52:u64 = const() {"value":0}
  v53:bool = compare.eq(v51,v52)
  branch v53 b4(v41,v42,v43,v44,v45,v47,v53) b3(v41,v42,v43,v44,v45,v47,v50)
block b3(v54:mutbuf,v55:mutbuf,v56:u64,v57:u64,v58:u64,v60:u64,v61:u64)
  v72:u64 = call(v54,v61) {"function":"f57"}
  v73:u64 = const() {"value":0}
  v74:bool = compare.ne(v72,v73)
  jump b4(v54,v55,v56,v57,v58,v60,v74)
block b4(v63:mutbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v69:u64,v71:bool)
  branch v71 b5(v63,v64) b6(v63,v64,v65,v66,v67,v69)
block b5(v75:mutbuf,v76:mutbuf)
  v91:u64 = const() {"value":4294967290}
  ret(v91)
block b6(v83:mutbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64,v89:u64)
  v92:u64 = const() {"value":32}
  v93:u64 = call(v83,v85,v92) {"function":"f49"}
  v94:u64 = const() {"value":1}
  v95:u64 = call(v83,v84,v93,v94) {"function":"f36"}
  v96:u64 = const() {"value":0}
  v97:bool = compare.ne(v95,v96)
  branch v97 b7(v83,v84,v95) b8(v83,v84,v85,v86,v87,v89,v93)
block b7(v98:mutbuf,v99:mutbuf,v107:u64)
  ret(v107)
block b8(v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v114:u64,v116:u64)
  v118:u64 = const() {"value":64}
  v119:u64 = call(v108,v110,v118) {"function":"f49"}
  v120:u64 = call(v108,v119) {"function":"f46"}
  v121:u64 = const() {"value":5}
  v122:bool = compare.ne(v120,v121)
  branch v122 b9(v108,v109) b10(v108,v109,v110,v111,v112,v114,v116,v119)
block b9(v123:mutbuf,v124:mutbuf)
  v145:u64 = const() {"value":4294967289}
  ret(v145)
block b10(v134:mutbuf,v135:mutbuf,v136:u64,v137:u64,v138:u64,v140:u64,v142:u64,v144:u64)
  v146:u64 = call(v134,v144) {"function":"f48"}
  jump b11(v134,v135,v136,v137,v138,v140,v142,v144,v146)
block b11(v147:mutbuf,v148:mutbuf,v149:u64,v150:u64,v151:u64,v153:u64,v155:u64,v157:u64,v158:u64)
  v159:u64 = const() {"value":18446744073709551615}
  v160:bool = compare.ne(v158,v159)
  branch v160 b12(v147,v148,v149,v150,v151,v153,v155,v157,v158) b13(v147,v148,v149,v150,v151,v153,v155,v157)
block b12(v161:mutbuf,v162:mutbuf,v163:u64,v164:u64,v165:u64,v167:u64,v169:u64,v171:u64,v172:u64)
  v185:u64 = call(v161,v172) {"function":"f54"}
  v186:u64 = const() {"value":0}
  v187:bool = compare.eq(v185,v186)
  branch v187 b14(v161,v162) b15(v161,v162,v163,v164,v165,v167,v169,v171,v172,v185)
block b13(v173:mutbuf,v174:mutbuf,v175:u64,v176:u64,v177:u64,v179:u64,v181:u64,v183:u64)
  v294:u64 = const() {"value":2}
  v295:u64 = bit.and(v176,v294)
  v296:u64 = const() {"value":0}
  v297:bool = compare.ne(v295,v296)
  branch v297 b21(v173,v174,v175,v176,v177,v179,v181,v183) b49(v173,v174,v175,v176,v177,v181)
block b14(v188:mutbuf,v189:mutbuf)
  v214:u64 = const() {"value":4294967289}
  ret(v214)
block b15(v201:mutbuf,v202:mutbuf,v203:u64,v204:u64,v205:u64,v207:u64,v209:u64,v211:u64,v212:u64,v213:u64)
  v215:u64 = const() {"value":14}
  v216:bool = compare.eq(v213,v215)
  branch v216 b16(v201,v202,v203,v204,v205,v207,v209,v211,v212,v213) b18(v201,v202,v203,v204,v205,v207,v209,v211,v212,v213)
block b16(v217:mutbuf,v218:mutbuf,v219:u64,v220:u64,v221:u64,v223:u64,v225:u64,v227:u64,v228:u64,v229:u64)
  v243:u64 = const() {"value":24}
  v244:u64 = const() {"value":1}
  v245:u64 = call(v218,v243,v244) {"function":"f73"}
  jump b18(v217,v218,v219,v220,v221,v223,v225,v227,v228,v229)
block b18(v246:mutbuf,v247:mutbuf,v248:u64,v249:u64,v250:u64,v252:u64,v254:u64,v256:u64,v257:u64,v258:u64)
  v259:u64 = const() {"value":15}
  v260:bool = compare.ge(v258,v259)
  v261:u64 = const() {"value":2}
  v262:u64 = bit.and(v249,v261)
  v263:u64 = const() {"value":0}
  v264:bool = compare.eq(v262,v263)
  v265:bool = bool.and(v260,v264)
  branch v265 b19(v246,v247) b20(v246,v247,v248,v249,v250,v252,v254,v256,v257)
block b19(v266:mutbuf,v267:mutbuf)
  v292:u64 = const() {"value":4294967288}
  ret(v292)
block b20(v279:mutbuf,v280:mutbuf,v281:u64,v282:u64,v283:u64,v285:u64,v287:u64,v289:u64,v290:u64)
  v293:u64 = call(v279,v290) {"function":"f58"}
  jump b11(v279,v280,v281,v282,v283,v285,v287,v289,v293)
block b21(v298:mutbuf,v299:mutbuf,v300:u64,v301:u64,v302:u64,v304:u64,v306:u64,v308:u64)
  v322:u64 = const() {"value":18446744073709551615}
  v323:bool = compare.ne(v304,v322)
  branch v323 b23(v298,v299,v300,v301,v302,v304,v306,v308) b29(v298,v299,v300,v301,v302,v304,v306,v308)
block b23(v324:mutbuf,v325:mutbuf,v326:u64,v327:u64,v328:u64,v330:u64,v332:u64,v334:u64)
  v348:u64 = call(v324,v330) {"function":"f46"}
  v349:u64 = const() {"value":5}
  v350:bool = compare.ne(v348,v349)
  branch v350 b26(v324,v325,v326,v327,v328,v330,v332,v334,v350) b25(v324,v325,v326,v327,v328,v330,v332,v334)
block b25(v351:mutbuf,v352:mutbuf,v353:u64,v354:u64,v355:u64,v357:u64,v359:u64,v361:u64)
  v377:u64 = call(v351,v357) {"function":"f47"}
  v378:u64 = call(v351,v361) {"function":"f47"}
  v379:bool = compare.ne(v377,v378)
  jump b26(v351,v352,v353,v354,v355,v357,v359,v361,v379)
block b26(v364:mutbuf,v365:mutbuf,v366:u64,v367:u64,v368:u64,v370:u64,v372:u64,v374:u64,v376:bool)
  branch v376 b27(v364,v365) b29(v364,v365,v366,v367,v368,v370,v372,v374)
block b27(v380:mutbuf,v381:mutbuf)
  v404:u64 = const() {"value":4294967288}
  ret(v404)
block b29(v405:mutbuf,v406:mutbuf,v407:u64,v408:u64,v409:u64,v411:u64,v413:u64,v415:u64)
  v417:u64 = call(v405,v415) {"function":"f48"}
  v418:u64 = call(v405,v411) {"function":"f48"}
  jump b30(v405,v406,v407,v408,v409,v413,v417,v418)
block b30(v419:mutbuf,v420:mutbuf,v421:u64,v422:u64,v423:u64,v427:u64,v430:u64,v431:u64)
  v432:u64 = const() {"value":18446744073709551615}
  v433:bool = compare.ne(v430,v432)
  branch v433 b31(v419,v420,v421,v422,v423,v427,v430,v431) b49(v419,v420,v421,v422,v423,v427)
block b31(v434:mutbuf,v435:mutbuf,v436:u64,v437:u64,v438:u64,v442:u64,v445:u64,v446:u64)
  v460:u64 = call(v434,v445) {"function":"f54"}
  v461:u64 = const() {"value":15}
  v462:bool = compare.lt(v460,v461)
  branch v462 b33(v434,v435,v436,v437,v438,v442,v445,v446) b34(v434,v435,v436,v437,v438,v442,v445,v446,v460)
block b33(v463:mutbuf,v464:mutbuf,v465:u64,v466:u64,v467:u64,v471:u64,v474:u64,v475:u64)
  v491:u64 = const() {"value":18446744073709551615}
  v492:bool = compare.ne(v475,v491)
  branch v492 b35(v463,v464,v465,v466,v467,v471,v474,v475) b36(v463,v464,v465,v466,v467,v471,v474,v475,v492)
block b34(v477:mutbuf,v478:mutbuf,v479:u64,v480:u64,v481:u64,v485:u64,v488:u64,v489:u64,v490:u64)
  v555:u64 = call(v477,v489) {"function":"f46"}
  v556:u64 = const() {"value":4}
  v557:bool = compare.ne(v555,v556)
  branch v557 b39(v477,v478) b40(v477,v478,v479,v480,v481,v485,v488,v489,v490)
block b35(v493:mutbuf,v494:mutbuf,v495:u64,v496:u64,v497:u64,v501:u64,v504:u64,v505:u64)
  v523:u64 = call(v493,v505) {"function":"f46"}
  v524:u64 = const() {"value":0}
  v525:bool = compare.ne(v523,v524)
  jump b36(v493,v494,v495,v496,v497,v501,v504,v505,v525)
block b36(v508:mutbuf,v509:mutbuf,v510:u64,v511:u64,v512:u64,v516:u64,v519:u64,v520:u64,v522:bool)
  branch v522 b37(v508,v509) b45(v508,v509,v510,v511,v512,v516,v519,v520)
block b37(v526:mutbuf,v527:mutbuf)
  v554:u64 = const() {"value":4294967288}
  ret(v554)
block b39(v558:mutbuf,v559:mutbuf)
  v586:u64 = const() {"value":4294967288}
  ret(v586)
block b40(v572:mutbuf,v573:mutbuf,v574:u64,v575:u64,v576:u64,v580:u64,v583:u64,v584:u64,v585:u64)
  v587:u64 = const() {"value":1}
  v588:u64 = const() {"value":0}
  v589:u64 = call(v572,v573,v584,v587,v588,v588) {"function":"f45"}
  v590:u64 = const() {"value":15}
  v591:bool = compare.ne(v589,v590)
  v592:u64 = const() {"value":16}
  v593:bool = compare.ne(v589,v592)
  v594:bool = bool.and(v591,v593)
  branch v594 b41(v572,v573) b42(v572,v573,v574,v575,v576,v580,v583,v584,v585,v589)
block b41(v595:mutbuf,v596:mutbuf)
  v625:u64 = const() {"value":4294967288}
  ret(v625)
block b42(v610:mutbuf,v611:mutbuf,v612:u64,v613:u64,v614:u64,v618:u64,v621:u64,v622:u64,v623:u64,v624:u64)
  v626:u64 = const() {"value":16}
  v627:bool = compare.eq(v623,v626)
  v628:bool = compare.ne(v624,v626)
  v629:bool = bool.and(v627,v628)
  branch v629 b43(v610,v611) b45(v610,v611,v612,v613,v614,v618,v621,v622)
block b43(v630:mutbuf,v631:mutbuf)
  v660:u64 = const() {"value":4294967288}
  ret(v660)
block b45(v661:mutbuf,v662:mutbuf,v663:u64,v664:u64,v665:u64,v669:u64,v672:u64,v673:u64)
  v675:u64 = call(v661,v672) {"function":"f58"}
  v676:u64 = const() {"value":18446744073709551615}
  v677:bool = compare.ne(v673,v676)
  branch v677 b46(v661,v662,v663,v664,v665,v669,v675,v673) b30(v661,v662,v663,v664,v665,v669,v675,v673)
block b46(v678:mutbuf,v679:mutbuf,v680:u64,v681:u64,v682:u64,v686:u64,v689:u64,v690:u64)
  v706:u64 = call(v678,v690) {"function":"f58"}
  jump b30(v678,v679,v680,v681,v682,v686,v689,v706)
block b49(v721:mutbuf,v722:mutbuf,v723:u64,v724:u64,v725:u64,v729:u64)
  v733:u64 = const() {"value":128}
  v734:u64 = call(v721,v723,v733) {"function":"f49"}
  v735:u64 = call(v721,v734) {"function":"f46"}
  v736:u64 = const() {"value":5}
  v737:bool = compare.ne(v735,v736)
  branch v737 b50(v721,v722) b51(v721,v722,v723,v724,v725,v729,v734)
block b50(v738:mutbuf,v739:mutbuf)
  v764:u64 = const() {"value":4294967287}
  ret(v764)
block b51(v751:mutbuf,v752:mutbuf,v753:u64,v754:u64,v755:u64,v759:u64,v763:u64)
  v765:u64 = call(v751,v763) {"function":"f48"}
  v766:u64 = const() {"value":0}
  jump b52(v751,v752,v753,v754,v755,v759,v765,v766)
block b52(v767:mutbuf,v768:mutbuf,v769:u64,v770:u64,v771:u64,v775:u64,v778:u64,v780:u64)
  v781:u64 = const() {"value":18446744073709551615}
  v782:bool = compare.ne(v778,v781)
  branch v782 b53(v767,v768,v769,v770,v771,v775,v778,v780) b54(v767,v768,v769,v770,v771,v775)
block b53(v783:mutbuf,v784:mutbuf,v785:u64,v786:u64,v787:u64,v791:u64,v794:u64,v796:u64)
  v811:u64 = call(v783,v794) {"function":"f55"}
  v812:u64 = const() {"value":0}
  v813:bool = compare.eq(v811,v812)
  v814:u64 = bit.and(v796,v811)
  v815:bool = compare.ne(v814,v812)
  v816:bool = bool.or(v813,v815)
  branch v816 b55(v783,v784) b56(v783,v784,v785,v786,v787,v791,v794,v796,v811)
block b54(v797:mutbuf,v798:mutbuf,v799:u64,v800:u64,v801:u64,v805:u64)
  v850:u64 = const() {"value":256}
  v851:u64 = call(v797,v799,v850) {"function":"f49"}
  v852:u64 = call(v797,v851) {"function":"f43"}
  v853:u64 = const() {"value":0}
  v854:bool = compare.eq(v852,v853)
  branch v854 b57(v797,v798) b58(v797,v798,v799,v800,v801,v805,v851)
block b55(v817:mutbuf,v818:mutbuf)
  v847:u64 = const() {"value":4294967287}
  ret(v847)
block b56(v832:mutbuf,v833:mutbuf,v834:u64,v835:u64,v836:u64,v840:u64,v843:u64,v845:u64,v846:u64)
  v848:u64 = bit.or(v845,v846)
  v849:u64 = call(v832,v843) {"function":"f58"}
  jump b52(v832,v833,v834,v835,v836,v840,v849,v848)
block b57(v855:mutbuf,v856:mutbuf)
  v885:u64 = const() {"value":4294967290}
  ret(v885)
block b58(v870:mutbuf,v871:mutbuf,v872:u64,v873:u64,v874:u64,v878:u64,v884:u64)
  v886:u64 = const() {"value":512}
  v887:u64 = call(v870,v872,v886) {"function":"f49"}
  v888:u64 = call(v870,v887) {"function":"f46"}
  v889:u64 = const() {"value":5}
  v890:bool = compare.ne(v888,v889)
  branch v890 b60(v870,v871,v873,v874,v878,v884,v887,v890) b59(v870,v871,v873,v874,v878,v884,v887)
block b59(v891:mutbuf,v892:mutbuf,v894:u64,v895:u64,v899:u64,v905:u64,v906:u64)
  v925:u64 = call(v891,v906) {"function":"f47"}
  v926:u64 = const() {"value":0}
  v927:bool = compare.eq(v925,v926)
  jump b60(v891,v892,v894,v895,v899,v905,v906,v927)
block b60(v908:mutbuf,v909:mutbuf,v911:u64,v912:u64,v916:u64,v922:u64,v923:u64,v924:bool)
  branch v924 b62(v908,v909,v911,v912,v916,v922,v923,v924) b61(v908,v909,v911,v912,v916,v922,v923)
block b61(v928:mutbuf,v929:mutbuf,v931:u64,v932:u64,v936:u64,v942:u64,v943:u64)
  v962:u64 = call(v928,v943) {"function":"f47"}
  v963:u64 = const() {"value":4096}
  v964:bool = compare.gt(v962,v963)
  jump b62(v928,v929,v931,v932,v936,v942,v943,v964)
block b62(v945:mutbuf,v946:mutbuf,v948:u64,v949:u64,v953:u64,v959:u64,v960:u64,v961:bool)
  branch v961 b63(v945,v946) b64(v945,v946,v948,v949,v953,v959,v960)
block b63(v965:mutbuf,v966:mutbuf)
  v997:u64 = const() {"value":4294967286}
  ret(v997)
block b64(v981:mutbuf,v982:mutbuf,v984:u64,v985:u64,v989:u64,v995:u64,v996:u64)
  v998:u64 = call(v981,v996) {"function":"f48"}
  v999:u64 = const() {"value":0}
  jump b65(v981,v982,v984,v985,v989,v995,v996,v998,v999)
block b65(v1000:mutbuf,v1001:mutbuf,v1003:u64,v1004:u64,v1008:u64,v1014:u64,v1015:u64,v1016:u64,v1017:u64)
  v1018:u64 = const() {"value":18446744073709551615}
  v1019:bool = compare.ne(v1016,v1018)
  branch v1019 b66(v1000,v1001,v1003,v1004,v1008,v1014,v1015,v1016,v1017) b67(v1000,v1001,v1003,v1004,v1008,v1014,v1015)
block b66(v1020:mutbuf,v1021:mutbuf,v1023:u64,v1024:u64,v1028:u64,v1034:u64,v1035:u64,v1036:u64,v1037:u64)
  v1056:u64 = const() {"value":2048}
  v1057:u64 = const() {"value":32}
  v1058:u64 = bit.or(v1056,v1057)
  v1059:u64 = const() {"value":4096}
  v1060:u64 = bit.or(v1058,v1059)
  v1061:u64 = const() {"value":8192}
  v1062:u64 = bit.or(v1060,v1061)
  v1063:u64 = call(v1020,v1036,v1062) {"function":"f50"}
  v1064:u64 = const() {"value":0}
  v1065:bool = compare.eq(v1063,v1064)
  branch v1065 b68(v1020,v1021) b69(v1020,v1021,v1023,v1024,v1028,v1034,v1035,v1036,v1037)
block b67(v1038:mutbuf,v1039:mutbuf,v1041:u64,v1042:u64,v1046:u64,v1052:u64,v1053:u64)
  v1786:u64 = const() {"value":2}
  v1787:u64 = const() {"value":0}
  v1788:u64 = call(v1038,v1039,v1052,v1786,v1787,v1787) {"function":"f45"}
  v1789:u64 = const() {"value":18446744073709551615}
  v1790:bool = compare.eq(v1788,v1789)
  branch v1790 b100(v1038,v1039) b101(v1038,v1039,v1041,v1042,v1046,v1053,v1788)
block b68(v1066:mutbuf,v1067:mutbuf)
  v1102:u64 = const() {"value":4294967291}
  ret(v1102)
block b69(v1084:mutbuf,v1085:mutbuf,v1087:u64,v1088:u64,v1092:u64,v1098:u64,v1099:u64,v1100:u64,v1101:u64)
  v1103:u64 = const() {"value":2048}
  v1104:u64 = call(v1084,v1100,v1103) {"function":"f49"}
  v1105:u64 = call(v1084,v1104) {"function":"f43"}
  v1106:u64 = const() {"value":0}
  v1107:bool = compare.eq(v1105,v1106)
  branch v1107 b70(v1084,v1085) b71(v1084,v1085,v1087,v1088,v1104,v1092,v1098,v1099,v1100,v1101)
block b70(v1108:mutbuf,v1109:mutbuf)
  v1144:u64 = const() {"value":4294967290}
  ret(v1144)
block b71(v1126:mutbuf,v1127:mutbuf,v1129:u64,v1130:u64,v1133:u64,v1134:u64,v1140:u64,v1141:u64,v1142:u64,v1143:u64)
  v1145:u64 = const() {"value":2}
  v1146:u64 = const() {"value":1}
  v1147:u64 = call(v1126,v1127,v1133,v1145,v1146,v1143) {"function":"f45"}
  v1148:u64 = const() {"value":18446744073709551615}
  v1149:bool = compare.ne(v1147,v1148)
  branch v1149 b72(v1126,v1127) b73(v1126,v1127,v1129,v1130,v1134,v1140,v1141,v1142,v1143)
block b72(v1150:mutbuf,v1151:mutbuf)
  v1186:u64 = const() {"value":4294967286}
  ret(v1186)
block b73(v1168:mutbuf,v1169:mutbuf,v1171:u64,v1172:u64,v1176:u64,v1182:u64,v1183:u64,v1184:u64,v1185:u64)
  v1187:u64 = const() {"value":32}
  v1188:u64 = int.mul.wrap(v1185,v1187)
  v1189:u64 = int.add.wrap(v1172,v1188)
  v1190:u64 = call(v1169,v1189,v1184) {"function":"f73"}
  v1191:u64 = const() {"value":8}
  v1192:u64 = int.add.wrap(v1189,v1191)
  v1193:u64 = const() {"value":18446744073709551615}
  v1194:u64 = call(v1169,v1192,v1193) {"function":"f73"}
  v1195:u64 = const() {"value":16}
  v1196:u64 = int.add.wrap(v1189,v1195)
  v1197:u64 = call(v1169,v1196,v1193) {"function":"f73"}
  v1198:u64 = const() {"value":24}
  v1199:u64 = int.add.wrap(v1189,v1198)
  v1200:u64 = const() {"value":0}
  v1201:u64 = call(v1169,v1199,v1200) {"function":"f73"}
  v1202:u64 = call(v1168,v1184,v1187) {"function":"f49"}
  v1203:u64 = call(v1169) {"function":"f35"}
  v1204:u64 = call(v1168,v1169,v1202,v1203) {"function":"f36"}
  v1205:bool = compare.ne(v1204,v1200)
  branch v1205 b74(v1168,v1169,v1204) b75(v1168,v1169,v1171,v1172,v1176,v1182,v1183,v1184,v1185)
block b74(v1206:mutbuf,v1207:mutbuf,v1215:u64)
  ret(v1215)
block b75(v1224:mutbuf,v1225:mutbuf,v1227:u64,v1228:u64,v1232:u64,v1238:u64,v1239:u64,v1240:u64,v1241:u64)
  v1242:u64 = const() {"value":4096}
  v1243:u64 = call(v1224,v1240,v1242) {"function":"f49"}
  v1244:u64 = call(v1224,v1243) {"function":"f46"}
  v1245:u64 = const() {"value":5}
  v1246:bool = compare.ne(v1244,v1245)
  branch v1246 b76(v1224,v1225) b77(v1224,v1225,v1227,v1228,v1232,v1238,v1239,v1240,v1241,v1243)
block b76(v1247:mutbuf,v1248:mutbuf)
  v1285:u64 = const() {"value":4294967291}
  ret(v1285)
block b77(v1266:mutbuf,v1267:mutbuf,v1269:u64,v1270:u64,v1274:u64,v1280:u64,v1281:u64,v1282:u64,v1283:u64,v1284:u64)
  v1286:u64 = call(v1266,v1284) {"function":"f48"}
  jump b78(v1266,v1267,v1269,v1270,v1274,v1280,v1281,v1282,v1283,v1284,v1286)
block b78(v1287:mutbuf,v1288:mutbuf,v1290:u64,v1291:u64,v1295:u64,v1301:u64,v1302:u64,v1303:u64,v1304:u64,v1305:u64,v1306:u64)
  v1307:u64 = const() {"value":18446744073709551615}
  v1308:bool = compare.ne(v1306,v1307)
  branch v1308 b79(v1287,v1288,v1290,v1291,v1295,v1301,v1302,v1303,v1304,v1305,v1306) b80(v1287,v1288,v1290,v1291,v1295,v1301,v1302,v1303,v1304,v1305)
block b79(v1309:mutbuf,v1310:mutbuf,v1312:u64,v1313:u64,v1317:u64,v1323:u64,v1324:u64,v1325:u64,v1326:u64,v1327:u64,v1328:u64)
  v1349:u64 = const() {"value":16384}
  v1350:u64 = const() {"value":32768}
  v1351:u64 = bit.or(v1349,v1350)
  v1352:u64 = const() {"value":65536}
  v1353:u64 = bit.or(v1351,v1352)
  v1354:u64 = const() {"value":131072}
  v1355:u64 = bit.or(v1353,v1354)
  v1356:u64 = call(v1309,v1328,v1355) {"function":"f50"}
  v1357:u64 = const() {"value":0}
  v1358:bool = compare.eq(v1356,v1357)
  branch v1358 b81(v1309,v1310) b82(v1309,v1310,v1312,v1313,v1317,v1323,v1324,v1325,v1326,v1327,v1328)
block b80(v1329:mutbuf,v1330:mutbuf,v1332:u64,v1333:u64,v1337:u64,v1343:u64,v1344:u64,v1345:u64,v1346:u64,v1347:u64)
  v1584:u64 = const() {"value":32}
  v1585:u64 = call(v1329,v1345,v1584) {"function":"f49"}
  v1586:u64 = call(v1329,v1330,v1585) {"function":"f37"}
  v1587:u64 = const() {"value":0}
  v1588:bool = compare.ne(v1586,v1587)
  branch v1588 b91(v1329,v1330,v1586) b92(v1329,v1330,v1332,v1333,v1337,v1343,v1344,v1345,v1346,v1347)
block b81(v1359:mutbuf,v1360:mutbuf)
  v1399:u64 = const() {"value":4294967291}
  ret(v1399)
block b82(v1379:mutbuf,v1380:mutbuf,v1382:u64,v1383:u64,v1387:u64,v1393:u64,v1394:u64,v1395:u64,v1396:u64,v1397:u64,v1398:u64)
  v1400:u64 = const() {"value":16384}
  v1401:u64 = call(v1379,v1398,v1400) {"function":"f49"}
  v1402:u64 = call(v1379,v1401) {"function":"f46"}
  v1403:u64 = const() {"value":4}
  v1404:bool = compare.ne(v1402,v1403)
  branch v1404 b83(v1379,v1380) b84(v1379,v1380,v1382,v1383,v1387,v1393,v1394,v1395,v1396,v1397,v1398)
block b83(v1405:mutbuf,v1406:mutbuf)
  v1445:u64 = const() {"value":4294967291}
  ret(v1445)
block b84(v1425:mutbuf,v1426:mutbuf,v1428:u64,v1429:u64,v1433:u64,v1439:u64,v1440:u64,v1441:u64,v1442:u64,v1443:u64,v1444:u64)
  v1446:u64 = const() {"value":32768}
  v1447:u64 = call(v1425,v1444,v1446) {"function":"f49"}
  v1448:u64 = call(v1425,v1447) {"function":"f38"}
  v1449:u64 = const() {"value":0}
  v1450:bool = compare.ne(v1448,v1449)
  branch v1450 b85(v1425,v1426,v1448) b86(v1425,v1426,v1428,v1429,v1433,v1439,v1440,v1441,v1442,v1443,v1444)
block b85(v1451:mutbuf,v1452:mutbuf,v1460:u64)
  ret(v1460)
block b86(v1471:mutbuf,v1472:mutbuf,v1474:u64,v1475:u64,v1479:u64,v1485:u64,v1486:u64,v1487:u64,v1488:u64,v1489:u64,v1490:u64)
  v1491:u64 = const() {"value":65536}
  v1492:u64 = call(v1471,v1490,v1491) {"function":"f49"}
  v1493:u64 = call(v1472) {"function":"f35"}
  v1494:u64 = call(v1471,v1472,v1492,v1493) {"function":"f36"}
  v1495:u64 = const() {"value":0}
  v1496:bool = compare.ne(v1494,v1495)
  branch v1496 b87(v1471,v1472,v1494) b88(v1471,v1472,v1474,v1475,v1479,v1485,v1486,v1487,v1488,v1489,v1490)
block b87(v1497:mutbuf,v1498:mutbuf,v1506:u64)
  ret(v1506)
block b88(v1517:mutbuf,v1518:mutbuf,v1520:u64,v1521:u64,v1525:u64,v1531:u64,v1532:u64,v1533:u64,v1534:u64,v1535:u64,v1536:u64)
  v1537:u64 = const() {"value":131072}
  v1538:u64 = call(v1517,v1536,v1537) {"function":"f49"}
  v1539:u64 = call(v1517,v1538) {"function":"f46"}
  v1540:u64 = const() {"value":6}
  v1541:bool = compare.ne(v1539,v1540)
  branch v1541 b89(v1517,v1518) b90(v1517,v1518,v1520,v1521,v1525,v1531,v1532,v1533,v1534,v1535,v1536)
block b89(v1542:mutbuf,v1543:mutbuf)
  v1582:u64 = const() {"value":4294967291}
  ret(v1582)
block b90(v1562:mutbuf,v1563:mutbuf,v1565:u64,v1566:u64,v1570:u64,v1576:u64,v1577:u64,v1578:u64,v1579:u64,v1580:u64,v1581:u64)
  v1583:u64 = call(v1562,v1581) {"function":"f58"}
  jump b78(v1562,v1563,v1565,v1566,v1570,v1576,v1577,v1578,v1579,v1580,v1583)
block b91(v1589:mutbuf,v1590:mutbuf,v1598:u64)
  ret(v1598)
block b92(v1609:mutbuf,v1610:mutbuf,v1612:u64,v1613:u64,v1617:u64,v1623:u64,v1624:u64,v1625:u64,v1626:u64,v1627:u64)
  v1629:u64 = call(v1609,v1627) {"function":"f48"}
  jump b93(v1609,v1610,v1612,v1613,v1617,v1623,v1624,v1625,v1626,v1629)
block b93(v1630:mutbuf,v1631:mutbuf,v1633:u64,v1634:u64,v1638:u64,v1644:u64,v1645:u64,v1646:u64,v1647:u64,v1649:u64)
  v1650:u64 = const() {"value":18446744073709551615}
  v1651:bool = compare.ne(v1649,v1650)
  branch v1651 b94(v1630,v1631,v1633,v1634,v1638,v1644,v1645,v1646,v1647,v1649) b95(v1630,v1631,v1633,v1634,v1638,v1644,v1645,v1646,v1647)
block b94(v1652:mutbuf,v1653:mutbuf,v1655:u64,v1656:u64,v1660:u64,v1666:u64,v1667:u64,v1668:u64,v1669:u64,v1671:u64)
  v1692:u64 = const() {"value":65536}
  v1693:u64 = call(v1652,v1671,v1692) {"function":"f49"}
  v1694:u64 = call(v1652,v1653,v1693) {"function":"f37"}
  v1695:u64 = const() {"value":0}
  v1696:bool = compare.ne(v1694,v1695)
  branch v1696 b96(v1652,v1653,v1694) b97(v1652,v1653,v1655,v1656,v1660,v1666,v1667,v1668,v1669,v1671)
block b95(v1672:mutbuf,v1673:mutbuf,v1675:u64,v1676:u64,v1680:u64,v1686:u64,v1687:u64,v1688:u64,v1689:u64)
  v1738:u64 = const() {"value":8192}
  v1739:u64 = call(v1672,v1688,v1738) {"function":"f49"}
  v1740:u64 = call(v1672,v1739) {"function":"f40"}
  v1741:u64 = const() {"value":0}
  v1742:bool = compare.ne(v1740,v1741)
  branch v1742 b98(v1672,v1673,v1740) b99(v1672,v1673,v1675,v1676,v1680,v1686,v1687,v1688,v1689)
block b96(v1697:mutbuf,v1698:mutbuf,v1706:u64)
  ret(v1706)
block b97(v1717:mutbuf,v1718:mutbuf,v1720:u64,v1721:u64,v1725:u64,v1731:u64,v1732:u64,v1733:u64,v1734:u64,v1736:u64)
  v1737:u64 = call(v1717,v1736) {"function":"f58"}
  jump b93(v1717,v1718,v1720,v1721,v1725,v1731,v1732,v1733,v1734,v1737)
block b98(v1743:mutbuf,v1744:mutbuf,v1752:u64)
  ret(v1752)
block b99(v1763:mutbuf,v1764:mutbuf,v1766:u64,v1767:u64,v1771:u64,v1777:u64,v1778:u64,v1779:u64,v1780:u64)
  v1783:u64 = const() {"value":1}
  v1784:u64 = int.add.wrap(v1780,v1783)
  v1785:u64 = call(v1763,v1779) {"function":"f58"}
  jump b65(v1763,v1764,v1766,v1767,v1771,v1777,v1778,v1785,v1784)
block b100(v1791:mutbuf,v1792:mutbuf)
  v1829:u64 = const() {"value":4294967286}
  ret(v1829)
block b101(v1810:mutbuf,v1811:mutbuf,v1813:u64,v1814:u64,v1818:u64,v1825:u64,v1828:u64)
  v1830:u64 = const() {"value":32}
  v1831:u64 = int.mul.wrap(v1828,v1830)
  v1832:u64 = int.add.wrap(v1814,v1831)
  v1833:u64 = call(v1811,v1832) {"function":"f72"}
  v1834:u64 = call(v1810,v1833,v1830) {"function":"f49"}
  v1835:u64 = call(v1810,v1818,v1834) {"function":"f42"}
  v1836:u64 = const() {"value":0}
  v1837:bool = compare.eq(v1835,v1836)
  branch v1837 b102(v1810,v1811) b103(v1810,v1811,v1813,v1814,v1825,v1828)
block b102(v1838:mutbuf,v1839:mutbuf)
  v1878:u64 = const() {"value":4294967286}
  ret(v1878)
block b103(v1858:mutbuf,v1859:mutbuf,v1861:u64,v1862:u64,v1873:u64,v1876:u64)
  v1879:u64 = const() {"value":0}
  jump b104(v1858,v1859,v1861,v1862,v1873,v1879,v1876)
block b104(v1880:mutbuf,v1881:mutbuf,v1883:u64,v1884:u64,v1895:u64,v1897:u64,v1898:u64)
  v1900:u64 = call(v1880,v1895) {"function":"f47"}
  v1901:bool = compare.lt(v1897,v1900)
  branch v1901 b105(v1880,v1881,v1883,v1884,v1895,v1897,v1898) b106(v1880,v1881,v1883,v1884,v1895,v1898)
block b105(v1902:mutbuf,v1903:mutbuf,v1905:u64,v1906:u64,v1917:u64,v1919:u64,v1920:u64)
  v1942:u64 = const() {"value":32}
  v1943:u64 = int.mul.wrap(v1919,v1942)
  v1944:u64 = int.add.wrap(v1906,v1943)
  v1945:u64 = call(v1903,v1944) {"function":"f72"}
  v1946:u64 = const() {"value":8192}
  v1947:u64 = call(v1902,v1945,v1946) {"function":"f49"}
  v1948:u64 = const() {"value":16384}
  v1949:u64 = call(v1902,v1947,v1948) {"function":"f49"}
  v1950:u64 = const() {"value":4}
  v1951:u64 = const() {"value":1886221674}
  v1952:u64 = const() {"value":0}
  v1953:u64 = call(v1902,v1949,v1950,v1951,v1952,v1952) {"function":"f52"}
  v1954:bool = compare.ne(v1953,v1952)
  branch v1954 b107(v1902,v1903,v1905,v1906,v1917,v1919,v1920,v1947,v1949) b111(v1902,v1903,v1905,v1906,v1917,v1919,v1920,v1947,v1949)
block b106(v1922:mutbuf,v1923:mutbuf,v1925:u64,v1926:u64,v1937:u64,v1940:u64)
  v2254:u64 = const() {"value":4096}
  v2255:u64 = const() {"value":32}
  v2256:u64 = int.mul.wrap(v2254,v2255)
  v2257:u64 = int.add.wrap(v1926,v2256)
  v2258:u64 = call(v1923,v2257,v1940) {"function":"f73"}
  v2259:u64 = int.mul.wrap(v1940,v2255)
  v2260:u64 = int.add.wrap(v1926,v2259)
  v2261:u64 = const() {"value":24}
  v2262:u64 = int.add.wrap(v2260,v2261)
  v2263:u64 = const() {"value":1}
  v2264:u64 = call(v1923,v2262,v2263) {"function":"f73"}
  v2265:u64 = const() {"value":0}
  jump b119(v1922,v1923,v1925,v1926,v1937,v2257,v2265,v2263)
block b107(v1955:mutbuf,v1956:mutbuf,v1958:u64,v1959:u64,v1970:u64,v1972:u64,v1973:u64,v1975:u64,v1976:u64)
  v1999:u64 = const() {"value":32}
  v2000:u64 = int.mul.wrap(v1972,v1999)
  v2001:u64 = int.add.wrap(v1959,v2000)
  v2002:u64 = const() {"value":8}
  v2003:u64 = int.add.wrap(v2001,v2002)
  v2004:u64 = call(v1955,v1956,v1975,v1973,v2003) {"function":"f41"}
  v2005:u64 = const() {"value":0}
  v2006:bool = compare.ne(v2004,v2005)
  branch v2006 b109(v1955,v1956,v2004) b111(v1955,v1956,v1958,v1959,v1970,v1972,v1973,v1975,v1976)
block b109(v2007:mutbuf,v2008:mutbuf,v2016:u64)
  ret(v2016)
block b111(v2051:mutbuf,v2052:mutbuf,v2054:u64,v2055:u64,v2066:u64,v2068:u64,v2069:u64,v2071:u64,v2072:u64)
  v2073:u64 = const() {"value":6}
  v2074:u64 = const() {"value":114776262931042}
  v2075:u64 = const() {"value":0}
  v2076:u64 = call(v2051,v2072,v2073,v2074,v2075,v2075) {"function":"f52"}
  v2077:bool = compare.ne(v2076,v2075)
  branch v2077 b112(v2051,v2052,v2054,v2055,v2066,v2068,v2069,v2071) b118(v2051,v2052,v2054,v2055,v2066,v2068,v2069)
block b112(v2078:mutbuf,v2079:mutbuf,v2081:u64,v2082:u64,v2093:u64,v2095:u64,v2096:u64,v2098:u64)
  v2122:u64 = const() {"value":2097152}
  v2123:u64 = call(v2078,v2098,v2122) {"function":"f49"}
  v2124:u64 = const() {"value":32}
  v2125:u64 = int.mul.wrap(v2095,v2124)
  v2126:u64 = int.add.wrap(v2082,v2125)
  v2127:u64 = const() {"value":8}
  v2128:u64 = int.add.wrap(v2126,v2127)
  v2129:u64 = call(v2078,v2079,v2123,v2096,v2128) {"function":"f41"}
  v2130:u64 = const() {"value":0}
  v2131:bool = compare.ne(v2129,v2130)
  branch v2131 b114(v2078,v2079,v2129) b115(v2078,v2079,v2081,v2082,v2093,v2095,v2096,v2098)
block b114(v2132:mutbuf,v2133:mutbuf,v2141:u64)
  ret(v2141)
block b115(v2154:mutbuf,v2155:mutbuf,v2157:u64,v2158:u64,v2169:u64,v2171:u64,v2172:u64,v2174:u64)
  v2176:u64 = const() {"value":4194304}
  v2177:u64 = call(v2154,v2174,v2176) {"function":"f49"}
  v2178:u64 = const() {"value":32}
  v2179:u64 = int.mul.wrap(v2171,v2178)
  v2180:u64 = int.add.wrap(v2158,v2179)
  v2181:u64 = const() {"value":16}
  v2182:u64 = int.add.wrap(v2180,v2181)
  v2183:u64 = call(v2154,v2155,v2177,v2172,v2182) {"function":"f41"}
  v2184:u64 = const() {"value":0}
  v2185:bool = compare.ne(v2183,v2184)
  branch v2185 b116(v2154,v2155,v2183) b118(v2154,v2155,v2157,v2158,v2169,v2171,v2172)
block b116(v2186:mutbuf,v2187:mutbuf,v2195:u64)
  ret(v2195)
block b118(v2230:mutbuf,v2231:mutbuf,v2233:u64,v2234:u64,v2245:u64,v2247:u64,v2248:u64)
  v2252:u64 = const() {"value":1}
  v2253:u64 = int.add.wrap(v2247,v2252)
  jump b104(v2230,v2231,v2233,v2234,v2245,v2253,v2248)
block b119(v2266:mutbuf,v2267:mutbuf,v2269:u64,v2270:u64,v2281:u64,v2286:u64,v2287:u64,v2288:u64)
  v2289:bool = compare.lt(v2287,v2288)
  branch v2289 b120(v2266,v2267,v2269,v2270,v2281,v2286,v2287,v2288) b121(v2266,v2267,v2269,v2281,v2288)
block b120(v2290:mutbuf,v2291:mutbuf,v2293:u64,v2294:u64,v2305:u64,v2310:u64,v2311:u64,v2312:u64)
  v2336:u64 = const() {"value":8}
  v2337:u64 = int.mul.wrap(v2311,v2336)
  v2338:u64 = int.add.wrap(v2310,v2337)
  v2339:u64 = call(v2291,v2338) {"function":"f72"}
  jump b122(v2290,v2291,v2293,v2294,v2305,v2339,v2310,v2311,v2312,v2336)
block b121(v2313:mutbuf,v2314:mutbuf,v2316:u64,v2328:u64,v2335:u64)
  v2595:u64 = call(v2313,v2328) {"function":"f47"}
  v2596:bool = compare.ne(v2335,v2595)
  branch v2596 b131(v2313,v2314) b132(v2313,v2314,v2316)
block b122(v2340:mutbuf,v2341:mutbuf,v2343:u64,v2344:u64,v2355:u64,v2357:u64,v2360:u64,v2361:u64,v2362:u64,v2363:u64)
  v2364:u64 = const() {"value":16}
  v2365:bool = compare.le(v2363,v2364)
  branch v2365 b123(v2340,v2341,v2343,v2344,v2355,v2357,v2360,v2361,v2362,v2363) b124(v2340,v2341,v2343,v2344,v2355,v2360,v2361,v2362)
block b123(v2366:mutbuf,v2367:mutbuf,v2369:u64,v2370:u64,v2381:u64,v2383:u64,v2386:u64,v2387:u64,v2388:u64,v2389:u64)
  v2414:u64 = const() {"value":32}
  v2415:u64 = int.mul.wrap(v2383,v2414)
  v2416:u64 = int.add.wrap(v2370,v2415)
  v2417:u64 = int.add.wrap(v2416,v2389)
  v2418:u64 = call(v2367,v2417) {"function":"f72"}
  v2419:u64 = const() {"value":18446744073709551615}
  v2420:bool = compare.ne(v2418,v2419)
  branch v2420 b125(v2366,v2367,v2369,v2370,v2381,v2383,v2386,v2387,v2388,v2389,v2418) b130(v2366,v2367,v2369,v2370,v2381,v2383,v2386,v2387,v2388,v2389)
block b124(v2390:mutbuf,v2391:mutbuf,v2393:u64,v2394:u64,v2405:u64,v2410:u64,v2411:u64,v2412:u64)
  v2593:u64 = const() {"value":1}
  v2594:u64 = int.add.wrap(v2411,v2593)
  jump b119(v2390,v2391,v2393,v2394,v2405,v2410,v2594,v2412)
block b125(v2421:mutbuf,v2422:mutbuf,v2424:u64,v2425:u64,v2436:u64,v2438:u64,v2441:u64,v2442:u64,v2443:u64,v2444:u64,v2445:u64)
  v2471:u64 = const() {"value":32}
  v2472:u64 = int.mul.wrap(v2445,v2471)
  v2473:u64 = int.add.wrap(v2425,v2472)
  v2474:u64 = const() {"value":24}
  v2475:u64 = int.add.wrap(v2473,v2474)
  v2476:u64 = call(v2422,v2475) {"function":"f72"}
  v2477:u64 = const() {"value":0}
  v2478:bool = compare.eq(v2476,v2477)
  branch v2478 b127(v2421,v2422,v2424,v2425,v2436,v2438,v2441,v2442,v2443,v2444,v2445) b130(v2421,v2422,v2424,v2425,v2436,v2438,v2441,v2442,v2443,v2444)
block b127(v2479:mutbuf,v2480:mutbuf,v2482:u64,v2483:u64,v2494:u64,v2496:u64,v2499:u64,v2500:u64,v2501:u64,v2502:u64,v2503:u64)
  v2529:u64 = const() {"value":32}
  v2530:u64 = int.mul.wrap(v2503,v2529)
  v2531:u64 = int.add.wrap(v2483,v2530)
  v2532:u64 = const() {"value":24}
  v2533:u64 = int.add.wrap(v2531,v2532)
  v2534:u64 = const() {"value":1}
  v2535:u64 = call(v2480,v2533,v2534) {"function":"f73"}
  v2536:u64 = const() {"value":8}
  v2537:u64 = int.mul.wrap(v2501,v2536)
  v2538:u64 = int.add.wrap(v2499,v2537)
  v2539:u64 = call(v2480,v2538,v2503) {"function":"f73"}
  v2540:u64 = int.add.wrap(v2501,v2534)
  jump b130(v2479,v2480,v2482,v2483,v2494,v2496,v2499,v2500,v2540,v2502)
block b130(v2566:mutbuf,v2567:mutbuf,v2569:u64,v2570:u64,v2581:u64,v2583:u64,v2586:u64,v2587:u64,v2588:u64,v2589:u64)
  v2591:u64 = const() {"value":8}
  v2592:u64 = int.add.wrap(v2589,v2591)
  jump b122(v2566,v2567,v2569,v2570,v2581,v2583,v2586,v2587,v2588,v2592)
block b131(v2597:mutbuf,v2598:mutbuf)
  v2643:u64 = const() {"value":4294967286}
  ret(v2643)
block b132(v2620:mutbuf,v2621:mutbuf,v2623:u64)
  v2644:u64 = const() {"value":1}
  v2645:u64 = bit.and(v2623,v2644)
  v2646:u64 = const() {"value":0}
  v2647:bool = compare.eq(v2645,v2646)
  branch v2647 b133(v2620,v2621) b134(v2620,v2621,v2647)
block b133(v2648:mutbuf,v2649:mutbuf)
  v2696:u64 = const() {"value":24}
  v2697:u64 = call(v2649,v2696) {"function":"f72"}
  v2698:u64 = const() {"value":0}
  v2699:bool = compare.ne(v2697,v2698)
  jump b134(v2648,v2649,v2699)
block b134(v2672:mutbuf,v2673:mutbuf,v2695:bool)
  v2700:u64 = const() {"value":4294967289}
  v2701:u64 = const() {"value":0}
  v2702:u64 = select(v2695,v2700,v2701)
  ret(v2702)
end
fn f35(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = call(v0,v1) {"function":"f72"}
  v3:u64 = const() {"value":1}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v1,v4) {"function":"f73"}
  ret(v2)
end
fn f36(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v2) {"function":"f46"}
  v5:u64 = const() {"value":5}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v7:mutbuf,v8:mutbuf)
  v15:u64 = const() {"value":4294967291}
  ret(v15)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = call(v11,v13) {"function":"f48"}
  jump b3(v11,v12,v14,v16)
block b3(v17:mutbuf,v18:mutbuf,v20:u64,v21:u64)
  v22:u64 = const() {"value":18446744073709551615}
  v23:bool = compare.ne(v21,v22)
  branch v23 b4(v17,v18,v20,v21) b5(v17,v18)
block b4(v24:mutbuf,v25:mutbuf,v27:u64,v28:u64)
  v34:u64 = const() {"value":16}
  v35:u64 = const() {"value":16777216}
  v36:u64 = bit.or(v34,v35)
  v37:u64 = call(v24,v28,v36) {"function":"f50"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.eq(v37,v38)
  branch v39 b6(v24,v25) b7(v24,v25,v27,v28)
block b5(v29:mutbuf,v30:mutbuf)
  v135:u64 = const() {"value":0}
  ret(v135)
block b6(v40:mutbuf,v41:mutbuf)
  v50:u64 = const() {"value":4294967291}
  ret(v50)
block b7(v45:mutbuf,v46:mutbuf,v48:u64,v49:u64)
  v51:u64 = const() {"value":16}
  v52:u64 = call(v45,v49,v51) {"function":"f49"}
  v53:u64 = call(v45,v52) {"function":"f43"}
  v54:u64 = const() {"value":0}
  v55:bool = compare.eq(v53,v54)
  branch v55 b8(v45,v46) b9(v45,v46,v48,v49,v52)
block b8(v56:mutbuf,v57:mutbuf)
  v68:u64 = const() {"value":4294967290}
  ret(v68)
block b9(v62:mutbuf,v63:mutbuf,v65:u64,v66:u64,v67:u64)
  v69:u64 = const() {"value":16777216}
  v70:u64 = call(v62,v66,v69) {"function":"f49"}
  v71:u64 = call(v62,v70) {"function":"f54"}
  v72:u64 = const() {"value":0}
  v73:bool = compare.eq(v71,v72)
  branch v73 b10(v62,v63) b11(v62,v63,v65,v66,v67,v71)
block b10(v74:mutbuf,v75:mutbuf)
  v88:u64 = const() {"value":4294967289}
  ret(v88)
block b11(v81:mutbuf,v82:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64)
  v89:u64 = const() {"value":14}
  v90:bool = compare.eq(v87,v89)
  branch v90 b12(v81,v82,v84,v85,v86,v87) b14(v81,v82,v84,v85,v86,v87)
block b12(v91:mutbuf,v92:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64)
  v105:u64 = const() {"value":24}
  v106:u64 = const() {"value":1}
  v107:u64 = call(v92,v105,v106) {"function":"f73"}
  jump b14(v91,v92,v94,v95,v96,v97)
block b14(v108:mutbuf,v109:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64)
  v115:u64 = const() {"value":1}
  v116:u64 = call(v108,v109,v113,v111,v115,v114) {"function":"f45"}
  v117:u64 = const() {"value":18446744073709551615}
  v118:bool = compare.ne(v116,v117)
  branch v118 b15(v108,v109) b16(v108,v109,v111,v112)
block b15(v119:mutbuf,v120:mutbuf)
  v133:u64 = const() {"value":4294967285}
  ret(v133)
block b16(v126:mutbuf,v127:mutbuf,v129:u64,v130:u64)
  v134:u64 = call(v126,v130) {"function":"f58"}
  jump b3(v126,v127,v129,v134)
end
fn f37(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v2) {"function":"f48"}
  jump b1(v0,v1,v3)
block b1(v4:mutbuf,v5:mutbuf,v7:u64)
  v8:u64 = const() {"value":18446744073709551615}
  v9:bool = compare.ne(v7,v8)
  branch v9 b2(v4,v5,v7) b3(v4,v5)
block b2(v10:mutbuf,v11:mutbuf,v13:u64)
  v18:u64 = const() {"value":16}
  v19:u64 = call(v10,v13,v18) {"function":"f49"}
  v20:u64 = const() {"value":3}
  v21:u64 = const() {"value":1}
  v22:u64 = call(v10,v11,v19,v20,v21,v13) {"function":"f45"}
  v23:u64 = const() {"value":18446744073709551615}
  v24:bool = compare.ne(v22,v23)
  branch v24 b4(v10,v11) b5(v10,v11,v13)
block b3(v14:mutbuf,v15:mutbuf)
  v35:u64 = const() {"value":0}
  ret(v35)
block b4(v25:mutbuf,v26:mutbuf)
  v33:u64 = const() {"value":4294967285}
  ret(v33)
block b5(v29:mutbuf,v30:mutbuf,v32:u64)
  v34:u64 = call(v29,v32) {"function":"f58"}
  jump b1(v29,v30,v34)
end
fn f38(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f46"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0,v1)
block b1(v5:mutbuf)
  v9:u64 = const() {"value":4294967291}
  ret(v9)
block b2(v7:mutbuf,v8:u64)
  v10:u64 = call(v7,v8) {"function":"f48"}
  jump b3(v7,v10)
block b3(v11:mutbuf,v13:u64)
  v14:u64 = const() {"value":18446744073709551615}
  v15:bool = compare.ne(v13,v14)
  branch v15 b4(v11,v13) b5(v11)
block b4(v16:mutbuf,v18:u64)
  v22:u64 = call(v16,v18) {"function":"f43"}
  v23:u64 = const() {"value":0}
  v24:bool = compare.eq(v22,v23)
  branch v24 b6(v16) b7(v16,v18)
block b5(v19:mutbuf)
  v33:u64 = const() {"value":0}
  ret(v33)
block b6(v25:mutbuf)
  v31:u64 = const() {"value":4294967290}
  ret(v31)
block b7(v28:mutbuf,v30:u64)
  v32:u64 = call(v28,v30) {"function":"f58"}
  jump b3(v28,v32)
end
fn f39(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":524288}
  v3:u64 = const() {"value":32768}
  v4:u64 = bit.or(v2,v3)
  v5:u64 = call(v0,v1,v4) {"function":"f50"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":4294967291}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":524288}
  v14:u64 = call(v10,v11,v13) {"function":"f49"}
  v15:u64 = call(v10,v14) {"function":"f43"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  branch v17 b3(v10) b4(v10,v11)
block b3(v18:mutbuf)
  v22:u64 = const() {"value":4294967290}
  ret(v22)
block b4(v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":32768}
  v24:u64 = call(v20,v21,v23) {"function":"f49"}
  v25:u64 = call(v20,v24) {"function":"f38"}
  ret(v25)
end
fn f40(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f46"}
  v3:u64 = const() {"value":6}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0,v1)
block b1(v5:mutbuf)
  v9:u64 = const() {"value":4294967286}
  ret(v9)
block b2(v7:mutbuf,v8:u64)
  v10:u64 = const() {"value":16384}
  v11:u64 = call(v7,v8,v10) {"function":"f49"}
  v12:u64 = const() {"value":3}
  v13:u64 = const() {"value":7628146}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v7,v11,v12,v13,v14,v14) {"function":"f52"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v7,v8) b4(v7,v8,v11)
block b3(v17:mutbuf,v18:u64)
  v23:u64 = const() {"value":16384}
  v24:u64 = const() {"value":262144}
  v25:u64 = bit.or(v23,v24)
  v26:u64 = call(v17,v18,v25) {"function":"f50"}
  v27:u64 = const() {"value":0}
  v28:bool = compare.eq(v26,v27)
  branch v28 b5(v17) b6(v17,v18)
block b4(v20:mutbuf,v21:u64,v22:u64)
  v39:u64 = const() {"value":4}
  v40:u64 = const() {"value":1886221674}
  v41:u64 = const() {"value":0}
  v42:u64 = call(v20,v22,v39,v40,v41,v41) {"function":"f52"}
  v43:bool = compare.ne(v42,v41)
  branch v43 b7(v20,v21) b8(v20,v21,v22)
block b5(v29:mutbuf)
  v35:u64 = const() {"value":4294967291}
  ret(v35)
block b6(v32:mutbuf,v33:u64)
  v36:u64 = const() {"value":262144}
  v37:u64 = call(v32,v33,v36) {"function":"f49"}
  v38:u64 = call(v32,v37) {"function":"f38"}
  ret(v38)
block b7(v44:mutbuf,v45:u64)
  v50:u64 = const() {"value":16384}
  v51:u64 = const() {"value":524288}
  v52:u64 = bit.or(v50,v51)
  v53:u64 = const() {"value":32768}
  v54:u64 = bit.or(v52,v53)
  v55:u64 = call(v44,v45,v54) {"function":"f50"}
  v56:u64 = const() {"value":0}
  v57:bool = compare.eq(v55,v56)
  branch v57 b9(v44) b10(v44,v45)
block b8(v47:mutbuf,v48:u64,v49:u64)
  v80:u64 = const() {"value":6}
  v81:u64 = const() {"value":114776262931042}
  v82:u64 = const() {"value":0}
  v83:u64 = call(v47,v49,v80,v81,v82,v82) {"function":"f52"}
  v84:bool = compare.ne(v83,v82)
  branch v84 b13(v47,v48) b14(v47,v48,v49)
block b9(v58:mutbuf)
  v64:u64 = const() {"value":4294967291}
  ret(v64)
block b10(v61:mutbuf,v62:u64)
  v65:u64 = const() {"value":524288}
  v66:u64 = call(v61,v62,v65) {"function":"f49"}
  v67:u64 = call(v61,v66) {"function":"f43"}
  v68:u64 = const() {"value":0}
  v69:bool = compare.eq(v67,v68)
  branch v69 b11(v61) b12(v61,v62)
block b11(v70:mutbuf)
  v76:u64 = const() {"value":4294967290}
  ret(v76)
block b12(v73:mutbuf,v74:u64)
  v77:u64 = const() {"value":32768}
  v78:u64 = call(v73,v74,v77) {"function":"f49"}
  v79:u64 = call(v73,v78) {"function":"f38"}
  ret(v79)
block b13(v85:mutbuf,v86:u64)
  v91:u64 = const() {"value":16384}
  v92:u64 = const() {"value":1048576}
  v93:u64 = bit.or(v91,v92)
  v94:u64 = const() {"value":2097152}
  v95:u64 = bit.or(v93,v94)
  v96:u64 = const() {"value":4194304}
  v97:u64 = bit.or(v95,v96)
  v98:u64 = call(v85,v86,v97) {"function":"f50"}
  v99:u64 = const() {"value":0}
  v100:bool = compare.eq(v98,v99)
  branch v100 b15(v85) b16(v85,v86)
block b14(v88:mutbuf,v89:u64,v90:u64)
  v136:u64 = const() {"value":4}
  v137:u64 = const() {"value":1885434484}
  v138:u64 = const() {"value":0}
  v139:u64 = call(v88,v90,v136,v137,v138,v138) {"function":"f52"}
  v140:bool = compare.ne(v139,v138)
  branch v140 b21(v88,v89) b22(v88)
block b15(v101:mutbuf)
  v107:u64 = const() {"value":4294967291}
  ret(v107)
block b16(v104:mutbuf,v105:u64)
  v108:u64 = const() {"value":1048576}
  v109:u64 = call(v104,v105,v108) {"function":"f49"}
  v110:u64 = call(v104,v109) {"function":"f43"}
  v111:u64 = const() {"value":0}
  v112:bool = compare.eq(v110,v111)
  branch v112 b17(v104) b18(v104,v105)
block b17(v113:mutbuf)
  v119:u64 = const() {"value":4294967290}
  ret(v119)
block b18(v116:mutbuf,v117:u64)
  v120:u64 = const() {"value":2097152}
  v121:u64 = call(v116,v117,v120) {"function":"f49"}
  v122:u64 = call(v116,v121) {"function":"f39"}
  v123:u64 = const() {"value":0}
  v124:bool = compare.ne(v122,v123)
  branch v124 b19(v116,v122) b20(v116,v117)
block b19(v125:mutbuf,v128:u64)
  ret(v128)
block b20(v129:mutbuf,v130:u64)
  v133:u64 = const() {"value":4194304}
  v134:u64 = call(v129,v130,v133) {"function":"f49"}
  v135:u64 = call(v129,v134) {"function":"f39"}
  ret(v135)
block b21(v141:mutbuf,v142:u64)
  v147:u64 = const() {"value":16384}
  v148:u64 = const() {"value":8388608}
  v149:u64 = bit.or(v147,v148)
  v150:u64 = call(v141,v142,v149) {"function":"f50"}
  v151:u64 = const() {"value":0}
  v152:bool = compare.eq(v150,v151)
  branch v152 b23(v141) b24(v141,v142)
block b22(v144:mutbuf)
  v167:u64 = const() {"value":4294967286}
  ret(v167)
block b23(v153:mutbuf)
  v159:u64 = const() {"value":4294967291}
  ret(v159)
block b24(v156:mutbuf,v157:u64)
  v160:u64 = const() {"value":8388608}
  v161:u64 = call(v156,v157,v160) {"function":"f49"}
  v162:u64 = call(v156,v161) {"function":"f56"}
  v163:u64 = const() {"value":0}
  v164:bool = compare.eq(v162,v163)
  v165:u64 = const() {"value":4294967286}
  v166:u64 = select(v164,v165,v163)
  ret(v166)
end
fn f41(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":524288}
  v6:u64 = call(v0,v2,v5) {"function":"f49"}
  v7:u64 = const() {"value":2}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v1,v6,v7,v8,v8) {"function":"f45"}
  v10:u64 = const() {"value":18446744073709551615}
  v11:bool = compare.eq(v9,v10)
  v12:bool = compare.eq(v9,v3)
  v13:bool = bool.or(v11,v12)
  branch v13 b1(v0,v1) b2(v0,v1,v2,v4,v9)
block b1(v14:mutbuf,v15:mutbuf)
  v26:u64 = const() {"value":4294967286}
  ret(v26)
block b2(v20:mutbuf,v21:mutbuf,v22:u64,v24:u64,v25:u64)
  v27:u64 = const() {"value":32}
  v28:u64 = call(v21,v27) {"function":"f72"}
  v29:u64 = int.mul.wrap(v25,v27)
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = call(v21,v30) {"function":"f72"}
  v32:u64 = const() {"value":32768}
  v33:u64 = call(v20,v22,v32) {"function":"f49"}
  v34:u64 = call(v20,v33) {"function":"f47"}
  v35:u64 = call(v20,v31,v27) {"function":"f49"}
  v36:u64 = call(v20,v35) {"function":"f47"}
  v37:bool = compare.ne(v34,v36)
  branch v37 b3(v20,v21) b4(v20,v21,v24,v25)
block b3(v38:mutbuf,v39:mutbuf)
  v52:u64 = const() {"value":4294967286}
  ret(v52)
block b4(v45:mutbuf,v46:mutbuf,v49:u64,v50:u64)
  v53:u64 = call(v46,v49,v50) {"function":"f73"}
  v54:u64 = const() {"value":0}
  ret(v54)
end
fn f42(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f47"}
  v4:u64 = call(v0,v2) {"function":"f47"}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = call(v9,v10) {"function":"f48"}
  v14:u64 = call(v9,v11) {"function":"f48"}
  jump b3(v9,v13,v14)
block b3(v15:mutbuf,v18:u64,v19:u64)
  v20:u64 = const() {"value":18446744073709551615}
  v21:bool = compare.ne(v18,v20)
  branch v21 b4(v15,v18,v19) b5(v15)
block b4(v22:mutbuf,v25:u64,v26:u64)
  v32:u64 = const() {"value":16}
  v33:u64 = call(v22,v25,v32) {"function":"f49"}
  v34:u64 = call(v22,v26,v32) {"function":"f49"}
  v35:u64 = call(v22,v33,v34) {"function":"f44"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  branch v37 b6(v22) b7(v22,v25,v26)
block b5(v27:mutbuf)
  v68:u64 = const() {"value":1}
  ret(v68)
block b6(v38:mutbuf)
  v48:u64 = const() {"value":0}
  ret(v48)
block b7(v43:mutbuf,v46:u64,v47:u64)
  v49:u64 = const() {"value":16777216}
  v50:u64 = call(v43,v46,v49) {"function":"f49"}
  v51:u64 = call(v43,v50) {"function":"f54"}
  v52:u64 = call(v43,v47,v49) {"function":"f49"}
  v53:u64 = call(v43,v52) {"function":"f54"}
  v54:bool = compare.ne(v51,v53)
  branch v54 b8(v43) b9(v43,v46,v47)
block b8(v55:mutbuf)
  v65:u64 = const() {"value":0}
  ret(v65)
block b9(v60:mutbuf,v63:u64,v64:u64)
  v66:u64 = call(v60,v63) {"function":"f58"}
  v67:u64 = call(v60,v64) {"function":"f58"}
  jump b3(v60,v66,v67)
end
fn f43(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f46"}
  v3:u64 = const() {"value":4}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"f47"}
  v12:u64 = const() {"value":0}
  v13:bool = compare.eq(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b4(v8,v9,v10) b3(v8,v9)
block b3(v14:mutbuf,v15:u64)
  v20:u64 = call(v14,v15) {"function":"f47"}
  v21:u64 = const() {"value":128}
  v22:bool = compare.gt(v20,v21)
  jump b4(v14,v15,v22)
block b4(v17:mutbuf,v18:u64,v19:bool)
  branch v19 b5(v17) b6(v17,v18)
block b5(v23:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b6(v25:mutbuf,v26:u64)
  v28:u64 = const() {"value":64}
  v29:u64 = const() {"value":56}
  v30:u64 = int.mul.wrap(v26,v29)
  v31:u64 = int.add.wrap(v28,v30)
  v32:u64 = const() {"value":24}
  v33:u64 = int.add.wrap(v31,v32)
  v34:u64 = call(v25,v33) {"function":"f72"}
  v35:u64 = call(v25,v26) {"function":"f47"}
  v36:u64 = const() {"value":6}
  v37:bool = compare.ge(v35,v36)
  branch v37 b7(v25,v26,v34) b11(v25,v26,v34)
block b7(v38:mutbuf,v39:u64,v40:u64)
  v44:u64 = const() {"value":6}
  v45:u64 = const() {"value":104871984914271}
  v46:u64 = const() {"value":0}
  v47:u64 = call(v38,v40,v44,v44,v45,v46,v46) {"function":"f51"}
  v48:bool = compare.ne(v47,v46)
  branch v48 b9(v38) b11(v38,v39,v40)
block b9(v49:mutbuf)
  v55:u64 = const() {"value":0}
  ret(v55)
block b11(v56:mutbuf,v57:u64,v58:u64)
  v59:u64 = const() {"value":0}
  jump b12(v56,v57,v58,v59)
block b12(v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v64:u64 = call(v60,v61) {"function":"f47"}
  v65:bool = compare.lt(v63,v64)
  branch v65 b13(v60,v61,v62,v63) b14(v60)
block b13(v66:mutbuf,v67:u64,v68:u64,v69:u64)
  v74:u64 = int.add.wrap(v68,v69)
  v75:usize = int.cast(v74) {"mode":"wrap"}
  v76:u8 = buffer.load(v66,v75)
  v77:u64 = int.cast(v76) {"mode":"wrap"}
  v78:u64 = const() {"value":65}
  v79:bool = compare.ge(v77,v78)
  v80:u64 = const() {"value":90}
  v81:bool = compare.le(v77,v80)
  v82:bool = bool.and(v79,v81)
  v83:u64 = const() {"value":97}
  v84:bool = compare.ge(v77,v83)
  v85:u64 = const() {"value":122}
  v86:bool = compare.le(v77,v85)
  v87:bool = bool.and(v84,v86)
  v88:bool = bool.or(v82,v87)
  v89:u64 = const() {"value":95}
  v90:bool = compare.eq(v77,v89)
  v91:bool = bool.or(v88,v90)
  v92:u64 = const() {"value":0}
  v93:bool = compare.gt(v69,v92)
  v94:u64 = const() {"value":48}
  v95:bool = compare.ge(v77,v94)
  v96:u64 = const() {"value":57}
  v97:bool = compare.le(v77,v96)
  v98:bool = bool.and(v95,v97)
  v99:bool = bool.or(v91,v98)
  v100:bool = select(v93,v99,v91)
  v101:bool = const() {"value":false}
  v102:bool = compare.eq(v100,v101)
  branch v102 b15(v66) b16(v66,v67,v68,v69)
block b14(v70:mutbuf)
  v118:u64 = const() {"value":1}
  ret(v118)
block b15(v103:mutbuf)
  v115:u64 = const() {"value":0}
  ret(v115)
block b16(v109:mutbuf,v110:u64,v111:u64,v112:u64)
  v116:u64 = const() {"value":1}
  v117:u64 = int.add.wrap(v112,v116)
  jump b12(v109,v110,v111,v117)
end
fn f44(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f47"}
  v4:u64 = call(v0,v2) {"function":"f47"}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = const() {"value":64}
  v14:u64 = const() {"value":56}
  v15:u64 = int.mul.wrap(v10,v14)
  v16:u64 = int.add.wrap(v13,v15)
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = call(v9,v18) {"function":"f72"}
  v20:u64 = int.mul.wrap(v11,v14)
  v21:u64 = int.add.wrap(v13,v20)
  v22:u64 = int.add.wrap(v21,v17)
  v23:u64 = call(v9,v22) {"function":"f72"}
  v24:u64 = const() {"value":0}
  jump b3(v9,v10,v19,v23,v24)
block b3(v25:mutbuf,v26:u64,v28:u64,v29:u64,v30:u64)
  v31:u64 = call(v25,v26) {"function":"f47"}
  v32:bool = compare.lt(v30,v31)
  branch v32 b4(v25,v26,v28,v29,v30) b5(v25)
block b4(v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64)
  v45:u64 = int.add.wrap(v36,v38)
  v46:usize = int.cast(v45) {"mode":"wrap"}
  v47:u8 = buffer.load(v33,v46)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:u64 = int.add.wrap(v37,v38)
  v50:usize = int.cast(v49) {"mode":"wrap"}
  v51:u8 = buffer.load(v33,v50)
  v52:u64 = int.cast(v51) {"mode":"wrap"}
  v53:bool = compare.ne(v48,v52)
  branch v53 b6(v33) b7(v33,v34,v36,v37,v38)
block b5(v39:mutbuf)
  v69:u64 = const() {"value":1}
  ret(v69)
block b6(v54:mutbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
block b7(v60:mutbuf,v61:u64,v63:u64,v64:u64,v65:u64)
  v67:u64 = const() {"value":1}
  v68:u64 = int.add.wrap(v65,v67)
  jump b3(v60,v61,v63,v64,v68)
end
fn f45(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":96}
  v7:u64 = call(v1,v6) {"function":"f72"}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = const() {"value":32}
  v10:u64 = int.shr.checked(v8,v9)
  v11:u64 = bit.xor(v8,v10)
  v12:u64 = const() {"value":64}
  v13:u64 = const() {"value":56}
  v14:u64 = int.mul.wrap(v2,v13)
  v15:u64 = int.add.wrap(v12,v14)
  v16:u64 = const() {"value":24}
  v17:u64 = int.add.wrap(v15,v16)
  v18:u64 = call(v0,v17) {"function":"f72"}
  v19:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v8,v4,v5,v11,v18,v19)
block b1(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64)
  v29:u64 = call(v20,v22) {"function":"f47"}
  v30:bool = compare.lt(v28,v29)
  branch v30 b2(v20,v21,v22,v23,v24,v25,v26,v27,v28) b3(v20,v21,v22,v23,v24,v25,v26)
block b2(v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64)
  v49:u64 = int.add.wrap(v38,v39)
  v50:usize = int.cast(v49) {"mode":"wrap"}
  v51:u8 = buffer.load(v31,v50)
  v52:u64 = int.cast(v51) {"mode":"wrap"}
  v53:u64 = bit.xor(v37,v52)
  v54:u64 = const() {"value":1099511628211}
  v55:u64 = int.mul.wrap(v53,v54)
  v56:u64 = const() {"value":1}
  v57:u64 = int.add.wrap(v39,v56)
  jump b1(v31,v32,v33,v34,v35,v36,v55,v38,v57)
block b3(v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64)
  v58:u64 = const() {"value":16}
  v59:u64 = call(v41,v58) {"function":"f72"}
  v60:u64 = const() {"value":1}
  v61:u64 = int.sub.wrap(v59,v60)
  v62:u64 = bit.and(v46,v61)
  jump b4(v40,v41,v42,v43,v44,v45,v61,v62)
block b4(v63:mutbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v72:u64,v73:u64)
  v74:bool = const() {"value":true}
  branch v74 b5(v63,v64,v65,v66,v67,v68,v72,v73) b6(v63,v64)
block b5(v75:mutbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v84:u64,v85:u64)
  v97:u64 = const() {"value":128}
  v98:u64 = const() {"value":24}
  v99:u64 = int.mul.wrap(v85,v98)
  v100:u64 = int.add.wrap(v97,v99)
  v101:u64 = call(v76,v100) {"function":"f72"}
  v102:u64 = const() {"value":0}
  v103:bool = compare.eq(v101,v102)
  branch v103 b7(v75,v76,v77,v78,v79,v80,v100) b8(v75,v76,v77,v78,v79,v80,v84,v85,v100,v101)
block b6(v86:mutbuf,v87:mutbuf)
  v257:u64 = const() {"value":18446744073709551615}
  ret(v257)
block b7(v104:mutbuf,v105:mutbuf,v106:u64,v107:u64,v108:u64,v109:u64,v115:u64)
  v130:u64 = const() {"value":0}
  v131:bool = compare.ne(v108,v130)
  branch v131 b9(v104,v105,v106,v107,v109,v115) b11(v104,v105)
block b8(v117:mutbuf,v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64,v126:u64,v127:u64,v128:u64,v129:u64)
  v179:bool = compare.eq(v129,v120)
  branch v179 b12(v117,v118,v119,v120,v121,v122,v126,v127,v128) b16(v117,v118,v119,v120,v121,v122,v126,v127)
block b9(v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v137:u64,v143:u64)
  v158:u64 = call(v133,v143,v135) {"function":"f73"}
  v159:u64 = const() {"value":8}
  v160:u64 = int.add.wrap(v143,v159)
  v161:u64 = call(v133,v160,v134) {"function":"f73"}
  v162:u64 = const() {"value":16}
  v163:u64 = int.add.wrap(v143,v162)
  v164:u64 = call(v133,v163,v137) {"function":"f73"}
  jump b11(v132,v133)
block b11(v165:mutbuf,v166:mutbuf)
  v178:u64 = const() {"value":18446744073709551615}
  ret(v178)
block b12(v180:mutbuf,v181:mutbuf,v182:u64,v183:u64,v184:u64,v185:u64,v189:u64,v190:u64,v191:u64)
  v206:u64 = const() {"value":8}
  v207:u64 = int.add.wrap(v191,v206)
  v208:u64 = call(v181,v207) {"function":"f72"}
  v209:u64 = call(v180,v182,v208) {"function":"f44"}
  v210:u64 = const() {"value":0}
  v211:bool = compare.ne(v209,v210)
  branch v211 b14(v180,v181,v191) b16(v180,v181,v182,v183,v184,v185,v189,v190)
block b14(v212:mutbuf,v213:mutbuf,v223:u64)
  v238:u64 = const() {"value":16}
  v239:u64 = int.add.wrap(v223,v238)
  v240:u64 = call(v213,v239) {"function":"f72"}
  ret(v240)
block b16(v241:mutbuf,v242:mutbuf,v243:u64,v244:u64,v245:u64,v246:u64,v250:u64,v251:u64)
  v254:u64 = const() {"value":1}
  v255:u64 = int.add.wrap(v251,v254)
  v256:u64 = bit.and(v255,v250)
  jump b4(v241,v242,v243,v244,v245,v246,v250,v256)
end
fn f46(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":18446744073709551615}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = const() {"value":64}
  v10:u64 = const() {"value":56}
  v11:u64 = int.mul.wrap(v7,v10)
  v12:u64 = int.add.wrap(v9,v11)
  v13:u64 = call(v6,v12) {"function":"f72"}
  ret(v13)
end
fn f47(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":0}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = const() {"value":64}
  v10:u64 = const() {"value":56}
  v11:u64 = int.mul.wrap(v7,v10)
  v12:u64 = int.add.wrap(v9,v11)
  v13:u64 = const() {"value":32}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v6,v14) {"function":"f72"}
  ret(v15)
end
fn f48(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f46"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v4)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"f46"}
  v12:u64 = const() {"value":6}
  v13:bool = compare.ne(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":18446744073709551615}
  ret(v18)
block b4(v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":64}
  v20:u64 = const() {"value":56}
  v21:u64 = int.mul.wrap(v17,v20)
  v22:u64 = int.add.wrap(v19,v21)
  v23:u64 = const() {"value":24}
  v24:u64 = int.add.wrap(v22,v23)
  v25:u64 = call(v16,v24) {"function":"f72"}
  ret(v25)
end
fn f49(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f46"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":18446744073709551615}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = call(v9,v10) {"function":"f48"}
  jump b3(v9,v11,v13)
block b3(v14:mutbuf,v16:u64,v17:u64)
  v18:u64 = const() {"value":18446744073709551615}
  v19:bool = compare.ne(v17,v18)
  branch v19 b4(v14,v16,v17) b5(v14)
block b4(v20:mutbuf,v22:u64,v23:u64)
  v28:u64 = call(v20,v23) {"function":"f53"}
  v29:bool = compare.eq(v28,v22)
  branch v29 b6(v20,v23) b7(v20,v22,v23)
block b5(v24:mutbuf)
  v39:u64 = const() {"value":18446744073709551615}
  ret(v39)
block b6(v30:mutbuf,v33:u64)
  ret(v33)
block b7(v34:mutbuf,v36:u64,v37:u64)
  v38:u64 = call(v34,v37) {"function":"f58"}
  jump b3(v34,v36,v38)
end
fn f50(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f46"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = call(v9,v10) {"function":"f48"}
  jump b3(v9,v11,v13,v14)
block b3(v15:mutbuf,v17:u64,v18:u64,v19:u64)
  v20:u64 = const() {"value":18446744073709551615}
  v21:bool = compare.ne(v19,v20)
  branch v21 b4(v15,v17,v18,v19) b5(v15,v17,v18)
block b4(v22:mutbuf,v24:u64,v25:u64,v26:u64)
  v32:u64 = call(v22,v26) {"function":"f53"}
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v32,v33)
  branch v34 b6(v22) b7(v22,v24,v25,v26,v32)
block b5(v27:mutbuf,v29:u64,v30:u64)
  v50:bool = compare.eq(v30,v29)
  v51:u64 = const() {"value":1}
  v52:u64 = const() {"value":0}
  v53:u64 = select(v50,v51,v52)
  ret(v53)
block b6(v35:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
block b7(v41:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
  v48:u64 = bit.or(v44,v46)
  v49:u64 = call(v41,v45) {"function":"f58"}
  jump b3(v41,v43,v48,v49)
end
fn f51(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:bool = compare.ne(v2,v3)
  branch v7 b1(v0) b2(v0,v1,v3,v4,v5,v6)
block b1(v8:mutbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b2(v15:mutbuf,v16:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v23:u64 = const() {"value":0}
  jump b3(v15,v16,v18,v19,v20,v21,v23)
block b3(v24:mutbuf,v25:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v32:bool = compare.lt(v31,v27)
  branch v32 b4(v24,v25,v27,v28,v29,v30,v31) b5(v24)
block b4(v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v49:u64 = const() {"value":8}
  v50:u64 = int.mul.wrap(v40,v49)
  v51:bool = compare.ge(v40,v49)
  branch v51 b6(v33,v34,v36,v37,v38,v39,v40) b8(v33,v34,v36,v37,v38,v39,v40,v37,v50)
block b5(v41:mutbuf)
  v152:u64 = const() {"value":1}
  ret(v152)
block b6(v52:mutbuf,v53:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64)
  v72:u64 = const() {"value":8}
  v73:u64 = int.sub.wrap(v59,v72)
  v74:u64 = int.mul.wrap(v73,v72)
  jump b8(v52,v53,v55,v56,v57,v58,v59,v57,v74)
block b8(v75:mutbuf,v76:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64)
  v85:u64 = const() {"value":16}
  v86:bool = compare.ge(v82,v85)
  branch v86 b9(v75,v76,v78,v79,v80,v81,v82) b11(v75,v76,v78,v79,v80,v81,v82,v83,v84)
block b9(v87:mutbuf,v88:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v107:u64 = const() {"value":16}
  v108:u64 = int.sub.wrap(v94,v107)
  v109:u64 = const() {"value":8}
  v110:u64 = int.mul.wrap(v108,v109)
  jump b11(v87,v88,v90,v91,v92,v93,v94,v93,v110)
block b11(v111:mutbuf,v112:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v121:u64 = int.add.wrap(v112,v118)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  v123:u8 = buffer.load(v111,v122)
  v124:u64 = int.cast(v123) {"mode":"wrap"}
  v125:u64 = int.shr.checked(v119,v120)
  v126:u64 = const() {"value":255}
  v127:u64 = bit.and(v125,v126)
  v128:bool = compare.ne(v124,v127)
  branch v128 b12(v111) b13(v111,v112,v114,v115,v116,v117,v118)
block b12(v129:mutbuf)
  v149:u64 = const() {"value":0}
  ret(v149)
block b13(v139:mutbuf,v140:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64)
  v150:u64 = const() {"value":1}
  v151:u64 = int.add.wrap(v146,v150)
  jump b3(v139,v140,v142,v143,v144,v145,v151)
end
fn f52(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v1) {"function":"f46"}
  v7:u64 = const() {"value":4}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2,v3,v4,v5)
block b1(v9:mutbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64)
  v22:u64 = const() {"value":64}
  v23:u64 = const() {"value":56}
  v24:u64 = int.mul.wrap(v16,v23)
  v25:u64 = int.add.wrap(v22,v24)
  v26:u64 = const() {"value":24}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v15,v27) {"function":"f72"}
  v29:u64 = call(v15,v16) {"function":"f47"}
  v30:u64 = call(v15,v28,v29,v17,v18,v19,v20) {"function":"f51"}
  ret(v30)
end
fn f53(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":64}
  v3:u64 = const() {"value":56}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":40}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"f72"}
  v9:u64 = const() {"value":48}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = call(v0,v10) {"function":"f72"}
  v12:u64 = const() {"value":6}
  v13:u64 = const() {"value":107122480669555}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v0,v8,v11,v12,v13,v14,v14) {"function":"f51"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b1(v0) b2(v0,v8,v11)
block b1(v17:mutbuf)
  v25:u64 = const() {"value":1}
  ret(v25)
block b2(v21:mutbuf,v23:u64,v24:u64)
  v26:u64 = const() {"value":6}
  v27:u64 = const() {"value":111516500389741}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v21,v23,v24,v26,v27,v28,v28) {"function":"f51"}
  v30:bool = compare.ne(v29,v28)
  branch v30 b3(v21) b4(v21,v23,v24)
block b3(v31:mutbuf)
  v39:u64 = const() {"value":2}
  ret(v39)
block b4(v35:mutbuf,v37:u64,v38:u64)
  v40:u64 = const() {"value":9}
  v41:u64 = const() {"value":7957695015192261990}
  v42:u64 = const() {"value":115}
  v43:u64 = const() {"value":0}
  v44:u64 = call(v35,v37,v38,v40,v41,v42,v43) {"function":"f51"}
  v45:bool = compare.ne(v44,v43)
  branch v45 b5(v35) b6(v35,v37,v38)
block b5(v46:mutbuf)
  v54:u64 = const() {"value":4}
  ret(v54)
block b6(v50:mutbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":7}
  v56:u64 = const() {"value":32497657166461029}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v50,v52,v53,v55,v56,v57,v57) {"function":"f51"}
  v59:bool = compare.ne(v58,v57)
  branch v59 b7(v50) b8(v50,v52,v53)
block b7(v60:mutbuf)
  v68:u64 = const() {"value":8}
  ret(v68)
block b8(v64:mutbuf,v66:u64,v67:u64)
  v69:u64 = const() {"value":4}
  v70:u64 = const() {"value":1701667182}
  v71:u64 = const() {"value":0}
  v72:u64 = call(v64,v66,v67,v69,v70,v71,v71) {"function":"f51"}
  v73:bool = compare.ne(v72,v71)
  branch v73 b9(v64) b10(v64,v66,v67)
block b9(v74:mutbuf)
  v82:u64 = const() {"value":16}
  ret(v82)
block b10(v78:mutbuf,v80:u64,v81:u64)
  v83:u64 = const() {"value":6}
  v84:u64 = const() {"value":126913623515504}
  v85:u64 = const() {"value":0}
  v86:u64 = call(v78,v80,v81,v83,v84,v85,v85) {"function":"f51"}
  v87:bool = compare.ne(v86,v85)
  branch v87 b11(v78) b12(v78,v80,v81)
block b11(v88:mutbuf)
  v96:u64 = const() {"value":32}
  ret(v96)
block b12(v92:mutbuf,v94:u64,v95:u64)
  v97:u64 = const() {"value":7}
  v98:u64 = const() {"value":32491060197614962}
  v99:u64 = const() {"value":0}
  v100:u64 = call(v92,v94,v95,v97,v98,v99,v99) {"function":"f51"}
  v101:bool = compare.ne(v100,v99)
  branch v101 b13(v92) b14(v92,v94,v95)
block b13(v102:mutbuf)
  v110:u64 = const() {"value":64}
  ret(v110)
block b14(v106:mutbuf,v108:u64,v109:u64)
  v111:u64 = const() {"value":7}
  v112:u64 = const() {"value":32497592573519461}
  v113:u64 = const() {"value":0}
  v114:u64 = call(v106,v108,v109,v111,v112,v113,v113) {"function":"f51"}
  v115:bool = compare.ne(v114,v113)
  branch v115 b15(v106) b16(v106,v108,v109)
block b15(v116:mutbuf)
  v124:u64 = const() {"value":128}
  ret(v124)
block b16(v120:mutbuf,v122:u64,v123:u64)
  v125:u64 = const() {"value":5}
  v126:u64 = const() {"value":521611275877}
  v127:u64 = const() {"value":0}
  v128:u64 = call(v120,v122,v123,v125,v126,v127,v127) {"function":"f51"}
  v129:bool = compare.ne(v128,v127)
  branch v129 b17(v120) b18(v120,v122,v123)
block b17(v130:mutbuf)
  v138:u64 = const() {"value":256}
  ret(v138)
block b18(v134:mutbuf,v136:u64,v137:u64)
  v139:u64 = const() {"value":6}
  v140:u64 = const() {"value":126905066941538}
  v141:u64 = const() {"value":0}
  v142:u64 = call(v134,v136,v137,v139,v140,v141,v141) {"function":"f51"}
  v143:bool = compare.ne(v142,v141)
  branch v143 b19(v134) b20(v134,v136,v137)
block b19(v144:mutbuf)
  v152:u64 = const() {"value":512}
  ret(v152)
block b20(v148:mutbuf,v150:u64,v151:u64)
  v153:u64 = const() {"value":12}
  v154:u64 = const() {"value":7809081716759618930}
  v155:u64 = const() {"value":1936613743}
  v156:u64 = const() {"value":0}
  v157:u64 = call(v148,v150,v151,v153,v154,v155,v156) {"function":"f51"}
  v158:bool = compare.ne(v157,v156)
  branch v158 b21(v148) b22(v148,v150,v151)
block b21(v159:mutbuf)
  v167:u64 = const() {"value":1024}
  ret(v167)
block b22(v163:mutbuf,v165:u64,v166:u64)
  v168:u64 = const() {"value":2}
  v169:u64 = const() {"value":25705}
  v170:u64 = const() {"value":0}
  v171:u64 = call(v163,v165,v166,v168,v169,v170,v170) {"function":"f51"}
  v172:bool = compare.ne(v171,v170)
  branch v172 b23(v163) b24(v163,v165,v166)
block b23(v173:mutbuf)
  v181:u64 = const() {"value":2048}
  ret(v181)
block b24(v177:mutbuf,v179:u64,v180:u64)
  v182:u64 = const() {"value":3}
  v183:u64 = const() {"value":7565423}
  v184:u64 = const() {"value":0}
  v185:u64 = call(v177,v179,v180,v182,v183,v184,v184) {"function":"f51"}
  v186:bool = compare.ne(v185,v184)
  branch v186 b25(v177) b26(v177,v179,v180)
block b25(v187:mutbuf)
  v195:u64 = const() {"value":4096}
  ret(v195)
block b26(v191:mutbuf,v193:u64,v194:u64)
  v196:u64 = const() {"value":4}
  v197:u64 = const() {"value":1836213620}
  v198:u64 = const() {"value":0}
  v199:u64 = call(v191,v193,v194,v196,v197,v198,v198) {"function":"f51"}
  v200:bool = compare.ne(v199,v198)
  branch v200 b27(v191) b28(v191,v193,v194)
block b27(v201:mutbuf)
  v209:u64 = const() {"value":8192}
  ret(v209)
block b28(v205:mutbuf,v207:u64,v208:u64)
  v210:u64 = const() {"value":2}
  v211:u64 = const() {"value":28783}
  v212:u64 = const() {"value":0}
  v213:u64 = call(v205,v207,v208,v210,v211,v212,v212) {"function":"f51"}
  v214:bool = compare.ne(v213,v212)
  branch v214 b29(v205) b30(v205,v207,v208)
block b29(v215:mutbuf)
  v223:u64 = const() {"value":16384}
  ret(v223)
block b30(v219:mutbuf,v221:u64,v222:u64)
  v224:u64 = const() {"value":4}
  v225:u64 = const() {"value":1936159329}
  v226:u64 = const() {"value":0}
  v227:u64 = call(v219,v221,v222,v224,v225,v226,v226) {"function":"f51"}
  v228:bool = compare.ne(v227,v226)
  branch v228 b31(v219) b32(v219,v221,v222)
block b31(v229:mutbuf)
  v237:u64 = const() {"value":32768}
  ret(v237)
block b32(v233:mutbuf,v235:u64,v236:u64)
  v238:u64 = const() {"value":3}
  v239:u64 = const() {"value":7632239}
  v240:u64 = const() {"value":0}
  v241:u64 = call(v233,v235,v236,v238,v239,v240,v240) {"function":"f51"}
  v242:bool = compare.ne(v241,v240)
  branch v242 b33(v233) b34(v233,v235,v236)
block b33(v243:mutbuf)
  v251:u64 = const() {"value":65536}
  ret(v251)
block b34(v247:mutbuf,v249:u64,v250:u64)
  v252:u64 = const() {"value":5}
  v253:u64 = const() {"value":495841473633}
  v254:u64 = const() {"value":0}
  v255:u64 = call(v247,v249,v250,v252,v253,v254,v254) {"function":"f51"}
  v256:bool = compare.ne(v255,v254)
  branch v256 b35(v247) b36(v247,v249,v250)
block b35(v257:mutbuf)
  v265:u64 = const() {"value":131072}
  ret(v265)
block b36(v261:mutbuf,v263:u64,v264:u64)
  v266:u64 = const() {"value":6}
  v267:u64 = const() {"value":126879598928246}
  v268:u64 = const() {"value":0}
  v269:u64 = call(v261,v263,v264,v266,v267,v268,v268) {"function":"f51"}
  v270:bool = compare.ne(v269,v268)
  branch v270 b37(v261) b38(v261,v263,v264)
block b37(v271:mutbuf)
  v279:u64 = const() {"value":262144}
  ret(v279)
block b38(v275:mutbuf,v277:u64,v278:u64)
  v280:u64 = const() {"value":6}
  v281:u64 = const() {"value":127978876068212}
  v282:u64 = const() {"value":0}
  v283:u64 = call(v275,v277,v278,v280,v281,v282,v282) {"function":"f51"}
  v284:bool = compare.ne(v283,v282)
  branch v284 b39(v275) b40(v275,v277,v278)
block b39(v285:mutbuf)
  v293:u64 = const() {"value":524288}
  ret(v293)
block b40(v289:mutbuf,v291:u64,v292:u64)
  v294:u64 = const() {"value":4}
  v295:u64 = const() {"value":1684959075}
  v296:u64 = const() {"value":0}
  v297:u64 = call(v289,v291,v292,v294,v295,v296,v296) {"function":"f51"}
  v298:bool = compare.ne(v297,v296)
  branch v298 b41(v289) b42(v289,v291,v292)
block b41(v299:mutbuf)
  v307:u64 = const() {"value":1048576}
  ret(v307)
block b42(v303:mutbuf,v305:u64,v306:u64)
  v308:u64 = const() {"value":4}
  v309:u64 = const() {"value":1852139636}
  v310:u64 = const() {"value":0}
  v311:u64 = call(v303,v305,v306,v308,v309,v310,v310) {"function":"f51"}
  v312:bool = compare.ne(v311,v310)
  branch v312 b43(v303) b44(v303,v305,v306)
block b43(v313:mutbuf)
  v321:u64 = const() {"value":2097152}
  ret(v321)
block b44(v317:mutbuf,v319:u64,v320:u64)
  v322:u64 = const() {"value":4}
  v323:u64 = const() {"value":1702063205}
  v324:u64 = const() {"value":0}
  v325:u64 = call(v317,v319,v320,v322,v323,v324,v324) {"function":"f51"}
  v326:bool = compare.ne(v325,v324)
  branch v326 b45(v317) b46(v317,v319,v320)
block b45(v327:mutbuf)
  v335:u64 = const() {"value":4194304}
  ret(v335)
block b46(v331:mutbuf,v333:u64,v334:u64)
  v336:u64 = const() {"value":4}
  v337:u64 = const() {"value":1701080931}
  v338:u64 = const() {"value":0}
  v339:u64 = call(v331,v333,v334,v336,v337,v338,v338) {"function":"f51"}
  v340:bool = compare.ne(v339,v338)
  branch v340 b47(v331) b48(v331,v333,v334)
block b47(v341:mutbuf)
  v349:u64 = const() {"value":8388608}
  ret(v349)
block b48(v345:mutbuf,v347:u64,v348:u64)
  v350:u64 = const() {"value":4}
  v351:u64 = const() {"value":1701869940}
  v352:u64 = const() {"value":0}
  v353:u64 = call(v345,v347,v348,v350,v351,v352,v352) {"function":"f51"}
  v354:bool = compare.ne(v353,v352)
  v355:u64 = const() {"value":16777216}
  v356:u64 = select(v354,v355,v352)
  ret(v356)
end
fn f54(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2}
  v3:u64 = const() {"value":14441}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f52"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":3}
  v13:u64 = const() {"value":3551593}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"f52"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:mutbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:mutbuf,v20:u64)
  v22:u64 = const() {"value":3}
  v23:u64 = const() {"value":3289961}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"f52"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:mutbuf)
  v31:u64 = const() {"value":3}
  ret(v31)
block b6(v29:mutbuf,v30:u64)
  v32:u64 = const() {"value":3}
  v33:u64 = const() {"value":3421801}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v29,v30,v32,v33,v34,v34) {"function":"f52"}
  v36:bool = compare.ne(v35,v34)
  branch v36 b7(v29) b8(v29,v30)
block b7(v37:mutbuf)
  v41:u64 = const() {"value":4}
  ret(v41)
block b8(v39:mutbuf,v40:u64)
  v42:u64 = const() {"value":2}
  v43:u64 = const() {"value":14453}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v39,v40,v42,v43,v44,v44) {"function":"f52"}
  v46:bool = compare.ne(v45,v44)
  branch v46 b9(v39) b10(v39,v40)
block b9(v47:mutbuf)
  v51:u64 = const() {"value":5}
  ret(v51)
block b10(v49:mutbuf,v50:u64)
  v52:u64 = const() {"value":3}
  v53:u64 = const() {"value":3551605}
  v54:u64 = const() {"value":0}
  v55:u64 = call(v49,v50,v52,v53,v54,v54) {"function":"f52"}
  v56:bool = compare.ne(v55,v54)
  branch v56 b11(v49) b12(v49,v50)
block b11(v57:mutbuf)
  v61:u64 = const() {"value":6}
  ret(v61)
block b12(v59:mutbuf,v60:u64)
  v62:u64 = const() {"value":3}
  v63:u64 = const() {"value":3289973}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v59,v60,v62,v63,v64,v64) {"function":"f52"}
  v66:bool = compare.ne(v65,v64)
  branch v66 b13(v59) b14(v59,v60)
block b13(v67:mutbuf)
  v71:u64 = const() {"value":7}
  ret(v71)
block b14(v69:mutbuf,v70:u64)
  v72:u64 = const() {"value":3}
  v73:u64 = const() {"value":3421813}
  v74:u64 = const() {"value":0}
  v75:u64 = call(v69,v70,v72,v73,v74,v74) {"function":"f52"}
  v76:bool = compare.ne(v75,v74)
  branch v76 b15(v69) b16(v69,v70)
block b15(v77:mutbuf)
  v81:u64 = const() {"value":8}
  ret(v81)
block b16(v79:mutbuf,v80:u64)
  v82:u64 = const() {"value":5}
  v83:u64 = const() {"value":435845428073}
  v84:u64 = const() {"value":0}
  v85:u64 = call(v79,v80,v82,v83,v84,v84) {"function":"f52"}
  v86:bool = compare.ne(v85,v84)
  branch v86 b17(v79) b18(v79,v80)
block b17(v87:mutbuf)
  v91:u64 = const() {"value":9}
  ret(v91)
block b18(v89:mutbuf,v90:u64)
  v92:u64 = const() {"value":5}
  v93:u64 = const() {"value":435845428085}
  v94:u64 = const() {"value":0}
  v95:u64 = call(v89,v90,v92,v93,v94,v94) {"function":"f52"}
  v96:bool = compare.ne(v95,v94)
  branch v96 b19(v89) b20(v89,v90)
block b19(v97:mutbuf)
  v101:u64 = const() {"value":10}
  ret(v101)
block b20(v99:mutbuf,v100:u64)
  v102:u64 = const() {"value":4}
  v103:u64 = const() {"value":1819242338}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v99,v100,v102,v103,v104,v104) {"function":"f52"}
  v106:bool = compare.ne(v105,v104)
  branch v106 b21(v99) b22(v99,v100)
block b21(v107:mutbuf)
  v111:u64 = const() {"value":11}
  ret(v111)
block b22(v109:mutbuf,v110:u64)
  v112:u64 = const() {"value":4}
  v113:u64 = const() {"value":1953066613}
  v114:u64 = const() {"value":0}
  v115:u64 = call(v109,v110,v112,v113,v114,v114) {"function":"f52"}
  v116:bool = compare.ne(v115,v114)
  branch v116 b23(v109) b24(v109,v110)
block b23(v117:mutbuf)
  v121:u64 = const() {"value":12}
  ret(v121)
block b24(v119:mutbuf,v120:u64)
  v122:u64 = const() {"value":6}
  v123:u64 = const() {"value":125779835254114}
  v124:u64 = const() {"value":0}
  v125:u64 = call(v119,v120,v122,v123,v124,v124) {"function":"f52"}
  v126:bool = compare.ne(v125,v124)
  branch v126 b25(v119) b26(v119,v120)
block b25(v127:mutbuf)
  v131:u64 = const() {"value":13}
  ret(v131)
block b26(v129:mutbuf,v130:u64)
  v132:u64 = const() {"value":5}
  v133:u64 = const() {"value":474214393955}
  v134:u64 = const() {"value":0}
  v135:u64 = call(v129,v130,v132,v133,v134,v134) {"function":"f52"}
  v136:bool = compare.ne(v135,v134)
  branch v136 b27(v129) b28(v129,v130)
block b27(v137:mutbuf)
  v141:u64 = const() {"value":14}
  ret(v141)
block b28(v139:mutbuf,v140:u64)
  v142:u64 = const() {"value":7}
  v143:u64 = const() {"value":28839513075836274}
  v144:u64 = const() {"value":0}
  v145:u64 = call(v139,v140,v142,v143,v144,v144) {"function":"f52"}
  v146:bool = compare.ne(v145,v144)
  branch v146 b29(v139) b30(v139,v140)
block b29(v147:mutbuf)
  v151:u64 = const() {"value":15}
  ret(v151)
block b30(v149:mutbuf,v150:u64)
  v152:u64 = const() {"value":6}
  v153:u64 = const() {"value":112654349006189}
  v154:u64 = const() {"value":0}
  v155:u64 = call(v149,v150,v152,v153,v154,v154) {"function":"f52"}
  v156:bool = compare.ne(v155,v154)
  v157:u64 = const() {"value":16}
  v158:u64 = select(v156,v157,v154)
  ret(v158)
end
fn f55(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":427071138913}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f52"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":1684104562}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"f52"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:mutbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:mutbuf,v20:u64)
  v22:u64 = const() {"value":5}
  v23:u64 = const() {"value":435744764535}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"f52"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:mutbuf)
  v31:u64 = const() {"value":4}
  ret(v31)
block b6(v29:mutbuf,v30:u64)
  v32:u64 = const() {"value":4}
  v33:u64 = const() {"value":1885434484}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v29,v30,v32,v33,v34,v34) {"function":"f52"}
  v36:bool = compare.ne(v35,v34)
  v37:u64 = const() {"value":8}
  v38:u64 = select(v36,v37,v34)
  ret(v38)
end
fn f56(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4}
  v3:u64 = const() {"value":1919251317}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f52"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":8}
  v13:u64 = const() {"value":8606216600190023279}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"f52"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:mutbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:mutbuf,v20:u64)
  v22:u64 = const() {"value":16}
  v23:u64 = const() {"value":7957695010998479204}
  v24:u64 = const() {"value":8030592661817221727}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v19,v20,v22,v23,v24,v25) {"function":"f52"}
  v27:bool = compare.ne(v26,v25)
  branch v27 b5(v19) b6(v19,v20)
block b5(v28:mutbuf)
  v32:u64 = const() {"value":3}
  ret(v32)
block b6(v30:mutbuf,v31:u64)
  v33:u64 = const() {"value":6}
  v34:u64 = const() {"value":126875187113826}
  v35:u64 = const() {"value":0}
  v36:u64 = call(v30,v31,v33,v34,v35,v35) {"function":"f52"}
  v37:bool = compare.ne(v36,v35)
  branch v37 b7(v30) b8(v30,v31)
block b7(v38:mutbuf)
  v42:u64 = const() {"value":4}
  ret(v42)
block b8(v40:mutbuf,v41:u64)
  v43:u64 = const() {"value":10}
  v44:u64 = const() {"value":7598805550979902561}
  v45:u64 = const() {"value":28271}
  v46:u64 = const() {"value":0}
  v47:u64 = call(v40,v41,v43,v44,v45,v46) {"function":"f52"}
  v48:bool = compare.ne(v47,v46)
  v49:u64 = const() {"value":5}
  v50:u64 = select(v48,v49,v46)
  ret(v50)
end
fn f57(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":500136108641}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f52"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":6}
  v13:u64 = const() {"value":109330211561827}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"f52"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:mutbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:mutbuf,v20:u64)
  v22:u64 = const() {"value":6}
  v23:u64 = const() {"value":109330211561837}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"f52"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:mutbuf)
  v31:u64 = const() {"value":3}
  ret(v31)
block b6(v29:mutbuf,v30:u64)
  v32:u64 = const() {"value":4}
  v33:u64 = const() {"value":1701147238}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v29,v30,v32,v33,v34,v34) {"function":"f52"}
  v36:bool = compare.ne(v35,v34)
  branch v36 b7(v29) b8(v29,v30)
block b7(v37:mutbuf)
  v41:u64 = const() {"value":4}
  ret(v41)
block b8(v39:mutbuf,v40:u64)
  v42:u64 = const() {"value":6}
  v43:u64 = const() {"value":133523611411821}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v39,v40,v42,v43,v44,v44) {"function":"f52"}
  v46:bool = compare.ne(v45,v44)
  branch v46 b9(v39) b10(v39,v40)
block b9(v47:mutbuf)
  v51:u64 = const() {"value":5}
  ret(v51)
block b10(v49:mutbuf,v50:u64)
  v52:u64 = const() {"value":7}
  v53:u64 = const() {"value":28559193597109613}
  v54:u64 = const() {"value":0}
  v55:u64 = call(v49,v50,v52,v53,v54,v54) {"function":"f52"}
  v56:bool = compare.ne(v55,v54)
  branch v56 b11(v49) b12(v49,v50)
block b11(v57:mutbuf)
  v61:u64 = const() {"value":6}
  ret(v61)
block b12(v59:mutbuf,v60:u64)
  v62:u64 = const() {"value":6}
  v63:u64 = const() {"value":127979077068141}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v59,v60,v62,v63,v64,v64) {"function":"f52"}
  v66:bool = compare.ne(v65,v64)
  v67:u64 = const() {"value":7}
  v68:u64 = select(v66,v67,v64)
  ret(v68)
end
fn f58(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":64}
  v3:u64 = const() {"value":56}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":16}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"f72"}
  ret(v8)
end
fn f59(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8388608}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v20)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":128}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967293}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":48}
  v40:u64 = call(v36,v39) {"function":"f72"}
  v41:u64 = const() {"value":56}
  v42:u64 = call(v36,v41) {"function":"f72"}
  v43:u64 = const() {"value":1}
  v44:bool = compare.lt(v40,v43)
  v45:u64 = const() {"value":1048576}
  v46:bool = compare.gt(v40,v45)
  v47:bool = bool.or(v44,v46)
  v48:u64 = const() {"value":128}
  v49:bool = compare.gt(v42,v48)
  v50:bool = bool.or(v47,v49)
  branch v50 b7(v34,v35,v36) b8(v34,v35,v36,v40,v42)
block b7(v51:readbuf,v52:mutbuf,v53:mutbuf)
  v61:u64 = const() {"value":4294967293}
  v62:u32 = int.cast(v61) {"mode":"wrap"}
  ret(v62)
block b8(v56:readbuf,v57:mutbuf,v58:mutbuf,v59:u64,v60:u64)
  v63:usize = buffer.len(v58)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:u64 = const() {"value":128}
  v66:u64 = const() {"value":1}
  v67:u64 = int.add.wrap(v60,v66)
  v68:u64 = const() {"value":48}
  v69:u64 = int.mul.wrap(v67,v68)
  v70:u64 = int.add.wrap(v65,v69)
  v71:bool = compare.lt(v64,v70)
  branch v71 b9(v56,v57,v58) b10(v56,v57,v58,v59,v60)
block b9(v72:readbuf,v73:mutbuf,v74:mutbuf)
  v82:u64 = const() {"value":4294967293}
  v83:u32 = int.cast(v82) {"mode":"wrap"}
  ret(v83)
block b10(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64)
  v84:u64 = const() {"value":48}
  v85:u64 = call(v78,v84,v80) {"function":"f73"}
  v86:u64 = const() {"value":56}
  v87:u64 = call(v78,v86,v81) {"function":"f73"}
  v88:u32 = call(v77,v79,v78) {"function":"f64"}
  v89:u64 = int.cast(v88) {"mode":"wrap"}
  v90:u64 = call(v89) {"function":"f60"}
  v91:u64 = const() {"value":1}
  v92:bool = compare.eq(v90,v91)
  branch v92 b11(v77,v78,v79) b12(v77,v78,v79,v90)
block b11(v93:readbuf,v94:mutbuf,v95:mutbuf)
  v105:u64 = const() {"value":4294967295}
  v106:u32 = int.cast(v105) {"mode":"wrap"}
  ret(v106)
block b12(v99:readbuf,v100:mutbuf,v101:mutbuf,v104:u64)
  v107:u64 = const() {"value":2}
  v108:bool = compare.eq(v104,v107)
  branch v108 b13(v99,v100,v101) b14(v99,v100,v101,v104)
block b13(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v121:u64 = const() {"value":4294967294}
  v122:u32 = int.cast(v121) {"mode":"wrap"}
  ret(v122)
block b14(v115:readbuf,v116:mutbuf,v117:mutbuf,v120:u64)
  v123:u64 = const() {"value":4}
  v124:bool = compare.eq(v120,v123)
  branch v124 b15(v115,v116,v117) b16(v115,v116,v117,v120)
block b15(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v137:u64 = const() {"value":4294967292}
  v138:u32 = int.cast(v137) {"mode":"wrap"}
  ret(v138)
block b16(v131:readbuf,v132:mutbuf,v133:mutbuf,v136:u64)
  v139:u64 = const() {"value":0}
  v140:bool = compare.ne(v136,v139)
  branch v140 b17(v131,v132,v133) b18(v131,v132,v133)
block b17(v141:readbuf,v142:mutbuf,v143:mutbuf)
  v153:u64 = const() {"value":4294967293}
  v154:u32 = int.cast(v153) {"mode":"wrap"}
  ret(v154)
block b18(v147:readbuf,v148:mutbuf,v149:mutbuf)
  v155:u64 = const() {"value":64}
  v156:u64 = call(v148,v155) {"function":"f72"}
  v157:u64 = const() {"value":56}
  v158:u64 = int.mul.wrap(v156,v157)
  v159:u64 = int.add.wrap(v155,v158)
  v160:usize = buffer.len(v148)
  v161:u64 = int.cast(v160) {"mode":"wrap"}
  v162:usize = buffer.len(v147)
  v163:u64 = int.cast(v162) {"mode":"wrap"}
  v164:u64 = int.add.wrap(v159,v163)
  v165:bool = compare.lt(v161,v164)
  branch v165 b19(v147,v148,v149) b20(v147,v148,v149,v156,v159)
block b19(v166:readbuf,v167:mutbuf,v168:mutbuf)
  v182:u64 = const() {"value":4294967293}
  v183:u32 = int.cast(v182) {"mode":"wrap"}
  ret(v183)
block b20(v174:readbuf,v175:mutbuf,v176:mutbuf,v180:u64,v181:u64)
  v184:u64 = const() {"value":0}
  v185:u64 = call(v176,v184,v184) {"function":"f73"}
  v186:u64 = const() {"value":64}
  v187:u64 = call(v176,v186,v184) {"function":"f73"}
  v188:u64 = const() {"value":72}
  v189:u64 = call(v176,v188,v181) {"function":"f73"}
  v190:u64 = const() {"value":96}
  v191:u64 = call(v176,v190,v184) {"function":"f73"}
  v192:bool = const() {"value":true}
  jump b21(v174,v175,v176,v180,v181,v192)
block b21(v193:readbuf,v194:mutbuf,v195:mutbuf,v199:u64,v200:u64,v201:bool)
  branch v201 b22(v193,v194,v195,v199,v200,v201) b23(v193,v194,v195,v199,v200)
block b22(v202:readbuf,v203:mutbuf,v204:mutbuf,v208:u64,v209:u64,v210:bool)
  v220:u64 = const() {"value":0}
  v221:u64 = call(v204,v220) {"function":"f72"}
  v222:u64 = call(v202,v221) {"function":"f65"}
  v223:u64 = call(v204,v220,v222) {"function":"f73"}
  v224:usize = buffer.len(v202)
  v225:u64 = int.cast(v224) {"mode":"wrap"}
  v226:bool = compare.eq(v222,v225)
  branch v226 b24(v202,v203,v204,v208,v209) b25(v202,v203,v204,v208,v209,v210,v222)
block b23(v211:readbuf,v212:mutbuf,v213:mutbuf,v217:u64,v218:u64)
  v633:u64 = const() {"value":64}
  v634:u64 = call(v213,v633) {"function":"f72"}
  v635:bool = compare.ne(v634,v217)
  branch v635 b48(v211,v212,v213,v217,v218,v635) b47(v211,v212,v213,v217,v218)
block b24(v227:readbuf,v228:mutbuf,v229:mutbuf,v233:u64,v234:u64)
  v247:bool = const() {"value":false}
  jump b21(v227,v228,v229,v233,v234,v247)
block b25(v237:readbuf,v238:mutbuf,v239:mutbuf,v243:u64,v244:u64,v245:bool,v246:u64)
  v248:usize = int.cast(v246) {"mode":"wrap"}
  v249:u8 = buffer.load(v237,v248)
  v250:u64 = int.cast(v249) {"mode":"wrap"}
  v251:u64 = const() {"value":44}
  v252:bool = compare.eq(v250,v251)
  v253:u64 = const() {"value":58}
  v254:bool = compare.eq(v250,v253)
  v255:bool = bool.or(v252,v254)
  branch v255 b26(v237,v238,v239,v243,v244,v245,v246) b27(v237,v238,v239,v243,v244,v245,v246,v250)
block b26(v256:readbuf,v257:mutbuf,v258:mutbuf,v262:u64,v263:u64,v264:bool,v265:u64)
  v278:u64 = const() {"value":0}
  v279:u64 = const() {"value":1}
  v280:u64 = int.add.wrap(v265,v279)
  v281:u64 = call(v258,v278,v280) {"function":"f73"}
  jump b21(v256,v257,v258,v262,v263,v264)
block b27(v267:readbuf,v268:mutbuf,v269:mutbuf,v273:u64,v274:u64,v275:bool,v276:u64,v277:u64)
  v282:u64 = const() {"value":93}
  v283:bool = compare.eq(v277,v282)
  v284:u64 = const() {"value":125}
  v285:bool = compare.eq(v277,v284)
  v286:bool = bool.or(v283,v285)
  branch v286 b28(v267,v268,v269,v273,v274,v275,v276) b29(v267,v268,v269,v273,v274,v275,v276,v277)
block b28(v287:readbuf,v288:mutbuf,v289:mutbuf,v293:u64,v294:u64,v295:bool,v296:u64)
  v309:u64 = const() {"value":96}
  v310:u64 = call(v289,v309) {"function":"f72"}
  v311:u64 = const() {"value":1}
  v312:u64 = int.sub.wrap(v310,v311)
  v313:u64 = call(v289,v309,v312) {"function":"f73"}
  v314:u64 = const() {"value":0}
  v315:u64 = int.add.wrap(v296,v311)
  v316:u64 = call(v289,v314,v315) {"function":"f73"}
  jump b21(v287,v288,v289,v293,v294,v295)
block b29(v298:readbuf,v299:mutbuf,v300:mutbuf,v304:u64,v305:u64,v306:bool,v307:u64,v308:u64)
  v317:u64 = const() {"value":91}
  v318:bool = compare.eq(v308,v317)
  v319:u64 = const() {"value":123}
  v320:bool = compare.eq(v308,v319)
  v321:bool = bool.or(v318,v320)
  branch v321 b30(v298,v299,v300,v304,v305,v306,v307,v308) b31(v298,v299,v300,v304,v305,v306,v307,v308)
block b30(v322:readbuf,v323:mutbuf,v324:mutbuf,v328:u64,v329:u64,v330:bool,v331:u64,v332:u64)
  v344:u64 = const() {"value":91}
  v345:bool = compare.eq(v332,v344)
  v346:u64 = const() {"value":5}
  v347:u64 = const() {"value":6}
  v348:u64 = select(v345,v346,v347)
  v349:u64 = const() {"value":18446744073709551615}
  v350:u64 = const() {"value":0}
  v351:u64 = call(v323,v324,v348,v349,v350) {"function":"f61"}
  v352:u64 = const() {"value":96}
  v353:u64 = call(v324,v352) {"function":"f72"}
  v354:u64 = const() {"value":128}
  v355:u64 = const() {"value":48}
  v356:u64 = int.mul.wrap(v353,v355)
  v357:u64 = int.add.wrap(v354,v356)
  v358:u64 = call(v324,v357,v351) {"function":"f73"}
  v359:u64 = const() {"value":8}
  v360:u64 = int.add.wrap(v357,v359)
  v361:u64 = call(v324,v360,v348) {"function":"f73"}
  v362:u64 = const() {"value":16}
  v363:u64 = int.add.wrap(v357,v362)
  v364:u64 = call(v324,v363,v349) {"function":"f73"}
  v365:u64 = const() {"value":24}
  v366:u64 = int.add.wrap(v357,v365)
  v367:u64 = call(v324,v366,v350) {"function":"f73"}
  v368:u64 = const() {"value":32}
  v369:u64 = int.add.wrap(v357,v368)
  v370:u64 = call(v324,v369,v350) {"function":"f73"}
  v371:u64 = const() {"value":40}
  v372:u64 = int.add.wrap(v357,v371)
  v373:u64 = call(v324,v372,v350) {"function":"f73"}
  v374:u64 = const() {"value":1}
  v375:u64 = int.add.wrap(v353,v374)
  v376:u64 = call(v324,v352,v375) {"function":"f73"}
  v377:u64 = int.add.wrap(v331,v374)
  v378:u64 = call(v324,v350,v377) {"function":"f73"}
  jump b21(v322,v323,v324,v328,v329,v330)
block b31(v333:readbuf,v334:mutbuf,v335:mutbuf,v339:u64,v340:u64,v341:bool,v342:u64,v343:u64)
  v379:u64 = const() {"value":34}
  v380:bool = compare.eq(v343,v379)
  branch v380 b32(v333,v334,v335,v339,v340,v341) b33(v333,v334,v335,v339,v340,v341,v342,v343)
block b32(v381:readbuf,v382:mutbuf,v383:mutbuf,v387:u64,v388:u64,v389:bool)
  v403:u64 = call(v381,v382,v383) {"function":"f62"}
  v404:u64 = const() {"value":96}
  v405:u64 = call(v383,v404) {"function":"f72"}
  v406:bool = const() {"value":false}
  v407:u64 = const() {"value":128}
  v408:u64 = const() {"value":0}
  v409:bool = compare.gt(v405,v408)
  branch v409 b34(v381,v382,v383,v387,v388,v389,v405,v406) b38(v381,v382,v383,v387,v388,v389,v406,v407)
block b33(v392:readbuf,v393:mutbuf,v394:mutbuf,v398:u64,v399:u64,v400:bool,v401:u64,v402:u64)
  v562:u64 = call(v392,v401) {"function":"f66"}
  v563:u64 = const() {"value":3}
  v564:u64 = const() {"value":110}
  v565:bool = compare.eq(v402,v564)
  v566:u64 = const() {"value":0}
  v567:u64 = select(v565,v566,v563)
  v568:u64 = const() {"value":102}
  v569:bool = compare.eq(v402,v568)
  v570:u64 = const() {"value":1}
  v571:u64 = select(v569,v570,v567)
  v572:u64 = const() {"value":116}
  v573:bool = compare.eq(v402,v572)
  v574:u64 = const() {"value":2}
  v575:u64 = select(v573,v574,v571)
  v576:u64 = int.sub.wrap(v562,v401)
  v577:u64 = call(v393,v394,v575,v401,v576) {"function":"f61"}
  v578:u64 = call(v394,v566,v562) {"function":"f73"}
  jump b21(v392,v393,v394,v398,v399,v400)
block b34(v410:readbuf,v411:mutbuf,v412:mutbuf,v416:u64,v417:u64,v418:bool,v421:u64,v422:bool)
  v438:u64 = const() {"value":128}
  v439:u64 = const() {"value":1}
  v440:u64 = int.sub.wrap(v421,v439)
  v441:u64 = const() {"value":48}
  v442:u64 = int.mul.wrap(v440,v441)
  v443:u64 = int.add.wrap(v438,v442)
  v444:u64 = const() {"value":8}
  v445:u64 = int.add.wrap(v443,v444)
  v446:u64 = call(v412,v445) {"function":"f72"}
  v447:u64 = const() {"value":6}
  v448:bool = compare.eq(v446,v447)
  branch v448 b36(v410,v411,v412,v416,v417,v418,v422,v443) b37(v410,v411,v412,v416,v417,v418,v422,v443,v448)
block b36(v449:readbuf,v450:mutbuf,v451:mutbuf,v455:u64,v456:u64,v457:bool,v461:bool,v462:u64)
  v479:u64 = const() {"value":40}
  v480:u64 = int.add.wrap(v462,v479)
  v481:u64 = call(v451,v480) {"function":"f72"}
  v482:u64 = const() {"value":0}
  v483:bool = compare.eq(v481,v482)
  jump b37(v449,v450,v451,v455,v456,v457,v461,v462,v483)
block b37(v464:readbuf,v465:mutbuf,v466:mutbuf,v470:u64,v471:u64,v472:bool,v476:bool,v477:u64,v478:bool)
  v484:bool = const() {"value":true}
  v485:bool = select(v478,v484,v476)
  jump b38(v464,v465,v466,v470,v471,v472,v485,v477)
block b38(v486:readbuf,v487:mutbuf,v488:mutbuf,v492:u64,v493:u64,v494:bool,v498:bool,v499:u64)
  branch v498 b39(v486,v487,v488,v492,v493,v494,v499) b40(v486,v487,v488,v492,v493,v494)
block b39(v500:readbuf,v501:mutbuf,v502:mutbuf,v506:u64,v507:u64,v508:bool,v513:u64)
  v528:u64 = const() {"value":24}
  v529:u64 = int.add.wrap(v513,v528)
  v530:u64 = const() {"value":80}
  v531:u64 = call(v502,v530) {"function":"f72"}
  v532:u64 = call(v502,v529,v531) {"function":"f73"}
  v533:u64 = const() {"value":32}
  v534:u64 = int.add.wrap(v513,v533)
  v535:u64 = const() {"value":88}
  v536:u64 = call(v502,v535) {"function":"f72"}
  v537:u64 = call(v502,v534,v536) {"function":"f73"}
  v538:u64 = const() {"value":40}
  v539:u64 = int.add.wrap(v513,v538)
  v540:u64 = const() {"value":1}
  v541:u64 = call(v502,v539,v540) {"function":"f73"}
  jump b21(v500,v501,v502,v506,v507,v508)
block b40(v514:readbuf,v515:mutbuf,v516:mutbuf,v520:u64,v521:u64,v522:bool)
  v542:u64 = const() {"value":4}
  v543:u64 = const() {"value":80}
  v544:u64 = call(v516,v543) {"function":"f72"}
  v545:u64 = const() {"value":88}
  v546:u64 = call(v516,v545) {"function":"f72"}
  v547:u64 = call(v515,v516,v542,v544,v546) {"function":"f61"}
  jump b21(v514,v515,v516,v520,v521,v522)
block b47(v636:readbuf,v637:mutbuf,v638:mutbuf,v642:u64,v643:u64)
  v656:u64 = const() {"value":96}
  v657:u64 = call(v638,v656) {"function":"f72"}
  v658:u64 = const() {"value":0}
  v659:bool = compare.ne(v657,v658)
  jump b48(v636,v637,v638,v642,v643,v659)
block b48(v646:readbuf,v647:mutbuf,v648:mutbuf,v652:u64,v653:u64,v655:bool)
  branch v655 b49(v646,v647,v648) b50(v646,v647,v648,v652,v653)
block b49(v660:readbuf,v661:mutbuf,v662:mutbuf)
  v678:u64 = const() {"value":4294967293}
  v679:u32 = int.cast(v678) {"mode":"wrap"}
  ret(v679)
block b50(v669:readbuf,v670:mutbuf,v671:mutbuf,v675:u64,v676:u64)
  v680:u64 = const() {"value":0}
  v681:u64 = const() {"value":5208772604367785521}
  v682:u64 = call(v670,v680,v681) {"function":"f73"}
  v683:u64 = const() {"value":8}
  v684:u64 = call(v670,v683,v675) {"function":"f73"}
  v685:u64 = const() {"value":16}
  v686:u64 = call(v670,v685,v676) {"function":"f73"}
  v687:u64 = const() {"value":24}
  v688:u64 = const() {"value":72}
  v689:u64 = call(v671,v688) {"function":"f72"}
  v690:u64 = call(v670,v687,v689) {"function":"f73"}
  v691:u64 = const() {"value":32}
  v692:u64 = call(v671,v688) {"function":"f72"}
  v693:u64 = call(v670,v691,v692) {"function":"f73"}
  v694:u64 = const() {"value":40}
  v695:usize = buffer.len(v669)
  v696:u64 = int.cast(v695) {"mode":"wrap"}
  v697:u64 = call(v670,v694,v696) {"function":"f73"}
  v698:u64 = const() {"value":48}
  v699:u64 = const() {"value":1}
  v700:u64 = call(v670,v698,v699) {"function":"f73"}
  v701:u64 = const() {"value":56}
  v702:u64 = call(v670,v701,v680) {"function":"f73"}
  v703:u64 = call(v671,v688) {"function":"f72"}
  v704:u32 = int.cast(v703) {"mode":"wrap"}
  ret(v704)
end
fn f60(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  ret(v0)
end
fn f61(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":64}
  v6:u64 = call(v1,v5) {"function":"f72"}
  v7:u64 = const() {"value":56}
  v8:u64 = int.mul.wrap(v6,v7)
  v9:u64 = int.add.wrap(v5,v8)
  v10:u64 = const() {"value":1}
  v11:u64 = int.add.wrap(v6,v10)
  v12:u64 = call(v1,v5,v11) {"function":"f73"}
  v13:u64 = call(v0,v9,v2) {"function":"f73"}
  v14:u64 = const() {"value":8}
  v15:u64 = int.add.wrap(v9,v14)
  v16:u64 = const() {"value":18446744073709551615}
  v17:u64 = call(v0,v15,v16) {"function":"f73"}
  v18:u64 = const() {"value":16}
  v19:u64 = int.add.wrap(v9,v18)
  v20:u64 = call(v0,v19,v16) {"function":"f73"}
  v21:u64 = const() {"value":24}
  v22:u64 = int.add.wrap(v9,v21)
  v23:u64 = call(v0,v22,v3) {"function":"f73"}
  v24:u64 = const() {"value":32}
  v25:u64 = int.add.wrap(v9,v24)
  v26:u64 = call(v0,v25,v4) {"function":"f73"}
  v27:u64 = const() {"value":40}
  v28:u64 = int.add.wrap(v9,v27)
  v29:u64 = const() {"value":0}
  v30:u64 = call(v0,v28,v29) {"function":"f73"}
  v31:u64 = const() {"value":48}
  v32:u64 = int.add.wrap(v9,v31)
  v33:u64 = call(v0,v32,v29) {"function":"f73"}
  v34:u64 = const() {"value":96}
  v35:u64 = call(v1,v34) {"function":"f72"}
  v36:bool = compare.gt(v35,v29)
  branch v36 b1(v0,v1,v6,v9,v35) b9(v0,v1,v6)
block b1(v37:mutbuf,v38:mutbuf,v42:u64,v43:u64,v44:u64)
  v53:u64 = const() {"value":128}
  v54:u64 = const() {"value":1}
  v55:u64 = int.sub.wrap(v44,v54)
  v56:u64 = const() {"value":48}
  v57:u64 = int.mul.wrap(v55,v56)
  v58:u64 = int.add.wrap(v53,v57)
  v59:u64 = call(v38,v58) {"function":"f72"}
  v60:u64 = const() {"value":8}
  v61:u64 = int.add.wrap(v43,v60)
  v62:u64 = call(v37,v61,v59) {"function":"f73"}
  v63:u64 = const() {"value":64}
  v64:u64 = const() {"value":56}
  v65:u64 = int.mul.wrap(v59,v64)
  v66:u64 = int.add.wrap(v63,v65)
  v67:u64 = const() {"value":16}
  v68:u64 = int.add.wrap(v58,v67)
  v69:u64 = call(v38,v68) {"function":"f72"}
  v70:u64 = const() {"value":18446744073709551615}
  v71:bool = compare.eq(v69,v70)
  branch v71 b3(v37,v38,v42,v43,v58,v66) b4(v37,v38,v42,v43,v58,v66,v69)
block b3(v72:mutbuf,v73:mutbuf,v77:u64,v78:u64,v80:u64,v82:u64)
  v96:u64 = const() {"value":24}
  v97:u64 = int.add.wrap(v82,v96)
  v98:u64 = call(v72,v97,v77) {"function":"f73"}
  jump b5(v72,v73,v77,v78,v80,v82)
block b4(v84:mutbuf,v85:mutbuf,v89:u64,v90:u64,v92:u64,v94:u64,v95:u64)
  v99:u64 = const() {"value":64}
  v100:u64 = const() {"value":56}
  v101:u64 = int.mul.wrap(v95,v100)
  v102:u64 = int.add.wrap(v99,v101)
  v103:u64 = const() {"value":16}
  v104:u64 = int.add.wrap(v102,v103)
  v105:u64 = call(v84,v104,v89) {"function":"f73"}
  jump b5(v84,v85,v89,v90,v92,v94)
block b5(v106:mutbuf,v107:mutbuf,v111:u64,v112:u64,v114:u64,v116:u64)
  v118:u64 = const() {"value":16}
  v119:u64 = int.add.wrap(v114,v118)
  v120:u64 = call(v107,v119,v111) {"function":"f73"}
  v121:u64 = const() {"value":32}
  v122:u64 = int.add.wrap(v116,v121)
  v123:u64 = call(v106,v122) {"function":"f72"}
  v124:u64 = const() {"value":1}
  v125:u64 = int.add.wrap(v123,v124)
  v126:u64 = call(v106,v122,v125) {"function":"f73"}
  v127:u64 = const() {"value":8}
  v128:u64 = int.add.wrap(v114,v127)
  v129:u64 = call(v107,v128) {"function":"f72"}
  v130:u64 = const() {"value":6}
  v131:bool = compare.eq(v129,v130)
  branch v131 b6(v106,v107,v111,v112,v114) b9(v106,v107,v111)
block b6(v132:mutbuf,v133:mutbuf,v137:u64,v138:u64,v140:u64)
  v156:u64 = const() {"value":40}
  v157:u64 = int.add.wrap(v138,v156)
  v158:u64 = const() {"value":24}
  v159:u64 = int.add.wrap(v140,v158)
  v160:u64 = call(v133,v159) {"function":"f72"}
  v161:u64 = call(v132,v157,v160) {"function":"f73"}
  v162:u64 = const() {"value":48}
  v163:u64 = int.add.wrap(v138,v162)
  v164:u64 = const() {"value":32}
  v165:u64 = int.add.wrap(v140,v164)
  v166:u64 = call(v133,v165) {"function":"f72"}
  v167:u64 = call(v132,v163,v166) {"function":"f73"}
  v168:u64 = int.add.wrap(v140,v156)
  v169:u64 = const() {"value":0}
  v170:u64 = call(v133,v168,v169) {"function":"f73"}
  jump b9(v132,v133,v137)
block b9(v183:mutbuf,v184:mutbuf,v188:u64)
  ret(v188)
end
fn f62(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":0}
  v4:u64 = call(v2,v3) {"function":"f72"}
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = const() {"value":72}
  v8:u64 = call(v2,v7) {"function":"f72"}
  v9:bool = const() {"value":true}
  jump b1(v0,v1,v2,v6,v8,v9)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf,v13:u64,v14:u64,v15:bool)
  branch v15 b2(v10,v11,v12,v13,v14,v15) b3(v10,v11,v12,v13,v14)
block b2(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:bool)
  v28:u64 = call(v16,v19) {"function":"f71"}
  v29:u64 = const() {"value":4294967295}
  v30:u64 = bit.and(v28,v29)
  v31:u64 = const() {"value":32}
  v32:u64 = int.shr.checked(v28,v31)
  v33:u64 = const() {"value":1114112}
  v34:bool = compare.eq(v30,v33)
  branch v34 b4(v16,v17,v18,v32,v20) b5(v16,v17,v18,v32,v20,v21,v30)
block b3(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:u64,v26:u64)
  v61:u64 = const() {"value":0}
  v62:u64 = call(v24,v61,v25) {"function":"f73"}
  v63:u64 = const() {"value":80}
  v64:u64 = call(v24,v63,v26) {"function":"f73"}
  v65:u64 = const() {"value":88}
  v66:u64 = const() {"value":72}
  v67:u64 = call(v24,v66) {"function":"f72"}
  v68:u64 = int.sub.wrap(v67,v26)
  v69:u64 = call(v24,v65,v68) {"function":"f73"}
  ret(v61)
block b4(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:u64,v39:u64)
  v51:bool = const() {"value":false}
  jump b1(v35,v36,v37,v38,v39,v51)
block b5(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:bool,v50:u64)
  v52:u64 = call(v44,v45,v50) {"function":"f63"}
  jump b1(v43,v44,v45,v46,v47,v48)
end
fn f63(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":72}
  v4:u64 = call(v1,v3) {"function":"f72"}
  v5:u64 = const() {"value":128}
  v6:bool = compare.lt(v2,v5)
  branch v6 b1(v0,v1,v2,v4) b2(v0,v1,v2,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64)
  v15:usize = int.cast(v10) {"mode":"wrap"}
  v16:u8 = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store(v7,v15,v16)
  v17:u64 = const() {"value":1}
  v18:u64 = int.add.wrap(v10,v17)
  jump b9(v7,v8,v18)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v19:u64 = const() {"value":2048}
  v20:bool = compare.lt(v13,v19)
  branch v20 b3(v11,v12,v13,v14) b4(v11,v12,v13,v14)
block b3(v21:mutbuf,v22:mutbuf,v23:u64,v24:u64)
  v29:u64 = const() {"value":192}
  v30:u64 = const() {"value":6}
  v31:u64 = int.shr.checked(v23,v30)
  v32:u64 = bit.or(v29,v31)
  v33:usize = int.cast(v24) {"mode":"wrap"}
  v34:u8 = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store(v21,v33,v34)
  v35:u64 = const() {"value":1}
  v36:u64 = int.add.wrap(v24,v35)
  v37:u64 = const() {"value":128}
  v38:u64 = const() {"value":63}
  v39:u64 = bit.and(v23,v38)
  v40:u64 = bit.or(v37,v39)
  v41:usize = int.cast(v36) {"mode":"wrap"}
  v42:u8 = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store(v21,v41,v42)
  v43:u64 = const() {"value":2}
  v44:u64 = int.add.wrap(v24,v43)
  jump b9(v21,v22,v44)
block b4(v25:mutbuf,v26:mutbuf,v27:u64,v28:u64)
  v45:u64 = const() {"value":65536}
  v46:bool = compare.lt(v27,v45)
  branch v46 b5(v25,v26,v27,v28) b6(v25,v26,v27,v28)
block b5(v47:mutbuf,v48:mutbuf,v49:u64,v50:u64)
  v55:u64 = const() {"value":224}
  v56:u64 = const() {"value":12}
  v57:u64 = int.shr.checked(v49,v56)
  v58:u64 = bit.or(v55,v57)
  v59:usize = int.cast(v50) {"mode":"wrap"}
  v60:u8 = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store(v47,v59,v60)
  v61:u64 = const() {"value":1}
  v62:u64 = int.add.wrap(v50,v61)
  v63:u64 = const() {"value":128}
  v64:u64 = const() {"value":6}
  v65:u64 = int.shr.checked(v49,v64)
  v66:u64 = const() {"value":63}
  v67:u64 = bit.and(v65,v66)
  v68:u64 = bit.or(v63,v67)
  v69:usize = int.cast(v62) {"mode":"wrap"}
  v70:u8 = int.cast(v68) {"mode":"wrap"}
  _ = buffer.store(v47,v69,v70)
  v71:u64 = const() {"value":2}
  v72:u64 = int.add.wrap(v50,v71)
  v73:u64 = bit.and(v49,v66)
  v74:u64 = bit.or(v63,v73)
  v75:usize = int.cast(v72) {"mode":"wrap"}
  v76:u8 = int.cast(v74) {"mode":"wrap"}
  _ = buffer.store(v47,v75,v76)
  v77:u64 = const() {"value":3}
  v78:u64 = int.add.wrap(v50,v77)
  jump b9(v47,v48,v78)
block b6(v51:mutbuf,v52:mutbuf,v53:u64,v54:u64)
  v79:u64 = const() {"value":240}
  v80:u64 = const() {"value":18}
  v81:u64 = int.shr.checked(v53,v80)
  v82:u64 = bit.or(v79,v81)
  v83:usize = int.cast(v54) {"mode":"wrap"}
  v84:u8 = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store(v51,v83,v84)
  v85:u64 = const() {"value":1}
  v86:u64 = int.add.wrap(v54,v85)
  v87:u64 = const() {"value":128}
  v88:u64 = const() {"value":12}
  v89:u64 = int.shr.checked(v53,v88)
  v90:u64 = const() {"value":63}
  v91:u64 = bit.and(v89,v90)
  v92:u64 = bit.or(v87,v91)
  v93:usize = int.cast(v86) {"mode":"wrap"}
  v94:u8 = int.cast(v92) {"mode":"wrap"}
  _ = buffer.store(v51,v93,v94)
  v95:u64 = const() {"value":2}
  v96:u64 = int.add.wrap(v54,v95)
  v97:u64 = const() {"value":6}
  v98:u64 = int.shr.checked(v53,v97)
  v99:u64 = bit.and(v98,v90)
  v100:u64 = bit.or(v87,v99)
  v101:usize = int.cast(v96) {"mode":"wrap"}
  v102:u8 = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store(v51,v101,v102)
  v103:u64 = const() {"value":3}
  v104:u64 = int.add.wrap(v54,v103)
  v105:u64 = bit.and(v53,v90)
  v106:u64 = bit.or(v87,v105)
  v107:usize = int.cast(v104) {"mode":"wrap"}
  v108:u8 = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store(v51,v107,v108)
  v109:u64 = const() {"value":4}
  v110:u64 = int.add.wrap(v54,v109)
  jump b9(v51,v52,v110)
block b9(v119:mutbuf,v120:mutbuf,v122:u64)
  v123:u64 = const() {"value":72}
  v124:u64 = call(v120,v123,v122) {"function":"f73"}
  v125:u64 = const() {"value":0}
  ret(v125)
end
fn f64(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8388608}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":3}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":32}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v24,v27,v28) {"function":"f73"}
  v30:u64 = const() {"value":48}
  v31:u64 = call(v24,v30) {"function":"f72"}
  v32:u64 = const() {"value":56}
  v33:u64 = call(v24,v32) {"function":"f72"}
  v34:u64 = const() {"value":1}
  v35:bool = compare.lt(v31,v34)
  v36:u64 = const() {"value":1048576}
  v37:bool = compare.gt(v31,v36)
  v38:bool = bool.or(v35,v37)
  v39:u64 = const() {"value":128}
  v40:bool = compare.gt(v33,v39)
  v41:bool = bool.or(v38,v40)
  branch v41 b5(v22,v23,v24) b6(v22,v23,v24,v31,v33)
block b5(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v52:u64 = const() {"value":3}
  v53:u32 = int.cast(v52) {"mode":"wrap"}
  ret(v53)
block b6(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:u64,v51:u64)
  v54:usize = buffer.len(v49)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:u64 = const() {"value":128}
  v57:u64 = const() {"value":1}
  v58:u64 = int.add.wrap(v51,v57)
  v59:u64 = const() {"value":32}
  v60:u64 = int.mul.wrap(v58,v59)
  v61:u64 = int.add.wrap(v56,v60)
  v62:bool = compare.lt(v55,v61)
  branch v62 b7(v47,v48,v49) b8(v47,v48,v49,v50,v51)
block b7(v63:readbuf,v64:mutbuf,v65:mutbuf)
  v73:u64 = const() {"value":3}
  v74:u32 = int.cast(v73) {"mode":"wrap"}
  ret(v74)
block b8(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:u64,v72:u64)
  v75:usize = buffer.len(v68)
  v76:u64 = int.cast(v75) {"mode":"wrap"}
  v77:u64 = const() {"value":2}
  v78:u64 = int.shr.checked(v76,v77)
  v79:u64 = const() {"value":1}
  v80:u64 = int.add.wrap(v78,v79)
  v81:bool = compare.lt(v71,v80)
  v82:usize = buffer.len(v68)
  v83:u64 = int.cast(v82) {"mode":"wrap"}
  v84:u64 = int.shr.checked(v83,v77)
  v85:u64 = int.add.wrap(v84,v79)
  v86:u64 = select(v81,v71,v85)
  jump b9(v68,v69,v70,v71,v72,v86,v77)
block b9(v87:readbuf,v88:mutbuf,v89:mutbuf,v90:u64,v91:u64,v92:u64,v93:u64)
  v94:u64 = const() {"value":2}
  v95:u64 = int.mul.wrap(v92,v94)
  v96:bool = compare.lt(v93,v95)
  branch v96 b10(v87,v88,v89,v90,v91,v92,v93) b11(v87,v88,v89,v90,v91,v93)
block b10(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64)
  v111:u64 = const() {"value":2}
  v112:u64 = int.mul.wrap(v103,v111)
  jump b9(v97,v98,v99,v100,v101,v102,v112)
block b11(v104:readbuf,v105:mutbuf,v106:mutbuf,v107:u64,v108:u64,v110:u64)
  v113:usize = buffer.len(v105)
  v114:u64 = int.cast(v113) {"mode":"wrap"}
  v115:u64 = const() {"value":8}
  v116:u64 = int.mul.wrap(v110,v115)
  v117:bool = compare.lt(v114,v116)
  branch v117 b12(v104,v105,v106) b13(v104,v105,v106,v107,v108,v110)
block b12(v118:readbuf,v119:mutbuf,v120:mutbuf)
  v132:u64 = const() {"value":3}
  v133:u32 = int.cast(v132) {"mode":"wrap"}
  ret(v133)
block b13(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v131:u64)
  v134:u64 = const() {"value":0}
  jump b14(v125,v126,v127,v128,v129,v131,v134)
block b14(v135:readbuf,v136:mutbuf,v137:mutbuf,v138:u64,v139:u64,v141:u64,v142:u64)
  v143:u64 = const() {"value":8}
  v144:u64 = int.mul.wrap(v141,v143)
  v145:bool = compare.lt(v142,v144)
  branch v145 b15(v135,v136,v137,v138,v139,v141,v142) b16(v135,v136,v137,v138,v139,v141)
block b15(v146:readbuf,v147:mutbuf,v148:mutbuf,v149:u64,v150:u64,v152:u64,v153:u64)
  v162:u64 = const() {"value":0}
  v163:u64 = call(v147,v153,v162) {"function":"f73"}
  v164:u64 = const() {"value":8}
  v165:u64 = int.add.wrap(v153,v164)
  jump b14(v146,v147,v148,v149,v150,v152,v165)
block b16(v154:readbuf,v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v160:u64)
  v166:u64 = const() {"value":0}
  v167:u64 = call(v156,v166,v166) {"function":"f73"}
  v168:bool = const() {"value":true}
  v169:bool = const() {"value":false}
  jump b17(v154,v155,v156,v157,v158,v160,v166,v166,v168,v169)
block b17(v170:readbuf,v171:mutbuf,v172:mutbuf,v173:u64,v174:u64,v176:u64,v178:u64,v179:u64,v180:bool,v181:bool)
  v182:bool = const() {"value":true}
  branch v182 b18(v170,v171,v172,v173,v174,v176,v178,v179,v180,v181) b19(v170,v171,v172)
block b18(v183:readbuf,v184:mutbuf,v185:mutbuf,v186:u64,v187:u64,v189:u64,v191:u64,v192:u64,v193:bool,v194:bool)
  v207:u64 = const() {"value":0}
  v208:u64 = call(v185,v207) {"function":"f72"}
  v209:u64 = call(v183,v208) {"function":"f65"}
  v210:u64 = call(v185,v207,v209) {"function":"f73"}
  branch v194 b20(v183,v184,v185,v191,v209) b21(v183,v184,v185,v186,v187,v189,v191,v192,v193,v194,v209)
block b19(v195:readbuf,v196:mutbuf,v197:mutbuf)
  v1762:u64 = const() {"value":32}
  v1763:u64 = const() {"value":13}
  v1764:u64 = call(v197,v1762,v1763) {"function":"f73"}
  v1765:u64 = const() {"value":1}
  v1766:u32 = int.cast(v1765) {"mode":"wrap"}
  ret(v1766)
block b20(v211:readbuf,v212:mutbuf,v213:mutbuf,v219:u64,v223:u64)
  v237:usize = buffer.len(v211)
  v238:u64 = int.cast(v237) {"mode":"wrap"}
  v239:bool = compare.eq(v223,v238)
  branch v239 b22(v211,v212,v213,v219) b23(v211,v212,v213)
block b21(v224:readbuf,v225:mutbuf,v226:mutbuf,v227:u64,v228:u64,v230:u64,v232:u64,v233:u64,v234:bool,v235:bool,v236:u64)
  branch v234 b24(v224,v225,v226,v227,v228,v230,v232,v233,v235,v236) b25(v224,v225,v226,v227,v228,v230,v232,v233,v234,v235,v236)
block b22(v240:readbuf,v241:mutbuf,v242:mutbuf,v248:u64)
  v266:u64 = const() {"value":64}
  v267:u64 = call(v242,v266,v248) {"function":"f73"}
  v268:u64 = const() {"value":0}
  v269:u32 = int.cast(v268) {"mode":"wrap"}
  ret(v269)
block b23(v253:readbuf,v254:mutbuf,v255:mutbuf)
  v270:u64 = const() {"value":32}
  v271:u64 = const() {"value":12}
  v272:u64 = call(v255,v270,v271) {"function":"f73"}
  v273:u64 = const() {"value":1}
  v274:u32 = int.cast(v273) {"mode":"wrap"}
  ret(v274)
block b24(v275:readbuf,v276:mutbuf,v277:mutbuf,v278:u64,v279:u64,v281:u64,v283:u64,v284:u64,v286:bool,v287:u64)
  v301:usize = buffer.len(v275)
  v302:u64 = int.cast(v301) {"mode":"wrap"}
  v303:bool = compare.ge(v287,v302)
  branch v303 b26(v275,v276,v277) b27(v275,v276,v277,v278,v279,v281,v283,v284,v286,v287)
block b25(v288:readbuf,v289:mutbuf,v290:mutbuf,v291:u64,v292:u64,v294:u64,v296:u64,v297:u64,v298:bool,v299:bool,v300:u64)
  v617:u64 = const() {"value":0}
  v618:bool = compare.eq(v297,v617)
  branch v618 b43(v288,v289,v290) b44(v288,v289,v290,v291,v292,v294,v296,v297,v298,v299,v300)
block b26(v304:readbuf,v305:mutbuf,v306:mutbuf)
  v330:u64 = const() {"value":32}
  v331:u64 = const() {"value":9}
  v332:u64 = call(v306,v330,v331) {"function":"f73"}
  v333:u64 = const() {"value":1}
  v334:u32 = int.cast(v333) {"mode":"wrap"}
  ret(v334)
block b27(v317:readbuf,v318:mutbuf,v319:mutbuf,v320:u64,v321:u64,v323:u64,v325:u64,v326:u64,v328:bool,v329:u64)
  v335:u64 = const() {"value":1}
  v336:u64 = int.add.wrap(v325,v335)
  v337:bool = compare.gt(v336,v320)
  v338:bool = compare.gt(v326,v321)
  v339:bool = bool.or(v337,v338)
  branch v339 b28(v317,v318,v319) b29(v317,v318,v319,v320,v321,v323,v336,v326,v328,v329)
block b28(v340:readbuf,v341:mutbuf,v342:mutbuf)
  v366:u64 = const() {"value":2}
  v367:u32 = int.cast(v366) {"mode":"wrap"}
  ret(v367)
block b29(v353:readbuf,v354:mutbuf,v355:mutbuf,v356:u64,v357:u64,v359:u64,v361:u64,v362:u64,v364:bool,v365:u64)
  v368:usize = int.cast(v365) {"mode":"wrap"}
  v369:u8 = buffer.load(v353,v368)
  v370:u64 = int.cast(v369) {"mode":"wrap"}
  v371:u64 = const() {"value":91}
  v372:bool = compare.eq(v370,v371)
  v373:u64 = const() {"value":123}
  v374:bool = compare.eq(v370,v373)
  v375:bool = bool.or(v372,v374)
  branch v375 b30(v353,v354,v355,v356,v357,v359,v361,v362,v364,v365,v370) b31(v353,v354,v355,v356,v357,v359,v361,v362,v364,v365,v370)
block b30(v376:readbuf,v377:mutbuf,v378:mutbuf,v379:u64,v380:u64,v382:u64,v384:u64,v385:u64,v387:bool,v388:u64,v389:u64)
  v404:u64 = const() {"value":128}
  v405:u64 = const() {"value":32}
  v406:u64 = int.mul.wrap(v385,v405)
  v407:u64 = int.add.wrap(v404,v406)
  v408:u64 = const() {"value":91}
  v409:bool = compare.eq(v389,v408)
  v410:u64 = const() {"value":1}
  v411:u64 = const() {"value":2}
  v412:u64 = select(v409,v410,v411)
  v413:u64 = call(v378,v407,v412) {"function":"f73"}
  v414:u64 = const() {"value":8}
  v415:u64 = int.add.wrap(v407,v414)
  v416:u64 = const() {"value":0}
  v417:u64 = call(v378,v415,v416) {"function":"f73"}
  v418:u64 = const() {"value":16}
  v419:u64 = int.add.wrap(v407,v418)
  v420:u64 = int.add.wrap(v388,v410)
  v421:u64 = call(v378,v419,v420) {"function":"f73"}
  v422:u64 = int.add.wrap(v385,v410)
  v423:u64 = call(v378,v416,v420) {"function":"f73"}
  jump b42(v376,v377,v378,v379,v380,v382,v384,v422,v387)
block b31(v390:readbuf,v391:mutbuf,v392:mutbuf,v393:u64,v394:u64,v396:u64,v398:u64,v399:u64,v401:bool,v402:u64,v403:u64)
  v424:u64 = const() {"value":34}
  v425:bool = compare.eq(v403,v424)
  branch v425 b32(v390,v391,v392,v393,v394,v396,v398,v399,v401) b33(v390,v391,v392,v393,v394,v396,v398,v399,v401,v402)
block b32(v426:readbuf,v427:mutbuf,v428:mutbuf,v429:u64,v430:u64,v432:u64,v434:u64,v435:u64,v437:bool)
  v454:u64 = call(v426,v428) {"function":"f67"}
  v455:u64 = const() {"value":0}
  v456:bool = compare.ne(v454,v455)
  branch v456 b34(v426,v427,v428) b38(v426,v427,v428,v429,v430,v432,v434,v435,v437)
block b33(v440:readbuf,v441:mutbuf,v442:mutbuf,v443:u64,v444:u64,v446:u64,v448:u64,v449:u64,v451:bool,v452:u64)
  v489:u64 = call(v440,v452) {"function":"f66"}
  v490:u64 = const() {"value":4294967295}
  v491:bool = compare.eq(v489,v490)
  branch v491 b36(v440,v441,v442) b37(v440,v441,v442,v443,v444,v446,v448,v449,v451,v489)
block b34(v457:readbuf,v458:mutbuf,v459:mutbuf)
  v487:u64 = const() {"value":1}
  v488:u32 = int.cast(v487) {"mode":"wrap"}
  ret(v488)
block b36(v492:readbuf,v493:mutbuf,v494:mutbuf)
  v522:u64 = const() {"value":32}
  v523:u64 = const() {"value":10}
  v524:u64 = call(v494,v522,v523) {"function":"f73"}
  v525:u64 = const() {"value":1}
  v526:u32 = int.cast(v525) {"mode":"wrap"}
  ret(v526)
block b37(v507:readbuf,v508:mutbuf,v509:mutbuf,v510:u64,v511:u64,v513:u64,v515:u64,v516:u64,v518:bool,v521:u64)
  v527:u64 = const() {"value":0}
  v528:u64 = call(v509,v527,v521) {"function":"f73"}
  jump b38(v507,v508,v509,v510,v511,v513,v515,v516,v518)
block b38(v529:readbuf,v530:mutbuf,v531:mutbuf,v532:u64,v533:u64,v535:u64,v537:u64,v538:u64,v540:bool)
  v544:u64 = const() {"value":0}
  v545:bool = compare.eq(v538,v544)
  branch v545 b39(v529,v530,v531,v532,v533,v535,v537,v538) b40(v529,v530,v531,v532,v533,v535,v537,v538,v540)
block b39(v546:readbuf,v547:mutbuf,v548:mutbuf,v549:u64,v550:u64,v552:u64,v554:u64,v555:u64)
  v576:bool = const() {"value":true}
  jump b42(v546,v547,v548,v549,v550,v552,v554,v555,v576)
block b40(v561:readbuf,v562:mutbuf,v563:mutbuf,v564:u64,v565:u64,v567:u64,v569:u64,v570:u64,v572:bool)
  v577:u64 = const() {"value":128}
  v578:u64 = const() {"value":1}
  v579:u64 = int.sub.wrap(v570,v578)
  v580:u64 = const() {"value":32}
  v581:u64 = int.mul.wrap(v579,v580)
  v582:u64 = int.add.wrap(v577,v581)
  v583:u64 = const() {"value":8}
  v584:u64 = int.add.wrap(v582,v583)
  v585:u64 = const() {"value":5}
  v586:u64 = call(v563,v584,v585) {"function":"f73"}
  jump b42(v561,v562,v563,v564,v565,v567,v569,v570,v572)
block b42(v602:readbuf,v603:mutbuf,v604:mutbuf,v605:u64,v606:u64,v608:u64,v610:u64,v611:u64,v613:bool)
  v616:bool = const() {"value":false}
  jump b17(v602,v603,v604,v605,v606,v608,v610,v611,v616,v613)
block b43(v619:readbuf,v620:mutbuf,v621:mutbuf)
  v645:u64 = const() {"value":32}
  v646:u64 = const() {"value":13}
  v647:u64 = call(v621,v645,v646) {"function":"f73"}
  v648:u64 = const() {"value":1}
  v649:u32 = int.cast(v648) {"mode":"wrap"}
  ret(v649)
block b44(v632:readbuf,v633:mutbuf,v634:mutbuf,v635:u64,v636:u64,v638:u64,v640:u64,v641:u64,v642:bool,v643:bool,v644:u64)
  v650:u64 = const() {"value":128}
  v651:u64 = const() {"value":1}
  v652:u64 = int.sub.wrap(v641,v651)
  v653:u64 = const() {"value":32}
  v654:u64 = int.mul.wrap(v652,v653)
  v655:u64 = int.add.wrap(v650,v654)
  v656:u64 = call(v634,v655) {"function":"f72"}
  v657:u64 = const() {"value":8}
  v658:u64 = int.add.wrap(v655,v657)
  v659:u64 = call(v634,v658) {"function":"f72"}
  v660:u64 = const() {"value":256}
  v661:usize = buffer.len(v632)
  v662:u64 = int.cast(v661) {"mode":"wrap"}
  v663:bool = compare.lt(v644,v662)
  branch v663 b45(v632,v633,v634,v635,v636,v638,v640,v641,v642,v643,v644,v655,v656,v659) b47(v632,v633,v634,v635,v636,v638,v640,v641,v642,v643,v644,v655,v656,v659,v660)
block b45(v664:readbuf,v665:mutbuf,v666:mutbuf,v667:u64,v668:u64,v670:u64,v672:u64,v673:u64,v674:bool,v675:bool,v676:u64,v677:u64,v678:u64,v679:u64)
  v698:usize = int.cast(v676) {"mode":"wrap"}
  v699:u8 = buffer.load(v664,v698)
  v700:u64 = int.cast(v699) {"mode":"wrap"}
  jump b47(v664,v665,v666,v667,v668,v670,v672,v673,v674,v675,v676,v677,v678,v679,v700)
block b47(v701:readbuf,v702:mutbuf,v703:mutbuf,v704:u64,v705:u64,v707:u64,v709:u64,v710:u64,v711:bool,v712:bool,v713:u64,v714:u64,v715:u64,v716:u64,v717:u64)
  v718:bool = const() {"value":false}
  v719:u64 = const() {"value":1}
  v720:bool = compare.eq(v715,v719)
  branch v720 b48(v701,v702,v703,v704,v705,v707,v709,v710,v711,v712,v713,v714,v716,v717,v718) b49(v701,v702,v703,v704,v705,v707,v709,v710,v711,v712,v713,v714,v716,v717,v718)
block b48(v721:readbuf,v722:mutbuf,v723:mutbuf,v724:u64,v725:u64,v727:u64,v729:u64,v730:u64,v731:bool,v732:bool,v733:u64,v734:u64,v736:u64,v737:u64,v738:bool)
  v757:u64 = const() {"value":0}
  v758:bool = compare.eq(v736,v757)
  v759:u64 = const() {"value":1}
  v760:bool = compare.eq(v736,v759)
  v761:bool = bool.or(v758,v760)
  branch v761 b50(v721,v722,v723,v724,v725,v727,v729,v730,v731,v732,v733,v734,v736,v737,v738) b51(v721,v722,v723,v724,v725,v727,v729,v730,v731,v732,v733,v734,v736,v737,v738)
block b49(v739:readbuf,v740:mutbuf,v741:mutbuf,v742:u64,v743:u64,v745:u64,v747:u64,v748:u64,v749:bool,v750:bool,v751:u64,v752:u64,v754:u64,v755:u64,v756:bool)
  v1031:u64 = const() {"value":0}
  v1032:bool = compare.eq(v754,v1031)
  v1033:u64 = const() {"value":1}
  v1034:bool = compare.eq(v754,v1033)
  v1035:bool = bool.or(v1032,v1034)
  branch v1035 b63(v739,v740,v741,v742,v743,v745,v747,v748,v749,v750,v751,v752,v754,v755,v756) b64(v739,v740,v741,v742,v743,v745,v747,v748,v749,v750,v751,v752,v754,v755,v756)
block b50(v762:readbuf,v763:mutbuf,v764:mutbuf,v765:u64,v766:u64,v768:u64,v770:u64,v771:u64,v772:bool,v773:bool,v774:u64,v775:u64,v777:u64,v778:u64,v779:bool)
  v798:u64 = const() {"value":0}
  v799:bool = compare.eq(v777,v798)
  v800:u64 = const() {"value":93}
  v801:bool = compare.eq(v778,v800)
  v802:bool = bool.and(v799,v801)
  branch v802 b52(v762,v763,v764,v765,v766,v768,v770,v771,v772,v773,v774) b53(v762,v763,v764,v765,v766,v768,v770,v771,v773,v774,v775,v779)
block b51(v780:readbuf,v781:mutbuf,v782:mutbuf,v783:u64,v784:u64,v786:u64,v788:u64,v789:u64,v790:bool,v791:bool,v792:u64,v793:u64,v795:u64,v796:u64,v797:bool)
  v863:u64 = const() {"value":5}
  v864:bool = compare.ne(v795,v863)
  branch v864 b55(v780,v781,v782) b56(v780,v781,v782,v783,v784,v786,v788,v789,v790,v791,v792,v793,v796,v797)
block b52(v803:readbuf,v804:mutbuf,v805:mutbuf,v806:u64,v807:u64,v809:u64,v811:u64,v812:u64,v813:bool,v814:bool,v815:u64)
  v839:bool = const() {"value":true}
  jump b90(v803,v804,v805,v806,v807,v809,v811,v812,v813,v814,v815,v839)
block b53(v821:readbuf,v822:mutbuf,v823:mutbuf,v824:u64,v825:u64,v827:u64,v829:u64,v830:u64,v832:bool,v833:u64,v834:u64,v838:bool)
  v840:u64 = const() {"value":8}
  v841:u64 = int.add.wrap(v834,v840)
  v842:u64 = const() {"value":4}
  v843:u64 = call(v823,v841,v842) {"function":"f73"}
  v844:bool = const() {"value":true}
  jump b90(v821,v822,v823,v824,v825,v827,v829,v830,v844,v832,v833,v838)
block b55(v865:readbuf,v866:mutbuf,v867:mutbuf)
  v901:u64 = const() {"value":32}
  v902:u64 = const() {"value":15}
  v903:u64 = call(v867,v901,v902) {"function":"f73"}
  v904:u64 = const() {"value":1}
  v905:u32 = int.cast(v904) {"mode":"wrap"}
  ret(v905)
block b56(v883:readbuf,v884:mutbuf,v885:mutbuf,v886:u64,v887:u64,v889:u64,v891:u64,v892:u64,v893:bool,v894:bool,v895:u64,v896:u64,v899:u64,v900:bool)
  v906:u64 = const() {"value":44}
  v907:bool = compare.eq(v899,v906)
  branch v907 b57(v883,v884,v885,v886,v887,v889,v891,v892,v893,v894,v895,v896,v900) b58(v883,v884,v885,v886,v887,v889,v891,v892,v893,v894,v895,v899)
block b57(v908:readbuf,v909:mutbuf,v910:mutbuf,v911:u64,v912:u64,v914:u64,v916:u64,v917:u64,v918:bool,v919:bool,v920:u64,v921:u64,v925:bool)
  v944:u64 = const() {"value":0}
  v945:u64 = const() {"value":1}
  v946:u64 = int.add.wrap(v920,v945)
  v947:u64 = call(v910,v944,v946) {"function":"f73"}
  v948:u64 = const() {"value":8}
  v949:u64 = int.add.wrap(v921,v948)
  v950:u64 = call(v910,v949,v945) {"function":"f73"}
  jump b90(v908,v909,v910,v911,v912,v914,v916,v917,v918,v919,v920,v925)
block b58(v926:readbuf,v927:mutbuf,v928:mutbuf,v929:u64,v930:u64,v932:u64,v934:u64,v935:u64,v936:bool,v937:bool,v938:u64,v942:u64)
  v951:u64 = const() {"value":93}
  v952:bool = compare.eq(v942,v951)
  branch v952 b59(v926,v927,v928,v929,v930,v932,v934,v935,v936,v937,v938) b60(v926,v927,v928)
block b59(v953:readbuf,v954:mutbuf,v955:mutbuf,v956:u64,v957:u64,v959:u64,v961:u64,v962:u64,v963:bool,v964:bool,v965:u64)
  v989:bool = const() {"value":true}
  jump b90(v953,v954,v955,v956,v957,v959,v961,v962,v963,v964,v965,v989)
block b60(v971:readbuf,v972:mutbuf,v973:mutbuf)
  v990:u64 = const() {"value":32}
  v991:u64 = const() {"value":14}
  v992:u64 = call(v973,v990,v991) {"function":"f73"}
  v993:u64 = const() {"value":1}
  v994:u32 = int.cast(v993) {"mode":"wrap"}
  ret(v994)
block b63(v1036:readbuf,v1037:mutbuf,v1038:mutbuf,v1039:u64,v1040:u64,v1042:u64,v1044:u64,v1045:u64,v1046:bool,v1047:bool,v1048:u64,v1049:u64,v1051:u64,v1052:u64,v1053:bool)
  v1072:u64 = const() {"value":0}
  v1073:bool = compare.eq(v1051,v1072)
  v1074:u64 = const() {"value":125}
  v1075:bool = compare.eq(v1052,v1074)
  v1076:bool = bool.and(v1073,v1075)
  branch v1076 b65(v1036,v1037,v1038,v1039,v1040,v1042,v1044,v1045,v1046,v1047,v1048) b66(v1036,v1037,v1038,v1039,v1040,v1042,v1044,v1045,v1046,v1047,v1048,v1049,v1052,v1053)
block b64(v1054:readbuf,v1055:mutbuf,v1056:mutbuf,v1057:u64,v1058:u64,v1060:u64,v1062:u64,v1063:u64,v1064:bool,v1065:bool,v1066:u64,v1067:u64,v1069:u64,v1070:u64,v1071:bool)
  v1269:u64 = const() {"value":2}
  v1270:bool = compare.eq(v1069,v1269)
  branch v1270 b74(v1054,v1055,v1056,v1057,v1058,v1060,v1062,v1063,v1064,v1065,v1066,v1067,v1070,v1071) b75(v1054,v1055,v1056,v1057,v1058,v1060,v1062,v1063,v1064,v1065,v1066,v1067,v1069,v1070,v1071)
block b65(v1077:readbuf,v1078:mutbuf,v1079:mutbuf,v1080:u64,v1081:u64,v1083:u64,v1085:u64,v1086:u64,v1087:bool,v1088:bool,v1089:u64)
  v1113:bool = const() {"value":true}
  jump b90(v1077,v1078,v1079,v1080,v1081,v1083,v1085,v1086,v1087,v1088,v1089,v1113)
block b66(v1095:readbuf,v1096:mutbuf,v1097:mutbuf,v1098:u64,v1099:u64,v1101:u64,v1103:u64,v1104:u64,v1105:bool,v1106:bool,v1107:u64,v1108:u64,v1111:u64,v1112:bool)
  v1114:u64 = const() {"value":34}
  v1115:bool = compare.ne(v1111,v1114)
  branch v1115 b67(v1095,v1096,v1097) b68(v1095,v1096,v1097,v1098,v1099,v1101,v1103,v1104,v1105,v1106,v1107,v1108,v1112)
block b67(v1116:readbuf,v1117:mutbuf,v1118:mutbuf)
  v1152:u64 = const() {"value":32}
  v1153:u64 = const() {"value":16}
  v1154:u64 = call(v1118,v1152,v1153) {"function":"f73"}
  v1155:u64 = const() {"value":1}
  v1156:u32 = int.cast(v1155) {"mode":"wrap"}
  ret(v1156)
block b68(v1134:readbuf,v1135:mutbuf,v1136:mutbuf,v1137:u64,v1138:u64,v1140:u64,v1142:u64,v1143:u64,v1144:bool,v1145:bool,v1146:u64,v1147:u64,v1151:bool)
  v1157:u64 = call(v1134,v1136) {"function":"f67"}
  v1158:u64 = const() {"value":0}
  v1159:bool = compare.ne(v1157,v1158)
  branch v1159 b69(v1134,v1135,v1136) b70(v1134,v1135,v1136,v1137,v1138,v1140,v1142,v1143,v1144,v1145,v1146,v1147,v1151)
block b69(v1160:readbuf,v1161:mutbuf,v1162:mutbuf)
  v1198:u64 = const() {"value":1}
  v1199:u32 = int.cast(v1198) {"mode":"wrap"}
  ret(v1199)
block b70(v1179:readbuf,v1180:mutbuf,v1181:mutbuf,v1182:u64,v1183:u64,v1185:u64,v1187:u64,v1188:u64,v1189:bool,v1190:bool,v1191:u64,v1192:u64,v1196:bool)
  v1200:u64 = const() {"value":16}
  v1201:u64 = int.add.wrap(v1192,v1200)
  v1202:u64 = call(v1181,v1201) {"function":"f72"}
  v1203:u64 = const() {"value":1}
  v1204:u64 = int.add.wrap(v1191,v1203)
  v1205:u64 = call(v1179,v1180,v1181,v1185,v1202,v1204) {"function":"f68"}
  v1206:u64 = const() {"value":0}
  v1207:bool = compare.ne(v1205,v1206)
  branch v1207 b71(v1179,v1180,v1181,v1205) b72(v1179,v1180,v1181,v1182,v1183,v1185,v1187,v1188,v1189,v1190,v1191,v1192,v1196)
block b71(v1208:readbuf,v1209:mutbuf,v1210:mutbuf,v1226:u64)
  v1246:u32 = int.cast(v1226) {"mode":"wrap"}
  ret(v1246)
block b72(v1227:readbuf,v1228:mutbuf,v1229:mutbuf,v1230:u64,v1231:u64,v1233:u64,v1235:u64,v1236:u64,v1237:bool,v1238:bool,v1239:u64,v1240:u64,v1244:bool)
  v1247:u64 = const() {"value":8}
  v1248:u64 = int.add.wrap(v1240,v1247)
  v1249:u64 = const() {"value":2}
  v1250:u64 = call(v1229,v1248,v1249) {"function":"f73"}
  jump b90(v1227,v1228,v1229,v1230,v1231,v1233,v1235,v1236,v1237,v1238,v1239,v1244)
block b74(v1271:readbuf,v1272:mutbuf,v1273:mutbuf,v1274:u64,v1275:u64,v1277:u64,v1279:u64,v1280:u64,v1281:bool,v1282:bool,v1283:u64,v1284:u64,v1287:u64,v1288:bool)
  v1307:u64 = const() {"value":58}
  v1308:bool = compare.ne(v1287,v1307)
  branch v1308 b76(v1271,v1272,v1273) b77(v1271,v1272,v1273,v1274,v1275,v1277,v1279,v1280,v1281,v1282,v1283,v1284,v1288)
block b75(v1289:readbuf,v1290:mutbuf,v1291:mutbuf,v1292:u64,v1293:u64,v1295:u64,v1297:u64,v1298:u64,v1299:bool,v1300:bool,v1301:u64,v1302:u64,v1304:u64,v1305:u64,v1306:bool)
  v1358:u64 = const() {"value":3}
  v1359:bool = compare.eq(v1304,v1358)
  branch v1359 b78(v1289,v1290,v1291,v1292,v1293,v1295,v1297,v1298,v1300,v1301,v1302,v1306) b79(v1289,v1290,v1291,v1292,v1293,v1295,v1297,v1298,v1299,v1300,v1301,v1302,v1304,v1305,v1306)
block b76(v1309:readbuf,v1310:mutbuf,v1311:mutbuf)
  v1345:u64 = const() {"value":32}
  v1346:u64 = const() {"value":17}
  v1347:u64 = call(v1311,v1345,v1346) {"function":"f73"}
  v1348:u64 = const() {"value":1}
  v1349:u32 = int.cast(v1348) {"mode":"wrap"}
  ret(v1349)
block b77(v1327:readbuf,v1328:mutbuf,v1329:mutbuf,v1330:u64,v1331:u64,v1333:u64,v1335:u64,v1336:u64,v1337:bool,v1338:bool,v1339:u64,v1340:u64,v1344:bool)
  v1350:u64 = const() {"value":0}
  v1351:u64 = const() {"value":1}
  v1352:u64 = int.add.wrap(v1339,v1351)
  v1353:u64 = call(v1329,v1350,v1352) {"function":"f73"}
  v1354:u64 = const() {"value":8}
  v1355:u64 = int.add.wrap(v1340,v1354)
  v1356:u64 = const() {"value":3}
  v1357:u64 = call(v1329,v1355,v1356) {"function":"f73"}
  jump b90(v1327,v1328,v1329,v1330,v1331,v1333,v1335,v1336,v1337,v1338,v1339,v1344)
block b78(v1360:readbuf,v1361:mutbuf,v1362:mutbuf,v1363:u64,v1364:u64,v1366:u64,v1368:u64,v1369:u64,v1371:bool,v1372:u64,v1373:u64,v1377:bool)
  v1396:u64 = const() {"value":8}
  v1397:u64 = int.add.wrap(v1373,v1396)
  v1398:u64 = const() {"value":4}
  v1399:u64 = call(v1362,v1397,v1398) {"function":"f73"}
  v1400:bool = const() {"value":true}
  jump b90(v1360,v1361,v1362,v1363,v1364,v1366,v1368,v1369,v1400,v1371,v1372,v1377)
block b79(v1378:readbuf,v1379:mutbuf,v1380:mutbuf,v1381:u64,v1382:u64,v1384:u64,v1386:u64,v1387:u64,v1388:bool,v1389:bool,v1390:u64,v1391:u64,v1393:u64,v1394:u64,v1395:bool)
  v1401:u64 = const() {"value":5}
  v1402:bool = compare.ne(v1393,v1401)
  branch v1402 b80(v1378,v1379,v1380) b81(v1378,v1379,v1380,v1381,v1382,v1384,v1386,v1387,v1388,v1389,v1390,v1391,v1394,v1395)
block b80(v1403:readbuf,v1404:mutbuf,v1405:mutbuf)
  v1439:u64 = const() {"value":32}
  v1440:u64 = const() {"value":19}
  v1441:u64 = call(v1405,v1439,v1440) {"function":"f73"}
  v1442:u64 = const() {"value":1}
  v1443:u32 = int.cast(v1442) {"mode":"wrap"}
  ret(v1443)
block b81(v1421:readbuf,v1422:mutbuf,v1423:mutbuf,v1424:u64,v1425:u64,v1427:u64,v1429:u64,v1430:u64,v1431:bool,v1432:bool,v1433:u64,v1434:u64,v1437:u64,v1438:bool)
  v1444:u64 = const() {"value":44}
  v1445:bool = compare.eq(v1437,v1444)
  branch v1445 b82(v1421,v1422,v1423,v1424,v1425,v1427,v1429,v1430,v1431,v1432,v1433,v1434,v1438) b83(v1421,v1422,v1423,v1424,v1425,v1427,v1429,v1430,v1431,v1432,v1433,v1437)
block b82(v1446:readbuf,v1447:mutbuf,v1448:mutbuf,v1449:u64,v1450:u64,v1452:u64,v1454:u64,v1455:u64,v1456:bool,v1457:bool,v1458:u64,v1459:u64,v1463:bool)
  v1482:u64 = const() {"value":0}
  v1483:u64 = const() {"value":1}
  v1484:u64 = int.add.wrap(v1458,v1483)
  v1485:u64 = call(v1448,v1482,v1484) {"function":"f73"}
  v1486:u64 = const() {"value":8}
  v1487:u64 = int.add.wrap(v1459,v1486)
  v1488:u64 = call(v1448,v1487,v1483) {"function":"f73"}
  jump b90(v1446,v1447,v1448,v1449,v1450,v1452,v1454,v1455,v1456,v1457,v1458,v1463)
block b83(v1464:readbuf,v1465:mutbuf,v1466:mutbuf,v1467:u64,v1468:u64,v1470:u64,v1472:u64,v1473:u64,v1474:bool,v1475:bool,v1476:u64,v1480:u64)
  v1489:u64 = const() {"value":125}
  v1490:bool = compare.eq(v1480,v1489)
  branch v1490 b84(v1464,v1465,v1466,v1467,v1468,v1470,v1472,v1473,v1474,v1475,v1476) b85(v1464,v1465,v1466)
block b84(v1491:readbuf,v1492:mutbuf,v1493:mutbuf,v1494:u64,v1495:u64,v1497:u64,v1499:u64,v1500:u64,v1501:bool,v1502:bool,v1503:u64)
  v1527:bool = const() {"value":true}
  jump b90(v1491,v1492,v1493,v1494,v1495,v1497,v1499,v1500,v1501,v1502,v1503,v1527)
block b85(v1509:readbuf,v1510:mutbuf,v1511:mutbuf)
  v1528:u64 = const() {"value":32}
  v1529:u64 = const() {"value":18}
  v1530:u64 = call(v1511,v1528,v1529) {"function":"f73"}
  v1531:u64 = const() {"value":1}
  v1532:u32 = int.cast(v1531) {"mode":"wrap"}
  ret(v1532)
block b90(v1605:readbuf,v1606:mutbuf,v1607:mutbuf,v1608:u64,v1609:u64,v1611:u64,v1613:u64,v1614:u64,v1615:bool,v1616:bool,v1617:u64,v1622:bool)
  branch v1622 b91(v1605,v1606,v1607,v1608,v1609,v1611,v1613,v1614,v1615,v1616,v1617) b17(v1605,v1606,v1607,v1608,v1609,v1611,v1613,v1614,v1615,v1616)
block b91(v1623:readbuf,v1624:mutbuf,v1625:mutbuf,v1626:u64,v1627:u64,v1629:u64,v1631:u64,v1632:u64,v1633:bool,v1634:bool,v1635:u64)
  v1659:u64 = const() {"value":0}
  v1660:u64 = const() {"value":1}
  v1661:u64 = int.add.wrap(v1635,v1660)
  v1662:u64 = call(v1625,v1659,v1661) {"function":"f73"}
  v1663:u64 = int.sub.wrap(v1632,v1660)
  v1664:bool = compare.eq(v1663,v1659)
  branch v1664 b93(v1623,v1624,v1625,v1626,v1627,v1629,v1631,v1663,v1633) b94(v1623,v1624,v1625,v1626,v1627,v1629,v1631,v1663,v1633,v1634)
block b93(v1665:readbuf,v1666:mutbuf,v1667:mutbuf,v1668:u64,v1669:u64,v1671:u64,v1673:u64,v1674:u64,v1675:bool)
  v1701:bool = const() {"value":true}
  jump b17(v1665,v1666,v1667,v1668,v1669,v1671,v1673,v1674,v1675,v1701)
block b94(v1683:readbuf,v1684:mutbuf,v1685:mutbuf,v1686:u64,v1687:u64,v1689:u64,v1691:u64,v1692:u64,v1693:bool,v1694:bool)
  v1702:u64 = const() {"value":128}
  v1703:u64 = const() {"value":1}
  v1704:u64 = int.sub.wrap(v1692,v1703)
  v1705:u64 = const() {"value":32}
  v1706:u64 = int.mul.wrap(v1704,v1705)
  v1707:u64 = int.add.wrap(v1702,v1706)
  v1708:u64 = const() {"value":8}
  v1709:u64 = int.add.wrap(v1707,v1708)
  v1710:u64 = const() {"value":5}
  v1711:u64 = call(v1685,v1709,v1710) {"function":"f73"}
  jump b17(v1683,v1684,v1685,v1686,v1687,v1689,v1691,v1692,v1693,v1694)
end
fn f65(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:bool = const() {"value":true}
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:u64,v5:bool)
  branch v5 b2(v3,v4,v5) b3(v3,v4,v5,v5)
block b2(v6:readbuf,v7:u64,v8:bool)
  v14:usize = buffer.len(v6)
  v15:u64 = int.cast(v14) {"mode":"wrap"}
  v16:bool = compare.lt(v7,v15)
  jump b3(v6,v7,v8,v16)
block b3(v10:readbuf,v11:u64,v12:bool,v13:bool)
  branch v13 b4(v10,v11,v12) b5(v10,v11)
block b4(v17:readbuf,v18:u64,v19:bool)
  v23:usize = int.cast(v18) {"mode":"wrap"}
  v24:u8 = buffer.load(v17,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":32}
  v27:bool = compare.eq(v25,v26)
  v28:u64 = const() {"value":9}
  v29:bool = compare.eq(v25,v28)
  v30:bool = bool.or(v27,v29)
  v31:u64 = const() {"value":10}
  v32:bool = compare.eq(v25,v31)
  v33:bool = bool.or(v30,v32)
  v34:u64 = const() {"value":13}
  v35:bool = compare.eq(v25,v34)
  v36:bool = bool.or(v33,v35)
  branch v36 b6(v17,v18,v19) b7(v17,v18)
block b5(v20:readbuf,v21:u64)
  ret(v21)
block b6(v37:readbuf,v38:u64,v39:bool)
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v38,v45)
  jump b1(v37,v46,v39)
block b7(v41:readbuf,v42:u64)
  v47:bool = const() {"value":false}
  jump b1(v41,v42,v47)
end
fn f66(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:u64 = int.sub.wrap(v3,v1)
  v5:u64 = const() {"value":4}
  v6:bool = compare.ge(v4,v5)
  branch v6 b1(v0,v1,v3) b19(v0,v1,v3)
block b1(v7:readbuf,v8:u64,v9:u64)
  v13:usize = int.cast(v8) {"mode":"wrap"}
  v14:u8 = buffer.load(v7,v13)
  v15:u64 = int.cast(v14) {"mode":"wrap"}
  v16:u64 = const() {"value":116}
  v17:bool = compare.eq(v15,v16)
  branch v17 b3(v7,v8,v9) b4(v7,v8,v9,v17)
block b3(v18:readbuf,v19:u64,v20:u64)
  v26:u64 = const() {"value":1}
  v27:u64 = int.add.wrap(v19,v26)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u8 = buffer.load(v18,v28)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":114}
  v32:bool = compare.eq(v30,v31)
  jump b4(v18,v19,v20,v32)
block b4(v22:readbuf,v23:u64,v24:u64,v25:bool)
  branch v25 b5(v22,v23,v24) b6(v22,v23,v24,v25)
block b5(v33:readbuf,v34:u64,v35:u64)
  v41:u64 = const() {"value":2}
  v42:u64 = int.add.wrap(v34,v41)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u8 = buffer.load(v33,v43)
  v45:u64 = int.cast(v44) {"mode":"wrap"}
  v46:u64 = const() {"value":117}
  v47:bool = compare.eq(v45,v46)
  jump b6(v33,v34,v35,v47)
block b6(v37:readbuf,v38:u64,v39:u64,v40:bool)
  branch v40 b7(v37,v38,v39) b8(v37,v38,v39,v40)
block b7(v48:readbuf,v49:u64,v50:u64)
  v56:u64 = const() {"value":3}
  v57:u64 = int.add.wrap(v49,v56)
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u8 = buffer.load(v48,v58)
  v60:u64 = int.cast(v59) {"mode":"wrap"}
  v61:u64 = const() {"value":101}
  v62:bool = compare.eq(v60,v61)
  jump b8(v48,v49,v50,v62)
block b8(v52:readbuf,v53:u64,v54:u64,v55:bool)
  branch v55 b9(v52,v53) b10(v52,v53,v54)
block b9(v63:readbuf,v64:u64)
  v69:u64 = const() {"value":4}
  v70:u64 = int.add.wrap(v64,v69)
  ret(v70)
block b10(v66:readbuf,v67:u64,v68:u64)
  v71:usize = int.cast(v67) {"mode":"wrap"}
  v72:u8 = buffer.load(v66,v71)
  v73:u64 = int.cast(v72) {"mode":"wrap"}
  v74:u64 = const() {"value":110}
  v75:bool = compare.eq(v73,v74)
  branch v75 b11(v66,v67,v68) b12(v66,v67,v68,v75)
block b11(v76:readbuf,v77:u64,v78:u64)
  v84:u64 = const() {"value":1}
  v85:u64 = int.add.wrap(v77,v84)
  v86:usize = int.cast(v85) {"mode":"wrap"}
  v87:u8 = buffer.load(v76,v86)
  v88:u64 = int.cast(v87) {"mode":"wrap"}
  v89:u64 = const() {"value":117}
  v90:bool = compare.eq(v88,v89)
  jump b12(v76,v77,v78,v90)
block b12(v80:readbuf,v81:u64,v82:u64,v83:bool)
  branch v83 b13(v80,v81,v82) b14(v80,v81,v82,v83)
block b13(v91:readbuf,v92:u64,v93:u64)
  v99:u64 = const() {"value":2}
  v100:u64 = int.add.wrap(v92,v99)
  v101:usize = int.cast(v100) {"mode":"wrap"}
  v102:u8 = buffer.load(v91,v101)
  v103:u64 = int.cast(v102) {"mode":"wrap"}
  v104:u64 = const() {"value":108}
  v105:bool = compare.eq(v103,v104)
  jump b14(v91,v92,v93,v105)
block b14(v95:readbuf,v96:u64,v97:u64,v98:bool)
  branch v98 b15(v95,v96,v97) b16(v95,v96,v97,v98)
block b15(v106:readbuf,v107:u64,v108:u64)
  v114:u64 = const() {"value":3}
  v115:u64 = int.add.wrap(v107,v114)
  v116:usize = int.cast(v115) {"mode":"wrap"}
  v117:u8 = buffer.load(v106,v116)
  v118:u64 = int.cast(v117) {"mode":"wrap"}
  v119:u64 = const() {"value":108}
  v120:bool = compare.eq(v118,v119)
  jump b16(v106,v107,v108,v120)
block b16(v110:readbuf,v111:u64,v112:u64,v113:bool)
  branch v113 b17(v110,v111) b19(v110,v111,v112)
block b17(v121:readbuf,v122:u64)
  v127:u64 = const() {"value":4}
  v128:u64 = int.add.wrap(v122,v127)
  ret(v128)
block b19(v129:readbuf,v130:u64,v131:u64)
  v132:u64 = int.sub.wrap(v131,v130)
  v133:u64 = const() {"value":5}
  v134:bool = compare.ge(v132,v133)
  branch v134 b20(v129,v130,v131) b32(v129,v130,v131)
block b20(v135:readbuf,v136:u64,v137:u64)
  v141:usize = int.cast(v136) {"mode":"wrap"}
  v142:u8 = buffer.load(v135,v141)
  v143:u64 = int.cast(v142) {"mode":"wrap"}
  v144:u64 = const() {"value":102}
  v145:bool = compare.eq(v143,v144)
  branch v145 b22(v135,v136,v137) b23(v135,v136,v137,v145)
block b22(v146:readbuf,v147:u64,v148:u64)
  v154:u64 = const() {"value":1}
  v155:u64 = int.add.wrap(v147,v154)
  v156:usize = int.cast(v155) {"mode":"wrap"}
  v157:u8 = buffer.load(v146,v156)
  v158:u64 = int.cast(v157) {"mode":"wrap"}
  v159:u64 = const() {"value":97}
  v160:bool = compare.eq(v158,v159)
  jump b23(v146,v147,v148,v160)
block b23(v150:readbuf,v151:u64,v152:u64,v153:bool)
  branch v153 b24(v150,v151,v152) b25(v150,v151,v152,v153)
block b24(v161:readbuf,v162:u64,v163:u64)
  v169:u64 = const() {"value":2}
  v170:u64 = int.add.wrap(v162,v169)
  v171:usize = int.cast(v170) {"mode":"wrap"}
  v172:u8 = buffer.load(v161,v171)
  v173:u64 = int.cast(v172) {"mode":"wrap"}
  v174:u64 = const() {"value":108}
  v175:bool = compare.eq(v173,v174)
  jump b25(v161,v162,v163,v175)
block b25(v165:readbuf,v166:u64,v167:u64,v168:bool)
  branch v168 b26(v165,v166,v167) b27(v165,v166,v167,v168)
block b26(v176:readbuf,v177:u64,v178:u64)
  v184:u64 = const() {"value":3}
  v185:u64 = int.add.wrap(v177,v184)
  v186:usize = int.cast(v185) {"mode":"wrap"}
  v187:u8 = buffer.load(v176,v186)
  v188:u64 = int.cast(v187) {"mode":"wrap"}
  v189:u64 = const() {"value":115}
  v190:bool = compare.eq(v188,v189)
  jump b27(v176,v177,v178,v190)
block b27(v180:readbuf,v181:u64,v182:u64,v183:bool)
  branch v183 b28(v180,v181,v182) b29(v180,v181,v182,v183)
block b28(v191:readbuf,v192:u64,v193:u64)
  v199:u64 = const() {"value":4}
  v200:u64 = int.add.wrap(v192,v199)
  v201:usize = int.cast(v200) {"mode":"wrap"}
  v202:u8 = buffer.load(v191,v201)
  v203:u64 = int.cast(v202) {"mode":"wrap"}
  v204:u64 = const() {"value":101}
  v205:bool = compare.eq(v203,v204)
  jump b29(v191,v192,v193,v205)
block b29(v195:readbuf,v196:u64,v197:u64,v198:bool)
  branch v198 b30(v195,v196) b32(v195,v196,v197)
block b30(v206:readbuf,v207:u64)
  v212:u64 = const() {"value":5}
  v213:u64 = int.add.wrap(v207,v212)
  ret(v213)
block b32(v214:readbuf,v215:u64,v216:u64)
  v217:usize = int.cast(v215) {"mode":"wrap"}
  v218:u8 = buffer.load(v214,v217)
  v219:u64 = int.cast(v218) {"mode":"wrap"}
  v220:u64 = const() {"value":45}
  v221:bool = compare.eq(v219,v220)
  v222:u64 = const() {"value":1}
  v223:u64 = int.add.wrap(v215,v222)
  v224:u64 = select(v221,v223,v215)
  v225:bool = compare.ge(v224,v216)
  branch v225 b33(v214) b34(v214,v224,v216)
block b33(v226:readbuf)
  v232:u64 = const() {"value":4294967295}
  ret(v232)
block b34(v229:readbuf,v230:u64,v231:u64)
  v233:usize = int.cast(v230) {"mode":"wrap"}
  v234:u8 = buffer.load(v229,v233)
  v235:u64 = int.cast(v234) {"mode":"wrap"}
  v236:u64 = const() {"value":48}
  v237:bool = compare.lt(v235,v236)
  v238:u64 = const() {"value":57}
  v239:bool = compare.gt(v235,v238)
  v240:bool = bool.or(v237,v239)
  branch v240 b35(v229) b36(v229,v230,v231,v235)
block b35(v241:readbuf)
  v249:u64 = const() {"value":4294967295}
  ret(v249)
block b36(v245:readbuf,v246:u64,v247:u64,v248:u64)
  v250:u64 = const() {"value":48}
  v251:bool = compare.eq(v248,v250)
  branch v251 b37(v245,v246) b38(v245,v246,v247)
block b37(v252:readbuf,v253:u64)
  v260:u64 = const() {"value":1}
  v261:u64 = int.add.wrap(v253,v260)
  ret(v261)
block b38(v256:readbuf,v257:u64,v258:u64)
  v262:bool = const() {"value":true}
  jump b39(v256,v257,v258,v262)
block b39(v263:readbuf,v264:u64,v265:u64,v267:bool)
  v268:bool = compare.lt(v264,v265)
  v269:bool = bool.and(v267,v268)
  branch v269 b40(v263,v264,v265,v267) b41(v263,v264)
block b40(v270:readbuf,v271:u64,v272:u64,v274:bool)
  v280:usize = int.cast(v271) {"mode":"wrap"}
  v281:u8 = buffer.load(v270,v280)
  v282:u64 = int.cast(v281) {"mode":"wrap"}
  v283:u64 = const() {"value":48}
  v284:bool = compare.ge(v282,v283)
  v285:u64 = const() {"value":57}
  v286:bool = compare.le(v282,v285)
  v287:bool = bool.and(v284,v286)
  branch v287 b42(v270,v271,v272,v274) b43(v270,v271,v272)
block b41(v275:readbuf,v276:u64)
  ret(v276)
block b42(v288:readbuf,v289:u64,v290:u64,v292:bool)
  v298:u64 = const() {"value":1}
  v299:u64 = int.add.wrap(v289,v298)
  jump b39(v288,v299,v290,v292)
block b43(v293:readbuf,v294:u64,v295:u64)
  v300:bool = const() {"value":false}
  jump b39(v293,v294,v295,v300)
end
fn f67(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"f72"}
  v4:u64 = const() {"value":1}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = const() {"value":14695981039346656037}
  v7:bool = const() {"value":true}
  jump b1(v0,v1,v5,v6,v7)
block b1(v8:readbuf,v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b2(v8,v9,v10,v11,v12) b3(v8,v9,v10,v11)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:u64,v17:bool)
  v23:u64 = call(v13,v15) {"function":"f71"}
  v24:u64 = const() {"value":4294967295}
  v25:u64 = bit.and(v23,v24)
  v26:u64 = const() {"value":1114113}
  v27:bool = compare.eq(v25,v26)
  branch v27 b4(v13,v14,v23) b5(v13,v14,v16,v17,v23,v25)
block b3(v18:readbuf,v19:mutbuf,v20:u64,v21:u64)
  v75:u64 = const() {"value":0}
  v76:u64 = call(v19,v75,v20) {"function":"f73"}
  v77:u64 = const() {"value":40}
  v78:u64 = call(v19,v77,v21) {"function":"f73"}
  ret(v75)
block b4(v28:readbuf,v29:mutbuf,v33:u64)
  v42:u64 = const() {"value":32}
  v43:u64 = int.shr.checked(v33,v42)
  v44:u64 = call(v29,v42,v43) {"function":"f73"}
  v45:u64 = const() {"value":1}
  ret(v45)
block b5(v35:readbuf,v36:mutbuf,v38:u64,v39:bool,v40:u64,v41:u64)
  v46:u64 = const() {"value":32}
  v47:u64 = int.shr.checked(v40,v46)
  v48:u64 = const() {"value":1114112}
  v49:bool = compare.eq(v41,v48)
  branch v49 b6(v35,v36,v47,v38) b7(v35,v36,v47,v38,v39,v41)
block b6(v50:readbuf,v51:mutbuf,v52:u64,v53:u64)
  v64:bool = const() {"value":false}
  jump b1(v50,v51,v52,v53,v64)
block b7(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:bool,v63:u64)
  v65:u64 = bit.xor(v60,v63)
  v66:u64 = const() {"value":1099511628211}
  v67:u64 = int.mul.wrap(v65,v66)
  jump b1(v57,v58,v59,v67,v61)
end
fn f68(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":40}
  v7:u64 = call(v2,v6) {"function":"f72"}
  v8:u64 = const() {"value":1099511628211}
  v9:u64 = int.mul.wrap(v4,v8)
  v10:u64 = bit.xor(v7,v9)
  v11:u64 = const() {"value":1}
  v12:u64 = int.sub.wrap(v3,v11)
  v13:u64 = bit.and(v10,v12)
  v14:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v13,v14)
block b1(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64,v22:u64)
  v23:bool = compare.lt(v22,v18)
  branch v23 b2(v15,v16,v17,v18,v19,v20,v21,v22) b3(v15,v16,v17)
block b2(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v40:u64 = const() {"value":8}
  v41:u64 = int.mul.wrap(v30,v40)
  v42:u64 = call(v25,v41) {"function":"f72"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b4(v24,v25,v26,v28,v29,v30) b5(v24,v25,v26,v27,v28,v29,v30,v31,v42)
block b3(v32:readbuf,v33:mutbuf,v34:mutbuf)
  v129:u64 = const() {"value":3}
  ret(v129)
block b4(v45:readbuf,v46:mutbuf,v47:mutbuf,v49:u64,v50:u64,v51:u64)
  v63:u64 = const() {"value":8}
  v64:u64 = int.mul.wrap(v51,v63)
  v65:u64 = const() {"value":32}
  v66:u64 = int.shl.checked(v49,v65)
  v67:u64 = bit.or(v66,v50)
  v68:u64 = call(v46,v64,v67) {"function":"f73"}
  v69:u64 = const() {"value":0}
  ret(v69)
block b5(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v70:u64 = const() {"value":32}
  v71:u64 = int.shr.checked(v62,v70)
  v72:bool = compare.eq(v71,v58)
  branch v72 b6(v54,v55,v56,v57,v58,v59,v60,v61,v62) b10(v54,v55,v56,v57,v58,v59,v60,v61)
block b6(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v91:u64 = const() {"value":4294967295}
  v92:u64 = bit.and(v81,v91)
  v93:u64 = call(v73,v92,v78) {"function":"f69"}
  v94:u64 = const() {"value":1}
  v95:bool = compare.eq(v93,v94)
  branch v95 b8(v73,v74,v75) b10(v73,v74,v75,v76,v77,v78,v79,v80)
block b8(v96:readbuf,v97:mutbuf,v98:mutbuf)
  v114:u64 = const() {"value":4}
  ret(v114)
block b10(v115:readbuf,v116:mutbuf,v117:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64)
  v124:u64 = const() {"value":1}
  v125:u64 = int.add.wrap(v121,v124)
  v126:u64 = int.sub.wrap(v118,v124)
  v127:u64 = bit.and(v125,v126)
  v128:u64 = int.add.wrap(v122,v124)
  jump b1(v115,v116,v117,v118,v119,v120,v127,v128)
end
fn f69(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = const() {"value":true}
  jump b1(v0,v1,v2,v3)
block b1(v4:readbuf,v5:u64,v6:u64,v7:bool)
  branch v7 b2(v4,v5,v6,v7) b3(v4)
block b2(v8:readbuf,v9:u64,v10:u64,v11:bool)
  v16:u64 = call(v8,v9) {"function":"f71"}
  v17:u64 = call(v8,v10) {"function":"f71"}
  v18:u64 = const() {"value":4294967295}
  v19:u64 = bit.and(v16,v18)
  v20:u64 = bit.and(v17,v18)
  v21:bool = compare.ne(v19,v20)
  branch v21 b4(v8) b5(v8,v11,v16,v17,v19)
block b3(v12:readbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b4(v22:readbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b5(v29:readbuf,v32:bool,v33:u64,v34:u64,v35:u64)
  v37:u64 = const() {"value":1114112}
  v38:bool = compare.eq(v35,v37)
  branch v38 b6(v29) b7(v29,v32,v33,v34,v35)
block b6(v39:readbuf)
  v53:u64 = const() {"value":1}
  ret(v53)
block b7(v46:readbuf,v49:bool,v50:u64,v51:u64,v52:u64)
  v54:u64 = const() {"value":1114113}
  v55:bool = compare.eq(v52,v54)
  branch v55 b8(v46) b9(v46,v49,v50,v51)
block b8(v56:readbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
block b9(v63:readbuf,v66:bool,v67:u64,v68:u64)
  v71:u64 = const() {"value":32}
  v72:u64 = int.shr.checked(v67,v71)
  v73:u64 = int.shr.checked(v68,v71)
  jump b1(v63,v72,v73,v66)
end
fn f70(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":4}
  v3:u64 = int.add.wrap(v1,v2)
  v4:usize = buffer.len(v0)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.gt(v3,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":4294967295}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":0}
  jump b3(v9,v10,v12,v12)
block b3(v13:readbuf,v14:u64,v15:u64,v16:u64)
  v17:u64 = const() {"value":4}
  v18:bool = compare.lt(v15,v17)
  branch v18 b4(v13,v14,v15,v16) b5(v13,v16)
block b4(v19:readbuf,v20:u64,v21:u64,v22:u64)
  v27:u64 = int.add.wrap(v20,v21)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u8 = buffer.load(v19,v28)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":16}
  v32:u64 = const() {"value":48}
  v33:bool = compare.ge(v30,v32)
  v34:u64 = const() {"value":57}
  v35:bool = compare.le(v30,v34)
  v36:bool = bool.and(v33,v35)
  v37:u64 = int.sub.wrap(v30,v32)
  v38:u64 = select(v36,v37,v31)
  v39:u64 = const() {"value":65}
  v40:bool = compare.ge(v30,v39)
  v41:u64 = const() {"value":70}
  v42:bool = compare.le(v30,v41)
  v43:bool = bool.and(v40,v42)
  v44:u64 = const() {"value":55}
  v45:u64 = int.sub.wrap(v30,v44)
  v46:u64 = select(v43,v45,v38)
  v47:u64 = const() {"value":97}
  v48:bool = compare.ge(v30,v47)
  v49:u64 = const() {"value":102}
  v50:bool = compare.le(v30,v49)
  v51:bool = bool.and(v48,v50)
  v52:u64 = const() {"value":87}
  v53:u64 = int.sub.wrap(v30,v52)
  v54:u64 = select(v51,v53,v46)
  v55:bool = compare.eq(v54,v31)
  branch v55 b6(v19) b7(v19,v20,v21,v22,v54)
block b5(v23:readbuf,v26:u64)
  ret(v26)
block b6(v56:readbuf)
  v68:u64 = const() {"value":4294967295}
  ret(v68)
block b7(v62:readbuf,v63:u64,v64:u64,v65:u64,v67:u64)
  v69:u64 = const() {"value":16}
  v70:u64 = int.mul.wrap(v65,v69)
  v71:u64 = int.add.wrap(v70,v67)
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v64,v72)
  jump b3(v62,v63,v73,v71)
end
fn f71(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:bool = compare.ge(v1,v3)
  branch v4 b1(v0) b2(v0,v1,v3)
block b1(v5:readbuf)
  v11:u64 = const() {"value":8}
  v12:u64 = const() {"value":32}
  v13:u64 = int.shl.checked(v11,v12)
  v14:u64 = const() {"value":1114113}
  v15:u64 = bit.or(v13,v14)
  ret(v15)
block b2(v8:readbuf,v9:u64,v10:u64)
  v16:usize = int.cast(v9) {"mode":"wrap"}
  v17:u8 = buffer.load(v8,v16)
  v18:u64 = int.cast(v17) {"mode":"wrap"}
  v19:u64 = const() {"value":1}
  v20:u64 = int.add.wrap(v9,v19)
  v21:u64 = const() {"value":34}
  v22:bool = compare.eq(v18,v21)
  branch v22 b3(v8,v20) b4(v8,v20,v10,v18)
block b3(v23:readbuf,v24:u64)
  v31:u64 = const() {"value":32}
  v32:u64 = int.shl.checked(v24,v31)
  v33:u64 = const() {"value":1114112}
  v34:u64 = bit.or(v32,v33)
  ret(v34)
block b4(v27:readbuf,v28:u64,v29:u64,v30:u64)
  v35:u64 = const() {"value":32}
  v36:bool = compare.lt(v30,v35)
  branch v36 b5(v27) b6(v27,v28,v29,v30)
block b5(v37:readbuf)
  v45:u64 = const() {"value":2}
  v46:u64 = const() {"value":32}
  v47:u64 = int.shl.checked(v45,v46)
  v48:u64 = const() {"value":1114113}
  v49:u64 = bit.or(v47,v48)
  ret(v49)
block b6(v41:readbuf,v42:u64,v43:u64,v44:u64)
  v50:u64 = const() {"value":92}
  v51:bool = compare.eq(v44,v50)
  branch v51 b7(v41,v42,v43) b8(v41,v42,v43,v44)
block b7(v52:readbuf,v53:u64,v54:u64)
  v60:bool = compare.ge(v53,v54)
  branch v60 b9(v52) b10(v52,v53,v54)
block b8(v56:readbuf,v57:u64,v58:u64,v59:u64)
  v461:u64 = const() {"value":128}
  v462:bool = compare.lt(v59,v461)
  branch v462 b45(v56,v57,v59) b46(v56,v57,v58,v59)
block b9(v61:readbuf)
  v69:u64 = const() {"value":3}
  v70:u64 = const() {"value":32}
  v71:u64 = int.shl.checked(v69,v70)
  v72:u64 = const() {"value":1114113}
  v73:u64 = bit.or(v71,v72)
  ret(v73)
block b10(v65:readbuf,v66:u64,v67:u64)
  v74:usize = int.cast(v66) {"mode":"wrap"}
  v75:u8 = buffer.load(v65,v74)
  v76:u64 = int.cast(v75) {"mode":"wrap"}
  v77:u64 = const() {"value":1}
  v78:u64 = int.add.wrap(v66,v77)
  v79:u64 = const() {"value":34}
  v80:bool = compare.eq(v76,v79)
  v81:u64 = const() {"value":92}
  v82:bool = compare.eq(v76,v81)
  v83:bool = bool.or(v80,v82)
  v84:u64 = const() {"value":47}
  v85:bool = compare.eq(v76,v84)
  v86:bool = bool.or(v83,v85)
  branch v86 b11(v65,v78,v76) b12(v65,v78,v67,v76)
block b11(v87:readbuf,v88:u64,v91:u64)
  v97:u64 = const() {"value":32}
  v98:u64 = int.shl.checked(v88,v97)
  v99:u64 = bit.or(v98,v91)
  ret(v99)
block b12(v92:readbuf,v93:u64,v94:u64,v96:u64)
  v100:u64 = const() {"value":98}
  v101:bool = compare.eq(v96,v100)
  branch v101 b13(v92,v93) b14(v92,v93,v94,v96)
block b13(v102:readbuf,v103:u64)
  v112:u64 = const() {"value":32}
  v113:u64 = int.shl.checked(v103,v112)
  v114:u64 = const() {"value":8}
  v115:u64 = bit.or(v113,v114)
  ret(v115)
block b14(v107:readbuf,v108:u64,v109:u64,v111:u64)
  v116:u64 = const() {"value":102}
  v117:bool = compare.eq(v111,v116)
  branch v117 b15(v107,v108) b16(v107,v108,v109,v111)
block b15(v118:readbuf,v119:u64)
  v128:u64 = const() {"value":32}
  v129:u64 = int.shl.checked(v119,v128)
  v130:u64 = const() {"value":12}
  v131:u64 = bit.or(v129,v130)
  ret(v131)
block b16(v123:readbuf,v124:u64,v125:u64,v127:u64)
  v132:u64 = const() {"value":110}
  v133:bool = compare.eq(v127,v132)
  branch v133 b17(v123,v124) b18(v123,v124,v125,v127)
block b17(v134:readbuf,v135:u64)
  v144:u64 = const() {"value":32}
  v145:u64 = int.shl.checked(v135,v144)
  v146:u64 = const() {"value":10}
  v147:u64 = bit.or(v145,v146)
  ret(v147)
block b18(v139:readbuf,v140:u64,v141:u64,v143:u64)
  v148:u64 = const() {"value":114}
  v149:bool = compare.eq(v143,v148)
  branch v149 b19(v139,v140) b20(v139,v140,v141,v143)
block b19(v150:readbuf,v151:u64)
  v160:u64 = const() {"value":32}
  v161:u64 = int.shl.checked(v151,v160)
  v162:u64 = const() {"value":13}
  v163:u64 = bit.or(v161,v162)
  ret(v163)
block b20(v155:readbuf,v156:u64,v157:u64,v159:u64)
  v164:u64 = const() {"value":116}
  v165:bool = compare.eq(v159,v164)
  branch v165 b21(v155,v156) b22(v155,v156,v157,v159)
block b21(v166:readbuf,v167:u64)
  v176:u64 = const() {"value":32}
  v177:u64 = int.shl.checked(v167,v176)
  v178:u64 = const() {"value":9}
  v179:u64 = bit.or(v177,v178)
  ret(v179)
block b22(v171:readbuf,v172:u64,v173:u64,v175:u64)
  v180:u64 = const() {"value":117}
  v181:bool = compare.ne(v175,v180)
  v182:u64 = const() {"value":4}
  v183:u64 = int.add.wrap(v172,v182)
  v184:bool = compare.gt(v183,v173)
  v185:bool = bool.or(v181,v184)
  branch v185 b23(v171) b24(v171,v172,v173)
block b23(v186:readbuf)
  v196:u64 = const() {"value":4}
  v197:u64 = const() {"value":32}
  v198:u64 = int.shl.checked(v196,v197)
  v199:u64 = const() {"value":1114113}
  v200:u64 = bit.or(v198,v199)
  ret(v200)
block b24(v191:readbuf,v192:u64,v193:u64)
  v201:u64 = const() {"value":0}
  jump b25(v191,v192,v193,v192,v201)
block b25(v202:readbuf,v203:u64,v204:u64,v207:u64,v208:u64)
  v209:bool = compare.lt(v207,v204)
  v210:u64 = const() {"value":4}
  v211:bool = compare.lt(v208,v210)
  v212:bool = bool.and(v209,v211)
  branch v212 b26(v202,v203,v204,v207,v208) b27(v202,v203,v204,v208)
block b26(v213:readbuf,v214:u64,v215:u64,v218:u64,v219:u64)
  v227:usize = int.cast(v218) {"mode":"wrap"}
  v228:u8 = buffer.load(v213,v227)
  v229:u64 = int.cast(v228) {"mode":"wrap"}
  v230:u64 = const() {"value":128}
  v231:bool = compare.lt(v229,v230)
  v232:u64 = const() {"value":192}
  v233:bool = compare.ge(v229,v232)
  v234:bool = bool.or(v231,v233)
  v235:u64 = const() {"value":1}
  v236:u64 = int.add.wrap(v219,v235)
  v237:u64 = select(v234,v236,v219)
  v238:u64 = int.add.wrap(v218,v235)
  jump b25(v213,v214,v215,v238,v237)
block b27(v220:readbuf,v221:u64,v222:u64,v226:u64)
  v239:u64 = const() {"value":4}
  v240:bool = compare.lt(v226,v239)
  branch v240 b28(v220) b29(v220,v221,v222)
block b28(v241:readbuf)
  v255:u64 = const() {"value":4}
  v256:u64 = const() {"value":32}
  v257:u64 = int.shl.checked(v255,v256)
  v258:u64 = const() {"value":1114113}
  v259:u64 = bit.or(v257,v258)
  ret(v259)
block b29(v248:readbuf,v249:u64,v250:u64)
  v260:u64 = call(v248,v249) {"function":"f70"}
  v261:u64 = const() {"value":4294967295}
  v262:bool = compare.eq(v260,v261)
  branch v262 b30(v248) b31(v248,v249,v250,v260)
block b30(v263:readbuf)
  v279:u64 = const() {"value":5}
  v280:u64 = const() {"value":32}
  v281:u64 = int.shl.checked(v279,v280)
  v282:u64 = const() {"value":1114113}
  v283:u64 = bit.or(v281,v282)
  ret(v283)
block b31(v271:readbuf,v272:u64,v273:u64,v278:u64)
  v284:u64 = const() {"value":4}
  v285:u64 = int.add.wrap(v272,v284)
  v286:u64 = const() {"value":55296}
  v287:bool = compare.ge(v278,v286)
  v288:u64 = const() {"value":56319}
  v289:bool = compare.le(v278,v288)
  v290:bool = bool.and(v287,v289)
  branch v290 b32(v271,v285,v273,v278) b33(v271,v285,v278)
block b32(v291:readbuf,v292:u64,v293:u64,v298:u64)
  v307:u64 = const() {"value":6}
  v308:u64 = int.add.wrap(v292,v307)
  v309:bool = compare.gt(v308,v293)
  branch v309 b34(v291) b35(v291,v292,v298)
block b33(v299:readbuf,v300:u64,v306:u64)
  v424:u64 = const() {"value":56320}
  v425:bool = compare.ge(v306,v424)
  v426:u64 = const() {"value":57343}
  v427:bool = compare.le(v306,v426)
  v428:bool = bool.and(v425,v427)
  branch v428 b42(v299) b44(v299,v300,v306)
block b34(v310:readbuf)
  v326:u64 = const() {"value":6}
  v327:u64 = const() {"value":32}
  v328:u64 = int.shl.checked(v326,v327)
  v329:u64 = const() {"value":1114113}
  v330:u64 = bit.or(v328,v329)
  ret(v330)
block b35(v318:readbuf,v319:u64,v325:u64)
  v331:usize = int.cast(v319) {"mode":"wrap"}
  v332:u8 = buffer.load(v318,v331)
  v333:u64 = int.cast(v332) {"mode":"wrap"}
  v334:u64 = const() {"value":92}
  v335:bool = compare.ne(v333,v334)
  branch v335 b37(v318,v319,v325,v335) b36(v318,v319,v325)
block b36(v336:readbuf,v337:u64,v343:u64)
  v354:u64 = const() {"value":1}
  v355:u64 = int.add.wrap(v337,v354)
  v356:usize = int.cast(v355) {"mode":"wrap"}
  v357:u8 = buffer.load(v336,v356)
  v358:u64 = int.cast(v357) {"mode":"wrap"}
  v359:u64 = const() {"value":117}
  v360:bool = compare.ne(v358,v359)
  jump b37(v336,v337,v343,v360)
block b37(v345:readbuf,v346:u64,v352:u64,v353:bool)
  branch v353 b38(v345) b39(v345,v346,v352)
block b38(v361:readbuf)
  v377:u64 = const() {"value":6}
  v378:u64 = const() {"value":32}
  v379:u64 = int.shl.checked(v377,v378)
  v380:u64 = const() {"value":1114113}
  v381:u64 = bit.or(v379,v380)
  ret(v381)
block b39(v369:readbuf,v370:u64,v376:u64)
  v382:u64 = const() {"value":2}
  v383:u64 = int.add.wrap(v370,v382)
  v384:u64 = call(v369,v383) {"function":"f70"}
  v385:u64 = const() {"value":56320}
  v386:bool = compare.lt(v384,v385)
  v387:u64 = const() {"value":57343}
  v388:bool = compare.gt(v384,v387)
  v389:bool = bool.or(v386,v388)
  branch v389 b40(v369) b41(v369,v370,v376,v384)
block b40(v390:readbuf)
  v408:u64 = const() {"value":6}
  v409:u64 = const() {"value":32}
  v410:u64 = int.shl.checked(v408,v409)
  v411:u64 = const() {"value":1114113}
  v412:u64 = bit.or(v410,v411)
  ret(v412)
block b41(v399:readbuf,v400:u64,v406:u64,v407:u64)
  v413:u64 = const() {"value":65536}
  v414:u64 = const() {"value":55296}
  v415:u64 = int.sub.wrap(v406,v414)
  v416:u64 = const() {"value":1024}
  v417:u64 = int.mul.wrap(v415,v416)
  v418:u64 = int.add.wrap(v413,v417)
  v419:u64 = int.add.wrap(v418,v407)
  v420:u64 = const() {"value":56320}
  v421:u64 = int.sub.wrap(v419,v420)
  v422:u64 = const() {"value":6}
  v423:u64 = int.add.wrap(v400,v422)
  jump b44(v399,v423,v421)
block b42(v429:readbuf)
  v445:u64 = const() {"value":7}
  v446:u64 = const() {"value":32}
  v447:u64 = int.shl.checked(v445,v446)
  v448:u64 = const() {"value":1114113}
  v449:u64 = bit.or(v447,v448)
  ret(v449)
block b44(v450:readbuf,v451:u64,v457:u64)
  v458:u64 = const() {"value":32}
  v459:u64 = int.shl.checked(v451,v458)
  v460:u64 = bit.or(v459,v457)
  ret(v460)
block b45(v463:readbuf,v464:u64,v466:u64)
  v471:u64 = const() {"value":32}
  v472:u64 = int.shl.checked(v464,v471)
  v473:u64 = bit.or(v472,v466)
  ret(v473)
block b46(v467:readbuf,v468:u64,v469:u64,v470:u64)
  v474:u64 = const() {"value":0}
  v475:u64 = const() {"value":194}
  v476:bool = compare.ge(v470,v475)
  v477:u64 = const() {"value":223}
  v478:bool = compare.le(v470,v477)
  v479:bool = bool.and(v476,v478)
  branch v479 b47(v467,v468,v469,v470) b49(v467,v468,v469,v470,v474,v474,v474)
block b47(v480:readbuf,v481:u64,v482:u64,v483:u64)
  v494:u64 = const() {"value":1}
  v495:u64 = const() {"value":128}
  v496:u64 = const() {"value":31}
  v497:u64 = bit.and(v483,v496)
  jump b49(v480,v481,v482,v483,v494,v495,v497)
block b49(v498:readbuf,v499:u64,v500:u64,v501:u64,v502:u64,v503:u64,v504:u64)
  v505:u64 = const() {"value":224}
  v506:bool = compare.ge(v501,v505)
  v507:u64 = const() {"value":239}
  v508:bool = compare.le(v501,v507)
  v509:bool = bool.and(v506,v508)
  branch v509 b50(v498,v499,v500,v501) b52(v498,v499,v500,v501,v502,v503,v504)
block b50(v510:readbuf,v511:u64,v512:u64,v513:u64)
  v524:u64 = const() {"value":2}
  v525:u64 = const() {"value":2048}
  v526:u64 = const() {"value":15}
  v527:u64 = bit.and(v513,v526)
  jump b52(v510,v511,v512,v513,v524,v525,v527)
block b52(v528:readbuf,v529:u64,v530:u64,v531:u64,v532:u64,v533:u64,v534:u64)
  v535:u64 = const() {"value":240}
  v536:bool = compare.ge(v531,v535)
  v537:u64 = const() {"value":244}
  v538:bool = compare.le(v531,v537)
  v539:bool = bool.and(v536,v538)
  branch v539 b53(v528,v529,v530,v531) b55(v528,v529,v530,v532,v533,v534)
block b53(v540:readbuf,v541:u64,v542:u64,v543:u64)
  v554:u64 = const() {"value":3}
  v555:u64 = const() {"value":65536}
  v556:u64 = const() {"value":7}
  v557:u64 = bit.and(v543,v556)
  jump b55(v540,v541,v542,v554,v555,v557)
block b55(v558:readbuf,v559:u64,v560:u64,v562:u64,v563:u64,v564:u64)
  v565:u64 = const() {"value":0}
  v566:bool = compare.eq(v562,v565)
  v567:u64 = int.add.wrap(v559,v562)
  v568:bool = compare.gt(v567,v560)
  v569:bool = bool.or(v566,v568)
  branch v569 b56(v558) b57(v558,v559,v562,v563,v564)
block b56(v570:readbuf)
  v584:u64 = const() {"value":20}
  v585:u64 = const() {"value":32}
  v586:u64 = int.shl.checked(v584,v585)
  v587:u64 = const() {"value":1114113}
  v588:u64 = bit.or(v586,v587)
  ret(v588)
block b57(v577:readbuf,v578:u64,v581:u64,v582:u64,v583:u64)
  v589:u64 = const() {"value":0}
  jump b58(v577,v578,v581,v582,v583,v589)
block b58(v590:readbuf,v591:u64,v594:u64,v595:u64,v596:u64,v597:u64)
  v598:bool = compare.lt(v597,v594)
  branch v598 b59(v590,v591,v594,v595,v596,v597) b60(v590,v591,v595,v596)
block b59(v599:readbuf,v600:u64,v603:u64,v604:u64,v605:u64,v606:u64)
  v615:usize = int.cast(v600) {"mode":"wrap"}
  v616:u8 = buffer.load(v599,v615)
  v617:u64 = int.cast(v616) {"mode":"wrap"}
  v618:u64 = const() {"value":128}
  v619:bool = compare.lt(v617,v618)
  v620:u64 = const() {"value":191}
  v621:bool = compare.gt(v617,v620)
  v622:bool = bool.or(v619,v621)
  branch v622 b61(v599) b62(v599,v600,v617,v603,v604,v605,v606)
block b60(v607:readbuf,v608:u64,v612:u64,v613:u64)
  v652:bool = compare.lt(v613,v612)
  v653:u64 = const() {"value":1114111}
  v654:bool = compare.gt(v613,v653)
  v655:bool = bool.or(v652,v654)
  branch v655 b63(v607) b64(v607,v608,v613)
block b61(v623:readbuf)
  v639:u64 = const() {"value":20}
  v640:u64 = const() {"value":32}
  v641:u64 = int.shl.checked(v639,v640)
  v642:u64 = const() {"value":1114113}
  v643:u64 = bit.or(v641,v642)
  ret(v643)
block b62(v631:readbuf,v632:u64,v634:u64,v635:u64,v636:u64,v637:u64,v638:u64)
  v644:u64 = const() {"value":64}
  v645:u64 = int.mul.wrap(v637,v644)
  v646:u64 = const() {"value":63}
  v647:u64 = bit.and(v634,v646)
  v648:u64 = int.add.wrap(v645,v647)
  v649:u64 = const() {"value":1}
  v650:u64 = int.add.wrap(v632,v649)
  v651:u64 = int.add.wrap(v638,v649)
  jump b58(v631,v650,v635,v636,v648,v651)
block b63(v656:readbuf)
  v672:u64 = const() {"value":20}
  v673:u64 = const() {"value":32}
  v674:u64 = int.shl.checked(v672,v673)
  v675:u64 = const() {"value":1114113}
  v676:u64 = bit.or(v674,v675)
  ret(v676)
block b64(v664:readbuf,v665:u64,v670:u64)
  v677:u64 = const() {"value":55296}
  v678:bool = compare.ge(v670,v677)
  v679:u64 = const() {"value":57343}
  v680:bool = compare.le(v670,v679)
  v681:bool = bool.and(v678,v680)
  branch v681 b65(v664) b66(v664,v665,v670)
block b65(v682:readbuf)
  v698:u64 = const() {"value":20}
  v699:u64 = const() {"value":32}
  v700:u64 = int.shl.checked(v698,v699)
  v701:u64 = const() {"value":1114113}
  v702:u64 = bit.or(v700,v701)
  ret(v702)
block b66(v690:readbuf,v691:u64,v696:u64)
  v703:u64 = const() {"value":32}
  v704:u64 = int.shl.checked(v691,v703)
  v705:u64 = bit.or(v704,v696)
  ret(v705)
end
fn f72(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u64 = buffer.load.u64.le(v0,v2)
  ret(v3)
end
fn f73(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  ret(v2)
end
fn f74(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":20}
  v3:u64 = const() {"value":7595371767660569960}
  v4:u64 = const() {"value":7021788497383009889}
  v5:u64 = const() {"value":829828717}
  v6:u64 = call(v0,v1,v2,v3,v4,v5) {"function":"f52"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0) b2(v0,v1)
block b1(v9:mutbuf)
  v13:u64 = const() {"value":1}
  ret(v13)
block b2(v11:mutbuf,v12:u64)
  v14:u64 = const() {"value":20}
  v15:u64 = const() {"value":7595371767660569960}
  v16:u64 = const() {"value":7021788497383009889}
  v17:u64 = const() {"value":846605933}
  v18:u64 = call(v11,v12,v14,v15,v16,v17) {"function":"f52"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.ne(v18,v19)
  branch v20 b3(v11) b4(v11,v12)
block b3(v21:mutbuf)
  v25:u64 = const() {"value":2}
  ret(v25)
block b4(v23:mutbuf,v24:u64)
  v26:u64 = const() {"value":20}
  v27:u64 = const() {"value":7595371767660569960}
  v28:u64 = const() {"value":7021788497383009889}
  v29:u64 = const() {"value":863383149}
  v30:u64 = call(v23,v24,v26,v27,v28,v29) {"function":"f52"}
  v31:u64 = const() {"value":0}
  v32:bool = compare.ne(v30,v31)
  branch v32 b5(v23) b6(v23,v24)
block b5(v33:mutbuf)
  v37:u64 = const() {"value":3}
  ret(v37)
block b6(v35:mutbuf,v36:u64)
  v38:u64 = const() {"value":20}
  v39:u64 = const() {"value":7595371767660569960}
  v40:u64 = const() {"value":7021788497383009889}
  v41:u64 = const() {"value":880160365}
  v42:u64 = call(v35,v36,v38,v39,v40,v41) {"function":"f52"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.ne(v42,v43)
  branch v44 b7(v35) b8(v35,v36)
block b7(v45:mutbuf)
  v49:u64 = const() {"value":4}
  ret(v49)
block b8(v47:mutbuf,v48:u64)
  v50:u64 = const() {"value":20}
  v51:u64 = const() {"value":7595371767660569960}
  v52:u64 = const() {"value":7021788497383009889}
  v53:u64 = const() {"value":896937581}
  v54:u64 = call(v47,v48,v50,v51,v52,v53) {"function":"f52"}
  v55:u64 = const() {"value":0}
  v56:bool = compare.ne(v54,v55)
  branch v56 b9(v47) b10(v47,v48)
block b9(v57:mutbuf)
  v61:u64 = const() {"value":5}
  ret(v61)
block b10(v59:mutbuf,v60:u64)
  v62:u64 = const() {"value":20}
  v63:u64 = const() {"value":7595371767660569960}
  v64:u64 = const() {"value":7021788497383009889}
  v65:u64 = const() {"value":913714797}
  v66:u64 = call(v59,v60,v62,v63,v64,v65) {"function":"f52"}
  v67:u64 = const() {"value":0}
  v68:bool = compare.ne(v66,v67)
  branch v68 b11(v59) b12(v59,v60)
block b11(v69:mutbuf)
  v73:u64 = const() {"value":6}
  ret(v73)
block b12(v71:mutbuf,v72:u64)
  v74:u64 = const() {"value":20}
  v75:u64 = const() {"value":7595371767660569960}
  v76:u64 = const() {"value":7021788497383009889}
  v77:u64 = const() {"value":930492013}
  v78:u64 = call(v71,v72,v74,v75,v76,v77) {"function":"f52"}
  v79:u64 = const() {"value":0}
  v80:bool = compare.ne(v78,v79)
  branch v80 b13(v71) b14(v71,v72)
block b13(v81:mutbuf)
  v85:u64 = const() {"value":7}
  ret(v85)
block b14(v83:mutbuf,v84:u64)
  v86:u64 = const() {"value":20}
  v87:u64 = const() {"value":7595371767660569960}
  v88:u64 = const() {"value":7021788497383009889}
  v89:u64 = const() {"value":947269229}
  v90:u64 = call(v83,v84,v86,v87,v88,v89) {"function":"f52"}
  v91:u64 = const() {"value":0}
  v92:bool = compare.ne(v90,v91)
  branch v92 b15(v83) b16(v83,v84)
block b15(v93:mutbuf)
  v97:u64 = const() {"value":8}
  ret(v97)
block b16(v95:mutbuf,v96:u64)
  v98:u64 = const() {"value":20}
  v99:u64 = const() {"value":7595371767660569960}
  v100:u64 = const() {"value":7021788497383009889}
  v101:u64 = const() {"value":964046445}
  v102:u64 = call(v95,v96,v98,v99,v100,v101) {"function":"f52"}
  v103:u64 = const() {"value":0}
  v104:bool = compare.ne(v102,v103)
  v105:u64 = const() {"value":9}
  v106:u64 = select(v104,v105,v103)
  ret(v106)
end
fn f75(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":40}
  v3:u64 = call(v0,v2) {"function":"f72"}
  v4:u64 = const() {"value":112}
  v5:u64 = int.mul.wrap(v1,v4)
  v6:u64 = int.add.wrap(v3,v5)
  ret(v6)
end
fn f76(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":3}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f45"}
  ret(v5)
end
fn f77(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v1,v2) {"function":"f76"}
  v4:u64 = const() {"value":18446744073709551615}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v3)
block b1(v6:mutbuf,v7:mutbuf)
  v14:u64 = const() {"value":0}
  v15:u64 = const() {"value":4294967285}
  v16:u64 = call(v7,v14,v15) {"function":"f73"}
  v17:u64 = const() {"value":18446744073709551615}
  ret(v17)
block b2(v10:mutbuf,v11:mutbuf,v13:u64)
  v18:u64 = call(v11,v13) {"function":"f75"}
  v19:u64 = call(v11,v18) {"function":"f72"}
  v20:u64 = const() {"value":56}
  v21:u64 = call(v11,v20) {"function":"f72"}
  v22:bool = compare.ne(v19,v21)
  branch v22 b3(v10,v11) b4(v10,v11,v13)
block b3(v23:mutbuf,v24:mutbuf)
  v31:u64 = const() {"value":0}
  v32:u64 = const() {"value":4294967285}
  v33:u64 = call(v24,v31,v32) {"function":"f73"}
  v34:u64 = const() {"value":18446744073709551615}
  ret(v34)
block b4(v27:mutbuf,v28:mutbuf,v30:u64)
  v35:u64 = call(v27,v30) {"function":"f78"}
  v36:u64 = const() {"value":12}
  v37:bool = compare.gt(v35,v36)
  branch v37 b5(v27,v28,v30) b6(v27,v28,v30,v37)
block b5(v38:mutbuf,v39:mutbuf,v41:u64)
  v48:u64 = call(v39,v41) {"function":"f75"}
  v49:u64 = const() {"value":8}
  v50:u64 = int.add.wrap(v48,v49)
  v51:u64 = call(v39,v50) {"function":"f72"}
  v52:u64 = const() {"value":0}
  v53:bool = compare.eq(v51,v52)
  jump b6(v38,v39,v41,v53)
block b6(v43:mutbuf,v44:mutbuf,v46:u64,v47:bool)
  branch v47 b7(v43,v44) b8(v43,v44,v46)
block b7(v54:mutbuf,v55:mutbuf)
  v62:u64 = const() {"value":0}
  v63:u64 = const() {"value":4294967279}
  v64:u64 = call(v55,v62,v63) {"function":"f73"}
  v65:u64 = const() {"value":18446744073709551615}
  ret(v65)
block b8(v58:mutbuf,v59:mutbuf,v61:u64)
  ret(v61)
end
fn f78(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":16777216}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = call(v0,v3) {"function":"f54"}
  ret(v4)
end
fn f79(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":0}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = call(v6,v7) {"function":"f75"}
  v10:u64 = call(v6,v9) {"function":"f72"}
  v11:u64 = const() {"value":56}
  v12:u64 = call(v6,v11) {"function":"f72"}
  v13:bool = compare.eq(v10,v12)
  branch v13 b3(v6,v7) b4(v6,v13)
block b3(v14:mutbuf,v15:u64)
  v20:u64 = call(v14,v15) {"function":"f75"}
  v21:u64 = const() {"value":8}
  v22:u64 = int.add.wrap(v20,v21)
  v23:u64 = call(v14,v22) {"function":"f72"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.ne(v23,v24)
  jump b4(v14,v25)
block b4(v17:mutbuf,v19:bool)
  v26:u64 = const() {"value":1}
  v27:u64 = const() {"value":0}
  v28:u64 = select(v19,v26,v27)
  ret(v28)
end
fn f80(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f75"}
  v4:u64 = int.add.wrap(v3,v2)
  v5:u64 = call(v0,v4) {"function":"f72"}
  ret(v5)
end
fn f81(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v1) {"function":"f75"}
  v7:u64 = const() {"value":56}
  v8:u64 = call(v0,v7) {"function":"f72"}
  v9:u64 = call(v0,v6,v8) {"function":"f73"}
  v10:u64 = const() {"value":8}
  v11:u64 = int.add.wrap(v6,v10)
  v12:u64 = const() {"value":1}
  v13:u64 = call(v0,v11,v12) {"function":"f73"}
  v14:u64 = const() {"value":16}
  v15:u64 = int.add.wrap(v6,v14)
  v16:u64 = call(v0,v15,v2) {"function":"f73"}
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v6,v17)
  v19:u64 = call(v0,v18,v3) {"function":"f73"}
  v20:u64 = const() {"value":32}
  v21:u64 = int.add.wrap(v6,v20)
  v22:u64 = call(v0,v21,v4) {"function":"f73"}
  v23:u64 = const() {"value":40}
  v24:u64 = int.add.wrap(v6,v23)
  v25:u64 = call(v0,v24,v5) {"function":"f73"}
  v26:u64 = const() {"value":0}
  ret(v26)
end
fn f82(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":48}
  v3:u64 = call(v0,v2) {"function":"f72"}
  v4:u64 = const() {"value":64}
  v5:u64 = call(v0,v4) {"function":"f72"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.mul.wrap(v5,v6)
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = call(v0,v8,v1) {"function":"f73"}
  v10:u64 = call(v0,v4) {"function":"f72"}
  v11:u64 = const() {"value":1}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v0,v4,v12) {"function":"f73"}
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f83(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":48}
  v3:u64 = call(v0,v2) {"function":"f72"}
  v4:u64 = const() {"value":8}
  v5:u64 = int.mul.wrap(v1,v4)
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = call(v0,v6) {"function":"f72"}
  ret(v7)
end
fn f84(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:mutbuf,v4:u64,v5:u64)
  v6:u64 = const() {"value":64}
  v7:u64 = call(v3,v6) {"function":"f72"}
  v8:bool = compare.lt(v5,v7)
  branch v8 b2(v3,v4,v5) b3(v3)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v15:u64 = call(v9,v11) {"function":"f83"}
  v16:u64 = call(v9,v15) {"function":"f79"}
  v17:u64 = const() {"value":0}
  v18:bool = compare.ne(v16,v17)
  branch v18 b4(v9,v10,v11,v15) b5(v9,v10,v11,v18)
block b3(v12:mutbuf)
  v43:u64 = const() {"value":0}
  ret(v43)
block b4(v19:mutbuf,v20:u64,v21:u64,v22:u64)
  v29:u64 = const() {"value":24}
  v30:u64 = call(v19,v22,v29) {"function":"f80"}
  v31:bool = compare.eq(v30,v20)
  jump b5(v19,v20,v21,v31)
block b5(v24:mutbuf,v25:u64,v26:u64,v28:bool)
  branch v28 b6(v24) b7(v24,v25,v26)
block b6(v32:mutbuf)
  v40:u64 = const() {"value":1}
  ret(v40)
block b7(v36:mutbuf,v37:u64,v38:u64)
  v41:u64 = const() {"value":1}
  v42:u64 = int.add.wrap(v38,v41)
  jump b1(v36,v37,v42)
end
fn f85(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v2) {"function":"f78"}
  v4:u64 = const() {"value":13}
  v5:bool = compare.ne(v3,v4)
  v6:u64 = const() {"value":14}
  v7:bool = compare.ne(v3,v6)
  v8:bool = bool.and(v5,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2)
block b1(v9:mutbuf,v10:mutbuf)
  v17:u64 = const() {"value":0}
  v18:u64 = const() {"value":4294967289}
  v19:u64 = call(v10,v17,v18) {"function":"f73"}
  ret(v17)
block b2(v13:mutbuf,v14:mutbuf,v15:u64)
  v20:u64 = const() {"value":0}
  jump b3(v13,v14,v15,v20)
block b3(v21:mutbuf,v22:mutbuf,v23:u64,v25:u64)
  v26:u64 = const() {"value":64}
  v27:u64 = call(v22,v26) {"function":"f72"}
  v28:bool = compare.lt(v25,v27)
  branch v28 b4(v21,v22,v23,v25) b5(v21,v22)
block b4(v29:mutbuf,v30:mutbuf,v31:u64,v33:u64)
  v39:u64 = call(v30,v33) {"function":"f83"}
  v40:u64 = call(v30,v39) {"function":"f79"}
  v41:u64 = const() {"value":0}
  v42:bool = compare.ne(v40,v41)
  branch v42 b6(v29,v30,v31,v33,v39) b7(v29,v30,v31,v33,v39,v42)
block b5(v34:mutbuf,v35:mutbuf)
  v92:u64 = const() {"value":1}
  ret(v92)
block b6(v43:mutbuf,v44:mutbuf,v45:u64,v47:u64,v48:u64)
  v57:bool = compare.ne(v48,v45)
  jump b7(v43,v44,v45,v47,v48,v57)
block b7(v50:mutbuf,v51:mutbuf,v52:u64,v54:u64,v55:u64,v56:bool)
  branch v56 b8(v50,v51,v52,v54,v55) b9(v50,v51,v52,v54,v56)
block b8(v58:mutbuf,v59:mutbuf,v60:u64,v62:u64,v63:u64)
  v72:u64 = const() {"value":16}
  v73:u64 = call(v59,v63,v72) {"function":"f80"}
  v74:bool = compare.eq(v73,v60)
  jump b9(v58,v59,v60,v62,v74)
block b9(v65:mutbuf,v66:mutbuf,v67:u64,v69:u64,v71:bool)
  branch v71 b10(v65,v66) b11(v65,v66,v67,v69)
block b10(v75:mutbuf,v76:mutbuf)
  v87:u64 = const() {"value":0}
  v88:u64 = const() {"value":4294967288}
  v89:u64 = call(v76,v87,v88) {"function":"f73"}
  ret(v87)
block b11(v81:mutbuf,v82:mutbuf,v83:u64,v85:u64)
  v90:u64 = const() {"value":1}
  v91:u64 = int.add.wrap(v85,v90)
  jump b3(v81,v82,v83,v91)
end
fn f86(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v2) {"function":"f78"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.ne(v3,v5)
  v7:u64 = const() {"value":16}
  v8:bool = compare.ne(v4,v7)
  v9:bool = bool.and(v6,v8)
  v10:bool = compare.eq(v3,v5)
  v11:u64 = const() {"value":15}
  v12:bool = compare.ne(v4,v11)
  v13:bool = bool.and(v10,v12)
  v14:bool = bool.and(v13,v8)
  v15:bool = bool.or(v9,v14)
  branch v15 b1(v0,v1) b2(v0,v1,v2)
block b1(v16:mutbuf,v17:mutbuf)
  v26:u64 = const() {"value":0}
  v27:u64 = const() {"value":4294967289}
  v28:u64 = call(v17,v26,v27) {"function":"f73"}
  ret(v26)
block b2(v21:mutbuf,v22:mutbuf,v23:u64)
  v29:u64 = call(v22,v23) {"function":"f84"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.ne(v29,v30)
  branch v31 b3(v21,v22) b4(v21,v22)
block b3(v32:mutbuf,v33:mutbuf)
  v42:u64 = const() {"value":0}
  v43:u64 = const() {"value":4294967288}
  v44:u64 = call(v33,v42,v43) {"function":"f73"}
  ret(v42)
block b4(v37:mutbuf,v38:mutbuf)
  v45:u64 = const() {"value":1}
  ret(v45)
end
fn f87(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v2) {"function":"f78"}
  v7:u64 = const() {"value":14}
  v8:bool = compare.eq(v6,v7)
  v9:u64 = const() {"value":0}
  v10:bool = compare.eq(v5,v9)
  v11:u64 = const() {"value":13}
  v12:bool = compare.eq(v6,v11)
  v13:u64 = const() {"value":16}
  v14:bool = compare.eq(v6,v13)
  v15:bool = bool.or(v12,v14)
  v16:bool = compare.eq(v4,v9)
  v17:u64 = const() {"value":15}
  v18:bool = compare.eq(v6,v17)
  v19:bool = bool.and(v16,v18)
  v20:bool = bool.or(v15,v19)
  v21:bool = select(v10,v20,v8)
  v22:bool = const() {"value":false}
  v23:bool = compare.eq(v21,v22)
  branch v23 b1(v0,v1) b2(v0,v1,v2,v3,v4)
block b1(v24:mutbuf,v25:mutbuf)
  v40:u64 = const() {"value":0}
  v41:u64 = const() {"value":4294967288}
  v42:u64 = call(v25,v40,v41) {"function":"f73"}
  ret(v40)
block b2(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64)
  v43:u64 = const() {"value":112}
  v44:u64 = call(v33,v43) {"function":"f72"}
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = call(v33,v43,v46) {"function":"f73"}
  v48:u64 = call(v33,v34) {"function":"f75"}
  v49:u64 = const() {"value":96}
  v50:u64 = int.add.wrap(v48,v49)
  v51:u64 = call(v33,v50,v44) {"function":"f73"}
  v52:u64 = const() {"value":24}
  v53:u64 = call(v33,v34,v52) {"function":"f80"}
  jump b3(v32,v33,v34,v35,v36,v44,v53)
block b3(v54:mutbuf,v55:mutbuf,v56:u64,v57:u64,v58:u64,v62:u64,v63:u64)
  v64:u64 = const() {"value":18446744073709551615}
  v65:bool = compare.ne(v63,v64)
  branch v65 b4(v54,v55,v56,v57,v58,v62,v63) b5(v54,v55,v56,v57,v58,v62)
block b4(v66:mutbuf,v67:mutbuf,v68:u64,v69:u64,v70:u64,v74:u64,v75:u64)
  v86:u64 = call(v67,v75) {"function":"f79"}
  v87:u64 = const() {"value":0}
  v88:bool = compare.eq(v86,v87)
  branch v88 b6(v66,v67) b7(v66,v67,v68,v69,v70,v74,v75)
block b5(v76:mutbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64,v84:u64)
  v146:u64 = const() {"value":16}
  v147:u64 = call(v77,v78,v146) {"function":"f80"}
  v148:u64 = const() {"value":0}
  jump b10(v76,v77,v78,v79,v80,v84,v147,v148)
block b6(v89:mutbuf,v90:mutbuf)
  v109:u64 = const() {"value":0}
  v110:u64 = const() {"value":4294967288}
  v111:u64 = call(v90,v109,v110) {"function":"f73"}
  ret(v109)
block b7(v99:mutbuf,v100:mutbuf,v101:u64,v102:u64,v103:u64,v107:u64,v108:u64)
  v112:u64 = call(v100,v108) {"function":"f75"}
  v113:u64 = const() {"value":96}
  v114:u64 = int.add.wrap(v112,v113)
  v115:u64 = call(v100,v114) {"function":"f72"}
  v116:bool = compare.eq(v115,v107)
  branch v116 b8(v99,v100) b9(v99,v100,v101,v102,v103,v107,v108)
block b8(v117:mutbuf,v118:mutbuf)
  v137:u64 = const() {"value":0}
  v138:u64 = const() {"value":4294967288}
  v139:u64 = call(v118,v137,v138) {"function":"f73"}
  ret(v137)
block b9(v127:mutbuf,v128:mutbuf,v129:u64,v130:u64,v131:u64,v135:u64,v136:u64)
  v140:u64 = call(v128,v136) {"function":"f75"}
  v141:u64 = const() {"value":96}
  v142:u64 = int.add.wrap(v140,v141)
  v143:u64 = call(v128,v142,v135) {"function":"f73"}
  v144:u64 = const() {"value":24}
  v145:u64 = call(v128,v136,v144) {"function":"f80"}
  jump b3(v127,v128,v129,v130,v131,v135,v145)
block b10(v149:mutbuf,v150:mutbuf,v151:u64,v152:u64,v153:u64,v157:u64,v159:u64,v160:u64)
  v161:u64 = const() {"value":64}
  v162:u64 = call(v150,v161) {"function":"f72"}
  v163:bool = compare.lt(v160,v162)
  branch v163 b11(v149,v150,v151,v152,v153,v157,v159,v160) b12(v149,v150,v151,v152,v159)
block b11(v164:mutbuf,v165:mutbuf,v166:u64,v167:u64,v168:u64,v172:u64,v174:u64,v175:u64)
  v188:u64 = call(v165,v175) {"function":"f83"}
  v189:u64 = call(v165,v188) {"function":"f79"}
  v190:u64 = const() {"value":0}
  v191:bool = compare.ne(v189,v190)
  branch v191 b13(v164,v165,v166,v167,v168,v172,v174,v175,v188) b14(v164,v165,v166,v167,v168,v172,v174,v175,v188,v191)
block b12(v176:mutbuf,v177:mutbuf,v178:u64,v179:u64,v186:u64)
  v359:u64 = const() {"value":0}
  v360:u64 = const() {"value":40}
  v361:u64 = call(v177,v178,v360) {"function":"f80"}
  v362:u64 = call(v177,v179,v186,v178,v359,v361) {"function":"f81"}
  v363:u64 = const() {"value":1}
  ret(v363)
block b13(v192:mutbuf,v193:mutbuf,v194:u64,v195:u64,v196:u64,v200:u64,v202:u64,v203:u64,v204:u64)
  v220:u64 = const() {"value":16}
  v221:u64 = call(v193,v204,v220) {"function":"f80"}
  v222:bool = compare.eq(v221,v202)
  jump b14(v192,v193,v194,v195,v196,v200,v202,v203,v204,v222)
block b14(v206:mutbuf,v207:mutbuf,v208:u64,v209:u64,v210:u64,v214:u64,v216:u64,v217:u64,v218:u64,v219:bool)
  branch v219 b15(v206,v207,v208,v209,v210,v214,v216,v217,v218) b16(v206,v207,v208,v209,v210,v214,v216,v217,v218,v219)
block b15(v223:mutbuf,v224:mutbuf,v225:u64,v226:u64,v227:u64,v231:u64,v233:u64,v234:u64,v235:u64)
  v251:u64 = call(v224,v235) {"function":"f75"}
  v252:u64 = const() {"value":96}
  v253:u64 = int.add.wrap(v251,v252)
  v254:u64 = call(v224,v253) {"function":"f72"}
  v255:bool = compare.ne(v254,v231)
  jump b16(v223,v224,v225,v226,v227,v231,v233,v234,v235,v255)
block b16(v237:mutbuf,v238:mutbuf,v239:u64,v240:u64,v241:u64,v245:u64,v247:u64,v248:u64,v249:u64,v250:bool)
  branch v250 b17(v237,v238,v239,v240,v241,v245,v247,v248,v249) b23(v237,v238,v239,v240,v241,v245,v247,v248)
block b17(v256:mutbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64,v264:u64,v266:u64,v267:u64,v268:u64)
  v282:u64 = const() {"value":0}
  v283:bool = compare.ne(v260,v282)
  branch v283 b20(v256,v257,v258,v259,v260,v264,v266,v267,v283) b19(v256,v257,v258,v259,v260,v264,v266,v267,v268)
block b19(v284:mutbuf,v285:mutbuf,v286:u64,v287:u64,v288:u64,v292:u64,v294:u64,v295:u64,v296:u64)
  v312:u64 = call(v284,v296) {"function":"f78"}
  v313:u64 = const() {"value":16}
  v314:bool = compare.eq(v312,v313)
  jump b20(v284,v285,v286,v287,v288,v292,v294,v295,v314)
block b20(v298:mutbuf,v299:mutbuf,v300:u64,v301:u64,v302:u64,v306:u64,v308:u64,v309:u64,v311:bool)
  branch v311 b21(v298,v299) b23(v298,v299,v300,v301,v302,v306,v308,v309)
block b21(v315:mutbuf,v316:mutbuf)
  v341:u64 = const() {"value":0}
  v342:u64 = const() {"value":4294967288}
  v343:u64 = call(v316,v341,v342) {"function":"f73"}
  ret(v341)
block b23(v344:mutbuf,v345:mutbuf,v346:u64,v347:u64,v348:u64,v352:u64,v354:u64,v355:u64)
  v357:u64 = const() {"value":1}
  v358:u64 = int.add.wrap(v355,v357)
  jump b10(v344,v345,v346,v347,v348,v352,v354,v358)
end
fn f88(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f48"}
  jump b1(v0,v2,v3)
block b1(v4:mutbuf,v6:u64,v7:u64)
  v8:u64 = const() {"value":0}
  v9:bool = compare.ne(v6,v8)
  v10:u64 = const() {"value":18446744073709551615}
  v11:bool = compare.ne(v7,v10)
  v12:bool = bool.and(v9,v11)
  branch v12 b2(v4,v6,v7) b3(v4,v7)
block b2(v13:mutbuf,v15:u64,v16:u64)
  v21:u64 = call(v13,v16) {"function":"f58"}
  v22:u64 = const() {"value":1}
  v23:u64 = int.sub.wrap(v15,v22)
  jump b1(v13,v23,v21)
block b3(v17:mutbuf,v20:u64)
  ret(v20)
end
fn f89(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":65536}
  v5:u64 = call(v0,v2,v4) {"function":"f49"}
  v6:u64 = call(v0,v5,v3) {"function":"f88"}
  v7:u64 = const() {"value":16}
  v8:u64 = call(v0,v6,v7) {"function":"f49"}
  v9:u64 = call(v0,v1,v8) {"function":"f76"}
  ret(v9)
end
fn f90(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":32768}
  v5:u64 = call(v0,v2,v4) {"function":"f49"}
  v6:u64 = call(v0,v5,v3) {"function":"f88"}
  v7:u64 = call(v0,v1,v6) {"function":"f76"}
  ret(v7)
end
fn f91(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":131072}
  v8:u64 = call(v1,v3,v7) {"function":"f49"}
  v9:u64 = const() {"value":40}
  v10:u64 = int.shr.checked(v5,v9)
  v11:u64 = const() {"value":255}
  v12:u64 = bit.and(v10,v11)
  v13:u64 = call(v1,v8) {"function":"f47"}
  v14:u64 = const() {"value":0}
  v15:bool = compare.eq(v12,v14)
  v16:u64 = const() {"value":1}
  v17:u64 = select(v15,v14,v16)
  v18:bool = compare.ne(v13,v17)
  branch v18 b1(v0,v1,v2) b2(v0,v1,v2,v3,v4,v5,v6,v8,v12)
block b1(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v37:u64 = const() {"value":0}
  v38:u64 = const() {"value":4294967291}
  v39:u64 = call(v21,v37,v38) {"function":"f73"}
  ret(v37)
block b2(v28:readbuf,v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v40:u64 = call(v29,v35) {"function":"f48"}
  v41:u64 = const() {"value":0}
  v42:bool = compare.ne(v36,v41)
  branch v42 b3(v28,v29,v30,v31,v32,v33,v34,v36,v40) b7(v28,v29,v30,v31,v32,v33,v34,v40)
block b3(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64,v51:u64,v52:u64)
  v63:u64 = call(v44,v52) {"function":"f104"}
  v64:bool = compare.ne(v63,v51)
  branch v64 b5(v43,v44,v45) b7(v43,v44,v45,v46,v47,v48,v49,v52)
block b5(v65:readbuf,v66:mutbuf,v67:mutbuf)
  v85:u64 = const() {"value":0}
  v86:u64 = const() {"value":4294967291}
  v87:u64 = call(v67,v85,v86) {"function":"f73"}
  ret(v85)
block b7(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v92:u64,v93:u64,v94:u64,v97:u64)
  v98:u64 = const() {"value":32768}
  v99:u64 = call(v89,v91,v98) {"function":"f49"}
  v100:u64 = const() {"value":65536}
  v101:u64 = call(v89,v91,v100) {"function":"f49"}
  v102:u64 = const() {"value":56}
  v103:u64 = int.shr.checked(v92,v102)
  v104:u64 = const() {"value":32}
  v105:u64 = int.shr.checked(v93,v104)
  v106:u64 = const() {"value":255}
  v107:u64 = bit.and(v105,v106)
  v108:bool = compare.ne(v103,v106)
  branch v108 b8(v88,v89,v90,v91,v92,v93,v94,v97,v99,v101,v103,v107) b17(v88,v89,v90,v91,v93,v94,v97,v101,v107)
block b8(v109:readbuf,v110:mutbuf,v111:mutbuf,v112:u64,v113:u64,v114:u64,v115:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64)
  v137:u64 = call(v110,v119) {"function":"f47"}
  v138:bool = compare.ne(v137,v121)
  branch v138 b10(v109,v110,v111) b11(v109,v110,v111,v112,v113,v114,v115,v118,v120,v121,v122)
block b10(v139:readbuf,v140:mutbuf,v141:mutbuf)
  v167:u64 = const() {"value":0}
  v168:u64 = const() {"value":4294967289}
  v169:u64 = call(v141,v167,v168) {"function":"f73"}
  ret(v167)
block b11(v153:readbuf,v154:mutbuf,v155:mutbuf,v156:u64,v157:u64,v158:u64,v159:u64,v162:u64,v164:u64,v165:u64,v166:u64)
  v170:u64 = const() {"value":0}
  jump b12(v153,v154,v155,v156,v157,v158,v159,v162,v164,v165,v166,v170)
block b12(v171:readbuf,v172:mutbuf,v173:mutbuf,v174:u64,v175:u64,v176:u64,v177:u64,v180:u64,v182:u64,v183:u64,v184:u64,v185:u64)
  v186:bool = compare.lt(v185,v183)
  branch v186 b13(v171,v172,v173,v174,v175,v176,v177,v180,v182,v183,v184,v185) b17(v171,v172,v173,v174,v176,v177,v180,v182,v184)
block b13(v187:readbuf,v188:mutbuf,v189:mutbuf,v190:u64,v191:u64,v192:u64,v193:u64,v196:u64,v198:u64,v199:u64,v200:u64,v201:u64)
  v217:u64 = call(v188,v189,v190,v201) {"function":"f90"}
  v218:u64 = call(v188,v217) {"function":"f78"}
  v219:u64 = const() {"value":8}
  v220:u64 = int.mul.wrap(v201,v219)
  v221:u64 = int.shr.checked(v191,v220)
  v222:u64 = const() {"value":255}
  v223:u64 = bit.and(v221,v222)
  v224:u64 = call(v188,v189,v190,v218,v223) {"function":"f92"}
  v225:u64 = const() {"value":0}
  v226:bool = compare.eq(v224,v225)
  branch v226 b15(v187,v188,v189,v191) b16(v187,v188,v189,v190,v191,v192,v193,v196,v198,v199,v200,v201)
block b15(v227:readbuf,v228:mutbuf,v229:mutbuf,v231:u64)
  v259:u64 = const() {"value":0}
  v260:u64 = const() {"value":281474976710656}
  v261:u64 = bit.and(v231,v260)
  v262:bool = compare.ne(v261,v259)
  v263:u64 = const() {"value":4294967288}
  v264:u64 = const() {"value":4294967289}
  v265:u64 = select(v262,v263,v264)
  v266:u64 = call(v229,v259,v265) {"function":"f73"}
  ret(v259)
block b16(v243:readbuf,v244:mutbuf,v245:mutbuf,v246:u64,v247:u64,v248:u64,v249:u64,v252:u64,v254:u64,v255:u64,v256:u64,v257:u64)
  v267:u64 = const() {"value":1}
  v268:u64 = int.add.wrap(v257,v267)
  jump b12(v243,v244,v245,v246,v247,v248,v249,v252,v254,v255,v256,v268)
block b17(v269:readbuf,v270:mutbuf,v271:mutbuf,v272:u64,v274:u64,v275:u64,v278:u64,v280:u64,v282:u64)
  v283:u64 = const() {"value":255}
  v284:bool = compare.ne(v282,v283)
  branch v284 b18(v269,v270,v271,v272,v274,v275,v278,v280,v282) b27(v269,v270,v271,v272,v274,v275,v278)
block b18(v285:readbuf,v286:mutbuf,v287:mutbuf,v288:u64,v290:u64,v291:u64,v294:u64,v296:u64,v298:u64)
  v313:u64 = call(v286,v296) {"function":"f47"}
  v314:bool = compare.ne(v313,v298)
  branch v314 b20(v285,v286,v287) b21(v285,v286,v287,v288,v290,v291,v294,v298)
block b20(v315:readbuf,v316:mutbuf,v317:mutbuf)
  v343:u64 = const() {"value":0}
  v344:u64 = const() {"value":4294967289}
  v345:u64 = call(v317,v343,v344) {"function":"f73"}
  ret(v343)
block b21(v329:readbuf,v330:mutbuf,v331:mutbuf,v332:u64,v334:u64,v335:u64,v338:u64,v342:u64)
  v346:u64 = const() {"value":0}
  jump b22(v329,v330,v331,v332,v334,v335,v338,v342,v346)
block b22(v347:readbuf,v348:mutbuf,v349:mutbuf,v350:u64,v352:u64,v353:u64,v356:u64,v360:u64,v361:u64)
  v362:bool = compare.lt(v361,v360)
  branch v362 b23(v347,v348,v349,v350,v352,v353,v356,v360,v361) b27(v347,v348,v349,v350,v352,v353,v356)
block b23(v363:readbuf,v364:mutbuf,v365:mutbuf,v366:u64,v368:u64,v369:u64,v372:u64,v376:u64,v377:u64)
  v393:u64 = call(v364,v365,v366,v377) {"function":"f89"}
  v394:u64 = call(v364,v393) {"function":"f78"}
  v395:u64 = const() {"value":8}
  v396:u64 = int.mul.wrap(v377,v395)
  v397:u64 = int.shr.checked(v368,v396)
  v398:u64 = const() {"value":255}
  v399:u64 = bit.and(v397,v398)
  v400:u64 = call(v364,v365,v366,v394,v399) {"function":"f92"}
  v401:u64 = const() {"value":0}
  v402:bool = compare.eq(v400,v401)
  branch v402 b25(v363,v364,v365) b26(v363,v364,v365,v366,v368,v369,v372,v376,v377)
block b25(v403:readbuf,v404:mutbuf,v405:mutbuf)
  v435:u64 = const() {"value":0}
  v436:u64 = const() {"value":4294967289}
  v437:u64 = call(v405,v435,v436) {"function":"f73"}
  ret(v435)
block b26(v419:readbuf,v420:mutbuf,v421:mutbuf,v422:u64,v424:u64,v425:u64,v428:u64,v432:u64,v433:u64)
  v438:u64 = const() {"value":1}
  v439:u64 = int.add.wrap(v433,v438)
  jump b22(v419,v420,v421,v422,v424,v425,v428,v432,v439)
block b27(v440:readbuf,v441:mutbuf,v442:mutbuf,v443:u64,v445:u64,v446:u64,v449:u64)
  v454:u64 = const() {"value":56}
  v455:u64 = int.shr.checked(v445,v454)
  v456:u64 = const() {"value":48}
  v457:u64 = int.shr.checked(v445,v456)
  v458:u64 = const() {"value":255}
  v459:u64 = bit.and(v457,v458)
  v460:u64 = const() {"value":1}
  v461:bool = compare.eq(v455,v460)
  branch v461 b28(v440,v441,v442,v443,v446,v449,v455,v459) b32(v440,v441,v442,v443,v446,v449,v455,v459)
block b28(v462:readbuf,v463:mutbuf,v464:mutbuf,v465:u64,v468:u64,v471:u64,v476:u64,v477:u64)
  v494:u64 = const() {"value":0}
  v495:u64 = call(v463,v464,v465,v494) {"function":"f89"}
  v496:u64 = call(v463,v495) {"function":"f78"}
  v497:u64 = call(v462,v463,v471,v496) {"function":"f93"}
  v498:bool = compare.eq(v497,v494)
  branch v498 b30(v462,v463,v464) b32(v462,v463,v464,v465,v468,v471,v476,v477)
block b30(v499:readbuf,v500:mutbuf,v501:mutbuf)
  v531:u64 = const() {"value":0}
  v532:u64 = const() {"value":4294967289}
  v533:u64 = call(v501,v531,v532) {"function":"f73"}
  ret(v531)
block b32(v534:readbuf,v535:mutbuf,v536:mutbuf,v537:u64,v540:u64,v543:u64,v548:u64,v549:u64)
  v550:u64 = const() {"value":2}
  v551:bool = compare.eq(v548,v550)
  branch v551 b33(v534,v535,v536,v537,v540,v543,v549) b37(v534,v535,v536,v537,v540,v549)
block b33(v552:readbuf,v553:mutbuf,v554:mutbuf,v555:u64,v558:u64,v561:u64,v567:u64)
  v584:u64 = call(v553,v561) {"function":"f105"}
  v585:u64 = const() {"value":0}
  v586:bool = compare.eq(v584,v585)
  branch v586 b35(v552,v553,v554) b36(v552,v553,v554,v555,v558,v567,v584)
block b35(v587:readbuf,v588:mutbuf,v589:mutbuf)
  v621:u64 = const() {"value":0}
  v622:u64 = const() {"value":4294967289}
  v623:u64 = call(v589,v621,v622) {"function":"f73"}
  ret(v621)
block b36(v604:readbuf,v605:mutbuf,v606:mutbuf,v607:u64,v610:u64,v619:u64,v620:u64)
  v624:u64 = const() {"value":1}
  v625:bool = compare.eq(v620,v624)
  v626:u64 = const() {"value":8}
  v627:u64 = bit.or(v619,v626)
  v628:u64 = select(v625,v627,v619)
  jump b37(v604,v605,v606,v607,v610,v628)
block b37(v629:readbuf,v630:mutbuf,v631:mutbuf,v632:u64,v635:u64,v644:u64)
  v645:u64 = const() {"value":72}
  v646:u64 = call(v631,v645) {"function":"f72"}
  v647:u64 = bit.or(v646,v644)
  v648:u64 = call(v631,v645,v647) {"function":"f73"}
  v649:u64 = const() {"value":16}
  v650:u64 = int.shr.checked(v635,v649)
  v651:u64 = call(v630,v631,v632,v650) {"function":"f94"}
  v652:u64 = const() {"value":0}
  v653:u64 = call(v631,v652) {"function":"f72"}
  v654:bool = compare.ne(v653,v652)
  branch v654 b38(v629,v630,v631) b39(v629,v630,v631,v632,v635)
block b38(v655:readbuf,v656:mutbuf,v657:mutbuf)
  v687:u64 = const() {"value":0}
  ret(v687)
block b39(v671:readbuf,v672:mutbuf,v673:mutbuf,v674:u64,v677:u64)
  v688:u64 = const() {"value":255}
  v689:u64 = bit.and(v677,v688)
  v690:u64 = const() {"value":8}
  v691:u64 = int.shr.checked(v677,v690)
  v692:u64 = const() {"value":1}
  v693:u64 = bit.and(v691,v692)
  v694:u64 = call(v672,v673,v674,v689,v693) {"function":"f95"}
  v695:u64 = const() {"value":0}
  ret(v695)
end
fn f92(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":32}
  v6:bool = compare.ge(v4,v5)
  branch v6 b1(v0,v1,v2,v3,v4) b2(v0,v1,v3,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v17:u64 = const() {"value":32}
  v18:u64 = int.sub.wrap(v11,v17)
  v19:u64 = call(v7,v8,v9,v18) {"function":"f90"}
  v20:u64 = call(v7,v19) {"function":"f78"}
  v21:bool = compare.eq(v10,v20)
  v22:u64 = const() {"value":1}
  v23:u64 = const() {"value":0}
  v24:u64 = select(v21,v22,v23)
  ret(v24)
block b2(v12:mutbuf,v13:mutbuf,v15:u64,v16:u64)
  v25:u64 = const() {"value":17}
  v26:bool = compare.ge(v16,v25)
  branch v26 b3(v12,v13,v15,v16) b4(v12,v13,v15,v16)
block b3(v27:mutbuf,v28:mutbuf,v30:u64,v31:u64)
  v37:u64 = call(v30,v31) {"function":"f106"}
  ret(v37)
block b4(v32:mutbuf,v33:mutbuf,v35:u64,v36:u64)
  v38:bool = compare.eq(v35,v36)
  v39:u64 = const() {"value":1}
  v40:u64 = const() {"value":0}
  v41:u64 = select(v38,v39,v40)
  ret(v41)
end
fn f93(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":11}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1,v2) b2(v0,v1,v2,v3)
block b1(v6:readbuf,v7:mutbuf,v8:u64)
  v14:u64 = call(v7,v8) {"function":"f46"}
  v15:u64 = const() {"value":1}
  v16:bool = compare.eq(v14,v15)
  branch v16 b4(v6,v7,v16) b3(v6,v7,v8)
block b2(v10:readbuf,v11:mutbuf,v12:u64,v13:u64)
  v33:u64 = const() {"value":12}
  v34:bool = compare.eq(v13,v33)
  branch v34 b5(v10,v11,v12) b6(v10,v11,v12,v13)
block b3(v17:readbuf,v18:mutbuf,v19:u64)
  v27:u64 = call(v18,v19) {"function":"f46"}
  v28:u64 = const() {"value":2}
  v29:bool = compare.eq(v27,v28)
  jump b4(v17,v18,v29)
block b4(v22:readbuf,v23:mutbuf,v26:bool)
  v30:u64 = const() {"value":1}
  v31:u64 = const() {"value":0}
  v32:u64 = select(v26,v30,v31)
  ret(v32)
block b5(v35:readbuf,v36:mutbuf,v37:u64)
  v43:u64 = call(v36,v37) {"function":"f46"}
  v44:u64 = const() {"value":0}
  v45:bool = compare.eq(v43,v44)
  v46:u64 = const() {"value":1}
  v47:u64 = select(v45,v46,v44)
  ret(v47)
block b6(v39:readbuf,v40:mutbuf,v41:u64,v42:u64)
  v48:u64 = call(v40,v41) {"function":"f46"}
  v49:u64 = const() {"value":3}
  v50:bool = compare.ne(v48,v49)
  branch v50 b8(v39,v40,v41,v42,v50) b7(v39,v40,v41,v42)
block b7(v51:readbuf,v52:mutbuf,v53:u64,v54:u64)
  v61:u64 = const() {"value":0}
  v62:bool = compare.eq(v54,v61)
  jump b8(v51,v52,v53,v54,v62)
block b8(v56:readbuf,v57:mutbuf,v58:u64,v59:u64,v60:bool)
  branch v60 b10(v56,v57,v58,v59,v60) b9(v56,v57,v58,v59)
block b9(v63:readbuf,v64:mutbuf,v65:u64,v66:u64)
  v73:u64 = const() {"value":10}
  v74:bool = compare.gt(v66,v73)
  jump b10(v63,v64,v65,v66,v74)
block b10(v68:readbuf,v69:mutbuf,v70:u64,v71:u64,v72:bool)
  branch v72 b11(v68,v69) b12(v68,v69,v70,v71)
block b11(v75:readbuf,v76:mutbuf)
  v83:u64 = const() {"value":0}
  ret(v83)
block b12(v79:readbuf,v80:mutbuf,v81:u64,v82:u64)
  v84:u64 = const() {"value":64}
  v85:u64 = const() {"value":56}
  v86:u64 = int.mul.wrap(v81,v85)
  v87:u64 = int.add.wrap(v84,v86)
  v88:u64 = const() {"value":24}
  v89:u64 = int.add.wrap(v87,v88)
  v90:u64 = call(v80,v89) {"function":"f72"}
  v91:u64 = call(v80,v81) {"function":"f47"}
  v92:u64 = int.add.wrap(v90,v91)
  v93:usize = int.cast(v90) {"mode":"wrap"}
  v94:u8 = buffer.load(v79,v93)
  v95:u64 = int.cast(v94) {"mode":"wrap"}
  v96:u64 = const() {"value":45}
  v97:bool = compare.eq(v95,v96)
  v98:u64 = const() {"value":1}
  v99:u64 = int.add.wrap(v90,v98)
  v100:u64 = select(v97,v99,v90)
  v101:u64 = const() {"value":0}
  v102:u64 = call(v82,v97,v101) {"function":"f107"}
  v103:u64 = call(v82,v97,v98) {"function":"f107"}
  jump b13(v79,v80,v82,v100,v92,v97,v102,v103,v101)
block b13(v104:readbuf,v105:mutbuf,v107:u64,v108:u64,v109:u64,v110:bool,v111:u64,v112:u64,v113:u64)
  v114:bool = compare.lt(v108,v109)
  branch v114 b14(v104,v105,v107,v108,v109,v110,v111,v112,v113) b15(v104,v105,v107,v110,v113)
block b14(v115:readbuf,v116:mutbuf,v118:u64,v119:u64,v120:u64,v121:bool,v122:u64,v123:u64,v124:u64)
  v135:usize = int.cast(v119) {"mode":"wrap"}
  v136:u8 = buffer.load(v115,v135)
  v137:u64 = int.cast(v136) {"mode":"wrap"}
  v138:u64 = const() {"value":48}
  v139:u64 = int.sub.wrap(v137,v138)
  v140:u64 = const() {"value":9}
  v141:bool = compare.gt(v139,v140)
  v142:bool = compare.gt(v124,v122)
  v143:bool = bool.or(v141,v142)
  v144:bool = compare.eq(v124,v122)
  v145:bool = compare.gt(v139,v123)
  v146:bool = bool.and(v144,v145)
  v147:bool = bool.or(v143,v146)
  branch v147 b16(v115,v116) b17(v115,v116,v118,v119,v120,v121,v122,v123,v124,v139)
block b15(v125:readbuf,v126:mutbuf,v128:u64,v131:bool,v134:u64)
  v176:u64 = const() {"value":4}
  v177:bool = compare.gt(v128,v176)
  v178:bool = bool.and(v131,v177)
  v179:u64 = const() {"value":9}
  v180:bool = compare.ne(v128,v179)
  v181:bool = bool.and(v178,v180)
  v182:u64 = const() {"value":0}
  v183:bool = compare.ne(v134,v182)
  v184:bool = bool.and(v181,v183)
  v185:u64 = const() {"value":1}
  v186:u64 = select(v184,v182,v185)
  ret(v186)
block b16(v148:readbuf,v149:mutbuf)
  v170:u64 = const() {"value":0}
  ret(v170)
block b17(v159:readbuf,v160:mutbuf,v162:u64,v163:u64,v164:u64,v165:bool,v166:u64,v167:u64,v168:u64,v169:u64)
  v171:u64 = const() {"value":10}
  v172:u64 = int.mul.wrap(v168,v171)
  v173:u64 = int.add.wrap(v172,v169)
  v174:u64 = const() {"value":1}
  v175:u64 = int.add.wrap(v163,v174)
  jump b13(v159,v160,v162,v175,v164,v165,v166,v167,v173)
end
fn f94(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:mutbuf,v6:u64,v7:u64)
  v8:u64 = const() {"value":0}
  v9:bool = compare.ne(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4,v5)
block b2(v10:mutbuf,v11:mutbuf,v12:u64,v13:u64)
  v18:u64 = const() {"value":255}
  v19:u64 = bit.and(v13,v18)
  v20:u64 = const() {"value":4}
  v21:u64 = int.shr.checked(v19,v20)
  v22:u64 = const() {"value":3}
  v23:u64 = bit.and(v21,v22)
  v24:u64 = call(v10,v11,v12,v23) {"function":"f90"}
  v25:u64 = const() {"value":15}
  v26:u64 = bit.and(v19,v25)
  v27:u64 = const() {"value":1}
  v28:bool = compare.eq(v26,v27)
  branch v28 b4(v10,v11,v12,v13,v19,v24,v26) b6(v10,v11,v12,v13,v19,v24,v26)
block b3(v14:mutbuf,v15:mutbuf)
  v232:u64 = const() {"value":0}
  ret(v232)
block b4(v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64)
  v43:u64 = call(v29,v30,v34) {"function":"f85"}
  jump b6(v29,v30,v31,v32,v33,v34,v35)
block b6(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64)
  v51:u64 = const() {"value":2}
  v52:bool = compare.eq(v50,v51)
  branch v52 b7(v44,v45,v46,v47,v48,v49,v50) b14(v44,v45,v46,v47,v48,v49,v50)
block b7(v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64)
  v67:u64 = const() {"value":32}
  v68:u64 = call(v54,v58,v67) {"function":"f80"}
  v69:u64 = const() {"value":0}
  v70:bool = compare.ne(v68,v69)
  branch v70 b10(v53,v54,v55,v56,v57,v58,v59,v70) b9(v53,v54,v55,v56,v57,v58,v59)
block b9(v71:mutbuf,v72:mutbuf,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64)
  v87:u64 = call(v72,v76) {"function":"f84"}
  v88:u64 = const() {"value":0}
  v89:bool = compare.ne(v87,v88)
  jump b10(v71,v72,v73,v74,v75,v76,v77,v89)
block b10(v79:mutbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:bool)
  branch v86 b11(v79,v80,v81,v82,v83,v84,v85) b14(v79,v80,v81,v82,v83,v84,v85)
block b11(v90:mutbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64)
  v104:u64 = const() {"value":0}
  v105:u64 = const() {"value":4294967288}
  v106:u64 = call(v91,v104,v105) {"function":"f73"}
  jump b14(v90,v91,v92,v93,v94,v95,v96)
block b14(v114:mutbuf,v115:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v121:u64 = const() {"value":3}
  v122:bool = compare.eq(v120,v121)
  v123:u64 = const() {"value":4}
  v124:bool = compare.eq(v120,v123)
  v125:bool = bool.or(v122,v124)
  branch v125 b15(v114,v115,v116,v117,v118,v119,v120) b17(v114,v115,v116,v117,v118,v119,v120)
block b15(v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64)
  v140:u64 = const() {"value":4}
  v141:bool = compare.eq(v132,v140)
  v142:u64 = const() {"value":1}
  v143:u64 = const() {"value":0}
  v144:u64 = select(v141,v142,v143)
  v145:u64 = call(v126,v127,v131,v144) {"function":"f86"}
  jump b17(v126,v127,v128,v129,v130,v131,v132)
block b17(v146:mutbuf,v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v153:u64 = const() {"value":5}
  v154:bool = compare.eq(v152,v153)
  branch v154 b18(v146,v147,v148,v149,v150,v151) b23(v146,v147,v148,v149)
block b18(v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64)
  v169:u64 = const() {"value":6}
  v170:u64 = int.shr.checked(v159,v169)
  v171:u64 = const() {"value":3}
  v172:u64 = bit.and(v170,v171)
  v173:u64 = call(v155,v156,v157,v172) {"function":"f90"}
  v174:u64 = const() {"value":16}
  v175:u64 = call(v156,v160,v174) {"function":"f80"}
  v176:u64 = call(v156,v173,v174) {"function":"f80"}
  v177:bool = compare.eq(v175,v176)
  branch v177 b20(v155,v156,v157,v158) b23(v155,v156,v157,v158)
block b20(v178:mutbuf,v179:mutbuf,v180:u64,v181:u64)
  v194:u64 = const() {"value":0}
  v195:u64 = const() {"value":4294967288}
  v196:u64 = call(v179,v194,v195) {"function":"f73"}
  jump b23(v178,v179,v180,v181)
block b23(v205:mutbuf,v206:mutbuf,v207:u64,v208:u64)
  v212:u64 = const() {"value":0}
  v213:u64 = call(v206,v212) {"function":"f72"}
  v214:bool = compare.ne(v213,v212)
  branch v214 b24(v205,v206) b25(v205,v206,v207,v208)
block b24(v215:mutbuf,v216:mutbuf)
  v229:u64 = const() {"value":0}
  ret(v229)
block b25(v222:mutbuf,v223:mutbuf,v224:u64,v225:u64)
  v230:u64 = const() {"value":8}
  v231:u64 = int.shr.checked(v225,v230)
  jump b1(v222,v223,v224,v231)
end
fn f95(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":1}
  v6:bool = compare.eq(v3,v5)
  v7:u64 = const() {"value":2}
  v8:bool = compare.eq(v3,v7)
  v9:bool = bool.or(v6,v8)
  branch v9 b1(v0,v1,v2,v3,v4) b3(v0,v1,v2,v3,v4)
block b1(v10:mutbuf,v11:mutbuf,v12:u64,v13:u64,v14:u64)
  v20:u64 = const() {"value":0}
  v21:u64 = call(v10,v11,v12,v20) {"function":"f89"}
  v22:u64 = const() {"value":18446744073709551615}
  v23:u64 = call(v11,v21,v21,v22,v20,v22) {"function":"f81"}
  jump b3(v10,v11,v12,v13,v14)
block b3(v24:mutbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64)
  v29:u64 = const() {"value":3}
  v30:bool = compare.eq(v27,v29)
  branch v30 b4(v24,v25,v26,v27,v28) b17(v24,v25,v26,v27,v28)
block b4(v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v41:u64 = const() {"value":32768}
  v42:u64 = call(v31,v33,v41) {"function":"f49"}
  v43:u64 = call(v31,v42) {"function":"f48"}
  jump b6(v31,v32,v33,v34,v35,v43)
block b6(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64)
  v50:u64 = const() {"value":18446744073709551615}
  v51:bool = compare.ne(v49,v50)
  branch v51 b7(v44,v45,v46,v47,v48,v49) b8(v44,v45,v46,v47,v48)
block b7(v52:mutbuf,v53:mutbuf,v54:u64,v55:u64,v56:u64,v57:u64)
  v64:u64 = call(v52,v53,v57) {"function":"f76"}
  v65:u64 = call(v53,v64) {"function":"f75"}
  v66:u64 = const() {"value":8}
  v67:u64 = int.add.wrap(v65,v66)
  v68:u64 = const() {"value":0}
  v69:u64 = call(v53,v67,v68) {"function":"f73"}
  v70:u64 = call(v52,v57) {"function":"f58"}
  jump b6(v52,v53,v54,v55,v56,v70)
block b8(v58:mutbuf,v59:mutbuf,v60:u64,v61:u64,v62:u64)
  v71:u64 = const() {"value":65536}
  v72:u64 = call(v58,v60,v71) {"function":"f49"}
  v73:u64 = call(v58,v72) {"function":"f48"}
  jump b9(v58,v59,v60,v61,v62,v73)
block b9(v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v80:u64)
  v81:u64 = const() {"value":18446744073709551615}
  v82:bool = compare.ne(v80,v81)
  branch v82 b10(v74,v75,v76,v77,v78,v80) b17(v74,v75,v76,v77,v78)
block b10(v83:mutbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64,v89:u64)
  v97:u64 = const() {"value":16777216}
  v98:u64 = call(v83,v89,v97) {"function":"f49"}
  v99:u64 = call(v83,v98) {"function":"f54"}
  v100:u64 = const() {"value":13}
  v101:bool = compare.eq(v99,v100)
  branch v101 b13(v83,v84,v85,v86,v87,v89,v101) b12(v83,v84,v85,v86,v87,v89)
block b12(v102:mutbuf,v103:mutbuf,v104:u64,v105:u64,v106:u64,v108:u64)
  v118:u64 = const() {"value":16777216}
  v119:u64 = call(v102,v108,v118) {"function":"f49"}
  v120:u64 = call(v102,v119) {"function":"f54"}
  v121:u64 = const() {"value":14}
  v122:bool = compare.eq(v120,v121)
  jump b13(v102,v103,v104,v105,v106,v108,v122)
block b13(v110:mutbuf,v111:mutbuf,v112:u64,v113:u64,v114:u64,v116:u64,v117:bool)
  branch v117 b14(v110,v111,v112,v113,v114,v116) b16(v110,v111,v112,v113,v114,v116)
block b14(v123:mutbuf,v124:mutbuf,v125:u64,v126:u64,v127:u64,v129:u64)
  v137:u64 = const() {"value":16}
  v138:u64 = call(v123,v129,v137) {"function":"f49"}
  v139:u64 = call(v123,v124,v138) {"function":"f76"}
  v140:u64 = const() {"value":18446744073709551615}
  v141:u64 = const() {"value":0}
  v142:u64 = call(v124,v139,v139,v140,v141,v140) {"function":"f81"}
  jump b16(v123,v124,v125,v126,v127,v129)
block b16(v143:mutbuf,v144:mutbuf,v145:u64,v146:u64,v147:u64,v149:u64)
  v150:u64 = call(v143,v149) {"function":"f58"}
  jump b9(v143,v144,v145,v146,v147,v150)
block b17(v151:mutbuf,v152:mutbuf,v153:u64,v154:u64,v155:u64)
  v156:u64 = const() {"value":4}
  v157:bool = compare.eq(v154,v156)
  v158:u64 = const() {"value":5}
  v159:bool = compare.eq(v154,v158)
  v160:bool = bool.or(v157,v159)
  branch v160 b18(v151,v152,v153,v154,v155) b20(v151,v152,v153,v154)
block b18(v161:mutbuf,v162:mutbuf,v163:u64,v164:u64,v165:u64)
  v171:u64 = const() {"value":0}
  v172:u64 = call(v161,v162,v163,v171) {"function":"f90"}
  v173:u64 = call(v161,v162,v163,v171) {"function":"f89"}
  v174:u64 = const() {"value":4}
  v175:bool = compare.eq(v164,v174)
  v176:u64 = const() {"value":1}
  v177:u64 = select(v175,v176,v171)
  v178:u64 = call(v161,v162,v172,v173,v165,v177) {"function":"f87"}
  jump b20(v161,v162,v163,v164)
block b20(v179:mutbuf,v180:mutbuf,v181:u64,v182:u64)
  v184:u64 = const() {"value":6}
  v185:bool = compare.eq(v182,v184)
  v186:u64 = const() {"value":7}
  v187:bool = compare.eq(v182,v186)
  v188:bool = bool.or(v185,v187)
  v189:u64 = const() {"value":8}
  v190:bool = compare.eq(v182,v189)
  v191:bool = bool.or(v188,v190)
  branch v191 b21(v179,v180,v181,v182) b26(v179,v180,v181,v182)
block b21(v192:mutbuf,v193:mutbuf,v194:u64,v195:u64)
  v202:u64 = const() {"value":0}
  v203:u64 = call(v192,v193,v194,v202) {"function":"f90"}
  v204:u64 = call(v193,v203) {"function":"f75"}
  v205:u64 = const() {"value":8}
  v206:u64 = int.add.wrap(v204,v205)
  v207:u64 = call(v193,v206,v202) {"function":"f73"}
  v208:bool = compare.eq(v195,v205)
  branch v208 b23(v192,v193,v194,v195) b26(v192,v193,v194,v195)
block b23(v209:mutbuf,v210:mutbuf,v211:u64,v212:u64)
  v219:u64 = const() {"value":0}
  v220:u64 = call(v209,v210,v211,v219) {"function":"f89"}
  v221:u64 = const() {"value":18446744073709551615}
  v222:u64 = call(v210,v220,v220,v221,v219,v221) {"function":"f81"}
  jump b26(v209,v210,v211,v212)
block b26(v228:mutbuf,v229:mutbuf,v230:u64,v231:u64)
  v233:u64 = const() {"value":9}
  v234:bool = compare.eq(v231,v233)
  branch v234 b27(v228,v229,v230) b29(v228,v229)
block b27(v235:mutbuf,v236:mutbuf,v237:u64)
  v245:u64 = call(v235,v236,v237) {"function":"f97"}
  jump b29(v235,v236)
block b29(v246:mutbuf,v247:mutbuf)
  v251:u64 = const() {"value":0}
  ret(v251)
end
fn f96(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v2) {"function":"f43"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v2)
block b1(v6:mutbuf,v7:mutbuf)
  v12:u64 = const() {"value":0}
  v13:u64 = const() {"value":4294967290}
  v14:u64 = call(v7,v12,v13) {"function":"f73"}
  v15:u64 = const() {"value":18446744073709551615}
  ret(v15)
block b2(v9:mutbuf,v10:mutbuf,v11:u64)
  v16:u64 = const() {"value":96}
  v17:u64 = call(v10,v16) {"function":"f72"}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v10,v16,v18) {"function":"f73"}
  v20:u64 = const() {"value":1}
  v21:u64 = call(v9,v10,v11,v20,v18,v18) {"function":"f45"}
  v22:u64 = call(v10,v16,v17) {"function":"f73"}
  v23:u64 = const() {"value":18446744073709551615}
  v24:bool = compare.eq(v21,v23)
  branch v24 b3(v9,v10,v21) b5(v9,v10,v21)
block b3(v25:mutbuf,v26:mutbuf,v29:u64)
  v35:u64 = const() {"value":0}
  v36:u64 = const() {"value":4294967283}
  v37:u64 = call(v26,v35,v36) {"function":"f73"}
  jump b5(v25,v26,v29)
block b5(v38:mutbuf,v39:mutbuf,v42:u64)
  ret(v42)
end
fn f97(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":131072}
  v4:u64 = call(v0,v2,v3) {"function":"f49"}
  v5:u64 = call(v0,v4) {"function":"f48"}
  v6:u64 = call(v0,v1,v5) {"function":"f96"}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v1,v7) {"function":"f72"}
  v9:bool = compare.ne(v8,v7)
  branch v9 b1(v0,v1) b2(v0,v1,v2,v6)
block b1(v10:mutbuf,v11:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64)
  v19:u64 = const() {"value":32768}
  v20:u64 = call(v14,v16,v19) {"function":"f49"}
  v21:u64 = const() {"value":32}
  v22:u64 = call(v14,v17,v21) {"function":"f49"}
  v23:u64 = call(v14,v20) {"function":"f47"}
  v24:u64 = call(v14,v22) {"function":"f47"}
  v25:bool = compare.ne(v23,v24)
  branch v25 b3(v14,v15) b4(v14,v15,v16,v17,v20,v22)
block b3(v26:mutbuf,v27:mutbuf)
  v38:u64 = const() {"value":0}
  v39:u64 = const() {"value":4294967283}
  v40:u64 = call(v27,v38,v39) {"function":"f73"}
  ret(v38)
block b4(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64)
  v41:u64 = const() {"value":0}
  jump b5(v32,v33,v34,v35,v36,v37,v41)
block b5(v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64)
  v49:u64 = call(v42,v46) {"function":"f47"}
  v50:bool = compare.lt(v48,v49)
  branch v50 b6(v42,v43,v44,v45,v46,v47,v48) b7(v42,v43,v44,v45,v46,v47)
block b6(v51:mutbuf,v52:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64)
  v65:u64 = call(v51,v52,v53,v57) {"function":"f90"}
  v66:u64 = call(v51,v65) {"function":"f78"}
  v67:u64 = call(v51,v56,v57) {"function":"f88"}
  v68:u64 = const() {"value":16777216}
  v69:u64 = call(v51,v67,v68) {"function":"f49"}
  v70:u64 = call(v51,v69) {"function":"f54"}
  v71:bool = compare.ne(v66,v70)
  v72:u64 = const() {"value":15}
  v73:bool = compare.ne(v70,v72)
  v74:u64 = const() {"value":16}
  v75:bool = compare.ne(v66,v74)
  v76:bool = bool.or(v73,v75)
  v77:bool = bool.and(v71,v76)
  branch v77 b8(v51,v52) b9(v51,v52,v53,v54,v55,v56,v57,v65,v66,v70)
block b7(v58:mutbuf,v59:mutbuf,v60:u64,v61:u64,v62:u64,v63:u64)
  v400:u64 = const() {"value":65536}
  v401:u64 = call(v58,v60,v400) {"function":"f49"}
  v402:u64 = const() {"value":64}
  v403:u64 = call(v58,v61,v402) {"function":"f49"}
  v404:u64 = call(v58,v401) {"function":"f47"}
  v405:u64 = call(v58,v403) {"function":"f47"}
  v406:bool = compare.ne(v404,v405)
  branch v406 b30(v58,v59) b31(v58,v59,v60,v61,v62,v63,v401,v403)
block b8(v78:mutbuf,v79:mutbuf)
  v98:u64 = const() {"value":0}
  v99:u64 = const() {"value":4294967283}
  v100:u64 = call(v79,v98,v99) {"function":"f73"}
  ret(v98)
block b9(v88:mutbuf,v89:mutbuf,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64)
  v101:u64 = const() {"value":13}
  v102:bool = compare.eq(v96,v101)
  v103:u64 = const() {"value":14}
  v104:bool = compare.eq(v96,v103)
  v105:bool = bool.or(v102,v104)
  branch v105 b10(v88,v89,v90,v91,v92,v93,v94,v95,v96,v97) b12(v88,v89,v90,v91,v92,v93,v94,v95,v96,v97)
block b10(v106:mutbuf,v107:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64)
  v126:u64 = call(v106,v107,v113) {"function":"f85"}
  jump b12(v106,v107,v108,v109,v110,v111,v112,v113,v114,v115)
block b12(v127:mutbuf,v128:mutbuf,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64)
  v137:u64 = const() {"value":15}
  v138:bool = compare.eq(v135,v137)
  v139:u64 = const() {"value":16}
  v140:bool = compare.eq(v135,v139)
  v141:bool = bool.or(v138,v140)
  branch v141 b13(v127,v128,v129,v130,v131,v132,v133,v134,v135,v136) b15(v127,v128,v129,v130,v131,v132,v133,v134,v135,v136)
block b13(v142:mutbuf,v143:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64)
  v162:u64 = const() {"value":16}
  v163:bool = compare.eq(v151,v162)
  v164:u64 = const() {"value":1}
  v165:u64 = const() {"value":0}
  v166:u64 = select(v163,v164,v165)
  v167:u64 = call(v142,v143,v149,v166) {"function":"f86"}
  jump b15(v142,v143,v144,v145,v146,v147,v148,v149,v150,v151)
block b15(v168:mutbuf,v169:mutbuf,v170:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64)
  v178:u64 = const() {"value":0}
  v179:u64 = call(v169,v178) {"function":"f72"}
  v180:bool = compare.ne(v179,v178)
  branch v180 b16(v168,v169) b17(v168,v169,v170,v171,v172,v173,v174,v175,v176,v177)
block b16(v181:mutbuf,v182:mutbuf)
  v201:u64 = const() {"value":0}
  ret(v201)
block b17(v191:mutbuf,v192:mutbuf,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64)
  v202:u64 = const() {"value":0}
  jump b18(v191,v192,v193,v194,v195,v196,v197,v198,v199,v200,v202)
block b18(v203:mutbuf,v204:mutbuf,v205:u64,v206:u64,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64)
  v214:bool = compare.lt(v213,v209)
  branch v214 b19(v203,v204,v205,v206,v207,v208,v209,v210,v211,v212,v213) b20(v203,v204,v205,v206,v207,v208,v209)
block b19(v215:mutbuf,v216:mutbuf,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64)
  v237:u64 = call(v215,v216,v217,v225) {"function":"f90"}
  v238:u64 = call(v215,v237) {"function":"f78"}
  v239:u64 = const() {"value":13}
  v240:bool = compare.eq(v223,v239)
  v241:u64 = const() {"value":14}
  v242:bool = compare.eq(v223,v241)
  v243:bool = bool.or(v240,v242)
  v244:bool = compare.eq(v237,v222)
  v245:bool = bool.and(v243,v244)
  branch v245 b21(v215,v216) b22(v215,v216,v217,v218,v219,v220,v221,v222,v223,v224,v225,v237,v238)
block b20(v226:mutbuf,v227:mutbuf,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64)
  v398:u64 = const() {"value":1}
  v399:u64 = int.add.wrap(v232,v398)
  jump b5(v226,v227,v228,v229,v230,v231,v399)
block b21(v246:mutbuf,v247:mutbuf)
  v272:u64 = const() {"value":0}
  v273:u64 = const() {"value":4294967279}
  v274:u64 = call(v247,v272,v273) {"function":"f73"}
  ret(v272)
block b22(v259:mutbuf,v260:mutbuf,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64)
  v275:u64 = const() {"value":15}
  v276:bool = compare.eq(v267,v275)
  v277:u64 = const() {"value":16}
  v278:bool = compare.eq(v267,v277)
  v279:bool = bool.or(v276,v278)
  v280:bool = compare.eq(v271,v275)
  v281:bool = compare.eq(v271,v277)
  v282:bool = bool.or(v280,v281)
  v283:bool = bool.and(v279,v282)
  branch v283 b23(v259,v260,v261,v262,v263,v264,v265,v266,v267,v268,v269,v270) b29(v259,v260,v261,v262,v263,v264,v265,v266,v267,v268,v269)
block b23(v284:mutbuf,v285:mutbuf,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64,v294:u64,v295:u64)
  v310:u64 = call(v284,v289,v294) {"function":"f88"}
  v311:u64 = const() {"value":16777216}
  v312:u64 = call(v284,v310,v311) {"function":"f49"}
  v313:u64 = call(v284,v312) {"function":"f54"}
  v314:u64 = const() {"value":16}
  v315:u64 = call(v285,v295,v314) {"function":"f80"}
  v316:u64 = call(v285,v291,v314) {"function":"f80"}
  v317:bool = compare.eq(v315,v316)
  branch v317 b25(v284,v285,v286,v287,v288,v289,v290,v291,v292,v293,v294,v313) b26(v284,v285,v286,v287,v288,v289,v290,v291,v292,v293,v294,v317)
block b25(v318:mutbuf,v319:mutbuf,v320:u64,v321:u64,v322:u64,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64,v328:u64,v331:u64)
  v348:u64 = const() {"value":16}
  v349:bool = compare.eq(v331,v348)
  v350:bool = compare.eq(v327,v348)
  v351:bool = bool.or(v349,v350)
  jump b26(v318,v319,v320,v321,v322,v323,v324,v325,v326,v327,v328,v351)
block b26(v333:mutbuf,v334:mutbuf,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v347:bool)
  branch v347 b27(v333,v334) b29(v333,v334,v335,v336,v337,v338,v339,v340,v341,v342,v343)
block b27(v352:mutbuf,v353:mutbuf)
  v380:u64 = const() {"value":0}
  v381:u64 = const() {"value":4294967288}
  v382:u64 = call(v353,v380,v381) {"function":"f73"}
  ret(v380)
block b29(v383:mutbuf,v384:mutbuf,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64,v391:u64,v392:u64,v393:u64)
  v396:u64 = const() {"value":1}
  v397:u64 = int.add.wrap(v393,v396)
  jump b18(v383,v384,v385,v386,v387,v388,v389,v390,v391,v392,v397)
block b30(v407:mutbuf,v408:mutbuf)
  v425:u64 = const() {"value":0}
  v426:u64 = const() {"value":4294967289}
  v427:u64 = call(v408,v425,v426) {"function":"f73"}
  ret(v425)
block b31(v416:mutbuf,v417:mutbuf,v418:u64,v419:u64,v420:u64,v421:u64,v423:u64,v424:u64)
  v428:u64 = const() {"value":0}
  jump b32(v416,v417,v418,v419,v420,v421,v428,v423,v424)
block b32(v429:mutbuf,v430:mutbuf,v431:u64,v432:u64,v433:u64,v434:u64,v435:u64,v436:u64,v437:u64)
  v438:u64 = call(v429,v437) {"function":"f47"}
  v439:bool = compare.lt(v435,v438)
  branch v439 b33(v429,v430,v431,v432,v433,v434,v435,v436,v437) b34(v429,v430,v431,v432,v433,v434,v436)
block b33(v440:mutbuf,v441:mutbuf,v442:u64,v443:u64,v444:u64,v445:u64,v446:u64,v447:u64,v448:u64)
  v458:u64 = call(v440,v441,v442,v446) {"function":"f89"}
  v459:u64 = call(v440,v458) {"function":"f78"}
  v460:u64 = call(v440,v448,v446) {"function":"f88"}
  v461:u64 = call(v440,v460) {"function":"f54"}
  v462:bool = compare.ne(v459,v461)
  branch v462 b35(v440,v441) b36(v440,v441,v442,v443,v444,v445,v446,v447,v448)
block b34(v449:mutbuf,v450:mutbuf,v451:u64,v452:u64,v453:u64,v454:u64,v456:u64)
  v486:u64 = const() {"value":128}
  v487:u64 = call(v449,v452,v486) {"function":"f49"}
  v488:u64 = call(v449,v487) {"function":"f48"}
  jump b37(v449,v450,v451,v452,v453,v454,v456,v488)
block b35(v463:mutbuf,v464:mutbuf)
  v481:u64 = const() {"value":0}
  v482:u64 = const() {"value":4294967289}
  v483:u64 = call(v464,v481,v482) {"function":"f73"}
  ret(v481)
block b36(v472:mutbuf,v473:mutbuf,v474:u64,v475:u64,v476:u64,v477:u64,v478:u64,v479:u64,v480:u64)
  v484:u64 = const() {"value":1}
  v485:u64 = int.add.wrap(v478,v484)
  jump b32(v472,v473,v474,v475,v476,v477,v485,v479,v480)
block b37(v489:mutbuf,v490:mutbuf,v491:u64,v492:u64,v493:u64,v494:u64,v496:u64,v498:u64)
  v499:u64 = const() {"value":18446744073709551615}
  v500:bool = compare.ne(v498,v499)
  branch v500 b38(v489,v490,v491,v492,v493,v494,v496,v498) b39(v489,v490,v491,v492,v493,v494,v496)
block b38(v501:mutbuf,v502:mutbuf,v503:u64,v504:u64,v505:u64,v506:u64,v508:u64,v510:u64)
  v521:u64 = const() {"value":72}
  v522:u64 = call(v502,v521) {"function":"f72"}
  v523:u64 = call(v501,v510) {"function":"f55"}
  v524:u64 = bit.or(v522,v523)
  v525:u64 = call(v502,v521,v524) {"function":"f73"}
  v526:u64 = call(v501,v510) {"function":"f58"}
  jump b37(v501,v502,v503,v504,v505,v506,v508,v526)
block b39(v511:mutbuf,v512:mutbuf,v513:u64,v514:u64,v515:u64,v516:u64,v518:u64)
  v527:u64 = const() {"value":0}
  jump b40(v511,v512,v513,v514,v515,v516,v527,v518)
block b40(v528:mutbuf,v529:mutbuf,v530:u64,v531:u64,v532:u64,v533:u64,v534:u64,v535:u64)
  v538:u64 = call(v528,v532) {"function":"f47"}
  v539:bool = compare.lt(v534,v538)
  branch v539 b41(v528,v529,v530,v531,v532,v533,v534,v535) b42(v528,v529,v530,v531,v533,v535)
block b41(v540:mutbuf,v541:mutbuf,v542:u64,v543:u64,v544:u64,v545:u64,v546:u64,v547:u64)
  v560:u64 = call(v540,v541,v542,v546) {"function":"f90"}
  v561:u64 = call(v540,v560) {"function":"f78"}
  v562:u64 = const() {"value":13}
  v563:bool = compare.eq(v561,v562)
  branch v563 b44(v540,v541,v542,v543,v544,v545,v546,v547,v560,v563) b43(v540,v541,v542,v543,v544,v545,v546,v547,v560)
block b42(v550:mutbuf,v551:mutbuf,v552:u64,v553:u64,v555:u64,v557:u64)
  v631:u64 = const() {"value":0}
  jump b48(v550,v551,v552,v553,v555,v631,v557)
block b43(v564:mutbuf,v565:mutbuf,v566:u64,v567:u64,v568:u64,v569:u64,v570:u64,v571:u64,v574:u64)
  v588:u64 = call(v564,v574) {"function":"f78"}
  v589:u64 = const() {"value":14}
  v590:bool = compare.eq(v588,v589)
  jump b44(v564,v565,v566,v567,v568,v569,v570,v571,v574,v590)
block b44(v576:mutbuf,v577:mutbuf,v578:u64,v579:u64,v580:u64,v581:u64,v582:u64,v583:u64,v586:u64,v587:bool)
  branch v587 b45(v576,v577,v578,v579,v580,v581,v582,v583,v586) b47(v576,v577,v578,v579,v580,v581,v582,v583)
block b45(v591:mutbuf,v592:mutbuf,v593:u64,v594:u64,v595:u64,v596:u64,v597:u64,v598:u64,v601:u64)
  v613:u64 = call(v592,v601) {"function":"f75"}
  v614:u64 = const() {"value":8}
  v615:u64 = int.add.wrap(v613,v614)
  v616:u64 = const() {"value":0}
  v617:u64 = call(v592,v615,v616) {"function":"f73"}
  jump b47(v591,v592,v593,v594,v595,v596,v597,v598)
block b47(v618:mutbuf,v619:mutbuf,v620:u64,v621:u64,v622:u64,v623:u64,v624:u64,v625:u64)
  v629:u64 = const() {"value":1}
  v630:u64 = int.add.wrap(v624,v629)
  jump b40(v618,v619,v620,v621,v622,v623,v630,v625)
block b48(v632:mutbuf,v633:mutbuf,v634:u64,v635:u64,v637:u64,v638:u64,v639:u64)
  v642:u64 = call(v632,v639) {"function":"f47"}
  v643:bool = compare.lt(v638,v642)
  branch v643 b49(v632,v633,v634,v635,v637,v638,v639) b50(v632,v633)
block b49(v644:mutbuf,v645:mutbuf,v646:u64,v647:u64,v649:u64,v650:u64,v651:u64)
  v664:u64 = call(v644,v645,v646,v650) {"function":"f89"}
  v665:u64 = call(v644,v664) {"function":"f78"}
  v666:u64 = const() {"value":13}
  v667:bool = compare.eq(v665,v666)
  v668:u64 = const() {"value":14}
  v669:bool = compare.eq(v665,v668)
  v670:bool = bool.or(v667,v669)
  branch v670 b51(v644,v645,v646,v647,v649,v650,v651,v664,v665) b53(v644,v645,v646,v647,v649,v650,v651,v664,v665)
block b50(v654:mutbuf,v655:mutbuf)
  v884:u64 = const() {"value":0}
  ret(v884)
block b51(v671:mutbuf,v672:mutbuf,v673:u64,v674:u64,v676:u64,v677:u64,v678:u64,v681:u64,v682:u64)
  v695:u64 = const() {"value":18446744073709551615}
  v696:u64 = const() {"value":0}
  v697:u64 = call(v672,v681,v681,v695,v696,v695) {"function":"f81"}
  jump b53(v671,v672,v673,v674,v676,v677,v678,v681,v682)
block b53(v698:mutbuf,v699:mutbuf,v700:u64,v701:u64,v703:u64,v704:u64,v705:u64,v708:u64,v709:u64)
  v710:u64 = const() {"value":15}
  v711:bool = compare.eq(v709,v710)
  v712:u64 = const() {"value":16}
  v713:bool = compare.eq(v709,v712)
  v714:bool = bool.or(v711,v713)
  branch v714 b54(v698,v699,v700,v701,v703,v704,v705,v708,v709) b61(v698,v699,v700,v701,v703,v704,v705,v708,v709)
block b54(v715:mutbuf,v716:mutbuf,v717:u64,v718:u64,v720:u64,v721:u64,v722:u64,v725:u64,v726:u64)
  v739:u64 = const() {"value":1024}
  v740:u64 = call(v715,v718,v739) {"function":"f49"}
  v741:u64 = call(v715,v740,v721) {"function":"f88"}
  v742:u64 = const() {"value":0}
  jump b56(v715,v716,v717,v718,v720,v721,v722,v725,v726,v741,v742)
block b56(v743:mutbuf,v744:mutbuf,v745:u64,v746:u64,v748:u64,v749:u64,v750:u64,v753:u64,v754:u64,v755:u64,v756:u64)
  v757:u64 = call(v743,v748,v756) {"function":"f88"}
  v758:u64 = const() {"value":16}
  v759:u64 = call(v743,v757,v758) {"function":"f49"}
  v760:u64 = call(v743,v755,v759) {"function":"f44"}
  v761:u64 = const() {"value":0}
  v762:bool = compare.eq(v760,v761)
  branch v762 b57(v743,v744,v745,v746,v748,v749,v750,v753,v754,v755,v756) b58(v743,v744,v745,v746,v748,v749,v750,v753,v754,v756)
block b57(v763:mutbuf,v764:mutbuf,v765:u64,v766:u64,v768:u64,v769:u64,v770:u64,v773:u64,v774:u64,v775:u64,v776:u64)
  v791:u64 = const() {"value":1}
  v792:u64 = int.add.wrap(v776,v791)
  jump b56(v763,v764,v765,v766,v768,v769,v770,v773,v774,v775,v792)
block b58(v777:mutbuf,v778:mutbuf,v779:u64,v780:u64,v782:u64,v783:u64,v784:u64,v787:u64,v788:u64,v790:u64)
  v793:u64 = call(v777,v778,v779,v790) {"function":"f90"}
  v794:u64 = const() {"value":16}
  v795:bool = compare.eq(v788,v794)
  v796:u64 = const() {"value":1}
  v797:u64 = const() {"value":0}
  v798:u64 = select(v795,v796,v797)
  v799:u64 = call(v777,v778,v793,v787,v798,v797) {"function":"f87"}
  v800:u64 = call(v778,v797) {"function":"f72"}
  v801:bool = compare.ne(v800,v797)
  branch v801 b59(v777,v778) b61(v777,v778,v779,v780,v782,v783,v784,v787,v788)
block b59(v802:mutbuf,v803:mutbuf)
  v830:u64 = const() {"value":0}
  ret(v830)
block b61(v831:mutbuf,v832:mutbuf,v833:u64,v834:u64,v836:u64,v837:u64,v838:u64,v841:u64,v842:u64)
  v843:u64 = const() {"value":12}
  v844:bool = compare.gt(v842,v843)
  branch v844 b62(v831,v832,v833,v834,v836,v837,v838,v841) b64(v831,v832,v833,v834,v836,v837,v838)
block b62(v845:mutbuf,v846:mutbuf,v847:u64,v848:u64,v850:u64,v851:u64,v852:u64,v855:u64)
  v869:u64 = call(v846,v855) {"function":"f82"}
  jump b64(v845,v846,v847,v848,v850,v851,v852)
block b64(v870:mutbuf,v871:mutbuf,v872:u64,v873:u64,v875:u64,v876:u64,v877:u64)
  v882:u64 = const() {"value":1}
  v883:u64 = int.add.wrap(v876,v882)
  jump b48(v870,v871,v872,v873,v875,v883,v877)
end
fn f98(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":56}
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = call(v2,v4,v6) {"function":"f73"}
  v8:u64 = const() {"value":64}
  v9:u64 = const() {"value":0}
  v10:u64 = call(v2,v8,v9) {"function":"f73"}
  v11:u64 = const() {"value":72}
  v12:u64 = call(v2,v11,v9) {"function":"f73"}
  v13:u64 = const() {"value":32}
  v14:u64 = call(v1,v3,v13) {"function":"f49"}
  v15:u64 = call(v1,v14) {"function":"f48"}
  jump b1(v0,v1,v2,v3,v15)
block b1(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v21:u64 = const() {"value":18446744073709551615}
  v22:bool = compare.ne(v20,v21)
  branch v22 b2(v16,v17,v18,v19,v20) b3(v16,v17,v18,v19)
block b2(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64,v27:u64)
  v33:u64 = const() {"value":16}
  v34:u64 = call(v24,v27,v33) {"function":"f49"}
  v35:u64 = call(v24,v25,v34) {"function":"f76"}
  v36:u64 = call(v25,v35) {"function":"f75"}
  v37:u64 = const() {"value":56}
  v38:u64 = call(v25,v37) {"function":"f72"}
  v39:u64 = call(v25,v36,v38) {"function":"f73"}
  v40:u64 = call(v24,v35) {"function":"f78"}
  v41:u64 = const() {"value":12}
  v42:bool = compare.gt(v40,v41)
  branch v42 b4(v23,v24,v25,v26,v27,v35) b6(v23,v24,v25,v26,v27)
block b3(v28:readbuf,v29:mutbuf,v30:mutbuf,v31:u64)
  v77:u64 = const() {"value":4096}
  v78:u64 = call(v29,v31,v77) {"function":"f49"}
  v79:u64 = call(v29,v78) {"function":"f48"}
  jump b7(v28,v29,v30,v31,v79)
block b4(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64)
  v55:u64 = call(v45,v48) {"function":"f75"}
  v56:u64 = const() {"value":48}
  v57:u64 = int.add.wrap(v55,v56)
  v58:u64 = call(v45,v57) {"function":"f72"}
  v59:u64 = const() {"value":56}
  v60:u64 = int.add.wrap(v55,v59)
  v61:u64 = call(v45,v60) {"function":"f72"}
  v62:u64 = const() {"value":64}
  v63:u64 = int.add.wrap(v55,v62)
  v64:u64 = call(v45,v63) {"function":"f72"}
  v65:u64 = const() {"value":72}
  v66:u64 = int.add.wrap(v55,v65)
  v67:u64 = call(v45,v66) {"function":"f72"}
  v68:u64 = call(v45,v48,v58,v61,v64,v67) {"function":"f81"}
  v69:u64 = call(v45,v48) {"function":"f82"}
  jump b6(v43,v44,v45,v46,v47)
block b6(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64)
  v76:u64 = call(v71,v74) {"function":"f58"}
  jump b1(v70,v71,v72,v73,v76)
block b7(v80:readbuf,v81:mutbuf,v82:mutbuf,v83:u64,v85:u64)
  v86:u64 = const() {"value":18446744073709551615}
  v87:bool = compare.ne(v85,v86)
  branch v87 b8(v80,v81,v82,v83,v85) b9(v80,v81,v82,v83)
block b8(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v93:u64)
  v100:u64 = const() {"value":32768}
  v101:u64 = call(v89,v93,v100) {"function":"f49"}
  v102:u64 = call(v89,v101) {"function":"f48"}
  jump b10(v88,v89,v90,v91,v93,v102)
block b9(v94:readbuf,v95:mutbuf,v96:mutbuf,v97:u64)
  v261:u64 = const() {"value":8192}
  v262:u64 = call(v95,v97,v261) {"function":"f49"}
  v263:u64 = call(v95,v96,v262) {"function":"f99"}
  v264:u64 = const() {"value":0}
  ret(v264)
block b10(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64,v108:u64,v109:u64)
  v110:u64 = const() {"value":18446744073709551615}
  v111:bool = compare.ne(v109,v110)
  branch v111 b11(v103,v104,v105,v106,v108,v109) b12(v103,v104,v105,v106,v108)
block b11(v112:readbuf,v113:mutbuf,v114:mutbuf,v115:u64,v117:u64,v118:u64)
  v126:u64 = call(v113,v114,v118) {"function":"f77"}
  v127:u64 = const() {"value":0}
  v128:u64 = call(v114,v127) {"function":"f72"}
  v129:bool = compare.ne(v128,v127)
  branch v129 b13(v112,v113,v114) b14(v112,v113,v114,v115,v117,v118)
block b12(v119:readbuf,v120:mutbuf,v121:mutbuf,v122:u64,v124:u64)
  v146:u64 = call(v119,v120,v121,v124) {"function":"f103"}
  v147:u64 = const() {"value":0}
  v148:u64 = call(v121,v147) {"function":"f72"}
  v149:bool = compare.ne(v148,v147)
  branch v149 b15(v119,v120,v121) b16(v119,v120,v121,v122,v124)
block b13(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v144:u64 = const() {"value":0}
  ret(v144)
block b14(v137:readbuf,v138:mutbuf,v139:mutbuf,v140:u64,v142:u64,v143:u64)
  v145:u64 = call(v138,v143) {"function":"f58"}
  jump b10(v137,v138,v139,v140,v142,v145)
block b15(v150:readbuf,v151:mutbuf,v152:mutbuf)
  v164:u64 = const() {"value":0}
  ret(v164)
block b16(v157:readbuf,v158:mutbuf,v159:mutbuf,v160:u64,v162:u64)
  v165:u64 = const() {"value":65536}
  v166:u64 = call(v158,v162,v165) {"function":"f49"}
  v167:u64 = call(v158,v166) {"function":"f48"}
  jump b17(v157,v158,v159,v160,v162,v167)
block b17(v168:readbuf,v169:mutbuf,v170:mutbuf,v171:u64,v173:u64,v175:u64)
  v176:u64 = const() {"value":18446744073709551615}
  v177:bool = compare.ne(v175,v176)
  branch v177 b18(v168,v169,v170,v171,v173,v175) b19(v168,v169,v170,v171,v173)
block b18(v178:readbuf,v179:mutbuf,v180:mutbuf,v181:u64,v183:u64,v185:u64)
  v194:u64 = const() {"value":16}
  v195:u64 = call(v179,v185,v194) {"function":"f49"}
  v196:u64 = call(v179,v180,v195) {"function":"f76"}
  v197:u64 = call(v180,v196) {"function":"f75"}
  v198:u64 = const() {"value":56}
  v199:u64 = call(v180,v198) {"function":"f72"}
  v200:u64 = call(v180,v197,v199) {"function":"f73"}
  v201:u64 = call(v179,v196) {"function":"f78"}
  v202:u64 = const() {"value":12}
  v203:bool = compare.gt(v201,v202)
  branch v203 b20(v178,v179,v180,v181,v183,v185,v196) b21(v178,v179,v180,v181,v183,v185,v196,v203)
block b19(v186:readbuf,v187:mutbuf,v188:mutbuf,v189:u64,v191:u64)
  v260:u64 = call(v187,v191) {"function":"f58"}
  jump b7(v186,v187,v188,v189,v260)
block b20(v204:readbuf,v205:mutbuf,v206:mutbuf,v207:u64,v209:u64,v211:u64,v212:u64)
  v224:u64 = const() {"value":16384}
  v225:u64 = call(v205,v209,v224) {"function":"f49"}
  v226:u64 = const() {"value":4}
  v227:u64 = const() {"value":1819042147}
  v228:u64 = const() {"value":0}
  v229:u64 = call(v205,v225,v226,v227,v228,v228) {"function":"f52"}
  v230:bool = compare.eq(v229,v228)
  jump b21(v204,v205,v206,v207,v209,v211,v212,v230)
block b21(v214:readbuf,v215:mutbuf,v216:mutbuf,v217:u64,v219:u64,v221:u64,v222:u64,v223:bool)
  branch v223 b22(v214,v215,v216,v217,v219,v221,v222) b24(v214,v215,v216,v217,v219,v221)
block b22(v231:readbuf,v232:mutbuf,v233:mutbuf,v234:u64,v236:u64,v238:u64,v239:u64)
  v249:u64 = call(v233,v239) {"function":"f82"}
  jump b24(v231,v232,v233,v234,v236,v238)
block b24(v250:readbuf,v251:mutbuf,v252:mutbuf,v253:u64,v255:u64,v257:u64)
  v259:u64 = call(v251,v257) {"function":"f58"}
  jump b17(v250,v251,v252,v253,v255,v259)
end
fn f99(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":16384}
  v4:u64 = call(v0,v2,v3) {"function":"f49"}
  v5:u64 = const() {"value":6}
  v6:u64 = const() {"value":114776262931042}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v0,v4,v5,v6,v7,v7) {"function":"f52"}
  v9:bool = compare.ne(v8,v7)
  branch v9 b1(v0,v1,v2,v4) b7(v0,v1,v2,v4)
block b1(v10:mutbuf,v11:mutbuf,v12:u64,v13:u64)
  v18:u64 = const() {"value":1048576}
  v19:u64 = call(v10,v12,v18) {"function":"f49"}
  v20:u64 = call(v10,v11,v19) {"function":"f77"}
  v21:u64 = const() {"value":0}
  v22:u64 = call(v11,v21) {"function":"f72"}
  v23:bool = compare.ne(v22,v21)
  branch v23 b3(v10,v11) b4(v10,v11,v12,v13,v20)
block b3(v24:mutbuf,v25:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b4(v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64)
  v35:u64 = call(v29,v33) {"function":"f78"}
  v36:u64 = const() {"value":11}
  v37:bool = compare.ne(v35,v36)
  branch v37 b5(v29,v30) b7(v29,v30,v31,v32)
block b5(v38:mutbuf,v39:mutbuf)
  v48:u64 = const() {"value":0}
  v49:u64 = const() {"value":4294967286}
  v50:u64 = call(v39,v48,v49) {"function":"f73"}
  ret(v48)
block b7(v51:mutbuf,v52:mutbuf,v53:u64,v54:u64)
  v55:u64 = const() {"value":3}
  v56:u64 = const() {"value":7628146}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v51,v54,v55,v56,v57,v57) {"function":"f52"}
  v59:bool = compare.ne(v58,v57)
  branch v59 b8(v51,v52,v53,v54) b12(v51,v52,v54)
block b8(v60:mutbuf,v61:mutbuf,v62:u64,v63:u64)
  v68:u64 = call(v60,v61,v62) {"function":"f100"}
  v69:u64 = const() {"value":0}
  v70:u64 = call(v61,v69) {"function":"f72"}
  v71:bool = compare.ne(v70,v69)
  branch v71 b10(v60,v61) b12(v60,v61,v63)
block b10(v72:mutbuf,v73:mutbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b12(v81:mutbuf,v82:mutbuf,v84:u64)
  v85:u64 = const() {"value":4}
  v86:u64 = const() {"value":1885434484}
  v87:u64 = const() {"value":0}
  v88:u64 = call(v81,v84,v85,v86,v87,v87) {"function":"f52"}
  v89:bool = compare.ne(v88,v87)
  branch v89 b13(v81,v82) b15(v81,v82)
block b13(v90:mutbuf,v91:mutbuf)
  v98:u64 = const() {"value":72}
  v99:u64 = call(v91,v98) {"function":"f72"}
  v100:u64 = const() {"value":8}
  v101:u64 = bit.or(v99,v100)
  v102:u64 = call(v91,v98,v101) {"function":"f73"}
  jump b15(v90,v91)
block b15(v103:mutbuf,v104:mutbuf)
  v107:u64 = const() {"value":0}
  v108:u64 = const() {"value":80}
  v109:u64 = call(v104,v108) {"function":"f72"}
  v110:u64 = const() {"value":128}
  v111:u64 = call(v103,v109,v110) {"function":"f49"}
  v112:u64 = call(v103,v111) {"function":"f48"}
  jump b16(v103,v104,v107,v112)
block b16(v113:mutbuf,v114:mutbuf,v117:u64,v118:u64)
  v119:u64 = const() {"value":18446744073709551615}
  v120:bool = compare.ne(v118,v119)
  branch v120 b17(v113,v114,v117,v118) b18(v113,v114,v117)
block b17(v121:mutbuf,v122:mutbuf,v125:u64,v126:u64)
  v133:u64 = call(v121,v126) {"function":"f55"}
  v134:u64 = bit.or(v125,v133)
  v135:u64 = call(v121,v126) {"function":"f58"}
  jump b16(v121,v122,v134,v135)
block b18(v127:mutbuf,v128:mutbuf,v131:u64)
  v136:u64 = const() {"value":72}
  v137:u64 = call(v128,v136) {"function":"f72"}
  v138:u64 = bit.or(v137,v131)
  v139:bool = compare.ne(v138,v131)
  branch v139 b19(v127,v128) b21(v127,v128)
block b19(v140:mutbuf,v141:mutbuf)
  v152:u64 = const() {"value":0}
  v153:u64 = const() {"value":4294967287}
  v154:u64 = call(v141,v152,v153) {"function":"f73"}
  jump b21(v140,v141)
block b21(v155:mutbuf,v156:mutbuf)
  v161:u64 = const() {"value":0}
  ret(v161)
end
fn f100(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":262144}
  v4:u64 = call(v0,v2,v3) {"function":"f49"}
  v5:u64 = call(v0,v4) {"function":"f48"}
  jump b1(v0,v1,v4,v5)
block b1(v6:mutbuf,v7:mutbuf,v9:u64,v10:u64)
  v11:u64 = const() {"value":18446744073709551615}
  v12:bool = compare.ne(v10,v11)
  branch v12 b2(v6,v7,v9,v10) b3(v6,v7,v9)
block b2(v13:mutbuf,v14:mutbuf,v16:u64,v17:u64)
  v23:u64 = call(v13,v14,v17) {"function":"f77"}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v14,v24) {"function":"f72"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b4(v13,v14) b5(v13,v14,v16,v17)
block b3(v18:mutbuf,v19:mutbuf,v21:u64)
  v39:u64 = const() {"value":80}
  v40:u64 = call(v19,v39) {"function":"f72"}
  v41:u64 = const() {"value":64}
  v42:u64 = call(v18,v40,v41) {"function":"f49"}
  v43:u64 = call(v18,v21) {"function":"f47"}
  v44:u64 = call(v18,v42) {"function":"f47"}
  v45:bool = compare.ne(v43,v44)
  branch v45 b6(v18,v19) b7(v18,v19,v21,v40,v42)
block b4(v27:mutbuf,v28:mutbuf)
  v37:u64 = const() {"value":0}
  ret(v37)
block b5(v32:mutbuf,v33:mutbuf,v35:u64,v36:u64)
  v38:u64 = call(v32,v36) {"function":"f58"}
  jump b1(v32,v33,v35,v38)
block b6(v46:mutbuf,v47:mutbuf)
  v60:u64 = const() {"value":0}
  v61:u64 = const() {"value":4294967289}
  v62:u64 = call(v47,v60,v61) {"function":"f73"}
  ret(v60)
block b7(v53:mutbuf,v54:mutbuf,v56:u64,v58:u64,v59:u64)
  v63:u64 = const() {"value":0}
  jump b8(v53,v54,v56,v58,v59,v63)
block b8(v64:mutbuf,v65:mutbuf,v67:u64,v69:u64,v70:u64,v71:u64)
  v72:u64 = call(v64,v67) {"function":"f47"}
  v73:bool = compare.lt(v71,v72)
  branch v73 b9(v64,v65,v67,v69,v70,v71) b10(v64,v65,v67,v69)
block b9(v74:mutbuf,v75:mutbuf,v77:u64,v79:u64,v80:u64,v81:u64)
  v90:u64 = call(v74,v77,v81) {"function":"f88"}
  v91:u64 = call(v74,v75,v90) {"function":"f76"}
  v92:u64 = call(v74,v91) {"function":"f78"}
  v93:u64 = call(v74,v80,v81) {"function":"f88"}
  v94:u64 = call(v74,v93) {"function":"f54"}
  v95:bool = compare.ne(v92,v94)
  branch v95 b11(v74,v75) b12(v74,v75,v77,v79,v80,v81)
block b10(v82:mutbuf,v83:mutbuf,v85:u64,v87:u64)
  v117:u64 = const() {"value":112}
  v118:u64 = call(v83,v117) {"function":"f72"}
  v119:u64 = const() {"value":1}
  v120:u64 = int.add.wrap(v118,v119)
  v121:u64 = call(v83,v117,v120) {"function":"f73"}
  v122:u64 = const() {"value":0}
  jump b13(v82,v83,v85,v87,v122,v118)
block b11(v96:mutbuf,v97:mutbuf)
  v112:u64 = const() {"value":0}
  v113:u64 = const() {"value":4294967289}
  v114:u64 = call(v97,v112,v113) {"function":"f73"}
  ret(v112)
block b12(v104:mutbuf,v105:mutbuf,v107:u64,v109:u64,v110:u64,v111:u64)
  v115:u64 = const() {"value":1}
  v116:u64 = int.add.wrap(v111,v115)
  jump b8(v104,v105,v107,v109,v110,v116)
block b13(v123:mutbuf,v124:mutbuf,v126:u64,v128:u64,v130:u64,v131:u64)
  v132:u64 = call(v123,v126) {"function":"f47"}
  v133:bool = compare.lt(v130,v132)
  branch v133 b14(v123,v124,v126,v128,v130,v131) b15(v123,v124,v126,v128)
block b14(v134:mutbuf,v135:mutbuf,v137:u64,v139:u64,v141:u64,v142:u64)
  v152:u64 = call(v134,v137,v141) {"function":"f88"}
  v153:u64 = call(v134,v135,v152) {"function":"f76"}
  v154:u64 = call(v134,v153) {"function":"f78"}
  v155:u64 = const() {"value":15}
  v156:bool = compare.ge(v154,v155)
  branch v156 b16(v134,v135,v137,v139,v141,v142,v153) b20(v134,v135,v137,v139,v141,v142)
block b15(v143:mutbuf,v144:mutbuf,v146:u64,v148:u64)
  v221:u64 = const() {"value":0}
  jump b21(v143,v144,v146,v148,v221)
block b16(v157:mutbuf,v158:mutbuf,v160:u64,v162:u64,v164:u64,v165:u64,v166:u64)
  v177:u64 = call(v158,v166) {"function":"f75"}
  v178:u64 = const() {"value":96}
  v179:u64 = int.add.wrap(v177,v178)
  v180:u64 = call(v158,v179) {"function":"f72"}
  v181:bool = compare.eq(v180,v165)
  branch v181 b18(v157,v158) b19(v157,v158,v160,v162,v164,v165,v166)
block b18(v182:mutbuf,v183:mutbuf)
  v202:u64 = const() {"value":0}
  v203:u64 = const() {"value":4294967288}
  v204:u64 = call(v183,v202,v203) {"function":"f73"}
  ret(v202)
block b19(v192:mutbuf,v193:mutbuf,v195:u64,v197:u64,v199:u64,v200:u64,v201:u64)
  v205:u64 = call(v193,v201) {"function":"f75"}
  v206:u64 = const() {"value":96}
  v207:u64 = int.add.wrap(v205,v206)
  v208:u64 = call(v193,v207,v200) {"function":"f73"}
  jump b20(v192,v193,v195,v197,v199,v200)
block b20(v209:mutbuf,v210:mutbuf,v212:u64,v214:u64,v216:u64,v217:u64)
  v219:u64 = const() {"value":1}
  v220:u64 = int.add.wrap(v216,v219)
  jump b13(v209,v210,v212,v214,v220,v217)
block b21(v222:mutbuf,v223:mutbuf,v225:u64,v227:u64,v229:u64)
  v231:u64 = call(v222,v225) {"function":"f47"}
  v232:bool = compare.lt(v229,v231)
  branch v232 b22(v222,v223,v225,v227,v229) b23(v222,v223,v225)
block b22(v233:mutbuf,v234:mutbuf,v236:u64,v238:u64,v240:u64)
  v251:u64 = call(v233,v236,v240) {"function":"f88"}
  v252:u64 = call(v233,v234,v251) {"function":"f76"}
  v253:u64 = call(v233,v252) {"function":"f78"}
  v254:u64 = const() {"value":15}
  v255:bool = compare.ge(v253,v254)
  branch v255 b24(v233,v234,v236,v238,v240,v252) b39(v233,v234,v236,v238,v240)
block b23(v242:mutbuf,v243:mutbuf,v245:u64)
  v506:u64 = const() {"value":0}
  jump b40(v242,v243,v245,v506)
block b24(v256:mutbuf,v257:mutbuf,v259:u64,v261:u64,v263:u64,v265:u64)
  v276:u64 = const() {"value":1024}
  v277:u64 = call(v256,v261,v276) {"function":"f49"}
  v278:u64 = call(v256,v277,v263) {"function":"f88"}
  v279:u64 = const() {"value":24}
  v280:u64 = call(v257,v265,v279) {"function":"f80"}
  v281:u64 = const() {"value":32}
  v282:u64 = call(v257,v265,v281) {"function":"f80"}
  v283:u64 = const() {"value":0}
  v284:bool = compare.ne(v282,v283)
  v285:u64 = call(v257,v280) {"function":"f79"}
  v286:bool = compare.ne(v285,v283)
  branch v286 b26(v256,v257,v259,v261,v263,v265,v278,v280,v284) b30(v256,v257,v259,v261,v263,v265,v278,v284)
block b26(v287:mutbuf,v288:mutbuf,v290:u64,v292:u64,v294:u64,v296:u64,v297:u64,v298:u64,v299:bool)
  branch v299 b30(v287,v288,v290,v292,v294,v296,v297,v299) b28(v287,v288,v290,v292,v294,v296,v297,v298)
block b28(v313:mutbuf,v314:mutbuf,v316:u64,v318:u64,v320:u64,v322:u64,v323:u64,v324:u64)
  v341:u64 = const() {"value":32}
  v342:u64 = call(v314,v324,v341) {"function":"f80"}
  v343:u64 = const() {"value":0}
  v344:bool = compare.ne(v342,v343)
  jump b30(v313,v314,v316,v318,v320,v322,v323,v344)
block b30(v345:mutbuf,v346:mutbuf,v348:u64,v350:u64,v352:u64,v354:u64,v355:u64,v357:bool)
  v358:u64 = const() {"value":40}
  v359:u64 = call(v346,v354,v358) {"function":"f80"}
  v360:u64 = const() {"value":18446744073709551615}
  v361:bool = compare.eq(v359,v360)
  v362:bool = compare.eq(v355,v360)
  v363:bool = bool.or(v361,v362)
  branch v363 b31(v345,v346) b32(v345,v346,v348,v350,v352,v354,v355,v357,v359)
block b31(v364:mutbuf,v365:mutbuf)
  v392:u64 = const() {"value":0}
  v393:u64 = const() {"value":4294967278}
  v394:u64 = call(v365,v392,v393) {"function":"f73"}
  ret(v392)
block b32(v378:mutbuf,v379:mutbuf,v381:u64,v383:u64,v385:u64,v387:u64,v388:u64,v390:bool,v391:u64)
  v395:u64 = call(v378,v391,v388) {"function":"f44"}
  v396:u64 = const() {"value":0}
  v397:bool = compare.eq(v395,v396)
  branch v397 b34(v378,v379,v381,v383,v385,v390,v397) b33(v378,v379,v381,v383,v385,v387,v390)
block b33(v398:mutbuf,v399:mutbuf,v401:u64,v403:u64,v405:u64,v407:u64,v410:bool)
  v428:u64 = call(v399,v407) {"function":"f84"}
  v429:u64 = const() {"value":0}
  v430:bool = compare.ne(v428,v429)
  jump b34(v398,v399,v401,v403,v405,v410,v430)
block b34(v413:mutbuf,v414:mutbuf,v416:u64,v418:u64,v420:u64,v425:bool,v427:bool)
  branch v427 b36(v413,v414,v416,v418,v420,v427) b35(v413,v414,v416,v418,v420,v425)
block b35(v431:mutbuf,v432:mutbuf,v434:u64,v436:u64,v438:u64,v443:bool)
  v461:bool = const() {"value":false}
  v462:bool = compare.eq(v443,v461)
  jump b36(v431,v432,v434,v436,v438,v462)
block b36(v446:mutbuf,v447:mutbuf,v449:u64,v451:u64,v453:u64,v460:bool)
  branch v460 b37(v446,v447) b39(v446,v447,v449,v451,v453)
block b37(v463:mutbuf,v464:mutbuf)
  v491:u64 = const() {"value":0}
  v492:u64 = const() {"value":4294967278}
  v493:u64 = call(v464,v491,v492) {"function":"f73"}
  ret(v491)
block b39(v494:mutbuf,v495:mutbuf,v497:u64,v499:u64,v501:u64)
  v504:u64 = const() {"value":1}
  v505:u64 = int.add.wrap(v501,v504)
  jump b21(v494,v495,v497,v499,v505)
block b40(v507:mutbuf,v508:mutbuf,v510:u64,v514:u64)
  v516:u64 = call(v507,v510) {"function":"f47"}
  v517:bool = compare.lt(v514,v516)
  branch v517 b41(v507,v508,v510,v514) b42(v507,v508,v510)
block b41(v518:mutbuf,v519:mutbuf,v521:u64,v525:u64)
  v536:u64 = call(v518,v521,v525) {"function":"f88"}
  v537:u64 = call(v518,v519,v536) {"function":"f76"}
  v538:u64 = call(v518,v537) {"function":"f78"}
  v539:u64 = const() {"value":15}
  v540:bool = compare.ge(v538,v539)
  branch v540 b43(v518,v519,v521,v525,v537) b45(v518,v519,v521,v525)
block b42(v527:mutbuf,v528:mutbuf,v530:u64)
  v578:u64 = const() {"value":112}
  v579:u64 = call(v528,v578) {"function":"f72"}
  v580:u64 = const() {"value":1}
  v581:u64 = int.add.wrap(v579,v580)
  v582:u64 = call(v528,v578,v581) {"function":"f73"}
  v583:u64 = const() {"value":0}
  jump b46(v527,v528,v530,v583,v579)
block b43(v541:mutbuf,v542:mutbuf,v544:u64,v548:u64,v550:u64)
  v561:u64 = call(v542,v550) {"function":"f75"}
  v562:u64 = const() {"value":8}
  v563:u64 = int.add.wrap(v561,v562)
  v564:u64 = const() {"value":0}
  v565:u64 = call(v542,v563,v564) {"function":"f73"}
  jump b45(v541,v542,v544,v548)
block b45(v566:mutbuf,v567:mutbuf,v569:u64,v573:u64)
  v576:u64 = const() {"value":1}
  v577:u64 = int.add.wrap(v573,v576)
  jump b40(v566,v567,v569,v577)
block b46(v584:mutbuf,v585:mutbuf,v587:u64,v591:u64,v592:u64)
  v593:u64 = call(v584,v587) {"function":"f47"}
  v594:bool = compare.lt(v591,v593)
  branch v594 b47(v584,v585,v587,v591,v592) b48(v584,v585,v587)
block b47(v595:mutbuf,v596:mutbuf,v598:u64,v602:u64,v603:u64)
  v613:u64 = call(v595,v598,v602) {"function":"f88"}
  v614:u64 = call(v595,v596,v613) {"function":"f76"}
  v615:u64 = call(v595,v614) {"function":"f78"}
  v616:u64 = const() {"value":13}
  v617:bool = compare.eq(v615,v616)
  v618:u64 = const() {"value":14}
  v619:bool = compare.eq(v615,v618)
  v620:bool = bool.or(v617,v619)
  branch v620 b49(v595,v596,v598,v602,v603,v614) b53(v595,v596,v598,v602,v603)
block b48(v604:mutbuf,v605:mutbuf,v607:u64)
  v690:u64 = const() {"value":0}
  jump b54(v604,v605,v607,v690)
block b49(v621:mutbuf,v622:mutbuf,v624:u64,v628:u64,v629:u64,v630:u64)
  v643:u64 = call(v622,v630) {"function":"f75"}
  v644:u64 = const() {"value":96}
  v645:u64 = int.add.wrap(v643,v644)
  v646:u64 = call(v622,v645) {"function":"f72"}
  v647:bool = compare.eq(v646,v629)
  branch v647 b51(v621,v622) b52(v621,v622,v624,v628,v629,v630)
block b51(v648:mutbuf,v649:mutbuf)
  v670:u64 = const() {"value":0}
  v671:u64 = const() {"value":4294967279}
  v672:u64 = call(v649,v670,v671) {"function":"f73"}
  ret(v670)
block b52(v659:mutbuf,v660:mutbuf,v662:u64,v666:u64,v667:u64,v668:u64)
  v673:u64 = call(v660,v668) {"function":"f75"}
  v674:u64 = const() {"value":96}
  v675:u64 = int.add.wrap(v673,v674)
  v676:u64 = call(v660,v675,v667) {"function":"f73"}
  jump b53(v659,v660,v662,v666,v667)
block b53(v677:mutbuf,v678:mutbuf,v680:u64,v684:u64,v685:u64)
  v688:u64 = const() {"value":1}
  v689:u64 = int.add.wrap(v684,v688)
  jump b46(v677,v678,v680,v689,v685)
block b54(v691:mutbuf,v692:mutbuf,v694:u64,v698:u64)
  v700:u64 = call(v691,v694) {"function":"f47"}
  v701:bool = compare.lt(v698,v700)
  branch v701 b55(v691,v692,v694,v698) b56(v691,v692)
block b55(v702:mutbuf,v703:mutbuf,v705:u64,v709:u64)
  v720:u64 = call(v702,v705,v709) {"function":"f88"}
  v721:u64 = call(v702,v703,v720) {"function":"f76"}
  v722:u64 = call(v702,v721) {"function":"f78"}
  v723:u64 = const() {"value":13}
  v724:bool = compare.eq(v722,v723)
  v725:u64 = const() {"value":14}
  v726:bool = compare.eq(v722,v725)
  v727:bool = bool.or(v724,v726)
  branch v727 b57(v702,v703,v705,v709,v721) b61(v702,v703,v705,v709)
block b56(v711:mutbuf,v712:mutbuf)
  v794:u64 = const() {"value":0}
  jump b62(v711,v712,v794)
block b57(v728:mutbuf,v729:mutbuf,v731:u64,v735:u64,v737:u64)
  v750:u64 = call(v728,v729,v737) {"function":"f85"}
  v751:u64 = const() {"value":0}
  v752:bool = compare.eq(v750,v751)
  branch v752 b59(v728,v729) b60(v728,v729,v731,v735,v737)
block b59(v753:mutbuf,v754:mutbuf)
  v775:u64 = const() {"value":0}
  ret(v775)
block b60(v764:mutbuf,v765:mutbuf,v767:u64,v771:u64,v773:u64)
  v776:u64 = call(v765,v773) {"function":"f75"}
  v777:u64 = const() {"value":8}
  v778:u64 = int.add.wrap(v776,v777)
  v779:u64 = const() {"value":0}
  v780:u64 = call(v765,v778,v779) {"function":"f73"}
  jump b61(v764,v765,v767,v771)
block b61(v781:mutbuf,v782:mutbuf,v784:u64,v788:u64)
  v792:u64 = const() {"value":1}
  v793:u64 = int.add.wrap(v788,v792)
  jump b54(v781,v782,v784,v793)
block b62(v795:mutbuf,v796:mutbuf,v802:u64)
  v804:u64 = const() {"value":64}
  v805:u64 = call(v796,v804) {"function":"f72"}
  v806:bool = compare.lt(v802,v805)
  branch v806 b63(v795,v796,v802) b64(v795,v796)
block b63(v807:mutbuf,v808:mutbuf,v814:u64)
  v825:u64 = call(v808,v814) {"function":"f83"}
  v826:u64 = call(v808,v825) {"function":"f79"}
  v827:u64 = const() {"value":0}
  v828:bool = compare.ne(v826,v827)
  branch v828 b65(v807,v808,v814,v825) b66(v807,v808,v814,v828)
block b64(v816:mutbuf,v817:mutbuf)
  v880:u64 = const() {"value":0}
  ret(v880)
block b65(v829:mutbuf,v830:mutbuf,v836:u64,v838:u64)
  v851:u64 = const() {"value":32}
  v852:u64 = call(v830,v838,v851) {"function":"f80"}
  v853:u64 = const() {"value":0}
  v854:bool = compare.eq(v852,v853)
  jump b66(v829,v830,v836,v854)
block b66(v840:mutbuf,v841:mutbuf,v847:u64,v850:bool)
  branch v850 b67(v840,v841) b68(v840,v841,v847)
block b67(v855:mutbuf,v856:mutbuf)
  v875:u64 = const() {"value":0}
  v876:u64 = const() {"value":4294967279}
  v877:u64 = call(v856,v875,v876) {"function":"f73"}
  ret(v875)
block b68(v865:mutbuf,v866:mutbuf,v872:u64)
  v878:u64 = const() {"value":1}
  v879:u64 = int.add.wrap(v872,v878)
  jump b62(v865,v866,v879)
end
fn f101(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":80}
  v5:u64 = call(v2,v4,v3) {"function":"f73"}
  v6:u64 = const() {"value":512}
  v7:u64 = call(v1,v3,v6) {"function":"f49"}
  v8:u64 = const() {"value":32}
  v9:u64 = call(v2,v8) {"function":"f72"}
  v10:u64 = call(v1,v7) {"function":"f48"}
  v11:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v7,v9,v10,v11)
block b1(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64)
  v20:u64 = const() {"value":18446744073709551615}
  v21:bool = compare.ne(v18,v20)
  branch v21 b2(v12,v13,v14,v15,v16,v17,v18,v19) b3(v12,v13,v14,v15,v16,v17)
block b2(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64)
  v38:u64 = const() {"value":32}
  v39:u64 = int.mul.wrap(v29,v38)
  v40:u64 = int.add.wrap(v27,v39)
  v41:u64 = call(v24,v40,v28) {"function":"f73"}
  v42:u64 = const() {"value":8}
  v43:u64 = int.add.wrap(v40,v42)
  v44:u64 = const() {"value":0}
  v45:u64 = call(v24,v43,v44) {"function":"f73"}
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v29,v46)
  v48:u64 = call(v23,v28) {"function":"f58"}
  jump b1(v22,v23,v24,v25,v26,v27,v48,v47)
block b3(v30:readbuf,v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v49:u64 = const() {"value":0}
  v50:u64 = const() {"value":64}
  v51:u64 = call(v31,v33,v50) {"function":"f49"}
  v52:u64 = call(v31,v51) {"function":"f48"}
  jump b4(v30,v31,v32,v33,v34,v35,v49,v52)
block b4(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64,v57:u64,v58:u64,v61:u64,v62:u64)
  v63:u64 = const() {"value":18446744073709551615}
  v64:bool = compare.ne(v62,v63)
  branch v64 b5(v53,v54,v55,v56,v57,v58,v61,v62) b6(v53,v54,v55,v56,v57,v58,v61)
block b5(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64,v69:u64,v70:u64,v73:u64,v74:u64)
  v85:u64 = call(v66,v74) {"function":"f54"}
  v86:u64 = const() {"value":15}
  v87:bool = compare.ge(v85,v86)
  v88:u64 = const() {"value":1}
  v89:u64 = select(v87,v88,v73)
  v90:u64 = call(v66,v74) {"function":"f58"}
  jump b4(v65,v66,v67,v68,v69,v70,v89,v90)
block b6(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64,v83:u64)
  v91:u64 = const() {"value":32}
  v92:u64 = call(v76,v78,v91) {"function":"f49"}
  v93:u64 = call(v76,v92) {"function":"f48"}
  jump b7(v75,v76,v77,v78,v79,v80,v83,v93)
block b7(v94:readbuf,v95:mutbuf,v96:mutbuf,v97:u64,v98:u64,v99:u64,v102:u64,v104:u64)
  v105:u64 = const() {"value":18446744073709551615}
  v106:bool = compare.ne(v104,v105)
  branch v106 b8(v94,v95,v96,v97,v98,v99,v102,v104) b9(v94,v95,v96,v97,v98,v99)
block b8(v107:readbuf,v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v115:u64,v117:u64)
  v129:u64 = const() {"value":16}
  v130:u64 = call(v108,v117,v129) {"function":"f49"}
  v131:u64 = call(v108,v109,v130) {"function":"f76"}
  v132:u64 = const() {"value":16777216}
  v133:u64 = call(v108,v117,v132) {"function":"f49"}
  v134:u64 = call(v108,v133) {"function":"f54"}
  v135:u64 = const() {"value":12}
  v136:bool = compare.gt(v134,v135)
  branch v136 b10(v107,v108,v109,v110,v111,v112,v115,v117,v130,v131,v134) b12(v107,v108,v109,v110,v111,v112,v115,v117)
block b9(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64)
  v202:u64 = const() {"value":256}
  v203:u64 = call(v119,v121,v202) {"function":"f49"}
  v204:u64 = const() {"value":2}
  v205:u64 = const() {"value":0}
  v206:u64 = call(v119,v120,v203,v204,v205,v205) {"function":"f45"}
  v207:u64 = const() {"value":4096}
  v208:u64 = const() {"value":32}
  v209:u64 = int.mul.wrap(v207,v208)
  v210:u64 = int.add.wrap(v123,v209)
  v211:u64 = call(v120,v210,v206) {"function":"f73"}
  v212:u64 = int.mul.wrap(v206,v208)
  v213:u64 = int.add.wrap(v123,v212)
  v214:u64 = const() {"value":8}
  v215:u64 = int.add.wrap(v213,v214)
  v216:u64 = const() {"value":1}
  v217:u64 = call(v120,v215,v216) {"function":"f73"}
  jump b13(v118,v119,v120,v122,v123,v210,v205,v216)
block b10(v137:readbuf,v138:mutbuf,v139:mutbuf,v140:u64,v141:u64,v142:u64,v145:u64,v147:u64,v148:u64,v149:u64,v150:u64)
  v165:u64 = call(v139,v149) {"function":"f75"}
  v166:u64 = const() {"value":48}
  v167:u64 = int.add.wrap(v165,v166)
  v168:u64 = call(v139,v167,v149) {"function":"f73"}
  v169:u64 = const() {"value":56}
  v170:u64 = int.add.wrap(v165,v169)
  v171:u64 = const() {"value":18446744073709551615}
  v172:u64 = call(v139,v170,v171) {"function":"f73"}
  v173:u64 = const() {"value":64}
  v174:u64 = int.add.wrap(v165,v173)
  v175:u64 = const() {"value":15}
  v176:bool = compare.ge(v150,v175)
  v177:u64 = const() {"value":1}
  v178:u64 = const() {"value":0}
  v179:u64 = select(v176,v177,v178)
  v180:u64 = call(v139,v174,v179) {"function":"f73"}
  v181:bool = compare.ne(v145,v178)
  v182:bool = bool.and(v181,v176)
  v183:u64 = select(v182,v148,v171)
  v184:u64 = const() {"value":72}
  v185:u64 = int.add.wrap(v165,v184)
  v186:u64 = call(v139,v185,v183) {"function":"f73"}
  jump b12(v137,v138,v139,v140,v141,v142,v145,v147)
block b12(v187:readbuf,v188:mutbuf,v189:mutbuf,v190:u64,v191:u64,v192:u64,v195:u64,v197:u64)
  v201:u64 = call(v188,v197) {"function":"f58"}
  jump b7(v187,v188,v189,v190,v191,v192,v195,v201)
block b13(v218:readbuf,v219:mutbuf,v220:mutbuf,v222:u64,v223:u64,v230:u64,v231:u64,v232:u64)
  v233:bool = compare.lt(v231,v232)
  branch v233 b14(v218,v219,v220,v222,v223,v230,v231,v232) b15(v218,v219,v220,v222,v231)
block b14(v234:readbuf,v235:mutbuf,v236:mutbuf,v238:u64,v239:u64,v246:u64,v247:u64,v248:u64)
  v264:u64 = const() {"value":8}
  v265:u64 = int.mul.wrap(v247,v264)
  v266:u64 = int.add.wrap(v246,v265)
  v267:u64 = call(v236,v266) {"function":"f72"}
  v268:u64 = const() {"value":32}
  v269:u64 = int.mul.wrap(v267,v268)
  v270:u64 = int.add.wrap(v239,v269)
  v271:u64 = call(v236,v270) {"function":"f72"}
  v272:u64 = call(v234,v235,v236,v271) {"function":"f98"}
  v273:u64 = const() {"value":0}
  v274:u64 = call(v236,v273) {"function":"f72"}
  v275:bool = compare.ne(v274,v273)
  branch v275 b16(v234,v235,v236) b17(v234,v235,v236,v238,v239,v271,v246,v247,v248)
block b15(v249:readbuf,v250:mutbuf,v251:mutbuf,v253:u64,v262:u64)
  v524:u64 = call(v250,v253) {"function":"f47"}
  v525:bool = compare.ne(v262,v524)
  branch v525 b29(v249,v250,v251) b31(v249,v250,v251)
block b16(v276:readbuf,v277:mutbuf,v278:mutbuf)
  v306:u64 = const() {"value":0}
  ret(v306)
block b17(v291:readbuf,v292:mutbuf,v293:mutbuf,v295:u64,v296:u64,v297:u64,v303:u64,v304:u64,v305:u64)
  v307:u64 = const() {"value":8192}
  v308:u64 = call(v292,v297,v307) {"function":"f49"}
  v309:u64 = const() {"value":16384}
  v310:u64 = call(v292,v308,v309) {"function":"f49"}
  v311:u64 = const() {"value":4}
  v312:u64 = const() {"value":1886221674}
  v313:u64 = const() {"value":0}
  v314:u64 = call(v292,v310,v311,v312,v313,v313) {"function":"f52"}
  v315:bool = compare.ne(v314,v313)
  branch v315 b18(v291,v292,v293,v295,v296,v303,v304,v305,v308,v310) b20(v291,v292,v293,v295,v296,v303,v304,v305,v308,v310)
block b18(v316:readbuf,v317:mutbuf,v318:mutbuf,v320:u64,v321:u64,v328:u64,v329:u64,v330:u64,v331:u64,v332:u64)
  v350:u64 = call(v317,v318,v331,v328,v330) {"function":"f102"}
  jump b20(v316,v317,v318,v320,v321,v328,v329,v350,v331,v332)
block b20(v351:readbuf,v352:mutbuf,v353:mutbuf,v355:u64,v356:u64,v363:u64,v364:u64,v365:u64,v366:u64,v367:u64)
  v368:u64 = const() {"value":6}
  v369:u64 = const() {"value":114776262931042}
  v370:u64 = const() {"value":0}
  v371:u64 = call(v352,v367,v368,v369,v370,v370) {"function":"f52"}
  v372:bool = compare.ne(v371,v370)
  branch v372 b21(v351,v352,v353,v355,v356,v363,v364,v365,v366) b26(v351,v352,v353,v355,v356,v363,v364,v365)
block b21(v373:readbuf,v374:mutbuf,v375:mutbuf,v377:u64,v378:u64,v385:u64,v386:u64,v387:u64,v388:u64)
  v407:u64 = const() {"value":2097152}
  v408:u64 = call(v374,v388,v407) {"function":"f49"}
  v409:u64 = call(v374,v375,v408,v385,v387) {"function":"f102"}
  v410:u64 = const() {"value":0}
  v411:u64 = call(v375,v410) {"function":"f72"}
  v412:bool = compare.eq(v411,v410)
  branch v412 b23(v373,v374,v375,v377,v378,v385,v386,v409,v388) b26(v373,v374,v375,v377,v378,v385,v386,v409)
block b23(v413:readbuf,v414:mutbuf,v415:mutbuf,v417:u64,v418:u64,v425:u64,v426:u64,v427:u64,v428:u64)
  v447:u64 = const() {"value":4194304}
  v448:u64 = call(v414,v428,v447) {"function":"f49"}
  v449:u64 = call(v414,v415,v448,v425,v427) {"function":"f102"}
  jump b26(v413,v414,v415,v417,v418,v425,v426,v449)
block b26(v467:readbuf,v468:mutbuf,v469:mutbuf,v471:u64,v472:u64,v479:u64,v480:u64,v481:u64)
  v484:u64 = const() {"value":0}
  v485:u64 = call(v469,v484) {"function":"f72"}
  v486:bool = compare.ne(v485,v484)
  branch v486 b27(v467,v468,v469) b28(v467,v468,v469,v471,v472,v479,v480,v481)
block b27(v487:readbuf,v488:mutbuf,v489:mutbuf)
  v521:u64 = const() {"value":0}
  ret(v521)
block b28(v504:readbuf,v505:mutbuf,v506:mutbuf,v508:u64,v509:u64,v516:u64,v517:u64,v518:u64)
  v522:u64 = const() {"value":1}
  v523:u64 = int.add.wrap(v517,v522)
  jump b13(v504,v505,v506,v508,v509,v516,v523,v518)
block b29(v526:readbuf,v527:mutbuf,v528:mutbuf)
  v556:u64 = const() {"value":0}
  v557:u64 = const() {"value":4294967286}
  v558:u64 = call(v528,v556,v557) {"function":"f73"}
  jump b31(v526,v527,v528)
block b31(v559:readbuf,v560:mutbuf,v561:mutbuf)
  v574:u64 = const() {"value":0}
  ret(v574)
end
fn f102(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":524288}
  v6:u64 = call(v0,v2,v5) {"function":"f49"}
  v7:u64 = const() {"value":2}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v1,v6,v7,v8,v8) {"function":"f45"}
  v10:u64 = const() {"value":32}
  v11:u64 = call(v1,v10) {"function":"f72"}
  v12:u64 = int.mul.wrap(v9,v10)
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v1,v13) {"function":"f72"}
  v15:u64 = const() {"value":32768}
  v16:u64 = call(v0,v2,v15) {"function":"f49"}
  v17:u64 = call(v0,v14,v10) {"function":"f49"}
  v18:u64 = call(v0,v16) {"function":"f48"}
  jump b1(v0,v1,v2,v3,v4,v9,v11,v16,v17,v18)
block b1(v19:mutbuf,v20:mutbuf,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v27:u64,v28:u64,v29:u64)
  v30:u64 = const() {"value":18446744073709551615}
  v31:bool = compare.ne(v29,v30)
  branch v31 b2(v19,v20,v21,v22,v23,v24,v25,v27,v28,v29) b3(v19,v20,v21,v22,v23,v24,v25,v27,v28)
block b2(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64,v40:u64,v41:u64,v42:u64)
  v54:u64 = call(v32,v33,v42) {"function":"f77"}
  v55:u64 = const() {"value":0}
  v56:u64 = call(v33,v55) {"function":"f72"}
  v57:bool = compare.ne(v56,v55)
  branch v57 b4(v32,v33,v36) b5(v32,v33,v34,v35,v36,v37,v38,v40,v41,v42)
block b3(v43:mutbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64,v51:u64,v52:u64)
  v81:u64 = const() {"value":0}
  jump b6(v43,v44,v45,v46,v47,v48,v49,v51,v52,v81)
block b4(v58:mutbuf,v59:mutbuf,v62:u64)
  ret(v62)
block b5(v69:mutbuf,v70:mutbuf,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v77:u64,v78:u64,v79:u64)
  v80:u64 = call(v69,v79) {"function":"f58"}
  jump b1(v69,v70,v71,v72,v73,v74,v75,v77,v78,v80)
block b6(v82:mutbuf,v83:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v90:u64,v91:u64,v93:u64)
  v94:u64 = call(v82,v90) {"function":"f47"}
  v95:bool = compare.lt(v93,v94)
  branch v95 b7(v82,v83,v84,v85,v86,v87,v88,v90,v91,v93) b8(v82,v83,v84,v85,v86,v87,v88,v90,v91)
block b7(v96:mutbuf,v97:mutbuf,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64,v104:u64,v105:u64,v107:u64)
  v120:u64 = call(v96,v104,v107) {"function":"f88"}
  v121:u64 = call(v96,v97,v120) {"function":"f76"}
  v122:u64 = call(v96,v121) {"function":"f78"}
  v123:u64 = call(v96,v105,v107) {"function":"f88"}
  v124:u64 = const() {"value":16777216}
  v125:u64 = call(v96,v123,v124) {"function":"f49"}
  v126:u64 = call(v96,v125) {"function":"f54"}
  v127:bool = compare.ne(v122,v126)
  branch v127 b9(v96,v97,v100) b10(v96,v97,v98,v99,v100,v101,v102,v104,v105,v107)
block b8(v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v116:u64,v117:u64)
  v159:u64 = const() {"value":1}
  v160:u64 = int.add.wrap(v110,v159)
  v161:u64 = const() {"value":0}
  jump b11(v108,v109,v111,v112,v113,v114,v116,v117,v161,v160)
block b9(v128:mutbuf,v129:mutbuf,v132:u64)
  v154:u64 = const() {"value":0}
  v155:u64 = const() {"value":4294967286}
  v156:u64 = call(v129,v154,v155) {"function":"f73"}
  ret(v132)
block b10(v141:mutbuf,v142:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64,v149:u64,v150:u64,v152:u64)
  v157:u64 = const() {"value":1}
  v158:u64 = int.add.wrap(v152,v157)
  jump b6(v141,v142,v143,v144,v145,v146,v147,v149,v150,v158)
block b11(v162:mutbuf,v163:mutbuf,v165:u64,v166:u64,v167:u64,v168:u64,v170:u64,v171:u64,v173:u64,v174:u64)
  v175:u64 = call(v162,v170) {"function":"f47"}
  v176:bool = compare.lt(v173,v175)
  branch v176 b12(v162,v163,v165,v166,v167,v168,v170,v171,v173,v174) b13(v162,v163,v165,v166,v167,v168,v170,v174)
block b12(v177:mutbuf,v178:mutbuf,v180:u64,v181:u64,v182:u64,v183:u64,v185:u64,v186:u64,v188:u64,v189:u64)
  v203:u64 = call(v177,v185,v188) {"function":"f88"}
  v204:u64 = call(v177,v178,v203) {"function":"f76"}
  v205:u64 = call(v177,v204) {"function":"f78"}
  v206:u64 = const() {"value":12}
  v207:bool = compare.gt(v205,v206)
  branch v207 b14(v177,v178,v180,v181,v182,v183,v185,v186,v188,v189,v204) b18(v177,v178,v180,v181,v182,v183,v185,v186,v188,v189)
block b13(v190:mutbuf,v191:mutbuf,v193:u64,v194:u64,v195:u64,v196:u64,v198:u64,v202:u64)
  v300:u64 = const() {"value":0}
  jump b19(v190,v191,v193,v194,v195,v196,v198,v300,v202)
block b14(v208:mutbuf,v209:mutbuf,v211:u64,v212:u64,v213:u64,v214:u64,v216:u64,v217:u64,v219:u64,v220:u64,v221:u64)
  v236:u64 = call(v209,v221) {"function":"f75"}
  v237:u64 = const() {"value":80}
  v238:u64 = int.add.wrap(v236,v237)
  v239:u64 = call(v209,v238) {"function":"f72"}
  v240:bool = compare.eq(v239,v220)
  branch v240 b16(v208,v209,v212) b17(v208,v209,v211,v212,v213,v214,v216,v217,v219,v220,v236)
block b16(v241:mutbuf,v242:mutbuf,v245:u64)
  v271:u64 = const() {"value":0}
  v272:u64 = const() {"value":4294967279}
  v273:u64 = call(v242,v271,v272) {"function":"f73"}
  ret(v245)
block b17(v256:mutbuf,v257:mutbuf,v259:u64,v260:u64,v261:u64,v262:u64,v264:u64,v265:u64,v267:u64,v268:u64,v270:u64)
  v274:u64 = const() {"value":80}
  v275:u64 = int.add.wrap(v270,v274)
  v276:u64 = call(v257,v275,v268) {"function":"f73"}
  v277:u64 = const() {"value":88}
  v278:u64 = int.add.wrap(v270,v277)
  v279:u64 = call(v256,v265,v267) {"function":"f88"}
  v280:u64 = const() {"value":16}
  v281:u64 = call(v256,v279,v280) {"function":"f49"}
  v282:u64 = call(v256,v257,v281) {"function":"f76"}
  v283:u64 = call(v257,v278,v282) {"function":"f73"}
  jump b18(v256,v257,v259,v260,v261,v262,v264,v265,v267,v268)
block b18(v284:mutbuf,v285:mutbuf,v287:u64,v288:u64,v289:u64,v290:u64,v292:u64,v293:u64,v295:u64,v296:u64)
  v298:u64 = const() {"value":1}
  v299:u64 = int.add.wrap(v295,v298)
  jump b11(v284,v285,v287,v288,v289,v290,v292,v293,v299,v296)
block b19(v301:mutbuf,v302:mutbuf,v304:u64,v305:u64,v306:u64,v307:u64,v309:u64,v312:u64,v313:u64)
  v314:u64 = const() {"value":64}
  v315:u64 = call(v302,v314) {"function":"f72"}
  v316:bool = compare.lt(v312,v315)
  branch v316 b20(v301,v302,v304,v305,v306,v307,v309,v312,v313) b21(v301,v302,v304,v305,v306,v307,v309,v313)
block b20(v317:mutbuf,v318:mutbuf,v320:u64,v321:u64,v322:u64,v323:u64,v325:u64,v328:u64,v329:u64)
  v343:u64 = call(v318,v328) {"function":"f83"}
  v344:u64 = call(v318,v343) {"function":"f79"}
  v345:u64 = const() {"value":0}
  v346:bool = compare.ne(v344,v345)
  branch v346 b22(v317,v318,v320,v321,v322,v323,v325,v328,v329,v343) b23(v317,v318,v320,v321,v322,v323,v325,v328,v329,v343,v346)
block b21(v330:mutbuf,v331:mutbuf,v333:u64,v334:u64,v335:u64,v336:u64,v338:u64,v342:u64)
  v449:u64 = const() {"value":0}
  jump b28(v330,v331,v333,v334,v335,v336,v338,v449,v342)
block b22(v347:mutbuf,v348:mutbuf,v350:u64,v351:u64,v352:u64,v353:u64,v355:u64,v358:u64,v359:u64,v360:u64)
  v377:u64 = const() {"value":32}
  v378:u64 = call(v348,v360,v377) {"function":"f80"}
  v379:u64 = const() {"value":0}
  v380:bool = compare.eq(v378,v379)
  jump b23(v347,v348,v350,v351,v352,v353,v355,v358,v359,v360,v380)
block b23(v362:mutbuf,v363:mutbuf,v365:u64,v366:u64,v367:u64,v368:u64,v370:u64,v373:u64,v374:u64,v375:u64,v376:bool)
  branch v376 b24(v362,v363,v365,v366,v367,v368,v370,v373,v374,v375) b25(v362,v363,v365,v366,v367,v368,v370,v373,v374,v376)
block b24(v381:mutbuf,v382:mutbuf,v384:u64,v385:u64,v386:u64,v387:u64,v389:u64,v392:u64,v393:u64,v394:u64)
  v411:u64 = call(v382,v394) {"function":"f75"}
  v412:u64 = const() {"value":80}
  v413:u64 = int.add.wrap(v411,v412)
  v414:u64 = call(v382,v413) {"function":"f72"}
  v415:bool = compare.ne(v414,v393)
  jump b25(v381,v382,v384,v385,v386,v387,v389,v392,v393,v415)
block b25(v396:mutbuf,v397:mutbuf,v399:u64,v400:u64,v401:u64,v402:u64,v404:u64,v407:u64,v408:u64,v410:bool)
  branch v410 b26(v396,v397,v400) b27(v396,v397,v399,v400,v401,v402,v404,v407,v408)
block b26(v416:mutbuf,v417:mutbuf,v420:u64)
  v444:u64 = const() {"value":0}
  v445:u64 = const() {"value":4294967279}
  v446:u64 = call(v417,v444,v445) {"function":"f73"}
  ret(v420)
block b27(v430:mutbuf,v431:mutbuf,v433:u64,v434:u64,v435:u64,v436:u64,v438:u64,v441:u64,v442:u64)
  v447:u64 = const() {"value":1}
  v448:u64 = int.add.wrap(v441,v447)
  jump b19(v430,v431,v433,v434,v435,v436,v438,v448,v442)
block b28(v450:mutbuf,v451:mutbuf,v453:u64,v454:u64,v455:u64,v456:u64,v458:u64,v461:u64,v462:u64)
  v463:u64 = call(v450,v458) {"function":"f47"}
  v464:bool = compare.lt(v461,v463)
  branch v464 b29(v450,v451,v453,v454,v455,v456,v458,v461,v462) b30(v450,v451,v453,v454,v455,v456)
block b29(v465:mutbuf,v466:mutbuf,v468:u64,v469:u64,v470:u64,v471:u64,v473:u64,v476:u64,v477:u64)
  v491:u64 = call(v465,v473,v476) {"function":"f88"}
  v492:u64 = call(v465,v466,v491) {"function":"f76"}
  v493:u64 = call(v465,v492) {"function":"f78"}
  v494:u64 = const() {"value":12}
  v495:bool = compare.gt(v493,v494)
  branch v495 b31(v465,v466,v468,v469,v470,v471,v473,v476,v477,v492) b51(v465,v466,v468,v469,v470,v471,v473,v476,v477)
block b30(v478:mutbuf,v479:mutbuf,v481:u64,v482:u64,v483:u64,v484:u64)
  v938:u64 = const() {"value":32}
  v939:u64 = int.mul.wrap(v483,v938)
  v940:u64 = int.add.wrap(v484,v939)
  v941:u64 = const() {"value":8}
  v942:u64 = int.add.wrap(v940,v941)
  v943:u64 = call(v479,v942) {"function":"f72"}
  v944:u64 = const() {"value":0}
  v945:bool = compare.eq(v943,v944)
  branch v945 b52(v478,v479,v481,v482,v483,v484) b54(v478,v479,v482)
block b31(v496:mutbuf,v497:mutbuf,v499:u64,v500:u64,v501:u64,v502:u64,v504:u64,v507:u64,v508:u64,v509:u64)
  v524:u64 = const() {"value":16}
  v525:u64 = call(v497,v509,v524) {"function":"f80"}
  v526:u64 = const() {"value":24}
  v527:u64 = call(v497,v509,v526) {"function":"f80"}
  v528:u64 = call(v497,v525) {"function":"f75"}
  v529:u64 = const() {"value":80}
  v530:u64 = int.add.wrap(v528,v529)
  v531:u64 = call(v497,v530) {"function":"f72"}
  v532:bool = compare.ne(v531,v508)
  branch v532 b33(v496,v497,v500) b34(v496,v497,v499,v500,v501,v502,v504,v507,v508,v509,v525,v527)
block b33(v533:mutbuf,v534:mutbuf,v537:u64)
  v565:u64 = const() {"value":0}
  v566:u64 = const() {"value":4294967288}
  v567:u64 = call(v534,v565,v566) {"function":"f73"}
  ret(v537)
block b34(v549:mutbuf,v550:mutbuf,v552:u64,v553:u64,v554:u64,v555:u64,v557:u64,v560:u64,v561:u64,v562:u64,v563:u64,v564:u64)
  v568:u64 = call(v550,v563) {"function":"f75"}
  v569:u64 = const() {"value":88}
  v570:u64 = int.add.wrap(v568,v569)
  v571:u64 = call(v550,v570) {"function":"f72"}
  v572:u64 = const() {"value":18446744073709551615}
  v573:bool = compare.ne(v564,v572)
  branch v573 b35(v549,v550,v552,v553,v554,v555,v557,v560,v561,v562,v571,v564) b39(v549,v550,v552,v553,v554,v555,v557,v560,v561,v562,v571,v564)
block b35(v574:mutbuf,v575:mutbuf,v577:u64,v578:u64,v579:u64,v580:u64,v582:u64,v585:u64,v586:u64,v587:u64,v588:u64,v589:u64)
  v606:u64 = call(v575,v589) {"function":"f75"}
  v607:u64 = const() {"value":80}
  v608:u64 = int.add.wrap(v606,v607)
  v609:u64 = call(v575,v608) {"function":"f72"}
  v610:bool = compare.ne(v609,v586)
  branch v610 b37(v574,v575,v578) b38(v574,v575,v577,v578,v579,v580,v582,v585,v586,v587,v588,v589)
block b37(v611:mutbuf,v612:mutbuf,v615:u64)
  v643:u64 = const() {"value":0}
  v644:u64 = const() {"value":4294967288}
  v645:u64 = call(v612,v643,v644) {"function":"f73"}
  ret(v615)
block b38(v627:mutbuf,v628:mutbuf,v630:u64,v631:u64,v632:u64,v633:u64,v635:u64,v638:u64,v639:u64,v640:u64,v641:u64,v642:u64)
  v646:u64 = call(v628,v642) {"function":"f75"}
  v647:u64 = const() {"value":88}
  v648:u64 = int.add.wrap(v646,v647)
  v649:u64 = call(v628,v648) {"function":"f72"}
  jump b39(v627,v628,v630,v631,v632,v633,v635,v638,v639,v640,v641,v649)
block b39(v650:mutbuf,v651:mutbuf,v653:u64,v654:u64,v655:u64,v656:u64,v658:u64,v661:u64,v662:u64,v663:u64,v664:u64,v665:u64)
  v666:u64 = call(v651,v663) {"function":"f75"}
  v667:u64 = const() {"value":88}
  v668:u64 = int.add.wrap(v666,v667)
  v669:u64 = call(v651,v668) {"function":"f72"}
  v670:u64 = call(v651,v669) {"function":"f75"}
  v671:u64 = const() {"value":32}
  v672:u64 = int.mul.wrap(v655,v671)
  v673:u64 = int.add.wrap(v656,v672)
  v674:u64 = const() {"value":8}
  v675:u64 = int.add.wrap(v673,v674)
  v676:u64 = call(v651,v675) {"function":"f72"}
  v677:u64 = const() {"value":0}
  v678:bool = compare.ne(v676,v677)
  branch v678 b40(v650,v651,v653,v654,v655,v656,v658,v661,v662,v663,v664,v665,v670) b41(v650,v651,v653,v654,v655,v656,v658,v661,v662,v663,v664,v665,v670)
block b40(v679:mutbuf,v680:mutbuf,v682:u64,v683:u64,v684:u64,v685:u64,v687:u64,v690:u64,v691:u64,v692:u64,v693:u64,v694:u64,v696:u64)
  v715:u64 = const() {"value":48}
  v716:u64 = int.add.wrap(v696,v715)
  v717:u64 = call(v680,v716) {"function":"f72"}
  v718:bool = compare.ne(v717,v693)
  branch v718 b43(v679,v680,v682,v683,v684,v685,v687,v690,v691,v692,v696,v718) b42(v679,v680,v682,v683,v684,v685,v687,v690,v691,v692,v694,v696)
block b41(v697:mutbuf,v698:mutbuf,v700:u64,v701:u64,v702:u64,v703:u64,v705:u64,v708:u64,v709:u64,v710:u64,v711:u64,v712:u64,v714:u64)
  v888:u64 = const() {"value":48}
  v889:u64 = int.add.wrap(v714,v888)
  v890:u64 = call(v698,v889,v711) {"function":"f73"}
  v891:u64 = const() {"value":56}
  v892:u64 = int.add.wrap(v714,v891)
  v893:u64 = call(v698,v892,v712) {"function":"f73"}
  v894:u64 = const() {"value":64}
  v895:u64 = int.add.wrap(v714,v894)
  v896:u64 = const() {"value":32}
  v897:u64 = call(v698,v710,v896) {"function":"f80"}
  v898:u64 = call(v698,v895,v897) {"function":"f73"}
  v899:u64 = const() {"value":72}
  v900:u64 = int.add.wrap(v714,v899)
  v901:u64 = const() {"value":40}
  v902:u64 = call(v698,v710,v901) {"function":"f80"}
  v903:u64 = call(v698,v900,v902) {"function":"f73"}
  jump b51(v697,v698,v700,v701,v702,v703,v705,v708,v709)
block b42(v719:mutbuf,v720:mutbuf,v722:u64,v723:u64,v724:u64,v725:u64,v727:u64,v730:u64,v731:u64,v732:u64,v734:u64,v736:u64)
  v757:u64 = const() {"value":56}
  v758:u64 = int.add.wrap(v736,v757)
  v759:u64 = call(v720,v758) {"function":"f72"}
  v760:bool = compare.ne(v759,v734)
  jump b43(v719,v720,v722,v723,v724,v725,v727,v730,v731,v732,v736,v760)
block b43(v738:mutbuf,v739:mutbuf,v741:u64,v742:u64,v743:u64,v744:u64,v746:u64,v749:u64,v750:u64,v751:u64,v755:u64,v756:bool)
  branch v756 b45(v738,v739,v741,v742,v743,v744,v746,v749,v750,v751,v755,v756) b44(v738,v739,v741,v742,v743,v744,v746,v749,v750,v751,v755)
block b44(v761:mutbuf,v762:mutbuf,v764:u64,v765:u64,v766:u64,v767:u64,v769:u64,v772:u64,v773:u64,v774:u64,v778:u64)
  v799:u64 = const() {"value":64}
  v800:u64 = int.add.wrap(v778,v799)
  v801:u64 = call(v762,v800) {"function":"f72"}
  v802:u64 = const() {"value":32}
  v803:u64 = call(v762,v774,v802) {"function":"f80"}
  v804:bool = compare.ne(v801,v803)
  jump b45(v761,v762,v764,v765,v766,v767,v769,v772,v773,v774,v778,v804)
block b45(v780:mutbuf,v781:mutbuf,v783:u64,v784:u64,v785:u64,v786:u64,v788:u64,v791:u64,v792:u64,v793:u64,v797:u64,v798:bool)
  branch v798 b47(v780,v781,v783,v784,v785,v786,v788,v791,v792,v798) b46(v780,v781,v783,v784,v785,v786,v788,v791,v792,v793,v797)
block b46(v805:mutbuf,v806:mutbuf,v808:u64,v809:u64,v810:u64,v811:u64,v813:u64,v816:u64,v817:u64,v818:u64,v822:u64)
  v843:u64 = const() {"value":72}
  v844:u64 = int.add.wrap(v822,v843)
  v845:u64 = call(v806,v844) {"function":"f72"}
  v846:u64 = const() {"value":40}
  v847:u64 = call(v806,v818,v846) {"function":"f80"}
  v848:bool = compare.ne(v845,v847)
  jump b47(v805,v806,v808,v809,v810,v811,v813,v816,v817,v848)
block b47(v824:mutbuf,v825:mutbuf,v827:u64,v828:u64,v829:u64,v830:u64,v832:u64,v835:u64,v836:u64,v842:bool)
  branch v842 b48(v824,v825,v828) b51(v824,v825,v827,v828,v829,v830,v832,v835,v836)
block b48(v849:mutbuf,v850:mutbuf,v853:u64)
  v885:u64 = const() {"value":0}
  v886:u64 = const() {"value":4294967288}
  v887:u64 = call(v850,v885,v886) {"function":"f73"}
  ret(v853)
block b51(v922:mutbuf,v923:mutbuf,v925:u64,v926:u64,v927:u64,v928:u64,v930:u64,v933:u64,v934:u64)
  v936:u64 = const() {"value":1}
  v937:u64 = int.add.wrap(v933,v936)
  jump b28(v922,v923,v925,v926,v927,v928,v930,v937,v934)
block b52(v946:mutbuf,v947:mutbuf,v949:u64,v950:u64,v951:u64,v952:u64)
  v972:u64 = const() {"value":32}
  v973:u64 = int.mul.wrap(v951,v972)
  v974:u64 = int.add.wrap(v952,v973)
  v975:u64 = const() {"value":8}
  v976:u64 = int.add.wrap(v974,v975)
  v977:u64 = const() {"value":1}
  v978:u64 = call(v947,v976,v977) {"function":"f73"}
  v979:u64 = int.mul.wrap(v950,v975)
  v980:u64 = int.add.wrap(v949,v979)
  v981:u64 = call(v947,v980,v951) {"function":"f73"}
  v982:u64 = int.add.wrap(v950,v977)
  jump b54(v946,v947,v982)
block b54(v983:mutbuf,v984:mutbuf,v987:u64)
  ret(v987)
end
fn f103(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16384}
  v5:u64 = call(v1,v3,v4) {"function":"f49"}
  v6:u64 = const() {"value":5}
  v7:u64 = const() {"value":500152823651}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v1,v5,v6,v7,v8,v8) {"function":"f52"}
  v10:bool = compare.ne(v9,v8)
  branch v10 b1(v0,v1,v2,v3) b2(v0,v1,v2,v3,v5)
block b1(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:u64)
  v21:u64 = const() {"value":24}
  v22:u64 = call(v13,v21) {"function":"f72"}
  v23:u64 = const() {"value":1}
  v24:bool = compare.lt(v22,v23)
  branch v24 b3(v11,v12,v13) b4(v11,v12,v13,v14)
block b2(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v41:u64 = const() {"value":15}
  v42:u64 = const() {"value":3342907191969738345}
  v43:u64 = const() {"value":28259009574561891}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v17,v20,v41,v42,v43,v44) {"function":"f52"}
  v46:bool = compare.ne(v45,v44)
  branch v46 b5(v16,v17,v18,v19) b6(v16,v17,v18,v19,v20)
block b3(v25:readbuf,v26:mutbuf,v27:mutbuf)
  v35:u64 = const() {"value":0}
  v36:u64 = const() {"value":4294967280}
  v37:u64 = call(v27,v35,v36) {"function":"f73"}
  ret(v35)
block b4(v30:readbuf,v31:mutbuf,v32:mutbuf,v33:u64)
  v38:u64 = const() {"value":0}
  v39:u64 = const() {"value":72058697844523026}
  v40:u64 = call(v30,v31,v32,v33,v38,v39,v38) {"function":"f91"}
  ret(v40)
block b5(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:u64)
  v57:u64 = const() {"value":24}
  v58:u64 = call(v49,v57) {"function":"f72"}
  v59:u64 = const() {"value":1}
  v60:bool = compare.lt(v58,v59)
  branch v60 b7(v47,v48,v49) b8(v47,v48,v49,v50)
block b6(v52:readbuf,v53:mutbuf,v54:mutbuf,v55:u64,v56:u64)
  v78:u64 = const() {"value":12}
  v79:u64 = const() {"value":3342907191969738345}
  v80:u64 = const() {"value":1885434487}
  v81:u64 = const() {"value":0}
  v82:u64 = call(v53,v56,v78,v79,v80,v81) {"function":"f52"}
  v83:bool = compare.ne(v82,v81)
  branch v83 b9(v52,v53,v54,v55) b10(v52,v53,v54,v55,v56)
block b7(v61:readbuf,v62:mutbuf,v63:mutbuf)
  v71:u64 = const() {"value":0}
  v72:u64 = const() {"value":4294967280}
  v73:u64 = call(v63,v71,v72) {"function":"f73"}
  ret(v71)
block b8(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64)
  v74:u64 = const() {"value":144115188075864081}
  v75:u64 = const() {"value":2251804108652576}
  v76:u64 = const() {"value":0}
  v77:u64 = call(v66,v67,v68,v69,v74,v75,v76) {"function":"f91"}
  ret(v77)
block b9(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64)
  v94:u64 = const() {"value":24}
  v95:u64 = call(v86,v94) {"function":"f72"}
  v96:u64 = const() {"value":1}
  v97:bool = compare.lt(v95,v96)
  branch v97 b11(v84,v85,v86) b12(v84,v85,v86,v87)
block b10(v89:readbuf,v90:mutbuf,v91:mutbuf,v92:u64,v93:u64)
  v115:u64 = const() {"value":15}
  v116:u64 = const() {"value":3342363011023400553}
  v117:u64 = const() {"value":28259009574561891}
  v118:u64 = const() {"value":0}
  v119:u64 = call(v90,v93,v115,v116,v117,v118) {"function":"f52"}
  v120:bool = compare.ne(v119,v118)
  branch v120 b13(v89,v90,v91,v92) b14(v89,v90,v91,v92,v93)
block b11(v98:readbuf,v99:mutbuf,v100:mutbuf)
  v108:u64 = const() {"value":0}
  v109:u64 = const() {"value":4294967280}
  v110:u64 = call(v100,v108,v109) {"function":"f73"}
  ret(v108)
block b12(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64)
  v111:u64 = const() {"value":144115188075864081}
  v112:u64 = const() {"value":4294967328}
  v113:u64 = const() {"value":0}
  v114:u64 = call(v103,v104,v105,v106,v111,v112,v113) {"function":"f91"}
  ret(v114)
block b13(v121:readbuf,v122:mutbuf,v123:mutbuf,v124:u64)
  v131:u64 = const() {"value":24}
  v132:u64 = call(v123,v131) {"function":"f72"}
  v133:u64 = const() {"value":1}
  v134:bool = compare.lt(v132,v133)
  branch v134 b15(v121,v122,v123) b16(v121,v122,v123,v124)
block b14(v126:readbuf,v127:mutbuf,v128:mutbuf,v129:u64,v130:u64)
  v152:u64 = const() {"value":12}
  v153:u64 = const() {"value":3342363011023400553}
  v154:u64 = const() {"value":1885434487}
  v155:u64 = const() {"value":0}
  v156:u64 = call(v127,v130,v152,v153,v154,v155) {"function":"f52"}
  v157:bool = compare.ne(v156,v155)
  branch v157 b17(v126,v127,v128,v129) b18(v126,v127,v128,v129,v130)
block b15(v135:readbuf,v136:mutbuf,v137:mutbuf)
  v145:u64 = const() {"value":0}
  v146:u64 = const() {"value":4294967280}
  v147:u64 = call(v137,v145,v146) {"function":"f73"}
  ret(v145)
block b16(v140:readbuf,v141:mutbuf,v142:mutbuf,v143:u64)
  v148:u64 = const() {"value":144115188075864081}
  v149:u64 = const() {"value":2251804108652576}
  v150:u64 = const() {"value":0}
  v151:u64 = call(v140,v141,v142,v143,v148,v149,v150) {"function":"f91"}
  ret(v151)
block b17(v158:readbuf,v159:mutbuf,v160:mutbuf,v161:u64)
  v168:u64 = const() {"value":24}
  v169:u64 = call(v160,v168) {"function":"f72"}
  v170:u64 = const() {"value":1}
  v171:bool = compare.lt(v169,v170)
  branch v171 b19(v158,v159,v160) b20(v158,v159,v160,v161)
block b18(v163:readbuf,v164:mutbuf,v165:mutbuf,v166:u64,v167:u64)
  v189:u64 = const() {"value":15}
  v190:u64 = const() {"value":3345177735020703337}
  v191:u64 = const() {"value":28259009574561891}
  v192:u64 = const() {"value":0}
  v193:u64 = call(v164,v167,v189,v190,v191,v192) {"function":"f52"}
  v194:bool = compare.ne(v193,v192)
  branch v194 b21(v163,v164,v165,v166) b22(v163,v164,v165,v166,v167)
block b19(v172:readbuf,v173:mutbuf,v174:mutbuf)
  v182:u64 = const() {"value":0}
  v183:u64 = const() {"value":4294967280}
  v184:u64 = call(v174,v182,v183) {"function":"f73"}
  ret(v182)
block b20(v177:readbuf,v178:mutbuf,v179:mutbuf,v180:u64)
  v185:u64 = const() {"value":144115188075864081}
  v186:u64 = const() {"value":4294967328}
  v187:u64 = const() {"value":0}
  v188:u64 = call(v177,v178,v179,v180,v185,v186,v187) {"function":"f91"}
  ret(v188)
block b21(v195:readbuf,v196:mutbuf,v197:mutbuf,v198:u64)
  v205:u64 = const() {"value":24}
  v206:u64 = call(v197,v205) {"function":"f72"}
  v207:u64 = const() {"value":1}
  v208:bool = compare.lt(v206,v207)
  branch v208 b23(v195,v196,v197) b24(v195,v196,v197,v198)
block b22(v200:readbuf,v201:mutbuf,v202:mutbuf,v203:u64,v204:u64)
  v226:u64 = const() {"value":12}
  v227:u64 = const() {"value":3345177735020703337}
  v228:u64 = const() {"value":1885434487}
  v229:u64 = const() {"value":0}
  v230:u64 = call(v201,v204,v226,v227,v228,v229) {"function":"f52"}
  v231:bool = compare.ne(v230,v229)
  branch v231 b25(v200,v201,v202,v203) b26(v200,v201,v202,v203,v204)
block b23(v209:readbuf,v210:mutbuf,v211:mutbuf)
  v219:u64 = const() {"value":0}
  v220:u64 = const() {"value":4294967280}
  v221:u64 = call(v211,v219,v220) {"function":"f73"}
  ret(v219)
block b24(v214:readbuf,v215:mutbuf,v216:mutbuf,v217:u64)
  v222:u64 = const() {"value":144115188075864081}
  v223:u64 = const() {"value":2251804108652576}
  v224:u64 = const() {"value":0}
  v225:u64 = call(v214,v215,v216,v217,v222,v223,v224) {"function":"f91"}
  ret(v225)
block b25(v232:readbuf,v233:mutbuf,v234:mutbuf,v235:u64)
  v242:u64 = const() {"value":24}
  v243:u64 = call(v234,v242) {"function":"f72"}
  v244:u64 = const() {"value":1}
  v245:bool = compare.lt(v243,v244)
  branch v245 b27(v232,v233,v234) b28(v232,v233,v234,v235)
block b26(v237:readbuf,v238:mutbuf,v239:mutbuf,v240:u64,v241:u64)
  v263:u64 = const() {"value":15}
  v264:u64 = const() {"value":3347979251993570921}
  v265:u64 = const() {"value":28259009574561891}
  v266:u64 = const() {"value":0}
  v267:u64 = call(v238,v241,v263,v264,v265,v266) {"function":"f52"}
  v268:bool = compare.ne(v267,v266)
  branch v268 b29(v237,v238,v239,v240) b30(v237,v238,v239,v240,v241)
block b27(v246:readbuf,v247:mutbuf,v248:mutbuf)
  v256:u64 = const() {"value":0}
  v257:u64 = const() {"value":4294967280}
  v258:u64 = call(v248,v256,v257) {"function":"f73"}
  ret(v256)
block b28(v251:readbuf,v252:mutbuf,v253:mutbuf,v254:u64)
  v259:u64 = const() {"value":144115188075864081}
  v260:u64 = const() {"value":4294967328}
  v261:u64 = const() {"value":0}
  v262:u64 = call(v251,v252,v253,v254,v259,v260,v261) {"function":"f91"}
  ret(v262)
block b29(v269:readbuf,v270:mutbuf,v271:mutbuf,v272:u64)
  v279:u64 = const() {"value":24}
  v280:u64 = call(v271,v279) {"function":"f72"}
  v281:u64 = const() {"value":1}
  v282:bool = compare.lt(v280,v281)
  branch v282 b31(v269,v270,v271) b32(v269,v270,v271,v272)
block b30(v274:readbuf,v275:mutbuf,v276:mutbuf,v277:u64,v278:u64)
  v300:u64 = const() {"value":15}
  v301:u64 = const() {"value":3345441639286206057}
  v302:u64 = const() {"value":28259009574561891}
  v303:u64 = const() {"value":0}
  v304:u64 = call(v275,v278,v300,v301,v302,v303) {"function":"f52"}
  v305:bool = compare.ne(v304,v303)
  branch v305 b33(v274,v275,v276,v277) b34(v274,v275,v276,v277,v278)
block b31(v283:readbuf,v284:mutbuf,v285:mutbuf)
  v293:u64 = const() {"value":0}
  v294:u64 = const() {"value":4294967280}
  v295:u64 = call(v285,v293,v294) {"function":"f73"}
  ret(v293)
block b32(v288:readbuf,v289:mutbuf,v290:mutbuf,v291:u64)
  v296:u64 = const() {"value":144115188075864081}
  v297:u64 = const() {"value":2251804108652576}
  v298:u64 = const() {"value":0}
  v299:u64 = call(v288,v289,v290,v291,v296,v297,v298) {"function":"f91"}
  ret(v299)
block b33(v306:readbuf,v307:mutbuf,v308:mutbuf,v309:u64)
  v316:u64 = const() {"value":24}
  v317:u64 = call(v308,v316) {"function":"f72"}
  v318:u64 = const() {"value":1}
  v319:bool = compare.lt(v317,v318)
  branch v319 b35(v306,v307,v308) b36(v306,v307,v308,v309)
block b34(v311:readbuf,v312:mutbuf,v313:mutbuf,v314:u64,v315:u64)
  v337:u64 = const() {"value":15}
  v338:u64 = const() {"value":3345163467139346025}
  v339:u64 = const() {"value":28259009574561891}
  v340:u64 = const() {"value":0}
  v341:u64 = call(v312,v315,v337,v338,v339,v340) {"function":"f52"}
  v342:bool = compare.ne(v341,v340)
  branch v342 b37(v311,v312,v313,v314) b38(v311,v312,v313,v314,v315)
block b35(v320:readbuf,v321:mutbuf,v322:mutbuf)
  v330:u64 = const() {"value":0}
  v331:u64 = const() {"value":4294967280}
  v332:u64 = call(v322,v330,v331) {"function":"f73"}
  ret(v330)
block b36(v325:readbuf,v326:mutbuf,v327:mutbuf,v328:u64)
  v333:u64 = const() {"value":144115188075864081}
  v334:u64 = const() {"value":2251804108652576}
  v335:u64 = const() {"value":0}
  v336:u64 = call(v325,v326,v327,v328,v333,v334,v335) {"function":"f91"}
  ret(v336)
block b37(v343:readbuf,v344:mutbuf,v345:mutbuf,v346:u64)
  v353:u64 = const() {"value":24}
  v354:u64 = call(v345,v353) {"function":"f72"}
  v355:u64 = const() {"value":1}
  v356:bool = compare.lt(v354,v355)
  branch v356 b39(v343,v344,v345) b40(v343,v344,v345,v346)
block b38(v348:readbuf,v349:mutbuf,v350:mutbuf,v351:u64,v352:u64)
  v374:u64 = const() {"value":15}
  v375:u64 = const() {"value":3346852316999609961}
  v376:u64 = const() {"value":28259009574561891}
  v377:u64 = const() {"value":0}
  v378:u64 = call(v349,v352,v374,v375,v376,v377) {"function":"f52"}
  v379:bool = compare.ne(v378,v377)
  branch v379 b41(v348,v349,v350,v351) b42(v348,v349,v350,v351,v352)
block b39(v357:readbuf,v358:mutbuf,v359:mutbuf)
  v367:u64 = const() {"value":0}
  v368:u64 = const() {"value":4294967280}
  v369:u64 = call(v359,v367,v368) {"function":"f73"}
  ret(v367)
block b40(v362:readbuf,v363:mutbuf,v364:mutbuf,v365:u64)
  v370:u64 = const() {"value":144115188075864081}
  v371:u64 = const() {"value":2251804108652576}
  v372:u64 = const() {"value":0}
  v373:u64 = call(v362,v363,v364,v365,v370,v371,v372) {"function":"f91"}
  ret(v373)
block b41(v380:readbuf,v381:mutbuf,v382:mutbuf,v383:u64)
  v390:u64 = const() {"value":24}
  v391:u64 = call(v382,v390) {"function":"f72"}
  v392:u64 = const() {"value":1}
  v393:bool = compare.lt(v391,v392)
  branch v393 b43(v380,v381,v382) b44(v380,v381,v382,v383)
block b42(v385:readbuf,v386:mutbuf,v387:mutbuf,v388:u64,v389:u64)
  v411:u64 = const() {"value":7}
  v412:u64 = const() {"value":28268861341329762}
  v413:u64 = const() {"value":0}
  v414:u64 = call(v386,v389,v411,v412,v413,v413) {"function":"f52"}
  v415:bool = compare.ne(v414,v413)
  branch v415 b45(v385,v386,v387,v388) b46(v385,v386,v387,v388,v389)
block b43(v394:readbuf,v395:mutbuf,v396:mutbuf)
  v404:u64 = const() {"value":0}
  v405:u64 = const() {"value":4294967280}
  v406:u64 = call(v396,v404,v405) {"function":"f73"}
  ret(v404)
block b44(v399:readbuf,v400:mutbuf,v401:mutbuf,v402:u64)
  v407:u64 = const() {"value":144115188075864081}
  v408:u64 = const() {"value":2251804108652576}
  v409:u64 = const() {"value":0}
  v410:u64 = call(v399,v400,v401,v402,v407,v408,v409) {"function":"f91"}
  ret(v410)
block b45(v416:readbuf,v417:mutbuf,v418:mutbuf,v419:u64)
  v426:u64 = const() {"value":24}
  v427:u64 = call(v418,v426) {"function":"f72"}
  v428:u64 = const() {"value":1}
  v429:bool = compare.lt(v427,v428)
  branch v429 b47(v416,v417,v418) b48(v416,v417,v418,v419)
block b46(v421:readbuf,v422:mutbuf,v423:mutbuf,v424:u64,v425:u64)
  v447:u64 = const() {"value":6}
  v448:u64 = const() {"value":125821846317410}
  v449:u64 = const() {"value":0}
  v450:u64 = call(v422,v425,v447,v448,v449,v449) {"function":"f52"}
  v451:bool = compare.ne(v450,v449)
  branch v451 b49(v421,v422,v423,v424) b50(v421,v422,v423,v424,v425)
block b47(v430:readbuf,v431:mutbuf,v432:mutbuf)
  v440:u64 = const() {"value":0}
  v441:u64 = const() {"value":4294967280}
  v442:u64 = call(v432,v440,v441) {"function":"f73"}
  ret(v440)
block b48(v435:readbuf,v436:mutbuf,v437:mutbuf,v438:u64)
  v443:u64 = const() {"value":144115188075864081}
  v444:u64 = const() {"value":4294967328}
  v445:u64 = const() {"value":0}
  v446:u64 = call(v435,v436,v437,v438,v443,v444,v445) {"function":"f91"}
  ret(v446)
block b49(v452:readbuf,v453:mutbuf,v454:mutbuf,v455:u64)
  v462:u64 = const() {"value":24}
  v463:u64 = call(v454,v462) {"function":"f72"}
  v464:u64 = const() {"value":1}
  v465:bool = compare.lt(v463,v464)
  branch v465 b51(v452,v453,v454) b52(v452,v453,v454,v455)
block b50(v457:readbuf,v458:mutbuf,v459:mutbuf,v460:u64,v461:u64)
  v483:u64 = const() {"value":7}
  v484:u64 = const() {"value":32210709311154530}
  v485:u64 = const() {"value":0}
  v486:u64 = call(v458,v461,v483,v484,v485,v485) {"function":"f52"}
  v487:bool = compare.ne(v486,v485)
  branch v487 b53(v457,v458,v459,v460) b54(v457,v458,v459,v460,v461)
block b51(v466:readbuf,v467:mutbuf,v468:mutbuf)
  v476:u64 = const() {"value":0}
  v477:u64 = const() {"value":4294967280}
  v478:u64 = call(v468,v476,v477) {"function":"f73"}
  ret(v476)
block b52(v471:readbuf,v472:mutbuf,v473:mutbuf,v474:u64)
  v479:u64 = const() {"value":144115188075864081}
  v480:u64 = const() {"value":4294967328}
  v481:u64 = const() {"value":0}
  v482:u64 = call(v471,v472,v473,v474,v479,v480,v481) {"function":"f91"}
  ret(v482)
block b53(v488:readbuf,v489:mutbuf,v490:mutbuf,v491:u64)
  v498:u64 = const() {"value":24}
  v499:u64 = call(v490,v498) {"function":"f72"}
  v500:u64 = const() {"value":1}
  v501:bool = compare.lt(v499,v500)
  branch v501 b55(v488,v489,v490) b56(v488,v489,v490,v491)
block b54(v493:readbuf,v494:mutbuf,v495:mutbuf,v496:u64,v497:u64)
  v519:u64 = const() {"value":7}
  v520:u64 = const() {"value":32773616314902882}
  v521:u64 = const() {"value":0}
  v522:u64 = call(v494,v497,v519,v520,v521,v521) {"function":"f52"}
  v523:bool = compare.ne(v522,v521)
  branch v523 b57(v493,v494,v495,v496) b58(v493,v494,v495,v496,v497)
block b55(v502:readbuf,v503:mutbuf,v504:mutbuf)
  v512:u64 = const() {"value":0}
  v513:u64 = const() {"value":4294967280}
  v514:u64 = call(v504,v512,v513) {"function":"f73"}
  ret(v512)
block b56(v507:readbuf,v508:mutbuf,v509:mutbuf,v510:u64)
  v515:u64 = const() {"value":144115188075864081}
  v516:u64 = const() {"value":4294967328}
  v517:u64 = const() {"value":0}
  v518:u64 = call(v507,v508,v509,v510,v515,v516,v517) {"function":"f91"}
  ret(v518)
block b57(v524:readbuf,v525:mutbuf,v526:mutbuf,v527:u64)
  v534:u64 = const() {"value":24}
  v535:u64 = call(v526,v534) {"function":"f72"}
  v536:u64 = const() {"value":1}
  v537:bool = compare.lt(v535,v536)
  branch v537 b59(v524,v525,v526) b60(v524,v525,v526,v527)
block b58(v529:readbuf,v530:mutbuf,v531:mutbuf,v532:u64,v533:u64)
  v555:u64 = const() {"value":15}
  v556:u64 = const() {"value":3343752772246072937}
  v557:u64 = const() {"value":28259009574561891}
  v558:u64 = const() {"value":0}
  v559:u64 = call(v530,v533,v555,v556,v557,v558) {"function":"f52"}
  v560:bool = compare.ne(v559,v558)
  branch v560 b61(v529,v530,v531,v532) b62(v529,v530,v531,v532,v533)
block b59(v538:readbuf,v539:mutbuf,v540:mutbuf)
  v548:u64 = const() {"value":0}
  v549:u64 = const() {"value":4294967280}
  v550:u64 = call(v540,v548,v549) {"function":"f73"}
  ret(v548)
block b60(v543:readbuf,v544:mutbuf,v545:mutbuf,v546:u64)
  v551:u64 = const() {"value":72057594037927953}
  v552:u64 = const() {"value":4294967328}
  v553:u64 = const() {"value":0}
  v554:u64 = call(v543,v544,v545,v546,v551,v552,v553) {"function":"f91"}
  ret(v554)
block b61(v561:readbuf,v562:mutbuf,v563:mutbuf,v564:u64)
  v571:u64 = const() {"value":24}
  v572:u64 = call(v563,v571) {"function":"f72"}
  v573:u64 = const() {"value":1}
  v574:bool = compare.lt(v572,v573)
  branch v574 b63(v561,v562,v563) b64(v561,v562,v563,v564)
block b62(v566:readbuf,v567:mutbuf,v568:mutbuf,v569:u64,v570:u64)
  v592:u64 = const() {"value":10}
  v593:u64 = const() {"value":3343204061216075619}
  v594:u64 = const() {"value":29029}
  v595:u64 = const() {"value":0}
  v596:u64 = call(v567,v570,v592,v593,v594,v595) {"function":"f52"}
  v597:bool = compare.ne(v596,v595)
  branch v597 b65(v566,v567,v568,v569) b66(v566,v567,v568,v569,v570)
block b63(v575:readbuf,v576:mutbuf,v577:mutbuf)
  v585:u64 = const() {"value":0}
  v586:u64 = const() {"value":4294967280}
  v587:u64 = call(v577,v585,v586) {"function":"f73"}
  ret(v585)
block b64(v580:readbuf,v581:mutbuf,v582:mutbuf,v583:u64)
  v588:u64 = const() {"value":72057594037927953}
  v589:u64 = const() {"value":2251804108652576}
  v590:u64 = const() {"value":0}
  v591:u64 = call(v580,v581,v582,v583,v588,v589,v590) {"function":"f91"}
  ret(v591)
block b65(v598:readbuf,v599:mutbuf,v600:mutbuf,v601:u64)
  v608:u64 = const() {"value":24}
  v609:u64 = call(v600,v608) {"function":"f72"}
  v610:u64 = const() {"value":1}
  v611:bool = compare.lt(v609,v610)
  branch v611 b67(v598,v599,v600) b68(v598,v599,v600,v601)
block b66(v603:readbuf,v604:mutbuf,v605:mutbuf,v606:u64,v607:u64)
  v629:u64 = const() {"value":10}
  v630:u64 = const() {"value":3343204061216075619}
  v631:u64 = const() {"value":25966}
  v632:u64 = const() {"value":0}
  v633:u64 = call(v604,v607,v629,v630,v631,v632) {"function":"f52"}
  v634:bool = compare.ne(v633,v632)
  branch v634 b69(v603,v604,v605,v606) b70(v603,v604,v605,v606,v607)
block b67(v612:readbuf,v613:mutbuf,v614:mutbuf)
  v622:u64 = const() {"value":0}
  v623:u64 = const() {"value":4294967280}
  v624:u64 = call(v614,v622,v623) {"function":"f73"}
  ret(v622)
block b68(v617:readbuf,v618:mutbuf,v619:mutbuf,v620:u64)
  v625:u64 = const() {"value":144115188075864083}
  v626:u64 = const() {"value":4294967307}
  v627:u64 = const() {"value":0}
  v628:u64 = call(v617,v618,v619,v620,v625,v626,v627) {"function":"f91"}
  ret(v628)
block b69(v635:readbuf,v636:mutbuf,v637:mutbuf,v638:u64)
  v645:u64 = const() {"value":24}
  v646:u64 = call(v637,v645) {"function":"f72"}
  v647:u64 = const() {"value":1}
  v648:bool = compare.lt(v646,v647)
  branch v648 b71(v635,v636,v637) b72(v635,v636,v637,v638)
block b70(v640:readbuf,v641:mutbuf,v642:mutbuf,v643:u64,v644:u64)
  v666:u64 = const() {"value":10}
  v667:u64 = const() {"value":3343204061216075619}
  v668:u64 = const() {"value":29804}
  v669:u64 = const() {"value":0}
  v670:u64 = call(v641,v644,v666,v667,v668,v669) {"function":"f52"}
  v671:bool = compare.ne(v670,v669)
  branch v671 b73(v640,v641,v642,v643) b74(v640,v641,v642,v643,v644)
block b71(v649:readbuf,v650:mutbuf,v651:mutbuf)
  v659:u64 = const() {"value":0}
  v660:u64 = const() {"value":4294967280}
  v661:u64 = call(v651,v659,v660) {"function":"f73"}
  ret(v659)
block b72(v654:readbuf,v655:mutbuf,v656:mutbuf,v657:u64)
  v662:u64 = const() {"value":144115188075864083}
  v663:u64 = const() {"value":4294967307}
  v664:u64 = const() {"value":0}
  v665:u64 = call(v654,v655,v656,v657,v662,v663,v664) {"function":"f91"}
  ret(v665)
block b73(v672:readbuf,v673:mutbuf,v674:mutbuf,v675:u64)
  v682:u64 = const() {"value":24}
  v683:u64 = call(v674,v682) {"function":"f72"}
  v684:u64 = const() {"value":1}
  v685:bool = compare.lt(v683,v684)
  branch v685 b75(v672,v673,v674) b76(v672,v673,v674,v675)
block b74(v677:readbuf,v678:mutbuf,v679:mutbuf,v680:u64,v681:u64)
  v703:u64 = const() {"value":10}
  v704:u64 = const() {"value":3343204061216075619}
  v705:u64 = const() {"value":25964}
  v706:u64 = const() {"value":0}
  v707:u64 = call(v678,v681,v703,v704,v705,v706) {"function":"f52"}
  v708:bool = compare.ne(v707,v706)
  branch v708 b77(v677,v678,v679,v680) b78(v677,v678,v679,v680,v681)
block b75(v686:readbuf,v687:mutbuf,v688:mutbuf)
  v696:u64 = const() {"value":0}
  v697:u64 = const() {"value":4294967280}
  v698:u64 = call(v688,v696,v697) {"function":"f73"}
  ret(v696)
block b76(v691:readbuf,v692:mutbuf,v693:mutbuf,v694:u64)
  v699:u64 = const() {"value":144115188075864081}
  v700:u64 = const() {"value":4294967307}
  v701:u64 = const() {"value":0}
  v702:u64 = call(v691,v692,v693,v694,v699,v700,v701) {"function":"f91"}
  ret(v702)
block b77(v709:readbuf,v710:mutbuf,v711:mutbuf,v712:u64)
  v719:u64 = const() {"value":24}
  v720:u64 = call(v711,v719) {"function":"f72"}
  v721:u64 = const() {"value":1}
  v722:bool = compare.lt(v720,v721)
  branch v722 b79(v709,v710,v711) b80(v709,v710,v711,v712)
block b78(v714:readbuf,v715:mutbuf,v716:mutbuf,v717:u64,v718:u64)
  v740:u64 = const() {"value":10}
  v741:u64 = const() {"value":3343204061216075619}
  v742:u64 = const() {"value":29799}
  v743:u64 = const() {"value":0}
  v744:u64 = call(v715,v718,v740,v741,v742,v743) {"function":"f52"}
  v745:bool = compare.ne(v744,v743)
  branch v745 b81(v714,v715,v716,v717) b82(v714,v715,v716,v717,v718)
block b79(v723:readbuf,v724:mutbuf,v725:mutbuf)
  v733:u64 = const() {"value":0}
  v734:u64 = const() {"value":4294967280}
  v735:u64 = call(v725,v733,v734) {"function":"f73"}
  ret(v733)
block b80(v728:readbuf,v729:mutbuf,v730:mutbuf,v731:u64)
  v736:u64 = const() {"value":144115188075864081}
  v737:u64 = const() {"value":4294967307}
  v738:u64 = const() {"value":0}
  v739:u64 = call(v728,v729,v730,v731,v736,v737,v738) {"function":"f91"}
  ret(v739)
block b81(v746:readbuf,v747:mutbuf,v748:mutbuf,v749:u64)
  v756:u64 = const() {"value":24}
  v757:u64 = call(v748,v756) {"function":"f72"}
  v758:u64 = const() {"value":1}
  v759:bool = compare.lt(v757,v758)
  branch v759 b83(v746,v747,v748) b84(v746,v747,v748,v749)
block b82(v751:readbuf,v752:mutbuf,v753:mutbuf,v754:u64,v755:u64)
  v777:u64 = const() {"value":10}
  v778:u64 = const() {"value":3343204061216075619}
  v779:u64 = const() {"value":25959}
  v780:u64 = const() {"value":0}
  v781:u64 = call(v752,v755,v777,v778,v779,v780) {"function":"f52"}
  v782:bool = compare.ne(v781,v780)
  branch v782 b85(v751,v752,v753,v754) b86(v751,v752,v753,v754,v755)
block b83(v760:readbuf,v761:mutbuf,v762:mutbuf)
  v770:u64 = const() {"value":0}
  v771:u64 = const() {"value":4294967280}
  v772:u64 = call(v762,v770,v771) {"function":"f73"}
  ret(v770)
block b84(v765:readbuf,v766:mutbuf,v767:mutbuf,v768:u64)
  v773:u64 = const() {"value":144115188075864081}
  v774:u64 = const() {"value":4294967307}
  v775:u64 = const() {"value":0}
  v776:u64 = call(v765,v766,v767,v768,v773,v774,v775) {"function":"f91"}
  ret(v776)
block b85(v783:readbuf,v784:mutbuf,v785:mutbuf,v786:u64)
  v793:u64 = const() {"value":24}
  v794:u64 = call(v785,v793) {"function":"f72"}
  v795:u64 = const() {"value":1}
  v796:bool = compare.lt(v794,v795)
  branch v796 b87(v783,v784,v785) b88(v783,v784,v785,v786)
block b86(v788:readbuf,v789:mutbuf,v790:mutbuf,v791:u64,v792:u64)
  v814:u64 = const() {"value":8}
  v815:u64 = const() {"value":8390045776481316706}
  v816:u64 = const() {"value":0}
  v817:u64 = call(v789,v792,v814,v815,v816,v816) {"function":"f52"}
  v818:bool = compare.ne(v817,v816)
  branch v818 b89(v788,v789,v790,v791) b90(v788,v789,v790,v791,v792)
block b87(v797:readbuf,v798:mutbuf,v799:mutbuf)
  v807:u64 = const() {"value":0}
  v808:u64 = const() {"value":4294967280}
  v809:u64 = call(v799,v807,v808) {"function":"f73"}
  ret(v807)
block b88(v802:readbuf,v803:mutbuf,v804:mutbuf,v805:u64)
  v810:u64 = const() {"value":144115188075864081}
  v811:u64 = const() {"value":4294967307}
  v812:u64 = const() {"value":0}
  v813:u64 = call(v802,v803,v804,v805,v810,v811,v812) {"function":"f91"}
  ret(v813)
block b89(v819:readbuf,v820:mutbuf,v821:mutbuf,v822:u64)
  v829:u64 = const() {"value":24}
  v830:u64 = call(v821,v829) {"function":"f72"}
  v831:u64 = const() {"value":1}
  v832:bool = compare.lt(v830,v831)
  branch v832 b91(v819,v820,v821) b92(v819,v820,v821,v822)
block b90(v824:readbuf,v825:mutbuf,v826:mutbuf,v827:u64,v828:u64)
  v850:u64 = const() {"value":8}
  v851:u64 = const() {"value":7236828503246597986}
  v852:u64 = const() {"value":0}
  v853:u64 = call(v825,v828,v850,v851,v852,v852) {"function":"f52"}
  v854:bool = compare.ne(v853,v852)
  branch v854 b93(v824,v825,v826,v827) b94(v824,v825,v826,v827,v828)
block b91(v833:readbuf,v834:mutbuf,v835:mutbuf)
  v843:u64 = const() {"value":0}
  v844:u64 = const() {"value":4294967280}
  v845:u64 = call(v835,v843,v844) {"function":"f73"}
  ret(v843)
block b92(v838:readbuf,v839:mutbuf,v840:mutbuf,v841:u64)
  v846:u64 = const() {"value":72057594037927947}
  v847:u64 = const() {"value":4294967307}
  v848:u64 = const() {"value":0}
  v849:u64 = call(v838,v839,v840,v841,v846,v847,v848) {"function":"f91"}
  ret(v849)
block b93(v855:readbuf,v856:mutbuf,v857:mutbuf,v858:u64)
  v865:u64 = const() {"value":24}
  v866:u64 = call(v857,v865) {"function":"f72"}
  v867:u64 = const() {"value":1}
  v868:bool = compare.lt(v866,v867)
  branch v868 b95(v855,v856,v857) b96(v855,v856,v857,v858)
block b94(v860:readbuf,v861:mutbuf,v862:mutbuf,v863:u64,v864:u64)
  v886:u64 = const() {"value":7}
  v887:u64 = const() {"value":32210392523435874}
  v888:u64 = const() {"value":0}
  v889:u64 = call(v861,v864,v886,v887,v888,v888) {"function":"f52"}
  v890:bool = compare.ne(v889,v888)
  branch v890 b97(v860,v861,v862,v863) b98(v860,v861,v862,v863,v864)
block b95(v869:readbuf,v870:mutbuf,v871:mutbuf)
  v879:u64 = const() {"value":0}
  v880:u64 = const() {"value":4294967280}
  v881:u64 = call(v871,v879,v880) {"function":"f73"}
  ret(v879)
block b96(v874:readbuf,v875:mutbuf,v876:mutbuf,v877:u64)
  v882:u64 = const() {"value":144115188075858699}
  v883:u64 = const() {"value":4294967307}
  v884:u64 = const() {"value":0}
  v885:u64 = call(v874,v875,v876,v877,v882,v883,v884) {"function":"f91"}
  ret(v885)
block b97(v891:readbuf,v892:mutbuf,v893:mutbuf,v894:u64)
  v901:u64 = const() {"value":24}
  v902:u64 = call(v893,v901) {"function":"f72"}
  v903:u64 = const() {"value":1}
  v904:bool = compare.lt(v902,v903)
  branch v904 b99(v891,v892,v893) b100(v891,v892,v893,v894)
block b98(v896:readbuf,v897:mutbuf,v898:mutbuf,v899:u64,v900:u64)
  v922:u64 = const() {"value":8}
  v923:u64 = const() {"value":8391157609330404969}
  v924:u64 = const() {"value":0}
  v925:u64 = call(v897,v900,v922,v923,v924,v924) {"function":"f52"}
  v926:bool = compare.ne(v925,v924)
  branch v926 b101(v896,v897,v898,v899) b102(v896,v897,v898,v899,v900)
block b99(v905:readbuf,v906:mutbuf,v907:mutbuf)
  v915:u64 = const() {"value":0}
  v916:u64 = const() {"value":4294967280}
  v917:u64 = call(v907,v915,v916) {"function":"f73"}
  ret(v915)
block b100(v910:readbuf,v911:mutbuf,v912:mutbuf,v913:u64)
  v918:u64 = const() {"value":144115188075858699}
  v919:u64 = const() {"value":4294967307}
  v920:u64 = const() {"value":0}
  v921:u64 = call(v910,v911,v912,v913,v918,v919,v920) {"function":"f91"}
  ret(v921)
block b101(v927:readbuf,v928:mutbuf,v929:mutbuf,v930:u64)
  v937:u64 = const() {"value":24}
  v938:u64 = call(v929,v937) {"function":"f72"}
  v939:u64 = const() {"value":1}
  v940:bool = compare.lt(v938,v939)
  branch v940 b103(v927,v928,v929) b104(v927,v928,v929,v930)
block b102(v932:readbuf,v933:mutbuf,v934:mutbuf,v935:u64,v936:u64)
  v958:u64 = const() {"value":6}
  v959:u64 = const() {"value":127970252186995}
  v960:u64 = const() {"value":0}
  v961:u64 = call(v933,v936,v958,v959,v960,v960) {"function":"f52"}
  v962:bool = compare.ne(v961,v960)
  branch v962 b105(v932,v933,v934,v935) b106(v932,v933,v934,v935,v936)
block b103(v941:readbuf,v942:mutbuf,v943:mutbuf)
  v951:u64 = const() {"value":0}
  v952:u64 = const() {"value":4294967280}
  v953:u64 = call(v943,v951,v952) {"function":"f73"}
  ret(v951)
block b104(v946:readbuf,v947:mutbuf,v948:mutbuf,v949:u64)
  v954:u64 = const() {"value":72057594037927953}
  v955:u64 = const() {"value":144117391394078737}
  v956:u64 = const() {"value":0}
  v957:u64 = call(v946,v947,v948,v949,v954,v955,v956) {"function":"f91"}
  ret(v957)
block b105(v963:readbuf,v964:mutbuf,v965:mutbuf,v966:u64)
  v973:u64 = const() {"value":24}
  v974:u64 = call(v965,v973) {"function":"f72"}
  v975:u64 = const() {"value":1}
  v976:bool = compare.lt(v974,v975)
  branch v976 b107(v963,v964,v965) b108(v963,v964,v965,v966)
block b106(v968:readbuf,v969:mutbuf,v970:mutbuf,v971:u64,v972:u64)
  v994:u64 = const() {"value":10}
  v995:u64 = const() {"value":7939408972936017250}
  v996:u64 = const() {"value":30565}
  v997:u64 = const() {"value":0}
  v998:u64 = call(v969,v972,v994,v995,v996,v997) {"function":"f52"}
  v999:bool = compare.ne(v998,v997)
  branch v999 b109(v968,v969,v970,v971) b110(v968,v969,v970,v971,v972)
block b107(v977:readbuf,v978:mutbuf,v979:mutbuf)
  v987:u64 = const() {"value":0}
  v988:u64 = const() {"value":4294967280}
  v989:u64 = call(v979,v987,v988) {"function":"f73"}
  ret(v987)
block b108(v982:readbuf,v983:mutbuf,v984:mutbuf,v985:u64)
  v990:u64 = const() {"value":216172782115951115}
  v991:u64 = const() {"value":4294967329}
  v992:u64 = const() {"value":0}
  v993:u64 = call(v982,v983,v984,v985,v990,v991,v992) {"function":"f91"}
  ret(v993)
block b109(v1000:readbuf,v1001:mutbuf,v1002:mutbuf,v1003:u64)
  v1010:u64 = const() {"value":24}
  v1011:u64 = call(v1002,v1010) {"function":"f72"}
  v1012:u64 = const() {"value":1}
  v1013:bool = compare.lt(v1011,v1012)
  branch v1013 b111(v1000,v1001,v1002) b112(v1000,v1001,v1002,v1003)
block b110(v1005:readbuf,v1006:mutbuf,v1007:mutbuf,v1008:u64,v1009:u64)
  v1031:u64 = const() {"value":14}
  v1032:u64 = const() {"value":8371754537163584866}
  v1033:u64 = const() {"value":131277527153010}
  v1034:u64 = const() {"value":0}
  v1035:u64 = call(v1006,v1009,v1031,v1032,v1033,v1034) {"function":"f52"}
  v1036:bool = compare.ne(v1035,v1034)
  branch v1036 b113(v1005,v1006,v1007,v1008) b114(v1005,v1006,v1007,v1008,v1009)
block b111(v1014:readbuf,v1015:mutbuf,v1016:mutbuf)
  v1024:u64 = const() {"value":0}
  v1025:u64 = const() {"value":4294967280}
  v1026:u64 = call(v1016,v1024,v1025) {"function":"f73"}
  ret(v1024)
block b112(v1019:readbuf,v1020:mutbuf,v1021:mutbuf,v1022:u64)
  v1027:u64 = const() {"value":72057594037927946}
  v1028:u64 = const() {"value":2533279085363213}
  v1029:u64 = const() {"value":1}
  v1030:u64 = call(v1019,v1020,v1021,v1022,v1027,v1028,v1029) {"function":"f91"}
  ret(v1030)
block b113(v1037:readbuf,v1038:mutbuf,v1039:mutbuf,v1040:u64)
  v1047:u64 = const() {"value":24}
  v1048:u64 = call(v1039,v1047) {"function":"f72"}
  v1049:u64 = const() {"value":1}
  v1050:bool = compare.lt(v1048,v1049)
  branch v1050 b115(v1037,v1038,v1039) b116(v1037,v1038,v1039,v1040)
block b114(v1042:readbuf,v1043:mutbuf,v1044:mutbuf,v1045:u64,v1046:u64)
  v1068:u64 = const() {"value":10}
  v1069:u64 = const() {"value":7795293784860161378}
  v1070:u64 = const() {"value":28261}
  v1071:u64 = const() {"value":0}
  v1072:u64 = call(v1043,v1046,v1068,v1069,v1070,v1071) {"function":"f52"}
  v1073:bool = compare.ne(v1072,v1071)
  branch v1073 b117(v1042,v1043,v1044,v1045) b118(v1042,v1043,v1044,v1045,v1046)
block b115(v1051:readbuf,v1052:mutbuf,v1053:mutbuf)
  v1061:u64 = const() {"value":0}
  v1062:u64 = const() {"value":4294967280}
  v1063:u64 = call(v1053,v1061,v1062) {"function":"f73"}
  ret(v1061)
block b116(v1056:readbuf,v1057:mutbuf,v1058:mutbuf,v1059:u64)
  v1064:u64 = const() {"value":72057594037927946}
  v1065:u64 = const() {"value":281483566648077}
  v1066:u64 = const() {"value":1}
  v1067:u64 = call(v1056,v1057,v1058,v1059,v1064,v1065,v1066) {"function":"f91"}
  ret(v1067)
block b117(v1074:readbuf,v1075:mutbuf,v1076:mutbuf,v1077:u64)
  v1084:u64 = const() {"value":24}
  v1085:u64 = call(v1076,v1084) {"function":"f72"}
  v1086:u64 = const() {"value":1}
  v1087:bool = compare.lt(v1085,v1086)
  branch v1087 b119(v1074,v1075,v1076) b120(v1074,v1075,v1076,v1077)
block b118(v1079:readbuf,v1080:mutbuf,v1081:mutbuf,v1082:u64,v1083:u64)
  v1105:u64 = const() {"value":11}
  v1106:u64 = const() {"value":7882757774531192931}
  v1107:u64 = const() {"value":7959664}
  v1108:u64 = const() {"value":0}
  v1109:u64 = call(v1080,v1083,v1105,v1106,v1107,v1108) {"function":"f52"}
  v1110:bool = compare.ne(v1109,v1108)
  branch v1110 b121(v1079,v1080,v1081,v1082) b122(v1079,v1080,v1081,v1082,v1083)
block b119(v1088:readbuf,v1089:mutbuf,v1090:mutbuf)
  v1098:u64 = const() {"value":0}
  v1099:u64 = const() {"value":4294967280}
  v1100:u64 = call(v1090,v1098,v1099) {"function":"f73"}
  ret(v1098)
block b120(v1093:readbuf,v1094:mutbuf,v1095:mutbuf,v1096:u64)
  v1101:u64 = const() {"value":72057594037927957}
  v1102:u64 = const() {"value":4294967306}
  v1103:u64 = const() {"value":0}
  v1104:u64 = call(v1093,v1094,v1095,v1096,v1101,v1102,v1103) {"function":"f91"}
  ret(v1104)
block b121(v1111:readbuf,v1112:mutbuf,v1113:mutbuf,v1114:u64)
  v1121:u64 = const() {"value":24}
  v1122:u64 = call(v1113,v1121) {"function":"f72"}
  v1123:u64 = const() {"value":7}
  v1124:bool = compare.lt(v1122,v1123)
  branch v1124 b123(v1111,v1112,v1113) b124(v1111,v1112,v1113,v1114)
block b122(v1116:readbuf,v1117:mutbuf,v1118:mutbuf,v1119:u64,v1120:u64)
  v1142:u64 = const() {"value":14}
  v1143:u64 = const() {"value":8247267869371492451}
  v1144:u64 = const() {"value":114845100826489}
  v1145:u64 = const() {"value":0}
  v1146:u64 = call(v1117,v1120,v1142,v1143,v1144,v1145) {"function":"f52"}
  v1147:bool = compare.ne(v1146,v1145)
  branch v1147 b125(v1116,v1117,v1118,v1119) b126(v1116,v1117,v1118,v1119,v1120)
block b123(v1125:readbuf,v1126:mutbuf,v1127:mutbuf)
  v1135:u64 = const() {"value":0}
  v1136:u64 = const() {"value":4294967280}
  v1137:u64 = call(v1127,v1135,v1136) {"function":"f73"}
  ret(v1135)
block b124(v1130:readbuf,v1131:mutbuf,v1132:mutbuf,v1133:u64)
  v1138:u64 = const() {"value":0}
  v1139:u64 = const() {"value":4294967310}
  v1140:u64 = const() {"value":2}
  v1141:u64 = call(v1130,v1131,v1132,v1133,v1138,v1139,v1140) {"function":"f91"}
  ret(v1141)
block b125(v1148:readbuf,v1149:mutbuf,v1150:mutbuf,v1151:u64)
  v1158:u64 = const() {"value":24}
  v1159:u64 = call(v1150,v1158) {"function":"f72"}
  v1160:u64 = const() {"value":7}
  v1161:bool = compare.lt(v1159,v1160)
  branch v1161 b127(v1148,v1149,v1150) b128(v1148,v1149,v1150,v1151)
block b126(v1153:readbuf,v1154:mutbuf,v1155:mutbuf,v1156:u64,v1157:u64)
  v1179:u64 = const() {"value":9}
  v1180:u64 = const() {"value":8029969187350866019}
  v1181:u64 = const() {"value":112}
  v1182:u64 = const() {"value":0}
  v1183:u64 = call(v1154,v1157,v1179,v1180,v1181,v1182) {"function":"f52"}
  v1184:bool = compare.ne(v1183,v1182)
  branch v1184 b129(v1153,v1154,v1155,v1156) b130(v1153,v1154,v1155,v1156,v1157)
block b127(v1162:readbuf,v1163:mutbuf,v1164:mutbuf)
  v1172:u64 = const() {"value":0}
  v1173:u64 = const() {"value":4294967280}
  v1174:u64 = call(v1164,v1172,v1173) {"function":"f73"}
  ret(v1172)
block b128(v1167:readbuf,v1168:mutbuf,v1169:mutbuf,v1170:u64)
  v1175:u64 = const() {"value":144115188075859214}
  v1176:u64 = const() {"value":281487862336782}
  v1177:u64 = const() {"value":285278211}
  v1178:u64 = call(v1167,v1168,v1169,v1170,v1175,v1176,v1177) {"function":"f91"}
  ret(v1178)
block b129(v1185:readbuf,v1186:mutbuf,v1187:mutbuf,v1188:u64)
  v1195:u64 = const() {"value":24}
  v1196:u64 = call(v1187,v1195) {"function":"f72"}
  v1197:u64 = const() {"value":7}
  v1198:bool = compare.lt(v1196,v1197)
  branch v1198 b131(v1185,v1186,v1187) b132(v1185,v1186,v1187,v1188)
block b130(v1190:readbuf,v1191:mutbuf,v1192:mutbuf,v1193:u64,v1194:u64)
  v1216:u64 = const() {"value":14}
  v1217:u64 = const() {"value":8316229238665603171}
  v1218:u64 = const() {"value":133541009384799}
  v1219:u64 = const() {"value":0}
  v1220:u64 = call(v1191,v1194,v1216,v1217,v1218,v1219) {"function":"f52"}
  v1221:bool = compare.ne(v1220,v1219)
  branch v1221 b133(v1190,v1191,v1192,v1193) b134(v1190,v1191,v1192,v1193,v1194)
block b131(v1199:readbuf,v1200:mutbuf,v1201:mutbuf)
  v1209:u64 = const() {"value":0}
  v1210:u64 = const() {"value":4294967280}
  v1211:u64 = call(v1201,v1209,v1210) {"function":"f73"}
  ret(v1209)
block b132(v1204:readbuf,v1205:mutbuf,v1206:mutbuf,v1207:u64)
  v1212:u64 = const() {"value":72057594037927950}
  v1213:u64 = const() {"value":281487862336782}
  v1214:u64 = const() {"value":65539}
  v1215:u64 = call(v1204,v1205,v1206,v1207,v1212,v1213,v1214) {"function":"f91"}
  ret(v1215)
block b133(v1222:readbuf,v1223:mutbuf,v1224:mutbuf,v1225:u64)
  v1232:u64 = const() {"value":24}
  v1233:u64 = call(v1224,v1232) {"function":"f72"}
  v1234:u64 = const() {"value":7}
  v1235:bool = compare.lt(v1233,v1234)
  branch v1235 b135(v1222,v1223,v1224) b136(v1222,v1223,v1224,v1225)
block b134(v1227:readbuf,v1228:mutbuf,v1229:mutbuf,v1230:u64,v1231:u64)
  v1253:u64 = const() {"value":15}
  v1254:u64 = const() {"value":7307141447157901411}
  v1255:u64 = const() {"value":28254586009511009}
  v1256:u64 = const() {"value":0}
  v1257:u64 = call(v1228,v1231,v1253,v1254,v1255,v1256) {"function":"f52"}
  v1258:bool = compare.ne(v1257,v1256)
  branch v1258 b137(v1227,v1228,v1229,v1230) b138(v1227,v1228,v1229,v1230,v1231)
block b135(v1236:readbuf,v1237:mutbuf,v1238:mutbuf)
  v1246:u64 = const() {"value":0}
  v1247:u64 = const() {"value":4294967280}
  v1248:u64 = call(v1238,v1246,v1247) {"function":"f73"}
  ret(v1246)
block b136(v1241:readbuf,v1242:mutbuf,v1243:mutbuf,v1244:u64)
  v1249:u64 = const() {"value":72057594037927950}
  v1250:u64 = const() {"value":4294967307}
  v1251:u64 = const() {"value":0}
  v1252:u64 = call(v1241,v1242,v1243,v1244,v1249,v1250,v1251) {"function":"f91"}
  ret(v1252)
block b137(v1259:readbuf,v1260:mutbuf,v1261:mutbuf,v1262:u64)
  v1269:u64 = const() {"value":24}
  v1270:u64 = call(v1261,v1269) {"function":"f72"}
  v1271:u64 = const() {"value":7}
  v1272:bool = compare.lt(v1270,v1271)
  branch v1272 b139(v1259,v1260,v1261) b140(v1259,v1260,v1261,v1262)
block b138(v1264:readbuf,v1265:mutbuf,v1266:mutbuf,v1267:u64,v1268:u64)
  v1290:u64 = const() {"value":14}
  v1291:u64 = const() {"value":7307141447157901411}
  v1292:u64 = const() {"value":128047694963809}
  v1293:u64 = const() {"value":0}
  v1294:u64 = call(v1265,v1268,v1290,v1291,v1292,v1293) {"function":"f52"}
  v1295:bool = compare.ne(v1294,v1293)
  branch v1295 b141(v1264,v1265,v1266,v1267) b142(v1264,v1265,v1266,v1267,v1268)
block b139(v1273:readbuf,v1274:mutbuf,v1275:mutbuf)
  v1283:u64 = const() {"value":0}
  v1284:u64 = const() {"value":4294967280}
  v1285:u64 = call(v1275,v1283,v1284) {"function":"f73"}
  ret(v1283)
block b140(v1278:readbuf,v1279:mutbuf,v1280:mutbuf,v1281:u64)
  v1286:u64 = const() {"value":72057594037927950}
  v1287:u64 = const() {"value":2814754062073871}
  v1288:u64 = const() {"value":4}
  v1289:u64 = call(v1278,v1279,v1280,v1281,v1286,v1287,v1288) {"function":"f91"}
  ret(v1289)
block b141(v1296:readbuf,v1297:mutbuf,v1298:mutbuf,v1299:u64)
  v1306:u64 = const() {"value":24}
  v1307:u64 = call(v1298,v1306) {"function":"f72"}
  v1308:u64 = const() {"value":7}
  v1309:bool = compare.lt(v1307,v1308)
  branch v1309 b143(v1296,v1297,v1298) b144(v1296,v1297,v1298,v1299)
block b142(v1301:readbuf,v1302:mutbuf,v1303:mutbuf,v1304:u64,v1305:u64)
  v1327:u64 = const() {"value":11}
  v1328:u64 = const() {"value":8227644889797652322}
  v1329:u64 = const() {"value":6578533}
  v1330:u64 = const() {"value":0}
  v1331:u64 = call(v1302,v1305,v1327,v1328,v1329,v1330) {"function":"f52"}
  v1332:bool = compare.ne(v1331,v1330)
  branch v1332 b145(v1301,v1302,v1303,v1304) b146(v1301,v1302,v1303,v1304,v1305)
block b143(v1310:readbuf,v1311:mutbuf,v1312:mutbuf)
  v1320:u64 = const() {"value":0}
  v1321:u64 = const() {"value":4294967280}
  v1322:u64 = call(v1312,v1320,v1321) {"function":"f73"}
  ret(v1320)
block b144(v1315:readbuf,v1316:mutbuf,v1317:mutbuf,v1318:u64)
  v1323:u64 = const() {"value":72057594037927950}
  v1324:u64 = const() {"value":2814754062073872}
  v1325:u64 = const() {"value":260}
  v1326:u64 = call(v1315,v1316,v1317,v1318,v1323,v1324,v1325) {"function":"f91"}
  ret(v1326)
block b145(v1333:readbuf,v1334:mutbuf,v1335:mutbuf,v1336:u64)
  v1343:u64 = const() {"value":24}
  v1344:u64 = call(v1335,v1343) {"function":"f72"}
  v1345:u64 = const() {"value":1}
  v1346:bool = compare.lt(v1344,v1345)
  branch v1346 b147(v1333,v1334,v1335) b148(v1333,v1334,v1335,v1336)
block b146(v1338:readbuf,v1339:mutbuf,v1340:mutbuf,v1341:u64,v1342:u64)
  v1364:u64 = const() {"value":10}
  v1365:u64 = const() {"value":7867356919608012642}
  v1366:u64 = const() {"value":29813}
  v1367:u64 = const() {"value":0}
  v1368:u64 = call(v1339,v1342,v1364,v1365,v1366,v1367) {"function":"f52"}
  v1369:bool = compare.ne(v1368,v1367)
  branch v1369 b149(v1338,v1339,v1340,v1341) b150(v1338,v1339,v1340,v1341,v1342)
block b147(v1347:readbuf,v1348:mutbuf,v1349:mutbuf)
  v1357:u64 = const() {"value":0}
  v1358:u64 = const() {"value":4294967280}
  v1359:u64 = call(v1349,v1357,v1358) {"function":"f73"}
  ret(v1357)
block b148(v1352:readbuf,v1353:mutbuf,v1354:mutbuf,v1355:u64)
  v1360:u64 = const() {"value":72339069014638613}
  v1361:u64 = const() {"value":4294967311}
  v1362:u64 = const() {"value":5}
  v1363:u64 = call(v1352,v1353,v1354,v1355,v1360,v1361,v1362) {"function":"f91"}
  ret(v1363)
block b149(v1370:readbuf,v1371:mutbuf,v1372:mutbuf,v1373:u64)
  v1380:u64 = const() {"value":24}
  v1381:u64 = call(v1372,v1380) {"function":"f72"}
  v1382:u64 = const() {"value":1}
  v1383:bool = compare.lt(v1381,v1382)
  branch v1383 b151(v1370,v1371,v1372) b152(v1370,v1371,v1372,v1373)
block b150(v1375:readbuf,v1376:mutbuf,v1377:mutbuf,v1378:u64,v1379:u64)
  v1401:u64 = const() {"value":8}
  v1402:u64 = const() {"value":7236832901325746028}
  v1403:u64 = const() {"value":0}
  v1404:u64 = call(v1376,v1379,v1401,v1402,v1403,v1403) {"function":"f52"}
  v1405:bool = compare.ne(v1404,v1403)
  branch v1405 b153(v1375,v1376,v1377,v1378) b154(v1375,v1376,v1377,v1378,v1379)
block b151(v1384:readbuf,v1385:mutbuf,v1386:mutbuf)
  v1394:u64 = const() {"value":0}
  v1395:u64 = const() {"value":4294967280}
  v1396:u64 = call(v1386,v1394,v1395) {"function":"f73"}
  ret(v1394)
block b152(v1389:readbuf,v1390:mutbuf,v1391:mutbuf,v1392:u64)
  v1397:u64 = const() {"value":72339069014638615}
  v1398:u64 = const() {"value":4294967312}
  v1399:u64 = const() {"value":261}
  v1400:u64 = call(v1389,v1390,v1391,v1392,v1397,v1398,v1399) {"function":"f91"}
  ret(v1400)
block b153(v1406:readbuf,v1407:mutbuf,v1408:mutbuf,v1409:u64)
  v1416:u64 = const() {"value":24}
  v1417:u64 = call(v1408,v1416) {"function":"f72"}
  v1418:u64 = const() {"value":1}
  v1419:bool = compare.lt(v1417,v1418)
  branch v1419 b155(v1406,v1407,v1408) b156(v1406,v1407,v1408,v1409)
block b154(v1411:readbuf,v1412:mutbuf,v1413:mutbuf,v1414:u64,v1415:u64)
  v1437:u64 = const() {"value":10}
  v1438:u64 = const() {"value":8029124779534350191}
  v1439:u64 = const() {"value":25974}
  v1440:u64 = const() {"value":0}
  v1441:u64 = call(v1412,v1415,v1437,v1438,v1439,v1440) {"function":"f52"}
  v1442:bool = compare.ne(v1441,v1440)
  branch v1442 b157(v1411,v1412,v1413,v1414) b158(v1411,v1412,v1413,v1414,v1415)
block b155(v1420:readbuf,v1421:mutbuf,v1422:mutbuf)
  v1430:u64 = const() {"value":0}
  v1431:u64 = const() {"value":4294967280}
  v1432:u64 = call(v1422,v1430,v1431) {"function":"f73"}
  ret(v1430)
block b156(v1425:readbuf,v1426:mutbuf,v1427:mutbuf,v1428:u64)
  v1433:u64 = const() {"value":72057594037927958}
  v1434:u64 = const() {"value":0}
  v1435:u64 = const() {"value":131078}
  v1436:u64 = call(v1425,v1426,v1427,v1428,v1433,v1434,v1435) {"function":"f91"}
  ret(v1436)
block b157(v1443:readbuf,v1444:mutbuf,v1445:mutbuf,v1446:u64)
  v1453:u64 = const() {"value":24}
  v1454:u64 = call(v1445,v1453) {"function":"f72"}
  v1455:u64 = const() {"value":1}
  v1456:bool = compare.lt(v1454,v1455)
  branch v1456 b159(v1443,v1444,v1445) b160(v1443,v1444,v1445,v1446)
block b158(v1448:readbuf,v1449:mutbuf,v1450:mutbuf,v1451:u64,v1452:u64)
  v1474:u64 = const() {"value":10}
  v1475:u64 = const() {"value":8242764286857738095}
  v1476:u64 = const() {"value":28783}
  v1477:u64 = const() {"value":0}
  v1478:u64 = call(v1449,v1452,v1474,v1475,v1476,v1477) {"function":"f52"}
  v1479:bool = compare.ne(v1478,v1477)
  branch v1479 b161(v1448,v1449,v1450,v1451) b162(v1448,v1449,v1450,v1451,v1452)
block b159(v1457:readbuf,v1458:mutbuf,v1459:mutbuf)
  v1467:u64 = const() {"value":0}
  v1468:u64 = const() {"value":4294967280}
  v1469:u64 = call(v1459,v1467,v1468) {"function":"f73"}
  ret(v1467)
block b160(v1462:readbuf,v1463:mutbuf,v1464:mutbuf,v1465:u64)
  v1470:u64 = const() {"value":72057594037927956}
  v1471:u64 = const() {"value":4294967328}
  v1472:u64 = const() {"value":65544}
  v1473:u64 = call(v1462,v1463,v1464,v1465,v1470,v1471,v1472) {"function":"f91"}
  ret(v1473)
block b161(v1480:readbuf,v1481:mutbuf,v1482:mutbuf,v1483:u64)
  v1490:u64 = const() {"value":24}
  v1491:u64 = call(v1482,v1490) {"function":"f72"}
  v1492:u64 = const() {"value":1}
  v1493:bool = compare.lt(v1491,v1492)
  branch v1493 b163(v1480,v1481,v1482) b164(v1480,v1481,v1482,v1483)
block b162(v1485:readbuf,v1486:mutbuf,v1487:mutbuf,v1488:u64,v1489:u64)
  v1511:u64 = const() {"value":11}
  v1512:u64 = const() {"value":7795293784860161378}
  v1513:u64 = const() {"value":6578543}
  v1514:u64 = const() {"value":0}
  v1515:u64 = call(v1486,v1489,v1511,v1512,v1513,v1514) {"function":"f52"}
  v1516:bool = compare.ne(v1515,v1514)
  branch v1516 b165(v1485,v1486,v1487,v1488) b166(v1485,v1486,v1487,v1488,v1489)
block b163(v1494:readbuf,v1495:mutbuf,v1496:mutbuf)
  v1504:u64 = const() {"value":0}
  v1505:u64 = const() {"value":4294967280}
  v1506:u64 = call(v1496,v1504,v1505) {"function":"f73"}
  ret(v1504)
block b164(v1499:readbuf,v1500:mutbuf,v1501:mutbuf,v1502:u64)
  v1507:u64 = const() {"value":72057594037927956}
  v1508:u64 = const() {"value":281474976710656}
  v1509:u64 = const() {"value":65543}
  v1510:u64 = call(v1499,v1500,v1501,v1502,v1507,v1508,v1509) {"function":"f91"}
  ret(v1510)
block b165(v1517:readbuf,v1518:mutbuf,v1519:mutbuf,v1520:u64)
  v1527:u64 = const() {"value":24}
  v1528:u64 = call(v1519,v1527) {"function":"f72"}
  v1529:u64 = const() {"value":1}
  v1530:bool = compare.lt(v1528,v1529)
  branch v1530 b167(v1517,v1518,v1519) b168(v1517,v1518,v1519,v1520)
block b166(v1522:readbuf,v1523:mutbuf,v1524:mutbuf,v1525:u64,v1526:u64)
  v1548:u64 = const() {"value":12}
  v1549:u64 = const() {"value":8299696943125656930}
  v1550:u64 = const() {"value":1701998452}
  v1551:u64 = const() {"value":0}
  v1552:u64 = call(v1523,v1526,v1548,v1549,v1550,v1551) {"function":"f52"}
  v1553:bool = compare.ne(v1552,v1551)
  branch v1553 b169(v1522,v1523,v1524,v1525) b170(v1522,v1523,v1524,v1525,v1526)
block b167(v1531:readbuf,v1532:mutbuf,v1533:mutbuf)
  v1541:u64 = const() {"value":0}
  v1542:u64 = const() {"value":4294967280}
  v1543:u64 = call(v1533,v1541,v1542) {"function":"f73"}
  ret(v1541)
block b168(v1536:readbuf,v1537:mutbuf,v1538:mutbuf,v1539:u64)
  v1544:u64 = const() {"value":144115188075858454}
  v1545:u64 = const() {"value":2814754062073861}
  v1546:u64 = const() {"value":196608}
  v1547:u64 = call(v1536,v1537,v1538,v1539,v1544,v1545,v1546) {"function":"f91"}
  ret(v1547)
block b169(v1554:readbuf,v1555:mutbuf,v1556:mutbuf,v1557:u64)
  v1564:u64 = const() {"value":24}
  v1565:u64 = call(v1556,v1564) {"function":"f72"}
  v1566:u64 = const() {"value":1}
  v1567:bool = compare.lt(v1565,v1566)
  branch v1567 b171(v1554,v1555,v1556) b172(v1554,v1555,v1556,v1557)
block b170(v1559:readbuf,v1560:mutbuf,v1561:mutbuf,v1562:u64,v1563:u64)
  v1585:u64 = const() {"value":11}
  v1586:u64 = const() {"value":7362948220632593762}
  v1587:u64 = const() {"value":7105641}
  v1588:u64 = const() {"value":0}
  v1589:u64 = call(v1560,v1563,v1585,v1586,v1587,v1588) {"function":"f52"}
  v1590:bool = compare.ne(v1589,v1588)
  branch v1590 b173(v1559,v1560,v1561,v1562) b174(v1559,v1560,v1561,v1562,v1563)
block b171(v1568:readbuf,v1569:mutbuf,v1570:mutbuf)
  v1578:u64 = const() {"value":0}
  v1579:u64 = const() {"value":4294967280}
  v1580:u64 = call(v1570,v1578,v1579) {"function":"f73"}
  ret(v1578)
block b172(v1573:readbuf,v1574:mutbuf,v1575:mutbuf,v1576:u64)
  v1581:u64 = const() {"value":216172782114114064}
  v1582:u64 = const() {"value":3377699720527872}
  v1583:u64 = const() {"value":262144}
  v1584:u64 = call(v1573,v1574,v1575,v1576,v1581,v1582,v1583) {"function":"f91"}
  ret(v1584)
block b173(v1591:readbuf,v1592:mutbuf,v1593:mutbuf,v1594:u64)
  v1601:u64 = const() {"value":24}
  v1602:u64 = call(v1593,v1601) {"function":"f72"}
  v1603:u64 = const() {"value":2}
  v1604:bool = compare.lt(v1602,v1603)
  branch v1604 b175(v1591,v1592,v1593) b176(v1591,v1592,v1593,v1594)
block b174(v1596:readbuf,v1597:mutbuf,v1598:mutbuf,v1599:u64,v1600:u64)
  v1622:u64 = const() {"value":11}
  v1623:u64 = const() {"value":7146775438518809954}
  v1624:u64 = const() {"value":7958639}
  v1625:u64 = const() {"value":0}
  v1626:u64 = call(v1597,v1600,v1622,v1623,v1624,v1625) {"function":"f52"}
  v1627:bool = compare.ne(v1626,v1625)
  branch v1627 b177(v1596,v1597,v1598,v1599) b178(v1596,v1597,v1598,v1599,v1600)
block b175(v1605:readbuf,v1606:mutbuf,v1607:mutbuf)
  v1615:u64 = const() {"value":0}
  v1616:u64 = const() {"value":4294967280}
  v1617:u64 = call(v1607,v1615,v1616) {"function":"f73"}
  ret(v1615)
block b176(v1610:readbuf,v1611:mutbuf,v1612:mutbuf,v1613:u64)
  v1618:u64 = const() {"value":144115188075857168}
  v1619:u64 = const() {"value":1125899906842624}
  v1620:u64 = const() {"value":262144}
  v1621:u64 = call(v1610,v1611,v1612,v1613,v1618,v1619,v1620) {"function":"f91"}
  ret(v1621)
block b177(v1628:readbuf,v1629:mutbuf,v1630:mutbuf,v1631:u64)
  v1638:u64 = const() {"value":24}
  v1639:u64 = call(v1630,v1638) {"function":"f72"}
  v1640:u64 = const() {"value":2}
  v1641:bool = compare.lt(v1639,v1640)
  branch v1641 b179(v1628,v1629,v1630) b180(v1628,v1629,v1630,v1631)
block b178(v1633:readbuf,v1634:mutbuf,v1635:mutbuf,v1636:u64,v1637:u64)
  v1659:u64 = const() {"value":18}
  v1660:u64 = const() {"value":7867351378898089314}
  v1661:u64 = const() {"value":7526756838665451119}
  v1662:u64 = const() {"value":28265}
  v1663:u64 = call(v1634,v1637,v1659,v1660,v1661,v1662) {"function":"f52"}
  v1664:u64 = const() {"value":0}
  v1665:bool = compare.ne(v1663,v1664)
  branch v1665 b181(v1633,v1634,v1635,v1636) b182(v1633,v1634,v1635,v1636,v1637)
block b179(v1642:readbuf,v1643:mutbuf,v1644:mutbuf)
  v1652:u64 = const() {"value":0}
  v1653:u64 = const() {"value":4294967280}
  v1654:u64 = call(v1644,v1652,v1653) {"function":"f73"}
  ret(v1652)
block b180(v1647:readbuf,v1648:mutbuf,v1649:mutbuf,v1650:u64)
  v1655:u64 = const() {"value":216172782114443024}
  v1656:u64 = const() {"value":3940649673949184}
  v1657:u64 = const() {"value":296671772672}
  v1658:u64 = call(v1647,v1648,v1649,v1650,v1655,v1656,v1657) {"function":"f91"}
  ret(v1658)
block b181(v1666:readbuf,v1667:mutbuf,v1668:mutbuf,v1669:u64)
  v1676:u64 = const() {"value":24}
  v1677:u64 = call(v1668,v1676) {"function":"f72"}
  v1678:u64 = const() {"value":3}
  v1679:bool = compare.lt(v1677,v1678)
  branch v1679 b183(v1666,v1667,v1668) b184(v1666,v1667,v1668,v1669)
block b182(v1671:readbuf,v1672:mutbuf,v1673:mutbuf,v1674:u64,v1675:u64)
  v1697:u64 = const() {"value":11}
  v1698:u64 = const() {"value":8299696943125656930}
  v1699:u64 = const() {"value":7364983}
  v1700:u64 = const() {"value":0}
  v1701:u64 = call(v1672,v1675,v1697,v1698,v1699,v1700) {"function":"f52"}
  v1702:bool = compare.ne(v1701,v1700)
  branch v1702 b185(v1671,v1672,v1673,v1674) b186(v1671,v1672,v1673,v1674,v1675)
block b183(v1680:readbuf,v1681:mutbuf,v1682:mutbuf)
  v1690:u64 = const() {"value":0}
  v1691:u64 = const() {"value":4294967280}
  v1692:u64 = call(v1682,v1690,v1691) {"function":"f73"}
  ret(v1690)
block b184(v1685:readbuf,v1686:mutbuf,v1687:mutbuf,v1688:u64)
  v1693:u64 = const() {"value":288230376320141840}
  v1694:u64 = const() {"value":3940649673949184}
  v1695:u64 = const() {"value":262144}
  v1696:u64 = call(v1685,v1686,v1687,v1688,v1693,v1694,v1695) {"function":"f91"}
  ret(v1696)
block b185(v1703:readbuf,v1704:mutbuf,v1705:mutbuf,v1706:u64)
  v1713:u64 = const() {"value":24}
  v1714:u64 = call(v1705,v1713) {"function":"f72"}
  v1715:u64 = const() {"value":4}
  v1716:bool = compare.lt(v1714,v1715)
  branch v1716 b187(v1703,v1704,v1705) b188(v1703,v1704,v1705,v1706)
block b186(v1708:readbuf,v1709:mutbuf,v1710:mutbuf,v1711:u64,v1712:u64)
  v1734:u64 = const() {"value":17}
  v1735:u64 = const() {"value":7146775438518809954}
  v1736:u64 = const() {"value":7453001577200709743}
  v1737:u64 = const() {"value":101}
  v1738:u64 = call(v1709,v1712,v1734,v1735,v1736,v1737) {"function":"f52"}
  v1739:u64 = const() {"value":0}
  v1740:bool = compare.ne(v1738,v1739)
  branch v1740 b189(v1708,v1709,v1710,v1711) b190(v1708,v1709,v1710,v1711,v1712)
block b187(v1717:readbuf,v1718:mutbuf,v1719:mutbuf)
  v1727:u64 = const() {"value":0}
  v1728:u64 = const() {"value":4294967280}
  v1729:u64 = call(v1719,v1727,v1728) {"function":"f73"}
  ret(v1727)
block b188(v1722:readbuf,v1723:mutbuf,v1724:mutbuf,v1725:u64)
  v1730:u64 = const() {"value":216172782114441744}
  v1731:u64 = const() {"value":3940649673949184}
  v1732:u64 = const() {"value":262144}
  v1733:u64 = call(v1722,v1723,v1724,v1725,v1730,v1731,v1732) {"function":"f91"}
  ret(v1733)
block b189(v1741:readbuf,v1742:mutbuf,v1743:mutbuf,v1744:u64)
  v1751:u64 = const() {"value":24}
  v1752:u64 = call(v1743,v1751) {"function":"f72"}
  v1753:u64 = const() {"value":5}
  v1754:bool = compare.lt(v1752,v1753)
  branch v1754 b191(v1741,v1742,v1743) b192(v1741,v1742,v1743,v1744)
block b190(v1746:readbuf,v1747:mutbuf,v1748:mutbuf,v1749:u64,v1750:u64)
  v1772:u64 = const() {"value":17}
  v1773:u64 = const() {"value":7362948220632593762}
  v1774:u64 = const() {"value":7453001577199856745}
  v1775:u64 = const() {"value":101}
  v1776:u64 = call(v1747,v1750,v1772,v1773,v1774,v1775) {"function":"f52"}
  v1777:u64 = const() {"value":0}
  v1778:bool = compare.ne(v1776,v1777)
  branch v1778 b193(v1746,v1747,v1748,v1749) b194(v1746,v1747,v1748,v1749,v1750)
block b191(v1755:readbuf,v1756:mutbuf,v1757:mutbuf)
  v1765:u64 = const() {"value":0}
  v1766:u64 = const() {"value":4294967280}
  v1767:u64 = call(v1757,v1765,v1766) {"function":"f73"}
  ret(v1765)
block b192(v1760:readbuf,v1761:mutbuf,v1762:mutbuf,v1763:u64)
  v1768:u64 = const() {"value":360288013307744016}
  v1769:u64 = const() {"value":3940649673949184}
  v1770:u64 = const() {"value":296671772672}
  v1771:u64 = call(v1760,v1761,v1762,v1763,v1768,v1769,v1770) {"function":"f91"}
  ret(v1771)
block b193(v1779:readbuf,v1780:mutbuf,v1781:mutbuf,v1782:u64)
  v1789:u64 = const() {"value":24}
  v1790:u64 = call(v1781,v1789) {"function":"f72"}
  v1791:u64 = const() {"value":6}
  v1792:bool = compare.lt(v1790,v1791)
  branch v1792 b195(v1779,v1780,v1781) b196(v1779,v1780,v1781,v1782)
block b194(v1784:readbuf,v1785:mutbuf,v1786:mutbuf,v1787:u64,v1788:u64)
  v1810:u64 = const() {"value":4}
  v1811:u64 = const() {"value":1819042147}
  v1812:u64 = const() {"value":0}
  v1813:u64 = call(v1785,v1788,v1810,v1811,v1812,v1812) {"function":"f52"}
  v1814:bool = compare.ne(v1813,v1812)
  branch v1814 b197(v1784,v1785,v1786,v1787) b198(v1784,v1785,v1786,v1787,v1788)
block b195(v1793:readbuf,v1794:mutbuf,v1795:mutbuf)
  v1803:u64 = const() {"value":0}
  v1804:u64 = const() {"value":4294967280}
  v1805:u64 = call(v1795,v1803,v1804) {"function":"f73"}
  ret(v1803)
block b196(v1798:readbuf,v1799:mutbuf,v1800:mutbuf,v1801:u64)
  v1806:u64 = const() {"value":288230376236255760}
  v1807:u64 = const() {"value":3377699720527872}
  v1808:u64 = const() {"value":262144}
  v1809:u64 = call(v1798,v1799,v1800,v1801,v1806,v1807,v1808) {"function":"f91"}
  ret(v1809)
block b197(v1815:readbuf,v1816:mutbuf,v1817:mutbuf,v1818:u64)
  v1825:u64 = const() {"value":24}
  v1826:u64 = call(v1817,v1825) {"function":"f72"}
  v1827:u64 = const() {"value":1}
  v1828:bool = compare.lt(v1826,v1827)
  branch v1828 b199(v1815,v1816,v1817) b200(v1815,v1816,v1817,v1818)
block b198(v1820:readbuf,v1821:mutbuf,v1822:mutbuf,v1823:u64,v1824:u64)
  v1846:u64 = const() {"value":18}
  v1847:u64 = const() {"value":7795293784860161378}
  v1848:u64 = const() {"value":3329345901451043183}
  v1849:u64 = const() {"value":25964}
  v1850:u64 = call(v1821,v1824,v1846,v1847,v1848,v1849) {"function":"f52"}
  v1851:u64 = const() {"value":0}
  v1852:bool = compare.ne(v1850,v1851)
  branch v1852 b201(v1820,v1821,v1822,v1823) b202(v1820,v1821,v1822,v1823,v1824)
block b199(v1829:readbuf,v1830:mutbuf,v1831:mutbuf)
  v1839:u64 = const() {"value":0}
  v1840:u64 = const() {"value":4294967280}
  v1841:u64 = call(v1831,v1839,v1840) {"function":"f73"}
  ret(v1839)
block b200(v1834:readbuf,v1835:mutbuf,v1836:mutbuf,v1837:u64)
  v1842:u64 = const() {"value":18374686479671623680}
  v1843:u64 = const() {"value":4393751543808}
  v1844:u64 = const() {"value":9}
  v1845:u64 = call(v1834,v1835,v1836,v1837,v1842,v1843,v1844) {"function":"f91"}
  ret(v1845)
block b201(v1853:readbuf,v1854:mutbuf,v1855:mutbuf,v1856:u64)
  v1863:u64 = const() {"value":24}
  v1864:u64 = call(v1855,v1863) {"function":"f72"}
  v1865:u64 = const() {"value":9}
  v1866:bool = compare.lt(v1864,v1865)
  branch v1866 b203(v1853,v1854,v1855) b204(v1853,v1854,v1855,v1856)
block b202(v1858:readbuf,v1859:mutbuf,v1860:mutbuf,v1861:u64,v1862:u64)
  v1884:u64 = const() {"value":18}
  v1885:u64 = const() {"value":7795293784860161378}
  v1886:u64 = const() {"value":3329345901451043183}
  v1887:u64 = const() {"value":25954}
  v1888:u64 = call(v1859,v1862,v1884,v1885,v1886,v1887) {"function":"f52"}
  v1889:u64 = const() {"value":0}
  v1890:bool = compare.ne(v1888,v1889)
  branch v1890 b205(v1858,v1859,v1860,v1861) b206(v1858,v1859,v1860,v1861,v1862)
block b203(v1867:readbuf,v1868:mutbuf,v1869:mutbuf)
  v1877:u64 = const() {"value":0}
  v1878:u64 = const() {"value":4294967280}
  v1879:u64 = call(v1869,v1877,v1878) {"function":"f73"}
  ret(v1877)
block b204(v1872:readbuf,v1873:mutbuf,v1874:mutbuf,v1875:u64)
  v1880:u64 = const() {"value":144115188075858454}
  v1881:u64 = const() {"value":2814754062073864}
  v1882:u64 = const() {"value":196608}
  v1883:u64 = call(v1872,v1873,v1874,v1875,v1880,v1881,v1882) {"function":"f91"}
  ret(v1883)
block b205(v1891:readbuf,v1892:mutbuf,v1893:mutbuf,v1894:u64)
  v1901:u64 = const() {"value":24}
  v1902:u64 = call(v1893,v1901) {"function":"f72"}
  v1903:u64 = const() {"value":9}
  v1904:bool = compare.lt(v1902,v1903)
  branch v1904 b207(v1891,v1892,v1893) b208(v1891,v1892,v1893,v1894)
block b206(v1896:readbuf,v1897:mutbuf,v1898:mutbuf,v1899:u64,v1900:u64)
  v1922:u64 = const() {"value":19}
  v1923:u64 = const() {"value":8299696943125656930}
  v1924:u64 = const() {"value":3762323380845571956}
  v1925:u64 = const() {"value":6646830}
  v1926:u64 = call(v1897,v1900,v1922,v1923,v1924,v1925) {"function":"f52"}
  v1927:u64 = const() {"value":0}
  v1928:bool = compare.ne(v1926,v1927)
  branch v1928 b209(v1896,v1897,v1898,v1899) b210(v1896,v1897,v1898,v1899,v1900)
block b207(v1905:readbuf,v1906:mutbuf,v1907:mutbuf)
  v1915:u64 = const() {"value":0}
  v1916:u64 = const() {"value":4294967280}
  v1917:u64 = call(v1907,v1915,v1916) {"function":"f73"}
  ret(v1915)
block b208(v1910:readbuf,v1911:mutbuf,v1912:mutbuf,v1913:u64)
  v1918:u64 = const() {"value":144115188075858454}
  v1919:u64 = const() {"value":2814754062073864}
  v1920:u64 = const() {"value":196608}
  v1921:u64 = call(v1910,v1911,v1912,v1913,v1918,v1919,v1920) {"function":"f91"}
  ret(v1921)
block b209(v1929:readbuf,v1930:mutbuf,v1931:mutbuf,v1932:u64)
  v1939:u64 = const() {"value":24}
  v1940:u64 = call(v1931,v1939) {"function":"f72"}
  v1941:u64 = const() {"value":9}
  v1942:bool = compare.lt(v1940,v1941)
  branch v1942 b211(v1929,v1930,v1931) b212(v1929,v1930,v1931,v1932)
block b210(v1934:readbuf,v1935:mutbuf,v1936:mutbuf,v1937:u64,v1938:u64)
  v1960:u64 = const() {"value":19}
  v1961:u64 = const() {"value":8299696943125656930}
  v1962:u64 = const() {"value":3762323380845571956}
  v1963:u64 = const() {"value":6644270}
  v1964:u64 = call(v1935,v1938,v1960,v1961,v1962,v1963) {"function":"f52"}
  v1965:u64 = const() {"value":0}
  v1966:bool = compare.ne(v1964,v1965)
  branch v1966 b213(v1934,v1935,v1936,v1937) b214(v1934,v1935,v1936)
block b211(v1943:readbuf,v1944:mutbuf,v1945:mutbuf)
  v1953:u64 = const() {"value":0}
  v1954:u64 = const() {"value":4294967280}
  v1955:u64 = call(v1945,v1953,v1954) {"function":"f73"}
  ret(v1953)
block b212(v1948:readbuf,v1949:mutbuf,v1950:mutbuf,v1951:u64)
  v1956:u64 = const() {"value":216172782114310672}
  v1957:u64 = const() {"value":3377699720527872}
  v1958:u64 = const() {"value":262144}
  v1959:u64 = call(v1948,v1949,v1950,v1951,v1956,v1957,v1958) {"function":"f91"}
  ret(v1959)
block b213(v1967:readbuf,v1968:mutbuf,v1969:mutbuf,v1970:u64)
  v1977:u64 = const() {"value":24}
  v1978:u64 = call(v1969,v1977) {"function":"f72"}
  v1979:u64 = const() {"value":9}
  v1980:bool = compare.lt(v1978,v1979)
  branch v1980 b215(v1967,v1968,v1969) b216(v1967,v1968,v1969,v1970)
block b214(v1972:readbuf,v1973:mutbuf,v1974:mutbuf)
  v1998:u64 = const() {"value":0}
  v1999:u64 = const() {"value":4294967280}
  v2000:u64 = call(v1974,v1998,v1999) {"function":"f73"}
  ret(v1998)
block b215(v1981:readbuf,v1982:mutbuf,v1983:mutbuf)
  v1991:u64 = const() {"value":0}
  v1992:u64 = const() {"value":4294967280}
  v1993:u64 = call(v1983,v1991,v1992) {"function":"f73"}
  ret(v1991)
block b216(v1986:readbuf,v1987:mutbuf,v1988:mutbuf,v1989:u64)
  v1994:u64 = const() {"value":216172782114310672}
  v1995:u64 = const() {"value":3377699720527872}
  v1996:u64 = const() {"value":262144}
  v1997:u64 = call(v1986,v1987,v1988,v1989,v1994,v1995,v1996) {"function":"f91"}
  ret(v1997)
end
fn f104(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":64}
  v3:u64 = const() {"value":56}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":40}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"f72"}
  v9:u64 = const() {"value":48}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = call(v0,v10) {"function":"f72"}
  v12:u64 = const() {"value":5}
  v13:u64 = const() {"value":435761734006}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v0,v8,v11,v12,v13,v14,v14) {"function":"f51"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b1(v0) b2(v0,v1)
block b1(v17:mutbuf)
  v21:u64 = const() {"value":1}
  ret(v21)
block b2(v19:mutbuf,v20:u64)
  v22:u64 = const() {"value":64}
  v23:u64 = const() {"value":56}
  v24:u64 = int.mul.wrap(v20,v23)
  v25:u64 = int.add.wrap(v22,v24)
  v26:u64 = const() {"value":40}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v19,v27) {"function":"f72"}
  v29:u64 = const() {"value":48}
  v30:u64 = int.add.wrap(v25,v29)
  v31:u64 = call(v19,v30) {"function":"f72"}
  v32:u64 = const() {"value":4}
  v33:u64 = const() {"value":1701080941}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v19,v28,v31,v32,v33,v34,v34) {"function":"f51"}
  v36:bool = compare.ne(v35,v34)
  branch v36 b3(v19) b4(v19,v20)
block b3(v37:mutbuf)
  v41:u64 = const() {"value":2}
  ret(v41)
block b4(v39:mutbuf,v40:u64)
  v42:u64 = const() {"value":64}
  v43:u64 = const() {"value":56}
  v44:u64 = int.mul.wrap(v40,v43)
  v45:u64 = int.add.wrap(v42,v44)
  v46:u64 = const() {"value":40}
  v47:u64 = int.add.wrap(v45,v46)
  v48:u64 = call(v39,v47) {"function":"f72"}
  v49:u64 = const() {"value":48}
  v50:u64 = int.add.wrap(v45,v49)
  v51:u64 = call(v39,v50) {"function":"f72"}
  v52:u64 = const() {"value":8}
  v53:u64 = const() {"value":7957695015192261990}
  v54:u64 = const() {"value":0}
  v55:u64 = call(v39,v48,v51,v52,v53,v54,v54) {"function":"f51"}
  v56:bool = compare.ne(v55,v54)
  v57:u64 = const() {"value":3}
  v58:u64 = select(v56,v57,v54)
  ret(v58)
end
fn f105(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":7}
  v3:u64 = const() {"value":28259009574561891}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f52"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":1885434487}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"f52"}
  v16:bool = compare.ne(v15,v14)
  v17:u64 = const() {"value":2}
  v18:u64 = select(v16,v17,v14)
  ret(v18)
end
fn f106(v0:u64,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64,v1:u64)
  v2:u64 = const() {"value":17}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:u64)
  v8:u64 = const() {"value":2}
  v9:bool = compare.eq(v4,v8)
  v10:u64 = const() {"value":3}
  v11:bool = compare.eq(v4,v10)
  v12:bool = bool.or(v9,v11)
  v13:u64 = const() {"value":4}
  v14:bool = compare.eq(v4,v13)
  v15:bool = bool.or(v12,v14)
  v16:u64 = const() {"value":1}
  v17:bool = compare.eq(v4,v16)
  v18:bool = bool.or(v15,v17)
  v19:u64 = const() {"value":9}
  v20:bool = compare.eq(v4,v19)
  v21:bool = bool.or(v18,v20)
  v22:u64 = const() {"value":6}
  v23:bool = compare.eq(v4,v22)
  v24:bool = bool.or(v21,v23)
  v25:u64 = const() {"value":7}
  v26:bool = compare.eq(v4,v25)
  v27:bool = bool.or(v24,v26)
  v28:u64 = const() {"value":8}
  v29:bool = compare.eq(v4,v28)
  v30:bool = bool.or(v27,v29)
  v31:u64 = const() {"value":5}
  v32:bool = compare.eq(v4,v31)
  v33:bool = bool.or(v30,v32)
  v34:u64 = const() {"value":10}
  v35:bool = compare.eq(v4,v34)
  v36:bool = bool.or(v33,v35)
  v37:u64 = const() {"value":0}
  v38:u64 = select(v36,v16,v37)
  ret(v38)
block b2(v6:u64,v7:u64)
  v39:u64 = const() {"value":18}
  v40:bool = compare.eq(v7,v39)
  branch v40 b3(v6) b4(v6,v7)
block b3(v41:u64)
  v45:u64 = const() {"value":11}
  v46:bool = compare.eq(v41,v45)
  v47:u64 = const() {"value":2}
  v48:bool = compare.eq(v41,v47)
  v49:bool = bool.or(v46,v48)
  v50:u64 = const() {"value":3}
  v51:bool = compare.eq(v41,v50)
  v52:bool = bool.or(v49,v51)
  v53:u64 = const() {"value":4}
  v54:bool = compare.eq(v41,v53)
  v55:bool = bool.or(v52,v54)
  v56:u64 = const() {"value":1}
  v57:bool = compare.eq(v41,v56)
  v58:bool = bool.or(v55,v57)
  v59:u64 = const() {"value":9}
  v60:bool = compare.eq(v41,v59)
  v61:bool = bool.or(v58,v60)
  v62:u64 = const() {"value":6}
  v63:bool = compare.eq(v41,v62)
  v64:bool = bool.or(v61,v63)
  v65:u64 = const() {"value":7}
  v66:bool = compare.eq(v41,v65)
  v67:bool = bool.or(v64,v66)
  v68:u64 = const() {"value":8}
  v69:bool = compare.eq(v41,v68)
  v70:bool = bool.or(v67,v69)
  v71:u64 = const() {"value":5}
  v72:bool = compare.eq(v41,v71)
  v73:bool = bool.or(v70,v72)
  v74:u64 = const() {"value":12}
  v75:bool = compare.eq(v41,v74)
  v76:bool = bool.or(v73,v75)
  v77:u64 = const() {"value":10}
  v78:bool = compare.eq(v41,v77)
  v79:bool = bool.or(v76,v78)
  v80:u64 = const() {"value":0}
  v81:u64 = select(v79,v56,v80)
  ret(v81)
block b4(v43:u64,v44:u64)
  v82:u64 = const() {"value":19}
  v83:bool = compare.eq(v44,v82)
  branch v83 b5(v43) b6(v43,v44)
block b5(v84:u64)
  v88:u64 = const() {"value":11}
  v89:bool = compare.eq(v84,v88)
  v90:u64 = const() {"value":2}
  v91:bool = compare.eq(v84,v90)
  v92:bool = bool.or(v89,v91)
  v93:u64 = const() {"value":3}
  v94:bool = compare.eq(v84,v93)
  v95:bool = bool.or(v92,v94)
  v96:u64 = const() {"value":4}
  v97:bool = compare.eq(v84,v96)
  v98:bool = bool.or(v95,v97)
  v99:u64 = const() {"value":1}
  v100:bool = compare.eq(v84,v99)
  v101:bool = bool.or(v98,v100)
  v102:u64 = const() {"value":9}
  v103:bool = compare.eq(v84,v102)
  v104:bool = bool.or(v101,v103)
  v105:u64 = const() {"value":6}
  v106:bool = compare.eq(v84,v105)
  v107:bool = bool.or(v104,v106)
  v108:u64 = const() {"value":7}
  v109:bool = compare.eq(v84,v108)
  v110:bool = bool.or(v107,v109)
  v111:u64 = const() {"value":8}
  v112:bool = compare.eq(v84,v111)
  v113:bool = bool.or(v110,v112)
  v114:u64 = const() {"value":5}
  v115:bool = compare.eq(v84,v114)
  v116:bool = bool.or(v113,v115)
  v117:u64 = const() {"value":10}
  v118:bool = compare.eq(v84,v117)
  v119:bool = bool.or(v116,v118)
  v120:u64 = const() {"value":0}
  v121:u64 = select(v119,v99,v120)
  ret(v121)
block b6(v86:u64,v87:u64)
  v122:u64 = const() {"value":20}
  v123:bool = compare.eq(v87,v122)
  branch v123 b7(v86) b8(v86,v87)
block b7(v124:u64)
  v128:u64 = const() {"value":13}
  v129:bool = compare.eq(v124,v128)
  v130:u64 = const() {"value":14}
  v131:bool = compare.eq(v124,v130)
  v132:bool = bool.or(v129,v131)
  v133:u64 = const() {"value":1}
  v134:u64 = const() {"value":0}
  v135:u64 = select(v132,v133,v134)
  ret(v135)
block b8(v126:u64,v127:u64)
  v136:u64 = const() {"value":21}
  v137:bool = compare.eq(v127,v136)
  branch v137 b9(v126) b10(v126,v127)
block b9(v138:u64)
  v142:u64 = const() {"value":13}
  v143:bool = compare.eq(v138,v142)
  v144:u64 = const() {"value":16}
  v145:bool = compare.eq(v138,v144)
  v146:bool = bool.or(v143,v145)
  v147:u64 = const() {"value":15}
  v148:bool = compare.eq(v138,v147)
  v149:bool = bool.or(v146,v148)
  v150:u64 = const() {"value":1}
  v151:u64 = const() {"value":0}
  v152:u64 = select(v149,v150,v151)
  ret(v152)
block b10(v140:u64,v141:u64)
  v153:u64 = const() {"value":22}
  v154:bool = compare.eq(v141,v153)
  branch v154 b11(v140) b12(v140,v141)
block b11(v155:u64)
  v159:u64 = const() {"value":16}
  v160:bool = compare.eq(v155,v159)
  v161:u64 = const() {"value":15}
  v162:bool = compare.eq(v155,v161)
  v163:bool = bool.or(v160,v162)
  v164:u64 = const() {"value":1}
  v165:u64 = const() {"value":0}
  v166:u64 = select(v163,v164,v165)
  ret(v166)
block b12(v157:u64,v158:u64)
  v167:u64 = const() {"value":23}
  v168:bool = compare.eq(v158,v167)
  branch v168 b13(v157) b14()
block b13(v169:u64)
  v173:u64 = const() {"value":13}
  v174:bool = compare.eq(v169,v173)
  v175:u64 = const() {"value":16}
  v176:bool = compare.eq(v169,v175)
  v177:bool = bool.or(v174,v176)
  v178:u64 = const() {"value":1}
  v179:u64 = const() {"value":0}
  v180:u64 = select(v177,v178,v179)
  ret(v180)
block b14()
  v181:u64 = const() {"value":0}
  ret(v181)
end
fn f107(v0:u64,v1:bool,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64,v1:bool,v2:u64)
  v3:u64 = const() {"value":1}
  v4:bool = compare.eq(v0,v3)
  branch v4 b1(v1,v2) b2(v0,v1,v2)
block b1(v6:bool,v7:u64)
  branch v6 b3(v7) b4(v7)
block b2(v8:u64,v9:bool,v10:u64)
  v27:u64 = const() {"value":2}
  v28:bool = compare.eq(v8,v27)
  branch v28 b5(v9,v10) b6(v8,v9,v10)
block b3(v13:u64)
  v17:u64 = const() {"value":0}
  v18:bool = compare.eq(v13,v17)
  v19:u64 = const() {"value":12}
  v20:u64 = const() {"value":8}
  v21:u64 = select(v18,v19,v20)
  ret(v21)
block b4(v16:u64)
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v16,v22)
  v24:u64 = const() {"value":12}
  v25:u64 = const() {"value":7}
  v26:u64 = select(v23,v24,v25)
  ret(v26)
block b5(v30:bool,v31:u64)
  branch v30 b7(v31) b8(v31)
block b6(v32:u64,v33:bool,v34:u64)
  v51:u64 = const() {"value":3}
  v52:bool = compare.eq(v32,v51)
  branch v52 b9(v33,v34) b10(v32,v33,v34)
block b7(v37:u64)
  v41:u64 = const() {"value":0}
  v42:bool = compare.eq(v37,v41)
  v43:u64 = const() {"value":3276}
  v44:u64 = const() {"value":8}
  v45:u64 = select(v42,v43,v44)
  ret(v45)
block b8(v40:u64)
  v46:u64 = const() {"value":0}
  v47:bool = compare.eq(v40,v46)
  v48:u64 = const() {"value":3276}
  v49:u64 = const() {"value":7}
  v50:u64 = select(v47,v48,v49)
  ret(v50)
block b9(v54:bool,v55:u64)
  branch v54 b11(v55) b12(v55)
block b10(v56:u64,v57:bool,v58:u64)
  v75:u64 = const() {"value":4}
  v76:bool = compare.eq(v56,v75)
  branch v76 b13(v57,v58) b14(v56,v57,v58)
block b11(v61:u64)
  v65:u64 = const() {"value":0}
  v66:bool = compare.eq(v61,v65)
  v67:u64 = const() {"value":214748364}
  v68:u64 = const() {"value":8}
  v69:u64 = select(v66,v67,v68)
  ret(v69)
block b12(v64:u64)
  v70:u64 = const() {"value":0}
  v71:bool = compare.eq(v64,v70)
  v72:u64 = const() {"value":214748364}
  v73:u64 = const() {"value":7}
  v74:u64 = select(v71,v72,v73)
  ret(v74)
block b13(v78:bool,v79:u64)
  branch v78 b15(v79) b16(v79)
block b14(v80:u64,v81:bool,v82:u64)
  v99:u64 = const() {"value":5}
  v100:bool = compare.eq(v80,v99)
  branch v100 b17(v82) b18(v80,v81,v82)
block b15(v85:u64)
  v89:u64 = const() {"value":0}
  v90:bool = compare.eq(v85,v89)
  v91:u64 = const() {"value":922337203685477580}
  v92:u64 = const() {"value":8}
  v93:u64 = select(v90,v91,v92)
  ret(v93)
block b16(v88:u64)
  v94:u64 = const() {"value":0}
  v95:bool = compare.eq(v88,v94)
  v96:u64 = const() {"value":922337203685477580}
  v97:u64 = const() {"value":7}
  v98:u64 = select(v95,v96,v97)
  ret(v98)
block b17(v103:u64)
  v107:u64 = const() {"value":0}
  v108:bool = compare.eq(v103,v107)
  v109:u64 = const() {"value":25}
  v110:u64 = const() {"value":5}
  v111:u64 = select(v108,v109,v110)
  ret(v111)
block b18(v104:u64,v105:bool,v106:u64)
  v112:u64 = const() {"value":6}
  v113:bool = compare.eq(v104,v112)
  branch v113 b19(v106) b20(v104,v105,v106)
block b19(v116:u64)
  v120:u64 = const() {"value":0}
  v121:bool = compare.eq(v116,v120)
  v122:u64 = const() {"value":6553}
  v123:u64 = const() {"value":5}
  v124:u64 = select(v121,v122,v123)
  ret(v124)
block b20(v117:u64,v118:bool,v119:u64)
  v125:u64 = const() {"value":7}
  v126:bool = compare.eq(v117,v125)
  branch v126 b21(v119) b22(v117,v118,v119)
block b21(v129:u64)
  v133:u64 = const() {"value":0}
  v134:bool = compare.eq(v129,v133)
  v135:u64 = const() {"value":429496729}
  v136:u64 = const() {"value":5}
  v137:u64 = select(v134,v135,v136)
  ret(v137)
block b22(v130:u64,v131:bool,v132:u64)
  v138:u64 = const() {"value":8}
  v139:bool = compare.eq(v130,v138)
  branch v139 b23(v132) b24(v130,v131,v132)
block b23(v142:u64)
  v146:u64 = const() {"value":0}
  v147:bool = compare.eq(v142,v146)
  v148:u64 = const() {"value":1844674407370955161}
  v149:u64 = const() {"value":5}
  v150:u64 = select(v147,v148,v149)
  ret(v150)
block b24(v143:u64,v144:bool,v145:u64)
  v151:u64 = const() {"value":9}
  v152:bool = compare.eq(v143,v151)
  branch v152 b25(v144,v145) b26(v143,v145)
block b25(v154:bool,v155:u64)
  branch v154 b27(v155) b28(v155)
block b26(v156:u64,v158:u64)
  v175:u64 = const() {"value":10}
  v176:bool = compare.eq(v156,v175)
  branch v176 b29(v158) b30()
block b27(v161:u64)
  v165:u64 = const() {"value":0}
  v166:bool = compare.eq(v161,v165)
  v167:u64 = const() {"value":922337203685477580}
  v168:u64 = const() {"value":8}
  v169:u64 = select(v166,v167,v168)
  ret(v169)
block b28(v164:u64)
  v170:u64 = const() {"value":0}
  v171:bool = compare.eq(v164,v170)
  v172:u64 = const() {"value":922337203685477580}
  v173:u64 = const() {"value":7}
  v174:u64 = select(v171,v172,v173)
  ret(v174)
block b29(v179:u64)
  v183:u64 = const() {"value":0}
  v184:bool = compare.eq(v179,v183)
  v185:u64 = const() {"value":1844674407370955161}
  v186:u64 = const() {"value":5}
  v187:u64 = select(v184,v185,v186)
  ret(v187)
block b30()
  v188:u64 = const() {"value":0}
  ret(v188)
end
