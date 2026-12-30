hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":512}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v7)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":1048576}
  v18:bool = compare.gt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v20)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":1048576}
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
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v34,v40)
  v42:u64 = const() {"value":3544427672077683016}
  v43:bool = compare.ne(v41,v42)
  branch v43 b8(v34,v35,v36,v43) b7(v34,v35,v36)
block b7(v44:readbuf,v45:mutbuf,v46:mutbuf)
  v52:u64 = const() {"value":8}
  v53:usize = int.cast(v52) {"mode":"wrap"}
  v54:u64 = buffer.load.u64.le(v44,v53)
  v55:u64 = const() {"value":12390}
  v56:bool = compare.ne(v54,v55)
  jump b8(v44,v45,v46,v56)
block b8(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:bool)
  branch v51 b9(v48,v49,v50) b10(v48,v49,v50)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v63:u64 = const() {"value":4294967295}
  v64:u32 = int.cast(v63) {"mode":"wrap"}
  ret(v64)
block b10(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v65:u64 = const() {"value":16}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v60,v66)
  v68:u64 = const() {"value":4993421282903545682}
  v69:bool = compare.ne(v67,v68)
  branch v69 b12(v60,v61,v62,v69) b11(v60,v61,v62)
block b11(v70:readbuf,v71:mutbuf,v72:mutbuf)
  v78:u64 = const() {"value":24}
  v79:usize = int.cast(v78) {"mode":"wrap"}
  v80:u64 = buffer.load.u64.le(v70,v79)
  v81:u64 = const() {"value":8388608}
  v82:bool = compare.lt(v80,v81)
  jump b12(v70,v71,v72,v82)
block b12(v74:readbuf,v75:mutbuf,v76:mutbuf,v77:bool)
  branch v77 b13(v74,v75,v76) b14(v74,v75,v76)
block b13(v83:readbuf,v84:mutbuf,v85:mutbuf)
  v89:u64 = const() {"value":4294967295}
  v90:u32 = int.cast(v89) {"mode":"wrap"}
  ret(v90)
block b14(v86:readbuf,v87:mutbuf,v88:mutbuf)
  v91:u64 = const() {"value":32}
  v92:usize = int.cast(v91) {"mode":"wrap"}
  v93:u64 = buffer.load.u64.le(v86,v92)
  v94:u64 = const() {"value":5}
  v95:bool = compare.lt(v93,v94)
  branch v95 b16(v86,v87,v88,v93,v95) b15(v86,v87,v88,v93)
block b15(v96:readbuf,v97:mutbuf,v98:mutbuf,v99:u64)
  v106:u64 = const() {"value":63}
  v107:bool = compare.gt(v99,v106)
  jump b16(v96,v97,v98,v99,v107)
block b16(v101:readbuf,v102:mutbuf,v103:mutbuf,v104:u64,v105:bool)
  branch v105 b18(v101,v102,v103,v104,v105) b17(v101,v102,v103,v104)
block b17(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64)
  v118:u64 = const() {"value":40}
  v119:usize = int.cast(v118) {"mode":"wrap"}
  v120:u64 = buffer.load.u64.le(v108,v119)
  v121:u64 = const() {"value":4294967295}
  v122:u64 = bit.and(v120,v121)
  v123:u64 = const() {"value":1600219496}
  v124:bool = compare.ne(v122,v123)
  jump b18(v108,v109,v110,v111,v124)
block b18(v113:readbuf,v114:mutbuf,v115:mutbuf,v116:u64,v117:bool)
  branch v117 b19(v113,v114,v115) b20(v113,v114,v115,v116)
