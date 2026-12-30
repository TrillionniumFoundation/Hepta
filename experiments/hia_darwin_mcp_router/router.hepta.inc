hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v7)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":262146}
  v18:bool = compare.gt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v20)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":1048576}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b6(v23,v24,v25,v26) b5(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v39:usize = buffer.len(v33)
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:u64 = const() {"value":1048576}
  v42:bool = compare.lt(v40,v41)
  jump b6(v31,v32,v33,v42)
block b6(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:bool)
  branch v38 b7(v35,v36,v37) b8(v35,v36,v37)
block b7(v43:readbuf,v44:mutbuf,v45:mutbuf)
  v49:u64 = const() {"value":4294967295}
  v50:u32 = int.cast(v49) {"mode":"wrap"}
  ret(v50)
block b8(v46:readbuf,v47:mutbuf,v48:mutbuf)
  v51:u64 = const() {"value":0}
  v52:usize = int.cast(v51) {"mode":"wrap"}
  v53:u8 = buffer.load(v46,v52)
  v54:u64 = int.cast(v53) {"mode":"wrap"}
  v55:u64 = const() {"value":2}
  v56:bool = compare.gt(v54,v55)
  branch v56 b9(v46,v47,v48) b10(v46,v47,v48,v54)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v65:u64 = const() {"value":4294967295}
  v66:u32 = int.cast(v65) {"mode":"wrap"}
  ret(v66)
block b10(v61:readbuf,v62:mutbuf,v63:mutbuf,v64:u64)
  v67:u64 = const() {"value":0}
  jump b11(v61,v62,v63,v64,v67)
block b11(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:u64,v72:u64)
  v73:u64 = const() {"value":88}
  v74:bool = compare.lt(v72,v73)
  branch v74 b12(v68,v69,v70,v71,v72) b13(v68,v69,v70,v71)
block b12(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64,v79:u64)
  v85:u64 = const() {"value":0}
  v86:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v76,v86,v85)
  v87:u64 = const() {"value":8}
  v88:u64 = int.add.wrap(v79,v87)
  jump b11(v75,v76,v77,v78,v88)
block b13(v80:readbuf,v81:mutbuf,v82:mutbuf,v83:u64)
  v89:u64 = const() {"value":0}
  v90:usize = int.cast(v89) {"mode":"wrap"}
  _ = buffer.store.u64.le(v81,v90,v83)
  v91:usize = buffer.len(v80)
  v92:u64 = int.cast(v91) {"mode":"wrap"}
  v93:u64 = const() {"value":262145}
  v94:bool = compare.gt(v92,v93)
  branch v94 b15(v80,v81,v82,v83,v94) b14(v80,v81,v82,v83)
block b14(v95:readbuf,v96:mutbuf,v97:mutbuf,v98:u64)
  v107:usize = buffer.len(v95)
  v108:u64 = int.cast(v107) {"mode":"wrap"}
  v109:u64 = const() {"value":2}
  v110:bool = compare.lt(v108,v109)
  jump b15(v95,v96,v97,v98,v110)
block b15(v101:readbuf,v102:mutbuf,v103:mutbuf,v104:u64,v106:bool)
  branch v106 b17(v101,v102,v103,v104,v106) b16(v101,v102,v103,v104)
block b16(v111:readbuf,v112:mutbuf,v113:mutbuf,v114:u64)
  v123:usize = buffer.len(v111)
  v124:u64 = int.cast(v123) {"mode":"wrap"}
  v125:u64 = const() {"value":1}
  v126:u64 = int.sub.wrap(v124,v125)
  v127:usize = int.cast(v126) {"mode":"wrap"}
  v128:u8 = buffer.load(v111,v127)
  v129:u64 = int.cast(v128) {"mode":"wrap"}
  v130:u64 = const() {"value":10}
  v131:bool = compare.ne(v129,v130)
  jump b17(v111,v112,v113,v114,v131)
block b17(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v122:bool)
  branch v122 b18(v117,v118,v119) b19(v117,v118,v119,v120)
block b18(v132:readbuf,v133:mutbuf,v134:mutbuf)
  v142:u64 = const() {"value":0}
  v143:u64 = const() {"value":32700}
  v144:u64 = call(v132,v133,v134,v142,v143) {"function":"f21"}
  v145:u32 = int.cast(v144) {"mode":"wrap"}
  ret(v145)
block b19(v137:readbuf,v138:mutbuf,v139:mutbuf,v140:u64)
  v146:u64 = call(v137,v139) {"function":"f1"}
  v147:u64 = const() {"value":0}
  v148:bool = compare.eq(v146,v147)
  branch v148 b20(v137,v138,v139) b21(v137,v138,v139,v140)
block b20(v149:readbuf,v150:mutbuf,v151:mutbuf)
  v159:u64 = const() {"value":0}
  v160:u64 = const() {"value":32700}
  v161:u64 = call(v149,v150,v151,v159,v160) {"function":"f21"}
  v162:u32 = int.cast(v161) {"mode":"wrap"}
  ret(v162)
block b21(v154:readbuf,v155:mutbuf,v156:mutbuf,v157:u64)
  v163:u64 = call(v154,v155,v156,v157) {"function":"f14"}
  v164:u32 = int.cast(v163) {"mode":"wrap"}
  ret(v164)
end
fn f1(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":65536}
  v4:usize = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v4,v3)
  v5:u64 = const() {"value":8}
  v6:u64 = const() {"value":128}
  v7:usize = int.cast(v5) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v7,v6)
  v8:u64 = const() {"value":1}
  jump b1(v0,v1,v8,v2,v2,v2)
