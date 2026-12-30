hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":1048576}
  v18:bool = compare.gt(v10,v17)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64)
  v29:usize = buffer.len(v20)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":4194304}
  v32:bool = compare.ne(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b6(v24,v25,v26,v27,v28) b5(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64)
  v43:usize = buffer.len(v35)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:u64 = const() {"value":4194304}
  v46:bool = compare.ne(v44,v45)
  jump b6(v33,v34,v35,v36,v46)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:bool)
  branch v42 b7(v38,v39,v40) b8(v38,v39,v40,v41)
block b7(v47:readbuf,v48:mutbuf,v49:mutbuf)
  v55:u64 = const() {"value":4294967295}
  v56:u32 = int.cast(v55) {"mode":"wrap"}
  ret(v56)
block b8(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64)
  v57:u64 = const() {"value":0}
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u64 = buffer.load.u64.le(v53,v58)
  v60:bool = compare.eq(v59,v57)
  branch v60 b9(v51,v52,v53,v54) b10(v51,v52,v53,v54,v59)
block b9(v61:readbuf,v62:mutbuf,v63:mutbuf,v64:u64)
  v71:u64 = call(v61,v62,v64) {"function":"f1"}
  v72:u32 = int.cast(v71) {"mode":"wrap"}
  ret(v72)
block b10(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64,v70:u64)
  v73:u64 = const() {"value":2}
  v74:bool = compare.lt(v70,v73)
  v75:u64 = const() {"value":4}
  v76:bool = compare.gt(v70,v75)
  v77:bool = bool.or(v74,v76)
  v78:u64 = const() {"value":400}
  v79:bool = compare.lt(v69,v78)
  v80:bool = bool.or(v77,v79)
  branch v80 b11(v66,v67,v68) b12(v66,v67,v68,v69,v70)
block b11(v81:readbuf,v82:mutbuf,v83:mutbuf)
  v91:u64 = const() {"value":4294967295}
  v92:u32 = int.cast(v91) {"mode":"wrap"}
  ret(v92)
block b12(v86:readbuf,v87:mutbuf,v88:mutbuf,v89:u64,v90:u64)
  v93:u64 = const() {"value":0}
  v94:usize = int.cast(v93) {"mode":"wrap"}
  v95:u64 = buffer.load.u64.le(v86,v94)
  v96:u64 = const() {"value":282584257676671}
  v97:bool = compare.ne(v95,v96)
  branch v97 b14(v86,v87,v88,v89,v90,v97) b13(v86,v87,v88,v89,v90)
block b13(v98:readbuf,v99:mutbuf,v100:mutbuf,v101:u64,v102:u64)
  v110:u64 = const() {"value":16}
  v111:usize = int.cast(v110) {"mode":"wrap"}
  v112:u64 = buffer.load.u64.le(v98,v111)
  v113:u64 = const() {"value":4306960385}
  v114:bool = compare.ne(v112,v113)
  jump b14(v98,v99,v100,v101,v102,v114)
block b14(v104:readbuf,v105:mutbuf,v106:mutbuf,v107:u64,v108:u64,v109:bool)
  branch v109 b15(v104,v105,v106) b16(v104,v105,v106,v107,v108)
block b15(v115:readbuf,v116:mutbuf,v117:mutbuf)
  v125:u64 = const() {"value":4294967295}
  v126:u32 = int.cast(v125) {"mode":"wrap"}
  ret(v126)
block b16(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:u64,v124:u64)
  v127:u64 = const() {"value":40}
  v128:usize = int.cast(v127) {"mode":"wrap"}
  v129:u64 = buffer.load.u64.le(v120,v128)
  v130:u64 = const() {"value":80}
  v131:bool = compare.lt(v129,v130)
  v132:u64 = const() {"value":320}
  v133:u64 = int.sub.wrap(v123,v132)
  v134:bool = compare.ne(v129,v133)
  v135:bool = bool.or(v131,v134)
  branch v135 b17(v120,v121,v122) b18(v120,v121,v122,v124,v129)
block b17(v136:readbuf,v137:mutbuf,v138:mutbuf)
  v148:u64 = const() {"value":4294967295}
  v149:u32 = int.cast(v148) {"mode":"wrap"}
  ret(v149)
block b18(v142:readbuf,v143:mutbuf,v144:mutbuf,v146:u64,v147:u64)
  v150:u64 = const() {"value":96}
  v151:u64 = int.add.wrap(v147,v150)
  v152:usize = int.cast(v151) {"mode":"wrap"}
  v153:u64 = buffer.load.u64.le(v142,v152)
  v154:u64 = const() {"value":152}
  v155:u64 = int.add.wrap(v147,v154)
  v156:usize = int.cast(v155) {"mode":"wrap"}
  v157:u64 = buffer.load.u64.le(v142,v156)
  v158:u64 = const() {"value":160}
  v159:u64 = int.add.wrap(v147,v158)
  v160:usize = int.cast(v159) {"mode":"wrap"}
  v161:u64 = buffer.load.u64.le(v142,v160)
  v162:u64 = const() {"value":216}
  v163:u64 = int.add.wrap(v147,v162)
  v164:usize = int.cast(v163) {"mode":"wrap"}
  v165:u64 = buffer.load.u64.le(v142,v164)
  v166:u64 = const() {"value":16}
  v167:bool = compare.lt(v153,v166)
  v168:u64 = const() {"value":64}
  v169:u64 = int.sub.wrap(v147,v168)
  v170:bool = compare.gt(v153,v169)
  v171:bool = bool.or(v167,v170)
  v172:u64 = const() {"value":3}
  v173:u64 = bit.and(v153,v172)
  v174:u64 = const() {"value":0}
  v175:bool = compare.ne(v173,v174)
  v176:bool = bool.or(v171,v175)
  branch v176 b19(v142,v143,v144) b20(v142,v143,v144,v146,v147,v153,v157,v161,v165)
block b19(v177:readbuf,v178:mutbuf,v179:mutbuf)
  v197:u64 = const() {"value":4294967295}
  v198:u32 = int.cast(v197) {"mode":"wrap"}
  ret(v198)
block b20(v187:readbuf,v188:mutbuf,v189:mutbuf,v191:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64)
  v199:u64 = const() {"value":88}
  v200:u64 = int.add.wrap(v192,v199)
  v201:usize = int.cast(v200) {"mode":"wrap"}
  v202:u64 = buffer.load.u64.le(v187,v201)
  v203:u64 = const() {"value":64}
  v204:bool = compare.ne(v202,v203)
  branch v204 b22(v187,v188,v189,v191,v192,v193,v194,v195,v196,v204) b21(v187,v188,v189,v191,v192,v193,v194,v195,v196)
block b21(v205:readbuf,v206:mutbuf,v207:mutbuf,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64)
  v227:u64 = const() {"value":64}
  v228:u64 = int.add.wrap(v227,v211)
  v229:bool = compare.lt(v212,v228)
  jump b22(v205,v206,v207,v209,v210,v211,v212,v213,v214,v229)
block b22(v216:readbuf,v217:mutbuf,v218:mutbuf,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:bool)
  branch v226 b24(v216,v217,v218,v220,v221,v222,v223,v224,v225,v226) b23(v216,v217,v218,v220,v221,v222,v223,v224,v225)
block b23(v230:readbuf,v231:mutbuf,v232:mutbuf,v234:u64,v235:u64,v236:u64,v237:u64,v238:u64,v239:u64)
  v252:bool = compare.gt(v237,v235)
  jump b24(v230,v231,v232,v234,v235,v236,v237,v238,v239,v252)
block b24(v241:readbuf,v242:mutbuf,v243:mutbuf,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64,v251:bool)
  branch v251 b25(v241,v242,v243) b26(v241,v242,v243,v245,v246,v247,v248,v249,v250)
block b25(v253:readbuf,v254:mutbuf,v255:mutbuf)
  v273:u64 = const() {"value":4294967295}
  v274:u32 = int.cast(v273) {"mode":"wrap"}
  ret(v274)
block b26(v263:readbuf,v264:mutbuf,v265:mutbuf,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64)
  v275:u64 = const() {"value":48}
  v276:bool = compare.lt(v271,v275)
  v277:u64 = const() {"value":24576}
  v278:bool = compare.gt(v271,v277)
  v279:bool = bool.or(v276,v278)
  v280:u64 = int.sub.wrap(v268,v270)
  v281:bool = compare.gt(v271,v280)
  v282:bool = bool.or(v279,v281)
  v283:u64 = int.add.wrap(v270,v271)
  v284:bool = compare.ne(v272,v283)
  v285:bool = bool.or(v282,v284)
  v286:bool = compare.ge(v272,v268)
  v287:bool = bool.or(v285,v286)
  branch v287 b27(v263,v264,v265) b28(v263,v264,v265,v267,v268,v269,v270,v271,v272)
block b27(v288:readbuf,v289:mutbuf,v290:mutbuf)
  v308:u64 = const() {"value":4294967295}
  v309:u32 = int.cast(v308) {"mode":"wrap"}
  ret(v309)
block b28(v298:readbuf,v299:mutbuf,v300:mutbuf,v302:u64,v303:u64,v304:u64,v305:u64,v306:u64,v307:u64)
  v310:u64 = const() {"value":2}
  v311:bool = compare.eq(v302,v310)
  v312:u64 = const() {"value":64}
  v313:u64 = const() {"value":320}
  v314:u64 = select(v311,v312,v313)
  v315:u64 = call(v298,v299,v300,v304,v314) {"function":"f3"}
  v316:u64 = const() {"value":16}
  v317:bool = compare.lt(v315,v316)
  v318:u64 = const() {"value":1048576}
  v319:bool = compare.gt(v315,v318)
  v320:bool = bool.or(v317,v319)
  branch v320 b29(v298,v299,v300) b30(v298,v299,v300,v302,v303,v304,v305,v306,v307,v314,v315)
