hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":65536}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":1024}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967294}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:usize = buffer.len(v22)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":8192}
  v30:bool = compare.gt(v28,v29)
  branch v30 b5(v22,v23,v24) b6(v22,v23,v24)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967295}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":0}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v36,v40,v39)
  v41:u64 = const() {"value":8}
  v42:usize = int.cast(v41) {"mode":"wrap"}
  _ = buffer.store.u64.le(v36,v42,v39)
  v43:u64 = const() {"value":16}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v36,v44,v39)
  v45:u64 = call(v34,v36) {"function":"f12"}
  v46:bool = compare.eq(v45,v39)
  branch v46 b7(v34,v35,v36) b8(v34,v35,v36)
block b7(v47:readbuf,v48:mutbuf,v49:mutbuf)
  v53:u64 = const() {"value":4294967295}
  v54:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v54)
block b8(v50:readbuf,v51:mutbuf,v52:mutbuf)
  v55:u64 = call(v50,v51,v52) {"function":"f16"}
  v56:u64 = const() {"value":0}
  jump b9(v50,v51,v52,v56)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf,v60:u64)
  v61:u64 = const() {"value":40}
  v62:bool = compare.le(v60,v61)
  branch v62 b10(v57,v58,v59,v60) b11(v57,v58,v59)
block b10(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:u64)
  v71:u64 = const() {"value":6}
  v72:u64 = const() {"value":44480383295520}
  v73:u64 = const() {"value":0}
  v74:u64 = call(v63,v65,v71,v72,v73,v73,v73) {"function":"f2"}
  v75:u64 = const() {"value":1}
  v76:bool = compare.eq(v74,v75)
  branch v76 b12(v63,v64,v65) b13(v63,v64,v65,v66)
block b11(v67:readbuf,v68:mutbuf,v69:mutbuf)
  v190:u64 = const() {"value":4294967295}
  v191:u32 = int.cast(v190) {"mode":"wrap"}
  ret(v191)
block b12(v77:readbuf,v78:mutbuf,v79:mutbuf)
  v85:u64 = call(v77,v79) {"function":"f7"}
  v86:u64 = const() {"value":0}
  v87:bool = compare.eq(v85,v86)
  branch v87 b15(v77,v78,v79,v85,v87) b14(v77,v78,v79,v85)
block b13(v81:readbuf,v82:mutbuf,v83:mutbuf,v84:u64)
  v163:u64 = const() {"value":40}
  v164:bool = compare.eq(v84,v163)
  branch v164 b23(v81,v82,v83,v84,v164) b22(v81,v82,v83,v84)
block b14(v88:readbuf,v89:mutbuf,v90:mutbuf,v92:u64)
  v100:u64 = call(v88,v90,v92) {"function":"f9"}
  v101:u64 = const() {"value":32}
  v102:usize = int.cast(v101) {"mode":"wrap"}
  v103:u64 = buffer.load.u64.le(v90,v102)
  v104:bool = compare.ne(v100,v103)
  jump b15(v88,v89,v90,v92,v104)
block b15(v94:readbuf,v95:mutbuf,v96:mutbuf,v98:u64,v99:bool)
  branch v99 b16(v94,v95,v96) b17(v94,v95,v96,v98)
block b16(v105:readbuf,v106:mutbuf,v107:mutbuf)
  v115:u64 = const() {"value":4294967295}
  v116:u32 = int.cast(v115) {"mode":"wrap"}
  ret(v116)
block b17(v110:readbuf,v111:mutbuf,v112:mutbuf,v114:u64)
  v117:u64 = const() {"value":6}
  v118:u64 = const() {"value":11426465122857}
  v119:u64 = const() {"value":0}
  v120:u64 = call(v110,v112,v117,v118,v119,v119,v119) {"function":"f2"}
  v121:bool = compare.eq(v120,v119)
  branch v121 b19(v110,v111,v112,v114,v121) b18(v110,v111,v112,v114)
block b18(v122:readbuf,v123:mutbuf,v124:mutbuf,v126:u64)
  v134:u64 = const() {"value":0}
  v135:usize = int.cast(v134) {"mode":"wrap"}
  v136:u64 = buffer.load.u64.le(v124,v135)
  v137:usize = buffer.len(v122)
  v138:u64 = int.cast(v137) {"mode":"wrap"}
  v139:bool = compare.ne(v136,v138)
  jump b19(v122,v123,v124,v126,v139)
block b19(v128:readbuf,v129:mutbuf,v130:mutbuf,v132:u64,v133:bool)
  branch v133 b20(v128,v129,v130) b21(v128,v129,v130,v132)
block b20(v140:readbuf,v141:mutbuf,v142:mutbuf)
  v150:u64 = const() {"value":4294967295}
  v151:u32 = int.cast(v150) {"mode":"wrap"}
  ret(v151)
block b21(v145:readbuf,v146:mutbuf,v147:mutbuf,v149:u64)
  v152:u64 = const() {"value":8}
  v153:u64 = const() {"value":6878729961238306848}
  v154:u64 = const() {"value":0}
  v155:u64 = call(v146,v147,v152,v153,v154,v154,v154) {"function":"f3"}
  v156:u64 = call(v145,v146,v147,v149) {"function":"f5"}
  v157:u64 = const() {"value":6}
  v158:u64 = const() {"value":11426465122857}
  v159:u64 = call(v146,v147,v157,v158,v154,v154,v154) {"function":"f3"}
  v160:usize = int.cast(v152) {"mode":"wrap"}
  v161:u64 = buffer.load.u64.le(v147,v160)
  v162:u32 = int.cast(v161) {"mode":"wrap"}
  ret(v162)
block b22(v165:readbuf,v166:mutbuf,v167:mutbuf,v168:u64)
  v175:u64 = call(v165,v166,v167) {"function":"f18"}
  v176:u64 = const() {"value":0}
  v177:bool = compare.eq(v175,v176)
  jump b23(v165,v166,v167,v168,v177)
block b23(v170:readbuf,v171:mutbuf,v172:mutbuf,v173:u64,v174:bool)
  branch v174 b24(v170,v171,v172) b25(v170,v171,v172,v173)
block b24(v178:readbuf,v179:mutbuf,v180:mutbuf)
  v186:u64 = const() {"value":4294967295}
  v187:u32 = int.cast(v186) {"mode":"wrap"}
  ret(v187)
block b25(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64)
  v188:u64 = const() {"value":1}
  v189:u64 = int.add.wrap(v185,v188)
  jump b9(v182,v183,v184,v189)
end
fn f1(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":8}
  v4:bool = compare.ge(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:readbuf,v6:u64)
  v11:usize = int.cast(v6) {"mode":"wrap"}
  v12:u64 = buffer.load.u64.le(v5,v11)
  ret(v12)
block b2(v8:readbuf,v9:u64,v10:u64)
  v13:u64 = const() {"value":0}
  jump b3(v8,v9,v10,v13)
block b3(v14:readbuf,v15:u64,v16:u64,v17:u64)
  v18:u64 = const() {"value":0}
  v19:bool = compare.gt(v16,v18)
  branch v19 b4(v14,v15,v16,v17) b5(v14,v17)
block b4(v20:readbuf,v21:u64,v22:u64,v23:u64)
  v28:u64 = const() {"value":1}
  v29:u64 = int.sub.wrap(v22,v28)
  v30:u64 = const() {"value":8}
  v31:u64 = int.shl.checked(v23,v30)
  v32:u64 = int.add.wrap(v21,v29)
  v33:usize = int.cast(v32) {"mode":"wrap"}
  v34:u8 = buffer.load(v20,v33)
  v35:u64 = int.cast(v34) {"mode":"wrap"}
  v36:u64 = bit.or(v31,v35)
  jump b3(v20,v21,v29,v36)
block b5(v24:readbuf,v27:u64)
  ret(v27)
end
fn f2(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":0}
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v1,v8)
  v10:u64 = int.add.wrap(v9,v2)
  v11:usize = buffer.len(v0)
  v12:u64 = int.cast(v11) {"mode":"wrap"}
  v13:bool = compare.gt(v10,v12)
  branch v13 b2(v0,v1,v2,v4,v5,v6,v9,v13) b1(v0,v1,v2,v3,v4,v5,v6,v9)
block b1(v14:readbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v32:u64 = call(v14,v21,v16) {"function":"f1"}
  v33:bool = compare.ne(v32,v17)
  jump b2(v14,v15,v16,v18,v19,v20,v21,v33)
block b2(v23:readbuf,v24:mutbuf,v25:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:bool)
  branch v31 b3(v23,v24) b4(v23,v24,v25,v27,v28,v29,v30)
block b3(v34:readbuf,v35:mutbuf)
  v50:u64 = const() {"value":0}
  ret(v50)
block b4(v42:readbuf,v43:mutbuf,v44:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v51:u64 = const() {"value":8}
  v52:bool = compare.gt(v44,v51)
  branch v52 b5(v42,v43,v44,v46,v47,v48,v49) b6(v42,v43,v44,v47,v48,v49,v52)
block b5(v53:readbuf,v54:mutbuf,v55:u64,v57:u64,v58:u64,v59:u64,v60:u64)
  v71:u64 = const() {"value":8}
  v72:u64 = int.add.wrap(v60,v71)
  v73:u64 = int.sub.wrap(v55,v71)
  v74:u64 = call(v53,v72,v73) {"function":"f1"}
  v75:bool = compare.ne(v74,v57)
  jump b6(v53,v54,v55,v58,v59,v60,v75)
block b6(v62:readbuf,v63:mutbuf,v64:u64,v67:u64,v68:u64,v69:u64,v70:bool)
  branch v70 b7(v62,v63) b8(v62,v63,v64,v67,v68,v69)
block b7(v76:readbuf,v77:mutbuf)
  v92:u64 = const() {"value":0}
  ret(v92)
block b8(v84:readbuf,v85:mutbuf,v86:u64,v89:u64,v90:u64,v91:u64)
  v93:u64 = const() {"value":16}
  v94:bool = compare.gt(v86,v93)
  branch v94 b9(v84,v85,v86,v89,v90,v91) b10(v84,v85,v86,v90,v91,v94)
block b9(v95:readbuf,v96:mutbuf,v97:u64,v100:u64,v101:u64,v102:u64)
  v113:u64 = const() {"value":16}
  v114:u64 = int.add.wrap(v102,v113)
  v115:u64 = int.sub.wrap(v97,v113)
  v116:u64 = call(v95,v114,v115) {"function":"f1"}
  v117:bool = compare.ne(v116,v100)
  jump b10(v95,v96,v97,v101,v102,v117)
block b10(v104:readbuf,v105:mutbuf,v106:u64,v110:u64,v111:u64,v112:bool)
  branch v112 b11(v104,v105) b12(v104,v105,v106,v110,v111)
block b11(v118:readbuf,v119:mutbuf)
  v134:u64 = const() {"value":0}
  ret(v134)
block b12(v126:readbuf,v127:mutbuf,v128:u64,v132:u64,v133:u64)
  v135:u64 = const() {"value":24}
  v136:bool = compare.gt(v128,v135)
  branch v136 b13(v126,v127,v128,v132,v133) b14(v126,v127,v128,v133,v136)
block b13(v137:readbuf,v138:mutbuf,v139:u64,v143:u64,v144:u64)
  v155:u64 = const() {"value":24}
  v156:u64 = int.add.wrap(v144,v155)
  v157:u64 = int.sub.wrap(v139,v155)
  v158:u64 = call(v137,v156,v157) {"function":"f1"}
  v159:bool = compare.ne(v158,v143)
  jump b14(v137,v138,v139,v144,v159)
block b14(v146:readbuf,v147:mutbuf,v148:u64,v153:u64,v154:bool)
  branch v154 b15(v146,v147) b16(v146,v147,v148,v153)
block b15(v160:readbuf,v161:mutbuf)
  v176:u64 = const() {"value":0}
  ret(v176)
block b16(v168:readbuf,v169:mutbuf,v170:u64,v175:u64)
  v177:u64 = const() {"value":0}
  v178:u64 = int.add.wrap(v175,v170)
  v179:usize = int.cast(v177) {"mode":"wrap"}
  _ = buffer.store.u64.le(v169,v179,v178)
  v180:u64 = const() {"value":1}
  ret(v180)
end
fn f3(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":8}
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v1,v8)
  v10:usize = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v10,v3)
  v11:u64 = int.add.wrap(v9,v7)
  v12:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v4)
  v13:u64 = const() {"value":16}
  v14:u64 = int.add.wrap(v9,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v5)
  v16:u64 = const() {"value":24}
  v17:u64 = int.add.wrap(v9,v16)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v6)
  v19:u64 = int.add.wrap(v9,v2)
  _ = buffer.store.u64.le(v1,v8,v19)
  v20:u64 = const() {"value":1}
  ret(v20)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":8}
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v2,v6)
  v8:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v7,v8)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:u64)
  v16:bool = compare.lt(v15,v13)
  branch v16 b2(v9,v10,v11,v12,v13,v14,v15) b3(v9,v10,v11,v13,v14)