block b1(v9:readbuf,v10:mutbuf,v11:u64,v12:u64,v13:u64,v14:u64)
  v15:u64 = const() {"value":0}
  v16:bool = compare.ne(v11,v15)
  branch v16 b2(v9,v10,v11,v12,v13,v14) b3(v9,v10)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64)
  v29:u64 = call(v17,v19) {"function":"f2"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.eq(v20,v30)
  v32:u64 = const() {"value":3}
  v33:bool = compare.eq(v22,v32)
  v34:bool = bool.and(v31,v33)
  branch v34 b4(v17,v18,v29) b5(v17,v18,v29,v20,v21,v22)
block b3(v23:readbuf,v24:mutbuf)
  v371:u64 = const() {"value":0}
  ret(v371)
block b4(v35:readbuf,v36:mutbuf,v37:u64)
  v47:usize = buffer.len(v35)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:u64 = const() {"value":1}
  v50:u64 = int.sub.wrap(v48,v49)
  v51:bool = compare.eq(v37,v50)
  v52:u64 = const() {"value":0}
  v53:u64 = select(v51,v49,v52)
  ret(v53)
block b5(v41:readbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
  v54:usize = buffer.len(v41)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:u64 = const() {"value":1}
  v57:u64 = int.sub.wrap(v55,v56)
  v58:bool = compare.ge(v43,v57)
  branch v58 b6(v41,v42) b7(v41,v42,v43,v44,v45,v46)
block b6(v59:readbuf,v60:mutbuf)
  v71:u64 = const() {"value":0}
  ret(v71)
block b7(v65:readbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64,v70:u64)
  v72:usize = int.cast(v67) {"mode":"wrap"}
  v73:u8 = buffer.load(v65,v72)
  v74:u64 = int.cast(v73) {"mode":"wrap"}
  v75:u64 = const() {"value":32}
  v76:u64 = int.add.wrap(v68,v75)
  v77:usize = int.cast(v76) {"mode":"wrap"}
  v78:u64 = buffer.load.u64.le(v66,v77)
  v79:u64 = const() {"value":1}
  v80:bool = compare.eq(v78,v79)
  v81:u64 = const() {"value":125}
  v82:u64 = const() {"value":93}
  v83:u64 = select(v80,v81,v82)
  v84:u64 = const() {"value":0}
  v85:bool = compare.ne(v68,v84)
  v86:u64 = const() {"value":2}
  v87:bool = compare.ne(v70,v86)
  v88:bool = bool.and(v85,v87)
  v89:bool = compare.eq(v74,v83)
  v90:bool = bool.and(v88,v89)
  branch v90 b8(v65,v66,v67,v68,v69) b9(v65,v66,v67,v68,v69,v70,v74,v83)
block b8(v91:readbuf,v92:mutbuf,v93:u64,v94:u64,v95:u64)
  v107:usize = int.cast(v94) {"mode":"wrap"}
  v108:u64 = buffer.load.u64.le(v92,v107)
  v109:u64 = const() {"value":1}
  v110:u64 = int.sub.wrap(v95,v109)
  v111:u64 = int.add.wrap(v93,v109)
  v112:u64 = const() {"value":3}
  jump b1(v91,v92,v111,v108,v110,v112)
block b9(v99:readbuf,v100:mutbuf,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64)
  v113:u64 = const() {"value":3}
  v114:bool = compare.eq(v104,v113)
  branch v114 b10(v99,v100,v101,v102,v103,v105) b11(v99,v100,v101,v102,v103,v106)
block b10(v115:readbuf,v116:mutbuf,v117:u64,v118:u64,v119:u64,v121:u64)
  v131:u64 = const() {"value":44}
  v132:bool = compare.ne(v121,v131)
  branch v132 b12(v115,v116) b13(v115,v116,v117,v118,v119)
block b11(v123:readbuf,v124:mutbuf,v125:u64,v126:u64,v127:u64,v130:u64)
  v153:u64 = const() {"value":8}
  v154:usize = int.cast(v153) {"mode":"wrap"}
  v155:u64 = buffer.load.u64.le(v124,v154)
  v156:u64 = const() {"value":18560}
  v157:bool = compare.eq(v155,v156)
  branch v157 b14(v123,v124) b15(v123,v124,v125,v126,v127,v130,v155)
block b12(v133:readbuf,v134:mutbuf)
  v149:u64 = const() {"value":0}
  ret(v149)
block b13(v141:readbuf,v142:mutbuf,v143:u64,v144:u64,v145:u64)
  v150:u64 = const() {"value":1}
  v151:u64 = int.add.wrap(v143,v150)
  v152:u64 = const() {"value":2}
  jump b1(v141,v142,v151,v144,v145,v152)
block b14(v158:readbuf,v159:mutbuf)
  v176:u64 = const() {"value":0}
  ret(v176)
block b15(v167:readbuf,v168:mutbuf,v169:u64,v170:u64,v171:u64,v174:u64,v175:u64)
  v177:u64 = const() {"value":8}
  v178:u64 = const() {"value":72}
  v179:u64 = int.add.wrap(v175,v178)
  v180:usize = int.cast(v177) {"mode":"wrap"}
  _ = buffer.store.u64.le(v168,v180,v179)
  v181:usize = int.cast(v175) {"mode":"wrap"}
  _ = buffer.store.u64.le(v168,v181,v170)
  v182:u64 = int.add.wrap(v175,v177)
  v183:u64 = const() {"value":0}
  v184:usize = int.cast(v182) {"mode":"wrap"}
  _ = buffer.store.u64.le(v168,v184,v183)
  v185:u64 = const() {"value":16}
  v186:u64 = int.add.wrap(v175,v185)
  v187:usize = int.cast(v186) {"mode":"wrap"}
  _ = buffer.store.u64.le(v168,v187,v183)
  v188:u64 = const() {"value":24}
  v189:u64 = int.add.wrap(v175,v188)
  v190:usize = int.cast(v189) {"mode":"wrap"}
  _ = buffer.store.u64.le(v168,v190,v183)
  v191:u64 = const() {"value":40}
  v192:u64 = int.add.wrap(v175,v191)
  v193:usize = int.cast(v192) {"mode":"wrap"}
  _ = buffer.store.u64.le(v168,v193,v183)
  v194:u64 = const() {"value":48}
  v195:u64 = int.add.wrap(v175,v194)
  v196:usize = int.cast(v195) {"mode":"wrap"}
  _ = buffer.store.u64.le(v168,v196,v183)
  v197:bool = compare.ne(v170,v183)
  v198:u64 = const() {"value":125}
  v199:bool = compare.eq(v174,v198)
  v200:bool = bool.and(v197,v199)
  branch v200 b16(v167,v168,v169,v170,v171,v175) b22(v167,v168,v169,v170,v171,v175)
block b16(v201:readbuf,v202:mutbuf,v203:u64,v204:u64,v205:u64,v209:u64)
  v219:u64 = call(v201,v202,v209,v203) {"function":"f3"}
  v220:u64 = const() {"value":0}
  v221:bool = compare.eq(v219,v220)
  branch v221 b19(v201,v202,v219,v204,v205,v209,v221) b18(v201,v202,v219,v204,v205,v209)
block b18(v222:readbuf,v223:mutbuf,v224:u64,v225:u64,v226:u64,v230:u64)
  v242:usize = buffer.len(v222)
  v243:u64 = int.cast(v242) {"mode":"wrap"}
  v244:u64 = const() {"value":1}
  v245:u64 = int.sub.wrap(v243,v244)
  v246:bool = compare.ge(v224,v245)
  jump b19(v222,v223,v224,v225,v226,v230,v246)
block b19(v232:readbuf,v233:mutbuf,v234:u64,v235:u64,v236:u64,v240:u64,v241:bool)
  branch v241 b20(v232,v233) b22(v232,v233,v234,v235,v236,v240)
block b20(v247:readbuf,v248:mutbuf)
  v265:u64 = const() {"value":0}
  ret(v265)
block b22(v266:readbuf,v267:mutbuf,v268:u64,v269:u64,v270:u64,v274:u64)
  v275:u64 = call(v266,v267,v274,v268) {"function":"f5"}
  v276:u64 = const() {"value":0}
  v277:bool = compare.eq(v275,v276)
  branch v277 b23(v266,v267) b24(v266,v267,v275,v269,v270,v274)
block b23(v278:readbuf,v279:mutbuf)
  v296:u64 = const() {"value":0}
  ret(v296)
block b24(v287:readbuf,v288:mutbuf,v289:u64,v290:u64,v291:u64,v295:u64)
  v297:u64 = const() {"value":32}
  v298:u64 = int.add.wrap(v295,v297)
  v299:usize = int.cast(v298) {"mode":"wrap"}
  v300:u64 = buffer.load.u64.le(v288,v299)
  v301:u64 = const() {"value":2}
  v302:bool = compare.le(v300,v301)
  branch v302 b25(v287,v288,v289,v291,v295) b26(v287,v288,v289,v290,v291)
block b25(v303:readbuf,v304:mutbuf,v305:u64,v307:u64,v311:u64)
  v321:u64 = const() {"value":1}
  v322:u64 = int.add.wrap(v307,v321)
  v323:u64 = const() {"value":16}
  v324:bool = compare.gt(v322,v323)
  branch v324 b27(v303,v304) b28(v303,v304,v305,v322,v311)
block b26(v312:readbuf,v313:mutbuf,v314:u64,v315:u64,v316:u64)
  v345:u64 = const() {"value":3}
  jump b1(v312,v313,v314,v315,v316,v345)
block b27(v325:readbuf,v326:mutbuf)
  v343:u64 = const() {"value":0}
  ret(v343)
block b28(v334:readbuf,v335:mutbuf,v336:u64,v338:u64,v342:u64)
  v344:u64 = const() {"value":1}
  jump b1(v334,v335,v336,v342,v338,v344)
end
fn f2(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  jump b1(v0,v1)
block b1(v2:readbuf,v3:u64)
  v4:usize = buffer.len(v2)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.lt(v3,v5)
  branch v6 b2(v2,v3) b3(v2,v3)
block b2(v7:readbuf,v8:u64)
  v11:usize = int.cast(v8) {"mode":"wrap"}
  v12:u8 = buffer.load(v7,v11)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":32}
  v15:bool = compare.ne(v13,v14)
  v16:u64 = const() {"value":9}
  v17:bool = compare.ne(v13,v16)
  v18:bool = bool.and(v15,v17)
  v19:u64 = const() {"value":13}
  v20:bool = compare.ne(v13,v19)
  v21:bool = bool.and(v18,v20)
  branch v21 b4(v7,v8) b5(v7,v8)
block b3(v9:readbuf,v10:u64)
  ret(v10)
block b4(v22:readbuf,v23:u64)
  ret(v23)
block b5(v25:readbuf,v26:u64)
  v28:u64 = const() {"value":1}
  v29:u64 = int.add.wrap(v26,v28)
  jump b1(v25,v29)
end
fn f3(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u8 = buffer.load(v0,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":34}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v9:readbuf,v10:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:u64)
  v18:u64 = const() {"value":1}
  v19:u64 = int.add.wrap(v16,v18)
  v20:u64 = call(v13,v14,v19) {"function":"f8"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.eq(v20,v21)
  branch v22 b3(v13,v14) b4(v13,v14,v15,v20)
block b3(v23:readbuf,v24:mutbuf)
  v31:u64 = const() {"value":0}
  ret(v31)
block b4(v27:readbuf,v28:mutbuf,v29:u64,v30:u64)
  v32:u64 = call(v27,v30) {"function":"f2"}
  v33:usize = buffer.len(v27)
  v34:u64 = int.cast(v33) {"mode":"wrap"}
  v35:u64 = const() {"value":1}
  v36:u64 = int.sub.wrap(v34,v35)
  v37:bool = compare.ge(v32,v36)
  branch v37 b6(v27,v28,v29,v32,v37) b5(v27,v28,v29,v32)
block b5(v38:readbuf,v39:mutbuf,v40:u64,v41:u64)
  v48:usize = int.cast(v41) {"mode":"wrap"}
  v49:u8 = buffer.load(v38,v48)
  v50:u64 = int.cast(v49) {"mode":"wrap"}
  v51:u64 = const() {"value":58}
  v52:bool = compare.ne(v50,v51)
  jump b6(v38,v39,v40,v41,v52)
block b6(v43:readbuf,v44:mutbuf,v45:u64,v46:u64,v47:bool)
  branch v47 b7(v43,v44) b8(v43,v44,v45,v46)
block b7(v53:readbuf,v54:mutbuf)
  v61:u64 = const() {"value":0}
  ret(v61)
block b8(v57:readbuf,v58:mutbuf,v59:u64,v60:u64)
  v62:u64 = const() {"value":16}
  v63:usize = int.cast(v62) {"mode":"wrap"}
  v64:u64 = buffer.load.u64.le(v58,v63)
  v65:u64 = const() {"value":0}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v58,v66)
  v68:u64 = int.sub.wrap(v67,v64)
  v69:usize = int.cast(v59) {"mode":"wrap"}
  v70:u64 = buffer.load.u64.le(v58,v69)
  v71:u64 = const() {"value":72}
  v72:u64 = int.add.wrap(v70,v71)
  jump b9(v57,v58,v59,v60,v64,v68,v70,v72)
block b9(v73:readbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64)
  v81:bool = compare.lt(v80,v75)
  branch v81 b10(v73,v74,v75,v76,v77,v78,v79,v80) b11(v73,v74,v75,v76,v77,v78)
block b10(v82:readbuf,v83:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64)
  v98:usize = int.cast(v89) {"mode":"wrap"}
  v99:u64 = buffer.load.u64.le(v83,v98)
  v100:bool = compare.eq(v99,v88)
  branch v100 b12(v82,v83,v84,v85,v86,v87,v88,v89) b13(v82,v83,v84,v85,v86,v87,v88,v89,v100)
block b11(v90:readbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64)
  v174:u64 = const() {"value":8}
  v175:u64 = int.add.wrap(v92,v174)
  v176:u64 = call(v91,v94,v95) {"function":"f22"}
  v177:usize = int.cast(v175) {"mode":"wrap"}
  _ = buffer.store.u64.le(v91,v177,v176)
  v178:u64 = const() {"value":16}
  v179:u64 = int.add.wrap(v92,v178)
  v180:usize = int.cast(v179) {"mode":"wrap"}
  _ = buffer.store.u64.le(v91,v180,v94)
  v181:u64 = const() {"value":24}
  v182:u64 = int.add.wrap(v92,v181)
  v183:usize = int.cast(v182) {"mode":"wrap"}
  _ = buffer.store.u64.le(v91,v183,v95)
  v184:u64 = const() {"value":1}
  v185:u64 = int.add.wrap(v93,v184)
  v186:u64 = call(v90,v185) {"function":"f2"}
  ret(v186)
block b12(v101:readbuf,v102:mutbuf,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v119:u64 = const() {"value":24}
  v120:u64 = int.add.wrap(v108,v119)
  v121:usize = int.cast(v120) {"mode":"wrap"}
  v122:u64 = buffer.load.u64.le(v102,v121)
  v123:bool = compare.eq(v122,v106)
  jump b13(v101,v102,v103,v104,v105,v106,v107,v108,v123)
block b13(v110:readbuf,v111:mutbuf,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:bool)
  branch v118 b14(v110,v111,v112,v113,v114,v115,v116,v117) b18(v110,v111,v112,v113,v114,v115,v116,v117)
block b14(v124:readbuf,v125:mutbuf,v126:u64,v127:u64,v128:u64,v129:u64,v130:u64,v131:u64)
  v140:u64 = const() {"value":16}
  v141:u64 = int.add.wrap(v131,v140)
  v142:usize = int.cast(v141) {"mode":"wrap"}
  v143:u64 = buffer.load.u64.le(v125,v142)
  v144:u64 = call(v125,v128,v143,v129) {"function":"f4"}
  v145:u64 = const() {"value":0}
  v146:bool = compare.ne(v144,v145)
  branch v146 b16(v124,v125) b18(v124,v125,v126,v127,v128,v129,v130,v131)
block b16(v147:readbuf,v148:mutbuf)
  v163:u64 = const() {"value":0}
  ret(v163)
block b18(v164:readbuf,v165:mutbuf,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64)
  v172:u64 = const() {"value":72}
  v173:u64 = int.add.wrap(v171,v172)
  jump b9(v164,v165,v166,v167,v168,v169,v170,v173)
end
fn f4(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:mutbuf,v6:u64,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:u64)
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
block b3(v16:mutbuf)
  v43:u64 = const() {"value":1}
  ret(v43)
block b4(v30:mutbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b5(v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v41:u64 = const() {"value":1}
  v42:u64 = int.add.wrap(v39,v41)
  jump b1(v35,v36,v37,v38,v42)
end
fn f5(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":56}
  v5:u64 = int.add.wrap(v2,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v6,v3)
  v7:usize = int.cast(v3) {"mode":"wrap"}
  v8:u8 = buffer.load(v0,v7)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = const() {"value":1}
  v11:u64 = int.add.wrap(v3,v10)
  v12:u64 = const() {"value":5}
  v13:u64 = const() {"value":123}
  v14:bool = compare.eq(v9,v13)
  branch v14 b1(v0,v1,v2,v11) b2(v0,v1,v2,v3,v9,v11,v12)
block b1(v15:readbuf,v16:mutbuf,v17:u64,v20:u64)
  v29:u64 = const() {"value":1}
  jump b48(v15,v16,v17,v20,v29)
block b2(v22:readbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64)
  v30:u64 = const() {"value":91}
  v31:bool = compare.eq(v26,v30)
  branch v31 b3(v22,v23,v24,v27) b4(v22,v23,v24,v25,v26,v28)
block b3(v32:readbuf,v33:mutbuf,v34:u64,v37:u64)
  v46:u64 = const() {"value":2}
  jump b48(v32,v33,v34,v37,v46)
block b4(v39:readbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64,v45:u64)
  v47:u64 = const() {"value":34}
  v48:bool = compare.eq(v43,v47)
  branch v48 b5(v39,v40,v41,v42) b6(v39,v40,v41,v42,v43,v45)
block b5(v49:readbuf,v50:mutbuf,v51:u64,v52:u64)
  v63:u64 = const() {"value":1}
  v64:u64 = int.add.wrap(v52,v63)
  v65:u64 = call(v49,v50,v64) {"function":"f8"}
  v66:u64 = const() {"value":0}
  v67:bool = compare.eq(v65,v66)
  branch v67 b7(v49,v50) b8(v49,v50,v51,v65)
block b6(v56:readbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64,v62:u64)
  v98:u64 = const() {"value":116}
  v99:bool = compare.eq(v60,v98)
  branch v99 b9(v56,v57,v58,v59,v60,v62) b10(v56,v57,v58,v59,v60,v62,v99)
block b7(v68:readbuf,v69:mutbuf)
  v82:u64 = const() {"value":0}
  ret(v82)
block b8(v75:readbuf,v76:mutbuf,v77:u64,v80:u64)
  v83:u64 = const() {"value":3}
  v84:u64 = const() {"value":40}
  v85:u64 = int.add.wrap(v77,v84)
  v86:u64 = const() {"value":16}
  v87:usize = int.cast(v86) {"mode":"wrap"}
  v88:u64 = buffer.load.u64.le(v76,v87)
  v89:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v76,v89,v88)
  v90:u64 = const() {"value":48}
  v91:u64 = int.add.wrap(v77,v90)
  v92:u64 = const() {"value":0}
  v93:usize = int.cast(v92) {"mode":"wrap"}
  v94:u64 = buffer.load.u64.le(v76,v93)
  v95:u64 = buffer.load.u64.le(v76,v87)
  v96:u64 = int.sub.wrap(v94,v95)
  v97:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v76,v97,v96)
  jump b48(v75,v76,v77,v80,v83)
block b9(v100:readbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v106:u64)
  v116:u64 = const() {"value":4}
  v117:u64 = int.add.wrap(v103,v116)
  v118:usize = buffer.len(v100)
  v119:u64 = int.cast(v118) {"mode":"wrap"}
  v120:bool = compare.lt(v117,v119)
  jump b10(v100,v101,v102,v103,v104,v106,v120)
block b10(v108:readbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v114:u64,v115:bool)
  branch v115 b11(v108,v109,v110,v111,v112,v114) b12(v108,v109,v110,v111,v112,v114,v115)
block b11(v121:readbuf,v122:mutbuf,v123:u64,v124:u64,v125:u64,v127:u64)
  v137:u64 = const() {"value":1}
  v138:u64 = int.add.wrap(v124,v137)
  v139:usize = int.cast(v138) {"mode":"wrap"}
  v140:u8 = buffer.load(v121,v139)
  v141:u64 = int.cast(v140) {"mode":"wrap"}
  v142:u64 = const() {"value":114}
  v143:bool = compare.eq(v141,v142)
  jump b12(v121,v122,v123,v124,v125,v127,v143)
block b12(v129:readbuf,v130:mutbuf,v131:u64,v132:u64,v133:u64,v135:u64,v136:bool)
  branch v136 b13(v129,v130,v131,v132,v133,v135) b14(v129,v130,v131,v132,v133,v135,v136)
block b13(v144:readbuf,v145:mutbuf,v146:u64,v147:u64,v148:u64,v150:u64)
  v160:u64 = const() {"value":2}
  v161:u64 = int.add.wrap(v147,v160)
  v162:usize = int.cast(v161) {"mode":"wrap"}
  v163:u8 = buffer.load(v144,v162)
  v164:u64 = int.cast(v163) {"mode":"wrap"}
  v165:u64 = const() {"value":117}
  v166:bool = compare.eq(v164,v165)
  jump b14(v144,v145,v146,v147,v148,v150,v166)
block b14(v152:readbuf,v153:mutbuf,v154:u64,v155:u64,v156:u64,v158:u64,v159:bool)
  branch v159 b15(v152,v153,v154,v155,v156,v158) b16(v152,v153,v154,v155,v156,v158,v159)
block b15(v167:readbuf,v168:mutbuf,v169:u64,v170:u64,v171:u64,v173:u64)
  v183:u64 = const() {"value":3}
  v184:u64 = int.add.wrap(v170,v183)
  v185:usize = int.cast(v184) {"mode":"wrap"}
  v186:u8 = buffer.load(v167,v185)
  v187:u64 = int.cast(v186) {"mode":"wrap"}
  v188:u64 = const() {"value":101}
  v189:bool = compare.eq(v187,v188)
  jump b16(v167,v168,v169,v170,v171,v173,v189)
block b16(v175:readbuf,v176:mutbuf,v177:u64,v178:u64,v179:u64,v181:u64,v182:bool)
  branch v182 b17(v175,v176,v177,v178,v181) b18(v175,v176,v177,v178,v179,v181)
block b17(v190:readbuf,v191:mutbuf,v192:u64,v193:u64,v196:u64)
  v204:u64 = const() {"value":4}
  v205:u64 = int.add.wrap(v193,v204)
  jump b48(v190,v191,v192,v205,v196)
block b18(v197:readbuf,v198:mutbuf,v199:u64,v200:u64,v201:u64,v203:u64)
  v206:u64 = const() {"value":110}
  v207:bool = compare.eq(v201,v206)
  branch v207 b19(v197,v198,v199,v200,v201,v203) b20(v197,v198,v199,v200,v201,v203,v207)
block b19(v208:readbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v214:u64)
  v224:u64 = const() {"value":4}
  v225:u64 = int.add.wrap(v211,v224)
  v226:usize = buffer.len(v208)
  v227:u64 = int.cast(v226) {"mode":"wrap"}
  v228:bool = compare.lt(v225,v227)
  jump b20(v208,v209,v210,v211,v212,v214,v228)
block b20(v216:readbuf,v217:mutbuf,v218:u64,v219:u64,v220:u64,v222:u64,v223:bool)
  branch v223 b21(v216,v217,v218,v219,v220,v222) b22(v216,v217,v218,v219,v220,v222,v223)
block b21(v229:readbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v235:u64)
  v245:u64 = const() {"value":1}
  v246:u64 = int.add.wrap(v232,v245)
  v247:usize = int.cast(v246) {"mode":"wrap"}
  v248:u8 = buffer.load(v229,v247)
  v249:u64 = int.cast(v248) {"mode":"wrap"}
  v250:u64 = const() {"value":117}
  v251:bool = compare.eq(v249,v250)
  jump b22(v229,v230,v231,v232,v233,v235,v251)
block b22(v237:readbuf,v238:mutbuf,v239:u64,v240:u64,v241:u64,v243:u64,v244:bool)
  branch v244 b23(v237,v238,v239,v240,v241,v243) b24(v237,v238,v239,v240,v241,v243,v244)
block b23(v252:readbuf,v253:mutbuf,v254:u64,v255:u64,v256:u64,v258:u64)
  v268:u64 = const() {"value":2}
  v269:u64 = int.add.wrap(v255,v268)
  v270:usize = int.cast(v269) {"mode":"wrap"}
  v271:u8 = buffer.load(v252,v270)
  v272:u64 = int.cast(v271) {"mode":"wrap"}
  v273:u64 = const() {"value":108}
  v274:bool = compare.eq(v272,v273)
  jump b24(v252,v253,v254,v255,v256,v258,v274)
block b24(v260:readbuf,v261:mutbuf,v262:u64,v263:u64,v264:u64,v266:u64,v267:bool)
  branch v267 b25(v260,v261,v262,v263,v264,v266) b26(v260,v261,v262,v263,v264,v266,v267)
block b25(v275:readbuf,v276:mutbuf,v277:u64,v278:u64,v279:u64,v281:u64)
  v291:u64 = const() {"value":3}
  v292:u64 = int.add.wrap(v278,v291)
  v293:usize = int.cast(v292) {"mode":"wrap"}
  v294:u8 = buffer.load(v275,v293)
  v295:u64 = int.cast(v294) {"mode":"wrap"}
  v296:u64 = const() {"value":108}
  v297:bool = compare.eq(v295,v296)
  jump b26(v275,v276,v277,v278,v279,v281,v297)
block b26(v283:readbuf,v284:mutbuf,v285:u64,v286:u64,v287:u64,v289:u64,v290:bool)
  branch v290 b27(v283,v284,v285,v286,v289) b28(v283,v284,v285,v286,v287,v289)
block b27(v298:readbuf,v299:mutbuf,v300:u64,v301:u64,v304:u64)
  v312:u64 = const() {"value":4}
  v313:u64 = int.add.wrap(v301,v312)
  jump b48(v298,v299,v300,v313,v304)
block b28(v305:readbuf,v306:mutbuf,v307:u64,v308:u64,v309:u64,v311:u64)
  v314:u64 = const() {"value":102}
  v315:bool = compare.eq(v309,v314)
  branch v315 b29(v305,v306,v307,v308,v311) b30(v305,v306,v307,v308,v311,v315)
block b29(v316:readbuf,v317:mutbuf,v318:u64,v319:u64,v322:u64)
  v332:u64 = const() {"value":5}
  v333:u64 = int.add.wrap(v319,v332)
  v334:usize = buffer.len(v316)
  v335:u64 = int.cast(v334) {"mode":"wrap"}
  v336:bool = compare.lt(v333,v335)
  jump b30(v316,v317,v318,v319,v322,v336)
block b30(v324:readbuf,v325:mutbuf,v326:u64,v327:u64,v330:u64,v331:bool)
  branch v331 b31(v324,v325,v326,v327,v330) b32(v324,v325,v326,v327,v330,v331)
block b31(v337:readbuf,v338:mutbuf,v339:u64,v340:u64,v343:u64)
  v353:u64 = const() {"value":1}
  v354:u64 = int.add.wrap(v340,v353)
  v355:usize = int.cast(v354) {"mode":"wrap"}
  v356:u8 = buffer.load(v337,v355)
  v357:u64 = int.cast(v356) {"mode":"wrap"}
  v358:u64 = const() {"value":97}
  v359:bool = compare.eq(v357,v358)
  jump b32(v337,v338,v339,v340,v343,v359)
block b32(v345:readbuf,v346:mutbuf,v347:u64,v348:u64,v351:u64,v352:bool)
  branch v352 b33(v345,v346,v347,v348,v351) b34(v345,v346,v347,v348,v351,v352)
block b33(v360:readbuf,v361:mutbuf,v362:u64,v363:u64,v366:u64)
  v376:u64 = const() {"value":2}
  v377:u64 = int.add.wrap(v363,v376)
  v378:usize = int.cast(v377) {"mode":"wrap"}
  v379:u8 = buffer.load(v360,v378)
  v380:u64 = int.cast(v379) {"mode":"wrap"}
  v381:u64 = const() {"value":108}
  v382:bool = compare.eq(v380,v381)
  jump b34(v360,v361,v362,v363,v366,v382)
block b34(v368:readbuf,v369:mutbuf,v370:u64,v371:u64,v374:u64,v375:bool)
  branch v375 b35(v368,v369,v370,v371,v374) b36(v368,v369,v370,v371,v374,v375)
block b35(v383:readbuf,v384:mutbuf,v385:u64,v386:u64,v389:u64)
  v399:u64 = const() {"value":3}
  v400:u64 = int.add.wrap(v386,v399)
  v401:usize = int.cast(v400) {"mode":"wrap"}
  v402:u8 = buffer.load(v383,v401)
  v403:u64 = int.cast(v402) {"mode":"wrap"}
  v404:u64 = const() {"value":115}
  v405:bool = compare.eq(v403,v404)
  jump b36(v383,v384,v385,v386,v389,v405)
block b36(v391:readbuf,v392:mutbuf,v393:u64,v394:u64,v397:u64,v398:bool)
  branch v398 b37(v391,v392,v393,v394,v397) b38(v391,v392,v393,v394,v397,v398)
block b37(v406:readbuf,v407:mutbuf,v408:u64,v409:u64,v412:u64)
  v422:u64 = const() {"value":4}
  v423:u64 = int.add.wrap(v409,v422)
  v424:usize = int.cast(v423) {"mode":"wrap"}
  v425:u8 = buffer.load(v406,v424)
  v426:u64 = int.cast(v425) {"mode":"wrap"}
  v427:u64 = const() {"value":101}
  v428:bool = compare.eq(v426,v427)
  jump b38(v406,v407,v408,v409,v412,v428)
block b38(v414:readbuf,v415:mutbuf,v416:u64,v417:u64,v420:u64,v421:bool)
  branch v421 b39(v414,v415,v416,v417,v420) b40(v414,v415,v416,v417)
block b39(v429:readbuf,v430:mutbuf,v431:u64,v432:u64,v435:u64)
  v443:u64 = const() {"value":5}
  v444:u64 = int.add.wrap(v432,v443)
  jump b48(v429,v430,v431,v444,v435)
block b40(v436:readbuf,v437:mutbuf,v438:u64,v439:u64)
  v445:u64 = call(v436,v439) {"function":"f7"}
  v446:u64 = const() {"value":0}
  v447:bool = compare.eq(v445,v446)
  branch v447 b41(v436,v437) b42(v436,v437,v438,v445)
block b41(v448:readbuf,v449:mutbuf)
  v462:u64 = const() {"value":0}
  ret(v462)
block b42(v455:readbuf,v456:mutbuf,v457:u64,v460:u64)
  v463:u64 = const() {"value":1}
  v464:u64 = bit.and(v460,v463)
  v465:u64 = const() {"value":0}
  v466:bool = compare.eq(v464,v465)
  v467:u64 = const() {"value":4}
  v468:u64 = const() {"value":5}
  v469:u64 = select(v466,v467,v468)
  v470:u64 = int.shr.checked(v460,v463)
  jump b48(v455,v456,v457,v470,v469)
block b48(v506:readbuf,v507:mutbuf,v508:u64,v511:u64,v512:u64)
  v513:u64 = const() {"value":32}
  v514:u64 = int.add.wrap(v508,v513)
  v515:usize = int.cast(v514) {"mode":"wrap"}
  _ = buffer.store.u64.le(v507,v515,v512)
  v516:u64 = const() {"value":64}
  v517:u64 = int.add.wrap(v508,v516)
  v518:usize = int.cast(v517) {"mode":"wrap"}
  _ = buffer.store.u64.le(v507,v518,v511)
  ret(v511)
end
fn f6(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  jump b1(v0,v1,v1)
block b1(v2:readbuf,v3:u64,v4:u64)
  v5:usize = buffer.len(v2)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:bool = compare.lt(v3,v6)
  branch v7 b2(v2,v3,v4) b3(v2,v3,v4,v7)
block b2(v8:readbuf,v9:u64,v10:u64)
  v16:usize = int.cast(v9) {"mode":"wrap"}
  v17:u8 = buffer.load(v8,v16)
  v18:u64 = int.cast(v17) {"mode":"wrap"}
  v19:u64 = const() {"value":48}
  v20:bool = compare.ge(v18,v19)
  jump b3(v8,v9,v10,v20)
block b3(v12:readbuf,v13:u64,v14:u64,v15:bool)
  branch v15 b4(v12,v13,v14) b5(v12,v13,v14,v15)
block b4(v21:readbuf,v22:u64,v23:u64)
  v29:usize = int.cast(v22) {"mode":"wrap"}
  v30:u8 = buffer.load(v21,v29)
  v31:u64 = int.cast(v30) {"mode":"wrap"}
  v32:u64 = const() {"value":57}
  v33:bool = compare.le(v31,v32)
  jump b5(v21,v22,v23,v33)
block b5(v25:readbuf,v26:u64,v27:u64,v28:bool)
  branch v28 b6(v25,v26,v27) b7(v25,v26,v27)
block b6(v34:readbuf,v35:u64,v36:u64)
  v40:u64 = const() {"value":1}
  v41:u64 = int.add.wrap(v35,v40)
  jump b1(v34,v41,v36)
block b7(v37:readbuf,v38:u64,v39:u64)
  v42:bool = compare.eq(v38,v39)
  v43:u64 = const() {"value":0}
  v44:u64 = select(v42,v43,v38)
  ret(v44)
end
fn f7(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u8 = buffer.load(v0,v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":45}
  v6:bool = compare.eq(v4,v5)
  v7:u64 = const() {"value":1}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = select(v6,v8,v1)
  v10:usize = buffer.len(v0)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:u64 = int.sub.wrap(v11,v7)
  v13:bool = compare.ge(v9,v12)
  branch v13 b1(v0) b2(v0,v9)
block b1(v14:readbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v16:readbuf,v17:u64)
  v19:usize = int.cast(v17) {"mode":"wrap"}
  v20:u8 = buffer.load(v16,v19)
  v21:u64 = int.cast(v20) {"mode":"wrap"}
  v22:u64 = const() {"value":48}
  v23:bool = compare.eq(v21,v22)
  branch v23 b3(v16,v17) b4(v16,v17)
block b3(v24:readbuf,v25:u64)
  v28:u64 = const() {"value":1}
  v29:u64 = int.add.wrap(v25,v28)
  jump b7(v24,v29)
block b4(v26:readbuf,v27:u64)
  v30:u64 = call(v26,v27) {"function":"f6"}
  v31:u64 = const() {"value":0}
  v32:bool = compare.eq(v30,v31)
  branch v32 b5(v26) b7(v26,v30)
block b5(v33:readbuf)
  v37:u64 = const() {"value":0}
  ret(v37)
block b7(v38:readbuf,v39:u64)
  v40:u64 = const() {"value":0}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  v42:u8 = buffer.load(v38,v41)
  v43:u64 = int.cast(v42) {"mode":"wrap"}
  v44:u64 = const() {"value":46}
  v45:bool = compare.eq(v43,v44)
  branch v45 b8(v38,v39) b12(v38,v39,v40)
block b8(v46:readbuf,v47:u64)
  v52:u64 = const() {"value":1}
  v53:u64 = int.add.wrap(v47,v52)
  v54:u64 = call(v46,v53) {"function":"f6"}
  v55:u64 = const() {"value":0}
  v56:bool = compare.eq(v54,v55)
  branch v56 b10(v46) b12(v46,v54,v52)
block b10(v57:readbuf)
  v63:u64 = const() {"value":0}
  ret(v63)
block b12(v64:readbuf,v65:u64,v66:u64)
  v67:usize = int.cast(v65) {"mode":"wrap"}
  v68:u8 = buffer.load(v64,v67)
  v69:u64 = int.cast(v68) {"mode":"wrap"}
  v70:u64 = const() {"value":69}
  v71:bool = compare.eq(v69,v70)
  branch v71 b14(v64,v65,v66,v71) b13(v64,v65,v66)
block b13(v72:readbuf,v73:u64,v74:u64)
  v80:usize = int.cast(v73) {"mode":"wrap"}
  v81:u8 = buffer.load(v72,v80)
  v82:u64 = int.cast(v81) {"mode":"wrap"}
  v83:u64 = const() {"value":101}
  v84:bool = compare.eq(v82,v83)
  jump b14(v72,v73,v74,v84)
block b14(v76:readbuf,v77:u64,v78:u64,v79:bool)
  branch v79 b15(v76,v77) b21(v76,v77,v78)
block b15(v85:readbuf,v86:u64)
  v91:u64 = const() {"value":1}
  v92:u64 = int.add.wrap(v86,v91)
  v93:usize = int.cast(v92) {"mode":"wrap"}
  v94:u8 = buffer.load(v85,v93)
  v95:u64 = int.cast(v94) {"mode":"wrap"}
  v96:u64 = const() {"value":43}
  v97:bool = compare.eq(v95,v96)
  branch v97 b18(v85,v92,v91,v97) b17(v85,v92,v91)
block b17(v98:readbuf,v99:u64,v100:u64)
  v106:usize = int.cast(v99) {"mode":"wrap"}
  v107:u8 = buffer.load(v98,v106)
  v108:u64 = int.cast(v107) {"mode":"wrap"}
  v109:u64 = const() {"value":45}
  v110:bool = compare.eq(v108,v109)
  jump b18(v98,v99,v100,v110)
block b18(v102:readbuf,v103:u64,v104:u64,v105:bool)
  v111:u64 = const() {"value":1}
  v112:u64 = int.add.wrap(v103,v111)
  v113:u64 = select(v105,v112,v103)
  v114:u64 = call(v102,v113) {"function":"f6"}
  v115:u64 = const() {"value":0}
  v116:bool = compare.eq(v114,v115)
  branch v116 b19(v102) b21(v102,v114,v104)
block b19(v117:readbuf)
  v123:u64 = const() {"value":0}
  ret(v123)
block b21(v124:readbuf,v125:u64,v126:u64)
  v127:u64 = const() {"value":1}
  v128:u64 = int.shl.checked(v125,v127)
  v129:u64 = bit.or(v128,v126)
  ret(v129)
end
fn f8(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v1,v4)
  v6:u64 = const() {"value":16}
  v7:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v7,v5)
  jump b1(v0,v1,v2,v5)
block b1(v8:readbuf,v9:mutbuf,v10:u64,v11:u64)
  v12:usize = buffer.len(v8)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:bool = compare.lt(v10,v13)
  branch v14 b2(v8,v9,v10,v11) b3(v8,v9)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64)
  v23:usize = int.cast(v17) {"mode":"wrap"}
  v24:u8 = buffer.load(v15,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":1}
  v27:u64 = int.add.wrap(v17,v26)
  v28:u64 = const() {"value":34}
  v29:bool = compare.eq(v25,v28)
  branch v29 b4(v15,v16,v27,v18) b5(v15,v16,v27,v18,v25)
block b3(v19:readbuf,v20:mutbuf)
  v382:u64 = const() {"value":0}
  ret(v382)
block b4(v30:readbuf,v31:mutbuf,v32:u64,v33:u64)
  v40:u64 = const() {"value":0}
  v41:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v31,v41,v33)
  ret(v32)
block b5(v35:readbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v42:u64 = const() {"value":32}
  v43:bool = compare.lt(v39,v42)
  branch v43 b6(v35,v36) b7(v35,v36,v37,v38,v39)
block b6(v44:readbuf,v45:mutbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b7(v49:readbuf,v50:mutbuf,v51:u64,v52:u64,v53:u64)
  v55:u64 = const() {"value":92}
  v56:bool = compare.eq(v53,v55)
  branch v56 b8(v49,v50,v51,v52) b9(v49,v50,v51,v52,v53)
block b8(v57:readbuf,v58:mutbuf,v59:u64,v60:u64)
  v67:usize = buffer.len(v57)
  v68:u64 = int.cast(v67) {"mode":"wrap"}
  v69:bool = compare.ge(v59,v68)
  branch v69 b10(v57,v58) b11(v57,v58,v59,v60)
block b9(v62:readbuf,v63:mutbuf,v64:u64,v65:u64,v66:u64)
  v338:u64 = const() {"value":128}
  v339:bool = compare.ge(v66,v338)
  branch v339 b45(v62,v63,v64,v65,v66) b50(v62,v63,v64,v65,v66)
block b10(v70:readbuf,v71:mutbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b11(v75:readbuf,v76:mutbuf,v77:u64,v78:u64)
  v81:usize = int.cast(v77) {"mode":"wrap"}
  v82:u8 = buffer.load(v75,v81)
  v83:u64 = int.cast(v82) {"mode":"wrap"}
  v84:u64 = const() {"value":1}
  v85:u64 = int.add.wrap(v77,v84)
  v86:u64 = const() {"value":117}
  v87:bool = compare.eq(v83,v86)
  branch v87 b12(v75,v76,v85,v78) b13(v75,v76,v85,v78,v83)
block b12(v88:readbuf,v89:mutbuf,v90:u64,v91:u64)
  v98:u64 = call(v88,v90) {"function":"f9"}
  v99:u64 = const() {"value":4}
  v100:u64 = int.add.wrap(v90,v99)
  v101:u64 = const() {"value":55296}
  v102:bool = compare.ge(v98,v101)
  v103:u64 = const() {"value":56320}
  v104:bool = compare.lt(v98,v103)
  v105:bool = bool.and(v102,v104)
  branch v105 b14(v88,v89,v100,v91,v98) b15(v88,v89,v100,v91,v98)
block b13(v93:readbuf,v94:mutbuf,v95:u64,v96:u64,v97:u64)
  v224:u64 = const() {"value":110}
  v225:bool = compare.eq(v97,v224)
  branch v225 b27(v93,v94,v95,v96) b28(v93,v94,v95,v96,v97)
block b14(v106:readbuf,v107:mutbuf,v108:u64,v109:u64,v110:u64)
  v116:u64 = const() {"value":6}
  v117:u64 = int.add.wrap(v108,v116)
  v118:usize = buffer.len(v106)
  v119:u64 = int.cast(v118) {"mode":"wrap"}
  v120:bool = compare.gt(v117,v119)
  branch v120 b17(v106,v107,v108,v109,v110,v120) b16(v106,v107,v108,v109,v110)
block b15(v111:readbuf,v112:mutbuf,v113:u64,v114:u64,v115:u64)
  v200:u64 = const() {"value":65535}
  v201:bool = compare.gt(v115,v200)
  v202:u64 = const() {"value":56320}
  v203:bool = compare.ge(v115,v202)
  v204:u64 = const() {"value":57344}
  v205:bool = compare.lt(v115,v204)
  v206:bool = bool.and(v203,v205)
  v207:bool = bool.or(v201,v206)
  branch v207 b24(v111,v112) b50(v111,v112,v113,v114,v115)
block b16(v121:readbuf,v122:mutbuf,v123:u64,v124:u64,v125:u64)
  v133:usize = int.cast(v123) {"mode":"wrap"}
  v134:u8 = buffer.load(v121,v133)
  v135:u64 = int.cast(v134) {"mode":"wrap"}
  v136:u64 = const() {"value":92}
  v137:bool = compare.ne(v135,v136)
  jump b17(v121,v122,v123,v124,v125,v137)
block b17(v127:readbuf,v128:mutbuf,v129:u64,v130:u64,v131:u64,v132:bool)
  branch v132 b19(v127,v128,v129,v130,v131,v132) b18(v127,v128,v129,v130,v131)
block b18(v138:readbuf,v139:mutbuf,v140:u64,v141:u64,v142:u64)
  v150:u64 = const() {"value":1}
  v151:u64 = int.add.wrap(v140,v150)
  v152:usize = int.cast(v151) {"mode":"wrap"}
  v153:u8 = buffer.load(v138,v152)
  v154:u64 = int.cast(v153) {"mode":"wrap"}
  v155:u64 = const() {"value":117}
  v156:bool = compare.ne(v154,v155)
  jump b19(v138,v139,v140,v141,v142,v156)
block b19(v144:readbuf,v145:mutbuf,v146:u64,v147:u64,v148:u64,v149:bool)
  branch v149 b20(v144,v145) b21(v144,v145,v146,v147,v148)
block b20(v157:readbuf,v158:mutbuf)
  v167:u64 = const() {"value":0}
  ret(v167)
block b21(v162:readbuf,v163:mutbuf,v164:u64,v165:u64,v166:u64)
  v168:u64 = const() {"value":2}
  v169:u64 = int.add.wrap(v164,v168)
  v170:u64 = call(v162,v169) {"function":"f9"}
  v171:u64 = const() {"value":56320}
  v172:bool = compare.lt(v170,v171)
  v173:u64 = const() {"value":57343}
  v174:bool = compare.gt(v170,v173)
  v175:bool = bool.or(v172,v174)
  branch v175 b22(v162,v163) b23(v162,v163,v164,v165,v166,v170)
block b22(v176:readbuf,v177:mutbuf)
  v188:u64 = const() {"value":0}
  ret(v188)
block b23(v182:readbuf,v183:mutbuf,v184:u64,v185:u64,v186:u64,v187:u64)
  v189:u64 = const() {"value":65536}
  v190:u64 = const() {"value":55296}
  v191:u64 = int.sub.wrap(v186,v190)
  v192:u64 = const() {"value":10}
  v193:u64 = int.shl.checked(v191,v192)
  v194:u64 = int.add.wrap(v189,v193)
  v195:u64 = const() {"value":56320}
  v196:u64 = int.sub.wrap(v187,v195)
  v197:u64 = int.add.wrap(v194,v196)
  v198:u64 = const() {"value":6}
  v199:u64 = int.add.wrap(v184,v198)
  jump b50(v182,v183,v199,v185,v197)
block b24(v208:readbuf,v209:mutbuf)
  v218:u64 = const() {"value":0}
  ret(v218)
block b27(v226:readbuf,v227:mutbuf,v228:u64,v229:u64)
  v236:u64 = const() {"value":10}
  jump b50(v226,v227,v228,v229,v236)
block b28(v231:readbuf,v232:mutbuf,v233:u64,v234:u64,v235:u64)
  v237:u64 = const() {"value":114}
  v238:bool = compare.eq(v235,v237)
  branch v238 b29(v231,v232,v233,v234) b30(v231,v232,v233,v234,v235)
block b29(v239:readbuf,v240:mutbuf,v241:u64,v242:u64)
  v249:u64 = const() {"value":13}
  jump b50(v239,v240,v241,v242,v249)
block b30(v244:readbuf,v245:mutbuf,v246:u64,v247:u64,v248:u64)
  v250:u64 = const() {"value":116}
  v251:bool = compare.eq(v248,v250)
  branch v251 b31(v244,v245,v246,v247) b32(v244,v245,v246,v247,v248)
block b31(v252:readbuf,v253:mutbuf,v254:u64,v255:u64)
  v262:u64 = const() {"value":9}
  jump b50(v252,v253,v254,v255,v262)
block b32(v257:readbuf,v258:mutbuf,v259:u64,v260:u64,v261:u64)
  v263:u64 = const() {"value":98}
  v264:bool = compare.eq(v261,v263)
  branch v264 b33(v257,v258,v259,v260) b34(v257,v258,v259,v260,v261)
block b33(v265:readbuf,v266:mutbuf,v267:u64,v268:u64)
  v275:u64 = const() {"value":8}
  jump b50(v265,v266,v267,v268,v275)
block b34(v270:readbuf,v271:mutbuf,v272:u64,v273:u64,v274:u64)
  v276:u64 = const() {"value":102}
  v277:bool = compare.eq(v274,v276)
  branch v277 b35(v270,v271,v272,v273) b36(v270,v271,v272,v273,v274)
block b35(v278:readbuf,v279:mutbuf,v280:u64,v281:u64)
  v288:u64 = const() {"value":12}
  jump b50(v278,v279,v280,v281,v288)
block b36(v283:readbuf,v284:mutbuf,v285:u64,v286:u64,v287:u64)
  v289:u64 = const() {"value":34}
  v290:bool = compare.ne(v287,v289)
  v291:u64 = const() {"value":47}
  v292:bool = compare.ne(v287,v291)
  v293:bool = bool.and(v290,v292)
  v294:u64 = const() {"value":92}
  v295:bool = compare.ne(v287,v294)
  v296:bool = bool.and(v293,v295)
  branch v296 b37(v283,v284) b50(v283,v284,v285,v286,v287)
block b37(v297:readbuf,v298:mutbuf)
  v307:u64 = const() {"value":0}
  ret(v307)
block b45(v340:readbuf,v341:mutbuf,v342:u64,v343:u64,v344:u64)
  v350:u64 = call(v340,v342,v344) {"function":"f10"}
  v351:u64 = const() {"value":0}
  v352:bool = compare.eq(v350,v351)
  branch v352 b47(v340,v341) b48(v340,v341,v342,v343,v350)
block b47(v353:readbuf,v354:mutbuf)
  v365:u64 = const() {"value":0}
  ret(v365)
block b48(v359:readbuf,v360:mutbuf,v361:u64,v362:u64,v364:u64)
  v366:u64 = const() {"value":7}
  v367:u64 = bit.and(v364,v366)
  v368:u64 = int.add.wrap(v361,v367)
  v369:u64 = const() {"value":3}
  v370:u64 = int.shr.checked(v364,v369)
  jump b50(v359,v360,v368,v362,v370)
block b50(v376:readbuf,v377:mutbuf,v378:u64,v379:u64,v380:u64)
  v381:u64 = call(v377,v379,v380) {"function":"f11"}
  jump b1(v376,v377,v378,v381)
end
fn f9(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:u64 = int.sub.wrap(v3,v1)
  v5:u64 = const() {"value":4}
  v6:bool = compare.lt(v4,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":4294967295}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":0}
  jump b3(v9,v10,v12,v12)
block b3(v13:readbuf,v14:u64,v15:u64,v16:u64)
  v17:u64 = const() {"value":4}
  v18:bool = compare.lt(v16,v17)
  branch v18 b4(v13,v14,v15,v16) b5(v13,v15)
block b4(v19:readbuf,v20:u64,v21:u64,v22:u64)
  v27:u64 = int.add.wrap(v20,v22)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u8 = buffer.load(v19,v28)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":48}
  v32:bool = compare.ge(v30,v31)
  v33:u64 = const() {"value":57}
  v34:bool = compare.le(v30,v33)
  v35:bool = bool.and(v32,v34)
  branch v35 b6(v19,v20,v21,v22,v30) b7(v19,v20,v21,v22,v30)
block b5(v23:readbuf,v25:u64)
  ret(v25)
block b6(v36:readbuf,v37:u64,v38:u64,v39:u64,v40:u64)
  v46:u64 = const() {"value":48}
  v47:u64 = int.sub.wrap(v40,v46)
  jump b13(v36,v37,v38,v39,v47)
block b7(v41:readbuf,v42:u64,v43:u64,v44:u64,v45:u64)
  v48:u64 = const() {"value":65}
  v49:bool = compare.ge(v45,v48)
  v50:u64 = const() {"value":70}
  v51:bool = compare.le(v45,v50)
  v52:bool = bool.and(v49,v51)
  branch v52 b8(v41,v42,v43,v44,v45) b9(v41,v42,v43,v44,v45)
block b8(v53:readbuf,v54:u64,v55:u64,v56:u64,v57:u64)
  v63:u64 = const() {"value":55}
  v64:u64 = int.sub.wrap(v57,v63)
  jump b13(v53,v54,v55,v56,v64)
block b9(v58:readbuf,v59:u64,v60:u64,v61:u64,v62:u64)
  v65:u64 = const() {"value":97}
  v66:bool = compare.ge(v62,v65)
  v67:u64 = const() {"value":102}
  v68:bool = compare.le(v62,v67)
  v69:bool = bool.and(v66,v68)
  branch v69 b10(v58,v59,v60,v61,v62) b11(v58)
block b10(v70:readbuf,v71:u64,v72:u64,v73:u64,v74:u64)
  v80:u64 = const() {"value":87}
  v81:u64 = int.sub.wrap(v74,v80)
  jump b13(v70,v71,v72,v73,v81)
block b11(v75:readbuf)
  v82:u64 = const() {"value":4294967295}
  ret(v82)
block b13(v88:readbuf,v89:u64,v90:u64,v91:u64,v92:u64)
  v93:u64 = const() {"value":4}
  v94:u64 = int.shl.checked(v90,v93)
  v95:u64 = bit.or(v94,v92)
  v96:u64 = const() {"value":1}
  v97:u64 = int.add.wrap(v91,v96)
  jump b3(v88,v89,v95,v97)
end
fn f10(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":194}
  v4:bool = compare.lt(v2,v3)
  v5:u64 = const() {"value":244}
  v6:bool = compare.gt(v2,v5)
  v7:bool = bool.or(v4,v6)
  branch v7 b1(v0) b2(v0,v1,v2)
block b1(v8:readbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v11:readbuf,v12:u64,v13:u64)
  v15:u64 = const() {"value":224}
  v16:bool = compare.lt(v13,v15)
  v17:u64 = const() {"value":1}
  v18:u64 = const() {"value":240}
  v19:bool = compare.lt(v13,v18)
  v20:u64 = const() {"value":2}
  v21:u64 = const() {"value":3}
  v22:u64 = select(v19,v20,v21)
  v23:u64 = select(v16,v17,v22)
  v24:usize = buffer.len(v11)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = int.sub.wrap(v25,v12)
  v27:bool = compare.lt(v26,v23)
  branch v27 b3(v11) b4(v11,v12,v13,v23)
block b3(v28:readbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b4(v32:readbuf,v33:u64,v34:u64,v35:u64)
  v37:u64 = const() {"value":63}
  v38:u64 = int.shr.checked(v37,v35)
  v39:u64 = bit.and(v34,v38)
  v40:u64 = const() {"value":0}
  jump b5(v32,v33,v35,v39,v40)
block b5(v41:readbuf,v42:u64,v44:u64,v45:u64,v46:u64)
  v47:bool = compare.lt(v46,v44)
  branch v47 b6(v41,v42,v44,v45,v46) b7(v41,v44,v45)
block b6(v48:readbuf,v49:u64,v51:u64,v52:u64,v53:u64)
  v60:u64 = int.add.wrap(v49,v53)
  v61:usize = int.cast(v60) {"mode":"wrap"}
  v62:u8 = buffer.load(v48,v61)
  v63:u64 = int.cast(v62) {"mode":"wrap"}
  v64:u64 = const() {"value":192}
  v65:u64 = bit.and(v63,v64)
  v66:u64 = const() {"value":128}
  v67:bool = compare.ne(v65,v66)
  branch v67 b8(v48) b9(v48,v49,v51,v52,v53,v63)
block b7(v54:readbuf,v57:u64,v58:u64)
  v90:u64 = const() {"value":2}
  v91:bool = compare.eq(v57,v90)
  v92:u64 = const() {"value":2048}
  v93:bool = compare.lt(v58,v92)
  v94:bool = bool.and(v91,v93)
  v95:u64 = const() {"value":3}
  v96:bool = compare.eq(v57,v95)
  v97:u64 = const() {"value":65536}
  v98:bool = compare.lt(v58,v97)
  v99:bool = bool.and(v96,v98)
  v100:bool = bool.or(v94,v99)
  branch v100 b10(v54) b11(v54,v57,v58)
block b8(v68:readbuf)
  v82:u64 = const() {"value":0}
  ret(v82)
block b9(v75:readbuf,v76:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v83:u64 = const() {"value":6}
  v84:u64 = int.shl.checked(v79,v83)
  v85:u64 = const() {"value":63}
  v86:u64 = bit.and(v81,v85)
  v87:u64 = bit.or(v84,v86)
  v88:u64 = const() {"value":1}
  v89:u64 = int.add.wrap(v80,v88)
  jump b5(v75,v76,v78,v87,v89)
block b10(v101:readbuf)
  v113:u64 = const() {"value":0}
  ret(v113)
block b11(v107:readbuf,v110:u64,v111:u64)
  v114:u64 = const() {"value":1114111}
  v115:bool = compare.gt(v111,v114)
  v116:u64 = const() {"value":55296}
  v117:bool = compare.ge(v111,v116)
  v118:u64 = const() {"value":57344}
  v119:bool = compare.lt(v111,v118)
  v120:bool = bool.and(v117,v119)
  v121:bool = bool.or(v115,v120)
  branch v121 b12(v107) b13(v107,v110,v111)
block b12(v122:readbuf)
  v134:u64 = const() {"value":0}
  ret(v134)
block b13(v128:readbuf,v131:u64,v132:u64)
  v135:u64 = const() {"value":3}
  v136:u64 = int.shl.checked(v132,v135)
  v137:u64 = bit.or(v136,v131)
  ret(v137)
end
fn f11(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":128}
  v4:bool = compare.lt(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v11:usize = int.cast(v6) {"mode":"wrap"}
  v12:u8 = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store(v5,v11,v12)
  v13:u64 = const() {"value":1}
  v14:u64 = int.add.wrap(v6,v13)
  ret(v14)
block b2(v8:mutbuf,v9:u64,v10:u64)
  v15:u64 = const() {"value":2048}
  v16:bool = compare.lt(v10,v15)
  branch v16 b3(v8,v9,v10) b4(v8,v9,v10)
block b3(v17:mutbuf,v18:u64,v19:u64)
  v23:u64 = const() {"value":192}
  v24:u64 = const() {"value":6}
  v25:u64 = int.shr.checked(v19,v24)
  v26:u64 = bit.or(v23,v25)
  v27:usize = int.cast(v18) {"mode":"wrap"}
  v28:u8 = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store(v17,v27,v28)
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v18,v29)
  jump b8(v17,v30,v19)
block b4(v20:mutbuf,v21:u64,v22:u64)
  v31:u64 = const() {"value":65536}
  v32:bool = compare.lt(v22,v31)
  branch v32 b5(v20,v21,v22) b6(v20,v21,v22)
block b5(v33:mutbuf,v34:u64,v35:u64)
  v39:u64 = const() {"value":224}
  v40:u64 = const() {"value":12}
  v41:u64 = int.shr.checked(v35,v40)
  v42:u64 = bit.or(v39,v41)
  v43:usize = int.cast(v34) {"mode":"wrap"}
  v44:u8 = int.cast(v42) {"mode":"wrap"}
  _ = buffer.store(v33,v43,v44)
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v34,v45)
  v47:u64 = const() {"value":128}
  v48:u64 = const() {"value":6}
  v49:u64 = int.shr.checked(v35,v48)
  v50:u64 = const() {"value":63}
  v51:u64 = bit.and(v49,v50)
  v52:u64 = bit.or(v47,v51)
  v53:usize = int.cast(v46) {"mode":"wrap"}
  v54:u8 = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store(v33,v53,v54)
  v55:u64 = const() {"value":2}
  v56:u64 = int.add.wrap(v34,v55)
  jump b8(v33,v56,v35)
block b6(v36:mutbuf,v37:u64,v38:u64)
  v57:u64 = const() {"value":240}
  v58:u64 = const() {"value":18}
  v59:u64 = int.shr.checked(v38,v58)
  v60:u64 = bit.or(v57,v59)
  v61:usize = int.cast(v37) {"mode":"wrap"}
  v62:u8 = int.cast(v60) {"mode":"wrap"}
  _ = buffer.store(v36,v61,v62)
  v63:u64 = const() {"value":1}
  v64:u64 = int.add.wrap(v37,v63)
  v65:u64 = const() {"value":128}
  v66:u64 = const() {"value":12}
  v67:u64 = int.shr.checked(v38,v66)
  v68:u64 = const() {"value":63}
  v69:u64 = bit.and(v67,v68)
  v70:u64 = bit.or(v65,v69)
  v71:usize = int.cast(v64) {"mode":"wrap"}
  v72:u8 = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store(v36,v71,v72)
  v73:u64 = const() {"value":2}
  v74:u64 = int.add.wrap(v37,v73)
  v75:u64 = const() {"value":6}
  v76:u64 = int.shr.checked(v38,v75)
  v77:u64 = bit.and(v76,v68)
  v78:u64 = bit.or(v65,v77)
  v79:usize = int.cast(v74) {"mode":"wrap"}
  v80:u8 = int.cast(v78) {"mode":"wrap"}
  _ = buffer.store(v36,v79,v80)
  v81:u64 = const() {"value":3}
  v82:u64 = int.add.wrap(v37,v81)
  jump b8(v36,v82,v38)
block b8(v86:mutbuf,v87:u64,v88:u64)
  v89:u64 = const() {"value":128}
  v90:u64 = const() {"value":63}
  v91:u64 = bit.and(v88,v90)
  v92:u64 = bit.or(v89,v91)
  v93:usize = int.cast(v87) {"mode":"wrap"}
  v94:u8 = int.cast(v92) {"mode":"wrap"}
  _ = buffer.store(v86,v93,v94)
  v95:u64 = const() {"value":1}
  v96:u64 = int.add.wrap(v87,v95)
  ret(v96)
end
fn f12(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v1,v3)
  branch v4 b2(v0,v1,v2,v4) b1(v0,v1,v2)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":32}
  v14:u64 = int.add.wrap(v6,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v5,v15)
  v17:u64 = const() {"value":1}
  v18:bool = compare.ne(v16,v17)
  jump b2(v5,v6,v7,v18)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9) b4(v9,v10,v11)
block b3(v19:mutbuf)
  v25:u64 = const() {"value":0}
  ret(v25)
block b4(v22:mutbuf,v23:u64,v24:u64)
  v26:u64 = const() {"value":72}
  v27:u64 = int.add.wrap(v23,v26)
  v28:u64 = const() {"value":0}
  jump b5(v22,v23,v24,v27,v28)
block b5(v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64)
  v34:u64 = const() {"value":8}
  v35:usize = int.cast(v34) {"mode":"wrap"}
  v36:u64 = buffer.load.u64.le(v29,v35)
  v37:bool = compare.lt(v32,v36)
  branch v37 b6(v29,v30,v31,v32,v33) b7(v29,v33)
block b6(v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v48:usize = int.cast(v41) {"mode":"wrap"}
  v49:u64 = buffer.load.u64.le(v38,v48)
  v50:bool = compare.eq(v49,v39)
  branch v50 b8(v38,v39,v40,v41,v42) b15(v38,v39,v40,v41,v42)
block b7(v43:mutbuf,v47:u64)
  ret(v47)
block b8(v51:mutbuf,v52:u64,v53:u64,v54:u64,v55:u64)
  v61:u64 = const() {"value":0}
  v62:bool = compare.eq(v53,v61)
  branch v62 b10(v51,v52,v53,v54,v55) b11(v51,v52,v53,v54,v55)
block b10(v63:mutbuf,v64:u64,v65:u64,v66:u64,v67:u64)
  v73:u64 = const() {"value":1}
  v74:u64 = int.add.wrap(v67,v73)
  jump b15(v63,v64,v65,v66,v74)
block b11(v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64)
  v75:u64 = const() {"value":8}
  v76:u64 = int.add.wrap(v71,v75)
  v77:usize = int.cast(v76) {"mode":"wrap"}
  v78:u64 = buffer.load.u64.le(v68,v77)
  v79:bool = compare.eq(v78,v70)
  branch v79 b12(v68,v71) b15(v68,v69,v70,v71,v72)
block b12(v80:mutbuf,v83:u64)
  ret(v83)
block b15(v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64)
  v100:u64 = const() {"value":72}
  v101:u64 = int.add.wrap(v98,v100)
  jump b5(v95,v96,v97,v101,v99)
end
fn f13(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:bool = compare.eq(v1,v2)
  branch v3 b2(v0,v1,v3) b1(v0,v1)
block b1(v4:mutbuf,v5:u64)
  v10:u64 = const() {"value":32}
  v11:u64 = int.add.wrap(v5,v10)
  v12:usize = int.cast(v11) {"mode":"wrap"}
  v13:u64 = buffer.load.u64.le(v4,v12)
  v14:u64 = const() {"value":3}
  v15:bool = compare.ne(v13,v14)
  jump b2(v4,v5,v15)
block b2(v7:mutbuf,v8:u64,v9:bool)
  branch v9 b3(v7) b4(v7,v8)
block b3(v16:mutbuf)
  v20:u64 = const() {"value":0}
  ret(v20)
block b4(v18:mutbuf,v19:u64)
  v21:u64 = const() {"value":40}
  v22:u64 = int.add.wrap(v19,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  v24:u64 = buffer.load.u64.le(v18,v23)
  v25:u64 = const() {"value":48}
  v26:u64 = int.add.wrap(v19,v25)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u64 = buffer.load.u64.le(v18,v27)
  v29:u64 = call(v18,v24,v28) {"function":"f22"}
  ret(v29)
end
fn f14(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":128}
  v5:u64 = const() {"value":2}
  v6:u64 = call(v2,v4,v5) {"function":"f12"}
  v7:u64 = const() {"value":1}
  v8:u64 = call(v2,v4,v7) {"function":"f12"}
  v9:u64 = call(v2,v8) {"function":"f13"}
  v10:u64 = const() {"value":14}
  v11:bool = compare.ne(v9,v10)
  branch v11 b2(v0,v1,v2,v3,v6,v11) b1(v0,v1,v2,v3,v6)
block b1(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v16,v24)
  jump b2(v12,v13,v14,v15,v16,v25)
block b2(v18:readbuf,v19:mutbuf,v20:mutbuf,v21:u64,v22:u64,v23:bool)
  branch v23 b4(v18,v19,v20,v21,v22,v23) b3(v18,v19,v20,v21,v22)
block b3(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64,v30:u64)
  v38:u64 = const() {"value":32}
  v39:u64 = int.add.wrap(v30,v38)
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v28,v40)
  v42:u64 = const() {"value":3}
  v43:bool = compare.ne(v41,v42)
  jump b4(v26,v27,v28,v29,v30,v43)
block b4(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b5(v32,v33,v34) b6(v32,v33,v34,v35,v36)
block b5(v44:readbuf,v45:mutbuf,v46:mutbuf)
  v54:u64 = const() {"value":0}
  v55:u64 = const() {"value":32600}
  v56:u64 = call(v44,v45,v46,v54,v55) {"function":"f21"}
  ret(v56)
block b6(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v57:u64 = call(v51,v53) {"function":"f13"}
  v58:u64 = const() {"value":128}
  v59:u64 = const() {"value":4}
  v60:u64 = call(v51,v58,v59) {"function":"f12"}
  v61:u64 = const() {"value":0}
  v62:bool = compare.eq(v60,v61)
  branch v62 b7(v49,v50,v51,v52,v57) b8(v49,v50,v51,v52,v57,v60)
block b7(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:u64,v68:u64)
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v66,v77)
  v79:u64 = const() {"value":16}
  v80:bool = compare.eq(v68,v79)
  v81:bool = bool.and(v78,v80)
  branch v81 b9(v63,v64,v65) b11(v63,v64,v65)
block b8(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v75:u64,v76:u64)
  v110:u64 = const() {"value":32}
  v111:u64 = int.add.wrap(v76,v110)
  v112:usize = int.cast(v111) {"mode":"wrap"}
  v113:u64 = buffer.load.u64.le(v72,v112)
  v114:u64 = const() {"value":3}
  v115:bool = compare.ne(v113,v114)
  v116:u64 = const() {"value":4}
  v117:bool = compare.ne(v113,v116)
  v118:bool = bool.and(v115,v117)
  branch v118 b13(v70,v71,v72,v73,v75,v76,v118) b12(v70,v71,v72,v73,v75,v76)
block b9(v82:readbuf,v83:mutbuf,v84:mutbuf)
  v96:u64 = const() {"value":0}
  v97:u64 = const() {"value":2}
  v98:usize = int.cast(v96) {"mode":"wrap"}
  _ = buffer.store.u64.le(v83,v98,v97)
  jump b11(v82,v83,v84)
block b11(v99:readbuf,v100:mutbuf,v101:mutbuf)
  v106:u64 = const() {"value":8}
  v107:u64 = const() {"value":1}
  v108:usize = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store.u64.le(v100,v108,v107)
  v109:u64 = const() {"value":88}
  ret(v109)
block b12(v119:readbuf,v120:mutbuf,v121:mutbuf,v122:u64,v124:u64,v125:u64)
  v137:u64 = const() {"value":64}
  v138:u64 = int.add.wrap(v125,v137)
  v139:usize = int.cast(v138) {"mode":"wrap"}
  v140:u64 = buffer.load.u64.le(v121,v139)
  v141:u64 = const() {"value":56}
  v142:u64 = int.add.wrap(v125,v141)
  v143:usize = int.cast(v142) {"mode":"wrap"}
  v144:u64 = buffer.load.u64.le(v121,v143)
  v145:u64 = int.sub.wrap(v140,v144)
  v146:u64 = const() {"value":512}
  v147:bool = compare.gt(v145,v146)
  jump b13(v119,v120,v121,v122,v124,v125,v147)
block b13(v128:readbuf,v129:mutbuf,v130:mutbuf,v131:u64,v133:u64,v134:u64,v136:bool)
  branch v136 b14(v128,v129,v130) b15(v128,v129,v130,v131,v133,v134)
block b14(v148:readbuf,v149:mutbuf,v150:mutbuf)
  v164:u64 = const() {"value":0}
  v165:u64 = const() {"value":32600}
  v166:u64 = call(v148,v149,v150,v164,v165) {"function":"f21"}
  ret(v166)
block b15(v156:readbuf,v157:mutbuf,v158:mutbuf,v159:u64,v161:u64,v162:u64)
  v167:u64 = const() {"value":128}
  v168:u64 = const() {"value":3}
  v169:u64 = call(v158,v167,v168) {"function":"f12"}
  v170:u64 = const() {"value":0}
  v171:bool = compare.ne(v169,v170)
  branch v171 b16(v156,v157,v158,v159,v161,v162,v169) b17(v156,v157,v158,v159,v161,v162,v169,v171)
block b16(v172:readbuf,v173:mutbuf,v174:mutbuf,v175:u64,v177:u64,v178:u64,v180:u64)
  v192:u64 = const() {"value":32}
  v193:u64 = int.add.wrap(v180,v192)
  v194:usize = int.cast(v193) {"mode":"wrap"}
  v195:u64 = buffer.load.u64.le(v174,v194)
  v196:u64 = const() {"value":1}
  v197:bool = compare.ne(v195,v196)
  jump b17(v172,v173,v174,v175,v177,v178,v180,v197)
block b17(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v187:u64,v188:u64,v190:u64,v191:bool)
  branch v191 b18(v182,v183,v184,v188) b19(v182,v183,v184,v185,v187,v188,v190)
block b18(v198:readbuf,v199:mutbuf,v200:mutbuf,v204:u64)
  v216:u64 = const() {"value":32602}
  v217:u64 = call(v198,v199,v200,v204,v216) {"function":"f21"}
  ret(v217)
block b19(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v212:u64,v213:u64,v215:u64)
  v218:u64 = const() {"value":15}
  v219:bool = compare.eq(v212,v218)
  v220:u64 = const() {"value":0}
  v221:bool = compare.eq(v210,v220)
  v222:bool = bool.and(v219,v221)
  branch v222 b20(v207,v208,v209,v213,v215) b21(v207,v208,v209,v210,v212,v213,v215)
block b20(v223:readbuf,v224:mutbuf,v225:mutbuf,v229:u64,v231:u64)
  v241:u64 = const() {"value":13}
  v242:u64 = call(v225,v231,v241) {"function":"f12"}
  v243:u64 = const() {"value":0}
  v244:bool = compare.eq(v242,v243)
  branch v244 b23(v223,v224,v225,v229,v242,v244) b22(v223,v224,v225,v229,v242)
block b21(v232:readbuf,v233:mutbuf,v234:mutbuf,v235:u64,v237:u64,v238:u64,v240:u64)
  v307:u64 = const() {"value":17}
  v308:bool = compare.eq(v237,v307)
  v309:u64 = const() {"value":2}
  v310:bool = compare.eq(v235,v309)
  v311:u64 = const() {"value":18}
  v312:bool = compare.eq(v237,v311)
  v313:bool = bool.and(v310,v312)
  v314:bool = bool.or(v308,v313)
  branch v314 b26(v232,v233,v234,v237,v238) b27(v232,v233,v234,v235,v237,v238,v240)
block b22(v245:readbuf,v246:mutbuf,v247:mutbuf,v251:u64,v254:u64)
  v267:u64 = const() {"value":32}
  v268:u64 = int.add.wrap(v254,v267)
  v269:usize = int.cast(v268) {"mode":"wrap"}
  v270:u64 = buffer.load.u64.le(v247,v269)
  v271:u64 = const() {"value":3}
  v272:bool = compare.ne(v270,v271)
  jump b23(v245,v246,v247,v251,v254,v272)
block b23(v256:readbuf,v257:mutbuf,v258:mutbuf,v262:u64,v265:u64,v266:bool)
  branch v266 b24(v256,v257,v258,v262) b25(v256,v257,v258,v262,v265)
block b24(v273:readbuf,v274:mutbuf,v275:mutbuf,v279:u64)
  v293:u64 = const() {"value":32602}
  v294:u64 = call(v273,v274,v275,v279,v293) {"function":"f21"}
  ret(v294)
block b25(v283:readbuf,v284:mutbuf,v285:mutbuf,v289:u64,v292:u64)
  v295:u64 = call(v285,v292) {"function":"f13"}
  v296:u64 = const() {"value":0}
  v297:u64 = const() {"value":1}
  v298:usize = int.cast(v296) {"mode":"wrap"}
  _ = buffer.store.u64.le(v284,v298,v297)
  v299:u64 = const() {"value":20}
  v300:bool = compare.ge(v295,v299)
  v301:u64 = const() {"value":23}
  v302:bool = compare.le(v295,v301)
  v303:bool = bool.and(v300,v302)
  v304:u64 = const() {"value":22}
  v305:u64 = select(v303,v295,v304)
  v306:u64 = call(v283,v284,v285,v289,v305) {"function":"f21"}
  ret(v306)
block b26(v315:readbuf,v316:mutbuf,v317:mutbuf,v320:u64,v321:u64)
  v333:u64 = call(v315,v316,v317,v321,v320) {"function":"f21"}
  ret(v333)
block b27(v324:readbuf,v325:mutbuf,v326:mutbuf,v327:u64,v329:u64,v330:u64,v332:u64)
  v334:u64 = const() {"value":2}
  v335:bool = compare.ne(v327,v334)
  v336:u64 = const() {"value":19}
  v337:bool = compare.ne(v329,v336)
  v338:bool = bool.or(v335,v337)
  branch v338 b28(v324,v325,v326,v330) b29(v324,v325,v326,v330,v332)
block b28(v339:readbuf,v340:mutbuf,v341:mutbuf,v345:u64)
  v357:u64 = const() {"value":32601}
  v358:u64 = call(v339,v340,v341,v345,v357) {"function":"f21"}
  ret(v358)
block b29(v348:readbuf,v349:mutbuf,v350:mutbuf,v354:u64,v356:u64)
  v359:u64 = const() {"value":5}
  v360:u64 = call(v350,v356,v359) {"function":"f12"}
  v361:u64 = const() {"value":6}
  v362:u64 = call(v350,v356,v361) {"function":"f12"}
  v363:u64 = const() {"value":0}
  v364:bool = compare.eq(v360,v363)
  branch v364 b31(v348,v349,v350,v354,v356,v360,v362,v364) b30(v348,v349,v350,v354,v356,v360,v362)
block b30(v365:readbuf,v366:mutbuf,v367:mutbuf,v371:u64,v373:u64,v374:u64,v375:u64)
  v389:u64 = const() {"value":0}
  v390:bool = compare.eq(v375,v389)
  jump b31(v365,v366,v367,v371,v373,v374,v375,v390)
block b31(v377:readbuf,v378:mutbuf,v379:mutbuf,v383:u64,v385:u64,v386:u64,v387:u64,v388:bool)
  branch v388 b33(v377,v378,v379,v383,v386,v387,v388) b32(v377,v378,v379,v383,v385,v386,v387)
block b32(v391:readbuf,v392:mutbuf,v393:mutbuf,v397:u64,v399:u64,v400:u64,v401:u64)
  v415:u64 = const() {"value":0}
  v416:u64 = call(v393,v399,v415) {"function":"f12"}
  v417:u64 = const() {"value":7}
  v418:u64 = call(v393,v399,v417) {"function":"f12"}
  v419:bool = compare.eq(v418,v415)
  v420:u64 = const() {"value":2}
  v421:u64 = const() {"value":3}
  v422:u64 = select(v419,v420,v421)
  v423:bool = compare.ne(v416,v422)
  jump b33(v391,v392,v393,v397,v400,v401,v423)
block b33(v403:readbuf,v404:mutbuf,v405:mutbuf,v409:u64,v412:u64,v413:u64,v414:bool)
  branch v414 b34(v403,v404,v405,v409) b35(v403,v404,v405,v409,v412,v413)
block b34(v424:readbuf,v425:mutbuf,v426:mutbuf,v430:u64)
  v446:u64 = const() {"value":32602}
  v447:u64 = call(v424,v425,v426,v430,v446) {"function":"f21"}
  ret(v447)
block b35(v435:readbuf,v436:mutbuf,v437:mutbuf,v441:u64,v444:u64,v445:u64)
  v448:u64 = call(v437,v444) {"function":"f13"}
  v449:u64 = const() {"value":24}
  v450:bool = compare.lt(v448,v449)
  branch v450 b37(v435,v436,v437,v441,v445,v448,v450) b36(v435,v436,v437,v441,v445,v448)
block b36(v451:readbuf,v452:mutbuf,v453:mutbuf,v457:u64,v461:u64,v462:u64)
  v477:u64 = const() {"value":27}
  v478:bool = compare.gt(v462,v477)
  jump b37(v451,v452,v453,v457,v461,v462,v478)
block b37(v464:readbuf,v465:mutbuf,v466:mutbuf,v470:u64,v474:u64,v475:u64,v476:bool)
  branch v476 b39(v464,v465,v466,v470,v474,v475,v476) b38(v464,v465,v466,v470,v474,v475)
block b38(v479:readbuf,v480:mutbuf,v481:mutbuf,v485:u64,v489:u64,v490:u64)
  v505:u64 = call(v481,v489,v490) {"function":"f16"}
  v506:u64 = const() {"value":1}
  v507:bool = compare.ne(v505,v506)
  jump b39(v479,v480,v481,v485,v489,v490,v507)
block b39(v492:readbuf,v493:mutbuf,v494:mutbuf,v498:u64,v502:u64,v503:u64,v504:bool)
  branch v504 b40(v492,v493,v494,v498) b41(v492,v493,v494,v498,v502,v503)
block b40(v508:readbuf,v509:mutbuf,v510:mutbuf,v514:u64)
  v532:u64 = const() {"value":19}
  v533:u64 = call(v508,v509,v510,v514,v532) {"function":"f21"}
  ret(v533)
block b41(v520:readbuf,v521:mutbuf,v522:mutbuf,v526:u64,v530:u64,v531:u64)
  v534:u64 = const() {"value":22}
  v535:u64 = int.sub.wrap(v531,v534)
  v536:u64 = call(v520,v521,v522,v526,v530,v535) {"function":"f18"}
  ret(v536)
end
fn f15(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v1,v4)
  branch v5 b2(v0,v1,v2,v3,v5) b1(v0,v1,v2,v3)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v16:u64 = const() {"value":32}
  v17:u64 = int.add.wrap(v7,v16)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u64 = buffer.load.u64.le(v6,v18)
  v20:u64 = const() {"value":3}
  v21:bool = compare.ne(v19,v20)
  jump b2(v6,v7,v8,v9,v21)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:bool)
  branch v15 b3(v11) b4(v11,v12,v13,v14)
block b3(v22:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b4(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v31:u64 = const() {"value":48}
  v32:u64 = int.add.wrap(v27,v31)
  v33:usize = int.cast(v32) {"mode":"wrap"}
  v34:u64 = buffer.load.u64.le(v26,v33)
  v35:u64 = const() {"value":0}
  v36:bool = compare.eq(v34,v35)
  v37:bool = compare.gt(v34,v28)
  v38:bool = bool.or(v36,v37)
  branch v38 b5(v26) b6(v26,v27,v29,v34)
block b5(v39:mutbuf)
  v49:u64 = const() {"value":0}
  ret(v49)
block b6(v44:mutbuf,v45:u64,v47:u64,v48:u64)
  v50:u64 = const() {"value":0}
  jump b7(v44,v45,v47,v48,v50)
block b7(v51:mutbuf,v52:u64,v54:u64,v55:u64,v56:u64)
  v57:bool = compare.lt(v56,v55)
  branch v57 b8(v51,v52,v54,v55,v56) b9(v51)
block b8(v58:mutbuf,v59:u64,v61:u64,v62:u64,v63:u64)
  v70:u64 = const() {"value":40}
  v71:u64 = int.add.wrap(v59,v70)
  v72:usize = int.cast(v71) {"mode":"wrap"}
  v73:u64 = buffer.load.u64.le(v58,v72)
  v74:u64 = int.add.wrap(v73,v63)
  v75:usize = int.cast(v74) {"mode":"wrap"}
  v76:u8 = buffer.load(v58,v75)
  v77:u64 = int.cast(v76) {"mode":"wrap"}
  v78:u64 = const() {"value":0}
  v79:bool = compare.eq(v77,v78)
  v80:u64 = const() {"value":1}
  v81:bool = compare.eq(v61,v80)
  v82:u64 = const() {"value":127}
  v83:bool = compare.gt(v77,v82)
  v84:bool = bool.and(v81,v83)
  v85:bool = bool.or(v79,v84)
  branch v85 b10(v58) b11(v58,v59,v61,v62,v63)
block b9(v64:mutbuf)
  v103:u64 = const() {"value":1}
  ret(v103)
block b10(v86:mutbuf)
  v100:u64 = const() {"value":0}
  ret(v100)
block b11(v93:mutbuf,v94:u64,v96:u64,v97:u64,v98:u64)
  v101:u64 = const() {"value":1}
  v102:u64 = int.add.wrap(v98,v101)
  jump b7(v93,v94,v96,v97,v102)
end
fn f16(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = call(v0,v1,v3) {"function":"f12"}
  v5:u64 = const() {"value":24}
  v6:bool = compare.eq(v2,v5)
  branch v6 b1(v0,v1,v4) b2(v0,v1,v2,v4)
block b1(v7:mutbuf,v8:u64,v10:u64)
  v15:u64 = const() {"value":8}
  v16:u64 = call(v7,v8,v15) {"function":"f12"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.ne(v10,v17)
  branch v18 b4(v7,v16,v18) b3(v7,v16)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64)
  v47:u64 = const() {"value":9}
  v48:u64 = call(v11,v12,v47) {"function":"f12"}
  v49:u64 = const() {"value":65536}
  v50:u64 = const() {"value":0}
  v51:u64 = call(v11,v48,v49,v50) {"function":"f15"}
  v52:u64 = const() {"value":1}
  v53:bool = compare.ne(v51,v52)
  branch v53 b7(v11) b8(v11,v12,v13,v14)
block b3(v19:mutbuf,v23:u64)
  v31:u64 = const() {"value":37}
  v32:u64 = const() {"value":1}
  v33:u64 = call(v19,v23,v31,v32) {"function":"f15"}
  v34:bool = compare.ne(v33,v32)
  jump b4(v19,v23,v34)
block b4(v25:mutbuf,v29:u64,v30:bool)
  branch v30 b5(v25) b6(v25,v29)
block b5(v35:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b6(v40:mutbuf,v44:u64)
  v46:u64 = call(v40,v44) {"function":"f17"}
  ret(v46)
block b7(v54:mutbuf)
  v62:u64 = const() {"value":0}
  ret(v62)
block b8(v58:mutbuf,v59:u64,v60:u64,v61:u64)
  v63:u64 = const() {"value":25}
  v64:bool = compare.eq(v60,v63)
  branch v64 b9(v58,v61) b10(v58,v59,v60,v61)
block b9(v65:mutbuf,v68:u64)
  v73:u64 = const() {"value":1}
  v74:bool = compare.eq(v68,v73)
  v75:u64 = const() {"value":0}
  v76:u64 = select(v74,v73,v75)
  ret(v76)
block b10(v69:mutbuf,v70:u64,v71:u64,v72:u64)
  v77:u64 = const() {"value":10}
  v78:u64 = call(v69,v70,v77) {"function":"f12"}
  v79:u64 = call(v69,v78) {"function":"f13"}
  v80:u64 = const() {"value":3}
  v81:bool = compare.ne(v72,v80)
  v82:u64 = const() {"value":28}
  v83:bool = compare.lt(v79,v82)
  v84:bool = bool.or(v81,v83)
  v85:u64 = const() {"value":33}
  v86:bool = compare.gt(v79,v85)
  v87:bool = bool.or(v84,v86)
  branch v87 b11(v69) b12(v69,v70,v71)
block b11(v88:mutbuf)
  v98:u64 = const() {"value":0}
  ret(v98)
block b12(v93:mutbuf,v94:u64,v95:u64)
  v99:u64 = const() {"value":26}
  v100:bool = compare.eq(v95,v99)
  branch v100 b13(v93,v94) b14(v93,v94)
block b13(v101:mutbuf,v102:u64)
  v111:u64 = const() {"value":11}
  v112:u64 = call(v101,v102,v111) {"function":"f12"}
  v113:u64 = call(v101,v112) {"function":"f13"}
  v114:u64 = const() {"value":34}
  v115:bool = compare.ge(v113,v114)
  v116:u64 = const() {"value":37}
  v117:bool = compare.le(v113,v116)
  v118:bool = bool.and(v115,v117)
  v119:u64 = const() {"value":1}
  v120:u64 = const() {"value":0}
  v121:u64 = select(v118,v119,v120)
  ret(v121)
block b14(v106:mutbuf,v107:u64)
  v122:u64 = const() {"value":12}
  v123:u64 = call(v106,v107,v122) {"function":"f12"}
  v124:u64 = const() {"value":4096}
  v125:u64 = const() {"value":1}
  v126:u64 = call(v106,v123,v124,v125) {"function":"f15"}
  ret(v126)
end
fn f17(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f13"}
  v3:u64 = const() {"value":38}
  v4:bool = compare.ge(v2,v3)
  v5:u64 = const() {"value":40}
  v6:bool = compare.le(v2,v5)
  v7:bool = bool.and(v4,v6)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v14:u64 = const() {"value":1}
  ret(v14)
block b2(v11:mutbuf,v12:u64)
  v15:u64 = const() {"value":40}
  v16:u64 = int.add.wrap(v12,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v11,v17)
  v19:u64 = const() {"value":48}
  v20:u64 = int.add.wrap(v12,v19)
  v21:usize = int.cast(v20) {"mode":"wrap"}
  v22:u64 = buffer.load.u64.le(v11,v21)
  v23:u64 = const() {"value":5}
  v24:u64 = call(v11,v18,v23) {"function":"f22"}
  v25:u64 = const() {"value":6}
  v26:bool = compare.lt(v22,v25)
  v27:u64 = const() {"value":41}
  v28:bool = compare.lt(v24,v27)
  v29:bool = bool.or(v26,v28)
  v30:u64 = const() {"value":43}
  v31:bool = compare.gt(v24,v30)
  v32:bool = bool.or(v29,v31)
  branch v32 b3(v11) b4(v11,v18,v22)
block b3(v33:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b4(v39:mutbuf,v42:u64,v43:u64)
  v46:u64 = const() {"value":5}
  jump b5(v39,v42,v43,v46)
block b5(v47:mutbuf,v50:u64,v51:u64,v53:u64)
  v54:bool = compare.lt(v53,v51)
  branch v54 b6(v47,v50,v51,v53) b7(v47)
block b6(v55:mutbuf,v58:u64,v59:u64,v61:u64)
  v69:u64 = int.add.wrap(v58,v61)
  v70:usize = int.cast(v69) {"mode":"wrap"}
  v71:u8 = buffer.load(v55,v70)
  v72:u64 = int.cast(v71) {"mode":"wrap"}
  v73:u64 = const() {"value":46}
  v74:bool = compare.ne(v72,v73)
  v75:u64 = const() {"value":95}
  v76:bool = compare.ne(v72,v75)
  v77:bool = bool.and(v74,v76)
  v78:u64 = const() {"value":97}
  v79:bool = compare.lt(v72,v78)
  v80:u64 = const() {"value":122}
  v81:bool = compare.gt(v72,v80)
  v82:bool = bool.or(v79,v81)
  v83:bool = bool.and(v77,v82)
  v84:u64 = const() {"value":48}
  v85:bool = compare.lt(v72,v84)
  v86:u64 = const() {"value":57}
  v87:bool = compare.gt(v72,v86)
  v88:bool = bool.or(v85,v87)
  v89:bool = bool.and(v83,v88)
  branch v89 b8(v55) b9(v55,v58,v59,v61)
block b7(v62:mutbuf)
  v109:u64 = const() {"value":1}
  ret(v109)
block b8(v90:mutbuf)
  v106:u64 = const() {"value":0}
  ret(v106)
block b9(v98:mutbuf,v101:u64,v102:u64,v104:u64)
  v107:u64 = const() {"value":1}
  v108:u64 = int.add.wrap(v104,v107)
  jump b5(v98,v101,v102,v108)
end
fn f18(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":8}
  v7:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v7,v5)
  v8:u64 = const() {"value":88}
  v9:u64 = call(v0,v1,v2,v3,v8) {"function":"f20"}
  v10:u64 = const() {"value":24}
  v11:u64 = int.sub.wrap(v9,v8)
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v12,v11)
  jump b1(v0,v1,v2,v4,v5,v9,v6)
block b1(v13:readbuf,v14:mutbuf,v15:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v21:u64 = const() {"value":12}
  v22:bool = compare.le(v20,v21)
  branch v22 b2(v13,v14,v15,v17,v18,v19,v20) b3(v13,v14,v15,v17,v18,v19)
block b2(v23:readbuf,v24:mutbuf,v25:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64)
  v39:u64 = call(v25,v27,v30) {"function":"f12"}
  v40:u64 = const() {"value":0}
  v41:bool = compare.ne(v39,v40)
  branch v41 b4(v23,v24,v25,v27,v28,v29,v30,v39) b6(v23,v24,v25,v27,v28,v29,v30)
block b3(v31:readbuf,v32:mutbuf,v33:mutbuf,v35:u64,v36:u64,v37:u64)
  v82:u64 = const() {"value":16}
  v83:u64 = const() {"value":88}
  v84:u64 = int.sub.wrap(v37,v83)
  v85:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v32,v85,v84)
  v86:u64 = const() {"value":2}
  v87:bool = compare.eq(v36,v86)
  branch v87 b7(v31,v32,v33,v35,v37,v37) b8(v31,v32,v33,v35,v36,v37,v37)
block b4(v42:readbuf,v43:mutbuf,v44:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64)
  v60:u64 = const() {"value":32}
  v61:u64 = const() {"value":8}
  v62:u64 = int.sub.wrap(v49,v61)
  v63:u64 = int.mul.wrap(v62,v61)
  v64:u64 = int.add.wrap(v60,v63)
  v65:u64 = const() {"value":48}
  v66:u64 = int.add.wrap(v50,v65)
  v67:usize = int.cast(v66) {"mode":"wrap"}
  v68:u64 = buffer.load.u64.le(v44,v67)
  v69:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v43,v69,v68)
  v70:u64 = call(v43,v44,v48,v50) {"function":"f19"}
  jump b6(v42,v43,v44,v46,v47,v70,v49)
block b6(v71:readbuf,v72:mutbuf,v73:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64)
  v80:u64 = const() {"value":1}
  v81:u64 = int.add.wrap(v78,v80)
  jump b1(v71,v72,v73,v75,v76,v77,v81)
block b7(v88:readbuf,v89:mutbuf,v90:mutbuf,v92:u64,v94:u64,v96:u64)
  v106:u64 = const() {"value":8}
  v107:u64 = call(v90,v92,v106) {"function":"f12"}
  v108:u64 = call(v89,v90,v94,v107) {"function":"f19"}
  jump b12(v88,v89,v90,v108,v96)
block b8(v97:readbuf,v98:mutbuf,v99:mutbuf,v101:u64,v102:u64,v103:u64,v105:u64)
  v109:u64 = const() {"value":4}
  v110:bool = compare.eq(v102,v109)
  branch v110 b9(v97,v98,v99,v101,v103,v105) b11(v97,v98,v99,v101,v103,v105)
block b9(v111:readbuf,v112:mutbuf,v113:mutbuf,v115:u64,v117:u64,v119:u64)
  v129:u64 = const() {"value":11}
  v130:u64 = call(v113,v115,v129) {"function":"f12"}
  v131:u64 = call(v112,v113,v117,v130) {"function":"f19"}
  v132:u64 = const() {"value":32}
  v133:usize = int.cast(v131) {"mode":"wrap"}
  v134:u8 = int.cast(v132) {"mode":"wrap"}
  _ = buffer.store(v112,v133,v134)
  v135:u64 = const() {"value":1}
  v136:u64 = int.add.wrap(v131,v135)
  v137:u64 = const() {"value":10}
  v138:u64 = call(v113,v115,v137) {"function":"f12"}
  v139:u64 = call(v112,v113,v136,v138) {"function":"f19"}
  v140:usize = int.cast(v139) {"mode":"wrap"}
  v141:u8 = int.cast(v137) {"mode":"wrap"}
  _ = buffer.store(v112,v140,v141)
  v142:u64 = int.add.wrap(v139,v135)
  jump b11(v111,v112,v113,v115,v142,v119)
block b11(v143:readbuf,v144:mutbuf,v145:mutbuf,v147:u64,v149:u64,v151:u64)
  v152:u64 = const() {"value":9}
  v153:u64 = call(v145,v147,v152) {"function":"f12"}
  v154:u64 = call(v144,v145,v149,v153) {"function":"f19"}
  jump b12(v143,v144,v145,v154,v151)
block b12(v155:readbuf,v156:mutbuf,v157:mutbuf,v161:u64,v163:u64)
  v164:u64 = const() {"value":72}
  v165:usize = int.cast(v164) {"mode":"wrap"}
  _ = buffer.store.u64.le(v156,v165,v163)
  v166:u64 = const() {"value":80}
  v167:u64 = int.sub.wrap(v161,v163)
  v168:usize = int.cast(v166) {"mode":"wrap"}
  _ = buffer.store.u64.le(v156,v168,v167)
  ret(v161)
end
fn f19(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":48}
  v5:u64 = int.add.wrap(v3,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v1,v6)
  v8:u64 = const() {"value":40}
  v9:u64 = int.add.wrap(v3,v8)
  v10:usize = int.cast(v9) {"mode":"wrap"}
  v11:u64 = buffer.load.u64.le(v1,v10)
  v12:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v7,v11,v12)
block b1(v13:mutbuf,v14:mutbuf,v15:u64,v17:u64,v18:u64,v19:u64)
  v20:bool = compare.lt(v19,v17)
  branch v20 b2(v13,v14,v15,v17,v18,v19) b3(v13,v14,v15,v17)
block b2(v21:mutbuf,v22:mutbuf,v23:u64,v25:u64,v26:u64,v27:u64)
  v35:u64 = int.add.wrap(v23,v27)
  v36:u64 = int.add.wrap(v26,v27)
  v37:usize = int.cast(v36) {"mode":"wrap"}
  v38:u8 = buffer.load(v22,v37)
  v39:u64 = int.cast(v38) {"mode":"wrap"}
  v40:usize = int.cast(v35) {"mode":"wrap"}
  v41:u8 = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store(v21,v40,v41)
  v42:u64 = const() {"value":1}
  v43:u64 = int.add.wrap(v27,v42)
  jump b1(v21,v22,v23,v25,v26,v43)
block b3(v28:mutbuf,v29:mutbuf,v30:u64,v32:u64)
  v44:u64 = int.add.wrap(v30,v32)
  ret(v44)
end
fn f20(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v3,v5)
  branch v6 b1(v0,v1,v2,v4) b2(v0,v1,v2,v3,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v11:u64)
  v17:u64 = call(v8,v11) {"function":"f29"}
  ret(v17)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v18:u64 = const() {"value":56}
  v19:u64 = int.add.wrap(v15,v18)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  v21:u64 = buffer.load.u64.le(v14,v20)
  jump b3(v12,v13,v14,v15,v16,v21)
block b3(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:u64,v26:u64,v27:u64)
  v28:u64 = const() {"value":64}
  v29:u64 = int.add.wrap(v25,v28)
  v30:usize = int.cast(v29) {"mode":"wrap"}
  v31:u64 = buffer.load.u64.le(v24,v30)
  v32:bool = compare.lt(v27,v31)
  branch v32 b4(v22,v23,v24,v25,v26,v27) b5(v22,v23,v24,v26)
block b4(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v45:usize = int.cast(v38) {"mode":"wrap"}
  v46:u8 = buffer.load(v33,v45)
  v47:u64 = int.cast(v46) {"mode":"wrap"}
  v48:usize = int.cast(v37) {"mode":"wrap"}
  v49:u8 = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store(v34,v48,v49)
  v50:u64 = const() {"value":1}
  v51:u64 = int.add.wrap(v38,v50)
  v52:u64 = int.add.wrap(v37,v50)
  jump b3(v33,v34,v35,v36,v52,v51)
block b5(v39:readbuf,v40:mutbuf,v41:mutbuf,v43:u64)
  ret(v43)
end
fn f21(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":88}
  v6:u64 = const() {"value":32700}
  v7:bool = compare.eq(v4,v6)
  branch v7 b1(v0,v1,v2,v3,v4,v5) b2(v0,v1,v2,v3,v4,v5)
block b1(v8:readbuf,v9:mutbuf,v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v20:u64 = call(v9,v13) {"function":"f51"}
  jump b12(v8,v9,v10,v11,v12,v20)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64)
  v21:u64 = const() {"value":32600}
  v22:bool = compare.eq(v18,v21)
  branch v22 b3(v14,v15,v16,v17,v18,v19) b4(v14,v15,v16,v17,v18,v19)
block b3(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64)
  v35:u64 = call(v24,v28) {"function":"f53"}
  jump b12(v23,v24,v25,v26,v27,v35)
block b4(v29:readbuf,v30:mutbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v36:u64 = const() {"value":32601}
  v37:bool = compare.eq(v33,v36)
  branch v37 b5(v29,v30,v31,v32,v33,v34) b6(v29,v30,v31,v32,v33,v34)
block b5(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64)
  v50:u64 = call(v39,v43) {"function":"f55"}
  jump b12(v38,v39,v40,v41,v42,v50)
block b6(v44:readbuf,v45:mutbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64)
  v51:u64 = const() {"value":32602}
  v52:bool = compare.eq(v48,v51)
  branch v52 b7(v44,v45,v46,v47,v48,v49) b8(v44,v45,v46,v47,v48,v49)
block b7(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64,v57:u64,v58:u64)
  v65:u64 = call(v54,v58) {"function":"f57"}
  jump b12(v53,v54,v55,v56,v57,v65)
block b8(v59:readbuf,v60:mutbuf,v61:mutbuf,v62:u64,v63:u64,v64:u64)
  v66:u64 = call(v60,v64) {"function":"f31"}
  jump b12(v59,v60,v61,v62,v63,v66)
block b12(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64)
  v91:u64 = call(v85,v86,v87,v88,v90) {"function":"f20"}
  v92:u64 = const() {"value":32600}
  v93:bool = compare.ge(v89,v92)
  branch v93 b13(v85,v86,v87,v91) b14(v85,v86,v87,v89,v91)
block b13(v94:readbuf,v95:mutbuf,v96:mutbuf,v99:u64)
  v106:u64 = call(v95,v99) {"function":"f33"}
  jump b33(v94,v95,v96,v106)
block b14(v100:readbuf,v101:mutbuf,v102:mutbuf,v104:u64,v105:u64)
  v107:u64 = call(v101,v105) {"function":"f35"}
  v108:u64 = const() {"value":17}
  v109:bool = compare.eq(v104,v108)
  branch v109 b15(v100,v101,v102,v107) b16(v100,v101,v102,v104,v107)
block b15(v110:readbuf,v111:mutbuf,v112:mutbuf,v115:u64)
  v122:u64 = call(v111,v115) {"function":"f39"}
  jump b32(v110,v111,v112,v122)
block b16(v116:readbuf,v117:mutbuf,v118:mutbuf,v120:u64,v121:u64)
  v123:u64 = const() {"value":18}
  v124:bool = compare.eq(v120,v123)
  branch v124 b17(v116,v117,v118,v121) b18(v116,v117,v118,v120,v121)
block b17(v125:readbuf,v126:mutbuf,v127:mutbuf,v130:u64)
  v137:u64 = call(v126,v130) {"function":"f41"}
  jump b32(v125,v126,v127,v137)
block b18(v131:readbuf,v132:mutbuf,v133:mutbuf,v135:u64,v136:u64)
  v138:u64 = const() {"value":19}
  v139:bool = compare.eq(v135,v138)
  branch v139 b19(v131,v132,v133,v136) b20(v131,v132,v133,v135,v136)
block b19(v140:readbuf,v141:mutbuf,v142:mutbuf,v145:u64)
  v152:u64 = call(v141,v145) {"function":"f49"}
  jump b32(v140,v141,v142,v152)
block b20(v146:readbuf,v147:mutbuf,v148:mutbuf,v150:u64,v151:u64)
  v153:u64 = const() {"value":20}
  v154:bool = compare.eq(v150,v153)
  branch v154 b21(v146,v147,v148,v151) b22(v146,v147,v148,v150,v151)
block b21(v155:readbuf,v156:mutbuf,v157:mutbuf,v160:u64)
  v167:u64 = call(v156,v160) {"function":"f59"}
  jump b32(v155,v156,v157,v167)
block b22(v161:readbuf,v162:mutbuf,v163:mutbuf,v165:u64,v166:u64)
  v168:u64 = const() {"value":21}
  v169:bool = compare.eq(v165,v168)
  branch v169 b23(v161,v162,v163,v166) b24(v161,v162,v163,v165,v166)
block b23(v170:readbuf,v171:mutbuf,v172:mutbuf,v175:u64)
  v182:u64 = call(v171,v175) {"function":"f61"}
  jump b32(v170,v171,v172,v182)
block b24(v176:readbuf,v177:mutbuf,v178:mutbuf,v180:u64,v181:u64)
  v183:u64 = const() {"value":22}
  v184:bool = compare.eq(v180,v183)
  branch v184 b25(v176,v177,v178,v181) b26(v176,v177,v178,v181)
block b25(v185:readbuf,v186:mutbuf,v187:mutbuf,v190:u64)
  v197:u64 = call(v186,v190) {"function":"f63"}
  jump b32(v185,v186,v187,v197)
block b26(v191:readbuf,v192:mutbuf,v193:mutbuf,v196:u64)
  v198:u64 = call(v192,v196) {"function":"f65"}
  jump b32(v191,v192,v193,v198)
block b32(v229:readbuf,v230:mutbuf,v231:mutbuf,v234:u64)
  v235:u64 = call(v230,v234) {"function":"f37"}
  jump b33(v229,v230,v231,v235)
block b33(v236:readbuf,v237:mutbuf,v238:mutbuf,v241:u64)
  v242:u64 = const() {"value":16}
  v243:u64 = const() {"value":88}
  v244:u64 = int.sub.wrap(v241,v243)
  v245:usize = int.cast(v242) {"mode":"wrap"}
  _ = buffer.store.u64.le(v237,v245,v244)
  ret(v241)
end
fn f22(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1,v2) {"function":"f23"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0,v3) b2(v0,v1,v2)
block b1(v6:mutbuf,v9:u64)
  ret(v9)
block b2(v10:mutbuf,v11:u64,v12:u64)
  v14:u64 = call(v10,v11,v12) {"function":"f24"}
  v15:u64 = const() {"value":0}
  v16:bool = compare.ne(v14,v15)
  branch v16 b3(v10,v14) b4(v10,v11,v12)
block b3(v17:mutbuf,v20:u64)
  ret(v20)
block b4(v21:mutbuf,v22:u64,v23:u64)
  v25:u64 = call(v21,v22,v23) {"function":"f25"}
  v26:u64 = const() {"value":0}
  v27:bool = compare.ne(v25,v26)
  branch v27 b5(v21,v25) b6(v21,v22,v23)
block b5(v28:mutbuf,v31:u64)
  ret(v31)
block b6(v32:mutbuf,v33:u64,v34:u64)
  v36:u64 = call(v32,v33,v34) {"function":"f26"}
  v37:u64 = const() {"value":0}
  v38:bool = compare.ne(v36,v37)
  branch v38 b7(v32,v36) b8(v32,v33,v34)
block b7(v39:mutbuf,v42:u64)
  ret(v42)
block b8(v43:mutbuf,v44:u64,v45:u64)
  v47:u64 = call(v43,v44,v45) {"function":"f27"}
  v48:u64 = const() {"value":0}
  v49:bool = compare.ne(v47,v48)
  branch v49 b9(v43,v47) b10(v43,v44,v45)
block b9(v50:mutbuf,v53:u64)
  ret(v53)
block b10(v54:mutbuf,v55:u64,v56:u64)
  v58:u64 = call(v54,v55,v56) {"function":"f28"}
  v59:u64 = const() {"value":0}
  v60:bool = compare.ne(v58,v59)
  v61:u64 = select(v60,v58,v59)
  ret(v61)
end
fn f23(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":7}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v6,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v5,v15)
  v17:u64 = const() {"value":72057594037927935}
  v18:u64 = bit.and(v16,v17)
  v19:u64 = const() {"value":27989659475735402}
  v20:bool = compare.eq(v18,v19)
  jump b2(v5,v6,v7,v20)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9) b4(v9,v10,v11)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":1}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":6}
  v29:bool = compare.eq(v26,v28)
  branch v29 b5(v24,v25,v26) b6(v24,v25,v26,v29)
block b5(v30:mutbuf,v31:u64,v32:u64)
  v38:u64 = const() {"value":0}
  v39:u64 = int.add.wrap(v31,v38)
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v30,v40)
  v42:u64 = const() {"value":281474976710655}
  v43:u64 = bit.and(v41,v42)
  v44:u64 = const() {"value":110429656606061}
  v45:bool = compare.eq(v43,v44)
  jump b6(v30,v31,v32,v45)
block b6(v34:mutbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b7(v34) b8(v34,v35,v36)
block b7(v46:mutbuf)
  v52:u64 = const() {"value":2}
  ret(v52)
block b8(v49:mutbuf,v50:u64,v51:u64)
  v53:u64 = const() {"value":6}
  v54:bool = compare.eq(v51,v53)
  branch v54 b9(v49,v50,v51) b10(v49,v50,v51,v54)
block b9(v55:mutbuf,v56:u64,v57:u64)
  v63:u64 = const() {"value":0}
  v64:u64 = int.add.wrap(v56,v63)
  v65:usize = int.cast(v64) {"mode":"wrap"}
  v66:u64 = buffer.load.u64.le(v55,v65)
  v67:u64 = const() {"value":281474976710655}
  v68:u64 = bit.and(v66,v67)
  v69:u64 = const() {"value":126913623515504}
  v70:bool = compare.eq(v68,v69)
  jump b10(v55,v56,v57,v70)
block b10(v59:mutbuf,v60:u64,v61:u64,v62:bool)
  branch v62 b11(v59) b12(v59,v60,v61)
block b11(v71:mutbuf)
  v77:u64 = const() {"value":3}
  ret(v77)
block b12(v74:mutbuf,v75:u64,v76:u64)
  v78:u64 = const() {"value":2}
  v79:bool = compare.eq(v76,v78)
  branch v79 b13(v74,v75,v76) b14(v74,v75,v76,v79)
block b13(v80:mutbuf,v81:u64,v82:u64)
  v88:u64 = const() {"value":0}
  v89:u64 = int.add.wrap(v81,v88)
  v90:usize = int.cast(v89) {"mode":"wrap"}
  v91:u64 = buffer.load.u64.le(v80,v90)
  v92:u64 = const() {"value":65535}
  v93:u64 = bit.and(v91,v92)
  v94:u64 = const() {"value":25705}
  v95:bool = compare.eq(v93,v94)
  jump b14(v80,v81,v82,v95)
block b14(v84:mutbuf,v85:u64,v86:u64,v87:bool)
  branch v87 b15(v84) b16(v84,v85,v86)
block b15(v96:mutbuf)
  v102:u64 = const() {"value":4}
  ret(v102)
block b16(v99:mutbuf,v100:u64,v101:u64)
  v103:u64 = const() {"value":4}
  v104:bool = compare.eq(v101,v103)
  branch v104 b17(v99,v100,v101) b18(v99,v100,v101,v104)
block b17(v105:mutbuf,v106:u64,v107:u64)
  v113:u64 = const() {"value":0}
  v114:u64 = int.add.wrap(v106,v113)
  v115:usize = int.cast(v114) {"mode":"wrap"}
  v116:u64 = buffer.load.u64.le(v105,v115)
  v117:u64 = const() {"value":4294967295}
  v118:u64 = bit.and(v116,v117)
  v119:u64 = const() {"value":1701667182}
  v120:bool = compare.eq(v118,v119)
  jump b18(v105,v106,v107,v120)
block b18(v109:mutbuf,v110:u64,v111:u64,v112:bool)
  branch v112 b19(v109) b20(v109,v110,v111)
block b19(v121:mutbuf)
  v127:u64 = const() {"value":5}
  ret(v127)
block b20(v124:mutbuf,v125:u64,v126:u64)
  v128:u64 = const() {"value":9}
  v129:bool = compare.eq(v126,v128)
  branch v129 b21(v124,v125,v126) b22(v124,v125,v126,v129)
block b21(v130:mutbuf,v131:u64,v132:u64)
  v138:u64 = const() {"value":0}
  v139:u64 = int.add.wrap(v131,v138)
  v140:usize = int.cast(v139) {"mode":"wrap"}
  v141:u64 = buffer.load.u64.le(v130,v140)
  v142:u64 = const() {"value":18446744073709551615}
  v143:u64 = bit.and(v141,v142)
  v144:u64 = const() {"value":8389754676633367137}
  v145:bool = compare.eq(v143,v144)
  jump b22(v130,v131,v132,v145)
block b22(v134:mutbuf,v135:u64,v136:u64,v137:bool)
  branch v137 b23(v134,v135,v136) b24(v134,v135,v136,v137)
block b23(v146:mutbuf,v147:u64,v148:u64)
  v154:u64 = const() {"value":8}
  v155:u64 = int.add.wrap(v147,v154)
  v156:usize = int.cast(v155) {"mode":"wrap"}
  v157:u64 = buffer.load.u64.le(v146,v156)
  v158:u64 = const() {"value":255}
  v159:u64 = bit.and(v157,v158)
  v160:u64 = const() {"value":115}
  v161:bool = compare.eq(v159,v160)
  jump b24(v146,v147,v148,v161)
block b24(v150:mutbuf,v151:u64,v152:u64,v153:bool)
  branch v153 b25(v150) b26(v150,v151,v152)
block b25(v162:mutbuf)
  v168:u64 = const() {"value":6}
  ret(v168)
block b26(v165:mutbuf,v166:u64,v167:u64)
  v169:u64 = const() {"value":5}
  v170:bool = compare.eq(v167,v169)
  branch v170 b27(v165,v166,v167) b28(v165,v166,v167,v170)
block b27(v171:mutbuf,v172:u64,v173:u64)
  v179:u64 = const() {"value":0}
  v180:u64 = int.add.wrap(v172,v179)
  v181:usize = int.cast(v180) {"mode":"wrap"}
  v182:u64 = buffer.load.u64.le(v171,v181)
  v183:u64 = const() {"value":1099511627775}
  v184:u64 = bit.and(v182,v183)
  v185:u64 = const() {"value":418564631903}
  v186:bool = compare.eq(v184,v185)
  jump b28(v171,v172,v173,v186)
block b28(v175:mutbuf,v176:u64,v177:u64,v178:bool)
  branch v178 b29(v175) b30(v175,v176,v177)
block b29(v187:mutbuf)
  v193:u64 = const() {"value":7}
  ret(v193)
block b30(v190:mutbuf,v191:u64,v192:u64)
  v194:u64 = const() {"value":5}
  v195:bool = compare.eq(v192,v194)
  branch v195 b31(v190,v191) b32(v190,v195)
block b31(v196:mutbuf,v197:u64)
  v204:u64 = const() {"value":0}
  v205:u64 = int.add.wrap(v197,v204)
  v206:usize = int.cast(v205) {"mode":"wrap"}
  v207:u64 = buffer.load.u64.le(v196,v206)
  v208:u64 = const() {"value":1099511627775}
  v209:u64 = bit.and(v207,v208)
  v210:u64 = const() {"value":521610294641}
  v211:bool = compare.eq(v209,v210)
  jump b32(v196,v211)
block b32(v200:mutbuf,v203:bool)
  v212:u64 = const() {"value":8}
  v213:u64 = const() {"value":0}
  v214:u64 = select(v203,v212,v213)
  ret(v214)
end
fn f24(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":6}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v6,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v5,v15)
  v17:u64 = const() {"value":281474976710655}
  v18:u64 = bit.and(v16,v17)
  v19:u64 = const() {"value":111477796466547}
  v20:bool = compare.eq(v18,v19)
  jump b2(v5,v6,v7,v20)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9) b4(v9,v10,v11)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":9}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":6}
  v29:bool = compare.eq(v26,v28)
  branch v29 b5(v24,v25,v26) b6(v24,v25,v26,v29)
block b5(v30:mutbuf,v31:u64,v32:u64)
  v38:u64 = const() {"value":0}
  v39:u64 = int.add.wrap(v31,v38)
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v30,v40)
  v42:u64 = const() {"value":281474976710655}
  v43:u64 = bit.and(v41,v42)
  v44:u64 = const() {"value":127978876068212}
  v45:bool = compare.eq(v43,v44)
  jump b6(v30,v31,v32,v45)
block b6(v34:mutbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b7(v34) b8(v34,v35,v36)
block b7(v46:mutbuf)
  v52:u64 = const() {"value":10}
  ret(v52)
block b8(v49:mutbuf,v50:u64,v51:u64)
  v53:u64 = const() {"value":7}
  v54:bool = compare.eq(v51,v53)
  branch v54 b9(v49,v50,v51) b10(v49,v50,v51,v54)
block b9(v55:mutbuf,v56:u64,v57:u64)
  v63:u64 = const() {"value":0}
  v64:u64 = int.add.wrap(v56,v63)
  v65:usize = int.cast(v64) {"mode":"wrap"}
  v66:u64 = buffer.load.u64.le(v55,v65)
  v67:u64 = const() {"value":72057594037927935}
  v68:u64 = bit.and(v66,v67)
  v69:u64 = const() {"value":28548172593721968}
  v70:bool = compare.eq(v68,v69)
  jump b10(v55,v56,v57,v70)
block b10(v59:mutbuf,v60:u64,v61:u64,v62:bool)
  branch v62 b11(v59) b12(v59,v60,v61)
block b11(v71:mutbuf)
  v77:u64 = const() {"value":11}
  ret(v77)
block b12(v74:mutbuf,v75:u64,v76:u64)
  v78:u64 = const() {"value":4}
  v79:bool = compare.eq(v76,v78)
  branch v79 b13(v74,v75,v76) b14(v74,v75,v76,v79)
block b13(v80:mutbuf,v81:u64,v82:u64)
  v88:u64 = const() {"value":0}
  v89:u64 = int.add.wrap(v81,v88)
  v90:usize = int.cast(v89) {"mode":"wrap"}
  v91:u64 = buffer.load.u64.le(v80,v90)
  v92:u64 = const() {"value":4294967295}
  v93:u64 = bit.and(v91,v92)
  v94:u64 = const() {"value":1851878512}
  v95:bool = compare.eq(v93,v94)
  jump b14(v80,v81,v82,v95)
block b14(v84:mutbuf,v85:u64,v86:u64,v87:bool)
  branch v87 b15(v84) b16(v84,v85,v86)
block b15(v96:mutbuf)
  v102:u64 = const() {"value":12}
  ret(v102)
block b16(v99:mutbuf,v100:u64,v101:u64)
  v103:u64 = const() {"value":15}
  v104:bool = compare.eq(v101,v103)
  branch v104 b17(v99,v100,v101) b18(v99,v100,v101,v104)
block b17(v105:mutbuf,v106:u64,v107:u64)
  v113:u64 = const() {"value":0}
  v114:u64 = int.add.wrap(v106,v113)
  v115:usize = int.cast(v114) {"mode":"wrap"}
  v116:u64 = buffer.load.u64.le(v105,v115)
  v117:u64 = const() {"value":18446744073709551615}
  v118:u64 = bit.and(v116,v117)
  v119:u64 = const() {"value":7813573208857080432}
  v120:bool = compare.eq(v118,v119)
  jump b18(v105,v106,v107,v120)
block b18(v109:mutbuf,v110:u64,v111:u64,v112:bool)
  branch v112 b19(v109,v110,v111) b20(v109,v110,v111,v112)
block b19(v121:mutbuf,v122:u64,v123:u64)
  v129:u64 = const() {"value":8}
  v130:u64 = int.add.wrap(v122,v129)
  v131:usize = int.cast(v130) {"mode":"wrap"}
  v132:u64 = buffer.load.u64.le(v121,v131)
  v133:u64 = const() {"value":72057594037927935}
  v134:u64 = bit.and(v132,v133)
  v135:u64 = const() {"value":31084746137298262}
  v136:bool = compare.eq(v134,v135)
  jump b20(v121,v122,v123,v136)
block b20(v125:mutbuf,v126:u64,v127:u64,v128:bool)
  branch v128 b21(v125) b22(v125,v126,v127)
block b21(v137:mutbuf)
  v143:u64 = const() {"value":13}
  ret(v143)
block b22(v140:mutbuf,v141:u64,v142:u64)
  v144:u64 = const() {"value":3}
  v145:bool = compare.eq(v142,v144)
  branch v145 b23(v140,v141,v142) b24(v140,v141,v142,v145)
block b23(v146:mutbuf,v147:u64,v148:u64)
  v154:u64 = const() {"value":0}
  v155:u64 = int.add.wrap(v147,v154)
  v156:usize = int.cast(v155) {"mode":"wrap"}
  v157:u64 = buffer.load.u64.le(v146,v156)
  v158:u64 = const() {"value":16777215}
  v159:u64 = bit.and(v157,v158)
  v160:u64 = const() {"value":3157554}
  v161:bool = compare.eq(v159,v160)
  jump b24(v146,v147,v148,v161)
block b24(v150:mutbuf,v151:u64,v152:u64,v153:bool)
  branch v153 b25(v150) b26(v150,v151,v152)
block b25(v162:mutbuf)
  v168:u64 = const() {"value":14}
  ret(v168)
block b26(v165:mutbuf,v166:u64,v167:u64)
  v169:u64 = const() {"value":10}
  v170:bool = compare.eq(v167,v169)
  branch v170 b27(v165,v166,v167) b28(v165,v166,v167,v170)
block b27(v171:mutbuf,v172:u64,v173:u64)
  v179:u64 = const() {"value":0}
  v180:u64 = int.add.wrap(v172,v179)
  v181:usize = int.cast(v180) {"mode":"wrap"}
  v182:u64 = buffer.load.u64.le(v171,v181)
  v183:u64 = const() {"value":18446744073709551615}
  v184:u64 = bit.and(v182,v183)
  v185:u64 = const() {"value":7596553777019711081}
  v186:bool = compare.eq(v184,v185)
  jump b28(v171,v172,v173,v186)
block b28(v175:mutbuf,v176:u64,v177:u64,v178:bool)
  branch v178 b29(v175,v176,v177) b30(v175,v176,v177,v178)
block b29(v187:mutbuf,v188:u64,v189:u64)
  v195:u64 = const() {"value":8}
  v196:u64 = int.add.wrap(v188,v195)
  v197:usize = int.cast(v196) {"mode":"wrap"}
  v198:u64 = buffer.load.u64.le(v187,v197)
  v199:u64 = const() {"value":65535}
  v200:u64 = bit.and(v198,v199)
  v201:u64 = const() {"value":25978}
  v202:bool = compare.eq(v200,v201)
  jump b30(v187,v188,v189,v202)
block b30(v191:mutbuf,v192:u64,v193:u64,v194:bool)
  branch v194 b31(v191) b32(v191,v192,v193)
block b31(v203:mutbuf)
  v209:u64 = const() {"value":15}
  ret(v209)
block b32(v206:mutbuf,v207:u64,v208:u64)
  v210:u64 = const() {"value":25}
  v211:bool = compare.eq(v208,v210)
  branch v211 b33(v206,v207) b34(v206,v207,v211)
block b33(v212:mutbuf,v213:u64)
  v220:u64 = const() {"value":0}
  v221:u64 = int.add.wrap(v213,v220)
  v222:usize = int.cast(v221) {"mode":"wrap"}
  v223:u64 = buffer.load.u64.le(v212,v222)
  v224:u64 = const() {"value":18446744073709551615}
  v225:u64 = bit.and(v223,v224)
  v226:u64 = const() {"value":7017568532950183790}
  v227:bool = compare.eq(v225,v226)
  jump b34(v212,v213,v227)
block b34(v216:mutbuf,v217:u64,v219:bool)
  branch v219 b35(v216,v217) b36(v216,v217,v219)
block b35(v228:mutbuf,v229:u64)
  v236:u64 = const() {"value":8}
  v237:u64 = int.add.wrap(v229,v236)
  v238:usize = int.cast(v237) {"mode":"wrap"}
  v239:u64 = buffer.load.u64.le(v228,v238)
  v240:u64 = const() {"value":18446744073709551615}
  v241:u64 = bit.and(v239,v240)
  v242:u64 = const() {"value":7955942389547231604}
  v243:bool = compare.eq(v241,v242)
  jump b36(v228,v229,v243)
block b36(v232:mutbuf,v233:u64,v235:bool)
  branch v235 b37(v232,v233) b38(v232,v233,v235)
block b37(v244:mutbuf,v245:u64)
  v252:u64 = const() {"value":16}
  v253:u64 = int.add.wrap(v245,v252)
  v254:usize = int.cast(v253) {"mode":"wrap"}
  v255:u64 = buffer.load.u64.le(v244,v254)
  v256:u64 = const() {"value":18446744073709551615}
  v257:u64 = bit.and(v255,v256)
  v258:u64 = const() {"value":7312272859201107049}
  v259:bool = compare.eq(v257,v258)
  jump b38(v244,v245,v259)
block b38(v248:mutbuf,v249:u64,v251:bool)
  branch v251 b39(v248,v249) b40(v248,v251)
block b39(v260:mutbuf,v261:u64)
  v268:u64 = const() {"value":24}
  v269:u64 = int.add.wrap(v261,v268)
  v270:usize = int.cast(v269) {"mode":"wrap"}
  v271:u64 = buffer.load.u64.le(v260,v270)
  v272:u64 = const() {"value":255}
  v273:u64 = bit.and(v271,v272)
  v274:u64 = const() {"value":100}
  v275:bool = compare.eq(v273,v274)
  jump b40(v260,v275)
block b40(v264:mutbuf,v267:bool)
  v276:u64 = const() {"value":16}
  v277:u64 = const() {"value":0}
  v278:u64 = select(v267,v276,v277)
  ret(v278)
end
fn f25(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v6,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v5,v15)
  v17:u64 = const() {"value":4294967295}
  v18:u64 = bit.and(v16,v17)
  v19:u64 = const() {"value":1735289200}
  v20:bool = compare.eq(v18,v19)
  jump b2(v5,v6,v7,v20)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9) b4(v9,v10,v11)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":17}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":10}
  v29:bool = compare.eq(v26,v28)
  branch v29 b5(v24,v25,v26) b6(v24,v25,v26,v29)
block b5(v30:mutbuf,v31:u64,v32:u64)
  v38:u64 = const() {"value":0}
  v39:u64 = int.add.wrap(v31,v38)
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v30,v40)
  v42:u64 = const() {"value":18446744073709551615}
  v43:u64 = bit.and(v41,v42)
  v44:u64 = const() {"value":7596498844254170996}
  v45:bool = compare.eq(v43,v44)
  jump b6(v30,v31,v32,v45)
block b6(v34:mutbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b7(v34,v35,v36) b8(v34,v35,v36,v37)
block b7(v46:mutbuf,v47:u64,v48:u64)
  v54:u64 = const() {"value":8}
  v55:u64 = int.add.wrap(v47,v54)
  v56:usize = int.cast(v55) {"mode":"wrap"}
  v57:u64 = buffer.load.u64.le(v46,v56)
  v58:u64 = const() {"value":65535}
  v59:u64 = bit.and(v57,v58)
  v60:u64 = const() {"value":29811}
  v61:bool = compare.eq(v59,v60)
  jump b8(v46,v47,v48,v61)
block b8(v50:mutbuf,v51:u64,v52:u64,v53:bool)
  branch v53 b9(v50) b10(v50,v51,v52)
block b9(v62:mutbuf)
  v68:u64 = const() {"value":18}
  ret(v68)
block b10(v65:mutbuf,v66:u64,v67:u64)
  v69:u64 = const() {"value":10}
  v70:bool = compare.eq(v67,v69)
  branch v70 b11(v65,v66,v67) b12(v65,v66,v67,v70)
block b11(v71:mutbuf,v72:u64,v73:u64)
  v79:u64 = const() {"value":0}
  v80:u64 = int.add.wrap(v72,v79)
  v81:usize = int.cast(v80) {"mode":"wrap"}
  v82:u64 = buffer.load.u64.le(v71,v81)
  v83:u64 = const() {"value":18446744073709551615}
  v84:u64 = bit.and(v82,v83)
  v85:u64 = const() {"value":7017504817160351604}
  v86:bool = compare.eq(v84,v85)
  jump b12(v71,v72,v73,v86)
block b12(v75:mutbuf,v76:u64,v77:u64,v78:bool)
  branch v78 b13(v75,v76,v77) b14(v75,v76,v77,v78)
block b13(v87:mutbuf,v88:u64,v89:u64)
  v95:u64 = const() {"value":8}
  v96:u64 = int.add.wrap(v88,v95)
  v97:usize = int.cast(v96) {"mode":"wrap"}
  v98:u64 = buffer.load.u64.le(v87,v97)
  v99:u64 = const() {"value":65535}
  v100:u64 = bit.and(v98,v99)
  v101:u64 = const() {"value":27756}
  v102:bool = compare.eq(v100,v101)
  jump b14(v87,v88,v89,v102)
block b14(v91:mutbuf,v92:u64,v93:u64,v94:bool)
  branch v94 b15(v91) b16(v91,v92,v93)
block b15(v103:mutbuf)
  v109:u64 = const() {"value":19}
  ret(v109)
block b16(v106:mutbuf,v107:u64,v108:u64)
  v110:u64 = const() {"value":10}
  v111:bool = compare.eq(v108,v110)
  branch v111 b17(v106,v107,v108) b18(v106,v107,v108,v111)
block b17(v112:mutbuf,v113:u64,v114:u64)
  v120:u64 = const() {"value":0}
  v121:u64 = int.add.wrap(v113,v120)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  v123:u64 = buffer.load.u64.le(v112,v122)
  v124:u64 = const() {"value":18446744073709551615}
  v125:u64 = bit.and(v123,v124)
  v126:u64 = const() {"value":3256438075784572978}
  v127:bool = compare.eq(v125,v126)
  jump b18(v112,v113,v114,v127)
block b18(v116:mutbuf,v117:u64,v118:u64,v119:bool)
  branch v119 b19(v116,v117,v118) b20(v116,v117,v118,v119)
block b19(v128:mutbuf,v129:u64,v130:u64)
  v136:u64 = const() {"value":8}
  v137:u64 = int.add.wrap(v129,v136)
  v138:usize = int.cast(v137) {"mode":"wrap"}
  v139:u64 = buffer.load.u64.le(v128,v138)
  v140:u64 = const() {"value":65535}
  v141:u64 = bit.and(v139,v140)
  v142:u64 = const() {"value":13616}
  v143:bool = compare.eq(v141,v142)
  jump b20(v128,v129,v130,v143)
block b20(v132:mutbuf,v133:u64,v134:u64,v135:bool)
  branch v135 b21(v132) b22(v132,v133,v134)
block b21(v144:mutbuf)
  v150:u64 = const() {"value":20}
  ret(v150)
block b22(v147:mutbuf,v148:u64,v149:u64)
  v151:u64 = const() {"value":10}
  v152:bool = compare.eq(v149,v151)
  branch v152 b23(v147,v148,v149) b24(v147,v148,v149,v152)
block b23(v153:mutbuf,v154:u64,v155:u64)
  v161:u64 = const() {"value":0}
  v162:u64 = int.add.wrap(v154,v161)
  v163:usize = int.cast(v162) {"mode":"wrap"}
  v164:u64 = buffer.load.u64.le(v153,v163)
  v165:u64 = const() {"value":18446744073709551615}
  v166:u64 = bit.and(v164,v165)
  v167:u64 = const() {"value":3256999926243143730}
  v168:bool = compare.eq(v166,v167)
  jump b24(v153,v154,v155,v168)
block b24(v157:mutbuf,v158:u64,v159:u64,v160:bool)
  branch v160 b25(v157,v158,v159) b26(v157,v158,v159,v160)
block b25(v169:mutbuf,v170:u64,v171:u64)
  v177:u64 = const() {"value":8}
  v178:u64 = int.add.wrap(v170,v177)
  v179:usize = int.cast(v178) {"mode":"wrap"}
  v180:u64 = buffer.load.u64.le(v169,v179)
  v181:u64 = const() {"value":65535}
  v182:u64 = bit.and(v180,v181)
  v183:u64 = const() {"value":13874}
  v184:bool = compare.eq(v182,v183)
  jump b26(v169,v170,v171,v184)
block b26(v173:mutbuf,v174:u64,v175:u64,v176:bool)
  branch v176 b27(v173) b28(v173,v174,v175)
block b27(v185:mutbuf)
  v191:u64 = const() {"value":21}
  ret(v191)
block b28(v188:mutbuf,v189:u64,v190:u64)
  v192:u64 = const() {"value":10}
  v193:bool = compare.eq(v190,v192)
  branch v193 b29(v188,v189,v190) b30(v188,v189,v190,v193)
block b29(v194:mutbuf,v195:u64,v196:u64)
  v202:u64 = const() {"value":0}
  v203:u64 = int.add.wrap(v195,v202)
  v204:usize = int.cast(v203) {"mode":"wrap"}
  v205:u64 = buffer.load.u64.le(v194,v204)
  v206:u64 = const() {"value":18446744073709551615}
  v207:u64 = bit.and(v205,v206)
  v208:u64 = const() {"value":3257844351173275698}
  v209:bool = compare.eq(v207,v208)
  jump b30(v194,v195,v196,v209)
block b30(v198:mutbuf,v199:u64,v200:u64,v201:bool)
  branch v201 b31(v198,v199,v200) b32(v198,v199,v200,v201)
block b31(v210:mutbuf,v211:u64,v212:u64)
  v218:u64 = const() {"value":8}
  v219:u64 = int.add.wrap(v211,v218)
  v220:usize = int.cast(v219) {"mode":"wrap"}
  v221:u64 = buffer.load.u64.le(v210,v220)
  v222:u64 = const() {"value":65535}
  v223:u64 = bit.and(v221,v222)
  v224:u64 = const() {"value":14385}
  v225:bool = compare.eq(v223,v224)
  jump b32(v210,v211,v212,v225)
block b32(v214:mutbuf,v215:u64,v216:u64,v217:bool)
  branch v217 b33(v214) b34(v214,v215,v216)
block b33(v226:mutbuf)
  v232:u64 = const() {"value":22}
  ret(v232)
block b34(v229:mutbuf,v230:u64,v231:u64)
  v233:u64 = const() {"value":10}
  v234:bool = compare.eq(v231,v233)
  branch v234 b35(v229,v230,v231) b36(v229,v230,v231,v234)
block b35(v235:mutbuf,v236:u64,v237:u64)
  v243:u64 = const() {"value":0}
  v244:u64 = int.add.wrap(v236,v243)
  v245:usize = int.cast(v244) {"mode":"wrap"}
  v246:u64 = buffer.load.u64.le(v235,v245)
  v247:u64 = const() {"value":18446744073709551615}
  v248:u64 = bit.and(v246,v247)
  v249:u64 = const() {"value":3256438075801350194}
  v250:bool = compare.eq(v248,v249)
  jump b36(v235,v236,v237,v250)
block b36(v239:mutbuf,v240:u64,v241:u64,v242:bool)
  branch v242 b37(v239,v240,v241) b38(v239,v240,v241,v242)
block b37(v251:mutbuf,v252:u64,v253:u64)
  v259:u64 = const() {"value":8}
  v260:u64 = int.add.wrap(v252,v259)
  v261:usize = int.cast(v260) {"mode":"wrap"}
  v262:u64 = buffer.load.u64.le(v251,v261)
  v263:u64 = const() {"value":65535}
  v264:u64 = bit.and(v262,v263)
  v265:u64 = const() {"value":13618}
  v266:bool = compare.eq(v264,v265)
  jump b38(v251,v252,v253,v266)
block b38(v255:mutbuf,v256:u64,v257:u64,v258:bool)
  branch v258 b39(v255) b40(v255,v256,v257)
block b39(v267:mutbuf)
  v273:u64 = const() {"value":23}
  ret(v273)
block b40(v270:mutbuf,v271:u64,v272:u64)
  v274:u64 = const() {"value":10}
  v275:bool = compare.eq(v272,v274)
  branch v275 b41(v270,v271) b42(v270,v271,v275)
block b41(v276:mutbuf,v277:u64)
  v284:u64 = const() {"value":0}
  v285:u64 = int.add.wrap(v277,v284)
  v286:usize = int.cast(v285) {"mode":"wrap"}
  v287:u64 = buffer.load.u64.le(v276,v286)
  v288:u64 = const() {"value":18446744073709551615}
  v289:u64 = bit.and(v287,v288)
  v290:u64 = const() {"value":7741528795720542568}
  v291:bool = compare.eq(v289,v290)
  jump b42(v276,v277,v291)
block b42(v280:mutbuf,v281:u64,v283:bool)
  branch v283 b43(v280,v281) b44(v280,v283)
block b43(v292:mutbuf,v293:u64)
  v300:u64 = const() {"value":8}
  v301:u64 = int.add.wrap(v293,v300)
  v302:usize = int.cast(v301) {"mode":"wrap"}
  v303:u64 = buffer.load.u64.le(v292,v302)
  v304:u64 = const() {"value":65535}
  v305:u64 = bit.and(v303,v304)
  v306:u64 = const() {"value":28789}
  v307:bool = compare.eq(v305,v306)
  jump b44(v292,v307)
block b44(v296:mutbuf,v299:bool)
  v308:u64 = const() {"value":24}
  v309:u64 = const() {"value":0}
  v310:u64 = select(v299,v308,v309)
  ret(v310)
end
fn f26(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":8}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v6,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v5,v15)
  v17:u64 = const() {"value":18446744073709551615}
  v18:u64 = bit.and(v16,v17)
  v19:u64 = const() {"value":7310027617768401256}
  v20:bool = compare.eq(v18,v19)
  jump b2(v5,v6,v7,v20)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9) b4(v9,v10,v11)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":25}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":8}
  v29:bool = compare.eq(v26,v28)
  branch v29 b5(v24,v25,v26) b6(v24,v25,v26,v29)
block b5(v30:mutbuf,v31:u64,v32:u64)
  v38:u64 = const() {"value":0}
  v39:u64 = int.add.wrap(v31,v38)
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v30,v40)
  v42:u64 = const() {"value":18446744073709551615}
  v43:u64 = bit.and(v41,v42)
  v44:u64 = const() {"value":8388356063113603432}
  v45:bool = compare.eq(v43,v44)
  jump b6(v30,v31,v32,v45)
block b6(v34:mutbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b7(v34) b8(v34,v35,v36)
block b7(v46:mutbuf)
  v52:u64 = const() {"value":26}
  ret(v52)
block b8(v49:mutbuf,v50:u64,v51:u64)
  v53:u64 = const() {"value":8}
  v54:bool = compare.eq(v51,v53)
  branch v54 b9(v49,v50,v51) b10(v49,v50,v51,v54)
block b9(v55:mutbuf,v56:u64,v57:u64)
  v63:u64 = const() {"value":0}
  v64:u64 = int.add.wrap(v56,v63)
  v65:usize = int.cast(v64) {"mode":"wrap"}
  v66:u64 = buffer.load.u64.le(v55,v65)
  v67:u64 = const() {"value":18446744073709551615}
  v68:u64 = bit.and(v66,v67)
  v69:u64 = const() {"value":8244227728142854504}
  v70:bool = compare.eq(v68,v69)
  jump b10(v55,v56,v57,v70)
block b10(v59:mutbuf,v60:u64,v61:u64,v62:bool)
  branch v62 b11(v59) b12(v59,v60,v61)
block b11(v71:mutbuf)
  v77:u64 = const() {"value":27}
  ret(v77)
block b12(v74:mutbuf,v75:u64,v76:u64)
  v78:u64 = const() {"value":24}
  v79:bool = compare.eq(v76,v78)
  branch v79 b13(v74,v75,v76) b14(v74,v75,v76,v79)
block b13(v80:mutbuf,v81:u64,v82:u64)
  v88:u64 = const() {"value":0}
  v89:u64 = int.add.wrap(v81,v88)
  v90:usize = int.cast(v89) {"mode":"wrap"}
  v91:u64 = buffer.load.u64.le(v80,v90)
  v92:u64 = const() {"value":18446744073709551615}
  v93:u64 = bit.and(v91,v92)
  v94:u64 = const() {"value":8443462284519815288}
  v95:bool = compare.eq(v93,v94)
  jump b14(v80,v81,v82,v95)
block b14(v84:mutbuf,v85:u64,v86:u64,v87:bool)
  branch v87 b15(v84,v85,v86) b16(v84,v85,v86,v87)
block b15(v96:mutbuf,v97:u64,v98:u64)
  v104:u64 = const() {"value":8}
  v105:u64 = int.add.wrap(v97,v104)
  v106:usize = int.cast(v105) {"mode":"wrap"}
  v107:u64 = buffer.load.u64.le(v96,v106)
  v108:u64 = const() {"value":18446744073709551615}
  v109:u64 = bit.and(v107,v108)
  v110:u64 = const() {"value":7795007989297867630}
  v111:bool = compare.eq(v109,v110)
  jump b16(v96,v97,v98,v111)
block b16(v100:mutbuf,v101:u64,v102:u64,v103:bool)
  branch v103 b17(v100,v101,v102) b18(v100,v101,v102,v103)
block b17(v112:mutbuf,v113:u64,v114:u64)
  v120:u64 = const() {"value":16}
  v121:u64 = int.add.wrap(v113,v120)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  v123:u64 = buffer.load.u64.le(v112,v122)
  v124:u64 = const() {"value":18446744073709551615}
  v125:u64 = bit.and(v123,v124)
  v126:u64 = const() {"value":8461814194867891817}
  v127:bool = compare.eq(v125,v126)
  jump b18(v112,v113,v114,v127)
block b18(v116:mutbuf,v117:u64,v118:u64,v119:bool)
  branch v119 b19(v116) b20(v116,v117,v118)
block b19(v128:mutbuf)
  v134:u64 = const() {"value":28}
  ret(v134)
block b20(v131:mutbuf,v132:u64,v133:u64)
  v135:u64 = const() {"value":25}
  v136:bool = compare.eq(v133,v135)
  branch v136 b21(v131,v132,v133) b22(v131,v132,v133,v136)
block b21(v137:mutbuf,v138:u64,v139:u64)
  v145:u64 = const() {"value":0}
  v146:u64 = int.add.wrap(v138,v145)
  v147:usize = int.cast(v146) {"mode":"wrap"}
  v148:u64 = buffer.load.u64.le(v137,v147)
  v149:u64 = const() {"value":18446744073709551615}
  v150:u64 = bit.and(v148,v149)
  v151:u64 = const() {"value":3257288252468650337}
  v152:bool = compare.eq(v150,v151)
  jump b22(v137,v138,v139,v152)
block b22(v141:mutbuf,v142:u64,v143:u64,v144:bool)
  branch v144 b23(v141,v142,v143) b24(v141,v142,v143,v144)
block b23(v153:mutbuf,v154:u64,v155:u64)
  v161:u64 = const() {"value":8}
  v162:u64 = int.add.wrap(v154,v161)
  v163:usize = int.cast(v162) {"mode":"wrap"}
  v164:u64 = buffer.load.u64.le(v153,v163)
  v165:u64 = const() {"value":18446744073709551615}
  v166:u64 = bit.and(v164,v165)
  v167:u64 = const() {"value":3273685299622538869}
  v168:bool = compare.eq(v166,v167)
  jump b24(v153,v154,v155,v168)
block b24(v157:mutbuf,v158:u64,v159:u64,v160:bool)
  branch v160 b25(v157,v158,v159) b26(v157,v158,v159,v160)
block b25(v169:mutbuf,v170:u64,v171:u64)
  v177:u64 = const() {"value":16}
  v178:u64 = int.add.wrap(v170,v177)
  v179:usize = int.cast(v178) {"mode":"wrap"}
  v180:u64 = buffer.load.u64.le(v169,v179)
  v181:u64 = const() {"value":18446744073709551615}
  v182:u64 = bit.and(v180,v181)
  v183:u64 = const() {"value":7955377262162766188}
  v184:bool = compare.eq(v182,v183)
  jump b26(v169,v170,v171,v184)
block b26(v173:mutbuf,v174:u64,v175:u64,v176:bool)
  branch v176 b27(v173,v174,v175) b28(v173,v174,v175,v176)
block b27(v185:mutbuf,v186:u64,v187:u64)
  v193:u64 = const() {"value":24}
  v194:u64 = int.add.wrap(v186,v193)
  v195:usize = int.cast(v194) {"mode":"wrap"}
  v196:u64 = buffer.load.u64.le(v185,v195)
  v197:u64 = const() {"value":255}
  v198:u64 = bit.and(v196,v197)
  v199:u64 = const() {"value":117}
  v200:bool = compare.eq(v198,v199)
  jump b28(v185,v186,v187,v200)
block b28(v189:mutbuf,v190:u64,v191:u64,v192:bool)
  branch v192 b29(v189) b30(v189,v190,v191)
block b29(v201:mutbuf)
  v207:u64 = const() {"value":29}
  ret(v207)
block b30(v204:mutbuf,v205:u64,v206:u64)
  v208:u64 = const() {"value":21}
  v209:bool = compare.eq(v206,v208)
  branch v209 b31(v204,v205,v206) b32(v204,v205,v206,v209)
block b31(v210:mutbuf,v211:u64,v212:u64)
  v218:u64 = const() {"value":0}
  v219:u64 = int.add.wrap(v211,v218)
  v220:usize = int.cast(v219) {"mode":"wrap"}
  v221:u64 = buffer.load.u64.le(v210,v220)
  v222:u64 = const() {"value":18446744073709551615}
  v223:u64 = bit.and(v221,v222)
  v224:u64 = const() {"value":3257288252468650337}
  v225:bool = compare.eq(v223,v224)
  jump b32(v210,v211,v212,v225)
block b32(v214:mutbuf,v215:u64,v216:u64,v217:bool)
  branch v217 b33(v214,v215,v216) b34(v214,v215,v216,v217)
block b33(v226:mutbuf,v227:u64,v228:u64)
  v234:u64 = const() {"value":8}
  v235:u64 = int.add.wrap(v227,v234)
  v236:usize = int.cast(v235) {"mode":"wrap"}
  v237:u64 = buffer.load.u64.le(v226,v236)
  v238:u64 = const() {"value":18446744073709551615}
  v239:u64 = bit.and(v237,v238)
  v240:u64 = const() {"value":7953688412302502252}
  v241:bool = compare.eq(v239,v240)
  jump b34(v226,v227,v228,v241)
block b34(v230:mutbuf,v231:u64,v232:u64,v233:bool)
  branch v233 b35(v230,v231,v232) b36(v230,v231,v232,v233)
block b35(v242:mutbuf,v243:u64,v244:u64)
  v250:u64 = const() {"value":16}
  v251:u64 = int.add.wrap(v243,v250)
  v252:usize = int.cast(v251) {"mode":"wrap"}
  v253:u64 = buffer.load.u64.le(v242,v252)
  v254:u64 = const() {"value":1099511627775}
  v255:u64 = bit.and(v253,v254)
  v256:u64 = const() {"value":431265641060}
  v257:bool = compare.eq(v255,v256)
  jump b36(v242,v243,v244,v257)
block b36(v246:mutbuf,v247:u64,v248:u64,v249:bool)
  branch v249 b37(v246) b38(v246,v247,v248)
block b37(v258:mutbuf)
  v264:u64 = const() {"value":30}
  ret(v264)
block b38(v261:mutbuf,v262:u64,v263:u64)
  v265:u64 = const() {"value":19}
  v266:bool = compare.eq(v263,v265)
  branch v266 b39(v261,v262,v263) b40(v261,v262,v263,v266)
block b39(v267:mutbuf,v268:u64,v269:u64)
  v275:u64 = const() {"value":0}
  v276:u64 = int.add.wrap(v268,v275)
  v277:usize = int.cast(v276) {"mode":"wrap"}
  v278:u64 = buffer.load.u64.le(v267,v277)
  v279:u64 = const() {"value":18446744073709551615}
  v280:u64 = bit.and(v278,v279)
  v281:u64 = const() {"value":8097803307263554145}
  v282:bool = compare.eq(v280,v281)
  jump b40(v267,v268,v269,v282)
block b40(v271:mutbuf,v272:u64,v273:u64,v274:bool)
  branch v274 b41(v271,v272,v273) b42(v271,v272,v273,v274)
block b41(v283:mutbuf,v284:u64,v285:u64)
  v291:u64 = const() {"value":8}
  v292:u64 = int.add.wrap(v284,v291)
  v293:usize = int.cast(v292) {"mode":"wrap"}
  v294:u64 = buffer.load.u64.le(v283,v293)
  v295:u64 = const() {"value":18446744073709551615}
  v296:u64 = bit.and(v294,v295)
  v297:u64 = const() {"value":8026366082445306992}
  v298:bool = compare.eq(v296,v297)
  jump b42(v283,v284,v285,v298)
block b42(v287:mutbuf,v288:u64,v289:u64,v290:bool)
  branch v290 b43(v287,v288,v289) b44(v287,v288,v289,v290)
block b43(v299:mutbuf,v300:u64,v301:u64)
  v307:u64 = const() {"value":16}
  v308:u64 = int.add.wrap(v300,v307)
  v309:usize = int.cast(v308) {"mode":"wrap"}
  v310:u64 = buffer.load.u64.le(v299,v309)
  v311:u64 = const() {"value":16777215}
  v312:u64 = bit.and(v310,v311)
  v313:u64 = const() {"value":3354995}
  v314:bool = compare.eq(v312,v313)
  jump b44(v299,v300,v301,v314)
block b44(v303:mutbuf,v304:u64,v305:u64,v306:bool)
  branch v306 b45(v303) b46(v303,v304,v305)
block b45(v315:mutbuf)
  v321:u64 = const() {"value":31}
  ret(v321)
block b46(v318:mutbuf,v319:u64,v320:u64)
  v322:u64 = const() {"value":19}
  v323:bool = compare.eq(v320,v322)
  branch v323 b47(v318,v319) b48(v318,v319,v323)
block b47(v324:mutbuf,v325:u64)
  v332:u64 = const() {"value":0}
  v333:u64 = int.add.wrap(v325,v332)
  v334:usize = int.cast(v333) {"mode":"wrap"}
  v335:u64 = buffer.load.u64.le(v324,v334)
  v336:u64 = const() {"value":18446744073709551615}
  v337:u64 = bit.and(v335,v336)
  v338:u64 = const() {"value":8097803307263554145}
  v339:bool = compare.eq(v337,v338)
  jump b48(v324,v325,v339)
block b48(v328:mutbuf,v329:u64,v331:bool)
  branch v331 b49(v328,v329) b50(v328,v329,v331)
block b49(v340:mutbuf,v341:u64)
  v348:u64 = const() {"value":8}
  v349:u64 = int.add.wrap(v341,v348)
  v350:usize = int.cast(v349) {"mode":"wrap"}
  v351:u64 = buffer.load.u64.le(v340,v350)
  v352:u64 = const() {"value":18446744073709551615}
  v353:u64 = bit.and(v351,v352)
  v354:u64 = const() {"value":3563314227704065136}
  v355:bool = compare.eq(v353,v354)
  jump b50(v340,v341,v355)
block b50(v344:mutbuf,v345:u64,v347:bool)
  branch v347 b51(v344,v345) b52(v344,v347)
block b51(v356:mutbuf,v357:u64)
  v364:u64 = const() {"value":16}
  v365:u64 = int.add.wrap(v357,v364)
  v366:usize = int.cast(v365) {"mode":"wrap"}
  v367:u64 = buffer.load.u64.le(v356,v366)
  v368:u64 = const() {"value":16777215}
  v369:u64 = bit.and(v367,v368)
  v370:u64 = const() {"value":3157558}
  v371:bool = compare.eq(v369,v370)
  jump b52(v356,v371)
block b52(v360:mutbuf,v363:bool)
  v372:u64 = const() {"value":32}
  v373:u64 = const() {"value":0}
  v374:u64 = select(v363,v372,v373)
  ret(v374)
end
fn f27(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":22}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v6,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v5,v15)
  v17:u64 = const() {"value":18446744073709551615}
  v18:u64 = bit.and(v16,v17)
  v19:u64 = const() {"value":8083174314330175608}
  v20:bool = compare.eq(v18,v19)
  jump b2(v5,v6,v7,v20)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9,v10,v11) b4(v9,v10,v11,v12)
block b3(v21:mutbuf,v22:u64,v23:u64)
  v29:u64 = const() {"value":8}
  v30:u64 = int.add.wrap(v22,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u64 = buffer.load.u64.le(v21,v31)
  v33:u64 = const() {"value":18446744073709551615}
  v34:u64 = bit.and(v32,v33)
  v35:u64 = const() {"value":8606207838306905443}
  v36:bool = compare.eq(v34,v35)
  jump b4(v21,v22,v23,v36)
block b4(v25:mutbuf,v26:u64,v27:u64,v28:bool)
  branch v28 b5(v25,v26,v27) b6(v25,v26,v27,v28)
block b5(v37:mutbuf,v38:u64,v39:u64)
  v45:u64 = const() {"value":16}
  v46:u64 = int.add.wrap(v38,v45)
  v47:usize = int.cast(v46) {"mode":"wrap"}
  v48:u64 = buffer.load.u64.le(v37,v47)
  v49:u64 = const() {"value":281474976710655}
  v50:u64 = bit.and(v48,v49)
  v51:u64 = const() {"value":109360393825651}
  v52:bool = compare.eq(v50,v51)
  jump b6(v37,v38,v39,v52)
block b6(v41:mutbuf,v42:u64,v43:u64,v44:bool)
  branch v44 b7(v41) b8(v41,v42,v43)
block b7(v53:mutbuf)
  v59:u64 = const() {"value":33}
  ret(v59)
block b8(v56:mutbuf,v57:u64,v58:u64)
  v60:u64 = const() {"value":4}
  v61:bool = compare.eq(v58,v60)
  branch v61 b9(v56,v57,v58) b10(v56,v57,v58,v61)
block b9(v62:mutbuf,v63:u64,v64:u64)
  v70:u64 = const() {"value":0}
  v71:u64 = int.add.wrap(v63,v70)
  v72:usize = int.cast(v71) {"mode":"wrap"}
  v73:u64 = buffer.load.u64.le(v62,v72)
  v74:u64 = const() {"value":4294967295}
  v75:u64 = bit.and(v73,v74)
  v76:u64 = const() {"value":2003790950}
  v77:bool = compare.eq(v75,v76)
  jump b10(v62,v63,v64,v77)
block b10(v66:mutbuf,v67:u64,v68:u64,v69:bool)
  branch v69 b11(v66) b12(v66,v67,v68)
block b11(v78:mutbuf)
  v84:u64 = const() {"value":34}
  ret(v84)
block b12(v81:mutbuf,v82:u64,v83:u64)
  v85:u64 = const() {"value":6}
  v86:bool = compare.eq(v83,v85)
  branch v86 b13(v81,v82,v83) b14(v81,v82,v83,v86)
block b13(v87:mutbuf,v88:u64,v89:u64)
  v95:u64 = const() {"value":0}
  v96:u64 = int.add.wrap(v88,v95)
  v97:usize = int.cast(v96) {"mode":"wrap"}
  v98:u64 = buffer.load.u64.le(v87,v97)
  v99:u64 = const() {"value":281474976710655}
  v100:u64 = bit.and(v98,v99)
  v101:u64 = const() {"value":125779835254114}
  v102:bool = compare.eq(v100,v101)
  jump b14(v87,v88,v89,v102)
block b14(v91:mutbuf,v92:u64,v93:u64,v94:bool)
  branch v94 b15(v91) b16(v91,v92,v93)
block b15(v103:mutbuf)
  v109:u64 = const() {"value":35}
  ret(v109)
block b16(v106:mutbuf,v107:u64,v108:u64)
  v110:u64 = const() {"value":7}
  v111:bool = compare.eq(v108,v110)
  branch v111 b17(v106,v107,v108) b18(v106,v107,v108,v111)
block b17(v112:mutbuf,v113:u64,v114:u64)
  v120:u64 = const() {"value":0}
  v121:u64 = int.add.wrap(v113,v120)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  v123:u64 = buffer.load.u64.le(v112,v122)
  v124:u64 = const() {"value":72057594037927935}
  v125:u64 = bit.and(v123,v124)
  v126:u64 = const() {"value":28548142445393261}
  v127:bool = compare.eq(v125,v126)
  jump b18(v112,v113,v114,v127)
block b18(v116:mutbuf,v117:u64,v118:u64,v119:bool)
  branch v119 b19(v116) b20(v116,v117,v118)
block b19(v128:mutbuf)
  v134:u64 = const() {"value":36}
  ret(v134)
block b20(v131:mutbuf,v132:u64,v133:u64)
  v135:u64 = const() {"value":8}
  v136:bool = compare.eq(v133,v135)
  branch v136 b21(v131,v132,v133) b22(v131,v132,v133,v136)
block b21(v137:mutbuf,v138:u64,v139:u64)
  v145:u64 = const() {"value":0}
  v146:u64 = int.add.wrap(v138,v145)
  v147:usize = int.cast(v146) {"mode":"wrap"}
  v148:u64 = buffer.load.u64.le(v137,v147)
  v149:u64 = const() {"value":18446744073709551615}
  v150:u64 = bit.and(v148,v149)
  v151:u64 = const() {"value":7738135660106379122}
  v152:bool = compare.eq(v150,v151)
  jump b22(v137,v138,v139,v152)
block b22(v141:mutbuf,v142:u64,v143:u64,v144:bool)
  branch v144 b23(v141) b24(v141,v142,v143)
block b23(v153:mutbuf)
  v159:u64 = const() {"value":37}
  ret(v159)
block b24(v156:mutbuf,v157:u64,v158:u64)
  v160:u64 = const() {"value":4}
  v161:bool = compare.eq(v158,v160)
  branch v161 b25(v156,v157,v158) b26(v156,v157,v158,v161)
block b25(v162:mutbuf,v163:u64,v164:u64)
  v170:u64 = const() {"value":0}
  v171:u64 = int.add.wrap(v163,v170)
  v172:usize = int.cast(v171) {"mode":"wrap"}
  v173:u64 = buffer.load.u64.le(v162,v172)
  v174:u64 = const() {"value":4294967295}
  v175:u64 = bit.and(v173,v174)
  v176:u64 = const() {"value":1886152040}
  v177:bool = compare.eq(v175,v176)
  jump b26(v162,v163,v164,v177)
block b26(v166:mutbuf,v167:u64,v168:u64,v169:bool)
  branch v169 b27(v166) b28(v166,v167,v168)
block b27(v178:mutbuf)
  v184:u64 = const() {"value":38}
  ret(v184)
block b28(v181:mutbuf,v182:u64,v183:u64)
  v185:u64 = const() {"value":7}
  v186:bool = compare.eq(v183,v185)
  branch v186 b29(v181,v182,v183) b30(v181,v182,v183,v186)
block b29(v187:mutbuf,v188:u64,v189:u64)
  v195:u64 = const() {"value":0}
  v196:u64 = int.add.wrap(v188,v195)
  v197:usize = int.cast(v196) {"mode":"wrap"}
  v198:u64 = buffer.load.u64.le(v187,v197)
  v199:u64 = const() {"value":72057594037927935}
  v200:u64 = bit.and(v198,v199)
  v201:u64 = const() {"value":32497601197793652}
  v202:bool = compare.eq(v200,v201)
  jump b30(v187,v188,v189,v202)
block b30(v191:mutbuf,v192:u64,v193:u64,v194:bool)
  branch v194 b31(v191) b32(v191,v192,v193)
block b31(v203:mutbuf)
  v209:u64 = const() {"value":39}
  ret(v209)
block b32(v206:mutbuf,v207:u64,v208:u64)
  v210:u64 = const() {"value":4}
  v211:bool = compare.eq(v208,v210)
  branch v211 b33(v206,v207) b34(v206,v211)
block b33(v212:mutbuf,v213:u64)
  v220:u64 = const() {"value":0}
  v221:u64 = int.add.wrap(v213,v220)
  v222:usize = int.cast(v221) {"mode":"wrap"}
  v223:u64 = buffer.load.u64.le(v212,v222)
  v224:u64 = const() {"value":4294967295}
  v225:u64 = bit.and(v223,v224)
  v226:u64 = const() {"value":1869440356}
  v227:bool = compare.eq(v225,v226)
  jump b34(v212,v227)
block b34(v216:mutbuf,v219:bool)
  v228:u64 = const() {"value":40}
  v229:u64 = const() {"value":0}
  v230:u64 = select(v219,v228,v229)
  ret(v230)
end
fn f28(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":5}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:mutbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v6,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v5,v15)
  v17:u64 = const() {"value":1099511627775}
  v18:u64 = bit.and(v16,v17)
  v19:u64 = const() {"value":139123911014}
  v20:bool = compare.eq(v18,v19)
  jump b2(v5,v6,v7,v20)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9) b4(v9,v10,v11)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":41}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":5}
  v29:bool = compare.eq(v26,v28)
  branch v29 b5(v24,v25,v26) b6(v24,v25,v26,v29)
block b5(v30:mutbuf,v31:u64,v32:u64)
  v38:u64 = const() {"value":0}
  v39:u64 = int.add.wrap(v31,v38)
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v30,v40)
  v42:u64 = const() {"value":1099511627775}
  v43:u64 = bit.and(v41,v42)
  v44:u64 = const() {"value":139357939054}
  v45:bool = compare.eq(v43,v44)
  jump b6(v30,v31,v32,v45)
block b6(v34:mutbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b7(v34) b8(v34,v35,v36)
block b7(v46:mutbuf)
  v52:u64 = const() {"value":42}
  ret(v52)
block b8(v49:mutbuf,v50:u64,v51:u64)
  v53:u64 = const() {"value":5}
  v54:bool = compare.eq(v51,v53)
  branch v54 b9(v49,v50) b10(v49,v54)
block b9(v55:mutbuf,v56:u64)
  v63:u64 = const() {"value":0}
  v64:u64 = int.add.wrap(v56,v63)
  v65:usize = int.cast(v64) {"mode":"wrap"}
  v66:u64 = buffer.load.u64.le(v55,v65)
  v67:u64 = const() {"value":1099511627775}
  v68:u64 = bit.and(v66,v67)
  v69:u64 = const() {"value":139106545779}
  v70:bool = compare.eq(v68,v69)
  jump b10(v55,v70)
block b10(v59:mutbuf,v62:bool)
  v71:u64 = const() {"value":43}
  v72:u64 = const() {"value":0}
  v73:u64 = select(v62,v71,v72)
  ret(v73)
end
fn f29(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f30"}
  ret(v2)
end
fn f30(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":1819047278}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":4}
  v7:u64 = int.add.wrap(v1,v6)
  ret(v7)
end
fn f31(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f32"}
  ret(v2)
end
fn f32(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":63919387910779}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":6}
  v7:u64 = int.add.wrap(v1,v6)
  ret(v7)
end
fn f33(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f34"}
  ret(v2)
end
fn f34(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":8102660104549704236}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":2463519789029139043}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":2685}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":18}
  v15:u64 = int.add.wrap(v1,v14)
  ret(v15)
end
fn f35(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f36"}
  ret(v2)
end
fn f36(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":8102660104549704236}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":2463519789029139043}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":8389209344368058924}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":14882}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":26}
  v19:u64 = int.add.wrap(v1,v18)
  ret(v19)
end
fn f37(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f38"}
  ret(v2)
end
fn f38(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2685}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":2}
  v7:u64 = int.add.wrap(v1,v6)
  ret(v7)
end
fn f39(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f40"}
  ret(v2)
end
fn f40(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":32123}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":2}
  v7:u64 = int.add.wrap(v1,v6)
  ret(v7)
end
fn f41(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f42"}
  v3:u64 = call(v0,v2) {"function":"f43"}
  v4:u64 = call(v0,v3) {"function":"f44"}
  v5:u64 = call(v0,v4) {"function":"f45"}
  v6:u64 = call(v0,v5) {"function":"f46"}
  v7:u64 = call(v0,v6) {"function":"f47"}
  v8:u64 = call(v0,v7) {"function":"f48"}
  ret(v8)
end
fn f42(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2482447045478326907}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":7166182912826235706}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":2481042943443495282}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7503107348673733178}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7882816812129217637}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7306934683317578863}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":7162254422165975924}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":7935391219587304992}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":4993719365631369573}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":7236837538582916896}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":3339499689854783520}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":8391737100187348002}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":4189017725888652115}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":7598814351182602875}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":8101819944404086383}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":4189037482806112869}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  v68:u64 = const() {"value":8080069495695892838}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":136}
  v71:u64 = int.add.wrap(v1,v70)
  v72:u64 = const() {"value":7307499905062301554}
  v73:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v73,v72)
  v74:u64 = const() {"value":144}
  v75:u64 = int.add.wrap(v1,v74)
  v76:u64 = const() {"value":7310873963016102515}
  v77:usize = int.cast(v75) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v76)
  v78:u64 = const() {"value":152}
  v79:u64 = int.add.wrap(v1,v78)
  v80:u64 = const() {"value":7020305306792130930}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":160}
  v83:u64 = int.add.wrap(v1,v82)
  v84:u64 = const() {"value":2479359582450044024}
  v85:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v85,v84)
  v86:u64 = const() {"value":168}
  v87:u64 = int.add.wrap(v1,v86)
  v88:u64 = const() {"value":7956010210264822586}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v89,v88)
  v90:u64 = const() {"value":176}
  v91:u64 = int.add.wrap(v1,v90)
  v92:u64 = const() {"value":4189025452568765772}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":184}
  v95:u64 = int.add.wrap(v1,v94)
  v96:u64 = const() {"value":2478510836879076401}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":192}
  v99:u64 = int.add.wrap(v1,v98)
  v100:u64 = const() {"value":7453010373645640250}
  v101:usize = int.cast(v99) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v101,v100)
  v102:u64 = const() {"value":200}
  v103:u64 = int.add.wrap(v1,v102)
  v104:u64 = const() {"value":8171062590034509090}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":208}
  v107:u64 = int.add.wrap(v1,v106)
  v108:u64 = const() {"value":6573604420694731125}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v109,v108)
  v110:u64 = const() {"value":216}
  v111:u64 = int.add.wrap(v1,v110)
  v112:u64 = const() {"value":6711059926970888482}
  v113:usize = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v113,v112)
  v114:u64 = const() {"value":224}
  v115:u64 = int.add.wrap(v1,v114)
  v116:u64 = const() {"value":4189022137156379180}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":232}
  v119:u64 = int.add.wrap(v1,v118)
  v120:u64 = const() {"value":2482718581815668514}
  v121:usize = int.cast(v119) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v121,v120)
  v122:u64 = const() {"value":240}
  v123:u64 = int.add.wrap(v1,v122)
  v124:u64 = const() {"value":2478507435164314749}
  v125:usize = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v125,v124)
  v126:u64 = const() {"value":248}
  v127:u64 = int.add.wrap(v1,v126)
  v128:u64 = const() {"value":8028897107679650362}
  v129:usize = int.cast(v127) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v129,v128)
  v130:u64 = const() {"value":256}
  v131:u64 = int.add.wrap(v1,v130)
  ret(v131)
end
fn f43(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":8875606552509508463}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":8100131176265901090}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":5774241591798491508}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":8462954332272423521}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":4704370589725717619}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":8295685996795754016}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":4836917012790932847}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":7165349192177771880}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":7958530655789605999}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":8020383370270174825}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":8246126537766171680}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":7575666048509570927}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":7307199605495918702}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":7233100389185380717}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":7809644653626812772}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":7598824251284484688}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  v68:u64 = const() {"value":8317129703536358245}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":136}
  v71:u64 = int.add.wrap(v1,v70)
  v72:u64 = const() {"value":7309464732520557669}
  v73:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v73,v72)
  v74:u64 = const() {"value":144}
  v75:u64 = int.add.wrap(v1,v74)
  v76:u64 = const() {"value":8879447494332347506}
  v77:usize = int.cast(v75) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v76)
  v78:u64 = const() {"value":152}
  v79:u64 = int.add.wrap(v1,v78)
  v80:u64 = const() {"value":2478496513184985890}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":160}
  v83:u64 = int.add.wrap(v1,v82)
  v84:u64 = const() {"value":7299341455898868538}
  v85:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v85,v84)
  v86:u64 = const() {"value":168}
  v87:u64 = int.add.wrap(v1,v86)
  v88:u64 = const() {"value":3834316052208314222}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v89,v88)
  v90:u64 = const() {"value":176}
  v91:u64 = int.add.wrap(v1,v90)
  v92:u64 = const() {"value":7956010210264757045}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":184}
  v95:u64 = int.add.wrap(v1,v94)
  v96:u64 = const() {"value":4189025452568765772}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":192}
  v99:u64 = int.add.wrap(v1,v98)
  v100:u64 = const() {"value":2478510836879076401}
  v101:usize = int.cast(v99) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v101,v100)
  v102:u64 = const() {"value":200}
  v103:u64 = int.add.wrap(v1,v102)
  v104:u64 = const() {"value":7453010373645640250}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":208}
  v107:u64 = int.add.wrap(v1,v106)
  v108:u64 = const() {"value":8171062590034509090}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v109,v108)
  v110:u64 = const() {"value":216}
  v111:u64 = int.add.wrap(v1,v110)
  v112:u64 = const() {"value":6573604420694731125}
  v113:usize = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v113,v112)
  v114:u64 = const() {"value":224}
  v115:u64 = int.add.wrap(v1,v114)
  v116:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v116,v80)
  v117:u64 = const() {"value":232}
  v118:u64 = int.add.wrap(v1,v117)
  v119:u64 = const() {"value":2478510836879076445}
  v120:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v120,v119)
  v121:u64 = const() {"value":240}
  v122:u64 = int.add.wrap(v1,v121)
  v123:u64 = const() {"value":8386658438686384698}
  v124:usize = int.cast(v122) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v124,v123)
  v125:u64 = const() {"value":248}
  v126:u64 = int.add.wrap(v1,v125)
  v127:u64 = const() {"value":7308604895939820834}
  v128:usize = int.cast(v126) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v128,v127)
  v129:u64 = const() {"value":256}
  v130:u64 = int.add.wrap(v1,v129)
  ret(v130)
