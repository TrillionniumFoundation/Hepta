hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":4194304}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v13:u32 = call(v7,v8,v9) {"function":"f2"}
  ret(v13)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v14:usize = buffer.len(v11)
  v15:u64 = int.cast(v14) {"mode":"wrap"}
  v16:u64 = const() {"value":4194304}
  v17:bool = compare.ne(v15,v16)
  branch v17 b4(v10,v11,v12,v17) b3(v10,v11,v12)
block b3(v18:readbuf,v19:mutbuf,v20:mutbuf)
  v26:usize = buffer.len(v20)
  v27:u64 = int.cast(v26) {"mode":"wrap"}
  v28:u64 = const() {"value":8192}
  v29:bool = compare.lt(v27,v28)
  jump b4(v18,v19,v20,v29)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:bool)
  branch v25 b6(v22,v23,v24,v25) b5(v22,v23,v24)
block b5(v30:readbuf,v31:mutbuf,v32:mutbuf)
  v38:usize = buffer.len(v32)
  v39:u64 = int.cast(v38) {"mode":"wrap"}
  v40:u64 = const() {"value":1048576}
  v41:bool = compare.gt(v39,v40)
  jump b6(v30,v31,v32,v41)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf,v37:bool)
  branch v37 b7(v34,v35,v36) b8(v34,v35,v36)
