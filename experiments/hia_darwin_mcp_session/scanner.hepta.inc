hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":65536}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":262146}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v21)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":32}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967295}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":0}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v36,v40)
  v42:u64 = const() {"value":8}
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u64 = buffer.load.u64.le(v36,v43)
  v45:u64 = const() {"value":16}
  v46:usize = int.cast(v45) {"mode":"wrap"}
  v47:u64 = buffer.load.u64.le(v36,v46)
  v48:usize = buffer.len(v34)
  v49:u64 = int.cast(v48) {"mode":"wrap"}
  v50:bool = compare.gt(v41,v49)
  branch v50 b8(v34,v35,v36,v41,v44,v47,v50) b7(v34,v35,v36,v41,v44,v47)
block b7(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64,v55:u64,v56:u64)
  v65:u64 = const() {"value":262145}
  v66:bool = compare.gt(v55,v65)
  jump b8(v51,v52,v53,v54,v55,v56,v66)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:bool)
  branch v64 b10(v58,v59,v60,v61,v62,v63,v64) b9(v58,v59,v60,v61,v62,v63)
block b9(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64)
  v81:u64 = const() {"value":2}
  v82:bool = compare.gt(v72,v81)
  jump b10(v67,v68,v69,v70,v71,v72,v82)
block b10(v74:readbuf,v75:mutbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:bool)
  branch v80 b12(v74,v75,v76,v77,v78,v79,v80) b11(v74,v75,v76,v77,v78,v79)
block b11(v83:readbuf,v84:mutbuf,v85:mutbuf,v86:u64,v87:u64,v88:u64)
  v97:u64 = const() {"value":24}
  v98:usize = int.cast(v97) {"mode":"wrap"}
  v99:u64 = buffer.load.u64.le(v85,v98)
  v100:u64 = const() {"value":0}
  v101:bool = compare.ne(v99,v100)
  jump b12(v83,v84,v85,v86,v87,v88,v101)
block b12(v90:readbuf,v91:mutbuf,v92:mutbuf,v93:u64,v94:u64,v95:u64,v96:bool)
  branch v96 b13(v90,v91,v92) b14(v90,v91,v92,v93,v94,v95)
block b13(v102:readbuf,v103:mutbuf,v104:mutbuf)
  v114:u64 = const() {"value":4294967295}
  v115:u32 = int.cast(v114) {"mode":"wrap"}
  ret(v115)
block b14(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64)
  v116:u64 = const() {"value":0}
  v117:bool = compare.eq(v112,v116)
  branch v117 b15(v108,v109,v110,v111,v113) b18(v108,v109,v110,v111,v112)
block b15(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v123:u64)
  v130:u64 = const() {"value":0}
  v131:usize = int.cast(v130) {"mode":"wrap"}
  v132:u8 = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store(v119,v131,v132)
  v133:u64 = const() {"value":1}
  jump b18(v118,v119,v120,v121,v133)
block b18(v140:readbuf,v141:mutbuf,v142:mutbuf,v143:u64,v144:u64)
  v146:usize = buffer.len(v140)
  v147:u64 = int.cast(v146) {"mode":"wrap"}
  v148:bool = compare.lt(v143,v147)
  branch v148 b19(v140,v141,v142,v143,v144) b20(v140,v141,v142,v144)
block b19(v149:readbuf,v150:mutbuf,v151:mutbuf,v152:u64,v153:u64)
  v161:usize = int.cast(v152) {"mode":"wrap"}
  v162:u8 = buffer.load(v149,v161)
  v163:u64 = int.cast(v162) {"mode":"wrap"}
  v164:u64 = const() {"value":1}
  v165:u64 = int.add.wrap(v152,v164)
  v166:usize = int.cast(v153) {"mode":"wrap"}
  v167:u8 = int.cast(v163) {"mode":"wrap"}
  _ = buffer.store(v150,v166,v167)
  v168:u64 = int.add.wrap(v153,v164)
  v169:u64 = const() {"value":10}
  v170:bool = compare.eq(v163,v169)
  v171:u64 = const() {"value":262146}
  v172:bool = compare.eq(v168,v171)
  v173:bool = bool.or(v170,v172)
  branch v173 b21(v149,v150,v151,v165,v168) b18(v149,v150,v151,v165,v168)
block b20(v155:readbuf,v156:mutbuf,v157:mutbuf,v159:u64)
  v219:usize = buffer.len(v155)
  v220:u64 = int.cast(v219) {"mode":"wrap"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  branch v222 b26(v155,v156,v157,v159) b27(v155,v156,v157,v159)
block b21(v174:readbuf,v175:mutbuf,v176:mutbuf,v177:u64,v178:u64)
  v188:u64 = const() {"value":0}
  v189:usize = int.cast(v188) {"mode":"wrap"}
  _ = buffer.store.u64.le(v176,v189,v177)
  v190:u64 = const() {"value":8}
  v191:usize = int.cast(v190) {"mode":"wrap"}
  _ = buffer.store.u64.le(v176,v191,v188)
  v192:u64 = const() {"value":262146}
  v193:bool = compare.eq(v178,v192)
  branch v193 b23(v174,v175,v176,v178) b25(v174,v175,v176,v178)
block b23(v194:readbuf,v195:mutbuf,v196:mutbuf,v198:u64)
  v208:u64 = const() {"value":24}
  v209:u64 = const() {"value":1}
  v210:usize = int.cast(v208) {"mode":"wrap"}
  _ = buffer.store.u64.le(v196,v210,v209)
  jump b25(v194,v195,v196,v198)
block b25(v211:readbuf,v212:mutbuf,v213:mutbuf,v215:u64)
  v218:u32 = int.cast(v215) {"mode":"wrap"}
  ret(v218)
block b26(v223:readbuf,v224:mutbuf,v225:mutbuf,v227:u64)
  v235:u64 = const() {"value":24}
  v236:u64 = const() {"value":1}
  v237:usize = int.cast(v235) {"mode":"wrap"}
  _ = buffer.store.u64.le(v225,v237,v236)
  v238:bool = compare.gt(v227,v236)
  v239:u32 = int.cast(v227) {"mode":"wrap"}
  v240:u64 = const() {"value":0}
  v241:u32 = int.cast(v240) {"mode":"wrap"}
  v242:u32 = select(v238,v239,v241)
  ret(v242)
block b27(v229:readbuf,v230:mutbuf,v231:mutbuf,v233:u64)
  v243:u64 = const() {"value":0}
  v244:usize = int.cast(v243) {"mode":"wrap"}
  _ = buffer.store.u64.le(v231,v244,v243)
  v245:u64 = const() {"value":8}
  v246:usize = int.cast(v245) {"mode":"wrap"}
  _ = buffer.store.u64.le(v231,v246,v233)
  v247:u32 = int.cast(v243) {"mode":"wrap"}
  ret(v247)
end