end
fn f44(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":7160549037888911906}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":2484628535384568431}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":8390322045806929252}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":8304956820929015657}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":6998705337115960691}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7163375912621514862}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":7594880358905050217}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":8367798532893074796}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":5629550611665482337}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":7959393400130991717}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7309940765091962995}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":2462380679181923699}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":7521947562290474601}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":6999292260502302053}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":7020671367832495204}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":8390880589325160556}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  v68:u64 = const() {"value":7809635628709274985}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":136}
  v71:u64 = int.add.wrap(v1,v70)
  v72:u64 = const() {"value":8101820080598050163}
  v73:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v73,v72)
  v74:u64 = const() {"value":144}
  v75:u64 = int.add.wrap(v1,v74)
  v76:u64 = const() {"value":4189037482806112869}
  v77:usize = int.cast(v75) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v76)
  v78:u64 = const() {"value":152}
  v79:u64 = int.add.wrap(v1,v78)
  v80:u64 = const() {"value":7811887657498190459}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":160}
  v83:u64 = int.add.wrap(v1,v82)
  v84:u64 = const() {"value":8461811948646441573}
  v85:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v85,v84)
  v86:u64 = const() {"value":168}
  v87:u64 = int.add.wrap(v1,v86)
  v88:u64 = const() {"value":8028904533440209517}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v89,v88)
  v90:u64 = const() {"value":176}
  v91:u64 = int.add.wrap(v1,v90)
  v92:u64 = const() {"value":7378714103833698935}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":184}
  v95:u64 = int.add.wrap(v1,v94)
  v96:u64 = const() {"value":8391733474211557989}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":192}
  v99:u64 = int.add.wrap(v1,v98)
  v100:u64 = const() {"value":8224184395774059105}
  v101:usize = int.cast(v99) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v101,v100)
  v102:u64 = const() {"value":200}
  v103:u64 = int.add.wrap(v1,v102)
  v104:u64 = const() {"value":2480185289711840367}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":208}
  v107:u64 = int.add.wrap(v1,v106)
  v108:u64 = const() {"value":2478510836879076445}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v109,v108)
  v110:u64 = const() {"value":216}
  v111:u64 = int.add.wrap(v1,v110)
  v112:u64 = const() {"value":7453010373645640250}
  v113:usize = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v113,v112)
  v114:u64 = const() {"value":224}
  v115:u64 = int.add.wrap(v1,v114)
  v116:u64 = const() {"value":8247620832884194594}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":232}
  v119:u64 = int.add.wrap(v1,v118)
  v120:u64 = const() {"value":7020305306792125795}
  v121:usize = int.cast(v119) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v121,v120)
  v122:u64 = const() {"value":240}
  v123:u64 = int.add.wrap(v1,v122)
  v124:u64 = const() {"value":2479359582450044024}
  v125:usize = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v125,v124)
  v126:u64 = const() {"value":248}
  v127:u64 = int.add.wrap(v1,v126)
  v128:u64 = const() {"value":2462402689828730426}
  v129:usize = int.cast(v127) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v129,v128)
  v130:u64 = const() {"value":256}
  v131:u64 = int.add.wrap(v1,v130)
  ret(v131)
