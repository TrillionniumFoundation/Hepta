hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":41}
  v6:bool = compare.lt(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:u64 = const() {"value":4294967295}
  v16:u32 = int.cast(v15) {"mode":"wrap"}
  ret(v16)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:u64)
  v17:u64 = const() {"value":24}
  v18:u64 = const() {"value":0}
  v19:usize = int.cast(v18) {"mode":"wrap"}
  v20:u64 = buffer.load.u64.le(v11,v19)
  v21:u64 = const() {"value":3921916611990611314}
  v22:bool = compare.eq(v20,v21)
  branch v22 b3(v11,v12,v13,v14,v17,v18) b4(v11,v12,v13,v14,v17,v18,v22)
block b3(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64)
  v37:u64 = const() {"value":8}
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u64 = buffer.load.u64.le(v23,v38)
  v40:u64 = const() {"value":3271139934532087092}
  v41:bool = compare.eq(v39,v40)
  jump b4(v23,v24,v25,v26,v27,v28,v41)
block b4(v30:readbuf,v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:bool)
  branch v36 b5(v30,v31,v32,v33,v34) b6(v30,v31,v32,v33,v35)
block b5(v42:readbuf,v43:mutbuf,v44:mutbuf,v45:u64,v46:u64)
  v54:u64 = const() {"value":16}
  v55:usize = int.cast(v54) {"mode":"wrap"}
  v56:u64 = buffer.load.u64.le(v42,v55)
  v57:u64 = const() {"value":734985536051306861}
  v58:bool = compare.eq(v56,v57)
  branch v58 b7(v42,v43,v44,v45,v46) b8(v42,v43,v44,v45,v46)
block b6(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:u64,v53:u64)
  v98:u64 = const() {"value":0}
  v99:usize = int.cast(v98) {"mode":"wrap"}
  v100:u64 = buffer.load.u64.le(v48,v99)
  v101:u64 = const() {"value":7165897026883249522}
  v102:bool = compare.ne(v100,v101)
  branch v102 b13(v48,v49,v50,v51,v53,v102) b12(v48,v49,v50,v51,v53)
block b7(v59:readbuf,v60:mutbuf,v61:mutbuf,v62:u64,v63:u64)
  v71:u64 = const() {"value":1}
  jump b22(v59,v60,v61,v62,v63,v71)
block b8(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64,v69:u64)
  v72:u64 = const() {"value":16}
  v73:usize = int.cast(v72) {"mode":"wrap"}
  v74:u64 = buffer.load.u64.le(v65,v73)
  v75:u64 = const() {"value":734137549554151273}
  v76:bool = compare.eq(v74,v75)
  branch v76 b9(v65,v66,v67,v68,v69) b10(v65,v66,v67)
block b9(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64)
  v89:u64 = const() {"value":2}
  jump b22(v77,v78,v79,v80,v81,v89)
block b10(v83:readbuf,v84:mutbuf,v85:mutbuf)
  v90:u64 = const() {"value":4294967295}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b12(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64,v108:u64)
  v117:u64 = const() {"value":8}
  v118:usize = int.cast(v117) {"mode":"wrap"}
  v119:u64 = buffer.load.u64.le(v103,v118)
  v120:u64 = const() {"value":8461816663211521640}
  v121:bool = compare.ne(v119,v120)
  jump b13(v103,v104,v105,v106,v108,v121)
block b13(v110:readbuf,v111:mutbuf,v112:mutbuf,v113:u64,v115:u64,v116:bool)
  branch v116 b14(v110,v111,v112) b15(v110,v111,v112,v113,v115)
block b14(v122:readbuf,v123:mutbuf,v124:mutbuf)
  v134:u64 = const() {"value":4294967295}
  v135:u32 = int.cast(v134) {"mode":"wrap"}
  ret(v135)
block b15(v128:readbuf,v129:mutbuf,v130:mutbuf,v131:u64,v133:u64)
  v136:u64 = const() {"value":16}
  v137:usize = int.cast(v136) {"mode":"wrap"}
  v138:u64 = buffer.load.u64.le(v128,v137)
  v139:u64 = const() {"value":7597416872071474552}
  v140:bool = compare.ne(v138,v139)
  branch v140 b17(v128,v129,v130,v131,v133,v140) b16(v128,v129,v130,v131,v133)
block b16(v141:readbuf,v142:mutbuf,v143:mutbuf,v144:u64,v146:u64)
  v155:u64 = const() {"value":24}
  v156:usize = int.cast(v155) {"mode":"wrap"}
  v157:u8 = buffer.load(v141,v156)
  v158:u64 = int.cast(v157) {"mode":"wrap"}
  v159:u64 = const() {"value":100}
  v160:bool = compare.ne(v158,v159)
  jump b17(v141,v142,v143,v144,v146,v160)
block b17(v148:readbuf,v149:mutbuf,v150:mutbuf,v151:u64,v153:u64,v154:bool)
  branch v154 b19(v148,v149,v150,v151,v153,v154) b18(v148,v149,v150,v151,v153)
block b18(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v166:u64)
  v175:u64 = const() {"value":25}
  v176:usize = int.cast(v175) {"mode":"wrap"}
  v177:u8 = buffer.load(v161,v176)
  v178:u64 = int.cast(v177) {"mode":"wrap"}
  v179:u64 = const() {"value":10}
  v180:bool = compare.ne(v178,v179)
  jump b19(v161,v162,v163,v164,v166,v180)
block b19(v168:readbuf,v169:mutbuf,v170:mutbuf,v171:u64,v173:u64,v174:bool)
  branch v174 b20(v168,v169,v170) b21(v168,v169,v170,v171,v173)
block b20(v181:readbuf,v182:mutbuf,v183:mutbuf)
  v193:u64 = const() {"value":4294967295}
  v194:u32 = int.cast(v193) {"mode":"wrap"}
  ret(v194)
block b21(v187:readbuf,v188:mutbuf,v189:mutbuf,v190:u64,v192:u64)
  v195:u64 = const() {"value":26}
  jump b22(v187,v188,v189,v190,v195,v192)
block b22(v196:readbuf,v197:mutbuf,v198:mutbuf,v199:u64,v200:u64,v201:u64)
  v202:u64 = const() {"value":17}
  v203:u64 = int.add.wrap(v200,v202)
  v204:bool = compare.lt(v199,v203)
  branch v204 b24(v196,v197,v198,v199,v200,v201,v204) b23(v196,v197,v198,v199,v200,v201)
block b23(v205:readbuf,v206:mutbuf,v207:mutbuf,v208:u64,v209:u64,v210:u64)
  v219:u64 = const() {"value":4096}
  v220:u64 = int.add.wrap(v209,v219)
  v221:bool = compare.gt(v208,v220)
  jump b24(v205,v206,v207,v208,v209,v210,v221)
block b24(v212:readbuf,v213:mutbuf,v214:mutbuf,v215:u64,v216:u64,v217:u64,v218:bool)
  branch v218 b26(v212,v213,v214,v215,v216,v217,v218) b25(v212,v213,v214,v215,v216,v217)
block b25(v222:readbuf,v223:mutbuf,v224:mutbuf,v225:u64,v226:u64,v227:u64)
  v236:usize = buffer.len(v223)
  v237:u64 = int.cast(v236) {"mode":"wrap"}
  v238:u64 = const() {"value":4096}
  v239:bool = compare.lt(v237,v238)
  jump b26(v222,v223,v224,v225,v226,v227,v239)
block b26(v229:readbuf,v230:mutbuf,v231:mutbuf,v232:u64,v233:u64,v234:u64,v235:bool)
  branch v235 b27(v229,v230,v231) b28(v229,v230,v231,v232,v233,v234)
block b27(v240:readbuf,v241:mutbuf,v242:mutbuf)
  v252:u64 = const() {"value":4294967295}
  v253:u32 = int.cast(v252) {"mode":"wrap"}
  ret(v253)
block b28(v246:readbuf,v247:mutbuf,v248:mutbuf,v249:u64,v250:u64,v251:u64)
  v254:usize = int.cast(v250) {"mode":"wrap"}
  v255:u64 = buffer.load.u64.le(v246,v254)
  v256:u64 = const() {"value":3544411269798906184}
  v257:bool = compare.ne(v255,v256)
  branch v257 b30(v246,v247,v248,v249,v250,v251,v257) b29(v246,v247,v248,v249,v250,v251)
block b29(v258:readbuf,v259:mutbuf,v260:mutbuf,v261:u64,v262:u64,v263:u64)
  v272:u64 = const() {"value":8}
  v273:u64 = int.add.wrap(v262,v272)
  v274:usize = int.cast(v273) {"mode":"wrap"}
  v275:u8 = buffer.load(v258,v274)
  v276:u64 = int.cast(v275) {"mode":"wrap"}
  v277:u64 = const() {"value":32}
  v278:bool = compare.ne(v276,v277)
  jump b30(v258,v259,v260,v261,v262,v263,v278)
