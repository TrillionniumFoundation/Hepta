hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":400}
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
  v32:bool = compare.lt(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b6(v24,v25,v26,v27,v28) b5(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64)
  v43:usize = buffer.len(v35)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:u64 = const() {"value":4194304}
  v46:bool = compare.lt(v44,v45)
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
  v59:u64 = buffer.load.u64.le(v51,v58)
  v60:u64 = const() {"value":282584257676671}
  v61:bool = compare.ne(v59,v60)
  branch v61 b10(v51,v52,v53,v54,v61) b9(v51,v52,v53,v54)
block b9(v62:readbuf,v63:mutbuf,v64:mutbuf,v65:u64)
  v72:u64 = const() {"value":16}
  v73:usize = int.cast(v72) {"mode":"wrap"}
  v74:u64 = buffer.load.u64.le(v62,v73)
  v75:u64 = const() {"value":4306960385}
  v76:bool = compare.ne(v74,v75)
  jump b10(v62,v63,v64,v65,v76)
block b10(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:bool)
  branch v71 b11(v67,v68,v69) b12(v67,v68,v69,v70)
block b11(v77:readbuf,v78:mutbuf,v79:mutbuf)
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
  branch v97 b13(v81,v82,v83) b14(v81,v82,v83,v89)
block b13(v98:readbuf,v99:mutbuf,v100:mutbuf)
  v108:u64 = const() {"value":4294967295}
  v109:u32 = int.cast(v108) {"mode":"wrap"}
  ret(v109)
block b14(v103:readbuf,v104:mutbuf,v105:mutbuf,v107:u64)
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
  branch v136 b15(v103,v104,v105) b16(v103,v104,v105,v107,v113,v117,v121,v125)
block b15(v137:readbuf,v138:mutbuf,v139:mutbuf)
  v155:u64 = const() {"value":4294967295}
  v156:u32 = int.cast(v155) {"mode":"wrap"}
  ret(v156)
block b16(v146:readbuf,v147:mutbuf,v148:mutbuf,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64)
  v157:u64 = const() {"value":88}
  v158:u64 = int.add.wrap(v150,v157)
  v159:usize = int.cast(v158) {"mode":"wrap"}
  v160:u64 = buffer.load.u64.le(v146,v159)
  v161:u64 = const() {"value":64}
  v162:bool = compare.ne(v160,v161)
  branch v162 b18(v146,v147,v148,v150,v151,v152,v153,v154,v162) b17(v146,v147,v148,v150,v151,v152,v153,v154)
block b17(v163:readbuf,v164:mutbuf,v165:mutbuf,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64)
  v183:u64 = const() {"value":64}
  v184:u64 = int.add.wrap(v183,v168)
  v185:bool = compare.lt(v169,v184)
  jump b18(v163,v164,v165,v167,v168,v169,v170,v171,v185)
block b18(v173:readbuf,v174:mutbuf,v175:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:bool)
  branch v182 b20(v173,v174,v175,v177,v178,v179,v180,v181,v182) b19(v173,v174,v175,v177,v178,v179,v180,v181)
block b19(v186:readbuf,v187:mutbuf,v188:mutbuf,v190:u64,v191:u64,v192:u64,v193:u64,v194:u64)
  v206:bool = compare.gt(v192,v190)
  jump b20(v186,v187,v188,v190,v191,v192,v193,v194,v206)
block b20(v196:readbuf,v197:mutbuf,v198:mutbuf,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:bool)
  branch v205 b21(v196,v197,v198) b22(v196,v197,v198,v200,v201,v202,v203,v204)
block b21(v207:readbuf,v208:mutbuf,v209:mutbuf)
  v225:u64 = const() {"value":4294967295}
  v226:u32 = int.cast(v225) {"mode":"wrap"}
  ret(v226)
block b22(v216:readbuf,v217:mutbuf,v218:mutbuf,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64)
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
  branch v239 b23(v216,v217,v218) b24(v216,v217,v218,v221,v222,v223,v224)
block b23(v240:readbuf,v241:mutbuf,v242:mutbuf)
  v258:u64 = const() {"value":4294967295}
  v259:u32 = int.cast(v258) {"mode":"wrap"}
  ret(v259)
block b24(v249:readbuf,v250:mutbuf,v251:mutbuf,v254:u64,v255:u64,v256:u64,v257:u64)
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
  branch v270 b25(v249,v250,v251) b26(v249,v250,v251,v254,v255,v256,v257,v265)
block b25(v271:readbuf,v272:mutbuf,v273:mutbuf)
  v291:u64 = const() {"value":4294967295}
  v292:u32 = int.cast(v291) {"mode":"wrap"}
  ret(v292)
block b26(v281:readbuf,v282:mutbuf,v283:mutbuf,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64)
  v293:u64 = const() {"value":2097152}
  v294:u64 = const() {"value":32}
  v295:u64 = int.mul.wrap(v290,v294)
  v296:u64 = int.add.wrap(v293,v295)
  v297:usize = int.cast(v296) {"mode":"wrap"}
  v298:u64 = buffer.load.u64.le(v283,v297)
  v299:u64 = call(v281,v282,v283,v286) {"function":"f4"}
  v300:u64 = const() {"value":1}
  v301:bool = compare.ne(v299,v300)
  branch v301 b27(v281,v282,v283) b28(v281,v282,v283,v286,v287,v288,v289,v290,v298)
block b27(v302:readbuf,v303:mutbuf,v304:mutbuf)
  v324:u64 = const() {"value":4294967295}
  v325:u32 = int.cast(v324) {"mode":"wrap"}
  ret(v325)
block b28(v313:readbuf,v314:mutbuf,v315:mutbuf,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64)
  v326:u64 = const() {"value":140}
  v327:u64 = int.add.wrap(v326,v323)
  v328:u64 = call(v314,v315,v322,v327) {"function":"f5"}
  v329:bool = compare.le(v328,v327)
  v330:u64 = const() {"value":3145728}
  v331:bool = compare.gt(v328,v330)
  v332:bool = bool.or(v329,v331)
  branch v332 b29(v313,v314,v315) b30(v313,v314,v315,v318,v319,v320,v321,v322,v323,v327,v328)
block b29(v333:readbuf,v334:mutbuf,v335:mutbuf)
  v359:u64 = const() {"value":4294967295}
  v360:u32 = int.cast(v359) {"mode":"wrap"}
  ret(v360)
block b30(v346:readbuf,v347:mutbuf,v348:mutbuf,v351:u64,v352:u64,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64)
  v361:u64 = const() {"value":8}
  v362:u64 = int.mul.wrap(v355,v361)
  v363:u64 = int.add.wrap(v358,v362)
  v364:u64 = const() {"value":20}
  v365:u64 = int.mul.wrap(v355,v364)
  v366:u64 = int.add.wrap(v363,v365)
  v367:u64 = const() {"value":0}
  jump b31(v346,v347,v348,v351,v352,v353,v354,v355,v356,v357,v358,v363,v366,v367)
block b31(v368:readbuf,v369:mutbuf,v370:mutbuf,v373:u64,v374:u64,v375:u64,v376:u64,v377:u64,v378:u64,v379:u64,v380:u64,v381:u64,v382:u64,v383:u64)
  v384:bool = compare.lt(v383,v377)
  branch v384 b32(v368,v369,v370,v373,v374,v375,v376,v377,v378,v379,v380,v381,v382,v383) b33(v368,v369,v370,v373,v374,v375,v376,v377,v378,v379,v380,v381,v382)
block b32(v385:readbuf,v386:mutbuf,v387:mutbuf,v390:u64,v391:u64,v392:u64,v393:u64,v394:u64,v395:u64,v396:u64,v397:u64,v398:u64,v399:u64,v400:u64)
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
  jump b31(v385,v386,v387,v390,v391,v392,v393,v394,v395,v396,v397,v398,v399,v452)
block b33(v401:readbuf,v402:mutbuf,v403:mutbuf,v406:u64,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v412:u64,v413:u64,v414:u64,v415:u64)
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
  branch v25 b2(v16,v17,v18,v19,v20,v21,v22,v23,v24) b3(v16,v17,v18,v19,v21,v22,v23,v24)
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
  v53:u64 = const() {"value":15078060347766112268}
  v54:bool = compare.eq(v47,v53)
  branch v54 b4(v26,v27,v28,v29,v30,v31,v32,v33,v34,v47) b5(v26,v27,v28,v29,v30,v31,v32,v33,v34,v47,v49)
block b3(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:u64,v40:u64,v41:u64,v42:u64,v43:u64)
  v1116:bool = compare.ne(v40,v38)
  branch v1116 b72(v35,v36,v37) b73(v35,v36,v37,v41,v42,v43)
block b4(v55:readbuf,v56:mutbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64)
  v77:u64 = const() {"value":1024}
  v78:bool = compare.ge(v62,v77)
  branch v78 b7(v55,v56,v57,v58,v59,v60,v61,v62,v63,v64,v78) b6(v55,v56,v57,v58,v59,v60,v61,v62,v63,v64)
block b5(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64)
  v188:u64 = const() {"value":10448355523509058557}
  v189:bool = compare.eq(v75,v188)
  v190:u64 = const() {"value":17942345308411267071}
  v191:bool = compare.eq(v75,v190)
  v192:bool = bool.or(v189,v191)
  branch v192 b12(v66,v67,v68,v69,v70,v71,v72,v73,v74,v75) b13(v66,v67,v68,v69,v70,v71,v72,v73,v74,v75,v76)
block b6(v79:readbuf,v80:mutbuf,v81:mutbuf,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v103:u64 = const() {"value":2}
  v104:bool = compare.ne(v83,v103)
  jump b7(v79,v80,v81,v82,v83,v84,v85,v86,v87,v88,v104)
block b7(v91:readbuf,v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v102:bool)
  branch v102 b9(v91,v92,v93,v94,v95,v96,v97,v98,v99,v100,v102) b8(v91,v92,v93,v94,v95,v96,v97,v98,v99,v100)
block b8(v105:readbuf,v106:mutbuf,v107:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64)
  v129:u64 = call(v105,v110,v108) {"function":"f8"}
  v130:u64 = const() {"value":1}
  v131:bool = compare.ne(v129,v130)
  jump b9(v105,v106,v107,v108,v109,v110,v111,v112,v113,v114,v131)
block b9(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64,v128:bool)
  branch v128 b10(v117,v118,v119) b11(v117,v118,v119,v120,v121,v122,v123,v124,v125,v126)
block b10(v132:readbuf,v133:mutbuf,v134:mutbuf)
  v154:u64 = const() {"value":0}
  ret(v154)
block b11(v143:readbuf,v144:mutbuf,v145:mutbuf,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v155:u64 = const() {"value":2097152}
  v156:u64 = const() {"value":32}
  v157:u64 = int.mul.wrap(v156,v150)
  v158:u64 = int.add.wrap(v155,v157)
  v159:usize = int.cast(v158) {"mode":"wrap"}
  _ = buffer.store.u64.le(v145,v159,v149)
  v160:u64 = const() {"value":8}
  v161:u64 = int.add.wrap(v158,v160)
  v162:u64 = const() {"value":0}
  v163:usize = int.cast(v161) {"mode":"wrap"}
  _ = buffer.store.u64.le(v145,v163,v162)
  v164:u64 = const() {"value":16}
  v165:u64 = int.add.wrap(v158,v164)
  v166:usize = int.cast(v165) {"mode":"wrap"}
  _ = buffer.store.u64.le(v145,v166,v151)
  v167:u64 = const() {"value":1}
  v168:u64 = int.add.wrap(v150,v167)
  v169:u64 = const() {"value":140}
  v170:u64 = int.add.wrap(v169,v149)
  v171:u64 = const() {"value":10448355523509058557}
  v172:usize = int.cast(v170) {"mode":"wrap"}
  _ = buffer.store.u64.le(v144,v172,v171)
  v173:u64 = const() {"value":148}
  v174:u64 = int.add.wrap(v173,v149)
  v175:usize = int.cast(v174) {"mode":"wrap"}
  _ = buffer.store.u64.le(v144,v175,v152)
  v176:u64 = const() {"value":156}
  v177:u64 = int.add.wrap(v176,v149)
  v178:u64 = const() {"value":17365886266171720703}
  v179:usize = int.cast(v177) {"mode":"wrap"}
  _ = buffer.store.u64.le(v144,v179,v178)
  v180:u64 = const() {"value":164}
  v181:u64 = int.add.wrap(v180,v149)
  v182:u64 = const() {"value":1426063265}
  v183:usize = int.cast(v181) {"mode":"wrap"}
  _ = buffer.store.u64.le(v144,v183,v182)
  v184:u64 = const() {"value":28}
  v185:u64 = int.add.wrap(v149,v184)
  v186:u64 = const() {"value":20}
  v187:u64 = int.add.wrap(v148,v186)
  jump b1(v143,v144,v145,v146,v147,v187,v185,v168,v151)
block b12(v193:readbuf,v194:mutbuf,v195:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64,v202:u64)
  v215:u64 = const() {"value":1024}
  v216:bool = compare.ge(v200,v215)
  branch v216 b14(v193,v194,v195) b15(v193,v194,v195,v196,v197,v198,v199,v200,v201,v202)
block b13(v204:readbuf,v205:mutbuf,v206:mutbuf,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64)
  v630:u64 = const() {"value":2432697279}
  v631:bool = compare.eq(v214,v630)
  v632:u64 = const() {"value":4181722110}
  v633:bool = compare.eq(v214,v632)
  v634:bool = bool.or(v631,v633)
  branch v634 b39(v204,v205,v206,v207,v208,v209,v210,v211,v212,v213,v214) b40(v204,v205,v206,v207,v208,v209,v210,v211,v212,v213,v214)
block b14(v217:readbuf,v218:mutbuf,v219:mutbuf)
  v239:u64 = const() {"value":0}
  ret(v239)
block b15(v228:readbuf,v229:mutbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64)
  v240:u64 = const() {"value":0}
  v241:u64 = const() {"value":1}
  v242:bool = compare.eq(v232,v241)
  branch v242 b16(v228,v229,v230,v231,v232,v233,v234,v235,v236,v237) b20(v228,v229,v230,v231,v232,v233,v234,v235,v236,v240)
block b16(v243:readbuf,v244:mutbuf,v245:mutbuf,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64,v251:u64,v252:u64)
  v267:u64 = const() {"value":72}
  v268:u64 = int.add.wrap(v248,v267)
  v269:usize = int.cast(v268) {"mode":"wrap"}
  v270:u64 = buffer.load.u64.le(v243,v269)
  v271:u64 = const() {"value":4294967295}
  v272:u64 = bit.and(v270,v271)
  v273:u64 = const() {"value":10448355523509058557}
  v274:bool = compare.ne(v252,v273)
  v275:u64 = const() {"value":4290774015}
  v276:u64 = bit.and(v272,v275)
  v277:u64 = const() {"value":3510633471}
  v278:bool = compare.ne(v276,v277)
  v279:bool = bool.or(v274,v278)
  branch v279 b18(v243,v244,v245) b19(v243,v244,v245,v246,v247,v248,v249,v250,v251,v272)
block b18(v280:readbuf,v281:mutbuf,v282:mutbuf)
  v306:u64 = const() {"value":0}
  ret(v306)
block b19(v293:readbuf,v294:mutbuf,v295:mutbuf,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64,v305:u64)
  v307:u64 = const() {"value":10}
  v308:u64 = int.shr.checked(v305,v307)
  v309:u64 = const() {"value":4095}
  v310:u64 = bit.and(v308,v309)
  v311:u64 = const() {"value":12}
  v312:u64 = int.add.wrap(v298,v311)
  jump b25(v293,v294,v295,v296,v297,v312,v299,v300,v301,v310)
block b20(v313:readbuf,v314:mutbuf,v315:mutbuf,v316:u64,v317:u64,v318:u64,v319:u64,v320:u64,v321:u64,v324:u64)
  v325:bool = compare.lt(v318,v316)
  branch v325 b21(v313,v314,v315,v316,v317,v318,v319,v320,v321,v324) b22(v313,v314,v315,v316,v317,v318,v319,v320,v321,v324,v325)
block b21(v326:readbuf,v327:mutbuf,v328:mutbuf,v329:u64,v330:u64,v331:u64,v332:u64,v333:u64,v334:u64,v337:u64)
  v352:u64 = const() {"value":64}
  v353:u64 = int.add.wrap(v331,v352)
  v354:usize = int.cast(v353) {"mode":"wrap"}
  v355:u64 = buffer.load.u64.le(v326,v354)
  v356:u64 = const() {"value":17942345308411267071}
  v357:bool = compare.eq(v355,v356)
  jump b22(v326,v327,v328,v329,v330,v331,v332,v333,v334,v337,v357)
block b22(v339:readbuf,v340:mutbuf,v341:mutbuf,v342:u64,v343:u64,v344:u64,v345:u64,v346:u64,v347:u64,v350:u64,v351:bool)
  branch v351 b23(v339,v340,v341,v342,v343,v344,v345,v346,v347,v350) b25(v339,v340,v341,v342,v343,v344,v345,v346,v347,v350)
block b23(v358:readbuf,v359:mutbuf,v360:mutbuf,v361:u64,v362:u64,v363:u64,v364:u64,v365:u64,v366:u64,v369:u64)
  v382:u64 = const() {"value":1}
  v383:u64 = int.add.wrap(v369,v382)
  v384:u64 = const() {"value":8}
  v385:u64 = int.add.wrap(v363,v384)
  jump b20(v358,v359,v360,v361,v362,v385,v364,v365,v366,v383)
block b25(v386:readbuf,v387:mutbuf,v388:mutbuf,v389:u64,v390:u64,v391:u64,v392:u64,v393:u64,v394:u64,v397:u64)
  v398:u64 = const() {"value":1}
  v399:bool = compare.lt(v397,v398)
  v400:u64 = const() {"value":16}
  v401:bool = compare.gt(v397,v400)
  v402:bool = bool.or(v399,v401)
  branch v402 b26(v386,v387,v388) b27(v386,v387,v388,v389,v390,v391,v392,v393,v394,v397)
block b26(v403:readbuf,v404:mutbuf,v405:mutbuf)
  v427:u64 = const() {"value":0}
  ret(v427)
block b27(v415:readbuf,v416:mutbuf,v417:mutbuf,v418:u64,v419:u64,v420:u64,v421:u64,v422:u64,v423:u64,v426:u64)
  v428:u64 = const() {"value":2097152}
  v429:u64 = const() {"value":32}
  v430:u64 = int.mul.wrap(v429,v422)
  v431:u64 = int.add.wrap(v428,v430)
  v432:usize = int.cast(v431) {"mode":"wrap"}
  _ = buffer.store.u64.le(v417,v432,v421)
  v433:u64 = const() {"value":8}
  v434:u64 = int.add.wrap(v431,v433)
  v435:usize = int.cast(v434) {"mode":"wrap"}
  _ = buffer.store.u64.le(v417,v435,v426)
  v436:u64 = const() {"value":16}
  v437:u64 = int.add.wrap(v431,v436)
  v438:usize = int.cast(v437) {"mode":"wrap"}
  _ = buffer.store.u64.le(v417,v438,v423)
  v439:u64 = const() {"value":1}
  v440:u64 = int.add.wrap(v422,v439)
  v441:u64 = const() {"value":140}
  v442:u64 = int.add.wrap(v441,v421)
  v443:u64 = const() {"value":10448355523509058557}
  v444:usize = int.cast(v442) {"mode":"wrap"}
  _ = buffer.store.u64.le(v416,v444,v443)
  v445:u64 = int.add.wrap(v421,v433)
  v446:u64 = const() {"value":0}
  jump b28(v415,v416,v417,v418,v419,v420,v445,v440,v423,v426,v446)
block b28(v447:readbuf,v448:mutbuf,v449:mutbuf,v450:u64,v451:u64,v452:u64,v453:u64,v454:u64,v455:u64,v458:u64,v460:u64)
  v461:bool = compare.lt(v460,v458)
  branch v461 b29(v447,v448,v449,v450,v451,v452,v453,v454,v455,v458,v460) b30(v447,v448,v449,v450,v451,v452,v453,v454,v455,v458)
block b29(v462:readbuf,v463:mutbuf,v464:mutbuf,v465:u64,v466:u64,v467:u64,v468:u64,v469:u64,v470:u64,v473:u64,v475:u64)
  v490:u64 = const() {"value":140}
  v491:u64 = int.add.wrap(v490,v468)
  v492:u64 = const() {"value":17942345312706234367}
  v493:usize = int.cast(v491) {"mode":"wrap"}
  _ = buffer.store.u64.le(v463,v493,v492)
  v494:u64 = const() {"value":8}
  v495:u64 = int.add.wrap(v468,v494)
  v496:u64 = const() {"value":1}
  v497:u64 = int.add.wrap(v475,v496)
  jump b28(v462,v463,v464,v465,v466,v467,v495,v469,v470,v473,v497)
block b30(v476:readbuf,v477:mutbuf,v478:mutbuf,v479:u64,v480:u64,v481:u64,v482:u64,v483:u64,v484:u64,v487:u64)
  v498:u64 = const() {"value":2}
  v499:bool = compare.eq(v480,v498)
  branch v499 b31(v476,v477,v478,v479,v480,v481,v482,v483,v484,v487) b1(v476,v477,v478,v479,v480,v481,v482,v483,v484)
block b31(v500:readbuf,v501:mutbuf,v502:mutbuf,v503:u64,v504:u64,v505:u64,v506:u64,v507:u64,v508:u64,v511:u64)
  v528:u64 = call(v500,v505,v503,v511) {"function":"f7"}
  v529:u64 = const() {"value":4294967295}
  v530:bool = compare.eq(v528,v529)
  branch v530 b33(v500,v501,v502) b34(v500,v501,v502,v503,v504,v505,v506,v507,v508,v528)
block b33(v531:readbuf,v532:mutbuf,v533:mutbuf)
  v561:u64 = const() {"value":0}
  ret(v561)
block b34(v546:readbuf,v547:mutbuf,v548:mutbuf,v549:u64,v550:u64,v551:u64,v552:u64,v553:u64,v554:u64,v560:u64)
  v562:u64 = const() {"value":0}
  v563:bool = compare.ne(v560,v562)
  branch v563 b35(v546,v547,v548,v549,v550,v551,v552,v553,v554) b1(v546,v547,v548,v549,v550,v551,v552,v553,v554)
block b35(v564:readbuf,v565:mutbuf,v566:mutbuf,v567:u64,v568:u64,v569:u64,v570:u64,v571:u64,v572:u64)
  v594:u64 = const() {"value":140}
  v595:u64 = int.add.wrap(v594,v570)
  v596:u64 = const() {"value":2432713644}
  v597:usize = int.cast(v595) {"mode":"wrap"}
  _ = buffer.store.u64.le(v565,v597,v596)
  v598:u64 = const() {"value":4}
  v599:u64 = int.add.wrap(v569,v598)
  v600:u64 = int.add.wrap(v570,v598)
  jump b1(v564,v565,v566,v567,v568,v599,v600,v571,v572)
block b39(v635:readbuf,v636:mutbuf,v637:mutbuf,v638:u64,v639:u64,v640:u64,v641:u64,v642:u64,v643:u64,v644:u64,v645:u64)
  v657:u64 = const() {"value":0}
  v658:bool = compare.eq(v642,v657)
  branch v658 b42(v635,v636,v637,v638,v639,v640,v641,v642,v643,v644,v645,v658) b41(v635,v636,v637,v638,v639,v640,v641,v642,v643,v644,v645)
block b40(v646:readbuf,v647:mutbuf,v648:mutbuf,v649:u64,v650:u64,v651:u64,v652:u64,v653:u64,v654:u64,v655:u64,v656:u64)
  v884:u64 = const() {"value":15168136502136801984}
  v885:bool = compare.eq(v655,v884)
  branch v885 b56(v646,v647,v648,v649,v650,v651,v652,v653,v654) b57(v646,v647,v648,v649,v650,v651,v652,v653,v654,v656)
block b41(v659:readbuf,v660:mutbuf,v661:mutbuf,v662:u64,v663:u64,v664:u64,v665:u64,v666:u64,v667:u64,v668:u64,v669:u64)
  v683:u64 = const() {"value":3145728}
  v684:bool = compare.ge(v667,v683)
  jump b42(v659,v660,v661,v662,v663,v664,v665,v666,v667,v668,v669,v684)
block b42(v671:readbuf,v672:mutbuf,v673:mutbuf,v674:u64,v675:u64,v676:u64,v677:u64,v678:u64,v679:u64,v680:u64,v681:u64,v682:bool)
  branch v682 b44(v671,v672,v673,v674,v675,v676,v677,v678,v679,v680,v681,v682) b43(v671,v672,v673,v674,v675,v676,v677,v678,v679,v680,v681)
block b43(v685:readbuf,v686:mutbuf,v687:mutbuf,v688:u64,v689:u64,v690:u64,v691:u64,v692:u64,v693:u64,v694:u64,v695:u64)
  v709:u64 = const() {"value":72}
  v710:u64 = int.add.wrap(v690,v709)
  v711:usize = int.cast(v710) {"mode":"wrap"}
  v712:u64 = buffer.load.u64.le(v685,v711)
  v713:u64 = const() {"value":4294967295}
  v714:u64 = bit.and(v712,v713)
  v715:u64 = const() {"value":3596551104}
  v716:bool = compare.ne(v714,v715)
  jump b44(v685,v686,v687,v688,v689,v690,v691,v692,v693,v694,v695,v716)
block b44(v697:readbuf,v698:mutbuf,v699:mutbuf,v700:u64,v701:u64,v702:u64,v703:u64,v704:u64,v705:u64,v706:u64,v707:u64,v708:bool)
  branch v708 b45(v697,v698,v699) b46(v697,v698,v699,v700,v701,v702,v703,v704,v705,v706,v707)
block b45(v717:readbuf,v718:mutbuf,v719:mutbuf)
  v739:u64 = const() {"value":0}
  ret(v739)
block b46(v728:readbuf,v729:mutbuf,v730:mutbuf,v731:u64,v732:u64,v733:u64,v734:u64,v735:u64,v736:u64,v737:u64,v738:u64)
  v740:u64 = const() {"value":1}
  v741:bool = compare.eq(v732,v740)
  branch v741 b47(v728,v729,v730,v731,v732,v733,v734,v735,v736,v737) b48(v728,v729,v730,v731,v732,v733,v734,v735,v736,v737,v738)
block b47(v742:readbuf,v743:mutbuf,v744:mutbuf,v745:u64,v746:u64,v747:u64,v748:u64,v749:u64,v750:u64,v751:u64)
  v764:u64 = const() {"value":12160136797866689471}
  v765:bool = compare.ne(v751,v764)
  branch v765 b49(v742,v743,v744) b55(v742,v743,v744,v745,v746,v747,v748,v749,v750)
block b48(v753:readbuf,v754:mutbuf,v755:mutbuf,v756:u64,v757:u64,v758:u64,v759:u64,v760:u64,v761:u64,v762:u64,v763:u64)
  v789:u64 = const() {"value":2097128}
  v790:u64 = const() {"value":32}
  v791:u64 = int.mul.wrap(v790,v760)
  v792:u64 = int.add.wrap(v789,v791)
  v793:usize = int.cast(v792) {"mode":"wrap"}
  v794:u64 = buffer.load.u64.le(v755,v793)
  v795:u64 = const() {"value":0}
  v796:bool = compare.eq(v794,v795)
  v797:u64 = const() {"value":1024}
  v798:u64 = select(v796,v797,v794)
  v799:u64 = const() {"value":4181722110}
  v800:bool = compare.ne(v763,v799)
  branch v800 b52(v753,v754,v755,v756,v757,v758,v759,v760,v761,v800) b51(v753,v754,v755,v756,v757,v758,v759,v760,v761,v762,v798)
block b49(v766:readbuf,v767:mutbuf,v768:mutbuf)
  v788:u64 = const() {"value":0}
  ret(v788)
block b51(v801:readbuf,v802:mutbuf,v803:mutbuf,v804:u64,v805:u64,v806:u64,v807:u64,v808:u64,v809:u64,v810:u64,v812:u64)
  v827:u64 = const() {"value":32}
  v828:u64 = int.shr.checked(v810,v827)
  v829:u64 = const() {"value":2436891647}
  v830:u64 = const() {"value":10}
  v831:u64 = int.shl.checked(v812,v830)
  v832:u64 = bit.or(v829,v831)
  v833:bool = compare.ne(v828,v832)
  jump b52(v801,v802,v803,v804,v805,v806,v807,v808,v809,v833)
block b52(v814:readbuf,v815:mutbuf,v816:mutbuf,v817:u64,v818:u64,v819:u64,v820:u64,v821:u64,v822:u64,v826:bool)
  branch v826 b53(v814,v815,v816) b55(v814,v815,v816,v817,v818,v819,v820,v821,v822)
block b53(v834:readbuf,v835:mutbuf,v836:mutbuf)
  v858:u64 = const() {"value":0}
  ret(v858)
block b55(v859:readbuf,v860:mutbuf,v861:mutbuf,v862:u64,v863:u64,v864:u64,v865:u64,v866:u64,v867:u64)
  v870:usize = int.cast(v867) {"mode":"wrap"}
  _ = buffer.store.u64.le(v861,v870,v865)
  v871:u64 = const() {"value":8}
  v872:u64 = int.add.wrap(v867,v871)
  v873:u64 = const() {"value":140}
  v874:u64 = int.add.wrap(v873,v865)
  v875:u64 = const() {"value":12160136797866689471}
  v876:usize = int.cast(v874) {"mode":"wrap"}
  _ = buffer.store.u64.le(v860,v876,v875)
  v877:u64 = const() {"value":148}
  v878:u64 = int.add.wrap(v877,v865)
  v879:u64 = const() {"value":3596551104}
  v880:usize = int.cast(v878) {"mode":"wrap"}
  _ = buffer.store.u64.le(v860,v880,v879)
  v881:u64 = const() {"value":12}
  v882:u64 = int.add.wrap(v865,v881)
  v883:u64 = int.add.wrap(v864,v881)
  jump b1(v859,v860,v861,v862,v863,v883,v882,v866,v872)
block b56(v886:readbuf,v887:mutbuf,v888:mutbuf,v889:u64,v890:u64,v891:u64,v892:u64,v893:u64,v894:u64)
  v908:u64 = const() {"value":1}
  v909:bool = compare.ne(v890,v908)
  branch v909 b59(v886,v887,v888,v889,v890,v891,v892,v893,v894,v909) b58(v886,v887,v888,v889,v890,v891,v892,v893,v894)
block b57(v897:readbuf,v898:mutbuf,v899:mutbuf,v900:u64,v901:u64,v902:u64,v903:u64,v904:u64,v905:u64,v907:u64)
  v1033:u64 = const() {"value":4292870175}
  v1034:u64 = bit.and(v907,v1033)
  v1035:u64 = const() {"value":3556769793}
  v1036:bool = compare.eq(v1034,v1035)
  v1037:u64 = const() {"value":3596551104}
  v1038:bool = compare.eq(v907,v1037)
  v1039:bool = bool.or(v1036,v1038)
  v1040:u64 = const() {"value":0}
  v1041:bool = compare.eq(v904,v1040)
  v1042:bool = bool.or(v1039,v1041)
  branch v1042 b66(v897,v898,v899) b67(v897,v898,v899,v900,v901,v902,v903,v904,v905,v907)
block b58(v910:readbuf,v911:mutbuf,v912:mutbuf,v913:u64,v914:u64,v915:u64,v916:u64,v917:u64,v918:u64)
  v934:u64 = const() {"value":4}
  v935:bool = compare.lt(v915,v934)
  jump b59(v910,v911,v912,v913,v914,v915,v916,v917,v918,v935)
block b59(v922:readbuf,v923:mutbuf,v924:mutbuf,v925:u64,v926:u64,v927:u64,v928:u64,v929:u64,v930:u64,v933:bool)
  branch v933 b61(v922,v923,v924,v925,v926,v927,v928,v929,v930,v933) b60(v922,v923,v924,v925,v926,v927,v928,v929,v930)
block b60(v936:readbuf,v937:mutbuf,v938:mutbuf,v939:u64,v940:u64,v941:u64,v942:u64,v943:u64,v944:u64)
  v960:u64 = const() {"value":72}
  v961:u64 = int.add.wrap(v941,v960)
  v962:usize = int.cast(v961) {"mode":"wrap"}
  v963:u64 = buffer.load.u64.le(v936,v962)
  v964:u64 = const() {"value":4294967295}
  v965:u64 = bit.and(v963,v964)
  v966:u64 = const() {"value":3556769793}
  v967:bool = compare.ne(v965,v966)
  jump b61(v936,v937,v938,v939,v940,v941,v942,v943,v944,v967)
block b61(v948:readbuf,v949:mutbuf,v950:mutbuf,v951:u64,v952:u64,v953:u64,v954:u64,v955:u64,v956:u64,v959:bool)
  branch v959 b62(v948,v949,v950) b63(v948,v949,v950,v951,v952,v953,v954,v955,v956)
block b62(v968:readbuf,v969:mutbuf,v970:mutbuf)
  v990:u64 = const() {"value":0}
  ret(v990)
block b63(v979:readbuf,v980:mutbuf,v981:mutbuf,v982:u64,v983:u64,v984:u64,v985:u64,v986:u64,v987:u64)
  v991:u64 = const() {"value":60}
  v992:u64 = int.add.wrap(v984,v991)
  v993:usize = int.cast(v992) {"mode":"wrap"}
  v994:u64 = buffer.load.u64.le(v979,v993)
  v995:u64 = const() {"value":4294967280}
  v996:u64 = bit.and(v994,v995)
  v997:u64 = const() {"value":1409286272}
  v998:bool = compare.ne(v996,v997)
  branch v998 b64(v979,v980,v981) b65(v979,v980,v981,v982,v983,v984,v985,v986,v987)
block b64(v999:readbuf,v1000:mutbuf,v1001:mutbuf)
  v1021:u64 = const() {"value":0}
  ret(v1021)
block b65(v1010:readbuf,v1011:mutbuf,v1012:mutbuf,v1013:u64,v1014:u64,v1015:u64,v1016:u64,v1017:u64,v1018:u64)
  v1022:u64 = const() {"value":140}
  v1023:u64 = int.add.wrap(v1022,v1016)
  v1024:u64 = const() {"value":15285228958604331712}
  v1025:usize = int.cast(v1023) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1011,v1025,v1024)
  v1026:u64 = const() {"value":148}
  v1027:u64 = int.add.wrap(v1026,v1016)
  v1028:u64 = const() {"value":3558869696}
  v1029:usize = int.cast(v1027) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1011,v1029,v1028)
  v1030:u64 = const() {"value":12}
  v1031:u64 = int.add.wrap(v1015,v1030)
  v1032:u64 = int.add.wrap(v1016,v1030)
  jump b1(v1010,v1011,v1012,v1013,v1014,v1031,v1032,v1017,v1018)
block b66(v1043:readbuf,v1044:mutbuf,v1045:mutbuf)
  v1065:u64 = const() {"value":0}
  ret(v1065)
block b67(v1054:readbuf,v1055:mutbuf,v1056:mutbuf,v1057:u64,v1058:u64,v1059:u64,v1060:u64,v1061:u64,v1062:u64,v1064:u64)
  v1066:u64 = const() {"value":140}
  v1067:u64 = int.add.wrap(v1066,v1060)
  v1068:usize = int.cast(v1067) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1055,v1068,v1064)
  v1069:u64 = const() {"value":4}
  v1070:u64 = int.add.wrap(v1059,v1069)
  v1071:u64 = int.add.wrap(v1060,v1069)
  jump b1(v1054,v1055,v1056,v1057,v1058,v1070,v1071,v1061,v1062)