end
fn f45(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":8387794212353894765}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":8751657549087515240}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":8247343408463635824}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":8368299973567540841}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":8879447498627183201}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":6573604459617608994}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":3257288213055174690}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":3273685299622538869}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":7955377262162766188}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":7165897026912920181}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7956574616228738664}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":8461816663215339375}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":2462380984023592312}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":3257288252468650337}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":7953688412302502252}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":2462380910925804132}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  v68:u64 = const() {"value":8097803307263554145}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":136}
  v71:u64 = int.add.wrap(v1,v70)
  v72:u64 = const() {"value":8026366082445306992}
  v73:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v73,v72)
  v74:u64 = const() {"value":144}
  v75:u64 = int.add.wrap(v1,v74)
  v76:u64 = const() {"value":8241906366012404083}
  v77:usize = int.cast(v75) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v76)
  v78:u64 = const() {"value":152}
  v79:u64 = int.add.wrap(v1,v78)
  v80:u64 = const() {"value":7813868916160345709}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":160}
  v83:u64 = int.add.wrap(v1,v82)
  v84:u64 = const() {"value":3329903346347224421}
  v85:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v85,v84)
  v86:u64 = const() {"value":168}
  v87:u64 = int.add.wrap(v1,v86)
  v88:u64 = const() {"value":6860733170966078000}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v89,v88)
  v90:u64 = const() {"value":176}
  v91:u64 = int.add.wrap(v1,v90)
  v92:u64 = const() {"value":7599592801318024246}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":184}
  v95:u64 = int.add.wrap(v1,v94)
  v96:u64 = const() {"value":8317354060771452014}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":192}
  v99:u64 = int.add.wrap(v1,v98)
  v100:u64 = const() {"value":8751657549824156534}
  v101:usize = int.cast(v99) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v101,v100)
  v102:u64 = const() {"value":200}
  v103:u64 = int.add.wrap(v1,v102)
  v104:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v104,v12)
  v105:u64 = const() {"value":208}
  v106:u64 = int.add.wrap(v1,v105)
  v107:u64 = const() {"value":2462481072666406505}
  v108:usize = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v108,v107)
  v109:u64 = const() {"value":216}
  v110:u64 = int.add.wrap(v1,v109)
  v111:u64 = const() {"value":7234314173708068210}
  v112:usize = int.cast(v110) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v112,v111)
  v113:u64 = const() {"value":224}
  v114:u64 = int.add.wrap(v1,v113)
  v115:u64 = const() {"value":8247620832887257634}
  v116:usize = int.cast(v114) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v116,v115)
  v117:u64 = const() {"value":232}
  v118:u64 = int.add.wrap(v1,v117)
  v119:u64 = const() {"value":8241996483182880099}
  v120:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v120,v119)
  v121:u64 = const() {"value":240}
  v122:u64 = int.add.wrap(v1,v121)
  v123:u64 = const() {"value":8246128490667337063}
  v124:usize = int.cast(v122) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v124,v123)
  v125:u64 = const() {"value":248}
  v126:u64 = int.add.wrap(v1,v125)
  v127:u64 = const() {"value":3196749129508808303}
  v128:usize = int.cast(v126) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v128,v127)
  v129:u64 = const() {"value":256}
  v130:u64 = int.add.wrap(v1,v129)
  ret(v130)
