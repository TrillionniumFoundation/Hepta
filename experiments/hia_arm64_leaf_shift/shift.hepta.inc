hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":36}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":4128}
  v18:bool = compare.gt(v10,v17)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64)
  v29:usize = buffer.len(v20)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":4096}
  v32:bool = compare.lt(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b5(v24,v25,v26) b6(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v41:u64 = const() {"value":4294967295}
  v42:u32 = int.cast(v41) {"mode":"wrap"}
  ret(v42)
block b6(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64)
  v43:u64 = call(v37) {"function":"f4"}
  v44:u64 = const() {"value":0}
  v45:bool = compare.eq(v43,v44)
  branch v45 b7(v37,v38,v39) b8(v37,v38,v39,v40,v43)
block b7(v46:readbuf,v47:mutbuf,v48:mutbuf)
  v56:u64 = const() {"value":4294967295}
  v57:u32 = int.cast(v56) {"mode":"wrap"}
  ret(v57)
block b8(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64,v55:u64)
  v58:u64 = const() {"value":255}
  v59:u64 = bit.and(v55,v58)
  v60:u64 = const() {"value":8}
  v61:u64 = int.shr.checked(v55,v60)
  v62:u64 = const() {"value":17}
  v63:u64 = int.add.wrap(v59,v62)
  v64:bool = compare.lt(v54,v63)
  v65:u64 = const() {"value":4096}
  v66:u64 = int.add.wrap(v59,v65)
  v67:bool = compare.gt(v54,v66)
  v68:bool = bool.or(v64,v67)
  branch v68 b9(v51,v52,v53) b10(v51,v52,v53,v54,v59,v61)
block b9(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v83:u64 = const() {"value":4294967295}
  v84:u32 = int.cast(v83) {"mode":"wrap"}
  ret(v84)
block b10(v76:readbuf,v77:mutbuf,v78:mutbuf,v79:u64,v81:u64,v82:u64)
  v85:usize = int.cast(v81) {"mode":"wrap"}
  v86:u64 = buffer.load.u64.le(v76,v85)
  v87:u64 = const() {"value":3616468863836834120}
  v88:bool = compare.ne(v86,v87)
  branch v88 b12(v76,v77,v78,v79,v81,v82,v88) b11(v76,v77,v78,v79,v81,v82)
block b11(v89:readbuf,v90:mutbuf,v91:mutbuf,v92:u64,v94:u64,v95:u64)
  v105:u64 = const() {"value":8}
  v106:u64 = int.add.wrap(v94,v105)
  v107:usize = int.cast(v106) {"mode":"wrap"}
  v108:u8 = buffer.load(v89,v107)
  v109:u64 = int.cast(v108) {"mode":"wrap"}
  v110:u64 = const() {"value":32}
  v111:bool = compare.ne(v109,v110)
  jump b12(v89,v90,v91,v92,v94,v95,v111)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v102:u64,v103:u64,v104:bool)
  branch v104 b14(v97,v98,v99,v100,v102,v103,v104) b13(v97,v98,v99,v100,v102,v103)
block b13(v112:readbuf,v113:mutbuf,v114:mutbuf,v115:u64,v117:u64,v118:u64)
  v128:u64 = const() {"value":10}
  v129:u64 = int.add.wrap(v117,v128)
  v130:usize = int.cast(v129) {"mode":"wrap"}
  v131:u8 = buffer.load(v112,v130)
  v132:u64 = int.cast(v131) {"mode":"wrap"}
  v133:u64 = const() {"value":32}
  v134:bool = compare.ne(v132,v133)
  jump b14(v112,v113,v114,v115,v117,v118,v134)
block b14(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:u64,v125:u64,v126:u64,v127:bool)
  branch v127 b15(v120,v121,v122) b16(v120,v121,v122,v123,v125,v126)
block b15(v135:readbuf,v136:mutbuf,v137:mutbuf)
  v149:u64 = const() {"value":4294967295}
  v150:u32 = int.cast(v149) {"mode":"wrap"}
  ret(v150)
block b16(v142:readbuf,v143:mutbuf,v144:mutbuf,v145:u64,v147:u64,v148:u64)
  v151:u64 = const() {"value":9}
  v152:u64 = int.add.wrap(v147,v151)
  v153:usize = int.cast(v152) {"mode":"wrap"}
  v154:u8 = buffer.load(v142,v153)
  v155:u64 = int.cast(v154) {"mode":"wrap"}
  v156:u64 = const() {"value":49}
  v157:bool = compare.lt(v155,v156)
  v158:u64 = const() {"value":54}
  v159:bool = compare.gt(v155,v158)
  v160:bool = bool.or(v157,v159)
  branch v160 b17(v142,v143,v144) b18(v142,v143,v144,v145,v147,v148,v155)
block b17(v161:readbuf,v162:mutbuf,v163:mutbuf)
  v177:u64 = const() {"value":4294967295}
  v178:u32 = int.cast(v177) {"mode":"wrap"}
  ret(v178)
block b18(v169:readbuf,v170:mutbuf,v171:mutbuf,v172:u64,v174:u64,v175:u64,v176:u64)
  v179:u64 = const() {"value":11}
  v180:u64 = int.add.wrap(v174,v179)
  jump b19(v169,v170,v171,v172,v174,v175,v176,v180)
block b19(v181:readbuf,v182:mutbuf,v183:mutbuf,v184:u64,v186:u64,v187:u64,v188:u64,v189:u64)
  v190:bool = compare.lt(v189,v184)
  branch v190 b20(v181,v182,v183,v184,v186,v187,v188,v189) b21(v181,v182,v183,v184,v186,v187,v188,v189,v190)
block b20(v191:readbuf,v192:mutbuf,v193:mutbuf,v194:u64,v196:u64,v197:u64,v198:u64,v199:u64)
  v211:usize = int.cast(v199) {"mode":"wrap"}
  v212:u8 = buffer.load(v191,v211)
  v213:u64 = int.cast(v212) {"mode":"wrap"}
  v214:u64 = const() {"value":10}
  v215:bool = compare.ne(v213,v214)
  jump b21(v191,v192,v193,v194,v196,v197,v198,v199,v215)
block b21(v201:readbuf,v202:mutbuf,v203:mutbuf,v204:u64,v206:u64,v207:u64,v208:u64,v209:u64,v210:bool)
  branch v210 b22(v201,v202,v203,v204,v206,v207,v208,v209) b23(v201,v202,v203,v204,v206,v207,v208,v209)
block b22(v216:readbuf,v217:mutbuf,v218:mutbuf,v219:u64,v221:u64,v222:u64,v223:u64,v224:u64)
  v234:usize = int.cast(v224) {"mode":"wrap"}
  v235:u8 = buffer.load(v216,v234)
  v236:u64 = int.cast(v235) {"mode":"wrap"}
  v237:u64 = const() {"value":65}
  v238:bool = compare.lt(v236,v237)
  v239:u64 = const() {"value":90}
  v240:bool = compare.gt(v236,v239)
  v241:bool = bool.or(v238,v240)
  v242:u64 = const() {"value":97}
  v243:bool = compare.lt(v236,v242)
  v244:u64 = const() {"value":122}
  v245:bool = compare.gt(v236,v244)
  v246:bool = bool.or(v243,v245)
  v247:bool = bool.and(v241,v246)
  branch v247 b24(v216,v217,v218,v219,v221,v222,v223,v224,v236) b28(v216,v217,v218,v219,v221,v222,v223,v224)
block b23(v225:readbuf,v226:mutbuf,v227:mutbuf,v228:u64,v230:u64,v231:u64,v232:u64,v233:u64)
  v314:u64 = const() {"value":11}
  v315:u64 = int.add.wrap(v230,v314)
  v316:bool = compare.eq(v233,v315)
  v317:u64 = const() {"value":74}
  v318:u64 = int.add.wrap(v230,v317)
  v319:bool = compare.gt(v233,v318)
  v320:bool = bool.or(v316,v319)
  v321:bool = compare.ge(v233,v228)
  v322:bool = bool.or(v320,v321)
  branch v322 b29(v225,v226,v227) b30(v225,v226,v227,v230,v231,v232,v233)
block b24(v248:readbuf,v249:mutbuf,v250:mutbuf,v251:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64)
  v268:u64 = const() {"value":11}
  v269:u64 = int.add.wrap(v253,v268)
  v270:bool = compare.eq(v256,v269)
  v271:u64 = const() {"value":95}
  v272:bool = compare.ne(v257,v271)
  v273:u64 = const() {"value":48}
  v274:bool = compare.lt(v257,v273)
  v275:u64 = const() {"value":57}
  v276:bool = compare.gt(v257,v275)
  v277:bool = bool.or(v274,v276)
  v278:bool = bool.and(v272,v277)
  v279:bool = bool.or(v270,v278)
  branch v279 b26(v248,v249,v250) b28(v248,v249,v250,v251,v253,v254,v255,v256)
block b26(v280:readbuf,v281:mutbuf,v282:mutbuf)
  v300:u64 = const() {"value":4294967295}
  v301:u32 = int.cast(v300) {"mode":"wrap"}
  ret(v301)
block b28(v302:readbuf,v303:mutbuf,v304:mutbuf,v305:u64,v307:u64,v308:u64,v309:u64,v310:u64)
  v312:u64 = const() {"value":1}
  v313:u64 = int.add.wrap(v310,v312)
  jump b19(v302,v303,v304,v305,v307,v308,v309,v313)
block b29(v323:readbuf,v324:mutbuf,v325:mutbuf)
  v341:u64 = const() {"value":4294967295}
  v342:u32 = int.cast(v341) {"mode":"wrap"}
  ret(v342)
block b30(v332:readbuf,v333:mutbuf,v334:mutbuf,v337:u64,v338:u64,v339:u64,v340:u64)
  v343:u64 = int.sub.wrap(v340,v337)
  v344:u64 = const() {"value":11}
  v345:u64 = int.sub.wrap(v343,v344)
  v346:u64 = const() {"value":1}
  v347:u64 = int.add.wrap(v340,v346)
  v348:u64 = const() {"value":0}
  jump b31(v332,v333,v334,v337,v338,v339,v347,v345,v348)
block b31(v349:readbuf,v350:mutbuf,v351:mutbuf,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64,v359:u64)
  v360:u64 = const() {"value":4096}
  v361:bool = compare.lt(v359,v360)
  branch v361 b32(v349,v350,v351,v354,v355,v356,v357,v358,v359) b33(v349,v350,v351,v354,v355,v356,v357,v358)
block b32(v362:readbuf,v363:mutbuf,v364:mutbuf,v367:u64,v368:u64,v369:u64,v370:u64,v371:u64,v372:u64)
  v384:u64 = const() {"value":0}
  v385:usize = int.cast(v372) {"mode":"wrap"}
  _ = buffer.store.u64.le(v363,v385,v384)
  v386:u64 = const() {"value":8}
  v387:u64 = int.add.wrap(v372,v386)
  jump b31(v362,v363,v364,v367,v368,v369,v370,v371,v387)
block b33(v373:readbuf,v374:mutbuf,v375:mutbuf,v378:u64,v379:u64,v380:u64,v381:u64,v382:u64)
  v388:u64 = const() {"value":64}
  v389:u64 = const() {"value":2}
  v390:bool = compare.eq(v379,v389)
  v391:u64 = const() {"value":3}
  v392:bool = compare.eq(v379,v391)
  v393:bool = bool.or(v390,v392)
  v394:u64 = const() {"value":320}
  v395:u64 = select(v393,v394,v388)
  v396:u64 = const() {"value":48}
  v397:u64 = int.sub.wrap(v380,v396)
  v398:u64 = call(v373,v374,v381,v397,v395) {"function":"f1"}
  v399:u64 = const() {"value":0}
  v400:bool = compare.eq(v398,v399)
  branch v400 b34(v373,v374,v375) b35(v373,v374,v375,v378,v379,v382,v398)
block b34(v401:readbuf,v402:mutbuf,v403:mutbuf)
  v427:u64 = const() {"value":4294967295}
  v428:u32 = int.cast(v427) {"mode":"wrap"}
  ret(v428)
block b35(v414:readbuf,v415:mutbuf,v416:mutbuf,v419:u64,v420:u64,v423:u64,v426:u64)
  v429:u64 = const() {"value":2}
  v430:bool = compare.eq(v420,v429)
  branch v430 b36(v414,v415,v416,v419,v423,v426) b37(v414,v415,v416,v419,v420,v423,v426)
block b36(v431:readbuf,v432:mutbuf,v433:mutbuf,v436:u64,v440:u64,v443:u64)
  v457:u64 = const() {"value":1}
  v458:u64 = const() {"value":13}
  v459:u32 = call(v432,v431,v436,v440,v443,v457,v458) {"function":"f6"}
  ret(v459)
block b37(v444:readbuf,v445:mutbuf,v446:mutbuf,v449:u64,v450:u64,v453:u64,v456:u64)
  v460:u64 = const() {"value":3}
  v461:bool = compare.eq(v450,v460)
  branch v461 b38(v444,v445,v446,v449,v453,v456) b39(v444,v445,v446,v449,v450,v453,v456)
block b38(v462:readbuf,v463:mutbuf,v464:mutbuf,v467:u64,v471:u64,v474:u64)
  v488:u64 = const() {"value":2}
  v489:u64 = const() {"value":16}
  v490:u32 = call(v463,v462,v467,v471,v474,v488,v489) {"function":"f6"}
  ret(v490)
block b39(v475:readbuf,v476:mutbuf,v477:mutbuf,v480:u64,v481:u64,v484:u64,v487:u64)
  v491:u64 = const() {"value":4}
  v492:bool = compare.eq(v481,v491)
  branch v492 b40(v475,v476,v477,v480,v484,v487) b41(v475,v476,v477,v480,v484,v487)
block b40(v493:readbuf,v494:mutbuf,v495:mutbuf,v498:u64,v502:u64,v505:u64)
  v519:u32 = call(v493,v494,v498,v502,v505) {"function":"f2"}
  ret(v519)
block b41(v506:readbuf,v507:mutbuf,v508:mutbuf,v511:u64,v515:u64,v518:u64)
  v520:u32 = call(v506,v507,v511,v515,v518) {"function":"f7"}
  ret(v520)
end
fn f1(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  branch v22 b2(v11,v12,v13,v15,v16,v17,v18,v19) b3(v11,v12)
block b2(v23:readbuf,v24:mutbuf,v25:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v41:u64 = const() {"value":4}
  v42:u64 = int.add.wrap(v25,v41)
  v43:bool = compare.eq(v42,v28)
  branch v43 b4(v23,v24,v25,v27) b5(v23,v24,v25,v27,v28,v29,v30,v31)
block b3(v32:readbuf,v33:mutbuf)
  v2382:u64 = const() {"value":0}
  ret(v2382)
block b4(v44:readbuf,v45:mutbuf,v46:u64,v48:u64)
  v62:usize = int.cast(v46) {"mode":"wrap"}
  v63:u8 = buffer.load(v44,v62)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:u64 = const() {"value":114}
  v66:bool = compare.ne(v64,v65)
  branch v66 b7(v44,v45,v46,v48,v66) b6(v44,v45,v46,v48)
block b5(v53:readbuf,v54:mutbuf,v55:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v171:u64 = const() {"value":128}
  v172:bool = compare.ge(v61,v171)
  branch v172 b14(v53,v54) b15(v53,v54,v55,v57,v58,v59,v60,v61)
block b6(v67:readbuf,v68:mutbuf,v69:u64,v71:u64)
  v87:u64 = const() {"value":1}
  v88:u64 = int.add.wrap(v69,v87)
  v89:usize = int.cast(v88) {"mode":"wrap"}
  v90:u8 = buffer.load(v67,v89)
  v91:u64 = int.cast(v90) {"mode":"wrap"}
  v92:u64 = const() {"value":101}
  v93:bool = compare.ne(v91,v92)
  jump b7(v67,v68,v69,v71,v93)
block b7(v77:readbuf,v78:mutbuf,v79:u64,v81:u64,v86:bool)
  branch v86 b9(v77,v78,v79,v81,v86) b8(v77,v78,v79,v81)
block b8(v94:readbuf,v95:mutbuf,v96:u64,v98:u64)
  v114:u64 = const() {"value":2}
  v115:u64 = int.add.wrap(v96,v114)
  v116:usize = int.cast(v115) {"mode":"wrap"}
  v117:u8 = buffer.load(v94,v116)
  v118:u64 = int.cast(v117) {"mode":"wrap"}
  v119:u64 = const() {"value":116}
  v120:bool = compare.ne(v118,v119)
  jump b9(v94,v95,v96,v98,v120)
block b9(v104:readbuf,v105:mutbuf,v106:u64,v108:u64,v113:bool)
  branch v113 b11(v104,v105,v108,v113) b10(v104,v105,v106,v108)
block b10(v121:readbuf,v122:mutbuf,v123:u64,v125:u64)
  v141:u64 = const() {"value":3}
  v142:u64 = int.add.wrap(v123,v141)
  v143:usize = int.cast(v142) {"mode":"wrap"}
  v144:u8 = buffer.load(v121,v143)
  v145:u64 = int.cast(v144) {"mode":"wrap"}
  v146:u64 = const() {"value":10}
  v147:bool = compare.ne(v145,v146)
  jump b11(v121,v122,v125,v147)
block b11(v131:readbuf,v132:mutbuf,v135:u64,v140:bool)
  branch v140 b12(v131,v132) b13(v131,v132,v135)
block b12(v148:readbuf,v149:mutbuf)
  v166:u64 = const() {"value":0}
  ret(v166)
block b13(v157:readbuf,v158:mutbuf,v161:u64)
  v167:u64 = const() {"value":3596551104}
  v168:usize = int.cast(v161) {"mode":"wrap"}
  _ = buffer.store.u64.le(v158,v168,v167)
  v169:u64 = const() {"value":4}
  v170:u64 = int.add.wrap(v161,v169)
  ret(v170)
block b14(v173:readbuf,v174:mutbuf)
  v191:u64 = const() {"value":0}
  ret(v191)
block b15(v182:readbuf,v183:mutbuf,v184:u64,v186:u64,v187:u64,v188:u64,v189:u64,v190:u64)
  v192:u64 = const() {"value":1}
  v193:u64 = int.add.wrap(v190,v192)
  v194:u64 = const() {"value":0}
  jump b16(v182,v183,v184,v186,v187,v188,v189,v193,v184,v194)
block b16(v195:readbuf,v196:mutbuf,v197:u64,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64)
  v206:bool = compare.lt(v197,v200)
  branch v206 b17(v195,v196,v197,v199,v200,v201,v202,v203,v204,v205) b18(v195,v196,v197,v199,v200,v201,v202,v203,v204,v205,v206)
block b17(v207:readbuf,v208:mutbuf,v209:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64)
  v231:usize = int.cast(v209) {"mode":"wrap"}
  v232:u8 = buffer.load(v207,v231)
  v233:u64 = int.cast(v232) {"mode":"wrap"}
  v234:u64 = const() {"value":32}
  v235:bool = compare.ne(v233,v234)
  jump b18(v207,v208,v209,v211,v212,v213,v214,v215,v216,v217,v235)
block b18(v219:readbuf,v220:mutbuf,v221:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:bool)
  branch v230 b19(v219,v220,v221,v223,v224,v225,v226,v227,v228,v229) b20(v219,v220,v221,v223,v224,v225,v226,v227,v229)
block b19(v236:readbuf,v237:mutbuf,v238:u64,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64)
  v258:usize = int.cast(v238) {"mode":"wrap"}
  v259:u8 = buffer.load(v236,v258)
  v260:u64 = int.cast(v259) {"mode":"wrap"}
  v261:u64 = const() {"value":33}
  v262:bool = compare.lt(v260,v261)
  v263:u64 = const() {"value":126}
  v264:bool = compare.gt(v260,v263)
  v265:bool = bool.or(v262,v264)
  v266:u64 = int.sub.wrap(v238,v245)
  v267:u64 = const() {"value":7}
  v268:bool = compare.ge(v266,v267)
  v269:bool = bool.or(v265,v268)
  branch v269 b21(v236,v237) b22(v236,v237,v238,v240,v241,v242,v243,v244,v245,v246,v260)
block b20(v247:readbuf,v248:mutbuf,v249:u64,v251:u64,v252:u64,v253:u64,v254:u64,v255:u64,v257:u64)
  v300:u64 = call(v257) {"function":"f3"}
  v301:u64 = const() {"value":32}
  v302:u64 = int.shr.checked(v300,v301)
  v303:u64 = const() {"value":0}
  v304:bool = compare.eq(v302,v303)
  branch v304 b23(v247,v248) b24(v247,v248,v249,v251,v252,v253,v254,v255,v300,v302)
block b21(v270:readbuf,v271:mutbuf)
  v294:u64 = const() {"value":0}
  ret(v294)
block b22(v282:readbuf,v283:mutbuf,v284:u64,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64)
  v295:u64 = const() {"value":8}
  v296:u64 = int.shl.checked(v292,v295)
  v297:u64 = bit.or(v296,v293)
  v298:u64 = const() {"value":1}
  v299:u64 = int.add.wrap(v284,v298)
  jump b16(v282,v283,v299,v286,v287,v288,v289,v290,v291,v297)
block b23(v305:readbuf,v306:mutbuf)
  v331:u64 = const() {"value":0}
  ret(v331)
block b24(v318:readbuf,v319:mutbuf,v320:u64,v322:u64,v323:u64,v324:u64,v325:u64,v326:u64,v329:u64,v330:u64)
  v332:u64 = const() {"value":4294967295}
  v333:u64 = bit.and(v329,v332)
  v334:u64 = const() {"value":3}
  v335:u64 = const() {"value":1}
  v336:bool = compare.eq(v330,v335)
  v337:u64 = const() {"value":7}
  v338:bool = compare.eq(v330,v337)
  v339:bool = bool.or(v336,v338)
  branch v339 b25(v318,v319,v320,v322,v323,v324,v325,v326,v330,v333) b26(v318,v319,v320,v322,v323,v324,v325,v326,v330,v333,v334)
block b25(v340:readbuf,v341:mutbuf,v342:u64,v344:u64,v345:u64,v346:u64,v347:u64,v348:u64,v352:u64,v353:u64)
  v370:u64 = const() {"value":1}
  jump b30(v340,v341,v342,v344,v345,v346,v347,v348,v352,v353,v370)
block b26(v355:readbuf,v356:mutbuf,v357:u64,v359:u64,v360:u64,v361:u64,v362:u64,v363:u64,v367:u64,v368:u64,v369:u64)
  v371:u64 = const() {"value":2}
  v372:bool = compare.eq(v367,v371)
  v373:u64 = const() {"value":5}
  v374:bool = compare.eq(v367,v373)
  v375:bool = bool.or(v372,v374)
  v376:u64 = const() {"value":8}
  v377:bool = compare.eq(v367,v376)
  v378:bool = bool.or(v375,v377)
  v379:u64 = const() {"value":10}
  v380:bool = compare.eq(v367,v379)
  v381:bool = bool.or(v378,v380)
  branch v381 b27(v355,v356,v357,v359,v360,v361,v362,v363,v367,v368) b28(v355,v356,v357,v359,v360,v361,v362,v363,v367,v368,v369)
block b27(v382:readbuf,v383:mutbuf,v384:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64,v394:u64,v395:u64)
  v412:u64 = const() {"value":2}
  jump b30(v382,v383,v384,v386,v387,v388,v389,v390,v394,v395,v412)
block b28(v397:readbuf,v398:mutbuf,v399:u64,v401:u64,v402:u64,v403:u64,v404:u64,v405:u64,v409:u64,v410:u64,v411:u64)
  v413:u64 = const() {"value":4}
  v414:bool = compare.eq(v409,v413)
  v415:u64 = select(v414,v413,v411)
  jump b30(v397,v398,v399,v401,v402,v403,v404,v405,v409,v410,v415)
block b30(v431:readbuf,v432:mutbuf,v433:u64,v435:u64,v436:u64,v437:u64,v438:u64,v439:u64,v443:u64,v444:u64,v445:u64)
  v446:u64 = const() {"value":0}
  jump b31(v431,v432,v433,v435,v436,v437,v438,v439,v443,v444,v445,v446,v446)
block b31(v447:readbuf,v448:mutbuf,v449:u64,v451:u64,v452:u64,v453:u64,v454:u64,v455:u64,v459:u64,v460:u64,v461:u64,v462:u64,v463:u64)
  v464:bool = compare.lt(v463,v461)
  branch v464 b32(v447,v448,v449,v451,v452,v453,v454,v455,v459,v460,v461,v462,v463) b33(v447,v448,v449,v451,v452,v453,v454,v455,v459,v460,v462)
block b32(v465:readbuf,v466:mutbuf,v467:u64,v469:u64,v470:u64,v471:u64,v472:u64,v473:u64,v477:u64,v478:u64,v479:u64,v480:u64,v481:u64)
  v499:u64 = const() {"value":3}
  v500:u64 = int.add.wrap(v467,v499)
  v501:bool = compare.gt(v500,v470)
  branch v501 b35(v465,v466,v467,v469,v470,v471,v472,v473,v477,v478,v479,v480,v481,v501) b34(v465,v466,v467,v469,v470,v471,v472,v473,v477,v478,v479,v480,v481)
block b33(v482:readbuf,v483:mutbuf,v484:u64,v486:u64,v487:u64,v488:u64,v489:u64,v490:u64,v494:u64,v495:u64,v497:u64)
  v787:u64 = const() {"value":15}
  v788:u64 = bit.and(v497,v787)
  v789:u64 = const() {"value":4}
  v790:u64 = int.shr.checked(v497,v789)
  v791:u64 = bit.and(v790,v787)
  v792:u64 = const() {"value":8}
  v793:u64 = int.shr.checked(v497,v792)
  v794:u64 = bit.and(v793,v787)
  v795:u64 = const() {"value":12}
  v796:u64 = int.shr.checked(v497,v795)
  v797:u64 = const() {"value":0}
  v798:u64 = const() {"value":1}
  v799:bool = compare.eq(v494,v798)
  v800:u64 = const() {"value":5}
  v801:bool = compare.eq(v494,v800)
  v802:bool = bool.or(v799,v801)
  v803:u64 = const() {"value":6}
  v804:bool = compare.eq(v494,v803)
  v805:bool = bool.or(v802,v804)
  v806:u64 = const() {"value":10}
  v807:bool = compare.eq(v494,v806)
  v808:bool = bool.or(v805,v807)
  branch v808 b47(v482,v483,v484,v486,v487,v488,v489,v490,v494,v495,v788,v791,v794,v796,v797) b66(v482,v483,v484,v486,v487,v488,v489,v490,v494,v495,v788,v791,v794,v796,v797)
block b34(v502:readbuf,v503:mutbuf,v504:u64,v506:u64,v507:u64,v508:u64,v509:u64,v510:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64)
  v538:usize = int.cast(v504) {"mode":"wrap"}
  v539:u8 = buffer.load(v502,v538)
  v540:u64 = int.cast(v539) {"mode":"wrap"}
  v541:u64 = const() {"value":32}
  v542:bool = compare.ne(v540,v541)
  jump b35(v502,v503,v504,v506,v507,v508,v509,v510,v514,v515,v516,v517,v518,v542)
block b35(v520:readbuf,v521:mutbuf,v522:u64,v524:u64,v525:u64,v526:u64,v527:u64,v528:u64,v532:u64,v533:u64,v534:u64,v535:u64,v536:u64,v537:bool)
  branch v537 b37(v520,v521,v522,v524,v525,v526,v527,v528,v532,v533,v534,v535,v536,v537) b36(v520,v521,v522,v524,v525,v526,v527,v528,v532,v533,v534,v535,v536)
block b36(v543:readbuf,v544:mutbuf,v545:u64,v547:u64,v548:u64,v549:u64,v550:u64,v551:u64,v555:u64,v556:u64,v557:u64,v558:u64,v559:u64)
  v579:u64 = const() {"value":1}
  v580:u64 = int.add.wrap(v545,v579)
  v581:usize = int.cast(v580) {"mode":"wrap"}
  v582:u8 = buffer.load(v543,v581)
  v583:u64 = int.cast(v582) {"mode":"wrap"}
  v584:u64 = const() {"value":119}
  v585:bool = compare.ne(v583,v584)
  jump b37(v543,v544,v545,v547,v548,v549,v550,v551,v555,v556,v557,v558,v559,v585)
block b37(v561:readbuf,v562:mutbuf,v563:u64,v565:u64,v566:u64,v567:u64,v568:u64,v569:u64,v573:u64,v574:u64,v575:u64,v576:u64,v577:u64,v578:bool)
  branch v578 b38(v561,v562) b39(v561,v562,v563,v565,v566,v567,v568,v569,v573,v574,v575,v576,v577)
block b38(v586:readbuf,v587:mutbuf)
  v620:u64 = const() {"value":0}
  ret(v620)
block b39(v603:readbuf,v604:mutbuf,v605:u64,v607:u64,v608:u64,v609:u64,v610:u64,v611:u64,v615:u64,v616:u64,v617:u64,v618:u64,v619:u64)
  v621:u64 = const() {"value":2}
  v622:u64 = int.add.wrap(v605,v621)
  v623:usize = int.cast(v622) {"mode":"wrap"}
  v624:u8 = buffer.load(v603,v623)
  v625:u64 = int.cast(v624) {"mode":"wrap"}
  v626:u64 = const() {"value":48}
  v627:bool = compare.lt(v625,v626)
  v628:u64 = const() {"value":57}
  v629:bool = compare.gt(v625,v628)
  v630:bool = bool.or(v627,v629)
  branch v630 b40(v603,v604) b41(v603,v604,v605,v607,v608,v609,v610,v611,v615,v616,v617,v618,v619,v625)
block b40(v631:readbuf,v632:mutbuf)
  v667:u64 = const() {"value":0}
  ret(v667)
block b41(v649:readbuf,v650:mutbuf,v651:u64,v653:u64,v654:u64,v655:u64,v656:u64,v657:u64,v661:u64,v662:u64,v663:u64,v664:u64,v665:u64,v666:u64)
  v668:u64 = const() {"value":48}
  v669:u64 = int.sub.wrap(v666,v668)
  v670:u64 = const() {"value":0}
  v671:bool = compare.ne(v665,v670)
  v672:u64 = const() {"value":7}
  v673:bool = compare.eq(v661,v672)
  v674:bool = bool.or(v671,v673)
  v675:u64 = const() {"value":8}
  v676:bool = compare.eq(v661,v675)
  v677:bool = bool.or(v674,v676)
  branch v677 b42(v649,v650,v651,v653,v654,v655,v656,v657,v661,v662,v663,v664,v665,v669) b46(v649,v650,v651,v653,v654,v655,v656,v657,v661,v662,v663,v664,v665,v669)
block b42(v678:readbuf,v679:mutbuf,v680:u64,v682:u64,v683:u64,v684:u64,v685:u64,v686:u64,v690:u64,v691:u64,v692:u64,v693:u64,v694:u64,v696:u64)
  v716:u64 = const() {"value":1}
  v717:u64 = int.shl.checked(v716,v696)
  v718:u64 = bit.and(v684,v717)
  v719:u64 = const() {"value":0}
  v720:bool = compare.eq(v718,v719)
  branch v720 b44(v678,v679) b46(v678,v679,v680,v682,v683,v684,v685,v686,v690,v691,v692,v693,v694,v696)
block b44(v721:readbuf,v722:mutbuf)
  v759:u64 = const() {"value":0}
  ret(v759)
block b46(v760:readbuf,v761:mutbuf,v762:u64,v764:u64,v765:u64,v766:u64,v767:u64,v768:u64,v772:u64,v773:u64,v774:u64,v775:u64,v776:u64,v778:u64)
  v779:u64 = const() {"value":4}
  v780:u64 = int.mul.wrap(v776,v779)
  v781:u64 = int.shl.checked(v778,v780)
  v782:u64 = bit.or(v775,v781)
  v783:u64 = const() {"value":1}
  v784:u64 = int.add.wrap(v776,v783)
  v785:u64 = const() {"value":3}
  v786:u64 = int.add.wrap(v762,v785)
  jump b31(v760,v761,v786,v764,v765,v766,v767,v768,v772,v773,v774,v782,v784)
block b47(v809:readbuf,v810:mutbuf,v811:u64,v813:u64,v814:u64,v815:u64,v816:u64,v817:u64,v821:u64,v822:u64,v826:u64,v827:u64,v828:u64,v829:u64,v830:u64)
  v853:u64 = const() {"value":2}
  v854:u64 = int.add.wrap(v811,v853)
  v855:bool = compare.gt(v854,v814)
  branch v855 b50(v809,v810,v811,v813,v814,v815,v816,v817,v821,v822,v826,v827,v828,v829,v830,v855) b49(v809,v810,v811,v813,v814,v815,v816,v817,v821,v822,v826,v827,v828,v829,v830)
block b49(v856:readbuf,v857:mutbuf,v858:u64,v860:u64,v861:u64,v862:u64,v863:u64,v864:u64,v868:u64,v869:u64,v873:u64,v874:u64,v875:u64,v876:u64,v877:u64)
  v902:usize = int.cast(v858) {"mode":"wrap"}
  v903:u8 = buffer.load(v856,v902)
  v904:u64 = int.cast(v903) {"mode":"wrap"}
  v905:u64 = const() {"value":32}
  v906:bool = compare.ne(v904,v905)
  jump b50(v856,v857,v858,v860,v861,v862,v863,v864,v868,v869,v873,v874,v875,v876,v877,v906)
block b50(v879:readbuf,v880:mutbuf,v881:u64,v883:u64,v884:u64,v885:u64,v886:u64,v887:u64,v891:u64,v892:u64,v896:u64,v897:u64,v898:u64,v899:u64,v900:u64,v901:bool)
  branch v901 b51(v879,v880) b52(v879,v880,v881,v883,v884,v885,v886,v887,v891,v892,v896,v897,v898,v899,v900)
block b51(v907:readbuf,v908:mutbuf)
  v951:u64 = const() {"value":0}
  ret(v951)
block b52(v929:readbuf,v930:mutbuf,v931:u64,v933:u64,v934:u64,v935:u64,v936:u64,v937:u64,v941:u64,v942:u64,v946:u64,v947:u64,v948:u64,v949:u64,v950:u64)
  v952:u64 = const() {"value":1}
  v953:u64 = int.add.wrap(v931,v952)
  jump b53(v929,v930,v953,v933,v934,v935,v936,v937,v941,v942,v946,v947,v948,v949,v950,v953)
block b53(v954:readbuf,v955:mutbuf,v956:u64,v958:u64,v959:u64,v960:u64,v961:u64,v962:u64,v966:u64,v967:u64,v971:u64,v972:u64,v973:u64,v974:u64,v975:u64,v976:u64)
  v977:bool = compare.lt(v956,v959)
  branch v977 b54(v954,v955,v956,v958,v959,v960,v961,v962,v966,v967,v971,v972,v973,v974,v975,v976) b55(v954,v955,v956,v958,v959,v960,v961,v962,v966,v967,v971,v972,v973,v974,v975,v976,v977)
block b54(v978:readbuf,v979:mutbuf,v980:u64,v982:u64,v983:u64,v984:u64,v985:u64,v986:u64,v990:u64,v991:u64,v995:u64,v996:u64,v997:u64,v998:u64,v999:u64,v1000:u64)
  v1026:usize = int.cast(v980) {"mode":"wrap"}
  v1027:u8 = buffer.load(v978,v1026)
  v1028:u64 = int.cast(v1027) {"mode":"wrap"}
  v1029:u64 = const() {"value":10}
  v1030:bool = compare.ne(v1028,v1029)
  jump b55(v978,v979,v980,v982,v983,v984,v985,v986,v990,v991,v995,v996,v997,v998,v999,v1000,v1030)
block b55(v1002:readbuf,v1003:mutbuf,v1004:u64,v1006:u64,v1007:u64,v1008:u64,v1009:u64,v1010:u64,v1014:u64,v1015:u64,v1019:u64,v1020:u64,v1021:u64,v1022:u64,v1023:u64,v1024:u64,v1025:bool)
  branch v1025 b56(v1002,v1003,v1004,v1006,v1007,v1008,v1009,v1010,v1014,v1015,v1019,v1020,v1021,v1022,v1023,v1024) b57(v1002,v1003,v1004,v1006,v1007,v1008,v1009,v1010,v1014,v1015,v1019,v1020,v1021,v1022,v1023,v1024)
block b56(v1031:readbuf,v1032:mutbuf,v1033:u64,v1035:u64,v1036:u64,v1037:u64,v1038:u64,v1039:u64,v1043:u64,v1044:u64,v1048:u64,v1049:u64,v1050:u64,v1051:u64,v1052:u64,v1053:u64)
  v1077:usize = int.cast(v1033) {"mode":"wrap"}
  v1078:u8 = buffer.load(v1031,v1077)
  v1079:u64 = int.cast(v1078) {"mode":"wrap"}
  v1080:u64 = const() {"value":48}
  v1081:bool = compare.lt(v1079,v1080)
  v1082:u64 = const() {"value":57}
  v1083:bool = compare.gt(v1079,v1082)
  v1084:bool = bool.or(v1081,v1083)
  v1085:u64 = int.sub.wrap(v1033,v1053)
  v1086:u64 = const() {"value":10}
  v1087:bool = compare.ge(v1085,v1086)
  v1088:bool = bool.or(v1084,v1087)
  branch v1088 b58(v1031,v1032) b59(v1031,v1032,v1033,v1035,v1036,v1037,v1038,v1039,v1043,v1044,v1048,v1049,v1050,v1051,v1052,v1053,v1079)
block b57(v1054:readbuf,v1055:mutbuf,v1056:u64,v1058:u64,v1059:u64,v1060:u64,v1061:u64,v1062:u64,v1066:u64,v1067:u64,v1071:u64,v1072:u64,v1073:u64,v1074:u64,v1075:u64,v1076:u64)
  v1250:bool = compare.eq(v1076,v1056)
  v1251:u64 = const() {"value":4294967295}
  v1252:bool = compare.gt(v1075,v1251)
  v1253:bool = bool.or(v1250,v1252)
  branch v1253 b64(v1054,v1055) b66(v1054,v1055,v1056,v1058,v1059,v1060,v1061,v1062,v1066,v1067,v1071,v1072,v1073,v1074,v1075)
block b58(v1089:readbuf,v1090:mutbuf)
  v1137:u64 = const() {"value":0}
  ret(v1137)
block b59(v1113:readbuf,v1114:mutbuf,v1115:u64,v1117:u64,v1118:u64,v1119:u64,v1120:u64,v1121:u64,v1125:u64,v1126:u64,v1130:u64,v1131:u64,v1132:u64,v1133:u64,v1134:u64,v1135:u64,v1136:u64)
  v1138:bool = compare.gt(v1115,v1135)
  branch v1138 b60(v1113,v1114,v1115,v1117,v1118,v1119,v1120,v1121,v1125,v1126,v1130,v1131,v1132,v1133,v1134,v1135,v1136) b61(v1113,v1114,v1115,v1117,v1118,v1119,v1120,v1121,v1125,v1126,v1130,v1131,v1132,v1133,v1134,v1135,v1136,v1138)
block b60(v1139:readbuf,v1140:mutbuf,v1141:u64,v1143:u64,v1144:u64,v1145:u64,v1146:u64,v1147:u64,v1151:u64,v1152:u64,v1156:u64,v1157:u64,v1158:u64,v1159:u64,v1160:u64,v1161:u64,v1162:u64)
  v1189:usize = int.cast(v1161) {"mode":"wrap"}
  v1190:u8 = buffer.load(v1139,v1189)
  v1191:u64 = int.cast(v1190) {"mode":"wrap"}
  v1192:u64 = const() {"value":48}
  v1193:bool = compare.eq(v1191,v1192)
  jump b61(v1139,v1140,v1141,v1143,v1144,v1145,v1146,v1147,v1151,v1152,v1156,v1157,v1158,v1159,v1160,v1161,v1162,v1193)
block b61(v1164:readbuf,v1165:mutbuf,v1166:u64,v1168:u64,v1169:u64,v1170:u64,v1171:u64,v1172:u64,v1176:u64,v1177:u64,v1181:u64,v1182:u64,v1183:u64,v1184:u64,v1185:u64,v1186:u64,v1187:u64,v1188:bool)
  branch v1188 b62(v1164,v1165) b63(v1164,v1165,v1166,v1168,v1169,v1170,v1171,v1172,v1176,v1177,v1181,v1182,v1183,v1184,v1185,v1186,v1187)
block b62(v1194:readbuf,v1195:mutbuf)
  v1242:u64 = const() {"value":0}
  ret(v1242)
block b63(v1218:readbuf,v1219:mutbuf,v1220:u64,v1222:u64,v1223:u64,v1224:u64,v1225:u64,v1226:u64,v1230:u64,v1231:u64,v1235:u64,v1236:u64,v1237:u64,v1238:u64,v1239:u64,v1240:u64,v1241:u64)
  v1243:u64 = const() {"value":10}
  v1244:u64 = int.mul.wrap(v1239,v1243)
  v1245:u64 = int.add.wrap(v1244,v1241)
  v1246:u64 = const() {"value":48}
  v1247:u64 = int.sub.wrap(v1245,v1246)
  v1248:u64 = const() {"value":1}
  v1249:u64 = int.add.wrap(v1220,v1248)
  jump b53(v1218,v1219,v1249,v1222,v1223,v1224,v1225,v1226,v1230,v1231,v1235,v1236,v1237,v1238,v1247,v1240)
block b64(v1254:readbuf,v1255:mutbuf)
  v1300:u64 = const() {"value":0}
  ret(v1300)
block b66(v1301:readbuf,v1302:mutbuf,v1303:u64,v1305:u64,v1306:u64,v1307:u64,v1308:u64,v1309:u64,v1313:u64,v1314:u64,v1318:u64,v1319:u64,v1320:u64,v1321:u64,v1322:u64)
  v1323:bool = compare.ge(v1303,v1306)
  branch v1323 b68(v1301,v1302,v1303,v1305,v1306,v1307,v1308,v1309,v1313,v1314,v1318,v1319,v1320,v1321,v1322,v1323) b67(v1301,v1302,v1303,v1305,v1306,v1307,v1308,v1309,v1313,v1314,v1318,v1319,v1320,v1321,v1322)
block b67(v1324:readbuf,v1325:mutbuf,v1326:u64,v1328:u64,v1329:u64,v1330:u64,v1331:u64,v1332:u64,v1336:u64,v1337:u64,v1341:u64,v1342:u64,v1343:u64,v1344:u64,v1345:u64)
  v1370:usize = int.cast(v1326) {"mode":"wrap"}
  v1371:u8 = buffer.load(v1324,v1370)
  v1372:u64 = int.cast(v1371) {"mode":"wrap"}
  v1373:u64 = const() {"value":10}
  v1374:bool = compare.ne(v1372,v1373)
  jump b68(v1324,v1325,v1326,v1328,v1329,v1330,v1331,v1332,v1336,v1337,v1341,v1342,v1343,v1344,v1345,v1374)
block b68(v1347:readbuf,v1348:mutbuf,v1349:u64,v1351:u64,v1352:u64,v1353:u64,v1354:u64,v1355:u64,v1359:u64,v1360:u64,v1364:u64,v1365:u64,v1366:u64,v1367:u64,v1368:u64,v1369:bool)
  branch v1369 b69(v1347,v1348) b70(v1347,v1348,v1349,v1351,v1352,v1353,v1354,v1355,v1359,v1360,v1364,v1365,v1366,v1367,v1368)
block b69(v1375:readbuf,v1376:mutbuf)
  v1419:u64 = const() {"value":0}
  ret(v1419)
block b70(v1397:readbuf,v1398:mutbuf,v1399:u64,v1401:u64,v1402:u64,v1403:u64,v1404:u64,v1405:u64,v1409:u64,v1410:u64,v1414:u64,v1415:u64,v1416:u64,v1417:u64,v1418:u64)
  v1420:u64 = const() {"value":1}
  v1421:u64 = int.add.wrap(v1399,v1420)
  v1422:u64 = const() {"value":7}
  v1423:bool = compare.ne(v1409,v1422)
  v1424:u64 = const() {"value":8}
  v1425:bool = compare.ne(v1409,v1424)
  v1426:bool = bool.and(v1423,v1425)
  branch v1426 b71(v1397,v1398,v1421,v1401,v1402,v1403,v1404,v1405,v1409,v1410,v1414,v1415,v1416,v1417,v1418) b73(v1397,v1398,v1421,v1401,v1402,v1403,v1404,v1405,v1409,v1410,v1414,v1415,v1416,v1417,v1418)
block b71(v1427:readbuf,v1428:mutbuf,v1429:u64,v1431:u64,v1432:u64,v1433:u64,v1434:u64,v1435:u64,v1439:u64,v1440:u64,v1444:u64,v1445:u64,v1446:u64,v1447:u64,v1448:u64)
  v1471:u64 = const() {"value":1}
  v1472:u64 = int.shl.checked(v1471,v1444)
  v1473:u64 = bit.or(v1433,v1472)
  jump b73(v1427,v1428,v1429,v1431,v1432,v1473,v1434,v1435,v1439,v1440,v1444,v1445,v1446,v1447,v1448)
block b73(v1474:readbuf,v1475:mutbuf,v1476:u64,v1478:u64,v1479:u64,v1480:u64,v1481:u64,v1482:u64,v1486:u64,v1487:u64,v1491:u64,v1492:u64,v1493:u64,v1494:u64,v1495:u64)
  v1496:u64 = const() {"value":1}
  v1497:bool = compare.eq(v1486,v1496)
  branch v1497 b74(v1474,v1475,v1476,v1478,v1479,v1480,v1481,v1482,v1491,v1495) b75(v1474,v1475,v1476,v1478,v1479,v1480,v1481,v1482,v1486,v1487,v1491,v1492,v1493,v1494,v1495)
block b74(v1498:readbuf,v1499:mutbuf,v1500:u64,v1502:u64,v1503:u64,v1504:u64,v1505:u64,v1506:u64,v1515:u64,v1519:u64)
  v1542:u64 = call(v1499,v1502,v1515,v1519) {"function":"f5"}
  jump b1(v1498,v1499,v1500,v1542,v1503,v1504,v1505,v1506)
block b75(v1520:readbuf,v1521:mutbuf,v1522:u64,v1524:u64,v1525:u64,v1526:u64,v1527:u64,v1528:u64,v1532:u64,v1533:u64,v1537:u64,v1538:u64,v1539:u64,v1540:u64,v1541:u64)
  v1543:u64 = bit.or(v1533,v1537)
  v1544:u64 = const() {"value":5}
  v1545:u64 = int.shl.checked(v1538,v1544)
  v1546:u64 = bit.or(v1543,v1545)
  v1547:u64 = const() {"value":16}
  v1548:u64 = int.shl.checked(v1539,v1547)
  v1549:u64 = bit.or(v1546,v1548)
  v1550:u64 = const() {"value":2}
  v1551:bool = compare.eq(v1532,v1550)
  branch v1551 b76(v1520,v1521,v1522,v1524,v1525,v1526,v1527,v1528,v1533,v1537,v1538) b77(v1520,v1521,v1522,v1524,v1525,v1526,v1527,v1528,v1532,v1533,v1537,v1538,v1540,v1541,v1549)
block b76(v1552:readbuf,v1553:mutbuf,v1554:u64,v1556:u64,v1557:u64,v1558:u64,v1559:u64,v1560:u64,v1565:u64,v1569:u64,v1570:u64)
  v1598:u64 = bit.or(v1565,v1569)
  v1599:u64 = const() {"value":16}
  v1600:u64 = int.shl.checked(v1570,v1599)
  v1601:u64 = bit.or(v1598,v1600)
  jump b107(v1552,v1553,v1554,v1556,v1557,v1558,v1559,v1560,v1601)
block b77(v1575:readbuf,v1576:mutbuf,v1577:u64,v1579:u64,v1580:u64,v1581:u64,v1582:u64,v1583:u64,v1587:u64,v1588:u64,v1592:u64,v1593:u64,v1595:u64,v1596:u64,v1597:u64)
  v1602:u64 = const() {"value":4}
  v1603:bool = compare.eq(v1587,v1602)
  branch v1603 b78(v1575,v1576,v1577,v1579,v1580,v1581,v1582,v1583,v1595,v1597) b79(v1575,v1576,v1577,v1579,v1580,v1581,v1582,v1583,v1587,v1588,v1592,v1593,v1596,v1597)
block b78(v1604:readbuf,v1605:mutbuf,v1606:u64,v1608:u64,v1609:u64,v1610:u64,v1611:u64,v1612:u64,v1624:u64,v1626:u64)
  v1650:u64 = const() {"value":10}
  v1651:u64 = int.shl.checked(v1624,v1650)
  v1652:u64 = bit.or(v1626,v1651)
  jump b107(v1604,v1605,v1606,v1608,v1609,v1610,v1611,v1612,v1652)
block b79(v1627:readbuf,v1628:mutbuf,v1629:u64,v1631:u64,v1632:u64,v1633:u64,v1634:u64,v1635:u64,v1639:u64,v1640:u64,v1644:u64,v1645:u64,v1648:u64,v1649:u64)
  v1653:u64 = const() {"value":5}
  v1654:bool = compare.eq(v1639,v1653)
  branch v1654 b80(v1627,v1628,v1629,v1631,v1632,v1633,v1634,v1635,v1648,v1649) b81(v1627,v1628,v1629,v1631,v1632,v1633,v1634,v1635,v1639,v1640,v1644,v1645,v1648,v1649)
block b80(v1655:readbuf,v1656:mutbuf,v1657:u64,v1659:u64,v1660:u64,v1661:u64,v1662:u64,v1663:u64,v1676:u64,v1677:u64)
  v1701:u64 = const() {"value":4095}
  v1702:bool = compare.gt(v1676,v1701)
  branch v1702 b82(v1655,v1656) b83(v1655,v1656,v1657,v1659,v1660,v1661,v1662,v1663,v1676,v1677)
block b81(v1678:readbuf,v1679:mutbuf,v1680:u64,v1682:u64,v1683:u64,v1684:u64,v1685:u64,v1686:u64,v1690:u64,v1691:u64,v1695:u64,v1696:u64,v1699:u64,v1700:u64)
  v1753:u64 = const() {"value":6}
  v1754:bool = compare.eq(v1690,v1753)
  branch v1754 b84(v1678,v1679,v1680,v1682,v1683,v1684,v1685,v1686,v1699,v1700) b85(v1678,v1679,v1680,v1682,v1683,v1684,v1685,v1686,v1690,v1691,v1695,v1696,v1699,v1700)
block b82(v1703:readbuf,v1704:mutbuf)
  v1749:u64 = const() {"value":0}
  ret(v1749)
block b83(v1726:readbuf,v1727:mutbuf,v1728:u64,v1730:u64,v1731:u64,v1732:u64,v1733:u64,v1734:u64,v1747:u64,v1748:u64)
  v1750:u64 = const() {"value":10}
  v1751:u64 = int.shl.checked(v1747,v1750)
  v1752:u64 = bit.or(v1748,v1751)
  jump b107(v1726,v1727,v1728,v1730,v1731,v1732,v1733,v1734,v1752)
block b84(v1755:readbuf,v1756:mutbuf,v1757:u64,v1759:u64,v1760:u64,v1761:u64,v1762:u64,v1763:u64,v1776:u64,v1777:u64)
  v1801:u64 = const() {"value":31}
  v1802:bool = compare.gt(v1776,v1801)
  branch v1802 b86(v1755,v1756) b87(v1755,v1756,v1757,v1759,v1760,v1761,v1762,v1763,v1776,v1777)
block b85(v1778:readbuf,v1779:mutbuf,v1780:u64,v1782:u64,v1783:u64,v1784:u64,v1785:u64,v1786:u64,v1790:u64,v1791:u64,v1795:u64,v1796:u64,v1799:u64,v1800:u64)
  v1853:u64 = const() {"value":7}
  v1854:bool = compare.eq(v1790,v1853)
  branch v1854 b88(v1778,v1779,v1780,v1782,v1783,v1784,v1786,v1791,v1795) b89(v1778,v1779,v1780,v1782,v1783,v1784,v1785,v1786,v1790,v1791,v1795,v1796,v1799,v1800)
block b86(v1803:readbuf,v1804:mutbuf)
  v1849:u64 = const() {"value":0}
  ret(v1849)
block b87(v1826:readbuf,v1827:mutbuf,v1828:u64,v1830:u64,v1831:u64,v1832:u64,v1833:u64,v1834:u64,v1847:u64,v1848:u64)
  v1850:u64 = const() {"value":10}
  v1851:u64 = int.shl.checked(v1847,v1850)
  v1852:u64 = bit.or(v1848,v1851)
  jump b107(v1826,v1827,v1828,v1830,v1831,v1832,v1833,v1834,v1852)
block b88(v1855:readbuf,v1856:mutbuf,v1857:u64,v1859:u64,v1860:u64,v1861:u64,v1863:u64,v1868:u64,v1872:u64)
  v1901:u64 = const() {"value":5}
  v1902:u64 = int.shl.checked(v1872,v1901)
  v1903:u64 = bit.or(v1868,v1902)
  v1904:u64 = const() {"value":1}
  jump b107(v1855,v1856,v1857,v1859,v1860,v1861,v1904,v1863,v1903)
block b89(v1878:readbuf,v1879:mutbuf,v1880:u64,v1882:u64,v1883:u64,v1884:u64,v1885:u64,v1886:u64,v1890:u64,v1891:u64,v1895:u64,v1896:u64,v1899:u64,v1900:u64)
  v1905:u64 = const() {"value":8}
  v1906:bool = compare.eq(v1890,v1905)
  branch v1906 b90(v1878,v1879,v1880,v1882,v1883,v1884,v1886,v1891,v1895,v1896) b91(v1878,v1879,v1880,v1882,v1883,v1884,v1885,v1886,v1890,v1891,v1899,v1900)
block b90(v1907:readbuf,v1908:mutbuf,v1909:u64,v1911:u64,v1912:u64,v1913:u64,v1915:u64,v1920:u64,v1924:u64,v1925:u64)
  v1953:u64 = const() {"value":5}
  v1954:u64 = int.shl.checked(v1924,v1953)
  v1955:u64 = bit.or(v1920,v1954)
  v1956:u64 = const() {"value":16}
  v1957:u64 = int.shl.checked(v1925,v1956)
  v1958:u64 = bit.or(v1955,v1957)
  v1959:u64 = const() {"value":2}
  jump b107(v1907,v1908,v1909,v1911,v1912,v1913,v1959,v1915,v1958)
block b91(v1930:readbuf,v1931:mutbuf,v1932:u64,v1934:u64,v1935:u64,v1936:u64,v1937:u64,v1938:u64,v1942:u64,v1943:u64,v1951:u64,v1952:u64)
  v1960:u64 = const() {"value":9}
  v1961:bool = compare.eq(v1942,v1960)
  branch v1961 b92(v1930,v1931,v1932,v1934,v1935,v1936,v1937,v1938,v1943,v1952) b93(v1930,v1931,v1932,v1934,v1935,v1936,v1937,v1938,v1942,v1951,v1952)
block b92(v1962:readbuf,v1963:mutbuf,v1964:u64,v1966:u64,v1967:u64,v1968:u64,v1969:u64,v1970:u64,v1975:u64,v1984:u64)
  v2008:u64 = const() {"value":0}
  v2009:bool = compare.eq(v1969,v2008)
  v2010:u64 = const() {"value":1}
  v2011:bool = compare.eq(v1969,v2010)
  v2012:u64 = const() {"value":61440}
  v2013:u64 = bit.and(v1975,v2012)
  v2014:u64 = const() {"value":4096}
  v2015:bool = compare.gt(v2013,v2014)
  v2016:bool = bool.and(v2011,v2015)
  v2017:bool = bool.or(v2009,v2016)
  branch v2017 b94(v1962,v1963) b107(v1962,v1963,v1964,v1966,v1967,v1968,v1969,v1970,v1984)
block b93(v1985:readbuf,v1986:mutbuf,v1987:u64,v1989:u64,v1990:u64,v1991:u64,v1992:u64,v1993:u64,v1997:u64,v2006:u64,v2007:u64)
  v2065:u64 = const() {"value":10}
  v2066:bool = compare.eq(v1997,v2065)
  branch v2066 b96(v1985,v1986,v1987,v1989,v1990,v1991,v1992,v1993,v2006,v2007) b107(v1985,v1986,v1987,v1989,v1990,v1991,v1992,v1993,v2007)
block b94(v2018:readbuf,v2019:mutbuf)
  v2064:u64 = const() {"value":0}
  ret(v2064)
block b96(v2067:readbuf,v2068:mutbuf,v2069:u64,v2071:u64,v2072:u64,v2073:u64,v2074:u64,v2075:u64,v2088:u64,v2089:u64)
  v2113:u64 = const() {"value":31}
  v2114:bool = compare.gt(v2088,v2113)
  branch v2114 b98(v2067,v2068) b99(v2067,v2068,v2069,v2071,v2072,v2073,v2074,v2075,v2088,v2089)
block b98(v2115:readbuf,v2116:mutbuf)
  v2161:u64 = const() {"value":0}
  ret(v2161)
block b99(v2138:readbuf,v2139:mutbuf,v2140:u64,v2142:u64,v2143:u64,v2144:u64,v2145:u64,v2146:u64,v2159:u64,v2160:u64)
  v2162:u64 = const() {"value":32}
  v2163:u64 = int.sub.wrap(v2162,v2159)
  v2164:u64 = const() {"value":31}
  v2165:u64 = bit.and(v2163,v2164)
  v2166:u64 = const() {"value":16}
  v2167:u64 = int.shl.checked(v2165,v2166)
  v2168:u64 = bit.or(v2160,v2167)
  v2169:u64 = int.sub.wrap(v2164,v2159)
  v2170:u64 = const() {"value":10}
  v2171:u64 = int.shl.checked(v2169,v2170)
  v2172:u64 = bit.or(v2168,v2171)
  jump b107(v2138,v2139,v2140,v2142,v2143,v2144,v2145,v2146,v2172)
block b107(v2334:readbuf,v2335:mutbuf,v2336:u64,v2338:u64,v2339:u64,v2340:u64,v2341:u64,v2342:u64,v2356:u64)
  v2357:usize = int.cast(v2338) {"mode":"wrap"}
  _ = buffer.store.u64.le(v2335,v2357,v2356)
  v2358:u64 = const() {"value":4}
  v2359:u64 = int.add.wrap(v2338,v2358)
  jump b1(v2334,v2335,v2336,v2359,v2339,v2340,v2341,v2342)
end
fn f2(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:u64 = const() {"value":109156}
  v7:usize = int.cast(v5) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v7,v6)
  v8:u64 = const() {"value":8}
  v9:u64 = const() {"value":1}
  v10:u64 = const() {"value":32}
  v11:u64 = int.shl.checked(v9,v10)
  v12:u64 = bit.or(v4,v11)
  v13:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v13,v12)
  v14:u64 = const() {"value":20}
  v15:u64 = const() {"value":500236121134}
  v16:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v16,v15)
  v17:u64 = const() {"value":36}
  v18:u64 = const() {"value":64}
  v19:u64 = int.sub.wrap(v4,v18)
  v20:u64 = int.shl.checked(v18,v10)
  v21:u64 = bit.or(v19,v20)
  v22:usize = int.cast(v17) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v22,v21)
  v23:u64 = const() {"value":56}
  v24:u64 = const() {"value":1615855648}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v25,v24)
  v26:u64 = const() {"value":12}
  v27:u64 = int.add.wrap(v4,v26)
  v28:u64 = const() {"value":16}
  v29:u64 = int.shl.checked(v10,v28)
  v30:u64 = bit.or(v9,v29)
  v31:u64 = const() {"value":2}
  v32:u64 = int.shl.checked(v31,v10)
  v33:u64 = bit.or(v30,v32)
  v34:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v34,v33)
  v35:u64 = const() {"value":4}
  v36:bool = compare.gt(v3,v8)
  branch v36 b1(v0,v1,v2,v3,v4) b3(v0,v1,v2,v3,v4,v4,v35)
