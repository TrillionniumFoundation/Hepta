hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":4194304}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":8192}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v21)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":1048576}
  v30:bool = compare.gt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967295}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":96}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v36,v40)
  v42:u64 = const() {"value":8208}
  v43:bool = compare.lt(v41,v42)
  branch v43 b8(v34,v35,v36,v41,v43) b7(v34,v35,v36,v41)
block b7(v44:readbuf,v45:mutbuf,v46:mutbuf,v47:u64)
  v54:usize = buffer.len(v46)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:bool = compare.gt(v47,v55)
  jump b8(v44,v45,v46,v47,v56)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64,v53:bool)
  branch v53 b10(v49,v50,v51,v52,v53) b9(v49,v50,v51,v52)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf,v60:u64)
  v67:u64 = const() {"value":3}
  v68:u64 = bit.and(v60,v67)
  v69:u64 = const() {"value":0}
  v70:bool = compare.ne(v68,v69)
  jump b10(v57,v58,v59,v60,v70)
block b10(v62:readbuf,v63:mutbuf,v64:mutbuf,v65:u64,v66:bool)
  branch v66 b11(v62,v63,v64) b12(v62,v63,v64,v65)
block b11(v71:readbuf,v72:mutbuf,v73:mutbuf)
  v79:u64 = const() {"value":4294967295}
  v80:u32 = int.cast(v79) {"mode":"wrap"}
  ret(v80)
block b12(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64)
  v81:u64 = const() {"value":0}
  v82:usize = int.cast(v81) {"mode":"wrap"}
  v83:u64 = buffer.load.u64.le(v77,v82)
  v84:u64 = const() {"value":282584257676671}
  v85:bool = compare.ne(v83,v84)
  branch v85 b14(v75,v76,v77,v78,v85) b13(v75,v76,v77,v78)
block b13(v86:readbuf,v87:mutbuf,v88:mutbuf,v89:u64)
  v96:u64 = const() {"value":24}
  v97:usize = int.cast(v96) {"mode":"wrap"}
  v98:u64 = buffer.load.u64.le(v88,v97)
  v99:u64 = const() {"value":4194544}
  v100:bool = compare.ne(v98,v99)
  jump b14(v86,v87,v88,v89,v100)
block b14(v91:readbuf,v92:mutbuf,v93:mutbuf,v94:u64,v95:bool)
  branch v95 b15(v91,v92,v93) b16(v91,v92,v93,v94)
block b15(v101:readbuf,v102:mutbuf,v103:mutbuf)
  v109:u64 = const() {"value":4294967295}
  v110:u32 = int.cast(v109) {"mode":"wrap"}
  ret(v110)
block b16(v105:readbuf,v106:mutbuf,v107:mutbuf,v108:u64)
  v111:u64 = const() {"value":104}
  v112:usize = int.cast(v111) {"mode":"wrap"}
  v113:u64 = buffer.load.u64.le(v107,v112)
  v114:bool = compare.ne(v113,v108)
  branch v114 b18(v105,v106,v107,v108,v114) b17(v105,v106,v107,v108)
block b17(v115:readbuf,v116:mutbuf,v117:mutbuf,v118:u64)
  v125:u64 = const() {"value":128}
  v126:usize = int.cast(v125) {"mode":"wrap"}
  v127:u64 = buffer.load.u64.le(v117,v126)
  v128:usize = buffer.len(v117)
  v129:u64 = int.cast(v128) {"mode":"wrap"}
  v130:bool = compare.ne(v127,v129)
  jump b18(v115,v116,v117,v118,v130)
block b18(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:u64,v124:bool)
  branch v124 b19(v120,v121,v122) b20(v120,v121,v122,v123)
block b19(v131:readbuf,v132:mutbuf,v133:mutbuf)
  v139:u64 = const() {"value":4294967295}
  v140:u32 = int.cast(v139) {"mode":"wrap"}
  ret(v140)
