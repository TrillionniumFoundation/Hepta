hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":3145728}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":4194304}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v21)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":4194304}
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
  v40:u64 = const() {"value":8432}
  jump b7(v34,v35,v36,v39,v40,v39)
block b7(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64)
  v47:u64 = const() {"value":6}
  v48:bool = compare.lt(v46,v47)
  branch v48 b8(v41,v42,v43,v44,v45,v46) b9(v41,v42,v43,v44,v45)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64,v53:u64,v54:u64)
  v61:usize = buffer.len(v49)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = int.sub.wrap(v62,v52)
  v64:u64 = const() {"value":8192}
  v65:bool = compare.lt(v63,v64)
  branch v65 b10(v49,v50,v51) b11(v49,v50,v51,v52,v53,v54)
block b9(v55:readbuf,v56:mutbuf,v57:mutbuf,v58:u64,v59:u64)
  v297:u64 = const() {"value":65535}
  v298:u64 = int.add.wrap(v59,v297)
  v299:u64 = const() {"value":18446744073709486080}
  v300:u64 = bit.and(v298,v299)
  v301:usize = buffer.len(v55)
  v302:u64 = int.cast(v301) {"mode":"wrap"}
  v303:bool = compare.ne(v58,v302)
  branch v303 b31(v55,v56,v57,v59,v300,v303) b30(v55,v56,v57,v59,v300)
block b10(v66:readbuf,v67:mutbuf,v68:mutbuf)
  v78:u64 = const() {"value":4294967295}
  v79:u32 = int.cast(v78) {"mode":"wrap"}
  ret(v79)
block b11(v72:readbuf,v73:mutbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64)
  v80:usize = int.cast(v75) {"mode":"wrap"}
  v81:u64 = buffer.load.u64.le(v72,v80)
  v82:u64 = const() {"value":282584257676671}
  v83:bool = compare.ne(v81,v82)
  branch v83 b13(v72,v73,v74,v75,v76,v77,v83) b12(v72,v73,v74,v75,v76,v77)
block b12(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64,v88:u64,v89:u64)
  v98:u64 = const() {"value":16}
  v99:u64 = int.add.wrap(v87,v98)
  v100:usize = int.cast(v99) {"mode":"wrap"}
  v101:u64 = buffer.load.u64.le(v84,v100)
  v102:u64 = const() {"value":4306960386}
  v103:bool = compare.ne(v101,v102)
  jump b13(v84,v85,v86,v87,v88,v89,v103)
block b13(v91:readbuf,v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:bool)
  branch v97 b14(v91,v92,v93) b15(v91,v92,v93,v94,v95,v96)
block b14(v104:readbuf,v105:mutbuf,v106:mutbuf)
  v116:u64 = const() {"value":4294967295}
  v117:u32 = int.cast(v116) {"mode":"wrap"}
  ret(v117)
block b15(v110:readbuf,v111:mutbuf,v112:mutbuf,v113:u64,v114:u64,v115:u64)
  v118:u64 = const() {"value":24}
  v119:u64 = int.add.wrap(v113,v118)
  v120:usize = int.cast(v119) {"mode":"wrap"}
  v121:u64 = buffer.load.u64.le(v110,v120)
  v122:u64 = const() {"value":4194544}
  v123:bool = compare.ne(v121,v122)
  branch v123 b17(v110,v111,v112,v113,v114,v115,v123) b16(v110,v111,v112,v113,v114,v115)
block b16(v124:readbuf,v125:mutbuf,v126:mutbuf,v127:u64,v128:u64,v129:u64)
  v138:u64 = const() {"value":80}
  v139:u64 = int.add.wrap(v127,v138)
  v140:usize = int.cast(v139) {"mode":"wrap"}
  v141:u64 = buffer.load.u64.le(v124,v140)
  v142:u64 = const() {"value":4194304}
  v143:bool = compare.ne(v141,v142)
  jump b17(v124,v125,v126,v127,v128,v129,v143)
block b17(v131:readbuf,v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:bool)
  branch v137 b18(v131,v132,v133) b19(v131,v132,v133,v134,v135,v136)
