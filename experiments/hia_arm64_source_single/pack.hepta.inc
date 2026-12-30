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
  v40:u64 = const() {"value":8560}
  jump b7(v34,v35,v36,v39,v40,v39)
block b7(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64)
  v47:u64 = const() {"value":9}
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
  v301:u64 = const() {"value":65535}
  v302:u64 = int.add.wrap(v59,v301)
  v303:u64 = const() {"value":18446744073709486080}
  v304:u64 = bit.and(v302,v303)
  v305:usize = buffer.len(v55)
  v306:u64 = int.cast(v305) {"mode":"wrap"}
  v307:bool = compare.ne(v58,v306)
  branch v307 b31(v55,v56,v57,v59,v304,v307) b30(v55,v56,v57,v59,v304)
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
  v241:u64 = const() {"value":7}
  v242:bool = compare.eq(v232,v241)
  v243:u64 = const() {"value":5505024}
  v244:u64 = const() {"value":11796480}
  v245:u64 = select(v242,v243,v244)
  v246:bool = compare.ne(v240,v245)
  branch v246 b26(v227,v228,v229) b27(v227,v228,v229,v230,v231,v232,v233,v234)
block b26(v247:readbuf,v248:mutbuf,v249:mutbuf)
  v263:u64 = const() {"value":4294967295}
  v264:u32 = int.cast(v263) {"mode":"wrap"}
  ret(v264)
block b27(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64)
  v265:u64 = const() {"value":8192}
  v266:u64 = int.add.wrap(v258,v265)
  v267:usize = int.cast(v266) {"mode":"wrap"}
  v268:u64 = buffer.load.u64.le(v255,v267)
  v269:u64 = const() {"value":10448355523509058557}
  v270:bool = compare.ne(v268,v269)
  branch v270 b28(v255,v256,v257) b29(v255,v256,v257,v258,v259,v260,v261,v262)
block b28(v271:readbuf,v272:mutbuf,v273:mutbuf)
  v287:u64 = const() {"value":4294967295}
  v288:u32 = int.cast(v287) {"mode":"wrap"}
  ret(v288)
block b29(v279:readbuf,v280:mutbuf,v281:mutbuf,v282:u64,v283:u64,v284:u64,v285:u64,v286:u64)
  v289:u64 = const() {"value":8}
  v290:u64 = int.mul.wrap(v284,v289)
  v291:usize = int.cast(v290) {"mode":"wrap"}
  _ = buffer.store.u64.le(v281,v291,v283)
  v292:u64 = const() {"value":8192}
  v293:u64 = int.add.wrap(v282,v292)
  v294:u64 = int.sub.wrap(v285,v292)
  v295:u64 = call(v279,v280,v293,v283,v294) {"function":"f1"}
  v296:u64 = int.add.wrap(v283,v285)
  v297:u64 = int.sub.wrap(v296,v292)
  v298:u64 = int.add.wrap(v282,v286)
  v299:u64 = const() {"value":1}
  v300:u64 = int.add.wrap(v284,v299)
  jump b7(v279,v280,v281,v298,v297,v300)
block b30(v308:readbuf,v309:mutbuf,v310:mutbuf,v312:u64,v314:u64)
  v324:u64 = const() {"value":3145728}
  v325:bool = compare.gt(v314,v324)
  jump b31(v308,v309,v310,v312,v314,v325)
block b31(v316:readbuf,v317:mutbuf,v318:mutbuf,v320:u64,v322:u64,v323:bool)
  branch v323 b32(v316,v317,v318) b33(v316,v317,v318,v320,v322)
block b32(v326:readbuf,v327:mutbuf,v328:mutbuf)
  v340:u64 = const() {"value":4294967295}
  v341:u32 = int.cast(v340) {"mode":"wrap"}
  ret(v341)