block b30(v265:readbuf,v266:mutbuf,v267:mutbuf,v268:u64,v269:u64,v270:u64,v271:bool)
  branch v271 b32(v265,v266,v267,v268,v269,v270,v271) b31(v265,v266,v267,v268,v269,v270)
block b31(v279:readbuf,v280:mutbuf,v281:mutbuf,v282:u64,v283:u64,v284:u64)
  v293:u64 = const() {"value":10}
  v294:u64 = int.add.wrap(v283,v293)
  v295:usize = int.cast(v294) {"mode":"wrap"}
  v296:u8 = buffer.load(v279,v295)
  v297:u64 = int.cast(v296) {"mode":"wrap"}
  v298:u64 = const() {"value":32}
  v299:bool = compare.ne(v297,v298)
  jump b32(v279,v280,v281,v282,v283,v284,v299)
block b32(v286:readbuf,v287:mutbuf,v288:mutbuf,v289:u64,v290:u64,v291:u64,v292:bool)
  branch v292 b33(v286,v287,v288) b34(v286,v287,v288,v289,v290,v291)
block b33(v300:readbuf,v301:mutbuf,v302:mutbuf)
  v312:u64 = const() {"value":4294967295}
  v313:u32 = int.cast(v312) {"mode":"wrap"}
  ret(v313)
block b34(v306:readbuf,v307:mutbuf,v308:mutbuf,v309:u64,v310:u64,v311:u64)
  v314:u64 = const() {"value":9}
  v315:u64 = int.add.wrap(v310,v314)
  v316:usize = int.cast(v315) {"mode":"wrap"}
  v317:u8 = buffer.load(v306,v316)
  v318:u64 = int.cast(v317) {"mode":"wrap"}
  v319:u64 = const() {"value":49}
  v320:bool = compare.lt(v318,v319)
  v321:u64 = const() {"value":54}
  v322:bool = compare.gt(v318,v321)
  v323:bool = bool.or(v320,v322)
  branch v323 b35(v306,v307,v308) b36(v306,v307,v308,v309,v310,v311,v318)
block b35(v324:readbuf,v325:mutbuf,v326:mutbuf)
  v338:u64 = const() {"value":4294967295}
  v339:u32 = int.cast(v338) {"mode":"wrap"}
  ret(v339)
block b36(v331:readbuf,v332:mutbuf,v333:mutbuf,v334:u64,v335:u64,v336:u64,v337:u64)
  v340:u64 = const() {"value":48}
  v341:u64 = int.sub.wrap(v337,v340)
  v342:u64 = const() {"value":1}
  v343:u64 = int.add.wrap(v341,v342)
  v344:u64 = int.shl.checked(v342,v343)
  v345:u64 = const() {"value":2}
  v346:u64 = int.sub.wrap(v344,v345)
  v347:u64 = const() {"value":11}
  v348:u64 = int.add.wrap(v335,v347)
  jump b37(v331,v332,v333,v334,v335,v336,v346,v348)
block b37(v349:readbuf,v350:mutbuf,v351:mutbuf,v352:u64,v353:u64,v354:u64,v357:u64,v358:u64)
  v359:bool = compare.lt(v358,v352)
  branch v359 b38(v349,v350,v351,v352,v353,v354,v357,v358) b39(v349,v350,v351,v352,v353,v354,v357,v358,v359)
block b38(v360:readbuf,v361:mutbuf,v362:mutbuf,v363:u64,v364:u64,v365:u64,v368:u64,v369:u64)
  v382:usize = int.cast(v369) {"mode":"wrap"}
  v383:u8 = buffer.load(v360,v382)
  v384:u64 = int.cast(v383) {"mode":"wrap"}
  v385:u64 = const() {"value":10}
  v386:bool = compare.ne(v384,v385)
  jump b39(v360,v361,v362,v363,v364,v365,v368,v369,v386)
block b39(v371:readbuf,v372:mutbuf,v373:mutbuf,v374:u64,v375:u64,v376:u64,v379:u64,v380:u64,v381:bool)
  branch v381 b40(v371,v372,v373,v374,v375,v376,v379,v380) b41(v371,v372,v373,v374,v375,v376,v379,v380)
block b40(v387:readbuf,v388:mutbuf,v389:mutbuf,v390:u64,v391:u64,v392:u64,v395:u64,v396:u64)
  v407:usize = int.cast(v396) {"mode":"wrap"}
  v408:u8 = buffer.load(v387,v407)
  v409:u64 = int.cast(v408) {"mode":"wrap"}
  v410:u64 = const() {"value":65}
  v411:bool = compare.lt(v409,v410)
  v412:u64 = const() {"value":90}
  v413:bool = compare.gt(v409,v412)
  v414:bool = bool.or(v411,v413)
  v415:u64 = const() {"value":97}
  v416:bool = compare.lt(v409,v415)
  v417:u64 = const() {"value":122}
  v418:bool = compare.gt(v409,v417)
  v419:bool = bool.or(v416,v418)
  v420:bool = bool.and(v414,v419)
  branch v420 b42(v387,v388,v389,v390,v391,v392,v395,v396,v409) b46(v387,v388,v389,v390,v391,v392,v395,v396)
block b41(v397:readbuf,v398:mutbuf,v399:mutbuf,v400:u64,v401:u64,v402:u64,v405:u64,v406:u64)
  v492:u64 = const() {"value":11}
  v493:u64 = int.add.wrap(v401,v492)
  v494:bool = compare.eq(v406,v493)
  v495:u64 = const() {"value":74}
  v496:u64 = int.add.wrap(v401,v495)
  v497:bool = compare.gt(v406,v496)
  v498:bool = bool.or(v494,v497)
  v499:bool = compare.ge(v406,v400)
  v500:bool = bool.or(v498,v499)
  branch v500 b47(v397,v398,v399) b48(v397,v398,v399,v400,v401,v402,v405,v406)
block b42(v421:readbuf,v422:mutbuf,v423:mutbuf,v424:u64,v425:u64,v426:u64,v429:u64,v430:u64,v431:u64)
  v443:u64 = const() {"value":11}
  v444:u64 = int.add.wrap(v425,v443)
  v445:bool = compare.eq(v430,v444)
  v446:u64 = const() {"value":95}
  v447:bool = compare.ne(v431,v446)
  v448:u64 = const() {"value":48}
  v449:bool = compare.lt(v431,v448)
  v450:u64 = const() {"value":57}
  v451:bool = compare.gt(v431,v450)
  v452:bool = bool.or(v449,v451)
  v453:bool = bool.and(v447,v452)
  v454:bool = bool.or(v445,v453)
  branch v454 b44(v421,v422,v423) b46(v421,v422,v423,v424,v425,v426,v429,v430)
block b44(v455:readbuf,v456:mutbuf,v457:mutbuf)
  v477:u64 = const() {"value":4294967295}
  v478:u32 = int.cast(v477) {"mode":"wrap"}
  ret(v478)
block b46(v479:readbuf,v480:mutbuf,v481:mutbuf,v482:u64,v483:u64,v484:u64,v487:u64,v488:u64)
  v490:u64 = const() {"value":1}
  v491:u64 = int.add.wrap(v488,v490)
  jump b37(v479,v480,v481,v482,v483,v484,v487,v491)
block b47(v501:readbuf,v502:mutbuf,v503:mutbuf)
  v521:u64 = const() {"value":4294967295}
  v522:u32 = int.cast(v521) {"mode":"wrap"}
  ret(v522)
block b48(v511:readbuf,v512:mutbuf,v513:mutbuf,v514:u64,v515:u64,v516:u64,v519:u64,v520:u64)
  v523:u64 = int.sub.wrap(v520,v515)
  v524:u64 = const() {"value":11}
  v525:u64 = int.sub.wrap(v523,v524)
  v526:u64 = const() {"value":1}
  v527:u64 = int.add.wrap(v520,v526)
  v528:u64 = const() {"value":0}
  jump b49(v511,v512,v513,v514,v515,v516,v519,v527,v525,v528)
block b49(v529:readbuf,v530:mutbuf,v531:mutbuf,v532:u64,v533:u64,v534:u64,v537:u64,v538:u64,v539:u64,v540:u64)
  v541:u64 = const() {"value":4096}
  v542:bool = compare.lt(v540,v541)
  branch v542 b50(v529,v530,v531,v532,v533,v534,v537,v538,v539,v540) b51(v529,v530,v531,v532,v533,v534,v537,v538,v539)
block b50(v543:readbuf,v544:mutbuf,v545:mutbuf,v546:u64,v547:u64,v548:u64,v551:u64,v552:u64,v553:u64,v554:u64)
  v567:u64 = const() {"value":0}
  v568:usize = int.cast(v554) {"mode":"wrap"}
  _ = buffer.store.u64.le(v544,v568,v567)
  v569:u64 = const() {"value":8}
  v570:u64 = int.add.wrap(v554,v569)
  jump b49(v543,v544,v545,v546,v547,v548,v551,v552,v553,v570)