block b72(v1117:readbuf,v1118:mutbuf,v1119:mutbuf)
  v1135:u64 = const() {"value":0}
  ret(v1135)
block b73(v1126:readbuf,v1127:mutbuf,v1128:mutbuf,v1132:u64,v1133:u64,v1134:u64)
  v1136:u64 = const() {"value":2097152}
  v1137:u64 = const() {"value":32}
  v1138:u64 = int.mul.wrap(v1137,v1133)
  v1139:u64 = int.add.wrap(v1136,v1138)
  v1140:usize = int.cast(v1139) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1128,v1140,v1132)
  v1141:u64 = const() {"value":2097168}
  v1142:u64 = int.add.wrap(v1141,v1138)
  v1143:usize = int.cast(v1142) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1128,v1143,v1134)
  ret(v1133)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:readbuf,v6:mutbuf,v7:mutbuf,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5,v6,v7)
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
  branch v30 b4(v11,v12,v13,v14,v15,v26) b10(v11,v12,v13,v14,v15)
block b3(v16:readbuf,v17:mutbuf,v18:mutbuf)
  v117:u64 = const() {"value":1}
  ret(v117)
block b4(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64)
  v43:u64 = const() {"value":2}
  v44:u64 = int.shl.checked(v36,v43)
  v45:u64 = int.add.wrap(v35,v44)
  v46:u64 = const() {"value":268435455}
  v47:u64 = bit.and(v45,v46)
  v48:bool = compare.ge(v47,v34)
  branch v48 b6(v31,v32,v33) b7(v31,v32,v33,v34,v35,v47)