end
fn f46(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2466321565012816930}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":9016897374201209455}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":4189022123868430892}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7596839606774491170}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7306002407924507252}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":8028075836918883187}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":7811903955553362542}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":8606216598814007396}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":7956009399709950496}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":8675375872919806053}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":5197281965973793904}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":2319688365736345929}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":8386094384959873379}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":7166760225966403173}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":7521891452502308212}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":8749489599638365029}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  v68:u64 = const() {"value":2338042715738873902}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":136}
  v71:u64 = int.add.wrap(v1,v70)
  v72:u64 = const() {"value":7810775767724619105}
  v73:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v73,v72)
  v74:u64 = const() {"value":144}
  v75:u64 = int.add.wrap(v1,v74)
  v76:u64 = const() {"value":8246126293003035493}
  v77:usize = int.cast(v75) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v76)
  v78:u64 = const() {"value":152}
  v79:u64 = int.add.wrap(v1,v78)
  v80:u64 = const() {"value":8462656364855260783}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":160}
  v83:u64 = int.add.wrap(v1,v82)
  v84:u64 = const() {"value":7305804402414155369}
  v85:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v85,v84)
  v86:u64 = const() {"value":168}
  v87:u64 = int.add.wrap(v1,v86)
  v88:u64 = const() {"value":7162263158134042400}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v89,v88)
  v90:u64 = const() {"value":176}
  v91:u64 = int.add.wrap(v1,v90)
  v92:u64 = const() {"value":8388346971003647093}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":184}
  v95:u64 = int.add.wrap(v1,v94)
  v96:u64 = const() {"value":7598824232762631528}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":192}
  v99:u64 = int.add.wrap(v1,v98)
  v100:u64 = const() {"value":2462380679181328742}
  v101:usize = int.cast(v99) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v101,v100)
  v102:u64 = const() {"value":200}
  v103:u64 = int.add.wrap(v1,v102)
  v104:u64 = const() {"value":7521947562290474601}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":208}
  v107:u64 = int.add.wrap(v1,v106)
  v108:u64 = const() {"value":6999292260502302053}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v109,v108)
  v110:u64 = const() {"value":216}
  v111:u64 = int.add.wrap(v1,v110)
  v112:u64 = const() {"value":7020671367832495204}
  v113:usize = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v113,v112)
  v114:u64 = const() {"value":224}
  v115:u64 = int.add.wrap(v1,v114)
  v116:u64 = const() {"value":8390880589325160556}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":232}
  v119:u64 = int.add.wrap(v1,v118)
  v120:u64 = const() {"value":7809635628709274985}
  v121:usize = int.cast(v119) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v121,v120)
  v122:u64 = const() {"value":240}
  v123:u64 = int.add.wrap(v1,v122)
  v124:u64 = const() {"value":8101820080598050163}
  v125:usize = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v125,v124)
  v126:u64 = const() {"value":248}
  v127:u64 = int.add.wrap(v1,v126)
  v128:u64 = const() {"value":4189037482806112869}
  v129:usize = int.cast(v127) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v129,v128)
  v130:u64 = const() {"value":256}
  v131:u64 = int.add.wrap(v1,v130)
  ret(v131)