block b18(v144:readbuf,v145:mutbuf,v146:mutbuf)
  v156:u64 = const() {"value":4294967295}
  v157:u32 = int.cast(v156) {"mode":"wrap"}
  ret(v157)
block b19(v150:readbuf,v151:mutbuf,v152:mutbuf,v153:u64,v154:u64,v155:u64)
  v158:u64 = const() {"value":96}
  v159:u64 = int.add.wrap(v153,v158)
  v160:usize = int.cast(v159) {"mode":"wrap"}
  v161:u64 = buffer.load.u64.le(v150,v160)
  v162:u64 = const() {"value":8208}
  v163:bool = compare.lt(v161,v162)
  v164:u64 = const() {"value":794624}
  v165:bool = compare.gt(v161,v164)
  v166:bool = bool.or(v163,v165)
  v167:u64 = const() {"value":3}
  v168:u64 = bit.and(v161,v167)
  v169:u64 = const() {"value":0}
  v170:bool = compare.ne(v168,v169)
  v171:bool = bool.or(v166,v170)
  branch v171 b20(v150,v151,v152) b21(v150,v151,v152,v153,v154,v155,v161)
block b20(v172:readbuf,v173:mutbuf,v174:mutbuf)
  v186:u64 = const() {"value":4294967295}
  v187:u32 = int.cast(v186) {"mode":"wrap"}
  ret(v187)
block b21(v179:readbuf,v180:mutbuf,v181:mutbuf,v182:u64,v183:u64,v184:u64,v185:u64)
  v188:u64 = const() {"value":65535}
  v189:u64 = int.add.wrap(v185,v188)
  v190:u64 = const() {"value":18446744073709486080}
  v191:u64 = bit.and(v189,v190)
  v192:usize = buffer.len(v179)
  v193:u64 = int.cast(v192) {"mode":"wrap"}
  v194:u64 = int.sub.wrap(v193,v182)
  v195:bool = compare.gt(v191,v194)
  branch v195 b23(v179,v180,v181,v182,v183,v184,v185,v191,v195) b22(v179,v180,v181,v182,v183,v184,v185,v191)
block b22(v196:readbuf,v197:mutbuf,v198:mutbuf,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64)
  v214:u64 = const() {"value":128}
  v215:u64 = int.add.wrap(v199,v214)
  v216:usize = int.cast(v215) {"mode":"wrap"}
  v217:u64 = buffer.load.u64.le(v196,v216)
  v218:bool = compare.ne(v217,v203)
  jump b23(v196,v197,v198,v199,v200,v201,v202,v203,v218)
block b23(v205:readbuf,v206:mutbuf,v207:mutbuf,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:bool)
  branch v213 b24(v205,v206,v207) b25(v205,v206,v207,v208,v209,v210,v211,v212)
block b24(v219:readbuf,v220:mutbuf,v221:mutbuf)
  v235:u64 = const() {"value":4294967295}
  v236:u32 = int.cast(v235) {"mode":"wrap"}
  ret(v236)
block b25(v227:readbuf,v228:mutbuf,v229:mutbuf,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64)
  v237:u64 = const() {"value":160}
  v238:u64 = int.add.wrap(v230,v237)
  v239:usize = int.cast(v238) {"mode":"wrap"}
  v240:u64 = buffer.load.u64.le(v227,v239)
  v241:u64 = const() {"value":11796480}
  v242:bool = compare.ne(v240,v241)
  branch v242 b26(v227,v228,v229) b27(v227,v228,v229,v230,v231,v232,v233,v234)
block b26(v243:readbuf,v244:mutbuf,v245:mutbuf)
  v259:u64 = const() {"value":4294967295}
  v260:u32 = int.cast(v259) {"mode":"wrap"}
  ret(v260)
block b27(v251:readbuf,v252:mutbuf,v253:mutbuf,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64)
  v261:u64 = const() {"value":8192}
  v262:u64 = int.add.wrap(v254,v261)
  v263:usize = int.cast(v262) {"mode":"wrap"}
  v264:u64 = buffer.load.u64.le(v251,v263)
  v265:u64 = const() {"value":10448355523509058557}
  v266:bool = compare.ne(v264,v265)
  branch v266 b28(v251,v252,v253) b29(v251,v252,v253,v254,v255,v256,v257,v258)