block b33(v333:readbuf,v334:mutbuf,v335:mutbuf,v337:u64,v339:u64)
  v342:u64 = const() {"value":0}
  v343:u64 = const() {"value":8192}
  v344:u64 = call(v333,v334,v342,v342,v343) {"function":"f1"}
  v345:u64 = const() {"value":24}
  v346:u64 = const() {"value":2097392}
  v347:usize = int.cast(v345) {"mode":"wrap"}
  _ = buffer.store.u64.le(v334,v347,v346)
  v348:u64 = const() {"value":80}
  v349:u64 = const() {"value":2097152}
  v350:usize = int.cast(v348) {"mode":"wrap"}
  _ = buffer.store.u64.le(v334,v350,v349)
  v351:u64 = const() {"value":88}
  v352:usize = int.cast(v351) {"mode":"wrap"}
  _ = buffer.store.u64.le(v334,v352,v349)
  v353:u64 = const() {"value":96}
  v354:usize = int.cast(v353) {"mode":"wrap"}
  _ = buffer.store.u64.le(v334,v354,v337)
  v355:u64 = const() {"value":104}
  v356:usize = int.cast(v355) {"mode":"wrap"}
  _ = buffer.store.u64.le(v334,v356,v337)
  v357:u64 = const() {"value":128}
  v358:usize = int.cast(v357) {"mode":"wrap"}
  _ = buffer.store.u64.le(v334,v358,v339)
  v359:u64 = const() {"value":160}
  v360:u64 = const() {"value":14024704}
  v361:usize = int.cast(v359) {"mode":"wrap"}
  _ = buffer.store.u64.le(v334,v361,v360)
  v362:u64 = const() {"value":1384}
  v363:u64 = const() {"value":9}
  v364:u64 = call(v334,v362,v363) {"function":"f2"}
  v365:bool = compare.eq(v364,v342)
  branch v365 b35(v333,v334,v335,v339,v365) b34(v333,v334,v335,v339)
block b34(v366:readbuf,v367:mutbuf,v368:mutbuf,v372:u64)
  v382:u64 = const() {"value":2656}
  v383:u64 = const() {"value":25}
  v384:u64 = call(v367,v382,v383) {"function":"f2"}
  v385:u64 = const() {"value":0}
  v386:bool = compare.eq(v384,v385)
  jump b35(v366,v367,v368,v372,v386)
block b35(v374:readbuf,v375:mutbuf,v376:mutbuf,v380:u64,v381:bool)
  branch v381 b37(v374,v375,v376,v380,v381) b36(v374,v375,v376,v380)
block b36(v387:readbuf,v388:mutbuf,v389:mutbuf,v393:u64)
  v403:u64 = const() {"value":2664}
  v404:u64 = const() {"value":9}
  v405:u64 = call(v388,v403,v404) {"function":"f2"}
  v406:u64 = const() {"value":0}
  v407:bool = compare.eq(v405,v406)
  jump b37(v387,v388,v389,v393,v407)
block b37(v395:readbuf,v396:mutbuf,v397:mutbuf,v401:u64,v402:bool)
  branch v402 b38(v395,v396,v397) b39(v395,v396,v397,v401)
block b38(v408:readbuf,v409:mutbuf,v410:mutbuf)
  v422:u64 = const() {"value":4294967295}
  v423:u32 = int.cast(v422) {"mode":"wrap"}
  ret(v423)
