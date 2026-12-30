hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":88}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":131080}
  v18:bool = compare.gt(v10,v17)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64)
  v29:usize = buffer.len(v20)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":131080}
  v32:bool = compare.lt(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b5(v24,v25,v26) b6(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v41:u64 = const() {"value":4294967295}
  v42:u32 = int.cast(v41) {"mode":"wrap"}
  ret(v42)
block b6(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64)
  v43:u64 = const() {"value":0}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u64 = buffer.load.u64.le(v37,v44)
  v46:u64 = const() {"value":40}
  v47:bool = compare.lt(v45,v46)
  v48:u64 = const() {"value":65536}
  v49:bool = compare.gt(v45,v48)
  v50:bool = bool.or(v47,v49)
  v51:u64 = const() {"value":48}
  v52:u64 = int.add.wrap(v45,v51)
  v53:bool = compare.gt(v52,v40)
  v54:bool = bool.or(v50,v53)
  branch v54 b7(v37,v38,v39) b8(v37,v38,v39,v40,v45)
block b7(v55:readbuf,v56:mutbuf,v57:mutbuf)
  v65:u64 = const() {"value":4294967295}
  v66:u32 = int.cast(v65) {"mode":"wrap"}
  ret(v66)
block b8(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64)
  v67:u64 = const() {"value":8}
  v68:u64 = int.add.wrap(v64,v67)
  v69:u64 = int.sub.wrap(v63,v68)
  v70:u64 = const() {"value":65536}
  v71:bool = compare.gt(v69,v70)
  branch v71 b9(v60,v61,v62) b10(v60,v61,v62,v63,v68)
block b9(v72:readbuf,v73:mutbuf,v74:mutbuf)
  v84:u64 = const() {"value":4294967295}
  v85:u32 = int.cast(v84) {"mode":"wrap"}
  ret(v85)
block b10(v78:readbuf,v79:mutbuf,v80:mutbuf,v81:u64,v83:u64)
  v86:u64 = const() {"value":8}
  v87:u64 = call(v78,v86,v83) {"function":"f4"}
  v88:u64 = call(v78,v83,v81) {"function":"f4"}
  v89:u64 = const() {"value":0}
  v90:bool = compare.eq(v87,v89)
  v91:bool = compare.eq(v88,v89)
  v92:bool = bool.or(v90,v91)
  branch v92 b11(v78,v79,v80) b12(v78,v79,v80,v81,v83,v87,v88)
block b11(v93:readbuf,v94:mutbuf,v95:mutbuf)
  v109:u64 = const() {"value":4294967295}
  v110:u32 = int.cast(v109) {"mode":"wrap"}
  ret(v110)
block b12(v101:readbuf,v102:mutbuf,v103:mutbuf,v104:u64,v106:u64,v107:u64,v108:u64)
  v111:u64 = const() {"value":6}
  v112:u64 = int.sub.wrap(v106,v111)
  v113:u64 = call(v101,v107,v112) {"function":"f3"}
  v114:u64 = int.sub.wrap(v104,v111)
  v115:u64 = call(v101,v108,v114) {"function":"f3"}
  v116:u64 = const() {"value":0}
  v117:bool = compare.eq(v113,v116)
  v118:bool = compare.eq(v115,v116)
  v119:bool = bool.or(v117,v118)
  branch v119 b13(v101,v102,v103) b14(v101,v102,v103,v104,v106,v107,v108,v113,v115)
block b13(v120:readbuf,v121:mutbuf,v122:mutbuf)
  v140:u64 = const() {"value":4294967295}
  v141:u32 = int.cast(v140) {"mode":"wrap"}
  ret(v141)
block b14(v130:readbuf,v131:mutbuf,v132:mutbuf,v133:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64)
  v142:u64 = call(v130,v137) {"function":"f1"}
  v143:u64 = const() {"value":3}
  v144:u64 = int.add.wrap(v135,v143)
  v145:bool = compare.le(v142,v144)
  branch v145 b16(v130,v131,v132,v133,v135,v136,v137,v138,v139,v142,v145) b15(v130,v131,v132,v133,v135,v136,v137,v138,v139,v142)
block b15(v146:readbuf,v147:mutbuf,v148:mutbuf,v149:u64,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v156:u64)
  v170:usize = int.cast(v156) {"mode":"wrap"}
  v171:u8 = buffer.load(v146,v170)
  v172:u64 = int.cast(v171) {"mode":"wrap"}
  v173:u64 = const() {"value":32}
  v174:bool = compare.ne(v172,v173)
  jump b16(v146,v147,v148,v149,v151,v152,v153,v154,v155,v156,v174)
block b16(v158:readbuf,v159:mutbuf,v160:mutbuf,v161:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:bool)
  branch v169 b18(v158,v159,v160,v161,v163,v164,v165,v166,v167,v168,v169) b17(v158,v159,v160,v161,v163,v164,v165,v166,v167,v168)
block b17(v175:readbuf,v176:mutbuf,v177:mutbuf,v178:u64,v180:u64,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64)
  v199:u64 = const() {"value":1}
  v200:u64 = int.add.wrap(v185,v199)
  v201:usize = int.cast(v200) {"mode":"wrap"}
  v202:u8 = buffer.load(v175,v201)
  v203:u64 = int.cast(v202) {"mode":"wrap"}
  v204:u64 = const() {"value":32}
  v205:bool = compare.ne(v203,v204)
  jump b18(v175,v176,v177,v178,v180,v181,v182,v183,v184,v185,v205)
block b18(v187:readbuf,v188:mutbuf,v189:mutbuf,v190:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:bool)
  branch v198 b20(v187,v188,v189,v190,v192,v193,v194,v195,v196,v197,v198) b19(v187,v188,v189,v190,v192,v193,v194,v195,v196,v197)
block b19(v206:readbuf,v207:mutbuf,v208:mutbuf,v209:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64)
  v230:u64 = const() {"value":2}
  v231:u64 = int.add.wrap(v216,v230)
  v232:usize = int.cast(v231) {"mode":"wrap"}
  v233:u8 = buffer.load(v206,v232)
  v234:u64 = int.cast(v233) {"mode":"wrap"}
  v235:u64 = const() {"value":118}
  v236:bool = compare.ne(v234,v235)
  jump b20(v206,v207,v208,v209,v211,v212,v213,v214,v215,v216,v236)
block b20(v218:readbuf,v219:mutbuf,v220:mutbuf,v221:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:bool)
  branch v229 b21(v218,v219,v220) b22(v218,v219,v220,v221,v223,v224,v225,v226,v227,v228)
block b21(v237:readbuf,v238:mutbuf,v239:mutbuf)
  v259:u64 = const() {"value":4294967295}
  v260:u32 = int.cast(v259) {"mode":"wrap"}
  ret(v260)
block b22(v248:readbuf,v249:mutbuf,v250:mutbuf,v251:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64)
  v261:u64 = const() {"value":3}
  v262:u64 = int.add.wrap(v258,v261)
  v263:u64 = int.add.wrap(v262,v251)
  v264:u64 = const() {"value":6}
  v265:u64 = int.sub.wrap(v263,v264)
  v266:u64 = int.sub.wrap(v265,v255)
  v267:u64 = const() {"value":7}
  v268:u64 = int.add.wrap(v266,v267)
  v269:bool = compare.ge(v268,v255)
  branch v269 b24(v248,v249,v250,v251,v253,v254,v255,v256,v257,v258,v266,v269) b23(v248,v249,v250,v251,v253,v254,v255,v256,v257,v258,v266)
block b23(v270:readbuf,v271:mutbuf,v272:mutbuf,v273:u64,v275:u64,v276:u64,v277:u64,v278:u64,v279:u64,v280:u64,v281:u64)
  v296:u64 = const() {"value":3}
  v297:u64 = int.add.wrap(v280,v296)
  v298:u64 = call(v270,v297,v281) {"function":"f3"}
  v299:bool = compare.ne(v298,v279)
  jump b24(v270,v271,v272,v273,v275,v276,v277,v278,v279,v280,v281,v299)
block b24(v283:readbuf,v284:mutbuf,v285:mutbuf,v286:u64,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64,v294:u64,v295:bool)
  branch v295 b25(v283,v284,v285) b26(v283,v284,v285,v286,v288,v289,v290,v291,v292,v293,v294)
block b25(v300:readbuf,v301:mutbuf,v302:mutbuf)
  v324:u64 = const() {"value":4294967295}
  v325:u32 = int.cast(v324) {"mode":"wrap"}
  ret(v325)
block b26(v312:readbuf,v313:mutbuf,v314:mutbuf,v315:u64,v317:u64,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64)
  v326:usize = int.cast(v323) {"mode":"wrap"}
  v327:u64 = buffer.load.u64.le(v312,v326)
  v328:u64 = const() {"value":72057594037927935}
  v329:u64 = bit.and(v327,v328)
  v330:u64 = const() {"value":9074407745221946}
  v331:bool = compare.ne(v329,v330)
  branch v331 b27(v312,v313,v314) b29(v312,v313,v314,v315,v317,v318,v319,v320,v321,v322,v317)
block b27(v332:readbuf,v333:mutbuf,v334:mutbuf)
  v356:u64 = const() {"value":4294967295}
  v357:u32 = int.cast(v356) {"mode":"wrap"}
  ret(v357)
block b29(v358:readbuf,v359:mutbuf,v360:mutbuf,v361:u64,v363:u64,v364:u64,v365:u64,v366:u64,v367:u64,v368:u64,v370:u64)
  v371:bool = compare.lt(v370,v361)
  branch v371 b30(v358,v359,v360,v361,v363,v364,v365,v366,v367,v368,v370) b31(v358,v359,v360,v361,v363,v364,v365,v366,v367,v368,v370,v371)
block b30(v372:readbuf,v373:mutbuf,v374:mutbuf,v375:u64,v377:u64,v378:u64,v379:u64,v380:u64,v381:u64,v382:u64,v384:u64)
  v400:usize = int.cast(v384) {"mode":"wrap"}
  v401:u8 = buffer.load(v372,v400)
  v402:u64 = int.cast(v401) {"mode":"wrap"}
  v403:u64 = const() {"value":10}
  v404:bool = compare.ne(v402,v403)
  jump b31(v372,v373,v374,v375,v377,v378,v379,v380,v381,v382,v384,v404)
block b31(v386:readbuf,v387:mutbuf,v388:mutbuf,v389:u64,v391:u64,v392:u64,v393:u64,v394:u64,v395:u64,v396:u64,v398:u64,v399:bool)
  branch v399 b32(v386,v387,v388,v389,v391,v392,v393,v394,v395,v396,v398) b34(v386,v387,v388,v389,v391,v392,v393,v394,v395,v396,v398)
block b32(v405:readbuf,v406:mutbuf,v407:mutbuf,v408:u64,v410:u64,v411:u64,v412:u64,v413:u64,v414:u64,v415:u64,v417:u64)
  v431:u64 = const() {"value":1}
  v432:u64 = int.add.wrap(v417,v431)
  jump b29(v405,v406,v407,v408,v410,v411,v412,v413,v414,v415,v432)
block b34(v433:readbuf,v434:mutbuf,v435:mutbuf,v436:u64,v438:u64,v439:u64,v440:u64,v441:u64,v442:u64,v443:u64,v445:u64)
  v446:bool = compare.lt(v445,v436)
  branch v446 b35(v433,v434,v435,v436,v438,v439,v440,v441,v442,v443,v445) b36(v433,v434,v435,v436,v438,v439,v440,v443)
block b35(v447:readbuf,v448:mutbuf,v449:mutbuf,v450:u64,v452:u64,v453:u64,v454:u64,v455:u64,v456:u64,v457:u64,v459:u64)
  v473:usize = int.cast(v459) {"mode":"wrap"}
  v474:u8 = buffer.load(v447,v473)
  v475:u64 = int.cast(v474) {"mode":"wrap"}
  v476:u64 = const() {"value":118}
  v477:bool = compare.eq(v475,v476)
  branch v477 b37(v447,v448,v449,v450,v452,v453,v454,v455,v456,v457,v459) b51(v447,v448,v449,v450,v452,v453,v454,v455,v456,v457,v459)
block b36(v460:readbuf,v461:mutbuf,v462:mutbuf,v463:u64,v465:u64,v466:u64,v467:u64,v470:u64)
  v733:u64 = const() {"value":0}
  jump b52(v460,v461,v462,v463,v465,v466,v467,v470,v465,v733)
block b37(v478:readbuf,v479:mutbuf,v480:mutbuf,v481:u64,v483:u64,v484:u64,v485:u64,v486:u64,v487:u64,v488:u64,v490:u64)
  v504:u64 = const() {"value":1}
  v505:u64 = int.add.wrap(v490,v504)
  jump b39(v478,v479,v480,v481,v483,v484,v485,v486,v487,v488,v490,v505,v505)
block b39(v506:readbuf,v507:mutbuf,v508:mutbuf,v509:u64,v511:u64,v512:u64,v513:u64,v514:u64,v515:u64,v516:u64,v518:u64,v519:u64,v520:u64)
  v521:bool = compare.lt(v520,v509)
  branch v521 b40(v506,v507,v508,v509,v511,v512,v513,v514,v515,v516,v518,v519,v520) b41(v506,v507,v508,v509,v511,v512,v513,v514,v515,v516,v518,v519,v520,v521)
block b40(v522:readbuf,v523:mutbuf,v524:mutbuf,v525:u64,v527:u64,v528:u64,v529:u64,v530:u64,v531:u64,v532:u64,v534:u64,v535:u64,v536:u64)
  v554:usize = int.cast(v536) {"mode":"wrap"}
  v555:u8 = buffer.load(v522,v554)
  v556:u64 = int.cast(v555) {"mode":"wrap"}
  v557:u64 = call(v556) {"function":"f2"}
  v558:u64 = const() {"value":1}
  v559:bool = compare.eq(v557,v558)
  jump b41(v522,v523,v524,v525,v527,v528,v529,v530,v531,v532,v534,v535,v536,v559)
block b41(v538:readbuf,v539:mutbuf,v540:mutbuf,v541:u64,v543:u64,v544:u64,v545:u64,v546:u64,v547:u64,v548:u64,v550:u64,v551:u64,v552:u64,v553:bool)
  branch v553 b42(v538,v539,v540,v541,v543,v544,v545,v546,v547,v548,v550,v551,v552) b43(v538,v539,v540,v541,v543,v544,v545,v546,v547,v548,v550,v551,v552)
block b42(v560:readbuf,v561:mutbuf,v562:mutbuf,v563:u64,v565:u64,v566:u64,v567:u64,v568:u64,v569:u64,v570:u64,v572:u64,v573:u64,v574:u64)
  v590:u64 = const() {"value":1}
  v591:u64 = int.add.wrap(v574,v590)
  jump b39(v560,v561,v562,v563,v565,v566,v567,v568,v569,v570,v572,v573,v591)
block b43(v575:readbuf,v576:mutbuf,v577:mutbuf,v578:u64,v580:u64,v581:u64,v582:u64,v583:u64,v584:u64,v585:u64,v587:u64,v588:u64,v589:u64)
  v592:bool = compare.ne(v589,v588)
  branch v592 b44(v575,v576,v577,v578,v580,v581,v582,v583,v584,v585,v587,v588,v589) b51(v575,v576,v577,v578,v580,v581,v582,v583,v584,v585,v587)
block b44(v593:readbuf,v594:mutbuf,v595:mutbuf,v596:u64,v598:u64,v599:u64,v600:u64,v601:u64,v602:u64,v603:u64,v605:u64,v606:u64,v607:u64)
  v623:u64 = call(v593,v606,v607) {"function":"f3"}
  v624:u64 = const() {"value":0}
  v625:bool = compare.eq(v623,v624)
  branch v625 b46(v593,v594,v595) b47(v593,v594,v595,v596,v598,v599,v600,v601,v602,v603,v605,v606,v623)
block b46(v626:readbuf,v627:mutbuf,v628:mutbuf)
  v658:u64 = const() {"value":4294967295}
  v659:u32 = int.cast(v658) {"mode":"wrap"}
  ret(v659)
block b47(v642:readbuf,v643:mutbuf,v644:mutbuf,v645:u64,v647:u64,v648:u64,v649:u64,v650:u64,v651:u64,v652:u64,v654:u64,v655:u64,v657:u64)
  v660:bool = compare.eq(v657,v650)
  v661:bool = compare.eq(v657,v651)
  v662:bool = bool.or(v660,v661)
  v663:u64 = const() {"value":3}
  v664:u64 = int.add.wrap(v652,v663)
  v665:bool = compare.ne(v655,v664)
  v666:bool = bool.and(v662,v665)
  v667:bool = compare.ne(v655,v649)
  v668:bool = bool.and(v666,v667)
  branch v668 b48(v642,v643,v644) b51(v642,v643,v644,v645,v647,v648,v649,v650,v651,v652,v654)
block b48(v669:readbuf,v670:mutbuf,v671:mutbuf)
  v701:u64 = const() {"value":4294967295}
  v702:u32 = int.cast(v701) {"mode":"wrap"}
  ret(v702)
block b51(v718:readbuf,v719:mutbuf,v720:mutbuf,v721:u64,v723:u64,v724:u64,v725:u64,v726:u64,v727:u64,v728:u64,v730:u64)
  v731:u64 = const() {"value":1}
  v732:u64 = int.add.wrap(v730,v731)
  jump b34(v718,v719,v720,v721,v723,v724,v725,v726,v727,v728,v732)
block b52(v734:readbuf,v735:mutbuf,v736:mutbuf,v737:u64,v739:u64,v740:u64,v741:u64,v744:u64,v746:u64,v747:u64)
  v748:bool = compare.lt(v746,v737)
  branch v748 b53(v734,v735,v736,v737,v739,v740,v741,v744,v746,v747) b54(v734,v735,v736,v747)
block b53(v749:readbuf,v750:mutbuf,v751:mutbuf,v752:u64,v754:u64,v755:u64,v756:u64,v759:u64,v761:u64,v762:u64)
  v777:u64 = const() {"value":3}
  v778:u64 = int.add.wrap(v759,v777)
  v779:bool = compare.eq(v761,v778)
  v780:bool = compare.eq(v761,v756)
  v781:bool = bool.or(v779,v780)
  branch v781 b57(v749,v750,v751,v752,v754,v755,v756,v759,v761,v762,v755) b56(v749,v750,v751,v752,v754,v755,v756,v759,v761,v762)
block b54(v763:readbuf,v764:mutbuf,v765:mutbuf,v776:u64)
  v892:u32 = int.cast(v776) {"mode":"wrap"}
  ret(v892)
block b56(v796:readbuf,v797:mutbuf,v798:mutbuf,v799:u64,v801:u64,v802:u64,v803:u64,v806:u64,v808:u64,v809:u64)
  v870:usize = int.cast(v808) {"mode":"wrap"}
  v871:u8 = buffer.load(v796,v870)
  v872:u64 = int.cast(v871) {"mode":"wrap"}
  v873:usize = int.cast(v809) {"mode":"wrap"}
  v874:u8 = int.cast(v872) {"mode":"wrap"}
  _ = buffer.store(v797,v873,v874)
  v875:u64 = const() {"value":1}
  v876:u64 = int.add.wrap(v808,v875)
  v877:u64 = int.add.wrap(v809,v875)
  jump b52(v796,v797,v798,v799,v801,v802,v803,v806,v876,v877)
block b57(v810:readbuf,v811:mutbuf,v812:mutbuf,v813:u64,v815:u64,v816:u64,v817:u64,v820:u64,v822:u64,v823:u64,v824:u64)
  v825:u64 = const() {"value":6}
  v826:u64 = int.sub.wrap(v815,v825)
  v827:bool = compare.lt(v824,v826)
  branch v827 b58(v810,v811,v812,v813,v815,v816,v817,v820,v822,v823,v824) b59(v810,v811,v812,v813,v815,v816,v817,v820,v822,v823)
block b58(v828:readbuf,v829:mutbuf,v830:mutbuf,v831:u64,v833:u64,v834:u64,v835:u64,v838:u64,v840:u64,v841:u64,v842:u64)
  v858:usize = int.cast(v842) {"mode":"wrap"}
  v859:u8 = buffer.load(v828,v858)
  v860:u64 = int.cast(v859) {"mode":"wrap"}
  v861:usize = int.cast(v841) {"mode":"wrap"}
  v862:u8 = int.cast(v860) {"mode":"wrap"}
  _ = buffer.store(v829,v861,v862)
  v863:u64 = const() {"value":1}
  v864:u64 = int.add.wrap(v842,v863)
  v865:u64 = int.add.wrap(v841,v863)
  jump b57(v828,v829,v830,v831,v833,v834,v835,v838,v840,v865,v864)
block b59(v843:readbuf,v844:mutbuf,v845:mutbuf,v846:u64,v848:u64,v849:u64,v850:u64,v853:u64,v855:u64,v856:u64)
  v866:u64 = const() {"value":6}
  v867:u64 = int.sub.wrap(v846,v866)
  v868:u64 = int.sub.wrap(v867,v850)
  v869:u64 = int.add.wrap(v855,v868)
  jump b52(v843,v844,v845,v846,v848,v849,v850,v853,v869,v856)
end
fn f1(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":8}
  v3:u64 = int.sub.wrap(v1,v2)
  jump b1(v0,v3)
block b1(v4:readbuf,v6:u64)
  v7:u64 = const() {"value":0}
  v8:bool = compare.gt(v6,v7)
  branch v8 b2(v4,v6) b3(v4,v6,v8)
block b2(v9:readbuf,v11:u64)
  v17:u64 = const() {"value":1}
  v18:u64 = int.sub.wrap(v11,v17)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  v20:u8 = buffer.load(v9,v19)
  v21:u64 = int.cast(v20) {"mode":"wrap"}
  v22:u64 = const() {"value":10}
  v23:bool = compare.ne(v21,v22)
  jump b3(v9,v11,v23)
block b3(v13:readbuf,v15:u64,v16:bool)
  branch v16 b4(v13,v15) b5(v13,v15)
block b4(v24:readbuf,v26:u64)
  v30:u64 = const() {"value":1}
  v31:u64 = int.sub.wrap(v26,v30)
  jump b1(v24,v31)
block b5(v27:readbuf,v29:u64)
  ret(v29)
end
fn f2(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":48}
  v2:bool = compare.lt(v0,v1)
  v3:u64 = const() {"value":57}
  v4:bool = compare.gt(v0,v3)
  v5:bool = bool.or(v2,v4)
  v6:u64 = const() {"value":0}
  v7:u64 = const() {"value":1}
  v8:u64 = select(v5,v6,v7)
  ret(v8)
end
fn f3(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = compare.ge(v1,v2)
  branch v3 b2(v0,v1,v2,v3) b1(v0,v1,v2)
block b1(v4:readbuf,v5:u64,v6:u64)
  v12:u64 = int.sub.wrap(v6,v5)
  v13:u64 = const() {"value":8}
  v14:bool = compare.gt(v12,v13)
  jump b2(v4,v5,v6,v14)
block b2(v8:readbuf,v9:u64,v10:u64,v11:bool)
  branch v11 b4(v8,v9,v10,v11) b3(v8,v9,v10)
block b3(v15:readbuf,v16:u64,v17:u64)
  v23:usize = int.cast(v16) {"mode":"wrap"}
  v24:u8 = buffer.load(v15,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":48}
  v27:bool = compare.eq(v25,v26)
  jump b4(v15,v16,v17,v27)
block b4(v19:readbuf,v20:u64,v21:u64,v22:bool)
  branch v22 b5(v19) b6(v19,v20,v21)
block b5(v28:readbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b6(v31:readbuf,v32:u64,v33:u64)
  v35:u64 = const() {"value":0}
  jump b7(v31,v32,v33,v35)
block b7(v36:readbuf,v37:u64,v38:u64,v39:u64)
  v40:bool = compare.lt(v37,v38)
  branch v40 b8(v36,v37,v38,v39) b9(v36,v39)
block b8(v41:readbuf,v42:u64,v43:u64,v44:u64)
  v49:usize = int.cast(v42) {"mode":"wrap"}
  v50:u8 = buffer.load(v41,v49)
  v51:u64 = int.cast(v50) {"mode":"wrap"}
  v52:u64 = call(v51) {"function":"f2"}
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v52,v53)
  branch v54 b10(v41) b11(v41,v42,v43,v44,v51)
block b9(v45:readbuf,v48:u64)
  ret(v48)
block b10(v55:readbuf)
  v65:u64 = const() {"value":0}
  ret(v65)
block b11(v60:readbuf,v61:u64,v62:u64,v63:u64,v64:u64)
  v66:u64 = const() {"value":10}
  v67:u64 = int.mul.wrap(v63,v66)
  v68:u64 = int.add.wrap(v67,v64)
  v69:u64 = const() {"value":48}
  v70:u64 = int.sub.wrap(v68,v69)
  v71:u64 = const() {"value":1}
  v72:u64 = int.add.wrap(v61,v71)
  jump b7(v60,v72,v62,v70)
end
fn f4(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":3345456959416527208}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:u64,v9:u64)
  v15:u64 = const() {"value":8}
  v16:u64 = int.add.wrap(v8,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v7,v17)
  v19:u64 = const() {"value":16777215}
  v20:u64 = bit.and(v18,v19)
  v21:u64 = const() {"value":2109814}
  v22:bool = compare.ne(v20,v21)
  jump b2(v7,v8,v9,v22)
block b2(v11:readbuf,v12:u64,v13:u64,v14:bool)
  branch v14 b3(v11) b4(v11,v12,v13)
block b3(v23:readbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
block b4(v26:readbuf,v27:u64,v28:u64)
  v30:u64 = const() {"value":8}
  v31:u64 = int.sub.wrap(v28,v30)
  v32:usize = int.cast(v31) {"mode":"wrap"}
  v33:u64 = buffer.load.u64.le(v26,v32)
  v34:u64 = const() {"value":16}
  v35:u64 = int.shr.checked(v33,v34)
  v36:u64 = const() {"value":11426465122857}
  v37:bool = compare.ne(v35,v36)
  branch v37 b5(v26) b6(v26,v27,v28)
block b5(v38:readbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
block b6(v41:readbuf,v42:u64,v43:u64)
  v45:u64 = const() {"value":0}
  jump b7(v41,v43,v45,v45,v45,v42)
block b7(v46:readbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v53:u64 = const() {"value":8}
  v54:u64 = int.add.wrap(v52,v53)
  v55:bool = compare.le(v54,v48)
  branch v55 b8(v46,v48,v49,v50,v51,v52) b9(v46,v49,v50,v51)
block b8(v56:readbuf,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v70:u64 = const() {"value":1}
  v71:u64 = int.sub.wrap(v62,v70)
  v72:usize = int.cast(v71) {"mode":"wrap"}
  v73:u8 = buffer.load(v56,v72)
  v74:u64 = int.cast(v73) {"mode":"wrap"}
  v75:u64 = const() {"value":10}
  v76:bool = compare.eq(v74,v75)
  branch v76 b10(v56,v58,v59,v60,v61,v62) b17(v56,v58,v59,v60,v61,v62)
block b9(v63:readbuf,v66:u64,v67:u64,v68:u64)
  v164:u64 = const() {"value":1}
  v165:bool = compare.ne(v66,v164)
  v166:bool = compare.ne(v67,v164)
  v167:bool = bool.or(v165,v166)
  v168:u64 = const() {"value":0}
  v169:u64 = select(v167,v168,v68)
  ret(v169)
block b10(v77:readbuf,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v91:usize = int.cast(v83) {"mode":"wrap"}
  v92:u64 = buffer.load.u64.le(v77,v91)
  v93:u64 = const() {"value":16777215}
  v94:u64 = bit.and(v92,v93)
  v95:u64 = const() {"value":2125414}
  v96:bool = compare.eq(v94,v95)
  v97:u64 = const() {"value":1}
  v98:u64 = int.add.wrap(v80,v97)
  v99:u64 = select(v96,v98,v80)
  v100:u64 = const() {"value":281474976710655}
  v101:u64 = bit.and(v92,v100)
  v102:u64 = const() {"value":35645601836130}
  v103:bool = compare.eq(v101,v102)
  v104:u64 = int.add.wrap(v81,v97)
  v105:u64 = select(v103,v104,v81)
  v106:u64 = const() {"value":72057594037927935}
  v107:u64 = bit.and(v92,v106)
  v108:u64 = const() {"value":33258527635152928}
  v109:bool = compare.eq(v107,v108)
  branch v109 b12(v77,v79,v99,v105,v82,v83) b17(v77,v79,v99,v105,v82,v83)
block b12(v110:readbuf,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v126:u64 = const() {"value":0}
  v127:bool = compare.ne(v115,v126)
  branch v127 b14(v110) b15(v110,v112,v113,v114,v116)
block b14(v128:readbuf)
  v144:u64 = const() {"value":0}
  ret(v144)
block b15(v136:readbuf,v138:u64,v139:u64,v140:u64,v142:u64)
  v145:u64 = const() {"value":7}
  v146:u64 = int.add.wrap(v142,v145)
  jump b17(v136,v138,v139,v140,v146,v142)
block b17(v155:readbuf,v157:u64,v158:u64,v159:u64,v160:u64,v161:u64)
  v162:u64 = const() {"value":1}
  v163:u64 = int.add.wrap(v161,v162)
  jump b7(v155,v157,v158,v159,v160,v163)
end