block b28(v267:readbuf,v268:mutbuf,v269:mutbuf)
  v283:u64 = const() {"value":4294967295}
  v284:u32 = int.cast(v283) {"mode":"wrap"}
  ret(v284)
block b29(v275:readbuf,v276:mutbuf,v277:mutbuf,v278:u64,v279:u64,v280:u64,v281:u64,v282:u64)
  v285:u64 = const() {"value":8}
  v286:u64 = int.mul.wrap(v280,v285)
  v287:usize = int.cast(v286) {"mode":"wrap"}
  _ = buffer.store.u64.le(v277,v287,v279)
  v288:u64 = const() {"value":8192}
  v289:u64 = int.add.wrap(v278,v288)
  v290:u64 = int.sub.wrap(v281,v288)
  v291:u64 = call(v275,v276,v289,v279,v290) {"function":"f1"}
  v292:u64 = int.add.wrap(v279,v281)
  v293:u64 = int.sub.wrap(v292,v288)
  v294:u64 = int.add.wrap(v278,v282)
  v295:u64 = const() {"value":1}
  v296:u64 = int.add.wrap(v280,v295)
  jump b7(v275,v276,v277,v294,v293,v296)
block b30(v304:readbuf,v305:mutbuf,v306:mutbuf,v308:u64,v310:u64)
  v320:u64 = const() {"value":3145728}
  v321:bool = compare.gt(v310,v320)
  jump b31(v304,v305,v306,v308,v310,v321)
block b31(v312:readbuf,v313:mutbuf,v314:mutbuf,v316:u64,v318:u64,v319:bool)
  branch v319 b32(v312,v313,v314) b33(v312,v313,v314,v316,v318)
block b32(v322:readbuf,v323:mutbuf,v324:mutbuf)
  v336:u64 = const() {"value":4294967295}
  v337:u32 = int.cast(v336) {"mode":"wrap"}
  ret(v337)
block b33(v329:readbuf,v330:mutbuf,v331:mutbuf,v333:u64,v335:u64)
  v338:u64 = const() {"value":0}
  v339:u64 = const() {"value":8192}
  v340:u64 = call(v329,v330,v338,v338,v339) {"function":"f1"}
  v341:u64 = const() {"value":24}
  v342:u64 = const() {"value":2097392}
  v343:usize = int.cast(v341) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v343,v342)
  v344:u64 = const() {"value":80}
  v345:u64 = const() {"value":2097152}
  v346:usize = int.cast(v344) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v346,v345)
  v347:u64 = const() {"value":88}
  v348:usize = int.cast(v347) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v348,v345)
  v349:u64 = const() {"value":96}
  v350:usize = int.cast(v349) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v350,v333)
  v351:u64 = const() {"value":104}
  v352:usize = int.cast(v351) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v352,v333)
  v353:u64 = const() {"value":128}
  v354:usize = int.cast(v353) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v354,v335)
  v355:u64 = const() {"value":160}
  v356:u64 = const() {"value":14024704}
  v357:usize = int.cast(v355) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v357,v356)
  v358:u64 = const() {"value":1384}
  v359:u64 = const() {"value":9}
  v360:u64 = call(v330,v358,v359) {"function":"f2"}
  v361:bool = compare.eq(v360,v338)
  branch v361 b35(v329,v330,v331,v335,v361) b34(v329,v330,v331,v335)
block b34(v362:readbuf,v363:mutbuf,v364:mutbuf,v368:u64)
  v378:u64 = const() {"value":2656}
  v379:u64 = const() {"value":25}
  v380:u64 = call(v363,v378,v379) {"function":"f2"}
  v381:u64 = const() {"value":0}
  v382:bool = compare.eq(v380,v381)
  jump b35(v362,v363,v364,v368,v382)
block b35(v370:readbuf,v371:mutbuf,v372:mutbuf,v376:u64,v377:bool)
  branch v377 b37(v370,v371,v372,v376,v377) b36(v370,v371,v372,v376)