block b6(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v63:u64 = const() {"value":0}
  ret(v63)
block b7(v56:readbuf,v57:mutbuf,v58:mutbuf,v59:u64,v60:u64,v62:u64)
  v64:u64 = const() {"value":64}
  v65:u64 = int.add.wrap(v64,v62)
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v56,v66)
  v68:u64 = const() {"value":10448355523509058557}
  v69:bool = compare.ne(v67,v68)
  v70:u64 = const() {"value":17942345308411267071}
  v71:bool = compare.ne(v67,v70)
  v72:bool = bool.and(v69,v71)
  v73:u64 = const() {"value":15078060347766112268}
  v74:bool = compare.ne(v67,v73)
  v75:bool = bool.and(v72,v74)
  branch v75 b8(v56,v57,v58) b9(v56,v57,v58,v59,v60,v62)
block b8(v76:readbuf,v77:mutbuf,v78:mutbuf)
  v92:u64 = const() {"value":0}
  ret(v92)
block b9(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64,v88:u64,v90:u64)
  v93:u64 = const() {"value":2}
  v94:u64 = int.mul.wrap(v88,v93)
  v95:usize = int.cast(v94) {"mode":"wrap"}
  v96:u64 = buffer.load.u64.le(v86,v95)
  v97:u64 = int.mul.wrap(v90,v93)
  v98:usize = int.cast(v97) {"mode":"wrap"}
  v99:u64 = buffer.load.u64.le(v86,v98)
  v100:u64 = const() {"value":140}
  v101:u64 = int.add.wrap(v100,v96)
  v102:u64 = const() {"value":2483027968}
  v103:u64 = int.sub.wrap(v99,v96)
  v104:u64 = int.shr.checked(v103,v93)
  v105:u64 = const() {"value":67108863}
  v106:u64 = bit.and(v104,v105)
  v107:u64 = bit.or(v102,v106)
  v108:u64 = call(v85,v101,v107) {"function":"f1"}
  jump b10(v84,v85,v86,v87,v88)