block b2(v17:readbuf,v18:mutbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64)
  v31:u64 = int.add.wrap(v22,v23)
  v32:u64 = int.add.wrap(v20,v23)
  v33:usize = int.cast(v32) {"mode":"wrap"}
  v34:u8 = buffer.load(v17,v33)
  v35:u64 = int.cast(v34) {"mode":"wrap"}
  v36:usize = int.cast(v31) {"mode":"wrap"}
  v37:u8 = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store(v18,v36,v37)
  v38:u64 = const() {"value":1}
  v39:u64 = int.add.wrap(v23,v38)
  jump b1(v17,v18,v19,v20,v21,v22,v39)
block b3(v24:readbuf,v25:mutbuf,v26:mutbuf,v28:u64,v29:u64)
  v40:u64 = const() {"value":8}
  v41:u64 = int.add.wrap(v29,v28)
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v26,v42,v41)
  ret(v28)
end
fn f5(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":8}
  v5:u64 = int.shr.checked(v3,v4)
  v6:u64 = const() {"value":255}
  v7:u64 = bit.and(v3,v6)
  v8:u64 = call(v0,v1,v2,v5,v7) {"function":"f4"}
  ret(v8)
end
fn f6(v0:u64) -> (bool) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":65}
  v2:bool = compare.ge(v0,v1)
  v3:u64 = const() {"value":90}
  v4:bool = compare.le(v0,v3)
  v5:bool = bool.and(v2,v4)
  v6:u64 = const() {"value":97}
  v7:bool = compare.ge(v0,v6)
  v8:u64 = const() {"value":122}
  v9:bool = compare.le(v0,v8)
  v10:bool = bool.and(v7,v9)
  v11:bool = bool.or(v5,v10)
  v12:u64 = const() {"value":95}
  v13:bool = compare.eq(v0,v12)
  v14:bool = bool.or(v11,v13)
  ret(v14)
end
fn f7(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  v5:usize = buffer.len(v0)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:bool = compare.ge(v4,v6)
  branch v7 b2(v0,v1,v4,v7) b1(v0,v1,v4)
block b1(v8:readbuf,v9:mutbuf,v10:u64)
  v16:usize = int.cast(v10) {"mode":"wrap"}
  v17:u8 = buffer.load(v8,v16)
  v18:u64 = int.cast(v17) {"mode":"wrap"}
  v19:bool = call(v18) {"function":"f6"}
  v20:bool = const() {"value":false}
  v21:bool = compare.eq(v19,v20)
  jump b2(v8,v9,v10,v21)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:bool)
  branch v15 b3(v12,v13) b4(v12,v13,v14)
block b3(v22:readbuf,v23:mutbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
block b4(v25:readbuf,v26:mutbuf,v27:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v27,v29)
  jump b5(v25,v26,v27,v30)
block b5(v31:readbuf,v32:mutbuf,v33:u64,v34:u64)
  v35:usize = buffer.len(v31)
  v36:u64 = int.cast(v35) {"mode":"wrap"}
  v37:bool = compare.lt(v34,v36)
  branch v37 b6(v31,v32,v33,v34) b7(v31,v32)
block b6(v38:readbuf,v39:mutbuf,v40:u64,v41:u64)
  v46:usize = int.cast(v41) {"mode":"wrap"}
  v47:u8 = buffer.load(v38,v46)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:bool = call(v48) {"function":"f6"}
  v50:bool = const() {"value":false}
  v51:bool = compare.eq(v49,v50)
  v52:u64 = const() {"value":48}
  v53:bool = compare.lt(v48,v52)
  v54:u64 = const() {"value":57}
  v55:bool = compare.gt(v48,v54)
  v56:bool = bool.or(v53,v55)
  v57:bool = bool.and(v51,v56)
  branch v57 b8(v38,v39,v40,v41) b9(v38,v39,v40,v41)
block b7(v42:readbuf,v43:mutbuf)
  v90:u64 = const() {"value":0}
  ret(v90)
block b8(v58:readbuf,v59:mutbuf,v60:u64,v61:u64)
  v68:u64 = const() {"value":0}
  v69:usize = int.cast(v68) {"mode":"wrap"}
  _ = buffer.store.u64.le(v59,v69,v61)
  v70:u64 = const() {"value":8}
  v71:u64 = int.shl.checked(v60,v70)
  v72:u64 = int.sub.wrap(v61,v60)
  v73:u64 = bit.or(v71,v72)
  ret(v73)
block b9(v63:readbuf,v64:mutbuf,v65:u64,v66:u64)
  v74:u64 = const() {"value":1}
  v75:u64 = int.add.wrap(v66,v74)
  v76:u64 = int.sub.wrap(v75,v65)
  v77:u64 = const() {"value":48}
  v78:bool = compare.gt(v76,v77)
  branch v78 b10(v63,v64) b5(v63,v64,v65,v75)
block b10(v79:readbuf,v80:mutbuf)
  v89:u64 = const() {"value":0}
  ret(v89)
end
fn f8(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v1,v3)
  v5:bool = compare.eq(v2,v3)
  v6:bool = bool.or(v4,v5)
  v7:u64 = const() {"value":255}
  v8:u64 = bit.and(v1,v7)
  v9:u64 = bit.and(v2,v7)
  v10:bool = compare.ne(v8,v9)
  v11:bool = bool.or(v6,v10)
  branch v11 b1(v0) b2(v0,v1,v2)
block b1(v12:readbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v15:readbuf,v16:u64,v17:u64)
  v19:u64 = const() {"value":0}
  jump b3(v15,v16,v17,v19)
block b3(v20:readbuf,v21:u64,v22:u64,v23:u64)
  v24:u64 = const() {"value":255}
  v25:u64 = bit.and(v21,v24)
  v26:bool = compare.lt(v23,v25)
  branch v26 b4(v20,v21,v22,v23) b5(v20)
block b4(v27:readbuf,v28:u64,v29:u64,v30:u64)
  v35:u64 = const() {"value":8}
  v36:u64 = int.shr.checked(v28,v35)
  v37:u64 = int.add.wrap(v36,v30)
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u8 = buffer.load(v27,v38)
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:u64 = int.shr.checked(v29,v35)
  v42:u64 = int.add.wrap(v41,v30)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u8 = buffer.load(v27,v43)
  v45:u64 = int.cast(v44) {"mode":"wrap"}
  v46:bool = compare.ne(v40,v45)
  branch v46 b6(v27) b7(v27,v28,v29,v30)
block b5(v31:readbuf)
  v58:u64 = const() {"value":1}
  ret(v58)
block b6(v47:readbuf)
  v55:u64 = const() {"value":0}
  ret(v55)
block b7(v51:readbuf,v52:u64,v53:u64,v54:u64)
  v56:u64 = const() {"value":1}
  v57:u64 = int.add.wrap(v54,v56)
  jump b3(v51,v52,v53,v57)
end
fn f9(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:readbuf,v5:mutbuf,v6:u64,v7:u64)
  v8:u64 = const() {"value":16}
  v9:usize = int.cast(v8) {"mode":"wrap"}
  v10:u64 = buffer.load.u64.le(v5,v9)
  v11:bool = compare.lt(v7,v10)
  branch v11 b2(v4,v5,v6,v7) b3(v4,v5)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:u64 = const() {"value":128}
  v21:u64 = const() {"value":16}
  v22:u64 = int.mul.wrap(v21,v15)
  v23:u64 = int.add.wrap(v20,v22)
  v24:usize = int.cast(v23) {"mode":"wrap"}
  v25:u64 = buffer.load.u64.le(v13,v24)
  v26:u64 = call(v12,v14,v25) {"function":"f8"}
  v27:u64 = const() {"value":1}
  v28:bool = compare.eq(v26,v27)
  branch v28 b4(v12,v13,v15) b5(v12,v13,v14,v15)
block b3(v16:readbuf,v17:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b4(v29:readbuf,v30:mutbuf,v32:u64)
  v37:u64 = const() {"value":136}
  v38:u64 = const() {"value":16}
  v39:u64 = int.mul.wrap(v38,v32)
  v40:u64 = int.add.wrap(v37,v39)
  v41:usize = int.cast(v40) {"mode":"wrap"}
  v42:u64 = buffer.load.u64.le(v30,v41)
  ret(v42)
block b5(v33:readbuf,v34:mutbuf,v35:u64,v36:u64)
  v43:u64 = const() {"value":1}
  v44:u64 = int.add.wrap(v36,v43)
  jump b1(v33,v34,v35,v44)
end
fn f10(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":16}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v1,v5)
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v2,v7)
  branch v8 b2(v0,v1,v2,v3,v6,v8) b1(v0,v1,v2,v3,v6)
block b1(v9:readbuf,v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v21:u64 = const() {"value":0}
  v22:bool = compare.eq(v12,v21)
  jump b2(v9,v10,v11,v12,v13,v22)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:bool)
  branch v20 b4(v15,v16,v17,v18,v19,v20) b3(v15,v16,v17,v18,v19)
block b3(v23:readbuf,v24:mutbuf,v25:u64,v26:u64,v27:u64)
  v35:u64 = const() {"value":46}
  v36:bool = compare.ge(v27,v35)
  jump b4(v23,v24,v25,v26,v27,v36)
block b4(v29:readbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:bool)
  branch v34 b6(v29,v30,v31,v32,v33,v34) b5(v29,v30,v31,v32,v33)
block b5(v37:readbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64)
  v49:u64 = call(v37,v38,v39) {"function":"f9"}
  v50:u64 = const() {"value":0}
  v51:bool = compare.ne(v49,v50)
  jump b6(v37,v38,v39,v40,v41,v51)
block b6(v43:readbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:bool)
  branch v48 b7(v43,v44) b8(v43,v44,v45,v46,v47)
block b7(v52:readbuf,v53:mutbuf)
  v62:u64 = const() {"value":0}
  ret(v62)
block b8(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64)
  v63:u64 = const() {"value":128}
  v64:u64 = const() {"value":16}
  v65:u64 = int.mul.wrap(v61,v64)
  v66:u64 = int.add.wrap(v63,v65)
  v67:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v58,v67,v59)
  v68:u64 = const() {"value":136}
  v69:u64 = int.add.wrap(v68,v65)
  v70:usize = int.cast(v69) {"mode":"wrap"}
  _ = buffer.store.u64.le(v58,v70,v60)
  v71:u64 = const() {"value":1}
  v72:u64 = int.add.wrap(v61,v71)
  v73:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v58,v73,v72)
  ret(v71)
end
fn f11(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":2}
  v3:u64 = const() {"value":14453}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4,v4) {"function":"f2"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:readbuf,v9:mutbuf)
  v12:u64 = const() {"value":8}
  ret(v12)
block b2(v10:readbuf,v11:mutbuf)
  v13:u64 = const() {"value":3}
  v14:u64 = const() {"value":3289973}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v10,v11,v13,v14,v15,v15,v15) {"function":"f2"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v16,v17)
  v19:u64 = const() {"value":32}
  v20:u64 = select(v18,v19,v15)
  ret(v20)