block b36(v383:readbuf,v384:mutbuf,v385:mutbuf,v389:u64)
  v399:u64 = const() {"value":2664}
  v400:u64 = const() {"value":9}
  v401:u64 = call(v384,v399,v400) {"function":"f2"}
  v402:u64 = const() {"value":0}
  v403:bool = compare.eq(v401,v402)
  jump b37(v383,v384,v385,v389,v403)
block b37(v391:readbuf,v392:mutbuf,v393:mutbuf,v397:u64,v398:bool)
  branch v398 b38(v391,v392,v393) b39(v391,v392,v393,v397)
block b38(v404:readbuf,v405:mutbuf,v406:mutbuf)
  v418:u64 = const() {"value":4294967295}
  v419:u32 = int.cast(v418) {"mode":"wrap"}
  ret(v419)
block b39(v411:readbuf,v412:mutbuf,v413:mutbuf,v417:u64)
  v420:u64 = call(v412,v413) {"function":"f5"}
  v421:u32 = int.cast(v417) {"mode":"wrap"}
  ret(v421)
end
fn f1(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:readbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v11,v12)
  v14:bool = compare.le(v13,v10)
  branch v14 b2(v6,v7,v8,v9,v10,v11) b4(v6,v7,v8,v9,v10,v11)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = int.add.wrap(v18,v20)
  v28:u64 = int.add.wrap(v17,v20)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u64 = buffer.load.u64.le(v15,v29)
  v31:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v16,v31,v30)
  v32:u64 = const() {"value":8}
  v33:u64 = int.add.wrap(v20,v32)
  jump b1(v15,v16,v17,v18,v19,v33)