block b29(v321:readbuf,v322:mutbuf,v323:mutbuf)
  v345:u64 = const() {"value":4294967295}
  v346:u32 = int.cast(v345) {"mode":"wrap"}
  ret(v346)
block b30(v333:readbuf,v334:mutbuf,v335:mutbuf,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v344:u64)
  v347:u64 = call(v333,v334,v335,v339,v343) {"function":"f4"}
  v348:u64 = const() {"value":1}
  v349:bool = compare.ne(v347,v348)
  branch v349 b31(v333,v334,v335) b32(v333,v334,v335,v337,v338,v339,v340,v341,v342,v344)
block b31(v350:readbuf,v351:mutbuf,v352:mutbuf)
  v374:u64 = const() {"value":4294967295}
  v375:u32 = int.cast(v374) {"mode":"wrap"}
  ret(v375)
block b32(v362:readbuf,v363:mutbuf,v364:mutbuf,v366:u64,v367:u64,v368:u64,v369:u64,v370:u64,v371:u64,v373:u64)
  v376:u64 = const() {"value":2}
  v377:bool = compare.eq(v366,v376)
  branch v377 b33(v362,v363,v364,v367,v368,v369,v370,v373) b34(v362,v363,v364,v366,v368,v369,v371,v373)
block b33(v378:readbuf,v379:mutbuf,v380:mutbuf,v383:u64,v384:u64,v385:u64,v386:u64,v389:u64)
  v402:u64 = call(v378,v379,v380,v384,v389,v385,v386,v383) {"function":"f5"}
  v403:u32 = int.cast(v402) {"mode":"wrap"}
  ret(v403)
block b34(v390:readbuf,v391:mutbuf,v392:mutbuf,v394:u64,v396:u64,v397:u64,v399:u64,v401:u64)
  v404:u64 = call(v390,v391,v392,v396,v401,v397,v399,v394) {"function":"f6"}
  v405:u32 = int.cast(v404) {"mode":"wrap"}
  ret(v405)
end
fn f1(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":8}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:readbuf,v6:mutbuf,v7:u64)
  v13:u64 = const() {"value":0}
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v5,v14)
  v16:u64 = const() {"value":753073541577073012}
  v17:bool = compare.eq(v15,v16)
  jump b2(v5,v6,v7,v17)
block b2(v9:readbuf,v10:mutbuf,v11:u64,v12:bool)
  branch v12 b3(v9,v10) b4(v9,v10,v11)
block b3(v18:readbuf,v19:mutbuf)
  v24:u64 = const() {"value":0}
  v25:u64 = const() {"value":3257288252468650337}
  v26:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v26,v25)
  v27:u64 = const() {"value":8}
  v28:u64 = const() {"value":3273685299622538869}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v29,v28)
  v30:u64 = const() {"value":16}
  v31:u64 = const() {"value":7955377262162766188}
  v32:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v32,v31)
  v33:u64 = const() {"value":24}
  v34:u64 = const() {"value":3920492818537187957}
  v35:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v35,v34)
  v36:u64 = const() {"value":32}
  v37:u64 = const() {"value":3276497845987585332}
  v38:usize = int.cast(v36) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v38,v37)
  v39:u64 = const() {"value":40}
  v40:u64 = const() {"value":748839365431815777}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v41,v40)
  v42:u64 = const() {"value":48}
  v43:u64 = const() {"value":8097803307263554145}
  v44:usize = int.cast(v42) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v44,v43)
  v45:u64 = const() {"value":56}
  v46:u64 = const() {"value":8026366082445306992}
  v47:usize = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v47,v46)
  v48:u64 = const() {"value":64}
  v49:u64 = const() {"value":3921916611618091379}
  v50:usize = int.cast(v48) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v50,v49)
  v51:u64 = const() {"value":72}
  v52:u64 = const() {"value":3271139934532087092}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v53,v52)
  v54:u64 = const() {"value":80}
  v55:u64 = const() {"value":734137549554151273}
  v56:usize = int.cast(v54) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v56,v55)
  v57:u64 = const() {"value":88}
  v58:usize = int.cast(v57) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v58,v25)
  v59:u64 = const() {"value":96}
  v60:u64 = const() {"value":8026661835131151216}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v61,v60)
  v62:u64 = const() {"value":104}
  v63:u64 = const() {"value":748572201198646135}
  v64:usize = int.cast(v62) {"mode":"wrap"}
  _ = buffer.store.u64.le(v19,v64,v63)
  v65:u64 = const() {"value":112}
  ret(v65)
block b4(v21:readbuf,v22:mutbuf,v23:u64)
  v66:u64 = const() {"value":26}
  v67:bool = compare.gt(v23,v66)
  branch v67 b5(v21,v22,v23) b6(v21,v22,v23,v67)
block b5(v68:readbuf,v69:mutbuf,v70:u64)
  v76:u64 = const() {"value":0}
  v77:usize = int.cast(v76) {"mode":"wrap"}
  v78:u64 = buffer.load.u64.le(v68,v77)
  v79:u64 = const() {"value":3257288252468650337}
  v80:bool = compare.eq(v78,v79)
  jump b6(v68,v69,v70,v80)
block b6(v72:readbuf,v73:mutbuf,v74:u64,v75:bool)
  branch v75 b7(v72,v73,v74) b8(v72,v73,v74,v75)
block b7(v81:readbuf,v82:mutbuf,v83:u64)
  v89:u64 = const() {"value":8}
  v90:usize = int.cast(v89) {"mode":"wrap"}
  v91:u64 = buffer.load.u64.le(v81,v90)
  v92:u64 = const() {"value":3273685299622538869}
  v93:bool = compare.eq(v91,v92)
  jump b8(v81,v82,v83,v93)
block b8(v85:readbuf,v86:mutbuf,v87:u64,v88:bool)
  branch v88 b9(v85,v86,v87) b10(v85,v86,v87,v88)
block b9(v94:readbuf,v95:mutbuf,v96:u64)
  v102:u64 = const() {"value":16}
  v103:usize = int.cast(v102) {"mode":"wrap"}
  v104:u64 = buffer.load.u64.le(v94,v103)
  v105:u64 = const() {"value":7955377262162766188}
  v106:bool = compare.eq(v104,v105)
  jump b10(v94,v95,v96,v106)
block b10(v98:readbuf,v99:mutbuf,v100:u64,v101:bool)
  branch v101 b11(v98,v99,v100) b12(v98,v99,v100,v101)
block b11(v107:readbuf,v108:mutbuf,v109:u64)
  v115:u64 = const() {"value":18}
  v116:usize = int.cast(v115) {"mode":"wrap"}
  v117:u64 = buffer.load.u64.le(v107,v116)
  v118:u64 = const() {"value":753629902077982062}
  v119:bool = compare.eq(v117,v118)
  jump b12(v107,v108,v109,v119)
block b12(v111:readbuf,v112:mutbuf,v113:u64,v114:bool)
  branch v114 b13(v111,v112) b14(v111,v112,v113)
block b13(v120:readbuf,v121:mutbuf)
  v126:u64 = const() {"value":282}
  ret(v126)
block b14(v123:readbuf,v124:mutbuf,v125:u64)
  v127:u64 = const() {"value":22}
  v128:bool = compare.gt(v125,v127)
  branch v128 b15(v123,v124,v125) b16(v123,v124,v125,v128)
block b15(v129:readbuf,v130:mutbuf,v131:u64)
  v137:u64 = const() {"value":0}
  v138:usize = int.cast(v137) {"mode":"wrap"}
  v139:u64 = buffer.load.u64.le(v129,v138)
  v140:u64 = const() {"value":3257288252468650337}
  v141:bool = compare.eq(v139,v140)
  jump b16(v129,v130,v131,v141)
block b16(v133:readbuf,v134:mutbuf,v135:u64,v136:bool)
  branch v136 b17(v133,v134,v135) b18(v133,v134,v135,v136)
block b17(v142:readbuf,v143:mutbuf,v144:u64)
  v150:u64 = const() {"value":8}
  v151:usize = int.cast(v150) {"mode":"wrap"}
  v152:u64 = buffer.load.u64.le(v142,v151)
  v153:u64 = const() {"value":7953688412302502252}
  v154:bool = compare.eq(v152,v153)
  jump b18(v142,v143,v144,v154)
block b18(v146:readbuf,v147:mutbuf,v148:u64,v149:bool)
  branch v149 b19(v146,v147,v148) b20(v146,v147,v148,v149)
block b19(v155:readbuf,v156:mutbuf,v157:u64)
  v163:u64 = const() {"value":14}
  v164:usize = int.cast(v163) {"mode":"wrap"}
  v165:u64 = buffer.load.u64.le(v155,v164)
  v166:u64 = const() {"value":748839365431815777}
  v167:bool = compare.eq(v165,v166)
  jump b20(v155,v156,v157,v167)
block b20(v159:readbuf,v160:mutbuf,v161:u64,v162:bool)
  branch v162 b21(v159,v160) b22(v159,v160,v161)
block b21(v168:readbuf,v169:mutbuf)
  v174:u64 = const() {"value":534}
  ret(v174)
block b22(v171:readbuf,v172:mutbuf,v173:u64)
  v175:u64 = const() {"value":20}
  v176:bool = compare.gt(v173,v175)
  branch v176 b23(v171,v172,v173) b24(v171,v172,v173,v176)