block b1(v37:readbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64)
  v51:u64 = const() {"value":4}
  v52:u64 = const() {"value":32}
  v53:u64 = int.shl.checked(v51,v52)
  v54:usize = int.cast(v41) {"mode":"wrap"}
  _ = buffer.store.u64.le(v38,v54,v53)
  v55:u64 = const() {"value":22}
  v56:u64 = int.add.wrap(v41,v55)
  v57:u64 = const() {"value":5}
  v58:u64 = int.add.wrap(v40,v57)
  jump b3(v37,v38,v39,v40,v41,v56,v58)
block b3(v59:readbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v66:u64 = const() {"value":18}
  v67:u64 = int.add.wrap(v63,v66)
  v68:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v60,v68,v65)
  v69:u64 = const() {"value":0}
  jump b4(v59,v60,v61,v62,v63,v64,v65,v69)
block b4(v70:readbuf,v71:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64)
  v78:bool = compare.lt(v77,v73)
  branch v78 b5(v70,v71,v72,v73,v74,v75,v76,v77) b6(v70,v71,v74,v76)
block b5(v79:readbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64)
  v95:u64 = int.add.wrap(v84,v86)
  v96:u64 = const() {"value":11}
  v97:u64 = int.add.wrap(v81,v96)
  v98:u64 = int.add.wrap(v97,v86)
  v99:usize = int.cast(v98) {"mode":"wrap"}
  v100:u8 = buffer.load(v79,v99)
  v101:u64 = int.cast(v100) {"mode":"wrap"}
  v102:usize = int.cast(v95) {"mode":"wrap"}
  v103:u8 = int.cast(v101) {"mode":"wrap"}
  _ = buffer.store(v80,v102,v103)
  v104:u64 = const() {"value":1}
  v105:u64 = int.add.wrap(v86,v104)
  jump b4(v79,v80,v81,v82,v83,v84,v85,v105)
