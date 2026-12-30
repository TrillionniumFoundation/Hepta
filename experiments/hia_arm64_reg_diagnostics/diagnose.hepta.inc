hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":4096}
  v6:bool = compare.lt(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v13:u64 = const() {"value":4294967295}
  v14:u32 = int.cast(v13) {"mode":"wrap"}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v15:usize = buffer.len(v10)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":17}
  v18:bool = compare.lt(v16,v17)
  v19:u64 = const() {"value":4096}
  v20:bool = compare.gt(v16,v19)
  v21:bool = bool.or(v18,v20)
  branch v21 b3(v10,v11,v12,v16) b4(v10,v11,v12,v16)
block b3(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:u64)
  v30:u64 = const() {"value":1}
  v31:u64 = const() {"value":0}
  v32:u32 = call(v23,v30,v31,v31,v31,v31,v25) {"function":"f1"}
  ret(v32)
block b4(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64)
  v33:u64 = const() {"value":0}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u64 = buffer.load.u64.le(v26,v34)
  v36:u64 = const() {"value":3616468863836834120}
  v37:bool = compare.ne(v35,v36)
  branch v37 b6(v26,v27,v28,v29,v37) b5(v26,v27,v28,v29)
block b5(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64)
  v48:u64 = const() {"value":8}
  v49:usize = int.cast(v48) {"mode":"wrap"}
  v50:u8 = buffer.load(v38,v49)
  v51:u64 = int.cast(v50) {"mode":"wrap"}
  v52:u64 = const() {"value":32}
  v53:bool = compare.ne(v51,v52)
  jump b6(v38,v39,v40,v41,v53)
block b6(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:bool)
  branch v47 b7(v43,v44,v45) b8(v43,v44,v45,v46)
block b7(v54:readbuf,v55:mutbuf,v56:mutbuf)
  v62:u64 = const() {"value":2}
  v63:u64 = const() {"value":0}
  v64:u32 = call(v55,v62,v63,v63,v63,v63,v63) {"function":"f1"}
  ret(v64)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64)
  v65:u64 = const() {"value":9}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u8 = buffer.load(v58,v66)
  v68:u64 = int.cast(v67) {"mode":"wrap"}
  v69:u64 = const() {"value":49}
  v70:bool = compare.lt(v68,v69)
  branch v70 b10(v58,v59,v60,v61,v68,v70) b9(v58,v59,v60,v61,v68)
block b9(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:u64,v75:u64)
  v83:u64 = const() {"value":54}
  v84:bool = compare.gt(v75,v83)
  jump b10(v71,v72,v73,v74,v75,v84)
block b10(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:bool)
  branch v82 b12(v77,v78,v79,v80,v81,v82) b11(v77,v78,v79,v80,v81)
block b11(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64)
  v97:u64 = const() {"value":10}
  v98:usize = int.cast(v97) {"mode":"wrap"}
  v99:u8 = buffer.load(v85,v98)
  v100:u64 = int.cast(v99) {"mode":"wrap"}
  v101:u64 = const() {"value":32}
  v102:bool = compare.ne(v100,v101)
  jump b12(v85,v86,v87,v88,v89,v102)
block b12(v91:readbuf,v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:bool)
  branch v96 b13(v91,v92,v93,v95) b14(v91,v92,v93,v94,v95)
block b13(v103:readbuf,v104:mutbuf,v105:mutbuf,v107:u64)
  v113:u64 = const() {"value":3}
  v114:u64 = const() {"value":9}
  v115:u64 = const() {"value":0}
  v116:u32 = call(v104,v113,v114,v115,v115,v115,v107) {"function":"f1"}
  ret(v116)
block b14(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64)
  v117:u64 = const() {"value":11}
  jump b15(v108,v109,v110,v111,v112,v117)
block b15(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64)
  v124:bool = compare.lt(v123,v121)
  branch v124 b16(v118,v119,v120,v121,v122,v123) b17(v118,v119,v120,v121,v122,v123,v124)
block b16(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64)
  v139:usize = int.cast(v130) {"mode":"wrap"}
  v140:u8 = buffer.load(v125,v139)
  v141:u64 = int.cast(v140) {"mode":"wrap"}
  v142:u64 = const() {"value":10}
  v143:bool = compare.ne(v141,v142)
  jump b17(v125,v126,v127,v128,v129,v130,v143)
block b17(v132:readbuf,v133:mutbuf,v134:mutbuf,v135:u64,v136:u64,v137:u64,v138:bool)
  branch v138 b18(v132,v133,v134,v135,v136,v137) b19(v132,v133,v134,v135,v136,v137)
block b18(v144:readbuf,v145:mutbuf,v146:mutbuf,v147:u64,v148:u64,v149:u64)
  v156:usize = int.cast(v149) {"mode":"wrap"}
  v157:u8 = buffer.load(v144,v156)
  v158:u64 = int.cast(v157) {"mode":"wrap"}
  v159:u64 = const() {"value":65}
  v160:bool = compare.lt(v158,v159)
  v161:u64 = const() {"value":90}
  v162:bool = compare.gt(v158,v161)
  v163:bool = bool.or(v160,v162)
  v164:u64 = const() {"value":97}
  v165:bool = compare.lt(v158,v164)
  v166:u64 = const() {"value":122}
  v167:bool = compare.gt(v158,v166)
  v168:bool = bool.or(v165,v167)
  v169:bool = bool.and(v163,v168)
  branch v169 b20(v144,v145,v146,v147,v148,v149,v158) b24(v144,v145,v146,v147,v148,v149)
block b19(v150:readbuf,v151:mutbuf,v152:mutbuf,v153:u64,v154:u64,v155:u64)
  v221:u64 = const() {"value":11}
  v222:bool = compare.eq(v155,v221)
  v223:u64 = const() {"value":74}
  v224:bool = compare.gt(v155,v223)
  v225:bool = bool.or(v222,v224)
  v226:bool = compare.ge(v155,v153)
  v227:bool = bool.or(v225,v226)
  branch v227 b25(v150,v151,v152,v155) b26(v150,v151,v152,v154,v155)
block b20(v170:readbuf,v171:mutbuf,v172:mutbuf,v173:u64,v174:u64,v175:u64,v176:u64)
  v184:u64 = const() {"value":11}
  v185:bool = compare.eq(v175,v184)
  v186:u64 = const() {"value":95}
  v187:bool = compare.ne(v176,v186)
  v188:u64 = const() {"value":48}
  v189:bool = compare.lt(v176,v188)
  v190:u64 = const() {"value":57}
  v191:bool = compare.gt(v176,v190)
  v192:bool = bool.or(v189,v191)
  v193:bool = bool.and(v187,v192)
  v194:bool = bool.or(v185,v193)
  branch v194 b22(v170,v171,v172,v175,v176) b24(v170,v171,v172,v173,v174,v175)
block b22(v195:readbuf,v196:mutbuf,v197:mutbuf,v200:u64,v201:u64)
  v209:u64 = const() {"value":4}
  v210:u64 = const() {"value":0}
  v211:u32 = call(v196,v209,v200,v210,v210,v210,v201) {"function":"f1"}
  ret(v211)
block b24(v212:readbuf,v213:mutbuf,v214:mutbuf,v215:u64,v216:u64,v217:u64)
  v219:u64 = const() {"value":1}
  v220:u64 = int.add.wrap(v217,v219)
  jump b15(v212,v213,v214,v215,v216,v220)
block b25(v228:readbuf,v229:mutbuf,v230:mutbuf,v233:u64)
  v240:u64 = const() {"value":5}
  v241:u64 = const() {"value":0}
  v242:u64 = const() {"value":11}
  v243:u64 = int.sub.wrap(v233,v242)
  v244:u32 = call(v229,v240,v233,v241,v241,v241,v243) {"function":"f1"}
  ret(v244)
block b26(v234:readbuf,v235:mutbuf,v236:mutbuf,v238:u64,v239:u64)
  v245:u64 = const() {"value":1}
  v246:u64 = int.add.wrap(v239,v245)
  v247:u64 = const() {"value":48}
  v248:u64 = int.sub.wrap(v238,v247)
  v249:u64 = const() {"value":56}
  v250:u32 = call(v234,v235,v246,v248,v249) {"function":"f2"}
  ret(v250)
end
fn f1(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":0}
  v8:u64 = const() {"value":3622936208176400712}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":8}
  v11:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v11,v1)
  v12:u64 = const() {"value":16}
  v13:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v2)
  v14:u64 = const() {"value":24}
  v15:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v3)
  v16:u64 = const() {"value":32}
  v17:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v4)
  v18:u64 = const() {"value":40}
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v19,v5)
  v20:u64 = const() {"value":48}
  v21:usize = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v6)
  v22:bool = compare.eq(v1,v7)
  v23:u64 = const() {"value":56}
  v24:u64 = int.add.wrap(v23,v6)
  v25:u32 = int.cast(v24) {"mode":"wrap"}
  v26:u32 = int.cast(v23) {"mode":"wrap"}
  v27:u32 = select(v22,v25,v26)
  ret(v27)
end
fn f2(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:usize = buffer.len(v0)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":1}
  v8:u64 = int.shl.checked(v7,v3)
  v9:u64 = int.sub.wrap(v8,v7)
  v10:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v4,v6,v9,v10,v10)