block b7(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v48:u64 = const() {"value":4294967295}
  v49:u32 = int.cast(v48) {"mode":"wrap"}
  ret(v49)
block b8(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v50:u64 = const() {"value":96}
  v51:usize = int.cast(v50) {"mode":"wrap"}
  v52:u64 = buffer.load.u64.le(v47,v51)
  v53:u64 = const() {"value":8208}
  v54:bool = compare.lt(v52,v53)
  branch v54 b10(v45,v46,v47,v52,v54) b9(v45,v46,v47,v52)
block b9(v55:readbuf,v56:mutbuf,v57:mutbuf,v58:u64)
  v65:usize = buffer.len(v57)
  v66:u64 = int.cast(v65) {"mode":"wrap"}
  v67:bool = compare.gt(v58,v66)
  jump b10(v55,v56,v57,v58,v67)
block b10(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:bool)
  branch v64 b12(v60,v61,v62,v63,v64) b11(v60,v61,v62,v63)
block b11(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:u64)
  v78:u64 = const() {"value":3}
  v79:u64 = bit.and(v71,v78)
  v80:u64 = const() {"value":0}
  v81:bool = compare.ne(v79,v80)
  jump b12(v68,v69,v70,v71,v81)
block b12(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:bool)
  branch v77 b13(v73,v74,v75) b14(v73,v74,v75,v76)
block b13(v82:readbuf,v83:mutbuf,v84:mutbuf)
  v90:u64 = const() {"value":4294967295}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b14(v86:readbuf,v87:mutbuf,v88:mutbuf,v89:u64)
  v92:u64 = const() {"value":0}
  v93:usize = int.cast(v92) {"mode":"wrap"}
  v94:u64 = buffer.load.u64.le(v88,v93)
  v95:u64 = const() {"value":282584257676671}
  v96:bool = compare.ne(v94,v95)
  branch v96 b16(v86,v87,v88,v89,v96) b15(v86,v87,v88,v89)
block b15(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64)
  v107:u64 = const() {"value":24}
  v108:usize = int.cast(v107) {"mode":"wrap"}
  v109:u64 = buffer.load.u64.le(v99,v108)
  v110:u64 = const() {"value":4194544}
  v111:bool = compare.ne(v109,v110)
  jump b16(v97,v98,v99,v100,v111)
block b16(v102:readbuf,v103:mutbuf,v104:mutbuf,v105:u64,v106:bool)
  branch v106 b17(v102,v103,v104) b18(v102,v103,v104,v105)
block b17(v112:readbuf,v113:mutbuf,v114:mutbuf)
  v120:u64 = const() {"value":4294967295}
  v121:u32 = int.cast(v120) {"mode":"wrap"}
  ret(v121)
block b18(v116:readbuf,v117:mutbuf,v118:mutbuf,v119:u64)
  v122:u64 = const() {"value":104}
  v123:usize = int.cast(v122) {"mode":"wrap"}
  v124:u64 = buffer.load.u64.le(v118,v123)
  v125:bool = compare.ne(v124,v119)
  branch v125 b20(v116,v117,v118,v119,v125) b19(v116,v117,v118,v119)
block b19(v126:readbuf,v127:mutbuf,v128:mutbuf,v129:u64)
  v136:u64 = const() {"value":128}
  v137:usize = int.cast(v136) {"mode":"wrap"}
  v138:u64 = buffer.load.u64.le(v128,v137)
  v139:usize = buffer.len(v128)
  v140:u64 = int.cast(v139) {"mode":"wrap"}
  v141:bool = compare.ne(v138,v140)
  jump b20(v126,v127,v128,v129,v141)
block b20(v131:readbuf,v132:mutbuf,v133:mutbuf,v134:u64,v135:bool)
  branch v135 b21(v131,v132,v133) b22(v131,v132,v133,v134)
block b21(v142:readbuf,v143:mutbuf,v144:mutbuf)
  v150:u64 = const() {"value":4294967295}
  v151:u32 = int.cast(v150) {"mode":"wrap"}
  ret(v151)
block b22(v146:readbuf,v147:mutbuf,v148:mutbuf,v149:u64)
  v152:u64 = const() {"value":8192}
  v153:u64 = int.sub.wrap(v149,v152)
  v154:u64 = const() {"value":64}
  v155:u64 = int.add.wrap(v153,v154)
  v156:u64 = const() {"value":7}
  v157:u64 = int.add.wrap(v155,v156)
  v158:u64 = const() {"value":18446744073709551608}
  v159:u64 = bit.and(v157,v158)
  v160:u64 = const() {"value":1}
  jump b23(v146,v147,v148,v149,v155,v159,v160,v152)
block b23(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v169:u64 = const() {"value":8}
  v170:u64 = int.add.wrap(v168,v169)
  v171:bool = compare.le(v170,v164)
  branch v171 b24(v161,v162,v163,v164,v165,v166,v167,v168) b25(v161,v162,v163,v164,v165,v166,v167,v168)
block b24(v172:readbuf,v173:mutbuf,v174:mutbuf,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64)
  v188:usize = int.cast(v179) {"mode":"wrap"}
  v189:u64 = buffer.load.u64.le(v174,v188)
  v190:u64 = const() {"value":10448355523509058557}
  v191:bool = compare.eq(v189,v190)
  branch v191 b26(v172,v173,v174,v175,v176,v177,v178,v179,v189) b30(v172,v173,v174,v175,v176,v177,v178,v179,v189)
block b25(v180:readbuf,v181:mutbuf,v182:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64)
  v289:u64 = const() {"value":7}
  v290:u64 = bit.and(v183,v289)
  v291:u64 = const() {"value":0}
  v292:bool = compare.ne(v290,v291)
  branch v292 b36(v180,v181,v182,v183,v184,v185,v186,v187) b39(v180,v181,v182,v183,v184,v185,v186)
block b26(v192:readbuf,v193:mutbuf,v194:mutbuf,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64)
  v210:u64 = const() {"value":192}
  v211:bool = compare.gt(v198,v210)
  branch v211 b28(v192,v193,v194) b29(v192,v193,v194,v195,v196,v197,v198,v199,v200)
block b28(v212:readbuf,v213:mutbuf,v214:mutbuf)
  v230:u64 = const() {"value":4294967295}
  v231:u32 = int.cast(v230) {"mode":"wrap"}
  ret(v231)
block b29(v221:readbuf,v222:mutbuf,v223:mutbuf,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64)
  v232:u64 = const() {"value":24}
  v233:u64 = int.mul.wrap(v232,v227)
  v234:u64 = int.add.wrap(v226,v233)
  v235:u64 = const() {"value":8}
  v236:u64 = int.add.wrap(v234,v235)
  v237:u64 = const() {"value":8192}
  v238:u64 = int.sub.wrap(v228,v237)
  v239:usize = int.cast(v236) {"mode":"wrap"}
  _ = buffer.store.u64.le(v222,v239,v238)
  v240:u64 = const() {"value":1}
  v241:u64 = int.add.wrap(v227,v240)
  jump b30(v221,v222,v223,v224,v225,v226,v241,v228,v229)
block b30(v242:readbuf,v243:mutbuf,v244:mutbuf,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64)
  v251:u64 = const() {"value":7}
  v252:u64 = bit.and(v249,v251)
  v253:u64 = const() {"value":0}
  v254:bool = compare.eq(v252,v253)
  branch v254 b31(v242,v243,v244,v245,v246,v247,v248,v249,v250) b33(v242,v243,v244,v245,v246,v247,v248,v249)
block b31(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64)
  v273:u64 = const() {"value":8192}
  v274:u64 = int.sub.wrap(v262,v273)
  v275:u64 = const() {"value":64}
  v276:u64 = int.add.wrap(v274,v275)
  v277:usize = int.cast(v276) {"mode":"wrap"}
  _ = buffer.store.u64.le(v256,v277,v263)
  jump b33(v255,v256,v257,v258,v259,v260,v261,v262)
block b33(v278:readbuf,v279:mutbuf,v280:mutbuf,v281:u64,v282:u64,v283:u64,v284:u64,v285:u64)
  v287:u64 = const() {"value":4}
  v288:u64 = int.add.wrap(v285,v287)
  jump b23(v278,v279,v280,v281,v282,v283,v284,v288)
block b36(v309:readbuf,v310:mutbuf,v311:mutbuf,v312:u64,v313:u64,v314:u64,v315:u64,v316:u64)
  v317:bool = compare.lt(v316,v312)
  branch v317 b37(v309,v310,v311,v312,v313,v314,v315,v316) b39(v309,v310,v311,v312,v313,v314,v315)
block b37(v318:readbuf,v319:mutbuf,v320:mutbuf,v321:u64,v322:u64,v323:u64,v324:u64,v325:u64)
  v334:u64 = const() {"value":8192}
  v335:u64 = int.sub.wrap(v325,v334)
  v336:u64 = const() {"value":64}
  v337:u64 = int.add.wrap(v335,v336)
  v338:usize = int.cast(v325) {"mode":"wrap"}
  v339:u8 = buffer.load(v320,v338)
  v340:u64 = int.cast(v339) {"mode":"wrap"}
  v341:usize = int.cast(v337) {"mode":"wrap"}
  v342:u8 = int.cast(v340) {"mode":"wrap"}
  _ = buffer.store(v319,v341,v342)
  v343:u64 = const() {"value":1}
  v344:u64 = int.add.wrap(v325,v343)
  jump b36(v318,v319,v320,v321,v322,v323,v324,v344)
block b39(v345:readbuf,v346:mutbuf,v347:mutbuf,v348:u64,v349:u64,v350:u64,v351:u64)
  v353:u64 = const() {"value":2}
  v354:bool = compare.lt(v351,v353)
  branch v354 b41(v345,v346,v347,v348,v349,v350,v351,v354) b40(v345,v346,v347,v348,v349,v350,v351)
block b40(v355:readbuf,v356:mutbuf,v357:mutbuf,v358:u64,v359:u64,v360:u64,v361:u64)
  v373:u64 = const() {"value":32}
  v374:u64 = int.add.wrap(v360,v373)
  v375:usize = int.cast(v374) {"mode":"wrap"}
  v376:u64 = buffer.load.u64.le(v356,v375)
  v377:u64 = const() {"value":0}
  v378:bool = compare.ne(v376,v377)
  jump b41(v355,v356,v357,v358,v359,v360,v361,v378)
block b41(v364:readbuf,v365:mutbuf,v366:mutbuf,v367:u64,v368:u64,v369:u64,v370:u64,v372:bool)
  branch v372 b42(v364,v365,v366) b43(v364,v365,v366,v367,v368,v369,v370)
block b42(v379:readbuf,v380:mutbuf,v381:mutbuf)
  v395:u64 = const() {"value":4294967295}
  v396:u32 = int.cast(v395) {"mode":"wrap"}
  ret(v396)
block b43(v387:readbuf,v388:mutbuf,v389:mutbuf,v390:u64,v391:u64,v392:u64,v393:u64)
  v397:u64 = const() {"value":24}
  v398:u64 = int.mul.wrap(v393,v397)
  v399:u64 = int.add.wrap(v392,v398)
  v400:u64 = const() {"value":1}
  v401:u64 = int.add.wrap(v399,v400)
  v402:u64 = const() {"value":0}
  jump b44(v387,v388,v389,v390,v391,v392,v393,v402,v398,v399,v401,v400)
block b44(v403:readbuf,v404:mutbuf,v405:mutbuf,v406:u64,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v412:u64,v413:u64,v414:u64)
  v415:u64 = const() {"value":8}
  v416:u64 = int.add.wrap(v410,v415)
  v417:usize = buffer.len(v403)
  v418:u64 = int.cast(v417) {"mode":"wrap"}
  v419:bool = compare.le(v416,v418)
  branch v419 b45(v403,v404,v405,v406,v407,v408,v409,v410,v411,v412,v413,v414) b46(v403,v404,v405,v407,v408,v409,v411,v412,v413,v414)
block b45(v420:readbuf,v421:mutbuf,v422:mutbuf,v423:u64,v424:u64,v425:u64,v426:u64,v427:u64,v428:u64,v429:u64,v430:u64,v431:u64)
  v444:usize = int.cast(v427) {"mode":"wrap"}
  v445:u64 = buffer.load.u64.le(v420,v444)
  v446:u64 = const() {"value":4294967295}
  v447:u64 = bit.and(v445,v446)
  v448:u64 = const() {"value":544105994}
  v449:bool = compare.eq(v447,v448)
  branch v449 b47(v420,v421,v422,v423,v424,v425,v426,v427,v428,v429,v430,v431) b67(v420,v421,v422,v423,v424,v425,v426,v427,v428,v429,v430,v431)
block b46(v432:readbuf,v433:mutbuf,v434:mutbuf,v436:u64,v437:u64,v438:u64,v440:u64,v441:u64,v442:u64,v443:u64)
  v824:bool = compare.ne(v443,v438)
  branch v824 b68(v432,v433,v434) b69(v432,v433,v434,v436,v437,v438,v440,v441,v442)
block b47(v450:readbuf,v451:mutbuf,v452:mutbuf,v453:u64,v454:u64,v455:u64,v456:u64,v457:u64,v458:u64,v459:u64,v460:u64,v461:u64)
  v474:bool = compare.ge(v461,v456)
  branch v474 b49(v450,v451,v452) b50(v450,v451,v452,v453,v454,v455,v456,v457,v458,v459,v460,v461)
block b49(v475:readbuf,v476:mutbuf,v477:mutbuf)
  v499:u64 = const() {"value":4294967295}
  v500:u32 = int.cast(v499) {"mode":"wrap"}
  ret(v500)
block b50(v487:readbuf,v488:mutbuf,v489:mutbuf,v490:u64,v491:u64,v492:u64,v493:u64,v494:u64,v495:u64,v496:u64,v497:u64,v498:u64)
  v501:u64 = const() {"value":24}
  v502:u64 = int.mul.wrap(v501,v498)
  v503:u64 = int.add.wrap(v492,v502)
  v504:u64 = int.sub.wrap(v497,v496)
  v505:u64 = const() {"value":2}
  v506:u64 = const() {"value":32}
  v507:u64 = int.shl.checked(v505,v506)
  v508:u64 = bit.or(v504,v507)
  v509:u64 = const() {"value":1}
  v510:u64 = const() {"value":48}
  v511:u64 = int.shl.checked(v509,v510)
  v512:u64 = bit.or(v508,v511)
  v513:usize = int.cast(v503) {"mode":"wrap"}
  _ = buffer.store.u64.le(v488,v513,v512)
  v514:u64 = const() {"value":8192}
  v515:u64 = int.sub.wrap(v490,v514)
  v516:u64 = int.add.wrap(v498,v509)
  v517:bool = compare.lt(v516,v493)
  branch v517 b51(v487,v488,v489,v490,v491,v492,v493,v494,v495,v496,v497,v498,v503) b53(v487,v488,v489,v490,v491,v492,v493,v494,v495,v496,v497,v498,v503,v515)
block b51(v518:readbuf,v519:mutbuf,v520:mutbuf,v521:u64,v522:u64,v523:u64,v524:u64,v525:u64,v526:u64,v527:u64,v528:u64,v529:u64,v530:u64)
  v546:u64 = const() {"value":32}
  v547:u64 = int.add.wrap(v530,v546)
  v548:usize = int.cast(v547) {"mode":"wrap"}
  v549:u64 = buffer.load.u64.le(v519,v548)
  jump b53(v518,v519,v520,v521,v522,v523,v524,v525,v526,v527,v528,v529,v530,v549)
block b53(v550:readbuf,v551:mutbuf,v552:mutbuf,v553:u64,v554:u64,v555:u64,v556:u64,v557:u64,v558:u64,v559:u64,v560:u64,v561:u64,v562:u64,v563:u64)
  v564:u64 = const() {"value":16}
  v565:u64 = int.add.wrap(v562,v564)
  v566:u64 = const() {"value":8}
  v567:u64 = int.add.wrap(v562,v566)
  v568:usize = int.cast(v567) {"mode":"wrap"}
  v569:u64 = buffer.load.u64.le(v551,v568)
  v570:u64 = int.sub.wrap(v563,v569)
  v571:usize = int.cast(v565) {"mode":"wrap"}
  _ = buffer.store.u64.le(v551,v571,v570)
  v572:u64 = const() {"value":4}
  v573:u64 = int.add.wrap(v557,v572)
  jump b54(v550,v551,v552,v553,v554,v555,v556,v573,v558,v559,v560,v561,v573)
block b54(v574:readbuf,v575:mutbuf,v576:mutbuf,v577:u64,v578:u64,v579:u64,v580:u64,v581:u64,v582:u64,v583:u64,v584:u64,v585:u64,v588:u64)
  v589:usize = buffer.len(v574)
  v590:u64 = int.cast(v589) {"mode":"wrap"}
  v591:bool = compare.lt(v581,v590)
  branch v591 b55(v574,v575,v576,v577,v578,v579,v580,v581,v582,v583,v584,v585,v588) b56(v574,v575,v576,v577,v578,v579,v580,v581,v582,v583,v584,v585,v588,v591)
block b55(v592:readbuf,v593:mutbuf,v594:mutbuf,v595:u64,v596:u64,v597:u64,v598:u64,v599:u64,v600:u64,v601:u64,v602:u64,v603:u64,v606:u64)
  v624:usize = int.cast(v599) {"mode":"wrap"}
  v625:u8 = buffer.load(v592,v624)
  v626:u64 = int.cast(v625) {"mode":"wrap"}
  v627:u64 = const() {"value":40}
  v628:bool = compare.ne(v626,v627)
  jump b56(v592,v593,v594,v595,v596,v597,v598,v599,v600,v601,v602,v603,v606,v628)
block b56(v608:readbuf,v609:mutbuf,v610:mutbuf,v611:u64,v612:u64,v613:u64,v614:u64,v615:u64,v616:u64,v617:u64,v618:u64,v619:u64,v622:u64,v623:bool)
  branch v623 b57(v608,v609,v610,v611,v612,v613,v614,v615,v616,v617,v618,v619,v622) b58(v608,v609,v610,v611,v612,v613,v614,v615,v616,v617,v618,v619,v622)
block b57(v629:readbuf,v630:mutbuf,v631:mutbuf,v632:u64,v633:u64,v634:u64,v635:u64,v636:u64,v637:u64,v638:u64,v639:u64,v640:u64,v643:u64)
  v659:u64 = int.sub.wrap(v636,v643)
  v660:u64 = const() {"value":64}
  v661:bool = compare.ge(v659,v660)
  branch v661 b60(v629,v630,v631,v632,v633,v634,v635,v636,v637,v638,v639,v640,v643,v661) b59(v629,v630,v631,v632,v633,v634,v635,v636,v637,v638,v639,v640,v643)
block b58(v644:readbuf,v645:mutbuf,v646:mutbuf,v647:u64,v648:u64,v649:u64,v650:u64,v651:u64,v652:u64,v653:u64,v654:u64,v655:u64,v658:u64)
  v739:bool = compare.eq(v651,v658)
  branch v739 b64(v644,v645,v646,v647,v648,v649,v650,v651,v652,v653,v654,v655,v739) b63(v644,v645,v646,v647,v648,v649,v650,v651,v652,v653,v654,v655)
block b59(v662:readbuf,v663:mutbuf,v664:mutbuf,v665:u64,v666:u64,v667:u64,v668:u64,v669:u64,v670:u64,v671:u64,v672:u64,v673:u64,v676:u64)
  v694:usize = int.cast(v669) {"mode":"wrap"}
  v695:u8 = buffer.load(v662,v694)
  v696:u64 = int.cast(v695) {"mode":"wrap"}
  v697:u64 = const() {"value":32}
  v698:bool = compare.le(v696,v697)
  jump b60(v662,v663,v664,v665,v666,v667,v668,v669,v670,v671,v672,v673,v676,v698)
block b60(v678:readbuf,v679:mutbuf,v680:mutbuf,v681:u64,v682:u64,v683:u64,v684:u64,v685:u64,v686:u64,v687:u64,v688:u64,v689:u64,v692:u64,v693:bool)
  branch v693 b61(v678,v679,v680) b62(v678,v679,v680,v681,v682,v683,v684,v685,v686,v687,v688,v689,v692)
block b61(v699:readbuf,v700:mutbuf,v701:mutbuf)
  v729:u64 = const() {"value":4294967295}
  v730:u32 = int.cast(v729) {"mode":"wrap"}
  ret(v730)
block b62(v714:readbuf,v715:mutbuf,v716:mutbuf,v717:u64,v718:u64,v719:u64,v720:u64,v721:u64,v722:u64,v723:u64,v724:u64,v725:u64,v728:u64)
  v731:usize = int.cast(v721) {"mode":"wrap"}
  v732:u8 = buffer.load(v714,v731)
  v733:u64 = int.cast(v732) {"mode":"wrap"}
  v734:usize = int.cast(v724) {"mode":"wrap"}
  v735:u8 = int.cast(v733) {"mode":"wrap"}
  _ = buffer.store(v715,v734,v735)
  v736:u64 = const() {"value":1}
  v737:u64 = int.add.wrap(v724,v736)
  v738:u64 = int.add.wrap(v721,v736)
  jump b54(v714,v715,v716,v717,v718,v719,v720,v738,v722,v723,v737,v725,v728)
block b63(v740:readbuf,v741:mutbuf,v742:mutbuf,v743:u64,v744:u64,v745:u64,v746:u64,v747:u64,v748:u64,v749:u64,v750:u64,v751:u64)
  v772:usize = buffer.len(v740)
  v773:u64 = int.cast(v772) {"mode":"wrap"}
  v774:bool = compare.eq(v747,v773)
  jump b64(v740,v741,v742,v743,v744,v745,v746,v747,v748,v749,v750,v751,v774)
block b64(v756:readbuf,v757:mutbuf,v758:mutbuf,v759:u64,v760:u64,v761:u64,v762:u64,v763:u64,v764:u64,v765:u64,v766:u64,v767:u64,v771:bool)
  branch v771 b65(v756,v757,v758) b66(v756,v757,v758,v759,v760,v761,v762,v763,v764,v765,v766,v767)
block b65(v775:readbuf,v776:mutbuf,v777:mutbuf)
  v805:u64 = const() {"value":4294967295}
  v806:u32 = int.cast(v805) {"mode":"wrap"}
  ret(v806)
block b66(v790:readbuf,v791:mutbuf,v792:mutbuf,v793:u64,v794:u64,v795:u64,v796:u64,v797:u64,v798:u64,v799:u64,v800:u64,v801:u64)
  v807:u64 = const() {"value":1}
  v808:u64 = int.add.wrap(v800,v807)
  v809:u64 = int.add.wrap(v801,v807)
  jump b67(v790,v791,v792,v793,v794,v795,v796,v797,v798,v799,v808,v809)
block b67(v810:readbuf,v811:mutbuf,v812:mutbuf,v813:u64,v814:u64,v815:u64,v816:u64,v817:u64,v818:u64,v819:u64,v820:u64,v821:u64)
  v822:u64 = const() {"value":1}
  v823:u64 = int.add.wrap(v817,v822)
  jump b44(v810,v811,v812,v813,v814,v815,v816,v823,v818,v819,v820,v821)
block b68(v825:readbuf,v826:mutbuf,v827:mutbuf)
  v849:u64 = const() {"value":4294967295}
  v850:u32 = int.cast(v849) {"mode":"wrap"}
  ret(v850)
block b69(v837:readbuf,v838:mutbuf,v839:mutbuf,v841:u64,v842:u64,v843:u64,v845:u64,v846:u64,v847:u64)
  v851:u64 = call(v838,v847) {"function":"f8"}
  v852:u64 = const() {"value":33}
  v853:u64 = int.add.wrap(v847,v852)
  v854:u64 = const() {"value":7}
  v855:u64 = int.add.wrap(v853,v854)
  v856:u64 = const() {"value":18446744073709551608}
  v857:u64 = bit.and(v855,v856)
  v858:u64 = const() {"value":0}
  v859:u64 = const() {"value":282584257676671}
  v860:usize = int.cast(v858) {"mode":"wrap"}
  _ = buffer.store.u64.le(v838,v860,v859)
  v861:u64 = const() {"value":16}
  v862:u64 = const() {"value":4306960385}
  v863:usize = int.cast(v861) {"mode":"wrap"}
  _ = buffer.store.u64.le(v838,v863,v862)
  v864:u64 = const() {"value":40}
  v865:usize = int.cast(v864) {"mode":"wrap"}
  _ = buffer.store.u64.le(v838,v865,v857)
  v866:u64 = const() {"value":48}
  v867:u64 = const() {"value":64}
  v868:u64 = const() {"value":32}
  v869:u64 = int.shl.checked(v867,v868)
  v870:usize = int.cast(v866) {"mode":"wrap"}
  _ = buffer.store.u64.le(v838,v870,v869)
  v871:u64 = const() {"value":56}
  v872:u64 = const() {"value":1125921385873408}
  v873:usize = int.cast(v871) {"mode":"wrap"}
  _ = buffer.store.u64.le(v838,v873,v872)
  v874:u64 = int.add.wrap(v857,v867)
  v875:u64 = const() {"value":1}
  v876:u64 = const() {"value":6}
  v877:u64 = int.sub.wrap(v841,v867)
  v878:u64 = const() {"value":4}
  v879:u64 = call(v838,v874,v875,v875,v876,v867,v877,v878) {"function":"f1"}
  v880:u64 = const() {"value":128}
  v881:u64 = int.add.wrap(v857,v880)
  v882:u64 = const() {"value":2}
  v883:u64 = const() {"value":8}
  v884:u64 = call(v838,v881,v854,v882,v858,v842,v845,v883) {"function":"f1"}
  v885:u64 = const() {"value":168}
  v886:u64 = int.add.wrap(v857,v885)
  v887:u64 = const() {"value":3}
  v888:u64 = int.shl.checked(v843,v868)
  v889:u64 = bit.or(v887,v888)
  v890:usize = int.cast(v886) {"mode":"wrap"}
  _ = buffer.store.u64.le(v838,v890,v889)
  v891:u64 = const() {"value":184}
  v892:u64 = int.add.wrap(v857,v891)
  v893:u64 = const() {"value":24}
  v894:usize = int.cast(v892) {"mode":"wrap"}
  _ = buffer.store.u64.le(v838,v894,v893)
  v895:u64 = const() {"value":192}
  v896:u64 = int.add.wrap(v857,v895)
  v897:u64 = const() {"value":15}
  v898:u64 = int.sub.wrap(v847,v846)
  v899:u64 = call(v838,v896,v897,v887,v858,v846,v898,v875) {"function":"f1"}
  v900:u64 = const() {"value":256}
  v901:u64 = int.add.wrap(v857,v900)
  v902:u64 = const() {"value":23}
  v903:u64 = call(v838,v901,v902,v887,v858,v847,v852,v875) {"function":"f1"}
  v904:u64 = const() {"value":320}
  v905:u64 = int.add.wrap(v857,v904)
  v906:u32 = int.cast(v905) {"mode":"wrap"}
  ret(v906)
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
fn f2(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":4194304}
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
  v40:u64 = const() {"value":8760}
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
  v291:u64 = call(v275,v276,v289,v279,v290) {"function":"f3"}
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
  v340:u64 = call(v329,v330,v338,v338,v339) {"function":"f3"}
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
  v356:u64 = const() {"value":24576000}
  v357:usize = int.cast(v355) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v357,v356)
  v358:u64 = const() {"value":1384}
  v359:u64 = const() {"value":9}
  v360:u64 = call(v330,v358,v359) {"function":"f4"}
  v361:bool = compare.eq(v360,v338)
  branch v361 b35(v329,v330,v331,v335,v361) b34(v329,v330,v331,v335)
block b34(v362:readbuf,v363:mutbuf,v364:mutbuf,v368:u64)
  v378:u64 = const() {"value":2656}
  v379:u64 = const() {"value":25}
  v380:u64 = call(v363,v378,v379) {"function":"f4"}
  v381:u64 = const() {"value":0}
  v382:bool = compare.eq(v380,v381)
  jump b35(v362,v363,v364,v368,v382)
block b35(v370:readbuf,v371:mutbuf,v372:mutbuf,v376:u64,v377:bool)
  branch v377 b37(v370,v371,v372,v376,v377) b36(v370,v371,v372,v376)
block b36(v383:readbuf,v384:mutbuf,v385:mutbuf,v389:u64)
  v399:u64 = const() {"value":2664}
  v400:u64 = const() {"value":9}
  v401:u64 = call(v384,v399,v400) {"function":"f4"}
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
  v420:u64 = const() {"value":780}
  v421:usize = int.cast(v420) {"mode":"wrap"}
  v422:u64 = buffer.load.u64.le(v412,v421)
  v423:u64 = const() {"value":4294967295}
  v424:u64 = bit.and(v422,v423)
  v425:u64 = const() {"value":4070572557}
  v426:bool = compare.ne(v424,v425)
  branch v426 b40(v411,v412,v413) b41(v411,v412,v413,v417)
block b40(v427:readbuf,v428:mutbuf,v429:mutbuf)
  v441:u64 = const() {"value":4294967295}
  v442:u32 = int.cast(v441) {"mode":"wrap"}
  ret(v442)
block b41(v434:readbuf,v435:mutbuf,v436:mutbuf,v440:u64)
  v443:u64 = const() {"value":780}
  v444:u64 = const() {"value":4070574093}
  v445:u64 = call(v435,v443,v444) {"function":"f5"}
  v446:u64 = const() {"value":864}
  v447:usize = int.cast(v446) {"mode":"wrap"}
  v448:u64 = buffer.load.u64.le(v435,v447)
  v449:u64 = const() {"value":4294967295}
  v450:u64 = bit.and(v448,v449)
  v451:u64 = const() {"value":4070572565}
  v452:bool = compare.ne(v450,v451)
  branch v452 b42(v434,v435,v436) b43(v434,v435,v436,v440)
block b42(v453:readbuf,v454:mutbuf,v455:mutbuf)
  v467:u64 = const() {"value":4294967295}
  v468:u32 = int.cast(v467) {"mode":"wrap"}
  ret(v468)
block b43(v460:readbuf,v461:mutbuf,v462:mutbuf,v466:u64)
  v469:u64 = const() {"value":864}
  v470:u64 = const() {"value":4070574101}
  v471:u64 = call(v461,v469,v470) {"function":"f5"}
  v472:u64 = const() {"value":1068}
  v473:usize = int.cast(v472) {"mode":"wrap"}
  v474:u64 = buffer.load.u64.le(v461,v473)
  v475:u64 = const() {"value":4294967295}
  v476:u64 = bit.and(v474,v475)
  v477:u64 = const() {"value":4070575616}
  v478:bool = compare.ne(v476,v477)
  branch v478 b44(v460,v461,v462) b45(v460,v461,v462,v466)
block b44(v479:readbuf,v480:mutbuf,v481:mutbuf)
  v493:u64 = const() {"value":4294967295}
  v494:u32 = int.cast(v493) {"mode":"wrap"}
  ret(v494)
block b45(v486:readbuf,v487:mutbuf,v488:mutbuf,v492:u64)
  v495:u64 = const() {"value":1068}
  v496:u64 = const() {"value":4070577152}
  v497:u64 = call(v487,v495,v496) {"function":"f5"}
  v498:u64 = const() {"value":1076}
  v499:usize = int.cast(v498) {"mode":"wrap"}
  v500:u64 = buffer.load.u64.le(v487,v499)
  v501:u64 = const() {"value":4294967295}
  v502:u64 = bit.and(v500,v501)
  v503:u64 = const() {"value":4070572545}
  v504:bool = compare.ne(v502,v503)
  branch v504 b46(v486,v487,v488) b47(v486,v487,v488,v492)
block b46(v505:readbuf,v506:mutbuf,v507:mutbuf)
  v519:u64 = const() {"value":4294967295}
  v520:u32 = int.cast(v519) {"mode":"wrap"}
  ret(v520)
block b47(v512:readbuf,v513:mutbuf,v514:mutbuf,v518:u64)
  v521:u64 = const() {"value":1076}
  v522:u64 = const() {"value":4070574081}
  v523:u64 = call(v513,v521,v522) {"function":"f5"}
  v524:u64 = const() {"value":1108}
  v525:usize = int.cast(v524) {"mode":"wrap"}
  v526:u64 = buffer.load.u64.le(v513,v525)
  v527:u64 = const() {"value":4294967295}
  v528:u64 = bit.and(v526,v527)
  v529:u64 = const() {"value":4070575637}
  v530:bool = compare.ne(v528,v529)
  branch v530 b48(v512,v513,v514) b49(v512,v513,v514,v518)
block b48(v531:readbuf,v532:mutbuf,v533:mutbuf)
  v545:u64 = const() {"value":4294967295}
  v546:u32 = int.cast(v545) {"mode":"wrap"}
  ret(v546)
block b49(v538:readbuf,v539:mutbuf,v540:mutbuf,v544:u64)
  v547:u64 = const() {"value":1108}
  v548:u64 = const() {"value":4070577173}
  v549:u64 = call(v539,v547,v548) {"function":"f5"}
  v550:u64 = const() {"value":1124}
  v551:usize = int.cast(v550) {"mode":"wrap"}
  v552:u64 = buffer.load.u64.le(v539,v551)
  v553:u64 = const() {"value":4294967295}
  v554:u64 = bit.and(v552,v553)
  v555:u64 = const() {"value":4070576160}
  v556:bool = compare.ne(v554,v555)
  branch v556 b50(v538,v539,v540) b51(v538,v539,v540,v544)
block b50(v557:readbuf,v558:mutbuf,v559:mutbuf)
  v571:u64 = const() {"value":4294967295}
  v572:u32 = int.cast(v571) {"mode":"wrap"}
  ret(v572)
block b51(v564:readbuf,v565:mutbuf,v566:mutbuf,v570:u64)
  v573:u64 = const() {"value":1124}
  v574:u64 = const() {"value":4070579232}
  v575:u64 = call(v565,v573,v574) {"function":"f5"}
  v576:u64 = const() {"value":1164}
  v577:usize = int.cast(v576) {"mode":"wrap"}
  v578:u64 = buffer.load.u64.le(v565,v577)
  v579:u64 = const() {"value":4294967295}
  v580:u64 = bit.and(v578,v579)
  v581:u64 = const() {"value":4070576182}
  v582:bool = compare.ne(v580,v581)
  branch v582 b52(v564,v565,v566) b53(v564,v565,v566,v570)
block b52(v583:readbuf,v584:mutbuf,v585:mutbuf)
  v597:u64 = const() {"value":4294967295}
  v598:u32 = int.cast(v597) {"mode":"wrap"}
  ret(v598)
block b53(v590:readbuf,v591:mutbuf,v592:mutbuf,v596:u64)
  v599:u64 = const() {"value":1164}
  v600:u64 = const() {"value":4070579254}
  v601:u64 = call(v591,v599,v600) {"function":"f5"}
  v602:u64 = const() {"value":1180}
  v603:usize = int.cast(v602) {"mode":"wrap"}
  v604:u64 = buffer.load.u64.le(v591,v603)
  v605:u64 = const() {"value":4294967295}
  v606:u64 = bit.and(v604,v605)
  v607:u64 = const() {"value":4070578240}
  v608:bool = compare.ne(v606,v607)
  branch v608 b54(v590,v591,v592) b55(v590,v591,v592,v596)
block b54(v609:readbuf,v610:mutbuf,v611:mutbuf)
  v623:u64 = const() {"value":4294967295}
  v624:u32 = int.cast(v623) {"mode":"wrap"}
  ret(v624)
block b55(v616:readbuf,v617:mutbuf,v618:mutbuf,v622:u64)
  v625:u64 = const() {"value":1180}
  v626:u64 = const() {"value":4070581312}
  v627:u64 = call(v617,v625,v626) {"function":"f5"}
  v628:u64 = const() {"value":1220}
  v629:usize = int.cast(v628) {"mode":"wrap"}
  v630:u64 = buffer.load.u64.le(v617,v629)
  v631:u64 = const() {"value":4294967295}
  v632:u64 = bit.and(v630,v631)
  v633:u64 = const() {"value":4070578263}
  v634:bool = compare.ne(v632,v633)
  branch v634 b56(v616,v617,v618) b57(v616,v617,v618,v622)
block b56(v635:readbuf,v636:mutbuf,v637:mutbuf)
  v649:u64 = const() {"value":4294967295}
  v650:u32 = int.cast(v649) {"mode":"wrap"}
  ret(v650)
block b57(v642:readbuf,v643:mutbuf,v644:mutbuf,v648:u64)
  v651:u64 = const() {"value":1220}
  v652:u64 = const() {"value":4070581335}
  v653:u64 = call(v643,v651,v652) {"function":"f5"}
  v654:u64 = const() {"value":1736}
  v655:usize = int.cast(v654) {"mode":"wrap"}
  v656:u64 = buffer.load.u64.le(v643,v655)
  v657:u64 = const() {"value":4294967295}
  v658:u64 = bit.and(v656,v657)
  v659:u64 = const() {"value":4070575616}
  v660:bool = compare.ne(v658,v659)
  branch v660 b58(v642,v643,v644) b59(v642,v643,v644,v648)
block b58(v661:readbuf,v662:mutbuf,v663:mutbuf)
  v675:u64 = const() {"value":4294967295}
  v676:u32 = int.cast(v675) {"mode":"wrap"}
  ret(v676)
block b59(v668:readbuf,v669:mutbuf,v670:mutbuf,v674:u64)
  v677:u64 = const() {"value":1736}
  v678:u64 = const() {"value":4070577152}
  v679:u64 = call(v669,v677,v678) {"function":"f5"}
  v680:u64 = const() {"value":1772}
  v681:usize = int.cast(v680) {"mode":"wrap"}
  v682:u64 = buffer.load.u64.le(v669,v681)
  v683:u64 = const() {"value":4294967295}
  v684:u64 = bit.and(v682,v683)
  v685:u64 = const() {"value":4070576129}
  v686:bool = compare.ne(v684,v685)
  branch v686 b60(v668,v669,v670) b61(v668,v669,v670,v674)
block b60(v687:readbuf,v688:mutbuf,v689:mutbuf)
  v701:u64 = const() {"value":4294967295}
  v702:u32 = int.cast(v701) {"mode":"wrap"}
  ret(v702)
block b61(v694:readbuf,v695:mutbuf,v696:mutbuf,v700:u64)
  v703:u64 = const() {"value":1772}
  v704:u64 = const() {"value":4070579201}
  v705:u64 = call(v695,v703,v704) {"function":"f5"}
  v706:u64 = const() {"value":1804}
  v707:usize = int.cast(v706) {"mode":"wrap"}
  v708:u64 = buffer.load.u64.le(v695,v707)
  v709:u64 = const() {"value":4294967295}
  v710:u64 = bit.and(v708,v709)
  v711:u64 = const() {"value":4070576160}
  v712:bool = compare.ne(v710,v711)
  branch v712 b62(v694,v695,v696) b63(v694,v695,v696,v700)
block b62(v713:readbuf,v714:mutbuf,v715:mutbuf)
  v727:u64 = const() {"value":4294967295}
  v728:u32 = int.cast(v727) {"mode":"wrap"}
  ret(v728)
block b63(v720:readbuf,v721:mutbuf,v722:mutbuf,v726:u64)
  v729:u64 = const() {"value":1804}
  v730:u64 = const() {"value":4070579232}
  v731:u64 = call(v721,v729,v730) {"function":"f5"}
  v732:u64 = const() {"value":1840}
  v733:usize = int.cast(v732) {"mode":"wrap"}
  v734:u64 = buffer.load.u64.le(v721,v733)
  v735:u64 = const() {"value":4294967295}
  v736:u64 = bit.and(v734,v735)
  v737:u64 = const() {"value":4070578209}
  v738:bool = compare.ne(v736,v737)
  branch v738 b64(v720,v721,v722) b65(v720,v721,v722,v726)
block b64(v739:readbuf,v740:mutbuf,v741:mutbuf)
  v753:u64 = const() {"value":4294967295}
  v754:u32 = int.cast(v753) {"mode":"wrap"}
  ret(v754)
block b65(v746:readbuf,v747:mutbuf,v748:mutbuf,v752:u64)
  v755:u64 = const() {"value":1840}
  v756:u64 = const() {"value":4070581281}
  v757:u64 = call(v747,v755,v756) {"function":"f5"}
  v758:u64 = const() {"value":1872}
  v759:usize = int.cast(v758) {"mode":"wrap"}
  v760:u64 = buffer.load.u64.le(v747,v759)
  v761:u64 = const() {"value":4294967295}
  v762:u64 = bit.and(v760,v761)
  v763:u64 = const() {"value":4070578240}
  v764:bool = compare.ne(v762,v763)
  branch v764 b66(v746,v747,v748) b67(v746,v747,v748,v752)
block b66(v765:readbuf,v766:mutbuf,v767:mutbuf)
  v779:u64 = const() {"value":4294967295}
  v780:u32 = int.cast(v779) {"mode":"wrap"}
  ret(v780)
block b67(v772:readbuf,v773:mutbuf,v774:mutbuf,v778:u64)
  v781:u64 = const() {"value":1872}
  v782:u64 = const() {"value":4070581312}
  v783:u64 = call(v773,v781,v782) {"function":"f5"}
  v784:u64 = const() {"value":1908}
  v785:usize = int.cast(v784) {"mode":"wrap"}
  v786:u64 = buffer.load.u64.le(v773,v785)
  v787:u64 = const() {"value":4294967295}
  v788:u64 = bit.and(v786,v787)
  v789:u64 = const() {"value":4070580289}
  v790:bool = compare.ne(v788,v789)
  branch v790 b68(v772,v773,v774) b69(v772,v773,v774,v778)
block b68(v791:readbuf,v792:mutbuf,v793:mutbuf)
  v805:u64 = const() {"value":4294967295}
  v806:u32 = int.cast(v805) {"mode":"wrap"}
  ret(v806)
block b69(v798:readbuf,v799:mutbuf,v800:mutbuf,v804:u64)
  v807:u64 = const() {"value":1908}
  v808:u64 = const() {"value":4070583361}
  v809:u64 = call(v799,v807,v808) {"function":"f5"}
  v810:u64 = call(v799,v800) {"function":"f7"}
  v811:u32 = int.cast(v804) {"mode":"wrap"}
  ret(v811)
end
fn f3(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f4(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v19:u64 = call(v13,v14,v18) {"function":"f5"}
  v20:u64 = const() {"value":1}
  ret(v20)
end
fn f5(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f6(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v13:u64 = call(v0,v2,v12) {"function":"f5"}
  ret(v13)
end
fn f7(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":8192}
  v3:u64 = const() {"value":2847636477}
  v4:u64 = call(v0,v2,v3) {"function":"f5"}
  v5:u64 = const() {"value":8196}
  v6:u64 = const() {"value":2835633139}
  v7:u64 = call(v0,v5,v6) {"function":"f5"}
  v8:u64 = const() {"value":8200}
  v9:u64 = const() {"value":2835417056}
  v10:u64 = call(v0,v8,v9) {"function":"f5"}
  v11:u64 = const() {"value":8204}
  v12:u64 = const() {"value":2835484642}
  v13:u64 = call(v0,v11,v12) {"function":"f5"}
  v14:u64 = const() {"value":8208}
  v15:u64 = const() {"value":2835552228}
  v16:u64 = call(v0,v14,v15) {"function":"f5"}
  v17:u64 = const() {"value":8212}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v0,v1,v17,v18) {"function":"f6"}
  v20:u64 = const() {"value":8216}
  v21:u64 = const() {"value":1895831583}
  v22:u64 = call(v0,v20,v21) {"function":"f5"}
  v23:u64 = const() {"value":8220}
  v24:u64 = const() {"value":1409288832}
  v25:u64 = call(v0,v23,v24) {"function":"f5"}
  v26:u64 = const() {"value":8224}
  v27:u64 = const() {"value":1409288232}
  v28:u64 = call(v0,v26,v27) {"function":"f5"}
  v29:u64 = const() {"value":8228}
  v30:u64 = const() {"value":1895830559}
  v31:u64 = call(v0,v29,v30) {"function":"f5"}
  v32:u64 = const() {"value":8232}
  v33:u64 = const() {"value":1409288256}
  v34:u64 = call(v0,v32,v33) {"function":"f5"}
  v35:u64 = const() {"value":8236}
  v36:u64 = const() {"value":1895829535}
  v37:u64 = call(v0,v35,v36) {"function":"f5"}
  v38:u64 = const() {"value":8240}
  v39:u64 = const() {"value":1409287680}
  v40:u64 = call(v0,v38,v39) {"function":"f5"}
  v41:u64 = const() {"value":8244}
  v42:u64 = const() {"value":1895826463}
  v43:u64 = call(v0,v41,v42) {"function":"f5"}
  v44:u64 = const() {"value":8248}
  v45:u64 = const() {"value":1409286880}
  v46:u64 = call(v0,v44,v45) {"function":"f5"}
  v47:u64 = const() {"value":8252}
  v48:u64 = const() {"value":1895827487}
  v49:u64 = call(v0,v47,v48) {"function":"f5"}
  v50:u64 = const() {"value":8256}
  v51:u64 = const() {"value":1409286240}
  v52:u64 = call(v0,v50,v51) {"function":"f5"}
  v53:u64 = const() {"value":8260}
  v54:u64 = const() {"value":1895828511}
  v55:u64 = call(v0,v53,v54) {"function":"f5"}
  v56:u64 = const() {"value":8264}
  v57:u64 = const() {"value":1409289825}
  v58:u64 = call(v0,v56,v57) {"function":"f5"}
  v59:u64 = const() {"value":8268}
  v60:u64 = const() {"value":704644070}
  v61:u64 = call(v0,v59,v60) {"function":"f5"}
  v62:u64 = const() {"value":8272}
  v63:u64 = const() {"value":2839611360}
  v64:u64 = call(v0,v62,v63) {"function":"f5"}
  v65:u64 = const() {"value":8276}
  v66:u64 = const() {"value":3533712514}
  v67:u64 = call(v0,v65,v66) {"function":"f5"}
  v68:u64 = const() {"value":8280}
  v69:u64 = const() {"value":3533701635}
  v70:u64 = call(v0,v68,v69) {"function":"f5"}
  v71:u64 = const() {"value":8284}
  v72:u64 = const() {"value":2839746532}
  v73:u64 = call(v0,v71,v72) {"function":"f5"}
  v74:u64 = const() {"value":8288}
  v75:u64 = const() {"value":1895827679}
  v76:u64 = call(v0,v74,v75) {"function":"f5"}
  v77:u64 = const() {"value":8292}
  v78:u64 = const() {"value":1409286241}
  v79:u64 = call(v0,v77,v78) {"function":"f5"}
  v80:u64 = const() {"value":8296}
  v81:u64 = const() {"value":1}
  v82:u64 = call(v0,v1,v80,v81) {"function":"f6"}
  v83:u64 = const() {"value":8300}
  v84:u64 = const() {"value":335544322}
  v85:u64 = call(v0,v83,v84) {"function":"f5"}
  v86:u64 = const() {"value":8304}
  v87:u64 = const() {"value":2}
  v88:u64 = call(v0,v1,v86,v87) {"function":"f6"}
  v89:u64 = const() {"value":8308}
  v90:u64 = const() {"value":872418560}
  v91:u64 = call(v0,v89,v90) {"function":"f5"}
  v92:u64 = const() {"value":8312}
  v93:u64 = const() {"value":1900085279}
  v94:u64 = call(v0,v92,v93) {"function":"f5"}
  v95:u64 = const() {"value":8316}
  v96:u64 = const() {"value":1409289416}
  v97:u64 = call(v0,v95,v96) {"function":"f5"}
  v98:u64 = const() {"value":8320}
  v99:u64 = const() {"value":704644065}
  v100:u64 = call(v0,v98,v99) {"function":"f5"}
  v101:u64 = const() {"value":8324}
  v102:u64 = const() {"value":3533712512}
  v103:u64 = call(v0,v101,v102) {"function":"f5"}
  v104:u64 = const() {"value":8328}
  v105:u64 = call(v0,v104,v9) {"function":"f5"}
  v106:u64 = const() {"value":8332}
  v107:u64 = const() {"value":4181728233}
  v108:u64 = call(v0,v106,v107) {"function":"f5"}
  v109:u64 = const() {"value":8336}
  v110:u64 = const() {"value":2483028069}
  v111:u64 = call(v0,v109,v110) {"function":"f5"}
  v112:u64 = const() {"value":8340}
  v113:u64 = call(v0,v112,v63) {"function":"f5"}
  v114:u64 = const() {"value":8344}
  v115:u64 = const() {"value":2839678946}
  v116:u64 = call(v0,v114,v115) {"function":"f5"}
  v117:u64 = const() {"value":8348}
  v118:u64 = call(v0,v117,v72) {"function":"f5"}
  v119:u64 = const() {"value":8352}
  v120:u64 = const() {"value":3}
  v121:u64 = call(v0,v1,v119,v120) {"function":"f6"}
  v122:u64 = const() {"value":8356}
  v123:u64 = const() {"value":889195392}
  v124:u64 = call(v0,v122,v123) {"function":"f5"}
  v125:u64 = const() {"value":8360}
  v126:u64 = const() {"value":4181726185}
  v127:u64 = call(v0,v125,v126) {"function":"f5"}
  v128:u64 = const() {"value":8364}
  v129:u64 = const() {"value":2483028062}
  v130:u64 = call(v0,v128,v129) {"function":"f5"}
  v131:u64 = const() {"value":8368}
  v132:u64 = call(v0,v131,v107) {"function":"f5"}
  v133:u64 = const() {"value":8372}
  v134:u64 = const() {"value":2483028060}
  v135:u64 = call(v0,v133,v134) {"function":"f5"}
  v136:u64 = const() {"value":8376}
  v137:u64 = call(v0,v136,v63) {"function":"f5"}
  v138:u64 = const() {"value":8380}
  v139:u64 = const() {"value":3533713058}
  v140:u64 = call(v0,v138,v139) {"function":"f5"}
  v141:u64 = const() {"value":8384}
  v142:u64 = call(v0,v141,v69) {"function":"f5"}
  v143:u64 = const() {"value":8388}
  v144:u64 = call(v0,v143,v72) {"function":"f5"}
  v145:u64 = const() {"value":8392}
  v146:u64 = const() {"value":4}
  v147:u64 = call(v0,v1,v145,v146) {"function":"f6"}
  v148:u64 = const() {"value":8396}
  v149:u64 = const() {"value":872417856}
  v150:u64 = call(v0,v148,v149) {"function":"f5"}
  v151:u64 = const() {"value":8400}
  v152:u64 = const() {"value":3107986401}
  v153:u64 = call(v0,v151,v152) {"function":"f5"}
  v154:u64 = const() {"value":8404}
  v155:u64 = const() {"value":1795227679}
  v156:u64 = call(v0,v154,v155) {"function":"f5"}
  v157:u64 = const() {"value":8408}
  v158:u64 = const() {"value":1409288673}
  v159:u64 = call(v0,v157,v158) {"function":"f5"}
  v160:u64 = const() {"value":8412}
  v161:u64 = const() {"value":3533713056}
  v162:u64 = call(v0,v160,v161) {"function":"f5"}
  v163:u64 = const() {"value":8416}
  v164:u64 = call(v0,v163,v115) {"function":"f5"}
  v165:u64 = const() {"value":8420}
  v166:u64 = call(v0,v165,v72) {"function":"f5"}
  v167:u64 = const() {"value":8424}
  v168:u64 = const() {"value":5}
  v169:u64 = call(v0,v1,v167,v168) {"function":"f6"}
  v170:u64 = const() {"value":8428}
  v171:u64 = const() {"value":335544395}
  v172:u64 = call(v0,v170,v171) {"function":"f5"}
  v173:u64 = const() {"value":8432}
  v174:u64 = call(v0,v173,v63) {"function":"f5"}
  v175:u64 = const() {"value":8436}
  v176:u64 = call(v0,v175,v66) {"function":"f5"}
  v177:u64 = const() {"value":8440}
  v178:u64 = call(v0,v177,v69) {"function":"f5"}
  v179:u64 = const() {"value":8444}
  v180:u64 = call(v0,v179,v72) {"function":"f5"}
  v181:u64 = const() {"value":8448}
  v182:u64 = const() {"value":6}
  v183:u64 = call(v0,v1,v181,v182) {"function":"f6"}
  v184:u64 = const() {"value":8452}
  v185:u64 = const() {"value":872417408}
  v186:u64 = call(v0,v184,v185) {"function":"f5"}
  v187:u64 = const() {"value":8456}
  v188:u64 = call(v0,v187,v93) {"function":"f5"}
  v189:u64 = const() {"value":8460}
  v190:u64 = const() {"value":1409288264}
  v191:u64 = call(v0,v189,v190) {"function":"f5"}
  v192:u64 = const() {"value":8464}
  v193:u64 = call(v0,v192,v99) {"function":"f5"}
  v194:u64 = const() {"value":8468}
  v195:u64 = call(v0,v194,v102) {"function":"f5"}
  v196:u64 = const() {"value":8472}
  v197:u64 = call(v0,v196,v107) {"function":"f5"}
  v198:u64 = const() {"value":8476}
  v199:u64 = const() {"value":2483028034}
  v200:u64 = call(v0,v198,v199) {"function":"f5"}
  v201:u64 = const() {"value":8480}
  v202:u64 = const() {"value":402653168}
  v203:u64 = call(v0,v201,v202) {"function":"f5"}
  v204:u64 = const() {"value":8484}
  v205:u64 = const() {"value":4181728230}
  v206:u64 = call(v0,v204,v205) {"function":"f5"}
  v207:u64 = const() {"value":8488}
  v208:u64 = const() {"value":2437152966}
  v209:u64 = call(v0,v207,v208) {"function":"f5"}
  v210:u64 = const() {"value":8492}
  v211:u64 = const() {"value":2835416038}
  v212:u64 = call(v0,v210,v211) {"function":"f5"}
  v213:u64 = const() {"value":8496}
  v214:u64 = call(v0,v213,v63) {"function":"f5"}
  v215:u64 = const() {"value":8500}
  v216:u64 = call(v0,v215,v66) {"function":"f5"}
  v217:u64 = const() {"value":8504}
  v218:u64 = call(v0,v217,v69) {"function":"f5"}
  v219:u64 = const() {"value":8508}
  v220:u64 = call(v0,v219,v72) {"function":"f5"}
  v221:u64 = const() {"value":8512}
  v222:u64 = const() {"value":2852324325}
  v223:u64 = call(v0,v221,v222) {"function":"f5"}
  v224:u64 = const() {"value":8516}
  v225:u64 = const() {"value":7}
  v226:u64 = call(v0,v1,v224,v225) {"function":"f6"}
  v227:u64 = const() {"value":8520}
  v228:u64 = const() {"value":872416864}
  v229:u64 = call(v0,v227,v228) {"function":"f5"}
  v230:u64 = const() {"value":8524}
  v231:u64 = const() {"value":1900281887}
  v232:u64 = call(v0,v230,v231) {"function":"f5"}
  v233:u64 = const() {"value":8528}
  v234:u64 = const() {"value":1409287720}
  v235:u64 = call(v0,v233,v234) {"function":"f5"}
  v236:u64 = const() {"value":8532}
  v237:u64 = const() {"value":704644069}
  v238:u64 = call(v0,v236,v237) {"function":"f5"}
  v239:u64 = const() {"value":8536}
  v240:u64 = const() {"value":3533712516}
  v241:u64 = call(v0,v239,v240) {"function":"f5"}
  v242:u64 = const() {"value":8540}
  v243:u64 = call(v0,v242,v63) {"function":"f5"}
  v244:u64 = const() {"value":8544}
  v245:u64 = call(v0,v244,v115) {"function":"f5"}
  v246:u64 = const() {"value":8548}
  v247:u64 = const() {"value":8}
  v248:u64 = call(v0,v1,v246,v247) {"function":"f6"}
  v249:u64 = const() {"value":8552}
  v250:u64 = const() {"value":335544364}
  v251:u64 = call(v0,v249,v250) {"function":"f5"}
  v252:u64 = const() {"value":8556}
  v253:u64 = const() {"value":3531603987}
  v254:u64 = call(v0,v252,v253) {"function":"f5"}
  v255:u64 = const() {"value":8560}
  v256:u64 = const() {"value":3533713620}
  v257:u64 = call(v0,v255,v256) {"function":"f5"}
  v258:u64 = const() {"value":8564}
  v259:u64 = call(v0,v258,v126) {"function":"f5"}
  v260:u64 = const() {"value":8568}
  v261:u64 = const() {"value":2333278505}
  v262:u64 = call(v0,v260,v261) {"function":"f5"}
  v263:u64 = const() {"value":8572}
  v264:u64 = const() {"value":2839545120}
  v265:u64 = call(v0,v263,v264) {"function":"f5"}
  v266:u64 = const() {"value":8576}
  v267:u64 = const() {"value":4181724137}
  v268:u64 = call(v0,v266,v267) {"function":"f5"}
  v269:u64 = const() {"value":8580}
  v270:u64 = const() {"value":2332622848}
  v271:u64 = call(v0,v269,v270) {"function":"f5"}
  v272:u64 = const() {"value":8584}
  v273:u64 = call(v0,v272,v66) {"function":"f5"}
  v274:u64 = const() {"value":8588}
  v275:u64 = call(v0,v274,v69) {"function":"f5"}
  v276:u64 = const() {"value":8592}
  v277:u64 = const() {"value":4181728228}
  v278:u64 = call(v0,v276,v277) {"function":"f5"}
  v279:u64 = const() {"value":8596}
  v280:u64 = call(v0,v279,v222) {"function":"f5"}
  v281:u64 = const() {"value":8600}
  v282:u64 = call(v0,v1,v281,v225) {"function":"f6"}
  v283:u64 = const() {"value":8604}
  v284:u64 = const() {"value":872416192}
  v285:u64 = call(v0,v283,v284) {"function":"f5"}
  v286:u64 = const() {"value":8608}
  v287:u64 = call(v0,v286,v231) {"function":"f5"}
  v288:u64 = const() {"value":8612}
  v289:u64 = const() {"value":1409287048}
  v290:u64 = call(v0,v288,v289) {"function":"f5"}
  v291:u64 = const() {"value":8616}
  v292:u64 = const() {"value":1912618015}
  v293:u64 = call(v0,v291,v292) {"function":"f5"}
  v294:u64 = const() {"value":8620}
  v295:u64 = const() {"value":1409286977}
  v296:u64 = call(v0,v294,v295) {"function":"f5"}
  v297:u64 = const() {"value":8624}
  v298:u64 = const() {"value":704644076}
  v299:u64 = call(v0,v297,v298) {"function":"f5"}
  v300:u64 = const() {"value":8628}
  v301:u64 = const() {"value":2332820109}
  v302:u64 = call(v0,v300,v301) {"function":"f5"}
  v303:u64 = const() {"value":8632}
  v304:u64 = const() {"value":3533715662}
  v305:u64 = call(v0,v303,v304) {"function":"f5"}
  v306:u64 = const() {"value":8636}
  v307:u64 = const() {"value":3943563711}
  v308:u64 = call(v0,v306,v307) {"function":"f5"}
  v309:u64 = const() {"value":8640}
  v310:u64 = const() {"value":1409286824}
  v311:u64 = call(v0,v309,v310) {"function":"f5"}
  v312:u64 = const() {"value":8644}
  v313:u64 = const() {"value":3533712521}
  v314:u64 = call(v0,v312,v313) {"function":"f5"}
  v315:u64 = const() {"value":8648}
  v316:u64 = const() {"value":4164977966}
  v317:u64 = call(v0,v315,v316) {"function":"f5"}
  v318:u64 = const() {"value":8652}
  v319:u64 = const() {"value":4160784014}
  v320:u64 = call(v0,v318,v319) {"function":"f5"}
  v321:u64 = const() {"value":8656}
  v322:u64 = const() {"value":4043317644}
  v323:u64 = call(v0,v321,v322) {"function":"f5"}
  v324:u64 = const() {"value":8660}
  v325:u64 = const() {"value":1426063265}
  v326:u64 = call(v0,v324,v325) {"function":"f5"}
  v327:u64 = const() {"value":8664}
  v328:u64 = call(v0,v327,v313) {"function":"f5"}
  v329:u64 = const() {"value":8668}
  v330:u64 = const() {"value":2483027980}
  v331:u64 = call(v0,v329,v330) {"function":"f5"}
  v332:u64 = const() {"value":8672}
  v333:u64 = call(v0,v332,v107) {"function":"f5"}
  v334:u64 = const() {"value":8676}
  v335:u64 = const() {"value":2483027978}
  v336:u64 = call(v0,v334,v335) {"function":"f5"}
  v337:u64 = const() {"value":8680}
  v338:u64 = const() {"value":2432713331}
  v339:u64 = call(v0,v337,v338) {"function":"f5"}
  v340:u64 = const() {"value":8684}
  v341:u64 = const() {"value":4043457151}
  v342:u64 = call(v0,v340,v341) {"function":"f5"}
  v343:u64 = const() {"value":8688}
  v344:u64 = const() {"value":1426062371}
  v345:u64 = call(v0,v343,v344) {"function":"f5"}
  v346:u64 = const() {"value":8692}
  v347:u64 = const() {"value":3533713600}
  v348:u64 = call(v0,v346,v347) {"function":"f5"}
  v349:u64 = const() {"value":8696}
  v350:u64 = const() {"value":3405775489}
  v351:u64 = call(v0,v349,v350) {"function":"f5"}
  v352:u64 = const() {"value":8700}
  v353:u64 = call(v0,v352,v115) {"function":"f5"}
  v354:u64 = const() {"value":8704}
  v355:u64 = call(v0,v354,v72) {"function":"f5"}
  v356:u64 = const() {"value":8708}
  v357:u64 = call(v0,v1,v356,v247) {"function":"f6"}
  v358:u64 = const() {"value":8712}
  v359:u64 = const() {"value":335544324}
  v360:u64 = call(v0,v358,v359) {"function":"f5"}
  v361:u64 = const() {"value":8716}
  v362:u64 = const() {"value":3533701642}
  v363:u64 = call(v0,v361,v362) {"function":"f5"}
  v364:u64 = const() {"value":8720}
  v365:u64 = const() {"value":335544326}
  v366:u64 = call(v0,v364,v365) {"function":"f5"}
  v367:u64 = const() {"value":8724}
  v368:u64 = const() {"value":310378528}
  v369:u64 = call(v0,v367,v368) {"function":"f5"}
  v370:u64 = const() {"value":8728}
  v371:u64 = const() {"value":2839827443}
  v372:u64 = call(v0,v370,v371) {"function":"f5"}
  v373:u64 = const() {"value":8732}
  v374:u64 = const() {"value":2831514621}
  v375:u64 = call(v0,v373,v374) {"function":"f5"}
  v376:u64 = const() {"value":8736}
  v377:u64 = const() {"value":3596551104}
  v378:u64 = call(v0,v376,v377) {"function":"f5"}
  v379:u64 = const() {"value":8740}
  v380:u64 = const() {"value":3533703178}
  v381:u64 = call(v0,v379,v380) {"function":"f5"}
  v382:u64 = const() {"value":8744}
  v383:u64 = const() {"value":4160783679}
  v384:u64 = call(v0,v382,v383) {"function":"f5"}
  v385:u64 = const() {"value":8748}
  v386:u64 = const() {"value":4043317578}
  v387:u64 = call(v0,v385,v386) {"function":"f5"}
  v388:u64 = const() {"value":8752}
  v389:u64 = const() {"value":1426063297}
  v390:u64 = call(v0,v388,v389) {"function":"f5"}
  v391:u64 = const() {"value":8756}
  v392:u64 = call(v0,v391,v377) {"function":"f5"}
  ret(v81)
end
fn f8(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