block b6(v87:readbuf,v88:mutbuf,v91:u64,v93:u64)
  v106:u64 = const() {"value":18}
  v107:u64 = int.add.wrap(v91,v106)
  v108:u64 = int.add.wrap(v107,v93)
  v109:u32 = int.cast(v108) {"mode":"wrap"}
  ret(v109)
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
fn f4(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:u64 = const() {"value":0}
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u64 = buffer.load.u64.le(v0,v2)
  v4:u64 = const() {"value":3257288252468650337}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0) b2(v0,v5)
block b1(v6:readbuf)
  v10:u64 = const() {"value":8}
  v11:usize = int.cast(v10) {"mode":"wrap"}
  v12:u64 = buffer.load.u64.le(v6,v11)
  v13:u64 = const() {"value":3273685299622538869}
  v14:bool = compare.eq(v12,v13)
  jump b2(v6,v14)
block b2(v8:readbuf,v9:bool)
  branch v9 b3(v8) b4(v8,v9)
block b3(v15:readbuf)
  v19:u64 = const() {"value":16}
  v20:usize = int.cast(v19) {"mode":"wrap"}
  v21:u64 = buffer.load.u64.le(v15,v20)
  v22:u64 = const() {"value":7955377262162766188}
  v23:bool = compare.eq(v21,v22)
  jump b4(v15,v23)
