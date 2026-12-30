hia-asm.v1 hepta.hia.program.v9 arm64_plan
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":8388608}
  v18:bool = compare.gt(v10,v17)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64)
  v29:usize = buffer.len(v20)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":256}
  v32:bool = compare.lt(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b5(v24,v25,v26) b6(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v41:u64 = const() {"value":4294967295}
  v42:u32 = int.cast(v41) {"mode":"wrap"}
  ret(v42)
block b6(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64)
  v43:u64 = const() {"value":0}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u64 = buffer.load.u64.le(v37,v44)
  v46:u64 = const() {"value":3345456959416527208}
  v47:bool = compare.eq(v45,v46)
  branch v47 b7(v37,v38,v39,v40) b8(v37,v38,v39,v40,v45)
block b7(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:u64)
  v58:u64 = const() {"value":1048576}
  v59:bool = compare.gt(v51,v58)
  branch v59 b9(v48,v49,v50) b10(v48,v49,v50,v51)
block b8(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64,v57:u64)
  v78:u64 = const() {"value":3544417922418035016}
  v79:bool = compare.ne(v57,v78)
  v80:u64 = const() {"value":3544404728312056136}
  v81:bool = compare.ne(v57,v80)
  v82:bool = bool.and(v79,v81)
  branch v82 b11(v53,v54,v55) b12(v53,v54,v55,v56,v57)
block b9(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v70:u64 = const() {"value":4294967295}
  v71:u32 = int.cast(v70) {"mode":"wrap"}
  ret(v71)
block b10(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64)
  v72:u64 = const() {"value":0}
  v73:usize = int.cast(v72) {"mode":"wrap"}
  _ = buffer.store.u64.le(v66,v73,v72)
  v74:u64 = const() {"value":8}
  v75:usize = int.cast(v74) {"mode":"wrap"}
  _ = buffer.store.u64.le(v66,v75,v68)
  v76:u64 = const() {"value":1}
  v77:u32 = int.cast(v76) {"mode":"wrap"}
  ret(v77)
block b11(v83:readbuf,v84:mutbuf,v85:mutbuf)
  v93:u64 = const() {"value":4294967295}
  v94:u32 = int.cast(v93) {"mode":"wrap"}
  ret(v94)
block b12(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v92:u64)
  v95:u64 = const() {"value":3544417922418035016}
  v96:bool = compare.eq(v92,v95)
  v97:u64 = const() {"value":3}
  v98:u64 = const() {"value":16}
  v99:u64 = select(v96,v97,v98)
  v100:u64 = const() {"value":8}
  v101:u64 = const() {"value":0}
  jump b13(v88,v89,v90,v91,v99,v100,v101)
block b13(v102:readbuf,v103:mutbuf,v104:mutbuf,v105:u64,v107:u64,v108:u64,v109:u64)
  v110:bool = compare.lt(v109,v107)
  branch v110 b14(v102,v103,v104,v105,v107,v108,v109) b15(v102,v103,v104,v105,v107,v108)
block b14(v111:readbuf,v112:mutbuf,v113:mutbuf,v114:u64,v116:u64,v117:u64,v118:u64)
  v127:u64 = int.sub.wrap(v114,v117)
  v128:u64 = const() {"value":8}
  v129:bool = compare.lt(v127,v128)
  branch v129 b16(v111,v112,v113) b17(v111,v112,v113,v114,v116,v117,v118)
block b15(v119:readbuf,v120:mutbuf,v121:mutbuf,v122:u64,v124:u64,v125:u64)
  v212:bool = compare.ne(v125,v122)
  v213:u64 = const() {"value":4294967295}
  v214:u32 = int.cast(v213) {"mode":"wrap"}
  v215:u32 = int.cast(v124) {"mode":"wrap"}
  v216:u32 = select(v212,v214,v215)
  ret(v216)
block b16(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v146:u64 = const() {"value":4294967295}
  v147:u32 = int.cast(v146) {"mode":"wrap"}
  ret(v147)
block b17(v138:readbuf,v139:mutbuf,v140:mutbuf,v141:u64,v143:u64,v144:u64,v145:u64)
  v148:usize = int.cast(v144) {"mode":"wrap"}
  v149:u64 = buffer.load.u64.le(v138,v148)
  v150:u64 = const() {"value":8}
  v151:u64 = int.add.wrap(v144,v150)
  v152:bool = compare.lt(v149,v150)
  v153:u64 = const() {"value":1048576}
  v154:bool = compare.gt(v149,v153)
  v155:bool = bool.or(v152,v154)
  v156:u64 = int.sub.wrap(v141,v151)
  v157:bool = compare.gt(v149,v156)
  v158:bool = bool.or(v155,v157)
  branch v158 b18(v138,v139,v140) b19(v138,v139,v140,v141,v143,v151,v145,v149)
block b18(v159:readbuf,v160:mutbuf,v161:mutbuf)
  v177:u64 = const() {"value":4294967295}
  v178:u32 = int.cast(v177) {"mode":"wrap"}
  ret(v178)
block b19(v168:readbuf,v169:mutbuf,v170:mutbuf,v171:u64,v173:u64,v174:u64,v175:u64,v176:u64)
  v179:usize = int.cast(v174) {"mode":"wrap"}
  v180:u64 = buffer.load.u64.le(v168,v179)
  v181:u64 = const() {"value":3345456959416527208}
  v182:bool = compare.ne(v180,v181)
  branch v182 b20(v168,v169,v170) b21(v168,v169,v170,v171,v173,v174,v175,v176)
block b20(v183:readbuf,v184:mutbuf,v185:mutbuf)
  v201:u64 = const() {"value":4294967295}
  v202:u32 = int.cast(v201) {"mode":"wrap"}
  ret(v202)
block b21(v192:readbuf,v193:mutbuf,v194:mutbuf,v195:u64,v197:u64,v198:u64,v199:u64,v200:u64)
  v203:u64 = const() {"value":16}
  v204:u64 = int.mul.wrap(v203,v199)
  v205:usize = int.cast(v204) {"mode":"wrap"}
  _ = buffer.store.u64.le(v193,v205,v198)
  v206:u64 = const() {"value":8}
  v207:u64 = int.add.wrap(v204,v206)
  v208:usize = int.cast(v207) {"mode":"wrap"}
  _ = buffer.store.u64.le(v193,v208,v200)
  v209:u64 = int.add.wrap(v198,v200)
  v210:u64 = const() {"value":1}
  v211:u64 = int.add.wrap(v199,v210)
  jump b13(v192,v193,v194,v195,v197,v209,v211)
end