end
fn f47(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":4189031968118153851}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":7954848396734177915}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":4120851083334022247}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7299330495142308918}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":3184390330983409518}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":2466321565012816930}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":9016883127862326387}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":7305808869231632940}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":5510261265445632546}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":3907473458722205285}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7596765719727125813}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":2479359582450044014}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":7309475734918803770}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":7956016061200087586}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":8241996483188826727}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":7287522636655256935}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  v68:u64 = const() {"value":8656581739003344238}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":136}
  v71:u64 = int.add.wrap(v1,v70)
  v72:u64 = const() {"value":7959317618720978488}
  v73:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v73,v72)
  v74:u64 = const() {"value":144}
  v75:u64 = int.add.wrap(v1,v74)
  v76:u64 = const() {"value":7596496623940628075}
  v77:usize = int.cast(v75) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v76)
  v78:u64 = const() {"value":152}
  v79:u64 = int.add.wrap(v1,v78)
  v80:u64 = const() {"value":2483012158988252526}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":160}
  v83:u64 = int.add.wrap(v1,v82)
  v84:u64 = const() {"value":3920492818537194028}
  v85:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v85,v84)
  v86:u64 = const() {"value":168}
  v87:u64 = int.add.wrap(v1,v86)
  v88:u64 = const() {"value":8606218820622036276}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v89,v88)
  v90:u64 = const() {"value":176}
  v91:u64 = int.add.wrap(v1,v90)
  v92:u64 = const() {"value":3276497845987585390}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":184}
  v95:u64 = int.add.wrap(v1,v94)
  v96:u64 = const() {"value":7016927267371970151}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":192}
  v99:u64 = int.add.wrap(v1,v98)
  v100:u64 = const() {"value":7596496373741544306}
  v101:usize = int.cast(v99) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v101,v100)
  v102:u64 = const() {"value":200}
  v103:u64 = int.add.wrap(v1,v102)
  v104:u64 = const() {"value":8242834581648602478}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":208}
  v107:u64 = int.add.wrap(v1,v106)
  v108:u64 = const() {"value":8241906366015629679}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v109,v108)
  v110:u64 = const() {"value":216}
  v111:u64 = int.add.wrap(v1,v110)
  v112:u64 = const() {"value":7813868916160345709}
  v113:usize = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v113,v112)
  v114:u64 = const() {"value":224}
  v115:u64 = int.add.wrap(v1,v114)
  v116:u64 = const() {"value":3563314202807184741}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":232}
  v119:u64 = int.add.wrap(v1,v118)
  v120:u64 = const() {"value":3921916612020281907}
  v121:usize = int.cast(v119) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v121,v120)
  v122:u64 = const() {"value":240}
  v123:u64 = int.add.wrap(v1,v122)
  v124:u64 = const() {"value":3271139934532087092}
  v125:usize = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v125,v124)
  v126:u64 = const() {"value":248}
  v127:u64 = int.add.wrap(v1,v126)
  v128:u64 = const() {"value":2463519806464421737}
  v129:usize = int.cast(v127) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v129,v128)
  v130:u64 = const() {"value":256}
  v131:u64 = int.add.wrap(v1,v130)
  ret(v131)
