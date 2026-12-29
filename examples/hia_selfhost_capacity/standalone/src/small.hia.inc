fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":0}
  v4:usize = buffer.len(v2)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":3145728}
  v7:bool = compare.lt(v5,v6)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2,v3)
block b1(v8:readbuf,v9:mutbuf,v10:mutbuf)
  v19:u32 = const() {"value":4294967294}
  ret(v19)
block b2(v13:readbuf,v14:mutbuf,v15:mutbuf,v16:u64)
  v20:usize = buffer.len(v13)
  v21:u64 = int.cast(v20) {"mode":"wrap"}
  v22:u64 = const() {"value":1048576}
  v23:bool = compare.gt(v21,v22)
  branch v23 b3(v13,v14,v15) b4(v13,v14,v15,v16)
block b3(v24:readbuf,v25:mutbuf,v26:mutbuf)
  v35:u32 = const() {"value":4294967295}
  ret(v35)
block b4(v29:readbuf,v30:mutbuf,v31:mutbuf,v32:u64)
  v36:usize = buffer.len(v30)
  v37:u64 = int.cast(v36) {"mode":"wrap"}
  v38:u64 = const() {"value":1048576}
  v39:bool = compare.gt(v37,v38)
  branch v39 b5(v29,v30,v31) b6(v29,v30,v31,v32)
block b5(v40:readbuf,v41:mutbuf,v42:mutbuf)
  v51:u32 = const() {"value":4294967294}
  ret(v51)
block b6(v45:readbuf,v46:mutbuf,v47:mutbuf,v48:u64)
  v54:u64 = const() {"value":0}
  v55:usize = const() {"value":2673152}
  v56:usize = const() {"value":38400}
  v57:u8 = const() {"value":0}
  _ = buffer.fill_range(v47,v55,v56,v57)
  v60:usize = const() {"value":2809856}
  v61:usize = const() {"value":3072}
  _ = buffer.fill_range(v47,v60,v61,v57)
  v62:u64 = const() {"value":1032}
  v63:u64 = call(v47,v62,v54) {"function":"f36"}
  v64:usize = buffer.len(v45)
  v65:u64 = int.cast(v64) {"mode":"wrap"}
  v66:u64 = const() {"value":4}
  v67:bool = compare.ge(v65,v66)
  branch v67 b7(v45,v46,v47,v48) b18(v45,v46,v47,v48)
block b7(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:u64)
  v79:usize = const() {"value":0}
  v80:u8 = buffer.load(v68,v79)
  v81:u64 = int.cast(v80) {"mode":"wrap"}
  v82:u64 = const() {"value":72}
  v83:bool = compare.eq(v81,v82)
  branch v83 b9(v68,v69,v70,v71) b10(v68,v69,v70,v71,v83)
block b9(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64)
  v97:usize = const() {"value":1}
  v98:u8 = buffer.load(v84,v97)
  v99:u64 = int.cast(v98) {"mode":"wrap"}
  v100:u64 = const() {"value":66}
  v101:bool = compare.eq(v99,v100)
  jump b10(v84,v85,v86,v87,v101)
block b10(v90:readbuf,v91:mutbuf,v92:mutbuf,v93:u64,v95:bool)
  branch v95 b11(v90,v91,v92,v93) b12(v90,v91,v92,v93,v95)
block b11(v102:readbuf,v103:mutbuf,v104:mutbuf,v105:u64)
  v115:usize = const() {"value":2}
  v116:u8 = buffer.load(v102,v115)
  v117:u64 = int.cast(v116) {"mode":"wrap"}
  v118:u64 = const() {"value":82}
  v119:bool = compare.eq(v117,v118)
  jump b12(v102,v103,v104,v105,v119)
block b12(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v113:bool)
  branch v113 b13(v108,v109,v110,v111) b14(v108,v109,v110,v111,v113)
block b13(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:u64)
  v133:usize = const() {"value":3}
  v134:u8 = buffer.load(v120,v133)
  v135:u64 = int.cast(v134) {"mode":"wrap"}
  v136:u64 = const() {"value":49}
  v137:bool = compare.eq(v135,v136)
  jump b14(v120,v121,v122,v123,v137)
block b14(v126:readbuf,v127:mutbuf,v128:mutbuf,v129:u64,v131:bool)
  branch v131 b15(v126,v127,v128,v129) b18(v126,v127,v128,v129)
block b15(v138:readbuf,v139:mutbuf,v140:mutbuf,v141:u64)
  v148:u64 = const() {"value":1032}
  v149:u64 = const() {"value":1}
  v150:u64 = call(v140,v148,v149) {"function":"f36"}
  jump b18(v138,v139,v140,v141)
block b18(v156:readbuf,v157:mutbuf,v158:mutbuf,v159:u64)
  v161:u64 = const() {"value":432}
  v162:u64 = const() {"value":1}
  v163:u64 = call(v158,v161,v162) {"function":"f36"}
  jump b19(v156,v157,v158,v159)
block b19(v164:readbuf,v165:mutbuf,v166:mutbuf,v167:u64)
  v169:u64 = const() {"value":3}
  v170:bool = compare.lt(v167,v169)
  branch v170 b20(v164,v165,v166,v167) b21(v164,v165,v166)
block b20(v171:readbuf,v172:mutbuf,v173:mutbuf,v174:u64)
  v181:u64 = const() {"value":0}
  v183:usize = const() {"value":0}
  v184:usize = const() {"value":256}
  v185:u8 = const() {"value":0}
  _ = buffer.fill_range(v173,v183,v184,v185)
  v186:u64 = const() {"value":248}
  v187:u64 = const() {"value":4}
  v188:u64 = call(v173,v186,v187) {"function":"f38"}
  v189:u64 = const() {"value":264}
  v190:u64 = call(v173,v189,v181) {"function":"f36"}
  v191:u64 = const() {"value":272}
  v192:u64 = call(v173,v191,v181) {"function":"f36"}
  v193:u64 = const() {"value":344}
  v194:u64 = call(v173,v193,v181) {"function":"f36"}
  v195:u64 = const() {"value":360}
  v196:u64 = call(v173,v195,v181) {"function":"f36"}
  v197:u64 = const() {"value":368}
  v198:u64 = call(v173,v197,v181) {"function":"f36"}
  v200:usize = const() {"value":48}
  v201:u8 = int.cast(v174) {"mode":"wrap"}
  _ = buffer.store(v173,v200,v201)
  v202:u64 = const() {"value":1032}
  v203:u64 = call(v173,v202) {"function":"f37"}
  v204:u64 = const() {"value":1}
  v205:bool = compare.eq(v203,v204)
  branch v205 b22(v171,v172,v173,v174) b24(v171,v172,v173,v174)
block b21(v176:readbuf,v177:mutbuf,v178:mutbuf)
  v717:u64 = call(v177,v178) {"function":"f22"}
  v718:u64 = const() {"value":40}
  v719:u64 = call(v178,v718) {"function":"f39"}
  v720:u64 = const() {"value":0}
  v721:bool = compare.ne(v719,v720)
  branch v721 b86(v176,v177,v178) b87(v176,v177,v178)
block b22(v206:readbuf,v207:mutbuf,v208:mutbuf,v209:u64)
  v216:u64 = const() {"value":0}
  v217:u64 = const() {"value":4}
  v218:u64 = call(v208,v216,v217) {"function":"f38"}
  jump b24(v206,v207,v208,v209)
block b24(v219:readbuf,v220:mutbuf,v221:mutbuf,v222:u64)
  v224:u64 = call(v219,v221) {"function":"begin_header"}
  v225:u64 = const() {"value":300}
  v226:u64 = call(v219,v221,v225) {"function":"f27"}
  v227:u64 = const() {"value":8}
  v228:u64 = call(v221,v227) {"function":"f39"}
  v229:u64 = const() {"value":402}
  v230:bool = compare.eq(v228,v229)
  branch v230 b25(v219,v220,v221,v222) b26(v219,v220,v221,v222)
block b25(v231:readbuf,v232:mutbuf,v233:mutbuf,v234:u64)
  v241:u64 = const() {"value":1048568}
  v242:u64 = const() {"value":9}
  v243:u64 = call(v233,v241,v242) {"function":"f36"}
  v244:u64 = const() {"value":402}
  v245:u64 = call(v231,v233,v244) {"function":"f27"}
  jump b27(v231,v232,v233,v234)
block b26(v236:readbuf,v237:mutbuf,v238:mutbuf,v239:u64)
  v250:u64 = call(v236,v238) {"function":"read_schema"}
  jump b27(v236,v237,v238,v239)
block b27(v251:readbuf,v252:mutbuf,v253:mutbuf,v254:u64)
  v257:usize = const() {"value":32}
  v258:u8 = buffer.load(v253,v257)
  v259:u64 = int.cast(v258) {"mode":"wrap"}
  v260:u64 = const() {"value":0}
  v261:bool = compare.ne(v259,v260)
  v262:u64 = const() {"value":67}
  v263:u64 = call(v261,v253,v262) {"function":"f110"}
  v264:u64 = call(v251,v253) {"function":"f111"}
  v265:u64 = const() {"value":8}
  v266:u64 = call(v253,v265) {"function":"f39"}
  v267:u64 = const() {"value":359}
  v268:bool = compare.eq(v266,v267)
  branch v268 b28(v251,v252,v253,v254) b29(v251,v252,v253,v254)
block b28(v269:readbuf,v270:mutbuf,v271:mutbuf,v272:u64)
  v281:usize = const() {"value":232}
  v282:u8 = const() {"value":1}
  _ = buffer.store(v271,v281,v282)
  v283:u64 = const() {"value":359}
  v284:u64 = call(v269,v271,v283) {"function":"f27"}
  jump b33(v269,v270,v271,v272)
block b29(v274:readbuf,v275:mutbuf,v276:mutbuf,v277:u64)
  v285:u64 = const() {"value":8}
  v286:u64 = call(v276,v285) {"function":"f39"}
  v287:u64 = const() {"value":396}
  v288:bool = compare.eq(v286,v287)
  branch v288 b30(v274,v275,v276,v277) b31(v274,v275,v276,v277)
block b30(v289:readbuf,v290:mutbuf,v291:mutbuf,v292:u64)
  v301:usize = const() {"value":232}
  v302:u8 = const() {"value":2}
  _ = buffer.store(v291,v301,v302)
  v303:u64 = const() {"value":396}
  v304:u64 = call(v289,v291,v303) {"function":"f27"}
  jump b33(v289,v290,v291,v292)
block b31(v294:readbuf,v295:mutbuf,v296:mutbuf,v297:u64)
  v305:u64 = call(v294,v296) {"function":"f30"}
  jump b33(v294,v295,v296,v297)
block b33(v311:readbuf,v312:mutbuf,v313:mutbuf,v314:u64)
  v316:u64 = const() {"value":10}
  v317:u64 = call(v311,v313,v316) {"function":"f27"}
  v318:u64 = call(v311,v313) {"function":"end_header"}
  v319:u64 = const() {"value":1032}
  v320:u64 = call(v313,v319) {"function":"f37"}
  v321:u64 = const() {"value":1}
  v322:bool = compare.eq(v320,v321)
  branch v322 b34(v311,v312,v313,v314) b40(v311,v312,v313,v314)
block b34(v323:readbuf,v324:mutbuf,v325:mutbuf,v326:u64)
  v333:u64 = const() {"value":640}
  v334:u64 = call(v325,v333) {"function":"f37"}
  v335:u64 = const() {"value":0}
  v336:bool = compare.ne(v334,v335)
  branch v336 b37(v323,v324,v325,v326,v336) b36(v323,v324,v325,v326)
block b36(v337:readbuf,v338:mutbuf,v339:mutbuf,v340:u64)
  v350:usize = const() {"value":232}
  v351:u8 = buffer.load(v339,v350)
  v352:u64 = int.cast(v351) {"mode":"wrap"}
  v353:u64 = const() {"value":2}
  v354:bool = compare.eq(v352,v353)
  jump b37(v337,v338,v339,v340,v354)
block b37(v343:readbuf,v344:mutbuf,v345:mutbuf,v346:u64,v348:bool)
  branch v348 b38(v343,v344,v345) b40(v343,v344,v345,v346)
block b38(v355:readbuf,v356:mutbuf,v357:mutbuf)
  v366:u32 = const() {"value":4294967295}
  ret(v366)
block b40(v367:readbuf,v368:mutbuf,v369:mutbuf,v370:u64)
  v373:usize = const() {"value":232}
  v374:u8 = buffer.load(v369,v373)
  v375:u64 = int.cast(v374) {"mode":"wrap"}
  v376:u64 = const() {"value":1}
  v377:bool = compare.eq(v375,v376)
  branch v377 b41(v367,v368,v369,v370) b43(v367,v368,v369,v370)
block b41(v378:readbuf,v379:mutbuf,v380:mutbuf,v381:u64)
  v388:u64 = call(v379,v380) {"function":"f40"}
  jump b43(v378,v379,v380,v381)
block b43(v389:readbuf,v390:mutbuf,v391:mutbuf,v392:u64)
  v395:usize = const() {"value":232}
  v396:u8 = buffer.load(v391,v395)
  v397:u64 = int.cast(v396) {"mode":"wrap"}
  v398:u64 = const() {"value":2}
  v399:bool = compare.eq(v397,v398)
  branch v399 b44(v389,v390,v391,v392) b46(v389,v390,v391,v392)
block b44(v400:readbuf,v401:mutbuf,v402:mutbuf,v403:u64)
  v410:u64 = call(v401,v402) {"function":"f107"}
  jump b46(v400,v401,v402,v403)
block b46(v411:readbuf,v412:mutbuf,v413:mutbuf,v414:u64)
  v416:u64 = const() {"value":640}
  v417:u64 = call(v413,v416) {"function":"f37"}
  v418:u64 = const() {"value":1}
  v419:bool = compare.ne(v417,v418)
  branch v419 b47(v411,v412,v413,v414) b49(v411,v412,v413,v414)
block b47(v420:readbuf,v421:mutbuf,v422:mutbuf,v423:u64)
  v430:u64 = call(v421,v422) {"function":"f13"}
  jump b49(v420,v421,v422,v423)
block b49(v431:readbuf,v432:mutbuf,v433:mutbuf,v434:u64)
  v436:u64 = const() {"value":240}
  v437:u64 = const() {"value":56}
  v438:u64 = call(v433,v437) {"function":"f39"}
  v439:u64 = call(v433,v436,v438) {"function":"f38"}
  jump b50(v431,v432,v433,v434)
block b50(v440:readbuf,v441:mutbuf,v442:mutbuf,v443:u64)
  v445:u64 = const() {"value":8}
  v446:u64 = call(v442,v445) {"function":"f39"}
  v447:u64 = const() {"value":303}
  v448:bool = compare.eq(v446,v447)
  branch v448 b51(v440,v441,v442,v443) b52(v440,v441,v442,v443,v448)
block b51(v449:readbuf,v450:mutbuf,v451:mutbuf,v452:u64)
  v461:u64 = const() {"value":40}
  v462:u64 = call(v451,v461) {"function":"f39"}
  v463:u64 = const() {"value":0}
  v464:bool = compare.eq(v462,v463)
  jump b52(v449,v450,v451,v452,v464)
block b52(v455:readbuf,v456:mutbuf,v457:mutbuf,v458:u64,v460:bool)
  branch v460 b53(v455,v456,v457,v458) b54(v455,v456,v457,v458)
block b53(v465:readbuf,v466:mutbuf,v467:mutbuf,v468:u64)
  v475:u64 = call(v465,v466,v467) {"function":"f1"}
  jump b50(v465,v466,v467,v468)
block b54(v470:readbuf,v471:mutbuf,v472:mutbuf,v473:u64)
  v476:u64 = const() {"value":0}
  v477:u64 = call(v470,v472,v476) {"function":"f27"}
  v479:usize = const() {"value":64}
  v480:u8 = buffer.load(v472,v479)
  v481:u64 = int.cast(v480) {"mode":"wrap"}
  v482:bool = compare.eq(v481,v476)
  v483:u64 = const() {"value":1}
  v484:u64 = call(v482,v472,v483) {"function":"f110"}
  v485:u64 = const() {"value":40}
  v486:u64 = call(v472,v485) {"function":"f39"}
  v487:bool = compare.ne(v486,v476)
  branch v487 b55(v470,v471,v472) b56(v470,v471,v472,v473)
block b55(v488:readbuf,v489:mutbuf,v490:mutbuf)
  v499:u32 = const() {"value":4294967295}
  ret(v499)
block b56(v493:readbuf,v494:mutbuf,v495:mutbuf,v496:u64)
  v500:u64 = const() {"value":0}
  v501:bool = compare.eq(v496,v500)
  branch v501 b57(v493,v494,v495,v496) b64(v493,v494,v495,v496)
block b57(v502:readbuf,v503:mutbuf,v504:mutbuf,v505:u64)
  v512:u64 = const() {"value":1024}
  v514:usize = const() {"value":64}
  v515:u8 = buffer.load(v504,v514)
  v516:u64 = int.cast(v515) {"mode":"wrap"}
  v517:u64 = call(v504,v512,v516) {"function":"f36"}
  v519:usize = const() {"value":432}
  v520:u8 = buffer.load(v504,v519)
  v521:u64 = int.cast(v520) {"mode":"wrap"}
  v522:u64 = const() {"value":0}
  v523:bool = compare.eq(v521,v522)
  branch v523 b59(v502,v503,v504,v505) b64(v502,v503,v504,v505)
block b59(v524:readbuf,v525:mutbuf,v526:mutbuf,v527:u64)
  v534:u64 = call(v526) {"function":"f12"}
  v535:u64 = const() {"value":40}
  v536:u64 = call(v526,v535) {"function":"f39"}
  v537:u64 = const() {"value":0}
  v538:bool = compare.ne(v536,v537)
  branch v538 b61(v524,v525,v526) b64(v524,v525,v526,v527)
block b61(v539:readbuf,v540:mutbuf,v541:mutbuf)
  v550:u32 = const() {"value":4294967295}
  ret(v550)
block b64(v556:readbuf,v557:mutbuf,v558:mutbuf,v559:u64)
  v561:u64 = call(v556,v558) {"function":"f121"}
  v562:u64 = const() {"value":40}
  v563:u64 = call(v558,v562) {"function":"f39"}
  v564:u64 = const() {"value":0}
  v565:bool = compare.ne(v563,v564)
  branch v565 b65(v556,v557,v558) b66(v556,v557,v558,v559)
block b65(v566:readbuf,v567:mutbuf,v568:mutbuf)
  v577:u32 = const() {"value":4294967295}
  ret(v577)
block b66(v571:readbuf,v572:mutbuf,v573:mutbuf,v574:u64)
  v579:usize = const() {"value":232}
  v580:u8 = buffer.load(v573,v579)
  v581:u64 = int.cast(v580) {"mode":"wrap"}
  v582:u64 = const() {"value":1}
  v583:bool = compare.eq(v581,v582)
  branch v583 b67(v571,v572,v573,v574) b72(v571,v572,v573,v574)
block b67(v584:readbuf,v585:mutbuf,v586:mutbuf,v587:u64)
  v594:u64 = call(v585,v586) {"function":"f81"}
  v595:u64 = const() {"value":640}
  v596:u64 = call(v586,v595) {"function":"f37"}
  v597:u64 = const() {"value":1}
  v598:bool = compare.eq(v596,v597)
  branch v598 b69(v584,v585,v586,v587) b70(v584,v585,v586,v587)
block b69(v599:readbuf,v600:mutbuf,v601:mutbuf,v602:u64)
  v609:u64 = call(v599,v600,v601) {"function":"f123"}
  jump b72(v599,v600,v601,v602)
block b70(v604:readbuf,v605:mutbuf,v606:mutbuf,v607:u64)
  v610:u64 = call(v605,v606) {"function":"f41"}
  jump b72(v604,v605,v606,v607)
block b72(v616:readbuf,v617:mutbuf,v618:mutbuf,v619:u64)
  v622:usize = const() {"value":232}
  v623:u8 = buffer.load(v618,v622)
  v624:u64 = int.cast(v623) {"mode":"wrap"}
  v625:u64 = const() {"value":2}
  v626:bool = compare.eq(v624,v625)
  branch v626 b73(v616,v617,v618,v619) b75(v616,v617,v618,v619)
block b73(v627:readbuf,v628:mutbuf,v629:mutbuf,v630:u64)
  v637:u64 = call(v628,v629) {"function":"f109"}
  jump b75(v627,v628,v629,v630)
block b75(v638:readbuf,v639:mutbuf,v640:mutbuf,v641:u64)
  v643:u64 = const() {"value":1}
  v644:bool = compare.eq(v641,v643)
  branch v644 b76(v638,v639,v640,v641) b80(v638,v639,v640,v641)
block b76(v645:readbuf,v646:mutbuf,v647:mutbuf,v648:u64)
  v655:u64 = const() {"value":56}
  v656:u64 = call(v647,v655) {"function":"f39"}
  v657:usize = buffer.len(v646)
  v658:u64 = int.cast(v657) {"mode":"wrap"}
  v659:bool = compare.gt(v656,v658)
  branch v659 b78(v645,v646,v647) b80(v645,v646,v647,v648)
block b78(v660:readbuf,v661:mutbuf,v662:mutbuf)
  v671:u32 = const() {"value":4294967294}
  ret(v671)
block b80(v672:readbuf,v673:mutbuf,v674:mutbuf,v675:u64)
  v677:u64 = const() {"value":0}
  v678:bool = compare.eq(v675,v677)
  branch v678 b81(v672,v673,v674,v675) b82(v672,v673,v674,v675,v678)
block b81(v679:readbuf,v680:mutbuf,v681:mutbuf,v682:u64)
  v692:usize = const() {"value":432}
  v693:u8 = buffer.load(v681,v692)
  v694:u64 = int.cast(v693) {"mode":"wrap"}
  v695:u64 = const() {"value":1}
  v696:bool = compare.eq(v694,v695)
  jump b82(v679,v680,v681,v682,v696)
block b82(v685:readbuf,v686:mutbuf,v687:mutbuf,v688:u64,v690:bool)
  branch v690 b83(v685,v686,v687,v688) b84(v685,v686,v687,v688)
block b83(v697:readbuf,v698:mutbuf,v699:mutbuf,v700:u64)
  v707:u64 = const() {"value":432}
  v708:u64 = const() {"value":0}
  v709:u64 = call(v699,v707,v708) {"function":"f36"}
  jump b19(v697,v698,v699,v700)
block b84(v702:readbuf,v703:mutbuf,v704:mutbuf,v705:u64)
  v710:u64 = const() {"value":1}
  v711:u64 = int.add.wrap(v705,v710)
  jump b19(v702,v703,v704,v711)
block b86(v722:readbuf,v723:mutbuf,v724:mutbuf)
  v733:u32 = const() {"value":4294967295}
  ret(v733)
block b87(v727:readbuf,v728:mutbuf,v729:mutbuf)
  v734:u64 = const() {"value":56}
  v735:u64 = call(v729,v734) {"function":"f39"}
  v736:u32 = int.cast(v735) {"mode":"wrap"}
  ret(v736)
end
fn f1(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":303}
  v4:u64 = call(v0,v2,v3) {"function":"f27"}
  v5:u64 = call(v2) {"function":"f29"}
  v7:usize = const() {"value":32}
  v8:u8 = buffer.load(v2,v7)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = const() {"value":0}
  v11:bool = compare.ne(v9,v10)
  v12:u64 = const() {"value":49}
  v13:u64 = call(v11,v2,v12) {"function":"f110"}
  v14:u64 = const() {"value":1}
  v15:u64 = call(v0,v2,v14) {"function":"f114"}
  v16:u64 = call(v2) {"function":"f28"}
  v18:usize = const() {"value":64}
  v19:u8 = buffer.load(v2,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:bool = compare.ne(v15,v20)
  branch v21 b2(v0,v1,v2,v15,v21) b1(v0,v1,v2,v15)
block b1(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:u64)
  v32:u64 = const() {"value":192}
  v33:bool = compare.ge(v25,v32)
  jump b2(v22,v23,v24,v25,v33)
block b2(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:bool)
  branch v31 b3(v27,v28,v29) b4(v27,v28,v29,v30)
block b3(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v42:u64 = const() {"value":2}
  v43:u64 = call(v36,v42) {"function":"f35"}
  ret(v43)
block b4(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64)
  v45:usize = const() {"value":72}
  v46:u8 = int.cast(v41) {"mode":"wrap"}
  _ = buffer.store(v40,v45,v46)
  v48:u64 = const() {"value":1}
  v49:u64 = int.add.wrap(v41,v48)
  v50:usize = const() {"value":64}
  v51:u8 = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store(v40,v50,v51)
  v52:u64 = const() {"value":384}
  v53:u64 = const() {"value":0}
  v54:u64 = call(v40,v52,v53) {"function":"f36"}
  v55:u64 = const() {"value":392}
  v56:u64 = call(v40,v55,v53) {"function":"f36"}
  v57:u64 = const() {"value":4096}
  v58:u64 = const() {"value":320}
  v59:u64 = int.mul.wrap(v41,v58)
  v60:u64 = int.add.wrap(v57,v59)
  v62:usize = const() {"value":48}
  v63:u8 = buffer.load(v40,v62)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:bool = compare.eq(v64,v53)
  branch v65 b5(v38,v39,v40,v41,v60) b7(v38,v39,v40,v41,v60)
block b5(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64,v70:u64)
  v76:u64 = const() {"value":8}
  v77:u64 = int.add.wrap(v70,v76)
  v78:u64 = const() {"value":80}
  v79:u64 = call(v68,v78) {"function":"f39"}
  v80:u64 = call(v68,v77,v79) {"function":"f36"}
  v81:u64 = const() {"value":40}
  v82:u64 = int.add.wrap(v70,v81)
  v83:u64 = const() {"value":0}
  v84:u64 = call(v68,v82,v83) {"function":"f36"}
  jump b7(v66,v67,v68,v69,v70)
block b7(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64)
  v90:u64 = const() {"value":480}
  v91:u64 = const() {"value":0}
  v92:u64 = call(v87,v90,v91) {"function":"f36"}
  v95:usize = const() {"value":2866176}
  v96:usize = const() {"value":98304}
  v97:u8 = const() {"value":0}
  _ = buffer.fill_range(v87,v95,v96,v97)
  v100:usize = const() {"value":2031616}
  v101:usize = const() {"value":65536}
  _ = buffer.fill_range(v87,v100,v101,v97)
  v104:usize = const() {"value":2997248}
  v105:usize = const() {"value":4096}
  _ = buffer.fill_range(v87,v104,v105,v97)
  v106:u64 = const() {"value":1}
  v107:u64 = call(v85,v87,v106) {"function":"f2"}
  v108:u64 = const() {"value":40}
  v109:u64 = call(v87,v108) {"function":"f39"}
  v110:bool = compare.ne(v109,v91)
  branch v110 b8(v85,v86,v87) b9(v85,v86,v87,v88,v89,v107)
block b8(v111:readbuf,v112:mutbuf,v113:mutbuf)
  v123:u64 = const() {"value":0}
  ret(v123)
block b9(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64)
  v124:u64 = const() {"value":7}
  v125:u64 = const() {"value":3}
  v126:u64 = int.mul.wrap(v122,v125)
  v127:u64 = int.add.wrap(v124,v126)
  v128:u64 = call(v119,v127) {"function":"f44"}
  v129:u64 = const() {"value":45}
  v130:u64 = call(v117,v119,v129) {"function":"f27"}
  v131:u64 = call(v119) {"function":"f28"}
  v132:u64 = const() {"value":62}
  v133:u64 = call(v117,v119,v132) {"function":"f27"}
  v134:u64 = const() {"value":40}
  v135:u64 = call(v117,v119,v134) {"function":"f27"}
  v136:u64 = call(v117,v119) {"function":"f93"}
  v138:usize = const() {"value":48}
  v139:u8 = buffer.load(v119,v138)
  v140:u64 = int.cast(v139) {"mode":"wrap"}
  v141:u64 = const() {"value":0}
  v142:bool = compare.eq(v140,v141)
  branch v142 b10(v117,v118,v119,v120,v121,v122,v136) b12(v117,v118,v119,v120,v121,v122,v136)
block b10(v143:readbuf,v144:mutbuf,v145:mutbuf,v146:u64,v147:u64,v148:u64,v149:u64)
  v157:u64 = const() {"value":24}
  v158:u64 = int.add.wrap(v147,v157)
  v159:u64 = call(v145,v158,v148) {"function":"f36"}
  v160:u64 = const() {"value":32}
  v161:u64 = int.add.wrap(v147,v160)
  v162:u64 = call(v145,v161,v149) {"function":"f36"}
  jump b12(v143,v144,v145,v146,v147,v148,v149)
block b12(v163:readbuf,v164:mutbuf,v165:mutbuf,v166:u64,v167:u64,v168:u64,v169:u64)
  v170:u64 = call(v165) {"function":"f29"}
  v171:u64 = const() {"value":304}
  v172:u64 = call(v163,v165,v171) {"function":"f27"}
  v173:u64 = call(v165) {"function":"f28"}
  v174:u64 = const() {"value":40}
  v175:u64 = call(v163,v165,v174) {"function":"f27"}
  v176:u64 = call(v163,v165) {"function":"f90"}
  v178:usize = const() {"value":48}
  v179:u8 = buffer.load(v165,v178)
  v180:u64 = int.cast(v179) {"mode":"wrap"}
  v181:u64 = const() {"value":0}
  v182:bool = compare.eq(v180,v181)
  branch v182 b13(v163,v164,v165,v166,v167,v168,v169,v176) b15(v163,v164,v165,v166,v167,v168,v169)
block b13(v183:readbuf,v184:mutbuf,v185:mutbuf,v186:u64,v187:u64,v188:u64,v189:u64,v190:u64)
  v199:u64 = const() {"value":176}
  v200:u64 = int.add.wrap(v187,v199)
  v201:u64 = call(v185,v200,v190) {"function":"f36"}
  jump b15(v183,v184,v185,v186,v187,v188,v189)
block b15(v202:readbuf,v203:mutbuf,v204:mutbuf,v205:u64,v206:u64,v207:u64,v208:u64)
  v210:u64 = call(v204) {"function":"f29"}
  v211:u64 = const() {"value":308}
  v212:u64 = call(v202,v204,v211) {"function":"f27"}
  v213:u64 = call(v204) {"function":"f28"}
  v214:u64 = const() {"value":40}
  v215:u64 = call(v202,v204,v214) {"function":"f27"}
  v216:u64 = call(v204) {"function":"f28"}
  v217:u64 = call(v202,v204) {"function":"f119"}
  v218:u64 = const() {"value":258}
  v219:u64 = call(v202,v204,v218) {"function":"f27"}
  v221:usize = const() {"value":48}
  v222:u8 = buffer.load(v204,v221)
  v223:u64 = int.cast(v222) {"mode":"wrap"}
  v224:u64 = const() {"value":0}
  v225:bool = compare.eq(v223,v224)
  branch v225 b16(v202,v203,v204,v205,v206,v207,v208,v219) b17(v202,v203,v204,v205,v206,v207,v208,v219)
block b16(v226:readbuf,v227:mutbuf,v228:mutbuf,v229:u64,v230:u64,v231:u64,v232:u64,v234:u64)
  v244:u64 = const() {"value":264}
  v245:u64 = int.add.wrap(v230,v244)
  v246:u64 = call(v228,v245,v234) {"function":"f36"}
  jump b18(v226,v227,v228,v229,v230,v231,v232)
block b17(v235:readbuf,v236:mutbuf,v237:mutbuf,v238:u64,v239:u64,v240:u64,v241:u64,v243:u64)
  v247:u64 = const() {"value":264}
  v248:u64 = int.add.wrap(v239,v247)
  v249:u64 = call(v237,v248) {"function":"f37"}
  v250:bool = compare.ne(v243,v249)
  v251:u64 = const() {"value":4}
  v252:u64 = call(v250,v237,v251) {"function":"f110"}
  jump b18(v235,v236,v237,v238,v239,v240,v241)
block b18(v253:readbuf,v254:mutbuf,v255:mutbuf,v256:u64,v257:u64,v258:u64,v259:u64)
  v262:u64 = call(v255) {"function":"f28"}
  v263:u64 = const() {"value":41}
  v264:u64 = call(v253,v255,v263) {"function":"f27"}
  v265:u64 = call(v253,v255) {"function":"f103"}
  v266:u64 = const() {"value":10}
  v267:u64 = call(v253,v255,v266) {"function":"f27"}
  v268:u64 = const() {"value":0}
  v269:bool = compare.eq(v256,v268)
  branch v269 b19(v253,v254,v255,v257,v258,v259) b20(v253,v254,v255,v257,v258,v259,v269)
block b19(v270:readbuf,v271:mutbuf,v272:mutbuf,v274:u64,v275:u64,v276:u64)
  v290:u64 = const() {"value":640}
  v291:u64 = call(v272,v290) {"function":"f37"}
  v292:u64 = const() {"value":0}
  v293:bool = compare.eq(v291,v292)
  jump b20(v270,v271,v272,v274,v275,v276,v293)
block b20(v280:readbuf,v281:mutbuf,v282:mutbuf,v284:u64,v285:u64,v286:u64,v289:bool)
  branch v289 b21(v280,v281,v282,v284,v285,v286) b31(v280,v281,v282,v284)
block b21(v294:readbuf,v295:mutbuf,v296:mutbuf,v298:u64,v299:u64,v300:u64)
  v312:u64 = const() {"value":3}
  v313:bool = compare.ne(v299,v312)
  branch v313 b24(v294,v295,v296,v298,v313) b23(v294,v295,v296,v298,v300)
block b23(v314:readbuf,v315:mutbuf,v316:mutbuf,v318:u64,v320:u64)
  v334:u64 = const() {"value":3}
  v335:bool = compare.ne(v320,v334)
  jump b24(v314,v315,v316,v318,v335)
block b24(v324:readbuf,v325:mutbuf,v326:mutbuf,v328:u64,v333:bool)
  branch v333 b26(v324,v325,v326,v328,v333) b25(v324,v325,v326,v328)
block b25(v336:readbuf,v337:mutbuf,v338:mutbuf,v340:u64)
  v356:u64 = const() {"value":184}
  v357:u64 = int.add.wrap(v340,v356)
  v358:u64 = call(v338,v357) {"function":"f37"}
  v359:u64 = const() {"value":1}
  v360:bool = compare.ne(v358,v359)
  jump b26(v336,v337,v338,v340,v360)
block b26(v346:readbuf,v347:mutbuf,v348:mutbuf,v350:u64,v355:bool)
  v361:u64 = const() {"value":5}
  v362:u64 = call(v355,v348,v361) {"function":"f110"}
  v363:u64 = const() {"value":48}
  v364:u64 = int.add.wrap(v350,v363)
  v365:u64 = call(v348,v364) {"function":"f37"}
  v366:u64 = const() {"value":6}
  v367:bool = compare.ne(v365,v366)
  branch v367 b28(v346,v347,v348,v350,v367) b27(v346,v347,v348,v350)
block b27(v368:readbuf,v369:mutbuf,v370:mutbuf,v372:u64)
  v388:u64 = const() {"value":56}
  v389:u64 = int.add.wrap(v372,v388)
  v390:u64 = call(v370,v389) {"function":"f37"}
  v391:u64 = const() {"value":7}
  v392:bool = compare.ne(v390,v391)
  jump b28(v368,v369,v370,v372,v392)
block b28(v378:readbuf,v379:mutbuf,v380:mutbuf,v382:u64,v387:bool)
  branch v387 b30(v378,v379,v380,v382,v387) b29(v378,v379,v380,v382)
block b29(v393:readbuf,v394:mutbuf,v395:mutbuf,v397:u64)
  v413:u64 = const() {"value":64}
  v414:u64 = int.add.wrap(v397,v413)
  v415:u64 = call(v395,v414) {"function":"f37"}
  v416:u64 = const() {"value":7}
  v417:bool = compare.ne(v415,v416)
  jump b30(v393,v394,v395,v397,v417)
block b30(v403:readbuf,v404:mutbuf,v405:mutbuf,v407:u64,v412:bool)
  v418:u64 = const() {"value":5}
  v419:u64 = call(v412,v405,v418) {"function":"f110"}
  jump b31(v403,v404,v405,v407)
block b31(v420:readbuf,v421:mutbuf,v422:mutbuf,v424:u64)
  v429:u64 = const() {"value":96}
  v430:u64 = const() {"value":0}
  v431:u64 = call(v422,v429,v430) {"function":"f38"}
  v432:u64 = const() {"value":1032}
  v433:u64 = call(v422,v432) {"function":"f37"}
  v434:u64 = const() {"value":1}
  v435:bool = compare.eq(v433,v434)
  branch v435 b32(v420,v421,v422,v424) b34(v420,v421,v422,v424)
block b32(v436:readbuf,v437:mutbuf,v438:mutbuf,v440:u64)
  v454:u64 = const() {"value":8}
  v455:u64 = call(v438,v454) {"function":"f91"}
  jump b34(v436,v437,v438,v440)
block b34(v456:readbuf,v457:mutbuf,v458:mutbuf,v460:u64)
  v465:u64 = call(v457,v458) {"function":"f14"}
  jump b35(v456,v457,v458,v460)
block b35(v466:readbuf,v467:mutbuf,v468:mutbuf,v470:u64)
  v475:u64 = const() {"value":8}
  v476:u64 = call(v468,v475) {"function":"f39"}
  v477:u64 = const() {"value":309}
  v478:bool = compare.eq(v476,v477)
  branch v478 b36(v466,v467,v468,v470) b37(v466,v467,v468,v470,v478)
block b36(v479:readbuf,v480:mutbuf,v481:mutbuf,v483:u64)
  v499:u64 = const() {"value":40}
  v500:u64 = call(v481,v499) {"function":"f39"}
  v501:u64 = const() {"value":0}
  v502:bool = compare.eq(v500,v501)
  jump b37(v479,v480,v481,v483,v502)
block b37(v489:readbuf,v490:mutbuf,v491:mutbuf,v493:u64,v498:bool)
  branch v498 b38(v489,v490,v491,v493) b39(v489,v490,v491,v493)
block b38(v503:readbuf,v504:mutbuf,v505:mutbuf,v507:u64)
  v521:u64 = call(v503,v504,v505) {"function":"f3"}
  jump b35(v503,v504,v505,v507)
block b39(v512:readbuf,v513:mutbuf,v514:mutbuf,v516:u64)
  v522:u64 = const() {"value":310}
  v523:u64 = call(v512,v514,v522) {"function":"f27"}
  v524:u64 = const() {"value":10}
  v525:u64 = call(v512,v514,v524) {"function":"f27"}
  v526:u64 = const() {"value":96}
  v527:u64 = call(v514,v526) {"function":"f39"}
  v528:u64 = const() {"value":0}
  v529:bool = compare.eq(v527,v528)
  v530:u64 = const() {"value":6}
  v531:u64 = call(v529,v514,v530) {"function":"f110"}
  v533:usize = const() {"value":48}
  v534:u8 = buffer.load(v514,v533)
  v535:u64 = int.cast(v534) {"mode":"wrap"}
  v536:bool = compare.eq(v535,v528)
  branch v536 b40(v512,v513,v514,v516) b47(v512,v513,v514)
block b40(v537:readbuf,v538:mutbuf,v539:mutbuf,v541:u64)
  v555:u64 = const() {"value":16}
  v556:u64 = int.add.wrap(v541,v555)
  v557:u64 = const() {"value":96}
  v558:u64 = call(v539,v557) {"function":"f39"}
  v559:u64 = call(v539,v556,v558) {"function":"f36"}
  v560:u64 = const() {"value":40}
  v561:u64 = call(v539,v560) {"function":"f39"}
  v562:u64 = const() {"value":0}
  v563:bool = compare.eq(v561,v562)
  branch v563 b42(v537,v538,v539) b43(v537,v538,v539,v563)
block b42(v564:readbuf,v565:mutbuf,v566:mutbuf)
  v585:usize = const() {"value":432}
  v586:u8 = buffer.load(v566,v585)
  v587:u64 = int.cast(v586) {"mode":"wrap"}
  v588:u64 = const() {"value":0}
  v589:bool = compare.eq(v587,v588)
  jump b43(v564,v565,v566,v589)
block b43(v574:readbuf,v575:mutbuf,v576:mutbuf,v583:bool)
  branch v583 b44(v574,v575,v576) b47(v574,v575,v576)
block b44(v590:readbuf,v591:mutbuf,v592:mutbuf)
  v608:u64 = call(v590,v591,v592) {"function":"f11"}
  jump b47(v590,v591,v592)
block b47(v618:readbuf,v619:mutbuf,v620:mutbuf)
  v627:u64 = const() {"value":0}
  ret(v627)
end
fn f2(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":40}
  v4:u64 = call(v0,v1,v3) {"function":"f27"}
  v5:u64 = const() {"value":0}
  v6:u64 = const() {"value":4096}
  v8:usize = const() {"value":72}
  v9:u8 = buffer.load(v1,v8)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:u64 = const() {"value":320}
  v12:u64 = int.mul.wrap(v10,v11)
  v13:u64 = int.add.wrap(v6,v12)
  jump b1(v0,v1,v2,v5,v13)
block b1(v14:readbuf,v15:mutbuf,v16:u64,v17:u64,v20:u64)
  v21:u64 = const() {"value":8}
  v22:u64 = call(v15,v21) {"function":"f39"}
  v23:u64 = const() {"value":41}
  v24:bool = compare.ne(v22,v23)
  branch v24 b2(v14,v15,v16,v17,v20) b3(v14,v15,v16,v17,v20,v24)
block b2(v25:readbuf,v26:mutbuf,v27:u64,v28:u64,v31:u64)
  v41:u64 = const() {"value":40}
  v42:u64 = call(v26,v41) {"function":"f39"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  jump b3(v25,v26,v27,v28,v31,v44)
block b3(v33:readbuf,v34:mutbuf,v35:u64,v36:u64,v39:u64,v40:bool)
  branch v40 b4(v33,v34,v35,v36,v39) b5(v33,v34,v36)
block b4(v45:readbuf,v46:mutbuf,v47:u64,v48:u64,v51:u64)
  v59:u64 = const() {"value":256}
  v60:u64 = call(v45,v46,v59) {"function":"f27"}
  v61:u64 = const() {"value":58}
  v62:u64 = call(v45,v46,v61) {"function":"f27"}
  v63:u64 = call(v45,v46) {"function":"f10"}
  v65:bool = call(v46,v47,v48,v63,v51) {"function":"parameter_limit"}
  branch v65 b6(v45,v46) b7(v45,v46,v47,v48,v60,v63,v51)
block b5(v52:readbuf,v53:mutbuf,v55:u64)
  v295:u64 = const() {"value":41}
  v296:u64 = call(v52,v53,v295) {"function":"f27"}
  ret(v55)
block b6(v66:readbuf,v67:mutbuf)
  v80:u64 = const() {"value":7}
  v81:u64 = call(v67,v80) {"function":"f35"}
  ret(v81)
block b7(v73:readbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64)
  v82:u64 = const() {"value":1}
  v83:bool = compare.eq(v75,v82)
  branch v83 b8(v73,v74,v75,v76,v77,v78,v79) b9(v73,v74,v75,v76,v77,v78,v79)
block b8(v84:readbuf,v85:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64)
  v98:bool = compare.ne(v88,v87)
  v99:u64 = const() {"value":8}
  v100:u64 = call(v98,v85,v99) {"function":"f110"}
  v102:usize = const() {"value":48}
  v103:u8 = buffer.load(v85,v102)
  v104:u64 = int.cast(v103) {"mode":"wrap"}
  v105:u64 = const() {"value":0}
  v106:bool = compare.eq(v104,v105)
  branch v106 b10(v84,v85,v86,v87,v89,v90) b23(v84,v85,v86,v87,v90)
block b9(v91:readbuf,v92:mutbuf,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64)
  v134:u64 = call(v92,v95,v96) {"function":"f8"}
  v135:u64 = const() {"value":40}
  v136:u64 = call(v92,v135) {"function":"f39"}
  v137:u64 = const() {"value":0}
  v138:bool = compare.ne(v136,v137)
  branch v138 b13(v91,v92) b14(v91,v92,v93,v94,v95,v96,v97)
block b10(v107:readbuf,v108:mutbuf,v109:u64,v110:u64,v112:u64,v113:u64)
  v125:u64 = call(v113,v110) {"function":"param_type_at"}
  v126:u64 = call(v108,v125,v112) {"function":"f36"}
  jump b23(v107,v108,v109,v110,v113)
block b13(v139:readbuf,v140:mutbuf)
  v153:u64 = const() {"value":0}
  ret(v153)
block b14(v146:readbuf,v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v155:usize = const() {"value":48}
  v156:u8 = buffer.load(v147,v155)
  v157:u64 = int.cast(v156) {"mode":"wrap"}
  v158:u64 = const() {"value":0}
  v159:bool = compare.eq(v157,v158)
  branch v159 b15(v146,v147,v148,v149,v150,v151,v152) b17(v146,v147,v148,v149,v150,v151,v152)
block b15(v160:readbuf,v161:mutbuf,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64)
  v174:u64 = const() {"value":1048576}
  v175:u64 = const() {"value":88}
  v176:u64 = call(v161,v175) {"function":"f39"}
  v177:u64 = const() {"value":320}
  v178:u64 = int.mul.wrap(v176,v177)
  v179:u64 = int.add.wrap(v174,v178)
  v184:u64 = call(v179,v163) {"function":"slot_address"}
  v185:u64 = call(v161,v184,v164) {"function":"f36"}
  fieldshift:u64 = const() {"value":8}
  v191:u64 = int.add.wrap(v184,fieldshift)
  v192:u64 = call(v161,v191,v165) {"function":"f36"}
  jump b17(v160,v161,v162,v163,v164,v165,v166)
block b17(v193:readbuf,v194:mutbuf,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64)
  v200:u64 = const() {"value":96}
  v201:u64 = call(v194,v200) {"function":"f39"}
  v202:u64 = const() {"value":264}
  v203:u64 = int.add.wrap(v199,v202)
  v204:u64 = call(v194,v203) {"function":"f37"}
  v205:bool = compare.eq(v201,v204)
  branch v205 b18(v193,v194,v195,v196,v197,v198,v199) b23(v193,v194,v195,v196,v199)
block b18(v206:readbuf,v207:mutbuf,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64)
  v220:bool = compare.ne(v210,v209)
  branch v220 b21(v206,v207,v208,v209,v212,v220) b20(v206,v207,v208,v209,v211,v212)
block b20(v221:readbuf,v222:mutbuf,v223:u64,v224:u64,v226:u64,v227:u64)
  v241:u64 = call(v227,v224) {"function":"param_type_at"}
  v242:u64 = call(v222,v241) {"function":"f37"}
  v243:bool = compare.ne(v226,v242)
  jump b21(v221,v222,v223,v224,v227,v243)
block b21(v229:readbuf,v230:mutbuf,v231:u64,v232:u64,v235:u64,v236:bool)
  v244:u64 = const() {"value":9}
  v245:u64 = call(v236,v230,v244) {"function":"f110"}
  jump b23(v229,v230,v231,v232,v235)
block b23(v253:readbuf,v254:mutbuf,v255:u64,v256:u64,v259:u64)
  v260:u64 = const() {"value":1}
  v261:u64 = int.add.wrap(v256,v260)
  v262:u64 = const() {"value":8}
  v263:u64 = call(v254,v262) {"function":"f39"}
  v264:u64 = const() {"value":41}
  v265:bool = compare.ne(v263,v264)
  branch v265 b24(v253,v254,v255,v261,v259) b1(v253,v254,v255,v261,v259)
block b24(v266:readbuf,v267:mutbuf,v268:u64,v269:u64,v272:u64)
  v280:u64 = const() {"value":44}
  v281:u64 = call(v266,v267,v280) {"function":"f27"}
  v282:u64 = const() {"value":8}
  v283:u64 = call(v267,v282) {"function":"f39"}
  v284:u64 = const() {"value":41}
  v285:bool = compare.eq(v283,v284)
  v286:u64 = const() {"value":10}
  v287:u64 = call(v285,v267,v286) {"function":"f110"}
  jump b1(v266,v267,v268,v269,v272)
end
fn f3(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":1040560}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v2,v3,v4) {"function":"f36"}
  v6:u64 = const() {"value":256}
  v7:u64 = call(v2,v6,v4) {"function":"f36"}
  v8:u64 = const() {"value":24}
  v9:u64 = call(v2,v8) {"function":"f39"}
  v10:u64 = const() {"value":309}
  v11:u64 = call(v0,v2,v10) {"function":"f27"}
  v12:u64 = call(v2) {"function":"f29"}
  v13:u64 = const() {"value":258}
  v14:u64 = call(v0,v2,v13) {"function":"f27"}
  v15:u64 = call(v2) {"function":"f28"}
  v16:u64 = const() {"value":96}
  v17:u64 = call(v2,v16) {"function":"f39"}
  v18:bool = compare.ne(v14,v17)
  branch v18 b2(v0,v1,v2,v9,v14,v18) b1(v0,v1,v2,v9,v14)
block b1(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64,v23:u64)
  v31:u64 = const() {"value":256}
  v32:bool = compare.ge(v23,v31)
  jump b2(v19,v20,v21,v22,v23,v32)
block b2(v25:readbuf,v26:mutbuf,v27:mutbuf,v28:u64,v29:u64,v30:bool)
  branch v30 b4(v25,v26,v27,v28,v29,v30) b3(v25,v26,v27,v28,v29)
block b3(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:u64)
  v45:u64 = const() {"value":80}
  v46:u64 = call(v35,v45) {"function":"f39"}
  v47:u64 = const() {"value":3072}
  v48:bool = compare.ge(v46,v47)
  jump b4(v33,v34,v35,v36,v37,v48)
block b4(v39:readbuf,v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:bool)
  branch v44 b5(v39,v40,v41) b6(v39,v40,v41,v42,v43)
block b5(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v59:u64 = const() {"value":11}
  v60:u64 = call(v51,v59) {"function":"f35"}
  ret(v60)
block b6(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64)
  v61:u64 = const() {"value":88}
  v62:u64 = const() {"value":80}
  v63:u64 = call(v56,v62) {"function":"f39"}
  v64:u64 = call(v56,v61,v63) {"function":"f38"}
  v65:u64 = call(v56,v62) {"function":"f39"}
  v66:u64 = const() {"value":1}
  v67:u64 = int.add.wrap(v65,v66)
  v68:u64 = call(v56,v62,v67) {"function":"f38"}
  v69:u64 = const() {"value":1048576}
  v70:u64 = call(v56,v61) {"function":"f39"}
  v71:u64 = const() {"value":320}
  v72:u64 = int.mul.wrap(v70,v71)
  v73:u64 = int.add.wrap(v69,v72)
  v75:usize = const() {"value":48}
  v76:u8 = buffer.load(v56,v75)
  v77:u64 = int.cast(v76) {"mode":"wrap"}
  v78:u64 = const() {"value":0}
  v79:bool = compare.eq(v77,v78)
  branch v79 b7(v54,v55,v56,v57,v58,v73) b9(v54,v55,v56,v58,v73)
block b7(v80:readbuf,v81:mutbuf,v82:mutbuf,v83:u64,v84:u64,v85:u64)
  v92:u64 = call(v82,v85,v83) {"function":"f36"}
  v93:u64 = const() {"value":16}
  v94:u64 = int.add.wrap(v85,v93)
  v96:usize = const() {"value":72}
  v97:u8 = buffer.load(v82,v96)
  v98:u64 = int.cast(v97) {"mode":"wrap"}
  v99:u64 = call(v82,v94,v98) {"function":"f36"}
  v100:u64 = const() {"value":24}
  v101:u64 = int.add.wrap(v85,v100)
  v102:u64 = const() {"value":0}
  v103:u64 = call(v82,v101,v102) {"function":"f36"}
  v104:u64 = const() {"value":288}
  v105:u64 = int.add.wrap(v85,v104)
  v106:u64 = const() {"value":18446744073709551615}
  v107:u64 = call(v82,v105,v106) {"function":"f36"}
  v108:u64 = const() {"value":296}
  v109:u64 = int.add.wrap(v85,v108)
  v110:u64 = call(v82,v109,v106) {"function":"f36"}
  jump b9(v80,v81,v82,v84,v85)
block b9(v111:readbuf,v112:mutbuf,v113:mutbuf,v115:u64,v116:u64)
  v118:usize = const() {"value":48}
  v119:u8 = buffer.load(v113,v118)
  v120:u64 = int.cast(v119) {"mode":"wrap"}
  v121:u64 = const() {"value":0}
  v122:bool = compare.gt(v120,v121)
  branch v122 b10(v111,v112,v113,v115,v116) b12(v111,v112,v113,v115,v116)
block b10(v123:readbuf,v124:mutbuf,v125:mutbuf,v127:u64,v128:u64)
  v135:u64 = const() {"value":56}
  v136:u64 = call(v125,v135) {"function":"f39"}
  v137:u64 = call(v125,v128,v136) {"function":"f36"}
  jump b12(v123,v124,v125,v127,v128)
block b12(v138:readbuf,v139:mutbuf,v140:mutbuf,v142:u64,v143:u64)
  v144:u64 = const() {"value":0}
  v145:u64 = call(v138,v140,v144) {"function":"f2"}
  v146:u64 = const() {"value":4}
  v147:u64 = const() {"value":3}
  v148:u64 = int.mul.wrap(v145,v147)
  v149:u64 = int.add.wrap(v146,v148)
  v150:u64 = call(v140,v149) {"function":"f44"}
  v152:usize = const() {"value":48}
  v153:u8 = buffer.load(v140,v152)
  v154:u64 = int.cast(v153) {"mode":"wrap"}
  v155:bool = compare.eq(v154,v144)
  branch v155 b13(v138,v139,v140,v142,v143,v145) b15(v138,v139,v140,v142,v143,v145)
block b13(v156:readbuf,v157:mutbuf,v158:mutbuf,v160:u64,v161:u64,v162:u64)
  v170:u64 = const() {"value":8}
  v171:u64 = int.add.wrap(v161,v170)
  v172:u64 = call(v158,v171,v162) {"function":"f36"}
  jump b15(v156,v157,v158,v160,v161,v162)
block b15(v173:readbuf,v174:mutbuf,v175:mutbuf,v177:u64,v178:u64,v179:u64)
  v180:u64 = const() {"value":4096}
  v182:usize = const() {"value":72}
  v183:u8 = buffer.load(v175,v182)
  v184:u64 = int.cast(v183) {"mode":"wrap"}
  v185:u64 = const() {"value":320}
  v186:u64 = int.mul.wrap(v184,v185)
  v187:u64 = int.add.wrap(v180,v186)
  v188:u64 = const() {"value":264}
  v189:u64 = int.add.wrap(v187,v188)
  v190:u64 = call(v175,v189) {"function":"f37"}
  v191:bool = compare.eq(v177,v190)
  branch v191 b16(v173,v174,v175,v177,v178,v179) b18(v173,v174,v175,v177,v178,v179)
block b16(v192:readbuf,v193:mutbuf,v194:mutbuf,v196:u64,v197:u64,v198:u64)
  v206:u64 = const() {"value":4096}
  v208:usize = const() {"value":72}
  v209:u8 = buffer.load(v194,v208)
  v210:u64 = int.cast(v209) {"mode":"wrap"}
  v211:u64 = const() {"value":320}
  v212:u64 = int.mul.wrap(v210,v211)
  v213:u64 = int.add.wrap(v206,v212)
  v214:u64 = const() {"value":24}
  v215:u64 = int.add.wrap(v213,v214)
  v216:u64 = call(v194,v215) {"function":"f37"}
  v217:bool = compare.ne(v198,v216)
  v218:u64 = const() {"value":12}
  v219:u64 = call(v217,v194,v218) {"function":"f110"}
  jump b18(v192,v193,v194,v196,v197,v198)
block b18(v220:readbuf,v221:mutbuf,v222:mutbuf,v224:u64,v225:u64,v226:u64)
  v227:u64 = const() {"value":40}
  v228:u64 = call(v222,v227) {"function":"f39"}
  v229:u64 = const() {"value":0}
  v230:bool = compare.ne(v228,v229)
  branch v230 b19(v220,v221,v222) b20(v220,v221,v222,v224,v225,v226)
block b19(v231:readbuf,v232:mutbuf,v233:mutbuf)
  v245:u64 = const() {"value":0}
  ret(v245)
block b20(v238:readbuf,v239:mutbuf,v240:mutbuf,v242:u64,v243:u64,v244:u64)
  resources:u64 = call(v244) {"function":"graph_count"}
  v246:u64 = call(v240,v243,resources,v242) {"function":"f59"}
  v247:u64 = const() {"value":96}
  v248:u64 = const() {"value":1}
  v249:u64 = int.add.wrap(v242,v248)
  v250:u64 = call(v240,v247,v249) {"function":"f38"}
  v251:u64 = const() {"value":10}
  v252:u64 = call(v238,v240,v251) {"function":"f27"}
  jump b21(v238,v239,v240)
block b21(v253:readbuf,v254:mutbuf,v255:mutbuf)
  v260:u64 = const() {"value":40}
  v261:u64 = call(v255,v260) {"function":"f39"}
  v262:u64 = const() {"value":0}
  v263:bool = compare.eq(v261,v262)
  branch v263 b22(v253,v254,v255) b23(v253,v254,v255,v263)
block b22(v264:readbuf,v265:mutbuf,v266:mutbuf)
  v280:u64 = call(v264,v266) {"function":"f117"}
  v281:u64 = const() {"value":0}
  v282:bool = compare.ne(v280,v281)
  jump b23(v264,v265,v266,v282)
block b23(v272:readbuf,v273:mutbuf,v274:mutbuf,v279:bool)
  branch v279 b24(v272,v273,v274) b25(v272,v273,v274)
block b24(v283:readbuf,v284:mutbuf,v285:mutbuf)
  v297:u64 = call(v283,v284,v285) {"function":"f6"}
  jump b21(v283,v284,v285)
block b25(v290:readbuf,v291:mutbuf,v292:mutbuf)
  v298:u64 = const() {"value":8}
  v299:u64 = call(v292,v298) {"function":"f39"}
  v300:u64 = const() {"value":311}
  v301:bool = compare.eq(v299,v300)
  branch v301 b26(v290,v291,v292) b27(v290,v291,v292)
block b26(v302:readbuf,v303:mutbuf,v304:mutbuf)
  v316:u64 = call(v302,v304) {"function":"f30"}
  v317:u64 = call(v304) {"function":"f28"}
  v318:u64 = call(v302,v303,v304) {"function":"f94"}
  jump b36(v302,v303,v304)
block b27(v309:readbuf,v310:mutbuf,v311:mutbuf)
  v319:u64 = const() {"value":8}
  v320:u64 = call(v311,v319) {"function":"f39"}
  v321:u64 = const() {"value":307}
  v322:bool = compare.eq(v320,v321)
  branch v322 b28(v309,v310,v311) b29(v309,v310,v311)
block b28(v323:readbuf,v324:mutbuf,v325:mutbuf)
  v337:u64 = call(v323,v324,v325) {"function":"f102"}
  v338:u64 = const() {"value":10}
  v339:u64 = call(v323,v325,v338) {"function":"f27"}
  v340:u64 = const() {"value":0}
  ret(v340)
block b29(v330:readbuf,v331:mutbuf,v332:mutbuf)
  v341:u64 = const() {"value":8}
  v342:u64 = call(v332,v341) {"function":"f39"}
  v343:u64 = const() {"value":312}
  v344:bool = compare.eq(v342,v343)
  branch v344 b30(v330,v331,v332) b31(v330,v331,v332)
block b30(v345:readbuf,v346:mutbuf,v347:mutbuf)
  v359:u64 = call(v345,v347) {"function":"f30"}
  v360:u64 = const() {"value":0}
  v361:u64 = call(v345,v346,v347,v360) {"function":"f5"}
  jump b36(v345,v346,v347)
block b31(v352:readbuf,v353:mutbuf,v354:mutbuf)
  v362:u64 = const() {"value":313}
  v363:u64 = call(v352,v354,v362) {"function":"f27"}
  v364:u64 = const() {"value":1}
  v365:u64 = call(v354,v364) {"function":"f44"}
  v366:u64 = call(v354) {"function":"f29"}
  v367:u64 = const() {"value":256}
  v368:u64 = call(v352,v354,v367) {"function":"f27"}
  v369:u64 = call(v354,v368) {"function":"f9"}
  v370:u64 = const() {"value":5}
  v371:bool = compare.ne(v369,v370)
  v372:u64 = const() {"value":14}
  v373:u64 = call(v371,v354,v372) {"function":"f110"}
  v374:u64 = const() {"value":0}
  v375:u64 = call(v353,v354,v374,v368,v374) {"function":"f17"}
  v376:u64 = const() {"value":567199958344}
  v377:u64 = call(v353,v354,v376,v370) {"function":"f45"}
  v378:u64 = const() {"value":56}
  v379:u64 = call(v354,v378) {"function":"f39"}
  v380:u64 = call(v353,v354,v374) {"function":"f24"}
  v381:u64 = call(v352,v353,v354,v374) {"function":"f5"}
  v383:usize = const() {"value":48}
  v384:u8 = buffer.load(v354,v383)
  v385:u64 = int.cast(v384) {"mode":"wrap"}
  v386:u64 = const() {"value":2}
  v387:bool = compare.eq(v385,v386)
  branch v387 b32(v352,v353,v354,v379) b34(v352,v353,v354)
block b32(v388:readbuf,v389:mutbuf,v390:mutbuf,v396:u64)
  v406:u64 = const() {"value":56}
  v407:u64 = call(v390,v406) {"function":"f39"}
  v408:u64 = int.sub.wrap(v407,v396)
  v409:u64 = const() {"value":4}
  v410:u64 = int.sub.wrap(v408,v409)
  v411:u64 = call(v389,v396,v410) {"function":"f26"}
  jump b34(v388,v389,v390)
block b34(v412:readbuf,v413:mutbuf,v414:mutbuf)
  v421:u64 = const() {"value":1}
  v422:u64 = call(v412,v413,v414,v421) {"function":"f5"}
  jump b36(v412,v413,v414)
block b36(v430:readbuf,v431:mutbuf,v432:mutbuf)
  v437:u64 = const() {"value":10}
  v438:u64 = call(v430,v432,v437) {"function":"f27"}
  v439:u64 = const() {"value":0}
  ret(v439)
end
fn f4(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":40}
  v4:u64 = call(v0,v1,v3) {"function":"f27"}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v5)
block b1(v6:readbuf,v7:mutbuf,v8:u64,v9:u64)
  v13:u64 = const() {"value":8}
  v14:u64 = call(v7,v13) {"function":"f39"}
  v15:u64 = const() {"value":41}
  v16:bool = compare.ne(v14,v15)
  branch v16 b2(v6,v7,v8,v9) b3(v6,v7,v8,v9,v16)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64)
  v33:u64 = const() {"value":40}
  v34:u64 = call(v18,v33) {"function":"f39"}
  v35:u64 = const() {"value":0}
  v36:bool = compare.eq(v34,v35)
  jump b3(v17,v18,v19,v20,v36)
block b3(v25:readbuf,v26:mutbuf,v27:u64,v28:u64,v32:bool)
  branch v32 b4(v25,v26,v27,v28) b5(v25,v26,v28)
block b4(v37:readbuf,v38:mutbuf,v39:u64,v40:u64)
  v51:u64 = const() {"value":256}
  v52:u64 = call(v37,v38,v51) {"function":"f27"}
  v53:u64 = call(v38,v52) {"function":"f9"}
  v55:bool = call(v38,v39,v40,v53) {"function":"argument_limit"}
  branch v55 b6(v37,v38) b7(v37,v38,v39,v40,v52,v53)
block b5(v44:readbuf,v45:mutbuf,v47:u64)
  v171:u64 = const() {"value":41}
  v172:u64 = call(v44,v45,v171) {"function":"f27"}
  v173:u64 = const() {"value":136}
  v174:u64 = call(v45,v173,v47) {"function":"f38"}
  ret(v47)
block b6(v56:readbuf,v57:mutbuf)
  v70:u64 = const() {"value":15}
  v71:u64 = call(v57,v70) {"function":"f35"}
  ret(v71)
block b7(v63:readbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64)
  v72:u64 = const() {"value":0}
  jump b8(v63,v64,v65,v66,v67,v68,v72)
block b8(v73:readbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64)
  v80:bool = compare.lt(v79,v76)
  branch v80 b9(v73,v74,v75,v76,v77,v78,v79) b10(v73,v74,v75,v76,v77)
block b9(v81:readbuf,v82:mutbuf,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64)
  v95:u64 = const() {"value":569344}
  v96:u64 = const() {"value":8}
  v97:u64 = int.mul.wrap(v87,v96)
  v98:u64 = int.add.wrap(v95,v97)
  v99:u64 = call(v82,v98) {"function":"f37"}
  v100:bool = compare.eq(v85,v99)
  branch v100 b11(v81,v82,v83,v84,v85,v86,v87) b12(v81,v82,v83,v84,v85,v86,v87,v100)
block b10(v88:readbuf,v89:mutbuf,v90:u64,v91:u64,v92:u64)
  v132:u64 = const() {"value":569344}
  v133:u64 = const() {"value":8}
  v134:u64 = int.mul.wrap(v91,v133)
  v135:u64 = int.add.wrap(v132,v134)
  v136:u64 = call(v89,v135,v92) {"function":"f36"}
  v137:u64 = const() {"value":1}
  v138:u64 = int.add.wrap(v91,v137)
  v139:u64 = call(v89,v133) {"function":"f39"}
  v140:u64 = const() {"value":41}
  v141:bool = compare.ne(v139,v140)
  branch v141 b13(v88,v89,v90,v138) b1(v88,v89,v90,v138)
block b11(v101:readbuf,v102:mutbuf,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64)
  v117:u64 = const() {"value":7}
  v118:bool = compare.ge(v106,v117)
  v119:u64 = const() {"value":9}
  v120:bool = compare.le(v106,v119)
  v121:bool = bool.and(v118,v120)
  v122:u64 = const() {"value":1}
  v123:bool = compare.eq(v103,v122)
  v124:u64 = const() {"value":6}
  v125:bool = compare.eq(v106,v124)
  v126:bool = bool.and(v123,v125)
  v127:bool = bool.or(v121,v126)
  jump b12(v101,v102,v103,v104,v105,v106,v107,v127)
block b12(v109:readbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:bool)
  v128:u64 = const() {"value":16}
  callmode:u64 = const() {"value":2}
  mutable:u64 = const() {"value":7}
  callsite:bool = compare.eq(v111,callmode)
  candidate:bool = compare.eq(v114,mutable)
  defer:bool = bool.and(callsite,candidate)
  eager:bool = bool.not(defer)
  invalid:bool = bool.and(v116,eager)
  v129:u64 = call(invalid,v110,v128) {"function":"f110"}
  v130:u64 = const() {"value":1}
  v131:u64 = int.add.wrap(v115,v130)
  jump b8(v109,v110,v111,v112,v113,v114,v131)
block b13(v142:readbuf,v143:mutbuf,v144:u64,v145:u64)
  v156:u64 = const() {"value":44}
  v157:u64 = call(v142,v143,v156) {"function":"f27"}
  v158:u64 = const() {"value":8}
  v159:u64 = call(v143,v158) {"function":"f39"}
  v160:u64 = const() {"value":41}
  v161:bool = compare.eq(v159,v160)
  v162:u64 = const() {"value":17}
  v163:u64 = call(v161,v143,v162) {"function":"f110"}
  jump b1(v142,v143,v144,v145)
end
fn f5(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = call(v2) {"function":"f29"}
  v5:u64 = const() {"value":258}
  v6:u64 = call(v0,v2,v5) {"function":"f27"}
  v7:u64 = call(v2) {"function":"f28"}
  v8:u64 = const() {"value":4096}
  v10:usize = const() {"value":72}
  v11:u8 = buffer.load(v2,v10)
  v12:u64 = int.cast(v11) {"mode":"wrap"}
  v13:u64 = const() {"value":320}
  v14:u64 = int.mul.wrap(v12,v13)
  v15:u64 = int.add.wrap(v8,v14)
  v16:u64 = const() {"value":8}
  v17:u64 = int.add.wrap(v15,v16)
  v18:u64 = call(v2,v17) {"function":"f37"}
  v19:u64 = int.add.wrap(v18,v6)
  v20:u64 = const() {"value":264}
  v21:u64 = int.add.wrap(v15,v20)
  v22:u64 = call(v2,v21) {"function":"f37"}
  v23:bool = compare.eq(v6,v22)
  branch v23 b2(v0,v1,v2,v3,v6,v15,v19,v23) b1(v0,v1,v2,v3,v6,v15,v19)
block b1(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64)
  v40:u64 = const() {"value":256}
  v41:bool = compare.ge(v28,v40)
  jump b2(v24,v25,v26,v27,v28,v29,v30,v41)
block b2(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64,v39:bool)
  branch v39 b4(v32,v33,v34,v35,v36,v37,v38,v39) b3(v32,v33,v34,v35,v36,v37,v38)
block b3(v42:readbuf,v43:mutbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v58:u64 = const() {"value":3072}
  v59:bool = compare.ge(v48,v58)
  jump b4(v42,v43,v44,v45,v46,v47,v48,v59)
block b4(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:bool)
  branch v57 b5(v50,v51,v52) b6(v50,v51,v52,v53,v54,v55,v56)
block b5(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v74:u64 = const() {"value":18}
  v75:u64 = call(v62,v74) {"function":"f35"}
  ret(v75)
block b6(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64)
  v76:u64 = const() {"value":1048576}
  v77:u64 = const() {"value":320}
  v78:u64 = int.mul.wrap(v73,v77)
  v79:u64 = int.add.wrap(v76,v78)
  v80:u64 = const() {"value":1}
  v81:u64 = call(v67,v69,v80) {"function":"f4"}
  resources:u64 = call(v81) {"function":"graph_count"}
  v82:u64 = call(v69,v73,resources) {"function":"f61"}
  v83:u64 = const() {"value":4}
  v84:u64 = int.add.wrap(v83,v81)
  v85:u64 = call(v69,v84) {"function":"f44"}
  v87:usize = const() {"value":48}
  v88:u8 = buffer.load(v69,v87)
  v89:u64 = int.cast(v88) {"mode":"wrap"}
  v90:u64 = const() {"value":0}
  v91:bool = compare.eq(v89,v90)
  branch v91 b7(v67,v68,v69,v70,v73) b8(v67,v68,v69,v71,v72,v73,v79,v81)
block b7(v92:readbuf,v93:mutbuf,v94:mutbuf,v95:u64,v98:u64)
  v110:u64 = const() {"value":1048576}
  v111:u64 = const() {"value":88}
  v112:u64 = call(v94,v111) {"function":"f39"}
  v113:u64 = const() {"value":320}
  v114:u64 = int.mul.wrap(v112,v113)
  v115:u64 = int.add.wrap(v110,v114)
  v116:u64 = const() {"value":288}
  v117:u64 = int.add.wrap(v115,v116)
  v118:u64 = const() {"value":8}
  v119:u64 = int.mul.wrap(v95,v118)
  v120:u64 = int.add.wrap(v117,v119)
  v121:u64 = call(v94,v120,v98) {"function":"f36"}
  jump b22(v92,v93,v94)
block b8(v101:readbuf,v102:mutbuf,v103:mutbuf,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v122:u64 = const() {"value":16}
  v123:u64 = int.add.wrap(v106,v122)
  v124:u64 = call(v103,v123) {"function":"f37"}
  v125:bool = compare.ge(v105,v124)
  branch v125 b10(v101,v102,v103,v107,v108,v109,v125) b9(v101,v102,v103,v107,v108,v109)
block b9(v126:readbuf,v127:mutbuf,v128:mutbuf,v132:u64,v133:u64,v134:u64)
  v146:u64 = const() {"value":8}
  v147:u64 = int.add.wrap(v133,v146)
  v148:u64 = call(v128,v147) {"function":"f37"}
  v149:bool = compare.ne(v134,v148)
  jump b10(v126,v127,v128,v132,v133,v134,v149)
block b10(v136:readbuf,v137:mutbuf,v138:mutbuf,v142:u64,v143:u64,v144:u64,v145:bool)
  branch v145 b11(v136,v137,v138) b12(v136,v137,v138,v142,v143,v144)
block b11(v150:readbuf,v151:mutbuf,v152:mutbuf)
  v168:u64 = const() {"value":19}
  v169:u64 = call(v152,v168) {"function":"f35"}
  ret(v169)
block b12(v159:readbuf,v160:mutbuf,v161:mutbuf,v165:u64,v166:u64,v167:u64)
  v170:u64 = const() {"value":0}
  jump b13(v159,v160,v161,v165,v166,v167,v170)
block b13(v171:readbuf,v172:mutbuf,v173:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64)
  v183:bool = compare.lt(v180,v179)
  branch v183 b14(v171,v172,v173,v177,v178,v179,v180) b15(v171,v172,v173,v177,v178,v179)
block b14(v184:readbuf,v185:mutbuf,v186:mutbuf,v190:u64,v191:u64,v192:u64,v193:u64)
  v208:u64 = const() {"value":569344}
  v209:u64 = const() {"value":8}
  v210:u64 = int.mul.wrap(v193,v209)
  v211:u64 = int.add.wrap(v208,v210)
  v212:u64 = call(v186,v211) {"function":"f37"}
  v213:u64 = call(v186,v212) {"function":"f9"}
  expected:u64 = call(v191,v193) {"function":"slot_address"}
  field:u64 = const() {"value":8}
  v218:u64 = int.add.wrap(expected,field)
  v219:u64 = call(v186,v218) {"function":"f37"}
  v220:bool = compare.ne(v213,v219)
  v221:u64 = const() {"value":20}
  v222:u64 = call(v220,v186,v221) {"function":"f110"}
  v223:u64 = call(v185,v186,v212,v193,v213) {"function":"f16"}
  v224:u64 = const() {"value":1}
  v225:u64 = int.add.wrap(v193,v224)
  jump b13(v184,v185,v186,v190,v191,v192,v225)
block b15(v196:readbuf,v197:mutbuf,v198:mutbuf,v202:u64,v203:u64,v204:u64)
  v226:u64 = const() {"value":0}
  jump b16(v196,v197,v198,v202,v203,v204,v226)
block b16(v227:readbuf,v228:mutbuf,v229:mutbuf,v233:u64,v234:u64,v235:u64,v236:u64)
  v239:bool = compare.lt(v236,v235)
  branch v239 b17(v227,v228,v229,v233,v234,v235,v236) b18(v227,v228,v229,v233)
block b17(v240:readbuf,v241:mutbuf,v242:mutbuf,v246:u64,v247:u64,v248:u64,v249:u64)
  v266:u64 = const() {"value":16}
  v267:u64 = int.mul.wrap(v249,v266)
  v268:u64 = call(v247,v249) {"function":"slot_address"}
  v269:u64 = call(v242,v268) {"function":"f37"}
  delta:u64 = const() {"value":8}
  v272:u64 = int.add.wrap(v268,delta)
  v273:u64 = call(v242,v272) {"function":"f37"}
  v274:u64 = const() {"value":139}
  v275:u64 = const() {"value":0}
  v276:u64 = const() {"value":5}
  v277:u64 = call(v242) {"function":"f15"}
  v278:u64 = int.sub.wrap(v275,v277)
  v279:u64 = int.add.wrap(v278,v267)
  v280:u64 = call(v241,v242,v274,v275,v276,v279) {"function":"f20"}
  v281:u64 = call(v241,v242,v269,v275) {"function":"f18"}
  v282:u64 = const() {"value":6}
  v283:bool = compare.ge(v273,v282)
  v284:u64 = const() {"value":9}
  v285:bool = compare.le(v273,v284)
  v286:bool = bool.and(v283,v285)
  branch v286 b19(v240,v241,v242,v246,v247,v248,v249,v269) b21(v240,v241,v242,v246,v247,v248,v249)
block b18(v252:readbuf,v253:mutbuf,v254:mutbuf,v258:u64)
  v338:u64 = const() {"value":233}
  v339:u64 = call(v253,v254,v338) {"function":"f25"}
  v340:u64 = const() {"value":2}
  v341:u64 = call(v253,v254,v340,v258) {"function":"f21"}
  jump b22(v252,v253,v254)
block b19(v287:readbuf,v288:mutbuf,v289:mutbuf,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64)
  v311:u64 = const() {"value":139}
  v312:u64 = const() {"value":0}
  v313:u64 = const() {"value":5}
  v314:u64 = call(v289) {"function":"f15"}
  v315:u64 = int.sub.wrap(v312,v314)
  v316:u64 = const() {"value":16}
  v317:u64 = int.mul.wrap(v296,v316)
  v318:u64 = int.add.wrap(v315,v317)
  v319:u64 = const() {"value":8}
  v320:u64 = int.add.wrap(v318,v319)
  v321:u64 = call(v288,v289,v311,v312,v313,v320) {"function":"f20"}
  v322:u64 = const() {"value":1}
  v323:u64 = call(v288,v289,v297,v322) {"function":"f18"}
  jump b21(v287,v288,v289,v293,v294,v295,v296)
block b21(v324:readbuf,v325:mutbuf,v326:mutbuf,v330:u64,v331:u64,v332:u64,v333:u64)
  v336:u64 = const() {"value":1}
  v337:u64 = int.add.wrap(v333,v336)
  jump b16(v324,v325,v326,v330,v331,v332,v337)
block b22(v342:readbuf,v343:mutbuf,v344:mutbuf)
  v351:u64 = const() {"value":0}
  ret(v351)
end
fn f6(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":112}
  v4:u64 = call(v2,v3) {"function":"f39"}
  v5:u64 = const() {"value":16384}
  v6:bool = compare.ge(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v13:u64 = const() {"value":54}
  v14:u64 = call(v9,v13) {"function":"f35"}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v15:u64 = const() {"value":112}
  v16:u64 = call(v12,v15) {"function":"f39"}
  v17:u64 = const() {"value":1}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = call(v12,v15,v18) {"function":"f38"}
  v20:u64 = call(v10,v12) {"function":"f68"}
  v21:u64 = const() {"value":296}
  v22:u64 = call(v12,v21) {"function":"f37"}
  v23:u64 = const() {"value":304}
  v24:u64 = call(v12,v23) {"function":"f37"}
  v25:u64 = const() {"value":61}
  v26:u64 = call(v10,v12,v25) {"function":"f27"}
  v27:u64 = const() {"value":8}
  v28:u64 = call(v12,v27) {"function":"f39"}
  first_chain:u64 = const() {"value":382}
  last_chain:u64 = const() {"value":387}
  required:u64 = const() {"value":7}
  lower:bool = compare.ge(v28,first_chain)
  upper:bool = compare.le(v28,last_chain)
  chain_op:bool = bool.and(lower,upper)
  admission:u64 = call(v12,chain_op,required) {"function":"check_version"}
  v29:u64 = call(v28) {"function":"f92"}
  v30:u64 = call(v12,v29) {"function":"f91"}
  v31:u64 = const() {"value":288}
  v32:u64 = call(v12,v31) {"function":"f37"}
  v33:bool = compare.gt(v32,v17)
  v34:u64 = const() {"value":358}
  v35:bool = compare.ne(v28,v34)
  v36:bool = bool.and(v33,v35)
  v37:u64 = const() {"value":379}
  v38:bool = compare.ne(v28,v37)
  v39:bool = bool.and(v36,v38)
  v40:u64 = const() {"value":383}
  v41:bool = compare.ne(v28,v40)
  v42:bool = bool.and(v39,v41)
  v43:u64 = const() {"value":384}
  v44:bool = compare.ne(v28,v43)
  v45:bool = bool.and(v42,v44)
  branch v45 b3(v10,v11,v12) b4(v10,v11,v12,v22,v24,v28)
block b3(v46:readbuf,v47:mutbuf,v48:mutbuf)
  v60:u64 = const() {"value":66}
  v61:u64 = call(v48,v60) {"function":"f35"}
  ret(v61)
block b4(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64,v57:u64,v58:u64)
  v62:u64 = const() {"value":6}
  v63:bool = compare.ge(v57,v62)
  v64:u64 = const() {"value":9}
  v65:bool = compare.le(v57,v64)
  v66:bool = bool.and(v63,v65)
  v67:u64 = const() {"value":374}
  v68:bool = compare.ne(v58,v67)
  v69:bool = bool.and(v66,v68)
  v70:u64 = const() {"value":375}
  v71:bool = compare.ne(v58,v70)
  v72:bool = bool.and(v69,v71)
  v73:u64 = const() {"value":358}
  v74:bool = compare.ne(v58,v73)
  v75:bool = bool.and(v72,v74)
  v76:u64 = const() {"value":378}
  v77:bool = compare.lt(v58,v76)
  v78:u64 = const() {"value":387}
  v79:bool = compare.gt(v58,v78)
  v80:bool = bool.or(v77,v79)
  v81:bool = bool.and(v75,v80)
  v82:u64 = const() {"value":21}
  v83:u64 = call(v81,v55,v82) {"function":"f110"}
  v84:u64 = call(v53,v55) {"function":"f30"}
  v85:u64 = call(v55) {"function":"f28"}
  v86:u64 = const() {"value":0}
  callmode:u64 = const() {"value":2}
  argmode:u64 = select(v74,v86,callmode)
  v87:u64 = call(v53,v55,argmode) {"function":"f4"}
  v88:u64 = const() {"value":5}
  v89:u64 = int.add.wrap(v88,v87)
  v90:u64 = call(v55,v89) {"function":"f44"}
  v91:u64 = const() {"value":288}
  v92:u64 = call(v55,v91) {"function":"f37"}
  v93:u64 = const() {"value":3}
  v94:u64 = int.mul.wrap(v92,v93)
  v95:u64 = call(v55,v94) {"function":"f44"}
  v96:bool = compare.gt(v87,v86)
  branch v96 b5(v53,v54,v55,v56,v57,v58,v86,v87,v86,v86) b7(v53,v54,v55,v56,v57,v58,v86,v87,v86,v86,v86,v86)
block b5(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v106:u64,v108:u64)
  v121:u64 = const() {"value":569344}
  v122:u64 = call(v99,v121) {"function":"f37"}
  v123:u64 = call(v99,v122) {"function":"f9"}
  jump b7(v97,v98,v99,v100,v101,v102,v103,v104,v122,v106,v123,v108)
block b7(v124:readbuf,v125:mutbuf,v126:mutbuf,v127:u64,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64)
  v136:u64 = const() {"value":1}
  v137:bool = compare.gt(v131,v136)
  branch v137 b8(v124,v125,v126,v127,v128,v129,v130,v131,v132,v134) b10(v124,v125,v126,v127,v128,v129,v130,v131,v132,v133,v134,v135)
block b8(v138:readbuf,v139:mutbuf,v140:mutbuf,v141:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64,v148:u64)
  v164:u64 = const() {"value":569352}
  v165:u64 = call(v140,v164) {"function":"f37"}
  v166:u64 = call(v140,v165) {"function":"f9"}
  jump b10(v138,v139,v140,v141,v142,v143,v144,v145,v146,v165,v148,v166)
block b10(v167:readbuf,v168:mutbuf,v169:mutbuf,v170:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64)
  v179:u64 = const() {"value":378}
  v180:bool = compare.ge(v172,v179)
  v181:u64 = const() {"value":387}
  v182:bool = compare.le(v172,v181)
  v183:bool = bool.and(v180,v182)
  branch v183 b11(v167,v168,v169,v170,v172,v174,v175,v177) b12(v167,v168,v169,v170,v171,v172,v173,v174,v175,v176,v177,v178)
block b11(v184:readbuf,v185:mutbuf,v186:mutbuf,v187:u64,v189:u64,v191:u64,v192:u64,v194:u64)
  v208:u64 = call(v185,v186,v189,v191,v192,v194) {"function":"f77"}
  v209:u64 = call(v186) {"function":"f69"}
  v210:u64 = const() {"value":40}
  v211:u64 = call(v186,v210) {"function":"f39"}
  v212:u64 = const() {"value":0}
  v213:bool = compare.ne(v211,v212)
  branch v213 b13(v184,v185,v186) b14(v184,v185,v186,v187,v189,v192)
block b12(v196:readbuf,v197:mutbuf,v198:mutbuf,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64,v207:u64)
  v284:u64 = const() {"value":336}
  v285:bool = compare.eq(v201,v284)
  branch v285 b18(v196,v197,v198,v199,v200,v201,v203,v204) b19(v196,v197,v198,v199,v200,v201,v202,v203,v204,v205,v206,v207)
block b13(v214:readbuf,v215:mutbuf,v216:mutbuf)
  v238:u64 = const() {"value":0}
  ret(v238)
block b14(v226:readbuf,v227:mutbuf,v228:mutbuf,v229:u64,v231:u64,v234:u64)
  v239:u64 = const() {"value":386}
  v240:bool = compare.eq(v231,v239)
  v241:u64 = const() {"value":387}
  v242:bool = compare.eq(v231,v241)
  v243:bool = bool.or(v240,v242)
  branch v243 b15(v226,v227,v228,v229,v234) b17(v226,v227,v228)
block b15(v244:readbuf,v245:mutbuf,v246:mutbuf,v247:u64,v252:u64)
  v268:u64 = call(v246,v247,v252) {"function":"f55"}
  jump b17(v244,v245,v246)
block b17(v269:readbuf,v270:mutbuf,v271:mutbuf)
  v281:u64 = const() {"value":10}
  v282:u64 = call(v269,v271,v281) {"function":"f27"}
  v283:u64 = const() {"value":0}
  ret(v283)
block b18(v286:readbuf,v287:mutbuf,v288:mutbuf,v289:u64,v290:u64,v291:u64,v293:u64,v294:u64)
  v310:u64 = const() {"value":1}
  v311:u64 = call(v288,v310) {"function":"f44"}
  v312:u64 = call(v288) {"function":"f29"}
  v313:u64 = const() {"value":123}
  v314:u64 = call(v286,v288,v313) {"function":"f27"}
  v315:u64 = const() {"value":314}
  v316:u64 = call(v286,v288,v315) {"function":"f27"}
  v317:u64 = const() {"value":58}
  v318:u64 = call(v286,v288,v317) {"function":"f27"}
  v319:u64 = call(v286,v288,v290) {"function":"f100"}
  v320:u64 = const() {"value":125}
  v321:u64 = call(v286,v288,v320) {"function":"f27"}
  v322:u64 = const() {"value":0}
  v323:bool = compare.ne(v293,v322)
  v324:u64 = const() {"value":22}
  v325:u64 = call(v323,v288,v324) {"function":"f110"}
  jump b72(v286,v287,v288,v289,v290,v291,v319,v294)
block b19(v298:readbuf,v299:mutbuf,v300:mutbuf,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64)
  v326:u64 = const() {"value":358}
  v327:bool = compare.eq(v303,v326)
  branch v327 b20(v298,v299,v300,v301,v302,v305) b21(v298,v299,v300,v301,v302,v303,v304,v305,v306,v307,v308,v309)
block b20(v328:readbuf,v329:mutbuf,v330:mutbuf,v331:u64,v332:u64,v335:u64)
  v352:u64 = call(v330,v335) {"function":"f58"}
  v353:u64 = const() {"value":1}
  v354:u64 = call(v330,v353) {"function":"f44"}
  v355:u64 = call(v330) {"function":"f29"}
  v356:u64 = const() {"value":123}
  v357:u64 = call(v328,v330,v356) {"function":"f27"}
  v358:u64 = const() {"value":317}
  v359:u64 = call(v328,v330,v358) {"function":"f27"}
  v360:u64 = const() {"value":58}
  v361:u64 = call(v328,v330,v360) {"function":"f27"}
  v363:usize = const() {"value":32}
  v364:u8 = buffer.load(v330,v363)
  v365:u64 = int.cast(v364) {"mode":"wrap"}
  v366:bool = compare.ne(v365,v353)
  v367:u64 = const() {"value":49}
  v368:u64 = call(v366,v330,v367) {"function":"f110"}
  v369:u64 = const() {"value":0}
  v370:u64 = call(v328,v330,v369) {"function":"f114"}
  v371:u64 = const() {"value":125}
  v372:u64 = call(v328,v330,v371) {"function":"f27"}
  v373:u64 = const() {"value":192}
  v374:bool = compare.ge(v370,v373)
  branch v374 b22(v328,v329,v330,v332,v370,v335) b23(v328,v329,v330,v331,v332,v370,v335)
block b21(v340:readbuf,v341:mutbuf,v342:mutbuf,v343:u64,v344:u64,v345:u64,v346:u64,v347:u64,v348:u64,v349:u64,v350:u64,v351:u64)
  v1094:u64 = const() {"value":354}
  v1095:bool = compare.eq(v345,v1094)
  branch v1095 b60(v340,v341,v342,v343,v344,v345,v346,v347,v348,v350) b61(v340,v341,v342,v343,v344,v345,v346,v347,v348,v349,v350,v351)
block b22(v375:readbuf,v376:mutbuf,v377:mutbuf,v379:u64,v381:u64,v382:u64)
  v399:u64 = const() {"value":23}
  v400:u64 = call(v377,v399) {"function":"f35"}
  jump b35(v375,v376,v377,v379,v381,v382)
block b23(v387:readbuf,v388:mutbuf,v389:mutbuf,v390:u64,v391:u64,v393:u64,v394:u64)
  v402:usize = const() {"value":432}
  v403:u8 = buffer.load(v389,v402)
  v404:u64 = int.cast(v403) {"mode":"wrap"}
  v405:u64 = const() {"value":0}
  v406:bool = compare.eq(v404,v405)
  branch v406 b24(v387,v388,v389,v390,v391,v393,v394) b35(v387,v388,v389,v391,v393,v394)
block b24(v407:readbuf,v408:mutbuf,v409:mutbuf,v410:u64,v411:u64,v413:u64,v414:u64)
  v432:usize = const() {"value":72}
  v433:u8 = buffer.load(v409,v432)
  v434:u64 = int.cast(v433) {"mode":"wrap"}
  v435:bool = compare.eq(v413,v434)
  branch v435 b26(v407,v408,v409,v410,v411,v413,v414) b27(v407,v408,v409,v410,v411,v413,v414,v435)
block b26(v436:readbuf,v437:mutbuf,v438:mutbuf,v439:u64,v440:u64,v442:u64,v443:u64)
  v462:u64 = const() {"value":1032}
  v463:u64 = call(v438,v462) {"function":"f37"}
  v464:u64 = const() {"value":0}
  v465:bool = compare.eq(v463,v464)
  jump b27(v436,v437,v438,v439,v440,v442,v443,v465)
block b27(v449:readbuf,v450:mutbuf,v451:mutbuf,v452:u64,v453:u64,v455:u64,v456:u64,v461:bool)
  branch v461 b28(v449,v450,v451,v452,v453,v455,v456) b29(v449,v450,v451,v453,v455,v456)
block b28(v466:readbuf,v467:mutbuf,v468:mutbuf,v469:u64,v470:u64,v472:u64,v473:u64)
  v490:u64 = const() {"value":256}
  v491:u64 = const() {"value":1}
  v492:u64 = int.add.wrap(v469,v491)
  v493:u64 = call(v468,v490,v492) {"function":"f36"}
  jump b35(v466,v467,v468,v470,v472,v473)
block b29(v478:readbuf,v479:mutbuf,v480:mutbuf,v482:u64,v484:u64,v485:u64)
  v495:usize = const() {"value":48}
  v496:u8 = buffer.load(v480,v495)
  v497:u64 = int.cast(v496) {"mode":"wrap"}
  v498:u64 = const() {"value":0}
  v499:bool = compare.eq(v497,v498)
  branch v499 b30(v478,v479,v480,v482,v484,v485) b35(v478,v479,v480,v482,v484,v485)
block b30(v500:readbuf,v501:mutbuf,v502:mutbuf,v504:u64,v506:u64,v507:u64)
  v524:u64 = const() {"value":2673152}
  v526:usize = const() {"value":72}
  v527:u8 = buffer.load(v502,v526)
  v528:u64 = int.cast(v527) {"mode":"wrap"}
  v529:u64 = const() {"value":192}
  v530:u64 = int.mul.wrap(v528,v529)
  v531:u64 = int.add.wrap(v524,v530)
  v532:u64 = int.add.wrap(v531,v506)
  v534:usize = int.cast(v532) {"mode":"wrap"}
  v535:u8 = const() {"value":1}
  _ = buffer.store(v502,v534,v535)
  jump b35(v500,v501,v502,v504,v506,v507)
block b35(v572:readbuf,v573:mutbuf,v574:mutbuf,v576:u64,v578:u64,v579:u64)
  v585:usize = const() {"value":48}
  v586:u8 = buffer.load(v574,v585)
  v587:u64 = int.cast(v586) {"mode":"wrap"}
  v588:u64 = const() {"value":0}
  v589:bool = compare.gt(v587,v588)
  branch v589 b36(v572,v573,v574,v576,v578,v579) b57(v572,v573,v574,v578,v579)
block b36(v590:readbuf,v591:mutbuf,v592:mutbuf,v594:u64,v596:u64,v597:u64)
  v614:u64 = const() {"value":1024}
  v615:u64 = call(v592,v614) {"function":"f37"}
  v616:bool = compare.ge(v596,v615)
  v617:u64 = const() {"value":23}
  v618:u64 = call(v616,v592,v617) {"function":"f110"}
  v619:u64 = const() {"value":4096}
  v620:u64 = const() {"value":320}
  v621:u64 = int.mul.wrap(v596,v620)
  v622:u64 = int.add.wrap(v619,v621)
  v623:u64 = const() {"value":176}
  v624:u64 = int.add.wrap(v622,v623)
  v625:u64 = call(v592,v624) {"function":"f37"}
  v626:u64 = call(v592,v625) {"function":"f91"}
  v627:u64 = const() {"value":24}
  v628:u64 = int.add.wrap(v622,v627)
  v629:u64 = call(v592,v628) {"function":"f37"}
  v630:bool = compare.ne(v597,v629)
  branch v630 b39(v590,v591,v592,v596,v597,v622,v630) b38(v590,v591,v592,v594,v596,v597,v622)
block b38(v631:readbuf,v632:mutbuf,v633:mutbuf,v635:u64,v637:u64,v638:u64,v643:u64)
  v659:u64 = const() {"value":32}
  v660:u64 = int.add.wrap(v643,v659)
  v661:u64 = call(v633,v660) {"function":"f37"}
  v662:bool = compare.ne(v635,v661)
  jump b39(v631,v632,v633,v637,v638,v643,v662)
block b39(v645:readbuf,v646:mutbuf,v647:mutbuf,v651:u64,v652:u64,v657:u64,v658:bool)
  v663:u64 = const() {"value":24}
  v664:u64 = call(v658,v647,v663) {"function":"f110"}
  v665:u64 = const() {"value":0}
  jump b40(v645,v646,v647,v651,v652,v657,v665)
block b40(v666:readbuf,v667:mutbuf,v668:mutbuf,v672:u64,v673:u64,v678:u64,v679:u64)
  v682:bool = compare.lt(v679,v673)
  branch v682 b41(v666,v667,v668,v672,v673,v678,v679) b42(v666,v667,v668,v672,v673,v678)
block b41(v683:readbuf,v684:mutbuf,v685:mutbuf,v689:u64,v690:u64,v695:u64,v696:u64)
  v715:u64 = const() {"value":569344}
  v716:u64 = const() {"value":8}
  v717:u64 = int.mul.wrap(v696,v716)
  v718:u64 = int.add.wrap(v715,v717)
  v719:u64 = call(v685,v718) {"function":"f37"}
  v720:u64 = call(v685,v719,v695,v690) {"function":"actual_type"}
  v723:u64 = call(v695,v696) {"function":"param_type_at"}
  v724:u64 = call(v685,v723) {"function":"f37"}
  v725:bool = compare.ne(v720,v724)
  v726:u64 = const() {"value":25}
  v727:u64 = call(v725,v685,v726) {"function":"f110"}
  v728:u64 = call(v684,v685,v719,v696,v720) {"function":"f16"}
  v729:u64 = const() {"value":1}
  v730:u64 = int.add.wrap(v696,v729)
  jump b40(v683,v684,v685,v689,v690,v695,v730)
block b42(v699:readbuf,v700:mutbuf,v701:mutbuf,v705:u64,v706:u64,v711:u64)
  v732:usize = const() {"value":72}
  v733:u8 = buffer.load(v701,v732)
  v734:u64 = int.cast(v733) {"mode":"wrap"}
  v735:bool = compare.eq(v705,v734)
  branch v735 b43(v699,v700,v701,v705,v706,v711) b44(v699,v700,v701,v705,v706,v711,v735)
block b43(v736:readbuf,v737:mutbuf,v738:mutbuf,v742:u64,v743:u64,v748:u64)
  v770:u64 = const() {"value":1032}
  v771:u64 = call(v738,v770) {"function":"f37"}
  v772:u64 = const() {"value":0}
  v773:bool = compare.eq(v771,v772)
  jump b44(v736,v737,v738,v742,v743,v748,v773)
block b44(v753:readbuf,v754:mutbuf,v755:mutbuf,v759:u64,v760:u64,v765:u64,v769:bool)
  branch v769 b45(v753,v754,v755,v759,v760,v765) b46(v753,v754,v755,v759,v760)
block b45(v774:readbuf,v775:mutbuf,v776:mutbuf,v780:u64,v781:u64,v786:u64)
  v806:u64 = const() {"value":0}
  jump b47(v774,v775,v776,v780,v781,v786,v806)
block b46(v790:readbuf,v791:mutbuf,v792:mutbuf,v796:u64,v797:u64)
  v949:u64 = const() {"value":141}
  v950:u64 = const() {"value":7}
  v951:u64 = const() {"value":5}
  v952:u64 = const() {"value":0}
  v953:u64 = call(v792) {"function":"f15"}
  v954:u64 = int.sub.wrap(v952,v953)
  v955:u64 = call(v791,v792,v949,v950,v951,v954) {"function":"f20"}
  v956:u64 = const() {"value":6}
  v957:u64 = call(v792) {"function":"f15"}
  v958:u64 = int.sub.wrap(v952,v957)
  v959:u64 = call(v792) {"function":"result_stack"}
  v960:u64 = int.add.wrap(v958,v959)
  v961:u64 = call(v791,v792,v949,v956,v951,v960) {"function":"f20"}
  v962:u64 = const() {"value":1032}
  v963:u64 = call(v792,v962) {"function":"f37"}
  v964:u64 = const() {"value":1}
  v965:bool = compare.eq(v963,v964)
  branch v965 b53(v790,v791,v792,v796,v797) b55(v790,v791,v792,v796,v797)
block b47(v807:readbuf,v808:mutbuf,v809:mutbuf,v813:u64,v814:u64,v819:u64,v820:u64)
  v823:bool = compare.lt(v820,v814)
  branch v823 b48(v807,v808,v809,v813,v814,v819,v820) b49(v807,v808,v809,v813,v814,v819)
block b48(v824:readbuf,v825:mutbuf,v826:mutbuf,v830:u64,v831:u64,v836:u64,v837:u64)
  v856:u64 = const() {"value":139}
  v857:u64 = const() {"value":0}
  v858:u64 = const() {"value":5}
  v859:u64 = call(v826) {"function":"f15"}
  v860:u64 = int.sub.wrap(v857,v859)
  v861:u64 = const() {"value":16}
  v862:u64 = int.mul.wrap(v837,v861)
  v863:u64 = int.add.wrap(v860,v862)
  v864:u64 = call(v825,v826,v856,v857,v858,v863) {"function":"f20"}
  v865:u64 = call(v825,v826,v837,v857) {"function":"f18"}
  v870:u64 = call(v836,v837) {"function":"param_type_at"}
  v871:u64 = call(v826,v870) {"function":"f37"}
  v872:u64 = call(v871) {"function":"f66"}
  v873:u64 = const() {"value":1}
  v874:bool = compare.eq(v872,v873)
  branch v874 b50(v824,v825,v826,v830,v831,v836,v837) b52(v824,v825,v826,v830,v831,v836,v837)
block b49(v840:readbuf,v841:mutbuf,v842:mutbuf,v846:u64,v847:u64,v852:u64)
  v938:u64 = const() {"value":233}
  v939:u64 = call(v841,v842,v938) {"function":"f25"}
  v940:u64 = const() {"value":2}
  v941:u64 = const() {"value":8}
  v942:u64 = int.add.wrap(v852,v941)
  v943:u64 = call(v842,v942) {"function":"f37"}
  v944:u64 = const() {"value":264}
  v945:u64 = int.add.wrap(v852,v944)
  v946:u64 = call(v842,v945) {"function":"f37"}
  v947:u64 = int.add.wrap(v943,v946)
  v948:u64 = call(v841,v842,v940,v947) {"function":"f21"}
  jump b57(v840,v841,v842,v846,v847)
block b50(v875:readbuf,v876:mutbuf,v877:mutbuf,v881:u64,v882:u64,v887:u64,v888:u64)
  v907:u64 = const() {"value":139}
  v908:u64 = const() {"value":0}
  v909:u64 = const() {"value":5}
  v910:u64 = call(v877) {"function":"f15"}
  v911:u64 = int.sub.wrap(v908,v910)
  v912:u64 = const() {"value":16}
  v913:u64 = int.mul.wrap(v888,v912)
  v914:u64 = int.add.wrap(v911,v913)
  v915:u64 = const() {"value":8}
  v916:u64 = int.add.wrap(v914,v915)
  v917:u64 = call(v876,v877,v907,v908,v909,v916) {"function":"f20"}
  v918:u64 = const() {"value":1}
  v919:u64 = call(v876,v877,v888,v918) {"function":"f18"}
  jump b52(v875,v876,v877,v881,v882,v887,v888)
block b52(v920:readbuf,v921:mutbuf,v922:mutbuf,v926:u64,v927:u64,v932:u64,v933:u64)
  v936:u64 = const() {"value":1}
  v937:u64 = int.add.wrap(v933,v936)
  jump b47(v920,v921,v922,v926,v927,v932,v937)
block b53(v966:readbuf,v967:mutbuf,v968:mutbuf,v972:u64,v973:u64)
  v998:u64 = const() {"value":139}
  v999:u64 = const() {"value":2}
  v1000:u64 = const() {"value":5}
  v1003:u64 = const() {"value":18446744073709551600}
  v1004:u64 = call(v967,v968,v998,v999,v1000,v1003) {"function":"f20"}
  jump b55(v966,v967,v968,v972,v973)
block b55(v1005:readbuf,v1006:mutbuf,v1007:mutbuf,v1011:u64,v1012:u64)
  v1021:u64 = const() {"value":232}
  v1022:u64 = call(v1006,v1007,v1021) {"function":"f25"}
  v1023:u64 = const() {"value":1}
  v1024:u64 = call(v1006,v1007,v1023,v1011) {"function":"f21"}
  jump b57(v1005,v1006,v1007,v1011,v1012)
block b57(v1041:readbuf,v1042:mutbuf,v1043:mutbuf,v1047:u64,v1048:u64)
  v1053:u64 = call(v1043,v1048) {"function":"f65"}
  v1054:u64 = call(v1042,v1043,v1047) {"function":"f95"}
  v1055:u64 = const() {"value":10}
  v1056:u64 = call(v1041,v1043,v1055) {"function":"f27"}
  v1057:u64 = const() {"value":256}
  v1058:u64 = call(v1043,v1057) {"function":"f37"}
  v1059:u64 = const() {"value":0}
  v1060:bool = compare.ne(v1058,v1059)
  branch v1060 b58(v1041,v1042,v1043) b59(v1041,v1042,v1043,v1060)
block b58(v1061:readbuf,v1062:mutbuf,v1063:mutbuf)
  v1087:u64 = const() {"value":8}
  v1088:u64 = call(v1063,v1087) {"function":"f39"}
  v1089:u64 = const() {"value":311}
  v1090:bool = compare.ne(v1088,v1089)
  jump b59(v1061,v1062,v1063,v1090)
block b59(v1074:readbuf,v1075:mutbuf,v1076:mutbuf,v1086:bool)
  v1091:u64 = const() {"value":59}
  v1092:u64 = call(v1086,v1076,v1091) {"function":"f110"}
  v1093:u64 = const() {"value":0}
  ret(v1093)
block b60(v1096:readbuf,v1097:mutbuf,v1098:mutbuf,v1099:u64,v1100:u64,v1101:u64,v1102:u64,v1103:u64,v1104:u64,v1106:u64)
  v1120:u64 = const() {"value":1}
  v1121:u64 = call(v1098,v1120) {"function":"f44"}
  v1122:u64 = call(v1098) {"function":"f29"}
  v1123:u64 = const() {"value":123}
  v1124:u64 = call(v1096,v1098,v1123) {"function":"f27"}
  v1125:u64 = const() {"value":315}
  v1126:u64 = call(v1096,v1098,v1125) {"function":"f27"}
  v1127:u64 = const() {"value":58}
  v1128:u64 = call(v1096,v1098,v1127) {"function":"f27"}
  v1129:u64 = const() {"value":8}
  v1130:u64 = call(v1098,v1129) {"function":"f39"}
  v1131:u64 = const() {"value":388}
  v1132:bool = compare.eq(v1130,v1131)
  branch v1132 b62(v1096,v1097,v1098,v1099,v1100,v1101,v1103,v1104,v1106) b63(v1096,v1097,v1098,v1099,v1100,v1101,v1102,v1103,v1104,v1106)
block b61(v1108:readbuf,v1109:mutbuf,v1110:mutbuf,v1111:u64,v1112:u64,v1113:u64,v1114:u64,v1115:u64,v1116:u64,v1117:u64,v1118:u64,v1119:u64)
  v1190:u64 = const() {"value":374}
  v1191:bool = compare.ge(v1113,v1190)
  v1192:u64 = const() {"value":376}
  v1193:bool = compare.le(v1113,v1192)
  v1194:bool = bool.and(v1191,v1193)
  branch v1194 b65(v1108,v1109,v1110,v1111,v1112,v1113,v1114,v1115,v1116,v1118) b66(v1108,v1109,v1110,v1111,v1112,v1113,v1114,v1115,v1116,v1117,v1118,v1119)
block b62(v1133:readbuf,v1134:mutbuf,v1135:mutbuf,v1136:u64,v1137:u64,v1138:u64,v1140:u64,v1141:u64,v1143:u64)
  v1157:u64 = const() {"value":1}
  v1158:u64 = const() {"value":8}
  v1159:u64 = call(v1135,v1158) {"function":"f91"}
  v1160:u64 = call(v1133,v1135) {"function":"f30"}
  jump b64(v1133,v1134,v1135,v1136,v1137,v1138,v1157,v1140,v1141,v1143)
block b63(v1145:readbuf,v1146:mutbuf,v1147:mutbuf,v1148:u64,v1149:u64,v1150:u64,v1151:u64,v1152:u64,v1153:u64,v1155:u64)
  v1161:u64 = const() {"value":316}
  v1162:u64 = call(v1145,v1147,v1161) {"function":"f27"}
  jump b64(v1145,v1146,v1147,v1148,v1149,v1150,v1151,v1152,v1153,v1155)
block b64(v1163:readbuf,v1164:mutbuf,v1165:mutbuf,v1166:u64,v1167:u64,v1168:u64,v1169:u64,v1170:u64,v1171:u64,v1173:u64)
  v1175:u64 = const() {"value":125}
  v1176:u64 = call(v1163,v1165,v1175) {"function":"f27"}
  v1177:u64 = const() {"value":1}
  v1178:bool = compare.ne(v1170,v1177)
  v1179:u64 = call(v1173) {"function":"f96"}
  v1180:bool = compare.ne(v1179,v1177)
  v1181:bool = bool.or(v1178,v1180)
  v1182:u64 = call(v1167) {"function":"f96"}
  v1183:bool = compare.ne(v1182,v1177)
  v1184:bool = bool.or(v1181,v1183)
  v1185:u64 = const() {"value":26}
  v1186:u64 = call(v1184,v1165,v1185) {"function":"f110"}
  v1187:u64 = const() {"value":0}
  v1188:u64 = call(v1164,v1165,v1187,v1171,v1187) {"function":"f17"}
  v1189:u64 = call(v1164,v1165,v1167,v1169,v1173) {"function":"f89"}
  jump b72(v1163,v1164,v1165,v1166,v1167,v1168,v1169,v1171)
block b65(v1195:readbuf,v1196:mutbuf,v1197:mutbuf,v1198:u64,v1199:u64,v1200:u64,v1201:u64,v1202:u64,v1203:u64,v1205:u64)
  v1219:u64 = call(v1197,v1200,v1202,v1203,v1205,v1199) {"function":"f54"}
  jump b72(v1195,v1196,v1197,v1198,v1199,v1200,v1201,v1203)
block b66(v1207:readbuf,v1208:mutbuf,v1209:mutbuf,v1210:u64,v1211:u64,v1212:u64,v1213:u64,v1214:u64,v1215:u64,v1216:u64,v1217:u64,v1218:u64)
  v1220:u64 = const() {"value":361}
  v1221:bool = compare.ge(v1212,v1220)
  v1222:u64 = const() {"value":368}
  v1223:bool = compare.le(v1212,v1222)
  v1224:bool = bool.and(v1221,v1223)
  v1225:u64 = const() {"value":364}
  v1226:bool = compare.ne(v1212,v1225)
  v1227:bool = bool.and(v1224,v1226)
  branch v1227 b67(v1207,v1208,v1209,v1210,v1211,v1212,v1213,v1214,v1215,v1216,v1217,v1218) b68(v1207,v1208,v1209,v1210,v1211,v1212,v1213,v1214,v1215,v1216,v1217,v1218)
block b67(v1228:readbuf,v1229:mutbuf,v1230:mutbuf,v1231:u64,v1232:u64,v1233:u64,v1234:u64,v1235:u64,v1236:u64,v1237:u64,v1238:u64,v1239:u64)
  v1252:u64 = call(v1229,v1230,v1233,v1235,v1236,v1237,v1238,v1239,v1232) {"function":"f46"}
  jump b72(v1228,v1229,v1230,v1231,v1232,v1233,v1234,v1236)
block b68(v1240:readbuf,v1241:mutbuf,v1242:mutbuf,v1243:u64,v1244:u64,v1245:u64,v1246:u64,v1247:u64,v1248:u64,v1249:u64,v1250:u64,v1251:u64)
  v1253:u64 = call(v1241,v1242,v1245,v1247,v1248,v1249,v1250,v1251,v1244) {"function":"f50"}
  jump b72(v1240,v1241,v1242,v1243,v1244,v1245,v1246,v1248)
block b72(v1290:readbuf,v1291:mutbuf,v1292:mutbuf,v1293:u64,v1294:u64,v1295:u64,v1296:u64,v1298:u64)
  v1302:u64 = const() {"value":0}
  v1303:bool = compare.ne(v1294,v1302)
  branch v1303 b73(v1290,v1291,v1292,v1293,v1294,v1295,v1296,v1298) b74(v1290,v1291,v1292,v1295)
block b73(v1304:readbuf,v1305:mutbuf,v1306:mutbuf,v1307:u64,v1308:u64,v1309:u64,v1310:u64,v1312:u64)
  v1328:u64 = call(v1306,v1307,v1308) {"function":"f8"}
  v1329:u64 = const() {"value":40}
  v1330:u64 = call(v1306,v1329) {"function":"f39"}
  v1331:u64 = const() {"value":0}
  v1332:bool = compare.ne(v1330,v1331)
  branch v1332 b75(v1304,v1305,v1306) b76(v1304,v1305,v1306,v1307,v1309,v1310,v1312)
block b74(v1316:readbuf,v1317:mutbuf,v1318:mutbuf,v1321:u64)
  v1495:u64 = const() {"value":357}
  v1496:bool = compare.ne(v1321,v1495)
  v1497:u64 = const() {"value":360}
  v1498:bool = compare.ne(v1321,v1497)
  v1499:bool = bool.and(v1496,v1498)
  v1500:u64 = const() {"value":376}
  v1501:bool = compare.ne(v1321,v1500)
  v1502:bool = bool.and(v1499,v1501)
  v1503:u64 = const() {"value":369}
  v1504:bool = compare.lt(v1321,v1503)
  v1505:u64 = const() {"value":373}
  v1506:bool = compare.gt(v1321,v1505)
  v1507:bool = bool.or(v1504,v1506)
  v1508:bool = bool.and(v1502,v1507)
  v1509:u64 = const() {"value":400}
  v1510:bool = compare.ne(v1321,v1509)
  v1511:bool = bool.and(v1508,v1510)
  v1512:u64 = const() {"value":401}
  v1513:bool = compare.ne(v1321,v1512)
  v1514:bool = bool.and(v1511,v1513)
  v1515:u64 = const() {"value":27}
  v1516:u64 = call(v1514,v1318,v1515) {"function":"f110"}
  jump b86(v1316,v1317,v1318)
block b75(v1333:readbuf,v1334:mutbuf,v1335:mutbuf)
  v1357:u64 = const() {"value":0}
  ret(v1357)
block b76(v1345:readbuf,v1346:mutbuf,v1347:mutbuf,v1348:u64,v1350:u64,v1351:u64,v1353:u64)
  v1358:u64 = const() {"value":374}
  v1359:bool = compare.eq(v1350,v1358)
  v1360:u64 = const() {"value":375}
  v1361:bool = compare.eq(v1350,v1360)
  v1362:bool = bool.or(v1359,v1361)
  branch v1362 b77(v1345,v1346,v1347,v1348,v1350,v1351,v1353) b79(v1345,v1346,v1347,v1348,v1350,v1351)
block b77(v1363:readbuf,v1364:mutbuf,v1365:mutbuf,v1366:u64,v1368:u64,v1369:u64,v1371:u64)
  v1387:u64 = call(v1365,v1366,v1371) {"function":"f55"}
  v1388:u64 = const() {"value":0}
  v1389:u64 = const() {"value":1}
  v1390:u64 = call(v1364,v1365,v1388,v1371,v1389) {"function":"f17"}
  v1391:u64 = call(v1364,v1365,v1366,v1389) {"function":"f18"}
  v1392:u64 = call(v1364,v1365,v1388,v1371,v1388) {"function":"f17"}
  jump b79(v1363,v1364,v1365,v1366,v1368,v1369)
block b79(v1393:readbuf,v1394:mutbuf,v1395:mutbuf,v1396:u64,v1398:u64,v1399:u64)
  v1405:u64 = const() {"value":336}
  v1406:bool = compare.eq(v1398,v1405)
  branch v1406 b80(v1393,v1394,v1395,v1396,v1399) b81(v1393,v1394,v1395,v1396)
block b80(v1407:readbuf,v1408:mutbuf,v1409:mutbuf,v1410:u64,v1413:u64)
  v1431:u64 = const() {"value":2964480}
  v1432:u64 = const() {"value":8}
  v1433:u64 = int.mul.wrap(v1410,v1432)
  v1434:u64 = int.add.wrap(v1431,v1433)
  v1435:u64 = call(v1409,v1434,v1413) {"function":"f36"}
  v1436:u64 = const() {"value":2997248}
  v1437:u64 = int.add.wrap(v1436,v1410)
  v1439:usize = int.cast(v1437) {"mode":"wrap"}
  v1440:u8 = const() {"value":1}
  _ = buffer.store(v1409,v1439,v1440)
  jump b86(v1407,v1408,v1409)
block b81(v1419:readbuf,v1420:mutbuf,v1421:mutbuf,v1422:u64)
  v1441:u64 = const() {"value":256}
  v1442:u64 = call(v1421,v1441) {"function":"f37"}
  v1443:u64 = const() {"value":0}
  v1444:bool = compare.eq(v1442,v1443)
  branch v1444 b82(v1419,v1420,v1421,v1422) b86(v1419,v1420,v1421)
block b82(v1445:readbuf,v1446:mutbuf,v1447:mutbuf,v1448:u64)
  v1469:u64 = const() {"value":0}
  v1470:u64 = call(v1446,v1447,v1448,v1469) {"function":"f18"}
  jump b86(v1445,v1446,v1447)
block b86(v1517:readbuf,v1518:mutbuf,v1519:mutbuf)
  v1529:u64 = const() {"value":10}
  v1530:u64 = call(v1517,v1519,v1529) {"function":"f27"}
  v1531:u64 = const() {"value":256}
  v1532:u64 = call(v1519,v1531) {"function":"f37"}
  v1533:u64 = const() {"value":0}
  v1534:bool = compare.ne(v1532,v1533)
  branch v1534 b87(v1517,v1518,v1519) b88(v1517,v1518,v1519,v1534)
block b87(v1535:readbuf,v1536:mutbuf,v1537:mutbuf)
  v1561:u64 = const() {"value":8}
  v1562:u64 = call(v1537,v1561) {"function":"f39"}
  v1563:u64 = const() {"value":311}
  v1564:bool = compare.ne(v1562,v1563)
  jump b88(v1535,v1536,v1537,v1564)
block b88(v1548:readbuf,v1549:mutbuf,v1550:mutbuf,v1560:bool)
  v1565:u64 = const() {"value":59}
  v1566:u64 = call(v1560,v1550,v1565) {"function":"f110"}
  v1567:u64 = const() {"value":0}
  ret(v1567)
end
fn f7(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = const() {"value":364}
  v10:bool = compare.eq(v2,v9)
  branch v10 b1(v0,v1,v3,v4,v5,v6,v7,v8) b2(v0,v1,v2,v3,v4,v5,v6,v7,v8)
block b1(v11:mutbuf,v12:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64)
  v29:u64 = call(v11,v12,v14,v15,v16,v17,v18,v19) {"function":"f47"}
  ret(v29)
block b2(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64)
  v30:u64 = const() {"value":355}
  v31:bool = compare.eq(v22,v30)
  branch v31 b3(v20,v21,v23,v24,v26,v28) b4(v20,v21,v22,v23,v24,v25,v26,v27,v28)
block b3(v32:mutbuf,v33:mutbuf,v35:u64,v36:u64,v38:u64,v40:u64)
  v50:u64 = const() {"value":1}
  v51:bool = compare.ne(v35,v50)
  v52:u64 = const() {"value":6}
  v53:bool = compare.lt(v38,v52)
  v54:bool = bool.or(v51,v53)
  v55:u64 = const() {"value":8}
  v56:bool = compare.gt(v38,v55)
  v57:bool = bool.or(v54,v56)
  v58:u64 = const() {"value":2}
  v59:bool = compare.ne(v40,v58)
  v60:bool = bool.or(v57,v59)
  v61:u64 = const() {"value":28}
  v62:u64 = call(v60,v33,v61) {"function":"f110"}
  v63:u64 = const() {"value":0}
  v64:u64 = call(v32,v33,v63,v36,v50) {"function":"f17"}
  ret(v63)
block b4(v41:mutbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v65:u64 = const() {"value":360}
  v66:bool = compare.eq(v43,v65)
  branch v66 b5(v41,v42,v44,v45,v46,v47,v48,v49) b6(v41,v42,v43,v44,v45,v46,v47,v48,v49)
block b5(v67:mutbuf,v68:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64)
  v85:u64 = call(v68,v71) {"function":"f52"}
  v86:u64 = const() {"value":3}
  v87:bool = compare.ne(v70,v86)
  branch v87 b8(v67,v68,v71,v72,v73,v74,v87) b7(v67,v68,v71,v72,v73,v74,v75)
block b6(v76:mutbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64)
  v203:u64 = const() {"value":0}
  v204:u64 = call(v76,v77,v203,v80,v203) {"function":"f17"}
  v205:u64 = const() {"value":353}
  v206:bool = compare.eq(v78,v205)
  branch v206 b15(v76,v77,v79,v82,v84) b16(v76,v77,v78,v79,v81,v82,v83,v84)
block b7(v88:mutbuf,v89:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64)
  v108:u64 = const() {"value":0}
  v109:bool = compare.ne(v96,v108)
  jump b8(v88,v89,v92,v93,v94,v95,v109)
block b8(v98:mutbuf,v99:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v107:bool)
  branch v107 b10(v98,v99,v102,v103,v105,v107) b9(v98,v99,v102,v103,v104,v105)
block b9(v110:mutbuf,v111:mutbuf,v114:u64,v115:u64,v116:u64,v117:u64)
  v130:u64 = const() {"value":7}
  v131:bool = compare.ne(v116,v130)
  jump b10(v110,v111,v114,v115,v117,v131)
block b10(v120:mutbuf,v121:mutbuf,v124:u64,v125:u64,v127:u64,v129:bool)
  branch v129 b12(v120,v121,v124,v125,v129) b11(v120,v121,v124,v125,v127)
block b11(v132:mutbuf,v133:mutbuf,v136:u64,v137:u64,v139:u64)
  v152:u64 = const() {"value":2}
  v153:bool = compare.ne(v139,v152)
  jump b12(v132,v133,v136,v137,v153)
block b12(v142:mutbuf,v143:mutbuf,v146:u64,v147:u64,v151:bool)
  branch v151 b14(v142,v143,v146,v147,v151) b13(v142,v143,v146,v147)
block b13(v154:mutbuf,v155:mutbuf,v158:u64,v159:u64)
  v176:u64 = const() {"value":569360}
  v177:u64 = call(v155,v176) {"function":"f37"}
  v178:u64 = call(v155,v177) {"function":"f9"}
  v179:u64 = const() {"value":2}
  v180:bool = compare.ne(v178,v179)
  jump b14(v154,v155,v158,v159,v180)
block b14(v164:mutbuf,v165:mutbuf,v168:u64,v169:u64,v173:bool)
  v181:u64 = const() {"value":57}
  v182:u64 = call(v173,v165,v181) {"function":"f110"}
  v183:u64 = const() {"value":1}
  v184:u64 = const() {"value":0}
  v185:u64 = call(v164,v165,v183,v169,v184) {"function":"f17"}
  v186:u64 = const() {"value":2}
  v187:u64 = call(v164,v165,v186,v168,v183) {"function":"f17"}
  v188:u64 = const() {"value":10379406269396105544}
  v189:u64 = call(v164,v165,v188) {"function":"f23"}
  v190:u64 = const() {"value":6}
  v193:u64 = const() {"value":569360}
  v194:u64 = call(v165,v193) {"function":"f37"}
  v195:u64 = call(v164,v165,v190,v194,v184) {"function":"f17"}
  v196:u64 = const() {"value":10379406269396433224}
  v197:u64 = call(v164,v165,v196) {"function":"f23"}
  v198:u64 = call(v164,v165,v184,v168,v184) {"function":"f17"}
  v199:u64 = const() {"value":13118921948371419464}
  v200:u64 = call(v164,v165,v199) {"function":"f23"}
  v201:u64 = const() {"value":10382635531107731985}
  v202:u64 = call(v164,v165,v201) {"function":"f23"}
  ret(v184)
block b15(v207:mutbuf,v208:mutbuf,v210:u64,v213:u64,v215:u64)
  v225:u64 = const() {"value":1}
  v226:bool = compare.ne(v210,v225)
  v227:u64 = const() {"value":5}
  v228:bool = compare.ne(v213,v227)
  v229:bool = bool.or(v226,v228)
  v230:bool = compare.ne(v215,v227)
  v231:bool = bool.or(v229,v230)
  v232:u64 = const() {"value":31}
  v233:u64 = call(v231,v208,v232) {"function":"f110"}
  v234:u64 = const() {"value":32539464}
  v235:u64 = const() {"value":4}
  v236:u64 = call(v207,v208,v234,v235) {"function":"f45"}
  v237:u64 = const() {"value":0}
  ret(v237)
block b16(v216:mutbuf,v217:mutbuf,v218:u64,v219:u64,v221:u64,v222:u64,v223:u64,v224:u64)
  v238:u64 = const() {"value":2}
  v239:bool = compare.ne(v219,v238)
  v240:u64 = const() {"value":32}
  v241:u64 = call(v239,v217,v240) {"function":"f110"}
  v242:u64 = const() {"value":0}
  v243:u64 = const() {"value":343}
  v244:bool = compare.eq(v218,v243)
  v245:u64 = const() {"value":344}
  v246:bool = compare.eq(v218,v245)
  v247:bool = bool.or(v244,v246)
  v248:u64 = const() {"value":4096}
  v249:bool = compare.lt(v221,v248)
  v250:bool = bool.and(v247,v249)
  branch v250 b17(v216,v217,v218,v221,v222,v223,v224,v242) b22(v216,v217,v218,v221,v222,v223,v224,v242)
block b17(v251:mutbuf,v252:mutbuf,v253:u64,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64)
  v271:u64 = const() {"value":2997248}
  v272:u64 = int.add.wrap(v271,v256)
  v273:usize = int.cast(v272) {"mode":"wrap"}
  v274:u8 = buffer.load(v252,v273)
  v275:u64 = int.cast(v274) {"mode":"wrap"}
  v276:u64 = const() {"value":1}
  v277:bool = compare.eq(v275,v276)
  branch v277 b19(v251,v252,v253,v256,v257,v258,v259,v260) b22(v251,v252,v253,v256,v257,v258,v259,v260)
block b19(v278:mutbuf,v279:mutbuf,v280:u64,v283:u64,v284:u64,v285:u64,v286:u64,v287:u64)
  v298:u64 = const() {"value":2964480}
  v299:u64 = const() {"value":8}
  v300:u64 = int.mul.wrap(v283,v299)
  v301:u64 = int.add.wrap(v298,v300)
  v302:u64 = call(v279,v301) {"function":"f37"}
  v303:u64 = call(v286) {"function":"f99"}
  v304:bool = compare.lt(v302,v303)
  v305:u64 = const() {"value":1}
  v306:u64 = int.add.wrap(v302,v305)
  v307:u64 = select(v304,v306,v287)
  jump b22(v278,v279,v280,v283,v284,v285,v286,v307)
block b22(v318:mutbuf,v319:mutbuf,v320:u64,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64)
  v328:u64 = const() {"value":0}
  v329:bool = compare.eq(v327,v328)
  branch v329 b23(v318,v319,v320,v323,v324,v325,v326,v327) b25(v318,v319,v320,v324,v325,v326,v327)
block b23(v330:mutbuf,v331:mutbuf,v332:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64)
  v350:u64 = const() {"value":1}
  v351:u64 = const() {"value":0}
  v352:u64 = call(v330,v331,v350,v335,v351) {"function":"f17"}
  jump b25(v330,v331,v332,v336,v337,v338,v339)
block b25(v353:mutbuf,v354:mutbuf,v355:u64,v359:u64,v360:u64,v361:u64,v362:u64)
  v363:u64 = const() {"value":345}
  v364:bool = compare.ge(v355,v363)
  v365:u64 = const() {"value":350}
  v366:bool = compare.le(v355,v365)
  v367:bool = bool.and(v364,v366)
  branch v367 b26(v353,v354,v355,v359,v360,v361) b27(v353,v354,v355,v359,v360,v361,v362)
block b26(v368:mutbuf,v369:mutbuf,v370:u64,v374:u64,v375:u64,v376:u64)
  v388:u64 = call(v374) {"function":"f96"}
  v389:u64 = const() {"value":1}
  v390:bool = compare.ne(v388,v389)
  v391:u64 = const() {"value":5}
  v392:bool = compare.ne(v374,v391)
  v393:u64 = const() {"value":345}
  v394:bool = compare.ne(v370,v393)
  v395:u64 = const() {"value":346}
  v396:bool = compare.ne(v370,v395)
  v397:bool = bool.and(v394,v396)
  v398:bool = bool.or(v392,v397)
  v399:bool = bool.and(v390,v398)
  v400:bool = compare.ne(v374,v375)
  v401:bool = bool.or(v399,v400)
  v402:bool = compare.ne(v376,v391)
  v403:bool = bool.or(v401,v402)
  v404:u64 = const() {"value":33}
  v405:u64 = call(v403,v369,v404) {"function":"f110"}
  v406:u64 = const() {"value":13121864}
  v407:u64 = const() {"value":3}
  v408:u64 = call(v368,v369,v406,v407) {"function":"f45"}
  v409:u64 = const() {"value":148}
  v410:bool = compare.eq(v370,v395)
  v411:u64 = const() {"value":149}
  v412:u64 = select(v410,v411,v409)
  v413:u64 = const() {"value":347}
  v414:bool = compare.eq(v370,v413)
  v415:u64 = const() {"value":146}
  v416:u64 = select(v414,v415,v412)
  v417:u64 = const() {"value":348}
  v418:bool = compare.eq(v370,v417)
  v419:u64 = const() {"value":150}
  v420:u64 = select(v418,v419,v416)
  v421:u64 = const() {"value":349}
  v422:bool = compare.eq(v370,v421)
  v423:u64 = const() {"value":151}
  v424:u64 = select(v422,v423,v420)
  v425:u64 = const() {"value":350}
  v426:bool = compare.eq(v370,v425)
  v427:u64 = const() {"value":147}
  v428:u64 = select(v426,v427,v424)
  v429:u64 = call(v374) {"function":"f97"}
  v430:bool = compare.eq(v429,v389)
  branch v430 b28(v368,v369,v370,v428) b30(v368,v369,v428)
block b27(v378:mutbuf,v379:mutbuf,v380:u64,v384:u64,v385:u64,v386:u64,v387:u64)
  v487:bool = compare.ne(v384,v385)
  v488:bool = compare.ne(v386,v384)
  v489:bool = bool.or(v487,v488)
  v490:u64 = const() {"value":0}
  v491:bool = compare.eq(v386,v490)
  v492:bool = bool.or(v489,v491)
  v493:u64 = const() {"value":34}
  v494:u64 = call(v492,v379,v493) {"function":"f110"}
  v495:u64 = const() {"value":351}
  v496:bool = compare.eq(v380,v495)
  v497:u64 = const() {"value":352}
  v498:bool = compare.eq(v380,v497)
  v499:bool = bool.or(v496,v498)
  branch v499 b31(v378,v379,v380,v386,v387) b32(v378,v379,v380,v386,v387)
block b28(v431:mutbuf,v432:mutbuf,v433:u64,v441:u64)
  v453:u64 = const() {"value":347}
  v454:bool = compare.eq(v433,v453)
  v455:u64 = const() {"value":156}
  v456:u64 = select(v454,v455,v441)
  v457:u64 = const() {"value":348}
  v458:bool = compare.eq(v433,v457)
  v459:u64 = const() {"value":158}
  v460:u64 = select(v458,v459,v456)
  v461:u64 = const() {"value":349}
  v462:bool = compare.eq(v433,v461)
  v463:u64 = const() {"value":159}
  v464:u64 = select(v462,v463,v460)
  v465:u64 = const() {"value":350}
  v466:bool = compare.eq(v433,v465)
  v467:u64 = const() {"value":157}
  v468:u64 = select(v466,v467,v464)
  jump b30(v431,v432,v468)
block b30(v469:mutbuf,v470:mutbuf,v479:u64)
  v480:u64 = const() {"value":15}
  v481:u64 = call(v469,v470,v480) {"function":"f25"}
  v482:u64 = call(v469,v470,v479) {"function":"f25"}
  v483:u64 = const() {"value":3233157056}
  v484:u64 = const() {"value":4}
  v485:u64 = call(v469,v470,v483,v484) {"function":"f45"}
  v486:u64 = const() {"value":0}
  ret(v486)
block b31(v500:mutbuf,v501:mutbuf,v502:u64,v508:u64,v509:u64)
  v520:u64 = const() {"value":5}
  v521:bool = compare.ne(v508,v520)
  v522:u64 = const() {"value":35}
  v523:u64 = call(v521,v501,v522) {"function":"f110"}
  jump b33(v500,v501,v502,v508,v509)
block b32(v510:mutbuf,v511:mutbuf,v512:u64,v518:u64,v519:u64)
  v524:u64 = call(v518) {"function":"f96"}
  v525:u64 = const() {"value":1}
  v526:bool = compare.ne(v524,v525)
  v527:u64 = const() {"value":35}
  v528:u64 = call(v526,v511,v527) {"function":"f110"}
  jump b33(v510,v511,v512,v518,v519)
block b33(v529:mutbuf,v530:mutbuf,v531:u64,v537:u64,v538:u64)
  v539:u64 = const() {"value":0}
  v540:u64 = const() {"value":3}
  v541:u64 = const() {"value":337}
  v542:bool = compare.eq(v531,v541)
  v543:u64 = const() {"value":13107528}
  v544:u64 = select(v542,v543,v539)
  v545:u64 = const() {"value":338}
  v546:bool = compare.eq(v531,v545)
  v547:u64 = const() {"value":13117768}
  v548:u64 = select(v546,v547,v544)
  v549:u64 = const() {"value":339}
  v550:bool = compare.eq(v531,v549)
  branch v550 b34(v529,v530,v531,v537,v538) b36(v529,v530,v531,v537,v538,v548,v540)
block b34(v551:mutbuf,v552:mutbuf,v553:u64,v559:u64,v560:u64)
  v575:u64 = const() {"value":3249475400}
  v576:u64 = const() {"value":4}
  jump b36(v551,v552,v553,v559,v560,v575,v576)
block b36(v577:mutbuf,v578:mutbuf,v579:u64,v585:u64,v586:u64,v587:u64,v588:u64)
  v589:u64 = const() {"value":340}
  v590:bool = compare.eq(v579,v589)
  v591:u64 = const() {"value":351}
  v592:bool = compare.eq(v579,v591)
  v593:bool = bool.or(v590,v592)
  v594:u64 = const() {"value":13115720}
  v595:u64 = select(v593,v594,v587)
  v596:u64 = const() {"value":341}
  v597:bool = compare.eq(v579,v596)
  v598:u64 = const() {"value":352}
  v599:bool = compare.eq(v579,v598)
  v600:bool = bool.or(v597,v599)
  v601:u64 = const() {"value":13109576}
  v602:u64 = select(v600,v601,v595)
  v603:u64 = const() {"value":342}
  v604:bool = compare.eq(v579,v603)
  v605:u64 = const() {"value":13119816}
  v606:u64 = select(v604,v605,v602)
  v607:u64 = const() {"value":0}
  v608:bool = compare.ne(v606,v607)
  branch v608 b37(v577,v578,v585,v606,v588) b38(v577,v578,v579,v585,v586)
block b37(v609:mutbuf,v610:mutbuf,v617:u64,v619:u64,v620:u64)
  v633:u64 = const() {"value":3}
  v634:bool = compare.eq(v617,v633)
  branch v634 b39(v609,v610,v619,v620) b40(v609,v610,v617,v619,v620)
block b38(v621:mutbuf,v622:mutbuf,v623:u64,v629:u64,v630:u64)
  v666:u64 = const() {"value":343}
  v667:bool = compare.eq(v623,v666)
  v668:u64 = const() {"value":344}
  v669:bool = compare.eq(v623,v668)
  v670:bool = bool.or(v667,v669)
  branch v670 b41(v621,v622,v623,v629,v630) b42(v621,v622,v629)
block b39(v635:mutbuf,v636:mutbuf,v645:u64,v646:u64)
  v659:u64 = const() {"value":8}
  v660:u64 = int.shr.checked(v645,v659)
  v661:u64 = const() {"value":1}
  v662:u64 = int.sub.wrap(v646,v661)
  v663:u64 = call(v635,v636,v660,v662) {"function":"f45"}
  v664:u64 = const() {"value":0}
  ret(v664)
block b40(v647:mutbuf,v648:mutbuf,v655:u64,v657:u64,v658:u64)
  v665:u64 = call(v647,v648,v657,v658) {"function":"f45"}
  jump b56(v647,v648,v655)
block b41(v671:mutbuf,v672:mutbuf,v673:u64,v679:u64,v680:u64)
  v695:u64 = call(v679) {"function":"f99"}
  v696:u64 = const() {"value":0}
  v697:bool = compare.eq(v680,v696)
  branch v697 b43(v671,v672,v673,v679,v680,v695) b44(v671,v672,v673,v679,v680)
block b42(v683:mutbuf,v684:mutbuf,v691:u64)
  v880:u64 = const() {"value":36}
  v881:u64 = call(v684,v880) {"function":"f35"}
  jump b56(v683,v684,v691)
block b43(v698:mutbuf,v699:mutbuf,v700:u64,v706:u64,v707:u64,v710:u64)
  v724:u64 = const() {"value":16352072}
  v725:u64 = const() {"value":3}
  v726:u64 = call(v698,v699,v724,v725) {"function":"f45"}
  v727:u64 = call(v698,v699,v710) {"function":"f25"}
  v728:u64 = const() {"value":232306376639090}
  v729:u64 = const() {"value":6}
  v730:u64 = call(v698,v699,v728,v729) {"function":"f45"}
  jump b45(v698,v699,v700,v706,v707)
block b44(v711:mutbuf,v712:mutbuf,v713:u64,v719:u64,v720:u64)
  v731:u64 = const() {"value":49480}
  v732:u64 = const() {"value":2}
  v733:u64 = call(v711,v712,v731,v732) {"function":"f45"}
  jump b45(v711,v712,v713,v719,v720)
block b45(v734:mutbuf,v735:mutbuf,v736:u64,v742:u64,v743:u64)
  v747:u64 = const() {"value":343}
  v748:bool = compare.eq(v736,v747)
  branch v748 b46(v734,v735,v742,v743) b47(v734,v735,v742,v743)
block b46(v749:mutbuf,v750:mutbuf,v757:u64,v758:u64)
  v775:u64 = const() {"value":224}
  v776:u64 = call(v749,v750,v775) {"function":"f25"}
  jump b51(v749,v750,v757,v758)
block b47(v762:mutbuf,v763:mutbuf,v770:u64,v771:u64)
  v777:u64 = call(v770) {"function":"f97"}
  v778:u64 = const() {"value":1}
  v779:bool = compare.eq(v777,v778)
  branch v779 b48(v762,v763,v770,v771) b49(v762,v763,v770,v771)
block b48(v780:mutbuf,v781:mutbuf,v788:u64,v789:u64)
  v806:u64 = const() {"value":248}
  v807:u64 = call(v780,v781,v806) {"function":"f25"}
  jump b51(v780,v781,v788,v789)
block b49(v793:mutbuf,v794:mutbuf,v801:u64,v802:u64)
  v808:u64 = const() {"value":232}
  v809:u64 = call(v793,v794,v808) {"function":"f25"}
  jump b51(v793,v794,v801,v802)
block b51(v823:mutbuf,v824:mutbuf,v831:u64,v832:u64)
  v836:u64 = const() {"value":0}
  v837:bool = compare.ne(v832,v836)
  branch v837 b52(v823,v824,v831,v832) b56(v823,v824,v831)
block b52(v838:mutbuf,v839:mutbuf,v846:u64,v847:u64)
  v864:u64 = const() {"value":1}
  v865:u64 = int.sub.wrap(v847,v864)
  v866:u64 = call(v838,v839,v865) {"function":"f25"}
  jump b56(v838,v839,v846)
block b56(v894:mutbuf,v895:mutbuf,v902:u64)
  v906:u64 = call(v894,v895,v902) {"function":"f19"}
  v907:u64 = const() {"value":0}
  ret(v907)
end
fn f8(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:bool = compare.ge(v1,v3)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v2,v5)
  v7:bool = bool.or(v4,v6)
  v8:u64 = const() {"value":16}
  v9:bool = compare.gt(v2,v8)
  v10:bool = bool.or(v7,v9)
  branch v10 b1(v0) b2(v0,v1,v2)
block b1(v11:mutbuf)
  v17:u64 = const() {"value":37}
  v18:u64 = call(v11,v17) {"function":"f35"}
  ret(v18)
block b2(v14:mutbuf,v15:u64,v16:u64)
  v19:u64 = const() {"value":2031616}
  v20:u64 = const() {"value":16}
  v21:u64 = int.mul.wrap(v15,v20)
  v22:u64 = int.add.wrap(v19,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  v24:u8 = buffer.load(v14,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":0}
  v27:bool = compare.ne(v25,v26)
  branch v27 b3(v14) b4(v14,v15,v16)
block b3(v28:mutbuf)
  v34:u64 = const() {"value":38}
  v35:u64 = call(v28,v34) {"function":"f35"}
  ret(v35)
block b4(v31:mutbuf,v32:u64,v33:u64)
  v36:u64 = const() {"value":2031616}
  v37:u64 = const() {"value":16}
  v38:u64 = int.mul.wrap(v32,v37)
  v39:u64 = int.add.wrap(v36,v38)
  v40:u64 = call(v31,v39,v33) {"function":"f36"}
  v41:u64 = const() {"value":2997248}
  v42:u64 = int.add.wrap(v41,v32)
  v44:usize = int.cast(v42) {"mode":"wrap"}
  v45:u8 = const() {"value":0}
  _ = buffer.store(v31,v44,v45)
  v46:u64 = const() {"value":2812928}
  v47:u64 = int.add.wrap(v46,v32)
  v48:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store(v31,v48,v45)
  v49:u64 = const() {"value":8}
  v50:u64 = int.add.wrap(v39,v49)
  v51:u64 = const() {"value":88}
  v52:u64 = call(v31,v51) {"function":"f39"}
  v53:u64 = const() {"value":1}
  v54:u64 = int.add.wrap(v52,v53)
  v55:u64 = call(v31,v50,v54) {"function":"f36"}
  v56:u64 = const() {"value":6}
  v57:bool = compare.ge(v33,v56)
  v58:u64 = const() {"value":9}
  v59:bool = compare.le(v33,v58)
  v60:bool = bool.and(v57,v59)
  branch v60 b5(v31,v32) b7(v31,v32)
block b5(v61:mutbuf,v62:u64)
  v67:u64 = const() {"value":2711552}
  v68:u64 = const() {"value":24}
  v69:u64 = int.mul.wrap(v62,v68)
  v70:u64 = int.add.wrap(v67,v69)
  v71:u64 = call(v61,v70,v62) {"function":"f36"}
  v72:u64 = const() {"value":8}
  v73:u64 = int.add.wrap(v70,v72)
  v74:u64 = const() {"value":0}
  v75:u64 = call(v61,v73,v74) {"function":"f36"}
  v76:u64 = const() {"value":16}
  v77:u64 = int.add.wrap(v70,v76)
  v78:u64 = const() {"value":1}
  v79:u64 = call(v61,v77,v78) {"function":"f36"}
  jump b7(v61,v62)
block b7(v80:mutbuf,v81:u64)
  v83:u64 = const() {"value":4096}
  v85:usize = const() {"value":72}
  v86:u8 = buffer.load(v80,v85)
  v87:u64 = int.cast(v86) {"mode":"wrap"}
  v88:u64 = const() {"value":320}
  v89:u64 = int.mul.wrap(v87,v88)
  v90:u64 = int.add.wrap(v83,v89)
  v92:usize = const() {"value":48}
  v93:u8 = buffer.load(v80,v92)
  v94:u64 = int.cast(v93) {"mode":"wrap"}
  v95:u64 = const() {"value":0}
  v96:bool = compare.eq(v94,v95)
  branch v96 b8(v80,v81,v90) b13(v80)
block b8(v97:mutbuf,v98:u64,v100:u64)
  v105:u64 = const() {"value":40}
  v106:u64 = int.add.wrap(v100,v105)
  v107:u64 = call(v97,v106) {"function":"f37"}
  v108:bool = compare.gt(v98,v107)
  branch v108 b10(v97,v98,v100) b13(v97)
block b10(v109:mutbuf,v110:u64,v112:u64)
  v117:u64 = const() {"value":40}
  v118:u64 = int.add.wrap(v112,v117)
  v119:u64 = call(v109,v118,v110) {"function":"f36"}
  jump b13(v109)
block b13(v124:mutbuf)
  v128:u64 = const() {"value":0}
  ret(v128)
end
fn f9(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:bool = compare.ge(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":39}
  v9:u64 = call(v4,v8) {"function":"f35"}
  ret(v9)
block b2(v6:mutbuf,v7:u64)
  v10:u64 = const() {"value":2031616}
  v11:u64 = const() {"value":16}
  v12:u64 = int.mul.wrap(v7,v11)
  v13:u64 = int.add.wrap(v10,v12)
  v14:u64 = const() {"value":8}
  v15:u64 = int.add.wrap(v13,v14)
  v16:u64 = call(v6,v15) {"function":"f37"}
  v17:u64 = const() {"value":88}
  v18:u64 = call(v6,v17) {"function":"f39"}
  v19:u64 = const() {"value":1}
  v20:u64 = int.add.wrap(v18,v19)
  v21:bool = compare.ne(v16,v20)
  branch v21 b3(v6) b4(v6,v7)
block b3(v22:mutbuf)
  v26:u64 = const() {"value":40}
  v27:u64 = call(v22,v26) {"function":"f35"}
  ret(v27)
block b4(v24:mutbuf,v25:u64)
  v28:u64 = const() {"value":2031616}
  v29:u64 = const() {"value":16}
  v30:u64 = int.mul.wrap(v25,v29)
  v31:u64 = int.add.wrap(v28,v30)
  v32:usize = int.cast(v31) {"mode":"wrap"}
  v33:u8 = buffer.load(v24,v32)
  v34:u64 = int.cast(v33) {"mode":"wrap"}
  v35:u64 = const() {"value":0}
  v36:bool = compare.eq(v34,v35)
  branch v36 b5(v24) b6(v24,v25,v34)
block b5(v37:mutbuf)
  v43:u64 = const() {"value":40}
  v44:u64 = call(v37,v43) {"function":"f35"}
  ret(v44)
block b6(v40:mutbuf,v41:u64,v42:u64)
  v46:usize = const() {"value":264}
  v47:u8 = buffer.load(v40,v46)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:u64 = const() {"value":1}
  v50:bool = compare.eq(v48,v49)
  branch v50 b7(v40,v41,v42) b8(v40,v41,v42,v50)
block b7(v51:mutbuf,v52:u64,v53:u64)
  v59:u64 = const() {"value":6}
  v60:bool = compare.ge(v53,v59)
  v61:u64 = const() {"value":9}
  v62:bool = compare.le(v53,v61)
  v63:bool = bool.and(v60,v62)
  jump b8(v51,v52,v53,v63)
block b8(v55:mutbuf,v56:u64,v57:u64,v58:bool)
  branch v58 b9(v55,v56,v57) b10(v55,v57,v58)
block b9(v64:mutbuf,v65:u64,v66:u64)
  v72:u64 = const() {"value":2711552}
  v73:u64 = const() {"value":24}
  v74:u64 = int.mul.wrap(v65,v73)
  v75:u64 = int.add.wrap(v72,v74)
  v76:u64 = const() {"value":16}
  v77:u64 = int.add.wrap(v75,v76)
  v78:usize = int.cast(v77) {"mode":"wrap"}
  v79:u8 = buffer.load(v64,v78)
  v80:u64 = int.cast(v79) {"mode":"wrap"}
  v81:u64 = const() {"value":0}
  v82:bool = compare.eq(v80,v81)
  jump b10(v64,v66,v82)
block b10(v68:mutbuf,v70:u64,v71:bool)
  branch v71 b11(v68) b12(v68,v70)
block b11(v83:mutbuf)
  v89:u64 = const() {"value":62}
  v90:u64 = call(v83,v89) {"function":"f35"}
  ret(v90)
block b12(v86:mutbuf,v88:u64)
  ret(v88)
end
fn f10(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":8}
  v3:u64 = call(v1,v2) {"function":"f39"}
  v4:u64 = call(v0,v1) {"function":"f30"}
  chain_token:u64 = const() {"value":328}
  required:u64 = const() {"value":7}
  recursive:bool = compare.eq(v3,chain_token)
  admission:u64 = call(v1,recursive,required) {"function":"check_version"}
  v5:u64 = const() {"value":320}
  v6:bool = compare.lt(v3,v5)
  v7:u64 = const() {"value":335}
  v8:bool = compare.gt(v3,v7)
  v9:bool = bool.or(v6,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v3)
block b1(v10:readbuf,v11:mutbuf)
  v16:u64 = const() {"value":41}
  v17:u64 = call(v11,v16) {"function":"f35"}
  ret(v17)
block b2(v13:readbuf,v14:mutbuf,v15:u64)
  v18:u64 = const() {"value":327}
  v19:bool = compare.ge(v15,v18)
  v20:u64 = const() {"value":328}
  v21:bool = compare.le(v15,v20)
  v22:bool = bool.and(v19,v21)
  branch v22 b3(v13,v14,v15) b7(v13,v14,v15)
block b3(v23:readbuf,v24:mutbuf,v25:u64)
  v30:usize = const() {"value":232}
  v31:u8 = buffer.load(v24,v30)
  v32:u64 = int.cast(v31) {"mode":"wrap"}
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v32,v33)
  v35:u64 = const() {"value":328}
  v36:bool = compare.eq(v25,v35)
  v37:u64 = const() {"value":1}
  v38:bool = compare.ne(v32,v37)
  v39:bool = bool.and(v36,v38)
  v40:bool = bool.or(v34,v39)
  branch v40 b5(v23,v24) b7(v23,v24,v25)
block b5(v41:readbuf,v42:mutbuf)
  v49:u64 = const() {"value":64}
  v50:u64 = call(v42,v49) {"function":"f35"}
  ret(v50)
block b7(v51:readbuf,v52:mutbuf,v53:u64)
  v54:u64 = const() {"value":319}
  v55:u64 = int.sub.wrap(v53,v54)
  ret(v55)
end
fn f11(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v5:usize = const() {"value":72}
  v6:u8 = buffer.load(v2,v5)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:u64 = const() {"value":320}
  v9:u64 = int.mul.wrap(v7,v8)
  v10:u64 = int.add.wrap(v3,v9)
  v11:u64 = const() {"value":8}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v2,v12) {"function":"f37"}
  v14:u64 = const() {"value":96}
  v15:u64 = call(v2,v14) {"function":"f39"}
  v16:u64 = const() {"value":24}
  v17:u64 = call(v2,v16) {"function":"f39"}
  v18:u64 = const() {"value":80}
  v19:u64 = call(v2,v18) {"function":"f39"}
  v20:u64 = const() {"value":112}
  v21:u64 = call(v2,v20) {"function":"f39"}
  v22:u64 = const() {"value":248}
  v23:u64 = call(v2,v22) {"function":"f39"}
  v24:u64 = const() {"value":224}
  v25:u64 = call(v2,v24) {"function":"f39"}
  v26:u64 = const() {"value":344}
  v27:u64 = call(v2,v26) {"function":"f37"}
  v28:u64 = const() {"value":480}
  v29:u64 = call(v2,v28) {"function":"f37"}
  jump b1(v0,v1,v2,v13,v15,v17,v19,v21,v23,v25,v27,v29)
block b1(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64,v42:u64)
  v45:u64 = const() {"value":392}
  v46:u64 = call(v33,v45) {"function":"f37"}
  v47:u64 = const() {"value":384}
  v48:u64 = call(v33,v47) {"function":"f37"}
  v49:bool = compare.lt(v46,v48)
  branch v49 b2(v31,v32,v33,v34,v35,v36,v37,v38,v39,v40,v41,v42) b3(v31,v32,v33,v34,v35,v36,v37,v38,v39,v40,v41,v42,v49)
block b2(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v80:u64 = const() {"value":40}
  v81:u64 = call(v52,v80) {"function":"f39"}
  v82:u64 = const() {"value":0}
  v83:bool = compare.eq(v81,v82)
  jump b3(v50,v51,v52,v53,v54,v55,v56,v57,v58,v59,v60,v61,v83)
block b3(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v79:bool)
  branch v79 b4(v65,v66,v67,v68,v69,v70,v71,v72,v73,v74,v75,v76) b5(v65,v66,v67,v68,v69,v70,v71,v72,v73,v74,v75)
block b4(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64)
  v112:u64 = const() {"value":926480}
  v113:u64 = const() {"value":392}
  v114:u64 = call(v86,v113) {"function":"f37"}
  v115:u64 = const() {"value":8}
  v116:u64 = int.mul.wrap(v114,v115)
  v117:u64 = int.add.wrap(v112,v116)
  v118:u64 = call(v86,v117) {"function":"f37"}
  v119:u64 = call(v86,v113) {"function":"f37"}
  v120:u64 = const() {"value":1}
  v121:u64 = int.add.wrap(v119,v120)
  v122:u64 = call(v86,v113,v121) {"function":"f36"}
  v123:bool = compare.lt(v118,v87)
  branch v123 b7(v84,v85,v86,v87,v88,v89,v90,v91,v92,v93,v94,v95,v118,v123) b6(v84,v85,v86,v87,v88,v89,v90,v91,v92,v93,v94,v95,v118)
block b5(v98:readbuf,v99:mutbuf,v100:mutbuf,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v407:u64 = const() {"value":80}
  v408:u64 = call(v100,v407,v104) {"function":"f38"}
  v409:u64 = const() {"value":96}
  v410:u64 = call(v100,v409,v102) {"function":"f38"}
  v411:u64 = const() {"value":112}
  v412:u64 = call(v100,v411,v105) {"function":"f38"}
  v413:u64 = const() {"value":248}
  v414:u64 = call(v100,v413,v106) {"function":"f38"}
  v415:u64 = const() {"value":224}
  v416:u64 = call(v100,v415,v107) {"function":"f38"}
  v417:u64 = const() {"value":344}
  v418:u64 = call(v100,v417,v108) {"function":"f36"}
  v419:u64 = const() {"value":0}
  v420:u64 = call(v100,v419,v103) {"function":"f38"}
  v421:u64 = call(v98,v100) {"function":"f30"}
  jump b21(v98,v99,v100,v101,v102,v419)
block b6(v124:readbuf,v125:mutbuf,v126:mutbuf,v127:u64,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64)
  v154:u64 = int.add.wrap(v127,v128)
  v155:bool = compare.ge(v136,v154)
  jump b7(v124,v125,v126,v127,v128,v129,v130,v131,v132,v133,v134,v135,v136,v155)
block b7(v139:readbuf,v140:mutbuf,v141:mutbuf,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v153:bool)
  branch v153 b9(v139,v140,v141,v142,v143,v144,v145,v146,v147,v148,v149,v150,v151,v153) b8(v139,v140,v141,v142,v143,v144,v145,v146,v147,v148,v149,v150,v151)
block b8(v156:readbuf,v157:mutbuf,v158:mutbuf,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v186:u64 = const() {"value":4096}
  v188:usize = const() {"value":72}
  v189:u8 = buffer.load(v158,v188)
  v190:u64 = int.cast(v189) {"mode":"wrap"}
  v191:u64 = const() {"value":320}
  v192:u64 = int.mul.wrap(v190,v191)
  v193:u64 = int.add.wrap(v186,v192)
  v194:u64 = const() {"value":264}
  v195:u64 = int.add.wrap(v193,v194)
  v196:u64 = call(v158,v195) {"function":"f37"}
  v197:u64 = int.add.wrap(v159,v196)
  v198:bool = compare.eq(v168,v197)
  jump b9(v156,v157,v158,v159,v160,v161,v162,v163,v164,v165,v166,v167,v168,v198)
block b9(v171:readbuf,v172:mutbuf,v173:mutbuf,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64,v185:bool)
  branch v185 b10(v171,v172,v173) b11(v171,v172,v173,v174,v175,v176,v177,v178,v179,v180,v181,v182,v183)
block b10(v199:readbuf,v200:mutbuf,v201:mutbuf)
  v227:u64 = const() {"value":42}
  v228:u64 = call(v201,v227) {"function":"f35"}
  ret(v228)
block b11(v213:readbuf,v214:mutbuf,v215:mutbuf,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64)
  v229:u64 = const() {"value":1048576}
  v230:u64 = const() {"value":320}
  v231:u64 = int.mul.wrap(v225,v230)
  v232:u64 = int.add.wrap(v229,v231)
  v233:u64 = const() {"value":24}
  v234:u64 = int.add.wrap(v232,v233)
  v235:u64 = call(v215,v234) {"function":"f37"}
  v236:u64 = const() {"value":0}
  v237:bool = compare.eq(v235,v236)
  branch v237 b12(v213,v214,v215,v216,v217,v218,v219,v220,v221,v222,v223,v224,v225) b1(v213,v214,v215,v216,v217,v218,v219,v220,v221,v222,v223,v224)
block b12(v238:readbuf,v239:mutbuf,v240:mutbuf,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64)
  v266:u64 = const() {"value":0}
  jump b14(v238,v239,v240,v241,v242,v243,v244,v245,v246,v247,v248,v249,v250,v266)
block b14(v267:readbuf,v268:mutbuf,v269:mutbuf,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64,v276:u64,v277:u64,v278:u64,v279:u64,v280:u64)
  v281:bool = compare.lt(v280,v278)
  branch v281 b15(v267,v268,v269,v270,v271,v272,v273,v274,v275,v276,v277,v278,v279,v280) b16(v267,v268,v269,v270,v271,v272,v273,v274,v275,v276,v277,v278,v279)
block b15(v282:readbuf,v283:mutbuf,v284:mutbuf,v285:u64,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64,v294:u64,v295:u64)
  v310:u64 = const() {"value":2031616}
  v311:u64 = const() {"value":16}
  v312:u64 = int.mul.wrap(v295,v311)
  v313:u64 = int.add.wrap(v310,v312)
  v314:u64 = const() {"value":8}
  v315:u64 = int.add.wrap(v313,v314)
  v316:u64 = call(v284,v315) {"function":"f37"}
  v317:u64 = const() {"value":1}
  v318:u64 = int.add.wrap(v294,v317)
  v319:bool = compare.eq(v316,v318)
  branch v319 b17(v282,v283,v284,v285,v286,v287,v288,v289,v290,v291,v292,v293,v294,v295) b19(v282,v283,v284,v285,v286,v287,v288,v289,v290,v291,v292,v293,v294,v295)
block b16(v296:readbuf,v297:mutbuf,v298:mutbuf,v299:u64,v300:u64,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64)
  v370:u64 = const() {"value":0}
  v371:u64 = const() {"value":1048576}
  v372:u64 = const() {"value":320}
  v373:u64 = int.mul.wrap(v308,v372)
  v374:u64 = int.add.wrap(v371,v373)
  v375:u64 = call(v298,v374) {"function":"f37"}
  v376:u64 = call(v298,v370,v375) {"function":"f38"}
  v377:u64 = const() {"value":80}
  v378:u64 = call(v298,v377,v308) {"function":"f38"}
  v379:u64 = const() {"value":96}
  v380:u64 = int.sub.wrap(v308,v299)
  v381:u64 = call(v298,v379,v380) {"function":"f38"}
  v382:u64 = const() {"value":112}
  v383:u64 = call(v298,v382,v370) {"function":"f38"}
  v384:u64 = const() {"value":248}
  v385:u64 = const() {"value":4}
  v386:u64 = call(v298,v384,v385) {"function":"f38"}
  v387:u64 = const() {"value":224}
  v388:u64 = call(v298,v387,v370) {"function":"f38"}
  v389:u64 = const() {"value":344}
  v390:u64 = call(v298,v389,v370) {"function":"f36"}
  v391:u64 = call(v296,v298) {"function":"f30"}
  v392:u64 = call(v296,v297,v298) {"function":"f3"}
  jump b1(v296,v297,v298,v299,v300,v301,v302,v303,v304,v305,v306,v307)
block b17(v320:readbuf,v321:mutbuf,v322:mutbuf,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64,v328:u64,v329:u64,v330:u64,v331:u64,v332:u64,v333:u64)
  v348:u64 = const() {"value":2031616}
  v349:u64 = const() {"value":16}
  v350:u64 = int.mul.wrap(v333,v349)
  v351:u64 = int.add.wrap(v348,v350)
  v352:u64 = const() {"value":0}
  v353:u64 = call(v322,v351,v352) {"function":"f36"}
  jump b19(v320,v321,v322,v323,v324,v325,v326,v327,v328,v329,v330,v331,v332,v333)
block b19(v354:readbuf,v355:mutbuf,v356:mutbuf,v357:u64,v358:u64,v359:u64,v360:u64,v361:u64,v362:u64,v363:u64,v364:u64,v365:u64,v366:u64,v367:u64)
  v368:u64 = const() {"value":1}
  v369:u64 = int.add.wrap(v367,v368)
  jump b14(v354,v355,v356,v357,v358,v359,v360,v361,v362,v363,v364,v365,v366,v369)
block b21(v422:readbuf,v423:mutbuf,v424:mutbuf,v425:u64,v426:u64,v435:u64)
  v436:bool = compare.lt(v435,v426)
  branch v436 b22(v422,v423,v424,v425,v426,v435) b23(v422,v423,v424)
block b22(v437:readbuf,v438:mutbuf,v439:mutbuf,v440:u64,v441:u64,v450:u64)
  v465:u64 = const() {"value":1048576}
  v466:u64 = int.add.wrap(v440,v450)
  v467:u64 = const() {"value":320}
  v468:u64 = int.mul.wrap(v466,v467)
  v469:u64 = int.add.wrap(v465,v468)
  v470:u64 = const() {"value":24}
  v471:u64 = int.add.wrap(v469,v470)
  v472:u64 = call(v439,v471) {"function":"f37"}
  v473:u64 = const() {"value":1}
  v474:bool = compare.ne(v472,v473)
  branch v474 b24(v437,v438,v439) b25(v437,v438,v439,v440,v441,v450)
block b23(v451:readbuf,v452:mutbuf,v453:mutbuf)
  v507:u64 = const() {"value":0}
  ret(v507)
block b24(v475:readbuf,v476:mutbuf,v477:mutbuf)
  v503:u64 = const() {"value":43}
  v504:u64 = call(v477,v503) {"function":"f35"}
  ret(v504)
block b25(v489:readbuf,v490:mutbuf,v491:mutbuf,v492:u64,v493:u64,v502:u64)
  v505:u64 = const() {"value":1}
  v506:u64 = int.add.wrap(v502,v505)
  jump b21(v489,v490,v491,v492,v493,v506)
end
fn f12(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v2:usize = const() {"value":64}
  v3:u8 = buffer.load(v0,v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":0}
  jump b1(v0,v4,v5)
block b1(v6:mutbuf,v7:u64,v8:u64)
  v13:bool = compare.lt(v8,v7)
  branch v13 b2(v6,v7,v8) b3(v6,v7)
block b2(v14:mutbuf,v15:u64,v16:u64)
  v28:u64 = const() {"value":0}
  jump b4(v14,v15,v16,v28,v28)
block b3(v21:mutbuf,v22:u64)
  v239:u64 = const() {"value":0}
  jump b25(v21,v22,v239)
block b4(v29:mutbuf,v30:u64,v31:u64,v32:u64,v35:u64)
  v36:bool = compare.lt(v32,v30)
  branch v36 b5(v29,v30,v31,v32,v35) b6(v29,v30,v31,v35)
block b5(v37:mutbuf,v38:u64,v39:u64,v40:u64,v43:u64)
  v51:u64 = const() {"value":0}
  v52:bool = compare.eq(v39,v51)
  branch v52 b8(v37,v38,v39,v40,v43,v52) b7(v37,v38,v39,v40,v43)
block b6(v44:mutbuf,v45:u64,v46:u64,v50:u64)
  v220:u64 = const() {"value":0}
  v221:bool = compare.eq(v50,v220)
  branch v221 b23(v44) b24(v44,v45,v46)
block b7(v53:mutbuf,v54:u64,v55:u64,v56:u64,v59:u64)
  v69:u64 = const() {"value":2710016}
  v70:u64 = const() {"value":8}
  v71:u64 = int.mul.wrap(v56,v70)
  v72:u64 = int.add.wrap(v69,v71)
  v73:u64 = call(v53,v72) {"function":"f37"}
  v74:u64 = const() {"value":0}
  v75:bool = compare.eq(v73,v74)
  jump b8(v53,v54,v55,v56,v59,v75)
block b8(v61:mutbuf,v62:u64,v63:u64,v64:u64,v67:u64,v68:bool)
  branch v68 b9(v61,v62,v63,v64,v67) b22(v61,v62,v63,v64,v67)
block b9(v76:mutbuf,v77:u64,v78:u64,v79:u64,v82:u64)
  v90:u64 = const() {"value":1}
  v91:u64 = const() {"value":0}
  jump b11(v76,v77,v78,v79,v91,v90,v82)
block b11(v92:mutbuf,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v99:u64 = const() {"value":192}
  v100:bool = compare.lt(v96,v99)
  branch v100 b12(v92,v93,v94,v95,v96,v97,v98) b13(v92,v93,v94,v95,v97,v98)
block b12(v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64)
  v115:u64 = const() {"value":2673152}
  v116:u64 = const() {"value":192}
  v117:u64 = int.mul.wrap(v104,v116)
  v118:u64 = int.add.wrap(v115,v117)
  v119:u64 = int.add.wrap(v118,v105)
  v120:usize = int.cast(v119) {"mode":"wrap"}
  v121:u8 = buffer.load(v101,v120)
  v122:u64 = int.cast(v121) {"mode":"wrap"}
  v123:u64 = const() {"value":0}
  v124:bool = compare.ne(v122,v123)
  branch v124 b14(v101,v102,v103,v104,v105,v106,v107) b18(v101,v102,v103,v104,v105,v106,v107)
block b13(v108:mutbuf,v109:u64,v110:u64,v111:u64,v113:u64,v114:u64)
  v173:u64 = const() {"value":1}
  v174:bool = compare.eq(v113,v173)
  branch v174 b19(v108,v109,v110,v111,v114) b22(v108,v109,v110,v111,v114)
block b14(v125:mutbuf,v126:u64,v127:u64,v128:u64,v129:u64,v130:u64,v131:u64)
  v139:bool = compare.ge(v129,v126)
  branch v139 b16(v125) b17(v125,v126,v127,v128,v129,v130,v131)
block b16(v140:mutbuf)
  v154:u64 = const() {"value":55}
  v155:u64 = call(v140,v154) {"function":"f35"}
  ret(v155)
block b17(v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64)
  v156:u64 = const() {"value":2710016}
  v157:u64 = const() {"value":8}
  v158:u64 = int.mul.wrap(v151,v157)
  v159:u64 = int.add.wrap(v156,v158)
  v160:u64 = call(v147,v159) {"function":"f37"}
  v161:u64 = const() {"value":0}
  v162:bool = compare.eq(v160,v161)
  v163:u64 = select(v162,v161,v152)
  jump b18(v147,v148,v149,v150,v151,v163,v153)
block b18(v164:mutbuf,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64)
  v171:u64 = const() {"value":1}
  v172:u64 = int.add.wrap(v168,v171)
  jump b11(v164,v165,v166,v167,v172,v169,v170)
block b19(v175:mutbuf,v176:u64,v177:u64,v178:u64,v181:u64)
  v189:u64 = const() {"value":2710016}
  v190:u64 = const() {"value":8}
  v191:u64 = int.mul.wrap(v178,v190)
  v192:u64 = int.add.wrap(v189,v191)
  v193:u64 = const() {"value":1}
  v194:u64 = call(v175,v192,v193) {"function":"f36"}
  jump b22(v175,v176,v177,v178,v181)
block b22(v202:mutbuf,v203:u64,v204:u64,v205:u64,v208:u64)
  v209:u64 = const() {"value":2710016}
  v210:u64 = const() {"value":8}
  v211:u64 = int.mul.wrap(v205,v210)
  v212:u64 = int.add.wrap(v209,v211)
  v213:u64 = call(v202,v212) {"function":"f37"}
  v214:u64 = const() {"value":0}
  v215:bool = compare.eq(v213,v214)
  v216:u64 = const() {"value":1}
  v217:u64 = int.add.wrap(v208,v216)
  v218:u64 = select(v215,v217,v208)
  v219:u64 = int.add.wrap(v205,v216)
  jump b4(v202,v203,v204,v219,v218)
block b23(v222:mutbuf)
  v236:u64 = const() {"value":0}
  ret(v236)
block b24(v229:mutbuf,v230:u64,v231:u64)
  v237:u64 = const() {"value":1}
  v238:u64 = int.add.wrap(v231,v237)
  jump b1(v229,v230,v238)
block b25(v240:mutbuf,v241:u64,v243:u64)
  v247:bool = compare.lt(v243,v241)
  branch v247 b26(v240,v241,v243) b27(v240)
block b26(v248:mutbuf,v249:u64,v251:u64)
  v262:u64 = const() {"value":2710016}
  v263:u64 = const() {"value":8}
  v264:u64 = int.mul.wrap(v251,v263)
  v265:u64 = int.add.wrap(v262,v264)
  v266:u64 = call(v248,v265) {"function":"f37"}
  v267:u64 = const() {"value":0}
  v268:bool = compare.eq(v266,v267)
  branch v268 b28(v248,v249,v251) b29(v248,v249,v251,v268)
block b27(v255:mutbuf)
  v307:u64 = const() {"value":0}
  ret(v307)
block b28(v269:mutbuf,v270:u64,v272:u64)
  v285:u64 = const() {"value":1032}
  v286:u64 = call(v269,v285) {"function":"f37"}
  v287:u64 = const() {"value":0}
  v288:bool = compare.eq(v286,v287)
  jump b29(v269,v270,v272,v288)
block b29(v277:mutbuf,v278:u64,v280:u64,v284:bool)
  branch v284 b30(v277) b31(v277,v278,v280)
block b30(v289:mutbuf)
  v303:u64 = const() {"value":56}
  v304:u64 = call(v289,v303) {"function":"f35"}
  ret(v304)
block b31(v296:mutbuf,v297:u64,v299:u64)
  v305:u64 = const() {"value":1}
  v306:u64 = int.add.wrap(v299,v305)
  jump b25(v296,v297,v306)
end
fn f13(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":85}
  v3:u64 = call(v0,v1,v2) {"function":"f25"}
  v4:u64 = const() {"value":72}
  v5:u64 = call(v0,v1,v4) {"function":"f25"}
  v6:u64 = const() {"value":137}
  v7:u64 = call(v0,v1,v6) {"function":"f25"}
  v8:u64 = const() {"value":229}
  v9:u64 = call(v0,v1,v8) {"function":"f25"}
  v10:u64 = call(v0,v1,v4) {"function":"f25"}
  v11:u64 = const() {"value":131}
  v12:u64 = call(v0,v1,v11) {"function":"f25"}
  v13:u64 = const() {"value":236}
  v14:u64 = call(v0,v1,v13) {"function":"f25"}
  v15:u64 = const() {"value":64}
  v16:u64 = call(v0,v1,v15) {"function":"f25"}
  v17:u64 = const() {"value":7}
  v18:u64 = const() {"value":5}
  v19:u64 = const() {"value":18446744073709551552}
  v20:u64 = call(v0,v1,v6,v17,v18,v19) {"function":"f20"}
  v21:u64 = const() {"value":6}
  v22:u64 = const() {"value":18446744073709551560}
  v23:u64 = call(v0,v1,v6,v21,v18,v22) {"function":"f20"}
  v24:u64 = const() {"value":2}
  v25:u64 = const() {"value":18446744073709551568}
  v26:u64 = call(v0,v1,v6,v24,v18,v25) {"function":"f20"}
  v27:u64 = const() {"value":1}
  v28:u64 = const() {"value":18446744073709551576}
  v29:u64 = call(v0,v1,v6,v27,v18,v28) {"function":"f20"}
  v30:u64 = const() {"value":76}
  v31:u64 = call(v0,v1,v30) {"function":"f25"}
  v32:u64 = call(v0,v1,v6) {"function":"f25"}
  v33:u64 = const() {"value":133}
  v34:u64 = call(v0,v1,v33) {"function":"f25"}
  v35:u64 = const() {"value":18446744073709551584}
  v36:u64 = call(v0,v1,v35) {"function":"f24"}
  v37:u64 = call(v0,v1,v30) {"function":"f25"}
  v38:u64 = call(v0,v1,v6) {"function":"f25"}
  v39:u64 = const() {"value":141}
  v40:u64 = call(v0,v1,v39) {"function":"f25"}
  v41:u64 = const() {"value":18446744073709551592}
  v42:u64 = call(v0,v1,v41) {"function":"f24"}
  staged:u64 = call(v0,v1) {"function":"borrow_arguments"}
  v43:u64 = call(v0,v1,v39,v17,v18,v19) {"function":"f20"}
  v44:u64 = const() {"value":18446744073709551608}
  v45:u64 = call(v0,v1,v39,v21,v18,v44) {"function":"f20"}
  v46:u64 = const() {"value":1032}
  v47:u64 = call(v1,v46) {"function":"f37"}
  v48:bool = compare.eq(v47,v27)
  branch v48 b1(v0,v1) b3(v0,v1)
block b1(v49:mutbuf,v50:mutbuf)
  v53:u64 = const() {"value":186}
  v54:u64 = call(v49,v50,v53) {"function":"f25"}
  v55:u64 = const() {"value":4194208}
  v56:u64 = call(v49,v50,v55) {"function":"f24"}
  jump b3(v49,v50)
block b3(v57:mutbuf,v58:mutbuf)
  v59:u64 = const() {"value":232}
  v60:u64 = call(v57,v58,v59) {"function":"f25"}
  v61:u64 = const() {"value":1}
  v62:u64 = const() {"value":0}
  selected_target:u64 = call(v58) {"function":"borrow_destination"}
  v63:u64 = call(v57,v58,v61,selected_target) {"function":"f21"}
  v64:u64 = const() {"value":139}
  v65:u64 = const() {"value":5}
  v66:u64 = const() {"value":18446744073709551608}
  v67:u64 = call(v57,v58,v64,v62,v65,v66) {"function":"f20"}
  copied_word:u64 = call(v57,v58) {"function":"borrow_result"}
  v68:u64 = const() {"value":201}
  v69:u64 = call(v57,v58,v68) {"function":"f25"}
  v70:u64 = const() {"value":195}
  v71:u64 = call(v57,v58,v70) {"function":"f25"}
  ret(v62)
end
fn f14(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v3:usize = const() {"value":48}
  v4:u8 = buffer.load(v1,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:mutbuf,v9:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v10:mutbuf,v11:mutbuf)
  v13:u64 = const() {"value":4096}
  v15:usize = const() {"value":72}
  v16:u8 = buffer.load(v11,v15)
  v17:u64 = int.cast(v16) {"mode":"wrap"}
  v18:u64 = const() {"value":320}
  v19:u64 = int.mul.wrap(v17,v18)
  v20:u64 = int.add.wrap(v13,v19)
  v21:u64 = const() {"value":56}
  v22:u64 = call(v11,v21) {"function":"f39"}
  v23:u64 = call(v11,v20,v22) {"function":"f36"}
  v24:u64 = const() {"value":3850979413}
  v25:u64 = const() {"value":4}
  v26:u64 = call(v10,v11,v24,v25) {"function":"f45"}
  v27:u64 = call(v11) {"function":"f15"}
  v28:u64 = const() {"value":1032}
  v29:u64 = call(v11,v28) {"function":"f37"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b3(v10,v11,v20,v27) b5(v10,v11,v20,v27)
block b3(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64)
  v40:u64 = const() {"value":60033}
  v41:u64 = const() {"value":2}
  v42:u64 = call(v32,v33,v40,v41) {"function":"f45"}
  v43:u64 = const() {"value":16}
  v44:u64 = int.add.wrap(v35,v43)
  v45:u64 = call(v32,v33,v44) {"function":"f24"}
  v46:u64 = const() {"value":185533043}
  v47:u64 = const() {"value":4}
  v48:u64 = call(v32,v33,v46,v47) {"function":"f45"}
  jump b5(v32,v33,v34,v35)
block b5(v49:mutbuf,v50:mutbuf,v51:u64,v52:u64)
  jump b6(v49,v50,v51,v52)
block b6(v54:mutbuf,v55:mutbuf,v56:u64,v57:u64)
  v59:u64 = const() {"value":0}
  v60:bool = compare.gt(v57,v59)
  branch v60 b7(v54,v55,v56,v57) b8(v54,v55,v56)
block b7(v61:mutbuf,v62:mutbuf,v63:u64,v64:u64)
  v71:u64 = const() {"value":4096}
  v72:bool = compare.gt(v64,v71)
  v73:u64 = select(v72,v71,v64)
  v74:u64 = const() {"value":15499592}
  v75:u64 = const() {"value":3}
  v76:u64 = call(v61,v62,v74,v75) {"function":"f45"}
  v77:u64 = call(v61,v62,v73) {"function":"f24"}
  v78:u64 = const() {"value":604277576}
  v79:u64 = const() {"value":4}
  v80:u64 = call(v61,v62,v78,v79) {"function":"f45"}
  v81:u64 = int.sub.wrap(v64,v73)
  jump b6(v61,v62,v63,v81)
block b8(v66:mutbuf,v67:mutbuf,v68:u64)
  v82:u64 = const() {"value":137}
  v83:u64 = const() {"value":6}
  v84:u64 = const() {"value":5}
  v85:u64 = const() {"value":18446744073709551608}
  v86:u64 = call(v66,v67,v82,v83,v84,v85) {"function":"f20"}
  v87:u64 = const() {"value":1032}
  v88:u64 = call(v67,v87) {"function":"f37"}
  v89:u64 = const() {"value":1}
  v90:bool = compare.eq(v88,v89)
  branch v90 b9(v66,v67,v68) b11(v66,v67,v68)
block b9(v91:mutbuf,v92:mutbuf,v93:u64)
  v101:u64 = const() {"value":137}
  v102:u64 = const() {"value":2}
  v103:u64 = const() {"value":5}
  v106:u64 = const() {"value":18446744073709551600}
  v107:u64 = call(v91,v92,v101,v102,v103,v106) {"function":"f20"}
  jump b11(v91,v92,v93)
block b11(v108:mutbuf,v109:mutbuf,v110:u64)
  v113:u64 = const() {"value":0}
  jump b12(v108,v109,v110,v113)
block b12(v114:mutbuf,v115:mutbuf,v116:u64,v119:u64)
  v121:u64 = const() {"value":24}
  v122:u64 = int.add.wrap(v116,v121)
  v123:u64 = call(v115,v122) {"function":"f37"}
  v124:bool = compare.lt(v119,v123)
  branch v124 b13(v114,v115,v116,v119) b14(v114,v115,v116)
block b13(v125:mutbuf,v126:mutbuf,v127:u64,v130:u64)
  v143:u64 = call(v127,v130) {"function":"param_type_at"}
  v144:u64 = call(v126,v143) {"function":"f37"}
  v145:u64 = const() {"value":139}
  v146:u64 = const() {"value":0}
  v147:u64 = const() {"value":7}
  v148:u64 = const() {"value":16}
  v149:u64 = int.mul.wrap(v130,v148)
  v150:u64 = call(v125,v126,v145,v146,v147,v149) {"function":"f20"}
  v151:u64 = call(v125,v126,v130,v146) {"function":"f18"}
  v152:u64 = const() {"value":6}
  v153:bool = compare.ge(v144,v152)
  v154:u64 = const() {"value":9}
  v155:bool = compare.le(v144,v154)
  v156:bool = bool.and(v153,v155)
  branch v156 b15(v125,v126,v127,v130) b17(v125,v126,v127,v130)
block b14(v132:mutbuf,v133:mutbuf,v134:u64)
  v190:u64 = const() {"value":264}
  v191:u64 = int.add.wrap(v134,v190)
  v192:u64 = call(v133,v191) {"function":"f37"}
  v193:u64 = const() {"value":0}
  v194:bool = compare.ne(v192,v193)
  branch v194 b18(v132,v133,v134) b20(v132,v133)
block b15(v157:mutbuf,v158:mutbuf,v159:u64,v162:u64)
  v171:u64 = const() {"value":139}
  v172:u64 = const() {"value":0}
  v173:u64 = const() {"value":7}
  v174:u64 = const() {"value":16}
  v175:u64 = int.mul.wrap(v162,v174)
  v176:u64 = const() {"value":8}
  v177:u64 = int.add.wrap(v175,v176)
  v178:u64 = call(v157,v158,v171,v172,v173,v177) {"function":"f20"}
  v179:u64 = const() {"value":1}
  v180:u64 = call(v157,v158,v162,v179) {"function":"f18"}
  jump b17(v157,v158,v159,v162)
block b17(v181:mutbuf,v182:mutbuf,v183:u64,v186:u64)
  v188:u64 = const() {"value":1}
  v189:u64 = int.add.wrap(v186,v188)
  jump b12(v181,v182,v183,v189)
block b18(v195:mutbuf,v196:mutbuf,v197:u64)
  v209:u64 = const() {"value":233}
  v210:u64 = call(v195,v196,v209) {"function":"f25"}
  v211:u64 = const() {"value":2}
  v212:u64 = const() {"value":8}
  v213:u64 = int.add.wrap(v197,v212)
  v214:u64 = call(v196,v213) {"function":"f37"}
  v215:u64 = const() {"value":264}
  v216:u64 = int.add.wrap(v197,v215)
  v217:u64 = call(v196,v216) {"function":"f37"}
  v218:u64 = int.add.wrap(v214,v217)
  v219:u64 = call(v195,v196,v211,v218) {"function":"f21"}
  jump b20(v195,v196)
block b20(v220:mutbuf,v221:mutbuf)
  v227:u64 = const() {"value":0}
  ret(v227)
end
fn f15(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v3:usize = const() {"value":72}
  v4:u8 = buffer.load(v0,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":320}
  v7:u64 = int.mul.wrap(v5,v6)
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = const() {"value":40}
  v10:u64 = int.add.wrap(v8,v9)
  v11:u64 = call(v0,v10) {"function":"f37"}
  v12:u64 = const() {"value":2}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = const() {"value":16}
  v15:u64 = int.mul.wrap(v13,v14)
  v16:u64 = const() {"value":576}
  v17:u64 = int.add.wrap(v15,v16)
  ret(v17)
end
fn f16(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v5,v2,v5) {"function":"f17"}
  v7:u64 = const() {"value":137}
  v8:u64 = const() {"value":5}
  v9:u64 = call(v1) {"function":"f15"}
  v10:u64 = int.sub.wrap(v5,v9)
  v11:u64 = const() {"value":16}
  v12:u64 = int.mul.wrap(v3,v11)
  v13:u64 = int.add.wrap(v10,v12)
  v14:u64 = call(v0,v1,v7,v5,v8,v13) {"function":"f20"}
  v15:u64 = const() {"value":6}
  v16:bool = compare.ge(v4,v15)
  v17:u64 = const() {"value":9}
  v18:bool = compare.le(v4,v17)
  v19:bool = bool.and(v16,v18)
  branch v19 b1(v0,v1,v2,v3) b3(v0,v1)
block b1(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64)
  v30:u64 = const() {"value":0}
  v31:u64 = const() {"value":1}
  v32:u64 = call(v20,v21,v30,v22,v31) {"function":"f17"}
  v33:u64 = const() {"value":137}
  v34:u64 = const() {"value":5}
  v35:u64 = call(v21) {"function":"f15"}
  v36:u64 = int.sub.wrap(v30,v35)
  v37:u64 = const() {"value":16}
  v38:u64 = int.mul.wrap(v23,v37)
  v39:u64 = int.add.wrap(v36,v38)
  v40:u64 = const() {"value":8}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v20,v21,v33,v30,v34,v41) {"function":"f20"}
  jump b3(v20,v21)
block b3(v43:mutbuf,v44:mutbuf)
  v48:u64 = const() {"value":0}
  ret(v48)
end
fn f17(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v2,v5)
  v7:u64 = const() {"value":4096}
  v8:bool = compare.lt(v3,v7)
  v9:bool = bool.and(v6,v8)
  v10:u64 = const() {"value":2}
  v11:bool = compare.lt(v4,v10)
  v12:bool = bool.and(v9,v11)
  branch v12 b1(v0,v1,v2,v3,v4) b7(v0,v1,v2,v3,v4)
block b1(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:u64 = const() {"value":1040560}
  v24:u64 = call(v14,v23) {"function":"f37"}
  v25:u64 = const() {"value":2}
  v26:u64 = int.mul.wrap(v16,v25)
  v27:u64 = int.add.wrap(v26,v17)
  v28:u64 = const() {"value":1}
  v29:u64 = int.add.wrap(v27,v28)
  v30:bool = compare.eq(v24,v29)
  branch v30 b3(v13,v14,v15,v16,v17) b4(v13,v14,v15,v16,v17,v30)
block b3(v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v43:u64 = const() {"value":1040568}
  v44:u64 = call(v32,v43) {"function":"f37"}
  v45:u64 = const() {"value":56}
  v46:u64 = call(v32,v45) {"function":"f39"}
  v47:bool = compare.eq(v44,v46)
  jump b4(v31,v32,v33,v34,v35,v47)
block b4(v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:bool)
  branch v42 b5(v37,v38) b7(v37,v38,v39,v40,v41)
block b5(v48:mutbuf,v49:mutbuf)
  v58:u64 = const() {"value":0}
  ret(v58)
block b7(v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v64:u64 = const() {"value":0}
  v65:bool = compare.eq(v63,v64)
  v66:u64 = const() {"value":4096}
  v67:bool = compare.lt(v62,v66)
  v68:bool = bool.and(v65,v67)
  branch v68 b8(v59,v60,v61,v62,v63) b12(v59,v60,v61,v62,v63)
block b8(v69:mutbuf,v70:mutbuf,v71:u64,v72:u64,v73:u64)
  v79:u64 = const() {"value":2997248}
  v80:u64 = int.add.wrap(v79,v72)
  v81:usize = int.cast(v80) {"mode":"wrap"}
  v82:u8 = buffer.load(v70,v81)
  v83:u64 = int.cast(v82) {"mode":"wrap"}
  v84:u64 = const() {"value":1}
  v85:bool = compare.eq(v83,v84)
  branch v85 b10(v69,v70,v71,v72) b12(v69,v70,v71,v72,v73)
block b10(v86:mutbuf,v87:mutbuf,v88:u64,v89:u64)
  v96:u64 = const() {"value":47176}
  v97:u64 = const() {"value":256}
  v98:u64 = int.mul.wrap(v88,v97)
  v99:u64 = int.add.wrap(v96,v98)
  v100:u64 = const() {"value":2}
  v101:u64 = call(v86,v87,v99,v100) {"function":"f45"}
  v102:u64 = const() {"value":2964480}
  v103:u64 = const() {"value":8}
  v104:u64 = int.mul.wrap(v89,v103)
  v105:u64 = int.add.wrap(v102,v104)
  v106:u64 = call(v87,v105) {"function":"f37"}
  v107:u64 = call(v86,v87,v106) {"function":"f23"}
  v108:u64 = const() {"value":0}
  ret(v108)
block b12(v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64)
  v114:u64 = const() {"value":139}
  v115:u64 = const() {"value":5}
  v118:u64 = const() {"value":18446744073709551584}
  v119:u64 = const() {"value":16}
  v120:u64 = int.mul.wrap(v112,v119)
  v121:u64 = int.sub.wrap(v118,v120)
  v122:u64 = const() {"value":8}
  v123:u64 = int.mul.wrap(v113,v122)
  v124:u64 = int.add.wrap(v121,v123)
  v125:u64 = call(v109,v110,v114,v111,v115,v124) {"function":"f20"}
  ret(v125)
end
fn f18(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":137}
  v5:u64 = const() {"value":0}
  v6:u64 = const() {"value":5}
  v8:u64 = const() {"value":18446744073709551584}
  v9:u64 = const() {"value":16}
  v10:u64 = int.mul.wrap(v2,v9)
  v11:u64 = int.sub.wrap(v8,v10)
  v12:u64 = const() {"value":8}
  v13:u64 = int.mul.wrap(v3,v12)
  v14:u64 = int.add.wrap(v11,v13)
  v15:u64 = call(v0,v1,v4,v5,v6,v14) {"function":"f20"}
  v16:u64 = const() {"value":1040560}
  v17:u64 = const() {"value":2}
  v18:u64 = int.mul.wrap(v2,v17)
  v19:u64 = int.add.wrap(v18,v3)
  v20:u64 = const() {"value":1}
  v21:u64 = int.add.wrap(v19,v20)
  v22:u64 = call(v1,v16,v21) {"function":"f36"}
  v23:u64 = const() {"value":1040568}
  v24:u64 = const() {"value":56}
  v25:u64 = call(v1,v24) {"function":"f39"}
  v26:u64 = call(v1,v23,v25) {"function":"f36"}
  ret(v5)
end
fn f19(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":14}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1,v2) b3(v0,v1,v2)
block b1(v5:mutbuf,v6:mutbuf,v7:u64)
  v11:u64 = const() {"value":3233681224}
  v12:u64 = const() {"value":4}
  v13:u64 = call(v5,v6,v11,v12) {"function":"f45"}
  jump b3(v5,v6,v7)
block b3(v14:mutbuf,v15:mutbuf,v16:u64)
  v17:u64 = const() {"value":15}
  v18:bool = compare.eq(v16,v17)
  branch v18 b4(v14,v15,v16) b6(v14,v15,v16)
block b4(v19:mutbuf,v20:mutbuf,v21:u64)
  v25:u64 = const() {"value":3233746760}
  v26:u64 = const() {"value":4}
  v27:u64 = call(v19,v20,v25,v26) {"function":"f45"}
  jump b6(v19,v20,v21)
block b6(v28:mutbuf,v29:mutbuf,v30:u64)
  v31:u64 = const() {"value":13}
  v32:bool = compare.eq(v30,v31)
  branch v32 b7(v28,v29,v30) b9(v28,v29,v30)
block b7(v33:mutbuf,v34:mutbuf,v35:u64)
  v39:u64 = const() {"value":12608328}
  v40:u64 = const() {"value":3}
  v41:u64 = call(v33,v34,v39,v40) {"function":"f45"}
  jump b9(v33,v34,v35)
block b9(v42:mutbuf,v43:mutbuf,v44:u64)
  v45:u64 = const() {"value":16}
  v46:bool = compare.eq(v44,v45)
  branch v46 b10(v42,v43,v44) b12(v42,v43,v44)
block b10(v47:mutbuf,v48:mutbuf,v49:u64)
  v53:u64 = const() {"value":49201}
  v54:u64 = const() {"value":2}
  v55:u64 = call(v47,v48,v53,v54) {"function":"f45"}
  jump b12(v47,v48,v49)
block b12(v56:mutbuf,v57:mutbuf,v58:u64)
  v59:u64 = const() {"value":4}
  v60:bool = compare.eq(v58,v59)
  branch v60 b13(v56,v57,v58) b15(v56,v57,v58)
block b13(v61:mutbuf,v62:mutbuf,v63:u64)
  v67:u64 = const() {"value":9544}
  v68:u64 = const() {"value":2}
  v69:u64 = call(v61,v62,v67,v68) {"function":"f45"}
  v70:u64 = const() {"value":255}
  v71:u64 = call(v61,v62,v70) {"function":"f24"}
  jump b15(v61,v62,v63)
block b15(v72:mutbuf,v73:mutbuf,v74:u64)
  v75:u64 = const() {"value":10}
  v76:bool = compare.eq(v74,v75)
  branch v76 b16(v72,v73,v74) b18(v72,v73,v74)
block b16(v77:mutbuf,v78:mutbuf,v79:u64)
  v83:u64 = const() {"value":9544}
  v84:u64 = const() {"value":2}
  v85:u64 = call(v77,v78,v83,v84) {"function":"f45"}
  v86:u64 = const() {"value":65535}
  v87:u64 = call(v77,v78,v86) {"function":"f24"}
  jump b18(v77,v78,v79)
block b18(v88:mutbuf,v89:mutbuf,v90:u64)
  v91:u64 = const() {"value":3}
  v92:bool = compare.eq(v90,v91)
  branch v92 b19(v88,v89,v90) b21(v88,v89,v90)
block b19(v93:mutbuf,v94:mutbuf,v95:u64)
  v99:u64 = const() {"value":49289}
  v100:u64 = const() {"value":2}
  v101:u64 = call(v93,v94,v99,v100) {"function":"f45"}
  jump b21(v93,v94,v95)
block b21(v102:mutbuf,v103:mutbuf,v104:u64)
  v105:u64 = const() {"value":5}
  v106:bool = compare.eq(v104,v105)
  branch v106 b22(v102,v103) b24(v102,v103)
block b22(v107:mutbuf,v108:mutbuf)
  v113:u64 = const() {"value":31490888}
  v114:u64 = const() {"value":4}
  v115:u64 = call(v107,v108,v113,v114) {"function":"f45"}
  jump b24(v107,v108)
block b24(v116:mutbuf,v117:mutbuf)
  v119:u64 = const() {"value":0}
  ret(v119)
end
fn f20(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":72}
  v7:u64 = call(v0,v1,v6) {"function":"f25"}
  v8:u64 = call(v0,v1,v2) {"function":"f25"}
  v9:u64 = const() {"value":128}
  v10:u64 = const() {"value":8}
  v11:u64 = int.mul.wrap(v3,v10)
  v12:u64 = int.add.wrap(v9,v11)
  v13:u64 = int.add.wrap(v12,v4)
  v14:u64 = call(v0,v1,v13) {"function":"f25"}
  v15:u64 = call(v0,v1,v5) {"function":"f24"}
  v16:u64 = const() {"value":0}
  ret(v16)
end
fn f21(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":224}
  v5:u64 = call(v1,v4) {"function":"f39"}
  v6:u64 = const() {"value":24000}
  v7:bool = compare.ge(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v2,v3,v5)
block b1(v8:mutbuf,v9:mutbuf)
  v18:u64 = const() {"value":44}
  v19:u64 = call(v9,v18) {"function":"f35"}
  ret(v19)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v21:usize = const() {"value":48}
  v22:u8 = buffer.load(v14,v21)
  v23:u64 = int.cast(v22) {"mode":"wrap"}
  v24:u64 = const() {"value":2}
  v25:bool = compare.eq(v23,v24)
  branch v25 b3(v13,v14,v15,v16,v17) b5(v13,v14,v17)
block b3(v26:mutbuf,v27:mutbuf,v28:u64,v29:u64,v30:u64)
  v36:u64 = const() {"value":2097152}
  v37:u64 = const() {"value":24}
  v38:u64 = int.mul.wrap(v30,v37)
  v39:u64 = int.add.wrap(v36,v38)
  v40:u64 = const() {"value":56}
  v41:u64 = call(v27,v40) {"function":"f39"}
  v42:u64 = call(v27,v39,v41) {"function":"f36"}
  v43:u64 = const() {"value":8}
  v44:u64 = int.add.wrap(v39,v43)
  v45:u64 = call(v27,v44,v28) {"function":"f36"}
  v46:u64 = const() {"value":16}
  v47:u64 = int.add.wrap(v39,v46)
  v48:u64 = call(v27,v47,v29) {"function":"f36"}
  jump b5(v26,v27,v30)
block b5(v49:mutbuf,v50:mutbuf,v53:u64)
  v54:u64 = const() {"value":224}
  v55:u64 = const() {"value":1}
  v56:u64 = int.add.wrap(v53,v55)
  v57:u64 = call(v50,v54,v56) {"function":"f38"}
  v58:u64 = const() {"value":0}
  v59:u64 = call(v49,v50,v58) {"function":"f24"}
  ret(v58)
end
fn f22(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:mutbuf,v4:mutbuf,v5:u64)
  v10:u64 = const() {"value":224}
  v11:u64 = call(v4,v10) {"function":"f39"}
  v12:bool = compare.lt(v5,v11)
  branch v12 b2(v3,v4,v5) b3(v3,v4)
block b2(v13:mutbuf,v14:mutbuf,v15:u64)
  v27:u64 = const() {"value":2097152}
  v28:u64 = const() {"value":24}
  v29:u64 = int.mul.wrap(v15,v28)
  v30:u64 = int.add.wrap(v27,v29)
  v31:u64 = call(v14,v30) {"function":"f37"}
  v32:u64 = const() {"value":8}
  v33:u64 = int.add.wrap(v30,v32)
  v34:u64 = call(v14,v33) {"function":"f37"}
  v35:u64 = const() {"value":16}
  v36:u64 = int.add.wrap(v30,v35)
  v37:u64 = call(v14,v36) {"function":"f37"}
  v38:u64 = const() {"value":3}
  v39:bool = compare.ne(v34,v38)
  branch v39 b4(v13,v14,v15,v31,v34,v37) b12(v13,v14,v15)
block b3(v20:mutbuf,v21:mutbuf)
  v125:u64 = const() {"value":0}
  ret(v125)
block b4(v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64)
  v54:u64 = const() {"value":4}
  v55:bool = compare.eq(v44,v54)
  branch v55 b6(v40,v41,v42,v43) b7(v40,v41,v42,v43,v44,v45)
block b6(v56:mutbuf,v57:mutbuf,v58:u64,v59:u64)
  v70:u64 = const() {"value":368}
  v71:u64 = call(v57,v70) {"function":"f37"}
  jump b11(v56,v57,v58,v59,v71)
block b7(v63:mutbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64)
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v67,v72)
  branch v73 b8(v63,v64,v65,v66,v68) b9(v63,v64,v65,v66,v68)
block b8(v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v79:u64)
  v88:u64 = const() {"value":4096}
  v89:u64 = const() {"value":320}
  v90:u64 = int.mul.wrap(v79,v89)
  v91:u64 = int.add.wrap(v88,v90)
  v92:u64 = call(v75,v91) {"function":"f37"}
  jump b11(v74,v75,v76,v77,v92)
block b9(v81:mutbuf,v82:mutbuf,v83:u64,v84:u64,v86:u64)
  v93:u64 = const() {"value":1048576}
  v94:u64 = const() {"value":320}
  v95:u64 = int.mul.wrap(v86,v94)
  v96:u64 = int.add.wrap(v93,v95)
  v97:u64 = call(v82,v96) {"function":"f37"}
  jump b11(v81,v82,v83,v84,v97)
block b11(v105:mutbuf,v106:mutbuf,v107:u64,v108:u64,v111:u64)
  v112:u64 = int.sub.wrap(v111,v108)
  v113:u64 = const() {"value":4}
  v114:u64 = int.sub.wrap(v112,v113)
  v115:u64 = call(v105,v108,v114) {"function":"f26"}
  jump b12(v105,v106,v107)
block b12(v116:mutbuf,v117:mutbuf,v118:u64)
  v123:u64 = const() {"value":1}
  v124:u64 = int.add.wrap(v118,v123)
  jump b1(v116,v117,v124)
end
fn f23(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  ret(v4)
end
fn f24(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":4}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  ret(v4)
end
fn f25(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":48}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.gt(v6,v7)
  branch v8 b1(v0,v1,v2,v6) b6(v0,v1)
block b1(v9:mutbuf,v10:mutbuf,v11:u64,v12:u64)
  v17:u64 = const() {"value":56}
  v18:u64 = call(v10,v17) {"function":"f39"}
  v19:u64 = const() {"value":2}
  v20:bool = compare.eq(v12,v19)
  branch v20 b3(v9,v10,v11,v18) b5(v9,v10,v18)
block b3(v21:mutbuf,v22:mutbuf,v23:u64,v25:u64)
  v31:usize = int.cast(v25) {"mode":"wrap"}
  v32:u8 = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store(v21,v31,v32)
  jump b5(v21,v22,v25)
block b5(v33:mutbuf,v34:mutbuf,v37:u64)
  v38:u64 = const() {"value":56}
  v39:u64 = const() {"value":1}
  v40:u64 = int.add.wrap(v37,v39)
  v41:u64 = call(v34,v38,v40) {"function":"f38"}
  jump b6(v33,v34)
block b6(v42:mutbuf,v43:mutbuf)
  v46:u64 = const() {"value":0}
  ret(v46)
end
fn f26(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":4}
  v9:bool = compare.lt(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = int.add.wrap(v11,v13)
  v19:u64 = const() {"value":255}
  v20:u64 = bit.and(v12,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  v22:u8 = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store(v10,v21,v22)
  v23:u64 = const() {"value":8}
  v24:u64 = int.shr.checked(v12,v23)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v13,v25)
  jump b1(v10,v11,v24,v26)
block b3(v14:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
end
fn f27(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":256}
  v4:bool = compare.eq(v2,v3)
  v5:u64 = const() {"value":260}
  v6:bool = compare.eq(v2,v5)
  v7:bool = bool.or(v4,v6)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf,v10:u64)
  v14:u64 = call(v8,v9,v10) {"function":"f116"}
  ret(v14)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v15:u64 = const() {"value":258}
  v16:bool = compare.eq(v13,v15)
  branch v16 b3(v11,v12) b4(v11,v12,v13)
block b3(v17:readbuf,v18:mutbuf)
  v23:u64 = const() {"value":0}
  v24:u64 = call(v17,v18,v23) {"function":"f118"}
  ret(v24)
block b4(v20:readbuf,v21:mutbuf,v22:u64)
  v25:u64 = const() {"value":16}
  v26:u64 = call(v21,v25) {"function":"f37"}
  v27:u64 = const() {"value":8}
  v28:u64 = call(v21,v27) {"function":"f39"}
  v29:bool = compare.ne(v28,v22)
  v30:u64 = const() {"value":45}
  v31:u64 = call(v29,v21,v30) {"function":"f110"}
  v32:u64 = const() {"value":40}
  v33:u64 = call(v21,v32) {"function":"f39"}
  v34:u64 = const() {"value":0}
  v35:bool = compare.eq(v33,v34)
  branch v35 b5(v20,v21,v26) b7(v20,v21,v26)
block b5(v36:readbuf,v37:mutbuf,v39:u64)
  v44:u64 = call(v36,v37) {"function":"f30"}
  jump b7(v36,v37,v39)
block b7(v45:readbuf,v46:mutbuf,v48:u64)
  ret(v48)
end
fn f28(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":24}
  v2:u64 = call(v0,v1) {"function":"f39"}
  v3:u64 = const() {"value":120}
  v4:u64 = call(v0,v3) {"function":"f39"}
  v5:bool = compare.ne(v2,v4)
  v6:u64 = const() {"value":55}
  v7:u64 = call(v5,v0,v6) {"function":"f110"}
  v8:u64 = const() {"value":0}
  ret(v8)
end
fn f29(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":24}
  v2:u64 = call(v0,v1) {"function":"f39"}
  v3:u64 = const() {"value":120}
  v4:u64 = call(v0,v3) {"function":"f39"}
  v5:bool = compare.le(v2,v4)
  v6:u64 = const() {"value":56}
  v7:u64 = call(v5,v0,v6) {"function":"f110"}
  v8:u64 = const() {"value":0}
  ret(v8)
end
fn f30(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"f39"}
  v4:u64 = const() {"value":120}
  v5:u64 = call(v1,v4,v3) {"function":"f38"}
  v6:usize = buffer.len(v0)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  jump b1(v0,v1,v3,v7,v2,v2)
block b1(v8:readbuf,v9:mutbuf,v10:u64,v11:u64,v14:u64,v15:u64)
  v17:bool = compare.lt(v10,v11)
  branch v17 b2(v8,v9,v10,v11,v14,v15) b3(v8,v9,v10,v11,v14,v15,v17)
block b2(v18:readbuf,v19:mutbuf,v20:u64,v21:u64,v24:u64,v25:u64)
  v38:usize = int.cast(v20) {"mode":"wrap"}
  v39:u8 = buffer.load(v18,v38)
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:u64 = const() {"value":32}
  v42:bool = compare.eq(v40,v41)
  jump b3(v18,v19,v20,v21,v24,v25,v42)
block b3(v28:readbuf,v29:mutbuf,v30:u64,v31:u64,v34:u64,v35:u64,v37:bool)
  branch v37 b4(v28,v29,v30,v31,v34,v35) b5(v28,v29,v30,v31,v34,v35)
block b4(v43:readbuf,v44:mutbuf,v45:u64,v46:u64,v49:u64,v50:u64)
  v61:u64 = const() {"value":1}
  v62:u64 = int.add.wrap(v45,v61)
  jump b1(v43,v44,v62,v46,v49,v50)
block b5(v52:readbuf,v53:mutbuf,v54:u64,v55:u64,v58:u64,v59:u64)
  v63:u64 = const() {"value":16}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v53,v63,v64) {"function":"f36"}
  v67:usize = const() {"value":32}
  v68:u8 = const() {"value":0}
  _ = buffer.store(v53,v67,v68)
  v69:u64 = const() {"value":24}
  v70:u64 = call(v53,v69,v54) {"function":"f38"}
  v71:bool = compare.eq(v54,v55)
  branch v71 b6(v52,v53,v54) b7(v52,v53,v54,v55,v58,v59)
block b6(v72:readbuf,v73:mutbuf,v74:u64)
  v90:u64 = const() {"value":8}
  v91:u64 = const() {"value":0}
  v92:u64 = call(v73,v90,v91) {"function":"f38"}
  v93:u64 = call(v73,v91,v74) {"function":"f38"}
  ret(v91)
block b7(v81:readbuf,v82:mutbuf,v83:u64,v84:u64,v87:u64,v88:u64)
  v94:usize = int.cast(v83) {"mode":"wrap"}
  v95:u8 = buffer.load(v81,v94)
  v96:u64 = int.cast(v95) {"mode":"wrap"}
  v97:u64 = const() {"value":10}
  v98:bool = compare.eq(v96,v97)
  v99:u64 = const() {"value":40}
  v100:bool = compare.eq(v96,v99)
  v101:bool = bool.or(v98,v100)
  v102:u64 = const() {"value":41}
  v103:bool = compare.eq(v96,v102)
  v104:bool = bool.or(v101,v103)
  v105:u64 = const() {"value":44}
  v106:bool = compare.eq(v96,v105)
  v107:bool = bool.or(v104,v106)
  v108:u64 = const() {"value":58}
  v109:bool = compare.eq(v96,v108)
  v110:bool = bool.or(v107,v109)
  v111:u64 = const() {"value":61}
  v112:bool = compare.eq(v96,v111)
  v113:bool = bool.or(v110,v112)
  v114:u64 = const() {"value":123}
  v115:bool = compare.eq(v96,v114)
  v116:bool = bool.or(v113,v115)
  v117:u64 = const() {"value":125}
  v118:bool = compare.eq(v96,v117)
  v119:bool = bool.or(v116,v118)
  v120:u64 = const() {"value":45}
  v121:bool = compare.eq(v96,v120)
  v122:bool = bool.or(v119,v121)
  v123:u64 = const() {"value":62}
  v124:bool = compare.eq(v96,v123)
  v125:bool = bool.or(v122,v124)
  v126:u64 = const() {"value":91}
  v127:bool = compare.eq(v96,v126)
  v128:bool = bool.or(v125,v127)
  v129:u64 = const() {"value":93}
  v130:bool = compare.eq(v96,v129)
  v131:bool = bool.or(v128,v130)
  branch v131 b8(v81,v82,v83,v96) b9(v81,v82,v83,v84,v96,v87,v88)
block b8(v132:readbuf,v133:mutbuf,v134:u64,v136:u64)
  v150:u64 = const() {"value":8}
  v151:u64 = call(v133,v150,v136) {"function":"f38"}
  v152:u64 = const() {"value":0}
  v153:u64 = const() {"value":1}
  v154:u64 = int.add.wrap(v134,v153)
  v155:u64 = call(v133,v152,v154) {"function":"f38"}
  ret(v152)
block b9(v141:readbuf,v142:mutbuf,v143:u64,v144:u64,v145:u64,v147:u64,v148:u64)
  v156:u64 = const() {"value":95}
  v157:bool = compare.eq(v145,v156)
  branch v157 b10(v141,v142,v143,v144,v145,v147,v148) b16(v141,v142,v143,v144,v145,v147,v148)
block b10(v158:readbuf,v159:mutbuf,v160:u64,v161:u64,v162:u64,v164:u64,v165:u64)
  v176:u64 = const() {"value":1}
  v177:u64 = int.add.wrap(v160,v176)
  v178:bool = compare.eq(v177,v161)
  branch v178 b13(v158,v159,v160,v161,v162,v164,v165,v178) b12(v158,v159,v160,v161,v162,v164,v165)
block b12(v179:readbuf,v180:mutbuf,v181:u64,v182:u64,v183:u64,v185:u64,v186:u64)
  v199:u64 = const() {"value":1}
  v200:u64 = int.add.wrap(v181,v199)
  v201:usize = int.cast(v200) {"mode":"wrap"}
  v202:u8 = buffer.load(v179,v201)
  v203:u64 = int.cast(v202) {"mode":"wrap"}
  v204:u64 = call(v203) {"function":"f32"}
  v205:u64 = const() {"value":0}
  v206:bool = compare.eq(v204,v205)
  jump b13(v179,v180,v181,v182,v183,v185,v186,v206)
block b13(v189:readbuf,v190:mutbuf,v191:u64,v192:u64,v193:u64,v195:u64,v196:u64,v198:bool)
  branch v198 b14(v189,v190,v191) b16(v189,v190,v191,v192,v193,v195,v196)
block b14(v207:readbuf,v208:mutbuf,v209:u64)
  v225:u64 = const() {"value":8}
  v226:u64 = const() {"value":95}
  v227:u64 = call(v208,v225,v226) {"function":"f38"}
  v228:u64 = const() {"value":0}
  v229:u64 = const() {"value":1}
  v230:u64 = int.add.wrap(v209,v229)
  v231:u64 = call(v208,v228,v230) {"function":"f38"}
  ret(v228)
block b16(v232:readbuf,v233:mutbuf,v234:u64,v235:u64,v236:u64,v238:u64,v239:u64)
  v241:u64 = const() {"value":34}
  v242:bool = compare.eq(v236,v241)
  branch v242 b17(v232,v233,v234,v235,v236,v239) b19(v232,v233,v234,v235,v236,v238,v239)
block b17(v243:readbuf,v244:mutbuf,v245:u64,v246:u64,v247:u64,v250:u64)
  v261:u64 = const() {"value":1}
  v263:usize = const() {"value":32}
  v264:u8 = const() {"value":1}
  _ = buffer.store(v244,v263,v264)
  v265:u64 = int.add.wrap(v245,v261)
  jump b19(v243,v244,v265,v246,v247,v261,v250)
block b19(v266:readbuf,v267:mutbuf,v268:u64,v269:u64,v270:u64,v272:u64,v273:u64)
  v275:u64 = const() {"value":0}
  v276:bool = compare.eq(v272,v275)
  v277:u64 = const() {"value":48}
  v278:bool = compare.ge(v270,v277)
  v279:bool = bool.and(v276,v278)
  v280:u64 = const() {"value":57}
  v281:bool = compare.le(v270,v280)
  v282:bool = bool.and(v279,v281)
  branch v282 b20(v266,v267,v268) b22(v266,v267,v268,v269,v268,v272,v273)
block b20(v283:readbuf,v284:mutbuf,v285:u64)
  v301:u64 = call(v283,v284,v285) {"function":"f31"}
  v302:u64 = const() {"value":8}
  v303:u64 = const() {"value":259}
  v304:u64 = call(v284,v302,v303) {"function":"f38"}
  v305:u64 = const() {"value":16}
  v306:u64 = call(v284,v305,v301) {"function":"f36"}
  v307:u64 = const() {"value":0}
  ret(v307)
block b22(v308:readbuf,v309:mutbuf,v310:u64,v311:u64,v313:u64,v314:u64,v315:u64)
  v317:bool = compare.lt(v310,v311)
  branch v317 b23(v308,v309,v310,v311,v313,v314,v315) b24(v308,v309,v310,v311,v313,v314,v315,v317)
block b23(v318:readbuf,v319:mutbuf,v320:u64,v321:u64,v323:u64,v324:u64,v325:u64)
  v338:usize = int.cast(v320) {"mode":"wrap"}
  v339:u8 = buffer.load(v318,v338)
  v340:u64 = int.cast(v339) {"mode":"wrap"}
  v341:u64 = call(v340) {"function":"f32"}
  v342:u64 = const() {"value":1}
  v343:bool = compare.eq(v341,v342)
  jump b24(v318,v319,v320,v321,v323,v324,v325,v343)
block b24(v328:readbuf,v329:mutbuf,v330:u64,v331:u64,v333:u64,v334:u64,v335:u64,v337:bool)
  branch v337 b25(v328,v329,v330,v331,v333,v334,v335) b26(v328,v329,v330,v331,v333,v334,v335)
block b25(v344:readbuf,v345:mutbuf,v346:u64,v347:u64,v349:u64,v350:u64,v351:u64)
  v362:u64 = const() {"value":1}
  v363:u64 = int.add.wrap(v346,v362)
  jump b22(v344,v345,v363,v347,v349,v350,v351)
block b26(v353:readbuf,v354:mutbuf,v355:u64,v356:u64,v358:u64,v359:u64,v360:u64)
  v364:bool = compare.eq(v358,v355)
  branch v364 b27(v353,v354) b28(v353,v354,v355,v356,v358,v359,v360)
block b27(v365:readbuf,v366:mutbuf)
  v383:u64 = const() {"value":46}
  v384:u64 = call(v366,v383) {"function":"f35"}
  ret(v384)
block b28(v374:readbuf,v375:mutbuf,v376:u64,v377:u64,v379:u64,v380:u64,v381:u64)
  v385:u64 = const() {"value":0}
  v386:u64 = call(v375,v385,v376) {"function":"f38"}
  v387:u64 = const() {"value":1}
  v388:bool = compare.eq(v380,v387)
  branch v388 b29(v374,v375,v376,v377,v379,v380,v381) b35(v374,v375,v376,v379,v380,v381)
block b29(v389:readbuf,v390:mutbuf,v391:u64,v392:u64,v394:u64,v395:u64,v396:u64)
  v407:bool = compare.ge(v391,v392)
  branch v407 b32(v389,v390,v391,v394,v395,v396,v407) b31(v389,v390,v391,v394,v395,v396)
block b31(v408:readbuf,v409:mutbuf,v410:u64,v413:u64,v414:u64,v415:u64)
  v428:usize = int.cast(v410) {"mode":"wrap"}
  v429:u8 = buffer.load(v408,v428)
  v430:u64 = int.cast(v429) {"mode":"wrap"}
  v431:u64 = const() {"value":34}
  v432:bool = compare.ne(v430,v431)
  jump b32(v408,v409,v410,v413,v414,v415,v432)
block b32(v418:readbuf,v419:mutbuf,v420:u64,v423:u64,v424:u64,v425:u64,v427:bool)
  branch v427 b33(v418,v419) b34(v418,v419,v420,v423,v424,v425)
block b33(v433:readbuf,v434:mutbuf)
  v451:u64 = const() {"value":47}
  v452:u64 = call(v434,v451) {"function":"f35"}
  ret(v452)
block b34(v442:readbuf,v443:mutbuf,v444:u64,v447:u64,v448:u64,v449:u64)
  v453:u64 = const() {"value":0}
  v454:u64 = const() {"value":1}
  v455:u64 = int.add.wrap(v444,v454)
  v456:u64 = call(v443,v453,v455) {"function":"f38"}
  jump b35(v442,v443,v444,v447,v448,v449)
block b35(v457:readbuf,v458:mutbuf,v459:u64,v462:u64,v463:u64,v464:u64)
  v466:u64 = int.sub.wrap(v459,v462)
  v467:u64 = const() {"value":2}
  v468:bool = compare.ge(v466,v467)
  branch v468 b36(v457,v458,v459,v462,v463,v464) b38(v457,v458,v459,v462,v463,v464)
block b36(v469:readbuf,v470:mutbuf,v471:u64,v474:u64,v475:u64,v476:u64)
  v487:usize = int.cast(v474) {"mode":"wrap"}
  v488:u8 = buffer.load(v469,v487)
  v489:u64 = int.cast(v488) {"mode":"wrap"}
  v490:u64 = const() {"value":1}
  v491:u64 = int.add.wrap(v474,v490)
  v492:usize = int.cast(v491) {"mode":"wrap"}
  v493:u8 = buffer.load(v469,v492)
  v494:u64 = int.cast(v493) {"mode":"wrap"}
  v495:u64 = const() {"value":118}
  v496:bool = compare.eq(v489,v495)
  v497:u64 = const() {"value":102}
  v498:bool = compare.eq(v489,v497)
  v499:bool = bool.or(v496,v498)
  v500:u64 = const() {"value":98}
  v501:bool = compare.eq(v489,v500)
  v502:bool = bool.or(v499,v501)
  v503:u64 = const() {"value":48}
  v504:bool = compare.ge(v494,v503)
  v505:bool = bool.and(v502,v504)
  v506:u64 = const() {"value":57}
  v507:bool = compare.le(v494,v506)
  v508:bool = bool.and(v505,v507)
  v509:u64 = const() {"value":261}
  v510:u64 = select(v508,v509,v476)
  jump b38(v469,v470,v471,v474,v475,v510)
block b38(v511:readbuf,v512:mutbuf,v513:u64,v516:u64,v517:u64,v518:u64)
  v520:u64 = const() {"value":0}
  v521:bool = compare.eq(v518,v520)
  branch v521 b39(v511,v512,v513,v516,v517) b41(v511,v512,v517,v518)
block b39(v522:readbuf,v523:mutbuf,v524:u64,v527:u64,v528:u64)
  v540:u64 = int.sub.wrap(v524,v527)
  v541:u64 = call(v522,v527,v540) {"function":"f33"}
  jump b41(v522,v523,v528,v541)
block b41(v542:readbuf,v543:mutbuf,v548:u64,v549:u64)
  v551:u64 = const() {"value":0}
  v552:bool = compare.eq(v549,v551)
  v553:u64 = const() {"value":261}
  v554:u64 = select(v552,v553,v549)
  v555:u64 = const() {"value":1}
  v556:bool = compare.eq(v548,v555)
  branch v556 b42(v542,v543,v554) b43(v542,v543,v554)
block b42(v557:readbuf,v558:mutbuf,v564:u64)
  v575:u64 = const() {"value":314}
  v576:bool = compare.ne(v564,v575)
  v577:u64 = const() {"value":315}
  v578:bool = compare.ne(v564,v577)
  v579:bool = bool.and(v576,v578)
  v580:u64 = const() {"value":316}
  v581:bool = compare.ne(v564,v580)
  v582:bool = bool.and(v579,v581)
  v583:u64 = const() {"value":388}
  v584:bool = compare.ne(v564,v583)
  v585:bool = bool.and(v582,v584)
  v586:u64 = const() {"value":317}
  v587:bool = compare.ne(v564,v586)
  v588:bool = bool.and(v585,v587)
  v589:u64 = const() {"value":261}
  v590:u64 = select(v588,v589,v564)
  jump b44(v557,v558,v590)
block b43(v566:readbuf,v567:mutbuf,v573:u64)
  v591:u64 = const() {"value":314}
  v592:bool = compare.eq(v573,v591)
  v593:u64 = const() {"value":315}
  v594:bool = compare.eq(v573,v593)
  v595:bool = bool.or(v592,v594)
  v596:u64 = const() {"value":316}
  v597:bool = compare.eq(v573,v596)
  v598:bool = bool.or(v595,v597)
  v599:u64 = const() {"value":388}
  v600:bool = compare.eq(v573,v599)
  v601:bool = bool.or(v598,v600)
  v602:u64 = const() {"value":317}
  v603:bool = compare.eq(v573,v602)
  v604:bool = bool.or(v601,v603)
  v605:u64 = const() {"value":261}
  v606:u64 = select(v604,v605,v573)
  jump b44(v566,v567,v606)
block b44(v607:readbuf,v608:mutbuf,v614:u64)
  v616:u64 = const() {"value":8}
  v617:u64 = call(v608,v616,v614) {"function":"f38"}
  v618:u64 = const() {"value":0}
  ret(v618)
end
fn f31(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v4,v5,v5,v5)
block b1(v6:readbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64,v13:u64)
  v14:bool = compare.lt(v8,v9)
  branch v14 b2(v6,v7,v8,v9,v10,v11,v13) b3(v6,v7,v8,v9,v10,v11,v13,v14)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v22:u64)
  v33:usize = int.cast(v17) {"mode":"wrap"}
  v34:u8 = buffer.load(v15,v33)
  v35:u64 = int.cast(v34) {"mode":"wrap"}
  v36:u64 = const() {"value":48}
  v37:bool = compare.ge(v35,v36)
  jump b3(v15,v16,v17,v18,v19,v20,v22,v37)
block b3(v24:readbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64,v31:u64,v32:bool)
  branch v32 b4(v24,v25,v26,v27,v28,v29,v31) b5(v24,v25,v26,v27,v28,v29,v31,v32)
block b4(v38:readbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64,v45:u64)
  v56:usize = int.cast(v40) {"mode":"wrap"}
  v57:u8 = buffer.load(v38,v56)
  v58:u64 = int.cast(v57) {"mode":"wrap"}
  v59:u64 = const() {"value":57}
  v60:bool = compare.le(v58,v59)
  jump b5(v38,v39,v40,v41,v42,v43,v45,v60)
block b5(v47:readbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v54:u64,v55:bool)
  branch v55 b6(v47,v48,v49,v50,v51,v52,v54) b7(v47,v48,v49,v51,v52,v54)
block b6(v61:readbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64,v66:u64,v68:u64)
  v77:usize = int.cast(v63) {"mode":"wrap"}
  v78:u8 = buffer.load(v61,v77)
  v79:u64 = int.cast(v78) {"mode":"wrap"}
  v80:u64 = const() {"value":48}
  v81:u64 = int.sub.wrap(v79,v80)
  v82:u64 = const() {"value":0}
  v83:bool = compare.eq(v66,v82)
  v84:u64 = select(v83,v81,v68)
  v85:u64 = const() {"value":1844674407370955161}
  v86:bool = compare.gt(v65,v85)
  v87:bool = compare.eq(v65,v85)
  v88:u64 = const() {"value":5}
  v89:bool = compare.gt(v81,v88)
  v90:bool = bool.and(v87,v89)
  v91:bool = bool.or(v86,v90)
  v92:u64 = const() {"value":52}
  v93:u64 = call(v91,v62,v92) {"function":"f110"}
  v94:u64 = const() {"value":10}
  v95:u64 = int.mul.wrap(v65,v94)
  v96:u64 = int.add.wrap(v95,v81)
  v97:u64 = const() {"value":1}
  v98:u64 = int.add.wrap(v63,v97)
  v99:u64 = int.add.wrap(v66,v97)
  jump b1(v61,v62,v98,v64,v96,v99,v84)
block b7(v69:readbuf,v70:mutbuf,v71:u64,v73:u64,v74:u64,v76:u64)
  v100:u64 = const() {"value":0}
  v101:bool = compare.eq(v74,v100)
  v102:u64 = const() {"value":1}
  v103:bool = compare.gt(v74,v102)
  v104:bool = compare.eq(v76,v100)
  v105:bool = bool.and(v103,v104)
  v106:bool = bool.or(v101,v105)
  v107:u64 = const() {"value":53}
  v108:u64 = call(v106,v70,v107) {"function":"f110"}
  v109:u64 = call(v70,v100,v71) {"function":"f38"}
  ret(v73)
end
fn f32(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":64}
  v2:bool = compare.lt(v0,v1)
  branch v2 b1(v0) b2(v0)
block b1(v3:u64)
  v5:u64 = const() {"value":288054454291267584}
  v6:u64 = int.shr.checked(v5,v3)
  v7:u64 = const() {"value":1}
  v8:u64 = bit.and(v6,v7)
  ret(v8)
block b2(v4:u64)
  v9:u64 = const() {"value":128}
  v10:bool = compare.lt(v4,v9)
  branch v10 b3(v4) b4()
block b3(v11:u64)
  v13:u64 = const() {"value":576460745995190270}
  v14:u64 = const() {"value":64}
  v15:u64 = int.sub.wrap(v11,v14)
  v16:u64 = int.shr.checked(v13,v15)
  v17:u64 = const() {"value":1}
  v18:u64 = bit.and(v16,v17)
  ret(v18)
block b4()
  v19:u64 = const() {"value":0}
  ret(v19)
end
fn f33(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":32}
  v4:bool = compare.gt(v2,v3)
  branch v4 b1(v0) b2(v0,v1,v2)
block b1(v5:readbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v8:readbuf,v9:u64,v10:u64)
  v12:u64 = const() {"value":0}
  jump b3(v8,v9,v10,v12,v12,v12,v12,v12)
block b3(v13:readbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64)
  v22:bool = compare.lt(v20,v15)
  branch v22 b4(v13,v14,v15,v16,v17,v18,v19,v20) b5(v13,v15,v16,v17,v18)
block b4(v23:readbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64)
  v41:u64 = int.add.wrap(v24,v30)
  v42:usize = int.cast(v41) {"mode":"wrap"}
  v43:u8 = buffer.load(v23,v42)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:u64 = const() {"value":8}
  v46:bool = compare.lt(v30,v45)
  branch v46 b6(v23,v24,v25,v26,v27,v28,v29,v30,v44) b7(v23,v24,v25,v26,v27,v28,v29,v30,v44)
block b5(v32:readbuf,v34:u64,v35:u64,v36:u64,v37:u64)
  v155:u64 = const() {"value":0}
  v156:u64 = const() {"value":2}
  v157:bool = compare.eq(v34,v156)
  branch v157 b15(v32,v35,v155) b16(v32,v34,v35,v36,v37,v155)
block b6(v47:readbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64)
  v65:u64 = const() {"value":8}
  v66:u64 = int.mul.wrap(v54,v65)
  v67:u64 = int.shl.checked(v55,v66)
  v68:u64 = bit.or(v50,v67)
  jump b14(v47,v48,v49,v68,v51,v52,v53,v54)
block b7(v56:readbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64)
  v69:u64 = const() {"value":16}
  v70:bool = compare.lt(v63,v69)
  branch v70 b8(v56,v57,v58,v59,v60,v61,v62,v63,v64) b9(v56,v57,v58,v59,v60,v61,v62,v63,v64)
block b8(v71:readbuf,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64)
  v89:u64 = const() {"value":8}
  v90:u64 = int.sub.wrap(v78,v89)
  v91:u64 = int.mul.wrap(v90,v89)
  v92:u64 = int.shl.checked(v79,v91)
  v93:u64 = bit.or(v75,v92)
  jump b14(v71,v72,v73,v74,v93,v76,v77,v78)
block b9(v80:readbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v94:u64 = const() {"value":24}
  v95:bool = compare.lt(v87,v94)
  branch v95 b10(v80,v81,v82,v83,v84,v85,v86,v87,v88) b11(v80,v81,v82,v83,v84,v85,v86,v87,v88)
block b10(v96:readbuf,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64)
  v114:u64 = const() {"value":16}
  v115:u64 = int.sub.wrap(v103,v114)
  v116:u64 = const() {"value":8}
  v117:u64 = int.mul.wrap(v115,v116)
  v118:u64 = int.shl.checked(v104,v117)
  v119:u64 = bit.or(v101,v118)
  jump b14(v96,v97,v98,v99,v100,v119,v102,v103)
block b11(v105:readbuf,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64)
  v120:u64 = const() {"value":24}
  v121:u64 = int.sub.wrap(v112,v120)
  v122:u64 = const() {"value":8}
  v123:u64 = int.mul.wrap(v121,v122)
  v124:u64 = int.shl.checked(v113,v123)
  v125:u64 = bit.or(v111,v124)
  jump b14(v105,v106,v107,v108,v109,v110,v125,v112)
block b14(v144:readbuf,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64)
  v153:u64 = const() {"value":1}
  v154:u64 = int.add.wrap(v151,v153)
  jump b3(v144,v145,v146,v147,v148,v149,v150,v154)
block b15(v158:readbuf,v161:u64,v167:u64)
  v178:u64 = const() {"value":28262}
  v179:bool = compare.eq(v161,v178)
  v180:u64 = const() {"value":303}
  v181:u64 = select(v179,v180,v167)
  v182:u64 = const() {"value":14453}
  v183:bool = compare.eq(v161,v182)
  v184:u64 = const() {"value":323}
  v185:u64 = select(v183,v184,v181)
  v186:u64 = const() {"value":14441}
  v187:bool = compare.eq(v161,v186)
  v188:u64 = const() {"value":333}
  v189:u64 = select(v187,v188,v185)
  ret(v189)
block b16(v168:readbuf,v170:u64,v171:u64,v172:u64,v173:u64,v177:u64)
  v190:u64 = const() {"value":3}
  v191:bool = compare.eq(v170,v190)
  branch v191 b17(v168,v171,v177) b18(v168,v170,v171,v172,v173,v177)
block b17(v192:readbuf,v195:u64,v201:u64)
  v212:u64 = const() {"value":6581861}
  v213:bool = compare.eq(v195,v212)
  v214:u64 = const() {"value":310}
  v215:u64 = select(v213,v214,v201)
  v216:u64 = const() {"value":7628146}
  v217:bool = compare.eq(v195,v216)
  v218:u64 = const() {"value":311}
  v219:u64 = select(v217,v218,v215)
  v220:u64 = const() {"value":3421813}
  v221:bool = compare.eq(v195,v220)
  v222:u64 = const() {"value":320}
  v223:u64 = select(v221,v222,v219)
  v224:u64 = const() {"value":3289973}
  v225:bool = compare.eq(v195,v224)
  v226:u64 = const() {"value":322}
  v227:u64 = select(v225,v226,v223)
  v228:u64 = const() {"value":3551605}
  v229:bool = compare.eq(v195,v228)
  v230:u64 = const() {"value":329}
  v231:u64 = select(v229,v230,v227)
  v232:u64 = const() {"value":3421801}
  v233:bool = compare.eq(v195,v232)
  v234:u64 = const() {"value":330}
  v235:u64 = select(v233,v234,v231)
  v236:u64 = const() {"value":3289961}
  v237:bool = compare.eq(v195,v236)
  v238:u64 = const() {"value":332}
  v239:u64 = select(v237,v238,v235)
  v240:u64 = const() {"value":3551593}
  v241:bool = compare.eq(v195,v240)
  v242:u64 = const() {"value":334}
  v243:u64 = select(v241,v242,v239)
  ret(v243)
block b18(v202:readbuf,v204:u64,v205:u64,v206:u64,v207:u64,v211:u64)
  v244:u64 = const() {"value":4}
  v245:bool = compare.eq(v204,v244)
  branch v245 b19(v202,v205,v211) b20(v202,v204,v205,v206,v207,v211)
block b19(v246:readbuf,v249:u64,v255:u64)
  v266:u64 = const() {"value":1684104562}
  v267:bool = compare.eq(v249,v266)
  v268:u64 = const() {"value":305}
  v269:u64 = select(v267,v268,v255)
  v270:u64 = const() {"value":1885434484}
  v271:bool = compare.eq(v249,v270)
  v272:u64 = const() {"value":307}
  v273:u64 = select(v271,v272,v269)
  v274:u64 = const() {"value":1886221674}
  v275:bool = compare.eq(v249,v274)
  v276:u64 = const() {"value":312}
  v277:u64 = select(v275,v276,v273)
  v278:u64 = const() {"value":1701080941}
  v279:bool = compare.eq(v249,v278)
  v280:u64 = const() {"value":315}
  v281:u64 = select(v279,v280,v277)
  v282:u64 = const() {"value":1885434487}
  v283:bool = compare.eq(v249,v282)
  v284:u64 = const() {"value":316}
  v285:u64 = select(v283,v284,v281)
  v286:u64 = const() {"value":1702195828}
  v287:bool = compare.eq(v249,v286)
  v288:u64 = const() {"value":318}
  v289:u64 = select(v287,v288,v285)
  v290:u64 = const() {"value":1819242338}
  v291:bool = compare.eq(v249,v290)
  v292:u64 = const() {"value":324}
  v293:u64 = select(v291,v292,v289)
  v294:u64 = const() {"value":1953066613}
  v295:bool = compare.eq(v249,v294)
  v296:u64 = const() {"value":335}
  v297:u64 = select(v295,v296,v293)
  v298:u64 = const() {"value":1819042147}
  v299:bool = compare.eq(v249,v298)
  v300:u64 = const() {"value":358}
  v301:u64 = select(v299,v300,v297)
  v302:u64 = const() {"value":1819047278}
  v303:bool = compare.eq(v249,v302)
  v304:u64 = const() {"value":389}
  v305:u64 = select(v303,v304,v301)
  v306:u64 = const() {"value":1919251317}
  v307:bool = compare.eq(v249,v306)
  v308:u64 = const() {"value":394}
  v309:u64 = select(v307,v308,v305)
  ret(v309)
block b20(v256:readbuf,v258:u64,v259:u64,v260:u64,v261:u64,v265:u64)
  v310:u64 = const() {"value":5}
  v311:bool = compare.eq(v258,v310)
  branch v311 b21(v256,v259,v265) b22(v256,v258,v259,v260,v261,v265)
block b21(v312:readbuf,v315:u64,v321:u64)
  v332:u64 = const() {"value":435744764535}
  v333:bool = compare.eq(v315,v332)
  v334:u64 = const() {"value":306}
  v335:u64 = select(v333,v334,v321)
  v336:u64 = const() {"value":521611275877}
  v337:bool = compare.eq(v315,v336)
  v338:u64 = const() {"value":308}
  v339:u64 = select(v337,v338,v335)
  v340:u64 = const() {"value":461229747298}
  v341:bool = compare.eq(v315,v340)
  v342:u64 = const() {"value":309}
  v343:u64 = select(v341,v342,v339)
  v344:u64 = const() {"value":435761734006}
  v345:bool = compare.eq(v315,v344)
  v346:u64 = const() {"value":314}
  v347:u64 = select(v345,v346,v343)
  v348:u64 = const() {"value":435728179558}
  v349:bool = compare.eq(v315,v348)
  v350:u64 = const() {"value":319}
  v351:u64 = select(v349,v350,v347)
  v352:u64 = const() {"value":435845428085}
  v353:bool = compare.eq(v315,v352)
  v354:u64 = const() {"value":321}
  v355:u64 = select(v353,v354,v351)
  v356:u64 = const() {"value":474214393955}
  v357:bool = compare.eq(v315,v356)
  v358:u64 = const() {"value":328}
  v359:u64 = select(v357,v358,v355)
  v360:u64 = const() {"value":435845428073}
  v361:bool = compare.eq(v315,v360)
  v362:u64 = const() {"value":331}
  v363:u64 = select(v361,v362,v359)
  v364:u64 = const() {"value":500152823651}
  v365:bool = compare.eq(v315,v364)
  v366:u64 = const() {"value":336}
  v367:u64 = select(v365,v366,v363)
  v368:u64 = const() {"value":427071138913}
  v369:bool = compare.eq(v315,v368)
  v370:u64 = const() {"value":377}
  v371:u64 = select(v369,v370,v367)
  ret(v371)
block b22(v322:readbuf,v324:u64,v325:u64,v326:u64,v327:u64,v331:u64)
  v372:u64 = const() {"value":6}
  v373:bool = compare.eq(v324,v372)
  branch v373 b23(v322,v325,v331) b24(v322,v324,v325,v326,v327,v331)
block b23(v374:readbuf,v377:u64,v383:u64)
  v394:u64 = const() {"value":114776262931042}
  v395:bool = compare.eq(v377,v394)
  v396:u64 = const() {"value":313}
  v397:u64 = select(v395,v396,v383)
  v398:u64 = const() {"value":112654349006189}
  v399:bool = compare.eq(v377,v398)
  v400:u64 = const() {"value":326}
  v401:u64 = select(v399,v400,v397)
  v402:u64 = const() {"value":125779835254114}
  v403:bool = compare.eq(v377,v402)
  v404:u64 = const() {"value":327}
  v405:u64 = select(v403,v404,v401)
  v406:u64 = const() {"value":125821846317410}
  v407:bool = compare.eq(v377,v406)
  v408:u64 = const() {"value":341}
  v409:u64 = select(v407,v408,v405)
  v410:u64 = const() {"value":127970252186995}
  v411:bool = compare.eq(v377,v410)
  v412:u64 = const() {"value":364}
  v413:u64 = select(v411,v412,v409)
  v414:u64 = const() {"value":126875187113826}
  v415:bool = compare.eq(v377,v414)
  v416:u64 = const() {"value":391}
  v417:u64 = select(v415,v416,v413)
  ret(v417)
block b24(v384:readbuf,v386:u64,v387:u64,v388:u64,v389:u64,v393:u64)
  v418:u64 = const() {"value":7}
  v419:bool = compare.eq(v386,v418)
  branch v419 b25(v384,v387,v393) b26(v384,v386,v387,v388,v389,v393)
block b25(v420:readbuf,v423:u64,v429:u64)
  v440:u64 = const() {"value":32497592573519461}
  v441:bool = compare.eq(v423,v440)
  v442:u64 = const() {"value":304}
  v443:u64 = select(v441,v442,v429)
  v444:u64 = const() {"value":28839513075836274}
  v445:bool = compare.eq(v423,v444)
  v446:u64 = const() {"value":325}
  v447:u64 = select(v445,v446,v443)
  v448:u64 = const() {"value":28268861341329762}
  v449:bool = compare.eq(v423,v448)
  v450:u64 = const() {"value":340}
  v451:u64 = select(v449,v450,v447)
  v452:u64 = const() {"value":32210709311154530}
  v453:bool = compare.eq(v423,v452)
  v454:u64 = const() {"value":342}
  v455:u64 = select(v453,v454,v451)
  v456:u64 = const() {"value":32210392523435874}
  v457:bool = compare.eq(v423,v456)
  v458:u64 = const() {"value":352}
  v459:u64 = select(v457,v458,v455)
  v460:u64 = const() {"value":32773616314902882}
  v461:bool = compare.eq(v423,v460)
  v462:u64 = const() {"value":361}
  v463:u64 = select(v461,v462,v459)
  v464:u64 = const() {"value":28259009574561891}
  v465:bool = compare.eq(v423,v464)
  v466:u64 = const() {"value":388}
  v467:u64 = select(v465,v466,v463)
  v468:u64 = const() {"value":32497657166461029}
  v469:bool = compare.eq(v423,v468)
  v470:u64 = const() {"value":397}
  v471:u64 = select(v469,v470,v467)
  ret(v471)
block b26(v430:readbuf,v432:u64,v433:u64,v434:u64,v435:u64,v439:u64)
  v472:u64 = const() {"value":8}
  v473:bool = compare.eq(v432,v472)
  branch v473 b27(v430,v433,v439) b28(v430,v432,v433,v434,v435,v439)
block b27(v474:readbuf,v477:u64,v483:u64)
  v494:u64 = const() {"value":8391173024907027827}
  v495:bool = compare.eq(v477,v494)
  v496:u64 = const() {"value":302}
  v497:u64 = select(v495,v496,v483)
  v498:u64 = const() {"value":7957695015192261990}
  v499:bool = compare.eq(v477,v498)
  v500:u64 = const() {"value":317}
  v501:u64 = select(v499,v500,v497)
  v502:u64 = const() {"value":7236828503246597986}
  v503:bool = compare.eq(v477,v502)
  v504:u64 = const() {"value":351}
  v505:u64 = select(v503,v504,v501)
  v506:u64 = const() {"value":8390045776481316706}
  v507:bool = compare.eq(v477,v506)
  v508:u64 = const() {"value":353}
  v509:u64 = select(v507,v508,v505)
  v510:u64 = const() {"value":8391157609330404969}
  v511:bool = compare.eq(v477,v510)
  v512:u64 = const() {"value":354}
  v513:u64 = select(v511,v512,v509)
  v514:u64 = const() {"value":7236832901325746028}
  v515:bool = compare.eq(v477,v514)
  v516:u64 = const() {"value":376}
  v517:u64 = select(v515,v516,v513)
  v518:u64 = const() {"value":8606216600190023279}
  v519:bool = compare.eq(v477,v518)
  v520:u64 = const() {"value":393}
  v521:u64 = select(v519,v520,v517)
  ret(v521)
block b28(v484:readbuf,v486:u64,v487:u64,v488:u64,v489:u64,v493:u64)
  v522:u64 = const() {"value":9}
  v523:bool = compare.eq(v486,v522)
  branch v523 b29(v484,v487,v488,v493) b30(v484,v486,v487,v488,v489,v493)
block b29(v524:readbuf,v527:u64,v528:u64,v533:u64)
  v544:u64 = const() {"value":8029969187350866019}
  v545:bool = compare.eq(v527,v544)
  v546:u64 = const() {"value":112}
  v547:bool = compare.eq(v528,v546)
  v548:bool = bool.and(v545,v547)
  v549:u64 = const() {"value":384}
  v550:u64 = select(v548,v549,v533)
  ret(v550)
block b30(v534:readbuf,v536:u64,v537:u64,v538:u64,v539:u64,v543:u64)
  v551:u64 = const() {"value":10}
  v552:bool = compare.eq(v536,v551)
  branch v552 b31(v534,v537,v538,v543) b32(v534,v536,v537,v538,v539,v543)
block b31(v553:readbuf,v556:u64,v557:u64,v562:u64)
  v573:u64 = const() {"value":3345456959416527208}
  v574:bool = compare.eq(v556,v573)
  v575:u64 = const() {"value":12662}
  v576:bool = compare.eq(v557,v575)
  v577:bool = bool.and(v574,v576)
  v578:u64 = const() {"value":300}
  v579:u64 = select(v577,v578,v562)
  v580:u64 = const() {"value":3343204061216075619}
  v581:bool = compare.eq(v556,v580)
  v582:u64 = const() {"value":29029}
  v583:bool = compare.eq(v557,v582)
  v584:bool = bool.and(v581,v583)
  v585:u64 = const() {"value":345}
  v586:u64 = select(v584,v585,v579)
  v587:u64 = const() {"value":25966}
  v588:bool = compare.eq(v557,v587)
  v589:bool = bool.and(v581,v588)
  v590:u64 = const() {"value":346}
  v591:u64 = select(v589,v590,v586)
  v592:u64 = const() {"value":29804}
  v593:bool = compare.eq(v557,v592)
  v594:bool = bool.and(v581,v593)
  v595:u64 = const() {"value":347}
  v596:u64 = select(v594,v595,v591)
  v597:u64 = const() {"value":25964}
  v598:bool = compare.eq(v557,v597)
  v599:bool = bool.and(v581,v598)
  v600:u64 = const() {"value":348}
  v601:u64 = select(v599,v600,v596)
  v602:u64 = const() {"value":29799}
  v603:bool = compare.eq(v557,v602)
  v604:bool = bool.and(v581,v603)
  v605:u64 = const() {"value":349}
  v606:u64 = select(v604,v605,v601)
  v607:u64 = const() {"value":25959}
  v608:bool = compare.eq(v557,v607)
  v609:bool = bool.and(v581,v608)
  v610:u64 = const() {"value":350}
  v611:u64 = select(v609,v610,v606)
  v612:u64 = const() {"value":7795293784860161378}
  v613:bool = compare.eq(v556,v612)
  v614:u64 = const() {"value":28261}
  v615:bool = compare.eq(v557,v614)
  v616:bool = bool.and(v613,v615)
  v617:u64 = const() {"value":355}
  v618:u64 = select(v616,v617,v611)
  v619:u64 = const() {"value":7867356919608012642}
  v620:bool = compare.eq(v556,v619)
  v621:u64 = const() {"value":29813}
  v622:bool = compare.eq(v557,v621)
  v623:bool = bool.and(v620,v622)
  v624:u64 = const() {"value":375}
  v625:u64 = select(v623,v624,v618)
  v626:u64 = const() {"value":7939408972936017250}
  v627:bool = compare.eq(v556,v626)
  v628:u64 = const() {"value":30565}
  v629:bool = compare.eq(v557,v628)
  v630:bool = bool.and(v627,v629)
  v631:u64 = const() {"value":378}
  v632:u64 = select(v630,v631,v625)
  v633:u64 = const() {"value":8029124779534350191}
  v634:bool = compare.eq(v556,v633)
  v635:u64 = const() {"value":25974}
  v636:bool = compare.eq(v557,v635)
  v637:bool = bool.and(v634,v636)
  v638:u64 = const() {"value":380}
  v639:u64 = select(v637,v638,v632)
  v640:u64 = const() {"value":8242764286857738095}
  v641:bool = compare.eq(v556,v640)
  v642:u64 = const() {"value":28783}
  v643:bool = compare.eq(v557,v642)
  v644:bool = bool.and(v641,v643)
  v645:u64 = const() {"value":381}
  v646:u64 = select(v644,v645,v639)
  v647:u64 = const() {"value":7598805550979902561}
  v648:bool = compare.eq(v556,v647)
  v649:u64 = const() {"value":28271}
  v650:bool = compare.eq(v557,v649)
  v651:bool = bool.and(v648,v650)
  v652:u64 = const() {"value":390}
  v653:u64 = select(v651,v652,v646)
  ret(v653)
block b32(v563:readbuf,v565:u64,v566:u64,v567:u64,v568:u64,v572:u64)
  v654:u64 = const() {"value":11}
  v655:bool = compare.eq(v565,v654)
  branch v655 b33(v563,v566,v567,v572) b34(v563,v565,v566,v567,v568,v572)
block b33(v656:readbuf,v659:u64,v660:u64,v665:u64)
  v676:u64 = const() {"value":7795293784860161378}
  v677:bool = compare.eq(v659,v676)
  v678:u64 = const() {"value":6578543}
  v679:bool = compare.eq(v660,v678)
  v680:bool = bool.and(v677,v679)
  v681:u64 = const() {"value":356}
  v682:u64 = select(v680,v681,v665)
  v683:u64 = const() {"value":8299696943125656930}
  v684:bool = compare.eq(v659,v683)
  v685:u64 = const() {"value":7364983}
  v686:bool = compare.eq(v660,v685)
  v687:bool = bool.and(v684,v686)
  v688:u64 = const() {"value":360}
  v689:u64 = select(v687,v688,v682)
  v690:u64 = const() {"value":7362948220632593762}
  v691:bool = compare.eq(v659,v690)
  v692:u64 = const() {"value":7105641}
  v693:bool = compare.eq(v660,v692)
  v694:bool = bool.and(v691,v693)
  v695:u64 = const() {"value":369}
  v696:u64 = select(v694,v695,v689)
  v697:u64 = const() {"value":7146775438518809954}
  v698:bool = compare.eq(v659,v697)
  v699:u64 = const() {"value":7958639}
  v700:bool = compare.eq(v660,v699)
  v701:bool = bool.and(v698,v700)
  v702:u64 = const() {"value":371}
  v703:u64 = select(v701,v702,v696)
  v704:u64 = const() {"value":8227644889797652322}
  v705:bool = compare.eq(v659,v704)
  v706:u64 = const() {"value":6578533}
  v707:bool = compare.eq(v660,v706)
  v708:bool = bool.and(v705,v707)
  v709:u64 = const() {"value":374}
  v710:u64 = select(v708,v709,v703)
  v711:u64 = const() {"value":7882757774531192931}
  v712:bool = compare.eq(v659,v711)
  v713:u64 = const() {"value":7959664}
  v714:bool = compare.eq(v660,v713)
  v715:bool = bool.and(v712,v714)
  v716:u64 = const() {"value":382}
  v717:u64 = select(v715,v716,v710)
  ret(v717)
block b34(v666:readbuf,v668:u64,v669:u64,v670:u64,v671:u64,v675:u64)
  v718:u64 = const() {"value":12}
  v719:bool = compare.eq(v668,v718)
  branch v719 b35(v666,v669,v670,v675) b36(v666,v668,v669,v670,v671,v675)
block b35(v720:readbuf,v723:u64,v724:u64,v729:u64)
  v740:u64 = const() {"value":3342907191969738345}
  v741:bool = compare.eq(v723,v740)
  v742:u64 = const() {"value":1885434487}
  v743:bool = compare.eq(v724,v742)
  v744:bool = bool.and(v741,v743)
  v745:u64 = const() {"value":337}
  v746:u64 = select(v744,v745,v729)
  v747:u64 = const() {"value":3342363011023400553}
  v748:bool = compare.eq(v723,v747)
  v749:bool = bool.and(v748,v743)
  v750:u64 = const() {"value":338}
  v751:u64 = select(v749,v750,v746)
  v752:u64 = const() {"value":3345177735020703337}
  v753:bool = compare.eq(v723,v752)
  v754:bool = bool.and(v753,v743)
  v755:u64 = const() {"value":339}
  v756:u64 = select(v754,v755,v751)
  v757:u64 = const() {"value":8299696943125656930}
  v758:bool = compare.eq(v723,v757)
  v759:u64 = const() {"value":1701998452}
  v760:bool = compare.eq(v724,v759)
  v761:bool = bool.and(v758,v760)
  v762:u64 = const() {"value":357}
  v763:u64 = select(v761,v762,v756)
  v764:u64 = const() {"value":8391173024907027827}
  v765:bool = compare.eq(v723,v764)
  v766:u64 = const() {"value":1718379871}
  v767:bool = compare.eq(v724,v766)
  v768:bool = bool.and(v765,v767)
  v769:u64 = const() {"value":359}
  v770:u64 = select(v768,v769,v763)
  v771:u64 = const() {"value":7809081716759618930}
  v772:bool = compare.eq(v723,v771)
  v773:u64 = const() {"value":1936613743}
  v774:bool = compare.eq(v724,v773)
  v775:bool = bool.and(v772,v774)
  v776:u64 = const() {"value":395}
  v777:u64 = select(v775,v776,v770)
  ret(v777)
block b36(v730:readbuf,v732:u64,v733:u64,v734:u64,v735:u64,v739:u64)
  v778:u64 = const() {"value":13}
  v779:bool = compare.eq(v732,v778)
  branch v779 b37(v730,v733,v734,v739) b38(v730,v732,v733,v734,v735,v739)
block b37(v780:readbuf,v783:u64,v784:u64,v789:u64)
  v800:u64 = const() {"value":8391173024907027827}
  v801:bool = compare.eq(v783,v800)
  v802:u64 = const() {"value":426904151391}
  v803:bool = compare.eq(v784,v802)
  v804:bool = bool.and(v801,v803)
  v805:u64 = const() {"value":396}
  v806:u64 = select(v804,v805,v789)
  ret(v806)
block b38(v790:readbuf,v792:u64,v793:u64,v794:u64,v795:u64,v799:u64)
  v807:u64 = const() {"value":14}
  v808:bool = compare.eq(v792,v807)
  branch v808 b39(v790,v793,v794,v799) b40(v790,v792,v793,v794,v795,v799)
block b39(v809:readbuf,v812:u64,v813:u64,v818:u64)
  v829:u64 = const() {"value":8371754537163584866}
  v830:bool = compare.eq(v812,v829)
  v831:u64 = const() {"value":131277527153010}
  v832:bool = compare.eq(v813,v831)
  v833:bool = bool.and(v830,v832)
  v834:u64 = const() {"value":379}
  v835:u64 = select(v833,v834,v818)
  v836:u64 = const() {"value":8247267869371492451}
  v837:bool = compare.eq(v812,v836)
  v838:u64 = const() {"value":114845100826489}
  v839:bool = compare.eq(v813,v838)
  v840:bool = bool.and(v837,v839)
  v841:u64 = const() {"value":383}
  v842:u64 = select(v840,v841,v835)
  v843:u64 = const() {"value":8316229238665603171}
  v844:bool = compare.eq(v812,v843)
  v845:u64 = const() {"value":133541009384799}
  v846:bool = compare.eq(v813,v845)
  v847:bool = bool.and(v844,v846)
  v848:u64 = const() {"value":385}
  v849:u64 = select(v847,v848,v842)
  v850:u64 = const() {"value":7307141447157901411}
  v851:bool = compare.eq(v812,v850)
  v852:u64 = const() {"value":128047694963809}
  v853:bool = compare.eq(v813,v852)
  v854:bool = bool.and(v851,v853)
  v855:u64 = const() {"value":387}
  v856:u64 = select(v854,v855,v849)
  ret(v856)
block b40(v819:readbuf,v821:u64,v822:u64,v823:u64,v824:u64,v828:u64)
  v857:u64 = const() {"value":15}
  v858:bool = compare.eq(v821,v857)
  branch v858 b41(v819,v822,v823,v828) b42(v819,v821,v822,v823,v824,v828)
block b41(v859:readbuf,v862:u64,v863:u64,v868:u64)
  v879:u64 = const() {"value":3345163467139346025}
  v880:bool = compare.eq(v862,v879)
  v881:u64 = const() {"value":28259009574561891}
  v882:bool = compare.eq(v863,v881)
  v883:bool = bool.and(v880,v882)
  v884:u64 = const() {"value":343}
  v885:u64 = select(v883,v884,v868)
  v886:u64 = const() {"value":3346852316999609961}
  v887:bool = compare.eq(v862,v886)
  v888:bool = bool.and(v887,v882)
  v889:u64 = const() {"value":344}
  v890:u64 = select(v888,v889,v885)
  v891:u64 = const() {"value":3342907191969738345}
  v892:bool = compare.eq(v862,v891)
  v893:bool = bool.and(v892,v882)
  v894:u64 = const() {"value":362}
  v895:u64 = select(v893,v894,v890)
  v896:u64 = const() {"value":3342363011023400553}
  v897:bool = compare.eq(v862,v896)
  v898:bool = bool.and(v897,v882)
  v899:u64 = const() {"value":363}
  v900:u64 = select(v898,v899,v895)
  v901:u64 = const() {"value":3345177735020703337}
  v902:bool = compare.eq(v862,v901)
  v903:bool = bool.and(v902,v882)
  v904:u64 = const() {"value":365}
  v905:u64 = select(v903,v904,v900)
  v906:u64 = const() {"value":3347979251993570921}
  v907:bool = compare.eq(v862,v906)
  v908:bool = bool.and(v907,v882)
  v909:u64 = const() {"value":366}
  v910:u64 = select(v908,v909,v905)
  v911:u64 = const() {"value":3345441639286206057}
  v912:bool = compare.eq(v862,v911)
  v913:bool = bool.and(v912,v882)
  v914:u64 = const() {"value":367}
  v915:u64 = select(v913,v914,v910)
  v916:u64 = const() {"value":3343752772246072937}
  v917:bool = compare.eq(v862,v916)
  v918:bool = bool.and(v917,v882)
  v919:u64 = const() {"value":368}
  v920:u64 = select(v918,v919,v915)
  v921:u64 = const() {"value":7307141447157901411}
  v922:bool = compare.eq(v862,v921)
  v923:u64 = const() {"value":28254586009511009}
  v924:bool = compare.eq(v863,v923)
  v925:bool = bool.and(v922,v924)
  v926:u64 = const() {"value":386}
  v927:u64 = select(v925,v926,v920)
  ret(v927)
block b42(v869:readbuf,v871:u64,v872:u64,v873:u64,v874:u64,v878:u64)
  v928:u64 = const() {"value":16}
  v929:bool = compare.eq(v871,v928)
  branch v929 b43(v869,v872,v873,v878) b44(v869,v871,v872,v873,v874,v878)
block b43(v930:readbuf,v933:u64,v934:u64,v939:u64)
  v950:u64 = const() {"value":7957695010998479204}
  v951:bool = compare.eq(v933,v950)
  v952:u64 = const() {"value":8030592661817221727}
  v953:bool = compare.eq(v934,v952)
  v954:bool = bool.and(v951,v953)
  v955:u64 = const() {"value":392}
  v956:u64 = select(v954,v955,v939)
  ret(v956)
block b44(v940:readbuf,v942:u64,v943:u64,v944:u64,v945:u64,v949:u64)
  v957:u64 = const() {"value":17}
  v958:bool = compare.eq(v942,v957)
  branch v958 b45(v940,v943,v944,v945,v949) b46(v940,v942,v943,v944,v945,v949)
block b45(v959:readbuf,v962:u64,v963:u64,v964:u64,v968:u64)
  v979:u64 = const() {"value":7362948220632593762}
  v980:bool = compare.eq(v962,v979)
  v981:u64 = const() {"value":7453001577199856745}
  v982:bool = compare.eq(v963,v981)
  v983:bool = bool.and(v980,v982)
  v984:u64 = const() {"value":101}
  v985:bool = compare.eq(v964,v984)
  v986:bool = bool.and(v983,v985)
  v987:u64 = const() {"value":370}
  v988:u64 = select(v986,v987,v968)
  v989:u64 = const() {"value":7146775438518809954}
  v990:bool = compare.eq(v962,v989)
  v991:u64 = const() {"value":7453001577200709743}
  v992:bool = compare.eq(v963,v991)
  v993:bool = bool.and(v990,v992)
  v994:bool = bool.and(v993,v985)
  v995:u64 = const() {"value":372}
  v996:u64 = select(v994,v995,v988)
  ret(v996)
block b46(v969:readbuf,v971:u64,v972:u64,v973:u64,v974:u64,v978:u64)
  v997:u64 = const() {"value":18}
  v998:bool = compare.eq(v971,v997)
  branch v998 b47(v969,v972,v973,v974,v978) b48(v969,v971,v972,v973,v974,v978)
block b47(v999:readbuf,v1002:u64,v1003:u64,v1004:u64,v1008:u64)
  v1019:u64 = const() {"value":7867351378898089314}
  v1020:bool = compare.eq(v1002,v1019)
  v1021:u64 = const() {"value":7526756838665451119}
  v1022:bool = compare.eq(v1003,v1021)
  v1023:bool = bool.and(v1020,v1022)
  v1024:u64 = const() {"value":28265}
  v1025:bool = compare.eq(v1004,v1024)
  v1026:bool = bool.and(v1023,v1025)
  v1027:u64 = const() {"value":373}
  v1028:u64 = select(v1026,v1027,v1008)
  v1029:u64 = const() {"value":7795293784860161378}
  v1030:bool = compare.eq(v1002,v1029)
  v1031:u64 = const() {"value":3329345901451043183}
  v1032:bool = compare.eq(v1003,v1031)
  v1033:bool = bool.and(v1030,v1032)
  v1034:u64 = const() {"value":25964}
  v1035:bool = compare.eq(v1004,v1034)
  v1036:bool = bool.and(v1033,v1035)
  v1037:u64 = const() {"value":398}
  v1038:u64 = select(v1036,v1037,v1028)
  v1039:u64 = const() {"value":25954}
  v1040:bool = compare.eq(v1004,v1039)
  v1041:bool = bool.and(v1033,v1040)
  v1042:u64 = const() {"value":399}
  v1043:u64 = select(v1041,v1042,v1038)
  ret(v1043)
block b48(v1009:readbuf,v1011:u64,v1012:u64,v1013:u64,v1014:u64,v1018:u64)
  v1044:u64 = const() {"value":19}
  v1045:bool = compare.eq(v1011,v1044)
  branch v1045 b49(v1009,v1012,v1013,v1014,v1018) b50(v1009,v1011,v1012,v1013,v1014,v1018)
block b49(v1046:readbuf,v1049:u64,v1050:u64,v1051:u64,v1055:u64)
  v1066:u64 = const() {"value":8299696943125656930}
  v1067:bool = compare.eq(v1049,v1066)
  v1068:u64 = const() {"value":3762323380845571956}
  v1069:bool = compare.eq(v1050,v1068)
  v1070:bool = bool.and(v1067,v1069)
  v1071:u64 = const() {"value":6646830}
  v1072:bool = compare.eq(v1051,v1071)
  v1073:bool = bool.and(v1070,v1072)
  v1074:u64 = const() {"value":400}
  v1075:u64 = select(v1073,v1074,v1055)
  v1076:u64 = const() {"value":6644270}
  v1077:bool = compare.eq(v1051,v1076)
  v1078:bool = bool.and(v1070,v1077)
  v1079:u64 = const() {"value":401}
  v1080:u64 = select(v1078,v1079,v1075)
  ret(v1080)
block b50(v1056:readbuf,v1058:u64,v1059:u64,v1060:u64,v1061:u64,v1065:u64)
  v1081:u64 = const() {"value":20}
  v1082:bool = compare.eq(v1058,v1081)
  branch v1082 b51(v1056,v1059,v1060,v1061,v1065) b52(v1056,v1065)
block b51(v1083:readbuf,v1086:u64,v1087:u64,v1088:u64,v1092:u64)
  v1103:u64 = const() {"value":7595371767660569960}
  v1104:bool = compare.eq(v1086,v1103)
  v1105:u64 = const() {"value":7021788497383009889}
  v1106:bool = compare.eq(v1087,v1105)
  v1107:bool = bool.and(v1104,v1106)
  v1108:u64 = const() {"value":947269229}
  v1109:bool = compare.eq(v1088,v1108)
  v1110:bool = bool.and(v1107,v1109)
  v1111:u64 = const() {"value":301}
  v1112:u64 = select(v1110,v1111,v1092)
  v1113:u64 = const() {"value":964046445}
  v1114:bool = compare.eq(v1088,v1113)
  v1115:bool = bool.and(v1107,v1114)
  v1116:u64 = const() {"value":402}
  v1117:u64 = select(v1115,v1116,v1112)
  ret(v1117)
block b52(v1093:readbuf,v1102:u64)
  ret(v1102)
end
fn f34(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:bool = compare.ne(v2,v3)
  branch v8 b1(v0) b2(v0,v1,v2,v4,v5,v6,v7)
block b1(v9:readbuf)
  v25:u64 = const() {"value":0}
  ret(v25)
block b2(v17:readbuf,v18:u64,v19:u64,v21:u64,v22:u64,v23:u64,v24:u64)
  v26:u64 = const() {"value":0}
  jump b3(v17,v18,v19,v21,v22,v23,v24,v26)
block b3(v27:readbuf,v28:u64,v29:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64)
  v38:bool = compare.lt(v35,v29)
  branch v38 b4(v27,v28,v29,v31,v32,v33,v34,v35) b5(v27)
block b4(v39:readbuf,v40:u64,v41:u64,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64)
  v61:u64 = const() {"value":8}
  v62:bool = compare.ge(v47,v61)
  branch v62 b6(v39,v40,v41,v43,v44,v45,v46,v47) b8(v39,v40,v41,v43,v44,v45,v46,v47,v43,v47)
block b5(v50:readbuf)
  v207:u64 = const() {"value":1}
  ret(v207)
block b6(v63:readbuf,v64:u64,v65:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64)
  v85:u64 = const() {"value":8}
  v86:u64 = int.sub.wrap(v71,v85)
  jump b8(v63,v64,v65,v67,v68,v69,v70,v71,v68,v86)
block b8(v87:readbuf,v88:u64,v89:u64,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64)
  v98:u64 = const() {"value":16}
  v99:bool = compare.ge(v95,v98)
  branch v99 b9(v87,v88,v89,v91,v92,v93,v94,v95) b11(v87,v88,v89,v91,v92,v93,v94,v95,v96,v97)
block b9(v100:readbuf,v101:u64,v102:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v122:u64 = const() {"value":16}
  v123:u64 = int.sub.wrap(v108,v122)
  jump b11(v100,v101,v102,v104,v105,v106,v107,v108,v106,v123)
block b11(v124:readbuf,v125:u64,v126:u64,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64)
  v135:u64 = const() {"value":24}
  v136:bool = compare.ge(v132,v135)
  branch v136 b12(v124,v125,v126,v128,v129,v130,v131,v132) b14(v124,v125,v126,v128,v129,v130,v131,v132,v133,v134)
block b12(v137:readbuf,v138:u64,v139:u64,v141:u64,v142:u64,v143:u64,v144:u64,v145:u64)
  v159:u64 = const() {"value":24}
  v160:u64 = int.sub.wrap(v145,v159)
  jump b14(v137,v138,v139,v141,v142,v143,v144,v145,v144,v160)
block b14(v161:readbuf,v162:u64,v163:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64)
  v172:u64 = int.add.wrap(v162,v169)
  v173:usize = int.cast(v172) {"mode":"wrap"}
  v174:u8 = buffer.load(v161,v173)
  v175:u64 = int.cast(v174) {"mode":"wrap"}
  v176:u64 = const() {"value":8}
  v177:u64 = int.mul.wrap(v171,v176)
  v178:u64 = int.shr.checked(v170,v177)
  v179:u64 = const() {"value":255}
  v180:u64 = bit.and(v178,v179)
  v181:bool = compare.ne(v175,v180)
  branch v181 b15(v161) b16(v161,v162,v163,v165,v166,v167,v168,v169)
block b15(v182:readbuf)
  v204:u64 = const() {"value":0}
  ret(v204)
block b16(v193:readbuf,v194:u64,v195:u64,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64)
  v205:u64 = const() {"value":1}
  v206:u64 = int.add.wrap(v201,v205)
  jump b3(v193,v194,v195,v197,v198,v199,v200,v206)
end
fn f35(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":40}
  v3:u64 = call(v0,v2) {"function":"f39"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b3(v0)
block b1(v6:mutbuf,v7:u64)
  v10:u64 = const() {"value":40}
  v11:u64 = call(v6,v10,v7) {"function":"f38"}
  v12:u64 = const() {"value":104}
  v13:u64 = const() {"value":24}
  v14:u64 = call(v6,v13) {"function":"f39"}
  v15:u64 = call(v6,v12,v14) {"function":"f38"}
  jump b3(v6)
block b3(v16:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
end
fn f36(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:bool = compare.le(v1,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.sub.wrap(v4,v1)
  v8:bool = compare.le(v6,v7)
  v9:bool = bool.and(v5,v8)
  branch v9 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v10:mutbuf,v11:u64,v12:u64)
  v18:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v10,v18,v12)
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v14:mutbuf,v15:u64,v16:u64)
  v20:u64 = const() {"value":0}
  jump b3(v14,v15,v16,v20)
block b3(v21:mutbuf,v22:u64,v23:u64,v25:u64)
  v26:u64 = const() {"value":8}
  v27:bool = compare.lt(v25,v26)
  branch v27 b4(v21,v22,v23,v25) b5(v21)
block b4(v28:mutbuf,v29:u64,v30:u64,v32:u64)
  v38:u64 = int.add.wrap(v29,v32)
  v39:u64 = const() {"value":255}
  v40:u64 = bit.and(v30,v39)
  v41:usize = int.cast(v38) {"mode":"wrap"}
  v42:u8 = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store(v28,v41,v42)
  v43:u64 = const() {"value":8}
  v44:u64 = int.shr.checked(v30,v43)
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v32,v45)
  jump b3(v28,v29,v44,v46)
block b5(v33:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
end
fn f37(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u64 = buffer.load.u64.le(v0,v2)
  ret(v3)
end
fn f38(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":255}
  v4:u64 = bit.and(v2,v3)
  v5:usize = int.cast(v1) {"mode":"wrap"}
  v6:u8 = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store(v0,v5,v6)
  v7:u64 = const() {"value":1}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = const() {"value":8}
  v10:u64 = int.shr.checked(v2,v9)
  v11:u64 = bit.and(v10,v3)
  v12:usize = int.cast(v8) {"mode":"wrap"}
  v13:u8 = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store(v0,v12,v13)
  v14:u64 = const() {"value":2}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":16}
  v17:u64 = int.shr.checked(v2,v16)
  v18:u64 = bit.and(v17,v3)
  v19:usize = int.cast(v15) {"mode":"wrap"}
  v20:u8 = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store(v0,v19,v20)
  v21:u64 = const() {"value":3}
  v22:u64 = int.add.wrap(v1,v21)
  v23:u64 = const() {"value":24}
  v24:u64 = int.shr.checked(v2,v23)
  v25:u64 = bit.and(v24,v3)
  v26:usize = int.cast(v22) {"mode":"wrap"}
  v27:u8 = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store(v0,v26,v27)
  v28:u64 = const() {"value":0}
  ret(v28)
end
fn f39(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u8 = buffer.load(v0,v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v1,v5)
  v7:usize = int.cast(v6) {"mode":"wrap"}
  v8:u8 = buffer.load(v0,v7)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = const() {"value":8}
  v11:u64 = int.shl.checked(v9,v10)
  v12:u64 = bit.or(v4,v11)
  v13:u64 = const() {"value":2}
  v14:u64 = int.add.wrap(v1,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u8 = buffer.load(v0,v15)
  v17:u64 = int.cast(v16) {"mode":"wrap"}
  v18:u64 = const() {"value":16}
  v19:u64 = int.shl.checked(v17,v18)
  v20:u64 = bit.or(v12,v19)
  v21:u64 = const() {"value":3}
  v22:u64 = int.add.wrap(v1,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  v24:u8 = buffer.load(v0,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":24}
  v27:u64 = int.shl.checked(v25,v26)
  v28:u64 = bit.or(v20,v27)
  ret(v28)
end
fn f40(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":282584257676671}
  v3:u64 = call(v0,v1,v2) {"function":"f23"}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v4) {"function":"f23"}
  v6:u64 = const() {"value":4299030529}
  v7:u64 = call(v0,v1,v6) {"function":"f23"}
  v8:u64 = call(v0,v1,v4) {"function":"f23"}
  v9:u64 = call(v0,v1,v4) {"function":"f23"}
  v10:u64 = call(v0,v1,v4) {"function":"f23"}
  v11:u64 = const() {"value":274877906944}
  v12:u64 = call(v0,v1,v11) {"function":"f23"}
  v13:u64 = const() {"value":1125925680840704}
  v14:u64 = call(v0,v1,v13) {"function":"f23"}
  ret(v4)
end
fn f41(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v3:usize = const() {"value":48}
  v4:u8 = buffer.load(v1,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:mutbuf,v9:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v10:mutbuf,v11:mutbuf)
  v13:u64 = const() {"value":344}
  v14:u64 = call(v11,v13) {"function":"f37"}
  v15:u64 = const() {"value":0}
  v16:bool = compare.ne(v14,v15)
  branch v16 b3(v10,v11) b4(v10,v11)
block b3(v17:mutbuf,v18:mutbuf)
  v21:u64 = call(v17,v18) {"function":"f79"}
  ret(v21)
block b4(v19:mutbuf,v20:mutbuf)
  v22:u64 = const() {"value":56}
  v23:u64 = call(v20,v22) {"function":"f39"}
  v24:u64 = const() {"value":64}
  v25:u64 = int.sub.wrap(v23,v24)
  v26:u64 = call(v19,v20) {"function":"f42"}
  v27:u64 = call(v20,v22) {"function":"f39"}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v19,v20,v28) {"function":"f23"}
  v30:u64 = call(v19,v20,v28) {"function":"f23"}
  v31:u64 = call(v19,v20,v28) {"function":"f23"}
  v32:u64 = const() {"value":281487861612544}
  v33:u64 = call(v19,v20,v32) {"function":"f23"}
  v34:u64 = call(v19,v20,v28) {"function":"f23"}
  v35:u64 = call(v19,v20,v28) {"function":"f23"}
  v36:u64 = const() {"value":281552286121985}
  v37:u64 = call(v19,v20,v36) {"function":"f23"}
  v38:u64 = call(v19,v20,v28) {"function":"f23"}
  v39:u64 = const() {"value":240}
  v40:u64 = call(v20,v39) {"function":"f39"}
  v41:u64 = int.sub.wrap(v40,v24)
  v42:u64 = call(v19,v20,v41) {"function":"f23"}
  v43:u64 = call(v20,v22) {"function":"f39"}
  v44:u64 = const() {"value":3171840}
  v45:u64 = call(v19,v20,v44) {"function":"f24"}
  v46:u64 = call(v20,v22) {"function":"f39"}
  v47:u64 = const() {"value":3314777386191695360}
  v48:u64 = call(v19,v20,v47) {"function":"f23"}
  v49:u64 = const() {"value":3314757496449366387}
  v50:u64 = call(v19,v20,v49) {"function":"f23"}
  v51:u64 = const() {"value":3314757496449692787}
  v52:u64 = call(v19,v20,v51) {"function":"f23"}
  v53:u64 = const() {"value":7089075323386685555}
  v54:u64 = call(v19,v20,v53) {"function":"f23"}
  v55:u64 = const() {"value":5129148576381677056}
  v56:u64 = call(v19,v20,v55) {"function":"f23"}
  v57:u64 = const() {"value":7738135737529095502}
  v58:u64 = call(v19,v20,v57) {"function":"f23"}
  v59:u64 = call(v19,v20,v28) {"function":"f25"}
  v60:u64 = call(v19,v20) {"function":"f42"}
  v61:u64 = call(v20,v22) {"function":"f39"}
  v63:usize = const() {"value":48}
  v64:u8 = buffer.load(v20,v63)
  v65:u64 = int.cast(v64) {"mode":"wrap"}
  v66:u64 = const() {"value":2}
  v67:bool = compare.eq(v65,v66)
  branch v67 b5(v19,v20,v25,v27,v43,v46,v61) b7(v19,v20,v25,v27,v43,v46)
block b5(v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64)
  v82:u64 = const() {"value":40}
  v83:u64 = call(v68,v82,v74) {"function":"f36"}
  jump b7(v68,v69,v70,v71,v72,v73)
block b7(v84:mutbuf,v85:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64)
  v91:u64 = const() {"value":0}
  v92:u64 = call(v84,v85,v91,v91,v91,v91,v91,v91,v91) {"function":"f43"}
  v93:u64 = const() {"value":4294967297}
  v94:u64 = const() {"value":6}
  v95:u64 = const() {"value":64}
  v96:u64 = const() {"value":16}
  v97:u64 = call(v84,v85,v93,v94,v95,v86,v91,v96,v91) {"function":"f43"}
  v98:u64 = const() {"value":8589934599}
  v99:u64 = const() {"value":72}
  v100:u64 = const() {"value":8589934595}
  v101:u64 = const() {"value":8}
  v102:u64 = const() {"value":24}
  v103:u64 = call(v84,v85,v98,v91,v87,v99,v100,v101,v102) {"function":"f43"}
  v104:u64 = const() {"value":12884901903}
  v105:u64 = const() {"value":4}
  v106:u64 = const() {"value":1}
  v107:u64 = call(v84,v85,v104,v91,v88,v105,v91,v106,v91) {"function":"f43"}
  v108:u64 = const() {"value":12884901911}
  v109:u64 = const() {"value":49}
  v110:u64 = call(v84,v85,v108,v91,v89,v109,v91,v106,v91) {"function":"f43"}
  v111:u64 = const() {"value":4294967329}
  v112:u64 = int.add.wrap(v89,v109)
  v113:u64 = call(v84,v85,v111,v91,v112,v91,v91,v106,v91) {"function":"f43"}
  ret(v91)
end
fn f42(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  jump b1(v0,v1)
block b1(v2:mutbuf,v3:mutbuf)
  v4:u64 = const() {"value":56}
  v5:u64 = call(v3,v4) {"function":"f39"}
  v6:u64 = const() {"value":7}
  v7:u64 = bit.and(v5,v6)
  v8:u64 = const() {"value":0}
  v9:bool = compare.ne(v7,v8)
  branch v9 b2(v2,v3) b3(v2,v3)
block b2(v10:mutbuf,v11:mutbuf)
  v14:u64 = const() {"value":0}
  v15:u64 = call(v10,v11,v14) {"function":"f25"}
  jump b1(v10,v11)
block b3(v12:mutbuf,v13:mutbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
end
fn f43(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = call(v0,v1,v2) {"function":"f23"}
  v10:u64 = call(v0,v1,v3) {"function":"f23"}
  v11:u64 = const() {"value":0}
  v12:u64 = call(v0,v1,v11) {"function":"f23"}
  v13:u64 = call(v0,v1,v4) {"function":"f23"}
  v14:u64 = call(v0,v1,v5) {"function":"f23"}
  v15:u64 = call(v0,v1,v6) {"function":"f23"}
  v16:u64 = call(v0,v1,v7) {"function":"f23"}
  v17:u64 = call(v0,v1,v8) {"function":"f23"}
  ret(v11)
end
fn f44(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":248}
  v3:u64 = call(v0,v2) {"function":"f39"}
  v4:u64 = int.add.wrap(v3,v1)
  v5:u64 = call(v0,v2,v4) {"function":"f38"}
  v6:u64 = const() {"value":262144}
  v7:bool = compare.gt(v4,v6)
  branch v7 b1(v0) b2(v0)
block b1(v8:mutbuf)
  v14:u64 = const() {"value":58}
  v15:u64 = call(v8,v14) {"function":"f35"}
  ret(v15)
block b2(v11:mutbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
end
fn f45(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v6:mutbuf,v7:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v10:mutbuf,v11:mutbuf,v12:u64,v13:u64)
  v16:usize = const() {"value":48}
  v17:u8 = buffer.load(v11,v16)
  v18:u64 = int.cast(v17) {"mode":"wrap"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v18,v19)
  branch v20 b3(v10,v11) b4(v10,v11,v12,v13,v18)
block b3(v21:mutbuf,v22:mutbuf)
  v31:u64 = const() {"value":0}
  ret(v31)
block b4(v26:mutbuf,v27:mutbuf,v28:u64,v29:u64,v30:u64)
  v32:u64 = const() {"value":56}
  v33:u64 = call(v27,v32) {"function":"f39"}
  v34:u64 = const() {"value":1}
  v35:bool = compare.eq(v30,v34)
  branch v35 b6(v26,v27,v28,v29,v30,v33,v35) b5(v26,v27,v28,v29,v30,v33)
block b5(v36:mutbuf,v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64)
  v50:usize = buffer.len(v36)
  v51:u64 = int.cast(v50) {"mode":"wrap"}
  v52:bool = compare.le(v41,v51)
  branch v52 b7(v36,v37,v38,v39,v40,v41) b6(v36,v37,v38,v39,v40,v41,v52)
block b6(v43:mutbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64,v49:bool)
  branch v49 b9(v43,v44,v45,v46,v47,v48) b10(v43,v44,v45,v46)
block b7(v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64)
  v69:usize = buffer.len(v53)
  v70:u64 = int.cast(v69) {"mode":"wrap"}
  v71:u64 = int.sub.wrap(v70,v58)
  v72:bool = compare.le(v56,v71)
  jump b6(v53,v54,v55,v56,v57,v58,v72)
block b9(v73:mutbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64)
  v85:u64 = const() {"value":2}
  v86:bool = compare.eq(v77,v85)
  branch v86 b11(v73,v74,v75,v76,v78) b16(v73,v74,v76,v78)
block b10(v79:mutbuf,v80:mutbuf,v81:u64,v82:u64)
  v141:u64 = const() {"value":255}
  v142:u64 = bit.and(v81,v141)
  v143:u64 = call(v79,v80,v142) {"function":"f25"}
  v144:u64 = const() {"value":8}
  v145:u64 = int.shr.checked(v81,v144)
  v146:u64 = const() {"value":1}
  v147:u64 = int.sub.wrap(v82,v146)
  v148:u64 = call(v79,v80,v145,v147) {"function":"f45"}
  ret(v148)
block b11(v87:mutbuf,v88:mutbuf,v89:u64,v90:u64,v92:u64)
  v99:u64 = const() {"value":0}
  jump b13(v87,v88,v89,v90,v92,v99)
block b13(v100:mutbuf,v101:mutbuf,v102:u64,v103:u64,v105:u64,v106:u64)
  v107:bool = compare.lt(v106,v103)
  branch v107 b14(v100,v101,v102,v103,v105,v106) b16(v100,v101,v103,v105)
block b14(v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v113:u64,v114:u64)
  v122:u64 = int.add.wrap(v113,v114)
  v123:u64 = const() {"value":255}
  v124:u64 = bit.and(v110,v123)
  v125:usize = int.cast(v122) {"mode":"wrap"}
  v126:u8 = int.cast(v124) {"mode":"wrap"}
  _ = buffer.store(v108,v125,v126)
  v127:u64 = const() {"value":8}
  v128:u64 = int.shr.checked(v110,v127)
  v129:u64 = const() {"value":1}
  v130:u64 = int.add.wrap(v114,v129)
  jump b13(v108,v109,v128,v111,v113,v130)
block b16(v131:mutbuf,v132:mutbuf,v134:u64,v136:u64)
  v137:u64 = const() {"value":56}
  v138:u64 = int.add.wrap(v136,v134)
  v139:u64 = call(v132,v137,v138) {"function":"f38"}
  v140:u64 = const() {"value":0}
  ret(v140)
end
fn f46(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = call(v6) {"function":"f97"}
  v10:u64 = const() {"value":1}
  v11:bool = compare.eq(v9,v10)
  branch v11 b1(v0,v1,v2,v3,v4,v5,v6,v7,v8) b2(v0,v1,v2,v3,v4,v5,v6,v7,v8)
block b1(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64)
  v30:u64 = call(v12,v13,v14,v15,v16,v17,v18,v19,v20) {"function":"f101"}
  ret(v30)
block b2(v21:mutbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64)
  v31:u64 = const() {"value":0}
  v32:u64 = call(v21,v22,v31,v25,v31) {"function":"f17"}
  v33:u64 = const() {"value":361}
  v34:bool = compare.eq(v23,v33)
  branch v34 b3(v21,v22,v24,v27,v29) b4(v21,v22,v23,v24,v26,v27,v28,v29)
block b3(v35:mutbuf,v36:mutbuf,v38:u64,v41:u64,v43:u64)
  v53:u64 = const() {"value":1}
  v54:bool = compare.ne(v38,v53)
  v55:bool = compare.lt(v41,v53)
  v56:bool = bool.or(v54,v55)
  v57:u64 = const() {"value":4}
  v58:bool = compare.gt(v41,v57)
  v59:u64 = const() {"value":10}
  v60:bool = compare.ne(v41,v59)
  v61:bool = bool.and(v58,v60)
  v62:bool = bool.or(v56,v61)
  v63:bool = compare.ne(v43,v41)
  v64:bool = bool.or(v62,v63)
  v65:u64 = const() {"value":31}
  v66:u64 = call(v64,v36,v65) {"function":"f110"}
  v67:u64 = const() {"value":13694792}
  v68:u64 = const() {"value":3}
  v69:u64 = call(v35,v36,v67,v68) {"function":"f45"}
  v70:u64 = call(v35,v36,v43) {"function":"f19"}
  v71:u64 = const() {"value":0}
  ret(v71)
block b4(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v72:u64 = const() {"value":368}
  v73:bool = compare.eq(v46,v72)
  branch v73 b5(v44,v45,v47,v50,v52) b6(v44,v45,v46,v47,v49,v50,v51,v52)
block b5(v74:mutbuf,v75:mutbuf,v77:u64,v80:u64,v82:u64)
  v92:u64 = const() {"value":1}
  v93:bool = compare.ne(v77,v92)
  v94:bool = compare.lt(v80,v92)
  v95:bool = bool.or(v93,v94)
  v96:u64 = const() {"value":4}
  v97:bool = compare.gt(v80,v96)
  v98:u64 = const() {"value":10}
  v99:bool = compare.ne(v80,v98)
  v100:bool = bool.and(v97,v99)
  v101:bool = bool.or(v95,v100)
  v102:bool = compare.ne(v82,v80)
  v103:bool = bool.or(v101,v102)
  v104:u64 = const() {"value":31}
  v105:u64 = call(v103,v75,v104) {"function":"f110"}
  v106:u64 = const() {"value":3112727966942536}
  v107:u64 = const() {"value":7}
  v108:u64 = call(v74,v75,v106,v107) {"function":"f45"}
  v109:u64 = const() {"value":0}
  ret(v109)
block b6(v83:mutbuf,v84:mutbuf,v85:u64,v86:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v110:u64 = const() {"value":2}
  v111:bool = compare.ne(v86,v110)
  v112:bool = compare.ne(v89,v90)
  v113:bool = bool.or(v111,v112)
  v114:bool = compare.ne(v91,v89)
  v115:bool = bool.or(v113,v114)
  v116:u64 = const() {"value":0}
  v117:bool = compare.eq(v91,v116)
  v118:bool = bool.or(v115,v117)
  v119:u64 = const() {"value":4}
  v120:bool = compare.gt(v91,v119)
  v121:u64 = const() {"value":10}
  v122:bool = compare.ne(v91,v121)
  v123:bool = bool.and(v120,v122)
  v124:bool = bool.or(v118,v123)
  v125:u64 = const() {"value":34}
  v126:u64 = call(v124,v84,v125) {"function":"f110"}
  v127:u64 = const() {"value":1}
  v128:u64 = call(v83,v84,v127,v88,v116) {"function":"f17"}
  v129:u64 = const() {"value":366}
  v130:bool = compare.eq(v85,v129)
  v131:u64 = const() {"value":367}
  v132:bool = compare.eq(v85,v131)
  v133:bool = bool.or(v130,v132)
  branch v133 b7(v83,v84,v85) b8(v83,v84,v85,v91)
block b7(v134:mutbuf,v135:mutbuf,v136:u64)
  v152:u64 = const() {"value":3112727984309576}
  v153:u64 = const() {"value":7}
  v154:u64 = call(v134,v135,v152,v153) {"function":"f45"}
  v155:u64 = const() {"value":1039235863089}
  v156:u64 = const() {"value":5}
  v157:u64 = call(v134,v135,v155,v156) {"function":"f45"}
  v158:u64 = const() {"value":367}
  v159:bool = compare.eq(v136,v158)
  branch v159 b9(v134,v135) b11(v134,v135)
block b8(v143:mutbuf,v144:mutbuf,v145:u64,v151:u64)
  v191:u64 = const() {"value":365}
  v192:bool = compare.eq(v145,v191)
  branch v192 b12(v143,v144,v145,v151) b13(v143,v144,v145,v151)
block b9(v160:mutbuf,v161:mutbuf)
  v178:u64 = const() {"value":13666632}
  v179:u64 = const() {"value":3}
  v180:u64 = call(v160,v161,v178,v179) {"function":"f45"}
  jump b11(v160,v161)
block b11(v181:mutbuf,v182:mutbuf)
  v190:u64 = const() {"value":0}
  ret(v190)
block b12(v193:mutbuf,v194:mutbuf,v195:u64,v201:u64)
  v211:u64 = const() {"value":3112727952357192}
  v212:u64 = const() {"value":7}
  v213:u64 = call(v193,v194,v211,v212) {"function":"f45"}
  jump b19(v193,v194,v195,v201)
block b13(v202:mutbuf,v203:mutbuf,v204:u64,v210:u64)
  v214:u64 = const() {"value":362}
  v215:bool = compare.ne(v204,v214)
  v216:u64 = const() {"value":363}
  v217:bool = compare.ne(v204,v216)
  v218:bool = bool.and(v215,v217)
  branch v218 b14(v202,v203) b15(v202,v203,v204,v210)
block b14(v219:mutbuf,v220:mutbuf)
  v237:u64 = const() {"value":36}
  v238:u64 = call(v220,v237) {"function":"f35"}
  ret(v238)
block b15(v228:mutbuf,v229:mutbuf,v230:u64,v236:u64)
  v239:u64 = const() {"value":72}
  v240:u64 = call(v228,v229,v239) {"function":"f25"}
  v241:u64 = const() {"value":362}
  v242:bool = compare.eq(v230,v241)
  branch v242 b16(v228,v229,v230,v236) b17(v228,v229,v230,v236)
block b16(v243:mutbuf,v244:mutbuf,v245:u64,v251:u64)
  v261:u64 = const() {"value":1}
  v262:u64 = call(v243,v244,v261) {"function":"f25"}
  jump b18(v243,v244,v245,v251)
block b17(v252:mutbuf,v253:mutbuf,v254:u64,v260:u64)
  v263:u64 = const() {"value":41}
  v264:u64 = call(v252,v253,v263) {"function":"f25"}
  jump b18(v252,v253,v254,v260)
block b18(v265:mutbuf,v266:mutbuf,v267:u64,v273:u64)
  v274:u64 = const() {"value":47496459208}
  v275:u64 = const() {"value":5}
  v276:u64 = call(v265,v266,v274,v275) {"function":"f45"}
  jump b19(v265,v266,v267,v273)
block b19(v277:mutbuf,v278:mutbuf,v279:u64,v285:u64)
  v286:u64 = const() {"value":362}
  v287:bool = compare.eq(v279,v286)
  v288:u64 = const() {"value":365}
  v289:bool = compare.eq(v279,v288)
  v290:bool = bool.or(v287,v289)
  v291:u64 = const() {"value":3}
  v292:bool = compare.eq(v285,v291)
  v293:u64 = const() {"value":4}
  v294:bool = compare.eq(v285,v293)
  v295:bool = bool.or(v292,v294)
  v296:u64 = const() {"value":10}
  v297:bool = compare.eq(v285,v296)
  v298:bool = bool.or(v295,v297)
  v299:bool = bool.and(v290,v298)
  branch v299 b20(v277,v278,v285) b22(v277,v278,v285)
block b20(v300:mutbuf,v301:mutbuf,v308:u64)
  v318:u64 = const() {"value":12683592}
  v319:u64 = const() {"value":3}
  v320:u64 = call(v300,v301,v318,v319) {"function":"f45"}
  v321:u64 = call(v300,v301,v308) {"function":"f19"}
  v322:u64 = const() {"value":3112727967447368}
  v323:u64 = const() {"value":7}
  v324:u64 = call(v300,v301,v322,v323) {"function":"f45"}
  jump b22(v300,v301,v308)
block b22(v325:mutbuf,v326:mutbuf,v333:u64)
  v334:u64 = call(v325,v326,v333) {"function":"f19"}
  v335:u64 = const() {"value":0}
  ret(v335)
end
fn f47(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":3}
  v9:bool = compare.ne(v2,v8)
  branch v9 b2(v0,v1,v3,v4,v6,v7,v9) b1(v0,v1,v3,v4,v5,v6,v7)
block b1(v10:mutbuf,v11:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64,v17:u64)
  v28:u64 = const() {"value":5}
  v29:bool = compare.ne(v15,v28)
  jump b2(v10,v11,v13,v14,v16,v17,v29)
block b2(v19:mutbuf,v20:mutbuf,v22:u64,v23:u64,v25:u64,v26:u64,v27:bool)
  branch v27 b4(v19,v20,v22,v23,v25,v26,v27) b3(v19,v20,v22,v23,v25,v26)
block b3(v30:mutbuf,v31:mutbuf,v33:u64,v34:u64,v36:u64,v37:u64)
  v48:u64 = call(v36) {"function":"f98"}
  v49:u64 = const() {"value":1}
  v50:bool = compare.ne(v48,v49)
  jump b4(v30,v31,v33,v34,v36,v37,v50)
block b4(v39:mutbuf,v40:mutbuf,v42:u64,v43:u64,v45:u64,v46:u64,v47:bool)
  branch v47 b6(v39,v40,v42,v43,v45,v47) b5(v39,v40,v42,v43,v45,v46)
block b5(v51:mutbuf,v52:mutbuf,v54:u64,v55:u64,v57:u64,v58:u64)
  v69:bool = compare.ne(v58,v57)
  jump b6(v51,v52,v54,v55,v57,v69)
block b6(v60:mutbuf,v61:mutbuf,v63:u64,v64:u64,v66:u64,v68:bool)
  branch v68 b8(v60,v61,v63,v64,v68) b7(v60,v61,v63,v64,v66)
block b7(v70:mutbuf,v71:mutbuf,v73:u64,v74:u64,v76:u64)
  v90:u64 = const() {"value":569360}
  v91:u64 = call(v71,v90) {"function":"f37"}
  v92:u64 = call(v71,v91) {"function":"f9"}
  v93:bool = compare.ne(v92,v76)
  jump b8(v70,v71,v73,v74,v93)
block b8(v79:mutbuf,v80:mutbuf,v82:u64,v83:u64,v87:bool)
  v94:u64 = const() {"value":60}
  v95:u64 = call(v87,v80,v94) {"function":"f110"}
  v96:u64 = const() {"value":2}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v79,v80,v96,v82,v97) {"function":"f17"}
  v99:u64 = const() {"value":1}
  v100:u64 = call(v79,v80,v99,v83,v97) {"function":"f17"}
  v103:u64 = const() {"value":569360}
  v104:u64 = call(v80,v103) {"function":"f37"}
  v105:u64 = call(v79,v80,v97,v104,v97) {"function":"f17"}
  v106:u64 = const() {"value":54400602453738824}
  v107:u64 = const() {"value":7}
  v108:u64 = call(v79,v80,v106,v107) {"function":"f45"}
  ret(v97)
end
fn f48(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:u64 = const() {"value":1}
  v7:u64 = call(v0,v1,v5,v2,v6) {"function":"f17"}
  v8:u64 = call(v0,v1,v6,v3,v5) {"function":"f17"}
  v9:u64 = const() {"value":3112728000543048}
  v10:u64 = const() {"value":7}
  v11:u64 = call(v0,v1,v9,v10) {"function":"f45"}
  v12:u64 = const() {"value":13117768}
  v13:u64 = const() {"value":3}
  v14:u64 = call(v0,v1,v12,v13) {"function":"f45"}
  v15:u64 = call(v0,v1,v6,v4,v5) {"function":"f17"}
  v16:u64 = call(v0,v1,v9,v10) {"function":"f45"}
  ret(v5)
end
fn f49(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = call(v1,v4) {"function":"f52"}
  v10:u64 = const() {"value":7}
  v11:bool = compare.ne(v6,v10)
  v12:u64 = const() {"value":0}
  v13:bool = compare.ne(v8,v12)
  v14:bool = bool.or(v11,v13)
  branch v14 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5,v7)
block b1(v15:mutbuf,v16:mutbuf)
  v33:u64 = const() {"value":61}
  v34:u64 = call(v16,v33) {"function":"f35"}
  ret(v34)
block b2(v24:mutbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64,v31:u64)
  v37:u64 = const() {"value":569360}
  v38:u64 = call(v25,v37) {"function":"f37"}
  v40:u64 = const() {"value":569368}
  v41:u64 = call(v25,v40) {"function":"f37"}
  v43:u64 = const() {"value":569376}
  v44:u64 = call(v25,v43) {"function":"f37"}
  v45:u64 = const() {"value":369}
  v46:bool = compare.eq(v26,v45)
  branch v46 b3(v24,v25,v27,v28,v29,v31) b4(v24,v25,v26,v27,v28,v29,v31,v38,v41,v44)
block b3(v47:mutbuf,v48:mutbuf,v50:u64,v51:u64,v52:u64,v54:u64)
  v71:u64 = const() {"value":2}
  v72:bool = compare.ne(v50,v71)
  v73:u64 = const() {"value":4}
  v74:bool = compare.ne(v54,v73)
  v75:bool = bool.or(v72,v74)
  branch v75 b5(v47,v48) b6(v47,v48,v51,v52)
block b4(v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v66:u64,v68:u64,v69:u64,v70:u64)
  v111:u64 = const() {"value":370}
  v112:bool = compare.eq(v61,v111)
  branch v112 b7(v59,v60,v61,v62,v63,v64,v66,v68,v69) b8(v59,v60,v61,v62,v63,v64,v66,v68,v69,v70)
block b5(v76:mutbuf,v77:mutbuf)
  v100:u64 = const() {"value":61}
  v101:u64 = call(v77,v100) {"function":"f35"}
  ret(v101)
block b6(v88:mutbuf,v89:mutbuf,v92:u64,v93:u64)
  v102:u64 = const() {"value":1}
  v103:u64 = call(v88,v89,v102,v92,v102) {"function":"f17"}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v88,v89,v104,v93,v104) {"function":"f17"}
  v106:u64 = const() {"value":7}
  v107:u64 = call(v88,v89,v106,v92,v104) {"function":"f17"}
  v108:u64 = const() {"value":11203580}
  v109:u64 = const() {"value":3}
  v110:u64 = call(v88,v89,v108,v109) {"function":"f45"}
  ret(v104)
block b7(v113:mutbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v120:u64,v122:u64,v123:u64)
  v137:u64 = const() {"value":4}
  v138:bool = compare.ne(v116,v137)
  branch v138 b10(v113,v114,v115,v117,v118,v122,v123,v138) b9(v113,v114,v115,v117,v118,v120,v122,v123)
block b8(v125:mutbuf,v126:mutbuf,v127:u64,v128:u64,v129:u64,v130:u64,v132:u64,v134:u64,v135:u64,v136:u64)
  v252:u64 = const() {"value":373}
  v253:bool = compare.eq(v127,v252)
  branch v253 b17(v125,v126,v127,v128,v129,v130,v132,v134,v135) b18(v125,v126,v127,v128,v129,v130,v132,v134,v135,v136)
block b9(v139:mutbuf,v140:mutbuf,v141:u64,v143:u64,v144:u64,v146:u64,v148:u64,v149:u64)
  v165:u64 = const() {"value":2}
  v166:bool = compare.ne(v146,v165)
  jump b10(v139,v140,v141,v143,v144,v148,v149,v166)
block b10(v152:mutbuf,v153:mutbuf,v154:u64,v156:u64,v157:u64,v161:u64,v162:u64,v164:bool)
  branch v164 b12(v152,v153,v154,v156,v157,v161,v162,v164) b11(v152,v153,v154,v156,v157,v161,v162)
block b11(v167:mutbuf,v168:mutbuf,v169:u64,v171:u64,v172:u64,v176:u64,v177:u64)
  v193:u64 = call(v168,v176) {"function":"f9"}
  v194:u64 = const() {"value":2}
  v195:bool = compare.ne(v193,v194)
  jump b12(v167,v168,v169,v171,v172,v176,v177,v195)
block b12(v180:mutbuf,v181:mutbuf,v182:u64,v184:u64,v185:u64,v189:u64,v190:u64,v192:bool)
  branch v192 b14(v180,v181,v182,v184,v185,v189,v190,v192) b13(v180,v181,v182,v184,v185,v189,v190)
block b13(v196:mutbuf,v197:mutbuf,v198:u64,v200:u64,v201:u64,v205:u64,v206:u64)
  v222:u64 = call(v197,v206) {"function":"f9"}
  v223:u64 = const() {"value":4}
  v224:bool = compare.ne(v222,v223)
  jump b14(v196,v197,v198,v200,v201,v205,v206,v224)
block b14(v209:mutbuf,v210:mutbuf,v211:u64,v213:u64,v214:u64,v218:u64,v219:u64,v221:bool)
  branch v221 b15(v209,v210) b16(v209,v210,v211,v213,v214,v218,v219)
block b15(v225:mutbuf,v226:mutbuf)
  v249:u64 = const() {"value":61}
  v250:u64 = call(v226,v249) {"function":"f35"}
  ret(v250)
block b16(v237:mutbuf,v238:mutbuf,v239:u64,v241:u64,v242:u64,v246:u64,v247:u64)
  v251:u64 = call(v237,v238,v241,v242,v246) {"function":"f48"}
  jump b51(v237,v238,v239,v241,v242,v246,v247)
block b17(v254:mutbuf,v255:mutbuf,v256:u64,v257:u64,v258:u64,v259:u64,v261:u64,v263:u64,v264:u64)
  v278:u64 = const() {"value":4}
  v279:bool = compare.ne(v257,v278)
  branch v279 b20(v254,v255,v256,v258,v259,v263,v264,v279) b19(v254,v255,v256,v258,v259,v261,v263,v264)
block b18(v266:mutbuf,v267:mutbuf,v268:u64,v269:u64,v270:u64,v271:u64,v273:u64,v275:u64,v276:u64,v277:u64)
  v394:u64 = const() {"value":6}
  v395:bool = compare.ne(v273,v394)
  branch v395 b27(v266,v267) b28(v266,v267,v268,v269,v270,v271,v275,v276,v277)
block b19(v280:mutbuf,v281:mutbuf,v282:u64,v284:u64,v285:u64,v287:u64,v289:u64,v290:u64)
  v306:u64 = const() {"value":2}
  v307:bool = compare.ne(v287,v306)
  jump b20(v280,v281,v282,v284,v285,v289,v290,v307)
block b20(v293:mutbuf,v294:mutbuf,v295:u64,v297:u64,v298:u64,v302:u64,v303:u64,v305:bool)
  branch v305 b22(v293,v294,v295,v297,v298,v302,v303,v305) b21(v293,v294,v295,v297,v298,v302,v303)
block b21(v308:mutbuf,v309:mutbuf,v310:u64,v312:u64,v313:u64,v317:u64,v318:u64)
  v334:u64 = call(v309,v317) {"function":"f9"}
  v335:u64 = const() {"value":2}
  v336:bool = compare.ne(v334,v335)
  jump b22(v308,v309,v310,v312,v313,v317,v318,v336)
block b22(v321:mutbuf,v322:mutbuf,v323:u64,v325:u64,v326:u64,v330:u64,v331:u64,v333:bool)
  branch v333 b24(v321,v322,v323,v325,v326,v330,v331,v333) b23(v321,v322,v323,v325,v326,v330,v331)
block b23(v337:mutbuf,v338:mutbuf,v339:u64,v341:u64,v342:u64,v346:u64,v347:u64)
  v363:u64 = call(v338,v347) {"function":"f9"}
  v364:u64 = const() {"value":2}
  v365:bool = compare.ne(v363,v364)
  jump b24(v337,v338,v339,v341,v342,v346,v347,v365)
block b24(v350:mutbuf,v351:mutbuf,v352:u64,v354:u64,v355:u64,v359:u64,v360:u64,v362:bool)
  branch v362 b25(v350,v351) b26(v350,v351,v352,v354,v355,v359,v360)
block b25(v366:mutbuf,v367:mutbuf)
  v390:u64 = const() {"value":61}
  v391:u64 = call(v367,v390) {"function":"f35"}
  ret(v391)
block b26(v378:mutbuf,v379:mutbuf,v380:u64,v382:u64,v383:u64,v387:u64,v388:u64)
  v392:u64 = call(v378,v379,v382,v383,v388) {"function":"f48"}
  v393:u64 = call(v378,v379,v382,v387,v388) {"function":"f48"}
  jump b51(v378,v379,v380,v382,v383,v387,v388)
block b27(v396:mutbuf,v397:mutbuf)
  v420:u64 = const() {"value":61}
  v421:u64 = call(v397,v420) {"function":"f35"}
  ret(v421)
block b28(v408:mutbuf,v409:mutbuf,v410:u64,v411:u64,v412:u64,v413:u64,v417:u64,v418:u64,v419:u64)
  v422:u64 = call(v409,v413) {"function":"f52"}
  v424:usize = const() {"value":264}
  v425:u8 = buffer.load(v409,v424)
  v426:u64 = int.cast(v425) {"mode":"wrap"}
  v427:u64 = const() {"value":1}
  v428:bool = compare.eq(v426,v427)
  branch v428 b29(v408,v409,v410,v411,v412,v413,v417,v418,v419) b30(v408,v409,v410,v411,v412,v413,v417,v418,v419,v428)
block b29(v429:mutbuf,v430:mutbuf,v431:u64,v432:u64,v433:u64,v434:u64,v438:u64,v439:u64,v440:u64)
  v455:u64 = const() {"value":2711552}
  v456:u64 = const() {"value":24}
  v457:u64 = int.mul.wrap(v433,v456)
  v458:u64 = int.add.wrap(v455,v457)
  v459:u64 = call(v430,v458) {"function":"f37"}
  v460:u64 = int.mul.wrap(v434,v456)
  v461:u64 = int.add.wrap(v455,v460)
  v462:u64 = call(v430,v461) {"function":"f37"}
  v463:bool = compare.eq(v459,v462)
  jump b30(v429,v430,v431,v432,v433,v434,v438,v439,v440,v463)
block b30(v442:mutbuf,v443:mutbuf,v444:u64,v445:u64,v446:u64,v447:u64,v451:u64,v452:u64,v453:u64,v454:bool)
  branch v454 b31(v442,v443) b32(v442,v443,v444,v445,v446,v447,v451,v452,v453)
block b31(v464:mutbuf,v465:mutbuf)
  v488:u64 = const() {"value":62}
  v489:u64 = call(v465,v488) {"function":"f35"}
  ret(v489)
block b32(v476:mutbuf,v477:mutbuf,v478:u64,v479:u64,v480:u64,v481:u64,v485:u64,v486:u64,v487:u64)
  v490:u64 = const() {"value":371}
  v491:bool = compare.eq(v478,v490)
  branch v491 b33(v476,v477,v478,v479,v480,v481,v485,v486) b34(v476,v477,v478,v479,v480,v481,v485,v486,v487)
block b33(v492:mutbuf,v493:mutbuf,v494:u64,v495:u64,v496:u64,v497:u64,v501:u64,v502:u64)
  v516:u64 = const() {"value":3}
  v517:bool = compare.ne(v495,v516)
  branch v517 b36(v492,v493,v494,v496,v497,v501,v502,v517) b35(v492,v493,v494,v496,v497,v501,v502)
block b34(v504:mutbuf,v505:mutbuf,v506:u64,v507:u64,v508:u64,v509:u64,v513:u64,v514:u64,v515:u64)
  v582:u64 = const() {"value":372}
  v583:bool = compare.ne(v506,v582)
  branch v583 b40(v504,v505,v506,v508,v509,v513,v514,v515,v583) b39(v504,v505,v506,v507,v508,v509,v513,v514,v515)
block b35(v518:mutbuf,v519:mutbuf,v520:u64,v522:u64,v523:u64,v527:u64,v528:u64)
  v544:u64 = call(v519,v527) {"function":"f9"}
  v545:u64 = const() {"value":2}
  v546:bool = compare.ne(v544,v545)
  jump b36(v518,v519,v520,v522,v523,v527,v528,v546)
block b36(v531:mutbuf,v532:mutbuf,v533:u64,v535:u64,v536:u64,v540:u64,v541:u64,v543:bool)
  branch v543 b37(v531,v532) b38(v531,v532,v533,v535,v536,v540,v541)
block b37(v547:mutbuf,v548:mutbuf)
  v571:u64 = const() {"value":61}
  v572:u64 = call(v548,v571) {"function":"f35"}
  ret(v572)
block b38(v559:mutbuf,v560:mutbuf,v561:u64,v563:u64,v564:u64,v568:u64,v569:u64)
  v573:u64 = const() {"value":1}
  v574:u64 = const() {"value":0}
  v575:u64 = call(v559,v560,v573,v568,v574) {"function":"f17"}
  v576:u64 = call(v559,v560,v574,v563,v573) {"function":"f17"}
  v577:u64 = const() {"value":3112728000543048}
  v578:u64 = const() {"value":7}
  v579:u64 = call(v559,v560,v577,v578) {"function":"f45"}
  v580:u64 = call(v559,v560,v574,v564,v573) {"function":"f17"}
  v581:u64 = call(v559,v560,v577,v578) {"function":"f45"}
  jump b51(v559,v560,v561,v563,v564,v568,v569)
block b39(v584:mutbuf,v585:mutbuf,v586:u64,v587:u64,v588:u64,v589:u64,v593:u64,v594:u64,v595:u64)
  v610:u64 = const() {"value":5}
  v611:bool = compare.ne(v587,v610)
  jump b40(v584,v585,v586,v588,v589,v593,v594,v595,v611)
block b40(v597:mutbuf,v598:mutbuf,v599:u64,v601:u64,v602:u64,v606:u64,v607:u64,v608:u64,v609:bool)
  branch v609 b42(v597,v598,v599,v601,v602,v606,v607,v608,v609) b41(v597,v598,v599,v601,v602,v606,v607,v608)
block b41(v612:mutbuf,v613:mutbuf,v614:u64,v616:u64,v617:u64,v621:u64,v622:u64,v623:u64)
  v638:u64 = call(v613,v621) {"function":"f9"}
  v639:u64 = const() {"value":2}
  v640:bool = compare.ne(v638,v639)
  jump b42(v612,v613,v614,v616,v617,v621,v622,v623,v640)
block b42(v625:mutbuf,v626:mutbuf,v627:u64,v629:u64,v630:u64,v634:u64,v635:u64,v636:u64,v637:bool)
  branch v637 b44(v625,v626,v627,v629,v630,v634,v635,v636,v637) b43(v625,v626,v627,v629,v630,v634,v635,v636)
block b43(v641:mutbuf,v642:mutbuf,v643:u64,v645:u64,v646:u64,v650:u64,v651:u64,v652:u64)
  v667:u64 = call(v642,v651) {"function":"f9"}
  v668:u64 = const() {"value":2}
  v669:bool = compare.ne(v667,v668)
  jump b44(v641,v642,v643,v645,v646,v650,v651,v652,v669)
block b44(v654:mutbuf,v655:mutbuf,v656:u64,v658:u64,v659:u64,v663:u64,v664:u64,v665:u64,v666:bool)
  branch v666 b46(v654,v655,v656,v658,v659,v663,v664,v665,v666) b45(v654,v655,v656,v658,v659,v663,v664,v665)
block b45(v670:mutbuf,v671:mutbuf,v672:u64,v674:u64,v675:u64,v679:u64,v680:u64,v681:u64)
  v696:u64 = call(v671,v681) {"function":"f9"}
  v697:u64 = const() {"value":2}
  v698:bool = compare.ne(v696,v697)
  jump b46(v670,v671,v672,v674,v675,v679,v680,v681,v698)
block b46(v683:mutbuf,v684:mutbuf,v685:u64,v687:u64,v688:u64,v692:u64,v693:u64,v694:u64,v695:bool)
  branch v695 b47(v683,v684) b48(v683,v684,v685,v687,v688,v692,v693,v694)
block b47(v699:mutbuf,v700:mutbuf)
  v723:u64 = const() {"value":61}
  v724:u64 = call(v700,v723) {"function":"f35"}
  ret(v724)
block b48(v711:mutbuf,v712:mutbuf,v713:u64,v715:u64,v716:u64,v720:u64,v721:u64,v722:u64)
  v725:u64 = call(v711,v712,v715,v720,v722) {"function":"f48"}
  v726:u64 = call(v711,v712,v716,v721,v722) {"function":"f48"}
  jump b51(v711,v712,v713,v715,v716,v720,v721)
block b51(v751:mutbuf,v752:mutbuf,v753:u64,v755:u64,v756:u64,v760:u64,v761:u64)
  v763:u64 = const() {"value":567200548168}
  v764:u64 = const() {"value":5}
  v765:u64 = call(v751,v752,v763,v764) {"function":"f45"}
  v766:u64 = const() {"value":56}
  v767:u64 = call(v752,v766) {"function":"f39"}
  v768:u64 = const() {"value":0}
  v769:u64 = call(v751,v752,v768) {"function":"f24"}
  v770:u64 = const() {"value":7}
  v771:u64 = call(v751,v752,v770,v755,v768) {"function":"f17"}
  v772:u64 = const() {"value":370}
  v773:bool = compare.eq(v753,v772)
  branch v773 b52(v751,v752,v756,v761,v767) b53(v751,v752,v753,v755,v756,v760,v761,v767)
block b52(v774:mutbuf,v775:mutbuf,v779:u64,v784:u64,v786:u64)
  v800:u64 = const() {"value":0}
  v801:u64 = call(v774,v775,v800,v779,v800) {"function":"f17"}
  v802:u64 = const() {"value":13041992}
  v803:u64 = const() {"value":3}
  v804:u64 = call(v774,v775,v802,v803) {"function":"f45"}
  v805:u64 = call(v774,v775,v800,v784,v800) {"function":"f17"}
  v806:u64 = const() {"value":11203580}
  v807:u64 = call(v774,v775,v806,v803) {"function":"f45"}
  jump b60(v774,v775,v786)
block b53(v787:mutbuf,v788:mutbuf,v789:u64,v791:u64,v792:u64,v796:u64,v797:u64,v799:u64)
  v808:u64 = const() {"value":373}
  v809:bool = compare.eq(v789,v808)
  branch v809 b54(v787,v788,v791,v792,v796,v799) b55(v787,v788,v789,v792,v796,v797,v799)
block b54(v810:mutbuf,v811:mutbuf,v814:u64,v815:u64,v819:u64,v822:u64)
  v836:u64 = const() {"value":6}
  v837:u64 = const() {"value":0}
  v838:u64 = call(v810,v811,v836,v814,v837) {"function":"f17"}
  v839:u64 = call(v810,v811,v837,v815,v837) {"function":"f17"}
  v840:u64 = const() {"value":13041992}
  v841:u64 = const() {"value":3}
  v842:u64 = call(v810,v811,v840,v841) {"function":"f45"}
  v843:u64 = call(v810,v811,v837,v819,v837) {"function":"f17"}
  v844:u64 = const() {"value":12976456}
  v845:u64 = call(v810,v811,v844,v841) {"function":"f45"}
  v846:u64 = const() {"value":70715390280}
  v847:u64 = const() {"value":5}
  v848:u64 = call(v810,v811,v846,v847) {"function":"f45"}
  v849:u64 = const() {"value":1095476481352}
  v850:u64 = call(v810,v811,v849,v847) {"function":"f45"}
  v851:u64 = const() {"value":1095459179848}
  v852:u64 = call(v810,v811,v851,v847) {"function":"f45"}
  v853:u64 = const() {"value":17580931357438440445}
  v854:u64 = const() {"value":8}
  v855:u64 = call(v810,v811,v853,v854) {"function":"f45"}
  v856:u64 = const() {"value":164}
  v857:u64 = call(v810,v811,v856) {"function":"f25"}
  jump b60(v810,v811,v822)
block b55(v823:mutbuf,v824:mutbuf,v825:u64,v828:u64,v832:u64,v833:u64,v835:u64)
  v858:u64 = const() {"value":6}
  v859:u64 = const() {"value":0}
  v860:u64 = call(v823,v824,v858,v828,v859) {"function":"f17"}
  v861:u64 = const() {"value":372}
  v862:bool = compare.eq(v825,v861)
  branch v862 b56(v823,v824,v832,v833,v835) b58(v823,v824,v835)
block b56(v863:mutbuf,v864:mutbuf,v872:u64,v873:u64,v875:u64)
  v889:u64 = const() {"value":0}
  v890:u64 = call(v863,v864,v889,v872,v889) {"function":"f17"}
  v891:u64 = const() {"value":13041992}
  v892:u64 = const() {"value":3}
  v893:u64 = call(v863,v864,v891,v892) {"function":"f45"}
  v894:u64 = call(v863,v864,v889,v873,v889) {"function":"f17"}
  v895:u64 = const() {"value":12976456}
  v896:u64 = call(v863,v864,v895,v892) {"function":"f45"}
  jump b58(v863,v864,v875)
block b58(v897:mutbuf,v898:mutbuf,v909:u64)
  v910:u64 = const() {"value":10810364}
  v911:u64 = const() {"value":3}
  v912:u64 = call(v897,v898,v910,v911) {"function":"f45"}
  jump b60(v897,v898,v909)
block b60(v926:mutbuf,v927:mutbuf,v938:u64)
  v940:usize = const() {"value":48}
  v941:u8 = buffer.load(v927,v940)
  v942:u64 = int.cast(v941) {"mode":"wrap"}
  v943:u64 = const() {"value":2}
  v944:bool = compare.eq(v942,v943)
  branch v944 b61(v926,v927,v938) b63(v926,v927)
block b61(v945:mutbuf,v946:mutbuf,v957:u64)
  v971:u64 = const() {"value":56}
  v972:u64 = call(v946,v971) {"function":"f39"}
  v973:u64 = int.sub.wrap(v972,v957)
  v974:u64 = const() {"value":4}
  v975:u64 = int.sub.wrap(v973,v974)
  v976:u64 = call(v945,v957,v975) {"function":"f26"}
  jump b63(v945,v946)
block b63(v977:mutbuf,v978:mutbuf)
  v990:u64 = const() {"value":0}
  ret(v990)
end
fn f50(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = const() {"value":356}
  v10:bool = compare.eq(v2,v9)
  v11:u64 = const() {"value":357}
  v12:bool = compare.eq(v2,v11)
  v13:bool = bool.or(v10,v12)
  v14:u64 = const() {"value":398}
  v15:bool = compare.ge(v2,v14)
  v16:u64 = const() {"value":401}
  v17:bool = compare.le(v2,v16)
  v18:bool = bool.and(v15,v17)
  v19:bool = bool.or(v13,v18)
  branch v19 b1(v0,v1,v2,v3,v4,v5,v6,v7,v8) b2(v0,v1,v2,v3,v4,v5,v6,v7,v8)
block b1(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64)
  v38:u64 = call(v20,v21,v22,v23,v24,v25,v26,v27,v28) {"function":"f125"}
  ret(v38)
block b2(v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64)
  v39:u64 = const() {"value":369}
  v40:bool = compare.ge(v31,v39)
  v41:u64 = const() {"value":373}
  v42:bool = compare.le(v31,v41)
  v43:bool = bool.and(v40,v42)
  branch v43 b3(v29,v30,v31,v32,v33,v34,v35,v36,v37) b4(v29,v30,v31,v32,v33,v34,v35,v36,v37)
block b3(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v62:u64 = call(v44,v45,v46,v47,v48,v49,v50,v51,v52) {"function":"f49"}
  ret(v62)
block b4(v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v63:u64 = call(v53,v54,v55,v56,v57,v58,v59,v60,v61) {"function":"f7"}
  ret(v63)
end
fn f51(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2031616}
  v3:u64 = const() {"value":16}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"f37"}
  v9:u64 = const() {"value":88}
  v10:u64 = call(v0,v9) {"function":"f39"}
  v11:u64 = const() {"value":1}
  v12:u64 = int.add.wrap(v10,v11)
  v13:bool = compare.eq(v8,v12)
  branch v13 b1(v0,v1) b2(v0,v1,v13)
block b1(v14:mutbuf,v15:u64)
  v20:u64 = const() {"value":2031616}
  v21:u64 = const() {"value":16}
  v22:u64 = int.mul.wrap(v15,v21)
  v23:u64 = int.add.wrap(v20,v22)
  v24:usize = int.cast(v23) {"mode":"wrap"}
  v25:u8 = buffer.load(v14,v24)
  v26:u64 = int.cast(v25) {"mode":"wrap"}
  v27:u64 = call(v26) {"function":"f66"}
  v28:u64 = const() {"value":1}
  v29:bool = compare.eq(v27,v28)
  jump b2(v14,v15,v29)
block b2(v17:mutbuf,v18:u64,v19:bool)
  branch v19 b3(v17,v18) b4(v17,v19)
block b3(v30:mutbuf,v31:u64)
  v36:u64 = const() {"value":2711552}
  v37:u64 = const() {"value":24}
  v38:u64 = int.mul.wrap(v31,v37)
  v39:u64 = int.add.wrap(v36,v38)
  v40:u64 = const() {"value":16}
  v41:u64 = int.add.wrap(v39,v40)
  v42:usize = int.cast(v41) {"mode":"wrap"}
  v43:u8 = buffer.load(v30,v42)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:u64 = const() {"value":1}
  v46:bool = compare.eq(v44,v45)
  jump b4(v30,v46)
block b4(v33:mutbuf,v35:bool)
  v47:u64 = const() {"value":1}
  v48:u64 = const() {"value":0}
  v49:u64 = select(v35,v47,v48)
  ret(v49)
end
fn f52(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v3:usize = const() {"value":264}
  v4:u8 = buffer.load(v0,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b2(v0,v1,v7) b1(v0,v1)
block b1(v8:mutbuf,v9:u64)
  v14:u64 = const() {"value":280}
  v15:u64 = call(v8,v14) {"function":"f37"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  jump b2(v8,v9,v17)
block b2(v11:mutbuf,v12:u64,v13:bool)
  branch v13 b3(v11) b4(v11,v12)
block b3(v18:mutbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b4(v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":480}
  v24:u64 = call(v20,v23) {"function":"f37"}
  v25:u64 = const() {"value":0}
  jump b5(v20,v21,v24,v25)
block b5(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v30:bool = compare.lt(v29,v28)
  branch v30 b6(v26,v27,v28,v29) b7(v26)
block b6(v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v39:u64 = call(v31,v34) {"function":"f51"}
  v40:u64 = const() {"value":1}
  v41:bool = compare.eq(v39,v40)
  branch v41 b8(v31,v32,v33,v34) b9(v31,v32,v33,v34,v41)
block b7(v35:mutbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b8(v42:mutbuf,v43:u64,v44:u64,v45:u64)
  v52:u64 = const() {"value":2711552}
  v53:u64 = const() {"value":24}
  v54:u64 = int.mul.wrap(v45,v53)
  v55:u64 = int.add.wrap(v52,v54)
  v56:u64 = const() {"value":8}
  v57:u64 = int.add.wrap(v55,v56)
  v58:u64 = call(v42,v57) {"function":"f37"}
  v59:u64 = const() {"value":1}
  v60:u64 = int.add.wrap(v43,v59)
  v61:bool = compare.eq(v58,v60)
  jump b9(v42,v43,v44,v45,v61)
block b9(v47:mutbuf,v48:u64,v49:u64,v50:u64,v51:bool)
  branch v51 b10(v47) b11(v47,v48,v49,v50)
block b10(v62:mutbuf)
  v70:u64 = const() {"value":62}
  v71:u64 = call(v62,v70) {"function":"f35"}
  ret(v71)
block b11(v66:mutbuf,v67:u64,v68:u64,v69:u64)
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v69,v72)
  jump b5(v66,v67,v68,v73)
end
fn f53(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v4,v5)
block b1(v6:mutbuf,v7:u64,v9:u64,v10:u64)
  v11:u64 = const() {"value":0}
  v12:bool = compare.ne(v9,v11)
  v13:u64 = const() {"value":4096}
  v14:bool = compare.lt(v10,v13)
  v15:bool = bool.and(v12,v14)
  branch v15 b2(v6,v7,v9,v10) b3(v6,v9)
block b2(v16:mutbuf,v17:u64,v19:u64,v20:u64)
  v26:u64 = const() {"value":1}
  v27:u64 = int.add.wrap(v17,v26)
  v28:bool = compare.eq(v19,v27)
  branch v28 b4(v16) b5(v16,v17,v19,v20)
block b3(v21:mutbuf,v24:u64)
  v50:u64 = const() {"value":0}
  v51:bool = compare.ne(v24,v50)
  v52:u64 = const() {"value":62}
  v53:u64 = call(v51,v21,v52) {"function":"f110"}
  ret(v50)
block b4(v29:mutbuf)
  v39:u64 = const() {"value":1}
  ret(v39)
block b5(v34:mutbuf,v35:u64,v37:u64,v38:u64)
  v40:u64 = const() {"value":2711552}
  v41:u64 = const() {"value":1}
  v42:u64 = int.sub.wrap(v37,v41)
  v43:u64 = const() {"value":24}
  v44:u64 = int.mul.wrap(v42,v43)
  v45:u64 = int.add.wrap(v40,v44)
  v46:u64 = const() {"value":8}
  v47:u64 = int.add.wrap(v45,v46)
  v48:u64 = call(v34,v47) {"function":"f37"}
  v49:u64 = int.add.wrap(v38,v41)
  jump b1(v34,v35,v48,v49)
end
fn f54(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":1}
  v7:bool = compare.ne(v2,v6)
  v8:u64 = const() {"value":6}
  v9:bool = compare.lt(v4,v8)
  v10:bool = bool.or(v7,v9)
  v11:u64 = const() {"value":8}
  v12:bool = compare.gt(v4,v11)
  v13:bool = bool.or(v10,v12)
  branch v13 b1(v0) b2(v0,v1,v3,v4,v5)
block b1(v14:mutbuf)
  v26:u64 = const() {"value":62}
  v27:u64 = call(v14,v26) {"function":"f35"}
  ret(v27)
block b2(v20:mutbuf,v21:u64,v23:u64,v24:u64,v25:u64)
  v28:u64 = const() {"value":376}
  v29:bool = compare.eq(v21,v28)
  branch v29 b3(v20,v23,v24,v25) b4(v20,v21,v23,v24,v25)
block b3(v30:mutbuf,v33:u64,v34:u64,v35:u64)
  v42:u64 = const() {"value":0}
  v43:bool = compare.ne(v35,v42)
  v44:u64 = const() {"value":7}
  v45:bool = compare.gt(v34,v44)
  v46:bool = bool.or(v43,v45)
  branch v46 b5(v30) b6(v30,v33)
block b4(v36:mutbuf,v37:u64,v39:u64,v40:u64,v41:u64)
  v123:u64 = const() {"value":374}
  v124:bool = compare.eq(v37,v123)
  branch v124 b12(v36,v39,v41) b13(v36,v37,v39,v40,v41)
block b5(v47:mutbuf)
  v59:u64 = const() {"value":62}
  v60:u64 = call(v47,v59) {"function":"f35"}
  ret(v60)
block b6(v53:mutbuf,v56:u64)
  v62:usize = const() {"value":264}
  v63:u8 = buffer.load(v53,v62)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:u64 = const() {"value":1}
  v66:bool = compare.eq(v64,v65)
  branch v66 b7(v53,v56) b11(v53)
block b7(v67:mutbuf,v70:u64)
  v79:u64 = const() {"value":2711552}
  v80:u64 = const() {"value":24}
  v81:u64 = int.mul.wrap(v70,v80)
  v82:u64 = int.add.wrap(v79,v81)
  v83:u64 = const() {"value":8}
  v84:u64 = int.add.wrap(v82,v83)
  v85:u64 = call(v67,v84) {"function":"f37"}
  v86:u64 = const() {"value":0}
  v87:bool = compare.eq(v85,v86)
  branch v87 b9(v67) b10(v67,v70)
block b9(v88:mutbuf)
  v100:u64 = const() {"value":62}
  v101:u64 = call(v88,v100) {"function":"f35"}
  ret(v101)
block b10(v94:mutbuf,v97:u64)
  v102:u64 = call(v94,v97) {"function":"f52"}
  v103:u64 = const() {"value":2711552}
  v104:u64 = const() {"value":24}
  v105:u64 = int.mul.wrap(v97,v104)
  v106:u64 = int.add.wrap(v103,v105)
  v107:u64 = const() {"value":16}
  v108:u64 = int.add.wrap(v106,v107)
  v109:u64 = const() {"value":0}
  v110:u64 = call(v94,v108,v109) {"function":"f36"}
  v111:u64 = const() {"value":280}
  v112:u64 = call(v94,v111) {"function":"f37"}
  v113:u64 = const() {"value":1}
  v114:u64 = int.sub.wrap(v112,v113)
  v115:u64 = call(v94,v111,v114) {"function":"f36"}
  jump b11(v94)
block b11(v116:mutbuf)
  v122:u64 = const() {"value":0}
  ret(v122)
block b12(v125:mutbuf,v128:u64,v130:u64)
  v137:u64 = const() {"value":6}
  v138:bool = compare.ne(v130,v137)
  branch v138 b14(v125) b18(v125,v128,v130)
block b13(v131:mutbuf,v132:u64,v134:u64,v135:u64,v136:u64)
  v153:u64 = const() {"value":375}
  v154:bool = compare.ne(v132,v153)
  v155:u64 = const() {"value":7}
  v156:bool = compare.ne(v135,v155)
  v157:u64 = const() {"value":8}
  v158:bool = compare.ne(v135,v157)
  v159:bool = bool.and(v156,v158)
  v160:bool = bool.or(v154,v159)
  v161:bool = compare.ne(v136,v155)
  v162:bool = bool.or(v160,v161)
  branch v162 b16(v131) b18(v131,v134,v136)
block b14(v139:mutbuf)
  v151:u64 = const() {"value":62}
  v152:u64 = call(v139,v151) {"function":"f35"}
  ret(v152)
block b16(v163:mutbuf)
  v175:u64 = const() {"value":62}
  v176:u64 = call(v163,v175) {"function":"f35"}
  ret(v176)
block b18(v177:mutbuf,v180:u64,v182:u64)
  v183:u64 = call(v177,v180,v182) {"function":"f56"}
  ret(v183)
end
fn f55(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":2812928}
  v4:u64 = int.add.wrap(v3,v1)
  v5:u64 = int.add.wrap(v3,v2)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u8 = buffer.load(v0,v6)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:usize = int.cast(v4) {"mode":"wrap"}
  v10:u8 = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store(v0,v9,v10)
  v11:u64 = const() {"value":2711552}
  v12:u64 = const() {"value":24}
  v13:u64 = int.mul.wrap(v1,v12)
  v14:u64 = int.add.wrap(v11,v13)
  v15:u64 = int.mul.wrap(v2,v12)
  v16:u64 = int.add.wrap(v11,v15)
  v17:u64 = call(v0,v16) {"function":"f37"}
  v18:u64 = call(v0,v14,v17) {"function":"f36"}
  v19:u64 = const() {"value":8}
  v20:u64 = int.add.wrap(v14,v19)
  v21:u64 = const() {"value":1}
  v22:u64 = int.add.wrap(v2,v21)
  v23:u64 = call(v0,v20,v22) {"function":"f36"}
  v24:u64 = const() {"value":280}
  v25:u64 = call(v0,v24) {"function":"f37"}
  v26:u64 = int.add.wrap(v25,v21)
  v27:u64 = call(v0,v24,v26) {"function":"f36"}
  v28:u64 = const() {"value":0}
  ret(v28)
end
fn f56(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v4:usize = const() {"value":264}
  v5:u8 = buffer.load(v0,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b2(v0,v1,v2,v8) b1(v0,v1,v2)
block b1(v9:mutbuf,v10:u64,v11:u64)
  v17:u64 = const() {"value":280}
  v18:u64 = call(v9,v17) {"function":"f37"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v18,v19)
  jump b2(v9,v10,v11,v20)
block b2(v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v13) b4(v13,v14,v15)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":480}
  v29:u64 = call(v24,v28) {"function":"f37"}
  v30:u64 = const() {"value":0}
  v31:u64 = const() {"value":2711552}
  v32:u64 = const() {"value":24}
  v33:u64 = int.mul.wrap(v25,v32)
  v34:u64 = int.add.wrap(v31,v33)
  v35:u64 = call(v24,v34) {"function":"f37"}
  jump b5(v24,v25,v26,v29,v30,v35)
block b5(v36:mutbuf,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64)
  v42:bool = compare.lt(v40,v39)
  branch v42 b6(v36,v37,v38,v39,v40,v41) b7(v36)
block b6(v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64)
  v55:u64 = call(v43,v47) {"function":"f51"}
  v56:u64 = const() {"value":1}
  v57:bool = compare.eq(v55,v56)
  branch v57 b8(v43,v44,v45,v46,v47,v48) b9(v43,v44,v45,v46,v47,v48,v57)
block b7(v49:mutbuf)
  v158:u64 = const() {"value":0}
  ret(v158)
block b8(v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64)
  v72:u64 = const() {"value":2711552}
  v73:u64 = const() {"value":24}
  v74:u64 = int.mul.wrap(v62,v73)
  v75:u64 = int.add.wrap(v72,v74)
  v76:u64 = call(v58,v75) {"function":"f37"}
  v77:bool = compare.eq(v76,v63)
  jump b9(v58,v59,v60,v61,v62,v63,v77)
block b9(v65:mutbuf,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:bool)
  branch v71 b10(v65,v66,v67,v68,v69,v70) b19(v65,v66,v67,v68,v69,v70)
block b10(v78:mutbuf,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v90:u64 = call(v78,v82,v79) {"function":"f53"}
  v91:u64 = const() {"value":0}
  v92:bool = compare.eq(v90,v91)
  branch v92 b12(v78,v79,v80,v81,v82,v83) b19(v78,v79,v80,v81,v82,v83)
block b12(v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v105:u64 = const() {"value":7}
  v106:bool = compare.eq(v95,v105)
  branch v106 b15(v93,v94,v95,v96,v97,v98,v106) b14(v93,v94,v95,v96,v97,v98)
block b14(v107:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64)
  v121:u64 = const() {"value":2031616}
  v122:u64 = const() {"value":16}
  v123:u64 = int.mul.wrap(v111,v122)
  v124:u64 = int.add.wrap(v121,v123)
  v125:usize = int.cast(v124) {"mode":"wrap"}
  v126:u8 = buffer.load(v107,v125)
  v127:u64 = int.cast(v126) {"mode":"wrap"}
  v128:u64 = const() {"value":7}
  v129:bool = compare.eq(v127,v128)
  jump b15(v107,v108,v109,v110,v111,v112,v129)
block b15(v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:bool)
  branch v120 b16(v114) b19(v114,v115,v116,v117,v118,v119)
block b16(v130:mutbuf)
  v142:u64 = const() {"value":62}
  v143:u64 = call(v130,v142) {"function":"f35"}
  ret(v143)
block b19(v150:mutbuf,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64)
  v156:u64 = const() {"value":1}
  v157:u64 = int.add.wrap(v154,v156)
  jump b5(v150,v151,v152,v153,v157,v155)
end
fn f57(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v2:usize = const() {"value":264}
  v3:u8 = buffer.load(v0,v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0) b2(v0,v6)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":280}
  v12:u64 = call(v7,v11) {"function":"f37"}
  v13:u64 = const() {"value":0}
  v14:bool = compare.ne(v12,v13)
  branch v14 b2(v7,v14) b3(v7)
block b2(v9:mutbuf,v10:bool)
  branch v10 b5(v9) b6(v9)
block b3(v15:mutbuf)
  v21:u64 = const() {"value":352}
  v22:u64 = call(v15,v21) {"function":"f37"}
  v23:u64 = const() {"value":0}
  v24:bool = compare.ne(v22,v23)
  jump b2(v15,v24)
block b5(v25:mutbuf)
  v27:u64 = const() {"value":62}
  v28:u64 = call(v25,v27) {"function":"f35"}
  ret(v28)
block b6(v26:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
end
fn f58(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v3:usize = const() {"value":264}
  v4:u8 = buffer.load(v0,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":0}
  jump b3(v10,v11,v13)
block b3(v14:mutbuf,v15:u64,v16:u64)
  v20:bool = compare.lt(v16,v15)
  branch v20 b4(v14,v15,v16) b5(v14)
block b4(v21:mutbuf,v22:u64,v23:u64)
  v33:u64 = const() {"value":569344}
  v34:u64 = const() {"value":8}
  v35:u64 = int.mul.wrap(v23,v34)
  v36:u64 = int.add.wrap(v33,v35)
  v37:u64 = call(v21,v36) {"function":"f37"}
  v38:u64 = call(v21,v37) {"function":"f9"}
  v39:u64 = call(v38) {"function":"f66"}
  v40:u64 = const() {"value":1}
  v41:bool = compare.eq(v39,v40)
  branch v41 b6(v21,v22,v23,v37) b23(v21,v22,v23)
block b5(v27:mutbuf)
  v192:u64 = const() {"value":0}
  ret(v192)
block b6(v42:mutbuf,v43:u64,v44:u64,v46:u64)
  v54:u64 = call(v42,v46) {"function":"f9"}
  v55:u64 = call(v54) {"function":"f67"}
  v56:u64 = const() {"value":1}
  v57:bool = compare.eq(v55,v56)
  branch v57 b8(v42,v43,v44,v46) b9(v42,v43,v44,v46)
block b8(v58:mutbuf,v59:u64,v60:u64,v62:u64)
  v70:u64 = call(v58,v62) {"function":"f62"}
  jump b10(v58,v59,v60,v62)
block b9(v64:mutbuf,v65:u64,v66:u64,v68:u64)
  v71:u64 = call(v64,v68) {"function":"f52"}
  jump b10(v64,v65,v66,v68)
block b10(v72:mutbuf,v73:u64,v74:u64,v76:u64)
  v78:u64 = const() {"value":0}
  jump b11(v72,v73,v74,v78,v76)
block b11(v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64)
  v85:bool = compare.lt(v82,v81)
  branch v85 b12(v79,v80,v81,v82,v83) b23(v79,v80,v81)
block b12(v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64)
  v98:u64 = const() {"value":569344}
  v99:u64 = const() {"value":8}
  v100:u64 = int.mul.wrap(v89,v99)
  v101:u64 = int.add.wrap(v98,v100)
  v102:u64 = call(v86,v101) {"function":"f37"}
  v103:u64 = call(v86,v102) {"function":"f9"}
  v104:u64 = call(v103) {"function":"f66"}
  v105:u64 = const() {"value":1}
  v106:bool = compare.eq(v104,v105)
  branch v106 b14(v86,v87,v88,v89,v90,v102) b15(v86,v87,v88,v89,v90,v102,v106)
block b14(v107:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64)
  v121:u64 = const() {"value":2711552}
  v122:u64 = const() {"value":24}
  v123:u64 = int.mul.wrap(v111,v122)
  v124:u64 = int.add.wrap(v121,v123)
  v125:u64 = call(v107,v124) {"function":"f37"}
  v126:u64 = int.mul.wrap(v112,v122)
  v127:u64 = int.add.wrap(v121,v126)
  v128:u64 = call(v107,v127) {"function":"f37"}
  sameroot:bool = compare.eq(v125,v128)
  sameview:bool = compare.eq(v111,v112)
  kind:u64 = call(v107,v111) {"function":"f9"}
  writable:u64 = const() {"value":7}
  mutable:bool = compare.eq(kind,writable)
  defer:bool = bool.and(sameview,mutable)
  eager:bool = bool.not(defer)
  v129:bool = bool.and(sameroot,eager)
  jump b15(v107,v108,v109,v110,v111,v112,v129)
block b15(v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:bool)
  branch v120 b16(v114,v115,v116,v117,v118,v119) b22(v114,v115,v116,v117,v118)
block b16(v130:mutbuf,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64)
  v142:u64 = call(v130,v134) {"function":"f9"}
  v143:u64 = const() {"value":7}
  v144:bool = compare.ge(v142,v143)
  branch v144 b19(v130,v131,v132,v133,v134,v144) b18(v130,v131,v132,v133,v134,v135)
block b18(v145:mutbuf,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64)
  v159:u64 = call(v145,v150) {"function":"f9"}
  v160:u64 = const() {"value":7}
  v161:bool = compare.ge(v159,v160)
  jump b19(v145,v146,v147,v148,v149,v161)
block b19(v152:mutbuf,v153:u64,v154:u64,v155:u64,v156:u64,v158:bool)
  branch v158 b20(v152) b22(v152,v153,v154,v155,v156)
block b20(v162:mutbuf)
  v174:u64 = const() {"value":62}
  v175:u64 = call(v162,v174) {"function":"f35"}
  ret(v175)
block b22(v176:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64)
  v182:u64 = const() {"value":1}
  v183:u64 = int.add.wrap(v179,v182)
  jump b11(v176,v177,v178,v183,v180)
block b23(v184:mutbuf,v185:u64,v186:u64)
  v190:u64 = const() {"value":1}
  v191:u64 = int.add.wrap(v186,v190)
  jump b3(v184,v185,v191)
end
fn f59(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v5:usize = const() {"value":432}
  v6:u8 = buffer.load(v0,v5)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:u64 = const() {"value":1}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0) b2(v0,v1,v2,v3)
block b1(v10:mutbuf)
  v18:u64 = const() {"value":264}
  v19:u64 = const() {"value":0}
  v20:u64 = call(v10,v18,v19) {"function":"f36"}
  ret(v19)
block b2(v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v21:u64 = const() {"value":280}
  v22:u64 = const() {"value":0}
  v23:u64 = call(v14,v21,v22) {"function":"f36"}
  v24:u64 = const() {"value":352}
  v25:u64 = call(v14,v24,v22) {"function":"f36"}
  v26:u64 = const() {"value":4096}
  v28:usize = const() {"value":72}
  v29:u8 = buffer.load(v14,v28)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":320}
  v32:u64 = int.mul.wrap(v30,v31)
  v33:u64 = int.add.wrap(v26,v32)
  v34:u64 = const() {"value":264}
  v35:u64 = int.add.wrap(v33,v34)
  v36:u64 = call(v14,v35) {"function":"f37"}
  v37:bool = compare.eq(v17,v36)
  branch v37 b5(v14,v15,v16,v22) b17(v14,v15,v16)
block b5(v58:mutbuf,v59:u64,v60:u64,v62:u64)
  v68:u64 = const() {"value":16}
  v69:bool = compare.lt(v62,v68)
  branch v69 b6(v58,v59,v60,v62) b7(v58,v59,v60)
block b6(v70:mutbuf,v71:u64,v72:u64,v74:u64)
  v90:u64 = const() {"value":0}
  v91:bool = compare.lt(v74,v72)
  branch v91 b8(v70,v71,v72,v74,v90) b9(v70,v71,v72,v74,v90,v91)
block b7(v80:mutbuf,v81:u64,v82:u64)
  v237:u64 = const() {"value":2809856}
  v238:u64 = const() {"value":88}
  v239:u64 = call(v80,v238) {"function":"f39"}
  v240:u64 = int.add.wrap(v237,v239)
  v242:usize = int.cast(v240) {"mode":"wrap"}
  v243:u8 = const() {"value":1}
  _ = buffer.store(v80,v242,v243)
  jump b17(v80,v81,v82)
block b8(v92:mutbuf,v93:u64,v94:u64,v96:u64,v98:u64)
  v114:u64 = const() {"value":40}
  v115:u64 = int.add.wrap(v93,v114)
  v116:u64 = const() {"value":16}
  v117:u64 = int.mul.wrap(v96,v116)
  v118:u64 = int.add.wrap(v115,v117)
  v119:u64 = call(v92,v118) {"function":"f37"}
  v120:u64 = call(v119) {"function":"f66"}
  v121:u64 = const() {"value":1}
  v122:bool = compare.eq(v120,v121)
  jump b9(v92,v93,v94,v96,v98,v122)
block b9(v103:mutbuf,v104:u64,v105:u64,v107:u64,v109:u64,v113:bool)
  branch v113 b10(v103,v104,v105,v107) b12(v103,v104,v105,v107,v109)
block b10(v123:mutbuf,v124:u64,v125:u64,v127:u64)
  v143:u64 = const() {"value":4}
  v144:u64 = int.shl.checked(v127,v143)
  v145:u64 = bit.or(v127,v144)
  jump b12(v123,v124,v125,v127,v145)
block b12(v146:mutbuf,v147:u64,v148:u64,v150:u64,v152:u64)
  v156:u64 = const() {"value":304}
  v157:u64 = int.add.wrap(v147,v156)
  v158:u64 = int.add.wrap(v157,v150)
  v159:usize = int.cast(v158) {"mode":"wrap"}
  v160:u8 = int.cast(v152) {"mode":"wrap"}
  _ = buffer.store(v146,v159,v160)
  v161:u64 = const() {"value":0}
  v162:bool = compare.lt(v150,v148)
  branch v162 b13(v146,v147,v148,v150,v161) b14(v146,v147,v148,v150,v161,v162)
block b13(v163:mutbuf,v164:u64,v165:u64,v167:u64,v172:u64)
  v185:u64 = const() {"value":40}
  v186:u64 = int.add.wrap(v164,v185)
  v187:u64 = const() {"value":16}
  v188:u64 = int.mul.wrap(v167,v187)
  v189:u64 = int.add.wrap(v186,v188)
  v190:u64 = call(v163,v189) {"function":"f37"}
  v191:u64 = const() {"value":6}
  v192:bool = compare.eq(v190,v191)
  branch v192 b14(v163,v164,v165,v167,v172,v192) b15(v163,v164,v165,v167,v172)
block b14(v174:mutbuf,v175:u64,v176:u64,v178:u64,v183:u64,v184:bool)
  v225:u64 = const() {"value":1}
  v226:u64 = int.add.wrap(v178,v225)
  v227:u64 = select(v184,v226,v183)
  v228:u64 = const() {"value":2817024}
  v229:u64 = const() {"value":88}
  v230:u64 = call(v174,v229) {"function":"f39"}
  v231:u64 = const() {"value":16}
  v232:u64 = int.mul.wrap(v230,v231)
  v233:u64 = int.add.wrap(v228,v232)
  v234:u64 = int.add.wrap(v233,v178)
  v235:usize = int.cast(v234) {"mode":"wrap"}
  v236:u8 = int.cast(v227) {"mode":"wrap"}
  _ = buffer.store(v174,v235,v236)
  jump b5(v174,v175,v176,v226)
block b15(v193:mutbuf,v194:u64,v195:u64,v197:u64,v202:u64)
  v217:u64 = const() {"value":40}
  v218:u64 = int.add.wrap(v194,v217)
  v219:u64 = const() {"value":16}
  v220:u64 = int.mul.wrap(v197,v219)
  v221:u64 = int.add.wrap(v218,v220)
  v222:u64 = call(v193,v221) {"function":"f37"}
  v223:u64 = const() {"value":7}
  v224:bool = compare.eq(v222,v223)
  jump b14(v193,v194,v195,v197,v202,v224)
block b17(v244:mutbuf,v245:u64,v246:u64)
  v254:u64 = const() {"value":264}
  v255:u64 = const() {"value":2809856}
  v256:u64 = const() {"value":88}
  v257:u64 = call(v244,v256) {"function":"f39"}
  v258:u64 = int.add.wrap(v255,v257)
  v259:usize = int.cast(v258) {"mode":"wrap"}
  v260:u8 = buffer.load(v244,v259)
  v261:u64 = int.cast(v260) {"mode":"wrap"}
  v262:u64 = call(v244,v254,v261) {"function":"f36"}
  v263:usize = const() {"value":264}
  v264:u8 = buffer.load(v244,v263)
  v265:u64 = int.cast(v264) {"mode":"wrap"}
  v266:u64 = const() {"value":0}
  v267:bool = compare.eq(v265,v266)
  branch v267 b18(v244) b19(v244,v245,v246)
block b18(v268:mutbuf)
  v289:usize = const() {"value":48}
  v290:u8 = buffer.load(v268,v289)
  v291:u64 = int.cast(v290) {"mode":"wrap"}
  v292:u64 = const() {"value":0}
  v293:bool = compare.ne(v291,v292)
  branch v293 b20(v268) b21(v268)
block b19(v278:mutbuf,v279:u64,v280:u64)
  v317:u64 = const() {"value":272}
  v318:u64 = call(v278,v317) {"function":"f37"}
  v319:u64 = const() {"value":1}
  v320:u64 = int.add.wrap(v318,v319)
  v321:u64 = call(v278,v317,v320) {"function":"f36"}
  v322:u64 = const() {"value":24}
  v323:u64 = int.add.wrap(v279,v322)
  v324:u64 = call(v278,v323,v319) {"function":"f36"}
  v325:u64 = const() {"value":0}
  jump b22(v278,v279,v280,v325)
block b20(v294:mutbuf)
  v314:u64 = const() {"value":62}
  v315:u64 = call(v294,v314) {"function":"f35"}
  ret(v315)
block b21(v304:mutbuf)
  v316:u64 = const() {"value":0}
  ret(v316)
block b22(v326:mutbuf,v327:u64,v328:u64,v330:u64)
  v336:bool = compare.lt(v330,v328)
  branch v336 b23(v326,v327,v328,v330) b24(v326)
block b23(v337:mutbuf,v338:u64,v339:u64,v341:u64)
  v357:u64 = const() {"value":32}
  v358:u64 = int.add.wrap(v338,v357)
  v359:u64 = const() {"value":16}
  v360:u64 = int.mul.wrap(v341,v359)
  v361:u64 = int.add.wrap(v358,v360)
  v362:u64 = call(v337,v361) {"function":"f37"}
  v363:u64 = const() {"value":2812928}
  v364:u64 = int.add.wrap(v363,v362)
  v365:u64 = const() {"value":2817024}
  v366:u64 = const() {"value":88}
  v367:u64 = call(v337,v366) {"function":"f39"}
  v368:u64 = int.mul.wrap(v367,v359)
  v369:u64 = int.add.wrap(v365,v368)
  v370:u64 = int.add.wrap(v369,v341)
  v371:usize = int.cast(v370) {"mode":"wrap"}
  v372:u8 = buffer.load(v337,v371)
  v373:u64 = int.cast(v372) {"mode":"wrap"}
  v374:usize = int.cast(v364) {"mode":"wrap"}
  v375:u8 = int.cast(v373) {"mode":"wrap"}
  _ = buffer.store(v337,v374,v375)
  v376:u64 = const() {"value":40}
  v377:u64 = int.add.wrap(v338,v376)
  v378:u64 = int.add.wrap(v377,v360)
  v379:u64 = call(v337,v378) {"function":"f37"}
  v380:u64 = call(v379) {"function":"f66"}
  v381:u64 = const() {"value":1}
  v382:bool = compare.eq(v380,v381)
  branch v382 b25(v337,v338,v339,v341,v362) b43(v337,v338,v339,v341)
block b24(v347:mutbuf)
  v675:u64 = const() {"value":0}
  ret(v675)
block b25(v383:mutbuf,v384:u64,v385:u64,v387:u64,v388:u64)
  v403:u64 = const() {"value":304}
  v404:u64 = int.add.wrap(v384,v403)
  v405:u64 = int.add.wrap(v404,v387)
  v406:usize = int.cast(v405) {"mode":"wrap"}
  v407:u8 = buffer.load(v383,v406)
  v408:u64 = int.cast(v407) {"mode":"wrap"}
  v409:u64 = const() {"value":15}
  v410:u64 = bit.and(v408,v409)
  v411:u64 = const() {"value":4}
  v412:u64 = int.shr.checked(v408,v411)
  v413:bool = compare.ge(v410,v385)
  v414:bool = compare.ge(v412,v385)
  v415:bool = bool.or(v413,v414)
  branch v415 b27(v383) b28(v383,v384,v385,v387,v388,v410,v412)
block b27(v416:mutbuf)
  v436:u64 = const() {"value":62}
  v437:u64 = call(v416,v436) {"function":"f35"}
  ret(v437)
block b28(v426:mutbuf,v427:u64,v428:u64,v430:u64,v431:u64,v433:u64,v434:u64)
  v438:u64 = const() {"value":40}
  v439:u64 = int.add.wrap(v427,v438)
  v440:u64 = const() {"value":16}
  v441:u64 = int.mul.wrap(v433,v440)
  v442:u64 = int.add.wrap(v439,v441)
  v443:u64 = call(v426,v442) {"function":"f37"}
  v444:u64 = call(v443) {"function":"f66"}
  v445:u64 = const() {"value":0}
  v446:bool = compare.eq(v444,v445)
  branch v446 b30(v426,v427,v428,v430,v431,v433,v434,v446) b29(v426,v427,v428,v430,v431,v433,v434)
block b29(v447:mutbuf,v448:u64,v449:u64,v451:u64,v452:u64,v454:u64,v455:u64)
  v469:u64 = const() {"value":40}
  v470:u64 = int.add.wrap(v448,v469)
  v471:u64 = const() {"value":16}
  v472:u64 = int.mul.wrap(v455,v471)
  v473:u64 = int.add.wrap(v470,v472)
  v474:u64 = call(v447,v473) {"function":"f37"}
  v475:u64 = call(v474) {"function":"f66"}
  v476:u64 = const() {"value":0}
  v477:bool = compare.eq(v475,v476)
  jump b30(v447,v448,v449,v451,v452,v454,v455,v477)
block b30(v458:mutbuf,v459:u64,v460:u64,v462:u64,v463:u64,v465:u64,v466:u64,v468:bool)
  branch v468 b31(v458) b32(v458,v459,v460,v462,v463,v465,v466)
block b31(v478:mutbuf)
  v498:u64 = const() {"value":62}
  v499:u64 = call(v478,v498) {"function":"f35"}
  ret(v499)
block b32(v488:mutbuf,v489:u64,v490:u64,v492:u64,v493:u64,v495:u64,v496:u64)
  v500:u64 = const() {"value":40}
  v501:u64 = int.add.wrap(v489,v500)
  v502:u64 = const() {"value":16}
  v503:u64 = int.mul.wrap(v492,v502)
  v504:u64 = int.add.wrap(v501,v503)
  v505:u64 = call(v488,v504) {"function":"f37"}
  v506:u64 = call(v505) {"function":"f67"}
  v507:u64 = const() {"value":1}
  v508:bool = compare.eq(v506,v507)
  branch v508 b33(v488,v489,v490,v492,v493,v495,v496) b37(v488,v489,v490,v492,v493,v495,v496)
block b33(v509:mutbuf,v510:u64,v511:u64,v513:u64,v514:u64,v516:u64,v517:u64)
  v529:bool = compare.ne(v516,v513)
  v530:bool = compare.ne(v517,v513)
  v531:bool = bool.or(v529,v530)
  branch v531 b35(v509) b36(v509,v510,v511,v513,v514,v516,v517)
block b35(v532:mutbuf)
  v552:u64 = const() {"value":62}
  v553:u64 = call(v532,v552) {"function":"f35"}
  ret(v553)
block b36(v542:mutbuf,v543:u64,v544:u64,v546:u64,v547:u64,v549:u64,v550:u64)
  v554:u64 = const() {"value":352}
  v555:u64 = call(v542,v554) {"function":"f37"}
  v556:u64 = const() {"value":1}
  v557:u64 = int.add.wrap(v555,v556)
  v558:u64 = call(v542,v554,v557) {"function":"f36"}
  jump b37(v542,v543,v544,v546,v547,v549,v550)
block b37(v559:mutbuf,v560:u64,v561:u64,v563:u64,v564:u64,v566:u64,v567:u64)
  v569:u64 = const() {"value":2711552}
  v570:u64 = const() {"value":24}
  v571:u64 = int.mul.wrap(v564,v570)
  v572:u64 = int.add.wrap(v569,v571)
  v573:u64 = const() {"value":32}
  v574:u64 = int.add.wrap(v560,v573)
  v575:u64 = const() {"value":16}
  v576:u64 = int.mul.wrap(v566,v575)
  v577:u64 = int.add.wrap(v574,v576)
  v578:u64 = call(v559,v577) {"function":"f37"}
  v579:u64 = call(v559,v572,v578) {"function":"f36"}
  v580:bool = compare.eq(v566,v563)
  v581:bool = compare.eq(v567,v563)
  v582:bool = bool.and(v580,v581)
  branch v582 b38(v559,v560,v561,v563,v564) b39(v559,v560,v561,v563,v564,v567)
block b38(v583:mutbuf,v584:u64,v585:u64,v587:u64,v588:u64)
  v603:u64 = const() {"value":2711552}
  v604:u64 = const() {"value":24}
  v605:u64 = int.mul.wrap(v588,v604)
  v606:u64 = int.add.wrap(v603,v605)
  v607:u64 = const() {"value":8}
  v608:u64 = int.add.wrap(v606,v607)
  v609:u64 = const() {"value":0}
  v610:u64 = call(v583,v608,v609) {"function":"f36"}
  jump b43(v583,v584,v585,v587)
block b39(v593:mutbuf,v594:u64,v595:u64,v597:u64,v598:u64,v601:u64)
  v611:bool = compare.eq(v601,v597)
  branch v611 b40(v593) b41(v593,v594,v595,v597,v598,v601)
block b40(v612:mutbuf)
  v632:u64 = const() {"value":62}
  v633:u64 = call(v612,v632) {"function":"f35"}
  ret(v633)
block b41(v622:mutbuf,v623:u64,v624:u64,v626:u64,v627:u64,v630:u64)
  v634:u64 = const() {"value":2711552}
  v635:u64 = const() {"value":24}
  v636:u64 = int.mul.wrap(v627,v635)
  v637:u64 = int.add.wrap(v634,v636)
  v638:u64 = const() {"value":8}
  v639:u64 = int.add.wrap(v637,v638)
  v640:u64 = const() {"value":32}
  v641:u64 = int.add.wrap(v623,v640)
  v642:u64 = const() {"value":16}
  v643:u64 = int.mul.wrap(v630,v642)
  v644:u64 = int.add.wrap(v641,v643)
  v645:u64 = call(v622,v644) {"function":"f37"}
  v646:u64 = const() {"value":1}
  v647:u64 = int.add.wrap(v645,v646)
  v648:u64 = call(v622,v639,v647) {"function":"f36"}
  v649:u64 = const() {"value":280}
  v650:u64 = call(v622,v649) {"function":"f37"}
  v651:u64 = int.add.wrap(v650,v646)
  v652:u64 = call(v622,v649,v651) {"function":"f36"}
  jump b43(v622,v623,v624,v626)
block b43(v663:mutbuf,v664:u64,v665:u64,v667:u64)
  v673:u64 = const() {"value":1}
  v674:u64 = int.add.wrap(v667,v673)
  jump b22(v663,v664,v665,v674)
end
fn f60(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:u64,v6:u64,v7:u64)
  v8:bool = compare.lt(v7,v5)
  branch v8 b2(v4,v5,v6,v7) b3(v4)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:u64)
  v17:u64 = const() {"value":569344}
  v18:u64 = const() {"value":8}
  v19:u64 = int.mul.wrap(v12,v18)
  v20:u64 = int.add.wrap(v17,v19)
  v21:u64 = call(v9,v20) {"function":"f37"}
  v22:bool = compare.eq(v21,v11)
  branch v22 b4(v9,v12) b5(v9,v10,v11,v12)
block b3(v13:mutbuf)
  v33:u64 = const() {"value":62}
  v34:u64 = call(v13,v33) {"function":"f35"}
  v35:u64 = const() {"value":16}
  ret(v35)
block b4(v23:mutbuf,v26:u64)
  ret(v26)
block b5(v27:mutbuf,v28:u64,v29:u64,v30:u64)
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v30,v31)
  jump b1(v27,v28,v29,v32)
end
fn f61(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v4:usize = const() {"value":264}
  v5:u8 = buffer.load(v0,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":480}
  v17:u64 = call(v12,v16) {"function":"f37"}
  v18:u64 = const() {"value":0}
  jump b3(v12,v13,v14,v17,v18)
block b3(v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64)
  v29:bool = compare.lt(v23,v22)
  branch v29 b4(v19,v20,v21,v22,v23) b5(v19,v20,v21,v22,v23,v29)
block b4(v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64)
  v52:u64 = const() {"value":280}
  v53:u64 = call(v30,v52) {"function":"f37"}
  v54:u64 = const() {"value":0}
  v55:bool = compare.ne(v53,v54)
  branch v55 b5(v30,v31,v32,v33,v34,v55) b6(v30,v31,v32,v33,v34)
block b5(v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64,v51:bool)
  branch v51 b8(v41,v42,v43,v44,v45) b9(v41,v42,v43)
block b6(v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64)
  v80:u64 = const() {"value":352}
  v81:u64 = call(v56,v80) {"function":"f37"}
  v82:u64 = const() {"value":0}
  v83:bool = compare.ne(v81,v82)
  jump b5(v56,v57,v58,v59,v60,v83)
block b8(v84:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64)
  v104:u64 = call(v84,v88) {"function":"f51"}
  v105:u64 = const() {"value":1}
  v106:bool = compare.eq(v104,v105)
  branch v106 b10(v84,v85,v86,v87,v88) b11(v84,v85,v86,v87,v88,v106)
block b9(v94:mutbuf,v95:u64,v96:u64)
  v205:u64 = const() {"value":0}
  jump b17(v94,v95,v96,v205)
block b10(v107:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64)
  v129:u64 = const() {"value":2711552}
  v130:u64 = const() {"value":24}
  v131:u64 = int.mul.wrap(v111,v130)
  v132:u64 = int.add.wrap(v129,v131)
  v133:u64 = const() {"value":8}
  v134:u64 = int.add.wrap(v132,v133)
  v135:u64 = call(v107,v134) {"function":"f37"}
  v136:u64 = const() {"value":0}
  v137:bool = compare.ne(v135,v136)
  branch v137 b11(v107,v108,v109,v110,v111,v137) b12(v107,v108,v109,v110,v111)
block b11(v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64,v128:bool)
  branch v128 b14(v118,v119,v120,v121,v122) b16(v118,v119,v120,v121,v122)
block b12(v138:mutbuf,v139:u64,v140:u64,v141:u64,v142:u64)
  v162:u64 = const() {"value":2031616}
  v163:u64 = const() {"value":16}
  v164:u64 = int.mul.wrap(v142,v163)
  v165:u64 = int.add.wrap(v162,v164)
  v166:usize = int.cast(v165) {"mode":"wrap"}
  v167:u8 = buffer.load(v138,v166)
  v168:u64 = int.cast(v167) {"mode":"wrap"}
  v169:u64 = call(v168) {"function":"f67"}
  v170:u64 = const() {"value":1}
  v171:bool = compare.eq(v169,v170)
  jump b11(v138,v139,v140,v141,v142,v171)
block b14(v172:mutbuf,v173:u64,v174:u64,v175:u64,v176:u64)
  v192:u64 = call(v172,v174,v176) {"function":"f60"}
  jump b16(v172,v173,v174,v175,v176)
block b16(v193:mutbuf,v194:u64,v195:u64,v196:u64,v197:u64)
  v203:u64 = const() {"value":1}
  v204:u64 = int.add.wrap(v197,v203)
  jump b3(v193,v194,v195,v196,v204)
block b17(v206:mutbuf,v207:u64,v208:u64,v210:u64)
  v216:u64 = const() {"value":16}
  v217:bool = compare.lt(v210,v216)
  branch v217 b18(v206,v207,v208,v210) b19(v206,v207,v208)
block b18(v218:mutbuf,v219:u64,v220:u64,v222:u64)
  v238:u64 = const() {"value":0}
  v239:bool = compare.lt(v222,v220)
  branch v239 b20(v218,v219,v220,v222,v238) b28(v218,v219,v220,v222,v238)
block b19(v228:mutbuf,v229:u64,v230:u64)
  v362:u64 = const() {"value":0}
  jump b29(v228,v229,v230,v362)
block b20(v240:mutbuf,v241:u64,v242:u64,v244:u64,v248:u64)
  v260:u64 = const() {"value":569344}
  v261:u64 = const() {"value":8}
  v262:u64 = int.mul.wrap(v244,v261)
  v263:u64 = int.add.wrap(v260,v262)
  v264:u64 = call(v240,v263) {"function":"f37"}
  v265:u64 = call(v240,v264) {"function":"f9"}
  v266:u64 = call(v265) {"function":"f66"}
  v267:u64 = const() {"value":1}
  v268:bool = compare.eq(v266,v267)
  branch v268 b22(v240,v241,v242,v244,v264) b28(v240,v241,v242,v244,v248)
block b22(v269:mutbuf,v270:u64,v271:u64,v273:u64,v274:u64)
  v289:u64 = const() {"value":2711552}
  v290:u64 = const() {"value":24}
  v291:u64 = int.mul.wrap(v274,v290)
  v292:u64 = int.add.wrap(v289,v291)
  v293:u64 = call(v269,v292) {"function":"f37"}
  v294:u64 = call(v269,v271,v293) {"function":"f60"}
  v295:u64 = const() {"value":8}
  v296:u64 = int.add.wrap(v292,v295)
  v297:u64 = call(v269,v296) {"function":"f37"}
  v298:u64 = const() {"value":0}
  v299:bool = compare.eq(v297,v298)
  branch v299 b26(v269,v270,v271,v273,v294,v273) b25(v269,v270,v271,v273,v294,v297)
block b25(v310:mutbuf,v311:u64,v312:u64,v314:u64,v316:u64,v317:u64)
  v320:u64 = const() {"value":1}
  v321:u64 = int.sub.wrap(v317,v320)
  v322:u64 = call(v310,v312,v321) {"function":"f60"}
  jump b26(v310,v311,v312,v314,v316,v322)
block b26(v323:mutbuf,v324:u64,v325:u64,v327:u64,v329:u64,v330:u64)
  v333:u64 = const() {"value":4}
  v334:u64 = int.shl.checked(v330,v333)
  v335:u64 = bit.or(v329,v334)
  jump b28(v323,v324,v325,v327,v335)
block b28(v346:mutbuf,v347:u64,v348:u64,v350:u64,v354:u64)
  v356:u64 = const() {"value":926464}
  v357:u64 = int.add.wrap(v356,v350)
  v358:usize = int.cast(v357) {"mode":"wrap"}
  v359:u8 = int.cast(v354) {"mode":"wrap"}
  _ = buffer.store(v346,v358,v359)
  v360:u64 = const() {"value":1}
  v361:u64 = int.add.wrap(v350,v360)
  jump b17(v346,v347,v348,v361)
block b29(v363:mutbuf,v364:u64,v365:u64,v367:u64)
  v373:u64 = const() {"value":16}
  v374:bool = compare.lt(v367,v373)
  branch v374 b30(v363,v364,v365,v367) b31(v363,v364)
block b30(v375:mutbuf,v376:u64,v377:u64,v379:u64)
  v395:u64 = const() {"value":926464}
  v396:u64 = int.add.wrap(v395,v379)
  v397:usize = int.cast(v396) {"mode":"wrap"}
  v398:u8 = buffer.load(v375,v397)
  v399:u64 = int.cast(v398) {"mode":"wrap"}
  v400:u64 = const() {"value":0}
  v401:bool = compare.lt(v379,v377)
  branch v401 b32(v375,v376,v377,v379,v399) b34(v375,v376,v377,v379,v399,v400)
block b31(v385:mutbuf,v386:u64)
  v561:u64 = const() {"value":2809856}
  v562:u64 = int.add.wrap(v561,v386)
  v563:usize = int.cast(v562) {"mode":"wrap"}
  v564:u8 = buffer.load(v385,v563)
  v565:u64 = int.cast(v564) {"mode":"wrap"}
  v566:u64 = const() {"value":0}
  v567:bool = compare.eq(v565,v566)
  branch v567 b42(v385,v386) b46(v385,v386)
block b32(v402:mutbuf,v403:u64,v404:u64,v406:u64,v410:u64)
  v422:u64 = const() {"value":2812928}
  v423:u64 = const() {"value":569344}
  v424:u64 = const() {"value":8}
  v425:u64 = int.mul.wrap(v406,v424)
  v426:u64 = int.add.wrap(v423,v425)
  v427:u64 = call(v402,v426) {"function":"f37"}
  v428:u64 = int.add.wrap(v422,v427)
  v429:usize = int.cast(v428) {"mode":"wrap"}
  v430:u8 = buffer.load(v402,v429)
  v431:u64 = int.cast(v430) {"mode":"wrap"}
  jump b34(v402,v403,v404,v406,v410,v431)
block b34(v432:mutbuf,v433:u64,v434:u64,v436:u64,v440:u64,v441:u64)
  v442:u64 = const() {"value":2809856}
  v443:u64 = int.add.wrap(v442,v433)
  v444:usize = int.cast(v443) {"mode":"wrap"}
  v445:u8 = buffer.load(v432,v444)
  v446:u64 = int.cast(v445) {"mode":"wrap"}
  v447:u64 = const() {"value":1}
  v448:bool = compare.eq(v446,v447)
  branch v448 b35(v432,v433,v434,v436,v440,v441) b36(v432,v433,v434,v436,v440,v441)
block b35(v449:mutbuf,v450:u64,v451:u64,v453:u64,v457:u64,v458:u64)
  v469:u64 = const() {"value":2817024}
  v470:u64 = const() {"value":16}
  v471:u64 = int.mul.wrap(v450,v470)
  v472:u64 = int.add.wrap(v469,v471)
  v473:u64 = int.add.wrap(v472,v453)
  v474:usize = int.cast(v473) {"mode":"wrap"}
  v475:u8 = buffer.load(v449,v474)
  v476:u64 = int.cast(v475) {"mode":"wrap"}
  v477:bool = compare.ne(v458,v476)
  branch v477 b37(v449) b38(v449,v450,v451,v453,v457)
block b36(v459:mutbuf,v460:u64,v461:u64,v463:u64,v467:u64,v468:u64)
  v533:u64 = const() {"value":1048576}
  v534:u64 = const() {"value":320}
  v535:u64 = int.mul.wrap(v460,v534)
  v536:u64 = int.add.wrap(v533,v535)
  v537:u64 = const() {"value":304}
  v538:u64 = int.add.wrap(v536,v537)
  v539:u64 = int.add.wrap(v538,v463)
  v540:usize = int.cast(v539) {"mode":"wrap"}
  v541:u8 = int.cast(v467) {"mode":"wrap"}
  _ = buffer.store(v459,v540,v541)
  v542:u64 = const() {"value":2817024}
  v543:u64 = const() {"value":16}
  v544:u64 = int.mul.wrap(v460,v543)
  v545:u64 = int.add.wrap(v542,v544)
  v546:u64 = int.add.wrap(v545,v463)
  v547:usize = int.cast(v546) {"mode":"wrap"}
  v548:u8 = int.cast(v468) {"mode":"wrap"}
  _ = buffer.store(v459,v547,v548)
  jump b41(v459,v460,v461,v463)
block b37(v478:mutbuf)
  v498:u64 = const() {"value":62}
  v499:u64 = call(v478,v498) {"function":"f35"}
  ret(v499)
block b38(v488:mutbuf,v489:u64,v490:u64,v492:u64,v496:u64)
  v500:u64 = const() {"value":1048576}
  v501:u64 = const() {"value":320}
  v502:u64 = int.mul.wrap(v489,v501)
  v503:u64 = int.add.wrap(v500,v502)
  v504:u64 = const() {"value":304}
  v505:u64 = int.add.wrap(v503,v504)
  v506:u64 = int.add.wrap(v505,v492)
  v507:usize = int.cast(v506) {"mode":"wrap"}
  v508:u8 = buffer.load(v488,v507)
  v509:u64 = int.cast(v508) {"mode":"wrap"}
  v510:bool = compare.ne(v496,v509)
  branch v510 b39(v488) b41(v488,v489,v490,v492)
block b39(v511:mutbuf)
  v531:u64 = const() {"value":62}
  v532:u64 = call(v511,v531) {"function":"f35"}
  ret(v532)
block b41(v549:mutbuf,v550:u64,v551:u64,v553:u64)
  v559:u64 = const() {"value":1}
  v560:u64 = int.add.wrap(v553,v559)
  jump b29(v549,v550,v551,v560)
block b42(v568:mutbuf,v569:u64)
  v588:u64 = const() {"value":384}
  v589:u64 = call(v568,v588) {"function":"f37"}
  v590:u64 = const() {"value":256}
  v591:bool = compare.ge(v589,v590)
  branch v591 b44(v568) b45(v568,v569)
block b44(v592:mutbuf)
  v612:u64 = const() {"value":62}
  v613:u64 = call(v592,v612) {"function":"f35"}
  ret(v613)
block b45(v602:mutbuf,v603:u64)
  v614:u64 = const() {"value":926480}
  v615:u64 = const() {"value":384}
  v616:u64 = call(v602,v615) {"function":"f37"}
  v617:u64 = const() {"value":8}
  v618:u64 = int.mul.wrap(v616,v617)
  v619:u64 = int.add.wrap(v614,v618)
  v620:u64 = call(v602,v619,v603) {"function":"f36"}
  v621:u64 = call(v602,v615) {"function":"f37"}
  v622:u64 = const() {"value":1}
  v623:u64 = int.add.wrap(v621,v622)
  v624:u64 = call(v602,v615,v623) {"function":"f36"}
  jump b46(v602,v603)
block b46(v625:mutbuf,v626:u64)
  v635:u64 = const() {"value":2809856}
  v636:u64 = int.add.wrap(v635,v626)
  v638:usize = int.cast(v636) {"mode":"wrap"}
  v639:u8 = const() {"value":1}
  _ = buffer.store(v625,v638,v639)
  v640:u64 = const() {"value":0}
  ret(v640)
end
fn f62(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f9"}
  v3:u64 = call(v2) {"function":"f67"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0) b2(v0,v1)
block b1(v6:mutbuf)
  v10:u64 = const() {"value":62}
  v11:u64 = call(v6,v10) {"function":"f35"}
  ret(v11)
block b2(v8:mutbuf,v9:u64)
  v13:usize = const() {"value":264}
  v14:u8 = buffer.load(v8,v13)
  v15:u64 = int.cast(v14) {"mode":"wrap"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  branch v17 b3(v8) b4(v8,v9)
block b3(v18:mutbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b4(v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":480}
  v24:u64 = call(v20,v23) {"function":"f37"}
  v25:u64 = const() {"value":0}
  jump b5(v20,v21,v24,v25)
block b5(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v30:bool = compare.lt(v29,v28)
  branch v30 b6(v26,v27,v28,v29) b7(v26)
block b6(v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v39:bool = compare.ne(v34,v32)
  branch v39 b8(v31,v32,v33,v34) b9(v31,v32,v33,v34,v39)
block b7(v35:mutbuf)
  v81:u64 = const() {"value":0}
  ret(v81)
block b8(v40:mutbuf,v41:u64,v42:u64,v43:u64)
  v50:u64 = call(v40,v43) {"function":"f51"}
  v51:u64 = const() {"value":1}
  v52:bool = compare.eq(v50,v51)
  jump b9(v40,v41,v42,v43,v52)
block b9(v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:bool)
  branch v49 b10(v45,v46,v47,v48) b11(v45,v46,v47,v48,v49)
block b10(v53:mutbuf,v54:u64,v55:u64,v56:u64)
  v63:u64 = const() {"value":2711552}
  v64:u64 = const() {"value":24}
  v65:u64 = int.mul.wrap(v56,v64)
  v66:u64 = int.add.wrap(v63,v65)
  v67:u64 = call(v53,v66) {"function":"f37"}
  v68:bool = compare.eq(v67,v54)
  jump b11(v53,v54,v55,v56,v68)
block b11(v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:bool)
  branch v62 b12(v58) b13(v58,v59,v60,v61)
block b12(v69:mutbuf)
  v77:u64 = const() {"value":62}
  v78:u64 = call(v69,v77) {"function":"f35"}
  ret(v78)
block b13(v73:mutbuf,v74:u64,v75:u64,v76:u64)
  v79:u64 = const() {"value":1}
  v80:u64 = int.add.wrap(v76,v79)
  jump b5(v73,v74,v75,v80)
end
fn f63(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f9"}
  v3:u64 = call(v2) {"function":"f67"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0) b2(v0,v1)
block b1(v6:mutbuf)
  v10:u64 = const() {"value":62}
  v11:u64 = call(v6,v10) {"function":"f35"}
  ret(v11)
block b2(v8:mutbuf,v9:u64)
  v12:u64 = const() {"value":2711552}
  v13:u64 = const() {"value":24}
  v14:u64 = int.mul.wrap(v9,v13)
  v15:u64 = int.add.wrap(v12,v14)
  v16:u64 = call(v8,v15,v9) {"function":"f36"}
  v17:u64 = const() {"value":8}
  v18:u64 = int.add.wrap(v15,v17)
  v19:u64 = const() {"value":0}
  v20:u64 = call(v8,v18,v19) {"function":"f36"}
  v21:u64 = const() {"value":16}
  v22:u64 = int.add.wrap(v15,v21)
  v23:u64 = const() {"value":1}
  v24:u64 = call(v8,v22,v23) {"function":"f36"}
  v25:u64 = const() {"value":352}
  v26:u64 = call(v8,v25) {"function":"f37"}
  v27:u64 = int.add.wrap(v26,v23)
  v28:u64 = call(v8,v25,v27) {"function":"f36"}
  ret(v19)
end
fn f64(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v3:usize = const() {"value":264}
  v4:u8 = buffer.load(v0,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = call(v10,v11) {"function":"f9"}
  v14:u64 = call(v13) {"function":"f67"}
  v15:u64 = const() {"value":0}
  v16:bool = compare.eq(v14,v15)
  branch v16 b4(v10,v11,v16) b3(v10,v11)
block b3(v17:mutbuf,v18:u64)
  v23:u64 = const() {"value":352}
  v24:u64 = call(v17,v23) {"function":"f37"}
  v25:u64 = const() {"value":0}
  v26:bool = compare.eq(v24,v25)
  jump b4(v17,v18,v26)
block b4(v20:mutbuf,v21:u64,v22:bool)
  branch v22 b5(v20) b6(v20,v21)
block b5(v27:mutbuf)
  v31:u64 = const() {"value":62}
  v32:u64 = call(v27,v31) {"function":"f35"}
  ret(v32)
block b6(v29:mutbuf,v30:u64)
  v33:u64 = const() {"value":2711552}
  v34:u64 = const() {"value":24}
  v35:u64 = int.mul.wrap(v30,v34)
  v36:u64 = int.add.wrap(v33,v35)
  v37:u64 = const() {"value":16}
  v38:u64 = int.add.wrap(v36,v37)
  v39:u64 = const() {"value":0}
  v40:u64 = call(v29,v38,v39) {"function":"f36"}
  v41:u64 = const() {"value":352}
  v42:u64 = call(v29,v41) {"function":"f37"}
  v43:u64 = const() {"value":1}
  v44:u64 = int.sub.wrap(v42,v43)
  v45:u64 = call(v29,v41,v44) {"function":"f36"}
  ret(v39)
end
fn f65(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v3:usize = const() {"value":264}
  v4:u8 = buffer.load(v0,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":0}
  jump b3(v10,v11,v13)
block b3(v14:mutbuf,v15:u64,v16:u64)
  v18:bool = compare.lt(v16,v15)
  branch v18 b4(v14,v15,v16) b5(v14)
block b4(v19:mutbuf,v20:u64,v21:u64)
  v27:u64 = const() {"value":569344}
  v28:u64 = const() {"value":8}
  v29:u64 = int.mul.wrap(v21,v28)
  v30:u64 = int.add.wrap(v27,v29)
  v31:u64 = call(v19,v30) {"function":"f37"}
  v32:u64 = call(v19,v31) {"function":"f9"}
  v33:u64 = call(v32) {"function":"f67"}
  v34:u64 = const() {"value":1}
  v35:bool = compare.eq(v33,v34)
  branch v35 b6(v19,v20,v21,v31) b8(v19,v20,v21)
block b5(v23:mutbuf)
  v51:u64 = const() {"value":0}
  ret(v51)
block b6(v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v44:u64 = call(v36,v39) {"function":"f64"}
  jump b8(v36,v37,v38)
block b8(v45:mutbuf,v46:u64,v47:u64)
  v49:u64 = const() {"value":1}
  v50:u64 = int.add.wrap(v47,v49)
  jump b3(v45,v46,v50)
end
fn f66(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":6}
  v2:bool = compare.ge(v0,v1)
  v3:u64 = const() {"value":9}
  v4:bool = compare.le(v0,v3)
  v5:bool = bool.and(v2,v4)
  v6:u64 = const() {"value":1}
  v7:u64 = const() {"value":0}
  v8:u64 = select(v5,v6,v7)
  ret(v8)
end
fn f67(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":8}
  v2:bool = compare.eq(v0,v1)
  v3:u64 = const() {"value":9}
  v4:bool = compare.eq(v0,v3)
  v5:bool = bool.or(v2,v4)
  v6:u64 = const() {"value":1}
  v7:u64 = const() {"value":0}
  v8:u64 = select(v5,v6,v7)
  ret(v8)
end
fn f68(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":288}
  v3:u64 = const() {"value":0}
  v4:u64 = call(v1,v2,v3) {"function":"f36"}
  v5:u64 = const() {"value":296}
  v6:u64 = const() {"value":4096}
  v7:u64 = call(v1,v5,v6) {"function":"f36"}
  v8:u64 = const() {"value":304}
  v9:u64 = call(v1,v8,v3) {"function":"f36"}
  v10:u64 = const() {"value":8}
  v11:u64 = call(v1,v10) {"function":"f39"}
  v12:u64 = const() {"value":95}
  v13:bool = compare.eq(v11,v12)
  branch v13 b1(v0,v1) b2(v0,v1,v13)
block b1(v14:readbuf,v15:mutbuf)
  v20:u64 = call(v14,v15) {"function":"f117"}
  v21:u64 = const() {"value":2}
  v22:bool = compare.eq(v20,v21)
  jump b2(v14,v15,v22)
block b2(v17:readbuf,v18:mutbuf,v19:bool)
  branch v19 b3(v17,v18) b4(v17,v18)
block b3(v23:readbuf,v24:mutbuf)
  v27:u64 = call(v23,v24) {"function":"f30"}
  v28:u64 = const() {"value":0}
  ret(v28)
block b4(v25:readbuf,v26:mutbuf)
  v29:u64 = const() {"value":0}
  jump b5(v25,v26,v29)
block b5(v30:readbuf,v31:mutbuf,v32:u64)
  v35:u64 = const() {"value":8}
  v36:u64 = call(v31,v35) {"function":"f39"}
  v37:u64 = const() {"value":61}
  v38:bool = compare.ne(v36,v37)
  branch v38 b6(v30,v31,v32) b7(v30,v31,v32,v38)
block b6(v39:readbuf,v40:mutbuf,v41:u64)
  v51:u64 = const() {"value":40}
  v52:u64 = call(v40,v51) {"function":"f39"}
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v52,v53)
  jump b7(v39,v40,v41,v54)
block b7(v45:readbuf,v46:mutbuf,v47:u64,v50:bool)
  branch v50 b8(v45,v46,v47) b9(v45,v46,v47)
block b8(v55:readbuf,v56:mutbuf,v57:u64)
  v65:u64 = call(v56) {"function":"tuple_limit"}
  v66:bool = compare.ge(v57,v65)
  branch v66 b10(v55,v56) b11(v55,v56,v57)
block b9(v60:readbuf,v61:mutbuf,v62:u64)
  v131:u64 = const() {"value":288}
  v132:u64 = call(v61,v131,v62) {"function":"f36"}
  v133:u64 = const() {"value":0}
  v134:bool = compare.eq(v62,v133)
  branch v134 b17(v60,v61) b18(v60,v61)
block b10(v67:readbuf,v68:mutbuf)
  v77:u64 = const() {"value":66}
  v78:u64 = call(v68,v77) {"function":"f35"}
  ret(v78)
block b11(v72:readbuf,v73:mutbuf,v74:u64)
  v79:u64 = const() {"value":256}
  v80:u64 = call(v72,v73,v79) {"function":"f27"}
  v81:u64 = const() {"value":58}
  v82:u64 = call(v72,v73,v81) {"function":"f27"}
  v83:u64 = call(v72,v73) {"function":"f10"}
  v84:u64 = call(v74) {"function":"result_prefix"}
  v85:u64 = const() {"value":16}
  v86:u64 = int.mul.wrap(v74,v85)
  v87:u64 = int.add.wrap(v84,v86)
  v88:u64 = call(v73,v87,v80) {"function":"f36"}
  width:u64 = const() {"value":8}
  v89:u64 = int.add.wrap(v84,width)
  v90:u64 = int.add.wrap(v89,v86)
  v91:u64 = call(v73,v90,v83) {"function":"f36"}
  v92:u64 = const() {"value":1}
  v93:u64 = int.add.wrap(v74,v92)
  v94:u64 = const() {"value":8}
  v95:u64 = call(v73,v94) {"function":"f39"}
  v96:u64 = const() {"value":61}
  v97:bool = compare.ne(v95,v96)
  branch v97 b12(v72,v73,v93) b5(v72,v73,v93)
block b12(v98:readbuf,v99:mutbuf,v100:u64)
  v108:u64 = const() {"value":44}
  v109:u64 = call(v98,v99,v108) {"function":"f27"}
  v110:u64 = const() {"value":8}
  v111:u64 = call(v99,v110) {"function":"f39"}
  v112:u64 = const() {"value":61}
  v113:bool = compare.eq(v111,v112)
  branch v113 b14(v98,v99) b5(v98,v99,v100)
block b14(v114:readbuf,v115:mutbuf)
  v124:u64 = const() {"value":66}
  v125:u64 = call(v115,v124) {"function":"f35"}
  ret(v125)
block b17(v135:readbuf,v136:mutbuf)
  v145:u64 = const() {"value":66}
  v146:u64 = call(v136,v145) {"function":"f35"}
  ret(v146)
block b18(v140:readbuf,v141:mutbuf)
  v147:u64 = const() {"value":0}
  ret(v147)
end
fn f69(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":0}
  v2:u64 = const() {"value":40}
  v3:u64 = call(v0,v2) {"function":"f39"}
  v4:bool = compare.ne(v3,v1)
  branch v4 b1(v0) b3(v0,v1)
block b1(v5:mutbuf)
  v13:u64 = const() {"value":0}
  ret(v13)
block b3(v14:mutbuf,v15:u64)
  v18:u64 = const() {"value":288}
  v19:u64 = call(v14,v18) {"function":"f37"}
  v20:bool = compare.lt(v15,v19)
  branch v20 b4(v14,v15) b5(v14)
block b4(v21:mutbuf,v22:u64)
  v29:u64 = call(v22) {"function":"result_prefix"}
  v30:u64 = const() {"value":16}
  v31:u64 = int.mul.wrap(v22,v30)
  v32:u64 = int.add.wrap(v29,v31)
  v33:u64 = call(v21,v32) {"function":"f37"}
  width:u64 = const() {"value":8}
  v34:u64 = int.add.wrap(v29,width)
  v35:u64 = int.add.wrap(v34,v31)
  v36:u64 = call(v21,v35) {"function":"f37"}
  v37:u64 = call(v21,v33,v36) {"function":"f8"}
  v38:u64 = const() {"value":40}
  v39:u64 = call(v21,v38) {"function":"f39"}
  v40:u64 = const() {"value":0}
  v41:bool = compare.ne(v39,v40)
  branch v41 b6(v21) b7(v21,v22,v33,v36)
block b5(v25:mutbuf)
  v71:u64 = const() {"value":0}
  ret(v71)
block b6(v42:mutbuf)
  v50:u64 = const() {"value":0}
  ret(v50)
block b7(v46:mutbuf,v47:u64,v48:u64,v49:u64)
  v51:u64 = const() {"value":8}
  v52:bool = compare.eq(v49,v51)
  v53:u64 = const() {"value":9}
  v54:bool = compare.eq(v49,v53)
  v55:bool = bool.or(v52,v54)
  branch v55 b8(v46,v47,v48) b10(v46,v47)
block b8(v56:mutbuf,v57:u64,v58:u64)
  v64:u64 = call(v56,v58) {"function":"f63"}
  jump b10(v56,v57)
block b10(v65:mutbuf,v66:u64)
  v69:u64 = const() {"value":1}
  v70:u64 = int.add.wrap(v66,v69)
  jump b3(v65,v70)
end
fn f70(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":233}
  v12:u64 = call(v5,v6,v11) {"function":"f25"}
  jump b3(v5,v6)
block b2(v8:mutbuf,v9:mutbuf,v10:u64)
  v13:u64 = const() {"value":15}
  v14:u64 = call(v8,v9,v13) {"function":"f25"}
  v15:u64 = call(v8,v9,v10) {"function":"f25"}
  jump b3(v8,v9)
block b3(v16:mutbuf,v17:mutbuf)
  v19:u64 = const() {"value":56}
  v20:u64 = call(v17,v19) {"function":"f39"}
  v21:u64 = const() {"value":0}
  v22:u64 = call(v16,v17,v21) {"function":"f24"}
  ret(v20)
end
fn f71(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":48}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":2}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1,v2) b3(v0,v1)
block b1(v9:mutbuf,v10:mutbuf,v11:u64)
  v15:u64 = const() {"value":56}
  v16:u64 = call(v10,v15) {"function":"f39"}
  v17:u64 = int.sub.wrap(v16,v11)
  v18:u64 = const() {"value":4}
  v19:u64 = int.sub.wrap(v17,v18)
  v20:u64 = call(v9,v11,v19) {"function":"f26"}
  jump b3(v9,v10)
block b3(v21:mutbuf,v22:mutbuf)
  v24:u64 = const() {"value":0}
  ret(v24)
end
fn f72(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":47176}
  v6:u64 = const() {"value":2}
  v7:u64 = call(v0,v1,v5,v6) {"function":"f45"}
  v8:u64 = call(v0,v1,v2) {"function":"f23"}
  v9:u64 = call(v0,v1,v3,v4) {"function":"f18"}
  v10:u64 = const() {"value":0}
  ret(v10)
end
fn f73(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":232}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.ne(v6,v7)
  branch v8 b2(v0,v1,v2,v8) b1(v0,v1,v2)
block b1(v9:mutbuf,v10:mutbuf,v11:u64)
  v17:u64 = const() {"value":1}
  v18:bool = compare.gt(v11,v17)
  jump b2(v9,v10,v11,v18)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b3(v13,v14) b4(v13,v14,v15)
block b3(v19:mutbuf,v20:mutbuf)
  v25:u64 = const() {"value":64}
  v26:u64 = call(v20,v25) {"function":"f35"}
  ret(v26)
block b4(v22:mutbuf,v23:mutbuf,v24:u64)
  v27:u64 = const() {"value":344}
  v28:u64 = call(v23,v27) {"function":"f37"}
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = call(v23,v27,v30) {"function":"f36"}
  v32:u64 = const() {"value":232}
  v33:u64 = call(v22,v23,v32) {"function":"f25"}
  v34:u64 = const() {"value":3}
  v35:u64 = call(v22,v23,v34,v24) {"function":"f21"}
  v36:u64 = const() {"value":0}
  ret(v36)
end
fn f74(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":6}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v0,v1,v6,v2,v7) {"function":"f17"}
  v9:u64 = const() {"value":16155976}
  v10:u64 = const() {"value":3}
  v11:u64 = call(v0,v1,v9,v10) {"function":"f45"}
  v12:u64 = const() {"value":132}
  v13:u64 = call(v0,v1,v12) {"function":"f70"}
  v14:u64 = const() {"value":136}
  v15:u64 = call(v0,v1,v14) {"function":"f70"}
  v17:usize = const() {"value":232}
  v18:u8 = buffer.load(v1,v17)
  v19:u64 = int.cast(v18) {"mode":"wrap"}
  v20:u64 = const() {"value":2}
  v21:bool = compare.eq(v19,v20)
  branch v21 b1(v0,v1,v2,v3,v4,v5,v13,v15) b2(v0,v1,v2,v3,v4,v5,v13,v15)
block b1(v22:mutbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64)
  v38:u64 = const() {"value":4683743612527902513}
  v39:u64 = const() {"value":8}
  v40:u64 = call(v22,v23,v38,v39) {"function":"f45"}
  v41:u64 = const() {"value":13891151839996420794}
  v42:u64 = call(v22,v23,v41,v39) {"function":"f45"}
  v43:u64 = const() {"value":13315227950015053823}
  v44:u64 = call(v22,v23,v43,v39) {"function":"f45"}
  v45:u64 = const() {"value":4415784996619419657}
  v46:u64 = call(v22,v23,v45,v39) {"function":"f45"}
  v47:u64 = const() {"value":4294963201}
  v48:u64 = call(v22,v23,v47) {"function":"f24"}
  v49:u64 = const() {"value":131}
  v50:u64 = call(v22,v23,v49) {"function":"f70"}
  jump b3(v22,v23,v24,v25,v26,v27,v28,v29,v50)
block b2(v30:mutbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64)
  v51:u64 = const() {"value":48968}
  v52:u64 = const() {"value":2}
  v53:u64 = call(v30,v31,v51,v52) {"function":"f45"}
  v54:u64 = const() {"value":1}
  v55:u64 = call(v30,v31,v54) {"function":"f23"}
  v56:u64 = const() {"value":0}
  v57:u64 = call(v30,v31,v56) {"function":"f73"}
  v58:u64 = const() {"value":12617032}
  v59:u64 = const() {"value":3}
  v60:u64 = call(v30,v31,v58,v59) {"function":"f45"}
  v61:u64 = const() {"value":132}
  v62:u64 = call(v30,v31,v61) {"function":"f70"}
  jump b3(v30,v31,v32,v33,v34,v35,v36,v37,v62)
block b3(v63:mutbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64)
  v72:u64 = const() {"value":0}
  v73:u64 = call(v63,v64,v66,v72) {"function":"f18"}
  v74:u64 = call(v63,v64,v72,v65,v72) {"function":"f17"}
  v75:u64 = const() {"value":1}
  v76:u64 = call(v63,v64,v66,v75) {"function":"f18"}
  v77:bool = compare.eq(v68,v72)
  branch v77 b4(v63,v64,v66,v67,v68,v69,v70,v71) b6(v63,v64,v66,v67,v68,v69,v70,v71)
block b4(v78:mutbuf,v79:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64)
  v96:u64 = const() {"value":1}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v78,v79,v96,v82,v97) {"function":"f72"}
  jump b6(v78,v79,v81,v82,v83,v84,v85,v86)
block b6(v99:mutbuf,v100:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64)
  v108:u64 = const() {"value":0}
  v109:u64 = call(v99,v100,v108) {"function":"f70"}
  v110:u64 = call(v99,v100,v105) {"function":"f71"}
  v111:u64 = call(v99,v100,v108,v102,v108) {"function":"f72"}
  v112:u64 = const() {"value":1}
  v113:u64 = call(v99,v100,v108,v102,v112) {"function":"f72"}
  v114:bool = compare.eq(v104,v108)
  branch v114 b7(v99,v100,v102,v103,v104,v106,v107,v109) b9(v99,v100,v102,v103,v104,v106,v107,v109)
block b7(v115:mutbuf,v116:mutbuf,v118:u64,v119:u64,v120:u64,v122:u64,v123:u64,v124:u64)
  v135:u64 = const() {"value":1}
  v136:u64 = const() {"value":0}
  v137:u64 = call(v115,v116,v135,v119,v136) {"function":"f72"}
  jump b9(v115,v116,v118,v119,v120,v122,v123,v124)
block b9(v138:mutbuf,v139:mutbuf,v141:u64,v142:u64,v143:u64,v145:u64,v146:u64,v147:u64)
  v148:u64 = const() {"value":0}
  v149:u64 = call(v138,v139,v148) {"function":"f70"}
  v150:u64 = call(v138,v139,v145) {"function":"f71"}
  v151:u64 = call(v138,v139,v146) {"function":"f71"}
  v152:u64 = const() {"value":1}
  v153:bool = compare.eq(v143,v152)
  branch v153 b10(v138,v139,v147,v149) b11(v138,v139,v141,v142,v147,v149)
block b10(v154:mutbuf,v155:mutbuf,v163:u64,v164:u64)
  v176:u64 = const() {"value":2831}
  v177:u64 = const() {"value":2}
  v178:u64 = call(v154,v155,v176,v177) {"function":"f45"}
  jump b12(v154,v155,v163,v164)
block b11(v165:mutbuf,v166:mutbuf,v168:u64,v169:u64,v174:u64,v175:u64)
  v179:u64 = const() {"value":0}
  v180:u64 = call(v165,v166,v179,v168,v179) {"function":"f72"}
  v181:u64 = const() {"value":1}
  v182:u64 = call(v165,v166,v179,v168,v181) {"function":"f72"}
  v183:u64 = call(v165,v166,v179,v169,v179) {"function":"f72"}
  jump b12(v165,v166,v174,v175)
block b12(v184:mutbuf,v185:mutbuf,v193:u64,v194:u64)
  v195:u64 = call(v184,v185,v193) {"function":"f71"}
  v196:u64 = call(v184,v185,v194) {"function":"f71"}
  v197:u64 = const() {"value":0}
  ret(v197)
end
fn f75(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":7}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v3,v2,v4) {"function":"f17"}
  v7:usize = const() {"value":232}
  v8:u8 = buffer.load(v1,v7)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = const() {"value":2}
  v11:bool = compare.eq(v9,v10)
  branch v11 b1(v0,v1,v2) b2(v0,v1)
block b1(v12:mutbuf,v13:mutbuf,v14:u64)
  v18:u64 = const() {"value":6}
  v19:u64 = const() {"value":1}
  v20:u64 = call(v12,v13,v18,v14,v19) {"function":"f17"}
  v21:u64 = const() {"value":16155976}
  v22:u64 = const() {"value":3}
  v23:u64 = call(v12,v13,v21,v22) {"function":"f45"}
  v24:u64 = const() {"value":132}
  v25:u64 = call(v12,v13,v24) {"function":"f70"}
  v26:u64 = const() {"value":13872499789363462193}
  v27:u64 = const() {"value":8}
  v28:u64 = call(v12,v13,v26,v27) {"function":"f45"}
  v29:u64 = const() {"value":185533044}
  v30:u64 = call(v12,v13,v29) {"function":"f24"}
  jump b3(v12,v13,v25)
block b2(v15:mutbuf,v16:mutbuf)
  v31:u64 = const() {"value":16745800}
  v32:u64 = const() {"value":3}
  v33:u64 = call(v15,v16,v31,v32) {"function":"f45"}
  v34:u64 = const() {"value":132}
  v35:u64 = call(v15,v16,v34) {"function":"f70"}
  v36:u64 = const() {"value":1}
  v37:u64 = call(v15,v16,v36) {"function":"f73"}
  jump b3(v15,v16,v35)
block b3(v38:mutbuf,v39:mutbuf,v41:u64)
  v42:u64 = call(v38,v39,v41) {"function":"f71"}
  v43:u64 = const() {"value":0}
  ret(v43)
end
fn f76(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v4,v2,v4) {"function":"f17"}
  v6:u64 = call(v0,v1,v3,v4) {"function":"f18"}
  v7:u64 = const() {"value":1}
  v8:u64 = call(v0,v1,v4,v2,v7) {"function":"f17"}
  v9:u64 = call(v0,v1,v3,v7) {"function":"f18"}
  ret(v4)
end
fn f77(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v7:usize = const() {"value":232}
  v8:u8 = buffer.load(v1,v7)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = const() {"value":0}
  v11:bool = compare.eq(v9,v10)
  v12:u64 = const() {"value":2}
  v13:bool = compare.eq(v9,v12)
  v14:u64 = const() {"value":382}
  v15:bool = compare.ge(v2,v14)
  v16:bool = bool.and(v13,v15)
  v17:bool = bool.or(v11,v16)
  branch v17 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5)
block b1(v18:mutbuf,v19:mutbuf)
  v32:u64 = const() {"value":64}
  v33:u64 = call(v19,v32) {"function":"f35"}
  ret(v33)
block b2(v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64)
  v34:u64 = const() {"value":382}
  v35:bool = compare.ge(v27,v34)
  branch v35 b3(v25,v26,v27,v28,v29,v30) b4(v25,v26,v27,v28,v29,v30)
block b3(v36:mutbuf,v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64)
  v50:u64 = call(v36,v37,v38,v39,v40,v41) {"function":"f83"}
  ret(v50)
block b4(v43:mutbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v51:u64 = const() {"value":288}
  v52:u64 = call(v44,v51) {"function":"f37"}
  v53:u64 = const() {"value":296}
  v54:u64 = call(v44,v53) {"function":"f37"}
  v55:u64 = const() {"value":304}
  v56:u64 = call(v44,v55) {"function":"f37"}
  v57:u64 = const() {"value":1}
  v58:bool = compare.ne(v46,v57)
  branch v58 b5(v43,v44) b6(v43,v44,v45,v47,v48,v52,v54,v56)
block b5(v59:mutbuf,v60:mutbuf)
  v79:u64 = const() {"value":63}
  v80:u64 = call(v60,v79) {"function":"f35"}
  ret(v80)
block b6(v69:mutbuf,v70:mutbuf,v71:u64,v73:u64,v74:u64,v76:u64,v77:u64,v78:u64)
  v81:u64 = const() {"value":380}
  v82:bool = compare.eq(v71,v81)
  v83:u64 = const() {"value":381}
  v84:bool = compare.eq(v71,v83)
  v85:bool = bool.or(v82,v84)
  branch v85 b7(v69,v70,v71,v73,v74,v76,v77,v78) b8(v69,v70,v71,v73,v74,v76,v77,v78)
block b7(v86:mutbuf,v87:mutbuf,v88:u64,v90:u64,v91:u64,v93:u64,v94:u64,v95:u64)
  v106:u64 = const() {"value":8}
  v107:bool = compare.ne(v91,v106)
  v108:u64 = const() {"value":9}
  v109:bool = compare.ne(v91,v108)
  v110:bool = bool.and(v107,v109)
  branch v110 b9(v86,v87) b10(v86,v87,v88,v90,v91,v93,v94,v95)
block b8(v96:mutbuf,v97:mutbuf,v98:u64,v100:u64,v101:u64,v103:u64,v104:u64,v105:u64)
  v280:u64 = const() {"value":2}
  v281:bool = compare.ne(v101,v280)
  v282:u64 = const() {"value":8}
  v283:bool = compare.ne(v105,v282)
  v284:bool = bool.or(v281,v283)
  branch v284 b23(v96,v97) b24(v96,v97,v98,v100,v103,v104)
block b9(v111:mutbuf,v112:mutbuf)
  v131:u64 = const() {"value":63}
  v132:u64 = call(v112,v131) {"function":"f35"}
  ret(v132)
block b10(v121:mutbuf,v122:mutbuf,v123:u64,v125:u64,v126:u64,v128:u64,v129:u64,v130:u64)
  v133:u64 = call(v122,v125) {"function":"f62"}
  v134:u64 = const() {"value":40}
  v135:u64 = call(v122,v134) {"function":"f39"}
  v136:u64 = const() {"value":0}
  v137:bool = compare.ne(v135,v136)
  branch v137 b11(v121,v122) b12(v121,v122,v123,v125,v126,v128,v129,v130)
block b11(v138:mutbuf,v139:mutbuf)
  v158:u64 = const() {"value":0}
  ret(v158)
block b12(v148:mutbuf,v149:mutbuf,v150:u64,v152:u64,v153:u64,v155:u64,v156:u64,v157:u64)
  v159:u64 = const() {"value":380}
  v160:bool = compare.eq(v150,v159)
  branch v160 b13(v148,v149,v152,v153,v155,v156,v157) b14(v148,v149,v152,v153,v155)
block b13(v161:mutbuf,v162:mutbuf,v165:u64,v166:u64,v168:u64,v169:u64,v170:u64)
  v181:u64 = const() {"value":1}
  v182:bool = compare.ne(v168,v181)
  v183:bool = compare.ne(v170,v166)
  v184:bool = bool.or(v182,v183)
  branch v184 b15(v161,v162) b16(v161,v162,v165,v169)
block b14(v171:mutbuf,v172:mutbuf,v175:u64,v176:u64,v178:u64)
  v208:u64 = const() {"value":0}
  v209:bool = compare.ne(v178,v208)
  branch v209 b17(v171,v172) b18(v171,v172,v175,v176)
block b15(v185:mutbuf,v186:mutbuf)
  v205:u64 = const() {"value":63}
  v206:u64 = call(v186,v205) {"function":"f35"}
  ret(v206)
block b16(v195:mutbuf,v196:mutbuf,v199:u64,v203:u64)
  v207:u64 = call(v195,v196,v199,v203) {"function":"f76"}
  jump b22(v195,v196,v199)
block b17(v210:mutbuf,v211:mutbuf)
  v230:u64 = const() {"value":63}
  v231:u64 = call(v211,v230) {"function":"f35"}
  ret(v231)
block b18(v220:mutbuf,v221:mutbuf,v224:u64,v225:u64)
  v232:u64 = const() {"value":1}
  v233:u64 = call(v221,v232) {"function":"f91"}
  v234:u64 = const() {"value":9}
  v235:bool = compare.eq(v225,v234)
  branch v235 b19(v220,v221,v224) b20(v220,v221,v224)
block b19(v236:mutbuf,v237:mutbuf,v240:u64)
  v256:u64 = call(v236,v237,v240) {"function":"f80"}
  jump b22(v236,v237,v240)
block b20(v246:mutbuf,v247:mutbuf,v250:u64)
  v257:u64 = call(v246,v247,v250) {"function":"f75"}
  jump b22(v246,v247,v250)
block b22(v268:mutbuf,v269:mutbuf,v272:u64)
  v278:u64 = call(v269,v272) {"function":"f64"}
  v279:u64 = const() {"value":0}
  ret(v279)
block b23(v285:mutbuf,v286:mutbuf)
  v305:u64 = const() {"value":63}
  v306:u64 = call(v286,v305) {"function":"f35"}
  ret(v306)
block b24(v295:mutbuf,v296:mutbuf,v297:u64,v299:u64,v302:u64,v303:u64)
  v307:u64 = const() {"value":1}
  v308:u64 = call(v296,v307) {"function":"f91"}
  v309:u64 = const() {"value":0}
  v310:u64 = const() {"value":312}
  v311:u64 = call(v296,v310) {"function":"f37"}
  v312:u64 = const() {"value":378}
  v313:bool = compare.eq(v297,v312)
  branch v313 b25(v295,v296,v299,v302,v303,v311) b26(v295,v296,v297,v299,v302,v303,v309,v311)
block b25(v314:mutbuf,v315:mutbuf,v318:u64,v321:u64,v322:u64,v325:u64)
  v338:u64 = const() {"value":1}
  v339:bool = compare.ne(v321,v338)
  branch v339 b27(v314,v315) b28(v314,v315,v318,v322,v325)
block b26(v326:mutbuf,v327:mutbuf,v328:u64,v330:u64,v333:u64,v334:u64,v336:u64,v337:u64)
  v367:u64 = const() {"value":379}
  v368:bool = compare.ne(v328,v367)
  branch v368 b30(v326,v327,v330,v334,v336,v337,v368) b29(v326,v327,v330,v333,v334,v336,v337)
block b27(v340:mutbuf,v341:mutbuf)
  v364:u64 = const() {"value":63}
  v365:u64 = call(v341,v364) {"function":"f35"}
  ret(v365)
block b28(v352:mutbuf,v353:mutbuf,v356:u64,v360:u64,v363:u64)
  v366:u64 = const() {"value":1}
  jump b35(v352,v353,v356,v360,v366,v363)
block b29(v369:mutbuf,v370:mutbuf,v373:u64,v376:u64,v377:u64,v379:u64,v380:u64)
  v395:u64 = const() {"value":2}
  v396:bool = compare.ne(v376,v395)
  jump b30(v369,v370,v373,v377,v379,v380,v396)
block b30(v382:mutbuf,v383:mutbuf,v386:u64,v390:u64,v392:u64,v393:u64,v394:bool)
  branch v394 b32(v382,v383,v386,v390,v392,v393,v394) b31(v382,v383,v386,v390,v392,v393)
block b31(v397:mutbuf,v398:mutbuf,v401:u64,v405:u64,v407:u64,v408:u64)
  v423:u64 = const() {"value":320}
  v424:u64 = call(v398,v423) {"function":"f37"}
  v425:u64 = const() {"value":5}
  v426:bool = compare.ne(v424,v425)
  jump b32(v397,v398,v401,v405,v407,v408,v426)
block b32(v410:mutbuf,v411:mutbuf,v414:u64,v418:u64,v420:u64,v421:u64,v422:bool)
  branch v422 b33(v410,v411) b35(v410,v411,v414,v418,v420,v421)
block b33(v427:mutbuf,v428:mutbuf)
  v451:u64 = const() {"value":63}
  v452:u64 = call(v428,v451) {"function":"f35"}
  ret(v452)
block b35(v453:mutbuf,v454:mutbuf,v457:u64,v461:u64,v463:u64,v464:u64)
  v465:u64 = call(v453,v454,v457,v461,v464,v463) {"function":"f74"}
  v466:u64 = const() {"value":0}
  ret(v466)
end
fn f78(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":3}
  v4:u64 = const() {"value":640}
  v5:u64 = call(v1,v4) {"function":"f37"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1,v2) b3(v0,v1,v2,v3)
block b1(v8:mutbuf,v9:mutbuf,v10:u64)
  v16:u64 = const() {"value":648}
  v17:u64 = call(v9,v16) {"function":"f37"}
  v18:u64 = const() {"value":2}
  v19:u64 = int.add.wrap(v17,v18)
  jump b3(v8,v9,v10,v19)
block b3(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64)
  v25:usize = const() {"value":48}
  v26:u8 = buffer.load(v21,v25)
  v27:u64 = int.cast(v26) {"mode":"wrap"}
  v28:u64 = const() {"value":1}
  v29:bool = compare.eq(v27,v28)
  branch v29 b6(v20,v21,v22) b9(v20,v21,v22,v23)
block b6(v38:mutbuf,v39:mutbuf,v40:u64)
  v42:u64 = const() {"value":344}
  v43:u64 = call(v39,v42) {"function":"f37"}
  v44:bool = compare.lt(v40,v43)
  branch v44 b7(v38,v39,v40) b15(v38,v39)
block b7(v45:mutbuf,v46:mutbuf,v47:u64)
  v53:u64 = const() {"value":0}
  v54:u64 = call(v45,v46,v53) {"function":"f23"}
  v55:u64 = call(v45,v46,v53) {"function":"f23"}
  v56:u64 = call(v45,v46,v53) {"function":"f23"}
  v57:u64 = const() {"value":1}
  v58:u64 = int.add.wrap(v47,v57)
  jump b6(v45,v46,v58)
block b9(v59:mutbuf,v60:mutbuf,v61:u64,v62:u64)
  v63:u64 = const() {"value":224}
  v64:u64 = call(v60,v63) {"function":"f39"}
  v65:bool = compare.lt(v61,v64)
  branch v65 b10(v59,v60,v61,v62) b15(v59,v60)
block b10(v66:mutbuf,v67:mutbuf,v68:u64,v69:u64)
  v74:u64 = const() {"value":2097152}
  v75:u64 = const() {"value":24}
  v76:u64 = int.mul.wrap(v68,v75)
  v77:u64 = int.add.wrap(v74,v76)
  v78:u64 = const() {"value":8}
  v79:u64 = int.add.wrap(v77,v78)
  v80:u64 = call(v67,v79) {"function":"f37"}
  v81:u64 = const() {"value":3}
  v82:bool = compare.eq(v80,v81)
  branch v82 b12(v66,v67,v68,v69) b14(v66,v67,v68,v69)
block b12(v83:mutbuf,v84:mutbuf,v85:u64,v86:u64)
  v91:u64 = const() {"value":2097152}
  v92:u64 = const() {"value":24}
  v93:u64 = int.mul.wrap(v85,v92)
  v94:u64 = int.add.wrap(v91,v93)
  v95:u64 = call(v84,v94) {"function":"f37"}
  v96:u64 = const() {"value":64}
  v97:u64 = int.sub.wrap(v95,v96)
  v98:u64 = call(v83,v84,v97) {"function":"f23"}
  v99:u64 = const() {"value":16}
  v100:u64 = int.add.wrap(v94,v99)
  v101:u64 = call(v84,v100) {"function":"f37"}
  v102:u64 = int.add.wrap(v101,v86)
  v103:u64 = const() {"value":32}
  v104:u64 = int.shl.checked(v102,v103)
  v105:u64 = const() {"value":4}
  v106:u64 = bit.or(v104,v105)
  v107:u64 = call(v83,v84,v106) {"function":"f23"}
  v108:u64 = const() {"value":18446744073709551612}
  v109:u64 = call(v83,v84,v108) {"function":"f23"}
  jump b14(v83,v84,v85,v86)
block b14(v110:mutbuf,v111:mutbuf,v112:u64,v113:u64)
  v114:u64 = const() {"value":1}
  v115:u64 = int.add.wrap(v112,v114)
  jump b9(v110,v111,v115,v113)
block b15(v116:mutbuf,v117:mutbuf)
  v120:u64 = const() {"value":0}
  ret(v120)
end
fn f79(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":56}
  v3:u64 = call(v1,v2) {"function":"f39"}
  v4:u64 = const() {"value":64}
  v5:u64 = int.sub.wrap(v3,v4)
  v6:u64 = call(v0,v1) {"function":"f42"}
  v7:u64 = call(v1,v2) {"function":"f39"}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v1,v8) {"function":"f23"}
  v10:u64 = call(v0,v1,v8) {"function":"f23"}
  v11:u64 = call(v0,v1,v8) {"function":"f23"}
  v12:u64 = const() {"value":281487861612544}
  v13:u64 = call(v0,v1,v12) {"function":"f23"}
  v14:u64 = call(v0,v1,v8) {"function":"f23"}
  v15:u64 = call(v0,v1,v8) {"function":"f23"}
  v16:u64 = const() {"value":281552286121985}
  v17:u64 = call(v0,v1,v16) {"function":"f23"}
  v18:u64 = call(v0,v1,v8) {"function":"f23"}
  v19:u64 = const() {"value":240}
  v20:u64 = call(v1,v19) {"function":"f39"}
  v21:u64 = int.sub.wrap(v20,v4)
  v22:u64 = call(v0,v1,v21) {"function":"f23"}
  v23:u64 = const() {"value":77309411332}
  v24:u64 = call(v0,v1,v23) {"function":"f23"}
  v25:u64 = call(v0,v1,v8) {"function":"f23"}
  v26:u64 = call(v0,v1,v8) {"function":"f23"}
  v27:u64 = const() {"value":77309411339}
  v28:u64 = call(v0,v1,v27) {"function":"f23"}
  v29:u64 = call(v0,v1,v8) {"function":"f23"}
  v30:u64 = call(v0,v1,v8) {"function":"f23"}
  v31:u64 = call(v1,v2) {"function":"f39"}
  v32:u64 = const() {"value":7812726531413796352}
  v33:u64 = const() {"value":8}
  v34:u64 = call(v0,v1,v32,v33) {"function":"f45"}
  v35:u64 = const() {"value":28540514659754863}
  v36:u64 = call(v0,v1,v35,v33) {"function":"f45"}
  v37:u64 = call(v1,v2) {"function":"f39"}
  v38:u64 = const() {"value":3314777386191695360}
  v39:u64 = call(v0,v1,v38,v33) {"function":"f45"}
  v40:u64 = const() {"value":3314757496449366387}
  v41:u64 = call(v0,v1,v40,v33) {"function":"f45"}
  v42:u64 = const() {"value":3314757496449692787}
  v43:u64 = call(v0,v1,v42,v33) {"function":"f45"}
  v44:u64 = const() {"value":7089075323386685555}
  v45:u64 = call(v0,v1,v44,v33) {"function":"f45"}
  v46:u64 = const() {"value":5129148576381677056}
  v47:u64 = call(v0,v1,v46,v33) {"function":"f45"}
  v48:u64 = const() {"value":7738135737529095502}
  v49:u64 = call(v0,v1,v48,v33) {"function":"f45"}
  v50:u64 = const() {"value":8371735875514674688}
  v51:u64 = call(v0,v1,v50,v33) {"function":"f45"}
  v52:u64 = const() {"value":7632997}
  v53:u64 = const() {"value":4}
  v54:u64 = call(v0,v1,v52,v53) {"function":"f45"}
  v55:u64 = call(v0,v1) {"function":"f42"}
  v56:u64 = call(v1,v2) {"function":"f39"}
  v57:u64 = call(v0,v1) {"function":"f78"}
  v58:u64 = call(v1,v2) {"function":"f39"}
  v60:usize = const() {"value":48}
  v61:u8 = buffer.load(v1,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = const() {"value":2}
  v64:bool = compare.eq(v62,v63)
  branch v64 b1(v0,v1,v5,v7,v31,v37,v56,v58) b3(v0,v1,v5,v7,v31,v37,v56)
block b1(v65:mutbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64)
  v81:u64 = const() {"value":40}
  v82:u64 = call(v65,v81,v72) {"function":"f36"}
  v83:u64 = const() {"value":60}
  v84:u64 = const() {"value":262151}
  v85:u64 = call(v65,v83,v84) {"function":"f26"}
  jump b3(v65,v66,v67,v68,v69,v70,v71)
block b3(v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v94:u64 = const() {"value":0}
  v95:u64 = call(v86,v87,v94,v94,v94,v94,v94,v94,v94) {"function":"f43"}
  v96:u64 = const() {"value":4294967297}
  v97:u64 = const() {"value":6}
  v98:u64 = const() {"value":64}
  v99:u64 = const() {"value":16}
  v100:u64 = call(v86,v87,v96,v97,v98,v88,v94,v99,v94) {"function":"f43"}
  v101:u64 = const() {"value":8589934599}
  v102:u64 = const() {"value":120}
  v103:u64 = const() {"value":8589934595}
  v104:u64 = const() {"value":8}
  v105:u64 = const() {"value":24}
  v106:u64 = call(v86,v87,v101,v94,v89,v102,v103,v104,v105) {"function":"f43"}
  v107:u64 = const() {"value":12884901903}
  v108:u64 = const() {"value":1}
  v109:u64 = call(v86,v87,v107,v94,v90,v99,v94,v108,v94) {"function":"f43"}
  v110:u64 = const() {"value":12884901911}
  v111:u64 = const() {"value":60}
  v112:u64 = call(v86,v87,v110,v94,v91,v111,v94,v108,v94) {"function":"f43"}
  v113:u64 = const() {"value":4294967329}
  v114:u64 = int.add.wrap(v91,v111)
  v115:u64 = call(v86,v87,v113,v94,v114,v94,v94,v108,v94) {"function":"f43"}
  v116:u64 = const() {"value":17179869233}
  v117:u64 = const() {"value":344}
  v118:u64 = call(v87,v117) {"function":"f37"}
  v119:u64 = int.mul.wrap(v118,v105)
  v120:u64 = const() {"value":4294967298}
  v121:u64 = call(v86,v87,v116,v94,v92,v119,v120,v104,v105) {"function":"f43"}
  ret(v94)
end
fn f80(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":360}
  v4:u64 = const() {"value":1}
  v5:u64 = call(v1,v3,v4) {"function":"f36"}
  v6:u64 = const() {"value":7}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v0,v1,v6,v2,v7) {"function":"f17"}
  v9:u64 = const() {"value":232}
  v10:u64 = call(v0,v1,v9) {"function":"f25"}
  v11:u64 = const() {"value":4}
  v12:u64 = call(v0,v1,v11,v7) {"function":"f21"}
  ret(v7)
end
fn f81(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v3:usize = const() {"value":360}
  v4:u8 = buffer.load(v1,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:mutbuf,v9:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v10:mutbuf,v11:mutbuf)
  v13:u64 = const() {"value":368}
  v14:u64 = const() {"value":56}
  v15:u64 = call(v11,v14) {"function":"f39"}
  v16:u64 = call(v11,v13,v15) {"function":"f36"}
  v17:u64 = call(v10,v11) {"function":"f86"}
  v18:u64 = const() {"value":0}
  ret(v18)
end
fn f82(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v5) {"function":"f18"}
  v7:u64 = const() {"value":12595528}
  v8:u64 = const() {"value":3}
  v9:u64 = call(v0,v1,v7,v8) {"function":"f45"}
  v10:u64 = const() {"value":1}
  v11:u64 = call(v0,v1,v2,v10) {"function":"f18"}
  v12:u64 = const() {"value":13142344}
  v13:u64 = call(v0,v1,v12,v8) {"function":"f45"}
  v14:u64 = call(v0,v1,v3,v5) {"function":"f18"}
  v15:u64 = const() {"value":13666632}
  v16:u64 = call(v0,v1,v15,v8) {"function":"f45"}
  v17:u64 = call(v0,v1,v3,v10) {"function":"f18"}
  v18:u64 = const() {"value":12618060}
  v19:u64 = call(v0,v1,v18,v8) {"function":"f45"}
  v20:u64 = call(v0,v1,v4,v5) {"function":"f18"}
  ret(v5)
end
fn f83(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":288}
  v7:u64 = call(v1,v6) {"function":"f37"}
  v8:u64 = const() {"value":296}
  v9:u64 = call(v1,v8) {"function":"f37"}
  v10:u64 = const() {"value":304}
  v11:u64 = call(v1,v10) {"function":"f37"}
  v12:u64 = const() {"value":382}
  v13:bool = compare.eq(v2,v12)
  branch v13 b1(v0,v1,v3,v7,v9,v11) b2(v0,v1,v2,v3,v4,v5,v7,v9,v11)
block b1(v14:mutbuf,v15:mutbuf,v17:u64,v20:u64,v21:u64,v22:u64)
  v32:u64 = const() {"value":0}
  v33:bool = compare.ne(v17,v32)
  v34:u64 = const() {"value":1}
  v35:bool = compare.ne(v20,v34)
  v36:bool = bool.or(v33,v35)
  v37:u64 = const() {"value":9}
  v38:bool = compare.ne(v22,v37)
  v39:bool = bool.or(v36,v38)
  branch v39 b3(v14,v15) b4(v14,v15,v21)
block b2(v23:mutbuf,v24:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v64:u64 = const() {"value":0}
  v65:bool = compare.eq(v26,v64)
  v66:u64 = const() {"value":9}
  v67:bool = compare.ne(v28,v66)
  v68:bool = bool.or(v65,v67)
  branch v68 b5(v23,v24) b6(v23,v24,v25,v26,v27,v29,v30,v31)
block b3(v40:mutbuf,v41:mutbuf)
  v58:u64 = const() {"value":67}
  v59:u64 = call(v41,v58) {"function":"f35"}
  ret(v59)
block b4(v49:mutbuf,v50:mutbuf,v56:u64)
  v60:u64 = const() {"value":0}
  v61:u64 = call(v49,v50,v60,v56,v60) {"function":"f72"}
  v62:u64 = const() {"value":1}
  v63:u64 = call(v49,v50,v60,v56,v62) {"function":"f72"}
  ret(v60)
block b5(v69:mutbuf,v70:mutbuf)
  v87:u64 = const() {"value":67}
  v88:u64 = call(v70,v87) {"function":"f35"}
  ret(v88)
block b6(v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v84:u64,v85:u64,v86:u64)
  v89:u64 = const() {"value":385}
  v90:bool = compare.eq(v80,v89)
  branch v90 b7(v78,v79,v81,v82,v84,v85,v86) b8(v78,v79,v80,v81,v82,v84,v85,v86)
block b7(v91:mutbuf,v92:mutbuf,v94:u64,v95:u64,v97:u64,v98:u64,v99:u64)
  v109:u64 = const() {"value":1}
  v110:bool = compare.ne(v94,v109)
  v111:bool = compare.ne(v97,v109)
  v112:bool = bool.or(v110,v111)
  v113:u64 = const() {"value":5}
  v114:bool = compare.ne(v99,v113)
  v115:bool = bool.or(v112,v114)
  branch v115 b9(v91,v92) b10(v91,v92,v95,v98)
block b8(v100:mutbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v106:u64,v107:u64,v108:u64)
  v140:u64 = const() {"value":386}
  v141:bool = compare.eq(v102,v140)
  v142:u64 = const() {"value":387}
  v143:bool = compare.eq(v102,v142)
  v144:bool = bool.or(v141,v143)
  branch v144 b11(v100,v101,v102,v103,v104,v106,v107,v108) b12(v100,v101,v102,v103,v104,v106,v107,v108)
block b9(v116:mutbuf,v117:mutbuf)
  v134:u64 = const() {"value":67}
  v135:u64 = call(v117,v134) {"function":"f35"}
  ret(v135)
block b10(v125:mutbuf,v126:mutbuf,v129:u64,v132:u64)
  v136:u64 = const() {"value":0}
  v137:u64 = call(v125,v126,v136,v129,v136) {"function":"f17"}
  v138:u64 = call(v125,v126) {"function":"f88"}
  v139:u64 = call(v125,v126,v132,v136) {"function":"f18"}
  ret(v136)
block b11(v145:mutbuf,v146:mutbuf,v147:u64,v148:u64,v149:u64,v151:u64,v152:u64,v153:u64)
  v163:u64 = const() {"value":6}
  v164:u64 = int.add.wrap(v163,v147)
  v165:u64 = const() {"value":386}
  v166:u64 = int.sub.wrap(v164,v165)
  v167:u64 = const() {"value":1}
  v168:bool = compare.ne(v148,v167)
  v169:bool = compare.ne(v151,v167)
  v170:bool = bool.or(v168,v169)
  v171:bool = compare.ne(v153,v166)
  v172:bool = bool.or(v170,v171)
  branch v172 b13(v145,v146) b14(v145,v146,v149,v152,v153)
block b12(v154:mutbuf,v155:mutbuf,v156:u64,v157:u64,v158:u64,v160:u64,v161:u64,v162:u64)
  v205:u64 = const() {"value":3}
  v206:bool = compare.ne(v160,v205)
  branch v206 b16(v154,v155,v156,v157,v158,v161,v206) b15(v154,v155,v156,v157,v158,v161,v162)
block b13(v173:mutbuf,v174:mutbuf)
  v193:u64 = const() {"value":67}
  v194:u64 = call(v174,v193) {"function":"f35"}
  ret(v194)
block b14(v183:mutbuf,v184:mutbuf,v187:u64,v190:u64,v191:u64)
  v195:u64 = call(v184,v187,v191) {"function":"f56"}
  v196:u64 = const() {"value":0}
  v197:u64 = call(v183,v184,v196,v187,v196) {"function":"f17"}
  v198:u64 = call(v183,v184) {"function":"f87"}
  v199:u64 = call(v183,v184,v190,v196) {"function":"f18"}
  v200:u64 = const() {"value":13666632}
  v201:u64 = const() {"value":3}
  v202:u64 = call(v183,v184,v200,v201) {"function":"f45"}
  v203:u64 = const() {"value":1}
  v204:u64 = call(v183,v184,v190,v203) {"function":"f18"}
  ret(v196)
block b15(v207:mutbuf,v208:mutbuf,v209:u64,v210:u64,v211:u64,v214:u64,v215:u64)
  v227:u64 = const() {"value":9}
  v228:bool = compare.ne(v215,v227)
  jump b16(v207,v208,v209,v210,v211,v214,v228)
block b16(v217:mutbuf,v218:mutbuf,v219:u64,v220:u64,v221:u64,v224:u64,v226:bool)
  branch v226 b18(v217,v218,v219,v220,v221,v224,v226) b17(v217,v218,v219,v220,v221,v224)
block b17(v229:mutbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v236:u64)
  v249:u64 = const() {"value":320}
  v250:u64 = call(v230,v249) {"function":"f37"}
  v251:u64 = const() {"value":8}
  v252:bool = compare.ne(v250,v251)
  jump b18(v229,v230,v231,v232,v233,v236,v252)
block b18(v239:mutbuf,v240:mutbuf,v241:u64,v242:u64,v243:u64,v246:u64,v248:bool)
  branch v248 b20(v239,v240,v241,v242,v243,v246,v248) b19(v239,v240,v241,v242,v243,v246)
block b19(v253:mutbuf,v254:mutbuf,v255:u64,v256:u64,v257:u64,v260:u64)
  v273:u64 = const() {"value":336}
  v274:u64 = call(v254,v273) {"function":"f37"}
  v275:u64 = const() {"value":5}
  v276:bool = compare.ne(v274,v275)
  jump b20(v253,v254,v255,v256,v257,v260,v276)
block b20(v263:mutbuf,v264:mutbuf,v265:u64,v266:u64,v267:u64,v270:u64,v272:bool)
  branch v272 b21(v263,v264) b22(v263,v264,v265,v266,v267,v270)
block b21(v277:mutbuf,v278:mutbuf)
  v295:u64 = const() {"value":67}
  v296:u64 = call(v278,v295) {"function":"f35"}
  ret(v296)
block b22(v286:mutbuf,v287:mutbuf,v288:u64,v289:u64,v290:u64,v293:u64)
  v297:u64 = const() {"value":1}
  v298:u64 = call(v287,v297) {"function":"f91"}
  v299:u64 = call(v287,v290) {"function":"f62"}
  v300:u64 = const() {"value":40}
  v301:u64 = call(v287,v300) {"function":"f39"}
  v302:u64 = const() {"value":0}
  v303:bool = compare.ne(v301,v302)
  branch v303 b23(v286,v287) b24(v286,v287,v288,v289,v290,v293)
block b23(v304:mutbuf,v305:mutbuf)
  v322:u64 = const() {"value":0}
  ret(v322)
block b24(v313:mutbuf,v314:mutbuf,v315:u64,v316:u64,v317:u64,v320:u64)
  v323:u64 = const() {"value":383}
  v324:bool = compare.eq(v315,v323)
  branch v324 b25(v313,v314,v316,v317,v320) b26(v313,v314,v315,v316,v317,v320)
block b25(v325:mutbuf,v326:mutbuf,v328:u64,v329:u64,v332:u64)
  v343:u64 = const() {"value":2}
  v344:bool = compare.ne(v328,v343)
  branch v344 b27(v325,v326) b28(v325,v326,v329,v332)
block b26(v334:mutbuf,v335:mutbuf,v336:u64,v337:u64,v338:u64,v341:u64)
  v429:u64 = const() {"value":384}
  v430:bool = compare.ne(v336,v429)
  v431:u64 = const() {"value":1}
  v432:bool = compare.ne(v337,v431)
  v433:bool = bool.or(v430,v432)
  branch v433 b33(v334,v335) b34(v334,v335,v338,v341)
block b27(v345:mutbuf,v346:mutbuf)
  v363:u64 = const() {"value":67}
  v364:u64 = call(v346,v363) {"function":"f35"}
  ret(v364)
block b28(v354:mutbuf,v355:mutbuf,v358:u64,v361:u64)
  v366:u64 = const() {"value":8}
  v367:u64 = const() {"value":569352}
  v368:u64 = call(v355,v367) {"function":"f37"}
  v369:u64 = call(v355,v368) {"function":"f9"}
  v370:bool = compare.ne(v369,v366)
  branch v370 b29(v354,v355) b30(v354,v355,v358,v361,v368)
block b29(v371:mutbuf,v372:mutbuf)
  v391:u64 = const() {"value":67}
  v392:u64 = call(v372,v391) {"function":"f35"}
  ret(v392)
block b30(v381:mutbuf,v382:mutbuf,v385:u64,v388:u64,v390:u64)
  v393:u64 = call(v382,v390) {"function":"f62"}
  v394:u64 = const() {"value":40}
  v395:u64 = call(v382,v394) {"function":"f39"}
  v396:u64 = const() {"value":0}
  v397:bool = compare.ne(v395,v396)
  branch v397 b31(v381,v382) b32(v381,v382,v385,v388,v390)
block b31(v398:mutbuf,v399:mutbuf)
  v418:u64 = const() {"value":0}
  ret(v418)
block b32(v408:mutbuf,v409:mutbuf,v412:u64,v415:u64,v417:u64)
  v419:u64 = const() {"value":7}
  v420:u64 = const() {"value":0}
  v421:u64 = call(v408,v409,v419,v412,v420) {"function":"f17"}
  v422:u64 = const() {"value":6}
  v423:u64 = call(v408,v409,v422,v417,v420) {"function":"f17"}
  v424:u64 = const() {"value":2}
  v425:u64 = const() {"value":1}
  v426:u64 = call(v408,v409,v424,v417,v425) {"function":"f17"}
  v427:u64 = call(v408,v409) {"function":"f84"}
  v428:u64 = call(v409,v417) {"function":"f64"}
  jump b35(v408,v409,v412,v415)
block b33(v434:mutbuf,v435:mutbuf)
  v452:u64 = const() {"value":67}
  v453:u64 = call(v435,v452) {"function":"f35"}
  ret(v453)
block b34(v443:mutbuf,v444:mutbuf,v447:u64,v450:u64)
  v454:u64 = const() {"value":7}
  v455:u64 = const() {"value":0}
  v456:u64 = call(v443,v444,v454,v447,v455) {"function":"f17"}
  v457:u64 = call(v443,v444) {"function":"f85"}
  jump b35(v443,v444,v447,v450)
block b35(v458:mutbuf,v459:mutbuf,v462:u64,v465:u64)
  v467:u64 = const() {"value":312}
  v468:u64 = call(v459,v467) {"function":"f37"}
  v469:u64 = const() {"value":328}
  v470:u64 = call(v459,v469) {"function":"f37"}
  v471:u64 = call(v458,v459,v465,v468,v470) {"function":"f82"}
  v472:u64 = call(v459,v462) {"function":"f64"}
  v473:u64 = const() {"value":0}
  ret(v473)
end
fn f84(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":6269010681449447752}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  v5:u64 = const() {"value":7504155222}
  v6:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v7:u64 = const() {"value":6964615887978496}
  v8:u64 = call(v0,v1,v7,v3) {"function":"f45"}
  v9:u64 = const() {"value":0}
  v10:u64 = const() {"value":6}
  v11:u64 = call(v0,v1,v9,v10) {"function":"f45"}
  v12:u64 = call(v0,v1,v9) {"function":"f73"}
  v13:u64 = const() {"value":2467859357718874}
  v14:u64 = call(v0,v1,v13,v3) {"function":"f45"}
  v15:u64 = const() {"value":4072397282593996800}
  v16:u64 = call(v0,v1,v15,v3) {"function":"f45"}
  v17:u64 = const() {"value":150123199856640}
  v18:u64 = call(v0,v1,v17,v3) {"function":"f45"}
  v19:u64 = const() {"value":9416871510016}
  v20:u64 = call(v0,v1,v19,v3) {"function":"f45"}
  v21:u64 = const() {"value":71815481344}
  v22:u64 = call(v0,v1,v21,v3) {"function":"f45"}
  v23:u64 = const() {"value":47432}
  v24:u64 = call(v0,v1,v23,v3) {"function":"f45"}
  v25:u64 = const() {"value":3125280768}
  v26:u64 = call(v0,v1,v25,v3) {"function":"f45"}
  v27:u64 = const() {"value":484098648834048}
  v28:u64 = call(v0,v1,v27,v3) {"function":"f45"}
  v29:u64 = const() {"value":1002332392066646016}
  v30:u64 = call(v0,v1,v29,v3) {"function":"f45"}
  v31:u64 = const() {"value":13279418244780785664}
  v32:u64 = call(v0,v1,v31,v3) {"function":"f45"}
  v33:u64 = call(v0,v1,v9,v3) {"function":"f45"}
  ret(v9)
end
fn f85(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":67637413381448}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  v5:u64 = const() {"value":70993528832}
  v6:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v7:u64 = const() {"value":2408269904}
  v8:u64 = call(v0,v1,v7,v3) {"function":"f45"}
  v9:u64 = const() {"value":36902226001}
  v10:u64 = call(v0,v1,v9,v3) {"function":"f45"}
  v11:u64 = const() {"value":38327634002}
  v12:u64 = call(v0,v1,v11,v3) {"function":"f45"}
  v13:u64 = const() {"value":1}
  v14:u64 = call(v0,v1,v13) {"function":"f73"}
  v15:u64 = const() {"value":6485183463560610120}
  v16:u64 = call(v0,v1,v15,v3) {"function":"f45"}
  v17:u64 = const() {"value":7386781785}
  v18:u64 = call(v0,v1,v17,v3) {"function":"f45"}
  v19:u64 = const() {"value":44981192491008}
  v20:u64 = call(v0,v1,v19,v3) {"function":"f45"}
  v21:u64 = const() {"value":12077056}
  v22:u64 = call(v0,v1,v21,v3) {"function":"f45"}
  v23:u64 = const() {"value":795776909312}
  v24:u64 = call(v0,v1,v23,v3) {"function":"f45"}
  v25:u64 = const() {"value":52433510505381888}
  v26:u64 = call(v0,v1,v25,v3) {"function":"f45"}
  v27:u64 = const() {"value":5260204364768739328}
  v28:u64 = call(v0,v1,v27,v3) {"function":"f45"}
  v29:u64 = const() {"value":184}
  v30:u64 = call(v0,v1,v29,v3) {"function":"f45"}
  v31:u64 = const() {"value":0}
  v32:u64 = call(v0,v1,v31,v13) {"function":"f45"}
  ret(v31)
end
fn f86(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1219491749199169621}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  v5:u64 = const() {"value":18444700671211995136}
  v6:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v7:u64 = const() {"value":18446735919903473663}
  v8:u64 = call(v0,v1,v7,v3) {"function":"f45"}
  v9:u64 = const() {"value":18722551954229503}
  v10:u64 = call(v0,v1,v9,v3) {"function":"f45"}
  v11:u64 = const() {"value":18152868544512}
  v12:u64 = call(v0,v1,v11,v3) {"function":"f45"}
  v13:u64 = const() {"value":18446744007230441472}
  v14:u64 = call(v0,v1,v13,v3) {"function":"f45"}
  v15:u64 = const() {"value":5188146770743036744}
  v16:u64 = call(v0,v1,v15,v3) {"function":"f45"}
  v17:u64 = const() {"value":23690477445}
  v18:u64 = call(v0,v1,v17,v3) {"function":"f45"}
  v19:u64 = const() {"value":1}
  v20:u64 = call(v0,v1,v19) {"function":"f73"}
  v21:u64 = const() {"value":72057593916132168}
  v22:u64 = const() {"value":7}
  v23:u64 = call(v0,v1,v21,v22) {"function":"f45"}
  v24:u64 = call(v0,v1,v19) {"function":"f73"}
  v25:u64 = const() {"value":5260204364509055816}
  v26:u64 = call(v0,v1,v25,v3) {"function":"f45"}
  v27:u64 = const() {"value":12603886507149264265}
  v28:u64 = call(v0,v1,v27,v3) {"function":"f45"}
  v29:u64 = const() {"value":840907620351}
  v30:u64 = const() {"value":5}
  v31:u64 = call(v0,v1,v29,v30) {"function":"f45"}
  v32:u64 = const() {"value":0}
  ret(v32)
end
fn f87(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":2770518181192}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  v5:u64 = const() {"value":2410727697223424}
  v6:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v7:u64 = const() {"value":552092565504}
  v8:u64 = call(v0,v1,v7,v3) {"function":"f45"}
  v9:u64 = const() {"value":0}
  v10:u64 = const() {"value":1}
  v11:u64 = call(v0,v1,v9,v10) {"function":"f45"}
  ret(v9)
end
fn f88(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":13118915981705512264}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  v5:u64 = const() {"value":192}
  v6:u64 = const() {"value":1}
  v7:u64 = call(v0,v1,v5,v6) {"function":"f45"}
  v8:u64 = const() {"value":0}
  ret(v8)
end
fn f89(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":1}
  v6:bool = compare.eq(v3,v5)
  branch v6 b1(v0,v1,v2,v4) b2(v0,v1,v2)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v11:u64)
  v17:u64 = call(v11) {"function":"f97"}
  v18:u64 = call(v9) {"function":"f97"}
  v19:bool = compare.ne(v17,v18)
  branch v19 b3(v7,v8,v9) b5(v7,v8,v9)
block b2(v12:mutbuf,v13:mutbuf,v14:u64)
  v46:u64 = call(v12,v13,v14) {"function":"f19"}
  v47:u64 = const() {"value":0}
  ret(v47)
block b3(v20:mutbuf,v21:mutbuf,v22:u64)
  v30:u64 = const() {"value":3112728050828616}
  v31:u64 = const() {"value":7}
  v32:u64 = call(v20,v21,v30,v31) {"function":"f45"}
  jump b5(v20,v21,v22)
block b5(v33:mutbuf,v34:mutbuf,v35:u64)
  v38:u64 = const() {"value":12683592}
  v39:u64 = const() {"value":3}
  v40:u64 = call(v33,v34,v38,v39) {"function":"f45"}
  v41:u64 = call(v33,v34,v35) {"function":"f19"}
  v42:u64 = const() {"value":3112727967447368}
  v43:u64 = const() {"value":7}
  v44:u64 = call(v33,v34,v42,v43) {"function":"f45"}
  v45:u64 = const() {"value":0}
  ret(v45)
end
fn f90(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v1,v3) {"function":"f39"}
  v5:u64 = const() {"value":40}
  v6:u64 = call(v1,v5) {"function":"f39"}
  jump b1(v0,v1,v2,v4,v6)
block b1(v7:readbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":41}
  v13:bool = compare.ne(v10,v12)
  v14:u64 = const() {"value":0}
  v15:bool = compare.eq(v11,v14)
  v16:bool = bool.and(v13,v15)
  branch v16 b2(v7,v8,v9,v10) b3(v7,v8,v9)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64)
  v27:u64 = const() {"value":1}
  v28:u64 = const() {"value":377}
  v29:bool = compare.ne(v20,v28)
  branch v29 b4(v17,v18,v19,v20) b8(v17,v18,v19,v27)
block b3(v22:readbuf,v23:mutbuf,v24:u64)
  v138:u64 = const() {"value":41}
  v139:u64 = call(v22,v23,v138) {"function":"f27"}
  ret(v24)
block b4(v30:readbuf,v31:mutbuf,v32:u64,v33:u64)
  v42:u64 = const() {"value":305}
  v43:bool = compare.lt(v33,v42)
  v44:u64 = const() {"value":307}
  v45:bool = compare.gt(v33,v44)
  v46:bool = bool.or(v43,v45)
  branch v46 b6(v30,v31) b7(v30,v31,v32,v33)
block b6(v47:readbuf,v48:mutbuf)
  v59:u64 = const() {"value":65}
  v60:u64 = call(v48,v59) {"function":"f35"}
  ret(v60)
block b7(v53:readbuf,v54:mutbuf,v55:u64,v56:u64)
  v61:u64 = const() {"value":2}
  v62:u64 = const() {"value":305}
  v63:u64 = int.sub.wrap(v56,v62)
  v64:u64 = int.shl.checked(v61,v63)
  jump b8(v53,v54,v55,v64)
block b8(v65:readbuf,v66:mutbuf,v67:u64,v70:u64)
  v71:u64 = bit.and(v67,v70)
  v72:u64 = const() {"value":0}
  v73:bool = compare.ne(v71,v72)
  branch v73 b9(v65,v66) b10(v65,v66,v67,v70)
block b9(v74:readbuf,v75:mutbuf)
  v86:u64 = const() {"value":65}
  v87:u64 = call(v75,v86) {"function":"f35"}
  ret(v87)
block b10(v80:readbuf,v81:mutbuf,v82:u64,v85:u64)
  v88:u64 = bit.or(v82,v85)
  v89:u64 = const() {"value":1}
  v90:u64 = call(v81,v89) {"function":"f44"}
  v91:u64 = call(v80,v81) {"function":"f30"}
  v92:u64 = const() {"value":8}
  v93:u64 = call(v81,v92) {"function":"f39"}
  v94:u64 = const() {"value":41}
  v95:bool = compare.ne(v93,v94)
  branch v95 b11(v80,v81,v88) b15(v80,v81,v88)
block b11(v96:readbuf,v97:mutbuf,v98:u64)
  v108:u64 = const() {"value":44}
  v109:u64 = call(v96,v97,v108) {"function":"f27"}
  v110:u64 = const() {"value":8}
  v111:u64 = call(v97,v110) {"function":"f39"}
  v112:u64 = const() {"value":41}
  v113:bool = compare.eq(v111,v112)
  branch v113 b13(v96,v97) b15(v96,v97,v98)
block b13(v114:readbuf,v115:mutbuf)
  v126:u64 = const() {"value":65}
  v127:u64 = call(v115,v126) {"function":"f35"}
  ret(v127)
block b15(v128:readbuf,v129:mutbuf,v130:u64)
  v134:u64 = const() {"value":8}
  v135:u64 = call(v129,v134) {"function":"f39"}
  v136:u64 = const() {"value":40}
  v137:u64 = call(v129,v136) {"function":"f39"}
  jump b1(v128,v129,v130,v135,v137)
end
fn f91(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v4:usize = const() {"value":72}
  v5:u8 = buffer.load(v0,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":320}
  v8:u64 = int.mul.wrap(v6,v7)
  v9:u64 = int.add.wrap(v2,v8)
  v10:u64 = const() {"value":176}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = call(v0,v11) {"function":"f37"}
  v13:u64 = bit.and(v12,v1)
  v14:bool = compare.ne(v13,v1)
  branch v14 b1(v0) b2(v0)
block b1(v15:mutbuf)
  v21:u64 = const() {"value":65}
  v22:u64 = call(v15,v21) {"function":"f35"}
  ret(v22)
block b2(v18:mutbuf)
  v23:u64 = const() {"value":0}
  ret(v23)
end
fn f92(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":336}
  v2:bool = compare.ge(v0,v1)
  v3:u64 = const() {"value":351}
  v4:bool = compare.le(v0,v3)
  v5:bool = bool.and(v2,v4)
  branch v5 b1(v0) b2(v0)
block b1(v6:u64)
  v8:u64 = const() {"value":36507222016}
  v9:u64 = const() {"value":336}
  v10:u64 = int.sub.wrap(v6,v9)
  v11:u64 = const() {"value":4}
  v12:u64 = int.mul.wrap(v10,v11)
  v13:u64 = int.shr.checked(v8,v12)
  v14:u64 = const() {"value":15}
  v15:u64 = bit.and(v13,v14)
  ret(v15)
block b2(v7:u64)
  v16:u64 = const() {"value":352}
  v17:bool = compare.ge(v7,v16)
  v18:u64 = const() {"value":367}
  v19:bool = compare.le(v7,v18)
  v20:bool = bool.and(v17,v19)
  branch v20 b3(v7) b4(v7)
block b3(v21:u64)
  v23:u64 = const() {"value":9836011179901321216}
  v24:u64 = const() {"value":352}
  v25:u64 = int.sub.wrap(v21,v24)
  v26:u64 = const() {"value":4}
  v27:u64 = int.mul.wrap(v25,v26)
  v28:u64 = int.shr.checked(v23,v27)
  v29:u64 = const() {"value":15}
  v30:u64 = bit.and(v28,v29)
  ret(v30)
block b4(v22:u64)
  v31:u64 = const() {"value":368}
  v32:bool = compare.ge(v22,v31)
  v33:u64 = const() {"value":383}
  v34:bool = compare.le(v22,v33)
  v35:bool = bool.and(v32,v34)
  branch v35 b5(v22) b6(v22)
block b5(v36:u64)
  v38:u64 = const() {"value":1157452592040569928}
  v39:u64 = const() {"value":368}
  v40:u64 = int.sub.wrap(v36,v39)
  v41:u64 = const() {"value":4}
  v42:u64 = int.mul.wrap(v40,v41)
  v43:u64 = int.shr.checked(v38,v42)
  v44:u64 = const() {"value":15}
  v45:u64 = bit.and(v43,v44)
  ret(v45)
block b6(v37:u64)
  v46:u64 = const() {"value":384}
  v47:bool = compare.ge(v37,v46)
  v48:u64 = const() {"value":399}
  v49:bool = compare.le(v37,v48)
  v50:bool = bool.and(v47,v49)
  branch v50 b7(v37) b8(v37)
block b7(v51:u64)
  v53:u64 = const() {"value":12249790986447792641}
  v54:u64 = const() {"value":384}
  v55:u64 = int.sub.wrap(v51,v54)
  v56:u64 = const() {"value":4}
  v57:u64 = int.mul.wrap(v55,v56)
  v58:u64 = int.shr.checked(v53,v57)
  v59:u64 = const() {"value":15}
  v60:u64 = bit.and(v58,v59)
  ret(v60)
block b8(v52:u64)
  v61:u64 = const() {"value":400}
  v62:bool = compare.ge(v52,v61)
  v63:u64 = const() {"value":401}
  v64:bool = compare.le(v52,v63)
  v65:bool = bool.and(v62,v64)
  branch v65 b9(v52) b10()
block b9(v66:u64)
  v68:u64 = const() {"value":204}
  v69:u64 = const() {"value":400}
  v70:u64 = int.sub.wrap(v66,v69)
  v71:u64 = const() {"value":4}
  v72:u64 = int.mul.wrap(v70,v71)
  v73:u64 = int.shr.checked(v68,v72)
  v74:u64 = const() {"value":15}
  v75:u64 = bit.and(v73,v74)
  ret(v75)
block b10()
  v76:u64 = const() {"value":0}
  ret(v76)
end
fn f93(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v4:usize = const() {"value":72}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":320}
  v8:u64 = int.mul.wrap(v6,v7)
  v9:u64 = int.add.wrap(v2,v8)
  v10:u64 = const() {"value":0}
  jump b1(v0,v1,v9,v10,v10)
block b1(v11:readbuf,v12:mutbuf,v13:u64,v14:u64,v15:u64)
  v17:u64 = const() {"value":8}
  v18:u64 = call(v12,v17) {"function":"f39"}
  v19:u64 = const() {"value":41}
  v20:bool = compare.ne(v18,v19)
  branch v20 b2(v11,v12,v13,v14,v15) b3(v11,v12,v13,v14,v15,v20)
block b2(v21:readbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64)
  v35:u64 = const() {"value":40}
  v36:u64 = call(v22,v35) {"function":"f39"}
  v37:u64 = const() {"value":0}
  v38:bool = compare.eq(v36,v37)
  jump b3(v21,v22,v23,v24,v25,v38)
block b3(v28:readbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64,v34:bool)
  branch v34 b4(v28,v29,v30,v31,v32) b5(v28,v29,v30,v31,v32)
block b4(v39:readbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64)
  v51:u64 = call(v40) {"function":"tuple_limit"}
  v52:bool = compare.ge(v42,v51)
  branch v52 b6(v39,v40) b7(v39,v40,v41,v42,v43)
block b5(v45:readbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64)
  v164:u64 = const() {"value":41}
  v165:u64 = call(v45,v46,v164) {"function":"f27"}
  v167:usize = const() {"value":48}
  v168:u8 = buffer.load(v46,v167)
  v169:u64 = int.cast(v168) {"mode":"wrap"}
  v170:u64 = const() {"value":0}
  v171:bool = compare.eq(v169,v170)
  branch v171 b18(v45,v46,v47,v48,v49) b20(v45,v46,v48,v49)
block b6(v53:readbuf,v54:mutbuf)
  v65:u64 = const() {"value":3}
  v66:u64 = call(v54,v65) {"function":"f35"}
  ret(v66)
block b7(v59:readbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v67:u64 = call(v59,v60) {"function":"f10"}
  v68:u64 = call(v67) {"function":"f98"}
  v69:u64 = const() {"value":1}
  v70:bool = compare.ne(v68,v69)
  v71:u64 = call(v67) {"function":"f66"}
  v72:bool = compare.ne(v71,v69)
  v73:bool = bool.and(v70,v72)
  branch v73 b8(v59,v60) b9(v59,v60,v61,v62,v63,v67)
block b8(v74:readbuf,v75:mutbuf)
  v86:u64 = const() {"value":3}
  v87:u64 = call(v75,v86) {"function":"f35"}
  ret(v87)
block b9(v80:readbuf,v81:mutbuf,v82:u64,v83:u64,v84:u64,v85:u64)
  v88:u64 = const() {"value":0}
  v89:bool = compare.eq(v83,v88)
  v90:u64 = select(v89,v85,v84)
  v92:usize = const() {"value":48}
  v93:u8 = buffer.load(v81,v92)
  v94:u64 = int.cast(v93) {"mode":"wrap"}
  v95:bool = compare.eq(v94,v88)
  branch v95 b10(v80,v81,v82,v83,v90,v85) b12(v80,v81,v82,v83,v90)
block b10(v96:readbuf,v97:mutbuf,v98:u64,v99:u64,v100:u64,v101:u64)
  v108:u64 = const() {"value":192}
  v109:u64 = int.add.wrap(v98,v108)
  v110:u64 = const() {"value":8}
  v111:u64 = int.mul.wrap(v99,v110)
  v112:u64 = int.add.wrap(v109,v111)
  v113:u64 = call(v97,v112,v101) {"function":"f36"}
  jump b12(v96,v97,v98,v99,v100)
block b12(v114:readbuf,v115:mutbuf,v116:u64,v117:u64,v118:u64)
  v120:u64 = const() {"value":1}
  v121:u64 = int.add.wrap(v117,v120)
  v122:u64 = const() {"value":8}
  v123:u64 = call(v115,v122) {"function":"f39"}
  v124:u64 = const() {"value":41}
  v125:bool = compare.ne(v123,v124)
  branch v125 b13(v114,v115,v116,v121,v118) b1(v114,v115,v116,v121,v118)
block b13(v126:readbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64)
  v138:u64 = const() {"value":44}
  v139:u64 = call(v126,v127,v138) {"function":"f27"}
  v140:u64 = const() {"value":8}
  v141:u64 = call(v127,v140) {"function":"f39"}
  v142:u64 = const() {"value":41}
  v143:bool = compare.eq(v141,v142)
  branch v143 b15(v126,v127) b1(v126,v127,v128,v129,v130)
block b15(v144:readbuf,v145:mutbuf)
  v156:u64 = const() {"value":3}
  v157:u64 = call(v145,v156) {"function":"f35"}
  ret(v157)
block b18(v172:readbuf,v173:mutbuf,v174:u64,v175:u64,v176:u64)
  scalar_guard:u64 = call(v173,v174,v175) {"function":"six_scalar"}
  v184:u64 = const() {"value":184}
  v185:u64 = int.add.wrap(v174,v184)
  v186:u64 = call(v173,v185,v175) {"function":"f36"}
  jump b20(v172,v173,v175,v176)
block b20(v187:readbuf,v188:mutbuf,v190:u64,v191:u64)
  v193:u64 = call(v188,v190) {"function":"f44"}
  ret(v191)
end
fn f94(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v5:usize = const() {"value":72}
  v6:u8 = buffer.load(v2,v5)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:u64 = const() {"value":320}
  v9:u64 = int.mul.wrap(v7,v8)
  v10:u64 = int.add.wrap(v3,v9)
  v11:u64 = const() {"value":0}
  v12:u64 = const() {"value":40}
  v13:u64 = call(v0,v2,v12) {"function":"f27"}
  jump b1(v0,v1,v2,v10,v11)
block b1(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64,v18:u64)
  v21:u64 = const() {"value":8}
  v22:u64 = call(v16,v21) {"function":"f39"}
  v23:u64 = const() {"value":41}
  v24:bool = compare.ne(v22,v23)
  branch v24 b2(v14,v15,v16,v17,v18) b3(v14,v15,v16,v17,v18,v24)
block b2(v25:readbuf,v26:mutbuf,v27:mutbuf,v28:u64,v29:u64)
  v41:u64 = const() {"value":40}
  v42:u64 = call(v27,v41) {"function":"f39"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  jump b3(v25,v26,v27,v28,v29,v44)
block b3(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v40:bool)
  branch v40 b4(v33,v34,v35,v36,v37) b5(v33,v34,v35,v36,v37)
block b4(v45:readbuf,v46:mutbuf,v47:mutbuf,v48:u64,v49:u64)
  v59:u64 = const() {"value":184}
  v60:u64 = int.add.wrap(v48,v59)
  v61:u64 = call(v47,v60) {"function":"f37"}
  v62:bool = compare.ge(v49,v61)
  branch v62 b6(v45,v46,v47) b7(v45,v46,v47,v48,v49)
block b5(v52:readbuf,v53:mutbuf,v54:mutbuf,v55:u64,v56:u64)
  v309:u64 = const() {"value":41}
  v310:u64 = call(v52,v54,v309) {"function":"f27"}
  v311:u64 = const() {"value":184}
  v312:u64 = int.add.wrap(v55,v311)
  v313:u64 = call(v54,v312) {"function":"f37"}
  v314:bool = compare.ne(v56,v313)
  branch v314 b29(v52,v53,v54) b30(v52,v53,v54,v55,v56)
block b6(v63:readbuf,v64:mutbuf,v65:mutbuf)
  v77:u64 = const() {"value":13}
  v78:u64 = call(v65,v77) {"function":"f35"}
  ret(v78)
block b7(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64)
  v79:u64 = const() {"value":256}
  v80:u64 = call(v70,v72,v79) {"function":"f27"}
  v81:u64 = call(v72,v80) {"function":"f9"}
  v82:u64 = const() {"value":192}
  v83:u64 = int.add.wrap(v73,v82)
  v84:u64 = const() {"value":8}
  v85:u64 = int.mul.wrap(v74,v84)
  v86:u64 = int.add.wrap(v83,v85)
  v87:u64 = call(v72,v86) {"function":"f37"}
  v88:bool = compare.ne(v81,v87)
  branch v88 b8(v70,v71,v72) b9(v70,v71,v72,v73,v74,v80,v81)
block b8(v89:readbuf,v90:mutbuf,v91:mutbuf)
  v103:u64 = const() {"value":13}
  v104:u64 = call(v91,v103) {"function":"f35"}
  ret(v104)
block b9(v96:readbuf,v97:mutbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64,v102:u64)
  v105:u64 = call(v102) {"function":"f67"}
  v106:u64 = const() {"value":1}
  v107:bool = compare.eq(v105,v106)
  branch v107 b10(v96,v97,v98,v99,v100,v101,v102) b12(v96,v97,v98,v99,v100,v101,v102)
block b10(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64)
  v122:u64 = call(v110,v113) {"function":"f62"}
  jump b12(v108,v109,v110,v111,v112,v113,v114)
block b12(v123:readbuf,v124:mutbuf,v125:mutbuf,v126:u64,v127:u64,v128:u64,v129:u64)
  v130:u64 = const() {"value":6}
  v131:bool = compare.eq(v129,v130)
  v132:u64 = const() {"value":7}
  v133:bool = compare.eq(v129,v132)
  v134:bool = bool.or(v131,v133)
  branch v134 b13(v123,v124,v125,v126,v127,v128,v129) b15(v123,v124,v125,v126,v127,v128,v129)
block b13(v135:readbuf,v136:mutbuf,v137:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64)
  v149:u64 = const() {"value":272}
  v150:u64 = int.add.wrap(v138,v149)
  v151:u64 = const() {"value":8}
  v152:u64 = int.mul.wrap(v139,v151)
  v153:u64 = int.add.wrap(v150,v152)
  v154:u64 = call(v137,v153) {"function":"f37"}
  v155:u64 = call(v137,v140,v154) {"function":"f104"}
  jump b15(v135,v136,v137,v138,v139,v140,v141)
block b15(v156:readbuf,v157:mutbuf,v158:mutbuf,v159:u64,v160:u64,v161:u64,v162:u64)
  v163:u64 = const() {"value":1216}
  v164:u64 = const() {"value":8}
  v165:u64 = int.mul.wrap(v160,v164)
  v166:u64 = int.add.wrap(v163,v165)
  v167:u64 = call(v158,v166,v161) {"function":"f36"}
  v168:u64 = const() {"value":256}
  v169:u64 = call(v158,v168) {"function":"f37"}
  v170:u64 = const() {"value":0}
  v171:bool = compare.ne(v169,v170)
  branch v171 b16(v156,v157,v158,v159,v160,v161) b17(v156,v157,v158,v159,v160,v161,v162)
block b16(v172:readbuf,v173:mutbuf,v174:mutbuf,v175:u64,v176:u64,v177:u64)
  v186:u64 = call(v176) {"function":"result_prefix"}
  v187:u64 = const() {"value":16}
  v188:u64 = int.mul.wrap(v176,v187)
  v189:u64 = int.add.wrap(v186,v188)
  v190:u64 = call(v174,v189) {"function":"f37"}
  v191:bool = compare.ne(v177,v190)
  branch v191 b18(v172,v173,v174) b23(v172,v173,v174,v175,v176)
block b17(v179:readbuf,v180:mutbuf,v181:mutbuf,v182:u64,v183:u64,v184:u64,v185:u64)
  v208:u64 = const() {"value":0}
  v209:u64 = call(v180,v181,v208,v184,v208) {"function":"f17"}
  v210:u64 = const() {"value":139}
  v211:u64 = const() {"value":2}
  v212:u64 = const() {"value":5}
  v213:u64 = const() {"value":18446744073709551608}
  v214:u64 = call(v180,v181,v210,v211,v212,v213) {"function":"f20"}
  v215:u64 = const() {"value":137}
  v216:u64 = const() {"value":16}
  v217:u64 = int.mul.wrap(v183,v216)
  v218:u64 = call(v180,v181,v215,v208,v211,v217) {"function":"f20"}
  v219:u64 = call(v185) {"function":"f66"}
  v220:u64 = const() {"value":1}
  v221:bool = compare.eq(v219,v220)
  branch v221 b20(v179,v180,v181,v182,v183,v184) b23(v179,v180,v181,v182,v183)
block b18(v192:readbuf,v193:mutbuf,v194:mutbuf)
  v206:u64 = const() {"value":59}
  v207:u64 = call(v194,v206) {"function":"f35"}
  ret(v207)
block b20(v222:readbuf,v223:mutbuf,v224:mutbuf,v225:u64,v226:u64,v227:u64)
  v236:u64 = const() {"value":0}
  v237:u64 = const() {"value":1}
  v238:u64 = call(v223,v224,v236,v227,v237) {"function":"f17"}
  v239:u64 = const() {"value":137}
  v240:u64 = const() {"value":2}
  v241:u64 = const() {"value":16}
  v242:u64 = int.mul.wrap(v226,v241)
  v243:u64 = const() {"value":8}
  v244:u64 = int.add.wrap(v242,v243)
  v245:u64 = call(v223,v224,v239,v236,v240,v244) {"function":"f20"}
  jump b23(v222,v223,v224,v225,v226)
block b23(v253:readbuf,v254:mutbuf,v255:mutbuf,v256:u64,v257:u64)
  v260:u64 = const() {"value":1}
  v261:u64 = int.add.wrap(v257,v260)
  v262:u64 = const() {"value":8}
  v263:u64 = call(v255,v262) {"function":"f39"}
  v264:u64 = const() {"value":41}
  v265:bool = compare.ne(v263,v264)
  branch v265 b24(v253,v254,v255,v256,v261) b1(v253,v254,v255,v256,v261)
block b24(v266:readbuf,v267:mutbuf,v268:mutbuf,v269:u64,v270:u64)
  v280:u64 = const() {"value":44}
  v281:u64 = call(v266,v268,v280) {"function":"f27"}
  v282:u64 = const() {"value":8}
  v283:u64 = call(v268,v282) {"function":"f39"}
  v284:u64 = const() {"value":41}
  v285:bool = compare.eq(v283,v284)
  branch v285 b26(v266,v267,v268) b1(v266,v267,v268,v269,v270)
block b26(v286:readbuf,v287:mutbuf,v288:mutbuf)
  v300:u64 = const() {"value":13}
  v301:u64 = call(v288,v300) {"function":"f35"}
  ret(v301)
block b29(v315:readbuf,v316:mutbuf,v317:mutbuf)
  v329:u64 = const() {"value":13}
  v330:u64 = call(v317,v329) {"function":"f35"}
  ret(v330)
block b30(v322:readbuf,v323:mutbuf,v324:mutbuf,v325:u64,v326:u64)
  v331:u64 = const() {"value":0}
  jump b31(v322,v323,v324,v325,v326,v331)
block b31(v332:readbuf,v333:mutbuf,v334:mutbuf,v335:u64,v336:u64,v339:u64)
  v340:bool = compare.lt(v339,v336)
  branch v340 b32(v332,v333,v334,v335,v336,v339) b33(v332,v333,v334,v336)
block b32(v341:readbuf,v342:mutbuf,v343:mutbuf,v344:u64,v345:u64,v348:u64)
  v357:u64 = const() {"value":1216}
  v358:u64 = const() {"value":8}
  v359:u64 = int.mul.wrap(v348,v358)
  v360:u64 = int.add.wrap(v357,v359)
  v361:u64 = call(v343,v360) {"function":"f37"}
  v362:u64 = const() {"value":192}
  v363:u64 = int.add.wrap(v344,v362)
  v364:u64 = int.add.wrap(v363,v359)
  v365:u64 = call(v343,v364) {"function":"f37"}
  v366:u64 = call(v343,v361,v365) {"function":"f105"}
  v367:u64 = const() {"value":1}
  v368:u64 = int.add.wrap(v348,v367)
  jump b31(v341,v342,v343,v344,v345,v368)
block b33(v349:readbuf,v350:mutbuf,v351:mutbuf,v353:u64)
  v369:u64 = call(v351) {"function":"f57"}
  v370:u64 = const() {"value":3}
  v371:u64 = int.add.wrap(v370,v353)
  v372:u64 = call(v351,v371) {"function":"f44"}
  v373:u64 = const() {"value":256}
  v374:u64 = call(v351,v373) {"function":"f37"}
  v375:u64 = const() {"value":0}
  v376:bool = compare.eq(v374,v375)
  branch v376 b34(v349,v350,v351) b36(v349,v350,v351)
block b34(v377:readbuf,v378:mutbuf,v379:mutbuf)
  v393:u64 = const() {"value":201}
  v394:u64 = call(v378,v379,v393) {"function":"f25"}
  v395:u64 = const() {"value":195}
  v396:u64 = call(v378,v379,v395) {"function":"f25"}
  jump b36(v377,v378,v379)
block b36(v397:readbuf,v398:mutbuf,v399:mutbuf)
  v405:u64 = const() {"value":0}
  ret(v405)
end
fn f95(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":40}
  v4:u64 = call(v1,v3) {"function":"f39"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v2)
block b1(v7:mutbuf,v8:mutbuf)
  v13:u64 = const() {"value":0}
  ret(v13)
block b2(v10:mutbuf,v11:mutbuf,v12:u64)
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":320}
  v16:u64 = int.mul.wrap(v12,v15)
  v17:u64 = int.add.wrap(v14,v16)
  v18:u64 = const() {"value":288}
  v19:u64 = call(v11,v18) {"function":"f37"}
  v20:u64 = const() {"value":0}
  v22:usize = const() {"value":48}
  v23:u8 = buffer.load(v11,v22)
  v24:u64 = int.cast(v23) {"mode":"wrap"}
  v25:bool = compare.gt(v24,v20)
  branch v25 b3(v10,v11,v17,v19,v20) b8(v10,v11,v17,v19,v20)
block b3(v26:mutbuf,v27:mutbuf,v29:u64,v30:u64,v31:u64)
  v42:u64 = const() {"value":184}
  v43:u64 = int.add.wrap(v29,v42)
  v44:u64 = call(v27,v43) {"function":"f37"}
  v45:bool = compare.ne(v30,v44)
  branch v45 b5(v26,v27) b8(v26,v27,v29,v30,v31)
block b5(v46:mutbuf,v47:mutbuf)
  v62:u64 = const() {"value":24}
  v63:u64 = call(v47,v62) {"function":"f35"}
  ret(v63)
block b8(v72:mutbuf,v73:mutbuf,v75:u64,v76:u64,v77:u64)
  v80:bool = compare.lt(v77,v76)
  branch v80 b9(v72,v73,v75,v76,v77) b10(v72,v73)
block b9(v81:mutbuf,v82:mutbuf,v84:u64,v85:u64,v86:u64)
  v97:u64 = call(v86) {"function":"result_prefix"}
  v98:u64 = const() {"value":16}
  v99:u64 = int.mul.wrap(v86,v98)
  v100:u64 = int.add.wrap(v97,v99)
  v101:u64 = call(v82,v100) {"function":"f37"}
  width:u64 = const() {"value":8}
  v102:u64 = int.add.wrap(v97,width)
  v103:u64 = int.add.wrap(v102,v99)
  v104:u64 = call(v82,v103) {"function":"f37"}
  v105:u64 = call(v104) {"function":"f98"}
  v106:u64 = const() {"value":1}
  v107:bool = compare.ne(v105,v106)
  v108:u64 = call(v104) {"function":"f66"}
  v109:bool = compare.ne(v108,v106)
  v110:bool = bool.and(v107,v109)
  branch v110 b11(v81,v82) b12(v81,v82,v84,v85,v86,v101,v104)
block b10(v89:mutbuf,v90:mutbuf)
  v348:u64 = const() {"value":0}
  ret(v348)
block b11(v111:mutbuf,v112:mutbuf)
  v127:u64 = const() {"value":24}
  v128:u64 = call(v112,v127) {"function":"f35"}
  ret(v128)
block b12(v119:mutbuf,v120:mutbuf,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64)
  v130:usize = const() {"value":48}
  v131:u8 = buffer.load(v120,v130)
  v132:u64 = int.cast(v131) {"mode":"wrap"}
  v133:u64 = const() {"value":0}
  v134:bool = compare.gt(v132,v133)
  branch v134 b13(v119,v120,v122,v123,v124,v125,v126) b17(v119,v120,v122,v123,v124,v125,v126)
block b13(v135:mutbuf,v136:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64)
  v151:u64 = const() {"value":192}
  v152:u64 = int.add.wrap(v138,v151)
  v153:u64 = const() {"value":8}
  v154:u64 = int.mul.wrap(v140,v153)
  v155:u64 = int.add.wrap(v152,v154)
  v156:u64 = call(v136,v155) {"function":"f37"}
  v157:bool = compare.ne(v142,v156)
  branch v157 b15(v135,v136) b17(v135,v136,v138,v139,v140,v141,v142)
block b15(v158:mutbuf,v159:mutbuf)
  v174:u64 = const() {"value":24}
  v175:u64 = call(v159,v174) {"function":"f35"}
  ret(v175)
block b17(v176:mutbuf,v177:mutbuf,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64)
  v184:u64 = call(v177,v182,v183) {"function":"f8"}
  v185:u64 = const() {"value":40}
  v186:u64 = call(v177,v185) {"function":"f39"}
  v187:u64 = const() {"value":0}
  v188:bool = compare.ne(v186,v187)
  branch v188 b18(v176,v177) b19(v176,v177,v179,v180,v181,v182,v183)
block b18(v189:mutbuf,v190:mutbuf)
  v205:u64 = const() {"value":0}
  ret(v205)
block b19(v197:mutbuf,v198:mutbuf,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64)
  v206:u64 = call(v204) {"function":"f67"}
  v207:u64 = const() {"value":1}
  v208:bool = compare.eq(v206,v207)
  branch v208 b20(v197,v198,v200,v201,v202,v203,v204) b22(v197,v198,v200,v201,v202,v203,v204)
block b20(v209:mutbuf,v210:mutbuf,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64)
  v225:u64 = call(v210,v215) {"function":"f63"}
  jump b22(v209,v210,v212,v213,v214,v215,v216)
block b22(v226:mutbuf,v227:mutbuf,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64)
  v234:u64 = const() {"value":6}
  v235:bool = compare.eq(v233,v234)
  v236:u64 = const() {"value":7}
  v237:bool = compare.eq(v233,v236)
  v238:bool = bool.or(v235,v237)
  branch v238 b23(v226,v227,v229,v230,v231,v232,v233) b25(v226,v227,v229,v230,v231,v232,v233)
block b23(v239:mutbuf,v240:mutbuf,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64)
  v255:u64 = call(v240,v242,v244,v245,v246) {"function":"f106"}
  jump b25(v239,v240,v242,v243,v244,v245,v246)
block b25(v256:mutbuf,v257:mutbuf,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64)
  v264:u64 = const() {"value":256}
  v265:u64 = call(v257,v264) {"function":"f37"}
  v266:u64 = const() {"value":0}
  v267:bool = compare.eq(v265,v266)
  branch v267 b26(v256,v257,v259,v260,v261,v262,v263) b31(v256,v257,v259,v260,v261)
block b26(v268:mutbuf,v269:mutbuf,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64)
  v284:u64 = const() {"value":139}
  v285:u64 = const() {"value":0}
  v286:u64 = const() {"value":5}
  v287:u64 = call(v269) {"function":"f15"}
  v288:u64 = int.sub.wrap(v285,v287)
  v289:u64 = call(v269) {"function":"result_stack"}
  v290:u64 = int.add.wrap(v288,v289)
  v291:u64 = const() {"value":16}
  v292:u64 = int.mul.wrap(v273,v291)
  v293:u64 = int.add.wrap(v290,v292)
  v294:u64 = call(v268,v269,v284,v285,v286,v293) {"function":"f20"}
  v295:u64 = call(v268,v269,v274,v285) {"function":"f18"}
  v296:u64 = call(v275) {"function":"f66"}
  v297:u64 = const() {"value":1}
  v298:bool = compare.eq(v296,v297)
  branch v298 b28(v268,v269,v271,v272,v273,v274) b31(v268,v269,v271,v272,v273)
block b28(v299:mutbuf,v300:mutbuf,v302:u64,v303:u64,v304:u64,v305:u64)
  v315:u64 = const() {"value":139}
  v316:u64 = const() {"value":0}
  v317:u64 = const() {"value":5}
  v318:u64 = call(v300) {"function":"f15"}
  v319:u64 = int.sub.wrap(v316,v318)
  v320:u64 = call(v300) {"function":"result_stack"}
  v321:u64 = int.add.wrap(v319,v320)
  v322:u64 = const() {"value":16}
  v323:u64 = int.mul.wrap(v304,v322)
  v324:u64 = int.add.wrap(v321,v323)
  v325:u64 = const() {"value":8}
  v326:u64 = int.add.wrap(v324,v325)
  v327:u64 = call(v299,v300,v315,v316,v317,v326) {"function":"f20"}
  v328:u64 = const() {"value":1}
  v329:u64 = call(v299,v300,v305,v328) {"function":"f18"}
  jump b31(v299,v300,v302,v303,v304)
block b31(v338:mutbuf,v339:mutbuf,v341:u64,v342:u64,v343:u64)
  v346:u64 = const() {"value":1}
  v347:u64 = int.add.wrap(v343,v346)
  jump b8(v338,v339,v341,v342,v347)
end
fn f96(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":1}
  v2:bool = compare.ge(v0,v1)
  v3:u64 = const() {"value":4}
  v4:bool = compare.le(v0,v3)
  v5:bool = bool.and(v2,v4)
  v6:u64 = const() {"value":10}
  v7:bool = compare.ge(v0,v6)
  v8:u64 = const() {"value":15}
  v9:bool = compare.le(v0,v8)
  v10:bool = bool.and(v7,v9)
  v11:bool = bool.or(v5,v10)
  v12:u64 = const() {"value":0}
  v13:u64 = select(v11,v1,v12)
  ret(v13)
end
fn f97(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":11}
  v2:bool = compare.ge(v0,v1)
  v3:u64 = const() {"value":15}
  v4:bool = compare.le(v0,v3)
  v5:bool = bool.and(v2,v4)
  v6:u64 = const() {"value":1}
  v7:u64 = const() {"value":0}
  v8:u64 = select(v5,v6,v7)
  ret(v8)
end
fn f98(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = call(v0) {"function":"f96"}
  v2:u64 = const() {"value":1}
  v3:bool = compare.eq(v1,v2)
  v4:u64 = const() {"value":5}
  v5:bool = compare.eq(v0,v4)
  v6:bool = bool.or(v3,v5)
  v7:u64 = const() {"value":16}
  v8:bool = compare.eq(v0,v7)
  v9:bool = bool.or(v6,v8)
  v10:u64 = const() {"value":0}
  v11:u64 = select(v9,v2,v10)
  ret(v11)
end
fn f99(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":64}
  v2:u64 = const() {"value":4}
  v3:bool = compare.eq(v0,v2)
  v4:u64 = const() {"value":14}
  v5:bool = compare.eq(v0,v4)
  v6:bool = bool.or(v3,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = select(v6,v7,v1)
  v9:u64 = const() {"value":10}
  v10:bool = compare.eq(v0,v9)
  v11:u64 = const() {"value":15}
  v12:bool = compare.eq(v0,v11)
  v13:bool = bool.or(v10,v12)
  v14:u64 = const() {"value":16}
  v15:u64 = select(v13,v14,v8)
  v16:u64 = const() {"value":3}
  v17:bool = compare.eq(v0,v16)
  v18:u64 = const() {"value":13}
  v19:bool = compare.eq(v0,v18)
  v20:bool = bool.or(v17,v19)
  v21:u64 = const() {"value":32}
  v22:u64 = select(v20,v21,v15)
  ret(v22)
end
fn f100(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":5}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":8}
  v12:u64 = call(v6,v11) {"function":"f39"}
  v13:u64 = const() {"value":318}
  v14:bool = compare.eq(v12,v13)
  branch v14 b3(v5,v6) b4(v5,v6)
block b2(v8:readbuf,v9:mutbuf,v10:u64)
  v26:u64 = const() {"value":16}
  v27:bool = compare.eq(v10,v26)
  branch v27 b5(v8,v9) b6(v8,v9,v10)
block b3(v15:readbuf,v16:mutbuf)
  v21:u64 = call(v15,v16) {"function":"f30"}
  v22:u64 = const() {"value":1}
  ret(v22)
block b4(v18:readbuf,v19:mutbuf)
  v23:u64 = const() {"value":319}
  v24:u64 = call(v18,v19,v23) {"function":"f27"}
  v25:u64 = const() {"value":0}
  ret(v25)
block b5(v28:readbuf,v29:mutbuf)
  v34:u64 = const() {"value":389}
  v35:u64 = call(v28,v29,v34) {"function":"f27"}
  v36:u64 = const() {"value":0}
  ret(v36)
block b6(v31:readbuf,v32:mutbuf,v33:u64)
  v37:u64 = call(v33) {"function":"f96"}
  v38:u64 = const() {"value":1}
  v39:bool = compare.ne(v37,v38)
  branch v39 b7(v31,v32) b8(v31,v32,v33)
block b7(v40:readbuf,v41:mutbuf)
  v46:u64 = const() {"value":22}
  v47:u64 = call(v41,v46) {"function":"f35"}
  ret(v47)
block b8(v43:readbuf,v44:mutbuf,v45:u64)
  v48:u64 = const() {"value":0}
  v49:u64 = call(v45) {"function":"f99"}
  v50:u64 = const() {"value":8}
  v51:u64 = call(v44,v50) {"function":"f39"}
  v52:u64 = const() {"value":45}
  v53:bool = compare.eq(v51,v52)
  branch v53 b9(v43,v44,v45,v49) b11(v43,v44,v45,v48,v49)
block b9(v54:readbuf,v55:mutbuf,v56:u64,v59:u64)
  v68:u64 = const() {"value":1}
  v69:u64 = call(v54,v55) {"function":"f30"}
  v70:u64 = call(v55) {"function":"f28"}
  jump b11(v54,v55,v56,v68,v59)
block b11(v71:readbuf,v72:mutbuf,v73:u64,v74:u64,v76:u64)
  v78:u64 = const() {"value":259}
  v79:u64 = call(v71,v72,v78) {"function":"f27"}
  v80:u64 = call(v73) {"function":"f97"}
  v81:u64 = const() {"value":1}
  v82:bool = compare.eq(v80,v81)
  branch v82 b12(v71,v72,v74,v79,v76) b13(v71,v72,v74,v79,v76)
block b12(v83:readbuf,v84:mutbuf,v86:u64,v87:u64,v88:u64)
  v97:u64 = const() {"value":1}
  v98:u64 = int.sub.wrap(v88,v97)
  v99:u64 = int.shl.checked(v97,v98)
  v100:bool = compare.eq(v86,v97)
  branch v100 b14(v83,v84,v87,v99) b15(v83,v84,v87,v99)
block b13(v90:readbuf,v91:mutbuf,v93:u64,v94:u64,v95:u64)
  v151:u64 = const() {"value":1}
  v152:bool = compare.eq(v93,v151)
  branch v152 b20(v90,v91) b21(v90,v91,v94,v95)
block b14(v101:readbuf,v102:mutbuf,v105:u64,v107:u64)
  v115:bool = compare.gt(v105,v107)
  branch v115 b16(v101,v102) b17(v101,v102,v105)
block b15(v108:readbuf,v109:mutbuf,v112:u64,v114:u64)
  v134:bool = compare.ge(v112,v114)
  branch v134 b18(v108,v109) b27(v108,v109,v112)
block b16(v116:readbuf,v117:mutbuf)
  v130:u64 = const() {"value":22}
  v131:u64 = call(v117,v130) {"function":"f35"}
  ret(v131)
block b17(v123:readbuf,v124:mutbuf,v127:u64)
  v132:u64 = const() {"value":0}
  v133:u64 = int.sub.wrap(v132,v127)
  ret(v133)
block b18(v135:readbuf,v136:mutbuf)
  v149:u64 = const() {"value":22}
  v150:u64 = call(v136,v149) {"function":"f35"}
  ret(v150)
block b20(v153:readbuf,v154:mutbuf)
  v167:u64 = const() {"value":22}
  v168:u64 = call(v154,v167) {"function":"f35"}
  ret(v168)
block b21(v160:readbuf,v161:mutbuf,v164:u64,v165:u64)
  v169:u64 = const() {"value":64}
  v170:bool = compare.lt(v165,v169)
  branch v170 b22(v160,v161,v164,v165) b27(v160,v161,v164)
block b22(v171:readbuf,v172:mutbuf,v175:u64,v176:u64)
  v185:u64 = const() {"value":1}
  v186:u64 = int.shl.checked(v185,v176)
  v187:bool = compare.ge(v175,v186)
  branch v187 b24(v171,v172) b27(v171,v172,v175)
block b24(v188:readbuf,v189:mutbuf)
  v202:u64 = const() {"value":22}
  v203:u64 = call(v189,v202) {"function":"f35"}
  ret(v203)
block b27(v211:readbuf,v212:mutbuf,v215:u64)
  ret(v215)
end
fn f101(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:bool = compare.ne(v8,v6)
  branch v9 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5,v6,v7,v8)
block b1(v10:mutbuf,v11:mutbuf)
  v28:u64 = const() {"value":34}
  v29:u64 = call(v11,v28) {"function":"f35"}
  ret(v29)
block b2(v19:mutbuf,v20:mutbuf,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64)
  v30:u64 = const() {"value":361}
  v31:bool = compare.eq(v21,v30)
  v32:u64 = const() {"value":368}
  v33:bool = compare.eq(v21,v32)
  v34:bool = bool.or(v31,v33)
  branch v34 b3(v19,v20,v21,v22,v23,v27) b4(v19,v20,v21,v22,v23,v24,v25,v26,v27)
block b3(v35:mutbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64,v43:u64)
  v53:u64 = const() {"value":1}
  v54:bool = compare.ne(v38,v53)
  branch v54 b5(v35,v36) b6(v35,v36,v37,v39,v43)
block b4(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v107:u64 = const() {"value":2}
  v108:bool = compare.ne(v47,v107)
  v109:bool = compare.ne(v50,v51)
  v110:bool = bool.or(v108,v109)
  branch v110 b9(v44,v45) b10(v44,v45,v46,v48,v49,v52)
block b5(v55:mutbuf,v56:mutbuf)
  v73:u64 = const() {"value":31}
  v74:u64 = call(v56,v73) {"function":"f35"}
  ret(v74)
block b6(v64:mutbuf,v65:mutbuf,v66:u64,v68:u64,v72:u64)
  v75:u64 = const() {"value":0}
  v76:u64 = call(v64,v65,v75,v68,v75) {"function":"f17"}
  v77:u64 = const() {"value":72}
  v78:u64 = call(v64,v65,v77) {"function":"f25"}
  v79:u64 = const() {"value":247}
  v80:u64 = call(v64,v65,v79) {"function":"f25"}
  v81:u64 = const() {"value":361}
  v82:bool = compare.eq(v66,v81)
  branch v82 b7(v64,v65,v72) b8(v64,v65,v72)
block b7(v83:mutbuf,v84:mutbuf,v91:u64)
  v101:u64 = const() {"value":208}
  v102:u64 = call(v83,v84,v101) {"function":"f25"}
  v103:u64 = call(v83,v84,v91) {"function":"f19"}
  v104:u64 = const() {"value":0}
  ret(v104)
block b8(v92:mutbuf,v93:mutbuf,v100:u64)
  v105:u64 = const() {"value":216}
  v106:u64 = call(v92,v93,v105) {"function":"f25"}
  jump b24(v92,v93,v100)
block b9(v111:mutbuf,v112:mutbuf)
  v129:u64 = const() {"value":34}
  v130:u64 = call(v112,v129) {"function":"f35"}
  ret(v130)
block b10(v120:mutbuf,v121:mutbuf,v122:u64,v124:u64,v125:u64,v128:u64)
  v131:u64 = const() {"value":0}
  v132:u64 = call(v120,v121,v131,v124,v131) {"function":"f17"}
  v133:u64 = const() {"value":1}
  v134:u64 = call(v120,v121,v133,v125,v131) {"function":"f17"}
  v135:u64 = const() {"value":366}
  v136:bool = compare.eq(v122,v135)
  v137:u64 = const() {"value":367}
  v138:bool = compare.eq(v122,v137)
  v139:bool = bool.or(v136,v138)
  branch v139 b11(v120,v121,v122,v128) b12(v120,v121,v122,v128)
block b11(v140:mutbuf,v141:mutbuf,v142:u64,v148:u64)
  v158:u64 = const() {"value":3112727984309576}
  v159:u64 = const() {"value":7}
  v160:u64 = call(v140,v141,v158,v159) {"function":"f45"}
  v161:u64 = const() {"value":72}
  v162:u64 = call(v140,v141,v161) {"function":"f25"}
  v163:u64 = const() {"value":186}
  v164:u64 = call(v140,v141,v163) {"function":"f25"}
  v165:u64 = const() {"value":0}
  v166:u64 = const() {"value":1}
  v167:u64 = call(v148) {"function":"f99"}
  v168:u64 = int.sub.wrap(v167,v166)
  v169:u64 = int.shl.checked(v166,v168)
  v170:u64 = int.sub.wrap(v165,v169)
  v171:u64 = call(v140,v141,v170) {"function":"f23"}
  v172:u64 = const() {"value":17979293338566670664}
  v173:u64 = const() {"value":8}
  v174:u64 = call(v140,v141,v172,v173) {"function":"f45"}
  v175:u64 = const() {"value":47496459775}
  v176:u64 = const() {"value":5}
  v177:u64 = call(v140,v141,v175,v176) {"function":"f45"}
  v178:u64 = const() {"value":1073595586888}
  v179:u64 = call(v140,v141,v178,v176) {"function":"f45"}
  v180:u64 = const() {"value":367}
  v181:bool = compare.eq(v142,v180)
  branch v181 b13(v140,v141) b15(v140,v141)
block b12(v149:mutbuf,v150:mutbuf,v151:u64,v157:u64)
  v213:u64 = const() {"value":72}
  v214:u64 = call(v149,v150,v213) {"function":"f25"}
  v215:u64 = const() {"value":365}
  v216:bool = compare.eq(v151,v215)
  branch v216 b16(v149,v150,v157) b17(v149,v150,v151,v157)
block b13(v182:mutbuf,v183:mutbuf)
  v200:u64 = const() {"value":13666632}
  v201:u64 = const() {"value":3}
  v202:u64 = call(v182,v183,v200,v201) {"function":"f45"}
  jump b15(v182,v183)
block b15(v203:mutbuf,v204:mutbuf)
  v212:u64 = const() {"value":0}
  ret(v212)
block b16(v217:mutbuf,v218:mutbuf,v225:u64)
  v235:u64 = const() {"value":15}
  v236:u64 = call(v217,v218,v235) {"function":"f25"}
  v237:u64 = const() {"value":175}
  v238:u64 = call(v217,v218,v237) {"function":"f25"}
  v239:u64 = const() {"value":193}
  v240:u64 = call(v217,v218,v239) {"function":"f25"}
  jump b24(v217,v218,v225)
block b17(v226:mutbuf,v227:mutbuf,v228:u64,v234:u64)
  v241:u64 = const() {"value":362}
  v242:bool = compare.eq(v228,v241)
  branch v242 b18(v226,v227,v234) b19(v226,v227,v228,v234)
block b18(v243:mutbuf,v244:mutbuf,v251:u64)
  v261:u64 = const() {"value":1}
  v262:u64 = call(v243,v244,v261) {"function":"f25"}
  jump b22(v243,v244,v251)
block b19(v252:mutbuf,v253:mutbuf,v254:u64,v260:u64)
  v263:u64 = const() {"value":363}
  v264:bool = compare.ne(v254,v263)
  branch v264 b20(v252,v253) b21(v252,v253,v260)
block b20(v265:mutbuf,v266:mutbuf)
  v283:u64 = const() {"value":36}
  v284:u64 = call(v266,v283) {"function":"f35"}
  ret(v284)
block b21(v274:mutbuf,v275:mutbuf,v282:u64)
  v285:u64 = const() {"value":41}
  v286:u64 = call(v274,v275,v285) {"function":"f25"}
  jump b22(v274,v275,v282)
block b22(v287:mutbuf,v288:mutbuf,v295:u64)
  v296:u64 = const() {"value":200}
  v297:u64 = call(v287,v288,v296) {"function":"f25"}
  jump b24(v287,v288,v295)
block b24(v307:mutbuf,v308:mutbuf,v315:u64)
  v316:u64 = const() {"value":185533041}
  v317:u64 = const() {"value":4}
  v318:u64 = call(v307,v308,v316,v317) {"function":"f45"}
  v319:u64 = const() {"value":12683592}
  v320:u64 = const() {"value":3}
  v321:u64 = call(v307,v308,v319,v320) {"function":"f45"}
  v322:u64 = call(v307,v308,v315) {"function":"f19"}
  v323:u64 = const() {"value":3112727967447368}
  v324:u64 = const() {"value":7}
  v325:u64 = call(v307,v308,v323,v324) {"function":"f45"}
  v326:u64 = const() {"value":0}
  ret(v326)
end
fn f102(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":8}
  v4:u64 = call(v2,v3) {"function":"f91"}
  v5:u64 = call(v0,v2) {"function":"f30"}
  v6:u64 = call(v2) {"function":"f29"}
  v7:u64 = call(v2,v3) {"function":"f39"}
  v8:u64 = const() {"value":390}
  v9:bool = compare.lt(v7,v8)
  v10:u64 = const() {"value":394}
  v11:bool = compare.gt(v7,v10)
  v12:bool = bool.or(v9,v11)
  branch v12 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v13:readbuf,v14:mutbuf,v15:mutbuf)
  v21:u64 = const() {"value":67}
  v22:u64 = call(v15,v21) {"function":"f35"}
  ret(v22)
block b2(v17:readbuf,v18:mutbuf,v19:mutbuf)
  v23:u64 = call(v17,v19) {"function":"f30"}
  v24:u64 = const() {"value":3}
  v25:u64 = call(v19,v24) {"function":"f44"}
  v26:u64 = const() {"value":2831}
  v27:u64 = const() {"value":2}
  v28:u64 = call(v18,v19,v26,v27) {"function":"f45"}
  v29:u64 = const() {"value":0}
  ret(v29)
end
fn f103(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v4:usize = const() {"value":72}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":320}
  v8:u64 = int.mul.wrap(v6,v7)
  v9:u64 = int.add.wrap(v2,v8)
  v10:u64 = const() {"value":184}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = call(v1,v11) {"function":"f37"}
  v13:u64 = const() {"value":0}
  v14:u64 = const() {"value":8}
  v15:u64 = call(v1,v14) {"function":"f39"}
  v16:u64 = const() {"value":395}
  v17:bool = compare.eq(v15,v16)
  required:u64 = const() {"value":8}
  admission:u64 = call(v1,v17,required) {"function":"check_version"}
  branch v17 b1(v0,v1,v9,v12,v13) b4(v0,v1,v9,v12,v13,v13)
block b1(v18:readbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64)
  v36:u64 = const() {"value":1}
  v37:u64 = call(v19) {"function":"f29"}
  v38:u64 = call(v18,v19) {"function":"f30"}
  v39:u64 = call(v19) {"function":"f28"}
  v40:u64 = const() {"value":40}
  v41:u64 = call(v18,v19,v40) {"function":"f27"}
  v42:u64 = const() {"value":91}
  v43:u64 = call(v18,v19,v42) {"function":"f27"}
  jump b4(v18,v19,v20,v21,v22,v36)
block b4(v53:readbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v61:u64)
  v62:bool = compare.lt(v57,v56)
  branch v62 b5(v53,v54,v55,v56,v57,v61) b6(v53,v54,v55,v56,v57,v61,v62)
block b5(v63:readbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v71:u64)
  v83:u64 = const() {"value":40}
  v84:u64 = call(v64,v83) {"function":"f39"}
  v85:u64 = const() {"value":0}
  v86:bool = compare.eq(v84,v85)
  jump b6(v63,v64,v65,v66,v67,v71,v86)
block b6(v73:readbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64,v81:u64,v82:bool)
  branch v82 b7(v73,v74,v75,v76,v77,v81) b8(v73,v74,v76,v81)
block b7(v87:readbuf,v88:mutbuf,v89:u64,v90:u64,v91:u64,v95:u64)
  v105:u64 = const() {"value":0}
  v106:u64 = const() {"value":192}
  v107:u64 = int.add.wrap(v89,v106)
  v108:u64 = const() {"value":8}
  v109:u64 = int.mul.wrap(v91,v108)
  v110:u64 = int.add.wrap(v107,v109)
  v111:u64 = call(v88,v110) {"function":"f37"}
  v112:u64 = const() {"value":1}
  v113:bool = compare.eq(v95,v112)
  branch v113 b9(v87,v88,v89,v90,v91,v105,v111,v95) b18(v87,v88,v89,v90,v91,v105,v111,v95)
block b8(v96:readbuf,v97:mutbuf,v99:u64,v104:u64)
  v336:u64 = const() {"value":1}
  v337:bool = compare.eq(v104,v336)
  branch v337 b27(v96,v97,v99) b29(v96,v97)
block b9(v114:readbuf,v115:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v122:u64)
  v132:u64 = const() {"value":8}
  v133:u64 = call(v115,v132) {"function":"f39"}
  v134:u64 = const() {"value":389}
  v135:bool = compare.eq(v133,v134)
  branch v135 b11(v114,v115,v116,v117,v118,v119,v120,v122) b12(v114,v115,v116,v117,v118,v120,v122)
block b11(v136:readbuf,v137:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64,v144:u64)
  v154:u64 = call(v136,v137) {"function":"f30"}
  jump b18(v136,v137,v138,v139,v140,v141,v142,v144)
block b12(v145:readbuf,v146:mutbuf,v147:u64,v148:u64,v149:u64,v151:u64,v153:u64)
  v155:u64 = const() {"value":260}
  v156:u64 = call(v145,v146,v155) {"function":"f27"}
  v157:u64 = const() {"value":24}
  v158:u64 = int.add.wrap(v147,v157)
  v159:u64 = call(v146,v158) {"function":"f37"}
  v160:bool = compare.ge(v156,v159)
  branch v160 b13(v145,v146) b14(v145,v146,v147,v148,v149,v151,v156,v153)
block b13(v161:readbuf,v162:mutbuf)
  v179:u64 = const() {"value":62}
  v180:u64 = call(v162,v179) {"function":"f35"}
  ret(v180)
block b14(v170:readbuf,v171:mutbuf,v172:u64,v173:u64,v174:u64,v176:u64,v177:u64,v178:u64)
  v181:u64 = const() {"value":1}
  v182:u64 = int.add.wrap(v177,v181)
  v187:u64 = call(v172,v177) {"function":"param_type_at"}
  v188:u64 = call(v171,v187) {"function":"f37"}
  v189:u64 = const() {"value":6}
  v190:bool = compare.ne(v188,v189)
  v191:u64 = const() {"value":7}
  v192:bool = compare.ne(v188,v191)
  v193:bool = bool.and(v190,v192)
  v194:bool = compare.eq(v176,v191)
  v195:bool = bool.and(v194,v192)
  v196:bool = bool.or(v193,v195)
  branch v196 b15(v170,v171) b18(v170,v171,v172,v173,v174,v182,v176,v178)
block b15(v197:readbuf,v198:mutbuf)
  v215:u64 = const() {"value":62}
  v216:u64 = call(v198,v215) {"function":"f35"}
  ret(v216)
block b18(v226:readbuf,v227:mutbuf,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v234:u64)
  v235:u64 = const() {"value":6}
  v236:bool = compare.eq(v232,v235)
  v237:u64 = const() {"value":7}
  v238:bool = compare.eq(v232,v237)
  v239:bool = bool.or(v236,v238)
  v240:u64 = const() {"value":0}
  v241:bool = compare.ne(v231,v240)
  v242:bool = compare.ne(v239,v241)
  branch v242 b19(v226,v227) b20(v226,v227,v228,v229,v230,v231,v234)
block b19(v243:readbuf,v244:mutbuf)
  v261:u64 = const() {"value":62}
  v262:u64 = call(v244,v261) {"function":"f35"}
  ret(v262)
block b20(v252:readbuf,v253:mutbuf,v254:u64,v255:u64,v256:u64,v257:u64,v260:u64)
  v264:usize = const() {"value":48}
  v265:u8 = buffer.load(v253,v264)
  v266:u64 = int.cast(v265) {"mode":"wrap"}
  v267:u64 = const() {"value":0}
  v268:bool = compare.eq(v266,v267)
  branch v268 b21(v252,v253,v254,v255,v256,v257,v260) b23(v252,v253,v254,v255,v256,v260)
block b21(v269:readbuf,v270:mutbuf,v271:u64,v272:u64,v273:u64,v274:u64,v277:u64)
  v287:u64 = const() {"value":272}
  v288:u64 = int.add.wrap(v271,v287)
  v289:u64 = const() {"value":8}
  v290:u64 = int.mul.wrap(v273,v289)
  v291:u64 = int.add.wrap(v288,v290)
  v292:u64 = call(v270,v291,v274) {"function":"f36"}
  jump b23(v269,v270,v271,v272,v273,v277)
block b23(v293:readbuf,v294:mutbuf,v295:u64,v296:u64,v297:u64,v301:u64)
  v302:u64 = const() {"value":1}
  v303:u64 = int.add.wrap(v297,v302)
  v304:bool = compare.eq(v301,v302)
  v305:bool = compare.lt(v303,v296)
  v306:bool = bool.and(v304,v305)
  branch v306 b24(v293,v294,v295,v296,v303,v301) b4(v293,v294,v295,v296,v303,v301)
block b24(v307:readbuf,v308:mutbuf,v309:u64,v310:u64,v311:u64,v315:u64)
  v325:u64 = const() {"value":44}
  v326:u64 = call(v307,v308,v325) {"function":"f27"}
  jump b4(v307,v308,v309,v310,v311,v315)
block b27(v338:readbuf,v339:mutbuf,v341:u64)
  v356:u64 = const() {"value":93}
  v357:u64 = call(v338,v339,v356) {"function":"f27"}
  v358:u64 = const() {"value":41}
  v359:u64 = call(v338,v339,v358) {"function":"f27"}
  v360:u64 = const() {"value":1}
  v361:u64 = int.add.wrap(v360,v341)
  v362:u64 = call(v339,v361) {"function":"f44"}
  jump b29(v338,v339)
block b29(v363:readbuf,v364:mutbuf)
  v372:u64 = const() {"value":0}
  ret(v372)
end
fn f104(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v4:usize = const() {"value":264}
  v5:u8 = buffer.load(v0,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v14,v16)
  branch v17 b4(v12,v13,v17) b3(v12,v13,v14)
block b3(v18:mutbuf,v19:u64,v20:u64)
  v26:u64 = const() {"value":2812928}
  v27:u64 = int.add.wrap(v26,v19)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u8 = buffer.load(v18,v28)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:bool = compare.ne(v30,v20)
  jump b4(v18,v19,v31)
block b4(v22:mutbuf,v23:u64,v25:bool)
  branch v25 b5(v22) b6(v22,v23)
block b5(v32:mutbuf)
  v38:u64 = const() {"value":62}
  v39:u64 = call(v32,v38) {"function":"f35"}
  ret(v39)
block b6(v35:mutbuf,v36:u64)
  v40:u64 = call(v35,v36) {"function":"f52"}
  v41:u64 = const() {"value":2711552}
  v42:u64 = const() {"value":24}
  v43:u64 = int.mul.wrap(v36,v42)
  v44:u64 = int.add.wrap(v41,v43)
  v45:u64 = const() {"value":8}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = call(v35,v46) {"function":"f37"}
  v48:u64 = const() {"value":0}
  v49:bool = compare.ne(v47,v48)
  branch v49 b7(v35,v47) b11(v35)
block b7(v50:mutbuf,v53:u64)
  v58:u64 = const() {"value":2711552}
  v59:u64 = const() {"value":1}
  v60:u64 = int.sub.wrap(v53,v59)
  v61:u64 = const() {"value":24}
  v62:u64 = int.mul.wrap(v60,v61)
  v63:u64 = int.add.wrap(v58,v62)
  v64:u64 = const() {"value":8}
  v65:u64 = int.add.wrap(v63,v64)
  v66:u64 = call(v50,v65) {"function":"f37"}
  v67:u64 = const() {"value":0}
  v68:bool = compare.ne(v66,v67)
  branch v68 b9(v50) b11(v50)
block b9(v69:mutbuf)
  v77:u64 = const() {"value":62}
  v78:u64 = call(v69,v77) {"function":"f35"}
  ret(v78)
block b11(v79:mutbuf)
  v83:u64 = const() {"value":0}
  ret(v83)
end
fn f105(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v4:usize = const() {"value":264}
  v5:u8 = buffer.load(v0,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = call(v14) {"function":"f67"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v16,v17)
  branch v18 b3(v12,v13) b4(v12,v13,v14)
block b3(v19:mutbuf,v20:u64)
  v25:u64 = call(v19,v20) {"function":"f64"}
  ret(v25)
block b4(v22:mutbuf,v23:u64,v24:u64)
  v26:u64 = const() {"value":6}
  v27:bool = compare.eq(v24,v26)
  v28:u64 = const() {"value":7}
  v29:bool = compare.eq(v24,v28)
  v30:bool = bool.or(v27,v29)
  branch v30 b5(v22,v23) b10(v22)
block b5(v31:mutbuf,v32:u64)
  v37:u64 = call(v31,v32) {"function":"f9"}
  v38:u64 = const() {"value":2711552}
  v39:u64 = const() {"value":24}
  v40:u64 = int.mul.wrap(v32,v39)
  v41:u64 = int.add.wrap(v38,v40)
  v42:u64 = const() {"value":8}
  v43:u64 = int.add.wrap(v41,v42)
  v44:u64 = call(v31,v43) {"function":"f37"}
  v45:u64 = const() {"value":0}
  v46:bool = compare.ne(v44,v45)
  branch v46 b7(v31,v32) b9(v31,v32)
block b7(v47:mutbuf,v48:u64)
  v53:u64 = const() {"value":280}
  v54:u64 = call(v47,v53) {"function":"f37"}
  v55:u64 = const() {"value":1}
  v56:u64 = int.sub.wrap(v54,v55)
  v57:u64 = call(v47,v53,v56) {"function":"f36"}
  jump b9(v47,v48)
block b9(v58:mutbuf,v59:u64)
  v61:u64 = const() {"value":2711552}
  v62:u64 = const() {"value":24}
  v63:u64 = int.mul.wrap(v59,v62)
  v64:u64 = int.add.wrap(v61,v63)
  v65:u64 = const() {"value":16}
  v66:u64 = int.add.wrap(v64,v65)
  v67:u64 = const() {"value":0}
  v68:u64 = call(v58,v66,v67) {"function":"f36"}
  jump b10(v58)
block b10(v69:mutbuf)
  v72:u64 = const() {"value":0}
  ret(v72)
end
fn f106(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v6:usize = const() {"value":264}
  v7:u8 = buffer.load(v0,v6)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:u64 = const() {"value":0}
  v10:bool = compare.eq(v8,v9)
  branch v10 b1(v0) b2(v0,v1,v2,v3,v4)
block b1(v11:mutbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v22:u64 = const() {"value":272}
  v23:u64 = int.add.wrap(v17,v22)
  v24:u64 = const() {"value":8}
  v25:u64 = int.mul.wrap(v18,v24)
  v26:u64 = int.add.wrap(v23,v25)
  v27:u64 = call(v16,v26) {"function":"f37"}
  v28:u64 = const() {"value":0}
  v29:bool = compare.eq(v27,v28)
  branch v29 b4(v16,v19,v20,v27,v29) b3(v16,v17,v19,v20,v27)
block b3(v30:mutbuf,v31:u64,v33:u64,v34:u64,v35:u64)
  v44:u64 = const() {"value":24}
  v45:u64 = int.add.wrap(v31,v44)
  v46:u64 = call(v30,v45) {"function":"f37"}
  v47:bool = compare.gt(v35,v46)
  jump b4(v30,v33,v34,v35,v47)
block b4(v37:mutbuf,v40:u64,v41:u64,v42:u64,v43:bool)
  branch v43 b5(v37) b6(v37,v40,v41,v42)
block b5(v48:mutbuf)
  v60:u64 = const() {"value":62}
  v61:u64 = call(v48,v60) {"function":"f35"}
  ret(v61)
block b6(v54:mutbuf,v57:u64,v58:u64,v59:u64)
  v62:u64 = const() {"value":569344}
  v63:u64 = const() {"value":1}
  v64:u64 = int.sub.wrap(v59,v63)
  v65:u64 = const() {"value":8}
  v66:u64 = int.mul.wrap(v64,v65)
  v67:u64 = int.add.wrap(v62,v66)
  v68:u64 = call(v54,v67) {"function":"f37"}
  v69:u64 = call(v54,v68,v58) {"function":"f56"}
  v70:u64 = call(v54,v57,v68) {"function":"f55"}
  v71:u64 = const() {"value":0}
  ret(v71)
end
fn f107(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":282584257676671}
  v3:u64 = const() {"value":8}
  v4:u64 = call(v0,v1,v2,v3) {"function":"f45"}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v7:u64 = const() {"value":4299030530}
  v8:u64 = call(v0,v1,v7,v3) {"function":"f45"}
  v9:u64 = const() {"value":4194480}
  v10:u64 = call(v0,v1,v9,v3) {"function":"f45"}
  v11:u64 = const() {"value":64}
  v12:u64 = call(v0,v1,v11,v3) {"function":"f45"}
  v13:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v14:u64 = const() {"value":15762873573703680}
  v15:u64 = call(v0,v1,v14,v3) {"function":"f45"}
  v16:u64 = const() {"value":2}
  v17:u64 = call(v0,v1,v16,v3) {"function":"f45"}
  v18:u64 = const() {"value":21474836481}
  v19:u64 = call(v0,v1,v18,v3) {"function":"f45"}
  v20:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v21:u64 = const() {"value":4194304}
  v22:u64 = call(v0,v1,v21,v3) {"function":"f45"}
  v23:u64 = call(v0,v1,v21,v3) {"function":"f45"}
  v24:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v25:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v26:u64 = const() {"value":4096}
  v27:u64 = call(v0,v1,v26,v3) {"function":"f45"}
  v28:u64 = const() {"value":27455186257}
  v29:u64 = call(v0,v1,v28,v3) {"function":"f45"}
  v30:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v31:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v32:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v33:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v34:u64 = call(v0,v1,v5,v3) {"function":"f45"}
  v35:u64 = const() {"value":16}
  v36:u64 = call(v0,v1,v35,v3) {"function":"f45"}
  v37:u64 = const() {"value":4902912840}
  v38:u64 = const() {"value":5}
  v39:u64 = call(v0,v1,v37,v38) {"function":"f45"}
  v40:u64 = const() {"value":512}
  v41:u64 = const() {"value":133}
  v42:u64 = call(v0,v1,v41) {"function":"f70"}
  v43:u64 = call(v1,v40,v42) {"function":"f36"}
  v44:u64 = const() {"value":1335906627788216}
  v45:u64 = call(v0,v1,v44,v3) {"function":"f45"}
  v46:u64 = const() {"value":3550474993277140992}
  v47:u64 = call(v0,v1,v46,v3) {"function":"f45"}
  v48:u64 = const() {"value":9603931770574685650}
  v49:u64 = call(v0,v1,v48,v3) {"function":"f45"}
  v50:u64 = const() {"value":192}
  v51:u64 = const() {"value":1}
  v52:u64 = call(v0,v1,v50,v51) {"function":"f45"}
  v53:u64 = call(v0,v1,v41) {"function":"f70"}
  v54:u64 = const() {"value":1054431651077560}
  v55:u64 = call(v0,v1,v54,v3) {"function":"f45"}
  v56:u64 = const() {"value":54189739897454592}
  v57:u64 = const() {"value":7}
  v58:u64 = call(v0,v1,v56,v57) {"function":"f45"}
  v59:u64 = call(v0,v1,v41) {"function":"f70"}
  v60:u64 = const() {"value":13402765267625246513}
  v61:u64 = call(v0,v1,v60,v3) {"function":"f45"}
  v62:u64 = const() {"value":9774937543802883}
  v63:u64 = call(v0,v1,v62,v3) {"function":"f45"}
  v64:u64 = const() {"value":18446743802175094784}
  v65:u64 = call(v0,v1,v64,v3) {"function":"f45"}
  v66:u64 = const() {"value":10689254082047}
  v67:u64 = call(v0,v1,v66,v3) {"function":"f45"}
  v68:u64 = const() {"value":18442241836795105024}
  v69:u64 = call(v0,v1,v68,v3) {"function":"f45"}
  v70:u64 = const() {"value":255}
  v71:u64 = call(v0,v1,v70,v51) {"function":"f45"}
  v72:u64 = const() {"value":520}
  v73:u64 = const() {"value":131}
  v74:u64 = call(v0,v1,v73) {"function":"f70"}
  v75:u64 = call(v1,v72,v74) {"function":"f36"}
  v76:u64 = const() {"value":260795879688521}
  v77:u64 = const() {"value":6}
  v78:u64 = call(v0,v1,v76,v77) {"function":"f45"}
  v79:u64 = const() {"value":56}
  v80:u64 = call(v1,v79) {"function":"f39"}
  v81:u64 = const() {"value":3185326194001297457}
  v82:u64 = call(v0,v1,v81,v3) {"function":"f45"}
  v83:u64 = const() {"value":16873101042072420794}
  v84:u64 = call(v0,v1,v83,v3) {"function":"f45"}
  v85:u64 = const() {"value":278144284624143}
  v86:u64 = call(v0,v1,v85,v77) {"function":"f45"}
  v87:u64 = const() {"value":132}
  v88:u64 = call(v0,v1,v87,v80) {"function":"f108"}
  v89:u64 = const() {"value":12617032}
  v90:u64 = const() {"value":3}
  v91:u64 = call(v0,v1,v89,v90) {"function":"f45"}
  v92:u64 = const() {"value":528}
  v93:u64 = const() {"value":136}
  v94:u64 = call(v0,v1,v93) {"function":"f70"}
  v95:u64 = call(v1,v92,v94) {"function":"f36"}
  v96:u64 = const() {"value":536}
  v97:u64 = call(v0,v1,v87) {"function":"f70"}
  v98:u64 = call(v1,v96,v97) {"function":"f36"}
  v99:u64 = const() {"value":278731730256201}
  v100:u64 = call(v0,v1,v99,v3) {"function":"f45"}
  v101:u64 = call(v0,v1,v35,v16) {"function":"f45"}
  v102:u64 = const() {"value":544}
  v103:u64 = const() {"value":135}
  v104:u64 = call(v0,v1,v103) {"function":"f70"}
  v105:u64 = call(v1,v102,v104) {"function":"f36"}
  v106:u64 = call(v0,v1,v5,v80) {"function":"f108"}
  v107:u64 = call(v1,v96) {"function":"f37"}
  v108:u64 = call(v0,v1,v107) {"function":"f71"}
  v109:u64 = const() {"value":10180930706115889484}
  v110:u64 = call(v0,v1,v109,v3) {"function":"f45"}
  v111:u64 = const() {"value":52072939410957460}
  v112:u64 = call(v0,v1,v111,v3) {"function":"f45"}
  v113:u64 = const() {"value":10278841578688512}
  v114:u64 = call(v0,v1,v113,v3) {"function":"f45"}
  v115:u64 = const() {"value":1152922300266323968}
  v116:u64 = call(v0,v1,v115,v3) {"function":"f45"}
  v117:u64 = const() {"value":59392}
  v118:u64 = call(v0,v1,v117,v16) {"function":"f45"}
  v119:u64 = const() {"value":440}
  v120:u64 = call(v1,v79) {"function":"f39"}
  v121:u64 = call(v1,v119,v120) {"function":"f36"}
  v122:u64 = call(v0,v1,v5) {"function":"f24"}
  v123:u64 = const() {"value":16775299}
  v124:u64 = call(v0,v1,v123,v90) {"function":"f45"}
  v125:u64 = const() {"value":560}
  v126:u64 = call(v0,v1,v87) {"function":"f70"}
  v127:u64 = call(v1,v125,v126) {"function":"f36"}
  v128:u64 = const() {"value":16709763}
  v129:u64 = call(v0,v1,v128,v90) {"function":"f45"}
  v130:u64 = const() {"value":568}
  v131:u64 = call(v0,v1,v87) {"function":"f70"}
  v132:u64 = call(v1,v130,v131) {"function":"f36"}
  v133:u64 = const() {"value":268435517}
  v134:u64 = call(v0,v1,v133,v38) {"function":"f45"}
  v135:u64 = const() {"value":576}
  v136:u64 = call(v0,v1,v103) {"function":"f70"}
  v137:u64 = call(v1,v135,v136) {"function":"f36"}
  v138:u64 = const() {"value":10340414242851137}
  v139:u64 = call(v0,v1,v138,v3) {"function":"f45"}
  v140:u64 = call(v0,v1,v26,v90) {"function":"f45"}
  v141:u64 = call(v1,v79) {"function":"f39"}
  v142:u64 = const() {"value":16155981}
  v143:u64 = call(v0,v1,v142,v90) {"function":"f45"}
  v144:u64 = const() {"value":584}
  v145:u64 = call(v0,v1,v87) {"function":"f70"}
  v146:u64 = call(v1,v144,v145) {"function":"f36"}
  v147:u64 = const() {"value":491481697616312}
  v148:u64 = call(v0,v1,v147,v3) {"function":"f45"}
  v149:u64 = const() {"value":17476584485096783872}
  v150:u64 = call(v0,v1,v149,v3) {"function":"f45"}
  v151:u64 = call(v0,v1,v85,v77) {"function":"f45"}
  v152:u64 = call(v0,v1,v87,v141) {"function":"f108"}
  v153:u64 = call(v0,v1,v89,v90) {"function":"f45"}
  v154:u64 = const() {"value":592}
  v155:u64 = const() {"value":142}
  v156:u64 = call(v0,v1,v155) {"function":"f70"}
  v157:u64 = call(v1,v154,v156) {"function":"f36"}
  v158:u64 = const() {"value":217880633737545}
  v159:u64 = call(v0,v1,v158,v77) {"function":"f45"}
  v160:u64 = call(v0,v1,v5,v141) {"function":"f108"}
  v161:u64 = call(v1,v144) {"function":"f37"}
  v162:u64 = call(v0,v1,v161) {"function":"f71"}
  v163:u64 = const() {"value":65329}
  v164:u64 = call(v0,v1,v163,v16) {"function":"f45"}
  v165:u64 = const() {"value":600}
  v166:u64 = call(v0,v1,v5) {"function":"f70"}
  v167:u64 = call(v1,v165,v166) {"function":"f36"}
  v168:u64 = call(v1,v125) {"function":"f37"}
  v169:u64 = call(v0,v1,v168) {"function":"f71"}
  v170:u64 = const() {"value":703}
  v171:u64 = call(v0,v1,v170,v38) {"function":"f45"}
  v172:u64 = const() {"value":608}
  v173:u64 = call(v0,v1,v5) {"function":"f70"}
  v174:u64 = call(v1,v172,v173) {"function":"f36"}
  v175:u64 = call(v1,v102) {"function":"f37"}
  v176:u64 = call(v0,v1,v175) {"function":"f71"}
  v177:u64 = call(v1,v130) {"function":"f37"}
  v178:u64 = call(v0,v1,v177) {"function":"f71"}
  v179:u64 = call(v1,v135) {"function":"f37"}
  v180:u64 = call(v0,v1,v179) {"function":"f71"}
  v181:u64 = const() {"value":959}
  v182:u64 = call(v0,v1,v181,v38) {"function":"f45"}
  v183:u64 = const() {"value":616}
  v184:u64 = call(v0,v1,v5) {"function":"f70"}
  v185:u64 = call(v1,v183,v184) {"function":"f36"}
  v186:u64 = call(v1,v72) {"function":"f37"}
  v187:u64 = call(v0,v1,v186) {"function":"f71"}
  v188:u64 = call(v1,v92) {"function":"f37"}
  v189:u64 = call(v0,v1,v188) {"function":"f71"}
  v190:u64 = call(v1,v154) {"function":"f37"}
  v191:u64 = call(v0,v1,v190) {"function":"f71"}
  v192:u64 = call(v0,v1,v53) {"function":"f71"}
  v193:u64 = call(v0,v1,v59) {"function":"f71"}
  v194:u64 = const() {"value":1215}
  v195:u64 = call(v0,v1,v194,v38) {"function":"f45"}
  v196:u64 = const() {"value":624}
  v197:u64 = call(v0,v1,v5) {"function":"f70"}
  v198:u64 = call(v1,v196,v197) {"function":"f36"}
  v199:u64 = call(v1,v40) {"function":"f37"}
  v200:u64 = call(v0,v1,v199) {"function":"f71"}
  v201:u64 = const() {"value":16575}
  v202:u64 = call(v0,v1,v201,v38) {"function":"f45"}
  v203:u64 = call(v1,v165) {"function":"f37"}
  v204:u64 = call(v0,v1,v203) {"function":"f71"}
  v205:u64 = call(v1,v172) {"function":"f37"}
  v206:u64 = call(v0,v1,v205) {"function":"f71"}
  v207:u64 = call(v1,v183) {"function":"f37"}
  v208:u64 = call(v0,v1,v207) {"function":"f71"}
  v209:u64 = call(v1,v196) {"function":"f37"}
  v210:u64 = call(v0,v1,v209) {"function":"f71"}
  v211:u64 = const() {"value":1082287778126904504}
  v212:u64 = call(v0,v1,v211,v3) {"function":"f45"}
  v213:u64 = const() {"value":11}
  v214:u64 = call(v0,v1,v213,v51) {"function":"f45"}
  v215:u64 = const() {"value":448}
  v216:u64 = call(v1,v79) {"function":"f39"}
  v217:u64 = call(v1,v215,v216) {"function":"f36"}
  ret(v5)
end
fn f108(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v1,v2) {"function":"f70"}
  v6:usize = const() {"value":48}
  v7:u8 = buffer.load(v1,v6)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:u64 = const() {"value":2}
  v10:bool = compare.eq(v8,v9)
  branch v10 b1(v0,v1,v3,v4) b3(v0,v1)
block b1(v11:mutbuf,v12:mutbuf,v14:u64,v15:u64)
  v21:u64 = int.sub.wrap(v14,v15)
  v22:u64 = const() {"value":4}
  v23:u64 = int.sub.wrap(v21,v22)
  v24:u64 = call(v11,v15,v23) {"function":"f26"}
  jump b3(v11,v12)
block b3(v25:mutbuf,v26:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
end
fn f109(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v3:usize = const() {"value":48}
  v4:u8 = buffer.load(v1,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":2}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b3(v0,v1)
block b1(v8:mutbuf,v9:mutbuf)
  v12:u64 = const() {"value":440}
  v13:u64 = call(v9,v12) {"function":"f37"}
  v14:u64 = const() {"value":448}
  v15:u64 = call(v9,v14) {"function":"f37"}
  v16:u64 = int.sub.wrap(v15,v13)
  v17:u64 = const() {"value":4}
  v18:u64 = int.sub.wrap(v16,v17)
  v19:u64 = call(v8,v13,v18) {"function":"f26"}
  v20:u64 = const() {"value":96}
  v21:u64 = const() {"value":56}
  v22:u64 = call(v9,v21) {"function":"f39"}
  v23:u64 = call(v8,v20,v22) {"function":"f36"}
  v24:u64 = const() {"value":104}
  v25:u64 = call(v9,v21) {"function":"f39"}
  v26:u64 = call(v8,v24,v25) {"function":"f36"}
  jump b3(v8,v9)
block b3(v27:mutbuf,v28:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
end
fn f110(v0:bool,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:bool,v1:mutbuf,v2:u64)
  branch v0 b1(v1,v2) b3(v1)
block b1(v4:mutbuf,v5:u64)
  v9:u64 = call(v4,v5) {"function":"f35"}
  jump b3(v4)
block b3(v11:mutbuf)
  v13:u64 = const() {"value":0}
  ret(v13)
end
fn f111(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v3:usize = const() {"value":32}
  v4:u8 = buffer.load(v1,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":24}
  v7:u64 = call(v1,v6) {"function":"f39"}
  v8:u64 = int.add.wrap(v7,v5)
  v9:u64 = const() {"value":0}
  v10:u64 = call(v1,v9) {"function":"f39"}
  v11:u64 = int.sub.wrap(v10,v5)
  v12:u64 = int.sub.wrap(v11,v8)
  v13:bool = compare.eq(v12,v9)
  v14:u64 = const() {"value":128}
  v15:bool = compare.gt(v12,v14)
  v16:bool = bool.or(v13,v15)
  branch v16 b1(v0,v1) b2(v0,v1,v8,v12)
block b1(v17:readbuf,v18:mutbuf)
  v27:u64 = const() {"value":67}
  v28:u64 = call(v18,v27) {"function":"f35"}
  ret(v28)
block b2(v22:readbuf,v23:mutbuf,v25:u64,v26:u64)
  v29:u64 = const() {"value":0}
  v30:u64 = const() {"value":5381}
  jump b3(v22,v23,v25,v26,v29,v30)
block b3(v31:readbuf,v32:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64)
  v40:bool = compare.lt(v36,v35)
  branch v40 b4(v31,v32,v34,v35,v36,v37) b5(v31,v32,v34,v35,v37)
block b4(v41:readbuf,v42:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64)
  v59:u64 = int.add.wrap(v44,v46)
  v60:usize = int.cast(v59) {"mode":"wrap"}
  v61:u8 = buffer.load(v41,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = const() {"value":0}
  v64:u64 = const() {"value":32}
  v65:u64 = bit.or(v62,v64)
  v66:u64 = const() {"value":97}
  v67:u64 = int.sub.wrap(v65,v66)
  v68:u64 = const() {"value":26}
  v69:bool = compare.lt(v67,v68)
  v70:u64 = const() {"value":95}
  v71:bool = compare.eq(v62,v70)
  v72:bool = bool.or(v69,v71)
  v73:u64 = const() {"value":1}
  v74:u64 = select(v72,v73,v63)
  v75:bool = compare.ne(v46,v63)
  v76:u64 = const() {"value":48}
  v77:u64 = int.sub.wrap(v62,v76)
  v78:u64 = const() {"value":10}
  v79:bool = compare.lt(v77,v78)
  v80:bool = bool.and(v75,v79)
  v81:u64 = select(v80,v73,v74)
  v82:bool = compare.eq(v81,v63)
  branch v82 b6(v41,v42) b7(v41,v42,v44,v45,v46,v47,v62)
block b5(v50:readbuf,v51:mutbuf,v53:u64,v54:u64,v56:u64)
  v110:u64 = const() {"value":6}
  v111:bool = compare.ge(v54,v110)
  branch v111 b8(v50,v51,v53,v54,v56) b12(v50,v51,v53,v54,v56)
block b6(v83:readbuf,v84:mutbuf)
  v101:u64 = const() {"value":67}
  v102:u64 = call(v84,v101) {"function":"f35"}
  ret(v102)
block b7(v92:readbuf,v93:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64)
  v103:u64 = const() {"value":33}
  v104:u64 = int.mul.wrap(v98,v103)
  v105:u64 = bit.xor(v104,v99)
  v106:u64 = const() {"value":4294967295}
  v107:u64 = bit.and(v105,v106)
  v108:u64 = const() {"value":1}
  v109:u64 = int.add.wrap(v97,v108)
  jump b3(v92,v93,v95,v96,v109,v107)
block b8(v112:readbuf,v113:mutbuf,v115:u64,v116:u64,v118:u64)
  v130:u64 = const() {"value":6}
  v131:u64 = const() {"value":104871984914271}
  v132:u64 = const() {"value":0}
  v133:u64 = call(v112,v115,v130,v130,v131,v132,v132,v132) {"function":"f34"}
  v134:u64 = const() {"value":1}
  v135:bool = compare.eq(v133,v134)
  branch v135 b10(v112,v113) b12(v112,v113,v115,v116,v118)
block b10(v136:readbuf,v137:mutbuf)
  v154:u64 = const() {"value":67}
  v155:u64 = call(v137,v154) {"function":"f35"}
  ret(v155)
block b12(v156:readbuf,v157:mutbuf,v159:u64,v160:u64,v162:u64)
  v165:u64 = const() {"value":456}
  v166:u64 = call(v157,v165,v159) {"function":"f36"}
  v167:u64 = const() {"value":464}
  v168:u64 = call(v157,v167,v160) {"function":"f36"}
  v169:u64 = const() {"value":472}
  v170:u64 = call(v157,v169,v162) {"function":"f36"}
  v171:u64 = const() {"value":0}
  ret(v171)
end
fn f112(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":464}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v2,v7)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  v10:u8 = buffer.load(v1,v9)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:bool = compare.ne(v6,v11)
  branch v12 b1(v0,v1) b2(v0,v1,v2,v6)
block b1(v13:readbuf,v14:mutbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64)
  v22:u64 = const() {"value":456}
  v23:u64 = call(v18,v22) {"function":"f39"}
  v24:u64 = call(v18,v19) {"function":"f39"}
  v25:u64 = const() {"value":0}
  jump b3(v17,v18,v20,v23,v24,v25)
block b3(v26:readbuf,v27:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64)
  v33:bool = compare.lt(v32,v29)
  branch v33 b4(v26,v27,v29,v30,v31,v32) b5(v26,v27)
block b4(v34:readbuf,v35:mutbuf,v37:u64,v38:u64,v39:u64,v40:u64)
  v48:u64 = int.add.wrap(v38,v40)
  v49:usize = int.cast(v48) {"mode":"wrap"}
  v50:u8 = buffer.load(v34,v49)
  v51:u64 = int.cast(v50) {"mode":"wrap"}
  v52:u64 = int.add.wrap(v39,v40)
  v53:usize = int.cast(v52) {"mode":"wrap"}
  v54:u8 = buffer.load(v34,v53)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:bool = compare.ne(v51,v55)
  branch v56 b6(v34,v35) b7(v34,v35,v37,v38,v39,v40)
block b5(v41:readbuf,v42:mutbuf)
  v74:u64 = const() {"value":1}
  ret(v74)
block b6(v57:readbuf,v58:mutbuf)
  v71:u64 = const() {"value":0}
  ret(v71)
block b7(v64:readbuf,v65:mutbuf,v67:u64,v68:u64,v69:u64,v70:u64)
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v70,v72)
  jump b3(v64,v65,v67,v68,v69,v73)
end
fn f113(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5)
block b1(v7:readbuf,v8:mutbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v14:readbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64)
  v22:u64 = const() {"value":472}
  v23:u64 = call(v15,v22) {"function":"f39"}
  jump b3(v14,v15,v16,v17,v18,v19,v23)
block b3(v24:readbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64,v31:u64)
  v32:bool = compare.lt(v29,v28)
  branch v32 b4(v24,v25,v26,v27,v28,v29,v31) b5(v24,v25,v28)
block b4(v33:readbuf,v34:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64,v40:u64)
  v49:u64 = int.mul.wrap(v38,v36)
  v50:u64 = int.add.wrap(v35,v49)
  v51:u64 = const() {"value":16}
  v52:u64 = int.add.wrap(v50,v51)
  v53:u64 = call(v34,v52) {"function":"f39"}
  v54:bool = compare.eq(v53,v40)
  branch v54 b6(v33,v34,v35,v36,v37,v38,v50,v40) b10(v33,v34,v35,v36,v37,v38,v40)
block b5(v41:readbuf,v42:mutbuf,v45:u64)
  ret(v45)
block b6(v55:readbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v71:u64 = call(v55,v56,v61) {"function":"f112"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b8(v55,v56,v60) b10(v55,v56,v57,v58,v59,v60,v62)
block b8(v74:readbuf,v75:mutbuf,v79:u64)
  ret(v79)
block b10(v90:readbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64,v97:u64)
  v98:u64 = const() {"value":1}
  v99:u64 = int.add.wrap(v95,v98)
  jump b3(v90,v91,v92,v93,v94,v99,v97)
end
fn f114(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":32}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":1}
  v8:u64 = int.sub.wrap(v7,v2)
  v9:bool = compare.ne(v6,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v2)
block b1(v10:readbuf,v11:mutbuf)
  v16:u64 = const() {"value":49}
  v17:u64 = call(v11,v16) {"function":"f35"}
  ret(v17)
block b2(v13:readbuf,v14:mutbuf,v15:u64)
  v18:u64 = call(v13,v14) {"function":"f111"}
  v19:u64 = const() {"value":40}
  v20:u64 = call(v14,v19) {"function":"f39"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.ne(v20,v21)
  branch v22 b3(v13,v14) b4(v13,v14,v15)
block b3(v23:readbuf,v24:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
block b4(v26:readbuf,v27:mutbuf,v28:u64)
  v30:u64 = const() {"value":456}
  v31:u64 = call(v27,v30) {"function":"f37"}
  v32:u64 = const() {"value":464}
  v33:u64 = call(v27,v32) {"function":"f37"}
  v34:u64 = call(v26,v31,v33) {"function":"f115"}
  v35:u64 = const() {"value":1}
  v36:bool = compare.eq(v34,v35)
  branch v36 b5(v26,v27) b6(v26,v27,v28)
block b5(v37:readbuf,v38:mutbuf)
  v43:u64 = const() {"value":67}
  v44:u64 = call(v38,v43) {"function":"f35"}
  ret(v44)
block b6(v40:readbuf,v41:mutbuf,v42:u64)
  v45:u64 = const() {"value":0}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v42,v46)
  branch v47 b7(v40,v41) b8(v40,v41,v45)
block b7(v48:readbuf,v49:mutbuf)
  v59:usize = const() {"value":64}
  v60:u8 = buffer.load(v49,v59)
  v61:u64 = int.cast(v60) {"mode":"wrap"}
  v62:u64 = const() {"value":192}
  v63:bool = compare.ge(v61,v62)
  branch v63 b9(v48,v49) b10(v48,v49,v61)
block b8(v53:readbuf,v54:mutbuf,v56:u64)
  v170:usize = const() {"value":432}
  v171:u8 = buffer.load(v54,v170)
  v172:u64 = int.cast(v171) {"mode":"wrap"}
  v173:u64 = const() {"value":0}
  v174:bool = compare.eq(v172,v173)
  branch v174 b20(v53,v54) b25(v53,v54,v56)
block b9(v64:readbuf,v65:mutbuf)
  v74:u64 = const() {"value":2}
  v75:u64 = call(v65,v74) {"function":"f35"}
  ret(v75)
block b10(v69:readbuf,v70:mutbuf,v72:u64)
  v76:u64 = const() {"value":4096}
  v77:u64 = const() {"value":320}
  v78:u64 = int.mul.wrap(v72,v77)
  v79:u64 = int.add.wrap(v76,v78)
  v81:usize = const() {"value":48}
  v82:u8 = buffer.load(v70,v81)
  v83:u64 = int.cast(v82) {"mode":"wrap"}
  v84:u64 = const() {"value":0}
  v85:bool = compare.eq(v83,v84)
  branch v85 b11(v69,v70,v72,v79) b12(v69,v70,v72,v79,v85)
block b11(v86:readbuf,v87:mutbuf,v89:u64,v90:u64)
  v99:usize = const() {"value":432}
  v100:u8 = buffer.load(v87,v99)
  v101:u64 = int.cast(v100) {"mode":"wrap"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.eq(v101,v102)
  jump b12(v86,v87,v89,v90,v103)
block b12(v92:readbuf,v93:mutbuf,v95:u64,v96:u64,v97:bool)
  branch v97 b13(v92,v93,v95,v96) b14(v92,v93,v95,v96)
block b13(v104:readbuf,v105:mutbuf,v107:u64,v108:u64)
  v116:u64 = const() {"value":4336}
  v117:u64 = const() {"value":320}
  v118:u64 = call(v104,v105,v116,v117,v107) {"function":"f113"}
  v119:bool = compare.ne(v118,v107)
  branch v119 b15(v104,v105) b16(v104,v105,v107,v108)
block b14(v109:readbuf,v110:mutbuf,v112:u64,v113:u64)
  v147:u64 = const() {"value":240}
  v148:u64 = int.add.wrap(v113,v147)
  v149:u64 = call(v109,v110,v148) {"function":"f112"}
  v150:u64 = const() {"value":1}
  v151:bool = compare.ne(v149,v150)
  branch v151 b17(v109,v110) b25(v109,v110,v112)
block b15(v120:readbuf,v121:mutbuf)
  v130:u64 = const() {"value":67}
  v131:u64 = call(v121,v130) {"function":"f35"}
  ret(v131)
block b16(v125:readbuf,v126:mutbuf,v128:u64,v129:u64)
  v132:u64 = const() {"value":240}
  v133:u64 = int.add.wrap(v129,v132)
  v134:u64 = const() {"value":456}
  v135:u64 = call(v126,v134) {"function":"f37"}
  v136:u64 = call(v126,v133,v135) {"function":"f36"}
  v137:u64 = const() {"value":248}
  v138:u64 = int.add.wrap(v129,v137)
  v139:u64 = const() {"value":464}
  v140:u64 = call(v126,v139) {"function":"f37"}
  v141:u64 = call(v126,v138,v140) {"function":"f36"}
  v142:u64 = const() {"value":256}
  v143:u64 = int.add.wrap(v129,v142)
  v144:u64 = const() {"value":472}
  v145:u64 = call(v126,v144) {"function":"f37"}
  v146:u64 = call(v126,v143,v145) {"function":"f36"}
  jump b25(v125,v126,v128)
block b17(v152:readbuf,v153:mutbuf)
  v162:u64 = const() {"value":67}
  v163:u64 = call(v153,v162) {"function":"f35"}
  ret(v163)
block b20(v175:readbuf,v176:mutbuf)
  v187:u64 = const() {"value":4336}
  v188:u64 = const() {"value":320}
  v189:u64 = const() {"value":1024}
  v190:u64 = call(v176,v189) {"function":"f37"}
  v191:u64 = call(v175,v176,v187,v188,v190) {"function":"f113"}
  v192:u64 = call(v176,v189) {"function":"f37"}
  v193:bool = compare.eq(v191,v192)
  branch v193 b22(v175,v176) b25(v175,v176,v191)
block b22(v194:readbuf,v195:mutbuf)
  v204:u64 = const() {"value":23}
  v205:u64 = call(v195,v204) {"function":"f35"}
  ret(v205)
block b25(v211:readbuf,v212:mutbuf,v214:u64)
  v216:u64 = call(v211,v212) {"function":"f30"}
  ret(v214)
end
fn f115(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":5}
  v4:u64 = const() {"value":500136108641}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v3,v4,v5,v5,v5) {"function":"f34"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:readbuf)
  v15:u64 = const() {"value":1}
  ret(v15)
block b2(v12:readbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":6}
  v17:u64 = const() {"value":109330211561827}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v12,v13,v14,v16,v17,v18,v18,v18) {"function":"f34"}
  v20:u64 = const() {"value":1}
  v21:bool = compare.eq(v19,v20)
  branch v21 b3(v12) b4(v12,v13,v14)
block b3(v22:readbuf)
  v28:u64 = const() {"value":1}
  ret(v28)
block b4(v25:readbuf,v26:u64,v27:u64)
  v29:u64 = const() {"value":6}
  v30:u64 = const() {"value":109330211561837}
  v31:u64 = const() {"value":0}
  v32:u64 = call(v25,v26,v27,v29,v30,v31,v31,v31) {"function":"f34"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  branch v34 b5(v25) b6(v25,v26,v27)
block b5(v35:readbuf)
  v41:u64 = const() {"value":1}
  ret(v41)
block b6(v38:readbuf,v39:u64,v40:u64)
  v42:u64 = const() {"value":4}
  v43:u64 = const() {"value":1701147238}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v38,v39,v40,v42,v43,v44,v44,v44) {"function":"f34"}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v45,v46)
  branch v47 b7(v38) b8(v38,v39,v40)
block b7(v48:readbuf)
  v54:u64 = const() {"value":1}
  ret(v54)
block b8(v51:readbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":6}
  v56:u64 = const() {"value":133523611411821}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v51,v52,v53,v55,v56,v57,v57,v57) {"function":"f34"}
  v59:u64 = const() {"value":1}
  v60:bool = compare.eq(v58,v59)
  branch v60 b9(v51) b10(v51,v52,v53)
block b9(v61:readbuf)
  v67:u64 = const() {"value":1}
  ret(v67)
block b10(v64:readbuf,v65:u64,v66:u64)
  v68:u64 = const() {"value":7}
  v69:u64 = const() {"value":28559193597109613}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v64,v65,v66,v68,v69,v70,v70,v70) {"function":"f34"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b11(v64) b12(v64,v65,v66)
block b11(v74:readbuf)
  v80:u64 = const() {"value":1}
  ret(v80)
block b12(v77:readbuf,v78:u64,v79:u64)
  v81:u64 = const() {"value":6}
  v82:u64 = const() {"value":127979077068141}
  v83:u64 = const() {"value":0}
  v84:u64 = call(v77,v78,v79,v81,v82,v83,v83,v83) {"function":"f34"}
  v85:u64 = const() {"value":1}
  v86:bool = compare.eq(v84,v85)
  v87:u64 = select(v86,v85,v83)
  ret(v87)
end
fn f116(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":260}
  v5:bool = compare.eq(v2,v4)
  v6:u64 = const() {"value":1}
  v7:u64 = select(v5,v6,v3)
  v9:usize = const() {"value":32}
  v10:u8 = buffer.load(v1,v9)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:bool = compare.ne(v11,v7)
  branch v12 b1(v0,v1) b2(v0,v1)
block b1(v13:readbuf,v14:mutbuf)
  v21:u64 = const() {"value":48}
  v22:u64 = call(v14,v21) {"function":"f35"}
  ret(v22)
block b2(v17:readbuf,v18:mutbuf)
  v23:u64 = call(v17,v18) {"function":"f111"}
  v24:u64 = const() {"value":40}
  v25:u64 = call(v18,v24) {"function":"f39"}
  v26:u64 = const() {"value":0}
  v27:bool = compare.ne(v25,v26)
  branch v27 b3(v17,v18) b4(v17,v18)
block b3(v28:readbuf,v29:mutbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b4(v32:readbuf,v33:mutbuf)
  v37:u64 = const() {"value":472}
  v38:u64 = call(v33,v37) {"function":"f39"}
  v39:u64 = const() {"value":2654435761}
  v40:u64 = int.mul.wrap(v38,v39)
  v41:u64 = const() {"value":4294967295}
  v42:u64 = bit.and(v40,v41)
  v43:u64 = const() {"value":20}
  v44:u64 = int.shr.checked(v42,v43)
  v45:u64 = const() {"value":0}
  jump b5(v32,v33,v44,v45)
block b5(v46:readbuf,v47:mutbuf,v50:u64,v51:u64)
  v54:u64 = const() {"value":4096}
  v55:bool = compare.lt(v51,v54)
  branch v55 b6(v46,v47,v50,v51) b7(v46,v47)
block b6(v56:readbuf,v57:mutbuf,v60:u64,v61:u64)
  v72:u64 = const() {"value":2866176}
  v73:u64 = const() {"value":24}
  v74:u64 = int.mul.wrap(v60,v73)
  v75:u64 = int.add.wrap(v72,v74)
  v76:u64 = const() {"value":8}
  v77:u64 = int.add.wrap(v75,v76)
  v78:usize = int.cast(v77) {"mode":"wrap"}
  v79:u8 = buffer.load(v57,v78)
  v80:u64 = int.cast(v79) {"mode":"wrap"}
  v81:u64 = const() {"value":0}
  v82:bool = compare.eq(v80,v81)
  branch v82 b8(v56,v57,v75) b9(v56,v57,v60,v61,v75)
block b7(v64:readbuf,v65:mutbuf)
  v167:u64 = const() {"value":37}
  v168:u64 = call(v65,v167) {"function":"f35"}
  ret(v168)
block b8(v83:readbuf,v84:mutbuf,v89:u64)
  v99:u64 = const() {"value":480}
  v100:u64 = call(v84,v99) {"function":"f39"}
  v101:u64 = const() {"value":4096}
  v102:bool = compare.ge(v100,v101)
  branch v102 b10(v83,v84) b11(v83,v84,v89,v100)
block b9(v91:readbuf,v92:mutbuf,v95:u64,v96:u64,v97:u64)
  v139:u64 = call(v91,v92,v97) {"function":"f112"}
  v140:u64 = const() {"value":1}
  v141:bool = compare.eq(v139,v140)
  branch v141 b12(v91,v92,v97) b13(v91,v92,v95,v96)
block b10(v103:readbuf,v104:mutbuf)
  v119:u64 = const() {"value":37}
  v120:u64 = call(v104,v119) {"function":"f35"}
  ret(v120)
block b11(v111:readbuf,v112:mutbuf,v117:u64,v118:u64)
  v121:u64 = const() {"value":456}
  v122:u64 = call(v112,v121) {"function":"f39"}
  v123:u64 = call(v112,v117,v122) {"function":"f36"}
  v124:u64 = const() {"value":8}
  v125:u64 = int.add.wrap(v117,v124)
  v127:usize = const() {"value":464}
  v128:u8 = buffer.load(v112,v127)
  v129:u64 = int.cast(v128) {"mode":"wrap"}
  v130:u64 = call(v112,v125,v129) {"function":"f36"}
  v131:u64 = const() {"value":16}
  v132:u64 = int.add.wrap(v117,v131)
  v133:u64 = call(v112,v132,v118) {"function":"f36"}
  v134:u64 = const() {"value":480}
  v135:u64 = const() {"value":1}
  v136:u64 = int.add.wrap(v118,v135)
  v137:u64 = call(v112,v134,v136) {"function":"f36"}
  v138:u64 = call(v111,v112) {"function":"f30"}
  ret(v118)
block b12(v142:readbuf,v143:mutbuf,v148:u64)
  v158:u64 = const() {"value":16}
  v159:u64 = int.add.wrap(v148,v158)
  v160:u64 = call(v143,v159) {"function":"f39"}
  v161:u64 = call(v142,v143) {"function":"f30"}
  ret(v160)
block b13(v150:readbuf,v151:mutbuf,v154:u64,v155:u64)
  v162:u64 = const() {"value":1}
  v163:u64 = int.add.wrap(v154,v162)
  v164:u64 = const() {"value":4095}
  v165:u64 = bit.and(v163,v164)
  v166:u64 = int.add.wrap(v155,v162)
  jump b5(v150,v151,v165,v166)
end
fn f117(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"f39"}
  jump b1(v0,v1,v3)
block b1(v4:readbuf,v5:mutbuf,v6:u64)
  v7:usize = buffer.len(v4)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:bool = compare.lt(v6,v8)
  branch v9 b2(v4,v5,v6) b3(v4,v5,v6,v9)
block b2(v10:readbuf,v11:mutbuf,v12:u64)
  v18:usize = int.cast(v12) {"mode":"wrap"}
  v19:u8 = buffer.load(v10,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":32}
  v22:bool = compare.eq(v20,v21)
  jump b3(v10,v11,v12,v22)
block b3(v14:readbuf,v15:mutbuf,v16:u64,v17:bool)
  branch v17 b4(v14,v15,v16) b5(v14,v15,v16)
block b4(v23:readbuf,v24:mutbuf,v25:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v25,v29)
  jump b1(v23,v24,v30)
block b5(v26:readbuf,v27:mutbuf,v28:u64)
  v31:usize = buffer.len(v26)
  v32:u64 = int.cast(v31) {"mode":"wrap"}
  v33:bool = compare.lt(v28,v32)
  branch v33 b6(v26,v27,v28) b14(v26,v27)
block b6(v34:readbuf,v35:mutbuf,v36:u64)
  v40:usize = int.cast(v36) {"mode":"wrap"}
  v41:u8 = buffer.load(v34,v40)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":58}
  v44:bool = compare.eq(v42,v43)
  v45:u64 = const() {"value":44}
  v46:bool = compare.eq(v42,v45)
  v47:bool = bool.or(v44,v46)
  branch v47 b8(v34,v35) b9(v34,v35,v42)
block b8(v48:readbuf,v49:mutbuf)
  v56:u64 = const() {"value":1}
  ret(v56)
block b9(v52:readbuf,v53:mutbuf,v55:u64)
  v57:u64 = const() {"value":8}
  v58:u64 = call(v53,v57) {"function":"f39"}
  v59:u64 = const() {"value":95}
  v60:bool = compare.eq(v58,v59)
  branch v60 b10(v52,v53,v55) b11(v52,v53,v60)
block b10(v61:readbuf,v62:mutbuf,v64:u64)
  v71:u64 = const() {"value":61}
  v72:bool = compare.eq(v64,v71)
  jump b11(v61,v62,v72)
block b11(v66:readbuf,v67:mutbuf,v70:bool)
  branch v70 b12(v66,v67) b14(v66,v67)
block b12(v73:readbuf,v74:mutbuf)
  v81:u64 = const() {"value":2}
  ret(v81)
block b14(v82:readbuf,v83:mutbuf)
  v85:u64 = const() {"value":0}
  ret(v85)
end
fn f118(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":32}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2)
block b1(v9:readbuf,v10:mutbuf)
  v15:u64 = const() {"value":48}
  v16:u64 = call(v10,v15) {"function":"f35"}
  ret(v16)
block b2(v12:readbuf,v13:mutbuf,v14:u64)
  v17:u64 = call(v12,v13) {"function":"f111"}
  v18:u64 = const() {"value":40}
  v19:u64 = call(v13,v18) {"function":"f39"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.ne(v19,v20)
  branch v21 b3(v12,v13) b4(v12,v13,v14)
block b3(v22:readbuf,v23:mutbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
block b4(v25:readbuf,v26:mutbuf,v27:u64)
  v29:u64 = const() {"value":488}
  v30:u64 = call(v26,v29) {"function":"f37"}
  v31:u64 = const() {"value":1004304}
  v32:u64 = const() {"value":24}
  v33:u64 = call(v25,v26,v31,v32,v30) {"function":"f113"}
  v34:u64 = const() {"value":1}
  v35:bool = compare.eq(v27,v34)
  branch v35 b5(v25,v26,v30,v33) b6(v25,v26,v30,v33)
block b5(v36:readbuf,v37:mutbuf,v39:u64,v40:u64)
  v46:bool = compare.ne(v40,v39)
  v47:u64 = const() {"value":256}
  v48:bool = compare.ge(v39,v47)
  v49:bool = bool.or(v46,v48)
  branch v49 b7(v36,v37) b8(v36,v37,v39,v40)
block b6(v41:readbuf,v42:mutbuf,v44:u64,v45:u64)
  v83:bool = compare.eq(v45,v44)
  branch v83 b9(v41,v42) b11(v41,v42,v45)
block b7(v50:readbuf,v51:mutbuf)
  v60:u64 = const() {"value":11}
  v61:u64 = call(v51,v60) {"function":"f35"}
  ret(v61)
block b8(v55:readbuf,v56:mutbuf,v58:u64,v59:u64)
  v62:u64 = const() {"value":1004304}
  v63:u64 = const() {"value":24}
  v64:u64 = int.mul.wrap(v58,v63)
  v65:u64 = int.add.wrap(v62,v64)
  v66:u64 = const() {"value":456}
  v67:u64 = call(v56,v66) {"function":"f37"}
  v68:u64 = call(v56,v65,v67) {"function":"f36"}
  v69:u64 = const() {"value":8}
  v70:u64 = int.add.wrap(v65,v69)
  v71:u64 = const() {"value":464}
  v72:u64 = call(v56,v71) {"function":"f37"}
  v73:u64 = call(v56,v70,v72) {"function":"f36"}
  v74:u64 = const() {"value":16}
  v75:u64 = int.add.wrap(v65,v74)
  v76:u64 = const() {"value":472}
  v77:u64 = call(v56,v76) {"function":"f37"}
  v78:u64 = call(v56,v75,v77) {"function":"f36"}
  v79:u64 = const() {"value":488}
  v80:u64 = const() {"value":1}
  v81:u64 = int.add.wrap(v58,v80)
  v82:u64 = call(v56,v79,v81) {"function":"f36"}
  jump b11(v55,v56,v59)
block b9(v84:readbuf,v85:mutbuf)
  v94:u64 = const() {"value":19}
  v95:u64 = call(v85,v94) {"function":"f35"}
  ret(v95)
block b11(v96:readbuf,v97:mutbuf,v100:u64)
  v101:u64 = call(v96,v97) {"function":"f30"}
  ret(v100)
end
fn f119(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"f39"}
  v4:u64 = const() {"value":8}
  v5:u64 = call(v1,v4) {"function":"f39"}
  v6:u64 = const() {"value":16}
  v7:u64 = call(v1,v6) {"function":"f37"}
  v8:u64 = const() {"value":24}
  v9:u64 = call(v1,v8) {"function":"f39"}
  v11:usize = const() {"value":32}
  v12:u8 = buffer.load(v1,v11)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":120}
  v15:u64 = call(v1,v14) {"function":"f39"}
  v16:u64 = const() {"value":488}
  v17:u64 = call(v1,v16,v2) {"function":"f36"}
  v18:u64 = const() {"value":1}
  jump b1(v0,v1,v3,v5,v7,v9,v13,v15,v18)
block b1(v19:readbuf,v20:mutbuf,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64)
  v29:u64 = const() {"value":1}
  v30:bool = compare.eq(v27,v29)
  branch v30 b3(v19,v20,v21,v22,v23,v24,v25,v26,v27,v30) b2(v19,v20,v21,v22,v23,v24,v25,v26,v27)
block b2(v31:readbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64)
  v53:u64 = const() {"value":8}
  v54:u64 = call(v32,v53) {"function":"f39"}
  v55:u64 = const() {"value":310}
  v56:bool = compare.ne(v54,v55)
  jump b3(v31,v32,v33,v34,v35,v36,v37,v38,v39,v56)
block b3(v42:readbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64,v52:bool)
  branch v52 b5(v42,v43,v44,v45,v46,v47,v48,v49,v50,v52) b4(v42,v43,v44,v45,v46,v47,v48,v49,v50)
block b4(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v79:u64 = call(v57,v58) {"function":"f117"}
  v80:u64 = const() {"value":0}
  v81:bool = compare.ne(v79,v80)
  jump b5(v57,v58,v59,v60,v61,v62,v63,v64,v65,v81)
block b5(v68:readbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v78:bool)
  branch v78 b6(v68,v69,v70,v71,v72,v73,v74,v75,v76) b7(v68,v69,v70,v71,v72,v73,v74,v75,v76,v78)
block b6(v82:readbuf,v83:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64)
  v104:u64 = const() {"value":40}
  v105:u64 = call(v83,v104) {"function":"f39"}
  v106:u64 = const() {"value":0}
  v107:bool = compare.eq(v105,v106)
  jump b7(v82,v83,v84,v85,v86,v87,v88,v89,v90,v107)
block b7(v93:readbuf,v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v103:bool)
  branch v103 b8(v93,v94,v95,v96,v97,v98,v99,v100,v101) b9(v93,v94,v95,v96,v97,v98,v99,v100)
block b8(v108:readbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v128:u64 = const() {"value":0}
  v129:bool = compare.eq(v116,v128)
  branch v129 b10(v108,v109,v110,v111,v112,v113,v114,v115) b11(v108,v109,v110,v111,v112,v113,v114,v115,v129)
block b9(v118:readbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64)
  v308:u64 = const() {"value":0}
  v309:u64 = call(v119,v308,v120) {"function":"f38"}
  v310:u64 = const() {"value":8}
  v311:u64 = call(v119,v310,v121) {"function":"f38"}
  v312:u64 = const() {"value":16}
  v313:u64 = call(v119,v312,v122) {"function":"f36"}
  v314:u64 = const() {"value":24}
  v315:u64 = call(v119,v314,v123) {"function":"f38"}
  v317:usize = const() {"value":32}
  v318:u8 = int.cast(v124) {"mode":"wrap"}
  _ = buffer.store(v119,v317,v318)
  v319:u64 = const() {"value":120}
  v320:u64 = call(v119,v319,v125) {"function":"f38"}
  ret(v308)
block b10(v130:readbuf,v131:mutbuf,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64)
  v152:u64 = const() {"value":8}
  v153:u64 = call(v131,v152) {"function":"f39"}
  v154:u64 = const() {"value":309}
  v155:bool = compare.eq(v153,v154)
  jump b11(v130,v131,v132,v133,v134,v135,v136,v137,v155)
block b11(v141:readbuf,v142:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v151:bool)
  branch v151 b12(v141,v142,v143,v144,v145,v146,v147,v148) b13(v141,v142,v143,v144,v145,v146,v147,v148,v151)
block b12(v156:readbuf,v157:mutbuf,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64)
  v178:u64 = call(v156,v157) {"function":"f117"}
  v179:u64 = const() {"value":0}
  v180:bool = compare.eq(v178,v179)
  jump b13(v156,v157,v158,v159,v160,v161,v162,v163,v180)
block b13(v167:readbuf,v168:mutbuf,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64,v174:u64,v177:bool)
  branch v177 b14(v167,v168,v169,v170,v171,v172,v173,v174) b16(v167,v168,v169,v170,v171,v172,v173,v174)
block b14(v181:readbuf,v182:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64)
  v201:u64 = call(v181,v182) {"function":"f30"}
  v202:u64 = const() {"value":1}
  v203:u64 = call(v181,v182,v202) {"function":"f118"}
  jump b16(v181,v182,v183,v184,v185,v186,v187,v188)
block b16(v204:readbuf,v205:mutbuf,v206:u64,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64)
  v214:u64 = const() {"value":0}
  v215:u64 = call(v205,v214) {"function":"f39"}
  jump b17(v204,v205,v206,v207,v208,v209,v210,v211,v214,v215)
block b17(v216:readbuf,v217:mutbuf,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64)
  v226:usize = buffer.len(v216)
  v227:u64 = int.cast(v226) {"mode":"wrap"}
  v228:bool = compare.lt(v225,v227)
  branch v228 b18(v216,v217,v218,v219,v220,v221,v222,v223,v224,v225) b19(v216,v217,v218,v219,v220,v221,v222,v223,v224,v225,v228)
block b18(v229:readbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64,v238:u64)
  v251:usize = int.cast(v238) {"mode":"wrap"}
  v252:u8 = buffer.load(v229,v251)
  v253:u64 = int.cast(v252) {"mode":"wrap"}
  v254:u64 = const() {"value":10}
  v255:bool = compare.ne(v253,v254)
  jump b19(v229,v230,v231,v232,v233,v234,v235,v236,v237,v238,v255)
block b19(v240:readbuf,v241:mutbuf,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:bool)
  branch v250 b20(v240,v241,v242,v243,v244,v245,v246,v247,v248,v249) b21(v240,v241,v242,v243,v244,v245,v246,v247,v248,v249)
block b20(v256:readbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64)
  v276:u64 = const() {"value":1}
  v277:u64 = int.add.wrap(v265,v276)
  jump b17(v256,v257,v258,v259,v260,v261,v262,v263,v264,v277)
block b21(v266:readbuf,v267:mutbuf,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64)
  v278:usize = buffer.len(v266)
  v279:u64 = int.cast(v278) {"mode":"wrap"}
  v280:bool = compare.eq(v275,v279)
  branch v280 b22(v266,v267) b23(v266,v267,v268,v269,v270,v271,v272,v273,v274,v275)
block b22(v281:readbuf,v282:mutbuf)
  v301:u64 = const() {"value":46}
  v302:u64 = call(v282,v301) {"function":"f35"}
  ret(v302)
block b23(v291:readbuf,v292:mutbuf,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64)
  v303:u64 = const() {"value":0}
  v304:u64 = const() {"value":1}
  v305:u64 = int.add.wrap(v300,v304)
  v306:u64 = call(v292,v303,v305) {"function":"f38"}
  v307:u64 = call(v291,v292) {"function":"f30"}
  jump b1(v291,v292,v293,v294,v295,v296,v297,v298,v299)
end
fn f120(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":640}
  v3:u64 = const() {"value":0}
  v4:u64 = call(v1,v2,v3) {"function":"f36"}
  v5:u64 = const() {"value":648}
  v6:u64 = call(v1,v5,v3) {"function":"f36"}
  v7:u64 = const() {"value":8}
  v8:u64 = call(v1,v7) {"function":"f39"}
  v9:u64 = const() {"value":397}
  v10:bool = compare.ne(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1)
block b1(v11:readbuf,v12:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v13:readbuf,v14:mutbuf)
  v16:u64 = const() {"value":640}
  v17:u64 = const() {"value":1}
  v18:u64 = call(v14,v16,v17) {"function":"f36"}
  v19:u64 = call(v13,v14) {"function":"f30"}
  v20:u64 = call(v14) {"function":"f28"}
  v21:u64 = const() {"value":40}
  v22:u64 = call(v13,v14,v21) {"function":"f27"}
  v23:u64 = const() {"value":0}
  jump b3(v13,v14,v23)
block b3(v24:readbuf,v25:mutbuf,v26:u64)
  v28:u64 = const() {"value":8}
  v29:u64 = call(v25,v28) {"function":"f39"}
  v30:u64 = const() {"value":41}
  v31:bool = compare.ne(v29,v30)
  branch v31 b4(v24,v25,v26) b5(v24,v25,v26,v31)
block b4(v32:readbuf,v33:mutbuf,v34:u64)
  v42:u64 = const() {"value":40}
  v43:u64 = call(v33,v42) {"function":"f39"}
  v44:u64 = const() {"value":0}
  v45:bool = compare.eq(v43,v44)
  jump b5(v32,v33,v34,v45)
block b5(v37:readbuf,v38:mutbuf,v39:u64,v41:bool)
  branch v41 b6(v37,v38,v39) b7(v37,v38,v39)
block b6(v46:readbuf,v47:mutbuf,v48:u64)
  v54:u64 = const() {"value":128}
  v55:bool = compare.ge(v48,v54)
  branch v55 b9(v46,v47,v48,v55) b8(v46,v47,v48)
block b7(v50:readbuf,v51:mutbuf,v52:u64)
  v178:u64 = const() {"value":41}
  v179:u64 = call(v50,v51,v178) {"function":"f27"}
  v180:u64 = const() {"value":10}
  v181:u64 = call(v50,v51,v180) {"function":"f27"}
  v182:u64 = const() {"value":0}
  v183:bool = compare.eq(v52,v182)
  branch v183 b24(v50,v51,v52,v183) b23(v50,v51,v52)
block b8(v56:readbuf,v57:mutbuf,v58:u64)
  v67:usize = const() {"value":32}
  v68:u8 = buffer.load(v57,v67)
  v69:u64 = int.cast(v68) {"mode":"wrap"}
  v70:u64 = const() {"value":0}
  v71:bool = compare.ne(v69,v70)
  jump b9(v56,v57,v58,v71)
block b9(v61:readbuf,v62:mutbuf,v63:u64,v65:bool)
  branch v65 b10(v61,v62) b11(v61,v62,v63)
block b10(v72:readbuf,v73:mutbuf)
  v80:u64 = const() {"value":68}
  v81:u64 = call(v73,v80) {"function":"f35"}
  ret(v81)
block b11(v76:readbuf,v77:mutbuf,v78:u64)
  v82:u64 = call(v76,v77) {"function":"f111"}
  v83:u64 = const() {"value":40}
  v84:u64 = call(v77,v83) {"function":"f39"}
  v85:u64 = const() {"value":0}
  v86:bool = compare.ne(v84,v85)
  branch v86 b12(v76,v77) b13(v76,v77,v78)
block b12(v87:readbuf,v88:mutbuf)
  v95:u64 = const() {"value":0}
  ret(v95)
block b13(v91:readbuf,v92:mutbuf,v93:u64)
  v96:u64 = const() {"value":1010448}
  v97:u64 = const() {"value":48}
  v98:u64 = call(v91,v92,v96,v97,v93) {"function":"f113"}
  v99:bool = compare.ne(v98,v93)
  branch v99 b14(v91,v92) b15(v91,v92,v93)
block b14(v100:readbuf,v101:mutbuf)
  v108:u64 = const() {"value":68}
  v109:u64 = call(v101,v108) {"function":"f35"}
  ret(v109)
block b15(v104:readbuf,v105:mutbuf,v106:u64)
  v110:u64 = const() {"value":456}
  v111:u64 = call(v105,v110) {"function":"f37"}
  v112:u64 = const() {"value":464}
  v113:u64 = call(v105,v112) {"function":"f37"}
  v114:u64 = call(v104,v111,v113) {"function":"f124"}
  v115:u64 = const() {"value":1}
  v116:bool = compare.eq(v114,v115)
  branch v116 b16(v104,v105) b17(v104,v105,v106)
block b16(v117:readbuf,v118:mutbuf)
  v125:u64 = const() {"value":68}
  v126:u64 = call(v118,v125) {"function":"f35"}
  ret(v126)
block b17(v121:readbuf,v122:mutbuf,v123:u64)
  v127:u64 = const() {"value":1010448}
  v128:u64 = const() {"value":48}
  v129:u64 = int.mul.wrap(v123,v128)
  v130:u64 = int.add.wrap(v127,v129)
  v131:u64 = const() {"value":456}
  v132:u64 = call(v122,v131) {"function":"f37"}
  v133:u64 = call(v122,v130,v132) {"function":"f36"}
  v134:u64 = const() {"value":8}
  v135:u64 = int.add.wrap(v130,v134)
  v136:u64 = const() {"value":464}
  v137:u64 = call(v122,v136) {"function":"f37"}
  v138:u64 = call(v122,v135,v137) {"function":"f36"}
  v139:u64 = const() {"value":16}
  v140:u64 = int.add.wrap(v130,v139)
  v141:u64 = const() {"value":472}
  v142:u64 = call(v122,v141) {"function":"f37"}
  v143:u64 = call(v122,v140,v142) {"function":"f36"}
  v144:u64 = call(v121,v122) {"function":"f30"}
  v145:u64 = const() {"value":1}
  v146:u64 = int.add.wrap(v123,v145)
  v147:u64 = call(v122,v134) {"function":"f39"}
  v148:u64 = const() {"value":41}
  v149:bool = compare.ne(v147,v148)
  branch v149 b18(v121,v122,v146) b3(v121,v122,v146)
block b18(v150:readbuf,v151:mutbuf,v152:u64)
  v158:u64 = const() {"value":44}
  v159:u64 = call(v150,v151,v158) {"function":"f27"}
  v160:u64 = const() {"value":8}
  v161:u64 = call(v151,v160) {"function":"f39"}
  v162:u64 = const() {"value":41}
  v163:bool = compare.eq(v161,v162)
  branch v163 b20(v150,v151) b3(v150,v151,v152)
block b20(v164:readbuf,v165:mutbuf)
  v172:u64 = const() {"value":68}
  v173:u64 = call(v165,v172) {"function":"f35"}
  ret(v173)
block b23(v184:readbuf,v185:mutbuf,v186:u64)
  v195:usize = const() {"value":232}
  v196:u8 = buffer.load(v185,v195)
  v197:u64 = int.cast(v196) {"mode":"wrap"}
  v198:u64 = const() {"value":2}
  v199:bool = compare.eq(v197,v198)
  jump b24(v184,v185,v186,v199)
block b24(v189:readbuf,v190:mutbuf,v191:u64,v193:bool)
  branch v193 b25(v189,v190) b26(v189,v190,v191)
block b25(v200:readbuf,v201:mutbuf)
  v208:u64 = const() {"value":68}
  v209:u64 = call(v201,v208) {"function":"f35"}
  ret(v209)
block b26(v204:readbuf,v205:mutbuf,v206:u64)
  v211:u64 = const() {"value":1}
  v212:usize = const() {"value":232}
  v213:u8 = const() {"value":1}
  _ = buffer.store(v205,v212,v213)
  v214:u64 = const() {"value":648}
  v215:u64 = call(v205,v214,v206) {"function":"f36"}
  v216:u64 = int.add.wrap(v206,v211)
  v217:u64 = call(v205,v216) {"function":"f44"}
  v218:u64 = const() {"value":0}
  ret(v218)
end
fn f121(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":640}
  v4:u64 = call(v1,v3) {"function":"f37"}
  v5:bool = compare.eq(v4,v2)
  branch v5 b2(v0,v1,v2,v5) b1(v0,v1,v2)
block b1(v6:readbuf,v7:mutbuf,v8:u64)
  v23:usize = const() {"value":432}
  v24:u8 = buffer.load(v7,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":1}
  v27:bool = compare.eq(v25,v26)
  jump b2(v6,v7,v8,v27)
block b2(v14:readbuf,v15:mutbuf,v16:u64,v21:bool)
  branch v21 b3(v14,v15) b5(v14,v15,v16)
block b3(v28:readbuf,v29:mutbuf)
  v42:u64 = const() {"value":0}
  ret(v42)
block b5(v43:readbuf,v44:mutbuf,v45:u64)
  v50:u64 = const() {"value":648}
  v51:u64 = call(v44,v50) {"function":"f37"}
  v52:bool = compare.lt(v45,v51)
  branch v52 b6(v43,v44,v45) b7(v43,v44)
block b6(v53:readbuf,v54:mutbuf,v55:u64)
  v67:u64 = const() {"value":1010448}
  v68:u64 = const() {"value":48}
  v69:u64 = int.mul.wrap(v55,v68)
  v70:u64 = int.add.wrap(v67,v69)
  v71:u64 = const() {"value":456}
  v72:u64 = call(v54,v70) {"function":"f37"}
  v73:u64 = call(v54,v71,v72) {"function":"f36"}
  v74:u64 = const() {"value":464}
  v75:u64 = const() {"value":8}
  v76:u64 = int.add.wrap(v70,v75)
  v77:u64 = call(v54,v76) {"function":"f37"}
  v78:u64 = call(v54,v74,v77) {"function":"f36"}
  v79:u64 = const() {"value":472}
  v80:u64 = const() {"value":16}
  v81:u64 = int.add.wrap(v70,v80)
  v82:u64 = call(v54,v81) {"function":"f37"}
  v83:u64 = call(v54,v79,v82) {"function":"f36"}
  v86:u64 = const() {"value":4336}
  v87:u64 = const() {"value":320}
  v89:usize = const() {"value":64}
  v90:u8 = buffer.load(v54,v89)
  v91:u64 = int.cast(v90) {"mode":"wrap"}
  v92:u64 = call(v53,v54,v86,v87,v91) {"function":"f113"}
  v93:u8 = buffer.load(v54,v89)
  v94:u64 = int.cast(v93) {"mode":"wrap"}
  v95:bool = compare.eq(v92,v94)
  branch v95 b8(v53,v54) b9(v53,v54,v55,v70,v92)
block b7(v60:readbuf,v61:mutbuf)
  v267:u64 = const() {"value":0}
  ret(v267)
block b8(v96:readbuf,v97:mutbuf)
  v110:u64 = const() {"value":68}
  v111:u64 = call(v97,v110) {"function":"f35"}
  ret(v111)
block b9(v103:readbuf,v104:mutbuf,v105:u64,v106:u64,v107:u64)
  v112:u64 = const() {"value":24}
  v113:u64 = int.add.wrap(v106,v112)
  v114:u64 = call(v104,v113,v107) {"function":"f36"}
  v115:u64 = const() {"value":4096}
  v116:u64 = const() {"value":320}
  v117:u64 = int.mul.wrap(v107,v116)
  resolved:u64 = int.add.wrap(v115,v117)
  request_at:u64 = const() {"value":1200}
  kind:u64 = call(v104,request_at) {"function":"f37"}
  zero:u64 = const() {"value":0}
  borrowed:bool = compare.ne(kind,zero)
  branch borrowed typed(v104,resolved,kind) scalar(v103,v104,v105,resolved)
block typed(work:mutbuf,record:u64,profile:u64)
  valid:bool = call(work,record,profile) {"function":"borrow_signature"}
  invalid:bool = bool.not(valid)
  reason:u64 = const() {"value":68}
  status:u64 = call(invalid,work,reason) {"function":"f110"}
  ret(status)
block scalar(found_src:readbuf,found_mem:mutbuf,found_i:u64,v118:u64)
  v119:u64 = const() {"value":184}
  v120:u64 = int.add.wrap(v118,v119)
  v121:u64 = call(found_mem,v120) {"function":"f37"}
  v122:u64 = const() {"value":1}
  v123:bool = compare.gt(v121,v122)
  branch v123 b10(found_src,found_mem) b11(found_src,found_mem,found_i,v118)
block b10(v124:readbuf,v125:mutbuf)
  v138:u64 = const() {"value":68}
  v139:u64 = call(v125,v138) {"function":"f35"}
  ret(v139)
block b11(v131:readbuf,v132:mutbuf,v133:u64,v136:u64)
  v140:u64 = const() {"value":184}
  v141:u64 = int.add.wrap(v136,v140)
  v142:u64 = call(v132,v141) {"function":"f37"}
  v143:u64 = const() {"value":1}
  v144:bool = compare.eq(v142,v143)
  branch v144 b12(v131,v132,v133,v136) b16(v131,v132,v133,v136)
block b12(v145:readbuf,v146:mutbuf,v147:u64,v150:u64)
  v159:u64 = const() {"value":32}
  v160:u64 = int.add.wrap(v150,v159)
  v161:u64 = call(v146,v160) {"function":"f37"}
  v162:u64 = call(v161) {"function":"f98"}
  v163:u64 = const() {"value":0}
  v164:bool = compare.eq(v162,v163)
  branch v164 b14(v145,v146) b16(v145,v146,v147,v150)
block b14(v165:readbuf,v166:mutbuf)
  v179:u64 = const() {"value":68}
  v180:u64 = call(v166,v179) {"function":"f35"}
  ret(v180)
block b16(v181:readbuf,v182:mutbuf,v183:u64,v186:u64)
  v188:u64 = const() {"value":0}
  jump b17(v181,v182,v183,v186,v188)
block b17(v189:readbuf,v190:mutbuf,v191:u64,v194:u64,v195:u64)
  v196:u64 = const() {"value":24}
  v197:u64 = int.add.wrap(v194,v196)
  v198:u64 = call(v190,v197) {"function":"f37"}
  v199:bool = compare.lt(v195,v198)
  branch v199 b18(v189,v190,v191,v194,v195) b19(v189,v190,v191)
block b18(v200:readbuf,v201:mutbuf,v202:u64,v205:u64,v206:u64)
  v214:u64 = const() {"value":48}
  v215:u64 = int.add.wrap(v205,v214)
  v216:u64 = const() {"value":8}
  v217:u64 = int.mul.wrap(v206,v216)
  v218:u64 = int.add.wrap(v215,v217)
  v219:u64 = call(v201,v218) {"function":"f37"}
  v220:u64 = call(v219) {"function":"f98"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  branch v222 b21(v200,v201,v202,v205,v206,v222) b20(v200,v201,v202,v205,v206)
block b19(v207:readbuf,v208:mutbuf,v209:u64)
  v265:u64 = const() {"value":1}
  v266:u64 = int.add.wrap(v209,v265)
  jump b5(v207,v208,v266)
block b20(v223:readbuf,v224:mutbuf,v225:u64,v228:u64,v229:u64)
  v239:u64 = const() {"value":48}
  v240:u64 = int.add.wrap(v228,v239)
  v241:u64 = const() {"value":8}
  v242:u64 = int.mul.wrap(v229,v241)
  v243:u64 = int.add.wrap(v240,v242)
  v244:u64 = call(v224,v243) {"function":"f37"}
  v245:u64 = const() {"value":16}
  v246:bool = compare.eq(v244,v245)
  jump b21(v223,v224,v225,v228,v229,v246)
block b21(v231:readbuf,v232:mutbuf,v233:u64,v236:u64,v237:u64,v238:bool)
  branch v238 b22(v231,v232) b23(v231,v232,v233,v236,v237)
block b22(v247:readbuf,v248:mutbuf)
  v261:u64 = const() {"value":68}
  v262:u64 = call(v248,v261) {"function":"f35"}
  ret(v262)
block b23(v254:readbuf,v255:mutbuf,v256:u64,v259:u64,v260:u64)
  v263:u64 = const() {"value":1}
  v264:u64 = int.add.wrap(v260,v263)
  jump b17(v254,v255,v256,v259,v264)
end
fn f122(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":24}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"f37"}
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":320}
  v8:u64 = int.mul.wrap(v5,v7)
  v9:u64 = int.add.wrap(v6,v8)
  v10:u64 = int.add.wrap(v9,v3)
  v11:u64 = call(v1,v10) {"function":"f37"}
  v12:u64 = const() {"value":4}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = const() {"value":16}
  v15:u64 = int.mul.wrap(v13,v14)
  v16:u64 = const() {"value":32}
  v17:u64 = int.add.wrap(v2,v16)
  v18:u64 = const() {"value":56}
  v19:u64 = call(v1,v18) {"function":"f39"}
  v20:u64 = call(v1,v17,v19) {"function":"f36"}
  v21:u64 = const() {"value":3850979413}
  v22:u64 = call(v0,v1,v21,v12) {"function":"f45"}
  v23:u64 = const() {"value":15499592}
  v24:u64 = const() {"value":3}
  v25:u64 = call(v0,v1,v23,v24) {"function":"f45"}
  v26:u64 = call(v0,v1,v15) {"function":"f24"}
  v27:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v5,v9,v11,v15,v27)
block b1(v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64)
  v36:bool = compare.lt(v35,v33)
  branch v36 b2(v28,v29,v30,v31,v32,v33,v34,v35) b3(v28,v29,v30,v31,v32,v34)
block b2(v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v44,v53)
  branch v54 b4(v37,v38,v39,v40,v41,v42,v43,v44) b6(v37,v38,v39,v40,v41,v42,v43,v44)
block b3(v45:mutbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64,v51:u64)
  v280:u64 = const() {"value":141}
  v281:u64 = const() {"value":7}
  v282:u64 = const() {"value":5}
  v283:u64 = const() {"value":0}
  v284:u64 = int.sub.wrap(v283,v51)
  v285:u64 = call(v45,v46,v280,v281,v282,v284) {"function":"f20"}
  v286:u64 = const() {"value":6}
  v287:u64 = const() {"value":18446744073709551552}
  v288:u64 = call(v45,v46,v280,v286,v282,v287) {"function":"f20"}
  v289:u64 = const() {"value":232}
  v290:u64 = call(v45,v46,v289) {"function":"f25"}
  v291:u64 = const() {"value":1}
  v292:u64 = call(v45,v46,v291,v48) {"function":"f21"}
  v293:u64 = const() {"value":184}
  v294:u64 = int.add.wrap(v49,v293)
  v295:u64 = call(v46,v294) {"function":"f37"}
  v296:bool = compare.eq(v295,v283)
  branch v296 b25(v45,v46,v47) b26(v45,v46,v47,v49)
block b4(v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v71:u64 = const() {"value":16288072}
  v72:u64 = const() {"value":3}
  v73:u64 = call(v55,v56,v71,v72) {"function":"f45"}
  jump b6(v55,v56,v57,v58,v59,v60,v61,v62)
block b6(v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v82:u64 = const() {"value":1}
  v83:bool = compare.eq(v81,v82)
  branch v83 b7(v74,v75,v76,v77,v78,v79,v80,v81) b9(v74,v75,v76,v77,v78,v79,v80,v81)
block b7(v84:mutbuf,v85:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v100:u64 = const() {"value":15763784}
  v101:u64 = const() {"value":3}
  v102:u64 = call(v84,v85,v100,v101) {"function":"f45"}
  jump b9(v84,v85,v86,v87,v88,v89,v90,v91)
block b9(v103:mutbuf,v104:mutbuf,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64)
  v111:u64 = const() {"value":2}
  v112:bool = compare.eq(v110,v111)
  branch v112 b10(v103,v104,v105,v106,v107,v108,v109,v110) b12(v103,v104,v105,v106,v107,v108,v109,v110)
block b10(v113:mutbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v129:u64 = const() {"value":13666632}
  v130:u64 = const() {"value":3}
  v131:u64 = call(v113,v114,v129,v130) {"function":"f45"}
  jump b12(v113,v114,v115,v116,v117,v118,v119,v120)
block b12(v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64)
  v140:u64 = const() {"value":3}
  v141:bool = compare.eq(v139,v140)
  branch v141 b13(v132,v133,v134,v135,v136,v137,v138,v139) b15(v132,v133,v134,v135,v136,v137,v138,v139)
block b13(v142:mutbuf,v143:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64)
  v158:u64 = const() {"value":13142344}
  v159:u64 = const() {"value":3}
  v160:u64 = call(v142,v143,v158,v159) {"function":"f45"}
  jump b15(v142,v143,v144,v145,v146,v147,v148,v149)
block b15(v161:mutbuf,v162:mutbuf,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v169:u64 = const() {"value":4}
  v170:bool = compare.eq(v168,v169)
  branch v170 b16(v161,v162,v163,v164,v165,v166,v167,v168) b18(v161,v162,v163,v164,v165,v166,v167,v168)
block b16(v171:mutbuf,v172:mutbuf,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64)
  v187:u64 = const() {"value":12618060}
  v188:u64 = const() {"value":3}
  v189:u64 = call(v171,v172,v187,v188) {"function":"f45"}
  jump b18(v171,v172,v173,v174,v175,v176,v177,v178)
block b18(v190:mutbuf,v191:mutbuf,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64)
  v198:u64 = const() {"value":5}
  v199:bool = compare.eq(v197,v198)
  branch v199 b19(v190,v191,v192,v193,v194,v195,v196,v197) b21(v190,v191,v192,v193,v194,v195,v196,v197)
block b19(v200:mutbuf,v201:mutbuf,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64,v207:u64)
  v216:u64 = const() {"value":13142348}
  v217:u64 = const() {"value":3}
  v218:u64 = call(v200,v201,v216,v217) {"function":"f45"}
  jump b21(v200,v201,v202,v203,v204,v205,v206,v207)
block b21(v219:mutbuf,v220:mutbuf,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64)
  v227:u64 = const() {"value":6}
  v228:bool = compare.ge(v226,v227)
  branch v228 b22(v219,v220,v221,v222,v223,v224,v225,v226) b24(v219,v220,v221,v222,v223,v224,v225,v226)
block b22(v229:mutbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64)
  v245:u64 = const() {"value":139}
  v246:u64 = const() {"value":0}
  v247:u64 = const() {"value":5}
  v248:u64 = const() {"value":16}
  v249:u64 = const() {"value":6}
  v250:u64 = int.sub.wrap(v236,v249)
  v251:u64 = const() {"value":8}
  v252:u64 = int.mul.wrap(v250,v251)
  v253:u64 = int.add.wrap(v248,v252)
  v254:u64 = call(v229,v230,v245,v246,v247,v253) {"function":"f20"}
  jump b24(v229,v230,v231,v232,v233,v234,v235,v236)
block b24(v255:mutbuf,v256:mutbuf,v257:u64,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64)
  v263:u64 = const() {"value":48}
  v264:u64 = int.add.wrap(v259,v263)
  v265:u64 = const() {"value":8}
  v266:u64 = int.mul.wrap(v262,v265)
  v267:u64 = int.add.wrap(v264,v266)
  v268:u64 = call(v256,v267) {"function":"f37"}
  v269:u64 = call(v255,v256,v268) {"function":"f19"}
  v270:u64 = const() {"value":137}
  v271:u64 = const() {"value":0}
  v272:u64 = const() {"value":5}
  v273:u64 = int.sub.wrap(v271,v261)
  v274:u64 = const() {"value":16}
  v275:u64 = int.mul.wrap(v262,v274)
  v276:u64 = int.add.wrap(v273,v275)
  v277:u64 = call(v255,v256,v270,v271,v272,v276) {"function":"f20"}
  v278:u64 = const() {"value":1}
  v279:u64 = int.add.wrap(v262,v278)
  jump b1(v255,v256,v257,v258,v259,v260,v261,v279)
block b25(v297:mutbuf,v298:mutbuf,v299:u64)
  v313:u64 = const() {"value":49201}
  v314:u64 = const() {"value":2}
  v315:u64 = call(v297,v298,v313,v314) {"function":"f45"}
  jump b27(v297,v298,v299)
block b26(v305:mutbuf,v306:mutbuf,v307:u64,v309:u64)
  v316:u64 = const() {"value":139}
  v317:u64 = const() {"value":0}
  v318:u64 = const() {"value":5}
  v319:u64 = const() {"value":18446744073709551552}
  v320:u64 = call(v305,v306,v316,v317,v318,v319) {"function":"f20"}
  v321:u64 = const() {"value":32}
  v322:u64 = int.add.wrap(v309,v321)
  v323:u64 = call(v306,v322) {"function":"f37"}
  v324:u64 = call(v305,v306,v323) {"function":"f19"}
  jump b27(v305,v306,v307)
block b27(v325:mutbuf,v326:mutbuf,v327:u64)
  v333:u64 = const() {"value":50121}
  v334:u64 = const() {"value":2}
  v335:u64 = call(v325,v326,v333,v334) {"function":"f45"}
  v336:u64 = const() {"value":40}
  v337:u64 = int.add.wrap(v327,v336)
  v338:u64 = const() {"value":56}
  v339:u64 = call(v326,v338) {"function":"f39"}
  v340:u64 = const() {"value":32}
  v341:u64 = int.add.wrap(v327,v340)
  v342:u64 = call(v326,v341) {"function":"f37"}
  v343:u64 = int.sub.wrap(v339,v342)
  v344:u64 = call(v326,v337,v343) {"function":"f36"}
  v345:u64 = const() {"value":0}
  ret(v345)
end
fn f123(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v4:usize = const() {"value":48}
  v5:u8 = buffer.load(v2,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf)
  v16:u64 = const() {"value":648}
  v17:u64 = call(v14,v16) {"function":"f37"}
  v18:u64 = const() {"value":0}
  jump b3(v12,v13,v14,v17,v18)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64,v23:u64)
  v25:bool = compare.lt(v23,v22)
  branch v25 b4(v19,v20,v21,v22,v23) b5(v19,v20,v21,v22)
block b4(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64,v30:u64)
  v38:u64 = const() {"value":1010448}
  v39:u64 = const() {"value":48}
  v40:u64 = int.mul.wrap(v30,v39)
  v41:u64 = int.add.wrap(v38,v40)
  v42:u64 = call(v27,v28,v41) {"function":"f122"}
  v43:u64 = const() {"value":1}
  v44:u64 = int.add.wrap(v30,v43)
  jump b3(v26,v27,v28,v29,v44)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64)
  v45:u64 = const() {"value":56}
  v46:u64 = call(v34,v45) {"function":"f39"}
  v47:u64 = const() {"value":64}
  v48:u64 = int.sub.wrap(v46,v47)
  v49:u64 = call(v33,v34) {"function":"f42"}
  v50:u64 = call(v34,v45) {"function":"f39"}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v33,v34,v51) {"function":"f23"}
  v53:u64 = call(v33,v34,v51) {"function":"f23"}
  v54:u64 = call(v33,v34,v51) {"function":"f23"}
  v55:u64 = const() {"value":281487861612544}
  v56:u64 = call(v33,v34,v55) {"function":"f23"}
  v57:u64 = call(v33,v34,v51) {"function":"f23"}
  v58:u64 = call(v33,v34,v51) {"function":"f23"}
  v59:u64 = const() {"value":1}
  jump b6(v32,v33,v34,v35,v51,v48,v50,v59)
block b6(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64,v66:u64,v67:u64,v68:u64)
  v69:bool = compare.lt(v64,v63)
  branch v69 b7(v60,v61,v62,v63,v64,v66,v67,v68) b8(v60,v61,v62,v63,v66,v67,v68)
block b7(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64,v76:u64,v77:u64,v78:u64)
  v88:u64 = const() {"value":1010448}
  v89:u64 = const() {"value":48}
  v90:u64 = int.mul.wrap(v74,v89)
  v91:u64 = int.add.wrap(v88,v90)
  v92:u64 = const() {"value":281552286121984}
  v93:u64 = int.add.wrap(v92,v78)
  v94:u64 = call(v71,v72,v93) {"function":"f23"}
  v95:u64 = const() {"value":32}
  v96:u64 = int.add.wrap(v91,v95)
  v97:u64 = call(v72,v96) {"function":"f37"}
  v98:u64 = const() {"value":64}
  v99:u64 = int.sub.wrap(v97,v98)
  v100:u64 = call(v71,v72,v99) {"function":"f23"}
  v101:u64 = const() {"value":40}
  v102:u64 = int.add.wrap(v91,v101)
  v103:u64 = call(v72,v102) {"function":"f37"}
  v104:u64 = call(v71,v72,v103) {"function":"f23"}
  v105:u64 = const() {"value":8}
  v106:u64 = int.add.wrap(v91,v105)
  v107:u64 = call(v72,v106) {"function":"f37"}
  v108:u64 = int.add.wrap(v78,v107)
  v109:u64 = const() {"value":1}
  v110:u64 = int.add.wrap(v108,v109)
  v111:u64 = int.add.wrap(v74,v109)
  jump b6(v70,v71,v72,v73,v111,v76,v77,v110)
block b8(v79:readbuf,v80:mutbuf,v81:mutbuf,v82:u64,v85:u64,v86:u64,v87:u64)
  v112:u64 = const() {"value":2}
  v113:u64 = int.add.wrap(v82,v112)
  v114:u64 = const() {"value":344}
  v115:u64 = call(v81,v114) {"function":"f37"}
  v116:u64 = const() {"value":0}
  v117:bool = compare.ne(v115,v116)
  branch v117 b9(v79,v80,v81,v82,v85,v86,v87,v113) b11(v79,v80,v81,v82,v85,v86,v87,v113)
block b9(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v124:u64,v125:u64,v126:u64,v127:u64)
  v138:u64 = const() {"value":77309411328}
  v139:u64 = int.add.wrap(v138,v126)
  v140:u64 = call(v119,v120,v139) {"function":"f23"}
  v141:u64 = const() {"value":0}
  v142:u64 = call(v119,v120,v141) {"function":"f23"}
  v143:u64 = call(v119,v120,v141) {"function":"f23"}
  v144:u64 = const() {"value":77309411335}
  v145:u64 = int.add.wrap(v144,v126)
  v146:u64 = call(v119,v120,v145) {"function":"f23"}
  v147:u64 = call(v119,v120,v141) {"function":"f23"}
  v148:u64 = call(v119,v120,v141) {"function":"f23"}
  v149:u64 = const() {"value":2}
  v150:u64 = int.add.wrap(v127,v149)
  jump b11(v118,v119,v120,v121,v124,v125,v126,v150)
block b11(v151:readbuf,v152:mutbuf,v153:mutbuf,v154:u64,v157:u64,v158:u64,v159:u64,v160:u64)
  v161:u64 = const() {"value":56}
  v162:u64 = call(v153,v161) {"function":"f39"}
  v163:u64 = const() {"value":0}
  v164:u64 = call(v152,v153,v163) {"function":"f25"}
  jump b12(v151,v152,v153,v154,v163,v157,v158,v159,v160,v162)
block b12(v165:readbuf,v166:mutbuf,v167:mutbuf,v168:u64,v169:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64)
  v177:bool = compare.lt(v169,v168)
  branch v177 b13(v165,v166,v167,v168,v169,v171,v172,v173,v174,v175) b14(v165,v166,v167,v171,v172,v173,v174,v175)
block b13(v178:readbuf,v179:mutbuf,v180:mutbuf,v181:u64,v182:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64)
  v202:u64 = const() {"value":1010448}
  v203:u64 = const() {"value":48}
  v204:u64 = int.mul.wrap(v182,v203)
  v205:u64 = int.add.wrap(v202,v204)
  v206:u64 = const() {"value":0}
  jump b15(v178,v179,v180,v181,v182,v205,v184,v185,v186,v187,v188,v206)
block b14(v190:readbuf,v191:mutbuf,v192:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64)
  v259:u64 = const() {"value":344}
  v260:u64 = call(v192,v259) {"function":"f37"}
  v261:u64 = const() {"value":0}
  v262:bool = compare.ne(v260,v261)
  branch v262 b18(v190,v191,v192,v196,v197,v198,v199,v200) b20(v190,v191,v192,v196,v197,v198,v199,v200)
block b15(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64)
  v219:u64 = const() {"value":8}
  v220:u64 = int.add.wrap(v212,v219)
  v221:u64 = call(v209,v220) {"function":"f37"}
  v222:bool = compare.lt(v218,v221)
  branch v222 b16(v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v217,v218) b17(v207,v208,v209,v210,v211,v213,v214,v215,v216,v217)
block b16(v223:readbuf,v224:mutbuf,v225:mutbuf,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64)
  v247:u64 = call(v225,v228) {"function":"f37"}
  v248:u64 = int.add.wrap(v247,v234)
  v249:usize = int.cast(v248) {"mode":"wrap"}
  v250:u8 = buffer.load(v223,v249)
  v251:u64 = int.cast(v250) {"mode":"wrap"}
  v252:u64 = call(v224,v225,v251) {"function":"f25"}
  v253:u64 = const() {"value":1}
  v254:u64 = int.add.wrap(v234,v253)
  jump b15(v223,v224,v225,v226,v227,v228,v229,v230,v231,v232,v233,v254)
block b17(v235:readbuf,v236:mutbuf,v237:mutbuf,v238:u64,v239:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64)
  v255:u64 = const() {"value":0}
  v256:u64 = call(v236,v237,v255) {"function":"f25"}
  v257:u64 = const() {"value":1}
  v258:u64 = int.add.wrap(v239,v257)
  jump b12(v235,v236,v237,v238,v258,v241,v242,v243,v244,v245)
block b18(v263:readbuf,v264:mutbuf,v265:mutbuf,v269:u64,v270:u64,v271:u64,v272:u64,v273:u64)
  v287:u64 = const() {"value":109330211561827}
  v288:u64 = const() {"value":7}
  v289:u64 = call(v264,v265,v287,v288) {"function":"f45"}
  v290:u64 = const() {"value":1701147238}
  v291:u64 = const() {"value":5}
  v292:u64 = call(v264,v265,v290,v291) {"function":"f45"}
  v293:u64 = const() {"value":12}
  v294:u64 = int.add.wrap(v271,v293)
  jump b20(v263,v264,v265,v269,v270,v294,v272,v273)
block b20(v295:readbuf,v296:mutbuf,v297:mutbuf,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64)
  v307:u64 = const() {"value":56}
  v308:u64 = call(v297,v307) {"function":"f39"}
  v309:u64 = const() {"value":3314777386191695360}
  v310:u64 = const() {"value":8}
  v311:u64 = call(v296,v297,v309,v310) {"function":"f45"}
  v312:u64 = const() {"value":3314757496449366387}
  v313:u64 = call(v296,v297,v312,v310) {"function":"f45"}
  v314:u64 = const() {"value":3314757496449692787}
  v315:u64 = call(v296,v297,v314,v310) {"function":"f45"}
  v316:u64 = const() {"value":7089075323386685555}
  v317:u64 = call(v296,v297,v316,v310) {"function":"f45"}
  v318:u64 = const() {"value":5129148576381677056}
  v319:u64 = call(v296,v297,v318,v310) {"function":"f45"}
  v320:u64 = const() {"value":7738135737529095502}
  v321:u64 = call(v296,v297,v320,v310) {"function":"f45"}
  v322:u64 = const() {"value":8371735875514674688}
  v323:u64 = call(v296,v297,v322,v310) {"function":"f45"}
  v324:u64 = const() {"value":7632997}
  v325:u64 = const() {"value":4}
  v326:u64 = call(v296,v297,v324,v325) {"function":"f45"}
  v327:u64 = call(v296,v297) {"function":"f42"}
  v328:u64 = call(v297,v307) {"function":"f39"}
  v329:u64 = call(v296,v297) {"function":"f78"}
  v330:u64 = call(v297,v307) {"function":"f39"}
  v332:usize = const() {"value":48}
  v333:u8 = buffer.load(v297,v332)
  v334:u64 = int.cast(v333) {"mode":"wrap"}
  v335:u64 = const() {"value":2}
  v336:bool = compare.eq(v334,v335)
  branch v336 b21(v295,v296,v297,v301,v302,v303,v304,v305,v308,v328,v330) b23(v295,v296,v297,v301,v302,v303,v304,v305,v308,v328)
block b21(v337:readbuf,v338:mutbuf,v339:mutbuf,v343:u64,v344:u64,v345:u64,v346:u64,v347:u64,v349:u64,v350:u64,v351:u64)
  v367:u64 = const() {"value":40}
  v368:u64 = call(v338,v367,v351) {"function":"f36"}
  v369:u64 = const() {"value":60}
  v370:u64 = const() {"value":262151}
  v371:u64 = call(v338,v369,v370) {"function":"f26"}
  jump b23(v337,v338,v339,v343,v344,v345,v346,v347,v349,v350)
block b23(v372:readbuf,v373:mutbuf,v374:mutbuf,v378:u64,v379:u64,v380:u64,v381:u64,v382:u64,v384:u64,v385:u64)
  v387:u64 = const() {"value":0}
  v388:u64 = call(v373,v374,v387,v387,v387,v387,v387,v387,v387) {"function":"f43"}
  v389:u64 = const() {"value":4294967297}
  v390:u64 = const() {"value":6}
  v391:u64 = const() {"value":64}
  v392:u64 = const() {"value":16}
  v393:u64 = call(v373,v374,v389,v390,v391,v378,v387,v392,v387) {"function":"f43"}
  v394:u64 = const() {"value":8589934599}
  v395:u64 = const() {"value":24}
  v396:u64 = int.mul.wrap(v381,v395)
  v397:u64 = const() {"value":8589934595}
  v398:u64 = const() {"value":8}
  v399:u64 = call(v373,v374,v394,v387,v379,v396,v397,v398,v395) {"function":"f43"}
  v400:u64 = const() {"value":12884901903}
  v401:u64 = const() {"value":1}
  v402:u64 = call(v373,v374,v400,v387,v382,v380,v387,v401,v387) {"function":"f43"}
  v403:u64 = const() {"value":12884901911}
  v404:u64 = const() {"value":60}
  v405:u64 = call(v373,v374,v403,v387,v384,v404,v387,v401,v387) {"function":"f43"}
  v406:u64 = const() {"value":4294967329}
  v407:u64 = int.add.wrap(v384,v404)
  v408:u64 = call(v373,v374,v406,v387,v407,v387,v387,v401,v387) {"function":"f43"}
  v409:u64 = const() {"value":17179869233}
  v410:u64 = const() {"value":344}
  v411:u64 = call(v374,v410) {"function":"f37"}
  v412:u64 = int.mul.wrap(v411,v395)
  v413:u64 = const() {"value":4294967298}
  v414:u64 = call(v373,v374,v409,v387,v385,v412,v413,v398,v395) {"function":"f43"}
  ret(v387)
end
fn f124(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":5}
  v4:u64 = const() {"value":500136108641}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v3,v4,v5,v5,v5) {"function":"f34"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:readbuf)
  v15:u64 = const() {"value":1}
  ret(v15)
block b2(v12:readbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":6}
  v17:u64 = const() {"value":109330211561827}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v12,v13,v14,v16,v17,v18,v18,v18) {"function":"f34"}
  v20:u64 = const() {"value":1}
  v21:bool = compare.eq(v19,v20)
  branch v21 b3(v12) b4(v12,v13,v14)
block b3(v22:readbuf)
  v28:u64 = const() {"value":1}
  ret(v28)
block b4(v25:readbuf,v26:u64,v27:u64)
  v29:u64 = const() {"value":6}
  v30:u64 = const() {"value":109330211561837}
  v31:u64 = const() {"value":0}
  v32:u64 = call(v25,v26,v27,v29,v30,v31,v31,v31) {"function":"f34"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  branch v34 b5(v25) b6(v25,v26,v27)
block b5(v35:readbuf)
  v41:u64 = const() {"value":1}
  ret(v41)
block b6(v38:readbuf,v39:u64,v40:u64)
  v42:u64 = const() {"value":4}
  v43:u64 = const() {"value":1701147238}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v38,v39,v40,v42,v43,v44,v44,v44) {"function":"f34"}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v45,v46)
  branch v47 b7(v38) b8(v38,v39,v40)
block b7(v48:readbuf)
  v54:u64 = const() {"value":1}
  ret(v54)
block b8(v51:readbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":6}
  v56:u64 = const() {"value":127979077068141}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v51,v52,v53,v55,v56,v57,v57,v57) {"function":"f34"}
  v59:u64 = const() {"value":1}
  v60:bool = compare.eq(v58,v59)
  branch v60 b9(v51) b10(v51,v52,v53)
block b9(v61:readbuf)
  v67:u64 = const() {"value":1}
  ret(v67)
block b10(v64:readbuf,v65:u64,v66:u64)
  v68:u64 = const() {"value":6}
  v69:u64 = const() {"value":133523611411821}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v64,v65,v66,v68,v69,v70,v70,v70) {"function":"f34"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b11(v64) b12(v64,v65,v66)
block b11(v74:readbuf)
  v80:u64 = const() {"value":1}
  ret(v80)
block b12(v77:readbuf,v78:u64,v79:u64)
  v81:u64 = const() {"value":7}
  v82:u64 = const() {"value":28559193597109613}
  v83:u64 = const() {"value":0}
  v84:u64 = call(v77,v78,v79,v81,v82,v83,v83,v83) {"function":"f34"}
  v85:u64 = const() {"value":1}
  v86:bool = compare.eq(v84,v85)
  branch v86 b13(v77) b14(v77,v78,v79)
block b13(v87:readbuf)
  v93:u64 = const() {"value":1}
  ret(v93)
block b14(v90:readbuf,v91:u64,v92:u64)
  v94:u64 = const() {"value":5}
  v95:u64 = const() {"value":499985049951}
  v96:u64 = const() {"value":0}
  v97:u64 = call(v90,v91,v92,v94,v95,v96,v96,v96) {"function":"f34"}
  v98:u64 = const() {"value":1}
  v99:bool = compare.eq(v97,v98)
  branch v99 b15(v90) b16(v90,v91,v92)
block b15(v100:readbuf)
  v106:u64 = const() {"value":1}
  ret(v106)
block b16(v103:readbuf,v104:u64,v105:u64)
  v107:u64 = const() {"value":5}
  v108:u64 = const() {"value":452823967327}
  v109:u64 = const() {"value":0}
  v110:u64 = call(v103,v104,v105,v107,v108,v109,v109,v109) {"function":"f34"}
  v111:u64 = const() {"value":1}
  v112:bool = compare.eq(v110,v111)
  branch v112 b17(v103) b18(v103,v104,v105)
block b17(v113:readbuf)
  v119:u64 = const() {"value":1}
  ret(v119)
block b18(v116:readbuf,v117:u64,v118:u64)
  v120:u64 = const() {"value":14}
  v121:u64 = const() {"value":8313484862005141343}
  v122:u64 = const() {"value":104863580184948}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v116,v117,v118,v120,v121,v122,v123,v123) {"function":"f34"}
  v125:u64 = const() {"value":1}
  v126:bool = compare.eq(v124,v125)
  branch v126 b19(v116) b20(v116,v117,v118)
block b19(v127:readbuf)
  v133:u64 = const() {"value":1}
  ret(v133)
block b20(v130:readbuf,v131:u64,v132:u64)
  v134:u64 = const() {"value":14}
  v135:u64 = const() {"value":7594862693843165023}
  v136:u64 = const() {"value":111576429125998}
  v137:u64 = const() {"value":0}
  v138:u64 = call(v130,v131,v132,v134,v135,v136,v137,v137) {"function":"f34"}
  v139:u64 = const() {"value":1}
  v140:bool = compare.eq(v138,v139)
  branch v140 b21(v130) b22(v130,v131,v132)
block b21(v141:readbuf)
  v147:u64 = const() {"value":1}
  ret(v147)
block b22(v144:readbuf,v145:u64,v146:u64)
  v148:u64 = const() {"value":12}
  v149:u64 = const() {"value":7018964951538884447}
  v150:u64 = const() {"value":1701602414}
  v151:u64 = const() {"value":0}
  v152:u64 = call(v144,v145,v146,v148,v149,v150,v151,v151) {"function":"f34"}
  v153:u64 = const() {"value":1}
  v154:bool = compare.eq(v152,v153)
  branch v154 b23(v144) b24(v144,v145,v146)
block b23(v155:readbuf)
  v161:u64 = const() {"value":1}
  ret(v161)
block b24(v158:readbuf,v159:u64,v160:u64)
  v162:u64 = const() {"value":25}
  v163:u64 = const() {"value":7450486912199182687}
  v164:u64 = const() {"value":4849625224053027689}
  v165:u64 = const() {"value":7809911718920744812}
  v166:u64 = const() {"value":101}
  v167:u64 = call(v158,v159,v160,v162,v163,v164,v165,v166) {"function":"f34"}
  v168:u64 = const() {"value":1}
  v169:bool = compare.eq(v167,v168)
  branch v169 b25(v158) b26(v158,v159,v160)
block b25(v170:readbuf)
  v176:u64 = const() {"value":1}
  ret(v176)
block b26(v173:readbuf,v174:u64,v175:u64)
  v177:u64 = const() {"value":27}
  v178:u64 = const() {"value":8243105053453601119}
  v179:u64 = const() {"value":6085037597357860709}
  v180:u64 = const() {"value":7013342044712878925}
  v181:u64 = const() {"value":6646882}
  v182:u64 = call(v173,v174,v175,v177,v178,v179,v180,v181) {"function":"f34"}
  v183:u64 = const() {"value":1}
  v184:bool = compare.eq(v182,v183)
  v185:u64 = const() {"value":0}
  v186:u64 = select(v184,v183,v185)
  ret(v186)
end
fn f125(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = const() {"value":398}
  v10:bool = compare.ge(v2,v9)
  branch v10 b1(v0,v1,v2,v3,v4,v5,v6,v7,v8,v10) b2(v0,v1,v2,v3,v4,v5,v6,v7,v8,v10,v10)
block b1(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64,v20:bool)
  v33:u64 = const() {"value":1048568}
  v34:u64 = call(v12,v33) {"function":"f37"}
  v35:u64 = const() {"value":9}
  v36:bool = compare.ne(v34,v35)
  jump b2(v11,v12,v13,v14,v15,v16,v17,v18,v19,v20,v36)
block b2(v22:mutbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:bool,v32:bool)
  branch v32 b3(v22,v23) b4(v22,v23,v24,v25,v26,v27,v28,v29,v30,v31)
block b3(v37:mutbuf,v38:mutbuf)
  v57:u64 = const() {"value":68}
  v58:u64 = call(v38,v57) {"function":"f35"}
  ret(v58)
block b4(v47:mutbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64,v56:bool)
  v59:u64 = call(v48,v51) {"function":"f52"}
  v60:u64 = const() {"value":6}
  v61:bool = compare.ne(v53,v60)
  v62:u64 = const() {"value":7}
  v63:bool = compare.ne(v53,v62)
  v64:bool = bool.and(v61,v63)
  v65:u64 = const() {"value":2}
  v66:bool = compare.ne(v54,v65)
  v67:bool = bool.or(v64,v66)
  branch v67 b5(v47,v48) b6(v47,v48,v49,v50,v51,v52,v53,v55,v56)
block b5(v68:mutbuf,v69:mutbuf)
  v88:u64 = const() {"value":29}
  v89:u64 = call(v69,v88) {"function":"f35"}
  ret(v89)
block b6(v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v86:u64,v87:bool)
  v90:u64 = const() {"value":356}
  v91:bool = compare.eq(v80,v90)
  v92:u64 = const() {"value":398}
  v93:bool = compare.eq(v80,v92)
  v94:bool = bool.or(v91,v93)
  v95:u64 = const() {"value":399}
  v96:bool = compare.eq(v80,v95)
  v97:bool = bool.or(v94,v96)
  v98:u64 = const() {"value":1}
  v99:u64 = const() {"value":4}
  v100:u64 = select(v87,v98,v99)
  branch v97 b7(v78,v79,v80,v81,v82,v83,v86,v87,v97,v100) b8(v78,v79,v80,v81,v82,v83,v84,v86,v87,v97,v100)
block b7(v101:mutbuf,v102:mutbuf,v103:u64,v104:u64,v105:u64,v106:u64,v109:u64,v110:bool,v111:bool,v112:u64)
  v125:u64 = const() {"value":2}
  v126:bool = compare.ne(v104,v125)
  v127:bool = compare.ne(v109,v112)
  v128:bool = bool.or(v126,v127)
  branch v128 b9(v101,v102) b19(v101,v102,v103,v105,v106,v110,v111)
block b8(v113:mutbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v121:u64,v122:bool,v123:bool,v124:u64)
  v155:u64 = const() {"value":3}
  v156:bool = compare.ne(v116,v155)
  branch v156 b12(v113,v114,v115,v117,v118,v119,v122,v123,v124,v156) b11(v113,v114,v115,v117,v118,v119,v121,v122,v123,v124)
block b9(v129:mutbuf,v130:mutbuf)
  v153:u64 = const() {"value":30}
  v154:u64 = call(v130,v153) {"function":"f35"}
  ret(v154)
block b11(v157:mutbuf,v158:mutbuf,v159:u64,v161:u64,v162:u64,v163:u64,v165:u64,v166:bool,v167:bool,v168:u64)
  v183:u64 = const() {"value":0}
  v184:bool = compare.ne(v165,v183)
  jump b12(v157,v158,v159,v161,v162,v163,v166,v167,v168,v184)
block b12(v170:mutbuf,v171:mutbuf,v172:u64,v174:u64,v175:u64,v176:u64,v179:bool,v180:bool,v181:u64,v182:bool)
  branch v182 b14(v170,v171,v172,v174,v175,v179,v180,v181,v182) b13(v170,v171,v172,v174,v175,v176,v179,v180,v181)
block b13(v185:mutbuf,v186:mutbuf,v187:u64,v189:u64,v190:u64,v191:u64,v194:bool,v195:bool,v196:u64)
  v211:u64 = const() {"value":7}
  v212:bool = compare.ne(v191,v211)
  jump b14(v185,v186,v187,v189,v190,v194,v195,v196,v212)
block b14(v198:mutbuf,v199:mutbuf,v200:u64,v202:u64,v203:u64,v207:bool,v208:bool,v209:u64,v210:bool)
  branch v210 b16(v198,v199,v200,v202,v203,v207,v208,v210) b15(v198,v199,v200,v202,v203,v207,v208,v209)
block b15(v213:mutbuf,v214:mutbuf,v215:u64,v217:u64,v218:u64,v222:bool,v223:bool,v224:u64)
  v241:u64 = const() {"value":569360}
  v242:u64 = call(v214,v241) {"function":"f37"}
  v243:u64 = call(v214,v242) {"function":"f9"}
  v244:bool = compare.ne(v243,v224)
  jump b16(v213,v214,v215,v217,v218,v222,v223,v244)
block b16(v226:mutbuf,v227:mutbuf,v228:u64,v230:u64,v231:u64,v235:bool,v236:bool,v238:bool)
  branch v238 b17(v226,v227) b19(v226,v227,v228,v230,v231,v235,v236)
block b17(v245:mutbuf,v246:mutbuf)
  v269:u64 = const() {"value":30}
  v270:u64 = call(v246,v269) {"function":"f35"}
  ret(v270)
block b19(v271:mutbuf,v272:mutbuf,v273:u64,v275:u64,v276:u64,v280:bool,v281:bool)
  v283:u64 = const() {"value":1}
  v284:u64 = const() {"value":0}
  v285:u64 = call(v271,v272,v283,v276,v284) {"function":"f17"}
  v286:u64 = const() {"value":2}
  v287:u64 = call(v271,v272,v286,v275,v283) {"function":"f17"}
  branch v280 b20(v271,v272,v273,v275,v280,v281) b21(v271,v272,v273,v275,v280,v281)
block b20(v288:mutbuf,v289:mutbuf,v290:u64,v292:u64,v297:bool,v298:bool)
  v312:u64 = const() {"value":3112728001591624}
  v313:u64 = const() {"value":7}
  v314:u64 = call(v288,v289,v312,v313) {"function":"f45"}
  v315:u64 = const() {"value":8289150555944266056}
  v316:u64 = call(v288,v289,v315) {"function":"f23"}
  v317:u64 = const() {"value":724738}
  v318:u64 = const() {"value":3}
  v319:u64 = call(v288,v289,v317,v318) {"function":"f45"}
  jump b22(v288,v289,v290,v292,v297,v298)
block b21(v300:mutbuf,v301:mutbuf,v302:u64,v304:u64,v309:bool,v310:bool)
  v320:u64 = const() {"value":3112727934482760}
  v321:u64 = const() {"value":7}
  v322:u64 = call(v300,v301,v320,v321) {"function":"f45"}
  jump b22(v300,v301,v302,v304,v309,v310)
block b22(v323:mutbuf,v324:mutbuf,v325:u64,v327:u64,v332:bool,v333:bool)
  v335:u64 = const() {"value":0}
  v336:u64 = call(v323,v324,v335,v327,v335) {"function":"f17"}
  v337:u64 = const() {"value":13107528}
  v338:u64 = const() {"value":3}
  v339:u64 = call(v323,v324,v337,v338) {"function":"f45"}
  branch v333 b23(v323,v324,v325,v332) b24(v323,v324,v325,v332)
block b23(v340:mutbuf,v341:mutbuf,v342:u64,v349:bool)
  branch v349 b25(v340,v341,v342) b26(v340,v341)
block b24(v352:mutbuf,v353:mutbuf,v354:u64,v361:bool)
  v447:u64 = const() {"value":2}
  v450:u64 = const() {"value":569360}
  v451:u64 = call(v353,v450) {"function":"f37"}
  v452:u64 = const() {"value":0}
  v453:u64 = call(v352,v353,v447,v451,v452) {"function":"f17"}
  branch v361 b31(v352,v353,v354) b32(v352,v353)
block b25(v364:mutbuf,v365:mutbuf,v366:u64)
  v388:u64 = const() {"value":35656}
  v389:u64 = const() {"value":3}
  v390:u64 = call(v364,v365,v388,v389) {"function":"f45"}
  v391:u64 = const() {"value":399}
  v392:bool = compare.eq(v366,v391)
  branch v392 b27(v364,v365) b37(v364,v365)
block b26(v376:mutbuf,v377:mutbuf)
  v432:u64 = const() {"value":46607}
  v433:u64 = const() {"value":3}
  v434:u64 = call(v376,v377,v432,v433) {"function":"f45"}
  jump b37(v376,v377)
block b27(v393:mutbuf,v394:mutbuf)
  v417:u64 = const() {"value":13111112}
  v418:u64 = const() {"value":3}
  v419:u64 = call(v393,v394,v417,v418) {"function":"f45"}
  jump b37(v393,v394)
block b31(v454:mutbuf,v455:mutbuf,v456:u64)
  v478:u64 = const() {"value":401}
  v479:bool = compare.eq(v456,v478)
  branch v479 b33(v454,v455) b35(v454,v455)
block b32(v466:mutbuf,v467:mutbuf)
  v522:u64 = const() {"value":4232}
  v523:u64 = const() {"value":2}
  v524:u64 = call(v466,v467,v522,v523) {"function":"f45"}
  jump b37(v466,v467)
block b33(v480:mutbuf,v481:mutbuf)
  v504:u64 = const() {"value":13242184}
  v505:u64 = const() {"value":3}
  v506:u64 = call(v480,v481,v504,v505) {"function":"f45"}
  jump b35(v480,v481)
block b35(v507:mutbuf,v508:mutbuf)
  v519:u64 = const() {"value":1083720}
  v520:u64 = const() {"value":3}
  v521:u64 = call(v507,v508,v519,v520) {"function":"f45"}
  jump b37(v507,v508)
block b37(v537:mutbuf,v538:mutbuf)
  v549:u64 = const() {"value":0}
  ret(v549)
end