block b51(v555:readbuf,v556:mutbuf,v557:mutbuf,v558:u64,v559:u64,v560:u64,v563:u64,v564:u64,v565:u64)
  v571:u64 = const() {"value":0}
  v572:u64 = const() {"value":64}
  v573:bool = compare.ne(v560,v571)
  v574:u64 = const() {"value":320}
  v575:u64 = select(v573,v574,v572)
  jump b52(v555,v556,v557,v558,v559,v560,v563,v564,v565,v571,v575,v571)
block b52(v576:readbuf,v577:mutbuf,v578:mutbuf,v579:u64,v580:u64,v581:u64,v584:u64,v585:u64,v586:u64,v588:u64,v589:u64,v590:u64)
  v591:u64 = const() {"value":4}
  v592:u64 = int.add.wrap(v585,v591)
  v593:bool = compare.le(v592,v579)
  branch v593 b53(v576,v577,v578,v579,v580,v581,v584,v585,v586,v588,v589,v590) b54(v576,v577,v578)
block b53(v594:readbuf,v595:mutbuf,v596:mutbuf,v597:u64,v598:u64,v599:u64,v602:u64,v603:u64,v604:u64,v606:u64,v607:u64,v608:u64)
  v624:usize = int.cast(v603) {"mode":"wrap"}
  v625:u8 = buffer.load(v594,v624)
  v626:u64 = int.cast(v625) {"mode":"wrap"}
  v627:u64 = const() {"value":1}
  v628:u64 = int.add.wrap(v603,v627)
  v629:usize = int.cast(v628) {"mode":"wrap"}
  v630:u8 = buffer.load(v594,v629)
  v631:u64 = int.cast(v630) {"mode":"wrap"}
  v632:u64 = const() {"value":8}
  v633:u64 = int.shl.checked(v631,v632)
  v634:u64 = bit.or(v626,v633)
  v635:u64 = const() {"value":2}
  v636:u64 = int.add.wrap(v603,v635)
  v637:usize = int.cast(v636) {"mode":"wrap"}
  v638:u8 = buffer.load(v594,v637)
  v639:u64 = int.cast(v638) {"mode":"wrap"}
  v640:u64 = const() {"value":16}
  v641:u64 = int.shl.checked(v639,v640)
  v642:u64 = bit.or(v634,v641)
  v643:u64 = const() {"value":7628146}
  v644:bool = compare.eq(v642,v643)
  branch v644 b55(v594,v595,v596,v597,v598,v599,v602,v603,v604,v607) b56(v594,v595,v596,v597,v598,v599,v602,v603,v604,v606,v607,v608,v642)
block b54(v609:readbuf,v610:mutbuf,v611:mutbuf)
  v2414:u64 = const() {"value":4294967295}
  v2415:u32 = int.cast(v2414) {"mode":"wrap"}
  ret(v2415)
block b55(v645:readbuf,v646:mutbuf,v647:mutbuf,v648:u64,v649:u64,v650:u64,v653:u64,v654:u64,v655:u64,v658:u64)
  v677:u64 = const() {"value":3}
  v678:u64 = int.add.wrap(v654,v677)
  v679:usize = int.cast(v678) {"mode":"wrap"}
  v680:u8 = buffer.load(v645,v679)
  v681:u64 = int.cast(v680) {"mode":"wrap"}
  v682:u64 = const() {"value":10}
  v683:bool = compare.ne(v681,v682)
  branch v683 b58(v645,v646,v647,v649,v650,v653,v655,v658,v683) b57(v645,v646,v647,v648,v649,v650,v653,v654,v655,v658)
block b56(v661:readbuf,v662:mutbuf,v663:mutbuf,v664:u64,v665:u64,v666:u64,v669:u64,v670:u64,v671:u64,v673:u64,v674:u64,v675:u64,v676:u64)
  v880:u64 = const() {"value":128}
  v881:bool = compare.ge(v675,v880)
  branch v881 b68(v661,v662,v663,v664,v665,v666,v669,v670,v671,v673,v674,v675,v676,v881) b67(v661,v662,v663,v664,v665,v666,v669,v670,v671,v673,v674,v675,v676)
block b57(v684:readbuf,v685:mutbuf,v686:mutbuf,v687:u64,v688:u64,v689:u64,v692:u64,v693:u64,v694:u64,v697:u64)
  v718:u64 = const() {"value":4}
  v719:u64 = int.add.wrap(v693,v718)
  v720:bool = compare.ne(v719,v687)
  jump b58(v684,v685,v686,v688,v689,v692,v694,v697,v720)
block b58(v701:readbuf,v702:mutbuf,v703:mutbuf,v705:u64,v706:u64,v709:u64,v711:u64,v714:u64,v717:bool)
  branch v717 b60(v701,v702,v703,v705,v706,v711,v714,v717) b59(v701,v702,v703,v705,v706,v709,v711,v714)
block b59(v721:readbuf,v722:mutbuf,v723:mutbuf,v725:u64,v726:u64,v729:u64,v731:u64,v734:u64)
  v755:u64 = const() {"value":1}
  v756:u64 = bit.and(v729,v755)
  v757:u64 = const() {"value":0}
  v758:bool = compare.eq(v756,v757)
  jump b60(v721,v722,v723,v725,v726,v731,v734,v758)
block b60(v738:readbuf,v739:mutbuf,v740:mutbuf,v742:u64,v743:u64,v748:u64,v751:u64,v754:bool)
  branch v754 b61(v738,v739,v740) b62(v738,v739,v740,v742,v743,v748,v751)
block b61(v759:readbuf,v760:mutbuf,v761:mutbuf)
  v791:u64 = const() {"value":4294967295}
  v792:u32 = int.cast(v791) {"mode":"wrap"}
  ret(v792)
block b62(v775:readbuf,v776:mutbuf,v777:mutbuf,v779:u64,v780:u64,v785:u64,v788:u64)
  v793:u64 = const() {"value":705233888}
  v794:usize = int.cast(v788) {"mode":"wrap"}
  _ = buffer.store.u64.le(v776,v794,v793)
  v795:u64 = const() {"value":4}
  v796:u64 = int.add.wrap(v788,v795)
  v797:u64 = const() {"value":3596551104}
  v798:usize = int.cast(v796) {"mode":"wrap"}
  _ = buffer.store.u64.le(v776,v798,v797)
  v799:u64 = const() {"value":1}
  v800:bool = compare.eq(v780,v799)
  branch v800 b63(v775,v776,v777,v779,v785,v788) b64(v775,v776,v777,v779,v780,v785,v788)
block b63(v801:readbuf,v802:mutbuf,v803:mutbuf,v805:u64,v811:u64,v814:u64)
  v833:u64 = const() {"value":8}
  v834:u64 = int.add.wrap(v814,v833)
  v835:u64 = const() {"value":1}
  v836:u64 = const() {"value":13}
  v837:u32 = call(v802,v801,v805,v811,v834,v835,v836) {"function":"f4"}
  ret(v837)
block b64(v817:readbuf,v818:mutbuf,v819:mutbuf,v821:u64,v822:u64,v827:u64,v830:u64)
  v838:u64 = const() {"value":2}
  v839:bool = compare.eq(v822,v838)
  branch v839 b65(v817,v818,v819,v821,v827,v830) b66(v817,v818,v819,v821,v827,v830)
block b65(v840:readbuf,v841:mutbuf,v842:mutbuf,v844:u64,v850:u64,v853:u64)
  v872:u64 = const() {"value":8}
  v873:u64 = int.add.wrap(v853,v872)
  v874:u64 = const() {"value":2}
  v875:u64 = const() {"value":16}
  v876:u32 = call(v841,v840,v844,v850,v873,v874,v875) {"function":"f4"}
  ret(v876)
block b66(v856:readbuf,v857:mutbuf,v858:mutbuf,v860:u64,v866:u64,v869:u64)
  v877:u64 = const() {"value":8}
  v878:u64 = int.add.wrap(v869,v877)
  v879:u32 = call(v856,v857,v860,v866,v878) {"function":"f5"}
  ret(v879)
block b67(v882:readbuf,v883:mutbuf,v884:mutbuf,v885:u64,v886:u64,v887:u64,v890:u64,v891:u64,v892:u64,v894:u64,v895:u64,v896:u64,v897:u64)
  v916:u64 = const() {"value":7}
  v917:u64 = int.add.wrap(v891,v916)
  v918:bool = compare.gt(v917,v885)
  jump b68(v882,v883,v884,v885,v886,v887,v890,v891,v892,v894,v895,v896,v897,v918)
block b68(v899:readbuf,v900:mutbuf,v901:mutbuf,v902:u64,v903:u64,v904:u64,v907:u64,v908:u64,v909:u64,v911:u64,v912:u64,v913:u64,v914:u64,v915:bool)
  branch v915 b70(v899,v900,v901,v902,v903,v904,v907,v908,v909,v911,v912,v913,v914,v915) b69(v899,v900,v901,v902,v903,v904,v907,v908,v909,v911,v912,v913,v914)