block b20(v135:readbuf,v136:mutbuf,v137:mutbuf,v138:u64)
  v141:u64 = const() {"value":8192}
  v142:u64 = int.sub.wrap(v138,v141)
  v143:u64 = const() {"value":64}
  v144:u64 = int.add.wrap(v142,v143)
  v145:u64 = const() {"value":7}
  v146:u64 = int.add.wrap(v144,v145)
  v147:u64 = const() {"value":18446744073709551608}
  v148:u64 = bit.and(v146,v147)
  v149:u64 = const() {"value":1}
  jump b21(v135,v136,v137,v138,v144,v148,v149,v141)
block b21(v150:readbuf,v151:mutbuf,v152:mutbuf,v153:u64,v154:u64,v155:u64,v156:u64,v157:u64)
  v158:u64 = const() {"value":8}
  v159:u64 = int.add.wrap(v157,v158)
  v160:bool = compare.le(v159,v153)
  branch v160 b22(v150,v151,v152,v153,v154,v155,v156,v157) b23(v150,v151,v152,v153,v154,v155,v156,v157)
block b22(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v177:usize = int.cast(v168) {"mode":"wrap"}
  v178:u64 = buffer.load.u64.le(v163,v177)
  v179:u64 = const() {"value":10448355523509058557}
  v180:bool = compare.eq(v178,v179)
  branch v180 b24(v161,v162,v163,v164,v165,v166,v167,v168,v178) b28(v161,v162,v163,v164,v165,v166,v167,v168,v178)
block b23(v169:readbuf,v170:mutbuf,v171:mutbuf,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64)
  v278:u64 = const() {"value":7}
  v279:u64 = bit.and(v172,v278)
  v280:u64 = const() {"value":0}
  v281:bool = compare.ne(v279,v280)
  branch v281 b34(v169,v170,v171,v172,v173,v174,v175,v176) b37(v169,v170,v171,v172,v173,v174,v175)
block b24(v181:readbuf,v182:mutbuf,v183:mutbuf,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64,v189:u64)
  v199:u64 = const() {"value":192}
  v200:bool = compare.gt(v187,v199)
  branch v200 b26(v181,v182,v183) b27(v181,v182,v183,v184,v185,v186,v187,v188,v189)
block b26(v201:readbuf,v202:mutbuf,v203:mutbuf)
  v219:u64 = const() {"value":4294967295}
  v220:u32 = int.cast(v219) {"mode":"wrap"}
  ret(v220)
block b27(v210:readbuf,v211:mutbuf,v212:mutbuf,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64)
  v221:u64 = const() {"value":24}
  v222:u64 = int.mul.wrap(v221,v216)
  v223:u64 = int.add.wrap(v215,v222)
  v224:u64 = const() {"value":8}
  v225:u64 = int.add.wrap(v223,v224)
  v226:u64 = const() {"value":8192}
  v227:u64 = int.sub.wrap(v217,v226)
  v228:usize = int.cast(v225) {"mode":"wrap"}
  _ = buffer.store.u64.le(v211,v228,v227)
  v229:u64 = const() {"value":1}
  v230:u64 = int.add.wrap(v216,v229)
  jump b28(v210,v211,v212,v213,v214,v215,v230,v217,v218)
block b28(v231:readbuf,v232:mutbuf,v233:mutbuf,v234:u64,v235:u64,v236:u64,v237:u64,v238:u64,v239:u64)
  v240:u64 = const() {"value":7}
  v241:u64 = bit.and(v238,v240)
  v242:u64 = const() {"value":0}
  v243:bool = compare.eq(v241,v242)
  branch v243 b29(v231,v232,v233,v234,v235,v236,v237,v238,v239) b31(v231,v232,v233,v234,v235,v236,v237,v238)
block b29(v244:readbuf,v245:mutbuf,v246:mutbuf,v247:u64,v248:u64,v249:u64,v250:u64,v251:u64,v252:u64)
  v262:u64 = const() {"value":8192}
  v263:u64 = int.sub.wrap(v251,v262)
  v264:u64 = const() {"value":64}
  v265:u64 = int.add.wrap(v263,v264)
  v266:usize = int.cast(v265) {"mode":"wrap"}
  _ = buffer.store.u64.le(v245,v266,v252)
  jump b31(v244,v245,v246,v247,v248,v249,v250,v251)
block b31(v267:readbuf,v268:mutbuf,v269:mutbuf,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64)
  v276:u64 = const() {"value":4}
  v277:u64 = int.add.wrap(v274,v276)
  jump b21(v267,v268,v269,v270,v271,v272,v273,v277)
block b34(v298:readbuf,v299:mutbuf,v300:mutbuf,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64)
  v306:bool = compare.lt(v305,v301)
  branch v306 b35(v298,v299,v300,v301,v302,v303,v304,v305) b37(v298,v299,v300,v301,v302,v303,v304)
block b35(v307:readbuf,v308:mutbuf,v309:mutbuf,v310:u64,v311:u64,v312:u64,v313:u64,v314:u64)
  v323:u64 = const() {"value":8192}
  v324:u64 = int.sub.wrap(v314,v323)
  v325:u64 = const() {"value":64}
  v326:u64 = int.add.wrap(v324,v325)
  v327:usize = int.cast(v314) {"mode":"wrap"}
  v328:u8 = buffer.load(v309,v327)
  v329:u64 = int.cast(v328) {"mode":"wrap"}
  v330:usize = int.cast(v326) {"mode":"wrap"}
  v331:u8 = int.cast(v329) {"mode":"wrap"}
  _ = buffer.store(v308,v330,v331)
  v332:u64 = const() {"value":1}
  v333:u64 = int.add.wrap(v314,v332)
  jump b34(v307,v308,v309,v310,v311,v312,v313,v333)
block b37(v334:readbuf,v335:mutbuf,v336:mutbuf,v337:u64,v338:u64,v339:u64,v340:u64)
  v342:u64 = const() {"value":2}
  v343:bool = compare.lt(v340,v342)
  branch v343 b39(v334,v335,v336,v337,v338,v339,v340,v343) b38(v334,v335,v336,v337,v338,v339,v340)
block b38(v344:readbuf,v345:mutbuf,v346:mutbuf,v347:u64,v348:u64,v349:u64,v350:u64)
  v362:u64 = const() {"value":32}
  v363:u64 = int.add.wrap(v349,v362)
  v364:usize = int.cast(v363) {"mode":"wrap"}
  v365:u64 = buffer.load.u64.le(v345,v364)
  v366:u64 = const() {"value":0}
  v367:bool = compare.ne(v365,v366)
  jump b39(v344,v345,v346,v347,v348,v349,v350,v367)
block b39(v353:readbuf,v354:mutbuf,v355:mutbuf,v356:u64,v357:u64,v358:u64,v359:u64,v361:bool)
  branch v361 b40(v353,v354,v355) b41(v353,v354,v355,v356,v357,v358,v359)
block b40(v368:readbuf,v369:mutbuf,v370:mutbuf)
  v384:u64 = const() {"value":4294967295}
  v385:u32 = int.cast(v384) {"mode":"wrap"}
  ret(v385)
block b41(v376:readbuf,v377:mutbuf,v378:mutbuf,v379:u64,v380:u64,v381:u64,v382:u64)
  v386:u64 = const() {"value":24}
  v387:u64 = int.mul.wrap(v382,v386)
  v388:u64 = int.add.wrap(v381,v387)
  v389:u64 = const() {"value":1}
  v390:u64 = int.add.wrap(v388,v389)
  v391:u64 = const() {"value":0}
  jump b42(v376,v377,v378,v379,v380,v381,v382,v391,v387,v388,v390,v389)
block b42(v392:readbuf,v393:mutbuf,v394:mutbuf,v395:u64,v396:u64,v397:u64,v398:u64,v399:u64,v400:u64,v401:u64,v402:u64,v403:u64)
  v404:u64 = const() {"value":8}
  v405:u64 = int.add.wrap(v399,v404)
  v406:usize = buffer.len(v392)
  v407:u64 = int.cast(v406) {"mode":"wrap"}
  v408:bool = compare.le(v405,v407)
  branch v408 b43(v392,v393,v394,v395,v396,v397,v398,v399,v400,v401,v402,v403) b44(v392,v393,v394,v396,v397,v398,v400,v401,v402,v403)
block b43(v409:readbuf,v410:mutbuf,v411:mutbuf,v412:u64,v413:u64,v414:u64,v415:u64,v416:u64,v417:u64,v418:u64,v419:u64,v420:u64)
  v433:usize = int.cast(v416) {"mode":"wrap"}
  v434:u64 = buffer.load.u64.le(v409,v433)
  v435:u64 = const() {"value":4294967295}
  v436:u64 = bit.and(v434,v435)
  v437:u64 = const() {"value":544105994}
  v438:bool = compare.eq(v436,v437)
  branch v438 b45(v409,v410,v411,v412,v413,v414,v415,v416,v417,v418,v419,v420) b65(v409,v410,v411,v412,v413,v414,v415,v416,v417,v418,v419,v420)
block b44(v421:readbuf,v422:mutbuf,v423:mutbuf,v425:u64,v426:u64,v427:u64,v429:u64,v430:u64,v431:u64,v432:u64)
  v813:bool = compare.ne(v432,v427)
  branch v813 b66(v421,v422,v423) b67(v421,v422,v423,v425,v426,v427,v429,v430,v431)
block b45(v439:readbuf,v440:mutbuf,v441:mutbuf,v442:u64,v443:u64,v444:u64,v445:u64,v446:u64,v447:u64,v448:u64,v449:u64,v450:u64)
  v463:bool = compare.ge(v450,v445)
  branch v463 b47(v439,v440,v441) b48(v439,v440,v441,v442,v443,v444,v445,v446,v447,v448,v449,v450)
block b47(v464:readbuf,v465:mutbuf,v466:mutbuf)
  v488:u64 = const() {"value":4294967295}
  v489:u32 = int.cast(v488) {"mode":"wrap"}
  ret(v489)
block b48(v476:readbuf,v477:mutbuf,v478:mutbuf,v479:u64,v480:u64,v481:u64,v482:u64,v483:u64,v484:u64,v485:u64,v486:u64,v487:u64)
  v490:u64 = const() {"value":24}
  v491:u64 = int.mul.wrap(v490,v487)
  v492:u64 = int.add.wrap(v481,v491)
  v493:u64 = int.sub.wrap(v486,v485)
  v494:u64 = const() {"value":2}
  v495:u64 = const() {"value":32}
  v496:u64 = int.shl.checked(v494,v495)
  v497:u64 = bit.or(v493,v496)
  v498:u64 = const() {"value":1}
  v499:u64 = const() {"value":48}
  v500:u64 = int.shl.checked(v498,v499)
  v501:u64 = bit.or(v497,v500)
  v502:usize = int.cast(v492) {"mode":"wrap"}
  _ = buffer.store.u64.le(v477,v502,v501)
  v503:u64 = const() {"value":8192}
  v504:u64 = int.sub.wrap(v479,v503)
  v505:u64 = int.add.wrap(v487,v498)
  v506:bool = compare.lt(v505,v482)
  branch v506 b49(v476,v477,v478,v479,v480,v481,v482,v483,v484,v485,v486,v487,v492) b51(v476,v477,v478,v479,v480,v481,v482,v483,v484,v485,v486,v487,v492,v504)
block b49(v507:readbuf,v508:mutbuf,v509:mutbuf,v510:u64,v511:u64,v512:u64,v513:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64,v519:u64)
  v535:u64 = const() {"value":32}
  v536:u64 = int.add.wrap(v519,v535)
  v537:usize = int.cast(v536) {"mode":"wrap"}
  v538:u64 = buffer.load.u64.le(v508,v537)
  jump b51(v507,v508,v509,v510,v511,v512,v513,v514,v515,v516,v517,v518,v519,v538)
block b51(v539:readbuf,v540:mutbuf,v541:mutbuf,v542:u64,v543:u64,v544:u64,v545:u64,v546:u64,v547:u64,v548:u64,v549:u64,v550:u64,v551:u64,v552:u64)
  v553:u64 = const() {"value":16}
  v554:u64 = int.add.wrap(v551,v553)
  v555:u64 = const() {"value":8}
  v556:u64 = int.add.wrap(v551,v555)
  v557:usize = int.cast(v556) {"mode":"wrap"}
  v558:u64 = buffer.load.u64.le(v540,v557)
  v559:u64 = int.sub.wrap(v552,v558)
  v560:usize = int.cast(v554) {"mode":"wrap"}
  _ = buffer.store.u64.le(v540,v560,v559)
  v561:u64 = const() {"value":4}
  v562:u64 = int.add.wrap(v546,v561)
  jump b52(v539,v540,v541,v542,v543,v544,v545,v562,v547,v548,v549,v550,v562)
block b52(v563:readbuf,v564:mutbuf,v565:mutbuf,v566:u64,v567:u64,v568:u64,v569:u64,v570:u64,v571:u64,v572:u64,v573:u64,v574:u64,v577:u64)
  v578:usize = buffer.len(v563)
  v579:u64 = int.cast(v578) {"mode":"wrap"}
  v580:bool = compare.lt(v570,v579)
  branch v580 b53(v563,v564,v565,v566,v567,v568,v569,v570,v571,v572,v573,v574,v577) b54(v563,v564,v565,v566,v567,v568,v569,v570,v571,v572,v573,v574,v577,v580)
block b53(v581:readbuf,v582:mutbuf,v583:mutbuf,v584:u64,v585:u64,v586:u64,v587:u64,v588:u64,v589:u64,v590:u64,v591:u64,v592:u64,v595:u64)
  v613:usize = int.cast(v588) {"mode":"wrap"}
  v614:u8 = buffer.load(v581,v613)
  v615:u64 = int.cast(v614) {"mode":"wrap"}
  v616:u64 = const() {"value":40}
  v617:bool = compare.ne(v615,v616)
  jump b54(v581,v582,v583,v584,v585,v586,v587,v588,v589,v590,v591,v592,v595,v617)
block b54(v597:readbuf,v598:mutbuf,v599:mutbuf,v600:u64,v601:u64,v602:u64,v603:u64,v604:u64,v605:u64,v606:u64,v607:u64,v608:u64,v611:u64,v612:bool)
  branch v612 b55(v597,v598,v599,v600,v601,v602,v603,v604,v605,v606,v607,v608,v611) b56(v597,v598,v599,v600,v601,v602,v603,v604,v605,v606,v607,v608,v611)
block b55(v618:readbuf,v619:mutbuf,v620:mutbuf,v621:u64,v622:u64,v623:u64,v624:u64,v625:u64,v626:u64,v627:u64,v628:u64,v629:u64,v632:u64)
  v648:u64 = int.sub.wrap(v625,v632)
  v649:u64 = const() {"value":64}
  v650:bool = compare.ge(v648,v649)
  branch v650 b58(v618,v619,v620,v621,v622,v623,v624,v625,v626,v627,v628,v629,v632,v650) b57(v618,v619,v620,v621,v622,v623,v624,v625,v626,v627,v628,v629,v632)
block b56(v633:readbuf,v634:mutbuf,v635:mutbuf,v636:u64,v637:u64,v638:u64,v639:u64,v640:u64,v641:u64,v642:u64,v643:u64,v644:u64,v647:u64)
  v728:bool = compare.eq(v640,v647)
  branch v728 b62(v633,v634,v635,v636,v637,v638,v639,v640,v641,v642,v643,v644,v728) b61(v633,v634,v635,v636,v637,v638,v639,v640,v641,v642,v643,v644)
block b57(v651:readbuf,v652:mutbuf,v653:mutbuf,v654:u64,v655:u64,v656:u64,v657:u64,v658:u64,v659:u64,v660:u64,v661:u64,v662:u64,v665:u64)
  v683:usize = int.cast(v658) {"mode":"wrap"}
  v684:u8 = buffer.load(v651,v683)
  v685:u64 = int.cast(v684) {"mode":"wrap"}
  v686:u64 = const() {"value":32}
  v687:bool = compare.le(v685,v686)
  jump b58(v651,v652,v653,v654,v655,v656,v657,v658,v659,v660,v661,v662,v665,v687)
block b58(v667:readbuf,v668:mutbuf,v669:mutbuf,v670:u64,v671:u64,v672:u64,v673:u64,v674:u64,v675:u64,v676:u64,v677:u64,v678:u64,v681:u64,v682:bool)
  branch v682 b59(v667,v668,v669) b60(v667,v668,v669,v670,v671,v672,v673,v674,v675,v676,v677,v678,v681)
block b59(v688:readbuf,v689:mutbuf,v690:mutbuf)
  v718:u64 = const() {"value":4294967295}
  v719:u32 = int.cast(v718) {"mode":"wrap"}
  ret(v719)
block b60(v703:readbuf,v704:mutbuf,v705:mutbuf,v706:u64,v707:u64,v708:u64,v709:u64,v710:u64,v711:u64,v712:u64,v713:u64,v714:u64,v717:u64)
  v720:usize = int.cast(v710) {"mode":"wrap"}
  v721:u8 = buffer.load(v703,v720)
  v722:u64 = int.cast(v721) {"mode":"wrap"}
  v723:usize = int.cast(v713) {"mode":"wrap"}
  v724:u8 = int.cast(v722) {"mode":"wrap"}
  _ = buffer.store(v704,v723,v724)
  v725:u64 = const() {"value":1}
  v726:u64 = int.add.wrap(v713,v725)
  v727:u64 = int.add.wrap(v710,v725)
  jump b52(v703,v704,v705,v706,v707,v708,v709,v727,v711,v712,v726,v714,v717)
block b61(v729:readbuf,v730:mutbuf,v731:mutbuf,v732:u64,v733:u64,v734:u64,v735:u64,v736:u64,v737:u64,v738:u64,v739:u64,v740:u64)
  v761:usize = buffer.len(v729)
  v762:u64 = int.cast(v761) {"mode":"wrap"}
  v763:bool = compare.eq(v736,v762)
  jump b62(v729,v730,v731,v732,v733,v734,v735,v736,v737,v738,v739,v740,v763)
block b62(v745:readbuf,v746:mutbuf,v747:mutbuf,v748:u64,v749:u64,v750:u64,v751:u64,v752:u64,v753:u64,v754:u64,v755:u64,v756:u64,v760:bool)
  branch v760 b63(v745,v746,v747) b64(v745,v746,v747,v748,v749,v750,v751,v752,v753,v754,v755,v756)
block b63(v764:readbuf,v765:mutbuf,v766:mutbuf)
  v794:u64 = const() {"value":4294967295}
  v795:u32 = int.cast(v794) {"mode":"wrap"}
  ret(v795)
block b64(v779:readbuf,v780:mutbuf,v781:mutbuf,v782:u64,v783:u64,v784:u64,v785:u64,v786:u64,v787:u64,v788:u64,v789:u64,v790:u64)
  v796:u64 = const() {"value":1}
  v797:u64 = int.add.wrap(v789,v796)
  v798:u64 = int.add.wrap(v790,v796)
  jump b65(v779,v780,v781,v782,v783,v784,v785,v786,v787,v788,v797,v798)
block b65(v799:readbuf,v800:mutbuf,v801:mutbuf,v802:u64,v803:u64,v804:u64,v805:u64,v806:u64,v807:u64,v808:u64,v809:u64,v810:u64)
  v811:u64 = const() {"value":1}
  v812:u64 = int.add.wrap(v806,v811)
  jump b42(v799,v800,v801,v802,v803,v804,v805,v812,v807,v808,v809,v810)
block b66(v814:readbuf,v815:mutbuf,v816:mutbuf)
  v838:u64 = const() {"value":4294967295}
  v839:u32 = int.cast(v838) {"mode":"wrap"}
  ret(v839)
block b67(v826:readbuf,v827:mutbuf,v828:mutbuf,v830:u64,v831:u64,v832:u64,v834:u64,v835:u64,v836:u64)
  v840:u64 = call(v827,v836) {"function":"f2"}
  v841:u64 = const() {"value":33}
  v842:u64 = int.add.wrap(v836,v841)
  v843:u64 = const() {"value":7}
  v844:u64 = int.add.wrap(v842,v843)
  v845:u64 = const() {"value":18446744073709551608}
  v846:u64 = bit.and(v844,v845)
  v847:u64 = const() {"value":0}
  v848:u64 = const() {"value":282584257676671}
  v849:usize = int.cast(v847) {"mode":"wrap"}
  _ = buffer.store.u64.le(v827,v849,v848)
  v850:u64 = const() {"value":16}
  v851:u64 = const() {"value":4306960385}
  v852:usize = int.cast(v850) {"mode":"wrap"}
  _ = buffer.store.u64.le(v827,v852,v851)
  v853:u64 = const() {"value":40}
  v854:usize = int.cast(v853) {"mode":"wrap"}
  _ = buffer.store.u64.le(v827,v854,v846)
  v855:u64 = const() {"value":48}
  v856:u64 = const() {"value":64}
  v857:u64 = const() {"value":32}
  v858:u64 = int.shl.checked(v856,v857)
  v859:usize = int.cast(v855) {"mode":"wrap"}
  _ = buffer.store.u64.le(v827,v859,v858)
  v860:u64 = const() {"value":56}
  v861:u64 = const() {"value":1125921385873408}
  v862:usize = int.cast(v860) {"mode":"wrap"}
  _ = buffer.store.u64.le(v827,v862,v861)
  v863:u64 = int.add.wrap(v846,v856)
  v864:u64 = const() {"value":1}
  v865:u64 = const() {"value":6}
  v866:u64 = int.sub.wrap(v830,v856)
  v867:u64 = const() {"value":4}
  v868:u64 = call(v827,v863,v864,v864,v865,v856,v866,v867) {"function":"f1"}
  v869:u64 = const() {"value":128}
  v870:u64 = int.add.wrap(v846,v869)
  v871:u64 = const() {"value":2}
  v872:u64 = const() {"value":8}
  v873:u64 = call(v827,v870,v843,v871,v847,v831,v834,v872) {"function":"f1"}
  v874:u64 = const() {"value":168}
  v875:u64 = int.add.wrap(v846,v874)
  v876:u64 = const() {"value":3}
  v877:u64 = int.shl.checked(v832,v857)
  v878:u64 = bit.or(v876,v877)
  v879:usize = int.cast(v875) {"mode":"wrap"}
  _ = buffer.store.u64.le(v827,v879,v878)
  v880:u64 = const() {"value":184}
  v881:u64 = int.add.wrap(v846,v880)
  v882:u64 = const() {"value":24}
  v883:usize = int.cast(v881) {"mode":"wrap"}
  _ = buffer.store.u64.le(v827,v883,v882)
  v884:u64 = const() {"value":192}
  v885:u64 = int.add.wrap(v846,v884)
  v886:u64 = const() {"value":15}
  v887:u64 = int.sub.wrap(v836,v835)
  v888:u64 = call(v827,v885,v886,v876,v847,v835,v887,v864) {"function":"f1"}
  v889:u64 = const() {"value":256}
  v890:u64 = int.add.wrap(v846,v889)
  v891:u64 = const() {"value":23}
  v892:u64 = call(v827,v890,v891,v876,v847,v836,v841,v864) {"function":"f1"}
  v893:u64 = const() {"value":320}
  v894:u64 = int.add.wrap(v846,v893)
  v895:u32 = int.cast(v894) {"mode":"wrap"}
  ret(v895)
end
fn f1(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":32}
  v9:u64 = int.shl.checked(v3,v8)
  v10:u64 = bit.or(v2,v9)
  v11:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v11,v10)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v1,v12)
  v14:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v14,v4)
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v1,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v5)
  v18:u64 = int.add.wrap(v1,v8)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v19,v6)
  v20:u64 = const() {"value":48}
  v21:u64 = int.add.wrap(v1,v20)
  v22:usize = int.cast(v21) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v22,v7)
  v23:u64 = const() {"value":1}
  ret(v23)
end
fn f2(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v20:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v2)
  ret(v2)
end
