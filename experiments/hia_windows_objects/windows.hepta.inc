hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":400}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4,v6)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64,v11:bool)
  v17:u64 = const() {"value":1048576}
  v18:bool = compare.gt(v10,v17)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15,v16)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64,v23:bool)
  v29:usize = buffer.len(v20)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":4194304}
  v32:bool = compare.lt(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b6(v24,v25,v26,v27,v28) b5(v24,v25,v26,v27,v28)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:bool)
  v43:usize = buffer.len(v35)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:u64 = const() {"value":4194304}
  v46:bool = compare.lt(v44,v45)
  jump b6(v33,v34,v35,v36,v46)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:bool)
  branch v42 b7(v38,v39,v40,v41) b8(v38,v39,v40,v41)
block b7(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:u64)
  v55:u64 = const() {"value":4294967295}
  v56:u32 = int.cast(v55) {"mode":"wrap"}
  ret(v56)
block b8(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64)
  v57:u64 = const() {"value":0}
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u64 = buffer.load.u64.le(v51,v58)
  v60:u64 = const() {"value":282584257676671}
  v61:bool = compare.ne(v59,v60)
  branch v61 b10(v51,v52,v53,v54,v61) b9(v51,v52,v53,v54,v61)
block b9(v62:readbuf,v63:mutbuf,v64:mutbuf,v65:u64,v66:bool)
  v72:u64 = const() {"value":16}
  v73:usize = int.cast(v72) {"mode":"wrap"}
  v74:u64 = buffer.load.u64.le(v62,v73)
  v75:u64 = const() {"value":4306960385}
  v76:bool = compare.ne(v74,v75)
  jump b10(v62,v63,v64,v65,v76)
block b10(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:bool)
  branch v71 b11(v67,v68,v69,v70) b12(v67,v68,v69,v70)
block b11(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64)
  v85:u64 = const() {"value":4294967295}
  v86:u32 = int.cast(v85) {"mode":"wrap"}
  ret(v86)
block b12(v81:readbuf,v82:mutbuf,v83:mutbuf,v84:u64)
  v87:u64 = const() {"value":40}
  v88:usize = int.cast(v87) {"mode":"wrap"}
  v89:u64 = buffer.load.u64.le(v81,v88)
  v90:u64 = const() {"value":80}
  v91:bool = compare.lt(v89,v90)
  v92:u64 = const() {"value":320}
  v93:u64 = int.add.wrap(v89,v92)
  v94:bool = compare.ne(v93,v84)
  v95:bool = bool.or(v91,v94)
  v96:bool = compare.gt(v89,v84)
  v97:bool = bool.or(v95,v96)
  branch v97 b13(v81,v82,v83,v84,v89) b14(v81,v82,v83,v84,v89)
block b13(v98:readbuf,v99:mutbuf,v100:mutbuf,v101:u64,v102:u64)
  v108:u64 = const() {"value":4294967295}
  v109:u32 = int.cast(v108) {"mode":"wrap"}
  ret(v109)
block b14(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64,v107:u64)
  v110:u64 = const() {"value":96}
  v111:u64 = int.add.wrap(v107,v110)
  v112:usize = int.cast(v111) {"mode":"wrap"}
  v113:u64 = buffer.load.u64.le(v103,v112)
  v114:u64 = const() {"value":152}
  v115:u64 = int.add.wrap(v107,v114)
  v116:usize = int.cast(v115) {"mode":"wrap"}
  v117:u64 = buffer.load.u64.le(v103,v116)
  v118:u64 = const() {"value":160}
  v119:u64 = int.add.wrap(v107,v118)
  v120:usize = int.cast(v119) {"mode":"wrap"}
  v121:u64 = buffer.load.u64.le(v103,v120)
  v122:u64 = const() {"value":216}
  v123:u64 = int.add.wrap(v107,v122)
  v124:usize = int.cast(v123) {"mode":"wrap"}
  v125:u64 = buffer.load.u64.le(v103,v124)
  v126:u64 = const() {"value":16}
  v127:bool = compare.lt(v113,v126)
  v128:u64 = const() {"value":64}
  v129:u64 = int.sub.wrap(v107,v128)
  v130:bool = compare.gt(v113,v129)
  v131:bool = bool.or(v127,v130)
  v132:u64 = const() {"value":3}
  v133:u64 = bit.and(v113,v132)
  v134:u64 = const() {"value":0}
  v135:bool = compare.ne(v133,v134)
  v136:bool = bool.or(v131,v135)
  branch v136 b15(v103,v104,v105,v106,v107,v113,v117,v121,v125) b16(v103,v104,v105,v106,v107,v113,v117,v121,v125)
block b15(v137:readbuf,v138:mutbuf,v139:mutbuf,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64,v145:u64)
  v155:u64 = const() {"value":4294967295}
  v156:u32 = int.cast(v155) {"mode":"wrap"}
  ret(v156)
block b16(v146:readbuf,v147:mutbuf,v148:mutbuf,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64)
  v157:u64 = const() {"value":88}
  v158:u64 = int.add.wrap(v150,v157)
  v159:usize = int.cast(v158) {"mode":"wrap"}
  v160:u64 = buffer.load.u64.le(v146,v159)
  v161:u64 = const() {"value":64}
  v162:bool = compare.ne(v160,v161)
  branch v162 b18(v146,v147,v148,v149,v150,v151,v152,v153,v154,v162) b17(v146,v147,v148,v149,v150,v151,v152,v153,v154,v162)
block b17(v163:readbuf,v164:mutbuf,v165:mutbuf,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64,v172:bool)
  v183:u64 = const() {"value":64}
  v184:u64 = int.add.wrap(v183,v168)
  v185:bool = compare.lt(v169,v184)
  jump b18(v163,v164,v165,v166,v167,v168,v169,v170,v171,v185)
block b18(v173:readbuf,v174:mutbuf,v175:mutbuf,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:bool)
  branch v182 b20(v173,v174,v175,v176,v177,v178,v179,v180,v181,v182) b19(v173,v174,v175,v176,v177,v178,v179,v180,v181,v182)
block b19(v186:readbuf,v187:mutbuf,v188:mutbuf,v189:u64,v190:u64,v191:u64,v192:u64,v193:u64,v194:u64,v195:bool)
  v206:bool = compare.gt(v192,v190)
  jump b20(v186,v187,v188,v189,v190,v191,v192,v193,v194,v206)
block b20(v196:readbuf,v197:mutbuf,v198:mutbuf,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:bool)
  branch v205 b21(v196,v197,v198,v199,v200,v201,v202,v203,v204) b22(v196,v197,v198,v199,v200,v201,v202,v203,v204)
block b21(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64)
  v225:u64 = const() {"value":4294967295}
  v226:u32 = int.cast(v225) {"mode":"wrap"}
  ret(v226)
block b22(v216:readbuf,v217:mutbuf,v218:mutbuf,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64)
  v227:u64 = const() {"value":48}
  v228:bool = compare.lt(v223,v227)
  v229:u64 = const() {"value":24576}
  v230:bool = compare.gt(v223,v229)
  v231:bool = bool.or(v228,v230)
  v232:u64 = int.sub.wrap(v220,v222)
  v233:bool = compare.gt(v223,v232)
  v234:bool = bool.or(v231,v233)
  v235:u64 = int.add.wrap(v222,v223)
  v236:bool = compare.lt(v224,v235)
  v237:bool = bool.or(v234,v236)
  v238:bool = compare.ge(v224,v220)
  v239:bool = bool.or(v237,v238)
  branch v239 b23(v216,v217,v218,v219,v220,v221,v222,v223,v224) b24(v216,v217,v218,v219,v220,v221,v222,v223,v224)
block b23(v240:readbuf,v241:mutbuf,v242:mutbuf,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64)
  v258:u64 = const() {"value":4294967295}
  v259:u32 = int.cast(v258) {"mode":"wrap"}
  ret(v259)
block b24(v249:readbuf,v250:mutbuf,v251:mutbuf,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64)
  v260:u64 = const() {"value":0}
  v261:u64 = const() {"value":4194304}
  v262:usize = int.cast(v260) {"mode":"wrap"}
  v263:usize = int.cast(v261) {"mode":"wrap"}
  v264:u8 = int.cast(v260) {"mode":"wrap"}
  _ = buffer.fill_range(v250,v262,v263,v264)
  v265:u64 = call(v249,v250,v251,v254) {"function":"f3"}
  v266:u64 = const() {"value":1}
  v267:bool = compare.lt(v265,v266)
  v268:u64 = const() {"value":1024}
  v269:bool = compare.gt(v265,v268)
  v270:bool = bool.or(v267,v269)
  branch v270 b25(v249,v250,v251,v252,v253,v254,v255,v256,v257,v265) b26(v249,v250,v251,v252,v253,v254,v255,v256,v257,v265)
block b25(v271:readbuf,v272:mutbuf,v273:mutbuf,v274:u64,v275:u64,v276:u64,v277:u64,v278:u64,v279:u64,v280:u64)
  v291:u64 = const() {"value":4294967295}
  v292:u32 = int.cast(v291) {"mode":"wrap"}
  ret(v292)
block b26(v281:readbuf,v282:mutbuf,v283:mutbuf,v284:u64,v285:u64,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64)
  v293:u64 = const() {"value":2097152}
  v294:u64 = const() {"value":32}
  v295:u64 = int.mul.wrap(v290,v294)
  v296:u64 = int.add.wrap(v293,v295)
  v297:usize = int.cast(v296) {"mode":"wrap"}
  v298:u64 = buffer.load.u64.le(v283,v297)
  v299:u64 = call(v281,v282,v283,v286) {"function":"f4"}
  v300:u64 = const() {"value":1}
  v301:bool = compare.ne(v299,v300)
  branch v301 b27(v281,v282,v283,v284,v285,v286,v287,v288,v289,v290,v298) b28(v281,v282,v283,v284,v285,v286,v287,v288,v289,v290,v298)
block b27(v302:readbuf,v303:mutbuf,v304:mutbuf,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v312:u64)
  v324:u64 = const() {"value":4294967295}
  v325:u32 = int.cast(v324) {"mode":"wrap"}
  ret(v325)