block b4(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v40:bool = compare.lt(v39,v38)
  branch v40 b5(v34,v35,v36,v37,v38,v39) b6(v34,v35)
block b5(v41:readbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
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
block b6(v47:readbuf,v48:mutbuf)
  v62:u64 = const() {"value":1}
  ret(v62)
end
fn f2(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":4294967295}
  v6:u64 = bit.and(v4,v5)
  v7:u64 = const() {"value":4070574080}
  v8:u64 = int.add.wrap(v7,v2)
  v9:bool = compare.ne(v6,v8)
  branch v9 b1(v0) b2(v0,v1,v2)
block b1(v10:mutbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v13:mutbuf,v14:u64,v15:u64)
  v17:u64 = const() {"value":4070573056}
  v18:u64 = int.add.wrap(v17,v15)
  v19:u64 = call(v13,v14,v18) {"function":"f3"}
  v20:u64 = const() {"value":1}
  ret(v20)
end
fn f3(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f4(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":2483027968}
  v5:u64 = const() {"value":8}
  v6:u64 = int.mul.wrap(v3,v5)
  v7:usize = int.cast(v6) {"mode":"wrap"}
  v8:u64 = buffer.load.u64.le(v1,v7)
  v9:u64 = int.sub.wrap(v8,v2)
  v10:u64 = const() {"value":2}
  v11:u64 = int.shr.checked(v9,v10)
  v12:u64 = bit.or(v4,v11)
  v13:u64 = call(v0,v2,v12) {"function":"f3"}
  ret(v13)
end
fn f5(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":8192}
  v3:u64 = const() {"value":2847702013}
  v4:u64 = call(v0,v2,v3) {"function":"f3"}
  v5:u64 = const() {"value":8196}
  v6:u64 = const() {"value":2835417056}
  v7:u64 = call(v0,v5,v6) {"function":"f3"}
  v8:u64 = const() {"value":8200}
  v9:u64 = const() {"value":2835484642}
  v10:u64 = call(v0,v8,v9) {"function":"f3"}
  v11:u64 = const() {"value":8204}
  v12:u64 = const() {"value":2835552228}
  v13:u64 = call(v0,v11,v12) {"function":"f3"}
  v14:u64 = const() {"value":8208}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v0,v1,v14,v15) {"function":"f4"}
  v17:u64 = const() {"value":8212}
  v18:u64 = const() {"value":1895826463}
  v19:u64 = call(v0,v17,v18) {"function":"f3"}
  v20:u64 = const() {"value":8216}
  v21:u64 = const() {"value":1409286880}
  v22:u64 = call(v0,v20,v21) {"function":"f3"}
  v23:u64 = const() {"value":8220}
  v24:u64 = const() {"value":1895827487}
  v25:u64 = call(v0,v23,v24) {"function":"f3"}
  v26:u64 = const() {"value":8224}
  v27:u64 = const() {"value":1409286240}
  v28:u64 = call(v0,v26,v27) {"function":"f3"}
  v29:u64 = const() {"value":8228}
  v30:u64 = const() {"value":1895828511}
  v31:u64 = call(v0,v29,v30) {"function":"f3"}
  v32:u64 = const() {"value":8232}
  v33:u64 = const() {"value":1409287489}
  v34:u64 = call(v0,v32,v33) {"function":"f3"}
  v35:u64 = const() {"value":8236}
  v36:u64 = const() {"value":704644070}
  v37:u64 = call(v0,v35,v36) {"function":"f3"}
  v38:u64 = const() {"value":8240}
  v39:u64 = const() {"value":2839611360}
  v40:u64 = call(v0,v38,v39) {"function":"f3"}
  v41:u64 = const() {"value":8244}
  v42:u64 = const() {"value":3533709442}
  v43:u64 = call(v0,v41,v42) {"function":"f3"}
  v44:u64 = const() {"value":8248}
  v45:u64 = const() {"value":3533701635}
  v46:u64 = call(v0,v44,v45) {"function":"f3"}
  v47:u64 = const() {"value":8252}
  v48:u64 = const() {"value":2839746532}
  v49:u64 = call(v0,v47,v48) {"function":"f3"}
  v50:u64 = const() {"value":8256}
  v51:u64 = const() {"value":1895827679}
  v52:u64 = call(v0,v50,v51) {"function":"f3"}
  v53:u64 = const() {"value":8260}
  v54:u64 = const() {"value":1409286241}
  v55:u64 = call(v0,v53,v54) {"function":"f3"}
  v56:u64 = const() {"value":8264}
  v57:u64 = const() {"value":1}
  v58:u64 = call(v0,v1,v56,v57) {"function":"f4"}
  v59:u64 = const() {"value":8268}
  v60:u64 = const() {"value":335544322}
  v61:u64 = call(v0,v59,v60) {"function":"f3"}
  v62:u64 = const() {"value":8272}
  v63:u64 = const() {"value":2}
  v64:u64 = call(v0,v1,v62,v63) {"function":"f4"}
  v65:u64 = const() {"value":8276}
  v66:u64 = const() {"value":872416224}
  v67:u64 = call(v0,v65,v66) {"function":"f3"}
  v68:u64 = const() {"value":8280}
  v69:u64 = const() {"value":1900085279}
  v70:u64 = call(v0,v68,v69) {"function":"f3"}
  v71:u64 = const() {"value":8284}
  v72:u64 = const() {"value":1409287080}
  v73:u64 = call(v0,v71,v72) {"function":"f3"}
  v74:u64 = const() {"value":8288}
  v75:u64 = const() {"value":704644065}
  v76:u64 = call(v0,v74,v75) {"function":"f3"}
  v77:u64 = const() {"value":8292}
  v78:u64 = const() {"value":3533709440}
  v79:u64 = call(v0,v77,v78) {"function":"f3"}
  v80:u64 = const() {"value":8296}
  v81:u64 = call(v0,v80,v6) {"function":"f3"}
  v82:u64 = const() {"value":8300}
  v83:u64 = const() {"value":4181728233}
  v84:u64 = call(v0,v82,v83) {"function":"f3"}
  v85:u64 = const() {"value":8304}
  v86:u64 = const() {"value":2483027995}
  v87:u64 = call(v0,v85,v86) {"function":"f3"}
  v88:u64 = const() {"value":8308}
  v89:u64 = call(v0,v88,v39) {"function":"f3"}
  v90:u64 = const() {"value":8312}
  v91:u64 = const() {"value":2839678946}
  v92:u64 = call(v0,v90,v91) {"function":"f3"}
  v93:u64 = const() {"value":8316}
  v94:u64 = call(v0,v93,v48) {"function":"f3"}
  v95:u64 = const() {"value":8320}
  v96:u64 = const() {"value":3}
  v97:u64 = call(v0,v1,v95,v96) {"function":"f4"}
  v98:u64 = const() {"value":8324}
  v99:u64 = const() {"value":889193056}
  v100:u64 = call(v0,v98,v99) {"function":"f3"}
  v101:u64 = const() {"value":8328}
  v102:u64 = const() {"value":4181726185}
  v103:u64 = call(v0,v101,v102) {"function":"f3"}
  v104:u64 = const() {"value":8332}
  v105:u64 = const() {"value":2483027988}
  v106:u64 = call(v0,v104,v105) {"function":"f3"}
  v107:u64 = const() {"value":8336}
  v108:u64 = call(v0,v107,v83) {"function":"f3"}
  v109:u64 = const() {"value":8340}
  v110:u64 = const() {"value":2483027986}
  v111:u64 = call(v0,v109,v110) {"function":"f3"}
  v112:u64 = const() {"value":8344}
  v113:u64 = call(v0,v112,v39) {"function":"f3"}
  v114:u64 = const() {"value":8348}
  v115:u64 = const() {"value":3533709986}
  v116:u64 = call(v0,v114,v115) {"function":"f3"}
  v117:u64 = const() {"value":8352}
  v118:u64 = call(v0,v117,v45) {"function":"f3"}
  v119:u64 = const() {"value":8356}
  v120:u64 = call(v0,v119,v48) {"function":"f3"}
  v121:u64 = const() {"value":8360}
  v122:u64 = const() {"value":4}
  v123:u64 = call(v0,v1,v121,v122) {"function":"f4"}
  v124:u64 = const() {"value":8364}
  v125:u64 = const() {"value":872415520}
  v126:u64 = call(v0,v124,v125) {"function":"f3"}
  v127:u64 = const() {"value":8368}
  v128:u64 = const() {"value":3107986401}
  v129:u64 = call(v0,v127,v128) {"function":"f3"}
  v130:u64 = const() {"value":8372}
  v131:u64 = const() {"value":1795227679}
  v132:u64 = call(v0,v130,v131) {"function":"f3"}
  v133:u64 = const() {"value":8376}
  v134:u64 = const() {"value":1409286337}
  v135:u64 = call(v0,v133,v134) {"function":"f3"}
  v136:u64 = const() {"value":8380}
  v137:u64 = const() {"value":3533709984}
  v138:u64 = call(v0,v136,v137) {"function":"f3"}
  v139:u64 = const() {"value":8384}
  v140:u64 = call(v0,v139,v91) {"function":"f3"}
  v141:u64 = const() {"value":8388}
  v142:u64 = call(v0,v141,v48) {"function":"f3"}
  v143:u64 = const() {"value":8392}
  v144:u64 = const() {"value":5}
  v145:u64 = call(v0,v1,v143,v144) {"function":"f4"}
  v146:u64 = const() {"value":8396}
  v147:u64 = call(v0,v146,v60) {"function":"f3"}
  v148:u64 = const() {"value":8400}
  v149:u64 = const() {"value":310378528}
  v150:u64 = call(v0,v148,v149) {"function":"f3"}
  v151:u64 = const() {"value":8404}
  v152:u64 = const() {"value":2831449085}
  v153:u64 = call(v0,v151,v152) {"function":"f3"}
  v154:u64 = const() {"value":8408}
  v155:u64 = const() {"value":3596551104}
  v156:u64 = call(v0,v154,v155) {"function":"f3"}
  v157:u64 = const() {"value":8412}
  v158:u64 = const() {"value":3533703178}
  v159:u64 = call(v0,v157,v158) {"function":"f3"}
  v160:u64 = const() {"value":8416}
  v161:u64 = const() {"value":4160783679}
  v162:u64 = call(v0,v160,v161) {"function":"f3"}
  v163:u64 = const() {"value":8420}
  v164:u64 = const() {"value":4043317578}
  v165:u64 = call(v0,v163,v164) {"function":"f3"}
  v166:u64 = const() {"value":8424}
  v167:u64 = const() {"value":1426063297}
  v168:u64 = call(v0,v166,v167) {"function":"f3"}
  v169:u64 = const() {"value":8428}
  v170:u64 = call(v0,v169,v155) {"function":"f3"}
  ret(v57)
end