block b4(v17:readbuf,v18:bool)
  branch v18 b5(v17) b6(v17,v18)
block b5(v24:readbuf)
  v28:u64 = const() {"value":24}
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u8 = buffer.load(v24,v29)
  v31:u64 = int.cast(v30) {"mode":"wrap"}
  v32:u64 = const() {"value":117}
  v33:bool = compare.eq(v31,v32)
  jump b6(v24,v33)
block b6(v26:readbuf,v27:bool)
  branch v27 b7(v26) b8(v26,v27)
block b7(v34:readbuf)
  v38:u64 = const() {"value":25}
  v39:usize = int.cast(v38) {"mode":"wrap"}
  v40:u8 = buffer.load(v34,v39)
  v41:u64 = int.cast(v40) {"mode":"wrap"}
  v42:u64 = const() {"value":10}
  v43:bool = compare.eq(v41,v42)
  jump b8(v34,v43)
block b8(v36:readbuf,v37:bool)
  branch v37 b9(v36) b10(v36)
block b9(v44:readbuf)
  v46:u64 = const() {"value":26}
  ret(v46)
block b10(v45:readbuf)
  v47:u64 = const() {"value":0}
  v48:usize = int.cast(v47) {"mode":"wrap"}
  v49:u64 = buffer.load.u64.le(v45,v48)
  v50:u64 = const() {"value":3257288252468650337}
  v51:bool = compare.eq(v49,v50)
  branch v51 b11(v45) b12(v45,v51)