block b69(v919:readbuf,v920:mutbuf,v921:mutbuf,v922:u64,v923:u64,v924:u64,v927:u64,v928:u64,v929:u64,v931:u64,v932:u64,v933:u64,v934:u64)
  v953:u64 = const() {"value":3}
  v954:u64 = int.add.wrap(v928,v953)
  v955:usize = int.cast(v954) {"mode":"wrap"}
  v956:u8 = buffer.load(v919,v955)
  v957:u64 = int.cast(v956) {"mode":"wrap"}
  v958:u64 = const() {"value":32}
  v959:bool = compare.ne(v957,v958)
  jump b70(v919,v920,v921,v922,v923,v924,v927,v928,v929,v931,v932,v933,v934,v959)
block b70(v936:readbuf,v937:mutbuf,v938:mutbuf,v939:u64,v940:u64,v941:u64,v944:u64,v945:u64,v946:u64,v948:u64,v949:u64,v950:u64,v951:u64,v952:bool)
  branch v952 b72(v936,v937,v938,v939,v940,v941,v944,v945,v946,v948,v949,v950,v951,v952) b71(v936,v937,v938,v939,v940,v941,v944,v945,v946,v948,v949,v950,v951)
block b71(v960:readbuf,v961:mutbuf,v962:mutbuf,v963:u64,v964:u64,v965:u64,v968:u64,v969:u64,v970:u64,v972:u64,v973:u64,v974:u64,v975:u64)
  v994:u64 = const() {"value":4}
  v995:u64 = int.add.wrap(v969,v994)
  v996:usize = int.cast(v995) {"mode":"wrap"}
  v997:u8 = buffer.load(v960,v996)
  v998:u64 = int.cast(v997) {"mode":"wrap"}
  v999:u64 = const() {"value":114}
  v1000:bool = compare.ne(v998,v999)
  jump b72(v960,v961,v962,v963,v964,v965,v968,v969,v970,v972,v973,v974,v975,v1000)
block b72(v977:readbuf,v978:mutbuf,v979:mutbuf,v980:u64,v981:u64,v982:u64,v985:u64,v986:u64,v987:u64,v989:u64,v990:u64,v991:u64,v992:u64,v993:bool)
  branch v993 b73(v977,v978,v979) b74(v977,v978,v979,v980,v981,v982,v985,v986,v987,v989,v990,v991,v992)
block b73(v1001:readbuf,v1002:mutbuf,v1003:mutbuf)
  v1033:u64 = const() {"value":4294967295}
  v1034:u32 = int.cast(v1033) {"mode":"wrap"}
  ret(v1034)
block b74(v1017:readbuf,v1018:mutbuf,v1019:mutbuf,v1020:u64,v1021:u64,v1022:u64,v1025:u64,v1026:u64,v1027:u64,v1029:u64,v1030:u64,v1031:u64,v1032:u64)
  v1035:u64 = const() {"value":1}
  v1036:u64 = int.add.wrap(v1031,v1035)
  v1037:u64 = const() {"value":5}
  v1038:u64 = int.add.wrap(v1026,v1037)
  v1039:usize = int.cast(v1038) {"mode":"wrap"}
  v1040:u8 = buffer.load(v1017,v1039)
  v1041:u64 = int.cast(v1040) {"mode":"wrap"}
  v1042:u64 = const() {"value":48}
  v1043:bool = compare.lt(v1041,v1042)
  v1044:u64 = const() {"value":56}
  v1045:bool = compare.gt(v1041,v1044)
  v1046:bool = bool.or(v1043,v1045)
  branch v1046 b75(v1017,v1018,v1019) b76(v1017,v1018,v1019,v1020,v1021,v1022,v1025,v1026,v1027,v1029,v1030,v1036,v1032,v1041)
block b75(v1047:readbuf,v1048:mutbuf,v1049:mutbuf)
  v1081:u64 = const() {"value":4294967295}
  v1082:u32 = int.cast(v1081) {"mode":"wrap"}
  ret(v1082)
block b76(v1064:readbuf,v1065:mutbuf,v1066:mutbuf,v1067:u64,v1068:u64,v1069:u64,v1072:u64,v1073:u64,v1074:u64,v1076:u64,v1077:u64,v1078:u64,v1079:u64,v1080:u64)
  v1083:u64 = const() {"value":48}
  v1084:u64 = int.sub.wrap(v1080,v1083)
  v1085:u64 = call(v1084) {"function":"f1"}
  v1086:u64 = const() {"value":1}
  v1087:u64 = int.shl.checked(v1086,v1084)
  v1088:u64 = const() {"value":7761773}
  v1089:bool = compare.ne(v1079,v1088)
  v1090:u64 = const() {"value":7629164}
  v1091:bool = compare.ne(v1079,v1090)
  v1092:bool = bool.and(v1089,v1091)
  v1093:u64 = bit.and(v1072,v1087)
  v1094:u64 = const() {"value":0}
  v1095:bool = compare.eq(v1093,v1094)
  v1096:bool = bool.and(v1092,v1095)
  branch v1096 b77(v1064,v1065,v1066) b78(v1064,v1065,v1066,v1067,v1068,v1069,v1072,v1073,v1074,v1076,v1077,v1078,v1079,v1085,v1087)
block b77(v1097:readbuf,v1098:mutbuf,v1099:mutbuf)
  v1135:u64 = const() {"value":4294967295}
  v1136:u32 = int.cast(v1135) {"mode":"wrap"}
  ret(v1136)
block b78(v1116:readbuf,v1117:mutbuf,v1118:mutbuf,v1119:u64,v1120:u64,v1121:u64,v1124:u64,v1125:u64,v1126:u64,v1128:u64,v1129:u64,v1130:u64,v1131:u64,v1133:u64,v1134:u64)
  v1137:u64 = const() {"value":7761513}
  v1138:bool = compare.eq(v1131,v1137)
  branch v1138 b79(v1116,v1117,v1118,v1119,v1120,v1121,v1124,v1125,v1126,v1128,v1129,v1130,v1133,v1134) b80(v1116,v1117,v1118,v1119,v1120,v1121,v1124,v1125,v1126,v1128,v1129,v1130,v1131,v1133,v1134)
block b79(v1139:readbuf,v1140:mutbuf,v1141:mutbuf,v1142:u64,v1143:u64,v1144:u64,v1147:u64,v1148:u64,v1149:u64,v1151:u64,v1152:u64,v1153:u64,v1156:u64,v1157:u64)
  v1177:u64 = const() {"value":6}
  v1178:u64 = int.add.wrap(v1148,v1177)
  v1179:usize = int.cast(v1178) {"mode":"wrap"}
  v1180:u8 = buffer.load(v1139,v1179)
  v1181:u64 = int.cast(v1180) {"mode":"wrap"}
  v1182:u64 = const() {"value":10}
  v1183:bool = compare.ne(v1181,v1182)
  branch v1183 b81(v1139,v1140,v1141) b82(v1139,v1140,v1141,v1142,v1143,v1144,v1147,v1148,v1149,v1151,v1152,v1153,v1156,v1157)
block b80(v1158:readbuf,v1159:mutbuf,v1160:mutbuf,v1161:u64,v1162:u64,v1163:u64,v1166:u64,v1167:u64,v1168:u64,v1170:u64,v1171:u64,v1172:u64,v1173:u64,v1175:u64,v1176:u64)
  v1234:u64 = const() {"value":7629164}
  v1235:bool = compare.eq(v1173,v1234)
  branch v1235 b83(v1158,v1159,v1160,v1161,v1162,v1163,v1166,v1167,v1168,v1170,v1171,v1172,v1175,v1176) b84(v1158,v1159,v1160,v1161,v1162,v1163,v1166,v1167,v1168,v1170,v1171,v1172,v1173,v1175,v1176)
block b81(v1184:readbuf,v1185:mutbuf,v1186:mutbuf)
  v1222:u64 = const() {"value":4294967295}
  v1223:u32 = int.cast(v1222) {"mode":"wrap"}
  ret(v1223)
block b82(v1203:readbuf,v1204:mutbuf,v1205:mutbuf,v1206:u64,v1207:u64,v1208:u64,v1211:u64,v1212:u64,v1213:u64,v1215:u64,v1216:u64,v1217:u64,v1220:u64,v1221:u64)
  v1224:u64 = const() {"value":706741216}
  v1225:u64 = const() {"value":16}
  v1226:u64 = int.shl.checked(v1220,v1225)
  v1227:u64 = bit.or(v1224,v1226)
  v1228:u64 = bit.or(v1227,v1220)
  v1229:usize = int.cast(v1216) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1204,v1229,v1228)
  v1230:u64 = const() {"value":4}
  v1231:u64 = int.add.wrap(v1216,v1230)
  v1232:u64 = const() {"value":7}
  v1233:u64 = int.add.wrap(v1212,v1232)
  jump b130(v1203,v1204,v1205,v1206,v1207,v1208,v1211,v1233,v1213,v1215,v1231,v1217,v1221)