end
fn f12(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":32}
  v3:u64 = const() {"value":3345456959416527208}
  v4:u64 = const() {"value":7022361299818393974}
  v5:u64 = const() {"value":8030604430060120110}
  v6:u64 = const() {"value":2321735549685166695}
  v7:u64 = call(v0,v1,v2,v3,v4,v5,v6) {"function":"f2"}
  v8:u64 = const() {"value":1}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1) b2(v0,v1)
block b1(v10:readbuf,v11:mutbuf)
  v14:u64 = const() {"value":56}
  v15:u64 = const() {"value":1}
  v16:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v11,v16,v15)
  jump b5(v10,v11)
block b2(v12:readbuf,v13:mutbuf)
  v17:u64 = const() {"value":32}
  v18:u64 = const() {"value":3345456959416527208}
  v19:u64 = const() {"value":7022361299818394230}
  v20:u64 = const() {"value":8030604430060120110}
  v21:u64 = const() {"value":2321735549685166695}
  v22:u64 = call(v12,v13,v17,v18,v19,v20,v21) {"function":"f2"}
  v23:u64 = const() {"value":1}
  v24:bool = compare.eq(v22,v23)
  branch v24 b3(v12,v13) b4(v12,v13)
block b3(v25:readbuf,v26:mutbuf)
  v29:u64 = const() {"value":56}
  v30:u64 = const() {"value":2}
  v31:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v26,v31,v30)
  jump b5(v25,v26)
