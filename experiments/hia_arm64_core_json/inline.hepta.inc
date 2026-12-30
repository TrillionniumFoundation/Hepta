hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8192}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":16384}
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
  v45:u64 = const() {"value":24}
  v46:usize = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store.u64.le(v36,v46,v39)
  v47:u64 = const() {"value":40}
  v48:u64 = const() {"value":2}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v36,v49,v48)
  v50:u64 = call(v34,v36) {"function":"f3"}
  v51:bool = compare.eq(v50,v39)
  branch v51 b7(v34,v35,v36) b8(v34,v35,v36,v50)
block b7(v52:readbuf,v53:mutbuf,v54:mutbuf)
  v60:u64 = const() {"value":4294967295}
  v61:u32 = int.cast(v60) {"mode":"wrap"}
  ret(v61)
block b8(v56:readbuf,v57:mutbuf,v58:mutbuf,v59:u64)
  v62:u64 = call(v56,v57,v58,v59) {"function":"f10"}
  v63:u64 = const() {"value":0}
  v64:u64 = const() {"value":1}
  v65:u64 = call(v58,v59,v63,v64) {"function":"f5"}
  v66:bool = compare.eq(v65,v63)
  branch v66 b9(v56,v57,v58) b10(v56,v57,v58,v59)
block b9(v67:readbuf,v68:mutbuf,v69:mutbuf)
  v75:u64 = const() {"value":4294967295}
  v76:u32 = int.cast(v75) {"mode":"wrap"}
  ret(v76)
block b10(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:u64)
  v77:u64 = const() {"value":0}
  jump b11(v71,v72,v73,v74,v77)
block b11(v78:readbuf,v79:mutbuf,v80:mutbuf,v82:u64,v83:u64)
  v84:u64 = const() {"value":80}
  v85:bool = compare.lt(v83,v84)
  branch v85 b12(v78,v79,v80,v82,v83) b13(v78,v79,v80)