block b1(v11:readbuf,v12:mutbuf,v13:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64)
  v20:u64 = const() {"value":4}
  v21:u64 = int.add.wrap(v13,v20)
  v22:bool = compare.le(v21,v16)
  branch v22 b2(v11,v12,v13,v15,v16,v17,v18,v19) b3(v11,v12,v13,v16,v17,v18,v19)
block b2(v23:readbuf,v24:mutbuf,v25:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v41:u64 = const() {"value":4}
  v42:u64 = int.add.wrap(v25,v41)
  v43:bool = compare.eq(v42,v28)
  branch v43 b4(v23,v24,v25,v27,v28,v29,v30,v31) b5(v23,v24,v25,v27,v28,v29,v30,v31)
block b3(v32:readbuf,v33:mutbuf,v34:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v2490:u64 = const() {"value":21}
  v2491:u64 = int.sub.wrap(v37,v34)
  v2492:u32 = call(v33,v2490,v34,v40,v38,v39,v2491) {"function":"f1"}
  ret(v2492)
block b4(v44:readbuf,v45:mutbuf,v46:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v62:usize = int.cast(v46) {"mode":"wrap"}
  v63:u8 = buffer.load(v44,v62)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:u64 = const() {"value":114}
  v66:bool = compare.ne(v64,v65)
  branch v66 b7(v44,v45,v46,v48,v49,v50,v51,v52,v66) b6(v44,v45,v46,v48,v49,v50,v51,v52)
block b5(v53:readbuf,v54:mutbuf,v55:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v177:u64 = const() {"value":128}
  v178:bool = compare.ge(v61,v177)
  branch v178 b14(v53,v54,v55,v59,v60,v61) b15(v53,v54,v55,v57,v58,v59,v60,v61)
block b6(v67:readbuf,v68:mutbuf,v69:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64)
  v87:u64 = const() {"value":1}
  v88:u64 = int.add.wrap(v69,v87)
  v89:usize = int.cast(v88) {"mode":"wrap"}
  v90:u8 = buffer.load(v67,v89)
  v91:u64 = int.cast(v90) {"mode":"wrap"}
  v92:u64 = const() {"value":101}
  v93:bool = compare.ne(v91,v92)
  jump b7(v67,v68,v69,v71,v72,v73,v74,v75,v93)
block b7(v77:readbuf,v78:mutbuf,v79:u64,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:bool)
  branch v86 b9(v77,v78,v79,v81,v82,v83,v84,v85,v86) b8(v77,v78,v79,v81,v82,v83,v84,v85)
block b8(v94:readbuf,v95:mutbuf,v96:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64)
  v114:u64 = const() {"value":2}
  v115:u64 = int.add.wrap(v96,v114)
  v116:usize = int.cast(v115) {"mode":"wrap"}
  v117:u8 = buffer.load(v94,v116)
  v118:u64 = int.cast(v117) {"mode":"wrap"}
  v119:u64 = const() {"value":116}
  v120:bool = compare.ne(v118,v119)
  jump b9(v94,v95,v96,v98,v99,v100,v101,v102,v120)
block b9(v104:readbuf,v105:mutbuf,v106:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:bool)
  branch v113 b11(v104,v105,v106,v108,v109,v110,v111,v112,v113) b10(v104,v105,v106,v108,v109,v110,v111,v112)
block b10(v121:readbuf,v122:mutbuf,v123:u64,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64)
  v141:u64 = const() {"value":3}
  v142:u64 = int.add.wrap(v123,v141)
  v143:usize = int.cast(v142) {"mode":"wrap"}
  v144:u8 = buffer.load(v121,v143)
  v145:u64 = int.cast(v144) {"mode":"wrap"}
  v146:u64 = const() {"value":10}
  v147:bool = compare.ne(v145,v146)
  jump b11(v121,v122,v123,v125,v126,v127,v128,v129,v147)
block b11(v131:readbuf,v132:mutbuf,v133:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64,v140:bool)
  branch v140 b12(v131,v132,v133,v137,v138,v139) b13(v131,v132,v135,v136,v137,v138,v139)
block b12(v148:readbuf,v149:mutbuf,v150:u64,v154:u64,v155:u64,v156:u64)
  v166:u64 = const() {"value":6}
  v167:u64 = const() {"value":0}
  v168:u32 = call(v149,v166,v150,v156,v154,v155,v167) {"function":"f1"}
  ret(v168)
block b13(v157:readbuf,v158:mutbuf,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64)
  v169:u64 = const() {"value":3596551104}
  v170:usize = int.cast(v161) {"mode":"wrap"}
  _ = buffer.store.u64.le(v158,v170,v169)
  v171:u64 = const() {"value":0}
  v172:u64 = const() {"value":4}
  v173:u64 = int.add.wrap(v161,v172)
  v174:u64 = const() {"value":56}
  v175:u64 = int.sub.wrap(v173,v174)
  v176:u32 = call(v158,v171,v162,v165,v163,v164,v175) {"function":"f1"}
  ret(v176)
block b14(v179:readbuf,v180:mutbuf,v181:u64,v185:u64,v186:u64,v187:u64)
  v197:u64 = const() {"value":7}
  v198:u64 = const() {"value":128}
  v199:u32 = call(v180,v197,v181,v187,v185,v186,v198) {"function":"f1"}
  ret(v199)
block b15(v188:readbuf,v189:mutbuf,v190:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64)
  v200:u64 = const() {"value":1}
  v201:u64 = int.add.wrap(v196,v200)
  v202:u64 = const() {"value":0}
  jump b16(v188,v189,v190,v192,v193,v194,v195,v201,v190,v202)
block b16(v203:readbuf,v204:mutbuf,v205:u64,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64)
  v214:bool = compare.lt(v205,v208)
  branch v214 b17(v203,v204,v205,v207,v208,v209,v210,v211,v212,v213) b18(v203,v204,v205,v207,v208,v209,v210,v211,v212,v213,v214)
block b17(v215:readbuf,v216:mutbuf,v217:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64)
  v239:usize = int.cast(v217) {"mode":"wrap"}
  v240:u8 = buffer.load(v215,v239)
  v241:u64 = int.cast(v240) {"mode":"wrap"}
  v242:u64 = const() {"value":32}
  v243:bool = compare.ne(v241,v242)
  jump b18(v215,v216,v217,v219,v220,v221,v222,v223,v224,v225,v243)
block b18(v227:readbuf,v228:mutbuf,v229:u64,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64,v238:bool)
  branch v238 b19(v227,v228,v229,v231,v232,v233,v234,v235,v236,v237) b20(v227,v228,v229,v231,v232,v233,v234,v235,v236,v237)
block b19(v244:readbuf,v245:mutbuf,v246:u64,v248:u64,v249:u64,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64)
  v266:usize = int.cast(v246) {"mode":"wrap"}
  v267:u8 = buffer.load(v244,v266)
  v268:u64 = int.cast(v267) {"mode":"wrap"}
  v269:u64 = const() {"value":33}
  v270:bool = compare.lt(v268,v269)
  v271:u64 = const() {"value":126}
  v272:bool = compare.gt(v268,v271)
  v273:bool = bool.or(v270,v272)
  v274:u64 = int.sub.wrap(v246,v253)
  v275:u64 = const() {"value":7}
  v276:bool = compare.ge(v274,v275)
  v277:bool = bool.or(v273,v276)
  branch v277 b21(v244,v245,v246,v250,v251,v252,v268) b22(v244,v245,v246,v248,v249,v250,v251,v252,v253,v254,v268)
block b20(v255:readbuf,v256:mutbuf,v257:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64)
  v311:u64 = call(v265) {"function":"f3"}
  v312:u64 = const() {"value":32}
  v313:u64 = int.shr.checked(v311,v312)
  v314:u64 = const() {"value":0}
  v315:bool = compare.eq(v313,v314)
  branch v315 b23(v255,v256,v261,v262,v263,v264,v265) b24(v255,v256,v257,v259,v260,v261,v262,v263,v264,v311,v313)
block b21(v278:readbuf,v279:mutbuf,v280:u64,v284:u64,v285:u64,v286:u64,v289:u64)
  v302:u64 = const() {"value":8}
  v303:u64 = const() {"value":1}
  v304:u64 = int.sub.wrap(v286,v303)
  v305:u32 = call(v279,v302,v280,v304,v284,v285,v289) {"function":"f1"}
  ret(v305)
block b22(v290:readbuf,v291:mutbuf,v292:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64)
  v306:u64 = const() {"value":8}
  v307:u64 = int.shl.checked(v300,v306)
  v308:u64 = bit.or(v307,v301)
  v309:u64 = const() {"value":1}
  v310:u64 = int.add.wrap(v292,v309)
  jump b16(v290,v291,v310,v294,v295,v296,v297,v298,v299,v308)
block b23(v316:readbuf,v317:mutbuf,v322:u64,v323:u64,v324:u64,v325:u64,v326:u64)
  v342:u64 = const() {"value":9}
  v343:u64 = const() {"value":1}
  v344:u64 = int.sub.wrap(v324,v343)
  v345:u32 = call(v317,v342,v325,v344,v322,v323,v326) {"function":"f1"}
  ret(v345)
block b24(v329:readbuf,v330:mutbuf,v331:u64,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64,v340:u64,v341:u64)
  v346:u64 = const() {"value":4294967295}
  v347:u64 = bit.and(v340,v346)
  v348:u64 = const() {"value":3}
  v349:u64 = const() {"value":1}
  v350:bool = compare.eq(v341,v349)
  v351:u64 = const() {"value":7}
  v352:bool = compare.eq(v341,v351)
  v353:bool = bool.or(v350,v352)
  branch v353 b25(v329,v330,v331,v333,v334,v335,v336,v337,v338,v341,v347) b26(v329,v330,v331,v333,v334,v335,v336,v337,v338,v341,v347,v348)
block b25(v354:readbuf,v355:mutbuf,v356:u64,v358:u64,v359:u64,v360:u64,v361:u64,v362:u64,v363:u64,v366:u64,v367:u64)
  v384:u64 = const() {"value":1}
  jump b30(v354,v355,v356,v358,v359,v360,v361,v362,v363,v366,v367,v384)
block b26(v369:readbuf,v370:mutbuf,v371:u64,v373:u64,v374:u64,v375:u64,v376:u64,v377:u64,v378:u64,v381:u64,v382:u64,v383:u64)
  v385:u64 = const() {"value":2}
  v386:bool = compare.eq(v381,v385)
  v387:u64 = const() {"value":5}
  v388:bool = compare.eq(v381,v387)
  v389:bool = bool.or(v386,v388)
  v390:u64 = const() {"value":8}
  v391:bool = compare.eq(v381,v390)
  v392:bool = bool.or(v389,v391)
  v393:u64 = const() {"value":10}
  v394:bool = compare.eq(v381,v393)
  v395:bool = bool.or(v392,v394)
  branch v395 b27(v369,v370,v371,v373,v374,v375,v376,v377,v378,v381,v382) b28(v369,v370,v371,v373,v374,v375,v376,v377,v378,v381,v382,v383)
block b27(v396:readbuf,v397:mutbuf,v398:u64,v400:u64,v401:u64,v402:u64,v403:u64,v404:u64,v405:u64,v408:u64,v409:u64)
  v426:u64 = const() {"value":2}
  jump b30(v396,v397,v398,v400,v401,v402,v403,v404,v405,v408,v409,v426)
block b28(v411:readbuf,v412:mutbuf,v413:u64,v415:u64,v416:u64,v417:u64,v418:u64,v419:u64,v420:u64,v423:u64,v424:u64,v425:u64)
  v427:u64 = const() {"value":4}
  v428:bool = compare.eq(v423,v427)
  v429:u64 = select(v428,v427,v425)
  jump b30(v411,v412,v413,v415,v416,v417,v418,v419,v420,v423,v424,v429)
block b30(v445:readbuf,v446:mutbuf,v447:u64,v449:u64,v450:u64,v451:u64,v452:u64,v453:u64,v454:u64,v457:u64,v458:u64,v459:u64)
  v460:u64 = const() {"value":0}
  jump b31(v445,v446,v447,v449,v450,v451,v452,v453,v454,v457,v458,v459,v460,v460)
block b31(v461:readbuf,v462:mutbuf,v463:u64,v465:u64,v466:u64,v467:u64,v468:u64,v469:u64,v470:u64,v473:u64,v474:u64,v475:u64,v476:u64,v477:u64)
  v478:bool = compare.lt(v477,v475)
  branch v478 b32(v461,v462,v463,v465,v466,v467,v468,v469,v470,v473,v474,v475,v476,v477) b33(v461,v462,v463,v465,v466,v467,v468,v469,v470,v473,v474,v476)
block b32(v479:readbuf,v480:mutbuf,v481:u64,v483:u64,v484:u64,v485:u64,v486:u64,v487:u64,v488:u64,v491:u64,v492:u64,v493:u64,v494:u64,v495:u64)
  v513:u64 = const() {"value":3}
  v514:u64 = int.add.wrap(v481,v513)
  v515:bool = compare.gt(v514,v484)
  branch v515 b35(v479,v480,v481,v483,v484,v485,v486,v487,v488,v491,v492,v493,v494,v495,v515) b34(v479,v480,v481,v483,v484,v485,v486,v487,v488,v491,v492,v493,v494,v495)
block b33(v496:readbuf,v497:mutbuf,v498:u64,v500:u64,v501:u64,v502:u64,v503:u64,v504:u64,v505:u64,v508:u64,v509:u64,v511:u64)
  v813:u64 = const() {"value":15}
  v814:u64 = bit.and(v511,v813)
  v815:u64 = const() {"value":4}
  v816:u64 = int.shr.checked(v511,v815)
  v817:u64 = bit.and(v816,v813)
  v818:u64 = const() {"value":8}
  v819:u64 = int.shr.checked(v511,v818)
  v820:u64 = bit.and(v819,v813)
  v821:u64 = const() {"value":12}
  v822:u64 = int.shr.checked(v511,v821)
  v823:u64 = const() {"value":0}
  v824:u64 = const() {"value":1}
  v825:bool = compare.eq(v508,v824)
  v826:u64 = const() {"value":5}
  v827:bool = compare.eq(v508,v826)
  v828:bool = bool.or(v825,v827)
  v829:u64 = const() {"value":6}
  v830:bool = compare.eq(v508,v829)
  v831:bool = bool.or(v828,v830)
  v832:u64 = const() {"value":10}
  v833:bool = compare.eq(v508,v832)
  v834:bool = bool.or(v831,v833)
  branch v834 b47(v496,v497,v498,v500,v501,v502,v503,v504,v505,v508,v509,v814,v817,v820,v822,v823) b66(v496,v497,v498,v500,v501,v502,v503,v504,v505,v508,v509,v814,v817,v820,v822,v823,v823)
block b34(v516:readbuf,v517:mutbuf,v518:u64,v520:u64,v521:u64,v522:u64,v523:u64,v524:u64,v525:u64,v528:u64,v529:u64,v530:u64,v531:u64,v532:u64)
  v552:usize = int.cast(v518) {"mode":"wrap"}
  v553:u8 = buffer.load(v516,v552)
  v554:u64 = int.cast(v553) {"mode":"wrap"}
  v555:u64 = const() {"value":32}
  v556:bool = compare.ne(v554,v555)
  jump b35(v516,v517,v518,v520,v521,v522,v523,v524,v525,v528,v529,v530,v531,v532,v556)
block b35(v534:readbuf,v535:mutbuf,v536:u64,v538:u64,v539:u64,v540:u64,v541:u64,v542:u64,v543:u64,v546:u64,v547:u64,v548:u64,v549:u64,v550:u64,v551:bool)
  branch v551 b37(v534,v535,v536,v538,v539,v540,v541,v542,v543,v546,v547,v548,v549,v550,v551) b36(v534,v535,v536,v538,v539,v540,v541,v542,v543,v546,v547,v548,v549,v550)
block b36(v557:readbuf,v558:mutbuf,v559:u64,v561:u64,v562:u64,v563:u64,v564:u64,v565:u64,v566:u64,v569:u64,v570:u64,v571:u64,v572:u64,v573:u64)
  v593:u64 = const() {"value":1}
  v594:u64 = int.add.wrap(v559,v593)
  v595:usize = int.cast(v594) {"mode":"wrap"}
  v596:u8 = buffer.load(v557,v595)
  v597:u64 = int.cast(v596) {"mode":"wrap"}
  v598:u64 = const() {"value":119}
  v599:bool = compare.ne(v597,v598)
  jump b37(v557,v558,v559,v561,v562,v563,v564,v565,v566,v569,v570,v571,v572,v573,v599)
block b37(v575:readbuf,v576:mutbuf,v577:u64,v579:u64,v580:u64,v581:u64,v582:u64,v583:u64,v584:u64,v587:u64,v588:u64,v589:u64,v590:u64,v591:u64,v592:bool)
  branch v592 b38(v575,v576,v577,v581,v582,v583,v591) b39(v575,v576,v577,v579,v580,v581,v582,v583,v584,v587,v588,v589,v590,v591)
block b38(v600:readbuf,v601:mutbuf,v602:u64,v606:u64,v607:u64,v608:u64,v616:u64)
  v634:u64 = const() {"value":10}
  v635:u64 = const() {"value":1}
  v636:u64 = int.sub.wrap(v608,v635)
  v637:u32 = call(v601,v634,v602,v636,v606,v607,v616) {"function":"f1"}
  ret(v637)
block b39(v617:readbuf,v618:mutbuf,v619:u64,v621:u64,v622:u64,v623:u64,v624:u64,v625:u64,v626:u64,v629:u64,v630:u64,v631:u64,v632:u64,v633:u64)
  v638:u64 = const() {"value":2}
  v639:u64 = int.add.wrap(v619,v638)
  v640:usize = int.cast(v639) {"mode":"wrap"}
  v641:u8 = buffer.load(v617,v640)
  v642:u64 = int.cast(v641) {"mode":"wrap"}
  v643:u64 = const() {"value":48}
  v644:bool = compare.lt(v642,v643)
  v645:u64 = const() {"value":57}
  v646:bool = compare.gt(v642,v645)
  v647:bool = bool.or(v644,v646)
  branch v647 b40(v617,v618,v619,v623,v624,v625,v633) b41(v617,v618,v619,v621,v622,v623,v624,v625,v626,v629,v630,v631,v632,v633,v642)
block b40(v648:readbuf,v649:mutbuf,v650:u64,v654:u64,v655:u64,v656:u64,v664:u64)
  v684:u64 = const() {"value":11}
  v685:u64 = const() {"value":2}
  v686:u64 = int.add.wrap(v650,v685)
  v687:u64 = const() {"value":1}
  v688:u64 = int.sub.wrap(v656,v687)
  v689:u32 = call(v649,v684,v686,v688,v654,v655,v664) {"function":"f1"}
  ret(v689)
block b41(v666:readbuf,v667:mutbuf,v668:u64,v670:u64,v671:u64,v672:u64,v673:u64,v674:u64,v675:u64,v678:u64,v679:u64,v680:u64,v681:u64,v682:u64,v683:u64)
  v690:u64 = const() {"value":48}
  v691:u64 = int.sub.wrap(v683,v690)
  v692:u64 = const() {"value":0}
  v693:bool = compare.ne(v682,v692)
  v694:u64 = const() {"value":7}
  v695:bool = compare.eq(v678,v694)
  v696:bool = bool.or(v693,v695)
  v697:u64 = const() {"value":8}
  v698:bool = compare.eq(v678,v697)
  v699:bool = bool.or(v696,v698)
  branch v699 b42(v666,v667,v668,v670,v671,v672,v673,v674,v675,v678,v679,v680,v681,v682,v691) b46(v666,v667,v668,v670,v671,v672,v673,v674,v675,v678,v679,v680,v681,v682,v691)
block b42(v700:readbuf,v701:mutbuf,v702:u64,v704:u64,v705:u64,v706:u64,v707:u64,v708:u64,v709:u64,v712:u64,v713:u64,v714:u64,v715:u64,v716:u64,v718:u64)
  v738:u64 = const() {"value":1}
  v739:u64 = int.shl.checked(v738,v718)
  v740:u64 = bit.and(v706,v739)
  v741:u64 = const() {"value":0}
  v742:bool = compare.eq(v740,v741)
  branch v742 b44(v700,v701,v702,v706,v707,v708,v718) b46(v700,v701,v702,v704,v705,v706,v707,v708,v709,v712,v713,v714,v715,v716,v718)
block b44(v743:readbuf,v744:mutbuf,v745:u64,v749:u64,v750:u64,v751:u64,v761:u64)
  v781:u64 = const() {"value":12}
  v782:u64 = const() {"value":1}
  v783:u64 = int.add.wrap(v745,v782)
  v784:u64 = int.sub.wrap(v751,v782)
  v785:u32 = call(v744,v781,v783,v784,v749,v750,v761) {"function":"f1"}
  ret(v785)
block b46(v786:readbuf,v787:mutbuf,v788:u64,v790:u64,v791:u64,v792:u64,v793:u64,v794:u64,v795:u64,v798:u64,v799:u64,v800:u64,v801:u64,v802:u64,v804:u64)
  v805:u64 = const() {"value":4}
  v806:u64 = int.mul.wrap(v802,v805)
  v807:u64 = int.shl.checked(v804,v806)
  v808:u64 = bit.or(v801,v807)
  v809:u64 = const() {"value":1}
  v810:u64 = int.add.wrap(v802,v809)
  v811:u64 = const() {"value":3}
  v812:u64 = int.add.wrap(v788,v811)
  jump b31(v786,v787,v812,v790,v791,v792,v793,v794,v795,v798,v799,v800,v808,v810)
block b47(v835:readbuf,v836:mutbuf,v837:u64,v839:u64,v840:u64,v841:u64,v842:u64,v843:u64,v844:u64,v847:u64,v848:u64,v852:u64,v853:u64,v854:u64,v855:u64,v856:u64)
  v881:u64 = const() {"value":2}
  v882:u64 = int.add.wrap(v837,v881)
  v883:bool = compare.gt(v882,v840)
  branch v883 b50(v835,v836,v837,v839,v840,v841,v842,v843,v844,v847,v848,v852,v853,v854,v855,v856,v883) b49(v835,v836,v837,v839,v840,v841,v842,v843,v844,v847,v848,v852,v853,v854,v855,v856)
block b49(v884:readbuf,v885:mutbuf,v886:u64,v888:u64,v889:u64,v890:u64,v891:u64,v892:u64,v893:u64,v896:u64,v897:u64,v901:u64,v902:u64,v903:u64,v904:u64,v905:u64)
  v932:usize = int.cast(v886) {"mode":"wrap"}
  v933:u8 = buffer.load(v884,v932)
  v934:u64 = int.cast(v933) {"mode":"wrap"}
  v935:u64 = const() {"value":32}
  v936:bool = compare.ne(v934,v935)
  jump b50(v884,v885,v886,v888,v889,v890,v891,v892,v893,v896,v897,v901,v902,v903,v904,v905,v936)
block b50(v908:readbuf,v909:mutbuf,v910:u64,v912:u64,v913:u64,v914:u64,v915:u64,v916:u64,v917:u64,v920:u64,v921:u64,v925:u64,v926:u64,v927:u64,v928:u64,v929:u64,v931:bool)
  branch v931 b51(v908,v909,v910,v914,v915,v916) b52(v908,v909,v910,v912,v913,v914,v915,v916,v917,v920,v921,v925,v926,v927,v928,v929)
block b51(v937:readbuf,v938:mutbuf,v939:u64,v943:u64,v944:u64,v945:u64)
  v983:u64 = const() {"value":13}
  v984:u64 = const() {"value":1}
  v985:u64 = int.sub.wrap(v945,v984)
  v986:u64 = const() {"value":0}
  v987:u32 = call(v938,v983,v939,v985,v943,v944,v986) {"function":"f1"}
  ret(v987)
block b52(v960:readbuf,v961:mutbuf,v962:u64,v964:u64,v965:u64,v966:u64,v967:u64,v968:u64,v969:u64,v972:u64,v973:u64,v977:u64,v978:u64,v979:u64,v980:u64,v981:u64)
  v988:u64 = const() {"value":1}
  v989:u64 = int.add.wrap(v962,v988)
  jump b53(v960,v961,v989,v964,v965,v966,v967,v968,v969,v972,v973,v977,v978,v979,v980,v981,v989)
block b53(v990:readbuf,v991:mutbuf,v992:u64,v994:u64,v995:u64,v996:u64,v997:u64,v998:u64,v999:u64,v1002:u64,v1003:u64,v1007:u64,v1008:u64,v1009:u64,v1010:u64,v1011:u64,v1012:u64)
  v1013:bool = compare.lt(v992,v995)
  branch v1013 b54(v990,v991,v992,v994,v995,v996,v997,v998,v999,v1002,v1003,v1007,v1008,v1009,v1010,v1011,v1012) b55(v990,v991,v992,v994,v995,v996,v997,v998,v999,v1002,v1003,v1007,v1008,v1009,v1010,v1011,v1012,v1013)
block b54(v1014:readbuf,v1015:mutbuf,v1016:u64,v1018:u64,v1019:u64,v1020:u64,v1021:u64,v1022:u64,v1023:u64,v1026:u64,v1027:u64,v1031:u64,v1032:u64,v1033:u64,v1034:u64,v1035:u64,v1036:u64)
  v1062:usize = int.cast(v1016) {"mode":"wrap"}
  v1063:u8 = buffer.load(v1014,v1062)
  v1064:u64 = int.cast(v1063) {"mode":"wrap"}
  v1065:u64 = const() {"value":10}
  v1066:bool = compare.ne(v1064,v1065)
  jump b55(v1014,v1015,v1016,v1018,v1019,v1020,v1021,v1022,v1023,v1026,v1027,v1031,v1032,v1033,v1034,v1035,v1036,v1066)
block b55(v1038:readbuf,v1039:mutbuf,v1040:u64,v1042:u64,v1043:u64,v1044:u64,v1045:u64,v1046:u64,v1047:u64,v1050:u64,v1051:u64,v1055:u64,v1056:u64,v1057:u64,v1058:u64,v1059:u64,v1060:u64,v1061:bool)
  branch v1061 b56(v1038,v1039,v1040,v1042,v1043,v1044,v1045,v1046,v1047,v1050,v1051,v1055,v1056,v1057,v1058,v1059,v1060) b57(v1038,v1039,v1040,v1042,v1043,v1044,v1045,v1046,v1047,v1050,v1051,v1055,v1056,v1057,v1058,v1059,v1060)
block b56(v1067:readbuf,v1068:mutbuf,v1069:u64,v1071:u64,v1072:u64,v1073:u64,v1074:u64,v1075:u64,v1076:u64,v1079:u64,v1080:u64,v1084:u64,v1085:u64,v1086:u64,v1087:u64,v1088:u64,v1089:u64)
  v1113:usize = int.cast(v1069) {"mode":"wrap"}
  v1114:u8 = buffer.load(v1067,v1113)
  v1115:u64 = int.cast(v1114) {"mode":"wrap"}
  v1116:u64 = const() {"value":48}
  v1117:bool = compare.lt(v1115,v1116)
  v1118:u64 = const() {"value":57}
  v1119:bool = compare.gt(v1115,v1118)
  v1120:bool = bool.or(v1117,v1119)
  v1121:u64 = int.sub.wrap(v1069,v1089)
  v1122:u64 = const() {"value":10}
  v1123:bool = compare.ge(v1121,v1122)
  v1124:bool = bool.or(v1120,v1123)
  branch v1124 b58(v1067,v1068,v1069,v1073,v1074,v1075,v1115) b59(v1067,v1068,v1069,v1071,v1072,v1073,v1074,v1075,v1076,v1079,v1080,v1084,v1085,v1086,v1087,v1088,v1089,v1115)
block b57(v1090:readbuf,v1091:mutbuf,v1092:u64,v1094:u64,v1095:u64,v1096:u64,v1097:u64,v1098:u64,v1099:u64,v1102:u64,v1103:u64,v1107:u64,v1108:u64,v1109:u64,v1110:u64,v1111:u64,v1112:u64)
  v1293:bool = compare.eq(v1112,v1092)
  v1294:u64 = const() {"value":4294967295}
  v1295:bool = compare.gt(v1111,v1294)
  v1296:bool = bool.or(v1293,v1295)
  branch v1296 b64(v1090,v1091,v1096,v1097,v1098,v1111,v1112) b66(v1090,v1091,v1092,v1094,v1095,v1096,v1097,v1098,v1099,v1102,v1103,v1107,v1108,v1109,v1110,v1111,v1112)
block b58(v1125:readbuf,v1126:mutbuf,v1127:u64,v1131:u64,v1132:u64,v1133:u64,v1148:u64)
  v1173:u64 = const() {"value":14}
  v1174:u64 = const() {"value":1}
  v1175:u64 = int.sub.wrap(v1133,v1174)
  v1176:u32 = call(v1126,v1173,v1127,v1175,v1131,v1132,v1148) {"function":"f1"}
  ret(v1176)
block b59(v1149:readbuf,v1150:mutbuf,v1151:u64,v1153:u64,v1154:u64,v1155:u64,v1156:u64,v1157:u64,v1158:u64,v1161:u64,v1162:u64,v1166:u64,v1167:u64,v1168:u64,v1169:u64,v1170:u64,v1171:u64,v1172:u64)
  v1177:bool = compare.gt(v1151,v1171)
  branch v1177 b60(v1149,v1150,v1151,v1153,v1154,v1155,v1156,v1157,v1158,v1161,v1162,v1166,v1167,v1168,v1169,v1170,v1171,v1172) b61(v1149,v1150,v1151,v1153,v1154,v1155,v1156,v1157,v1158,v1161,v1162,v1166,v1167,v1168,v1169,v1170,v1171,v1172,v1177)
block b60(v1178:readbuf,v1179:mutbuf,v1180:u64,v1182:u64,v1183:u64,v1184:u64,v1185:u64,v1186:u64,v1187:u64,v1190:u64,v1191:u64,v1195:u64,v1196:u64,v1197:u64,v1198:u64,v1199:u64,v1200:u64,v1201:u64)
  v1228:usize = int.cast(v1200) {"mode":"wrap"}
  v1229:u8 = buffer.load(v1178,v1228)
  v1230:u64 = int.cast(v1229) {"mode":"wrap"}
  v1231:u64 = const() {"value":48}
  v1232:bool = compare.eq(v1230,v1231)
  jump b61(v1178,v1179,v1180,v1182,v1183,v1184,v1185,v1186,v1187,v1190,v1191,v1195,v1196,v1197,v1198,v1199,v1200,v1201,v1232)
block b61(v1203:readbuf,v1204:mutbuf,v1205:u64,v1207:u64,v1208:u64,v1209:u64,v1210:u64,v1211:u64,v1212:u64,v1215:u64,v1216:u64,v1220:u64,v1221:u64,v1222:u64,v1223:u64,v1224:u64,v1225:u64,v1226:u64,v1227:bool)
  branch v1227 b62(v1203,v1204,v1209,v1210,v1211,v1225) b63(v1203,v1204,v1205,v1207,v1208,v1209,v1210,v1211,v1212,v1215,v1216,v1220,v1221,v1222,v1223,v1224,v1225,v1226)
block b62(v1233:readbuf,v1234:mutbuf,v1239:u64,v1240:u64,v1241:u64,v1255:u64)
  v1281:u64 = const() {"value":15}
  v1282:u64 = const() {"value":1}
  v1283:u64 = int.sub.wrap(v1241,v1282)
  v1284:u64 = const() {"value":0}
  v1285:u32 = call(v1234,v1281,v1255,v1283,v1239,v1240,v1284) {"function":"f1"}
  ret(v1285)
block b63(v1257:readbuf,v1258:mutbuf,v1259:u64,v1261:u64,v1262:u64,v1263:u64,v1264:u64,v1265:u64,v1266:u64,v1269:u64,v1270:u64,v1274:u64,v1275:u64,v1276:u64,v1277:u64,v1278:u64,v1279:u64,v1280:u64)
  v1286:u64 = const() {"value":10}
  v1287:u64 = int.mul.wrap(v1278,v1286)
  v1288:u64 = int.add.wrap(v1287,v1280)
  v1289:u64 = const() {"value":48}
  v1290:u64 = int.sub.wrap(v1288,v1289)
  v1291:u64 = const() {"value":1}
  v1292:u64 = int.add.wrap(v1259,v1291)
  jump b53(v1257,v1258,v1292,v1261,v1262,v1263,v1264,v1265,v1266,v1269,v1270,v1274,v1275,v1276,v1277,v1290,v1279)
block b64(v1297:readbuf,v1298:mutbuf,v1303:u64,v1304:u64,v1305:u64,v1318:u64,v1319:u64)
  v1343:u64 = const() {"value":16}
  v1344:u64 = const() {"value":1}
  v1345:u64 = int.sub.wrap(v1305,v1344)
  v1346:u32 = call(v1298,v1343,v1319,v1345,v1303,v1304,v1318) {"function":"f1"}
  ret(v1346)
block b66(v1347:readbuf,v1348:mutbuf,v1349:u64,v1351:u64,v1352:u64,v1353:u64,v1354:u64,v1355:u64,v1356:u64,v1359:u64,v1360:u64,v1364:u64,v1365:u64,v1366:u64,v1367:u64,v1368:u64,v1369:u64)
  v1370:bool = compare.ge(v1349,v1352)
  branch v1370 b68(v1347,v1348,v1349,v1351,v1352,v1353,v1354,v1355,v1356,v1359,v1360,v1364,v1365,v1366,v1367,v1368,v1369,v1370) b67(v1347,v1348,v1349,v1351,v1352,v1353,v1354,v1355,v1356,v1359,v1360,v1364,v1365,v1366,v1367,v1368,v1369)
block b67(v1371:readbuf,v1372:mutbuf,v1373:u64,v1375:u64,v1376:u64,v1377:u64,v1378:u64,v1379:u64,v1380:u64,v1383:u64,v1384:u64,v1388:u64,v1389:u64,v1390:u64,v1391:u64,v1392:u64,v1393:u64)
  v1419:usize = int.cast(v1373) {"mode":"wrap"}
  v1420:u8 = buffer.load(v1371,v1419)
  v1421:u64 = int.cast(v1420) {"mode":"wrap"}
  v1422:u64 = const() {"value":10}
  v1423:bool = compare.ne(v1421,v1422)
  jump b68(v1371,v1372,v1373,v1375,v1376,v1377,v1378,v1379,v1380,v1383,v1384,v1388,v1389,v1390,v1391,v1392,v1393,v1423)
block b68(v1395:readbuf,v1396:mutbuf,v1397:u64,v1399:u64,v1400:u64,v1401:u64,v1402:u64,v1403:u64,v1404:u64,v1407:u64,v1408:u64,v1412:u64,v1413:u64,v1414:u64,v1415:u64,v1416:u64,v1417:u64,v1418:bool)
  branch v1418 b69(v1395,v1396,v1397,v1401,v1402,v1403) b70(v1395,v1396,v1397,v1399,v1400,v1401,v1402,v1403,v1404,v1407,v1408,v1412,v1413,v1414,v1415,v1416,v1417)
block b69(v1424:readbuf,v1425:mutbuf,v1426:u64,v1430:u64,v1431:u64,v1432:u64)
  v1470:u64 = const() {"value":17}
  v1471:u64 = const() {"value":1}
  v1472:u64 = int.sub.wrap(v1432,v1471)
  v1473:u64 = const() {"value":0}
  v1474:u32 = call(v1425,v1470,v1426,v1472,v1430,v1431,v1473) {"function":"f1"}
  ret(v1474)
block b70(v1447:readbuf,v1448:mutbuf,v1449:u64,v1451:u64,v1452:u64,v1453:u64,v1454:u64,v1455:u64,v1456:u64,v1459:u64,v1460:u64,v1464:u64,v1465:u64,v1466:u64,v1467:u64,v1468:u64,v1469:u64)
  v1475:u64 = const() {"value":1}
  v1476:u64 = int.add.wrap(v1449,v1475)
  v1477:bool = compare.eq(v1459,v1475)
  branch v1477 b71(v1447,v1448,v1476,v1451,v1452,v1453,v1454,v1455,v1459,v1464,v1468) b72(v1447,v1448,v1476,v1451,v1452,v1453,v1454,v1455,v1456,v1459,v1460,v1464,v1465,v1466,v1467,v1468,v1469)
block b71(v1478:readbuf,v1479:mutbuf,v1480:u64,v1482:u64,v1483:u64,v1484:u64,v1485:u64,v1486:u64,v1490:u64,v1495:u64,v1499:u64)
  v1524:u64 = call(v1479,v1482,v1495,v1499) {"function":"f4"}
  jump b105(v1478,v1479,v1480,v1524,v1483,v1484,v1485,v1486,v1490,v1495)
block b72(v1501:readbuf,v1502:mutbuf,v1503:u64,v1505:u64,v1506:u64,v1507:u64,v1508:u64,v1509:u64,v1510:u64,v1513:u64,v1514:u64,v1518:u64,v1519:u64,v1520:u64,v1521:u64,v1522:u64,v1523:u64)
  v1525:u64 = bit.or(v1514,v1518)
  v1526:u64 = const() {"value":5}
  v1527:u64 = int.shl.checked(v1519,v1526)
  v1528:u64 = bit.or(v1525,v1527)
  v1529:u64 = const() {"value":16}
  v1530:u64 = int.shl.checked(v1520,v1529)
  v1531:u64 = bit.or(v1528,v1530)
  v1532:u64 = const() {"value":2}
  v1533:bool = compare.eq(v1513,v1532)
  branch v1533 b73(v1501,v1502,v1503,v1505,v1506,v1507,v1508,v1509,v1513,v1514,v1518,v1519) b74(v1501,v1502,v1503,v1505,v1506,v1507,v1508,v1509,v1510,v1513,v1514,v1518,v1519,v1521,v1522,v1523,v1531)
block b73(v1534:readbuf,v1535:mutbuf,v1536:u64,v1538:u64,v1539:u64,v1540:u64,v1541:u64,v1542:u64,v1546:u64,v1547:u64,v1551:u64,v1552:u64)
  v1582:u64 = bit.or(v1547,v1551)
  v1583:u64 = const() {"value":16}
  v1584:u64 = int.shl.checked(v1552,v1583)
  v1585:u64 = bit.or(v1582,v1584)
  jump b104(v1534,v1535,v1536,v1538,v1539,v1540,v1541,v1542,v1546,v1551,v1585)
block b74(v1558:readbuf,v1559:mutbuf,v1560:u64,v1562:u64,v1563:u64,v1564:u64,v1565:u64,v1566:u64,v1567:u64,v1570:u64,v1571:u64,v1575:u64,v1576:u64,v1578:u64,v1579:u64,v1580:u64,v1581:u64)
  v1586:u64 = const() {"value":4}
  v1587:bool = compare.eq(v1570,v1586)
  branch v1587 b75(v1558,v1559,v1560,v1562,v1563,v1564,v1565,v1566,v1570,v1575,v1578,v1581) b76(v1558,v1559,v1560,v1562,v1563,v1564,v1565,v1566,v1567,v1570,v1571,v1575,v1576,v1579,v1580,v1581)
block b75(v1588:readbuf,v1589:mutbuf,v1590:u64,v1592:u64,v1593:u64,v1594:u64,v1595:u64,v1596:u64,v1600:u64,v1605:u64,v1608:u64,v1611:u64)
  v1636:u64 = const() {"value":10}
  v1637:u64 = int.shl.checked(v1608,v1636)
  v1638:u64 = bit.or(v1611,v1637)
  jump b104(v1588,v1589,v1590,v1592,v1593,v1594,v1595,v1596,v1600,v1605,v1638)
block b76(v1612:readbuf,v1613:mutbuf,v1614:u64,v1616:u64,v1617:u64,v1618:u64,v1619:u64,v1620:u64,v1621:u64,v1624:u64,v1625:u64,v1629:u64,v1630:u64,v1633:u64,v1634:u64,v1635:u64)
  v1639:u64 = const() {"value":5}
  v1640:bool = compare.eq(v1624,v1639)
  branch v1640 b77(v1612,v1613,v1614,v1616,v1617,v1618,v1619,v1620,v1624,v1629,v1633,v1634,v1635) b78(v1612,v1613,v1614,v1616,v1617,v1618,v1619,v1620,v1621,v1624,v1625,v1629,v1630,v1633,v1634,v1635)
block b77(v1641:readbuf,v1642:mutbuf,v1643:u64,v1645:u64,v1646:u64,v1647:u64,v1648:u64,v1649:u64,v1653:u64,v1658:u64,v1662:u64,v1663:u64,v1664:u64)
  v1689:u64 = const() {"value":4095}
  v1690:bool = compare.gt(v1662,v1689)
  branch v1690 b79(v1641,v1642,v1647,v1648,v1649,v1662,v1663) b80(v1641,v1642,v1643,v1645,v1646,v1647,v1648,v1649,v1653,v1658,v1662,v1664)
block b78(v1665:readbuf,v1666:mutbuf,v1667:u64,v1669:u64,v1670:u64,v1671:u64,v1672:u64,v1673:u64,v1674:u64,v1677:u64,v1678:u64,v1682:u64,v1683:u64,v1686:u64,v1687:u64,v1688:u64)
  v1746:u64 = const() {"value":6}
  v1747:bool = compare.eq(v1677,v1746)
  branch v1747 b81(v1665,v1666,v1667,v1669,v1670,v1671,v1672,v1673,v1677,v1682,v1686,v1687,v1688) b82(v1665,v1666,v1667,v1669,v1670,v1671,v1672,v1673,v1674,v1677,v1678,v1682,v1683,v1686,v1687,v1688)
block b79(v1691:readbuf,v1692:mutbuf,v1697:u64,v1698:u64,v1699:u64,v1712:u64,v1713:u64)
  v1739:u64 = const() {"value":18}
  v1740:u64 = const() {"value":1}
  v1741:u64 = int.sub.wrap(v1699,v1740)
  v1742:u32 = call(v1692,v1739,v1713,v1741,v1697,v1698,v1712) {"function":"f1"}
  ret(v1742)
block b80(v1715:readbuf,v1716:mutbuf,v1717:u64,v1719:u64,v1720:u64,v1721:u64,v1722:u64,v1723:u64,v1727:u64,v1732:u64,v1736:u64,v1738:u64)
  v1743:u64 = const() {"value":10}
  v1744:u64 = int.shl.checked(v1736,v1743)
  v1745:u64 = bit.or(v1738,v1744)
  jump b104(v1715,v1716,v1717,v1719,v1720,v1721,v1722,v1723,v1727,v1732,v1745)
block b81(v1748:readbuf,v1749:mutbuf,v1750:u64,v1752:u64,v1753:u64,v1754:u64,v1755:u64,v1756:u64,v1760:u64,v1765:u64,v1769:u64,v1770:u64,v1771:u64)
  v1796:u64 = const() {"value":31}
  v1797:bool = compare.gt(v1769,v1796)
  branch v1797 b83(v1748,v1749,v1754,v1755,v1756,v1769,v1770) b84(v1748,v1749,v1750,v1752,v1753,v1754,v1755,v1756,v1760,v1765,v1769,v1771)
block b82(v1772:readbuf,v1773:mutbuf,v1774:u64,v1776:u64,v1777:u64,v1778:u64,v1779:u64,v1780:u64,v1781:u64,v1784:u64,v1785:u64,v1789:u64,v1790:u64,v1793:u64,v1794:u64,v1795:u64)
  v1853:u64 = const() {"value":7}
  v1854:bool = compare.eq(v1784,v1853)
  branch v1854 b85(v1772,v1773,v1774,v1776,v1777,v1778,v1780,v1784,v1785,v1789) b86(v1772,v1773,v1774,v1776,v1777,v1778,v1779,v1780,v1781,v1784,v1785,v1789,v1790,v1793,v1794,v1795)
block b83(v1798:readbuf,v1799:mutbuf,v1804:u64,v1805:u64,v1806:u64,v1819:u64,v1820:u64)
  v1846:u64 = const() {"value":19}
  v1847:u64 = const() {"value":1}
  v1848:u64 = int.sub.wrap(v1806,v1847)
  v1849:u32 = call(v1799,v1846,v1820,v1848,v1804,v1805,v1819) {"function":"f1"}
  ret(v1849)
block b84(v1822:readbuf,v1823:mutbuf,v1824:u64,v1826:u64,v1827:u64,v1828:u64,v1829:u64,v1830:u64,v1834:u64,v1839:u64,v1843:u64,v1845:u64)
  v1850:u64 = const() {"value":10}
  v1851:u64 = int.shl.checked(v1843,v1850)
  v1852:u64 = bit.or(v1845,v1851)
  jump b104(v1822,v1823,v1824,v1826,v1827,v1828,v1829,v1830,v1834,v1839,v1852)
block b85(v1855:readbuf,v1856:mutbuf,v1857:u64,v1859:u64,v1860:u64,v1861:u64,v1863:u64,v1867:u64,v1868:u64,v1872:u64)
  v1903:u64 = const() {"value":5}
  v1904:u64 = int.shl.checked(v1872,v1903)
  v1905:u64 = bit.or(v1868,v1904)
  v1906:u64 = const() {"value":1}
  jump b104(v1855,v1856,v1857,v1859,v1860,v1861,v1906,v1863,v1867,v1872,v1905)
block b86(v1879:readbuf,v1880:mutbuf,v1881:u64,v1883:u64,v1884:u64,v1885:u64,v1886:u64,v1887:u64,v1888:u64,v1891:u64,v1892:u64,v1896:u64,v1897:u64,v1900:u64,v1901:u64,v1902:u64)
  v1907:u64 = const() {"value":8}
  v1908:bool = compare.eq(v1891,v1907)
  branch v1908 b87(v1879,v1880,v1881,v1883,v1884,v1885,v1887,v1891,v1892,v1896,v1897) b88(v1879,v1880,v1881,v1883,v1884,v1885,v1886,v1887,v1888,v1891,v1892,v1896,v1900,v1901,v1902)
block b87(v1909:readbuf,v1910:mutbuf,v1911:u64,v1913:u64,v1914:u64,v1915:u64,v1917:u64,v1921:u64,v1922:u64,v1926:u64,v1927:u64)
  v1957:u64 = const() {"value":5}
  v1958:u64 = int.shl.checked(v1926,v1957)
  v1959:u64 = bit.or(v1922,v1958)
  v1960:u64 = const() {"value":16}
  v1961:u64 = int.shl.checked(v1927,v1960)
  v1962:u64 = bit.or(v1959,v1961)
  v1963:u64 = const() {"value":2}
  jump b104(v1909,v1910,v1911,v1913,v1914,v1915,v1963,v1917,v1921,v1926,v1962)
block b88(v1933:readbuf,v1934:mutbuf,v1935:u64,v1937:u64,v1938:u64,v1939:u64,v1940:u64,v1941:u64,v1942:u64,v1945:u64,v1946:u64,v1950:u64,v1954:u64,v1955:u64,v1956:u64)
  v1964:u64 = const() {"value":9}
  v1965:bool = compare.eq(v1945,v1964)
  branch v1965 b89(v1933,v1934,v1935,v1937,v1938,v1939,v1940,v1941,v1942,v1945,v1946,v1950,v1956) b90(v1933,v1934,v1935,v1937,v1938,v1939,v1940,v1941,v1945,v1950,v1954,v1955,v1956)
block b89(v1966:readbuf,v1967:mutbuf,v1968:u64,v1970:u64,v1971:u64,v1972:u64,v1973:u64,v1974:u64,v1975:u64,v1978:u64,v1979:u64,v1983:u64,v1989:u64)
  v2014:u64 = const() {"value":0}
  v2015:bool = compare.eq(v1973,v2014)
  v2016:u64 = const() {"value":1}
  v2017:bool = compare.eq(v1973,v2016)
  v2018:u64 = const() {"value":61440}
  v2019:u64 = bit.and(v1979,v2018)
  v2020:u64 = const() {"value":4096}
  v2021:bool = compare.gt(v2019,v2020)
  v2022:bool = bool.and(v2017,v2021)
  v2023:bool = bool.or(v2015,v2022)
  branch v2023 b91(v1966,v1967,v1972,v1973,v1974,v1975,v1979) b104(v1966,v1967,v1968,v1970,v1971,v1972,v1973,v1974,v1978,v1983,v1989)
block b90(v1990:readbuf,v1991:mutbuf,v1992:u64,v1994:u64,v1995:u64,v1996:u64,v1997:u64,v1998:u64,v2002:u64,v2007:u64,v2011:u64,v2012:u64,v2013:u64)
  v2080:u64 = const() {"value":10}
  v2081:bool = compare.eq(v2002,v2080)
  branch v2081 b93(v1990,v1991,v1992,v1994,v1995,v1996,v1997,v1998,v2002,v2007,v2011,v2012,v2013) b104(v1990,v1991,v1992,v1994,v1995,v1996,v1997,v1998,v2002,v2007,v2013)
block b91(v2024:readbuf,v2025:mutbuf,v2030:u64,v2031:u64,v2032:u64,v2033:u64,v2037:u64)
  v2072:u64 = const() {"value":20}
  v2073:u64 = const() {"value":1}
  v2074:u64 = int.sub.wrap(v2032,v2073)
  v2075:u64 = const() {"value":12}
  v2076:u64 = int.shr.checked(v2037,v2075)
  v2077:u64 = const() {"value":15}
  v2078:u64 = bit.and(v2076,v2077)
  v2079:u32 = call(v2025,v2072,v2033,v2074,v2030,v2031,v2078) {"function":"f1"}
  ret(v2079)
block b93(v2082:readbuf,v2083:mutbuf,v2084:u64,v2086:u64,v2087:u64,v2088:u64,v2089:u64,v2090:u64,v2094:u64,v2099:u64,v2103:u64,v2104:u64,v2105:u64)
  v2130:u64 = const() {"value":31}
  v2131:bool = compare.gt(v2103,v2130)
  branch v2131 b95(v2082,v2083,v2088,v2089,v2090,v2103,v2104) b96(v2082,v2083,v2084,v2086,v2087,v2088,v2089,v2090,v2094,v2099,v2103,v2105)
block b95(v2132:readbuf,v2133:mutbuf,v2138:u64,v2139:u64,v2140:u64,v2153:u64,v2154:u64)
  v2180:u64 = const() {"value":19}
  v2181:u64 = const() {"value":1}
  v2182:u64 = int.sub.wrap(v2140,v2181)
  v2183:u32 = call(v2133,v2180,v2154,v2182,v2138,v2139,v2153) {"function":"f1"}
  ret(v2183)
block b96(v2156:readbuf,v2157:mutbuf,v2158:u64,v2160:u64,v2161:u64,v2162:u64,v2163:u64,v2164:u64,v2168:u64,v2173:u64,v2177:u64,v2179:u64)
  v2184:u64 = const() {"value":32}
  v2185:u64 = int.sub.wrap(v2184,v2177)
  v2186:u64 = const() {"value":31}
  v2187:u64 = bit.and(v2185,v2186)
  v2188:u64 = const() {"value":16}
  v2189:u64 = int.shl.checked(v2187,v2188)
  v2190:u64 = bit.or(v2179,v2189)
  v2191:u64 = int.sub.wrap(v2186,v2177)
  v2192:u64 = const() {"value":10}
  v2193:u64 = int.shl.checked(v2191,v2192)
  v2194:u64 = bit.or(v2190,v2193)
  jump b104(v2156,v2157,v2158,v2160,v2161,v2162,v2163,v2164,v2168,v2173,v2194)
block b104(v2363:readbuf,v2364:mutbuf,v2365:u64,v2367:u64,v2368:u64,v2369:u64,v2370:u64,v2371:u64,v2375:u64,v2380:u64,v2386:u64)
  v2387:usize = int.cast(v2367) {"mode":"wrap"}
  _ = buffer.store.u64.le(v2364,v2387,v2386)
  v2388:u64 = const() {"value":4}
  v2389:u64 = int.add.wrap(v2367,v2388)
  jump b105(v2363,v2364,v2365,v2389,v2368,v2369,v2370,v2371,v2375,v2380)
block b105(v2390:readbuf,v2391:mutbuf,v2392:u64,v2394:u64,v2395:u64,v2396:u64,v2397:u64,v2398:u64,v2402:u64,v2407:u64)
  v2413:u64 = const() {"value":7}
  v2414:bool = compare.ne(v2402,v2413)
  v2415:u64 = const() {"value":8}
  v2416:bool = compare.ne(v2402,v2415)
  v2417:bool = bool.and(v2414,v2416)
  branch v2417 b106(v2390,v2391,v2392,v2394,v2395,v2396,v2397,v2398,v2407) b1(v2390,v2391,v2392,v2394,v2395,v2396,v2397,v2398)
block b106(v2418:readbuf,v2419:mutbuf,v2420:u64,v2422:u64,v2423:u64,v2424:u64,v2425:u64,v2426:u64,v2435:u64)
  v2464:u64 = const() {"value":1}
  v2465:u64 = int.shl.checked(v2464,v2435)
  v2466:u64 = bit.or(v2424,v2465)
  jump b1(v2418,v2419,v2420,v2422,v2423,v2466,v2425,v2426)
end
fn f3(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":7104884}
  v2:bool = compare.eq(v0,v1)
  branch v2 b1() b2(v0)
block b1()
  v5:u64 = const() {"value":4294967296}
  ret(v5)
block b2(v4:u64)
  v6:u64 = const() {"value":7171958}
  v7:bool = compare.eq(v4,v6)
  branch v7 b3() b4(v4)
block b3()
  v10:u64 = const() {"value":9294578656}
  ret(v10)
block b4(v9:u64)
  v11:u64 = const() {"value":7237492}
  v12:bool = compare.eq(v9,v11)
  branch v12 b5() b6(v9)
block b5()
  v15:u64 = const() {"value":9296675808}
  ret(v15)
block b6(v14:u64)
  v16:u64 = const() {"value":7234919}
  v17:bool = compare.eq(v14,v16)
  branch v17 b7() b8(v14)
block b7()
  v20:u64 = const() {"value":9848226784}
  ret(v20)
block b8(v19:u64)
  v21:u64 = const() {"value":6382692}
  v22:bool = compare.eq(v19,v21)
  branch v22 b9() b10(v19)
block b9()
  v25:u64 = const() {"value":13069451264}
  ret(v25)
block b10(v24:u64)
  v26:u64 = const() {"value":7566690}
  v27:bool = compare.eq(v24,v26)
  branch v27 b11() b12(v24)
block b11()
  v30:u64 = const() {"value":14143193088}
  ret(v30)
block b12(v29:u64)
  v31:u64 = const() {"value":7173484}
  v32:bool = compare.eq(v29,v31)
  branch v32 b13() b14(v29)
block b13()
  v35:u64 = const() {"value":13337918464}
  ret(v35)
block b14(v34:u64)
  v36:u64 = const() {"value":6385252}
  v37:bool = compare.eq(v34,v36)
  branch v37 b15() b16(v34)
block b15()
  v40:u64 = const() {"value":13052674048}
  ret(v40)
block b16(v39:u64)
  v41:u64 = const() {"value":7303794}
  v42:bool = compare.eq(v39,v41)
  branch v42 b17() b18(v39)
block b17()
  v45:u64 = const() {"value":13589544960}
  ret(v45)
block b18(v44:u64)
  v46:u64 = const() {"value":6647666}
  v47:bool = compare.eq(v44,v46)
  branch v47 b19() b20(v44)
block b19()
  v50:u64 = const() {"value":14126415872}
  ret(v50)
block b20(v49:u64)
  v51:u64 = const() {"value":1835099236}
  v52:bool = compare.eq(v49,v51)
  branch v52 b21() b22(v49)
block b21()
  v55:u64 = const() {"value":17632854016}
  ret(v55)
block b22(v54:u64)
  v56:u64 = const() {"value":418296114793}
  v57:bool = compare.eq(v54,v56)
  branch v57 b23() b24(v54)
block b23()
  v60:u64 = const() {"value":21760049152}
  ret(v60)
block b24(v59:u64)
  v61:u64 = const() {"value":495890607721}
  v62:bool = compare.eq(v59,v61)
  branch v62 b25() b26(v59)
block b25()
  v65:u64 = const() {"value":22833790976}
  ret(v65)
block b26(v64:u64)
  v66:u64 = const() {"value":27413454179300204}
  v67:bool = compare.eq(v64,v66)
  branch v67 b27() b28(v64)
block b27()
  v70:u64 = const() {"value":25954353152}
  ret(v70)
block b28(v69:u64)
  v71:u64 = const() {"value":32498686867829612}
  v72:bool = compare.eq(v69,v71)
  branch v72 b29() b30(v69)
block b29()
  v75:u64 = const() {"value":27028094976}
  ret(v75)
block b30(v74:u64)
  v76:u64 = const() {"value":500153200177}
  v77:bool = compare.eq(v74,v76)
  branch v77 b31() b32(v74)
block b31()
  v80:u64 = const() {"value":31977373727}
  ret(v80)
block b32(v79:u64)
  v81:u64 = const() {"value":6516080}
  v82:bool = compare.eq(v79,v81)
  branch v82 b33() b34(v79)
block b33()
  v85:u64 = const() {"value":36154900511}
  ret(v85)
block b34(v84:u64)
  v86:u64 = const() {"value":7107436}
  v87:bool = compare.eq(v84,v86)
  branch v87 b35() b36(v84)
block b35()
  v90:u64 = const() {"value":44342181888}
  ret(v90)
block b36(v89:u64)
  v91:u64 = const() {"value":126879443871089}
  v92:bool = compare.eq(v89,v91)
  branch v92 b37() b38(v89)
block b37()
  v95:u64 = const() {"value":39099301888}
  ret(v95)
block b38(v94:u64)
  v96:u64 = const() {"value":126879443873381}
  v97:bool = compare.eq(v94,v96)
  branch v97 b39() b40(v94)
block b39()
  v100:u64 = const() {"value":39099305984}
  ret(v100)
block b40(v99:u64)
  v101:u64 = const() {"value":126879443871859}
  v102:bool = compare.eq(v99,v101)
  branch v102 b41() b42(v99)
block b41()
  v105:u64 = const() {"value":39099310080}
  ret(v105)
block b42(v104:u64)
  v106:u64 = const() {"value":126879443872879}
  v107:bool = compare.eq(v104,v106)
  branch v107 b43() b44(v104)
block b43()
  v110:u64 = const() {"value":39099314176}
  ret(v110)
block b44(v109:u64)
  v111:u64 = const() {"value":126879443871849}
  v112:bool = compare.eq(v109,v111)
  branch v112 b45() b46(v109)
block b45()
  v115:u64 = const() {"value":39099334656}
  ret(v115)
block b46(v114:u64)
  v116:u64 = const() {"value":126879443872883}
  v117:bool = compare.eq(v114,v116)
  branch v117 b47() b48(v114)
block b47()
  v120:u64 = const() {"value":39099338752}
  ret(v120)
block b48(v119:u64)
  v121:u64 = const() {"value":6449507}
  v122:bool = compare.eq(v119,v121)
  branch v122 b49() b50(v119)
block b49()
  v125:u64 = const() {"value":13054771200}
  ret(v125)
block b50(v124:u64)
  v126:u64 = const() {"value":7303790}
  v127:bool = compare.eq(v124,v126)
  branch v127 b51() b52(v124)
block b51()
  v130:u64 = const() {"value":13591642112}
  ret(v130)
block b52(v129:u64)
  v131:u64 = const() {"value":6647662}
  v132:bool = compare.eq(v129,v131)
  branch v132 b53() b54(v129)
block b53()
  v135:u64 = const() {"value":14128513024}
  ret(v135)
block b54(v134:u64)
  v136:u64 = const() {"value":1819503734}
  v137:bool = compare.eq(v134,v136)
  branch v137 b55() b56(v134)
block b55()
  v140:u64 = const() {"value":13333700608}
  ret(v140)
block b56(v139:u64)
  v141:u64 = const() {"value":1819505270}
  v142:bool = compare.eq(v139,v141)
  branch v142 b57() b58(v139)
block b57()
  v145:u64 = const() {"value":13333701632}
  ret(v145)
block b58(v144:u64)
  v146:u64 = const() {"value":1634955894}
  v147:bool = compare.eq(v144,v146)
  branch v147 b59() b60(v144)
block b59()
  v150:u64 = const() {"value":13333702656}
  ret(v150)
block b60(v149:u64)
  v151:u64 = const() {"value":1919906422}
  v152:bool = compare.eq(v149,v151)
  v153:u64 = const() {"value":13333703680}
  v154:u64 = const() {"value":0}
  v155:u64 = select(v152,v153,v154)
  ret(v155)
end
fn f4(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":65535}
  v5:u64 = bit.and(v3,v4)
  v6:u64 = const() {"value":16}
  v7:u64 = int.shr.checked(v3,v6)
  v8:bool = compare.eq(v7,v4)
  branch v8 b1(v0,v1,v2,v5) b2(v0,v1,v2,v5,v7)
block b1(v9:mutbuf,v10:u64,v11:u64,v13:u64)
  v21:u64 = const() {"value":310378496}
  v22:u64 = const() {"value":65535}
  v23:u64 = int.sub.wrap(v22,v13)
  v24:u64 = const() {"value":5}
  v25:u64 = int.shl.checked(v23,v24)
  v26:u64 = bit.or(v21,v25)
  v27:u64 = bit.or(v26,v11)
  v28:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v9,v28,v27)
  jump b12(v9,v10)
block b2(v15:mutbuf,v16:u64,v17:u64,v19:u64,v20:u64)
  v29:u64 = const() {"value":0}
  v30:bool = compare.eq(v20,v29)
  branch v30 b3(v15,v16,v17,v19) b4(v15,v16,v17,v19,v20)
block b3(v31:mutbuf,v32:u64,v33:u64,v35:u64)
  v43:u64 = const() {"value":1384120320}
  v44:u64 = const() {"value":5}
  v45:u64 = int.shl.checked(v35,v44)
  v46:u64 = bit.or(v43,v45)
  v47:u64 = bit.or(v46,v33)
  v48:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v31,v48,v47)
  jump b12(v31,v32)
block b4(v37:mutbuf,v38:u64,v39:u64,v41:u64,v42:u64)
  v49:u64 = const() {"value":0}
  v50:bool = compare.eq(v41,v49)
  branch v50 b5(v37,v38,v39,v42) b6(v37,v38,v39,v41,v42)
block b5(v51:mutbuf,v52:u64,v53:u64,v56:u64)
  v63:u64 = const() {"value":1386217472}
  v64:u64 = const() {"value":5}
  v65:u64 = int.shl.checked(v56,v64)
  v66:u64 = bit.or(v63,v65)
  v67:u64 = bit.or(v66,v53)
  v68:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v51,v68,v67)
  jump b12(v51,v52)
block b6(v57:mutbuf,v58:u64,v59:u64,v61:u64,v62:u64)
  v69:u64 = const() {"value":65535}
  v70:bool = compare.eq(v61,v69)
  branch v70 b7(v57,v58,v59,v62) b8(v57,v58,v59,v61,v62)
block b7(v71:mutbuf,v72:u64,v73:u64,v76:u64)
  v83:u64 = const() {"value":312475648}
  v84:u64 = const() {"value":65535}
  v85:u64 = int.sub.wrap(v84,v76)
  v86:u64 = const() {"value":5}
  v87:u64 = int.shl.checked(v85,v86)
  v88:u64 = bit.or(v83,v87)
  v89:u64 = bit.or(v88,v73)
  v90:usize = int.cast(v72) {"mode":"wrap"}
  _ = buffer.store.u64.le(v71,v90,v89)
  jump b12(v71,v72)
block b8(v77:mutbuf,v78:u64,v79:u64,v81:u64,v82:u64)
  v91:u64 = const() {"value":1384120320}
  v92:u64 = const() {"value":5}
  v93:u64 = int.shl.checked(v81,v92)
  v94:u64 = bit.or(v91,v93)
  v95:u64 = bit.or(v94,v79)
  v96:usize = int.cast(v78) {"mode":"wrap"}
  _ = buffer.store.u64.le(v77,v96,v95)
  v97:u64 = const() {"value":4}
  v98:u64 = int.add.wrap(v78,v97)
  v99:u64 = const() {"value":1923088384}
  v100:u64 = int.shl.checked(v82,v92)
  v101:u64 = bit.or(v99,v100)
  v102:u64 = bit.or(v101,v79)
  v103:usize = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store.u64.le(v77,v103,v102)
  jump b12(v77,v98)
block b12(v122:mutbuf,v123:u64)
  v128:u64 = const() {"value":4}
  v129:u64 = int.add.wrap(v123,v128)
  ret(v129)
end