block b4(v27:readbuf,v28:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
block b5(v33:readbuf,v34:mutbuf)
  v35:u64 = call(v33,v34) {"function":"f7"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  branch v37 b7(v33,v34,v35,v37) b6(v33,v34,v35)
block b6(v38:readbuf,v39:mutbuf,v40:u64)
  v46:u64 = const() {"value":1}
  v47:u64 = const() {"value":10}
  v48:u64 = const() {"value":0}
  v49:u64 = call(v38,v39,v46,v47,v48,v48,v48) {"function":"f2"}
  v50:bool = compare.eq(v49,v48)
  jump b7(v38,v39,v40,v50)
block b7(v42:readbuf,v43:mutbuf,v44:u64,v45:bool)
  branch v45 b8(v42,v43) b9(v42,v43,v44)
block b8(v51:readbuf,v52:mutbuf)
  v57:u64 = const() {"value":0}
  ret(v57)
block b9(v54:readbuf,v55:mutbuf,v56:u64)
  v58:u64 = const() {"value":40}
  v59:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v59,v56)
  v60:u64 = const() {"value":0}
  v61:u64 = const() {"value":8}
  v62:u64 = const() {"value":2914801418683578469}
  v63:u64 = call(v54,v55,v61,v62,v60,v60,v60) {"function":"f2"}
  v64:u64 = const() {"value":1}
  v65:bool = compare.eq(v63,v64)
  branch v65 b10(v54,v55) b16(v54,v55,v60)
block b10(v66:readbuf,v67:mutbuf)
  v74:u64 = call(v66,v67) {"function":"f7"}
  v75:u64 = const() {"value":0}
  v76:bool = compare.eq(v74,v75)
  branch v76 b13(v66,v67,v74,v76) b12(v66,v67,v74)
block b12(v77:readbuf,v78:mutbuf,v80:u64)
  v87:u64 = const() {"value":2}
  v88:u64 = const() {"value":2601}
  v89:u64 = const() {"value":0}
  v90:u64 = call(v77,v78,v87,v88,v89,v89,v89) {"function":"f2"}
  v91:bool = compare.eq(v90,v89)
  jump b13(v77,v78,v80,v91)
block b13(v82:readbuf,v83:mutbuf,v85:u64,v86:bool)
  branch v86 b14(v82,v83) b16(v82,v83,v85)
block b14(v92:readbuf,v93:mutbuf)
  v100:u64 = const() {"value":0}
  ret(v100)
block b16(v101:readbuf,v102:mutbuf,v104:u64)
  v105:u64 = const() {"value":3}
  v106:u64 = const() {"value":2125414}
  v107:u64 = const() {"value":0}
  v108:u64 = call(v101,v102,v105,v106,v107,v107,v107) {"function":"f2"}
  v109:bool = compare.eq(v108,v107)
  branch v109 b17(v101,v102) b18(v101,v102,v104)
block b17(v110:readbuf,v111:mutbuf)
  v118:u64 = const() {"value":0}
  ret(v118)
block b18(v114:readbuf,v115:mutbuf,v117:u64)
  v119:u64 = call(v114,v115) {"function":"f7"}
  v120:u64 = const() {"value":0}
  v121:bool = compare.eq(v119,v120)
  branch v121 b20(v114,v115,v119,v121) b19(v114,v115,v117,v119)
block b19(v122:readbuf,v123:mutbuf,v125:u64,v126:u64)
  v134:u64 = const() {"value":0}
  v135:bool = compare.ne(v125,v134)
  branch v135 b21(v122,v123,v125,v126) b20(v122,v123,v126,v135)
block b20(v128:readbuf,v129:mutbuf,v132:u64,v133:bool)
  branch v133 b23(v128,v129) b24(v128,v129,v132)
block b21(v136:readbuf,v137:mutbuf,v139:u64,v140:u64)
  v150:u64 = call(v136,v139,v140) {"function":"f8"}
  v151:u64 = const() {"value":0}
  v152:bool = compare.eq(v150,v151)
  jump b20(v136,v137,v140,v152)
block b23(v153:readbuf,v154:mutbuf)
  v163:u64 = const() {"value":0}
  ret(v163)
block b24(v158:readbuf,v159:mutbuf,v162:u64)
  v164:u64 = const() {"value":24}
  v165:usize = int.cast(v164) {"mode":"wrap"}
  _ = buffer.store.u64.le(v159,v165,v162)
  v166:u64 = const() {"value":1}
  v167:u64 = const() {"value":40}
  v168:u64 = const() {"value":0}
  v169:u64 = call(v158,v159,v166,v167,v168,v168,v168) {"function":"f2"}
  v170:bool = compare.eq(v169,v168)
  branch v170 b26(v158,v159,v170) b25(v158,v159)
block b25(v171:readbuf,v172:mutbuf)
  v183:u64 = call(v171,v172) {"function":"f13"}
  v184:u64 = const() {"value":0}
  v185:bool = compare.eq(v183,v184)
  jump b26(v171,v172,v185)
block b26(v177:readbuf,v178:mutbuf,v182:bool)
  branch v182 b27(v177,v178) b28(v177,v178)
block b27(v186:readbuf,v187:mutbuf)
  v196:u64 = const() {"value":0}
  ret(v196)
block b28(v191:readbuf,v192:mutbuf)
  v197:u64 = const() {"value":48}
  v198:u64 = const() {"value":16}
  v199:usize = int.cast(v198) {"mode":"wrap"}
  v200:u64 = buffer.load.u64.le(v192,v199)
  v201:usize = int.cast(v197) {"mode":"wrap"}
  _ = buffer.store.u64.le(v192,v201,v200)
  v202:u64 = const() {"value":5}
  v203:u64 = const() {"value":172339637536}
  v204:u64 = const() {"value":0}
  v205:u64 = call(v191,v192,v202,v203,v204,v204,v204) {"function":"f2"}
  v206:bool = compare.eq(v205,v204)
  branch v206 b29(v191,v192) b30(v191,v192)
block b29(v207:readbuf,v208:mutbuf)
  v217:u64 = const() {"value":0}
  ret(v217)
block b30(v212:readbuf,v213:mutbuf)
  v218:u64 = call(v212,v213) {"function":"f11"}
  v219:u64 = const() {"value":0}
  v220:bool = compare.eq(v218,v219)
  branch v220 b32(v212,v213,v218,v220) b31(v212,v213,v218)
block b31(v221:readbuf,v222:mutbuf,v226:u64)
  v235:u64 = const() {"value":18}
  v236:u64 = const() {"value":8386658421572968489}
  v237:u64 = const() {"value":8247338198232541299}
  v238:u64 = const() {"value":10361}
  v239:u64 = const() {"value":0}
  v240:u64 = call(v221,v222,v235,v236,v237,v238,v239) {"function":"f2"}
  v241:bool = compare.eq(v240,v239)
  jump b32(v221,v222,v226,v241)
block b32(v228:readbuf,v229:mutbuf,v233:u64,v234:bool)
  branch v234 b33(v228,v229) b34(v228,v229,v233)
block b33(v242:readbuf,v243:mutbuf)
  v254:u64 = const() {"value":0}
  ret(v254)
block b34(v248:readbuf,v249:mutbuf,v253:u64)
  v255:u64 = const() {"value":32}
  v256:usize = int.cast(v255) {"mode":"wrap"}
  _ = buffer.store.u64.le(v249,v256,v253)
  v257:u64 = call(v248,v249) {"function":"f7"}
  v258:u64 = const() {"value":0}
  v259:bool = compare.eq(v257,v258)
  branch v259 b36(v248,v249,v257,v259) b35(v248,v249,v257)
block b35(v260:readbuf,v261:mutbuf,v266:u64)
  v276:u64 = const() {"value":8}
  v277:u64 = const() {"value":2336070161932618281}
  v278:u64 = const() {"value":0}
  v279:u64 = call(v260,v261,v276,v277,v278,v278,v278) {"function":"f2"}
  v280:bool = compare.eq(v279,v278)
  jump b36(v260,v261,v266,v280)
block b36(v268:readbuf,v269:mutbuf,v274:u64,v275:bool)
  branch v275 b37(v268,v269) b38(v268,v269,v274)
block b37(v281:readbuf,v282:mutbuf)
  v295:u64 = const() {"value":0}
  ret(v295)
block b38(v288:readbuf,v289:mutbuf,v294:u64)
  v296:u64 = call(v288,v289) {"function":"f7"}
  v297:u64 = call(v288,v294,v296) {"function":"f8"}
  v298:u64 = const() {"value":0}
  v299:bool = compare.eq(v297,v298)
  branch v299 b39(v288,v289) b40(v288,v289)
block b39(v300:readbuf,v301:mutbuf)
  v314:u64 = const() {"value":0}
  ret(v314)
block b40(v307:readbuf,v308:mutbuf)
  v315:u64 = const() {"value":56}
  v316:usize = int.cast(v315) {"mode":"wrap"}
  v317:u64 = buffer.load.u64.le(v308,v316)
  v318:u64 = const() {"value":2}
  v319:bool = compare.eq(v317,v318)
  branch v319 b41(v307,v308) b42(v307,v308)
block b41(v320:readbuf,v321:mutbuf)
  v334:u64 = const() {"value":4}
  v335:u64 = const() {"value":170469928}
  v336:u64 = const() {"value":0}
  v337:u64 = call(v320,v321,v334,v335,v336,v336,v336) {"function":"f2"}
  ret(v337)
block b42(v327:readbuf,v328:mutbuf)
  v338:u64 = const() {"value":1}
  v339:u64 = const() {"value":40}
  v340:u64 = const() {"value":0}
  v341:u64 = call(v327,v328,v338,v339,v340,v340,v340) {"function":"f2"}
  v342:bool = compare.eq(v341,v340)
  branch v342 b43(v327,v328) b44(v327,v328)
block b43(v343:readbuf,v344:mutbuf)
  v357:u64 = const() {"value":0}
  ret(v357)
block b44(v350:readbuf,v351:mutbuf)
  v358:u64 = const() {"value":0}
  jump b45(v350,v351,v358)
block b45(v359:readbuf,v360:mutbuf,v366:u64)
  v367:u64 = const() {"value":48}
  v368:usize = int.cast(v367) {"mode":"wrap"}
  v369:u64 = buffer.load.u64.le(v360,v368)
  v370:bool = compare.lt(v366,v369)
  branch v370 b46(v359,v360,v366) b47(v359,v360)
block b46(v371:readbuf,v372:mutbuf,v378:u64)
  v387:u64 = const() {"value":0}
  v388:bool = compare.gt(v378,v387)
  branch v388 b48(v371,v372,v378) b49(v371,v372,v378,v388)
block b47(v379:readbuf,v380:mutbuf)
  v512:u64 = const() {"value":2}
  v513:u64 = const() {"value":2601}
  v514:u64 = const() {"value":0}
  v515:u64 = call(v379,v380,v512,v513,v514,v514,v514) {"function":"f2"}
  ret(v515)
block b48(v389:readbuf,v390:mutbuf,v396:u64)
  v407:u64 = const() {"value":1}
  v408:u64 = const() {"value":44}
  v409:u64 = const() {"value":0}
  v410:u64 = call(v389,v390,v407,v408,v409,v409,v409) {"function":"f2"}
  v411:bool = compare.eq(v410,v409)
  jump b49(v389,v390,v396,v411)
block b49(v398:readbuf,v399:mutbuf,v405:u64,v406:bool)
  branch v406 b50(v398,v399) b51(v398,v399,v405)
block b50(v412:readbuf,v413:mutbuf)
  v428:u64 = const() {"value":0}
  ret(v428)
block b51(v420:readbuf,v421:mutbuf,v427:u64)
  v429:u64 = call(v420,v421) {"function":"f7"}
  v430:u64 = const() {"value":128}
  v431:u64 = const() {"value":16}
  v432:u64 = int.mul.wrap(v427,v431)
  v433:u64 = int.add.wrap(v430,v432)
  v434:usize = int.cast(v433) {"mode":"wrap"}
  v435:u64 = buffer.load.u64.le(v421,v434)
  v436:u64 = call(v420,v429,v435) {"function":"f8"}
  v437:u64 = const() {"value":0}
  v438:bool = compare.eq(v436,v437)
  branch v438 b53(v420,v421,v427,v438) b52(v420,v421,v427)
block b52(v439:readbuf,v440:mutbuf,v446:u64)
  v459:u64 = const() {"value":1}
  v460:u64 = const() {"value":58}
  v461:u64 = const() {"value":0}
  v462:u64 = call(v439,v440,v459,v460,v461,v461,v461) {"function":"f2"}
  v463:bool = compare.eq(v462,v461)
  jump b53(v439,v440,v446,v463)
block b53(v449:readbuf,v450:mutbuf,v456:u64,v458:bool)
  branch v458 b54(v449,v450) b55(v449,v450,v456)
block b54(v464:readbuf,v465:mutbuf)
  v482:u64 = const() {"value":0}
  ret(v482)
block b55(v473:readbuf,v474:mutbuf,v480:u64)
  v483:u64 = call(v473,v474) {"function":"f11"}
  v484:u64 = const() {"value":136}
  v485:u64 = const() {"value":16}
  v486:u64 = int.mul.wrap(v480,v485)
  v487:u64 = int.add.wrap(v484,v486)
  v488:usize = int.cast(v487) {"mode":"wrap"}
  v489:u64 = buffer.load.u64.le(v474,v488)
  v490:bool = compare.ne(v483,v489)
  branch v490 b56(v473,v474) b57(v473,v474,v480)
block b56(v491:readbuf,v492:mutbuf)
  v509:u64 = const() {"value":0}
  ret(v509)
block b57(v500:readbuf,v501:mutbuf,v507:u64)
  v510:u64 = const() {"value":1}
  v511:u64 = int.add.wrap(v507,v510)
  jump b45(v500,v501,v511)
end
fn f13(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  jump b1(v0,v1)
block b1(v2:readbuf,v3:mutbuf)
  v4:u64 = const() {"value":16}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v3,v5)
  v7:u64 = const() {"value":6}
  v8:bool = compare.lt(v6,v7)
  branch v8 b2(v2,v3) b3(v2,v3)
block b2(v9:readbuf,v10:mutbuf)
  v13:u64 = call(v9,v10) {"function":"f7"}
  v14:u64 = const() {"value":1}
  v15:u64 = const() {"value":58}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v9,v10,v14,v15,v16,v16,v16) {"function":"f2"}
  v18:bool = compare.eq(v17,v16)
  branch v18 b4(v9,v10) b5(v9,v10,v13)
block b3(v11:readbuf,v12:mutbuf)
  v67:u64 = const() {"value":0}
  ret(v67)
block b4(v19:readbuf,v20:mutbuf)
  v25:u64 = const() {"value":0}
  ret(v25)
block b5(v22:readbuf,v23:mutbuf,v24:u64)
  v26:u64 = call(v22,v23) {"function":"f11"}
  v27:u64 = call(v22,v23,v24,v26) {"function":"f10"}
  v28:u64 = const() {"value":0}
  v29:bool = compare.eq(v27,v28)
  branch v29 b6(v22,v23) b7(v22,v23)
block b6(v30:readbuf,v31:mutbuf)
  v38:u64 = const() {"value":0}
  ret(v38)
block b7(v34:readbuf,v35:mutbuf)
  v39:u64 = const() {"value":1}
  v40:u64 = const() {"value":41}
  v41:u64 = const() {"value":0}
  v42:u64 = call(v34,v35,v39,v40,v41,v41,v41) {"function":"f2"}
  v43:bool = compare.eq(v42,v39)
  branch v43 b8(v34,v35) b9(v34,v35)
block b8(v44:readbuf,v45:mutbuf)
  v52:u64 = const() {"value":1}
  ret(v52)
block b9(v48:readbuf,v49:mutbuf)
  v53:u64 = const() {"value":1}
  v54:u64 = const() {"value":44}
  v55:u64 = const() {"value":0}
  v56:u64 = call(v48,v49,v53,v54,v55,v55,v55) {"function":"f2"}
  v57:bool = compare.eq(v56,v55)
  branch v57 b10(v48,v49) b1(v48,v49)
block b10(v58:readbuf,v59:mutbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
end
fn f14(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":8}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":3}
  v12:u64 = const() {"value":3700063}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v5,v6,v11,v12,v13,v13,v13) {"function":"f3"}
  ret(v14)
block b2(v8:mutbuf,v9:mutbuf)
  v15:u64 = const() {"value":4}
  v16:u64 = const() {"value":842233183}
  v17:u64 = const() {"value":0}
  v18:u64 = call(v8,v9,v15,v16,v17,v17,v17) {"function":"f3"}
  ret(v18)