block b28(v313:readbuf,v314:mutbuf,v315:mutbuf,v316:u64,v317:u64,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64)
  v326:u64 = const() {"value":140}
  v327:u64 = int.add.wrap(v326,v323)
  v328:u64 = call(v314,v315,v322,v327) {"function":"f5"}
  v329:bool = compare.le(v328,v327)
  v330:u64 = const() {"value":3145728}
  v331:bool = compare.gt(v328,v330)
  v332:bool = bool.or(v329,v331)
  branch v332 b29(v313,v314,v315,v316,v317,v318,v319,v320,v321,v322,v323,v327,v328) b30(v313,v314,v315,v316,v317,v318,v319,v320,v321,v322,v323,v327,v328)
block b29(v333:readbuf,v334:mutbuf,v335:mutbuf,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v344:u64,v345:u64)
  v359:u64 = const() {"value":4294967295}
  v360:u32 = int.cast(v359) {"mode":"wrap"}
  ret(v360)
block b30(v346:readbuf,v347:mutbuf,v348:mutbuf,v349:u64,v350:u64,v351:u64,v352:u64,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64)
  v361:u64 = const() {"value":8}
  v362:u64 = int.mul.wrap(v355,v361)
  v363:u64 = int.add.wrap(v358,v362)
  v364:u64 = const() {"value":20}
  v365:u64 = int.mul.wrap(v355,v364)
  v366:u64 = int.add.wrap(v363,v365)
  v367:u64 = const() {"value":0}
  jump b31(v346,v347,v348,v349,v350,v351,v352,v353,v354,v355,v356,v357,v358,v363,v366,v367)
block b31(v368:readbuf,v369:mutbuf,v370:mutbuf,v371:u64,v372:u64,v373:u64,v374:u64,v375:u64,v376:u64,v377:u64,v378:u64,v379:u64,v380:u64,v381:u64,v382:u64,v383:u64)
  v384:bool = compare.lt(v383,v377)
  branch v384 b32(v368,v369,v370,v371,v372,v373,v374,v375,v376,v377,v378,v379,v380,v381,v382,v383) b33(v368,v369,v370,v371,v372,v373,v374,v375,v376,v377,v378,v379,v380,v381,v382,v383)
block b32(v385:readbuf,v386:mutbuf,v387:mutbuf,v388:u64,v389:u64,v390:u64,v391:u64,v392:u64,v393:u64,v394:u64,v395:u64,v396:u64,v397:u64,v398:u64,v399:u64,v400:u64)
  v417:u64 = const() {"value":2097152}
  v418:u64 = const() {"value":32}
  v419:u64 = int.mul.wrap(v400,v418)
  v420:u64 = int.add.wrap(v417,v419)
  v421:u64 = const() {"value":8}
  v422:u64 = int.mul.wrap(v400,v421)
  v423:u64 = int.add.wrap(v397,v422)
  v424:usize = int.cast(v420) {"mode":"wrap"}
  v425:u64 = buffer.load.u64.le(v387,v424)
  v426:u64 = const() {"value":24}
  v427:u64 = int.add.wrap(v420,v426)
  v428:usize = int.cast(v427) {"mode":"wrap"}
  v429:u64 = buffer.load.u64.le(v387,v428)
  v430:u64 = int.shl.checked(v429,v418)
  v431:u64 = bit.or(v425,v430)
  v432:usize = int.cast(v423) {"mode":"wrap"}
  _ = buffer.store.u64.le(v386,v432,v431)
  v433:u64 = const() {"value":20}
  v434:u64 = int.mul.wrap(v400,v433)
  v435:u64 = int.add.wrap(v398,v434)
  v436:usize = int.cast(v435) {"mode":"wrap"}
  _ = buffer.store.u64.le(v386,v436,v422)
  v437:u64 = int.add.wrap(v435,v421)
  v438:u64 = const() {"value":2}
  v439:u64 = const() {"value":4}
  v440:u64 = int.add.wrap(v422,v439)
  v441:u64 = const() {"value":16}
  v442:u64 = int.shl.checked(v440,v441)
  v443:u64 = bit.or(v438,v442)
  v444:u64 = const() {"value":1}
  v445:u64 = const() {"value":48}
  v446:u64 = int.shl.checked(v444,v445)
  v447:u64 = bit.or(v443,v446)
  v448:usize = int.cast(v437) {"mode":"wrap"}
  _ = buffer.store.u64.le(v386,v448,v447)
  v449:u64 = int.add.wrap(v435,v441)
  v450:u64 = int.shl.checked(v438,v441)
  v451:usize = int.cast(v449) {"mode":"wrap"}
  _ = buffer.store.u64.le(v386,v451,v450)
  v452:u64 = int.add.wrap(v400,v444)
  jump b31(v385,v386,v387,v388,v389,v390,v391,v392,v393,v394,v395,v396,v397,v398,v399,v452)
block b33(v401:readbuf,v402:mutbuf,v403:mutbuf,v404:u64,v405:u64,v406:u64,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v412:u64,v413:u64,v414:u64,v415:u64,v416:u64)
  v453:u64 = const() {"value":20}
  v454:u64 = const() {"value":500236121134}
  v455:u64 = const() {"value":140}
  v456:u64 = const() {"value":1615855648}
  v457:u64 = call(v402,v453,v454,v455,v411,v456) {"function":"f2"}
  v458:u64 = const() {"value":60}
  v459:u64 = const() {"value":107152478074926}
  v460:u64 = int.sub.wrap(v413,v412)
  v461:u64 = const() {"value":1076887616}
  v462:u64 = call(v402,v458,v459,v412,v460,v461) {"function":"f2"}
  v463:u64 = const() {"value":100}
  v464:u64 = const() {"value":107152478072878}
  v465:u64 = const() {"value":8}
  v466:u64 = int.mul.wrap(v410,v465)
  v467:u64 = call(v402,v463,v464,v413,v466,v461) {"function":"f2"}
  v468:u64 = const() {"value":124}
  v469:usize = int.cast(v468) {"mode":"wrap"}
  _ = buffer.store.u64.le(v402,v469,v414)
  v470:u64 = const() {"value":132}
  v471:u64 = const() {"value":2}
  v472:u64 = int.mul.wrap(v410,v471)
  v473:u64 = call(v402,v470,v472) {"function":"f1"}
  v474:u64 = call(v401,v402,v403,v407,v408,v409,v415,v406) {"function":"f6"}
  v475:u32 = int.cast(v474) {"mode":"wrap"}
  ret(v475)
end
fn f1(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f2(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v2)
  v7:u64 = const() {"value":16}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = const() {"value":32}
  v10:u64 = int.shl.checked(v3,v9)
  v11:u64 = bit.or(v4,v10)
  v12:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":36}
  v14:u64 = int.add.wrap(v1,v13)
  v15:u64 = call(v0,v14,v5) {"function":"f1"}
  v16:u64 = const() {"value":1}
  ret(v16)
end
fn f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":64}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v0,v5)
  v7:u64 = const() {"value":4294967295}
  v8:u64 = bit.and(v6,v7)
  v9:u64 = const() {"value":2847898621}
  v10:bool = compare.eq(v8,v9)
  v11:u64 = const() {"value":1}
  v12:u64 = const() {"value":2}
  v13:u64 = select(v10,v11,v12)
  v14:u64 = const() {"value":0}
  v15:u64 = const() {"value":2162688}
  jump b1(v0,v1,v2,v3,v13,v14,v14,v14,v15)
block b1(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64)
  v25:bool = compare.lt(v21,v19)
  branch v25 b2(v16,v17,v18,v19,v20,v21,v22,v23,v24) b3(v16,v17,v18,v19,v20,v21,v22,v23,v24)
block b2(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64)
  v44:u64 = const() {"value":64}
  v45:u64 = int.add.wrap(v31,v44)
  v46:usize = int.cast(v45) {"mode":"wrap"}
  v47:u64 = buffer.load.u64.le(v26,v46)
  v48:u64 = const() {"value":4294967295}
  v49:u64 = bit.and(v47,v48)
  v50:u64 = const() {"value":2}
  v51:u64 = int.mul.wrap(v31,v50)
  v52:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v28,v52,v32)
  v53:u64 = const() {"value":10448355523509058557}
  v54:bool = compare.eq(v47,v53)
  v55:u64 = const() {"value":17942345308411267071}
  v56:bool = compare.eq(v47,v55)
  v57:bool = bool.or(v54,v56)
  branch v57 b4(v26,v27,v28,v29,v30,v31,v32,v33,v34,v47,v49) b5(v26,v27,v28,v29,v30,v31,v32,v33,v34,v47,v49)
block b3(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64)
  v834:bool = compare.ne(v40,v38)
  branch v834 b55(v35,v36,v37,v38,v39,v40,v41,v42,v43) b56(v35,v36,v37,v38,v39,v40,v41,v42,v43)
block b4(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64)
  v80:u64 = const() {"value":1024}
  v81:bool = compare.ge(v65,v80)
  branch v81 b6(v58,v59,v60,v61,v62,v63,v64,v65,v66,v67,v68) b7(v58,v59,v60,v61,v62,v63,v64,v65,v66,v67,v68)
block b5(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64)
  v363:u64 = const() {"value":2432697279}
  v364:bool = compare.eq(v79,v363)
  v365:u64 = const() {"value":4181722110}
  v366:bool = compare.eq(v79,v365)
  v367:bool = bool.or(v364,v366)
  branch v367 b23(v69,v70,v71,v72,v73,v74,v75,v76,v77,v78,v79) b24(v69,v70,v71,v72,v73,v74,v75,v76,v77,v78,v79)