block b83(v1236:readbuf,v1237:mutbuf,v1238:mutbuf,v1239:u64,v1240:u64,v1241:u64,v1244:u64,v1245:u64,v1246:u64,v1248:u64,v1249:u64,v1250:u64,v1253:u64,v1254:u64)
  v1274:u64 = const() {"value":16}
  v1275:u64 = int.add.wrap(v1245,v1274)
  v1276:bool = compare.gt(v1275,v1239)
  branch v1276 b86(v1236,v1237,v1238,v1239,v1240,v1241,v1244,v1245,v1246,v1248,v1249,v1250,v1253,v1254,v1276) b85(v1236,v1237,v1238,v1239,v1240,v1241,v1244,v1245,v1246,v1248,v1249,v1250,v1253,v1254)
block b84(v1255:readbuf,v1256:mutbuf,v1257:mutbuf,v1258:u64,v1259:u64,v1260:u64,v1263:u64,v1264:u64,v1265:u64,v1267:u64,v1268:u64,v1269:u64,v1270:u64,v1272:u64,v1273:u64)
  v1618:u64 = const() {"value":10}
  v1619:u64 = int.add.wrap(v1264,v1618)
  v1620:bool = compare.gt(v1619,v1258)
  branch v1620 b100(v1255,v1256,v1257,v1258,v1259,v1260,v1263,v1264,v1265,v1267,v1268,v1269,v1270,v1272,v1273,v1620) b99(v1255,v1256,v1257,v1258,v1259,v1260,v1263,v1264,v1265,v1267,v1268,v1269,v1270,v1272,v1273)
block b85(v1277:readbuf,v1278:mutbuf,v1279:mutbuf,v1280:u64,v1281:u64,v1282:u64,v1285:u64,v1286:u64,v1287:u64,v1289:u64,v1290:u64,v1291:u64,v1294:u64,v1295:u64)
  v1317:u64 = const() {"value":6}
  v1318:u64 = int.add.wrap(v1286,v1317)
  v1319:usize = int.cast(v1318) {"mode":"wrap"}
  v1320:u8 = buffer.load(v1277,v1319)
  v1321:u64 = int.cast(v1320) {"mode":"wrap"}
  v1322:u64 = const() {"value":32}
  v1323:bool = compare.ne(v1321,v1322)
  jump b86(v1277,v1278,v1279,v1280,v1281,v1282,v1285,v1286,v1287,v1289,v1290,v1291,v1294,v1295,v1323)
block b86(v1297:readbuf,v1298:mutbuf,v1299:mutbuf,v1300:u64,v1301:u64,v1302:u64,v1305:u64,v1306:u64,v1307:u64,v1309:u64,v1310:u64,v1311:u64,v1314:u64,v1315:u64,v1316:bool)
  branch v1316 b88(v1297,v1298,v1299,v1300,v1301,v1302,v1305,v1306,v1307,v1309,v1310,v1311,v1314,v1315,v1316) b87(v1297,v1298,v1299,v1300,v1301,v1302,v1305,v1306,v1307,v1309,v1310,v1311,v1314,v1315)
block b87(v1324:readbuf,v1325:mutbuf,v1326:mutbuf,v1327:u64,v1328:u64,v1329:u64,v1332:u64,v1333:u64,v1334:u64,v1336:u64,v1337:u64,v1338:u64,v1341:u64,v1342:u64)
  v1364:u64 = const() {"value":15}
  v1365:u64 = int.add.wrap(v1333,v1364)
  v1366:usize = int.cast(v1365) {"mode":"wrap"}
  v1367:u8 = buffer.load(v1324,v1366)
  v1368:u64 = int.cast(v1367) {"mode":"wrap"}
  v1369:u64 = const() {"value":10}
  v1370:bool = compare.ne(v1368,v1369)
  jump b88(v1324,v1325,v1326,v1327,v1328,v1329,v1332,v1333,v1334,v1336,v1337,v1338,v1341,v1342,v1370)
block b88(v1344:readbuf,v1345:mutbuf,v1346:mutbuf,v1347:u64,v1348:u64,v1349:u64,v1352:u64,v1353:u64,v1354:u64,v1356:u64,v1357:u64,v1358:u64,v1361:u64,v1362:u64,v1363:bool)
  branch v1363 b89(v1344,v1345,v1346) b90(v1344,v1345,v1346,v1347,v1348,v1349,v1352,v1353,v1354,v1356,v1357,v1358,v1361,v1362)
block b89(v1371:readbuf,v1372:mutbuf,v1373:mutbuf)
  v1409:u64 = const() {"value":4294967295}
  v1410:u32 = int.cast(v1409) {"mode":"wrap"}
  ret(v1410)
block b90(v1390:readbuf,v1391:mutbuf,v1392:mutbuf,v1393:u64,v1394:u64,v1395:u64,v1398:u64,v1399:u64,v1400:u64,v1402:u64,v1403:u64,v1404:u64,v1407:u64,v1408:u64)
  v1411:u64 = const() {"value":0}
  v1412:u64 = const() {"value":7}
  v1413:u64 = int.add.wrap(v1399,v1412)
  jump b91(v1390,v1391,v1392,v1393,v1394,v1395,v1398,v1399,v1400,v1402,v1403,v1404,v1407,v1408,v1411,v1413)
block b91(v1414:readbuf,v1415:mutbuf,v1416:mutbuf,v1417:u64,v1418:u64,v1419:u64,v1422:u64,v1423:u64,v1424:u64,v1426:u64,v1427:u64,v1428:u64,v1431:u64,v1432:u64,v1433:u64,v1434:u64)
  v1435:u64 = const() {"value":15}
  v1436:u64 = int.add.wrap(v1423,v1435)
  v1437:bool = compare.lt(v1434,v1436)
  branch v1437 b92(v1414,v1415,v1416,v1417,v1418,v1419,v1422,v1423,v1424,v1426,v1427,v1428,v1431,v1432,v1433,v1434) b93(v1414,v1415,v1416,v1417,v1418,v1419,v1422,v1423,v1424,v1426,v1427,v1428,v1431,v1432,v1433)
block b92(v1438:readbuf,v1439:mutbuf,v1440:mutbuf,v1441:u64,v1442:u64,v1443:u64,v1446:u64,v1447:u64,v1448:u64,v1450:u64,v1451:u64,v1452:u64,v1455:u64,v1456:u64,v1457:u64,v1458:u64)
  v1480:usize = int.cast(v1458) {"mode":"wrap"}
  v1481:u8 = buffer.load(v1438,v1480)
  v1482:u64 = int.cast(v1481) {"mode":"wrap"}
  v1483:u64 = const() {"value":48}
  v1484:bool = compare.ge(v1482,v1483)
  v1485:u64 = const() {"value":57}
  v1486:bool = compare.le(v1482,v1485)
  v1487:bool = bool.and(v1484,v1486)
  branch v1487 b94(v1438,v1439,v1440,v1441,v1442,v1443,v1446,v1447,v1448,v1450,v1451,v1452,v1455,v1456,v1457,v1458,v1482) b95(v1438,v1439,v1440,v1441,v1442,v1443,v1446,v1447,v1448,v1450,v1451,v1452,v1455,v1456,v1457,v1458,v1482)
block b93(v1459:readbuf,v1460:mutbuf,v1461:mutbuf,v1462:u64,v1463:u64,v1464:u64,v1467:u64,v1468:u64,v1469:u64,v1471:u64,v1472:u64,v1473:u64,v1476:u64,v1477:u64,v1478:u64)
  v1615:u64 = call(v1460,v1472,v1476,v1478) {"function":"f2"}
  v1616:u64 = const() {"value":16}
  v1617:u64 = int.add.wrap(v1468,v1616)
  jump b130(v1459,v1460,v1461,v1462,v1463,v1464,v1467,v1617,v1469,v1471,v1615,v1473,v1477)
block b94(v1488:readbuf,v1489:mutbuf,v1490:mutbuf,v1491:u64,v1492:u64,v1493:u64,v1496:u64,v1497:u64,v1498:u64,v1500:u64,v1501:u64,v1502:u64,v1505:u64,v1506:u64,v1507:u64,v1508:u64,v1509:u64)
  v1532:u64 = const() {"value":48}
  v1533:u64 = int.sub.wrap(v1509,v1532)
  jump b98(v1488,v1489,v1490,v1491,v1492,v1493,v1496,v1497,v1498,v1500,v1501,v1502,v1505,v1506,v1507,v1508,v1533)
block b95(v1510:readbuf,v1511:mutbuf,v1512:mutbuf,v1513:u64,v1514:u64,v1515:u64,v1518:u64,v1519:u64,v1520:u64,v1522:u64,v1523:u64,v1524:u64,v1527:u64,v1528:u64,v1529:u64,v1530:u64,v1531:u64)
  v1534:u64 = const() {"value":97}
  v1535:bool = compare.ge(v1531,v1534)
  v1536:u64 = const() {"value":102}
  v1537:bool = compare.le(v1531,v1536)
  v1538:bool = bool.and(v1535,v1537)
  branch v1538 b96(v1510,v1511,v1512,v1513,v1514,v1515,v1518,v1519,v1520,v1522,v1523,v1524,v1527,v1528,v1529,v1530,v1531) b97(v1510,v1511,v1512)