block b11(v52:readbuf)
  v56:u64 = const() {"value":8}
  v57:usize = int.cast(v56) {"mode":"wrap"}
  v58:u64 = buffer.load.u64.le(v52,v57)
  v59:u64 = const() {"value":7953688412302502252}
  v60:bool = compare.eq(v58,v59)
  jump b12(v52,v60)
block b12(v54:readbuf,v55:bool)
  branch v55 b13(v54) b14(v54,v55)
block b13(v61:readbuf)
  v65:u64 = const() {"value":16}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u8 = buffer.load(v61,v66)
  v68:u64 = int.cast(v67) {"mode":"wrap"}
  v69:u64 = const() {"value":100}
  v70:bool = compare.eq(v68,v69)
  jump b14(v61,v70)
block b14(v63:readbuf,v64:bool)
  branch v64 b15(v63) b16(v63,v64)
block b15(v71:readbuf)
  v75:u64 = const() {"value":17}
  v76:usize = int.cast(v75) {"mode":"wrap"}
  v77:u8 = buffer.load(v71,v76)
  v78:u64 = int.cast(v77) {"mode":"wrap"}
  v79:u64 = const() {"value":114}
  v80:bool = compare.eq(v78,v79)
  jump b16(v71,v80)
block b16(v73:readbuf,v74:bool)
  branch v74 b17(v73) b18(v73,v74)