block b6(v82:readbuf,v83:mutbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v104:u64 = const() {"value":0}
  ret(v104)
block b7(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64)
  v105:u64 = const() {"value":0}
  v106:u64 = const() {"value":1}
  v107:bool = compare.eq(v97,v106)
  branch v107 b8(v93,v94,v95,v96,v97,v98,v99,v100,v101,v102,v103,v105) b9(v93,v94,v95,v96,v97,v98,v99,v100,v101,v102,v103,v105)
block b8(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64)
  v132:u64 = const() {"value":72}
  v133:u64 = int.add.wrap(v113,v132)
  v134:usize = int.cast(v133) {"mode":"wrap"}
  v135:u64 = buffer.load.u64.le(v108,v134)
  v136:u64 = const() {"value":4294967295}
  v137:u64 = bit.and(v135,v136)
  v138:u64 = const() {"value":10448355523509058557}
  v139:bool = compare.ne(v117,v138)
  v140:u64 = const() {"value":4290774015}
  v141:u64 = bit.and(v137,v140)
  v142:u64 = const() {"value":3510633471}
  v143:bool = compare.ne(v141,v142)
  v144:bool = bool.or(v139,v143)
  branch v144 b10(v108,v109,v110,v111,v112,v113,v114,v115,v116,v117,v118,v119,v137) b11(v108,v109,v110,v111,v112,v113,v114,v115,v116,v117,v118,v119,v137)
block b9(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:u64,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64,v130:u64,v131:u64)
  jump b12(v120,v121,v122,v123,v124,v125,v126,v127,v128,v129,v130,v131)
block b10(v145:readbuf,v146:mutbuf,v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v156:u64,v157:u64)
  v171:u64 = const() {"value":0}
  ret(v171)
block b11(v158:readbuf,v159:mutbuf,v160:mutbuf,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64)
  v172:u64 = const() {"value":10}
  v173:u64 = int.shr.checked(v170,v172)
  v174:u64 = const() {"value":4095}
  v175:u64 = bit.and(v173,v174)
  v176:u64 = const() {"value":12}
  v177:u64 = int.add.wrap(v163,v176)
  jump b17(v158,v159,v160,v161,v162,v177,v164,v165,v166,v167,v168,v175)
block b12(v178:readbuf,v179:mutbuf,v180:mutbuf,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64,v189:u64)
  v190:bool = compare.lt(v183,v181)
  branch v190 b13(v178,v179,v180,v181,v182,v183,v184,v185,v186,v187,v188,v189,v190) b14(v178,v179,v180,v181,v182,v183,v184,v185,v186,v187,v188,v189,v190)
block b13(v191:readbuf,v192:mutbuf,v193:mutbuf,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64,v202:u64,v203:bool)
  v217:u64 = const() {"value":64}
  v218:u64 = int.add.wrap(v196,v217)
  v219:usize = int.cast(v218) {"mode":"wrap"}
  v220:u64 = buffer.load.u64.le(v191,v219)
  v221:u64 = const() {"value":17942345308411267071}
  v222:bool = compare.eq(v220,v221)
  jump b14(v191,v192,v193,v194,v195,v196,v197,v198,v199,v200,v201,v202,v222)
block b14(v204:readbuf,v205:mutbuf,v206:mutbuf,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:bool)
  branch v216 b15(v204,v205,v206,v207,v208,v209,v210,v211,v212,v213,v214,v215) b16(v204,v205,v206,v207,v208,v209,v210,v211,v212,v213,v214,v215)
block b15(v223:readbuf,v224:mutbuf,v225:mutbuf,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64)
  v247:u64 = const() {"value":1}
  v248:u64 = int.add.wrap(v234,v247)
  v249:u64 = const() {"value":8}
  v250:u64 = int.add.wrap(v228,v249)
  jump b12(v223,v224,v225,v226,v227,v250,v229,v230,v231,v232,v233,v248)
block b16(v235:readbuf,v236:mutbuf,v237:mutbuf,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64)
  jump b17(v235,v236,v237,v238,v239,v240,v241,v242,v243,v244,v245,v246)
block b17(v251:readbuf,v252:mutbuf,v253:mutbuf,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64)
  v263:u64 = const() {"value":1}
  v264:bool = compare.lt(v262,v263)
  v265:u64 = const() {"value":16}
  v266:bool = compare.gt(v262,v265)
  v267:bool = bool.or(v264,v266)
  branch v267 b18(v251,v252,v253,v254,v255,v256,v257,v258,v259,v260,v261,v262) b19(v251,v252,v253,v254,v255,v256,v257,v258,v259,v260,v261,v262)
block b18(v268:readbuf,v269:mutbuf,v270:mutbuf,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64,v276:u64,v277:u64,v278:u64,v279:u64)
  v292:u64 = const() {"value":0}
  ret(v292)
block b19(v280:readbuf,v281:mutbuf,v282:mutbuf,v283:u64,v284:u64,v285:u64,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64,v291:u64)
  v293:u64 = const() {"value":2097152}
  v294:u64 = const() {"value":32}
  v295:u64 = int.mul.wrap(v294,v287)
  v296:u64 = int.add.wrap(v293,v295)
  v297:usize = int.cast(v296) {"mode":"wrap"}
  _ = buffer.store.u64.le(v282,v297,v286)
  v298:u64 = const() {"value":8}
  v299:u64 = int.add.wrap(v296,v298)
  v300:usize = int.cast(v299) {"mode":"wrap"}
  _ = buffer.store.u64.le(v282,v300,v291)
  v301:u64 = const() {"value":16}
  v302:u64 = int.add.wrap(v296,v301)
  v303:usize = int.cast(v302) {"mode":"wrap"}
  _ = buffer.store.u64.le(v282,v303,v288)
  v304:u64 = const() {"value":1}
  v305:u64 = int.add.wrap(v287,v304)
  v306:u64 = const() {"value":140}
  v307:u64 = int.add.wrap(v306,v286)
  v308:u64 = const() {"value":10448355523509058557}
  v309:usize = int.cast(v307) {"mode":"wrap"}
  _ = buffer.store.u64.le(v281,v309,v308)
  v310:u64 = int.add.wrap(v286,v298)
  v311:u64 = const() {"value":0}
  jump b20(v280,v281,v282,v283,v284,v285,v310,v305,v288,v289,v290,v291,v296,v311)
block b20(v312:readbuf,v313:mutbuf,v314:mutbuf,v315:u64,v316:u64,v317:u64,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64,v324:u64,v325:u64)
  v326:bool = compare.lt(v325,v323)
  branch v326 b21(v312,v313,v314,v315,v316,v317,v318,v319,v320,v321,v322,v323,v324,v325) b22(v312,v313,v314,v315,v316,v317,v318,v319,v320,v321,v322,v323,v324,v325)
block b21(v327:readbuf,v328:mutbuf,v329:mutbuf,v330:u64,v331:u64,v332:u64,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64)
  v355:u64 = const() {"value":140}
  v356:u64 = int.add.wrap(v355,v333)
  v357:u64 = const() {"value":17942345312706234367}
  v358:usize = int.cast(v356) {"mode":"wrap"}
  _ = buffer.store.u64.le(v328,v358,v357)
  v359:u64 = const() {"value":8}
  v360:u64 = int.add.wrap(v333,v359)
  v361:u64 = const() {"value":1}
  v362:u64 = int.add.wrap(v340,v361)
  jump b20(v327,v328,v329,v330,v331,v332,v360,v334,v335,v336,v337,v338,v339,v362)
block b22(v341:readbuf,v342:mutbuf,v343:mutbuf,v344:u64,v345:u64,v346:u64,v347:u64,v348:u64,v349:u64,v350:u64,v351:u64,v352:u64,v353:u64,v354:u64)
  jump b54(v341,v342,v343,v344,v345,v346,v347,v348,v349,v350,v351)
block b23(v368:readbuf,v369:mutbuf,v370:mutbuf,v371:u64,v372:u64,v373:u64,v374:u64,v375:u64,v376:u64,v377:u64,v378:u64)
  v390:u64 = const() {"value":0}
  v391:bool = compare.eq(v375,v390)
  branch v391 b26(v368,v369,v370,v371,v372,v373,v374,v375,v376,v377,v378,v391) b25(v368,v369,v370,v371,v372,v373,v374,v375,v376,v377,v378,v391)
block b24(v379:readbuf,v380:mutbuf,v381:mutbuf,v382:u64,v383:u64,v384:u64,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64)
  v613:u64 = const() {"value":15168136502136801984}
  v614:bool = compare.eq(v388,v613)
  branch v614 b40(v379,v380,v381,v382,v383,v384,v385,v386,v387,v388,v389) b41(v379,v380,v381,v382,v383,v384,v385,v386,v387,v388,v389)
block b25(v392:readbuf,v393:mutbuf,v394:mutbuf,v395:u64,v396:u64,v397:u64,v398:u64,v399:u64,v400:u64,v401:u64,v402:u64,v403:bool)
  v416:u64 = const() {"value":3145728}
  v417:bool = compare.ge(v400,v416)
  jump b26(v392,v393,v394,v395,v396,v397,v398,v399,v400,v401,v402,v417)
block b26(v404:readbuf,v405:mutbuf,v406:mutbuf,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v412:u64,v413:u64,v414:u64,v415:bool)
  branch v415 b28(v404,v405,v406,v407,v408,v409,v410,v411,v412,v413,v414,v415) b27(v404,v405,v406,v407,v408,v409,v410,v411,v412,v413,v414,v415)
block b27(v418:readbuf,v419:mutbuf,v420:mutbuf,v421:u64,v422:u64,v423:u64,v424:u64,v425:u64,v426:u64,v427:u64,v428:u64,v429:bool)
  v442:u64 = const() {"value":72}
  v443:u64 = int.add.wrap(v423,v442)
  v444:usize = int.cast(v443) {"mode":"wrap"}
  v445:u64 = buffer.load.u64.le(v418,v444)
  v446:u64 = const() {"value":4294967295}
  v447:u64 = bit.and(v445,v446)
  v448:u64 = const() {"value":3596551104}
  v449:bool = compare.ne(v447,v448)
  jump b28(v418,v419,v420,v421,v422,v423,v424,v425,v426,v427,v428,v449)
block b28(v430:readbuf,v431:mutbuf,v432:mutbuf,v433:u64,v434:u64,v435:u64,v436:u64,v437:u64,v438:u64,v439:u64,v440:u64,v441:bool)
  branch v441 b29(v430,v431,v432,v433,v434,v435,v436,v437,v438,v439,v440) b30(v430,v431,v432,v433,v434,v435,v436,v437,v438,v439,v440)
block b29(v450:readbuf,v451:mutbuf,v452:mutbuf,v453:u64,v454:u64,v455:u64,v456:u64,v457:u64,v458:u64,v459:u64,v460:u64)
  v472:u64 = const() {"value":0}
  ret(v472)
block b30(v461:readbuf,v462:mutbuf,v463:mutbuf,v464:u64,v465:u64,v466:u64,v467:u64,v468:u64,v469:u64,v470:u64,v471:u64)
  v473:u64 = const() {"value":1}
  v474:bool = compare.eq(v465,v473)
  branch v474 b31(v461,v462,v463,v464,v465,v466,v467,v468,v469,v470,v471) b32(v461,v462,v463,v464,v465,v466,v467,v468,v469,v470,v471)
block b31(v475:readbuf,v476:mutbuf,v477:mutbuf,v478:u64,v479:u64,v480:u64,v481:u64,v482:u64,v483:u64,v484:u64,v485:u64)
  v497:u64 = const() {"value":12160136797866689471}
  v498:bool = compare.ne(v484,v497)
  branch v498 b33(v475,v476,v477,v478,v479,v480,v481,v482,v483,v484,v485) b34(v475,v476,v477,v478,v479,v480,v481,v482,v483,v484,v485)
block b32(v486:readbuf,v487:mutbuf,v488:mutbuf,v489:u64,v490:u64,v491:u64,v492:u64,v493:u64,v494:u64,v495:u64,v496:u64)
  v522:u64 = const() {"value":2097128}
  v523:u64 = const() {"value":32}
  v524:u64 = int.mul.wrap(v523,v493)
  v525:u64 = int.add.wrap(v522,v524)
  v526:usize = int.cast(v525) {"mode":"wrap"}
  v527:u64 = buffer.load.u64.le(v488,v526)
  v528:u64 = const() {"value":4181722110}
  v529:bool = compare.ne(v496,v528)
  branch v529 b36(v486,v487,v488,v489,v490,v491,v492,v493,v494,v495,v496,v527,v529) b35(v486,v487,v488,v489,v490,v491,v492,v493,v494,v495,v496,v527,v529)
block b33(v499:readbuf,v500:mutbuf,v501:mutbuf,v502:u64,v503:u64,v504:u64,v505:u64,v506:u64,v507:u64,v508:u64,v509:u64)
  v521:u64 = const() {"value":0}
  ret(v521)
block b34(v510:readbuf,v511:mutbuf,v512:mutbuf,v513:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64,v519:u64,v520:u64)
  jump b39(v510,v511,v512,v513,v514,v515,v516,v517,v518,v519,v520)
block b35(v530:readbuf,v531:mutbuf,v532:mutbuf,v533:u64,v534:u64,v535:u64,v536:u64,v537:u64,v538:u64,v539:u64,v540:u64,v541:u64,v542:bool)
  v556:u64 = const() {"value":32}
  v557:u64 = int.shr.checked(v539,v556)
  v558:u64 = const() {"value":2436891647}
  v559:u64 = const() {"value":10}
  v560:u64 = int.shl.checked(v541,v559)
  v561:u64 = bit.or(v558,v560)
  v562:bool = compare.ne(v557,v561)
  jump b36(v530,v531,v532,v533,v534,v535,v536,v537,v538,v539,v540,v541,v562)
block b36(v543:readbuf,v544:mutbuf,v545:mutbuf,v546:u64,v547:u64,v548:u64,v549:u64,v550:u64,v551:u64,v552:u64,v553:u64,v554:u64,v555:bool)
  branch v555 b37(v543,v544,v545,v546,v547,v548,v549,v550,v551,v552,v553,v554) b38(v543,v544,v545,v546,v547,v548,v549,v550,v551,v552,v553,v554)
block b37(v563:readbuf,v564:mutbuf,v565:mutbuf,v566:u64,v567:u64,v568:u64,v569:u64,v570:u64,v571:u64,v572:u64,v573:u64,v574:u64)
  v587:u64 = const() {"value":0}
  ret(v587)
block b38(v575:readbuf,v576:mutbuf,v577:mutbuf,v578:u64,v579:u64,v580:u64,v581:u64,v582:u64,v583:u64,v584:u64,v585:u64,v586:u64)
  jump b39(v575,v576,v577,v578,v579,v580,v581,v582,v583,v584,v585)
block b39(v588:readbuf,v589:mutbuf,v590:mutbuf,v591:u64,v592:u64,v593:u64,v594:u64,v595:u64,v596:u64,v597:u64,v598:u64)
  v599:usize = int.cast(v596) {"mode":"wrap"}
  _ = buffer.store.u64.le(v590,v599,v594)
  v600:u64 = const() {"value":8}
  v601:u64 = int.add.wrap(v596,v600)
  v602:u64 = const() {"value":140}
  v603:u64 = int.add.wrap(v602,v594)
  v604:u64 = const() {"value":12160136797866689471}
  v605:usize = int.cast(v603) {"mode":"wrap"}
  _ = buffer.store.u64.le(v589,v605,v604)
  v606:u64 = const() {"value":148}
  v607:u64 = int.add.wrap(v606,v594)
  v608:u64 = const() {"value":3596551104}
  v609:usize = int.cast(v607) {"mode":"wrap"}
  _ = buffer.store.u64.le(v589,v609,v608)
  v610:u64 = const() {"value":12}
  v611:u64 = int.add.wrap(v594,v610)
  v612:u64 = int.add.wrap(v593,v610)
  jump b53(v588,v589,v590,v591,v592,v612,v611,v595,v601,v597,v598)
block b40(v615:readbuf,v616:mutbuf,v617:mutbuf,v618:u64,v619:u64,v620:u64,v621:u64,v622:u64,v623:u64,v624:u64,v625:u64)
  v637:u64 = const() {"value":1}
  v638:bool = compare.ne(v619,v637)
  branch v638 b43(v615,v616,v617,v618,v619,v620,v621,v622,v623,v624,v625,v638) b42(v615,v616,v617,v618,v619,v620,v621,v622,v623,v624,v625,v638)
block b41(v626:readbuf,v627:mutbuf,v628:mutbuf,v629:u64,v630:u64,v631:u64,v632:u64,v633:u64,v634:u64,v635:u64,v636:u64)
  v762:u64 = const() {"value":4292870175}
  v763:u64 = bit.and(v636,v762)
  v764:u64 = const() {"value":3556769793}
  v765:bool = compare.eq(v763,v764)
  v766:u64 = const() {"value":3596551104}
  v767:bool = compare.eq(v636,v766)
  v768:bool = bool.or(v765,v767)
  v769:u64 = const() {"value":0}
  v770:bool = compare.eq(v633,v769)
  v771:bool = bool.or(v768,v770)
  branch v771 b50(v626,v627,v628,v629,v630,v631,v632,v633,v634,v635,v636) b51(v626,v627,v628,v629,v630,v631,v632,v633,v634,v635,v636)
block b42(v639:readbuf,v640:mutbuf,v641:mutbuf,v642:u64,v643:u64,v644:u64,v645:u64,v646:u64,v647:u64,v648:u64,v649:u64,v650:bool)
  v663:u64 = const() {"value":4}
  v664:bool = compare.lt(v644,v663)
  jump b43(v639,v640,v641,v642,v643,v644,v645,v646,v647,v648,v649,v664)
block b43(v651:readbuf,v652:mutbuf,v653:mutbuf,v654:u64,v655:u64,v656:u64,v657:u64,v658:u64,v659:u64,v660:u64,v661:u64,v662:bool)
  branch v662 b45(v651,v652,v653,v654,v655,v656,v657,v658,v659,v660,v661,v662) b44(v651,v652,v653,v654,v655,v656,v657,v658,v659,v660,v661,v662)
block b44(v665:readbuf,v666:mutbuf,v667:mutbuf,v668:u64,v669:u64,v670:u64,v671:u64,v672:u64,v673:u64,v674:u64,v675:u64,v676:bool)
  v689:u64 = const() {"value":72}
  v690:u64 = int.add.wrap(v670,v689)
  v691:usize = int.cast(v690) {"mode":"wrap"}
  v692:u64 = buffer.load.u64.le(v665,v691)
  v693:u64 = const() {"value":4294967295}
  v694:u64 = bit.and(v692,v693)
  v695:u64 = const() {"value":3556769793}
  v696:bool = compare.ne(v694,v695)
  jump b45(v665,v666,v667,v668,v669,v670,v671,v672,v673,v674,v675,v696)
block b45(v677:readbuf,v678:mutbuf,v679:mutbuf,v680:u64,v681:u64,v682:u64,v683:u64,v684:u64,v685:u64,v686:u64,v687:u64,v688:bool)
  branch v688 b46(v677,v678,v679,v680,v681,v682,v683,v684,v685,v686,v687) b47(v677,v678,v679,v680,v681,v682,v683,v684,v685,v686,v687)
block b46(v697:readbuf,v698:mutbuf,v699:mutbuf,v700:u64,v701:u64,v702:u64,v703:u64,v704:u64,v705:u64,v706:u64,v707:u64)
  v719:u64 = const() {"value":0}
  ret(v719)
block b47(v708:readbuf,v709:mutbuf,v710:mutbuf,v711:u64,v712:u64,v713:u64,v714:u64,v715:u64,v716:u64,v717:u64,v718:u64)
  v720:u64 = const() {"value":60}
  v721:u64 = int.add.wrap(v713,v720)
  v722:usize = int.cast(v721) {"mode":"wrap"}
  v723:u64 = buffer.load.u64.le(v708,v722)
  v724:u64 = const() {"value":4294967280}
  v725:u64 = bit.and(v723,v724)
  v726:u64 = const() {"value":1409286272}
  v727:bool = compare.ne(v725,v726)
  branch v727 b48(v708,v709,v710,v711,v712,v713,v714,v715,v716,v717,v718) b49(v708,v709,v710,v711,v712,v713,v714,v715,v716,v717,v718)
block b48(v728:readbuf,v729:mutbuf,v730:mutbuf,v731:u64,v732:u64,v733:u64,v734:u64,v735:u64,v736:u64,v737:u64,v738:u64)
  v750:u64 = const() {"value":0}
  ret(v750)
block b49(v739:readbuf,v740:mutbuf,v741:mutbuf,v742:u64,v743:u64,v744:u64,v745:u64,v746:u64,v747:u64,v748:u64,v749:u64)
  v751:u64 = const() {"value":140}
  v752:u64 = int.add.wrap(v751,v745)
  v753:u64 = const() {"value":15285228958604331712}
  v754:usize = int.cast(v752) {"mode":"wrap"}
  _ = buffer.store.u64.le(v740,v754,v753)
  v755:u64 = const() {"value":148}
  v756:u64 = int.add.wrap(v755,v745)
  v757:u64 = const() {"value":3558869696}
  v758:usize = int.cast(v756) {"mode":"wrap"}
  _ = buffer.store.u64.le(v740,v758,v757)
  v759:u64 = const() {"value":12}
  v760:u64 = int.add.wrap(v744,v759)
  v761:u64 = int.add.wrap(v745,v759)
  jump b52(v739,v740,v741,v742,v743,v760,v761,v746,v747,v748,v749)
block b50(v772:readbuf,v773:mutbuf,v774:mutbuf,v775:u64,v776:u64,v777:u64,v778:u64,v779:u64,v780:u64,v781:u64,v782:u64)
  v794:u64 = const() {"value":0}
  ret(v794)
block b51(v783:readbuf,v784:mutbuf,v785:mutbuf,v786:u64,v787:u64,v788:u64,v789:u64,v790:u64,v791:u64,v792:u64,v793:u64)
  v795:u64 = const() {"value":140}
  v796:u64 = int.add.wrap(v795,v789)
  v797:usize = int.cast(v796) {"mode":"wrap"}
  _ = buffer.store.u64.le(v784,v797,v793)
  v798:u64 = const() {"value":4}
  v799:u64 = int.add.wrap(v788,v798)
  v800:u64 = int.add.wrap(v789,v798)
  jump b52(v783,v784,v785,v786,v787,v799,v800,v790,v791,v792,v793)
block b52(v801:readbuf,v802:mutbuf,v803:mutbuf,v804:u64,v805:u64,v806:u64,v807:u64,v808:u64,v809:u64,v810:u64,v811:u64)
  jump b53(v801,v802,v803,v804,v805,v806,v807,v808,v809,v810,v811)
block b53(v812:readbuf,v813:mutbuf,v814:mutbuf,v815:u64,v816:u64,v817:u64,v818:u64,v819:u64,v820:u64,v821:u64,v822:u64)
  jump b54(v812,v813,v814,v815,v816,v817,v818,v819,v820,v821,v822)
block b54(v823:readbuf,v824:mutbuf,v825:mutbuf,v826:u64,v827:u64,v828:u64,v829:u64,v830:u64,v831:u64,v832:u64,v833:u64)
  jump b1(v823,v824,v825,v826,v827,v828,v829,v830,v831)
block b55(v835:readbuf,v836:mutbuf,v837:mutbuf,v838:u64,v839:u64,v840:u64,v841:u64,v842:u64,v843:u64)
  v853:u64 = const() {"value":0}
  ret(v853)
block b56(v844:readbuf,v845:mutbuf,v846:mutbuf,v847:u64,v848:u64,v849:u64,v850:u64,v851:u64,v852:u64)
  v854:u64 = const() {"value":2097152}
  v855:u64 = const() {"value":32}
  v856:u64 = int.mul.wrap(v855,v851)
  v857:u64 = int.add.wrap(v854,v856)
  v858:usize = int.cast(v857) {"mode":"wrap"}
  _ = buffer.store.u64.le(v846,v858,v850)
  v859:u64 = const() {"value":2097168}
  v860:u64 = int.add.wrap(v859,v856)
  v861:usize = int.cast(v860) {"mode":"wrap"}
  _ = buffer.store.u64.le(v846,v861,v852)
  ret(v851)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:readbuf,v6:mutbuf,v7:mutbuf,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5,v6,v7,v8,v9)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v21:u64 = const() {"value":64}
  v22:u64 = int.add.wrap(v21,v15)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  v24:u64 = buffer.load.u64.le(v11,v23)
  v25:u64 = const() {"value":4294967295}
  v26:u64 = bit.and(v24,v25)
  v27:u64 = const() {"value":26}
  v28:u64 = int.shr.checked(v26,v27)
  v29:u64 = const() {"value":37}
  v30:bool = compare.eq(v28,v29)
  branch v30 b4(v11,v12,v13,v14,v15,v26) b5(v11,v12,v13,v14,v15,v26)