block b23(v177:readbuf,v178:mutbuf,v179:u64)
  v185:u64 = const() {"value":0}
  v186:usize = int.cast(v185) {"mode":"wrap"}
  v187:u64 = buffer.load.u64.le(v177,v186)
  v188:u64 = const() {"value":8097803307263554145}
  v189:bool = compare.eq(v187,v188)
  jump b24(v177,v178,v179,v189)
block b24(v181:readbuf,v182:mutbuf,v183:u64,v184:bool)
  branch v184 b25(v181,v182,v183) b26(v181,v182,v183,v184)
block b25(v190:readbuf,v191:mutbuf,v192:u64)
  v198:u64 = const() {"value":8}
  v199:usize = int.cast(v198) {"mode":"wrap"}
  v200:u64 = buffer.load.u64.le(v190,v199)
  v201:u64 = const() {"value":8026366082445306992}
  v202:bool = compare.eq(v200,v201)
  jump b26(v190,v191,v192,v202)
block b26(v194:readbuf,v195:mutbuf,v196:u64,v197:bool)
  branch v197 b27(v194,v195,v196) b28(v194,v195,v196,v197)
block b27(v203:readbuf,v204:mutbuf,v205:u64)
  v211:u64 = const() {"value":12}
  v212:usize = int.cast(v211) {"mode":"wrap"}
  v213:u64 = buffer.load.u64.le(v203,v212)
  v214:u64 = const() {"value":734985536051306861}
  v215:bool = compare.eq(v213,v214)
  jump b28(v203,v204,v205,v215)
block b28(v207:readbuf,v208:mutbuf,v209:u64,v210:bool)
  branch v210 b29(v207,v208) b30(v207,v208,v209)
block b29(v216:readbuf,v217:mutbuf)
  v222:u64 = const() {"value":788}
  ret(v222)
block b30(v219:readbuf,v220:mutbuf,v221:u64)
  v223:u64 = const() {"value":20}
  v224:bool = compare.gt(v221,v223)
  branch v224 b31(v219,v220,v221) b32(v219,v220,v221,v224)
block b31(v225:readbuf,v226:mutbuf,v227:u64)
  v233:u64 = const() {"value":0}
  v234:usize = int.cast(v233) {"mode":"wrap"}
  v235:u64 = buffer.load.u64.le(v225,v234)
  v236:u64 = const() {"value":8097803307263554145}
  v237:bool = compare.eq(v235,v236)
  jump b32(v225,v226,v227,v237)
block b32(v229:readbuf,v230:mutbuf,v231:u64,v232:bool)
  branch v232 b33(v229,v230,v231) b34(v229,v230,v231,v232)
block b33(v238:readbuf,v239:mutbuf,v240:u64)
  v246:u64 = const() {"value":8}
  v247:usize = int.cast(v246) {"mode":"wrap"}
  v248:u64 = buffer.load.u64.le(v238,v247)
  v249:u64 = const() {"value":3563314227704065136}
  v250:bool = compare.eq(v248,v249)
  jump b34(v238,v239,v240,v250)
block b34(v242:readbuf,v243:mutbuf,v244:u64,v245:bool)
  branch v245 b35(v242,v243,v244) b36(v242,v243,v244,v245)
block b35(v251:readbuf,v252:mutbuf,v253:u64)
  v259:u64 = const() {"value":12}
  v260:usize = int.cast(v259) {"mode":"wrap"}
  v261:u64 = buffer.load.u64.le(v251,v260)
  v262:u64 = const() {"value":734137549554151273}
  v263:bool = compare.eq(v261,v262)
  jump b36(v251,v252,v253,v263)
block b36(v255:readbuf,v256:mutbuf,v257:u64,v258:bool)
  branch v258 b37(v255,v256) b38(v255,v256,v257)
block b37(v264:readbuf,v265:mutbuf)
  v270:u64 = const() {"value":1044}
  ret(v270)
block b38(v267:readbuf,v268:mutbuf,v269:u64)
  v271:u64 = const() {"value":24}
  v272:bool = compare.gt(v269,v271)
  branch v272 b39(v267,v268) b40(v267,v268,v272)
block b39(v273:readbuf,v274:mutbuf)
  v281:u64 = const() {"value":0}
  v282:usize = int.cast(v281) {"mode":"wrap"}
  v283:u64 = buffer.load.u64.le(v273,v282)
  v284:u64 = const() {"value":3257288252468650337}
  v285:bool = compare.eq(v283,v284)
  jump b40(v273,v274,v285)
block b40(v277:readbuf,v278:mutbuf,v280:bool)
  branch v280 b41(v277,v278) b42(v277,v278,v280)
block b41(v286:readbuf,v287:mutbuf)
  v294:u64 = const() {"value":8}
  v295:usize = int.cast(v294) {"mode":"wrap"}
  v296:u64 = buffer.load.u64.le(v286,v295)
  v297:u64 = const() {"value":8026661835131151216}
  v298:bool = compare.eq(v296,v297)
  jump b42(v286,v287,v298)
block b42(v290:readbuf,v291:mutbuf,v293:bool)
  branch v293 b43(v290,v291) b44(v290,v291,v293)
block b43(v299:readbuf,v300:mutbuf)
  v307:u64 = const() {"value":16}
  v308:usize = int.cast(v307) {"mode":"wrap"}
  v309:u64 = buffer.load.u64.le(v299,v308)
  v310:u64 = const() {"value":748572201198646135}
  v311:bool = compare.eq(v309,v310)
  jump b44(v299,v300,v311)
block b44(v303:readbuf,v304:mutbuf,v306:bool)
  v312:u64 = const() {"value":1304}
  v313:u64 = const() {"value":4294967295}
  v314:u64 = select(v306,v312,v313)
  ret(v314)
end
fn f2(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  ret(v5)
end
fn f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":64}
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v0,v6)
  v8:u64 = const() {"value":4294967295}
  v9:u64 = bit.and(v7,v8)
  v10:u64 = const() {"value":2847898621}
  v11:bool = compare.eq(v9,v10)
  v12:u64 = const() {"value":1}
  v13:u64 = const() {"value":2}
  v14:u64 = select(v11,v12,v13)
  v15:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v14,v15,v15,v15,v15)
block b1(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64)
  v26:bool = compare.lt(v22,v19)
  branch v26 b2(v16,v17,v18,v19,v20,v21,v22,v23,v24,v25) b3(v16,v17,v18,v19,v22,v23)