block b17(v81:readbuf)
  v85:u64 = const() {"value":18}
  v86:usize = int.cast(v85) {"mode":"wrap"}
  v87:u8 = buffer.load(v81,v86)
  v88:u64 = int.cast(v87) {"mode":"wrap"}
  v89:u64 = const() {"value":111}
  v90:bool = compare.eq(v88,v89)
  jump b18(v81,v90)
block b18(v83:readbuf,v84:bool)
  branch v84 b19(v83) b20(v83,v84)
block b19(v91:readbuf)
  v95:u64 = const() {"value":19}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u8 = buffer.load(v91,v96)
  v98:u64 = int.cast(v97) {"mode":"wrap"}
  v99:u64 = const() {"value":105}
  v100:bool = compare.eq(v98,v99)
  jump b20(v91,v100)
block b20(v93:readbuf,v94:bool)
  branch v94 b21(v93) b22(v93,v94)
block b21(v101:readbuf)
  v105:u64 = const() {"value":20}
  v106:usize = int.cast(v105) {"mode":"wrap"}
  v107:u8 = buffer.load(v101,v106)
  v108:u64 = int.cast(v107) {"mode":"wrap"}
  v109:u64 = const() {"value":100}
  v110:bool = compare.eq(v108,v109)
  jump b22(v101,v110)