block b3(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v114:u64 = const() {"value":1}
  ret(v114)
block b4(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64)
  v43:u64 = const() {"value":2}
  v44:u64 = int.shl.checked(v36,v43)
  v45:u64 = int.add.wrap(v35,v44)
  v46:u64 = const() {"value":268435455}
  v47:u64 = bit.and(v45,v46)
  v48:bool = compare.ge(v47,v34)
  branch v48 b6(v31,v32,v33,v34,v35,v36,v47) b7(v31,v32,v33,v34,v35,v36,v47)
block b5(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64)
  jump b10(v37,v38,v39,v40,v41,v42)
block b6(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64,v53:u64,v54:u64,v55:u64)
  v63:u64 = const() {"value":0}
  ret(v63)
block b7(v56:readbuf,v57:mutbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64)
  v64:u64 = const() {"value":64}
  v65:u64 = int.add.wrap(v64,v62)
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v56,v66)
  v68:u64 = const() {"value":10448355523509058557}
  v69:bool = compare.ne(v67,v68)
  v70:u64 = const() {"value":17942345308411267071}
  v71:bool = compare.ne(v67,v70)
  v72:bool = bool.and(v69,v71)
  branch v72 b8(v56,v57,v58,v59,v60,v61,v62,v67) b9(v56,v57,v58,v59,v60,v61,v62,v67)