block b2(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v47:u64 = const() {"value":64}
  v48:u64 = int.add.wrap(v33,v47)
  v49:usize = int.cast(v48) {"mode":"wrap"}
  v50:u64 = buffer.load.u64.le(v27,v49)
  v51:u64 = const() {"value":4294967295}
  v52:u64 = bit.and(v50,v51)
  v53:u64 = const() {"value":2}
  v54:u64 = int.mul.wrap(v33,v53)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  _ = buffer.store.u64.le(v29,v55,v34)
  v56:u64 = const() {"value":15078060347766112268}
  v57:bool = compare.eq(v50,v56)
  branch v57 b4(v27,v28,v29,v30,v31,v32,v33,v34,v35,v36,v50) b5(v27,v28,v29,v30,v31,v32,v33,v34,v35,v36,v50,v52)
block b3(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v43:u64,v44:u64)
  v655:bool = compare.ne(v43,v40)
  branch v655 b42(v37,v38,v39) b43(v37,v38,v39,v40,v44)
block b4(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64)
  v82:u64 = const() {"value":2}
  v83:bool = compare.ne(v63,v82)
  branch v83 b7(v58,v59,v60,v61,v62,v63,v64,v65,v66,v67,v68,v83) b6(v58,v59,v60,v61,v62,v63,v64,v65,v66,v67,v68)
block b5(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v152:u64 = const() {"value":17942345308411267071}
  v153:bool = compare.eq(v80,v152)
  branch v153 b10(v70,v71,v72,v73,v74,v75,v76,v77,v78,v79) b11(v70,v71,v72,v73,v74,v75,v76,v77,v78,v79,v80,v81)
block b6(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v110:u64 = call(v84,v90,v87) {"function":"f8"}
  v111:u64 = const() {"value":1}
  v112:bool = compare.ne(v110,v111)
  jump b7(v84,v85,v86,v87,v88,v89,v90,v91,v92,v93,v94,v112)
block b7(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v109:bool)
  branch v109 b8(v97,v98,v99) b9(v97,v98,v99,v100,v101,v102,v103,v104,v105,v106,v107)
block b8(v113:readbuf,v114:mutbuf,v115:mutbuf)
  v137:u64 = const() {"value":0}
  ret(v137)
block b9(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64)
  v138:u64 = int.add.wrap(v129,v132)
  v139:usize = int.cast(v138) {"mode":"wrap"}
  _ = buffer.store.u64.le(v126,v139,v135)
  v140:u64 = const() {"value":8}
  v141:u64 = int.add.wrap(v138,v140)
  v142:u64 = const() {"value":17365886264829574141}
  v143:usize = int.cast(v141) {"mode":"wrap"}
  _ = buffer.store.u64.le(v126,v143,v142)
  v144:u64 = const() {"value":16}
  v145:u64 = int.add.wrap(v138,v144)
  v146:u64 = const() {"value":10448355522087223201}
  v147:usize = int.cast(v145) {"mode":"wrap"}
  _ = buffer.store.u64.le(v126,v147,v146)
  v148:u64 = const() {"value":20}
  v149:u64 = int.add.wrap(v131,v148)
  v150:u64 = const() {"value":24}
  v151:u64 = int.add.wrap(v132,v150)
  jump b1(v125,v126,v127,v128,v129,v130,v149,v151,v133,v134)
block b10(v154:readbuf,v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64)
  v178:u64 = const() {"value":2}
  v179:bool = compare.ne(v159,v178)
  branch v179 b12(v154,v155,v156) b14(v154,v155,v156,v157,v158,v159,v160,v161,v162,v163,v160)
block b11(v166:readbuf,v167:mutbuf,v168:mutbuf,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64)
  v368:u64 = const() {"value":15168136502136801984}
  v369:bool = compare.eq(v176,v368)
  branch v369 b24(v166,v167,v168,v169,v170,v171,v172,v173,v174,v175) b25(v166,v167,v168,v169,v170,v171,v172,v173,v174,v175,v177)
block b12(v180:readbuf,v181:mutbuf,v182:mutbuf)
  v206:u64 = const() {"value":0}
  ret(v206)
block b14(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v219:u64)
  v220:bool = compare.lt(v213,v210)
  branch v220 b15(v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v219) b16(v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v219,v220)
block b15(v221:readbuf,v222:mutbuf,v223:mutbuf,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v233:u64)
  v249:u64 = const() {"value":64}
  v250:u64 = int.add.wrap(v227,v249)
  v251:usize = int.cast(v250) {"mode":"wrap"}
  v252:u64 = buffer.load.u64.le(v221,v251)
  v253:u64 = const() {"value":17942345308411267071}
  v254:bool = compare.eq(v252,v253)
  jump b16(v221,v222,v223,v224,v225,v226,v227,v228,v229,v230,v233,v254)
block b16(v235:readbuf,v236:mutbuf,v237:mutbuf,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v247:u64,v248:bool)
  branch v248 b17(v235,v236,v237,v238,v239,v240,v241,v242,v243,v244,v247) b18(v235,v236,v237,v238,v239,v240,v241,v242,v243,v244,v247)
block b17(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v267:u64)
  v281:u64 = int.add.wrap(v259,v262)
  v282:u64 = const() {"value":12177869722477398015}
  v283:usize = int.cast(v281) {"mode":"wrap"}
  _ = buffer.store.u64.le(v256,v283,v282)
  v284:u64 = const() {"value":8}
  v285:u64 = int.add.wrap(v262,v284)
  v286:u64 = int.add.wrap(v261,v284)
  jump b14(v255,v256,v257,v258,v259,v260,v286,v285,v263,v264,v267)
block b18(v268:readbuf,v269:mutbuf,v270:mutbuf,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64,v276:u64,v277:u64,v280:u64)
  v287:u64 = const() {"value":320}
  v288:bool = compare.eq(v272,v287)
  branch v288 b19(v268,v269,v270,v271,v272,v273,v274,v275,v280) b23(v268,v269,v270,v271,v272,v273,v274,v275,v276,v277)
block b19(v289:readbuf,v290:mutbuf,v291:mutbuf,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v301:u64)
  v315:u64 = int.sub.wrap(v295,v301)
  v316:u64 = const() {"value":3}
  v317:u64 = int.shr.checked(v315,v316)
  v318:u64 = call(v289,v295,v292,v317) {"function":"f7"}
  v319:u64 = const() {"value":4294967295}
  v320:bool = compare.eq(v318,v319)
  branch v320 b21(v289,v290,v291) b22(v289,v290,v291,v292,v293,v294,v295,v296,v318)
block b21(v321:readbuf,v322:mutbuf,v323:mutbuf)
  v347:u64 = const() {"value":0}
  ret(v347)
block b22(v334:readbuf,v335:mutbuf,v336:mutbuf,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v343:u64)
  v348:u64 = const() {"value":68}
  v349:u64 = int.add.wrap(v340,v348)
  jump b23(v334,v335,v336,v337,v338,v339,v340,v341,v349,v343)
block b23(v350:readbuf,v351:mutbuf,v352:mutbuf,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64,v359:u64)
  v363:u64 = int.add.wrap(v354,v357)
  v364:u64 = const() {"value":2432697341}
  v365:usize = int.cast(v363) {"mode":"wrap"}
  _ = buffer.store.u64.le(v351,v365,v364)
  v366:u64 = const() {"value":4}
  v367:u64 = int.add.wrap(v357,v366)
  jump b1(v350,v351,v352,v353,v354,v355,v356,v367,v358,v359)
block b24(v370:readbuf,v371:mutbuf,v372:mutbuf,v373:u64,v374:u64,v375:u64,v376:u64,v377:u64,v378:u64,v379:u64)
  v394:u64 = const() {"value":1}
  v395:bool = compare.ne(v375,v394)
  branch v395 b27(v370,v371,v372,v373,v374,v375,v376,v377,v378,v379,v395) b26(v370,v371,v372,v373,v374,v375,v376,v377,v378,v379)
block b25(v382:readbuf,v383:mutbuf,v384:mutbuf,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64,v391:u64,v393:u64)
  v526:u64 = const() {"value":4292870175}
  v527:u64 = bit.and(v393,v526)
  v528:u64 = const() {"value":3556769793}
  v529:bool = compare.eq(v527,v528)
  branch v529 b34(v382,v383,v384) b35(v382,v383,v384,v385,v386,v387,v388,v389,v390,v391,v393)
block b26(v396:readbuf,v397:mutbuf,v398:mutbuf,v399:u64,v400:u64,v401:u64,v402:u64,v403:u64,v404:u64,v405:u64)
  v422:u64 = const() {"value":4}
  v423:bool = compare.lt(v402,v422)
  jump b27(v396,v397,v398,v399,v400,v401,v402,v403,v404,v405,v423)
block b27(v409:readbuf,v410:mutbuf,v411:mutbuf,v412:u64,v413:u64,v414:u64,v415:u64,v416:u64,v417:u64,v418:u64,v421:bool)
  branch v421 b29(v409,v410,v411,v412,v413,v414,v415,v416,v417,v418,v421) b28(v409,v410,v411,v412,v413,v414,v415,v416,v417,v418)
block b28(v424:readbuf,v425:mutbuf,v426:mutbuf,v427:u64,v428:u64,v429:u64,v430:u64,v431:u64,v432:u64,v433:u64)
  v450:u64 = const() {"value":72}
  v451:u64 = int.add.wrap(v430,v450)
  v452:usize = int.cast(v451) {"mode":"wrap"}
  v453:u64 = buffer.load.u64.le(v424,v452)
  v454:u64 = const() {"value":4294967295}
  v455:u64 = bit.and(v453,v454)
  v456:u64 = const() {"value":3556769793}
  v457:bool = compare.ne(v455,v456)
  jump b29(v424,v425,v426,v427,v428,v429,v430,v431,v432,v433,v457)
block b29(v437:readbuf,v438:mutbuf,v439:mutbuf,v440:u64,v441:u64,v442:u64,v443:u64,v444:u64,v445:u64,v446:u64,v449:bool)
  branch v449 b30(v437,v438,v439) b31(v437,v438,v439,v440,v441,v442,v443,v444,v445,v446)
block b30(v458:readbuf,v459:mutbuf,v460:mutbuf)
  v482:u64 = const() {"value":0}
  ret(v482)
block b31(v470:readbuf,v471:mutbuf,v472:mutbuf,v473:u64,v474:u64,v475:u64,v476:u64,v477:u64,v478:u64,v479:u64)
  v483:u64 = const() {"value":60}
  v484:u64 = int.add.wrap(v476,v483)
  v485:usize = int.cast(v484) {"mode":"wrap"}
  v486:u64 = buffer.load.u64.le(v470,v485)
  v487:u64 = const() {"value":4294967280}
  v488:u64 = bit.and(v486,v487)
  v489:u64 = const() {"value":1409286272}
  v490:bool = compare.ne(v488,v489)
  branch v490 b32(v470,v471,v472) b33(v470,v471,v472,v473,v474,v475,v476,v477,v478,v479)
block b32(v491:readbuf,v492:mutbuf,v493:mutbuf)
  v515:u64 = const() {"value":0}
  ret(v515)
block b33(v503:readbuf,v504:mutbuf,v505:mutbuf,v506:u64,v507:u64,v508:u64,v509:u64,v510:u64,v511:u64,v512:u64)
  v516:u64 = int.add.wrap(v507,v510)
  v517:u64 = const() {"value":15285228958604331712}
  v518:usize = int.cast(v516) {"mode":"wrap"}
  _ = buffer.store.u64.le(v504,v518,v517)
  v519:u64 = const() {"value":8}
  v520:u64 = int.add.wrap(v516,v519)
  v521:u64 = const() {"value":3558869696}
  v522:usize = int.cast(v520) {"mode":"wrap"}
  _ = buffer.store.u64.le(v504,v522,v521)
  v523:u64 = const() {"value":12}
  v524:u64 = int.add.wrap(v509,v523)
  v525:u64 = int.add.wrap(v510,v523)
  jump b1(v503,v504,v505,v506,v507,v508,v524,v525,v511,v512)
block b34(v530:readbuf,v531:mutbuf,v532:mutbuf)
  v554:u64 = const() {"value":0}
  ret(v554)
block b35(v542:readbuf,v543:mutbuf,v544:mutbuf,v545:u64,v546:u64,v547:u64,v548:u64,v549:u64,v550:u64,v551:u64,v553:u64)
  v555:u64 = const() {"value":2}
  v556:bool = compare.eq(v547,v555)
  v557:u64 = const() {"value":4181722110}
  v558:bool = compare.eq(v553,v557)
  v559:bool = bool.and(v556,v558)
  v560:u64 = const() {"value":2839575549}
  v561:u64 = select(v559,v560,v553)
  v562:bool = compare.ge(v548,v550)
  v563:bool = compare.lt(v548,v551)
  v564:bool = bool.and(v562,v563)
  v565:u64 = int.sub.wrap(v548,v550)
  v566:u64 = const() {"value":7}
  v567:u64 = bit.and(v565,v566)
  v568:u64 = const() {"value":0}
  v569:bool = compare.eq(v567,v568)
  v570:bool = bool.and(v564,v569)
  branch v570 b36(v542,v543,v544,v545,v546,v547,v548,v549,v550,v551) b38(v542,v543,v544,v545,v546,v547,v548,v549,v550,v551,v561)
block b36(v571:readbuf,v572:mutbuf,v573:mutbuf,v574:u64,v575:u64,v576:u64,v577:u64,v578:u64,v579:u64,v580:u64)
  v595:u64 = const() {"value":3107979656}
  v596:u64 = int.sub.wrap(v577,v579)
  v597:u64 = const() {"value":3}
  v598:u64 = int.shr.checked(v596,v597)
  v599:u64 = const() {"value":10}
  v600:u64 = int.shl.checked(v598,v599)
  v601:u64 = bit.or(v595,v600)
  jump b38(v571,v572,v573,v574,v575,v576,v577,v578,v579,v580,v601)
block b38(v602:readbuf,v603:mutbuf,v604:mutbuf,v605:u64,v606:u64,v607:u64,v608:u64,v609:u64,v610:u64,v611:u64,v613:u64)
  v614:u64 = int.add.wrap(v606,v609)
  v615:usize = int.cast(v614) {"mode":"wrap"}
  _ = buffer.store.u64.le(v603,v615,v613)
  v616:u64 = const() {"value":4}
  v617:u64 = int.add.wrap(v608,v616)
  v618:u64 = int.add.wrap(v609,v616)
  jump b1(v602,v603,v604,v605,v606,v607,v617,v618,v610,v611)
block b42(v656:readbuf,v657:mutbuf,v658:mutbuf)
  v676:u64 = const() {"value":0}
  ret(v676)
block b43(v666:readbuf,v667:mutbuf,v668:mutbuf,v669:u64,v673:u64)
  v677:u64 = const() {"value":2}
  v678:u64 = int.mul.wrap(v669,v677)
  v679:usize = int.cast(v678) {"mode":"wrap"}
  _ = buffer.store.u64.le(v668,v679,v673)
  ret(v673)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:readbuf,v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v9)
  branch v12 b2(v6,v7,v8,v9,v10,v11) b3(v6,v7,v8)
block b2(v13:readbuf,v14:mutbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v25:u64 = const() {"value":64}
  v26:u64 = int.add.wrap(v25,v18)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u64 = buffer.load.u64.le(v13,v27)
  v29:u64 = const() {"value":4294967295}
  v30:u64 = bit.and(v28,v29)
  v31:u64 = const() {"value":26}
  v32:u64 = int.shr.checked(v30,v31)
  v33:u64 = const() {"value":37}
  v34:bool = compare.eq(v32,v33)
  branch v34 b4(v13,v14,v15,v16,v17,v18,v30) b10(v13,v14,v15,v16,v17,v18)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v127:u64 = const() {"value":1}
  ret(v127)
block b4(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64)
  v49:u64 = const() {"value":2}
  v50:u64 = int.shl.checked(v41,v49)
  v51:u64 = int.add.wrap(v40,v50)
  v52:u64 = const() {"value":268435455}
  v53:u64 = bit.and(v51,v52)
  v54:bool = compare.ge(v53,v38)
  branch v54 b6(v35,v36,v37) b7(v35,v36,v37,v38,v39,v40,v53)
block b6(v55:readbuf,v56:mutbuf,v57:mutbuf)
  v71:u64 = const() {"value":0}
  ret(v71)
block b7(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:u64,v67:u64,v68:u64,v70:u64)
  v72:u64 = const() {"value":64}
  v73:u64 = int.add.wrap(v72,v70)
  v74:usize = int.cast(v73) {"mode":"wrap"}
  v75:u64 = buffer.load.u64.le(v63,v74)
  v76:u64 = const() {"value":10448355523509058557}
  v77:bool = compare.ne(v75,v76)
  v78:u64 = const() {"value":17942345308411267071}
  v79:bool = compare.ne(v75,v78)
  v80:bool = bool.and(v77,v79)
  v81:u64 = const() {"value":15078060347766112268}
  v82:bool = compare.ne(v75,v81)
  v83:bool = bool.and(v80,v82)
  branch v83 b8(v63,v64,v65) b9(v63,v64,v65,v66,v67,v68,v70)
block b8(v84:readbuf,v85:mutbuf,v86:mutbuf)
  v102:u64 = const() {"value":0}
  ret(v102)
block b9(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v100:u64)
  v103:u64 = const() {"value":2}
  v104:u64 = int.mul.wrap(v98,v103)
  v105:usize = int.cast(v104) {"mode":"wrap"}
  v106:u64 = buffer.load.u64.le(v95,v105)
  v107:u64 = int.mul.wrap(v100,v103)
  v108:usize = int.cast(v107) {"mode":"wrap"}
  v109:u64 = buffer.load.u64.le(v95,v108)
  v110:u64 = int.sub.wrap(v109,v106)
  v111:u64 = int.shr.checked(v110,v103)
  v112:u64 = int.add.wrap(v97,v106)
  v113:u64 = const() {"value":2483027968}
  v114:u64 = const() {"value":67108863}
  v115:u64 = bit.and(v111,v114)
  v116:u64 = bit.or(v113,v115)
  v117:u64 = call(v94,v112,v116) {"function":"f2"}
  jump b10(v93,v94,v95,v96,v97,v98)
block b10(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64)
  v125:u64 = const() {"value":4}
  v126:u64 = int.add.wrap(v123,v125)
  jump b1(v118,v119,v120,v121,v122,v126)
end
fn f5(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":64}
  v9:u64 = int.add.wrap(v8,v4)
  v10:u64 = const() {"value":7}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = const() {"value":4294967288}
  v13:u64 = bit.and(v11,v12)
  v14:u64 = int.sub.wrap(v13,v5)
  v15:usize = buffer.len(v0)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:bool = compare.lt(v13,v5)
  v18:u64 = int.add.wrap(v16,v14)
  v19:u64 = const() {"value":1048576}
  v20:bool = compare.gt(v18,v19)
  v21:bool = bool.or(v17,v20)
  branch v21 b1(v0,v1,v2) b2(v0,v1,v2,v3,v4,v5,v6,v7,v14,v16)
block b1(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v44:u64 = const() {"value":4294967295}
  ret(v44)
block b2(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64,v42:u64,v43:u64)
  v45:u64 = const() {"value":0}
  jump b3(v33,v34,v35,v36,v37,v38,v39,v40,v42,v43,v45)
block b3(v46:readbuf,v47:mutbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v55:u64,v56:u64,v57:u64)
  v58:u64 = const() {"value":64}
  v59:bool = compare.lt(v57,v58)
  branch v59 b4(v46,v47,v48,v49,v50,v51,v52,v53,v55,v56,v57) b6(v46,v47,v48,v49,v50,v51,v52,v53,v55,v56,v51)
block b4(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v69:u64,v70:u64,v71:u64)
  v84:usize = int.cast(v71) {"mode":"wrap"}
  v85:u64 = buffer.load.u64.le(v60,v84)
  _ = buffer.store.u64.le(v61,v84,v85)
  v86:u64 = const() {"value":8}
  v87:u64 = int.add.wrap(v71,v86)
  jump b3(v60,v61,v62,v63,v64,v65,v66,v67,v69,v70,v87)
block b6(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64,v97:u64,v98:u64,v99:u64)
  v100:bool = compare.lt(v99,v98)
  branch v100 b7(v88,v89,v90,v91,v92,v93,v94,v95,v97,v98,v99) b8(v88,v89,v90,v91,v92,v93,v94,v95,v97,v98)
block b7(v101:readbuf,v102:mutbuf,v103:mutbuf,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v110:u64,v111:u64,v112:u64)
  v125:u64 = int.add.wrap(v112,v110)
  v126:usize = int.cast(v112) {"mode":"wrap"}
  v127:u64 = buffer.load.u64.le(v101,v126)
  v128:usize = int.cast(v125) {"mode":"wrap"}
  _ = buffer.store.u64.le(v102,v128,v127)
  v129:u64 = const() {"value":8}
  v130:u64 = int.add.wrap(v112,v129)
  jump b6(v101,v102,v103,v104,v105,v106,v107,v108,v110,v111,v130)
block b8(v113:readbuf,v114:mutbuf,v115:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v122:u64,v123:u64)
  v131:u64 = const() {"value":40}
  v132:u64 = int.add.wrap(v120,v122)
  v133:usize = int.cast(v131) {"mode":"wrap"}
  _ = buffer.store.u64.le(v114,v133,v132)
  v134:u64 = const() {"value":96}
  v135:u64 = int.add.wrap(v132,v134)
  v136:usize = int.cast(v135) {"mode":"wrap"}
  _ = buffer.store.u64.le(v114,v136,v117)
  v137:u64 = const() {"value":152}
  v138:u64 = int.add.wrap(v120,v137)
  jump b9(v113,v114,v115,v116,v118,v119,v122,v123,v138)
block b9(v139:readbuf,v140:mutbuf,v141:mutbuf,v142:u64,v144:u64,v145:u64,v148:u64,v149:u64,v150:u64)
  v151:bool = compare.lt(v150,v149)
  branch v151 b10(v139,v140,v141,v142,v144,v145,v148,v149,v150) b11(v139,v140,v141,v142,v144,v145,v148,v149)
block b10(v152:readbuf,v153:mutbuf,v154:mutbuf,v155:u64,v157:u64,v158:u64,v161:u64,v162:u64,v163:u64)
  v176:u64 = int.add.wrap(v163,v161)
  v177:usize = int.cast(v163) {"mode":"wrap"}
  v178:u64 = buffer.load.u64.le(v152,v177)
  v179:u64 = int.add.wrap(v178,v161)
  v180:usize = int.cast(v176) {"mode":"wrap"}
  _ = buffer.store.u64.le(v153,v180,v179)
  v181:u64 = const() {"value":64}
  v182:u64 = int.add.wrap(v163,v181)
  jump b9(v152,v153,v154,v155,v157,v158,v161,v162,v182)
block b11(v164:readbuf,v165:mutbuf,v166:mutbuf,v167:u64,v169:u64,v170:u64,v173:u64,v174:u64)
  v183:u64 = const() {"value":24}
  v184:u64 = int.add.wrap(v169,v183)
  jump b12(v164,v165,v166,v167,v169,v170,v173,v174,v184)
block b12(v185:readbuf,v186:mutbuf,v187:mutbuf,v188:u64,v190:u64,v191:u64,v194:u64,v195:u64,v196:u64)
  v197:u64 = int.add.wrap(v190,v191)
  v198:bool = compare.lt(v196,v197)
  branch v198 b13(v185,v186,v187,v188,v190,v191,v194,v195,v196) b14(v185,v186,v187,v190,v191,v194,v195,v196)
block b13(v199:readbuf,v200:mutbuf,v201:mutbuf,v202:u64,v204:u64,v205:u64,v208:u64,v209:u64,v210:u64)
  v223:u64 = const() {"value":8}
  v224:u64 = int.add.wrap(v210,v223)
  v225:usize = int.cast(v224) {"mode":"wrap"}
  v226:u64 = buffer.load.u64.le(v199,v225)
  v227:u64 = const() {"value":16}
  v228:u64 = int.add.wrap(v210,v227)
  v229:usize = int.cast(v228) {"mode":"wrap"}
  v230:u64 = buffer.load.u64.le(v199,v229)
  v231:bool = compare.ge(v226,v202)
  v232:u64 = int.sub.wrap(v202,v226)
  v233:bool = compare.gt(v230,v232)
  v234:bool = bool.or(v231,v233)
  branch v234 b15(v199,v200,v201) b16(v199,v200,v201,v202,v204,v205,v208,v209,v210,v226,v230)
block b14(v211:readbuf,v212:mutbuf,v213:mutbuf,v216:u64,v217:u64,v220:u64,v221:u64,v222:u64)
  v282:u64 = int.add.wrap(v216,v217)
  v283:bool = compare.ne(v222,v282)
  v284:u64 = const() {"value":4294967295}
  v285:u64 = int.add.wrap(v221,v220)
  v286:u64 = select(v283,v284,v285)
  ret(v286)
block b15(v235:readbuf,v236:mutbuf,v237:mutbuf)
  v263:u64 = const() {"value":4294967295}
  ret(v263)
block b16(v249:readbuf,v250:mutbuf,v251:mutbuf,v252:u64,v254:u64,v255:u64,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64)
  v264:u64 = const() {"value":2}
  v265:u64 = int.mul.wrap(v261,v264)
  v266:usize = int.cast(v265) {"mode":"wrap"}
  v267:u64 = buffer.load.u64.le(v251,v266)
  v268:u64 = int.add.wrap(v260,v258)
  v269:u64 = const() {"value":8}
  v270:u64 = int.add.wrap(v268,v269)
  v271:usize = int.cast(v270) {"mode":"wrap"}
  _ = buffer.store.u64.le(v250,v271,v267)
  v272:u64 = const() {"value":16}
  v273:u64 = int.add.wrap(v268,v272)
  v274:u64 = int.add.wrap(v261,v262)
  v275:u64 = int.mul.wrap(v274,v264)
  v276:usize = int.cast(v275) {"mode":"wrap"}
  v277:u64 = buffer.load.u64.le(v251,v276)
  v278:u64 = int.sub.wrap(v277,v267)
  v279:usize = int.cast(v273) {"mode":"wrap"}
  _ = buffer.store.u64.le(v250,v279,v278)
  v280:u64 = const() {"value":24}
  v281:u64 = int.add.wrap(v260,v280)
  jump b12(v249,v250,v251,v252,v254,v255,v258,v259,v281)
end
fn f6(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":320}
  v9:u64 = int.add.wrap(v8,v4)
  v10:u64 = const() {"value":7}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = const() {"value":4294967288}
  v13:u64 = bit.and(v11,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v5,v14)
  jump b1(v0,v1,v2,v3,v4,v5,v6,v7,v13,v15,v13)
block b1(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64)
  v27:bool = compare.lt(v25,v22)
  branch v27 b2(v16,v17,v18,v19,v20,v21,v22,v23,v24,v25,v26) b3(v16,v17,v18,v19,v20,v21,v22,v23,v24,v25,v26)
block b2(v28:readbuf,v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64)
  v50:u64 = const() {"value":16}
  v51:u64 = int.add.wrap(v38,v50)
  v52:u64 = const() {"value":24}
  v53:u64 = int.add.wrap(v37,v52)
  jump b1(v28,v29,v30,v31,v32,v33,v34,v35,v36,v53,v51)
block b3(v39:readbuf,v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v54:bool = compare.ne(v48,v45)
  branch v54 b4(v39,v40,v41) b5(v39,v40,v41,v42,v43,v44,v45,v46,v47,v49)
block b4(v55:readbuf,v56:mutbuf,v57:mutbuf)
  v77:u64 = const() {"value":4294967295}
  ret(v77)
block b5(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v76:u64)
  v78:u64 = int.sub.wrap(v76,v74)
  v79:u64 = const() {"value":4}
  v80:u64 = int.shr.checked(v78,v79)
  v81:u64 = const() {"value":0}
  v82:u64 = const() {"value":1}
  v83:u64 = int.add.wrap(v76,v82)
  v84:u64 = const() {"value":24}
  v85:u64 = int.add.wrap(v71,v84)
  jump b6(v66,v67,v68,v69,v70,v72,v73,v74,v85,v76,v80,v81,v83,v74)
block b6(v86:readbuf,v87:mutbuf,v88:mutbuf,v89:u64,v90:u64,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64)
  v101:bool = compare.lt(v95,v92)
  branch v101 b7(v86,v87,v88,v89,v90,v92,v93,v94,v95,v96,v97,v98,v99,v100) b8(v86,v87,v88,v90,v93,v94,v96,v97,v98,v99)
block b7(v102:readbuf,v103:mutbuf,v104:mutbuf,v105:u64,v106:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v132:u64 = const() {"value":8}
  v133:u64 = int.add.wrap(v111,v132)
  v134:usize = int.cast(v133) {"mode":"wrap"}
  v135:u64 = buffer.load.u64.le(v102,v134)
  v136:u64 = const() {"value":4}
  v137:u64 = int.add.wrap(v111,v136)
  v138:usize = int.cast(v137) {"mode":"wrap"}
  v139:u8 = buffer.load(v102,v138)
  v140:u64 = int.cast(v139) {"mode":"wrap"}
  v141:bool = compare.ge(v135,v105)
  v142:u64 = const() {"value":2}
  v143:bool = compare.ne(v140,v142)
  v144:u64 = const() {"value":18}
  v145:bool = compare.ne(v140,v144)
  v146:bool = bool.and(v143,v145)
  v147:bool = bool.or(v141,v146)
  branch v147 b9(v102,v103,v104) b10(v102,v103,v104,v105,v106,v108,v109,v110,v111,v112,v113,v114,v115,v116,v135,v140)
block b8(v117:readbuf,v118:mutbuf,v119:mutbuf,v121:u64,v124:u64,v125:u64,v127:u64,v128:u64,v129:u64,v130:u64)
  v469:u64 = const() {"value":7}
  v470:u64 = int.add.wrap(v130,v469)
  v471:u64 = const() {"value":4294967288}
  v472:u64 = bit.and(v470,v471)
  v473:u64 = const() {"value":1048576}
  v474:bool = compare.gt(v472,v473)
  branch v474 b22(v117,v118,v119) b23(v117,v118,v119,v121,v124,v125,v127,v128,v129,v472)
block b9(v148:readbuf,v149:mutbuf,v150:mutbuf)
  v182:u64 = const() {"value":4294967295}
  ret(v182)
block b10(v165:readbuf,v166:mutbuf,v167:mutbuf,v168:u64,v169:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64)
  v183:u64 = const() {"value":2}
  v184:bool = compare.eq(v181,v183)
  v185:u64 = const() {"value":1}
  v186:u64 = int.add.wrap(v177,v185)
  v187:u64 = select(v184,v186,v177)
  v188:u64 = const() {"value":14}
  v189:u64 = const() {"value":15}
  v190:u64 = select(v184,v188,v189)
  v191:u64 = int.sub.wrap(v178,v175)
  v192:u64 = const() {"value":32}
  v193:u64 = int.shl.checked(v190,v192)
  v194:u64 = bit.or(v191,v193)
  v195:u64 = const() {"value":40}
  v196:u64 = int.shl.checked(v185,v195)
  v197:u64 = bit.or(v194,v196)
  v198:usize = int.cast(v179) {"mode":"wrap"}
  _ = buffer.store.u64.le(v166,v198,v197)
  v199:u64 = const() {"value":8}
  v200:u64 = int.add.wrap(v179,v199)
  v201:u64 = int.mul.wrap(v180,v183)
  v202:usize = int.cast(v201) {"mode":"wrap"}
  v203:u64 = buffer.load.u64.le(v167,v202)
  v204:usize = int.cast(v200) {"mode":"wrap"}
  _ = buffer.store.u64.le(v166,v204,v203)
  v205:u64 = const() {"value":95}
  v206:usize = int.cast(v178) {"mode":"wrap"}
  v207:u8 = int.cast(v205) {"mode":"wrap"}
  _ = buffer.store(v166,v206,v207)
  v208:u64 = int.add.wrap(v178,v185)
  v209:usize = int.cast(v174) {"mode":"wrap"}
  v210:u64 = buffer.load.u64.le(v165,v209)
  v211:u64 = const() {"value":4294967295}
  v212:u64 = bit.and(v210,v211)
  v213:u64 = int.add.wrap(v171,v212)
  jump b11(v165,v166,v167,v168,v169,v171,v172,v173,v174,v175,v176,v187,v208,v179,v213,v213)
block b11(v214:readbuf,v215:mutbuf,v216:mutbuf,v217:u64,v218:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v232:u64,v233:u64)
  v234:usize = buffer.len(v214)
  v235:u64 = int.cast(v234) {"mode":"wrap"}
  v236:bool = compare.lt(v232,v235)
  branch v236 b12(v214,v215,v216,v217,v218,v220,v221,v222,v223,v224,v225,v226,v227,v228,v232,v233) b13(v214,v215,v216,v217,v218,v220,v221,v222,v223,v224,v225,v226,v227,v228,v232,v233,v236)
block b12(v237:readbuf,v238:mutbuf,v239:mutbuf,v240:u64,v241:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64,v251:u64,v255:u64,v256:u64)
  v279:usize = int.cast(v255) {"mode":"wrap"}
  v280:u8 = buffer.load(v237,v279)
  v281:u64 = int.cast(v280) {"mode":"wrap"}
  v282:u64 = const() {"value":0}
  v283:bool = compare.ne(v281,v282)
  jump b13(v237,v238,v239,v240,v241,v243,v244,v245,v246,v247,v248,v249,v250,v251,v255,v256,v283)
block b13(v258:readbuf,v259:mutbuf,v260:mutbuf,v261:u64,v262:u64,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64,v276:u64,v277:u64,v278:bool)
  branch v278 b14(v258,v259,v260,v261,v262,v264,v265,v266,v267,v268,v269,v270,v271,v272,v276,v277) b15(v258,v259,v260,v261,v262,v264,v265,v266,v267,v268,v269,v270,v271,v272,v276,v277)
block b14(v284:readbuf,v285:mutbuf,v286:mutbuf,v287:u64,v288:u64,v290:u64,v291:u64,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v302:u64,v303:u64)
  v324:u64 = int.sub.wrap(v302,v303)
  v325:u64 = const() {"value":255}
  v326:bool = compare.ge(v324,v325)
  branch v326 b16(v284,v285,v286) b17(v284,v285,v286,v287,v288,v290,v291,v292,v293,v294,v295,v296,v297,v298,v302,v303)
block b15(v304:readbuf,v305:mutbuf,v306:mutbuf,v307:u64,v308:u64,v310:u64,v311:u64,v312:u64,v313:u64,v314:u64,v315:u64,v316:u64,v317:u64,v318:u64,v322:u64,v323:u64)
  v376:bool = compare.eq(v322,v323)
  branch v376 b19(v304,v305,v306,v307,v308,v310,v311,v312,v313,v314,v315,v316,v317,v318,v376) b18(v304,v305,v306,v307,v308,v310,v311,v312,v313,v314,v315,v316,v317,v318,v322)
block b16(v327:readbuf,v328:mutbuf,v329:mutbuf)
  v367:u64 = const() {"value":4294967295}
  ret(v367)
block b17(v347:readbuf,v348:mutbuf,v349:mutbuf,v350:u64,v351:u64,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64,v359:u64,v360:u64,v361:u64,v365:u64,v366:u64)
  v368:usize = int.cast(v365) {"mode":"wrap"}
  v369:u8 = buffer.load(v347,v368)
  v370:u64 = int.cast(v369) {"mode":"wrap"}
  v371:usize = int.cast(v360) {"mode":"wrap"}
  v372:u8 = int.cast(v370) {"mode":"wrap"}
  _ = buffer.store(v348,v371,v372)
  v373:u64 = const() {"value":1}
  v374:u64 = int.add.wrap(v360,v373)
  v375:u64 = int.add.wrap(v365,v373)
  jump b11(v347,v348,v349,v350,v351,v353,v354,v355,v356,v357,v358,v359,v374,v361,v375,v366)
block b18(v377:readbuf,v378:mutbuf,v379:mutbuf,v380:u64,v381:u64,v383:u64,v384:u64,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64,v391:u64,v395:u64)
  v419:usize = buffer.len(v377)
  v420:u64 = int.cast(v419) {"mode":"wrap"}
  v421:bool = compare.ge(v395,v420)
  jump b19(v377,v378,v379,v380,v381,v383,v384,v385,v386,v387,v388,v389,v390,v391,v421)
block b19(v398:readbuf,v399:mutbuf,v400:mutbuf,v401:u64,v402:u64,v404:u64,v405:u64,v406:u64,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v412:u64,v418:bool)
  branch v418 b20(v398,v399,v400) b21(v398,v399,v400,v401,v402,v404,v405,v406,v407,v408,v409,v410,v411,v412)
block b20(v422:readbuf,v423:mutbuf,v424:mutbuf)
  v462:u64 = const() {"value":4294967295}
  ret(v462)
block b21(v442:readbuf,v443:mutbuf,v444:mutbuf,v445:u64,v446:u64,v448:u64,v449:u64,v450:u64,v451:u64,v452:u64,v453:u64,v454:u64,v455:u64,v456:u64)
  v463:u64 = const() {"value":1}
  v464:u64 = int.add.wrap(v455,v463)
  v465:u64 = const() {"value":16}
  v466:u64 = int.add.wrap(v456,v465)
  v467:u64 = const() {"value":24}
  v468:u64 = int.add.wrap(v451,v467)
  jump b6(v442,v443,v444,v445,v446,v448,v449,v450,v468,v452,v453,v454,v464,v466)
block b22(v475:readbuf,v476:mutbuf,v477:mutbuf)
  v507:u64 = const() {"value":4294967295}
  ret(v507)
block b23(v491:readbuf,v492:mutbuf,v493:mutbuf,v495:u64,v498:u64,v499:u64,v501:u64,v502:u64,v503:u64,v506:u64)
  v508:u64 = const() {"value":0}
  v509:u64 = const() {"value":72057649854544591}
  v510:usize = int.cast(v508) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v510,v509)
  v511:u64 = const() {"value":8}
  v512:u64 = const() {"value":1}
  v513:u64 = const() {"value":32}
  v514:u64 = int.shl.checked(v512,v513)
  v515:usize = int.cast(v511) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v515,v514)
  v516:u64 = const() {"value":16}
  v517:u64 = const() {"value":4}
  v518:u64 = const() {"value":280}
  v519:u64 = int.shl.checked(v518,v513)
  v520:u64 = bit.or(v517,v519)
  v521:usize = int.cast(v516) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v521,v520)
  v522:u64 = const() {"value":25}
  v523:u64 = const() {"value":152}
  v524:u64 = int.shl.checked(v523,v513)
  v525:u64 = bit.or(v522,v524)
  v526:usize = int.cast(v513) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v526,v525)
  v527:u64 = const() {"value":64}
  v528:usize = int.cast(v527) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v528,v495)
  v529:u64 = const() {"value":72}
  v530:u64 = const() {"value":320}
  v531:usize = int.cast(v529) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v531,v530)
  v532:u64 = const() {"value":80}
  v533:usize = int.cast(v532) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v533,v495)
  v534:u64 = const() {"value":88}
  v535:u64 = const() {"value":7}
  v536:u64 = int.shl.checked(v535,v513)
  v537:u64 = bit.or(v535,v536)
  v538:usize = int.cast(v534) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v538,v537)
  v539:u64 = const() {"value":96}
  v540:usize = int.cast(v539) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v540,v512)
  v541:u64 = const() {"value":104}
  v542:u64 = const() {"value":128060447022943}
  v543:usize = int.cast(v541) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v543,v542)
  v544:u64 = const() {"value":120}
  v545:u64 = const() {"value":92738097012575}
  v546:usize = int.cast(v544) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v546,v545)
  v547:u64 = const() {"value":144}
  v548:usize = int.cast(v547) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v548,v495)
  v549:u64 = int.shl.checked(v517,v513)
  v550:u64 = bit.or(v530,v549)
  v551:usize = int.cast(v523) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v551,v550)
  v552:u64 = const() {"value":160}
  v553:usize = int.cast(v552) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v553,v499)
  v554:u64 = const() {"value":168}
  v555:u64 = const() {"value":2147484672}
  v556:usize = int.cast(v554) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v556,v555)
  v557:u64 = const() {"value":184}
  v558:u64 = const() {"value":50}
  v559:u64 = const() {"value":24}
  v560:u64 = int.shl.checked(v559,v513)
  v561:u64 = bit.or(v558,v560)
  v562:usize = int.cast(v557) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v562,v561)
  v563:u64 = const() {"value":192}
  v564:u64 = const() {"value":3}
  v565:bool = compare.eq(v498,v564)
  v566:u64 = const() {"value":13}
  v567:u64 = const() {"value":48}
  v568:u64 = int.shl.checked(v566,v567)
  v569:u64 = bit.or(v512,v568)
  v570:u64 = const() {"value":2}
  v571:u64 = int.shl.checked(v516,v567)
  v572:u64 = bit.or(v570,v571)
  v573:u64 = select(v565,v569,v572)
  v574:usize = int.cast(v563) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v574,v573)
  v575:u64 = const() {"value":208}
  v576:u64 = int.shl.checked(v559,v513)
  v577:u64 = bit.or(v570,v576)
  v578:usize = int.cast(v575) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v578,v577)
  v579:u64 = const() {"value":216}
  v580:u64 = int.shl.checked(v502,v513)
  v581:u64 = bit.or(v499,v580)
  v582:usize = int.cast(v579) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v582,v581)
  v583:u64 = const() {"value":224}
  v584:u64 = int.sub.wrap(v506,v501)
  v585:u64 = int.shl.checked(v584,v513)
  v586:u64 = bit.or(v501,v585)
  v587:usize = int.cast(v583) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v587,v586)
  v588:u64 = const() {"value":232}
  v589:u64 = const() {"value":11}
  v590:u64 = int.shl.checked(v532,v513)
  v591:u64 = bit.or(v589,v590)
  v592:usize = int.cast(v588) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v592,v591)
  v593:u64 = const() {"value":240}
  v594:u64 = int.shl.checked(v503,v513)
  v595:usize = int.cast(v593) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v595,v594)
  v596:u64 = const() {"value":248}
  v597:u64 = int.sub.wrap(v502,v503)
  v598:u64 = int.shl.checked(v597,v513)
  v599:u64 = bit.or(v503,v598)
  v600:usize = int.cast(v596) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v600,v599)
  v601:u64 = const() {"value":256}
  v602:usize = int.cast(v601) {"mode":"wrap"}
  _ = buffer.store.u64.le(v492,v602,v502)
  ret(v506)
