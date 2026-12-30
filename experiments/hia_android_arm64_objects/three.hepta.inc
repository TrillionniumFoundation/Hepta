hia-asm.v1 hepta.hia.program.v9 android_private
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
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
  v31:u64 = const() {"value":14680064}
  v32:bool = compare.ne(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b6(v24,v25,v26,v27,v28) b5(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64)
  v43:usize = buffer.len(v35)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:u64 = const() {"value":6291456}
  v46:bool = compare.ne(v44,v45)
  jump b6(v33,v34,v35,v36,v46)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:bool)
  branch v42 b7(v38,v39,v40) b8(v38,v39,v40,v41)
block b7(v47:readbuf,v48:mutbuf,v49:mutbuf)
  v55:u64 = const() {"value":4294967295}
  v56:u32 = int.cast(v55) {"mode":"wrap"}
  ret(v56)
block b8(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64)
  v57:u64 = const() {"value":2097152}
  v58:u64 = const() {"value":0}
  v59:u64 = call(v51,v52,v53,v58,v54,v57) {"function":"f4"}
  v60:u64 = const() {"value":8192}
  v61:bool = compare.le(v59,v60)
  v62:u64 = const() {"value":1048576}
  v63:bool = compare.gt(v59,v62)
  v64:bool = bool.or(v61,v63)
  branch v64 b9(v51,v52,v53) b10(v51,v52,v53,v57,v59)
block b9(v65:readbuf,v66:mutbuf,v67:mutbuf)
  v77:u64 = const() {"value":4294967295}
  v78:u32 = int.cast(v77) {"mode":"wrap"}
  ret(v78)
block b10(v71:readbuf,v72:mutbuf,v73:mutbuf,v75:u64,v76:u64)
  v79:usize = int.cast(v75) {"mode":"wrap"}
  v80:u64 = buffer.load.u64.le(v73,v79)
  v81:u64 = const() {"value":282584257676671}
  v82:bool = compare.ne(v80,v81)
  branch v82 b12(v71,v72,v73,v75,v76,v82) b11(v71,v72,v73,v75,v76)
block b11(v83:readbuf,v84:mutbuf,v85:mutbuf,v87:u64,v88:u64)
  v97:u64 = const() {"value":24}
  v98:u64 = int.add.wrap(v87,v97)
  v99:usize = int.cast(v98) {"mode":"wrap"}
  v100:u64 = buffer.load.u64.le(v85,v99)
  v101:u64 = const() {"value":4194544}
  v102:bool = compare.ne(v100,v101)
  jump b12(v83,v84,v85,v87,v88,v102)
block b12(v90:readbuf,v91:mutbuf,v92:mutbuf,v94:u64,v95:u64,v96:bool)
  branch v96 b13(v90,v91,v92) b14(v90,v91,v92,v94,v95)
block b13(v103:readbuf,v104:mutbuf,v105:mutbuf)
  v115:u64 = const() {"value":4294967295}
  v116:u32 = int.cast(v115) {"mode":"wrap"}
  ret(v116)
block b14(v109:readbuf,v110:mutbuf,v111:mutbuf,v113:u64,v114:u64)
  v117:u64 = const() {"value":96}
  v118:u64 = int.add.wrap(v113,v117)
  v119:usize = int.cast(v118) {"mode":"wrap"}
  v120:u64 = buffer.load.u64.le(v111,v119)
  v121:u64 = const() {"value":8208}
  v122:bool = compare.lt(v120,v121)
  v123:bool = compare.gt(v120,v114)
  v124:bool = bool.or(v122,v123)
  v125:u64 = const() {"value":3}
  v126:u64 = bit.and(v120,v125)
  v127:u64 = const() {"value":0}
  v128:bool = compare.ne(v126,v127)
  v129:bool = bool.or(v124,v128)
  branch v129 b15(v109,v110,v111) b16(v109,v110,v111,v113,v114,v120)