block b96(v1539:readbuf,v1540:mutbuf,v1541:mutbuf,v1542:u64,v1543:u64,v1544:u64,v1547:u64,v1548:u64,v1549:u64,v1551:u64,v1552:u64,v1553:u64,v1556:u64,v1557:u64,v1558:u64,v1559:u64,v1560:u64)
  v1583:u64 = const() {"value":87}
  v1584:u64 = int.sub.wrap(v1560,v1583)
  jump b98(v1539,v1540,v1541,v1542,v1543,v1544,v1547,v1548,v1549,v1551,v1552,v1553,v1556,v1557,v1558,v1559,v1584)
block b97(v1561:readbuf,v1562:mutbuf,v1563:mutbuf)
  v1585:u64 = const() {"value":4294967295}
  v1586:u32 = int.cast(v1585) {"mode":"wrap"}
  ret(v1586)
block b98(v1587:readbuf,v1588:mutbuf,v1589:mutbuf,v1590:u64,v1591:u64,v1592:u64,v1595:u64,v1596:u64,v1597:u64,v1599:u64,v1600:u64,v1601:u64,v1604:u64,v1605:u64,v1606:u64,v1607:u64,v1609:u64)
  v1610:u64 = const() {"value":4}
  v1611:u64 = int.shl.checked(v1606,v1610)
  v1612:u64 = bit.or(v1611,v1609)
  v1613:u64 = const() {"value":1}
  v1614:u64 = int.add.wrap(v1607,v1613)
  jump b91(v1587,v1588,v1589,v1590,v1591,v1592,v1595,v1596,v1597,v1599,v1600,v1601,v1604,v1605,v1612,v1614)
block b99(v1621:readbuf,v1622:mutbuf,v1623:mutbuf,v1624:u64,v1625:u64,v1626:u64,v1629:u64,v1630:u64,v1631:u64,v1633:u64,v1634:u64,v1635:u64,v1636:u64,v1638:u64,v1639:u64)
  v1661:u64 = const() {"value":6}
  v1662:u64 = int.add.wrap(v1630,v1661)
  v1663:usize = int.cast(v1662) {"mode":"wrap"}
  v1664:u8 = buffer.load(v1621,v1663)
  v1665:u64 = int.cast(v1664) {"mode":"wrap"}
  v1666:u64 = const() {"value":32}
  v1667:bool = compare.ne(v1665,v1666)
  jump b100(v1621,v1622,v1623,v1624,v1625,v1626,v1629,v1630,v1631,v1633,v1634,v1635,v1636,v1638,v1639,v1667)
block b100(v1641:readbuf,v1642:mutbuf,v1643:mutbuf,v1644:u64,v1645:u64,v1646:u64,v1649:u64,v1650:u64,v1651:u64,v1653:u64,v1654:u64,v1655:u64,v1656:u64,v1658:u64,v1659:u64,v1660:bool)
  branch v1660 b102(v1641,v1642,v1643,v1644,v1645,v1646,v1649,v1650,v1651,v1653,v1654,v1655,v1656,v1658,v1659,v1660) b101(v1641,v1642,v1643,v1644,v1645,v1646,v1649,v1650,v1651,v1653,v1654,v1655,v1656,v1658,v1659)
block b101(v1668:readbuf,v1669:mutbuf,v1670:mutbuf,v1671:u64,v1672:u64,v1673:u64,v1676:u64,v1677:u64,v1678:u64,v1680:u64,v1681:u64,v1682:u64,v1683:u64,v1685:u64,v1686:u64)
  v1708:u64 = const() {"value":7}
  v1709:u64 = int.add.wrap(v1677,v1708)
  v1710:usize = int.cast(v1709) {"mode":"wrap"}
  v1711:u8 = buffer.load(v1668,v1710)
  v1712:u64 = int.cast(v1711) {"mode":"wrap"}
  v1713:u64 = const() {"value":114}
  v1714:bool = compare.ne(v1712,v1713)
  jump b102(v1668,v1669,v1670,v1671,v1672,v1673,v1676,v1677,v1678,v1680,v1681,v1682,v1683,v1685,v1686,v1714)
block b102(v1688:readbuf,v1689:mutbuf,v1690:mutbuf,v1691:u64,v1692:u64,v1693:u64,v1696:u64,v1697:u64,v1698:u64,v1700:u64,v1701:u64,v1702:u64,v1703:u64,v1705:u64,v1706:u64,v1707:bool)
  branch v1707 b104(v1688,v1689,v1690,v1691,v1692,v1693,v1696,v1697,v1698,v1700,v1701,v1702,v1703,v1705,v1706,v1707) b103(v1688,v1689,v1690,v1691,v1692,v1693,v1696,v1697,v1698,v1700,v1701,v1702,v1703,v1705,v1706)
block b103(v1715:readbuf,v1716:mutbuf,v1717:mutbuf,v1718:u64,v1719:u64,v1720:u64,v1723:u64,v1724:u64,v1725:u64,v1727:u64,v1728:u64,v1729:u64,v1730:u64,v1732:u64,v1733:u64)
  v1755:u64 = const() {"value":9}
  v1756:u64 = int.add.wrap(v1724,v1755)
  v1757:usize = int.cast(v1756) {"mode":"wrap"}
  v1758:u8 = buffer.load(v1715,v1757)
  v1759:u64 = int.cast(v1758) {"mode":"wrap"}
  v1760:u64 = const() {"value":10}
  v1761:bool = compare.ne(v1759,v1760)
  jump b104(v1715,v1716,v1717,v1718,v1719,v1720,v1723,v1724,v1725,v1727,v1728,v1729,v1730,v1732,v1733,v1761)
block b104(v1735:readbuf,v1736:mutbuf,v1737:mutbuf,v1738:u64,v1739:u64,v1740:u64,v1743:u64,v1744:u64,v1745:u64,v1747:u64,v1748:u64,v1749:u64,v1750:u64,v1752:u64,v1753:u64,v1754:bool)
  branch v1754 b105(v1735,v1736,v1737) b106(v1735,v1736,v1737,v1738,v1739,v1740,v1743,v1744,v1745,v1747,v1748,v1749,v1750,v1752,v1753)
block b105(v1762:readbuf,v1763:mutbuf,v1764:mutbuf)
  v1800:u64 = const() {"value":4294967295}
  v1801:u32 = int.cast(v1800) {"mode":"wrap"}
  ret(v1801)
block b106(v1781:readbuf,v1782:mutbuf,v1783:mutbuf,v1784:u64,v1785:u64,v1786:u64,v1789:u64,v1790:u64,v1791:u64,v1793:u64,v1794:u64,v1795:u64,v1796:u64,v1798:u64,v1799:u64)
  v1802:u64 = const() {"value":8}
  v1803:u64 = int.add.wrap(v1790,v1802)
  v1804:usize = int.cast(v1803) {"mode":"wrap"}
  v1805:u8 = buffer.load(v1781,v1804)
  v1806:u64 = int.cast(v1805) {"mode":"wrap"}
  v1807:u64 = const() {"value":48}
  v1808:bool = compare.lt(v1806,v1807)
  v1809:u64 = const() {"value":56}
  v1810:bool = compare.gt(v1806,v1809)
  v1811:bool = bool.or(v1808,v1810)
  branch v1811 b107(v1781,v1782,v1783) b108(v1781,v1782,v1783,v1784,v1785,v1786,v1789,v1790,v1791,v1793,v1794,v1795,v1796,v1798,v1799,v1806)
block b107(v1812:readbuf,v1813:mutbuf,v1814:mutbuf)
  v1852:u64 = const() {"value":4294967295}
  v1853:u32 = int.cast(v1852) {"mode":"wrap"}
  ret(v1853)
block b108(v1832:readbuf,v1833:mutbuf,v1834:mutbuf,v1835:u64,v1836:u64,v1837:u64,v1840:u64,v1841:u64,v1842:u64,v1844:u64,v1845:u64,v1846:u64,v1847:u64,v1849:u64,v1850:u64,v1851:u64)
  v1854:u64 = const() {"value":1}
  v1855:u64 = const() {"value":48}
  v1856:u64 = int.sub.wrap(v1851,v1855)
  v1857:u64 = int.shl.checked(v1854,v1856)
  v1858:u64 = bit.and(v1840,v1857)
  v1859:u64 = const() {"value":0}
  v1860:bool = compare.eq(v1858,v1859)
  branch v1860 b109(v1832,v1833,v1834) b110(v1832,v1833,v1834,v1835,v1836,v1837,v1840,v1841,v1842,v1844,v1845,v1846,v1847,v1849,v1850,v1851)
block b109(v1861:readbuf,v1862:mutbuf,v1863:mutbuf)
  v1901:u64 = const() {"value":4294967295}
  v1902:u32 = int.cast(v1901) {"mode":"wrap"}
  ret(v1902)