end
fn f48(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":3762299225194897964}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":7236837611814481965}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":7167042769757894511}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7309475734918815010}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7956016061200087586}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7309942719654994535}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":4189020990281971057}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":7305808869231632987}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":7306934683317709858}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":7953757645778461300}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v44,v16)
  v45:u64 = const() {"value":88}
  v46:u64 = int.add.wrap(v1,v45)
  v47:u64 = const() {"value":7162247753406495266}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":96}
  v50:u64 = int.add.wrap(v1,v49)
  v51:u64 = const() {"value":7881701915929420404}
  v52:usize = int.cast(v50) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v52,v51)
  v53:u64 = const() {"value":104}
  v54:u64 = int.add.wrap(v1,v53)
  v55:u64 = const() {"value":6872890402315838053}
  v56:usize = int.cast(v54) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v56,v55)
  v57:u64 = const() {"value":112}
  v58:u64 = int.add.wrap(v1,v57)
  v59:u64 = const() {"value":9033514014476951920}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":120}
  v62:u64 = int.add.wrap(v1,v61)
  ret(v62)
end
fn f49(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f50"}
  ret(v2)
end
fn f50(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":7954892334483841659}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":7310506008336015988}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":8171027405891335288}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7666659424386377077}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":4836917008529646437}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7307218077998081384}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":8030797935111455008}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":7022273094029111925}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":7308251670618924914}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":7953674096958793582}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7311146993654308964}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":2463032955781477408}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":4189022137156379180}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":6736578501247595554}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":8030606728169595436}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":9035757361825456754}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  ret(v67)
end
fn f51(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f52"}
  ret(v2)
end
fn f52(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2482168881970750075}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":2478497599504677690}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":3184097950174489914}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7306916068917079330}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7310874250089478690}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7162247766341612659}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":7575666439150134644}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":3809892}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":59}
  v35:u64 = int.add.wrap(v1,v34)
  ret(v35)