block b8(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64)
  v89:u64 = const() {"value":0}
  ret(v89)
block b9(v81:readbuf,v82:mutbuf,v83:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v90:u64 = const() {"value":2}
  v91:u64 = int.mul.wrap(v85,v90)
  v92:usize = int.cast(v91) {"mode":"wrap"}
  v93:u64 = buffer.load.u64.le(v83,v92)
  v94:u64 = int.mul.wrap(v87,v90)
  v95:usize = int.cast(v94) {"mode":"wrap"}
  v96:u64 = buffer.load.u64.le(v83,v95)
  v97:u64 = const() {"value":140}
  v98:u64 = int.add.wrap(v97,v93)
  v99:u64 = const() {"value":2483027968}
  v100:u64 = int.sub.wrap(v96,v93)
  v101:u64 = int.shr.checked(v100,v90)
  v102:u64 = const() {"value":67108863}
  v103:u64 = bit.and(v101,v102)
  v104:u64 = bit.or(v99,v103)
  v105:u64 = call(v82,v98,v104) {"function":"f1"}
  jump b10(v81,v82,v83,v84,v85,v86)
block b10(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64,v110:u64,v111:u64)
  v112:u64 = const() {"value":4}
  v113:u64 = int.add.wrap(v110,v112)
  jump b1(v106,v107,v108,v109,v113)
end
fn f5(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v3)
block b1(v5:mutbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64)
  v11:bool = compare.lt(v9,v7)
  branch v11 b2(v5,v6,v7,v8,v9,v10) b3(v5,v6,v7,v8,v9,v10)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64)
  v24:u64 = const() {"value":2097152}
  v25:u64 = const() {"value":32}
  v26:u64 = int.mul.wrap(v25,v16)
  v27:u64 = int.add.wrap(v24,v26)
  v28:u64 = const() {"value":24}
  v29:u64 = int.add.wrap(v27,v28)
  v30:u64 = int.sub.wrap(v17,v15)
  v31:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v13,v31,v30)
  v32:usize = int.cast(v27) {"mode":"wrap"}
  v33:u64 = buffer.load.u64.le(v13,v32)
  v34:u64 = int.add.wrap(v27,v25)
  v35:usize = int.cast(v34) {"mode":"wrap"}
  v36:u64 = buffer.load.u64.le(v13,v35)
  v37:u64 = int.sub.wrap(v36,v33)
  v38:u64 = const() {"value":2}
  v39:u64 = int.shr.checked(v37,v38)
  v40:u64 = const() {"value":8}
  v41:u64 = int.add.wrap(v27,v40)
  v42:usize = int.cast(v41) {"mode":"wrap"}
  v43:u64 = buffer.load.u64.le(v13,v42)
  v44:u64 = const() {"value":16}
  v45:u64 = int.add.wrap(v27,v44)
  v46:usize = int.cast(v45) {"mode":"wrap"}
  v47:u64 = buffer.load.u64.le(v13,v46)
  v48:u64 = const() {"value":48}
  v49:u64 = int.add.wrap(v27,v48)
  v50:usize = int.cast(v49) {"mode":"wrap"}
  v51:u64 = buffer.load.u64.le(v13,v50)
  v52:u64 = int.sub.wrap(v51,v47)
  v53:u64 = const() {"value":3}
  v54:u64 = int.shr.checked(v52,v53)
  v55:u64 = int.mul.wrap(v53,v43)
  v56:u64 = const() {"value":6}
  v57:u64 = int.add.wrap(v55,v56)
  v58:u64 = int.shr.checked(v57,v38)
  v59:u64 = const() {"value":262143}
  v60:bool = compare.gt(v39,v59)
  v61:u64 = const() {"value":65535}
  v62:bool = compare.gt(v54,v61)
  v63:bool = bool.or(v60,v62)
  branch v63 b4(v12,v13,v14,v15,v16,v17,v27,v33,v39,v43,v47,v51,v54,v58) b5(v12,v13,v14,v15,v16,v17,v27,v33,v39,v43,v47,v51,v54,v58)
block b3(v18:mutbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64)
  ret(v23)
block b4(v64:mutbuf,v65:mutbuf,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64)
  v92:u64 = const() {"value":0}
  ret(v92)