block b110(v1881:readbuf,v1882:mutbuf,v1883:mutbuf,v1884:u64,v1885:u64,v1886:u64,v1889:u64,v1890:u64,v1891:u64,v1893:u64,v1894:u64,v1895:u64,v1896:u64,v1898:u64,v1899:u64,v1900:u64)
  v1903:u64 = const() {"value":48}
  v1904:u64 = int.sub.wrap(v1900,v1903)
  v1905:u64 = call(v1904) {"function":"f1"}
  v1906:u64 = call(v1896) {"function":"f3"}
  v1907:u64 = const() {"value":0}
  v1908:bool = compare.eq(v1906,v1907)
  branch v1908 b111(v1881,v1882,v1883) b112(v1881,v1882,v1883,v1884,v1885,v1886,v1889,v1890,v1891,v1893,v1894,v1895,v1896,v1898,v1899,v1905,v1906)
block b111(v1909:readbuf,v1910:mutbuf,v1911:mutbuf)
  v1953:u64 = const() {"value":4294967295}
  v1954:u32 = int.cast(v1953) {"mode":"wrap"}
  ret(v1954)
block b112(v1931:readbuf,v1932:mutbuf,v1933:mutbuf,v1934:u64,v1935:u64,v1936:u64,v1939:u64,v1940:u64,v1941:u64,v1943:u64,v1944:u64,v1945:u64,v1946:u64,v1948:u64,v1949:u64,v1951:u64,v1952:u64)
  v1955:u64 = const() {"value":32}
  v1956:bool = compare.lt(v1952,v1955)
  branch v1956 b113(v1931,v1932,v1933,v1934,v1935,v1936,v1939,v1940,v1941,v1943,v1944,v1945,v1946,v1948,v1949,v1951,v1952) b114(v1931,v1932,v1933,v1934,v1935,v1936,v1939,v1940,v1941,v1943,v1944,v1945,v1946,v1948,v1949,v1951,v1952)
block b113(v1957:readbuf,v1958:mutbuf,v1959:mutbuf,v1960:u64,v1961:u64,v1962:u64,v1965:u64,v1966:u64,v1967:u64,v1969:u64,v1970:u64,v1971:u64,v1972:u64,v1974:u64,v1975:u64,v1977:u64,v1978:u64)
  v2001:u64 = const() {"value":15}
  v2002:u64 = bit.and(v1978,v2001)
  v2003:u64 = const() {"value":0}
  v2004:bool = compare.eq(v1969,v2003)
  branch v2004 b115(v1957,v1958,v1959) b116(v1957,v1958,v1959,v1960,v1961,v1962,v1965,v1966,v1967,v1969,v1970,v1971,v1972,v1974,v1975,v1977,v2002)
block b114(v1979:readbuf,v1980:mutbuf,v1981:mutbuf,v1982:u64,v1983:u64,v1984:u64,v1987:u64,v1988:u64,v1989:u64,v1991:u64,v1992:u64,v1993:u64,v1994:u64,v1996:u64,v1997:u64,v1999:u64,v2000:u64)
  v2190:u64 = const() {"value":7761773}
  v2191:bool = compare.eq(v1994,v2190)
  branch v2191 b122(v1979,v1980,v1981,v1982,v1983,v1984,v1987,v1988,v1989,v1991,v1992,v1993,v1996,v1997,v1999,v2000) b123(v1979,v1980,v1981,v1982,v1983,v1984,v1987,v1988,v1989,v1992,v1993,v1994,v1996,v1997,v1999,v2000)
block b115(v2005:readbuf,v2006:mutbuf,v2007:mutbuf)
  v2051:u64 = const() {"value":4294967295}
  v2052:u32 = int.cast(v2051) {"mode":"wrap"}
  ret(v2052)
block b116(v2028:readbuf,v2029:mutbuf,v2030:mutbuf,v2031:u64,v2032:u64,v2033:u64,v2036:u64,v2037:u64,v2038:u64,v2040:u64,v2041:u64,v2042:u64,v2043:u64,v2045:u64,v2046:u64,v2048:u64,v2050:u64)
  v2053:u64 = const() {"value":1}
  v2054:bool = compare.eq(v2040,v2053)
  branch v2054 b117(v2028,v2029,v2030,v2031,v2032,v2033,v2036,v2037,v2038,v2040,v2041,v2042,v2043,v2045,v2046,v2048,v2050) b121(v2028,v2029,v2030,v2031,v2032,v2033,v2036,v2037,v2038,v2040,v2041,v2042,v2045,v2046,v2048,v2050)
block b117(v2055:readbuf,v2056:mutbuf,v2057:mutbuf,v2058:u64,v2059:u64,v2060:u64,v2063:u64,v2064:u64,v2065:u64,v2067:u64,v2068:u64,v2069:u64,v2070:u64,v2072:u64,v2073:u64,v2075:u64,v2077:u64)
  v2101:u64 = const() {"value":7629923}
  v2102:bool = compare.ne(v2070,v2101)
  v2103:u64 = const() {"value":6645603}
  v2104:bool = compare.ne(v2070,v2103)
  v2105:bool = bool.and(v2102,v2104)
  branch v2105 b119(v2055,v2056,v2057) b120(v2055,v2056,v2057,v2058,v2059,v2060,v2063,v2064,v2065,v2067,v2068,v2069,v2072,v2073,v2075,v2077)
block b119(v2106:readbuf,v2107:mutbuf,v2108:mutbuf)
  v2152:u64 = const() {"value":4294967295}
  v2153:u32 = int.cast(v2152) {"mode":"wrap"}
  ret(v2153)
block b120(v2129:readbuf,v2130:mutbuf,v2131:mutbuf,v2132:u64,v2133:u64,v2134:u64,v2137:u64,v2138:u64,v2139:u64,v2141:u64,v2142:u64,v2143:u64,v2146:u64,v2147:u64,v2149:u64,v2151:u64)
  v2154:u64 = const() {"value":1}
  v2155:u64 = bit.xor(v2151,v2154)
  jump b121(v2129,v2130,v2131,v2132,v2133,v2134,v2137,v2138,v2139,v2141,v2142,v2143,v2146,v2147,v2149,v2155)
block b121(v2156:readbuf,v2157:mutbuf,v2158:mutbuf,v2159:u64,v2160:u64,v2161:u64,v2164:u64,v2165:u64,v2166:u64,v2168:u64,v2169:u64,v2170:u64,v2173:u64,v2174:u64,v2176:u64,v2178:u64)
  v2179:u64 = const() {"value":444596224}
  v2180:u64 = const() {"value":16}
  v2181:u64 = int.shl.checked(v2173,v2180)
  v2182:u64 = bit.or(v2179,v2181)
  v2183:u64 = const() {"value":12}
  v2184:u64 = int.shl.checked(v2178,v2183)
  v2185:u64 = bit.or(v2182,v2184)
  v2186:u64 = const() {"value":5}
  v2187:u64 = int.shl.checked(v2176,v2186)
  v2188:u64 = bit.or(v2185,v2187)
  v2189:u64 = bit.or(v2188,v2173)
  jump b128(v2156,v2157,v2158,v2159,v2160,v2161,v2164,v2165,v2166,v2168,v2169,v2170,v2174,v2189)
block b122(v2192:readbuf,v2193:mutbuf,v2194:mutbuf,v2195:u64,v2196:u64,v2197:u64,v2200:u64,v2201:u64,v2202:u64,v2204:u64,v2205:u64,v2206:u64,v2209:u64,v2210:u64,v2212:u64,v2213:u64)
  v2236:u64 = const() {"value":16}
  v2237:u64 = int.shl.checked(v2212,v2236)
  v2238:u64 = bit.or(v2213,v2237)
  v2239:u64 = bit.or(v2238,v2209)
  jump b128(v2192,v2193,v2194,v2195,v2196,v2197,v2200,v2201,v2202,v2204,v2205,v2206,v2210,v2239)
block b123(v2214:readbuf,v2215:mutbuf,v2216:mutbuf,v2217:u64,v2218:u64,v2219:u64,v2222:u64,v2223:u64,v2224:u64,v2227:u64,v2228:u64,v2229:u64,v2231:u64,v2232:u64,v2234:u64,v2235:u64)
  v2240:u64 = const() {"value":7368035}
  v2241:bool = compare.eq(v2229,v2240)
  v2242:u64 = const() {"value":6452595}
  v2243:bool = compare.eq(v2229,v2242)
  v2244:bool = bool.or(v2241,v2243)
  branch v2244 b124(v2214,v2215,v2216,v2217,v2218,v2219,v2222,v2223,v2224,v2227,v2228,v2231,v2232,v2234,v2235) b125(v2214,v2215,v2216,v2217,v2218,v2219,v2222,v2223,v2224,v2227,v2228,v2229,v2231,v2232,v2234,v2235)