block b19(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v133:u64 = const() {"value":4294967295}
  v134:u32 = int.cast(v133) {"mode":"wrap"}
  ret(v134)
block b20(v129:readbuf,v130:mutbuf,v131:mutbuf,v132:u64)
  v135:u64 = const() {"value":4}
  jump b21(v129,v130,v131,v132,v135)
block b21(v136:readbuf,v137:mutbuf,v138:mutbuf,v139:u64,v140:u64)
  v141:bool = compare.lt(v140,v139)
  branch v141 b22(v136,v137,v138,v139,v140) b23(v136,v137,v138,v139)
block b22(v142:readbuf,v143:mutbuf,v144:mutbuf,v145:u64,v146:u64)
  v152:u64 = const() {"value":40}
  v153:u64 = int.add.wrap(v146,v152)
  v154:usize = int.cast(v153) {"mode":"wrap"}
  v155:u8 = buffer.load(v142,v154)
  v156:u64 = int.cast(v155) {"mode":"wrap"}
  v157:u64 = const() {"value":95}
  v158:bool = compare.ne(v156,v157)
  v159:u64 = const() {"value":97}
  v160:bool = compare.lt(v156,v159)
  v161:u64 = const() {"value":122}
  v162:bool = compare.gt(v156,v161)
  v163:bool = bool.or(v160,v162)
  v164:bool = bool.and(v158,v163)
  v165:u64 = const() {"value":48}
  v166:bool = compare.lt(v156,v165)
  v167:u64 = const() {"value":57}
  v168:bool = compare.gt(v156,v167)
  v169:bool = bool.or(v166,v168)
  v170:bool = bool.and(v164,v169)
  branch v170 b24(v142,v143,v144) b25(v142,v143,v144,v145,v146)
block b23(v147:readbuf,v148:mutbuf,v149:mutbuf,v150:u64)
  v187:u64 = const() {"value":40}
  v188:u64 = int.add.wrap(v150,v187)
  v189:usize = buffer.len(v147)
  v190:u64 = int.cast(v189) {"mode":"wrap"}
  v191:u64 = int.sub.wrap(v190,v188)
  v192:u64 = const() {"value":512}
  v193:bool = compare.lt(v191,v192)
  v194:u64 = const() {"value":1048480}
  v195:bool = compare.gt(v191,v194)
  v196:bool = bool.or(v193,v195)
  v197:u64 = const() {"value":7}
  v198:u64 = bit.and(v191,v197)
  v199:u64 = const() {"value":0}
  v200:bool = compare.ne(v198,v199)
  v201:bool = bool.or(v196,v200)
  branch v201 b26(v147,v148,v149) b27(v147,v148,v149,v150,v188,v191)
block b24(v171:readbuf,v172:mutbuf,v173:mutbuf)
  v183:u64 = const() {"value":4294967295}
  v184:u32 = int.cast(v183) {"mode":"wrap"}
  ret(v184)
block b25(v177:readbuf,v178:mutbuf,v179:mutbuf,v180:u64,v181:u64)
  v185:u64 = const() {"value":1}
  v186:u64 = int.add.wrap(v181,v185)
  jump b21(v177,v178,v179,v180,v186)
block b26(v202:readbuf,v203:mutbuf,v204:mutbuf)
  v216:u64 = const() {"value":4294967295}
  v217:u32 = int.cast(v216) {"mode":"wrap"}
  ret(v217)
block b27(v209:readbuf,v210:mutbuf,v211:mutbuf,v212:u64,v214:u64,v215:u64)
  v218:u64 = const() {"value":320}
  v219:u64 = int.sub.wrap(v215,v218)
  v220:usize = int.cast(v214) {"mode":"wrap"}
  v221:u64 = buffer.load.u64.le(v209,v220)
  v222:u64 = const() {"value":282584257676671}
  v223:bool = compare.ne(v221,v222)
  branch v223 b29(v209,v210,v211,v212,v214,v219,v223) b28(v209,v210,v211,v212,v214,v219)
block b28(v224:readbuf,v225:mutbuf,v226:mutbuf,v227:u64,v229:u64,v231:u64)
  v242:u64 = const() {"value":8}
  v243:u64 = int.add.wrap(v229,v242)
  v244:usize = int.cast(v243) {"mode":"wrap"}
  v245:u64 = buffer.load.u64.le(v224,v244)
  v246:u64 = const() {"value":0}
  v247:bool = compare.ne(v245,v246)
  jump b29(v224,v225,v226,v227,v229,v231,v247)
block b29(v233:readbuf,v234:mutbuf,v235:mutbuf,v236:u64,v238:u64,v240:u64,v241:bool)
  branch v241 b31(v233,v234,v235,v236,v238,v240,v241) b30(v233,v234,v235,v236,v238,v240)
block b30(v248:readbuf,v249:mutbuf,v250:mutbuf,v251:u64,v253:u64,v255:u64)
  v266:u64 = const() {"value":16}
  v267:u64 = int.add.wrap(v253,v266)
  v268:usize = int.cast(v267) {"mode":"wrap"}
  v269:u64 = buffer.load.u64.le(v248,v268)
  v270:u64 = const() {"value":4306960385}
  v271:bool = compare.ne(v269,v270)
  jump b31(v248,v249,v250,v251,v253,v255,v271)
block b31(v257:readbuf,v258:mutbuf,v259:mutbuf,v260:u64,v262:u64,v264:u64,v265:bool)
  branch v265 b32(v257,v258,v259) b33(v257,v258,v259,v260,v262,v264)
block b32(v272:readbuf,v273:mutbuf,v274:mutbuf)
  v288:u64 = const() {"value":4294967295}
  v289:u32 = int.cast(v288) {"mode":"wrap"}
  ret(v289)
block b33(v280:readbuf,v281:mutbuf,v282:mutbuf,v283:u64,v285:u64,v287:u64)
  v290:u64 = const() {"value":24}
  v291:u64 = int.add.wrap(v285,v290)
  v292:usize = int.cast(v291) {"mode":"wrap"}
  v293:u64 = buffer.load.u64.le(v280,v292)
  v294:u64 = const() {"value":0}
  v295:bool = compare.ne(v293,v294)
  branch v295 b35(v280,v281,v282,v283,v285,v287,v295) b34(v280,v281,v282,v283,v285,v287)
block b34(v296:readbuf,v297:mutbuf,v298:mutbuf,v299:u64,v301:u64,v303:u64)
  v314:u64 = const() {"value":32}
  v315:u64 = int.add.wrap(v301,v314)
  v316:usize = int.cast(v315) {"mode":"wrap"}
  v317:u64 = buffer.load.u64.le(v296,v316)
  v318:u64 = const() {"value":0}
  v319:bool = compare.ne(v317,v318)
  jump b35(v296,v297,v298,v299,v301,v303,v319)
block b35(v305:readbuf,v306:mutbuf,v307:mutbuf,v308:u64,v310:u64,v312:u64,v313:bool)
  branch v313 b37(v305,v306,v307,v308,v310,v312,v313) b36(v305,v306,v307,v308,v310,v312)
block b36(v320:readbuf,v321:mutbuf,v322:mutbuf,v323:u64,v325:u64,v327:u64)
  v338:u64 = const() {"value":40}
  v339:u64 = int.add.wrap(v325,v338)
  v340:usize = int.cast(v339) {"mode":"wrap"}
  v341:u64 = buffer.load.u64.le(v320,v340)
  v342:bool = compare.ne(v341,v327)
  jump b37(v320,v321,v322,v323,v325,v327,v342)
block b37(v329:readbuf,v330:mutbuf,v331:mutbuf,v332:u64,v334:u64,v336:u64,v337:bool)
  branch v337 b38(v329,v330,v331) b39(v329,v330,v331,v332,v334,v336)
block b38(v343:readbuf,v344:mutbuf,v345:mutbuf)
  v359:u64 = const() {"value":4294967295}
  v360:u32 = int.cast(v359) {"mode":"wrap"}
  ret(v360)
block b39(v351:readbuf,v352:mutbuf,v353:mutbuf,v354:u64,v356:u64,v358:u64)
  v361:u64 = const() {"value":48}
  v362:u64 = int.add.wrap(v356,v361)
  v363:usize = int.cast(v362) {"mode":"wrap"}
  v364:u64 = buffer.load.u64.le(v351,v363)
  v365:u64 = const() {"value":274877906944}
  v366:bool = compare.ne(v364,v365)
  branch v366 b41(v351,v352,v353,v354,v356,v358,v366) b40(v351,v352,v353,v354,v356,v358)
block b40(v367:readbuf,v368:mutbuf,v369:mutbuf,v370:u64,v372:u64,v374:u64)
  v385:u64 = const() {"value":56}
  v386:u64 = int.add.wrap(v372,v385)
  v387:usize = int.cast(v386) {"mode":"wrap"}
  v388:u64 = buffer.load.u64.le(v367,v387)
  v389:u64 = const() {"value":1125921385873408}
  v390:bool = compare.ne(v388,v389)
  jump b41(v367,v368,v369,v370,v372,v374,v390)
block b41(v376:readbuf,v377:mutbuf,v378:mutbuf,v379:u64,v381:u64,v383:u64,v384:bool)
  branch v384 b42(v376,v377,v378) b43(v376,v377,v378,v379,v381,v383)
block b42(v391:readbuf,v392:mutbuf,v393:mutbuf)
  v407:u64 = const() {"value":4294967295}
  v408:u32 = int.cast(v407) {"mode":"wrap"}
  ret(v408)
block b43(v399:readbuf,v400:mutbuf,v401:mutbuf,v402:u64,v404:u64,v406:u64)
  v409:u64 = int.add.wrap(v404,v406)
  v410:u64 = const() {"value":96}
  v411:u64 = int.add.wrap(v409,v410)
  v412:usize = int.cast(v411) {"mode":"wrap"}
  v413:u64 = buffer.load.u64.le(v399,v412)
  v414:u64 = const() {"value":56}
  v415:bool = compare.lt(v413,v414)
  v416:u64 = const() {"value":64}
  v417:u64 = int.sub.wrap(v406,v416)
  v418:bool = compare.gt(v413,v417)
  v419:bool = bool.or(v415,v418)
  v420:u64 = const() {"value":3}
  v421:u64 = bit.and(v413,v420)
  v422:u64 = const() {"value":0}
  v423:bool = compare.ne(v421,v422)
  v424:bool = bool.or(v419,v423)
  branch v424 b44(v399,v400,v401) b45(v399,v400,v401,v402,v404,v406,v409,v413)
block b44(v425:readbuf,v426:mutbuf,v427:mutbuf)
  v445:u64 = const() {"value":4294967295}
  v446:u32 = int.cast(v445) {"mode":"wrap"}
  ret(v446)
block b45(v435:readbuf,v436:mutbuf,v437:mutbuf,v438:u64,v440:u64,v442:u64,v443:u64,v444:u64)
  v447:u64 = const() {"value":71}
  v448:u64 = int.add.wrap(v444,v447)
  v449:u64 = const() {"value":18446744073709551608}
  v450:u64 = bit.and(v448,v449)
  v451:u64 = const() {"value":168}
  v452:u64 = int.add.wrap(v443,v451)
  v453:usize = int.cast(v452) {"mode":"wrap"}
  v454:u64 = buffer.load.u64.le(v435,v453)
  v455:u64 = const() {"value":32}
  v456:u64 = int.shr.checked(v454,v455)
  v457:u64 = const() {"value":2}
  v458:bool = compare.lt(v456,v457)
  v459:u64 = const() {"value":193}
  v460:bool = compare.gt(v456,v459)
  v461:bool = bool.or(v458,v460)
  branch v461 b46(v435,v436,v437) b47(v435,v436,v437,v438,v440,v442,v443,v444,v450,v456)
block b46(v462:readbuf,v463:mutbuf,v464:mutbuf)
  v486:u64 = const() {"value":4294967295}
  v487:u32 = int.cast(v486) {"mode":"wrap"}
  ret(v487)
block b47(v474:readbuf,v475:mutbuf,v476:mutbuf,v477:u64,v479:u64,v481:u64,v482:u64,v483:u64,v484:u64,v485:u64)
  v488:u64 = const() {"value":24}
  v489:u64 = int.mul.wrap(v485,v488)
  v490:u64 = int.add.wrap(v484,v489)
  v491:u64 = const() {"value":37}
  v492:u64 = int.add.wrap(v490,v491)
  v493:bool = compare.gt(v492,v481)
  branch v493 b48(v474,v475,v476) b49(v474,v475,v476,v477,v479,v481,v482,v483,v484,v485,v490)
block b48(v494:readbuf,v495:mutbuf,v496:mutbuf)
  v520:u64 = const() {"value":4294967295}
  v521:u32 = int.cast(v520) {"mode":"wrap"}
  ret(v521)
block b49(v507:readbuf,v508:mutbuf,v509:mutbuf,v510:u64,v512:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64,v519:u64)
  v522:u64 = const() {"value":224}
  v523:u64 = int.add.wrap(v515,v522)
  v524:usize = int.cast(v523) {"mode":"wrap"}
  v525:u64 = buffer.load.u64.le(v507,v524)
  v526:u64 = const() {"value":4}
  v527:bool = compare.lt(v525,v526)
  v528:u64 = int.sub.wrap(v514,v519)
  v529:u64 = const() {"value":33}
  v530:u64 = int.sub.wrap(v528,v529)
  v531:bool = compare.gt(v525,v530)
  v532:bool = bool.or(v527,v531)
  branch v532 b50(v507,v508,v509) b51(v507,v508,v509,v510,v512,v514,v515,v516,v517,v518,v519,v525)
block b50(v533:readbuf,v534:mutbuf,v535:mutbuf)
  v561:u64 = const() {"value":4294967295}
  v562:u32 = int.cast(v561) {"mode":"wrap"}
  ret(v562)
block b51(v547:readbuf,v548:mutbuf,v549:mutbuf,v550:u64,v552:u64,v554:u64,v555:u64,v556:u64,v557:u64,v558:u64,v559:u64,v560:u64)
  v563:u64 = int.add.wrap(v559,v560)
  v564:u64 = const() {"value":40}
  v565:u64 = int.add.wrap(v563,v564)
  v566:u64 = const() {"value":18446744073709551608}
  v567:u64 = bit.and(v565,v566)
  v568:bool = compare.ne(v567,v554)
  branch v568 b52(v547,v548,v549) b53(v547,v548,v549,v550,v552,v555,v556,v557,v558,v559,v560,v563)
block b52(v569:readbuf,v570:mutbuf,v571:mutbuf)
  v599:u64 = const() {"value":4294967295}
  v600:u32 = int.cast(v599) {"mode":"wrap"}
  ret(v600)
block b53(v584:readbuf,v585:mutbuf,v586:mutbuf,v587:u64,v589:u64,v592:u64,v593:u64,v594:u64,v595:u64,v596:u64,v597:u64,v598:u64)
  v601:u64 = call(v584,v592,v593,v594,v595,v596,v597,v598) {"function":"f1"}
  v602:u64 = const() {"value":0}
  v603:bool = compare.eq(v601,v602)
  branch v603 b55(v584,v585,v586,v587,v589,v592,v593,v594,v595,v596,v597,v598,v603) b54(v584,v585,v586,v587,v589,v592,v593,v594,v595,v596,v597,v598)
block b54(v604:readbuf,v605:mutbuf,v606:mutbuf,v607:u64,v609:u64,v612:u64,v613:u64,v614:u64,v615:u64,v616:u64,v617:u64,v618:u64)
  v636:u64 = int.add.wrap(v609,v618)
  v637:u64 = call(v604,v636) {"function":"f3"}
  v638:u64 = const() {"value":0}
  v639:bool = compare.eq(v637,v638)
  jump b55(v604,v605,v606,v607,v609,v612,v613,v614,v615,v616,v617,v618,v639)
block b55(v620:readbuf,v621:mutbuf,v622:mutbuf,v623:u64,v625:u64,v628:u64,v629:u64,v630:u64,v631:u64,v632:u64,v633:u64,v634:u64,v635:bool)
  branch v635 b56(v620,v621,v622) b57(v620,v621,v622,v623,v625,v628,v629,v630,v631,v632,v633,v634)
block b56(v640:readbuf,v641:mutbuf,v642:mutbuf)
  v670:u64 = const() {"value":4294967295}
  v671:u32 = int.cast(v670) {"mode":"wrap"}
  ret(v671)
block b57(v655:readbuf,v656:mutbuf,v657:mutbuf,v658:u64,v660:u64,v663:u64,v664:u64,v665:u64,v666:u64,v667:u64,v668:u64,v669:u64)
  v672:u64 = call(v655,v660,v665,v666,v664,v667,v668,v658) {"function":"f4"}
  v673:u64 = const() {"value":0}
  v674:bool = compare.eq(v672,v673)
  branch v674 b58(v655,v656,v657) b59(v655,v656,v657,v658,v660,v663,v665,v666,v667,v668,v669)
block b58(v675:readbuf,v676:mutbuf,v677:mutbuf)
  v705:u64 = const() {"value":4294967295}
  v706:u32 = int.cast(v705) {"mode":"wrap"}
  ret(v706)
block b59(v690:readbuf,v691:mutbuf,v692:mutbuf,v693:u64,v695:u64,v698:u64,v700:u64,v701:u64,v702:u64,v703:u64,v704:u64)
  v707:u64 = int.add.wrap(v695,v700)
  v708:u64 = const() {"value":40}
  v709:u64 = int.add.wrap(v707,v708)
  v710:usize = int.cast(v709) {"mode":"wrap"}
  v711:u64 = buffer.load.u64.le(v690,v710)
  v712:u64 = const() {"value":64}
  v713:u64 = int.add.wrap(v695,v712)
  v714:u64 = call(v690,v713,v711) {"function":"f5"}
  v715:u64 = const() {"value":0}
  v716:bool = compare.eq(v714,v715)
  branch v716 b60(v690,v691,v692) b61(v690,v691,v692,v693,v695,v698,v701,v702,v703,v704,v711)
block b60(v717:readbuf,v718:mutbuf,v719:mutbuf)
  v749:u64 = const() {"value":4294967295}
  v750:u32 = int.cast(v749) {"mode":"wrap"}
  ret(v750)
block b61(v733:readbuf,v734:mutbuf,v735:mutbuf,v736:u64,v738:u64,v741:u64,v744:u64,v745:u64,v746:u64,v747:u64,v748:u64)
  v751:u64 = const() {"value":25}
  v752:u64 = int.add.wrap(v747,v751)
  v753:u64 = int.add.wrap(v752,v736)
  v754:u64 = const() {"value":40}
  v755:u64 = int.add.wrap(v753,v754)
  v756:u64 = const() {"value":18446744073709551608}
  v757:u64 = bit.and(v755,v756)
  v758:u64 = const() {"value":320}
  v759:u64 = int.add.wrap(v757,v758)
  v760:usize = buffer.len(v734)
  v761:u64 = int.cast(v760) {"mode":"wrap"}
  v762:bool = compare.gt(v759,v761)
  branch v762 b62(v733,v734,v735) b63(v733,v734,v735,v736,v738,v741,v744,v745,v746,v747,v748,v753,v757)
block b62(v763:readbuf,v764:mutbuf,v765:mutbuf)
  v799:u64 = const() {"value":4294967295}
  v800:u32 = int.cast(v799) {"mode":"wrap"}
  ret(v800)
block b63(v781:readbuf,v782:mutbuf,v783:mutbuf,v784:u64,v786:u64,v789:u64,v792:u64,v793:u64,v794:u64,v795:u64,v796:u64,v797:u64,v798:u64)
  v801:u64 = const() {"value":0}
  v802:u64 = call(v781,v782,v786,v801,v793) {"function":"f6"}
  v803:u64 = const() {"value":40}
  v804:usize = int.cast(v803) {"mode":"wrap"}
  _ = buffer.store.u64.le(v782,v804,v798)
  v805:u64 = const() {"value":281552286121984}
  v806:u64 = bit.or(v794,v805)
  v807:usize = int.cast(v793) {"mode":"wrap"}
  _ = buffer.store.u64.le(v782,v807,v806)
  v808:u64 = const() {"value":8}
  v809:u64 = int.add.wrap(v793,v808)
  v810:usize = int.cast(v809) {"mode":"wrap"}
  _ = buffer.store.u64.le(v782,v810,v801)
  v811:u64 = const() {"value":16}
  v812:u64 = int.add.wrap(v793,v811)
  v813:usize = int.cast(v812) {"mode":"wrap"}
  _ = buffer.store.u64.le(v782,v813,v796)
  v814:u64 = int.add.wrap(v786,v793)
  v815:u64 = const() {"value":24}
  v816:u64 = int.add.wrap(v793,v815)
  v817:u64 = call(v781,v782,v814,v816,v794) {"function":"f6"}
  v818:u64 = int.add.wrap(v795,v815)
  v819:u64 = call(v781,v782,v803,v818,v784) {"function":"f6"}
  v820:u64 = const() {"value":1}
  v821:u64 = int.sub.wrap(v797,v820)
  v822:usize = int.cast(v821) {"mode":"wrap"}
  v823:u8 = int.cast(v801) {"mode":"wrap"}
  _ = buffer.store(v782,v822,v823)
  v824:u64 = int.add.wrap(v786,v795)
  v825:u64 = const() {"value":33}
  v826:u64 = call(v781,v782,v824,v797,v825) {"function":"f6"}
  v827:u64 = int.add.wrap(v797,v825)
  jump b64(v781,v782,v783,v784,v827,v789,v792,v793,v794,v797,v798)
block b64(v828:readbuf,v829:mutbuf,v830:mutbuf,v831:u64,v832:u64,v836:u64,v839:u64,v840:u64,v841:u64,v844:u64,v845:u64)
  v846:bool = compare.lt(v832,v845)
  branch v846 b65(v828,v829,v830,v831,v832,v836,v839,v840,v841,v844,v845) b66(v828,v829,v830,v831,v836,v839,v840,v841,v844,v845)
block b65(v847:readbuf,v848:mutbuf,v849:mutbuf,v850:u64,v851:u64,v855:u64,v858:u64,v859:u64,v860:u64,v863:u64,v864:u64)
  v883:u64 = const() {"value":0}
  v884:usize = int.cast(v851) {"mode":"wrap"}
  v885:u8 = int.cast(v883) {"mode":"wrap"}
  _ = buffer.store(v848,v884,v885)
  v886:u64 = const() {"value":1}
  v887:u64 = int.add.wrap(v851,v886)
  jump b64(v847,v848,v849,v850,v887,v855,v858,v859,v860,v863,v864)
block b66(v865:readbuf,v866:mutbuf,v867:mutbuf,v868:u64,v873:u64,v876:u64,v877:u64,v878:u64,v881:u64,v882:u64)
  v888:u64 = const() {"value":320}
  v889:u64 = call(v865,v866,v873,v882,v888) {"function":"f6"}
  v890:u64 = const() {"value":160}
  v891:u64 = int.add.wrap(v882,v890)
  v892:u64 = const() {"value":1}
  v893:u64 = int.add.wrap(v876,v892)
  v894:u64 = const() {"value":24}
  v895:u64 = int.mul.wrap(v893,v894)
  v896:usize = int.cast(v891) {"mode":"wrap"}
  _ = buffer.store.u64.le(v866,v896,v895)
  v897:u64 = const() {"value":216}
  v898:u64 = int.add.wrap(v882,v897)
  v899:u64 = int.add.wrap(v877,v894)
  v900:usize = int.cast(v898) {"mode":"wrap"}
  _ = buffer.store.u64.le(v866,v900,v899)
  v901:u64 = const() {"value":224}
  v902:u64 = int.add.wrap(v882,v901)
  v903:u64 = int.add.wrap(v878,v868)
  v904:u64 = int.add.wrap(v903,v892)
  v905:usize = int.cast(v902) {"mode":"wrap"}
  _ = buffer.store.u64.le(v866,v905,v904)
  v906:u64 = const() {"value":280}
  v907:u64 = int.add.wrap(v882,v906)
  v908:usize = int.cast(v907) {"mode":"wrap"}
  _ = buffer.store.u64.le(v866,v908,v881)
  v909:u64 = int.add.wrap(v882,v888)
  v910:u32 = int.cast(v909) {"mode":"wrap"}
  ret(v910)
end
fn f1(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6,v7,v8)
block b1(v9:readbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64,v16:u64,v17:u64)
  v18:u64 = const() {"value":64}
  v19:bool = compare.lt(v17,v18)
  branch v19 b2(v9,v10,v11,v12,v13,v14,v15,v16,v17) b3(v9,v10,v11,v12,v13,v14,v15,v16)
block b2(v20:readbuf,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64)
  v38:u64 = int.add.wrap(v21,v28)
  v39:usize = int.cast(v38) {"mode":"wrap"}
  v40:u64 = buffer.load.u64.le(v20,v39)
  v41:u64 = const() {"value":0}
  v42:bool = compare.ne(v40,v41)
  branch v42 b4(v20) b5(v20,v21,v22,v23,v24,v25,v26,v27,v28)
block b3(v29:readbuf,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v64:u64 = const() {"value":64}
  v65:u64 = int.add.wrap(v30,v64)
  v66:u64 = const() {"value":4294967297}
  v67:u64 = const() {"value":6}
  v68:u64 = const() {"value":0}
  v69:u64 = const() {"value":4}
  v70:u64 = call(v29,v65,v66,v67,v64,v31,v68,v69) {"function":"f2"}
  v71:bool = compare.eq(v70,v68)
  branch v71 b6(v29) b7(v29,v30,v32,v33,v34,v35,v36)
block b4(v43:readbuf)
  v61:u64 = const() {"value":0}
  ret(v61)
block b5(v52:readbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64)
  v62:u64 = const() {"value":8}
  v63:u64 = int.add.wrap(v60,v62)
  jump b1(v52,v53,v54,v55,v56,v57,v58,v59,v63)
block b6(v72:readbuf)
  v90:u64 = const() {"value":0}
  ret(v90)
block b7(v81:readbuf,v82:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v91:u64 = const() {"value":128}
  v92:u64 = int.add.wrap(v82,v91)
  v93:u64 = const() {"value":8589934599}
  v94:u64 = const() {"value":0}
  v95:u64 = const() {"value":24}
  v96:u64 = int.mul.wrap(v85,v95)
  v97:u64 = const() {"value":3}
  v98:u64 = const() {"value":32}
  v99:u64 = int.shl.checked(v85,v98)
  v100:u64 = bit.or(v97,v99)
  v101:u64 = const() {"value":8}
  v102:u64 = call(v81,v92,v93,v94,v84,v96,v100,v101) {"function":"f2"}
  v103:bool = compare.eq(v102,v94)
  branch v103 b8(v81) b9(v81,v82,v86,v87,v88)
block b8(v104:readbuf)
  v122:u64 = const() {"value":0}
  ret(v122)
block b9(v113:readbuf,v114:u64,v118:u64,v119:u64,v120:u64)
  v123:u64 = const() {"value":192}
  v124:u64 = int.add.wrap(v114,v123)
  v125:u64 = const() {"value":12884901903}
  v126:u64 = const() {"value":0}
  v127:u64 = const() {"value":1}
  v128:u64 = call(v113,v124,v125,v126,v118,v119,v126,v127) {"function":"f2"}
  v129:bool = compare.eq(v128,v126)
  branch v129 b10(v113) b11(v113,v114,v120)
block b10(v130:readbuf)
  v148:u64 = const() {"value":0}
  ret(v148)
block b11(v139:readbuf,v140:u64,v146:u64)
  v149:u64 = const() {"value":256}
  v150:u64 = int.add.wrap(v140,v149)
  v151:u64 = const() {"value":12884901911}
  v152:u64 = const() {"value":0}
  v153:u64 = const() {"value":33}
  v154:u64 = const() {"value":1}
  v155:u64 = call(v139,v150,v151,v152,v146,v153,v152,v154) {"function":"f2"}
  ret(v155)
end
fn f2(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:usize = int.cast(v1) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v0,v8)
  v10:bool = compare.ne(v9,v2)
  branch v10 b2(v0,v1,v4,v5,v6,v7,v10) b1(v0,v1,v3,v4,v5,v6,v7)
block b1(v11:readbuf,v12:u64,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64)
  v29:u64 = const() {"value":8}
  v30:u64 = int.add.wrap(v12,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u64 = buffer.load.u64.le(v11,v31)
  v33:bool = compare.ne(v32,v14)
  jump b2(v11,v12,v15,v16,v17,v18,v33)
block b2(v20:readbuf,v21:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:bool)
  branch v28 b4(v20,v21,v24,v25,v26,v27,v28) b3(v20,v21,v24,v25,v26,v27)
block b3(v34:readbuf,v35:u64,v38:u64,v39:u64,v40:u64,v41:u64)
  v52:u64 = const() {"value":16}
  v53:u64 = int.add.wrap(v35,v52)
  v54:usize = int.cast(v53) {"mode":"wrap"}
  v55:u64 = buffer.load.u64.le(v34,v54)
  v56:u64 = const() {"value":0}
  v57:bool = compare.ne(v55,v56)
  jump b4(v34,v35,v38,v39,v40,v41,v57)
block b4(v43:readbuf,v44:u64,v47:u64,v48:u64,v49:u64,v50:u64,v51:bool)
  branch v51 b5(v43) b6(v43,v44,v47,v48,v49,v50)
block b5(v58:readbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b6(v66:readbuf,v67:u64,v70:u64,v71:u64,v72:u64,v73:u64)
  v75:u64 = const() {"value":24}
  v76:u64 = int.add.wrap(v67,v75)
  v77:usize = int.cast(v76) {"mode":"wrap"}
  v78:u64 = buffer.load.u64.le(v66,v77)
  v79:bool = compare.ne(v78,v70)
  branch v79 b8(v66,v67,v72,v73,v79) b7(v66,v67,v71,v72,v73)
block b7(v80:readbuf,v81:u64,v85:u64,v86:u64,v87:u64)
  v98:u64 = const() {"value":32}
  v99:u64 = int.add.wrap(v81,v98)
  v100:usize = int.cast(v99) {"mode":"wrap"}
  v101:u64 = buffer.load.u64.le(v80,v100)
  v102:bool = compare.ne(v101,v85)
  jump b8(v80,v81,v86,v87,v102)
block b8(v89:readbuf,v90:u64,v95:u64,v96:u64,v97:bool)
  branch v97 b10(v89,v90,v95,v96,v97) b9(v89,v90,v95,v96)
block b9(v103:readbuf,v104:u64,v109:u64,v110:u64)
  v121:u64 = const() {"value":40}
  v122:u64 = int.add.wrap(v104,v121)
  v123:usize = int.cast(v122) {"mode":"wrap"}
  v124:u64 = buffer.load.u64.le(v103,v123)
  v125:bool = compare.ne(v124,v109)
  jump b10(v103,v104,v109,v110,v125)
block b10(v112:readbuf,v113:u64,v118:u64,v119:u64,v120:bool)
  branch v120 b11(v112) b12(v112,v113,v118,v119)
block b11(v126:readbuf)
  v142:u64 = const() {"value":0}
  ret(v142)
block b12(v134:readbuf,v135:u64,v140:u64,v141:u64)
  v143:u64 = const() {"value":48}
  v144:u64 = int.add.wrap(v135,v143)
  v145:usize = int.cast(v144) {"mode":"wrap"}
  v146:u64 = buffer.load.u64.le(v134,v145)
  v147:bool = compare.ne(v146,v141)
  branch v147 b14(v134,v147) b13(v134,v135,v140)
block b13(v148:readbuf,v149:u64,v154:u64)
  v166:u64 = const() {"value":56}
  v167:u64 = int.add.wrap(v149,v166)
  v168:usize = int.cast(v167) {"mode":"wrap"}
  v169:u64 = buffer.load.u64.le(v148,v168)
  v170:u64 = const() {"value":0}
  v171:bool = compare.eq(v154,v170)
  v172:u64 = const() {"value":24}
  v173:u64 = select(v171,v170,v172)
  v174:bool = compare.ne(v169,v173)
  jump b14(v148,v174)
block b14(v157:readbuf,v165:bool)
  v175:u64 = const() {"value":0}
  v176:u64 = const() {"value":1}
  v177:u64 = select(v165,v175,v176)
  ret(v177)
end
fn f3(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u64 = buffer.load.u64.le(v0,v2)
  v4:u64 = const() {"value":3314777386191695360}
  v5:bool = compare.ne(v3,v4)
  branch v5 b2(v0,v1,v5) b1(v0,v1)
block b1(v6:readbuf,v7:u64)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v7,v12)
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v6,v14)
  v16:u64 = const() {"value":3314757496449366387}
  v17:bool = compare.ne(v15,v16)
  jump b2(v6,v7,v17)
block b2(v9:readbuf,v10:u64,v11:bool)
  branch v11 b3(v9) b4(v9,v10)
block b3(v18:readbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b4(v20:readbuf,v21:u64)
  v23:u64 = const() {"value":16}
  v24:u64 = int.add.wrap(v21,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v20,v25)
  v27:u64 = const() {"value":3314757496449692787}
  v28:bool = compare.ne(v26,v27)
  branch v28 b6(v20,v21,v28) b5(v20,v21)
block b5(v29:readbuf,v30:u64)
  v35:u64 = const() {"value":24}
  v36:u64 = int.add.wrap(v30,v35)
  v37:usize = int.cast(v36) {"mode":"wrap"}
  v38:u64 = buffer.load.u64.le(v29,v37)
  v39:u64 = const() {"value":7089075323386685555}
  v40:bool = compare.ne(v38,v39)
  jump b6(v29,v30,v40)
block b6(v32:readbuf,v33:u64,v34:bool)
  branch v34 b7(v32) b8(v32,v33)
block b7(v41:readbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b8(v43:readbuf,v44:u64)
  v46:u64 = const() {"value":32}
  v47:u64 = int.add.wrap(v44,v46)
  v48:usize = int.cast(v47) {"mode":"wrap"}
  v49:u8 = buffer.load(v43,v48)
  v50:u64 = int.cast(v49) {"mode":"wrap"}
  v51:u64 = const() {"value":0}
  v52:bool = compare.eq(v50,v51)
  v53:u64 = const() {"value":1}
  v54:u64 = select(v52,v53,v51)
  ret(v54)
end
fn f4(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:u64 = int.add.wrap(v1,v2)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  v10:u64 = buffer.load.u64.le(v0,v9)
  v11:u64 = const() {"value":0}
  v12:bool = compare.ne(v10,v11)
  branch v12 b2(v0,v1,v2,v3,v4,v5,v6,v7,v12) b1(v0,v1,v2,v3,v4,v5,v6,v7)
block b1(v13:readbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64)
  v31:u64 = int.add.wrap(v14,v15)
  v32:u64 = const() {"value":8}
  v33:u64 = int.add.wrap(v31,v32)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u64 = buffer.load.u64.le(v13,v34)
  v36:u64 = const() {"value":0}
  v37:bool = compare.ne(v35,v36)
  jump b2(v13,v14,v15,v16,v17,v18,v19,v20,v37)
block b2(v22:readbuf,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:bool)
  branch v30 b4(v22,v23,v24,v25,v26,v27,v28,v29,v30) b3(v22,v23,v24,v25,v26,v27,v28,v29)
block b3(v38:readbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64)
  v56:u64 = int.add.wrap(v39,v40)
  v57:u64 = const() {"value":16}
  v58:u64 = int.add.wrap(v56,v57)
  v59:usize = int.cast(v58) {"mode":"wrap"}
  v60:u64 = buffer.load.u64.le(v38,v59)
  v61:u64 = const() {"value":0}
  v62:bool = compare.ne(v60,v61)
  jump b4(v38,v39,v40,v41,v42,v43,v44,v45,v62)
block b4(v47:readbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64,v55:bool)
  branch v55 b5(v47) b6(v47,v48,v49,v50,v51,v52,v53,v54)
block b5(v63:readbuf)
  v79:u64 = const() {"value":0}
  ret(v79)
block b6(v71:readbuf,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64)
  v80:u64 = int.add.wrap(v72,v76)
  v81:usize = int.cast(v80) {"mode":"wrap"}
  v82:u64 = buffer.load.u64.le(v71,v81)
  v83:u64 = const() {"value":4294967295}
  v84:u64 = bit.and(v82,v83)
  v85:u64 = const() {"value":3171840}
  v86:bool = compare.ne(v84,v85)
  branch v86 b7(v71) b8(v71,v72,v73,v74,v75,v76,v77,v78)
block b7(v87:readbuf)
  v103:u64 = const() {"value":0}
  ret(v103)
block b8(v95:readbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64)
  v104:u64 = const() {"value":1}
  v105:u64 = const() {"value":0}
  jump b9(v95,v96,v97,v98,v99,v100,v101,v102,v104,v104,v105)
block b9(v106:readbuf,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v117:bool = compare.lt(v114,v109)
  branch v117 b10(v106,v107,v108,v109,v110,v111,v112,v113,v114,v115,v116) b11(v106,v110,v112,v115,v116)
block b10(v118:readbuf,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64)
  v140:u64 = int.add.wrap(v119,v120)
  v141:u64 = const() {"value":24}
  v142:u64 = int.mul.wrap(v141,v126)
  v143:u64 = int.add.wrap(v140,v142)
  v144:usize = int.cast(v143) {"mode":"wrap"}
  v145:u64 = buffer.load.u64.le(v118,v144)
  v146:u64 = const() {"value":281483566645248}
  v147:u64 = bit.or(v146,v127)
  v148:bool = compare.ne(v145,v147)
  branch v148 b13(v118,v119,v120,v121,v122,v123,v124,v125,v126,v127,v128,v143,v148) b12(v118,v119,v120,v121,v122,v123,v124,v125,v126,v127,v128,v143)
block b11(v129:readbuf,v133:u64,v135:u64,v138:u64,v139:u64)
  v512:bool = compare.eq(v138,v135)
  v513:bool = compare.eq(v139,v133)
  v514:bool = bool.and(v512,v513)
  v515:u64 = const() {"value":1}
  v516:u64 = const() {"value":0}
  v517:u64 = select(v514,v515,v516)
  ret(v517)
block b12(v149:readbuf,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v156:u64,v157:u64,v158:u64,v159:u64,v160:u64)
  v175:u64 = const() {"value":8}
  v176:u64 = int.add.wrap(v160,v175)
  v177:usize = int.cast(v176) {"mode":"wrap"}
  v178:u64 = buffer.load.u64.le(v149,v177)
  v179:bool = compare.ne(v178,v159)
  jump b13(v149,v150,v151,v152,v153,v154,v155,v156,v157,v158,v159,v160,v179)
block b13(v162:readbuf,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64,v174:bool)
  branch v174 b14(v162) b15(v162,v163,v164,v165,v166,v167,v168,v169,v170,v171,v172,v173)
block b14(v180:readbuf)
  v204:u64 = const() {"value":0}
  ret(v204)
block b15(v192:readbuf,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64)
  v205:u64 = const() {"value":16}
  v206:u64 = int.add.wrap(v203,v205)
  v207:usize = int.cast(v206) {"mode":"wrap"}
  v208:u64 = buffer.load.u64.le(v192,v207)
  v209:u64 = const() {"value":4}
  v210:bool = compare.lt(v208,v209)
  v211:u64 = const() {"value":3}
  v212:u64 = bit.and(v208,v211)
  v213:u64 = const() {"value":0}
  v214:bool = compare.ne(v212,v213)
  v215:bool = bool.or(v210,v214)
  v216:u64 = int.sub.wrap(v196,v202)
  v217:bool = compare.gt(v208,v216)
  v218:bool = bool.or(v215,v217)
  branch v218 b16(v192) b17(v192,v193,v194,v195,v196,v197,v198,v199,v200,v201,v202,v208)
block b16(v219:readbuf)
  v245:u64 = const() {"value":0}
  ret(v245)
block b17(v232:readbuf,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v244:u64)
  v246:u64 = int.add.wrap(v242,v244)
  v247:u64 = const() {"value":1}
  jump b18(v232,v233,v234,v235,v236,v237,v238,v239,v240,v241,v246,v241,v247)
block b18(v248:readbuf,v249:u64,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v261:u64,v262:u64)
  v263:bool = compare.lt(v257,v254)
  branch v263 b19(v248,v249,v250,v251,v252,v253,v254,v255,v256,v257,v258,v261,v262) b20(v248,v249,v250,v251,v252,v253,v254,v255,v256,v257,v258,v261,v262,v263)
block b19(v264:readbuf,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64,v277:u64,v278:u64)
  v296:u64 = int.add.wrap(v265,v269)
  v297:u64 = int.add.wrap(v296,v273)
  v298:usize = int.cast(v297) {"mode":"wrap"}
  v299:u8 = buffer.load(v264,v298)
  v300:u64 = int.cast(v299) {"mode":"wrap"}
  v301:u64 = const() {"value":0}
  v302:bool = compare.ne(v300,v301)
  jump b20(v264,v265,v266,v267,v268,v269,v270,v271,v272,v273,v274,v277,v278,v302)
block b20(v280:readbuf,v281:u64,v282:u64,v283:u64,v284:u64,v285:u64,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64,v293:u64,v294:u64,v295:bool)
  branch v295 b21(v280,v281,v282,v283,v284,v285,v286,v287,v288,v289,v290,v293,v294) b22(v280,v281,v282,v283,v284,v285,v286,v287,v288,v289,v290,v293,v294)
block b21(v303:readbuf,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v312:u64,v313:u64,v316:u64,v317:u64)
  v333:u64 = int.sub.wrap(v312,v316)
  v334:u64 = const() {"value":64}
  v335:bool = compare.ge(v333,v334)
  branch v335 b24(v303,v304,v305,v306,v307,v308,v309,v310,v311,v312,v313,v316,v317,v335) b23(v303,v304,v305,v306,v307,v308,v309,v310,v311,v312,v313,v316,v317)
block b22(v318:readbuf,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64,v328:u64,v331:u64,v332:u64)
  v469:bool = compare.eq(v327,v331)
  v470:bool = compare.eq(v327,v324)
  v471:bool = bool.or(v469,v470)
  v472:u64 = int.sub.wrap(v327,v331)
  v473:bool = compare.eq(v472,v325)
  v474:u64 = const() {"value":1}
  v475:bool = compare.eq(v332,v474)
  v476:bool = bool.and(v473,v475)
  v477:bool = bool.or(v471,v476)
  branch v477 b30(v318) b31(v318,v319,v320,v321,v322,v323,v324,v325,v326,v327,v328)
block b23(v336:readbuf,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v344:u64,v345:u64,v346:u64,v349:u64,v350:u64)
  v368:u64 = int.add.wrap(v337,v341)
  v369:u64 = int.add.wrap(v368,v345)
  v370:usize = int.cast(v369) {"mode":"wrap"}
  v371:u8 = buffer.load(v336,v370)
  v372:u64 = int.cast(v371) {"mode":"wrap"}
  v373:u64 = const() {"value":32}
  v374:bool = compare.le(v372,v373)
  jump b24(v336,v337,v338,v339,v340,v341,v342,v343,v344,v345,v346,v349,v350,v374)
block b24(v352:readbuf,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v358:u64,v359:u64,v360:u64,v361:u64,v362:u64,v365:u64,v366:u64,v367:bool)
  branch v367 b25(v352) b26(v352,v353,v354,v355,v356,v357,v358,v359,v360,v361,v362,v365,v366)
block b25(v375:readbuf)
  v405:u64 = const() {"value":0}
  ret(v405)
block b26(v390:readbuf,v391:u64,v392:u64,v393:u64,v394:u64,v395:u64,v396:u64,v397:u64,v398:u64,v399:u64,v400:u64,v403:u64,v404:u64)
  v406:u64 = int.sub.wrap(v399,v403)
  v407:bool = compare.lt(v406,v397)
  branch v407 b27(v390,v391,v392,v393,v394,v395,v396,v397,v398,v399,v400,v403,v404) b29(v390,v391,v392,v393,v394,v395,v396,v397,v398,v399,v400,v403,v404)
block b27(v408:readbuf,v409:u64,v410:u64,v411:u64,v412:u64,v413:u64,v414:u64,v415:u64,v416:u64,v417:u64,v418:u64,v421:u64,v422:u64)
  v438:u64 = int.add.wrap(v409,v413)
  v439:u64 = int.add.wrap(v438,v417)
  v440:usize = int.cast(v439) {"mode":"wrap"}
  v441:u8 = buffer.load(v408,v440)
  v442:u64 = int.cast(v441) {"mode":"wrap"}
  v443:u64 = const() {"value":40}
  v444:u64 = int.add.wrap(v443,v417)
  v445:u64 = int.sub.wrap(v444,v421)
  v446:usize = int.cast(v445) {"mode":"wrap"}
  v447:u8 = buffer.load(v408,v446)
  v448:u64 = int.cast(v447) {"mode":"wrap"}
  v449:bool = compare.ne(v442,v448)
  v450:u64 = const() {"value":0}
  v451:u64 = select(v449,v450,v422)
  jump b29(v408,v409,v410,v411,v412,v413,v414,v415,v416,v417,v418,v421,v451)
block b29(v452:readbuf,v453:u64,v454:u64,v455:u64,v456:u64,v457:u64,v458:u64,v459:u64,v460:u64,v461:u64,v462:u64,v465:u64,v466:u64)
  v467:u64 = const() {"value":1}
  v468:u64 = int.add.wrap(v461,v467)
  jump b18(v452,v453,v454,v455,v456,v457,v458,v459,v460,v468,v462,v465,v466)
block b30(v478:readbuf)
  v508:u64 = const() {"value":0}
  ret(v508)
block b31(v493:readbuf,v494:u64,v495:u64,v496:u64,v497:u64,v498:u64,v499:u64,v500:u64,v501:u64,v502:u64,v503:u64)
  v509:u64 = const() {"value":1}
  v510:u64 = int.add.wrap(v502,v509)
  v511:u64 = int.add.wrap(v501,v509)
  jump b9(v493,v494,v495,v496,v497,v498,v499,v500,v511,v510,v503)
end
fn f5(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":56}
  v4:bool = compare.lt(v2,v3)
  branch v4 b1(v0) b2(v0,v1,v2)
block b1(v5:readbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v8:readbuf,v9:u64,v10:u64)
  v12:usize = int.cast(v9) {"mode":"wrap"}
  v13:u64 = buffer.load.u64.le(v8,v12)
  v14:u64 = const() {"value":10448355523509058557}
  v15:bool = compare.eq(v13,v14)
  branch v15 b3(v8,v9) b4(v8,v9,v10)
block b3(v16:readbuf,v17:u64)
  v22:u64 = const() {"value":8}
  v23:u64 = int.add.wrap(v17,v22)
  v24:usize = int.cast(v23) {"mode":"wrap"}
  v25:u64 = buffer.load.u64.le(v16,v24)
  v26:u64 = const() {"value":4294967295}
  v27:u64 = bit.and(v25,v26)
  v28:u64 = const() {"value":3510633471}
  v29:u64 = int.sub.wrap(v27,v28)
  v30:u64 = const() {"value":10}
  v31:u64 = int.shr.checked(v29,v30)
  v32:bool = compare.lt(v31,v22)
  branch v32 b6(v16,v17,v25,v31,v32) b5(v16,v17,v25,v31)
block b4(v19:readbuf,v20:u64,v21:u64)
  v77:u64 = const() {"value":80}
  v78:bool = compare.lt(v21,v77)
  branch v78 b12(v19,v20,v21,v78) b11(v19,v20,v21)
block b5(v33:readbuf,v34:u64,v36:u64,v37:u64)
  v45:u64 = const() {"value":14}
  v46:bool = compare.gt(v37,v45)
  jump b6(v33,v34,v36,v37,v46)
block b6(v39:readbuf,v40:u64,v42:u64,v43:u64,v44:bool)
  branch v44 b8(v39,v40,v44) b7(v39,v40,v42,v43)
block b7(v47:readbuf,v48:u64,v50:u64,v51:u64)
  v59:u64 = const() {"value":15168141071961031679}
  v60:u64 = const() {"value":10}
  v61:u64 = int.shl.checked(v51,v60)
  v62:u64 = bit.or(v59,v61)
  v63:bool = compare.ne(v50,v62)
  jump b8(v47,v48,v63)
block b8(v53:readbuf,v54:u64,v58:bool)
  branch v58 b9(v53) b10(v53,v54)
block b9(v64:readbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b10(v69:readbuf,v70:u64)
  v75:u64 = const() {"value":16}
  v76:u64 = int.add.wrap(v70,v75)
  jump b32(v69,v76)
block b11(v79:readbuf,v80:u64,v81:u64)
  v87:usize = int.cast(v80) {"mode":"wrap"}
  v88:u64 = buffer.load.u64.le(v79,v87)
  v89:u64 = const() {"value":15078060347766112268}
  v90:bool = compare.ne(v88,v89)
  jump b12(v79,v80,v81,v90)
block b12(v83:readbuf,v84:u64,v85:u64,v86:bool)
  branch v86 b14(v83,v84,v85,v86) b13(v83,v84,v85)
block b13(v91:readbuf,v92:u64,v93:u64)
  v99:u64 = const() {"value":8}
  v100:u64 = int.add.wrap(v92,v99)
  v101:usize = int.cast(v100) {"mode":"wrap"}
  v102:u64 = buffer.load.u64.le(v91,v101)
  v103:u64 = const() {"value":17365886266171720702}
  v104:bool = compare.ne(v102,v103)
  jump b14(v91,v92,v93,v104)
block b14(v95:readbuf,v96:u64,v97:u64,v98:bool)
  branch v98 b15(v95) b16(v95,v96,v97)
block b15(v105:readbuf)
  v111:u64 = const() {"value":0}
  ret(v111)
block b16(v108:readbuf,v109:u64,v110:u64)
  v112:u64 = const() {"value":16}
  v113:u64 = int.add.wrap(v109,v112)
  v114:usize = int.cast(v113) {"mode":"wrap"}
  v115:u64 = buffer.load.u64.le(v108,v114)
  v116:u64 = const() {"value":10448425809227022241}
  v117:bool = compare.ne(v115,v116)
  branch v117 b18(v108,v109,v110,v117) b17(v108,v109,v110)
block b17(v118:readbuf,v119:u64,v120:u64)
  v126:u64 = const() {"value":24}
  v127:u64 = int.add.wrap(v119,v126)
  v128:usize = int.cast(v127) {"mode":"wrap"}
  v129:u64 = buffer.load.u64.le(v118,v128)
  v130:u64 = const() {"value":10664523937231143915}
  v131:bool = compare.ne(v129,v130)
  jump b18(v118,v119,v120,v131)
block b18(v122:readbuf,v123:u64,v124:u64,v125:bool)
  branch v125 b19(v122) b20(v122,v123,v124)
block b19(v132:readbuf)
  v138:u64 = const() {"value":0}
  ret(v138)
block b20(v135:readbuf,v136:u64,v137:u64)
  v139:u64 = const() {"value":32}
  v140:u64 = int.add.wrap(v136,v139)
  v141:usize = int.cast(v140) {"mode":"wrap"}
  v142:u64 = buffer.load.u64.le(v135,v141)
  v143:u64 = const() {"value":10470873531569669118}
  v144:bool = compare.ne(v142,v143)
  branch v144 b22(v135,v136,v137,v144) b21(v135,v136,v137)
block b21(v145:readbuf,v146:u64,v147:u64)
  v153:u64 = const() {"value":40}
  v154:u64 = int.add.wrap(v146,v153)
  v155:usize = int.cast(v154) {"mode":"wrap"}
  v156:u64 = buffer.load.u64.le(v145,v155)
  v157:u64 = const() {"value":15078060347831026624}
  v158:bool = compare.ne(v156,v157)
  jump b22(v145,v146,v147,v158)
block b22(v149:readbuf,v150:u64,v151:u64,v152:bool)
  branch v152 b23(v149) b24(v149,v150,v151)
block b23(v159:readbuf)
  v165:u64 = const() {"value":0}
  ret(v165)
block b24(v162:readbuf,v163:u64,v164:u64)
  v166:u64 = const() {"value":44}
  v167:u64 = int.add.wrap(v163,v166)
  jump b25(v162,v163,v164,v167)
block b25(v168:readbuf,v169:u64,v170:u64,v171:u64)
  v172:u64 = const() {"value":32}
  v173:u64 = int.add.wrap(v171,v172)
  v174:u64 = int.add.wrap(v169,v170)
  v175:bool = compare.le(v173,v174)
  branch v175 b26(v168,v169,v170,v171) b27(v168,v169,v170,v171,v175)
block b26(v176:readbuf,v177:u64,v178:u64,v179:u64)
  v186:usize = int.cast(v179) {"mode":"wrap"}
  v187:u64 = buffer.load.u64.le(v176,v186)
  v188:u64 = const() {"value":17942345308411267071}
  v189:bool = compare.eq(v187,v188)
  jump b27(v176,v177,v178,v179,v189)
block b27(v181:readbuf,v182:u64,v183:u64,v184:u64,v185:bool)
  branch v185 b28(v181,v182,v183,v184) b29(v181,v182,v183,v184)
block b28(v190:readbuf,v191:u64,v192:u64,v193:u64)
  v198:u64 = const() {"value":8}
  v199:u64 = int.add.wrap(v193,v198)
  jump b25(v190,v191,v192,v199)
block b29(v194:readbuf,v195:u64,v196:u64,v197:u64)
  v200:u64 = const() {"value":44}
  v201:u64 = int.add.wrap(v195,v200)
  v202:bool = compare.eq(v197,v201)
  v203:u64 = const() {"value":24}
  v204:u64 = int.add.wrap(v197,v203)
  v205:u64 = int.add.wrap(v195,v196)
  v206:bool = compare.gt(v204,v205)
  v207:bool = bool.or(v202,v206)
  branch v207 b30(v194) b32(v194,v197)
block b30(v208:readbuf)
  v216:u64 = const() {"value":0}
  ret(v216)
block b32(v217:readbuf,v220:u64)
  v221:usize = int.cast(v220) {"mode":"wrap"}
  v222:u64 = buffer.load.u64.le(v217,v221)
  v223:u64 = const() {"value":17942912532524172256}
  v224:bool = compare.ne(v222,v223)
  branch v224 b33(v217) b34(v217,v220)
block b33(v225:readbuf)
  v233:u64 = const() {"value":0}
  ret(v233)
block b34(v229:readbuf,v232:u64)
  v234:u64 = const() {"value":8}
  v235:u64 = int.add.wrap(v232,v234)
  v236:usize = int.cast(v235) {"mode":"wrap"}
  v237:u64 = buffer.load.u64.le(v229,v236)
  v238:u64 = const() {"value":17942921337207131106}
  v239:bool = compare.ne(v237,v238)
  branch v239 b35(v229) b36(v229,v232)
block b35(v240:readbuf)
  v248:u64 = const() {"value":0}
  ret(v248)
block b36(v244:readbuf,v247:u64)
  v249:u64 = const() {"value":16}
  v250:u64 = int.add.wrap(v247,v249)
  v251:usize = int.cast(v250) {"mode":"wrap"}
  v252:u64 = buffer.load.u64.le(v244,v251)
  v253:u64 = const() {"value":17942930141890089956}
  v254:bool = compare.eq(v252,v253)
  v255:u64 = const() {"value":1}
  v256:u64 = const() {"value":0}
  v257:u64 = select(v254,v255,v256)
  ret(v257)
end
fn f6(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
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