block b15(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v144:u64 = const() {"value":4294967295}
  v145:u32 = int.cast(v144) {"mode":"wrap"}
  ret(v145)
block b16(v137:readbuf,v138:mutbuf,v139:mutbuf,v141:u64,v142:u64,v143:u64)
  v146:u64 = const() {"value":104}
  v147:u64 = int.add.wrap(v141,v146)
  v148:usize = int.cast(v147) {"mode":"wrap"}
  v149:u64 = buffer.load.u64.le(v139,v148)
  v150:bool = compare.ne(v149,v143)
  branch v150 b18(v137,v138,v139,v141,v143,v150) b17(v137,v138,v139,v141,v142,v143)
block b17(v151:readbuf,v152:mutbuf,v153:mutbuf,v155:u64,v156:u64,v157:u64)
  v167:u64 = const() {"value":128}
  v168:u64 = int.add.wrap(v155,v167)
  v169:usize = int.cast(v168) {"mode":"wrap"}
  v170:u64 = buffer.load.u64.le(v153,v169)
  v171:bool = compare.ne(v170,v156)
  jump b18(v151,v152,v153,v155,v157,v171)
block b18(v159:readbuf,v160:mutbuf,v161:mutbuf,v163:u64,v165:u64,v166:bool)
  branch v166 b19(v159,v160,v161) b20(v159,v160,v161,v163,v165)
block b19(v172:readbuf,v173:mutbuf,v174:mutbuf)
  v186:u64 = const() {"value":4294967295}
  v187:u32 = int.cast(v186) {"mode":"wrap"}
  ret(v187)
block b20(v179:readbuf,v180:mutbuf,v181:mutbuf,v183:u64,v185:u64)
  v188:u64 = const() {"value":8192}
  jump b21(v179,v180,v181,v183,v185,v188)
block b21(v189:readbuf,v190:mutbuf,v191:mutbuf,v193:u64,v195:u64,v196:u64)
  v197:bool = compare.lt(v196,v195)
  branch v197 b22(v189,v190,v191,v193,v195,v196) b23(v189,v190,v191,v193,v195)
block b22(v198:readbuf,v199:mutbuf,v200:mutbuf,v202:u64,v204:u64,v205:u64)
  v214:u64 = int.add.wrap(v202,v205)
  v215:usize = int.cast(v214) {"mode":"wrap"}
  v216:u64 = buffer.load.u64.le(v200,v215)
  v217:u64 = const() {"value":4292870175}
  v218:u64 = bit.and(v216,v217)
  v219:u64 = const() {"value":3556769793}
  v220:bool = compare.eq(v218,v219)
  branch v220 b24(v198,v199,v200) b25(v198,v199,v200,v202,v204,v205)
block b23(v206:readbuf,v207:mutbuf,v208:mutbuf,v210:u64,v212:u64)
  v241:u64 = const() {"value":8192}
  v242:u64 = int.sub.wrap(v212,v241)
  v243:u64 = const() {"value":64}
  v244:u64 = int.add.wrap(v242,v243)
  v245:u64 = const() {"value":7}
  v246:u64 = int.add.wrap(v244,v245)
  v247:u64 = const() {"value":18446744073709551608}
  v248:u64 = bit.and(v246,v247)
  v249:u64 = const() {"value":1}
  jump b26(v206,v207,v208,v210,v212,v241,v244,v248,v249)
block b24(v221:readbuf,v222:mutbuf,v223:mutbuf)
  v237:u64 = const() {"value":4294967295}
  v238:u32 = int.cast(v237) {"mode":"wrap"}
  ret(v238)
block b25(v229:readbuf,v230:mutbuf,v231:mutbuf,v233:u64,v235:u64,v236:u64)
  v239:u64 = const() {"value":4}
  v240:u64 = int.add.wrap(v236,v239)
  jump b21(v229,v230,v231,v233,v235,v240)
block b26(v250:readbuf,v251:mutbuf,v252:mutbuf,v254:u64,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64)
  v261:u64 = const() {"value":8}
  v262:u64 = int.add.wrap(v257,v261)
  v263:bool = compare.le(v262,v256)
  branch v263 b27(v250,v251,v252,v254,v256,v257,v258,v259,v260) b28(v250,v251,v252,v254,v256,v257,v258,v259,v260)
block b27(v264:readbuf,v265:mutbuf,v266:mutbuf,v268:u64,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64)
  v286:u64 = int.add.wrap(v268,v271)
  v287:usize = int.cast(v286) {"mode":"wrap"}
  v288:u64 = buffer.load.u64.le(v266,v287)
  v289:u64 = const() {"value":10448355523509058557}
  v290:bool = compare.eq(v288,v289)
  branch v290 b29(v264,v265,v266,v268,v270,v271,v272,v273,v274,v288) b33(v264,v265,v266,v268,v270,v271,v272,v273,v274,v288)
block b28(v275:readbuf,v276:mutbuf,v277:mutbuf,v279:u64,v281:u64,v282:u64,v283:u64,v284:u64,v285:u64)
  v412:u64 = const() {"value":7}
  v413:u64 = bit.and(v281,v412)
  v414:u64 = const() {"value":0}
  v415:bool = compare.ne(v413,v414)
  branch v415 b39(v275,v276,v277,v279,v281,v282,v283,v284,v285) b42(v275,v276,v277,v281,v283,v284,v285)
block b29(v291:readbuf,v292:mutbuf,v293:mutbuf,v295:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64,v302:u64)
  v315:u64 = const() {"value":192}
  v316:bool = compare.gt(v301,v315)
  branch v316 b31(v291,v292,v293) b32(v291,v292,v293,v295,v297,v298,v299,v300,v301,v302)
block b31(v317:readbuf,v318:mutbuf,v319:mutbuf)
  v341:u64 = const() {"value":4294967295}
  v342:u32 = int.cast(v341) {"mode":"wrap"}
  ret(v342)
block b32(v329:readbuf,v330:mutbuf,v331:mutbuf,v333:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64)
  v343:u64 = const() {"value":24}
  v344:u64 = int.mul.wrap(v343,v339)
  v345:u64 = int.add.wrap(v338,v344)
  v346:u64 = const() {"value":8}
  v347:u64 = int.add.wrap(v345,v346)
  v348:u64 = const() {"value":8192}
  v349:u64 = int.sub.wrap(v336,v348)
  v350:usize = int.cast(v347) {"mode":"wrap"}
  _ = buffer.store.u64.le(v330,v350,v349)
  v351:u64 = const() {"value":1}
  v352:u64 = int.add.wrap(v339,v351)
  jump b33(v329,v330,v331,v333,v335,v336,v337,v338,v352,v340)
block b33(v353:readbuf,v354:mutbuf,v355:mutbuf,v357:u64,v359:u64,v360:u64,v361:u64,v362:u64,v363:u64,v364:u64)
  v365:u64 = const() {"value":7}
  v366:u64 = bit.and(v360,v365)
  v367:u64 = const() {"value":0}
  v368:bool = compare.eq(v366,v367)
  branch v368 b34(v353,v354,v355,v357,v359,v360,v361,v362,v363,v364) b36(v353,v354,v355,v357,v359,v360,v361,v362,v363)
block b34(v369:readbuf,v370:mutbuf,v371:mutbuf,v373:u64,v375:u64,v376:u64,v377:u64,v378:u64,v379:u64,v380:u64)
  v393:u64 = const() {"value":8192}
  v394:u64 = int.sub.wrap(v376,v393)
  v395:u64 = const() {"value":64}
  v396:u64 = int.add.wrap(v394,v395)
  v397:usize = int.cast(v396) {"mode":"wrap"}
  _ = buffer.store.u64.le(v370,v397,v380)
  jump b36(v369,v370,v371,v373,v375,v376,v377,v378,v379)
block b36(v398:readbuf,v399:mutbuf,v400:mutbuf,v402:u64,v404:u64,v405:u64,v406:u64,v407:u64,v408:u64)
  v410:u64 = const() {"value":4}
  v411:u64 = int.add.wrap(v405,v410)
  jump b26(v398,v399,v400,v402,v404,v411,v406,v407,v408)
block b39(v438:readbuf,v439:mutbuf,v440:mutbuf,v442:u64,v444:u64,v445:u64,v446:u64,v447:u64,v448:u64)
  v449:bool = compare.lt(v445,v444)
  branch v449 b40(v438,v439,v440,v442,v444,v445,v446,v447,v448) b42(v438,v439,v440,v444,v446,v447,v448)
block b40(v450:readbuf,v451:mutbuf,v452:mutbuf,v454:u64,v456:u64,v457:u64,v458:u64,v459:u64,v460:u64)
  v472:u64 = const() {"value":8192}
  v473:u64 = int.sub.wrap(v457,v472)
  v474:u64 = const() {"value":64}
  v475:u64 = int.add.wrap(v473,v474)
  v476:u64 = int.add.wrap(v454,v457)
  v477:usize = int.cast(v476) {"mode":"wrap"}
  v478:u8 = buffer.load(v452,v477)
  v479:u64 = int.cast(v478) {"mode":"wrap"}
  v480:usize = int.cast(v475) {"mode":"wrap"}
  v481:u8 = int.cast(v479) {"mode":"wrap"}
  _ = buffer.store(v451,v480,v481)
  v482:u64 = const() {"value":1}
  v483:u64 = int.add.wrap(v457,v482)
  jump b39(v450,v451,v452,v454,v456,v483,v458,v459,v460)
block b42(v484:readbuf,v485:mutbuf,v486:mutbuf,v490:u64,v492:u64,v493:u64,v494:u64)
  v495:u64 = const() {"value":2}
  v496:bool = compare.lt(v494,v495)
  branch v496 b44(v484,v485,v486,v490,v492,v493,v494,v496) b43(v484,v485,v486,v490,v492,v493,v494)
block b43(v497:readbuf,v498:mutbuf,v499:mutbuf,v503:u64,v505:u64,v506:u64,v507:u64)
  v521:u64 = const() {"value":32}
  v522:u64 = int.add.wrap(v506,v521)
  v523:usize = int.cast(v522) {"mode":"wrap"}
  v524:u64 = buffer.load.u64.le(v498,v523)
  v525:u64 = const() {"value":0}
  v526:bool = compare.ne(v524,v525)
  jump b44(v497,v498,v499,v503,v505,v506,v507,v526)
block b44(v509:readbuf,v510:mutbuf,v511:mutbuf,v515:u64,v517:u64,v518:u64,v519:u64,v520:bool)
  branch v520 b45(v509,v510,v511) b46(v509,v510,v511,v515,v517,v518,v519)
block b45(v527:readbuf,v528:mutbuf,v529:mutbuf)
  v549:u64 = const() {"value":4294967295}
  v550:u32 = int.cast(v549) {"mode":"wrap"}
  ret(v550)
block b46(v538:readbuf,v539:mutbuf,v540:mutbuf,v544:u64,v546:u64,v547:u64,v548:u64)
  v551:u64 = const() {"value":24}
  v552:u64 = int.mul.wrap(v548,v551)
  v553:u64 = int.add.wrap(v547,v552)
  v554:u64 = const() {"value":1}
  v555:u64 = int.add.wrap(v553,v554)
  v556:u64 = const() {"value":0}
  jump b47(v538,v539,v540,v544,v556,v546,v547,v548,v552,v553,v555,v554)
block b47(v557:readbuf,v558:mutbuf,v559:mutbuf,v563:u64,v564:u64,v565:u64,v566:u64,v567:u64,v568:u64,v569:u64,v570:u64,v571:u64)
  v572:u64 = const() {"value":8}
  v573:u64 = int.add.wrap(v564,v572)
  v574:usize = buffer.len(v557)
  v575:u64 = int.cast(v574) {"mode":"wrap"}
  v576:bool = compare.le(v573,v575)
  branch v576 b48(v557,v558,v559,v563,v564,v565,v566,v567,v568,v569,v570,v571) b49(v557,v558,v559,v565,v566,v567,v568,v569,v570,v571)
block b48(v577:readbuf,v578:mutbuf,v579:mutbuf,v583:u64,v584:u64,v585:u64,v586:u64,v587:u64,v588:u64,v589:u64,v590:u64,v591:u64)
  v607:usize = int.cast(v584) {"mode":"wrap"}
  v608:u64 = buffer.load.u64.le(v577,v607)
  v609:u64 = const() {"value":4294967295}
  v610:u64 = bit.and(v608,v609)
  v611:u64 = const() {"value":544105994}
  v612:bool = compare.eq(v610,v611)
  branch v612 b50(v577,v578,v579,v583,v584,v585,v586,v587,v588,v589,v590,v591) b70(v577,v578,v579,v583,v584,v585,v586,v587,v588,v589,v590,v591)
block b49(v592:readbuf,v593:mutbuf,v594:mutbuf,v600:u64,v601:u64,v602:u64,v603:u64,v604:u64,v605:u64,v606:u64)
  v1050:bool = compare.ne(v606,v602)
  branch v1050 b71(v592,v593,v594) b72(v592,v593,v594,v600,v601,v602,v603,v604,v605)
block b50(v613:readbuf,v614:mutbuf,v615:mutbuf,v619:u64,v620:u64,v621:u64,v622:u64,v623:u64,v624:u64,v625:u64,v626:u64,v627:u64)
  v643:bool = compare.ge(v627,v623)
  branch v643 b52(v613,v614,v615) b53(v613,v614,v615,v619,v620,v621,v622,v623,v624,v625,v626,v627)
block b52(v644:readbuf,v645:mutbuf,v646:mutbuf)
  v674:u64 = const() {"value":4294967295}
  v675:u32 = int.cast(v674) {"mode":"wrap"}
  ret(v675)
block b53(v659:readbuf,v660:mutbuf,v661:mutbuf,v665:u64,v666:u64,v667:u64,v668:u64,v669:u64,v670:u64,v671:u64,v672:u64,v673:u64)
  v676:u64 = const() {"value":24}
  v677:u64 = int.mul.wrap(v676,v673)
  v678:u64 = int.add.wrap(v668,v677)
  v679:u64 = int.sub.wrap(v672,v671)
  v680:u64 = const() {"value":2}
  v681:u64 = const() {"value":32}
  v682:u64 = int.shl.checked(v680,v681)
  v683:u64 = bit.or(v679,v682)
  v684:u64 = const() {"value":1}
  v685:u64 = const() {"value":48}
  v686:u64 = int.shl.checked(v684,v685)
  v687:u64 = bit.or(v683,v686)
  v688:usize = int.cast(v678) {"mode":"wrap"}
  _ = buffer.store.u64.le(v660,v688,v687)
  v689:u64 = const() {"value":8192}
  v690:u64 = int.sub.wrap(v665,v689)
  v691:u64 = int.add.wrap(v673,v684)
  v692:bool = compare.lt(v691,v669)
  branch v692 b54(v659,v660,v661,v665,v666,v667,v668,v669,v670,v671,v672,v673,v678) b56(v659,v660,v661,v665,v666,v667,v668,v669,v670,v671,v672,v673,v678,v690)
block b54(v693:readbuf,v694:mutbuf,v695:mutbuf,v699:u64,v700:u64,v701:u64,v702:u64,v703:u64,v704:u64,v705:u64,v706:u64,v707:u64,v708:u64)
  v727:u64 = const() {"value":32}
  v728:u64 = int.add.wrap(v708,v727)
  v729:usize = int.cast(v728) {"mode":"wrap"}
  v730:u64 = buffer.load.u64.le(v694,v729)
  jump b56(v693,v694,v695,v699,v700,v701,v702,v703,v704,v705,v706,v707,v708,v730)
block b56(v731:readbuf,v732:mutbuf,v733:mutbuf,v737:u64,v738:u64,v739:u64,v740:u64,v741:u64,v742:u64,v743:u64,v744:u64,v745:u64,v746:u64,v747:u64)
  v748:u64 = const() {"value":16}
  v749:u64 = int.add.wrap(v746,v748)
  v750:u64 = const() {"value":8}
  v751:u64 = int.add.wrap(v746,v750)
  v752:usize = int.cast(v751) {"mode":"wrap"}
  v753:u64 = buffer.load.u64.le(v732,v752)
  v754:u64 = int.sub.wrap(v747,v753)
  v755:usize = int.cast(v749) {"mode":"wrap"}
  _ = buffer.store.u64.le(v732,v755,v754)
  v756:u64 = const() {"value":4}
  v757:u64 = int.add.wrap(v738,v756)
  jump b57(v731,v732,v733,v737,v757,v739,v740,v741,v742,v743,v744,v745,v757)
block b57(v758:readbuf,v759:mutbuf,v760:mutbuf,v764:u64,v765:u64,v766:u64,v767:u64,v768:u64,v769:u64,v770:u64,v771:u64,v772:u64,v775:u64)
  v776:usize = buffer.len(v758)
  v777:u64 = int.cast(v776) {"mode":"wrap"}
  v778:bool = compare.lt(v765,v777)
  branch v778 b58(v758,v759,v760,v764,v765,v766,v767,v768,v769,v770,v771,v772,v775) b59(v758,v759,v760,v764,v765,v766,v767,v768,v769,v770,v771,v772,v775,v778)
block b58(v779:readbuf,v780:mutbuf,v781:mutbuf,v785:u64,v786:u64,v787:u64,v788:u64,v789:u64,v790:u64,v791:u64,v792:u64,v793:u64,v796:u64)
  v817:usize = int.cast(v786) {"mode":"wrap"}
  v818:u8 = buffer.load(v779,v817)
  v819:u64 = int.cast(v818) {"mode":"wrap"}
  v820:u64 = const() {"value":40}
  v821:bool = compare.ne(v819,v820)
  jump b59(v779,v780,v781,v785,v786,v787,v788,v789,v790,v791,v792,v793,v796,v821)
block b59(v798:readbuf,v799:mutbuf,v800:mutbuf,v804:u64,v805:u64,v806:u64,v807:u64,v808:u64,v809:u64,v810:u64,v811:u64,v812:u64,v815:u64,v816:bool)
  branch v816 b60(v798,v799,v800,v804,v805,v806,v807,v808,v809,v810,v811,v812,v815) b61(v798,v799,v800,v804,v805,v806,v807,v808,v809,v810,v811,v812,v815)
block b60(v822:readbuf,v823:mutbuf,v824:mutbuf,v828:u64,v829:u64,v830:u64,v831:u64,v832:u64,v833:u64,v834:u64,v835:u64,v836:u64,v839:u64)
  v858:u64 = int.sub.wrap(v829,v839)
  v859:u64 = const() {"value":64}
  v860:bool = compare.ge(v858,v859)
  branch v860 b63(v822,v823,v824,v828,v829,v830,v831,v832,v833,v834,v835,v836,v839,v860) b62(v822,v823,v824,v828,v829,v830,v831,v832,v833,v834,v835,v836,v839)
block b61(v840:readbuf,v841:mutbuf,v842:mutbuf,v846:u64,v847:u64,v848:u64,v849:u64,v850:u64,v851:u64,v852:u64,v853:u64,v854:u64,v857:u64)
  v950:bool = compare.eq(v847,v857)
  branch v950 b67(v840,v841,v842,v846,v847,v848,v849,v850,v851,v852,v853,v854,v950) b66(v840,v841,v842,v846,v847,v848,v849,v850,v851,v852,v853,v854)
block b62(v861:readbuf,v862:mutbuf,v863:mutbuf,v867:u64,v868:u64,v869:u64,v870:u64,v871:u64,v872:u64,v873:u64,v874:u64,v875:u64,v878:u64)
  v899:usize = int.cast(v868) {"mode":"wrap"}
  v900:u8 = buffer.load(v861,v899)
  v901:u64 = int.cast(v900) {"mode":"wrap"}
  v902:u64 = const() {"value":32}
  v903:bool = compare.le(v901,v902)
  jump b63(v861,v862,v863,v867,v868,v869,v870,v871,v872,v873,v874,v875,v878,v903)
block b63(v880:readbuf,v881:mutbuf,v882:mutbuf,v886:u64,v887:u64,v888:u64,v889:u64,v890:u64,v891:u64,v892:u64,v893:u64,v894:u64,v897:u64,v898:bool)
  branch v898 b64(v880,v881,v882) b65(v880,v881,v882,v886,v887,v888,v889,v890,v891,v892,v893,v894,v897)
block b64(v904:readbuf,v905:mutbuf,v906:mutbuf)
  v940:u64 = const() {"value":4294967295}
  v941:u32 = int.cast(v940) {"mode":"wrap"}
  ret(v941)
block b65(v922:readbuf,v923:mutbuf,v924:mutbuf,v928:u64,v929:u64,v930:u64,v931:u64,v932:u64,v933:u64,v934:u64,v935:u64,v936:u64,v939:u64)
  v942:usize = int.cast(v929) {"mode":"wrap"}
  v943:u8 = buffer.load(v922,v942)
  v944:u64 = int.cast(v943) {"mode":"wrap"}
  v945:usize = int.cast(v935) {"mode":"wrap"}
  v946:u8 = int.cast(v944) {"mode":"wrap"}
  _ = buffer.store(v923,v945,v946)
  v947:u64 = const() {"value":1}
  v948:u64 = int.add.wrap(v935,v947)
  v949:u64 = int.add.wrap(v929,v947)
  jump b57(v922,v923,v924,v928,v949,v930,v931,v932,v933,v934,v948,v936,v939)
block b66(v951:readbuf,v952:mutbuf,v953:mutbuf,v957:u64,v958:u64,v959:u64,v960:u64,v961:u64,v962:u64,v963:u64,v964:u64,v965:u64)
  v989:usize = buffer.len(v951)
  v990:u64 = int.cast(v989) {"mode":"wrap"}
  v991:bool = compare.eq(v958,v990)
  jump b67(v951,v952,v953,v957,v958,v959,v960,v961,v962,v963,v964,v965,v991)
block b67(v970:readbuf,v971:mutbuf,v972:mutbuf,v976:u64,v977:u64,v978:u64,v979:u64,v980:u64,v981:u64,v982:u64,v983:u64,v984:u64,v988:bool)
  branch v988 b68(v970,v971,v972) b69(v970,v971,v972,v976,v977,v978,v979,v980,v981,v982,v983,v984)
block b68(v992:readbuf,v993:mutbuf,v994:mutbuf)
  v1028:u64 = const() {"value":4294967295}
  v1029:u32 = int.cast(v1028) {"mode":"wrap"}
  ret(v1029)
block b69(v1010:readbuf,v1011:mutbuf,v1012:mutbuf,v1016:u64,v1017:u64,v1018:u64,v1019:u64,v1020:u64,v1021:u64,v1022:u64,v1023:u64,v1024:u64)
  v1030:u64 = const() {"value":1}
  v1031:u64 = int.add.wrap(v1023,v1030)
  v1032:u64 = int.add.wrap(v1024,v1030)
  jump b70(v1010,v1011,v1012,v1016,v1017,v1018,v1019,v1020,v1021,v1022,v1031,v1032)
block b70(v1033:readbuf,v1034:mutbuf,v1035:mutbuf,v1039:u64,v1040:u64,v1041:u64,v1042:u64,v1043:u64,v1044:u64,v1045:u64,v1046:u64,v1047:u64)
  v1048:u64 = const() {"value":1}
  v1049:u64 = int.add.wrap(v1040,v1048)
  jump b47(v1033,v1034,v1035,v1039,v1049,v1041,v1042,v1043,v1044,v1045,v1046,v1047)
block b71(v1051:readbuf,v1052:mutbuf,v1053:mutbuf)
  v1081:u64 = const() {"value":4294967295}
  v1082:u32 = int.cast(v1081) {"mode":"wrap"}
  ret(v1082)
block b72(v1066:readbuf,v1067:mutbuf,v1068:mutbuf,v1074:u64,v1075:u64,v1076:u64,v1077:u64,v1078:u64,v1079:u64)
  v1083:u64 = call(v1067,v1079) {"function":"f2"}
  v1084:u64 = const() {"value":33}
  v1085:u64 = int.add.wrap(v1079,v1084)
  v1086:u64 = const() {"value":7}
  v1087:u64 = int.add.wrap(v1085,v1086)
  v1088:u64 = const() {"value":18446744073709551608}
  v1089:u64 = bit.and(v1087,v1088)
  v1090:u64 = const() {"value":0}
  v1091:u64 = const() {"value":282584257676671}
  v1092:usize = int.cast(v1090) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1067,v1092,v1091)
  v1093:u64 = const() {"value":16}
  v1094:u64 = const() {"value":4306960385}
  v1095:usize = int.cast(v1093) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1067,v1095,v1094)
  v1096:u64 = const() {"value":40}
  v1097:usize = int.cast(v1096) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1067,v1097,v1089)
  v1098:u64 = const() {"value":48}
  v1099:u64 = const() {"value":64}
  v1100:u64 = const() {"value":32}
  v1101:u64 = int.shl.checked(v1099,v1100)
  v1102:usize = int.cast(v1098) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1067,v1102,v1101)
  v1103:u64 = const() {"value":56}
  v1104:u64 = const() {"value":1125921385873408}
  v1105:usize = int.cast(v1103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1067,v1105,v1104)
  v1106:u64 = int.add.wrap(v1089,v1099)
  v1107:u64 = const() {"value":1}
  v1108:u64 = const() {"value":6}
  v1109:u64 = int.sub.wrap(v1074,v1099)
  v1110:u64 = const() {"value":4}
  v1111:u64 = call(v1067,v1106,v1107,v1107,v1108,v1099,v1109,v1110) {"function":"f1"}
  v1112:u64 = const() {"value":128}
  v1113:u64 = int.add.wrap(v1089,v1112)
  v1114:u64 = const() {"value":2}
  v1115:u64 = const() {"value":8}
  v1116:u64 = call(v1067,v1113,v1086,v1114,v1090,v1075,v1077,v1115) {"function":"f1"}
  v1117:u64 = const() {"value":168}
  v1118:u64 = int.add.wrap(v1089,v1117)
  v1119:u64 = const() {"value":3}
  v1120:u64 = int.shl.checked(v1076,v1100)
  v1121:u64 = bit.or(v1119,v1120)
  v1122:usize = int.cast(v1118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1067,v1122,v1121)
  v1123:u64 = const() {"value":184}
  v1124:u64 = int.add.wrap(v1089,v1123)
  v1125:u64 = const() {"value":24}
  v1126:usize = int.cast(v1124) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1067,v1126,v1125)
  v1127:u64 = const() {"value":192}
  v1128:u64 = int.add.wrap(v1089,v1127)
  v1129:u64 = const() {"value":15}
  v1130:u64 = int.sub.wrap(v1079,v1078)
  v1131:u64 = call(v1067,v1128,v1129,v1119,v1090,v1078,v1130,v1107) {"function":"f1"}
  v1132:u64 = const() {"value":256}
  v1133:u64 = int.add.wrap(v1089,v1132)
  v1134:u64 = const() {"value":23}
  v1135:u64 = call(v1067,v1133,v1134,v1119,v1090,v1079,v1084,v1107) {"function":"f1"}
  v1136:u64 = const() {"value":320}
  v1137:u64 = int.add.wrap(v1089,v1136)
  v1138:u32 = int.cast(v1137) {"mode":"wrap"}
  ret(v1138)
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
fn f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45056}
  ret(v6)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45057}
  ret(v6)
end
fn f5(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45058}
  ret(v6)
end
fn f6(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45059}
  ret(v6)
end
fn f7(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45060}
  ret(v6)
end