block b12(v86:readbuf,v87:mutbuf,v88:mutbuf,v90:u64,v91:u64)
  v98:u64 = const() {"value":6}
  v99:u64 = const() {"value":44480383295520}
  v100:u64 = const() {"value":0}
  v101:u64 = call(v86,v88,v98,v99,v100,v100,v100) {"function":"f14"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.eq(v101,v102)
  branch v103 b14(v86,v87,v88,v90,v91) b15(v86,v87,v88,v90,v91)
block b13(v92:readbuf,v93:mutbuf,v94:mutbuf)
  v249:u64 = const() {"value":4294967295}
  v250:u32 = int.cast(v249) {"mode":"wrap"}
  ret(v250)
block b14(v104:readbuf,v105:mutbuf,v106:mutbuf,v108:u64,v109:u64)
  v116:u64 = call(v104,v106) {"function":"f19"}
  v117:u64 = call(v104,v106,v108,v116) {"function":"f6"}
  v118:u64 = const() {"value":0}
  v119:bool = compare.eq(v117,v118)
  branch v119 b17(v104,v105,v106,v108,v109,v117,v119) b16(v104,v105,v106,v108,v109,v117)
block b15(v110:readbuf,v111:mutbuf,v112:mutbuf,v114:u64,v115:u64)
  v224:u64 = call(v110,v111,v112,v114) {"function":"f11"}
  v225:u64 = const() {"value":0}
  v226:bool = compare.eq(v224,v225)
  branch v226 b24(v110,v111,v112) b26(v110,v111,v112,v224,v115)
block b16(v120:readbuf,v121:mutbuf,v122:mutbuf,v124:u64,v125:u64,v126:u64)
  v136:u64 = const() {"value":6}
  v137:u64 = const() {"value":11426465122857}
  v138:u64 = const() {"value":0}
  v139:u64 = call(v120,v122,v136,v137,v138,v138,v138) {"function":"f14"}
  v140:bool = compare.eq(v139,v138)
  jump b17(v120,v121,v122,v124,v125,v126,v140)
block b17(v128:readbuf,v129:mutbuf,v130:mutbuf,v132:u64,v133:u64,v134:u64,v135:bool)
  branch v135 b18(v128,v129,v130) b19(v128,v129,v130,v132,v133,v134)
block b18(v141:readbuf,v142:mutbuf,v143:mutbuf)
  v155:u64 = const() {"value":4294967295}
  v156:u32 = int.cast(v155) {"mode":"wrap"}
  ret(v156)
block b19(v148:readbuf,v149:mutbuf,v150:mutbuf,v152:u64,v153:u64,v154:u64)
  v157:u64 = const() {"value":24}
  v158:u64 = int.add.wrap(v152,v157)
  v159:u64 = const() {"value":0}
  v160:usize = int.cast(v158) {"mode":"wrap"}
  _ = buffer.store.u64.le(v150,v160,v159)
  v161:u64 = const() {"value":48}
  v162:u64 = int.add.wrap(v152,v161)
  v163:usize = int.cast(v162) {"mode":"wrap"}
  v164:u64 = buffer.load.u64.le(v150,v163)
  v165:bool = compare.eq(v164,v159)
  branch v165 b20(v148,v149,v150,v154) b21(v148,v149,v150,v164,v153,v154)
block b20(v166:readbuf,v167:mutbuf,v168:mutbuf,v172:u64)
  v180:u64 = call(v168) {"function":"f1"}
  v181:u64 = const() {"value":0}
  v182:bool = compare.eq(v180,v181)
  branch v182 b22(v166,v167,v168) b23(v166,v167,v168,v172)
block b21(v173:readbuf,v174:mutbuf,v175:mutbuf,v177:u64,v178:u64,v179:u64)
  v210:u64 = const() {"value":0}
  v211:u64 = const() {"value":56}
  v212:u64 = int.add.wrap(v177,v211)
  v213:usize = int.cast(v212) {"mode":"wrap"}
  v214:u64 = buffer.load.u64.le(v175,v213)
  v215:usize = int.cast(v210) {"mode":"wrap"}
  _ = buffer.store.u64.le(v175,v215,v214)
  v216:u64 = const() {"value":16}
  v217:u64 = const() {"value":40}
  v218:u64 = int.add.wrap(v177,v217)
  v219:usize = int.cast(v218) {"mode":"wrap"}
  v220:u64 = buffer.load.u64.le(v175,v219)
  v221:u64 = int.mul.wrap(v216,v220)
  v222:u64 = int.add.wrap(v212,v221)
  v223:usize = int.cast(v222) {"mode":"wrap"}
  _ = buffer.store.u64.le(v175,v223,v179)
  jump b26(v173,v174,v175,v177,v178)
block b22(v183:readbuf,v184:mutbuf,v185:mutbuf)
  v197:u64 = const() {"value":4294967295}
  v198:u32 = int.cast(v197) {"mode":"wrap"}
  ret(v198)
block b23(v190:readbuf,v191:mutbuf,v192:mutbuf,v196:u64)
  v199:u64 = const() {"value":6}
  v200:u64 = const() {"value":44480383295520}
  v201:u64 = const() {"value":0}
  v202:u64 = call(v191,v192,v199,v200,v201,v201,v201) {"function":"f15"}
  v203:u64 = call(v191,v192,v196) {"function":"f8"}
  v204:u64 = const() {"value":11426465122857}
  v205:u64 = call(v191,v192,v199,v204,v201,v201,v201) {"function":"f15"}
  v206:u64 = const() {"value":8}
  v207:usize = int.cast(v206) {"mode":"wrap"}
  v208:u64 = buffer.load.u64.le(v192,v207)
  v209:u32 = int.cast(v208) {"mode":"wrap"}
  ret(v209)
block b24(v227:readbuf,v228:mutbuf,v229:mutbuf)
  v239:u64 = const() {"value":4294967295}
  v240:u32 = int.cast(v239) {"mode":"wrap"}
  ret(v240)
block b26(v241:readbuf,v242:mutbuf,v243:mutbuf,v245:u64,v246:u64)
  v247:u64 = const() {"value":1}
  v248:u64 = int.add.wrap(v246,v247)
  jump b11(v241,v242,v243,v245,v248)
end
fn f1(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":0}
  jump b1(v0,v1)
block b1(v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v2,v5)
  v7:bool = compare.lt(v3,v6)
  branch v7 b2(v2,v3) b3(v2)
block b2(v8:mutbuf,v9:u64)
  v12:u64 = const() {"value":160}
  v13:u64 = const() {"value":768}
  v14:u64 = int.mul.wrap(v13,v9)
  v15:u64 = int.add.wrap(v12,v14)
  v16:usize = int.cast(v15) {"mode":"wrap"}
  v17:u64 = buffer.load.u64.le(v8,v16)
  v18:u64 = const() {"value":1}
  v19:bool = compare.ne(v17,v18)
  branch v19 b4(v8) b5(v8,v9)
block b3(v10:mutbuf)
  v27:u64 = const() {"value":1}
  ret(v27)
block b4(v20:mutbuf)
  v24:u64 = const() {"value":0}
  ret(v24)
block b5(v22:mutbuf,v23:u64)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v23,v25)
  jump b1(v22,v26)
end
fn f2(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v21:u64 = const() {"value":768}
  v22:u64 = int.mul.wrap(v21,v15)
  v23:u64 = int.add.wrap(v20,v22)
  v24:usize = int.cast(v23) {"mode":"wrap"}
  v25:u64 = buffer.load.u64.le(v13,v24)
  v26:u64 = call(v12,v14,v25) {"function":"f20"}
  v27:u64 = const() {"value":1}
  v28:bool = compare.eq(v26,v27)
  branch v28 b4(v12,v13,v23) b5(v12,v13,v14,v15)
block b3(v16:readbuf,v17:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
block b4(v29:readbuf,v30:mutbuf,v33:u64)
  ret(v33)
block b5(v34:readbuf,v35:mutbuf,v36:u64,v37:u64)
  v39:u64 = const() {"value":1}
  v40:u64 = int.add.wrap(v37,v39)
  jump b1(v34,v35,v36,v40)
end
fn f3(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":32}
  v3:u64 = const() {"value":3345456959416527208}
  v4:u64 = const() {"value":7022361299818393974}
  v5:u64 = const() {"value":8030604430060120110}
  v6:u64 = const() {"value":2321735549685166695}
  v7:u64 = call(v0,v1,v2,v3,v4,v5,v6) {"function":"f14"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v9)
block b1(v10:readbuf,v11:mutbuf)
  v16:u64 = const() {"value":32}
  v17:u64 = const() {"value":3345456959416527208}
  v18:u64 = const() {"value":7022361299818393974}
  v19:u64 = const() {"value":8030604430060120110}
  v20:u64 = const() {"value":2322017024661877351}
  v21:u64 = call(v10,v11,v16,v17,v18,v19,v20) {"function":"f14"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  jump b2(v10,v11,v23)
block b2(v13:readbuf,v14:mutbuf,v15:bool)
  branch v15 b3(v13,v14) b4(v13,v14)
block b3(v24:readbuf,v25:mutbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
block b4(v26:readbuf,v27:mutbuf)
  v29:u64 = call(v26,v27) {"function":"f19"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.eq(v29,v30)
  branch v31 b6(v26,v27,v29,v31) b5(v26,v27,v29)
block b5(v32:readbuf,v33:mutbuf,v34:u64)
  v40:u64 = const() {"value":9}
  v41:u64 = const() {"value":8319400234614023434}
  v42:u64 = const() {"value":40}
  v43:u64 = const() {"value":0}
  v44:u64 = call(v32,v33,v40,v41,v42,v43,v43) {"function":"f14"}
  v45:bool = compare.eq(v44,v43)
  jump b6(v32,v33,v34,v45)
block b6(v36:readbuf,v37:mutbuf,v38:u64,v39:bool)
  branch v39 b7(v36,v37) b8(v36,v37,v38)
block b7(v46:readbuf,v47:mutbuf)
  v52:u64 = const() {"value":0}
  ret(v52)
block b8(v49:readbuf,v50:mutbuf,v51:u64)
  v53:u64 = const() {"value":32}
  v54:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v50,v54,v51)
  v55:u64 = call(v49,v50) {"function":"f19"}
  v56:u64 = const() {"value":0}
  v57:bool = compare.eq(v55,v56)
  branch v57 b10(v49,v50,v55,v57) b9(v49,v50,v55)
block b9(v58:readbuf,v59:mutbuf,v61:u64)
  v68:u64 = const() {"value":2}
  v69:u64 = const() {"value":2601}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v58,v59,v68,v69,v70,v70,v70) {"function":"f14"}
  v72:bool = compare.eq(v71,v70)
  jump b10(v58,v59,v61,v72)
block b10(v63:readbuf,v64:mutbuf,v66:u64,v67:bool)
  branch v67 b11(v63,v64) b12(v63,v64,v66)
block b11(v73:readbuf,v74:mutbuf)
  v81:u64 = const() {"value":0}
  ret(v81)
block b12(v77:readbuf,v78:mutbuf,v80:u64)
  v82:u64 = const() {"value":0}
  jump b13(v77,v78,v80,v82)
block b13(v83:readbuf,v84:mutbuf,v86:u64,v87:u64)
  v88:u64 = const() {"value":0}
  v89:usize = int.cast(v88) {"mode":"wrap"}
  v90:u64 = buffer.load.u64.le(v84,v89)
  v91:usize = buffer.len(v83)
  v92:u64 = int.cast(v91) {"mode":"wrap"}
  v93:bool = compare.lt(v90,v92)
  branch v93 b14(v83,v84,v86,v87) b15(v83,v84,v86)
block b14(v94:readbuf,v95:mutbuf,v97:u64,v98:u64)
  v104:u64 = const() {"value":8}
  v105:bool = compare.eq(v98,v104)
  branch v105 b17(v94,v95,v97,v98,v105) b16(v94,v95,v97,v98)
block b15(v99:readbuf,v100:mutbuf,v102:u64)
  v183:u64 = call(v99,v100,v102) {"function":"f2"}
  ret(v183)
block b16(v106:readbuf,v107:mutbuf,v109:u64,v110:u64)
  v118:u64 = const() {"value":128}
  v119:u64 = const() {"value":768}
  v120:u64 = int.mul.wrap(v119,v110)
  v121:u64 = int.add.wrap(v118,v120)
  v122:u64 = call(v106,v107,v121) {"function":"f4"}
  v123:u64 = const() {"value":0}
  v124:bool = compare.eq(v122,v123)
  jump b17(v106,v107,v109,v110,v124)
block b17(v112:readbuf,v113:mutbuf,v115:u64,v116:u64,v117:bool)
  branch v117 b18(v112,v113) b20(v112,v113,v115,v116)
block b18(v125:readbuf,v126:mutbuf)
  v135:u64 = const() {"value":0}
  ret(v135)
block b20(v136:readbuf,v137:mutbuf,v139:u64,v140:u64)
  v141:u64 = const() {"value":5}
  v142:u64 = const() {"value":44634629386}
  v143:u64 = const() {"value":0}
  v144:u64 = call(v136,v137,v141,v142,v143,v143,v143) {"function":"f14"}
  v145:bool = compare.eq(v144,v143)
  branch v145 b21(v136,v137,v139,v140) b22(v136,v137,v139,v140)
block b21(v146:readbuf,v147:mutbuf,v149:u64,v150:u64)
  v156:u64 = const() {"value":0}
  v157:usize = int.cast(v156) {"mode":"wrap"}
  v158:u64 = buffer.load.u64.le(v147,v157)
  v159:usize = buffer.len(v146)
  v160:u64 = int.cast(v159) {"mode":"wrap"}
  v161:bool = compare.ge(v158,v160)
  branch v161 b23(v146,v147) b24(v146,v147,v149,v150,v158)
block b22(v151:readbuf,v152:mutbuf,v154:u64,v155:u64)
  v179:u64 = const() {"value":1}
  v180:u64 = int.add.wrap(v155,v179)
  v181:u64 = const() {"value":16}
  v182:usize = int.cast(v181) {"mode":"wrap"}
  _ = buffer.store.u64.le(v152,v182,v180)
  jump b13(v151,v152,v154,v180)
block b23(v162:readbuf,v163:mutbuf)
  v174:u64 = const() {"value":0}
  ret(v174)
block b24(v168:readbuf,v169:mutbuf,v171:u64,v172:u64,v173:u64)
  v175:u64 = const() {"value":0}
  v176:u64 = const() {"value":1}
  v177:u64 = int.add.wrap(v173,v176)
  v178:usize = int.cast(v175) {"mode":"wrap"}
  _ = buffer.store.u64.le(v169,v178,v177)
  jump b20(v168,v169,v171,v172)
end
fn f4(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":3}
  v4:u64 = const() {"value":2125414}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v3,v4,v5,v5,v5) {"function":"f14"}
  v7:bool = compare.eq(v6,v5)
  branch v7 b1(v0,v1) b2(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v15:u64 = call(v11,v12) {"function":"f19"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  branch v17 b4(v11,v12,v13,v15,v17) b3(v11,v12,v13,v15)
block b3(v18:readbuf,v19:mutbuf,v20:u64,v21:u64)
  v28:u64 = call(v18,v19,v21) {"function":"f2"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  jump b4(v18,v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:u64,v26:u64,v27:bool)
  branch v27 b6(v23,v24,v25,v26,v27) b5(v23,v24,v25,v26)
block b5(v31:readbuf,v32:mutbuf,v33:u64,v34:u64)
  v41:u64 = const() {"value":1}
  v42:u64 = const() {"value":40}
  v43:u64 = const() {"value":0}
  v44:u64 = call(v31,v32,v41,v42,v43,v43,v43) {"function":"f14"}
  v45:bool = compare.eq(v44,v43)
  jump b6(v31,v32,v33,v34,v45)
block b6(v36:readbuf,v37:mutbuf,v38:u64,v39:u64,v40:bool)
  branch v40 b7(v36,v37) b8(v36,v37,v38,v39)
block b7(v46:readbuf,v47:mutbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b8(v50:readbuf,v51:mutbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":0}
  v56:u64 = const() {"value":1}
  v57:u64 = const() {"value":41}
  v58:u64 = call(v50,v51,v56,v57,v55,v55,v55) {"function":"f14"}
  v59:bool = compare.eq(v58,v55)
  branch v59 b9(v50,v51,v52,v53) b19(v50,v51,v52,v53,v55,v55)
block b9(v60:readbuf,v61:mutbuf,v62:u64,v63:u64)
  v72:u64 = call(v60,v61) {"function":"f19"}
  v73:u64 = const() {"value":0}
  v74:bool = compare.eq(v72,v73)
  branch v74 b12(v60,v61,v62,v63,v72,v74) b11(v60,v61,v62,v63,v72)
block b11(v75:readbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64)
  v89:u64 = const() {"value":1}
  v90:u64 = const() {"value":58}
  v91:u64 = const() {"value":0}
  v92:u64 = call(v75,v76,v89,v90,v91,v91,v91) {"function":"f14"}
  v93:bool = compare.eq(v92,v91)
  jump b12(v75,v76,v77,v78,v79,v93)
block b12(v82:readbuf,v83:mutbuf,v84:u64,v85:u64,v86:u64,v88:bool)
  branch v88 b13(v82,v83) b14(v82,v83,v84,v85,v86)
block b13(v94:readbuf,v95:mutbuf)
  v106:u64 = const() {"value":0}
  ret(v106)
block b14(v100:readbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64)
  v107:u64 = call(v100,v101) {"function":"f21"}
  v108:u64 = const() {"value":0}
  v109:bool = compare.eq(v107,v108)
  branch v109 b16(v100,v101,v102,v103,v104,v107,v109) b15(v100,v101,v102,v103,v104,v107)
block b15(v110:readbuf,v111:mutbuf,v112:u64,v113:u64,v114:u64,v115:u64)
  v124:u64 = const() {"value":1}
  v125:u64 = const() {"value":41}
  v126:u64 = const() {"value":0}
  v127:u64 = call(v110,v111,v124,v125,v126,v126,v126) {"function":"f14"}
  v128:bool = compare.eq(v127,v126)
  jump b16(v110,v111,v112,v113,v114,v115,v128)
block b16(v117:readbuf,v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64,v123:bool)
  branch v123 b17(v117,v118) b19(v117,v118,v119,v120,v121,v122)
block b17(v129:readbuf,v130:mutbuf)
  v141:u64 = const() {"value":0}
  ret(v141)
block b19(v142:readbuf,v143:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64)
  v148:u64 = const() {"value":5}
  v149:u64 = const() {"value":172339637536}
  v150:u64 = const() {"value":0}
  v151:u64 = call(v142,v143,v148,v149,v150,v150,v150) {"function":"f14"}
  v152:bool = compare.eq(v151,v150)
  branch v152 b20(v142,v143) b21(v142,v143,v144,v145,v146,v147)
block b20(v153:readbuf,v154:mutbuf)
  v165:u64 = const() {"value":0}
  ret(v165)
block b21(v159:readbuf,v160:mutbuf,v161:u64,v162:u64,v163:u64,v164:u64)
  v166:u64 = call(v159,v160) {"function":"f21"}
  v167:u64 = const() {"value":0}
  v168:bool = compare.eq(v166,v167)
  v169:bool = compare.ne(v163,v167)
  v170:bool = compare.ne(v164,v166)
  v171:bool = bool.and(v169,v170)
  v172:bool = bool.or(v168,v171)
  branch v172 b22(v159,v160) b23(v159,v160,v161,v162,v163,v164,v166)
block b22(v173:readbuf,v174:mutbuf)
  v187:u64 = const() {"value":0}
  ret(v187)
block b23(v180:readbuf,v181:mutbuf,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64)
  v188:u64 = const() {"value":24}
  v189:usize = int.cast(v188) {"mode":"wrap"}
  v190:u64 = buffer.load.u64.le(v181,v189)
  v191:u64 = const() {"value":0}
  v192:bool = compare.ne(v190,v191)
  branch v192 b24(v180,v181,v182,v183,v184,v185,v186) b25(v180,v181,v182,v183,v184,v185,v186,v192)
block b24(v193:readbuf,v194:mutbuf,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64)
  v209:u64 = const() {"value":24}
  v210:usize = int.cast(v209) {"mode":"wrap"}
  v211:u64 = buffer.load.u64.le(v194,v210)
  v212:bool = compare.ne(v211,v199)
  jump b25(v193,v194,v195,v196,v197,v198,v199,v212)
block b25(v201:readbuf,v202:mutbuf,v203:u64,v204:u64,v205:u64,v206:u64,v207:u64,v208:bool)
  branch v208 b26(v201,v202) b27(v201,v202,v203,v204,v205,v206,v207)
block b26(v213:readbuf,v214:mutbuf)
  v227:u64 = const() {"value":0}
  ret(v227)
block b27(v220:readbuf,v221:mutbuf,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64)
  v228:u64 = const() {"value":24}
  v229:usize = int.cast(v228) {"mode":"wrap"}
  _ = buffer.store.u64.le(v221,v229,v226)
  v230:u64 = const() {"value":18}
  v231:u64 = const() {"value":8386658421572968489}
  v232:u64 = const() {"value":8247338198232541299}
  v233:u64 = const() {"value":10361}
  v234:u64 = const() {"value":0}
  v235:u64 = call(v220,v221,v230,v231,v232,v233,v234) {"function":"f14"}
  v236:bool = compare.eq(v235,v234)
  branch v236 b28(v220,v221) b29(v220,v221,v222,v223,v224,v225)
block b28(v237:readbuf,v238:mutbuf)
  v251:u64 = const() {"value":0}
  ret(v251)
block b29(v244:readbuf,v245:mutbuf,v246:u64,v247:u64,v248:u64,v249:u64)
  v252:u64 = call(v244,v245) {"function":"f19"}
  v253:u64 = const() {"value":8}
  v254:u64 = const() {"value":2336070161932618281}
  v255:u64 = const() {"value":0}
  v256:u64 = call(v244,v245,v253,v254,v255,v255,v255) {"function":"f14"}
  v257:bool = compare.eq(v256,v255)
  branch v257 b31(v244,v245,v246,v247,v248,v249,v257) b30(v244,v245,v246,v247,v248,v249,v252)
block b30(v258:readbuf,v259:mutbuf,v260:u64,v261:u64,v262:u64,v263:u64,v265:u64)
  v276:u64 = call(v258,v259) {"function":"f19"}
  v277:u64 = call(v258,v265,v276) {"function":"f20"}
  v278:u64 = const() {"value":0}
  v279:bool = compare.eq(v277,v278)
  jump b31(v258,v259,v260,v261,v262,v263,v279)
block b31(v267:readbuf,v268:mutbuf,v269:u64,v270:u64,v271:u64,v272:u64,v275:bool)
  branch v275 b32(v267,v268) b33(v267,v268,v269,v270,v271,v272)
block b32(v280:readbuf,v281:mutbuf)
  v296:u64 = const() {"value":0}
  ret(v296)
block b33(v288:readbuf,v289:mutbuf,v290:u64,v291:u64,v292:u64,v293:u64)
  v297:u64 = const() {"value":1}
  v298:u64 = const() {"value":40}
  v299:u64 = const() {"value":0}
  v300:u64 = call(v288,v289,v297,v298,v299,v299,v299) {"function":"f14"}
  v301:bool = compare.eq(v300,v299)
  branch v301 b34(v288,v289) b35(v288,v289,v290,v291,v292,v293)
block b34(v302:readbuf,v303:mutbuf)
  v318:u64 = const() {"value":0}
  ret(v318)
block b35(v310:readbuf,v311:mutbuf,v312:u64,v313:u64,v314:u64,v315:u64)
  v319:u64 = const() {"value":0}
  v320:bool = compare.ne(v314,v319)
  branch v320 b36(v310,v311,v312,v313,v314,v315) b44(v310,v311,v312,v313,v314)
block b36(v321:readbuf,v322:mutbuf,v323:u64,v324:u64,v325:u64,v326:u64)
  v337:u64 = call(v321,v322) {"function":"f19"}
  v338:u64 = call(v321,v325,v337) {"function":"f20"}
  v339:u64 = const() {"value":0}
  v340:bool = compare.eq(v338,v339)
  branch v340 b39(v321,v322,v323,v324,v325,v326,v340) b38(v321,v322,v323,v324,v325,v326)
block b38(v341:readbuf,v342:mutbuf,v343:u64,v344:u64,v345:u64,v346:u64)
  v359:u64 = const() {"value":1}
  v360:u64 = const() {"value":58}
  v361:u64 = const() {"value":0}
  v362:u64 = call(v341,v342,v359,v360,v361,v361,v361) {"function":"f14"}
  v363:bool = compare.eq(v362,v361)
  jump b39(v341,v342,v343,v344,v345,v346,v363)
block b39(v350:readbuf,v351:mutbuf,v352:u64,v353:u64,v354:u64,v355:u64,v358:bool)
  branch v358 b41(v350,v351,v352,v353,v354,v358) b40(v350,v351,v352,v353,v354,v355)
block b40(v364:readbuf,v365:mutbuf,v366:u64,v367:u64,v368:u64,v369:u64)
  v382:u64 = call(v364,v365) {"function":"f21"}
  v383:bool = compare.ne(v382,v369)
  jump b41(v364,v365,v366,v367,v368,v383)
block b41(v373:readbuf,v374:mutbuf,v375:u64,v376:u64,v377:u64,v381:bool)
  branch v381 b42(v373,v374) b44(v373,v374,v375,v376,v377)
block b42(v384:readbuf,v385:mutbuf)
  v400:u64 = const() {"value":0}
  ret(v400)
block b44(v401:readbuf,v402:mutbuf,v403:u64,v404:u64,v405:u64)
  v409:u64 = const() {"value":2}
  v410:u64 = const() {"value":2601}
  v411:u64 = const() {"value":0}
  v412:u64 = call(v401,v402,v409,v410,v411,v411,v411) {"function":"f14"}
  v413:bool = compare.eq(v412,v411)
  branch v413 b45(v401,v402) b46(v401,v402,v403,v404,v405)
block b45(v414:readbuf,v415:mutbuf)
  v430:u64 = const() {"value":0}
  ret(v430)
block b46(v422:readbuf,v423:mutbuf,v424:u64,v425:u64,v426:u64)
  v431:usize = int.cast(v424) {"mode":"wrap"}
  _ = buffer.store.u64.le(v423,v431,v425)
  v432:u64 = const() {"value":8}
  v433:u64 = int.add.wrap(v424,v432)
  v434:usize = int.cast(v433) {"mode":"wrap"}
  _ = buffer.store.u64.le(v423,v434,v426)
  v435:u64 = const() {"value":16}
  v436:u64 = int.add.wrap(v424,v435)
  v437:u64 = const() {"value":0}
  v438:usize = int.cast(v437) {"mode":"wrap"}
  v439:u64 = buffer.load.u64.le(v423,v438)
  v440:usize = int.cast(v436) {"mode":"wrap"}
  _ = buffer.store.u64.le(v423,v440,v439)
  v441:u64 = const() {"value":24}
  v442:u64 = int.add.wrap(v424,v441)
  v443:usize = int.cast(v442) {"mode":"wrap"}
  _ = buffer.store.u64.le(v423,v443,v437)
  v444:u64 = const() {"value":32}
  v445:u64 = int.add.wrap(v424,v444)
  v446:usize = int.cast(v445) {"mode":"wrap"}
  _ = buffer.store.u64.le(v423,v446,v437)
  v447:u64 = const() {"value":1}
  ret(v447)
end
fn f5(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v1,v4)
  branch v5 b2(v0,v1,v2,v3,v5) b1(v0,v1,v2,v3)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v16:u64 = const() {"value":24}
  v17:u64 = int.add.wrap(v7,v16)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u64 = buffer.load.u64.le(v6,v18)
  v20:u64 = const() {"value":1}
  v21:bool = compare.eq(v19,v20)
  jump b2(v6,v7,v8,v9,v21)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:bool)
  branch v15 b3(v11) b4(v11,v12,v13,v14)
block b3(v22:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b4(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v31:u64 = const() {"value":8}
  v32:u64 = int.add.wrap(v27,v31)
  v33:usize = int.cast(v32) {"mode":"wrap"}
  v34:u64 = buffer.load.u64.le(v26,v33)
  v35:u64 = const() {"value":0}
  v36:bool = compare.ne(v28,v35)
  v37:bool = compare.eq(v34,v35)
  v38:bool = bool.and(v36,v37)
  branch v38 b5(v26) b6(v26,v27,v28,v29,v34)
block b5(v39:mutbuf)
  v49:u64 = const() {"value":0}
  ret(v49)
block b6(v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v50:u64 = const() {"value":0}
  v51:u64 = const() {"value":16}
  v52:u64 = int.add.wrap(v45,v51)
  v53:usize = int.cast(v52) {"mode":"wrap"}
  v54:u64 = buffer.load.u64.le(v44,v53)
  v55:usize = int.cast(v50) {"mode":"wrap"}
  _ = buffer.store.u64.le(v44,v55,v54)
  v56:u64 = const() {"value":24}
  v57:u64 = int.add.wrap(v45,v56)
  v58:u64 = const() {"value":1}
  v59:usize = int.cast(v57) {"mode":"wrap"}
  _ = buffer.store.u64.le(v44,v59,v58)
  v60:u64 = const() {"value":32}
  v61:u64 = int.add.wrap(v45,v60)
  v62:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v44,v62,v58)
  v63:u64 = const() {"value":40}
  v64:u64 = int.add.wrap(v45,v63)
  v65:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v44,v65,v50)
  v66:u64 = const() {"value":48}
  v67:u64 = int.add.wrap(v45,v66)
  v68:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v44,v68,v46)
  v69:bool = compare.ne(v48,v50)
  branch v69 b7(v44,v45,v47,v48) b9(v44,v45)
block b7(v70:mutbuf,v71:u64,v73:u64,v74:u64)
  v80:u64 = const() {"value":40}
  v81:u64 = int.add.wrap(v71,v80)
  v82:u64 = const() {"value":1}
  v83:usize = int.cast(v81) {"mode":"wrap"}
  _ = buffer.store.u64.le(v70,v83,v82)
  v84:u64 = const() {"value":64}
  v85:u64 = int.add.wrap(v71,v84)
  v86:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v70,v86,v74)
  v87:u64 = const() {"value":72}
  v88:u64 = int.add.wrap(v71,v87)
  v89:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v70,v89,v73)
  jump b9(v70,v71)
block b9(v90:mutbuf,v91:u64)
  ret(v91)
end
fn f6(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:readbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:u64 = const() {"value":40}
  v11:u64 = int.add.wrap(v7,v10)
  v12:usize = int.cast(v11) {"mode":"wrap"}
  v13:u64 = buffer.load.u64.le(v6,v12)
  v14:bool = compare.lt(v9,v13)
  branch v14 b2(v5,v6,v7,v8,v9) b3(v5,v6)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64)
  v25:u64 = const() {"value":64}
  v26:u64 = int.add.wrap(v17,v25)
  v27:u64 = const() {"value":16}
  v28:u64 = int.mul.wrap(v19,v27)
  v29:u64 = int.add.wrap(v26,v28)
  v30:usize = int.cast(v29) {"mode":"wrap"}
  v31:u64 = buffer.load.u64.le(v16,v30)
  v32:u64 = call(v15,v18,v31) {"function":"f20"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  branch v34 b4(v15,v16,v17,v19) b5(v15,v16,v17,v18,v19)
block b3(v20:readbuf,v21:mutbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b4(v35:readbuf,v36:mutbuf,v37:u64,v39:u64)
  v45:u64 = const() {"value":72}
  v46:u64 = int.add.wrap(v37,v45)
  v47:u64 = const() {"value":16}
  v48:u64 = int.mul.wrap(v39,v47)
  v49:u64 = int.add.wrap(v46,v48)
  v50:usize = int.cast(v49) {"mode":"wrap"}
  v51:u64 = buffer.load.u64.le(v36,v50)
  ret(v51)
block b5(v40:readbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64)
  v52:u64 = const() {"value":1}
  v53:u64 = int.add.wrap(v44,v52)
  jump b1(v40,v41,v42,v43,v53)
end
fn f7(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":40}
  v5:u64 = int.add.wrap(v1,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v0,v6)
  v8:bool = compare.ge(v7,v4)
  branch v8 b1(v0) b2(v0,v1,v2,v3,v7)
block b1(v9:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v14:mutbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v20:u64 = const() {"value":64}
  v21:u64 = int.add.wrap(v15,v20)
  v22:u64 = const() {"value":16}
  v23:u64 = int.mul.wrap(v22,v18)
  v24:u64 = int.add.wrap(v21,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v14,v25,v16)
  v26:u64 = const() {"value":72}
  v27:u64 = int.add.wrap(v15,v26)
  v28:u64 = int.add.wrap(v27,v23)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v14,v29,v17)
  v30:u64 = const() {"value":40}
  v31:u64 = int.add.wrap(v15,v30)
  v32:u64 = const() {"value":1}
  v33:u64 = int.add.wrap(v18,v32)
  v34:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v14,v34,v33)
  ret(v15)
end
fn f8(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":8}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v1,v4)
  v6:u64 = const() {"value":118}
  v7:usize = int.cast(v5) {"mode":"wrap"}
  v8:u8 = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store(v0,v7,v8)
  v9:u64 = const() {"value":1}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = const() {"value":65}
  v12:u64 = const() {"value":4}
  v13:u64 = int.shr.checked(v2,v12)
  v14:u64 = int.add.wrap(v11,v13)
  v15:usize = int.cast(v10) {"mode":"wrap"}
  v16:u8 = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store(v0,v15,v16)
  v17:u64 = const() {"value":2}
  v18:u64 = int.add.wrap(v5,v17)
  v19:u64 = const() {"value":15}
  v20:u64 = bit.and(v2,v19)
  v21:u64 = int.add.wrap(v11,v20)
  v22:usize = int.cast(v18) {"mode":"wrap"}
  v23:u8 = int.cast(v21) {"mode":"wrap"}
  _ = buffer.store(v0,v22,v23)
  v24:u64 = const() {"value":3}
  v25:u64 = int.add.wrap(v5,v24)
  _ = buffer.store.u64.le(v1,v4,v25)
  ret(v9)
end
fn f9(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":24}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v2,v5)
  v7:u64 = const() {"value":8}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1,v2,v3) b3(v0,v1,v2,v3)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u64)
  v17:u64 = const() {"value":5}
  v18:u64 = const() {"value":409974761836}
  v19:u64 = const() {"value":0}
  v20:u64 = call(v10,v11,v17,v18,v19,v19,v19) {"function":"f15"}
  jump b3(v9,v10,v11,v12)
block b3(v21:readbuf,v22:mutbuf,v23:mutbuf,v24:u64)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v23,v25)
  v27:u64 = call(v21,v22,v23,v26) {"function":"f17"}
  ret(v27)
end
fn f10(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":32}
  v5:u64 = const() {"value":3345456959416527208}
  v6:u64 = const() {"value":7022361299818394230}
  v7:u64 = const() {"value":8030604430060120110}
  v8:u64 = const() {"value":2321735549685166695}
  v9:u64 = call(v1,v2,v4,v5,v6,v7,v8) {"function":"f15"}
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":1600741985}
  v12:u64 = const() {"value":0}
  v13:u64 = call(v1,v2,v10,v11,v12,v12,v12) {"function":"f15"}
  v14:usize = int.cast(v4) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v2,v14)
  v16:u64 = call(v0,v1,v2,v15) {"function":"f17"}
  v17:u64 = const() {"value":5}
  v18:u64 = const() {"value":470021203551}
  v19:u64 = call(v1,v2,v17,v18,v12,v12,v12) {"function":"f15"}
  v20:u64 = const() {"value":24}
  v21:usize = int.cast(v20) {"mode":"wrap"}
  v22:u64 = buffer.load.u64.le(v2,v21)
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v3,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v2,v25)
  v27:bool = compare.eq(v26,v12)
  branch v27 b1(v0,v1,v2,v3,v22,v26) b2(v0,v1,v2,v3,v22,v26)
block b1(v28:readbuf,v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64)
  v40:u64 = const() {"value":5}
  v41:u64 = const() {"value":431265642079}
  v42:u64 = const() {"value":0}
  v43:u64 = call(v29,v30,v40,v41,v42,v42,v42) {"function":"f15"}
  jump b3(v28,v29,v30,v31,v32,v33)
block b2(v34:readbuf,v35:mutbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v44:u64 = call(v35,v36,v38) {"function":"f22"}
  jump b3(v34,v35,v36,v37,v38,v39)
block b3(v45:readbuf,v46:mutbuf,v47:mutbuf,v48:u64,v49:u64,v50:u64)
  v51:u64 = const() {"value":3}
  v52:u64 = const() {"value":7304287}
  v53:u64 = const() {"value":0}
  v54:u64 = call(v46,v47,v51,v52,v53,v53,v53) {"function":"f15"}
  v55:u64 = call(v46,v47,v49) {"function":"f22"}
  v56:u64 = const() {"value":9}
  v57:u64 = const() {"value":8319400234614023434}
  v58:u64 = const() {"value":40}
  v59:u64 = call(v46,v47,v56,v57,v58,v53,v53) {"function":"f15"}
  v60:u64 = call(v45,v46,v47,v48) {"function":"f9"}
  v61:u64 = const() {"value":5}
  v62:u64 = const() {"value":139291134505}
  v63:u64 = call(v46,v47,v61,v62,v53,v53,v53) {"function":"f15"}
  v64:u64 = call(v45,v46,v47,v48) {"function":"f9"}
  v65:u64 = const() {"value":1}
  v66:u64 = call(v46,v47,v65,v58,v53,v53,v53) {"function":"f15"}
  v67:bool = compare.ne(v50,v53)
  branch v67 b4(v45,v46,v47,v49,v50) b9(v45,v46,v47,v49,v50)
block b4(v68:readbuf,v69:mutbuf,v70:mutbuf,v72:u64,v73:u64)
  v80:u64 = const() {"value":8}
  v81:bool = compare.eq(v72,v80)
  branch v81 b6(v68,v69,v70,v72,v73) b7(v68,v69,v70,v72,v73)
block b6(v82:readbuf,v83:mutbuf,v84:mutbuf,v86:u64,v87:u64)
  v94:u64 = const() {"value":5}
  v95:u64 = const() {"value":215611685496}
  v96:u64 = const() {"value":0}
  v97:u64 = call(v83,v84,v94,v95,v96,v96,v96) {"function":"f15"}
  jump b9(v82,v83,v84,v86,v87)
block b7(v88:readbuf,v89:mutbuf,v90:mutbuf,v92:u64,v93:u64)
  v98:u64 = const() {"value":7}
  v99:u64 = const() {"value":14130327417143670}
  v100:u64 = const() {"value":0}
  v101:u64 = call(v89,v90,v98,v99,v100,v100,v100) {"function":"f15"}
  jump b9(v88,v89,v90,v92,v93)
block b9(v108:readbuf,v109:mutbuf,v110:mutbuf,v112:u64,v113:u64)
  v114:u64 = const() {"value":30}
  v115:u64 = const() {"value":3707913987156680745}
  v116:u64 = const() {"value":7162243372371945778}
  v117:u64 = const() {"value":8389754344641688436}
  v118:u64 = const() {"value":11172856756594}
  v119:u64 = call(v109,v110,v114,v115,v116,v117,v118) {"function":"f15"}
  v120:u64 = const() {"value":2909923954836597858}
  v121:u64 = const() {"value":8314046371846564138}
  v122:u64 = const() {"value":2323048382776818283}
  v123:u64 = const() {"value":35684524912483}
  v124:u64 = call(v109,v110,v114,v120,v121,v122,v123) {"function":"f15"}
  v125:u64 = const() {"value":4}
  v126:u64 = const() {"value":171259186}
  v127:u64 = const() {"value":0}
  v128:u64 = call(v109,v110,v125,v126,v127,v127,v127) {"function":"f15"}
  v129:bool = compare.ne(v113,v127)
  v130:u64 = const() {"value":8}
  v131:bool = compare.eq(v112,v130)
  v132:bool = bool.and(v129,v131)
  branch v132 b10(v108,v109,v110) b12(v108,v109,v110)
block b10(v133:readbuf,v134:mutbuf,v135:mutbuf)
  v145:u64 = const() {"value":28}
  v146:u64 = const() {"value":3707933924449984544}
  v147:u64 = const() {"value":3347416293211709490}
  v148:u64 = const() {"value":7020316288725839457}
  v149:u64 = const() {"value":170486643}
  v150:u64 = call(v134,v135,v145,v146,v147,v148,v149) {"function":"f15"}
  jump b12(v133,v134,v135)
block b12(v151:readbuf,v152:mutbuf,v153:mutbuf)
  v157:u64 = const() {"value":1}
  ret(v157)
end
fn f11(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":2}
  v5:u64 = const() {"value":8224}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v0,v2,v4,v5,v6,v6,v6) {"function":"f14"}
  v8:bool = compare.eq(v7,v6)
  branch v8 b1(v0,v1,v2) b2(v0,v1,v2,v3)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v13:readbuf,v14:mutbuf,v15:mutbuf,v16:u64)
  v18:u64 = call(v13,v15) {"function":"f19"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v18,v19)
  branch v20 b4(v13,v14,v15,v16,v18,v20) b3(v13,v14,v15,v16,v18)
block b3(v21:readbuf,v22:mutbuf,v23:mutbuf,v24:u64,v25:u64)
  v33:u64 = call(v21,v23,v24,v25) {"function":"f6"}
  v34:u64 = const() {"value":0}
  v35:bool = compare.ne(v33,v34)
  jump b4(v21,v22,v23,v24,v25,v35)
block b4(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:bool)
  branch v32 b5(v27,v28,v29) b6(v27,v28,v29,v30,v31)
block b5(v36:readbuf,v37:mutbuf,v38:mutbuf)
  v46:u64 = const() {"value":0}
  ret(v46)
block b6(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:u64)
  v47:u64 = const() {"value":1}
  v48:u64 = const() {"value":58}
  v49:u64 = const() {"value":0}
  v50:u64 = call(v41,v43,v47,v48,v49,v49,v49) {"function":"f14"}
  v51:bool = compare.eq(v50,v49)
  branch v51 b8(v41,v42,v43,v44,v45,v51) b7(v41,v42,v43,v44,v45)
block b7(v52:readbuf,v53:mutbuf,v54:mutbuf,v55:u64,v56:u64)
  v64:u64 = call(v52,v54) {"function":"f21"}
  v65:u64 = const() {"value":24}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v54,v66)
  v68:bool = compare.ne(v64,v67)
  jump b8(v52,v53,v54,v55,v56,v68)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:bool)
  branch v63 b10(v58,v59,v60,v61,v62,v63) b9(v58,v59,v60,v61,v62)
block b9(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64,v73:u64)
  v81:u64 = const() {"value":3}
  v82:u64 = const() {"value":2112800}
  v83:u64 = const() {"value":0}
  v84:u64 = call(v69,v71,v81,v82,v83,v83,v83) {"function":"f14"}
  v85:bool = compare.eq(v84,v83)
  jump b10(v69,v70,v71,v72,v73,v85)
block b10(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64,v79:u64,v80:bool)
  branch v80 b11(v75,v76,v77) b12(v75,v76,v77,v78,v79)
block b11(v86:readbuf,v87:mutbuf,v88:mutbuf)
  v96:u64 = const() {"value":0}
  ret(v96)
block b12(v91:readbuf,v92:mutbuf,v93:mutbuf,v94:u64,v95:u64)
  v97:u64 = const() {"value":5}
  v98:u64 = const() {"value":173617733987}
  v99:u64 = const() {"value":0}
  v100:u64 = call(v91,v93,v97,v98,v99,v99,v99) {"function":"f14"}
  v101:u64 = const() {"value":1}
  v102:bool = compare.eq(v100,v101)
  branch v102 b13(v91,v92,v93,v94,v95) b14(v91,v92,v93,v94,v95)
block b13(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64,v107:u64)
  v113:u64 = call(v103,v105) {"function":"f19"}
  v114:u64 = call(v103,v105,v106,v113) {"function":"f6"}
  v115:u64 = const() {"value":0}
  v116:bool = compare.eq(v114,v115)
  branch v116 b16(v103,v104,v105,v106,v107,v114,v116) b15(v103,v104,v105,v106,v107,v114)
block b14(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64)
  v216:u64 = const() {"value":40}
  v217:usize = int.cast(v216) {"mode":"wrap"}
  v218:u64 = buffer.load.u64.le(v110,v217)
  v219:u64 = const() {"value":81}
  v220:bool = compare.gt(v218,v219)
  branch v220 b25(v108,v109,v110) b26(v108,v109,v110,v111,v112,v218)
block b15(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64)
  v131:u64 = const() {"value":15}
  v132:u64 = const() {"value":7164793138718646313}
  v133:u64 = const() {"value":9634068764256628}
  v134:u64 = const() {"value":0}
  v135:u64 = call(v117,v119,v131,v132,v133,v134,v134) {"function":"f14"}
  v136:bool = compare.eq(v135,v134)
  jump b16(v117,v118,v119,v120,v121,v122,v136)
block b16(v124:readbuf,v125:mutbuf,v126:mutbuf,v127:u64,v128:u64,v129:u64,v130:bool)
  branch v130 b17(v124,v125,v126) b18(v124,v125,v126,v127,v128,v129)
block b17(v137:readbuf,v138:mutbuf,v139:mutbuf)
  v149:u64 = const() {"value":0}
  ret(v149)
block b18(v143:readbuf,v144:mutbuf,v145:mutbuf,v146:u64,v147:u64,v148:u64)
  v150:u64 = call(v143,v145) {"function":"f19"}
  v151:u64 = call(v143,v145,v150) {"function":"f2"}
  v152:u64 = const() {"value":0}
  v153:bool = compare.eq(v151,v152)
  branch v153 b20(v143,v144,v145,v146,v147,v148,v151,v153) b19(v143,v144,v145,v146,v147,v148,v151)
block b19(v154:readbuf,v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64)
  v170:u64 = const() {"value":3}
  v171:u64 = const() {"value":687394}
  v172:u64 = const() {"value":0}
  v173:u64 = call(v154,v156,v170,v171,v172,v172,v172) {"function":"f14"}
  v174:bool = compare.eq(v173,v172)
  jump b20(v154,v155,v156,v157,v158,v159,v160,v174)
block b20(v162:readbuf,v163:mutbuf,v164:mutbuf,v165:u64,v166:u64,v167:u64,v168:u64,v169:bool)
  branch v169 b22(v162,v163,v164,v165,v167,v168,v169) b21(v162,v163,v164,v165,v166,v167,v168)
block b21(v175:readbuf,v176:mutbuf,v177:mutbuf,v178:u64,v179:u64,v180:u64,v181:u64)
  v191:u64 = const() {"value":0}
  v192:u64 = call(v177,v178,v179,v191) {"function":"f7"}
  v193:bool = compare.eq(v192,v191)
  jump b22(v175,v176,v177,v178,v180,v181,v193)
block b22(v183:readbuf,v184:mutbuf,v185:mutbuf,v186:u64,v188:u64,v189:u64,v190:bool)
  branch v190 b23(v183,v184,v185) b24(v183,v184,v185,v186,v188,v189)
block b23(v194:readbuf,v195:mutbuf,v196:mutbuf)
  v208:u64 = const() {"value":0}
  ret(v208)
block b24(v201:readbuf,v202:mutbuf,v203:mutbuf,v204:u64,v206:u64,v207:u64)
  v209:u64 = const() {"value":56}
  v210:u64 = int.add.wrap(v204,v209)
  v211:u64 = const() {"value":0}
  v212:usize = int.cast(v211) {"mode":"wrap"}
  v213:u64 = buffer.load.u64.le(v203,v212)
  v214:usize = int.cast(v210) {"mode":"wrap"}
  _ = buffer.store.u64.le(v203,v214,v213)
  v215:u64 = call(v203,v207,v204,v206) {"function":"f5"}
  ret(v215)
block b25(v221:readbuf,v222:mutbuf,v223:mutbuf)
  v233:u64 = const() {"value":0}
  ret(v233)
block b26(v227:readbuf,v228:mutbuf,v229:mutbuf,v230:u64,v231:u64,v232:u64)
  v234:u64 = const() {"value":2}
  v235:u64 = const() {"value":8224}
  v236:u64 = const() {"value":0}
  v237:u64 = call(v228,v229,v234,v235,v236,v236,v236) {"function":"f15"}
  v238:u64 = call(v228,v229,v232) {"function":"f8"}
  v239:u64 = const() {"value":7}
  v240:u64 = const() {"value":9074407745221946}
  v241:u64 = call(v228,v229,v239,v240,v236,v236,v236) {"function":"f15"}
  v242:u64 = const() {"value":17}
  v243:u64 = const() {"value":2317427963876765539}
  v244:u64 = const() {"value":2478516278289375867}
  v245:u64 = const() {"value":58}
  v246:u64 = call(v227,v229,v242,v243,v244,v245,v236) {"function":"f14"}
  v247:u64 = const() {"value":1}
  v248:bool = compare.eq(v246,v247)
  branch v248 b27(v227,v228,v229,v230,v231,v232) b28(v227,v228,v229,v230,v231,v232)
block b27(v249:readbuf,v250:mutbuf,v251:mutbuf,v252:u64,v253:u64,v254:u64)
  v261:u64 = const() {"value":6}
  v262:u64 = const() {"value":35684524912483}
  v263:u64 = const() {"value":0}
  v264:u64 = call(v250,v251,v261,v262,v263,v263,v263) {"function":"f15"}
  v265:u64 = const() {"value":24}
  v266:usize = int.cast(v265) {"mode":"wrap"}
  v267:u64 = buffer.load.u64.le(v251,v266)
  v268:u64 = call(v249,v250,v251,v267) {"function":"f23"}
  v269:bool = compare.eq(v268,v263)
  branch v269 b30(v249,v250,v251,v252,v253,v254,v269) b29(v249,v250,v251,v252,v253,v254)
block b28(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64)
  v306:u64 = call(v255,v256,v257,v258) {"function":"f12"}
  v307:u64 = const() {"value":0}
  v308:bool = compare.eq(v306,v307)
  branch v308 b33(v255,v256,v257) b34(v255,v256,v257,v258,v259,v260)
block b29(v270:readbuf,v271:mutbuf,v272:mutbuf,v273:u64,v274:u64,v275:u64)
  v284:u64 = const() {"value":2}
  v285:u64 = const() {"value":2685}
  v286:u64 = const() {"value":0}
  v287:u64 = call(v270,v272,v284,v285,v286,v286,v286) {"function":"f14"}
  v288:bool = compare.eq(v287,v286)
  jump b30(v270,v271,v272,v273,v274,v275,v288)
block b30(v277:readbuf,v278:mutbuf,v279:mutbuf,v280:u64,v281:u64,v282:u64,v283:bool)
  branch v283 b31(v277,v278,v279) b32(v277,v278,v279,v280,v281,v282)
block b31(v289:readbuf,v290:mutbuf,v291:mutbuf)
  v301:u64 = const() {"value":0}
  ret(v301)
block b32(v295:readbuf,v296:mutbuf,v297:mutbuf,v298:u64,v299:u64,v300:u64)
  v302:u64 = const() {"value":1}
  v303:u64 = const() {"value":10}
  v304:u64 = const() {"value":0}
  v305:u64 = call(v296,v297,v302,v303,v304,v304,v304) {"function":"f15"}
  jump b38(v295,v296,v297,v298,v299,v300)
block b33(v309:readbuf,v310:mutbuf,v311:mutbuf)
  v321:u64 = const() {"value":0}
  ret(v321)
block b34(v315:readbuf,v316:mutbuf,v317:mutbuf,v318:u64,v319:u64,v320:u64)
  v322:u64 = const() {"value":24}
  v323:usize = int.cast(v322) {"mode":"wrap"}
  v324:u64 = buffer.load.u64.le(v317,v323)
  v325:u64 = const() {"value":8}
  v326:bool = compare.eq(v324,v325)
  branch v326 b35(v315,v316,v317,v318,v319,v320) b38(v315,v316,v317,v318,v319,v320)
block b35(v327:readbuf,v328:mutbuf,v329:mutbuf,v330:u64,v331:u64,v332:u64)
  v339:u64 = const() {"value":2}
  v340:u64 = const() {"value":8224}
  v341:u64 = const() {"value":0}
  v342:u64 = call(v328,v329,v339,v340,v341,v341,v341) {"function":"f15"}
  v343:u64 = const() {"value":1}
  v344:u64 = int.add.wrap(v332,v343)
  v345:u64 = call(v328,v329,v344) {"function":"f8"}
  v346:u64 = const() {"value":15}
  v347:u64 = const() {"value":7070718623462159674}
  v348:u64 = const() {"value":11369424308040809}
  v349:u64 = call(v328,v329,v346,v347,v348,v341,v341) {"function":"f15"}
  v350:u64 = call(v328,v329,v332) {"function":"f8"}
  v351:u64 = const() {"value":7}
  v352:u64 = const() {"value":2860291241110828}
  v353:u64 = call(v328,v329,v351,v352,v341,v341,v341) {"function":"f15"}
  jump b38(v327,v328,v329,v330,v331,v344)
block b38(v360:readbuf,v361:mutbuf,v362:mutbuf,v363:u64,v364:u64,v365:u64)
  v366:u64 = const() {"value":40}
  v367:u64 = const() {"value":1}
  v368:u64 = int.add.wrap(v365,v367)
  v369:usize = int.cast(v366) {"mode":"wrap"}
  _ = buffer.store.u64.le(v362,v369,v368)
  v370:u64 = call(v362,v363,v364,v365) {"function":"f7"}
  ret(v370)
end
fn f12(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":13}
  v5:u64 = const() {"value":3342907191969738345}
  v6:u64 = const() {"value":173684126327}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v0,v2,v4,v5,v6,v7,v7) {"function":"f14"}
  v9:u64 = const() {"value":1}
  v10:bool = compare.eq(v8,v9)
  branch v10 b1(v0,v1,v2,v3) b2(v0,v1,v2,v3)
block b1(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:u64)
  v19:u64 = const() {"value":13}
  v20:u64 = const() {"value":3342907191969738345}
  v21:u64 = const() {"value":173684126327}
  v22:u64 = const() {"value":0}
  v23:u64 = call(v12,v13,v19,v20,v21,v22,v22) {"function":"f15"}
  jump b8(v11,v12,v13,v14)
block b2(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64)
  v24:u64 = const() {"value":13}
  v25:u64 = const() {"value":3342363011023400553}
  v26:u64 = const() {"value":173684126327}
  v27:u64 = const() {"value":0}
  v28:u64 = call(v15,v17,v24,v25,v26,v27,v27) {"function":"f14"}
  v29:u64 = const() {"value":1}
  v30:bool = compare.eq(v28,v29)
  branch v30 b3(v15,v16,v17,v18) b4(v15,v16,v17,v18)
block b3(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64)
  v39:u64 = const() {"value":13}
  v40:u64 = const() {"value":3342363011023400553}
  v41:u64 = const() {"value":173684126327}
  v42:u64 = const() {"value":0}
  v43:u64 = call(v32,v33,v39,v40,v41,v42,v42) {"function":"f15"}
  jump b8(v31,v32,v33,v34)
block b4(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:u64)
  v44:u64 = const() {"value":13}
  v45:u64 = const() {"value":3345177735020703337}
  v46:u64 = const() {"value":173684126327}
  v47:u64 = const() {"value":0}
  v48:u64 = call(v35,v37,v44,v45,v46,v47,v47) {"function":"f14"}
  v49:u64 = const() {"value":1}
  v50:bool = compare.eq(v48,v49)
  branch v50 b5(v35,v36,v37,v38) b6(v35,v36,v37)
block b5(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64)
  v59:u64 = const() {"value":13}
  v60:u64 = const() {"value":3345177735020703337}
  v61:u64 = const() {"value":173684126327}
  v62:u64 = const() {"value":0}
  v63:u64 = call(v52,v53,v59,v60,v61,v62,v62) {"function":"f15"}
  jump b8(v51,v52,v53,v54)
block b6(v55:readbuf,v56:mutbuf,v57:mutbuf)
  v64:u64 = const() {"value":0}
  ret(v64)
block b8(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64)
  v73:u64 = call(v69,v71) {"function":"f19"}
  v74:u64 = call(v69,v71,v72,v73) {"function":"f6"}
  v75:u64 = const() {"value":0}
  v76:bool = compare.eq(v74,v75)
  branch v76 b10(v69,v70,v71,v72,v74,v76) b9(v69,v70,v71,v72,v74)
block b9(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64)
  v89:u64 = const() {"value":1}
  v90:u64 = const() {"value":44}
  v91:u64 = const() {"value":0}
  v92:u64 = call(v77,v79,v89,v90,v91,v91,v91) {"function":"f14"}
  v93:bool = compare.eq(v92,v91)
  jump b10(v77,v78,v79,v80,v81,v93)
block b10(v83:readbuf,v84:mutbuf,v85:mutbuf,v86:u64,v87:u64,v88:bool)
  branch v88 b11(v83,v84,v85) b12(v83,v84,v85,v86,v87)
block b11(v94:readbuf,v95:mutbuf,v96:mutbuf)
  v104:u64 = const() {"value":0}
  ret(v104)
block b12(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64)
  v105:u64 = call(v99,v101) {"function":"f19"}
  v106:u64 = call(v99,v101,v102,v105) {"function":"f6"}
  v107:u64 = const() {"value":0}
  v108:bool = compare.eq(v106,v107)
  branch v108 b14(v99,v100,v101,v103,v106,v108) b13(v99,v100,v101,v103,v106)
block b13(v109:readbuf,v110:mutbuf,v111:mutbuf,v113:u64,v114:u64)
  v123:u64 = const() {"value":2}
  v124:u64 = const() {"value":2601}
  v125:u64 = const() {"value":0}
  v126:u64 = call(v109,v111,v123,v124,v125,v125,v125) {"function":"f14"}
  v127:bool = compare.eq(v126,v125)
  jump b14(v109,v110,v111,v113,v114,v127)
block b14(v116:readbuf,v117:mutbuf,v118:mutbuf,v120:u64,v121:u64,v122:bool)
  branch v122 b15(v116,v117,v118) b16(v116,v117,v118,v120,v121)
block b15(v128:readbuf,v129:mutbuf,v130:mutbuf)
  v140:u64 = const() {"value":0}
  ret(v140)
block b16(v134:readbuf,v135:mutbuf,v136:mutbuf,v138:u64,v139:u64)
  v141:u64 = call(v135,v136,v138) {"function":"f8"}
  v142:u64 = const() {"value":1}
  v143:u64 = const() {"value":44}
  v144:u64 = const() {"value":0}
  v145:u64 = call(v135,v136,v142,v143,v144,v144,v144) {"function":"f15"}
  v146:u64 = call(v135,v136,v139) {"function":"f8"}
  v147:u64 = const() {"value":2}
  v148:u64 = const() {"value":2601}
  v149:u64 = call(v135,v136,v147,v148,v144,v144,v144) {"function":"f15"}
  ret(v149)
end
fn f13(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f14(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v32:u64 = call(v14,v21,v16) {"function":"f13"}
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
  v74:u64 = call(v53,v72,v73) {"function":"f13"}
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
  v116:u64 = call(v95,v114,v115) {"function":"f13"}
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
  v158:u64 = call(v137,v156,v157) {"function":"f13"}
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
fn f15(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f16(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f17(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":8}
  v5:u64 = int.shr.checked(v3,v4)
  v6:u64 = const() {"value":255}
  v7:u64 = bit.and(v3,v6)
  v8:u64 = call(v0,v1,v2,v5,v7) {"function":"f16"}
  ret(v8)
end
fn f18(v0:u64) -> (bool) effects(read,write,trap) entry(b0)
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
fn f19(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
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
  v19:bool = call(v18) {"function":"f18"}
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
  v49:bool = call(v48) {"function":"f18"}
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
fn f20(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f21(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":2}
  v3:u64 = const() {"value":14453}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4,v4) {"function":"f14"}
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
  v16:u64 = call(v10,v11,v13,v14,v15,v15,v15) {"function":"f14"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v16,v17)
  v19:u64 = const() {"value":32}
  v20:u64 = select(v18,v19,v15)
  ret(v20)
end
fn f22(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":8}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":3}
  v12:u64 = const() {"value":3700063}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v5,v6,v11,v12,v13,v13,v13) {"function":"f15"}
  ret(v14)
block b2(v8:mutbuf,v9:mutbuf)
  v15:u64 = const() {"value":4}
  v16:u64 = const() {"value":842233183}
  v17:u64 = const() {"value":0}
  v18:u64 = call(v8,v9,v15,v16,v17,v17,v17) {"function":"f15"}
  ret(v18)
end
fn f23(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v196:u64 = call(v185,v186,v187,v189,v195) {"function":"f16"}
  ret(v196)
end