end
fn f7(v0:readbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":76}
  v5:u64 = int.add.wrap(v1,v4)
  v6:bool = compare.gt(v5,v2)
  branch v6 b1(v0) b2(v0,v1,v2,v3)
block b1(v7:readbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v11:readbuf,v12:u64,v13:u64,v14:u64)
  v16:u64 = const() {"value":64}
  v17:u64 = int.add.wrap(v12,v16)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u64 = buffer.load.u64.le(v11,v18)
  v20:u64 = const() {"value":4294967295}
  v21:u64 = bit.and(v19,v20)
  v22:u64 = const() {"value":2436891628}
  v23:u64 = const() {"value":10}
  v24:u64 = int.shl.checked(v14,v23)
  v25:u64 = bit.or(v22,v24)
  v26:bool = compare.ne(v21,v25)
  branch v26 b3(v11) b4(v11,v12,v13)
block b3(v27:readbuf)
  v35:u64 = const() {"value":0}
  ret(v35)
block b4(v31:readbuf,v32:u64,v33:u64)
  v36:u64 = const() {"value":0}
  jump b5(v31,v32,v33,v36)
block b5(v37:readbuf,v38:u64,v39:u64,v41:u64)
  v42:u64 = const() {"value":8}
  v43:bool = compare.lt(v41,v42)
  branch v43 b6(v37,v38,v39,v41) b7(v37,v38,v39)
block b6(v44:readbuf,v45:u64,v46:u64,v48:u64)
  v54:u64 = const() {"value":3544218624}
  v55:u64 = const() {"value":33}
  v56:u64 = int.mul.wrap(v55,v48)
  v57:u64 = int.add.wrap(v54,v56)
  v58:u64 = const() {"value":4177658848}
  v59:u64 = const() {"value":2049}
  v60:u64 = int.mul.wrap(v59,v48)
  v61:u64 = int.add.wrap(v58,v60)
  v62:u64 = const() {"value":68}
  v63:u64 = int.add.wrap(v45,v62)
  v64:u64 = const() {"value":8}
  v65:u64 = int.mul.wrap(v48,v64)
  v66:u64 = int.add.wrap(v63,v65)
  v67:usize = int.cast(v66) {"mode":"wrap"}
  v68:u64 = buffer.load.u64.le(v44,v67)
  v69:u64 = const() {"value":32}
  v70:u64 = int.shl.checked(v61,v69)
  v71:u64 = bit.or(v57,v70)
  v72:bool = compare.ne(v68,v71)
  branch v72 b8(v44) b9(v44,v45,v46,v48)
block b7(v49:readbuf,v50:u64,v51:u64)
  v90:u64 = const() {"value":68}
  v91:u64 = int.add.wrap(v50,v90)
  v92:u64 = const() {"value":0}
  jump b10(v49,v51,v91,v92)
block b8(v73:readbuf)
  v87:u64 = const() {"value":4294967295}
  ret(v87)
block b9(v80:readbuf,v81:u64,v82:u64,v84:u64)
  v88:u64 = const() {"value":1}
  v89:u64 = int.add.wrap(v84,v88)
  jump b5(v80,v81,v82,v89)
block b10(v93:readbuf,v95:u64,v99:u64,v100:u64)
  v101:u64 = const() {"value":8}
  v102:u64 = int.add.wrap(v99,v101)
  v103:bool = compare.le(v102,v95)
  branch v103 b11(v93,v95,v99,v100) b12(v93)
block b11(v104:readbuf,v106:u64,v110:u64,v111:u64)
  v120:u64 = const() {"value":3107979656}
  v121:u64 = const() {"value":2048}
  v122:u64 = int.mul.wrap(v121,v111)
  v123:u64 = int.add.wrap(v120,v122)
  v124:u64 = const() {"value":4177675240}
  v125:u64 = int.add.wrap(v124,v122)
  v126:u64 = const() {"value":64}
  v127:u64 = int.add.wrap(v110,v126)
  v128:usize = int.cast(v127) {"mode":"wrap"}
  v129:u64 = buffer.load.u64.le(v104,v128)
  v130:u64 = const() {"value":32}
  v131:u64 = int.shl.checked(v125,v130)
  v132:u64 = bit.or(v123,v131)
  v133:bool = compare.ne(v129,v132)
  branch v133 b13(v104,v110,v111) b14(v104,v106,v110,v111)
block b12(v112:readbuf)
  v165:u64 = const() {"value":4294967295}
  ret(v165)
block b13(v134:readbuf,v140:u64,v141:u64)
  v154:u64 = const() {"value":0}
  v155:bool = compare.eq(v141,v154)
  v156:u64 = const() {"value":120}
  v157:bool = compare.gt(v141,v156)
  v158:bool = bool.or(v155,v157)
  v159:u64 = const() {"value":4294967295}
  v160:u64 = select(v158,v159,v140)
  ret(v160)
block b14(v144:readbuf,v146:u64,v150:u64,v151:u64)
  v161:u64 = const() {"value":8}
  v162:u64 = int.add.wrap(v150,v161)
  v163:u64 = const() {"value":1}
  v164:u64 = int.add.wrap(v151,v163)
  jump b10(v144,v146,v162,v164)
end
fn f8(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":44}
  v4:u64 = int.add.wrap(v1,v3)
  v5:bool = compare.gt(v4,v2)
  branch v5 b1(v0) b2(v0,v1)
block b1(v6:readbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:readbuf,v10:u64)
  v13:u64 = const() {"value":72}
  v14:u64 = int.add.wrap(v10,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v9,v15)
  v17:u64 = const() {"value":17365886266171720702}
  v18:bool = compare.ne(v16,v17)
  branch v18 b3(v9) b4(v9,v10)
block b3(v19:readbuf)
  v25:u64 = const() {"value":0}
  ret(v25)
block b4(v22:readbuf,v23:u64)
  v26:u64 = const() {"value":80}
  v27:u64 = int.add.wrap(v23,v26)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u64 = buffer.load.u64.le(v22,v28)
  v30:u64 = const() {"value":10448425809227022241}
  v31:bool = compare.ne(v29,v30)
  branch v31 b5(v22) b6(v22,v23)
block b5(v32:readbuf)
  v38:u64 = const() {"value":0}
  ret(v38)
block b6(v35:readbuf,v36:u64)
  v39:u64 = const() {"value":88}
  v40:u64 = int.add.wrap(v36,v39)
  v41:usize = int.cast(v40) {"mode":"wrap"}
  v42:u64 = buffer.load.u64.le(v35,v41)
  v43:u64 = const() {"value":10664523937231143915}
  v44:bool = compare.ne(v42,v43)
  branch v44 b7(v35) b8(v35,v36)
block b7(v45:readbuf)
  v51:u64 = const() {"value":0}
  ret(v51)
block b8(v48:readbuf,v49:u64)
  v52:u64 = const() {"value":96}
  v53:u64 = int.add.wrap(v49,v52)
  v54:usize = int.cast(v53) {"mode":"wrap"}
  v55:u64 = buffer.load.u64.le(v48,v54)
  v56:u64 = const() {"value":10470873531569669118}
  v57:bool = compare.ne(v55,v56)
  branch v57 b9(v48) b10(v48,v49)
block b9(v58:readbuf)
  v64:u64 = const() {"value":0}
  ret(v64)
block b10(v61:readbuf,v62:u64)
  v65:u64 = const() {"value":104}
  v66:u64 = int.add.wrap(v62,v65)
  v67:usize = int.cast(v66) {"mode":"wrap"}
  v68:u64 = buffer.load.u64.le(v61,v67)
  v69:u64 = const() {"value":4294967295}
  v70:u64 = bit.and(v68,v69)
  v71:u64 = const() {"value":3596551104}
  v72:bool = compare.eq(v70,v71)
  v73:u64 = const() {"value":1}
  v74:u64 = const() {"value":0}
  v75:u64 = select(v72,v73,v74)
  ret(v75)
end