block b22(v103:readbuf,v104:bool)
  branch v104 b23(v103) b24(v103,v104)
block b23(v111:readbuf)
  v115:u64 = const() {"value":21}
  v116:usize = int.cast(v115) {"mode":"wrap"}
  v117:u8 = buffer.load(v111,v116)
  v118:u64 = int.cast(v117) {"mode":"wrap"}
  v119:u64 = const() {"value":10}
  v120:bool = compare.eq(v118,v119)
  jump b24(v111,v120)
block b24(v113:readbuf,v114:bool)
  branch v114 b25(v113) b26(v113)
block b25(v121:readbuf)
  v123:u64 = const() {"value":278}
  ret(v123)
block b26(v122:readbuf)
  v124:u64 = const() {"value":0}
  v125:usize = int.cast(v124) {"mode":"wrap"}
  v126:u64 = buffer.load.u64.le(v122,v125)
  v127:u64 = const() {"value":8097803307263554145}
  v128:bool = compare.eq(v126,v127)
  branch v128 b27(v122) b28(v122,v128)
block b27(v129:readbuf)
  v133:u64 = const() {"value":8}
  v134:usize = int.cast(v133) {"mode":"wrap"}
  v135:u64 = buffer.load.u64.le(v129,v134)
  v136:u64 = const() {"value":8026366082445306992}
  v137:bool = compare.eq(v135,v136)
  jump b28(v129,v137)
block b28(v131:readbuf,v132:bool)
  branch v132 b29(v131) b30(v131,v132)
block b29(v138:readbuf)
  v142:u64 = const() {"value":16}
  v143:usize = int.cast(v142) {"mode":"wrap"}
  v144:u8 = buffer.load(v138,v143)
  v145:u64 = int.cast(v144) {"mode":"wrap"}
  v146:u64 = const() {"value":115}
  v147:bool = compare.eq(v145,v146)
  jump b30(v138,v147)
block b30(v140:readbuf,v141:bool)
  branch v141 b31(v140) b32(v140,v141)
block b31(v148:readbuf)
  v152:u64 = const() {"value":17}
  v153:usize = int.cast(v152) {"mode":"wrap"}
  v154:u8 = buffer.load(v148,v153)
  v155:u64 = int.cast(v154) {"mode":"wrap"}
  v156:u64 = const() {"value":49}
  v157:bool = compare.eq(v155,v156)
  jump b32(v148,v157)
block b32(v150:readbuf,v151:bool)
  branch v151 b33(v150) b34(v150,v151)
block b33(v158:readbuf)
  v162:u64 = const() {"value":18}
  v163:usize = int.cast(v162) {"mode":"wrap"}
  v164:u8 = buffer.load(v158,v163)
  v165:u64 = int.cast(v164) {"mode":"wrap"}
  v166:u64 = const() {"value":51}
  v167:bool = compare.eq(v165,v166)
  jump b34(v158,v167)
block b34(v160:readbuf,v161:bool)
  branch v161 b35(v160) b36(v160,v161)
block b35(v168:readbuf)
  v172:u64 = const() {"value":19}
  v173:usize = int.cast(v172) {"mode":"wrap"}
  v174:u8 = buffer.load(v168,v173)
  v175:u64 = int.cast(v174) {"mode":"wrap"}
  v176:u64 = const() {"value":10}
  v177:bool = compare.eq(v175,v176)
  jump b36(v168,v177)
block b36(v170:readbuf,v171:bool)
  branch v171 b37(v170) b38(v170)
block b37(v178:readbuf)
  v180:u64 = const() {"value":532}
  ret(v180)
block b38(v179:readbuf)
  v181:u64 = const() {"value":0}
  v182:usize = int.cast(v181) {"mode":"wrap"}
  v183:u64 = buffer.load.u64.le(v179,v182)
  v184:u64 = const() {"value":8097803307263554145}
  v185:bool = compare.eq(v183,v184)
  branch v185 b39(v179) b40(v179,v185)
block b39(v186:readbuf)
  v190:u64 = const() {"value":8}
  v191:usize = int.cast(v190) {"mode":"wrap"}
  v192:u64 = buffer.load.u64.le(v186,v191)
  v193:u64 = const() {"value":3563314227704065136}
  v194:bool = compare.eq(v192,v193)
  jump b40(v186,v194)
block b40(v188:readbuf,v189:bool)
  branch v189 b41(v188) b42(v188,v189)
block b41(v195:readbuf)
  v199:u64 = const() {"value":16}
  v200:usize = int.cast(v199) {"mode":"wrap"}
  v201:u8 = buffer.load(v195,v200)
  v202:u64 = int.cast(v201) {"mode":"wrap"}
  v203:u64 = const() {"value":54}
  v204:bool = compare.eq(v202,v203)
  jump b42(v195,v204)
block b42(v197:readbuf,v198:bool)
  branch v198 b43(v197) b44(v197,v198)
block b43(v205:readbuf)
  v209:u64 = const() {"value":17}
  v210:usize = int.cast(v209) {"mode":"wrap"}
  v211:u8 = buffer.load(v205,v210)
  v212:u64 = int.cast(v211) {"mode":"wrap"}
  v213:u64 = const() {"value":46}
  v214:bool = compare.eq(v212,v213)
  jump b44(v205,v214)
block b44(v207:readbuf,v208:bool)
  branch v208 b45(v207) b46(v207,v208)
block b45(v215:readbuf)
  v219:u64 = const() {"value":18}
  v220:usize = int.cast(v219) {"mode":"wrap"}
  v221:u8 = buffer.load(v215,v220)
  v222:u64 = int.cast(v221) {"mode":"wrap"}
  v223:u64 = const() {"value":48}
  v224:bool = compare.eq(v222,v223)
  jump b46(v215,v224)
block b46(v217:readbuf,v218:bool)
  branch v218 b47(v217) b48(v217,v218)
block b47(v225:readbuf)
  v229:u64 = const() {"value":19}
  v230:usize = int.cast(v229) {"mode":"wrap"}
  v231:u8 = buffer.load(v225,v230)
  v232:u64 = int.cast(v231) {"mode":"wrap"}
  v233:u64 = const() {"value":10}
  v234:bool = compare.eq(v232,v233)
  jump b48(v225,v234)
block b48(v227:readbuf,v228:bool)
  branch v228 b49(v227) b50(v227)
block b49(v235:readbuf)
  v237:u64 = const() {"value":788}
  ret(v237)
block b50(v236:readbuf)
  v238:u64 = const() {"value":0}
  v239:usize = int.cast(v238) {"mode":"wrap"}
  v240:u64 = buffer.load.u64.le(v236,v239)
  v241:u64 = const() {"value":3257288252468650337}
  v242:bool = compare.eq(v240,v241)
  branch v242 b51(v236) b52(v236,v242)
block b51(v243:readbuf)
  v247:u64 = const() {"value":8}
  v248:usize = int.cast(v247) {"mode":"wrap"}
  v249:u64 = buffer.load.u64.le(v243,v248)
  v250:u64 = const() {"value":8026661835131151216}
  v251:bool = compare.eq(v249,v250)
  jump b52(v243,v251)
block b52(v245:readbuf,v246:bool)
  branch v246 b53(v245) b54(v245,v246)
block b53(v252:readbuf)
  v256:u64 = const() {"value":16}
  v257:usize = int.cast(v256) {"mode":"wrap"}
  v258:u64 = buffer.load.u64.le(v252,v257)
  v259:u64 = const() {"value":748572201198646135}
  v260:bool = compare.eq(v258,v259)
  jump b54(v252,v260)
block b54(v254:readbuf,v255:bool)
  v261:u64 = const() {"value":1048}
  v262:u64 = const() {"value":0}
  v263:u64 = select(v255,v261,v262)
  ret(v263)
end
fn f5(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f6(v0:mutbuf,v1:readbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:readbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":320}
  v8:u64 = int.sub.wrap(v4,v7)
  v9:u64 = const() {"value":7}
  v10:u64 = int.add.wrap(v4,v9)
  v11:u64 = const() {"value":18446744073709551608}
  v12:u64 = bit.and(v10,v11)
  v13:u64 = const() {"value":16}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = const() {"value":0}
  v16:u64 = const() {"value":72057649854544591}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":8}
  v19:u64 = const() {"value":1}
  v20:u64 = const() {"value":32}
  v21:u64 = int.shl.checked(v19,v20)
  v22:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v22,v21)
  v23:u64 = const() {"value":4}
  v24:u64 = const() {"value":280}
  v25:u64 = int.shl.checked(v24,v20)
  v26:u64 = bit.or(v23,v25)
  v27:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":25}
  v29:u64 = const() {"value":152}
  v30:u64 = int.shl.checked(v29,v20)
  v31:u64 = bit.or(v28,v30)
  v32:usize = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v32,v31)
  v33:u64 = const() {"value":64}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v34,v8)
  v35:u64 = const() {"value":72}
  v36:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v7)
  v37:u64 = const() {"value":80}
  v38:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v38,v8)
  v39:u64 = const() {"value":88}
  v40:u64 = int.shl.checked(v9,v20)
  v41:u64 = bit.or(v9,v40)
  v42:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":96}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v44,v19)
  v45:u64 = const() {"value":104}
  v46:u64 = const() {"value":128060447022943}
  v47:usize = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v47,v46)
  v48:u64 = const() {"value":120}
  v49:u64 = const() {"value":92738097012575}
  v50:usize = int.cast(v48) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v50,v49)
  v51:u64 = const() {"value":144}
  v52:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v52,v8)
  v53:u64 = int.shl.checked(v23,v20)
  v54:u64 = bit.or(v7,v53)
  v55:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v55,v54)
  v56:u64 = const() {"value":160}
  v57:usize = int.cast(v56) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v12)
  v58:u64 = const() {"value":168}
  v59:u64 = const() {"value":2147484672}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":184}
  v62:u64 = const() {"value":50}
  v63:u64 = const() {"value":24}
  v64:u64 = int.shl.checked(v63,v20)
  v65:u64 = bit.or(v62,v64)
  v66:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":192}
  v68:u64 = const() {"value":48}
  v69:u64 = int.shl.checked(v6,v68)
  v70:u64 = bit.or(v5,v69)
  v71:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v71,v70)
  v72:u64 = const() {"value":208}
  v73:u64 = const() {"value":2}
  v74:u64 = int.shl.checked(v63,v20)
  v75:u64 = bit.or(v73,v74)
  v76:usize = int.cast(v72) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v76,v75)
  v77:u64 = const() {"value":216}
  v78:u64 = int.shl.checked(v19,v20)
  v79:u64 = bit.or(v12,v78)
  v80:usize = int.cast(v77) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v80,v79)
  v81:u64 = const() {"value":224}
  v82:u64 = const() {"value":3}
  v83:u64 = int.add.wrap(v3,v82)
  v84:u64 = int.shl.checked(v83,v20)
  v85:u64 = bit.or(v14,v84)
  v86:usize = int.cast(v81) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v86,v85)
  v87:u64 = const() {"value":232}
  v88:u64 = const() {"value":11}
  v89:u64 = int.shl.checked(v37,v20)
  v90:u64 = bit.or(v88,v89)
  v91:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v91,v90)
  v92:u64 = const() {"value":248}
  v93:u64 = int.shl.checked(v19,v20)
  v94:usize = int.cast(v92) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v94,v93)
  v95:u64 = const() {"value":256}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v96,v19)
  v97:u64 = const() {"value":15}
  v98:u64 = int.shl.checked(v97,v20)
  v99:u64 = bit.or(v19,v98)
  v100:u64 = const() {"value":40}
  v101:u64 = int.shl.checked(v19,v100)
  v102:u64 = bit.or(v99,v101)
  v103:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v103,v102)
  v104:u64 = int.add.wrap(v14,v19)
  v105:u64 = const() {"value":95}
  v106:usize = int.cast(v104) {"mode":"wrap"}
  v107:u8 = int.cast(v105) {"mode":"wrap"}
  _ = buffer.store(v0,v106,v107)
  jump b1(v0,v1,v2,v3,v14,v15)