block b124(v2245:readbuf,v2246:mutbuf,v2247:mutbuf,v2248:u64,v2249:u64,v2250:u64,v2253:u64,v2254:u64,v2255:u64,v2258:u64,v2259:u64,v2262:u64,v2263:u64,v2265:u64,v2266:u64)
  v2289:u64 = const() {"value":2}
  jump b126(v2245,v2246,v2247,v2248,v2249,v2250,v2253,v2254,v2255,v2289,v2258,v2259,v2262,v2263,v2265,v2266)
block b125(v2267:readbuf,v2268:mutbuf,v2269:mutbuf,v2270:u64,v2271:u64,v2272:u64,v2275:u64,v2276:u64,v2277:u64,v2280:u64,v2281:u64,v2282:u64,v2284:u64,v2285:u64,v2287:u64,v2288:u64)
  v2290:u64 = const() {"value":6579297}
  v2291:bool = compare.eq(v2282,v2290)
  v2292:u64 = const() {"value":1}
  v2293:u64 = const() {"value":0}
  v2294:u64 = select(v2291,v2292,v2293)
  jump b126(v2267,v2268,v2269,v2270,v2271,v2272,v2275,v2276,v2277,v2294,v2280,v2281,v2284,v2285,v2287,v2288)
block b126(v2295:readbuf,v2296:mutbuf,v2297:mutbuf,v2298:u64,v2299:u64,v2300:u64,v2303:u64,v2304:u64,v2305:u64,v2307:u64,v2308:u64,v2309:u64,v2312:u64,v2313:u64,v2315:u64,v2316:u64)
  v2317:u64 = const() {"value":16}
  v2318:u64 = int.shl.checked(v2315,v2317)
  v2319:u64 = bit.or(v2316,v2318)
  v2320:u64 = const() {"value":5}
  v2321:u64 = int.shl.checked(v2312,v2320)
  v2322:u64 = bit.or(v2319,v2321)
  v2323:u64 = bit.or(v2322,v2312)
  jump b128(v2295,v2296,v2297,v2298,v2299,v2300,v2303,v2304,v2305,v2307,v2308,v2309,v2313,v2323)
block b128(v2347:readbuf,v2348:mutbuf,v2349:mutbuf,v2350:u64,v2351:u64,v2352:u64,v2355:u64,v2356:u64,v2357:u64,v2359:u64,v2360:u64,v2361:u64,v2365:u64,v2369:u64)
  v2370:usize = int.cast(v2360) {"mode":"wrap"}
  _ = buffer.store.u64.le(v2348,v2370,v2369)
  v2371:u64 = const() {"value":4}
  v2372:u64 = int.add.wrap(v2360,v2371)
  v2373:u64 = const() {"value":10}
  v2374:u64 = int.add.wrap(v2356,v2373)
  jump b130(v2347,v2348,v2349,v2350,v2351,v2352,v2355,v2374,v2357,v2359,v2372,v2361,v2365)
block b130(v2394:readbuf,v2395:mutbuf,v2396:mutbuf,v2397:u64,v2398:u64,v2399:u64,v2402:u64,v2403:u64,v2404:u64,v2406:u64,v2407:u64,v2408:u64,v2412:u64)
  v2413:u64 = bit.or(v2402,v2412)
  jump b52(v2394,v2395,v2396,v2397,v2398,v2399,v2413,v2403,v2404,v2406,v2407,v2408)
end
fn f1(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":0}
  v2:bool = compare.eq(v0,v1)
  branch v2 b1() b2(v0)
block b1()
  v5:u64 = const() {"value":9}
  ret(v5)
block b2(v4:u64)
  v6:u64 = const() {"value":7}
  v7:bool = compare.ge(v4,v6)
  v8:u64 = const() {"value":3}
  v9:u64 = int.add.wrap(v4,v8)
  v10:u64 = const() {"value":1}
  v11:u64 = int.sub.wrap(v4,v10)
  v12:u64 = select(v7,v9,v11)
  ret(v12)
end
fn f2(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f3(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":7761773}
  v2:bool = compare.eq(v0,v1)
  branch v2 b1() b2(v0)
block b1()
  v5:u64 = const() {"value":704644064}
  ret(v5)
block b2(v4:u64)
  v6:u64 = const() {"value":6579297}
  v7:bool = compare.eq(v4,v6)
  branch v7 b3() b4(v4)
block b3()
  v10:u64 = const() {"value":721420288}
  ret(v10)
block b4(v9:u64)
  v11:u64 = const() {"value":6452595}
  v12:bool = compare.eq(v9,v11)
  branch v12 b5() b6(v9)
block b5()
  v15:u64 = const() {"value":1795162112}
  ret(v15)
block b6(v14:u64)
  v16:u64 = const() {"value":7107949}
  v17:bool = compare.eq(v14,v16)
  branch v17 b7() b8(v14)
block b7()
  v20:u64 = const() {"value":453016576}
  ret(v20)
block b8(v19:u64)
  v21:u64 = const() {"value":7499640}
  v22:bool = compare.eq(v19,v21)
  branch v22 b9() b10(v19)
block b9()
  v25:u64 = const() {"value":1241513984}
  ret(v25)
block b10(v24:u64)
  v26:u64 = const() {"value":7368035}
  v27:bool = compare.eq(v24,v26)
  branch v27 b11() b12(v24)
block b11()
  v30:u64 = const() {"value":1795162143}
  ret(v30)
block b12(v29:u64)
  v31:u64 = const() {"value":7629923}
  v32:bool = compare.eq(v29,v31)
  branch v32 b13() b14(v29)
block b13()
  v35:u64 = const() {"value":19}
  ret(v35)
block b14(v34:u64)
  v36:u64 = const() {"value":6645603}
  v37:bool = compare.eq(v34,v36)
  branch v37 b15() b16(v34)
block b15()
  v40:u64 = const() {"value":18}
  ret(v40)
block b16(v39:u64)
  v41:u64 = const() {"value":7431523}
  v42:bool = compare.eq(v39,v41)
  branch v42 b17() b18(v39)
block b17()
  v45:u64 = const() {"value":16}
  ret(v45)
block b18(v44:u64)
  v46:u64 = const() {"value":6647395}
  v47:bool = compare.eq(v44,v46)
  branch v47 b19() b20(v44)
block b19()
  v50:u64 = const() {"value":17}
  ret(v50)
block b20(v49:u64)
  v51:u64 = const() {"value":6646883}
  v52:bool = compare.eq(v49,v51)
  branch v52 b21() b22(v49)
block b21()
  v55:u64 = const() {"value":25}
  ret(v55)
block b22(v54:u64)
  v56:u64 = const() {"value":7628643}
  v57:bool = compare.eq(v54,v56)
  branch v57 b23() b24(v54)
block b23()
  v60:u64 = const() {"value":24}
  ret(v60)
block b24(v59:u64)
  v61:u64 = const() {"value":6581857}
  v62:bool = compare.eq(v59,v61)
  branch v62 b25() b26(v59)
block b25()
  v65:u64 = const() {"value":167772160}
  ret(v65)
block b26(v64:u64)
  v66:u64 = const() {"value":7499625}
  v67:bool = compare.eq(v64,v66)
  v68:u64 = const() {"value":704643072}
  v69:u64 = const() {"value":0}
  v70:u64 = select(v67,v68,v69)
  ret(v70)
end
fn f4(v0:mutbuf,v1:readbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u32) effects(read,write,trap) entry(b0)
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
fn f5(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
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
  v14:u64 = call(v1,v13) {"function":"f7"}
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
  v128:u64 = call(v100,v107,v122,v122,v122,v123,v124,v125,v126,v127,v126) {"function":"f6"}
  v129:u64 = const() {"value":2}
  v130:u64 = const() {"value":7}
  v131:u64 = const() {"value":96}
  v132:u64 = const() {"value":3}
  v133:u64 = const() {"value":32}
  v134:u64 = int.shl.checked(v132,v133)
  v135:u64 = bit.or(v132,v134)
  v136:u64 = const() {"value":8}
  v137:u64 = const() {"value":24}
  v138:u64 = call(v100,v107,v129,v130,v129,v126,v104,v131,v135,v136,v137) {"function":"f6"}
  v139:u64 = const() {"value":15}
  v140:u64 = const() {"value":5}
  v141:u64 = int.add.wrap(v102,v140)
  v142:u64 = call(v100,v107,v132,v139,v132,v126,v105,v141,v126,v122,v126) {"function":"f6"}
  v143:u64 = const() {"value":4}
  v144:u64 = const() {"value":23}
  v145:u64 = const() {"value":49}
  v146:u64 = call(v100,v107,v143,v144,v132,v126,v106,v145,v126,v122,v126) {"function":"f6"}
  v147:u64 = const() {"value":33}
  v148:u64 = int.add.wrap(v106,v145)
  v149:u64 = call(v100,v107,v140,v147,v122,v126,v148,v126,v126,v122,v126) {"function":"f6"}
  v150:u64 = const() {"value":384}
  v151:u64 = int.add.wrap(v107,v150)
  v152:u32 = int.cast(v151) {"mode":"wrap"}
  ret(v152)
end
fn f6(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f7(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