block b10(v109:readbuf,v110:mutbuf,v111:mutbuf,v112:u64,v113:u64)
  v115:u64 = const() {"value":4}
  v116:u64 = int.add.wrap(v113,v115)
  jump b1(v109,v110,v111,v112,v116)
end
fn f5(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v3)
block b1(v5:mutbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64)
  v11:bool = compare.lt(v9,v7)
  branch v11 b2(v5,v6,v7,v8,v9,v10) b3(v5,v6,v10)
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
  branch v63 b4(v12,v13) b5(v12,v13,v14,v15,v16,v17,v33,v39,v43,v47,v51,v54,v58)
block b3(v18:mutbuf,v19:mutbuf,v23:u64)
  ret(v23)
block b4(v64:mutbuf,v65:mutbuf)
  v92:u64 = const() {"value":0}
  ret(v92)
block b5(v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v93:u64 = const() {"value":31}
  v94:bool = compare.le(v90,v93)
  branch v94 b6(v78,v79,v80,v81,v82,v83,v85,v86,v87,v88,v89,v90,v91) b7(v78,v79,v80,v81,v82,v83,v85,v86,v87,v88,v89,v90,v91)
block b6(v95:mutbuf,v96:mutbuf,v97:u64,v98:u64,v99:u64,v100:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v123:u64 = const() {"value":22}
  v124:u64 = int.shl.checked(v107,v123)
  v125:u64 = bit.or(v103,v124)
  v126:u64 = const() {"value":27}
  v127:u64 = int.shl.checked(v108,v126)
  v128:u64 = bit.or(v125,v127)
  v129:u64 = call(v95,v100,v128) {"function":"f1"}
  v130:u64 = const() {"value":4}
  v131:u64 = int.add.wrap(v100,v130)
  jump b9(v95,v96,v97,v98,v99,v131,v102,v104,v105,v106,v108)
block b7(v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64)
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
  jump b9(v109,v110,v111,v112,v113,v140,v116,v118,v119,v120,v122)
block b9(v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64,v162:u64,v164:u64,v165:u64,v166:u64,v168:u64)
  v169:bool = compare.lt(v165,v166)
  branch v169 b10(v155,v156,v157,v158,v159,v160,v162,v164,v165,v166,v168) b11(v155,v156,v157,v158,v159,v160,v164,v168)
block b10(v170:mutbuf,v171:mutbuf,v172:u64,v173:u64,v174:u64,v175:u64,v177:u64,v179:u64,v180:u64,v181:u64,v183:u64)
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
  jump b9(v170,v171,v172,v173,v174,v210,v177,v179,v212,v181,v183)
block b11(v184:mutbuf,v185:mutbuf,v186:u64,v187:u64,v188:u64,v189:u64,v193:u64,v197:u64)
  v213:u64 = const() {"value":4}
  v214:u64 = int.mul.wrap(v213,v197)
  v215:u64 = int.add.wrap(v189,v214)
  v216:u64 = const() {"value":0}
  jump b12(v184,v185,v186,v187,v188,v189,v193,v215,v216)
block b12(v217:mutbuf,v218:mutbuf,v219:u64,v220:u64,v221:u64,v222:u64,v226:u64,v231:u64,v232:u64)
  v233:bool = compare.lt(v232,v226)
  branch v233 b13(v217,v218,v219,v220,v221,v222,v226,v231,v232) b14(v217,v218,v219,v220,v221,v222,v231)
block b13(v234:mutbuf,v235:mutbuf,v236:u64,v237:u64,v238:u64,v239:u64,v243:u64,v248:u64,v249:u64)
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
  jump b12(v234,v235,v236,v237,v238,v280,v243,v248,v281)
block b14(v250:mutbuf,v251:mutbuf,v252:u64,v253:u64,v254:u64,v255:u64,v264:u64)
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
  jump b15(v250,v251,v252,v253,v254,v296,v264)
block b15(v297:mutbuf,v298:mutbuf,v299:u64,v300:u64,v301:u64,v302:u64,v311:u64)
  v313:bool = compare.lt(v302,v311)
  branch v313 b16(v297,v298,v299,v300,v301,v302,v311) b17(v297,v298,v299,v300,v301,v302)
block b16(v314:mutbuf,v315:mutbuf,v316:u64,v317:u64,v318:u64,v319:u64,v328:u64)
  v346:u64 = const() {"value":227}
  v347:usize = int.cast(v319) {"mode":"wrap"}
  v348:u8 = int.cast(v346) {"mode":"wrap"}
  _ = buffer.store(v314,v347,v348)
  v349:u64 = const() {"value":1}
  v350:u64 = int.add.wrap(v319,v349)
  jump b15(v314,v315,v316,v317,v318,v350,v328)
block b17(v330:mutbuf,v331:mutbuf,v332:u64,v333:u64,v334:u64,v335:u64)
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
  jump b1(v0,v1,v2,v3,v5,v6,v7,v8,v10,v12,v31)
block b1(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64)
  v49:bool = compare.lt(v46,v45)
  branch v49 b2(v37,v38,v39,v40,v42,v43,v44,v45,v46,v47,v48) b3(v37,v38,v39,v40,v42,v43,v44,v45,v46,v47,v48)
block b2(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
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
  branch v83 b4(v50,v51,v52,v53,v55,v56,v57,v58,v59,v60,v61) b5(v50,v51,v52,v53,v55,v56,v57,v58,v59,v60,v61,v78)
block b3(v62:readbuf,v63:mutbuf,v64:mutbuf,v65:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64)
  v156:bool = compare.ne(v71,v70)
  v157:u64 = const() {"value":3}
  v158:bool = compare.lt(v73,v157)
  v159:bool = bool.or(v156,v158)
  branch v159 b9(v62,v63,v64) b10(v62,v63,v64,v65,v67,v68,v69,v70,v72,v73)
block b4(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64)
  v110:u64 = const() {"value":1}
  v111:u64 = int.add.wrap(v95,v110)
  jump b8(v84,v85,v86,v87,v89,v90,v91,v92,v93,v94,v111)
block b5(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v112:u64 = const() {"value":3}
  v113:bool = compare.ne(v109,v112)
  branch v113 b6(v97,v98,v99) b8(v97,v98,v99,v100,v102,v103,v104,v105,v106,v107,v108)
block b6(v114:readbuf,v115:mutbuf,v116:mutbuf)
  v140:u64 = const() {"value":4294967295}
  ret(v140)
block b8(v141:readbuf,v142:mutbuf,v143:mutbuf,v144:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v154:u64 = const() {"value":24}
  v155:u64 = int.add.wrap(v150,v154)
  jump b1(v141,v142,v143,v144,v146,v147,v148,v149,v155,v151,v152)
block b9(v160:readbuf,v161:mutbuf,v162:mutbuf)
  v184:u64 = const() {"value":4294967295}
  ret(v184)
block b10(v172:readbuf,v173:mutbuf,v174:mutbuf,v175:u64,v177:u64,v178:u64,v179:u64,v180:u64,v182:u64,v183:u64)
  v185:u64 = const() {"value":18}
  v186:u64 = int.mul.wrap(v183,v185)
  v187:u64 = int.add.wrap(v178,v186)
  v188:u64 = const() {"value":4}
  v189:u64 = int.add.wrap(v187,v188)
  v190:u64 = const() {"value":24}
  v191:u64 = int.add.wrap(v175,v190)
  jump b11(v172,v173,v174,v177,v178,v179,v180,v191,v182,v183,v187,v189)
block b11(v192:readbuf,v193:mutbuf,v194:mutbuf,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64)
  v206:bool = compare.lt(v201,v200)
  branch v206 b12(v192,v193,v194,v197,v198,v199,v200,v201,v202,v203,v204,v205) b13(v192,v193,v194,v198,v203,v204,v205)
block b12(v207:readbuf,v208:mutbuf,v209:mutbuf,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64)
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
  branch v244 b14(v207,v208,v209,v212,v213,v214,v215,v216,v217,v218,v219,v220,v239) b37(v207,v208,v209,v212,v213,v214,v215,v216,v217,v218,v219,v220)
block b13(v221:readbuf,v222:mutbuf,v223:mutbuf,v227:u64,v232:u64,v233:u64,v234:u64)
  v806:u64 = const() {"value":0}
  v807:u64 = const() {"value":240228}
  v808:usize = int.cast(v806) {"mode":"wrap"}
  _ = buffer.store.u64.le(v222,v808,v807)
  v809:u64 = const() {"value":8}
  v810:u64 = const() {"value":32}
  v811:u64 = int.shl.checked(v232,v810)
  v812:u64 = bit.or(v227,v811)
  v813:usize = int.cast(v809) {"mode":"wrap"}
  _ = buffer.store.u64.le(v222,v813,v812)
  v814:u64 = int.sub.wrap(v234,v233)
  v815:u64 = call(v222,v233,v814) {"function":"f1"}
  ret(v234)
block b14(v245:readbuf,v246:mutbuf,v247:mutbuf,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64)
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
  branch v284 b16(v245,v246,v247) b17(v245,v246,v247,v250,v251,v252,v253,v254,v255,v256,v257,v258,v259,v278)
block b16(v285:readbuf,v286:mutbuf,v287:mutbuf)
  v317:u64 = const() {"value":4294967295}
  ret(v317)
block b17(v301:readbuf,v302:mutbuf,v303:mutbuf,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v312:u64,v313:u64,v314:u64,v315:u64,v316:u64)
  v318:u64 = const() {"value":64}
  v319:u64 = int.add.wrap(v318,v316)
  v320:usize = int.cast(v319) {"mode":"wrap"}
  v321:u64 = buffer.load.u64.le(v301,v320)
  v322:u64 = const() {"value":10448355523509058557}
  v323:bool = compare.ne(v321,v322)
  v324:u64 = const() {"value":17942345308411267071}
  v325:bool = compare.ne(v321,v324)
  v326:bool = bool.and(v323,v325)
  v327:u64 = const() {"value":15078060347766112268}
  v328:bool = compare.ne(v321,v327)
  v329:bool = bool.and(v326,v328)
  branch v329 b18(v301,v302,v303) b19(v301,v302,v303,v306,v307,v308,v309,v310,v311,v312,v313,v314,v315,v316)
block b18(v330:readbuf,v331:mutbuf,v332:mutbuf)
  v364:u64 = const() {"value":4294967295}
  ret(v364)
block b19(v347:readbuf,v348:mutbuf,v349:mutbuf,v352:u64,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64,v359:u64,v360:u64,v361:u64,v362:u64)
  v365:u64 = const() {"value":2}
  v366:u64 = int.mul.wrap(v362,v365)
  v367:usize = int.cast(v366) {"mode":"wrap"}
  v368:u64 = buffer.load.u64.le(v349,v367)
  v369:usize = int.cast(v356) {"mode":"wrap"}
  v370:u64 = buffer.load.u64.le(v347,v369)
  v371:u64 = const() {"value":4294967295}
  v372:u64 = bit.and(v370,v371)
  v373:u64 = int.add.wrap(v352,v372)
  jump b20(v347,v348,v349,v352,v353,v354,v355,v356,v357,v358,v359,v360,v361,v368,v373,v373)
block b20(v374:readbuf,v375:mutbuf,v376:mutbuf,v379:u64,v380:u64,v381:u64,v382:u64,v383:u64,v384:u64,v385:u64,v386:u64,v387:u64,v388:u64,v391:u64,v392:u64,v393:u64)
  v394:usize = buffer.len(v374)
  v395:u64 = int.cast(v394) {"mode":"wrap"}
  v396:bool = compare.lt(v392,v395)
  branch v396 b21(v374,v375,v376,v379,v380,v381,v382,v383,v384,v385,v386,v387,v388,v391,v392,v393) b22(v374,v375,v376,v379,v380,v381,v382,v383,v384,v385,v386,v387,v388,v391,v392,v393,v396)
block b21(v397:readbuf,v398:mutbuf,v399:mutbuf,v402:u64,v403:u64,v404:u64,v405:u64,v406:u64,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v414:u64,v415:u64,v416:u64)
  v439:usize = int.cast(v415) {"mode":"wrap"}
  v440:u8 = buffer.load(v397,v439)
  v441:u64 = int.cast(v440) {"mode":"wrap"}
  v442:u64 = const() {"value":0}
  v443:bool = compare.ne(v441,v442)
  jump b22(v397,v398,v399,v402,v403,v404,v405,v406,v407,v408,v409,v410,v411,v414,v415,v416,v443)
block b22(v418:readbuf,v419:mutbuf,v420:mutbuf,v423:u64,v424:u64,v425:u64,v426:u64,v427:u64,v428:u64,v429:u64,v430:u64,v431:u64,v432:u64,v435:u64,v436:u64,v437:u64,v438:bool)
  branch v438 b23(v418,v419,v420,v423,v424,v425,v426,v427,v428,v429,v430,v431,v432,v435,v436,v437) b24(v418,v419,v420,v423,v424,v425,v426,v427,v428,v429,v430,v431,v432,v435,v436,v437)
block b23(v444:readbuf,v445:mutbuf,v446:mutbuf,v449:u64,v450:u64,v451:u64,v452:u64,v453:u64,v454:u64,v455:u64,v456:u64,v457:u64,v458:u64,v461:u64,v462:u64,v463:u64)
  v484:u64 = int.sub.wrap(v462,v463)
  v485:u64 = const() {"value":255}
  v486:bool = compare.ge(v484,v485)
  branch v486 b25(v444,v445,v446) b26(v444,v445,v446,v449,v450,v451,v452,v453,v454,v455,v456,v457,v458,v461,v462,v463)
block b24(v464:readbuf,v465:mutbuf,v466:mutbuf,v469:u64,v470:u64,v471:u64,v472:u64,v473:u64,v474:u64,v475:u64,v476:u64,v477:u64,v478:u64,v481:u64,v482:u64,v483:u64)
  v530:bool = compare.eq(v482,v483)
  branch v530 b28(v464,v465,v466,v469,v470,v471,v472,v473,v474,v475,v476,v477,v478,v481,v482,v483,v530) b27(v464,v465,v466,v469,v470,v471,v472,v473,v474,v475,v476,v477,v478,v481,v482,v483)
block b25(v487:readbuf,v488:mutbuf,v489:mutbuf)
  v527:u64 = const() {"value":4294967295}
  ret(v527)
block b26(v507:readbuf,v508:mutbuf,v509:mutbuf,v512:u64,v513:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64,v519:u64,v520:u64,v521:u64,v524:u64,v525:u64,v526:u64)
  v528:u64 = const() {"value":1}
  v529:u64 = int.add.wrap(v525,v528)
  jump b20(v507,v508,v509,v512,v513,v514,v515,v516,v517,v518,v519,v520,v521,v524,v529,v526)
block b27(v531:readbuf,v532:mutbuf,v533:mutbuf,v536:u64,v537:u64,v538:u64,v539:u64,v540:u64,v541:u64,v542:u64,v543:u64,v544:u64,v545:u64,v548:u64,v549:u64,v550:u64)
  v573:usize = buffer.len(v531)
  v574:u64 = int.cast(v573) {"mode":"wrap"}
  v575:bool = compare.ge(v549,v574)
  jump b28(v531,v532,v533,v536,v537,v538,v539,v540,v541,v542,v543,v544,v545,v548,v549,v550,v575)
block b28(v552:readbuf,v553:mutbuf,v554:mutbuf,v557:u64,v558:u64,v559:u64,v560:u64,v561:u64,v562:u64,v563:u64,v564:u64,v565:u64,v566:u64,v569:u64,v570:u64,v571:u64,v572:bool)
  branch v572 b29(v552,v553,v554) b30(v552,v553,v554,v557,v558,v559,v560,v561,v562,v563,v564,v565,v566,v569,v570,v571)
block b29(v576:readbuf,v577:mutbuf,v578:mutbuf)
  v616:u64 = const() {"value":4294967295}
  ret(v616)
block b30(v596:readbuf,v597:mutbuf,v598:mutbuf,v601:u64,v602:u64,v603:u64,v604:u64,v605:u64,v606:u64,v607:u64,v608:u64,v609:u64,v610:u64,v613:u64,v614:u64,v615:u64)
  v617:u64 = int.sub.wrap(v614,v615)
  v618:u64 = const() {"value":8}
  v619:bool = compare.gt(v617,v618)
  branch v619 b31(v596,v597,v598,v601,v602,v603,v604,v605,v606,v607,v608,v609,v610,v613,v614,v615) b33(v596,v597,v598,v601,v602,v603,v604,v605,v606,v607,v608,v609,v610,v613,v614,v615,v606)
block b31(v620:readbuf,v621:mutbuf,v622:mutbuf,v625:u64,v626:u64,v627:u64,v628:u64,v629:u64,v630:u64,v631:u64,v632:u64,v633:u64,v634:u64,v637:u64,v638:u64,v639:u64)
  v662:u64 = const() {"value":4}
  v663:u64 = int.add.wrap(v630,v662)
  v664:u64 = int.sub.wrap(v633,v632)
  v665:u64 = call(v621,v663,v664) {"function":"f1"}
  v666:u64 = int.sub.wrap(v638,v639)
  v667:u64 = int.add.wrap(v633,v666)
  v668:u64 = const() {"value":1}
  v669:u64 = int.add.wrap(v667,v668)
  jump b33(v620,v621,v622,v625,v626,v627,v628,v629,v630,v631,v632,v669,v634,v637,v638,v639,v633)
block b33(v670:readbuf,v671:mutbuf,v672:mutbuf,v675:u64,v676:u64,v677:u64,v678:u64,v679:u64,v680:u64,v681:u64,v682:u64,v683:u64,v684:u64,v687:u64,v688:u64,v689:u64,v690:u64)
  v691:u64 = const() {"value":0}
  jump b34(v670,v671,v672,v675,v676,v677,v678,v679,v680,v681,v682,v683,v684,v687,v688,v689,v690,v691)
block b34(v692:readbuf,v693:mutbuf,v694:mutbuf,v697:u64,v698:u64,v699:u64,v700:u64,v701:u64,v702:u64,v703:u64,v704:u64,v705:u64,v706:u64,v709:u64,v710:u64,v711:u64,v712:u64,v713:u64)
  v714:u64 = int.sub.wrap(v710,v711)
  v715:bool = compare.lt(v713,v714)
  branch v715 b35(v692,v693,v694,v697,v698,v699,v700,v701,v702,v703,v704,v705,v706,v709,v710,v711,v712,v713) b36(v692,v693,v694,v697,v698,v699,v700,v701,v702,v703,v704,v705,v706,v709)
block b35(v716:readbuf,v717:mutbuf,v718:mutbuf,v721:u64,v722:u64,v723:u64,v724:u64,v725:u64,v726:u64,v727:u64,v728:u64,v729:u64,v730:u64,v733:u64,v734:u64,v735:u64,v736:u64,v737:u64)
  v760:u64 = int.add.wrap(v736,v737)
  v761:u64 = int.add.wrap(v735,v737)
  v762:usize = int.cast(v761) {"mode":"wrap"}
  v763:u8 = buffer.load(v716,v762)
  v764:u64 = int.cast(v763) {"mode":"wrap"}
  v765:usize = int.cast(v760) {"mode":"wrap"}
  v766:u8 = int.cast(v764) {"mode":"wrap"}
  _ = buffer.store(v717,v765,v766)
  v767:u64 = const() {"value":1}
  v768:u64 = int.add.wrap(v737,v767)
  jump b34(v716,v717,v718,v721,v722,v723,v724,v725,v726,v727,v728,v729,v730,v733,v734,v735,v736,v768)
block b36(v738:readbuf,v739:mutbuf,v740:mutbuf,v743:u64,v744:u64,v745:u64,v746:u64,v747:u64,v748:u64,v749:u64,v750:u64,v751:u64,v752:u64,v755:u64)
  v769:u64 = const() {"value":8}
  v770:u64 = int.add.wrap(v748,v769)
  v771:u64 = const() {"value":1}
  v772:u64 = const() {"value":32}
  v773:u64 = int.shl.checked(v771,v772)
  v774:u64 = bit.or(v755,v773)
  v775:u64 = const() {"value":48}
  v776:u64 = int.shl.checked(v772,v775)
  v777:u64 = bit.or(v774,v776)
  v778:usize = int.cast(v770) {"mode":"wrap"}
  _ = buffer.store.u64.le(v739,v778,v777)
  v779:u64 = const() {"value":16}
  v780:u64 = int.add.wrap(v748,v779)
  v781:u64 = const() {"value":2}
  v782:bool = compare.eq(v752,v781)
  v783:u64 = const() {"value":3}
  v784:u64 = select(v782,v783,v781)
  v785:usize = int.cast(v780) {"mode":"wrap"}
  v786:u8 = int.cast(v784) {"mode":"wrap"}
  _ = buffer.store(v739,v785,v786)
  v787:u64 = const() {"value":18}
  v788:u64 = int.add.wrap(v748,v787)
  jump b37(v738,v739,v740,v743,v744,v745,v746,v747,v788,v749,v750,v751)
block b37(v789:readbuf,v790:mutbuf,v791:mutbuf,v794:u64,v795:u64,v796:u64,v797:u64,v798:u64,v799:u64,v800:u64,v801:u64,v802:u64)
  v804:u64 = const() {"value":24}
  v805:u64 = int.add.wrap(v798,v804)
  jump b11(v789,v790,v791,v794,v795,v796,v797,v805,v799,v800,v801,v802)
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