end
fn f15(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":5}
  v4:u64 = const() {"value":409975549808}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v1,v2,v3,v4,v5,v5,v5) {"function":"f3"}
  v7:u64 = const() {"value":24}
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v2,v8)
  v10:u64 = call(v0,v1,v2,v9) {"function":"f5"}
  v11:u64 = const() {"value":4}
  v12:u64 = const() {"value":842233183}
  v13:u64 = call(v1,v2,v11,v12,v5,v5,v5) {"function":"f3"}
  ret(v13)
end
fn f16(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":32}
  v4:u64 = const() {"value":3345456959416527208}
  v5:u64 = const() {"value":7022361299818394230}
  v6:u64 = const() {"value":8030604430060120110}
  v7:u64 = const() {"value":2321735549685166695}
  v8:u64 = call(v1,v2,v3,v4,v5,v6,v7) {"function":"f3"}
  v9:u64 = const() {"value":4}
  v10:u64 = const() {"value":1600741985}
  v11:u64 = const() {"value":0}
  v12:u64 = call(v1,v2,v9,v10,v11,v11,v11) {"function":"f3"}
  v13:u64 = const() {"value":40}
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v2,v14)
  v16:u64 = call(v0,v1,v2,v15) {"function":"f5"}
  v17:u64 = const() {"value":5}
  v18:u64 = const() {"value":470021203551}
  v19:u64 = call(v1,v2,v17,v18,v11,v11,v11) {"function":"f3"}
  v20:u64 = const() {"value":48}
  v21:usize = int.cast(v20) {"mode":"wrap"}
  v22:u64 = buffer.load.u64.le(v2,v21)
  jump b1(v0,v1,v2,v22,v11)
block b1(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64,v27:u64)
  v28:bool = compare.lt(v27,v26)
  branch v28 b2(v23,v24,v25,v26,v27) b3(v23,v24,v25,v26)
block b2(v29:readbuf,v30:mutbuf,v31:mutbuf,v32:u64,v33:u64)
  v39:u64 = const() {"value":136}
  v40:u64 = const() {"value":16}
  v41:u64 = int.mul.wrap(v33,v40)
  v42:u64 = int.add.wrap(v39,v41)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u64 = buffer.load.u64.le(v31,v43)
  v45:u64 = call(v30,v31,v44) {"function":"f14"}
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v33,v46)
  jump b1(v29,v30,v31,v32,v47)
block b3(v34:readbuf,v35:mutbuf,v36:mutbuf,v37:u64)
  v48:u64 = const() {"value":3}
  v49:u64 = const() {"value":7304287}
  v50:u64 = const() {"value":0}
  v51:u64 = call(v35,v36,v48,v49,v50,v50,v50) {"function":"f3"}
  v52:u64 = const() {"value":32}
  v53:usize = int.cast(v52) {"mode":"wrap"}
  v54:u64 = buffer.load.u64.le(v36,v53)
  v55:u64 = call(v35,v36,v54) {"function":"f14"}
  v56:u64 = const() {"value":9}
  v57:u64 = const() {"value":8319400234614023434}
  v58:u64 = const() {"value":40}
  v59:u64 = call(v35,v36,v56,v57,v58,v50,v50) {"function":"f3"}
  v60:u64 = call(v34,v35,v36) {"function":"f15"}
  v61:u64 = const() {"value":5}
  v62:u64 = const() {"value":139291134505}
  v63:u64 = call(v35,v36,v61,v62,v50,v50,v50) {"function":"f3"}
  v64:u64 = call(v34,v35,v36) {"function":"f15"}
  v65:u64 = const() {"value":1}
  v66:u64 = call(v35,v36,v65,v58,v50,v50,v50) {"function":"f3"}
  jump b4(v34,v35,v36,v37,v50)
block b4(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64)
  v72:bool = compare.lt(v71,v70)
  branch v72 b5(v67,v68,v69,v70,v71) b6(v67,v68,v69,v70)
block b5(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64)
  v83:u64 = const() {"value":0}
  v84:bool = compare.ne(v77,v83)
  branch v84 b7(v73,v74,v75,v76,v77) b9(v73,v74,v75,v76,v77)
block b6(v78:readbuf,v79:mutbuf,v80:mutbuf,v81:u64)
  v148:u64 = const() {"value":30}
  v149:u64 = const() {"value":3707913987156680745}
  v150:u64 = const() {"value":7162243372371945778}
  v151:u64 = const() {"value":8389754344641688436}
  v152:u64 = const() {"value":11172856756594}
  v153:u64 = call(v79,v80,v148,v149,v150,v151,v152) {"function":"f3"}
  v154:u64 = const() {"value":2909923954836597858}
  v155:u64 = const() {"value":8314046371846564138}
  v156:u64 = const() {"value":2323048382776818283}
  v157:u64 = const() {"value":35684524912483}
  v158:u64 = call(v79,v80,v148,v154,v155,v156,v157) {"function":"f3"}
  v159:u64 = const() {"value":4}
  v160:u64 = const() {"value":171259186}
  v161:u64 = const() {"value":0}
  v162:u64 = call(v79,v80,v159,v160,v161,v161,v161) {"function":"f3"}
  jump b13(v78,v79,v80,v81,v161)
block b7(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64)
  v95:u64 = const() {"value":1}
  v96:u64 = const() {"value":44}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v86,v87,v95,v96,v97,v97,v97) {"function":"f3"}
  jump b9(v85,v86,v87,v88,v89)
block b9(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64)
  v104:u64 = const() {"value":136}
  v105:u64 = const() {"value":16}
  v106:u64 = int.mul.wrap(v103,v105)
  v107:u64 = int.add.wrap(v104,v106)
  v108:usize = int.cast(v107) {"mode":"wrap"}
  v109:u64 = buffer.load.u64.le(v101,v108)
  v110:u64 = const() {"value":8}
  v111:bool = compare.eq(v109,v110)
  branch v111 b10(v99,v100,v101,v102,v103) b11(v99,v100,v101,v102,v103)
block b10(v112:readbuf,v113:mutbuf,v114:mutbuf,v115:u64,v116:u64)
  v122:u64 = const() {"value":2}
  v123:u64 = const() {"value":24417}
  v124:u64 = const() {"value":0}
  v125:u64 = call(v113,v114,v122,v123,v124,v124,v124) {"function":"f3"}
  jump b12(v112,v113,v114,v115,v116)
block b11(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64)
  v126:u64 = const() {"value":2}
  v127:u64 = const() {"value":24438}
  v128:u64 = const() {"value":0}
  v129:u64 = call(v118,v119,v126,v127,v128,v128,v128) {"function":"f3"}
  jump b12(v117,v118,v119,v120,v121)
block b12(v130:readbuf,v131:mutbuf,v132:mutbuf,v133:u64,v134:u64)
  v135:u64 = const() {"value":128}
  v136:u64 = const() {"value":16}
  v137:u64 = int.mul.wrap(v134,v136)
  v138:u64 = int.add.wrap(v135,v137)
  v139:usize = int.cast(v138) {"mode":"wrap"}
  v140:u64 = buffer.load.u64.le(v132,v139)
  v141:u64 = call(v130,v131,v132,v140) {"function":"f5"}
  v142:u64 = const() {"value":4}
  v143:u64 = const() {"value":842233146}
  v144:u64 = const() {"value":0}
  v145:u64 = call(v131,v132,v142,v143,v144,v144,v144) {"function":"f3"}
  v146:u64 = const() {"value":1}
  v147:u64 = int.add.wrap(v134,v146)
  jump b4(v130,v131,v132,v133,v147)
block b13(v163:readbuf,v164:mutbuf,v165:mutbuf,v166:u64,v167:u64)
  v168:bool = compare.lt(v167,v166)
  branch v168 b14(v163,v164,v165,v166,v167) b15(v163,v164,v165)
block b14(v169:readbuf,v170:mutbuf,v171:mutbuf,v172:u64,v173:u64)
  v179:u64 = const() {"value":136}
  v180:u64 = const() {"value":16}
  v181:u64 = int.mul.wrap(v173,v180)
  v182:u64 = int.add.wrap(v179,v181)
  v183:usize = int.cast(v182) {"mode":"wrap"}
  v184:u64 = buffer.load.u64.le(v171,v183)
  v185:u64 = const() {"value":8}
  v186:bool = compare.eq(v184,v185)
  branch v186 b16(v169,v170,v171,v172,v173) b18(v169,v170,v171,v172,v173)
block b15(v174:readbuf,v175:mutbuf,v176:mutbuf)
  v224:u64 = const() {"value":1}
  ret(v224)
block b16(v187:readbuf,v188:mutbuf,v189:mutbuf,v190:u64,v191:u64)
  v197:u64 = const() {"value":128}
  v198:u64 = const() {"value":16}
  v199:u64 = int.mul.wrap(v191,v198)
  v200:u64 = int.add.wrap(v197,v199)
  v201:usize = int.cast(v200) {"mode":"wrap"}
  v202:u64 = buffer.load.u64.le(v189,v201)
  v203:u64 = const() {"value":4}
  v204:u64 = const() {"value":1601576992}
  v205:u64 = const() {"value":0}
  v206:u64 = call(v188,v189,v203,v204,v205,v205,v205) {"function":"f3"}
  v207:u64 = call(v187,v188,v189,v202) {"function":"f5"}
  v208:u64 = const() {"value":17}
  v209:u64 = const() {"value":7070718623462159674}
  v210:u64 = const() {"value":7000956045987050601}
  v211:u64 = const() {"value":95}
  v212:u64 = call(v188,v189,v208,v209,v210,v211,v205) {"function":"f3"}
  v213:u64 = call(v187,v188,v189,v202) {"function":"f5"}
  v214:u64 = const() {"value":7}
  v215:u64 = const() {"value":2860291241110828}
  v216:u64 = call(v188,v189,v214,v215,v205,v205,v205) {"function":"f3"}
  jump b18(v187,v188,v189,v190,v191)
block b18(v217:readbuf,v218:mutbuf,v219:mutbuf,v220:u64,v221:u64)
  v222:u64 = const() {"value":1}
  v223:u64 = int.add.wrap(v221,v222)
  jump b13(v217,v218,v219,v220,v223)