end
fn f53(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f54"}
  ret(v2)
end
fn f54(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2482168881970750075}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":2478497599504677690}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":3184097945879522618}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7306916068917079330}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7310874250089478690}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7162247766341612659}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":7575666439150134644}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":3809892}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":59}
  v35:u64 = int.add.wrap(v1,v34)
  ret(v35)
end
fn f55(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f56"}
  ret(v2)
end
fn f56(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2482168881970750075}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":2478497599504677690}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":3184379420856233274}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7306916068917079330}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7310874250089478690}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7162247766341612659}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":7575666439150134644}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":3809892}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":59}
  v35:u64 = int.add.wrap(v1,v34)
  ret(v35)
end
fn f57(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f58"}
  ret(v2)
end
fn f58(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2482168881970750075}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":2478497599504677690}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":3184660895832943930}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7306916068917079330}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7310874250089478690}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7162247766341612659}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":7575666439150134644}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":3809892}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":59}
  v35:u64 = int.add.wrap(v1,v34)
  ret(v35)
end
fn f59(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f60"}
  ret(v2)
end
fn f60(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":7593739056998195835}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":4189037482806110572}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":2482447045478326907}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":8246128492194659130}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7302143071493256303}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":2466321603649696626}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":3256438075784572978}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":8243121283578082608}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":2481314543569102198}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":2478507435164334906}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7017784015753585210}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":7960520455317190514}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":7311068618034798964}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v56,v24)
  v57:u64 = const() {"value":112}
  v58:u64 = int.add.wrap(v1,v57)
  v59:u64 = const() {"value":2105352753}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":116}
  v62:u64 = int.add.wrap(v1,v61)
  ret(v62)
end
fn f61(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f62"}
  ret(v2)
end
fn f62(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":7593739056998195835}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":4189037482806110572}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":2482447045478326907}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":8246128492194659130}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7302143071493256303}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":2466321603649696626}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":3256999926243143730}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":8243121283578082866}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":2481314543569102198}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":2478507435164334906}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7017784015753585210}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":7960520455317190514}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":7311068618034798964}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v56,v24)
  v57:u64 = const() {"value":112}
  v58:u64 = int.add.wrap(v1,v57)
  v59:u64 = const() {"value":2105352753}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":116}
  v62:u64 = int.add.wrap(v1,v61)
  ret(v62)
end
fn f63(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f64"}
  ret(v2)
end
fn f64(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":7593739056998195835}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":4189037482806110572}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":2482447045478326907}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":8246128492194659130}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7302143071493256303}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":2466321603649696626}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":3257844351173275698}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":8243121283578083377}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":2481314543569102198}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":2478507435164334906}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7017784015753585210}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":7960520455317190514}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":7311068618034798964}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v56,v24)
  v57:u64 = const() {"value":112}
  v58:u64 = int.add.wrap(v1,v57)
  v59:u64 = const() {"value":2105352753}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":116}
  v62:u64 = int.add.wrap(v1,v61)
  ret(v62)
end
fn f65(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f66"}
  ret(v2)
end
fn f66(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":7593739056998195835}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":4189037482806110572}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":2482447045478326907}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":8246128492194659130}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":7302143071493256303}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":2466321603649696626}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":3256438075801350194}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":8243121283578082610}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":2481314543569102198}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":2478507435164334906}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":7017784015753585210}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":7960520455317190514}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":7311068618034798964}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v56,v24)
  v57:u64 = const() {"value":112}
  v58:u64 = int.add.wrap(v1,v57)
  v59:u64 = const() {"value":2105352753}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":116}
  v62:u64 = int.add.wrap(v1,v61)
  ret(v62)
end