block b5(v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v93:u64 = const() {"value":31}
  v94:bool = compare.le(v90,v93)
  branch v94 b6(v78,v79,v80,v81,v82,v83,v84,v85,v86,v87,v88,v89,v90,v91) b7(v78,v79,v80,v81,v82,v83,v84,v85,v86,v87,v88,v89,v90,v91)
block b6(v95:mutbuf,v96:mutbuf,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v123:u64 = const() {"value":22}
  v124:u64 = int.shl.checked(v107,v123)
  v125:u64 = bit.or(v103,v124)
  v126:u64 = const() {"value":27}
  v127:u64 = int.shl.checked(v108,v126)
  v128:u64 = bit.or(v125,v127)
  v129:u64 = call(v95,v100,v128) {"function":"f1"}
  v130:u64 = const() {"value":4}
  v131:u64 = int.add.wrap(v100,v130)
  jump b8(v95,v96,v97,v98,v99,v131,v101,v102,v103,v104,v105,v106,v107,v108)
block b7(v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64)
  v132:u64 = const() {"value":32}
  v133:u64 = int.shl.checked(v121,v132)
  v134:u64 = bit.or(v117,v133)
  v135:u64 = const() {"value":48}
  v136:u64 = int.shl.checked(v122,v135)
  v137:u64 = bit.or(v134,v136)
  v138:usize = int.cast(v114) {"mode":"wrap"}
  _ = buffer.store.u64.le(v109,v138,v137)
  v139:u64 = const() {"value":8}
  v140:u64 = int.add.wrap(v114,v139)
  jump b8(v109,v110,v111,v112,v113,v140,v115,v116,v117,v118,v119,v120,v121,v122)
block b8(v141:mutbuf,v142:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64)
  jump b9(v141,v142,v143,v144,v145,v146,v147,v148,v149,v150,v151,v152,v153,v154)
block b9(v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v169:bool = compare.lt(v165,v166)
  branch v169 b10(v155,v156,v157,v158,v159,v160,v161,v162,v163,v164,v165,v166,v167,v168) b11(v155,v156,v157,v158,v159,v160,v161,v162,v163,v164,v165,v166,v167,v168)
block b10(v170:mutbuf,v171:mutbuf,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64)
  v198:usize = int.cast(v180) {"mode":"wrap"}
  v199:u64 = buffer.load.u64.le(v171,v198)
  v200:u64 = int.sub.wrap(v199,v177)
  v201:u64 = const() {"value":2}
  v202:u64 = int.shr.checked(v200,v201)
  v203:u64 = const() {"value":3}
  v204:u64 = int.mul.wrap(v179,v203)
  v205:u64 = const() {"value":22}
  v206:u64 = int.shl.checked(v204,v205)
  v207:u64 = bit.or(v202,v206)
  v208:u64 = call(v170,v175,v207) {"function":"f1"}
  v209:u64 = const() {"value":4}
  v210:u64 = int.add.wrap(v175,v209)
  v211:u64 = const() {"value":8}
  v212:u64 = int.add.wrap(v180,v211)
  jump b9(v170,v171,v172,v173,v174,v210,v176,v177,v178,v179,v212,v181,v182,v183)
block b11(v184:mutbuf,v185:mutbuf,v186:u64,v187:u64,v188:u64,v189:u64,v190:u64,v191:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64)
  v213:u64 = const() {"value":4}
  v214:u64 = int.mul.wrap(v213,v197)
  v215:u64 = int.add.wrap(v189,v214)
  v216:u64 = const() {"value":0}
  jump b12(v184,v185,v186,v187,v188,v189,v190,v191,v192,v193,v194,v195,v196,v197,v215,v216)
block b12(v217:mutbuf,v218:mutbuf,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64)
  v233:bool = compare.lt(v232,v226)
  branch v233 b13(v217,v218,v219,v220,v221,v222,v223,v224,v225,v226,v227,v228,v229,v230,v231,v232) b14(v217,v218,v219,v220,v221,v222,v223,v224,v225,v226,v227,v228,v229,v230,v231,v232)
block b13(v234:mutbuf,v235:mutbuf,v236:u64,v237:u64,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64)
  v266:u64 = const() {"value":227}
  v267:usize = int.cast(v239) {"mode":"wrap"}
  v268:u8 = int.cast(v266) {"mode":"wrap"}
  _ = buffer.store(v234,v267,v268)
  v269:u64 = const() {"value":1}
  v270:u64 = int.add.wrap(v239,v269)
  v271:u64 = const() {"value":193}
  v272:usize = int.cast(v270) {"mode":"wrap"}
  v273:u8 = int.cast(v271) {"mode":"wrap"}
  _ = buffer.store(v234,v272,v273)
  v274:u64 = const() {"value":2}
  v275:u64 = int.add.wrap(v239,v274)
  v276:u64 = const() {"value":0}
  v277:usize = int.cast(v275) {"mode":"wrap"}
  v278:u8 = int.cast(v276) {"mode":"wrap"}
  _ = buffer.store(v234,v277,v278)
  v279:u64 = const() {"value":3}
  v280:u64 = int.add.wrap(v239,v279)
  v281:u64 = int.add.wrap(v249,v269)
  jump b12(v234,v235,v236,v237,v238,v280,v240,v241,v242,v243,v244,v245,v246,v247,v248,v281)
block b14(v250:mutbuf,v251:mutbuf,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64)
  v282:u64 = const() {"value":225}
  v283:usize = int.cast(v255) {"mode":"wrap"}
  v284:u8 = int.cast(v282) {"mode":"wrap"}
  _ = buffer.store(v250,v283,v284)
  v285:u64 = const() {"value":1}
  v286:u64 = int.add.wrap(v255,v285)
  v287:u64 = const() {"value":129}
  v288:usize = int.cast(v286) {"mode":"wrap"}
  v289:u8 = int.cast(v287) {"mode":"wrap"}
  _ = buffer.store(v250,v288,v289)
  v290:u64 = const() {"value":2}
  v291:u64 = int.add.wrap(v255,v290)
  v292:u64 = const() {"value":228}
  v293:usize = int.cast(v291) {"mode":"wrap"}
  v294:u8 = int.cast(v292) {"mode":"wrap"}
  _ = buffer.store(v250,v293,v294)
  v295:u64 = const() {"value":3}
  v296:u64 = int.add.wrap(v255,v295)
  jump b15(v250,v251,v252,v253,v254,v296,v256,v257,v258,v259,v260,v261,v262,v263,v264,v265)
block b15(v297:mutbuf,v298:mutbuf,v299:u64,v300:u64,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v312:u64)
  v313:bool = compare.lt(v302,v311)
  branch v313 b16(v297,v298,v299,v300,v301,v302,v303,v304,v305,v306,v307,v308,v309,v310,v311,v312) b17(v297,v298,v299,v300,v301,v302,v303,v304,v305,v306,v307,v308,v309,v310,v311,v312)
block b16(v314:mutbuf,v315:mutbuf,v316:u64,v317:u64,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64,v328:u64,v329:u64)
  v346:u64 = const() {"value":227}
  v347:usize = int.cast(v319) {"mode":"wrap"}
  v348:u8 = int.cast(v346) {"mode":"wrap"}
  _ = buffer.store(v314,v347,v348)
  v349:u64 = const() {"value":1}
  v350:u64 = int.add.wrap(v319,v349)
  jump b15(v314,v315,v316,v317,v318,v350,v320,v321,v322,v323,v324,v325,v326,v327,v328,v329)
block b17(v330:mutbuf,v331:mutbuf,v332:u64,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v344:u64,v345:u64)
  v351:u64 = const() {"value":1}
  v352:u64 = int.add.wrap(v334,v351)
  jump b1(v330,v331,v332,v333,v352,v335)
end
fn f6(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = int.add.wrap(v3,v4)
  v9:u64 = const() {"value":24}
  v10:u64 = int.add.wrap(v3,v9)
  v11:u64 = const() {"value":36}
  v12:u64 = int.add.wrap(v6,v11)
  v13:u64 = const() {"value":500236121134}
  v14:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v14,v13)
  v15:u64 = const() {"value":12}
  v16:u64 = int.add.wrap(v6,v15)
  v17:u64 = const() {"value":1}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  v19:u8 = int.cast(v17) {"mode":"wrap"}
  _ = buffer.store(v1,v18,v19)
  v20:u64 = const() {"value":16}
  v21:u64 = int.add.wrap(v6,v20)
  v22:u64 = const() {"value":3}
  v23:usize = int.cast(v21) {"mode":"wrap"}
  v24:u8 = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store(v1,v23,v24)
  v25:u64 = const() {"value":18}
  v26:u64 = int.add.wrap(v6,v25)
  v27:u64 = const() {"value":107152478074926}
  v28:usize = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v28,v27)
  v29:u64 = const() {"value":30}
  v30:u64 = int.add.wrap(v6,v29)
  v31:u64 = const() {"value":2}
  v32:usize = int.cast(v30) {"mode":"wrap"}
  v33:u8 = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store(v1,v32,v33)
  v34:u64 = const() {"value":34}
  v35:u64 = int.add.wrap(v6,v34)
  v36:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store(v1,v36,v24)
  jump b1(v0,v1,v2,v3,v4,v5,v6,v7,v8,v10,v12,v31)
block b1(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64)
  v49:bool = compare.lt(v46,v45)
  branch v49 b2(v37,v38,v39,v40,v41,v42,v43,v44,v45,v46,v47,v48) b3(v37,v38,v39,v40,v41,v42,v43,v44,v45,v46,v47,v48)
block b2(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v74:u64 = const() {"value":4}
  v75:u64 = int.add.wrap(v59,v74)
  v76:usize = int.cast(v75) {"mode":"wrap"}
  v77:u8 = buffer.load(v50,v76)
  v78:u64 = int.cast(v77) {"mode":"wrap"}
  v79:u64 = const() {"value":2}
  v80:bool = compare.eq(v78,v79)
  v81:u64 = const() {"value":18}
  v82:bool = compare.eq(v78,v81)
  v83:bool = bool.or(v80,v82)
  branch v83 b4(v50,v51,v52,v53,v54,v55,v56,v57,v58,v59,v60,v61,v78) b5(v50,v51,v52,v53,v54,v55,v56,v57,v58,v59,v60,v61,v78)
block b3(v62:readbuf,v63:mutbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64)
  v156:bool = compare.ne(v71,v70)
  v157:u64 = const() {"value":3}
  v158:bool = compare.lt(v73,v157)
  v159:bool = bool.or(v156,v158)
  branch v159 b9(v62,v63,v64,v65,v66,v67,v68,v69,v70,v71,v72,v73) b10(v62,v63,v64,v65,v66,v67,v68,v69,v70,v71,v72,v73)
block b4(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64)
  v110:u64 = const() {"value":1}
  v111:u64 = int.add.wrap(v95,v110)
  jump b8(v84,v85,v86,v87,v88,v89,v90,v91,v92,v93,v94,v111,v96)
block b5(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v112:u64 = const() {"value":3}
  v113:bool = compare.ne(v109,v112)
  branch v113 b6(v97,v98,v99,v100,v101,v102,v103,v104,v105,v106,v107,v108,v109) b7(v97,v98,v99,v100,v101,v102,v103,v104,v105,v106,v107,v108,v109)
block b6(v114:readbuf,v115:mutbuf,v116:mutbuf,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64)
  v140:u64 = const() {"value":4294967295}
  ret(v140)
block b7(v127:readbuf,v128:mutbuf,v129:mutbuf,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64)
  jump b8(v127,v128,v129,v130,v131,v132,v133,v134,v135,v136,v137,v138,v139)
block b8(v141:readbuf,v142:mutbuf,v143:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64)
  v154:u64 = const() {"value":24}
  v155:u64 = int.add.wrap(v150,v154)
  jump b1(v141,v142,v143,v144,v145,v146,v147,v148,v149,v155,v151,v152)
block b9(v160:readbuf,v161:mutbuf,v162:mutbuf,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64)
  v184:u64 = const() {"value":4294967295}
  ret(v184)
block b10(v172:readbuf,v173:mutbuf,v174:mutbuf,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64)
  v185:u64 = const() {"value":18}
  v186:u64 = int.mul.wrap(v183,v185)
  v187:u64 = int.add.wrap(v178,v186)
  v188:u64 = const() {"value":4}
  v189:u64 = int.add.wrap(v187,v188)
  v190:u64 = const() {"value":24}
  v191:u64 = int.add.wrap(v175,v190)
  jump b11(v172,v173,v174,v175,v176,v177,v178,v179,v180,v191,v182,v183,v187,v189)
block b11(v192:readbuf,v193:mutbuf,v194:mutbuf,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64)
  v206:bool = compare.lt(v201,v200)
  branch v206 b12(v192,v193,v194,v195,v196,v197,v198,v199,v200,v201,v202,v203,v204,v205) b13(v192,v193,v194,v195,v196,v197,v198,v199,v200,v201,v202,v203,v204,v205)
block b12(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64)
  v235:u64 = const() {"value":4}
  v236:u64 = int.add.wrap(v216,v235)
  v237:usize = int.cast(v236) {"mode":"wrap"}
  v238:u8 = buffer.load(v207,v237)
  v239:u64 = int.cast(v238) {"mode":"wrap"}
  v240:u64 = const() {"value":2}
  v241:bool = compare.eq(v239,v240)
  v242:u64 = const() {"value":18}
  v243:bool = compare.eq(v239,v242)
  v244:bool = bool.or(v241,v243)
  branch v244 b14(v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v217,v218,v219,v220,v239) b15(v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v217,v218,v219,v220,v239)
block b13(v221:readbuf,v222:mutbuf,v223:mutbuf,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64)
  v803:u64 = const() {"value":0}
  v804:u64 = const() {"value":240228}
  v805:usize = int.cast(v803) {"mode":"wrap"}
  _ = buffer.store.u64.le(v222,v805,v804)
  v806:u64 = const() {"value":8}
  v807:u64 = const() {"value":32}
  v808:u64 = int.shl.checked(v232,v807)
  v809:u64 = bit.or(v227,v808)
  v810:usize = int.cast(v806) {"mode":"wrap"}
  _ = buffer.store.u64.le(v222,v810,v809)
  v811:u64 = int.sub.wrap(v234,v233)
  v812:u64 = call(v222,v233,v811) {"function":"f1"}
  ret(v234)
block b14(v245:readbuf,v246:mutbuf,v247:mutbuf,v248:u64,v249:u64,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64)
  v275:u64 = const() {"value":8}
  v276:u64 = int.add.wrap(v254,v275)
  v277:usize = int.cast(v276) {"mode":"wrap"}
  v278:u64 = buffer.load.u64.le(v245,v277)
  v279:bool = compare.ge(v278,v252)
  v280:u64 = const() {"value":3}
  v281:u64 = bit.and(v278,v280)
  v282:u64 = const() {"value":0}
  v283:bool = compare.ne(v281,v282)
  v284:bool = bool.or(v279,v283)
  branch v284 b16(v245,v246,v247,v248,v249,v250,v251,v252,v253,v254,v255,v256,v257,v258,v259,v278) b17(v245,v246,v247,v248,v249,v250,v251,v252,v253,v254,v255,v256,v257,v258,v259,v278)
block b15(v260:readbuf,v261:mutbuf,v262:mutbuf,v263:u64,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64)
  jump b37(v260,v261,v262,v263,v264,v265,v266,v267,v268,v269,v270,v271,v272,v273,v274)
block b16(v285:readbuf,v286:mutbuf,v287:mutbuf,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64)
  v317:u64 = const() {"value":4294967295}
  ret(v317)
block b17(v301:readbuf,v302:mutbuf,v303:mutbuf,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v312:u64,v313:u64,v314:u64,v315:u64,v316:u64)
  v318:u64 = const() {"value":64}
  v319:u64 = int.add.wrap(v318,v316)
  v320:usize = int.cast(v319) {"mode":"wrap"}
  v321:u64 = buffer.load.u64.le(v301,v320)
  v322:u64 = const() {"value":10448355523509058557}
  v323:bool = compare.ne(v321,v322)
  v324:u64 = const() {"value":17942345308411267071}
  v325:bool = compare.ne(v321,v324)
  v326:bool = bool.and(v323,v325)
  branch v326 b18(v301,v302,v303,v304,v305,v306,v307,v308,v309,v310,v311,v312,v313,v314,v315,v316,v321) b19(v301,v302,v303,v304,v305,v306,v307,v308,v309,v310,v311,v312,v313,v314,v315,v316,v321)
block b18(v327:readbuf,v328:mutbuf,v329:mutbuf,v330:u64,v331:u64,v332:u64,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64)
  v361:u64 = const() {"value":4294967295}
  ret(v361)
block b19(v344:readbuf,v345:mutbuf,v346:mutbuf,v347:u64,v348:u64,v349:u64,v350:u64,v351:u64,v352:u64,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64,v359:u64,v360:u64)
  v362:u64 = const() {"value":2}
  v363:u64 = int.mul.wrap(v359,v362)
  v364:usize = int.cast(v363) {"mode":"wrap"}
  v365:u64 = buffer.load.u64.le(v346,v364)
  v366:usize = int.cast(v353) {"mode":"wrap"}
  v367:u64 = buffer.load.u64.le(v344,v366)
  v368:u64 = const() {"value":4294967295}
  v369:u64 = bit.and(v367,v368)
  v370:u64 = int.add.wrap(v349,v369)
  jump b20(v344,v345,v346,v347,v348,v349,v350,v351,v352,v353,v354,v355,v356,v357,v358,v359,v360,v365,v370,v370)
block b20(v371:readbuf,v372:mutbuf,v373:mutbuf,v374:u64,v375:u64,v376:u64,v377:u64,v378:u64,v379:u64,v380:u64,v381:u64,v382:u64,v383:u64,v384:u64,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64)
  v391:usize = buffer.len(v371)
  v392:u64 = int.cast(v391) {"mode":"wrap"}
  v393:bool = compare.lt(v389,v392)
  branch v393 b21(v371,v372,v373,v374,v375,v376,v377,v378,v379,v380,v381,v382,v383,v384,v385,v386,v387,v388,v389,v390,v393) b22(v371,v372,v373,v374,v375,v376,v377,v378,v379,v380,v381,v382,v383,v384,v385,v386,v387,v388,v389,v390,v393)
block b21(v394:readbuf,v395:mutbuf,v396:mutbuf,v397:u64,v398:u64,v399:u64,v400:u64,v401:u64,v402:u64,v403:u64,v404:u64,v405:u64,v406:u64,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v412:u64,v413:u64,v414:bool)
  v436:usize = int.cast(v412) {"mode":"wrap"}
  v437:u8 = buffer.load(v394,v436)
  v438:u64 = int.cast(v437) {"mode":"wrap"}
  v439:u64 = const() {"value":0}
  v440:bool = compare.ne(v438,v439)
  jump b22(v394,v395,v396,v397,v398,v399,v400,v401,v402,v403,v404,v405,v406,v407,v408,v409,v410,v411,v412,v413,v440)
block b22(v415:readbuf,v416:mutbuf,v417:mutbuf,v418:u64,v419:u64,v420:u64,v421:u64,v422:u64,v423:u64,v424:u64,v425:u64,v426:u64,v427:u64,v428:u64,v429:u64,v430:u64,v431:u64,v432:u64,v433:u64,v434:u64,v435:bool)
  branch v435 b23(v415,v416,v417,v418,v419,v420,v421,v422,v423,v424,v425,v426,v427,v428,v429,v430,v431,v432,v433,v434) b24(v415,v416,v417,v418,v419,v420,v421,v422,v423,v424,v425,v426,v427,v428,v429,v430,v431,v432,v433,v434)
block b23(v441:readbuf,v442:mutbuf,v443:mutbuf,v444:u64,v445:u64,v446:u64,v447:u64,v448:u64,v449:u64,v450:u64,v451:u64,v452:u64,v453:u64,v454:u64,v455:u64,v456:u64,v457:u64,v458:u64,v459:u64,v460:u64)
  v481:u64 = int.sub.wrap(v459,v460)
  v482:u64 = const() {"value":255}
  v483:bool = compare.ge(v481,v482)
  branch v483 b25(v441,v442,v443,v444,v445,v446,v447,v448,v449,v450,v451,v452,v453,v454,v455,v456,v457,v458,v459,v460) b26(v441,v442,v443,v444,v445,v446,v447,v448,v449,v450,v451,v452,v453,v454,v455,v456,v457,v458,v459,v460)
block b24(v461:readbuf,v462:mutbuf,v463:mutbuf,v464:u64,v465:u64,v466:u64,v467:u64,v468:u64,v469:u64,v470:u64,v471:u64,v472:u64,v473:u64,v474:u64,v475:u64,v476:u64,v477:u64,v478:u64,v479:u64,v480:u64)
  v527:bool = compare.eq(v479,v480)
  branch v527 b28(v461,v462,v463,v464,v465,v466,v467,v468,v469,v470,v471,v472,v473,v474,v475,v476,v477,v478,v479,v480,v527) b27(v461,v462,v463,v464,v465,v466,v467,v468,v469,v470,v471,v472,v473,v474,v475,v476,v477,v478,v479,v480,v527)
block b25(v484:readbuf,v485:mutbuf,v486:mutbuf,v487:u64,v488:u64,v489:u64,v490:u64,v491:u64,v492:u64,v493:u64,v494:u64,v495:u64,v496:u64,v497:u64,v498:u64,v499:u64,v500:u64,v501:u64,v502:u64,v503:u64)
  v524:u64 = const() {"value":4294967295}
  ret(v524)
block b26(v504:readbuf,v505:mutbuf,v506:mutbuf,v507:u64,v508:u64,v509:u64,v510:u64,v511:u64,v512:u64,v513:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64,v519:u64,v520:u64,v521:u64,v522:u64,v523:u64)
  v525:u64 = const() {"value":1}
  v526:u64 = int.add.wrap(v522,v525)
  jump b20(v504,v505,v506,v507,v508,v509,v510,v511,v512,v513,v514,v515,v516,v517,v518,v519,v520,v521,v526,v523)
block b27(v528:readbuf,v529:mutbuf,v530:mutbuf,v531:u64,v532:u64,v533:u64,v534:u64,v535:u64,v536:u64,v537:u64,v538:u64,v539:u64,v540:u64,v541:u64,v542:u64,v543:u64,v544:u64,v545:u64,v546:u64,v547:u64,v548:bool)
  v570:usize = buffer.len(v528)
  v571:u64 = int.cast(v570) {"mode":"wrap"}
  v572:bool = compare.ge(v546,v571)
  jump b28(v528,v529,v530,v531,v532,v533,v534,v535,v536,v537,v538,v539,v540,v541,v542,v543,v544,v545,v546,v547,v572)
block b28(v549:readbuf,v550:mutbuf,v551:mutbuf,v552:u64,v553:u64,v554:u64,v555:u64,v556:u64,v557:u64,v558:u64,v559:u64,v560:u64,v561:u64,v562:u64,v563:u64,v564:u64,v565:u64,v566:u64,v567:u64,v568:u64,v569:bool)
  branch v569 b29(v549,v550,v551,v552,v553,v554,v555,v556,v557,v558,v559,v560,v561,v562,v563,v564,v565,v566,v567,v568) b30(v549,v550,v551,v552,v553,v554,v555,v556,v557,v558,v559,v560,v561,v562,v563,v564,v565,v566,v567,v568)
block b29(v573:readbuf,v574:mutbuf,v575:mutbuf,v576:u64,v577:u64,v578:u64,v579:u64,v580:u64,v581:u64,v582:u64,v583:u64,v584:u64,v585:u64,v586:u64,v587:u64,v588:u64,v589:u64,v590:u64,v591:u64,v592:u64)
  v613:u64 = const() {"value":4294967295}
  ret(v613)
block b30(v593:readbuf,v594:mutbuf,v595:mutbuf,v596:u64,v597:u64,v598:u64,v599:u64,v600:u64,v601:u64,v602:u64,v603:u64,v604:u64,v605:u64,v606:u64,v607:u64,v608:u64,v609:u64,v610:u64,v611:u64,v612:u64)
  v614:u64 = int.sub.wrap(v611,v612)
  v615:u64 = const() {"value":8}
  v616:bool = compare.gt(v614,v615)
  branch v616 b31(v593,v594,v595,v596,v597,v598,v599,v600,v601,v602,v603,v604,v605,v606,v607,v608,v609,v610,v611,v612,v603) b32(v593,v594,v595,v596,v597,v598,v599,v600,v601,v602,v603,v604,v605,v606,v607,v608,v609,v610,v611,v612,v603)
block b31(v617:readbuf,v618:mutbuf,v619:mutbuf,v620:u64,v621:u64,v622:u64,v623:u64,v624:u64,v625:u64,v626:u64,v627:u64,v628:u64,v629:u64,v630:u64,v631:u64,v632:u64,v633:u64,v634:u64,v635:u64,v636:u64,v637:u64)
  v659:u64 = const() {"value":4}
  v660:u64 = int.add.wrap(v627,v659)
  v661:u64 = int.sub.wrap(v630,v629)
  v662:u64 = call(v618,v660,v661) {"function":"f1"}
  v663:u64 = int.sub.wrap(v635,v636)
  v664:u64 = int.add.wrap(v630,v663)
  v665:u64 = const() {"value":1}
  v666:u64 = int.add.wrap(v664,v665)
  jump b33(v617,v618,v619,v620,v621,v622,v623,v624,v625,v626,v627,v628,v629,v666,v631,v632,v633,v634,v635,v636,v630)
block b32(v638:readbuf,v639:mutbuf,v640:mutbuf,v641:u64,v642:u64,v643:u64,v644:u64,v645:u64,v646:u64,v647:u64,v648:u64,v649:u64,v650:u64,v651:u64,v652:u64,v653:u64,v654:u64,v655:u64,v656:u64,v657:u64,v658:u64)
  jump b33(v638,v639,v640,v641,v642,v643,v644,v645,v646,v647,v648,v649,v650,v651,v652,v653,v654,v655,v656,v657,v658)
block b33(v667:readbuf,v668:mutbuf,v669:mutbuf,v670:u64,v671:u64,v672:u64,v673:u64,v674:u64,v675:u64,v676:u64,v677:u64,v678:u64,v679:u64,v680:u64,v681:u64,v682:u64,v683:u64,v684:u64,v685:u64,v686:u64,v687:u64)
  v688:u64 = const() {"value":0}
  jump b34(v667,v668,v669,v670,v671,v672,v673,v674,v675,v676,v677,v678,v679,v680,v681,v682,v683,v684,v685,v686,v687,v688)
block b34(v689:readbuf,v690:mutbuf,v691:mutbuf,v692:u64,v693:u64,v694:u64,v695:u64,v696:u64,v697:u64,v698:u64,v699:u64,v700:u64,v701:u64,v702:u64,v703:u64,v704:u64,v705:u64,v706:u64,v707:u64,v708:u64,v709:u64,v710:u64)
  v711:u64 = int.sub.wrap(v707,v708)
  v712:bool = compare.lt(v710,v711)
  branch v712 b35(v689,v690,v691,v692,v693,v694,v695,v696,v697,v698,v699,v700,v701,v702,v703,v704,v705,v706,v707,v708,v709,v710) b36(v689,v690,v691,v692,v693,v694,v695,v696,v697,v698,v699,v700,v701,v702,v703,v704,v705,v706,v707,v708,v709,v710)
block b35(v713:readbuf,v714:mutbuf,v715:mutbuf,v716:u64,v717:u64,v718:u64,v719:u64,v720:u64,v721:u64,v722:u64,v723:u64,v724:u64,v725:u64,v726:u64,v727:u64,v728:u64,v729:u64,v730:u64,v731:u64,v732:u64,v733:u64,v734:u64)
  v757:u64 = int.add.wrap(v733,v734)
  v758:u64 = int.add.wrap(v732,v734)
  v759:usize = int.cast(v758) {"mode":"wrap"}
  v760:u8 = buffer.load(v713,v759)
  v761:u64 = int.cast(v760) {"mode":"wrap"}
  v762:usize = int.cast(v757) {"mode":"wrap"}
  v763:u8 = int.cast(v761) {"mode":"wrap"}
  _ = buffer.store(v714,v762,v763)
  v764:u64 = const() {"value":1}
  v765:u64 = int.add.wrap(v734,v764)
  jump b34(v713,v714,v715,v716,v717,v718,v719,v720,v721,v722,v723,v724,v725,v726,v727,v728,v729,v730,v731,v732,v733,v765)
block b36(v735:readbuf,v736:mutbuf,v737:mutbuf,v738:u64,v739:u64,v740:u64,v741:u64,v742:u64,v743:u64,v744:u64,v745:u64,v746:u64,v747:u64,v748:u64,v749:u64,v750:u64,v751:u64,v752:u64,v753:u64,v754:u64,v755:u64,v756:u64)
  v766:u64 = const() {"value":8}
  v767:u64 = int.add.wrap(v745,v766)
  v768:u64 = const() {"value":1}
  v769:u64 = const() {"value":32}
  v770:u64 = int.shl.checked(v768,v769)
  v771:u64 = bit.or(v752,v770)
  v772:u64 = const() {"value":48}
  v773:u64 = int.shl.checked(v769,v772)
  v774:u64 = bit.or(v771,v773)
  v775:usize = int.cast(v767) {"mode":"wrap"}
  _ = buffer.store.u64.le(v736,v775,v774)
  v776:u64 = const() {"value":16}
  v777:u64 = int.add.wrap(v745,v776)
  v778:u64 = const() {"value":2}
  v779:bool = compare.eq(v749,v778)
  v780:u64 = const() {"value":3}
  v781:u64 = select(v779,v780,v778)
  v782:usize = int.cast(v777) {"mode":"wrap"}
  v783:u8 = int.cast(v781) {"mode":"wrap"}
  _ = buffer.store(v736,v782,v783)
  v784:u64 = const() {"value":18}
  v785:u64 = int.add.wrap(v745,v784)
  jump b37(v735,v736,v737,v738,v739,v740,v741,v742,v743,v744,v785,v746,v747,v748,v749)
block b37(v786:readbuf,v787:mutbuf,v788:mutbuf,v789:u64,v790:u64,v791:u64,v792:u64,v793:u64,v794:u64,v795:u64,v796:u64,v797:u64,v798:u64,v799:u64,v800:u64)
  v801:u64 = const() {"value":24}
  v802:u64 = int.add.wrap(v795,v801)
  jump b11(v786,v787,v788,v789,v790,v791,v792,v793,v794,v802,v796,v797,v798,v799)
end
fn f7(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45056}
  ret(v6)
end
fn f8(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45057}
  ret(v6)
end
fn f9(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45058}
  ret(v6)
end
fn f10(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45059}
  ret(v6)
end
fn f11(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45060}
  ret(v6)
end