end
fn f17(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":56}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  v5:u64 = const() {"value":1}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v6)
block b1(v7:readbuf,v8:mutbuf)
  v13:u64 = const() {"value":17}
  v14:u64 = const() {"value":2317427963876765539}
  v15:u64 = const() {"value":2478516278289375867}
  v16:u64 = const() {"value":58}
  v17:u64 = const() {"value":0}
  v18:u64 = call(v7,v8,v13,v14,v15,v16,v17) {"function":"f2"}
  v19:u64 = const() {"value":1}
  v20:bool = compare.eq(v18,v19)
  jump b2(v7,v8,v20)
block b2(v10:readbuf,v11:mutbuf,v12:bool)
  branch v12 b3(v10,v11) b4(v10,v11)
block b3(v21:readbuf,v22:mutbuf)
  v25:u64 = const() {"value":1}
  ret(v25)
block b4(v23:readbuf,v24:mutbuf)
  v26:u64 = const() {"value":56}
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u64 = buffer.load.u64.le(v24,v27)
  v29:u64 = const() {"value":2}
  v30:bool = compare.eq(v28,v29)
  branch v30 b5(v23,v24) b6(v23,v24,v30)
block b5(v31:readbuf,v32:mutbuf)
  v37:u64 = const() {"value":6}
  v38:u64 = const() {"value":35684524912483}
  v39:u64 = const() {"value":0}
  v40:u64 = call(v31,v32,v37,v38,v39,v39,v39) {"function":"f2"}
  v41:u64 = const() {"value":1}
  v42:bool = compare.eq(v40,v41)
  jump b6(v31,v32,v42)
block b6(v34:readbuf,v35:mutbuf,v36:bool)
  branch v36 b7(v34,v35) b8(v34,v35)
block b7(v43:readbuf,v44:mutbuf)
  v47:u64 = const() {"value":1}
  ret(v47)
block b8(v45:readbuf,v46:mutbuf)
  v48:u64 = const() {"value":13}
  v49:u64 = const() {"value":3342907191969738345}
  v50:u64 = const() {"value":173684126327}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v45,v46,v48,v49,v50,v51,v51) {"function":"f2"}
  v53:u64 = const() {"value":1}
  v54:bool = compare.eq(v52,v53)
  branch v54 b9(v45,v46) b10(v45,v46)
block b9(v55:readbuf,v56:mutbuf)
  v59:u64 = const() {"value":2}
  ret(v59)
block b10(v57:readbuf,v58:mutbuf)
  v60:u64 = const() {"value":13}
  v61:u64 = const() {"value":3342363011023400553}
  v62:u64 = const() {"value":173684126327}
  v63:u64 = const() {"value":0}
  v64:u64 = call(v57,v58,v60,v61,v62,v63,v63) {"function":"f2"}
  v65:u64 = const() {"value":1}
  v66:bool = compare.eq(v64,v65)
  branch v66 b11(v57,v58) b12(v57,v58)
block b11(v67:readbuf,v68:mutbuf)
  v71:u64 = const() {"value":3}
  ret(v71)
block b12(v69:readbuf,v70:mutbuf)
  v72:u64 = const() {"value":13}
  v73:u64 = const() {"value":3345177735020703337}
  v74:u64 = const() {"value":173684126327}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v69,v70,v72,v73,v74,v75,v75) {"function":"f2"}
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v76,v77)
  branch v78 b13(v69,v70) b14(v69,v70)
block b13(v79:readbuf,v80:mutbuf)
  v83:u64 = const() {"value":4}
  ret(v83)
block b14(v81:readbuf,v82:mutbuf)
  v84:u64 = const() {"value":8}
  v85:u64 = const() {"value":2910572622858447202}
  v86:u64 = const() {"value":0}
  v87:u64 = call(v81,v82,v84,v85,v86,v86,v86) {"function":"f2"}
  v88:u64 = const() {"value":1}
  v89:bool = compare.eq(v87,v88)
  branch v89 b15(v81,v82) b16(v81,v82)
block b15(v90:readbuf,v91:mutbuf)
  v94:u64 = const() {"value":5}
  ret(v94)
block b16(v92:readbuf,v93:mutbuf)
  v95:u64 = const() {"value":7}
  v96:u64 = const() {"value":11384820914743650}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v92,v93,v95,v96,v97,v97,v97) {"function":"f2"}
  v99:u64 = const() {"value":1}
  v100:bool = compare.eq(v98,v99)
  branch v100 b17(v92,v93) b18(v92,v93)
block b17(v101:readbuf,v102:mutbuf)
  v105:u64 = const() {"value":6}
  ret(v105)
block b18(v103:readbuf,v104:mutbuf)
  v106:u64 = const() {"value":8}
  v107:u64 = const() {"value":2914514470828271970}
  v108:u64 = const() {"value":0}
  v109:u64 = call(v103,v104,v106,v107,v108,v108,v108) {"function":"f2"}
  v110:u64 = const() {"value":1}
  v111:bool = compare.eq(v109,v110)
  branch v111 b19(v103,v104) b20(v103,v104)
block b19(v112:readbuf,v113:mutbuf)
  v116:u64 = const() {"value":7}
  ret(v116)
block b20(v114:readbuf,v115:mutbuf)
  v117:u64 = const() {"value":11}
  v118:u64 = const() {"value":3343204061216075619}
  v119:u64 = const() {"value":2651244}
  v120:u64 = const() {"value":0}
  v121:u64 = call(v114,v115,v117,v118,v119,v120,v120) {"function":"f2"}
  v122:u64 = const() {"value":1}
  v123:bool = compare.eq(v121,v122)
  branch v123 b21(v114,v115) b22(v114,v115)
block b21(v124:readbuf,v125:mutbuf)
  v128:u64 = const() {"value":8}
  ret(v128)
block b22(v126:readbuf,v127:mutbuf)
  v129:u64 = const() {"value":11}
  v130:u64 = const() {"value":3343204061216075619}
  v131:u64 = const() {"value":2647404}
  v132:u64 = const() {"value":0}
  v133:u64 = call(v126,v127,v129,v130,v131,v132,v132) {"function":"f2"}
  v134:u64 = const() {"value":1}
  v135:bool = compare.eq(v133,v134)
  branch v135 b23(v126,v127) b24(v126,v127)
block b23(v136:readbuf,v137:mutbuf)
  v140:u64 = const() {"value":9}
  ret(v140)
block b24(v138:readbuf,v139:mutbuf)
  v141:u64 = const() {"value":11}
  v142:u64 = const() {"value":3343204061216075619}
  v143:u64 = const() {"value":2651239}
  v144:u64 = const() {"value":0}
  v145:u64 = call(v138,v139,v141,v142,v143,v144,v144) {"function":"f2"}
  v146:u64 = const() {"value":1}
  v147:bool = compare.eq(v145,v146)
  branch v147 b25(v138,v139) b26(v138,v139)
block b25(v148:readbuf,v149:mutbuf)
  v152:u64 = const() {"value":10}
  ret(v152)
block b26(v150:readbuf,v151:mutbuf)
  v153:u64 = const() {"value":11}
  v154:u64 = const() {"value":3343204061216075619}
  v155:u64 = const() {"value":2647399}
  v156:u64 = const() {"value":0}
  v157:u64 = call(v150,v151,v153,v154,v155,v156,v156) {"function":"f2"}
  v158:u64 = const() {"value":1}
  v159:bool = compare.eq(v157,v158)
  branch v159 b27(v150,v151) b28(v150,v151)
block b27(v160:readbuf,v161:mutbuf)
  v164:u64 = const() {"value":11}
  ret(v164)
block b28(v162:readbuf,v163:mutbuf)
  v165:u64 = const() {"value":11}
  v166:u64 = const() {"value":3343204061216075619}
  v167:u64 = const() {"value":2650469}
  v168:u64 = const() {"value":0}
  v169:u64 = call(v162,v163,v165,v166,v167,v168,v168) {"function":"f2"}
  v170:u64 = const() {"value":1}
  v171:bool = compare.eq(v169,v170)
  branch v171 b29(v162,v163) b30(v162,v163)
block b29(v172:readbuf,v173:mutbuf)
  v176:u64 = const() {"value":12}
  ret(v176)
block b30(v174:readbuf,v175:mutbuf)
  v177:u64 = const() {"value":11}
  v178:u64 = const() {"value":3343204061216075619}
  v179:u64 = const() {"value":2647406}
  v180:u64 = const() {"value":0}
  v181:u64 = call(v174,v175,v177,v178,v179,v180,v180) {"function":"f2"}
  v182:u64 = const() {"value":1}
  v183:bool = compare.eq(v181,v182)
  branch v183 b31(v174,v175) b32(v174,v175)
block b31(v184:readbuf,v185:mutbuf)
  v188:u64 = const() {"value":13}
  ret(v188)
block b32(v186:readbuf,v187:mutbuf)
  v189:u64 = const() {"value":7}
  v190:u64 = const() {"value":11386969320613235}
  v191:u64 = const() {"value":0}
  v192:u64 = call(v186,v187,v189,v190,v191,v191,v191) {"function":"f2"}
  v193:u64 = const() {"value":1}
  v194:bool = compare.eq(v192,v193)
  v195:u64 = const() {"value":14}
  v196:u64 = select(v194,v195,v191)
  ret(v196)
end
fn f18(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":2}
  v4:u64 = const() {"value":8224}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v2,v3,v4,v5,v5,v5) {"function":"f2"}
  v7:bool = compare.eq(v6,v5)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf,v10:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf)
  v15:u64 = call(v11,v13) {"function":"f7"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  branch v17 b4(v11,v12,v13,v15,v17) b3(v11,v12,v13,v15)
block b3(v18:readbuf,v19:mutbuf,v20:mutbuf,v21:u64)
  v28:u64 = const() {"value":1}
  v29:u64 = const() {"value":58}
  v30:u64 = const() {"value":0}
  v31:u64 = call(v18,v20,v28,v29,v30,v30,v30) {"function":"f2"}
  v32:bool = compare.eq(v31,v30)
  jump b4(v18,v19,v20,v21,v32)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64,v27:bool)
  branch v27 b5(v23,v24,v25) b6(v23,v24,v25,v26)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
block b6(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64)
  v42:u64 = call(v37,v39) {"function":"f11"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b7(v37,v38,v39,v40,v42) b8(v37,v38,v39,v40,v42,v44)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf,v48:u64,v49:u64)
  v57:u64 = const() {"value":4}
  v58:u64 = const() {"value":1819242338}
  v59:u64 = const() {"value":0}
  v60:u64 = call(v45,v47,v57,v58,v59,v59,v59) {"function":"f2"}
  v61:u64 = const() {"value":1}
  v62:bool = compare.eq(v60,v61)
  jump b8(v45,v46,v47,v48,v49,v62)
block b8(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64,v55:u64,v56:bool)
  v63:u64 = const() {"value":1}
  v64:u64 = select(v56,v63,v55)
  v65:u64 = const() {"value":0}
  v66:bool = compare.eq(v64,v65)
  branch v66 b10(v51,v52,v53,v54,v64,v66) b9(v51,v52,v53,v54,v64)