block b39(v415:readbuf,v416:mutbuf,v417:mutbuf,v421:u64)
  v424:u64 = call(v416,v417) {"function":"f5"}
  v425:u32 = int.cast(v421) {"mode":"wrap"}
  ret(v425)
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
  v18:u64 = const() {"value":1895830559}
  v19:u64 = call(v0,v17,v18) {"function":"f3"}
  v20:u64 = const() {"value":8216}
  v21:u64 = const() {"value":1409288160}
  v22:u64 = call(v0,v20,v21) {"function":"f3"}
  v23:u64 = const() {"value":8220}
  v24:u64 = const() {"value":1895829535}
  v25:u64 = call(v0,v23,v24) {"function":"f3"}
  v26:u64 = const() {"value":8224}
  v27:u64 = const() {"value":1409287680}
  v28:u64 = call(v0,v26,v27) {"function":"f3"}
  v29:u64 = const() {"value":8228}
  v30:u64 = const() {"value":1895826463}
  v31:u64 = call(v0,v29,v30) {"function":"f3"}
  v32:u64 = const() {"value":8232}
  v33:u64 = const() {"value":1409286880}
  v34:u64 = call(v0,v32,v33) {"function":"f3"}
  v35:u64 = const() {"value":8236}
  v36:u64 = const() {"value":1895827487}
  v37:u64 = call(v0,v35,v36) {"function":"f3"}
  v38:u64 = const() {"value":8240}
  v39:u64 = const() {"value":1409286240}
  v40:u64 = call(v0,v38,v39) {"function":"f3"}
  v41:u64 = const() {"value":8244}
  v42:u64 = const() {"value":1895828511}
  v43:u64 = call(v0,v41,v42) {"function":"f3"}
  v44:u64 = const() {"value":8248}
  v45:u64 = const() {"value":1409288385}
  v46:u64 = call(v0,v44,v45) {"function":"f3"}
  v47:u64 = const() {"value":8252}
  v48:u64 = const() {"value":704644070}
  v49:u64 = call(v0,v47,v48) {"function":"f3"}
  v50:u64 = const() {"value":8256}
  v51:u64 = const() {"value":2839611360}
  v52:u64 = call(v0,v50,v51) {"function":"f3"}
  v53:u64 = const() {"value":8260}
  v54:u64 = const() {"value":3533709442}
  v55:u64 = call(v0,v53,v54) {"function":"f3"}
  v56:u64 = const() {"value":8264}
  v57:u64 = const() {"value":3533701635}
  v58:u64 = call(v0,v56,v57) {"function":"f3"}
  v59:u64 = const() {"value":8268}
  v60:u64 = const() {"value":2839746532}
  v61:u64 = call(v0,v59,v60) {"function":"f3"}
  v62:u64 = const() {"value":8272}
  v63:u64 = const() {"value":1895827679}
  v64:u64 = call(v0,v62,v63) {"function":"f3"}
  v65:u64 = const() {"value":8276}
  v66:u64 = const() {"value":1409286241}
  v67:u64 = call(v0,v65,v66) {"function":"f3"}
  v68:u64 = const() {"value":8280}
  v69:u64 = const() {"value":1}
  v70:u64 = call(v0,v1,v68,v69) {"function":"f4"}
  v71:u64 = const() {"value":8284}
  v72:u64 = const() {"value":335544322}
  v73:u64 = call(v0,v71,v72) {"function":"f3"}
  v74:u64 = const() {"value":8288}
  v75:u64 = const() {"value":2}
  v76:u64 = call(v0,v1,v74,v75) {"function":"f4"}
  v77:u64 = const() {"value":8292}
  v78:u64 = const() {"value":872417120}
  v79:u64 = call(v0,v77,v78) {"function":"f3"}
  v80:u64 = const() {"value":8296}
  v81:u64 = const() {"value":1900085279}
  v82:u64 = call(v0,v80,v81) {"function":"f3"}
  v83:u64 = const() {"value":8300}
  v84:u64 = const() {"value":1409287976}
  v85:u64 = call(v0,v83,v84) {"function":"f3"}
  v86:u64 = const() {"value":8304}
  v87:u64 = const() {"value":704644065}
  v88:u64 = call(v0,v86,v87) {"function":"f3"}
  v89:u64 = const() {"value":8308}
  v90:u64 = const() {"value":3533709440}
  v91:u64 = call(v0,v89,v90) {"function":"f3"}
  v92:u64 = const() {"value":8312}
  v93:u64 = call(v0,v92,v6) {"function":"f3"}
  v94:u64 = const() {"value":8316}
  v95:u64 = const() {"value":4181728233}
  v96:u64 = call(v0,v94,v95) {"function":"f3"}
  v97:u64 = const() {"value":8320}
  v98:u64 = const() {"value":2483028023}
  v99:u64 = call(v0,v97,v98) {"function":"f3"}
  v100:u64 = const() {"value":8324}
  v101:u64 = call(v0,v100,v51) {"function":"f3"}
  v102:u64 = const() {"value":8328}
  v103:u64 = const() {"value":2839678946}
  v104:u64 = call(v0,v102,v103) {"function":"f3"}
  v105:u64 = const() {"value":8332}
  v106:u64 = call(v0,v105,v60) {"function":"f3"}
  v107:u64 = const() {"value":8336}
  v108:u64 = const() {"value":3}
  v109:u64 = call(v0,v1,v107,v108) {"function":"f4"}
  v110:u64 = const() {"value":8340}
  v111:u64 = const() {"value":889193952}
  v112:u64 = call(v0,v110,v111) {"function":"f3"}
  v113:u64 = const() {"value":8344}
  v114:u64 = const() {"value":4181726185}
  v115:u64 = call(v0,v113,v114) {"function":"f3"}
  v116:u64 = const() {"value":8348}
  v117:u64 = const() {"value":2483028016}
  v118:u64 = call(v0,v116,v117) {"function":"f3"}
  v119:u64 = const() {"value":8352}
  v120:u64 = call(v0,v119,v95) {"function":"f3"}
  v121:u64 = const() {"value":8356}
  v122:u64 = const() {"value":2483028014}
  v123:u64 = call(v0,v121,v122) {"function":"f3"}
  v124:u64 = const() {"value":8360}
  v125:u64 = call(v0,v124,v51) {"function":"f3"}
  v126:u64 = const() {"value":8364}
  v127:u64 = const() {"value":3533709986}
  v128:u64 = call(v0,v126,v127) {"function":"f3"}
  v129:u64 = const() {"value":8368}
  v130:u64 = call(v0,v129,v57) {"function":"f3"}
  v131:u64 = const() {"value":8372}
  v132:u64 = call(v0,v131,v60) {"function":"f3"}
  v133:u64 = const() {"value":8376}
  v134:u64 = const() {"value":4}
  v135:u64 = call(v0,v1,v133,v134) {"function":"f4"}
  v136:u64 = const() {"value":8380}
  v137:u64 = const() {"value":872416416}
  v138:u64 = call(v0,v136,v137) {"function":"f3"}
  v139:u64 = const() {"value":8384}
  v140:u64 = const() {"value":3107986401}
  v141:u64 = call(v0,v139,v140) {"function":"f3"}
  v142:u64 = const() {"value":8388}
  v143:u64 = const() {"value":1795227679}
  v144:u64 = call(v0,v142,v143) {"function":"f3"}
  v145:u64 = const() {"value":8392}
  v146:u64 = const() {"value":1409287233}
  v147:u64 = call(v0,v145,v146) {"function":"f3"}
  v148:u64 = const() {"value":8396}
  v149:u64 = const() {"value":3533709984}
  v150:u64 = call(v0,v148,v149) {"function":"f3"}
  v151:u64 = const() {"value":8400}
  v152:u64 = call(v0,v151,v103) {"function":"f3"}
  v153:u64 = const() {"value":8404}
  v154:u64 = call(v0,v153,v60) {"function":"f3"}
  v155:u64 = const() {"value":8408}
  v156:u64 = const() {"value":5}
  v157:u64 = call(v0,v1,v155,v156) {"function":"f4"}
  v158:u64 = const() {"value":8412}
  v159:u64 = const() {"value":335544350}
  v160:u64 = call(v0,v158,v159) {"function":"f3"}
  v161:u64 = const() {"value":8416}
  v162:u64 = call(v0,v161,v51) {"function":"f3"}
  v163:u64 = const() {"value":8420}
  v164:u64 = call(v0,v163,v54) {"function":"f3"}
  v165:u64 = const() {"value":8424}
  v166:u64 = call(v0,v165,v57) {"function":"f3"}
  v167:u64 = const() {"value":8428}
  v168:u64 = call(v0,v167,v60) {"function":"f3"}
  v169:u64 = const() {"value":8432}
  v170:u64 = const() {"value":6}
  v171:u64 = call(v0,v1,v169,v170) {"function":"f4"}
  v172:u64 = const() {"value":8436}
  v173:u64 = const() {"value":872415968}
  v174:u64 = call(v0,v172,v173) {"function":"f3"}
  v175:u64 = const() {"value":8440}
  v176:u64 = call(v0,v175,v81) {"function":"f3"}
  v177:u64 = const() {"value":8444}
  v178:u64 = const() {"value":1409286824}
  v179:u64 = call(v0,v177,v178) {"function":"f3"}
  v180:u64 = const() {"value":8448}
  v181:u64 = call(v0,v180,v87) {"function":"f3"}
  v182:u64 = const() {"value":8452}
  v183:u64 = call(v0,v182,v90) {"function":"f3"}
  v184:u64 = const() {"value":8456}
  v185:u64 = call(v0,v184,v95) {"function":"f3"}
  v186:u64 = const() {"value":8460}
  v187:u64 = const() {"value":2483027988}
  v188:u64 = call(v0,v186,v187) {"function":"f3"}
  v189:u64 = const() {"value":8464}
  v190:u64 = const() {"value":402653168}
  v191:u64 = call(v0,v189,v190) {"function":"f3"}
  v192:u64 = const() {"value":8468}
  v193:u64 = call(v0,v192,v51) {"function":"f3"}
  v194:u64 = const() {"value":8472}
  v195:u64 = call(v0,v194,v54) {"function":"f3"}
  v196:u64 = const() {"value":8476}
  v197:u64 = call(v0,v196,v57) {"function":"f3"}
  v198:u64 = const() {"value":8480}
  v199:u64 = call(v0,v198,v60) {"function":"f3"}
  v200:u64 = const() {"value":8484}
  v201:u64 = const() {"value":2852324325}
  v202:u64 = call(v0,v200,v201) {"function":"f3"}
  v203:u64 = const() {"value":8488}
  v204:u64 = const() {"value":7}
  v205:u64 = call(v0,v1,v203,v204) {"function":"f4"}
  v206:u64 = const() {"value":8492}
  v207:u64 = const() {"value":872415520}
  v208:u64 = call(v0,v206,v207) {"function":"f3"}
  v209:u64 = const() {"value":8496}
  v210:u64 = const() {"value":1900281887}
  v211:u64 = call(v0,v209,v210) {"function":"f3"}
  v212:u64 = const() {"value":8500}
  v213:u64 = const() {"value":1409286376}
  v214:u64 = call(v0,v212,v213) {"function":"f3"}
  v215:u64 = const() {"value":8504}
  v216:u64 = const() {"value":704644069}
  v217:u64 = call(v0,v215,v216) {"function":"f3"}
  v218:u64 = const() {"value":8508}
  v219:u64 = const() {"value":3533709444}
  v220:u64 = call(v0,v218,v219) {"function":"f3"}
  v221:u64 = const() {"value":8512}
  v222:u64 = call(v0,v221,v51) {"function":"f3"}
  v223:u64 = const() {"value":8516}
  v224:u64 = call(v0,v223,v103) {"function":"f3"}
  v225:u64 = const() {"value":8520}
  v226:u64 = const() {"value":8}
  v227:u64 = call(v0,v1,v225,v226) {"function":"f4"}
  v228:u64 = const() {"value":8524}
  v229:u64 = call(v0,v228,v72) {"function":"f3"}
  v230:u64 = const() {"value":8528}
  v231:u64 = const() {"value":310378528}
  v232:u64 = call(v0,v230,v231) {"function":"f3"}
  v233:u64 = const() {"value":8532}
  v234:u64 = const() {"value":2831449085}
  v235:u64 = call(v0,v233,v234) {"function":"f3"}
  v236:u64 = const() {"value":8536}
  v237:u64 = const() {"value":3596551104}
  v238:u64 = call(v0,v236,v237) {"function":"f3"}
  v239:u64 = const() {"value":8540}
  v240:u64 = const() {"value":3533703178}
  v241:u64 = call(v0,v239,v240) {"function":"f3"}
  v242:u64 = const() {"value":8544}
  v243:u64 = const() {"value":4160783679}
  v244:u64 = call(v0,v242,v243) {"function":"f3"}
  v245:u64 = const() {"value":8548}
  v246:u64 = const() {"value":4043317578}
  v247:u64 = call(v0,v245,v246) {"function":"f3"}
  v248:u64 = const() {"value":8552}
  v249:u64 = const() {"value":1426063297}
  v250:u64 = call(v0,v248,v249) {"function":"f3"}
  v251:u64 = const() {"value":8556}
  v252:u64 = call(v0,v251,v237) {"function":"f3"}
  ret(v69)
end