block b1(v108:mutbuf,v109:readbuf,v110:u64,v111:u64,v117:u64,v118:u64)
  v119:bool = compare.lt(v118,v111)
  branch v119 b2(v108,v109,v110,v111,v117,v118) b3(v108,v109,v111,v117)
block b2(v120:mutbuf,v121:readbuf,v122:u64,v123:u64,v129:u64,v130:u64)
  v142:u64 = const() {"value":2}
  v143:u64 = int.add.wrap(v129,v142)
  v144:u64 = int.add.wrap(v143,v130)
  v145:u64 = const() {"value":11}
  v146:u64 = int.add.wrap(v122,v145)
  v147:u64 = int.add.wrap(v146,v130)
  v148:usize = int.cast(v147) {"mode":"wrap"}
  v149:u8 = buffer.load(v121,v148)
  v150:u64 = int.cast(v149) {"mode":"wrap"}
  v151:usize = int.cast(v144) {"mode":"wrap"}
  v152:u8 = int.cast(v150) {"mode":"wrap"}
  _ = buffer.store(v120,v151,v152)
  v153:u64 = const() {"value":1}
  v154:u64 = int.add.wrap(v130,v153)
  jump b1(v120,v121,v122,v123,v129,v154)
block b3(v131:mutbuf,v132:readbuf,v134:u64,v140:u64)
  v155:u64 = int.add.wrap(v140,v134)
  v156:u64 = const() {"value":3}
  v157:u64 = int.add.wrap(v155,v156)
  v158:u32 = int.cast(v157) {"mode":"wrap"}
  ret(v158)
end
fn f7(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":7}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = const() {"value":18446744073709551608}
  v8:u64 = bit.and(v6,v7)
  v9:u64 = const() {"value":96}
  v10:u64 = int.add.wrap(v8,v9)
  v11:u64 = int.add.wrap(v10,v3)
  v12:u64 = const() {"value":5}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v1,v13) {"function":"f9"}
  v15:u64 = const() {"value":49}
  v16:u64 = int.add.wrap(v13,v15)
  v17:u64 = int.add.wrap(v16,v5)
  v18:u64 = bit.and(v17,v7)
  v19:u64 = const() {"value":0}
  v20:u64 = const() {"value":282584257676671}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v21,v20)
  v22:u64 = const() {"value":16}
  v23:u64 = const() {"value":1}
  v24:u64 = const() {"value":183}
  v25:u64 = int.shl.checked(v24,v22)
  v26:u64 = bit.or(v23,v25)
  v27:u64 = const() {"value":32}
  v28:u64 = int.shl.checked(v23,v27)
  v29:u64 = bit.or(v26,v28)
  v30:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v30,v29)
  v31:u64 = const() {"value":40}
  v32:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v32,v18)
  v33:u64 = const() {"value":48}
  v34:u64 = const() {"value":64}
  v35:u64 = int.shl.checked(v34,v27)
  v36:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v36,v35)
  v37:u64 = const() {"value":56}
  v38:u64 = int.shl.checked(v34,v22)
  v39:u64 = const() {"value":6}
  v40:u64 = int.shl.checked(v39,v27)
  v41:u64 = bit.or(v38,v40)
  v42:u64 = const() {"value":4}
  v43:u64 = int.shl.checked(v42,v33)
  v44:u64 = bit.or(v41,v43)
  v45:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v45,v44)
  v46:u64 = const() {"value":24}
  v47:u64 = int.add.wrap(v8,v46)
  v48:u64 = const() {"value":3}
  v49:u64 = int.shl.checked(v48,v27)
  v50:u64 = int.shl.checked(v23,v33)
  v51:u64 = bit.or(v49,v50)
  v52:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v52,v51)
  v53:u64 = int.add.wrap(v8,v33)
  v54:u64 = int.shl.checked(v23,v33)
  v55:u64 = bit.or(v23,v54)
  v56:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v56,v55)
  v57:u64 = const() {"value":72}
  v58:u64 = int.add.wrap(v8,v57)
  v59:u64 = const() {"value":18}
  v60:u64 = int.shl.checked(v59,v27)
  v61:u64 = bit.or(v42,v60)
  v62:u64 = int.shl.checked(v23,v33)
  v63:u64 = bit.or(v61,v62)
  v64:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v64,v63)
  v65:u64 = const() {"value":88}
  v66:u64 = int.add.wrap(v8,v65)
  v67:u64 = int.sub.wrap(v4,v34)
  v68:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v68,v67)
  v69:u64 = int.add.wrap(v10,v23)
  v70:u64 = const() {"value":36}
  v71:usize = int.cast(v69) {"mode":"wrap"}
  v72:u8 = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store(v1,v71,v72)
  v73:u64 = const() {"value":2}
  v74:u64 = int.add.wrap(v10,v73)
  v75:u64 = const() {"value":120}
  v76:usize = int.cast(v74) {"mode":"wrap"}
  v77:u8 = int.cast(v75) {"mode":"wrap"}
  _ = buffer.store(v1,v76,v77)
  jump b1(v0,v1,v2,v3,v4,v8,v10,v13,v18,v19)
block b1(v78:readbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64)
  v88:bool = compare.lt(v87,v81)
  branch v88 b2(v78,v79,v80,v81,v82,v83,v84,v85,v86,v87) b3(v78,v79,v81,v82,v83,v84,v85,v86)
block b2(v89:readbuf,v90:mutbuf,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v109:u64 = const() {"value":4}
  v110:u64 = int.add.wrap(v95,v109)
  v111:u64 = int.add.wrap(v110,v98)
  v112:u64 = const() {"value":11}
  v113:u64 = int.add.wrap(v91,v112)
  v114:u64 = int.add.wrap(v113,v98)
  v115:usize = int.cast(v114) {"mode":"wrap"}
  v116:u8 = buffer.load(v89,v115)
  v117:u64 = int.cast(v116) {"mode":"wrap"}
  v118:usize = int.cast(v111) {"mode":"wrap"}
  v119:u8 = int.cast(v117) {"mode":"wrap"}
  _ = buffer.store(v90,v118,v119)
  v120:u64 = const() {"value":1}
  v121:u64 = int.add.wrap(v98,v120)
  jump b1(v89,v90,v91,v92,v93,v94,v95,v96,v97,v121)
block b3(v99:readbuf,v100:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64)
  v122:u64 = const() {"value":1}
  v123:u64 = const() {"value":6}
  v124:u64 = const() {"value":64}
  v125:u64 = int.sub.wrap(v103,v124)
  v126:u64 = const() {"value":0}
  v127:u64 = const() {"value":16}
  v128:u64 = call(v100,v107,v122,v122,v122,v123,v124,v125,v126,v127,v126) {"function":"f8"}
  v129:u64 = const() {"value":2}
  v130:u64 = const() {"value":7}
  v131:u64 = const() {"value":96}
  v132:u64 = const() {"value":3}
  v133:u64 = const() {"value":32}
  v134:u64 = int.shl.checked(v132,v133)
  v135:u64 = bit.or(v132,v134)
  v136:u64 = const() {"value":8}
  v137:u64 = const() {"value":24}
  v138:u64 = call(v100,v107,v129,v130,v129,v126,v104,v131,v135,v136,v137) {"function":"f8"}
  v139:u64 = const() {"value":15}
  v140:u64 = const() {"value":5}
  v141:u64 = int.add.wrap(v102,v140)
  v142:u64 = call(v100,v107,v132,v139,v132,v126,v105,v141,v126,v122,v126) {"function":"f8"}
  v143:u64 = const() {"value":4}
  v144:u64 = const() {"value":23}
  v145:u64 = const() {"value":49}
  v146:u64 = call(v100,v107,v143,v144,v132,v126,v106,v145,v126,v122,v126) {"function":"f8"}
  v147:u64 = const() {"value":33}
  v148:u64 = int.add.wrap(v106,v145)
  v149:u64 = call(v100,v107,v140,v147,v122,v126,v148,v126,v126,v122,v126) {"function":"f8"}
  v150:u64 = const() {"value":384}
  v151:u64 = int.add.wrap(v107,v150)
  v152:u32 = int.cast(v151) {"mode":"wrap"}
  ret(v152)
end
fn f8(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64)
  v11:u64 = const() {"value":64}
  v12:u64 = int.mul.wrap(v2,v11)
  v13:u64 = int.add.wrap(v1,v12)
  v14:u64 = const() {"value":32}
  v15:u64 = int.shl.checked(v4,v14)
  v16:u64 = bit.or(v3,v15)
  v17:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":8}
  v19:u64 = int.add.wrap(v13,v18)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v5)
  v21:u64 = const() {"value":24}
  v22:u64 = int.add.wrap(v13,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v23,v6)
  v24:u64 = int.add.wrap(v13,v14)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v7)
  v26:u64 = const() {"value":40}
  v27:u64 = int.add.wrap(v13,v26)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v28,v8)
  v29:u64 = const() {"value":48}
  v30:u64 = int.add.wrap(v13,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v31,v9)
  v32:u64 = const() {"value":56}
  v33:u64 = int.add.wrap(v13,v32)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v34,v10)
  v35:u64 = const() {"value":0}
  ret(v35)
end
fn f9(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v20:u64 = const() {"value":5129148576381677056}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":7738135737529095502}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v28,v2)
  ret(v2)
end