block b9(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64)
  v79:u64 = const() {"value":3}
  v80:u64 = const() {"value":2112800}
  v81:u64 = const() {"value":0}
  v82:u64 = call(v67,v69,v79,v80,v81,v81,v81) {"function":"f2"}
  v83:bool = compare.eq(v82,v81)
  jump b10(v67,v68,v69,v70,v71,v83)
block b10(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:bool)
  branch v78 b11(v73,v74,v75) b12(v73,v74,v75,v76,v77)
block b11(v84:readbuf,v85:mutbuf,v86:mutbuf)
  v94:u64 = const() {"value":0}
  ret(v94)
block b12(v89:readbuf,v90:mutbuf,v91:mutbuf,v92:u64,v93:u64)
  v95:u64 = const() {"value":0}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u64 = buffer.load.u64.le(v91,v96)
  v98:u64 = call(v89,v91) {"function":"f17"}
  v99:bool = compare.eq(v98,v95)
  branch v99 b13(v89,v90,v91) b14(v89,v90,v91,v92,v93,v97,v98)
block b13(v100:readbuf,v101:mutbuf,v102:mutbuf)
  v114:u64 = const() {"value":0}
  ret(v114)
block b14(v107:readbuf,v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v113:u64)
  v115:u64 = const() {"value":8}
  v116:bool = compare.eq(v111,v115)
  v117:u64 = const() {"value":2}
  v118:bool = compare.ge(v113,v117)
  v119:bool = bool.and(v116,v118)
  v120:u64 = const() {"value":4}
  v121:bool = compare.le(v113,v120)
  v122:bool = bool.and(v119,v121)
  branch v122 b15(v107,v108,v109,v110,v111,v112,v113,v122) b16(v107,v108,v109,v110,v111,v112,v113,v122)
block b15(v123:readbuf,v124:mutbuf,v125:mutbuf,v126:u64,v127:u64,v128:u64,v129:u64,v130:bool)
  v139:u64 = const() {"value":4}
  v140:u64 = const() {"value":1601445920}
  v141:u64 = const() {"value":0}
  v142:u64 = call(v124,v125,v139,v140,v141,v141,v141) {"function":"f3"}
  jump b17(v123,v124,v125,v126,v127,v128,v129,v130)
block b16(v131:readbuf,v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:u64,v138:bool)
  v143:u64 = const() {"value":4}
  v144:u64 = const() {"value":1601576992}
  v145:u64 = const() {"value":0}
  v146:u64 = call(v132,v133,v143,v144,v145,v145,v145) {"function":"f3"}
  jump b17(v131,v132,v133,v134,v135,v136,v137,v138)
block b17(v147:readbuf,v148:mutbuf,v149:mutbuf,v150:u64,v151:u64,v152:u64,v153:u64,v154:bool)
  v155:u64 = call(v147,v148,v149,v150) {"function":"f5"}
  v156:u64 = const() {"value":1}
  v157:bool = compare.eq(v151,v156)
  branch v157 b18(v147,v148,v149,v150,v151,v152,v153,v154) b19(v147,v148,v149,v150,v151,v152,v153,v154)
block b18(v158:readbuf,v159:mutbuf,v160:mutbuf,v161:u64,v162:u64,v163:u64,v164:u64,v165:bool)
  v174:u64 = const() {"value":8}
  v175:u64 = const() {"value":2323048632891171386}
  v176:u64 = const() {"value":0}
  v177:u64 = call(v159,v160,v174,v175,v176,v176,v176) {"function":"f3"}
  jump b20(v158,v159,v160,v161,v162,v163,v164,v165)
block b19(v166:readbuf,v167:mutbuf,v168:mutbuf,v169:u64,v170:u64,v171:u64,v172:u64,v173:bool)
  v178:u64 = const() {"value":7}
  v179:u64 = const() {"value":9074407745221946}
  v180:u64 = const() {"value":0}
  v181:u64 = call(v167,v168,v178,v179,v180,v180,v180) {"function":"f3"}
  jump b20(v166,v167,v168,v169,v170,v171,v172,v173)
block b20(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v186:u64,v187:u64,v188:u64,v189:bool)
  v190:u64 = const() {"value":1}
  v191:bool = compare.eq(v188,v190)
  branch v191 b21(v182,v183,v184,v185,v186,v189) b22(v182,v183,v184,v185,v186,v187,v188,v189)
block b21(v192:readbuf,v193:mutbuf,v194:mutbuf,v195:u64,v196:u64,v199:bool)
  v208:u64 = const() {"value":6}
  v209:u64 = const() {"value":35684524912483}
  v210:u64 = const() {"value":0}
  v211:u64 = call(v193,v194,v208,v209,v210,v210,v210) {"function":"f3"}
  v212:u64 = call(v192,v193,v194,v196) {"function":"f19"}
  v213:bool = compare.eq(v212,v210)
  branch v213 b23(v192,v193,v194) b24(v192,v193,v194,v195,v196,v199)
block b22(v200:readbuf,v201:mutbuf,v202:mutbuf,v203:u64,v204:u64,v205:u64,v206:u64,v207:bool)
  v276:u64 = const() {"value":0}
  v277:usize = int.cast(v276) {"mode":"wrap"}
  v278:u64 = buffer.load.u64.le(v202,v277)
  v279:u64 = int.sub.wrap(v278,v205)
  v280:u64 = call(v200,v201,v202,v205,v279) {"function":"f4"}
  v281:u64 = call(v200,v201,v202,v204,v206) {"function":"f21"}
  v282:bool = compare.eq(v281,v276)
  branch v282 b29(v200,v201,v202) b31(v200,v201,v202,v203,v204,v207)
block b23(v214:readbuf,v215:mutbuf,v216:mutbuf)
  v230:u64 = const() {"value":0}
  ret(v230)
block b24(v222:readbuf,v223:mutbuf,v224:mutbuf,v225:u64,v226:u64,v229:bool)
  v231:u64 = const() {"value":56}
  v232:usize = int.cast(v231) {"mode":"wrap"}
  v233:u64 = buffer.load.u64.le(v224,v232)
  v234:u64 = const() {"value":1}
  v235:bool = compare.eq(v233,v234)
  branch v235 b25(v222,v223,v224,v225,v226,v229) b26(v222,v223,v224,v225,v226,v229,v235)
block b25(v236:readbuf,v237:mutbuf,v238:mutbuf,v239:u64,v240:u64,v243:bool)
  v254:u64 = const() {"value":1}
  v255:u64 = const() {"value":125}
  v256:u64 = const() {"value":0}
  v257:u64 = call(v236,v238,v254,v255,v256,v256,v256) {"function":"f2"}
  v258:bool = compare.eq(v257,v256)
  jump b26(v236,v237,v238,v239,v240,v243,v258)
block b26(v245:readbuf,v246:mutbuf,v247:mutbuf,v248:u64,v249:u64,v252:bool,v253:bool)
  branch v253 b27(v245,v246,v247) b31(v245,v246,v247,v248,v249,v252)
block b27(v259:readbuf,v260:mutbuf,v261:mutbuf)
  v275:u64 = const() {"value":0}
  ret(v275)
block b29(v283:readbuf,v284:mutbuf,v285:mutbuf)
  v299:u64 = const() {"value":0}
  ret(v299)
block b31(v300:readbuf,v301:mutbuf,v302:mutbuf,v303:u64,v304:u64,v307:bool)
  v308:u64 = const() {"value":1}
  v309:u64 = const() {"value":10}
  v310:u64 = const() {"value":0}
  v311:u64 = call(v300,v302,v308,v309,v310,v310,v310) {"function":"f2"}
  v312:bool = compare.eq(v311,v310)
  branch v312 b33(v300,v301,v302,v303,v307,v312) b32(v300,v301,v302,v303,v304,v307)
block b32(v313:readbuf,v314:mutbuf,v315:mutbuf,v316:u64,v317:u64,v320:bool)
  v331:u64 = call(v313,v315,v316,v317) {"function":"f10"}
  v332:u64 = const() {"value":0}
  v333:bool = compare.eq(v331,v332)
  jump b33(v313,v314,v315,v316,v320,v333)
block b33(v322:readbuf,v323:mutbuf,v324:mutbuf,v325:u64,v329:bool,v330:bool)
  branch v330 b34(v322,v323,v324) b35(v322,v323,v324,v325,v329)
block b34(v334:readbuf,v335:mutbuf,v336:mutbuf)
  v350:u64 = const() {"value":0}
  ret(v350)
block b35(v342:readbuf,v343:mutbuf,v344:mutbuf,v345:u64,v349:bool)
  v351:u64 = const() {"value":1}
  v352:u64 = const() {"value":10}
  v353:u64 = const() {"value":0}
  v354:u64 = call(v343,v344,v351,v352,v353,v353,v353) {"function":"f3"}
  branch v349 b36(v342,v343,v344,v345) b38(v342,v343,v344)
block b36(v355:readbuf,v356:mutbuf,v357:mutbuf,v358:u64)
  v371:u64 = const() {"value":4}
  v372:u64 = const() {"value":1601576992}
  v373:u64 = const() {"value":0}
  v374:u64 = call(v356,v357,v371,v372,v373,v373,v373) {"function":"f3"}
  v375:u64 = call(v355,v356,v357,v358) {"function":"f5"}
  v376:u64 = const() {"value":17}
  v377:u64 = const() {"value":7070718623462159674}
  v378:u64 = const() {"value":8370050332707681385}
  v379:u64 = const() {"value":95}
  v380:u64 = call(v356,v357,v376,v377,v378,v379,v373) {"function":"f3"}
  v381:u64 = call(v355,v356,v357,v358) {"function":"f5"}
  v382:u64 = const() {"value":7}
  v383:u64 = const() {"value":2860291241110828}
  v384:u64 = call(v356,v357,v382,v383,v373,v373,v373) {"function":"f3"}
  jump b38(v355,v356,v357)
block b38(v385:readbuf,v386:mutbuf,v387:mutbuf)
  v393:u64 = const() {"value":1}
  ret(v393)
end
fn f19(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":0}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v2,v5)
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v3,v7)
  branch v8 b2(v0,v1,v2,v3,v6,v8) b1(v0,v1,v2,v3,v6)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u64,v13:u64)
  v21:usize = buffer.len(v9)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:bool = compare.ge(v13,v22)
  jump b2(v9,v10,v11,v12,v13,v23)
block b2(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:bool)
  branch v20 b3(v15,v16,v17) b4(v15,v16,v17,v18,v19)
block b3(v24:readbuf,v25:mutbuf,v26:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b4(v29:readbuf,v30:mutbuf,v31:mutbuf,v32:u64,v33:u64)
  v35:u64 = const() {"value":0}
  jump b5(v29,v30,v31,v32,v33,v33,v35)
block b5(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v43:usize = buffer.len(v36)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:bool = compare.lt(v41,v44)
  branch v45 b6(v36,v37,v38,v39,v40,v41,v42) b7(v36,v37,v38,v39,v40,v41,v42,v45)
block b6(v46:readbuf,v47:mutbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64)
  v62:usize = int.cast(v51) {"mode":"wrap"}
  v63:u8 = buffer.load(v46,v62)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:u64 = const() {"value":48}
  v66:bool = compare.ge(v64,v65)
  jump b7(v46,v47,v48,v49,v50,v51,v52,v66)
block b7(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:bool)
  branch v61 b8(v54,v55,v56,v57,v58,v59,v60) b9(v54,v55,v56,v57,v58,v59,v60,v61)
block b8(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64)
  v83:usize = int.cast(v72) {"mode":"wrap"}
  v84:u8 = buffer.load(v67,v83)
  v85:u64 = int.cast(v84) {"mode":"wrap"}
  v86:u64 = const() {"value":57}
  v87:bool = compare.le(v85,v86)
  jump b9(v67,v68,v69,v70,v71,v72,v73,v87)
block b9(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64,v81:u64,v82:bool)
  branch v82 b10(v75,v76,v77,v78,v79,v80,v81) b11(v75,v76,v77,v79,v80)
block b10(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v92:u64,v93:u64,v94:u64)
  v102:u64 = const() {"value":10}
  v103:u64 = int.mul.wrap(v102,v94)
  v104:usize = int.cast(v93) {"mode":"wrap"}
  v105:u8 = buffer.load(v88,v104)
  v106:u64 = int.cast(v105) {"mode":"wrap"}
  v107:u64 = int.add.wrap(v103,v106)
  v108:u64 = const() {"value":48}
  v109:u64 = int.sub.wrap(v107,v108)
  v110:u64 = const() {"value":4294967295}
  v111:bool = compare.gt(v109,v110)
  v112:u64 = const() {"value":8}
  v113:bool = compare.eq(v91,v112)
  v114:u64 = const() {"value":255}
  v115:bool = compare.gt(v109,v114)
  v116:bool = bool.and(v113,v115)
  v117:bool = bool.or(v111,v116)
  branch v117 b12(v88,v89,v90) b13(v88,v89,v90,v91,v92,v93,v109)
block b11(v95:readbuf,v96:mutbuf,v97:mutbuf,v99:u64,v100:u64)
  v135:bool = compare.eq(v100,v99)
  branch v135 b15(v95,v96,v97,v99,v100,v135) b14(v95,v96,v97,v99,v100)
block b12(v118:readbuf,v119:mutbuf,v120:mutbuf)
  v132:u64 = const() {"value":0}
  ret(v132)
block b13(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64,v131:u64)
  v133:u64 = const() {"value":1}
  v134:u64 = int.add.wrap(v130,v133)
  jump b5(v125,v126,v127,v128,v129,v134,v131)
block b14(v136:readbuf,v137:mutbuf,v138:mutbuf,v140:u64,v141:u64)
  v152:u64 = int.sub.wrap(v141,v140)
  v153:u64 = const() {"value":1}
  v154:bool = compare.gt(v152,v153)
  branch v154 b16(v136,v137,v138,v140,v141) b15(v136,v137,v138,v140,v141,v154)
block b15(v144:readbuf,v145:mutbuf,v146:mutbuf,v148:u64,v149:u64,v151:bool)
  branch v151 b18(v144,v145,v146) b19(v144,v145,v146,v148,v149)
block b16(v155:readbuf,v156:mutbuf,v157:mutbuf,v159:u64,v160:u64)
  v173:usize = int.cast(v159) {"mode":"wrap"}
  v174:u8 = buffer.load(v155,v173)
  v175:u64 = int.cast(v174) {"mode":"wrap"}
  v176:u64 = const() {"value":48}
  v177:bool = compare.eq(v175,v176)
  jump b15(v155,v156,v157,v159,v160,v177)
block b18(v178:readbuf,v179:mutbuf,v180:mutbuf)
  v192:u64 = const() {"value":0}
  ret(v192)
block b19(v185:readbuf,v186:mutbuf,v187:mutbuf,v189:u64,v190:u64)
  v193:u64 = const() {"value":0}
  v194:usize = int.cast(v193) {"mode":"wrap"}
  _ = buffer.store.u64.le(v187,v194,v190)
  v195:u64 = int.sub.wrap(v190,v189)
  v196:u64 = call(v185,v186,v187,v189,v195) {"function":"f4"}
  ret(v196)
end
fn f20(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = call(v0,v2) {"function":"f7"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1,v2) b2(v0,v1,v2,v3)
block b1(v6:readbuf,v7:mutbuf,v8:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf,v13:u64)
  v15:u64 = const() {"value":2}
  v16:u64 = const() {"value":24438}
  v17:u64 = const() {"value":0}
  v18:u64 = call(v11,v12,v15,v16,v17,v17,v17) {"function":"f3"}
  v19:u64 = call(v10,v11,v12,v13) {"function":"f5"}
  v20:u64 = call(v10,v12,v13) {"function":"f9"}
  ret(v20)
end
fn f21(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":14}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1,v2,v3,v4) b7(v0,v1,v2,v3,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64,v11:u64)
  v17:u64 = call(v7,v8,v9) {"function":"f20"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.ne(v17,v18)
  branch v19 b4(v7,v8,v9,v10,v11,v19) b3(v7,v8,v9,v10,v11)
block b3(v20:readbuf,v21:mutbuf,v22:mutbuf,v23:u64,v24:u64)
  v32:u64 = const() {"value":1}
  v33:u64 = const() {"value":44}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v20,v22,v32,v33,v34,v34,v34) {"function":"f2"}
  v36:bool = compare.eq(v35,v34)
  jump b4(v20,v21,v22,v23,v24,v36)
block b4(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64,v30:u64,v31:bool)
  branch v31 b5(v26,v27,v28) b6(v26,v27,v28,v29,v30)
block b5(v37:readbuf,v38:mutbuf,v39:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
block b6(v42:readbuf,v43:mutbuf,v44:mutbuf,v45:u64,v46:u64)
  v48:u64 = const() {"value":1}
  v49:u64 = const() {"value":44}
  v50:u64 = const() {"value":0}
  v51:u64 = call(v43,v44,v48,v49,v50,v50,v50) {"function":"f3"}
  jump b7(v42,v43,v44,v45,v46)
block b7(v52:readbuf,v53:mutbuf,v54:mutbuf,v55:u64,v56:u64)
  v57:u64 = call(v52,v53,v54) {"function":"f20"}
  v58:u64 = const() {"value":8}
  v59:bool = compare.lt(v57,v58)
  branch v59 b9(v52,v53,v54,v55,v56,v57,v59) b8(v52,v53,v54,v55,v56,v57)
block b8(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64)
  v74:u64 = const() {"value":1}
  v75:u64 = const() {"value":44}
  v76:u64 = const() {"value":0}
  v77:u64 = call(v60,v62,v74,v75,v76,v76,v76) {"function":"f2"}
  v78:bool = compare.eq(v77,v76)
  jump b9(v60,v61,v62,v63,v64,v65,v78)
block b9(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:bool)
  branch v73 b10(v67,v68,v69) b11(v67,v68,v69,v70,v71,v72)
block b10(v79:readbuf,v80:mutbuf,v81:mutbuf)
  v91:u64 = const() {"value":0}
  ret(v91)
block b11(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64)
  v92:u64 = const() {"value":1}
  v93:u64 = const() {"value":44}
  v94:u64 = const() {"value":0}
  v95:u64 = call(v86,v87,v92,v93,v94,v94,v94) {"function":"f3"}
  v96:u64 = call(v85,v86,v87) {"function":"f20"}
  v97:bool = compare.ne(v90,v96)
  branch v97 b13(v85,v86,v87,v88,v89,v90,v97) b12(v85,v86,v87,v88,v89,v90)
block b12(v98:readbuf,v99:mutbuf,v100:mutbuf,v101:u64,v102:u64,v103:u64)
  v114:u64 = const() {"value":1}
  v115:u64 = const() {"value":41}
  v116:u64 = const() {"value":0}
  v117:u64 = call(v98,v100,v114,v115,v116,v116,v116) {"function":"f2"}
  v118:bool = compare.eq(v117,v116)
  jump b13(v98,v99,v100,v101,v102,v103,v118)
block b13(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64,v110:u64,v111:u64,v113:bool)
  branch v113 b14(v106,v107,v108) b15(v106,v107,v108,v109,v110,v111)
block b14(v119:readbuf,v120:mutbuf,v121:mutbuf)
  v133:u64 = const() {"value":0}
  ret(v133)
block b15(v126:readbuf,v127:mutbuf,v128:mutbuf,v129:u64,v130:u64,v131:u64)
  v134:u64 = const() {"value":1}
  v135:u64 = const() {"value":41}
  v136:u64 = const() {"value":0}
  v137:u64 = call(v127,v128,v134,v135,v136,v136,v136) {"function":"f3"}
  v138:u64 = const() {"value":8}
  v139:bool = compare.ge(v130,v138)
  v140:u64 = const() {"value":13}
  v141:bool = compare.le(v130,v140)
  v142:bool = bool.and(v139,v141)
  branch v142 b16(v126,v127,v128,v129) b17(v126,v127,v128,v129,v131)
block b16(v143:readbuf,v144:mutbuf,v145:mutbuf,v146:u64)
  v157:u64 = const() {"value":1}
  v158:bool = compare.ne(v146,v157)
  branch v158 b18(v143,v144,v145) b22(v143,v144,v145)
block b17(v150:readbuf,v151:mutbuf,v152:mutbuf,v153:u64,v155:u64)
  v174:bool = compare.ne(v153,v155)
  branch v174 b20(v150,v151,v152) b22(v150,v151,v152)
block b18(v159:readbuf,v160:mutbuf,v161:mutbuf)
  v173:u64 = const() {"value":0}
  ret(v173)
block b20(v175:readbuf,v176:mutbuf,v177:mutbuf)
  v189:u64 = const() {"value":0}
  ret(v189)
block b22(v190:readbuf,v191:mutbuf,v192:mutbuf)
  v197:u64 = const() {"value":1}
  ret(v197)
end
